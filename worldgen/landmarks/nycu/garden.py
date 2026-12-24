"""Small things outdoors: pavilions, the floating dock on the lake, and stones that mark where art stands."""

from __future__ import annotations

import numpy as np
from shapely.geometry import Point

from ...mesh import Mesh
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


def dock(m: Mesh, shape, water: float) -> None:
    """A deck on floats, a step above the water."""
    m.prism(shape.exterior.coords, water - 0.5, water + 0.35, "wood", TIMBER)


def marker_stone(m: Mesh, x: float, y: float, ground, seed: int) -> None:
    """A plain leaning stone of our own design. It says that art stands here and copies none of it."""
    z, turn = float(ground(x, y)), np.random.default_rng(seed)
    m.box((x, y, z - 0.6), (1.7, 1.7, 0.9), "stone", P.PALE, heading=float(turn.uniform(0, 90)))
    angle = np.linspace(0, 2 * np.pi, 8)[:-1] + turn.uniform(0, 1)
    low = np.c_[x + 0.6 * np.cos(angle), y + 0.45 * np.sin(angle), np.full(7, z + 0.3)]
    high = np.c_[x + 0.25 + 0.38 * np.cos(angle + 0.5), y + 0.3 * np.sin(angle + 0.5), z + 1.7 + 0.35 * np.cos(angle)]
    i, j = np.arange(7), (np.arange(7) + 1) % 7
    m.add(np.concatenate([low, high]), np.concatenate([np.c_[i, j, j + 7], np.c_[i, j + 7, i + 7], [[7, 7 + k, 8 + k] for k in range(1, 6)]]), "stone", P.GREY)


def shore(m: Mesh, lake, ground, water: float, gaps=()) -> None:
    """Granite posts with a chain between them, set back a little from the water."""
    line = lake.buffer(1.3).exterior
    count = round(line.length / 3.2)
    posts = [np.array(line.interpolate(i / count, normalized=True).coords[0]) for i in range(count)]
    tops = [max(float(ground(*p)), water + 0.1) for p in posts]
    for i, (p, z) in enumerate(zip(posts, tops)):
        if any(g.contains(Point(p)) for g in gaps):
            continue
        m.lathe((*p, z - 0.8), [(0.16, 0), (0.16, 1.45), (0.12, 1.55), (0.0, 1.58)], "stone", P.PALE, segments=8)
        q, high = posts[(i + 1) % count], tops[(i + 1) % count]
        if any(g.contains(Point(q)) for g in gaps):
            continue
        t = np.linspace(0, 1, 5)
        sag = np.c_[p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t, z + 0.58 + (high - z) * t - 0.72 * t * (1 - t)]
        for a, b in zip(sag[:-1], sag[1:]):
            m.beam(a, b, 0.035, 0.035, "painted_metal", (0.30, 0.055, 0.03), solid=False)


def jet(m: Mesh, x: float, y: float, water: float) -> None:
    """A low bell of spray around a nozzle that floats on the lake."""
    m.lathe((x, y, water - 0.15), [(0.0, 0), (0.55, 0), (0.55, 0.28), (0.12, 0.4), (0.12, 0.6)], "painted_metal", P.STEEL, segments=12)
    for k in range(18):
        a = 2 * np.pi * k / 18
        t = np.linspace(0, 1, 6)
        path = np.c_[x + np.cos(a) * 2.6 * t, y + np.sin(a) * 2.6 * t, water + 0.45 + 6.4 * t * (1 - t) - 0.45 * t]
        for p, q in zip(path[:-1], path[1:]):
            m.beam(p, q, 0.05, 0.05, "glass", (0.62, 0.68, 0.70), solid=False)


def columns(m: Mesh, start, end, ground, count: int = 9, high: float = 3.6) -> None:
    """A row of slim white columns under two beams, as on the northern bank."""
    a, b = np.asarray(start, float), np.asarray(end, float)
    spots = [a + (b - a) * i / (count - 1) for i in range(count)]
    top = max(float(ground(*p)) for p in spots) + high
    for p in spots:
        z = float(ground(*p)) - 0.8
        m.lathe((*p, z), [(0.15, 0), (0.15, top - z)], "concrete", P.WHITE, segments=10)
    m.beam([*a, top], [*b, top], 0.3, 0.3, "concrete", P.WHITE, solid=False)
