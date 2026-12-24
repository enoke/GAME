"""Old houses of Beimen Street: the temples Changhe and Shuixian side by side with their glass building behind, the house of the scholar Zheng Yongxi and the shrine of the Zheng family.

The outlines come from the map. Heights are estimated from photos; of the family shrine no free photo was found.
"""

from __future__ import annotations

import numpy as np
from shapely.geometry import box

from ..mesh import Mesh
from . import _hsinchu_parts as H
from ._hsinchu_parts import Hall, tone

NAME = "新竹北門街古蹟"
POSITION = (24.80873, 120.96480)
SOURCES = [
    H.OSM,
    {"source": "Photos in Category:Hsinchu Changhe Temple and Category:Hsinchu Jinshi Mansion (proportions and colours, looked at only)", "license": "facts only", "credit": "Wikimedia Commons", "url": "https://commons.wikimedia.org/wiki/Category:Hsinchu_Jinshi_Mansion"},
]
OUTER = {"front": (0.0, -24.0), "main": (0.0, -11.0), "rear": (0.0, 3.0), "ways": [(-2.9, -20.0), (4.1, -19.0), (-3.2, -3.5), (3.7, -3.5)]}
WATER = {"front": (10.0, -24.0), "main": (10.0, -14.5), "ways": [(7.1, -20.0), (12.8, -20.0)]}
SIDE, STALL, OVEN, GLASS = (-8.0, -17.0), (-8.6, -30.3), (-10.4, -35.7), (-20.0, 5.0)
temple = H.Precinct((24.80873, 120.96480), 153.0, "後殿", [OUTER["front"], OUTER["main"], OUTER["rear"], *OUTER["ways"], WATER["front"], WATER["main"], *WATER["ways"], SIDE, STALL, OVEN, GLASS], (-10.4, 14.4, -31.0, 6.4))
HOUSES = {"鄭進第宅第": 95.0, "鄭氏家廟": 95.0}  # the way they look: to the street in the east
GLAZED, WHITE, PINK = tone("#8fa5ab", 0.62), tone("#dcd8cc"), tone("#c98a7c", 0.75)
claim = H.Claim()


def _houses(frame, features) -> dict:
    here = frame.to_local(*POSITION)
    return {name: H.plot(H.named(features, name, near=here, reach=400)["points"], facing) for name, facing in HOUSES.items()}


def site(frame, ground, features) -> list[dict]:
    pads = temple.site(frame, ground, features)
    houses = _houses(frame, features)
    claim.set(temple.claim.shape, *(p.ring(0.3) for p in houses.values()))
    for p in houses.values():
        pads.append(H.level(ground, p.ring(0.8), 4.0))
        pads.append({"ring": p.ring(-0.5).tolist(), "height": pads[-1]["height"] - 0.9, "fade": 0.0})
    return pads


replaces = claim.holds


def _glass_building(m: H.Placed) -> None:
    """The house of culture and education behind the temples: three glass bodies around a court, two of them towers."""
    _, shape = temple.outline(*GLASS)
    x0, y0, x1, y1 = shape.bounds
    left, right = shape.intersection(box(x0 - 1, y0 - 1, -7.6, y1 + 1)), shape.intersection(box(4.6, y0 - 1, x1 + 1, y1 + 1))
    tower = left.intersection(box(-13.0, y0 - 1, 0, y0 + 8.0))
    for part, top in ((shape.difference(left).difference(right), 20.5), (left.difference(tower), 22.0), (tower, 25.0), (right, 29.0)):
        H.slab(m, part, -1.0, 4.0, "stone", tone("#8d8a86"))
        H.slab(m, part, 4.0, top, "office", GLAZED, top="concrete", top_colour=H.CONCRETE)
        H.slab(m, part.buffer(0.05, join_style="mitre"), top - 0.5, top + 0.5, "painted_metal", tone("#9aa8aa"))
    front = m.side(right.bounds[0], min(p[1] for p in right.exterior.coords) - 0.12, 0.0)
    H.sign(front, "金長和水仙文教大樓", (right.bounds[2] - right.bounds[0]) / 2, 0.0, 26.6, 1.3, tone("#b89a5a"), vertical=True)


def _temples(m: H.Placed) -> None:
    looks = dict(up=0.15, lanterns=0, plinth=0.0, brick=PINK)
    temple.hall(m, temple.box(*OUTER["front"]), **{**looks, "eave": 3.5, "rise": 1.1, "porch": 1.0, "back": "open", "stepped": 0.25, "lanterns": 4, "figures": 0.9, "overhang": 0.8, "name": "長和宮"})
    temple.hall(m, temple.box(*OUTER["main"]), **{**looks, "eave": 4.2, "rise": 2.3, "porch": 1.8, "front": "open", "back": "open", "altar": True, "figures": 0.6})
    temple.hall(m, temple.box(*OUTER["rear"]), **{**looks, "eave": 3.7, "rise": 1.7, "porch": 1.2, "front": "open", "altar": True, "figures": 0.0})
    temple.hall(m, temple.box(*WATER["front"]), **{**looks, "eave": 3.2, "rise": 0.95, "porch": 0.9, "back": "open", "figures": 0.7, "overhang": 0.8, "lanterns": 3, "name": "水仙宮"})
    temple.hall(m, temple.box(*WATER["main"]), **{**looks, "eave": 3.9, "rise": 1.7, "porch": 1.4, "front": "open", "altar": True, "figures": 0.5})
    for x, y in OUTER["ways"] + WATER["ways"]:
        a, b, c, d = temple.box(x, y)
        wall = a if x < (0.0 if x < 5.4 else 10.0) else b
        H.block(m, wall - 0.12, wall + 0.12, c, d, -0.6, 3.0, "plaster", PINK)
        H.block(m, a, b, c, d, 2.95, 3.1, "roof_tiles", H.TILE_RED, bottom=True)
    a, b, c, d = temple.box(*SIDE)
    temple.hall(m, (a, -6.6, c, d), 270.0, eave=3.1, rise=1.0, porch=0.8, bays=5, front="closed", lanterns=0, figures=0.0, plinth=0.0, carved=False, brick=PINK)
    # Low stall with a tent roof beside the square
    a, b, c, d = temple.box(*STALL)
    for x in (a + 0.2, b - 0.2):
        for y in (c + 0.2, d - 0.9):
            H.block(m, x - 0.04, x + 0.04, y - 0.04, y + 0.04, 0.0, 2.6, "painted_metal", tone("#6f7672"))
    H.plain_roof(m, a - 0.1, b + 0.1, c - 0.1, d - 0.6, 2.7, 1.1, surface="plaster", colour=tone("#8a7a6a"), edge=tone("#8a7a6a"), soffit=("plaster", tone("#5a5048")), thick=0.25)
    H.burner(m, 0.7, -29.5, 0.0, 0.85)
    a, b, c, d = temple.box(*OVEN)
    x, y, r = (a + b) / 2, (c + d) / 2, (b - a) / 2
    m.lathe((x, y, -0.8), [(r, 0), (r, 1.6), (r * 0.8, 1.7), (r * 0.8, 3.4), (r * 1.25, 3.5), (r * 0.6, 4.2), (r * 0.55, 4.8), (r * 0.9, 4.9), (0.05, 5.7)], "brick", tone("#a8553c"), segments=6, smooth=False)


def _scholar_house(m: H.Placed, w: float, d: float) -> None:
    """The house of a man who passed the highest examination: a porch of carved stone between walls of patterned brick, white ridges like swallow tails."""
    side = w * 0.27  # the wing to the right of the gate has a wall of its own
    a, b = -w / 2, w / 2 - side
    x, half = (a + b) / 2, (b - a) / 2
    bays, brick = half * 0.42, tone("#8f6250", 0.62)
    H.block(m, a, w / 2, 0.0, d, -1.4, 0.12, "stone", H.GRANITE)
    H.block(m, a, b, -0.55, 0.0, -1.4, 0.06, "stone", tone("#b9b3a5"))
    # Front: the middle lies back, the ends carry windows with stone bars
    for s in (-1, 1):
        lo, hi = sorted((x + s * bays, x + s * half))
        hole = H.opening((lo + hi) / 2, 1.5, 0.62, 0.85)
        H.wall(m, (lo, 0.12, hi, 0.95), [], "stone", H.TEMPLE_STONE, y=1.1)
        H.wall(m, (lo, 0.95, hi, 3.3), [hole], "brick", brick, y=1.1, reveal=0.15, bars=(5, 1), frame=H.TEMPLE_STONE, pane=(0.02, 0.018, 0.015), trim=(0.12, 0.03, "stone", H.TEMPLE_STONE))
        H.block(m, x + s * bays - 0.22, x + s * bays + 0.22, 0.6, 2.0, 0.12, 3.3, "stone", H.TEMPLE_STONE)
        H.block(m, x + s * half - 0.35, x + s * half + (0.0 if s > 0 else 0.35), 0.1, 1.1, 0.12, 3.3, "brick", brick)
    door = H.opening(x, 0.12, 1.3, 2.3)
    H.wall(m, (x - bays, 0.12, x + bays, 3.3), [door], "stone", H.TEMPLE_STONE, y=2.0, reveal=0.2, bars=(2, 1), frame=tone("#5b4436"), pane=tone("#6b5546"), glass="wood")
    for s in (-1, 1):
        k = x + s * (bays + 0.65) / 2
        H.panel(m, H.opening(k, 1.35, 0.95, 1.2), 1.97, "stone", tone("#8f8570"), solid=False)
        H.panel(m, H.disc(k, 1.95, 0.36, 8), 1.955, "stone", (0.05, 0.045, 0.04), solid=False)
        H.block(m, x + s * 0.95 - 0.13, x + s * 0.95 + 0.13, 1.5, 2.0, 0.12, 0.62, "stone", H.TEMPLE_STONE)
    H.plaque(m, "進士第", x, 1.85, 2.5, 1.5, 0.52, 0.38, ground=tone("#2f4a86"), rim=tone("#b9963f"), ink=tone("#e0c060"))
    m.beam((x - bays, 0.75, 3.1), (x + bays, 0.75, 3.1), 0.2, 0.28, "wood", tone("#4a3a2e"))
    # Wing with one window over a white base
    H.wall(m, (b, 0.12, w / 2, 1.2), [], "plaster", WHITE, y=0.05)
    H.wall(m, (b, 1.2, w / 2, 2.95), [H.opening((b + w / 2) / 2, 1.6, 0.75, 1.0)], "brick", brick, y=0.05, reveal=0.12, bars=(5, 1), frame=H.TEMPLE_STONE, pane=(0.02, 0.018, 0.015), trim=(0.14, 0.03, "stone", H.TEMPLE_STONE))
    white = (WHITE, WHITE, WHITE)
    look = dict(ridge_height=0.36, decorated=False, colours=white, gable=("plaster", WHITE))
    H.block(m, a, a + 0.35, 0.1, d, 0.12, 3.3, "brick", H.TEMPLE_BRICK)
    H.block(m, w / 2 - 0.3, w / 2, 0.05, d, 0.12, 2.95, "brick", H.TEMPLE_BRICK)
    H.block(m, a, w / 2, d - 0.3, d, 0.12, 2.95, "brick", H.TEMPLE_BRICK)
    deep = min(8.0, d * 0.45)
    H.gable_roof(m, a - 0.2, b + 0.1, -0.35, deep, 3.3, 1.35, crown=0.75, tail=0.5, **look)
    H.gable_roof(m, x - half * 0.56, x + half * 0.56, -0.4, deep + 0.05, 3.55, 1.45, crown=0.95, tail=0.6, **look)
    H.gable_roof(m, b, w / 2 + 0.15, -0.25, deep, 2.95, 1.15, crown=0.2, tail=0.25, **look)
    # Second hall behind the court
    H.block(m, a + 0.35, w / 2 - 0.3, deep + 4.2, deep + 4.5, 0.12, 3.6, "wood", tone("#5b3a2a"))
    H.gable_roof(m, a, w / 2, deep + 3.4, d + 0.4, 3.6, 1.7, crown=0.6, tail=0.5, **look)


def _family_shrine(m: H.Placed, w: float, d: float) -> None:
    """The shrine of the Zheng family: front hall, court with covered ways, hall of the ancestors."""
    plain = dict(brick=tone("#a9674f", 0.72), figures=0.0, carved=False)
    H.block(m, -w / 2, w / 2, -0.3, d, -1.4, 0.0, "stone", tone("#a39c90"))
    H.hall(H.Placed(m, 0.0, 0.0, 0.15, 180.0), Hall(w, d * 0.27, eave=3.8, rise=1.8, porch=1.8, bays=5, back="open", name="鄭氏家廟", stepped=0.35, lanterns=2, plinth=0.0, **plain))
    H.hall(H.Placed(m, 0.0, d * 0.58, 0.3, 180.0), Hall(w, d * 0.42, eave=4.4, rise=2.6, porch=2.4, bays=5, front="open", altar=True, lanterns=2, plinth=0.0, **plain))
    for x0, x1, opens in ((-w / 2, -w / 2 + 2.6, 1.0), (w / 2 - 2.6, w / 2, -1.0)):
        H.corridor(m, (x0, x1, d * 0.27, d * 0.58), 3.2, opens)


def build(frame, ground, features) -> Mesh:
    mesh = Mesh()
    m = temple.begin(mesh, frame, ground, features)
    _temples(m)
    _glass_building(m)
    houses = _houses(frame, features)
    for name, draw in (("鄭進第宅第", _scholar_house), ("鄭氏家廟", _family_shrine)):
        p = houses[name]
        floor = float(np.median(ground(*p.ring(0.6).T)))
        draw(p.placed(mesh, floor + 0.05), p.width, p.depth)
    return mesh
