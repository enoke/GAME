"""浩然圖書資訊中心: bands of concrete over strips of glass, an open colonnade, a curved bay and vaulted skylights."""

from __future__ import annotations

import numpy as np
from shapely.geometry import Polygon

from ...mesh import Mesh
from . import parts as P

STOREYS, STOREY = 8, 3.9  # the map counts nine with the basement; the height of a storey is estimated from photos
OPEN, PORCH = 0.62, 3  # from this share of the length to the northern end the three lowest storeys stand open behind columns
TILE = (0.42, 0.345, 0.285)


def build(m: Mesh, shape: Polygon, ground) -> float:
    side = P.faces(shape)[0]
    side = side if side.n[0] > 0 else next(f for f in P.faces(shape) if f.n[0] > 0.9)  # the one that looks at the pond in the east
    floor = float(np.median(ground(*np.array([side.at(s, 3.0) for s in np.linspace(5, side.length - 5, 15)]).T)))
    foot, top = P.levels(shape, ground)[1], floor + STOREYS * STOREY
    core = P.shrink(shape, 1.1)
    porch = Polygon(side.ring(side.length * OPEN, side.length + 5, -9.0, 5.0))
    m.prism(P.shrink(core.difference(porch), 0.0).exterior.coords, foot, floor + PORCH * STOREY, "glass", P.GLASS)
    m.prism(core.exterior.coords, floor + PORCH * STOREY, top - STOREY, "glass", P.GLASS, top="concrete", top_colour=P.ROOF, bottom=True)
    for level in range(STOREYS):
        low, ring = floor + level * STOREY, shape if level >= PORCH else P.shrink(shape.difference(porch), 0.0)
        m.prism(ring.exterior.coords, foot if level == 0 else low - 0.7, low + 1.5, "concrete", TILE, top="concrete", top_colour=P.ROOF, bottom=True)
    _crown(m, shape, top)
    for s in np.arange(side.length * OPEN + 1.2, side.length, 7.4):
        m.lathe((*side.at(s, -1.2), foot), [(0.55, 0), (0.55, floor + PORCH * STOREY - 0.7 - foot)], "concrete", TILE, segments=14)
    for s in (0.0, side.length - 1.6):
        side.box(m, s, s + 1.6, -1.6, 0.25, floor + PORCH * STOREY - 0.7 if s else foot, top + 1.3, "concrete", TILE)
    _window(m, side, side.length * OPEN - 5.5, floor + 4 * STOREY, 11.0, 2.8 * STOREY)
    _bay(m, side, side.length * 0.26, side.length * 0.60, foot, floor)
    _skylights(m, side, top - STOREY + 1.5)
    _canopy(m, shape, ground)
    _pergola(m, side, ground, floor)
    return top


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


def _canopy(m: Mesh, shape: Polygon, ground) -> None:
    """The glazed barrel over the way in at the northern end."""
    middle = shape.centroid.x
    face = P.Face((middle + 8.0, shape.bounds[3] - 2.0), (middle - 8.0, shape.bounds[3] - 2.0))
    floor, a = float(ground(*face.at(8.0, 6.0))), np.linspace(0, np.pi, 11)
    rows = [[face.at(8.0 - 4.0 * np.cos(v), out, floor + 2.4 + 2.6 * np.sin(v)) for v in a] for out in (-6.0, 8.0)]
    n, i = len(a), np.arange(len(a) - 1)
    m.add(np.concatenate(rows), np.concatenate([np.c_[i, i + n, i + n + 1], np.c_[i, i + n + 1, i + 1], np.c_[i + n + 1, i + n, i], np.c_[i + 1, i + n + 1, i]]), "glass", P.GLASS, solid=False)
    for out in np.linspace(-6.0, 8.0, 6):
        arc = [face.at(8.0 - 4.05 * np.cos(v), out, floor + 2.4 + 2.65 * np.sin(v)) for v in a]
        for p, q in zip(arc[:-1], arc[1:]):
            m.beam(p, q, 0.14, 0.14, "painted_metal", P.WHITE, solid=False)
        for s in (3.95, 12.05):
            face.box(m, s - 0.1, s + 0.1, out - 0.1, out + 0.1, floor - 0.6, floor + 2.5, "painted_metal", P.WHITE)


def _window(m: Mesh, side: P.Face, s: float, z: float, wide: float, high: float) -> None:
    """The large square window over the entrance."""
    side.box(m, s, s + wide, -1.0, 0.12, z, z + high, "glass", P.DARK)
    for i in range(5):
        across, up = s + wide * i / 4, z + high * i / 4
        side.box(m, across - 0.16, across + 0.16, 0.0, 0.34, z - 0.16, z + high + 0.16, "concrete", P.WHITE)
        side.box(m, s - 0.16, s + wide + 0.16, 0.0, 0.34, up - 0.16, up + 0.16, "concrete", P.WHITE)


def _bay(m: Mesh, side: P.Face, s0: float, s1: float, foot: float, floor: float) -> None:
    """The curved reading room in front of the lower storeys."""
    t = np.linspace(0, 1, 19)
    curve = lambda out: Polygon([side.at(s0 + (s1 - s0) * v, out * np.sin(np.pi * v) ** 0.7) for v in t] + [side.at(s1, -1.0), side.at(s0, -1.0)])
    m.prism(curve(5.2).exterior.coords, foot, floor + 3 * P.ROW, "glass", P.GLASS)
    for low, high in ((None, 1.0), (P.ROW, P.ROW + 1.1), (2 * P.ROW, 2 * P.ROW + 1.1), (3 * P.ROW, 3 * P.ROW + 0.9)):
        m.prism(curve(5.7).exterior.coords, foot if low is None else floor + low, floor + high, "concrete", TILE, bottom=True)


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


def _pergola(m: Mesh, side: P.Face, ground, floor: float) -> None:
    """Open frames that step down at the southern end."""
    for step, high in enumerate((13.0, 9.0, 5.0)):
        for out in (-2.0, -9.0, -16.0):
            s = -5.0 * (step + 1)
            foot = float(ground(*side.at(s, out))) - 1.0
            side.box(m, s - 0.3, s + 0.3, out - 0.3, out + 0.3, foot, floor + high, "concrete", P.CREAM)
            side.box(m, s - 0.3, s + 5.0, out - 0.2, out + 0.2, floor + high - 0.6, floor + high, "concrete", P.CREAM)
        side.box(m, s - 0.3, s + 0.3, -16.3, -1.7, floor + high - 0.6, floor + high, "concrete", P.CREAM)
