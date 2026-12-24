"""The Green Grassland of Xiangshan: long terrazzo slides that follow the slope beside a flight of steps.

The place and the steps come from the map. The course of the slides is an estimate that follows the hillside.
"""

from __future__ import annotations

import numpy as np

from ..mesh import Mesh
from . import _coast as C

NAME = "青青草原溜滑梯"
POSITION = (24.77222, 120.92539)
REACH = 1400.0  # the avenue of cherry trees
SOURCES = [
    {**C.MAP, "url": "https://www.openstreetmap.org/node/4643207391"},
    {"source": "青青草原：磨石子溜滑梯，數條長度不同", "license": "facts only", "credit": "gofunit.com", "url": "https://gofunit.com/"},
]
SLIDE = "青青草原（溜滑梯）"
TERRAZZO, EDGE = (0.36, 0.33, 0.29), (0.42, 0.40, 0.36)
LANES = ((3.0, 1.0, 1.0), (4.7, 1.0, 1.0), (6.6, 1.3, 0.55))  # distance from the steps, width, share of the whole length
STEEPEST = 0.62  # rise per metre; a slide of polished stone needs no more


def replaces(feature: dict) -> bool:
    return False


def _course(features, ground) -> np.ndarray | None:
    """The flight of steps beside the slide, from top to bottom."""
    spot = C.named(features, SLIDE)
    if not spot:
        return None
    here = np.asarray(spot[0]["points"][0][:2], float)
    flights = [np.asarray(f["points"], float)[:, :2] for f in features if f["kind"] == "highway" and f["type"] == "steps"]
    flights = [p for p in flights if np.hypot(*(p - here).T).min() < 20]
    if not flights:
        return None
    line = C.along(max(flights, key=len), 1.0)
    return line if ground(*line[0]) > ground(*line[-1]) else line[::-1]


def _profile(ground, p: np.ndarray) -> np.ndarray:
    """A bed that always falls, never too steeply, and stays above the grass."""
    run = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(p, axis=0).T))])
    z = np.asarray(ground(p[:, 0], p[:, 1]), float) + 0.3
    for i in range(len(z) - 2, -1, -1):  # from the foot upwards: at least a gentle fall
        z[i] = max(z[i], z[i + 1] + 0.12 * (run[i + 1] - run[i]))
    for i in range(1, len(z)):  # from the top downwards: no drop that throws somebody off
        z[i] = max(z[i], z[i - 1] - STEEPEST * (run[i] - run[i - 1]))
    kernel = np.hanning(7)[1:-1] / np.hanning(7)[1:-1].sum()
    smooth = np.convolve(np.pad(z, 2, mode="edge"), kernel, "valid")
    return np.maximum(smooth, z - 0.15)


def _trough(mesh: Mesh, p: np.ndarray, z: np.ndarray, wide: float, ground) -> None:
    n = C.sides(p)
    C.ribbon(mesh, p, z, wide / 2, 0.25, "marble", TERRAZZO)
    for side in (-1, 1):
        C.ribbon(mesh, p + n * side * (wide / 2 + 0.09), z + 0.42, 0.1, 0.75, "marble", EDGE)
    low = np.asarray(ground(p[:, 0], p[:, 1]), float)
    for i in range(1, len(p) - 1, 3):
        if z[i] - low[i] > 0.4:
            mesh.beam((*p[i], low[i] - 0.6), (*p[i], z[i] - 0.1), wide * 0.8, 0.5, "concrete", C.CONCRETE)


def build(frame, ground, features) -> Mesh:
    mesh = Mesh()
    line = _course(features, ground)
    if line is None:
        return mesh
    n = C.sides(line)
    n = np.stack([np.convolve(np.pad(c, 3, mode="edge"), np.ones(7) / 7, "valid") for c in n.T], 1)
    run = np.diff(line, axis=0)
    turn = np.sum(run[:-1, 0] * run[1:, 1] - run[:-1, 1] * run[1:, 0])
    side = 1.0 if turn <= 0 else -1.0  # the outer side of the bend, where there is room
    top = float(ground(*line[0]))
    for away, wide, share in LANES:
        p = (line + n * side * away)[: max(8, int(len(line) * share))]
        z = _profile(ground, p)
        _trough(mesh, p, z, wide, ground)
        # A landing at the foot, level with the last piece of the slide.
        end, out = p[-1], (p[-1] - p[-2]) / np.hypot(*(p[-1] - p[-2]))
        floor = float(ground(*(end + out * 1.5)))
        mesh.box((*(end + out * 1.5), min(floor, z[-1]) - 0.6), (wide + 1.0, 3.0, max(0.62, z[-1] - min(floor, z[-1]) + 0.52)), "concrete", C.PALE, heading=C.heading(out))
    first, along = line[0] + n[0] * side * 4.6, (line[1] - line[0]) / np.hypot(*(line[1] - line[0]))
    mesh.box((*(first - along * 1.6), top - 0.8), (6.6, 3.4, 1.05), "concrete", C.PALE, heading=C.heading(along))
    return mesh


def trees(frame, features) -> list[dict]:
    """Cherry trees along the avenue that is named after them."""
    result = []
    for feature in C.named(features, "櫻花大道", "highway"):
        p = C.along(feature["points"], 9.0)
        n = C.sides(p)
        result += [{"species": "cherry", "x": float(q[0]), "y": float(q[1]), "height": 4.5} for side in (-1, 1) for q in p + n * side * 4.0]
    return result
