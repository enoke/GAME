"""電子資訊大樓 at 荷花池: two towers of cream tiles, and between them concrete galleries over a tall wall of green glass on a base of grey stone.

The steps on both sides of the middle lead to the second storey. Heights from the national 3D map, the rest estimated from photographs.
"""

from __future__ import annotations

import numpy as np
from shapely.geometry import MultiPolygon, Polygon
from shapely.ops import unary_union

from ..nthu import kit as K
from . import parts as P

SH, STOREYS = 4.45, 8
SIGN = "電子資訊研究大樓"
TILES, RAW, STONE, GREEN = (0.50, 0.475, 0.41), (0.30, 0.29, 0.27), (0.29, 0.30, 0.31), (0.06, 0.20, 0.18)
LOOK = dict(wall=TILES, surface="mosaic", bay=3.3, pier=0.9, corner=2.4, sill=0.95, head=0.95, depth=0.45, panes=3, ledge=0.0, stripes=((-0.45, 0.3, RAW, "concrete"),))
BASE = {**LOOK, "wall": STONE, "surface": "stone", "bay": 5.0, "pier": 1.6, "sill": 1.4, "parapet": 0.0, "pipes": False, "stripes": ()}
SHOP = dict(blank=False, bay=17.0, corner=2.6, sill=0.35, head=1.7, panes=10, glass=K.glazing((0.02, 0.05, 0.05)))
GLASS = dict(surface="painted_metal", wall=GREEN, glass=K.glazing((0.10, 0.26, 0.24)), bay=6.3, pier=0.5, corner=0.4, sill=0.3, head=0.3, panes=4, pipes=False, stripes=())
GALLERY = dict(surface="concrete", wall=RAW, glass=K.FRAME_GREEN, bay=3.2, pier=0.35, corner=0.3, sill=0.9, head=0.6, panes=2, pipes=False, stripes=())
TERRACE, BLOCK, STEPS, MIDDLE = 3.6, 10.4, 7.6, 17.0  # metres: depth of the terrace, reach of the block of stone before it, width of the steps and of the block


def build(m: K.Campus, shape: Polygon, ground) -> float:
    front = P.Face(*K.front(shape, 295))  # the side between the towers
    long, half = front.length, front.length / 2
    s0, s1 = half - MIDDLE / 2, half + MIDDLE / 2
    base = K.level(m, shape)
    first, glass_top, top = base + SH, base + 4 * SH, base + (STOREYS - 1) * SH
    low = unary_union([shape, Polygon(front.ring(-1.5, long + 1.5, -1.0, TERRACE)), Polygon(front.ring(s0, s1, -1.0, BLOCK))])
    towers = [shape.intersection(Polygon(front.ring(*side, -18.0, 30.0))) for side in ((-40.0, 0.0), (long, long + 40.0))]
    K.block(m, low, 1, SH, base=base, blank=(295,), sides=[(front.at(half, BLOCK), SHOP)], over=shape, **BASE)
    K.block(m, shape, 3, SH, base=first, foot=first, sides=[(front.at(half), GLASS)], over=shape, **LOOK)
    K.block(m, shape, 3, SH, base=glass_top, foot=glass_top, sides=[(front.at(half), GALLERY)], over=MultiPolygon(towers), **LOOK)
    for tower in towers:
        K.block(m, tower, 1, SH, base=top, foot=top, below=shape, **LOOK)
    aside = (s0 - STEPS) / 2  # the middle of what is left beside the steps, where the doors of the ground floor are
    for s in (aside, long - aside):
        K.entrance(m, low, *front.at(s, TERRACE), base, SH, 4.0, 1.6, colour=STONE, surface="stone", posts_=False, wing=0.8, stone=None)
    K.door(m, *front.at(half, 0.02), front.heading, 5.0, first, 2.7)
    # The annex takes up the inner end of the northern stair bay. Leave a passage
    # along it and keep the edge of the terrace guarded above the annex.
    end = s0 - 5.2
    for a, b in ((s0 - STEPS, end), (s1, s1 + STEPS)):
        K.stairs(m, *front.at((a + b) / 2, TERRACE), front.heading, b - a - 0.62, first, "stone", (0.24, 0.20, 0.17), tread=0.30, landing=0.3)
    if m.far:
        return top + SH
    front.box(m, end, s0, TERRACE - 0.3, TERRACE, first, first + 1.05, "stone", STONE)
    for a, b, near, far in ((0.0, 2 * aside, TERRACE - 0.3, TERRACE), (long - 2 * aside, long, TERRACE - 0.3, TERRACE), (s0, s1, BLOCK - 0.3, BLOCK), (s0, s0 + 0.3, TERRACE, BLOCK - 0.3), (s1 - 0.3, s1, TERRACE, BLOCK - 0.3)):
        front.box(m, a, b, near, far, first, first + 1.05, "stone", STONE)
    front.box(m, half - 5.4, half + 5.4, BLOCK, BLOCK + 0.05, first - 0.42, first + 0.72, "painted_metal", (0.030, 0.032, 0.033), solid=False)
    K.paint(m, SIGN, (*front.at(half, BLOCK + 0.06), first - 0.27), front.heading, 0.85, (0.62, 0.60, 0.50), "kai")
    for s in np.linspace(0.0, long, round(long / GLASS["bay"]) + 1):  # white pillars before the glass carry the galleries
        front.box(m, max(s - 0.45, 0.0), min(s + 0.45, long), 0.0, 0.75, first, glass_top - 0.35, "mosaic", TILES)
    for k in range(4):
        z = glass_top + k * SH
        front.box(m, 0.0, long, -0.01, 1.7, z - 0.35, z, "concrete", RAW, solid=False)
        if k == 3:
            break
        front.box(m, 0.0, long, 1.55, 1.7, z, z + 0.60, "concrete", RAW, solid=False)
        front.rail(m, 0.0, long, 1.62, z + 0.60, 0.42, 6.4)
        for s in np.linspace(0.0, long, round(long / GALLERY["bay"]) + 1):
            front.box(m, max(s - 0.17, 0.0), min(s + 0.17, long), 0.0, 1.76, z, z + SH - 0.35, "concrete", RAW, solid=False)
    for s in np.linspace(0.15, 0.85, 5) * long:
        K.downlight(m, front.at(s, 1.1), glass_top - 0.35, front.heading)
    return top + SH
