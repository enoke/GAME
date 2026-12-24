"""Xiangshan railway station: the timber hall of 1928 under its hip-and-gable roof, the platforms and the lift towers of the footbridge.

The outline comes from the map. Heights are read from photographs, with a door of 2.1 m as the measure.
"""

from __future__ import annotations

import numpy as np

from ..lettering import write
from ..mesh import Mesh
from . import _coast as C

NAME = "香山車站"
POSITION = (24.763101, 120.913879)
FLOODLIGHT = 0.3
SOURCES = [
    {**C.MAP, "url": "https://www.openstreetmap.org/way/327756360"},
    {"source": "香山車站：1928 年、阿里山檜木、入母屋造屋頂、迴廊", "license": "facts only", "credit": "Alexander Synaptic, spectralcodex.com", "url": "https://spectralcodex.com/xiangshan-railway-station/"},
    {"source": "Photographs of the station (form of roofs, porch and waiting area)", "license": "CC BY-SA 4.0", "credit": "Wikimedia Commons contributors", "url": "https://commons.wikimedia.org/wiki/Category:Xiangshan_Station"},
]
# Outlines of both platforms, ways 327756357 and 327756356. The scene keeps no railway features.
PLATFORMS = (((24.763257, 120.914153), ((-32, -83), (4, 3), (37, 81), (32, 83), (-37, -81))), ((24.763214, 120.914279), ((32, 83), (37, 81), (-32, -83), (-37, -81), (-1, 4))))
TIMBER, TILES, SLATE, TRIM = (0.105, 0.075, 0.052), (0.13, 0.12, 0.115), (0.20, 0.225, 0.235), (0.085, 0.06, 0.042)
PAPER, BRICK = (0.55, 0.53, 0.47), (0.20, 0.075, 0.045)
LENGTH, WIDTH = 21.6, 7.7
HALL = (-5.4, 9.9)  # the hall along the building, north positive; south of it lies the open waiting area
WALL, EAVES, LEAN, UPPER, RIDGE = 2.55, 2.75, 3.75, 4.25, 6.7  # half width of the hall; edge and top of the lean-to roof; eaves and ridge of the main roof
PORCH = (-3.2, 1.9, 2.7, 4.35)  # its middle, half width, depth in front of the wall and ridge


def replaces(feature: dict) -> bool:
    return feature["kind"] == "building" and feature["tags"].get("name") == NAME


def _place(features):
    """Axes of the hall: a runs north along the building, b towards the street, z is absolute."""
    found = C.named(features, NAME, "building")
    if not found:
        return None
    middle, u, n, _, _ = C.axes(C.polygon(found[0]))
    u = u if u[1] > 0 else -u
    west = np.array([-u[1], u[0]])
    return middle, u, west, lambda a, b, z: (*(middle + u * a + west * b), z)


def site(frame, ground, features) -> list[dict]:
    place = _place(features)
    if place is None:
        return []
    middle, u, west, at = place
    ring = [at(a, b, 0)[:2] for a, b in ((-13, -5), (12.5, -5), (12.5, 8), (-13, 8))]
    spots = np.array(ring)
    return [{"ring": [list(map(float, p)) for p in ring], "height": float(np.median(ground(spots[:, 0], spots[:, 1]))), "fade": 6.0}]


def _hipped(mesh: Mesh, at, outer, inner, low: float, high: float, surface: str, colour, thick: float = 0.12) -> None:
    """A roof skirt between two rectangles (a0, a1, b0, b1)."""
    ring = lambda r, z: [np.array(at(a, b, z)) for a, b in ((r[0], r[2]), (r[1], r[2]), (r[1], r[3]), (r[0], r[3]))]
    o, i = ring(outer, low), ring(inner, high)
    for k in range(4):
        j = (k + 1) % 4
        quad = [o[k], o[j], i[j], i[k]]
        # Axes may be left-handed on the ground, so both faces are drawn; the lower one hangs a little.
        for face in (quad, quad[::-1]):
            mesh.quad(*(p - (0, 0, thick if face is not quad else 0) for p in face), surface, colour)
        mesh.beam(o[k] - (0, 0, thick / 2), o[j] - (0, 0, thick / 2), 0.1, thick + 0.06, "wood", TRIM, solid=False)


def _both(mesh: Mesh, points, surface: str, colour) -> None:
    faces = [[0, k, k + 1] for k in range(1, len(points) - 1)]
    mesh.add(points, faces + [f[::-1] for f in faces], surface, colour)


def _hall(mesh: Mesh, at, turn: float, z: float) -> None:
    a0, a1 = HALL
    box = lambda a, b, low, size, surface, colour, **o: mesh.box(at(a, b, z + low), size, surface, colour, heading=turn, **o)
    box((a0 + a1) / 2 - 1.3, 0, -0.9, (WIDTH + 1.4, a1 - a0 + 6.6, 1.0), "stone", C.CONCRETE)
    # The way from the street to the platform goes straight through the hall, below the porch.
    gate = (PORCH[0] - 1.25, PORCH[0] + 1.25)
    for low, high in ((a0, gate[0]), (gate[1], a1)):
        box((low + high) / 2, 0, 0.1, (2 * WALL, high - low, UPPER - 0.1), "wood", TIMBER)
        box((low + high) / 2, 0, 0.1, (2 * WALL + 0.08, high - low + 0.04, 0.5), "stone", C.PALE, solid=False)
    box(PORCH[0], 0, 2.5, (2 * WALL, 2.5, UPPER - 2.5), "wood", TIMBER)
    # Windows: panes behind a pale lattice, on both long sides and at the waiting area.
    for side in (-1, 1):
        for a in (1.0, 3.6, 6.2, 8.6):
            box(a, side * (WALL + 0.02), 1.0, (0.06, 1.7, 1.35), "glass", C.GLASS, solid=False)
            for k in np.linspace(-0.85, 0.85, 7):
                box(a + k, side * (WALL + 0.05), 1.0, (0.05, 0.05, 1.35), "wood", PAPER, solid=False)
            for h in (1.0, 1.42, 1.86, 2.3):
                box(a, side * (WALL + 0.05), h, (0.05, 1.75, 0.05), "wood", PAPER, solid=False)
        for a in np.arange(a0, a1 + 0.1, 1.275):
            if not gate[0] < a < gate[1]:
                box(a, side * (WALL + 0.04), 0.1, (0.08, 0.13, UPPER - 0.2), "wood", TRIM, solid=False)
    # Lean-to roof all round, deep over the waiting area in the south, and the posts that carry it.
    south = -LENGTH / 2 - 0.4
    _hipped(mesh, at, (south, a1 + 1.3, -WIDTH / 2 - 0.2, WIDTH / 2 + 0.2), (a0 - 0.2, a1 - 0.3, -WALL + 0.3, WALL - 0.3), z + EAVES, z + LEAN, "roof_metal", SLATE)
    for a, b in [(south + 0.5, s) for s in (-3.3, 0.0, 3.3)] + [(a0 - 0.4, s) for s in (-3.3, 3.3)]:
        box(a, b, 0.1, (0.17, 0.17, EAVES + 0.1), "wood", TIMBER)
        box(a, b, 0.1, (0.34, 0.34, 0.3), "stone", C.PALE)
        for d in (-0.5, 0.5):
            mesh.beam(at(a, b, z + 2.15), at(a, b + d, z + EAVES + 0.05), 0.09, 0.09, "wood", TIMBER, solid=False)
    for b in (-1.6, 1.6):
        box(a0 - 0.5, b, 0.1, (2.4, 0.5, 0.45), "wood", TIMBER)
    # The main roof: a hipped skirt, above it a gable at each end.
    over, waist, half = 0.75, z + UPPER + 0.95, 1.95
    _hipped(mesh, at, (a0 - over, a1 + over, -WALL - over, WALL + over), (a0 + 0.55, a1 - 0.55, -half, half), z + UPPER - 0.1, waist, "roof_tiles", TILES)
    ridge = z + RIDGE
    for side in (-1, 1):
        _both(mesh, [at(a0 + 0.15, side * (half + 0.1), waist - 0.03), at(a1 - 0.15, side * (half + 0.1), waist - 0.03), at(a1 - 0.15, 0, ridge), at(a0 + 0.15, 0, ridge)], "roof_tiles", TILES)
    for a, out in ((a0 + 0.6, -1), (a1 - 0.6, 1)):
        _both(mesh, [at(a, -half, waist), at(a, half, waist), at(a, 0, ridge - 0.12)], "wood", TIMBER)
        for side in (-1, 1):
            mesh.beam(at(a + out * 0.45, side * (half + 0.12), waist - 0.02), at(a + out * 0.45, 0, ridge + 0.05), 0.12, 0.24, "wood", TRIM, solid=False)
    mesh.beam(at(a0, 0, ridge + 0.12), at(a1, 0, ridge + 0.12), 0.34, 0.36, "roof_tiles", TILES)
    for a in (a0, a1):
        box(a, 0, RIDGE + 0.0, (0.42, 0.2, 0.62), "roof_tiles", TILES, solid=False)


def _porch(mesh: Mesh, at, turn: float, z: float) -> None:
    middle, half, deep, top = PORCH
    front = WALL + deep
    for a in (middle - half + 0.25, middle + half - 0.25):
        mesh.box(at(a, front - 0.3, z + 0.1), (0.2, 0.2, 2.75), "wood", TIMBER, heading=turn)
        mesh.box(at(a, front - 0.3, z + 0.1), (0.36, 0.36, 0.3), "stone", C.PALE, heading=turn)
        mesh.beam(at(a, front - 0.3, z + 2.7), at(a, WALL, z + 2.7), 0.16, 0.24, "wood", TIMBER, solid=False)
    mesh.beam(at(middle - half, front - 0.3, z + 2.35), at(middle + half, front - 0.3, z + 2.35), 0.16, 0.2, "wood", TIMBER, solid=False)
    mesh.beam(at(middle - half, front - 0.3, z + 2.92), at(middle + half, front - 0.3, z + 2.92), 0.16, 0.2, "wood", TIMBER, solid=False)
    for a in np.linspace(middle - half + 0.55, middle + half - 0.55, 6):
        mesh.box(at(a, front - 0.3, z + 2.42), (0.05, 0.05, 0.45), "wood", PAPER, heading=turn, solid=False)
    _both(mesh, [at(middle - half, front - 0.3, z + 2.95), at(middle + half, front - 0.3, z + 2.95), at(middle, front - 0.3, z + top - 0.15)], "wood", TIMBER)
    for side in (-1, 1):
        edge = middle + side * (half + 0.45)
        _both(mesh, [at(edge, front + 0.3, z + 2.78), at(middle, front + 0.3, z + top), at(middle, 1.2, z + top), at(edge, 1.2, z + 2.78)], "roof_metal", SLATE)
        mesh.beam(at(edge, front + 0.32, z + 2.74), at(middle, front + 0.32, z + top - 0.02), 0.08, 0.24, "wood", TRIM, solid=False)


def _sign(mesh: Mesh, at, west, turn: float, z: float) -> None:
    """The upright name board beside the porch."""
    a, b = 0.25, WALL + 1.75
    mesh.box(at(a, b, z + 0.1), (0.14, 0.62, 2.7), "painted_metal", C.WHITE, heading=turn)
    write(mesh, NAME, (*at(a, b + 0.08, 0)[:2], z + 2.05), C.heading(west), 0.42, 0.03, colour=C.DARK, vertical=True)


def _platforms(mesh: Mesh, frame, ground) -> None:
    for position, ring in PLATFORMS:
        x, y = (float(v) for v in frame.to_local(*position))
        points = np.array(ring, float) + (x, y)
        z = float(np.median(ground(points[:, 0], points[:, 1])))
        mesh.prism([*points, points[0]], float(np.min(ground(points[:, 0], points[:, 1]))) - 1, z + 0.92, "concrete", C.CONCRETE)
        along = points[1:4].mean(0) - points[[0, -1]].mean(0)
        along /= np.hypot(*along)
        turn = C.heading(along)
        for s in np.arange(-30, 31, 7.5):
            q = np.array([x, y]) + along * s
            mesh.box((*q, z + 0.9), (0.22, 0.22, 3.1), "painted_metal", C.STEEL, heading=turn)
        mesh.box((x, y, z + 3.95), (4.6, 68.0, 0.18), "roof_metal", SLATE, heading=turn)


def _lifts(mesh: Mesh, features, ground, at) -> None:
    """Round towers at the ends and in the middle of the footbridge: brick below, glass above, a spreading crown."""
    hall = np.asarray(at(0, 0, 0)[:2])
    bridges = [np.asarray(f["points"], float)[:, :2] for f in features if f["kind"] == "highway" and f["type"] == "footway" and "bridge" in f["tags"]]
    bridges = [p for p in bridges if np.hypot(*(p.mean(0) - hall)) < 45 and C.along(p, 1).shape[0] > 15]
    if not bridges:
        return
    line = C.along(bridges[0], 1.0)
    n = C.sides(line)
    for k in (0, len(line) // 2, len(line) - 1):
        x, y = line[k] + n[k] * 3.9
        z = float(ground(x, y))
        mesh.lathe((x, y, z - 1), [(1.75, 0), (1.75, 4.8)], "brick", BRICK, segments=20)
        mesh.lathe((x, y, z + 3.8), [(1.6, 0), (1.6, 5.6)], "glass", (0.16, 0.19, 0.2), segments=20)
        for q in np.linspace(0, 2 * np.pi, 9)[:-1]:
            mesh.beam((x + 1.65 * np.cos(q), y + 1.65 * np.sin(q), z + 3.8), (x + 1.65 * np.cos(q), y + 1.65 * np.sin(q), z + 9.4), 0.14, 0.14, "painted_metal", C.PALE, solid=False)
        mesh.lathe((x, y, z + 9.2), [(1.8, 0), (2.0, 0.5), (2.5, 1.1), (2.7, 1.3), (2.7, 1.45), (0, 1.7)], "wood", (0.16, 0.10, 0.06), segments=20)


def build(frame, ground, features) -> Mesh:
    mesh = Mesh()
    place = _place(features)
    if place is None:
        return mesh
    middle, u, west, at = place
    z = float(ground(*middle))
    turn = C.heading(u)  # boxes are given as (across, along, height)
    _hall(mesh, at, turn, z)
    _porch(mesh, at, turn, z)
    _sign(mesh, at, west, turn, z)
    _platforms(mesh, frame, ground)
    _lifts(mesh, features, ground, at)
    return mesh
