"""Pavilions, memorials, clocks, the small temple and the places where works of art stand.

The works of art themselves belong to their artists. Their places on the map get plain abstract pieces of our own design.
"""

from __future__ import annotations

import numpy as np
from shapely.geometry import Polygon

from ...mesh import Mesh
from . import kit as K
from .lake import _plaque, _seats

SUNDIAL, CLOCK, ARCH = (93.9, 609.75), (44.0, 458.0), (-53.0, 461.0)
GRAVE, SHELL, RING = (-452.3, 208.4), (-427.5, 245.5), (-450.0, 167.5)
TERRACOTTA = (0.40, 0.20, 0.155)
RINGS = [(0.0, 8.0, 0, 360), (9.0, 14.2, 78, 232), (15.2, 20.4, 118, 176), (8.6, 13.2, 2, 62)]  # paving around the sundial: inner and outer radius, first and last angle


def _sector(r0: float, r1: float, a0: float, a1: float) -> Polygon:
    a = np.radians(np.linspace(a0, a1, 40))
    c = np.array(SUNDIAL)
    outer = np.c_[np.cos(a), np.sin(a)] * r1 + c
    return Polygon(outer) if r0 == 0 else Polygon(np.vstack([outer, (np.c_[np.cos(a), np.sin(a)] * r0 + c)[::-1]]))


def _sundial_paving() -> list[Polygon]:
    x, y = SUNDIAL
    return [_sector(*r) for r in RINGS] + [Polygon([(x - 1, y - 5), (x + 7, y - 13.5), (x + 14.5, y - 6.5), (x + 6, y + 2)]).difference(_sector(*RINGS[0]))]


def floors(add) -> None:
    for shape in _sundial_paving():
        add(shape)
    add(Polygon(K.rect(*GRAVE, 9.5, 8.0, 142)))
    add(Polygon(K.circle(*RING, 5.6, 24)))


def sites(m: K.Campus) -> list[dict]:
    """The sundial, the ring pavilion and the grave stand on level ground."""
    return [{"ring": m.scene(K.circle(x, y, r, 24)).tolist(), "height": float(np.median(m.at(*K.circle(x, y, r * 0.6, 16).T))), "fade": fade}
            for (x, y), r, fade in ((SUNDIAL, 15.0, 6.0), (RING, 7.6, 5.0), (GRAVE, 6.5, 4.0), (CLOCK, 5.0, 4.0))]


def sundial(m: K.Campus) -> None:
    """A sundial on a pale disc: the edge of the plate rises at the latitude of the campus and points north."""
    x, y = SUNDIAL
    for shape in _sundial_paving():
        K.carpet(m, shape, 0.05, "brick", TERRACOTTA)
    z = float(m.at(*K.circle(x, y, 4.1, 16).T).max()) + 0.10
    m.lathe((x, y, z - 0.6), [(4.45, 0), (4.45, 0.6), (4.1, 0.6)], "stone", K.GREY, segments=36, smooth=False)
    K.lid(m, K.circle(x, y, 4.12, 36), z - 0.03, "stone", (0.52, 0.57, 0.62))
    for hour in range(6, 19):  # lines of the hours on a flat dial
        a = np.arctan(np.sin(np.radians(24.79)) * np.tan(np.radians((hour - 12) * 15))) + (np.pi if hour < 6 or hour > 18 else 0) if hour not in (6, 18) else np.radians((hour - 12) * 15)
        d = np.array([np.sin(a), np.cos(a)])
        p, q = np.array([x, y]) + d * 2.7, np.array([x, y]) + d * 3.9
        m.beam((*p, z - 0.02), (*q, z - 0.02), 0.10, 0.03, "stone", K.NAVY, solid=False)
    long, thick = 4.6, 0.14
    rise = long * np.tan(np.radians(24.79))
    south = y - long / 2
    for s, flip in ((-thick, False), (thick, True)):
        ring = [(x + s, south, z - 0.03), (x + s, south + long, z - 0.03), (x + s, south + long, z + rise), (x + s, south, z + 0.05)]
        m.quad(*(ring if flip else ring[::-1]), "painted_metal", K.STEEL)
    m.quad((x - thick, south, z + 0.05), (x + thick, south, z + 0.05), (x + thick, south + long, z + rise), (x - thick, south + long, z + rise), "painted_metal", K.STEEL)
    m.quad((x + thick, south + long, z - 0.03), (x - thick, south + long, z - 0.03), (x - thick, south + long, z + rise), (x + thick, south + long, z + rise), "painted_metal", K.STEEL)


def _face(m: Mesh, x: float, y: float, z: float, heading: float, size: float) -> None:
    """The dial of a clock with twelve marks and two hands."""
    out, side = K.outward(heading), K.rightward(heading)
    c = np.array([x, y]) + out * 0.02
    place = lambda s, h: (*(c + side * s), z + h)
    ring = [place(size / 2 * np.cos(a), size / 2 * np.sin(a)) for a in np.linspace(0, 2 * np.pi, 24, endpoint=False)]
    m.add(ring, [[0, i, i + 1] for i in range(1, 23)], "plaster", (0.70, 0.69, 0.65), solid=False)
    c = c + out * 0.015
    for k in range(12):
        a = np.pi / 6 * k
        m.beam(place(size * 0.38 * np.sin(a), size * 0.38 * np.cos(a)), place(size * 0.46 * np.sin(a), size * 0.46 * np.cos(a)), 0.02, 0.05, "painted_metal", K.DARK, solid=False)
    for a, reach, w in ((np.radians(305), 0.25, 0.07), (np.radians(60), 0.36, 0.05)):  # ten past ten
        m.beam(place(0, 0), place(size * reach * np.sin(a), size * reach * np.cos(a)), 0.02, w, "painted_metal", K.DARK, solid=False)


def clock(m: K.Campus) -> None:
    """A clock with four faces on three straight white legs, on round steps in the lawn."""
    x, y = CLOCK
    z = float(m.at(*K.circle(x, y, 3.4, 16).T).max()) + 0.05
    for r, h in ((3.4, 0.16), (2.9, 0.32)):
        m.lathe((x, y, z - 1.0), [(r, 0), (r, 1.0 + h), (0.0, 1.0 + h)], "stone", K.GREY, segments=32, smooth=False)
    top = np.array([x, y, z + 7.4])
    for px, py in K.circle(x, y, 2.1, 3, 90):
        foot = np.array([px, py, z + 0.3])
        m.beam(foot, foot + (top - foot) * 0.93, 0.34, 0.26, "plaster", K.WHITE)
    m.box((x, y, z + 6.3), (1.5, 1.5, 1.5), "plaster", K.WHITE, heading=0)
    for heading in (0, 90, 180, 270):
        _face(m, *(np.array([x, y]) + K.outward(heading) * 0.75), z + 7.05, heading, 1.2)
    m.lathe((x, y, z + 7.8), [(1.15, 0), (0.0, 0.8)], "roof_metal", K.GREY, segments=4, smooth=False)
    for px, py in K.circle(x, y, 1.9, 3, 30):
        m.box((px, py, z + 0.32), (1.3, 0.4, 0.42), "stone", K.PALE, heading=float(np.degrees(np.arctan2(px - x, py - y))))


def arch(m: K.Campus) -> None:
    """A small white gate in the style of 1911: a round arch between pairs of columns, lower wings, and the old name of the garden."""
    heading = 90.0
    x, y = ARCH
    z = float(m.at(*K.rect(x, y, 7, 3, heading).T).max()) + 0.12
    K.slab(m, K.rect(x, y, 7.4, 2.4, heading + 180), z - 1.0, z, "stone", K.PALE)
    side = K.rightward(heading)
    a, b = np.array([x, y]) - side * 3.4, np.array([x, y]) + side * 3.4
    half = 3.4
    turn = np.linspace(0, np.pi, 17)
    opening = lambda c, r, spring: Polygon([(c - r, z - 0.1), (c + r, z - 0.1), *np.c_[c + r * np.cos(turn), spring + r * np.sin(turn)]])
    wall = Polygon([(half - 1.95, z), (half + 1.95, z), (half + 1.95, z + 3.75), (half - 1.95, z + 3.75)]).difference(opening(half, 0.95, z + 1.75))
    for front in (1, -1):  # both sides of the wall
        p, q = (a, b) if front > 0 else (b, a)
        K.plate(m, p, q, wall, 0.45, 0.0, "plaster", K.WHITE)
        for c in (0.75, 2 * half - 0.75):
            wing = Polygon([(c - 0.7, z), (c + 0.7, z), (c + 0.7, z + 1.95), (c - 0.7, z + 1.95)]).difference(opening(c, 0.34, z + 0.95))
            K.plate(m, p, q, wing, 0.32, 0.0, "plaster", K.WHITE)
        out = K.outward(heading) * front
        for s in (-1.75, -1.3, 1.3, 1.75):
            c = np.array([x, y]) + side * s + out * 0.62
            m.lathe((*c, z), [(0.17, 0), (0.17, 0.15), (0.13, 0.2), (0.11, 2.5), (0.16, 2.58), (0.16, 2.66)], "plaster", K.WHITE, segments=12)
        _plaque(m, *(np.array([x, y]) + out * 0.50), z + 2.92, heading if front > 0 else heading + 180, "清華園", 0.24)
    for low, high, w, d in ((2.66, 2.84, 4.3, 1.75), (3.42, 3.56, 4.4, 1.7), (3.75, 3.95, 1.2, 1.0)):
        K.slab(m, K.rect(x, y, w, d, heading + 180), z + low, z + high, "plaster", K.WHITE)
    for s in (-1.62, 1.62):
        K.slab(m, K.rect(*(np.array([x, y]) + side * s), 0.7, 1.1, heading + 180), z + 3.56, z + 4.05, "plaster", K.WHITE)
    for s in (-2.65, 2.65):
        K.slab(m, K.rect(*(np.array([x, y]) + side * s), 1.6, 0.85, heading + 180), z + 1.95, z + 2.12, "plaster", K.WHITE)


def ring_pavilion(m: K.Campus) -> None:
    """月涵亭: a white ring on thirteen piers, so that twelve openings stand between them. The ring is open towards the south."""
    x, y = RING
    z = float(m.at(*K.circle(x, y, 6.4, 24).T).max()) + 0.08
    K.slab(m, K.circle(x, y, 6.9, 40), z - 1.2, z, "stone", (0.36, 0.355, 0.34))
    first, last = -4.0, 232.0
    a = np.radians(np.linspace(first, last, 49))
    band = lambda r0, r1: Polygon(np.vstack([np.c_[x + r1 * np.cos(a), y + r1 * np.sin(a)], np.c_[x + r0 * np.cos(a), y + r0 * np.sin(a)][::-1]]))
    K.slab(m, band(4.9, 6.7), z + 2.55, z + 3.45, "plaster", K.WHITE)
    for t in np.linspace(first + 2.5, last - 2.5, 13):
        c = np.array([x, y]) + 5.8 * np.array([np.cos(np.radians(t)), np.sin(np.radians(t))])
        K.slab(m, K.rect(*c, 0.5, 1.6, 90 - t), z, z + 2.55, "plaster", K.WHITE)
    m.lathe((x, y, z), [(1.6, 0), (1.6, 0.012), (0.0, 0.012)], "stone", K.PURPLE, segments=32, smooth=False)
    p = np.array([x, y]) + 6.7 * np.array([np.cos(np.radians(-4)), np.sin(np.radians(-4))])
    m.stamp(K.bench(), [(*q, z) for q in K.circle(x, y, 3.8, 5, 20)], [90 - (20 + 72 * k) for k in range(5)])
    K.board(m, *(p + np.array([1.4, -1.0])), m.at(*(p + np.array([1.4, -1.0]))), 90, 1.0, 0.5, K.WHITE, ["月涵亭"], K.PURPLE, legs=0.5, font="kai")


def shell_pavilion(m: K.Campus) -> None:
    """梅亭: a thin white shell with a double curve. Two corners rest on the ground and two rise like wings."""
    x, y = SHELL
    heading = 60.0
    out, side = K.outward(heading), K.rightward(heading)
    z = float(m.at(x, y)) + 0.10
    K.slab(m, K.circle(x, y, 4.0, 6), z - 1.8, z, "stone", K.PALE)
    reach, wide = 5.6, 5.2
    low, high = z + 0.35, z + 5.0
    n = 13
    s, t = np.meshgrid(np.linspace(0, 1, n), np.linspace(0, 1, n), indexing="ij")
    corner = [np.array([*(np.array([x, y]) + side * wide), low]), np.array([*(np.array([x, y]) + out * reach), high]), np.array([*(np.array([x, y]) - side * wide), low]), np.array([*(np.array([x, y]) - out * reach * 0.8), high - 0.8])]
    v = sum(w[..., None] * c for w, c in zip(((1 - s) * (1 - t), s * (1 - t), s * t, (1 - s) * t), corner)).reshape(-1, 3)
    r, c = np.meshgrid(np.arange(n - 1), np.arange(n - 1), indexing="ij")
    i = (r * n + c).ravel()
    grid = np.concatenate([np.c_[i, i + n, i + n + 1], np.c_[i, i + n + 1, i + 1]])
    m.add(v + (0, 0, 0.14), grid, "plaster", K.WHITE, smooth=True)
    m.add(v, grid[:, ::-1], "plaster", K.WHITE, smooth=True)
    edge = np.concatenate([np.arange(n) * n, (n - 1) * n + np.arange(1, n), (np.arange(n - 1)[::-1]) * n + n - 1, np.arange(1, n - 1)[::-1], [0]])
    for p, q in zip(edge[:-1], edge[1:]):
        m.quad(v[p], v[q], v[q] + (0, 0, 0.14), v[p] + (0, 0, 0.14), "plaster", K.WHITE, solid=False)
    for k in (0, 2):  # blocks that hold the thrust of the shell
        K.slab(m, K.rect(*corner[k][:2], 1.3, 1.3, heading), z - 1.8, low + 0.35, "concrete", K.PALE)
    m.stamp(K.bench(), [(*(np.array([x, y]) + side * d), z) for d in (-1.6, 1.6)], heading)
    p = np.array([x, y]) + out * 3.2 + side * 3.0
    K.board(m, *p, m.at(*p), heading, 0.9, 0.45, K.WHITE, ["梅亭"], K.PURPLE, legs=0.5, font="kai")


def grave(m: K.Campus) -> None:
    """The grave of president 梅貽琦: low steps, a plain stone and a white wall behind it."""
    x, y = GRAVE
    heading = 52.0
    out = K.outward(heading)
    z = float(m.at(*K.circle(x, y, 4.5, 16).T).max()) + 0.06
    K.slab(m, K.rect(x, y, 8.6, 7.0, heading + 180), z - 1.2, z + 0.10, "stone", K.PALE)
    c = np.array([x, y]) - out * 0.8
    K.slab(m, K.rect(*c, 5.4, 4.2, heading + 180), z, z + 0.32, "stone", (0.40, 0.40, 0.385))
    K.slab(m, K.rect(*c, 3.8, 2.7, heading + 180), z + 0.32, z + 0.72, "stone", (0.30, 0.305, 0.30))
    p = c + out * (2.1 + 0.3)
    K.slab(m, K.rect(*p, 2.0, 0.3, heading + 180), z, z + 0.95, "stone", (0.12, 0.12, 0.125))
    K.paint(m, "梅貽琦校長之墓", (*(p + out * 0.16), z + 0.42), heading, 0.22, K.GOLD, "kai")
    wall = K.along([(-468.0, 205.5), (-464.0, 209.0), (-456.0, 198.0), (-462.0, 192.0)], 1.5)
    ground = m.at(*wall.T)
    K.wall_along(m, wall, ground - 0.8, ground + 1.35, 0.4, "plaster", K.WHITE)
    K.wall_along(m, wall, ground + 1.35, ground + 1.45, 0.55, "stone", K.GREY)


def cone_pavilion(m: K.Campus) -> None:
    """壬戌亭: a concrete column that opens into a round roof, on a stepped disc."""
    x, y = -182.0, 505.0
    z = float(m.at(*K.circle(x, y, 3.2, 12).T).max()) + 0.05
    for r, h in ((3.3, 0.15), (2.7, 0.3)):
        m.lathe((x, y, z - 1.2), [(r, 0), (r, 1.2 + h), (0.0, 1.2 + h)], "concrete", K.PALE, segments=32, smooth=False)
    m.lathe((x, y, z + 0.3), [(0.42, 0), (0.36, 1.3), (0.55, 1.9), (2.6, 2.75), (2.75, 2.8), (2.75, 2.98), (0.0, 2.88)], "concrete", (0.38, 0.37, 0.35), segments=36)
    K.paint(m, "壬戌亭", (x, y - 0.44, z + 1.75), 180, 0.26, K.DARK, "kai", vertical=True)
    m.lathe((x, y, z + 0.3), [(1.25, 0.34), (1.25, 0.44), (0.4, 0.44)], "concrete", K.PALE, segments=28, smooth=False)
    m.lathe((x, y, z + 0.3), [(0.75, 0), (1.05, 0.34), (1.25, 0.34)], "concrete", K.PALE, segments=28, smooth=False)


def shelters(m: K.Campus) -> None:
    """奕亭 and 靜亭: square, dark timber."""
    for x, y, name, r, heading in ((-394.0, -291.0, "奕亭", 2.6, 20.0), (-270.1, 206.5, "靜亭", 2.4, 90.0)):
        z = float(m.at(*K.circle(x, y, r + 0.4, 12).T).max()) + 0.12
        K.slab(m, K.circle(x, y, r + 0.7, 4, 90 - heading + 45), z - 1.4, z, "stone_blocks", K.PALE)
        K.pavilion(m, x, y, z, 4, r, 2.7, 4.2, heading, roof=("roof_tiles", (0.075, 0.070, 0.068)), over=1.0)
        _seats(m, x, y, z)
        p = np.array([x, y]) + K.outward(heading) * (r * 0.7071 + 0.14)
        _plaque(m, *p, z + 2.28, heading, name, 0.24)


def temple(m: K.Campus) -> None:
    """The little temple of the god of the ground: red walls and a tiled roof with raised ends."""
    x, y, heading = -367.0, -356.0, 200.0
    out, side = K.outward(heading), K.rightward(heading)
    z = float(m.at(*K.rect(x, y, 5, 6, heading).T).max()) + 0.10
    K.slab(m, K.rect(*(np.array([x, y]) + out * 0.8), 4.6, 5.6, heading + 180), z - 1.8, z, "stone_blocks", K.PALE)
    back = np.array([x, y]) - out * 0.9
    K.slab(m, K.rect(*(back - out * 0.75), 3.0, 0.2, heading + 180), z, z + 2.3, "brick", K.BRICK)
    for s in (-1.4, 1.4):
        K.slab(m, K.rect(*(back + side * s), 0.2, 1.7, heading + 180), z, z + 2.3, "brick", K.BRICK)
        K.slab(m, K.rect(*(back + side * s + out * 2.4), 0.24, 0.24, heading + 180), z, z + 2.3, "plaster", K.RED)
    K.slab(m, K.rect(*(back - out * 0.2), 1.7, 0.7, heading + 180), z, z + 0.85, "stone", (0.33, 0.05, 0.04))
    m.box((*(back - out * 0.4), z + 0.85), (1.0, 0.3, 0.9), "wood", (0.40, 0.03, 0.02), heading=heading, solid=False)
    c = back + out * 0.8
    lo, hi = z + 2.3, z + 3.3
    tiles = ("roof_tiles", (0.36, 0.085, 0.045))
    for front in (1, -1):
        a, b = c + out * front * 2.2 - side * front * 2.1, c + out * front * 2.2 + side * front * 2.1
        m.quad((*a, lo), (*b, lo), (*(c + side * front * 2.1), hi), (*(c - side * front * 2.1), hi), *tiles)
    K.lid(m, K.rect(*c, 4.2, 4.4, heading + 180), lo - 0.01, "wood", (0.20, 0.03, 0.02), up=False, solid=False)
    for s, turn in ((-1, 1), (1, -1)):
        g = [(*(c + side * s * 1.5 + out * 1.6), lo), (*(c + side * s * 1.5 - out * 1.6), lo), (*(c + side * s * 1.5), hi - 0.25)]
        m.add(g, [[0, 1, 2], [2, 1, 0]], "plaster", K.RED, solid=False)
    ridge = np.array([[*(c + side * s), hi + 0.05 + 0.35 * abs(s / 2.3) ** 3] for s in np.linspace(-2.3, 2.3, 11)])
    K.tube(m, ridge, 0.13, "roof_tiles", (0.36, 0.085, 0.045), sides=8)
    _plaque(m, *(c + out * 1.75), z + 1.9, heading, "土地公", 0.22)
    p = np.array([x, y]) + out * 2.6
    m.lathe((*p, z), [(0.10, 0), (0.14, 0.45), (0.30, 0.65), (0.32, 0.85), (0.0, 0.8)], "stone", K.GREY, segments=14)


def climbing_tower(m: K.Campus) -> None:
    """守德岩場 beside the track: a steel frame with leaning climbing panels, 15 m high and 3 m wide."""
    x, y, heading = -396.5, 328.0, 330.0
    out, side = K.outward(heading), K.rightward(heading)
    z = float(m.at(x, y))
    K.slab(m, K.rect(x, y, 6.0, 7.0, heading + 180), z - 0.8, z + 0.12, "concrete", K.CONCRETE)
    feet = [np.array([x, y]) + side * s + out * t for s in (-1.5, 0.0, 1.5) for t in (-1.6, 0.4)]
    for p in feet:
        m.box((*p, z), (0.2, 0.2, 15.0), "painted_metal", K.STEEL, heading=heading)
    for h in np.arange(3.0, 15.1, 3.0):
        for i, j in ((0, 1), (2, 3), (4, 5), (0, 2), (2, 4), (1, 3), (3, 5)):
            m.beam((*feet[i], z + h), (*feet[j], z + h), 0.12, 0.12, "painted_metal", K.STEEL, solid=False)
    turn = np.random.default_rng(11)
    tones = [(0.46, 0.44, 0.40), (0.30, 0.16, 0.10), (0.20, 0.23, 0.27)]
    for k, s0 in enumerate((-1.5, -0.5, 0.5)):
        lean = [(0.0, 0.5), (4.5, 0.65 + 0.25 * k), (9.5, 1.0 + 0.45 * k), (15.0, 0.7)]
        for (h0, t0), (h1, t1) in zip(lean[:-1], lean[1:]):
            c = np.array([x, y])
            a, b = c + side * s0, c + side * (s0 + 0.98)
            ring = [(*(a + out * t0), z + h0), (*(b + out * t0), z + h0), (*(b + out * t1), z + h1), (*(a + out * t1), z + h1)]
            m.quad(*ring, "plaster", tones[k])
            m.quad(*ring[::-1], "wood", K.PLANK)
            for _ in range(int((h1 - h0) * 3)):
                u, v = turn.uniform(0.06, 0.94), turn.uniform(0.02, 0.98)
                p = np.array([*(a + (b - a) * u + out * (t0 + (t1 - t0) * v + 0.05)), z + h0 + (h1 - h0) * v])
                m.box(p, (0.16, 0.12, 0.12), "plaster", ((0.55, 0.07, 0.05), (0.60, 0.42, 0.05), (0.05, 0.20, 0.42), (0.08, 0.32, 0.12))[turn.integers(4)], heading=heading, solid=False)


# ---------------------------------------------------------------- pieces of our own for the places where works of art stand

def _plinth(m: K.Campus, x: float, y: float, w: float, d: float, high: float, heading: float = 180.0, colour=K.GREY) -> float:
    z = float(m.at(*K.rect(x, y, w, d, heading).T).max())
    K.slab(m, K.rect(x, y, w, d, heading), z - 0.9, z + high, "stone", colour)
    return z + high


def _discs(m: K.Campus, x: float, y: float) -> None:
    """Five bronze discs that balance on one another."""
    z = _plinth(m, x, y, 1.5, 1.5, 0.75)
    for k, (r, dx) in enumerate(((0.55, 0.0), (0.42, 0.16), (0.50, -0.08), (0.32, 0.12), (0.22, -0.02))):
        m.lathe((x + dx, y, z + 0.24 * k), [(0.0, 0), (r * 0.8, 0.02), (r, 0.12), (r * 0.8, 0.22), (0.0, 0.24)], "painted_metal", (0.11, 0.075, 0.045), segments=20)


def _wave(m: K.Campus, x: float, y: float, heading: float, high: float, colour, turns: float = 0.8) -> None:
    """An upright band that twists as it rises."""
    z = _plinth(m, x, y, 2.0, 2.0, 0.35)
    rows = 24
    h = np.linspace(0, high, rows)
    a = np.radians(heading) + np.linspace(0, turns * np.pi, rows)
    w = 0.85 - 0.45 * np.linspace(0, 1, rows) ** 2
    for t, flip in ((0.07, False), (-0.07, True)):
        d, n = np.c_[np.cos(a), np.sin(a)], np.c_[-np.sin(a), np.cos(a)]
        p, q = np.array([x, y]) - d * w[:, None] + n * t, np.array([x, y]) + d * w[:, None] + n * t
        v, i = np.concatenate([np.c_[p, z + h], np.c_[q, z + h]]), np.arange(rows - 1)
        faces = np.concatenate([np.c_[i, i + rows, i + rows + 1], np.c_[i, i + rows + 1, i + 1]])
        m.add(v, faces if flip else faces[:, ::-1], "painted_metal", colour, smooth=True)


def _hoops(m: K.Campus, x: float, y: float) -> None:
    """Three red rings that lean on one another."""
    z = _plinth(m, x, y, 4.6, 2.4, 0.2)
    for dx, r, yaw in ((-1.2, 1.1, 20), (0.35, 1.45, -25), (1.55, 0.8, 40)):
        a = np.linspace(0, 2 * np.pi, 33)
        d = np.array([np.cos(np.radians(yaw)), np.sin(np.radians(yaw))])
        K.tube(m, np.c_[x + dx + d[0] * r * np.cos(a), y + d[1] * r * np.cos(a), z + r + r * np.sin(a)], 0.09, "painted_metal", (0.42, 0.045, 0.03), sides=8, solid=True)


def _sails(m: K.Campus, x: float, y: float, heading: float, high: float, colour) -> None:
    """Three leaning triangles of weathered steel."""
    z = _plinth(m, x, y, 5.0, 3.0, 0.15, heading)
    out, side = K.outward(heading), K.rightward(heading)
    for s, k, lean in ((-1.5, 0.7, -0.5), (0.0, 1.0, 0.35), (1.4, 0.55, 0.7)):
        c = np.array([x, y]) + side * s + out * lean * 0.6
        a, b = (*(c - side * 0.95 * k), z), (*(c + side * 0.95 * k), z)
        tip = (*(c + side * lean * 1.4 + out * lean), z + high * k)
        m.add([a, b, tip], [[0, 1, 2], [2, 1, 0]], "painted_metal", colour, solid=True)
        for p, q in ((a, tip), (b, tip)):
            m.beam(p, q, 0.08, 0.08, "painted_metal", colour, solid=False)


def _pebbles(m: K.Campus, x: float, y: float) -> None:
    """Two groups of round stones, pale and dark, that face each other."""
    z = _plinth(m, x, y, 4.4, 2.2, 0.45)
    for s, colour in ((-1, (0.55, 0.54, 0.51)), (1, (0.04, 0.04, 0.045))):
        for dx, dy, r, up in ((1.1, 0.0, 0.55, 0.0), (0.55, 0.45, 0.32, 0.0), (1.15, 0.05, 0.34, 0.80), (1.65, -0.35, 0.26, 0.0)):
            a = np.linspace(0, np.pi, 9)
            m.lathe((x + s * dx, y + s * dy, z + up), [(r * np.sin(t), r * 0.8 * (1 - np.cos(t))) for t in a], "stone", colour, segments=16)


def pieces(m: K.Campus) -> None:
    _discs(m, -26.0, 533.0)
    _wave(m, -104.0, 404.0, 30, 3.0, K.STEEL)
    _hoops(m, -399.0, -23.0)
    _sails(m, -599.0, -364.0, 150, 6.5, K.RUST)
    _pebbles(m, -421.0, -395.0)


def stones(m: K.Campus) -> None:
    """Boulders with the names of the gardens."""
    for x, y, words, heading in ((-331.0, 300.0, "梅園", 40.0), (-332.0, -262.0, "奕園", 60.0)):
        z = float(m.at(x, y))
        profile = [(0.0, -0.4), (0.95, -0.4), (1.05, 0.3), (0.85, 1.0), (0.45, 1.45), (0.0, 1.55)]
        m.lathe((x, y, z), profile, "stone", (0.25, 0.24, 0.22), segments=9, smooth=False)
        p = np.array([x, y]) + K.outward(heading) * 0.98
        m.box((*p, z + 0.3), (1.15, 0.12, 0.62), "stone", (0.30, 0.29, 0.27), heading=heading, solid=False)
        K.paint(m, words, (*(p + K.outward(heading) * 0.065), z + 0.42), heading, 0.42, K.RED, "kai")


def flagpoles(m: K.Campus) -> None:
    x, y = -60.0, 527.0
    z = float(m.at(x, y))
    K.slab(m, K.rect(x, y, 3.0, 3.0), z - 0.6, z + 0.3, "stone", K.PALE)
    m.lathe((x, y, z + 0.3), [(0.08, 0), (0.05, 12.0), (0.09, 12.05), (0.0, 12.2)], "painted_metal", K.STEEL, segments=10)


def build(m: K.Campus) -> None:
    for make in (sundial, clock, arch, ring_pavilion, shell_pavilion, grave, cone_pavilion, shelters, temple, climbing_tower, pieces, stones, flagpoles):
        make(m)
