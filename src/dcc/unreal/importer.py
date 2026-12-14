"""Launch Lantern's production importer inside Unreal."""

from __future__ import annotations

import logging

from .bootstrap import initialize
from .runtime import validate_runtime

log = logging.getLogger(__name__)


def show(
    *,
    live_thumbnails: bool = False,
):
    """Launch the production importer."""

    initialize()
    validate_runtime(require_unreal=True)

    from unreal_shop.backend.unreal import UnrealBackend
    from unreal_shop.ui.browser import show as show_browser

    from .catalog import LanternCatalog

    catalog = LanternCatalog()

    rigs = catalog.get_rigs()
    animations = catalog.get_animations()

    log.info(
        "Launching production importer with " "%d rigs and %d animations.",
        len(rigs),
        len(animations),
    )

    return show_browser(
        rigs=rigs,
        animations=animations,
        backend=UnrealBackend(),
        live_thumbnails=live_thumbnails,
    )
