"""The refuse incinerator of Hsinchu City by the sea: a tall works hall and a chimney that is seen along the whole coast.

Outline and place come from the map. The real chimney carries a mural; here it has plain bands of colour instead.
"""

from __future__ import annotations

import numpy as np
from shapely.geometry import Polygon

from ..mesh import Mesh
from . import _coast as C, _science_park as S

NAME = "新竹市垃圾焚化廠"
POSITION = (24.83444, 120.91671)
SOURCES = [
    {**C.MAP, "url": "https://www.openstreetmap.org/way/300909126"},
    {"source": "Hsinchu City EPB Incinerator Plant: opened 2001, chimney 67 m in a table of plants", "license": "facts only", "credit": "Wikipedia contributors", "url": "https://en.wikipedia.org/wiki/Hsinchu_City_EPB_Incinerator_Plant"},
]
TALL, HALL = 67.0, 34.0  # the chimney is published in one table only; the hall is an estimate
BANDS = [(0.52, 0.55, 0.56), (0.16, 0.36, 0.46), (0.52, 0.55, 0.56), (0.42, 0.36, 0.16), (0.52, 0.55, 0.56), (0.16, 0.36, 0.46)]
WALLS = "垃圾焚化廠房"


def _chimney(features):
    works = [C.polygon(f) for f in C.named(features, NAME, "landuse")]
    for f in features:
        if f["kind"] == "man_made" and f["type"] == "chimney" and f["shape"] == "point":
            x, y = f["points"][0][:2]
            if any(w.buffer(60).contains(Polygon([(x - 1, y - 1), (x + 1, y - 1), (x, y + 1)])) for w in works):
                return np.array([x, y], float)
    return None


def amend(features) -> None:
    """Give the nameless works hall a name, so that replaces() knows it."""
    spot = _chimney(features)
    if spot is None:
        return
    near = [f for f in features if f["kind"] == "building" and f["type"] == "industrial" and f["shape"] == "area" and np.hypot(*(np.asarray(C.polygon(f).centroid.coords[0]) - spot)) < 150]
    if near:
        max(near, key=lambda f: C.polygon(f).area)["tags"].setdefault("name", WALLS)


def replaces(feature: dict) -> bool:
    return feature["kind"] == "building" and feature["tags"].get("name") == WALLS


def build(frame, ground, features) -> Mesh:
    mesh = Mesh()
    spot = _chimney(features)
    if spot is not None:
        z = float(ground(*spot))
        radius = lambda h: 3.6 - 1.0 * h / TALL
        mesh.lathe((*spot, z - 2), [(4.6, 0), (4.6, 3.0), (3.7, 3.1)], "concrete", C.CONCRETE, segments=32, smooth=False)
        step = TALL / len(BANDS)
        for i, colour in enumerate(BANDS):
            mesh.lathe((*spot, z + i * step), [(radius(i * step), 0), (radius((i + 1) * step), step)], "painted_metal", colour, segments=32)
        mesh.lathe((*spot, z + TALL), [(radius(TALL), 0), (0, 0.01)], "painted_metal", C.DARK, segments=32)
        for h in (22.0, 44.0, TALL - 3.0):
            mesh.lathe((*spot, z + h), [(radius(h), 0), (radius(h) + 1.1, 0.05), (radius(h) + 1.1, 0.25), (radius(h), 0.3)], "painted_metal", C.STEEL, segments=32, solid=False)
            ring = np.array([spot + (radius(h) + 1.05) * np.array([np.cos(q), np.sin(q)]) for q in np.linspace(0, 2 * np.pi, 25)])
            C.railing(mesh, ring, z + h + 0.25, C.STEEL, step=2.5)
        mesh.lathe((*spot, z + TALL - 1.2), [(0.0, 0), (radius(TALL) + 0.35, 0.02), (radius(TALL) + 0.35, 0.5), (0.0, 0.52)], "lamp", (0.45, 0.04, 0.03), segments=16, solid=False)
    for f in C.named(features, WALLS, "building"):
        shape = C.polygon(f)
        S.plant(mesh, shape, ground, HALL - 8, WALLS)
        # The boiler house stands higher than the bunker and the turbine hall around it.
        middle, u, n, length, width = C.axes(shape)
        floor, _ = C.floor_of(ground, shape)
        ring = [middle + u * a * length + n * b * width for a, b in ((-0.16, -0.30), (0.20, -0.30), (0.20, 0.26), (-0.16, 0.26))]
        tower = Polygon(ring).intersection(shape.buffer(-3))
        if not tower.is_empty and tower.geom_type == "Polygon":
            S.glazed(mesh, tower, floor + HALL - 9, floor + HALL - 9, floor + HALL, C.PALE)
            if spot is not None:
                door = np.asarray(tower.centroid.coords[0])
                away = (spot - door) / np.hypot(*(spot - door))
                mesh.beam((*door, floor + HALL - 5), (*(spot - away * 3), floor + HALL - 5), 3.4, 3.4, "painted_metal", C.STEEL)
    return mesh
