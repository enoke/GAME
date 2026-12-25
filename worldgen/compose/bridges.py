"""Bridges and raised roads from map lines. The map knows where they run, the terrain at both ends how high."""

from __future__ import annotations

from collections import defaultdict
from copy import copy

import numpy as np
from scipy.ndimage import gaussian_filter1d
from scipy.spatial import cKDTree
from shapely.geometry import LineString

from ..geo import Grid
from ..mesh import Mesh
from .ground import road_width
from .terrain import _along, sample

WIDTH = {"motorway": 10, "trunk": 10, "primary": 10, "secondary": 9, "tertiary": 8, "motorway_link": 6, "trunk_link": 6, "primary_link": 6, "unclassified": 6, "residential": 6,
         "service": 4.5, "pedestrian": 5, "track": 3.5, "steps": 2.5, "rail": 5.2, "light_rail": 4.6, "narrow_gauge": 4.0, "secondary_link": 6, "tertiary_link": 6, "living_street": 5}
FOOT = 3.0
CLEARANCE = 5.0  # metres above what lies below, per level
SLOPE = {"steps": 0.5, "footway": 0.12, "path": 0.12, "cycleway": 0.08, "rail": 0.03, "light_rail": 0.04}
RAILS = ("rail", "light_rail", "narrow_gauge")
ASPHALT, PAVING, CONCRETE, RAIL = (0.075, 0.075, 0.078), (0.17, 0.16, 0.14), (0.30, 0.29, 0.27), (0.20, 0.20, 0.20)
AIR = 0.35  # metres between the ground and a low deck


def is_bridge(item: dict) -> bool:
    way = item["kind"] == "highway" and item["type"] not in ("proposed", "construction") or item["kind"] == "railway" and item["type"] in RAILS
    return way and item["shape"] == "line" and item["tags"].get("bridge") not in (None, "no") and not item["tags"].get("tunnel")


def is_fast(item: dict) -> bool:
    """High speed rail. The tracks at its platforms are often tagged as slow ones."""
    tags = item["tags"]
    return item["kind"] == "railway" and (tags.get("highspeed") == "yes" or any(word in tags.get("name", "") for word in ("高速鐵路", "高鐵", "新幹線")))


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
        self.width = max(WIDTH.get(self.type, FOOT), road_width(item) + 1.0 if "lanes" in item["tags"] else 0.0)
        self.length = float(len(self.line) - 1)
        self.goes_on = False, False  # whether a way on the ground begins at its ends, see plan()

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
    clear = min(12.0 if is_fast(way.item) else CLEARANCE * way.layer, 0.12 * reach)
    lifted = np.maximum(z0 + (z1 - z0) * t, under + np.minimum(clear, SLOPE.get(way.type, 0.07) * away))
    smooth = gaussian_filter1d(lifted, float(np.clip(way.length / 10, 6, 70)) if way.length > 200 else 6, mode="nearest")
    # The ends must stay where the neighbours meet them.
    return smooth + (lifted[0] - smooth[0]) * np.exp(-at / 6) + (lifted[-1] - smooth[-1]) * np.exp(-(at[-1] - at) / 6)


def build(features: list[dict], height: np.ndarray, grid: Grid, water=lambda x, y: np.full(np.shape(x), -np.inf), replaced=lambda item: False, decks: list | None = None) -> tuple[Mesh, int]:
    """decks: what plan() gave, if the ground has been shaped for them since."""
    mesh = Mesh()
    below = lambda x, y: np.maximum(sample(height, grid, x, y), water(x, y))
    decks = plan(features, below, grid.half, replaced) if decks is None else decks
    for way, z in decks:
        _deck(mesh, way, z, below)
    return mesh, len(decks)


def _profiles(ways: list[Way], features: list[dict], below) -> list[tuple[Way, np.ndarray]]:
    roads = {_key(p) for item in features if item["kind"] in ("highway", "railway") and item["shape"] == "line" and not is_bridge(item) for p in (item["points"][0], item["points"][-1])}
    level = _levels(ways, roads, below)
    return _side_by_side([(way, profile(way, level, below)) for way in ways])


def _side_by_side(decks: list[tuple[Way, np.ndarray]], reach: float = 20.0) -> list[tuple[Way, np.ndarray]]:
    """The tracks of a fast railway share one level, though the map draws each of them on its own."""
    fast = [i for i, (way, _) in enumerate(decks) if is_fast(way.item)]
    if len(fast) < 2:
        return decks
    decks = list(decks)
    places = np.concatenate([decks[i][0].line[:, :2] for i in fast])
    size = np.cumsum([0, *(len(decks[i][1]) for i in fast)])
    tree = cKDTree(places)
    near = tree.query_ball_point(places[::4], reach, return_sorted=False)
    for _ in range(3):
        heights = np.concatenate([decks[i][1] for i in fast])
        even = np.array([heights[n].mean() for n in near])
        for k, i in enumerate(fast):
            a, b = size[k], size[k + 1]
            at = np.arange((-a) % 4, b - a, 4)
            if len(at) > 1:
                decks[i] = decks[i][0], np.interp(np.arange(b - a), at, even[(a + at) // 4])
    return decks


def plan(features: list[dict], below, half: float, replaced=lambda item: False) -> list[tuple[Way, np.ndarray]]:
    """All bridges of a region with the height of their decks, so that one which crosses several squares fits together."""
    ways = [way for way in (Way(item, half) for item in features if is_bridge(item) and not replaced(item)) if way.length >= 3]
    if not ways:
        return []
    ground = {_key(p) for item in features if item["kind"] == "highway" and item["shape"] == "line" and not is_bridge(item) for p in item["points"]}
    for way in ways:
        way.goes_on = tuple(end in ground for end in way.ends)
    return _onto_each_other(_profiles(ways, features, below))


def _onto_each_other(decks: list[tuple[Way, np.ndarray]]) -> list[tuple[Way, np.ndarray]]:
    """A footbridge that ends on the deck of the road beside it ends at the height of that deck."""
    size = np.cumsum([0, *(len(z) for _, z in decks)])
    lines, heights = np.concatenate([way.line for way, _ in decks]), np.concatenate([z for _, z in decks])
    owner, tree = np.repeat(np.arange(len(decks)), np.diff(size)), cKDTree(lines)
    result = []
    for i, (way, z) in enumerate(decks):
        at, z = np.arange(len(z), dtype=float), z.copy()
        for end, along in ((0, at), (-1, at[-1] - at)):
            near = [k for k in tree.query_ball_point(way.line[end], 8.0) if decks[owner[k]][0].width > way.width and np.hypot(*(lines[k] - way.line[end])) < decks[owner[k]][0].width / 2]
            if near:
                off = heights[min(near, key=lambda k: np.hypot(*(lines[k] - way.line[end])))] - z[end]
                z += off * np.exp(-along / 3) * (abs(off) < 0.6)
        result.append((way, z))
    return result


def clear(height: np.ndarray, grid: Grid, decks: list[tuple[Way, np.ndarray]], move=(0.0, 0.0)) -> np.ndarray:
    """Take away the ground that would come through a deck, and bring the way before its ends up to it."""
    result, under = height.copy(), np.zeros(height.shape, bool)
    for way, z in decks:
        line = way.line - np.asarray(move, float)
        near = np.nonzero(np.abs(line).max(1) < grid.half - way.width / 2 - 4)[0]
        if len(line) < 3 or not len(near):
            continue
        ahead = np.gradient(line, axis=0)
        side = np.column_stack([-ahead[:, 1], ahead[:, 0]]) / np.maximum(np.hypot(*ahead.T), 1e-6)[:, None]
        t = np.clip((np.minimum(near, len(line) - 1 - near) - grid.spacing) / 3.0, 0, 1)  # nearer to its ends a hole would reach out into the way before it
        top = z[near] - AIR * t * t * (3 - 2 * t)
        for across in np.arange(-way.width / 2 - 0.6, way.width / 2 + 0.7, 1.0):
            row, col = (np.rint(v).astype(int) for v in grid.index(*(line[near] + side[near] * across).T))
            low = height[row, col] - z[near] < 1.5  # else the way leads into a slope, and the map knows more than the heights
            np.minimum.at(result, (row[low], col[low]), top[low])
            under[row[t > 0], col[t > 0]] = True
    for way, z in decks:
        for (x, y), level, goes_on in zip(way.line[[0, -1]] - np.asarray(move, float), z[[0, -1]], way.goes_on):
            if not goes_on or max(abs(x), abs(y)) > grid.half - 12:  # some end at the wall of a house
                continue
            gap, (row, col) = level - float(sample(result, grid, np.array([x]), np.array([y]))[0]), (int(round(float(v))) for v in grid.index(x, y))
            if 0.03 < gap < 0.6:
                part = np.s_[row - 4:row + 5, col - 4:col + 5]
                away = np.hypot(*(v - w for v, w in zip(np.meshgrid(grid.x()[part[1]], grid.y()[part[0]]), (x, y))))
                t = np.clip((8.0 - away) / 5.0, 0, 1)
                raised = np.maximum(result[part], np.minimum(result[part] + gap * t * t * (3 - 2 * t), level))
                result[part] = np.where(under[part], result[part], raised)
    return result


def piece(mesh: Mesh, way: Way, z: np.ndarray, below, limit: float, move: tuple[float, float], avoid=None) -> None:
    """Draw the parts of a planned bridge whose middle lies in a square around move, in metres of that square."""
    line = way.line - move
    middle = (line[1:] + line[:-1]) / 2
    inside = np.concatenate([[False], (middle >= -limit).all(1) & (middle < limit).all(1), [False]]).astype(int)
    for first, last in zip(np.nonzero(np.diff(inside) == 1)[0], np.nonzero(np.diff(inside) == -1)[0]):
        if last - first < 1:
            continue
        part = copy(way)
        part.line, part.length = line[first:last + 1], float(last - first)
        _deck(mesh, part, z[first:last + 1], below, int(first), avoid)


def _deck(mesh: Mesh, way: Way, z: np.ndarray, below, start: int = 0, avoid=None) -> None:
    """start is the metre of the whole bridge at which this part begins. avoid(x, y) tells where no pillar may stand."""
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
    for at in np.arange(gap / 2 + (gap * np.ceil(max(start - gap / 2, 0) / gap)), start + way.length, gap) if start + way.length > gap else ():
        i = int(at) - start
        if not 0 <= i < len(way.line):
            continue
        x, y = way.line[i]
        if avoid is not None and avoid(x, y):
            continue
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
