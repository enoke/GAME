"""行政大樓: two low storeys, the upper one standing out, and the slab tower with the clock that shows over the lake."""

from __future__ import annotations

import numpy as np
from shapely.geometry import Point, Polygon

from ..nthu import kit as K
from ..nthu.buildings import RIBBON
from . import parts as P

BRICK = (0.20, 0.045, 0.035)
TOWER = 21.0  # height above the ground, estimated from photos against the two storeys
STOREY = 4.4


def build(m: K.Campus, shape: Polygon, ground) -> float:
    floor, foot = P.levels(m, shape, ground)
    side = max(P.faces(shape), key=lambda f: f.n[1] * f.length)  # it looks north, to the lake and the car park
    lower = P.shrink(shape, 1.6)
    K.block(m, lower, 1, STOREY, floor, foot, **dict(RIBBON, wall=BRICK, surface="tiles", pier_colour=P.WHITE, bay=4.0, pier=0.8, parapet=0.0))
    K.block(m, shape, 1, STOREY, floor + STOREY, floor + STOREY - 0.4, **dict(RIBBON, wall=P.WHITE, surface="mosaic", bay=3.4, pier=0.3, pier_colour=P.DARK, sill=0.9, head=1.0, depth=0.3, parapet=1.5))
    K.lid(m, shape.difference(lower), floor + STOREY - 0.4, "concrete", P.WHITE, up=False)
    middle = side.length * 0.5
    K.entrance(m, lower, *side.at(middle, -1.6), floor, STOREY, 5.0, 1.0, 3.0, P.WHITE, posts_=False, wing=6, step=(0.35, 0.135, 0.095))
    for dx in (-4.2, 4.2):
        side.box(m, middle + dx - 0.25, middle + dx + 0.25, -0.6, -0.1, foot, floor + STOREY - 0.36, "mosaic", P.WHITE)
    for face in P.faces(shape):
        if face.n[1] > 0.9 and face.length > 6 and face.length < side.length - 1:
            face.box(m, 0.32, face.length - 0.32, 0, 0.06, floor + STOREY - 0.22, floor + STOREY + 0.91, "tiles", BRICK)
    s = min(side.length - 5.0, middle + 6.1)
    tower = side.ring(s, s + 5.0, -7.6, 0.18)
    m.prism(tower, foot, floor + TOWER, "concrete", P.WHITE, top="concrete", top_colour=P.ROOF)
    for i, c in enumerate("行政大樓"):
        x = s + 0.98 + i * 0.95
        side.box(m, x - 0.43, x + 0.43, 0.18, 0.26, floor + 1.56, floor + 2.43, "painted_metal", (0.10, 0.05, 0.03), solid=False)
        K.paint(m, c, side.at(x, 0.275, floor + 1.7), side.heading, 0.63, K.GOLD, "kai")
    _clock(m, P.Face(tower[1], tower[2]), floor + TOWER)
    for face in (P.Face(tower[0], tower[1]), P.Face(tower[2], tower[3])):
        face.trim(m, 0.55, face.length - 0.55, 0.02, floor + TOWER - 2.5, floor + TOWER - 1.05, P.DARK)
        for x in (2.6, 5.2):
            face.trim(m, x - 0.15, x + 0.15, 0.06, floor + TOWER - 2.5, floor + TOWER - 1.05, P.WHITE)
    for x in (4, 9, 14):
        P.cooling(m, side, x, -7, floor + 2 * STOREY, 0.82)
    return floor + TOWER


def _clock(m: K.Campus, f: P.Face, top: float) -> None:
    """The orange display in the photograph and a blue and gold medallion below it."""
    f.box(m, 0.82, 4.58, 0, 0.09, top - 2.47, top - 0.8, "painted_metal", P.DARK, solid=False)
    if m.far:
        return
    for x, bits in ((1.58, "abdeg"), (2.9, "bc"), (3.84, "abcdefg")):
        for letter, u, v, w, h in (("a", 0, 1, 0.5, 0.08), ("b", 0.28, 0.75, 0.08, 0.4), ("c", 0.28, 0.25, 0.08, 0.4),
                                    ("d", 0, 0, 0.5, 0.08), ("e", -0.28, 0.25, 0.08, 0.4), ("f", -0.28, 0.75, 0.08, 0.4), ("g", 0, 0.5, 0.5, 0.08)):
            if letter in bits:
                z = top - 2.1 + v
                f.trim(m, x + u - w / 2, x + u + w / 2, 0.1, z - h / 2, z + h / 2, (0.95, 0.23, 0.04), "lamp")
    for z in (top - 1.87, top - 1.33):
        f.trim(m, 2.27, 2.39, 0.10, z - 0.06, z + 0.06, (0.95, 0.23, 0.04), "lamp")
    centre = Point(2.5, top - 5.35)
    for r, out, colour in ((1.55, 0.09, K.GOLD), (1.36, 0.11, K.NAVY)):
        K.plate(m, f.a, f.at(f.length), centre.buffer(r, quad_segs=8), out, 0.0, "painted_metal", colour, solid=False)
    for a in np.arange(16) * np.pi / 8:
        f.trim(m, 2.44 + np.cos(a), 2.56 + np.cos(a), 0.125, centre.y + np.sin(a) - 0.06, centre.y + np.sin(a) + 0.06, K.GOLD)
    K.paint(m, "交", f.at(2.5, 0.14, centre.y - 0.4), f.heading, 0.94, K.GOLD, "kai")
