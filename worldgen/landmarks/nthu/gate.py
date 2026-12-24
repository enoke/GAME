"""The main gate on 光復路 and the south gate: pylon with the name, toll house, barriers and islands.

Positions come from the map and the aerial photograph of 2024. The pylon is about 14 m high, estimated from photographs.
"""

from __future__ import annotations

import numpy as np
from shapely.geometry import Polygon

from . import kit as K

NAME = "國立清華大學"
PYLON, ENTRY = (228.5, 676.5), 42.0  # place of the pylon, and the direction from the campus out to 光復路
SOUTH = (-590.0, -444.0)
YARD = [(240.0, 684.5), (226.5, 684.0), (225.0, 676.0), (228.5, 664.0), (232.5, 662.0), (236.5, 671.0)]
ISLANDS = [[(224.0, 634.5), (226.5, 630.5), (232.5, 634.0), (237.5, 640.5), (232.0, 647.0)], [(243.0, 656.5), (249.5, 663.0), (250.0, 668.0), (246.5, 668.0), (240.8, 660.0)]]


def floors(add) -> None:
    add(Polygon(YARD))


def _pylon(m: K.Campus, x: float, y: float) -> None:
    """Three white slabs side by side that grow narrower towards the top, with the name on the side of the road."""
    z = float(m.at(x, y))
    K.slab(m, K.rect(x, y, 5.0, 3.6, ENTRY + 180), z - 1.0, z + 0.14, "stone", K.PALE)
    levels = [(0.1, 1.0), (4.7, 0.94), (9.2, 0.88), (13.4, 0.82)]
    for s, t, high in ((-1.12, -0.25, -0.5), (0.0, 0.25, 0.0), (1.12, -0.25, -0.5)):
        for (z0, w0), (z1, w1) in zip(levels[:-1], levels[1:]):
            top = z1 + (high if z1 > 13 else 0)
            rings = []
            for h, w in ((z0, w0), (top, w1)):
                c = np.array([x, y]) + K.rightward(ENTRY) * s * w + K.outward(ENTRY) * t
                rings.append(np.c_[K.rect(*c, 1.12 * w, 2.1 * w, ENTRY + 180), np.full(4, z + h)])
            for i in range(4):
                j = (i + 1) % 4
                m.quad(rings[0][i], rings[0][j], rings[1][j], rings[1][i], "plaster", K.WHITE)
            c = np.array([x, y]) + K.rightward(ENTRY) * s * w1 + K.outward(ENTRY) * t
            K.slab(m, K.rect(*c, 1.12 * w1 + 0.10, 2.1 * w1 + 0.12, ENTRY + 180), z + top - 0.12, z + top + 0.14, "plaster", K.WHITE)
    p = np.array([x, y]) + K.outward(ENTRY) * (0.25 + 1.05 * 0.94 + 0.02)
    for i, letter in enumerate(NAME):
        K.write(m, letter, (*p, z + 8.35 - 0.70 * i), ENTRY, 0.62, 0.05, "painted_metal", (0.05, 0.04, 0.03), "kai")


def _barrier(m: K.Campus, x: float, y: float, heading: float, length: float) -> None:
    """A yellow case with a striped arm across the lane. The arm stands open, so that nobody is locked in."""
    z = float(m.at(x, y))
    m.box((x, y, z - 0.2), (0.35, 0.45, 1.25), "painted_metal", (0.55, 0.32, 0.03), heading=heading)
    a = np.array([x, y, z + 0.95])
    lean = np.array([*K.rightward(heading) * 0.17, 0.985]) * length
    for k in range(6):
        m.beam(a + lean * k / 6, a + lean * (k + 1) / 6, 0.07, 0.07, "painted_metal", K.WHITE if k % 2 else K.RED, solid=False)


def _toll_house(m: K.Campus, shape: Polygon) -> None:
    """A low house of glass and white walls under a wide flat roof."""
    ring = K.corners(shape)
    x, y = shape.centroid.coords[0]
    z = float(m.at(x, y)) + 0.15
    K.slab(m, shape.buffer(-0.4, join_style="mitre"), z - 0.8, z, "concrete", K.CONCRETE)
    K.slab(m, shape, z + 2.9, z + 3.25, "plaster", K.WHITE)
    inner = shape.buffer(-2.0, join_style="mitre")
    K.slab(m, inner, z, z + 1.0, "plaster", K.WHITE)
    K.slab(m, inner.buffer(-0.08, join_style="mitre"), z + 1.0, z + 2.9, "glass", (0.035, 0.042, 0.046))
    for px, py in np.vstack([K.corners(inner), K.corners(shape.buffer(-0.7, join_style="mitre"))]):
        m.box((px, py, z), (0.16, 0.16, 2.9), "painted_metal", K.WHITE, heading=ENTRY)
    for px, py in ring * 0.5 + np.roll(ring, -1, 0) * 0.5:
        q = np.array([px, py]) * 0.75 + np.array([x, y]) * 0.25
        m.box((*q, z + 2.86), (1.2, 0.2, 0.05), "lamp", (0.85, 0.82, 0.72), heading=ENTRY, solid=False)


def _island(m: K.Campus, ring) -> None:
    shape = Polygon(ring).buffer(-0.6).buffer(0.6)
    outer = K.along(np.asarray(shape.exterior.coords), 1.0)
    ground = m.at(*outer.T)
    K.wall_along(m, outer, ground - 0.3, ground + 0.16, 0.25, "concrete", (0.36, 0.10, 0.09))
    K.carpet(m, shape, 0.12, "grass", (0.075, 0.125, 0.03))


def _arrow(m: K.Campus, x: float, y: float, heading: float) -> None:
    """A white arrow on the lane."""
    out, side = K.outward(heading), K.rightward(heading)
    place = lambda s, t: np.array([x, y]) + side * s + out * t
    for shape in ([(-0.09, 0), (0.09, 0), (0.09, 2.4), (-0.09, 2.4)], [(-0.32, 2.4), (0.32, 2.4), (0.0, 3.7)]):
        ring = np.array([place(-s, t) for s, t in shape])  # rightward() is meant for somebody who faces the wall
        m.add(np.c_[ring, m.at(*ring.T) + 0.055], [[0, i, i + 1] for i in range(1, len(ring) - 1)], "painted_metal", (0.60, 0.60, 0.58), solid=False)


def main_gate(m: K.Campus, features: list[dict]) -> None:
    K.carpet(m, Polygon(YARD).buffer(-0.1), 0.06, "stone_blocks", (0.22, 0.22, 0.215))
    _pylon(m, *PYLON)
    house = next((m.shape(f) for f in features if f["kind"] == "building" and f["shape"] == "area" and np.hypot(*(m.points(f).mean(axis=0) - (240.8, 651.0))) < 5), None)
    if house is not None:
        _toll_house(m, house)
    for ring in ISLANDS:
        _island(m, ring)
    _barrier(m, 232.6, 651.8, ENTRY, 4.2)
    _barrier(m, 247.6, 646.8, ENTRY + 180, 4.2)
    for s in (0.0, 3.0):
        _arrow(m, *(np.array([240.5, 672.5]) + K.rightward(ENTRY) * s), ENTRY + 180)
        _arrow(m, *(np.array([255.5, 658.5]) + K.rightward(ENTRY) * s), ENTRY)
    x, y = 231.5, 668.8
    K.board(m, x, y, m.at(x, y), ENTRY, 1.5, 1.9, K.PURPLE, [(NAME, 0.9), ("北校門", 1.1), ("光復路二段 101 號", 0.62)], legs=0.7)


def south_gate(m: K.Campus) -> None:
    """A round white guard house of glass below a disc, between the lanes."""
    x, y = SOUTH
    z = float(m.at(*K.circle(x, y, 3.2, 12).T).max()) + 0.16
    m.lathe((x, y, z - 1.4), [(3.6, 0), (3.6, 1.4), (0.0, 1.41)], "concrete", K.PALE, segments=28, smooth=False)
    m.lathe((x, y, z), [(2.2, 0), (2.2, 1.0)], "plaster", K.WHITE, segments=28)
    m.lathe((x, y, z + 1.0), [(2.12, 0), (2.12, 1.7)], "glass", (0.035, 0.042, 0.046), segments=28)
    for px, py in K.circle(x, y, 2.16, 10):
        m.box((px, py, z + 1.0), (0.08, 0.08, 1.7), "painted_metal", K.WHITE, solid=False)
    m.lathe((x, y, z + 2.7), [(2.2, 0), (3.9, 0.1), (4.0, 0.3), (3.9, 0.5), (0.0, 0.62)], "plaster", K.WHITE, segments=32)
    for heading in (35.0, 215.0):
        p = np.array([x, y]) + K.outward(heading) * 3.97
        K.write(m, "清華南門", (*p, z + 3.35), heading, 0.55, 0.06, "painted_metal", K.PURPLE, "kai")
        q = np.array([x, y]) + K.outward(heading + 90) * 4.4
        _barrier(m, *q, heading, 4.0)


def build(m: K.Campus, features: list[dict]) -> None:
    main_gate(m, features)
    south_gate(m)
