from __future__ import annotations

import logging

import maya.cmds as mc

from core.struct.timeline import Timeline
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

        shot = self._conn.get_shot(code=shot_codes[0])

        timeline = Timeline.from_shot(
            shot,
            preroll_duration=55,
        )

        export_directory = get_production_path() / shot.shot_path / "anim" / "fbx"

        try:
            characters = self._get_characters()

        except Exception as error:
            log.exception("Failed to resolve character information.")

            dialog = MessageDialog(
                self._window,
                str(error),
            )
            dialog.exec_()
            return None

        publish_context = PublishContext(
            shot_name=shot.code,  # type:ignore
            export_directory=export_directory,
            frame_range=FrameRange(
                start=int(timeline.start),
                end=int(timeline.end),
            ),
            characters=characters,
        )

        return show(publish_context=publish_context)


def publish():
    """Launch the FBX animation publisher."""
    return FBXAnimPublisher().show()
