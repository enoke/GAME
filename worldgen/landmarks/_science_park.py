"""Shared parts of the science park: chip plants as white boxes with bands of louvres, and offices of glass."""

from __future__ import annotations

import zlib

import numpy as np
from shapely.geometry import Point, Polygon

from ..lettering import write
from ..mesh import Mesh
from . import _coast as C

STOREY = 3.3  # of the window texture
SHELL, LOUVRE, PLINTH, STACK = (0.60, 0.61, 0.61), (0.24, 0.27, 0.29), (0.20, 0.20, 0.20), (0.42, 0.44, 0.45)


def ring_of(shape: Polygon) -> np.ndarray:
    """Corners counter-clockwise, first one repeated at the end."""
    ring = np.asarray(shape.exterior.coords)[:, :2]
    return ring if shape.exterior.is_ccw else ring[::-1]


def outward(a, b) -> np.ndarray:
    return np.array([b[1] - a[1], a[0] - b[0]]) / max(np.hypot(*(b - a)), 1e-9)


def glazed(mesh: Mesh, shape: Polygon, foot: float, floor: float, top: float, colour, surface: str = "office", **options) -> None:
    """Walls with whole storeys and whole window bays."""
    storeys = max(1, round((top - floor) / STOREY))
    scale = storeys * STOREY / (top - floor)
    mesh.prism(shape.exterior.coords, foot, top, surface, colour, top="concrete", top_colour=C.PALE, bay=2.8, v_range=((foot - floor) * scale, storeys * STOREY), holes=[h.coords for h in shape.interiors], **options)


def _louvres(mesh: Mesh, a, b, low: float, high: float) -> None:
    """Slats across a stretch of wall, each tipped so that its upper edge lies on the wall."""
    out = outward(a, b)
    mesh.quad((*(a + out * 0.06), low), (*(b + out * 0.06), low), (*(b + out * 0.06), high), (*(a + out * 0.06), high), "painted_metal", C.DARK, solid=False)
    pitch = (high - low) / max(1, round((high - low) / 0.75))
    for z in np.arange(low, high - 0.01, pitch):
        p, q = a + out * 0.42, b + out * 0.42
        mesh.quad((*p, z), (*q, z), (*(b + out * 0.1), z + pitch * 0.72), (*(a + out * 0.1), z + pitch * 0.72), "painted_metal", LOUVRE, solid=False)


def plant(mesh: Mesh, shape: Polygon, ground, height: float, name: str = "") -> None:
    """A chip plant: a windowless white box on the true outline, bands of louvres, stair towers and the machinery on its roof."""
    shape = Polygon(shape.exterior).simplify(0.8)
    floor, low = C.floor_of(ground, shape)
    top = floor + height
    random = np.random.default_rng(zlib.crc32(name.encode()))
    mesh.prism(shape.buffer(0.15, join_style="mitre").exterior.coords, low - 1.5, floor + 1.1, "concrete", PLINTH)
    mesh.prism(shape.exterior.coords, low - 1.0, top, "painted_metal", SHELL, top="concrete", top_colour=C.CONCRETE)
    inner = shape.buffer(-0.5, join_style="mitre")
    if inner.geom_type == "Polygon" and not inner.is_empty:
        mesh.prism(shape.exterior.coords, top, top + 1.3, "painted_metal", SHELL, holes=[inner.exterior.coords])
    ring = ring_of(shape)
    # Three bands: machine floor, clean-room fans, top floor. Newer and taller plants have wider ones.
    bands = [(0.16, 0.24), (0.46, 0.60), (0.84, 0.93)] if height > 27 else [(0.38, 0.52), (0.84, 0.92)]
    for a, b in zip(ring[:-1], ring[1:]):
        length = np.hypot(*(b - a))
        if length < 14:
            continue
        u, out, turn = (b - a) / length, outward(a, b), C.heading(b - a) - 90
        for lower, upper in bands:
            _louvres(mesh, a + u * 6, b - u * 6, floor + height * lower, floor + height * upper)
        for s in np.linspace(6, length - 6, max(2, int(round(length / 14)))):
            mesh.box((*(a + u * s + out * 0.25), floor + 1.1), (0.45, 0.5, height - 1.1), "painted_metal", C.PALE, heading=turn, solid=False)
        for s in np.arange(16, length - 12, 32):
            mesh.box((*(a + u * s + out * 0.12), floor), (4.2, 0.3, 4.4), "painted_metal", LOUVRE, heading=turn, solid=False)
    _corners(mesh, shape, ring, floor, low, top)
    _roof_plant(mesh, shape, top, random)


def _corners(mesh: Mesh, shape: Polygon, ring, floor: float, low: float, top: float) -> None:
    """Stair towers with a strip of glass at two opposite corners."""
    middle, u, n, length, width = C.axes(shape)
    for su, sn in ((1, 1), (-1, -1)):
        want = middle + u * su * length / 2 + n * sn * width / 2
        corner = min(ring[:-1], key=lambda p: np.hypot(*(p - want)))
        spot = corner + (middle - corner) / np.hypot(*(middle - corner)) * 5.5
        mesh.box((*spot, low - 1), (9.5, 9.5, top - low + 5.0), "painted_metal", C.PALE, heading=C.heading(u) - 90)
        for axis, sign in ((u, su), (n, sn)):
            face = spot + axis * sign * 4.8
            size = (0.2, 3.2, top - floor) if axis is u else (3.2, 0.2, top - floor)
            mesh.box((*face, floor + 2), size, "glass", C.GLASS, heading=C.heading(u) - 90, solid=False)


def _roof_plant(mesh: Mesh, shape: Polygon, top: float, random) -> None:
    """Cooling towers in a row, ducts and exhaust stacks, all set back from the edge."""
    room = shape.buffer(-13)
    room = max(room.geoms, key=lambda g: g.area) if room.geom_type == "MultiPolygon" else room
    if room.is_empty or room.area < 300:
        return
    middle, u, n, length, width = C.axes(room)
    turn = C.heading(u) - 90
    lanes = [s for s in (-0.32, 0.0, 0.32)] if width > 60 else [0.0]
    for k, lane in enumerate(lanes):
        kind = (k + int(random.integers(3))) % 3
        for s in np.arange(-length / 2 + 6, length / 2 - 4, 11.0):
            spot = middle + u * s + n * lane * width
            if not room.contains(Point(spot)):
                continue
            if kind == 0:
                mesh.box((*spot, top), (8.6, 8.0, 4.6), "painted_metal", C.PALE, heading=turn, solid=False)
                mesh.lathe((*spot, top + 4.6), [(3.0, 0), (2.7, 0.9), (2.9, 1.5)], "painted_metal", STACK, segments=14, solid=False)
                mesh.lathe((*spot, top + 5.2), [(2.75, 0), (0, 0.01)], "painted_metal", C.DARK, segments=14, solid=False)
            elif kind == 1:
                mesh.lathe((*spot, top), [(1.1, 0), (0.95, 2.4), (0.95, float(random.uniform(7.5, 10.0)))], "painted_metal", STACK, segments=12, solid=False)
                mesh.box((*(spot + n * 4), top), (6.0, 3.4, 3.0), "painted_metal", STACK, heading=turn, solid=False)
            else:
                mesh.box((*spot, top), (11.0, 5.4, 3.4), "painted_metal", SHELL, heading=turn, solid=False)
                mesh.beam((*(spot + n * 4.4 - u * 5.5), top + 1.6), (*(spot + n * 4.4 + u * 5.5), top + 1.6), 1.5, 1.5, "painted_metal", STACK, solid=False)


def office(mesh: Mesh, shape: Polygon, ground, storeys: int, colour=C.WHITE, storey: float = 4.1, fins: float = 0.0) -> tuple[float, float]:
    """An office block with bands of glass, a taller open ground floor and white edges. Returns the heights of its floor and roof."""
    shape = shape.simplify(0.4)
    floor, low = C.floor_of(ground, shape)
    first, top = floor + 5.4, floor + 5.4 + (storeys - 1) * storey
    hall = shape.buffer(-1.6, join_style="mitre")
    hall = hall if hall.geom_type == "Polygon" and not hall.is_empty else shape
    mesh.prism(hall.exterior.coords, low - 1, first, "glass", C.GLASS)
    mesh.prism(shape.buffer(0.4, join_style="mitre").exterior.coords, low - 1.2, floor + 0.12, "concrete", C.CONCRETE)
    glazed(mesh, shape, first, first, top, colour, bottom=True)
    for z in (first - 0.15, top - 0.1):
        mesh.prism(shape.buffer(0.5, join_style="mitre").exterior.coords, z, z + 0.5, "painted_metal", C.WHITE, bottom=True)
    ring = ring_of(shape)
    for a, b in zip(ring[:-1], ring[1:]):
        length = np.hypot(*(b - a))
        if length < 9:
            continue
        u, out, turn = (b - a) / length, outward(a, b), C.heading(b - a) - 90
        for s in np.linspace(1.2, length - 1.2, max(2, int(round(length / 8.4)) + 1)):
            mesh.box((*(a + u * s - out * 0.8), floor), (0.7, 0.7, first - floor), "concrete", C.PALE, heading=turn)
        if fins:
            for s in np.arange(fins, length - 0.5, fins):
                mesh.box((*(a + u * s + out * 0.25), first + 0.4), (0.16, 0.5, top - first - 0.5), "painted_metal", C.WHITE, heading=turn, solid=False)
    core = shape.buffer(-7)
    core = max(core.geoms, key=lambda g: g.area) if core.geom_type == "MultiPolygon" else core
    if not core.is_empty and core.area > 60:
        middle, u, _, length, width = C.axes(core)
        mesh.prism(core.intersection(Point(middle).buffer(max(length, width) * 0.35)).exterior.coords, top, top + 3.6, "painted_metal", C.PALE)
    return floor, top


def letters(mesh: Mesh, text: str, a, b, z: float, size: float, colour=C.DARK, stand: float = 0.5, board: bool = True) -> None:
    """A plain name in the middle of a wall that runs counter-clockwise from a to b.

    stand is how far fins or a cornice reach out from the wall; a board carries the letters in front of them.
    """
    out, middle = outward(a, b), (a + b) / 2
    if board:
        mesh.box((*(middle + out * stand / 2), z - size * 0.25), (size * (len(text) * 1.1 + 0.5), stand, size * 1.5), "painted_metal", C.WHITE, heading=C.heading(b - a) - 90, solid=False)
    write(mesh, text, (*(middle + out * (stand + 0.05)), z), C.heading(out), size, 0.15, colour=colour)


def facing(shape: Polygon, target) -> tuple[np.ndarray, np.ndarray]:
    """The wall that somebody at target sees best."""
    ring = ring_of(shape)
    middle = np.asarray(shape.centroid.coords[0])
    toward = (np.asarray(target, float) - middle) / max(np.hypot(*(np.asarray(target, float) - middle)), 1e-6)
    return max(zip(ring[:-1], ring[1:]), key=lambda e: np.hypot(*(e[1] - e[0])) * max(0.0, outward(*e) @ toward))
