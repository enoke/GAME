"""What stands around the running track (操場): terraces of concrete steps, goals, the red floors for ball games, masts with lamps and the small stage.

compose/walks.py lays the track itself. Everything was measured in an aerial photograph, in metres from the north-eastern corner of
the lawn: s along it to the south, w across it to the west.
"""

from __future__ import annotations

import numpy as np
from shapely.geometry import Polygon
from shapely.ops import unary_union

from ...mesh import Mesh
from ..nthu import grounds as G
from ..nthu import kit as K
from . import parts as P

RED, GREEN = (0.205, 0.050, 0.032), (0.060, 0.170, 0.130)
SEAT, FOOT = (0.40, 0.39, 0.36), (0.105, 0.103, 0.092)  # the front of every step is scrubbed by those who sit there, moss and dust stay behind it
LONG, WIDE = 100.9, 70.6  # the lawn
# The lowest step of the terraces, around the southern bend and then behind the far straight. Between them stairs come down from the courts.
BEND = [(132.7, -15.1), (135.6, -11.6), (138.2, -0.6), (141.1, 10.6), (144.1, 20.3), (146.0, 31.5), (146.0, 39.5), (145.0, 47.6), (141.5, 57.2), (136.9, 65.3), (131.7, 71.0), (126.0, 76.2)]
FAR = [(114.4, 83.0), (107.3, 87.8), (99.2, 92.9), (91.1, 97.7), (79.7, 101.9), (66.7, 103.2), (44.9, 103.2), (32.5, 103.2), (24.4, 102.5), (18.5, 100.3), (14.0, 96.8), (11.4, 94.2)]
NEAR = [(86.0, -21.2), (129.0, -21.2)]  # beside the stand
TERRACES = ((BEND, 7, 0.85, 0.50), (FAR, 4, 1.0, 0.42), (NEAR, 3, 1.1, 0.40))  # line with the steps on its left, how many, depth and height of one
WALK = 1.3  # behind the last step
STAIRS = (119.8, 79.8, 124.0, 86.2, 8.5)  # foot, top, width
STRIP, SPRINT = (-29.3, -19.9, 132.7, -10.9), (-26.7, -10.3, 130.0, -0.6)  # the green floor before the stand, the red straight that runs on at both ends
JUMP, SAND, YARD = (19.2, 85.5, 82.6, 89.2), (82.6, 84.2, 92.0, 91.6), (43.9, 88.7, 59.5, 103.2)
STAGE = (45.2, 100.6, 55.6, 111.8)
BALL = ((112.1, 35.5, 20.3, 40.2), (-10.1, 34.4, 18.9, 38.0))  # floors for handball on the red ends: middle and size
MASTS = ((0.8, -22.6), (98.0, -22.6), (0.8, 110.5), (98.0, 110.5))


class Field:
    def __init__(self, lawn: Polygon, z: float):
        p = np.asarray(lawn.exterior.coords)[:-1, :2]
        self.corner, south = p[np.argmax(p.sum(1))], p[np.argmax(p[:, 0] - p[:, 1])]
        self.along = (south - self.corner) / np.linalg.norm(south - self.corner)
        self.across, self.z = np.array([self.along[1], -self.along[0]]), z
        self.heading = float(np.degrees(np.arctan2(*self.along)))  # to the south

    def at(self, s, w) -> np.ndarray:
        return self.corner + np.multiply.outer(np.asarray(s, float), self.along) + np.multiply.outer(np.asarray(w, float), self.across)

    def line(self, points) -> np.ndarray:
        """Points of a list with the corners between them rounded off."""
        p = np.asarray(points, float)
        for _ in range(2 if len(p) > 2 else 0):
            p = np.concatenate([p[:1], np.stack([0.75 * p[:-1] + 0.25 * p[1:], 0.25 * p[:-1] + 0.75 * p[1:]], 1).reshape(-1, 2), p[-1:]])
        return self.at(*p.T)

    def rect(self, s0: float, w0: float, s1: float, w1: float) -> Polygon:
        return Polygon([self.at(s0, w0), self.at(s1, w0), self.at(s1, w1), self.at(s0, w1)])


def _band(line: np.ndarray, near: float, far: float) -> Polygon:
    left = K.sideways(line)
    return Polygon(np.concatenate([line + left * near, (line + left * far)[::-1]])).buffer(0)


def _apron(field: Field) -> Polygon:
    """The level ground inside the terraces."""
    ring = np.concatenate([field.line(BEND), field.line(FAR), field.at([-3.0], [89.0])])
    return unary_union([Polygon(ring).buffer(0), field.rect(-30.0, -20.6, 133.0, 0.0)])


def floors(lawn: Polygon) -> list[Polygon]:
    """Where nothing grows."""
    field = Field(lawn, 0.0)
    return [field.rect(*r) for r in (STRIP, SPRINT, JUMP, SAND, YARD, STAGE)] + [_band(field.line(line), -0.2, rows * deep + WALK) for line, rows, deep, _ in TERRACES]


def site(track: Polygon, lawn: Polygon, z: float) -> tuple[list[dict], list[dict]]:
    """The level ground, and then the banks below the terraces, which the courts beside them must not fill again."""
    field, banks = Field(lawn, z), []
    ring = lambda shape: np.asarray(shape.exterior.coords)[:, :2].tolist()
    for points, rows, deep, rise in TERRACES:
        line = field.line(points)
        banks.append({"ring": ring(_band(line, rows * deep, rows * deep + WALK + 0.6)), "height": z + rows * rise - 0.12, "fade": 3.0})
        banks += [{"ring": ring(_band(line, k * deep, (k + 1) * deep)), "height": z + 0.9 * k * rise - 0.1, "fade": 0.0} for k in reversed(range(rows))]
    level = unary_union([track.buffer(2.0), _apron(field).buffer(0.3)])
    return [{"ring": ring(level), "height": z, "fade": 8.0}], banks


def build(m: Mesh, track: Polygon, lawn: Polygon, z: float, ground) -> None:
    field = Field(lawn, z)
    for points, rows, deep, rise in TERRACES:
        _terrace(m, field.line(points), z, rows, deep, rise)
    _floors(m, field, track)
    south, west = field.heading, field.heading + 90.0
    for s, w, turn, wide, high in ((0.6, WIDE / 2, south, 7.32, 2.44), (LONG - 0.6, WIDE / 2, south + 180, 7.32, 2.44), *((s, w + e * long / 2, west + 90 * (e + 1), 3.0, 2.0) for s, w, _, long in BALL for e in (-1, 1))):
        G._goal(m, *field.at(s, w), z + 0.03, turn, wide, high, 1.6 if wide > 5 else 1.0)
    for s, w in MASTS:
        _mast(m, field, s, w, ground)
    _cage(m, field)
    _stage(m, field)
    for s in (23.4, 76.0):  # flags beside the stand
        x, y = field.at(s, -21.6)
        for k in range(3):
            K.slab(m, K.rect(x, y, 3.2 - 0.6 * k, 3.2 - 0.6 * k, field.heading), z - 0.4, z + 0.16 * (k + 1), "brick", (0.21, 0.065, 0.040))
        m.lathe((x, y, z + 0.4), [(0.055, 0.0), (0.03, 11.0), (0.06, 11.05), (0.0, 11.15)], "painted_metal", (0.62, 0.62, 0.61), segments=8, smooth=True)
    _stairs(m, field, ground)
    line = field.line(BEND)
    edge = line + K.sideways(line) * (7 * 0.85 + WALK + 0.1)
    G.fence_along(m, K.along(edge, 3.0), ground, 3.0)


def _terrace(m: Mesh, line: np.ndarray, z: float, rows: int, deep: float, rise: float) -> None:
    flat = lambda height: np.full(len(line), height)
    for k in range(rows):
        top, near = z + rise * (k + 1), k * deep
        K.ribbon(m, line, np.array([flat(top), flat(top - rise - (0.6 if k == 0 else 0.04))]), near, near, "concrete", SEAT)
        K.ribbon(m, line, top, near + 0.42, near, "concrete", SEAT)
        K.ribbon(m, line, top - 0.02, near + deep + WALK * (k == rows - 1), near + 0.42, "concrete", FOOT)
    back, high = rows * deep + WALK, z + rows * rise - 0.02
    K.ribbon(m, line, np.array([flat(high - 1.4), flat(high)]), back, back, "concrete", SEAT)
    left = K.sideways(line)
    for end, inward in ((0, 1), (-1, -2)):  # closed at both ends
        way = line[inward] - line[end]
        way *= 0.2 / np.linalg.norm(way)
        for k in range(rows):
            a, b = line[end] + left[end] * k * deep, line[end] + left[end] * ((k + 1) * deep + WALK * (k == rows - 1))
            K.slab(m, np.array([a, b, b + way, a + way]), z - 0.6, z + rise * (k + 1) + 0.004, "concrete", SEAT)


def _stairs(m: Mesh, field: Field, ground) -> None:
    """From the courts down to the track. A ramp hidden in the steps carries the feet, as in kit.stairs."""
    foot, top = field.at(*STAIRS[:2]), field.at(*STAIRS[2:4])
    deep = float(np.linalg.norm(foot - top))
    down = (foot - top) / deep
    heading, high = float(np.degrees(np.arctan2(*down))), float(ground(*(top - down * 1.5)))
    count = max(1, round((high - field.z) / 0.16))
    tread, rise = deep / count, (high - field.z) / count
    for k in range(count):
        K.slab(m, K.rect(*(top + down * tread * (k + 0.5)), STAIRS[4], tread, heading + 180), field.z - 0.6, high - rise * (k + 1) + 0.02, "concrete", FOOT, solid=False)
    K.slab(m, K.rect(*(top - down * 0.8), STAIRS[4], 1.6, heading + 180), field.z - 0.6, high + 0.02, "concrete", FOOT)
    K.wall_along(m, np.array([top, foot]), field.z - 0.6, np.array([high - 0.01, field.z - 0.01]), STAIRS[4] - 0.02, "concrete", FOOT)


def _floors(m: Mesh, field: Field, track: Polygon) -> None:
    z, stripe = field.z, lambda points, wide=0.07: K.ribbon(m, field.at(*np.asarray(points, float).T), z + 0.075, wide / 2, -wide / 2, "plaster", G.LINE, solid=False)
    K.lid(m, field.rect(*STRIP), z + 0.05, "concrete", GREEN)
    K.lid(m, field.rect(*SPRINT).difference(track.buffer(-0.05)), z + 0.05, "concrete", RED)
    s0, w0, s1, w1 = SPRINT
    for w in np.linspace(w0, w1, 9):
        for a, b in ((s0, s0 + 26.0), (s1 - 28.0, s1)):
            stripe([(a, w), (b, w)], 0.05)
    K.lid(m, field.rect(*JUMP), z + 0.05, "concrete", tuple(0.72 * c for c in RED))
    for w in np.linspace(JUMP[1], JUMP[3], 4):
        stripe([(JUMP[0], w), (JUMP[2], w)], 0.05)
    K.slab(m, field.rect(*SAND), z - 0.3, z + 0.12, "concrete", (0.52, 0.52, 0.50))  # a white cover lies on the sand
    K.lid(m, field.rect(*YARD), z + 0.05, "concrete", (0.23, 0.215, 0.195))
    for s, w, wide, long in BALL:
        court = G.Court(m, *field.at(s, w), 90.0 - field.heading, z + 0.05)  # its first axis runs to the south
        court.box(-wide / 2, -long / 2, wide / 2, long / 2, 0.08)
        court.line([(-wide / 2, 0), (wide / 2, 0)], 0.08)
        court.round(0, 0, 3.0, 0, 360)
        for end in (-1, 1):
            for post in (-1, 1):
                a = np.radians(np.linspace(0, 90, 12))
                court.line(np.c_[post * (1.5 + 6.0 * np.sin(a)), end * (long / 2 - 6.0 * np.cos(a))], 0.08)
            court.line([(-1.5, end * (long / 2 - 6.0)), (1.5, end * (long / 2 - 6.0))], 0.08)


def _mast(m: Mesh, field: Field, s: float, w: float, ground) -> None:
    """Steel, 18 m high, with two rows of floodlights that look at the lawn."""
    x, y = field.at(s, w)
    foot, aim = float(ground(x, y)), field.at(LONG / 2, WIDE / 2) - (x, y)
    heading = float(np.degrees(np.arctan2(*aim)))
    out, side = K.outward(heading), K.rightward(heading)
    m.lathe((x, y, foot - 0.5), [(0.30, 0.0), (0.30, 1.0), (0.21, 1.05), (0.11, 18.6)], "painted_metal", P.STEEL, segments=10, smooth=True)
    for up in (16.6, 17.9):
        m.box((x, y, foot + up), (3.4, 0.09, 0.09), "painted_metal", P.STEEL, heading=heading, solid=False)
        for k in (-1.5, -0.5, 0.5, 1.5):
            p = np.array([x, y]) + side * k + out * 0.22
            m.lathe((*p, foot + up - 0.12), [(0.0, 0.0), (0.27, 0.05), (0.27, 0.12), (0.10, 0.42), (0.0, 0.44)], "painted_metal", (0.50, 0.50, 0.49), segments=10, smooth=True)
    for h in np.arange(3.0, 16.0, 0.45):  # rungs
        m.box((x + side[0] * 0.24, y + side[1] * 0.24, foot + h), (0.24, 0.03, 0.03), "painted_metal", P.STEEL, heading=heading, solid=False)


def _cage(m: Mesh, field: Field) -> None:
    """Nets on tall poles keep hammer and discus from flying among the runners."""
    middle, z = field.at(-8.2, 58.8), field.z
    turn = np.radians(np.linspace(55, 305, 8) + 120.0 - field.heading)  # open towards the lawn
    spots = middle + 3.9 * np.c_[np.cos(turn), np.sin(turn)]
    for p in spots:
        m.lathe((*p, z), [(0.07, 0.0), (0.05, 7.2), (0.0, 7.22)], "painted_metal", (0.60, 0.60, 0.59), segments=6)
    for a, b in zip(spots[:-1], spots[1:]):
        G.net(m, a, b, z + 0.1, z + 0.1, 5.6, (0.03, 0.03, 0.032), upright=True)
    K.lid(m, Polygon(middle + 1.07 * np.c_[np.cos(a := np.linspace(0, 2 * np.pi, 25)[:-1]), np.sin(a)]), z + 0.052, "concrete", (0.30, 0.29, 0.27))


def _stage(m: Mesh, field: Field) -> None:
    """A block of white concrete behind the long jump, with a low platform before it and a green edge around its roof."""
    z, (s0, w0, s1, w1) = field.z, STAGE
    K.slab(m, field.rect(s0 - 0.4, w0 - 3.6, s1 + 0.4, w0), z - 0.5, z + 0.75, "concrete", (0.36, 0.35, 0.33))
    K.slab(m, field.rect(s0 - 0.4, w0 - 4.0, s1 + 0.4, w0 - 3.6), z - 0.5, z + 0.38, "concrete", (0.36, 0.35, 0.33))
    K.slab(m, field.rect(s0, w0, s1, w1), z - 0.8, z + 5.0, "plaster", (0.52, 0.52, 0.50))
    K.slab(m, field.rect(s0 - 0.35, w0 - 0.5, s1 + 0.35, w1 + 0.35), z + 5.0, z + 5.35, "concrete", (0.075, 0.18, 0.135))
    K.slab(m, field.rect(s0 + 1.6, w0 + 2.2, s1 - 1.6, w1 - 2.6), z + 5.35, z + 6.1, "plaster", (0.52, 0.52, 0.50))
