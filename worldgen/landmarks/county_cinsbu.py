"""Cinsbu: the stone church that the Atayal built with their own hands, and the houses around its forecourt.

The front stands one storey lower than the hall behind it, because the hill rises to the west. Its walls are a
mosaic of green river stones and pale marble between white pillars. Heights are estimated from photos; the plan
is that of the map and of the aerial picture.
"""

from __future__ import annotations

import numpy as np
from shapely.geometry import Polygon, box
from shapely.ops import unary_union

from ..mesh import Mesh
from . import _county_mountains as M
from . import _hsinchu_parts as H

NAME = "鎮西堡教會"
POSITION = (24.573500, 121.309000)
VIEW = ((24.573807, 121.308862), (24.573717, 121.308763))
REACH = 110.0
FLOODLIGHT = 0.15
SOURCES = [
    M.MAP, M.DTM, M.ORTHO,
    {"source": "鎮西堡長老教會：泰雅族人以秀巒溪石與花蓮大理石堆砌，歷時十年；含外觀照片（只用於比對）", "license": "facts only", "credit": "yam 蕃薯藤旅遊、Jamie 慢森活", "url": "https://travel.yam.com/article/121781"},
    {"source": "教會外觀照片（只用於比對）", "license": "facts only", "credit": "微笑台灣", "url": "https://smiletaiwan.cw.com.tw/article/1279"},
]
FRONT = (-24.0, 17.6, 105.0)  # middle of the church front in metres from POSITION, and the direction it looks
HALF, LONG, UPPER, EAVES, APEX, REAR = 5.7, 21.5, 3.7, 7.6, 11.6, 10.4  # half width, length, floor of the hall, eaves, top of the front, ridge at the back
STONES, MARBLE, GREEN, PILLAR = H.tone("#9b9a90", 0.6), H.tone("#d9d6ca"), H.tone("#5e6a61", 0.6), H.tone("#dcdad2")
DRIFT, OCHRE = H.tone("#9a948a"), H.tone("#a88a3a", 0.6)
HOUSES = [  # middle, direction of the front, width, depth, eaves, roof, walls
    (-2.0, 14.6, 286, 33.0, 8.4, 2.9, M.PALE_ROOF, ("plaster", M.WHITE)), (9.5, 1.0, 16, 12.0, 8.0, 2.7, M.BROWN_ROOF, ("wood", M.LOG)),
    (-73.0, 23.0, 28, 30.0, 9.0, 4.4, M.SLATE, ("plaster", H.PALE)), (70.0, -5.0, 282, 17.5, 7.5, 3.2, M.GREEN_ROOF, ("plaster", H.PALE)),
    (61.0, -9.0, 12, 10.0, 7.5, 3.0, M.GREEN_ROOF, ("plaster", H.PALE)),
]
OPEN = [
    [(-95, 38), (-60, 44), (-20, 46), (-5, 42), (12, 32), (35, 19), (60, 14), (85, 9), (84, -20), (50, -22), (20, -12), (-15, -6), (-50, 6), (-76, 10), (-95, 22)],
    [(-15, -42), (50, -45), (95, -68), (85, -78), (20, -60), (-15, -50)],
]
ANCHORS = {"鎮西堡教會": (-40.4, 22.7), "鎮西堡長老教會": (-35.9, 33.9), "新光國小": (-613.4, 686.9)}
YARD = [(-13.0, -21.0), (13.5, -21.0), (13.5, -0.6), (-9.0, -0.6), (-13.0, -4.0)]  # asphalt in front of the church, in its axes
claim = H.Claim()


def _yard(ox: float = 0.0, oy: float = 0.0) -> np.ndarray:
    return _axes(Mesh(), ox, oy).world([(x, y, 0.0) for x, y in YARD])[:, :2]


def amend(features) -> None:
    M.clear(features, "county_cinsbu", ANCHORS, OPEN)
    M.add_areas(features, "county_cinsbu_yard", ANCHORS, [("highway", "service", _yard())])


def _axes(mesh: Mesh, ox: float, oy: float, z: float = 0.0) -> H.Placed:
    return H.Placed(mesh, ox + FRONT[0], oy + FRONT[1], z, FRONT[2])


def _plans(ox: float, oy: float) -> list[Polygon]:
    church = _axes(Mesh(), ox, oy).world([(-HALF, -1.6, 0), (HALF, -1.6, 0), (HALF, LONG + 8.0, 0), (-HALF, LONG + 8.0, 0)])[:, :2]
    return [Polygon(church)] + [M.outline(ox + h[0], oy + h[1], *h[2:5]) for h in HOUSES]


def site(frame, ground, features) -> list[dict]:
    at = frame.to_local(*POSITION)
    claim.set(*(p.buffer(3.0) for p in _plans(*at)))
    return [H.level(ground, _yard(*at), 5.0)]


def replaces(feature: dict) -> bool:
    return claim.holds(feature)


def _driftwood(m: Mesh, a, b, height: float, seed: int) -> None:
    """A fence of grey driftwood: crooked uprights of different length and two logs across."""
    random = np.random.default_rng(seed)
    a, b = np.asarray(a, float), np.asarray(b, float)
    length = float(np.linalg.norm(b - a))
    for t in np.arange(0.1, length, 0.27):
        p = a + (b - a) * t / length
        lean = random.normal(0, 0.05, 2)
        m.beam(p, p + [lean[0], lean[1], height * random.uniform(0.75, 1.25)], random.uniform(0.05, 0.11), 0.07, "wood", DRIFT, solid=False)
    for h in (0.35, 0.75):
        m.beam(a + [0, 0, height * h], b + [0, 0, height * (h + 0.04)], 0.1, 0.1, "wood", DRIFT)


def _church(mesh: Mesh, ground, ox: float, oy: float) -> None:
    probe = _axes(Mesh(), ox, oy)
    line = probe.world([(s, -2.5, 0) for s in np.linspace(-HALF, HALF, 7)])
    m = _axes(mesh, ox, oy, float(np.median(ground(line[:, 0], line[:, 1]))) + 0.08)
    corner = m.world([(s, t, 0) for s in (-HALF, HALF) for t in np.linspace(-2, LONG + 8, 9)])
    foot = float(np.min(ground(corner[:, 0], corner[:, 1]))) - m.origin[2] - 0.8
    H.block(m, -HALF, HALF, 0.0, LONG, foot, 0.0, "stone_blocks", STONES)
    dark = H.tone("#3a2c26")

    # Lower storey: three arches between carved wooden boards
    arches = [H.arch(0.0, 0.0, 2.1, 3.0), H.arch(-3.5, 0.75, 1.6, 2.1), H.arch(3.5, 0.75, 1.6, 2.1)]
    H.wall(m, (-HALF, 0.0, HALF, UPPER), arches, "cobble", STONES, reveal=0.35, bars=(2, 2), frame=dark)
    for arch in arches:
        H.panel(m, arch.buffer(0.22).difference(arch).intersection(box(-9, 0, 9, 4)), -0.03, "stone", PILLAR, depth=0.05, solid=False)
    for x in (-1.75, 1.75):
        H.block(m, x - 0.24, x + 0.24, -0.16, 0.0, 0.25, 2.35, "wood", H.tone("#7d4a36"), bottom=True)
        for z in (0.75, 1.3, 1.85):
            M.diamonds(m, x - 0.2, x + 0.2, -0.17, z, 0.3, H.tone("#a99a7c"), "wood")
    for s, turn in ((HALF, -90.0), (-HALF, 90.0)):
        H.wall(m.side(s, 0.0 if turn < 0 else LONG, turn), (0, foot, LONG, UPPER), [], "cobble", STONES)

    # Balcony over the doors with a rail of driftwood and the carved emblem of the church
    H.slab(m, Polygon([(-HALF - 0.3, 0), (-HALF - 0.3, -1.1), (-HALF + 0.5, -1.65), (HALF - 0.5, -1.65), (HALF + 0.3, -1.1), (HALF + 0.3, 0)]), UPPER - 0.38, UPPER, "concrete", H.CONCRETE, bottom=True)
    rail = [(-HALF - 0.2, -0.1, UPPER), (-HALF - 0.2, -1.05, UPPER), (-HALF + 0.5, -1.55, UPPER), (HALF - 0.5, -1.55, UPPER), (HALF + 0.2, -1.05, UPPER), (HALF + 0.2, -0.1, UPPER)]
    for k, (a, b) in enumerate(zip(rail, rail[1:])):
        _driftwood(m, a, b, 1.0, 70 + k)
    H.panel(m, H.disc(0.0, UPPER + 0.42, 0.52), -1.72, "wood", H.tone("#8a5a44"), depth=0.1, back=True)
    M.cross(m, 0.0, -1.76, UPPER + 0.08, 0.7, 0.42, H.tone("#d8cba6"), 0.08)

    # The steep front: narrow upright strips of marble and green stone that end in a point
    gable = Polygon([(-HALF, UPPER), (HALF, UPPER), (HALF, EAVES), (0.0, APEX), (-HALF, EAVES)])
    H.panel(m, gable, 0.0, "stone", GREEN, depth=0.4, back=True)
    for k, x in enumerate(np.linspace(-HALF + 0.35, HALF - 0.35, 11)):
        strip = box(x - 0.26, UPPER, x + 0.26, 20).intersection(gable)
        H.panel(m, strip, -0.22, "plaster", MARBLE if k % 2 == 0 else PILLAR, depth=0.22)
    glass = [box(x - 0.17, UPPER + 1.0, x + 0.17, EAVES + 0.6 + 2.4 * (1 - abs(x) / HALF)) for x in np.linspace(-HALF + 0.35, HALF - 0.35, 11)[:-1] + (HALF - 0.35) / 10]
    for pane in glass:
        H.panel(m, pane, -0.02, "glass", H.PANE, solid=False)

    # Hall: pillars, mosaic and tall windows; the roof falls a little towards the back
    bays = 7
    for side in (m.side(HALF, 0.0, -90.0), m.side(-HALF, LONG, 90.0)):
        middle = (np.arange(bays) + 0.5) * LONG / bays
        H.wall(side, (0.0, UPPER, LONG, EAVES), [H.opening(q, UPPER + 0.7, 0.62, 2.5) for q in middle], "cobble", STONES, reveal=0.22, bars=(1, 4), frame=dark)
        for q in np.arange(bays + 1) * LONG / bays:
            q = np.clip(q, 0.2, LONG - 0.2)
            H.block(side, q - 0.2, q + 0.2, -0.2, 0.0, foot, EAVES, "plaster", PILLAR)
        for q in middle:  # figures laid in pale marble
            H.panel(side, H.disc(q + 1.0, UPPER + 2.2, 0.36), -0.012, "stone", MARBLE, solid=False)
    H.wall(m.side(0.0, LONG, 180.0), Polygon([(-HALF, UPPER), (HALF, UPPER), (HALF, EAVES), (0, REAR), (-HALF, EAVES)]), [], "cobble", STONES)
    o = 0.7
    for s in (-1, 1):
        edge, front, back = s * (HALF + o), 0.3, LONG + 0.5
        low = EAVES - o * 0.55
        ring = [(edge, front, low), (edge, back, low), (0.0, back, REAR + 0.1), (0.0, front, APEX - 0.6)]
        order = np.array([[0, 1, 2], [0, 2, 3]])
        uv = [[0, 0], [LONG, 0], [LONG, 6.5], [0, 7]]
        m.add(ring, order if s > 0 else order[:, ::-1], "roof_metal", OCHRE, uv=uv)
        m.add([(x, y, z - 0.14) for x, y, z in ring], order[:, ::-1] if s > 0 else order, "wood", H.tone("#8a8478"))
        for i, j in ((0, 1), (1, 2), (3, 0)):
            a, b = ring[i], ring[j]
            quad = [(*a[:2], a[2] - 0.14), (*b[:2], b[2] - 0.14), b, a]
            m.add(quad, order if s > 0 else order[:, ::-1], "wood", H.tone("#8a8478"))
    # Dark lower building against the back of the hall
    M.lodge(mesh, ground, *m.world([(0.6, LONG + 4.2, 0)])[0, :2], FRONT[2] + 90, 8.0, 15.0, 3.2, 0.3, "gable", ("roof_metal", M.SLATE), ("plaster", H.PALE), overhang=0.5)
    # Broad steps of river stones climb the hill beside the hall
    rise, run = 0.34, 1.05
    for k in range(16):
        y0 = 0.6 + k * run
        a = m.world([(HALF + 3.0, y0 + run / 2, 0), (HALF + 11.0, y0 + run / 2, 0)])
        low, top = np.asarray(ground(a[:, 0], a[:, 1]), float) - m.origin[2], (k + 1) * rise
        if low.min() > top + 0.25:
            break
        H.block(m, HALF + 1.4, HALF + 12.0 - 0.25 * k, y0, y0 + run + 0.3, min(low.min(), top) - 0.8, top, "cobble", H.tone("#8f8c72"))
    _driftwood(m, (HALF + 1.2, 6.0, k * rise * 0.6), (HALF + 1.2, 13.0, k * rise * 0.9), 1.1, 90)


def trees(frame, features) -> list[dict]:
    """Clipped cypresses beside the doors, the old maples above the steps, and the garden of the parish."""
    ox, oy = frame.to_local(*POSITION)
    m = _axes(Mesh(), ox, oy)
    taken = unary_union(_plans(ox, oy) + [Polygon(_yard(ox, oy)), Polygon([(ox + x, oy + y) for x, y in ((-24, 6), (-6, 2), (-2, 36), (-24, 44))])])
    kinds = (("cherry", 4, 3, 6), ("sweetgum", 3, 8, 14), ("broadleaf", 2, 6, 10), ("shrub", 4, 0.8, 1.6), ("cedar", 1, 8, 13))
    return H.plants(m, "cedar", [(-7.4, -0.8), (7.2, -0.6)], 5.5) + H.plants(m, "sweetgum", [(9.5, 15.0), (14.0, 9.0), (16.0, 17.0)], 13.0) + M.scattered(frame, features, POSITION, OPEN[:1], taken, kinds, 45, 5)


def build(frame, ground, features) -> Mesh:
    mesh = Mesh()
    ox, oy = frame.to_local(*POSITION)
    _church(mesh, ground, ox, oy)
    for x, y, facing, width, depth, eaves, roof, wall in HOUSES:
        M.lodge(mesh, ground, ox + x, oy + y, facing, width, depth, eaves, 0.32, "gable", ("roof_metal", roof), wall, overhang=0.7)
    return mesh
