"""Lidongshan: the fort of the Japanese guard line on the summit at 1,914 m, 1912, also called Tapung castle.

Four walls of about 22 m with loopholes, a small bastion at the west and the east corner, and the arched gate between
two square pillars. The plan is measured on the aerial picture; heights of the walls follow the description
"a good zhang", those of the gate are estimated from photos.
"""

from __future__ import annotations

import numpy as np
from shapely.geometry import LineString, Point, Polygon

from ..mesh import Mesh
from . import _county_mountains as M
from . import _hsinchu_parts as H

NAME = "李崠隘勇監督所"
POSITION = (24.692640, 121.303640)
VIEW = ((24.692830, 121.303500), (24.692735, 121.303595))
REACH = 25.0
SOURCES = [
    M.MAP, M.DTM, M.ORTHO,
    {"source": "李崠山古堡：圍牆約二百坪、牆高一丈多、厚二尺，磚與水泥造，槍眼三十一處，正門石額已失", "license": "facts only", "credit": "微笑台灣、黃炫星《台灣的古道》", "url": "https://travel.yam.com/article/118920"},
    {"source": "李崠山古堡大門照片（只用於比對）", "license": "facts only", "credit": "Wikimedia Commons", "url": "https://commons.wikimedia.org/wiki/Category:Lidong_Mountain"},
]
# Corners in metres from POSITION: north, east, south, west
CORNERS = [(1.6, 14.4), (15.6, -2.6), (-4.3, -13.4), (-15.7, 0.6)]
BASTIONS = [(18.6, -3.8, 2.3), (-17.4, 2.0, 1.9)]  # middle and half width of the small towers
GATE = 8.6  # metres from the west corner to the middle of the gate, along the north-west wall
TALL, THICK = 3.3, 0.6
WALL, CAP, STAIN, RUBBLE = H.tone("#8f897d"), H.tone("#6f6b5f"), H.tone("#9a6a48"), H.tone("#5f574c")
OPEN = [[(1.6, 19), (20, 3), (24, -4), (18, -9), (-4.3, -18), (-21, 0), (-19, 6), (-11, 13)]]
ANCHORS = {"李崠山": (0.4, -0.3), "尖石TAPUNG古堡": (0.1, 2.7), "李棟山": (-0.1, 2.0)}


def amend(features) -> None:
    M.clear(features, "county_lidongshan_fort", ANCHORS, OPEN)


def _wall(mesh: Mesh, ground, a, b, gap=None, bay: float = 2.75) -> None:
    """A wall from a to b with a loophole in every bay. gap is the stretch that the gate fills."""
    m, length = H.between(mesh, a, b)
    line = m.world([(s, 0, 0) for s in np.linspace(0, length, 13)])
    z = np.asarray(ground(line[:, 0], line[:, 1]), float)
    top = float(np.median(z)) + TALL
    t = THICK / 2
    for x0, x1 in [(0.0, length)] if gap is None else [(0.0, gap[0]), (gap[1], length)]:
        edges = np.linspace(x0, x1, max(1, round((x1 - x0) / bay)) + 1)
        for p, q in zip(edges, edges[1:]):
            floor = float(np.interp((p + q) / 2, np.linspace(0, length, 13), z))
            foot, slit, c = min(z.min(), floor) - 0.9, floor + 1.25, (p + q) / 2
            H.blocks(m, [(p, c - 0.09, -t, t, foot, top), (c + 0.09, q, -t, t, foot, top), (c - 0.09, c + 0.09, -t, t, foot, slit), (c - 0.09, c + 0.09, -t, t, slit + 0.5, top)], "concrete", WALL, bottom=True)
    if gap is None:
        H.block(m, -t, length + t, -t - 0.06, t + 0.06, top, top + 0.13, "concrete", CAP, bottom=True)
    else:
        H.blocks(m, [(-t, gap[0], -t - 0.06, t + 0.06, top, top + 0.13), (gap[1], length + t, -t - 0.06, t + 0.06, top, top + 0.13)], "concrete", CAP, bottom=True)


def _gate(mesh: Mesh, ground, x: float, y: float, facing: float) -> None:
    m = H.Placed(mesh, x, y, float(ground(x, y)) + 0.02, facing)
    half, pillar, deep, high = 1.05, 0.86, 0.86, 4.35
    for s in (-1, 1):
        x0, x1 = sorted((s * half, s * (half + pillar)))
        c = (x0 + x1) / 2
        H.block(m, x0, x1, 0.0, deep, -1.2, high, "concrete", WALL)
        H.block(m, x0 - 0.05, x1 + 0.05, -0.05, deep + 0.05, -1.2, 0.55, "concrete", CAP)
        # Two bands divide the pillar; long fields of rubble are set into it on the outside
        for z0, z1, out in ((3.12, 3.24, 0.07), (3.24, 3.34, 0.14), (high - 0.22, high - 0.1, 0.1), (high - 0.1, high + 0.08, 0.22)):
            H.block(m, x0 - out, x1 + out, -out, deep + out, z0, z1, "concrete", CAP, bottom=True)
        m.add([(x0 - 0.2, -0.2, high + 0.08), (x1 + 0.2, -0.2, high + 0.08), (x1 + 0.2, deep + 0.2, high + 0.08), (x0 - 0.2, deep + 0.2, high + 0.08), (c, deep / 2, high + 0.42)], [[0, 1, 4], [1, 2, 4], [2, 3, 4], [3, 0, 4]], "concrete", CAP)
        for z, tall in ((0.8, 2.1), (3.45, 0.6)):
            field = H.opening(c, z, pillar - 0.34, tall)
            H.panel(m, field.buffer(0.1).difference(field), -0.03, "concrete", STAIN, depth=0.03)
            H.panel(m, field, -0.008, "cobble", RUBBLE)
    # The wall over the arch dips between the pillars; its tablet has been empty since the marble was taken
    arch = H.arch(0.0, 0.0, 2 * half, 2.75, 0.62)
    over = Polygon([(-half, 0), (half, 0), (half, 3.95), (0.45 * half, 3.6), (-0.45 * half, 3.6), (-half, 3.95)]).difference(arch)
    H.panel(m, over, 0.12, "concrete", WALL, depth=deep - 0.24, back=True)
    ring = LineString(list(H.arch(0.0, 0.0, 2 * half, 2.75, 0.62).exterior.coords)[2:-1]).buffer(0.16, cap_style="flat").difference(arch).intersection(over)
    H.panel(m, ring, 0.05, "concrete", CAP, depth=0.08)
    tablet = H.opening(0.0, 3.0, 1.35, 0.42)
    H.panel(m, tablet.buffer(0.07, join_style="mitre").difference(tablet), 0.06, "concrete", CAP, depth=0.06)
    H.panel(m, tablet, 0.1, "stone", H.tone("#a39c8e"))
    H.block(m, -half - 0.2, half + 0.2, -0.5, deep + 0.4, -1.0, 0.0, "stone_blocks", M.STONE)


def replaces(feature: dict) -> bool:
    return False


def build(frame, ground, features) -> Mesh:
    mesh = Mesh()
    ox, oy = frame.to_local(*POSITION)
    p = np.array(CORNERS) + [ox, oy]
    north, east, south, west = p
    run = (north - west) / np.hypot(*(north - west))
    for a, b in ((north, east), (east, south), (south, west)):
        _wall(mesh, ground, a, b)
    _wall(mesh, ground, west, north, (GATE - 1.91, GATE + 1.91))
    normal = np.array([-run[1], run[0]])
    middle = west + run * GATE + normal * 0.43
    _gate(mesh, ground, *middle, float(np.degrees(np.arctan2(*normal))))
    # Bastions: open squares outside of two corners, from which the guards covered the walls
    turn = np.arctan2(run[1], run[0])
    for x, y, half in BASTIONS:
        q = [np.array([ox + x, oy + y]) + half * 1.41 * np.array([np.cos(turn + a), np.sin(turn + a)]) for a in np.radians((-45, 45, 135, 225))]
        inner = min(range(4), key=lambda i: np.hypot(*((q[i] + q[(i + 1) % 4]) / 2 - [ox, oy])))
        for i in range(4):
            if i != inner:
                _wall(mesh, ground, q[i], q[(i + 1) % 4], bay=1.9)
    # On the summit: the granite survey stone, the board, footings of the guard rooms and the water tank
    top = float(ground(ox, oy + 2))
    H.block(H.Placed(mesh, ox - 0.1, oy + 2.0, top, 0.0), -0.09, 0.09, -0.09, 0.09, -0.4, 0.3, "stone", H.GRANITE)
    M.board(mesh, ground, ox + 0.9, oy + 3.4, 321.0, ["李崠山", "標高 1914 公尺"], width=1.1, height=0.5, foot=0.7)
    for a, b in (((-2.0, 4.4), (0.0, 2.9)), ((-1.4, 0.3), (1.0, -1.9))):
        m, length = H.between(mesh, np.add(a, (ox, oy)), np.add(b, (ox, oy)))
        H.block(m, 0, length, -0.15, 0.15, float(ground(ox - 0.5, oy + 1)) - 1.0, float(ground(ox - 0.5, oy + 1)) + 0.35, "concrete", CAP)
    mesh.lathe((ox - 9.0, oy - 0.8, float(ground(ox - 9.0, oy - 0.8)) - 0.2), [(0.75, 0), (0.75, 1.3), (0.6, 1.5), (0.1, 1.6)], "painted_metal", H.tone("#b9c4b4"), segments=16)
    return mesh


def trees(frame, features) -> list[dict]:
    """Low wood of the windy ridge close to the walls."""
    ox, oy = frame.to_local(*POSITION)
    walls = Polygon([(ox + x, oy + y) for x, y in CORNERS]).buffer(3.5).union(Point(ox - 7.0, oy + 12.5).buffer(6.0))  # and free sight of the gate
    return M.scattered(frame, features, POSITION, OPEN, walls, (("broadleaf", 2, 3, 5.5), ("shrub", 3, 0.8, 1.8)), 22, 5, room=0.2)
