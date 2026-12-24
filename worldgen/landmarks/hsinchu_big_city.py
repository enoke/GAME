"""The Big City shopping centre: a curved front of metal blades, a wide passage below it, and a round court with terraces and a hanging drum.

Outline, court and drum come from the map. Heights are estimates from photos in which people give the scale;
advertising and the logo of the owner are left out.
"""

from __future__ import annotations

import numpy as np
from shapely.geometry import Polygon
from shapely.geometry.polygon import orient

from ..mesh import Mesh
from . import _hsinchu_parts as H
from ._hsinchu_parts import tone

NAME = "遠東巨城購物中心"
POSITION = (24.80969, 120.97510)
SOURCES = [
    H.OSM,
    {"source": "Wikipedia: Big City (Hsinchu) (opened 2012, retail floors)", "license": "facts only", "credit": "Wikipedia contributors", "url": "https://en.wikipedia.org/wiki/Big_City_(Hsinchu)"},
    {"source": "Photos in Category:Big City shopping mall (Hsinchu) (proportions and colours, looked at only)", "license": "facts only", "credit": "Wikimedia Commons", "url": "https://commons.wikimedia.org/wiki/Category:Big_City_shopping_mall_(Hsinchu)"},
]
MALL, DRUM, GROUNDS = "Big City 巨城購物中心", "球形建築", "新竹巨城 Big City"
TOP, SKIRT = 29.0, 9.6  # roof, upper edge of the entrance zone
FLOORS = (9.6, 13.7, 17.8, 21.9, 26.0)  # terraces around the court
PASSAGE = 34.0
SILVER, GLASS, WHITE, STEEL, BLUE = tone("#b9c1c4"), tone("#5f7a84", 0.5), tone("#dfe2e0"), tone("#8a9194"), tone("#1f63ad")
claim = H.Claim()


def _smooth_run(ring: np.ndarray, start: int, limit: float = 40.0) -> np.ndarray:
    """The part of an outline around one corner that bends only gently."""
    n, ways = len(ring), []
    for step in (-1, 1):
        k, way = start, []
        while len(way) < n:
            a, b, c = ring[(k - step) % n], ring[k % n], ring[(k + step) % n]
            u, v = b - a, c - b
            if way and abs(np.degrees(np.arctan2(u[0] * v[1] - u[1] * v[0], u @ v))) > limit:
                break
            k += step
            way.append(ring[k % n])
        ways.append(way)
    return np.array([*ways[0][::-1], ring[start], *ways[1]])


class Plan:
    """What the map tells: outline, court, drum, and the long curve of the front from west to east."""

    def __init__(self, features):
        found = H.named(features, MALL)
        ring = np.asarray(found["points"], float)[:-1]
        self.outline = Polygon(ring)
        drum = Polygon(H.named(features, DRUM)["points"])
        self.drum, self.radius = np.array(drum.centroid.coords[0]), float(np.sqrt(drum.area / np.pi))
        self.court = Polygon(found["holes"][0]).buffer(0).union(H.spot(*self.drum).buffer(self.radius + 2.0, 32)).buffer(0)
        self.grounds = Polygon(H.named(features, GROUNDS, ("landuse",))["points"]).buffer(0)
        curve = _smooth_run(ring, int(ring[:, 1].argmin()))
        self.front = H.stations(curve if curve[0, 0] < curve[-1, 0] else curve[::-1], 101)
        run = np.gradient(self.front, axis=0)
        self.inward = np.c_[-run[:, 1], run[:, 0]] / np.hypot(*run.T)[:, None]
        # The passage leads from the middle of the front into the court, below the steps that the map shows there
        c = np.array(Polygon(found["holes"][0]).centroid.coords[0])
        away = np.hypot(*(self.front - c).T)
        s = np.r_[0, np.cumsum(np.hypot(*np.diff(self.front, axis=0).T))]
        mid = s[away.argmin()] - 4.0
        self.gap = np.flatnonzero(np.abs(s - mid) < PASSAGE / 2)
        self.passage = Polygon(np.r_[self.at(-1.0)[self.gap], self.at(45.0)[self.gap][::-1]]).buffer(0)

    def at(self, depth: float) -> np.ndarray:
        """Line behind the front, depth metres inside; negative values lie before it."""
        return self.front + self.inward * depth


def _level(ground, plan: Plan) -> float:
    p = np.r_[plan.at(-8.0)[20:80:4], plan.at(-14.0)[20:80:4]]
    return float(np.median(ground(p[:, 0], p[:, 1])))


def site(frame, ground, features) -> list[dict]:
    plan = Plan(features)
    claim.set(plan.outline.buffer(0.5))
    ring = lambda shape: np.array(H.parts(shape)[0].exterior.coords)[:, :2].tolist()
    level = _level(ground, plan)
    return [{"ring": ring(plan.grounds.union(plan.outline.buffer(1.0))), "height": level, "fade": 6.0}, {"ring": ring(plan.court.union(plan.passage).buffer(-1.5)), "height": level - 0.8, "fade": 0.0}]


def replaces(feature: dict) -> bool:
    return feature["tags"].get("name") in (MALL, DRUM) and feature["kind"] == "building" or claim.holds(feature)


def trees(frame, features) -> list[dict]:
    plan = Plan(features)
    spots = [plan.at(d)[i] for i, d in ((60, -7.0), (62, -9.5), (65, -7.5), (67, -9.0), (12, -9.0), (16, -9.0))]
    return [{"species": "royal_palm", "x": float(x), "y": float(y), "height": 11.0} for x, y in spots]


# --- parts -----------------------------------------------------------------------------------------------------

def _front(m: Mesh, plan: Plan, z: float) -> None:
    """Glass behind blades of metal, a plain rim on top, the blue lintel and shop windows below."""
    left, right = slice(0, plan.gap[0] + 1), slice(plan.gap[-1], 101)
    H.lane(m, plan.at(1.6), plan.at(0.9), z + SKIRT, z + 25.0, "glass", GLASS, bottom=False)
    for low in np.arange(SKIRT + 0.3, 24.9, 0.92):
        wide = 0.9 if low % 4.1 > 0.92 else 0.55  # a deeper joint at every floor
        H.lane(m, plan.at(0.8), plan.at(0.32 if wide > 0.6 else 0.5), z + low, z + low + (0.55 if wide > 0.6 else 0.25), "painted_metal", SILVER, solid=False)
    H.lane(m, plan.at(1.2), plan.at(0.35), z + 25.0, z + TOP + 1.0, "painted_metal", tone("#cdd1d1"))
    for low in (26.3, 27.7, 29.0):
        H.lane(m, plan.at(0.4), plan.at(0.33), z + low, z + low + 0.06, "painted_metal", STEEL, solid=False)
    for i in range(0, 101, 4):  # posts between the blades
        at, _ = H.between(m, plan.front[i], plan.at(5.0)[i])
        H.block(at, 0.42, 0.95, -0.09, 0.09, z + SKIRT, z + 25.0, "painted_metal", STEEL, solid=False)
    lintel = slice(max(plan.gap[0] - 2, 0), plan.gap[-1] + 9)
    H.lane(m, plan.at(1.6)[lintel], plan.at(-0.5)[lintel], z + 7.6, z + SKIRT + 0.6, "painted_metal", BLUE)
    for part in (left, right):
        H.lane(m, plan.at(4.2)[part], plan.at(3.0)[part], z - 1.0, z + 7.6, "glass", tone("#4c5a5e", 0.6), bottom=False)
        H.lane(m, plan.at(3.2)[part], plan.at(1.5)[part], z + 7.4, z + 7.6, "painted_metal", WHITE, bottom=True)
        H.lane(m, plan.at(2.96)[part], plan.at(2.86)[part], z + 3.9, z + 4.7, "painted_metal", tone("#3a3f42"), solid=False)
        H.lane(m, plan.at(1.6)[part], plan.at(0.3)[part], z + 7.4, z + SKIRT + 0.3, "painted_metal", tone("#a9b0b2"))
        H.lane(m, plan.at(2.0)[part], plan.at(1.8)[part], z + 7.25, z + 7.38, "lamp", tone("#fff1d8", 0.8), solid=False)
        H.lane(m, plan.at(5.0)[part], plan.at(0.0)[part], z - 1.0, z + 0.03, "stone", tone("#9a9690"), bottom=False)
    for i in range(0, 101, 5):
        if i not in range(plan.gap[0] + 1, plan.gap[-1]):
            p = plan.at(1.9)[i]
            m.lathe((*p, z - 1.0), [(0.42, 0), (0.42, 8.5)], "concrete", tone("#c5c4be"), segments=12)
    p, q = plan.front[plan.gap[0] + 4], plan.front[plan.gap[-1] - 1]
    at, length = H.between(m, q, p)
    H.sign(H.Placed(at, 0, 0, 0, 180.0), "巨城購物中心", length / 2, -2.2, z + 13.4, 3.1, tone("#b8242c"), "hei", depth=0.5)


def _shops(m: Mesh, plan: Plan, ring: np.ndarray, z: float) -> None:
    """Two storeys of shop windows on those walls that look at the court or the passage. They lie to the right of the ring."""
    inside, since = plan.court.union(plan.passage).buffer(0.3), 9.0
    for a, b in zip(ring, ring[1:]):
        if not inside.contains(H.spot(*(a + b) / 2)) or np.hypot(*(b - a)) < 0.05:
            continue
        at, length = H.between(m, a, b)
        for low, high in ((0.0, 4.0), (4.8, 8.6)):
            H.block(at, 0.0, length, -0.08, 0.0, z + low, z + high, "glass", tone("#4c5a5e", 0.6), solid=False)
        H.block(at, 0.0, length, -0.16, 0.0, z + 4.0, z + 4.8, "painted_metal", tone("#3a3f42"), bottom=True, solid=False)
        H.block(at, 0.0, length, -0.13, 0.0, z + 3.86, z + 3.94, "lamp", tone("#fff1d8", 0.8), bottom=True, solid=False)
        for x in np.arange(max(0.0, 3.0 - since), length, 3.0):
            H.block(at, x - 0.05, x + 0.05, -0.14, 0.0, z, z + 8.6, "painted_metal", STEEL, solid=False)
            since = -x
        since += length


def _inside(m: Mesh, plan: Plan, z: float) -> None:
    """The body of the building, its walls around the court with terraces, and the ceiling of the passage."""
    before = lambda depth: Polygon(np.r_[plan.at(-2.0), plan.at(depth)[::-1]]).buffer(0)
    body = plan.outline.buffer(-0.05).difference(before(1.3)).difference(plan.court)
    for part in H.parts(body.difference(plan.passage).difference(before(4.0))):
        m.prism(part.exterior.coords, z - 1.5, z + SKIRT, "facade", tone("#c3c2bb"), holes=[r.coords for r in part.interiors])
        for ring in (orient(part).exterior, *orient(part).interiors):
            _shops(m, plan, np.array(ring.coords)[:, :2], z)
    whole = max(H.parts(body), key=lambda g: g.area)
    m.prism(whole.exterior.coords, z + SKIRT - 0.05, z + TOP, "office", tone("#c9c9c3"), top="concrete", top_colour=tone("#8f8f8a"), bottom=True, holes=[r.coords for r in whole.interiors])
    # Terraces step back a little on every floor
    ring = plan.court
    for k, level in enumerate(FLOORS):
        keep = ring.difference(ring.buffer(-2.6 + 0.3 * k)).difference(H.spot(*plan.drum).buffer(plan.radius + 1.2, 32))
        H.slab(m, keep, z + level - 0.5, z + level, "painted_metal", WHITE, bottom=True)
        H.slab(m, ring.buffer(-2.5 + 0.3 * k).difference(ring.buffer(-2.56 + 0.3 * k)).intersection(keep.buffer(0.1)), z + level, z + level + 1.05, "glass", tone("#b9cdcc"), solid=False)
        H.slab(m, ring.buffer(-0.02).difference(ring.buffer(-0.1)).difference(H.spot(*plan.drum).buffer(plan.radius + 1.0, 32)), z + level + 3.1, z + level + 3.35, "lamp", tone("#fff1d8", 0.55), bottom=True, solid=False)
    # Struts and a ring on the roof, open to the sky
    edge = ring.buffer(1.5)
    line = np.array(edge.exterior.segmentize(6.0).coords)[:-1, :2]
    for i, p in enumerate(line):
        q = line[(i + 1) % len(line)]
        m.lathe((*p, z + TOP), [(0.22, 0), (0.18, 2.4)], "painted_metal", WHITE, segments=8)
        for s in (0.3, 0.7):
            m.beam((*p, z + TOP + 2.0), (*(p + (q - p) * s), z + TOP + 4.0), 0.12, 0.12, "painted_metal", WHITE, solid=False)
        m.beam((*p, z + TOP + 4.0), (*q, z + TOP + 4.0), 0.28, 0.28, "painted_metal", WHITE, solid=False)
    # Floor of court and passage: dark and light bands
    floor = plan.court.union(plan.passage)
    H.slab(m, floor, z - 1.4, z + 0.05, "stone", tone("#a39a90"))
    c = np.array(plan.court.centroid.coords[0])
    u = plan.inward[plan.gap[len(plan.gap) // 2]]
    n = np.array([-u[1], u[0]])
    for k in np.arange(-24, 25, 8.0):
        strip = Polygon([c + n * (k - 0.9) - u * 70, c + n * (k + 0.9) - u * 70, c + n * (k + 0.9) + u * 40, c + n * (k - 0.9) + u * 40]).intersection(floor.buffer(-0.2))
        H.flat(m, strip, z + 0.06, "stone", tone("#6f6862"))
    # Columns and lights of the passage
    a, b = plan.gap[0], plan.gap[-1]
    for i in np.linspace(a + 1, b - 1, 4).round().astype(int):
        for d in (2.2, 14.0, 26.0):
            p = plan.at(d)[i]
            if not plan.court.buffer(1.5).contains(H.spot(*p)):
                m.lathe((*p, z - 1.0), [(0.62, 0), (0.62, SKIRT + 1.0)], "concrete", tone("#d3d2cc"), segments=16)
    for d in np.arange(4.0, 34.0, 5.0):
        line = plan.at(d)[a + 1:b]
        if len(line) > 1 and not plan.court.contains(H.spot(*line[len(line) // 2])):
            H.lane(m, line + plan.inward[a + 1:b] * 0.25, line, z + SKIRT - 0.2, z + SKIRT - 0.08, "lamp", tone("#fff1d8", 0.8), solid=False)


def _lift_tower(m: Mesh, plan: Plan, z: float) -> None:
    """The pale round tower at the back of the court, with the glass porch at its foot."""
    c = np.array(plan.court.centroid.coords[0])
    away = np.array(plan.court.exterior.segmentize(1.0).coords)[:, :2]
    look = plan.inward[plan.gap[len(plan.gap) // 2]]
    turn = np.array([look[0] * 0.90 + look[1] * 0.43, look[1] * 0.90 - look[0] * 0.43])  # a little to the right of the way in
    p = away[np.argmax((away - c) @ turn)] - turn * 1.6
    m.lathe((*p, z - 1.0), [(4.4, 0), (4.4, TOP + 4.0), (4.1, TOP + 4.4), (0.0, TOP + 4.4)], "painted_metal", tone("#c9c3b4"), segments=28)
    for level in np.arange(4.0, TOP + 2, 2.0):
        m.lathe((*p, z + level), [(4.42, 0), (4.42, 0.06)], "painted_metal", STEEL, segments=28, solid=False)
    heading = float(np.degrees(np.arctan2(*-turn)) % 360)
    at = H.Placed(m, *(p - turn * 4.0), z, heading)
    H.wall(at, (-8.0, 0.0, 8.0, 4.2), [H.opening(0, 0.05, 5.0, 3.0)], "glass", tone("#5c7a78", 0.6), y=-5.0, reveal=0.1, bars=(6, 2), frame=STEEL)
    H.blocks(at, [(x - 0.08, x + 0.08, -5.1, -4.9, 0.0, 4.3) for x in np.linspace(-8, 8, 9)], "painted_metal", STEEL)
    at.quad((-9.5, -7.5, 4.1), (9.5, -7.5, 4.1), (8.0, 0.0, 6.0), (-8.0, 0.0, 6.0), "glass", tone("#6f8f8c", 0.7))
    at.quad((-8.0, 0.0, 5.92), (8.0, 0.0, 5.92), (9.5, -7.5, 4.02), (-9.5, -7.5, 4.02), "painted_metal", STEEL)
    for s in (-1, 1):
        H.block(at, *sorted((s * 8.0, s * 8.1)), -5.0, 0.0, 0.0, 4.3, "glass", tone("#5c7a78", 0.6))


def _hanging_drum(m: Mesh, plan: Plan, z: float) -> None:
    """The round restaurant that widens upwards on leaning columns: dark rings below, blue-green panels above, a wide rim."""
    x, y = plan.drum
    r, teal = plan.radius, tone("#2d6a78", 0.8)
    m.lathe((x, y, z), [(0.0, 9.0), (r * 0.56, 9.0), (r * 0.62, 10.0), (r * 0.74, 19.0), (r * 0.80, 20.2)], "glass", tone("#2b3a40", 0.7), segments=36)
    m.lathe((x, y, z), [(r * 0.80, 20.0), (r * 0.84, 20.2), (r * 0.98, 27.6), (r * 0.98, 28.2), (0.0, 28.6)], "painted_metal", teal, segments=36)
    for level in np.arange(10.4, 20.0, 1.55):
        a = r * (0.63 + 0.0135 * (level - 10.0)) + 0.1
        m.lathe((x, y, z + level), [(a, 0.0), (a + 0.95, 0.05), (a + 0.95, 0.42), (a, 0.5)], "painted_metal", tone("#4a565b"), segments=36)
    for level in (22.4, 24.6):
        a = r * (0.84 + 0.0189 * (level - 20.2)) + 0.05
        m.lathe((x, y, z + level), [(a, 0.0), (a + 0.04, 0.03), (a, 0.08)], "painted_metal", tone("#1f4a55"), segments=36, solid=False)
    m.lathe((x, y, z + 28.6), [(r * 1.16, 0.0), (r * 1.28, 0.1), (r * 1.28, 0.75), (r * 1.16, 0.85), (r * 1.16, 0.0)], "painted_metal", tone("#33434a"), segments=40)
    for t in np.linspace(0, 2 * np.pi, 16, endpoint=False):
        d = np.array([np.cos(t), np.sin(t)])
        m.beam((*(plan.drum + d * r * 0.96), z + 28.0), (*(plan.drum + d * r * 1.2), z + 28.9), 0.2, 0.25, "painted_metal", STEEL, solid=False)
    for t in np.linspace(0, 2 * np.pi, 7, endpoint=False):
        d, e = np.array([np.cos(t), np.sin(t)]), np.array([np.cos(t + 0.45), np.sin(t + 0.45)])
        for a, b in ((d, e), (e, d)):
            m.beam((*(plan.drum + a * r * 0.42), z - 0.8), (*(plan.drum + b * r * 0.60), z + 9.6), 0.55, 0.55, "painted_metal", STEEL)
    # A glazed tube leads over from the upper floor of the front part
    start = plan.at(30.0)[max(plan.gap[0] - 6, 0)]
    end = plan.drum + (start - plan.drum) / np.hypot(*(start - plan.drum)) * r * 0.6
    if np.hypot(*(end - start)) > 4:
        at, length = H.between(m, start, end)
        t = np.linspace(0, np.pi * 2, 13)
        for a, b in zip(t, t[1:]):
            p, q = (2.1 * np.cos(a), 12.2 + 2.1 * np.sin(a)), (2.1 * np.cos(b), 12.2 + 2.1 * np.sin(b))
            at.quad((0, p[0], z + p[1]), (length, p[0], z + p[1]), (length, q[0], z + q[1]), (0, q[0], z + q[1]), "glass", tone("#a9c0bd", 0.8), solid=False)
        for x0 in np.arange(0.0, length, 2.2):
            for a, b in zip(t, t[1:]):
                at.beam((x0, 2.14 * np.cos(a), z + 12.2 + 2.14 * np.sin(a)), (x0, 2.14 * np.cos(b), z + 12.2 + 2.14 * np.sin(b)), 0.12, 0.12, "painted_metal", STEEL, solid=False)


def _outside(m: Mesh, plan: Plan, z: float) -> None:
    # The annex in the east rises above the front and carries a curved frame
    corner = plan.front[-1]
    at, _ = H.between(m, corner, corner + plan.inward[-1] * 10)
    H.block(at, 1.0, 16.0, -9.0, 9.0, z + TOP, z + TOP + 6.5, "painted_metal", tone("#d5d2c8"))
    H.block(at, 1.4, 15.6, -9.08, 9.08, z + TOP + 1.2, z + TOP + 2.4, "glass", GLASS, solid=False)
    # White wings over the way from the street corner to the doors
    a = plan.gap[0]
    mid = plan.at(-15.0)[max(a - 6, 0)]
    along = plan.front[max(a - 1, 0)] - plan.front[max(a - 11, 0)]
    at, _ = H.between(m, mid, mid + along)
    x = np.linspace(-19.0, 19.0, 13)
    for k in range(3):
        y0 = -9.0 + 6.4 * k
        t = np.linspace(0, 1, 9)
        rise = lambda q, s: z + 4.6 + 1.6 * np.sin(np.pi * s) + 2.2 * ((q + 19.0) / 38.0) ** 2
        for p, q in zip(x, x[1:]):
            for s0, s1 in zip(t, t[1:]):
                v = [(p, y0 + 6.2 * s0, rise(p, s0)), (q, y0 + 6.2 * s0, rise(q, s0)), (q, y0 + 6.2 * s1, rise(q, s1)), (p, y0 + 6.2 * s1, rise(p, s1))]
                at.quad(*v, "painted_metal", WHITE, solid=False)
                at.quad(*v[::-1], "painted_metal", tone("#c9cdcb"), solid=False)
        for p in x[1::3]:
            for y in (y0, y0 + 6.2):
                at.beam((p, y, z - 0.3), (p, y, rise(p, 0.0)), 0.18, 0.18, "painted_metal", WHITE)
            at.beam((p, y0, rise(p, 0.0)), (p, y0 + 6.2, rise(p, 0.0)), 0.1, 0.14, "painted_metal", WHITE, solid=False)
    # Paving of the forecourt
    court = plan.grounds.difference(plan.outline.buffer(0.02)).intersection(Polygon(np.r_[plan.at(-34.0), plan.at(1.0)[::-1]]).buffer(0))
    H.flat(m, court, z + 0.05, "stone", tone("#aaa7a0"))


def build(frame, ground, features) -> Mesh:
    mesh, plan = Mesh(), Plan(features)
    z = _level(ground, plan)
    _front(mesh, plan, z)
    _inside(mesh, plan, z)
    _lift_tower(mesh, plan, z)
    _hanging_drum(mesh, plan, z)
    _outside(mesh, plan, z)
    return mesh
