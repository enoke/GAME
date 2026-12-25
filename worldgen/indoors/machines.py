"""Machines and stores: what stands in laboratories, workshops, plant rooms, behind doors that say 儲藏室, in kitchens and shops.

The same rules as in pieces.py hold.
"""

from __future__ import annotations

import numpy as np
from shapely.geometry import Polygon

from .fabric import _cut
from .pieces import ANY, BEECH, BLUE, DARK, GREEN, GREY, OAK, ORANGE, PLY, RED, STEEL, WHITE, YELLOW, _slab, clear, piece

GLAZE = [(0.42, 0.44, 0.44), (0.24, 0.09, 0.02), (0.50, 0.50, 0.47), (0.24, 0.09, 0.02), (0.07, 0.17, 0.33), (0.36, 0.40, 0.40)]
PALE, CARD, LIGHT = (0.50, 0.51, 0.50), (0.36, 0.23, 0.12), (0.56, 0.57, 0.56)


def _jars(p, x0: float, x1: float, y: float, z: float, turn, lot: float = 0.75, high: float = 0.22) -> None:
    """Bottles with shoulders, caps and labels, boxes between them, as they were put back."""
    x = x0
    while x < x1 - 0.09:
        r = turn.uniform(0.026, 0.046)
        if turn.random() < lot:
            h, a, c = turn.uniform(0.55, 1.0) * high, y + turn.uniform(-0.02, 0.02), GLAZE[int(turn.integers(len(GLAZE)))]
            if turn.random() < 0.16:
                p.b(x, x + 2 * r + 0.03, a - 0.045, a + 0.045, z, z + h * 0.55, [(0.10, 0.24, 0.44), (0.56, 0.55, 0.50), (0.14, 0.32, 0.20)][int(turn.integers(3))], sides="xXyYZ")
            else:
                p.round(x + r, a, z, z + h * 0.62, r, c, "gloss", sides=8, top=False)
                p.round(x + r, a, z + h * 0.62, z + h * 0.80, r, c, "gloss", sides=8, r1=r * 0.42, top=False)
                p.round(x + r, a, z + h * 0.78, z + h, r * 0.48, [(0.05, 0.05, 0.055), (0.55, 0.55, 0.53), (0.40, 0.05, 0.03), (0.05, 0.14, 0.36)][int(turn.integers(4))], sides=6)
                if h > 0.13:
                    p.round(x + r, a, z + h * 0.16, z + h * 0.48, r + 0.0008, (0.60, 0.60, 0.56), sides=8, top=False)
        x += 2 * r + turn.uniform(0.004, 0.05)


def _doors(p, x0: float, x1: float, count: int, y: float, z0: float, z1: float, colour=LIGHT, drawers=()) -> None:
    """Fronts of a base unit with handles; those named in drawers are cut into three."""
    w = (x1 - x0) / count
    for k in range(count):
        a, b = x0 + k * w + 0.008, x0 + (k + 1) * w - 0.008
        parts = [(z0, z0 + (z1 - z0) * 0.40), (z0 + (z1 - z0) * 0.40, z0 + (z1 - z0) * 0.72), (z0 + (z1 - z0) * 0.72, z1)] if k in drawers else [(z0, z1)]
        for c, d in parts:
            p.b(a, b, y, y + 0.018, c + 0.006, d - 0.006, colour, "metal", sides="xXYzZ")
            if k in drawers:
                p.b((a + b) / 2 - 0.06, (a + b) / 2 + 0.06, y + 0.018, y + 0.036, d - 0.05, d - 0.038, DARK, "metal", sides="xXYzZ")
            else:
                s = a + 0.03 if k % 2 else b - 0.03
                p.b(s - 0.006, s + 0.006, y + 0.018, y + 0.036, d - 0.20, d - 0.07, DARK, "metal", sides="xXYzZ")


def _wheel(p, c, r: float, way, colour=STEEL, spokes: int = 3) -> None:
    """A handwheel on its axle; way is the axle."""
    c, way = np.asarray(c, float), np.asarray(way, float)
    side = np.cross(way, (0, 0, 1.0)) if abs(way[2]) < 0.9 else np.array([1.0, 0, 0])
    side /= np.linalg.norm(side)
    up = np.cross(side, way)
    a = np.linspace(0, 2 * np.pi, 11)
    p.wire([c + r * (np.cos(t) * side + np.sin(t) * up) for t in a], 0.009, colour, "metal", 4)
    for t in np.arange(spokes) * 2 * np.pi / spokes + 0.4:
        p.tube(c, c + r * (np.cos(t) * side + np.sin(t) * up), 0.006, colour, "metal", 4)
    p.tube(c + r * side, c + r * side + way * 0.06, 0.010, DARK, "rubber", 5)


def _dial(p, x: float, y: float, z: float, r: float) -> None:
    p.tube((x, y, z), (x, y + 0.012, z), r, DARK, "metal", 12)
    a = np.linspace(0, 2 * np.pi, 13)[:-1]
    p.add([(x + r * 0.86 * np.cos(t), y + 0.0125, z + r * 0.86 * np.sin(t)) for t in a], [[0, k + 1, k] for k in range(1, 11)], (0.62, 0.62, 0.58), "gloss")
    p.quad((x + 0.004, y + 0.0135, z), (x - 0.004, y + 0.0135, z), (x - r * 0.6, y + 0.0135, z + r * 0.4), (x - r * 0.6 + 0.004, y + 0.0135, z + r * 0.4 + 0.004), RED, "paint")


# ---------------------------------------------------------------- laboratories

def _lab_bench(p, seed: int) -> None:
    turn = np.random.default_rng(seed)
    p.pad(-0.9, 0.9, -0.37, 0.37, 0.862, 0.90, 0.007, (0.055, 0.058, 0.06), "gloss")
    p.b(-0.9, 0.9, -0.36, 0.30, 0.10, 0.86, PALE, "metal", sides="xXYz")
    p.b(-0.88, 0.88, -0.36, 0.25, 0, 0.10, DARK, "rubber", sides="xXY")
    _doors(p, -0.89, 0.89, 4, 0.30, 0.11, 0.85, drawers=(int(turn.integers(4)),))
    p.b(-0.9, 0.9, -0.37, -0.34, 0.90, 1.06, PALE, "metal", sides="xXYZ")
    for x in np.arange(-0.70, 0.75, 0.35):  # sockets along the wall
        p.b(x - 0.05, x + 0.05, -0.34, -0.333, 0.95, 1.02, (0.62, 0.62, 0.60), "gloss", sides="xXYZ")
    for z in (1.35, 1.70):
        p.b(-0.9, 0.9, -0.37, -0.12, z, z + 0.02, PALE, "metal")
        p.b(-0.9, 0.9, -0.125, -0.12, z + 0.02, z + 0.05, STEEL, "metal", sides="yYZ")  # keeps bottles from walking off
        _jars(p, -0.86, 0.86, -0.24, z + 0.02, turn, 0.72)
    for x in (-0.89, 0.0, 0.89):
        p.b(x - 0.012, x + 0.012, -0.37, -0.345, 0.90, 1.98, STEEL, "metal")


@piece(1.8, 0.75, 0.9)
def lab_bench(p):
    """Bench against a wall with two shelves above."""
    _lab_bench(p, 5)


@piece(1.8, 0.75, 0.9)
def lab_bench_b(p):
    _lab_bench(p, 31)


@piece(2.4, 1.5, 0.9)
def lab_island(p):
    """Double bench with a rack of bottles along its middle."""
    turn = np.random.default_rng(6)
    p.pad(-1.2, 1.2, -0.75, 0.75, 0.862, 0.90, 0.007, (0.055, 0.058, 0.06), "gloss")
    p.b(-1.18, 1.18, -0.66, 0.66, 0.10, 0.86, PALE, "metal", sides="xXyYz")
    p.b(-1.14, 1.14, -0.60, 0.60, 0, 0.10, DARK, "rubber", sides="xXyY")
    for s in (-1, 1):
        for k in range(5):
            x = -0.94 + 0.47 * k
            y0, y1 = sorted((s * 0.66, s * 0.678))
            for z0, z1 in ((0.12, 0.84),) if (k + s) % 3 else ((0.12, 0.42), (0.43, 0.66), (0.67, 0.84)):
                p.b(x - 0.225, x + 0.225, y0, y1, z0, z1 - 0.008, LIGHT, "metal")
                y2, y3 = sorted((s * 0.678, s * 0.70))
                p.b(x - 0.06, x + 0.06, y2, y3, z1 - 0.06, z1 - 0.046, DARK, "metal")
    for z in (1.25, 1.60):
        p.b(-1.15, 1.15, -0.17, 0.17, z, z + 0.02, STEEL, "metal")
        for s in (-1, 1):
            _jars(p, -1.10, 1.10, s * 0.09, z + 0.02, turn, 0.62)
    for x in (-1.12, 0.0, 1.12):
        p.b(x - 0.02, x + 0.02, -0.02, 0.02, 0.90, 1.88, STEEL, "metal")
    for x in (-0.6, 0.6):  # sockets and gas taps
        p.pad(x - 0.13, x + 0.13, -0.06, 0.06, 0.90, 1.00, 0.01, PALE, "metal")
        for s in (-1, 1):
            p.wire([(x + 0.25, s * 0.02, 0.90), (x + 0.25, s * 0.02, 1.02), (x + 0.25, s * 0.10, 1.02)], 0.009, (0.42, 0.32, 0.06), "metal", 5)
    p.pad(0.92, 1.12, -0.12, 0.12, 0.896, 0.905, 0.004, (0.20, 0.205, 0.21), "metal")
    p.wire([(1.02, 0, 0.9), (1.02, 0, 1.20), (1.02, 0.05, 1.25), (1.02, 0.12, 1.20)], 0.011, STEEL)


@piece(1.5, 0.85, 2.3)
def fume_hood(p):
    """The sash half open, a stand and bottles behind it."""
    turn = np.random.default_rng(12)
    p.b(-0.75, 0.75, -0.42, 0.34, 0, 0.86, PALE, "metal", sides="xXY")
    p.pad(-0.75, 0.75, -0.42, 0.42, 0.84, 0.89, 0.01, (0.10, 0.105, 0.11), "gloss")
    p.b(-0.75, -0.64, -0.42, 0.38, 0.89, 2.3, PALE, "metal")
    p.b(0.64, 0.75, -0.42, 0.38, 0.89, 2.3, PALE, "metal")
    p.b(-0.64, 0.64, -0.42, -0.36, 0.89, 2.0, (0.52, 0.53, 0.52), "metal", sides="Y")
    p.b(-0.64, 0.64, -0.42, 0.38, 1.98, 2.3, PALE, "metal", sides="YzZ")
    p.b(-0.45, 0.45, 0.10, 0.18, 1.965, 1.98, (0.70, 0.70, 0.66), "lamp", sides="xXyYz")
    for x0, x1 in ((-0.64, 0.64),):
        p.quad((x1, 0.30, 1.42), (x0, 0.30, 1.42), (x0, 0.30, 1.98), (x1, 0.30, 1.98), (0.16, 0.19, 0.19), "gloss")
        p.b(x0, x1, 0.285, 0.33, 1.39, 1.43, STEEL, "metal")
    _jars(p, -0.58, 0.10, -0.24, 0.89, turn, 0.8, 0.26)
    p.round(0.36, -0.10, 0.89, 0.905, 0.10, GREY, "metal", sides=10)
    p.tube((0.36, -0.16, 0.90), (0.36, -0.16, 1.55), 0.008, STEEL)
    p.wire([(0.36, -0.16, 1.30), (0.36, -0.06, 1.30)], 0.006, STEEL)
    p.round(0.36, -0.04, 1.12, 1.20, 0.05, (0.36, 0.42, 0.42), "gloss", sides=10, r1=0.06, bottom=True, top=False)
    p.round(0.36, -0.04, 1.20, 1.34, 0.06, (0.36, 0.42, 0.42), "gloss", sides=10, r1=0.018)
    _doors(p, -0.74, 0.74, 2, 0.34, 0.06, 0.82, (0.52, 0.42, 0.10))
    p.front(-0.60, -0.40, 0.359, 0.45, 0.55, "label", 2)
    p.b(0.655, 0.735, 0.381, 0.388, 1.30, 1.62, DARK, "gloss", sides="xXYzZ")
    p.front(0.66, 0.73, 0.3885, 1.52, 1.60, "screen", 5, "screen", (0.0, 0.5, 0.0, 0.6))
    p.front(-0.12, 0.12, 0.3805, 2.06, 2.22, "sign", 0)
    p.round(0, 0, 2.3, 3.0, 0.14, STEEL, "metal", sides=12, top=False)
    p.round(0, 0, 2.55, 2.58, 0.155, STEEL, "metal", sides=12)


@piece(1.2, 0.65, 0.9)
def sink(p):
    """Steel basin with a tall tap, a rack for what dries beside it."""
    p.b(-0.6, 0.6, -0.32, 0.30, 0.08, 0.82, PALE, "metal", sides="xXY")
    p.b(-0.57, 0.57, -0.30, 0.25, 0, 0.08, DARK, "rubber", sides="xXY")
    _doors(p, -0.59, 0.59, 2, 0.30, 0.09, 0.80)
    p.b(-0.6, 0.6, -0.32, 0.32, 0.82, 0.88, STEEL, "metal", sides="xXyYz")
    for a, b, c, d in ((-0.6, 0.6, -0.32, -0.20), (-0.6, 0.6, 0.24, 0.32), (-0.6, -0.42, -0.20, 0.24), (0.20, 0.6, -0.20, 0.24)):
        p.quad((a, c, 0.88), (b, c, 0.88), (b, d, 0.88), (a, d, 0.88), STEEL, "metal")
    p.quad((-0.42, -0.20, 0.66), (0.20, -0.20, 0.66), (0.20, 0.24, 0.66), (-0.42, 0.24, 0.66), (0.24, 0.245, 0.25), "metal")
    p.quad((0.20, -0.2, 0.66), (-0.42, -0.2, 0.66), (-0.42, -0.2, 0.88), (0.20, -0.2, 0.88), GREY, "metal")
    p.quad((-0.42, -0.2, 0.66), (-0.42, 0.24, 0.66), (-0.42, 0.24, 0.88), (-0.42, -0.2, 0.88), GREY, "metal")
    p.quad((0.20, 0.24, 0.66), (0.20, -0.2, 0.66), (0.20, -0.2, 0.88), (0.20, 0.24, 0.88), GREY, "metal")
    p.wire([(-0.11, -0.26, 0.88), (-0.11, -0.26, 1.18), (-0.11, -0.20, 1.24), (-0.11, -0.10, 1.24), (-0.11, -0.06, 1.17)], 0.013, STEEL, "metal", 6)
    p.tube((-0.05, -0.26, 0.93), (0.02, -0.26, 0.97), 0.008, STEEL)
    for k in range(6):  # drying rack
        x = 0.27 + 0.05 * k
        p.wire([(x, -0.17, 0.885), (x, -0.17, 1.0), (x, 0.20, 1.0), (x, 0.20, 0.885)], 0.003, STEEL, "metal", 3)
    p.round(0.34, 0.08, 0.90, 1.02, 0.035, (0.40, 0.43, 0.43), "gloss", sides=8)
    p.round(-0.52, -0.25, 0.88, 1.04, 0.030, (0.10, 0.34, 0.20), "gloss", sides=8, r1=0.024)
    p.tube((-0.52, -0.25, 1.04), (-0.52, -0.25, 1.08), 0.006, WHITE, "gloss")


@piece(0.5, 0.5, 1.6)
def gas_bottle(p):
    """Steel bottle on a chain with its gauges."""
    p.round(0, 0, 0.02, 1.25, 0.115, ANY, "gloss", 1, sides=14, top=False)
    p.round(0, 0, 1.25, 1.36, 0.115, ANY, "gloss", 1, sides=14, r1=0.085, top=False)
    p.round(0, 0, 1.36, 1.43, 0.085, ANY, "gloss", 1, sides=14, r1=0.035)
    p.round(0, 0, 1.43, 1.53, 0.022, (0.40, 0.30, 0.07), "metal", sides=6)
    _wheel(p, (0, 0, 1.55), 0.035, (0, 0, 1.0), DARK)
    p.tube((0, 0, 1.49), (0.12, 0.03, 1.49), 0.014, (0.40, 0.30, 0.07), "metal")
    for x, z in ((0.07, 1.55), (0.13, 1.55)):
        p.tube((x, 0.02, 1.49), (x, 0.02, z), 0.006, (0.40, 0.30, 0.07), "metal")
        _dial(p, x, 0.02, z + 0.02, 0.028)
    p.wire([(0.13, 0.03, 1.48), (0.17, 0.02, 1.30), (0.16, -0.10, 1.10), (0.18, -0.20, 1.30)], 0.006, (0.35, 0.10, 0.04), "rubber", 4)
    p.b(-0.2, 0.2, -0.24, -0.20, 0.83, 0.90, STEEL, "metal")
    a = np.linspace(-0.3, np.pi + 0.3, 12)
    p.wire([(-0.2, -0.2, 0.87), *[(0.122 * np.cos(np.pi - t), 0.122 * np.sin(t), 0.86) for t in a], (0.2, -0.2, 0.87)], 0.006, STEEL, "metal", 4)
    p.front(-0.045, 0.045, 0.1165, 0.98, 1.05, "label", 2)


@piece(0.6, 0.9, 2.0)
def rack(p):
    """Server rack: drives, switches with a bush of cables, blinking lights."""
    turn = np.random.default_rng(7)
    p.b(-0.3, 0.3, -0.45, 0.40, 0.04, 2.0, DARK, "metal", sides="xXyzZ")
    p.b(-0.3, -0.255, 0.38, 0.44, 0.04, 2.0, DARK, "metal")
    p.b(0.255, 0.3, 0.38, 0.44, 0.04, 2.0, DARK, "metal")
    p.b(-0.255, 0.255, 0.30, 0.44, 1.93, 2.0, DARK, "metal")
    p.b(-0.255, 0.255, 0.05, 0.36, 0.04, 1.93, (0.004, 0.004, 0.005), "rubber", sides="Y")
    for x in (-0.26, 0.26):
        for y in (-0.38, 0.34):
            p.tube((x, y, 0), (x, y, 0.04), 0.022, DARK, "rubber", 6)
    for z in np.arange(0.3, 1.8, 0.10):  # holes in the back door
        p.b(-0.20, 0.20, -0.453, -0.45, z, z + 0.03, (0.012, 0.012, 0.014), "rubber", sides="y")
    z = 0.10
    while z < 1.86:
        what = turn.random()
        high = 0.044 if what < 0.35 else 0.088 if what < 0.85 else 0.176
        tone = [(0.09, 0.092, 0.10), (0.05, 0.052, 0.056), (0.30, 0.31, 0.32)][int(turn.integers(3))]
        if turn.random() < 0.88:
            p.b(-0.24, 0.24, 0.36, 0.40, z, z + high - 0.004, tone, "metal", sides="xXYzZ")
            if what < 0.35:  # a switch: two rows of sockets with cables
                for x in np.arange(-0.20, 0.13, 0.024):
                    p.b(x, x + 0.015, 0.40, 0.4015, z + 0.010, z + 0.028, (0.004, 0.004, 0.005), "rubber", sides="Y")
                    if turn.random() < 0.55:
                        c = [(0.05, 0.14, 0.40), (0.05, 0.14, 0.40), (0.42, 0.30, 0.03), (0.40, 0.40, 0.38), (0.05, 0.28, 0.12)][int(turn.integers(5))]
                        p.wire([(x + 0.007, 0.40, z + 0.02), (x + 0.007, 0.43, z + 0.015), (min(x + 0.14, 0.235), 0.435, z - turn.uniform(0.03, 0.10)), (0.245, 0.42, z - 0.16)], 0.0028, c, "rubber", 3)
            else:
                n = 12 if high < 0.1 else 8
                for k in range(n):  # drives
                    x = -0.225 + 0.40 * k / n
                    p.b(x, x + 0.40 / n - 0.005, 0.40, 0.4035, z + 0.008, z + high - 0.014, (0.025, 0.026, 0.03), "gloss", sides="Y")
            for x in (0.195, 0.212, 0.229):
                c = (0.05, 0.6, 0.15) if turn.random() < 0.7 else (0.05, 0.2, 0.7) if turn.random() < 0.6 else (0.7, 0.35, 0.03)
                p.quad((x + 0.005, 0.4042, z + 0.016), (x - 0.005, 0.4042, z + 0.016), (x - 0.005, 0.4042, z + 0.026), (x + 0.005, 0.4042, z + 0.026), c, "lamp")
        z += high


@piece(1.0, 0.7, 1.5)
def instrument(p):
    """A closed apparatus with a panel, a window and a computer on top."""
    p.pad(-0.5, 0.5, -0.35, 0.31, 0.12, 0.70, 0.015, (0.20, 0.22, 0.25), "metal")
    p.pad(-0.5, 0.5, -0.35, 0.33, 0.70, 1.45, 0.025, (0.56, 0.57, 0.56), "gloss")
    p.legs(0.42, 0.26, 0.12, DARK, 0.05)
    p.pad(-0.42, 0.02, 0.325, 0.345, 0.82, 1.34, 0.008, (0.16, 0.18, 0.19), "gloss")
    p.b(-0.36, -0.04, 0.345, 0.348, 0.90, 1.26, (0.05, 0.09, 0.10), "gloss", sides="Y")
    p.b(-0.02, 0.0, 0.345, 0.38, 0.95, 1.20, STEEL, "metal")
    p.front(0.12, 0.42, 0.3312, 1.10, 1.30, "screen", 9, "screen")
    for k, c in enumerate((RED, GREEN, YELLOW)):
        p.tube((0.16 + 0.07 * k, 0.33, 1.02), (0.16 + 0.07 * k, 0.345, 1.02), 0.014, c, "gloss", 8)
    p.tube((0.38, 0.33, 0.96), (0.38, 0.36, 0.96), 0.028, DARK, "rubber", 10)
    p.front(0.12, 0.30, 0.3312, 0.86, 0.95, "label", 7)
    p.b(0.10, 0.42, 0.312, 0.316, 0.25, 0.55, (0.12, 0.13, 0.15), "metal", sides="Y")
    for z in np.arange(0.27, 0.54, 0.035):
        p.b(0.12, 0.40, 0.316, 0.319, z, z + 0.012, (0.02, 0.02, 0.022), "rubber", sides="Y")
    p.wire([(0.46, -0.30, 1.40), (0.49, -0.34, 1.55), (0.40, -0.34, 1.52)], 0.012, DARK, "rubber", 5)


@piece(0.75, 0.72, 1.9)
def incubator(p):
    """A cupboard that keeps cultures warm behind a glass door."""
    turn = np.random.default_rng(23)
    p.b(-0.37, 0.37, -0.35, 0.30, 0.06, 1.88, (0.58, 0.59, 0.58), "metal", sides="xXyzZ")
    p.b(-0.33, 0.33, -0.32, -0.31, 0.32, 1.60, (0.50, 0.51, 0.50), "metal", sides="Y")
    for x in (-0.33, 0.33):
        p.b(min(x, x * 0.99), max(x, x * 0.99), -0.32, 0.30, 0.32, 1.60, (0.50, 0.51, 0.50), "metal", sides="xX")
    p.b(-0.37, 0.37, 0.28, 0.33, 0.06, 0.32, (0.58, 0.59, 0.58), "metal")
    p.b(-0.37, 0.37, 0.28, 0.33, 1.60, 1.88, (0.20, 0.23, 0.26), "metal")
    for z in (0.34, 0.66, 0.98, 1.30):
        p.b(-0.33, 0.33, -0.31, 0.26, z, z + 0.008, STEEL, "metal")
        for x in np.arange(-0.27, 0.28, 0.12):
            for k in range(int(turn.integers(0, 6))):  # dishes in piles
                p.round(x, 0.10, z + 0.008 + 0.017 * k, z + 0.023 + 0.017 * k, 0.045, (0.46, 0.44, 0.34), "gloss", sides=8)
    for x0, x1, z0, z1 in ((-0.37, -0.31, 0.32, 1.60), (0.31, 0.37, 0.32, 1.60), (-0.31, 0.31, 0.32, 0.37), (-0.31, 0.31, 1.55, 1.60)):
        p.b(x0, x1, 0.30, 0.345, z0, z1, (0.30, 0.31, 0.32), "metal")
    p.b(-0.35, -0.33, 0.345, 0.385, 0.80, 1.15, STEEL, "metal")
    p.front(-0.12, 0.12, 0.3305, 1.68, 1.80, "screen", 11, "screen")
    p.front(0.18, 0.32, 0.3305, 1.67, 1.75, "label", 7)


# ---------------------------------------------------------------- workshops and plant rooms

@piece(1.8, 0.8, 0.85)
def workbench(p):
    """A heavy bench with a vice, tools as somebody left them."""
    blue = (0.06, 0.16, 0.24)
    p.pad(-0.9, 0.9, -0.4, 0.4, 0.78, 0.85, 0.008, OAK, "timber")
    p.legs(0.82, 0.32, 0.78, blue, 0.07)
    p.b(-0.82, 0.82, -0.30, 0.30, 0.20, 0.23, blue, "metal")
    p.b(-0.78, -0.30, -0.36, 0.36, 0.52, 0.77, blue, "metal")
    for z in (0.53, 0.65):
        p.b(-0.77, -0.31, 0.36, 0.375, z, z + 0.11, (0.09, 0.22, 0.32), "metal", sides="xXYzZ")
        p.b(-0.62, -0.46, 0.375, 0.39, z + 0.07, z + 0.085, STEEL, "metal")
    p.pad(0.44, 0.70, 0.02, 0.20, 0.85, 0.93, 0.01, (0.05, 0.12, 0.20), "metal")  # vice
    p.pad(0.44, 0.70, 0.08, 0.16, 0.93, 1.01, 0.008, (0.05, 0.12, 0.20), "metal")
    p.pad(0.44, 0.70, 0.24, 0.32, 0.88, 1.01, 0.008, (0.05, 0.12, 0.20), "metal")
    p.tube((0.57, 0.20, 0.92), (0.57, 0.46, 0.92), 0.018, STEEL)
    p.tube((0.45, 0.45, 0.92), (0.69, 0.45, 0.92), 0.008, STEEL)
    p.pad(-0.72, -0.30, -0.30, -0.08, 0.85, 1.02, 0.012, (0.36, 0.05, 0.03), "metal")  # tool box
    p.wire([(-0.66, -0.19, 1.02), (-0.64, -0.19, 1.06), (-0.38, -0.19, 1.06), (-0.36, -0.19, 1.02)], 0.008, DARK, "rubber", 5)
    for x, y, a, c in ((-0.10, 0.10, 20, RED), (-0.02, 0.05, 28, YELLOW), (0.10, 0.14, -12, BLUE)):  # screwdrivers
        q = np.array([np.cos(np.radians(a)), np.sin(np.radians(a))])
        p.tube((x, y, 0.864), (x + q[0] * 0.10, y + q[1] * 0.10, 0.864), 0.013, c, "gloss", 6)
        p.tube((x + q[0] * 0.10, y + q[1] * 0.10, 0.864), (x + q[0] * 0.22, y + q[1] * 0.22, 0.864), 0.004, STEEL)
    _slab(p, -0.05, -0.15, 0.851, 0.865, 0.24, 0.03, 40, STEEL, "metal")


@piece(1.8, 0.06)
def tool_wall(p):
    """A board on which every tool has its hook."""
    p.b(-0.9, 0.9, -0.03, -0.018, 1.10, 1.95, (0.22, 0.27, 0.30), "metal")
    for x0, x1, z0, z1 in ((-0.9, 0.9, 1.08, 1.10), (-0.9, 0.9, 1.95, 1.97)):
        p.b(x0, x1, -0.03, 0.0, z0, z1, STEEL, "metal")
    for k in range(9):  # spanners by size
        x, long = -0.82 + 0.062 * k, 0.12 + 0.018 * k
        p.b(x - 0.006 - 0.0006 * k, x + 0.006 + 0.0006 * k, -0.016, -0.008, 1.88 - long, 1.88, STEEL, "metal")
        for z in (1.88, 1.88 - long):
            p.tube((x, -0.016, z), (x, -0.006, z), 0.012 + 0.0015 * k, STEEL, "metal", 6)
    for k, c in enumerate((RED, YELLOW, BLUE, RED, GREEN, ORANGE)):
        x = -0.16 + 0.055 * k
        p.tube((x, -0.005, 1.80), (x, -0.005, 1.90), 0.013, c, "gloss", 6)
        p.tube((x, -0.005, 1.62 + 0.02 * k), (x, -0.005, 1.80), 0.004, STEEL)
    for x, high in ((0.27, 0.32), (0.38, 0.27), (0.49, 0.30)):  # hammers
        p.tube((x, 0, 1.88 - high), (x, 0, 1.88), 0.013, BEECH, "timber", 6)
        p.b(x - 0.055, x + 0.055, -0.014, 0.014, 1.86, 1.89, DARK, "metal")
    p.b(-0.80, -0.35, -0.014, -0.010, 1.30, 1.42, STEEL, "metal")  # saw
    p.pad(-0.35, -0.22, -0.018, 0.0, 1.30, 1.44, 0.01, OAK, "timber")
    for x in (0.0, 0.16):
        p.wire([(x, -0.01, 1.20), (x, -0.01, 1.42), (x + 0.10, -0.01, 1.42), (x + 0.10, -0.01, 1.20)], 0.010, (0.05, 0.12, 0.20), "metal", 5)
    a = np.linspace(0, 2 * np.pi, 15)
    p.wire([(0.52 + 0.14 * np.cos(t), -0.005, 1.38 + 0.14 * np.sin(t)) for t in a], 0.014, ORANGE, "rubber", 5)
    p.front(0.70, 0.86, -0.0175, 1.62, 1.78, "sign", 7)


@piece(2.0, 0.9, 1.4)
def lathe(p):
    """Its worker stands at +y: headstock with chuck, carriage, tailstock, a tray for the shavings."""
    green, dark = (0.17, 0.27, 0.23), (0.10, 0.17, 0.145)
    p.pad(-0.97, -0.33, -0.36, 0.34, 0, 0.72, 0.02, green, "metal")
    p.pad(0.50, 0.97, -0.34, 0.32, 0, 0.72, 0.02, green, "metal")
    p.b(-0.30, 0.50, -0.36, 0.34, 0.58, 0.62, dark, "metal")
    p.b(-0.30, 0.50, 0.33, 0.345, 0.55, 0.66, dark, "metal")
    p.b(-0.95, 0.97, -0.20, -0.06, 0.72, 0.90, GREY, "metal")
    p.b(-0.95, 0.97, 0.08, 0.20, 0.72, 0.90, GREY, "metal")
    p.b(-0.95, 0.97, -0.06, 0.08, 0.72, 0.80, DARK, "metal", sides="Z")
    for z, r, c in ((0.80, 0.013, STEEL), (0.75, 0.010, STEEL)):
        p.tube((-0.34, 0.235, z), (0.93, 0.235, z), r, c)
    p.pad(-0.97, -0.33, -0.30, 0.27, 0.90, 1.38, 0.025, green, "metal")
    p.b(-0.93, -0.38, 0.27, 0.275, 1.18, 1.34, dark, "metal", sides="Y")
    for k in range(3):
        x = -0.84 + 0.18 * k
        p.tube((x, 0.275, 1.26), (x, 0.31, 1.26), 0.036, DARK, "metal", 10)
        p.b(x - 0.007, x + 0.007, 0.31, 0.33, 1.23, 1.31, STEEL, "metal")
    p.front(-0.86, -0.56, 0.2715, 0.98, 1.12, "label", 6)
    p.tube((-0.33, 0, 1.14), (-0.27, 0, 1.14), 0.07, STEEL, "metal", 14)
    p.tube((-0.27, 0, 1.14), (-0.19, 0, 1.14), 0.125, STEEL, "metal", 16)
    p.add([(-0.19, 0.125 * np.cos(t), 1.14 + 0.125 * np.sin(t)) for t in np.linspace(0, 2 * np.pi, 17)[:-1]], [[0, k, k + 1] for k in range(1, 15)], GREY, "metal")
    for t in np.radians((20, 140, 260)):
        c, s = 0.075 * np.cos(t), 0.075 * np.sin(t)
        p.b(-0.19, -0.145, c - 0.018, c + 0.018, 1.14 + s - 0.018, 1.14 + s + 0.018, STEEL, "metal")
    p.tube((-0.18, 0, 1.14), (0.12, 0, 1.14), 0.028, (0.48, 0.49, 0.50), "metal", 10)
    p.pad(-0.02, 0.26, -0.26, 0.28, 0.90, 0.96, 0.01, GREY, "metal")
    p.pad(-0.02, 0.26, 0.20, 0.32, 0.66, 0.96, 0.015, green, "metal")
    p.pad(0.04, 0.20, -0.20, 0.22, 0.96, 1.03, 0.008, STEEL, "metal")
    p.pad(0.06, 0.17, -0.02, 0.10, 1.03, 1.12, 0.006, GREY, "metal")
    p.b(0.0, 0.08, 0.02, 0.04, 1.09, 1.105, STEEL, "metal")
    _wheel(p, (0.05, 0.33, 0.80), 0.085, (0, 1.0, 0))
    _wheel(p, (0.12, 0.25, 0.995), 0.045, (0, 1.0, 0))
    p.pad(0.62, 0.86, -0.16, 0.18, 0.90, 1.06, 0.015, green, "metal")
    p.tube((0.60, 0, 1.14), (0.90, 0, 1.14), 0.065, green, "metal", 12)
    p.tube((0.48, 0, 1.14), (0.60, 0, 1.14), 0.026, STEEL, "metal", 8)
    _wheel(p, (0.93, 0, 1.14), 0.075, (1.0, 0, 0))
    p.b(-0.33, 0.95, -0.37, -0.355, 0.86, 1.42, green, "metal")
    p.wire([(-0.30, -0.33, 1.38), (-0.22, -0.28, 1.62), (0.0, -0.10, 1.66)], 0.011, DARK, "metal", 5)
    p.round(0.0, -0.08, 1.56, 1.66, 0.05, DARK, "metal", sides=8, r1=0.025)


@piece(1.2, 1.3, 2.0)
def mill(p):
    """A milling machine with its table, a turret head and a box of numbers."""
    tone, light = (0.17, 0.24, 0.27), (0.42, 0.46, 0.46)
    p.pad(-0.36, 0.36, -0.60, 0.50, 0, 0.14, 0.02, tone, "metal")
    p.pad(-0.26, 0.26, -0.60, -0.14, 0.14, 1.52, 0.03, light, "metal")
    p.pad(-0.17, 0.17, -0.14, 0.34, 0.52, 0.86, 0.02, light, "metal")  # knee
    p.tube((0, 0.12, 0.14), (0, 0.12, 0.54), 0.045, STEEL, "metal", 10)
    p.pad(-0.22, 0.22, -0.12, 0.38, 0.86, 0.93, 0.01, tone, "metal")
    p.pad(-0.60, 0.60, -0.02, 0.27, 0.93, 1.00, 0.006, STEEL, "metal")
    for y in (0.05, 0.125, 0.20):
        p.b(-0.60, 0.60, y - 0.009, y + 0.009, 0.9995, 1.0008, (0.03, 0.032, 0.035), "metal", sides="Z")
    for s in (-1, 1):
        _wheel(p, (s * 0.63, 0.125, 0.965), 0.08, (s, 0, 0))
    _wheel(p, (0, 0.42, 0.80), 0.085, (0, 1.0, 0))
    p.pad(-0.11, 0.14, 0.05, 0.19, 1.0, 1.08, 0.008, tone, "metal")  # vice on the table
    p.b(-0.09, 0.03, 0.09, 0.15, 1.08, 1.12, STEEL, "metal")
    p.pad(-0.15, 0.15, -0.55, 0.20, 1.52, 1.72, 0.03, light, "metal")  # ram
    p.pad(-0.13, 0.13, 0.02, 0.27, 1.30, 1.74, 0.035, light, "metal")
    p.round(0, 0.14, 1.74, 2.0, 0.095, tone, "metal", sides=14)
    p.round(0, 0.14, 1.20, 1.30, 0.048, STEEL, "metal", sides=10, bottom=True)
    p.round(0, 0.14, 1.12, 1.20, 0.010, STEEL, "metal", sides=6, bottom=True)
    for t in np.radians((10, 130, 250)):
        p.tube((0.13, 0.14, 1.42), (0.17, 0.14 + 0.15 * np.cos(t), 1.42 + 0.15 * np.sin(t)), 0.007, STEEL)
    p.front(-0.10, 0.10, 0.2712, 1.50, 1.60, "label", 6)
    p.wire([(-0.26, -0.40, 1.30), (-0.52, -0.30, 1.36), (-0.52, -0.05, 1.40)], 0.014, DARK, "metal", 5)
    p.pad(-0.66, -0.38, -0.05, 0.01, 1.30, 1.52, 0.008, DARK, "metal")
    p.front(-0.64, -0.46, 0.0112, 1.33, 1.49, "screen", 12, "screen", (0.0, 0.7, 0.0, 1.0))
    p.b(0.26, 0.40, -0.52, -0.22, 0.70, 1.20, tone, "metal")
    p.b(0.30, 0.36, -0.22, -0.205, 1.02, 1.08, RED, "gloss")


@piece(0.6, 0.75, 1.75)
def drill_press(p):
    tone = (0.05, 0.17, 0.30)
    p.pad(-0.22, 0.22, -0.30, 0.30, 0, 0.07, 0.012, tone, "metal")
    p.tube((0, -0.18, 0.07), (0, -0.18, 1.62), 0.042, STEEL, "metal", 12)
    p.pad(-0.07, 0.07, -0.24, -0.02, 0.82, 0.92, 0.012, tone, "metal")
    p.round(0, 0.10, 0.88, 0.92, 0.18, GREY, "metal", sides=16, bottom=True)
    p.b(-0.10, 0.10, 0.04, 0.16, 0.92, 0.95, BEECH, "timber")
    p.pad(-0.12, 0.12, -0.28, 0.24, 1.28, 1.52, 0.03, tone, "metal")
    p.pad(-0.14, 0.14, -0.34, 0.25, 1.52, 1.66, 0.04, (0.07, 0.22, 0.38), "metal")
    p.tube((0, -0.34, 1.30), (0, -0.34, 1.52), 0.075, DARK, "metal", 10)
    p.round(0, 0.10, 1.14, 1.28, 0.032, STEEL, "metal", sides=10, r1=0.036, bottom=True)
    p.round(0, 0.10, 0.99, 1.14, 0.006, STEEL, "metal", sides=6, bottom=True)
    for t in np.radians((-20, 100, 220)):
        q = (0.16, 0.05 + 0.17 * np.cos(t), 1.36 + 0.17 * np.sin(t))
        p.tube((0.12, 0.05, 1.36), q, 0.007, STEEL)
        p.tube(q, (q[0] + 0.02, q[1] + 0.03 * np.cos(t), q[2] + 0.03 * np.sin(t)), 0.014, DARK, "rubber", 6)
    p.b(-0.06, -0.02, 0.24, 0.252, 1.38, 1.42, GREEN, "gloss")
    p.b(0.0, 0.06, 0.24, 0.258, 1.375, 1.425, RED, "gloss")


@piece(0.9, 0.7, 1.9)
def band_saw(p):
    tone = (0.40, 0.43, 0.40)
    p.pad(-0.42, 0.42, -0.28, 0.26, 0.0, 0.78, 0.03, tone, "metal")
    p.pad(-0.42, -0.24, -0.20, 0.14, 0.78, 1.32, 0.02, tone, "metal")
    p.pad(-0.42, 0.42, -0.24, 0.20, 1.32, 1.88, 0.05, tone, "metal")
    p.b(-0.40, 0.40, 0.262, 0.268, 0.08, 0.72, (0.46, 0.49, 0.46), "metal", sides="Y")
    p.b(0.30, 0.34, 0.268, 0.29, 0.38, 0.44, DARK, "metal")
    p.pad(-0.18, 0.42, -0.26, 0.30, 0.90, 0.945, 0.006, STEEL, "metal")
    p.b(-0.05, 0.25, -0.16, 0.16, 0.78, 0.90, GREY, "metal")
    p.b(0.10, 0.102, -0.01, 0.012, 0.945, 1.34, (0.50, 0.51, 0.52), "metal", sides="xXyY")
    p.b(0.05, 0.15, -0.05, 0.05, 1.16, 1.34, DARK, "metal")
    p.b(-0.18, 0.42, 0.07, 0.10, 0.945, 1.00, (0.42, 0.33, 0.05), "metal")
    _wheel(p, (-0.10, 0.02, 1.92), 0.07, (0, 0, 1.0))
    p.front(-0.32, -0.12, 0.2012, 1.52, 1.72, "sign", 3)


@piece(0.55, 0.5, 1.2)
def grinder(p):
    """Two wheels on a post, a bucket of water below."""
    p.round(0, 0, 0, 0.03, 0.18, GREY, "metal", sides=10)
    p.tube((0, 0, 0.03), (0, 0, 0.90), 0.045, GREY, "metal", 10)
    p.b(-0.12, 0.12, -0.10, 0.10, 0.90, 0.93, GREY, "metal")
    p.tube((-0.11, 0, 1.03), (0.11, 0, 1.03), 0.085, (0.05, 0.17, 0.30), "metal", 12)
    for s in (-1, 1):
        p.tube((s * 0.15, 0, 1.03), (s * 0.19, 0, 1.03), 0.095, (0.33, 0.30, 0.27) if s > 0 else (0.20, 0.32, 0.24), "concrete", 14)
        p.tube((s * 0.13, -0.02, 1.04), (s * 0.21, -0.02, 1.04), 0.105, DARK, "metal", 10)
        p.b(s * 0.17 - 0.04, s * 0.17 + 0.04, 0.10, 0.16, 0.99, 1.0, STEEL, "metal")
    p.round(0.0, 0.17, 0.0, 0.24, 0.09, (0.07, 0.20, 0.36), "gloss", sides=10, r1=0.12, top=False)


@piece(2.3, 1.7, 2.05)
def cnc(p):
    """A machining centre that runs behind a window."""
    body, dark = (0.55, 0.56, 0.55), (0.10, 0.12, 0.15)
    p.pad(-1.15, 0.72, -0.85, 0.62, 0.10, 2.0, 0.04, body, "gloss")
    p.b(-1.10, 0.68, -0.80, 0.58, 0, 0.10, DARK, "rubber", sides="xXyY")
    p.b(-0.98, 0.50, 0.62, 0.65, 0.72, 1.82, dark, "metal")
    p.b(-0.80, 0.32, 0.65, 0.655, 0.95, 1.70, (0.05, 0.075, 0.08), "gloss", sides="Y")
    p.b(-0.24, -0.22, 0.655, 0.66, 0.95, 1.70, dark, "metal", sides="Y")
    p.b(-0.34, -0.31, 0.655, 0.72, 1.10, 1.45, STEEL, "metal")
    p.front(-0.92, -0.62, 0.6212, 0.40, 0.60, "sign", 3)
    p.b(0.72, 0.80, -0.10, 0.62, 1.25, 1.35, body, "metal")
    p.pad(0.76, 1.14, 0.42, 0.62, 0.92, 1.72, 0.02, dark, "metal")
    p.front(0.80, 1.10, 0.6212, 1.42, 1.66, "screen", 13, "screen")
    p.front(0.80, 1.10, 0.6212, 1.18, 1.38, "keys", 0, "gloss")
    p.tube((0.86, 0.62, 1.05), (0.86, 0.66, 1.05), 0.035, RED, "gloss", 12)
    p.tube((1.02, 0.62, 1.05), (1.02, 0.65, 1.05), 0.028, GREY, "metal", 12)
    for k, c in enumerate(((0.55, 0.05, 0.03), (0.60, 0.38, 0.03), (0.06, 0.45, 0.14))):
        p.round(0.55, 0.40, 2.14 - 0.07 * k, 2.21 - 0.07 * k, 0.03, c, "lamp" if k == 2 else "gloss", sides=8)
    p.b(-0.9, 0.3, 0.63, 0.85, 0.20, 0.24, GREY, "metal")


@piece(1.6, 1.0, 1.4)
def pump(p):
    blue = (0.04, 0.13, 0.27)
    p.pad(-0.8, 0.8, -0.35, 0.35, 0, 0.16, 0.02, (0.28, 0.275, 0.26), "concrete")
    p.pad(-0.62, 0.50, -0.22, 0.22, 0.16, 0.24, 0.01, GREY, "metal")
    p.tube((-0.58, 0, 0.52), (0.08, 0, 0.52), 0.21, blue, sides=16)
    for x in np.arange(-0.50, 0.05, 0.07):
        p.tube((x, 0, 0.52), (x + 0.018, 0, 0.52), 0.232, blue, sides=16)
    p.tube((-0.66, 0, 0.52), (-0.56, 0, 0.52), 0.235, (0.03, 0.09, 0.19), sides=16)
    p.pad(-0.36, -0.10, -0.12, 0.12, 0.72, 0.84, 0.015, blue, "metal")
    p.b(-0.46, 0.0, -0.18, 0.18, 0.24, 0.36, blue, "metal")
    p.tube((0.08, 0, 0.52), (0.22, 0, 0.52), 0.06, STEEL, "metal", 8)
    p.b(0.08, 0.22, -0.14, 0.14, 0.40, 0.68, (0.55, 0.36, 0.03), "metal", sides="yYZ")  # guard over the shaft
    p.tube((0.22, 0, 0.52), (0.42, 0, 0.52), 0.26, (0.07, 0.24, 0.12), sides=16)
    p.tube((0.42, 0, 0.52), (0.62, 0, 0.52), 0.11, (0.07, 0.24, 0.12), sides=12)
    p.tube((0.62, 0, 0.52), (0.66, 0, 0.52), 0.17, (0.07, 0.24, 0.12), sides=12)
    p.round(0.32, 0, 0.74, 1.30, 0.09, (0.07, 0.24, 0.12), "metal", sides=12)
    p.round(0.32, 0, 1.28, 1.33, 0.15, (0.07, 0.24, 0.12), "metal", sides=12, bottom=True)
    p.round(0.32, 0, 1.33, 1.40, 0.15, STEEL, "metal", sides=12)
    _dial(p, 0.32, 0.09, 1.05, 0.045)


@piece(1.8, 1.8, 2.6)
def tank(p):
    """A tank with its ladder, pipes and gauge."""
    p.round(0, 0, 0.12, 2.35, 0.82, ANY, "gloss", 1, sides=28, top=False)
    p.round(0, 0, 2.35, 2.52, 0.82, ANY, "gloss", 1, sides=28, r1=0.55, top=False)
    p.round(0, 0, 2.52, 2.60, 0.55, ANY, "gloss", 1, sides=28, r1=0.12)
    for z in (0.12, 1.2, 2.30):
        p.round(0, 0, z, z + 0.05, 0.835, STEEL, "metal", sides=28)
    p.round(0, 0, 0, 0.12, 0.88, (0.28, 0.275, 0.26), "concrete", sides=24)
    p.wire([(0.86, 0, 0.30), (0.70, 0, 0.30)], 0.05, STEEL, "metal", 8)
    p.wire([(0.87, 0, 0.30), (0.87, 0, 2.60)], 0.045, STEEL, "metal", 8)
    for x in (-0.16, 0.16):
        p.tube((x, 0.88, 0.3), (x, 0.88, 2.6), 0.014, YELLOW)
    for z in np.arange(0.45, 2.5, 0.28):
        p.tube((-0.16, 0.88, z), (0.16, 0.88, z), 0.010, YELLOW)
    _dial(p, -0.45, 0.70, 1.55, 0.07)


@piece(1.0, 0.45, 1.9)
def switchboard(p):
    """A switch cabinet; its cables rise to the ceiling."""
    body, face = (0.36, 0.37, 0.35), (0.43, 0.44, 0.42)
    p.b(-0.5, 0.5, -0.22, 0.20, 0.08, 1.9, body, "metal")
    p.b(-0.48, 0.48, -0.20, 0.17, 0, 0.08, DARK, "metal", sides="xXY")
    for a, b in ((-0.49, -0.005), (0.005, 0.49)):
        p.b(a, b, 0.20, 0.215, 0.10, 1.88, face, "metal", sides="xXYzZ")
        for z in np.arange(0.20, 0.42, 0.04):
            p.b(a + 0.10, b - 0.10, 0.215, 0.218, z, z + 0.014, (0.05, 0.05, 0.052), "rubber", sides="Y")
    for k in range(3):
        _dial(p, -0.38 + 0.13 * k, 0.215, 1.70, 0.045)
        p.tube((-0.38 + 0.13 * k, 0.215, 1.52), (-0.38 + 0.13 * k, 0.232, 1.52), 0.017, (RED, GREEN, YELLOW)[k], "lamp" if k == 1 else "gloss", 8)
    p.b(0.10, 0.40, 0.215, 0.219, 1.45, 1.78, (0.20, 0.21, 0.21), "metal", sides="Y")
    for k in range(6):  # breakers
        p.b(0.125 + 0.045 * k, 0.155 + 0.045 * k, 0.219, 0.232, 1.56, 1.66, DARK, "gloss")
    for x in (-0.05, 0.05):
        p.b(x - 0.010, x + 0.010, 0.215, 0.25, 0.92, 1.06, STEEL, "metal")
    p.front(-0.35, -0.13, 0.2162, 1.06, 1.28, "sign", 3)
    for x, r in ((-0.30, 0.03), (-0.20, 0.02), (0.22, 0.035)):
        p.tube((x, -0.05, 1.9), (x, -0.05, 2.9), r, STEEL, "metal", 8)


# ---------------------------------------------------------------- behind closed doors

def _cupboard(p) -> None:
    p.b(-0.45, 0.45, -0.22, 0.20, 0, 1.82, (0.40, 0.405, 0.40), "metal")


@piece(0.9, 0.45, 1.82)
def cabinet(p):
    """Steel cupboard, files behind the sliding glass above."""
    _cupboard(p)
    for a, b in ((-0.44, -0.004), (0.004, 0.44)):
        p.b(a, b, 0.20, 0.215, 0.06, 0.86, (0.44, 0.445, 0.44), "metal", sides="xXYzZ")
    p.b(-0.06, -0.03, 0.215, 0.219, 0.48, 0.58, DARK, "metal", sides="Y")
    p.b(0.03, 0.06, 0.215, 0.219, 0.48, 0.58, DARK, "metal", sides="Y")
    p.quad((0.42, 0.201, 0.93), (-0.42, 0.201, 0.93), (-0.42, 0.201, 1.78), (0.42, 0.201, 1.78), (0.045, 0.05, 0.052), "gloss")
    turn = np.random.default_rng(3)
    for z in (0.93, 1.215, 1.50):
        x = -0.41
        while x < 0.36:  # files with their labels, a few places empty
            w = turn.uniform(0.045, 0.075)
            if turn.random() < 0.86:
                c = [(0.05, 0.10, 0.26), (0.05, 0.10, 0.26), (0.36, 0.05, 0.04), (0.45, 0.45, 0.42), (0.05, 0.20, 0.12), (0.03, 0.03, 0.035)][int(turn.integers(6))]
                h = turn.uniform(0.215, 0.245)
                p.b(x, x + w - 0.004, 0.201, 0.2025, z, z + h, c, "gloss", sides="Y")
                p.b(x + w * 0.2, x + w * 0.75, 0.2025, 0.203, z + h * 0.45, z + h * 0.85, (0.58, 0.58, 0.54), "paint", sides="Y")
            x += w
        p.b(-0.42, 0.42, 0.203, 0.208, z - 0.022, z, (0.40, 0.405, 0.40), "metal", sides="YzZ")
    for x in (-0.42, -0.012, 0.012, 0.42):
        p.b(x - 0.010, x + 0.010, 0.203, 0.211, 0.90, 1.80, (0.46, 0.465, 0.46), "metal", sides="xXY")


@piece(0.9, 0.45, 1.82)
def cabinet_b(p):
    """Two columns of drawers, every one with a card."""
    _cupboard(p)
    turn = np.random.default_rng(4)
    for x in (-0.225, 0.225):
        for k in range(4):
            z, out = 0.05 + 0.44 * k, 0.215 if (k, x > 0) != (1, True) else 0.30
            p.b(x - 0.215, x + 0.215, 0.20, out, z, z + 0.43, (0.44, 0.445, 0.44), "metal", sides="xXYzZ")
            p.b(x - 0.05, x + 0.05, out, out + 0.022, z + 0.30, z + 0.315, STEEL, "metal")
            if turn.random() < 0.8:
                p.b(x - 0.045, x + 0.045, out, out + 0.001, z + 0.335, z + 0.375, (0.60, 0.59, 0.52), "paint", sides="Y")


@piece(0.9, 0.45, 1.82)
def cabinet_c(p):
    """Doors all the way up, with a list somebody taped to them."""
    _cupboard(p)
    for a, b in ((-0.44, -0.004), (0.004, 0.44)):
        p.b(a, b, 0.20, 0.215, 0.06, 1.79, (0.44, 0.445, 0.44), "metal", sides="xXYzZ")
        for z in (0.12, 0.15, 0.18):
            p.b((a + b) / 2 - 0.08, (a + b) / 2 + 0.08, 0.215, 0.2162, z, z + 0.01, (0.05, 0.05, 0.052), "rubber", sides="Y")
    p.b(-0.05, -0.03, 0.215, 0.24, 0.88, 1.02, STEEL, "metal")
    p.front(-0.33, -0.13, 0.2158, 1.25, 1.53, "paper", 5)
    p.front(0.14, 0.32, 0.2158, 1.40, 1.49, "label", 3)


def _lockers(p, body, door, open_: int | None) -> None:
    p.b(-0.225, 0.225, -0.25, 0.23, 0, 1.8, body, "metal")
    for k in range(3):
        z = 0.03 + 0.59 * k
        if k == open_:
            p.b(-0.205, 0.205, 0.23, 0.231, z, z + 0.57, (0.03, 0.032, 0.035), "metal", sides="Y")
            p.box((0, 0, z), (0.41, 0.014, z + 0.57), door, "metal", frame=((-0.205, 0.232), (np.cos(1.1), np.sin(1.1)), (-np.sin(1.1), np.cos(1.1))))
            continue
        p.b(-0.212, 0.212, 0.23, 0.244, z, z + 0.57, door, "metal", sides="xXYzZ")
        for q in (0.47, 0.495, 0.52):
            p.b(-0.09, 0.09, 0.244, 0.2452, z + q, z + q + 0.010, (0.04, 0.042, 0.045), "rubber", sides="Y")
        p.b(0.14, 0.17, 0.244, 0.262, z + 0.24, z + 0.32, STEEL, "metal")
        p.b(-0.05, 0.05, 0.244, 0.2455, z + 0.39, z + 0.43, (0.58, 0.58, 0.55), "gloss", sides="Y")


@piece(0.45, 0.5, 1.8)
def lockers(p):
    _lockers(p, (0.33, 0.37, 0.39), (0.40, 0.45, 0.47), None)


@piece(0.45, 0.5, 1.8)
def lockers_b(p):
    """One padlock, one sticker."""
    _lockers(p, (0.33, 0.37, 0.39), (0.40, 0.45, 0.47), None)
    p.pad(0.140, 0.170, 0.262, 0.274, 0.80, 0.84, 0.003, (0.42, 0.30, 0.06), "metal")
    p.front(-0.17, -0.05, 0.2456, 1.46, 1.58, "cover", 6)


def _store_shelf(p, seed: int) -> None:
    """Open steel shelves with what nobody dares to throw away."""
    turn = np.random.default_rng(seed)
    for x in (-0.585, 0.585):
        for y in (-0.21, 0.21):
            p.b(x - 0.015, x + 0.015, y - 0.015, y + 0.015, 0, 1.95, GREY, "metal", sides="xXyYZ")
    for z in (0.12, 0.60, 1.06, 1.50, 1.92):
        p.b(-0.58, 0.58, -0.21, 0.21, z - 0.025, z, STEEL, "metal")
        if z > 1.9:
            continue
        x = -0.55
        while x < 0.42:
            what, room = turn.random(), 0.55 - x
            if what < 0.55:  # cartons
                w, h, d = min(turn.uniform(0.26, 0.42), room), turn.uniform(0.18, 0.34), turn.uniform(0.28, 0.38)
                c = tuple(np.multiply(CARD, turn.uniform(0.75, 1.15)))
                p.b(x, x + w, 0.19 - d, 0.19, z, z + h, c, "paint", sides="xXyYZ")
                p.b(x + w / 2 - 0.025, x + w / 2 + 0.025, 0.19, 0.1908, z + h * 0.55, z + h, (0.48, 0.38, 0.24), "gloss", sides="Y")
                if turn.random() < 0.6:
                    p.front(x + 0.03, x + 0.13, 0.1912, z + 0.04, z + 0.09, "label", 3 + int(turn.integers(2)))
            elif what < 0.72:  # a crate
                w, c = min(0.36, room), [(0.05, 0.14, 0.34), (0.40, 0.06, 0.04), (0.42, 0.42, 0.40)][int(turn.integers(3))]
                p.b(x, x + w, -0.10, 0.18, z, z + 0.20, c, "gloss", sides="xXyY")
                p.b(x + 0.01, x + w - 0.01, -0.09, 0.17, z + 0.17, z + 0.172, (0.02, 0.02, 0.022), "rubber", sides="Z")
                for k in range(3):
                    p.tube((x + 0.06 + 0.09 * k, 0.02, z + 0.12), (x + 0.03 + 0.11 * k, 0.08, z + 0.30), 0.014, [STEEL, DARK, (0.42, 0.30, 0.05)][k], "gloss", 5)
            elif what < 0.86:  # tins of paint
                w = 0.17
                p.round(x + 0.08, 0.05, z, z + 0.19, 0.078, [(0.45, 0.45, 0.44), (0.06, 0.16, 0.30), (0.34, 0.20, 0.05)][int(turn.integers(3))], "gloss", sides=10)
                p.round(x + 0.08, 0.05, z + 0.19, z + 0.20, 0.070, STEEL, "metal", sides=10)
            else:  # a coil of cable
                w = 0.34
                a = np.linspace(0, 2 * np.pi, 13)
                for k in range(3):
                    p.wire([(x + 0.16 + (0.13 - 0.01 * k) * np.cos(t), 0.02 + (0.13 - 0.01 * k) * np.sin(t), z + 0.015 + 0.022 * k) for t in a], 0.013, [(0.40, 0.12, 0.02), DARK, (0.06, 0.12, 0.30)][seed % 3], "rubber", 4)
            x += w + turn.uniform(0.01, 0.10)


@piece(1.2, 0.45, 1.95)
def store_shelf(p):
    _store_shelf(p, 41)


@piece(1.2, 0.45, 1.95)
def store_shelf_b(p):
    _store_shelf(p, 43)


@piece(1.2, 0.45, 1.95)
def store_shelf_c(p):
    _store_shelf(p, 47)


@piece(0.55, 0.85, 1.35)
def chair_stack(p):
    """Seven chairs in each other."""
    for k in range(7):
        y, z = 0.07 * k - 0.16, 0.085 * k
        line = [(0.22, 0.43), (0.0, 0.42), (-0.17, 0.44), (-0.22, 0.56), (-0.27, 0.80)]
        p.skin([[(x, y + a + 0.03 * (x / 0.21) ** 2 * (j > 2), z + b) for x in (-0.21, 0.0, 0.21)] for j, (a, b) in enumerate(line)], 0.008, ANY, "gloss", 1)
        if k == 0 or k > 4:
            for x in (-0.20, 0.20):
                p.tube((x, y + 0.20, z + 0.42), (x * 1.08, y + 0.26, 0 if k == 0 else z + 0.06), 0.011, STEEL)
                p.tube((x, y - 0.15, z + 0.42), (x * 1.08, y - 0.24, 0 if k == 0 else z + 0.06), 0.011, STEEL)


@piece(1.45, 0.5, 1.45)
def folded_tables(p):
    """Tables with their legs folded away, against a wall."""
    for k in range(4):
        y = -0.18 + 0.075 * k
        p.slope(-0.70 + 0.02 * k, 0.70 + 0.01 * k, y + 0.12, 0.0, y - 0.04, 0.74 if k % 2 else 0.72, 0.03, [WHITE, PLY, WHITE, BEECH][k], "gloss")
        p.b(-0.60, 0.60, y + 0.10, y + 0.125, 0.12, 0.15, STEEL, "metal")


@piece(0.95, 0.55, 0.9)
def old_screens(p):
    """Tubes and towers that wait for somebody to fetch them."""
    grey = (0.42, 0.40, 0.33)
    for x, z in ((-0.24, 0.0), (0.24, 0.0), (0.02, 0.42)):
        p.pad(x - 0.21, x + 0.21, -0.02, 0.22, z, z + 0.38, 0.02, grey, "gloss")
        p.pad(x - 0.15, x + 0.15, -0.24, -0.02, z + 0.04, z + 0.30, 0.05, grey, "gloss")
        p.b(x - 0.16, x + 0.16, 0.22, 0.2212, z + 0.08, z + 0.33, (0.03, 0.04, 0.04), "gloss", sides="Y")
        p.b(x + 0.10, x + 0.13, 0.22, 0.2255, z + 0.03, z + 0.05, (0.20, 0.20, 0.17), "gloss")
    p.pad(-0.46, -0.28, -0.24, 0.20, 0.38, 0.80, 0.01, (0.45, 0.43, 0.36), "metal")
    p.b(-0.43, -0.31, 0.20, 0.203, 0.68, 0.72, DARK, "gloss", sides="Y")
    p.wire([(0.30, 0.10, 0.39), (0.40, 0.24, 0.20), (0.36, 0.25, 0.02), (0.10, 0.26, 0.01)], 0.007, DARK, "rubber", 4)


@piece(0.5, 0.45, 0.6)
def mop_bucket(p):
    """Bucket, mop and broom in a corner."""
    p.round(0.02, 0.04, 0.03, 0.30, 0.13, (0.45, 0.32, 0.03), "gloss", sides=12, r1=0.165, top=False)
    p.round(0.02, 0.04, 0.24, 0.245, 0.155, (0.10, 0.11, 0.10), "gloss", sides=12)
    p.wire([(-0.14, 0.04, 0.29), (0.02, 0.10, 0.42), (0.18, 0.04, 0.29)], 0.006, STEEL)
    p.tube((0.04, 0.02, 0.24), (0.12, -0.20, 1.45), 0.012, BEECH, "timber", 6)
    p.round(0.04, 0.02, 0.20, 0.30, 0.09, (0.50, 0.48, 0.42), "carpet", sides=9, r1=0.03)
    p.tube((-0.16, -0.08, 0.10), (-0.10, -0.21, 1.35), 0.011, (0.06, 0.18, 0.40), "gloss", 6)
    p.b(-0.28, -0.05, -0.12, -0.05, 0.0, 0.12, (0.40, 0.26, 0.08), "carpet")


@piece(0.55, 0.3, 1.9)
def ladder(p):
    """Folded, against the wall."""
    for y, lean in ((-0.02, -0.12), (0.10, 0.0)):
        for x in (-0.22, 0.22):
            p.tube((x, y + 0.02, 0), (x * 0.78, y + lean + 0.02, 1.9), 0.020, (0.50, 0.51, 0.52), "metal", 5)
    for k in range(6):
        z = 0.28 + 0.28 * k
        w = 0.22 - 0.0255 * z
        p.b(-w, w, 0.10 - 0.02, 0.16, z, z + 0.022, (0.50, 0.51, 0.52), "metal")
    p.b(-0.19, 0.19, -0.13, 0.10, 1.88, 1.91, (0.50, 0.10, 0.03), "gloss")


# ---------------------------------------------------------------- kitchens and wash rooms

@piece(1.8, 0.9, 0.9)
def range_(p):
    """Wok burners below a hood."""
    p.b(-0.9, 0.9, -0.45, 0.42, 0.10, 0.80, STEEL, "metal")
    for x in (-0.82, 0.82):
        p.tube((x, 0.34, 0), (x, 0.34, 0.10), 0.02, GREY)
    p.b(-0.9, 0.9, -0.45, 0.45, 0.80, 0.84, STEEL, "metal")
    for k, x in enumerate((-0.45, 0.45)):
        p.round(x, 0.02, 0.84, 0.88, 0.25, DARK, "metal", sides=14)
        p.lathe(x, 0.02, [(0.05, 0.86), (0.16, 0.90), (0.25, 0.99), (0.255, 0.995)] if k else [(0.20, 0.88), (0.20, 1.10), (0.205, 1.105)], (0.06, 0.062, 0.066) if k else (0.46, 0.47, 0.48), "metal", 14)
        p.round(x, 0.02, 0.92 if k else 1.03, 0.921 if k else 1.031, 0.17 if k else 0.195, (0.30, 0.16, 0.05) if k else (0.34, 0.22, 0.08), "gloss", sides=14)
        for s in (-0.12, 0.0, 0.12):
            p.tube((x + s, 0.42, 0.70), (x + s, 0.455, 0.70), 0.024, DARK, "rubber", 8)
    p.tube((0.62, 0.10, 0.98), (0.80, 0.38, 1.08), 0.010, BEECH, "timber", 5)
    p.tube((-0.45, 0.14, 1.04), (-0.32, 0.30, 1.32), 0.008, STEEL)
    p.b(-0.9, 0.9, -0.45, -0.40, 0.84, 1.95, (0.40, 0.41, 0.42), "metal", sides="Y")
    p.b(-0.55, 0.55, -0.40, -0.18, 1.42, 1.44, STEEL, "metal")
    for k in range(6):  # sauces
        p.round(-0.45 + 0.17 * k, -0.30, 1.44, 1.60, 0.033, [(0.10, 0.03, 0.01), (0.40, 0.05, 0.03), (0.44, 0.34, 0.08), (0.45, 0.45, 0.42), (0.05, 0.18, 0.08), (0.10, 0.03, 0.01)][k], "gloss", sides=8, r1=0.026)
    p.slope(-0.9, 0.9, 0.45, 1.98, -0.10, 2.45, 0.02, STEEL, "metal")
    p.b(-0.9, 0.9, -0.45, -0.10, 1.95, 2.45, STEEL, "metal")
    p.b(-0.9, 0.9, 0.42, 0.46, 1.94, 1.99, STEEL, "metal")
    p.quad((-0.6, -0.02, 2.36), (0.6, -0.02, 2.36), (0.6, 0.16, 2.22), (-0.6, 0.16, 2.22), (0.62, 0.62, 0.58), "lamp")


@piece(1.8, 0.75, 0.88)
def steel_table(p):
    """A cook's table: boards, bowls, vegetables; pots below."""
    p.pad(-0.9, 0.9, -0.37, 0.37, 0.84, 0.88, 0.006, STEEL, "metal")
    p.legs(0.85, 0.32, 0.84, STEEL, 0.04)
    p.b(-0.85, 0.85, -0.32, 0.32, 0.26, 0.28, STEEL, "metal")
    p.b(-0.60, -0.12, -0.15, 0.20, 0.88, 0.91, (0.56, 0.54, 0.46), "gloss")
    _slab(p, -0.30, 0.02, 0.911, 0.915, 0.20, 0.07, 25, (0.52, 0.53, 0.54), "metal")
    _slab(p, -0.43, -0.04, 0.911, 0.930, 0.11, 0.028, 25, DARK, "rubber")
    turn = np.random.default_rng(29)
    for x, y, c in ((0.10, 0.12, (0.08, 0.26, 0.05)), (0.40, 0.14, (0.44, 0.14, 0.02)), (0.68, 0.10, (0.52, 0.50, 0.44)), (0.36, -0.18, (0.40, 0.05, 0.03))):
        p.lathe(x, y, [(0.05, 0.88), (0.10, 0.90), (0.135, 0.97), (0.14, 0.972)], (0.48, 0.49, 0.50), "metal", 12)
        for _ in range(7):
            a, r = turn.uniform(0, 6.28), turn.uniform(0, 0.07)
            p.round(x + r * np.cos(a), y + r * np.sin(a), 0.92, turn.uniform(0.96, 1.0), 0.035, c, "gloss", sides=6, r1=0.012)
    for x, r, h in ((-0.55, 0.19, 0.30), (-0.10, 0.16, 0.24), (0.32, 0.20, 0.20), (0.68, 0.14, 0.26)):
        p.round(x, 0.0, 0.28, 0.28 + h, r, (0.46, 0.47, 0.48), "metal", sides=14)
        p.round(x, 0.0, 0.28 + h, 0.30 + h, r + 0.008, STEEL, "metal", sides=14)
        p.round(x, 0.0, 0.30 + h, 0.33 + h, 0.02, DARK, "rubber", sides=6)


@piece(1.3, 0.55, 1.8)
def pot_shelf(p):
    """Steel shelves with pots, sieves and piles of bowls."""
    for x in (-0.63, 0.63):
        for y in (-0.25, 0.25):
            p.tube((x, y, 0), (x, y, 1.8), 0.014, STEEL, "metal", 6)
    turn = np.random.default_rng(37)
    for z in (0.18, 0.68, 1.16, 1.60):
        for y in np.linspace(-0.24, 0.24, 7):
            p.b(-0.63, 0.63, y - 0.014, y + 0.014, z - 0.012, z, STEEL, "metal", sides="yYzZ")
        x = -0.50
        while x < 0.55:
            r = turn.uniform(0.09, 0.15)
            if turn.random() < 0.5:
                h = turn.uniform(0.12, 0.26)
                p.round(x, 0, z, z + h, r, (0.46, 0.47, 0.48), "metal", sides=12)
                for s in (-1, 1):
                    p.wire([(x + s * r, -0.03, z + h * 0.75), (x + s * (r + 0.03), 0, z + h * 0.75), (x + s * r, 0.03, z + h * 0.75)], 0.005, STEEL, "metal", 4)
            else:
                for k in range(int(turn.integers(3, 8))):
                    p.round(x, 0, z + 0.022 * k, z + 0.055 + 0.022 * k, r * 0.55, (0.58, 0.57, 0.52), "gloss", sides=12, r1=r * 0.9, top=False)
            x += 2 * r + 0.05


@piece(1.25, 0.85, 1.95)
def cold_store(p):
    """The four steel doors of a kitchen."""
    p.pad(-0.62, 0.62, -0.42, 0.36, 0.12, 1.95, 0.008, (0.46, 0.47, 0.48), "metal")
    p.legs(0.56, 0.32, 0.12, GREY, 0.05)
    for a, b in ((-0.605, -0.005), (0.005, 0.605)):
        for c, d in ((0.16, 0.92), (0.93, 1.68)):
            p.pad(a, b, 0.355, 0.41, c, d, 0.010, (0.50, 0.51, 0.52), "metal")
            x = b - 0.05 if a < 0 else a + 0.05
            p.b(x - 0.012, x + 0.012, 0.41, 0.44, (c + d) / 2 - 0.10, (c + d) / 2 + 0.10, DARK, "metal")
    p.b(-0.6, 0.6, 0.36, 0.40, 1.70, 1.93, (0.40, 0.41, 0.42), "metal")
    p.b(-0.10, 0.10, 0.40, 0.402, 1.78, 1.86, (0.01, 0.01, 0.012), "gloss", sides="Y")
    for x in (-0.04, 0.02):
        p.b(x, x + 0.02, 0.402, 0.403, 1.795, 1.845, (0.60, 0.04, 0.02), "lamp", sides="Y")
    p.front(-0.42, -0.26, 0.4108, 1.28, 1.50, "paper", 8)


def _fridge(p, body, papers: bool) -> None:
    p.pad(-0.32, 0.32, -0.35, 0.29, 0.03, 1.70, 0.012, body, "gloss")
    for a, b in ((0.05, 1.10), (1.115, 1.69)):
        p.pad(-0.32, 0.32, 0.285, 0.345, a, b, 0.014, body, "gloss")
    for a, b in ((0.72, 1.05), (1.17, 1.38)):
        p.b(-0.29, -0.265, 0.345, 0.375, a, b, STEEL, "metal")
    if papers:
        p.front(-0.05, 0.11, 0.3458, 1.36, 1.58, "paper", 2)
        p.front(-0.18, -0.02, 0.3462, 0.80, 0.98, "cover", 9)
        for x, z, c in ((0.03, 1.57, RED), (-0.10, 0.975, YELLOW), (0.18, 1.45, BLUE), (0.22, 1.30, GREEN), (0.12, 0.90, ORANGE)):
            p.tube((x, 0.345, z), (x, 0.353, z), 0.014, c, "gloss", 8)


@piece(0.65, 0.7, 1.7)
def fridge(p):
    _fridge(p, (0.52, 0.53, 0.53), False)


@piece(0.65, 0.7, 1.7)
def fridge_b(p):
    """With notes and magnets."""
    _fridge(p, (0.60, 0.60, 0.57), True)


def _drum(p, x: float, y: float, z: float, r: float) -> None:
    """The round door of a washing machine."""
    a = np.linspace(0, 2 * np.pi, 19)
    ring = lambda q, d: [(x + q * np.cos(t), y + d, z + q * np.sin(t)) for t in a]
    p.skin([ring(r + 0.03, 0.0), ring(r + 0.02, 0.025), ring(r, 0.028), ring(r - 0.01, 0.012)], 0.0, STEEL, "metal")
    p.add([(x, y + 0.030, z), *ring(r * 0.62, 0.026), *ring(r, 0.008)], [*([0, k + 2, k + 1] for k in range(18)), *([k + 1, k + 2, k + 20] for k in range(18)), *([k + 2, k + 21, k + 20] for k in range(18))], (0.03, 0.036, 0.042), "gloss")
    p.b(x + r - 0.005, x + r + 0.035, y + 0.02, y + 0.045, z - 0.03, z + 0.03, STEEL, "metal")


@piece(0.62, 0.65, 0.9)
def washer(p):
    p.pad(-0.30, 0.30, -0.32, 0.28, 0.03, 0.90, 0.012, (0.60, 0.60, 0.59), "gloss")
    _drum(p, 0, 0.28, 0.42, 0.155)
    p.b(-0.28, 0.28, 0.28, 0.288, 0.73, 0.87, (0.26, 0.27, 0.28), "gloss", sides="xXYzZ")
    p.tube((0.16, 0.288, 0.80), (0.16, 0.315, 0.80), 0.032, STEEL, "metal", 12)
    p.b(-0.06, 0.06, 0.288, 0.289, 0.775, 0.825, (0.01, 0.012, 0.015), "gloss", sides="Y")
    for x in (-0.03, -0.005, 0.02):
        p.b(x, x + 0.014, 0.289, 0.2895, 0.785, 0.815, (0.05, 0.42, 0.55), "lamp", sides="Y")
    p.b(-0.27, -0.11, 0.288, 0.292, 0.75, 0.855, (0.62, 0.62, 0.61), "gloss", sides="Y")


@piece(0.72, 0.75, 1.9)
def dryer(p):
    """Two dryers on top of each other, coins go in between them."""
    p.pad(-0.35, 0.35, -0.37, 0.32, 0.02, 1.90, 0.012, (0.58, 0.58, 0.57), "gloss")
    for z in (0.46, 1.40):
        _drum(p, 0, 0.32, z, 0.225)
    p.b(-0.33, 0.33, 0.32, 0.328, 0.82, 1.06, (0.05, 0.13, 0.30), "gloss", sides="xXYzZ")
    p.front(-0.28, 0.02, 0.3286, 0.87, 1.02, "label", 5)
    p.b(0.12, 0.26, 0.328, 0.345, 0.88, 1.02, STEEL, "metal")
    p.b(0.185, 0.195, 0.345, 0.346, 0.94, 0.98, DARK, "rubber", sides="Y")


# ---------------------------------------------------------------- shops

@piece(1.6, 0.7, 1.05)
def cashier(p):
    """The till with sweets before it."""
    p.b(-0.8, 0.8, -0.32, 0.32, 0, 0.95, ANY, "gloss", 1)
    p.pad(-0.82, 0.82, -0.35, 0.35, 0.95, 0.99, 0.006, WHITE, "gloss")
    p.pad(-0.24, 0.16, -0.24, 0.10, 0.99, 1.09, 0.01, DARK, "metal")
    p.slope(-0.20, 0.12, -0.02, 1.12, 0.05, 1.38, 0.015, DARK, "gloss")
    p.tube((-0.04, 0.0, 1.08), (-0.04, 0.02, 1.16), 0.02, DARK)
    p.rear(-0.18, 0.10, -0.040, 1.14, 1.34, "screen", 3, "screen")
    p.pad(0.26, 0.36, 0.02, 0.18, 0.99, 1.03, 0.006, DARK, "gloss")
    p.lying(0.275, 0.345, 0.06, 0.14, 1.0312, "keys", 0, "gloss")
    for z, y in ((0.35, 0.40), (0.62, 0.38)):
        p.b(-0.72, 0.72, 0.32, y, z - 0.015, z, STEEL, "metal")
        p.front(-0.72, 0.72, y - 0.01, z, z + 0.21, "goods", 1, "gloss", (0.05, 0.95, 0, 1))
    p.round(0.60, 0.05, 0.99, 1.16, 0.06, (0.45, 0.47, 0.47), "gloss", sides=10)


@piece(1.5, 0.8, 0.75)
def book_table(p):
    """New books in piles, their covers up."""
    p.pad(-0.75, 0.75, -0.40, 0.40, 0.70, 0.75, 0.006, BEECH, "timber")
    p.legs(0.68, 0.33, 0.70, OAK, 0.05, "timber")
    turn = np.random.default_rng(53)
    for i in range(6):
        for j in range(3):
            x, y, n = -0.62 + 0.25 * i, -0.26 + 0.26 * j, int(turn.integers(1, 7))
            h = 0.022 * n
            p.b(x - 0.075, x + 0.075, y - 0.10, y + 0.10, 0.75, 0.75 + h, (0.55, 0.54, 0.48), "paint", sides="xXyY")
            p.lying(x - 0.077, x + 0.077, y - 0.103, y + 0.103, 0.7508 + h, "cover", i * 3 + j)


@piece(0.7, 0.95, 1.0)
def salon_chair(p):
    red = (0.26, 0.03, 0.035)
    p.round(0, 0, 0, 0.03, 0.27, STEEL, "metal", sides=16)
    p.tube((0, 0, 0.03), (0, 0, 0.42), 0.04, STEEL, "metal", 10)
    p.pad(-0.27, 0.27, -0.24, 0.28, 0.42, 0.55, 0.04, red, "gloss")
    p.pad(-0.25, 0.25, -0.33, -0.21, 0.52, 1.02, 0.05, red, "gloss", lean=(-0.27, 0.52, 8))
    for x in (-0.31, 0.31):
        p.pad(x - 0.035, x + 0.035, -0.20, 0.20, 0.66, 0.71, 0.015, DARK, "gloss")
        p.tube((x, -0.15, 0.48), (x, -0.15, 0.66), 0.012, STEEL)
    p.b(-0.18, 0.18, 0.36, 0.44, 0.14, 0.16, STEEL, "metal")
    p.wire([(0, 0.20, 0.42), (0, 0.38, 0.17)], 0.016, STEEL)


@piece(1.1, 0.35)
def salon_mirror(p):
    """A mirror with a shelf of bottles, combs and a dryer."""
    p.pad(-0.42, 0.42, -0.175, -0.155, 1.02, 2.05, 0.006, OAK, "timber")
    p.b(-0.38, 0.38, -0.155, -0.153, 1.06, 2.01, (0.42, 0.45, 0.46), "metal", sides="Y")
    p.pad(-0.52, 0.52, -0.175, 0.12, 0.86, 0.90, 0.006, (0.52, 0.51, 0.48), "gloss")
    _jars(p, -0.48, 0.05, -0.08, 0.90, np.random.default_rng(59), 0.85, 0.20)
    p.tube((0.22, -0.02, 0.98), (0.40, 0.02, 0.98), 0.036, DARK, "gloss", 10)
    p.tube((0.25, -0.01, 0.98), (0.23, 0.03, 0.90), 0.018, DARK, "gloss", 8)
    for z in (1.15, 1.45, 1.75):
        for x in (-0.40, 0.40):
            p.round(x, -0.12, z, z + 0.05, 0.025, (0.75, 0.70, 0.58), "lamp", sides=8)


@piece(0.34, 0.02)
def door_plate(p):
    """Behind the number of a room; the game writes on it."""
    p.pad(-0.17, 0.17, -0.006, 0.006, 1.555, 1.685, 0.003, ANY, "gloss", 1)


@piece(1.2, 0.42, 1.9)
def trophy_case(p):
    """What a club or a department has won, behind glass."""
    p.b(-0.6, 0.6, -0.21, -0.19, 0, 1.9, OAK, "timber")
    for x in (-0.6, 0.575):
        p.b(x, x + 0.025, -0.19, 0.20, 0, 1.9, OAK, "timber")
    p.b(-0.6, 0.6, -0.19, 0.20, 0, 0.42, OAK, "timber", sides="YZ")
    p.b(-0.6, 0.6, -0.21, 0.21, 1.88, 1.92, OAK, "timber")
    turn = np.random.default_rng(31)
    for z in (0.42, 0.88, 1.36):
        p.b(-0.575, 0.575, -0.19, 0.17, z - 0.012, z, (0.34, 0.42, 0.40), "gloss")
        for x in np.arange(-0.45, 0.5, 0.19):
            c = ((0.48, 0.32, 0.06), (0.44, 0.45, 0.46), (0.36, 0.17, 0.07))[turn.integers(3)]
            h = turn.uniform(0.17, 0.32)
            if turn.random() < 0.7:
                p.b(x - 0.035, x + 0.035, -0.06, 0.01, z, z + 0.05, (0.05, 0.04, 0.035), "gloss", sides="xXyYZ")
                p.lathe(x, -0.025, [(0.022, z + 0.05), (0.008, z + 0.05 + 0.25 * h), (0.045, z + 0.05 + 0.5 * h), (0.052, z + 0.05 + 0.92 * h), (0.047, z + 0.05 + 0.94 * h), (0.0, z + 0.05 + 0.6 * h)], c, "metal", 12)
            else:
                p.slope(x - 0.07, x + 0.07, 0.02, z, -0.05, z + 0.19, 0.012, WHITE, "gloss")
    clear(p, -0.57, 0.57, 0.20, 0.44, 0.20, 1.87)
    p.b(-0.004, 0.004, 0.198, 0.204, 0.44, 1.87, STEEL, "metal")


@piece(2.4, 0.76, 1.1)
def counter(p):
    """Service desk; the visitors stand at +y."""
    p.b(-1.18, 1.18, -0.30, 0.27, 0.0, 0.08, DARK, "rubber", sides="xXyY")
    p.b(-1.2, 1.2, -0.30, 0.29, 0.08, 1.02, ANY, "timber", 1, sides="xXyY")
    for k in range(4):  # panels with a shadow between them
        x = -1.2 + 0.6 * k
        p.pad(x + 0.008, x + 0.592, 0.28, 0.31, 0.10, 0.985, 0.008, ANY, "timber", 1)
    p.pad(-1.25, 1.25, -0.36, 0.38, 1.02, 1.065, 0.010, (0.44, 0.43, 0.40), "stone")
    p.b(-1.14, 1.14, -0.42, -0.30, 0.72, 0.75, (0.44, 0.43, 0.40), "gloss")
    for x in (-0.75, 0.75):
        p.b(x - 0.21, x + 0.21, -0.315, -0.30, 0.12, 0.68, (0.36, 0.36, 0.355), "metal", sides="yxXzZ")
        p.b(x - 0.06, x + 0.06, -0.33, -0.315, 0.60, 0.615, STEEL, "metal")


def _tyre(p, y, r) -> None:
    a = np.linspace(0, 2 * np.pi, 22, endpoint=False)
    rows = [[(x, y + k * np.cos(t), r + k * np.sin(t)) for t in a] for x, k in ((-0.045, r * 0.66), (-0.05, r * 0.85), (-0.03, r * 0.97), (0.0, r), (0.03, r * 0.97), (0.05, r * 0.85), (0.045, r * 0.66))]
    p.skin(rows[::-1], 0.0, (0.028, 0.028, 0.03), "rubber", closed=True, inside=False)
    for s in (-1, 1):
        p.skin([[(s * x, y + k * np.cos(t), r + k * np.sin(t)) for t in (a if s < 0 else a[::-1])] for x, k in ((0.046, r * 0.68), (0.028, r * 0.60), (0.035, r * 0.18), (0.05, 0.004))], 0.0, (0.30, 0.305, 0.31), "metal", closed=True, inside=False)


def _turned(p, first: int, about, axis, degrees: float) -> None:
    """Turn all that was drawn since a certain part about a line."""
    a, (x, y, z) = np.radians(degrees), np.asarray(axis, float) / np.linalg.norm(axis)
    k = np.array([[0, -z, y], [z, 0, -x], [-y, x, 0]])
    turn = np.eye(3) + np.sin(a) * k + (1 - np.cos(a)) * k @ k
    for i in range(first, len(p.parts)):
        v, n, *rest = p.parts[i]
        p.parts[i] = ((np.asarray(v).reshape(-1, 3) - about) @ turn.T + about, np.asarray(n).reshape(-1, 3) @ turn.T, *rest)


def _scooter(p, steer: float = 0.0, lean: float = 0.0, large: bool = False) -> None:
    """It looks along +y, on its stand. Hundreds of them stand in one hall, so none may be heavy."""
    paint = (ANY, "gloss", 1)
    across = np.linspace(-1, 1, 7)
    shell = lambda rows, thick, *look: p.skin([[(w * u, y - bend * u * u, z - drop * u * u) for u in across] for y, z, w, bend, drop in rows], thick, *look)
    _tyre(p, 0.66, 0.225)
    shell([(0.90, 0.36, 0.055, 0.0, 0.05), (0.80, 0.47, 0.075, 0.0, 0.07), (0.64, 0.50, 0.085, 0.0, 0.08), (0.50, 0.44, 0.08, 0.0, 0.07)][::-1], 0.008, *paint)  # over the front wheel
    shell([(0.26, 0.92, 0.12, -0.02, 0.01), (0.36, 0.93, 0.15, 0.05, 0.02), (0.40, 1.00, 0.16, 0.08, 0.03), (0.30, 1.06, 0.13, 0.03, 0.03), (0.22, 1.05, 0.10, 0.0, 0.03)], 0.02, *paint)
    p.pad(-0.075, 0.075, 0.335, 0.405, 0.945, 1.015, 0.03, (0.62, 0.64, 0.64), "gloss")
    for s in (-1, 1):
        p.tube((s * 0.10, 0.34, 1.02), (s * 0.30, 0.27, 1.03), 0.011, DARK, "metal", 7)
        p.tube((s * 0.23, 0.295, 1.027), (s * 0.35, 0.25, 1.032), 0.018, DARK, "rubber", 8)
        p.wire([(s * 0.22, 0.31, 1.03), (s * 0.27, 0.34, 1.14), (s * 0.30, 0.33, 1.18)], 0.005, DARK, sides=5)
        p.pad(*sorted((s * 0.26, s * 0.37)), 0.32, 0.345, 1.16, 1.23, 0.012, DARK, "gloss")
        p.quad(*((x, 0.317, z) for x, z in ((s * 0.315 - 0.045, 1.17), (s * 0.315 + 0.045, 1.17), (s * 0.315 + 0.045, 1.22), (s * 0.315 - 0.045, 1.22))), (0.72, 0.75, 0.74), "mirror")
        p.tube((s * 0.075, 0.66, 0.225), (s * 0.06, 0.42, 0.80), 0.016, STEEL, "metal", 7)
    if large:  # a screen against the wind
        p.skin([[(0.17 * w * u, y - 0.05 * u * u, z) for u in np.linspace(-1, 1, 5)] for y, z, w in ((0.42, 1.02, 0.85), (0.36, 1.20, 1.0), (0.28, 1.36, 0.8))], 0.0, (0.05, 0.055, 0.06), "gloss")
    _turned(p, 0, np.array([0.0, 0.42, 0.80]), (0.0, -0.24, 0.575), steer)
    _tyre(p, -0.60, 0.225)
    shell([(0.40, 0.30, 0.18, 0.05, 0.0), (0.46, 0.45, 0.21, 0.10, 0.0), (0.44, 0.65, 0.20, 0.11, 0.0), (0.38, 0.82, 0.15, 0.09, 0.0), (0.33, 0.93, 0.11, 0.05, 0.0)], 0.02, *paint)
    p.pad(-0.18, 0.18, -0.16, 0.42, 0.26, 0.335, 0.02, (0.05, 0.05, 0.052), "rubber")
    for s in (-1, 1):  # flanks below the saddle
        rows = [[(s * x, y, z) for y, x, z in line] for line in (((-0.08, 0.13, 0.33), (-0.30, 0.16, 0.34), (-0.60, 0.16, 0.42), (-0.86, 0.09, 0.55)), ((-0.06, 0.16, 0.48), (-0.30, 0.205, 0.50), (-0.60, 0.20, 0.55), (-0.88, 0.12, 0.62)), ((-0.08, 0.14, 0.66), (-0.30, 0.17, 0.67), (-0.60, 0.17, 0.69), (-0.88, 0.10, 0.70)))]
        p.skin(rows if s > 0 else [r[::-1] for r in rows], 0.01, *paint)
        p.pad(*sorted((s * 0.10, s * 0.145)), -0.90, -0.84, 0.60, 0.65, 0.01, (0.40, 0.02, 0.02), "gloss")
    p.b(-0.13, 0.13, -0.10, -0.06, 0.33, 0.66, (0.05, 0.05, 0.052), "rubber", sides="Y")
    saddle = (0.17, 0.085, 0.045) if large else (0.03, 0.03, 0.032)
    p.skin([[(0.155 * w * u, y, z - 0.05 * u ** 4) for u in across] for y, z, w in ((-0.86, 0.75, 0.7), (-0.70, 0.79, 0.95), (-0.45, 0.785, 1.0), (-0.22, 0.755, 0.95), (-0.02, 0.73, 0.6))], 0.09, saddle, "gloss")
    if large:  # and a box behind the rider
        p.pad(-0.19, 0.19, -1.12, -0.78, 0.82, 1.02, 0.05, (0.06, 0.06, 0.064), "gloss"), p.pad(-0.195, 0.195, -1.125, -0.775, 1.02, 1.11, 0.045, *paint)
        p.b(-0.13, 0.13, -1.10, -0.70, 0.79, 0.82, DARK, "metal")
    else:
        p.wire([(-0.10, -0.80, 0.74), (-0.10, -0.95, 0.78), (0.10, -0.95, 0.78), (0.10, -0.80, 0.74)], 0.012, DARK, sides=7)
    p.b(-0.13, 0.13, -0.945, -0.935, 0.36, 0.50, (0.62, 0.62, 0.60), "gloss")
    p.b(-0.10, 0.10, -0.949, -0.948, 0.405, 0.46, DARK, "gloss", sides="y")
    p.wire([(0.13, -0.10, 0.20), (0.15, -0.45, 0.20), (0.15, -0.80, 0.30)], 0.035, (0.10, 0.10, 0.105), "metal", 9)
    p.pad(-0.16, 0.02, -0.72, -0.20, 0.16, 0.33, 0.03, (0.14, 0.14, 0.145), "metal")
    _turned(p, 0, np.zeros(3), (0, 1, 0), -lean)
    p.wire([(-0.12, -0.25, 0.18), (-0.16 - 0.08 * (lean > 0), -0.36, 0.0)], 0.012, STEEL, sides=6)


@piece(0.72, 1.85, 1.1)
def scooter(p):
    _scooter(p)


@piece(0.80, 1.85, 1.1)
def scooter_b(p):
    """On its side stand, as most people leave it: it leans, and the handlebar is locked to the left."""
    _scooter(p, 32.0, 7.0)


@piece(0.76, 2.0, 1.1)
def scooter_c(p):
    """A larger one with a screen and a box."""
    _scooter(p, -14.0, large=True)


# ---------------------------------------------------------------- to get fit

FRAME = (0.055, 0.058, 0.062)


def _disc(p, x0, x1, y, z, r, colour=DARK, sides: int = 22) -> None:
    """A weight or flywheel whose axle runs along x."""
    a = np.linspace(0, 2 * np.pi, sides, endpoint=False)
    rows = [[(x, y + k * np.cos(t), z + k * np.sin(t)) for t in a] for x, k in ((x0, 0.02), (x0, r * 0.93), (x0 + 0.25 * (x1 - x0), r), (x1 - 0.25 * (x1 - x0), r), (x1, r * 0.93), (x1, 0.02))]
    p.skin(rows[::-1], 0.0, colour, "rubber", closed=True)


@piece(0.55, 1.75, 1.0)
def bicycle(p):
    """It looks along +y and leans on its stand."""
    paint = (ANY, "gloss", 8, 1)
    a = np.linspace(0, 2 * np.pi, 26, endpoint=False)
    for y in (0.53, -0.50):
        p.skin([[(x, y + k * np.cos(s), 0.335 + k * np.sin(s)) for s in a] for x, k in ((0.018, 0.312), (0.016, 0.330), (0.0, 0.336), (-0.016, 0.330), (-0.018, 0.312))], 0.0, (0.03, 0.03, 0.032), "rubber", closed=True)
        p.wire([(0, y + 0.31 * np.cos(s), 0.335 + 0.31 * np.sin(s)) for s in np.linspace(0, 2 * np.pi, 25)], 0.008, STEEL, sides=5)
        for k in range(14):
            s = 2 * np.pi * k / 14
            p.tube((0.015 * (-1) ** k, y, 0.335), (0, y + 0.31 * np.cos(s), 0.335 + 0.31 * np.sin(s)), 0.0014, STEEL, "metal", 3)
        p.tube((-0.05, y, 0.335), (0.05, y, 0.335), 0.018, STEEL, "metal", 8)
    seat, crank, head, low = (0, -0.20, 0.80), (0, -0.07, 0.29), (0, 0.33, 0.84), (0, 0.36, 0.72)
    for p0, p1, r in ((crank, (0, -0.21, 0.84), 0.016), ((0, -0.185, 0.74), head, 0.016), (crank, low, 0.019), ((0, 0.32, 0.90), low, 0.020)):
        p.tube(p0, p1, r, *paint)
    for x in (-0.045, 0.045):
        p.tube((x, -0.50, 0.335), (x * 0.3, -0.07, 0.29), 0.009, *paint)
        p.tube((x, -0.50, 0.335), (x * 0.3, -0.19, 0.74), 0.008, *paint)
        p.wire([(x * 0.9, 0.36, 0.72), (x, 0.42, 0.55), (x, 0.53, 0.335)], 0.010, ANY, "gloss", 7, 1)
    p.tube((0, -0.21, 0.84), (0, -0.225, 0.92), 0.012, STEEL, "metal", 7)
    p.skin([[(x * w, y, 0.95 - 0.02 * (x / 0.075) ** 2 + dz) for x in np.linspace(-0.075, 0.075, 7)] for y, w, dz in ((-0.36, 0.7, 0.012), (-0.30, 1.0, 0.01), (-0.24, 0.8, 0.0), (-0.16, 0.35, 0.0), (-0.08, 0.2, -0.008))], 0.035, (0.05, 0.03, 0.02), "rubber")
    p.tube((0, 0.32, 0.90), (0, 0.35, 0.97), 0.012, STEEL, "metal", 7)
    p.wire([(-0.27, 0.16, 0.98), (-0.25, 0.26, 1.0), (-0.12, 0.36, 0.98), (0.12, 0.36, 0.98), (0.25, 0.26, 1.0), (0.27, 0.16, 0.98)], 0.011, STEEL, sides=7)
    for s in (-1, 1):
        p.tube((s * 0.262, 0.20, 0.993), (s * 0.272, 0.10, 0.968), 0.016, DARK, "rubber", 8)
    _disc(p, 0.028, 0.036, -0.07, 0.29, 0.085, STEEL, 18)
    for s in (-1, 1):
        q = np.array([s * 0.06, -0.07 + 0.165 * s * 0.8, 0.29 - 0.165 * s * 0.6])
        p.tube((s * 0.045, -0.07, 0.29), q, 0.009, STEEL, "metal", 6)
        p.b(*sorted((q[0], q[0] + s * 0.09)), q[1] - 0.035, q[1] + 0.035, q[2] - 0.01, q[2] + 0.01, DARK, "rubber")
    for z in (0.205, 0.375):
        p.tube((0.032, -0.07, z), (0.03, -0.50, 0.335 + (z - 0.29) * 0.45), 0.004, (0.10, 0.09, 0.08), "metal", 4)
    for x in np.linspace(-0.14, 0.14, 7):  # the basket in front
        p.wire([(x, 0.40, 0.99), (x * 0.8, 0.42, 0.76), (x * 0.8, 0.60, 0.76), (x, 0.66, 0.99)], 0.003, DARK, sides=4)
    for z, w, y0, y1 in ((0.99, 0.14, 0.40, 0.66), (0.90, 0.13, 0.405, 0.64), (0.82, 0.12, 0.41, 0.62)):
        p.wire([(-w, y0, z), (w, y0, z), (w, y1, z), (-w, y1, z), (-w, y0, z)], 0.003, DARK, sides=4)
    p.tube((-0.04, -0.12, 0.27), (-0.17, -0.16, 0.0), 0.008, STEEL, "metal", 6)


@piece(0.72, 0.85, 1.75)
def arcade(p):
    """A game from the eighties that somebody has saved; one plays at +y."""
    side = [(-0.40, 0.0), (0.30, 0.0), (0.30, 0.72), (0.40, 0.86), (0.36, 0.98), (0.10, 1.06), (-0.04, 1.42), (0.14, 1.52), (0.14, 1.75), (-0.40, 1.75)]
    for x0, x1 in ((-0.36, -0.335), (0.335, 0.36)):
        faces = _cut(Polygon(side))
        n = len(faces)
        for x, flip in ((x0, True), (x1, False)):
            k = np.arange(n).reshape(-1, 3)
            p.add(np.c_[np.full(n, x), faces], k[:, ::-1] if flip else k, ANY, "gloss", 1)
        for (y0, z0), (y1, z1) in zip(side, side[1:] + side[:1]):
            p.quad((x1, y0, z0), (x0, y0, z0), (x0, y1, z1), (x1, y1, z1), DARK, "rubber")
    x = 0.335
    p.quad((x, 0.27, 0.0), (-x, 0.27, 0.0), (-x, 0.27, 0.72), (x, 0.27, 0.72), DARK, "gloss")
    p.pad(-0.13, 0.13, 0.26, 0.285, 0.22, 0.52, 0.01, (0.10, 0.10, 0.105), "metal")
    for s in (-0.05, 0.05):
        p.b(s - 0.012, s + 0.012, 0.285, 0.289, 0.44, 0.47, (0.70, 0.10, 0.04), "lamp", sides="Y")
    p.quad((x, 0.38, 0.88), (-x, 0.38, 0.88), (-x, 0.09, 1.04), (x, 0.09, 1.04), (0.06, 0.06, 0.09), "gloss")
    p.quad((x, 0.27, 0.72), (-x, 0.27, 0.72), (-x, 0.38, 0.88), (x, 0.38, 0.88), DARK, "gloss")
    for s in (-0.20, 0.10):
        p.tube((s, 0.24, 0.955), (s, 0.27, 1.03), 0.006, STEEL, "metal", 6)
        p.lathe(s, 0.275, [(0.004, 1.02), (0.02, 1.03), (0.024, 1.045), (0.018, 1.062), (0.0, 1.068)], RED, "gloss", 10)
        for k, c in enumerate(((0.05, 0.22, 0.50), (0.60, 0.45, 0.05), (0.08, 0.35, 0.12))):
            p.round(s + 0.08 + 0.05 * k, 0.235 + 0.012 * (k % 2), 0.95, 0.975, 0.016, c, "gloss", sides=10)
    p.quad((x, 0.09, 1.045), (-x, 0.09, 1.045), (-x, -0.05, 1.42), (x, -0.05, 1.42), DARK, "gloss")
    p.show((0.27, 0.082, 1.085), (-0.27, 0.082, 1.085), (-0.27, -0.032, 1.39), (0.27, -0.032, 1.39), "screen", None, "screen")
    p.quad((x, -0.04, 1.42), (-x, -0.04, 1.42), (-x, 0.13, 1.52), (x, 0.13, 1.52), DARK, "gloss")
    p.quad((x, 0.13, 1.52), (-x, 0.13, 1.52), (-x, 0.13, 1.74), (x, 0.13, 1.74), (0.85, 0.42, 0.10), "lamp")
    for k, s in enumerate(np.linspace(-0.24, 0.24, 7)):
        p.b(s - 0.022, s + 0.022, 0.13, 0.133, 1.57 + 0.02 * (k % 2), 1.68 - 0.02 * (k % 2), (0.10, 0.02, 0.14), "gloss", sides="Y")


@piece(0.8, 2.0, 0.0)
def sleeping_bag(p):
    """Somebody stays here over night."""
    p.pad(-0.38, 0.38, -0.98, 0.98, 0, 0.03, 0.012, (0.05, 0.10, 0.09), "rubber")
    turn = np.random.default_rng(4)
    rows = [[(0.33 * w * np.cos(s), y, 0.035 + (0.09 * h + 0.012 * turn.random()) * np.sin(s)) for s in np.linspace(0, np.pi, 11)[::-1]] for y, w, h in ((-0.95, 0.45, 0.5), (-0.85, 0.75, 0.9), (-0.6, 0.85, 1.1), (-0.3, 0.92, 1.3), (0.0, 1.0, 1.35), (0.25, 1.0, 1.1), (0.45, 0.98, 0.5), (0.55, 0.9, 0.3))]
    p.skin(rows[::-1], 0.0, ANY, "carpet", 1)
    p.pad(-0.24, 0.24, 0.62, 0.92, 0.03, 0.13, 0.05, (0.52, 0.50, 0.44), "carpet")


@piece(0.88, 1.95, 1.4)
def treadmill(p):
    """The runner looks along +y."""
    p.pad(-0.42, 0.42, -0.97, 0.62, 0.05, 0.17, 0.02, FRAME, "gloss")
    p.pad(-0.40, 0.40, 0.40, 0.95, 0.05, 0.30, 0.05, FRAME, "gloss")
    p.b(-0.26, 0.26, -0.94, 0.42, 0.17, 0.178, (0.028, 0.029, 0.03), "rubber", sides="xXyYZ")
    for x in (-0.345, 0.345):
        p.b(x - 0.065, x + 0.065, -0.95, 0.42, 0.17, 0.182, (0.22, 0.225, 0.23), "metal", sides="xXyYZ")
        s = np.sign(x)
        p.wire([(s * 0.39, 0.66, 0.28), (s * 0.39, 0.80, 0.80), (s * 0.38, 0.84, 1.18)], 0.034, STEEL, sides=8)
        p.wire([(s * 0.39, 0.79, 1.02), (s * 0.40, 0.55, 1.03), (s * 0.40, 0.18, 0.98)], 0.021, FRAME, "rubber", 8)
    p.slope(-0.42, 0.42, 0.62, 1.10, 0.86, 1.16, 0.04, FRAME, "gloss")
    p.slope(-0.36, 0.36, 0.78, 1.18, 0.92, 1.54, 0.035, FRAME, "gloss")
    p.show((-0.27, 0.7765, 1.225), (0.27, 0.7765, 1.225), (0.27, 0.893, 1.52), (-0.27, 0.893, 1.52), "screen", None, "screen")
    p.wire([(-0.22, 0.60, 1.07), (0.0, 0.50, 1.06), (0.22, 0.60, 1.07)], 0.018, FRAME, "rubber", 7)
    p.b(-0.025, 0.025, 0.70, 0.72, 1.135, 1.15, (0.45, 0.03, 0.02), "gloss")
    for x in (-0.22, 0.24):
        p.round(x, 0.72, 1.12, 1.24, 0.036, (0.28, 0.42, 0.50), "gloss", sides=10)


@piece(0.62, 1.2, 1.2)
def bike(p):
    """The rider looks along +y."""
    for y in (-0.52, 0.50):
        p.tube((-0.27, y, 0.05), (0.27, y, 0.05), 0.032, FRAME, "metal", 8)
        for x in (-0.27, 0.27):
            p.round(x, y, 0, 0.05, 0.035, DARK, "rubber", sides=8)
    p.tube((0, -0.52, 0.06), (0, 0.50, 0.08), 0.035, STEEL, "metal", 8)
    _disc(p, -0.02, 0.02, 0.26, 0.37, 0.235, (0.20, 0.205, 0.21), 28)
    for x in (-0.055, 0.055):
        p.tube((x, 0.48, 0.10), (x, 0.24, 0.70), 0.016, FRAME, "metal", 7)
    p.wire([(0, -0.30, 0.08), (0, -0.16, 0.62), (0, -0.24, 0.92)], 0.026, FRAME, sides=8)
    p.wire([(0, -0.10, 0.28), (0, 0.24, 0.70), (0, 0.36, 1.05)], 0.026, FRAME, sides=8)
    p.skin([[(x * w, y, 0.97 + 0.03 * (1 - (x / 0.13) ** 2) - drop) for x in np.linspace(-0.13, 0.13, 7)] for y, w, drop in ((-0.40, 0.75, 0.02), (-0.34, 1.0, 0.0), (-0.26, 0.85, 0.0), (-0.16, 0.34, 0.01), (-0.06, 0.22, 0.03))], 0.05, DARK, "rubber")
    p.wire([(-0.21, 0.52, 1.10), (-0.21, 0.36, 1.08), (0.21, 0.36, 1.08), (0.21, 0.52, 1.10)], 0.017, DARK, "rubber", 8)
    p.slope(-0.09, 0.09, 0.40, 1.12, 0.45, 1.24, 0.02, DARK, "gloss")
    p.quad((-0.075, 0.3995, 1.13), (0.075, 0.3995, 1.13), (0.075, 0.441, 1.23), (-0.075, 0.441, 1.23), (0.20, 0.26, 0.20), "gloss")
    _disc(p, 0.045, 0.06, -0.05, 0.30, 0.10, STEEL, 16)
    for x, a in ((0.09, 0.6), (-0.09, 0.6 + np.pi)):
        y, z = -0.05 + 0.17 * np.cos(a), 0.30 + 0.17 * np.sin(a)
        p.tube((x, -0.05, 0.30), (x, y, z), 0.012, STEEL, "metal", 6)
        s = np.sign(x)
        p.b(*sorted((x, x + s * 0.10)), y - 0.045, y + 0.045, z - 0.012, z + 0.012, DARK, "rubber")


@piece(1.9, 0.62, 1.05)
def dumbbells(p):
    """Three slanted shelves of pairs, heavy ones below."""
    for k, z in enumerate((0.24, 0.56, 0.88)):
        y = 0.12 - 0.13 * k
        p.slope(-0.93, 0.93, y + 0.15, z - 0.03, y - 0.15, z + 0.05, 0.012, FRAME, "metal")
        p.b(-0.93, 0.93, y + 0.145, y + 0.16, z - 0.035, z, FRAME, "metal", sides="xXyYzZ")
        r, count = (0.080, 0.066, 0.052)[k], (7, 8, 10)[k]
        for x in np.linspace(-0.93 + r * 1.35, 0.93 - r * 1.35, count):
            c, up = np.array([x, y, z + 0.02 + r]), 0.26
            for s in (-1, 1):  # hexagonal heads
                a0, a1 = c + (0, s * 0.055, -s * 0.055 * up), c + (0, s * 0.135, -s * 0.135 * up)
                p.tube(*((a0, a1) if s > 0 else (a1, a0)), r, DARK, "rubber", 6)
                ring = [(x + r * np.cos(t), c[1] + s * 0.135, c[2] - s * 0.135 * up + r * np.sin(t)) for t in np.linspace(0, 2 * np.pi, 6, endpoint=False)]
                p.add(ring, [[0, i + 1, i] if s > 0 else [0, i, i + 1] for i in range(1, 5)], (0.05, 0.05, 0.054), "rubber")
            p.tube(c + (0, -0.06, 0.06 * up), c + (0, 0.06, -0.06 * up), 0.015, STEEL, "metal", 7)
    for x in (-0.91, 0.91):
        p.slope(x - 0.025, x + 0.025, 0.27, 0.03, -0.22, 1.05, 0.05, FRAME, "metal")
        p.b(x - 0.03, x + 0.03, -0.29, 0.30, 0, 0.05, FRAME, "metal")


def _bar(p, y, z, plates) -> None:
    """A long bar with discs, half as wide as a man is tall on each side."""
    p.tube((-1.05, y, z), (1.05, y, z), 0.014, STEEL, "metal", 8)
    for s in (-1, 1):
        p.tube((s * 0.66, y, z), (s * 1.05, y, z), 0.025, STEEL, "metal", 9)
        x = 0.70
        for r, wide, c in plates:
            _disc(p, *sorted((s * x, s * (x + wide))), y, z, r, c)
            x += wide + 0.006


@piece(1.45, 1.75, 1.2)
def weights(p):
    """Bench press."""
    p.pad(-0.14, 0.14, -0.78, 0.44, 0.40, 0.47, 0.025, (0.028, 0.028, 0.03), "gloss")
    p.b(-0.035, 0.035, -0.72, 0.42, 0.33, 0.39, FRAME, "metal")
    p.tube((0, -0.62, 0.36), (0, -0.62, 0.05), 0.03, FRAME, "metal", 8)
    p.b(-0.26, 0.26, -0.66, -0.58, 0, 0.05, FRAME, "metal")
    for x in (-0.52, 0.52):
        p.b(x - 0.035, x + 0.035, 0.42, 0.49, 0, 1.08, FRAME, "metal")
        p.b(x - 0.035, x + 0.035, 0.10, 0.80, 0, 0.05, FRAME, "metal")
        p.b(x - 0.03, x + 0.03, 0.36, 0.42, 0.98, 1.0, STEEL, "metal")
        p.b(x - 0.03, x + 0.03, 0.345, 0.36, 0.98, 1.05, STEEL, "metal")
    p.b(-0.52, 0.52, 0.43, 0.48, 0.22, 0.28, FRAME, "metal")
    _bar(p, 0.39, 1.015, ((0.225, 0.035, DARK), (0.17, 0.028, (0.03, 0.09, 0.22))))


@piece(1.6, 1.5, 2.3)
def power_rack(p):
    """A cage for lifting, the bar on its hooks."""
    for x in (-0.60, 0.60):
        for y in (-0.55, 0.55):
            p.b(x - 0.035, x + 0.035, y - 0.035, y + 0.035, 0, 2.25, FRAME, "metal")
            for z in np.arange(0.4, 2.1, 0.12):
                p.b(x - 0.036, x + 0.036, y - 0.012, y + 0.012, z, z + 0.024, (0.004, 0.004, 0.004), "rubber", sides="xX")
        for z in (0.0, 2.18):
            p.b(x - 0.034, x + 0.034, -0.52, 0.52, z, z + 0.07, FRAME, "metal")
        p.tube((x, -0.55, 0.72), (x, 0.55, 0.72), 0.02, (0.40, 0.05, 0.03), "metal", 8)
        p.b(x - 0.03, x + 0.03, 0.585, 0.68, 1.30, 1.33, STEEL, "metal")
        p.b(x - 0.03, x + 0.03, 0.665, 0.68, 1.33, 1.39, STEEL, "metal")
    for y in (-0.55, 0.55):
        p.tube((-0.60, y, 2.215), (0.60, y, 2.215), 0.018, STEEL, "metal", 8)
    p.b(-0.57, 0.57, -0.585, -0.515, 0.02, 0.09, FRAME, "metal")
    _bar(p, 0.625, 1.35, ((0.225, 0.045, (0.32, 0.035, 0.03)), (0.225, 0.035, DARK)))


@piece(1.3, 1.5, 2.1)
def cable_station(p):
    """Two towers of weights, cables, a seat between them; one looks along +y."""
    for x in (-0.50, 0.50):
        p.pad(x - 0.13, x + 0.13, -0.72, -0.45, 0, 2.05, 0.02, FRAME, "gloss")
        p.b(x - 0.10, x + 0.10, -0.449, -0.445, 0.25, 1.75, (0.10, 0.105, 0.11), "gloss", sides="Y")
        for z in np.arange(0.30, 1.05, 0.055):
            p.b(x - 0.085, x + 0.085, -0.445, -0.43, z, z + 0.045, (0.04, 0.041, 0.043), "rubber", sides="xXYzZ")
        p.b(x - 0.012, x + 0.012, -0.43, -0.415, 0.60, 0.615, (0.55, 0.40, 0.05), "gloss")
        s = np.sign(x)
        p.wire([(x, -0.40, 1.95), (x - s * 0.06, 0.10, 1.35)], 0.004, DARK, "rubber", 4)
        p.wire([(x - s * 0.06 - 0.05, 0.10, 1.22), (x - s * 0.06, 0.10, 1.36), (x - s * 0.06 + 0.05, 0.10, 1.22), (x - s * 0.06 - 0.05, 0.10, 1.22)], 0.010, DARK, "rubber", 6)
    p.b(-0.40, 0.40, -0.66, -0.58, 1.95, 2.03, FRAME, "metal")
    p.b(-0.04, 0.04, -0.60, 0.55, 0.0, 0.06, FRAME, "metal")
    p.b(-0.03, 0.03, 0.02, 0.10, 0.06, 0.44, FRAME, "metal")
    p.pad(-0.19, 0.19, -0.12, 0.30, 0.44, 0.52, 0.03, (0.16, 0.025, 0.02), "gloss")
    p.pad(-0.17, 0.17, -0.22, -0.13, 0.56, 1.15, 0.03, (0.16, 0.025, 0.02), "gloss")
    p.b(-0.03, 0.03, -0.56, -0.22, 0.80, 0.86, FRAME, "metal")


@piece(1.5, 0.45, 0.7)
def kettlebells(p):
    for z in (0.06, 0.46):
        p.b(-0.74, 0.74, -0.19, 0.19, z, z + 0.03, FRAME, "metal")
    for x in (-0.72, 0.72):
        p.b(x - 0.02, x + 0.02, -0.20, 0.20, 0, 0.66, FRAME, "metal")
    for k, x in enumerate(np.linspace(-0.58, 0.58, 6)):
        for z, r, c in ((0.49, 0.062, ((0.42, 0.30, 0.03), (0.04, 0.12, 0.28), (0.32, 0.04, 0.03))[k % 3]), (0.09, 0.082, DARK)):
            p.lathe(x, 0, [(r * 0.62, z), (r * 0.98, z + r * 0.6), (r, z + r), (r * 0.85, z + r * 1.5), (r * 0.42, z + r * 1.86), (0.01, z + r * 1.9)], c, "rubber", 14)
            p.wire([(x + r * 0.75 * np.cos(t) * 1.0, 0, z + r * 1.62 + r * 0.95 * np.sin(t)) for t in np.linspace(0, np.pi, 8)], 0.013, STEEL if r > 0.07 else c, "rubber", 7)


@piece(0.6, 2.2, 0.9)
def rower(p):
    """The rower looks along +y."""
    p.b(-0.04, 0.04, -1.05, 0.55, 0.32, 0.38, STEEL, "metal")
    p.pad(-0.16, 0.16, -0.55, -0.28, 0.40, 0.45, 0.02, DARK, "rubber")
    p.b(-0.22, 0.22, -1.06, -1.0, 0, 0.05, FRAME, "metal")
    p.b(-0.03, 0.03, -1.05, -1.0, 0.05, 0.33, FRAME, "metal")
    _disc(p, -0.10, 0.10, 0.80, 0.42, 0.27, (0.05, 0.052, 0.055), 26)
    for x in (-0.24, 0.24):
        p.tube((x, 0.98, 0.03), (x * 0.4, 0.55, 0.36), 0.022, FRAME, "metal", 7)
    for x in (-0.15, 0.15):
        p.slope(x - 0.055, x + 0.055, 0.26, 0.24, 0.40, 0.48, 0.015, DARK, "rubber")
    p.tube((-0.23, 0.42, 0.56), (0.23, 0.42, 0.56), 0.014, OAK, "timber", 7)
    p.wire([(0, 0.62, 0.62), (0, 0.42, 1.02)], 0.014, FRAME, sides=6)
    p.pad(-0.09, 0.09, 0.37, 0.41, 0.98, 1.14, 0.01, DARK, "gloss")


@piece(3.0, 0.25)
def truss(p):
    """3 m of a girder below the roof of a hall, 1 m high."""
    grey = (0.40, 0.41, 0.42)
    for z in (-0.12, -1.12):
        p.b(-1.5, 1.5, -0.06, 0.06, z - 0.05, z + 0.05, grey, "gloss", sides="yYzZ")
    for x0, x1 in ((-1.5, -0.75), (0.0, -0.75), (0.0, 0.75), (1.5, 0.75)):
        p.tube((x0, 0, -0.12), (x1, 0, -1.12), 0.035, grey, "gloss", 7)
