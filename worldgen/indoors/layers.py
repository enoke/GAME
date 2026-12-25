"""Thin things that lie on each other: pages, plates, labels, keys, pictures on their mounts.

Two faces that look the same way and lie almost in one plane cut each other along a crooked line on the screen, because places
are stored in steps and drawn with few digits far from the middle of a scene. So the one in front is moved up.
"""

from __future__ import annotations

import numpy as np
from shapely import STRtree, union_all
from shapely.geometry import Polygon

STEP = 0.003  # metres between a face and the one that it lies on


def leaves(parts: list[tuple]) -> list[dict]:
    """The flat faces of a piece: which corners belong to them, the way they look, how far out they lie, their outline and their paint."""
    result = []
    for k, (v, n, mark, paint) in enumerate(parts):
        v, n = np.asarray(v, float).reshape(-1, 3, 3), np.asarray(n, float).reshape(-1, 3, 3)
        up = np.cross(v[:, 1] - v[:, 0], v[:, 2] - v[:, 0])
        long = np.linalg.norm(up, axis=1)
        up /= np.maximum(long, 1e-12)[:, None]
        even = (long > 1e-7) & ((n * up[:, None]).sum(2).min(1) > 0.9998)
        if not even.any():
            continue
        ids = np.flatnonzero(even)
        planes = np.round(np.c_[up[ids], (v[ids, 0] * up[ids]).sum(1) * 10], 3)
        _, group = np.unique(planes, axis=0, return_inverse=True)
        for g in range(group.max() + 1):
            t = ids[group.reshape(-1) == g]
            way = up[t[0]]
            side = np.cross(way, (0, 0, 1.0) if abs(way[2]) < 0.9 else (1.0, 0, 0))
            side /= np.linalg.norm(side)
            flat = union_all([Polygon(np.c_[c @ side, c @ np.cross(way, side)]) for c in v[t]])
            first = t[0] * 3
            result.append(dict(part=k, corners=(t[:, None] * 3 + np.arange(3)).reshape(-1), way=way, out=float((v[t] @ way).mean()), flat=flat,
                               look=(*np.round(paint[first], 3), round(float(mark[first]), 2)) if len(np.unique(np.round(paint[t * 3], 3), axis=0)) == 1 and not np.ptp(paint[t[0] * 3:t[0] * 3 + 3], axis=0).any() else (k, g)))
    return result


def covered(faces: list[dict], step: float):
    """Pairs of faces that look the same way, differ in their paint and overlap with less than a step between them: the lower one, the upper one."""
    ways: dict[tuple, list[dict]] = {}
    for f in faces:
        ways.setdefault(tuple(np.round(f["way"], 2) + 0.0), []).append(f)
    for group in ways.values():
        group.sort(key=lambda f: (round(f["out"], 5), -f["flat"].area))
        tree = STRtree([f["flat"] for f in group])
        for j, f in enumerate(group):
            for i in sorted(tree.query(f["flat"], predicate="intersects")):
                low = group[i]
                if i < j and low["look"] != f["look"] and f["out"] - low["out"] < step and low["flat"].intersection(f["flat"]).area > max(1e-5, 0.02 * min(low["flat"].area, f["flat"].area)):
                    yield low, f


def apart(parts: list[tuple], step: float = STEP) -> list[tuple]:
    """The same faces, each at least a step in front of the one it lies on."""
    faces = leaves(parts)
    moved = [np.array(p[0], float).reshape(-1, 3) for p in parts]
    for f in faces:
        f["from"] = f["out"]
    # From the lowest face up, so that what lies on a moved one moves on with it.
    for low, f in covered(faces, step):
        f["out"] = max(f["out"], low["out"] + step)
    for f in faces:
        if f["out"] > f["from"]:
            moved[f["part"]][f["corners"]] += f["way"] * (f["out"] - f["from"])
    return [(v, *p[1:]) for v, p in zip(moved, parts)]
