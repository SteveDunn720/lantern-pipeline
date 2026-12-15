"""Configure the Python environment for Lantern's Unreal tools."""

from __future__ import annotations

import os
import sys
from pathlib import Path
import platform

UNREAL_ROOT = Path(__file__).resolve().parent
SRC_ROOT = UNREAL_ROOT.parents[1]
REPO_ROOT = SRC_ROOT.parent

UNREAL_SHOP_ROOT = UNREAL_ROOT / "third_party" / "Unreal-shop"

PYTHON_VERSION = f"py{sys.version_info.major}{sys.version_info.minor}"

PLATFORM_NAME = {
    "Windows": "win64",
    "Linux": "linux64",
}.get(platform.system(), platform.system().lower())

DEPENDENCIES_ROOT = (
    REPO_ROOT / "dependencies" / "unreal" / f"{PLATFORM_NAME}_{PYTHON_VERSION}"
)


def add_python_path(
    path: Path,
    *,
    required: bool = True,
) -> None:
    """Register a directory on the Python search path."""

    if not path.is_dir():
        if required:
            raise FileNotFoundError(f"Python directory does not exist: {path}")

        return

    path_string = str(path.resolve())

    if path_string not in sys.path:
        sys.path.insert(0, path_string)


def initialize(
    dependencies_path: Path | None = None,
) -> None:
    """Configure Lantern and Unreal-shop module discovery."""

    add_python_path(SRC_ROOT)
    add_python_path(UNREAL_SHOP_ROOT)

    if dependencies_path is None:
        override = os.environ.get("LANTERN_UNREAL_DEPENDENCIES")

        dependencies_path = Path(override) if override else DEPENDENCIES_ROOT

    add_python_path(
        dependencies_path,
        required=False,
    )
