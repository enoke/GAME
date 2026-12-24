from __future__ import annotations

import argparse
import sys
import time

from . import cache, materials
from .compose import package
from .sources import geocode


def main(argv: list[str] | None = None) -> int:
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", line_buffering=True)
    parser = argparse.ArgumentParser(prog="worldgen", description="Build a walkable scene from a place name or 'lat, lon'.")
    commands = parser.add_subparsers(dest="command", required=True)
    build = commands.add_parser("build", help="download the data and write a scene package")
    build.add_argument("place")
    commands.add_parser("materials", help="download the ground textures that all scenes share")
    args = parser.parse_args(argv)
    started = time.time()
    if args.command == "materials":
        materials.install()
        return 0
    try:
        folder = package.build(geocode.find(args.place))
    except (LookupError, ValueError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 2
    cache.prune()
    print(f"done in {time.time() - started:.1f} s: {folder}")
    return 0
