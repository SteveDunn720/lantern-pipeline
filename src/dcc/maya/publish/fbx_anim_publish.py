from __future__ import annotations

from yrig.ue.anim_exporter.ui import (
    AnimationPublisherUI,
    show,
)


def publish() -> AnimationPublisherUI:
    """Open the FBX animation publisher."""
    return show()
