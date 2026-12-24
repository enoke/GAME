"""Jingxin Lake in the science park: a stone edge, benches along the path and pavilions at the water.

The shore and the shelters come from the map; the shape of the pavilions is a plain one of my own, not a copy of the real ones.
"""

from __future__ import annotations

import numpy as np
from shapely.geometry import Point

from ..mesh import Mesh
from . import _coast as C

NAME = "靜心湖"
POSITION = (24.77969, 121.01264)
VIEW = ((24.77870, 121.01215), (24.78010, 121.01290))
FLOODLIGHT = 0.2
SOURCES = [{**C.MAP, "url": "https://www.openstreetmap.org/way/92837410"}]
NARROW = 6.0  # half the width of the gaps that lakes.py closes
ROOF, POST = (0.20, 0.07, 0.04), (0.20, 0.12, 0.07)


def replaces(feature: dict) -> bool:
    return False


def _lake(features):
    found = [f for f in C.named(features, NAME, "natural") if f["shape"] == "area"]
    return C.polygon(found[0]) if found else None


def _bank(lake, away: float) -> np.ndarray:
    """Points all around the lake, a little outside the water."""
    shore = np.array([lake.exterior.interpolate(d).coords[0] for d in np.arange(0, lake.exterior.length, 3.0)])
    shore = np.vstack([shore, shore[:1]]) if lake.exterior.is_ccw else np.vstack([shore[::-1], shore[-1:]])
    return shore - C.sides(shore) * away


def site(frame, ground, features) -> list[dict]:
    """The causeway to the island. It is only 8 m wide, and a gap that narrow counts as water when the lake gets its bed."""
    lake = _lake(features)
    if lake is None:
        return []
    bank = _bank(lake, 3.0)
    level = float(np.percentile(ground(bank[:, 0], bank[:, 1]), 40))
    gaps = lake.buffer(NARROW).buffer(-NARROW).difference(lake)
    parts = [g for g in getattr(gaps, "geoms", [gaps]) if g.area > 150]
    return [{"ring": np.asarray(part.exterior.coords)[:, :2].tolist(), "height": level, "fade": 2.0} for part in parts]


def _pavilion(mesh: Mesh, x: float, y: float, z: float, sides: int = 6, radius: float = 2.7) -> None:
    """Posts on a round stone floor, a seat between them and a pointed roof."""
    mesh.lathe((x, y, z - 1.2), [(radius + 0.9, 0), (radius + 0.9, 1.35), (0, 1.35)], "stone", C.PALE, segments=24, smooth=False)
    q = np.linspace(0, 2 * np.pi, sides + 1)
    spot = lambda r, h: [np.array([x + r * np.cos(a), y + r * np.sin(a), z + h]) for a in q]
    for a, b in zip(spot(radius, 0.1)[:-1], spot(radius, 2.9)[:-1]):
        mesh.beam(a, b, 0.24, 0.24, "wood", POST)
    for k, (a, b) in enumerate(zip(spot(radius, 2.75)[:-1], spot(radius, 2.75)[1:])):
        mesh.beam(a, b, 0.18, 0.28, "wood", POST, solid=False)
        if k:  # one side stays open
            mesh.beam(a - (0, 0, 2.2), b - (0, 0, 2.2), 0.42, 0.1, "wood", POST)
    low, mid, top = spot(radius + 1.1, 2.75), spot(radius * 0.55, 3.75), np.array([x, y, z + 4.9])
    for i in range(sides):
        for face in ([low[i], low[i + 1], mid[i + 1], mid[i]], [mid[i], mid[i + 1], top]):
            order = [[0, k, k + 1] for k in range(1, len(face) - 1)]
            mesh.add(face, order + [o[::-1] for o in order], "roof_tiles", ROOF)
        mesh.beam(low[i] + (0, 0, 0.05), mid[i] + (0, 0, 0.05), 0.14, 0.14, "roof_tiles", ROOF, solid=False)
        mesh.beam(mid[i] + (0, 0, 0.05), top, 0.14, 0.14, "roof_tiles", ROOF, solid=False)
    mesh.lathe((x, y, z + 4.75), [(0.16, 0), (0.28, 0.25), (0.12, 0.5), (0, 0.8)], "stone", C.PALE, segments=12, solid=False)


def build(frame, ground, features) -> Mesh:
    mesh = Mesh()
    lake = _lake(features)
    if lake is None:
        return mesh
    shore, bank = _bank(lake, 0.0), _bank(lake, 1.2)
    # The bank is steep beside the causeway, so the edge follows the highest ground close behind it.
    z = np.max([np.asarray(ground(*_bank(lake, d).T), float) for d in (1.2, 2.2, 3.2)], 0)
    z = np.convolve(np.pad(z, 3, mode="wrap"), np.ones(7) / 7, "valid")
    C.ribbon(mesh, bank, z + 0.1, 0.35, 1.5, "stone", (0.24, 0.22, 0.19))
    n = C.sides(shore)
    for i in range(6, len(shore) - 6, 14):
        x, y = shore[i] - n[i] * 5.0
        mesh.box((x, y, float(ground(x, y)) - 0.2), (1.8, 0.5, 0.65), "stone", C.PALE, heading=C.heading(n[i]))
    shelters = [np.asarray(f["points"][0][:2], float) for f in features if f["kind"] == "amenity" and f["type"] == "shelter" and f["shape"] == "point"]
    for p in shelters:
        if lake.buffer(25).contains(Point(p)):
            _pavilion(mesh, *p, float(ground(*p)))
    return mesh


def trees(frame, features) -> list[dict]:
    """Bald cypresses and broadleaved trees on the bank, with gaps for the view."""
    lake = _lake(features)
    if lake is None:
        return []
    rim = lake.buffer(9).exterior
    result = []
    for i, d in enumerate(np.arange(0, rim.length, 9.0)):
        if i % 6 < 4:
            p = rim.interpolate(d)
            result.append({"species": "bald_cypress" if i % 6 < 2 else "broadleaf", "x": p.x, "y": p.y, "height": 9.0 + (i * 7) % 4})
    return result
