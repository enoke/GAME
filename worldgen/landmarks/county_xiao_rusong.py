"""The Xiao Ru-song Art Park: five wooden dormitories of the Japanese time along a paved lane, restored round the home of the painter 蕭如松.

The outlines of the houses come from the national survey of buildings. Their names, the walls, decks and gardens
follow the plan on the board at the entrance. Heights of eaves and ridges are estimates from photos.
"""

from __future__ import annotations

from functools import lru_cache

import numpy as np
from shapely.geometry import Polygon, box
from shapely.ops import unary_union

from ..mesh import Mesh
from . import _county_south as S
from . import _hsinchu_parts as H
from ._hsinchu_parts import tone

NAME = "蕭如松藝術園區"
POSITION = (24.73963, 121.08812)
VIEW = ((24.73984, 121.08799), (24.73960, 121.08812))
SOURCES = [
    H.OSM,
    S.SURVEY,
    {"source": "蕭如松藝術園區地圖導覽（館舍名稱與配置）", "license": "facts only", "credit": "Wikimedia Commons, Category:Xiao Ru-Song Art Park", "url": "https://commons.wikimedia.org/wiki/Category:Xiao_Ru-Song_Art_Park"},
    {"source": "蕭如松藝術園區照片（比例與顏色，只供觀看）", "license": "facts only", "credit": "Wikimedia Commons、Brian", "url": "https://commons.wikimedia.org/wiki/Category:Xiao_Ru-Song_Art_Park"},
]
GATE = (24.739831, 121.088036)  # the lane begins here; everything is measured from it, y along the lane
FACING = 325.0
LANE = (2.9, 7.4, -4.0, 49.0)
# name: x0, x1, y0, y1 of the walls, from the survey
HOUSES = {"松香廬": (-9.6, 0.1, 9.2, 23.4), "松和廬": (-9.5, 2.0, 28.4, 46.9), "松言堂": (11.2, 23.5, 10.2, 19.9), "故松居": (8.3, 21.5, 27.7, 34.9), "松畫廬": (8.2, 20.9, 41.3, 48.5)}
BOARDS, DARK_BOARDS, FRAME = tone("#54402f"), tone("#3f322a"), tone("#33261f")
TILES, EDGE = tone("#5a5a59"), tone("#3b2d25")
PAPER, CYAN = tone("#dfe3e0"), tone("#3fae9c", 0.8)
OLD_BRICK = tone("#b27a63")
claim = H.Claim()


def _origin(frame) -> H.Plot:
    x, y = frame.to_local(*GATE)
    return H.Plot(float(x), float(y), FACING, 1.0, 1.0)


def _shape(m, x0: float, x1: float, y0: float, y1: float) -> Polygon:
    return Polygon(m.world([(x0, y0, 0), (x1, y0, 0), (x1, y1, 0), (x0, y1, 0)])[:, :2])


def site(frame, ground, features) -> list[dict]:
    m = _origin(frame).placed(Mesh(), 0.0)
    claim.set(*(_shape(m, a - 0.3, b + 0.3, c - 0.3, d + 0.3) for a, b, c, d in HOUSES.values()), _shape(m, -9.8, 0.3, 8.0, 24.3))
    return [H.level(ground, np.array(_shape(m, a - 0.8, b + 0.8, c - 0.8, d + 0.8).exterior.coords)[:-1], 3.0) for a, b, c, d in HOUSES.values()]


def replaces(feature: dict) -> bool:
    return claim.holds(feature)


def _side(m, turn: float, x: float, y: float, w: float, eave: float, windows, colour, base) -> None:
    """One wall of boards with sliding windows: white paper and bright green cloth behind brown bars."""
    at = m.side(x, y, turn)
    holes = [H.opening(a, z, b, h) for a, z, b, h in windows]
    S.timber_wall(at, -w / 2, w / 2, 0.0, eave, holes, colour, base=None, frame=FRAME, bars=(4, 3))
    H.block(at, -w / 2 - 0.04, w / 2 + 0.04, -0.06, 0.3, -1.4, 0.0, *base)
    for i, (a, z, b, h) in enumerate(windows):
        if z > 0.3:
            H.block(at, a - b / 2 - 0.1, a + b / 2 + 0.1, -0.12, 0.0, z - 0.1, z, "wood", FRAME, bottom=True, solid=False)
            for k in range(4):
                p = a - b / 2 + k * b / 4
                H.panel(at, box(p, z, p + b / 4, z + h * (1.0 if (i + k) % 2 else 0.62)), 0.095, "plaster", CYAN if (i + k) % 2 else PAPER, solid=False)


def _pent(m, x0: float, x1: float, y: float, z: float, out: float, rise: float) -> None:
    """A narrow tiled roof that leans on the front wall at y."""
    m.quad((x0, y - out, z), (x1, y - out, z), (x1, y, z + rise), (x0, y, z + rise), "roof_tiles", TILES, uv=[[0, 0], [x1 - x0, 0], [x1 - x0, out], [0, out]])
    m.quad((x0, y, z + rise - 0.1), (x1, y, z + rise - 0.1), (x1, y - out, z - 0.1), (x0, y - out, z - 0.1), "wood", EDGE)
    H.block(m, x0, x1, y - out - 0.03, y - out + 0.03, z - 0.13, z + 0.02, "wood", EDGE, bottom=True, solid=False)


def _house(mesh: Mesh, m, ground, name: str) -> None:
    x0, x1, y0, y1 = HOUSES[name]
    middle = m.world([((x0 + x1) / 2, (y0 + y1) / 2, 0)])[0]
    h = H.Placed(mesh, *middle[:2], float(ground(*middle[:2])) + 0.55, FACING)
    w, d = x1 - x0, y1 - y0
    a, b = w / 2, d / 2
    gabled = name in ("故松居", "松畫廬")
    eave = 3.15
    colour = DARK_BOARDS if name in ("松和廬", "松畫廬") else BOARDS
    base = ("brick", OLD_BRICK) if gabled else ("concrete", tone("#a5a29a"))
    row = lambda wide, n: [(-wide / 2 + (k + 0.5) * wide / n, 0.95, min(2.2, wide / n - 0.7), 1.45) for k in range(n)]
    lane = -1 if x0 < 0 else 1  # the side of the house that looks to the lane: right for the houses on its left
    front, back = row(w, 3), row(w, 3)
    ends = [(0.0, 0.95, 1.7, 1.3)] if gabled else row(d, max(2, round(d / 3.6)))
    if not gabled:
        ends = list(ends)
        ends[len(ends) // 2] = (ends[len(ends) // 2][0], 0.0, 1.5, 2.15)  # the entrance
    _side(h, 0.0, 0.0, -b, w, eave, front, colour, base)
    _side(h, 180.0, 0.0, b, w, eave, back, colour, base)
    _side(h, 270.0, a, 0.0, d, eave, ends, colour, base)
    _side(h, 90.0, -a, 0.0, d, eave, ends, colour, base)
    H.block(h, -a + 0.02, a - 0.02, -b + 0.02, b - 0.02, -1.4, 0.01, "wood", tone("#6b4a34"))
    if gabled:
        S.gable(h, -a, a, -b, b, eave, 1.95, TILES, ("wood", colour), 0.75, 0.55, ridge=tone("#4a4a49"), edge=EDGE)
        for s, turn in ((1, 270.0), (-1, 90.0)):  # boards and a vent in the gables, a small roof over the window
            at = h.side(s * a, 0.0, turn)
            for k, z in enumerate(np.arange(eave + 0.24, eave + 1.75, 0.24)):
                half = b * (1 - (z - eave) / 1.95) - 0.05
                H.block(at, -half, half, -0.025, 0.0, z - 0.03, z, "wood", tuple(0.75 * c for c in colour), bottom=True, solid=False)
            H.block(at, -0.35, 0.35, -0.05, 0.0, eave + 0.75, eave + 1.25, "wood", FRAME, bottom=True, solid=False)
            _pent(at, -1.35, 1.35, 0.0, 2.45, 0.75, 0.32)
            H.railing(at, [(-1.0, -0.12, 0.95), (1.0, -0.12, 0.95)], 0.5, FRAME, 0.4, 2)
        _pent(h, -a + 0.4, a - 0.2, -b, 2.45, 1.9 if name == "故松居" else 0.9, 0.55)
    else:
        H.plain_roof(h, -a - 0.75, a + 0.75, -b - 0.75, b + 0.75, eave + 0.1, 2.0, colour=TILES, edge=EDGE, soffit=("wood", tone("#5b4636")))
        ridge = max(w, d) / 2 - min(w, d) / 2
        if d > w:
            H.block(h, -0.14, 0.14, -ridge, ridge, eave + 1.95, eave + 2.28, "roof_tiles", tone("#4a4a49"))
        else:
            H.block(h, -ridge, ridge, -0.14, 0.14, eave + 1.95, eave + 2.28, "roof_tiles", tone("#4a4a49"))
        at = h.side(-lane * a if lane > 0 else a, 0.0, 90.0 if lane > 0 else 270.0)  # porch towards the lane
        p = ends[len(ends) // 2][0]
        S.gable(at, p - 1.4, p + 1.4, -1.7, 0.1, 2.5, 0.75, TILES, ("wood", colour), 0.3, 0.25, along_x=False, ridge=tone("#4a4a49"), edge=EDGE)
        H.blocks(at, [(x - 0.07, x + 0.07, -1.6, -1.46, -0.55, 2.5) for x in (p - 1.25, p + 1.25)], "wood", FRAME)
        H.stairs(at, p - 1.2, p + 1.2, -0.7, -0.55, 0.0, "stone", tone("#a9a69c"), run=0.35, rise=0.19)
        H.block(at, p - 1.2, p + 1.2, -0.7, 0.0, -1.0, 0.0, "stone", tone("#a9a69c"))
        S.letters(at, name, p, -1.74, 2.6, 0.26, PAPER, "kai")
    if name == "故松居":  # the wide deck towards the garden, under its own roof
        H.block(h, -a + 0.6, a - 0.6, -b - 2.0, -b, -0.12, -0.02, "wood", tone("#5d4838"), bottom=True)
        H.blocks(h, [(x - 0.06, x + 0.06, -b - 1.85, -b - 1.73, -0.9, 2.45) for x in np.linspace(-a + 0.7, a - 0.7, 5)], "wood", FRAME)
        H.stairs(h, -1.2, 1.2, -b - 2.0, -0.55, -0.02, "wood", tone("#5d4838"), run=0.35, rise=0.18)
        at = h.side(-a, -1.6, 90.0)
        S.letters(at, name, 0.0, -0.06, 2.95, 0.2, PAPER, "kai")


@lru_cache(1)
def _beast() -> tuple[np.ndarray, np.ndarray]:
    """The blue sculpture on the deck: a head with a long horn, a small one and pricked ears, on a heap of stones."""
    parts = [S.ellipsoid((0.0, 0.0, 0.75), (0.85, 0.55, 0.62)), S.ellipsoid((0.75, 0.0, 0.85), (0.55, 0.55, 0.60)), S.limb((-0.75, 0, 0.62), (-1.15, 0, 0.72), 0.36, 0.26),
             S.limb((-1.15, 0, 0.75), (-1.75, 0, 0.98), 0.22, 0.10), S.limb((-1.75, 0, 0.98), (-2.25, 0, 1.32), 0.10, 0.02), S.limb((-0.55, 0, 1.05), (-0.80, 0, 1.42), 0.16, 0.03),
             S.limb((0.75, -0.28, 1.25), (0.95, -0.36, 1.85), 0.20, 0.03), S.limb((0.75, 0.28, 1.25), (0.95, 0.36, 1.85), 0.20, 0.03)]

    def field(p):
        d = parts[0](p)
        for part in parts[1:]:
            d = S.blend(d, part(p), 0.14)
        return d

    return S.skin(field, (-2.4, -0.8, 0.0), (1.5, 0.8, 2.0), 0.075)


def _sculpture(m) -> None:
    v, f = _beast()
    m.add(v, f, "painted_metal", tone("#3f5163"), smooth=True)
    ball = [(0.36 * np.cos(t), 0.36 * np.sin(t)) for t in np.linspace(-np.pi / 2, np.pi / 2, 9)]
    m.lathe((-0.05, 0.0, 1.62), ball, "painted_metal", tone("#3f8f8c"), segments=16, smooth=True)
    S.rail(m, [(0.0, 0, 1.95), (-0.12, 0, 2.3), (-0.35, 0, 2.6)], 0.03, tone("#6b5a3c"))
    for k in range(7):
        a = 2 * np.pi * k / 7
        m.lathe((-0.38 + 0.13 * np.cos(a), -0.05, 2.62 + 0.13 * np.sin(a) - 0.05), [(0.0, 0.0), (0.065, 0.05), (0.0, 0.1)], "painted_metal", tone("#b98a3a"), segments=6, solid=False)
    for x in (-0.35, 0.15):
        for s in (-1, 1):
            m.lathe((x if s < 0 else x, s * 0.50, 0.93), [(0.0, 0.0), (0.08, 0.05), (0.08, 0.1), (0.0, 0.15)], "painted_metal", (0.02, 0.02, 0.025), segments=8, solid=False) if x > 0 else None
    pick = S.Pick(5)
    for k in range(16):
        a = 2 * np.pi * k / 16
        r = pick(0.12, 0.22)
        m.lathe((0.75 + 0.75 * np.cos(a), 0.55 * np.sin(a), -0.05), [(r, 0.0), (r, r * 0.6), (r * 0.6, r * 1.2), (0.0, r * 1.35)], "rock", tone("#5a6068"), segments=6)


def _wall(m, x: float, y0: float, y1: float, height: float, surface: str, colour, ground, thick: float = 0.24) -> None:
    """A garden wall along the lane that follows the ground in steps, with a coping."""
    n = max(1, round((y1 - y0) / 4))
    for a, b in zip(np.linspace(y0, y1, n + 1)[:-1], np.linspace(y0, y1, n + 1)[1:]):
        p = m.world([(x, a, 0), (x, b, 0)])
        z = np.asarray(ground(p[:, 0], p[:, 1]), float)
        H.block(m, x - thick / 2, x + thick / 2, a, b, z.min() - 0.5, z.max() + height, surface, colour)
        H.block(m, x - thick / 2 - 0.04, x + thick / 2 + 0.04, a, b, z.max() + height, z.max() + height + 0.08, "concrete", tone("#8f8b82"), bottom=True)


def _lantern(m, x: float, y: float, z: float) -> None:
    """A stone lantern of the garden."""
    grey = tone("#a5a299")
    H.blocks(m, [(x - 0.22, x + 0.22, y - 0.22, y + 0.22, z - 0.2, z + 0.12), (x - 0.13, x + 0.13, y - 0.13, y + 0.13, z + 0.12, z + 0.42), (x - 0.24, x + 0.24, y - 0.24, y + 0.24, z + 0.42, z + 0.52)], "stone", grey)
    H.blocks(m, [(x + a - 0.05, x + a + 0.05, y + b - 0.05, y + b + 0.05, z + 0.52, z + 0.78) for a in (-0.14, 0.14) for b in (-0.14, 0.14)], "stone", grey)
    m.lathe((x, y, z + 0.78), [(0.42, 0.0), (0.40, 0.06), (0.12, 0.26), (0.0, 0.34)], "stone", grey, segments=4)


def _entrance(mesh: Mesh, m, ground) -> None:
    """The tall board of dark planks with the name, a blue-grey hut behind it, a black trestle across the way."""
    at = lambda x, y, turn=0.0: H.Placed(mesh, *m.world([(x, y, 0)])[0, :2], float(ground(*m.world([(x, y, 0)])[0, :2])), FACING + turn)
    sign = at(1.75, 3.2)
    H.block(sign, -1.1, 1.1, -0.45, 0.45, -0.5, 0.28, "stone", tone("#a5a299"))
    H.block(sign, -0.92, 0.92, -0.2, 0.2, 0.28, 3.15, "wood", tone("#3a2c24"))
    H.blocks(sign, [(-0.92, 0.92, -0.22, 0.22, z - 0.012, z + 0.012) for z in np.arange(0.6, 3.1, 0.32)], "wood", tone("#1f1814"), bottom=True, solid=False)
    H.blocks(sign, [(x - 0.05, x + 0.05, -0.23, 0.23, 0.28, 3.2) for x in (-0.9, 0.9)], "wood", tone("#2b201a"))
    for turned in (sign, H.Placed(sign, 0, 0, 0, 0.0)):
        S.letters(turned, "蕭如松", 0.32, -0.24, 2.42, 0.62, tone("#e9e6dd", 0.95), "kai", vertical=True)
        S.letters(turned, "藝術園區", -0.38, -0.24, 2.18, 0.34, tone("#e9e6dd", 0.95), "kai", vertical=True)
    H.block(sign, -0.4, 0.15, -0.75, -0.45, 0.0, 0.62, "stone", tone("#b9b6ac"))
    hut = at(0.6, 6.0)
    H.block(hut, -1.0, 1.0, -0.9, 0.9, -0.4, 2.5, "wood", tone("#6f8092"))
    H.blocks(hut, [(-1.02, 1.02, -0.92, 0.92, z - 0.02, z) for z in np.arange(0.2, 2.4, 0.2)], "wood", tone("#55636f"), bottom=True, solid=False)
    H.block(hut, -1.3, 1.3, -1.2, 1.2, 2.5, 2.62, "painted_metal", tone("#7f8c98"), bottom=True)
    fence = at(7.9, 1.0)
    for z in (0.25, 0.55, 0.85, 1.1):
        H.block(fence, -1.5, 1.5, -0.04, 0.04, z - 0.05, z + 0.05, "wood", tone("#1d1a18"), bottom=True)
    H.blocks(fence, [(x - 0.05, x + 0.05, -0.3 if abs(x) > 1.3 else -0.05, 0.3 if abs(x) > 1.3 else 0.05, 0.0, 0.12 if abs(x) > 1.3 else 1.1) for x in (-1.45, -0.7, 0.0, 0.7, 1.45)] + [(x - 0.05, x + 0.05, -0.05, 0.05, 0.0, 1.15) for x in (-1.45, 1.45)], "wood", tone("#1d1a18"))
    bed = at(-0.9, 2.2)
    H.block(bed, -1.6, 1.6, -0.6, 0.6, -0.4, 0.62, "brick", OLD_BRICK)
    H.block(bed, -1.5, 1.5, -0.5, 0.5, 0.62, 1.25, "grass", tone("#5b7d3a"), solid=False)


def build(frame, ground, features) -> Mesh:
    mesh = Mesh()
    m = _origin(frame).placed(mesh, 0.0)
    for name in HOUSES:
        _house(mesh, m, ground, name)
    lane = _shape(m, *LANE)
    S.paving(mesh, ground, lane, "concrete", tone("#a9a7a0"), 0.04)
    joints = unary_union([_shape(m, LANE[0], LANE[1], y - 0.02, y + 0.02) for y in np.arange(-2, 49, 2.0)] + [_shape(m, x - 0.02, x + 0.02, *LANE[2:]) for x in (4.4, 5.9)])
    S.paving(mesh, ground, joints, "concrete", tone("#6f6d68"), 0.047, 6.0)
    walls = unary_union([_shape(m, *HOUSES[n]) for n in HOUSES])
    lawns = unary_union([_shape(m, 7.6, 24.0, 20.4, 27.4), _shape(m, 7.6, 11.0, 9.0, 20.4), _shape(m, 0.3, 2.8, 8.5, 22.0), _shape(m, -9.0, -0.5, 24.0, 28.0)]).difference(walls)
    S.paving(mesh, ground, lawns, "grass", tone("#7d9a4c"), 0.03)
    S.paving(mesh, ground, unary_union([_shape(m, 9.2 + 0.0, 10.0, y, y + 0.45) for y in np.arange(10.6, 20, 0.62)] + [_shape(m, x, x + 0.45, 14.4, 15.2) for x in np.arange(7.6, 10.9, 0.62)]), "stone", tone("#b0ada3"), 0.05)
    # Walls: brick and old concrete on the side of 松和廬, brick before 故松居 and 松畫廬
    _wall(m, 2.75, 30.5, 36.2, 1.75, "brick", tone("#a89a8c"), ground)
    _wall(m, 2.75, 38.0, 47.5, 1.75, "brick", OLD_BRICK, ground)
    _wall(m, 7.75, 25.4, 27.4, 1.6, "brick", OLD_BRICK, ground)
    _wall(m, 7.75, 35.2, 38.0, 1.8, "concrete", tone("#8f8c84"), ground)
    _wall(m, 7.75, 40.0, 41.0, 1.8, "concrete", tone("#8f8c84"), ground)
    for x, y0, y1, turn in ((2.75, 36.2, 38.0, 270.0), (7.75, 38.0, 40.0, 90.0)):  # gates with a small roof
        spot = m.world([(x, (y0 + y1) / 2, 0)])[0]
        g = H.Placed(mesh, *spot[:2], float(ground(*spot[:2])), FACING + turn)
        H.blocks(g, [(s * 0.9 - 0.08, s * 0.9 + 0.08, -0.1, 0.1, -0.4, 2.3) for s in (-1, 1)], "wood", FRAME)
        H.block(g, -0.82, 0.82, -0.03, 0.03, 0.05, 2.05, "wood", tone("#4a3a30"))
        S.gable(g, -1.25, 1.25, -0.35, 0.35, 2.3, 0.4, TILES, ("wood", FRAME), 0.3, 0.1, ridge=tone("#4a4a49"), edge=EDGE)
    deck = m.world([(0.2, 26.1, 0)])[0]
    d = H.Placed(mesh, *deck[:2], float(ground(*deck[:2])) + 0.16, FACING)
    H.block(d, -2.6, 2.4, -1.9, 1.9, -0.6, 0.0, "wood", tone("#6b5a4b"))
    H.blocks(d, [(-2.6, 2.4, y - 0.01, y + 0.01, 0.0, 0.006) for y in np.arange(-1.8, 1.9, 0.18)], "wood", tone("#3f352c"), solid=False)
    _sculpture(H.Placed(d, 0.0, 0.0, 0.0, 180.0 + 40))
    _entrance(mesh, m, ground)
    for x, y in ((8.3, 24.6), (8.6, 9.6), (1.6, 20.6)):
        p = m.world([(x, y, 0)])[0]
        _lantern(m, x, y, float(ground(*p[:2])))
    return mesh


def trees(frame, features) -> list[dict]:
    """Pines beside the decks, garden trees and hedges, as on the plan of the park."""
    m = _origin(frame).placed(Mesh(), 0.0)
    return (H.plants(m, "pine", [(9.4, 23.4), (8.8, 11.5)], 4.6) + H.plants(m, "broadleaf", [(1.6, 10.6), (1.4, 17.0), (18.0, 24.0), (-3.5, 27.0), (6.9, 48.6)], 6.0) + H.plants(m, "bamboo", [(2.0, 33.0), (2.0, 42.0)], 3.2)
            + H.plants(m, "shrub", [(1.9, y) for y in (12.5, 14.5, 19.0)] + [(x, 21.2) for x in (12.0, 14.0, 16.0)] + [(8.3, y) for y in (13.0, 18.0)], 1.0))
