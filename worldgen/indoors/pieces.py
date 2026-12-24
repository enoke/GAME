"""Furniture, made of few faces because hundreds stand in one house.

A piece stands on the origin, z up. It looks along +y: whoever sits on a chair or at a desk looks that way, and what
belongs against a wall has the wall behind it at -y. TALL says which pieces stop the player, with their footprint.
Run as a program to write godot/assets/indoors/pieces.land: python -m worldgen.indoors.pieces
"""

from __future__ import annotations

from pathlib import Path

import numpy as np

from .fabric import Sheet

STEEL, DARK, GREY, WHITE = (0.42, 0.43, 0.44), (0.035, 0.036, 0.04), (0.24, 0.245, 0.25), (0.62, 0.62, 0.60)
BEECH, OAK, WALNUT, PLY = (0.44, 0.30, 0.17), (0.34, 0.21, 0.11), (0.13, 0.072, 0.042), (0.50, 0.37, 0.23)
BLUE, GREEN, RED, ORANGE, YELLOW = (0.035, 0.10, 0.26), (0.05, 0.20, 0.10), (0.36, 0.035, 0.03), (0.50, 0.17, 0.03), (0.58, 0.40, 0.05)
SCREEN, CHINA, SKIN = (0.012, 0.014, 0.018), (0.68, 0.68, 0.66), (0.55, 0.52, 0.46)
ANY = (0.80, 0.80, 0.80)  # takes the colour that the place gives it

PIECES: dict[str, "Piece"] = {}
FOLDER = Path(__file__).resolve().parents[2] / "godot" / "assets" / "indoors"


class Piece(Sheet):
    """A sheet with short names for the shapes that furniture is made of."""

    def __init__(self, size: tuple[float, float], solid: float = 0.0):
        super().__init__()
        self.size = size  # width and depth on the floor
        self.tall = solid  # height of the block that stops the player, 0 for none

    def b(self, x0, x1, y0, y1, z0, z1, colour, material="paint", tint: float = 0.0, sides="xXyYzZ") -> None:
        self.box((x0, y0, z0), (x1, y1, z1), colour, material, tint, sides=sides)

    def legs(self, x: float, y: float, z: float, colour=STEEL, w: float = 0.028, material="metal") -> None:
        for i in (-1, 1):
            for j in (-1, 1):
                self.b(i * x - w / 2, i * x + w / 2, j * y - w / 2, j * y + w / 2, 0, z, colour, material, sides="xXyY")

    def round(self, x, y, z0, z1, r, colour, material="paint", tint: float = 0.0, sides: int = 8, top: bool = True, r1: float | None = None, bottom: bool = False) -> None:
        a = np.linspace(0, 2 * np.pi, sides, endpoint=False)
        r1 = r if r1 is None else r1
        low, high = np.c_[x + r * np.cos(a), y + r * np.sin(a), np.full(sides, z0)], np.c_[x + r1 * np.cos(a), y + r1 * np.sin(a), np.full(sides, z1)]
        i, j = np.arange(sides), (np.arange(sides) + 1) % sides
        self.add(np.concatenate([low, high]), np.concatenate([np.c_[i, j, j + sides], np.c_[i, j + sides, i + sides]]), colour, material, tint)
        fan = np.c_[np.zeros(sides - 2, int), np.arange(1, sides - 1), np.arange(2, sides)]
        if top and r1 > 0.004:
            self.add(high, fan, colour, material, tint)
        if bottom:
            self.add(low, fan[:, ::-1], colour, material, tint)

    def tube(self, p, q, r, colour, material="metal", sides: int = 5) -> None:
        p, q = np.asarray(p, float), np.asarray(q, float)
        way = (q - p) / np.linalg.norm(q - p)
        side = np.cross(way, (0, 0, 1.0) if abs(way[2]) < 0.9 else (0, 1.0, 0))
        side /= np.linalg.norm(side)
        up = np.cross(side, way)
        a = np.linspace(0, 2 * np.pi, sides, endpoint=False)[:, None]
        ring = r * (np.cos(a) * side - np.sin(a) * up)
        i, j = np.arange(sides), (np.arange(sides) + 1) % sides
        self.add(np.concatenate([p + ring, q + ring]), np.concatenate([np.c_[i, j, j + sides], np.c_[i, j + sides, i + sides]]), colour, material, 0.0)

    def slope(self, x0, x1, y0, z0, y1, z1, thick, colour, material="paint", tint: float = 0.0) -> None:
        """A tilted board from (y0, z0) to (y1, z1), thick across."""
        d = np.array([y1 - y0, z1 - z0])
        n = np.array([-d[1], d[0]]) / np.hypot(*d) * thick
        p = [(x0, y0, z0), (x1, y0, z0), (x1, y1, z1), (x0, y1, z1)]
        q = [(x, y + n[0], z + n[1]) for x, y, z in p]
        for f in ([q[0], q[1], q[2], q[3]], [p[3], p[2], p[1], p[0]], [p[0], p[1], q[1], q[0]], [p[2], p[3], q[3], q[2]], [p[1], p[2], q[2], q[1]], [p[3], p[0], q[0], q[3]]):
            self.quad(*f, colour, material, tint)


def piece(width: float, depth: float, solid: float = 0.0):
    def keep(make):
        p = Piece((width, depth), solid)
        make(p)
        PIECES[make.__name__.strip("_")] = p
        return make
    return keep


def _books(p, x0, x1, y0, y1, z, high, turn, back: bool = False, lot: float = 0.13) -> None:
    """Rows of spines: a few books to a face, or it would be too much for a library."""
    colours = [(0.30, 0.05, 0.04), (0.05, 0.10, 0.22), (0.06, 0.16, 0.10), (0.42, 0.37, 0.28), (0.10, 0.10, 0.11), (0.38, 0.22, 0.06), (0.46, 0.45, 0.42), (0.16, 0.07, 0.16)]
    x = x0
    while x < x1 - 0.02:
        w = min(turn.uniform(0.4, 1.0) * lot, x1 - x)
        h = high * turn.uniform(0.72, 0.98)
        p.b(x, x + w * 0.96, y0, y1, z, z + h, colours[turn.integers(len(colours))], "paint", sides="YxXZ" if not back else "yYxXZ")
        x += w


def _leaf(p, colour, material, pane: bool = False) -> None:
    p.b(0, 1, -0.02, 0.02, 0, 1, colour, material)
    for y, s in ((0.021, 1), (-0.021, -1)):
        face = lambda x0, x1, z0, z1, c, m: p.quad(*([(x1, y, z0), (x0, y, z0), (x0, y, z1), (x1, y, z1)] if s > 0 else [(x0, y, z0), (x1, y, z0), (x1, y, z1), (x0, y, z1)]), c, m)
        if pane:
            face(0.62, 0.80, 0.50, 0.86, (0.10, 0.12, 0.125), "gloss")
        face(0.0, 1.0, 0.0, 0.08, STEEL, "metal")
        p.b(0.84, 0.97, min(y, y + s * 0.045), max(y, y + s * 0.045), 0.47, 0.485, STEEL, "metal")


# ---------------------------------------------------------------- seats and tables

@piece(0.48, 0.52)
def chair(p):
    """Plastic shell on steel legs."""
    p.legs(0.19, 0.19, 0.43)
    p.b(-0.22, 0.22, -0.20, 0.23, 0.43, 0.46, ANY, "paint", 1)
    p.slope(-0.21, 0.21, -0.20, 0.52, -0.26, 0.84, 0.025, ANY, "paint", 1)
    for x in (-0.19, 0.19):
        p.tube((x, -0.19, 0.42), (x, -0.27, 0.80), 0.012, STEEL)


@piece(0.60, 0.80)
def tablet_chair(p):
    """課桌椅: a chair with a writing board on its right arm."""
    p.legs(0.20, 0.20, 0.43)
    p.b(-0.23, 0.21, -0.20, 0.22, 0.43, 0.46, BEECH, "timber")
    p.slope(-0.22, 0.20, -0.20, 0.54, -0.27, 0.84, 0.02, BEECH, "timber")
    p.tube((-0.20, -0.20, 0.42), (-0.20, -0.27, 0.80), 0.012, STEEL)
    p.tube((0.20, -0.20, 0.42), (0.20, -0.27, 0.80), 0.012, STEEL)
    p.tube((0.27, 0.0, 0.30), (0.27, 0.12, 0.70), 0.013, STEEL)
    p.b(-0.06, 0.32, 0.10, 0.42, 0.70, 0.725, PLY, "timber")
    p.b(-0.19, 0.19, -0.16, 0.16, 0.18, 0.20, STEEL, "metal")


@piece(0.66, 0.46, 0.76)
def school_desk(p):
    p.legs(0.29, 0.19, 0.72, STEEL)
    p.b(-0.33, 0.33, -0.23, 0.23, 0.72, 0.75, PLY, "timber")
    p.b(-0.28, 0.28, -0.18, 0.20, 0.58, 0.72, GREY, "metal", sides="xXYz")


@piece(1.6, 0.5, 0.76)
def lecture_table(p):
    """A table for three in a lecture hall, with a front board."""
    p.b(-0.8, 0.8, -0.25, 0.25, 0.71, 0.75, PLY, "timber")
    p.b(-0.78, 0.78, 0.21, 0.23, 0.22, 0.71, BEECH, "timber")
    for x in (-0.74, 0.74):
        p.b(x - 0.02, x + 0.02, -0.18, 0.21, 0, 0.71, GREY, "metal", sides="xXyY")


@piece(0.52, 0.56)
def hall_seat(p):
    """Upholstered seat of an auditorium, folded down."""
    p.b(-0.23, 0.23, -0.18, 0.26, 0.36, 0.46, ANY, "carpet", 1)
    p.slope(-0.23, 0.23, -0.16, 0.46, -0.27, 0.98, 0.07, ANY, "carpet", 1)
    for x in (-0.26, 0.26):
        p.b(x - 0.025, x + 0.025, -0.20, 0.20, 0, 0.60, DARK, "metal", sides="xXyYZ")


@piece(0.60, 0.62)
def office_chair(p):
    p.round(0, 0, 0.10, 0.43, 0.03, DARK, "metal", sides=6, top=False)
    for a in np.arange(5) * 2 * np.pi / 5:
        p.tube((0, 0, 0.10), (0.27 * np.cos(a), 0.27 * np.sin(a), 0.045), 0.018, DARK, sides=4)
    p.b(-0.24, 0.24, -0.20, 0.25, 0.43, 0.51, ANY, "carpet", 1)
    p.slope(-0.22, 0.22, -0.21, 0.56, -0.28, 0.98, 0.05, ANY, "carpet", 1)
    p.b(-0.02, 0.02, -0.27, -0.20, 0.40, 0.62, DARK, "metal", sides="xXy")


@piece(0.36, 0.36)
def stool(p):
    p.round(0, 0, 0.46, 0.50, 0.17, ANY, "paint", 1, sides=10, bottom=True)
    p.legs(0.11, 0.11, 0.46, STEEL, 0.024)


@piece(1.4, 0.7, 0.76)
def desk(p):
    """Desk with drawers; its user sits at -y."""
    p.b(-0.7, 0.7, -0.35, 0.35, 0.71, 0.74, ANY, "gloss", 1)
    p.b(-0.68, 0.68, 0.30, 0.32, 0.20, 0.71, GREY, "metal", sides="yY")
    p.b(0.27, 0.68, -0.32, 0.28, 0.06, 0.71, GREY, "metal", sides="xXyY")
    for z in (0.24, 0.42, 0.60):
        p.b(0.29, 0.66, -0.335, -0.32, z - 0.075, z + 0.075, (0.36, 0.365, 0.37), "metal", sides="yxXzZ")
    p.b(-0.68, -0.64, -0.32, 0.32, 0, 0.71, GREY, "metal", sides="xXyY")


@piece(0.55, 0.30)
def computer(p):
    """Screen, keyboard and mouse, to be put on a desk: z 0 is the table top."""
    p.b(-0.27, 0.27, 0.05, 0.075, 0.10, 0.42, DARK, "gloss")
    p.quad((-0.255, 0.049, 0.115), (0.255, 0.049, 0.115), (0.255, 0.049, 0.405), (-0.255, 0.049, 0.405), (0.02, 0.045, 0.09), "gloss")
    p.b(-0.03, 0.03, 0.06, 0.09, 0.01, 0.12, DARK, "metal", sides="xXyY")
    p.b(-0.11, 0.11, 0.0, 0.14, 0, 0.012, DARK, "metal", sides="xXyYZ")
    p.b(-0.21, 0.17, -0.16, -0.03, 0, 0.018, DARK, "rubber", sides="xXyYZ")
    p.b(0.22, 0.27, -0.14, -0.06, 0, 0.025, DARK, "rubber", sides="xXyYZ")


@piece(0.20, 0.44)
def tower(p):
    p.b(-0.09, 0.09, -0.21, 0.21, 0, 0.40, DARK, "metal", sides="xXyYZ")


@piece(1.4, 0.7, 0.76)
def table(p):
    p.b(-0.7, 0.7, -0.35, 0.35, 0.71, 0.74, ANY, "gloss", 1)
    p.legs(0.64, 0.29, 0.71, GREY, 0.04)


@piece(1.2, 1.2, 0.76)
def round_table(p):
    p.round(0, 0, 0.71, 0.745, 0.6, ANY, "gloss", 1, sides=16, bottom=True)
    p.round(0, 0, 0.03, 0.71, 0.045, STEEL, "metal", sides=8, top=False)
    p.round(0, 0, 0, 0.03, 0.30, STEEL, "metal", sides=12)


@piece(0.9, 0.9, 0.45)
def low_table(p):
    p.b(-0.45, 0.45, -0.45, 0.45, 0.38, 0.42, WALNUT, "timber")
    p.legs(0.40, 0.40, 0.38, DARK, 0.04)


@piece(1.9, 0.85, 0.7)
def sofa(p):
    p.b(-0.95, 0.95, -0.40, 0.42, 0.10, 0.42, ANY, "carpet", 1)
    p.b(-0.95, 0.95, -0.42, -0.20, 0.42, 0.80, ANY, "carpet", 1)
    for x in (-0.86, 0.86):
        p.b(x - 0.09, x + 0.09, -0.40, 0.42, 0.42, 0.60, ANY, "carpet", 1)
    p.legs(0.85, 0.33, 0.10, DARK, 0.05)
    p.b(-0.008, 0.008, -0.20, 0.425, 0.12, 0.425, DARK, "rubber", sides="xXYZ")


@piece(0.8, 0.8, 0.6)
def armchair(p):
    p.b(-0.40, 0.40, -0.36, 0.40, 0.10, 0.42, ANY, "carpet", 1)
    p.b(-0.40, 0.40, -0.40, -0.20, 0.42, 0.80, ANY, "carpet", 1)
    for x in (-0.33, 0.33):
        p.b(x - 0.07, x + 0.07, -0.36, 0.40, 0.42, 0.58, ANY, "carpet", 1)


@piece(1.5, 0.45, 0.45)
def bench(p):
    for y in (-0.13, 0.0, 0.13):
        p.b(-0.75, 0.75, y - 0.055, y + 0.055, 0.41, 0.45, OAK, "timber")
    for x in (-0.62, 0.62):
        p.b(x - 0.025, x + 0.025, -0.18, 0.18, 0, 0.41, DARK, "metal", sides="xXyY")


# ---------------------------------------------------------------- teaching

@piece(3.6, 0.12)
def whiteboard(p):
    """Hangs with its lower edge at 0.95 m."""
    p.b(-1.8, 1.8, -0.06, -0.02, 0.92, 2.12, STEEL, "metal")
    p.quad((1.76, -0.018, 0.96), (-1.76, -0.018, 0.96), (-1.76, -0.018, 2.08), (1.76, -0.018, 2.08), (0.68, 0.69, 0.69), "gloss")
    p.b(-1.2, 1.2, -0.02, 0.05, 0.90, 0.93, STEEL, "metal")


@piece(3.6, 0.12)
def blackboard(p):
    p.b(-1.8, 1.8, -0.06, -0.02, 0.92, 2.12, OAK, "timber")
    p.quad((1.75, -0.018, 0.97), (-1.75, -0.018, 0.97), (-1.75, -0.018, 2.07), (1.75, -0.018, 2.07), (0.022, 0.065, 0.045), "rubber")
    p.b(-1.75, 1.75, -0.02, 0.06, 0.90, 0.93, OAK, "timber")


@piece(2.6, 0.12)
def canvas(p):
    """Screen for the projector, hanging from 2.55 m."""
    p.b(-1.3, 1.3, -0.05, 0.03, 2.48, 2.56, WHITE, "metal")
    p.quad((1.22, 0.0, 1.05), (-1.22, 0.0, 1.05), (-1.22, 0.0, 2.48), (1.22, 0.0, 2.48), (0.70, 0.70, 0.70), "paint")
    p.b(-1.25, 1.25, -0.012, 0.012, 1.02, 1.05, DARK, "metal")


@piece(0.4, 0.4)
def projector(p):
    """Hangs under the ceiling: z 0 is the ceiling."""
    p.round(0, 0, -0.45, 0.0, 0.02, WHITE, "metal", sides=6, top=False)
    p.b(-0.20, 0.20, -0.16, 0.16, -0.60, -0.45, WHITE, "paint")
    p.round(0.08, 0.17, -0.56, -0.50, 0.03, DARK, "gloss", sides=8)


@piece(1.2, 0.65, 1.1)
def lectern(p):
    """The desk of the lecturer with its built-in computer."""
    p.b(-0.6, 0.6, -0.30, 0.32, 0, 0.92, (0.42, 0.42, 0.41), "metal")
    p.b(-0.62, 0.62, -0.32, 0.34, 0.92, 0.95, WALNUT, "timber")
    p.slope(-0.25, 0.25, 0.02, 0.96, 0.12, 1.26, 0.03, DARK, "gloss")
    p.tube((0.45, 0.1, 0.95), (0.35, 0.02, 1.28), 0.008, DARK, sides=4)


@piece(1.2, 0.05)
def notice_board(p):
    p.b(-0.6, 0.6, -0.03, 0.0, 1.0, 1.9, OAK, "timber", sides="xXzZ")
    p.quad((0.57, 0.0, 1.03), (-0.57, 0.0, 1.03), (-0.57, 0.0, 1.87), (0.57, 0.0, 1.87), (0.06, 0.13, 0.085), "carpet")
    turn = np.random.default_rng(3)
    for x in (-0.42, -0.14, 0.14, 0.42):
        for z in (1.25, 1.65):
            w, h, dx, dz = 0.105, 0.148, turn.uniform(-0.02, 0.02), turn.uniform(-0.03, 0.03)
            c = [(0.62, 0.62, 0.60), (0.60, 0.52, 0.30), (0.34, 0.50, 0.58), (0.60, 0.40, 0.38)][turn.integers(4)]
            p.quad((x + dx + w, 0.004, z + dz - h), (x + dx - w, 0.004, z + dz - h), (x + dx - w, 0.004, z + dz + h), (x + dx + w, 0.004, z + dz + h), c, "paint")


# ---------------------------------------------------------------- cupboards

@piece(0.9, 0.45, 1.85)
def cabinet(p):
    """Steel cupboard with sliding glass above."""
    p.b(-0.45, 0.45, -0.22, 0.20, 0, 1.82, (0.40, 0.405, 0.40), "metal")
    p.b(-0.44, -0.005, 0.20, 0.215, 0.06, 0.86, (0.44, 0.445, 0.44), "metal", sides="xXYzZ")
    p.b(0.005, 0.44, 0.20, 0.215, 0.06, 0.86, (0.44, 0.445, 0.44), "metal", sides="xXYzZ")
    p.quad((0.42, 0.203, 0.93), (-0.42, 0.203, 0.93), (-0.42, 0.203, 1.78), (0.42, 0.203, 1.78), (0.05, 0.06, 0.065), "gloss")
    for z in (1.20, 1.48):
        p.b(-0.42, 0.42, 0.203, 0.208, z, z + 0.02, (0.40, 0.405, 0.40), "metal", sides="YzZ")


@piece(0.9, 0.35, 1.95)
def bookcase(p):
    p.b(-0.45, -0.42, -0.17, 0.16, 0, 1.95, OAK, "timber")
    p.b(0.42, 0.45, -0.17, 0.16, 0, 1.95, OAK, "timber")
    p.b(-0.42, 0.42, -0.17, -0.155, 0, 1.95, OAK, "timber", sides="Y")
    turn = np.random.default_rng(1)
    for k, z in enumerate((0.05, 0.42, 0.79, 1.16, 1.53)):
        p.b(-0.42, 0.42, -0.155, 0.15, z - 0.02, z, OAK, "timber", sides="YzZ")
        _books(p, -0.41, 0.38 - 0.25 * turn.random(), -0.14, 0.11, z, 0.30, turn)
    p.b(-0.45, 0.45, -0.17, 0.16, 1.93, 1.95, OAK, "timber", sides="YzZ")


@piece(0.95, 0.56, 2.1)
def stack(p):
    """One bay of a library shelf with books on both sides; bays stand side by side along x."""
    steel = (0.44, 0.44, 0.42)
    p.b(-0.475, -0.45, -0.27, 0.27, 0, 2.1, steel, "metal")
    p.b(0.45, 0.475, -0.27, 0.27, 0, 2.1, steel, "metal")
    p.b(-0.45, 0.45, -0.27, 0.27, 0, 0.09, steel, "metal", sides="yYZ")
    p.b(-0.45, 0.45, -0.27, 0.27, 2.07, 2.1, steel, "metal", sides="yYzZ")
    turn = np.random.default_rng(2)
    for z in (0.09, 0.48, 0.87, 1.26, 1.65):
        if z > 0.1:
            p.b(-0.45, 0.45, -0.25, 0.25, z - 0.02, z, steel, "metal", sides="yYzZ")
        full = 0.44 - 0.3 * turn.random() ** 2
        _books(p, -0.44, full, 0.01, 0.21, z, 0.31, turn, lot=0.17)
        x = -0.44
        while x < full - 0.02:
            w = min(turn.uniform(0.06, 0.17), full - x)
            c = [(0.30, 0.05, 0.04), (0.05, 0.10, 0.22), (0.06, 0.16, 0.10), (0.42, 0.37, 0.28), (0.10, 0.10, 0.11), (0.38, 0.22, 0.06), (0.46, 0.45, 0.42)][turn.integers(7)]
            p.b(x, x + w * 0.96, -0.21, -0.01, z, z + 0.31 * turn.uniform(0.72, 0.98), c, "paint", sides="yxXZ")
            x += w


@piece(0.95, 0.4, 1.4)
def magazines(p):
    """Rack for periodicals, covers to the front."""
    p.b(-0.475, 0.475, -0.20, -0.17, 0, 1.4, OAK, "timber")
    for x in (-0.46, 0.46):
        p.b(x - 0.015, x + 0.015, -0.17, 0.16, 0, 1.35, OAK, "timber")
    turn = np.random.default_rng(4)
    for k, z in enumerate((0.15, 0.55, 0.95)):
        p.slope(-0.45, 0.45, 0.12 - 0.06 * k, z, -0.02 - 0.06 * k, z + 0.34, -0.015, OAK, "timber")
        for i in range(4):
            x = -0.33 + 0.22 * i
            c = [(0.45, 0.08, 0.06), (0.10, 0.25, 0.45), (0.55, 0.50, 0.40), (0.12, 0.32, 0.18), (0.55, 0.40, 0.08), (0.30, 0.30, 0.32)][turn.integers(6)]
            p.slope(x - 0.09, x + 0.09, 0.125 - 0.06 * k, z + 0.03, 0.015 - 0.06 * k, z + 0.29, -0.012, c, "gloss")


@piece(0.45, 0.5, 1.8)
def lockers(p):
    p.b(-0.225, 0.225, -0.25, 0.23, 0, 1.8, (0.33, 0.37, 0.39), "metal")
    for k in range(3):
        p.b(-0.205, 0.205, 0.23, 0.242, 0.06 + 0.58 * k, 0.60 + 0.58 * k, (0.40, 0.45, 0.47), "metal", sides="xXYzZ")


# ---------------------------------------------------------------- laboratories and workshops

@piece(1.8, 0.75, 0.9)
def lab_bench(p):
    """Bench against a wall with two shelves above."""
    p.b(-0.9, 0.9, -0.37, 0.37, 0.86, 0.90, (0.055, 0.058, 0.06), "gloss")
    p.b(-0.9, 0.9, -0.37, 0.30, 0.08, 0.86, (0.50, 0.51, 0.50), "metal", sides="xXYz")
    for k in range(4):
        x = -0.68 + 0.45 * k
        p.b(x - 0.205, x + 0.205, 0.30, 0.315, 0.12, 0.83, (0.56, 0.57, 0.56), "metal", sides="xXYzZ")
    for z in (1.35, 1.70):
        p.b(-0.9, 0.9, -0.37, -0.10, z, z + 0.025, (0.50, 0.51, 0.50), "metal")
    for x in (-0.88, 0.0, 0.88):
        p.b(x - 0.015, x + 0.015, -0.36, -0.33, 0.90, 1.95, STEEL, "metal")
    turn = np.random.default_rng(5)
    for z in (1.375, 1.725):
        for x in np.arange(-0.8, 0.8, 0.14):
            if turn.random() < 0.7:
                c = [(0.45, 0.46, 0.46), (0.28, 0.12, 0.03), (0.50, 0.50, 0.46), (0.08, 0.20, 0.36), (0.42, 0.44, 0.45)][turn.integers(5)]
                p.round(x, -0.23, z, z + turn.uniform(0.12, 0.22), turn.uniform(0.03, 0.05), c, "gloss", sides=6)


@piece(2.4, 1.5, 0.9)
def lab_island(p):
    """Double bench with a rack of bottles along its middle."""
    p.b(-1.2, 1.2, -0.75, 0.75, 0.86, 0.90, (0.055, 0.058, 0.06), "gloss")
    p.b(-1.2, 1.2, -0.66, 0.66, 0.08, 0.86, (0.50, 0.51, 0.50), "metal", sides="xXyYz")
    for s in (-1, 1):
        for k in range(5):
            x = -0.96 + 0.48 * k
            p.b(x - 0.22, x + 0.22, min(s * 0.66, s * 0.675), max(s * 0.66, s * 0.675), 0.12, 0.83, (0.56, 0.57, 0.56), "metal")
    for z in (1.25, 1.60):
        p.b(-1.15, 1.15, -0.17, 0.17, z, z + 0.025, STEEL, "metal")
    for x in (-1.1, 0.0, 1.1):
        p.b(x - 0.02, x + 0.02, -0.02, 0.02, 0.90, 1.85, STEEL, "metal")
    turn = np.random.default_rng(6)
    for z in (1.275, 1.625):
        for x in np.arange(-1.05, 1.1, 0.15):
            for y in (-0.09, 0.09):
                if turn.random() < 0.6:
                    c = [(0.45, 0.46, 0.46), (0.28, 0.12, 0.03), (0.50, 0.50, 0.46), (0.08, 0.20, 0.36)][turn.integers(4)]
                    p.round(x, y, z, z + turn.uniform(0.12, 0.22), turn.uniform(0.03, 0.045), c, "gloss", sides=6)


@piece(1.5, 0.85, 2.3)
def fume_hood(p):
    body = (0.52, 0.53, 0.52)
    p.b(-0.75, 0.75, -0.42, 0.38, 0, 0.88, body, "metal", sides="xXYZ")
    p.b(-0.75, -0.66, -0.42, 0.38, 0.88, 2.3, body, "metal")
    p.b(0.66, 0.75, -0.42, 0.38, 0.88, 2.3, body, "metal")
    p.b(-0.66, 0.66, -0.42, -0.36, 0.88, 2.0, (0.40, 0.41, 0.41), "metal", sides="Y")
    p.b(-0.66, 0.66, -0.42, 0.38, 1.95, 2.3, body, "metal", sides="YzZ")
    p.quad((0.66, 0.33, 1.25), (-0.66, 0.33, 1.25), (-0.66, 0.33, 1.95), (0.66, 0.33, 1.95), (0.10, 0.13, 0.13), "gloss")
    p.b(-0.66, 0.66, 0.31, 0.36, 1.22, 1.26, STEEL, "metal")
    p.b(0.48, 0.60, 0.381, 0.386, 2.05, 2.18, DARK, "gloss", sides="Y")
    p.b(-0.36, 0.36, 0.38, 0.39, 0.10, 0.80, (0.56, 0.57, 0.56), "metal", sides="xXYzZ")
    p.round(0, 0, 2.3, 3.0, 0.14, STEEL, "metal", sides=10, top=False)


@piece(1.2, 0.65, 0.9)
def sink(p):
    p.b(-0.6, 0.6, -0.32, 0.30, 0, 0.82, (0.50, 0.51, 0.50), "metal", sides="xXY")
    p.b(-0.6, 0.6, -0.32, 0.32, 0.82, 0.88, STEEL, "metal", sides="xXyYz")
    for a, b, c, d in ((-0.6, 0.6, -0.32, -0.20), (-0.6, 0.6, 0.24, 0.32), (-0.6, -0.42, -0.20, 0.24), (0.42, 0.6, -0.20, 0.24)):
        p.quad((a, c, 0.88), (b, c, 0.88), (b, d, 0.88), (a, d, 0.88), STEEL, "metal")
    p.quad((-0.42, -0.20, 0.70), (0.42, -0.20, 0.70), (0.42, 0.24, 0.70), (-0.42, 0.24, 0.70), (0.20, 0.205, 0.21), "metal")
    p.quad((0.42, -0.2, 0.70), (-0.42, -0.2, 0.70), (-0.42, -0.2, 0.88), (0.42, -0.2, 0.88), STEEL, "metal")
    p.quad((-0.42, -0.2, 0.70), (-0.42, 0.24, 0.70), (-0.42, 0.24, 0.88), (-0.42, -0.2, 0.88), STEEL, "metal")
    p.quad((0.42, 0.24, 0.70), (0.42, -0.2, 0.70), (0.42, -0.2, 0.88), (0.42, 0.24, 0.88), STEEL, "metal")
    p.tube((0, -0.26, 0.88), (0, -0.26, 1.16), 0.014, STEEL)
    p.tube((0, -0.26, 1.16), (0, -0.08, 1.12), 0.012, STEEL)


@piece(1.8, 0.8, 0.85)
def workbench(p):
    p.b(-0.9, 0.9, -0.4, 0.4, 0.78, 0.85, OAK, "timber")
    p.legs(0.82, 0.32, 0.78, (0.06, 0.16, 0.24), 0.07)
    p.b(-0.82, 0.82, -0.30, 0.30, 0.20, 0.23, (0.06, 0.16, 0.24), "metal")
    p.b(0.45, 0.68, 0.10, 0.36, 0.85, 1.02, (0.05, 0.12, 0.20), "metal")
    p.b(0.40, 0.73, 0.20, 0.24, 0.95, 1.05, STEEL, "metal")


@piece(2.0, 0.9, 1.4)
def lathe(p):
    green = (0.16, 0.25, 0.22)
    p.b(-0.95, -0.35, -0.35, 0.35, 0, 0.75, green, "metal")
    p.b(0.45, 0.95, -0.35, 0.35, 0, 0.75, green, "metal")
    p.b(-0.95, 0.95, -0.22, 0.22, 0.75, 0.92, GREY, "metal")
    p.b(-0.95, -0.35, -0.32, 0.30, 0.92, 1.38, green, "metal")
    p.round(0.68, 0, 0.92, 1.28, 0.10, green, "metal", sides=8)
    p.tube((-0.35, 0, 1.14), (-0.20, 0, 1.14), 0.11, STEEL, sides=10)
    p.b(-0.05, 0.25, -0.30, 0.34, 0.92, 1.04, STEEL, "metal")


@piece(1.2, 1.3, 2.0)
def mill(p):
    tone = (0.34, 0.37, 0.36)
    p.b(-0.35, 0.35, -0.60, 0.45, 0, 0.35, tone, "metal")
    p.b(-0.28, 0.28, -0.60, -0.15, 0.35, 2.0, tone, "metal")
    p.b(-0.22, 0.22, -0.15, 0.45, 1.55, 1.95, tone, "metal")
    p.round(0, 0.28, 1.18, 1.55, 0.07, STEEL, "metal", sides=8, bottom=True)
    p.b(-0.60, 0.60, -0.02, 0.40, 0.90, 1.0, STEEL, "metal")
    p.b(-0.18, 0.18, -0.15, 0.35, 0.35, 0.90, tone, "metal")
    p.b(0.32, 0.52, -0.30, -0.10, 1.10, 1.55, DARK, "metal")


@piece(0.6, 0.9, 2.0)
def rack(p):
    """Server rack with small lights."""
    p.b(-0.3, 0.3, -0.45, 0.43, 0, 2.0, DARK, "metal")
    turn = np.random.default_rng(7)
    for z in np.arange(0.12, 1.85, 0.135):
        p.b(-0.26, 0.26, 0.43, 0.445, z, z + 0.11, (0.09, 0.092, 0.10), "metal", sides="xXYzZ")
        for x in (0.14, 0.18, 0.22):
            c = (0.05, 0.6, 0.15) if turn.random() < 0.8 else (0.7, 0.35, 0.03)
            p.quad((x + 0.008, 0.447, z + 0.05), (x - 0.008, 0.447, z + 0.05), (x - 0.008, 0.447, z + 0.066), (x + 0.008, 0.447, z + 0.066), c, "lamp")


@piece(1.0, 0.7, 1.5)
def instrument(p):
    """A closed apparatus with a panel, for any laboratory."""
    p.b(-0.5, 0.5, -0.35, 0.33, 0.12, 1.45, (0.54, 0.55, 0.55), "metal")
    p.legs(0.44, 0.28, 0.12, DARK, 0.06)
    p.quad((0.42, 0.332, 0.95), (0.02, 0.332, 0.95), (0.02, 0.332, 1.30), (0.42, 0.332, 1.30), (0.02, 0.05, 0.10), "gloss")
    p.b(-0.40, -0.10, 0.33, 0.35, 0.55, 1.30, (0.30, 0.31, 0.32), "metal", sides="xXYzZ")
    p.b(0.06, 0.12, 0.33, 0.35, 0.80, 0.86, RED, "gloss")
    p.b(0.20, 0.26, 0.33, 0.35, 0.80, 0.86, GREEN, "gloss")


@piece(0.5, 0.5, 1.6)
def gas_bottle(p):
    p.round(0, 0, 0, 1.25, 0.115, ANY, "gloss", 1, sides=10, top=False)
    p.round(0, 0, 1.25, 1.42, 0.115, ANY, "gloss", 1, sides=10, r1=0.04)
    p.round(0, 0, 1.42, 1.55, 0.03, STEEL, "metal", sides=6)
    p.b(-0.2, 0.2, -0.2, -0.16, 0.85, 0.89, STEEL, "metal")


@piece(1.6, 1.0, 1.4)
def pump(p):
    blue = (0.04, 0.13, 0.27)
    p.b(-0.8, 0.8, -0.35, 0.35, 0, 0.16, (0.28, 0.275, 0.26), "concrete")
    p.tube((-0.55, 0, 0.52), (0.15, 0, 0.52), 0.24, blue, sides=12)
    p.round(-0.55, 0, 0.16, 0.30, 0.15, blue, "metal", sides=6)
    p.tube((0.15, 0, 0.52), (0.42, 0, 0.52), 0.30, GREY, sides=12)
    p.quad((0.42, -0.21, 0.31), (0.42, 0.21, 0.31), (0.42, 0.21, 0.73), (0.42, -0.21, 0.73), GREY, "metal")
    p.round(0.28, 0, 0.7, 1.4, 0.09, (0.07, 0.24, 0.12), "metal", sides=8)


@piece(1.8, 1.8, 2.6)
def tank(p):
    p.round(0, 0, 0.12, 2.5, 0.85, ANY, "gloss", 1, sides=20, top=False)
    p.round(0, 0, 2.5, 2.62, 0.85, ANY, "gloss", 1, sides=20, r1=0.3)
    p.round(0, 0, 0, 0.12, 0.88, (0.28, 0.275, 0.26), "concrete", sides=20)
    p.tube((0.9, 0, 0.35), (0.9, 0, 2.7), 0.05, STEEL)


@piece(1.0, 0.45, 1.9)
def switchboard(p):
    p.b(-0.5, 0.5, -0.22, 0.20, 0, 1.9, (0.36, 0.37, 0.35), "metal")
    p.b(-0.46, -0.01, 0.20, 0.215, 0.08, 1.84, (0.41, 0.42, 0.40), "metal", sides="xXYzZ")
    p.b(0.01, 0.46, 0.20, 0.215, 0.08, 1.84, (0.41, 0.42, 0.40), "metal", sides="xXYzZ")
    for x, c in ((-0.3, RED), (-0.22, GREEN), (-0.14, YELLOW)):
        p.b(x - 0.02, x + 0.02, 0.215, 0.235, 1.60, 1.64, c, "gloss")


# ---------------------------------------------------------------- dormitories and houses

@piece(2.05, 1.0, 2.2)
def loft_bed(p):
    """上床下桌: bed on top, desk, shelves and wardrobe below. The wall is at -y, its user sits at +y."""
    frame = (0.40, 0.40, 0.38)
    for x in (-1.0, 1.0):
        for y in (-0.46, 0.46):
            p.b(x - 0.025, x + 0.025, y - 0.025, y + 0.025, 0, 2.05, frame, "metal", sides="xXyY")
    p.b(-1.02, 1.02, -0.48, 0.48, 1.60, 1.68, BEECH, "timber")
    p.b(-0.97, 0.97, -0.44, 0.44, 1.68, 1.80, ANY, "carpet", 1)
    p.b(-0.93, -0.55, -0.30, 0.30, 1.80, 1.89, (0.60, 0.60, 0.58), "carpet")
    for z in (1.88, 2.02):
        p.b(-1.0, 0.45, 0.45, 0.47, z, z + 0.03, frame, "metal")
    p.b(-0.96, 0.30, -0.46, 0.14, 0.71, 0.74, PLY, "timber")
    p.b(-0.96, 0.30, -0.46, -0.20, 1.18, 1.20, PLY, "timber")
    p.b(-0.96, -0.93, -0.46, 0.14, 0, 0.71, PLY, "timber")
    turn = np.random.default_rng(8)
    _books(p, -0.90, -0.10, -0.42, -0.24, 1.20, 0.27, turn)
    p.b(0.34, 0.97, -0.46, 0.14, 0.02, 1.58, PLY, "timber")
    p.b(0.65, 0.66, 0.14, 0.146, 0.06, 1.54, DARK, "rubber", sides="Y")
    for x in (0.61, 0.70):
        p.b(x - 0.008, x + 0.008, 0.14, 0.165, 0.80, 0.95, STEEL, "metal")
    for z in np.arange(0.28, 1.6, 0.28):
        p.b(0.62, 0.98, 0.45, 0.48, z, z + 0.03, frame, "metal")
    p.b(0.60, 0.63, 0.45, 0.48, 0, 2.05, frame, "metal", sides="xXyY")


@piece(1.05, 2.05, 0.55)
def bed(p):
    """Single bed, head at -y."""
    p.b(-0.52, 0.52, -1.02, 1.02, 0.12, 0.30, OAK, "timber")
    p.b(-0.50, 0.50, -0.98, 1.0, 0.30, 0.50, (0.60, 0.60, 0.58), "carpet")
    p.b(-0.505, 0.505, -0.45, 1.005, 0.36, 0.53, ANY, "carpet", 1)
    p.b(-0.32, 0.32, -0.92, -0.55, 0.50, 0.60, (0.64, 0.64, 0.62), "carpet")
    p.b(-0.52, 0.52, -1.02, -0.98, 0.30, 0.90, OAK, "timber")


@piece(1.6, 2.05, 0.55)
def double_bed(p):
    p.b(-0.80, 0.80, -1.02, 1.02, 0.10, 0.30, WALNUT, "timber")
    p.b(-0.78, 0.78, -0.98, 1.0, 0.30, 0.52, (0.62, 0.62, 0.60), "carpet")
    p.b(-0.785, 0.785, 0.35, 1.005, 0.38, 0.55, ANY, "carpet", 1)
    for x in (-0.38, 0.38):
        p.b(x - 0.33, x + 0.33, -0.92, -0.52, 0.52, 0.64, (0.66, 0.66, 0.64), "carpet")
    p.b(-0.85, 0.85, -1.02, -0.97, 0.10, 1.10, WALNUT, "timber")


@piece(0.45, 0.42, 0.5)
def bedside(p):
    p.b(-0.22, 0.22, -0.20, 0.20, 0, 0.48, WALNUT, "timber")
    p.b(-0.20, 0.20, 0.20, 0.21, 0.26, 0.44, OAK, "timber", sides="xXYzZ")
    p.round(0, 0, 0.48, 0.70, 0.02, STEEL, "metal", sides=6, top=False)
    p.round(0, 0, 0.66, 0.88, 0.13, (0.75, 0.66, 0.48), "lamp", sides=10, r1=0.09)


@piece(1.2, 0.6, 2.0)
def wardrobe(p):
    p.b(-0.6, 0.6, -0.30, 0.28, 0, 2.0, OAK, "timber")
    for x in (-0.3, 0.3):
        p.b(x - 0.29, x + 0.29, 0.28, 0.295, 0.08, 1.96, PLY, "timber", sides="xXYzZ")
        p.b(x * 0.12 - 0.008, x * 0.12 + 0.008, 0.295, 0.32, 0.95, 1.10, STEEL, "metal")


@piece(1.4, 0.4, 0.5)
def television(p):
    p.b(-0.7, 0.7, -0.20, 0.20, 0, 0.42, WALNUT, "timber")
    p.b(-0.55, 0.55, -0.03, 0.02, 0.50, 1.14, SCREEN, "gloss")
    p.b(-0.15, 0.15, -0.08, 0.08, 0.42, 0.50, DARK, "metal")


@piece(1.2, 0.8, 0.76)
def dining_table(p):
    p.b(-0.6, 0.6, -0.4, 0.4, 0.70, 0.74, OAK, "timber")
    p.legs(0.53, 0.33, 0.70, OAK, 0.06, "timber")


@piece(2.2, 0.62, 0.9)
def kitchen_unit(p):
    p.b(-1.1, 1.1, -0.31, 0.27, 0, 0.84, (0.56, 0.55, 0.52), "paint", sides="xXY")
    p.b(-1.1, 1.1, -0.31, 0.31, 0.84, 0.88, STEEL, "metal")
    for k in range(4):
        x = -0.82 + 0.545 * k
        p.b(x - 0.255, x + 0.255, 0.27, 0.285, 0.10, 0.80, (0.60, 0.59, 0.56), "paint", sides="xXYzZ")
    p.b(-0.95, -0.35, -0.22, 0.22, 0.881, 0.884, DARK, "gloss", sides="Z")
    p.b(0.30, 0.80, -0.20, 0.20, 0.881, 0.884, (0.16, 0.165, 0.17), "metal", sides="Z")
    p.tube((0.55, -0.26, 0.88), (0.55, -0.26, 1.14), 0.012, STEEL)
    p.tube((0.55, -0.26, 1.14), (0.55, -0.08, 1.10), 0.011, STEEL)
    p.b(-1.1, 1.1, -0.31, 0.02, 1.45, 2.10, (0.60, 0.59, 0.56), "paint")
    for k in range(1, 4):
        p.b(-1.1 + 0.55 * k - 0.004, -1.1 + 0.55 * k + 0.004, 0.02, 0.024, 1.47, 2.08, GREY, "rubber", sides="Y")


@piece(0.65, 0.7, 1.7)
def fridge(p):
    p.b(-0.32, 0.32, -0.35, 0.30, 0.03, 1.70, (0.52, 0.53, 0.53), "metal")
    p.b(-0.32, 0.32, 0.30, 0.34, 0.05, 1.10, (0.56, 0.57, 0.57), "metal", sides="xXYzZ")
    p.b(-0.32, 0.32, 0.30, 0.34, 1.12, 1.70, (0.56, 0.57, 0.57), "metal", sides="xXYzZ")
    p.b(-0.28, -0.25, 0.34, 0.37, 0.70, 1.05, STEEL, "metal")


@piece(0.62, 0.62, 0.9)
def washer(p):
    p.b(-0.30, 0.30, -0.30, 0.28, 0, 0.90, (0.60, 0.60, 0.59), "paint")
    p.tube((0, 0.28, 0.42), (0, 0.30, 0.42), 0.19, STEEL, sides=14)
    p.add([(0.0, 0.302, 0.42)] + [(0.17 * np.cos(a), 0.302, 0.42 + 0.17 * np.sin(a)) for a in np.linspace(0, 2 * np.pi, 13)], [[0, k + 2, k + 1] for k in range(12)], (0.03, 0.035, 0.04), "gloss", 0.0)
    p.b(-0.28, 0.28, 0.28, 0.285, 0.74, 0.88, (0.30, 0.31, 0.32), "paint", sides="Y")


# ---------------------------------------------------------------- wash rooms

@piece(0.40, 0.68, 0.4)
def toilet(p):
    p.b(-0.19, 0.19, -0.34, -0.16, 0.38, 0.76, CHINA, "gloss")
    p.round(0, 0.05, 0, 0.36, 0.12, CHINA, "gloss", sides=10, r1=0.18)
    p.round(0, 0.05, 0.36, 0.40, 0.20, CHINA, "gloss", sides=12)
    p.b(-0.17, 0.17, -0.20, 0.05, 0.30, 0.40, CHINA, "gloss")


@piece(0.95, 1.45, 2.0)
def cubicle(p):
    """Partition with a door that stands open and a toilet; the wall is at -y."""
    board = (0.40, 0.47, 0.46)
    p.b(-0.475, -0.455, -0.72, 0.72, 0.12, 1.98, board, "gloss")
    p.b(0.455, 0.475, -0.72, 0.72, 0.12, 1.98, board, "gloss")
    p.b(-0.455, -0.32, 0.70, 0.72, 0.12, 1.98, board, "gloss")
    p.b(0.34, 0.455, 0.70, 0.72, 0.12, 1.98, board, "gloss")
    p.b(-0.455, 0.455, 0.70, 0.72, 1.90, 1.98, STEEL, "metal")
    p.slope(-0.335, -0.315, 0.10, 0.14, 0.70, 0.14, 1.75, board, "gloss")
    p.b(-0.19, 0.19, -0.70, -0.52, 0.38, 0.76, CHINA, "gloss")
    p.round(0, -0.32, 0, 0.36, 0.12, CHINA, "gloss", sides=10, r1=0.18)
    p.round(0, -0.32, 0.36, 0.40, 0.20, CHINA, "gloss", sides=12)
    p.b(-0.17, 0.17, -0.55, -0.32, 0.30, 0.40, CHINA, "gloss")


@piece(0.5, 0.4, 0.9)
def urinal(p):
    p.b(-0.18, 0.18, -0.20, 0.02, 0.45, 1.05, CHINA, "gloss")
    p.round(0, 0.02, 0.42, 0.62, 0.10, CHINA, "gloss", sides=8, r1=0.17)
    p.b(-0.25, -0.235, -0.20, 0.22, 0.50, 1.25, (0.40, 0.47, 0.46), "gloss")
    p.b(-0.03, 0.03, -0.20, -0.14, 1.20, 1.30, STEEL, "metal")


@piece(0.9, 0.56, 0.85)
def basin(p):
    """One place at a row of wash basins with its mirror."""
    p.b(-0.45, 0.45, -0.28, 0.26, 0.76, 0.82, (0.44, 0.43, 0.40), "gloss")
    p.round(0, 0.0, 0.821, 0.825, 0.19, CHINA, "gloss", sides=12)
    p.round(0, 0.0, 0.826, 0.828, 0.14, (0.30, 0.30, 0.30), "gloss", sides=12)
    p.tube((0, -0.20, 0.82), (0, -0.20, 1.0), 0.013, STEEL)
    p.tube((0, -0.20, 1.0), (0, -0.05, 0.97), 0.011, STEEL)
    p.quad((0.42, -0.268, 1.05), (-0.42, -0.268, 1.05), (-0.42, -0.268, 1.95), (0.42, -0.268, 1.95), (0.30, 0.33, 0.34), "gloss")
    p.b(-0.45, 0.45, 0.20, 0.24, 0.55, 0.76, (0.44, 0.43, 0.40), "gloss", sides="Yz")


@piece(1.0, 1.1, 2.0)
def shower(p):
    board = (0.42, 0.45, 0.47)
    p.b(-0.5, -0.48, -0.55, 0.55, 0.0, 2.0, board, "gloss")
    p.b(0.48, 0.5, -0.55, 0.55, 0.0, 2.0, board, "gloss")
    p.tube((0, -0.52, 0.9), (0, -0.52, 2.0), 0.012, STEEL)
    p.tube((0, -0.52, 2.0), (0, -0.35, 1.96), 0.045, STEEL, sides=8)
    p.b(-0.06, 0.06, -0.55, -0.48, 1.0, 1.08, STEEL, "metal")
    p.b(-0.48, 0.48, 0.53, 0.55, 1.95, 2.0, STEEL, "metal")
    for x in np.arange(0.10, 0.46, 0.07):
        p.b(x, x + 0.05, 0.52, 0.555, 0.25, 1.95, (0.55, 0.58, 0.58), "paint")


@piece(1.6, 0.75, 0.6)
def bathtub(p):
    p.b(-0.8, 0.8, -0.37, 0.37, 0, 0.55, CHINA, "gloss", sides="xXyY")
    for a, b, c, d in ((-0.8, 0.8, -0.37, -0.29), (-0.8, 0.8, 0.29, 0.37), (-0.8, -0.70, -0.29, 0.29), (0.70, 0.8, -0.29, 0.29)):
        p.quad((a, c, 0.55), (b, c, 0.55), (b, d, 0.55), (a, d, 0.55), CHINA, "gloss")
    p.quad((-0.70, -0.29, 0.18), (0.70, -0.29, 0.18), (0.70, 0.29, 0.18), (-0.70, 0.29, 0.18), CHINA, "gloss")
    for q in ([(0.7, -0.29), (-0.7, -0.29)], [(-0.7, 0.29), (0.7, 0.29)], [(-0.7, -0.29), (-0.7, 0.29)], [(0.7, 0.29), (0.7, -0.29)]):
        (a, b), (c, d) = q
        p.quad((a, b, 0.18), (c, d, 0.18), (c, d, 0.55), (a, b, 0.55), CHINA, "gloss")


@piece(0.6, 0.5, 0.85)
def small_basin(p):
    p.b(-0.30, 0.30, -0.25, 0.22, 0.12, 0.78, (0.56, 0.55, 0.52), "paint")
    p.b(-0.32, 0.32, -0.25, 0.25, 0.78, 0.84, CHINA, "gloss")
    p.round(0, 0.02, 0.841, 0.844, 0.16, (0.45, 0.45, 0.45), "gloss", sides=10)
    p.tube((0, -0.18, 0.84), (0, -0.18, 0.99), 0.012, STEEL)
    p.quad((0.28, -0.24, 1.10), (-0.28, -0.24, 1.10), (-0.28, -0.24, 1.85), (0.28, -0.24, 1.85), (0.30, 0.33, 0.34), "gloss")


# ---------------------------------------------------------------- eating and buying

@piece(1.8, 1.7, 0.76)
def canteen_table(p):
    """Table with four fixed seats."""
    p.b(-0.6, 0.6, -0.35, 0.35, 0.71, 0.74, ANY, "gloss", 1)
    p.b(-0.45, 0.45, -0.03, 0.03, 0.10, 0.16, STEEL, "metal")
    for x in (-0.35, 0.35):
        p.b(x - 0.03, x + 0.03, -0.03, 0.03, 0.05, 0.71, STEEL, "metal", sides="xXyY")
        p.b(x - 0.025, x + 0.025, -0.62, 0.62, 0.05, 0.10, STEEL, "metal")
        for y in (-0.62, 0.62):
            p.b(x - 0.02, x + 0.02, y - 0.02, y + 0.02, 0.05, 0.43, STEEL, "metal", sides="xXyY")
            p.round(x, y, 0.43, 0.46, 0.16, (0.50, 0.25, 0.05), "gloss", sides=10, bottom=True)


@piece(2.0, 1.0, 1.35)
def food_counter(p):
    """Counter with warm trays behind a pane; the guests stand at +y."""
    p.b(-1.0, 1.0, -0.45, 0.40, 0, 0.85, ANY, "gloss", 1, sides="xXyY")
    p.b(-1.0, 1.0, -0.47, 0.45, 0.85, 0.89, STEEL, "metal")
    turn = np.random.default_rng(9)
    for x in (-0.72, -0.24, 0.24, 0.72):
        for y in (-0.22, 0.10):
            c = [(0.10, 0.22, 0.04), (0.35, 0.13, 0.03), (0.50, 0.38, 0.12), (0.30, 0.05, 0.02), (0.45, 0.42, 0.33)][turn.integers(5)]
            p.b(x - 0.21, x + 0.21, y - 0.14, y + 0.14, 0.89, 0.90, (0.30, 0.31, 0.32), "metal", sides="Z")
            p.b(x - 0.18, x + 0.18, y - 0.11, y + 0.11, 0.90, 0.92, c, "carpet", sides="xXyYZ")
    p.slope(-1.0, 1.0, 0.36, 0.95, 0.20, 1.35, 0.01, (0.22, 0.26, 0.26), "gloss")
    p.b(-1.0, 1.0, -0.25, 0.24, 1.36, 1.39, STEEL, "metal")
    for x in (-0.98, 0.98):
        p.b(x - 0.015, x + 0.015, -0.22, -0.19, 0.89, 1.36, STEEL, "metal")


@piece(1.8, 0.9, 0.9)
def range_(p):
    """Wok burners below a hood."""
    p.b(-0.9, 0.9, -0.45, 0.42, 0, 0.82, STEEL, "metal")
    for x in (-0.45, 0.45):
        p.round(x, 0.05, 0.82, 0.86, 0.26, DARK, "metal", sides=12)
        p.round(x, 0.05, 0.86, 1.0, 0.12, GREY, "metal", sides=12, r1=0.27, top=False)
        p.round(x, 0.05, 0.875, 0.88, 0.12, DARK, "metal", sides=10)
    p.b(-0.9, 0.9, -0.45, -0.38, 0.82, 1.25, STEEL, "metal")
    p.slope(-0.9, 0.9, 0.45, 1.95, -0.10, 2.45, 0.02, STEEL, "metal")
    p.b(-0.9, 0.9, -0.45, -0.10, 1.95, 2.45, STEEL, "metal")


@piece(1.0, 0.8, 1.6)
def gondola(p):
    """Shop shelf with goods on both sides, bays along x."""
    p.b(-0.5, 0.5, -0.02, 0.02, 0, 1.55, (0.50, 0.50, 0.48), "metal")
    turn = np.random.default_rng(10)
    for s in (-1, 1):
        for z, deep in ((0.12, 0.38), (0.50, 0.32), (0.85, 0.30), (1.20, 0.28)):
            y0, y1 = sorted((s * 0.02, s * deep))
            p.b(-0.5, 0.5, y0, y1, z - 0.02, z, (0.55, 0.55, 0.53), "metal")
            x = -0.48
            while x < 0.42:
                w = turn.uniform(0.09, 0.2)
                c = np.array([(0.55, 0.08, 0.05), (0.60, 0.42, 0.05), (0.06, 0.28, 0.14), (0.05, 0.18, 0.42), (0.58, 0.56, 0.50), (0.48, 0.20, 0.32), (0.55, 0.28, 0.04)][turn.integers(7)])
                a, b = sorted((s * 0.05, s * (deep - 0.03)))
                p.b(x, min(x + w * 0.94, 0.49), a, b, z, z + turn.uniform(0.14, 0.26), tuple(c), "gloss", sides=("Y" if s > 0 else "y") + "xXZ")
                x += w


@piece(1.25, 0.8, 2.0)
def cooler(p):
    """Glass-fronted refrigerator with drinks."""
    p.b(-0.625, 0.625, -0.40, 0.34, 0, 2.0, (0.46, 0.47, 0.47), "metal", sides="xXyZ")
    p.b(-0.625, 0.625, 0.30, 0.40, 0, 0.18, DARK, "metal")
    p.b(-0.625, 0.625, 0.30, 0.40, 1.80, 2.0, (0.60, 0.62, 0.62), "lamp")
    p.b(-0.60, 0.60, -0.38, -0.34, 0.18, 1.80, (0.60, 0.62, 0.62), "paint", sides="Y")
    turn = np.random.default_rng(11)
    for z in (0.20, 0.60, 1.0, 1.40):
        p.b(-0.60, 0.60, -0.34, 0.28, z - 0.02, z, STEEL, "metal")
        for x in np.arange(-0.55, 0.58, 0.085):
            c = [(0.50, 0.06, 0.04), (0.10, 0.30, 0.12), (0.08, 0.20, 0.45), (0.55, 0.40, 0.08), (0.45, 0.46, 0.46), (0.30, 0.15, 0.06)][int(turn.integers(6))]
            p.round(x, 0.22, z, z + 0.24, 0.034, c, "gloss", sides=6)
    for x in (-0.60, 0.0, 0.60):
        p.b(x - 0.02, x + 0.02, 0.34, 0.38, 0.18, 1.80, STEEL, "metal")


@piece(1.6, 0.7, 1.05)
def cashier(p):
    p.b(-0.8, 0.8, -0.32, 0.32, 0, 0.95, ANY, "gloss", 1)
    p.b(-0.82, 0.82, -0.35, 0.35, 0.95, 0.99, WHITE, "gloss")
    p.b(-0.20, 0.20, -0.18, 0.12, 0.99, 1.10, DARK, "metal")
    p.slope(-0.16, 0.16, 0.02, 1.12, 0.08, 1.36, 0.02, DARK, "gloss")


@piece(1.0, 0.8, 1.85)
def vending(p):
    p.b(-0.5, 0.5, -0.40, 0.36, 0, 1.85, ANY, "gloss", 1)
    p.quad((0.44, 0.362, 0.80), (-0.30, 0.362, 0.80), (-0.30, 0.362, 1.72), (0.44, 0.362, 1.72), (0.50, 0.55, 0.58), "lamp")
    turn = np.random.default_rng(12)
    for z in (0.86, 1.16, 1.46):
        for x in np.arange(-0.24, 0.42, 0.095):
            c = [(0.50, 0.06, 0.04), (0.10, 0.30, 0.12), (0.08, 0.20, 0.45), (0.55, 0.40, 0.08), (0.40, 0.40, 0.40)][int(turn.integers(5))]
            p.quad((x + 0.033, 0.366, z), (x - 0.033, 0.366, z), (x - 0.033, 0.366, z + 0.19), (x + 0.033, 0.366, z + 0.19), c, "gloss")
    p.b(-0.35, 0.35, 0.36, 0.368, 0.25, 0.48, DARK, "gloss", sides="Y")
    p.b(-0.45, -0.34, 0.36, 0.368, 1.0, 1.4, DARK, "gloss", sides="Y")


@piece(2.4, 0.7, 1.1)
def counter(p):
    """Service desk; the visitors stand at +y."""
    p.b(-1.2, 1.2, -0.30, 0.32, 0, 1.02, ANY, "timber", 1)
    p.b(-1.24, 1.24, -0.35, 0.37, 1.02, 1.07, (0.44, 0.43, 0.40), "gloss")


@piece(0.4, 0.4, 1.1)
def fountain(p):
    """Drinking water, as on every floor in Taiwan."""
    p.b(-0.20, 0.20, -0.20, 0.18, 0, 1.45, (0.46, 0.47, 0.48), "metal")
    p.b(-0.16, 0.16, 0.181, 0.184, 0.85, 1.20, DARK, "gloss", sides="Y")
    p.b(-0.17, 0.17, 0.10, 0.26, 0.78, 0.82, STEEL, "metal")
    p.b(-0.12, -0.05, 0.184, 0.20, 1.25, 1.30, RED, "gloss")
    p.b(0.05, 0.12, 0.184, 0.20, 1.25, 1.30, BLUE, "gloss")


# ---------------------------------------------------------------- sports

@piece(1.53, 2.74, 0.76)
def ping_pong(p):
    """The table is long along y."""
    p.b(-0.7625, 0.7625, -1.37, 1.37, 0.73, 0.76, (0.02, 0.10, 0.22), "rubber")
    for x0, x1, y0, y1 in ((-0.7625, -0.7425, -1.37, 1.37), (0.7425, 0.7625, -1.37, 1.37), (-0.7625, 0.7625, -1.37, -1.35), (-0.7625, 0.7625, 1.35, 1.37), (-0.002, 0.002, -1.35, 1.35)):
        p.quad((x0, y0, 0.7615), (x1, y0, 0.7615), (x1, y1, 0.7615), (x0, y1, 0.7615), WHITE, "paint")
    p.b(-0.91, 0.91, -0.006, 0.006, 0.76, 0.91, (0.10, 0.12, 0.13), "rubber", sides="yYZ")
    p.b(-0.91, 0.91, -0.008, 0.008, 0.90, 0.915, WHITE, "paint")
    for y in (-0.9, 0.9):
        for x in (-0.6, 0.6):
            p.b(x - 0.025, x + 0.025, y - 0.025, y + 0.025, 0, 0.73, DARK, "metal", sides="xXyY")


@piece(1.8, 1.2, 2.2)
def hoop(p):
    """Basketball stand; the ring hangs 1.2 m in front of the base at +y."""
    p.b(-0.45, 0.45, -1.6, -0.5, 0, 0.35, (0.05, 0.12, 0.30), "metal")
    p.slope(-0.08, 0.08, -1.1, 0.35, -0.55, 2.95, 0.12, (0.05, 0.12, 0.30), "metal")
    p.slope(-0.06, 0.06, -0.55, 2.90, 0.10, 3.20, 0.10, (0.05, 0.12, 0.30), "metal")
    p.b(-0.9, 0.9, 0.10, 0.14, 2.90, 3.95, (0.50, 0.53, 0.54), "gloss")
    for x0, x1, z0, z1 in ((-0.295, -0.245, 3.05, 3.50), (0.245, 0.295, 3.05, 3.50), (-0.295, 0.295, 3.45, 3.50), (-0.295, 0.295, 3.05, 3.10)):
        p.quad((x1, 0.142, z0), (x0, 0.142, z0), (x0, 0.142, z1), (x1, 0.142, z1), RED, "paint")
    a = np.linspace(0, 2 * np.pi, 15)
    ring = np.c_[0.225 * np.cos(a), 0.52 + 0.225 * np.sin(a), np.full(15, 3.05)]
    for s, t in zip(ring[:-1], ring[1:]):
        p.tube(s, t, 0.012, ORANGE, sides=4)
    for k in range(0, 14, 1):
        s, low = ring[k], np.array([0.13 * np.cos(a[k] + 0.2), 0.52 + 0.13 * np.sin(a[k] + 0.2), 2.62])
        p.tube(s, low, 0.005, WHITE, "paint", sides=3)


@piece(6.1, 0.3)
def badminton_net(p):
    """Across x, 1.55 m high."""
    for x in (-3.05, 3.05):
        p.round(x, 0, 0, 1.57, 0.02, STEEL, "metal", sides=6)
        p.b(x - 0.2, x + 0.2, -0.15, 0.15, 0, 0.06, DARK, "metal")
    p.b(-3.05, 3.05, -0.003, 0.003, 0.80, 0.815, DARK, "rubber", sides="yYzZ")
    p.b(-3.05, 3.05, -0.006, 0.006, 1.50, 1.55, WHITE, "paint", sides="yYzZ")
    for z in np.arange(0.88, 1.5, 0.09):
        p.b(-3.05, 3.05, -0.002, 0.002, z, z + 0.006, DARK, "rubber", sides="yY")
    for x in np.arange(-2.95, 3.0, 0.16):
        p.b(x - 0.003, x + 0.003, -0.002, 0.002, 0.81, 1.5, DARK, "rubber", sides="yY")


@piece(9.6, 0.3)
def volleyball_net(p):
    for x in (-4.8, 4.8):
        p.round(x, 0, 0, 2.5, 0.05, (0.45, 0.35, 0.05), "metal", sides=8)
    p.b(-4.75, 4.75, -0.006, 0.006, 2.36, 2.43, WHITE, "paint", sides="yYzZ")
    p.b(-4.75, 4.75, -0.004, 0.004, 1.43, 1.47, WHITE, "paint", sides="yYzZ")
    for z in np.arange(1.55, 2.36, 0.12):
        p.b(-4.75, 4.75, -0.002, 0.002, z, z + 0.008, DARK, "rubber", sides="yY")
    for x in np.arange(-4.6, 4.7, 0.2):
        p.b(x - 0.004, x + 0.004, -0.002, 0.002, 1.47, 2.36, DARK, "rubber", sides="yY")


@piece(3.0, 2.4, 1.2)
def bleacher(p):
    """Three steps of seats that look along +y."""
    for k in range(3):
        y = 0.8 - 0.8 * k
        p.b(-1.5, 1.5, y - 0.4, y + 0.4, 0, 0.40 * (k + 1), (0.30, 0.31, 0.32), "metal")
        p.b(-1.48, 1.48, y + 0.02, y + 0.36, 0.40 * (k + 1), 0.40 * (k + 1) + 0.05, ANY, "gloss", 1)


@piece(0.85, 1.9, 1.3)
def treadmill(p):
    """The runner looks along +y."""
    p.b(-0.40, 0.40, -0.95, 0.85, 0.03, 0.18, DARK, "metal")
    p.b(-0.27, 0.27, -0.90, 0.55, 0.18, 0.19, (0.05, 0.05, 0.05), "rubber", sides="Z")
    for x in (-0.38, 0.38):
        p.tube((x, 0.62, 0.18), (x, 0.80, 1.20), 0.03, GREY)
        p.tube((x, 0.75, 0.95), (x, 0.25, 0.92), 0.02, GREY)
    p.slope(-0.40, 0.40, 0.66, 1.10, 0.84, 1.42, 0.05, DARK, "gloss")


@piece(0.6, 1.1, 1.1)
def bike(p):
    p.b(-0.25, 0.25, -0.50, -0.42, 0, 0.06, DARK, "metal")
    p.b(-0.25, 0.25, 0.42, 0.50, 0, 0.06, DARK, "metal")
    p.b(-0.05, 0.05, -0.46, 0.46, 0.05, 0.12, GREY, "metal")
    p.tube((-0.05, 0.22, 0.42), (0.05, 0.22, 0.42), 0.24, (0.10, 0.11, 0.12), sides=12)
    p.tube((0, -0.18, 0.1), (0, -0.28, 0.88), 0.03, GREY)
    p.b(-0.13, 0.13, -0.42, -0.16, 0.88, 0.94, DARK, "rubber")
    p.tube((0, 0.26, 0.4), (0, 0.38, 1.12), 0.03, GREY)
    p.b(-0.22, 0.22, 0.30, 0.36, 1.10, 1.14, DARK, "rubber")


@piece(1.9, 0.6, 1.0)
def dumbbells(p):
    for z in (0.35, 0.75):
        p.b(-0.95, 0.95, -0.24 + (0.75 - z) * 0.4, 0.10 + (0.75 - z) * 0.4, z, z + 0.04, GREY, "metal")
        for x in np.arange(-0.80, 0.85, 0.23):
            y = -0.06 + (0.75 - z) * 0.4
            p.tube((x, y - 0.10, z + 0.11), (x, y + 0.10, z + 0.11), 0.018, STEEL, sides=5)
            for s in (-1, 1):
                p.b(x - 0.06, x + 0.06, y + s * 0.10 - 0.035, y + s * 0.10 + 0.035, z + 0.05, z + 0.17, DARK, "rubber")
    for x in (-0.90, 0.90):
        p.b(x - 0.03, x + 0.03, -0.28, 0.28, 0, 0.85, DARK, "metal")


@piece(1.3, 1.7, 1.2)
def weights(p):
    """Bench press."""
    p.b(-0.15, 0.15, -0.75, 0.45, 0.40, 0.48, DARK, "rubber")
    p.b(-0.04, 0.04, -0.70, 0.40, 0.05, 0.40, GREY, "metal")
    for x in (-0.45, 0.45):
        p.b(x - 0.03, x + 0.03, 0.40, 0.46, 0, 1.15, GREY, "metal")
        p.b(x - 0.03, x + 0.03, 0.0, 0.60, 0, 0.06, GREY, "metal")
    p.tube((-1.05, 0.50, 1.10), (1.05, 0.50, 1.10), 0.014, STEEL)
    for x in (-0.80, 0.72):
        p.tube((x, 0.50, 1.10), (x + 0.08, 0.50, 1.10), 0.22, DARK, "rubber", sides=14)
        for y, s in ((x, -1), (x + 0.08, 1)):
            a = np.linspace(0, 2 * np.pi, 14, endpoint=False)
            ring = np.c_[np.full(14, y), 0.5 + 0.22 * np.cos(a), 1.10 + 0.22 * np.sin(a)]
            fan = np.array([[0, k, k + 1] for k in range(1, 13)])
            p.add(ring, fan if s > 0 else fan[:, ::-1], DARK, "rubber", 0.0)


@piece(0.6, 0.8, 0.7)
def starting_block(p):
    p.b(-0.28, 0.28, -0.35, 0.30, 0, 0.60, (0.52, 0.53, 0.53), "gloss")
    p.slope(-0.28, 0.28, -0.36, 0.60, 0.33, 0.68, 0.03, (0.05, 0.20, 0.42), "rubber")


# ---------------------------------------------------------------- music, art, stage

@piece(1.5, 0.65, 1.2)
def piano(p):
    """Upright piano, the player sits at +y looking at the wall."""
    black = (0.018, 0.018, 0.02)
    p.b(-0.74, 0.74, -0.32, 0.0, 0, 1.22, black, "gloss")
    p.b(-0.74, 0.74, 0.0, 0.26, 0.60, 0.72, black, "gloss")
    p.b(-0.66, 0.66, 0.06, 0.22, 0.721, 0.728, (0.66, 0.65, 0.60), "gloss", sides="Z")
    for k in range(36):
        if k % 7 not in (2, 6):
            x = -0.64 + k * 0.0365
            p.b(x - 0.006, x + 0.008, 0.06, 0.15, 0.728, 0.738, black, "gloss", sides="xXYZ")
    for x in (-0.70, 0.70):
        p.b(x - 0.03, x + 0.03, 0.16, 0.24, 0, 0.60, black, "gloss")
    p.b(-0.34, 0.34, 0.62, 0.92, 0.44, 0.50, black, "carpet")
    for x in (-0.30, 0.30):
        p.b(x - 0.02, x + 0.02, 0.66, 0.88, 0, 0.44, black, "gloss")


@piece(1.55, 2.0, 1.0)
def grand_piano(p):
    black = (0.018, 0.018, 0.02)
    ring = [(-0.75, 0.75), (0.75, 0.75), (0.75, 0.10), (0.55, -0.35), (0.20, -0.70), (0.0, -1.05), (-0.35, -1.20), (-0.75, -1.10)]
    ring = np.array(ring)[::-1]
    n = len(ring)
    for z0, z1, c in ((0.62, 0.98, black),):
        for k in range(n):
            a, b = ring[k], ring[(k + 1) % n]
            p.quad((*a, z0), (*b, z0), (*b, z1), (*a, z1), c, "gloss")
        fan = np.array([[0, k, k + 1] for k in range(1, n - 1)])
        p.add(np.c_[ring, np.full(n, z1)], fan, c, "gloss", 0.0)
        p.add(np.c_[ring, np.full(n, z0)], fan[:, ::-1], c, "gloss", 0.0)
    p.b(-0.62, 0.62, 0.75, 0.93, 0.62, 0.72, black, "gloss")
    p.b(-0.60, 0.60, 0.77, 0.91, 0.721, 0.728, (0.66, 0.65, 0.60), "gloss", sides="Z")
    for x, y in ((-0.62, 0.55), (0.62, 0.55), (-0.45, -0.95)):
        p.round(x, y, 0, 0.62, 0.05, black, "gloss", sides=8)


@piece(0.6, 0.6)
def easel(p):
    for x in (-0.24, 0.24):
        p.tube((x, 0.15, 0), (x * 0.4, -0.05, 1.7), 0.016, OAK, "timber", 4)
    p.tube((0, -0.40, 0), (0, -0.04, 1.6), 0.016, OAK, "timber", 4)
    p.slope(-0.32, 0.32, 0.11, 0.75, 0.0, 1.45, 0.02, (0.62, 0.61, 0.57), "paint")
    p.b(-0.30, 0.30, 0.09, 0.15, 0.72, 0.75, OAK, "timber")


@piece(1.6, 0.05)
def picture(p):
    """A framed sheet for exhibitions, of colour fields."""
    p.b(-0.8, 0.8, -0.03, 0.01, 1.05, 2.0, DARK, "timber", sides="xXzZ")
    p.quad((0.77, 0.011, 1.08), (-0.77, 0.011, 1.08), (-0.77, 0.011, 1.97), (0.77, 0.011, 1.97), (0.60, 0.59, 0.55), "paint")
    p.quad((0.60, 0.014, 1.20), (-0.60, 0.014, 1.20), (-0.60, 0.014, 1.85), (0.60, 0.014, 1.85), ANY, "paint", 1)
    p.quad((0.10, 0.016, 1.30), (-0.45, 0.016, 1.30), (-0.45, 0.016, 1.62), (0.10, 0.016, 1.62), (0.55, 0.50, 0.40), "paint")


@piece(0.7, 0.7, 1.2)
def plinth(p):
    p.b(-0.30, 0.30, -0.30, 0.30, 0, 0.95, WHITE, "paint")
    p.round(0, 0, 0.95, 1.12, 0.14, ANY, "gloss", 1, sides=10, r1=0.20)
    p.round(0, 0, 1.12, 1.38, 0.20, ANY, "gloss", 1, sides=10, r1=0.07)


# ---------------------------------------------------------------- corridors, vehicles and fittings

@piece(0.5, 0.5, 0.9)
def plant(p):
    p.round(0, 0, 0, 0.38, 0.15, (0.34, 0.32, 0.29), "paint", sides=10, r1=0.20, top=False)
    p.round(0, 0, 0.34, 0.35, 0.185, (0.045, 0.03, 0.02), "carpet", sides=10)
    turn = np.random.default_rng(13)
    for k in range(16):
        a, rise, reach = turn.uniform(0, 2 * np.pi), turn.uniform(0.5, 0.95), turn.uniform(0.16, 0.36)
        out, side = np.array([np.cos(a), np.sin(a), 0]), np.array([-np.sin(a), np.cos(a), 0]) * 0.05
        foot, tip = np.array([0, 0, 0.35]), out * reach + np.array([0, 0, 0.35 + rise])
        mid = foot * 0.45 + tip * 0.55 + np.array([0, 0, 0.10])
        c = (0.03 + 0.03 * turn.random(), 0.11 + 0.07 * turn.random(), 0.025)
        for s in (1, -1):
            p.add([foot, mid + side * s, tip, mid - side * s], [[0, 1, 2], [0, 2, 3]], c, "paint", 0.0)


@piece(0.9, 0.4, 0.8)
def bins(p):
    for x, c in ((-0.3, (0.05, 0.15, 0.30)), (0.0, (0.06, 0.22, 0.10)), (0.3, (0.24, 0.245, 0.25))):
        p.b(x - 0.135, x + 0.135, -0.18, 0.18, 0, 0.68, c, "paint", sides="xXyY")
        p.b(x - 0.14, x + 0.14, -0.19, 0.19, 0.68, 0.74, (0.08, 0.08, 0.085), "paint")


@piece(0.6, 0.2)
def extinguisher(p):
    """Red box of the hydrant in the wall."""
    p.b(-0.35, 0.35, -0.10, 0.06, 0.55, 1.55, (0.44, 0.035, 0.03), "gloss")
    p.quad((0.28, 0.062, 0.62), (-0.28, 0.062, 0.62), (-0.28, 0.062, 1.30), (0.28, 0.062, 1.30), (0.20, 0.02, 0.02), "gloss")
    p.b(-0.05, 0.05, 0.06, 0.09, 1.42, 1.50, (0.70, 0.08, 0.05), "lamp")


@piece(1.3, 0.1)
def lift_door(p):
    p.b(-0.72, -0.55, -0.02, 0.03, 0, 2.30, (0.33, 0.335, 0.34), "metal")
    p.b(0.55, 0.72, -0.02, 0.03, 0, 2.30, (0.33, 0.335, 0.34), "metal")
    p.b(-0.72, 0.72, -0.02, 0.03, 2.12, 2.35, (0.33, 0.335, 0.34), "metal")
    p.quad((0.55, 0.005, 0), (0.005, 0.005, 0), (0.005, 0.005, 2.12), (0.55, 0.005, 2.12), STEEL, "metal")
    p.quad((-0.005, 0.005, 0), (-0.55, 0.005, 0), (-0.55, 0.005, 2.12), (-0.005, 0.005, 2.12), STEEL, "metal")
    p.b(0.80, 0.90, -0.02, 0.01, 1.0, 1.25, (0.33, 0.335, 0.34), "metal")
    for z in (1.08, 1.17):
        p.round(0.85, 0.015, z - 0.012, z + 0.012, 0.012, (0.85, 0.50, 0.12), "lamp", sides=6)
    p.quad((0.16, 0.032, 2.19), (-0.16, 0.032, 2.19), (-0.16, 0.032, 2.29), (0.16, 0.032, 2.29), (0.40, 0.08, 0.03), "lamp")


@piece(0.32, 1.24)
def panel_lamp(p):
    """Ceiling light, long along y. z 0 is the ceiling."""
    p.b(-0.15, 0.15, -0.6, 0.6, -0.035, 0.0, (0.55, 0.55, 0.54), "paint", sides="xXyY")
    p.quad((-0.15, 0.6, -0.035), (0.15, 0.6, -0.035), (0.15, -0.6, -0.035), (-0.15, -0.6, -0.035), (0.90, 0.92, 0.90), "lamp")


@piece(0.7, 0.7)
def bay_lamp(p):
    """Round lamp of a hall on a rod."""
    p.round(0, 0, -0.75, 0.0, 0.012, GREY, "metal", sides=4, top=False)
    p.round(0, 0, -1.0, -0.75, 0.24, GREY, "metal", sides=14, r1=0.10)
    a = np.linspace(0, 2 * np.pi, 14, endpoint=False)
    ring = np.c_[0.23 * np.cos(a), 0.23 * np.sin(a), np.full(14, -1.0)]
    p.add(ring, np.array([[0, k + 1, k] for k in range(1, 13)]), (0.95, 0.95, 0.90), "lamp", 0.0)


@piece(1.0, 0.3)
def aircon(p):
    """Split unit high on a wall, lower edge at 2.2 m."""
    p.b(-0.45, 0.45, -0.12, 0.09, 2.2, 2.48, (0.60, 0.60, 0.58), "paint")
    p.b(-0.40, 0.40, 0.03, 0.095, 2.19, 2.23, DARK, "rubber")


@piece(1.1, 1.1)
def fan(p):
    """Ceiling fan. z 0 is the ceiling."""
    p.round(0, 0, -0.35, 0, 0.015, GREY, "metal", sides=5, top=False)
    p.round(0, 0, -0.45, -0.35, 0.10, (0.52, 0.52, 0.50), "metal", sides=10, bottom=True)
    for a in np.arange(3) * 2 * np.pi / 3:
        u, v = np.array([np.cos(a), np.sin(a)]), np.array([-np.sin(a), np.cos(a)]) * 0.07
        q = [(*(u * 0.1 - v), -0.41), (*(u * 0.58 - v), -0.41), (*(u * 0.58 + v), -0.40), (*(u * 0.1 + v), -0.40)]
        p.quad(*q, (0.50, 0.49, 0.46), "paint")
        p.quad(*q[::-1], (0.50, 0.49, 0.46), "paint")


@piece(0.75, 1.85, 1.1)
def scooter(p):
    p.tube((-0.05, 0.62, 0.25), (0.05, 0.62, 0.25), 0.25, (0.03, 0.03, 0.032), "rubber", 14)
    p.tube((-0.06, -0.58, 0.25), (0.06, -0.58, 0.25), 0.25, (0.03, 0.03, 0.032), "rubber", 14)
    p.slope(-0.20, 0.20, 0.30, 0.38, 0.45, 0.98, 0.10, ANY, "gloss", 1)
    p.b(-0.17, 0.17, -0.18, 0.40, 0.28, 0.38, (0.05, 0.05, 0.052), "rubber")
    p.b(-0.20, 0.20, -0.75, -0.12, 0.36, 0.68, ANY, "gloss", 1)
    p.b(-0.17, 0.17, -0.80, -0.05, 0.68, 0.80, (0.03, 0.03, 0.032), "carpet")
    p.tube((0, 0.60, 0.28), (0, 0.42, 1.02), 0.03, GREY)
    p.b(-0.33, 0.33, 0.36, 0.41, 1.0, 1.05, DARK, "rubber")
    p.b(-0.10, 0.10, 0.43, 0.52, 0.80, 0.95, (0.60, 0.62, 0.62), "gloss")
    p.tube((0.30, 0.42, 1.03), (0.36, 0.40, 1.24), 0.006, DARK, sides=4)
    p.b(0.30, 0.42, 0.39, 0.40, 1.22, 1.30, (0.30, 0.33, 0.34), "gloss")


@piece(0.45, 0.45, 2.0)
def column(p):
    """Stretched to the height of the room."""
    p.b(-0.225, 0.225, -0.225, 0.225, 0, 1.0, (0.56, 0.55, 0.52), "paint", sides="xXyY")


@piece(1.0, 0.06)
def leaf_plain(p):
    """Doors hang on x = 0, 1 m wide and high; the place stretches them."""
    _leaf(p, (0.34, 0.36, 0.36), "metal")


@piece(1.0, 0.06)
def leaf_steel(p):
    _leaf(p, (0.23, 0.27, 0.29), "metal")


@piece(1.0, 0.06)
def leaf_wood(p):
    _leaf(p, (0.30, 0.17, 0.085), "timber")


@piece(1.0, 0.06)
def leaf_glazed(p):
    _leaf(p, (0.30, 0.18, 0.10), "timber", pane=True)


@piece(1.0, 0.04)
def leaf_entrance(p):
    """Sliding glass of an entrance, 1 m wide and high, dark from outside."""
    pane, frame = (0.030, 0.037, 0.040), (0.22, 0.225, 0.23)
    for y, s in ((0.012, 1), (-0.012, -1)):
        q = [(1, y, 0), (0, y, 0), (0, y, 1), (1, y, 1)]
        p.quad(*(q if s > 0 else q[::-1]), pane, "gloss")
    for x0, x1, z0, z1 in ((0, 0.05, 0, 1), (0.95, 1, 0, 1), (0.05, 0.95, 0, 0.05), (0.05, 0.95, 0.97, 1)):
        p.b(x0, x1, -0.022, 0.022, z0, z1, frame, "metal")


def write(path: Path = FOLDER / "pieces.land") -> dict:
    """All pieces in one file, and what the game must know of them."""
    from ..region import files
    sections, about = {}, {}
    for name, p in PIECES.items():
        arrays = p.arrays()
        for key, values in arrays.items():
            sections[f"{name}.{key}"] = values
        about[name] = {"size": [round(float(v), 3) for v in p.size], "tall": p.tall, "triangles": len(arrays["index"]) // 3}
    path.parent.mkdir(parents=True, exist_ok=True)
    files.write(path, sections, {"kind": "pieces", "pieces": about})
    return about


if __name__ == "__main__":
    known = write()
    print(len(known), "pieces,", sum(v["triangles"] for v in known.values()), "triangles,", (FOLDER / "pieces.land").stat().st_size // 1024, "KB")
