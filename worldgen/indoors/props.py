"""What makes one room differ from the next: fittings of walls and ceilings, apparatus, and the things of the people who use it.

The same rules as in pieces.py hold. What hangs on a wall has it at -y and stands at its own height; what hangs from a
ceiling has z 0 there; what is put on a table has z 0 at its foot.
"""

from __future__ import annotations

import numpy as np

from .pieces import ANY, BEECH, BLUE, DARK, GREEN, GREY, OAK, ORANGE, PLY, RED, STEEL, WALNUT, WHITE, YELLOW, piece

BRASS, PALE, GLASS = (0.44, 0.27, 0.07), (0.66, 0.66, 0.64), (0.30, 0.36, 0.36)


def _ball(p, x, y, z, r, colour, material="gloss", tint: float = 0.0, sides: int = 12, rows: int = 7) -> None:
    """r may be three half axes."""
    rx, ry, rz = (r, r, r) if np.isscalar(r) else r
    a, b = np.linspace(0, 2 * np.pi, sides, endpoint=False), np.linspace(-np.pi / 2 + 0.05, np.pi / 2 - 0.05, rows)
    p.skin([[(x + rx * np.cos(h) * np.cos(t), y + ry * np.cos(h) * np.sin(t), z + rz * np.sin(h)) for t in a] for h in b], 0.0, colour, material, tint, closed=True)


# ---------------------------------------------------------------- walls

@piece(0.13, 0.02)
def switch(p):
    p.pad(-0.06, 0.06, -0.01, 0.0, 1.14, 1.26, 0.004, PALE, "gloss")
    for x in (-0.028, 0.028):
        p.slope(x - 0.022, x + 0.022, 0.0005, 1.165, 0.0045, 1.235, 0.003, (0.70, 0.70, 0.68), "gloss")


@piece(0.13, 0.02)
def socket(p):
    p.pad(-0.06, 0.06, -0.01, 0.0, 0.26, 0.34, 0.004, PALE, "gloss")
    for x in (-0.03, 0.03):
        for d in (-0.008, 0.008):
            p.b(x + d - 0.0015, x + d + 0.0015, 0.0, 0.001, 0.29, 0.31, DARK, "rubber", sides="Y")


@piece(0.32, 0.05)
def clock(p):
    p.pad(-0.16, 0.16, -0.025, 0.015, 2.22, 2.54, 0.012, DARK, "gloss")
    p.front(-0.148, 0.148, 0.0158, 2.232, 2.528, "clock", 0)


def _exit(p, k: int) -> None:
    p.pad(-0.21, 0.21, -0.03, 0.02, 2.24, 2.44, 0.006, (0.30, 0.31, 0.31), "metal")
    p.front(-0.20, 0.20, 0.0208, 2.2525, 2.4275, "exit", k, "screen")


@piece(0.42, 0.06)
def exit_sign(p):
    _exit(p, 0)


@piece(0.42, 0.06)
def exit_left(p):
    _exit(p, 1)


@piece(0.42, 0.06)
def exit_right(p):
    _exit(p, 2)


@piece(0.34, 0.12)
def emergency_light(p):
    """Two lamps on a battery that wait for the night without current."""
    p.pad(-0.15, 0.15, -0.06, 0.0, 2.24, 2.36, 0.01, PALE, "gloss")
    for x in (-0.09, 0.09):
        p.tube((x, -0.02, 2.40), (x, 0.045, 2.385), 0.045, PALE, "gloss", 12)
        p.tube((x, 0.0452, 2.385), (x, 0.047, 2.3846), 0.038, (0.45, 0.45, 0.42), "gloss", 12)
    p.quad((0.012, 0.001, 2.27), (0.0, 0.001, 2.27), (0.0, 0.001, 2.282), (0.012, 0.001, 2.282), (0.55, 0.05, 0.03), "lamp")


@piece(0.24, 0.12)
def alarm(p):
    """Bell, lamp and button for a fire."""
    p.pad(-0.10, 0.10, -0.06, 0.0, 1.95, 2.17, 0.01, RED, "gloss")
    p.tube((0, 0.0, 2.05), (0, 0.045, 2.05), 0.075, (0.42, 0.05, 0.04), "gloss", 16)
    p.pad(-0.06, 0.06, -0.06, -0.01, 1.24, 1.36, 0.008, RED, "gloss")
    p.tube((0, -0.012, 1.30), (0, 0.0, 1.30), 0.028, WHITE, "gloss", 12)


@piece(0.28, 0.20)
def speaker(p):
    p.pad(-0.13, 0.13, -0.10, 0.08, 2.18, 2.52, 0.012, (0.05, 0.05, 0.052), "gloss")
    p.quad((0.115, 0.0805, 2.20), (-0.115, 0.0805, 2.20), (-0.115, 0.0805, 2.50), (0.115, 0.0805, 2.50), (0.022, 0.022, 0.023), "carpet")
    p.b(-0.02, 0.02, -0.105, -0.09, 2.10, 2.30, GREY, "metal")


@piece(0.52, 0.02)
def poster(p):
    """Stuck to the wall with tape."""
    p.front(-0.25, 0.25, 0.0, 1.22, 1.914, "poster")
    for x in (-0.24, 0.24):
        for z in (1.225, 1.909):
            p.b(x - 0.022, x + 0.022, 0.0, 0.001, z - 0.008, z + 0.008, (0.50, 0.52, 0.42), "gloss", sides="Y")


@piece(0.66, 0.04)
def framed_poster(p):
    p.b(-0.33, 0.33, -0.02, -0.005, 1.10, 2.0, DARK, "metal", sides="xXzZ")
    p.front(-0.312, 0.312, -0.004, 1.118, 1.982, "poster", how="gloss")
    for x0, x1, z0, z1 in ((-0.33, -0.312, 1.10, 2.0), (0.312, 0.33, 1.10, 2.0), (-0.312, 0.312, 1.10, 1.118), (-0.312, 0.312, 1.982, 2.0)):
        p.b(x0, x1, -0.01, 0.008, z0, z1, STEEL, "metal", sides="xXYzZ")


@piece(1.22, 0.05)
def wall_chart(p):
    """A chart on rollers."""
    p.front(-0.60, 0.60, 0.0, 1.14, 1.98, "chart")
    for z in (1.13, 1.99):
        p.tube((-0.61, 0.004, z), (0.61, 0.004, z), 0.014, DARK, "gloss", 8)
    p.wire([(-0.4, 0.0, 2.0), (0.0, -0.01, 2.12), (0.4, 0.0, 2.0)], 0.003, DARK, "rubber", 4)


@piece(0.74, 0.04)
def small_picture(p):
    for x0, x1, z0, z1 in ((-0.37, 0.37, 1.22, 1.242), (-0.37, 0.37, 1.798, 1.82), (-0.37, -0.348, 1.242, 1.798), (0.348, 0.37, 1.242, 1.798)):
        p.b(x0, x1, -0.02, 0.006, z0, z1, OAK, "timber")
    p.front(-0.275, 0.275, -0.008, 1.300, 1.740, "art", how="gloss")
    p.ring(-0.348, 0.348, 1.242, 1.798, 0.079, 0.063, -0.004, (0.62, 0.61, 0.57))


@piece(0.22, 0.02)
def sheet(p):
    """A page on the wall."""
    p.front(-0.105, 0.105, 0.0, 1.36, 1.646, "paper")
    p.b(-0.02, 0.02, 0.0, 0.001, 1.636, 1.654, (0.30, 0.45, 0.50), "gloss", sides="Y")


@piece(0.22, 0.02)
def warning(p):
    p.pad(-0.105, 0.105, -0.01, -0.002, 1.50, 1.71, 0.004, WHITE, "gloss")
    p.front(-0.10, 0.10, 0.0, 1.505, 1.705, "sign", how="gloss")


@piece(0.32, 0.03)
def calendar(p):
    p.front(-0.15, 0.15, 0.002, 1.62, 1.86, "art", how="gloss")
    p.front(-0.15, 0.15, 0.002, 1.32, 1.62, "paper", 13, part=(0.05, 0.95, 0.22, 0.9))
    p.tube((-0.15, 0.004, 1.862), (0.15, 0.004, 1.862), 0.006, DARK, "metal", 6)


@piece(0.36, 0.14)
def first_aid(p):
    p.pad(-0.17, 0.17, -0.07, 0.06, 1.35, 1.75, 0.012, PALE, "gloss")
    for x, z in ((0.075, 0.025), (0.025, 0.075)):
        p.b(-x, x, 0.06, 0.063, 1.55 - z, 1.55 + z, (0.03, 0.30, 0.12), "gloss", sides="Y")


@piece(0.55, 0.02)
def mirror(p):
    p.b(-0.27, 0.27, -0.01, -0.002, 0.95, 1.85, STEEL, "metal")
    p.quad((0.26, 0.0, 0.96), (-0.26, 0.0, 0.96), (-0.26, 0.0, 1.84), (0.26, 0.0, 1.84), (0.72, 0.75, 0.74), "mirror")


@piece(1.0, 0.30)
def coats(p):
    """Laboratory coats on their hooks."""
    p.b(-0.5, 0.5, -0.15, -0.13, 1.66, 1.76, OAK, "timber")
    turn = np.random.default_rng(3)
    for k, x in enumerate((-0.38, -0.13, 0.13, 0.38)):
        p.wire([(x, -0.13, 1.72), (x, -0.07, 1.70), (x, -0.05, 1.74)], 0.007, STEEL, sides=5)
        if k == 2:
            continue
        tone = tuple(np.array((0.62, 0.62, 0.60)) * turn.uniform(0.9, 1.05))
        rows = [(-0.10, 1.71, 0.05), (-0.03, 1.66, 0.11), (0.0, 1.45, 0.14), (0.01, 1.10, 0.15), (0.0, 0.78, 0.16)]
        p.skin([[(x + w * s, y - 0.10 * s * s + 0.018 * np.sin(11 * s + 2 * i + k), z) for s in np.linspace(1, -1, 9)] for i, (y, z, w) in enumerate(rows)], 0.004, tone, "carpet")
        for s in (-1, 1):
            p.wire([(x + s * 0.09, -0.05, 1.62), (x + s * 0.15, -0.03, 1.35), (x + s * 0.14, 0.0, 1.10)], 0.038, tone, "carpet", 7)


@piece(1.0, 0.24)
def wall_shelf(p):
    """Two boards with what somebody likes to look at."""
    turn = np.random.default_rng(17)
    for z in (1.45, 1.85):
        p.pad(-0.5, 0.5, -0.12, 0.11, z - 0.022, z, 0.004, PLY, "timber")
        for x in (-0.38, 0.38):
            p.b(x - 0.01, x + 0.01, -0.12, 0.05, z - 0.10, z - 0.022, DARK, "metal")
    x = -0.48
    while x < -0.06:
        w, h, d = turn.uniform(0.018, 0.045), turn.uniform(0.19, 0.27), turn.uniform(0.13, 0.17)
        c = [(0.05, 0.10, 0.24), (0.36, 0.06, 0.04), (0.52, 0.50, 0.42), (0.06, 0.20, 0.13), (0.44, 0.28, 0.06), (0.10, 0.10, 0.11)][int(turn.integers(6))]
        p.b(x, x + w - 0.001, -0.11, -0.11 + d, 1.45, 1.45 + h, c, "gloss", sides="xXYZ")
        p.b(x + w * 0.2, x + w * 0.8, -0.11 + d, -0.1096 + d, 1.45 + h * 0.6, 1.45 + h * 0.85, (0.60, 0.56, 0.42), "paint", sides="Y")
        x += w
    p.lathe(0.12, 0, [(0.04, 1.45), (0.055, 1.50), (0.05, 1.55), (0.052, 1.56)], (0.40, 0.14, 0.06), "paint", bent=True)
    for k in range(9):
        a = k * 2.4
        p.wire([(0.12, 0, 1.55), (0.12 + 0.06 * np.cos(a), 0.05 * np.sin(a), 1.64), (0.12 + 0.13 * np.cos(a), 0.08 * np.sin(a), 1.60)], 0.007, (0.04, 0.16, 0.04), "gloss", 4)
    _ball(p, 0.36, 0, 1.53, 0.08, (0.05, 0.16, 0.36))
    p.b(-0.40, -0.20, -0.08, 0.06, 1.85, 1.96, ANY, "paint", 1)
    p.lathe(0.05, 0, [(0.05, 1.85), (0.02, 1.88), (0.015, 1.92), (0.05, 1.97), (0.055, 2.04)], BRASS, "metal", 12)
    p.lathe(0.28, 0, [(0.035, 1.85), (0.06, 1.90), (0.03, 1.99), (0.035, 2.02)], (0.10, 0.26, 0.26), "gloss", bent=True)


@piece(0.62, 0.12)
def towels(p):
    p.wire([(-0.30, -0.06, 1.40), (-0.30, 0.03, 1.40), (0.30, 0.03, 1.40), (0.30, -0.06, 1.40)], 0.009, STEEL)
    for x, c, low in ((-0.15, (0.20, 0.34, 0.42), 0.95), (0.14, (0.52, 0.36, 0.34), 1.02)):
        p.skin([[(x + 0.12 * s, 0.045 + 0.006 * np.sin(9 * s), z) for s in np.linspace(1, -1, 7)] for z in (1.412, 1.2, low)], 0.012, c, "carpet")


@piece(1.0, 0.03)
def blind(p):
    """Cloth of a roller blind, 1 m wide and long, hanging from z 0; its place stretches it."""
    p.quad((0.5, 0.0, -1.0), (-0.5, 0.0, -1.0), (-0.5, 0.0, 0.0), (0.5, 0.0, 0.0), ANY, "cloth", 1)
    p.quad((-0.5, -0.002, -1.0), (0.5, -0.002, -1.0), (0.5, -0.002, 0.0), (-0.5, -0.002, 0.0), ANY, "cloth", 1)


@piece(1.0, 0.07)
def roller(p):
    """What the blind is wound on, and the bar that keeps it straight hangs below it."""
    p.tube((-0.5, 0, 0), (0.5, 0, 0), 0.026, (0.58, 0.57, 0.53), "gloss", 10)
    for x in (-0.5, 0.5):
        p.b(x - 0.006, x + 0.006, -0.035, 0.035, -0.035, 0.035, PALE, "gloss")


@piece(1.0, 0.03)
def blind_bar(p):
    p.pad(-0.5, 0.5, -0.010, 0.008, -0.012, 0.012, 0.004, (0.58, 0.57, 0.53), "gloss")


@piece(1.0, 0.12)
def curtain(p):
    """1 m of cloth drawn together, 1 m long from z 0 down."""
    n = 29
    x = np.linspace(-0.5, 0.5, n)
    rows = []
    for z, w in ((0.0, 0.7), (-0.08, 0.9), (-0.5, 1.0), (-0.97, 1.1), (-1.0, 1.1)):
        rows.append([(v, 0.030 * w * np.sin(2 * np.pi * k / 4) + 0.008 * np.sin(k * 1.7), z) for k, v in enumerate(x)][::-1])
    p.skin(rows[::-1][::-1], 0.002, ANY, "cloth", 1)


@piece(1.0, 0.05)
def curtain_rail(p):
    p.tube((-0.5, 0, 0), (0.5, 0, 0), 0.013, STEEL, "metal", 8)


# ---------------------------------------------------------------- ceilings

@piece(0.12, 0.12)
def detector(p):
    p.lathe(0, 0, [(0.02, -0.045), (0.035, -0.04), (0.045, -0.02), (0.055, 0.0)], PALE, "gloss", 12)
    p.quad((0.02, 0.006, -0.0405), (0.026, 0.006, -0.0405), (0.026, 0.0, -0.0405), (0.02, 0.0, -0.0405), (0.6, 0.05, 0.03), "lamp")


@piece(0.08, 0.08)
def sprinkler(p):
    p.round(0, 0, -0.006, 0, 0.035, STEEL, "metal", sides=12, bottom=True)
    p.tube((0, 0, -0.04), (0, 0, 0), 0.008, BRASS)
    p.round(0, 0, -0.045, -0.042, 0.016, BRASS, "metal", sides=8, bottom=True)


@piece(0.6, 0.6)
def vent(p):
    """Where the cooled air comes from."""
    for k, r in enumerate((0.295, 0.225, 0.155, 0.085)):
        z = -0.012 + 0.004 * k
        for x0, x1, y0, y1 in ((-r, r, -r, -r + 0.03), (-r, r, r - 0.03, r), (-r, -r + 0.03, -r + 0.03, r - 0.03), (r - 0.03, r, -r + 0.03, r - 0.03)):
            p.b(x0, x1, y0, y1, z, 0.0, PALE, "paint", sides="xXyYz")
    p.quad((-0.265, 0.265, -0.001), (0.265, 0.265, -0.001), (0.265, -0.265, -0.001), (-0.265, -0.265, -0.001), (0.03, 0.03, 0.032), "rubber")


@piece(0.95, 0.95)
def cassette(p):
    """Air conditioner that blows to four sides."""
    p.pad(-0.47, 0.47, -0.47, 0.47, -0.045, 0.02, 0.02, PALE, "gloss")
    p.quad((-0.25, 0.25, -0.0455), (0.25, 0.25, -0.0455), (0.25, -0.25, -0.0455), (-0.25, -0.25, -0.0455), (0.36, 0.36, 0.35), "metal")
    for y in np.linspace(-0.22, 0.22, 12):
        p.quad((-0.24, y + 0.006, -0.0462), (0.24, y + 0.006, -0.0462), (0.24, y - 0.006, -0.0462), (-0.24, y - 0.006, -0.0462), (0.06, 0.06, 0.062), "rubber")
    for x0, x1, y0, y1 in ((-0.30, 0.30, 0.34, 0.40), (-0.30, 0.30, -0.40, -0.34), (0.34, 0.40, -0.30, 0.30), (-0.40, -0.34, -0.30, 0.30)):
        p.quad((x0, y1, -0.0462), (x1, y1, -0.0462), (x1, y0, -0.0462), (x0, y0, -0.0462), (0.05, 0.05, 0.052), "rubber")


@piece(0.24, 0.24)
def access_point(p):
    p.lathe(0, 0, [(0.05, -0.035), (0.10, -0.03), (0.115, -0.015), (0.115, 0.0)], PALE, "gloss", 18)
    p.quad((-0.006, 0.006, -0.036), (0.006, 0.006, -0.036), (0.006, -0.006, -0.036), (-0.006, -0.006, -0.036), (0.05, 0.35, 0.75), "lamp")


@piece(0.16, 0.16)
def dome(p):
    """A camera behind a dark dome."""
    p.round(0, 0, -0.03, 0, 0.07, PALE, "gloss", sides=14)
    p.lathe(0, 0, [(0.01, -0.09), (0.035, -0.082), (0.055, -0.055), (0.058, -0.03)], (0.02, 0.02, 0.022), "gloss", 14)


@piece(1.0, 0.36)
def cable_tray(p):
    """1 m of a ladder under the ceiling, full of cables."""
    for y in (-0.17, 0.17):
        p.b(-0.5, 0.5, y - 0.008, y + 0.008, -0.42, -0.34, STEEL, "metal")
    for x in (-0.4, -0.13, 0.13, 0.4):
        p.b(x - 0.012, x + 0.012, -0.17, 0.17, -0.42, -0.41, STEEL, "metal")
    for y, r, c in ((-0.12, 0.022, DARK), (-0.07, 0.016, (0.40, 0.40, 0.38)), (-0.03, 0.020, DARK), (0.02, 0.014, BLUE), (0.055, 0.018, (0.40, 0.40, 0.38)), (0.10, 0.024, DARK)):
        p.tube((-0.5, y, -0.385), (0.5, y, -0.385), r, c, "rubber", 6)
    for y in (-0.17, 0.17):
        p.tube((0, y, -0.40), (0, y, 0), 0.006, STEEL)


@piece(1.0, 0.45)
def air_duct(p):
    """1 m of a round duct of tin."""
    p.tube((-0.5, 0, -0.30), (0.5, 0, -0.30), 0.20, (0.46, 0.47, 0.48), "metal", 18)
    for x in (-0.48, 0.0):
        p.tube((x, 0, -0.30), (x + 0.02, 0, -0.30), 0.21, (0.42, 0.43, 0.44), "metal", 18)
    p.b(-0.01, 0.01, -0.008, 0.008, -0.10, 0, STEEL, "metal")


@piece(1.0, 0.3)
def pipes(p):
    """1 m of the pipes of a laboratory, each in the colour of what flows in it."""
    for y, r, c in ((-0.10, 0.030, (0.05, 0.20, 0.36)), (-0.02, 0.018, YELLOW), (0.04, 0.018, STEEL), (0.10, 0.018, (0.10, 0.30, 0.14))):
        p.tube((-0.5, y, -0.12), (0.5, y, -0.12), r, c, "gloss", 8)
    p.b(-0.012, 0.012, -0.14, 0.13, -0.165, -0.15, STEEL, "metal")
    for y in (-0.14, 0.125):
        p.b(-0.012, 0.012, y - 0.003, y + 0.003, -0.16, 0, STEEL, "metal")


@piece(0.5, 0.5)
def pendant(p):
    """A lamp of enamel on a cord."""
    p.tube((0, 0, -0.75), (0, 0, 0), 0.005, DARK, "rubber", 5)
    p.lathe(0, 0, [(0.21, -1.0), (0.20, -0.95), (0.13, -0.85), (0.05, -0.80), (0.03, -0.75)], ANY, "gloss", 20, 1)
    a = np.linspace(0, 2 * np.pi, 16, endpoint=False)
    p.add(np.c_[0.15 * np.cos(a), 0.15 * np.sin(a), np.full(16, -0.93)], np.array([[0, k + 1, k] for k in range(1, 15)]), (0.95, 0.80, 0.55), "lamp", 0.0)


# ---------------------------------------------------------------- apparatus on tables

@piece(0.24, 0.32)
def microscope(p):
    pale, dark = (0.58, 0.58, 0.56), (0.05, 0.05, 0.052)
    p.pad(-0.09, 0.09, -0.12, 0.14, 0, 0.05, 0.015, pale, "gloss")
    p.pad(-0.035, 0.035, 0.07, 0.14, 0.04, 0.32, 0.02, pale, "gloss")
    p.pad(-0.035, 0.035, -0.08, 0.14, 0.28, 0.34, 0.018, pale, "gloss")
    p.pad(-0.08, 0.08, -0.08, 0.08, 0.13, 0.145, 0.004, dark, "gloss")
    p.tube((0, 0, 0.21), (0, 0, 0.28), 0.030, dark, "gloss", 10)
    for x, y in ((-0.012, 0.012), (0.014, 0.0), (0, -0.016)):
        p.tube((x, y, 0.165), (x, y, 0.215), 0.011, STEEL, "metal", 8)
    for x in (-0.03, 0.03):
        p.tube((x, -0.05, 0.34), (x, -0.13, 0.42), 0.015, dark, "gloss", 9)
    for y in (-0.05, 0.10):
        p.tube((-0.06, y + 0.05, 0.09), (0.06, y + 0.05, 0.09), 0.022, dark, "rubber", 10) if y > 0 else None
    p.round(0, 0, 0.05, 0.056, 0.022, (0.90, 0.92, 0.95), "lamp", sides=10)


@piece(0.36, 0.30)
def oscilloscope(p):
    p.pad(-0.18, 0.18, -0.06, 0.10, 0.02, 0.24, 0.012, (0.42, 0.43, 0.42), "gloss")
    p.rear(-0.165, 0.05, -0.0605, 0.06, 0.225, "screen", 4, "screen")
    for x in (0.08, 0.115, 0.15):
        for z in (0.10, 0.15, 0.20):
            p.tube((x, -0.06, z), (x, -0.074, z), 0.010, DARK, "gloss", 8)
    for x in (0.08, 0.115, 0.15):
        p.tube((x, -0.06, 0.05), (x, -0.075, 0.05), 0.008, BRASS, "metal", 8)
    p.wire([(0.08, -0.075, 0.05), (0.06, -0.12, 0.012), (-0.06, -0.14, 0.006), (-0.14, -0.11, 0.006)], 0.004, DARK, "rubber", 4)


@piece(0.44, 0.40)
def centrifuge(p):
    p.pad(-0.20, 0.20, -0.18, 0.18, 0, 0.24, 0.03, (0.56, 0.57, 0.56), "gloss")
    p.pad(-0.18, 0.18, -0.10, 0.17, 0.235, 0.29, 0.03, (0.10, 0.20, 0.30), "gloss")
    p.quad((-0.09, -0.1805, 0.12), (0.09, -0.1805, 0.12), (0.09, -0.1805, 0.19), (-0.09, -0.1805, 0.19), (0.05, 0.28, 0.20), "lamp")


@piece(0.50, 0.24)
def flasks(p):
    """Glass with something in it, on a stand and beside it."""
    for x, y, r, h, c in ((-0.18, 0.0, 0.055, 0.16, (0.10, 0.30, 0.42)), (-0.05, 0.05, 0.045, 0.13, (0.45, 0.16, 0.04)), (0.06, -0.05, 0.050, 0.15, (0.42, 0.40, 0.10))):
        p.lathe(x, y, [(r * 0.96, 0.002), (r, 0.01), (r * 0.66, h * 0.42)], c, "gloss", 12)
        p.lathe(x, y, [(r * 0.66, h * 0.42), (r * 0.30, h * 0.72), (r * 0.30, h), (r * 0.36, h * 1.02)], (0.46, 0.50, 0.50), "gloss", 12)
    p.lathe(0.17, 0.03, [(0.04, 0.0), (0.04, 0.10)], (0.40, 0.44, 0.45), "gloss", 12)
    for k in range(3):
        p.tube((0.16 + 0.01 * k, 0.03, 0.01), (0.14 + 0.03 * k, 0.03 + 0.01 * k, 0.20), 0.003, (0.45, 0.48, 0.48), "gloss", 4)
    p.pad(0.09, 0.22, -0.11, -0.04, 0, 0.055, 0.004, (0.10, 0.30, 0.46), "gloss")


@piece(0.30, 0.16)
def test_tubes(p):
    p.b(-0.15, 0.15, -0.045, 0.045, 0.0, 0.012, PLY, "timber")
    p.b(-0.15, 0.15, -0.045, 0.045, 0.075, 0.087, PLY, "timber")
    for x in (-0.145, 0.145):
        p.b(x - 0.005, x + 0.005, -0.045, 0.045, 0.012, 0.075, PLY, "timber")
    for k, x in enumerate(np.linspace(-0.12, 0.12, 6)):
        c = [(0.42, 0.10, 0.05), (0.40, 0.30, 0.06), (0.10, 0.28, 0.12), (0.08, 0.20, 0.40), (0.28, 0.10, 0.30), (0.45, 0.45, 0.42)][k]
        p.tube((x, 0, 0.014), (x, 0, 0.09), 0.009, c, "gloss", 7)
        p.tube((x, 0, 0.09), (x, 0, 0.145), 0.0092, (0.48, 0.52, 0.52), "gloss", 7)


@piece(0.30, 0.18)
def pipettes(p):
    p.tube((0, 0, 0), (0, 0, 0.30), 0.008, STEEL)
    p.round(0, 0, 0, 0.012, 0.08, DARK, "gloss", sides=14)
    p.round(0, 0, 0.27, 0.285, 0.07, PALE, "gloss", sides=14, bottom=True)
    for k in range(4):
        a = k * np.pi / 2 + 0.4
        x, y = 0.075 * np.cos(a), 0.075 * np.sin(a)
        c = [BLUE, YELLOW, RED, GREEN][k]
        p.tube((x, y, 0.16), (x, y, 0.33), 0.013, (0.60, 0.60, 0.58), "gloss", 7)
        p.tube((x, y, 0.07), (x, y, 0.16), 0.006, (0.52, 0.52, 0.50), "gloss", 6)
        p.tube((x, y, 0.33), (x, y, 0.35), 0.010, c, "gloss", 7)
    p.pad(0.10, 0.21, -0.05, 0.05, 0, 0.06, 0.006, (0.05, 0.16, 0.34), "gloss")


@piece(0.46, 0.46)
def printer3d(p):
    """A printer that builds up plastic, its work half done."""
    for x in (-0.19, 0.19):
        for y in (-0.19, 0.19):
            p.b(x - 0.01, x + 0.01, y - 0.01, y + 0.01, 0.04, 0.44, DARK, "metal", sides="xXyY")
    p.pad(-0.21, 0.21, -0.21, 0.21, 0, 0.05, 0.008, DARK, "metal")
    p.pad(-0.21, 0.21, -0.21, 0.21, 0.43, 0.46, 0.008, DARK, "metal")
    p.b(-0.15, 0.15, -0.15, 0.15, 0.10, 0.108, (0.30, 0.31, 0.32), "gloss")
    p.tube((-0.19, 0.0, 0.26), (0.19, 0.0, 0.26), 0.006, STEEL)
    p.pad(-0.03, 0.03, -0.035, 0.03, 0.205, 0.29, 0.008, ANY, "gloss", 1)
    p.lathe(0.0, 0.02, [(0.05, 0.108), (0.07, 0.13), (0.045, 0.16), (0.06, 0.19)], ANY, "gloss", 14, 1)
    p.tube((0.225, -0.05, 0.30), (0.265, -0.05, 0.30), 0.09, ANY, "gloss", 16, 1)


@piece(0.40, 0.28)
def solder(p):
    """Soldering iron, coils of wire, a board with parts under a lens."""
    p.b(-0.19, 0.19, -0.13, 0.13, 0, 0.003, (0.05, 0.22, 0.20), "rubber", sides="Z")
    p.pad(-0.18, -0.07, 0.02, 0.12, 0, 0.09, 0.01, DARK, "gloss")
    p.quad((-0.16, 0.0195, 0.045), (-0.10, 0.0195, 0.045), (-0.10, 0.0195, 0.075), (-0.16, 0.0195, 0.075), (0.60, 0.12, 0.04), "lamp")
    p.wire([(-0.12, 0.01, 0.03), (-0.10, -0.06, 0.02), (-0.02, -0.09, 0.02)], 0.005, DARK, "rubber", 5)
    p.tube((-0.02, -0.09, 0.02), (0.06, -0.05, 0.03), 0.010, BLUE, "rubber", 7)
    p.tube((0.06, -0.05, 0.03), (0.11, -0.025, 0.022), 0.003, STEEL)
    p.b(0.04, 0.15, -0.02, 0.07, 0.003, 0.006, (0.02, 0.16, 0.07), "gloss")
    for x, y, w, h in ((0.06, 0.0, 0.02, 0.006), (0.09, 0.04, 0.03, 0.005), (0.12, 0.01, 0.012, 0.014), (0.07, 0.05, 0.010, 0.012)):
        p.b(x, x + w, y - 0.008, y + 0.008, 0.006, 0.006 + h, DARK, "gloss", sides="xXyYZ")
    p.round(0.16, 0.10, 0, 0.05, 0.025, STEEL, "metal", sides=12)


@piece(0.36, 0.36)
def robot_arm(p):
    """A small arm that waits for its next task."""
    p.round(0, 0, 0, 0.05, 0.11, DARK, "gloss", sides=18)
    p.round(0, 0, 0.05, 0.13, 0.07, ANY, "gloss", 1, sides=16)
    p.tube((-0.05, 0, 0.16), (0.05, 0, 0.16), 0.045, DARK, "gloss", 12)
    p.tube((0, 0, 0.16), (0, 0.10, 0.38), 0.032, ANY, "gloss", 10, 1)
    p.tube((-0.045, 0.10, 0.38), (0.045, 0.10, 0.38), 0.038, DARK, "gloss", 12)
    p.tube((0, 0.10, 0.38), (0, -0.10, 0.47), 0.026, ANY, "gloss", 10, 1)
    p.tube((-0.03, -0.10, 0.47), (0.03, -0.10, 0.47), 0.028, DARK, "gloss", 10)
    p.tube((0, -0.10, 0.47), (0, -0.13, 0.38), 0.018, STEEL, "metal", 8)
    for x in (-0.018, 0.018):
        p.b(x - 0.004, x + 0.004, -0.14, -0.12, 0.33, 0.385, DARK, "metal")


@piece(0.50, 0.30)
def molecule(p):
    """A model of balls and sticks."""
    spots = [(-0.14, 0, 0.09, 0.040, DARK), (-0.04, 0.05, 0.15, 0.040, DARK), (0.07, 0.0, 0.11, 0.040, DARK), (0.16, 0.05, 0.17, 0.046, (0.42, 0.04, 0.03)), (-0.19, -0.06, 0.13, 0.028, PALE), (-0.18, 0.03, 0.028, 0.028, PALE), (-0.04, 0.10, 0.22, 0.028, PALE), (0.08, -0.08, 0.13, 0.028, PALE), (0.07, 0.03, 0.028, 0.028, PALE), (0.22, 0.02, 0.21, 0.028, PALE)]
    for x, y, z, r, c in spots:
        _ball(p, x, y, z, r, c, sides=10, rows=6)
    for a, b in ((0, 1), (1, 2), (2, 3), (0, 4), (0, 5), (1, 6), (2, 7), (2, 8), (3, 9)):
        p.tube(spots[a][:3], spots[b][:3], 0.007, STEEL, "gloss", 5)


@piece(0.32, 0.32)
def globe(p):
    _ball(p, 0, 0, 0.24, 0.13, (0.05, 0.18, 0.36), sides=20, rows=11)
    for a, b, c, d in ((0.3, 0.5, 0.6, 0.35), (1.6, 0.2, 0.5, 0.4), (3.4, 0.6, 0.7, 0.3), (4.5, -0.3, 0.4, 0.4)):  # some land
        p.skin([[(0.1315 * np.cos(h) * np.cos(t), 0.1315 * np.cos(h) * np.sin(t), 0.24 + 0.1315 * np.sin(h)) for t in np.linspace(a, a + c * (1 - 0.5 * abs(h - b) / d), 5)] for h in np.linspace(b - d, b + d, 5)], 0.0, (0.30, 0.26, 0.10), "gloss")
    p.wire([(0.15 * np.sin(t), 0, 0.24 + 0.15 * np.cos(t)) for t in np.linspace(0.3, np.pi + 0.3, 10)], 0.006, BRASS, "metal", 5)
    p.tube((0, 0, 0.02), (0, 0, 0.10), 0.012, WALNUT, "timber", 8)
    p.round(0, 0, 0, 0.02, 0.09, WALNUT, "timber", sides=16)


@piece(0.62, 0.32)
def aquarium(p):
    """Water plants and fish, lit from above."""
    p.b(-0.30, 0.30, -0.15, 0.15, 0, 0.012, DARK, "gloss")
    p.b(-0.295, 0.295, -0.145, 0.145, 0.012, 0.05, (0.30, 0.24, 0.15), "carpet", sides="xXyYZ")
    p.b(-0.295, 0.295, -0.145, -0.140, 0.05, 0.36, (0.03, 0.14, 0.17), "gloss", sides="Y")
    p.b(-0.31, 0.31, -0.16, 0.16, 0.37, 0.40, DARK, "gloss")
    p.quad((-0.28, 0.10, 0.369), (0.28, 0.10, 0.369), (0.28, -0.10, 0.369), (-0.28, -0.10, 0.369), (0.65, 0.80, 0.85), "lamp")
    for x in (-0.297, 0.297):
        for y in (-0.147, 0.147):
            p.b(x - 0.004, x + 0.004, y - 0.004, y + 0.004, 0.01, 0.37, GLASS, "gloss", sides="xXyY")
    turn = np.random.default_rng(6)
    for _ in range(16):
        x, y, h = turn.uniform(-0.26, 0.26), turn.uniform(-0.11, 0.11), turn.uniform(0.10, 0.26)
        p.wire([(x, y, 0.05), (x + 0.02, y, 0.05 + h / 2), (x - 0.01, y + 0.01, 0.05 + h)], 0.006, (0.05, 0.28, 0.06), "gloss", 4)
    for _ in range(7):
        x, y, z = turn.uniform(-0.24, 0.24), turn.uniform(-0.10, 0.10), turn.uniform(0.13, 0.32)
        _ball(p, x, y, z, (0.022, 0.006, 0.010), [ORANGE, (0.5, 0.5, 0.45), (0.05, 0.2, 0.5)][turn.integers(3)], sides=8, rows=5)
        p.b(x - 0.034, x - 0.018, y - 0.001, y + 0.001, z - 0.008, z + 0.008, ORANGE, "gloss")


# ---------------------------------------------------------------- things of people

@piece(0.16, 0.16)
def cactus(p):
    p.lathe(0, 0, [(0.035, 0), (0.05, 0.06), (0.052, 0.065)], (0.36, 0.14, 0.07), "paint", 12)
    _ball(p, 0, 0, 0.105, (0.036, 0.036, 0.055), (0.05, 0.18, 0.06), "paint", sides=10)
    _ball(p, 0.012, 0.0, 0.165, 0.012, (0.50, 0.08, 0.16), sides=8, rows=5)


@piece(0.30, 0.26)
def orchid(p):
    """The white orchid that every guest of honour is given."""
    p.lathe(0, 0, [(0.05, 0), (0.07, 0.09), (0.072, 0.10)], PALE, "gloss", 14)
    for a in (0.3, 2.6, 4.6):
        u = np.array([np.cos(a), np.sin(a), 0])
        s = np.array([-u[1], u[0], 0]) * 0.028
        p.skin([[u * 0.13 * t + s * w * np.sin(np.pi * min(t + 0.12, 0.97)) + np.array([0, 0, 0.10 + 0.07 * t - 0.09 * t * t]) for w in (-1, 0, 1)] for t in np.linspace(0, 1, 5)], 0.002, (0.04, 0.17, 0.05), "gloss")
    stem = [(0, 0, 0.10), (0.01, 0, 0.28), (0.04, 0, 0.42), (0.11, 0, 0.46)]
    p.wire(stem, 0.004, (0.10, 0.22, 0.06), "gloss", 5)
    for k, t in enumerate(np.linspace(0.35, 1, 6)):
        x, z = 0.01 + 0.10 * t ** 2, 0.24 + 0.23 * t - 0.03 * t * t
        for a in np.arange(5) * 1.257 + k:
            p.skin([[(x + 0.030 * r * np.cos(a + w * 0.45), (-1) ** k * 0.010 + 0.004 * r, z + 0.030 * r * np.sin(a + w * 0.45)) for w in (-1, 0, 1)] for r in (0.2, 1.0)], 0.0, (0.68, 0.66, 0.66), "paint")


@piece(0.16, 0.16)
def trophy(p):
    p.pad(-0.05, 0.05, -0.05, 0.05, 0, 0.05, 0.004, WALNUT, "gloss")
    p.lathe(0, 0, [(0.03, 0.05), (0.012, 0.07), (0.012, 0.10), (0.045, 0.14), (0.055, 0.21), (0.06, 0.215)], BRASS, "metal", 14)
    for s in (-1, 1):
        p.wire([(s * 0.05, 0, 0.19), (s * 0.085, 0, 0.18), (s * 0.075, 0, 0.14), (s * 0.04, 0, 0.13)], 0.005, BRASS, "metal", 5)


@piece(0.36, 0.26)
def tea_set(p):
    """A pot, small cups and a tray of bamboo."""
    p.pad(-0.17, 0.17, -0.12, 0.12, 0, 0.03, 0.006, BEECH, "timber")
    p.lathe(-0.06, 0.02, [(0.03, 0.03), (0.055, 0.055), (0.055, 0.08), (0.025, 0.10), (0.008, 0.105), (0.010, 0.12)], (0.17, 0.055, 0.03), "gloss", 14)
    p.wire([(-0.005, 0.02, 0.065), (0.025, 0.02, 0.09)], 0.008, (0.17, 0.055, 0.03), "gloss", 6)
    p.wire([(-0.11, 0.02, 0.085), (-0.14, 0.02, 0.08), (-0.135, 0.02, 0.055), (-0.112, 0.02, 0.055)], 0.005, (0.17, 0.055, 0.03), "gloss", 5)
    for x, y in ((0.06, -0.06), (0.11, -0.01), (0.07, 0.06), (0.13, 0.06)):
        p.lathe(x, y, [(0.012, 0.03), (0.024, 0.055)], (0.62, 0.61, 0.57), "gloss", 10)


@piece(0.22, 0.20)
def kettle(p):
    p.round(0, 0, 0, 0.02, 0.085, DARK, "gloss", sides=16)
    p.lathe(0, 0, [(0.08, 0.02), (0.078, 0.10), (0.06, 0.19), (0.05, 0.20), (0.01, 0.215)], ANY, "gloss", 16, 1)
    p.wire([(0.06, 0, 0.18), (0.12, 0, 0.17), (0.12, 0, 0.07), (0.078, 0, 0.05)], 0.010, DARK, "gloss", 6)
    p.wire([(-0.055, 0, 0.17), (-0.085, 0, 0.19)], 0.014, ANY, "gloss", 6, 1)


@piece(0.14, 0.14)
def noodles(p):
    """A cup of instant noodles with a fork in its lid."""
    p.lathe(0, 0, [(0.038, 0), (0.054, 0.10), (0.056, 0.103)], ANY, "paint", 16, 1)
    p.round(0, 0, 0.103, 0.105, 0.054, PALE, "gloss", sides=16)
    p.tube((-0.03, 0, 0.108), (0.06, 0.02, 0.112), 0.004, PALE, "gloss", 4)


@piece(0.26, 0.20)
def snacks(p):
    """A bag of crisps, open, and a biscuit box."""
    p.pad(-0.12, 0.02, -0.07, 0.05, 0, 0.06, 0.028, ANY, "gloss", 1)
    p.pad(0.03, 0.13, -0.08, 0.08, 0, 0.035, 0.004, (0.46, 0.34, 0.12), "gloss")


@piece(0.24, 0.22)
def headphones(p):
    p.wire([(0.075 * np.sin(t), 0.02, 0.05 + 0.10 * np.cos(t)) for t in np.linspace(-1.9, 1.9, 9)], 0.009, ANY, "gloss", 6, 1)
    for s in (-1, 1):
        p.tube((s * 0.055, 0.02, 0.035), (s * 0.085, 0.02, 0.035), 0.038, DARK, "carpet", 12)


@piece(0.22, 0.18)
def plush(p):
    """A bear, or something like it."""
    _ball(p, 0, 0, 0.075, (0.065, 0.055, 0.075), ANY, "carpet", 1)
    _ball(p, 0, 0.01, 0.185, 0.055, ANY, "carpet", 1)
    for s in (-1, 1):
        _ball(p, s * 0.042, 0.0, 0.232, 0.018, ANY, "carpet", 1, 8, 5)
        _ball(p, s * 0.055, 0.045, 0.03, (0.025, 0.05, 0.025), ANY, "carpet", 1, 8, 5)
        _ball(p, s * 0.075, 0.015, 0.10, (0.022, 0.022, 0.045), ANY, "carpet", 1, 8, 5)
        _ball(p, s * 0.018, 0.060, 0.195, 0.005, DARK, sides=6, rows=4)
    _ball(p, 0, 0.060, 0.175, (0.020, 0.014, 0.015), (0.55, 0.45, 0.32), "carpet", sides=8, rows=5)


@piece(0.46, 0.46)
def go_board(p):
    """Go, in the middle of a game."""
    p.pad(-0.22, 0.22, -0.23, 0.23, 0, 0.05, 0.004, (0.46, 0.30, 0.12), "timber")
    for t in np.linspace(-0.2, 0.2, 13):
        p.b(t - 0.0007, t + 0.0007, -0.2, 0.2, 0.05, 0.0504, DARK, "paint", sides="Z")
        p.b(-0.2, 0.2, t - 0.0007, t + 0.0007, 0.05, 0.0504, DARK, "paint", sides="Z")
    turn = np.random.default_rng(19)
    taken = set()
    for k in range(38):
        i, j = (int(np.clip(round(v), 0, 12)) for v in turn.normal(6, 3.2, 2))
        if (i, j) not in taken:
            taken.add((i, j))
            p.lathe(-0.2 + i / 30, -0.2 + j / 30, [(0.004, 0.0505), (0.0145, 0.0535), (0.004, 0.0575)], DARK if k % 2 else PALE, "gloss", 8)


@piece(0.46, 0.46)
def chess_board(p):
    p.b(-0.2, 0.2, -0.2, 0.2, 0, 0.02, WALNUT, "timber")
    for i in range(8):
        for j in range(8):
            if (i + j) % 2:
                x, y = -0.18 + 0.045 * i, -0.18 + 0.045 * j
                p.quad((x, y, 0.0203), (x + 0.045, y, 0.0203), (x + 0.045, y + 0.045, 0.0203), (x, y + 0.045, 0.0203), (0.46, 0.34, 0.20), "timber")
    for i, j, h, c in ((0, 0, 0.045, 1), (1, 1, 0.032, 1), (2, 2, 0.032, 1), (4, 0, 0.065, 1), (3, 3, 0.032, 1), (5, 2, 0.05, 1), (6, 1, 0.032, 1), (7, 1, 0.032, 1), (0, 7, 0.045, 0), (1, 6, 0.032, 0), (3, 4, 0.032, 0), (4, 7, 0.065, 0), (4, 5, 0.032, 0), (2, 5, 0.05, 0), (6, 6, 0.032, 0), (7, 6, 0.032, 0)):
        p.lathe(-0.1575 + 0.045 * i, -0.1575 + 0.045 * j, [(0.013, 0.02), (0.007, 0.03), (0.006, 0.02 + h * 0.7), (0.010, 0.02 + h * 0.8), (0.004, 0.02 + h)], (0.50, 0.42, 0.28) if c else DARK, "gloss", 8)


@piece(0.40, 0.36)
def record_player(p):
    p.pad(-0.20, 0.20, -0.17, 0.17, 0, 0.09, 0.008, WALNUT, "timber")
    p.round(-0.04, 0, 0.09, 0.105, 0.14, (0.015, 0.015, 0.016), "gloss", sides=24)
    p.round(-0.04, 0, 0.105, 0.106, 0.045, (0.46, 0.12, 0.05), "paint", sides=16)
    p.round(0.14, 0.12, 0.09, 0.12, 0.018, STEEL, "metal", sides=10)
    p.wire([(0.14, 0.12, 0.12), (0.13, -0.04, 0.12), (0.06, -0.08, 0.112)], 0.005, STEEL, "metal", 5)


@piece(0.18, 0.18)
def camera(p):
    p.pad(-0.065, 0.065, -0.03, 0.03, 0, 0.09, 0.01, DARK, "rubber")
    p.pad(-0.02, 0.02, -0.025, 0.028, 0.085, 0.112, 0.006, DARK, "gloss")
    p.tube((0, 0.03, 0.045), (0, 0.09, 0.045), 0.034, DARK, "gloss", 14)
    p.tube((0, 0.0905, 0.045), (0, 0.092, 0.045), 0.027, (0.06, 0.05, 0.10), "gloss", 14)
    p.round(0.045, 0, 0.09, 0.10, 0.010, STEEL, "metal", sides=8)


# ---------------------------------------------------------------- on the floor

@piece(0.34, 0.34)
def standing_fan(p):
    """An electric fan on a foot, the companion of every summer."""
    p.round(0, 0, 0, 0.03, 0.17, PALE, "gloss", sides=18)
    p.tube((0, 0, 0.03), (0, 0, 0.72), 0.012, STEEL, "metal", 8)
    p.pad(-0.045, 0.045, -0.12, 0.04, 0.70, 0.82, 0.03, PALE, "gloss")
    for y in (0.03, 0.12):
        p.wire([(0.19 * np.cos(t), y, 0.77 + 0.19 * np.sin(t)) for t in np.linspace(0, 2 * np.pi, 21)], 0.005, PALE, "gloss", 4)
    for a in np.arange(16) * np.pi / 8:
        c, s = np.cos(a), np.sin(a)
        p.wire([(0.03 * c, 0.135, 0.77 + 0.03 * s), (0.17 * c, 0.13, 0.77 + 0.17 * s), (0.192 * c, 0.075, 0.77 + 0.192 * s), (0.17 * c, 0.02, 0.77 + 0.17 * s)], 0.002, PALE, "gloss", 3)
    for a in np.arange(3) * 2 * np.pi / 3:
        u, v = np.array([np.cos(a), 0, np.sin(a)]), np.array([-np.sin(a), 0, np.cos(a)])
        p.skin([[np.array([0, 0.075 + 0.02 * w, 0.77]) + u * r + v * 0.055 * w * (0.5 + r * 4) for w in (-1, 0, 1)] for r in (0.03, 0.10, 0.165)], 0.0, (0.10, 0.30, 0.40), "gloss")


@piece(0.36, 0.36)
def shoes(p):
    """Two pairs, not in line."""
    for x, y, a, c in ((-0.10, 0.03, 4, (0.55, 0.55, 0.52)), (0.0, 0.0, -9, (0.55, 0.55, 0.52)), (0.10, 0.05, 20, DARK), (0.13, -0.06, 60, DARK)):
        t = np.radians(a)
        u, v = np.array([-np.sin(t), np.cos(t)]), np.array([np.cos(t), np.sin(t)])
        o = np.array([x, y])
        rows = [(0.0, 1.0), (0.018, 1.02), (0.045, 0.92), (0.075, 0.45)]
        p.skin([[(*(o + u * (0.13 * np.cos(q) * (1 if k < 3 else 0.42) - (0.0 if k < 3 else 0.065)) + v * 0.043 * w * np.sin(q)), z) for q in np.linspace(0, 2 * np.pi, 12, endpoint=False)] for k, (z, w) in enumerate(rows)][::-1], 0.0, c, "carpet", closed=True)


@piece(0.46, 0.40)
def laundry(p):
    """A basket of what should have been washed yesterday."""
    p.lathe(0, 0, [(0.15, 0.0), (0.20, 0.34), (0.205, 0.35), (0.19, 0.35), (0.145, 0.02)], ANY, "gloss", 16, 1)
    turn = np.random.default_rng(29)
    for k in range(6):
        c = [(0.40, 0.42, 0.44), (0.06, 0.08, 0.16), (0.36, 0.07, 0.06), (0.50, 0.48, 0.42), (0.10, 0.20, 0.14), (0.05, 0.05, 0.055)][k]
        _ball(p, *turn.uniform(-0.07, 0.07, 2), 0.33 + 0.02 * k, (turn.uniform(0.06, 0.12), turn.uniform(0.06, 0.11), 0.05), c, "carpet", sides=8, rows=5)


@piece(1.0, 0.45)
def drying_rack(p):
    """Washing on hangers."""
    for x in (-0.48, 0.48):
        p.tube((x, 0, 0.03), (x, 0, 1.55), 0.012, STEEL)
        p.tube((x, -0.22, 0.03), (x, 0.22, 0.03), 0.012, STEEL)
    p.tube((-0.48, 0, 1.55), (0.48, 0, 1.55), 0.012, STEEL)
    for k, x in enumerate(np.linspace(-0.38, 0.38, 7)):
        c = [(0.60, 0.60, 0.58), (0.05, 0.08, 0.20), (0.42, 0.42, 0.40), (0.36, 0.06, 0.05), (0.60, 0.60, 0.58), (0.04, 0.04, 0.045), (0.30, 0.34, 0.20)][k]
        low = 0.85 + 0.09 * (k * 5 % 4)
        p.skin([[(x + 0.012 * np.sin(5 * s + z * 3 + k), 0.20 * s * (0.5 if z > 1.49 else 1.0), z - (0.04 * abs(s) if z > 1.4 else 0)) for s in np.linspace(-1, 1, 7)] for z in (low, 1.2, 1.44, 1.50)], 0.010, c, "carpet")


@piece(0.24, 0.24)
def basketball(p):
    _ball(p, 0, 0, 0.12, 0.12, (0.44, 0.15, 0.04), "rubber", sides=16, rows=9)
    for k in range(2):
        p.wire([((0.1205 * np.cos(t)) * (k == 0), (0.1205 * np.cos(t)) * (k == 1), 0.12 + 0.1205 * np.sin(t)) for t in np.linspace(0, 2 * np.pi, 21)], 0.0025, DARK, "rubber", 3)


@piece(0.46, 0.30, 0.6)
def suitcase(p):
    p.pad(-0.22, 0.22, -0.13, 0.13, 0.04, 0.62, 0.05, ANY, "gloss", 1)
    for z in np.linspace(0.12, 0.54, 6):
        p.b(-0.19, 0.19, 0.13, 0.134, z, z + 0.02, ANY, "gloss", 1, sides="YzZ")
    p.wire([(-0.09, -0.10, 0.62), (-0.09, -0.10, 0.92), (0.09, -0.10, 0.92), (0.09, -0.10, 0.62)], 0.009, STEEL)
    for x in (-0.18, 0.18):
        for y in (-0.09, 0.09):
            p.tube((x - 0.012, y, 0.025), (x + 0.012, y, 0.025), 0.025, DARK, "rubber", 8)


@piece(0.38, 0.36)
def dehumidifier(p):
    p.pad(-0.17, 0.17, -0.14, 0.14, 0.02, 0.52, 0.03, PALE, "gloss")
    for z in np.linspace(0.12, 0.34, 8):
        p.b(-0.13, 0.13, 0.14, 0.143, z, z + 0.012, GREY, "rubber", sides="Y")
    p.quad((0.04, 0.1405, 0.44), (-0.04, 0.1405, 0.44), (-0.04, 0.1405, 0.47), (0.04, 0.1405, 0.47), (0.08, 0.45, 0.55), "lamp")


@piece(0.40, 0.40)
def guitar(p):
    """On its stand, seen from the front at +y."""
    line = [(0.0, 0.10), (0.04, 0.17), (0.13, 0.195), (0.22, 0.155), (0.28, 0.125), (0.35, 0.140), (0.42, 0.120), (0.455, 0.05)]
    ring = [(w, z) for z, w in line] + [(-w, z) for z, w in line[::-1]]
    tip = lambda x, z, y: (x, y - 0.18 * z, 0.13 + z)
    for y, material, tone in ((0.10, "gloss", ANY), (0.0, "gloss", ANY)):
        front = y > 0.05
        points = [tip(0, 0.22, y), *(tip(x, z, y) for x, z in ring)]
        n = len(ring)
        faces = np.array([[0, k % n + 1, (k + 1) % n + 1] for k in range(n)])
        p.add(points, faces[:, ::-1] if front else faces, tone, material, 1)
    n = len(ring)
    rim = [tip(x, z, y) for y in (0.10, 0.0) for x, z in ring]
    p.add(rim, [f for k in range(n) for f in ((k, k + n, (k + 1) % n + n), (k, (k + 1) % n + n, (k + 1) % n))], WALNUT, "gloss")
    p.add([tip(0, 0.27, 0.101), *(tip(0.045 * np.cos(t), 0.27 + 0.045 * np.sin(t), 0.1012) for t in np.linspace(0, 2 * np.pi, 14, endpoint=False))], [[0, (k + 1) % 14 + 1, k + 1] for k in range(14)], (0.012, 0.010, 0.008), "rubber")
    for x0, x1, z0, z1, y0, y1, c in ((-0.027, 0.027, 0.31, 0.92, 0.09, 0.113, WALNUT), (-0.036, 0.036, 0.92, 1.05, 0.085, 0.105, WALNUT), (-0.07, 0.07, 0.13, 0.155, 0.10, 0.112, WALNUT)):
        q = [tip(x, z, y) for y in (y0, y1) for x, z in ((x0, z0), (x1, z0), (x1, z1), (x0, z1))]
        for f in ((7, 6, 5, 4), (0, 1, 2, 3), (4, 5, 1, 0), (5, 6, 2, 1), (6, 7, 3, 2), (7, 4, 0, 3)):
            p.quad(*(q[k] for k in f), c, "timber")
    for x in np.linspace(-0.02, 0.02, 6):
        p.tube(tip(x, 0.145, 0.116), tip(x * 0.9, 0.93, 0.116), 0.0012, (0.55, 0.50, 0.36), "metal", 3)
    for s in (-1, 1):
        p.wire([(0, -0.10, 0.45), (s * 0.12, -0.02, 0.10), (s * 0.13, 0.15, 0.0)], 0.009, DARK)
        p.tube((s * 0.10, -0.01, 0.12), (s * 0.10, 0.13, 0.12), 0.012, DARK, "rubber", 6)
    p.wire([(0, -0.10, 0.45), (0, -0.19, 0.0)], 0.009, DARK)


@piece(0.55, 0.32, 0.5)
def amplifier(p):
    p.pad(-0.27, 0.27, -0.14, 0.14, 0.02, 0.50, 0.012, DARK, "carpet")
    p.quad((0.25, 0.1405, 0.04), (-0.25, 0.1405, 0.04), (-0.25, 0.1405, 0.40), (0.25, 0.1405, 0.40), (0.16, 0.145, 0.115), "carpet")
    p.quad((0.25, 0.1405, 0.41), (-0.25, 0.1405, 0.41), (-0.25, 0.1405, 0.48), (0.25, 0.1405, 0.48), (0.30, 0.26, 0.17), "metal")
    for x in np.linspace(-0.2, 0.2, 7):
        p.tube((x, 0.14, 0.445), (x, 0.158, 0.445), 0.012, DARK, "gloss", 8)
    p.wire([(0.22, 0.15, 0.44), (0.30, 0.24, 0.02), (0.12, 0.34, 0.01), (-0.10, 0.28, 0.01)], 0.006, DARK, "rubber", 5)


@piece(1.6, 1.4, 0.9)
def drum_kit(p):
    """Bass drum, snare, two toms, a deep tom and cymbals; the drummer sits at -y."""
    def drum(a, b, r, colour=ANY, tint=1):
        a, b = np.asarray(a, float), np.asarray(b, float)
        way = (b - a) / np.linalg.norm(b - a)
        p.tube(a, b, r, colour, "gloss", 20, tint)
        for q, s in ((a, -1), (b, 1)):
            p.tube(q - way * 0.012, q + way * 0.012, r * 1.03, STEEL, "metal", 20)
            side = np.cross(way, (0, 0, 1.0) if abs(way[2]) < 0.9 else (0, 1.0, 0))
            side /= np.linalg.norm(side)
            up = np.cross(side, way)
            ring = [q + way * s * 0.006 + r * 0.98 * (np.cos(t) * side - np.sin(t) * up) for t in np.linspace(0, 2 * np.pi, 20, endpoint=False)]
            fan = np.array([[0, k, k + 1] for k in range(1, 19)])
            p.add(ring, fan if s > 0 else fan[:, ::-1], (0.60, 0.60, 0.57), "paint")
    drum((0, 0.05, 0.30), (0, 0.48, 0.30), 0.28)
    drum((-0.20, 0.22, 0.68), (-0.21, 0.25, 0.86), 0.15)
    drum((0.18, 0.22, 0.68), (0.19, 0.25, 0.86), 0.16)
    drum((0.55, -0.15, 0.22), (0.55, -0.15, 0.62), 0.20)
    drum((-0.42, -0.25, 0.52), (-0.42, -0.25, 0.65), 0.18, STEEL, 0)
    for x, y, z, r in ((-0.62, 0.05, 0.88, 0.18), (-0.45, 0.45, 1.22, 0.21), (0.55, 0.42, 1.18, 0.25)):
        p.tube((x, y, 0.30), (x, y, z + 0.03), 0.009, STEEL)
        for a in (0.5, 2.6, 4.7):
            p.tube((x, y, 0.32), (x + 0.24 * np.cos(a), y + 0.24 * np.sin(a), 0), 0.009, STEEL)
        p.lathe(x, y, [(r, z), (r * 0.3, z + 0.012), (r * 0.2, z + 0.03), (0.01, z + 0.035)], BRASS, "metal", 24)
        p.lathe(x, y, [(0.01, z + 0.028), (r * 0.3, z + 0.008), (r, z - 0.003)], BRASS, "metal", 24)
    for s in (-1, 1):
        p.tube((s * 0.42 - (0 if s < 0 else -0.13), -0.25 if s < 0 else -0.15, 0.0), (s * 0.42 - (0 if s < 0 else -0.13), -0.25 if s < 0 else -0.15, 0.3), 0.012, STEEL)
    p.round(0, -0.50, 0.46, 0.53, 0.16, DARK, "carpet", sides=16, bottom=True)
    p.tube((0, -0.50, 0), (0, -0.50, 0.46), 0.018, STEEL)
    for a in (0.5, 2.6, 4.7):
        p.tube((0, -0.50, 0.25), (0.2 * np.cos(a), -0.50 + 0.2 * np.sin(a), 0), 0.009, STEEL)


@piece(1.65, 0.40, 0.8)
def zither(p):
    """古箏 on its two stands."""
    rows = []
    for x in np.linspace(-0.80, 0.80, 9):
        w = 0.155 - 0.02 * x
        rows.append([(x, w * s, 0.80 + 0.055 * (1 - s * s) - 0.02 * (x / 0.8) ** 2) for s in np.linspace(-1, 1, 7)])
    p.skin(rows, 0.0, (0.44, 0.28, 0.13), "gloss")
    p.b(-0.80, 0.80, -0.15, 0.15, 0.72, 0.785, WALNUT, "timber")
    for k in range(15):
        y = -0.13 + 0.0185 * k
        x = -0.45 + 0.055 * k
        p.tube((-0.74, y, 0.862), (x, y, 0.905), 0.0009, (0.60, 0.58, 0.50), "metal", 3)
        p.tube((x, y, 0.905), (0.74, y, 0.862), 0.0009, (0.60, 0.58, 0.50), "metal", 3)
        p.b(x - 0.004, x + 0.004, y - 0.008, y + 0.008, 0.84, 0.904, (0.50, 0.44, 0.30), "gloss", sides="xXyY")
    for x in (-0.55, 0.55):
        for s in (-1, 1):
            p.tube((x, s * 0.05, 0.72), (x, s * 0.19, 0), 0.016, WALNUT, "timber", 6)
        p.b(x - 0.015, x + 0.015, -0.15, 0.15, 0.68, 0.72, WALNUT, "timber")


@piece(0.40, 0.40)
def music_stand(p):
    for a in (0.5, 2.6, 4.7):
        p.tube((0, 0, 0.30), (0.22 * np.cos(a), 0.22 * np.sin(a), 0), 0.008, DARK)
    p.tube((0, 0, 0.28), (0, 0.03, 1.05), 0.009, DARK)
    p.slope(-0.23, 0.23, -0.02, 1.0, 0.08, 1.30, 0.006, DARK, "metal")
    p.show((-0.21, -0.028, 1.005), (0.0, -0.028, 1.005), (0.0, 0.069, 1.295), (-0.21, 0.069, 1.295), "paper", 9)
    p.show((0.005, -0.028, 1.005), (0.215, -0.028, 1.005), (0.215, 0.069, 1.295), (0.005, 0.069, 1.295), "paper", 5)


@piece(0.9, 0.9, 1.3)
def telescope(p):
    """On three legs, as the astronomers carry it to the roof."""
    for a in (0.5, 2.6, 4.7):
        p.tube((0, 0, 0.95), (0.40 * np.cos(a), 0.40 * np.sin(a), 0), 0.022, OAK, "timber", 6)
    p.round(0, 0, 0.93, 1.08, 0.06, DARK, "gloss", sides=12)
    p.tube((0.13, 0, 1.02), (-0.16, 0, 1.18), 0.022, STEEL)
    p.round(0.16, 0, 0.98, 1.05, 0.05, DARK, "metal", sides=10)
    p.tube((-0.12, -0.42, 1.0), (-0.12, 0.45, 1.44), 0.10, (0.62, 0.62, 0.60), "gloss", 20)
    p.tube((-0.12, 0.42, 1.425), (-0.12, 0.56, 1.496), 0.112, DARK, "gloss", 20)
    p.tube((-0.12, -0.58, 0.92), (-0.12, -0.42, 1.0), 0.035, DARK, "gloss", 12)
    p.tube((-0.04, -0.30, 1.17), (-0.04, 0.0, 1.32), 0.018, DARK, "gloss", 8)


@piece(0.5, 0.45, 1.7)
def skeleton(p):
    """It has hung in the teaching collection for longer than anybody remembers."""
    bone = (0.56, 0.50, 0.38)
    p.round(0, -0.14, 0, 0.04, 0.20, DARK, "metal", sides=12)
    p.tube((0, -0.14, 0.04), (0, -0.14, 1.72), 0.012, STEEL)
    p.wire([(0, -0.14, 1.72), (0, -0.02, 1.76), (0, 0.0, 1.70)], 0.008, STEEL)
    _ball(p, 0, 0.0, 1.60, (0.072, 0.092, 0.085), bone, "paint", sides=14, rows=8)
    p.pad(-0.045, 0.045, 0.02, 0.085, 1.47, 1.54, 0.02, bone, "paint")
    for s in (-1, 1):
        _ball(p, s * 0.030, 0.078, 1.595, (0.019, 0.016, 0.018), (0.02, 0.018, 0.014), "rubber", sides=8, rows=5)
    p.quad((0.03, 0.0865, 1.488), (-0.03, 0.0865, 1.488), (-0.03, 0.0865, 1.512), (0.03, 0.0865, 1.512), (0.66, 0.62, 0.50), "gloss")
    for z in np.arange(0.96, 1.48, 0.032):
        p.pad(-0.020, 0.020, -0.045, -0.008, z, z + 0.026, 0.008, bone, "paint")
    for k, z in enumerate(np.linspace(1.12, 1.40, 9)):  # ribs
        w = 0.135 - 0.05 * (k / 8) ** 2 - 0.02 * (k < 2)
        for s in (-1, 1):
            p.wire([(s * 0.01, -0.03, z + 0.02), (s * w, -0.035, z), (s * w * 1.02, 0.05, z - 0.025), (s * 0.02, 0.085, z - 0.03 + 0.004 * k)], 0.007, bone, "paint", 5)
    p.pad(-0.018, 0.018, 0.075, 0.09, 1.12, 1.40, 0.006, bone, "paint")
    for s in (-1, 1):
        p.wire([(0.0, 0.07, 1.42), (s * 0.17, -0.01, 1.43)], 0.009, bone, "paint", 6)
        p.wire([(s * 0.18, 0, 1.41), (s * 0.20, 0, 1.12), (s * 0.21, 0.03, 0.88)], 0.012, bone, "paint", 6)
        p.pad(s * 0.21 - 0.02, s * 0.21 + 0.02, 0.015, 0.05, 0.72, 0.87, 0.01, bone, "paint")
        _ball(p, s * 0.075, -0.01, 0.95, (0.075, 0.03, 0.07), bone, "paint", sides=10, rows=6)
        p.wire([(s * 0.10, 0, 0.90), (s * 0.085, 0.01, 0.50)], 0.016, bone, "paint", 7)
        p.wire([(s * 0.085, 0.01, 0.50), (s * 0.08, -0.01, 0.12)], 0.013, bone, "paint", 7)
        p.pad(s * 0.08 - 0.03, s * 0.08 + 0.03, -0.04, 0.16, 0.06, 0.11, 0.015, bone, "paint")


@piece(2.1, 1.5, 1.0)
def tent(p):
    """Put up to dry after a week in the mountains."""
    rows = []
    for t in np.linspace(0.02, np.pi - 0.02, 9):
        rows.append([(-1.0 * np.cos(t), 0.70 * s * (0.45 + 0.55 * np.sin(t)) , 1.02 * np.sin(t) * (1 - abs(s) ** 2.4)) for s in np.linspace(-1, 1, 11)])
    p.skin(rows, 0.0, ANY, "cloth", 1)
    for s in (-1, 1):
        p.wire([(-1.0 * np.cos(t) * 1.0, s * 0.70 * np.cos(t), 1.03 * np.sin(t)) for t in np.linspace(0.02, np.pi - 0.02, 13)], 0.007, STEEL, "metal", 5)


@piece(1.5, 0.40, 1.8)
def gear_shelf(p):
    """Ropes, helmets, rucksacks, stoves: a club that goes up mountains."""
    for x in (-0.73, 0.73):
        for y in (-0.18, 0.18):
            p.b(x - 0.015, x + 0.015, y - 0.015, y + 0.015, 0, 1.9, GREY, "metal", sides="xXyYZ")
    for z in (0.12, 0.72, 1.28, 1.86):
        p.b(-0.75, 0.75, -0.20, 0.20, z - 0.025, z, GREY, "metal")
    for k, x in enumerate((-0.48, 0.0, 0.48)):
        c = [ORANGE, (0.05, 0.22, 0.34), (0.10, 0.26, 0.10)][k]
        p.pad(x - 0.17, x + 0.17, -0.14, 0.12, 0.12, 0.66, 0.07, c, "carpet")
        p.pad(x - 0.12, x + 0.12, 0.10, 0.17, 0.18, 0.42, 0.03, c, "carpet")
        p.tube((x - 0.18, 0.02, 0.66), (x + 0.18, 0.02, 0.66), 0.065, (0.30, 0.33, 0.12), "carpet", 10)
    for k, x in enumerate((-0.55, -0.27, 0.01, 0.29, 0.56)):
        if k % 2:
            for j in range(4):
                p.wire([(x + (0.11 - 0.004 * j) * np.cos(t), 0.02 + 0.03 * j - 0.05, 0.86 + 0.115 * np.sin(t)) for t in np.linspace(0, 2 * np.pi, 13)], 0.016, [(0.42, 0.10, 0.05), (0.06, 0.24, 0.36)][k // 2], "carpet", 6)
        else:
            _ball(p, x, 0.0, 0.76, (0.11, 0.13, 0.12), [PALE, YELLOW, RED][k // 2], sides=14, rows=8)
    for x, r, h in ((-0.55, 0.09, 0.14), (-0.30, 0.07, 0.20), (-0.08, 0.10, 0.10)):
        p.round(x, 0, 1.28, 1.28 + h, r, STEEL, "metal", sides=14)
    p.pad(0.12, 0.68, -0.14, 0.14, 1.28, 1.52, 0.03, (0.36, 0.24, 0.13), "paint")
    p.tube((-0.65, 0.0, 1.95), (0.40, 0.0, 1.95), 0.09, (0.10, 0.20, 0.34), "carpet", 12)


@piece(1.5, 0.55, 1.6)
def costumes(p):
    """A rail of costumes on wheels."""
    for x in (-0.72, 0.72):
        p.tube((x, 0, 0.08), (x, 0, 1.68), 0.014, STEEL)
        p.tube((x, -0.24, 0.08), (x, 0.24, 0.08), 0.014, STEEL)
        for y in (-0.22, 0.22):
            p.tube((x - 0.012, y, 0.035), (x + 0.012, y, 0.035), 0.035, DARK, "rubber", 10)
    p.tube((-0.72, 0, 1.68), (0.72, 0, 1.68), 0.014, STEEL)
    turn = np.random.default_rng(23)
    tones = [(0.36, 0.03, 0.05), (0.04, 0.12, 0.10), (0.46, 0.34, 0.10), (0.10, 0.05, 0.20), (0.56, 0.54, 0.48), (0.03, 0.03, 0.035), (0.30, 0.10, 0.22), (0.08, 0.16, 0.34), (0.42, 0.20, 0.08)]
    for k, x in enumerate(np.linspace(-0.62, 0.62, 13)):
        low = turn.uniform(0.35, 0.85)
        p.skin([[(x + 0.018 * np.sin(6 * s + 4 * z + k), 0.23 * s * (0.35 if z > 1.62 else 0.9 + 0.25 * (1.6 - z)), z - 0.05 * abs(s) * (z > 1.4)) for s in np.linspace(-1, 1, 7)] for z in (low, 1.1, 1.52, 1.64)], 0.012, tones[turn.integers(9)], "carpet")


@piece(0.7, 0.7, 1.1)
def copier(p):
    """The machine that everybody needs before a deadline."""
    p.pad(-0.30, 0.30, -0.32, 0.32, 0.04, 0.86, 0.02, (0.52, 0.53, 0.52), "gloss")
    for z in (0.10, 0.28, 0.46):
        p.b(-0.28, 0.28, 0.32, 0.328, z, z + 0.16, (0.46, 0.47, 0.46), "gloss", sides="xXYzZ")
        p.b(-0.08, 0.08, 0.328, 0.334, z + 0.11, z + 0.14, DARK, "rubber", sides="YzZ")
    p.b(-0.24, 0.24, 0.10, 0.325, 0.66, 0.74, (0.05, 0.05, 0.052), "rubber", sides="Y")
    p.pad(-0.31, 0.31, -0.32, 0.30, 0.90, 1.06, 0.02, (0.40, 0.41, 0.41), "gloss")
    p.pad(-0.28, 0.12, -0.24, 0.20, 1.06, 1.12, 0.015, (0.20, 0.205, 0.21), "gloss")
    p.slope(0.02, 0.30, 0.42, 0.92, 0.30, 1.02, 0.02, DARK, "gloss")
    p.show((0.28, 0.4326, 0.94), (0.05, 0.4326, 0.94), (0.05, 0.3306, 1.025), (0.28, 0.3306, 1.025), "screen", 6, "screen")


@piece(1.4, 0.6, 1.5)
def rolling_board(p):
    """A whiteboard on wheels, full of somebody's idea."""
    p.b(-0.68, 0.68, -0.015, 0.015, 0.72, 1.82, STEEL, "metal")
    p.front(-0.66, 0.66, 0.016, 0.74, 1.80, "board", how="gloss", part=(0.0, 0.40, 0.0, 1.0))
    p.quad((-0.66, -0.016, 0.74), (0.66, -0.016, 0.74), (0.66, -0.016, 1.80), (-0.66, -0.016, 1.80), (0.68, 0.69, 0.69), "gloss")
    for x in (-0.66, 0.66):
        p.tube((x, 0, 0.08), (x, 0, 1.30), 0.018, GREY)
        p.tube((x, -0.27, 0.08), (x, 0.27, 0.08), 0.018, GREY)
        for y in (-0.25, 0.25):
            p.tube((x - 0.012, y, 0.035), (x + 0.012, y, 0.035), 0.035, DARK, "rubber", 10)
    p.tube((-0.66, 0, 0.35), (0.66, 0, 0.35), 0.014, GREY)
    p.b(-0.4, 0.4, 0.015, 0.08, 0.69, 0.705, STEEL, "metal")


@piece(0.62, 0.42)
def cat(p):
    """One of the cats of the campus. It sleeps."""
    _ball(p, 0, 0, 0.10, (0.20, 0.145, 0.095), ANY, "carpet", 1, 14, 8)
    _ball(p, 0.15, 0.09, 0.085, (0.075, 0.068, 0.060), ANY, "carpet", 1, 12, 7)
    for s in (-1, 1):
        p.round(0.155 + s * 0.035, 0.085 + s * 0.02, 0.125, 0.175, 0.020, ANY, "carpet", 1, sides=6, r1=0.002)
    p.wire([(-0.17, -0.03, 0.05), (-0.20, 0.08, 0.04), (-0.08, 0.17, 0.035), (0.06, 0.18, 0.035)], 0.022, ANY, "carpet", 7, 1)
    _ball(p, 0.205, 0.125, 0.075, (0.016, 0.014, 0.011), (0.55, 0.50, 0.46), "carpet", sides=8, rows=5)
    _ball(p, 0.10, 0.155, 0.03, (0.055, 0.022, 0.020), (0.60, 0.57, 0.52), "carpet", sides=8, rows=5)


# ---------------------------------------------------------------- large apparatus

@piece(2.4, 1.2, 0.95)
def optical_table(p):
    """Mirrors and lenses on a table of steel, and the light that goes round between them."""
    p.b(-1.2, 1.2, -0.6, 0.6, 0.66, 0.90, (0.05, 0.052, 0.056), "metal")
    p.quad((-1.2, -0.6, 0.901), (1.2, -0.6, 0.901), (1.2, 0.6, 0.901), (-1.2, 0.6, 0.901), (0.34, 0.35, 0.36), "metal")
    for x in (-0.95, 0.95):
        for y in (-0.42, 0.42):
            p.round(x, y, 0, 0.66, 0.10, (0.16, 0.165, 0.17), "metal", sides=12, top=False)
    p.pad(-1.10, -0.55, -0.45, -0.27, 0.92, 1.06, 0.01, (0.10, 0.12, 0.16), "gloss")
    path = [(-0.55, -0.36), (0.55, -0.36), (0.55, 0.30), (-0.30, 0.30), (-0.30, -0.10), (0.20, -0.10), (0.20, 0.10), (0.95, 0.10)]
    for k, (a, b) in enumerate(zip(path[:-1], path[1:])):
        p.tube((*a, 1.0), (*b, 1.0), 0.0028, (0.10, 0.95, 0.22) if k < 4 else (0.95, 0.06, 0.04), "lamp", 4)
    for x, y in path[1:]:
        p.tube((x, y, 0.90), (x, y, 0.97), 0.010, STEEL, "metal", 7)
        a = np.pi / 4
        p.tube((x - 0.012 * np.cos(a), y - 0.012 * np.sin(a), 1.0), (x + 0.012 * np.cos(a), y + 0.012 * np.sin(a), 1.0), 0.030, DARK, "gloss", 14)
    for x, y in ((0.0, -0.36), (0.30, -0.36), (0.12, 0.30), (0.60, 0.10)):
        p.tube((x, y, 0.90), (x, y, 0.965), 0.010, STEEL, "metal", 7)
        p.tube((x - 0.008, y, 1.0), (x + 0.008, y, 1.0), 0.034, BRASS, "metal", 14)
    p.pad(0.92, 1.12, 0.0, 0.20, 0.92, 1.08, 0.01, DARK, "gloss")
    p.pad(-1.10, -0.70, 0.10, 0.45, 0.90, 1.02, 0.01, (0.42, 0.43, 0.42), "gloss")
    for x in (-1.15, 1.15):
        for y in (-0.55, 0.55):
            p.b(x - 0.02, x + 0.02, y - 0.02, y + 0.02, 0.90, 1.95, STEEL, "metal", sides="xXyY")
    p.b(-1.17, 1.17, -0.57, 0.57, 1.95, 1.99, STEEL, "metal")
    p.pad(-0.9, -0.5, -0.4, 0.0, 1.99, 2.16, 0.01, (0.40, 0.41, 0.41), "gloss")
    p.wire([(1.02, 0.10, 1.08), (1.10, 0.30, 1.40), (1.10, 0.50, 1.95)], 0.008, DARK, "rubber", 5)


@piece(1.7, 1.1, 1.5)
def vacuum_chamber(p):
    """A steel sphere with flanges on all sides; samples are made or looked at in it."""
    for x in (-0.60, 0.60):
        for y in (-0.38, 0.38):
            p.b(x - 0.035, x + 0.035, y - 0.035, y + 0.035, 0, 0.80, GREY, "metal", sides="xXyY")
    p.b(-0.66, 0.66, -0.44, 0.44, 0.78, 0.84, GREY, "metal")
    _ball(p, 0, 0, 1.22, 0.30, (0.50, 0.51, 0.52), "metal", sides=22, rows=13)
    for d, long, r in (((1, 0, 0), 0.50, 0.09), ((-1, 0, 0), 0.60, 0.10), ((0, 1, 0), 0.42, 0.08), ((0, 0, 1), 0.46, 0.09), ((0.6, 0.6, 0.5), 0.45, 0.05), ((-0.6, 0.6, 0.5), 0.45, 0.05), ((0.0, 0.8, -0.5), 0.42, 0.045)):
        d = np.array(d, float) / np.linalg.norm(d)
        c = np.array([0, 0, 1.22])
        p.tube(c, c + d * long, r, (0.50, 0.51, 0.52), "metal", 14)
        p.tube(c + d * (long - 0.05), c + d * long, r * 1.4, (0.44, 0.45, 0.46), "metal", 18)
        p.tube(c + d * long, c + d * (long + 0.004), r * 0.8, (0.05, 0.10, 0.14), "gloss", 14)
        side = np.cross(d, (0, 0, 1.0) if abs(d[2]) < 0.9 else (0, 1.0, 0))
        side /= np.linalg.norm(side)
        up = np.cross(side, d)
        for a in np.arange(8) * np.pi / 4:
            q = c + d * long + r * 1.18 * (np.cos(a) * side + np.sin(a) * up)
            p.tube(q, q + d * 0.012, 0.010, STEEL, "metal", 6)
    p.round(0, 0, 0.36, 0.92, 0.11, (0.20, 0.21, 0.22), "metal", sides=16)
    p.wire([(0.15, 0.15, 0.95), (0.40, 0.42, 0.70), (0.55, 0.45, 0.20)], 0.022, STEEL, "metal", 7)
    p.pad(-0.62, -0.18, -0.40, 0.30, 0.10, 0.52, 0.01, (0.40, 0.41, 0.41), "gloss")
    for z in (0.18, 0.30, 0.42):
        p.quad((-0.24, 0.3005, z), (-0.36, 0.3005, z), (-0.36, 0.3005, z + 0.05), (-0.24, 0.3005, z + 0.05), (0.60, 0.10, 0.04) if z < 0.4 else (0.06, 0.45, 0.20), "lamp")


@piece(1.0, 0.85, 1.6)
def furnace(p):
    """For glowing samples: a tube oven in its frame, glowing."""
    p.pad(-0.48, 0.48, -0.30, 0.30, 0.0, 0.70, 0.01, (0.36, 0.37, 0.38), "metal")
    p.quad((0.10, 0.3005, 0.42), (-0.20, 0.3005, 0.42), (-0.20, 0.3005, 0.58), (0.10, 0.3005, 0.58), (0.55, 0.08, 0.03), "lamp")
    p.pad(-0.32, 0.32, -0.20, 0.20, 0.76, 1.16, 0.05, (0.50, 0.50, 0.48), "metal")
    p.tube((-0.62, 0, 0.96), (0.62, 0, 0.96), 0.040, (0.50, 0.48, 0.42), "gloss", 12)
    p.tube((-0.335, 0, 0.96), (-0.325, 0, 0.96), 0.055, (0.95, 0.30, 0.05), "lamp", 14)
    p.tube((0.325, 0, 0.96), (0.335, 0, 0.96), 0.055, (0.95, 0.30, 0.05), "lamp", 14)
    for x in (-0.60, 0.60):
        p.tube((x - 0.03, 0, 0.96), (x + 0.03, 0, 0.96), 0.062, STEEL, "metal", 14)
        p.wire([(x, 0, 0.90), (x, -0.10, 0.72)], 0.010, BRASS)


@piece(0.9, 0.9, 1.95)
def deep_freezer(p):
    """Minus eighty degrees, and a list of who keeps what in it."""
    p.pad(-0.44, 0.44, -0.42, 0.38, 0.05, 1.95, 0.02, (0.60, 0.61, 0.60), "gloss")
    p.pad(-0.42, 0.42, 0.36, 0.43, 0.20, 1.72, 0.015, (0.62, 0.63, 0.62), "gloss")
    p.quad((0.20, 0.3805, 1.78), (-0.02, 0.3805, 1.78), (-0.02, 0.3805, 1.90), (0.20, 0.3805, 1.90), (0.55, 0.06, 0.03), "lamp")
    p.b(0.30, 0.36, 0.43, 0.48, 0.85, 1.25, DARK, "gloss")
    p.front(-0.30, -0.09, 0.4305, 1.30, 1.586, "paper", 10)
    p.front(-0.02, 0.18, 0.4305, 1.40, 1.50, "label", 3)
    p.b(-0.44, 0.44, -0.40, 0.36, 0, 0.05, DARK, "metal", sides="xXyY")


@piece(1.3, 0.8, 2.0)
def growth_shelf(p):
    """Seedlings under violet lamps."""
    for x in (-0.63, 0.63):
        for y in (-0.36, 0.36):
            p.tube((x, y, 0), (x, y, 2.0), 0.014, STEEL)
    turn = np.random.default_rng(31)
    for z in (0.25, 0.83, 1.41, 1.97):
        p.b(-0.64, 0.64, -0.37, 0.37, z - 0.02, z, STEEL, "metal")
        if z < 1.9:
            p.quad((-0.60, 0.30, z + 0.555), (0.60, 0.30, z + 0.555), (0.60, -0.30, z + 0.555), (-0.60, -0.30, z + 0.555), (0.62, 0.16, 0.75), "lamp")
            for x in (-0.42, 0.0, 0.42):
                p.b(x - 0.19, x + 0.19, -0.26, 0.26, z, z + 0.05, DARK, "gloss", sides="xXyY")
                p.quad((x - 0.18, -0.25, z + 0.045), (x + 0.18, -0.25, z + 0.045), (x + 0.18, 0.25, z + 0.045), (x - 0.18, 0.25, z + 0.045), (0.05, 0.035, 0.025), "carpet")
                for i in range(3):
                    for j in range(4):
                        a, b, h = x - 0.12 + 0.12 * i, -0.18 + 0.12 * j, turn.uniform(0.04, 0.16)
                        p.tube((a, b, z + 0.045), (a, b, z + 0.045 + h), 0.003, (0.08, 0.22, 0.05), "paint", 3)
                        for t in (0.4, 2.0, 3.5, 5.1):
                            u = np.array([np.cos(t + i), np.sin(t + i), 0.3]) * 0.045
                            q = np.array([a, b, z + 0.045 + h])
                            v = np.array([-u[1], u[0], 0]) * 0.4
                            p.quad(q, q + u * 0.6 - v, q + u, q + u * 0.6 + v, (0.06, 0.24, 0.05), "paint")


@piece(1.6, 0.55, 2.0)
def fish_shelf(p):
    """Zebrafish in rows of small tanks, water running from one to the next."""
    for x in (-0.78, 0.78):
        p.b(x - 0.02, x + 0.02, -0.25, 0.25, 0, 2.0, STEEL, "metal")
    turn = np.random.default_rng(37)
    for z in (0.35, 0.75, 1.15, 1.55):
        p.b(-0.76, 0.76, -0.25, 0.22, z - 0.03, z, STEEL, "metal")
        p.tube((-0.76, -0.18, z + 0.34), (0.76, -0.18, z + 0.34), 0.014, (0.55, 0.56, 0.55), "gloss", 7)
        for x in np.linspace(-0.66, 0.66, 9):
            p.b(x - 0.068, x + 0.068, -0.20, 0.20, z, z + 0.20, (0.16, 0.30, 0.34), "gloss", sides="xXYZ")
            p.b(x - 0.070, x + 0.070, -0.21, 0.205, z + 0.20, z + 0.215, (0.46, 0.50, 0.50), "gloss", sides="xXYZ")
            p.b(x - 0.045, x + 0.02, 0.2005, 0.202, z + 0.14, z + 0.18, PALE, "paint", sides="Y")
            for _ in range(2):
                a, b = x + turn.uniform(-0.04, 0.04), z + turn.uniform(0.05, 0.12)
                p.quad((a + 0.014, 0.2008, b), (a - 0.014, 0.2008, b - 0.001), (a - 0.014, 0.2008, b + 0.005), (a + 0.014, 0.2008, b + 0.006), DARK, "gloss")
    p.b(-0.76, 0.76, -0.25, 0.22, 0.03, 0.28, (0.12, 0.26, 0.32), "gloss", sides="xXYZ")


@piece(1.5, 0.95, 1.9)
def glove_box(p):
    """For what must not touch air: a window, and two gloves that reach in."""
    p.b(-0.72, 0.72, -0.40, 0.36, 0.0, 0.10, GREY, "metal")
    for x in (-0.68, 0.68):
        for y in (-0.36, 0.32):
            p.b(x - 0.03, x + 0.03, y - 0.03, y + 0.03, 0.10, 0.92, GREY, "metal", sides="xXyY")
    p.b(-0.74, 0.74, -0.42, 0.40, 0.92, 0.98, (0.46, 0.47, 0.48), "metal")
    p.b(-0.74, 0.74, -0.42, 0.10, 0.98, 1.85, (0.46, 0.47, 0.48), "metal")
    p.slope(-0.70, 0.70, 0.40, 0.98, 0.10, 1.84, 0.01, (0.04, 0.06, 0.07), "gloss")
    for x in (-0.36, 0.36):
        c = np.array([x, 0.315, 1.20])
        n = np.array([0, 0.945, 0.33])
        p.tube(c, c + n * 0.03, 0.125, STEEL, "metal", 18)
        p.tube(c + n * 0.03, c + n * 0.20 + np.array([0, 0, -0.10]), 0.085, (0.03, 0.03, 0.032), "rubber", 12)
        p.tube(c + n * 0.20 + np.array([0, 0, -0.10]), c + n * 0.24 + np.array([0.02, 0, -0.30]), 0.055, (0.03, 0.03, 0.032), "rubber", 10)
    p.tube((0.74, -0.15, 1.35), (1.0, -0.15, 1.35), 0.17, (0.50, 0.51, 0.52), "metal", 20)
    p.tube((1.0, -0.15, 1.35), (1.03, -0.15, 1.35), 0.19, STEEL, "metal", 20)
    p.quad((-0.40, 0.1005, 1.70), (-0.62, 0.1005, 1.70), (-0.62, 0.1005, 1.80), (-0.40, 0.1005, 1.80), (0.05, 0.40, 0.25), "lamp")


@piece(1.4, 1.2, 1.7)
def robot(p):
    """An arm as in factories, in a ring of yellow tape."""
    p.pad(-0.28, 0.28, -0.28, 0.28, 0, 0.24, 0.02, GREY, "metal")
    p.round(0, 0, 0.24, 0.50, 0.20, ANY, "gloss", 1, sides=22, r1=0.17)
    p.tube((-0.17, 0, 0.60), (0.17, 0, 0.60), 0.16, DARK, "gloss", 18)
    p.tube((0.02, 0, 0.60), (0.02, -0.28, 1.36), 0.105, ANY, "gloss", 14, 1)
    p.tube((-0.14, -0.28, 1.36), (0.14, -0.28, 1.36), 0.135, DARK, "gloss", 18)
    p.tube((0, -0.28, 1.42), (0, 0.46, 1.62), 0.080, ANY, "gloss", 14, 1)
    p.tube((-0.07, 0.46, 1.62), (0.07, 0.46, 1.62), 0.075, DARK, "gloss", 14)
    p.tube((0, 0.46, 1.62), (0, 0.52, 1.36), 0.045, STEEL, "metal", 12)
    for x in (-0.05, 0.05):
        p.pad(x - 0.012, x + 0.012, 0.49, 0.56, 1.20, 1.36, 0.004, DARK, "metal")
    p.wire([(0.12, -0.10, 0.50), (0.24, -0.35, 0.90), (0.16, -0.42, 1.40), (0.08, 0.0, 1.62), (0.05, 0.40, 1.66)], 0.022, DARK, "rubber", 7)
    for x0, x1, y0, y1 in ((-0.70, 0.70, -0.60, -0.54), (-0.70, 0.70, 0.54, 0.60), (-0.70, -0.64, -0.54, 0.54), (0.64, 0.70, -0.54, 0.54)):
        p.b(x0, x1, y0, y1, 0.001, 0.003, YELLOW, "gloss", sides="Z")


@piece(1.9, 1.1, 1.3)
def test_machine(p):
    """Pulls metal apart to learn how strong it was."""
    p.pad(-0.42, 0.42, -0.30, 0.30, 0, 0.55, 0.02, (0.40, 0.42, 0.42), "metal")
    for x in (-0.28, 0.28):
        p.tube((x, 0, 0.55), (x, 0, 2.0), 0.040, STEEL, "metal", 12)
    p.pad(-0.40, 0.40, -0.14, 0.14, 1.35, 1.52, 0.02, (0.06, 0.20, 0.34), "gloss")
    p.pad(-0.40, 0.40, -0.16, 0.16, 1.98, 2.14, 0.02, (0.40, 0.42, 0.42), "metal")
    p.tube((0, 0, 0.55), (0, 0, 0.72), 0.06, DARK, "metal", 12)
    p.tube((0, 0, 1.16), (0, 0, 1.35), 0.06, DARK, "metal", 12)
    p.tube((0, 0, 0.72), (0, 0, 1.16), 0.012, STEEL, "metal", 8)
    p.pad(0.55, 0.93, -0.28, 0.28, 0, 0.92, 0.015, (0.40, 0.42, 0.42), "metal")
    p.pad(0.60, 0.90, -0.02, 0.04, 0.98, 1.28, 0.008, DARK, "gloss")
    p.front(0.61, 0.89, 0.0408, 1.0, 1.26, "screen", 4, "screen")


@piece(0.9, 0.7, 1.9)
def electron_microscope(p):
    p.pad(-0.42, 0.42, -0.33, 0.33, 0, 0.72, 0.02, (0.58, 0.59, 0.58), "gloss")
    p.pad(-0.22, 0.22, -0.22, 0.22, 0.72, 1.10, 0.03, (0.50, 0.51, 0.52), "metal")
    for z0, z1, r in ((1.10, 1.30, 0.13), (1.30, 1.52, 0.10), (1.52, 1.72, 0.12), (1.72, 1.90, 0.085)):
        p.round(0, 0, z0, z1, r, (0.60, 0.60, 0.58), "gloss", sides=18, r1=r * 0.94)
    p.tube((-0.22, 0, 0.92), (-0.40, 0, 0.92), 0.06, STEEL, "metal", 14)
    p.tube((0.22, 0.05, 0.96), (0.40, 0.05, 1.10), 0.045, DARK, "gloss", 12)
    p.wire([(0, 0, 1.90), (0.12, -0.12, 2.0), (0.30, -0.28, 1.6), (0.32, -0.30, 0.72)], 0.018, DARK, "rubber", 6)


@piece(1.35, 1.35, 2.4)
def magnet(p):
    """A magnet for resonance, cold as space, on three legs."""
    for a in (0.5, 2.6, 4.7):
        p.tube((0.45 * np.cos(a), 0.45 * np.sin(a), 0), (0.45 * np.cos(a), 0.45 * np.sin(a), 0.75), 0.07, (0.40, 0.41, 0.42), "metal", 12)
    p.lathe(0, 0, [(0.10, 0.72), (0.50, 0.74), (0.60, 0.84), (0.60, 2.0), (0.50, 2.14), (0.16, 2.20)], (0.62, 0.62, 0.60), "gloss", 30)
    p.lathe(0, 0, [(0.602, 1.30), (0.606, 1.31), (0.606, 1.42), (0.602, 1.43)], (0.05, 0.16, 0.34), "gloss", 30)
    for a in (0.8, 2.9, 5.0):
        x, y = 0.30 * np.cos(a), 0.30 * np.sin(a)
        p.tube((x, y, 2.12), (x, y, 2.45), 0.05, STEEL, "metal", 12)
    p.tube((0, 0, 2.18), (0, 0, 2.38), 0.08, STEEL, "metal", 14)
    a = np.linspace(0, 2 * np.pi, 41)
    for s, t in zip(a[:-1], a[1:]):  # nobody with a pacemaker beyond this line
        p.quad(*[(r * np.cos(v), r * np.sin(v), 0.002) for r, v in ((0.62, s), (0.67, s), (0.67, t), (0.62, t))], RED, "gloss")


@piece(0.06, 0.9, 1.2)
def partition(p):
    """Between two desks: a low wall of cloth, along y."""
    p.pad(-0.02, 0.02, -0.45, 0.45, 0.05, 1.18, 0.008, ANY, "carpet", 1)
    p.b(-0.024, 0.024, -0.45, 0.45, 1.18, 1.20, STEEL, "metal")
    p.b(-0.024, 0.024, -0.45, 0.45, 0, 0.05, STEEL, "metal")


@piece(1.2, 0.7, 0.9)
def foosball(p):
    p.b(-0.60, 0.60, -0.35, 0.35, 0.62, 0.86, WALNUT, "timber", sides="xXyYz")
    p.b(-0.57, 0.57, -0.32, 0.32, 0.72, 0.73, (0.04, 0.24, 0.08), "gloss", sides="Z")
    for x0, x1, y0, y1 in ((-0.60, 0.60, -0.35, -0.32), (-0.60, 0.60, 0.32, 0.35), (-0.60, -0.57, -0.32, 0.32), (0.57, 0.60, -0.32, 0.32)):
        p.b(x0, x1, y0, y1, 0.72, 0.862, WALNUT, "timber", sides="xXyYZ")
    p.legs(0.52, 0.28, 0.62, DARK, 0.07)
    for k, x in enumerate(np.linspace(-0.48, 0.48, 8)):
        s = 1 if k % 2 else -1
        p.tube((x, -0.42 - 0.10 * (s < 0), 0.81), (x, 0.42 + 0.10 * (s > 0), 0.81), 0.007, STEEL)
        p.tube((x, s * 0.44, 0.81), (x, s * 0.56, 0.81), 0.016, DARK, "rubber", 8)
        for y in np.linspace(-0.2, 0.2, (1, 3, 5, 3)[k % 4]) if k % 4 else (0.0,):
            p.pad(x - 0.010, x + 0.010, y - 0.012, y + 0.012, 0.74, 0.85, 0.005, RED if s > 0 else BLUE, "gloss")


@piece(1.05, 0.6, 1.0)
def console(p):
    """Mixing desk with its rows of faders."""
    p.legs(0.45, 0.22, 0.78, DARK, 0.04)
    p.slope(-0.50, 0.50, -0.28, 0.80, 0.24, 0.95, 0.06, (0.10, 0.105, 0.11), "metal")
    lean = lambda y: 0.8625 + (y + 0.28) * 0.288 - 0.004
    for x in np.linspace(-0.45, 0.45, 16):
        for y, c in ((0.18, RED), (0.12, (0.42, 0.42, 0.40)), (0.06, BLUE), (0.0, (0.42, 0.42, 0.40))):
            p.round(x, y, lean(y) - 0.005, lean(y) + 0.018, 0.010, c, "gloss", sides=6)
        y = -0.12 + 0.05 * np.sin(x * 9)
        p.pad(x - 0.010, x + 0.010, y - 0.014, y + 0.014, lean(y) - 0.004, lean(y) + 0.016, 0.004, PALE, "gloss")
    p.wire([(0.3, 0.24, 0.92), (0.4, 0.29, 0.60), (0.35, 0.28, 0.05)], 0.010, DARK, "rubber", 5)


@piece(1.0, 0.5)
def soft_mats(p):
    """Mats of the climbers and dancers, in a pile."""
    for k, c in enumerate(((0.05, 0.14, 0.32), (0.30, 0.05, 0.05), (0.05, 0.14, 0.32), (0.07, 0.24, 0.14))):
        p.pad(-0.48 + 0.01 * k, 0.49 - 0.008 * k, -0.24, 0.24, 0.05 * k, 0.05 * (k + 1), 0.012, c, "rubber")
