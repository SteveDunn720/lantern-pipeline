from __future__ import annotations

import logging

import maya.cmds as mc

from core.util.paths import get_production_path
from core.struct.timeline import Timeline
from core.ui import MessageDialog

from yrig.ue.anim_exporter.models import (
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

        publish_context = PublishContext(
            shot_name=shot.code,  # type:ignore
            export_directory=export_directory,
            frame_range=FrameRange(
                start=int(timeline.start),
                end=int(timeline.end),
            ),
        )

        return show(publish_context=publish_context)  # type:ignore


def publish():
    """Launch the FBX animation publisher."""
    return FBXAnimPublisher().show()
