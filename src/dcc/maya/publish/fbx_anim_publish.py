from __future__ import annotations

import logging

import maya.cmds as mc

from core.ui import MessageDialog
from core.util.paths import get_production_path

from yrig.ue.anim_exporter.models import (
    CharacterInfo,
    FrameRange,
    PublishContext,
)
from yrig.ue.anim_exporter.ui import show

from .publisher import Publisher

log = logging.getLogger(__name__)


class FBXAnimPublisher(Publisher):
    _PUBLISH_KIND = "anim"

    def __init__(self):
        super().__init__(use_sg_entity=False)

    def _get_characters(self) -> dict[str, CharacterInfo]:
        """Supply production character information to yrig."""

        assets = self._conn.find_assets(type="Character")

        characters: dict[str, CharacterInfo] = {}
        used_codes: dict[str, str] = {}

        for asset in assets:
            name = asset.name
            code = asset.character_code

            if code in used_codes:
                raise ValueError(
                    f"Duplicate character code {code!r}: "
                    f"{used_codes[code]!r} and {name!r}. "
                    "Assign a unique Pipe Name in ShotGrid."
                )

            used_codes[code] = name

            characters[name] = CharacterInfo(
                name=name,
                character_code=code,
            )

        return characters

    def show(self):
        """Open the yrig FBX animation publisher."""

        shot_codes = mc.fileInfo("code", query=True)

        if not shot_codes:
            error = MessageDialog(
                self._window,
                "Error: could not detect shot code.",
            )
            error.exec_()
            return None

        try:
            shot = self._conn.get_shot(code=shot_codes[0])

            if not shot.code:
                raise ValueError("Shot is missing its production code.")

            start, end = shot.frame_range

            frame_range = FrameRange(
                start=start,
                end=end,
            )

            frame_range.validate()

            characters = self._get_characters()

            export_directory = get_production_path() / shot.shot_path / "anim" / "fbx"

            publish_context = PublishContext(
                shot_name=shot.code,
                export_directory=export_directory,
                frame_range=frame_range,
                characters=characters,
            )

        except Exception as error:
            log.exception("Failed to resolve animation publish context.")

            dialog = MessageDialog(
                self._window,
                str(error),
            )
            dialog.exec_()
            return None

        return show(publish_context=publish_context)


def publish():
    """Launch the FBX animation publisher."""
    return FBXAnimPublisher().show()
