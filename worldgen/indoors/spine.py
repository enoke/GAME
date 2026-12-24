"""Corridors for houses whose wings bend or meet at odd angles: along the middle line of the outline."""

from __future__ import annotations

import numpy as np
from shapely import contains, voronoi_polygons
from shapely.geometry import LineString, MultiPoint, Point, Polygon

STEP = 1.1  # metres between the points of the outline that the middle line is found from


def crooked(shape: Polygon) -> bool:
    """Whether much of the outline runs neither along nor across the house."""
    p = np.asarray(shape.simplify(0.5).exterior.coords)[:, :2]
    d = np.diff(p, axis=0)
    long = np.hypot(*d.T)
    off = np.abs((np.degrees(np.arctan2(d[:, 1], d[:, 0])) + 45) % 90 - 45)
    return shape.area > 420 and long[off > 9].sum() > 0.36 * long.sum()


def middle(shape: Polygon) -> list[LineString]:
    """Middle lines of the wings, without the twigs that lead into corners."""
    outline = shape.simplify(0.5)
    edge = outline.boundary
    points = MultiPoint([edge_part.interpolate(s) for edge_part in getattr(edge, "geoms", [edge]) for s in np.arange(0.31, edge_part.length, STEP)])
    lines = voronoi_polygons(points, only_edges=True)
    inner = outline.buffer(-0.8)
    parts = np.array([LineString(pair) for line in getattr(lines, "geoms", [lines]) for pair in zip(line.coords[:-1], line.coords[1:])])
    parts = parts[contains(inner, parts)]
    links: dict[tuple, set] = {}
    for part in parts:
        a, b = (tuple(np.round(c, 2)) for c in part.coords)
        if a != b:
            links.setdefault(a, set()).add(b)
            links.setdefault(b, set()).add(a)
    while True:  # cut the shortest twig until only wings are left
        twigs = []
        for end in [n for n, near in links.items() if len(near) == 1]:
            chain = [end]
            while len(links[chain[-1]]) == (1 if len(chain) == 1 else 2):
                chain.append(next(n for n in links[chain[-1]] if len(chain) < 2 or n != chain[-2]))
                if len(chain) > 1 and len(links[chain[-1]]) == 1:
                    break
            if len(links[chain[-1]]) > 2:
                run = float(np.hypot(*np.diff(chain, axis=0).T).sum())
                if run < 1.6 * edge.distance(Point(chain[-1])) + 2.0:
                    twigs.append((run, chain))
        if not twigs:
            break
        for a, b in zip(min(twigs, key=lambda t: t[0])[1][:-1], min(twigs, key=lambda t: t[0])[1][1:]):
            links[a].discard(b)
            links[b].discard(a)
        links = {n: near for n, near in links.items() if near}
    result, used = [], set()
    knots = [n for n, near in links.items() if len(near) != 2] or list(links)[:1]
    for knot in knots:
        for first in links[knot]:
            if (knot, first) in used:
                continue
            chain = [knot, first]
            while len(links[chain[-1]]) == 2 and chain[-1] != knot:
                chain.append(next(n for n in links[chain[-1]] if n != chain[-2]))
            used |= {(chain[0], chain[1]), (chain[-1], chain[-2])}
            result.append(LineString(chain).simplify(0.9))
    return [line for line in result if line.length > 2.5]


def corridors(shape: Polygon, spec: dict) -> list[LineString]:
    """The middle lines, moved to one side where a wing is too narrow for rooms on both sides."""
    result = []
    for line in middle(shape):
        reach = np.median([shape.exterior.distance(line.interpolate(s)) for s in np.linspace(0.2, 0.8, 7) * line.length])
        if 2 * reach < spec["single"]:
            moved = [line.offset_curve(side * (reach - spec["corridor"] / 2 - 0.05), join_style="mitre") for side in (-1, 1)]
            moved = [m for m in moved if m.geom_type == "LineString" and m.length > 2.0]
            if moved:  # towards the hollow side, where the yard is
                line = min(moved, key=lambda m: m.length)
        result.append(line)
    return result
