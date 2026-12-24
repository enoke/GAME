"""Smangus, the village at the end of the road: its white church, the roofed gate and the timber houses on the slope.

Places and roofs come from the national aerial picture and the 3D buildings of the land survey. The church is
the one of 1997 to 2026, which nearly every photo shows; it was taken down in January 2026 for a new one.
The walls of the houses are typical for the village and were not checked one by one.
"""

from __future__ import annotations

import numpy as np
from shapely.geometry import Point, Polygon
from shapely.ops import unary_union

from ..mesh import Mesh
from . import _county_mountains as M
from . import _hsinchu_parts as H

NAME = "司馬庫斯部落"
POSITION = (24.578500, 121.335500)
VIEW = ((24.579420, 121.333720), (24.579280, 121.333330))
REACH = 330.0
FLOODLIGHT = 0.15
SOURCES = [
    M.MAP, M.DTM, M.ORTHO,
    {"source": "司馬庫斯教會：1997 年建，2026 年 1 月拆除重建（含外觀照片）", "license": "facts only", "credit": "聯合新聞網", "url": "https://udn.com/news/story/7324/9241107"},
    {"source": "部落入口與木屋的照片（只用於比對）", "license": "facts only", "credit": "Missing Piece（Mavis & Mercy）", "url": "https://medium.com/missing-piece/unlocked-taiwan-trip-to-qalang-smangus-ii-chinsbu-34ef311a5709"},
]
DARK_WOOD, SHINGLE, GREY_GREEN, ORANGE_RED = H.tone("#513629"), ("cobble", H.tone("#77797a", 0.42)), H.tone("#68766f"), H.tone("#b5452f", 0.45)
CHURCH, GATE = (-212.4, 85.3, 107.0), (-179.0, 14.5)
RED, SLATE, BROWN, PALE = (("roof_metal", c) for c in (M.RED, M.SLATE, M.BROWN_ROOF, M.PALE_ROOF))
LOG, TAN, DARK = (("wood", c) for c in (M.LOG, M.OCHRE_PLANK, DARK_WOOD))
# Middle of the house in metres east and north of POSITION, direction of the front, width, depth, eaves, roof, tiles, walls
HOUSES = [
    (-229.4, 76.3, 17, 17.5, 10.5, 5.2, "gable", RED, DARK), (-239.0, 83.0, 17, 8.5, 7.0, 3.0, "gable", RED, DARK),
    (-237.2, 51.8, 195, 36.3, 20.0, 5.5, "gable", RED, LOG), (-209.6, 47.7, 105, 17.4, 13.7, 4.4, "gable", SHINGLE, LOG), (-185.3, 40.7, 12, 22.0, 14.3, 3.0, "gable", SHINGLE, LOG),
    (-159.3, 102.0, 207, 20.5, 12.6, 6.0, "hip", ("roof_metal", M.BRIGHT_RED), TAN), (-173.6, 108.6, 200, 7.5, 13.0, 3.6, "gable", RED, LOG), (-139.4, 95.5, 212, 15.0, 12.0, 5.0, "gable", SLATE, DARK),
    (-158.0, 30.0, 43, 13.0, 10.3, 5.2, "gable", ("roof_metal", M.BRIGHT_RED), TAN), (-137.6, 19.9, 336, 26.0, 13.2, 7.4, "hip", RED, LOG),
    (-102.0, 79.0, 200, 17.6, 7.5, 5.7, "gable", PALE, TAN), (-86.5, 76.5, 200, 12.0, 9.0, 5.7, "gable", BROWN, DARK), (-109.0, 60.0, 214, 13.0, 6.8, 2.8, "gable", RED, LOG),
    (-72.0, 51.5, 212, 21.0, 11.5, 4.4, "gable", ("roof_metal", ORANGE_RED), LOG), (-81.0, 40.0, 212, 12.7, 13.0, 5.4, "gable", ("roof_metal", ORANGE_RED), LOG), (-54.0, 41.5, 213, 17.0, 8.0, 2.7, "gable", RED, LOG),
    (-68.0, 20.0, 24, 13.0, 6.0, 2.7, "gable", PALE, DARK), (-114.7, 11.5, 290, 15.2, 8.0, 3.2, "gable", RED, TAN), (-101.0, 3.0, 107, 11.8, 11.3, 3.2, "gable", RED, LOG),
    (5.3, 20.0, 230, 26.0, 12.8, 5.3, "hip", PALE, TAN), (18.8, 1.5, 242, 11.0, 10.8, 5.4, "gable", SLATE, LOG), (23.5, -10.8, 245, 9.2, 10.8, 3.6, "gable", ("roof_metal", ORANGE_RED), DARK),
    (48.0, 13.6, 206, 11.0, 10.7, 4.6, "gable", BROWN, LOG), (-39.5, -5.0, 262, 10.0, 8.0, 5.0, "gable", PALE, TAN), (-36.7, -25.8, 263, 25.0, 10.3, 5.3, "hip", RED, LOG),
    (-23.0, -14.5, 175, 13.0, 11.6, 4.8, "gable", ("roof_metal", M.GREEN_ROOF), DARK), (-21.3, -34.0, 262, 15.4, 10.0, 5.6, "gable", ("roof_metal", GREY_GREEN), LOG), (-6.4, -33.0, 88, 25.0, 10.6, 5.0, "hip", RED, TAN),
    (-21.0, -55.0, 242, 19.0, 11.6, 4.6, "gable", PALE, LOG), (-66.0, -44.0, 321, 24.0, 8.0, 2.8, "gable", RED, LOG), (-65.0, -24.5, 66, 17.0, 7.8, 4.8, "gable", SLATE, DARK),
    (53.0, -74.0, 246, 12.0, 11.6, 4.6, "gable", ("roof_metal", GREY_GREEN), LOG), (76.8, -131.0, 57, 26.0, 11.0, 5.4, "gable", ("roof_metal", GREY_GREEN), TAN), (66.0, -149.0, 230, 18.0, 10.6, 3.4, "gable", PALE, LOG), (34.0, -143.0, 103, 14.0, 13.0, 5.0, "gable", SLATE, DARK),
    # The upper terrace around the car park
    (177.5, -17.6, 226, 11.0, 8.4, 4.6, "gable", BROWN, LOG), (189.0, -27.0, 204, 7.6, 7.0, 3.0, "gable", BROWN, LOG), (202.0, -35.0, 209, 10.5, 9.6, 4.8, "gable", BROWN, LOG), (215.0, -42.0, 209, 11.0, 9.6, 4.3, "gable", BROWN, LOG),
    (230.0, -50.0, 207, 10.5, 9.6, 3.4, "gable", BROWN, LOG), (244.0, -58.0, 202, 15.9, 9.0, 4.4, "gable", SLATE, LOG), (259.6, -63.5, 195, 12.0, 10.0, 4.4, "gable", SLATE, LOG), (239.0, -74.0, 200, 10.2, 11.6, 3.3, "hip", RED, TAN),
    (251.0, -105.6, 38, 10.4, 12.4, 3.2, "gable", RED, LOG), (262.0, -111.0, 22, 10.4, 12.4, 3.2, "gable", RED, LOG), (274.5, -114.0, 2, 10.4, 12.4, 3.2, "gable", RED, LOG), (288.0, -111.6, 345, 10.4, 12.4, 3.2, "gable", RED, LOG), (297.7, -105.0, 327, 10.4, 12.4, 3.2, "gable", RED, LOG),
    (192.0, -117.6, 351, 60.0, 17.0, 3.8, "hip", BROWN, TAN), (190.0, -107.0, 351, 9.0, 6.0, 4.2, "gable", BROWN, TAN),
]
# Yards, gardens and car parks, traced from the aerial picture
OPEN = [
    [(-262, 36), (-250, 112), (-222, 118), (-212, 110), (-196, 114), (-186, 132), (-170, 136), (-156, 120), (-120, 106), (-75, 88), (-45, 62), (-28, 38), (-8, 45), (35, 14), (60, 28), (70, 8), (52, -2), (38, -6), (36, -38), (18, -30), (12, -62), (-8, -66), (-20, -76), (-55, -80), (-86, -52), (-78, -24), (-100, -22), (-125, -14), (-150, -4), (-182, 4), (-215, 14), (-240, 22)],
    [(0, -78), (20, -72), (36, -58), (48, -60), (64, -66), (66, -90), (92, -75), (120, -70), (150, -100), (135, -135), (110, -128), (100, -150), (118, -178), (60, -200), (40, -185), (20, -165), (-2, -150), (2, -110)],
    [(162, -10), (182, 0), (212, -20), (242, -40), (270, -53), (277, -67), (307, -77), (311, -100), (302, -117), (273, -127), (252, -117), (235, -105), (225, -113), (217, -133), (162, -135), (149, -115), (152, -75), (167, -55)],
]
ANCHORS = {"五兄弟楓樹": (148.6, 31.8), "六姐妹楓樹": (140.5, 17.2), "斯ㄇ": (-181.5, 14.0), "山字柱": (-195.1, 234.9), "三等三角點 6293": (473.5, 890.9)}
claim = H.Claim()


def amend(features) -> None:
    M.clear(features, "county_smangus", ANCHORS, OPEN)


def site(frame, ground, features) -> list[dict]:
    ox, oy = frame.to_local(*POSITION)
    church = M.outline(ox + CHURCH[0] - 11, oy + CHURCH[1] + 4, CHURCH[2], 26, 26)
    claim.set(church, *(M.outline(ox + h[0], oy + h[1], *h[2:5], 3.0) for h in HOUSES))
    return []


def replaces(feature: dict) -> bool:
    return claim.holds(feature)


def _zigzag(m: Mesh, width: float, depth: float, valley: float, peaks, colour) -> list:
    """The folded roof of the porch: three little gables side by side. Returns the line of its front."""
    x = np.linspace(-width / 2, width / 2, 7)
    z = np.array([valley, peaks[0], valley, peaks[1], valley, peaks[0], valley])
    for a, b, za, zb in zip(x, x[1:], z, z[1:]):
        m.quad((a, -0.45, za), (b, -0.45, zb), (b, depth, zb), (a, depth, za), "roof_metal", colour)
        m.quad((a, depth, za - 0.1), (b, depth, zb - 0.1), (b, -0.45, zb - 0.1), (a, -0.45, za - 0.1), "wood", M.WHITE)
        m.quad((a, -0.45, za - 0.16), (b, -0.45, zb - 0.16), (b, -0.45, zb + 0.02), (a, -0.45, za + 0.02), "painted_metal", H.tone("#c9594f"))
    return list(zip(x, z))


def _church(mesh: Mesh, ground, ox: float, oy: float) -> None:
    x, y, facing = CHURCH[0] + ox, CHURCH[1] + oy, CHURCH[2]
    probe = H.Placed(Mesh(), x, y, 0.0, facing)
    around = probe.world([(s, t, 0) for s in (-13, -5, 0, 5, 13) for t in (-2.6, 0, 10, 22)])
    z = np.asarray(ground(around[:, 0], around[:, 1]), float)
    front = probe.world([(s, -3.0, 0) for s in (-3, 0, 3)])
    floor = float(np.median(ground(front[:, 0], front[:, 1]))) + 0.12
    m = H.Placed(mesh, x, y, floor, facing)
    white, foot = ("wood", H.tone("#eeece5", 0.85)), float(z.min()) - floor - 0.6
    roof, glass, green = H.tone("#a9504f", 0.5), (0.05, 0.10, 0.07), H.tone("#26443a")
    nave, long, eaves, slope = 5.0, 21.5, 2.9, 0.60
    for plan in ((-nave, nave, 0.0, long), (-9.5, 11.5, 12.4, 20.4), (-2.9, 2.9, -2.2, 0.0)):
        H.block(m, *plan, foot, 0.0, "concrete", H.CONCRETE)
    # Nave: gable wall with an arched window on both sides of the porch
    peak = eaves + slope * nave
    gable = Polygon([(-nave, 0), (nave, 0), (nave, eaves), (0, peak), (-nave, eaves)])
    H.wall(m, gable, [H.arch(s * 3.95, 0.9, 0.95, 1.55) for s in (-1, 1)], *white, bars=(2, 3), frame=green, pane=glass)
    H.wall(m.side(0, long, 180.0), gable, [], *white)
    for side in (m.side(nave, 0, -90.0), m.side(-nave, long, 90.0)):
        H.wall(side, (0, 0, long, eaves), [H.arch(t if side.origin[0] > 0 else long - t, 0.9, 0.95, 1.55) for t in (3.0, 6.0, 9.0)], *white, bars=(2, 3), frame=green, pane=glass)
    M.pitched(m, -nave - 0.55, nave + 0.55, -0.5, long + 0.5, eaves - 0.55 * slope + 0.08, slope, "y", colour=roof, under=M.WHITE)
    # The arms of the cross reach out to both sides near the far end
    top = eaves + 0.62 * 4.0
    for side, reach in ((m.side(11.5, 12.4, -90.0), 1), (m.side(-9.5, 20.4, 90.0), 1)):
        H.wall(side, Polygon([(0, 0), (8, 0), (8, eaves), (4, top), (0, eaves)]), [H.arch(4.0, 0.9, 1.1, 1.8)], *white, bars=(2, 3), frame=green, pane=glass)
    for a, b, t, turn in ((nave, 11.5, 12.4, 0.0), (nave, 11.5, 20.4, 180.0), (-9.5, -nave, 12.4, 0.0), (-9.5, -nave, 20.4, 180.0)):
        wall = m.side(b if turn else a, t, turn)
        H.wall(wall, (0, 0, b - a, eaves), [H.opening((b - a) / 2, 0.95, 1.2, 1.2)], *white, reveal=0.1, frame=green, pane=glass)
    M.pitched(m, -10.0, 12.0, 12.4 - 0.5, 20.4 + 0.5, eaves - 0.5 * 0.62 + 0.10, 0.62, "x", colour=roof, under=M.WHITE)
    # Porch with its three peaks and the green double door
    porch = m.side(0.0, -2.2, 0.0)
    line = _zigzag(porch, 6.4, 2.6, 2.75, (3.35, 4.1), roof)
    face = Polygon([(-2.9, 0), (2.9, 0), (2.9, 2.72), *[(q, h - 0.10) for q, h in line[1:-1]][::-1], (-2.9, 2.72)])
    door = H.arch(0.0, 0.0, 1.7, 2.75, rise=0.8)
    H.wall(porch, face, [door], *white, reveal=0.2, filled=False)
    H.glazing(porch, door, 0.16, (2, 1), green, H.tone("#1c332b"), frame=0.12)
    H.glazing(porch, H.opening(-0.40, 1.0, 0.55, 0.85), 0.14, (2, 2), green, glass)
    H.glazing(porch, H.opening(0.40, 1.0, 0.55, 0.85), 0.14, (2, 2), green, glass)
    H.block(porch, -0.85, 0.85, 0.12, 0.2, 2.0, 2.08, "painted_metal", green, bottom=True)
    for side in (porch.side(2.9, 0, -90.0), porch.side(-2.9, 2.2, 90.0)):
        H.wall(side, (0, 0, 2.2, 2.72), [], *white)
    H.block(m, -1.6, 1.6, -3.1, -2.2, foot, 0.0, "concrete", H.CONCRETE)
    M.cross(m, 0.0, -0.3, peak - 0.8, 4.4, 2.3, H.tone("#c96a5c"), 0.14)


def _gate(mesh: Mesh, ground, features, ox: float, oy: float) -> None:
    """The long black roof that spans the road at the entrance of the village, with the words of welcome."""
    p = np.array([ox + GATE[0], oy + GATE[1]])
    roads = M.trails([f for f in features if f["type"] not in ("path", "footway", "steps", "track")], p, 40.0)
    along = np.array([1.0, -0.27])
    if roads is not None:
        part = min(getattr(roads, "geoms", [roads]), key=lambda g: g.distance(Point(p)))
        s = part.project(Point(p))
        a, b = (np.array(part.interpolate(max(0.0, min(part.length, s + d))).coords[0]) for d in (-6, 6))
        p, along = np.array(part.interpolate(s).coords[0]), b - a
    along /= np.hypot(*along)
    along = along if along[0] > 0 else -along  # towards the village
    facing = float(np.degrees(np.arctan2(-along[0], -along[1])))
    m = H.Placed(mesh, p[0], p[1], float(ground(p[0], p[1])), facing)
    level = lambda x, y: float(ground(*m.world([(x, y, 0)])[0, :2])) - m.origin[2]
    for x in (-4.3, 3.5):
        for y in (-3.8, 0.0, 3.8):
            foot = level(x, y)
            m.lathe((x, y, foot - 0.5), [(0.17, 0), (0.15, 2.4), (0.16, 4.75 - foot + (0.35 if x > 0 else 0))], "wood", M.BEAM, segments=8)
    for y in (-3.8, 0.0, 3.8):
        m.beam((-5.0, y, 4.2), (5.4, y, 4.62), 0.2, 0.28, "wood", M.BEAM, solid=False)
    for x in np.arange(-4.8, 5.4, 1.1):
        z = 4.42 + (x + 5.0) * 0.0404
        m.beam((x, -4.6, z), (x, 4.6, z), 0.1, 0.14, "wood", M.BEAM, solid=False)
    roof = [(-5.4, -5.0, 4.48), (5.8, -5.0, 4.94), (5.8, 5.0, 4.94), (-5.4, 5.0, 4.48)]
    up = [(x, y, z + 0.10) for x, y, z in roof]
    m.quad(*up, "roof_metal", H.tone("#3a393b"))
    m.quad(*roof[::-1], "wood", M.BEAM)
    for i in range(4):
        m.quad(roof[i], roof[(i + 1) % 4], up[(i + 1) % 4], up[i], "wood", M.BEAM)
    # Hearth wall of logs beside the road, below the board
    foot = level(-4.6, -1.0)
    for k in range(9):
        z = foot + 0.05 + k * 0.24
        m.beam((-6.1, -4.1, z + 0.1), (-3.8, -4.1, z + 0.1), 0.26, 0.24, "wood", M.LOG)
        m.beam((-6.0, -4.1, z + 0.1), (-6.0, -1.6, z + 0.1), 0.26, 0.24, "wood", M.LOG)
    H.block(m, -6.3, -3.6, -4.4, -1.4, foot + 2.2, foot + 2.3, "wood", M.PLANK, bottom=True)
    # The board: white paint on a rough plank, red letters, a band of rhombs at its left end
    board = Polygon([(-3.6, 3.45), (2.3, 3.62), (2.9, 3.5), (2.75, 4.2), (-3.65, 4.14)])
    H.panel(m, board, -4.72, "wood", H.tone("#e8e6e0", 0.9), depth=0.06, back=True)
    red = H.tone("#b3322b")
    H.sign(m, "歡迎光臨上帝的部落司馬庫斯", -0.25, -4.725, 3.62, 0.415, red, "kai", depth=0.012)
    for z in (3.62, 3.78, 3.94):
        M.diamonds(m, -3.45, -3.05, -4.735, z, 0.2, red)


def trees(frame, features) -> list[dict]:
    """The two tall conifers beside the church door and the famous groups of maples above the car park."""
    ox, oy = frame.to_local(*POSITION)
    church = H.Placed(Mesh(), ox + CHURCH[0], oy + CHURCH[1], 0.0, CHURCH[2])
    result = H.plants(church, "cedar", [(-7.6, -2.0)], 13.0) + H.plants(church, "cedar", [(7.4, -1.4)], 15.5)
    random = np.random.default_rng(8)
    for (x, y), count in (((148.5, 31.9), 5), ((140.5, 16.9), 6)):
        for a in np.linspace(0, 2 * np.pi, count, endpoint=False):
            result.append({"species": "sweetgum", "x": ox + x + 4.0 * np.cos(a) + random.normal(0, 0.6), "y": oy + y + 4.0 * np.sin(a) + random.normal(0, 0.6), "height": random.uniform(19, 24)})
    ways = Polygon([(ox + x, oy + y) for x, y in ((-212, 78), (-176, 60), (-172, 106), (-210, 104))])  # the forecourt of the church stays open
    taken = unary_union([M.outline(ox + h[0], oy + h[1], *h[2:5]) for h in HOUSES] + [ways, Point(ox + GATE[0], oy + GATE[1]).buffer(16)])
    kinds = (("cherry", 5, 4, 7), ("shrub", 6, 0.8, 1.8), ("broadleaf", 2, 6, 10), ("sweetgum", 1, 8, 13), ("cedar", 1.2, 9, 15), ("bamboo", 0.5, 7, 10))
    return result + M.scattered(frame, features, POSITION, OPEN, taken, kinds, 190, 9)


def build(frame, ground, features) -> Mesh:
    mesh = Mesh()
    ox, oy = frame.to_local(*POSITION)
    _church(mesh, ground, ox, oy)
    _gate(mesh, ground, features, ox, oy)
    for x, y, facing, width, depth, eaves, roof, tiles, wall in HOUSES:
        slope = 0.28 if width > 30 else 0.34 if tiles is SHINGLE else 0.45
        M.lodge(mesh, ground, ox + x, oy + y, facing, width, depth, eaves, slope, roof, tiles, wall, overhang=1.0)
    # The long timber house opposite the church has two storeys, a veranda and a small roof at its near end
    M.lodge(mesh, ground, ox - 209.6, oy + 70.3, 18, 19.3, 7.5, 5.6, 0.16, "gable", SHINGLE, TAN, overhang=0.9, porch=1.5)
    return mesh
