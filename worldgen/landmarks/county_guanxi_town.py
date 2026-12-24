"""Three old houses in the middle of 關西: the temple 太和宮, the police station of the Japanese time, the tea factory 台灣紅茶公司."""

from __future__ import annotations

import numpy as np
from shapely.geometry import Polygon, box
from shapely.ops import unary_union

from ..geo import LocalFrame
from ..mesh import Mesh
from . import _county_north as N
from . import _hsinchu_parts as H
from ._hsinchu_parts import Hall, tone

NAME = "關西太和宮與老街"
POSITION = (24.790957, 121.177053)
REACH = 190.0
VIEW = ((24.790700, 121.176880), (24.790900, 121.177020))
SOURCES = [
    H.OSM, N.SURVEY,
    N.photos("Kuanhsi Taihe Temple", "front, roof, side houses"),
    N.photos("Old Guanxi Police Station", "front and porch"),
    {"source": "Photo 關西台灣紅茶公司.JPG (yard, stairs, gable; looked at only). 台灣紅茶公司：1937 年建廠，歷史建築，中山路 73 號", "license": "facts only", "credit": "Wikimedia Commons; 文化部國家文化資產網", "url": "https://commons.wikimedia.org/wiki/File:關西台灣紅茶公司.JPG"},
]
KEY = "county_guanxi_town"
TEMPLE = "關西太和宮"
# Middle of the front and the way it looks: temple, police station (outline of the survey), tea factory (north side, on 中山路)
POLICE, POLICE_FACING = (24.7898774, 121.1765632), 279.0
TEA, TEA_FACING = (24.791320, 121.175620), 0.0
TEMPLE_FACING = 210.0
YELLOW, RED, CREAM, SLATE, TURQUOISE = tone("#c98f42", 0.75), tone("#a8503f", 0.85), tone("#e6d7b4"), tone("#66756f", 0.62), tone("#58b5ae", 0.85)
TILE_BRICK = tone("#cf9570", 0.86)
replaces = N.marked(KEY)


def amend(features: list[dict]) -> None:
    """The temple, the police station and the factory, found from the temple: a newer police station has the same name."""
    N.mark(features, KEY, TEMPLE, [(0.0, 0.0), (-145.0, 38.0), (-158.0, 30.0), (-39.4, -117.6)])
    N.paved(features, KEY, N.find(features, TEMPLE), (0.0, 0.0), lambda: [N.corners(at, *area) for _, at, area, _ in _spots(LocalFrame(*POSITION))])


def _temple_axes(frame, mesh: Mesh, z: float = 0.0) -> H.Placed:
    base = H.Placed(Mesh(), *frame.to_local(*POSITION), 0.0, TEMPLE_FACING)
    x, y = base.world([(0.0, -13.2, 0)])[0, :2]
    return H.Placed(mesh, x, y, z, TEMPLE_FACING)


# --- 太和宮 ----------------------------------------------------------------------------------------------------------

def _temple(m: H.Placed) -> None:
    """Three doors behind columns with dragons, a roof in three parts full of figures, a red house with a balcony and a small tower at each side."""
    grey = tone("#77797a")
    H.block(m, -11.0, 11.0, -1.2, 27.6, -1.6, 0.0, "stone", H.GRANITE)
    H.stairs(m, -7.4, 7.4, -1.2, -0.62, 0.0, "stone", H.GRANITE, run=0.4)
    H.hall(m, Hall(14.0, 7.6, eave=4.9, rise=2.2, porch=2.6, bays=3, back="open", carved=True, stepped=0.5, name="太和宮", lanterns=4, plinth=0.0, figures=2.1, overhang=1.3, roof=YELLOW, brick=grey))
    N.stone_front(m, 14.0, 2.6, 4.9)
    for s in (-1, 1):
        a, b = sorted((s * 7.0, s * 11.0))
        middle = (a + b) / 2
        door = H.opening(middle, 0.0, 1.5, 2.7)
        H.panel(m, box(a, 0, b, 3.7).difference(door), 0.5, "brick", RED, depth=0.3, back=True)
        H.panel(m, box(a, 0, b, 0.8).difference(door), 0.46, "stone", H.GRANITE, depth=0.04)
        H.panel(m, door.buffer(0.16, join_style="mitre").difference(door).intersection(box(a, 0, b, 4)), 0.42, "stone", tone("#cbbf9e"), depth=0.08, solid=False)
        H.plaque(m, "風調雨順" if s > 0 else "國泰民安", middle, 0.44, 2.9, 1.7, 0.45, 0.32, ground=grey)
        for x in (a + 0.45, b - 0.45):
            H.column(m, x, 0.1, 0.0, 3.6, 0.19, "stone", tone("#cbbf9e"), base=H.GRANITE)
        H.blocks(m, [(a, a + 0.25, 0.8, 7.4, 0.0, 3.7), (b - 0.25, b, 0.8, 7.4, 0.0, 3.7), (a, b, 7.1, 7.4, 0.0, 3.7)], "brick", RED)
        H.block(m, a, b, -0.1, 7.4, 3.7, 3.95, "stone", tone("#cfc6b0"), bottom=True)
        H.gable_roof(m, a - 0.1, b + 0.1, -0.75, 0.6, 3.45, 0.35, YELLOW, crown=0.0, tail=0.05, ridge_height=0.16, gable=None, decorated=False, pitch=0.34)
        H.balustrade(m, [(a + 0.1, 0.0, 3.95), (b - 0.1, 0.0, 3.95)], 0.8, colour=tone("#cfc9b6"), post=1.3)
        N.turret(m, s * 9.3, 2.6, 3.95, [("open", 1.15, 1.5, "roof"), ("open", 0.85, 0.7, "roof")], 6, YELLOW, ("plaster", tone("#b9604a")), RED, dragons=0.8)
        # Plain brick houses on both sides of the temple
        c, d = sorted((s * 11.0, s * 15.2))
        H.block(m, c, d, 1.6, 27.4, -1.4, 3.9, "brick", RED)
        H.panel(m, H.opening((c + d) / 2, 1.0, 1.6, 1.4), 1.58, "glass", H.PANE, solid=False)
        H.blocks(m, [(c, d, 1.5, 27.5, 3.9, 4.1)], "concrete", H.CONCRETE, bottom=True)
        H.corridor(m, (*sorted((s * 4.6, s * 7.0)), 7.6, 15.6), 3.5, -s)
        H.block(m, *sorted((s * 7.0, s * 11.0)), 7.4, 27.4, 0.0, 3.8, "brick", RED)
        m.lathe((s * 6.6, -2.7, -0.62), [(0.5, 0), (0.62, 0.5), (0.72, 0.55), (0.6, 0.6)], "stone", tone("#b9b7ae"), segments=12)
        N.ball(m, (s * 6.6, -2.7, 0.45), (0.62, 0.62, 0.5), "bark", tone("#3f5a35"), segments=8, solid=False)
    H.block(m, -4.6, 4.6, 7.6, 15.6, -0.2, 0.02, "stone", tone("#a39a8a"))
    H.hall(H.Placed(m, 0.0, 15.6, 0.35, 180.0), Hall(14.0, 11.6, eave=5.2, rise=2.8, porch=2.2, bays=3, front="open", altar=True, stepped=0.4, lanterns=5, figures=1.5, plinth=0.35, roof=YELLOW, brick=RED, name="三官大帝"))
    H.burner(m, 0.0, -5.2, -0.62, 0.95, tone("#4d4c47"))


# --- 關西分駐所 -----------------------------------------------------------------------------------------------------

def _police(m: H.Placed) -> None:
    """One long low house in cream plaster, a porch with a gable in its middle, recessed bays with barred windows beside it."""
    half, deep, floor, eave = 11.85, 12.9, 0.45, 4.0
    maroon = tone("#5f2430")
    H.block(m, -half, half, 0.0, deep, -1.2, floor, "plaster", maroon)
    door = H.opening(0.0, floor, 1.9, 2.5)
    windows = [H.opening(x, floor + 0.75, 1.7, 1.9) for x in (-3.9, 3.9)]
    sides = [H.opening(x, floor + 0.75, 1.0, 2.0) for x in (-10.2, -7.6, 7.6, 10.2)]
    H.panel(m, box(-5.9, floor, 5.9, eave).difference(unary_union([door, *windows])), 1.9, "plaster", CREAM, depth=0.25)
    H.panel(m, unary_union([box(-half, floor, -5.9, eave), box(5.9, floor, half, eave)]).difference(unary_union(sides)), 0.0, "plaster", CREAM, depth=0.25)
    for hole, y in [(w, 2.05) for w in windows] + [(w, 0.14) for w in sides]:
        H.glazing(m, hole, y, (8, 2), tone("#5b5d5e"), H.PANE, 0.035)
        a, b, c, d = hole.bounds
        H.blocks(m, [(a - 0.12, c + 0.12, y - 0.22, y, b - 0.12, b), (a - 0.12, c + 0.12, y - 0.22, y, d, d + 0.12)], "plaster", CREAM, bottom=True, solid=False)
    for x in np.linspace(-0.95, 0.95, 9):  # the folding grille of the door, half open
        H.blocks(m, [(x - 0.02, x + 0.02, 2.0, 2.05, floor, floor + 2.5)] if abs(x) > 0.55 else [], "painted_metal", tone("#a9adae"), solid=False)
    H.panel(m, H.opening(0.0, floor, 1.9, 2.5), 2.14, "wood", (0.03, 0.03, 0.03), solid=False)
    H.block(m, -5.9, 5.9, 0.0, 1.9, eave - 0.75, eave, "plaster", CREAM, bottom=True)
    for x in (-5.9, 5.9):
        H.blocks(m, [(x - 0.2, x + 0.2, 0.0, 1.9, floor, eave)], "plaster", CREAM)
    H.blocks(m, [(-half, -5.9, -0.05, 0.0, floor + 0.35, floor + 0.5), (5.9, half, -0.05, 0.0, floor + 0.35, floor + 0.5), (-half - 0.1, half + 0.1, -0.12, 0.0, eave - 0.3, eave)], "plaster", CREAM, bottom=True, solid=False)
    at = H.Placed(m, 0.0, deep, 0.0, 0.0)
    H.panel(at, box(-half, floor, half, eave), 0.0, "plaster", CREAM)
    for s, turn in ((-1, 90.0), (1, 270.0)):
        H.panel(m.side(s * half, deep / 2, turn), box(-deep / 2, floor, deep / 2, eave), 0.0, "plaster", CREAM)
    H.plain_roof(m, -half - 0.6, half + 0.6, -0.6, deep + 0.6, eave, 2.1, 5.4, colour=SLATE, edge=tone("#3f4a48"))
    # Porch: two pillars with small capitals, a beam with the name, a gable with the badge
    for s in (-1, 1):
        x = s * 1.75
        H.blocks(m, [(x - 0.42, x + 0.42, -1.5, -0.7, floor, 3.6), (x - 0.36, x + 0.36, -0.2, 0.3, floor, 3.6)], "plaster", CREAM)
        H.blocks(m, [(x - 0.48, x + 0.48, -1.56, -0.64, -0.8, floor + 0.35)], "plaster", maroon)
        H.blocks(m, [(x - 0.34 + 0.17 * k, x - 0.26 + 0.17 * k, -1.54, -1.5, 2.65, 3.3) for k in range(5)] + [(x - 0.5, x + 0.5, -1.6, -0.6, 3.36, 3.6)], "plaster", CREAM, bottom=True, solid=False)
        H.blocks(m, [(x - 0.62, x + 0.62, -1.72, 0.1, 4.35, 4.62), (x - 0.5, x + 0.5, -1.6, 0.0, 4.62, 5.0)], "plaster", CREAM, bottom=True)
    H.blocks(m, [(-2.3, 2.3, -1.5, 0.2, 3.6, 4.35)], "plaster", CREAM, bottom=True)
    gable = Polygon([(-1.7, 4.35), (1.7, 4.35), (1.7, 4.95), (0, 5.85), (-1.7, 4.95)])
    H.panel(m, gable, -1.4, "plaster", CREAM, depth=1.6, back=True)
    for s in (-1, 1):
        m.beam((s * 2.0, -1.4, 4.95), (0, -1.4, 5.98), 0.34, 0.2, "plaster", CREAM)
    H.block(m, -1.75, 1.75, -1.5, 1.95, -0.8, floor, "stone", tone("#8b8784"))
    H.stairs(m, -1.25, 1.25, -1.5, 0.0, floor, "stone", tone("#8b8784"))
    for size, z, words in ((0.17, 4.08, "新竹縣警察局新埔分局"), (0.3, 3.68, "關西分駐所")):
        H.sign(m, words[::-1], 0.0, -1.53, z, size, tone("#26231f"), depth=0.012)
    N.ball(m, (0.0, -1.62, 5.4), (0.13, 0.13, 0.13), "lamp", tone("#e0301f", 0.9), segments=10, solid=False)
    H.panel(m, H.disc(0.0, 5.08, 0.14, 16), -1.45, "painted_metal", tone("#22407c"), depth=0.05, solid=False)
    for s in (-1, 1):  # wings of the eagle
        N.tube(m, [(s * 0.05, -1.47, 4.72), (s * 0.26, -1.47, 4.82), (s * 0.38, -1.47, 5.05)], 0.055, "gold", tone("#d9a92c", 0.9), 6, solid=False)


# --- 台灣紅茶公司 ----------------------------------------------------------------------------------------------------

def _shed(m: H.Placed, x0: float, x1: float, y0: float, y1: float, eave: float, apex: float) -> None:
    """A long hall whose gable of white boards looks at the street, brick with pilasters below."""
    middle, half = (x0 + x1) / 2, (x1 - x0) / 2
    H.block(m, x0, x1, y0, y1, -1.0, eave, "brick", TILE_BRICK)
    H.panel(m, Polygon([(x0, eave), (x1, eave), (middle, apex)]), y0, "plaster", N.WHITE)
    H.panel(H.Placed(m, 0.0, y1, 0.0, 0.0), Polygon([(-x1, eave), (-x0, eave), (-middle, apex)]), 0.0, "plaster", N.WHITE)
    for z in np.arange(eave + 0.3, apex - 0.3, 0.3):  # joints of the boards
        w = half * (apex - z) / (apex - eave)
        H.blocks(m, [(middle - w, middle + w, y0 - 0.02, y0, z, z + 0.025)], "wood", tone("#b9b9b4"), solid=False)
    H.glazing(m, H.opening(middle, eave + 0.7, 1.0, 1.5), y0 - 0.05, (4, 2), tone("#8b8f90"), H.PANE, 0.04)
    bays = np.linspace(x0, x1, 7)
    H.blocks(m, [(k - 0.22, k + 0.22, y0 - 0.14, y0, -0.8, eave) for k in bays[1:-1]] + [(x0 - 0.14, x0 + 0.4, y0 - 0.14, y0 + 0.4, -0.8, eave), (x1 - 0.4, x1 + 0.14, y0 - 0.14, y0 + 0.4, -0.8, eave)] + [(x0, x1, y0 - 0.12, y0, z, z + 0.42) for z in (3.35, eave - 0.45)], "brick", TILE_BRICK, bottom=True)
    for a, b in zip(bays, bays[1:]):
        H.glazing(m, H.opening((a + b) / 2, 4.4, (b - a) * 0.6, 1.4), y0 - 0.04, (2, 1), tone("#c9ccca"), H.PANE, 0.07)
    H.plain_roof(m, x0 - 0.35, x1 + 0.35, y0 - 0.45, y1 + 0.3, eave - 0.15, apex - eave + 0.25, 0.0, colour=tone("#b9583f", 0.72), edge=tone("#cfd2d0"))


def _tea(m: H.Placed) -> None:
    """Two wings around a narrow yard that opens to the street: outside stairs and rails in turquoise under a roof of corrugated sheet."""
    eave, apex = 6.6, 9.5
    _shed(m, 2.9, 19.0, 1.2, 27.6, eave, apex)
    door = H.opening(6.0, 0.0, 3.4, 2.9)
    H.panel(m, door, 1.0, "painted_metal", tone("#83898b"), depth=0.1, solid=False)
    H.blocks(m, [(4.3, 7.7, 0.97, 1.0, z, z + 0.03) for z in np.arange(0.15, 2.8, 0.18)], "painted_metal", tone("#6d7375"), solid=False)
    H.blocks(m, [(4.2, 7.8, 0.9, 1.2, 2.9, 3.2)], "concrete", H.CONCRETE, bottom=True)
    # Lower house to the west, and the other wing
    H.block(m, 19.0, 28.6, 1.0, 12.0, -1.0, 3.8, "brick", TILE_BRICK)
    H.plain_roof(m, 18.7, 28.9, 0.5, 12.3, 3.8, 1.5, 0.0, colour=tone("#8a5a48", 0.7))
    H.block(m, -20.6, -3.6, 1.2, 28.0, -1.0, 6.2, "brick", TILE_BRICK)
    H.blocks(m, [(-21.2, -3.0, 0.4, 28.6, 6.2, 6.5)], "concrete", H.CONCRETE, bottom=True)
    H.plain_roof(m, -21.0, -3.2, 0.6, 28.4, 6.5, 2.2, 0.0, colour=tone("#b9583f", 0.72))
    H.block(m, -20.6, 19.0, 28.0, 32.4, -1.0, 4.4, "brick", TILE_BRICK)
    H.plain_roof(m, -20.9, 19.3, 27.7, 32.7, 4.4, 1.2, 0.0, colour=tone("#8a5a48", 0.7))
    for x in (-17.5, -12.2, -6.9):
        H.glazing(m, H.opening(x, 4.0, 2.6, 1.5), 1.16, (4, 1), tone("#c9ccca"), H.PANE, 0.06)
        H.panel(m, H.opening(x, 0.0, 3.6, 2.8), 1.14, "painted_metal", tone("#83898b"), solid=False)
    # Yard: back wall with a shutter and the sign of the museum
    H.block(m, -3.6, 2.9, 13.2, 28.0, -1.0, 5.2, "brick", TILE_BRICK)
    H.plain_roof(m, -3.8, 3.1, 12.9, 28.0, 5.2, 0.7, 0.0, colour=tone("#b9583f", 0.72))
    H.panel(m, H.opening(-1.9, 0.0, 2.4, 2.7), 13.16, "painted_metal", tone("#83898b"), solid=False)
    H.sign(m, "台紅茶業文化館", 1.7, 13.17, 0.7, 0.33, tone("#2c2925"), vertical=True, depth=0.015)
    # Wall of the west wing towards the yard, seen from the left: x runs from the back to the street
    wall = m.side(2.9, 13.2, 90.0)
    for k, x in enumerate(np.linspace(1.0, 11.0, 7)):
        for z, h in ((0.75, 1.5), (4.0, 1.7)):
            hole = H.opening(x, z, 1.0, h)
            H.glazing(wall, hole, -0.05, (5, 4) if z < 2 else (2, 4), TURQUOISE, H.PANE, 0.05, "wood")
            H.panel(wall, hole.buffer(0.1, join_style="mitre").difference(hole), -0.07, "wood", TURQUOISE, depth=0.07, solid=False)
    H.panel(wall, H.opening(10.4, 3.5, 1.0, 2.4), -0.08, "wood", TURQUOISE, solid=False)
    H.blocks(wall, [(0.0, 12.0, -0.06, 0.0, 3.1, 3.35), (0.0, 12.0, -0.10, 0.0, 0.0, 0.55)], "concrete", H.CONCRETE, bottom=True)
    H.block(wall, 8.0, 12.0, -1.9, 0.0, 3.3, 3.48, "concrete", H.CONCRETE, bottom=True)
    # The stairs rise along the wall towards the street, with a landing at half height
    grey = H.CONCRETE
    H.stairs(H.Placed(wall, 0.0, 0.0, 0.0, 180.0).side(8.0, -0.1, 90.0), 0.1, 1.5, 0.0, 1.75, 3.48, "concrete", grey, run=0.27, foot=0.35)
    H.block(wall, 3.6, 5.1, -1.6, -0.1, 1.58, 1.75, "concrete", grey, bottom=True)
    H.stairs(H.Placed(wall, 0.0, 0.0, 0.0, 180.0).side(3.6, -0.1, 90.0), 0.1, 1.5, 0.0, 0.0, 1.75, "concrete", grey, run=0.27, foot=0.35)
    for path in ([(8.0, -1.85, 3.48), (11.95, -1.85, 3.48), (11.95, -0.05, 3.48)], [(5.1, -1.6, 1.75), (8.0, -1.6, 3.48)], [(3.6, -1.6, 1.75), (5.1, -1.6, 1.75)], [(0.7, -1.6, 0.0), (3.6, -1.6, 1.75)]):
        H.railing(wall, path, 0.95, TURQUOISE, 1.1, 3)
    H.blocks(wall, [(x - 0.05, x + 0.05, -2.95, -2.85, 0.0, 6.2) for x in (0.4, 6.2, 11.9)], "painted_metal", TURQUOISE)
    N.sheet(wall, np.array([[(x, y, z) for x in (0.0, 12.1)] for y, z in ((-3.1, 6.15), (0.0, 6.75))]), "roof_metal", tone("#6f7473"), 0.05, smooth=False)
    # The upright sign on the corner, and the hedge on a low wall
    board = m.side(2.3, 1.2, 0.0)
    H.blocks(board, [(-0.1, 0.0, -1.0, -0.1, 2.8, 6.0)], "painted_metal", N.WHITE)
    for turn, x in ((90.0, -0.11), (270.0, 0.01)):
        face = board.side(x, -0.55, turn)
        H.sign(face, "台灣紅茶股份有限公司", 0.0, 0.0, 2.95, 0.28, tone("#c0282a"), vertical=True, depth=0.012)
    H.blocks(m, [(0.9, 2.7, -0.4, 0.2, -0.6, 0.65)], "brick", TILE_BRICK)
    H.block(m, 0.85, 2.75, -0.45, 0.25, 0.65, 1.3, "bark", tone("#4d6b3a"))


# --- site ------------------------------------------------------------------------------------------------------------

def _spots(frame) -> list:
    """(function, axes on the map, pad, floor above the pad) of the three houses."""
    police, tea = frame.to_local(*POLICE), frame.to_local(*TEA)
    return [(_temple, _temple_axes(frame, Mesh()), (-11.6, 11.6, -3.4, 27.8), 0.62), (_police, H.Placed(Mesh(), *police, 0.0, POLICE_FACING), (-12.4, 12.4, -3.2, 13.6), 0.03), (_tea, H.Placed(Mesh(), *tea, 0.0, TEA_FACING), (-21.0, 29.0, 0.4, 33.0), 0.03)]


def site(frame, ground, features) -> list[dict]:
    return [N.pad(ground, N.corners(at, *area), fade=3.0) for _, at, area, _ in _spots(frame)]


def build(frame, ground, features) -> Mesh:
    mesh = Mesh()
    fine = N.Fine(mesh)
    for draw, at, pad, up in _spots(frame):
        z = N.level_of(ground, Polygon(N.corners(at, *pad)))
        draw(H.Placed(fine, *at.origin[:2], z + up, at.heading))
        if draw is _temple:
            yard = Polygon(N.corners(at, -10.5, 10.0, -14.0, -3.0))
            N.pave(mesh, ground, yard.difference(N.streets(features, yard)), tone("#77756f"), "asphalt")
        elif draw is _tea:
            N.pave(mesh, ground, Polygon(N.corners(at, -3.5, 2.8, -0.2, 13.1)), tone("#77756f"), "asphalt")
    return mesh


def trees(frame, features) -> list[dict]:
    """Two palms and two pines stand close before the police station."""
    _, police, tea = _spots(frame)
    return H.plants(police[1], "royal_palm", [(-3.2, -3.0), (3.2, -3.0)], 9.0) + H.plants(police[1], "pine", [(-6.4, -3.2), (6.6, -3.2)], 9.0)
