"""The two gates of the campus: a guard house between the lanes and a low wall with the name of the university."""

from __future__ import annotations

import numpy as np
from shapely.geometry import Polygon

from ...lettering import outlines, write
from ...mesh import Mesh
from ..nthu import kit as K
from . import parts as P

WALL = (0.40, 0.365, 0.315)
LETTERS = (0.31, 0.165, 0.045)  # bronze that has lost its shine
MIDDLE = (300.0, -250.0)  # of the campus, in its metres


def guard_house(m: K.Campus, shape: Polygon, ground) -> float:
    """Grey louvres around a small room. The slab over it tips up towards the arriving cars and comes down to the ground behind; at the north gate it ends on a long wedge of concrete."""
    side = max(P.faces(shape)[:2], key=lambda f: float(np.hypot(*(f.a - MIDDLE))))  # it starts at the end that looks away from the campus
    floor, foot = P.levels(m, shape, ground)
    m.prism(shape.exterior.coords, foot, floor + 0.18, "concrete", P.PALE)
    room, depth = P.shrink(shape, 0.35), shape.area / side.length
    K.rooms(m, room, floor + 0.18, 1, 2.72)
    P.windows(m, room, [(floor + 1.1, floor + 2.6)], 0.0, 1.6, 0.3, 0.08)
    end = min(P.faces(room), key=lambda f: float(np.hypot(*(f.at(f.length / 2) - side.at(0.0, -depth / 2)))))  # below the high edge
    K.door(m, *end.at(end.length / 2, 0.02), end.heading, 1.0, floor + 0.18, 2.2)
    K.stairs(m, *end.at(end.length / 2), end.heading, 1.5, floor + 0.2, colour=P.PALE, landing=0.9, cheeks=False)
    m.prism(room.exterior.coords, floor + 0.18, floor + 2.9, "glass", P.DARK)
    m.prism(room.exterior.coords, floor + 0.18, floor + 1.08, "mosaic", P.GREY)
    for f in P.faces(room):
        for s in np.linspace(0.05, f.length - 0.05, 1 + round(f.length / 1.6)):
            f.trim(m, s - 0.05, s + 0.05, 0.012, floor + 1.08, floor + 2.9, P.DARK)
    low, high, back = floor + 2.95, floor + 4.7, side.length + 0.8
    if tail := m.open is not None and m.open.name == "北大門":
        back = 14.8
        low = float(ground(*side.at(back, -depth / 2))) + 1.3
    under = lambda s: high - (high - low) * (s + 0.8) / (back + 0.8)
    for z in np.arange(0.22, 4.4, 0.2):  # none before the panes, and above the room only as far as the slab leaves room
        if 1.0 < z < 2.3:
            continue
        for f in P.faces(P.shrink(shape, 0.15)):
            along = [(f.at(s) - side.a) @ side.u for s in (0.0, f.length)]
            ends = np.array([0.0, f.length])
            if z > 2.7:  # cut off where the slab comes down
                reach = (high - floor - z - 0.2) / (high - low) * (back + 0.8) - 0.8
                if min(along) > reach:
                    continue
                if abs(along[1] - along[0]) > 0.5:
                    stop = np.clip((reach - along[0]) / (along[1] - along[0]), 0, 1) * f.length
                    ends = np.array([0.0, stop]) if along[0] < along[1] else np.array([stop, f.length])
            if np.ptp(ends) > 0.3 and (z > 2.3 or abs(f.heading - end.heading) > 1):  # the door stays free
                f.box(m, *ends, -0.10, 0.03, floor + z, floor + z + 0.12, "painted_metal", (0.165, 0.172, 0.185), solid=False)

    def body(line, caps, wide):
        """Concrete between two copies of an outline of (s, z), wide metres beyond the long sides of the house."""
        near, away = ([side.at(s, out, z) for s, z in line] for out in (wide, -depth - wide))
        k, v = len(line), np.array([*near, *away])
        skin = [[i, (i + 1) % k, (i + 1) % k + k] for i in range(k)] + [[i, (i + 1) % k + k, i + k] for i in range(k)]
        faces_ = np.array(skin + [[a, c, b] for a, b, c in caps] + [[a + k, b + k, c + k] for a, b, c in caps])
        volume = np.einsum("ij,ij->i", v[faces_[:, 0]] - v.mean(0), np.cross(v[faces_[:, 1]] - v.mean(0), v[faces_[:, 2]] - v.mean(0))).sum()
        m.add(v, faces_ if volume > 0 else faces_[:, ::-1], "concrete", (0.37, 0.36, 0.335))

    if tail:
        body([(-0.8, high), (back, low), (back, low + 0.42), (-0.8, high + 0.42)], [[0, 1, 2], [0, 2, 3]], 0.7)
        start = side.length + 0.1
        body([(start, foot), (back, foot), (back, low + 0.02), (start, under(start) + 0.02)], [[0, 1, 2], [0, 2, 3]], 0.45)
    else:
        body([(-0.8, high), (back, low), (back + 2.3, foot), (back + 2.75, foot), (back + 0.28, low + 0.40), (-0.8, high + 0.34)], [[0, 1, 4], [0, 4, 5], [1, 2, 3], [1, 3, 4]], 0.7)
    for out in (-0.38, 0.38 - depth):
        for s in (0.5, side.length - 0.5):
            side.box(m, s - 0.09, s + 0.09, out - 0.09, out + 0.09, floor + 2.86, under(s) + 0.08, "painted_metal", P.STEEL)
        m.beam(side.at(0.38, out, low), side.at(side.length - 0.38, out, low), 0.18, 0.18, "painted_metal", P.STEEL)
    m.beam(side.at(-0.8, 0.7, high + 0.05), side.at(-0.8, -depth - 0.7, high + 0.05), 0.08, 0.12, "lamp", (0.80, 0.68, 0.45), solid=False)
    if m.open:
        K.paint(m, m.open.name, end.at(end.length * 0.5, 0.23, floor + 2.56), end.heading, 0.25, P.WHITE)
    return high


SANDSTONE, BRONZE = (0.43, 0.335, 0.255), (0.17, 0.115, 0.050)


def _gear(m: Mesh, face: P.Face, s: float, z: float, radius: float, out: float) -> None:
    """A round plate of dark metal with teeth, as the engineers' schools carry it, with an anvil on it."""
    turn = np.arange(0, 2 * np.pi, 2 * np.pi / 144)
    r = radius * np.where(np.arange(len(turn)) % 4 < 2, 1.0, 0.93)
    dark = (0.055, 0.060, 0.056)
    a, b = face.at(0), face.at(face.length)
    K.plate(m, a, b, Polygon(np.c_[s + r * np.cos(turn), z + r * np.sin(turn)]), out + 0.07, out, "painted_metal", dark, solid=False)
    ring = lambda k: Polygon(np.c_[s + k * radius * np.cos(turn[::3]), z + k * radius * np.sin(turn[::3])])
    K.plate(m, a, b, ring(0.86).difference(ring(0.80)), out + 0.10, out + 0.07, "painted_metal", (0.10, 0.105, 0.10), solid=False)
    anvil = np.array([(-0.5, 0.18), (-0.3, 0.02), (-0.16, -0.02), (-0.2, -0.26), (-0.34, -0.36), (0.34, -0.36), (0.2, -0.26), (0.16, -0.02), (0.36, 0.02), (0.36, 0.18)]) * radius + (s, z)
    K.plate(m, a, b, Polygon(anvil), out + 0.11, out + 0.07, "painted_metal", (0.12, 0.125, 0.12), solid=False)


def monument(m: Mesh, a, b, ground, name: str = "國立陽明交通大學") -> None:
    """The south gate, seen from the road a -> b: a column of glass, a block of sandstone with a gear before it, and the name in bronze letters that stand on posts over the hedge."""
    face = P.Face(a, b)
    z = float(np.max(ground(*np.array([face.at(s) for s in np.linspace(0, face.length, 9)]).T)))
    m.lathe(face.at(0.75, -0.75, z - 0.6), [(0.55, 0.0), (0.55, 4.0), (0.0, 4.02)], "glass", (0.10, 0.16, 0.155), segments=20)
    for h in np.arange(0.5, 4.1, 0.58):
        m.lathe(face.at(0.75, -0.75, z - 0.6), [(0.565, h - 0.03), (0.58, h - 0.03), (0.58, h + 0.03), (0.565, h + 0.03)], "painted_metal", (0.36, 0.40, 0.39), segments=20, solid=False)
    block = Polygon([(0.0, z - 0.8), (5.6, z - 0.8), (5.6, z + 0.12), (2.5, z + 2.35), (0.0, z + 2.35)])
    K.plate(m, face.at(0), face.at(5.6), block, 0.30, -0.30, "stone", SANDSTONE)
    K.plate(m, face.at(5.6), face.at(0), Polygon([(5.6 - x, h) for x, h in block.exterior.coords]), 0.30, 0.30, "stone", SANDSTONE)
    for h in (0.95, 0.12):
        face.trim(m, 0.0, 2.5 + (2.35 - h) * 3.1 / 2.23 if h < 2.35 else 2.5, 0.303, z + h, z + h + 0.012, (0.10, 0.08, 0.06), "stone")
    _gear(m, face, 1.25, z + 1.55, 0.62, 0.30)
    size, step = 0.95, (face.length - 6.6) / len(name)
    for i, letter in enumerate(name):
        s = 6.4 + step * (i + 0.5)
        foot = float(ground(*face.at(s)))
        write(m, letter, face.at(s, 0.0, z + 1.30), face.heading, size, 0.07, "gold", BRONZE, font="kai")
        for x in (s - 0.24, s + 0.24):
            m.beam(face.at(x, -0.06, foot - 0.3), face.at(x, -0.06, z + 2.0), 0.045, 0.045, "painted_metal", (0.10, 0.10, 0.10), solid=False)


def plaque(m: Mesh, a, b, ground) -> None:
    """The block of sandstone with the English name, on the other side of the lanes."""
    whole = P.Face(a, b)
    face = P.Face(whole.at(whole.length / 2 - 2.0), whole.at(whole.length / 2 + 2.0))
    z = float(np.max(ground(*np.array([face.at(s) for s in np.linspace(0, 4.0, 5)]).T)))
    face.box(m, 0.0, 4.0, -0.5, 0.0, z - 0.8, z + 1.75, "stone", SANDSTONE)
    for s in (1.33, 2.66):
        face.trim(m, s - 0.006, s + 0.006, 0.003, z, z + 1.75, (0.10, 0.08, 0.06), "stone")
    _gear(m, face, 0.72, z + 1.02, 0.52, 0.0)
    for words, h in (("NATIONAL YANG MING", 1.08), ("CHIAO TUNG UNIVERSITY", 0.72)):
        write(m, words, face.at(1.42, 0.0, z + h), face.heading, 0.24, 0.03, "gold", BRONZE, font="latin", align="left")


def name_wall(m: Mesh, line, ground, high, name: str = "國立陽明交通大學", english: str = "National Yang Ming Chiao Tung University", middle: float = 0.5, width: float = 12.6, kerb: float = 0.14) -> None:
    """A concrete wall along a curved line, read from its right-hand side. The name stands at a share of its length, over so many metres.

    high is its height over the middle of the ground, with a level top; or one height for each end, with a straight top between them.
    """
    line = K.curve(line, 1.1) if len(line) > 3 else np.asarray(line, float)
    z = np.asarray(ground(*line.T), float)
    run = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(line, axis=0).T))])
    if np.ndim(high):
        crest = np.maximum(np.interp(run, run[[0, -1]], z[[0, -1]] + high), z + 0.6)
        high = float(np.interp(middle * run[-1], run, crest - z))
    else:
        crest = np.full(len(line), max(float(z.mean()) + high, float(z.max()) + 0.6))  # level, while the lane climbs beside it
    normal = K.sideways(line)
    K.wall_along(m, line + 0.22 * normal, z - 1.0, crest, 0.44, "concrete", WALL)
    K.wall_along(m, line - kerb * normal, z - 0.5, z + 0.11, 0.32 if kerb < 0.3 else 0.16, "stone", P.GREY)

    def along(s):
        k = int(np.clip(np.searchsorted(run, s, "right") - 1, 0, len(line) - 2))
        face = P.Face(line[k], line[k + 1])
        return face, s - run[k]

    width = min(width, run[-1] * 0.83)
    size = min(high * (0.37 if english else 0.56), width / max(1, len(name)), 0.92)
    centre = run[-1] * middle
    top = float(np.interp(centre, run, crest))
    z0 = top - 0.3 - size
    for i, letter in enumerate(name):
        face, x = along(centre + (i + 0.5 - len(name) / 2) * width / len(name))
        write(m, letter, face.at(x, 0.015, z0), face.heading, size, 0.07, colour=(0.085, 0.049, 0.02), font="kai")
        K.paint(m, letter, face.at(x, 0.088, z0), face.heading, size, LETTERS, "kai")
    if english:
        # Every glyph follows the curve, even where the old straight inscription cut through the wall.
        sizes = np.array([outlines(c, "latin")[1] if c != " " else 0.32 for c in english])
        scale = min(0.46, high * 0.17 if name else 0.46, width / sizes.sum())
        for c, s in zip(english, np.cumsum(sizes) - (sizes + sizes.sum()) * 0.5):
            if c != " ":
                face, x = along(centre + s * scale)
                write(m, c, face.at(x, 0.02, z0 - scale - 0.16 if name else top - high * 0.62), face.heading, scale, 0.028, "painted_metal", LETTERS, font="latin")
    for s in np.arange(1, run[-1], 2.1):
        face, x = along(s)
        foot = float(np.interp(s, run, z))
        face.trim(m, x - 0.008, x + 0.008, 0.006, foot, float(np.interp(s, run, crest)), P.GREY)
        face.box(m, x - 0.125, x + 0.125, 0.07, 0.24, foot + 0.1, foot + 0.14, "lamp", (0.84, 0.49, 0.17), solid=False)


def hedges(wall, island, turn: np.random.Generator) -> list[dict]:
    """A low clipped hedge at the foot of the wall with the name, bushes behind it and a hedge in front of the guard house."""
    found = []
    for line, rows in ((K.curve(wall, 0.9), ((-0.8, 0.65),)), (K.curve(island, 0.9), ((-0.35, 0.85), (0.35, 0.85)))):
        side, ahead = K.sideways(line), np.gradient(line, axis=0)
        for out, high in rows:
            found += [{"species": "hedge", "x": float(x), "y": float(y), "height": high, "turn": float(np.arctan2(v, u))} for (x, y), (u, v) in zip(line + side * out, ahead)]
    line = K.curve(wall, 1.4)
    for out in (1.3, 2.7, 4.2):
        found += [{"species": "shrub", "x": float(x), "y": float(y), "height": float(turn.uniform(0.9, 1.7))} for x, y in line + K.sideways(line) * out + turn.uniform(-0.35, 0.35, line.shape)]
    return found
