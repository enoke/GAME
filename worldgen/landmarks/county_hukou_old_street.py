"""The old street of Hukou: two rows of narrow brick houses with one wide arch each, built between 1916 and 1920, the temple 三元宮 at its east end and the old cinema 復興戲院."""

from __future__ import annotations

import numpy as np
from shapely.geometry import Polygon, box
from shapely.ops import unary_union

from ..geo import LocalFrame
from ..mesh import Mesh
from . import _county_north as N
from . import _hsinchu_parts as H
from ._hsinchu_parts import Hall, tone

NAME = "湖口老街"
POSITION = (24.87705, 121.05755)
REACH = 200.0
VIEW = ((24.876985, 121.05700), (24.87710, 121.05790))
FLOODLIGHT = 0.2
SOURCES = [
    H.OSM, N.SURVEY,
    {"source": "湖口老街：1916 至 1920 年建成的紅磚街屋，拱寬約 4 至 5 公尺，二樓多為三扇窗；三元宮 1917 至 1918 年改建", "license": "CC BY-SA 4.0", "credit": "Wikipedia contributors", "url": "https://zh.wikipedia.org/wiki/湖口老街"},
    N.photos("Hukou Old Street", "arcades, parapets, name fields, ceilings; heights are estimated against cars"),
    N.photos("Hukou Sanyuan Temple", "front, court, side walls"),
]
KEY = "county_hukou_old_street"
TEMPLE = "湖口三元宮"
SPOTS = [(0.0, 0.0), (-11.1, 14.1), (1.7, 16.7), (-9.5, 56.1), (-15.8, -5.0)]  # from the middle of the temple: ovens, stage, side house
START, HEADING = (24.8770181, 121.0570703), 351.12  # west end of the southern row, and the way its houses look
# Lots of the survey: borders along the street in metres from START, and heights. The front line of a row is given at a few places.
SOUTH = [-0.1, 5.1, 9.8, 14.0, 18.2, 22.5, 26.8, 31.0, 35.2, 39.2, 42.9, 47.6, 51.8, 56.5, 60.2, 63.9, 68.9, 73.0, 77.2, 81.1, 84.9, 88.8, 92.7, 96.5, 102.4, 108.0, 113.5, 119.1, 124.7, 130.3]
NORTH = [14.7, 19.9, 24.9, 30.8, 34.8, 39.1, 43.2, 47.2, 52.1, 56.2, 60.3, 64.4, 68.5, 72.6, 76.8, 80.9, 85.0, 89.2, 93.6, 97.9, 101.8, 105.7, 109.8, 114.0, 118.1, 122.4, 126.9]
TALL = {(-1, 88.8): 9.7, (-1, 92.7): 9.7, (1, 43.2): 12.8, (1, 47.2): 12.4, (1, 52.1): 13.5, (1, 56.2): 10.3, (1, 60.3): 9.6, (1, 101.8): 10.3, (1, 109.8): 10.4, (1, 114.0): 13.4}  # new houses behind an old front
FRONTS = {-1: ([0, 130], [0.2, 1.35]), 1: ([14, 24.9, 25.0, 131], [7.7, 7.75, 8.5, 9.45])}
DEPTH = {-1: 39.0, 1: 28.5}
SQUARE, TEMPLE_YARD = (131.5, 158.5, -19.0, 21.5), (-10.5, 10.5, -8.0, 27.2)  # between temple and stage, along the street; and the temple, in its own axes
# Name fields that can be read on photos, as they stand from left to right. Which house bears which name is a guess.
NAMES = {(1, 14.7): "豐瑞", (1, 19.9): "興泉", (1, 68.5): "昌泰", (1, 76.8): "和義", (1, 93.6): "吳", (-1, 5.1): "春源", (-1, 9.8): "春寅", (-1, 14.0): "林", (-1, 42.9): "寅建", (-1, 63.9): "吳", (-1, 102.4): "羅"}

BRICK, PALER, STUCCO, GREEN = tone("#cf9f88", 0.84), tone("#dcb09a", 0.92), tone("#c4beb0"), tone("#4f8a72")
FLOOR, TILES = tone("#a99b8c"), tone("#9d5f48", 0.6)
WOODS = [tone("#6e4630"), tone("#47695c"), tone("#5b2f26"), tone("#7a5638"), tone("#4a3a30")]
FRAMES = [tone("#6b4a38"), tone("#cfd3d2"), tone("#7a3a30"), tone("#4f7f78")]
SPRING, STOREY, TOP = 1.62, 3.55, 5.95  # impost of the arches, floor above, foot of the parapet
replaces = N.marked(KEY)


def _yards() -> list[np.ndarray]:
    """The square, the temple, and the walkways under the houses of both rows."""
    street = _axes(LocalFrame(*POSITION), Mesh())
    plain = H.Placed(street, 0, 0, 0, 180.0)
    return [_ring(plain, *SQUARE), _ring(_temple_axes(street, 0.0), *TEMPLE_YARD), _ring(plain, -0.5, 130.5, -5.0, 1.8), _ring(plain, 14.0, 127.5, 7.0, 14.0)]


def amend(features: list[dict]) -> None:
    N.mark(features, KEY, TEMPLE, SPOTS)
    N.paved(features, KEY, N.find(features, TEMPLE), (101.13, -10.39), _yards)
    for f in features:
        if f["kind"] == "highway" and f["tags"].get("name") == NAME:
            f["tags"]["surface"] = "sett"


def _axes(frame, mesh: Mesh) -> H.Placed:
    """x along the street to the east, y to the north, from the west end of the southern row."""
    return H.Placed(mesh, *frame.to_local(*START), 0.0, HEADING - 180.0)


# --- one house ------------------------------------------------------------------------------------------------------

def _arch(w: float) -> Polygon:
    clear = w - 0.95
    rise = min(clear / 2, 1.72)
    return H.arch(w / 2, -0.9, clear, 0.9 + SPRING + rise, rise, 14)


def _finial(m: H.Placed, x: float, z: float, kind: int) -> None:
    profile = [[(0.17, 0), (0.17, 0.08), (0.06, 0.12), (0.18, 0.24), (0.16, 0.38), (0.03, 0.48)], [(0.2, 0), (0.12, 0.10), (0.05, 0.3), (0.09, 0.38), (0.02, 0.6)]][kind % 2]
    m.lathe((x, 0.18, z), profile, "stone", STUCCO, segments=7, solid=False)


def _relief(m: H.Placed, x: float, z: float, w: float, h: float, y: float, seed: int) -> None:
    """A field of stucco with a frame and something carved in it."""
    H.blocks(m, [(x - w / 2, x + w / 2, y - 0.05, y + 0.02, z, z + h)], "stone", STUCCO, solid=False)
    H.panel(m, H.opening(x, z + 0.06, w - 0.12, h - 0.12), y - 0.055, "stone", tuple(0.72 * c for c in STUCCO), solid=False)
    rng = np.random.default_rng(seed + 9)
    for k in np.linspace(-0.34, 0.34, max(2, round(w / 0.32))):
        N.ball(m, (x + k * w, y - 0.05, z + h * (0.5 + 0.12 * rng.uniform(-1, 1))), (w * 0.10, 0.05, h * rng.uniform(0.18, 0.32)), "stone", STUCCO, segments=6, solid=False)


def _name(m: H.Placed, words: str, x: float, z: float, w: float, h: float, y: float) -> None:
    H.blocks(m, [(x - w / 2, x + w / 2, y - 0.07, y + 0.02, z, z + h)], "stone", STUCCO, solid=False)
    H.panel(m, H.opening(x, z + 0.06, w - 0.12, h - 0.12), y - 0.075, "stone", tuple(0.85 * c for c in STUCCO), solid=False)
    size = min(h * 0.72, (w - 0.2) / len(words))
    for i, letter in enumerate(words):
        H.sign(m, letter, x + (i - (len(words) - 1) / 2) * (w - 0.15) / len(words), y - 0.08, z + (h - size) / 2 + 0.03, size, tone("#2c2925"), depth=0.012)


def _parapet(m: H.Placed, w: float, style: int, words: str, seed: int) -> None:
    """Green vases, brick with openings, a crest of stucco, a round gable, or plain fields."""
    z, a, b = TOP, 0.28, w - 0.28
    rail = lambda low, high, out, colour=BRICK: H.blocks(m, [(a, b, 0.05 - out, 0.31 + out, low, high)], "brick" if colour is BRICK else "stone", colour, bottom=True)
    if style == 0:
        rail(z, z + 0.12, 0.03)
        for x in np.linspace(a + 0.12, b - 0.12, round((b - a) / 0.24)):
            m.lathe((x, 0.18, z + 0.12), [(0.04, 0), (0.085, 0.14), (0.03, 0.3), (0.06, 0.42)], "plaster", GREEN, segments=6, solid=False)
        rail(z + 0.54, z + 0.68, 0.05, STUCCO)
        return
    if style == 1:
        wall = box(a, z, b, z + 0.62)
        middle = H.opening(w / 2, z + 0.12, w * 0.3, 0.36)
        gaps = [H.disc(x + (row % 2) * 0.12, z + 0.17 + row * 0.15, 0.062, 6) for row in range(3) for x in np.arange(a + 0.18, b - 0.24, 0.24) if abs(x + 0.06 - w / 2) > w * 0.17]
        H.panel(m, wall.difference(unary_union(gaps)), 0.08, "brick", BRICK, depth=0.2, back=True, solid=False)
        H.block(m, a, b, 0.12, 0.24, z, z + 0.1, "brick", BRICK)
        H.panel(m, middle, 0.05, "stone", STUCCO, depth=0.03, solid=False)
        rail(z + 0.62, z + 0.72, 0.05)
        return
    H.block(m, a, b, 0.06, 0.30, z, z + 0.62, "brick", BRICK)
    for s in (-1, 1):
        _relief(m, w / 2 + s * w * 0.31, z + 0.08, w * 0.24, 0.46, 0.06, seed + s)
    _name(m, words, w / 2, z + 0.05, w * 0.34, 0.52, 0.06) if words else _relief(m, w / 2, z + 0.06, w * 0.34, 0.5, 0.06, seed)
    rail(z + 0.62, z + 0.72, 0.05, STUCCO)
    if style == 2:
        crest = Polygon([(w / 2 - w * 0.24, z + 0.72), (w / 2 + w * 0.24, z + 0.72), (w / 2 + w * 0.17, z + 0.98), (w / 2 + 0.10, z + 1.5), (w / 2 - 0.10, z + 1.5), (w / 2 - w * 0.17, z + 0.98)])
        H.panel(m, crest, 0.10, "stone", STUCCO, depth=0.16, back=True, solid=False)
        for x, h, r in ((0, 0.25, 0.2), (-0.32, 0.12, 0.14), (0.32, 0.12, 0.14), (0, 0.62, 0.10)):
            N.ball(m, (w / 2 + x, 0.09, z + 0.72 + h), (r, 0.07, r), "stone", tuple(0.8 * c for c in STUCCO), segments=8, solid=False)
        for s in (-1, 1):  # small beasts beside the crest
            N.ball(m, (w / 2 + s * w * 0.32, 0.18, z + 0.95), (0.2, 0.11, 0.15), "stone", STUCCO, segments=8, solid=False)
            N.ball(m, (w / 2 + s * w * 0.27, 0.18, z + 1.14), (0.10, 0.09, 0.11), "stone", STUCCO, segments=6, solid=False)
    elif style == 3:
        gable = H.arch(w / 2, z + 0.72, w * 0.36, 0.72, 0.6, 12)
        H.panel(m, gable, 0.08, "stone", STUCCO, depth=0.2, back=True, solid=False)
        H.panel(m, gable.buffer(-0.12), 0.07, "stone", tuple(0.7 * c for c in STUCCO), solid=False)
        N.ball(m, (w / 2, 0.06, z + 1.02), (0.1, 0.06, 0.1), "stone", STUCCO, segments=8, solid=False)
        _finial(m, w / 2, z + 1.4, seed)


def _front(m: H.Placed, w: float, seed: int, words: str, style: int) -> None:
    """The brick front: one arch, a band of stucco, three windows, a parapet."""
    middle = w / 2
    hole = _arch(w)
    windows = [H.arch(middle + s * w * 0.295, 4.36, w * (0.24 if s == 0 else 0.155), 1.28, 0.13, 4) for s in (-1, 0, 1)]
    H.panel(m, box(0, -0.9, w, TOP).difference(unary_union([hole, *windows])), 0.0, "brick", BRICK, depth=0.42, back=True)
    ring = H.arch(middle, SPRING - 0.3, w - 0.95 + 0.56, 0.3 + min((w - 0.95) / 2, 1.72) + 0.28, min((w - 0.95) / 2, 1.72) + 0.28 - 0.001, 14)
    H.panel(m, ring.difference(hole).intersection(box(0, SPRING, w, STOREY)), -0.035, "brick", PALER, depth=0.035, solid=False)
    crown = SPRING + min((w - 0.95) / 2, 1.72)
    H.blocks(m, [(middle - 0.10, middle + 0.10, -0.09, 0.05, crown - 0.02, crown + 0.36)], "stone", STUCCO, solid=False)
    frame = FRAMES[seed % len(FRAMES)]
    for window in windows:
        a, _, b, d = window.bounds
        H.glazing(m, window, 0.2, (2, 3), frame, H.PANE, 0.055, "wood")
        H.panel(m, H.arch((a + b) / 2, d - 0.25, b - a + 0.3, 0.42, 0.24, 6).difference(window).difference(box(a, 0, b, d - 0.1)), -0.03, "brick", PALER, depth=0.03, solid=False)
    H.moulding(m, 0, w, [(STOREY, STOREY + 0.1, 0.07), (4.27, 4.36, 0.09), (TOP - 0.16, TOP - 0.08, 0.06), (TOP - 0.08, TOP, 0.12)], "brick", BRICK, ends=False)
    if seed % 3 == 1:  # one long carved band
        _relief(m, middle, STOREY + 0.14, w * 0.78, 0.5, 0.0, seed)
    else:
        for s in (-1, 1):
            _relief(m, middle + s * w * 0.30, STOREY + 0.14, w * 0.2, 0.5, 0.0, seed + s)
        if words and style < 2:
            _name(m, words, middle, STOREY + 0.11, w * 0.33, 0.58, 0.0)
        else:
            _relief(m, middle, STOREY + 0.14, w * 0.33, 0.5, 0.0, seed + 5)
    _parapet(m, w, style, words, seed)


def _arcade(m: H.Placed, w: float, seed: int) -> None:
    """Walkway behind the arch: tiled floor, ceiling of boards on logs, doors of the shop."""
    H.block(m, 0, w, -0.25, 4.1, -1.0, 0.0, "stone", FLOOR)
    H.block(m, 0, w, 0.42, 4.0, STOREY - 0.05, STOREY, "wood", tone("#6b3f28"), bottom=True)
    for y in (0.95, 1.7, 2.45, 3.2):
        N.tube(m, [(0.0, y, STOREY - 0.15), (w, y, STOREY - 0.15)], 0.1, "wood", tone("#6a5a4c"), 6, solid=False)
    wood = WOODS[seed % len(WOODS)]
    door = H.opening(w / 2, 0.0, w - 0.9, 2.65)
    H.panel(m, box(0, 0, w, STOREY).difference(door), 3.9, "brick", BRICK, depth=0.25)
    if seed % 5 == 4:  # a roller shutter
        H.panel(m, door, 4.05, "painted_metal", tone("#7f8786"))
        H.blocks(m, [(w / 2 - (w - 0.9) / 2, w / 2 + (w - 0.9) / 2, 4.02, 4.05, z, z + 0.03) for z in np.arange(0.15, 2.6, 0.17)], "painted_metal", tone("#6a7271"), solid=False)
        return
    leaves = max(4, 2 * round((w - 0.9) / 1.5))
    step = (w - 0.9) / leaves
    for i in range(leaves):
        x = 0.45 + step * (i + 0.5)
        H.panel(m, H.opening(x, 0.0, step - 0.03, 0.95), 4.0, "wood", wood)
        H.glazing(m, H.opening(x, 0.95, step - 0.03, 1.7), 4.0, (2, 4), wood, (0.035, 0.034, 0.03), 0.07, "wood")


def _between(m: H.Placed, x: float) -> None:
    """The wall between two arcades, pierced by an arch for people who walk along under the houses, and the pier before it."""
    hole = H.arch(2.1, -0.9, 2.5, 0.9 + 1.55 + 1.2, 1.2, 10)
    at = m.side(x - 0.16, 4.0, 90.0)
    H.panel(at, box(0.0, -0.9, 3.8, STOREY).difference(hole), 0.0, "brick", BRICK, depth=0.32, back=True)
    H.blocks(m, [(x - 0.29, x + 0.29, -0.12, 0.42, -0.9, TOP + 0.72)], "brick", BRICK)
    H.blocks(m, [(x - 0.5, x + 0.5, -0.2, 0.46, SPRING - 0.18, SPRING - 0.05), (x - 0.46, x + 0.46, -0.16, 0.46, SPRING - 0.05, SPRING + 0.02), (x - 0.36, x + 0.36, -0.18, 0.40, TOP + 0.72, TOP + 0.84), (x - 0.36, x + 0.36, -0.18, 0.30, TOP - 0.1, TOP)], "stone", STUCCO, bottom=True)


def _body(m: H.Placed, w: float, depth: float, tall: float, seed: int) -> None:
    """What stands behind the front: a house under tiles, a yard, a lower house; or a new block of concrete."""
    if tall:
        skin = [tone("#a8a49a"), tone("#b9a595"), tone("#8f9894")][seed % 3]
        N.volume(m, box(0.0, 5.2, w, depth * 0.62), 0.0, 0.0, tall, "facade" if seed % 2 else "office", skin, rim=0.7)
        H.block(m, 0, w, 0.42, 5.2, TOP - 0.2, TOP, "concrete", H.CONCRETE)
        H.blocks(m, [(0, 0.24, 3.9, 5.2, 0, TOP - 0.2), (w - 0.24, w, 3.9, 5.2, 0, TOP - 0.2)], "brick", BRICK)
        m.lathe((w * 0.5, depth * 0.4, tall), [(0.9, 0), (0.9, 1.9), (0.3, 2.1)], "painted_metal", tone("#c4c8c8"), segments=12)
    else:
        H.blocks(m, [(0, 0.24, 3.9, 11.6, -0.9, 5.3), (w - 0.24, w, 3.9, 11.6, -0.9, 5.3), (0, w, 11.4, 11.6, -0.9, 5.3)], "brick", BRICK)
        m.quad((0, 4.2, 5.2), (w, 4.2, 5.2), (w, 11.5, 5.2), (0, 11.5, 5.2), "wood", N.TIMBER)
        H.plain_roof(m, 0.0, w, 0.40, 11.9, 5.4, 1.45, 0.0, colour=TILES)
    y = max(depth * 0.62 + 1.0, 14.8)
    H.block(m, 0.0, w, y, depth, -0.9, 2.9, "brick", BRICK)
    H.plain_roof(m, 0.0, w, y - 0.3, depth, 3.05, 1.1, 0.0, colour=TILES)


def _row(street: H.Placed, ground, side: int, edges: list[float]) -> None:
    """All houses of one side of the street, each on the level of the ground before it."""
    x = np.asarray(edges)
    front = lambda t: float(np.interp(t, *FRONTS[side]))
    line = street.world(np.c_[x, [front(t) - side * 1.0 for t in x], 0 * x])
    level = np.polyval(np.polyfit(x, ground(line[:, 0], line[:, 1]), 3), x)
    count = len(x) - 1
    order = [1, 4, 2, 0, 1, 3, 4, 1, 2, 0, 0, 1, 4, 2, 1]
    for i in range(count):
        a, b = x[i], x[i + 1]
        near = a if side > 0 else b  # the left end, seen from the street
        at = H.Placed(street, near, front((a + b) / 2), (level[i] + level[i + 1]) / 2 + 0.14, 180.0 if side > 0 else 0.0)
        words = NAMES.get((side, edges[i]), "")
        seed = i * 7 + (3 if side > 0 else 0)
        style = {"豐瑞": 2, "興泉": 2, "吳": 3, "春源": 0, "春寅": 0, "林": 0, "羅": 1}.get(words, order[(i * 4 + side) % len(order)])
        if words and seed % 3 == 1:
            seed += 1  # a long band has no place for the name
        w = b - a
        _front(at, w, seed, words, style)
        _arcade(at, w, seed)
        _between(at, 0.0)
        _finial(at, 0.0, TOP + 0.84, seed)
        if i == (count - 1 if side > 0 else 0):  # the far end of the row
            _between(at, w)
            _finial(at, w, TOP + 0.84, seed)
        _body(at, w, DEPTH[side], TALL.get((side, edges[i]), 0.0), seed)
        if i % 9 == 2:
            H.lantern(at, w / 2 - 0.9, -0.05, SPRING + 0.85, 0.2)


# --- temple, stage, cinema ------------------------------------------------------------------------------------------

def _oven(m: H.Placed, x: float, y: float) -> None:
    """A furnace for paper money in the shape of a small tower."""
    m.lathe((x, y, -0.5), [(1.75, 0), (1.75, 0.75), (1.35, 0.8), (1.35, 3.0)], "plaster", tone("#c98d8a"), segments=6, smooth=False)
    H.panel(m, H.arch(x, 0.75, 0.9, 1.1), y - 1.24, "wood", (0.02, 0.018, 0.016), solid=False)
    N.spire(m, x, y, 2.45, 2.15, 0.75, 6, N.ORANGE, 1.1)
    m.lathe((x, y, 3.1), [(1.0, 0), (1.0, 1.0)], "plaster", tone("#a5503c"), segments=6, smooth=False)
    N.spire(m, x, y, 4.0, 1.65, 1.0, 6, N.ORANGE)
    m.lathe((x, y, 4.95), [(0.1, 0), (0.22, 0.14), (0.1, 0.3), (0.16, 0.44), (0.02, 0.8)], "plaster", H.GILT, segments=8, solid=False)
    for k in range(6):  # dragons on the corners
        a = k * np.pi / 3 + np.pi / 6
        N.tube(m, [(x + r * np.cos(a), y + r * np.sin(a), z) for r, z in ((1.1, 3.25), (1.5, 3.0), (1.9, 2.95), (2.2, 3.35), (2.05, 3.65))], 0.09, "plaster", H.RIDGE_GREEN, 5, solid=False)


def _temple(m: H.Placed) -> None:
    """Front hall with dragon columns under a stepped roof, brick rooms beside it, court with galleries, main hall."""
    wall = tone("#cf9a7c", 0.9)
    H.block(m, -9.9, 9.9, -2.4, 26.6, -1.4, 0.0, "stone", H.GRANITE)
    H.stairs(m, -7.0, 7.0, -2.4, -0.42, 0.0, "stone", H.GRANITE)
    H.hall(m, Hall(11.8, 7.0, eave=4.2, rise=2.1, porch=2.3, bays=3, back="open", carved=True, stepped=0.55, name="三元宮", lanterns=4, plinth=0.0, figures=1.4, overhang=1.0, roof=N.ORANGE, brick=wall))
    look = N.Look(wall=("brick", wall), base=("stone", N.STONE), foot=1.0, tile=N.ORANGE, ridge=(H.TILE_RED, H.RIDGE_CREAM, H.RIDGE_BLUE), crown=0.9, tail=0.8)
    long = N.Look(**{**look.__dict__, "crown": 0.35, "tail": 0.4})
    for s in (-1, 1):
        N.house(H.Placed(m, s * 7.9, 0.25, 0.0, 180.0), 4.0, 6.7, 3.6, 1.75, look, [(0.0, 1.1, 1.3, 1.3, "bars")], over=0.7)
        N.wing(m, *sorted((s * 6.5, s * 9.8)), 7.2, 15.4, -s, 3.2, 1.2, long, doors=2)
        H.corridor(m, (*sorted((s * 3.9, s * 6.5)), 7.0, 15.4), 3.2, -s)
        N.house(H.Placed(m, s * 7.9, 15.6, 0.0, 180.0), 4.0, 10.4, 3.7, 1.9, look, [(0.0, 0.0, 1.1, 2.2, "door")], over=0.6)
    H.block(m, -3.9, 3.9, 7.0, 15.4, -0.1, 0.03, "stone", tone("#a39a8a"))
    H.hall(H.Placed(m, 0.0, 15.4, 0.3, 180.0), Hall(11.8, 10.4, eave=4.6, rise=2.5, porch=2.4, bays=3, front="open", altar=True, lanterns=3, figures=0.9, plinth=0.3, roof=N.OLD_TILE, brick=wall, name="三元宮"))
    for x in (-6.7, 6.3):
        _oven(m, x, -5.4)
    H.burner(m, 0.0, -4.6, -0.42, 0.8)


def _stage(m: H.Placed) -> None:
    """The opera stage that looks at the temple across the square."""
    H.block(m, -3.8, 3.8, 0.0, 10.2, -0.8, 1.2, "stone", H.GRANITE)
    for x in (-3.4, 3.4):
        for y in (0.45, 5.0):
            H.column(m, x, y, 1.2, 3.7, 0.2, "stone", tone("#a5452f"))
    H.block(m, -3.7, 3.7, 5.2, 10.1, 1.2, 4.9, "plaster", tone("#c9b79a"))
    H.blocks(m, [(s * 2.6 - 0.5, s * 2.6 + 0.5, 5.15, 5.25, 1.2, 3.3) for s in (-1, 1)], "wood", tone("#3a2a24"), bottom=True, solid=False)
    H.painted_beam(m, -3.7, 3.7, 0.45, 4.4, 0.5)
    H.plaque(m, "三元宮戲台", 0.0, 0.3, 4.45, 2.6, 0.5, 0.36)
    H.hip_gable_roof(m, -4.6, 4.6, -0.9, 10.8, 4.95, 2.3, 2.0, N.ORANGE)
    H.stairs(m.side(3.8, 6.6, 270.0), 0.0, 1.4, 0.0, -0.1, 1.2, "stone", H.GRANITE, run=0.28)


def _cinema(m: H.Placed) -> None:
    """A low hall with a brick gable; its middle is a slab of cement with four round letters and two ticket windows."""
    half, eave, top = 5.7, 3.2, 5.3
    gable = Polygon([(-half, -0.8), (half, -0.8), (half, eave), (0, top), (-half, eave)])
    doors = [H.opening(3.3, 0.0, 1.7, 2.3), H.opening(-3.6, 0.9, 1.7, 1.2)]
    H.panel(m, gable.difference(unary_union(doors)), 0.0, "brick", tone("#c99a8a", 0.85), depth=0.25)
    H.glazing(m, doors[0], 0.12, (2, 2), GREEN, H.PANE, 0.1, "wood")
    H.glazing(m, doors[1], 0.12, (6, 1), tone("#5a4a40"), H.PANE, 0.05, "wood")
    H.blocks(m, [(s * half - (0.25 if s > 0 else 0), s * half + (0 if s > 0 else 0.25), 0.25, 27.0, -0.8, eave) for s in (-1, 1)] + [(-half, half, 26.8, 27.0, -0.8, eave)], "brick", BRICK)
    m.add(np.array([(-half - 0.3, -0.3, eave - 0.1), (0, -0.3, top + 0.02), (half + 0.3, -0.3, eave - 0.1), (-half - 0.3, 27.3, eave - 0.1), (0, 27.3, top + 0.02), (half + 0.3, 27.3, eave - 0.1)]), [[0, 1, 4], [0, 4, 3], [1, 2, 5], [1, 5, 4]], "roof_metal", tone("#7f8a88"))
    m.add(np.array([(-half - 0.3, -0.3, eave - 0.2), (0, -0.3, top - 0.08), (half + 0.3, -0.3, eave - 0.2), (-half - 0.3, 27.3, eave - 0.2), (0, 27.3, top - 0.08), (half + 0.3, 27.3, eave - 0.2)]), [[0, 4, 1], [0, 3, 4], [1, 5, 2], [1, 4, 5]], "roof_metal", tone("#7f8a88"))
    H.panel(m, Polygon([(-half, eave), (half, eave), (0, top)]), 26.95, "brick", BRICK, back=True)
    cement = tone("#a59f94")
    crosses = [unary_union([box(x - 0.17, 4.5, x + 0.17, 4.62), box(x - 0.06, 4.39, x + 0.06, 4.73)]) for x in (-0.75, -0.25, 0.25, 0.75)]
    arches = [H.arch(x, 1.05, 0.42, 0.62) for x in (-0.7, 0.7)]
    H.panel(m, box(-1.75, -0.8, 1.75, 5.05).difference(unary_union(crosses + arches)), -0.16, "concrete", cement, depth=0.16)
    H.panel(m, box(-1.0, 0.95, 1.0, 4.8), -0.02, "wood", (0.02, 0.018, 0.016), solid=False)
    H.blocks(m, [(-1.85, 1.85, -0.24, 0.1, 5.05, 5.2)] + [(x - 0.36, x + 0.36, -0.42, -0.14, 0.95, 1.05) for x in (-0.7, 0.7)], "concrete", cement, bottom=True)
    for x, letter in zip((-1.32, -0.44, 0.44, 1.32), "院戲興復"):
        H.panel(m, H.disc(x, 3.9, 0.33), -0.18, "plaster", N.WHITE, depth=0.03, solid=False)
        H.sign(m, letter, x, -0.185, 3.68, 0.46, tone("#2c2925"), depth=0.012)
    for a, b in ((-half, -1.9), (1.9, half)):  # lean-to roofs on green posts
        m.add(np.array([(a, -2.6, 2.45), (b, -2.6, 2.45), (b, 0.0, 2.95), (a, 0.0, 2.95)]), [[0, 1, 2], [0, 2, 3], [0, 2, 1], [0, 3, 2]], "roof_metal", tone("#7d8a80"))
        H.blocks(m, [(x - 0.06, x + 0.06, -2.5, -2.38, -0.6, 2.48) for x in np.linspace(a + 0.1, b - 0.1, 3)], "wood", GREEN)
    H.block(m, -half, half, -2.8, 0.0, -0.9, 0.06, "stone", tone("#a5644c"))


# --- site -----------------------------------------------------------------------------------------------------------

def _temple_axes(street: H.Placed, z: float) -> H.Placed:
    return H.Placed(street, 145.0, -16.6, z, -4.4)


def _cinema_axes(street: H.Placed, z: float) -> H.Placed:
    return H.Placed(street, -85.9, 6.6, z, 180.0)


def _under(ground, at: H.Placed, x0, x1, y0, y1) -> float:
    return N.level_of(ground, Polygon(_ring(at, x0, x1, y0, y1)))


def _ring(at: H.Placed, x0, x1, y0, y1) -> np.ndarray:
    ring = N.corners(at, x0, x1, y0, y1)
    return at.target.world(np.c_[ring, np.zeros(4)])[:, :2] if isinstance(at.target, H.Placed) else ring


def site(frame, ground, features) -> list[dict]:
    street = _axes(frame, Mesh())
    return [N.pad(ground, _ring(at, *area)) for at, area in ((_temple_axes(street, 0.0), TEMPLE_YARD), (_cinema_axes(street, 0.0), (-6.2, 6.2, -3.4, 27.6)))]


def build(frame, ground, features) -> Mesh:
    mesh = Mesh()
    street = _axes(frame, N.Fine(mesh))
    _row(street, ground, -1, SOUTH)
    _row(street, ground, 1, NORTH)
    flat = _temple_axes(street, 0.0)
    _temple(_temple_axes(street, _under(ground, flat, -10.4, 10.4, -7.8, 27.0) + 0.46))
    _stage(H.Placed(street, 146.2, 22.6, _under(ground, H.Placed(street, 146.2, 22.6, 0.0, 180.0), -3.8, 3.8, 0, 10), 180.0))
    _cinema(_cinema_axes(street, _under(ground, _cinema_axes(street, 0.0), -5.5, 5.5, -2.5, 27) + 0.1))
    square = Polygon(_ring(H.Placed(street, 0, 0, 0, 180.0), *SQUARE))
    for part in [N.streets(features, square)]:
        N.pave(mesh, ground, square.difference(part), tone("#c4b79c"))
    return mesh


def build_far(frame, ground, features) -> Mesh:
    """Two rows of brick with their roofs, and the halls of the temple as boxes."""
    mesh = Mesh()
    street = _axes(frame, mesh)
    for side, edges in ((-1, SOUTH), (1, NORTH)):
        for a, b in zip(edges, edges[1:]):
            y0, y1 = sorted((float(np.interp((a + b) / 2, *FRONTS[side])), float(np.interp((a + b) / 2, *FRONTS[side])) + side * 11.6))
            x, y, _ = street.world([((a + b) / 2, y0 if side > 0 else y1, 0)])[0]
            z = float(ground(x, y))
            H.block(street, a, b, y0, y1, z - 1.0, z + TALL.get((side, a), 6.6), "brick", BRICK)
            y0, y1 = sorted((y0 if side < 0 else y1, (y0 - 27.0 if side < 0 else y1 + 17.0)))
            H.block(street, a, b, y0, y1, z - 1.0, z + 3.6, "brick", TILES)
    flat = _temple_axes(street, 0.0)
    at = _temple_axes(street, _under(ground, flat, -10.4, 10.4, -7.8, 27.0) + 0.46)
    for y0, y1, h in ((0.0, 7.0, 3.6), (15.4, 25.8, 4.0)):
        H.block(at, -9.8, 9.8, y0, y1, -1.0, h, "brick", BRICK)
        H.plain_roof(at, -10.2, 10.2, y0 - 0.8, y1 + 0.6, h, 2.4, 0.0, colour=N.ORANGE)
    return mesh


def trees(frame, features) -> list[dict]:
    """The hedge and the old trees on the square before the temple."""
    street = _axes(frame, Mesh())
    return H.plants(street, "banyan", [(157.5, 14.0), (156.5, 3.0)], 8.0) + H.plants(street, "shrub", [(133.2, -18.0 - 3 * k) for k in range(8)], 1.2)
