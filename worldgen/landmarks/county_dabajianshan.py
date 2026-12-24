"""Dabajianshan and Xiaobajianshan: the barrel of rock that is the holy mountain of the Atayal, and its smaller neighbour.

The height data has one value every 20 m and turns the upright walls into smooth slopes. The rock here stands on
the outer foot of that slope, so its walls get their full height, and further up it follows the measured shape.
The trail along the west foot and the south foot stays free. The iron ladders to the top were removed in 1991.
"""

from __future__ import annotations

import numpy as np
from shapely.geometry import LineString, Point, Polygon
from shapely.ops import unary_union

from ..mesh import Mesh
from . import _county_mountains as M

NAME = "大霸尖山"
POSITION = (24.457750, 121.258000)
VIEW = ((24.462700, 121.258120), (24.457750, 121.258000))  # from the meadow of Zhongba on the approach
REACH = 700.0
SWITCH = 1500.0
SOURCES = [
    M.MAP, M.DTM, M.ORTHO,
    {"source": "大霸尖山：標高 3,492 公尺、三面垂直岩壁、長寬高各逾 150 公尺、1991 年拆除鐵梯", "license": "CC BY-SA 4.0 (facts only)", "credit": "Wikipedia contributors", "url": "https://zh.wikipedia.org/wiki/大霸尖山"},
    {"source": "照片（只用於比對外形與顏色）", "license": "CC BY-SA", "credit": "Wikimedia Commons contributors", "url": "https://commons.wikimedia.org/wiki/Category:Dabajian_Mountain"},
]
SUMMIT, LITTLE = 3492.0, 3418.0
WEST, WEST_ALT = (24.45560, 121.25212), 3388.0  # the smaller summit, and the height at which its walls begin

# Named points of the map, in metres from the main summit
ANCHORS = {"大霸尖山": (0.0, -0.5), "小霸尖山": (-596.0, -238.0), "中霸坪": (2.0, 590.0), "中霸尖山": (-308.0, 745.0), "東霸尖山": (1428.0, -7.0)}
# Bare ground and the meadow of dwarf bamboo, traced from the aerial picture in metres from the main summit
SCREE = [
    # Round the main block, with the boulder field that runs down to the north-west and the two gullies to the north and east.
    [(-130, 112), (-76, 146), (-26, 178), (-30, 236), (-12, 284), (32, 288), (56, 248), (80, 222), (88, 186), (120, 160), (196, 166), (150, 136), (122, 104), (136, 74), (190, 52), (238, 62), (234, -10), (233, -146), (176, -112), (110, -92), (60, -110),
     (-20, -110), (-96, -92), (-128, -56), (-134, -8), (-152, 34), (-184, 72), (-206, 122), (-250, 150), (-296, 166), (-292, 208), (-258, 220), (-212, 188), (-168, 138)],
    [(-104, 614), (-64, 634), (-14, 574), (-74, 504), (-174, 444), (-244, 394), (-194, 464), (-144, 524)],
    [(-560, -196), (-600, -210), (-650, -228), (-646, -270), (-600, -276), (-556, -262)],
]
MEADOW = [(-164, 694), (-124, 724), (-54, 714), (26, 684), (96, 694), (96, 634), (36, 614), (30, 520), (6, 470), (-18, 500), (-10, 585), (-84, 604), (-134, 654)]


def amend(features) -> None:
    """The land cover data shows forest up to the summit. The real ridge is bare rock, loose stones and low bamboo."""
    loose, meadow = [M.ragged(ring, k) for k, ring in enumerate(SCREE)], M.ragged(MEADOW, 9)
    areas = [("natural", "scree", ring) for ring in loose] + [("natural", "heath", meadow)]
    M.add_areas(features, "county_dabajianshan", ANCHORS, areas + [("landuse", "quarry", ring) for ring in (*loose, meadow)])


def replaces(feature: dict) -> bool:
    return False


def _paths(features, centre) -> LineString | None:
    """The trails within 200 m of a summit."""
    lines = [LineString(np.asarray(f["points"], float)[:, :2]) for f in features if f["kind"] == "highway" and f["shape"] == "line" and len(f["points"]) > 1]
    near = [line for line in lines if line.distance(Point(centre)) < 200]
    return unary_union(near) if near else None


def _smooth(values, width: int) -> np.ndarray:
    """Running mean around a circle."""
    k = np.arange(-width, width + 1)
    return np.mean([np.roll(values, i) for i in k], 0)


def _great(mesh: Mesh, frame, ground, features, count: int, rows: int) -> None:
    sx, sy = frame.to_local(*POSITION)
    x, y = sx - 10.0, sy - 5.0
    theta = np.linspace(0, 2 * np.pi, count, endpoint=False)
    degree = np.degrees(theta)
    levels = np.arange(3300.0, 3494.0, 4.0)
    slope = M.reach_of(ground, x, y, theta, levels, 130.0)
    at = lambda z: np.array([np.interp(z[i], levels, slope[:, i]) for i in range(count)])

    # The walls start near 3,345 m on three sides. On the south side the ridge joins at 3,398 m.
    south = np.clip(1 - np.maximum(np.abs((degree - 178 + 180) % 360 - 180) - 45, 0) / 22, 0, 1)
    base = 3345.0 + 53.0 * south
    broad = np.clip(1 - np.maximum(np.abs((degree - 85 + 180) % 360 - 180) - 45, 0) / 25, 0, 1)  # the east side carries nothing that could be in the way
    foot = _smooth(np.minimum(at(base), 105.0), max(1, count // 60)) + 4.0 + 7.0 * broad
    trail = _paths(features, (sx, sy))
    if trail is not None:  # the path runs right under the walls
        room = np.array([min((r for r in np.arange(20.0, 110.0, 1.0) if trail.distance(Point(x + r * np.sin(t), y + r * np.cos(t))) < 3.2), default=110.0) for t in theta])
        path = np.asarray(ground(x + room * np.sin(theta), y + room * np.cos(theta)), float)
        path = np.where(room < 109, path, 0.0)
        room, path = np.min([np.roll(room, i) for i in range(-2, 3)], 0), np.max([np.roll(path, i) for i in range(-2, 3)], 0)
        foot = np.minimum(foot, room)

    ring = [np.asarray(ground(x + (foot + d) * np.sin(theta), y + (foot + d) * np.cos(theta)), float) for d in (-2.0, 1.0, 4.0)]
    bottom = np.minimum(np.min(ring, 0), base) - 5.0
    t = np.linspace(0, 1, rows)[:, None]
    height = bottom + t * (SUMMIT - bottom)
    h = np.clip((height - base) / (SUMMIT - base), 0, 1)
    # The flat top is a circle around the survey point, seen from the axis of the rock.
    out = np.array([sx + 2 - x, sy + 1 - y])
    along = out[0] * np.sin(theta) + out[1] * np.cos(theta)
    crown = along + np.sqrt(np.maximum(along**2 - out @ out + 21.0**2, 1.0))
    edge = 0.62
    wall = foot * (1 - 0.07 * h / edge)
    upper = crown + (foot * 0.93 - crown) * (1 - (np.clip(h - edge, 0, 1) / (1 - edge)) ** 1.25)
    radius = np.where(h < edge, wall, upper)
    least = np.array([[np.interp(height[a, i], levels, slope[:, i]) for i in range(count)] for a in range(rows)])
    wide = max(1, round(count / 120))
    least = np.max([np.roll(least, i, 1) for i in range(-wide, wide + 1)], 0) + 1.5
    least = np.where(height < base + 6, 0.0, least)
    if trail is not None:
        free = height < np.maximum(base, path) + 12  # nothing hangs into the path, not even where the slope beside it is steep
        radius, least = np.where(free, np.minimum(radius, room - 2.2), radius), np.where(free, np.minimum(least, room - 1.0), least)
    # Ochre rock shows where the north-east wall broke off, close to the northern edge.
    warm = 1.15 * np.clip(1 - np.abs((degree - 38 + 180) % 360 - 180) / 34, 0, 1) * np.exp(-(((h - 0.50) / 0.30) ** 2)) + 0.25 * np.exp(-(((h - 0.2) / 0.2) ** 2))
    M.tower(mesh, x, y, theta, np.maximum(radius, least), height, 41, 7.5, 9.0, 1.0, least, ochre=warm, green=0.42)


def _little(mesh: Mesh, frame, ground, count: int, rows: int) -> None:
    x, y = frame.to_local(*WEST)
    theta = np.linspace(0, 2 * np.pi, count, endpoint=False)
    levels = np.arange(3340.0, 3424.0, 3.0)
    slope = M.reach_of(ground, x, y, theta, levels, 60.0)
    at = lambda z: np.array([np.interp(z, levels, slope[:, i]) for i in range(count)])
    foot = _smooth(np.clip(at(WEST_ALT), 14.0, 34.0), max(1, count // 40)) + 2.0
    ring = [np.asarray(ground(x + (foot + d) * np.sin(theta), y + (foot + d) * np.cos(theta)), float) for d in (-2.0, 1.0, 4.0)]
    bottom = np.minimum(np.min(ring, 0), WEST_ALT) - 4.0
    height = bottom + np.linspace(0, 1, rows)[:, None] * (LITTLE + 1 - bottom)
    h = np.clip((height - WEST_ALT) / (LITTLE + 1 - WEST_ALT), 0, 1)
    radius = foot * (1 - 0.16 * h - 0.42 * h**5)
    least = np.array([[np.interp(height[a, i], levels, slope[:, i]) for i in range(count)] for a in range(rows)])
    least = np.minimum(np.max([np.roll(least, i, 1) for i in (-1, 0, 1)], 0) + 1.0, foot + 2.0)
    least = np.where(height < WEST_ALT + 4, 0.0, least)
    M.tower(mesh, x, y, theta, np.maximum(radius, least), height, 57, 6.0, 6.0, 0.8, least, ochre=0.2, green=0.45)


def _scree(mesh: Mesh, frame, ground, features) -> None:
    """Rocks that fell from the walls lie on the slopes below."""
    random = np.random.default_rng(5)
    sx, sy = frame.to_local(*POSITION)
    trail = _paths(features, (sx, sy))
    a, r = np.radians(random.uniform(200, 440, 260)), random.uniform(66, 135, 260)
    spots = np.c_[sx - 10 + r * np.sin(a), sy - 5 + r * np.cos(a)]
    size = random.uniform(0.35, 1.0, 260) ** 3 * 3.4 + 0.25
    if trail is not None:
        free = np.array([trail.distance(Point(p)) > 1.4 + s / 2 for p, s in zip(spots, size)])
        spots, size = spots[free], size[free]
    M.boulders(mesh, ground, spots, size, 6)


def trees(frame, features) -> list[dict]:
    """Low bamboo on the meadow, and the few firs that stand in it."""
    random = np.random.default_rng(11)
    x, y = frame.to_local(*POSITION)
    meadow, trail = Polygon(MEADOW), _paths(features, (x, y + 580))
    low, high = np.min(MEADOW, 0), np.max(MEADOW, 0)
    spots = [p for p in random.uniform(low, high, (2600, 2)) if meadow.contains(Point(p)) and (trail is None or trail.distance(Point(p + [x, y])) > 2.2)]
    return [{"species": "cedar" if i % 45 == 0 else "shrub", "x": x + p[0], "y": y + p[1], "height": random.uniform(4.5, 8.0) if i % 45 == 0 else random.uniform(0.6, 1.3)} for i, p in enumerate(spots)]


def build(frame, ground, features) -> Mesh:
    mesh = Mesh()
    _great(mesh, frame, ground, features, 380, 112)
    _little(mesh, frame, ground, 130, 34)
    _scree(mesh, frame, ground, features)
    return mesh


def build_far(frame, ground, features) -> Mesh:
    """The same shapes with few triangles. Both summits are landmarks from many kilometres away."""
    mesh = Mesh()
    _great(mesh, frame, ground, features, 72, 22)
    _little(mesh, frame, ground, 36, 9)
    return mesh
