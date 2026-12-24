"""The Yimin temple of Fangliao in Xinpu: three courts wide behind a terrace, two bell towers, the gate of honour with its lions, and the grass mounds of the fallen on the hill behind."""

from __future__ import annotations

import numpy as np
from shapely.geometry import Point, Polygon, box
from shapely.ops import unary_union

from ..mesh import Mesh
from . import _county_north as N
from . import _hsinchu_parts as H
from ._hsinchu_parts import Hall, tone

NAME = "新埔褒忠亭義民廟"
POSITION = (24.84420, 121.03640)
REACH = 170.0
VIEW = ((24.84378, 121.03625), (24.84425, 121.03642))
FLOODLIGHT = 0.35
SOURCES = [
    H.OSM, N.SURVEY,
    {"source": "褒忠亭義民廟：1788 年始建、1790 年落成，1899 至 1904 年重建；兩堂兩廊兩橫屋，正殿五開間", "license": "CC BY-SA 4.0", "credit": "Wikipedia contributors", "url": "https://zh.wikipedia.org/wiki/褒忠亭義民廟"},
    N.photos("Baozhong Yimin Temple", "halls, towers, statues and tomb"),
    N.photos("Paifang of the Baozhong Yimin Temple", "gate and lions; its height is estimated from them"),
]
KEY = "county_yimin_temple"
ANCHOR, GATE, OVEN, TOMB, SECOND = "褒忠亭義民廟", "褒忠亭牌樓", "金亭", "義民塚", "附塚"
FACING = 193.4
SPOTS = [(-26, 6), (28, -7), (-17, 11), (19, 3), (-16.5, -3.8), (14.3, -11.2)]  # wings and towers, unnamed on the map
UP = 0.62  # height of the terrace above the square
ROOF, WALL, LINE = N.ORANGE, tone("#cfa793", 0.95), tone("#d9d0bf")
CREAM = tone("#d6b66c", 0.8)
replaces = N.marked(KEY)


def amend(features: list[dict]) -> None:
    N.mark(features, KEY, ANCHOR, [(0, 0), *SPOTS])
    for f in features:
        if f["kind"] == "building" and f["tags"].get("name") == GATE:
            f["tags"]["landmark"] = KEY
        elif f["kind"] == "building" and f["tags"].get("name") == OVEN and (anchor := N.find(features, ANCHOR, near=N.middle(f), reach=90)):
            f["tags"]["landmark"] = KEY if anchor else ""
    house = N.find(features, ANCHOR)
    N.paved(features, KEY, house, N.middle(house) if house else None, lambda: [N.corners(_plot(features).placed(Mesh(), 0.0), -35.0, 35.0, -12.0, 32.0)])


def _plot(features) -> H.Plot:
    return H.plot(N.find(features, ANCHOR)["points"], FACING)


def _gate_spot(frame, features) -> tuple[float, float]:
    gate = N.find(features, GATE)
    return tuple(N.middle(gate)) if gate else frame.to_local(24.843550, 121.036272)


def _gate_axes(frame, features, mesh: Mesh, z: float = 0.0) -> H.Placed:
    return H.Placed(mesh, *_gate_spot(frame, features), z, FACING)


def _tomb(frame, features) -> np.ndarray:
    tomb = N.find(features, TOMB, ("amenity",))
    return N.middle(tomb) if tomb else np.array(frame.to_local(24.844782, 121.036561))


def site(frame, ground, features) -> list[dict]:
    plot = _plot(features)
    m = plot.placed(Mesh(), 0.0)
    ring = lambda x0, x1, y0, y1, at=m: at.world([(x0, y0, 0), (x1, y0, 0), (x1, y1, 0), (x0, y1, 0)])[:, :2]
    front = np.asarray(ring(-32, 32, -13, -9))
    level = float(np.median(ground(*front.T)))
    gate = _gate_axes(frame, features, Mesh())
    pad = ring(-9.5, 9.5, -1.6, 5.0, gate)
    return [N.pad(ground, ring(-33.0, 33.0, -12.0, 31.0), level, 5.0), {"ring": pad.tolist(), "height": float(np.median(ground(*np.asarray(ring(-8, 8, 4, 8, gate)).T))) + 0.1, "fade": 3.0}]


# --- the temple -----------------------------------------------------------------------------------------------------

def _screen(m: H.Placed, x0: float, x1: float, words: str) -> None:
    """The low wall between the middle hall and a wing: patterned brick, an eight-sided red door, windows with bars."""
    y, top, middle = 0.5, 2.95, (x0 + x1) / 2
    door = Polygon([(middle - 0.85, 0.0), (middle + 0.85, 0.0), (middle + 1.15, 0.7), (middle + 1.15, 1.6), (middle + 0.6, 2.25), (middle - 0.6, 2.25), (middle - 1.15, 1.6), (middle - 1.15, 0.7)])
    windows = [H.opening(middle + s * (x1 - x0) * 0.33, 0.95, 1.5, 0.9).buffer(0.22) for s in (-1, 1)]
    for low, high, skin in ((0.0, 0.55, ("stone", N.STONE)), (0.55, top, ("brick", WALL))):
        H.panel(m, box(x0, low, x1, high).difference(unary_union([door, *windows])), y, *skin, depth=0.4, back=True)
    H.panel(m, door, y + 0.3, "wood", tone("#b32a22"), depth=0.05, back=True)
    H.panel(m, door.buffer(0.16).difference(door), y - 0.03, "stone", LINE, depth=0.03, solid=False)
    H.panel(m, H.opening(middle, 0.0, 0.03, 2.2), y + 0.28, "wood", H.DARK, solid=False)
    for w in windows:
        H.panel(m, w, y + 0.25, "wood", (0.03, 0.025, 0.02), depth=0.05, back=True)
        H.panel(m, w.buffer(0.10).difference(w), y - 0.03, "stone", LINE, depth=0.03, solid=False)
        a, b, c, d = w.bounds
        H.blocks(m, [(q - 0.045, q + 0.045, y + 0.10, y + 0.2, b + 0.02, d - 0.02) for q in np.linspace(a, c, 8)[1:-1]], "stone", LINE, solid=False)
    H.moulding(m, x0, x1, [(0.5, 0.6, 0.04), (top - 0.45, top - 0.35, 0.04)], "stone", LINE, y=y, ends=False)
    H.sign(m, words, middle, y - 0.02, top - 0.33 - 0.0, 0.26, tone("#4a3a2a"), depth=0.01)
    N.coping(m, x0, x1, y - 0.35, y + 0.75, top, ROOF)


def _wing(m: H.Placed, x0: float, x1: float, depth: float) -> None:
    """One of the long outer wings: a hall that looks to the square, and rooms behind it."""
    middle, w = (x0 + x1) / 2, x1 - x0
    look = N.Look(wall=("brick", WALL), tile=ROOF, crown=0.25)
    H.block(m, x0, x1, 0.0, depth, -1.2, 0.0, "stone", H.GRANITE)
    front = [H.opening(middle, 0.0, 2.0, 2.6), *(H.opening(middle + s * w * 0.32, 0.95, 1.5, 1.35) for s in (-1, 1))]
    H.wall(m, (x0 + 0.5, 0.0, x1 - 0.5, 3.5), front, "brick", WALL, y=1.9, reveal=0.2, bars=(4, 1), frame=N.STONE, pane=(0.03, 0.025, 0.02), trim=(0.12, 0.04, "stone", LINE))
    H.blocks(m, [(x0 + 0.5, x0 + 0.8, 1.9, depth - 0.3, 0.0, 3.5), (x1 - 0.8, x1 - 0.5, 1.9, depth - 0.3, 0.0, 3.5), (x0 + 0.5, x1 - 0.5, depth - 0.6, depth - 0.3, 0.0, 3.5)], "brick", WALL)
    H.blocks(m, [(x0 + 0.44, x0 + 0.86, 1.85, depth - 0.3, 0.0, 0.8), (x1 - 0.86, x1 - 0.44, 1.85, depth - 0.3, 0.0, 0.8)], "stone", N.STONE)
    for x in np.linspace(x0 + 0.5, x1 - 0.5, 4):
        H.temple_column(m, x, 0.35, 0.0, 3.35, 0.17)
    H.painted_beam(m, x0 + 0.5, x1 - 0.5, 0.35, 3.0, 0.4)
    H.hip_gable_roof(m, x0 - 0.35, x1 + 0.35, -0.7, 9.4, 3.5, 2.1, 1.7, ROOF, lift=0.4, reach=2.4, crown=0.3, tail=0.5)
    back = m.side(x0, depth, 90.0)  # ridge along the wing
    H.gable_roof(back, 0.0, depth - 8.4, 0.05, w - 0.05, 3.3, 1.75, look.tile, crown=0.2, tail=0.3, ridge_height=0.36, gable=("brick", WALL), wall_y=(0.4, w - 0.4), decorated=False)
    for side, x in ((90.0, x0 + 0.48), (270.0, x1 - 0.48)):  # windows along the outside
        face = m.side(x, depth if side == 90 else 0.0, side)
        for q in np.arange(4.0, depth - 3.0, 3.6):
            H.panel(face, H.opening(q, 1.0, 1.1, 1.3), -0.01, "wood", (0.035, 0.03, 0.025), solid=False)
            H.panel(face, H.opening(q, 0.9, 1.3, 1.5).difference(H.opening(q, 1.0, 1.1, 1.3)), -0.03, "stone", LINE, solid=False)


def _side_house(m: H.Placed, x0: float, x1: float, y0: float, y1: float) -> None:
    look = N.Look(wall=("brick", WALL), tile=ROOF, crown=0.3)
    w = x1 - x0
    N.house(H.Placed(m, (x0 + x1) / 2, y0, 0.0, 180.0), w, y1 - y0, 3.3, 1.9, look, [(-w * 0.28, 0.9, 1.0, 1.2, "bars"), (0.0, 0.0, 1.5, 2.3, "door"), (w * 0.28, 0.9, 1.0, 1.2, "bars")])


def _lantern_tower(m: H.Placed, x: float, y: float) -> None:
    """A stone lantern of several tiers on a base of rubble with sloping sides."""
    ring = lambda k, z: [(x - k, y - k, z), (x + k, y - k, z), (x + k, y + k, z), (x - k, y + k, z)]
    m.add(np.concatenate([ring(1.55, -0.6), ring(1.15, 1.5)]), H._BOX, "cobble", tone("#a5834f"))
    grey = tone("#8b8475")
    H.blocks(m, [(x - 1.2, x + 1.2, y - 1.2, y + 1.2, 1.5, 1.72), (x - 0.8, x + 0.8, y - 0.8, y + 0.8, 1.72, 2.5), (x - 0.62, x + 0.62, y - 0.62, y + 0.62, 2.5, 2.7)], "stone", grey, bottom=True)
    m.lathe((x, y, 2.7), [(0.42, 0), (0.30, 0.35), (0.42, 0.7), (0.62, 0.78), (0.62, 0.92), (0.36, 1.0), (0.36, 1.55)], "stone", grey, segments=6, smooth=False)
    m.lathe((x, y, 3.78), [(0.30, 0), (0.30, 0.38)], "lamp", tone("#ffcf8a", 0.5), segments=6, solid=False)
    for z, r in ((4.15, 1.05), (4.9, 0.7)):
        m.lathe((x, y, z), [(0.3, -0.05), (r, 0.10), (r * 0.96, 0.18), (r * 0.42, 0.42), (r * 0.36, 0.66)], "stone", grey, segments=6, smooth=False)
    m.lathe((x, y, 5.5), [(0.22, 0), (0.30, 0.16), (0.10, 0.34), (0.02, 0.62)], "stone", grey, segments=8)


def _temple(m: H.Placed, w: float, d: float) -> None:
    """Front hall, court with covered ways, main hall; to both sides a walled yard with a tower, and the wings."""
    half = w / 2
    outer = [(-half - 10.6, -half - 23.2), (half + 10.6, half + 23.2)]  # wings, as far out as the map has them
    H.block(m, -half - 23.2, half + 23.2, -10.0, d + 1.0, -1.7, 0.0, "stone", tone("#a8a298"))
    H.stairs(m, -half - 12.0, half + 12.0, -10.0, -UP, 0.0, "stone", tone("#8f8b84"), run=0.42, rise=0.155)
    H.stairs(H.Placed(m, 0, 0, 0, 180.0), -half - 23.2, -half - 12.0, -10.0, -UP, 0.0, "stone", tone("#8f8b84"), run=0.3, rise=0.155)
    H.stairs(H.Placed(m, 0, 0, 0, 180.0), half + 12.0, half + 23.2, -10.0, -UP, 0.0, "stone", tone("#8f8b84"), run=0.3, rise=0.155)
    # A front of 20 m in five parts: porch of three bays between two rooms with stone windows
    room = 5.0
    H.hall(H.Placed(m, 0.0, 0.0, 0.14, 180.0), Hall(w - 2 * room, 7.4, eave=4.1, rise=2.1, porch=2.3, bays=3, back="open", name="褒忠亭", lanterns=4, plinth=0.0, figures=1.5, overhang=1.0, roof=ROOF, brick=WALL))
    for s in (-1, 1):
        look = N.Look(wall=("brick", WALL), tile=ROOF, crown=0.95, tail=0.95, ridge=(H.TILE_RED, H.RIDGE_CREAM, H.RIDGE_BLUE))
        at = H.Placed(m, s * (half - room / 2), 0.25, 0.14, 180.0)
        N.house(at, room, 6.9, 3.55, 1.85, look, [(0.0, 1.05, 1.15, 1.35, "bars")], over=0.8, side=0.35)
        H.panel(at, H.opening(0.0, 2.75, 3.6, 0.42), -0.03, "stone", LINE, solid=False)
        H.blocks(at, [(x - 0.17, x + 0.17, -0.06, 0.0, 0.1, 3.3) for x in (-2.33, 2.33)], "stone", LINE, solid=False)
    main = 14.6
    for x0, x1, opens in ((-half, -half + 2.9, 1.0), (half - 2.9, half, -1.0)):
        H.corridor(m, (x0, x1, 7.3, main), 3.2, opens)
    H.block(m, -half + 2.9, half - 2.9, 7.4, main, -0.1, 0.02, "stone", tone("#9b958a"))
    H.hall(H.Placed(m, 0.0, main, 0.45, 180.0), Hall(w, d - main - 1.0, eave=4.8, rise=2.7, porch=2.4, bays=5, front="open", altar=True, stepped=0.5, lanterns=5, figures=0.9, plinth=0.3, roof=N.OLD_TILE, brick=WALL, name="褒忠"))
    for s, words in ((-1, "福祿"), (1, "吉祥")):
        inner, far = s * half, s * (half + 10.6)
        x0, x1 = sorted((inner, far))
        _screen(m, x0, x1, words[::-1])
        _side_house(m, x0 + 0.3, x1 - 0.3, 15.5, d)
        N.pavilion(m, s * (half + 5.0), 8.4, 0.0, 3.1, 3.7, 6, ROOF, floors=2, rise=2.1, seat=False)
        m.lathe((s * (half + 5.0), 8.4, 0.3), [(2.2, 0), (2.2, 3.7)], "plaster", tone("#b5614a"), segments=6, smooth=False)
        _lantern_tower(m, s * (half + 6.8), -5.6)
        N.guardian(m, s * (half + 1.3), -8.4, 0.0, 1.15, tone("#77766f"), -s, 1.25)
    for (a, b), s in zip(outer, (-1, 1)):
        _wing(m, *sorted((a, b)), d)
    burner(m, 0.0, -5.0)


def burner(m: H.Placed, x: float, y: float) -> None:
    """The golden incense burner in the middle of the terrace."""
    gold = tone("#d9a62c", 0.85)
    m.lathe((x, y, 0.0), [(0.75, 0), (0.75, 0.22), (0.5, 0.3), (0.42, 0.55), (0.75, 0.8), (0.92, 1.15), (0.85, 1.4), (0.95, 1.48)], "gold", gold, segments=20)
    for k in range(6):
        a = k * np.pi / 3
        m.beam((x + 0.72 * np.cos(a), y + 0.72 * np.sin(a), 1.45), (x + 0.66 * np.cos(a), y + 0.66 * np.sin(a), 2.25), 0.1, 0.1, "gold", gold, solid=False)
    m.lathe((x, y, 2.2), [(1.25, 0.05), (1.2, 0.14), (0.6, 0.4), (0.4, 0.5), (0.42, 0.75), (0.75, 0.72), (0.35, 1.0), (0.12, 1.2), (0.16, 1.35), (0.02, 1.6)], "gold", gold, segments=12)
    m.lathe((x, y, 2.2), [(0.0, 0.0), (1.25, 0.05)], "gold", gold, segments=12)


# --- gate, square, tombs ---------------------------------------------------------------------------------------------

def _gate(m: H.Placed, low: float) -> None:
    """The gate of 1950s fashion at the head of its stairs: four posts, five roofs, white balustrades, a carved ramp."""
    H.block(m, -8.6, 8.6, -1.4, 4.0, -1.8, 0.0, "stone", H.GRANITE)
    N.archway(m, (-6.1, -2.75, 2.75, 6.1), (4.1, 5.4, 4.1), ((-3.9, 3.9, 8.3), (-7.6, -3.1, 6.5), (3.1, 7.6, 6.5)), 1.15, ("褒忠亭", "義以教民"), size=0.72)
    H.stairs(m, -6.6, -1.7, -1.4, low, 0.0, "stone", tone("#8f8b84"), run=0.34)
    foot = H.stairs(m, 1.7, 6.6, -1.4, low, 0.0, "stone", tone("#8f8b84"), run=0.34)
    m.beam((0.0, foot, low - 0.10), (0.0, -1.4, -0.10), 2.6, 0.35, "stone", tone("#b5afa2"))
    for k in np.linspace(0.12, 0.88, 5):
        N.ball(m, (0.35 * np.sin(k * 14), foot + (-1.4 - foot) * k, low * (1 - k) + 0.1), (0.8, 0.42, 0.16), "stone", tone("#8d887b"), 25 * (-1) ** int(k * 10), 8, solid=False)
    for x in (-6.6, -1.7, 1.7, 6.6):
        path = np.array([(x, foot, low), (x, -1.4, 0.0)])
        for a, b in zip(path, path[1:]):
            m.beam(a + [0, 0, 0.85], b + [0, 0, 0.85], 0.14, 0.12, "stone", N.WHITE)
            m.beam(a + [0, 0, 0.42], b + [0, 0, 0.42], 0.08, 0.42, "stone", N.WHITE)
            for t in np.linspace(0, 1, 5):
                q = a + (b - a) * t
                H.blocks(m, [(x - 0.13, x + 0.13, q[1] - 0.13, q[1] + 0.13, q[2] - 0.4, q[2] + 1.05)], "stone", N.WHITE)


def _great_lion(target: H.Placed, x: float, y: float, side: float) -> None:
    """One of the two huge golden lions that climb over a ball, its rump outwards and to the back."""
    H.blocks(target, [(x - 2.1, x + 2.1, y - 2.0, y + 2.0, -0.9, 0.75)], "stone", tone("#7d7a74"))
    m = H.Placed(target, x, y, 0.75, 180.0 + side * 38.0)
    body, dark, black = ("plaster", CREAM), ("plaster", tone("#b5995c")), ("plaster", (0.02, 0.018, 0.015))
    round_ = lambda spots, radii, skin, segments=14: [N.ball(m, p, radii, *skin, segments=segments) for p in spots]
    pair = lambda a, b, c: [(-a, b, c), (a, b, c)]
    round_([(0, -0.95, 0.95)], (0.95, 0.95, 0.95), body, 18)
    round_([(0, 0.30, 1.62)], (0.74, 1.25, 0.72), body, 16)
    round_([(0, 1.35, 1.28)], (0.80, 0.80, 0.98), body, 16)
    round_([(0, -0.95, 2.55)], (0.74, 0.66, 0.62), body, 16)
    round_([(0, -1.52, 2.56)], (0.52, 0.38, 0.22), body)
    round_([(0, -1.86, 2.68)], (0.21, 0.14, 0.14), dark, 10)
    round_([(0, -1.42, 2.06)], (0.44, 0.40, 0.15), body)
    H.blocks(m, [(-0.42, 0.42, -1.68, -1.0, 2.1, 2.44)], "plaster", tone("#8a2a22"), bottom=True, solid=False)
    H.blocks(m, [(k - 0.045, k + 0.045, -1.76, -1.68, z, z + 0.12) for k, z in ((-0.33, 2.32), (0.33, 2.32), (-0.26, 2.16), (0.26, 2.16), (-0.1, 2.36), (0.1, 2.36))], "plaster", N.WHITE, bottom=True, solid=False)
    round_(pair(0.30, -1.50, 2.88), (0.15, 0.13, 0.13), ("plaster", N.WHITE), 10)
    round_(pair(0.30, -1.62, 2.88), (0.07, 0.05, 0.07), black, 8)
    round_(pair(0.33, -1.44, 3.06), (0.26, 0.18, 0.10), dark, 10)
    round_(pair(0.70, -0.85, 2.95), (0.12, 0.22, 0.22), body, 10)
    curls = [(0.80 * np.sin(k), -0.55 - 0.35 * np.cos(k) * 0.3, 2.5 + 0.72 * np.cos(k)) for k in np.linspace(-2.2, 2.2, 9)] + [(0.62 * np.sin(k), -0.18, 2.45 + 0.60 * np.cos(k)) for k in np.linspace(-1.9, 1.9, 7)]
    round_(curls, (0.25, 0.25, 0.25), dark, 8)
    for s in (-1, 1):
        m.beam((s * 0.62, -0.05, 1.75), (s * 0.48, -1.15, 1.72), 0.40, 0.42, *body)
    round_(pair(0.46, -1.30, 1.70), (0.27, 0.34, 0.20), body, 10)
    round_(pair(0.66, 1.25, 0.92), (0.36, 0.62, 0.80), body, 12)
    round_(pair(0.74, 0.80, 0.20), (0.30, 0.46, 0.22), body, 10)
    round_([(0, 1.65, 2.30), (-0.32, 1.80, 2.02), (0.32, 1.80, 2.02), (0, 1.35, 2.35), (0.1, 1.75, 2.72)], (0.32, 0.32, 0.36), dark, 10)


def _mound(mesh: Mesh, ground, spot, radius: float, high: float, stone: bool) -> None:
    """A grave of the fallen: a low hill of grass held by a wall in front, a carved headstone with wings, a paved yard."""
    x, y = spot
    z = lambda px, py: np.asarray(ground(px, py), float) + high * np.clip(1 - ((np.asarray(px) - x) ** 2 + (np.asarray(py) - y) ** 2) / radius**2, 0, 1) - 0.05
    t = np.linspace(0, 2 * np.pi, 41)
    r = np.linspace(0.02, 1.0, 9)[:, None] * radius
    px, py = x + r * np.cos(t), y + r * np.sin(t)
    N.sheet(mesh, np.stack([px, py, z(px, py)], -1), "grass", tone("#7f8f4e"))
    front = H.Placed(mesh, x, y - radius * 0.93, 0.0, 180.0)
    foot = float(np.median(ground(x + np.linspace(-6, 6, 9), np.full(9, y - radius - 3.0))))
    at = H.Placed(mesh, x, y - radius * 0.93, foot, 180.0)
    k = radius / 17.0
    arc = np.linspace(-1.15, 1.15, 15)
    line = np.c_[radius * np.sin(arc), radius * 0.93 - radius * np.cos(arc)]
    tops = np.array([float(ground(*front.world([(a, b, 0)])[0][:2])) for a, b in line]) - foot
    for (a, b), (c, d), p, q in zip(line, line[1:], tops, tops[1:]):
        at.beam((a, b, p + 0.35 * k), (c, d, q + 0.35 * k), 0.4, 1.9 * k, "stone", tone("#9a9284"))
        H.blocks(at, [(a - 0.24, a + 0.24, b - 0.24, b + 0.24, p - 0.8, p + 1.7 * k)], "stone", tone("#a59d8e"))
        N.ball(at, (a, b, p + 1.85 * k), (0.2, 0.2, 0.26), "stone", tone("#a59d8e"), segments=6)
    # Headstone: a middle with a curved top, two stepped wings, an altar before it
    grey = tone("#b3a88f")
    shape = Polygon([(-1.05, 0), (1.05, 0), (1.05, 2.35), (0.6, 2.75), (0, 2.9), (-0.6, 2.75), (-1.05, 2.35)])
    wing = Polygon([(1.05, 0), (3.1, 0), (3.1, 0.8), (2.6, 1.0), (2.4, 1.6), (1.7, 2.0), (1.05, 2.1)])
    scale = lambda s: Polygon([(a * k, b * k) for a, b in s.exterior.coords])
    for s in (shape, wing, Polygon([(-a, b) for a, b in wing.exterior.coords[::-1]])):
        H.panel(at, scale(s), -0.9, "stone", grey, depth=1.4)
    H.panel(at, scale(shape.buffer(-0.28)), -0.93, "stone", tone("#8f8570"), solid=False)
    H.blocks(at, [(-3.4 * k, 3.4 * k, -2.3, -1.5, -0.6, 0.85 * k), (-3.6 * k, 3.6 * k, -2.4, -1.4, 0.85 * k, 0.98 * k)], "stone", grey, bottom=True)
    at.lathe((0, -1.95, 0.98 * k), [(0.12, 0), (0.3, 0.12), (0.34, 0.3), (0.26, 0.36)], "stone", tone("#6f6a60"), segments=10)
    if stone:
        words = "粵東褒忠義民總塚"
        for i, letter in enumerate(words):
            H.sign(at, letter, 0.0, -0.95, (2.35 - i * 0.24) * k, 0.2 * k, tone("#d8b35a"), depth=0.01)
    H.block(at, -7.5 * k, 7.5 * k, -8.5 * k, 0.2, -1.2, 0.05, "stone", tone("#a19a8c"))
    H.balustrade(at, [(-7.5 * k, -8.5 * k, 0.05), (-7.5 * k, -0.6, 0.05)], 0.9)
    H.balustrade(at, [(7.5 * k, -0.6, 0.05), (7.5 * k, -8.5 * k, 0.05)], 0.9)


def build(frame, ground, features) -> Mesh:
    mesh = Mesh()
    plot = _plot(features)
    flat = plot.placed(Mesh(), 0.0)
    line = flat.world(np.c_[np.linspace(-20, 20, 21), np.full(21, -11.6), np.zeros(21)])
    level = float(np.median(ground(line[:, 0], line[:, 1])))
    m = plot.placed(N.Fine(mesh), level + UP + 0.04)
    _temple(m, plot.width, plot.depth)
    oven = N.find(features, OVEN, near=(plot.x, plot.y), reach=90)
    if oven:
        x, y = N.middle(oven)
        z = float(ground(x, y))
        mesh.lathe((x, y, z - 0.6), [(3.0, 0), (3.0, 0.8), (2.5, 0.9), (2.5, 3.6)], "brick", WALL, segments=8, smooth=False)
        N.spire(mesh, x, y, z + 3.0, 3.6, 1.0, 8, ROOF, 1.9)
        mesh.lathe((x, y, z + 3.9), [(1.7, 0), (1.7, 1.3)], "brick", tone("#b98a4a"), segments=8, smooth=False)
        N.spire(mesh, x, y, z + 5.2, 2.6, 1.5, 8, ROOF)
    gate = _gate_axes(frame, features, mesh, float(ground(*_gate_spot(frame, features))) + 0.05)
    low = gate.world([(0, -8.0, 0)])[0]
    down = min(float(ground(*low[:2])) - gate.origin[2], -0.5)
    _gate(gate, down)
    for s in (-1, 1):
        lion = next((N.middle(f) for f in features if f["tags"].get("name") == "石獅" and f["shape"] == "area" and (gate.local(*N.middle(f))[0][0] > 0) == (s > 0) and np.hypot(*gate.local(*N.middle(f))[0]) < 25), None)
        x, y = gate.local(*lion)[0] if lion is not None else (s * 7.6, -9.5)
        x = s * max(abs(x), 9.0)  # beside the stairs, not on them
        spot = gate.world([(x, y, 0)])[0]
        _great_lion(H.Placed(mesh, *spot[:2], float(ground(*spot[:2])), FACING), 0.0, 0.0, s)
    # Paved square from the gate to the terrace, and the lower court before the gate
    parking = unary_union([Polygon(f["points"]).buffer(0.2) for f in features if f["kind"] == "amenity" and f["shape"] == "area" and "parking" in f["type"]])
    middle = gate.local(plot.x, plot.y)[0]
    yard = Polygon(gate.world([(-8, 4, 0), (8, 4, 0), (middle[0] + 30, middle[1] - 10.5, 0), (middle[0] - 32, middle[1] - 10.5, 0)])[:, :2])
    fore = Polygon(gate.world([(-13, -16, 0), (13, -16, 0), (13, -3.2, 0), (-13, -3.2, 0)])[:, :2])
    taken = unary_union([N.streets(features, yard), parking])
    N.pave(mesh, ground, yard.difference(taken), tone("#8f8d88"))
    N.pave(mesh, ground, fore.difference(taken), tone("#8f8d88"))
    for shape in (Point(*_tomb(frame, features)),):
        _mound(mesh, ground, (shape.x, shape.y), 17.0, 2.4, True)
    second = N.find(features, SECOND, ("amenity",), near=_tomb(frame, features), reach=120)
    if second:
        _mound(mesh, ground, N.middle(second), 9.0, 1.6, False)
    return mesh


def trees(frame, features) -> list[dict]:
    """Palms at the gate and along the garden, thick wood on the hill around the graves."""
    plot = _plot(features)
    m, gate = plot.placed(Mesh(), 0.0), _gate_axes(frame, features, Mesh())
    x, y = _tomb(frame, features)
    rng = np.random.default_rng(7)
    wood = [(x + r * np.cos(a), y + r * np.sin(a)) for r, a in zip(rng.uniform(22, 44, 90), rng.uniform(-0.6, np.pi + 0.6, 90))]
    return (H.plants(gate, "royal_palm", [(-11, -1), (11, -1), (-15, 3), (15, 3), (-20, 0), (20, 0)], 11.0) + H.plants(m, "royal_palm", [(s * q, 33.0) for s in (-1, 1) for q in (6, 14, 23, 31)], 12.0)
            + H.plants(m, "broadleaf", [(s * q, 36.0) for s in (-1, 1) for q in (2, 10, 19, 27)], 9.0) + [{"species": "broadleaf", "x": float(a), "y": float(b), "height": float(h)} for (a, b), h in zip(wood, rng.uniform(8, 12, 90))])
