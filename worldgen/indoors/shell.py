"""Open an outer shell for the rooms inside it: whatever stands in their space goes, and the doors become real openings.

Works on the triangles that were added to a mesh since the house was begun, in metres of the scene.
"""

from __future__ import annotations

import hashlib
import json
import os
import pickle
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
from shapely import constrained_delaunay_triangles, intersects, linestrings, polygons, prepare, union_all
from shapely.geometry import LineString, Polygon, box
from shapely.geometry.polygon import orient

from ..config import CACHE_DIR
from .house import HALF, Door, House, whole
from .plan import DOOR_HIGH, HEAD, LEAF, ends, lay_out, storeys


def _flat(shape) -> np.ndarray:
    """Triangles of a shape in the plane, (n, 3, 2)."""
    parts = []
    for part in getattr(shape, "geoms", [shape]):
        if part.geom_type == "Polygon" and part.area > 1e-5:
            parts += [np.asarray(orient(t).exterior.coords)[:3, :2] for t in constrained_delaunay_triangles(part).geoms]
    return np.array(parts).reshape(-1, 3, 2)


def _spread(corner: np.ndarray, plane: np.ndarray, rest: np.ndarray, new: np.ndarray, turned: bool) -> np.ndarray:
    """Values at the corners of a triangle, carried to new triangles in its plane."""
    m = np.linalg.solve(np.c_[plane, np.ones(3)], np.c_[corner, rest])
    values = np.c_[new.reshape(-1, 2), np.ones(len(new) * 3)] @ m
    values = values.reshape(-1, 3, values.shape[1])
    return values[:, ::-1] if turned else values


def subtract(v: np.ndarray, n: np.ndarray, uv: np.ndarray, shape, low: float, high: float) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Triangles without what lies inside an upright prism."""
    c = v.reshape(-1, 3, 3)
    x0, y0, x1, y1 = shape.bounds
    near = np.flatnonzero((c[..., 0].max(1) > x0) & (c[..., 0].min(1) < x1) & (c[..., 1].max(1) > y0) & (c[..., 1].min(1) < y1) & (c[..., 2].max(1) > low) & (c[..., 2].min(1) < high))
    if not len(near):
        return v, n, uv
    up = np.abs(np.cross(c[near, 1, :2] - c[near, 0, :2], c[near, 2, :2] - c[near, 0, :2])) < 1e-5  # upright faces have no area from above
    prepare(shape)
    hit = np.zeros(len(near), bool)
    if up.any():
        p = c[near[up]][..., :2]
        d = np.stack([np.hypot(*(p[:, j] - p[:, i]).T) for i, j in ((0, 1), (1, 2), (2, 0))], 1).argmax(1)
        a, b = p[np.arange(len(p)), d], p[np.arange(len(p)), (d + 1) % 3]
        hit[up] = intersects(shape, linestrings(np.stack([a, b], 1)))
    if (~up).any():
        p = c[near[~up]][..., :2]
        hit[~up] = intersects(shape, polygons(np.concatenate([p, p[:, :1]], 1)))
    drop, fresh = [], []
    rest = np.concatenate([n, uv], 1).reshape(-1, 3, 5)
    for k, upright in zip(near[hit], up[hit]):
        t = c[k]
        if upright:
            i = int(np.argmax([np.hypot(*(t[(j + 1) % 3] - t[j])[:2]) for j in range(3)]))
            way = t[(i + 1) % 3, :2] - t[i, :2]
            way = way / max(np.hypot(*way), 1e-9)
            s = (t[:, :2] - t[0, :2]) @ way
            if np.ptp(s) < 1e-4:
                continue
            line = LineString([t[0, :2] + way * (s.min() - 0.01), t[0, :2] + way * (s.max() + 0.01)]).intersection(shape)
            spans = [np.sort((np.asarray(g.coords)[[0, -1]][:, :2] - t[0, :2]) @ way) for g in getattr(line, "geoms", [line]) if g.geom_type == "LineString" and g.length > 1e-3]
            if not spans:
                continue
            plane, away = np.c_[s, t[:, 2]], union_all([box(q[0], low, q[1], high) for q in spans])
        else:
            plane, away = t[:, :2], shape
            z = t[:, 2]
            if np.ptp(z) > 1e-3:  # a slope: only where it lies between the two heights
                gx, gy, g0 = np.linalg.solve(np.c_[plane, np.ones(3)], z)
                g = np.array([gx, gy])
                size = np.hypot(*g)
                o, side = -g * (g0 - low) / size ** 2, np.array([-g[1], g[0]]) / size * 1e3
                e = g / size * (high - low) / size
                away = shape.intersection(Polygon([o + side, o - side, o - side + e, o + side + e]))
            elif not low < z[0] < high:
                continue
        face = Polygon(plane)
        if face.area < 1e-6 or not away.intersects(face):
            continue
        if not face.exterior.is_ccw:
            face = orient(face)
            turned = True
        else:
            turned = False
        left = face.difference(away)
        if left.area > face.area * 0.99999:
            continue
        drop.append(k)
        new = _flat(left)
        if len(new):
            fresh.append(_spread(t, plane, rest[k], new, turned))
    if not drop:
        return v, n, uv
    keep = np.ones(len(c), bool)
    keep[drop] = False
    data = np.concatenate([np.concatenate([c, rest], 2)[keep], *fresh])
    return data[..., :3].reshape(-1, 3), data[..., 3:6].reshape(-1, 3), data[..., 6:].reshape(-1, 2)


def carve(mesh, since: dict, shape, low: float, high: float, skip=()) -> None:
    for key, parts in mesh.groups.items():
        if key[0] in skip:
            continue
        for i in range(since.get(key, 0), len(parts)):
            parts[i] = subtract(*parts[i], shape, low, high)


def part(house: House, others: list[House]) -> None:
    """Leave to the houses that stand already what they share with this one: some annexes are drawn a little into their neighbour."""
    for v in house.volumes:
        taken = [q.shape for other in others for q in other.volumes if q.shape.intersects(v.shape) and q.base < v.base + v.storeys * v.sh - 1.0 and q.base + q.storeys * q.sh > v.base + 1.0]
        if sum(q.intersection(v.shape).area for q in taken) > 0.5:
            v.shape = next(iter(whole(v.shape.difference(union_all(taken)), 6.0)), v.shape)


def _spaces(m, house: House, inset: float) -> list[tuple[Polygon, float, float]]:
    """What the rooms of a house fill, as upright prisms in metres of the scene. Equal storeys are one prism."""
    turn = lambda ring: m.scene(np.asarray(ring)[:, :2])
    run: list = []
    for level in storeys(house):
        if run and abs(run[-1][2] - (level.z - 0.05)) < 0.02 and run[-1][0].symmetric_difference(level.shape).area < 0.5:
            run[-1][2] = level.z + level.high - 0.05
        else:
            run.append([level.shape, level.z - 0.05, level.z + level.high - 0.05])
    return [(Polygon(turn(house.outside(p.exterior.coords)), [turn(house.outside(h.coords)) for h in p.interiors]), low, high) for shape, low, high in run for p in whole(shape.buffer(-inset, join_style="mitre"))]


def clear(m) -> None:
    """Take out of the rooms what other builders put there: walls of a neighbour, the roof of a shed, steps, paving. Goes over the finished model."""
    spaces = [space for house in m.houses for space in _spaces(m, house, HALF + 0.035)]  # the frames of the doors reach 2 cm into the room
    bounds = [(*shape.bounds, low, high) for shape, low, high in spaces]
    for parts in m.groups.values():
        v, n, uv = (np.concatenate([p[i] for p in parts]) for i in range(3))
        c = v.reshape(-1, 3, 3)
        low, high = c.min(1), c.max(1)
        near = np.zeros(len(c), bool)
        for x0, y0, x1, y1, z0, z1 in bounds:
            near |= (high[:, 0] > x0) & (low[:, 0] < x1) & (high[:, 1] > y0) & (low[:, 1] < y1) & (high[:, 2] > z0) & (low[:, 2] < z1)
        pick = np.repeat(near, 3)
        some = v[pick], n[pick], uv[pick]
        for space in spaces:
            some = subtract(*some, *space)
        parts[:] = [(v[~pick], n[~pick], uv[~pick]), some]


def open_up(m, house: House, since: dict) -> None:
    """m is a mesh whose scene() turns metres of the house's builder into metres of the scene."""
    for key, parts in m.groups.items():  # one long list is carved much faster than many short ones
        first = since.get(key, 0)
        if len(parts) > first + 1:
            parts[first:] = [tuple(np.concatenate([p[i] for p in parts[first:]]) for i in range(3))]
    house.settle()
    for door in house.doors:
        _keep_to_one_part(house, door)
    for space in _spaces(m, house, 0.012):
        carve(m, since, *space)
    for door in house.doors:
        _doorway(m, house, since, door)


def _keep_to_one_part(house: House, door: Door) -> None:
    """Where a door reaches over a gap between two parts of a house, a wall would end in the middle of it: it keeps to the wider part."""
    a = np.radians(door.heading)
    out, side = np.array([np.sin(a), np.cos(a)]), np.array([-np.cos(a), np.sin(a)])
    floor = union_all([v.shape for v in house.volumes if v.base < door.z + 0.5 < v.base + v.sh * v.storeys]).buffer(-house.depth, join_style="mitre")
    behind = door.place - out * (house.depth + 0.6)
    line = LineString([behind - side * door.width / 2, behind + side * door.width / 2]).intersection(floor)
    parts = [q for q in getattr(line, "geoms", [line]) if q.length > 0.5]
    if len(parts) > 1:
        ends = np.asarray(max(parts, key=lambda q: q.length).coords)
        door.place, door.width = door.place + side * ((ends.mean(0) - behind) @ side), float(np.hypot(*(ends[-1] - ends[0]))) - 0.2


def _doorway(m, house: House, since: dict, door: Door) -> None:
    turn = lambda ring: m.scene(np.asarray(ring)[:, :2])
    a = np.radians(door.heading)
    out, side = np.array([np.sin(a), np.cos(a)]), np.array([-np.cos(a), np.sin(a)])
    p, w, deep = door.place, door.width / 2, house.depth + 0.02
    ring = lambda x, y0, y1: [p - side * x + out * y0, p + side * x + out * y0, p + side * x + out * y1, p - side * x + out * y1]
    carve(m, since, Polygon(turn(ring(w, 0.62, -deep - 0.25))), door.z + 0.03, door.z + door.high)  # deeper than the wall: panes may stand back, and walls run a little askew
    frame, wall = door.frame, (0.42, 0.415, 0.39)
    e, z0, z1 = 0.0, door.z, door.z + door.high
    q = [p - side * w + out * e, p + side * w + out * e, p + side * w - out * deep, p - side * w - out * deep]
    m.quad((*q[0], z0 + 0.02), (*q[1], z0 + 0.02), (*q[2], z0), (*q[3], z0), "concrete", (0.25, 0.24, 0.225))
    m.quad((*q[3], z1), (*q[2], z1), (*q[1], z1), (*q[0], z1), "plaster", wall)
    m.quad((*q[1], z0), (*q[1], z1), (*q[2], z1), (*q[2], z0), "plaster", wall)
    m.quad((*q[0], z1), (*q[0], z0), (*q[3], z0), (*q[3], z1), "plaster", wall)
    # The leaves hang here in the game; from far away one pane stands for them, on which the shader draws n leaves to both sides of the middle.
    s, n = p - out * 0.12, max(1, round(w / 1.15))
    m.quad((*(s - side * w), z0), (*(s + side * w), z0), (*(s + side * w), z1), (*(s - side * w), z1), "doorway", (0.22, 0.225, 0.23), solid=False, uv=[(-n * 2.8, 0), (n * 2.8, 0), (n * 2.8, 3.3), (-n * 2.8, 3.3)])
    for x in (-w, w):
        m.box((*(p + side * x * (1 + 0.045 / w) + out * 0.03), z0), (0.10, 0.16, door.high + 0.1), "painted_metal", frame, heading=door.heading, solid=False)
    m.box((*(p + out * 0.03), z1), (door.width, 0.16, 0.10), "painted_metal", frame, heading=door.heading, solid=False)


# ---------------------------------------------------------------- the way out on the roof

def _stairs_up(blob: bytes) -> list[tuple]:
    """Stairs that reach the highest storey of a house, in metres of its builder: a place in it, its walls, and (place, heading) of the doors it could have."""
    house = pickle.loads(blob)
    try:
        lay_out(house)
    except Exception:  # noqa: BLE001  the insides tell what is wrong with it
        return []
    result = []
    for s in house.shafts:
        if s.kind == "stairs" and s.high == house.levels[-1].index and len(house.levels) > 1:
            around = house.outside(s.shape.buffer(house.depth - HALF + 0.012, join_style="mitre").exterior.coords)
            doors = []
            for middle, _, out in ends(s):
                d = out @ house.axes
                doors.append(((house.outside(middle + out * (house.depth - HALF + 0.012))).tolist(), float(np.degrees(np.arctan2(*d)))))
            result.append((house.outside(s.shape.centroid.coords[0]).tolist(), around.tolist(), doors, house.levels[-1].z + house.levels[-1].high))
    return result


def heads(m, workers: int = 6) -> None:
    """Give houses with a flat roof a stair that goes on to it, where nothing else stands on the roof. Goes over the finished model, before it is written."""
    jobs = [(house, pickle.dumps(house)) for house in m.houses if house.roofs and max(v.storeys for v in house.volumes) > 1]
    code = b"".join(p.read_bytes() for p in sorted(Path(__file__).parent.glob("*.py")))
    keep = CACHE_DIR / "roof_stairs.json"
    known = json.loads(keep.read_text("utf-8")) if keep.exists() else {}
    marks = [hashlib.sha1(code + blob).hexdigest()[:20] for _, blob in jobs]
    fresh = [k for k, mark in enumerate(marks) if mark not in known]
    if fresh:
        os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
        with ProcessPoolExecutor(min(workers, len(fresh))) as pool:
            for k, found in zip(fresh, pool.map(_stairs_up, [jobs[k][1] for k in fresh])):
                known[marks[k]] = found
        keep.parent.mkdir(parents=True, exist_ok=True)
        keep.write_text(json.dumps(known if len(known) < 2000 else {mark: known[mark] for mark in marks}), "utf-8")
    corners = np.concatenate([p[0].reshape(-1, 3, 3) for parts in m.groups.values() for p in parts])
    low, high = corners.min(1), corners.max(1)
    def stands(ring, z0: float, z1: float) -> bool:  # whether something of the model reaches into a prism
        shape = Polygon(m.scene(np.asarray(ring)[:, :2]))
        x0, y0, x1, y1 = shape.bounds
        near = np.flatnonzero((high[:, 0] > x0) & (low[:, 0] < x1) & (high[:, 1] > y0) & (low[:, 1] < y1) & (high[:, 2] > z0) & (low[:, 2] < z1))
        return any(shape.intersects(LineString(t).buffer(0.01)) for t in corners[near][..., :2])
    for (house, _), mark in zip(jobs, marks):
        for place, ring, doors, z in known[mark]:
            roof = next((r for r in house.roofs if abs(r[1] - z) < 0.15 and r[0].buffer(0.1).contains(Polygon(ring))), None)
            if roof is None or stands(Polygon(ring).buffer(-0.5, join_style="mitre").exterior.coords, z + 0.15, z + HEAD):
                continue
            free = []
            for k, (spot, heading) in enumerate(doors):
                out, side = np.array([np.sin(np.radians(heading)), np.cos(np.radians(heading))]), np.array([np.cos(np.radians(heading)), -np.sin(np.radians(heading))])
                ahead = [np.array(spot) + side * x + out * y for x, y in ((-0.7, 0.1), (0.7, 0.1), (0.7, 2.6), (-0.7, 2.6))]
                if roof[0].contains(Polygon(ahead)) and not stands(ahead, z + 0.1, z + 2.0):
                    free.append(k)
            if free:
                _head(m, house, place, np.array(ring), doors[free[0]], free[0], z, *roof[2:])
                break


def _head(m, house: House, place, ring: np.ndarray, door, number: int, z: float, surface: str, colour) -> None:
    """The little house over the end of a stair, with an opening in the roof under it."""
    inner = Polygon(ring).buffer(-0.024, join_style="mitre")
    carve(m, {}, Polygon(m.scene(np.asarray(inner.exterior.coords)[:, :2])), z - 0.05, z + HEAD)
    since = {key: len(parts) for key, parts in m.groups.items()}
    m.prism(ring, z - 0.05, z + HEAD, surface, colour)
    m.prism(np.asarray(Polygon(ring).buffer(0.22, join_style="mitre").exterior.coords)[:, :2], z + HEAD, z + HEAD + 0.14, "concrete", (0.36, 0.355, 0.34), bottom=True)
    house.doors.append(Door(np.array(door[0]), door[1], LEAF, z, DOOR_HIGH, main=False, roof=True))
    _doorway(m, house, since, house.doors[-1])
    house.spec["head"] = ((float(place[0]), float(place[1])), number)
