"""Beams of concrete over the steep banks behind houses that stand in a hill, as everywhere on Taiwanese campuses: without them rain would carry the bank away."""

from __future__ import annotations

from itertools import groupby

import numpy as np
from shapely import STRtree, shortest_line, unary_union
from shapely.geometry import Point

from . import kit as K
from .stops import Roads

NEAR, FAR = 2.6, 14.0  # metres from the wall of a house where a bank may lie, see cuts() in kit.py
STEEP, HIGH = 0.78, 3.0  # what counts as steep (38 degrees), and metres of height from which on a bank gets beams
APART, UP = 2.6, 2.0  # metres between the beams, along the house and up the bank
LEAST = 5  # beams side by side
GREY = (0.27, 0.262, 0.245)


def lay(m: K.Campus, features: list[dict]) -> int:
    """Beams up the bank and along it, over all banks of the houses that were built. Returns the metres of house that have some."""
    if m.far:
        return 0
    shapes = [unary_union([v.shape for v in house.volumes]).buffer(0) for house in m.houses if house.volumes]
    tree, roads, count = STRtree(shapes), Roads(features), 0
    outs = np.arange(NEAR, FAR + 0.1, 0.5)
    for number, shape in enumerate(shapes):
        around = [shapes[i] for i in tree.query(shape.buffer(FAR + 2.0)) if i != number]
        for part in getattr(shape, "geoms", [shape]):
            ring = part.buffer(6.0).exterior  # in the middle of the bank, and round at the corners, so that the beams fan out there
            rays = []
            for s in np.linspace(0.0, ring.length, max(int(ring.length / APART), 3) + 1):
                foot, spot = np.asarray(shortest_line(part, ring.interpolate(s)).coords)
                rays.append(_bank(m, foot, (spot - foot) / max(np.hypot(*(spot - foot)), 1e-6), outs, part, around, roads))
            for _, run in groupby(range(len(rays)), key=lambda i: rays[i] is None):
                if len(run := list(run)) < LEAST:  # a beam or two alone would look lost
                    rays = [None if i in run else ray for i, ray in enumerate(rays)]
            count += sum(ray is not None for ray in rays[1:]) * APART
            for ray, after in zip(rays[:-1], rays[1:]):
                if ray is not None:
                    _beam(m, ray)
                if ray is not None and after is not None:
                    _across(m, ray, after)
    return round(count)


def _bank(m: K.Campus, foot: np.ndarray, way: np.ndarray, outs: np.ndarray, part, around: list, roads: Roads) -> np.ndarray | None:
    """The steep piece of a line that leads away from the house, as points with their height."""
    line = foot + way * outs[:, None]
    z = m.at(*line.T)
    steep = np.abs(np.gradient(z, outs)) > STEEP
    if not steep.any():
        return None
    first, last = np.flatnonzero(steep)[[0, -1]]
    first, last = max(first - 1, 0), min(last + 1, len(outs) - 1)
    if abs(z[last] - z[first]) < HIGH or steep[first:last + 1].mean() < 0.6:
        return None
    ends = [Point(line[i]) for i in (first, (first + last) // 2, last)]
    if any(part.distance(p) < outs[i] - 0.4 for p, i in zip(ends, (first, (first + last) // 2, last))) or any(q.distance(p) < 1.0 for q in around for p in ends) or any(roads.cover(m.scene(np.array(p.coords[0]))) for p in ends):
        return None  # in a corner another wall is closer, and nothing lies on roads
    pick = np.unique(np.r_[np.arange(first, last, 3), last])
    return np.c_[line[pick], z[pick]]


def _beam(m: K.Campus, points: np.ndarray, wide: float = 0.34, proud: float = 0.20) -> None:
    K.wall_along(m, points[:, :2], points[:, 2] - 0.4, points[:, 2] + proud, wide, "concrete", GREY)


def _across(m: K.Campus, a: np.ndarray, b: np.ndarray) -> None:
    """Beams at the same heights from one line to the next, and one along the foot and the head of the bank."""
    a, b = (p if p[-1, 2] > p[0, 2] else p[::-1] for p in (a, b))
    low, high = max(a[0, 2], b[0, 2]), min(a[-1, 2], b[-1, 2])
    at = lambda p, z: np.array([np.interp(z, p[:, 2], p[:, k]) for k in (0, 1)] + [z])
    rows = [(at(a, z), at(b, z)) for z in np.arange(np.ceil(low / UP) * UP, high - 0.5, UP) if z > low + 0.5]
    for p, q in [(a[0], b[0]), *rows, (a[-1], b[-1])]:
        if np.hypot(*(p - q)[:2]) < 2.2 * APART:
            _beam(m, np.array([p, q]))
