"""Open an outer shell for the rooms inside it: whatever stands in their space goes, and the doors become real openings.

Works on the triangles that were added to a mesh since the house was begun, in metres of the scene.
"""

from __future__ import annotations

import numpy as np
from shapely import constrained_delaunay_triangles, intersects, linestrings, polygons, prepare, union_all
from shapely.geometry import LineString, Polygon, box
from shapely.geometry.polygon import orient

from .house import House
from .plan import storeys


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


def open_up(m, house: House, since: dict) -> None:
    """m is a mesh whose scene() turns metres of the house's builder into metres of the scene."""
    turn = lambda ring: m.scene(np.asarray(ring)[:, :2])
    house.settle()
    levels = storeys(house)
    run: list = []
    for level in levels:  # equal storeys together
        if run and abs(run[-1][2] - (level.z - 0.05)) < 0.02 and run[-1][0].symmetric_difference(level.shape).area < 0.5:
            run[-1][2] = level.z + level.high - 0.05
        else:
            run.append([level.shape, level.z - 0.05, level.z + level.high - 0.05])
    for shape, low, high in run:
        for part in getattr(shape.buffer(-0.012, join_style="mitre"), "geoms", [shape.buffer(-0.012, join_style="mitre")]):
            scene = Polygon(turn(house.outside(part.exterior.coords)), [turn(house.outside(h.coords)) for h in part.interiors])
            carve(m, since, scene, low, high)
    for door in house.doors:
        a = np.radians(door.heading)
        out, side = np.array([np.sin(a), np.cos(a)]), np.array([-np.cos(a), np.sin(a)])
        p, w, deep = door.place, door.width / 2, house.depth + 0.02
        ring = lambda x, y0, y1: [p - side * x + out * y0, p + side * x + out * y0, p + side * x + out * y1, p - side * x + out * y1]
        carve(m, since, Polygon(turn(ring(w, 0.62, -deep))), door.z + 0.03, door.z + door.high)
        frame, wall = door.frame, (0.42, 0.415, 0.39)
        e, z0, z1 = 0.0, door.z, door.z + door.high
        q = [p - side * w + out * e, p + side * w + out * e, p + side * w - out * deep, p - side * w - out * deep]
        m.quad((*q[0], z0 + 0.02), (*q[1], z0 + 0.02), (*q[2], z0), (*q[3], z0), "concrete", (0.25, 0.24, 0.225))
        m.quad((*q[3], z1), (*q[2], z1), (*q[1], z1), (*q[0], z1), "plaster", wall)
        m.quad((*q[1], z0), (*q[1], z1), (*q[2], z1), (*q[2], z0), "plaster", wall)
        m.quad((*q[0], z1), (*q[0], z0), (*q[3], z0), (*q[3], z1), "plaster", wall)
        # The leaves hang here in the game; from far away one dark pane stands for them.
        s = p - out * 0.12
        m.quad((*(s - side * w), z0), (*(s + side * w), z0), (*(s + side * w), z1), (*(s - side * w), z1), "doorway", (0.03, 0.036, 0.04), solid=False)
        for x in (-w, w):
            m.box((*(p + side * x * (1 + 0.045 / w) + out * 0.03), z0), (0.10, 0.16, door.high + 0.1), "painted_metal", frame, heading=door.heading, solid=False)
        m.box((*(p + out * 0.03), z1), (door.width, 0.16, 0.10), "painted_metal", frame, heading=door.heading, solid=False)
