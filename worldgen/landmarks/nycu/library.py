"""浩然圖書資訊中心: bands of concrete over strips of glass, an open colonnade, a curved bay and vaulted skylights."""

from __future__ import annotations

import numpy as np
from shapely.geometry import Polygon

from ...mesh import Mesh
from ..nthu import kit as K
from . import parts as P

STOREYS, STOREY = 8, 3.9  # the map counts nine with the basement; the height of a storey is estimated from photos
OPEN, PORCH = 0.62, 3  # from this share of the length to the northern end the three lowest storeys stand open behind columns
TILE = (0.50, 0.415, 0.375)
DEEP = 1.1  # the glass lies so far behind the bands


def build(m: K.Campus, shape: Polygon, ground) -> float:
    # The narrow point on the map is the glazed tunnel, not an eight-storey tower.
    east = P.Face(*K.front(shape, 90))
    west = P.Face(*K.front(shape, 270))
    north = min(east.length, (west.a - east.a) @ east.u)
    shape = shape.intersection(Polygon(east.ring(-5, north, -100, 5))).simplify(0.3)
    side, back = P.Face(*K.front(shape, 90)), P.Face(*K.front(shape, 270))
    floor, foot = P.levels(m, shape, ground)
    top = floor + STOREYS * STOREY
    lower = shape.difference(Polygon(side.ring(side.length * OPEN, side.length + 5, -9.0, 5.0)))
    lower = lower.difference(Polygon(back.ring(-5, back.length * 0.40, -6, 5)))
    front = P.Face(*K.front(lower, 0))
    for part, first, count in ((lower, 0, PORCH), (shape, PORCH, STOREYS - 1 - PORCH)):  # the highest row is the open crown
        K.rooms(m, part, floor + first * STOREY, count, STOREY)
        P.windows(m, part, [(floor + k * STOREY + 1.5, floor + (k + 1) * STOREY - 0.7) for k in range(first, first + count)], DEEP)
        core = P.shrink(part, DEEP)
        m.prism(core.exterior.coords, floor + first * STOREY if first else foot, floor + (first + count) * STOREY,
                "glass", P.GLASS, top="concrete", top_colour=P.ROOF, bottom=True)
        if not m.far:
            _frames(m, core, floor, first, count)
    main = back.length * 0.50
    K.entrance(m, lower, *back.at(main), floor, STOREY, 6.0, 2.5, 3.1, TILE, "tiles", posts_=False, wing=5.0, sign="")
    K.entrance(m, lower, *front.at(front.length / 2), floor, STOREY, 4.0, 1.0, 3.0, P.PALE, posts_=False)
    K.entrance(m, lower, *side.at(side.length * OPEN + 9.0, -9.0), floor, STOREY, 4.0, 1.0, 3.0, P.PALE, posts_=False)
    for level in range(STOREYS):
        low, ring = floor + level * STOREY, shape if level >= PORCH else lower
        m.prism(ring.exterior.coords, foot if level == 0 else low - 0.7, low + 1.5, "mosaic", TILE, top="concrete", top_colour=P.ROOF, bottom=True)
        if level and not m.far:
            # Thin, detached lips cast the second line of shade below each ribbon.
            for f in P.faces(ring):
                if f.length > 12:
                    f.box(m, 0.4, f.length - 0.4, -DEEP, 0.40, low - 1.03, low - 0.94, "painted_metal", P.PALE, solid=False)
                    f.trim(m, 0, f.length, 0.012, low - 0.66, low - 0.59, P.GREY)
    _crown(m, shape, top)
    for f, start, end in ((side, side.length * OPEN + 2, side.length - 6), (back, 6, back.length * 0.40 - 2)):
        for s in np.linspace(start, end, 5):
            m.lathe((*f.at(s, -1.65), foot), [(0.69, 0), (0.69, floor + PORCH * STOREY - 0.7 - foot)], "mosaic", TILE, segments=14)
        s = f.length - 3.6 if f is side else 0.0
        for dx in (0.0, 2.2):
            f.box(m, s + dx, s + dx + 1.45, -2.9, 0.25, foot, top, "mosaic", TILE)
    side.box(m, 14, 20, -0.04, 0.8, foot, top, "mosaic", TILE)
    back.box(m, main - 7, main + 7, -0.03, 0.24, floor + 3.57, floor + 7, "mosaic", TILE)
    K.paint(m, "浩然圖書資訊中心", back.at(main, 0.26, floor + 4.6), back.heading, 0.94, P.DARK, "kai", width=10)
    _window(m, side, side.length * OPEN - 8.0, floor + 4 * STOREY, 16.0, 3.25 * STOREY)
    _bay(m, side, side.length * 0.26, side.length * 0.60, foot, floor)
    _skylights(m, side, top - STOREY + 1.5)
    _canopy(m, front, ground, floor)
    _pergola(m, side, ground, floor)
    return top


def _frames(m, core, floor, first, count):
    for f in P.faces(core):
        if f.length < 2:
            continue
        base = floor + STOREY * first
        for s in np.linspace(0.04, f.length - 0.04, 1 + round(f.length / 1.48)):
            f.trim(m, s - 0.034, s + 0.034, 0.018, base, base + STOREY * count)
        for k in range(count):
            z = base + k * STOREY + 2.67
            f.trim(m, 0, f.length, 0.02, z, z + 0.055)


def _crown(m: Mesh, shape: Polygon, top: float) -> None:
    """The open frame around the roof: posts and two beams, with the sky between them."""
    inner = P.shrink(shape, 3.2)
    m.prism(shape.exterior.coords, top - 0.8, top, "concrete", TILE, holes=[P.shrink(shape, 0.7).exterior.coords], bottom=True)
    m.prism(P.shrink(shape, 2.5).exterior.coords, top - 0.8, top, "concrete", TILE, holes=[inner.exterior.coords], bottom=True)
    for face in P.faces(shape):
        if face.length < 9:
            continue
        for s in np.linspace(0.5, face.length - 0.5, max(2, round(face.length / 7.4) + 1)):
            face.box(m, s - 0.35, s + 0.35, -3.2, -0.05, top - 0.8, top - 0.05, "concrete", TILE)
            face.box(m, s - 0.35, s + 0.35, -0.75, -0.05, top - STOREY + 1.4, top - 0.8, "concrete", TILE)


def _canopy(m: Mesh, wall: P.Face, ground, base: float) -> None:
    """The glazed barrel over the way in at the northern end."""
    face = P.Face(wall.at(wall.length / 2 - 8, 6), wall.at(wall.length / 2 + 8, 6))
    floor, a = base + 0.6, np.linspace(0, np.pi, 11)
    rows = [[face.at(8.0 - 4.0 * np.cos(v), out, floor + 2.4 + 2.6 * np.sin(v)) for v in a] for out in (-6.0, 8.0)]
    n, i = len(a), np.arange(len(a) - 1)
    m.add(np.concatenate(rows), np.concatenate([np.c_[i, i + n, i + n + 1], np.c_[i, i + n + 1, i + 1], np.c_[i + n + 1, i + n, i], np.c_[i + 1, i + n + 1, i]]), "glass", P.GLASS, solid=False)
    for out in np.linspace(-6.0, 8.0, 6):
        arc = [face.at(8.0 - 4.05 * np.cos(v), out, floor + 2.4 + 2.65 * np.sin(v)) for v in a]
        for p, q in zip(arc[:-1], arc[1:]):
            m.beam(p, q, 0.14, 0.14, "painted_metal", P.WHITE, solid=False)
        for s in (3.95, 12.05):
            foot = float(ground(*face.at(s, out))) - 0.6
            face.box(m, s - 0.1, s + 0.1, out - 0.1, out + 0.1, foot, floor + 2.5, "painted_metal", P.WHITE)
    for p, q in zip(*rows):
        m.beam(p, q, 0.07, 0.08, "painted_metal", P.STEEL, solid=False)


def _window(m: Mesh, side: P.Face, s: float, z: float, wide: float, high: float) -> None:
    """The large square window over the entrance."""
    side.box(m, s, s + wide, -1.0, 0.45, z, z + high, "glass", P.DARK)
    for i in range(1, 12):
        x, h = s + wide * i / 12, z + high * i / 12
        side.trim(m, x - 0.035, x + 0.035, 0.47, z, z + high)
        side.trim(m, s, s + wide, 0.47, h - 0.035, h + 0.035)
    for i in range(5):
        across, up = s + wide * i / 4, z + high * i / 4
        width = 0.56 if i in (0, 4) else 0.16
        side.box(m, across - width, across + width, 0.0, 1.0, z - 0.55, z + high + 0.55, "mosaic", TILE)
        side.box(m, s - 0.56, s + wide + 0.56, 0.0, 0.96, up - width, up + width, "mosaic", TILE)


def _bay(m: Mesh, side: P.Face, s0: float, s1: float, foot: float, floor: float) -> None:
    """The curved reading room in front of the lower storeys."""
    t = np.linspace(0, 1, 19)
    curve = lambda out: Polygon([side.at(s0 + (s1 - s0) * v, out * np.sin(np.pi * v) ** 0.7) for v in t] + [side.at(s1, -1.0), side.at(s0, -1.0)])
    m.prism(curve(5.2).exterior.coords, foot, floor + 3 * P.ROW, "glass", P.GLASS)
    for low, high in ((None, 1.0), (P.ROW, P.ROW + 1.1), (2 * P.ROW, 2 * P.ROW + 1.1), (3 * P.ROW, 3 * P.ROW + 0.9)):
        m.prism(curve(5.7).exterior.coords, foot if low is None else floor + low, floor + high, "mosaic", TILE, bottom=True)
    for v in t[1:-1]:
        p = side.at(s0 + (s1 - s0) * v, 5.21 * np.sin(np.pi * v) ** 0.7)
        m.beam((*p, floor), (*p, floor + 3 * P.ROW), 0.17, 0.17, "painted_metal", P.PALE, solid=False)


def _skylights(m: Mesh, side: P.Face, top: float) -> None:
    """Four vaults over the reading halls, and the block with the lifts and cooling."""
    a = np.linspace(0, np.pi, 11)
    for i in range(4):
        s, wide, near, far = side.length * 0.50 + i * 7.6, 5.2, -22.0, -38.0
        arc = [(s + wide / 2 - wide / 2 * np.cos(v), 1.0 + 2.4 * np.sin(v)) for v in a]
        rows = [[side.at(q, out, top + z) for q, z in arc] for out in (near, far)]
        n, i0 = len(arc), np.arange(len(arc) - 1)
        m.add(np.concatenate(rows), np.concatenate([np.c_[i0, i0 + 1, i0 + n + 1], np.c_[i0, i0 + n + 1, i0 + n]]), "concrete", P.CREAM)
        for out, row in zip((near, far), rows):
            fan = np.array([[0, k, k + 1] for k in range(1, n - 1)])
            m.add(row, fan[:, ::-1] if out == near else fan, "glass", P.DARK)
        side.box(m, s, s + wide, far, near, top, top + 1.0, "concrete", P.CREAM)
    side.box(m, 6, 24, -42, -26, top, top + 4.2, "concrete", TILE)
    for out in (-12, -19):
        P.cooling(m, side, 15, out, top, 2.6)


def _pergola(m: Mesh, side: P.Face, ground, floor: float) -> None:
    """Open frames that step down at the southern end."""
    for step, high in enumerate((13.0, 9.0, 5.0)):
        for out in (-2.0, -9.0, -16.0):
            s = -5.0 * (step + 1)
            foot = float(ground(*side.at(s, out))) - 1.0
            side.box(m, s - 0.3, s + 0.3, out - 0.3, out + 0.3, foot, floor + high, "concrete", P.CREAM)
            side.box(m, s - 0.3, s + 5.0, out - 0.2, out + 0.2, floor + high - 0.6, floor + high, "concrete", P.CREAM)
        side.box(m, s - 0.3, s + 0.3, -16.3, -1.7, floor + high - 0.6, floor + high, "concrete", P.CREAM)
