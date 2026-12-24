"""Bridges and raised roads from map lines. The map knows where they run, the terrain at both ends how high."""

from __future__ import annotations

from collections import defaultdict

import numpy as np
from scipy.ndimage import gaussian_filter1d
from shapely.geometry import LineString

from ..geo import Grid
from ..mesh import Mesh
from .terrain import _along, sample

WIDTH = {"motorway": 10, "trunk": 10, "primary": 10, "secondary": 9, "tertiary": 8, "motorway_link": 6, "trunk_link": 6, "primary_link": 6, "unclassified": 6, "residential": 6,
         "service": 4.5, "pedestrian": 5, "track": 3.5, "steps": 2.5}
FOOT = 3.0
CLEARANCE = 5.0  # metres above what lies below, per level
SLOPE = {"steps": 0.5, "footway": 0.12, "path": 0.12, "cycleway": 0.08}
ASPHALT, PAVING, CONCRETE, RAIL = (0.075, 0.075, 0.078), (0.17, 0.16, 0.14), (0.30, 0.29, 0.27), (0.20, 0.20, 0.20)


def is_bridge(item: dict) -> bool:
    return item["kind"] == "highway" and item["shape"] == "line" and item["tags"].get("bridge") not in (None, "no") and not item["tags"].get("tunnel")


def _layer(item: dict) -> int:
    try:
        return int(np.clip(float(item["tags"].get("layer", 1)), 1, 4))
    except ValueError:
        return 1


def _key(point) -> tuple:
    return round(point[0], 1), round(point[1], 1)


class Way:
    def __init__(self, item: dict, half: float):
        line = _along(item["points"])
        inside = np.abs(line).max(1) < half - 12
        # Only the first stretch inside the terrain; a way that leaves and comes back is rare.
        start = int(np.argmax(inside))
        stop = start + (int(np.argmin(inside[start:])) or len(line) - start) if inside.any() else start
        self.line, self.item = line[start:stop], item
        self.type, self.layer = item["type"], _layer(item)
        self.width = WIDTH.get(self.type, FOOT)
        self.length = float(len(self.line) - 1)

    @property
    def ends(self) -> tuple:
        return _key(self.line[0]), _key(self.line[-1])


def _levels(ways: list[Way], roads: set, below) -> dict[tuple, tuple[float, float]]:
    """Height of every end point and its distance to where the bridge meets the ground."""
    links = defaultdict(list)
    for way in ways:
        a, b = way.ends
        links[a].append((b, way.length))
        links[b].append((a, way.length))
    ground = {node: float(below(np.array([node[0]]), np.array([node[1]]))[0]) for node in links}
    fixed = {node for node in links if len(links[node]) == 1 or node in roads}
    away = {node: 0.0 if node in fixed else np.inf for node in links}
    level = {node: ground[node] for node in links}
    for _ in range(60):  # short chains settle quickly, and long ones need no more precision than this
        change = 0.0
        for node, near in links.items():
            if node in fixed:
                continue
            away[node] = min(away[node], min(away[other] + length for other, length in near))
            share = np.array([1 / max(length, 1.0) for _, length in near])
            fresh = float(share @ [level[other] for other, _ in near] / share.sum())
            change = max(change, abs(fresh - level[node]))
            level[node] = fresh
        if change < 0.02:
            break
    return {node: (level[node], 500.0 if np.isinf(away[node]) else away[node]) for node in links}


def profile(way: Way, level: dict, below) -> np.ndarray:
    """Height of the deck along the way, one value per metre."""
    (z0, d0), (z1, d1) = level[way.ends[0]], level[way.ends[1]]
    at = np.arange(len(way.line), dtype=float)
    t = at / max(at[-1], 1)
    away = np.minimum(d0 + at, d1 + at[-1] - at)
    under = below(way.line[:, 0], way.line[:, 1])
    reach = d0 + d1 + way.length
    clear = min(CLEARANCE * way.layer, 0.12 * reach)
    lifted = np.maximum(z0 + (z1 - z0) * t, under + np.minimum(clear, SLOPE.get(way.type, 0.07) * away))
    smooth = gaussian_filter1d(lifted, 6, mode="nearest")
    # The ends must stay where the neighbours meet them.
    return smooth + (lifted[0] - smooth[0]) * np.exp(-at / 6) + (lifted[-1] - smooth[-1]) * np.exp(-(at[-1] - at) / 6)


def build(features: list[dict], height: np.ndarray, grid: Grid, water=lambda x, y: np.full(np.shape(x), -np.inf), replaced=lambda item: False) -> tuple[Mesh, int]:
    mesh = Mesh()
    below = lambda x, y: np.maximum(sample(height, grid, x, y), water(x, y))
    ways = [way for way in (Way(item, grid.half) for item in features if is_bridge(item) and not replaced(item)) if way.length >= 3]
    if not ways:
        return mesh, 0
    roads = {_key(p) for item in features if item["kind"] == "highway" and item["shape"] == "line" and not is_bridge(item) for p in (item["points"][0], item["points"][-1])}
    level = _levels(ways, roads, below)
    for way in ways:
        _deck(mesh, way, profile(way, level, below), below)
    return mesh, len(ways)


def _deck(mesh: Mesh, way: Way, z: np.ndarray, below) -> None:
    foot = way.type in ("footway", "path", "steps", "cycleway", "pedestrian")
    thick = 0.45 if foot else 1.1
    # Few points on a straight, level deck and many on a curve.
    keep = _thin(np.column_stack([way.line, z * 3]), 0.25)
    path, top = way.line[keep], z[keep] + 0.06
    ahead = np.gradient(path, axis=0) if len(path) > 2 else np.repeat(path[-1:] - path[:1], 2, 0)
    ahead /= np.maximum(np.hypot(*ahead.T), 1e-6)[:, None]
    side = np.column_stack([-ahead[:, 1], ahead[:, 0]])
    half = way.width / 2
    row = lambda across, up: np.column_stack([path + side * across, top + up])
    run = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(path, axis=0).T))])
    surface = way.item["tags"].get("surface", "")
    floor = ("cobble", (0.10, 0.095, 0.085)) if surface in ("sett", "cobblestone") else ("cobble", PAVING) if foot else ("asphalt", ASPHALT)

    def strip(left, right, name, colour, **options):
        """A band between two rows of points, seen from the side where left is on the left when walking along."""
        n = len(left)
        i = np.arange(n - 1)
        faces = np.concatenate([np.column_stack([i, i + n, i + n + 1]), np.column_stack([i, i + n + 1, i + 1])])
        gap = np.linalg.norm(left - right, axis=1)
        mesh.add(np.concatenate([left, right]), faces, name, colour, uv=np.concatenate([np.column_stack([run, gap]), np.column_stack([run, 0 * run])]), **options)

    strip(row(half, 0), row(-half, 0), *floor)
    strip(row(-half, -thick), row(half, -thick), "concrete", CONCRETE)
    strip(row(-half, 0), row(-half, -thick), "concrete", CONCRETE)
    strip(row(half, -thick), row(half, 0), "concrete", CONCRETE)
    # Railings do not stop the player, because decks that join would otherwise wall each other off.
    for s in (-1, 1):
        inner, outer = s * (half - 0.2), s * half
        rail = 1.05 if foot else 0.9
        strip(row(max(inner, outer), rail), row(min(inner, outer), rail), "concrete", RAIL if foot else CONCRETE, solid=False)
        strip(row(max(inner, outer), 0), row(max(inner, outer), rail), "concrete", RAIL if foot else CONCRETE, solid=False)
        strip(row(min(inner, outer), rail), row(min(inner, outer), 0), "concrete", RAIL if foot else CONCRETE, solid=False)
    gap = 24.0 if foot else 32.0
    for at in np.arange(gap / 2, way.length, gap) if way.length > gap else ():
        i = int(at)
        x, y = way.line[i]
        foot_z = float(below(np.array([x]), np.array([y]))[0])
        if z[i] - foot_z < 3.2:
            continue
        j = min(i + 1, len(way.line) - 1)
        heading = np.degrees(np.arctan2(*(way.line[j] - way.line[j - 1])))
        mesh.box((x, y, foot_z - 6), (way.width * 0.45, 0.8 if foot else 1.6, z[i] - thick - foot_z + 6.05), "concrete", CONCRETE, heading=heading)


def _thin(points: np.ndarray, tolerance: float) -> np.ndarray:
    """Indices that keep the shape of the line (Douglas-Peucker), at most 40 m apart."""
    kept, stack = {0, len(points) - 1}, [(0, len(points) - 1)]
    while stack:
        a, b = stack.pop()
        if b - a < 2:
            continue
        chord = points[a] + (points[b] - points[a]) * np.linspace(0, 1, b - a + 1)[:, None]
        off = np.linalg.norm(points[a:b + 1] - chord, axis=1)
        middle = a + int(np.argmax(off)) if off.max() > tolerance else (a + b) // 2
        if off.max() > tolerance or b - a > 40:
            kept.add(middle)
            stack += [(a, middle), (middle, b)]
    return np.array(sorted(kept))


def spans(features: list[dict], half: float) -> list:
    """Outlines of all decks, to keep the start point from under them."""
    return [LineString(item["points"]).buffer(WIDTH.get(item["type"], FOOT) / 2 + 1) for item in features
            if is_bridge(item) and len(item["points"]) > 1 and np.abs(np.asarray(item["points"])).max() < half]
