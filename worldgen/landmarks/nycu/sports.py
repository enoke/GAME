"""綜合球館 with its white vault, 體育館 with four corner towers, and the grandstand at the track."""

from __future__ import annotations

import numpy as np
from shapely.geometry import Polygon

from ...lettering import write
from ..nthu import kit as K
from . import parts as P

FORECOURT = 11.0  # metres of slabs before the steps of the gymnasium
MAROON, STAND_GREEN = (0.16, 0.035, 0.030), (0.10, 0.30, 0.19)
RAISED = 1.5  # the floor of the gymnasium above the ground


def arena(m: K.Campus, shape: Polygon, ground) -> float:
    """A flat vault on white walls, carried by arched ribs that stand out above the roof. Heights from the national 3D map."""
    floor, foot = P.levels(m, shape, ground)
    eaves, rise = floor + 13.5, 5.0
    K.block(m, shape, 3, 4.5, floor, foot, P.WHITE, wall=P.WHITE, bay=5.2, pier=2.2, sill=1.5, head=0.7, depth=0.35, parapet=0.0)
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


def gymnasium(m: K.Campus, shape: Polygon, ground) -> float:
    """Concrete walls between four corner towers, a wide flight of steps and the entrance in the north."""
    floor, foot = P.levels(m, shape, ground)
    top, hall = floor + 12.5, floor + RAISED
    side = max(P.faces(shape), key=lambda f: f.n[1])
    towers = [Polygon(side.ring(s, s + 7.0, o, o + 7.0)) for s in (-0.8, side.length - 6.2) for o in (-6.2, -48.5)]
    core = P.shrink(shape, 1.5)
    m.prism(core.exterior.coords, foot, top - 0.6, "concrete", P.CREAM, top="concrete", top_colour=(0.105, 0.088, 0.078))
    K.rooms(m, core, hall, 3, 3.4)
    m.prism(shape.exterior.coords, floor + 8.2, top, "concrete", P.CREAM, holes=[P.shrink(shape, 1.6).exterior.coords], bottom=True)
    for tower in towers:
        m.prism(tower.exterior.coords, foot, top + 0.6, "concrete", P.CREAM, top="concrete", top_colour=P.ROOF)
    m.stamp(K.water_tank(), [side.at(s, -3.0, top + 0.6) for s in (1.4, 3.6, side.length - 3.4, side.length - 1.4)], side.heading)
    if not m.far:
        for row in range(4):  # domes of milky plastic light the hall
            for s in np.linspace(side.length / 2 - 13, side.length / 2 + 13, 12):
                p = side.at(s, -20.0 - 3.2 * row, top - 0.6)
                m.box(p, (1.5, 1.5, 0.35), "painted_metal", P.PALE, heading=side.heading, solid=False)
                m.lathe((*p[:2], p[2] + 0.35), [(0.68, 0), (0.55, 0.22), (0.30, 0.36), (0, 0.40)], "painted_metal", (0.62, 0.64, 0.64), segments=8, solid=False)
        for z in (floor + 9.6, floor + 11.0):  # joints of the cast walls
            side.trim(m, 6.2, side.length - 6.2, 0.012, z, z + 0.03, P.GREY)
        for s in np.arange(9.0, side.length - 7, 3.0):
            side.trim(m, s, s + 0.03, 0.012, floor + 8.2, top, P.GREY)
        K.court(m, Polygon(side.ring(-4.0, side.length + 4.0, 0.0, FORECOURT)), side.heading, 5.0, "concrete", (0.19, 0.185, 0.175), P.PALE)
        for s in (9.0, side.length - 5.0):  # a tree in a square trough, see trees()
            K.slab(m, side.ring(s - 1.6, s + 1.6, FORECOURT - 5.0, FORECOURT - 1.8), floor - 0.6, floor + 0.55, "marble", (0.10, 0.10, 0.105))
    s0, s1 = 14.0, side.length - 14.0
    side.box(m, 6.2, s0, -1.5, -1.2, floor, floor + 8.2, "painted_metal", MAROON)
    side.box(m, s1, side.length - 6.2, -1.5, -1.2, floor, floor + 8.2, "painted_metal", MAROON)
    pane = lambda low, high, out: m.quad(side.at(s0, out, low), side.at(s1, out, low), side.at(s1, out, high), side.at(s0, out, high), "glass", P.DARK)
    pane(hall, floor + 4.6, -1.2)
    side.box(m, s0, s1, -1.5, -0.6, floor + 4.6, floor + 6.6, "concrete", P.CREAM)
    pane(floor + 6.6, floor + 8.2, -1.3)
    bays = np.linspace(s0, s1, 6)
    K.windows(m, side.at(0, -1.5), side.at(side.length, -1.5), [(a + 0.4, b - 0.4, low, high) for low, high in ((hall + 0.2, floor + 4.5), (floor + 6.7, floor + 8.1)) for a, b in zip(bays[:-1], bays[1:])], 0.0)
    for s in np.linspace(s0, s1, 6):
        side.box(m, s - 0.35, s + 0.35, -1.5, -0.6, floor, floor + 8.2, "concrete", P.CREAM)
    K.door(m, *side.at((bays[2] + bays[3]) / 2, -1.48), side.heading, 3.2, hall, 2.6)
    K.stairs(m, *side.at(side.length / 2, -1.45), side.heading, 0.62 * (s1 - s0), hall + 0.02, colour=P.PALE, tread=0.42, landing=2.6)
    write(m, "體育館", side.at(side.length / 2, 0.02, top - 2.6), side.heading, 1.3, 0.12, colour=P.DARK, font="kai")
    return top + 0.6


def grandstand(m: K.Campus, shape: Polygon, ground) -> float:
    """The roofed stand in the middle of the straight, with steps for the spectators."""
    side = max(P.faces(shape), key=lambda f: -f.n[0])  # it looks west, over the track
    floor, foot = P.levels(m, shape, ground)
    depth, long = shape.area / side.length, side.length
    deck, west, east = floor + 1.5, long * 0.23, long * 0.77  # the covered part in the middle
    side.box(m, 0, long, -depth, 0, foot, deck, "concrete", P.PALE)
    for k in range(3):  # broad steps down to the track
        side.box(m, west, east, 0.4 * k, 0.4 * (k + 1), foot, deck - 0.36 * (k + 1), "concrete", P.PALE)
    side.box(m, long * 0.4, long * 0.6, 0, 3.0, foot, deck - 0.2, "concrete", P.WHITE)  # for the speaker
    for s0, s1 in ((0, west), (east, long)):
        side.box(m, s0, s1, -0.2, 0, deck, deck + 0.95, "concrete", P.WHITE)
        side.box(m, s0, s1, -depth, -depth + 0.2, deck, deck + 0.95, "concrete", P.WHITE)
        for step in range(3):
            side.box(m, s0, s1, -depth + 0.2, -depth + 3.6 - 1.1 * step, deck, deck + 0.4 * (step + 1), "concrete", P.PALE)
    for step in range(4):
        side.box(m, west, east, -depth + 0.3, -depth + 4.6 - 1.05 * step, deck, deck + 0.4 * (step + 1), "concrete", P.PALE)
    roof = floor + 6.3
    side.box(m, west, east, -depth, -depth + 0.3, deck, roof, "concrete", P.PALE)
    for s in np.linspace(west + 0.3, east - 0.3, 6):  # columns, and the ribs of the roof over them
        side.box(m, s - 0.2, s + 0.2, -2.2, -1.8, deck, roof, "concrete", P.WHITE)
        side.box(m, s - 0.14, s + 0.14, -depth - 0.4, 1.2, roof + 0.7, roof + 0.95, "roof_metal", STAND_GREEN, solid=False)
    side.box(m, west - 0.7, east + 0.7, -depth - 0.8, 1.6, roof, roof + 0.62, "concrete", P.WHITE)
    side.box(m, west - 0.35, east + 0.35, -depth - 0.45, 1.25, roof + 0.62, roof + 0.72, "roof_metal", STAND_GREEN, solid=False)
    return floor + 7.2
