"""Preview Lantern's Unreal importer outside Unreal."""

import logging
import sys

from .bootstrap import initialize


def main() -> int:
    initialize()

    from PySide6.QtWidgets import QApplication

    from unreal_shop.backend.mock import MockBackend
    from unreal_shop.ui.browser import show

    from .catalog import LanternCatalog

    logging.basicConfig(level=logging.INFO)

    catalog = LanternCatalog()

    rigs = catalog.get_rigs()
    animations = catalog.get_animations()

    app = QApplication.instance()

    if app is None:
        app = QApplication(sys.argv)

    backend = MockBackend(
        validate_sources=True,
    )

    window = show(
        rigs=rigs,
        animations=animations,
        backend=backend,
        live_thumbnails=False,
    )

    window.show()

    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
