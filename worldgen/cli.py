from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

from . import cache, materials
from .compose import package
from .sources import geocode, osm_extract


def main(argv: list[str] | None = None) -> int:
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", line_buffering=True)
    parser = argparse.ArgumentParser(prog="worldgen", description="Build a walkable scene from a place name or 'lat, lon'.")
    commands = parser.add_subparsers(dest="command", required=True)
    build = commands.add_parser("build", help="download the data and write a scene package")
    build.add_argument("place")
    build.add_argument("--at", metavar="LAT,LON", help="use this position and take the place only as a name")
    models = commands.add_parser("models", help="build only the buildings and landmarks of a finished scene again")
    models.add_argument("scene", help="folder name in data/scenes")
    models.add_argument("--only", default="", help="build only these: module names of landmarks, or buildings, separated by commas")
    trees = commands.add_parser("trees", help="plant the trees of a finished scene again")
    trees.add_argument("scene", help="folder name in data/scenes")
    cut = commands.add_parser("maps", help="cut a local copy of the map from a country file (.osm.pbf)")
    cut.add_argument("file")
    cut.add_argument("bounds", help="west,south,east,north in degrees")
    region = commands.add_parser("region", help="build whole cities or counties, square by square")
    region.add_argument("name", help="name of the region")
    region.add_argument("areas", nargs="*", help="cities or counties that belong to it; needed the first time")
    region.add_argument("--only", default="", help="build only these areas now, separated by commas")
    region.add_argument("--squares", default="", help="build only these squares again: column,row;column,row")
    region.add_argument("--force", action="store_true", help="build finished squares again")
    commands.add_parser("materials", help="download the ground textures that all scenes share")
    commands.add_parser("plants", help="grow the trees that all scenes share")
    args = parser.parse_args(argv)
    started = time.time()
    if args.command == "materials":
        materials.install()
        return 0
    if args.command == "plants":
        from . import plants

        plants.install()
        return 0
    if args.command == "models":
        package.refresh(args.scene, args.only)
        print(f"done in {time.time() - started:.1f} s")
        return 0
    if args.command == "trees":
        package.replant(args.scene)
        print(f"done in {time.time() - started:.1f} s")
        return 0
    if args.command == "region":
        from .region import build as regions

        chosen = [tuple(int(v) for v in s.split(",")) for s in args.squares.split(";") if s]
        regions.build(args.name, args.areas, [a for a in args.only.split(",") if a] or None, chosen or None, args.force)
        print(f"done in {time.time() - started:.1f} s")
        return 0
    if args.command == "maps":
        osm_extract.cut(Path(args.file), [float(v) for v in args.bounds.split(",")])
        print(f"done in {time.time() - started:.1f} s")
        return 0
    try:
        folder = package.build(geocode.named(args.place, args.at) if args.at else geocode.find(args.place))
    except (LookupError, ValueError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 2
    cache.prune()
    print(f"done in {time.time() - started:.1f} s: {folder}")
    return 0
