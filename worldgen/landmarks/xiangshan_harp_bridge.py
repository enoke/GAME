"""The harp bridge on the coastal cycle route: a white footbridge over the expressway, hung from one leaning mast.

Course and length come from the map. Height and lean of the mast are not published and are estimates.
"""

from __future__ import annotations

import numpy as np

from ..mesh import Mesh
from . import _coast as C

NAME = "豎琴橋"
POSITION = (24.748934, 120.904080)
FLOODLIGHT = 0.4
SOURCES = [
    C.MAP,
    {"source": "豎琴橋：純白、跨越台61線、外形像豎琴", "license": "facts only", "credit": "yam 蕃薯藤旅遊、自由時報", "url": "https://travel.yam.com/article/106583"},
]
STAIRS = "豎琴橋階梯"
HALF, CLEAR, MAST, LEAN, CABLES = 1.9, 5.4, 21.0, 24.0, 12  # half width of the deck, room for lorries, mast above the deck, its lean in degrees


def _line(features) -> np.ndarray | None:
    found = C.named(features, NAME, "highway")
    return np.asarray(found[0]["points"], float)[:, :2] if found else None


def amend(features) -> None:
    """Name the two flights of steps that lead up to the bridge, so that replaces() knows them."""
    line = _line(features)
    if line is None:
        return
    for f in features:
        if f["kind"] == "highway" and f["type"] == "steps" and "name" not in f["tags"]:
            p = np.asarray(f["points"], float)[:, :2]
            if min(np.hypot(*(a - b)) for a in line for b in (p[0], p[-1])) < 1.5:
                f["tags"]["name"] = STAIRS


def replaces(feature: dict) -> bool:
    return feature["kind"] == "highway" and feature["tags"].get("name") in (NAME, STAIRS)


def _runs(free: list[bool]) -> list[tuple[int, int]]:
    """Stretches of at least two points in a row."""
    edge = np.flatnonzero(np.diff(np.r_[0, np.asarray(free, int), 0]))
    return [(int(a), int(b)) for a, b in zip(edge[::2], edge[1::2]) if b - a > 1]


def build(frame, ground, features) -> Mesh:
    mesh = Mesh()
    line = _line(features)
    if line is None:
        return mesh
    p = C.along(line, 2.0)
    deck = float(np.max(ground(p[:, 0], p[:, 1]))) + CLEAR + 0.5
    t = np.linspace(0, 1, len(p))
    z = deck + 0.5 * np.sin(np.pi * t)
    n = C.sides(p)
    C.ribbon(mesh, p, z, HALF, 0.5, "painted_metal", C.PALE, under=C.WHITE)
    for side in (-1, 1):
        mesh_line = p + n * side * HALF
        # The rail is open where a flight of steps arrives.
        doors = [np.asarray(f["points"], float)[j, :2] for f in C.named(features, STAIRS, "highway") for j in (0, -1)]
        free = [all(np.hypot(*(e - d)) > 2.6 for d in doors) for e in mesh_line]
        for a, b in _runs(free):
            C.railing(mesh, mesh_line[a:b], z[a:b], C.WHITE, bars=4, step=2.0)
        for i in range(len(p) - 1):
            mesh.beam((*(mesh_line[i]), z[i] - 0.3), (*(mesh_line[i + 1]), z[i + 1] - 0.3), 0.16, 0.7, "painted_metal", C.WHITE)
    # The mast stands at the seaward end and leans away from the span, so that its weight pulls the cables tight.
    west = 0 if p[0, 0] < p[-1, 0] else len(p) - 1
    order = np.arange(len(p)) if west == 0 else np.arange(len(p))[::-1]
    u = p[order[5]] - p[order[0]]
    u /= np.hypot(*u)
    across = np.array([-u[1], u[0]])
    foot = p[order[1]]
    low = float(ground(*foot))
    lean = np.tan(np.radians(LEAN))
    top = lambda h: foot - u * lean * h
    for side in (-1, 1):
        base = foot + across * side * (HALF + 0.7)
        mesh.beam((*base, low - 1.5), (*base, deck), 0.9, 0.9, "concrete", C.CONCRETE)
        mesh.beam((*base, deck), (*(top(MAST) + across * side * 0.45), deck + MAST), 0.7, 1.0, "painted_metal", C.WHITE)
    mesh.beam((*(foot + across * (HALF + 0.9)), deck - 0.45), (*(foot - across * (HALF + 0.9)), deck - 0.45), 0.8, 0.5, "painted_metal", C.WHITE)
    for h in (0.35, 0.6, 0.85, 1.0):
        w = (HALF + 0.7) * (1 - h) + 0.45 * h
        mesh.beam((*(top(MAST * h) + across * w), deck + MAST * h - 0.2), (*(top(MAST * h) - across * w), deck + MAST * h - 0.2), 0.45, 0.45, "painted_metal", C.WHITE)
    for k in range(CABLES):
        share = (k + 1.5) / (CABLES + 1)
        at = order[int(round(share * (len(p) - 2)))]
        h = MAST * (0.22 + 0.76 * share)
        w = (HALF + 0.7) * (1 - h / MAST) + 0.45 * h / MAST
        for side in (-1, 1):
            mesh.beam((*(p[at] + n[at] * side * HALF * (1 if west == 0 else -1)), z[at] + 0.1), (*(top(h) + across * side * w), deck + h), 0.07, 0.07, "painted_metal", C.WHITE, solid=False)
    end = order[-1]
    for side in (-1, 1):
        q = p[end] + n[end] * side * (HALF + 0.3)
        mesh.beam((*q, float(ground(*q)) - 1.5), (*q, z[end] - 0.4), 0.8, 0.8, "concrete", C.CONCRETE)
    for feature in C.named(features, STAIRS, "highway"):
        q = np.asarray(feature["points"], float)[:, :2]
        if np.hypot(*(p - q[0]).T).min() < np.hypot(*(p - q[-1]).T).min():
            q = q[::-1]
        height = z[int(np.argmin(np.hypot(*(p - q[-1]).T)))]
        # The top step meets the edge of the deck, not its middle.
        q[-1] += (q[-2] - q[-1]) / np.hypot(*(q[-2] - q[-1])) * HALF * 0.9
        bottom = float(ground(*q[0]))
        C.stairs(mesh, q, bottom - 0.05, height, 1.5, "concrete", C.PALE)
        run = C.along(q, 1.5)
        rise = np.linspace(bottom, height, len(run))
        side_of = C.sides(run)
        for side in (-1, 1):
            C.railing(mesh, run + side_of * side * 1.45, rise, C.WHITE, bars=3, step=1.5)
        for i in range(2, len(run) - 1, 4):
            mesh.beam((*run[i], float(ground(*run[i])) - 1), (*run[i], rise[i] - 0.2), 0.5, 0.5, "concrete", C.CONCRETE)
    return mesh
