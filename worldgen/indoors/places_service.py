"""Rooms in which a house and its people are looked after, and those where something is made by hand: examination, guards, engines, kitchens,
changing rooms, guest rooms, studios. Most come in several kinds, so that two of them in one house are not the same."""

from __future__ import annotations

import numpy as np

from .pieces import CHINA, DARK, PLY, STEEL, WALNUT, WHITE, clear, piece
from .props import PALE, _ball

CLAY, GREEN, RED = (0.24, 0.15, 0.095), (0.05, 0.16, 0.10), (0.42, 0.035, 0.02)


# ---------------------------------------------------------------- examination

@piece(0.68, 1.9, 0.66)
def couch(p):
    """For patients: black cushions, a strip of paper, the head at -y."""
    p.legs(0.28, 0.85, 0.54, STEEL, 0.03)
    p.b(-0.33, 0.33, -0.93, 0.93, 0.50, 0.54, STEEL, "metal")
    p.pad(-0.34, 0.34, -0.40, 0.94, 0.54, 0.62, 0.03, (0.04, 0.10, 0.12), "gloss")
    p.pad(-0.34, 0.34, -0.94, -0.42, 0.54, 0.62, 0.03, (0.04, 0.10, 0.12), "gloss", lean=(-0.42, 0.56, -18))
    p.b(-0.24, 0.24, -0.38, 0.95, 0.621, 0.623, (0.74, 0.74, 0.72), "paint", sides="yYZ")
    p.b(-0.24, 0.24, 0.948, 0.95, 0.30, 0.622, (0.74, 0.74, 0.72), "paint", sides="Y")
    p.pad(-0.18, 0.18, -0.90, -0.62, 0.70, 0.76, 0.03, WHITE, "carpet")


@piece(1.8, 0.4, 1.8)
def folding_screen(p):
    """Three wings of cloth on wheels."""
    for k, (a, b) in enumerate((((-0.88, -0.14), (-0.31, 0.12)), ((-0.29, 0.12), (0.29, 0.12)), ((0.31, 0.12), (0.88, -0.14)))):
        for q in (a, b):
            p.tube((*q, 0.06), (*q, 1.78), 0.012, STEEL, "metal", 6)
            _ball(p, *q, 0.03, 0.028, DARK, "rubber", sides=6, rows=4)
        for z in (0.32, 1.74):
            p.tube((*a, z), (*b, z), 0.009, STEEL, "metal", 6)
        s = np.linspace(0, 1, 13)
        d = np.array(b) - a
        n = np.array([-d[1], d[0]]) / np.hypot(*d)
        rows = [[(*(np.array(a) + d * (0.02 + 0.96 * t) + n * 0.014 * np.sin(t * 34 + k)), z) for t in s[::-1]] for z in (0.34, 1.72)]
        p.skin(rows, 0.003, (0.42, 0.56, 0.52), "carpet")


@piece(0.42, 0.62, 2.0)
def scales(p):
    """Weight and height at once."""
    p.pad(-0.19, 0.19, -0.20, 0.28, 0.02, 0.09, 0.01, WHITE, "gloss")
    p.b(-0.15, 0.15, -0.10, 0.24, 0.09, 0.093, DARK, "rubber", sides="Z")
    p.b(-0.03, 0.03, -0.27, -0.22, 0, 2.0, PALE, "metal")
    p.b(-0.012, 0.012, -0.22, -0.2185, 0.9, 1.95, (0.70, 0.62, 0.10), "paint", sides="Y")
    p.b(-0.05, 0.05, -0.22, 0.06, 1.72, 1.74, PALE, "gloss")
    p.pad(-0.10, 0.10, -0.24, -0.17, 1.18, 1.32, 0.01, WHITE, "gloss")
    p.front(-0.08, 0.08, -0.1695, 1.22, 1.29, "screen", 2, how="screen")


@piece(0.5, 0.03)
def eye_chart(p):
    """Rows of the letter E, turned every way, ever smaller."""
    p.b(-0.25, 0.25, -0.012, 0.0, 1.15, 1.95, (0.74, 0.74, 0.73), "gloss", sides="xXYzZ")
    turn, z = np.random.default_rng(4), 1.90
    for k, w in enumerate((0.10, 0.075, 0.06, 0.045, 0.036, 0.028, 0.022)):
        n = min(k + 1, 6)
        z -= w
        for i in range(n):
            x, a = (i - (n - 1) / 2) * min(0.44 / n, 2.2 * w), int(turn.integers(4))
            for u0, u1, v0, v1 in ((-0.5, -0.3, -0.5, 0.5), (-0.3, 0.5, 0.3, 0.5), (-0.3, 0.5, -0.1, 0.1), (-0.3, 0.5, -0.5, -0.3)):
                q = np.array([(u0, v0), (u1, v0), (u1, v1), (u0, v1)]) @ np.linalg.matrix_power(np.array([[0, 1], [-1, 0]]), a) * w
                p.b(x + q[:, 0].min(), x + q[:, 0].max(), 0.0, 0.001, z + q[:, 1].min(), z + q[:, 1].max(), (0.02, 0.02, 0.02), "paint", sides="Y")
        z -= w * 0.5 + 0.035


@piece(0.95, 0.42, 1.8)
def drug_cabinet(p):
    """Glass above, drawers below."""
    p.b(-0.47, 0.47, -0.20, 0.18, 0.06, 0.72, WHITE, "gloss")
    for k in range(3):
        for x in (-0.235, 0.235):
            p.b(x - 0.22, x + 0.22, 0.18, 0.19, 0.09 + 0.21 * k, 0.28 + 0.21 * k, PALE, "gloss", sides="xXYzZ")
            p.b(x - 0.05, x + 0.05, 0.19, 0.205, 0.18 + 0.21 * k, 0.195 + 0.21 * k, STEEL, "metal")
    p.b(-0.47, 0.47, -0.20, -0.18, 0.72, 1.80, WHITE, "gloss")
    for x in (-0.46, 0.46):
        p.b(x - 0.01, x + 0.01, -0.20, 0.18, 0.72, 1.80, WHITE, "gloss")
    p.b(-0.47, 0.47, -0.20, 0.18, 1.78, 1.80, WHITE, "gloss")
    turn = np.random.default_rng(3)
    for z in (0.725, 1.08, 1.43):
        p.b(-0.45, 0.45, -0.18, 0.16, z - 0.012, z, PALE, "gloss")
        x = -0.40
        while x < 0.38:
            w, h = turn.uniform(0.022, 0.05), turn.uniform(0.08, 0.20)
            c = ((0.60, 0.60, 0.58), (0.30, 0.13, 0.04), (0.10, 0.25, 0.42), (0.55, 0.35, 0.10), (0.10, 0.32, 0.24))[int(turn.integers(5))]
            p.lathe(x, turn.uniform(-0.08, 0.05), [(w, z), (w, z + h * 0.72), (w * 0.55, z + h * 0.80), (w * 0.55, z + h), (0.004, z + h)], c, "gloss", 10) if turn.random() < 0.6 else p.b(x - w, x + w, -0.08, 0.05, z, z + h, c, "paint")
            x += 2 * w + turn.uniform(0.012, 0.05)
    for a, b in ((-0.44, -0.005), (0.005, 0.44)):
        clear(p, a, b, 0.175, 0.73, 0.175, 1.77)


@piece(0.62, 0.95, 0.95)
def wheelchair(p):
    """The one who sits in it looks along +y."""
    for x in (-0.28, 0.28):
        p.wire([(x * 1.08 + 0.0, -0.08 + 0.30 * np.sin(a), 0.31 + 0.30 * np.cos(a)) for a in np.linspace(0, 2 * np.pi, 25)], 0.013, DARK, "rubber", 5)
        for a in np.linspace(0, np.pi, 6, endpoint=False):
            d = np.array([0, np.sin(a), np.cos(a)]) * 0.29
            p.tube(np.array([x * 1.08, -0.08, 0.31]) - d, np.array([x * 1.08, -0.08, 0.31]) + d, 0.0025, STEEL, "metal", 3)
        p.wire([(x * 0.8, 0.30 + 0.09 * np.sin(a), 0.09 + 0.09 * np.cos(a)) for a in np.linspace(0, 2 * np.pi, 13)], 0.012, DARK, "rubber", 5)
        p.wire([(x * 0.88, -0.40, 0.93), (x * 0.88, -0.30, 0.92), (x * 0.88, -0.27, 0.48), (x * 0.88, 0.22, 0.48), (x * 0.88, 0.40, 0.16), (x * 0.88, 0.46, 0.12)], 0.012, STEEL, "metal", 6)
        p.pad(x * 0.9 - 0.025, x * 0.9 + 0.025, -0.22, 0.14, 0.68, 0.71, 0.01, DARK, "rubber")
        p.b(x * 0.45 - 0.07, x * 0.45 + 0.07, 0.36, 0.52, 0.10, 0.115, DARK, "rubber")
    p.pad(-0.23, 0.23, -0.25, 0.20, 0.45, 0.49, 0.015, (0.035, 0.05, 0.12), "carpet")
    p.pad(-0.23, 0.23, -0.31, -0.27, 0.50, 0.88, 0.015, (0.035, 0.05, 0.12), "carpet")


# ---------------------------------------------------------------- guards, engines, kitchen

@piece(2.0, 0.4, 1.95)
def monitor_wall(p):
    """What the cameras of the house see."""
    p.b(-1.0, 1.0, -0.18, 0.10, 0, 0.72, (0.30, 0.31, 0.31), "metal")
    p.b(-0.97, 0.97, -0.16, -0.12, 0.72, 1.92, DARK, "metal")
    for i in range(3):
        for j in range(2):
            x, z = -0.64 + 0.64 * i, 0.80 + 0.56 * j
            p.b(x - 0.31, x + 0.31, -0.12, -0.07, z, z + 0.52, DARK, "gloss", sides="xXYzZ")
            for u in (0, 1):
                for v in (0, 1):
                    p.front(x - 0.295 + 0.297 * u, x - 0.002 + 0.297 * u, -0.0695, z + 0.02 + 0.242 * v, z + 0.258 + 0.242 * v, "screen", (3 * i + 5 * j + 2 * u + v) % 24, how="screen")


@piece(0.7, 0.1)
def key_board(p):
    """Keys for every door, on hooks with numbers."""
    p.b(-0.35, 0.35, -0.03, 0.0, 1.10, 1.80, (0.36, 0.37, 0.35), "metal")
    turn = np.random.default_rng(6)
    for j in range(6):
        for i in range(10):
            x, z = -0.30 + 0.0667 * i, 1.74 - 0.11 * j
            p.b(x - 0.012, x + 0.012, 0.0, 0.001, z, z + 0.018, (0.70, 0.70, 0.66), "paint", sides="Y")
            if turn.random() < 0.8:
                c = ((0.42, 0.035, 0.02), (0.05, 0.16, 0.36), (0.50, 0.38, 0.05), (0.08, 0.28, 0.12))[int(turn.integers(4))]
                p.b(x - 0.010, x + 0.010, 0.004, 0.010, z - 0.045, z - 0.012, c, "gloss")
                p.b(x - 0.004, x + 0.004, 0.005, 0.008, z - 0.085, z - 0.045, STEEL, "metal")


@piece(2.6, 1.1, 1.5)
def generator(p):
    """A Diesel engine with its dynamo, for the hours without current."""
    yellow = (0.55, 0.36, 0.03)
    p.b(-1.3, 1.3, -0.45, 0.45, 0.08, 0.26, DARK, "metal")
    for x in (-1.1, 1.1):
        p.b(x - 0.15, x + 0.15, -0.5, 0.5, 0, 0.08, (0.28, 0.275, 0.26), "concrete")
    p.pad(-0.55, 0.62, -0.32, 0.32, 0.34, 1.05, 0.03, yellow, "gloss")
    for k in range(6):
        p.pad(-0.46 + 0.18 * k, -0.32 + 0.18 * k, -0.16, 0.16, 1.05, 1.16, 0.02, yellow, "gloss")
        p.tube((-0.39 + 0.18 * k, 0.32, 0.92), (-0.39 + 0.18 * k, 0.40, 0.92), 0.03, (0.20, 0.12, 0.07), "metal", 8)
    p.tube((-0.45, 0.42, 0.92), (0.58, 0.42, 0.92), 0.055, (0.20, 0.12, 0.07), "metal", 10)
    p.tube((0.52, 0.42, 0.92), (0.52, 0.42, 1.5), 0.045, (0.30, 0.29, 0.27), "metal", 10)
    p.tube((-1.24, 0, 0.72), (-0.58, 0, 0.72), 0.33, (0.05, 0.16, 0.36), "gloss", 20)
    p.tube((-1.29, 0, 0.72), (-1.24, 0, 0.72), 0.26, DARK, "metal", 16)
    p.b(0.80, 0.98, -0.42, 0.42, 0.34, 1.20, DARK, "metal")
    for z in np.arange(0.40, 1.16, 0.045):
        p.b(0.98, 0.985, -0.38, 0.38, z, z + 0.018, (0.14, 0.14, 0.14), "metal", sides="XzZ")
    p.wire([(0.66, 0.10, 1.0), (0.74, 0.10, 1.10), (0.82, 0.10, 1.10)], 0.04, DARK, "rubber", 8)
    p.pad(-1.05, -0.75, 0.10, 0.40, 1.05, 1.42, 0.01, (0.40, 0.41, 0.40), "gloss")
    p.front(-1.02, -0.78, 0.4005, 1.24, 1.38, "screen", 9, how="screen")
    for k in range(3):
        _ball(p, -0.98 + 0.08 * k, 0.405, 1.15, 0.014, (RED, (0.5, 0.4, 0.03), GREEN)[k], "gloss", sides=8, rows=4)


@piece(3.0, 1.3, 2.0)
def chiller(p):
    """The machine that cools the water of the whole house: two drums and a compressor."""
    for y, z, r in ((-0.30, 0.55, 0.30), (0.30, 0.55, 0.30)):
        p.tube((-1.35, y, z), (1.35, y, z), r, (0.13, 0.22, 0.24), "gloss", 22)
        for x in (-1.35, 1.35):
            p.tube((x - 0.03, y, z), (x + 0.03, y, z), r + 0.04, (0.10, 0.17, 0.19), "gloss", 22)
        for x in (-0.9, 0.9):
            p.b(x - 0.08, x + 0.08, y - 0.26, y + 0.26, 0, 0.32, DARK, "metal")
    p.tube((-0.75, 0, 1.18), (0.35, 0, 1.18), 0.26, (0.36, 0.37, 0.36), "gloss", 20)
    p.tube((0.35, 0, 1.18), (0.80, 0, 1.18), 0.19, DARK, "gloss", 18)
    p.wire([(-0.60, 0, 1.40), (-0.60, 0, 1.62), (-0.60, 0.30, 1.62), (-0.60, 0.30, 0.84)], 0.06, (0.13, 0.22, 0.24), "gloss", 10)
    p.pad(0.95, 1.40, -0.20, 0.20, 0.95, 1.85, 0.01, (0.44, 0.45, 0.44), "gloss")
    p.front(1.02, 1.33, 0.2005, 1.45, 1.68, "screen", 5, how="screen")
    for y, c in ((-0.30, (0.05, 0.16, 0.36)), (0.30, GREEN)):
        p.wire([(-1.38, y, 0.55), (-1.46, y, 0.60), (-1.46, y, 2.0)], 0.075, c, "gloss", 12)


@piece(0.5, 0.5, 2.0)
def riser(p):
    """Pipes from the floor to the ceiling with a wheel each; drawn 3 m high."""
    for x, y, r, c in ((-0.13, -0.08, 0.085, (0.05, 0.16, 0.36)), (0.13, -0.08, 0.085, GREEN), (0.0, 0.13, 0.05, RED)):
        p.round(x, y, 0, 3.0, r, c, "gloss", sides=14, top=False)
        for z in (0.06, 1.0, 1.24, 2.9):
            p.round(x, y, z, z + 0.03, r + 0.035, PALE, "metal", sides=14)
        p.round(x, y, 1.03, 1.24, r + 0.012, STEEL, "metal", sides=14)
        p.tube((x, y, 1.13), (x, y + r + 0.13, 1.13), 0.012, STEEL, "metal", 6)
        p.wire([(x + 0.075 * np.cos(a), y + r + 0.13, 1.13 + 0.075 * np.sin(a)) for a in np.linspace(0, 2 * np.pi, 13)], 0.009, RED, "gloss", 5)


@piece(1.8, 0.9)
def hood(p):
    """The steel hood over the fires. It hangs from the ceiling: z 0 is the ceiling."""
    rows = [[(-0.9, 0.45, -0.75), (0.9, 0.45, -0.75), (0.9, -0.45, -0.75), (-0.9, -0.45, -0.75)], [(-0.9, 0.45, -0.60), (0.9, 0.45, -0.60), (0.9, -0.45, -0.60), (-0.9, -0.45, -0.60)], [(-0.55, 0.10, -0.25), (0.55, 0.10, -0.25), (0.55, -0.45, -0.25), (-0.55, -0.45, -0.25)]]
    for low, high in zip(rows, rows[1:]):
        for i in range(4):
            j = (i + 1) % 4
            p.quad(low[j], low[i], high[i], high[j], (0.50, 0.51, 0.52), "metal")
    p.b(-0.55, 0.55, -0.45, 0.10, -0.25, 0, (0.50, 0.51, 0.52), "metal", sides="xXY")
    p.b(-0.88, 0.88, -0.43, 0.43, -0.70, -0.69, (0.12, 0.12, 0.12), "metal", sides="z")
    for x in (-0.45, 0.45):
        p.b(x - 0.2, x + 0.2, 0.05, 0.12, -0.70, -0.695, (1.0, 0.93, 0.82), "lamp", sides="z")


@piece(1.6, 0.12)
def ladles(p):
    """A rail with ladles, sieves and a lid."""
    p.tube((-0.78, 0.03, 1.62), (0.78, 0.03, 1.62), 0.011, STEEL, "metal", 6)
    for k, x in enumerate(np.linspace(-0.68, 0.68, 8)):
        p.tube((x, 0.045, 1.24 + 0.03 * (k % 3)), (x, 0.045, 1.61), 0.006, STEEL, "metal", 5)
        r, z = (0.05, 0.075, 0.06, 0.045)[k % 4], 1.22 + 0.03 * (k % 3)
        p.lathe(x, 0.05, [(0.004, z - r * 0.7), (r * 0.8, z - r * 0.35), (r, z), (r * 0.94, z), (0.004, z - r * 0.55)], (0.46, 0.47, 0.48), "metal", 12)


@piece(0.62, 0.42, 0.5)
def crate(p):
    """Vegetables as they come from the market."""
    blue = (0.04, 0.13, 0.30)
    for x0, x1, y0, y1 in ((-0.30, 0.30, -0.20, -0.18), (-0.30, 0.30, 0.18, 0.20), (-0.30, -0.28, -0.18, 0.18), (0.28, 0.30, -0.18, 0.18)):
        for z in (0.02, 0.12, 0.22):
            p.b(x0, x1, y0, y1, z, z + 0.07, blue, "gloss")
    p.b(-0.28, 0.28, -0.18, 0.18, 0.02, 0.04, blue, "gloss", sides="Z")
    turn = np.random.default_rng(12)
    for k in range(16):
        c = ((0.13, 0.28, 0.05), (0.40, 0.50, 0.25), (0.45, 0.17, 0.02), (0.36, 0.05, 0.03))[int(turn.integers(4))]
        _ball(p, turn.uniform(-0.22, 0.22), turn.uniform(-0.13, 0.13), 0.22 + turn.uniform(0, 0.06), tuple(turn.uniform(0.045, 0.085, 3)), c, "gloss", sides=8, rows=5)


@piece(0.62, 0.72, 1.7)
def tray_cart(p):
    """A cart with trays that go to the counter."""
    for x in (-0.29, 0.29):
        for y in (-0.33, 0.33):
            p.b(x - 0.013, x + 0.013, y - 0.013, y + 0.013, 0.10, 1.70, STEEL, "metal", sides="xXyY")
            _ball(p, x, y, 0.05, 0.05, DARK, "rubber", sides=8, rows=5)
    turn = np.random.default_rng(2)
    for k in range(11):
        z = 0.22 + 0.13 * k
        if turn.random() < 0.8:
            p.pad(-0.27, 0.27, -0.32, 0.34, z, z + 0.025, 0.006, (0.50, 0.51, 0.52), "metal")
            c = ((0.42, 0.24, 0.07), (0.16, 0.26, 0.06), (0.52, 0.45, 0.33))[k % 3]
            p.b(-0.24, 0.24, -0.29, 0.31, z + 0.025, z + 0.045, c, "carpet", sides="xXyYZ")


# ---------------------------------------------------------------- studios

@piece(0.75, 0.95, 0.75)
def potters_wheel(p):
    """The wheel in its basin with a pot on it; the potter sits at -y."""
    p.pad(-0.36, 0.36, -0.10, 0.46, 0.08, 0.50, 0.03, (0.34, 0.36, 0.36), "gloss")
    p.lathe(0, 0.16, [(0.30, 0.50), (0.33, 0.62), (0.32, 0.62), (0.28, 0.51), (0.02, 0.51)], (0.50, 0.50, 0.48), "gloss", 22)
    p.round(0, 0.16, 0.51, 0.60, 0.05, STEEL, "metal", sides=10)
    p.round(0, 0.16, 0.60, 0.62, 0.17, (0.42, 0.42, 0.40), "metal", sides=20)
    p.lathe(0, 0.16, [(0.06, 0.62), (0.075, 0.64), (0.105, 0.70), (0.10, 0.77), (0.075, 0.81), (0.088, 0.84), (0.078, 0.84), (0.066, 0.81), (0.09, 0.76), (0.004, 0.65)], CLAY, "paint", 20, bent=True)
    p.lathe(0.27, 0.33, [(0.045, 0.62), (0.055, 0.72), (0.05, 0.72), (0.004, 0.64)], CHINA, "gloss", 10)
    p.b(0.12, 0.30, -0.32, -0.10, 0.02, 0.06, DARK, "rubber")


@piece(1.15, 1.05, 1.75)
def kiln(p):
    """A kiln for pots, its door ajar and shelves with ware inside."""
    p.b(-0.52, 0.52, -0.50, 0.36, 0.30, 0.42, (0.38, 0.39, 0.38), "metal")
    p.legs(0.46, 0.40, 0.30, DARK, 0.05)
    for x0, x1 in ((-0.52, -0.36), (0.36, 0.52)):
        p.b(x0, x1, -0.50, 0.36, 0.42, 1.62, (0.38, 0.39, 0.38), "metal", sides="xXyY")
        p.b(x0 if x0 > 0 else x1 - 0.002, x0 + 0.002 if x0 > 0 else x1, -0.44, 0.36, 0.42, 1.62, (0.62, 0.55, 0.42), "paint", sides="xX")
    p.b(-0.36, 0.36, -0.50, -0.40, 0.42, 1.62, (0.62, 0.55, 0.42), "paint", sides="yY")
    p.b(-0.52, 0.52, -0.50, 0.36, 1.62, 1.75, (0.38, 0.39, 0.38), "metal")
    for z in (0.42, 0.80, 1.18):
        p.b(-0.33, 0.33, -0.38, 0.28, z, z + 0.02, (0.56, 0.50, 0.40), "paint")
        for i in range(3):
            for y in (-0.22, 0.10):
                s = 0.7 + 0.3 * ((i + int(z * 10)) % 3) / 2
                p.lathe(-0.21 + 0.21 * i, y, [(0.05 * s, z + 0.02), (0.085 * s, z + 0.10 * s), (0.07 * s, z + 0.24 * s), (0.06 * s, z + 0.24 * s), (0.004, z + 0.06)], tuple(c * (0.8 + 0.3 * i) for c in CLAY), "paint", 12)
    p.quad((0.52, 0.36, 0.42), (0.56, 0.52, 0.42), (0.56, 0.52, 1.62), (0.52, 0.36, 1.62), (0.38, 0.39, 0.38), "metal")
    p.b(0.44, 0.52, 0.36, 0.40, 1.0, 1.35, RED, "gloss")


@piece(1.5, 0.45, 1.9)
def clay_shelf(p):
    """Boards with pots that dry: raw clay below, glazed ware above."""
    for x in (-0.73, 0.73):
        for y in (-0.19, 0.19):
            p.b(x - 0.018, x + 0.018, y - 0.018, y + 0.018, 0, 1.9, STEEL, "metal", sides="xXyY")
    turn = np.random.default_rng(21)
    glaze = ((0.20, 0.29, 0.24), (0.06, 0.10, 0.19), (0.50, 0.47, 0.40), (0.12, 0.05, 0.025))
    for k, z in enumerate((0.25, 0.68, 1.10, 1.50)):
        p.b(-0.74, 0.74, -0.21, 0.21, z - 0.025, z, PLY, "timber")
        x = -0.62
        while x < 0.62:
            r, h = turn.uniform(0.045, 0.09), turn.uniform(0.08, 0.26)
            c = tuple(v * turn.uniform(0.8, 1.6) for v in CLAY) if k < 2 else glaze[int(turn.integers(4))]
            p.lathe(x, turn.uniform(-0.07, 0.07), [(r * 0.6, z), (r, z + h * 0.45), (r * 0.62, z + h * 0.85), (r * 0.74, z + h), (r * 0.6, z + h), (0.004, z + h * 0.7)], c, "paint" if k < 2 else "gloss", bent=True)
            x += 2 * r + turn.uniform(0.02, 0.07)


@piece(1.6, 1.0, 1.25)
def etching_press(p):
    """Two rollers, a bed of steel and the star that one turns."""
    for x in (-0.42, 0.42):
        p.b(x - 0.05, x + 0.05, -0.16, 0.16, 0, 1.18, (0.05, 0.13, 0.10), "gloss")
        p.round(x, 0, 1.18, 1.25, 0.035, STEEL, "metal", sides=8)
    for z, r in ((0.72, 0.09), (0.93, 0.10)):
        p.tube((-0.40, 0, z), (0.40, 0, z), r, STEEL, "metal", 18)
    p.b(-0.36, 0.36, -0.50, 0.50, 0.81, 0.83, PALE, "metal")
    p.pad(-0.30, 0.30, -0.42, 0.20, 0.83, 0.85, 0.006, (0.55, 0.52, 0.44), "carpet")
    p.lying(-0.20, 0.20, -0.40, -0.12, 0.8505, "art", 10)
    p.tube((0.47, 0, 0.93), (0.60, 0, 0.93), 0.025, STEEL, "metal", 8)
    for a in np.arange(6) * np.pi / 3:
        p.tube((0.58, 0, 0.93), (0.58, 0.40 * np.sin(a), 0.93 + 0.30 * np.cos(a)), 0.012, STEEL, "metal", 6)
        _ball(p, 0.58, 0.40 * np.sin(a), 0.93 + 0.30 * np.cos(a), 0.022, WALNUT, "gloss", sides=8, rows=5)


@piece(1.1, 1.1, 1.3)
def still_life(p):
    """A box under a cloth with plaster solids, a jug and fruit."""
    p.b(-0.45, 0.45, -0.45, 0.45, 0, 0.72, PLY, "timber")
    s = np.array([-1, -0.9, -0.8, -0.5, 0, 0.5, 0.8, 0.9, 1])
    out = lambda a: float(np.clip(a / 0.8, -1, 1) * 0.462 + 0.03 * np.sign(a) * max(abs(a) - 0.8, 0) / 0.2)
    fall = lambda x, y: 0.724 - max(abs(x) - 0.8, abs(y) - 0.8, 0) * (1.5 + 0.5 * np.sin(8 * x + 5 * y))
    p.skin([[(out(x), out(y), fall(x, y)) for x in s] for y in s], 0.0, (0.30, 0.07, 0.05), "carpet")
    plaster = (0.70, 0.69, 0.66)
    p.b(-0.32, -0.08, 0.05, 0.29, 0.73, 0.97, plaster, "paint")
    _ball(p, 0.16, 0.12, 0.85, 0.125, plaster, "paint", sides=20, rows=12)
    p.lathe(-0.10, -0.18, [(0.12, 0.73), (0.004, 1.06)], plaster, "paint", 20)
    p.lathe(0.02, 0.34, [(0.06, 0.73), (0.10, 0.84), (0.09, 0.96), (0.045, 1.04), (0.06, 1.12), (0.05, 1.12), (0.035, 1.04)], (0.10, 0.17, 0.22), "gloss", 18)
    for x, y, c in ((0.28, -0.20, (0.45, 0.17, 0.02)), (0.18, -0.27, (0.42, 0.045, 0.02)), (0.34, -0.08, (0.30, 0.34, 0.05))):
        _ball(p, x, y, 0.768, 0.042, c, "gloss", sides=12, rows=7)


@piece(0.5, 0.5, 1.75)
def plaster_head(p):
    """A cast that everybody has drawn once: a head without a face, on a column."""
    p.b(-0.17, 0.17, -0.17, 0.17, 0, 1.12, WHITE, "paint")
    rows = [(1.12, 0.10, 0.09, 0), (1.17, 0.13, 0.10, 0), (1.24, 0.075, 0.072, 0.0), (1.30, 0.064, 0.070, 0.012), (1.345, 0.074, 0.092, 0.024), (1.40, 0.086, 0.108, 0.02), (1.47, 0.092, 0.114, 0.006), (1.54, 0.088, 0.112, -0.004), (1.60, 0.068, 0.09, -0.01), (1.635, 0.03, 0.045, -0.012), (1.64, 0.001, 0.001, -0.012)]
    a = np.linspace(0, 2 * np.pi, 18, endpoint=False)
    p.skin([[(w * np.cos(t), y + d * np.sin(t), z) for t in a] for z, w, d, y in rows], 0.0, (0.68, 0.67, 0.64), "paint", 0, closed=True)
    p.skin([[(-0.014, 0.124, 1.43), (0.0, 0.152, 1.425), (0.014, 0.124, 1.43)], [(-0.009, 0.118, 1.49), (0.0, 0.128, 1.493), (0.009, 0.118, 1.49)]], 0.004, (0.68, 0.67, 0.64), "paint")


# ---------------------------------------------------------------- the rooms

def clinic(p) -> None:
    """Either somebody is examined here, or he only talks."""
    if "談" in p.room.label or "諮" in p.room.label:
        c = np.array([(p.x0 + p.x1) / 2, (p.y0 + p.y1) / 2])
        flat = p.wide > p.deep
        p.put("rug", *c, 90 * flat, loose=True)
        for s in (-1, 1):
            p.put("armchair", *(c + np.array([s * 1.05, 0] if flat else [0, s * 1.05])), (270 if s > 0 else 90) if flat else (180 if s > 0 else 0), p.style["cloth"])
        if p.put("low_table", *c, 0):
            p.put("tissue", *(c + (0.15, 0.05)), 20, z=0.42, loose=True)
        p.spot("bookcase"), p.spot("plant"), p.spot("plant"), p.hang("small_picture"), p.hang("small_picture")
        return
    side, other = ("left", "right") if p.chance(0.5) else ("right", "left")
    long = p.edge(side)
    p.against("couch", side, long - 0.5) if p.wide < 3.0 else p.put("couch", p.x0 + 0.42 if side == "left" else p.x1 - 0.42, p.y1 - 1.05, 180)
    x = p.x0 + 1.25 if side == "left" else p.x1 - 1.25
    p.put("folding_screen", x + (0.1 if side == "left" else -0.1), p.y1 - 1.3, 90 if side == "left" else 270) if p.wide > 3.2 else None
    x, y, look = (p.x1 - 0.9, p.y0 + p.deep * 0.48, 90) if other == "right" else (p.x0 + 0.9, p.y0 + p.deep * 0.48, 270)
    s = 1 if other == "right" else -1
    if p.put("desk", x, y, look, p.style["top"]):
        p.put("computer", x + 0.05 * s, y + 0.2, look, z=0.745, loose=True)
        p.put("office_chair", x - 0.62 * s, y, look, p.style["cloth"], loose=True)
        p.put("stool", x - 0.3 * s, y - 1.0, 0, DARK)
    p.against("drug_cabinet", "far", p.edge("far") - 0.6 if side == "left" else 0.6), p.spot("scales"), p.spot("basin")
    p.hang("eye_chart"), p.spot(p.pick(["wheelchair", "skeleton", "cabinet"]))


def guard(p) -> None:
    p.against("monitor_wall", "far", p.wide / 2) or p.against("monitor_wall", "left", p.deep / 2)
    x, y = (p.x0 + p.x1) / 2, p.y1 - 1.35
    if p.put("desk", x, y, 0, p.style["top"]):
        p.put("computer", x + 0.3, y, 0, z=0.745, loose=True), p.put("mug", x - 0.4, y, 0, p.pick([RED, (0.5, 0.5, 0.48)]), z=0.745, loose=True)
        p.put("office_chair", x, y - 0.65, 8, p.style["cloth"], loose=True)
    p.hang("key_board"), p.hang("jacket"), p.row("lockers", "left", 0.9, most=2), p.row("fountain", "right", 0.9, most=1)
    p.spot("sofa"), p.spot("electric_pot"), p.spot("umbrellas"), p.spot("kettle") if p.chance(0.3) else None


def plant(p) -> None:
    """Water, cold, or current."""
    kind = ["water", "cold", "current"][(p.storey.level.index + p.storey.level.rooms.index(p.room)) % 3]
    nx, ny = max(1, int((p.wide - 1.2) // (3.6 if kind != "water" else 2.6))), max(1, int((p.deep - 1.8) // 2.6))
    for i in range(min(nx, 6)):
        for j in range(min(ny, 4)):
            x, y = p.x0 + 0.7 + (p.wide - 1.2) * (i + 0.5) / nx, p.y0 + 1.2 + (p.deep - 1.8) * (j + 0.5) / ny
            {"water": lambda: p.put("tank", x, y, 0, (0.42, 0.44, 0.45)) if p.high > 2.9 and (i + j) % 3 == 1 else p.put("pump", x, y, 0),
             "cold": lambda: p.put("chiller", x, y, 0) if (i + j) % 2 == 0 and p.high > 2.4 else p.put("pump", x, y, 0),
             "current": lambda: p.put("generator", x, y, 0) if (i + j) % 2 == 0 else p.put("switchboard", x, y, 0)}[kind]()
    p.row("switchboard", "left", 1.3, most=2 if kind != "current" else 9)
    if kind == "current":
        p.row("switchboard", "far", 0.6)
    tall = (1, 1, p.high / 3.0)
    for _ in range(0 if kind == "current" else 2 + int(p.shape.area / 40)):
        s = p.pick(["far", "right", "left"])
        p.against("riser", s, p.turn.uniform(0.4, max(0.41, p.edge(s) - 0.4)), scale=tall)
    y = p.y0 + p.deep * 0.72
    for x in np.arange(p.x0 + 0.5, p.x1 - 0.45, 1.0):  # along the ceiling
        p.put("pipes" if kind != "current" else "cable_tray", x, y, 0, z=p.high, loose=True)
    p.spot("workbench"), p.spot("ladder"), p.hang("warning"), p.hang("warning"), p.spot("mop_bucket")


def kitchen(p) -> None:
    p.row("range", "far", 0.3, p.wide - 0.3)
    for x in np.arange(p.x0 + 1.2, p.x1 - 0.9, 1.8):
        p.put("hood", x, p.y1 - 0.5, 180, z=p.high, scale=(1, 1, max(1.0, (p.high - 1.95) / 0.75)), loose=True)
    p.row("sink", "left", 1.2, most=3), p.row("pot_shelf", "left", 1.2, most=2, gap=0.1)
    p.row("cold_store", "right", 1.2, most=2, gap=0.05), p.row("pot_shelf", "right", 1.2, most=2, gap=0.1)
    n = int((p.wide - 2.8) // 2.0)
    for k in range(n):
        for y in np.arange(p.y0 + 2.2, p.y1 - 1.9, 1.7):
            p.put("steel_table", p.x0 + 1.4 + (p.wide - 2.8) * (k + 0.5) / n, y, 0)
    p.hang("ladles"), p.hang("ladles"), p.hang("coats"), p.spot("tray_cart"), p.spot("tray_cart"), p.spot("mop_bucket")
    for _ in range(3):
        p.spot("crate")


def changing(p) -> None:
    p.row("basin", "door", 0.2, p.wide - 0.2, most=2)
    p.row("lockers", "left", 1.2), p.row("lockers", "right", 1.2)
    p.row("shower", "far", 0.6, p.wide - 0.6, middle=True)
    for y in np.arange(p.y0 + 1.9, p.y1 - 1.9, 1.7):
        if p.put("bench", (p.x0 + p.x1) / 2, y, 90):
            p.put(p.pick(["bag", "bottle", "shoes"]), (p.x0 + p.x1) / 2, y + p.turn.uniform(-0.4, 0.4), p.turn.uniform(0, 360), p.pick([RED, (0.05, 0.12, 0.30), (0.05, 0.05, 0.05)]), z=0.45, loose=True)
    p.hang("towels"), p.hang("mirror"), p.hang("warning"), p.spot("mop_bucket")


def guest(p) -> None:
    from .furnish import SHEETS
    side, other = ("left", "right") if p.chance(0.5) else ("right", "left")
    sheets, twin = p.pick(SHEETS), p.chance(0.5) and p.deep > 4.4
    for k, s in enumerate((0.7, 2.35) if twin else (1.5,)):  # two beds or a wide one
        x = p.x0 + 1.06 if side == "left" else p.x1 - 1.06
        p.put("bed", x, p.y1 - s, 90 if side == "left" else 270, sheets) if twin else p.against("double_bed", side, p.deep - s, sheets)
    if p.against("bedside", side, p.deep - (1.52 if twin else 2.7)):
        p.put("desk_lamp", p.x0 + 0.24 if side == "left" else p.x1 - 0.24, p.y1 - (1.52 if twin else 2.7), 0, z=0.5, loose=True)
    p.against("home_screen", other, p.deep - 1.4), p.against("small_fridge", other, p.deep - 2.6)
    p.against("wardrobe", other, 1.9), p.spot("suitcase")
    if p.put("low_table", (p.x0 + p.x1) / 2 + (0.9 if side == "left" else -0.9), p.y1 - 0.6, 0):
        p.put("tea_set", (p.x0 + p.x1) / 2 + (0.9 if side == "left" else -0.9), p.y1 - 0.6, 0, z=0.42, loose=True)
    p.spot("armchair", p.style["cloth"]), p.fixtures()


def art(p) -> None:
    """Drawing, pots or prints."""
    kind = ["drawing", "pots", "prints"][(p.storey.level.index * 2 + p.storey.level.rooms.index(p.room)) % 3]
    if "陶" in p.room.label or "陶" in p.storey.house.name:
        kind = "pots"
    if "版畫" in p.room.label:
        kind = "prints"
    p.against("sink", "far", 0.8), p.against("sink", "far", 2.1)
    if kind == "drawing":
        n = max(3, min(14, int(p.wide * p.deep / 6)))
        c, r = np.array([(p.x0 + p.x1) / 2, (p.y0 + p.y1) / 2 + 0.3]), np.array([p.wide / 2 - 1.3, p.deep / 2 - 1.4])
        p.put("still_life", *c, 0)
        for k in range(n):
            a = 2 * np.pi * k / n
            d = np.array([np.sin(a), np.cos(a)])
            if min(r) > 1.2 and p.put("easel", *(c + d * r), round(np.degrees(np.arctan2(*d)) / 90) * 90):
                p.put("stool", *(c + d * r + d * 0.62), 0, (0.30, 0.19, 0.11))
        p.spot("plaster_head"), p.spot("plaster_head"), p.spot("skeleton"), p.row("cabinet", "left", 1.2, most=2)
    elif kind == "pots":
        p.row("clay_shelf", "left", 1.2, most=3, gap=0.05), p.against("kiln", "right", p.deep - 0.8), p.row("clay_shelf", "right", 1.2, most=2, gap=0.05)
        nx, ny = max(1, int((p.wide - 2.2) // 2.1)), max(1, int((p.deep - 2.4) // 2.3))
        for i in range(nx):
            for j in range(ny):
                x, y = p.x0 + 1.1 + (p.wide - 2.2) * (i + 0.5) / nx, p.y0 + 1.5 + (p.deep - 2.4) * (j + 0.5) / ny
                if (i + j) % 3 == 2:
                    p.put("workbench", x, y, 0)
                elif p.put("potters_wheel", x, y, 0):
                    p.put("stool", x, y - 0.55, 0, (0.30, 0.19, 0.11), loose=True)
        p.spot("bins"), p.spot("mop_bucket")
    else:
        c = np.array([(p.x0 + p.x1) / 2, (p.y0 + p.y1) / 2])
        p.put("etching_press", *(c + (p.wide * 0.25, 0)), 0, gap=0.5)
        for x in np.arange(p.x0 + 1.6, c[0] + p.wide * 0.1, 2.4):
            for y in np.arange(p.y0 + 1.9, p.y1 - 1.6, 2.0):
                if p.put("table", x, y, 0, p.style["top"]):
                    for s in (-0.4, 0.4):
                        p.put("papers", x + s, y, p.turn.uniform(-20, 20), z=0.745, loose=True)
        p.row("store_shelf", "right", 1.2, most=2), p.row("cabinet", "left", 1.2, most=3)
        for _ in range(6):
            p.hang("tall_picture"), p.hang("sheet")
    for _ in range(4):
        p.hang(p.pick(["small_picture", "picture", "tall_picture"]))


MAKE = {"clinic": clinic, "guard": guard, "plant": plant, "kitchen": kitchen, "changing": changing, "guest": guest, "art": art}
