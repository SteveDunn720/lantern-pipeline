"""Validate Lantern's Unreal Python runtime."""

from __future__ import annotations

import importlib
import logging
import platform
import sys
from dataclasses import dataclass

from .bootstrap import initialize

log = logging.getLogger(__name__)


@dataclass(frozen=True)
class DependencyStatus:
    name: str
    available: bool
    location: str | None = None
    error: str | None = None


REQUIRED_MODULES = (
    "attrs",
    "cattrs",
    "shotgun_api3",
    "PySide6",
    "Qt",
    "env",
    "env_sg",
    "core.shotgrid",
    "core.asset",
    "core.util.paths",
    "unreal_shop",
    "unreal_shop.ui.catalog",
)


def is_unreal() -> bool:
    """Return whether we are running inside Unreal Editor."""

    try:
        import unreal
    except ImportError:
        return False

    return hasattr(unreal, "get_editor_subsystem")


def check_module(name: str) -> DependencyStatus:
    """Check whether a Python module can be imported."""

    try:
        module = importlib.import_module(name)

    except Exception as exc:
        return DependencyStatus(
            name=name,
            available=False,
            error=str(exc),
        )

    return DependencyStatus(
        name=name,
        available=True,
        location=getattr(module, "__file__", None),
    )


def check_dependencies() -> list[DependencyStatus]:
    """Check the dependencies required by the importer."""

    initialize()

    return [check_module(name) for name in REQUIRED_MODULES]


def validate_runtime(
    *,
    require_unreal: bool = True,
) -> None:
    """Raise an error if the runtime is incomplete."""

    if require_unreal and not is_unreal():
        raise RuntimeError("This tool must be launched inside Unreal Editor.")

    missing = [status for status in check_dependencies() if not status.available]

    if missing:
        details = "\n".join(f"{status.name}: {status.error}" for status in missing)

        raise RuntimeError("Lantern's Python environment is incomplete:\n" + details)


def print_runtime() -> None:
    """Print runtime information for troubleshooting."""

    print("\n=== LANTERN UNREAL RUNTIME ===\n")

    print(f"Platform: {platform.system()}")
    print(f"Python: {sys.version}")
    print(f"Executable: {sys.executable}")
    print(f"Inside Unreal: {is_unreal()}")

    print("\n=== DEPENDENCIES ===\n")

    for status in check_dependencies():
        if status.available:
            print(f"[OK] {status.name}")
            print(f"     {status.location}")

        else:
            print(f"[FAILED] {status.name}")
            print(f"         {status.error}")


if __name__ == "__main__":
    print_runtime()
