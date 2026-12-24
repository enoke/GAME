"""寶山第二水庫: the crest and the stone facing of the earth dam, the round spillway with its long chute, and the water intake at the end of a red bridge.

The body of the dam is in the height data; the crest lies about 154 m above the sea. Outlines come from the map, the look of the parts from photos.
"""

from __future__ import annotations

import numpy as np
from shapely.geometry import LineString, Polygon

from ..compose import water
from ..mesh import Mesh
from . import _county_south as S
from . import _hsinchu_parts as H
from ._hsinchu_parts import tone

NAME = "寶山第二水庫"
POSITION = (24.72000, 121.04320)
REACH = 320.0
VIEW = ((24.71780, 121.04290), (24.71905, 121.04370))
SOURCES = [
    H.OSM,
    {"source": "Baoshan Second Dam: 58 m high, 350 m long, earth core, free overflow spillway", "license": "facts only", "credit": "Wikipedia", "url": "https://en.wikipedia.org/wiki/Baoshan_Second_Dam"},
    {"source": "Photos in Category:Baoshan Second Reservoir (looked at only)", "license": "facts only", "credit": "Wikimedia Commons", "url": "https://commons.wikimedia.org/wiki/Category:Baoshan_Second_Reservoir"},
]
# In metres east and north of POSITION
CREST = [(76.0, 261.0), (64.0, 228.0), (37.0, 166.0), (7.0, 95.0), (-68.0, -78.0), (-64.0, -128.0)]
NORTH_END, SOUTH_END = (-63.5, -136.0), (-72.6, -171.0)  # of the road bridge over the spillway
CHUTE = [(-72.0, -157.0), (-250.0, -98.0)]
TOWER, SHORE = (68.7, -89.0), (60.3, -257.5)
FULL = 150.0  # height of the edge over which the full lake runs, from the level ground beside it
CONCRETE, STAINED, RED = tone("#a9a69c"), tone("#8a877d"), tone("#a02a30")
claim = H.Claim()


def _at(frame, point) -> np.ndarray:
    return np.array(frame.to_local(*POSITION), float) + np.asarray(point, float)


def site(frame, ground, features) -> list[dict]:
    claim.set(H.spot(*_at(frame, TOWER)).buffer(13.0))
    rows = []
    for end, back in ((NORTH_END, (0.12, 1.0)), (SOUTH_END, (-0.2, -1.0))):  # solid ground at both ends of the road bridge
        a = _at(frame, end)
        way = np.array(back) / np.hypot(*back)
        side = np.array([way[1], -way[0]]) * 5.0
        rows.append({"ring": [(a + side).tolist(), (a + side + way * 11).tolist(), (a - side + way * 11).tolist(), (a - side).tolist()], "height": 154.4, "fade": 4.0})
    return rows


def amend(features: list[dict]) -> None:
    """The heights were surveyed before the dam held any water."""
    for f in features:
        if f["shape"] == "area" and f["tags"].get("name") == NAME and f["tags"].get("natural") == "water":
            f["tags"][water.LEVEL] = str(FULL - 0.4)


def replaces(feature: dict) -> bool:
    """The water intake, and the service bridge that leads to it."""
    if claim.holds(feature, ("building", "building:part", "man_made")):
        return True
    return feature["kind"] == "highway" and feature["shape"] == "line" and "bridge" in feature["tags"] and claim.shape is not None and min(claim.shape.distance(H.spot(*p[:2])) for p in feature["points"]) < 3.0


def build(frame, ground, features) -> Mesh:
    mesh = Mesh()
    line = LineString(_at(frame, CREST))
    S.crest_walls(mesh, ground, line, 4.7, CONCRETE)
    basin = H.spot(*_at(frame, (-62.0, -157.0))).buffer(24.0)
    band = lambda near, far: line.buffer(far, single_sided=True, cap_style="flat").difference(line.buffer(near, cap_style="flat")).difference(basin)
    S.facing(mesh, ground, band(5.6, 26.0), 118.5, 153.8, tone("#77736a"))
    S.facing(mesh, ground, band(26.0, 78.0), 118.5, 153.8, tone("#b3ac9a"))
    shore = Polygon(_at(frame, [(-40, -158), (72, -190), (95, -250), (-10, -256), (-62, -190)])).difference(basin)
    S.facing(mesh, ground, shore, 122.0, 150.6, tone("#7d786e"))
    _spillway(mesh, frame, ground)
    _intake(mesh, frame, ground)
    return mesh


def _spillway(mesh: Mesh, frame, ground) -> None:
    """A round concrete edge over which the lake runs into a bowl, under the road, and down a chute with walls."""
    m = mesh
    x, y = _at(frame, (-62.0, -157.0))
    heading = 107.0  # the middle of the bowl looks away from the chute
    t = np.radians(np.linspace(-86, 86, 25))
    ring = lambda r: np.c_[x + r * np.sin(np.radians(heading) + t), y + r * np.cos(np.radians(heading) + t)]
    n = len(t)
    low = np.full(n, 141.0)
    H.lane(m, ring(16.4)[::-1], ring(17.4)[::-1], low, np.full(n, FULL), "concrete", CONCRETE)
    H.lane(m, ring(17.4)[::-1], ring(24.0)[::-1], low, np.full(n, FULL - 1.1), "concrete", tone("#8f8c82"))
    steps = [(16.4, FULL - 0.6), (14.5, FULL - 1.6), (12.0, FULL - 2.7), (8.5, FULL - 3.6), (0.0, FULL - 4.2)]
    for (r0, z0), (r1, z1) in zip(steps, steps[1:]):
        p, q = ring(r0), ring(r1)
        k = np.arange(n - 1)
        v = np.concatenate([np.c_[p, np.full(n, z0)], np.c_[q, np.full(n, z1)]])
        faces = np.concatenate([np.c_[k, k + 1, k + 1 + n], np.c_[k, k + 1 + n, k + n]])
        m.add(v, np.concatenate([faces, faces[:, ::-1]]), "concrete", STAINED)
    # Walls at both ends of the bowl carry the road bridge
    a, b = _at(frame, NORTH_END), _at(frame, SOUTH_END)
    way = (b - a) / np.linalg.norm(b - a)
    out = np.array([-way[1], way[0]])
    out = out if out[0] > 0 else -out
    for end, back in ((a, -way), (b, way)):
        at, _ = H.between(m, end - out * 7.0, end + out * 9.0)
        side = 1.0 if at.local(*(end + back))[0, 1] > 0 else -1.0
        H.blocks(at, [(0.0, 16.0, min(0.0, side * 1.2), max(0.0, side * 1.2), 139.0, 154.3)], "concrete", CONCRETE)
        H.blocks(at, [(11.0, 16.0, min(0.0, side * 0.35), max(0.0, side * 0.35), 154.3, 155.3), (0.0, 3.0, min(0.0, side * 0.35), max(0.0, side * 0.35), 154.3, 155.3)], "concrete", CONCRETE)
    # The chute follows the ground
    a, b = _at(frame, CHUTE)
    at, length = H.between(m, a, b)
    s = np.linspace(0, length, 48)
    spots = np.array([at.world(np.c_[s, np.full(len(s), k), np.zeros(len(s))])[:, :2] for k in (-8.0, -4.0, 0.0, 4.0, 8.0)])
    floor = np.array([ground(p[:, 0], p[:, 1]) for p in spots]).max(0) + 0.2
    floor = np.minimum.accumulate(np.minimum(floor, FULL - 4.3))
    H.band(at, s, floor, -10.0, 10.0, -3.0, 0.0, "concrete", tone("#96938a"))
    for y0, y1 in ((-10.9, -10.0), (10.0, 10.9)):
        side = np.array([ground(*at.world([(k, (y0 + y1) / 2 + np.sign(y0) * 1.5, 0)])[0, :2]) for k in s], float)
        wall = np.maximum(floor + 3.0, side + 0.5)
        wall = np.where(s < 6, np.minimum(wall, 150.5), wall)
        H.band(at, s, wall, y0, y1, -9.0, 0.0, "concrete", CONCRETE)


def _intake(mesh: Mesh, frame, ground) -> None:
    """An eight-sided house on a pier that widens upwards, and a girder bridge with light arched rails and lamps."""
    a, b = _at(frame, SHORE), _at(frame, TOWER)
    at, length = H.between(mesh, a, b)
    z = float(ground(*a)) + 0.15
    bed = float(ground(*b)) - 8.0
    wide, end = 2.5, length - 6.6
    H.block(at, -3.0, end, -wide, wide, z - 0.35, z, "asphalt", tone("#8b8a84"), bottom=True)
    H.blocks(at, [(-3.0, end, s * wide - (0.25 if s > 0 else 0.0), s * wide + (0.0 if s > 0 else 0.25), z, z + 0.22) for s in (-1, 1)], "concrete", CONCRETE)
    H.blocks(at, [(0.0, end, s * 1.9 - 0.2, s * 1.9 + 0.2, z - 2.1, z - 0.35) for s in (-1, 1)] + [(0.0, end, s * 1.9 - 0.38, s * 1.9 + 0.38, k, k + 0.12) for s in (-1, 1) for k in (z - 2.1, z - 0.47)], "painted_metal", RED, bottom=True)
    H.blocks(at, [(k - 0.12, k + 0.12, -1.9, 1.9, z - 1.8, z - 0.9) for k in np.arange(6, end, 9.0)], "painted_metal", RED, bottom=True, solid=False)
    for share in (1 / 3, 2 / 3):
        k = end * share
        spot = at.world([(k, 0, 0)])[0]
        low = float(ground(spot[0], spot[1])) - 8.0
        H.block(at, k - 1.3, k + 1.3, -2.9, 2.9, low, z - 2.1, "concrete", tone("#b8b3a6"))
    H.block(at, -4.0, 1.4, -3.2, 3.2, z - 9.0, z - 0.36, "concrete", CONCRETE)
    grey = tone("#8d938f")
    n = 7
    step = (end - 2.0) / n
    for s in (-1, 1):
        y = s * (wide - 0.12)
        H.blocks(at, [(1.0, end, y - 0.025, y + 0.025, z + k, z + k + 0.05) for k in (0.55, 0.85, 1.12)], "painted_metal", grey, bottom=True)
        H.blocks(at, [(k - 0.03, k + 0.03, y - 0.03, y + 0.03, z, z + 1.15) for k in np.arange(1.0, end, 2.0)], "painted_metal", grey, solid=False)
        for i in range(n):
            t = np.linspace(0, 1, 13)
            arc = np.c_[1.0 + step * (i + t), np.full(13, y), z + 1.12 + 1.35 * np.sin(np.pi * t)]
            S.rail(at, arc, 0.035, grey, 4)
            H.blocks(at, [(p[0] - 0.015, p[0] + 0.015, y - 0.015, y + 0.015, z + 1.1, p[2]) for p in arc[1:-1]], "painted_metal", grey, solid=False)
        for i in range(n + 1):
            H.street_lamp(at, 1.0 + step * i if i else 1.4, y, z, 3.1, tone("#4d5351"))
    # The house at the end
    m = H.Placed(mesh, *b, z, 0.0)
    turn = np.pi / 8
    H.Placed(mesh, *b, z, 22.5).lathe((0, 0, 0), [(4.6, bed - z), (4.6, -7.2), (8.3, -1.3), (8.3, 0.0), (0.0, 0.0)], "concrete", tone("#b5b0a3"), segments=8)
    side = 2 * 6.5 * np.tan(turn)
    for k in range(8):
        face = m.side(6.5 * np.sin(k * np.pi / 4), -6.5 * np.cos(k * np.pi / 4), -45.0 * k)
        look = {"reveal": 0.2, "frame": tone("#4c4a47"), "bars": (3, 1)}
        holes = [H.opening(0.0, 0.05, 2.2, 2.6)] if k == 4 else [H.opening(0.0, 1.5, 2.6, 1.0)]
        H.wall(face, (-side / 2, 0.0, side / 2, 3.6), holes, "plaster", tone("#cdbfa9"), **look)
        H.railing(m, [(8.1 * np.sin(q) / np.cos(turn), -8.1 * np.cos(q) / np.cos(turn), 0.0) for q in (k * np.pi / 4 - turn * 0.98, k * np.pi / 4 + turn * 0.98)], 1.05, grey, 1.6, 3) if k != 4 else None
    for r0, r1, low, high, shade in ((0.0, 7.3, 3.6, 3.9, "#6d5e50"), (6.9, 7.7, 3.9, 5.0, "#5c4f44")):
        t = np.arange(8) * np.pi / 4 + turn
        outer = [(r1 / np.cos(turn) * np.sin(q), r1 / np.cos(turn) * np.cos(q)) for q in t]
        inner = [(r0 / np.cos(turn) * np.sin(q), r0 / np.cos(turn) * np.cos(q)) for q in t]
        H.slab(m, Polygon(outer, [inner] if r0 else None).buffer(0), low, high, "stone", tone(shade), bottom=True)
