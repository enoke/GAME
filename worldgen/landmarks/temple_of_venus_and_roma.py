"""Remains of the Temple of Venus and Roma, west of the Colosseum.

The map gives the place and the footprint of every standing column and of the brick walls.
Their heights are not published anywhere that could be found: the columns follow the usual
proportion of ten times their width, the walls are an estimate.
"""

from __future__ import annotations

import numpy as np
from shapely.geometry import Polygon

from ..mesh import Mesh

NAME = "維納斯與羅馬神廟遺跡"
POSITION = (41.8908, 12.4899)
SOURCES = [
    {"source": "OpenStreetMap", "license": "ODbL 1.0", "credit": "© OpenStreetMap contributors", "url": "https://www.openstreetmap.org/relation/1841091"},
    {"source": "Wikipedia, Tempio di Venere e Roma (columns of the portico set up again 1933-1935)", "license": "facts only", "credit": "Wikipedia contributors", "url": "https://it.wikipedia.org/wiki/Tempio_di_Venere_e_Roma"},
]
REACH = 75.0  # half the podium of 145 by 100 m, with a margin
WALL, BASE = 13.0, 1.0
GRANITE, MARBLE, BRICK, TUFA = (0.29, 0.28, 0.265), (0.48, 0.45, 0.39), (0.315, 0.21, 0.135), (0.25, 0.205, 0.15)

_place: "tuple | None" = None  # set by site(), which the scene builder calls before replaces()


def _kind(feature: dict, place) -> str | None:
    """Which part of the ruin a building of the map is: column, wall or base."""
    if place is None or feature["kind"] not in ("building", "building:part") or feature["shape"] != "area":
        return None
    points = np.asarray(feature["points"], float)
    if feature["tags"].get("name") == "Base del Colosso di Nerone":
        return "base"
    if np.abs(points.mean(0) - place).max() > REACH:
        return None
    size = np.ptp(points, axis=0).max()
    if size < 2.0 and len(points) > 8:
        return "column"
    middle = points.mean(0) - place
    return "wall" if size > 35 and len(points) > 30 and np.hypot(*middle) < 25 else None


def replaces(feature: dict) -> bool:
    return _kind(feature, _place) is not None


def site(frame, ground, features) -> list[dict]:
    global _place
    _place = tuple(float(v) for v in frame.to_local(*POSITION))
    return []


def build(frame, ground, features) -> Mesh:
    place = tuple(float(v) for v in frame.to_local(*POSITION))
    mesh, random = Mesh(), np.random.default_rng(135)
    for feature in features:
        kind = _kind(feature, place)
        if kind is None:
            continue
        points = np.asarray(feature["points"], float)
        x, y = points.mean(0)
        foot = float(np.min(ground(points[:, 0], points[:, 1])))
        if kind == "column":
            r = float(np.ptp(points, axis=0).mean()) / 2
            tall = 20 * r * (1.0 if random.random() < 0.55 else random.uniform(0.45, 0.8))
            whole, tone = tall > 19 * r, tuple(c * random.uniform(0.9, 1.1) for c in GRANITE)
            mesh.box((x, y, foot - 0.5), (2.7 * r, 2.7 * r, 0.95), "marble", MARBLE, heading=20)
            mesh.lathe((x, y, foot + 0.45), [(1.3 * r, 0), (1.32 * r, 0.15), (1.1 * r, 0.27), (1.18 * r, 0.4), (r, 0.5)], "marble", MARBLE, segments=18)
            top = tall - (2.2 * r if whole else 0)
            mesh.lathe((x, y, foot + 0.45), [(r, 0.5), (r, tall * 0.3), (0.88 * r, top)] + ([] if whole else [(0, top + 0.03)]), "stone", tone, segments=18)
            if whole:
                mesh.lathe((x, y, foot + 0.45), [(0.88 * r, top), (0.92 * r, top + 0.6 * r), (1.2 * r, top + 1.1 * r), (1.0 * r, top + 1.15 * r), (1.4 * r, top + 2.0 * r), (0, top + 2.02 * r)], "marble", MARBLE, segments=14)
        elif kind == "wall":
            mesh.prism(points[:-1], foot - 1.0, foot + WALL, "brick", BRICK, top="stone", top_colour=TUFA)
        else:
            mesh.prism(points[:-1], foot - 1.0, float(np.max(ground(points[:, 0], points[:, 1]))) + BASE, "stone_blocks", TUFA)
    return mesh
