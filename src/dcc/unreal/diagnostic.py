"""Inspect Lantern's Unreal production catalog."""

import logging

from .bootstrap import initialize


def main() -> None:
    initialize()

    from .catalog import LanternCatalog

    logging.basicConfig(level=logging.INFO)

    catalog = LanternCatalog()

    rigs = catalog.get_rigs()
    animations = catalog.get_animations()

    print("\n=== PRODUCTION RIGS ===\n")

    for rig in rigs:
        published = rig.source is not None and rig.source.is_file()

        print(f"Name: {rig.name}")
        print(f"Display: {rig.label}")
        print(f"Type: {rig.asset_type}")
        print(f"Source: {rig.source}")
        print(f"Destination: {rig.asset_path}")
        print(f"Published: {published}")
        print()

    print("\n=== PRODUCTION ANIMATIONS ===\n")

    for animation in animations:
        print(f"Name: {animation.name}")
        print(f"Sequence: {animation.sequence}")
        print(f"Character: {animation.character}")
        print(f"Source: {animation.source}")
        print(f"Destination: {animation.asset_path}")
        print()

    print(f"Total rigs: {len(rigs)}")
    print(f"Total animations: {len(animations)}")


if __name__ == "__main__":
    main()
