"""行政大樓: two low storeys, the upper one standing out, and the slab tower with the clock that shows over the lake."""

from __future__ import annotations

from shapely.geometry import Polygon

from ...mesh import Mesh
from . import parts as P

BRICK = (0.20, 0.045, 0.035)
TOWER = 21.0  # height above the ground, estimated from photos against the two storeys


def build(m: Mesh, shape: Polygon, ground) -> float:
    floor, foot = P.levels(shape, ground)
    side = max(P.faces(shape), key=lambda f: f.n[1] * f.length)  # it looks north, to the lake and the car park
    lower = P.shrink(shape, 1.6)
    m.prism(lower.exterior.coords, foot, floor + 3.6, "facade", BRICK, bay=P.BAY, v_range=((foot - floor) * P.ROW / 3.6, P.ROW))
    P.block(m, shape, floor + 3.6, floor + 3.6, 1, 3.8, "office", P.WHITE)
    m.prism(shape.exterior.coords, floor + 3.3, floor + 4.6, "concrete", P.WHITE, bottom=True)
    s = side.length * 0.22
    tower = side.ring(s, s + 5.0, -8.5, -5.5)
    m.prism(tower, foot, floor + TOWER, "concrete", P.WHITE, top="concrete", top_colour=P.ROOF)
    side.box(m, s + 1.5, s + 3.9, -5.6, -5.42, floor + TOWER - 2.6, floor + TOWER - 1.3, "painted_metal", P.DARK, solid=False)
    for k in (1.85, 2.4, 3.0, 3.55):  # the lit digits, as plain bars
        side.box(m, s + k - 0.07, s + k + 0.07, -5.42, -5.38, floor + TOWER - 2.35, floor + TOWER - 1.55, "lamp", (0.75, 0.12, 0.05), solid=False)
    return floor + TOWER
