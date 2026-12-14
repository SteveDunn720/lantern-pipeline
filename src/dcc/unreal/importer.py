"""Launch Lantern's production importer inside Unreal."""

from .bootstrap import initialize


def show():
    initialize()

    from unreal_shop.backend.unreal import UnrealBackend
    from unreal_shop.ui.browser import show as show_browser

    from .catalog import LanternCatalog

    catalog = LanternCatalog()

    return show_browser(
        rigs=catalog.get_rigs(),
        animations=catalog.get_animations(),
        backend=UnrealBackend(),
        live_thumbnails=True,
    )
