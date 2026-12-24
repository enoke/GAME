"""The two gates of the campus: a guard house between the lanes and a low wall with the name of the university."""

from __future__ import annotations

import numpy as np
from shapely.geometry import Polygon

from ...lettering import write
from ...mesh import Mesh
from . import parts as P

WALL = (0.40, 0.385, 0.35)


def guard_house(m: Mesh, shape: Polygon, ground) -> float:
    """Louvres around a small room, under a roof that tips up towards the arriving cars."""
    side = P.faces(shape)[0]
    floor, foot = P.levels(shape, ground)
    m.prism(shape.exterior.coords, foot, floor + 0.18, "concrete", P.PALE)
    room = P.shrink(shape, 0.35)
    m.prism(room.exterior.coords, floor + 0.18, floor + 2.9, "glass", P.DARK)
    for z in np.arange(1.2, 2.8, 0.32):
        m.prism(P.shrink(shape, 0.15).exterior.coords, floor + z, floor + z + 0.07, "painted_metal", P.STEEL, holes=[room.exterior.coords], bottom=True, solid=False)
    depth = shape.area / side.length
    low, high = floor + 2.9, floor + 4.6
    ends = [side.at(s, out, z) for s, z in ((-0.8, high), (side.length + 0.8, low)) for out in (0.7, -depth - 0.7)]
    up = np.array([0, 0, 0.22])
    v = np.array([*ends, *(e + up for e in ends)])
    m.add(v, [[4, 5, 7], [4, 7, 6], [0, 2, 3], [0, 3, 1], [0, 4, 6], [0, 6, 2], [1, 3, 7], [1, 7, 5], [0, 1, 5], [0, 5, 4], [2, 6, 7], [2, 7, 3]], "concrete", P.PALE)
    return high


def name_wall(m: Mesh, line, ground, high: float, name: str = "國立陽明交通大學", english: str = "National Yang Ming Chiao Tung University") -> None:
    """A concrete wall along a curved line, read from its right-hand side. The name stands in the middle."""
    line = np.asarray(line, float)
    z = np.asarray(ground(*line.T), float)
    top = float(z.max()) + high
    for a, b, za, zb in zip(line[:-1], line[1:], z[:-1], z[1:]):
        P.Face(a, b).box(m, -0.02, np.linalg.norm(b - a) + 0.02, -0.4, 0.0, min(za, zb) - 1.0, top, "concrete", WALL)
    run = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(line, axis=0).T))])
    size, step = 0.95, 1.3
    for i, letter in enumerate(name):
        s = run[-1] / 2 + (i - (len(name) - 1) / 2) * step
        k = min(int(np.searchsorted(run, s, "right")) - 1, len(line) - 2)
        face = P.Face(line[k], line[k + 1])
        write(m, letter, face.at(s - run[k], 0.02, top - 1.35), face.heading, size, 0.06, colour=P.DARK, font="kai")
    if not english:
        return
    k = min(int(np.searchsorted(run, run[-1] / 2, "right")) - 1, len(line) - 2)
    face = P.Face(line[k], line[k + 1])
    write(m, english, face.at(run[-1] / 2 - run[k], 0.03, top - 1.85), face.heading, 0.3, 0.03, colour=P.DARK, font="latin")
