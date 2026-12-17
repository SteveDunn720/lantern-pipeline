"""Lantern integration for the batch FBX animation publisher."""

from __future__ import annotations

import logging

from core.shot import maya_anim_stream, shot_owner_for
from core.ui import MessageDialog

from yrig.ue.anim_exporter.batch.manifest import refresh_manifest
from yrig.ue.anim_exporter.batch.models import BatchShot

from .fbx_anim_publish import FBXAnimPublisher

log = logging.getLogger(__name__)


class FBXBatchPublisher(FBXAnimPublisher):
    """Provide Lantern production data to the batch publisher."""

    def get_batch_shots(self) -> list[BatchShot]:
        """Discover production shots without opening Maya scenes."""

        characters = self._get_characters()

        results: list[BatchShot] = []

        for shot in self._conn.find_shots():
            if not shot.code:
                continue

            try:
                stream = maya_anim_stream(
                    shot,
                    owner=shot_owner_for(shot),
                )

                context = self.get_publish_context(
                    shot=shot,
                    characters=characters,
                )

                sequence = (
                    shot.sequence.code if shot.sequence is not None else None
                ) or "Unassigned"

                batch_shot = BatchShot(
                    name=shot.code,
                    sequence=sequence,
                    scene_path=stream.working_path,
                    publish_context=context,
                )

                refresh_manifest(batch_shot)

                results.append(batch_shot)

            except Exception as error:
                log.warning(
                    "Skipping shot %s: %s",
                    shot.code,
                    error,
                )

        return sorted(
            results,
            key=lambda shot: (
                shot.sequence.casefold(),
                shot.name.casefold(),
            ),
        )

    def show(self):
        """Launch the batch animation publisher."""

        from yrig.ue.anim_exporter.batch.ui import show

        try:
            shots = self.get_batch_shots()

        except Exception as error:
            log.exception("Failed to discover batch shots.")

            dialog = MessageDialog(
                self._window,
                str(error),
            )
            dialog.exec_()
            return None

        return show(
            shots=shots,
            parent=self._window,
        )


def publish():
    """Launch the Lantern batch publisher."""

    return FBXBatchPublisher().show()
