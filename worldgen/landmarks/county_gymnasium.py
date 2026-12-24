"""The sports park of Hsinchu County: an arena of grey metal under a roof like a bent leaf, a swimming hall of the same kind beside it, the stadium, and the raised deck that joins them."""

from __future__ import annotations

import numpy as np
from shapely.geometry import LineString, Point, Polygon
from shapely.geometry.polygon import orient
from shapely.ops import nearest_points, unary_union

from ..mesh import Mesh
from . import _county_north as N
from . import _hsinchu_parts as H
from ._hsinchu_parts import tone

NAME = "新竹縣立體育館"
POSITION = (24.82080, 121.01950)
REACH = 420.0
VIEW = ((24.82100, 121.01985), (24.82040, 121.02012))
SOURCES = [
    H.OSM,
    {"source": "新竹縣立體育館：約 8,000 席，2005 年啟用", "license": "CC BY-SA 4.0", "credit": "Wikipedia contributors", "url": "https://zh.wikipedia.org/wiki/新竹縣立體育館"},
    N.photos("Hsinchu County Stadium", "arena, swimming hall and stands; heights are estimated from these photos"),
]
KEY = "county_gymnasium"
ARENA, POOL, STADIUM, DECK = "新竹縣立體育館", "新竹縣立游泳館", "新竹縣立體育場", "新竹縣體育場二樓平台"
RISE = 5.0  # height of the deck above the ground
LIGHT, SLATE, STEEL = tone("#a3a9ae"), tone("#5b626c"), tone("#c9cdce")
SEAT, GLASS = tone("#c23a34"), (0.030, 0.040, 0.050)
replaces = N.marked(KEY)


def amend(features: list[dict]) -> None:
    for f in features:
        if f["kind"] == "building" and f["shape"] == "area" and f["tags"].get("name") in (ARENA, POOL, STADIUM, DECK):
            f["tags"]["landmark"] = KEY


def _read(features) -> dict:
    return {name: N.shape_of(N.find(features, name)) for name in (ARENA, POOL, STADIUM, DECK)}


def site(frame, ground, features) -> list[dict]:
    shapes = _read(features)
    return [H.level(ground, np.array(shapes[name].exterior.coords), 10.0) for name in (ARENA, POOL)]


def _roof(shape: Polygon, direction: float, top: float, long: float, across: float, shift: float = 0.0):
    """Height of a roof that falls away from its middle, by long at the ends of the direction and by across at its sides."""
    c = shape.centroid
    u = np.array([np.sin(np.radians(direction)), np.cos(np.radians(direction))])
    ring = np.asarray(shape.exterior.coords)[:, :2] - (c.x, c.y)
    a, b = np.abs(ring @ u).max(), np.abs(ring @ [-u[1], u[0]]).max()

    def height(x, y):
        s, t = ((np.asarray(x) - c.x) * u[0] + (np.asarray(y) - c.y) * u[1]) / a, ((np.asarray(y) - c.y) * u[0] - (np.asarray(x) - c.x) * u[1]) / b
        return top - long * np.abs(s - shift) ** 1.7 / (1 + abs(shift)) ** 1.7 - across * t * t

    return height


def _hall(mesh: Mesh, shape: Polygon, floor: float, low: float, height, deck: float) -> np.ndarray:
    """Walls in bands that follow the curved edge of the roof: light metal above, a dark arch, glass and metal in the middle, slate at the corners."""
    ring = np.asarray(orient(shape).exterior.segmentize(3.0).coords)[:, :2]
    top = height(ring[:, 0], ring[:, 1])
    low_edge = top - 4.2 - 0.16 * (top - top.min())
    dark = low_edge - 1.7
    at = lambda z: np.c_[ring, z]
    N.wall_between(mesh, at(np.full(len(ring), low - 1.0)), at(np.full(len(ring), deck)), "concrete", tone("#6d7177"))
    N.wall_between(mesh, at(np.full(len(ring), deck)), at(dark), "painted_metal", LIGHT)
    n = _outward(ring)
    N.wall_between(mesh, at(dark) + np.c_[n * 0.15, np.zeros(len(n))], at(low_edge) + np.c_[n * 0.15, np.zeros(len(n))], "painted_metal", SLATE)
    N.wall_between(mesh, at(low_edge) + np.c_[n * 0.5, np.zeros(len(n))], at(top) + np.c_[n * 1.1, np.zeros(len(n))], "painted_metal", LIGHT)
    N.wall_between(mesh, (at(low_edge) + np.c_[n * 0.5, np.zeros(len(n))])[::-1], (at(low_edge))[::-1], "painted_metal", SLATE, solid=False)
    # Bands of glass where the wall is high enough
    for k, z in enumerate((deck + 0.2, deck + 4.6, deck + 8.4)):
        tall = 3.0 if k == 0 else 1.9
        on = dark > z + tall + 0.6
        for a, b in _runs(on):
            if b - a > 2:
                p = ring[a:b] + n[a:b] * 0.06
                N.wall_between(mesh, np.c_[p, np.full(b - a, z)], np.c_[p, np.full(b - a, z + tall)], "glass", GLASS, solid=False)
                N.bars(mesh, np.c_[p, np.full(b - a, z)], np.c_[p, np.full(b - a, z + tall)], 0.12, 0.16, "painted_metal", STEEL, solid=False)
    # Joints between the metal sheets
    for step in (2.1,):
        z = low_edge + step
        N.bars(mesh, (at(z) + np.c_[n * 0.83, np.zeros(len(n))])[:-1], (at(z) + np.c_[n * 0.83, np.zeros(len(n))])[1:], 0.05, 0.05, "painted_metal", SLATE, solid=False)
    roof = Polygon(ring + n * 1.1).buffer(0)
    N.dome(mesh, roof, lambda x, y: height(x, y) + 0.05, "roof_metal", tone("#9aa1a5"), 5.0, 0.5, STEEL)
    return np.c_[ring, top]


def _outward(ring: np.ndarray) -> np.ndarray:
    """Outward direction at every point of a closed line that runs counter-clockwise."""
    p = ring[:-1]
    run = np.roll(p, -1, 0) - np.roll(p, 1, 0)
    n = np.c_[run[:, 1], -run[:, 0]] / np.hypot(*run.T)[:, None]
    return np.r_[n, n[:1]]


def _runs(on: np.ndarray) -> list[tuple[int, int]]:
    edge = np.flatnonzero(np.diff(np.r_[0, on.astype(int), 0]))
    return list(zip(edge[::2], edge[1::2]))


def _name(mesh: Mesh, ring: np.ndarray, words: str, towards: float, size: float, colour, low: float, span: float) -> None:
    """Letters along a curved wall on the side that looks to a compass direction, each at its own height."""
    n = _outward(ring[:, :2])
    aim = np.array([np.sin(np.radians(towards)), np.cos(np.radians(towards))])
    line = LineString(ring[:, :2])
    c = ring[:, :2].mean(0)
    middle = line.project(nearest_points(line, Point(c + aim * 200))[0])
    for i, letter in enumerate(words):
        d = middle + (i - (len(words) - 1) / 2) * span
        p = np.array(line.interpolate(d % line.length).coords[0])
        k = int(np.hypot(*(ring[:, :2] - p).T).argmin())
        at = H.Placed(mesh, *(p + n[k] * 1.15), 0.0, float(np.degrees(np.arctan2(*n[k]))))
        H.sign(at, letter, 0.0, 0.0, ring[k, 2] - low, size, colour, "hei", depth=0.18)


def _deck(mesh: Mesh, ground, shape: Polygon, holes, floor: float) -> None:
    """The raised walk: a slab on round columns with a parapet, and stairs down to the park."""
    top = floor + RISE
    H.slab(mesh, shape, top - 0.9, top, "concrete", tone("#8d8f90"), top="stone", top_colour=tone("#a89f92"), bottom=True)
    x0, y0, x1, y1 = shape.bounds
    inner = shape.buffer(-2.2)
    for x in np.arange(x0 + 3, x1, 11.0):
        for y in np.arange(y0 + 3, y1, 11.0):
            if inner.contains(Point(x, y)):
                low = float(ground(x, y))
                if low < top - 1.5:
                    mesh.lathe((x, y, low - 0.8), [(0.38, 0), (0.38, top - low)], "concrete", tone("#9a9a96"), segments=10)
    steps = [_stairs(mesh, ground, shape, spot, top) for spot in _GATES + shape.centroid.coords[0]]
    gaps = unary_union([s for s in steps if s is not None])
    for line in (shape.exterior, *shape.interiors):
        if line is not shape.exterior and any(Polygon(line).buffer(3).covers(h.centroid) for h in holes):
            continue  # the arena and the swimming hall close these openings
        rest = line.difference(gaps)
        for part in getattr(rest, "geoms", [rest]):
            p = np.asarray(part.segmentize(4.0).coords)[:, :2]
            N.bars(mesh, np.c_[p[:-1], np.full(len(p) - 1, top + 0.35)], np.c_[p[1:], np.full(len(p) - 1, top + 0.35)], 0.22, 0.75, "concrete", SLATE)
            N.bars(mesh, np.c_[p[:-1], np.full(len(p) - 1, top + 1.05)], np.c_[p[1:], np.full(len(p) - 1, top + 1.05)], 0.08, 0.08, "painted_metal", STEEL, solid=False)
            N.bars(mesh, np.c_[p, np.full(len(p), top + 0.7)], np.c_[p, np.full(len(p), top + 1.05)], 0.05, 0.05, "painted_metal", STEEL, solid=False)


_GATES = np.array([(-60.0, 230.0), (140.0, 60.0), (232.0, -110.0), (60.0, -140.0), (-250.0, 60.0)])  # where people come up, seen from the middle of the deck


def _stairs(mesh: Mesh, ground, shape: Polygon, spot, top: float):
    """A flight from the edge of the deck closest to a point down to the ground. Returns the gap that it needs in the parapet."""
    line = shape.exterior
    foot = np.array(nearest_points(line, Point(spot))[0].coords[0])
    d = line.project(Point(foot))
    a, b = (np.array(line.interpolate((d + s) % line.length).coords[0]) for s in (-0.5, 0.5))
    n = np.array([b[1] - a[1], a[0] - b[0]]) * (1 if line.is_ccw else -1)
    at = H.Placed(mesh, *foot, 0.0, float(np.degrees(np.arctan2(*n))))
    out = at.world([(0, -9.5, 0)])[0]
    low = float(ground(*out[:2]))
    count = int(np.ceil((top - low) / 0.165))
    z = top - (top - low) * np.arange(count + 1) / count
    H.blocks(at, [(-3.5, 3.5, -0.32 * (k + 1) + 0.02, -0.32 * k + 0.02, z[k + 1] - 0.9 if k < count - 4 else low - 0.8, z[k + 1] + (top - low) / count) for k in range(count)], "stone", tone("#a89f92"), bottom=True)
    for x in (-3.65, 3.65):
        at.beam((x, 0.3, top + 0.1), (x, -0.32 * count, low + 0.1), 0.3, 1.9, "concrete", SLATE)
    return Polygon(at.world([(-3.5, -1, 0), (3.5, -1, 0), (3.5, 1, 0), (-3.5, 1, 0)])[:, :2])


def _stands(mesh: Mesh, ground, shape: Polygon, inner: Polygon, floor: float) -> None:
    """Rows of red seats around the track; the western side is higher and has a roof."""
    n = 150
    ring = lambda line: np.array([line.interpolate(t, normalized=True).coords[0] for t in np.linspace(0, 1, n + 1)])
    outer = orient(shape).exterior
    out = ring(outer)
    inside = np.array([nearest_points(inner.exterior, Point(p))[0].coords[0] for p in out])
    c = np.array(shape.centroid.coords[0])
    west = np.clip(1.6 - np.hypot(*((out - c) - (-92, -6)).T) / 62, 0, 1)  # share of the main stand
    high = 8.2 + 5.6 * np.minimum(west, 1)
    gate = np.abs((out - c)[:, 0]) < 7
    rows = 13
    lines = [inside + (out - inside) * f for f in np.linspace(0, 1, rows + 1)]
    for part in _runs(~gate):
        s = slice(*part)
        for i in range(rows):
            z = floor + 1.1 + (high[s] - 1.1) * (i + 1) / rows
            H.lane(mesh, lines[i][s], lines[i + 1][s], floor - 1.0 if i in (0, rows - 1) else z - 0.9, z, "concrete", tone("#a09d95"))
            seat = lambda f: lines[i][s] + (lines[i + 1][s] - lines[i][s]) * f
            if i:
                H.lane(mesh, seat(0.52), seat(0.88), z, z + 0.42, "painted_metal", SEAT, solid=False, bottom=False)
        p = out[s]
        top = floor + high[s]
        N.wall_between(mesh, np.c_[p, np.full(len(p), floor - 1.0)], np.c_[p, top + 1.0], "concrete", tone("#a7a39a"))
        N.wall_between(mesh, np.c_[p, top][::-1], np.c_[p, top + 1.0][::-1], "concrete", tone("#a7a39a"))
        for x in range(0, len(p), 9):  # yellow edges of the aisles
            a, b = np.r_[inside[s][x], floor + 1.2], np.r_[p[x], top[x] + 0.1]
            N.bars(mesh, [a], [b], 0.35, 0.12, "stone", tone("#d6a92c"), solid=False)
    on = np.flatnonzero(west > 0.25)
    a, b = on[0], on[-1] + 1
    f = np.linspace(-0.12, 0.92, 6)
    grid = np.stack([np.c_[out[a:b] + (inside[a:b] - out[a:b]) * q, floor + high[a:b] + 5.4 + 2.0 * q - 1.6 * (1 - west[a:b])] for q in f])
    N.sheet(mesh, grid, "roof_metal", tone("#878d90"), 0.35, ("roof_metal", tone("#4b5054")), ("painted_metal", STEEL))
    for k in range(a, b, 4):
        q = lambda f, dz: np.r_[out[k] + (inside[k] - out[k]) * f, floor + high[k] + dz]
        N.bars(mesh, [q(0.02, 0.0), q(0.02, 1.5), q(0.12, 0.0)], [q(0.02, 5.2), q(0.75, 6.2 - 1.6 * (1 - west[k])), q(0.02, 4.0)], 0.3, 0.3, "painted_metal", tone("#6b7174"), solid=False)


def _mast(mesh: Mesh, ground, x: float, y: float, c) -> None:
    """A floodlight mast, its frame of lamps turned towards the middle of the field."""
    low = float(ground(x, y))
    mesh.lathe((x, y, low - 0.5), [(0.55, 0), (0.42, 12), (0.24, 38)], "painted_metal", STEEL, segments=12)
    at = H.Placed(mesh, x, y, low, float(np.degrees(np.arctan2(c[0] - x, c[1] - y))))
    for k in range(6):
        H.blocks(at, [(-2.6, 2.6, -0.25, -0.15, 31.9 + k, 32.0 + k)], "painted_metal", STEEL, bottom=True, solid=False)
        H.blocks(at, [(q - 0.28, q + 0.28, -0.6, -0.25, 32.0 + k, 32.6 + k) for q in np.linspace(-2.2, 2.2, 6)], "lamp", tone("#dfe6ea", 0.6), bottom=True, solid=False)


def build(frame, ground, features) -> Mesh:
    mesh = Mesh()
    shapes = _read(features)
    arena, pool, stadium, deck = (shapes[k] for k in (ARENA, POOL, STADIUM, DECK))
    floor, low = N.ground_under(ground, arena)
    level = floor + RISE
    roof = _roof(arena, 104.0, floor + 25.0, 9.5, 5.0)
    ring = _hall(mesh, arena, floor, low, roof, level)
    _name(mesh, ring, "新竹縣體育館", 14.0, 2.3, STEEL, 3.4, 6.2)
    # The light strip along the ridge
    c = np.array(arena.centroid.coords[0])
    u = np.array([np.sin(np.radians(14.0)), np.cos(np.radians(14.0))])
    y = np.linspace(-52, 52, 40)
    line = c + y[:, None] * u
    line = line[[arena.buffer(1.5).contains(Point(*p)) for p in line]]
    H.ribbon(mesh, np.c_[line, roof(line[:, 0], line[:, 1])], 0.0, 0.9, 1.9, "painted_metal", tone("#d9dcd9"))
    pfloor, plow = N.ground_under(ground, pool)
    ring = _hall(mesh, pool, pfloor, plow, _roof(pool, 13.0, pfloor + 17.0, 6.5, 2.0, 0.15), pfloor + 3.0)
    _name(mesh, ring, "新竹縣游泳館", 118.0, 1.9, tone("#c79a4a"), 3.2, 4.2)
    _deck(mesh, ground, unary_union([deck, arena.buffer(5.5).difference(arena.buffer(0.05)).difference(pool.buffer(0.1))]), [arena, pool], floor)
    _entrance(mesh, arena, c, u, level)
    field = next((f for f in features if f["kind"] == "building" and f["tags"].get("name") == STADIUM and f["shape"] == "area" and f.get("holes")), None)
    inner = Polygon(field["holes"][0]).buffer(0) if field else stadium.buffer(-24)
    _stands(mesh, ground, Polygon(stadium.exterior), inner, float(np.median(ground(*np.asarray(inner.exterior.coords)[:, :2].T))))
    s = np.array(stadium.centroid.coords[0])
    for dx, dy in ((82, 78), (58, -92), (-58, 104), (-92, -72)):
        p = np.array(nearest_points(stadium.exterior, Point(s + (dx * 2, dy * 2)))[0].coords[0])
        p = p + (p - s) / np.hypot(*(p - s)) * 5.0
        _mast(mesh, ground, *p, s)
    # Track and grass
    track = inner.buffer(-1.0)
    grass = next((Polygon(h).buffer(0) for f in features if f["kind"] == "leisure" and f["tags"].get("name") == STADIUM for h in f.get("holes", ())), inner.buffer(-14))
    N.pave(mesh, ground, track.difference(grass.buffer(0.1)), tone("#8c5348"), "asphalt", 0.05, 0.4, 8.0)
    N.pave(mesh, ground, grass, tone("#6f8a4a"), "grass", 0.05, 0.4, 8.0)
    return mesh


def _entrance(mesh: Mesh, arena: Polygon, c, u, level: float) -> None:
    """The doors below the name, with a slanting canopy, reached from the deck."""
    door = np.array(nearest_points(arena.exterior, Point(c + u * 120))[0].coords[0])
    at = H.Placed(mesh, *door, level, 14.0)
    H.blocks(at, [(-8.5, 8.5, -0.5, 0.6, 0.0, 3.9)], "painted_metal", SLATE)
    H.panel(at, unary_union([H.opening(x, 0.05, 2.4, 2.8) for x in np.arange(-6.6, 7, 2.65)]), -0.53, "glass", GLASS, solid=False)
    H.panel(at, unary_union([H.opening(x, 0.05, 0.06, 2.8) for x in np.arange(-6.6, 7, 2.65)]), -0.55, "painted_metal", STEEL, solid=False)
    v = [(-10, 0.4, 7.6), (9, 0.4, 4.2), (9, -5.5, 5.0), (-10, -8.5, 9.4)]
    N.sheet(at, [[v[0], v[1]], [v[3], v[2]]], "painted_metal", tone("#7e8790"), 0.5, ("painted_metal", SLATE), smooth=False)
    for x, z in ((-7.5, 8.3), (6.5, 4.8)):
        H.column(at, x, -4.6, -0.1, z, 0.18, "painted_metal", STEEL, segments=10)


def trees(frame, features) -> list[dict]:
    """Flame-coloured cotton trees and camphors around the deck. The map of the park gives no single trees; the rows follow photos."""
    deck = _read(features)[DECK]
    ring = Polygon(deck.exterior).buffer(9.0).exterior
    c = np.array(deck.centroid.coords[0])
    gates = [Point(*nearest_points(ring, Point(g + c))[0].coords[0]) for g in _GATES]
    spots = [ring.interpolate(d) for d in np.arange(0, ring.length, 11.0)]
    return [{"species": "flame" if i % 6 == 0 else "broadleaf", "x": float(p.x), "y": float(p.y), "height": 8.5 if i % 6 == 0 else 7.0} for i, p in enumerate(spots) if all(p.distance(g) > 14 for g in gates)]
