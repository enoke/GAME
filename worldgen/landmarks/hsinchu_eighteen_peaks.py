"""The way up into the hill park of the Eighteen Peaks from the car park on Bo'ai Street: a name stone, the round Lion Pavilion and the long stairs in the wood.

The line of the stairs and the pavilion's outline come from the map, the timber railings and the light edges of
the steps from a photo. The name stone and the look of the pavilion are assumptions.
"""

from __future__ import annotations

import numpy as np
from shapely.geometry import LineString

from ..mesh import Mesh
from . import _hsinchu_parts as H
from ._hsinchu_parts import tone

NAME = "十八尖山公園"
POSITION = (24.79513, 120.98668)
SOURCES = [
    H.OSM,
    {"source": "Photos in Category:Eighteen Peaks Mountain (stairs and railings, looked at only)", "license": "facts only", "credit": "Wikimedia Commons", "url": "https://commons.wikimedia.org/wiki/Category:Eighteen_Peaks_Mountain"},
]
PAVILION = "獅子亭"
TIMBER, STEP, EDGE = tone("#7a4f36"), tone("#8b7f72"), tone("#d6d2c4")
WIDTH, TREAD = 2.3, 0.38
claim = H.Claim()


def _plan(frame, features) -> tuple[np.ndarray, np.ndarray, float]:
    """The line of the stairs from the car park upwards, the middle of the pavilion and its radius."""
    here = np.array(frame.to_local(*POSITION))
    ways = [np.asarray(f["points"], float) for f in features if f["kind"] == "highway" and f["type"] == "steps" and f["shape"] == "line"]
    way = max((w for w in ways if np.hypot(*(w - here).T).min() < 40), key=lambda w: LineString(w).length)
    if np.hypot(*(way[0] - here)) > np.hypot(*(way[-1] - here)):
        way = way[::-1]
    ring = np.asarray(H.named(features, PAVILION, near=here, reach=80)["points"], float)
    return way, ring.mean(0), float(np.hypot(*(ring - ring.mean(0)).T).mean())


def site(frame, ground, features) -> list[dict]:
    _, middle, radius = _plan(frame, features)
    ring = [(middle[0] + (radius + 0.5) * np.cos(a), middle[1] + (radius + 0.5) * np.sin(a)) for a in np.linspace(0, 2 * np.pi, 20, endpoint=False)]
    claim.set(ring)
    return [H.level(ground, ring, 3.0)]


replaces = claim.holds


def _stairs(m: Mesh, ground, way: np.ndarray, clear, floor: float) -> float:
    """Treads that follow the slope in steps of 15 cm, light at their front edge, between railings of round timber.

    The stairs lead through the pavilion, where clear() is true. Returns the height that its floor needs to meet them.
    """
    length = LineString(way).length
    p = H.stations(way, int(length / TREAD) + 1)
    run = np.gradient(p, axis=0)
    run /= np.hypot(*run.T)[:, None]
    side = np.c_[-run[:, 1], run[:, 0]] * WIDTH / 2
    left, right = p + side, p - side
    lie = np.max([ground(*q.T) for q in (left, p, right)], axis=0)
    lie = np.convolve(np.pad(lie, 3, mode="edge"), np.ones(7) / 7, "valid")
    inside = np.array([clear(q) for q in p])
    high = np.where(inside, floor, np.ceil(lie / 0.15) * 0.15 + 0.06)
    for _ in range(2):  # no step over 30 cm: lower treads rise towards higher ones, and so does the floor of the pavilion
        for order in (range(1, len(high)), range(len(high) - 2, -1, -1)):
            for i in order:
                high[i] = max(high[i], high[i - (1 if order.step > 0 else -1)] - 0.30)
        high[inside] = high[inside].max()
    low = np.min([ground(*q.T) for q in (left, right)], axis=0) - 0.6
    for i in range(len(p) - 1):
        if inside[i]:
            continue
        m.prism([right[i], right[i + 1], left[i + 1], left[i]], min(low[i], low[i + 1]), high[i], "stone", STEP)
        up = i > 0 and high[i] > high[i - 1] + 0.01
        if up:
            a, b, c, d = right[i], left[i], left[i] + run[i] * 0.09, right[i] + run[i] * 0.09
            m.quad((*a, high[i] + 0.008), (*d, high[i] + 0.008), (*c, high[i] + 0.008), (*b, high[i] + 0.008), "stone", EDGE, solid=False)
    k = np.arange(0, len(p) - 1, 5)
    for edge, out in ((left, side), (right, -side)):
        q = edge + out / (WIDTH / 2) * 0.12
        posts = [i for i in k if not inside[i]]
        for i in posts:
            z = high[i]
            m.beam((*q[i], z - 0.7), (*q[i], z + 1.05), 0.15, 0.15, "wood", TIMBER)
            m.beam((*q[i], z + 1.05), (*q[i], z + 1.13), 0.20, 0.20, "wood", tone("#8d6146"))
        for i, j in zip(posts, posts[1:]):
            if j - i == 5:
                for h, t in ((0.92, 0.13), (0.55, 0.10), (0.25, 0.08)):
                    m.beam((*q[i], high[i] + h), (*q[j], high[j] + h), 0.06, t, "wood", TIMBER, solid=h > 0.9)
    return float(high[inside].max())


def _ways_out(features, middle: np.ndarray, radius: float) -> list[float]:
    """Directions in which the paths of the map leave the pavilion, as angles."""
    rim, found = H.spot(*middle).buffer(radius).exterior, []
    for f in features:
        if f["kind"] == "highway" and f["shape"] == "line" and np.hypot(*(np.asarray(f["points"], float) - middle).T).min() < 60:
            cut = LineString(f["points"]).intersection(rim)
            found += [float(np.arctan2(g.y - middle[1], g.x - middle[0])) for g in getattr(cut, "geoms", [cut]) if g.geom_type == "Point"]
    return found


def _pavilion(mesh: Mesh, x: float, y: float, z: float, radius: float, ways: list[float]) -> None:
    """Eight posts around a round floor, a low cone of tiles, benches between the posts where no path leads out."""
    m = H.Placed(mesh, x, y, z, 180.0)
    r = radius - 0.5
    m.lathe((0, 0, 0), [(radius, -2.0), (radius, 0.0), (0.0, 0.0)], "stone", H.GRANITE, segments=24)
    turn = ways[0] + np.pi / 8 if ways else 0.0  # the first path leads out in the middle between two posts
    for k in range(8):
        a = turn + k * np.pi / 4
        H.column(m, r * np.cos(a), r * np.sin(a), 0.0, 3.0, 0.15, "painted_metal", tone("#9c3428"))
        b = a + np.pi / 4
        if all(np.cos(a + np.pi / 8 - w) < np.cos(0.62) for w in ways):
            m.beam((r * np.cos(a), r * np.sin(a), 0.52), (r * np.cos(b), r * np.sin(b), 0.52), 0.4, 0.09, "stone", H.PALE)
    m.lathe((0, 0, 2.95), [(r + 0.15, 0.0), (r + 0.15, 0.3), (r - 0.2, 0.3), (r - 0.2, 0.0)], "concrete", tone("#c9c2b2"), segments=24)
    m.lathe((0, 0, 3.2), [(radius + 0.5, 0.0), (radius + 0.5, 0.14), (radius * 0.55, 1.0), (0.25, 1.9), (0.3, 2.1), (0.0, 2.5)], "roof_tiles", tone("#b06a3c", 0.7), segments=24)
    m.lathe((0, 0, 3.2), [(radius + 0.5, 0.0), (0.0, 0.0)], "plaster", H.PALE, segments=24)


def build(frame, ground, features) -> Mesh:
    mesh = Mesh()
    way, middle, radius = _plan(frame, features)
    floor = float(ground(np.array([middle[0]]), np.array([middle[1]]))[0]) + 0.12
    floor = _stairs(mesh, ground, way, lambda p: np.hypot(*(p - middle)) < radius + 0.1, floor)
    _pavilion(mesh, *middle, floor, radius, _ways_out(features, middle, radius))
    # A rough stone with the name of the park where the stairs leave the car park
    u = (way[1] - way[0]) / np.hypot(*(way[1] - way[0]))
    x, y = way[0] + u * 1.0 + np.array([-u[1], u[0]]) * 3.0
    z = float(ground(np.array([x]), np.array([y]))[0])
    heading = float(np.degrees(np.arctan2(-u[0], -u[1])) % 360)
    m = H.Placed(mesh, x, y, z, heading)
    m.prism([(-0.55, -0.25), (0.6, -0.22), (0.5, 0.3), (-0.45, 0.32)], -0.6, 2.1, "stone", tone("#8f8f8a"))
    H.sign(m, "十八尖山", 0.02, -0.255, 1.75, 0.38, tone("#9c2a20"), vertical=True)
    for s in H.stations(way, 9)[1:]:
        q = s + np.array([-u[1], u[0]]) * (WIDTH / 2 + 0.7)
        H.street_lamp(mesh, *q, float(ground(np.array([q[0]]), np.array([q[1]]))[0]), 3.4)
    return mesh
