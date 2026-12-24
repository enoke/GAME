"""The high speed rail station of Hsinchu in Zhubei: a sheet of steel curved over the tracks that comes down to the ground on both sides, and below it an oval hall between glass and stone.

The station looks the same after half a turn, so one half is drawn twice. Its axes: x along the tracks towards
the north, y across them towards the west, z from the paving. The tracks themselves belong to the map.
"""

from __future__ import annotations

import numpy as np
from shapely import affinity
from shapely.geometry import Point, Polygon, box
from shapely.ops import unary_union

from ..geo import LocalFrame
from ..mesh import Mesh
from . import _county_north as N
from . import _hsinchu_parts as H
from ._hsinchu_parts import tone

NAME = "高鐵新竹站"
POSITION = (24.80820, 121.04020)
REACH = 260.0
VIEW = ((24.80778, 121.04093), (24.80815, 121.04025))
FLOODLIGHT = 0.35
SOURCES = [
    H.OSM,
    {"source": "高鐵新竹站：地面 3 層、樓地板面積 20,361 平方公尺、斜切平行四邊形彎成的屋頂、六榀大桁架", "license": "facts only", "credit": "大元建築工場 KRIS YAO | ARTECH", "url": "https://www.krisyaoartech.com/"},
    {"source": "屋頂長約 100 公尺、寬 70 公尺、高 26 公尺，左右各一個落點", "license": "facts only", "credit": "自由時報 2007", "url": "https://ec.ltn.com.tw/article/paper/124046"},
    N.SURVEY,
    N.photos("THSR Hsinchu Station", "facades, canopies, platforms"),
]
KEY, AXIS = "hsr_station", 13.12  # compass direction of the platforms on the map
CENTRE = (24.80820, 121.04020)  # half way between the ends of the platforms on the map
RAIL = 13.3  # metres from the paving to the rails, as the map of the region has them: 60.3 m above the sea over ground of 47 m
FLOOR, UPPER = RAIL + 1.25, 5.92  # platforms and concourse
TOP, FALL = 26.0, 21.0  # height of the roof over the tracks, and how much it drops towards its feet
CORNERS = np.array([(-53.0, -14.3), (22.7, -50.0), (53.0, 14.3), (-22.7, 50.0)])  # of the roof, from the survey
OVAL, HALF = (30.2, 33.0), 169.6  # radii of the hall; half the length of the platforms
EDGE, OUT = 10.0, 17.7  # platform edge and outer side, measured from the middle
CONCRETE, PALE, DARK_STONE = tone("#aaa69c"), tone("#c6c0b4"), tone("#55565a")
BEIGE, ROOF, UNDER = tone("#b9a995"), tone("#a9b0b4"), tone("#cfc4ae")
replaces = N.marked(KEY)

roof = Polygon(CORNERS)


def lift(y):
    """Height of the upper face of the roof."""
    return TOP - FALL * (np.asarray(y, float) / 50.0) ** 2


def _axes(frame, mesh: Mesh, z: float = 0.0) -> H.Placed:
    return H.Placed(mesh, *frame.to_local(*CENTRE), z, 90.0 + AXIS)


def _on_map(frame, shape):
    """A shape in the axes of the station, in local metres."""
    at = _axes(frame, Mesh())
    u, v = at.axes[0, :2], at.axes[1, :2]
    return affinity.affine_transform(shape, [u[0], v[0], u[1], v[1], *at.origin[:2]])


def amend(features: list[dict]) -> None:
    """The station, its shelters and the covered bridge to the other station are drawn here."""
    station = N.find(features, "高鐵新竹站")
    if station is None:
        return
    here = N.middle(station)
    station["tags"]["landmark"] = KEY
    for f in features:
        close = np.hypot(*(N.middle(f) - here)) < 200
        if close and f["kind"] == "building" and f["tags"].get("amenity") == "shelter" or f["tags"].get("name") == "新竹高鐵台鐵連接步道":
            f["tags"]["landmark"] = KEY
    N.paved(features, KEY, station, (-2.01, 1.28), lambda: [np.array(_on_map(LocalFrame(*POSITION), box(-62, -64, 74, 62)).exterior.coords)[:-1]])


def site(frame, ground, features) -> list[dict]:
    hall = _on_map(frame, box(-64, -36, 64, 36))
    return [H.level(ground, np.array(hall.exterior.coords), 14.0)]


# --- the roof ---------------------------------------------------------------------------------------------------

def _span(y) -> tuple[np.ndarray, np.ndarray]:
    """Where the roof begins and ends along x, for every y."""
    y = np.asarray(y, float)
    s, e, n, w = CORNERS
    left = np.where(y < s[1], s[0] + (e[0] - s[0]) * (y - s[1]) / (e[1] - s[1]), s[0] + (w[0] - s[0]) * (y - s[1]) / (w[1] - s[1]))
    right = np.where(y < n[1], e[0] + (n[0] - e[0]) * (y - e[1]) / (n[1] - e[1]), n[0] + (w[0] - n[0]) * (y - n[1]) / (w[1] - n[1]))
    return left, right


def _roof(m: Mesh) -> None:
    """The whole sheet with an open slot above the two middle tracks, ribs below, and six arched trusses."""
    slot, thick = 4.6, 0.85
    skin = dict(thick=thick, under=("roof_metal", UNDER), edge=("painted_metal", tone("#d6d2c6")))

    def patch(y, left, right, columns):
        t = np.linspace(0, 1, columns)
        x = left[:, None] + (right - left)[:, None] * t
        return np.stack([x, np.broadcast_to(y[:, None], x.shape), np.broadcast_to(lift(y)[:, None], x.shape)], -1)

    for y in (np.linspace(-49.4, -slot, 24), np.linspace(slot, 49.4, 24)):
        N.sheet(m, patch(y, *_span(y), 14), "roof_metal", ROOF, **skin)
    y = np.linspace(-slot, slot, 4)
    left, right = _span(y)
    N.sheet(m, patch(y, left, np.full(4, -40.0), 4), "roof_metal", ROOF, **skin)
    N.sheet(m, patch(y, np.full(4, 40.0), right, 4), "roof_metal", ROOF, **skin)
    for x in np.arange(-50.6, 51, 4.6):  # seams of the steel plates outside, ribs inside
        y = np.linspace(-49.4, 49.4, 61)
        left, right = _span(y)
        on = (x > left + 0.1) & (x < right - 0.1)
        y = y[on]
        for part in ((y[y < -slot + 0.4], y[y > slot - 0.4]) if abs(x) < 40 else (y,)):
            if len(part) > 1:
                p = np.c_[np.full(len(part), x), part, lift(part)]
                N.bars(m, p[:-1], p[1:], 0.07, 0.10, "painted_metal", tone("#7f878b"), solid=False)
                N.bars(m, p[:-1] - [0, 0, thick + 0.12], p[1:] - [0, 0, thick + 0.12], 0.16, 0.30, "painted_metal", tone("#c9bfa9"), solid=False)
    steel = tone("#dcd9d0")
    for x in (-30.0, -18.0, -6.0, 6.0, 18.0, 30.0):
        y = np.arange(-48, 48.1, 3.0)
        left, right = _span(y)
        y = y[(x > left + 0.8) & (x < right - 0.8) & (lift(y) > 9.0)]
        high = np.c_[np.full(len(y), x), y, lift(y) - thick - 0.3]
        low = np.c_[np.full(len(y), x), y, lift(y) - thick - 0.3 - 2.1 * np.clip((lift(y) - 7.0) / 8, 0.25, 1)]
        N.tube(m, low, 0.17, "painted_metal", steel, solid=False)
        N.tube(m, high, 0.14, "painted_metal", steel, 6, solid=False)
        zigzag = np.where((np.arange(len(y)) % 2 == 0)[:, None], high, low)
        N.bars(m, zigzag[:-1], zigzag[1:], 0.13, 0.13, "painted_metal", steel, solid=False)
        N.bars(m, high, low, 0.10, 0.10, "painted_metal", steel, solid=False)


def _tree(m: Mesh, x: float, y: float) -> None:
    """A round column on the platform that branches to carry a truss."""
    knee, steel = FLOOR + 4.2, tone("#dcd9d0")
    H.column(m, x, y, FLOOR - 0.2, 4.4, 0.32, "painted_metal", steel, segments=12)
    ends = [(x + a, y + b, float(lift(y + b)) - 3.1) for a, b in ((-3.4, 0), (3.4, 0), (0, -4.2), (0, 4.2))]
    N.bars(m, [(x, y, knee)] * 4, ends, 0.24, 0.24, "painted_metal", steel, solid=False)


def _foot(m: Mesh) -> None:
    """Where the roof comes down: two pipes from its corner to a joint on a leaning block of concrete."""
    x, y = CORNERS[1]
    joint = np.array([x, y - 4.6, 4.3])
    for s in (-1, 1):
        N.tube(m, [(x + s * 1.6, y + 3.0, float(lift(y + 3.0)) - 0.9), (x + s * 1.0, y - 0.6, float(lift(y)) - 0.2), joint], 0.30, "painted_metal", tone("#c9ccca"), 12)
    m.lathe(joint - [0, 0, 0.7], [(0.05, 0), (0.62, 0.15), (0.75, 0.7), (0.62, 1.25), (0.05, 1.4)], "painted_metal", tone("#8c9092"), segments=16)
    ring = lambda k, z: [(x - k, y - 5.6 - k * 0.6, z), (x + k, y - 5.6 - k * 0.6, z), (x + k, y - 3.9 + k * 0.2, z), (x - k, y - 3.9 + k * 0.2, z)]
    a, b = np.array(ring(1.5, -1.5)) - [0, 1.2, 0], np.array(ring(0.75, 3.9))
    m.add(np.concatenate([a, b]), H._BOX, "concrete", CONCRETE)


# --- platforms on their frame of concrete ---------------------------------------------------------------------------

def _platform(m: Mesh) -> None:
    """One platform with its canopy, its outer wall and the frame that carries it. The other one is its mirror image."""
    gap = (-13.8, -10.8)  # where the stairs from the hall arrive
    H.blocks(m, [(-HALF, HALF, -OUT, -EDGE, RAIL - 1.5, FLOOR)], "concrete", CONCRETE, bottom=True)
    H.blocks(m, [(-HALF, HALF, -EDGE - 0.75, -EDGE - 0.60, FLOOR, FLOOR + 0.012)], "stone", tone("#d8b13a"), solid=False)
    H.blocks(m, [(-HALF, HALF, -EDGE - 0.12, -EDGE, FLOOR, FLOOR + 0.012)], "stone", tone("#e4e1d8"), solid=False)
    # Beams and columns every 14 m, two aisles deep
    k = np.arange(-168, 168.1, 14.0)
    H.blocks(m, np.concatenate([np.c_[k - 0.7, k + 0.7, np.full(len(k), -16.9), np.full(len(k), -15.5), np.full(len(k), -2.0), np.full(len(k), RAIL - 1.5)],
                                np.c_[k - 0.6, k + 0.6, np.full(len(k), -OUT), np.full(len(k), -EDGE + 1.5), np.full(len(k), RAIL - 3.1), np.full(len(k), RAIL - 1.5)]]), "concrete", CONCRETE, bottom=True)
    H.blocks(m, [(-HALF, HALF, -OUT - 0.25, -OUT + 0.35, RAIL - 2.3, FLOOR + 0.25)], "concrete", tone("#b8b4aa"), bottom=True)
    # Outer wall of the platform: metal panels between posts, open where the stairs arrive
    for a, b in ((-HALF, gap[0]), (gap[1], HALF)):
        H.blocks(m, [(a, b, -OUT, -OUT + 0.10, FLOOR + 0.25, FLOOR + 1.35)], "painted_metal", tone("#c3c6c6"))
        H.blocks(m, [(a, b, -OUT - 0.04, -OUT + 0.16, FLOOR + 1.35, FLOOR + 1.45)], "painted_metal", tone("#8d9294"), bottom=True)
    for x in (-HALF, HALF):
        H.blocks(m, [(min(x, x - np.sign(x) * 0.1), max(x, x - np.sign(x) * 0.1), -OUT, -EDGE, FLOOR, FLOOR + 1.3)], "painted_metal", tone("#c3c6c6"))
    # Canopies beyond the big roof
    steel = tone("#d2d0c8")
    for a, b in ((-HALF + 8, -46.0), (31.0, HALF - 8)):
        y = np.linspace(-OUT - 2.2, -EDGE + 0.8, 7)
        x = np.linspace(a, b, max(2, round((b - a) / 6) + 1))
        high = 20.9 + 0.55 * ((y + 13.8) / 4) ** 2
        N.sheet(m, np.stack([np.stack([np.full(len(y), q), y, high], -1) for q in x]), "roof_metal", tone("#b7bcbd"), 0.22, ("roof_metal", UNDER), ("painted_metal", steel))
        posts = np.arange(a + 3, b - 1, 11.0)
        for q in posts:
            H.column(m, q, -13.8, FLOOR - 0.1, 5.4, 0.20, "painted_metal", steel, segments=10)
        N.bars(m, np.c_[posts, np.full(len(posts), -13.8), np.full(len(posts), FLOOR + 5.2)], np.c_[posts, np.full(len(posts), -13.8), np.full(len(posts), 20.72)], 0.24, 0.24, "painted_metal", steel, solid=False)
        for dy in (-4.6, 3.0):
            N.bars(m, np.c_[posts, np.full(len(posts), -13.8), np.full(len(posts), FLOOR + 4.7)], np.c_[posts, np.full(len(posts), -13.8 + dy), np.full(len(posts), 20.62 + 0.55 * (dy / 4) ** 2)], 0.14, 0.2, "painted_metal", steel, solid=False)
        H.blocks(m, np.c_[posts + 3.0, posts + 6.6, np.full(len(posts), -13.86), np.full(len(posts), -13.74), np.full(len(posts), FLOOR + 3.1), np.full(len(posts), FLOOR + 3.65)], "painted_metal", tone("#274a6b"), bottom=True, solid=False)
        rods = np.r_[posts + 3.4, posts + 6.2]
        N.bars(m, np.c_[rods, np.full(len(rods), -13.8), np.full(len(rods), FLOOR + 3.6)], np.c_[rods, np.full(len(rods), -13.8), np.full(len(rods), 20.72)], 0.04, 0.04, "painted_metal", steel, solid=False)
        for q in posts:
            for turn, y in ((0.0, -13.87), (180.0, -13.73)):
                H.sign(m.side(q + 4.8, y, turn), "新竹 Hsinchu", 0.0, 0.0, FLOOR + 3.24, 0.32, tone("#e9e7e0"), "hei", depth=0.01)
        N.lamps(m, np.c_[posts + 4.8, np.full(len(posts), -13.8), np.full(len(posts), 20.64)], (3.0, 0.22))
        benches = posts + 9.3
        H.blocks(m, np.c_[benches - 1.2, benches + 1.2, np.full(len(posts), -14.1), np.full(len(posts), -13.5), np.full(len(posts), FLOOR + 0.38), np.full(len(posts), FLOOR + 0.46)], "painted_metal", tone("#6d7275"), bottom=True)
        H.blocks(m, np.c_[benches - 0.9, benches + 0.9, np.full(len(posts), -13.9), np.full(len(posts), -13.7), np.full(len(posts), FLOOR), np.full(len(posts), FLOOR + 0.38)], "painted_metal", tone("#6d7275"))
    for x in (-36.0, -24.0, -4.0, 6.0, 18.0, 30.0):
        _tree(m, x, -13.8)
    N.lamps(m, [(x, -13.8, FLOOR + 4.6) for x in np.arange(-40, 30, 8.0)], (0.5, 0.5), 0.1)


# --- the hall -----------------------------------------------------------------------------------------------------

def _oval(x0: float, x1: float, step: float) -> np.ndarray:
    """Points on the eastern half of the oval from x0 to x1."""
    a, b = OVAL
    t = np.linspace(np.arccos(x0 / a), np.arccos(x1 / a), 400)
    p = np.c_[a * np.cos(t), -b * np.sin(t)]
    s = np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))]
    k = np.linspace(0, s[-1], round(s[-1] / step) + 1)
    return np.c_[np.interp(k, s, p[:, 0]), np.interp(k, s, p[:, 1])]


def _under(p) -> np.ndarray:
    """Height up to which a wall can rise at these points: the lower face of the roof, or its own top where the roof is not above it."""
    p = np.asarray(p, float)
    covered = np.array([roof.buffer(-0.3).contains(Point(*q)) for q in p])
    return np.where(covered, lift(p[:, 1]) - 0.85, np.minimum(lift(p[:, 1]) - 0.85, 17.6))


def _hall(m: H.Placed) -> None:
    """The eastern half of the hall with everything that a visitor meets in front of it."""
    H.slab(m, Polygon([*_oval(30.1, -30.1, 1.5), (-30.1, 0.0), (30.1, 0.0)]), -1.6, 0.06, "stone", tone("#a7a196"))
    H.blocks(m, [(24.0, 62.0, -20.0, 0.0, -1.6, 0.05), (-51.0, -17.0, -20.0, 0.0, -1.6, 0.05)], "stone", tone("#a7a196"))
    # Glass
    glass = _oval(24.0, -9.7, 2.2)
    door = [i for i in range(len(glass) - 1) if abs((glass[i, 0] + glass[i + 1, 0]) / 2) < 3.4]
    N.curtain(m, glass[::-1], 0.06, _under(glass[::-1]), np.r_[0.10, 3.1, np.arange(4.9, 25, 1.9)], doors=[(len(glass) - 2 - door[-1], len(glass) - 1 - door[0])], pane=tone("#8ea3a9", 0.42))
    # Curved wall of dark stone beside it, and its end
    p = _oval(-9.7, -17.0, 1.2)
    n = p / np.array(OVAL) ** 2
    n /= np.hypot(*n.T)[:, None]
    H.lane(m, p - n * 0.8, p, -1.5, 17.9, "stone", DARK_STONE)
    H.blocks(m, [(-17.6, -16.9, p[-1, 1] + 0.3, -19.6, -1.5, 17.9)], "stone", DARK_STONE)
    _entrance(m)
    # Long wall to the south with the name of the station
    H.blocks(m, [(-42.0, -17.3, -20.2, -19.6, -1.5, 9.3)], "stone", PALE)
    H.blocks(m, [(-42.0, -17.3, -20.3, -19.5, 9.3, 9.5)], "stone", tone("#8f8c86"), bottom=True)
    H.sign(m, "新竹", -39.4, -20.2, 5.9, 1.5, tone("#4e5154"), "hei", depth=0.14, align="left")
    H.sign(m, "H S I N C H U", -35.0, -20.2, 5.95, 1.35, tone("#4e5154"), "latin", depth=0.14, align="left")
    for x in (-38.6, -24.5):
        H.panel(m, H.opening(x, 0.06, 1.9, 2.3), -20.22, "painted_metal", tone("#6e7376"), solid=False)
    H.railing(m, [(-42, -20, 9.5), (-17.6, -20, 9.5)], 1.1, tone("#8d9294"))
    H.blocks(m, [(-42.0, -17.6, -19.7, -OUT, 9.0, 9.3)], "concrete", CONCRETE, bottom=True)
    N.tube(m, [(-42.0, -19.1, 10.9), (-17.7, -19.1, 10.9)], 0.13, "painted_metal", tone("#a83426"), solid=False)
    _stair_tower(m)
    _north_wing(m)
    _inside(m)


def _entrance(m: H.Placed) -> None:
    """The canopy, a shallow dish on two slabs, and the clock beside it."""
    front = -OVAL[1]
    H.blocks(m, [(s * 3.9 - 0.35, s * 3.9 + 0.35, front - 1.6, front + 1.6, -1.2, 5.4) for s in (-1, 1)], "stone", PALE)
    H.blocks(m, [(-3.55, 3.55, front - 0.3, front + 0.3, 3.15, 3.55)], "painted_metal", tone("#8d9294"), bottom=True)
    t = np.linspace(0, 2 * np.pi, 33)
    r = np.linspace(0.02, 1, 7)
    dish = lambda z0, deep: np.stack([np.stack([5.6 * k * np.cos(t), front - 1.9 + 3.4 * k * np.sin(t), np.full(33, z0 - deep * (1 - k**2))], -1) for k in r])
    top, low = dish(6.65, 0.15), dish(6.55, 1.7)
    N.sheet(m, top, "painted_metal", tone("#c9ccc9"), solid=False)
    N.sheet(m, low, "painted_metal", tone("#c4c0b4"), solid=False, down=True)
    N.wall_between(m, low[-1], top[-1], "painted_metal", tone("#dedcd4"), solid=False)
    H.sign(m, "出入口 Entrance", 0.0, front - 0.32, 3.2, 0.26, tone("#f2efe6"), "hei", depth=0.01, surface="lamp")
    x, y = 7.4, front - 3.6
    H.column(m, x, y, -0.6, 5.0, 0.11, "painted_metal", tone("#c4c9ca"), segments=10)
    for turn in (0.0, 180.0):
        face = m.side(x, y - 0.16 if turn == 0 else y + 0.16, turn)
        H.panel(face, H.disc(0, 5.1, 0.95, 28), 0.0, "painted_metal", tone("#6a7074"), depth=0.32)
        H.panel(face, H.disc(0, 5.1, 0.84, 28), -0.015, "lamp", tone("#e8ebe8", 0.5), solid=False)
        ticks = [affinity.rotate(H.opening(0, 5.1 + 0.64, 0.05, 0.15), 30 * k, origin=(0, 5.1)) for k in range(12)]
        hands = [affinity.rotate(H.opening(0, 5.05, 0.07, 0.62), 28, origin=(0, 5.1)), affinity.rotate(H.opening(0, 5.05, 0.09, 0.45), -62, origin=(0, 5.1))]
        H.panel(face, unary_union(ticks + hands), -0.025, "painted_metal", H.DARK, solid=False)


def _stair_tower(m: H.Placed) -> None:
    """The open tower of concrete with stairs in a zigzag from the platform to the ground."""
    H.blocks(m, [(-50.8, -50.3, -23.4, -OUT, -1.5, 19.7), (-42.6, -42.1, -23.4, -OUT, -1.5, 19.7), (-50.8, -42.1, -18.1, -OUT, -1.5, FLOOR + 0.2)], "concrete", CONCRETE)
    H.blocks(m, [(-51.2, -41.7, -23.9, -OUT + 0.4, 19.7, 20.0)], "concrete", tone("#bdb9ae"), bottom=True)
    flight = FLOOR / 6
    for i in range(6):
        low, high = i * flight, (i + 1) * flight
        a, b = (-49.0, -44.0) if i % 2 == 0 else (-44.0, -49.0)
        for y0, y1 in (((-23.2, -21.0) if i % 2 == 0 else (-20.8, -18.6)),):
            s = np.linspace(0, 1, 15)
            x = a + (b - a) * s
            N.bars(m, np.c_[(x[:-1] + x[1:]) / 2, np.full(14, y0), low + (high - low) * s[1:] - 0.09], np.c_[(x[:-1] + x[1:]) / 2, np.full(14, y1), low + (high - low) * s[1:] - 0.09], abs(b - a) / 14 + 0.02, 0.18, "concrete", tone("#b8b4aa"))
            for y in (y0, y1):
                N.bars(m, [(a, y, low + 0.45)], [(b, y, high + 0.45)], 0.12, 1.1, "concrete", tone("#c3bfb4"))
        x0, x1 = (-44.0, -42.6) if i % 2 == 0 else (-50.3, -49.0)
        H.blocks(m, [(x0, x1, -23.2, -18.6, high - 0.2, high)], "concrete", tone("#b8b4aa"), bottom=True)
    N.lamps(m, [(-46.5, -21.0, flight * k - 0.32) for k in (2, 4, 6)], (0.9, 0.2))


def _north_wing(m: H.Placed) -> None:
    """The plain wall beside the glass with doors, and above it the stair in a glass case that comes down from the platform."""
    y = -20.0
    doors = [H.opening(x, 0.06, 3.2, 2.7) for x in (33.0, 40.5)]
    face = m.side(24.0, y, 0.0)
    H.wall(face, Polygon([(0, -1.5), (38, -1.5), (38, 12.6), (24.5, 12.6), (12.0, 18.2), (0, 18.2)]), [affinity.translate(d, -24.0) for d in doors], "stone", BEIGE, reveal=0.35, bars=(4, 2), frame=tone("#8d9294"))
    H.blocks(m, [(61.4, 62.0, y, -OUT, -1.5, 12.6), (24.0, 24.5, y + 0.3, -OUT, -1.5, 18.2)], "stone", BEIGE)
    H.sign(face, "站務辦公室", 9.0, -0.02, 2.95, 0.3, tone("#4e5154"), "hei", depth=0.02)
    # Glass case above the slope
    run = np.array([(24.5, 21.4), (36.0, 21.4), (48.5, 15.8), (62.0, 15.8)])
    x = np.linspace(24.5, 62.0, 18)
    top = np.interp(x, *run.T)
    foot = np.interp(x, [24, 36, 48.5, 62], [18.2, 18.2, 12.6, 12.6])
    a, b = np.c_[x, np.full(18, y - 0.05), foot], np.c_[x, np.full(18, y - 0.05), top]
    m.add(np.concatenate([a, b]), np.concatenate([np.c_[np.arange(17), np.arange(1, 18), np.arange(19, 36)], np.c_[np.arange(17), np.arange(19, 36), np.arange(18, 35)]]), "glass", tone("#7fa09c", 0.5))
    N.bars(m, a, b, 0.08, 0.14, "painted_metal", N.STEEL, solid=False)
    for t in (0.0, 0.5, 1.0):
        p = a + (b - a) * t
        N.bars(m, p[:-1], p[1:], 0.14, 0.09, "painted_metal", N.STEEL, solid=False)
    grid = np.stack([np.c_[x, np.full(18, y - 0.4), top + 0.12], np.c_[x, np.full(18, -OUT + 0.4), top + 0.12]])
    N.sheet(m, grid, "roof_metal", tone("#a9b0b4"), 0.2, ("roof_metal", UNDER))


def _inside(m: H.Placed) -> None:
    """Waiting hall below the tracks, concourse above it, and the stairs from the paving to the platform."""
    warm = tone("#c9c1b2")
    # Upper floor around the frame of the viaduct, with a rail towards the hall
    H.blocks(m, [(-30.0, 30.0, -17.9, 0.0, UPPER - 0.55, UPPER)], "stone", tone("#b2aca0"), bottom=True)
    H.railing(m, [(5.4, -17.9, UPPER), (-24.5, -17.9, UPPER)], 1.1)
    H.railing(m, [(24.0, -17.9, UPPER), (7.9, -17.9, UPPER)], 1.1)
    # Stairs along the hall
    y0, y1 = -21.6, -18.3

    def climb(a: float, low: float, high: float, steps: int) -> None:
        z = low + (high - low) * np.arange(1, steps + 1) / steps
        H.blocks(m, [(a - 0.3 * (k + 1), a - 0.3 * k, y0, y1, max(z[k] - 1.0, -0.5), z[k]) for k in range(steps)], "stone", warm, bottom=True)

    climb(19.2, 0.06, UPPER, 37)
    H.blocks(m, [(5.5, 8.1, y0, -17.8, UPPER - 0.5, UPPER)], "stone", warm, bottom=True)
    climb(5.5, UPPER, FLOOR, 54)
    end = 5.5 - 0.3 * 54
    H.blocks(m, [(-13.8, end + 0.01, y0, -OUT + 0.01, FLOOR - 0.5, FLOOR)], "stone", warm, bottom=True)
    for y in (y0, y1):
        H.railing(m, [(19.2, y, 0.1), (8.1, y, UPPER)], 1.0)
        H.railing(m, [(5.5, y, UPPER), (end, y, FLOOR)], 1.0)
    H.railing(m, [(8.1, y0, UPPER), (5.5, y0, UPPER)], 1.0)
    H.railing(m, [(end, y0, FLOOR), (-13.8, y0, FLOOR), (-13.8, -OUT, FLOOR)], 1.0)
    for x, z in ((6.8, UPPER), (-12.2, FLOOR), (-3.0, 11.0)):
        H.column(m, x, y0 - 0.2, -0.5, z + 0.2, 0.28, "concrete", CONCRETE, segments=12)
    # Rooms below the concourse: counters, gates and shops
    H.blocks(m, [(12.0, 24.0, -14.6, 0.0, 0.0, UPPER - 0.5), (-24.0, -12.0, -14.6, 0.0, 0.0, UPPER - 0.5)], "stone", tone("#bcb5a8"))
    for x, words in ((18.0, "售票處 Tickets"), (-18.0, "便利商店")):
        H.panel(m, H.opening(x, 0.9, 9.0, 2.0), -14.62, "lamp", tone("#efe2c2", 0.34), solid=False)
        H.blocks(m, [(x - 5.0, x + 5.0, -14.85, -14.6, 3.1, 3.75)], "painted_metal", tone("#d4612a"), bottom=True)
        H.sign(m, words, x, -14.86, 3.25, 0.40, tone("#f7f4ea"), "hei", depth=0.01, surface="lamp")
    for x in np.arange(-10.5, 10.6, 1.05):
        H.blocks(m, [(x - 0.11, x + 0.11, -9.6, -8.0, 0.0, 1.05)], "painted_metal", tone("#b9bdbe"))
    H.blocks(m, [(-12.0, 12.0, -9.3, -8.3, 3.2, 3.8)], "painted_metal", tone("#33373a"), bottom=True)
    H.sign(m, "往月台  驗票閘門", 0.0, -9.31, 3.35, 0.32, tone("#ffd9a0"), "hei", depth=0.01, surface="lamp")
    N.lamps(m, [(x, y, UPPER - 0.62) for x in np.arange(-10.5, 11, 3.5) for y in (-16.6, -12.0, -6.5, -2.0)], (0.9, 0.9))
    for x in (-8.5, 8.5):
        H.blocks(m, [(x - 1.6, x + 1.6, -26.3, -25.7, 0.4, 0.5)], "painted_metal", tone("#6d7275"), bottom=True)
        H.blocks(m, [(x - 1.3, x + 1.3, -26.1, -25.9, 0.0, 0.4)], "painted_metal", tone("#6d7275"))
    N.lamps(m, [(x, -17.95, UPPER - 0.4) for x in np.arange(-22, 23, 4.0)], (2.4, 0.1), 0.18)


# --- shelters, bridge to the other station, paving -------------------------------------------------------------------

def _shelter(mesh: Mesh, ground, shape: Polygon) -> None:
    """A roof of glass on round columns over the outline from the map."""
    z = N.level_of(ground, shape) + 4.4
    glass = tone("#9fb5af", 0.6)
    for part in H.parts(shape):
        H.slab(mesh, part, z, z + 0.05, "glass", glass, bottom=True, solid=False)
        ring = np.asarray(part.exterior.segmentize(3.0).coords)[:, :2]
        N.bars(mesh, np.c_[ring[:-1], np.full(len(ring) - 1, z)], np.c_[ring[1:], np.full(len(ring) - 1, z)], 0.14, 0.26, "painted_metal", N.STEEL, solid=False)
        inner = part.buffer(-1.45)
        placed = []
        for line in (g.exterior if g.geom_type == "Polygon" else g for g in getattr(inner if not inner.is_empty else part.centroid.buffer(0.1), "geoms", [inner if not inner.is_empty else part.centroid.buffer(0.1)])):
            for d in np.arange(0, line.length, 3.5):
                p = np.array(line.interpolate(d).coords[0])
                if all(np.hypot(*(p - q)) > 6.5 for q in placed):
                    placed.append(p)
        for p in placed:
            low = float(ground(*p))
            H.column(mesh, *p, low - 0.6, z - low + 0.6, 0.24, "painted_metal", tone("#b3b7b6"), segments=12)
            arms = [p + 1.9 * np.array([np.cos(a), np.sin(a)]) for a in np.arange(4) * np.pi / 2]
            N.bars(mesh, [(*p, z - 0.75)] * 4, [(*q, z - 0.12) for q in arms], 0.09, 0.14, "painted_metal", N.STEEL, solid=False)


def _link(m: H.Placed) -> None:
    """The covered bridge from the concourse to the small station of the Liujia line."""
    path = H.stations([(-24.0, 14.0), (-34.0, 24.0), (-44.0, 38.0), (-58.0, 45.0), (-71.0, 46.5)], 25)
    n = np.gradient(path, axis=0)
    n = np.c_[-n[:, 1], n[:, 0]] / np.hypot(*n.T)[:, None]
    left, right = path + n * 1.9, path - n * 1.9
    H.lane(m, left, right, UPPER - 0.5, UPPER, "concrete", CONCRETE)
    H.lane(m, left + n * 0.3, right - n * 0.3, UPPER + 2.9, UPPER + 3.1, "roof_metal", ROOF)
    for side in (left, right):
        N.bars(m, np.c_[side, np.full(25, UPPER)], np.c_[side, np.full(25, UPPER + 2.9)], 0.08, 0.12, "painted_metal", N.STEEL, solid=False)
        for z in (0.12, 1.1):
            N.bars(m, np.c_[side[:-1], np.full(24, UPPER + z)], np.c_[side[1:], np.full(24, UPPER + z)], 0.1, 0.08, "painted_metal", N.STEEL)
    N.lamps(m, np.c_[path[1::2], np.full(12, UPPER + 2.82)], (0.3, 0.9))
    for k in (7, 13, 18):
        H.column(m, *path[k], -1.2, UPPER + 0.8, 0.45, "concrete", CONCRETE, segments=14)
    # Its far end stands on a landing with stairs, because the other station is an ordinary building of the map
    x, y = path[-1]
    H.blocks(m, [(x - 3.2, x + 0.2, y - 1.9, y + 1.9, UPPER - 0.5, UPPER)], "concrete", CONCRETE, bottom=True)
    steps = 37
    H.blocks(m, [(x - 3.2, x - 0.4, y - 1.9 - 0.3 * (k + 1), y - 1.9 - 0.3 * k, max(UPPER * (1 - (k + 1) / steps) - 0.7, -1.0), UPPER * (1 - k / steps)) for k in range(steps)], "concrete", tone("#b8b4aa"), bottom=True)
    H.column(m, x - 1.6, y, -1.2, UPPER + 0.8, 0.45, "concrete", CONCRETE, segments=14)
    for q in (x - 3.2, x - 0.4):
        H.railing(m, [(q, y - 1.9, UPPER), (q, y - 1.9 - 0.3 * steps, 0.1)], 1.0)
    H.railing(m, [(x - 3.2, y - 1.9, UPPER), (x - 3.2, y + 1.9, UPPER), (x + 0.2, y + 1.9, UPPER)], 1.1)


def _sculpture(m: H.Placed, pond: Polygon | None) -> None:
    """The long black pond east of the foot of the roof, with upright panes of green glass at its head."""
    shape = pond if pond is not None else box(19.7, -87.5, 22.7, -73.0)
    H.slab(m, shape.buffer(0.45, join_style="mitre").difference(shape), -1.0, 0.32, "stone", tone("#3f4144"))
    H.slab(m, shape, -1.0, 0.16, "glass", (0.012, 0.016, 0.018))
    x = shape.centroid.x
    for k, (w, h) in enumerate(((1.2, 1.9), (1.9, 3.2), (2.4, 5.0), (1.7, 3.8), (1.0, 2.4))):
        y = shape.bounds[3] - 0.6 - k * 0.55
        H.blocks(m, [(x - w / 2, x + w / 2, y - 0.02, y + 0.02, 0.1, h)], "glass", tone("#4f7f76", 0.42), solid=k == 2)


def build(frame, ground, features) -> Mesh:
    mesh = Mesh()
    hall = np.array(_on_map(frame, box(-40, -30, 40, 30)).exterior.segmentize(4).coords)
    level = float(np.median(ground(hall[:, 0], hall[:, 1]))) + 0.05
    m = _axes(frame, mesh, level)
    _roof(m)
    for half in (H.Placed(m, 0, 0, 0, 180.0), H.Placed(m, 0, 0, 0, 0.0)):
        _platform(half)
        _hall(half)
        _foot(half)
    _link(m)
    ponds = [Polygon(m.local(*np.asarray(f["points"], float)[:, :2].T)) for f in features if f["kind"] == "natural" and f["type"] == "water" and f["shape"] == "area"]
    _sculpture(m, next((p for p in ponds if p.area < 80 and p.centroid.distance(Point(21.2, -80.0)) < 12), None))
    shelters = [Polygon(f["points"]).buffer(0) for f in features if replaces(f) and f["shape"] == "area" and f["tags"].get("amenity") == "shelter"]
    for shape in shelters:
        _shelter(mesh, ground, shape)
    yard = _on_map(frame, box(-60, -64, 74, 62))
    taken = [Polygon(f["points"]).buffer(0.3) for f in features if f["shape"] == "area" and f["tags"].get("amenity") == "parking" or f["kind"] == "building" and f["shape"] == "area" and not replaces(f)]
    inner = _on_map(frame, unary_union([Polygon([*_oval(30.1, -30.1, 1.5), *(-_oval(30.1, -30.1, 1.5))]), box(-51, -20, 62, 20), box(-62, -20, 51, 20)]))
    N.pave(mesh, ground, yard.difference(unary_union([N.streets(features, yard), inner, *taken])), tone("#b9b2a4"))
    return mesh


def trees(frame, features) -> list[dict]:
    """Rows of young trees along the edge of the square."""
    m = _axes(frame, Mesh())
    return H.plants(m, "broadleaf", [(x, -66.0) for x in np.arange(-10, 70, 9.0) if abs(x - 21) > 6], 6.0) + H.plants(m, "broadleaf", [(x, 66.0) for x in np.arange(-10, 70, 9.0)], 6.0)
