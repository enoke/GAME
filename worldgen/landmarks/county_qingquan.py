"""Qingquan, Wufeng: the rebuilt house of Zhang Xueliang, the Catholic church above the village, the house of the writer San Mao, and three hanging bridges.

Plans come from the aerial picture and the map, heights of the houses from photos.
"""

from __future__ import annotations

import numpy as np
from shapely.geometry import Point, Polygon
from shapely.ops import unary_union

from ..mesh import Mesh
from . import _county_mountains as M
from . import _hsinchu_parts as H

NAME = "清泉"
POSITION = (24.574800, 121.105000)
VIEW = ((24.572669, 121.105333), (24.572520, 121.105375))
REACH = 300.0
FLOODLIGHT = 0.1
SOURCES = [
    M.MAP, M.DTM, M.ORTHO,
    {"source": "清泉吊橋：紅色鋼欄杆與繩網（照片只用於比對）", "license": "facts only", "credit": "微笑台灣", "url": "https://smiletaiwan.cw.com.tw/article/1604"},
    {"source": "張學良故居、三毛夢屋與清泉天主堂：外觀照片（只用於比對）", "license": "facts only", "credit": "Wikimedia Commons", "url": "https://commons.wikimedia.org/wiki/Category:Former_Residence_of_Zhang_Xueliang_(Hsinchu)"},
]
# All places in metres from POSITION; headings are compass directions of the fronts
ZHANG = (42.0, -258.3, 325.0, 24.9, 13.3)  # middle, front, width, depth
FOLK = (61.8, -250.3, 325.0, 9.4, 8.6)
WALL = 2.1  # height of the terrace in front of Zhang's house
BATH = (55.5, -178.5, 55.0)
CHURCH = (-68.9, 201.0, 16.4, 31.5, 6.5)  # middle of the front, front, width, depth
SANMAO = (66.0, -92.0, 20.0, 9.0, 6.5)
BRIDGES = [  # name on the map, both ends, width, height of the towers
    ("清泉吊橋", (24.575033, 121.104136), (24.575083, 121.105216), 1.7, 8.5), ("清泉一號吊橋", (24.573708, 121.103975), (24.573759, 121.105594), 1.7, 11.0),
    ("清泉二號吊橋", (24.576497, 121.104783), (24.576180, 121.105564), 2.0, 7.0),
]
OPEN = [
    [(8, -245), (30, -226), (44, -214), (66, -216), (80, -232), (80, -256), (62, -272), (44, -284), (24, -272)],
    [(-92, 200), (-88, 213), (-82, 218), (-50, 208), (-47, 196), (-56, 186), (-86, 195)],
    [(54, -100), (54, -80), (78, -76), (82, -98), (68, -104)],
    [(44, -190), (44, -168), (56, -166), (68, -180), (62, -192)],
]
ANCHORS = {"清泉天主堂": (-56.4, 204.3), "散文作家三毛故居": (67.6, -88.6), "原住民文物館": (-91.9, 138.0), "桃山青年文化中心": (-120.3, 320.7), "哈克城餐廳民宿": (60.6, -45.3), "清泉溫泉": (20.3, -64.4)}
TILES, BOARDS, OCHRE = H.tone("#55575b"), H.tone("#74463a", 0.6), H.tone("#b5773e", 0.7)
BRONZE = H.tone("#3e3a33")
claim = H.Claim()


def amend(features) -> None:
    M.clear(features, "county_qingquan", ANCHORS, OPEN)


def _terraces(ox: float, oy: float) -> list[np.ndarray]:
    """Ground that was made level: around Zhang's house, the road below its wall, the yards of the church and of San Mao's house."""
    house, church, small = (H.Placed(Mesh(), p[0] + ox, p[1] + oy, 0.0, p[2]) for p in (ZHANG, CHURCH, SANMAO))
    ring = lambda m, x0, x1, y0, y1: m.world([(x0, y0, 0), (x1, y0, 0), (x1, y1, 0), (x0, y1, 0)])[:, :2]
    half = ZHANG[4] / 2
    return [ring(house, -26.0, 14.0, -9.0 - half, 8.0), ring(house, -27.0, 15.0, -19.0 - half, -9.3 - half), ring(house, -18.6, 14.0, -15.5 - half, -5.2 - half), ring(church, -17.0, 17.0, -9.0, 7.0), ring(small, -7.0, 9.0, -10.0, 4.5)]


def site(frame, ground, features) -> list[dict]:
    at = frame.to_local(*POSITION)
    claim.set(*(M.outline(at[0] + p[0], at[1] + p[1], *p[2:5], grow=1.5) for p in (ZHANG, FOLK, SANMAO)))
    house, below, step, church, small = _terraces(*at)
    upper = H.level(ground, house, 6.0)
    lower = upper["height"] - WALL
    # The lower yard comes first with a gentle rim, then the terrace, then the step between both behind the wall.
    return [{"ring": below.tolist(), "height": lower, "fade": 7.0}, upper, {"ring": step.tolist(), "height": lower, "fade": 1.4}, H.level(ground, church, 7.0), H.level(ground, small, 6.0)]


def replaces(feature: dict) -> bool:
    if feature["kind"] == "highway":
        return bool(feature["tags"].get("bridge")) and feature["tags"].get("name") in {b[0] for b in BRIDGES}
    return claim.holds(feature)


def _entrance(m: H.Placed, x: float, title: str, wide: float = 3.9, out: float = 2.3) -> None:
    """The gabled porch in light wood with the name board."""
    H.block(m, x - wide / 2, x + wide / 2, -out, 0.0, -1.2, 0.0, "stone", H.tone("#8b8984"))
    for s in (-1, 1):
        H.block(m, x + s * (wide / 2 - 0.2) - 0.12, x + s * (wide / 2 - 0.2) + 0.12, -out + 0.1, -out + 0.34, 0.0, 3.05, "wood", BOARDS)
        H.block(m, x + s * (wide / 2 - 0.2) - 0.09, x + s * (wide / 2 - 0.2) + 0.09, -out - 0.02, -out + 0.1, 1.7, 2.25, "lamp", H.tone("#f2dfb4"), bottom=True, solid=False)
        H.block(m, x + s * wide / 2 - 0.08, x + s * wide / 2 + 0.08, -out + 0.3, 0.0, 0.0, 3.0, "wood", BOARDS)
    H.block(m, x - wide / 2, x + wide / 2, -out + 0.12, -out + 0.32, 2.75, 3.1, "wood", OCHRE, bottom=True)
    top = M.pitched(m, x - wide / 2 - 0.7, x + wide / 2 + 0.7, -out - 0.6, 1.2, 2.95, 0.4, "y", "roof_tiles", TILES, under=OCHRE)
    H.panel(m, Polygon([(x - wide / 2, 3.1), (x + wide / 2, 3.1), (x, top - 0.25)]), -out + 0.2, "plaster", H.tone("#9a9a96"), depth=0.05)
    H.block(m, x - 0.27 * len(title) - 0.2, x + 0.27 * len(title) + 0.2, -out - 0.02, -out + 0.12, 2.6, 3.3, "wood", H.tone("#c98a3f", 0.8), bottom=True, solid=False)
    H.sign(m, title, x, -out - 0.02, 2.75, 0.46, H.tone("#1f1a17"), "kai", depth=0.02)


def _zhang(mesh: Mesh, ground, ox: float, oy: float) -> None:
    x, y, facing, width, depth = ZHANG
    slope = 0.4
    m = M.lodge(mesh, ground, ox + x, oy + y, facing, width, depth, 3.1, slope, "hip", ("roof_tiles", TILES), ("wood", BOARDS), trim=H.tone("#4d2f28"), overhang=1.0, door=-3.4, frame=H.tone("#8a5a46"), base=("stone", H.tone("#8b8984")))
    # The upper roof stands on a low band of wall above the ring of lower roofs.
    d, w = 3.3, width / 2
    H.block(m, -w + d, w - d, d, depth - d, 3.4, 5.3, "wood", BOARDS)
    H.plain_roof(m, -w + d - 0.9, w - d + 0.9, d - 0.9, depth - d + 0.9, 5.2, slope * ((depth - 2 * d) / 2 + 0.9), colour=TILES, edge=H.tone("#4d2f28"), soffit=("wood", OCHRE))
    _entrance(m, -3.4, "張學良故居")
    # Terrace: river stones up to the level of the house, a dark timber rail, and stairs of concrete
    rail, front = H.tone("#5a4038"), -9.0
    x0, x1, gap = -18.0, w + 1.0, (-4.9, -1.9)
    p = m.world([(s, front - 0.6, 0) for s in np.linspace(x0, x1, 15)])
    low = float(np.min(ground(p[:, 0], p[:, 1]))) - m.origin[2] - 1.0
    # The paved edge is wide: the ground below it steps down in the coarse grid of the terrain.
    H.block(m, x0, x1, front, front + 6.2, low, 0.02, "cobble", H.tone("#8c8a84"))
    H.block(m, x0, x1, front - 0.06, front + 0.66, -0.05, 0.08, "concrete", H.CONCRETE)
    for a, b in ((x0, gap[0]), (gap[1], x1)):
        for s in np.linspace(a + 0.15, b - 0.15, max(2, round((b - a) / 1.8))):
            H.block(m, s - 0.1, s + 0.1, front + 0.2, front + 0.4, 0.08, 1.15, "wood", rail)
        for h in (0.35, 0.95):
            H.block(m, a, b, front + 0.25, front + 0.35, h, h + 0.12, "wood", rail, bottom=True)
        H.blocks(m, [(s - 0.03, s + 0.03, front + 0.27, front + 0.33, 0.47, 0.95) for s in np.arange(a + 0.3, b - 0.2, 0.2)], "wood", rail, solid=False)
    M.steps(m, ground, sum(gap) / 2, front, ("concrete", H.CONCRETE), 1.35)
    # Standing couple on a pedestal of black stone
    at = m.world([(6.5, -6.2, 0)])[0]
    s = H.Placed(mesh, at[0], at[1], m.origin[2] + 0.02, facing)
    black = H.tone("#26272b")
    for wide, deep, z0, z1 in ((3.0, 1.7, -0.3, 0.15), (2.4, 1.2, 0.15, 1.75), (2.6, 1.4, 1.75, 1.9)):
        H.block(s, -wide / 2, wide / 2, -deep / 2, deep / 2, z0, z1, "marble", black)
    H.sign(s, "張學良故居", 0.0, -0.6, 1.15, 0.3, H.tone("#d0a94e"), "kai", depth=0.02)
    for sx, skirt, tall in ((-0.5, True, 1.75), (0.5, False, 1.85)):
        q = s.world([(sx, 0.0, 1.9)])[0]
        M.person(mesh, *q, facing, tall, BRONZE, skirt=skirt)
    f = M.lodge(mesh, ground, ox + FOLK[0], oy + FOLK[1], *FOLK[2:5], 3.0, 0.42, "hip", ("roof_tiles", TILES), ("wood", H.tone("#8a5a46", 0.6)), trim=H.tone("#4d2f28"), overhang=0.9, frame=H.tone("#8a5a46"), base=("stone", H.tone("#8b8984")))
    _entrance(f, 0.0, "原住民族館", 3.4, 1.9)


def _bath(mesh: Mesh, ground, ox: float, oy: float) -> None:
    """The foot bath: an oval basin of stone and a dark timber roof beside it."""
    m = H.Placed(mesh, ox + BATH[0], oy + BATH[1], float(ground(ox + BATH[0], oy + BATH[1])) + 0.05, BATH[2])
    H.block(m, -5.2, 5.2, 0.0, 4.4, -1.2, 0.0, "cobble", M.STONE)
    for x in (-4.4, 0.0, 4.4):
        for y in (0.4, 4.0):
            H.block(m, x - 0.12, x + 0.12, y - 0.12, y + 0.12, 0.0, 2.7, "wood", M.BEAM)
    for y in (0.4, 4.0):
        H.block(m, -4.9, 4.9, y - 0.1, y + 0.1, 2.6, 2.8, "wood", M.BEAM, bottom=True)
    M.pitched(m, -5.4, 5.4, -0.5, 4.9, 2.7, 0.45, "x", "roof_metal", H.tone("#454341"), under=M.BEAM)
    ring = Point(0, 0).buffer(1.0, 20)
    oval = lambda a, b: Polygon(np.asarray(ring.exterior.coords) * (a, b) + (0.0, 2.2))
    H.slab(m, oval(3.7, 1.35).difference(oval(3.2, 0.9)), 0.0, 0.45, "stone", M.STONE)
    H.flat(m, oval(3.2, 0.9), 0.3, "glass", H.tone("#6f8a84"))


def _church(mesh: Mesh, ground, ox: float, oy: float) -> None:
    """A long low house of grey stone chips with blue doors, a relief beside the entrance, and the angel in the garden."""
    x, y, facing, width, depth = CHURCH
    p = H.Placed(Mesh(), ox + x, oy + y, 0.0, facing).world([(s, t, 0) for s in np.linspace(-width / 2, width / 2, 9) for t in (-1, depth)])
    z = np.asarray(ground(p[:, 0], p[:, 1]), float)
    m = H.Placed(mesh, ox + x, oy + y, float(np.median(z[::2])) + 0.12, facing)
    chips, blue, dark, w = H.tone("#97979a"), H.tone("#2f86ad"), H.tone("#6b6864"), width / 2
    foot, top = float(z.min()) - m.origin[2] - 1.0, 3.6
    doors = [H.opening(s, 0.0, 1.7, 2.7) for s in (-9.6, 5.0)]
    windows = [H.opening(s, 1.0, 1.6, 1.4) for s in (-6.0, -2.6, 0.8, 8.4, 11.6, 14.2)]
    H.wall(m, (-w, 0.0, w, top), windows, "stone", chips, reveal=0.16, bars=(2, 1), frame=H.tone("#c8c8c4"))
    for door in doors:
        H.panel(m, door, -0.02, "painted_metal", blue, depth=0.05)
        c = door.centroid.x
        H.panel(m, unary_union([H.opening(c + q, 1.2, 0.5, 1.2) for q in (-0.4, 0.4)]), -0.025, "glass", H.PANE, solid=False)
    H.wall(m.side(0.0, depth, 180.0), (-w, foot, w, top), [H.opening(s, 1.1, 1.5, 1.2) for s in np.linspace(-13, 13, 8)], "stone", chips, reveal=0.16, bars=(2, 1), frame=H.tone("#c8c8c4"))
    H.wall(m.side(w, 0.0, -90.0), (0, foot, depth, top), [], "stone", chips)
    H.wall(m.side(-w, depth, 90.0), (0, foot, depth, top), [], "stone", chips)
    H.block(m, -w, w, -0.02, 0.4, foot, 0.0, "concrete", H.CONCRETE)
    H.block(m, -w - 0.5, w + 0.5, -1.1, depth + 0.4, top, top + 0.24, "concrete", dark, bottom=True)
    H.block(m, -w - 0.5, -6.8, -1.3, depth + 0.4, top + 0.24, top + 0.75, "concrete", dark, bottom=True)
    # Relief with a round head, the letters on a fin at the corner towards the valley, and the cross on the roof
    head = H.arch(-12.6, 0.95, 1.7, 2.3)
    H.panel(m, head, -0.1, "plaster", H.tone("#c9c9c6"), depth=0.1)
    H.panel(m, head.buffer(-0.12), -0.13, "stone", H.tone("#dcdcd8"), depth=0.03)
    for q, r in (((-12.9, 1.6), 0.26), ((-12.3, 1.6), 0.28), ((-12.6, 2.1), 0.3), ((-12.2, 2.45), 0.2)):
        H.panel(m, H.disc(*q, r, 10), -0.18, "stone", H.tone("#d0d0cb"), depth=0.05, solid=False)
    H.block(m, -w - 0.18, -w + 0.12, -1.7, 0.0, foot, 2.9, "stone", H.tone("#6e6f73"))
    H.sign(H.Placed(m, -w + 0.12, -0.85, 0.0, -90.0), "天主堂", 0.0, 0.0, 2.2, 0.55, H.tone("#e8e8e4"), "hei", vertical=True, depth=0.04)
    M.cross(m, -11.0, 0.6, top + 0.75, 2.4, 1.3, H.tone("#d9d9d4"), 0.14)
    # The yard ends at a parapet with panels of blue lattice; further west stands the angel
    for a, b in (((-w - 0.2, -1.7), (-w - 0.2, -8.5)), ((-w - 0.2, -8.5), (2.0, -8.5))):
        q, length = H.between(m, a, b)
        H.block(q, 0, length, -0.12, 0.12, foot, 0.12, "concrete", H.CONCRETE)
        H.block(q, 0, length, -0.12, 0.12, 0.85, 1.0, "concrete", dark, bottom=True)
        for s in np.arange(0.1, length, 1.7):
            H.block(q, s - 0.1, s + 0.1, -0.12, 0.12, 0.1, 0.9, "concrete", dark)
            for e in (0.45, 0.95, 1.35):
                hole = Polygon([(s + e, 0.2), (s + e + 0.2, 0.48), (s + e, 0.76), (s + e - 0.2, 0.48)])
                H.panel(q, hole.buffer(0.09, join_style="mitre").difference(hole), -0.03, "painted_metal", H.tone("#58a3bd"), depth=0.06, back=True, solid=False)
    at = m.world([(6.0, -6.0, 0)])[0]
    s = H.Placed(mesh, at[0], at[1], float(ground(at[0], at[1])), facing)
    s.lathe((0, 0, 0), [(0.75, -0.3), (0.7, 0.12), (0.38, 0.2), (0.34, 1.35), (0.5, 1.45), (0.5, 1.55)], "stone", chips, segments=14)
    white = H.tone("#dfe1e4")
    M.person(mesh, at[0], at[1], s.origin[2] + 1.55, facing, 1.7, white, skirt=True, surface="plaster")
    for side in (-1, 1):  # wings, upright and pointed
        wing = Polygon([(side * 0.05, 2.65), (side * 0.3, 2.45), (side * 0.62, 3.1), (side * 0.85, 4.0), (side * 0.45, 3.4), (side * 0.1, 2.95)])
        H.panel(s, wing, 0.14, "plaster", white, depth=0.07, back=True, solid=False)


def _sanmao(mesh: Mesh, ground, ox: float, oy: float) -> None:
    """San Mao's "dream house": red brick, a low dark roof, a veranda of timber over the valley."""
    x, y, facing, width, depth = SANMAO
    brick, tiles = ("brick", H.tone("#8f4a3c")), ("roof_metal", H.tone("#5b4640"))
    m = M.lodge(mesh, ground, ox + x, oy + y, facing, width, depth, 2.8, 0.42, "gable", tiles, brick, trim=H.tone("#8d877c"), overhang=0.8, frame=H.tone("#57392f"), base=("cobble", M.STONE))
    w, tile = width / 2, H.tone("#a9694a")
    H.block(m, -w - 0.1, w + 3.6, -6.0, 0.0, -1.6, 0.0, "stone", tile)
    H.block(m, w, w + 3.6, 0.0, depth, -1.6, 0.0, "stone", tile)
    for px, py in ((w + 3.3, -0.2), (w + 3.3, depth / 2), (w + 3.3, depth - 0.2)):
        H.block(m, px - 0.11, px + 0.11, py - 0.11, py + 0.11, 0.0, 2.3, "wood", M.BEAM)
    m.quad((w, -0.6, 2.75), (w + 3.8, -0.6, 2.2), (w + 3.8, depth + 0.6, 2.2), (w, depth + 0.6, 2.75), *tiles, uv=[[0, 0], [0, 3.8], [depth, 3.8], [depth, 0]])
    m.quad((w, depth + 0.6, 2.67), (w + 3.8, depth + 0.6, 2.12), (w + 3.8, -0.6, 2.12), (w, -0.6, 2.67), "wood", M.PLANK)
    M.crossed_rail(m, [(-w, -5.9, 0), (w + 3.5, -5.9, 0), (w + 3.5, depth, 0)])
    # Its sign: dark panel with a white weave pattern
    H.block(m, -w - 1.9, -w - 1.0, -4.0, -3.92, -0.6, 1.9, "painted_metal", H.tone("#5c3330"), bottom=True)
    H.sign(m, "三毛故居", -w - 1.45, -4.0, 1.5, 0.2, H.tone("#ece7da"), "hei", depth=0.012)
    M.diamonds(m, -w - 1.85, -w - 1.05, -4.01, 0.45, 0.28, H.tone("#ece7da"))


def build(frame, ground, features) -> Mesh:
    mesh = Mesh()
    ox, oy = frame.to_local(*POSITION)
    _zhang(mesh, ground, ox, oy)
    _bath(mesh, ground, ox, oy)
    _church(mesh, ground, ox, oy)
    _sanmao(mesh, ground, ox, oy)
    for name, start, end, width, tower in BRIDGES:
        M.hanging_bridge(mesh, ground, *M.crossing(frame, features, name, start, end), width, 0.008, tower, title=name, rail=H.tone("#a0302c", 0.62), hand=H.tone("#a0302c", 0.62))
    return mesh


def trees(frame, features) -> list[dict]:
    """The row of clipped cypresses before Zhang's house, maples and cherries in the park and gardens."""
    ox, oy = frame.to_local(*POSITION)
    house = H.Placed(Mesh(), ox + ZHANG[0] + ZHANG[4] / 2 * np.sin(np.radians(ZHANG[2])), oy + ZHANG[1] + ZHANG[4] / 2 * np.cos(np.radians(ZHANG[2])), 0.0, ZHANG[2])
    row = H.plants(house, "cedar", [(-0.4, -3.6), (3.2, -3.4), (9.4, -3.6), (12.0, -4.2)], 5.0) + H.plants(house, "cherry", [(-13.0, -5.0), (-17.0, 2.0)], 6.0)
    plans = [M.outline(ox + p[0], oy + p[1], *p[2:5], grow=1.0) for p in (ZHANG, FOLK, SANMAO)]
    c = H.Placed(Mesh(), ox + CHURCH[0], oy + CHURCH[1], 0.0, CHURCH[2])
    plans.append(Polygon(c.world([(-18, -9, 0), (2, -9, 0), (2, -2, 0), (17, -2, 0), (17, 8, 0), (-18, 8, 0)])[:, :2]))
    plans.append(Polygon(house.world([(-7, -12, 0), (9, -12, 0), (9, 0, 0), (-7, 0, 0)])[:, :2]))
    plans.append(Point(ox + BATH[0], oy + BATH[1]).buffer(8))
    kinds = (("cherry", 4, 4, 7), ("sweetgum", 2, 8, 13), ("shrub", 5, 0.8, 1.6), ("broadleaf", 2, 6, 10))
    return row + M.scattered(frame, features, POSITION, OPEN, unary_union(plans), kinds, 45, 12, room=1.0)
