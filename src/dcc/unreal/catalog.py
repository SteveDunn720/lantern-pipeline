from __future__ import annotations

import logging
import re

from env_sg import DB_Config

from core.asset import paths_for_asset
from core.shotgrid import ShotGrid

from unreal_shop.ui.catalog import RigEntry

log = logging.getLogger(__name__)

CHARACTER_DESTINATION = "/Game/Characters"
PROP_DESTINATION = "/Game/Props"

RIGGED_ASSET_TAG = "LoS_02_rigged_asset"


def natural_sort_key(value: str):
    """Sort names containing numbers in natural order."""
    return [
        int(part) if part.isdigit() else part.lower()
        for part in re.split(r"(\d+)", value)
    ]


class LanternCatalog:
    """Provide Lantern production information to Unreal-shop."""

    def __init__(self):
        self._conn: ShotGrid | None = None

    @property
    def connection(self) -> ShotGrid:
        """Return the production database connection."""
        if self._conn is None:
            self._conn = ShotGrid.connect(DB_Config)

        return self._conn

    def get_rigs(self) -> list[RigEntry]:
        """Return characters and rigged props from ShotGrid."""
        characters = self.connection.find_assets(
            type="Character",
        )

        props = self.connection.find_assets(
            tags={RIGGED_ASSET_TAG},
        )

        entries: dict[str, RigEntry] = {}

        for assets, destination in (
            (characters, CHARACTER_DESTINATION),
            (props, PROP_DESTINATION),
        ):
            for asset in assets:
                if asset.name in entries:
                    continue

                paths = paths_for_asset(asset)

                source = paths.rig_path / f"{asset.name}.fbx"

                entries[asset.name] = RigEntry(
                    name=asset.name,
                    source=source,
                    destination=destination,
                )

        rigs = sorted(
            entries.values(),
            key=lambda entry: natural_sort_key(entry.name),
        )

        log.info(f"Discovered {len(rigs)} production rigs.")

        return rigs
