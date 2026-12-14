"""Adapt Lantern production data for Unreal-shop."""

from __future__ import annotations

import logging
import re
from pathlib import Path

from env_sg import DB_Config

from core.asset import paths_for_asset
from core.shotgrid import Asset, Shot, ShotGrid
from core.util.paths import get_production_path

from unreal_shop.types import AssetType
from unreal_shop.ui.catalog import AnimationEntry, RigEntry

import json

from core.shotgrid import normalize_display_name

log = logging.getLogger(__name__)

CHARACTER_DESTINATION = "/Game/Characters"
PROP_DESTINATION = "/Game/Props"
ANIMATION_DESTINATION = "/Game/Animations"

RIGGED_ASSET_TAG = "LoS_02_rigged_asset"


def natural_sort_key(value: str):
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


def get_animation_files(shot: Shot) -> list[Path]:
    """Discover published animation FBXs."""

    directory = get_animation_directory(shot)

    if not directory.is_dir():
        return []

    return sorted(
        (
            path
            for path in directory.iterdir()
            if path.is_file() and path.suffix.lower() == ".fbx"
        ),
        key=lambda path: natural_sort_key(path.name),
    )


def read_animation_metadata(fbx_path: Path) -> dict:
    """Read and validate a published animation's metadata."""

    metadata_path = fbx_path.with_suffix(".json")

    data = json.loads(metadata_path.read_text(encoding="utf-8"))

    if not isinstance(data, dict):
        raise ValueError("Expected a metadata dictionary.")

    if data.get("schema_version") != 1:
        raise ValueError("Unsupported metadata schema.")

    for field in ("name", "character", "namespace", "shot"):
        value = data.get(field)

        if not isinstance(value, str) or not value.strip():
            raise ValueError(f"Invalid metadata field: {field}")

    if data["name"] != fbx_path.stem:
        raise ValueError("Metadata name does not match the FBX filename.")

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

    return data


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

        # Deduplicate by ShotGrid ID.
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
        )

    def get_rigs(self) -> list[RigEntry]:
        """Return all available production rig entries."""

        rigs = [self.create_rig_entry(asset) for asset in self.get_rig_assets()]

        names = [rig.name.casefold() for rig in rigs]

        if len(names) != len(set(names)):
            raise ValueError("Multiple production rigs share the same name.")

        log.info("Discovered %d production rigs.", len(rigs))

        return rigs

    def get_shots(self) -> list[Shot]:
        """Return all active production shots."""

        return sorted(
            self.connection.find_shots(),
            key=lambda shot: natural_sort_key(shot.code or ""),
        )

    def get_animations(self) -> list[AnimationEntry]:
        """Discover published animations using export metadata."""

        rigs = {rig.name: rig for rig in self.get_rigs()}

        entries: list[AnimationEntry] = []

        for shot in self.get_shots():
            if not shot.code:
                continue

            sequence = (
                shot.sequence.code if shot.sequence is not None else None
            ) or "Unassigned"

            for source in get_animation_files(shot):
                try:
                    metadata = read_animation_metadata(source)

                    character = normalize_display_name(metadata["character"])

                    if character not in rigs:
                        raise ValueError(f"Unknown production rig: {character}")

                    if metadata["shot"] != shot.code:
                        raise ValueError(
                            "Metadata shot does not match " "the production shot."
                        )

                    frame_range = metadata["frame_range"]

                    entry = AnimationEntry(
                        name=source.stem,
                        sequence=sequence,
                        character=character,
                        source=source,
                        destination=(
                            f"{ANIMATION_DESTINATION}/" f"{sequence}/{shot.code}"
                        ),
                        shot=shot.code,
                        namespace=metadata["namespace"],
                        frame_start=frame_range["start"],
                        frame_end=frame_range["end"],
                        export_start=metadata["export_start"],
                        export_model=metadata["export_model"],
                    )

                    entries.append(entry)

                except (OSError, ValueError, KeyError, TypeError) as exc:
                    log.warning(
                        "Skipping animation %s: %s",
                        source,
                        exc,
                    )

        log.info(
            "Discovered %d published animations.",
            len(entries),
        )

        return entries
