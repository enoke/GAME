"""The boardwalk over the mudflat of Xiangshan, from which people watch fiddler crabs, with the pavilion on the sea wall."""

from __future__ import annotations

import numpy as np

from ..mesh import Mesh
from . import _coast as C

NAME = "香山濕地賞蟹步道"
POSITION = (24.783182, 120.914314)
SOURCES = [
    C.MAP,
    {"source": "Xiangshan Wetland, photographs of the promenade (colours, rails, pavilion)", "license": "CC BY-SA 4.0", "credit": "Hu Sung Chu, Yang MingHsiung", "url": "https://commons.wikimedia.org/wiki/Category:Xiangshan_Wetland"},
]
WALK = "賞蟹步道"
HALF, LEVEL, LIFT = 1.3, 2.7, 1.1  # half width, height above the middle of the tide, least height above the mud
PLANK, RAIL = (0.20, 0.13, 0.085), (0.19, 0.075, 0.065)


def replaces(feature: dict) -> bool:
    return feature["kind"] == "highway" and feature["tags"].get("name") == WALK and "bridge" in feature["tags"]


def _walks(features) -> list[np.ndarray]:
    return [np.asarray(f["points"], float)[:, :2] for f in features if replaces(f)]


def build(frame, ground, features) -> Mesh:
    mesh = Mesh()
    walks = _walks(features)
    if not walks:
        return mesh
    height = lambda q: np.maximum(np.asarray(ground(q[:, 0], q[:, 1]), float) + LIFT, LEVEL)
    lines = [C.along(p, 2.0) for p in walks]
    # The landward end is the highest ground of all; there the deck comes down to the path.
    ends = [(i, j, p[j]) for i, p in enumerate(lines) for j in (0, -1)]
    shore = max(ends, key=lambda e: float(ground(*e[2])))
    for i, p in enumerate(lines):
        z = height(p)
        if i == shore[0]:
            run = np.arange(len(p)) * 2.0 if shore[1] == 0 else np.arange(len(p))[::-1] * 2.0
            start = float(ground(*shore[2])) + 0.08
            z = start + (z - start) * np.clip(run / 12, 0, 1)
        n = C.sides(p)
        C.ribbon(mesh, p, z, HALF, 0.22, "wood", PLANK)
        others = [q for k, q in enumerate(lines) if k != i]
        for side in (-1, 1):
            edge = p + n * side * (HALF - 0.08)
            # No rail where the other walk joins.
            free = np.array([all(np.hypot(*(q - e).T).min() > HALF + 0.6 for q in others) for e in edge]) if others else np.ones(len(edge), bool)
            for k in range(0, len(edge) - 1):
                if free[k] and free[k + 1]:
                    for h in (0.5, 0.95):
                        mesh.beam((*edge[k], z[k] + h), (*edge[k + 1], z[k + 1] + h), 0.12, 0.12, "wood", RAIL, solid=h > 0.9)
                if free[k]:
                    mesh.lathe((*edge[k], z[k] - 0.2), [(0.1, 0), (0.1, 1.32), (0.12, 1.34), (0.0, 1.42)], "wood", RAIL, segments=8)
            for k in range(0, len(edge), 2):
                bed = float(ground(*edge[k]))
                mesh.beam((*edge[k], min(bed, z[k]) - 1.0), (*edge[k], z[k] - 0.1), 0.2, 0.2, "wood", PLANK, solid=False)
    # A wider deck at the two seaward ends.
    for i, j, p in ends:
        joined = any(np.hypot(*(q - p).T).min() < 3 for k, q in enumerate(lines) if k != i)
        if (i, j) != shore[:2] and not joined:
            z = float(height(p[None])[0])
            mesh.lathe((*p, z - 0.24), [(3.0, 0), (3.0, 0.23), (0, 0.23)], "wood", PLANK, segments=12, smooth=False)
    _pavilion(mesh, ground, np.asarray(shore[2]), lines[shore[0]], shore[1])
    return mesh


def _pavilion(mesh: Mesh, ground, shore, line, end: int) -> None:
    """Four posts and a dark hipped roof beside the start of the walk."""
    inward = line[1] - line[0] if end == 0 else line[-2] - line[-1]
    inward = inward / np.hypot(*inward)
    side = np.array([-inward[1], inward[0]])
    middle = shore - inward * 3.0 + side * 8.0
    z = float(ground(*middle))
    turn = C.heading(inward)
    corner = lambda a, b: middle + inward * a + side * b
    mesh.box((*middle, z - 0.8), (5.0, 5.0, 0.95), "stone", C.PALE, heading=turn)
    for a in (-1.9, 1.9):
        for b in (-1.9, 1.9):
            mesh.box((*corner(a, b), z + 0.1), (0.24, 0.24, 2.9), "wood", RAIL, heading=turn)
    eaves = [np.array([*corner(a, b), z + 2.95]) for a, b in ((-3.0, -3.0), (3.0, -3.0), (3.0, 3.0), (-3.0, 3.0))]
    top = np.array([*middle, z + 4.5])
    for a, b in zip(eaves, eaves[1:] + eaves[:1]):
        mesh.add([a, b, top], [[0, 1, 2], [0, 2, 1]], "roof_metal", (0.09, 0.075, 0.07))
        mesh.beam(a, b, 0.14, 0.2, "wood", RAIL, solid=False)
    for b in (-1.5, 1.5):
        mesh.box((*corner(0, b), z + 0.15), (2.6, 0.45, 0.42), "wood", PLANK, heading=turn + 90)
