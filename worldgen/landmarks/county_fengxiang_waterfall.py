"""豐鄉瀑布 at 大山背: a side stream drops about ten metres over dark rock into a pool, right below a small road bridge.

The shared code hangs the water in front of the wall. Here are the overgrown rock on both sides, the outline of the pool, the old concrete wall
beside it, the road bridge over the brink, and the railing from which people look at it.
"""

from __future__ import annotations

import numpy as np
from shapely.geometry import LineString, Polygon

from ..compose import falls, water
from ..mesh import Mesh
from . import _county_mountains as M
from . import _county_south as S
from . import _hsinchu_parts as H
from ._hsinchu_parts import tone

NAME = "豐鄉瀑布"
KEY = "county_fengxiang_waterfall"
POSITION = (24.69297, 121.14348)
REACH = 100.0
VIEW = ((24.69285, 121.14389), (24.69296, 121.14365))
SOURCES = [
    H.OSM,
    {"source": "豐鄉瀑布：高約十公尺，水潭深約八公尺", "license": "facts only", "credit": "輕旅行", "url": "https://travel.yam.com/article/128035"},
]
AHEAD = np.array([0.994, -0.11])  # the way the water runs
BRINK = np.array([16.6, -2.7])  # the middle of the fall, in metres from POSITION
LEDGE, DROP = 293.0, 7.8  # the water comes out right under the bridge
POOL = 285.6  # height of the pool, where the survey has the foot of the fall
ROAD = [(11.4, 15.5), (9.6, -13.5)]  # the ends of the road bridge
LOOKOUT = [(27.0, -52.0), (36.5, -31.0), (46.0, -11.5), (52.5, -3.5), (62.0, 3.5)]
ARCH = [(73.0, 11.0), (62.5, 26.0)]
WATER = 1.7  # half the width of the falling water
CONCRETE = tone("#8d8a7a")
MOSS = [tone(c) for c in ("#35322d", "#39451f", "#46552a", "#2f3a1d")]
OPEN = [(14, -14), (14, 10), (30, 12), (48, -2), (44, -14), (30, -20)]  # no trees between the lookout and the pool
HOUSE = [(16, -10), (30, -14), (26, -28), (14, -20)]  # the survey has a house of 7 m here, photos show the old wall and a fence


def _origin(frame) -> np.ndarray:
    return np.array(frame.to_local(*POSITION), float)


def _slope(ground, at: np.ndarray, side: float):
    """How far ahead the ground lies on which height, along a line beside the water."""
    way = np.array([AHEAD[1], -AHEAD[0]])
    d = np.arange(-9.0, 12.0, 0.4)
    p = at + way * side + AHEAD * d[:, None]
    z = np.minimum.accumulate(np.asarray(ground(p[:, 0], p[:, 1]), float))
    return d, z


def rocks(mesh: Mesh, ground, at: np.ndarray) -> None:
    """The rock face, kept just in front of the ground and folded into ledges; thin and bare where the water falls, green beside it."""
    way = np.array([AHEAD[1], -AHEAD[0]])
    sides = np.arange(-13.0, 9.1, 0.65)
    rows, grid = 19, []
    wave = np.random.default_rng(4)
    a, b, c = wave.uniform(0, 6.28, (3, 4))
    for s in sides:
        d, z = _slope(ground, at, s)
        foot, top = z[-1] - 1.2, z[0] + 0.25
        t = np.linspace(0, 1, rows)
        high = foot + (top - foot) * t
        ground_at = np.interp(-high, -z - np.arange(len(z)) * 1e-6, d)
        room = np.clip((abs(s) - WATER) / 2.2, 0, 1)  # no bulge behind the water
        fade = np.clip((14.0 - abs(s + 2.0)) / 4.0, 0, 1)
        fold = sum(np.sin(s * k + a[i] + 1.7 * np.sin(high * 0.5 + b[i])) * np.cos(high * k * 0.8 + c[i]) / k for i, k in enumerate((0.7, 1.3, 2.4, 4.1)))
        ledge = 0.45 * (np.mod(high * 0.55 + 0.35 * np.sin(s * 0.5), 1.0) - 0.5)
        steep = np.interp(t, (0, 0.12, 0.85, 1.0), (1.9, 2.6, 1.5, 0.2))
        out = ground_at + 0.12 + room * fade * np.maximum(0.1, 0.45 * steep + 0.75 * fold + ledge + 0.35)
        out[-1] = d[0] - 0.5 if room == 0 else ground_at[-1] - 0.6
        p = at + way * s + AHEAD * out[:, None]
        grid.append(np.c_[p, high])
    v = np.concatenate(grid)
    n = np.arange((len(sides) - 1) * rows).reshape(len(sides) - 1, rows)[:, :-1].ravel()
    away = np.abs(sides[n // rows])
    kind = np.where(away < WATER + 1.2, 0, wave.choice(4, len(n), p=(0.16, 0.34, 0.24, 0.26)))
    for k, colour in enumerate(MOSS):
        i = n[kind == k]
        mesh.add(v, np.concatenate([np.c_[i, i + rows + 1, i + rows], np.c_[i, i + 1, i + rows + 1]]), "rock", colour)
    leaves = wave.permutation(n[(away > WATER + 1.6) & (n % rows > 3)])[:110]
    M.foliage(mesh, np.c_[v[leaves] + (*(AHEAD * 0.25), 0.1), wave.uniform(0.6, 1.2, len(leaves))], wave, 34)


def _pool() -> np.ndarray:
    """Outline of the pool, in metres from the brink."""
    way = np.array([AHEAD[1], -AHEAD[0]])
    t = np.linspace(0, 2 * np.pi, 33)[:-1]
    return AHEAD * (9.0 + 7.3 * np.cos(t))[:, None] + way * (-0.5 + (6.6 + 0.6 * np.sin(3 * t)) * np.sin(t))[:, None]


def _road_bridge(mesh: Mesh, o: np.ndarray, ground) -> None:
    """A plain slab of concrete with low walls and pale guard rails. It lies on the ground at both ends."""
    a, b = o + ROAD[0], o + ROAD[1]
    at, length = H.between(mesh, a, b)
    z0, z1 = float(ground(*a)) + 0.06, float(ground(*b)) + 0.06
    s = np.array([-1.5, 0.0, length, length + 1.5])
    z = np.array([z0 - 0.02, z0, z1, z1 - 0.02])
    H.band(at, s, z, -2.7, 2.7, -0.55, 0.0, "asphalt", tone("#7d7b76"))
    span = [length * 0.24, length * 0.8]
    for y0, y1 in ((-2.85, -2.55), (2.55, 2.85)):
        H.band(at, s, z, y0, y1, -1.0, 0.28, "concrete", tone("#9f9c92"))
        y = (y0 + y1) / 2
        for low, high in ((0.5, 0.66), (0.78, 0.94)):
            H.band(at, s, z, y - 0.05, y + 0.05, low, high, "painted_metal", tone("#c3c7c8"))
        H.blocks(at, [(k - 0.06, k + 0.06, y - 0.06, y + 0.06, float(np.interp(k, s, z)), float(np.interp(k, s, z)) + 0.94) for k in np.arange(0, length, 2.0)], "painted_metal", tone("#aeb2b3"))
    for k in span:
        spot = at.world([(k, 0, 0)])[0]
        low = float(ground(spot[0], spot[1])) - 2.5
        H.block(at, k - 0.5, k + 0.5, -2.7, 2.7, low, float(np.interp(k, s, z)) - 0.5, "concrete", tone("#8a877d"))


def _lookout(mesh: Mesh, o: np.ndarray, ground) -> None:
    """Railing beside the road, and the purple board that names the fall."""
    line = np.asarray(LineString(np.asarray(LOOKOUT) + o).segmentize(4.0).coords)
    z = np.asarray(ground(line[:, 0], line[:, 1]), float)
    dark, grey = tone("#4a3b33"), tone("#8f9593")
    p = np.c_[line, z]
    for a, b in zip(p, p[1:]):
        for k in (0.35, 0.6, 0.85):
            mesh.beam(a + (0, 0, k), b + (0, 0, k), 0.035, 0.035, "painted_metal", grey, solid=False)
        mesh.beam(a + (0, 0, 1.12), b + (0, 0, 1.12), 0.12, 0.08, "wood", dark)
    for q in p:
        H.block(H.Placed(mesh, *q, 0.0), -0.07, 0.07, -0.07, 0.07, -0.4, 1.1, "wood", dark)
    i = len(p) // 2
    m = H.Placed(mesh, *(p[i][:2] + (0.6, -0.9)), float(ground(*(p[i][:2] + (0.6, -0.9)))), 140.0)
    H.block(m, -0.42, -0.36, -0.03, 0.03, -0.3, 2.6, "painted_metal", tone("#7f9a98"))
    H.block(m, 0.36, 0.42, -0.03, 0.03, -0.3, 2.6, "painted_metal", tone("#7f9a98"))
    H.block(m, -0.36, 0.36, -0.03, 0.03, 1.1, 2.45, "painted_metal", tone("#4b3f86", 0.8), bottom=True)
    white = tone("#f0f0f2", 0.95)
    S.letters(m, NAME, 0.0, -0.035, 2.14, 0.17, white, width=0.6)
    S.letters(m, "Fengxiang Waterfall", 0.0, -0.035, 2.02, 0.065, white, width=0.62)
    H.panel(m, H.opening(0.0, 1.35, 0.5, 0.55), -0.035, "painted_metal", white, solid=False)
    H.blocks(m, [(-0.12 + 0.07 * k, -0.08 + 0.07 * k, -0.04, -0.035, 1.48, 1.82 - 0.03 * k) for k in range(4)], "painted_metal", tone("#4b3f86", 0.8), bottom=True, solid=False)


def _footbridge(mesh: Mesh, o: np.ndarray, ground) -> None:
    """The arched bridge with brown rails below the car park. Its place was estimated from photos."""
    a, b = o + ARCH[0], o + ARCH[1]
    at, length = H.between(mesh, a, b)
    s = np.linspace(0, length, 15)
    z = float(ground(*a)) + 0.08 + (float(ground(*b)) - float(ground(*a))) * s / length + 1.0 * np.sin(np.pi * s / length)
    wood = tone("#5d4437")
    H.band(at, s, z, -1.1, 1.1, -0.14, 0.0, "wood", tone("#837868"))
    for y in (-1.0, 1.0):
        H.band(at, s, z, y - 0.12, y + 0.12, -0.62, -0.14, "painted_metal", wood)
        for k in (0.4, 0.72, 1.04):
            H.band(at, s, z, y - 0.045, y + 0.045, k - 0.045, k + 0.045, "wood", wood, solid=k > 1)
        H.blocks(at, [(p - 0.07, p + 0.07, y - 0.07, y + 0.07, q - 0.2, q + 1.16) for p, q in zip(s[::2], z[::2])], "wood", wood)
    for k in (0.0, length):
        q = at.world([(k, 0, 0)])[0]
        H.block(at, k - 0.5, k + 0.5, -1.3, 1.3, float(ground(q[0], q[1])) - 2.5, float(np.interp(k, s, z)) - 0.14, "concrete", CONCRETE)


def _old_wall(mesh: Mesh, ground, at: np.ndarray) -> None:
    """The wall of old concrete on the south side of the pool, with a fence of bamboo on it."""
    way = np.array([AHEAD[1], -AHEAD[0]])
    a, b = at + way * 7.6 + AHEAD * 4.2, at + way * 19.0 + AHEAD * 5.4
    line, length = H.between(mesh, a, b)
    low = float(min(ground(*a), ground(*b)))
    H.block(line, 0.0, length, -0.3, 0.3, low - 2.0, low + 4.4, "concrete", CONCRETE)
    H.block(line, 0.0, length, -0.36, 0.36, low + 4.4, low + 4.6, "concrete", tone("#a19e90"))
    pole = tone("#9a8458")
    H.blocks(line, [(k - 0.03, k + 0.03, -0.03, 0.03, low + 4.5, low + 5.9) for k in np.arange(0.4, length, 1.1)] + [(0.2, length - 0.2, -0.06, -0.02, low + k, low + k + 0.05) for k in (4.9, 5.4, 5.75)], "wood", pole, bottom=True, solid=False)


def amend(features: list[dict]) -> None:
    """Opens the view on the pool, fills it, and puts an outline where the house of the survey has to go: replaces() then takes both away."""
    fall = next((f for f in features if f["type"] == "waterfall" and f["tags"].get("name") == NAME and f["points"]), None)
    if fall is None or any(f["tags"].get("landmark") == KEY for f in features):
        return
    origin = np.asarray(fall["points"], float)[0, :2]
    features += [{"kind": kind, "type": sort, "shape": "area", "tags": {kind: sort, "landmark": KEY}, "points": (origin + ring).round(2).tolist()} for kind, sort, ring in (("landuse", "quarry", np.array(OPEN + OPEN[:1], float)), ("building", "yes", np.array(HOUSE + HOUSE[:1], float)))]
    pool = origin + BRINK + _pool()
    fall["points"] = [(origin + BRINK).round(2).tolist()]  # the coarse heights have the ledge on the wrong side of the road
    fall["tags"] |= {falls.EXACT: str(LEDGE), "height": str(DROP)}
    features.append({"kind": "natural", "type": "water", "shape": "area", "tags": {"natural": "water", "landmark": KEY, water.LEVEL: str(POOL)}, "points": np.vstack([pool, pool[:1]]).round(2).tolist()})


def replaces(feature: dict) -> bool:
    return feature["kind"] == "building" and feature["tags"].get("landmark") == KEY


def build(frame, ground, features) -> Mesh:
    mesh = Mesh()
    o = _origin(frame)
    at = o + BRINK
    rocks(mesh, ground, at)
    edge = _pool() + at
    S.boulders(mesh, ground, [(*(p + AHEAD * 0.3), 0.55 + 0.35 * (k * 7 % 5) / 4) for k, p in enumerate(edge) if (p - at) @ AHEAD > 8], tone("#6c675c"), 5)
    stones = [(13.0, 5.5, 1.3), (14.5, 7.0, 0.9), (17.0, 3.5, 1.0), (18.5, -4.0, 1.4), (16.0, -6.5, 1.1), (21.0, 1.5, 0.8), (20.0, 5.5, 1.2), (23.0, -3.0, 0.9)]
    S.boulders(mesh, ground, [(*(at + AHEAD * x + np.array([-AHEAD[1], AHEAD[0]]) * y), size) for x, y, size in stones], tone("#6c675c"), 12)
    _old_wall(mesh, ground, at)
    _road_bridge(mesh, o, ground)
    _footbridge(mesh, o, ground)
    _lookout(mesh, o, ground)
    return mesh


def trees(frame, features) -> list[dict]:
    m = H.Placed(Mesh(), *_origin(frame), 0.0, 180.0)  # x to the east, y to the north
    bamboo = [(15.5, 10.5), (18.0, 12.5), (20.0, 15.0), (24.0, 14.5), (16.0, 15.0), (28.0, 17.0), (32.0, 19.0), (13.5, 18.5)]
    low = [(17.5, 8.0), (16.0, -9.5), (17.5, -13.5), (21.0, 9.0), (25.0, 10.5), (15.5, -15.0), (22.5, 7.5), (19.0, 6.5), (27.0, 9.0), (31.0, 8.0), (23.5, -10.5), (27.5, -11.5), (31.0, -12.0), (35.0, -11.0), (38.0, -9.0), (34.0, 7.0)]
    tall = [(4.0, -12.0), (5.0, 13.0), (0.5, 8.0), (13.5, -20.0), (3.0, 20.0), (15.0, -27.0), (40.0, 21.0)]
    return H.plants(m, "bamboo", bamboo, 8.0) + H.plants(m, "shrub", low, 1.6) + H.plants(m, "broadleaf", tall, 10.0)
