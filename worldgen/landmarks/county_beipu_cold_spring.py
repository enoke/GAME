"""北埔冷泉 on the 大坪溪: the arch bridge faced with rubble and the boulder with the name beside the road, 冷泉吊橋 further up,
the pools under roofs of curved timber, and the weir with its wide curtain of water.

Bridges, weir and shelters lie where the map and the survey show them. Which of the two footbridges on the map is the arch and which hangs on cables
was judged from photos; the shapes of pools and roofs were estimated from photos too.
"""

from __future__ import annotations

import numpy as np
from shapely import affinity
from shapely.geometry import Polygon
from shapely.ops import unary_union

from ..mesh import Mesh
from . import _county_south as S
from . import _hsinchu_parts as H
from ._hsinchu_parts import tone

NAME = "北埔冷泉"
POSITION = (24.66290, 121.07285)
REACH = 170.0
VIEW = ((24.66343, 121.07270), (24.66325, 121.07245))
SOURCES = [
    H.OSM,
    S.SURVEY,
    {"source": "Photos in Category:Beipu Cold Spring (looked at only)", "license": "facts only", "credit": "Wikimedia Commons", "url": "https://commons.wikimedia.org/wiki/Category:Beipu_Cold_Spring"},
]
ANCHOR = (24.66339, 121.07262)  # the spring on the map; the rest in metres east and north of it
ARCH, CABLES = [(3.4, -3.1), (-35.6, -34.8)], [(25.8, -49.7), (-12.8, -72.4)]
WEIR = [(108.6, -139.8), (89.6, -178.2)]
SHELTER = [(-26.1, -37.9), (-29.7, -40.3), (-26.6, -45.6), (-22.5, -43.5)]
ROOFS = [(9.9, -104.6, 60.0, 11.0, 7.0), (14.8, -112.7, 60.0, 9.5, 9.5)]  # middle, turn, length, width
PLAZA = [(-5.0, -89.0), (4.0, -86.0), (14.0, -95.0), (24.0, -108.0), (23.0, -120.0), (12.0, -122.0), (1.0, -106.0)]
RUBBLE, SLATE, WASHED, TIMBER = tone("#a9806c"), tone("#6e685e"), tone("#96948c"), tone("#80604a")
claim = H.Claim()


def _o(frame) -> np.ndarray:
    return np.array(frame.to_local(*ANCHOR), float)


def site(frame, ground, features) -> list[dict]:
    o = _o(frame)
    claim.set(Polygon(o + np.asarray(SHELTER)).buffer(0.8), *(H.spot(o[0] + x, o[1] + y).buffer(7.0) for x, y, *_ in ROOFS))
    return [H.level(ground, o + np.asarray(PLAZA), 4.0)]


def replaces(feature: dict) -> bool:
    """The shelters, and the two footbridges, which the map does not name."""
    if claim.holds(feature):
        return True
    if feature["kind"] != "highway" or feature["type"] != "footway" or "bridge" not in feature["tags"] or claim.shape is None:
        return False
    x, y = feature["points"][0][:2]
    low, high = np.array(claim.shape.bounds[:2]), np.array(claim.shape.bounds[2:])
    return bool((low - 45 < (x, y)).all() and ((x, y) < high + 60).all())


def _arch_bridge(mesh: Mesh, frame, ground) -> None:
    a, b = _o(frame) + np.asarray(ARCH)
    at, length = H.between(mesh, a, b)
    z0, z1 = float(ground(*a)) + 0.08, float(ground(*b)) + 0.08
    middle, half, wide = 27.0, 11.5, 1.5
    s = np.unique(np.r_[np.linspace(0, length, 41), middle - half, middle + half])
    rise = 3.3 * np.sin(np.pi * np.clip((s - 1.5) / (length - 3.0), 0, 1)) ** 1.3
    deck = z0 + (z1 - z0) * s / length + rise
    top = lambda k: np.interp(k, s, deck)
    beside = [at.world(np.c_[s, np.full(len(s), y), np.zeros(len(s))]) for y in (-2.6, 0.0, 2.6)]
    bed = np.min([ground(p[:, 0], p[:, 1]) for p in beside], 0)
    foot = np.minimum(bed, deck) - 1.5
    t = np.linspace(-1, 1, 25)
    crown, spring = float(top(middle)) - 0.75, float(bed.min()) + 1.2
    inner = np.c_[middle + half * t, spring + (crown - spring) * np.sqrt(np.clip(1 - (0.93 * t) ** 2, 0, 1))]
    H.band(at, s, deck, -wide, wide, -0.3, 0.0, "cobble", tone("#a49c90"))
    H.band(at, inner[:, 0], inner[:, 1], -wide - 0.2, wide + 0.2, 0.0, 0.4, "concrete", tone("#c2b9a6"))
    outer = [(k, float(np.interp(k, s, foot))) for k in s if k < middle - half] + inner.tolist() + [(k, float(np.interp(k, s, foot))) for k in s if k > middle + half]
    shape = Polygon([*outer, *np.c_[s, deck + 0.85][::-1]]).buffer(0)
    for y in (-wide - 0.3, wide):
        H.panel(at, shape, y, "stone_blocks", RUBBLE, depth=0.3, back=True)
        H.band(at, s, deck + 0.85, y - 0.06, y + 0.36, 0.0, 0.1, "stone", tone("#87908f"))
    ends = [(middle - half - 0.5, middle - half), (middle + half, middle + half + 0.5)]
    H.blocks(at, [(p, q, -wide - 0.3, wide + 0.3, spring - 3.5, spring + 1.4) for p, q in ends], "concrete", tone("#a9a294"))
    # The boulder with the name in its round bed of stones, on the pavement beside the bridge
    g = at.world([(0.6, -3.9, 0)])[0]
    m = H.Placed(mesh, g[0], g[1], float(ground(g[0], g[1])), at.heading + 180.0 + 60.0)
    m.lathe((0, 0, 0), [(1.75, -0.5), (1.75, 0.5), (1.85, 0.5), (1.85, 0.62), (1.45, 0.62), (1.4, 0.5), (0.0, 0.5)], "stone_blocks", tone("#8a7363"), segments=20)
    n, k = 14, 9
    turn, up = np.meshgrid(np.linspace(0, 2 * np.pi, n, endpoint=False), np.linspace(-0.2, np.pi / 2, k))
    wave = 1 + 0.06 * np.sin(3 * turn + 1) + 0.05 * np.sin(5 * turn + 4 * up)
    x, y, z = 1.12 * np.cos(up) ** 0.45 * np.cos(turn) * wave, 0.62 * np.cos(up) ** 0.45 * np.sin(turn) * wave, 0.55 + 2.05 * np.sin(np.maximum(up, 0)) * (1 + 0.05 * np.sin(2 * turn))
    y = np.where(y < 0, np.maximum(y, -0.5), y)
    i = np.arange((k - 1) * n).reshape(k - 1, n)
    j = np.roll(i, -1, 1)
    m.add(np.c_[x.ravel(), y.ravel(), z.ravel()], np.concatenate([np.c_[i.ravel(), j.ravel(), (j + n).ravel()], np.c_[i.ravel(), (j + n).ravel(), (i + n).ravel()]]), "stone", tone("#aaa79f"))
    red = tone("#c22a22", 0.95)
    S.letters(m, NAME, -0.12, -0.54, 1.88, 0.34, red, "kai", vertical=True)
    S.letters(m, "歡迎蒞臨", 0.36, -0.54, 1.95, 0.13, red, "kai", vertical=True)
    # Rails of dark wood along the road, on the side of the river
    o = _o(frame)
    line = o + np.array([(-5.5, 1.5), (-14.0, 9.0), (-24.0, 18.0), (-33.0, 26.5), (-42.0, 35.0)])
    p = np.c_[line, np.asarray(ground(line[:, 0], line[:, 1]), float)]
    for a, b in zip(p, p[1:]):
        for h in (0.45, 0.9):
            mesh.beam(a + (0, 0, h), b + (0, 0, h), 0.1, 0.12, "wood", tone("#59402f"), solid=h > 0.5)
        for f in np.arange(0, 1, 0.25):
            c = a + (b - a) * f
            H.block(H.Placed(mesh, *c, 45.0), -0.09, 0.09, -0.09, 0.09, -0.5, 1.05, "wood", tone("#59402f"))


def _hanging_bridge(mesh: Mesh, frame, ground) -> None:
    a, b = _o(frame) + np.asarray(CABLES)
    S.cable_bridge(mesh, ground, a, b, half=0.62, towers=(0.02, 0.98), tower=4.9, legs=0.72, tower_colour=WASHED, tower_surface="stone", deck=("wood", tone("#8f887c")), rails=tone("#8b8763"), cable=tone("#8a8558"),
                   name="冷泉吊橋", rise=0.5, posts=1.8, net=True, guard=False)
    at, length = H.between(mesh, a, b)
    for k in (0.02, 0.98):
        x = length * k
        q = at.world([(x, 0, 0)])[0]
        z = float(np.interp(k, (0, 1), (float(ground(*a)), float(ground(*b))))) + 0.12
        H.blocks(at, [(x - 0.55, x + 0.55, s * 1.1 - 0.46, s * 1.1 + 0.46, float(ground(q[0], q[1])) - 1.5, z + 0.95) for s in (-1, 1)], "stone_blocks", SLATE)


def _curved_roof(m: Mesh, length: float, width: float, high: float, columns) -> None:
    """Slats on curved beams, carried by round columns that branch like trees."""
    pale = tone("#b9b2a4")
    for x, y in columns:
        m.lathe((x, y, 0), [(0.34, -0.8), (0.34, 1.95), (0.26, 2.0), (0.0, 2.0)], "concrete", pale, segments=12)
        for u, v in ((-1.3, -1.1), (1.3, -1.1), (1.3, 1.1), (-1.3, 1.1)):
            m.beam((x, y, 1.75), (x + u, y + v, high - 0.15), 0.14, 0.14, "wood", TIMBER)
    edge = lambda x: width / 2 * np.sqrt(max(1 - (2 * x / length) ** 2 * 0.72, 0.05))
    lift = lambda x, y: high + 0.55 * (y / (width / 2)) ** 2 + 0.25 * (2 * x / length) ** 2
    for x in np.linspace(-length / 2, length / 2, 7):
        e = edge(x)
        y = np.linspace(-e, e, 7)
        S.rail(m, np.c_[np.full(7, x), y, [lift(x, k) for k in y]], 0.08, TIMBER, 4, "wood")
    for y in np.arange(-width / 2 + 0.2, width / 2, 0.42):
        reach = length / 2 * np.sqrt(max((1 - (2 * y / width) ** 2) / 0.72, 0.0))
        reach = min(reach, length / 2)
        x = np.linspace(-reach, reach, 9)
        z = np.array([lift(k, y) for k in x])
        H.band(m, x, z, y - 0.15, y + 0.15, 0.08, 0.13, "wood", tone("#9a7a5e"))


def _pools(mesh: Mesh, frame, ground) -> None:
    o = _o(frame)
    plaza = Polygon(o + np.asarray(PLAZA))
    z = float(ground(*np.asarray(plaza.centroid.coords[0])))
    water, rim = (0.05, 0.10, 0.09), tone("#7f7a70")
    pools = [affinity.translate(affinity.rotate(affinity.scale(H.spot(0, 0).buffer(1.0, 12), a, b), turn, origin=(0, 0)), *(o + (x, y))) for x, y, a, b, turn in ((14.6, -112.0, 5.2, 3.6, -58.0), (9.0, -103.5, 3.6, 2.2, -58.0), (1.8, -95.0, 2.9, 1.8, 20.0))]
    S.paving(mesh, ground, plaza.difference(unary_union(pools)), "cobble", tone("#a99f90"), 0.04)
    for pool in pools:
        H.slab(mesh, pool.buffer(0.42).difference(pool), z - 0.4, z + 0.36, "stone_blocks", rim)
        H.flat(mesh, pool, z + 0.2, "glass", water)
    for (x, y, turn, long, wide), columns in zip(ROOFS, ([(-3.3, 0.0), (3.3, 0.0)], [(-3.0, -3.9), (3.0, -3.9), (-3.0, 3.9), (3.0, 3.9)])):
        _curved_roof(H.Placed(mesh, *(o + (x, y)), z, turn), long, wide, 3.05, columns)
    board = H.Placed(mesh, *(o + (5.0, -91.0)), z, 330.0)
    H.blocks(board, [(x - 0.05, x + 0.05, -0.05, 0.05, -0.4, 2.0) for x in (-0.62, 0.62)] + [(-0.6, 0.6, -0.04, 0.04, 1.0, 1.95)], "wood", tone("#4a3a30"), bottom=True)
    H.block(board, -0.54, 0.54, -0.05, -0.04, 1.06, 1.9, "painted_metal", tone("#c33a35", 0.8), solid=False)
    S.letters(board, "冷泉須知", 0.0, -0.055, 1.6, 0.2, tone("#f4eee4", 0.9))


def _shelter(mesh: Mesh, frame, ground) -> None:
    """The open house behind the arch bridge, with a red roof on four corner posts."""
    plot = H.plot(_o(frame) + np.asarray(SHELTER), 60.0)
    z, low = S.floor(ground, plot)
    m = plot.placed(mesh, z + 0.15)
    w, d = plot.width / 2, plot.depth
    H.block(m, -w, w, 0.0, d, low - z - 0.8, 0.0, "stone", tone("#a49c90"))
    H.blocks(m, [(x - 0.14, x + 0.14, y - 0.14, y + 0.14, 0.0, 2.6) for x in (-w + 0.25, 0.0, w - 0.25) for y in (0.25, d - 0.25)], "plaster", tone("#d8d2c4"))
    H.blocks(m, [(-w + 0.4, w - 0.4, d - 0.75, d - 0.35, 0.0, 0.45)], "stone", SLATE)
    H.plain_roof(m, -w - 0.5, w + 0.5, -0.5, d + 0.5, 2.6, 1.15, None, "roof_tiles", tone("#8a4138"), tone("#d8d2c4"), 0.2)


def _weir(mesh: Mesh, frame, ground) -> None:
    """A wall of concrete across the bed over which the whole stream falls in threads."""
    a, b = _o(frame) + np.asarray(WEIR)
    at, length = H.between(mesh, a, b)
    inner = 1.0 if at.local(*(_o(frame) + (125.0, -165.0)))[0, 1] > 0 else -1.0  # the side of the stream above the wall
    s = np.linspace(0, length, 30)
    below = at.world(np.c_[s, np.full(30, -inner * 5.0), np.zeros(30)])
    low = float(np.min(ground(below[:, 0], below[:, 1])))
    crest = low + 7.6
    y = lambda p, q: sorted((p * inner, q * inner))
    H.block(at, 0.0, length, *y(0.0, 1.6), low - 2.0, crest, "concrete", tone("#4c4b45"))
    H.blocks(at, [(0.0, 3.0, *y(-0.3, 1.9), low - 2.0, crest + 1.3), (length - 3.0, length, *y(-0.3, 1.9), low - 2.0, crest + 1.3)], "concrete", tone("#6f6d63"))
    H.blocks(at, [(k - 0.3, k + 0.3, *y(-0.12, 0.0), low - 1.0, crest - 0.1) for k in np.arange(6.5, length - 4, 3.6)], "concrete", tone("#3f3f3a"), bottom=True)
    H.block(at, 3.0, length - 3.0, *y(1.6, 8.0), crest - 1.5, crest + 0.02, "glass", (0.06, 0.10, 0.09), solid=False)
    random = np.random.default_rng(6)
    shades = [tone(c, 0.92) for c in ("#e9f0f2", "#cfdde2", "#f6f8f8", "#b9cbd2")]
    t = np.linspace(0, 1, 7)
    k = 3.1
    while k < length - 3.3:
        wide = float(random.uniform(0.08, 0.5))
        gap = float(random.uniform(0.0, 0.16)) if random.random() < 0.8 else float(random.uniform(0.3, 0.9))
        end = min(k + wide, length - 3.1)
        reach = random.uniform(0.45, 0.8)
        out = -inner * (0.05 + reach * np.sqrt(t))
        z = crest + 0.06 - (crest - low + 0.4) * t
        v = np.concatenate([np.c_[np.full(7, k - 0.02), out, z], np.c_[np.full(7, end + 0.02), out, z]])
        i = np.arange(6)
        faces = np.concatenate([np.c_[i, i + 1, i + 8], np.c_[i, i + 8, i + 7]])
        at.add(v, np.concatenate([faces, faces[:, ::-1]]), "plaster", shades[int(random.integers(4))], solid=False)
        k = end + gap
    foam = [(p, p + float(random.uniform(0.5, 1.4)), *y(-1.9 - float(random.uniform(0, 0.8)), -0.4), low - 0.3, low + float(random.uniform(0.15, 0.45))) for p in np.arange(3.2, length - 4, 0.8)]
    H.blocks(at, foam, "plaster", tone("#e4ecee", 0.9), solid=False)


def build(frame, ground, features) -> Mesh:
    mesh = Mesh()
    _arch_bridge(mesh, frame, ground)
    _hanging_bridge(mesh, frame, ground)
    _shelter(mesh, frame, ground)
    _pools(mesh, frame, ground)
    _weir(mesh, frame, ground)
    # Boulders in the bed below the weir
    random = np.random.default_rng(3)
    bed = np.array([(90, -152), (78, -140), (66, -132), (53, -121), (41, -108), (31, -94), (23, -79), (15, -64), (6, -49), (-4, -36), (-15, -22), (-27, -9), (-38, 4)], float)
    spots = []
    for i, c in enumerate(bed):
        for _ in range(9 if i < 5 else 6):
            q = _o(frame) + c + random.uniform(-9, 9, 2)
            spots.append((*q, float(random.uniform(0.45, 1.5 if i < 5 else 1.0))))
    S.boulders(mesh, ground, spots, tone("#918b7e"), 5)
    return mesh


def trees(frame, features) -> list[dict]:
    m = H.Placed(Mesh(), *_o(frame), 0.0, 180.0)  # x to the east, y to the north
    tall = [(-31.0, -50.0), (-24.0, -58.0), (-20.0, -66.0), (-17.0, -80.0), (-10.0, -90.0), (-6.0, -100.0), (2.0, -114.0), (8.0, -124.0), (-38.0, -44.0), (-42.0, -30.0)]
    return H.plants(m, "broadleaf", tall, 9.0) + H.plants(m, "shrub", [(-6.5, -6.0), (-10.0, -1.0), (26.0, -100.0), (30.0, -108.0), (60.0, -138.0), (-1.0, -87.0)], 1.5)
