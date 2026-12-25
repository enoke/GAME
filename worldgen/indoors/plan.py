"""Lay out a house: storeys, corridors, stairs, lifts, toilets, rooms and the doors between them.

Works in metres of the house, whose x runs along its long side. From the highest storey down, corridors are drawn
through every wing; stairs stand at the same place on all storeys; what remains between corridor and windows is cut
into rooms at the piers of the facade. The same house always gives the same plan.
"""

from __future__ import annotations

import heapq
import zlib
from dataclasses import dataclass, field

import numpy as np
from shapely import box as boxes
from shapely import area as area_of
from shapely import contains_xy
from shapely import boundary, buffer, contains, difference, distance, get_num_geometries, intersection, length, make_valid, union_all
from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import nearest_points

from . import programme
from . import spine as crooks
from .house import HALF, House, whole

LEAF, DOUBLE, DOOR_HIGH = 0.95, 1.7, 2.1
FLIGHT, LANDING, TREAD = 1.3, 1.45, 0.28  # width of a flight, depth of a landing, depth of a step
LIFT = 1.1  # width of the doors of a lift
PARAPET = 1.05  # under an opening through which one looks into a hall
HEAD = 2.9  # height of the little house in which a stair ends on the roof


@dataclass
class Room:
    shape: Polygon
    kind: str
    number: str = ""
    label: str = ""
    tall: int = 1  # storeys that the room reaches through
    group: str = "room"  # corridor, stairs, lift, toilet, room
    shaft: object = None
    beside: object = None  # the edge of the strip it was cut from: (origin, along, into)
    holes: list = field(default_factory=list)  # openings high in the walls of a hall: middle, direction, width, from, to, whether one can walk through, storey
    theme: str = ""  # who uses it, see themes.py


@dataclass
class Way:
    """An opening in a wall between two rooms (indices on the storey, -1 outside)."""
    place: np.ndarray
    along: np.ndarray  # unit vector in the wall
    width: float
    high: float
    rooms: tuple[int, int]
    style: str = "leaf"  # leaf, double, open, entrance, lift; into a hall that begins on a lower storey: view (a hole above a parapet), gallery (a door)


@dataclass
class Shaft:
    kind: str  # stairs or lift
    shape: Polygon
    origin: np.ndarray  # corner at the landing
    along: np.ndarray  # up the first flight
    across: np.ndarray
    length: float
    width: float
    low: int = 0
    high: int = 0
    landing: float = LANDING


@dataclass
class Level:
    index: int
    z: float
    high: float
    shape: Polygon
    rooms: list[Room] = field(default_factory=list)
    ways: list[Way] = field(default_factory=list)
    lines: list = field(default_factory=list)
    corridor: Polygon | None = None
    halls: list = field(default_factory=list)
    twin: int | None = None  # storey with the same plan
    roof: bool = False  # only the head of a stair, with a door to the roof


@dataclass
class Line:
    path: LineString
    width: float
    wing: Polygon

    def band(self) -> Polygon:
        return self.path.buffer(self.width / 2, cap_style="flat", join_style="mitre")


# ---------------------------------------------------------------- rectangles

def _ticks(values: np.ndarray, merge: float) -> np.ndarray:
    values = np.sort(values)
    keep = [values[0]]
    for v in values[1:]:
        if v - keep[-1] > merge:
            keep.append(v)
    keep[-1] = max(keep[-1], values[-1])
    return np.array(keep)


def rectangles(shape, merge: float = 0.35, full: float = 0.97, step: float = 2.5) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """All rectangles along the axes that lie in a shape and cannot grow. Returns them as (x0, y0, x1, y1), and the grid they are made of."""
    points = []
    for part in whole(shape):
        for ring in (part.exterior, *part.interiors):
            p = np.asarray(ring.coords)[:, :2]
            points.append(p)
            for a, b in zip(p[:-1], p[1:]):
                d = np.abs(b - a)
                if min(d) > 0.4:  # a slanted side needs steps
                    points.append(a + (b - a) * np.linspace(0, 1, int(np.hypot(*d) / step) + 2)[:, None])
    points = np.concatenate(points)
    xs, ys = _ticks(points[:, 0], merge), _ticks(points[:, 1], merge)
    x0, y0 = np.meshgrid(xs[:-1], ys[:-1], indexing="ij")
    x1, y1 = np.meshgrid(xs[1:], ys[1:], indexing="ij")
    cells = boxes(x0, y0, x1, y1)
    inside = area_of(intersection(cells, shape)) >= full * area_of(cells) - 1e-9
    nx, ny = inside.shape
    found = []
    for i in range(nx):
        rows = np.ones(ny, bool)
        for j in range(i, nx):
            rows = rows & inside[j]
            if not rows.any():
                break
            wider = (i > 0 and inside[i - 1]), (j + 1 < nx and inside[j + 1])
            edge = np.flatnonzero(np.diff(np.r_[False, rows, False].astype(int)))
            for a, b in zip(edge[::2], edge[1::2]):
                if any(w is not False and w[a:b].all() for w in wider):
                    continue
                found.append((i, a, j + 1, b))
    found = np.array(found, int).reshape(-1, 4)
    rects = np.c_[xs[found[:, 0]], ys[found[:, 1]], xs[found[:, 2]], ys[found[:, 3]]] if len(found) else np.zeros((0, 4))
    return rects, found, xs, ys


def fill(shape, smallest: float, least: float, count: int = 12, merge: float = 0.35, full: float = 0.97, fresh: bool = False) -> list[tuple[float, float, float, float]]:
    """Rectangles that cover a shape one after the other, each as large as possible in what is still free. With fresh none overlaps another."""
    result = []
    if not whole(shape) or shape.area < smallest:
        return result
    rects, index, xs, ys = rectangles(shape, merge, full)
    if not len(rects):
        return result
    size = np.diff(xs)[:, None] * np.diff(ys)[None]
    free = np.ones_like(size)
    fits = np.minimum(rects[:, 2] - rects[:, 0], rects[:, 3] - rects[:, 1]) >= least
    rects, index = rects[fits], index[fits]
    while len(rects) and len(result) < count:
        total = np.zeros((len(xs), len(ys)))
        total[1:, 1:] = (size * free).cumsum(0).cumsum(1)
        a, b, c, d = index.T
        gain = total[c, d] - total[a, d] - total[c, b] + total[a, b]
        k = int(np.argmax(gain + 1e-4 * (rects[:, 2] - rects[:, 0]) * (rects[:, 3] - rects[:, 1])))
        if gain[k] < smallest:
            break
        result.append(tuple(float(v) for v in rects[k]))
        free[a[k]:c[k], b[k]:d[k]] = 0
        if fresh:
            rest = fill(shape.difference(box(*result[-1])), smallest, least, count - 1, merge, full, True)
            return result + rest
    return result


# ---------------------------------------------------------------- storeys

def _solid(shape, by: float = 0.6):
    """Without splinters and necks too narrow to walk through."""
    shape = union_all(whole(shape))  # where areas only touch, lines are left over, which GEOS cannot cut with areas
    core = shape.buffer(-by, join_style="mitre").buffer(by, join_style="mitre")
    return make_valid(core).intersection(make_valid(shape)) if not (core.is_valid and shape.is_valid) else core.intersection(shape)


def storeys(house: House) -> list[Level]:
    """Cut the volumes at the floor heights of the largest one."""
    master = max(house.volumes, key=lambda v: v.shape.area * v.storeys * v.sh)
    z0, sh = master.base, master.sh
    inset = house.depth - HALF
    low, high = min(v.base for v in house.volumes), max(v.base + v.storeys * v.sh for v in house.volumes)
    result = []
    for k in range(int(np.floor((low - z0) / sh + 0.2)), int(np.ceil((high - z0) / sh)) + 1):
        z = z0 + k * sh
        parts = [v.shape for v in house.volumes if v.base <= z + 0.4 and v.base + v.storeys * v.sh >= z + max(2.45, 0.7 * sh)]
        if not parts:
            continue
        shape = union_all([p.buffer(0.12, join_style="mitre") for p in parts]).buffer(-0.12 - inset, join_style="mitre")
        shape = house.local_shape(_solid(shape))
        if whole(shape, 6.0):
            result.append(Level(k, z, sh, whole(shape, 6.0)[0] if not house.spec.get("pieces") else union_all(whole(shape, 6.0))))
    return result


# ---------------------------------------------------------------- corridors

def _middle(rect, spec: dict, shape: Polygon, whole_shape: Polygon) -> list[LineString]:
    """The corridor of one wing."""
    x0, y0, x1, y1 = rect
    flat = (x1 - x0) >= (y1 - y0)
    long, short = max(x1 - x0, y1 - y0), min(x1 - x0, y1 - y0)
    w = spec["corridor"]
    across = lambda c: LineString([(x0, c), (x1, c)]) if flat else LineString([(c, y0), (c, y1)])
    low, high = (y0, y1) if flat else (x0, x1)
    if short < spec["least"]:
        return []
    if short < spec["single"]:
        # One row of rooms: the corridor runs on the side that looks into the building, or on the north side.
        middle = np.array(whole_shape.centroid.coords[0])[1 if flat else 0]
        side = 1 if middle - (low + high) / 2 > 1.0 else -1 if (low + high) / 2 - middle > 1.0 else 1
        side = spec.get("gallery", side)
        return [across(high - w / 2 if side > 0 else low + w / 2)]
    if short <= spec["ring"] or long <= spec["ring"]:
        return [across((low + high) / 2 + spec.get("shift", 0.0))]
    d = spec["room"] + w / 2
    ring = box(x0 + d, y0 + d, x1 - d, y1 - d)
    lines = [LineString(ring.exterior.coords)]
    if short - 2 * d - w > 17:  # the block inside the ring has two rows of rooms of its own
        a, b = (x0 + d, x1 - d) if flat else (y0 + d, y1 - d)
        c = (low + high) / 2
        lines.append(LineString([(a, c), (b, c)]) if flat else LineString([(c, a), (c, b)]))
    return lines


def _trim(lines: list[Line], shape: Polygon, tail: float) -> list[Line]:
    """Corridors end at the last crossing where only one room lies beyond it."""
    result = []
    for i, line in enumerate(lines):
        p = np.asarray(line.path.coords)
        if len(p) != 2:
            result.append(line)
            continue
        others = [o for j, o in enumerate(lines) if j != i]
        crossings = []
        for o in others:
            hit = line.path.intersection(o.band())
            if not hit.is_empty:
                for part in getattr(hit, "geoms", [hit]):
                    crossings += [line.path.project(Point(c)) for c in part.coords]
        start, end = 0.0, line.path.length
        if crossings:
            if 0 < min(crossings) < tail:
                start = min(crossings)
            if 0 < end - max(crossings) < tail:
                end = max(crossings)
        if end - start < 1.0:
            continue
        a, b = (np.array(line.path.interpolate(s).coords[0]) for s in (start, end))
        result.append(Line(LineString([a, b]), line.width, line.wing))
    return result


def _route(first, rest, shape, width: float) -> LineString | None:
    """A path with few bends from one part of a corridor to another, as wide as asked for everywhere."""
    x0, y0, x1, y1 = shape.bounds
    step = 0.5
    xs, ys = np.arange(x0 + step / 2, x1, step), np.arange(y0 + step / 2, y1, step)
    gx, gy = np.meshgrid(xs, ys, indexing="ij")
    free = contains_xy(shape.buffer(-width / 2 - 0.02, join_style="mitre"), gx, gy)
    ends = []
    for corridor in (first, rest):  # from the middle of one to the middle of the other, else they may touch at a corner only
        inside = [contains_xy(corridor.buffer(by), gx, gy) & free for by in (-0.6, step)]
        ends.append(next((cells for cells in inside if cells.any()), None))
    start, goal = ends
    if start is None or goal is None:
        return None
    ways = ((1, 0), (0, 1), (-1, 0), (0, -1))
    line = [(0.0, int(i), int(j), d, None) for i, j in np.argwhere(start) for d in range(4)]
    seen: dict = {}
    while line:
        cost, i, j, d, last = heapq.heappop(line)
        if (i, j, d) in seen:
            continue
        seen[i, j, d] = last
        if goal[i, j]:
            path, at = [], (i, j, d)
            while at is not None:
                path.append((xs[at[0]], ys[at[1]]))
                at = seen[at]
            return LineString(path[::-1]).simplify(0.05) if len(path) > 1 else None
        for e, (di, dj) in enumerate(ways):
            a, b = i + di, j + dj
            if (e - d) % 4 != 2 and 0 <= a < len(xs) and 0 <= b < len(ys) and free[a, b] and (a, b, e) not in seen:
                heapq.heappush(line, (cost + step + (4.0 if e != d else 0.0), a, b, e, (i, j, d)))
    return None


def _join(area, shape: Polygon, width: float):
    """Links between corridors that do not meet, or only at a neck too narrow to pass."""
    parted = lambda shape: sorted((core.buffer(0.45, join_style="mitre").intersection(shape) for core in whole(shape.buffer(-0.45, join_style="mitre"), 0.05)), key=lambda p: -p.area)
    area = _solid(area, 0.45)
    for _ in range(8):
        parts = parted(area)
        if len(parts) < 2:
            break
        first, rest = parts[0], min(parts[1:], key=lambda p: p.distance(parts[0]))
        a, b = (np.array(p.coords[0]) for p in nearest_points(first, rest))
        options = []
        if np.hypot(*(b - a)) < 0.3:  # they touch at a corner
            band = box(*(a - 0.8 * width), *(a + 0.8 * width))
            options.append((band.difference(shape).area * 0.02, band))
        ca, cb = np.array(first.centroid.coords[0]), np.array(rest.centroid.coords[0])
        for p, q in ((a, b), (ca, cb)):
            for bend in ((q[0], p[1]), (p[0], q[1])):
                path = LineString([p, bend, q]) if min(abs(q - p)) > 0.3 else LineString([p, q])
                band = path.buffer(width / 2, cap_style="square", join_style="mitre")
                options.append((band.difference(shape).area + 0.02 * path.length, band))
        band = min(options, key=lambda o: o[0])[1]
        if np.hypot(*(b - a)) >= 0.3 and band.difference(shape).area > 0.3:  # it would cut a corner of the house
            for wide in (width, 1.7, 1.4):
                around = _route(first, rest, shape, wide)
                if around is not None:
                    band = around.buffer(wide / 2, cap_style="square", join_style="mitre")
                    break
        band = band.intersection(shape)
        joined = area.union(band)
        if len(parted(joined)) >= len(parts):  # it cannot be reached
            area = union_all([p for p in parts if p is not rest])
            continue
        area = joined
    return _solid(area, 0.45)


def corridors(level: Level, above: list[Line], spec: dict, spine: list | None) -> list[Line]:
    shape = level.shape
    lines = []
    for line in above:
        part = line.path.intersection(shape.buffer(0.05))
        for piece in getattr(part, "geoms", [part]):
            if piece.geom_type == "LineString" and piece.length > 2.0:
                lines.append(Line(piece, line.width, line.wing))
    if spine is not None:
        if not above:
            for path in spine:
                part = path.intersection(shape)
                lines += [Line(p, spec["corridor"], shape) for p in getattr(part, "geoms", [part]) if p.geom_type == "LineString" and p.length > 2.0]
        return lines
    served = union_all([line.wing for line in lines]) if lines else None
    free = shape if served is None else shape.difference(served.buffer(0.3))
    limit = max(26.0, 0.05 * shape.area)
    for part in whole(free, limit):
        for rect in fill(part, limit, spec["least"], merge=0.8):
            lines += [Line(path, spec["corridor"], box(*rect)) for path in _middle(rect, spec, part, shape)]
    return _trim(lines, shape, spec["room"] + 3.5) if served is None else lines


# ---------------------------------------------------------------- strips of rooms

def _straight(shape, against, least: float = 1.0) -> list[tuple[np.ndarray, np.ndarray]]:
    """Straight parts of the outline of a room that lie along another shape, the room on their left."""
    near = against.buffer(0.03)
    result = []
    for part in whole(shape):
        part = part.simplify(0.004)  # a wall in many short pieces would seem too short for a door
        for ring in (part.exterior, *part.interiors):
            p = np.asarray(ring.coords)[:, :2]
            for a, b in zip(p[:-1], p[1:]):
                if np.hypot(*(b - a)) < 0.3:
                    continue
                hit = LineString([a, b]).intersection(near)
                for q in getattr(hit, "geoms", [hit]):
                    if q.geom_type == "LineString" and q.length > 0.3:
                        c, d = np.asarray(q.coords)[0], np.asarray(q.coords)[-1]
                        if (d - c) @ (b - a) < 0:
                            c, d = d, c
                        result.append((c, d))
    merged = []
    for a, b in result:  # neighbours in one line
        u = (b - a) / np.hypot(*(b - a))
        for k, (c, d) in enumerate(merged):
            v = (d - c) / np.hypot(*(d - c))
            if u @ v > 0.9995 and abs(np.cross(v, a - c)) < 0.05 and min(np.hypot(*(a - d)), np.hypot(*(b - c))) < 0.06:
                merged[k] = (c, b) if np.hypot(*(a - d)) < 0.06 else (a, d)
                break
        else:
            merged.append((a, b))
    return [(a, b) for a, b in merged if np.hypot(*(b - a)) >= least]


def strips(shape, corridor, depth: int = 0) -> list[tuple[Polygon, tuple | None]]:
    """Pieces with their edge along the corridor. An outer corner goes to the longer side, a bend is cut in the middle."""
    result = []
    for part in whole(shape, 0.8):
        edges = _straight(part, corridor)
        edges.sort(key=lambda e: -np.hypot(*(e[1] - e[0])))
        cut = None
        if len(edges) > 1 and depth < 14:
            cut = _corner(part, edges, 12.0) or _step(part, edges) or _corner(part, edges, 200.0)  # a cut longer than rooms are deep would run along the corridor
        if cut is None:
            result.append((part, edges[0] if edges else None))
            continue
        for piece in cut:
            result += strips(piece, corridor, depth + 1)
    return result


def _step(part: Polygon, edges: list) -> list[Polygon] | None:
    """Where a corridor becomes narrower or wider its edge goes on a little further in or out: a cut across the row of rooms there."""
    for a, b in edges:
        u = (b - a) / np.hypot(*(b - a))
        n = np.array([-u[1], u[0]])
        for c, d in edges:
            if c is a or (d - c) @ u < 0.99 * np.hypot(*(d - c)) or not 0.05 < abs((c - a) @ n) < 4.0 or min(np.hypot(*(d - c)), np.hypot(*(b - a))) < 1.9:
                continue
            for end, gap in ((b, (c - b) @ u), (a, (a - d) @ u)):
                if -0.1 < gap < 0.6:
                    pieces = whole(part.difference(LineString([end - n * 4.0, end + n * 80]).buffer(0.001, cap_style="flat")), 0.05)
                    if len(pieces) > 1 and all(not q.buffer(-0.95, join_style="mitre").is_empty for q in pieces[:2]):
                        return pieces
    return None


def _corner(part: Polygon, edges: list, longest: float) -> list[Polygon] | None:
    inner = part.buffer(-0.05)
    for a, b in edges:
        u = (b - a) / np.hypot(*(b - a))
        for end, ahead in ((b, u), (a, -u)):
            for c, d in edges:
                if (c is a and d is b) or min(np.hypot(*(end - c)), np.hypot(*(end - d))) > 0.1:
                    continue
                v = (d - c) / np.hypot(*(d - c))
                bend = np.degrees(np.arccos(np.clip(u @ v, -1, 1)))
                if 6 < bend < 55:  # a bend: cut between the two directions
                    n = np.array([-(u + v)[1], (u + v)[0]])
                    ray = LineString([end - n * 0.02, end + n / np.hypot(*n) * 80])
                elif bend >= 55 and inner.contains(Point(end + ahead * 0.3)):
                    ray = LineString([end - ahead * 0.02, end + ahead * 200])
                else:
                    continue
                reach = ray.intersection(part)
                first = next((g for g in getattr(reach, "geoms", [reach]) if g.geom_type == "LineString" and g.length > 0.5 and g.distance(Point(end)) < 0.1), None)
                if first is None or first.length > longest:
                    continue
                p = np.asarray(first.coords)
                w = (p[-1] - p[0]) / max(np.hypot(*(p[-1] - p[0])), 1e-9)
                pieces = whole(part.difference(LineString([p[0] - w * 0.05, p[-1] + w * 0.05]).buffer(0.001, cap_style="flat")), 0.05)
                if len(pieces) > 1 and all(not q.buffer(-0.95, join_style="mitre").is_empty for q in pieces[:2]) or len(pieces[0].interiors) < len(part.interiors):  # a ring is only opened by the first cut
                    return pieces
    # Inside a bend the rooms of both sides meet: cut at the corner of the outer wall that looks into it.
    ways = [(b - a) / np.hypot(*(b - a)) for a, b in edges if np.hypot(*(b - a)) > 3.0]
    if len(ways) > 1 and any(abs(np.cross(ways[0], w)) > 0.5 for w in ways[1:]):
        lines = [LineString(e) for e in edges]
        for ring in (part.exterior, *part.interiors):
            p = np.asarray(ring.coords)[:-1, :2]
            for i in range(len(p)):
                before, here, after = p[i - 1], p[i], p[(i + 1) % len(p)]
                u, v = here - before, after - here
                if min(np.hypot(*u), np.hypot(*v)) < 1.0 or np.cross(u, v) / np.hypot(*u) / np.hypot(*v) > -0.5 or min(q.distance(Point(here)) for q in lines) < 1.5:
                    continue
                for ahead in (u / np.hypot(*u), -v / np.hypot(*v)):
                    reach = LineString([here + ahead * 0.01, here + ahead * 200]).intersection(part)
                    first = next((g for g in getattr(reach, "geoms", [reach]) if g.geom_type == "LineString" and g.length > 0.5 and g.distance(Point(here)) < 0.1), None)
                    if first is None:
                        continue
                    end = np.asarray(first.coords)[-1]
                    pieces = whole(part.difference(LineString([here - ahead * 0.02, end + ahead * 0.05]).buffer(0.001, cap_style="flat")), 0.05)
                    if len(pieces) > 1 and pieces[1].area > 6 and all(sum(q.intersection(piece.buffer(0.05)).length for q in lines) > 2.4 for piece in pieces[:2]) or len(pieces[0].interiors) < len(part.interiors):
                        return pieces
    return None


class Strip:
    """A row of rooms along one straight edge of a corridor. t runs along the edge, d into the rooms."""

    def __init__(self, shape: Polygon, edge: tuple, piers: np.ndarray):
        a, b = edge
        self.shape, self.a = shape, a
        self.u = (b - a) / np.hypot(*(b - a))
        self.n = np.array([-self.u[1], self.u[0]])
        ring = np.asarray(shape.exterior.coords)[:, :2] - a
        self.t0, self.t1 = float((ring @ self.u).min()), float((ring @ self.u).max())
        self.edge = float(np.hypot(*(b - a)))
        # The usual depth, not that of the deepest corner.
        across = []
        for t in np.linspace(0.15, 0.85, 5) * self.edge:
            line = shape.intersection(LineString([a + self.u * t + self.n * 0.02, a + self.u * t + self.n * 90]))
            across.append(max((g.length for g in getattr(line, "geoms", [line]) if g.geom_type == "LineString" and g.distance(Point(a + self.u * t)) < 0.3), default=0.0))
        self.depth = float(np.median(across))
        self.piers = np.zeros(0)
        if len(piers):
            t, d = (piers[:, :2] - a) @ self.u, (piers[:, :2] - a) @ self.n
            near = (np.abs(piers[:, 2:] @ self.u) > 0.96) & (t > self.t0 - 0.2) & (t < self.t1 + 0.2) & (d > 1.0) & (d < self.depth + 2.5)
            self.piers = np.unique(np.round(t[near], 2))

    def cell(self, t0: float, t1: float, d0: float = -2.6, d1: float = 90.0) -> Polygon:
        a, u, n = self.a, self.u, self.n
        return Polygon([a + u * t0 + n * d0, a + u * t1 + n * d0, a + u * t1 + n * d1, a + u * t0 + n * d1])

    def snap(self, t: float, reach: float) -> float:
        if len(self.piers):
            best = self.piers[np.argmin(np.abs(self.piers - t))]
            if abs(best - t) <= reach:
                return float(best)
        return round(t, 1)


def piers(house: House, level: Level) -> np.ndarray:
    """Middles of the pieces of wall between windows on a storey: x, y and the direction of the wall."""
    rows = []
    for side in house.sides:
        w = side.windows
        w = w[(w[:, 2] < level.z + 2.0) & (w[:, 3] > level.z + 1.0)] if len(w) else w
        if len(w) < 1:
            continue
        w = w[np.argsort(w[:, 0])]
        a, b = house.local(side.a), house.local(side.b)
        u = (b - a) / max(np.hypot(*(b - a)), 1e-9)
        middles = (w[:-1, 1] + w[1:, 0]) / 2
        rows.append(np.c_[a + middles[:, None] * u, np.broadcast_to(u, (len(middles), 2))])
    return np.concatenate(rows) if rows else np.zeros((0, 4))


# ---------------------------------------------------------------- stairs, lifts and toilets

def stair_length(sh: float) -> float:
    """From the wall behind the lower landing to the wall behind the upper one."""
    return LANDING + (int(np.ceil(sh / 0.172 / 2)) - 1) * TREAD + LANDING


def _shaft_places(strip: Strip, need: float, wide: float, least: float) -> list[tuple[Polygon, dict]]:
    """Where a stair fits into a strip: across it when it is deep enough, otherwise along it."""
    result = []
    lo, hi = max(strip.t0, -0.01), min(strip.t1, strip.edge + 0.01)
    if strip.depth >= need:
        deep = strip.depth if strip.depth < need + 4.5 else need
        for t in np.arange(lo, hi - wide + 0.01, 0.6):
            t = strip.snap(t, 0.35) if len(strip.piers) else t
            if t < lo - 0.01 or t + wide > hi + 0.02:
                continue
            result.append((strip.cell(t, t + wide, 0.0, deep), dict(origin=strip.a + strip.u * t, along=strip.n, across=strip.u, length=deep, width=wide, landing=deep - need + LANDING)))
    elif strip.depth >= least:
        for t in np.arange(lo, hi - need + 0.01, 0.8):
            deep = min(strip.depth, 3.4)
            result.append((strip.cell(t, t + need, 0.0, deep), dict(origin=strip.a + strip.u * t + strip.n * deep, along=strip.u, across=-strip.n, length=need, width=deep, landing=LANDING)))
    return result


def _distances(corridor, spots: list, step: float = 1.0) -> tuple[np.ndarray, np.ndarray]:
    """Steps to walk along a corridor from the nearest of some spots."""
    from collections import deque
    x0, y0, x1, y1 = corridor.bounds
    xs, ys = np.arange(x0 + 0.4, x1, step), np.arange(y0 + 0.4, y1, step)
    from shapely import contains_xy
    gx, gy = np.meshgrid(xs, ys, indexing="ij")
    free = contains_xy(corridor.buffer(0.05), gx, gy)
    points = np.argwhere(free)
    if not len(points):
        return np.zeros((0, 2)), np.zeros(0)
    away = np.full(free.shape, np.inf)
    queue = deque()
    for s in spots:
        k = points[np.argmin(np.hypot(xs[points[:, 0]] - s[0], ys[points[:, 1]] - s[1]))]
        away[tuple(k)] = 0
        queue.append(tuple(k))
    while queue:
        i, j = queue.popleft()
        for a, b in ((i + 1, j), (i - 1, j), (i, j + 1), (i, j - 1)):
            if 0 <= a < free.shape[0] and 0 <= b < free.shape[1] and free[a, b] and away[a, b] == np.inf:
                away[a, b] = away[i, j] + step
                queue.append((a, b))
    return np.c_[xs[points[:, 0]], ys[points[:, 1]]], np.where(np.isinf(away[free]), 999.0, away[free])


def place_shafts(house: House, levels: list[Level], spec: dict, marks: dict[int, np.ndarray]) -> None:
    """Stairs from the top of every part down to the ground, lifts beside the first of them, toilets on every storey."""
    house.shafts, taken = [], []
    if len(levels) < 2 and not spec.get("toilets", True):
        return
    entry = max((lv.index for lv in levels if lv.index in {d for d, _, _ in house.spec["_entries"]}), default=levels[0].index)
    lobby = next((np.array(p) for d, p, _ in house.spec["_entries"]), None)
    everywhere = {lv.index: lv for lv in levels}
    need, wide = stair_length(levels[0].high) + 2 * HALF, 2 * FLIGHT + 0.12 + 2 * HALF
    small = max(lv.shape.area for lv in levels) < 260
    for level in sorted(levels, key=lambda v: -v.index):
        below = [everywhere[k] for k in everywhere if k <= level.index]
        rest = level.shape
        for lv in below:
            rest = rest.intersection(lv.shape.buffer(0.03))
        for lv in below:
            rest = rest.difference(union_all([lv.corridor, *lv.halls]))
        rest = _solid(rest, 0.1)  # the walls of two storeys differ by a few centimetres, and such slivers would tie all pieces together
        if level is not levels[0]:  # nothing lies below the lowest storey
            for part in whole(level.corridor, 0.5):
                while True:
                    mine = [s for s in house.shafts if s.kind == "stairs" and s.shape.distance(part) < 0.1 and s.high >= level.index]
                    spots, away = _distances(part, [s.shape.centroid.coords[0] for s in mine]) if mine else (None, None)
                    enough = len(mine) >= (1 if small or level.shape.area < 420 else 2)
                    if mine and (enough and away.max() < 42 or level.shape.area < 260 or len(mine) > 7):
                        break
                    aim = spots[np.argmax(np.where(away < 900, away, -1))] if mine else lobby if lobby is not None else np.array(part.centroid.coords[0])
                    best = None
                    for piece, edge in strips(rest, part):
                        if edge is None:
                            continue
                        strip = Strip(piece, edge, marks[level.index])
                        for shape, frame in _shaft_places(strip, need, wide, 2.5 if small else 2.7):
                            if not piece.buffer(0.04).contains(shape) or any(shape.intersects(t.buffer(-0.02)) for t in taken):
                                continue
                            gap = np.hypot(*(np.array(shape.centroid.coords[0]) - aim))
                            loss = abs(gap - (7.0 if not small else 3.0)) if not mine else gap
                            loss += 0.0 if frame["along"] @ strip.n > 0.5 else 3.0
                            ends = min(abs((np.array(shape.centroid.coords[0]) - strip.a) @ strip.u - e) for e in (strip.t0, strip.t1))
                            loss += min(ends, 6.0) * 0.5  # better at the end of a row than in its middle
                            foot = LineString([frame["origin"], frame["origin"] + frame["across"] * frame["width"]])
                            loss += 20.0 * sum(lv.corridor.distance(foot) > 0.12 for lv in below)
                            if level.shape.area < 420:
                                loss += 12.0 * _cuts(below, np.array([shape]))[0]
                            if best is None or loss < best[0]:
                                best = (loss, shape, frame)
                    if best is None and not any(s.kind == "stairs" and s.high >= level.index and s.shape.distance(q) < 0.1 for q in whole(level.shape) if q.distance(part) < 0.1 for s in house.shafts) and (best := _anywhere(house, below, need, wide, taken, 2.2) or _anywhere(house, below, need, wide, taken, 1.25)) is not None:
                        house.shafts.append(Shaft("stairs", best[0], low=levels[0].index, high=level.index, **best[1]))
                        taken.append(best[0])
                        for lv in below:
                            _lead(lv, house.shafts[-1], taken)
                        break
                    if best is None:  # nothing fits: the storey stays closed, see lay_out
                        break
                    if mine and best[0] > 40 and enough:
                        break
                    house.shafts.append(Shaft("stairs", best[1], low=levels[0].index, high=level.index, **best[2]))
                    taken.append(best[1])
                    for lv in below:  # before the next stairs stand in the way to its foot
                        if lv.shape.buffer(0.1).contains(best[1]):
                            _lead(lv, house.shafts[-1], taken)
                    if mine and _distances(part, [s.shape.centroid.coords[0] for s in house.shafts if s.high >= level.index and s.shape.distance(part) < 0.1])[1].max() > away.max() - 2:
                        break
    for shaft in house.shafts:  # a stair begins on the lowest storey that has a floor under it
        while shaft.low < shaft.high and not everywhere[shaft.low].shape.buffer(0.1).contains(shaft.shape) if shaft.low in everywhere else shaft.low < shaft.high:
            shaft.low += 1
    for shaft in house.shafts:
        for lv in levels:
            if shaft.low <= lv.index <= shaft.high:
                _lead(lv, shaft, taken)
    for lv in levels:  # the stairs, or the way to them, may have cut a corridor in two
        open_ = lv.shape.difference(union_all([*lv.halls, *taken])) if lv.halls or taken else lv.shape
        lv.corridor = _join(lv.corridor.difference(union_all(taken)) if taken else lv.corridor, open_, 1.7)
    main = house.shafts[:1]
    top = max(everywhere)
    common = {k: lv for k, lv in everywhere.items()}
    if spec.get("lift", True) and len(levels) >= 4 and not small and main:
        _beside(house, common, main[0], "lift", 2.5, marks, taken)
    if spec.get("toilets", True):
        for level in sorted(levels, key=lambda v: -v.index):
            have = [s for s in house.shafts if s.kind == "toilet" and s.high >= level.index]
            wanted = spec.get("wash") or (1 if level.shape.area < 1500 else 2 if level.shape.area < 3600 else 3)
            while len(have) < wanted:
                size = spec.get("lavatory") or (6.6 if level.shape.area > 420 else 2.6 if level.shape.area > 90 else 2.0)  # one room is enough where only men or only women live
                near = main[0] if main and not have else None
                before = len(house.shafts)
                _beside(house, {k: v for k, v in common.items() if k <= level.index}, near, "toilet", size, marks, taken, away=[s.shape for s in have])
                if len(house.shafts) == before:
                    break
                have.append(house.shafts[-1])


def _cuts(below: list[Level], spots) -> np.ndarray:
    """Into how many parts more a stair would cut the storeys: rooms behind it could not be reached."""
    parts = lambda shape: get_num_geometries(buffer(shape, -0.6))
    return sum(np.maximum(parts(difference(lv.shape, buffer(spots, 0.02))) - parts(lv.shape), 0) for lv in below)


def _anywhere(house: House, below: list[Level], need: float, wide: float, taken: list, before: float) -> tuple[Polygon, dict] | None:
    """A place for a stair in a house whose corridors leave none beside them: along the walls, so many metres before the door left free, where it takes least of the corridors."""
    space = below[0].shape
    for lv in below:
        space = space.intersection(lv.shape.buffer(0.03)).difference(union_all(lv.halls))
    space = _solid(space.difference(union_all(taken)), 0.1)
    if space.area < need * wide + 9.0:  # a stair in the only room leaves nothing but the stair
        return None
    clear = space
    for _, place, door in house.spec["_entries"]:
        a = np.radians(door.heading)
        inward = house.axes @ -np.array([np.sin(a), np.cos(a)])
        side = np.array([-inward[1], inward[0]])
        clear = clear.difference(Polygon([place - side * 0.9, place + side * 0.9, place + side * 0.9 + inward * before, place - side * 0.9 + inward * before]))
    x0, y0, x1, y1 = space.bounds
    found = []
    for along in np.array([(1.0, 0.0), (-1.0, 0.0), (0.0, 1.0), (0.0, -1.0)]):
        across = np.array([-along[1], along[0]])
        far, front = along * need + across * wide, across * wide / 2 - along * 0.55
        xs, ys = (np.unique(np.r_[np.arange(a + 0.02, b, 0.3), b - 0.02, *(c - s for c in (a + 0.02, b - 0.02) for s in (need, wide, -need, -wide))]) for a, b in ((x0, x1), (y0, y1)))
        o = np.stack(np.meshgrid(xs, ys, indexing="ij"), -1).reshape(-1, 2)
        spots = boxes(*np.minimum(o, o + far).T, *np.maximum(o, o + far).T)
        feet = boxes(*(o + front - 0.5).T, *(o + front + 0.5).T)
        ok = contains(clear.buffer(0.03), spots) & contains(space.buffer(0.03), feet)
        found += [(spot, a, along, across) for spot, a in zip(spots[ok], o[ok])]
    if not found:
        return None
    spots = np.array([f[0] for f in found])
    wall = space.boundary.buffer(0.12)
    loss = -1.0 * length(intersection(boundary(spots), wall)) + sum(area_of(intersection(spots, lv.corridor)) for lv in below) * 2.0 / len(below)
    feet = np.array([Point(a + across * wide / 2 - along * 0.55) for _, a, along, across in found])
    loss += sum(distance(feet, lv.corridor) for lv in below) * 1.5 / len(below)
    loss += 12.0 * _cuts(below, spots)
    spot, a, along, across = found[int(np.argmin(loss))]
    return Polygon(spot.exterior.coords), dict(origin=a, along=along, across=across, length=need, width=wide, landing=LANDING)


def _way_in(shaft: Shaft, hall) -> tuple | None:
    """The part of the wall of a stair along a corridor that lies at its landing: two ends, and whether it is the short side."""
    for a, b in _straight(shaft.shape, hall):
        u = (b - a) / np.hypot(*(b - a))
        t = np.sort([(a - shaft.origin) @ shaft.along, (b - shaft.origin) @ shaft.along])
        if abs(u @ shaft.along) < 0.3 and t[1] < 0.3 and np.hypot(*(b - a)) > 1.3:
            return a, b, True
        if abs(u @ shaft.along) > 0.9 and t[0] < shaft.landing - 0.95 and t[1] > 0.95:
            return a, b, False
    return None


def _lead(level: Level, shaft: Shaft, taken: list) -> None:
    """Take the corridor to a stair that stands away from it on this storey."""
    o, u, v = shaft.origin, shaft.along, shaft.across
    foot = LineString([o, o + v * shaft.width])
    free = level.shape.difference(union_all([*level.halls, *(t for t in taken if t is not shaft.shape)]))
    if (gap := level.corridor.distance(foot)) < 0.12:
        if gap > 0.01:  # too far for a door
            wider = [q.buffer(0.14, join_style="mitre") for q in (level.corridor, shaft.shape)]
            level.corridor = whole(union_all([level.corridor, wider[0].intersection(wider[1]).intersection(free)]).difference(shaft.shape))[0]
        if _way_in(shaft, _solid(level.corridor.difference(shaft.shape.buffer(0.005, join_style="mitre")), 0.55)) is not None:  # less than 1.1 m before the stair is too narrow
            return
    middle, best = o + v * shaft.width / 2, None
    for front, wide in ((middle - u * 0.75, 1.6), (o - v * 0.65 + u * 0.75, 1.4), (o + v * (shaft.width + 0.65) + u * 0.75, 1.4)):
        near = np.array(nearest_points(level.corridor, Point(front))[0].coords[0])
        for bend in ((near[0], front[1]), (front[0], near[1])):
            path = LineString([front, bend, near])
            band = path.buffer(wide / 2, cap_style="square", join_style="mitre")
            loss = band.difference(free.union(shaft.shape)).area + 0.03 * path.length
            if best is None or loss < best[0]:
                best = loss, band
    level.corridor = _solid(union_all([level.corridor, best[1].intersection(free)]).difference(shaft.shape), 0.3)


def _beside(house: House, levels: dict, near: Shaft | None, kind: str, wide: float, marks: dict, taken: list, away: list = ()) -> None:
    top = levels[max(levels)]
    rest = top.shape
    for lv in levels.values():
        rest = rest.intersection(lv.shape.buffer(0.03)).difference(union_all([lv.corridor, *lv.halls]))
    best, ends = None, [levels[k] for k in {min(levels), max(levels)}]
    for piece, edge in strips(rest, top.corridor):
        if edge is None:
            continue
        strip = Strip(piece, edge, marks[top.index])
        if strip.depth < 2.2:
            continue
        lo, hi = max(strip.t0, -0.01), min(strip.t1, strip.edge + 0.01)
        grid = np.arange(lo, hi - wide + 0.01, 0.4)
        if near is not None:  # wall to wall with the stairs
            t = (np.asarray(near.shape.exterior.coords)[:, :2] - strip.a) @ strip.u
            grid = np.r_[grid, t.max(), t.min() - wide]
        for t in grid:
            deep = min(strip.depth, 9.0) if strip.depth < 11 else 7.0
            if t < lo - 0.02 or t + wide > hi + 0.02:
                continue
            shape = strip.cell(t, t + wide, 0.0, deep if kind == "toilet" else min(deep, strip.depth))
            if 0.4 < shape.difference(piece).area < 0.12 * shape.area:  # a slanted outer wall
                shape = max(whole(shape.intersection(piece)), key=lambda p: p.area)
            if not piece.buffer(0.06).contains(shape) and shape.difference(piece).area > 0.4 or any(shape.buffer(-0.03).intersects(s) for s in taken):
                continue
            middle = np.array(shape.centroid.coords[0])
            loss = near.shape.distance(shape) * 1.0 if near is not None else 0.0
            if away:
                loss -= min(s.distance(shape) for s in away)
            loss += 0.05 * min(abs(t - lo), abs(t + wide - hi))
            if kind == "toilet" and strip.depth > 9:
                loss += 3
            if best is None or loss < best[0] - 1e-6:
                loss += 0.4 * max(_behind(ends, [*taken, shape]) - 6.0, 0.0)
            if best is None or loss < best[0] - 1e-6:
                best = (loss, shape, dict(origin=strip.a + strip.u * t, along=strip.n, across=strip.u, length=deep, width=wide))
    if best is not None:
        house.shafts.append(Shaft(kind, best[1], low=min(levels), high=max(levels), **best[2]))
        taken.append(best[1])


def _behind(levels: list[Level], taken: list) -> float:
    """The floor that shafts cut off from the corridor, on the storey where it is most."""
    most = 0.0
    for lv in levels:
        parts = whole(_solid(lv.shape.difference(union_all([lv.corridor, *lv.halls, *taken])), 0.35), 4.0)
        most = max(most, sum(q.area for q in parts if not _straight(q, lv.corridor, 1.3)))
    return most


# ---------------------------------------------------------------- the whole house

def _seed(*words) -> np.random.Generator:
    return np.random.default_rng(zlib.crc32("|".join(map(str, words)).encode()))


def _entries(house: House, levels: list[Level]) -> list[tuple]:
    """Doors from outside as (storey, place on the inner face, door)."""
    result = []
    for door in house.doors:
        if door.roof:
            continue
        level = min(levels, key=lambda lv: abs(lv.z - door.z))
        place = house.local(door.place)
        a = np.radians(door.heading)
        inward = house.axes @ -np.array([np.sin(a), np.cos(a)])
        result.append((level.index, place, door, inward))
    return result


def _approach(level: Level, place: np.ndarray, inward: np.ndarray, door, spec: dict, small: bool) -> Polygon | None:
    """The hall behind a door with its way to the corridor, around a corner of the house if need be."""
    hall = _lobby(level, place, inward, door, spec, small)
    behind = next((q for q in level.halls if q.distance(Point(place + inward * 0.6)) < 0.05), None)
    if level.corridor.is_empty or behind is not None and _straight(behind, level.corridor, 1.6) or behind is None and (hall is None or hall.is_empty):
        return hall
    if behind is None:
        hall = min(whole(hall), key=lambda p: p.distance(Point(place)))
        if hall.buffer(0.02).intersection(level.corridor).area > 0.05:
            return hall
    for wide in (2.2, 1.7, 1.4):
        way = _route(behind or hall, level.corridor, level.shape if behind is None else level.shape.union(behind.buffer(0.02)), wide)
        if way is not None:
            band = way.buffer(wide / 2, cap_style="square", join_style="mitre").intersection(level.shape)
            return band if behind is not None else hall.union(band)
    return hall


def _lobby(level: Level, place: np.ndarray, inward: np.ndarray, door, spec: dict, small: bool) -> Polygon | None:
    """From the door straight to the corridor, as wide as the strip of rooms allows."""
    wide = max(door.width + 0.6, 1.8 if small else spec.get("lobby", 6.0))
    side = np.array([-inward[1], inward[0]])
    cell = lambda half, reach: Polygon([place + side * half, place - side * half, place - side * half + inward * reach, place + side * half + inward * reach])
    ray = LineString([place + inward * 0.2, place + inward * 60]).intersection(level.corridor)
    if ray.is_empty:
        path = LineString([place + inward * 0.2, place + inward * 1.6])
        reach = 1.6 + HALF
        meet = level.corridor.distance(path)
        direct = cell(door.width / 2 + 0.3, 3.4).intersection(level.shape)
        a, b = nearest_points(Point(place + inward * 2.2), level.corridor)
        a, b = np.array(a.coords[0]), np.array(b.coords[0])
        link = LineString([a, b]).buffer(1.1, cap_style="square", join_style="mitre") if np.hypot(*(b - a)) > 0.05 else Polygon()
        return _solid(union_all([direct, link]).intersection(level.shape), 0.3)
    near = min((np.asarray(g.coords)[0] for g in getattr(ray, "geoms", [ray])), key=lambda c: np.hypot(*(np.asarray(c)[:2] - place)))
    reach = float(np.hypot(*(np.asarray(near)[:2] - place))) + 0.3
    hall = union_all([cell(wide / 2, reach), cell(min(wide / 2, 1.1), reach + 1.2)])  # the second meets a corridor that runs at an angle
    parts = whole(hall.intersection(level.shape), 0.5)
    return parts[0] if parts else None


def lay_out(house: House) -> None:
    """The storeys of a house with all their rooms and doors."""
    _divide(house)
    if house.spec.get("toilets", True) and not any(r.group in ("room", "hall") for lv in house.levels for r in lv.rooms):
        house.spec["toilets"], house.shafts = False, []  # too small: stairs and toilets take the whole hallway
        _divide(house)


def _divide(house: House) -> None:
    from . import furnish  # noqa: F401  brings in the kinds of rooms and houses of places_*.py
    house.settle()
    spec = {**programme.KINDS[house.kind], **house.spec}
    house.spec = spec
    levels = storeys(house)
    entries = _entries(house, levels)
    first = min((e[0] for e in entries), default=0)
    levels = [lv for lv in levels if lv.index >= min(first, 0)]
    index = lambda floor: floor - 1 + levels[0].index  # wishes of a house count storeys as people do, from 1
    spec["_floors"] = {index(k): rows for k, rows in spec.get("floors", {}).items()}
    spec["_rooms"], spec["_zones"] = ([{**own, "level": index(own["level"])} for own in spec.get(key, ())] for key in ("rooms", "zones"))
    spec["_looks"] = {index(k) if isinstance(k, int) else k: look for k, look in spec.get("looks", {}).items()}
    spec["_entries"] = [(e[0], e[1], e[2]) for e in entries]
    spine = [LineString(house.local(p)) for p in spec["spine"]] if "spine" in spec else None
    crooked = spine is None and "mode" not in spec and crooks.crooked(max((lv.shape for lv in levels), key=lambda s: s.area))
    small = max(lv.shape.area for lv in levels) < 260
    marks = {lv.index: piers(house, lv) for lv in levels}

    programme.carve(house, levels, spec, entries)  # halls, reading rooms and other large rooms come first
    above: list[Line] = []
    for level in sorted(levels, key=lambda v: -v.index):
        free = level.shape.difference(union_all(level.halls)) if level.halls else level.shape
        bare = Level(level.index, level.z, level.high, free)
        if crooked and not above:
            spine = crooks.corridors(free, spec) or None
        level.lines = above = [*level.lines, *corridors(bare, above, spec, spine)] if not level.lines else level.lines
        area = union_all([line.band() for line in level.lines]).intersection(free) if level.lines else Polygon()
        level.corridor = area
    for level in levels:
        own = [e for e in entries if e[0] == level.index]
        free = level.shape.difference(union_all(level.halls)) if level.halls else level.shape
        if level.corridor.is_empty and (len(levels) > 1 or len(own) != 1 or free.area > spec["alone"]):
            _hallway(level, own, free, spec, len(levels) > 1)
        if not level.corridor.is_empty:
            level.corridor = _join(level.corridor, free, spec["corridor"])
            for _, place, door, inward in own:
                bare = Level(level.index, level.z, level.high, free, corridor=level.corridor, halls=level.halls)
                lobby = _approach(bare, place, inward, door, spec, small)
                if lobby is not None:
                    level.corridor = _solid(union_all([level.corridor, lobby.buffer(0.01, join_style="mitre")]).intersection(free), 0.3)
            level.corridor = _widen(level.corridor, free)
            level.corridor = whole(level.corridor)[0] if not spec.get("pieces") else level.corridor
            if len(levels) == 1 and not level.halls and not whole(_solid(free.difference(level.corridor), 0.5), 3.0):
                level.corridor = Polygon()  # the hallway takes the whole house, which is one room then
    place_shafts(house, levels, spec, marks)
    planned = len(levels)
    levels = [lv for lv in levels if len(levels) == 1 or any(s.kind == "stairs" and s.low <= lv.index <= s.high for s in house.shafts) or lv.index == first]
    if len(levels) == 1 < planned and not levels[0].halls and levels[0].shape.area < min(spec["alone"], 60.0) and not any(s.low <= first <= s.high for s in house.shafts):
        levels[0].corridor = Polygon()  # no stair fits in, so it needs no hallway either
    for level in levels:
        _rooms(house, level, marks[level.index], spec, entries, len(levels))
    _outlooks(house, levels, spec)
    house.levels = levels
    programme.name_rooms(house, spec)
    _to_roof(house, spec)


def _outlooks(house: House, levels: list[Level], spec: dict) -> None:
    """Openings from the corridors of upper storeys into the halls that reach up to them, and the doors to galleries that
    a hall of its own asks for: doors = {storey: compass direction of the wall, seen from the hall}."""
    for floor in levels:
        for base in [r for r in floor.rooms if r.group == "hall" and r.tall > 1]:
            kind, shape = base.kind, base.shape
            doors = next((r["doors"] for r in spec["_rooms"] if r["level"] == floor.index and r["kind"] == kind and "doors" in r), {})
            for level in levels:
                if not floor.index < level.index < floor.index + base.tall:
                    continue
                up, side = level.z - floor.z, doors.get(level.index - levels[0].index + 1)
                for h, room in enumerate(level.rooms):
                    if room.group != "corridor" and not (room.group == "hall" and kind in programme.VIEWS):
                        continue
                    for a, b in _straight(room.shape, shape, 2.4):
                        long = float(np.hypot(*(b - a)))
                        u = (b - a) / long
                        out = np.array([-u[1], u[0]])  # from the hall into the room
                        towards = house.axes @ np.array([np.sin(np.radians(side)), np.cos(np.radians(side))]) if side is not None else None
                        if towards is not None and out @ towards > 0.7:
                            for t in (0.2, 0.8) if long > 9 else (0.5,):
                                level.ways.append(Way(a + u * long * t, u, DOUBLE, DOOR_HIGH, (h, -1), "gallery"))
                                base.holes.append((a + u * long * t, u, DOUBLE, up, up + DOOR_HIGH, True, level.index))
                        elif kind in programme.VIEWS and level.high > 3.0:
                            n, wide = int((long - 0.6) / 3.2), 2.94 if kind == "atrium" else 2.4  # beside an atrium one window follows the other
                            for k in range(n):
                                p = a + u * long * (k + 0.5) / n
                                if any(np.hypot(*(p - w.place)) < 1.4 + w.width / 2 for w in level.ways):
                                    continue
                                level.ways.append(Way(p, u, wide, min(level.high - 0.75, 2.5), (h, -1), "view"))
                                base.holes.append((p, u, wide, up + PARAPET, up + min(level.high - 0.75, 2.5), False, level.index))


def ends(shaft: Shaft) -> list[tuple[np.ndarray, np.ndarray, np.ndarray]]:
    """The walls of the upper landing in which a door to the roof could be: middle, direction along the wall, out."""
    o, u, v = shaft.origin, shaft.along, shaft.across
    return [(o + v * shaft.width / 2, v, -u), (o + u * shaft.landing / 2, u, -v), (o + v * shaft.width + u * shaft.landing / 2, u, v)]


def _to_roof(house: House, spec: dict) -> None:
    """One more storey for the stair that shell.heads() chose: spec["head"] = (a place in it, the number of its door in ends())."""
    if "head" not in spec:
        return
    top = house.levels[-1]
    place = Point(house.local(spec["head"][0]))
    shaft = next((s for s in house.shafts if s.kind == "stairs" and s.high == top.index and s.shape.contains(place)), None)
    if shaft is None:
        return
    shaft.high += 1
    middle, along, out = ends(shaft)[spec["head"][1]]
    room = Room(shaft.shape, "stairs", label=programme.ROOMS["stairs"]["name"], group="stairs", shaft=shaft)
    way = Way(middle + out * (house.depth - HALF), along, LEAF, DOOR_HIGH, (-1, 0), "entrance")
    house.levels.append(Level(top.index + 1, top.z + top.high, HEAD, shaft.shape, rooms=[room], ways=[way], roof=True))
    house.levels[-1].floor = top.floor + 1


def _widen(corridor, free) -> Polygon:
    """Take in the leftovers beside a corridor that are too narrow for a room."""
    corridor = union_all(whole(corridor))  # where shapes only touch a line stays behind, and that has no edge
    gap = free.difference(corridor)
    narrow = gap.difference(gap.buffer(-0.95, join_style="mitre").buffer(0.97, join_style="mitre"))
    for part in whole(narrow, 0.4):
        if part.buffer(0.05).intersection(corridor.boundary).length > 0.35 * part.length:
            corridor = corridor.union(part.buffer(0.02, join_style="mitre"))
    return _solid(corridor.intersection(free), 0.3)


def _hallway(level: Level, own: list, free, spec: dict, stairs: bool) -> None:
    """A small house: a short hall behind the door, against the longer wall."""
    x0, y0, x1, y1 = max(fill(free, 1.0, 1.0, 1) or [free.bounds], key=lambda r: (r[2] - r[0]) * (r[3] - r[1]))
    w = min(spec["corridor"], 1.5)
    if own:
        _, place, _, inward = own[0]
        end = place + inward * 60
        path = LineString([place, end]).intersection(free)
        path = max(getattr(path, "geoms", [path]), key=lambda g: g.length)
        if path.geom_type == "LineString" and path.length > 1.0:
            level.corridor = path.buffer(w / 2, cap_style="flat").intersection(free)
            level.lines = [Line(path, w, box(x0, y0, x1, y1))]
            return
    c = (y0 + y1) / 2 if x1 - x0 > y1 - y0 else (x0 + x1) / 2
    path = LineString([(x0, c), (x1, c)]) if x1 - x0 > y1 - y0 else LineString([(c, y0), (c, y1)])
    level.lines = [Line(path, w, box(x0, y0, x1, y1))]
    level.corridor = path.buffer(w / 2, cap_style="flat").intersection(free)


def _rooms(house: House, level: Level, marks: np.ndarray, spec: dict, entries: list, count: int) -> None:
    rooms: list[Room] = []
    free = level.shape
    for hall in level.halls:
        free = free.difference(hall)
    if level.corridor.is_empty:
        rooms.append(Room(whole(free)[0], programme.alone(house, level, spec)))
        rooms += _big(house, level, spec)
        level.rooms = rooms
        _doors(house, level, spec, entries)
        return
    shafts = [s for s in house.shafts if s.low <= level.index <= s.high]
    cells = union_all([s.shape for s in shafts]) if shafts else Polygon()
    level.corridor = _solid(level.corridor.difference(cells.buffer(0.005, join_style="mitre")), 0.3) if shafts else level.corridor
    level.corridor = whole(level.corridor)[0] if not spec.get("pieces") else level.corridor
    level.corridor = _arms(level.corridor, _solid(free.difference(union_all([level.corridor.buffer(0.001), cells.buffer(0.001, join_style="mitre")])), 0.35))
    level.corridor = _branch(level.corridor, _solid(free.difference(cells.buffer(0.001, join_style="mitre")), 0.35))
    level.corridor = _landing(level, shafts, free.difference(cells), [e for e in entries if e[0] == level.index])
    for part in whole(level.corridor):
        rooms.append(Room(part, "corridor", group="corridor"))
    for shaft in shafts:
        if shaft.kind == "toilet" and shaft.width > 5:  # one half for women, one for men
            row = Strip(shaft.shape, (shaft.origin, shaft.origin + shaft.across * shaft.width), np.zeros((0, 4)))
            for half in (0, 1):
                rooms.append(Room(whole(row.cell(half * shaft.width / 2, (half + 1) * shaft.width / 2).intersection(shaft.shape))[0], "toilet", group="toilet", shaft=shaft))
        else:
            rooms.append(Room(shaft.shape, shaft.kind, group=shaft.kind, shaft=shaft))
    rest = _solid(free.difference(union_all([level.corridor.buffer(0.001), cells.buffer(0.001, join_style="mitre")])), 0.35)
    turn = _seed(house.key, level.index % 3)  # three ways in turn, so that a tower does not need a file as large as itself
    for _ in range(3):
        loose, before = [], len(rooms)
        for piece, edge in strips(rest, level.corridor):
            if edge is None or np.hypot(*(edge[1] - edge[0])) < 1.2:
                loose.append(piece)
                continue
            made = programme.cut(house, level, Strip(piece, edge, marks), spec, turn, count)
            rooms += made
            if not made:
                loose.append(piece)
        if len(rooms) == before:
            break
        rest = rest.difference(union_all([r.shape.buffer(0.002, join_style="mitre") for r in rooms[before:]]))  # a strip may have an arm that its rooms do not reach
        rest = _solid(rest, 0.35)
        loose = whole(rest, 0.8)
    for piece in loose:  # what no corridor touches belongs to the neighbour with the longest common wall
        if piece.area < 0.8:
            continue
        best, wall = None, 0.6
        for room in rooms:
            if room.group in ("room",) and room.kind not in programme.CLOSED:
                common = piece.buffer(0.03).intersection(room.shape.boundary).length
                if common > wall:
                    best, wall = room, common
        if best is not None:
            joined = whole(union_all([best.shape.buffer(0.02, join_style="mitre"), piece.buffer(0.02, join_style="mitre")]).buffer(-0.02, join_style="mitre"))
            if len(joined) == 1 and piece.area < 0.7 * best.shape.area:
                best.shape = joined[0]
                continue
        if piece.area > 5 and not piece.buffer(-0.75, join_style="mitre").is_empty:
            rooms.append(Room(piece, programme.back_room(piece.area, spec), group="room"))
    rooms = [part for room in rooms for piece in _parted(room, spec) for part in _shorter(piece, level.corridor)]
    rooms += _big(house, level, spec)
    level.rooms = rooms
    _doors(house, level, spec, entries)


def _shorter(room: Room, corridor) -> list[Room]:
    """A long strip, as behind a stair, becomes a row of small rooms, one behind the other."""
    piece = room.shape
    ring = np.asarray(piece.minimum_rotated_rectangle.exterior.coords)[:4]
    a, b, c = ring[:3] if np.hypot(*(ring[1] - ring[0])) > np.hypot(*(ring[2] - ring[1])) else ring[1:]
    long, across = np.hypot(*(b - a)), (c - b) / np.hypot(*(c - b))
    if room.group != "room" or room.kind in ("carrel", "exhibition") or long < 9.0 or piece.area / long > 3.3:
        return [room]
    cuts = [LineString([p - across, p + across * 60]).buffer(0.001) for p in a + (b - a) * np.linspace(0, 1, int(np.ceil(long / 7.0)) + 1)[1:-1, None]]
    parts = sorted(whole(piece.difference(union_all(cuts)), 1.5), key=lambda q: q.distance(corridor))
    room.shape = parts[0]
    return [room, *(Room(q, "storage", beside=room.beside, group="room") for q in parts[1:])]


def _arms(corridor, rest) -> Polygon:
    """A strip less than 3.2 m wide is no good room. With rooms behind it that hardly touch the corridor it belongs to the corridor."""
    broad = whole(rest.buffer(-1.6, join_style="mitre").buffer(1.62, join_style="mitre").intersection(rest), 12.0)
    touch = lambda a, b: a.buffer(0.06).intersection(b.boundary).length
    for part in whole(_solid(rest.difference(union_all(broad)), 0.5), 12.0):
        x, y = np.asarray(part.minimum_rotated_rectangle.exterior.coords.xy)
        long = max(np.hypot(x[1] - x[0], y[1] - y[0]), np.hypot(x[2] - x[1], y[2] - y[1]))
        if long > 8.0 and any(np.hypot(*(b - a)) > 1.6 for a, b in _straight(part, corridor)) and any(touch(part, q) > max(6.0, 2.0 * touch(corridor, q)) for q in broad):
            corridor = corridor.union(part.buffer(0.02, join_style="mitre").intersection(union_all([rest, corridor]).buffer(0.01)))
    return whole(_solid(corridor, 0.3))[0] if corridor.geom_type == "Polygon" else _solid(corridor, 0.3)


def _branch(corridor, free) -> Polygon:
    """Where much of a storey lies far from its corridor, a side corridor goes into the middle of it."""
    for _ in range(4):
        far = whole(_solid(free.difference(corridor.buffer(12.5)), 1.5), 45.0)
        done = True
        for part in far:
            home = next((q for q in whole(free.difference(corridor.buffer(0.01)), 90.0) if q.intersects(part)), None)
            if home is None:
                continue
            ring = np.asarray(part.minimum_rotated_rectangle.exterior.coords)[:4]
            sides = sorted(((ring[i], ring[(i + 1) % 4], ring[(i + 2) % 4], ring[(i + 3) % 4]) for i in (0, 1)), key=lambda s: np.hypot(*(s[1] - s[0])))
            a, b, c, d = sides[1]  # along its middle
            line = LineString([(a + d) / 2, (b + c) / 2]).intersection(home.buffer(-1.0))
            line = max((q for q in getattr(line, "geoms", [line]) if q.geom_type == "LineString"), key=lambda q: q.length, default=None)
            if line is None or line.length < 3.0:
                continue
            joined = _join(corridor.union(line.buffer(0.95, cap_style="square", join_style="mitre").intersection(home)), free, 1.9)
            if joined.geom_type == "Polygon" and joined.area > corridor.area + 5.0:
                corridor, done = joined, False
                break
        if done:
            break
    return corridor


def _landing(level: Level, shafts: list[Shaft], free, own: list):
    """The corridor of a storey. Where it takes a small storey altogether, only what lies before the stair stays, and the rest is a room."""
    stairs = [s for s in shafts if s.kind == "stairs"]
    if own or len(stairs) != 1 or level.corridor.area < 12 or whole(_solid(free.difference(level.corridor.buffer(0.01)), 0.6), 3.0):
        return level.corridor
    s = stairs[0]
    a, b = s.origin - s.across * 5.0, s.origin + s.across * (s.width + 5.0)
    before = Polygon([a, a - s.along * 1.7, b - s.along * 1.7, b]).intersection(level.corridor)
    before = max(whole(before, 0.5), key=lambda q: -q.distance(Point(s.origin + s.across * s.width / 2)), default=None)
    rest = whole(_solid(level.corridor.difference(before), 0.6), 6.0) if before is not None else []
    return before if rest and min(np.ptp(np.asarray(rest[0].exterior.coords)[:, :2], axis=0)) > 2.0 else level.corridor


def _parted(room: Room, spec: dict) -> list[Room]:
    """Two parts of a room that only a neck joins, too narrow to pass, become rooms of their own. Slits are filled in."""
    if room.group != "room":
        return [room]
    neck = HALF + 0.42
    shape = whole(_solid(room.shape, neck), 1.2)
    if not shape:
        return []
    room.shape = shape[0]
    cores = whole(room.shape.buffer(-neck, join_style="mitre"), 0.3)
    if len(cores) < 2:
        return [room]
    main = whole(cores[0].buffer(neck, join_style="mitre").intersection(room.shape))[0]
    rest = whole(_solid(room.shape.difference(main.buffer(0.001, join_style="mitre")), 0.35), 2.0)
    room.shape = main
    return [room, *(Room(part, programme.back_room(part.area, spec), beside=room.beside) for part in rest)]


def _big(house: House, level: Level, spec: dict) -> list[Room]:
    names = spec.get("halls", {})
    result = []
    for i, hall in enumerate(level.halls):
        kind, tall, low = level_hall(spec, level, i)
        if low == level.index:
            result.append(Room(whole(hall)[0], kind, tall=tall, group="hall"))
    return result


def level_hall(spec: dict, level: Level, i: int) -> tuple[str, int, int]:
    return spec["_halls"][(level.index, i)]


# ---------------------------------------------------------------- doors

def _doors(house: House, level: Level, spec: dict, entries: list) -> None:
    """Every room gets a door to the corridor. Rooms without one are entered through a neighbour."""
    rooms, ways = level.rooms, []
    halls = [i for i, r in enumerate(rooms) if r.group == "corridor"]
    for number, place, door, inward in entries:
        if number != level.index:
            continue
        inside = next((i for i, r in enumerate(rooms) if r.shape.buffer(0.5).contains(Point(place + inward * (house.depth + 0.4)))), None)
        if inside is not None:
            ways.append(Way(place, np.array([-inward[1], inward[0]]), door.width, door.high, (-1, inside), "entrance"))
    reached, taken = set(halls), []
    if not halls:
        reached = {0} if rooms else set()
    for i, room in enumerate(rooms):
        if i in reached or room.group == "lift":
            if room.group == "lift":  # where a corridor passes its front
                room.kind, s = "lift", room.shaft
                c = s.origin + s.across * s.width / 2
                h = next((h for h in halls if rooms[h].shape.contains(Point(c - s.along * 0.5))), None)
                if h is not None:
                    ways.append(Way(c, s.across, LIFT, 2.12, (h, i), "lift"))
                    taken.append(c)
            continue
        for h in halls if room.kind != "bath" or not spec.get("shared") else ():
            made = _openings(room, i, rooms[h], h, spec, level, taken, [w for w in ways if w.style == "entrance"])
            ways += made
            if made:
                reached.add(i)
    for i in halls[1:]:  # parts of a corridor that touch
        pass
    while True:
        fresh = []
        for i, room in enumerate(rooms):
            if i in reached or room.group in ("lift", "stairs"):
                continue
            options = []
            for j in reached:
                if rooms[j].group in ("stairs", "lift", "toilet", "corridor") or rooms[j].kind in programme.CLOSED:
                    continue
                for a, b in _straight(room.shape, rooms[j].shape, LEAF + 0.35):
                    options.append((np.hypot(*(b - a)), j, a, b))
            pairs = {j: max((o for o in options if o[1] == j), key=lambda o: o[0]) for j in {o[1] for o in options}}
            for long, j, a, b in sorted(pairs.values(), key=lambda o: -o[0])[:2 if room.kind == "bath" and spec.get("shared") else 1]:
                u = (b - a) / long
                wide = {"double": DOUBLE, "wide": 2.4}.get(programme.ROOMS[room.kind].get("door"), LEAF) if room.group == "hall" else LEAF
                wide = wide if wide + 0.35 < long else LEAF
                ways.append(Way(a + u * _clear(a, u, long, wide, taken, room.shape), u, wide, DOOR_HIGH, (j, i), "leaf" if wide == LEAF else "double"))
                taken.append(ways[-1].place)
                fresh.append(i)
        if not fresh:
            break
        reached |= set(fresh)
    keep = [i for i, r in enumerate(rooms) if i in reached or r.group == "lift"]
    order = {old: new for new, old in enumerate(keep)} | {-1: -1}
    level.rooms = [rooms[i] for i in keep]
    level.ways = [Way(w.place, w.along, w.width, w.high, (order[w.rooms[0]], order[w.rooms[1]]), w.style) for w in ways if w.rooms[0] in order and w.rooms[1] in order]


def _clear(a, u, long: float, width: float, taken: list, room: Polygon, first: float | None = None) -> float:
    """A place for a door along a wall where no other door is near, and not in a corner of the room that comes to a point."""
    options = [first] if first is not None else []
    options += [long / 2, width / 2 + 0.3, long - width / 2 - 0.3, long / 3, 2 * long / 3]
    n, inner = np.array([-u[1], u[0]]), room.buffer(0.05)
    deep = lambda s: inner.contains(LineString([a + u * s + n * 0.1, a + u * s + n]).buffer(0.4, cap_style="flat"))
    fits = [s for s in (*options, *np.arange(width / 2 + 0.1, long - width / 2 - 0.1, 0.4)) if width / 2 + 0.1 <= s <= long - width / 2 - 0.1 and all(np.hypot(*(a + u * s - t)) > width + 0.25 for t in taken)]
    return next((s for s in fits if deep(s)), fits[0] if fits else long / 2)


def _openings(room: Room, i: int, hall: Room, h: int, spec: dict, level: Level, taken: list, front: list[Way]) -> list[Way]:
    edges = _straight(room.shape, hall.shape, 1.25 if room.group != "stairs" else 1.0)
    if room.group == "stairs":
        s = room.shaft
        # Only the landing is open: the edge that lies along its first metres.
        result = []
        for a, b in edges:
            u = (b - a) / np.hypot(*(b - a))
            t = np.sort([(a - s.origin) @ s.along, (b - s.origin) @ s.along])
            if abs(u @ s.along) < 0.3 and t[1] < 0.3:  # the short end
                wide = min(max(np.hypot(*(b - a)) - 0.4, 0.9), 2.4)
                result.append(Way((a + b) / 2, u, wide, min(level.high - 0.75, 2.4), (h, i), "open"))
            elif abs(u @ s.along) > 0.9 and t[0] < s.landing:
                c = s.origin + s.along * s.landing / 2
                long = np.hypot(*(b - a))
                p = a + u * (np.clip((c - a) @ u, 0.7, long - 0.7) if long > 1.4 else long / 2)  # not into the wall beside it
                result.append(Way(p, u, min(s.landing - 0.3, 1.2, long - 0.1), min(level.high - 0.75, 2.4), (h, i), "open"))
        return result[:1]
    if not edges:
        return []
    edges.sort(key=lambda e: -np.hypot(*(e[1] - e[0])))
    a, b = edges[0]
    long = float(np.hypot(*(b - a)))
    u = (b - a) / long
    result = []
    info = programme.ROOMS[room.kind]
    style = info.get("door", "leaf")
    wide = {"leaf": LEAF, "double": DOUBLE, "open": min(long - 0.6, 2.8), "wide": min(long - 0.6, 2.4)}[style]
    if wide + 0.3 > long or wide < LEAF:
        style, wide = "leaf", LEAF
    high = min(level.high - 0.75, 2.4) if style in ("open", "wide") else DOOR_HIGH
    if room.group == "toilet" and long > 5:
        spots = [long * 0.25, long * 0.75]
    elif long > 7.0 and room.shape.area > 55 and info.get("two", True):
        spots = [1.0 + wide / 2, long - 1.0 - wide / 2]
    elif room.group == "hall" and long > 16:
        spots = [long * 0.2, long * 0.8]
    else:
        spots = [long / 2 if style != "leaf" else wide / 2 + 0.35 if i % 2 else long - wide / 2 - 0.35]
    for way in front if room.group == "hall" else ():  # one looks from the front door into the hall behind the corridor
        s = (way.place - a) @ u
        if abs(way.along @ u) > 0.95 and wide / 2 + 1 < s < long - wide / 2 - 1 and hall.shape.buffer(0.1).contains(LineString([(way.place + a + u * s) / 2, a + u * s])):
            spots[int(np.argmin(np.abs(np.array(spots) - s)))] = s
    for s in spots:
        s = _clear(a, u, long, wide, taken, room.shape, s)
        p = a + u * s
        result.append(Way(p, u, wide, high, (h, i), "leaf" if style == "leaf" else "open" if style == "open" else "double"))
        taken.append(p)
    return result
