import logging
import sys
from pathlib import Path

log = logging.getLogger(__name__)

UNREAL_ROOT = Path(__file__).resolve().parent

UNREAL_SHOP_ROOT = UNREAL_ROOT / "third_party" / "Unreal-shop"

DEPENDENCIES_ROOT = UNREAL_ROOT / "dependencies"


def _add_python_path(path: Path) -> None:
    """Add a directory to the Python import path."""
    if not path.is_dir():
        raise FileNotFoundError(path)

    path_str = str(path)

    if path_str not in sys.path:
        sys.path.insert(0, path_str)

        log.info(f"Added Python path: {path}")


def initialize() -> None:
    """Initialize the Lantern Unreal environment."""
    _add_python_path(UNREAL_SHOP_ROOT)

    if DEPENDENCIES_ROOT.is_dir():
        _add_python_path(DEPENDENCIES_ROOT)

    log.info("Initialized Lantern Unreal environment.")


def show_importer():
    """Launch the Unreal-shop production importer."""
    initialize()

    from unreal_shop.ui.browser import show

    return show()
