"""東安古橋 in 關西: the bridge of 1933 with five round arches of local stone over 牛欄河, and the new one of 2003 that repeats its arches right beside it."""

from __future__ import annotations

import numpy as np
from shapely.geometry import box
from shapely.ops import unary_union

from ..mesh import Mesh
from . import _county_north as N
from . import _hsinchu_parts as H
from ._hsinchu_parts import tone

NAME = "關西東安古橋"
POSITION = (24.79085, 121.17983)
REACH = 45.0
VIEW = ((24.791180, 121.180170), (24.790850, 121.179830))
SOURCES = [
    H.OSM,
    {"source": "東安古橋：五孔石拱橋，1933 年動工，採當地石材，縣定古蹟；2003 年在旁邊增建同樣五孔的新橋", "license": "facts only", "credit": "yam 旅遊、微笑台灣", "url": "https://travel.yam.com/article/115276"},
    N.photos("Kuanhsi TungAn Bridge", "arches, piers, rails on both sides; spans are estimated from the mapped length of 52 m"),
]
KEY = "county_guanxi_bridge"
NAME_ON_MAP = "東安橋"
# Ends of the two mapped ways: the old bridge in the south and the new one in the north, both from west to east
OLD = [(24.7909294, 121.1795856), (24.7907697, 121.1800714)]
NEW = [(24.7909890, 121.1796223), (24.7908238, 121.1801011)]
PITCH, RADIUS, SPRING, BED = 8.2, 2.85, 4.35, 9.6  # of the arches; how far their springing and the foot of the piers lie below the road
GREY, WARM, PALE = tone("#7b8088"), tone("#8f7f6c"), tone("#b3aa98")
replaces = N.marked(KEY)


def amend(features: list[dict]) -> None:
    for f in features:
        if f["kind"] == "highway" and f["shape"] == "line" and f["tags"].get("name") == NAME_ON_MAP and f["tags"].get("bridge") == "yes":
            p = np.asarray(f["points"], float)[:, :2]
            if 40 < np.hypot(*(p[-1] - p[0])) < 65:
                f["tags"]["landmark"] = KEY


def _plan(frame, mesh: Mesh) -> tuple[H.Placed, float]:
    """x runs from the west bank to the east bank along the outer side of the old bridge, y from the old to the new one."""
    old, new = N.outline(frame, OLD), N.outline(frame, NEW)
    u = old[1] - old[0]
    u /= np.hypot(*u)
    n = np.array([-u[1], u[0]])
    start = min(0.0, float((new[0] - old[0]) @ u)) - 0.4
    end = max(float((p - old[0]) @ u) for p in (old[1], new[1])) + 0.4
    at, _ = H.between(mesh, old[0] + u * start - n * 3.1, old[1] - n * 3.1)
    return at, end - start


def _level(frame, ground) -> float:
    """The road lies between the heights of the two banks, a few metres behind the ends."""
    at, length = _plan(frame, Mesh())
    p = at.world([(x, y, 0) for x in (-14.0, length + 14.0) for y in (1.0, 5.0, 9.0)])[:, :2]
    z = np.asarray(ground(*p.T), float)
    return float(np.mean([np.median(z[:3]), np.median(z[3:])]))


def _side(m: H.Placed, length: float, depth: float, old: bool) -> None:
    """One bridge, seen on its outer side y = 0: walls with five arches, round noses before the piers, half columns up to the road."""
    stone = WARM if old else GREY
    middle = length / 2
    centres = middle + PITCH * np.arange(-2, 3)
    piers = middle + PITCH * (np.arange(-3, 3) + 0.5)
    holes = [H.arch(c, -BED, 2 * RADIUS, BED - SPRING + RADIUS, RADIUS, 16) for c in centres]
    wall = box(0.0, -BED, length, -0.45).difference(unary_union(holes))
    H.panel(m, wall, 0.0, "stone_blocks", stone, depth=depth, back=True)
    for c, hole in zip(centres, holes):
        ring = H.arch(c, -SPRING, 2 * RADIUS + 1.0, RADIUS + 0.5, RADIUS + 0.499, 18).difference(hole)
        H.panel(m, ring, -0.06, "stone_blocks", PALE, depth=0.06, solid=False)
    for p in piers:
        lower = [(1.75, -BED), (1.42, -SPRING - 0.3), (1.55, -SPRING - 0.24), (1.55, -SPRING - 0.04), (1.3, -SPRING + 0.05), (0.0, -SPRING + 0.12)]
        m.lathe((p, 0.25, 0.0), [(r, z) for r, z in lower], "stone_blocks", stone, segments=20)
        m.lathe((p, 0.12, 0.0), [(0.62, -SPRING), (0.62, -1.15), (0.74, -1.08), (0.74, -0.86), (0.62, -0.8), (0.62, -0.45)], "stone_blocks", stone, segments=16)
        if old:  # repaired with cement up to the high water
            m.lathe((p, 0.25, 0.0), [(1.80, -BED), (1.62, -SPRING - 1.7), (0.0, -SPRING - 1.69)], "concrete", tone("#a5a39c"), segments=20)


def _rails(m: H.Placed, length: float, old: bool) -> None:
    x = np.linspace(0.3, length - 0.3, 24)
    if old:  # square posts with two plain bars of concrete
        dark = tone("#5f5b54")
        H.blocks(m, [(k - 0.13, k + 0.13, 0.02, 0.28, -0.05, 1.0) for k in x] + [(0.0, length, 0.08, 0.22, z, z + 0.16) for z in (0.42, 0.78)], "concrete", dark, bottom=True)
        N.tube(m, [(k, -0.25, -0.75) for k in np.linspace(0.0, length, 8)], 0.13, "painted_metal", tone("#3d7fae"), 8)
    else:  # balusters between posts of granite
        pale = tone("#9a9da2")
        H.blocks(m, [(k - 0.2, k + 0.2, -0.02, 0.38, -0.05, 1.12) for k in x] + [(0.0, length, 0.06, 0.30, 0.0, 0.16), (0.0, length, 0.04, 0.32, 0.84, 0.98)], "stone", pale, bottom=True)
        b = np.concatenate([np.linspace(a, c, 7)[1:-1] for a, c in zip(x, x[1:])])
        H.blocks(m, [(k - 0.07, k + 0.07, 0.11, 0.25, 0.16, 0.84) for k in b], "stone", pale)


def _bridge(m: H.Placed, length: float) -> None:
    width = 12.9
    _side(m, length, 6.2, True)
    far = m.side(length, width, 180.0)
    _side(far, length, 6.2, False)
    _rails(m, length, True)
    _rails(far, length, False)
    for a, b in ((-0.35, 6.3), (6.6, width + 0.35)):
        H.block(m, -0.2, length + 0.2, a, b, -0.45, -0.02, "concrete", H.CONCRETE, bottom=True)
        H.block(m, -0.2, length + 0.2, a + 0.6, b - 0.6 if b > 7 else b, -0.03, 0.0, "asphalt", tone("#5d5c5a"))
    H.blocks(m, [(0.0, length, 6.3, 6.6, -0.45, 0.62)], "concrete", H.CONCRETE)
    for y in (3.3, 9.6):  # the line along each lane
        H.blocks(m, [(k, k + 4.0, y + 2.1, y + 2.22, 0.0, 0.012) for k in np.arange(1.0, length - 4, 10.0)], "plaster", N.WHITE, solid=False)
    # Abutments in the banks
    H.blocks(m, [(-2.4, 1.2, 0.05, width - 0.05, -BED, -0.06), (length - 1.2, length + 2.4, 0.05, width - 0.05, -BED, -0.06)], "stone_blocks", GREY)


def site(frame, ground, features) -> list[dict]:
    """Both banks on the level of the road, for the width of both bridges."""
    at, length = _plan(frame, Mesh())
    level = _level(frame, ground)
    banks = [N.pad(ground, N.corners(at, a, b, -0.3, 13.2), level - 0.04, 9.0) for a, b in ((-9.0, -3.0), (length + 3.0, length + 9.0))]
    ends = [N.pad(ground, N.corners(at, a, b, -0.3, 13.2), level - 0.04, 0.0) for a, b in ((-3.5, -0.6), (length + 0.6, length + 3.5))]
    return banks + ends + [N.pad(ground, N.corners(at, a, b, 0.8, 12.1), level - 1.5, 0.0) for a, b in ((1.5, 6.5), (length - 6.5, length - 1.5))]  # nothing rises through the road


def build(frame, ground, features) -> Mesh:
    mesh = Mesh()
    at, length = _plan(frame, mesh)
    at.origin[2] = _level(frame, ground)
    _bridge(at, length)
    return mesh
