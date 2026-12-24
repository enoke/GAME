"""The frog rock of Naluo: a boulder like a crouching frog in the gorge, and the walkway with a floor of glass that bends out before the waterfall.

No page tells the size of the walkway or of the fall. Length, width and height are estimates from photos and from the map.
"""

from __future__ import annotations

import numpy as np

from ..mesh import Mesh
from . import _county_mountains as M
from . import _hsinchu_parts as H

NAME = "青蛙石天空步道"
POSITION = (24.687000, 121.228500)
VIEW = ((24.686935, 121.228500), (24.687120, 121.228070))
REACH = 145.0
SOURCES = [
    M.MAP, M.DTM, M.ORTHO,
    {"source": "青蛙石天空步道：玻璃步道、白色鋼肋、瀑布與青蛙石（照片只用於比對）", "license": "facts only", "credit": "微笑台灣", "url": "https://smiletaiwan.cw.com.tw/article/3787"},
    {"source": "青蛙石步道與青蛙石廣場（照片只用於比對）", "license": "facts only", "credit": "yam 輕旅行", "url": "https://travel.yam.com/article/121971"},
]
FALL = 18.0  # estimate
TIMBER = [(-2.0, -6.0), (-14.0, -0.6), (-27.0, 4.4), (-39.0, 6.9)]
GLASS = [(-39.0, 6.9), (-45.0, 8.0), (-49.3, 10.8), (-50.4, 15.2), (-48.0, 19.4), (-43.4, 21.4), (-38.6, 20.6)]
HALF = 1.15
PLAZA = [(26, -6.6), (41, -10.6), (53, -22.6), (61, -30.6), (64, -38.6), (57, -36.6), (49, -28.6), (39, -18.6), (29, -14.6)]
STATUE = (38.0, -14.4, 215.0)
FROG = (31.0, -0.5)
CLIFF = (-27.0, 89.0, 48.0, 36.0, 209.0)  # middle, half lengths, compass direction of the short axis, which looks to the river
GORGE = [
    [(-64, -2), (-64, 46), (-46, 60), (-14, 38), (-6, 24), (-8, 12), (-20, 9), (-36, 1)],
    [(19, -7), (16, 4), (24, 9), (42, 4), (47, -8), (40, -10), (26, -6)],
]
ANCHORS = {"青蛙石": (33.0, -12.6), "青蛙石瀑布": (-20.0, 21.4)}
RAIL, DECK, WHITE, FLOOR = H.tone("#6e3f2f", 0.6), H.tone("#7c6a5c"), H.tone("#d5dad9"), H.tone("#8fb9b4")
GREY = tuple(H.tone(c) for c in ("#8a867e", "#7b776f", "#6d6a64", "#97928a", "#827c72"))
WET = tuple(H.tone(c) for c in ("#6f6a62", "#5f5a53", "#7a7268"))


def amend(features) -> None:
    M.clear(features, "county_frog_rock", ANCHORS, GORGE, ground=("natural", "scree"))
    M.add_areas(features, "county_frog_rock_plaza", ANCHORS, [("highway", "service", PLAZA), ("landuse", "quarry", PLAZA)])
    for f in features:
        if f["kind"] == "waterway" and f["type"] == "waterfall" and f["tags"].get("name") == "青蛙石瀑布":
            f["tags"]["height"] = f"{FALL:g}"


def site(frame, ground, features) -> list[dict]:
    x, y = frame.to_local(*POSITION)
    a = np.linspace(0, 2 * np.pi, 16, endpoint=False)
    return [H.level(ground, np.c_[x + STATUE[0] + 4.2 * np.cos(a), y + STATUE[1] + 4.2 * np.sin(a)], 3.0)]


def replaces(feature: dict) -> bool:
    return False


def _walkway(mesh: Mesh, ground, o: np.ndarray) -> None:
    timber, glass = H.stations(np.add(TIMBER, o), 31, smooth=False), H.stations(np.add(GLASS, o), 45)
    start = float(ground(*timber[0])) + 0.06
    level = max(start, float(np.max(ground(*timber.T))) + 0.25)
    walk = np.r_[0, np.cumsum(np.hypot(*np.diff(timber, axis=0).T))]
    steel = ("painted_metal", H.tone("#5f6f7c"))
    for a, b in ((0, 10), (10, 21), (21, 31)):  # one piece for every straight run, so that posts stand in the corners
        part = slice(max(a - 1, 0), b)
        z = np.interp(walk[part], [0, 5], [start, level])
        for edge in M.gangway(mesh, ground, timber[part], z, HALF, "wood", DECK, steel, posts=6.0):
            M.palisade(mesh, [edge[0], edge[-1]], RAIL)
    H.lane(mesh, timber[[19, 21]] + [-0.4, 1.0], timber[[19, 21]] - [-0.4, 1.0], float(np.min(ground(*timber[19:22].T))) - 1.5, level - 0.36, "concrete", H.CONCRETE)
    # The part of glass: white frame, ribs that swell outward, a broad timber rail that leans inward
    left, right = M.gangway(mesh, ground, glass, level, HALF, "glass", FLOOR, ("painted_metal", WHITE), posts=0, thick=0.05)
    run = np.gradient(glass, axis=0)
    run /= np.hypot(*run.T)[:, None]
    out = np.c_[-run[:, 1], run[:, 0]]
    profile = np.array([(0.0, -0.36), (0.30, 0.02), (0.36, 0.45), (0.20, 0.86), (-0.06, 1.12)])  # how far out, how high
    for sign, edge in ((1, left), (-1, right)):
        rows = [np.c_[edge[:, :2] + out * sign * far, edge[:, 2] + high] for far, high in profile]
        for k in range(len(glass)):
            for p, q in zip(rows, rows[1:]):
                mesh.beam(p[k], q[k], 0.05, 0.13, "painted_metal", WHITE, solid=False)
        for p, q in zip(rows[1:], rows[2:]):
            for t in (0.0, 0.5):
                M.tube(mesh, p + (q - p) * t, 0.014, "painted_metal", H.tone("#9aa09f"), 4, solid=False)
        a, b = rows[-1][:, :2] + out * sign * 0.2, rows[-1][:, :2] - out * sign * 0.2
        H.lane(mesh, *((a, b) if sign > 0 else (b, a)), level + 1.12, level + 1.2, "wood", H.tone("#6a4a3a"))
    M.gangway(mesh, ground, glass[::4], level - 0.05, 0.08, "painted_metal", WHITE, ("painted_metal", WHITE), posts=0)
    for k in range(0, len(glass), 3):
        mesh.beam((*(glass[k] + out[k] * HALF), level - 0.12), (*(glass[k] - out[k] * HALF), level - 0.12), 0.1, 0.12, "painted_metal", WHITE)
    end = [(*(glass[-1] + out[-1] * s * HALF), level) for s in (-1, 1)]
    H.railing(mesh, end, 1.15, WHITE, bars=6)
    mesh.beam(np.add(end[0], [0, 0, 1.16]), np.add(end[1], [0, 0, 1.16]), 0.4, 0.08, "wood", H.tone("#6a4a3a"))
    # Three slanting struts from the pier in the slope, two columns below the bend
    foot = np.array([o[0] - 39.0, o[1] + 13.5])
    for s in (-0.9, 0.0, 0.9):
        mesh.beam((foot[0] + 0.5 * s, foot[1] + s, float(ground(foot[0], foot[1] + s)) - 0.6), (glass[15][0], glass[15][1] + s, level - 0.35), 0.28, 0.34, *steel)
    for k in (18, 34):
        z = float(ground(*glass[k]))
        mesh.lathe((*glass[k], z - 1.0), [(0.2, 0), (0.2, level - 0.3 - z + 1.0)], *steel, segments=12)


def _statue(mesh: Mesh, ground, x: float, y: float) -> None:
    """The frog of concrete on its round plinth, with seats like slices of a tree."""
    z = float(ground(x, y))
    grey = H.tone("#a09d96")
    mesh.lathe((x, y, z - 0.6), [(2.1, 0), (2.1, 1.1), (2.02, 1.15), (0.0, 1.15)], "concrete", grey, segments=28)
    m = H.Placed(mesh, x, y, z + 0.55, STATUE[2])
    body = lambda place, axes, tilt=0.0, seed=3: M.stone(mesh, m.world([place])[0], axes, 90.0 - STATUE[2], seed, grey, tilt, 0.02, "concrete", 16)
    body((0, 0.35, 0.62), (1.05, 0.68, 0.56), 16.0)
    body((0, -0.62, 1.12), (0.52, 0.66, 0.36), -4.0)
    for s in (-1, 1):
        body((s * 0.42, -0.45, 1.44), (0.2, 0.16, 0.17))
        body((s * 0.72, 0.95, 0.5), (0.62, 0.34, 0.5))
        body((s * 0.72, 0.55, 0.1), (0.55, 0.2, 0.11))
        m.beam((s * 0.55, -0.3, 0.85), (s * 0.72, -0.72, 0.45), 0.24, 0.24, "concrete", grey)
        m.beam((s * 0.72, -0.72, 0.45), (s * 0.32, -1.05, 0.08), 0.18, 0.18, "concrete", grey)
        body((s * 0.3, -1.12, 0.07), (0.2, 0.22, 0.08))
    for bearing in (20, 75, 130, 185, 235, 290):
        a = np.radians(bearing)
        px, py = x + 3.4 * np.sin(a), y + 3.4 * np.cos(a)
        mesh.lathe((px, py, float(ground(px, py)) - 0.3), [(0.46, 0), (0.46, 0.7), (0.42, 0.74), (0.0, 0.74)], "concrete", grey, segments=16)


def _cliff(mesh: Mesh, ground, ox: float, oy: float) -> None:
    """The layered wall of the other bank. The height data has a slope of 45 degrees in its place."""
    x, y, long, short, facing = CLIFF
    n = 76
    theta = np.linspace(0, 2 * np.pi, n, endpoint=False)
    d = np.c_[np.sin(theta), np.cos(theta)]
    toward = np.array([np.sin(np.radians(facing)), np.cos(np.radians(facing))])
    u, v = d @ toward, d @ np.array([toward[1], -toward[0]])
    plan = (np.abs(u / short) ** 3.2 + np.abs(v / long) ** 3.2) ** (-1 / 3.2)
    foot = np.asarray(ground(ox + x + plan * d[:, 0], oy + y + plan * d[:, 1]), float)
    # The brink stands 45 m above the river and runs out into the hillside at the back and at both ends.
    river, w = float(foot.min()), np.clip((u + 0.45) / 0.9, 0, 1)
    brink = foot + 1.0 + (np.maximum(river + 46.0 - 14.0 * np.abs(v) ** 2, foot) - foot) * w * w * (3 - 2 * w)
    share = np.r_[0, np.linspace(0.04, 1, 24)]
    rows = [(plan * (1 - 0.14 * k**1.5), river - 3 + k * (brink - river + 3)) for k in share]
    middle = max(float(ground(ox + x, oy + y)) + 1.0, river + 48.0)
    for k in (0.72, 0.45, 0.2):  # the overgrown top
        r = plan * 0.86 * k
        rows.append((r, np.maximum(middle + (brink - middle) * k, ground(ox + x + r * d[:, 0], oy + y + r * d[:, 1]) + 1.0)))
    M.tower(mesh, ox + x, oy + y, theta, *(np.array(q) for q in zip(*rows)), 17, column=11.0, bed=4.5, strength=0.9, ochre=0.12, green=0.75, colours=GREY, wall=0.5)


def _stream(mesh: Mesh, ground, ox: float, oy: float) -> None:
    """The frog on its leg of rock, the boulders around the pool, the smooth domes beside the waterfall."""
    at = lambda x, y, up: (ox + x, oy + y, float(ground(ox + x, oy + y)) + up)
    x, y = FROG
    M.stone(mesh, at(x, y, 0.9), (4.4, 2.9, 2.5), 155.0, 5, GREY[2], 24.0)
    M.stone(mesh, at(x + 1.6, y - 0.4, 4.3), (3.2, 2.2, 1.75), 160.0, 8, GREY[1], 12.0, 0.08)
    for dx, dy, axes, turn, seed in ((-6.2, -2.4, (2.5, 2.2, 2.3), 20, 11), (-10.5, 1.8, (3.6, 2.4, 1.7), 60, 12), (6.5, -4.4, (3.4, 2.3, 1.5), 140, 13), (4.0, 4.6, (3.8, 2.6, 2.2), 10, 14), (-3.5, 4.4, (2.0, 1.6, 1.2), 80, 15)):
        M.stone(mesh, at(x + dx, y + dy, axes[2] * 0.35), axes, turn, seed, GREY[seed % 5])
    random = np.random.default_rng(4)
    line = np.array([(47.0, -8.0), (36.0, -5.0), (24.0, -2.5), (10.0, 6.0), (-6.0, 15.0)])
    s = random.uniform(0, 4, 46)
    k = np.minimum(s.astype(int), 3)
    spots = line[k] + (line[k + 1] - line[k]) * (s - k)[:, None] + random.normal(0, 3.4, (46, 2)) + [ox, oy]
    M.boulders(mesh, ground, spots, random.uniform(0.7, 2.6, 46), 6, GREY)


def build(frame, ground, features) -> Mesh:
    mesh = Mesh()
    ox, oy = frame.to_local(*POSITION)
    _cliff(mesh, ground, ox, oy)
    _stream(mesh, ground, ox, oy)
    _walkway(mesh, ground, np.array([ox, oy]))
    _statue(mesh, ground, ox + STATUE[0], oy + STATUE[1])
    rim = [(ox + x, oy + y) for x, y in ((25.5, -6.0), (41.5, -10.0), (53.5, -22.0), (61.5, -30.0))]
    line = H.stations(rim, 22, smooth=False)
    H.railing(mesh, np.c_[line, ground(*line.T)], 1.1, H.tone("#c3c6c4"), bars=4)
    M.board(mesh, ground, ox + 2.0, oy - 9.6, 200.0, ["青蛙石天空步道"], width=1.9, height=0.5, size=0.2)
    return mesh
