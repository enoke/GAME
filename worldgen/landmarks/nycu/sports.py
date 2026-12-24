"""綜合球館 with its white vault, 體育館 with four corner towers, and the grandstand at the track."""

from __future__ import annotations

import numpy as np
from shapely.geometry import Polygon

from ...lettering import write
from ...mesh import Mesh
from . import parts as P

MAROON, STAND_GREEN = (0.16, 0.035, 0.030), (0.10, 0.30, 0.19)


def arena(m: Mesh, shape: Polygon, ground) -> float:
    """A flat vault on white walls, carried by arched ribs that stand out above the roof. Heights estimated from aerial photos."""
    floor, foot = P.levels(shape, ground)
    eaves, rise = floor + 11.0, 4.0
    m.prism(shape.exterior.coords, foot, eaves, "facade", P.WHITE, top="roof_metal", top_colour=P.WHITE, bay=P.BAY, v_range=(foot - floor, 3 * P.ROW))
    west, south, east, north = P.shrink(shape, 0.2).bounds
    t = np.linspace(0, 1, 15)
    arc = lambda y, lift=0.0: np.c_[west + (east - west) * t, np.full(15, y), eaves + lift + rise * np.sin(np.pi * t) ** 0.8]
    a, b, n, i = arc(south), arc(north), 15, np.arange(14)
    m.add(np.concatenate([a, b]), np.concatenate([np.c_[i, i + 1, i + n + 1], np.c_[i, i + n + 1, i + n]]), "roof_metal", P.WHITE, smooth=True)
    for row, turn in ((a, 1), (b, -1)):
        low = row.copy()
        low[:, 2] = eaves
        faces = np.concatenate([np.c_[i, i + 1, i + n + 1], np.c_[i, i + n + 1, i + n]])
        m.add(np.concatenate([low, row]), faces[:, ::turn], "painted_metal", P.WHITE)
    for y in np.linspace(south + 1.0, north - 1.0, 7):
        rib = arc(y, 0.35)
        for p, q in zip(rib[:-1], rib[1:]):
            m.beam(p, q, 0.4, 0.5, "painted_metal", P.WHITE, solid=False)
    return eaves + rise


def gymnasium(m: Mesh, shape: Polygon, ground) -> float:
    """Concrete walls between four corner towers, a wide flight of steps and the entrance in the north."""
    floor, foot = P.levels(shape, ground)
    top = floor + 12.5
    side = max(P.faces(shape), key=lambda f: f.n[1])
    towers = [Polygon(side.ring(s, s + 7.0, o, o + 7.0)) for s in (-0.8, side.length - 6.2) for o in (-6.2, -48.5)]
    m.prism(P.shrink(shape, 1.5).exterior.coords, foot, top - 0.6, "concrete", P.CREAM, top="concrete", top_colour=P.ROOF)
    m.prism(shape.exterior.coords, floor + 8.2, top, "concrete", P.CREAM, holes=[P.shrink(shape, 1.6).exterior.coords], bottom=True)
    for tower in towers:
        m.prism(tower.exterior.coords, foot, top + 0.6, "concrete", P.CREAM, top="concrete", top_colour=P.ROOF)
    s0, s1 = 14.0, side.length - 14.0
    side.box(m, 6.2, s0, -1.5, -1.2, floor, floor + 8.2, "painted_metal", MAROON)
    side.box(m, s1, side.length - 6.2, -1.5, -1.2, floor, floor + 8.2, "painted_metal", MAROON)
    side.box(m, s0, s1, -1.5, -1.2, floor + 1.5, floor + 4.6, "glass", P.DARK)
    side.box(m, s0, s1, -1.5, -0.6, floor + 4.6, floor + 6.6, "concrete", P.CREAM)
    side.box(m, s0, s1, -1.5, -1.3, floor + 6.6, floor + 8.2, "glass", P.DARK)
    for s in np.linspace(s0, s1, 6):
        side.box(m, s - 0.35, s + 0.35, -1.5, -0.6, floor, floor + 8.2, "concrete", P.CREAM)
    for step in range(9):
        side.box(m, s0, s1, -1.4, 4.2 - step * 0.42, foot, floor + 1.5 * (step + 1) / 9, "concrete", P.PALE)
    write(m, "體育館", side.at(side.length / 2, 0.02, top - 2.6), side.heading, 1.3, 0.12, colour=P.DARK, font="kai")
    return top + 0.6


def grandstand(m: Mesh, shape: Polygon, ground) -> float:
    """The roofed stand in the middle of the straight, with steps for the spectators."""
    side = max(P.faces(shape), key=lambda f: -f.n[0])  # it looks west, over the track
    floor, foot = P.levels(shape, ground)
    depth = shape.area / side.length
    for step in range(6):
        side.box(m, 0, side.length, -depth, -step * depth / 9, foot, floor + 0.38 * (step + 1), "concrete", P.PALE)
    for s in np.linspace(side.length * 0.25, side.length * 0.75, 5):
        side.box(m, s - 0.2, s + 0.2, -depth + 0.2, -depth + 0.6, floor, floor + 6.6, "concrete", P.WHITE)
    side.box(m, side.length * 0.22, side.length * 0.78, -depth, -0.8, floor + 6.6, floor + 7.0, "roof_metal", STAND_GREEN)
    return floor + 7.0
