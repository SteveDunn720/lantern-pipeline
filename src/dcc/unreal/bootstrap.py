"""Configure Unreal-shop module discovery."""

import sys
from pathlib import Path


UNREAL_SHOP_ROOT = Path(__file__).resolve().parent / "third_party" / "Unreal-shop"


def initialize() -> None:
    """Register Unreal-shop on the Python search path."""

    if not UNREAL_SHOP_ROOT.is_dir():
        raise FileNotFoundError(
            f"Unreal-shop submodule not found: " f"{UNREAL_SHOP_ROOT}"
        )

    path = str(UNREAL_SHOP_ROOT)

    if path not in sys.path:
        sys.path.insert(0, path)
