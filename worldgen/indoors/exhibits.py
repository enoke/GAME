"""What stands on plinths and in glass cases. The same rules as in pieces.py hold."""

from __future__ import annotations

import numpy as np

from .pieces import ANY, OAK, WHITE, clear, piece
from .props import _ball

BRONZE, STONE = (0.16, 0.10, 0.045), (0.42, 0.40, 0.36)


def _block(p, top: float = 0.95, words: int = 3) -> None:
    p.b(-0.30, 0.30, -0.30, 0.30, 0, top, WHITE, "paint")
    p.rear(-0.10, 0.10, -0.302, top - 0.27, top - 0.16, "words", words)


@piece(0.7, 0.7, 1.2)
def plinth(p):
    """A glazed vase."""
    _block(p, words=6)
    p.lathe(0, 0, [(0.075, 0.95), (0.082, 0.965), (0.12, 1.02), (0.165, 1.10), (0.178, 1.18), (0.16, 1.26), (0.105, 1.33), (0.062, 1.37), (0.055, 1.41), (0.072, 1.445), (0.066, 1.445), (0.045, 1.40)], ANY, "gloss", 20, 1)


@piece(0.7, 0.7, 1.2)
def plinth_ring(p):
    """A ring of bronze that is thicker on one side."""
    _block(p)
    p.b(-0.09, 0.09, -0.07, 0.07, 0.95, 0.985, (0.03, 0.03, 0.03), "gloss")
    a, b = np.linspace(0, 2 * np.pi, 28, endpoint=False), np.linspace(0, 2 * np.pi, 9, endpoint=False)
    thick = 0.036 + 0.022 * np.cos(a + 0.7)
    grid = [[((0.19 + r * np.cos(t)) * np.sin(s), r * np.sin(t) * 1.3, 1.212 - (0.19 + r * np.cos(t)) * np.cos(s)) for t in b] for s, r in zip((*a, a[0]), (*thick, thick[0]))]
    p.skin(grid, 0.0, BRONZE, "metal", 0, closed=True)


@piece(0.7, 0.7, 1.2)
def plinth_stones(p):
    """River stones laid on one another."""
    _block(p, 0.80)
    z = 0.80
    for k, (r, h) in enumerate(((0.20, 0.075), (0.155, 0.062), (0.17, 0.05), (0.105, 0.055), (0.07, 0.04), (0.042, 0.03))):
        _ball(p, 0.022 * (-1) ** k, 0.012 * (k % 3 - 1), z + h * 0.94, (r, r * (0.74 + 0.05 * (k % 3)), h), tuple(c * (0.55 + 0.17 * (k * 2 % 4)) for c in STONE), "paint", sides=16, rows=8)
        z += 1.86 * h


@piece(0.7, 0.7, 1.2)
def plinth_bowls(p):
    """Three tea bowls from the kiln, one of them lying."""
    _block(p, 0.88, 6)
    for x, y, s, c in ((-0.13, 0.05, 1.0, ANY), (0.13, 0.09, 0.8, (0.34, 0.40, 0.38)), (0.05, -0.14, 0.66, (0.10, 0.07, 0.05))):
        p.lathe(x, y, [(r * s, 0.88 + z * s) for r, z in ((0.045, 0), (0.048, 0.015), (0.09, 0.045), (0.115, 0.10), (0.122, 0.155), (0.115, 0.155), (0.105, 0.10), (0.07, 0.045), (0.0, 0.03))], c, "gloss", 18, 1 if c is ANY else 0)


@piece(0.7, 0.7, 1.2)
def plinth_wave(p):
    """A twisted leaf of polished stone."""
    _block(p)
    rows = []
    for t in np.linspace(0, 1, 13):
        a, w = 2.3 * t, 0.115 * np.sin(np.pi * (0.12 + 0.80 * t)) + 0.012
        d = np.array([np.cos(a), np.sin(a)])
        rows.append([(*(d * s * w + np.array([-d[1], d[0]]) * 0.035 * (1 - s * s)), 0.95 + 0.52 * t) for s in np.linspace(-1, 1, 7)])
    p.skin(rows, 0.03, ANY, "gloss", 1)


@piece(1.3, 0.65, 1.2)
def glass_case(p):
    """A table with a glass box: old instruments, letters and photographs."""
    p.legs(0.60, 0.28, 0.78, OAK, 0.045, "timber")
    p.b(-0.65, 0.65, -0.325, 0.325, 0.74, 0.84, OAK, "timber")
    p.b(-0.62, 0.62, -0.295, 0.295, 0.84, 0.845, (0.30, 0.055, 0.05), "carpet", sides="Z")
    for x, kind, k in ((-0.47, "art", 5), (-0.19, "words", 1), (0.12, "art", 8), (0.44, "words", 3)):
        half = 0.088 if kind == "art" else 0.0605
        p.lying(x - 0.11, x + 0.11, -0.11 - half, -0.11 + half, 0.848, kind, k)
    p.lathe(-0.36, 0.15, [(0.07, 0.845), (0.07, 0.86), (0.012, 0.87), (0.012, 0.93), (0.05, 0.95), (0.05, 0.965), (0.0, 0.97)], BRONZE, "metal", 16)
    _ball(p, 0.0, 0.14, 0.93, 0.06, (0.30, 0.36, 0.34), "gloss", sides=14)
    p.b(-0.045, 0.045, 0.095, 0.185, 0.845, 0.872, OAK, "timber")
    p.b(0.24, 0.44, 0.08, 0.21, 0.845, 0.93, (0.14, 0.09, 0.05), "timber")
    p.lathe(0.34, 0.145, [(0.05, 0.93), (0.05, 0.95), (0.03, 0.96), (0.0, 0.96)], BRONZE, "metal", 14)
    for y in (-0.315, 0.315):
        clear(p, -0.64, 0.64, y, 0.84, y, 1.13)
        p.b(-0.645, 0.645, y - 0.006, y + 0.006, 1.125, 1.137, (0.10, 0.10, 0.10), "metal")
    for x in (-0.639, 0.639):
        p.b(x - 0.006, x + 0.006, -0.315, 0.315, 1.125, 1.137, (0.10, 0.10, 0.10), "metal")
        for y in (-0.315, 0.315):
            p.b(x - 0.006, x + 0.006, y - 0.006, y + 0.006, 0.84, 1.13, (0.10, 0.10, 0.10), "metal")
