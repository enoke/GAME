"""六福村 in 關西 in outline: the long entrance pavilion with its flags, a palace with onion domes, a drop tower, coasters, a mountain of red rock, a street of wooden houses. All forms are plain ones of our own; no figures and no signs of the park."""

from __future__ import annotations

import numpy as np
from shapely.geometry import Point, Polygon

from ..geo import LocalFrame
from ..mesh import Mesh
from . import _county_north as N
from . import _hsinchu_parts as H
from ._hsinchu_parts import tone

NAME = "六福村"
POSITION = (24.8205, 121.1822)
REACH = 285.0
VIEW = ((24.821480, 121.184760), (24.821730, 121.184330))
SOURCES = [
    H.OSM,
    N.photos("Leofoo Village Theme Park", "entrance, palace, drop tower, swing; for silhouettes and colours only"),
    {"source": "大怒神約 56 公尺；懸吊式雲霄飛車最高約 33 公尺（一般型式的標準高度）", "license": "facts only", "credit": "Wikipedia contributors", "url": "https://zh.wikipedia.org/wiki/六福村主題遊樂園"},
]
KEY = "county_leofoo_village"
CREAM, PALE, GOLD, SKY, ORANGE, SHINGLE = tone("#d9c7a4"), tone("#e4ddd0"), tone("#d3a12f", 0.95), tone("#8fc4d6", 0.9), tone("#d8602c", 0.9), tone("#6d5a4b", 0.7)
# Names on the map that are taken over: rides, booths and the houses of the western street with the colours of their boards
HOUSES = {"牛仔派對小屋": "#a9c9b4", "野牛屋&懷舊照相館": "#d9c186", "elite deli": "#b7cfd8", "印第安交易站& 山姆叔叔的雜貨店": "#c9a27e", "漢堡店": "#b0624c", "美墨捲餅屋": "#dcb27c", "冰淇淋店": "#e3cfd2", "牛排館": "#a98a6a", "炸雞店": "#c08a5c"}
RIDES = ["大怒神", "大海盜", "阿里巴巴與四十大盜", "笑傲飛鷹", "西部瘋狂列車", "醉酒桶", "大海嘯", "大海怪", "深水炸彈", "滑水道設施塔", "六福村主題遊樂園售票處"]
replaces = N.marked(KEY)


def amend(features: list[dict]) -> None:
    for f in features:
        if f["kind"] == "building" and f["tags"].get("name") in (*HOUSES, *RIDES):
            f["tags"]["landmark"] = KEY
    # The roof over the entrance has no name: it stands beside the ticket booths
    booths = [N.middle(f) for f in features if f["tags"].get("name") == "六福村主題遊樂園售票處" and f["shape"] == "area"]
    for f in features:
        if booths and f["kind"] == "building" and f["type"] == "roof" and np.hypot(*(N.middle(f) - np.mean(booths, 0))) < 12:
            f["tags"]["landmark"] = KEY
            N.paved(features, KEY, f, (216.0, 136.8), lambda: [N.corners(_placed(LocalFrame(*POSITION), Mesh(), GATE, 0.0, GATE_FACING), -18.0, 18.0, -16.0, 14.0)])
            break


def _spot(frame, east: float, north: float) -> np.ndarray:
    """Places are measured from 24.8205, 121.1820."""
    x, y = frame.to_local(24.8205, 121.1820)
    return np.array([x + east, y + north])


def _onion(m: Mesh, x: float, y: float, z: float, radius: float, colour, tall: float = 1.35, surface: str = "gold") -> None:
    shape = [(0.62, 0), (0.86, 0.12), (1.0, 0.38), (0.94, 0.66), (0.66, 0.94), (0.30, 1.16), (0.10, 1.32), (0.05, 1.42)]
    m.lathe((x, y, z), [(r * radius, h * radius * tall) for r, h in shape], surface, colour, segments=20)
    m.lathe((x, y, z + 1.4 * radius * tall), [(0.04 * radius, 0), (0.12 * radius, 0.1 * radius), (0.05 * radius, 0.25 * radius), (0.02, 0.7 * radius)], "gold", GOLD, segments=8, solid=False)


def _minaret(m: Mesh, x: float, y: float, z: float, height: float, radius: float = 1.3, dome=GOLD) -> None:
    m.lathe((x, y, z - 2.0), [(radius * 1.3, 0), (radius * 1.3, 4.0), (radius, 4.4), (radius * 0.86, height * 0.72 + 2.0)], "plaster", PALE, segments=12)
    for k in (0.3, 0.45, 0.6):
        m.lathe((x, y, z + height * k), [(radius * 1.02, 0), (radius * 1.02, 0.4)], "plaster", tone("#b9b2a6"), segments=12, solid=False)
    top = z + height * 0.72
    m.lathe((x, y, top), [(radius * 0.9, 0), (radius * 1.5, 0.5), (radius * 1.5, 0.8)], "plaster", CREAM, segments=12)
    for a in np.arange(6) * np.pi / 3:
        H.column(m, x + radius * np.cos(a), y + radius * np.sin(a), top + 0.8, height * 0.12, 0.16, "gold", GOLD, segments=6)
    m.lathe((x, y, top + 0.8 + height * 0.12), [(radius * 1.35, 0), (radius * 1.35, 0.4), (radius * 0.9, 0.5)], "plaster", CREAM, segments=12)
    _onion(m, x, y, top + 1.2 + height * 0.12, radius * 1.05, dome)


# --- entrance ---------------------------------------------------------------------------------------------------------

def _entrance(m: H.Placed) -> None:
    """Orange posts under a roof of shingles, booths and turnstiles, a parapet with eight flags around a large plain disc."""
    half, deep = 14.8, 5.4
    H.block(m, -half, half, -deep - 0.5, deep + 0.5, -1.0, 0.04, "stone", N.PAVING)
    for x in np.linspace(-half + 0.4, half - 0.4, 8):
        for y in (-deep + 0.5, deep - 0.5):
            H.blocks(m, [(x - 0.14, x + 0.14, y - 0.14, y + 0.14, 0.0, 3.7), (x - 0.24, x + 0.24, y - 0.24, y + 0.24, 0.0, 0.5)], "painted_metal", ORANGE)
    H.blocks(m, [(-half, half, y - 0.1, y + 0.1, 3.4, 3.75) for y in (-deep + 0.5, deep - 0.5)], "painted_metal", ORANGE, bottom=True)
    H.plain_roof(m, -half - 0.8, half + 0.8, -deep - 0.6, deep + 0.6, 3.75, 1.5, 1.6, colour=SHINGLE, edge=ORANGE)
    # Parapet along the ridge, stepping up to the disc in the middle
    skyline = Polygon([(-13.6, 4.6), (13.6, 4.6), (13.6, 6.2), (4.6, 6.2), (3.2, 7.2), (2.2, 8.2), (-2.2, 8.2), (-3.2, 7.2), (-4.6, 6.2), (-13.6, 6.2)])
    windows = [H.opening(x, 5.35, 1.7, 0.5) for x in (-11.8, -8.6, -5.8, 5.8, 8.6, 11.8)]
    for w in windows:
        skyline = skyline.difference(w)
    H.panel(m, skyline, -0.15, "wood", CREAM, depth=0.3, back=True)
    for turn in (0.0, 180.0):
        face = m.side(0.0, -0.3 if turn == 0 else 0.3, turn)
        H.panel(face, H.disc(0.0, 8.0, 2.6, 36), -0.1, "painted_metal", ORANGE, depth=0.15, solid=False)
        H.panel(face, H.disc(0.0, 8.0, 2.25, 36), -0.12, "plaster", SKY, solid=False)
        hills = Polygon([(-1.9, 6.85), (1.9, 6.85), (1.7, 7.7), (1.1, 8.4), (0.5, 7.9), (-0.2, 9.0), (-0.9, 8.1), (-1.5, 8.5), (-1.95, 7.6)])
        H.panel(face, hills.intersection(H.disc(0.0, 8.0, 2.2, 36)), -0.14, "plaster", tone("#c9b27c"), solid=False)
        H.blocks(face, [(-3.0, 3.0, -0.3, -0.1, 4.75, 5.6)], "wood", tone("#9c4a2c"), bottom=True, solid=False)
        H.sign(face, "六福村", 0.0, -0.32, 4.88, 0.6, tone("#f0e2bd"))
    flags = [tone("#e0bb5a"), tone("#c2332c"), tone("#3a3f45"), tone("#4d86a8")]
    for i, x in enumerate((-12.9, -10.4, -7.2, -4.8, 4.8, 7.2, 10.4, 12.9)):
        colour = flags[i if i < 4 else 7 - i]
        H.blocks(m, [(x - 0.28, x + 0.28, -0.28, 0.28, 4.3, 6.9)], "plaster", CREAM)
        m.lathe((x, 0.0, 6.9), [(0.07, 0), (0.05, 3.2), (0.12, 3.25), (0.02, 3.4)], "gold", GOLD, segments=8)
        v = np.array([(x + 0.05, 0.0, 9.9), (x + 0.05, 0.0, 9.2), (x + 1.9, 0.1, 9.5)])
        m.add(v, [[0, 1, 2], [0, 2, 1]], "painted_metal", colour, solid=False)
    # Six booths with teal boards, turnstiles between them
    teal = tone("#4f8f98")
    for x in (-12.6, -7.6, -2.6, 2.6, 7.6, 12.6):
        H.blocks(m, [(x - 0.8, x + 0.8, -0.8, 0.8, 0.0, 1.0), (x - 0.8, x + 0.8, -0.8, 0.8, 2.3, 2.5)], "wood", teal, bottom=True)
        H.blocks(m, [(x + a - 0.05, x + a + 0.05, b - 0.05, b + 0.05, 1.0, 2.3) for a in (-0.75, 0.75) for b in (-0.75, 0.75)], "wood", teal)
        H.blocks(m, [(x + s * 1.25 - 0.12, x + s * 1.25 + 0.12, -0.5, 0.5, 0.0, 1.05) for s in (-1, 1)], "painted_metal", teal)
    for x in (-10.1, 0.0, 10.1):  # low fence, with gaps to walk through
        H.railing(m, [(x - 0.75, 0.0, 0.04), (x + 0.75, 0.0, 0.04)], 1.05, teal, 0.75)


def _booth(m: H.Placed) -> None:
    H.block(m, -2.4, 2.4, -1.6, 1.6, -0.6, 2.7, "wood", CREAM)
    H.glazing(m, H.opening(0.0, 1.0, 3.6, 1.2), -1.66, (3, 1), N.WHITE, H.PANE, 0.07)
    H.plain_roof(m, -2.9, 2.9, -2.1, 2.1, 2.7, 1.3, 0.0, colour=SHINGLE)


# --- palace ------------------------------------------------------------------------------------------------------------

def _palace(m: H.Placed) -> None:
    """A long wall with battlements that looks over the lake, a gate with a pointed arch, domes and minarets behind it."""
    arch = Polygon([(-3.2, -1.0), (3.2, -1.0), (3.2, 3.6), (3.6, 4.8), (3.0, 6.4), (1.6, 8.0), (0, 9.4), (-1.6, 8.0), (-3.0, 6.4), (-3.6, 4.8), (-3.2, 3.6)])
    gate = Polygon([(-7.5, -1.5), (7.5, -1.5), (7.5, 13.0), (-7.5, 13.0)])
    H.panel(m, gate.difference(arch), -1.5, "plaster", tone("#cdb088"), depth=6.0, back=True)
    H.panel(m, arch.buffer(0.7).difference(arch).intersection(gate), -1.62, "plaster", tone("#7d83b4"), depth=0.12, solid=False)
    H.blocks(m, [(-7.9, 7.9, -1.9, 4.9, 12.6, 13.2)], "plaster", CREAM, bottom=True)
    H.block(m, -7.5, 7.5, -1.5, 4.5, 12.9, 13.0, "plaster", CREAM)
    for x in (-6.4, 6.4):
        for y in (-0.6, 3.6):
            m.lathe((x, y, 13.0), [(1.0, 0), (1.0, 2.0), (1.25, 2.2)], "plaster", PALE, segments=10)
            _onion(m, x, y, 15.2, 1.15, GOLD)
    _onion(m, 0.0, 1.5, 13.2, 2.7, PALE, surface="plaster")
    for s in (-1, 1):
        a, b = sorted((s * 7.5, s * 40.0))
        H.block(m, a, b, 0.0, 1.6, -2.0, 7.5, "plaster", CREAM)
        x = np.arange(a + 0.2, b - 0.8, 1.9)
        H.blocks(m, [(k, k + 1.0, 0.0, 0.5, 7.5, 8.4) for k in x], "plaster", CREAM)
        for k in np.arange(a + 3.0, b - 2.0, 5.2):
            H.panel(m, Polygon([(k - 0.9, 1.6), (k + 0.9, 1.6), (k + 1.0, 4.2), (k, 5.8), (k - 1.0, 4.2)]), -0.02, "plaster", tone("#7c8fa6"), solid=False)
        m.lathe((s * 40.0, 0.8, -2.0), [(3.0, 0), (3.0, 12.0), (3.4, 12.4), (3.4, 13.0)], "plaster", PALE, segments=16)
        _onion(m, s * 40.0, 0.8, 11.0, 3.0, GOLD if s > 0 else SKY, surface="gold" if s > 0 else "painted_metal")
        _minaret(m, s * 21.0, 6.0, 0.0, 27.0 if s > 0 else 23.0)
        _minaret(m, s * 31.0, 16.0, 0.0, 19.0, 1.1, SKY)
    # The great hall: a cut-off pyramid with a pale dome in a golden cup
    base = np.array([(-9.0, 14.0), (9.0, 14.0), (9.0, 32.0), (-9.0, 32.0)])
    H.block(m, -10.0, 10.0, 13.0, 33.0, -2.0, 9.0, "plaster", CREAM)
    top = np.array([(-4.0, 19.0), (4.0, 19.0), (4.0, 27.0), (-4.0, 27.0)])
    m.add(np.concatenate([np.c_[base, np.full(4, 9.0)], np.c_[top, np.full(4, 17.0)]]), [f for i in range(4) for f in ([i, (i + 1) % 4, (i + 1) % 4 + 4], [i, (i + 1) % 4 + 4, i + 4])] + [[4, 5, 6], [4, 6, 7]], "plaster", tone("#b8ab95"))
    m.lathe((0.0, 23.0, 17.0), [(4.6, 0), (4.6, 0.8), (3.2, 1.0), (3.0, 1.8)], "plaster", CREAM, segments=20)
    m.lathe((0.0, 23.0, 18.6), [(2.9, 0), (4.0, 1.6), (4.3, 2.6)], "gold", GOLD, segments=20)
    _onion(m, 0.0, 23.0, 18.6, 4.0, PALE, surface="plaster")
    # The round hall with a golden dome on a square block
    H.block(m, -13.0, 13.0, 34.0, 58.0, -2.0, 10.5, "plaster", PALE)
    H.blocks(m, [(k, k + 1.1, 34.0, 34.5, 10.5, 11.5) for k in np.arange(-12.8, 12.0, 2.1)], "plaster", PALE)
    m.lathe((0.0, 46.0, 10.4), [(8.0, 0), (8.0, 4.0), (8.6, 4.4), (8.6, 5.0), (6.0, 5.1)], "plaster", CREAM, segments=28)
    _onion(m, 0.0, 46.0, 15.4, 7.2, GOLD, 1.15)


# --- rides -------------------------------------------------------------------------------------------------------------

def _drop_tower(m: H.Placed) -> None:
    """A square shaft of steel with a ring of seats and a plain drum on top."""
    high, r = 53.0, 1.15
    H.block(m, -8.2, 8.2, -8.2, 8.2, -2.0, 0.5, "stone", tone("#8d8478"))
    steel = tone("#8d7a62")
    for x in (-r, r):
        for y in (-r, r):
            H.blocks(m, [(x - 0.2, x + 0.2, y - 0.2, y + 0.2, 0.0, high)], "painted_metal", steel)
    z = np.arange(1.0, high, 2.6)
    for a, b in (((-r, -r), (r, -r)), ((r, -r), (r, r)), ((r, r), (-r, r)), ((-r, r), (-r, -r))):
        n = len(z) - 1
        N.bars(m, np.c_[np.tile(a, (n, 1)), z[:-1]], np.c_[np.tile(b, (n, 1)), z[1:]], 0.1, 0.1, "painted_metal", steel, solid=False)
        N.bars(m, np.c_[np.tile(a, (n, 1)), z[:-1]], np.c_[np.tile(b, (n, 1)), z[:-1]], 0.12, 0.12, "painted_metal", steel, solid=False)
    m.lathe((0, 0, high - 7.0), [(1.8, 0), (3.6, 1.2), (3.9, 4.5), (3.4, 8.2), (1.6, 9.6), (0.0, 9.8)], "painted_metal", tone("#a99a7c"), segments=10, smooth=False)
    m.lathe((0, 0, high + 2.8), [(0.12, 0), (0.08, 0.6), (0.02, 1.4)], "painted_metal", steel, segments=6, solid=False)
    m.lathe((0, 0, 3.2), [(1.9, 0), (3.2, 0.3), (3.2, 1.2), (2.4, 2.6), (1.9, 2.7)], "painted_metal", tone("#b5503a"), segments=16)


def _track(mesh: Mesh, points, ground, colour, posts, every: int = 9, radius: float = 0.24) -> None:
    """A closed track of steel pipe with two rails, on slim posts."""
    p = np.asarray(points, float)
    n = len(p)
    t = np.linspace(0, n, 26 * n + 1)[:-1]
    i, f = t.astype(int), (t % 1.0)[:, None]
    a, b, c, d = (p[(i + k) % n] for k in (-1, 0, 1, 2))
    curve = 0.5 * (2 * b + (c - a) * f + (2 * a - 5 * b + 4 * c - d) * f**2 + (3 * b - a - 3 * c + d) * f**3)
    closed = np.concatenate([curve, curve[:2]])
    N.tube(mesh, closed, radius, "painted_metal", colour, 7)
    along = np.gradient(closed, axis=0)
    side = np.cross(along, [0, 0, 1.0])
    side /= np.maximum(np.linalg.norm(side, axis=1, keepdims=True), 1e-6)
    for s in (-0.55, 0.55):
        N.tube(mesh, closed + side * s + [0, 0, 0.3], 0.07, "painted_metal", colour, 5, solid=False)
    N.bars(mesh, closed[::4] - side[::4] * 0.55 + [0, 0, 0.3], closed[::4] + side[::4] * 0.55 + [0, 0, 0.3], 0.08, 0.06, "painted_metal", colour, solid=False)
    q = curve[::every]
    low = np.asarray(ground(q[:, 0], q[:, 1]), float)
    on = q[:, 2] - low > 1.5
    N.bars(mesh, np.c_[q[on, :2], low[on] - 1.0], q[on] - [0, 0, 0.1], 0.32, 0.32, "painted_metal", posts)
    tall = on & (q[:, 2] - low > 14)
    for s in (-3.0, 3.0):  # raking legs below the high parts
        N.bars(mesh, np.c_[q[tall, 0] + s, q[tall, 1] + s * 0.4, low[tall] - 1.0], q[tall] - [0, 0, 0.6], 0.26, 0.26, "painted_metal", posts)


def _coaster(frame, mesh: Mesh, ground) -> None:
    """The looping coaster at the south edge: a hill of 33 m, a drop, two rolls and tight turns; the course is invented."""
    spot = _spot(frame, 54.7, -143.0)
    u = np.array([np.cos(np.radians(63.0)), np.sin(np.radians(63.0))])
    v = np.array([-u[1], u[0]])
    base = float(ground(*spot))
    course = [(30, -7, 5), (16, -8, 8), (-6, -9, 22), (-24, -9, 32), (-35, -4, 33), (-35, 5, 27), (-20, 8, 7), (-6, 9, 4), (3, 6, 15), (6, 2, 20), (2, -2, 15), (8, 0, 6), (22, 3, 5), (36, 6, 14), (41, 0, 18), (34, -4, 11), (16, 2, 4), (-4, 4, 8), (-22, 2, 12), (-29, -2, 9), (-20, -5, 5), (-2, -3, 7), (14, -3, 5), (27, 1, 6), (40, -4, 6), (38, -9, 5)]
    _track(mesh, [(*(spot + u * x + v * y), base + z) for x, y, z in course], ground, tone("#c23a34", 0.9), tone("#d8d5ca"), 7)
    at = H.Placed(mesh, *(spot + u * 25.0 - v * 7.0), base, 180.0 - 63.0)
    H.block(at, -9.0, 9.0, -3.2, 3.2, -4.0, 3.2, "wood", tone("#8a6a4e"))
    H.plain_roof(at, -10.0, 10.0, -5.0, 5.0, 8.2, 2.2, 0.0, colour=SHINGLE)
    H.blocks(at, [(x - 0.15, x + 0.15, y - 0.15, y + 0.15, 3.2, 8.2) for x in (-8.6, 0.0, 8.6) for y in (-3.8, 3.8)], "wood", tone("#6a4d38"))


def _rocks(mesh: Mesh, ground, spot, radius: float, high: float, colour, seed: int, falls: int = 0) -> None:
    """A hill of artificial rock: a lathe with rough sides, falling water in front."""
    rng = np.random.default_rng(seed)
    a = np.linspace(0, 2 * np.pi, 37)
    t = np.linspace(0, 1, 13)
    bump = np.cumsum(rng.normal(0, 0.05, (13, 36)), 0) + 0.10 * np.sin(a[:-1] * 5 + seed) + rng.normal(0, 0.035, (13, 36))
    r = radius * (1.0 - 0.82 * t[:, None] ** 1.5) * (1 + bump)
    r = np.c_[r, r[:, :1]]
    base = float(np.min(ground(spot[0] + radius * np.cos(a), spot[1] + radius * np.sin(a)))) - 1.0
    z = base + (high + 1.0) * t[:, None] ** 0.8 * (1 + np.c_[bump, bump[:, :1]] * 0.25)
    grid = np.stack([spot[0] + r * np.cos(a), spot[1] + r * np.sin(a), np.broadcast_to(z, r.shape)], -1)
    N.sheet(mesh, grid, "rock", colour, smooth=False)
    mesh.add(np.concatenate([grid[-1, :-1], [grid[-1, :-1].mean(0) + [0, 0, 0.8]]]), [[i, (i + 1) % 36, 36] for i in range(36)], "rock", colour)
    for k in range(falls):  # to the south, over the edge of the pool
        q = -np.pi / 2 + (k - (falls - 1) / 2) * 0.33
        out = np.array([np.cos(q), np.sin(q)])
        path = [(*(spot + out * radius * f), base + (high + 1.0) * g) for f, g in ((0.62, 0.66), (0.98, 0.60), (1.06, 0.34), (1.12, 0.02))]
        side = np.array([-out[1], out[0], 0.0]) * 0.9
        N.sheet(mesh, np.array([[np.array(p) - side, np.array(p) + side] for p in path]), "plaster", tone("#dfe9ec"), 0.12)


def _swing(m: H.Placed) -> None:
    """The great swinging ship between two frames of pale blue steel."""
    H.block(m, -7.2, 7.2, -6.0, 6.0, -1.5, 0.7, "stone", tone("#5b5c5e"))
    for s in (-1, 1):
        for x in (-7.5, 7.5):
            m.beam((x, s * 4.4, 0.0), (0.0, s * 2.4, 17.0), 0.6, 0.6, "painted_metal", SKY)
        m.beam((-4.4, s * 3.6, 7.0), (4.4, s * 3.6, 7.0), 0.3, 0.3, "painted_metal", SKY)
        m.beam((0.0, s * 1.5, 17.0), (-3.6, s * 1.2, 4.0), 0.22, 0.22, "painted_metal", SKY)
        m.beam((0.0, s * 1.5, 17.0), (3.6, s * 1.2, 4.0), 0.22, 0.22, "painted_metal", SKY)
    m.beam((0.0, -2.8, 17.0), (0.0, 2.8, 17.0), 0.7, 0.7, "painted_metal", SKY)
    x = np.linspace(-6.4, 6.4, 13)
    keel = 1.6 + (np.abs(x) / 6.4) ** 2.4 * 3.4
    rim = 3.6 + (np.abs(x) / 6.4) ** 2.2 * 2.4
    wide = 1.7 * (1 - (np.abs(x) / 6.6) ** 3)
    N.sheet(m, np.stack([np.c_[x, w, z] for w, z in ((-wide, rim), (-wide * 0.75, (rim + keel) / 2), (0 * x, keel), (wide * 0.75, (rim + keel) / 2), (wide, rim))]), "wood", tone("#7a4a2c"), 0.12)
    H.railing(m, [(-7.0, -5.8, 0.7), (7.0, -5.8, 0.7)], 1.0, tone("#d8b23c"), 1.4)


def _round_ride(m: Mesh, x: float, y: float, z: float, radius: float, colour, cone: float) -> None:
    """A round platform with a fence below a striped canopy."""
    m.lathe((x, y, z - 1.5), [(radius, 0), (radius, 1.8), (0.0, 1.81)], "stone", tone("#9a9186"), segments=28)
    a = np.linspace(0, 2 * np.pi, 15)[:-1]
    p = np.c_[x + (radius - 0.6) * np.cos(a), y + (radius - 0.6) * np.sin(a)]
    H.blocks(m, np.c_[p[:, 0] - 0.12, p[:, 0] + 0.12, p[:, 1] - 0.12, p[:, 1] + 0.12, np.full(14, z), np.full(14, z + 5.0)], "painted_metal", N.WHITE)
    b = np.linspace(0, 2 * np.pi, 29)
    for k in range(28):
        rim = [(x + (radius + 0.4) * np.cos(q), y + (radius + 0.4) * np.sin(q), z + 5.0) for q in (b[k], b[k + 1])]
        m.add([*rim, (x, y, z + 5.0 + cone)], [[0, 1, 2], [0, 2, 1]], "painted_metal", colour if k % 4 < 2 else N.WHITE, solid=False)
    m.lathe((x, y, z + 0.3), [(0.5, 0), (0.4, 4.7 + cone)], "painted_metal", N.WHITE, segments=10)
    for q in a[::2]:
        N.ball(m, (x + radius * 0.55 * np.cos(q), y + radius * 0.55 * np.sin(q), z + 1.3), (1.1, 1.1, 0.95), "painted_metal", colour, segments=10)


def _slides(m: H.Placed) -> None:
    """The tower of the water park with open floors, and tubes that wind down from it."""
    H.blocks(m, [(x - 0.25, x + 0.25, y - 0.25, y + 0.25, -1.0, 15.5) for x in (-7.2, 0.0, 7.2) for y in (-9.0, 0.0, 9.0)], "concrete", N.WHITE)
    H.blocks(m, [(-7.7, 7.7, -9.5, 9.5, z, z + 0.3) for z in (3.4, 6.8, 10.2, 13.6)], "concrete", N.WHITE, bottom=True)
    H.plain_roof(m, -8.4, 8.4, -10.2, 10.2, 15.5, 2.4, 3.0, colour=tone("#3f79a8"))
    for path in ([(-7.7, -9.5, 13.9), (7.7, -9.5, 13.9), (7.7, 9.5, 13.9), (-7.7, 9.5, 13.9), (-7.7, -9.5, 13.9)],):
        H.railing(m, path, 1.1, tone("#3f79a8"), 2.0)
    for (x, y), turn, colour, z in (((-8.0, -7.0), 1, "#e0b030", 13.4), ((-8.0, 4.0), -1, "#d0503a", 10.4), ((3.0, 10.0), 1, "#3f9a78", 13.4)):
        q = np.linspace(0, 1, 60)
        a = turn * q * 4.5 * np.pi + (np.pi if x < -7 else np.pi / 2)
        cx, cy = x - 6.0 * (x < -7) + 0.0, y + 6.0 * (x > -7)
        path = np.c_[cx + 6.0 * np.cos(a) * (1 - 0.2 * q) - 10.0 * q * (x < -7), cy + 6.0 * np.sin(a) * (1 - 0.2 * q) + 10.0 * q * (x > -7), z - (z - 0.8) * q]
        N.tube(m, path, 0.75, "painted_metal", tone(colour, 0.9), 10)
        N.bars(m, np.c_[path[5::9, :2], np.full(len(path[5::9]), -1.0)], path[5::9], 0.2, 0.2, "painted_metal", N.WHITE)


def _flume(m: H.Placed) -> None:
    """A chute of water that drops from a wooden tower into a long basin."""
    wood = tone("#74604e")
    H.block(m, -5.0, 5.0, 9.0, 18.0, -2.0, 12.0, "wood", wood)
    H.plain_roof(m, -6.2, 6.2, 7.8, 19.2, 12.0, 3.4, 2.0, colour=SHINGLE)
    H.block(m, -2.6, 2.6, 11.0, 16.0, 14.0, 17.0, "wood", wood)
    H.plain_roof(m, -3.6, 3.6, 10.0, 17.0, 17.0, 2.6, 1.5, colour=SHINGLE)
    N.sheet(m, np.array([[(x, y, z) for x in (-1.5, 1.5)] for y, z in ((9.0, 10.4), (5.0, 8.8), (-2.0, 3.4), (-6.0, 0.6), (-9.0, 0.35), (-24.0, 0.35))]), "plaster", tone("#cfe0e6"), 0.4, ("concrete", H.CONCRETE))
    H.blocks(m, [(s * 1.8 - 0.25, s * 1.8 + 0.25, -24.0, -6.0, -1.0, 1.0) for s in (-1, 1)] + [(-2.0, 2.0, -24.5, -24.0, -1.0, 1.0)], "concrete", tone("#a59c8c"))
    for s in (-1, 1):
        m.beam((s * 1.7, 9.0, 10.7), (s * 1.7, 5.0, 9.2), 0.3, 0.8, "wood", wood)
        m.beam((s * 1.7, 5.0, 9.2), (s * 1.7, -6.0, 0.9), 0.3, 0.8, "wood", wood)


def _western(mesh: Mesh, ground, feature: dict, colour: str) -> None:
    """A wooden house with a false front: boards, a white cornice, windows with white frames, a porch along its longest side."""
    shape = N.shape_of(feature)
    ring = np.asarray(shape.exterior.coords)[:, :2]
    low, floor = float(np.min(ground(*ring.T))), N.ground_under(ground, shape)[0]
    high = floor + (7.4 if shape.area > 150 else 6.2)
    skin = tone(colour, 0.9)
    H.slab(mesh, shape, low - 1.0, high, "wood", skin)
    H.slab(mesh, shape.buffer(0.35, join_style="mitre").difference(shape.buffer(-0.4, join_style="mitre")), high - 0.2, high + 0.35, "wood", N.WHITE, bottom=True)
    H.slab(mesh, shape.buffer(0.14, join_style="mitre").difference(shape.buffer(-0.4, join_style="mitre")), high - 0.9, high - 0.75, "wood", N.WHITE, bottom=True)
    ring = ring if shape.exterior.is_ccw else ring[::-1]
    edges = [(a, b) for a, b in zip(ring, ring[1:]) if np.hypot(*(b - a)) > 4.0]
    longest = max(edges, key=lambda e: np.hypot(*(e[1] - e[0])))
    for a, b in edges:
        u = (b - a) / np.hypot(*(b - a))
        face = H.Placed(mesh, *a, floor, np.degrees(np.arctan2(u[1], -u[0])))
        length = float(np.hypot(*(b - a)))
        n = max(1, int(length / 3.2))
        for x in length * (np.arange(n) + 0.5) / n:
            for z, h in ((0.9, 1.6), (4.1, 1.5)):
                hole = H.opening(x, z, 1.1, h)
                H.glazing(face, hole, -0.03, (2, 2), N.WHITE, H.PANE, 0.06, "wood")
                H.panel(face, hole.buffer(0.14, join_style="mitre").difference(hole), -0.06, "wood", N.WHITE, depth=0.06, solid=False)
        if a is longest[0]:
            H.block(face, 0.0, length, -2.2, 0.0, 3.2, 3.4, "wood", N.WHITE, bottom=True)
            H.block(face, 0.0, length, -2.2, 0.0, -0.8, 0.12, "wood", tone("#8a7460"))
            H.blocks(face, [(x - 0.09, x + 0.09, -2.1, -1.92, 0.0, 3.2) for x in np.linspace(0.2, length - 0.2, max(2, int(length / 3.0) + 1))], "wood", N.WHITE)
            H.railing(face, [(0.1, -2.1, 3.4), (length - 0.1, -2.1, 3.4)], 0.95, N.WHITE, 1.5, 4, 0.05, "wood")


def _mine_train(frame, mesh: Mesh, ground) -> None:
    """A low coaster that runs around red rocks."""
    spot = _spot(frame, 9.7, -58.7)
    base = float(np.median(ground(*np.array([_spot(frame, a, b) for a, b in ((-8, -45), (10, -40), (25, -60))]).T)))
    a = np.linspace(0, 2 * np.pi, 15)[:-1]
    radius = 17.0 + 3.0 * np.sin(3 * a)
    _track(mesh, np.c_[spot[0] + radius * np.cos(a), spot[1] + radius * np.sin(a) * 0.92, base + 6.0 + 4.0 * np.sin(2 * a + 0.6) + 2.0 * np.sin(5 * a)], ground, tone("#8a5a3a"), tone("#7a5c44"), 5, 0.2)
    _rocks(mesh, ground, spot, 10.0, 13.0, tone("#a55a40"), 5)


# --- site ----------------------------------------------------------------------------------------------------------------

GATE, GATE_FACING = (236.2, 136.8), 121.0
FLAT = {"palace": (-97.0, 73.0), "drop": (-141.4, -126.8), "swing": (-204.1, -11.9), "slides": (130.4, 61.9), "flume": (-111.0, -52.0), "cups": (-18.6, -19.2), "wave": (-80.2, -111.5), "beast": (-70.4, -84.4)}


def _placed(frame, mesh: Mesh, spot, z: float, heading: float) -> H.Placed:
    return H.Placed(mesh, *_spot(frame, *spot), z, heading)


def site(frame, ground, features) -> list[dict]:
    gate = _placed(frame, Mesh(), GATE, 0.0, GATE_FACING)
    ring = N.corners(gate, -16.5, 16.5, -8.0, 8.0)
    palace = _placed(frame, Mesh(), FLAT["palace"], 0.0, 90.0)
    found = [N.pad(ground, ring, fade=6.0), N.pad(ground, N.corners(palace, -44.0, 44.0, -3.0, 4.0))]
    for key, radius in (("drop", 9.5), ("cups", 12.6), ("wave", 14.6), ("beast", 9.0)):
        found.append(N.pad(ground, np.array(Point(*_spot(frame, *FLAT[key])).buffer(radius, 5).exterior.coords)[:-1], fade=5.0))
    return found


def build(frame, ground, features) -> Mesh:
    mesh = Mesh()
    high = lambda spot: float(ground(*_spot(frame, *spot)))
    gate = _placed(frame, Mesh(), GATE, 0.0, GATE_FACING)
    gate = _placed(frame, mesh, GATE, N.level_of(ground, Polygon(N.corners(gate, -16.0, 16.0, -7.5, 7.5))), GATE_FACING)
    _entrance(gate)
    for spot in ((224.3, 132.7), (227.2, 137.6), (230.4, 142.6), (233.3, 147.9)):  # beside the roof, as on the map
        _booth(_placed(frame, mesh, (spot[0] - 3.4, spot[1] + 2.0), high((spot[0] - 3.4, spot[1] + 2.0)), 301.0))
    _palace(_placed(frame, mesh, FLAT["palace"], high(FLAT["palace"]), 90.0))
    _drop_tower(_placed(frame, mesh, FLAT["drop"], high(FLAT["drop"]), 180.0))
    _swing(_placed(frame, mesh, FLAT["swing"], high(FLAT["swing"]), 139.0))
    _slides(_placed(frame, mesh, FLAT["slides"], high(FLAT["slides"]), 180.0))
    _flume(_placed(frame, mesh, FLAT["flume"], high(FLAT["flume"]), 93.0))
    for key, radius, colour, cone in (("cups", 11.6, "#c2503a", 3.4), ("wave", 13.6, "#3f86a8", 2.6), ("beast", 8.0, "#4f9a6a", 3.0)):
        _round_ride(mesh, *_spot(frame, *FLAT[key]), high(FLAT[key]), radius, tone(colour, 0.9), cone)
    _coaster(frame, mesh, ground)
    _mine_train(frame, mesh, ground)
    _rocks(mesh, ground, _spot(frame, -153.0, -58.0), 15.0, 19.0, tone("#8f5a50"), 2, 3)
    _rocks(mesh, ground, _spot(frame, -136.0, -62.0), 9.0, 11.0, tone("#8f5a50"), 9)
    for f in features:
        if replaces(f) and f["tags"].get("name") in HOUSES and f["shape"] == "area":
            _western(mesh, ground, f, HOUSES[f["tags"]["name"]])
    return mesh


def trees(frame, features) -> list[dict]:
    """Palms at the gate and before the palace."""
    gate, palace = _placed(frame, Mesh(), GATE, 0.0, GATE_FACING), _placed(frame, Mesh(), FLAT["palace"], 0.0, 90.0)
    return H.plants(gate, "royal_palm", [(s * 18.0, y) for s in (-1, 1) for y in (-4.0, 5.0)], 10.0) + H.plants(palace, "royal_palm", [(s * k, -4.5) for s in (-1, 1) for k in (12, 18, 25, 33)], 9.0)
