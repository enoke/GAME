"""Furniture, made of few faces because hundreds stand in one house.

A piece stands on the origin, z up. It looks along +y: whoever sits on a chair or at a desk looks that way, and what
belongs against a wall has the wall behind it at -y. TALL says which pieces stop the player, with their footprint.
Run as a program to write godot/assets/indoors/pieces.land: python -m worldgen.indoors.pieces
"""

from __future__ import annotations

from functools import cached_property
from pathlib import Path

import numpy as np
from shapely.geometry import Polygon

from . import layers
from .fabric import MATERIALS, Sheet, _cut

STEEL, DARK, GREY, WHITE = (0.42, 0.43, 0.44), (0.035, 0.036, 0.04), (0.24, 0.245, 0.25), (0.62, 0.62, 0.60)
BEECH, OAK, WALNUT, PLY = (0.44, 0.30, 0.17), (0.34, 0.21, 0.11), (0.13, 0.072, 0.042), (0.50, 0.37, 0.23)
BLUE, GREEN, RED, ORANGE, YELLOW = (0.035, 0.10, 0.26), (0.05, 0.20, 0.10), (0.36, 0.035, 0.03), (0.50, 0.17, 0.03), (0.58, 0.40, 0.05)
SCREEN, CHINA, SKIN = (0.012, 0.014, 0.018), (0.68, 0.68, 0.66), (0.55, 0.52, 0.46)
IVORY, ASH, CHERRY = (0.56, 0.54, 0.46), (0.47, 0.37, 0.275), (0.42, 0.215, 0.095)  # steel and laminate of the dormitories
ANY = (0.80, 0.80, 0.80)  # takes the colour that the place gives it

PIECES: dict[str, "Piece"] = {}
FOLDER = Path(__file__).resolve().parents[2] / "godot" / "assets" / "indoors"


class Piece(Sheet):
    """A sheet with short names for the shapes that furniture is made of."""

    def __init__(self, size: tuple[float, float], solid: float = 0.0):
        super().__init__()
        self.size = size  # width and depth on the floor
        self.tall = solid  # height of the block that stops the player, 0 for none

    def arrays(self, steps: int = 4096) -> dict[str, np.ndarray]:
        self.parts = layers.apart(self.parts)
        return super().arrays(steps)  # finer than a storey: a key is three millimetres high

    @cached_property
    def reach(self) -> tuple[float, float]:
        """Its lowest and highest point."""
        z = np.concatenate([p[0][:, 2] for p in self.parts])
        return float(z.min()), float(z.max())

    @property
    def quiet(self) -> bool:
        """Small, or flat on a wall or ceiling: its shadow is not worth drawing. Blinds keep out the sun."""
        low, high = self.reach
        cloth = any(int(p[3][0, 3] * 32) == MATERIALS.index("cloth") for p in self.parts)
        return not cloth and (min(self.size) < 0.2 or high <= 0.0 or high - low < 0.45 and max(self.size) < 0.45)

    def b(self, x0, x1, y0, y1, z0, z1, colour, material="paint", tint: float = 0.0, sides="xXyYzZ") -> None:
        self.box((x0, y0, z0), (x1, y1, z1), colour, material, tint, sides=sides)

    def legs(self, x: float, y: float, z: float, colour=STEEL, w: float = 0.028, material="metal") -> None:
        for i in (-1, 1):
            for j in (-1, 1):
                self.b(i * x - w / 2, i * x + w / 2, j * y - w / 2, j * y + w / 2, 0, z, colour, material, sides="xXyY")

    def ring(self, x0, x1, z0, z1, beside, above, y, colour, material="paint") -> None:
        """A mount with a window for a picture; it looks along +y."""
        for a, b, c, d in ((x0, x1, z0, z0 + above), (x0, x1, z1 - above, z1), (x0, x0 + beside, z0 + above, z1 - above), (x1 - beside, x1, z0 + above, z1 - above)):
            self.quad((b, y, c), (a, y, c), (a, y, d), (b, y, d), colour, material)

    def round(self, x, y, z0, z1, r, colour, material="paint", tint: float = 0.0, sides: int = 8, top: bool = True, r1: float | None = None, bottom: bool = False) -> None:
        a = np.linspace(0, 2 * np.pi, sides, endpoint=False)
        r1 = r if r1 is None else r1
        ring = np.c_[np.cos(a), np.sin(a), np.zeros(sides)]
        low, high = ring * r + (x, y, z0), ring * r1 + (x, y, z1)
        i, j = np.arange(sides), (np.arange(sides) + 1) % sides
        out = ring + (0, 0, (r - r1) / max(abs(z1 - z0), 1e-6))
        self.smooth(np.concatenate([low, high]), np.concatenate([out, out]), np.concatenate([np.c_[i, j, j + sides], np.c_[i, j + sides, i + sides]]), colour, material, tint)
        fan = np.c_[np.zeros(sides - 2, int), np.arange(1, sides - 1), np.arange(2, sides)]
        if top and r1 > 0.004:
            self.add(high, fan, colour, material, tint)
        if bottom:
            self.add(low, fan[:, ::-1], colour, material, tint)

    def tube(self, p, q, r, colour, material="metal", sides: int = 5, tint: float = 0.0) -> None:
        p, q = np.asarray(p, float), np.asarray(q, float)
        way = (q - p) / np.linalg.norm(q - p)
        side = np.cross(way, (0, 0, 1.0) if abs(way[2]) < 0.9 else (0, 1.0, 0))
        side /= np.linalg.norm(side)
        up = np.cross(side, way)
        a = np.linspace(0, 2 * np.pi, sides, endpoint=False)[:, None]
        ring = np.cos(a) * side - np.sin(a) * up
        i, j = np.arange(sides), (np.arange(sides) + 1) % sides
        self.smooth(np.concatenate([p + ring * r, q + ring * r]), np.concatenate([ring, ring]), np.concatenate([np.c_[i, j, j + sides], np.c_[i, j + sides, i + sides]]), colour, material, tint)

    def wire(self, points, r, colour, material="metal", sides: int = 5, tint: float = 0.0) -> None:
        """A bent tube."""
        for p, q in zip(points[:-1], points[1:]):
            self.tube(p, q, r, colour, material, sides, tint)

    def slope(self, x0, x1, y0, z0, y1, z1, thick, colour, material="paint", tint: float = 0.0) -> None:
        """A tilted board from (y0, z0) to (y1, z1), thick across."""
        d = np.array([y1 - y0, z1 - z0])
        n = np.array([-d[1], d[0]]) / np.hypot(*d) * thick
        p = [(x0, y0, z0), (x1, y0, z0), (x1, y1, z1), (x0, y1, z1)]
        q = [(x, y + n[0], z + n[1]) for x, y, z in p]
        for f in ([q[0], q[1], q[2], q[3]], [p[3], p[2], p[1], p[0]], [p[0], p[1], q[1], q[0]], [p[2], p[3], q[3], q[2]], [p[1], p[2], q[2], q[1]], [p[3], p[0], q[0], q[3]]):
            self.quad(*f, colour, material, tint)

    def pad(self, x0, x1, y0, y1, z0, z1, r, colour, material="carpet", tint: float = 0.0, lean=None) -> None:
        """A block with soft edges: cushions, mattresses, cases. lean = (y, z, degrees) tips it backwards about that line."""
        middle, half = np.array([x0 + x1, y0 + y1, z0 + z1]) / 2, np.array([x1 - x0, y1 - y0, z1 - z0]) / 2
        r = min(r, *(half * 0.98))
        signs = np.array([(a, b, c) for a in (-1, 1) for b in (-1, 1) for c in (-1, 1)], float)
        points, normals = [], []
        for s in signs:  # every corner is three points, one on each face
            for k in range(3):
                points.append(middle + s * (half - r * (np.arange(3) != k)))
                normals.append(s * (np.arange(3) == k))
        points, normals = np.array(points), np.array(normals)
        index = lambda s, k: int(((s[0] > 0) * 4 + (s[1] > 0) * 2 + (s[2] > 0)) * 3 + k)
        faces = []
        def face(corners):
            p = points[corners]
            up = np.cross(p[1] - p[0], p[2] - p[0]) @ normals[corners].sum(0) > 0
            corners = corners if up else corners[::-1]
            faces.extend([corners[0], corners[k], corners[k + 1]] for k in range(1, len(corners) - 1))
        for k in range(3):
            i, j = (k + 1) % 3, (k + 2) % 3
            for s in (-1, 1):
                ring = []
                for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                    c = np.zeros(3)
                    c[k], c[i], c[j] = s, a, b
                    ring.append(index(c, k))
                face(ring)
            for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1)):  # the edges along k
                c, d = np.zeros(3), np.zeros(3)
                c[k], c[i], c[j] = -1, a, b
                d[k], d[i], d[j] = 1, a, b
                face([index(c, i), index(d, i), index(d, j), index(c, j)])
        for s in signs:
            face([index(s, 0), index(s, 1), index(s, 2)])
        if lean is not None:
            y, z, turn = lean[0], lean[1], np.radians(lean[2])
            c, s = np.cos(turn), np.sin(turn)
            rows = lambda v: np.c_[v[:, 0], c * v[:, 1] - s * v[:, 2], s * v[:, 1] + c * v[:, 2]]
            points, normals = rows(points - (0, y, z)) + (0, y, z), rows(normals)
        self.smooth(points, normals, faces, colour, material, tint)

    def skin(self, grid, thick: float, colour, material="paint", tint: float = 0.0, closed: bool = False, inside: bool = True) -> None:
        """A bent sheet through rows of points, seen from both sides unless nobody can look inside. It shows its front where a row runs to the right and the next lies above."""
        p = np.asarray(grid, float)
        if closed:
            p = np.concatenate([p, p[:, :1]], 1)
        a, b = np.gradient(p, axis=1), np.gradient(p, axis=0)
        if closed:
            a[:, 0] = a[:, -1] = (p[:, 1] - p[:, -2]) / 2
        n = np.cross(a, b)
        long = np.linalg.norm(n, axis=2)
        n /= np.maximum(long, 1e-9)[..., None]
        for i in np.flatnonzero((long < 1e-9).any(1)):  # rows drawn together in one point. A normal of length 0 blackens the pixel, and the eye of the camera with it
            n[i, long[i] < 1e-9] = n[i - 1 if i else 1].mean(0) + (0, 0, 1e-6)
            n[i] /= np.linalg.norm(n[i], axis=1)[:, None]
        rows, columns = p.shape[:2]
        k = (np.arange(rows - 1)[:, None] * columns + np.arange(columns - 1)).reshape(-1)
        faces = np.concatenate([np.c_[k, k + 1, k + columns + 1], np.c_[k, k + columns + 1, k + columns]])
        back = p - n * thick
        self.smooth(p, n, faces, colour, material, tint)
        if not inside:
            return
        self.smooth(back, -n, faces[:, ::-1], colour, material, tint)
        if thick < 0.004:
            return
        rim = [(p[0], back[0], 1), (p[-1], back[-1], -1), *([] if closed else [(p[:, 0], back[:, 0], -1), (p[:, -1], back[:, -1], 1)])]
        for e, f, s in rim:
            i = np.arange(len(e) - 1)
            m = len(e)
            q = np.concatenate([np.c_[i + m, i + m + 1, i + 1], np.c_[i + m, i + 1, i]])
            self.add(np.concatenate([e, f]), q if s > 0 else q[:, ::-1], colour, material, tint)

    def lathe(self, x, y, profile, colour, material="gloss", sides: int = 12, tint: float = 0.0, bent: bool = False) -> None:
        """Turned on a wheel: profile holds (radius, height) from the foot up. bent rounds what lies between them, as clay is round."""
        radii = [r for r, _ in profile]
        sides = max(sides, 16 if 0.04 < max(radii) < 0.15 else 20 if max(radii) >= 0.15 else 0)  # nobody sees corners on what is larger than a cup
        a = np.linspace(0, 2 * np.pi, sides, endpoint=False)
        if bent:
            q = np.array([profile[0], *profile, profile[-1]], float)
            half = (9 * (q[1:-2] + q[2:-1]) - q[:-3] - q[3:]) / 16
            profile = [(max(r, 0.0), z) for pair in zip(q[1:-2], half) for r, z in pair] + [profile[-1]]
        open_ = radii[-1] > 0.03 or radii[0] == max(radii)  # one looks into a bowl from above and into a shade from below
        self.skin([[(x + r * np.cos(t), y + r * np.sin(t), z) for t in a] for r, z in profile], 0.0, colour, material, tint, closed=True, inside=open_)

    def plate(self, ring, z0, z1, colour, material="paint", tint: float = 0.0) -> None:
        """A flat board of any outline, given against the clock."""
        q = np.asarray(ring, float)
        n = len(q)
        faces = _cut(Polygon(q))
        for z, up in ((z1, True), (z0, False)):
            k = np.arange(len(faces)).reshape(-1, 3)
            self.add(np.c_[faces, np.full(len(faces), z)], k if up else k[:, ::-1], colour, material, tint)
        i, j = np.arange(n), (np.arange(n) + 1) % n
        self.add(np.concatenate([np.c_[q, np.full(n, z0)], np.c_[q, np.full(n, z1)]]), np.concatenate([np.c_[i, j, j + n], np.c_[i, j + n, i + n]]), colour, material, tint)

    def front(self, x0, x1, y, z0, z1, kind: str, k: int | None = None, how: str = "paper", part=(0.0, 1.0, 0.0, 1.0)) -> None:
        """Something printed that looks along +y, as on a wall."""
        self.show((x1, y, z0), (x0, y, z0), (x0, y, z1), (x1, y, z1), kind, k, how, part)

    def rear(self, x0, x1, y, z0, z1, kind: str, k: int | None = None, how: str = "paper", part=(0.0, 1.0, 0.0, 1.0)) -> None:
        """Something printed that looks along -y."""
        self.show((x0, y, z0), (x1, y, z0), (x1, y, z1), (x0, y, z1), kind, k, how, part)

    def lying(self, x0, x1, y0, y1, z, kind: str, k: int | None = None, how: str = "paper", part=(0.0, 1.0, 0.0, 1.0)) -> None:
        """Something printed that lies and is read from -y."""
        self.show((x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z), kind, k, how, part)


def clear(p, x0, x1, y0, z0, y1, z1) -> None:
    """A clean pane of glass from (y0, z0) up to (y1, z1): one sees its edges only."""
    edge = (0.20, 0.34, 0.30)
    for a, b in (((x0, y0, z0), (x1, y0, z0)), ((x1, y0, z0), (x1, y1, z1)), ((x1, y1, z1), (x0, y1, z1)), ((x0, y1, z1), (x0, y0, z0))):
        p.tube(a, b, 0.004, edge, "gloss", 5)


def piece(width: float, depth: float, solid: float = 0.0):
    def keep(make):
        p = Piece((width, depth), solid)
        make(p)
        PIECES[make.__name__.strip("_")] = p
        return make
    return keep


def _books(p, x0, x1, y0, y1, z, high, turn, back: bool = False, lot: float = 0.0) -> None:
    """A shelf of books. Their backs are printed, the tops lie in the shade."""
    long, x = high * 3.5, x0
    while x < x1 - 0.03:
        w = min(x1 - x, turn.uniform(0.45, 0.8) * long)
        k, left = int(turn.integers(8)), turn.uniform(0, max(1 - w / long, 0))
        p.front(x, x + w, y1, z, z + high, "spines", k, "gloss", (left, left + w / long, 0, 1))
        if back:
            p.rear(x, x + w, y0, z, z + high, "spines", (k + 3) % 8, "gloss", (left, left + w / long, 0, 1))
        x += w
    p.quad((x0, y0, z + high * 0.70), (x1, y0, z + high * 0.70), (x1, y1 - 0.002, z + high * 0.70), (x0, y1 - 0.002, z + high * 0.70), (0.09, 0.085, 0.075), "paint")


def _slab(p, x, y, z0, z1, w, d, angle, colour, material="paint", tint: float = 0.0, sides="xXyYZ") -> None:
    """A flat thing that lies turned by an angle in degrees."""
    a = np.radians(angle)
    p.box((-w / 2, -d / 2, z0), (w / 2, d / 2, z1), colour, material, tint, frame=((x, y), (np.cos(a), np.sin(a)), (-np.sin(a), np.cos(a))), sides=sides)


def _shell(p, colour, tint: float, wide: float = 0.215, x: float = 0.0, material="gloss") -> None:
    """Seat and back of a chair from one piece of plastic, hollow where one sits."""
    line = [(0.235, 0.425, 0.90), (0.20, 0.448, 0.97), (0.08, 0.446, 1.0), (-0.08, 0.434, 1.0), (-0.165, 0.448, 0.98), (-0.212, 0.515, 0.95), (-0.232, 0.63, 0.98), (-0.252, 0.75, 1.0), (-0.268, 0.825, 0.93), (-0.272, 0.845, 0.80)]
    grid = []
    for k, (y, z, w) in enumerate(line):
        seat = k < 5
        grid.append([(x + wide * w * s, y + (0 if seat else 0.030 * s * s), z + (0.012 * s * s if seat else 0)) for s in np.linspace(-1, 1, 5)])
    p.skin(grid, 0.007, colour, material, tint)


def _tray(p, half: float = 1.2) -> None:
    """Pens and a sponge below a board."""
    p.b(-half, half, -0.02, 0.05, 0.90, 0.915, STEEL, "metal")
    p.b(-half, half, 0.045, 0.05, 0.915, 0.93, STEEL, "metal", sides="yYZ")
    for x, c in ((0.10, RED), (0.24, BLUE), (0.37, DARK)):
        p.tube((x * half, 0.01, 0.924), (x * half + 0.12, 0.018, 0.924), 0.008, c, "gloss", 6)
    p.pad(-0.42 * half, -0.42 * half + 0.13, -0.01, 0.04, 0.915, 0.955, 0.008, (0.05, 0.10, 0.25), "carpet")


def _ledge(p) -> None:
    """Chalk, its dust and the felt below a blackboard."""
    p.b(-1.75, 1.75, -0.02, 0.06, 0.90, 0.925, OAK, "timber")
    p.quad((-1.70, -0.01, 0.9255), (1.70, -0.01, 0.9255), (1.70, 0.05, 0.9255), (-1.70, 0.05, 0.9255), (0.42, 0.40, 0.34), "carpet")
    for x, c in ((-0.9, WHITE), (-0.82, YELLOW), (0.5, WHITE), (0.56, (0.55, 0.30, 0.28))):
        p.tube((x, 0.0, 0.932), (x + 0.06, 0.012, 0.932), 0.0055, c, "paint", 6)
    p.pad(-0.45, -0.32, -0.005, 0.045, 0.926, 0.965, 0.006, (0.08, 0.11, 0.20), "carpet")


def _low_shelf(p, seed: int) -> None:
    """A shelf at the height of the chest with covers turned to the reader at +y, books behind."""
    white = (0.60, 0.60, 0.585)
    for x in (-0.46, 0.46):
        p.b(x - 0.015, x + 0.015, -0.20, 0.20, 0, 1.2, white, "paint")
    turn = np.random.default_rng(seed)
    for z in (0.06, 0.44, 0.82):
        p.b(-0.445, 0.445, -0.20, 0.20, z - 0.02, z, white, "paint", sides="yYzZ")
        _books(p, -0.44, 0.44, -0.18, 0.0, z, 0.30, turn, back=True)
        for x in (-0.29, 0.0, 0.29):
            p.slope(x - 0.095, x + 0.095, 0.16, z + 0.005, 0.05, z + 0.27, 0.01, (0.42, 0.41, 0.38), "gloss")
            p.show((x + 0.095, 0.1612, z + 0.005), (x - 0.095, 0.1612, z + 0.005), (x - 0.095, 0.0512, z + 0.27), (x + 0.095, 0.0512, z + 0.27), "cover", int(turn.integers(20)), "gloss")
    p.b(-0.475, 0.475, -0.21, 0.21, 1.2, 1.23, white, "gloss")


def _bookcase(p, seed: int) -> None:
    """Books, with files, a pot or a picture where they leave room."""
    p.b(-0.45, -0.42, -0.17, 0.16, 0, 1.95, OAK, "timber")
    p.b(0.42, 0.45, -0.17, 0.16, 0, 1.95, OAK, "timber")
    p.b(-0.42, 0.42, -0.17, -0.155, 0, 1.95, WALNUT, "timber", sides="Y")
    turn = np.random.default_rng(seed)
    for k, z in enumerate((0.05, 0.42, 0.79, 1.16, 1.53)):
        p.b(-0.42, 0.42, -0.155, 0.15, z - 0.02, z, OAK, "timber", sides="YzZ")
        what = turn.random()
        end = 0.41 if what < 0.45 else turn.uniform(-0.05, 0.22)
        _books(p, -0.41, end, -0.15, 0.09, z, 0.315, turn)
        if what > 0.85:
            p.b(end + 0.03, 0.40, -0.08, 0.10, z, z + 0.13, (0.36, 0.24, 0.13), "paint", sides="xXYZ")
        elif what > 0.65:
            x = (end + 0.41) / 2
            p.lathe(x, 0.0, [(0.03, z), (0.055, z + 0.05), (0.06, z + 0.10), (0.03, z + 0.17), (0.035, z + 0.19)], [(0.10, 0.20, 0.30), (0.45, 0.42, 0.36), (0.24, 0.08, 0.05)][turn.integers(3)], "gloss", bent=True)
        elif what > 0.45:
            p.slope(end + 0.03, min(end + 0.20, 0.40), 0.10, z, 0.02, z + 0.22, 0.01, DARK, "timber")
            p.show((min(end + 0.19, 0.39), 0.112, z + 0.01), (end + 0.04, 0.112, z + 0.01), (end + 0.04, 0.034, z + 0.21), (min(end + 0.19, 0.39), 0.034, z + 0.21), "art", int(turn.integers(13)))
    p.b(-0.45, 0.45, -0.17, 0.16, 1.93, 1.95, OAK, "timber", sides="YzZ")


def _stack(p, seed: int) -> None:
    """One bay of a library shelf with books on both sides; bays stand side by side along x."""
    steel = (0.44, 0.44, 0.42)
    for x in (-0.4625, 0.4625):
        p.b(x - 0.0125, x + 0.0125, -0.27, 0.27, 0, 2.1, steel, "metal")
    p.b(-0.45, 0.45, -0.27, 0.27, 0, 0.09, steel, "metal", sides="yYZ")
    p.b(-0.45, 0.45, -0.27, 0.27, 2.07, 2.1, steel, "metal", sides="yYzZ")
    turn = np.random.default_rng(seed)
    for z in (0.09, 0.48, 0.87, 1.26, 1.65):
        if z > 0.1:
            p.b(-0.45, 0.45, -0.25, 0.25, z - 0.02, z, steel, "metal", sides="yYzZ")
        for s in (1, -1):
            end = 0.44 if turn.random() < 0.6 else turn.uniform(0.05, 0.4)
            if s > 0:
                _books(p, -0.44, end, 0.0, 0.225, z, 0.33, turn)
            else:
                w = (end + 0.44) / 1.155
                left = turn.uniform(0, 1 - w)
                p.rear(-0.44, end, -0.225, z, z + 0.33, "spines", int(turn.integers(8)), "gloss", (left, left + w, 0, 1))
                p.quad((-0.44, -0.223, z + 0.23), (end, -0.223, z + 0.23), (end, 0.0, z + 0.23), (-0.44, 0.0, z + 0.23), (0.09, 0.085, 0.075), "paint")


def _magazines(p, seed: int) -> None:
    """Rack for periodicals, covers to the front."""
    p.b(-0.475, 0.475, -0.20, -0.17, 0, 1.4, OAK, "timber")
    for x in (-0.46, 0.46):
        p.b(x - 0.015, x + 0.015, -0.17, 0.16, 0, 1.35, OAK, "timber")
    turn = np.random.default_rng(seed)
    for k, z in enumerate((0.15, 0.55, 0.95)):
        y0, y1 = 0.12 - 0.06 * k, -0.02 - 0.06 * k
        p.slope(-0.45, 0.45, y0, z, y1, z + 0.34, -0.015, OAK, "timber")
        p.b(-0.445, 0.445, y0 + 0.012, y0 + 0.022, z - 0.01, z + 0.05, OAK, "timber")
        for i in range(4):
            if turn.random() < 0.9:
                x = -0.33 + 0.22 * i
                q = [(x + 0.098, y0 + 0.022, z + 0.02), (x - 0.098, y0 + 0.022, z + 0.02), (x - 0.098, y0 - 0.086, z + 0.285), (x + 0.098, y0 - 0.086, z + 0.285)]
                p.show(*q, "cover", int(turn.integers(20)), "gloss")


def _loft(p, printed: bool, wood, ladder: bool = True) -> None:
    """上床下桌, as the dormitories of 清華 have it: ivory steel and laminate, a box of shelves above the desk, white drawers below, a wardrobe, a ladder. The wall is at -y, its user sits at +y."""
    dark = tuple(0.25 * c for c in wood)
    for x in (-1.0, 1.0):
        for y in (-0.46, 0.46):
            p.b(x - 0.028, x + 0.028, y - 0.028, y + 0.028, 0, 1.99, IVORY, "gloss", sides="xXyYZ")
        p.b(x - 0.012, x + 0.012, -0.43, 0.43, 1.60, 1.96 if ladder or x < 0 else 1.74, wood, "timber")  # one steps over the foot from a stair
    p.b(-1.0, 1.0, -0.45, 0.45, 1.60, 1.68, wood, "timber")
    p.b(-0.97, 0.97, 0.452, 0.474, 1.56, 1.82, wood, "timber")
    p.pad(-0.97, 0.97, -0.44, 0.44, 1.68, 1.79, 0.03, (0.58, 0.58, 0.55), "carpet")
    p.pad(-0.95, -0.52, -0.32, 0.32, 1.78, 1.90, 0.055, (0.60, 0.60, 0.58) if printed else ANY, "carpet", 0 if printed else 1)
    # The blanket lies as it was thrown back.
    wave = lambda u, v: 0.030 * np.sin(5.1 * u + 2.3 * v) + 0.018 * np.sin(11.0 * v - 3.0 * u)
    if printed:
        for i in range(5):
            for j in range(4):
                spot = lambda a, b: (-0.40 + 1.33 * a / 5, -0.42 + 0.84 * b / 4, 1.835 + wave(a / 5, b / 4))
                p.show(spot(i, j), spot(i + 1, j), spot(i + 1, j + 1), spot(i, j + 1), "cloth", None, "paper", (i / 5, (i + 1) / 5, 1 - (j + 1) / 4, 1 - j / 4))
        p.b(-0.40, 0.93, -0.42, 0.42, 1.79, 1.80, (0.40, 0.40, 0.38), "carpet", sides="xXyY")
    else:
        p.skin([[(-0.40 + 1.36 * u - 0.10 * v * u, -0.45 + 0.90 * v, 1.825 + wave(u, v) * 1.2 - 0.05 * (abs(v - 0.5) > 0.48)) for u in np.linspace(0, 1, 9)] for v in np.linspace(0, 1, 7)], 0.025, ANY, "carpet", 1)
    end = 0.51 if ladder else 0.93
    p.wire([(-0.93, 0.463, 1.80), (-0.93, 0.463, 2.05), (-0.89, 0.463, 2.10), (end - 0.04, 0.463, 2.10), (end, 0.463, 2.05), (end, 0.463, 1.80)], 0.014, IVORY, "gloss", 6)
    for x in (-0.45, 0.03):
        p.tube((x, 0.463, 1.80), (x, 0.463, 2.09), 0.010, IVORY, "gloss")
    # The desk, its lamp, and the box of shelves with what stands in it.
    p.pad(-0.97, 0.33, -0.46, 0.14, 0.71, 0.74, 0.006, wood, "timber")
    p.b(-0.97, -0.945, -0.46, 0.12, 0, 0.71, wood, "timber")
    for z in (1.12, 1.55):
        p.b(-0.97, 0.33, -0.46, -0.20, z, z + 0.02, wood, "timber")
    for x in (-0.97, -0.33, 0.31):
        p.b(x, x + 0.02, -0.46, -0.20, 1.14, 1.55, wood, "timber")
    p.b(-0.31, 0.31, -0.46, -0.21, 1.34, 1.355, wood, "timber")
    p.b(-0.97, 0.33, -0.222, -0.20, 1.05, 1.12, wood, "timber")
    p.b(-0.75, 0.10, -0.30, -0.26, 1.095, 1.12, (0.62, 0.61, 0.56), "lamp")
    turn = np.random.default_rng(8 + printed)
    _books(p, -0.93, -0.45, -0.44, -0.24, 1.14, 0.27, turn)
    p.pad(-0.26, -0.06, -0.40, -0.24, 1.14, 1.29, 0.02, [(0.36, 0.24, 0.13), (0.10, 0.22, 0.30)][printed], "paint")
    p.round(0.10, -0.32, 1.14, 1.31, 0.05, [(0.45, 0.30, 0.10), (0.42, 0.10, 0.08)][printed], "gloss", sides=10)
    p.round(0.20, -0.30, 1.355, 1.48, 0.045, (0.60, 0.60, 0.57), "gloss", sides=10)
    _books(p, -0.29, 0.05, -0.44, -0.26, 1.355, 0.17, turn)
    # White drawers on wheels under the desk.
    p.b(-0.08, 0.28, -0.42, 0.08, 0.05, 0.63, (0.56, 0.56, 0.53), "gloss")
    for z0, z1 in ((0.07, 0.31), (0.32, 0.46), (0.47, 0.61)):
        p.b(-0.075, 0.275, 0.08, 0.095, z0, z1, (0.60, 0.60, 0.57), "gloss", sides="xXYzZ")
        p.b(0.02, 0.18, 0.095, 0.112, z1 - 0.045, z1 - 0.03, STEEL, "metal")
    # The wardrobe has a slot for shoes below its two doors.
    p.b(0.35, 0.965, -0.46, 0.16, 0.0, 1.585, wood, "timber")
    p.b(0.38, 0.935, 0.16, 0.162, 0.07, 0.23, dark, "paint", sides="Y")
    p.b(0.654, 0.661, 0.16, 0.163, 0.26, 1.56, dark, "paint", sides="Y")
    for s in (-1, 1):
        p.wire([(0.658 + s * 0.035, 0.158, 0.86), (0.658 + s * 0.035, 0.185, 0.89), (0.658 + s * 0.035, 0.185, 1.03), (0.658 + s * 0.035, 0.158, 1.06)], 0.006, STEEL)
    if ladder:
        p.b(0.58, 0.62, 0.43, 0.47, 0, 2.08, IVORY, "gloss", sides="xXyYZ")
        for z in np.arange(0.28, 1.7, 0.28):
            p.b(0.62, 0.975, 0.435, 0.465, z, z + 0.028, (0.09, 0.09, 0.09), "rubber")


def _wardrobe(p, wood) -> None:
    """Two cupboards with two doors each and a slot for shoes below."""
    dark = tuple(0.25 * c for c in wood)
    p.b(-0.6, 0.6, -0.30, 0.29, 0, 2.0, wood, "timber")
    p.b(-0.003, 0.003, 0.29, 0.292, 0.04, 2.0, dark, "paint", sides="Y")
    for x in (-0.3, 0.3):
        p.b(x - 0.27, x + 0.27, 0.29, 0.292, 0.07, 0.23, dark, "paint", sides="Y")
        p.b(x - 0.003, x + 0.003, 0.29, 0.292, 0.26, 1.98, dark, "paint", sides="Y")
        for s in (-1, 1):
            p.wire([(x + s * 0.035, 0.288, 0.96), (x + s * 0.035, 0.315, 0.99), (x + s * 0.035, 0.315, 1.13), (x + s * 0.035, 0.288, 1.16)], 0.006, STEEL)


def _cell(p, deep: float, ajar: bool, wide: float = 0.475, board: str = "gloss") -> None:
    """The boards of a stall on little feet, black hinges and a lock, and a door of the same colour."""
    for x in (-wide, wide - 0.02):
        p.b(x, x + 0.02, -deep, deep, 0.10, 1.98, ANY, board, 1)
    p.b(-wide + 0.02, -0.32, deep - 0.02, deep, 0.10, 1.98, ANY, board, 1)
    p.b(0.34, wide - 0.02, deep - 0.02, deep, 0.10, 1.98, ANY, board, 1)
    p.b(-wide, wide, deep - 0.025, deep + 0.005, 1.95, 2.0, STEEL, "metal")
    for x in (-0.38, 0.40):
        p.round(x, deep - 0.01, 0, 0.10, 0.018, DARK, "rubber", sides=6, top=False)
    for z in (0.28, 1.72):
        p.b(-0.335, -0.295, deep - 0.026, deep + 0.012, z, z + 0.07, DARK, "rubber")
    if ajar:
        p.slope(-0.335, -0.315, deep - 0.62, 0.12, deep - 0.02, 0.12, 1.78, ANY, board, 1)
        p.b(-0.345, -0.300, deep - 0.60, deep - 0.55, 0.98, 1.05, DARK, "rubber")
    else:
        p.b(-0.32, 0.335, deep - 0.016, deep - 0.002, 0.12, 1.92, ANY, board, 1)
        p.round(0.27, deep + 0.004, 0.98, 1.05, 0.022, DARK, "rubber", sides=8)


def _blanket(p, half: float, y0: float, y1: float, z: float, low: float) -> None:
    """A cover that lies in soft folds and hangs down at the sides."""
    grid = []
    for v in np.linspace(0, 1, 8):
        row = []
        for u in np.linspace(-1, 1, 13):
            fall = max(abs(u) - 0.80, 0) / 0.20
            row.append((half * (min(abs(u), 0.80) / 0.80 * 0.97 + 0.03 * fall) * np.sign(u) + 0.006 * np.sin(23 * v) * fall, y0 + (y1 - y0) * v,
                        z - (z - low) * fall ** 1.3 + 0.013 * np.sin(6 * u + 3 * v) * np.sin(9 * v + u) * (1 - fall)))
        grid.append(row)
    p.skin(grid, 0.02, ANY, "carpet", 1)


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
    _shell(p, ANY, 1)
    for i in (-1, 1):
        p.wire([(i * 0.21, 0.21, 0), (i * 0.18, 0.17, 0.425), (i * 0.18, -0.13, 0.425), (i * 0.21, -0.24, 0)], 0.011, STEEL, sides=6)
    p.tube((-0.18, 0.12, 0.42), (0.18, 0.12, 0.42), 0.009, STEEL)
    p.tube((-0.18, -0.10, 0.42), (0.18, -0.10, 0.42), 0.009, STEEL)


@piece(0.60, 0.80)
def tablet_chair(p):
    """課桌椅: a black shell with a cream writing board on its right arm and a rack for books below."""
    _shell(p, (0.030, 0.031, 0.034), 0, 0.21, -0.03)
    for i in (-1, 1):
        x = i * 0.19 - 0.03
        p.wire([(x + i * 0.02, 0.22, 0), (x, 0.17, 0.425), (x, -0.13, 0.425), (x + i * 0.02, -0.25, 0)], 0.012, STEEL, sides=6)
    for z, r in ((0.20, 0.006),):
        for y in (-0.14, -0.05, 0.04, 0.13):
            p.tube((-0.22, y, z), (0.16, y, z), r, STEEL, sides=4)
    p.wire([(0.18, 0.02, 0.42), (0.25, 0.02, 0.55), (0.25, 0.08, 0.70), (0.25, 0.30, 0.70)], 0.012, STEEL, sides=6)
    p.plate([(0.18, -0.12), (0.29, -0.13), (0.325, -0.08), (0.325, 0.36), (0.29, 0.40), (-0.12, 0.40), (-0.16, 0.36), (-0.16, 0.18), (-0.12, 0.14), (0.08, 0.13), (0.14, 0.08)], 0.71, 0.728, ANY, "gloss", 1)


@piece(0.66, 0.46, 0.76)
def school_desk(p):
    for i in (-1, 1):
        p.wire([(i * 0.29, 0.20, 0.02), (i * 0.29, -0.20, 0.02)], 0.013, GREY)
        p.tube((i * 0.29, 0.12, 0.02), (i * 0.29, 0.12, 0.72), 0.014, GREY, sides=6)
        p.tube((i * 0.29, -0.12, 0.02), (i * 0.29, -0.12, 0.72), 0.014, GREY, sides=6)
    p.pad(-0.33, 0.33, -0.23, 0.23, 0.72, 0.745, 0.006, ANY, "gloss", 1)
    p.b(-0.28, 0.28, -0.18, 0.20, 0.58, 0.72, GREY, "metal", sides="xXYz")
    p.b(-0.275, 0.275, -0.175, 0.195, 0.585, 0.59, (0.12, 0.122, 0.125), "metal", sides="Z")


@piece(1.6, 0.5, 0.76)
def lecture_table(p):
    """A table for three in a lecture hall, with a front board."""
    p.pad(-0.8, 0.8, -0.25, 0.25, 0.715, 0.75, 0.008, PLY, "timber")
    p.b(-0.78, 0.78, 0.21, 0.23, 0.22, 0.715, BEECH, "timber")
    for x in (-0.74, 0.74):
        p.b(x - 0.02, x + 0.02, -0.18, 0.21, 0.03, 0.715, GREY, "metal", sides="xXyY")
        p.b(x - 0.03, x + 0.03, -0.23, 0.23, 0, 0.03, DARK, "metal", sides="xXyYZ")
    p.b(-0.72, 0.72, -0.10, 0.20, 0.55, 0.562, GREY, "metal", sides="yYzZ")


@piece(0.52, 0.56)
def hall_seat(p):
    """Upholstered seat of an auditorium, its seat folded up as when nobody is there."""
    p.pad(-0.225, 0.225, -0.10, 0.02, 0.36, 0.83, 0.035, ANY, "carpet", 1, lean=(-0.05, 0.36, 8))
    p.pad(-0.225, 0.225, -0.22, -0.13, 0.36, 1.0, 0.035, ANY, "carpet", 1, lean=(-0.18, 0.36, 9))
    p.b(-0.225, 0.225, -0.245, -0.225, 0.34, 0.80, WALNUT, "timber", sides="xXyzZ")
    for x in (-0.26, 0.26):
        p.b(x - 0.022, x + 0.022, -0.20, 0.10, 0, 0.60, DARK, "metal", sides="xXyY")
        p.pad(x - 0.03, x + 0.03, -0.22, 0.20, 0.585, 0.615, 0.008, WALNUT, "timber")


@piece(0.60, 0.62)
def office_chair(p):
    p.round(0, 0, 0.10, 0.43, 0.026, DARK, "metal", sides=8, top=False)
    p.round(0, 0, 0.09, 0.16, 0.05, DARK, "gloss", sides=8)
    for a in np.arange(5) * 2 * np.pi / 5 + 0.3:
        u = np.array([np.cos(a), np.sin(a)])
        p.tube((*(u * 0.03), 0.115), (*(u * 0.27), 0.075), 0.020, DARK, "gloss", sides=5)
        p.round(*(u * 0.28), 0.0, 0.055, 0.027, DARK, "rubber", sides=7)
    p.pad(-0.245, 0.245, -0.21, 0.255, 0.43, 0.515, 0.035, ANY, "carpet", 1)
    p.b(-0.17, 0.17, -0.12, 0.14, 0.40, 0.43, DARK, "metal", sides="xXyYz")
    line = [(-0.215, 0.60, 0.88), (-0.228, 0.68, 0.98), (-0.25, 0.80, 1.0), (-0.28, 0.93, 0.95), (-0.30, 1.0, 0.80)]
    p.skin([[(0.225 * w * s, y + 0.045 * s * s, z) for s in np.linspace(-1, 1, 6)] for y, z, w in line], 0.028, ANY, "carpet", 1)
    p.wire([(0, -0.10, 0.41), (0, -0.27, 0.45), (0, -0.285, 0.80)], 0.018, DARK, "gloss", sides=6)
    for i in (-1, 1):
        p.wire([(i * 0.20, 0.0, 0.42), (i * 0.275, 0.0, 0.46), (i * 0.275, -0.02, 0.66)], 0.013, DARK, "gloss", sides=5)
        p.pad(i * 0.275 - 0.028, i * 0.275 + 0.028, -0.14, 0.12, 0.66, 0.69, 0.012, DARK, "rubber")


@piece(0.36, 0.36)
def stool(p):
    p.pad(-0.16, 0.16, -0.16, 0.16, 0.46, 0.50, 0.018, ANY, "gloss", 1)
    for i in (-1, 1):
        for j in (-1, 1):
            p.tube((i * 0.12, j * 0.12, 0.46), (i * 0.155, j * 0.155, 0), 0.012, STEEL)
    for z, r in ((0.16, 0.147),):
        for a, b in (((-r, -r), (r, -r)), ((r, -r), (r, r)), ((r, r), (-r, r)), ((-r, r), (-r, -r))):
            p.tube((*a, z), (*b, z), 0.008, STEEL, sides=4)


@piece(1.4, 0.7, 0.76)
def desk(p):
    """Desk with drawers; its user sits at -y."""
    p.pad(-0.7, 0.7, -0.35, 0.35, 0.71, 0.74, 0.007, ANY, "gloss", 1)
    p.b(-0.68, 0.68, 0.30, 0.32, 0.20, 0.71, GREY, "metal", sides="yY")
    p.b(0.27, 0.68, -0.32, 0.28, 0.06, 0.71, GREY, "metal", sides="xXyY")
    for z, h in ((0.225, 0.145), (0.45, 0.07), (0.60, 0.07)):
        p.b(0.29, 0.66, -0.335, -0.32, z - h, z + h - 0.008, (0.36, 0.365, 0.37), "metal", sides="yxXzZ")
        p.b(0.40, 0.55, -0.345, -0.335, z + h - 0.045, z + h - 0.032, STEEL, "metal")
    p.b(-0.68, -0.64, -0.32, 0.32, 0, 0.71, GREY, "metal", sides="xXyY")
    p.round(-0.55, 0.27, 0.738, 0.742, 0.03, DARK, "rubber", sides=8)


@piece(0.55, 0.30)
def computer(p):
    """Screen, keyboard and mouse, to be put on a desk: z 0 is the table top."""
    p.pad(-0.27, 0.27, 0.05, 0.085, 0.095, 0.415, 0.008, DARK, "gloss")
    p.rear(-0.258, 0.258, 0.0485, 0.118, 0.405, "screen", how="screen")
    p.b(-0.03, 0.03, 0.08, 0.10, 0.01, 0.22, DARK, "metal", sides="xXyYZ")
    p.plate([(-0.11, -0.01), (0.11, -0.01), (0.09, 0.14), (-0.09, 0.14)], 0, 0.010, DARK, "metal")
    p.slope(-0.225, 0.185, -0.17, 0.006, -0.03, 0.020, 0.008, DARK, "rubber")
    p.show((-0.215, -0.168, 0.0150), (0.175, -0.168, 0.0150), (0.175, -0.034, 0.0286), (-0.215, -0.034, 0.0286), "keys", 0, "paper")
    p.pad(0.215, 0.275, -0.15, -0.05, 0, 0.030, 0.013, DARK, "gloss")
    p.wire([(0.245, -0.05, 0.015), (0.24, 0.04, 0.004), (0.10, 0.13, 0.004)], 0.0025, DARK, "rubber", 4)


@piece(0.20, 0.44)
def tower(p):
    p.pad(-0.09, 0.09, -0.21, 0.21, 0, 0.40, 0.006, DARK, "metal")
    for z in (0.30, 0.33, 0.36):
        p.b(-0.07, 0.07, -0.214, -0.21, z, z + 0.012, GREY, "gloss", sides="yzZ")
    p.quad((-0.008, -0.214, 0.24), (0.008, -0.214, 0.24), (0.008, -0.214, 0.256), (-0.008, -0.214, 0.256), (0.10, 0.35, 0.70), "lamp")


@piece(1.4, 0.7, 0.76)
def table(p):
    p.pad(-0.7, 0.7, -0.35, 0.35, 0.712, 0.742, 0.007, ANY, "gloss", 1)
    for i in (-1, 1):
        p.b(i * 0.60 - 0.02, i * 0.60 + 0.02, -0.03, 0.03, 0.05, 0.71, GREY, "metal", sides="xXyY")
        p.pad(i * 0.60 - 0.025, i * 0.60 + 0.025, -0.31, 0.31, 0.02, 0.055, 0.008, GREY, "metal")
        p.b(i * 0.60 - 0.02, i * 0.60 + 0.02, -0.29, 0.29, 0.69, 0.712, GREY, "metal", sides="xXyYz")
        for y in (-0.28, 0.28):
            p.round(i * 0.60, y, 0, 0.025, 0.022, DARK, "rubber", sides=6)
    p.b(-0.60, 0.60, -0.015, 0.015, 0.58, 0.63, GREY, "metal", sides="yYzZ")


@piece(1.2, 1.2, 0.76)
def round_table(p):
    p.round(0, 0, 0.715, 0.745, 0.6, ANY, "gloss", 1, sides=24, bottom=True)
    p.round(0, 0, 0.03, 0.715, 0.04, STEEL, "metal", sides=10, top=False)
    p.round(0, 0, 0, 0.012, 0.32, STEEL, "metal", sides=18)
    p.round(0, 0, 0.012, 0.045, 0.30, STEEL, "metal", sides=18, r1=0.05)


@piece(0.9, 0.9, 0.45)
def low_table(p):
    p.pad(-0.45, 0.45, -0.45, 0.45, 0.38, 0.42, 0.012, WALNUT, "timber")
    p.pad(-0.40, 0.40, -0.40, 0.40, 0.14, 0.16, 0.008, WALNUT, "timber")
    p.legs(0.40, 0.40, 0.38, WALNUT, 0.045, "timber")


@piece(1.9, 0.85, 0.7)
def sofa(p):
    p.b(-0.93, 0.93, -0.38, 0.40, 0.08, 0.26, ANY, "carpet", 1)
    for i in (-1, 1):
        x0, x1 = sorted((i * 0.005, i * 0.76))
        p.pad(x0, x1, -0.22, 0.43, 0.25, 0.43, 0.05, ANY, "carpet", 1)
        p.pad(x0, x1, -0.32, -0.14, 0.40, 0.80, 0.06, ANY, "carpet", 1, lean=(-0.2, 0.42, 9))
        p.pad(i * 0.86 - 0.095, i * 0.86 + 0.095, -0.40, 0.42, 0.08, 0.60, 0.05, ANY, "carpet", 1)
    p.pad(-0.93, 0.93, -0.425, -0.30, 0.10, 0.74, 0.04, ANY, "carpet", 1)
    p.legs(0.85, 0.33, 0.09, DARK, 0.045)


@piece(0.8, 0.8, 0.6)
def armchair(p):
    p.b(-0.38, 0.38, -0.34, 0.36, 0.08, 0.26, ANY, "carpet", 1)
    p.pad(-0.26, 0.26, -0.20, 0.39, 0.25, 0.43, 0.05, ANY, "carpet", 1)
    p.pad(-0.26, 0.26, -0.30, -0.12, 0.40, 0.80, 0.06, ANY, "carpet", 1, lean=(-0.2, 0.42, 9))
    p.pad(-0.38, 0.38, -0.40, -0.28, 0.10, 0.74, 0.04, ANY, "carpet", 1)
    for i in (-1, 1):
        p.pad(i * 0.325 - 0.075, i * 0.325 + 0.075, -0.36, 0.38, 0.08, 0.58, 0.045, ANY, "carpet", 1)
    p.legs(0.33, 0.30, 0.09, DARK, 0.04)


@piece(1.5, 0.45, 0.45)
def bench(p):
    for y in (-0.165, -0.055, 0.055, 0.165):
        p.pad(-0.75, 0.75, y - 0.047, y + 0.047, 0.415, 0.45, 0.008, OAK, "timber")
    for x in (-0.60, 0.60):
        p.wire([(x, 0.17, 0), (x, 0.17, 0.40), (x, -0.17, 0.40), (x, -0.17, 0)], 0.018, DARK, sides=6)


# ---------------------------------------------------------------- teaching

@piece(3.6, 0.12)
def whiteboard(p):
    """Hangs with its lower edge at 0.95 m."""
    p.b(-1.8, 1.8, -0.06, -0.02, 0.92, 2.12, STEEL, "metal")
    p.quad((1.76, -0.018, 0.96), (-1.76, -0.018, 0.96), (-1.76, -0.018, 2.08), (1.76, -0.018, 2.08), (0.68, 0.69, 0.69), "gloss")
    _tray(p)


@piece(3.6, 0.12)
def blackboard(p):
    p.b(-1.8, 1.8, -0.06, -0.02, 0.92, 2.12, OAK, "timber")
    p.quad((1.75, -0.018, 0.97), (-1.75, -0.018, 0.97), (-1.75, -0.018, 2.07), (1.75, -0.018, 2.07), (0.022, 0.065, 0.045), "rubber")
    _ledge(p)


@piece(2.6, 0.12)
def canvas(p):
    """Screen for the projector, hanging from 2.55 m."""
    p.pad(-1.3, 1.3, -0.05, 0.03, 2.48, 2.56, 0.012, WHITE, "metal")
    p.quad((1.22, 0.0, 1.05), (-1.22, 0.0, 1.05), (-1.22, 0.0, 2.48), (1.22, 0.0, 2.48), (0.70, 0.70, 0.70), "paint")
    p.b(-1.25, 1.25, -0.012, 0.012, 1.02, 1.05, DARK, "metal")


@piece(0.4, 0.4)
def projector(p):
    """Hangs under the ceiling: z 0 is the ceiling."""
    p.round(0, 0, -0.45, 0.0, 0.02, WHITE, "metal", sides=6, top=False)
    p.pad(-0.20, 0.20, -0.16, 0.16, -0.60, -0.47, 0.025, WHITE, "gloss")
    p.tube((0.09, 0.15, -0.535), (0.09, 0.185, -0.535), 0.035, DARK, "gloss", 10)
    p.b(-0.19, -0.08, 0.158, 0.163, -0.57, -0.50, GREY, "metal")
    p.b(-0.08, 0.08, -0.08, 0.08, -0.47, -0.44, GREY, "metal")


@piece(1.2, 0.65, 1.1)
def lectern(p):
    """The desk of the lecturer with its built-in computer."""
    p.b(-0.6, 0.6, -0.30, 0.32, 0, 0.92, (0.42, 0.42, 0.41), "metal")
    p.pad(-0.62, 0.62, -0.32, 0.34, 0.92, 0.95, 0.008, WALNUT, "timber")
    p.slope(-0.25, 0.25, 0.02, 0.96, 0.12, 1.26, 0.03, DARK, "gloss")
    p.show((-0.235, -0.0132, 0.985), (0.235, -0.0132, 0.985), (0.235, 0.080, 1.255), (-0.235, 0.080, 1.255), "screen", None, "screen")
    p.wire([(0.45, 0.1, 0.95), (0.43, 0.09, 1.12), (0.37, 0.03, 1.27)], 0.006, DARK, sides=5)
    p.pad(0.352, 0.378, 0.005, 0.05, 1.255, 1.285, 0.010, DARK, "rubber")
    p.b(-0.55, 0.0, -0.315, -0.30, 0.10, 0.86, (0.36, 0.36, 0.355), "metal", sides="yxXzZ")
    p.b(-0.05, -0.03, -0.325, -0.315, 0.45, 0.55, STEEL, "metal")
    p.pad(0.30, 0.42, -0.22, -0.02, 0.95, 0.975, 0.006, DARK, "rubber")


def _notices(p, seed: int) -> None:
    """A cork or felt board, full of sheets and a few posters."""
    turn = np.random.default_rng(seed)
    felt = [(0.06, 0.13, 0.085), (0.30, 0.17, 0.08), (0.05, 0.08, 0.16)][seed % 3]
    rim = (OAK, "timber") if seed % 3 else (STEEL, "metal")
    p.b(-0.6, 0.6, -0.03, 0.006, 1.0, 1.9, *rim, sides="xXzZ")
    p.quad((0.57, 0.0, 1.03), (-0.57, 0.0, 1.03), (-0.57, 0.0, 1.87), (0.57, 0.0, 1.87), felt, "carpet")
    for x0, x1, z0, z1 in ((-0.6, -0.565, 1.0, 1.9), (0.565, 0.6, 1.0, 1.9), (-0.565, 0.565, 1.0, 1.035), (-0.565, 0.565, 1.865, 1.9)):
        p.quad((x1, 0.006, z0), (x0, 0.006, z0), (x0, 0.006, z1), (x1, 0.006, z1), *rim)
    x, layer = -0.54, 0.002
    while x < 0.40:
        big = turn.random() < 0.3
        w = 0.42 if big and x < 0.12 else turn.choice([0.21, 0.21, 0.24])
        z = 1.85
        while z > 1.2:
            kind = "poster" if w > 0.3 else "paper"
            h = w * (25 / 18 if kind == "poster" else 15 / 11)
            if z - h < 1.04 or x + w > 0.56:
                break
            if turn.random() < 0.9:
                dx, dz, lean = turn.uniform(-0.010, 0.010), turn.uniform(-0.015, 0.0), np.radians(turn.normal(0, 1.4))
                c = np.array([x + dx + w / 2, z + dz - h / 2])
                corner = lambda i, j: (*(c + (i * w / 2 * np.cos(lean) - j * h / 2 * np.sin(lean), i * w / 2 * np.sin(lean) + j * h / 2 * np.cos(lean))),)
                layer += 0.0005
                (a, b), (e, f), (g, m), (q, r) = corner(1, -1), corner(-1, -1), corner(-1, 1), corner(1, 1)
                p.show((a, layer, b), (e, layer, f), (g, layer, m), (q, layer, r), kind, int(turn.integers(99)))
                pin = [RED, BLUE, YELLOW, WHITE][turn.integers(4)]
                p.pad(c[0] - 0.006, c[0] + 0.006, layer, layer + 0.010, c[1] + h * 0.46, c[1] + h * 0.46 + 0.012, 0.004, pin, "gloss")
            z -= h + turn.uniform(0.012, 0.035)
        x += w + turn.uniform(0.015, 0.035)


NOTICES = ("notice_board", *(f"notice_board_{k}" for k in "bcdefgh"))
for _k, _name in enumerate(NOTICES):
    PIECES[_name] = Piece((1.2, 0.05))
    _notices(PIECES[_name], 3 + _k)


# ---------------------------------------------------------------- libraries

@piece(2.4, 1.2, 0.76)
def reading_table(p):
    """For four, with a pane of frosted glass along its middle and a lamp on it."""
    white = (0.62, 0.62, 0.61)
    p.b(-1.2, 1.2, -0.6, 0.6, 0.715, 0.745, PLY, "timber")
    p.b(-1.17, 1.17, -0.57, 0.57, 0.66, 0.715, white, "metal", sides="xXyYz")
    p.legs(1.14, 0.54, 0.70, white, 0.05)
    p.b(-1.1, 1.1, -0.006, 0.006, 0.745, 1.09, (0.50, 0.58, 0.55), "gloss", sides="yY")
    for x in (-1.09, 1.09):
        p.b(x - 0.012, x + 0.012, -0.02, 0.02, 0.745, 1.10, white, "metal", sides="xXyY")
    p.b(-1.12, 1.12, -0.10, 0.10, 1.10, 1.125, white, "gloss")
    p.quad((-1.10, 0.09, 1.099), (1.10, 0.09, 1.099), (1.10, -0.09, 1.099), (-1.10, -0.09, 1.099), (0.86, 0.80, 0.66), "lamp")


@piece(0.52, 0.52)
def oak_chair(p):
    """Bent wood with a round back."""
    for i in (-1, 1):
        p.tube((i * 0.20, 0.20, 0), (i * 0.19, 0.18, 0.63), 0.016, BEECH, "timber", 6)
        p.tube((i * 0.21, -0.22, 0), (i * 0.18, -0.20, 0.74), 0.016, BEECH, "timber", 6)
        p.tube((i * 0.19, 0.19, 0.63), (i * 0.22, -0.18, 0.66), 0.017, BEECH, "timber", 6)
    p.b(-0.22, 0.22, -0.20, 0.22, 0.42, 0.45, BEECH, "timber")
    p.b(-0.19, 0.19, -0.17, 0.19, 0.45, 0.47, ANY, "carpet", 1, sides="xXyYZ")
    ring = [(-0.22, -0.16, 0.70), (-0.15, -0.23, 0.74), (0.0, -0.26, 0.75), (0.15, -0.23, 0.74), (0.22, -0.16, 0.70)]
    for a, b in zip(ring[:-1], ring[1:]):
        p.tube(a, b, 0.024, BEECH, "timber", 6)


@piece(0.8, 0.8, 0.6)
def wing_chair(p):
    """A tall shell on one foot, for looking out of the window."""
    p.round(0, 0, 0, 0.02, 0.26, STEEL, "metal", sides=18)
    p.round(0, 0, 0.02, 0.36, 0.03, STEEL, "metal", sides=8, top=False)
    p.pad(-0.27, 0.27, -0.20, 0.33, 0.36, 0.47, 0.05, ANY, "carpet", 1)
    line = [(0.34, 0.40, 0.31, 0.0), (0.16, 0.38, 0.34, 0.02), (-0.10, 0.40, 0.35, 0.16), (-0.24, 0.52, 0.36, 0.30), (-0.30, 0.72, 0.37, 0.32), (-0.35, 0.95, 0.36, 0.30), (-0.39, 1.14, 0.30, 0.16), (-0.41, 1.22, 0.22, 0.05)]
    p.skin([[(w * s, y + wrap * abs(s) ** 2.2, z + (0.02 * s * s if k < 3 else 0)) for s in np.linspace(-1, 1, 9)] for k, (y, z, w, wrap) in enumerate(line)], 0.035, ANY, "carpet", 1)


@piece(2.2, 2.2, 0.42)
def ring_sofa(p):
    """A round seat about a white cone."""
    p.round(0, 0, 0.06, 0.40, 1.06, ANY, "gloss", 1, sides=32, r1=1.09, top=False)
    p.lathe(0, 0, [(1.09, 0.38), (1.095, 0.41), (1.07, 0.435), (1.0, 0.44), (0.46, 0.43)], ANY, "gloss", 32, 1)
    p.round(0, 0, 0, 0.06, 0.98, DARK, "metal", sides=32, top=False)
    p.round(0, 0, 0.42, 0.86, 0.48, (0.62, 0.61, 0.58), "gloss", sides=24, r1=0.30)


@piece(0.95, 0.42, 1.2)
def low_shelf(p):
    _low_shelf(p, 31)


@piece(0.90, 0.90, 1.0)
def pillar(p):
    """Round, stretched to the height of the room."""
    p.round(0, 0, 0, 1.0, 0.42, (0.62, 0.61, 0.585), "paint", sides=22, top=False)


# ---------------------------------------------------------------- small things, z 0 is what they lie on

@piece(0.30, 0.25)
def books(p):
    """Three books on one another."""
    z = 0.0
    for w, d, h, a, c in ((0.21, 0.29, 0.032, 8, (0.06, 0.12, 0.26)), (0.19, 0.26, 0.022, -14, (0.44, 0.36, 0.22)), (0.17, 0.23, 0.028, 20, (0.34, 0.06, 0.05))):
        _slab(p, 0, 0, z, z + 0.003, w, d, a, c)
        _slab(p, 0.003, 0, z + 0.003, z + h - 0.003, w - 0.008, d - 0.008, a, (0.60, 0.58, 0.50))
        _slab(p, 0, 0, z + h - 0.003, z + h, w, d, a, c)
        z += h


@piece(0.45, 0.32)
def papers(p):
    """Printed sheets, an open exercise book and a pen."""
    for x, y, a, k in ((-0.11, 0.02, 12, 3), (-0.08, 0.0, -4, 9)):
        c, s = np.cos(np.radians(a)), np.sin(np.radians(a))
        q = [(x + c * i * 0.105 - s * j * 0.145, y + s * i * 0.105 + c * j * 0.145, 0.0015 + 0.001 * (k > 5)) for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        p.show(*q, "paper", k)
    _slab(p, 0.09, -0.01, 0, 0.005, 0.21, 0.297, -9, (0.62, 0.62, 0.58), sides="xXyYZ")
    for k in range(9):
        a = np.radians(-9)
        o = np.array([0.09, -0.01]) + np.array([-np.sin(a), np.cos(a)]) * (0.105 - 0.024 * k)
        _slab(p, *o, 0.0050, 0.0056, 0.16 - 0.05 * (k % 4 == 3), 0.004, -9, (0.20, 0.21, 0.26), sides="Z")
    p.tube((0.02, -0.11, 0.009), (0.13, -0.06, 0.009), 0.004, (0.04, 0.10, 0.30), "gloss", 5)


@piece(0.12, 0.12)
def mug(p):
    p.round(0, 0, 0, 0.095, 0.038, ANY, "gloss", 1, sides=10, r1=0.041, top=False)
    p.round(0, 0, 0.078, 0.080, 0.038, (0.06, 0.03, 0.015), "gloss", sides=10)
    for a, b in (((0.040, 0, 0.075), (0.064, 0, 0.062)), ((0.064, 0, 0.062), (0.064, 0, 0.034)), ((0.064, 0, 0.034), (0.038, 0, 0.020))):
        p.tube(a, b, 0.005, ANY, "gloss", 4)


@piece(0.12, 0.12)
def drink(p):
    """Tea in a plastic cup with a straw, or what is left of it."""
    p.round(0, 0, 0, 0.115, 0.034, (0.34, 0.18, 0.08), "gloss", sides=10, r1=0.043, top=False)
    p.round(0, 0, 0.115, 0.155, 0.043, (0.52, 0.52, 0.49), "gloss", sides=10, r1=0.047)
    p.tube((0.005, 0, 0.15), (0.028, 0.01, 0.225), 0.005, ANY, "gloss", 5)


@piece(0.10, 0.10)
def bottle(p):
    p.round(0, 0, 0, 0.17, 0.034, ANY, "gloss", 1, sides=10)
    p.round(0, 0, 0.17, 0.20, 0.034, ANY, "gloss", 1, sides=10, r1=0.018, top=False)
    p.round(0, 0, 0.20, 0.235, 0.021, DARK, "gloss", sides=10)


@piece(0.36, 0.30)
def laptop(p):
    """Its user sits at -y."""
    p.pad(-0.165, 0.165, -0.12, 0.11, 0.004, 0.018, 0.004, GREY, "metal")
    p.lying(-0.145, 0.145, -0.03, 0.09, 0.0185, "keys", 0)
    p.b(-0.045, 0.045, -0.11, -0.045, 0.018, 0.0190, (0.19, 0.195, 0.20), "metal", sides="Z")
    p.slope(-0.165, 0.165, 0.11, 0.012, 0.18, 0.225, 0.008, GREY, "metal")
    p.show((-0.158, 0.1055, 0.022), (0.158, 0.1055, 0.022), (0.158, 0.1705, 0.220), (-0.158, 0.1705, 0.220), "screen", None, "screen")


@piece(0.16, 0.16)
def desk_lamp(p):
    p.round(0, 0, 0, 0.02, 0.075, DARK, "metal", sides=10)
    p.tube((0, 0, 0.02), (-0.03, -0.06, 0.24), 0.008, STEEL)
    p.tube((-0.03, -0.06, 0.24), (0.02, 0.10, 0.40), 0.008, STEEL)
    p.round(0.02, 0.13, 0.355, 0.42, 0.065, ANY, "gloss", 1, sides=10, r1=0.03)


@piece(0.10, 0.10)
def pens(p):
    p.round(0, 0, 0, 0.10, 0.036, ANY, "gloss", 1, sides=8, top=False)
    p.round(0, 0, 0.05, 0.051, 0.035, DARK, "rubber", sides=8)
    for k, c in enumerate(((0.05, 0.10, 0.35), (0.45, 0.05, 0.04), (0.50, 0.38, 0.06), (0.04, 0.04, 0.04))):
        a = 1.7 * k + 0.4
        p.tube((0.008 * np.cos(a), 0.008 * np.sin(a), 0.052), (0.034 * np.cos(a), 0.034 * np.sin(a), 0.155 + 0.01 * k), 0.004, c, "gloss", 4)


@piece(0.42, 0.32)
def tray(p):
    """A meal: rice box, soup, chopsticks, on a tray."""
    p.b(-0.20, 0.20, -0.14, 0.14, 0, 0.010, (0.33, 0.10, 0.05), "gloss")
    p.b(-0.17, 0.05, -0.10, 0.09, 0.010, 0.045, (0.56, 0.54, 0.49), "paint", sides="xXyYZ")
    for x0, x1, y0, y1, c in ((-0.16, -0.05, -0.09, 0.08, (0.66, 0.65, 0.60)), (-0.04, 0.04, 0.00, 0.08, (0.08, 0.20, 0.05)), (-0.04, 0.04, -0.09, -0.01, (0.30, 0.13, 0.04))):
        p.b(x0, x1, y0, y1, 0.045, 0.052, c, "carpet", sides="xXyYZ")
    p.round(0.12, 0.05, 0.010, 0.065, 0.040, (0.60, 0.60, 0.57), "gloss", sides=10, r1=0.058, top=False)
    p.round(0.12, 0.05, 0.052, 0.053, 0.054, (0.45, 0.33, 0.14), "gloss", sides=10)
    for y in (-0.105, -0.115):
        p.tube((0.06, y, 0.014), (0.195, y - 0.004, 0.014), 0.003, PLY, "timber", 4)


@piece(0.36, 0.26)
def bag(p):
    """A rucksack that stands on the floor or a chair, its straps at -y."""
    p.pad(-0.155, 0.155, -0.08, 0.09, 0.005, 0.43, 0.055, ANY, "carpet", 1)
    p.pad(-0.115, 0.115, 0.07, 0.14, 0.03, 0.23, 0.030, ANY, "carpet", 1)
    p.wire([(-0.13, 0.075, 0.30), (0.0, 0.094, 0.335), (0.13, 0.075, 0.30)], 0.004, DARK, "rubber", 4)
    p.wire([(-0.09, 0.143, 0.19), (0.09, 0.143, 0.19)], 0.003, DARK, "rubber", 4)
    p.wire([(-0.035, -0.02, 0.42), (-0.02, -0.02, 0.465), (0.02, -0.02, 0.465), (0.035, -0.02, 0.42)], 0.008, DARK, "rubber", 5)
    for x in (-0.08, 0.08):
        p.wire([(x, -0.085, 0.38), (x * 1.2, -0.125, 0.30), (x * 1.4, -0.125, 0.18), (x * 1.6, -0.085, 0.05)], 0.013, DARK, "carpet", 5)


@piece(0.50, 0.34)
def jacket(p):
    """Hangs over the back of a chair that stands on the origin."""
    rows = [(-0.335, 0.34, 1.0), (-0.345, 0.55, 0.98), (-0.335, 0.76, 1.0), (-0.315, 0.87, 0.92), (-0.275, 0.895, 0.80), (-0.232, 0.86, 0.86), (-0.205, 0.66, 0.94), (-0.195, 0.47, 0.96)]
    wave = lambda s, k: 0.012 * np.sin(s * 7 + k * 0.9) * min(1, abs(k - 4) / 2)
    p.skin([[(0.245 * w * s, y + wave(s, k), z) for s in np.linspace(1, -1, 9)] for k, (y, z, w) in enumerate(rows)], 0.010, ANY, "carpet", 1)
    for x, s in ((-0.255, -1), (0.255, 1)):
        p.wire([(x * 0.93, -0.27, 0.85), (x * 1.06, -0.29, 0.62), (x * 1.0, -0.27, 0.36)], 0.045, ANY, "carpet", 7, 1)


@piece(0.28, 0.28)
def basket(p):
    """Waste paper."""
    p.round(0, 0, 0, 0.30, 0.10, (0.10, 0.105, 0.11), "paint", sides=12, r1=0.13, top=False)
    ring = np.linspace(0, 2 * np.pi, 12, endpoint=False)
    low, high = np.c_[0.096 * np.cos(ring), 0.096 * np.sin(ring), np.full(12, 0.01)], np.c_[0.126 * np.cos(ring), 0.126 * np.sin(ring), np.full(12, 0.30)]
    i, j = np.arange(12), (np.arange(12) + 1) % 12
    p.add(np.concatenate([low, high]), np.concatenate([np.c_[i, j + 12, j], np.c_[i, i + 12, j + 12]]), (0.05, 0.052, 0.055), "paint", 0.0)
    turn = np.random.default_rng(21)
    for k in range(5):
        x, y = turn.uniform(-0.05, 0.05, 2)
        _slab(p, x, y, 0.12 + 0.02 * k, 0.15 + 0.022 * k, 0.09, 0.08, turn.uniform(0, 90), (0.60, 0.60, 0.57))


@piece(0.42, 0.42)
def umbrellas(p):
    """A stand with forgotten umbrellas."""
    for z in (0.10, 0.48):
        for x0, x1, y0, y1 in ((-0.18, 0.18, -0.18, -0.165), (-0.18, 0.18, 0.165, 0.18), (-0.18, -0.165, -0.165, 0.165), (0.165, 0.18, -0.165, 0.165)):
            p.b(x0, x1, y0, y1, z, z + 0.02, STEEL, "metal")
    p.legs(0.172, 0.172, 0.50, STEEL, 0.016)
    p.b(-0.18, 0.18, -0.18, 0.18, 0.015, 0.03, DARK, "rubber", sides="xXyYZ")
    for x, y, lean, c in ((-0.09, -0.08, 0.06, (0.03, 0.035, 0.05)), (0.08, 0.05, -0.05, (0.05, 0.10, 0.28)), (-0.02, 0.09, 0.02, (0.30, 0.05, 0.05)), (0.10, -0.10, 0.03, (0.45, 0.47, 0.48))):
        p.tube((x, y, 0.05), (x + lean * 0.8, y + lean * 0.4, 0.66), 0.030, c, "carpet", 7)
        p.tube((x + lean * 0.8, y + lean * 0.4, 0.66), (x + lean, y + lean * 0.5, 0.84), 0.011, DARK, "rubber", 5)


@piece(0.40, 0.32)
def carton(p):
    """A cardboard box with a strip of tape."""
    p.pad(-0.20, 0.20, -0.16, 0.16, 0, 0.27, 0.004, (0.36, 0.24, 0.13), "paint")
    p.b(-0.202, 0.202, -0.025, 0.025, 0.12, 0.271, (0.46, 0.36, 0.22), "gloss", sides="xXZ")
    p.front(-0.13, 0.03, 0.161, 0.10, 0.18, "label", 3)


@piece(0.22, 0.10)
def tissue(p):
    p.b(-0.11, 0.11, -0.055, 0.055, 0, 0.075, ANY, "paint", 1)
    p.slope(-0.035, 0.035, -0.012, 0.075, 0.016, 0.125, 0.004, (0.66, 0.66, 0.64), "paint")


# ---------------------------------------------------------------- cupboards

@piece(0.9, 0.35, 1.95)
def bookcase(p):
    _bookcase(p, 1)


@piece(0.95, 0.56, 2.1)
def stack(p):
    _stack(p, 2)


@piece(0.95, 0.4, 1.4)
def magazines(p):
    _magazines(p, 4)


# ---------------------------------------------------------------- dormitories and houses

@piece(2.05, 1.0, 2.2)
def loft_bed(p):
    _loft(p, False, ASH)


@piece(1.05, 2.05, 0.55)
def bed(p):
    """Single bed, head at -y."""
    p.b(-0.50, 0.50, -1.00, 1.00, 0.16, 0.30, ASH, "timber")
    for x in (-0.50, 0.50):
        for y, z in ((-1.0, 0.92), (1.0, 0.40)):
            p.b(x - 0.028, x + 0.028, y - 0.028, y + 0.028, 0, z, IVORY, "gloss", sides="xXyYZ")
    p.pad(-0.50, 0.50, -0.98, 1.0, 0.30, 0.50, 0.05, (0.60, 0.60, 0.58), "carpet")
    _blanket(p, 0.54, -0.45, 1.03, 0.52, 0.30)
    p.pad(-0.32, 0.32, -0.94, -0.54, 0.49, 0.61, 0.055, (0.64, 0.64, 0.62), "carpet")
    p.b(-0.50, 0.50, -1.012, -0.988, 0.30, 0.88, ASH, "timber")


@piece(1.6, 2.05, 0.55)
def double_bed(p):
    p.b(-0.78, 0.78, -1.0, 1.0, 0.05, 0.30, WALNUT, "timber")
    p.pad(-0.78, 0.78, -0.98, 1.0, 0.30, 0.52, 0.06, (0.62, 0.62, 0.60), "carpet")
    _blanket(p, 0.82, -0.40, 1.03, 0.545, 0.28)
    for x in (-0.38, 0.38):
        p.pad(x - 0.32, x + 0.32, -0.92, -0.50, 0.51, 0.66, 0.065, (0.66, 0.66, 0.64), "carpet")
    p.pad(-0.80, 0.80, -1.02, -0.97, 0.05, 1.05, 0.02, WALNUT, "timber")


@piece(0.45, 0.42, 0.5)
def bedside(p):
    p.b(-0.22, 0.22, -0.20, 0.20, 0, 0.48, WALNUT, "timber")
    p.b(-0.20, 0.20, 0.20, 0.21, 0.26, 0.44, OAK, "timber", sides="xXYzZ")
    p.round(0, 0, 0.48, 0.70, 0.02, STEEL, "metal", sides=6, top=False)
    p.round(0, 0, 0.66, 0.88, 0.13, (0.75, 0.66, 0.48), "lamp", sides=10, r1=0.09)


@piece(1.2, 0.6, 2.0)
def wardrobe(p):
    _wardrobe(p, ASH)


@piece(1.4, 0.4, 0.5)
def television(p):
    p.pad(-0.7, 0.7, -0.20, 0.20, 0.06, 0.42, 0.008, WALNUT, "timber")
    p.legs(0.62, 0.14, 0.06, DARK, 0.04)
    p.b(-0.004, 0.004, 0.20, 0.203, 0.08, 0.40, DARK, "rubber", sides="Y")
    p.pad(-0.56, 0.56, -0.03, 0.02, 0.49, 1.15, 0.008, DARK, "gloss")
    p.front(-0.545, 0.545, 0.0208, 0.515, 1.13, "screen", how="screen")
    p.b(-0.15, 0.15, -0.08, 0.08, 0.42, 0.432, DARK, "metal")
    p.b(-0.03, 0.03, -0.03, 0.0, 0.42, 0.52, DARK, "metal", sides="xXyY")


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
        p.b(x - 0.255, x + 0.255, 0.27, 0.285, 0.10, 0.80, ANY, "gloss", 1, sides="xXYzZ")
    p.b(-0.95, -0.35, -0.22, 0.22, 0.881, 0.884, DARK, "gloss", sides="Z")
    p.b(0.30, 0.80, -0.20, 0.20, 0.881, 0.884, (0.16, 0.165, 0.17), "metal", sides="Z")
    p.tube((0.55, -0.26, 0.88), (0.55, -0.26, 1.14), 0.012, STEEL)
    p.tube((0.55, -0.26, 1.14), (0.55, -0.08, 1.10), 0.011, STEEL)
    p.b(-1.1, 1.1, -0.31, 0.02, 1.45, 2.10, ANY, "gloss", 1)
    for k in range(1, 4):
        p.b(-1.1 + 0.55 * k - 0.004, -1.1 + 0.55 * k + 0.004, 0.02, 0.024, 1.47, 2.08, GREY, "rubber", sides="Y")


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
    _cell(p, 0.72, True)
    p.b(-0.19, 0.19, -0.70, -0.52, 0.38, 0.76, CHINA, "gloss")
    p.round(0, -0.32, 0, 0.36, 0.12, CHINA, "gloss", sides=10, r1=0.18)
    p.round(0, -0.32, 0.36, 0.40, 0.20, CHINA, "gloss", sides=12)
    p.b(-0.17, 0.17, -0.55, -0.32, 0.30, 0.40, CHINA, "gloss")
    p.round(-0.32, -0.50, 0, 0.27, 0.09, (0.05, 0.12, 0.28), "gloss", sides=10, r1=0.115, top=False)
    p.round(-0.32, -0.50, 0.20, 0.205, 0.10, (0.55, 0.55, 0.52), "paint", sides=10)


@piece(0.95, 1.45, 2.0)
def cubicle_shut(p):
    _cell(p, 0.72, False)


@piece(0.5, 0.4, 0.9)
def urinal(p):
    p.b(-0.18, 0.18, -0.20, 0.02, 0.45, 1.05, CHINA, "gloss")
    p.round(0, 0.02, 0.42, 0.62, 0.10, CHINA, "gloss", sides=8, r1=0.17)
    p.b(-0.25, -0.235, -0.20, 0.22, 0.50, 1.25, ANY, "gloss", 1)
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


def _shower(p, board: str = "gloss") -> None:
    """A stall with a hose on the wall, a rack for soap and a rail for clothes; its door stands open."""
    _cell(p, 0.55, True, 0.5, board)
    p.tube((0, -0.53, 1.0), (0, -0.53, 2.0), 0.011, STEEL)
    p.tube((0, -0.52, 1.92), (0, -0.44, 1.86), 0.038, STEEL, sides=8)
    p.b(-0.08, 0.08, -0.55, -0.49, 0.98, 1.05, STEEL, "metal")
    p.wire([(0.03, -0.50, 0.98), (0.12, -0.49, 0.62), (0.16, -0.49, 0.80), (0.05, -0.50, 1.50), (0.01, -0.47, 1.84)], 0.008, (0.60, 0.60, 0.58), "gloss")
    for y in (-0.52, -0.46, -0.40):
        p.tube((0.18, y, 1.25), (0.47, y, 1.25), 0.005, STEEL)
    p.round(0.26, -0.47, 1.255, 1.44, 0.03, (0.10, 0.32, 0.42), "gloss", sides=8)
    p.round(0.36, -0.46, 1.255, 1.40, 0.028, (0.50, 0.30, 0.36), "gloss", sides=8)
    for y in (-0.30, -0.22, -0.14):
        p.tube((0.47, y, 1.78), (-0.47, y, 1.78), 0.007, STEEL)


@piece(1.0, 1.1, 2.0)
def shower(p):
    _shower(p)


@piece(1.0, 1.1, 2.0)
def shower_shut(p):
    _cell(p, 0.55, False, 0.5)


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


FOOD = [((0.07, 0.20, 0.03), (0.16, 0.30, 0.07)), ((0.24, 0.085, 0.03), (0.36, 0.17, 0.06)), ((0.55, 0.40, 0.10), (0.62, 0.52, 0.22)), ((0.40, 0.07, 0.02), (0.58, 0.28, 0.08)), ((0.52, 0.48, 0.38), (0.60, 0.57, 0.48)),
        ((0.12, 0.055, 0.03), (0.22, 0.11, 0.05)), ((0.08, 0.17, 0.04), (0.48, 0.20, 0.03)), ((0.42, 0.33, 0.20), (0.08, 0.20, 0.05))]  # greens, meat, eggs, tomatoes, rice, soy, carrots, tofu


def heap(p, x, y, wide, deep, z, colours, turn) -> None:
    """Something cooked in a tray: chopped, higher in the middle, no two pieces of one colour."""
    nx, ny = 12, 8
    u, v = np.meshgrid(np.linspace(-1, 1, nx + 1), np.linspace(-1, 1, ny + 1), indexing="ij")
    rise = 0.004 + 0.045 * (1 - u ** 4) * (1 - v ** 4) * turn.uniform(0.45, 1.0, u.shape)
    q = np.stack([x + (u + turn.uniform(-0.03, 0.03, u.shape) * (abs(u) < 1)) * wide / 2, y + (v + turn.uniform(-0.05, 0.05, v.shape) * (abs(v) < 1)) * deep / 2, z + rise], -1)
    low, high = (np.array(c) for c in colours)
    for i in range(nx):
        for j in range(ny):
            c = (low + (high - low) * turn.random()) * turn.uniform(0.75, 1.25)
            p.quad(q[i, j], q[i + 1, j], q[i + 1, j + 1], q[i, j + 1], tuple(np.clip(c, 0, 0.8)), "gloss")


@piece(2.0, 1.0, 1.35)
def food_counter(p):
    """Counter with warm trays behind a pane; the guests stand at +y."""
    p.b(-1.0, 1.0, -0.45, 0.40, 0, 0.85, ANY, "gloss", 1, sides="xXyY")
    p.b(-1.0, 1.0, -0.47, 0.45, 0.85, 0.89, STEEL, "metal")
    turn = np.random.default_rng(9)
    for x in (-0.72, -0.24, 0.24, 0.72):
        for y in (-0.22, 0.10):
            p.b(x - 0.21, x + 0.21, y - 0.14, y + 0.14, 0.89, 0.90, (0.30, 0.31, 0.32), "metal", sides="Z")
            heap(p, x, y, 0.38, 0.24, 0.90, FOOD[turn.integers(len(FOOD))], turn)
    clear(p, -1.0, 1.0, 0.40, 0.91, 0.24, 1.36)
    p.b(-1.0, 1.0, -0.25, 0.24, 1.36, 1.39, STEEL, "metal")
    for x in (-0.98, 0.98):
        p.b(x - 0.015, x + 0.015, -0.22, -0.19, 0.89, 1.36, STEEL, "metal")


@piece(1.0, 0.8, 1.6)
def gondola(p):
    """Shop shelf with goods on both sides, bays along x."""
    p.b(-0.5, 0.5, -0.02, 0.02, 0, 1.55, (0.50, 0.50, 0.48), "metal")
    turn = np.random.default_rng(10)
    for s in (-1, 1):
        for z, deep in ((0.12, 0.38), (0.50, 0.32), (0.85, 0.30), (1.20, 0.28)):
            y0, y1 = sorted((s * 0.02, s * deep))
            p.b(-0.5, 0.5, y0, y1, z - 0.02, z, (0.55, 0.55, 0.53), "metal")
            k, left, y = int(turn.integers(4)), turn.uniform(0, 0.14), s * (deep - 0.03)
            (p.front if s > 0 else p.rear)(-0.49, 0.49, y, z - 0.028, z + 0.292, "goods", k, "gloss", (left, left + 0.86, 0, 1))
            a, b = sorted((s * 0.02, y))
            p.quad((-0.49, a, z + 0.17), (0.49, a, z + 0.17), (0.49, b, z + 0.17), (-0.49, b, z + 0.17), (0.20, 0.17, 0.12), "gloss")


@piece(1.25, 0.8, 2.0)
def cooler(p):
    """Glass-fronted refrigerator with drinks."""
    white = (0.55, 0.56, 0.56)
    p.b(-0.625, 0.625, -0.40, 0.34, 0, 0.18, white, "metal", sides="xXy")
    p.b(-0.625, -0.60, -0.40, 0.34, 0.18, 1.80, white, "metal", sides="xXyY")
    p.b(0.60, 0.625, -0.40, 0.34, 0.18, 1.80, white, "metal", sides="xXyY")
    p.b(-0.625, 0.625, -0.40, 0.34, 1.80, 2.0, white, "metal", sides="xXyzZ")
    p.b(-0.625, 0.625, 0.30, 0.40, 0, 0.18, DARK, "metal")
    p.b(-0.625, 0.625, 0.30, 0.40, 1.80, 2.0, (0.60, 0.62, 0.62), "lamp")
    p.b(-0.60, 0.60, -0.38, -0.34, 0.18, 1.80, (0.60, 0.62, 0.62), "lamp", sides="Y")
    turn = np.random.default_rng(11)
    for z in (0.20, 0.60, 1.0, 1.40):
        p.b(-0.60, 0.60, -0.34, 0.28, z - 0.02, z, STEEL, "metal")
        for y in (0.24, 0.10):
            left = turn.uniform(0, 0.02)
            p.front(-0.60, 0.02, y, z, z + 0.36, "goods", 0, "screen", (left, left + 0.50, 0.0, 0.88))
            p.front(0.0, 0.60, y, z, z + 0.36, "goods", 0, "screen", (0.02, 0.50, 0.0, 0.88))
    for x in (-0.60, 0.0, 0.60):
        p.b(x - 0.02, x + 0.02, 0.34, 0.38, 0.18, 1.80, STEEL, "metal")
    for x in (-0.05, 0.05):
        p.b(x - 0.008, x + 0.008, 0.38, 0.41, 0.75, 1.25, DARK, "metal")


@piece(1.0, 0.8, 1.85)
def vending(p):
    p.pad(-0.5, 0.5, -0.40, 0.36, 0.02, 1.85, 0.015, ANY, "gloss", 1)
    p.quad((0.44, 0.362, 0.80), (-0.30, 0.362, 0.80), (-0.30, 0.362, 1.72), (0.44, 0.362, 1.72), (0.50, 0.55, 0.58), "lamp")
    for k, z in enumerate((0.85, 1.15, 1.45)):
        p.front(-0.29, 0.43, 0.366, z, z + 0.25, "goods", 0, "screen", ((0.0, 0.42), (0.06, 0.48), (0.14, 0.56))[k] + (0.12, 0.86))
        p.b(-0.30, 0.44, 0.366, 0.385, z - 0.055, z - 0.005, (0.30, 0.31, 0.32), "metal", sides="YzZ")
        for x in np.arange(-0.24, 0.42, 0.082):
            p.b(x - 0.020, x + 0.020, 0.385, 0.390, z - 0.043, z - 0.024, (0.10, 0.45, 0.62), "lamp", sides="YzZ")
    for x0, x1, z0, z1 in ((-0.335, -0.30, 0.765, 1.755), (0.44, 0.475, 0.765, 1.755), (-0.30, 0.44, 1.72, 1.755), (-0.30, 0.44, 0.765, 0.80)):
        p.b(x0, x1, 0.36, 0.392, z0, z1, (0.055, 0.057, 0.06), "gloss", sides="xXYzZ")
    p.quad((0.35, 0.361, 0.25), (-0.35, 0.361, 0.25), (-0.35, 0.361, 0.48), (0.35, 0.361, 0.48), (0.012, 0.012, 0.013), "rubber")
    p.slope(-0.35, 0.35, 0.385, 0.30, 0.363, 0.48, 0.006, (0.09, 0.095, 0.10), "gloss")
    p.b(-0.46, -0.355, 0.36, 0.372, 0.86, 1.42, (0.07, 0.072, 0.076), "gloss", sides="xXYzZ")
    p.quad((-0.375, 0.3725, 1.30), (-0.44, 0.3725, 1.30), (-0.44, 0.3725, 1.36), (-0.375, 0.3725, 1.36), (0.10, 0.42, 0.20), "lamp")
    p.b(-0.42, -0.395, 0.372, 0.376, 1.17, 1.24, STEEL, "metal", sides="xXYzZ")
    p.b(-0.445, -0.37, 0.372, 0.378, 1.02, 1.06, STEEL, "metal", sides="xXYzZ")
    for x in (-0.44, 0.44):
        p.b(x - 0.04, x + 0.04, -0.36, 0.32, 0, 0.03, DARK, "rubber")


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
    p.slope(-0.33, 0.33, 0.11, 0.80, 0.02, 1.34, 0.02, (0.62, 0.61, 0.57), "paint")
    p.show((0.32, 0.1312, 0.8042), (-0.32, 0.1312, 0.8042), (-0.32, 0.0412, 1.3402), (0.32, 0.0412, 1.3402), "art")
    p.b(-0.33, 0.33, 0.09, 0.15, 0.77, 0.80, OAK, "timber")


@piece(1.3, 0.05)
def picture(p):
    """A framed sheet for exhibitions."""
    for x0, x1, z0, z1 in ((-0.65, 0.65, 1.02, 1.045), (-0.65, 0.65, 2.035, 2.06), (-0.65, -0.625, 1.045, 2.035), (0.625, 0.65, 1.045, 2.035)):
        p.b(x0, x1, -0.03, 0.02, z0, z1, DARK, "timber")
    p.front(-0.51, 0.51, -0.004, 1.132, 1.948, "art")
    p.ring(-0.625, 0.625, 1.045, 2.035, 0.125, 0.095, 0.0, (0.64, 0.63, 0.60))
    p.b(-0.95, -0.83, -0.03, -0.022, 1.30, 1.38, (0.66, 0.66, 0.64), "paint", sides="xXYzZ")


# ---------------------------------------------------------------- corridors, vehicles and fittings

@piece(0.5, 0.5, 0.9)
def plant(p):
    p.lathe(0, 0, [(0.13, 0), (0.15, 0.02), (0.195, 0.34), (0.205, 0.38), (0.18, 0.38), (0.17, 0.33)], (0.34, 0.32, 0.29), "paint", 14)
    p.round(0, 0, 0.33, 0.335, 0.175, (0.045, 0.03, 0.02), "carpet", sides=12)
    turn = np.random.default_rng(13)
    for k in range(15):
        a = k * 2.4 + turn.uniform(-0.3, 0.3)
        rise, reach, wide = turn.uniform(0.45, 1.0), turn.uniform(0.18, 0.42), turn.uniform(0.045, 0.075)
        out, side = np.array([np.cos(a), np.sin(a), 0]), np.array([-np.sin(a), np.cos(a), 0])
        c = (0.022 + 0.03 * turn.random(), 0.085 + 0.08 * turn.random(), 0.018)
        rows = []
        for t in np.linspace(0, 1, 6):
            middle = np.array([0, 0, 0.34]) + out * reach * t ** 1.5 + np.array([0, 0, rise * (t - 0.32 * t ** 4)])
            w = wide * np.sin(np.pi * min(0.08 + 0.92 * t, 0.985)) ** 0.7 if t > 0.25 else 0.007
            rows.append([middle + side * w * s + np.array([0, 0, 0.35 * w * abs(s)]) for s in (-1, 0, 1)])
        p.skin(rows, 0.0015, c, "gloss")


@piece(0.9, 0.4, 0.8)
def bins(p):
    """Three for what is sorted, as in every corridor."""
    for x, c in ((-0.3, (0.05, 0.15, 0.30)), (0.0, (0.06, 0.22, 0.10)), (0.3, (0.24, 0.245, 0.25))):
        p.pad(x - 0.135, x + 0.135, -0.18, 0.18, 0, 0.68, 0.02, c, "gloss")
        p.pad(x - 0.142, x + 0.142, -0.19, 0.19, 0.66, 0.76, 0.03, (0.08, 0.08, 0.085), "gloss")
        p.b(x - 0.08, x + 0.08, 0.189, 0.193, 0.69, 0.74, (0.015, 0.015, 0.016), "rubber", sides="Y")
        p.b(x - 0.07, x + 0.07, 0.18, 0.183, 0.40, 0.52, (0.62, 0.62, 0.60), "paint", sides="Y")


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
    p.b(0.80, 0.90, -0.02, 0.01, 1.0, 1.25, (0.33, 0.335, 0.34), "metal")
    for z in (1.08, 1.17):
        p.round(0.85, 0.015, z - 0.012, z + 0.012, 0.012, (0.85, 0.50, 0.12), "lamp", sides=6)
    p.quad((0.16, 0.032, 2.19), (-0.16, 0.032, 2.19), (-0.16, 0.032, 2.29), (0.16, 0.032, 2.29), (0.40, 0.08, 0.03), "lamp")


@piece(1.8, 2.0)
def lift_cabin(p):
    """What hangs in the cabin behind the doors: rails, the buttons and a display."""
    for x in (-0.84, 0.84):
        p.b(x - 0.015, x + 0.015, -1.80, -0.40, 0.88, 0.92, STEEL, "metal")
    p.b(-0.80, 0.80, -1.875, -1.845, 0.88, 0.92, STEEL, "metal")
    for z in (0.10, 1.75):  # joints of the back wall
        p.quad((-0.9, -1.912, z), (0.9, -1.912, z), (0.9, -1.912, z + 0.012), (-0.9, -1.912, z + 0.012), (0.05, 0.05, 0.05), "metal")
    p.b(0.62, 0.84, -0.20, -0.166, 0.85, 1.55, (0.16, 0.165, 0.17), "metal")
    face = lambda x, z, w, h, c, m: p.quad((x - w, -0.2015, z - h), (x + w, -0.2015, z - h), (x + w, -0.2015, z + h), (x - w, -0.2015, z + h), c, m)
    face(0.73, 1.46, 0.07, 0.045, (0.30, 0.05, 0.02), "lamp")
    for k in range(12):
        face(0.69 + 0.08 * (k % 2), 0.93 + 0.075 * (k // 2), 0.022, 0.022, (0.42, 0.40, 0.33), "lamp" if k in (4, 9) else "gloss")


@piece(1.0, 0.04)
def leaf_lift(p):
    p.b(0, 1, -0.015, 0.015, 0, 1, STEEL, "metal")


@piece(0.32, 1.24)
def panel_lamp(p):
    """Ceiling light with a silver louvre, long along y. z 0 is the ceiling."""
    white, silver = (0.60, 0.60, 0.59), (0.50, 0.51, 0.52)
    for x0, x1, y0, y1 in ((-0.155, -0.135, -0.62, 0.62), (0.135, 0.155, -0.62, 0.62), (-0.135, 0.135, -0.62, -0.60), (-0.135, 0.135, 0.60, 0.62)):
        p.b(x0, x1, y0, y1, -0.045, 0.0, white, "paint", sides="xXyYz")
    p.quad((-0.135, 0.60, -0.004), (0.135, 0.60, -0.004), (0.135, -0.60, -0.004), (-0.135, -0.60, -0.004), (0.40, 0.41, 0.40), "lamp")
    for x in (-0.068, 0.068):
        p.tube((x, -0.59, -0.022), (x, 0.59, -0.022), 0.013, (0.95, 0.97, 0.94), "lamp", 6)
    p.b(-0.007, 0.007, -0.60, 0.60, -0.045, -0.004, silver, "metal", sides="xXz")
    for y in np.linspace(-0.5, 0.5, 9):
        p.b(-0.135, 0.135, y - 0.004, y + 0.004, -0.045, -0.015, silver, "metal", sides="yYz")


@piece(0.6, 0.6)
def flat_lamp(p):
    """A sheet of light in the place of one tile of the ceiling."""
    for x0, x1, y0, y1 in ((-0.30, -0.285, -0.30, 0.30), (0.285, 0.30, -0.30, 0.30), (-0.285, 0.285, -0.30, -0.285), (-0.285, 0.285, 0.285, 0.30)):
        p.b(x0, x1, y0, y1, -0.012, 0.0, (0.62, 0.62, 0.61), "paint", sides="xXyYz")
    p.quad((-0.285, 0.285, -0.008), (0.285, 0.285, -0.008), (0.285, -0.285, -0.008), (-0.285, -0.285, -0.008), (0.80, 0.82, 0.80), "lamp")


@piece(0.20, 1.24)
def batten_lamp(p):
    """Two bare tubes on a white body, as they hang under every painted ceiling."""
    white = (0.62, 0.62, 0.61)
    p.skin([[(x, y, z) for x, z in ((-0.095, -0.012), (-0.045, -0.055), (0.045, -0.055), (0.095, -0.012))] for y in (-0.61, 0.61)], 0.0, white, "paint")
    p.b(-0.095, 0.095, -0.62, -0.61, -0.075, 0.0, white, "paint"), p.b(-0.095, 0.095, 0.61, 0.62, -0.075, 0.0, white, "paint")
    p.b(-0.095, 0.095, -0.61, 0.61, -0.012, 0.0, white, "paint", sides="xX")
    for x in (-0.074, 0.074):
        p.tube((x, -0.59, -0.055), (x, 0.59, -0.055), 0.013, (0.95, 0.97, 0.94), "lamp", 8)
        for y in (-0.60, 0.60):
            p.b(x - 0.012, x + 0.012, y - 0.012, y + 0.012, -0.072, -0.03, white, "paint")


@piece(0.5, 0.5)
def dome_lamp(p):
    """A round lamp of milky plastic with a ring of wood, as in every living room."""
    p.lathe(0, 0, [(0.235, -0.05), (0.25, -0.045), (0.25, 0.0)], (0.42, 0.26, 0.13), "timber", 26)
    p.lathe(0, 0, [(0.0, -0.12), (0.09, -0.115), (0.17, -0.10), (0.22, -0.075), (0.235, -0.045)], (0.86, 0.80, 0.68), "lamp", 26)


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
    p.pad(-0.45, 0.45, -0.12, 0.09, 2.2, 2.49, 0.03, (0.62, 0.62, 0.60), "gloss")
    p.slope(-0.41, 0.41, 0.03, 2.205, 0.092, 2.245, 0.004, (0.12, 0.12, 0.125), "rubber")
    p.quad((0.38, 0.0905, 2.30), (0.30, 0.0905, 2.30), (0.30, 0.0905, 2.325), (0.38, 0.0905, 2.325), (0.10, 0.40, 0.25), "lamp")
    p.wire([(0.40, -0.09, 2.20), (0.40, -0.09, 2.05), (0.47, -0.09, 2.0)], 0.016, (0.58, 0.58, 0.55), "rubber", 6)


@piece(1.1, 1.1)
def fan(p):
    """The round box with a grille that sweeps, under the ceiling of every old classroom. z 0 is the ceiling."""
    p.round(0, 0, -0.10, 0, 0.09, (0.52, 0.52, 0.50), "gloss", sides=12, r1=0.10)
    p.round(0, 0, -0.30, -0.10, 0.018, GREY, "metal", sides=6, top=False)
    p.lathe(0, 0, [(0.02, -0.50), (0.12, -0.50), (0.235, -0.46), (0.25, -0.40), (0.235, -0.34), (0.12, -0.30), (0.02, -0.29)], (0.012, 0.012, 0.013), "rubber", 20)
    for r, z in ((0.245, -0.455), (0.258, -0.40), (0.245, -0.345), (0.13, -0.505)):
        a = np.linspace(0, 2 * np.pi, 21)
        p.wire([(r * np.cos(t), r * np.sin(t), z) for t in a], 0.006, (0.52, 0.52, 0.50), "metal", 4)
    for a in np.arange(12) * np.pi / 6:
        c, s = np.cos(a), np.sin(a)
        p.wire([(r * c, r * s, z) for r, z in ((0.05, -0.508), (0.13, -0.507), (0.245, -0.462), (0.262, -0.40), (0.245, -0.338))], 0.0035, (0.52, 0.52, 0.50), "metal", 3)
    for k, a in enumerate(np.arange(3) * 2 * np.pi / 3):
        u, v = np.array([np.cos(a), np.sin(a)]), np.array([-np.sin(a), np.cos(a)]) * 0.06
        for s in (1, -1):
            p.quad(*[(*(u * r + v * w), -0.497 + 0.02 * (w > 0)) for r, w in ((0.04, -1), (0.21, -1), (0.21, 1), (0.04, 1))][::s], (0.16, 0.26, 0.30), "gloss")


@piece(0.45, 0.45, 1.0)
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


@piece(0.48, 0.52)
def slat_chair(p):
    """The school chair of old lecture rooms: painted slats on a steel frame."""
    for i in (-1, 1):
        p.wire([(i * 0.18, 0.19, 0), (i * 0.18, 0.18, 0.42), (i * 0.18, -0.19, 0.42), (i * 0.19, -0.23, 0.80)], 0.012, GREY, sides=6)
        p.tube((i * 0.18, -0.17, 0.42), (i * 0.19, -0.24, 0), 0.012, GREY, sides=6)
    for y in (-0.15, -0.06, 0.03, 0.12, 0.20):
        p.pad(-0.205, 0.205, y - 0.037, y + 0.037, 0.43, 0.448, 0.006, ANY, "timber", 1)
    for z in (0.58, 0.68, 0.78):
        y = -0.205 - (z - 0.44) * 0.085
        p.pad(-0.205, 0.205, y - 0.004, y + 0.014, z - 0.035, z + 0.035, 0.006, ANY, "timber", 1)


@piece(0.96, 0.34)
def computer_two(p):
    """Two screens, one of them on its side, as people have them who sit there all day."""
    computer(p)
    p.b(0.325, 0.385, 0.06, 0.09, 0.01, 0.20, DARK, "metal", sides="xXyY")
    p.b(0.27, 0.45, 0.0, 0.14, 0, 0.012, DARK, "metal", sides="xXyYZ")
    p.pad(0.29, 0.61, 0.035, 0.07, 0.09, 0.56, 0.008, DARK, "gloss")
    p.show((0.302, 0.0335, 0.10), (0.598, 0.0335, 0.10), (0.598, 0.0335, 0.55), (0.302, 0.0335, 0.55), "screen", None, "screen", (0.0, 0.40, 0.0, 1.0))


@piece(3.6, 0.12)
def written_board(p):
    p.b(-1.8, 1.8, -0.06, -0.02, 0.92, 2.12, STEEL, "metal")
    p.front(-1.76, 1.76, -0.018, 0.96, 2.08, "board", how="gloss")
    _tray(p)


@piece(1.8, 0.12)
def small_board(p):
    """A whiteboard for few people, with what they left on it."""
    p.b(-0.9, 0.9, -0.06, -0.02, 0.92, 2.02, STEEL, "metal")
    p.front(-0.87, 0.87, -0.018, 0.95, 1.99, "board", how="gloss", part=(0.0, 0.5, 0.0, 1.0))
    _tray(p, 0.6)


@piece(3.6, 0.12)
def chalked_board(p):
    p.b(-1.8, 1.8, -0.06, -0.02, 0.92, 2.12, OAK, "timber")
    p.front(-1.75, 1.75, -0.018, 0.97, 2.07, "chalk")
    _ledge(p)


@piece(2.6, 0.12)
def lit_canvas(p):
    """The same while somebody shows something on it."""
    canvas(p)
    p.front(-1.18, 1.18, 0.003, 1.12, 2.42, "screen", how="screen")


@piece(0.95, 0.42, 1.2)
def low_shelf_b(p):
    _low_shelf(p, 57)


@piece(0.9, 0.35, 1.95)
def bookcase_b(p):
    _bookcase(p, 14)


@piece(0.9, 0.35, 1.95)
def bookcase_c(p):
    _bookcase(p, 25)


@piece(0.95, 0.56, 2.1)
def stack_b(p):
    _stack(p, 5)


@piece(0.95, 0.56, 2.1)
def stack_c(p):
    _stack(p, 9)


@piece(0.04, 0.58)
def stack_end(p):
    """The panel at the head of a row, with the plate that says what stands there. It looks along +x."""
    p.pad(-0.018, 0.018, -0.29, 0.29, 0, 2.14, 0.004, PLY, "timber")
    p.b(0.018, 0.024, -0.13, 0.13, 1.42, 1.78, (0.66, 0.66, 0.63), "gloss")
    for k, w in enumerate((0.20, 0.13, 0.17, 0.10, 0.15)):
        p.b(0.024, 0.0245, -0.105, -0.105 + w, 1.71 - 0.055 * k, 1.728 - 0.055 * k, (0.06, 0.07, 0.10) if k else (0.05, 0.20, 0.16), "paint", sides="X")


@piece(0.95, 0.4, 1.4)
def magazines_b(p):
    _magazines(p, 40)


@piece(2.05, 1.0, 2.2)
def loft_bed_b(p):
    _loft(p, True, ASH)


@piece(2.05, 1.0, 2.2)
def loft_warm(p):
    _loft(p, False, CHERRY)


@piece(2.05, 1.0, 2.2)
def loft_warm_b(p):
    _loft(p, True, CHERRY)


@piece(2.05, 1.0, 2.2)
def loft_bed_open(p):
    _loft(p, False, ASH, False)


@piece(2.05, 1.0, 2.2)
def loft_bed_open_b(p):
    _loft(p, True, ASH, False)


@piece(2.05, 1.0, 2.2)
def loft_warm_open(p):
    _loft(p, False, CHERRY, False)


@piece(2.05, 1.0, 2.2)
def loft_warm_open_b(p):
    _loft(p, True, CHERRY, False)


@piece(0.48, 0.96, 1.6)
def stair_shelf(p):
    """The way up to a loft bed in half of the dormitories: every step is a shelf, open to the room."""
    front = lambda z: 0.46 - 0.66 * (z - 0.31) / 1.31
    for x in (-0.24, 0.222):
        a, b = x, x + 0.018
        p.b(a, b, -0.46, 0.46, 0, 0.31, ANY, "timber", 1, sides="xXyY")
        p.quad((b, -0.46, 0.31), (b, 0.46, 0.31), (b, -0.20, 1.62), (b, -0.46, 1.62), ANY, "timber", 1)
        p.quad((a, 0.46, 0.31), (a, -0.46, 0.31), (a, -0.46, 1.62), (a, -0.20, 1.62), ANY, "timber", 1)
        p.quad((b, 0.46, 0.31), (a, 0.46, 0.31), (a, -0.20, 1.62), (b, -0.20, 1.62), ANY, "timber", 1)
    turn = np.random.default_rng(5)
    for k in range(1, 6):
        z, y = 0.31 * k, front(0.31 * k)
        back = max(y - 0.30, -0.46)
        p.b(-0.222, 0.222, max(y - 0.46, -0.46), y - 0.004, z - 0.02, z, ANY, "timber", 1, sides="yYzZ")
        p.b(-0.222, 0.222, back, back + 0.012, z - 0.31, z - 0.02, ANY, "timber", 1, sides="Y")
        p.b(-0.009, 0.009, back, y - 0.02, z - 0.31, z - 0.02, ANY, "timber", 1, sides="xXY")
        if k in (2, 4):
            _books(p, 0.02, 0.19, back + 0.02, back + 0.18, z - 0.31, 0.24, turn)
        elif k in (1, 3):
            p.pad(-0.19, -0.04, back + 0.03, back + 0.24, z - 0.31, z - 0.14, 0.02, [(0.50, 0.49, 0.45), (0.10, 0.16, 0.24)][k // 2], "paint")


@piece(1.2, 0.6, 2.0)
def wardrobe_warm(p):
    _wardrobe(p, CHERRY)


def write(path: Path = FOLDER / "pieces.land") -> dict:
    """All pieces in one file, and what the game must know of them."""
    from ..region import files
    sections, about = {}, {}
    for name, p in PIECES.items():
        arrays = p.arrays()
        for key, values in arrays.items():
            sections[f"{name}.{key}"] = values
        about[name] = {"size": [round(float(v), 3) for v in p.size], "tall": p.tall, "triangles": len(arrays["index"]) // 3, "quiet": p.quiet}
    path.parent.mkdir(parents=True, exist_ok=True)
    files.write(path, sections, {"kind": "pieces", "pieces": about})
    return about


if __name__ == "__main__":
    from . import furnish, pieces  # noqa: F401  with the pieces of places_*.py
    known = pieces.write()
    print(len(known), "pieces,", sum(v["triangles"] for v in known.values()), "triangles,", (FOLDER / "pieces.land").stat().st_size // 1024, "KB")
