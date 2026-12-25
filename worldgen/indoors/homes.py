"""What students own, and beds of another kind than the one above the desk.

The same rules as in pieces.py hold. What is put on a table has z 0 at its foot.
"""

from __future__ import annotations

import numpy as np

from .pieces import ANY, BEECH, DARK, GREY, OAK, STEEL, WHITE, piece
from .props import PALE, _ball


def _cover(p, x0: float, x1: float, z: float, phase: float) -> None:
    """A blanket on a bed along x, thrown back at the side of the pillow."""
    fold = lambda u, v: 0.028 * np.sin(5.1 * u + 2.3 * v + phase) + 0.016 * np.sin(11.0 * v - 3.0 * u + 2 * phase)
    p.skin([[(x0 + (x1 - x0) * u - 0.12 * v * u, -0.43 + 0.88 * v, z + fold(u, v) - 0.06 * (abs(v - 0.5) > 0.48)) for u in np.linspace(0, 1, 9)] for v in np.linspace(0, 1, 7)], 0.025, ANY, "carpet", 1)


@piece(2.04, 0.98, 1.95)
def bunk_bed(p):
    """Two beds of steel tube, one above the other, with a ladder at the feet."""
    frame = (0.20, 0.23, 0.25)
    for x in (-0.99, 0.99):
        for y in (-0.45, 0.45):
            p.tube((x, y, 0), (x, y, 1.92), 0.021, frame, sides=8)
        for z in (0.62, 0.80, 1.72, 1.90):
            p.tube((x, -0.45, z), (x, 0.45, z), 0.012, frame, sides=6)
    for k, z in enumerate((0.38, 1.40)):
        for y in (-0.45, 0.45):
            p.b(-0.99, 0.99, y - 0.015, y + 0.015, z - 0.03, z + 0.03, frame, "metal")
        p.b(-0.97, 0.97, -0.44, 0.44, z - 0.01, z + 0.01, BEECH, "timber")
        p.pad(-0.95, 0.95, -0.42, 0.42, z + 0.01, z + 0.12, 0.03, (0.56, 0.56, 0.53), "carpet")
        p.pad(-0.92, -0.50, -0.31, 0.31, z + 0.11, z + 0.23, 0.055, (0.62, 0.62, 0.60) if k else ANY, "carpet", 0 if k else 1)
        _cover(p, -0.36, 0.95, z + 0.172, 2.1 * k)
    for z in (1.62, 1.76):  # the rail that keeps the sleeper in
        p.tube((-0.99, 0.45, z), (0.52, 0.45, z), 0.012, frame, sides=6)
    p.tube((0.52, 0.45, 1.40), (0.52, 0.45, 1.76), 0.012, frame, sides=6)
    for x in (0.58, 0.92):
        p.tube((x, 0.468, 0.02), (x, 0.468, 1.78), 0.014, frame, sides=6)
    for z in np.arange(0.32, 1.5, 0.27):
        p.tube((0.58, 0.468, z), (0.92, 0.468, z), 0.013, frame, sides=6)


@piece(1.8, 0.05)
def fairy_lights(p):
    """A string of little lamps along a wall, hung on four nails."""
    turn = np.random.default_rng(5)
    nails = [(-0.88, 2.02), (-0.30, 2.14), (0.28, 2.04), (0.88, 2.15)]
    for (x0, z0), (x1, z1) in zip(nails[:-1], nails[1:]):
        t = np.linspace(0, 1, 9)
        way = np.c_[x0 + (x1 - x0) * t, np.zeros(9), z0 + (z1 - z0) * t - 0.16 * (1 - (2 * t - 1) ** 2)]
        p.wire(way, 0.0022, DARK, "rubber", 3)
        for q in way[:-1]:
            s = q + (turn.uniform(-0.01, 0.01), 0.008, -0.02)
            p.lathe(s[0], s[1], [(0.004, s[2] - 0.016), (0.0095, s[2] - 0.004), (0.004, s[2] + 0.012)], (0.80, 0.56, 0.24), "lamp", 5)


@piece(1.5, 1.0)
def rug(p):
    p.b(-0.75, 0.75, -0.50, 0.50, 0.001, 0.010, ANY, "carpet", 1, sides="xXyYZ")
    for y in (-0.42, 0.42):  # a stripe near both ends
        p.b(-0.75, 0.75, y - 0.025, y + 0.025, 0.010, 0.0115, (0.52, 0.49, 0.42), "carpet", sides="Z")


@piece(0.30, 0.28)
def electric_pot(p):
    """The steamer that stands in every kitchen of Taiwan."""
    p.lathe(0, 0, [(0.10, 0.0), (0.112, 0.012), (0.118, 0.03), (0.122, 0.12), (0.120, 0.150)], ANY, "gloss", 20, 1)
    p.lathe(0, 0, [(0.124, 0.146), (0.126, 0.152), (0.118, 0.158), (0.085, 0.172), (0.0, 0.180)], STEEL, "metal", 20)
    p.lathe(0, 0, [(0.008, 0.178), (0.018, 0.190), (0.019, 0.200), (0.0, 0.206)], DARK, "rubber", 10)
    for s in (-1, 1):
        p.wire([(s * 0.118, -0.03, 0.115), (s * 0.148, -0.025, 0.120), (s * 0.148, 0.025, 0.120), (s * 0.118, 0.03, 0.115)], 0.007, DARK, "rubber", 5)
    p.pad(-0.025, 0.025, 0.112, 0.128, 0.03, 0.085, 0.005, PALE, "gloss")
    p.b(-0.010, 0.010, 0.128, 0.137, 0.035, 0.052, DARK, "rubber")


@piece(0.26, 0.30)
def helmet(p):
    """For the scooter: everybody has one."""
    _ball(p, 0, 0, 0.105, (0.118, 0.142, 0.125), ANY, "gloss", 1, 16, 8)
    p.lathe(0, 0, [(0.105, 0.0), (0.120, 0.010), (0.122, 0.055), (0.117, 0.075)], DARK, "rubber", 16)
    a = np.radians(np.linspace(28, 152, 9))
    p.skin([[(0.128 * np.cos(t), 0.150 * np.sin(t) + 0.012 * k, z) for t in a] for k, z in enumerate((0.055, 0.095, 0.135))], 0.0, (0.05, 0.06, 0.07), "gloss")


@piece(0.80, 0.21)
def skateboard(p):
    a = np.linspace(-np.pi / 2, np.pi / 2, 7)
    ring = [(0.30 + 0.10 * np.cos(t), 0.10 * np.sin(t)) for t in a] + [(-0.30 - 0.10 * np.cos(t), -0.10 * np.sin(t)) for t in a]
    p.plate(ring, 0.085, 0.092, ANY, "timber", 1)
    p.plate(ring, 0.092, 0.095, DARK, "rubber")
    for x in (-0.22, 0.22):
        p.tube((x, -0.085, 0.032), (x, 0.085, 0.032), 0.006, STEEL)
        p.b(x - 0.03, x + 0.03, -0.03, 0.03, 0.035, 0.085, STEEL, "metal", sides="xXyY")
        for y in (-0.085, 0.085):
            p.tube((x, y - 0.016, 0.028), (x, y + 0.016, 0.028), 0.028, (0.60, 0.56, 0.44), "gloss", 10)


@piece(0.52, 0.14)
def rackets(p):
    """Two for badminton, leaning on a wall, and the tube with the shuttlecocks."""
    for x, turn, c in ((-0.13, -0.10, ANY), (0.12, 0.14, (0.10, 0.12, 0.16))):
        at = lambda s, w=0.0: np.array([x + turn * s + w, 0.045 - 0.11 * s / 0.68, s])
        p.tube(at(0.0), at(0.10), 0.013, (0.62, 0.60, 0.55), "rubber", 7)
        p.tube(at(0.10), at(0.42), 0.004, c, "metal", 5, 1 if c is ANY else 0)
        ring = [at(0.545 + 0.125 * np.cos(t), 0.095 * np.sin(t)) for t in np.linspace(np.pi, 3 * np.pi, 19)]
        p.wire(ring, 0.005, c, "metal", 4, 1 if c is ANY else 0)
        for w in np.linspace(-0.075, 0.075, 7):
            h = 0.125 * np.sqrt(1 - (w / 0.095) ** 2)
            p.tube(at(0.545 - h, w), at(0.545 + h, w), 0.0009, PALE, "gloss", 3)
        for s in np.linspace(-0.10, 0.10, 8):
            w = 0.095 * np.sqrt(1 - (s / 0.125) ** 2)
            p.tube(at(0.545 + s, -w), at(0.545 + s, w), 0.0009, PALE, "gloss", 3)
    p.round(0.0, 0.03, 0, 0.36, 0.033, (0.10, 0.24, 0.16), "gloss", sides=12)
    p.round(0.0, 0.03, 0.36, 0.375, 0.035, PALE, "gloss", sides=12)


@piece(0.40, 0.27)
def water_box(p):
    """Bottles by the dozen, in foil that somebody has torn open."""
    for i in range(4):
        for j in range(3):
            if (i, j) in ((3, 2), (3, 1)):
                continue
            x, y = -0.135 + 0.09 * i, -0.085 + 0.085 * j
            p.lathe(x, y, [(0.036, 0.0), (0.039, 0.02), (0.036, 0.09), (0.039, 0.15), (0.030, 0.185), (0.014, 0.205)], (0.36, 0.46, 0.50), "gloss", 8)
            p.round(x, y, 0.205, 0.222, 0.016, (0.55, 0.57, 0.60), "gloss", sides=8)
    p.b(-0.18, 0.18, -0.128, 0.128, 0.07, 0.145, (0.22, 0.42, 0.52), "gloss", sides="xXyY")


@piece(0.17, 0.17)
def yoga_mat(p):
    """Rolled up and stood in a corner."""
    p.round(0, 0, 0, 0.61, 0.075, ANY, "rubber", 1, 16)
    for r in (0.052, 0.030):
        p.round(0, 0, 0.6101, 0.6105, r, (0.10, 0.10, 0.11), "rubber", sides=14)
        p.round(0, 0, 0.6106, 0.6110, r - 0.008, ANY, "rubber", 1, 14)
    for z in (0.12, 0.47):
        p.round(0, 0, z, z + 0.03, 0.0765, DARK, "cloth", sides=16, top=False)


@piece(1.32, 0.34, 0.78)
def keyboard(p):
    """An electric piano on a crossed stand."""
    for x in (-0.40, 0.40):
        p.tube((x, -0.17, 0.01), (x, 0.17, 0.70), 0.012, DARK, "metal", 6)
        p.tube((x + 0.03, 0.17, 0.01), (x + 0.03, -0.17, 0.70), 0.012, DARK, "metal", 6)
        p.tube((x - 0.12, 0.17, 0.70), (x + 0.12, 0.17, 0.70), 0.012, DARK, "metal", 6)
    p.pad(-0.65, 0.65, -0.15, 0.15, 0.71, 0.79, 0.012, DARK, "gloss")
    p.b(-0.60, 0.60, -0.145, -0.005, 0.79, 0.799, (0.68, 0.68, 0.65), "gloss", sides="yZ")
    for k in range(52):
        x = -0.60 + 1.20 * (k + 1) / 52
        if k < 51:
            p.b(x - 0.0008, x + 0.0008, -0.145, -0.005, 0.799, 0.7995, DARK, "rubber", sides="Z")
        if k % 7 not in (2, 6) and k < 51:
            p.b(x - 0.0065, x + 0.0065, -0.095, -0.005, 0.799, 0.809, DARK, "gloss", sides="xXyZ")
    p.b(-0.12, 0.12, 0.05, 0.11, 0.79, 0.791, (0.05, 0.10, 0.14), "gloss", sides="Z")
    for x in (-0.45, -0.38, -0.31, 0.31, 0.38, 0.45):
        p.round(x, 0.08, 0.79, 0.800, 0.012, GREY, "rubber", sides=8)


@piece(1.0, 0.42, 1.55)
def clothes_rail(p):
    """No wardrobe is large enough."""
    for x in (-0.48, 0.48):
        p.tube((x, 0, 0.06), (x, 0, 1.52), 0.012, STEEL, sides=6)
        p.tube((x, -0.19, 0.05), (x, 0.19, 0.05), 0.012, STEEL, sides=6)
        for y in (-0.18, 0.18):
            p.round(x, y, 0, 0.045, 0.02, DARK, "rubber", sides=8)
    p.tube((-0.48, 0, 1.52), (0.48, 0, 1.52), 0.012, STEEL, sides=6)
    p.b(-0.47, 0.47, -0.16, 0.16, 0.16, 0.175, STEEL, "metal")
    turn = np.random.default_rng(23)
    colours = [ANY, (0.06, 0.08, 0.14), (0.44, 0.42, 0.38), (0.24, 0.06, 0.06), ANY, (0.12, 0.13, 0.13), (0.30, 0.24, 0.15), (0.10, 0.18, 0.24), (0.50, 0.48, 0.44), ANY]
    x = -0.40
    for c in colours:
        long, thick, wide = turn.uniform(0.55, 0.88), turn.uniform(0.035, 0.06), turn.uniform(0.17, 0.20)
        rows = []
        for s, w, t in ((0.0, 0.30, 0.3), (0.05, 0.75, 0.6), (0.14, 1.0, 0.8), (0.6, 0.93, 1.0), (1.0, 1.02, 1.15)):
            a = np.linspace(0, 2 * np.pi, 12, endpoint=False)
            rows.append([(x + thick / 2 * t * np.cos(q) * (1 + 0.25 * np.sin(5 * q + long * 9)), wide * w * np.sin(q), 1.45 - long * s) for q in a])
        p.skin(rows[::-1], 0.0, c, "cloth", 1 if c is ANY else 0, closed=True)
        p.wire([(x, 0, 1.45), (x, 0, 1.50), (x, 0.012, 1.535)], 0.002, STEEL, "metal", 3)
        x += thick + turn.uniform(0.015, 0.05)
    for x, c in ((-0.26, (0.55, 0.53, 0.50)), (0.05, (0.08, 0.08, 0.09)), (0.30, (0.30, 0.10, 0.08))):
        for d in (-0.05, 0.05):
            p.pad(x + d - 0.04, x + d + 0.04, -0.13, 0.13, 0.176, 0.25, 0.03, c, "cloth")


@piece(0.48, 0.46, 0.85)
def small_fridge(p):
    p.pad(-0.24, 0.24, -0.23, 0.19, 0.02, 0.85, 0.015, ANY, "gloss", 1)
    p.pad(-0.24, 0.24, 0.195, 0.23, 0.03, 0.845, 0.012, ANY, "gloss", 1)
    p.b(-0.215, -0.20, 0.23, 0.245, 0.50, 0.78, STEEL, "metal")
    for x, z, k in ((0.02, 0.66, 0), (0.10, 0.44, 1)):  # notes under magnets
        p.b(x - 0.045, x + 0.045, 0.230, 0.231, z - 0.055, z + 0.055, ((0.68, 0.60, 0.25), (0.62, 0.62, 0.58))[k], "paint", sides="Y")
        p.round(x, 0.232, z + 0.04, z + 0.055, 0.010, (0.40, 0.06, 0.05), "gloss", sides=8)


@piece(0.9, 0.45, 0.75)
def shelf_cubes(p):
    """Six open boxes, some with a drawer of cloth."""
    p.b(-0.45, 0.45, -0.20, 0.20, 0.0, 0.03, WHITE, "timber")
    for z in (0.375, 0.72):
        p.b(-0.45, 0.45, -0.20, 0.20, z, z + 0.03, WHITE, "timber")
    for x in (-0.45, -0.15, 0.135, 0.42):
        p.b(x, x + 0.03, -0.20, 0.20, 0.03, 0.72, WHITE, "timber", sides="xXyY")
    p.b(-0.45, 0.45, -0.205, -0.20, 0, 0.75, OAK, "timber", sides="Y")
    for x, z, c in ((-0.27, 0.03, ANY), (0.018, 0.405, ANY), (0.302, 0.03, (0.24, 0.22, 0.19))):
        p.pad(x - 0.125, x + 0.125, -0.18, 0.185, z + 0.004, z + 0.27, 0.012, c, "cloth", 1 if c is ANY else 0)
        p.b(x - 0.035, x + 0.035, 0.185, 0.188, z + 0.17, z + 0.19, DARK, "rubber", sides="Y")
    for k, x in enumerate(np.arange(-0.385, -0.17, 0.034)):
        p.b(x, x + 0.028, -0.16, 0.06, 0.405, 0.405 + 0.21 + 0.03 * (k * 7 % 3), ((0.30, 0.07, 0.05), (0.08, 0.16, 0.28), (0.52, 0.47, 0.36), (0.10, 0.22, 0.15))[k % 4], "paint", sides="xXyYZ")
    _ball(p, 0.30, 0.02, 0.50, 0.09, (0.50, 0.28, 0.08), "rubber", sides=10)
    p.lathe(0.02, 0.0, [(0.06, 0.03), (0.075, 0.08), (0.05, 0.18), (0.055, 0.20)], (0.18, 0.30, 0.32), "gloss", 12)
