"""Adapt Lantern production data for Unreal-shop."""

from __future__ import annotations

import json
import logging
import re
from pathlib import Path
from typing import Any

from env_sg import DB_Config

from core.asset import paths_for_asset
from core.shotgrid import (
    Asset,
    Shot,
    ShotGrid,
    normalize_display_name,
)
from core.util.paths import get_production_path

from unreal_shop.types import AssetType
from unreal_shop.ui.catalog import AnimationEntry, RigEntry

log = logging.getLogger(__name__)

CHARACTER_DESTINATION = "/Game/Characters"
PROP_DESTINATION = "/Game/Props"
ANIMATION_DESTINATION = "/Game/Animations"

RIGGED_ASSET_TAG = "LoS_02_rigged_asset"

MANIFEST_FILENAME = "manifest.json"
MANIFEST_SCHEMA_VERSION = 1


def natural_sort_key(value: str) -> list[str | int]:
    return [
        int(part) if part.isdigit() else part.lower()
        for part in re.split(r"(\d+)", value)
    ]


def get_rig_source(asset: Asset) -> Path:
    """Resolve the FBX produced by Lantern's rig publisher."""

    paths = paths_for_asset(asset)

    return paths.rig_path / f"{asset.name}.fbx"


def get_animation_directory(shot: Shot) -> Path:
    """Resolve the shot's published FBX directory."""

    return get_production_path() / shot.shot_path / "anim" / "fbx"


def get_animation_manifest_path(shot: Shot) -> Path:
    """Resolve the shot's animation manifest."""

    return get_animation_directory(shot) / MANIFEST_FILENAME


def read_animation_manifest(
    shot: Shot,
) -> list[dict[str, Any]]:
    """Read all registered animations belonging to a shot."""

    path = get_animation_manifest_path(shot)

    if not path.is_file():
        return []

    data = json.loads(path.read_text(encoding="utf-8"))

    if not isinstance(data, dict):
        raise ValueError("Expected a manifest dictionary.")

    if data.get("schema_version") != MANIFEST_SCHEMA_VERSION:
        raise ValueError("Unsupported manifest schema.")

    if data.get("shot") != shot.code:
        raise ValueError("Manifest shot does not match the production shot.")

    animations = data.get("animations")

    if not isinstance(animations, list):
        raise ValueError("Invalid manifest animation list.")

    names: set[str] = set()

    for animation in animations:
        if not isinstance(animation, dict):
            raise ValueError("Invalid animation metadata.")

        name = animation.get("name")

        if not isinstance(name, str) or not re.fullmatch(r"[A-Za-z0-9_-]+", name):
            raise ValueError(f"Invalid animation name: {name!r}")

        key = name.casefold()

        if key in names:
            raise ValueError(f"Duplicate animation name: {name!r}")

        names.add(key)

    return sorted(  # type:ignore
        animations,
        key=lambda animation: natural_sort_key(animation["name"]),
    )


def validate_animation_metadata(
    data: dict[str, Any],
    shot: Shot,
) -> None:
    """Validate an individual manifest animation entry."""

    for field in ("name", "character", "namespace", "shot"):
        value = data.get(field)

        if not isinstance(value, str) or not value.strip():
            raise ValueError(f"Invalid metadata field: {field}")

    if data["shot"] != shot.code:
        raise ValueError("Animation belongs to a different shot.")

    frame_range = data.get("frame_range")

    if not isinstance(frame_range, dict):
        raise ValueError("Missing animation frame range.")

    start = frame_range.get("start")
    end = frame_range.get("end")

    if type(start) is not int or type(end) is not int:
        raise ValueError("Invalid animation frame range.")

    if start > end:
        raise ValueError("Animation frame range is reversed.")

    if type(data.get("export_start")) is not int:
        raise ValueError("Invalid export start frame.")

    if type(data.get("export_model")) is not bool:
        raise ValueError("Invalid export model setting.")

    for field in ("character_code", "subshot", "instance"):
        value = data.get(field)

        if value is not None:
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"Invalid metadata field: {field}")

    character_code = data.get("character_code")

    if character_code is not None:
        if not re.fullmatch(r"[A-Z0-9]+", character_code):
            raise ValueError(f"Invalid character code: {character_code!r}")


class LanternCatalog:
    """Provide production data to Unreal-shop."""

    def __init__(
        self,
        connection: ShotGrid | None = None,
    ):
        self._conn = connection

    @property
    def connection(self) -> ShotGrid:
        if self._conn is None:
            self._conn = ShotGrid.connect(DB_Config)

        return self._conn

    def get_rig_assets(self) -> list[Asset]:
        """Discover characters and rigged props."""

        characters = self.connection.find_assets(
            type="Character",
        )

        props = self.connection.find_assets(
            tags={RIGGED_ASSET_TAG},
        )

        assets = {asset.id: asset for asset in [*characters, *props]}

        return sorted(
            assets.values(),
            key=lambda asset: natural_sort_key(asset.name),
        )

    def create_rig_entry(self, asset: Asset) -> RigEntry:
        """Convert a ShotGrid asset into an importer entry."""

        asset_type: AssetType = "character" if asset.type == "Character" else "prop"

        destination = (
            CHARACTER_DESTINATION if asset_type == "character" else PROP_DESTINATION
        )

        return RigEntry(
            name=asset.name,
            display_name=asset.display_name,
            source=get_rig_source(asset),
            destination=destination,
            asset_type=asset_type,
            character_code=asset.character_code,
        )

    def get_rigs(self) -> list[RigEntry]:
        """Return all available production rig entries."""

        rigs = [self.create_rig_entry(asset) for asset in self.get_rig_assets()]

        names = [rig.name.casefold() for rig in rigs]

        if len(names) != len(set(names)):
            raise ValueError("Multiple production rigs share the same name.")

        used_codes: dict[str, str] = {}

        for rig in rigs:
            code = rig.resolved_character_code  # type:ignore

            if code in used_codes:
                raise ValueError(
                    f"Duplicate character code {code!r}: "
                    f"{used_codes[code]!r} and {rig.name!r}. "
                    "Assign a unique Pipe Name in ShotGrid."
                )

            used_codes[code] = rig.name

        log.info(
            "Discovered %d production rigs.",
            len(rigs),
        )

        return rigs

    def get_shots(self) -> list[Shot]:
        """Return all active production shots."""

        return sorted(
            self.connection.find_shots(),
            key=lambda shot: natural_sort_key(shot.code or ""),
        )

    def create_animation_entry(
        self,
        shot: Shot,
        metadata: dict[str, Any],
        rigs: dict[str, RigEntry],
    ) -> AnimationEntry:
        """Convert a manifest animation into an importer entry."""

        validate_animation_metadata(metadata, shot)

        character = normalize_display_name(metadata["character"])

        if character not in rigs:
            raise ValueError(f"Unknown production rig: {character}")

        rig = rigs[character]

        name = metadata["name"]

        source = get_animation_directory(shot) / f"{name}.fbx"

        if not source.is_file():
            raise FileNotFoundError(f"Published FBX does not exist: {source}")

        if source.stat().st_size == 0:
            raise ValueError(f"Published FBX is empty: {source}")

        sequence = (
            shot.sequence.code if shot.sequence is not None else None
        ) or "Unassigned"

        shot_name = metadata["shot"]
        frame_range = metadata["frame_range"]

        character_code = metadata.get("character_code") or rig.resolved_character_code  # type:ignore

        return AnimationEntry(
            name=name,
            sequence=sequence,
            character=character,
            source=source,
            destination=(f"{ANIMATION_DESTINATION}/" f"{sequence}/{shot_name}"),
            shot=shot_name,
            namespace=metadata["namespace"],
            frame_start=frame_range["start"],
            frame_end=frame_range["end"],
            export_start=metadata["export_start"],
            export_model=metadata["export_model"],
            character_code=character_code,
            subshot=metadata.get("subshot"),
            instance=metadata.get("instance"),
        )

    def get_animations(self) -> list[AnimationEntry]:
        """Discover published animations using shot manifests."""

        rigs = {rig.name: rig for rig in self.get_rigs()}

        entries: list[AnimationEntry] = []

        shots = self.get_shots()

        log.info(
            "Discovered %d production shots.",
            len(shots),
        )

        for shot in shots:
            if not shot.code:
                continue

            try:
                animations = read_animation_manifest(shot)

            except (OSError, ValueError, KeyError, TypeError) as exc:
                log.warning(
                    "Skipping manifest %s: %s",
                    get_animation_manifest_path(shot),
                    exc,
                )

                continue

            if animations:
                log.info(
                    "Found %d published animations for %s.",
                    len(animations),
                    shot.code,
                )

            for metadata in animations:
                try:
                    entry = self.create_animation_entry(
                        shot=shot,
                        metadata=metadata,
                        rigs=rigs,
                    )

                    entries.append(entry)

                except (OSError, ValueError, KeyError, TypeError) as exc:
                    log.warning(
                        "Skipping animation %s in shot %s: %s",
                        metadata.get("name"),
                        shot.code,
                        exc,
                    )

        paths = [entry.asset_path.casefold() for entry in entries]

        if len(paths) != len(set(paths)):
            raise ValueError(
                "Multiple animations resolve to the same " "Unreal asset path."
            )

        log.info(
            "Discovered %d published animations.",
            len(entries),
        )

        return entries
