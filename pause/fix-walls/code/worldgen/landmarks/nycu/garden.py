"""Small things outdoors: pavilions, the floating dock on the lake, and stones that mark where art stands."""

from __future__ import annotations

from functools import lru_cache

import numpy as np
from shapely.geometry import LineString, Point, Polygon
from shapely.geometry.polygon import orient

from ...mesh import Mesh
from ..nthu import kit as K
from . import parts as P

TILES, TIMBER = (0.45, 0.10, 0.045), (0.17, 0.085, 0.045)


def pavilion(m: Mesh, x: float, y: float, ground, across: float = 5.0, high: float = 2.7, colour=TILES) -> float:
    """Four posts under a pyramid roof on a low floor that can be stepped on."""
    floor = float(ground(x, y)) + 0.15
    half = across / 2
    m.box((x, y, floor - 1.2), (across + 0.6, across + 0.6, 1.2), "stone", P.PALE)
    for sx in (-1, 1):
        for sy in (-1, 1):
            m.lathe((x + sx * (half - 0.4), y + sy * (half - 0.4), floor), [(0.14, 0), (0.14, high)], "wood", TIMBER, segments=10)
    eaves, top, r = floor + high, floor + high + across * 0.36, half + 0.7
    ring = np.array([[x - r, y - r, eaves], [x + r, y - r, eaves], [x + r, y + r, eaves], [x - r, y + r, eaves], [x, y, top]])
    m.add(ring, [[0, 1, 4], [1, 2, 4], [2, 3, 4], [3, 0, 4], [0, 2, 1], [0, 3, 2]], "roof_tiles", colour)
    return top


def nine_thoughts(m: Mesh, x: float, y: float, ground) -> float:
    """九思亭: twelve square posts under a hipped roof with gables, of dark red glazed tiles. One walks through its wide middle bays, the narrow ones have rails."""
    tile, timber, floor = (0.235, 0.046, 0.040), (0.052, 0.017, 0.014), float(ground(x, y)) + 0.15
    at = lambda p, z: (x + p[0], y + p[1], floor + z)
    m.box((x, y, floor - 1.2), (9.0, 7.4, 1.2), "stone", P.PALE)
    long, deep = (-3.7, -2.4, 2.4, 3.7), (-2.8, -1.7, 1.7, 2.8)
    posts = [(a, b) for a in long for b in (-2.8, 2.8)] + [(a, b) for a in (-3.7, 3.7) for b in deep[1:3]]
    for a, b in posts:
        m.box(at((a, b), 0.0), (0.26, 0.26, 2.75), "wood", timber)
    bar = lambda p, q, z, wide, high: m.beam(at(p, z), at(q, z), wide, high, "wood", timber, solid=False)
    bays = [((a, b), (c, b)) for b in (-2.8, 2.8) for a, c in zip(long, long[1:])] + [((a, b), (a, c)) for a in (-3.7, 3.7) for b, c in zip(deep, deep[1:])]
    for p, q in bays:
        wide = float(np.hypot(q[0] - p[0], q[1] - p[1]))
        bar(p, q, 2.62, 0.2, 0.26)
        rows = [(2.18, 2.46, 0.24)] + ([(0.32, 0.72, 0.3)] if wide < 2 else [])  # carved lattice below the beam, and the rail
        for low, high, step in rows:
            bar(p, q, low, 0.05, 0.05)
            bar(p, q, high, 0.05, 0.05)
            for t in np.linspace(0, 1, round(wide / step) + 1)[1:-1]:
                c = (p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t)
                m.beam(at(c, low), at(c, high), 0.045, 0.045, "wood", timber, solid=False)
        if wide < 2:
            m.beam(at(p, 0.74), at(q, 0.74), 0.09, 0.05, "wood", timber)
    (a, b), (g, h), low, middle, top = (4.75, 3.85), (2.75, 1.75), 2.72, 3.62, 4.75
    corner = lambda sx, sy, p, z: at((sx * p[0], sy * p[1]), z)
    m.quad(at((-a, b), low), at((a, b), low), at((a, -b), low), at((-a, -b), low), "wood", timber)  # the underside
    for s in (-1, 1):
        eaves, foot, ridge = [corner(t, s, (a, b), low + 0.02) for t in (-s, s)], [corner(t, s, (g, h), middle) for t in (-s, s)], [corner(t, s, (g, 0.0), top) for t in (-s, s)]
        m.quad(*eaves[::-1], *foot, "roof_tiles", tile)
        m.quad(*foot[::-1], *ridge, "roof_tiles", tile)
        m.quad(corner(s, -s, (a, b), low + 0.02), corner(s, s, (a, b), low + 0.02), corner(s, s, (g, h), middle), corner(s, -s, (g, h), middle), "roof_tiles", tile)
        m.add([corner(s, -s, (g, h), middle), corner(s, s, (g, h), middle), corner(s, 1, (g, 0.0), top)], [[0, 1, 2]], "plaster", (0.42, 0.40, 0.37))
        for t in (-1, 1):
            K.tube(m, [corner(s, t, (g, 0.0), top + 0.04), corner(s, t, (g + 0.05, h), middle + 0.06)], 0.12, "roof_tiles", tile, sides=6)
            K.tube(m, [corner(s, t, (g - 0.1, h - 0.1), middle + 0.02), corner(s, t, (a, b), low + 0.08), corner(s, t, (a + 0.22, b + 0.2), low + 0.26)], 0.10, "roof_tiles", tile, sides=6)
    K.tube(m, [at((-g - 0.15, 0.0), top + 0.10), at((g + 0.15, 0.0), top + 0.10)], 0.15, "roof_tiles", tile, sides=6)
    for p, q in (((-a, -b), (a, -b)), ((a, -b), (a, b)), ((a, b), (-a, b)), ((-a, b), (-a, -b))):  # the edge of round tiles
        m.beam(at(p, low), at(q, low), 0.12, 0.12, "roof_tiles", tile, solid=False)
    return floor + top


def dock(m: Mesh, shape, water: float) -> None:
    """A deck on floats, a step above the water."""
    m.prism(shape.exterior.coords, water - 0.5, water + 0.35, "wood", TIMBER)


def lotus_deck(m: Mesh, points, water: float, ground) -> None:
    """A walk of dark planks with corners, on posts over the lotus, that ends in a square place to stand on. It is entered at the first point."""
    points = np.asarray(points, float)[:, :2]
    ahead = (points[-1] - points[-2]) / np.hypot(*(points[-1] - points[-2]))
    end = LineString([points[-1] - ahead * 0.6, points[-1] + ahead * 3.6]).buffer(2.3, cap_style="flat")
    shape = Polygon(LineString(points).buffer(1.15, cap_style="flat", join_style="mitre").union(end).exterior)
    top = max(float(ground(*points[0])) + 0.04, water + 0.5)
    m.prism(orient(shape).exterior.coords, top - 0.18, top, "wood", TIMBER)
    ring = np.asarray(orient(shape.buffer(-0.07, join_style="mitre")).exterior.coords)[:, :2]
    for a, b in zip(ring[:-1], ring[1:]):
        long = float(np.hypot(*(b - a)))
        if Point((a + b) / 2).distance(Point(points[0])) < 0.3:
            continue  # the way in
        for z, tall, wide in ((0.98, 0.06, 0.15), (0.68, 0.10, 0.035), (0.42, 0.10, 0.035), (0.16, 0.10, 0.035)):
            m.beam((*a, top + z), (*b, top + z), wide, tall, "wood", TIMBER)
        for s in np.linspace(0, 1, max(2, round(long / 1.7) + 1)):
            x, y = a + (b - a) * s
            m.box((x, y, water - 1.4), (0.13, 0.13, top + 1.02 - water + 1.4), "wood", TIMBER, solid=False)


def marker_stone(m: Mesh, x: float, y: float, ground, seed: int) -> None:
    """A plain leaning stone of our own design. It says that art stands here and copies none of it."""
    z, turn = float(ground(x, y)), np.random.default_rng(seed)
    m.box((x, y, z - 0.6), (1.7, 1.7, 0.9), "stone", P.PALE, heading=float(turn.uniform(0, 90)))
    angle = np.linspace(0, 2 * np.pi, 8)[:-1] + turn.uniform(0, 1)
    low = np.c_[x + 0.6 * np.cos(angle), y + 0.45 * np.sin(angle), np.full(7, z + 0.3)]
    high = np.c_[x + 0.25 + 0.38 * np.cos(angle + 0.5), y + 0.3 * np.sin(angle + 0.5), z + 1.7 + 0.35 * np.cos(angle)]
    i, j = np.arange(7), (np.arange(7) + 1) % 7
    m.add(np.concatenate([low, high]), np.concatenate([np.c_[i, j, j + 7], np.c_[i, j + 7, i + 7], [[7, 7 + k, 8 + k] for k in range(1, 6)]]), "stone", P.GREY)


@lru_cache(1)
def picnic() -> Mesh:
    """A table of planks with a bench on both sides, all on the same slanting legs."""
    m, oak = Mesh(), (0.40, 0.235, 0.095)
    for y in np.linspace(-0.30, 0.30, 5):
        m.box((0, y, 0.70), (1.8, 0.135, 0.04), "wood", oak, solid=False)
    for y in (-0.80, -0.66, 0.66, 0.80):
        m.box((0, y, 0.42), (1.8, 0.125, 0.04), "wood", oak, solid=False)
    for x in (-0.6, 0.6):
        m.beam((x, -0.88, 0.38), (x, 0.88, 0.38), 0.05, 0.10, "wood", oak, solid=False)
        m.beam((x, -0.36, 0.66), (x, 0.36, 0.66), 0.05, 0.08, "wood", oak, solid=False)
        for s in (-1, 1):
            m.beam((x + 0.05, s * 0.62, 0.0), (x + 0.05, s * 0.24, 0.68), 0.05, 0.10, "wood", oak, solid=False)
    return m


def shore(m: Mesh, lake, ground, water: float, gaps=(), chain=(0.30, 0.055, 0.03), post=((0.16, 0), (0.16, 1.45), (0.12, 1.55), (0.0, 1.58))) -> None:
    """Granite posts with a chain between them, set back a little from the water."""
    line = lake.buffer(1.3).exterior
    count = round(line.length / 3.2)
    posts = [np.array(line.interpolate(i / count, normalized=True).coords[0]) for i in range(count)]
    tops = [max(float(ground(*p)), water + 0.1) for p in posts]
    for i, (p, z) in enumerate(zip(posts, tops)):
        if any(g.contains(Point(p)) for g in gaps):
            continue
        m.lathe((*p, z - 0.8), list(post), "stone", P.PALE, segments=7)
        q, high = posts[(i + 1) % count], tops[(i + 1) % count]
        if any(g.contains(Point(q)) for g in gaps):
            continue
        t = np.linspace(0, 1, 5)
        sag = np.c_[p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t, z + 0.58 + (high - z) * t - 0.72 * t * (1 - t)]
        K.tube(m, sag, 0.02, "painted_metal", chain, sides=3)


def goose_hut(m: Mesh, x: float, y: float, water: float, heading: float = 20.0) -> None:
    """The house of the geese on its raft: low walls, open above them, under a roof of dark shingles."""
    c, s = np.cos(np.radians(-heading)), np.sin(np.radians(-heading))

    def at(u: float, v: float, z: float) -> tuple:
        return x + u * c - v * s, y + u * s + v * c, water + z

    m.box(at(0, 0, -0.25), (4.6, 2.2, 0.36), "wood", TIMBER, heading=heading, solid=False)
    for u, v, size in ((0, 0.8, (2.4, 0.06, 0.75)), (0, -0.8, (2.4, 0.06, 0.75)), (-1.2, 0, (0.06, 1.6, 0.75))):
        m.box(at(u, v, 0.11), size, "wood", TIMBER, heading=heading, solid=False)
    for u in (-1.2, 1.2):
        for v in (-0.8, 0.8):
            m.box(at(u, v, 0.11), (0.1, 0.1, 1.45), "wood", TIMBER, heading=heading, solid=False)
    eaves, ridge = 1.5, 2.15
    for side in (-1, 1):
        for k in range(4):  # rows of shingles, each a little over the one below
            v0, v1 = 1.15 - 0.29 * k, 0.84 - 0.29 * k
            z0, z1 = (eaves + (ridge - eaves) * (1 - v / 1.15) for v in (v0, max(v1, 0.0)))
            m.beam(at(-1.6, side * (v0 + v1) / 2, (z0 + z1) / 2 + 0.05), at(1.6, side * (v0 + v1) / 2, (z0 + z1) / 2 + 0.05), 0.34, 0.05, "wood", (0.07, 0.06, 0.055), solid=False)


def jet(m: Mesh, x: float, y: float, water: float) -> None:
    """A low bell of drops around a nozzle that floats on the lake."""
    m.lathe((x, y, water - 0.15), [(0.0, 0), (0.55, 0), (0.55, 0.28), (0.12, 0.4), (0.12, 0.6)], "painted_metal", P.STEEL, segments=12)
    turn = np.random.default_rng(5)
    n = 700
    t, a = turn.uniform(0.05, 1, n) ** 0.8, turn.uniform(0, 2 * np.pi, n)  # drops on their way, closer together where they rise
    out = 2.6 * t * turn.normal(1, 0.09, n)
    at = np.c_[x + np.cos(a) * out, y + np.sin(a) * out, water + 0.45 + 6.4 * t * (1 - t) * turn.normal(1, 0.06, n) - 0.4 * t]
    size = turn.uniform(0.012, 0.035, n)[:, None, None]
    corners = np.array([[1, 0, -0.6], [-0.5, 0.87, -0.6], [-0.5, -0.87, -0.6], [0, 0, 1.8]], float)  # open below: nobody sees that on a drop of two centimetres
    faces = np.array([[0, 1, 3], [1, 2, 3], [2, 0, 3]])
    m.add((at[:, None] + corners * size).reshape(-1, 3), (faces + 4 * np.arange(n)[:, None, None]).reshape(-1, 3), "plaster", (0.72, 0.74, 0.75), solid=False)


def columns(m: Mesh, start, end, ground, count: int = 9, high: float = 3.6) -> None:
    """A row of slim white columns under two beams, as on the northern bank."""
    a, b = np.asarray(start, float), np.asarray(end, float)
    spots = [a + (b - a) * i / (count - 1) for i in range(count)]
    top = max(float(ground(*p)) for p in spots) + high
    for p in spots:
        z = float(ground(*p)) - 0.8
        m.lathe((*p, z), [(0.15, 0), (0.15, top - z)], "concrete", P.WHITE, segments=10)
    m.beam([*a, top], [*b, top], 0.3, 0.3, "concrete", P.WHITE, solid=False)
