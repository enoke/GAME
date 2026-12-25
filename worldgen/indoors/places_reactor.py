"""The hall of the open pool reactor of 清大, and the room from which it is driven.

After photographs: the page of the reactor division (thor.site.nthu.edu.tw) and Taipei Times of 17 January 2020. A block of
painted concrete like the bow of a ship, in three steps, on it a pool eight metres deep in which the water glows blue around
the core. The core hangs from a yellow bridge that can be moved along the pool.
"""

from __future__ import annotations

import numpy as np
from shapely.geometry import Polygon

from .pieces import DARK, STEEL, WHITE, piece
from .programme import ROOMS as STANDARD

CREAM, TEAL, DADO = (0.62, 0.58, 0.45), (0.27, 0.45, 0.43), (0.20, 0.33, 0.40)
CONCRETE, LEDGE, YELLOW, BLACK, BLUE = (0.25, 0.30, 0.285), (0.33, 0.35, 0.36), (0.66, 0.38, 0.015), (0.02, 0.02, 0.022), (0.10, 0.25, 0.42)
ROOMS = {
    "reactor": dict(STANDARD["hallroom"], name="爐館大廳", ceiling="paint", paint=CREAM),
    "control": dict(STANDARD["meeting"], name="反應器控制室", floor="vinyl"),
}


# ---------------------------------------------------------------- pieces

@piece(0.72, 0.12)
def lifebuoy(p):
    """Hangs on a rail, its middle 0.45 m above the foot."""
    a, b = np.linspace(0, 2 * np.pi, 24, endpoint=False), np.linspace(0, 2 * np.pi, 8, endpoint=False)
    ring = lambda s: [((0.27 + 0.065 * np.cos(t)) * np.sin(s), 0.05 * np.sin(t), 0.45 + (0.27 + 0.065 * np.cos(t)) * np.cos(s)) for t in b]
    for k in range(8):
        p.skin([ring(s) for s in np.linspace(k, k + 1, 4) * np.pi / 4], 0.0, WHITE if k % 2 else (0.62, 0.12, 0.02), "paint", closed=True)


@piece(0.62, 0.14)
def beam_port(p):
    """The steel lid of a tube that leads to the core, 1.1 m above the floor."""
    for r, y in ((0.30, 0.03), (0.24, 0.075), (0.10, 0.12)):
        a = np.linspace(0, 2 * np.pi, 24, endpoint=False)
        ring = [(r * np.cos(t), 1.1 + r * np.sin(t)) for t in a]
        p.skin([[(x, -0.07, z) for x, z in ring], [(x, -0.07 + y, z) for x, z in ring], [(x * 0.97, -0.07 + y + 0.006, 1.1 + (z - 1.1) * 0.97) for x, z in ring], [(0.001 * x, -0.07 + y + 0.006, 1.1 + 0.001 * (z - 1.1)) for x, z in ring]][::-1], 0.0, STEEL if r < 0.3 else (0.30, 0.31, 0.30), "metal", closed=True)
    for t in np.arange(8) * np.pi / 4:
        x, z = 0.268 * np.cos(t), 1.1 + 0.268 * np.sin(t)
        p.b(x - 0.013, x + 0.013, -0.05, -0.022, z - 0.013, z + 0.013, DARK, "metal")


@piece(1.3, 0.9, 0.8)
def lead_bricks(p):
    """Bricks of lead, piled up for shielding, some lying about."""
    turn = np.random.default_rng(4)
    for k in range(7):
        for j in range(3):
            for i in range(5 - (k > 4) * 2):
                if k > 3 and turn.random() < 0.4:
                    continue
                x, y = -0.55 + 0.21 * i + 0.1 * (k % 2) * (i < 4), -0.36 + 0.105 * j + turn.uniform(-0.004, 0.004)
                p.b(x, x + 0.2, y, y + 0.1, 0.052 * k, 0.052 * k + 0.05, tuple(c * turn.uniform(0.7, 1.2) for c in (0.13, 0.135, 0.145)), "metal", sides="xXyYZ")
    for x, y in ((0.42, 0.22), (0.18, 0.30), (-0.2, 0.26)):
        p.b(x, x + 0.2, y, y + 0.1, 0, 0.05, (0.15, 0.155, 0.165), "metal", sides="xXyYZ")


@piece(2.4, 1.3, 1.6)
def shield_blocks(p):
    """Blocks of heavy concrete with eyes to lift them by."""
    turn = np.random.default_rng(9)
    for x0, x1, y0, y1, z0, z1 in ((-1.2, 0.0, -0.65, 0.0, 0, 0.8), (0.02, 1.2, -0.65, 0.0, 0, 0.8), (-1.2, 0.0, 0.02, 0.65, 0, 0.8), (-0.62, 0.58, -0.62, 0.03, 0.8, 1.6)):
        c = turn.uniform(0.9, 1.1)
        p.b(x0, x1, y0, y1, z0, z1, (0.30 * c, 0.295 * c, 0.28 * c), "concrete", sides="xXyYZ")
        for x in (x0 + 0.2, x1 - 0.2):
            y = (y0 + y1) / 2
            p.wire([(x - 0.05, y, z1), (x - 0.05, y, z1 + 0.05), (x, y, z1 + 0.09), (x + 0.05, y, z1 + 0.05), (x + 0.05, y, z1)], 0.010, (0.30, 0.09, 0.03), "metal", 6)


@piece(3.4, 1.3, 1.5)
def heat_exchanger(p):
    """A lying vessel that takes the warmth out of the water of the pool, with its pipes."""
    a = np.linspace(0, 2 * np.pi, 20, endpoint=False)
    disc = lambda x, r: [(x, r * np.cos(t), 0.95 + r * np.sin(t)) for t in a]
    p.skin([disc(-1.52, 0.02), disc(-1.50, 0.24), disc(-1.40, 0.36), disc(-1.25, 0.40), disc(1.25, 0.40), disc(1.40, 0.36), disc(1.50, 0.24), disc(1.52, 0.02)], 0.0, (0.34, 0.42, 0.43), "metal", closed=True)
    for x in (-1.08, 1.08):
        p.skin([disc(x - 0.03, 0.40), disc(x - 0.03, 0.47), disc(x + 0.03, 0.47), disc(x + 0.03, 0.40)], 0.0, (0.26, 0.30, 0.31), "metal", closed=True)
    for x in (-0.75, 0.75):
        p.b(x - 0.07, x + 0.07, -0.34, 0.34, 0, 0.66, (0.26, 0.30, 0.31), "paint", sides="xXyY")
    for x, y, z, c in ((-0.9, 0.0, 1.35, (0.10, 0.30, 0.16)), (0.9, 0.0, 1.35, (0.10, 0.30, 0.16)), (-0.4, 0.52, 0.72, (0.42, 0.10, 0.05)), (0.4, 0.52, 0.72, BLUE)):
        p.tube((x, y, z), (x, y, 1.5 if y == 0 else 0.0), 0.055, c, "paint", 12)
        p.tube((x, y, z - 0.03 if y == 0 else 0.35), (x, y, z + 0.03 if y == 0 else 0.41), 0.10, c, "paint", 12)
        if y:
            p.tube((x, 0.3, z), (x, y + 0.05, z), 0.055, c, "paint", 12)
            p.tube((x, y + 0.10, 0.38), (x, y + 0.13, 0.38), 0.10, (0.45, 0.05, 0.03), "paint", 12)


@piece(0.44, 0.04)
def trefoil(p):
    """Warns of radiation."""
    p.b(-0.22, 0.22, -0.02, -0.008, 1.40, 2.0, (0.70, 0.48, 0.02), "gloss", sides="xXYzZ")
    middle, y, black = 1.76, -0.006, (0.03, 0.028, 0.03)
    face = lambda ring: p.add([(-x, y, middle + z) for x, z in ring], [[0, k, k + 1] for k in range(1, len(ring) - 1)], black, "gloss")
    face([(0.036 * np.cos(t), 0.036 * np.sin(t)) for t in np.linspace(0, 2 * np.pi, 15)[:-1]])
    for k in range(3):
        for t0 in np.linspace(0, np.pi / 3, 5)[:-1]:
            t0, t1 = (np.pi / 3 + k * 2 * np.pi / 3 + np.pi / 3 + t for t in (t0, t0 + np.pi / 12))
            face([(0.054 * np.cos(t0), 0.054 * np.sin(t0)), (0.165 * np.cos(t0), 0.165 * np.sin(t0)), (0.165 * np.cos(t1), 0.165 * np.sin(t1)), (0.054 * np.cos(t1), 0.054 * np.sin(t1))])
    for z, w in ((1.52, 0.15), (1.475, 0.11), (1.435, 0.13)):
        p.b(-w, w, -0.008, -0.006, z - 0.009, z + 0.009, black, "gloss", sides="Y")


@piece(2.6, 1.05, 1.2)
def reactor_desk(p):
    """Who drives the reactor sits at -y: meters and keys on a sloping panel, screens above it, and the red button."""
    body = (0.30, 0.34, 0.33)
    p.b(-1.3, 1.3, 0.05, 0.50, 0, 0.98, body, "paint")
    for x in (-1.28, 0.0, 1.24):
        p.b(x, x + 0.04, -0.42, 0.05, 0, 0.70, body, "paint")
    p.b(-1.3, 1.3, -0.5, -0.12, 0.70, 0.74, (0.42, 0.40, 0.36), "gloss")
    p.slope(-1.3, 1.3, -0.12, 0.74, 0.05, 0.98, 0.02, (0.36, 0.40, 0.39), "paint")
    up = lambda t, off=0.012: (-0.12 + 0.17 * t - off * 0.82, 0.74 + 0.24 * t + off * 0.58)
    turn = np.random.default_rng(12)
    for row in (0.25, 0.5):
        for x in np.arange(-1.18, 1.2, 0.085):
            if turn.random() < 0.8 and abs(x) > 0.16:
                y, z = up(row)
                c = [(0.55, 0.55, 0.50), (0.05, 0.30, 0.12), (0.50, 0.07, 0.04), (0.55, 0.38, 0.05), (0.05, 0.05, 0.05)][turn.integers(5)]
                p.b(x - 0.022, x + 0.022, y - 0.010, y + 0.012, z - 0.014, z + 0.018, c, "gloss", sides="xXyZ")
    for x in np.arange(-1.12, 1.2, 0.28):  # round meters
        y, z = up(0.78, 0.004)
        p.tube((x, y, z), (x, y - 0.016, z + 0.012), 0.052, BLACK, "gloss", 18)
        p.tube((x, y - 0.016, z + 0.012), (x, y - 0.019, z + 0.014), 0.044, (0.70, 0.69, 0.62), "gloss", 18)
        p.tube((x, y - 0.021, z + 0.004), (x + turn.uniform(-0.03, 0.03), y - 0.0205, z + 0.042), 0.0022, BLACK, "gloss", 3)
    y, z = up(0.36)
    p.b(-0.10, 0.10, y - 0.008, y + 0.004, z - 0.05, z + 0.05, (0.62, 0.45, 0.03), "gloss", sides="xXyZ")
    p.tube((0, y, z), (0, y - 0.040, z + 0.028), 0.038, (0.60, 0.02, 0.015), "gloss", 18)
    for k, x in enumerate((-0.86, -0.29, 0.29, 0.86)):
        p.b(x - 0.25, x + 0.25, 0.10, 0.46, 0.98, 1.36, (0.44, 0.43, 0.39) if k % 3 else (0.06, 0.06, 0.065), "gloss")
        p.rear(x - 0.21, x + 0.21, 0.098, 1.03, 1.32, "screen", (13, 5, 11, 9)[k], "screen")
    p.lying(-0.92, -0.62, -0.44, -0.20, 0.742, "paper", 4)
    p.lying(0.42, 0.66, -0.46, -0.16, 0.742, "paper", 9)
    p.b(0.86, 1.06, -0.42, -0.24, 0.74, 0.80, (0.50, 0.48, 0.42), "gloss")  # the telephone
    p.tube((0.86, -0.36, 0.825), (1.06, -0.36, 0.825), 0.022, (0.50, 0.48, 0.42), "gloss", 8)


@piece(2.4, 0.5, 2.15)
def mimic_panel(p):
    """A steel cabinet as wide as a wall: the way of the cooling water drawn in colours, recorders, meters and lamps."""
    p.b(-1.2, 1.2, -0.25, 0.20, 0, 2.15, (0.34, 0.38, 0.37), "paint")
    for x in (-0.4, 0.4):
        p.b(x - 0.004, x + 0.004, 0.198, 0.202, 0.08, 2.1, (0.12, 0.13, 0.13), "paint", sides="Y")
    y = 0.202
    line = lambda a, b, c: p.b(min(a[0], b[0]) - 0.009, max(a[0], b[0]) + 0.009, y, y + 0.004, min(a[1], b[1]) - 0.009, max(a[1], b[1]) + 0.009, c, "gloss", sides="Y")
    p.b(-0.37, 0.37, y - 0.001, y + 0.001, 1.10, 2.02, (0.60, 0.61, 0.57), "gloss", sides="Y")
    green, red, blue = (0.04, 0.30, 0.13), (0.50, 0.06, 0.03), (0.04, 0.16, 0.42)
    for a, b, c in (((-0.28, 1.25), (-0.28, 1.72), blue), ((-0.28, 1.72), (0.05, 1.72), blue), ((0.05, 1.72), (0.05, 1.45), blue), ((0.05, 1.45), (0.28, 1.45), red), ((0.28, 1.45), (0.28, 1.88), red), ((0.28, 1.88), (-0.10, 1.88), red), ((-0.28, 1.25), (0.28, 1.25), green), ((0.28, 1.25), (0.28, 1.40), green)):
        line(a, b, c)
    for x, z, c in ((-0.28, 1.50, green), (0.05, 1.60, red), (0.16, 1.45, green), (0.28, 1.68, red), (0.0, 1.25, green)):
        p.tube((x, y, z), (x, y + 0.012, z), 0.026, c, "gloss", 14)
    p.b(-0.19, -0.05, y, y + 0.006, 1.36, 1.58, blue, "gloss", sides="xXYzZ")
    turn = np.random.default_rng(3)
    for side in (-1, 1):
        for z in (1.78, 1.50):
            for x in (0.60, 0.82, 1.04):
                p.tube((side * x, y, z), (side * x, y + 0.02, z), 0.085, BLACK, "gloss", 20)
                p.tube((side * x, y + 0.02, z), (side * x, y + 0.023, z), 0.074, (0.70, 0.69, 0.62), "gloss", 20)
                a = turn.uniform(-1, 1)
                p.tube((side * x, y + 0.025, z - 0.02), (side * x + 0.055 * np.sin(a), y + 0.025, z - 0.02 + 0.075 * np.cos(a)), 0.003, BLACK, "gloss", 3)
        for x in (0.62, 0.98):  # recorders on paper
            p.b(side * x - 0.15, side * x + 0.15, y, y + 0.03, 0.98, 1.30, (0.08, 0.085, 0.09), "gloss", sides="xXYzZ")
            p.front(side * x - 0.12, side * x + 0.12, y + 0.031, 1.01, 1.27, "paper", 3 + int(4 * x))
        for k in range(12):
            x, z = side * (0.52 + 0.052 * k), 0.86
            p.b(x - 0.017, x + 0.017, y, y + 0.012, z - 0.017, z + 0.017, [(0.50, 0.40, 0.04), green, red, (0.6, 0.6, 0.55)][turn.integers(4)], "lamp" if turn.random() < 0.3 else "gloss", sides="xXYzZ")
        for k in range(14):
            p.b(side * 0.8 - 0.30, side * 0.8 + 0.30, y - 0.001, y + 0.002, 0.20 + 0.035 * k, 0.212 + 0.035 * k, (0.10, 0.11, 0.11), "gloss", sides="Y")
    for k in range(9):
        x = -0.32 + 0.08 * k
        p.tube((x, y, 0.95), (x, y + 0.022, 0.95), 0.016, BLACK, "gloss", 8)


# ---------------------------------------------------------------- rooms

def control(p) -> None:
    """Small, full of dials: the desk in the middle, cabinets on the wall that it looks at."""
    side = max(("left", "far", "right"), key=lambda s: p.edge(s) - 9 * sum(np.hypot(*(b - a)) for a, b in p.lit if p._behind(s, 0.0, 0.0) is None))
    P, Q, at, look = p.faced(side)
    p.row("mimic_panel", side, 0.1, middle=True)
    if Q > 3.6:
        desks = max(1, min(2, int((P - 0.8) // 2.7)))
        for k in range(desks):
            s = P / 2 + (k - (desks - 1) / 2) * 2.68
            if p.put("reactor_desk", *at(s, 2.35), look):
                for d in (-0.6, 0.6):
                    p.put("office_chair", *at(s + d, 3.15), look + p.turn.uniform(-25, 25), p.style["cloth"], loose=True)
    for kind in ("bookcase", "cabinet", "coats", "table", "fridge"):
        p.spot(kind)
    p.hang("clock")
    p.hang("trefoil")
    p.things = ("tea_set", "kettle", "books", "mug")


class Hall:
    """The hall in metres along it (s, from the end with the doors) and across (t)."""

    def __init__(self, p):
        self.p, flat = p, p.wide >= p.deep
        self.long, self.across = max(p.wide, p.deep), min(p.wide, p.deep)
        door = np.mean([d[0] for d in p.doors], 0) if p.doors else (p.x0, p.y0)
        turned = (door[0] - p.x0 if flat else door[1] - p.y0) > self.long / 2
        def at(s, t):
            s = self.long - s if turned else s
            return (p.x0 + s, p.y0 + t) if flat else (p.x0 + t, p.y0 + s)
        self.at, self.sheet = at, p.storey.sheet

    def way(self, ds: float, dt: float) -> float:
        """A direction of the hall for put()."""
        a, b = np.asarray(self.at(0, 0)), np.asarray(self.at(ds, dt))
        return float(np.degrees(np.arctan2(*(b - a))))

    def spot(self, s, t, z=0.0) -> np.ndarray:
        x, y = self.at(s, t)
        return np.array([*(self.p.o + self.p.u * x + self.p.n * y), z])

    def ring(self, points) -> list:
        """An outline against the clock in the coordinates of the storey."""
        q = [self.spot(*c)[:2] for c in points]
        return q if Polygon(q).exterior.is_ccw else q[::-1]

    def prism(self, points, z0, z1, colour, material="paint", top=None, inside: bool = False, solid: bool = True) -> None:
        from .fabric import flat
        q = self.ring(points)
        for a, b in zip(q, [*q[1:], q[0]]):
            face = [(*a, z0), (*b, z0), (*b, z1), (*a, z1)]
            self.sheet.quad(*(face[::-1] if inside else face), colour, material, solid=solid)
        if top is not None:
            flat(self.sheet, Polygon(q), z1, top, material, True, solid=solid)

    def bar(self, a, b, r, colour, material="metal", sides: int = 6) -> None:
        """A tube between two places (s, t, z)."""
        a, b = self.spot(*a), self.spot(*b)
        d = (b - a) / np.linalg.norm(b - a)
        x = np.cross(d, (0, 0, 1.0) if abs(d[2]) < 0.9 else (1.0, 0, 0))
        x /= np.linalg.norm(x)
        y = np.cross(d, x)
        turn = np.arange(sides) * 2 * np.pi / sides
        n = np.cos(turn)[:, None] * x + np.sin(turn)[:, None] * y
        k, on = np.arange(sides), (np.arange(sides) + 1) % sides
        faces = np.concatenate([np.c_[k, on, on + sides], np.c_[k, on + sides, k + sides]])
        self.sheet.smooth(np.concatenate([a + n * r, b + n * r]), np.concatenate([n, n]), faces, colour, material)

    def fence(self, points, z: float, colour, high: float = 1.05, every: float = 1.5, pickets: float | None = None, middle=(0.55,), r: float = 0.022) -> None:
        """A railing along (s, t) with a barrier in it. z is that of the floor, or one for each end."""
        for a, b in zip(points[:-1], points[1:]):
            za, zb = (z, z) if np.isscalar(z) else z
            long = float(np.hypot(b[0] - a[0], b[1] - a[1]))
            on = lambda t, h: (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, za + (zb - za) * t + h)
            for h in (high, *middle):
                self.bar(on(0, h), on(1, h), r if h == high else r * 0.7, colour)
            for t in np.linspace(0, 1, max(2, int(long / every) + 2)):
                self.bar(on(t, 0), on(t, high), r, colour)
            if pickets:
                for t in np.linspace(0, 1, int(long / pickets) + 1)[1:-1]:
                    self.bar(on(t, 0.08), on(t, high), 0.007, colour, sides=3)
            q = [self.spot(*on(0, -0.1)), self.spot(*on(1, -0.1)), self.spot(*on(1, high + 0.1)), self.spot(*on(0, high + 0.1))]
            self.sheet.block(q)
            self.sheet.block(q[::-1])

    def stairs(self, a, b, z0: float, z1: float, wide: float, colour, tread) -> None:
        """Steel steps from (s, t) up to (s, t), the ramp under the feet, and rails on both sides."""
        a, b = np.asarray(a, float), np.asarray(b, float)
        u = (b - a) / np.linalg.norm(b - a)
        v = np.array([-u[1], u[0]]) * wide / 2
        n = max(2, round((z1 - z0) / 0.18))
        run = np.linalg.norm(b - a) / n
        for k in range(n):
            c, z = a + u * run * k, z0 + (z1 - z0) * (k + 1) / n
            self.prism([c - v, c + v, c + u * (run + 0.02) + v, c + u * (run + 0.02) - v], z - 0.035, z, tread, "metal", top=tread, solid=False)
        ramp = [self.spot(*q, z) for q, z in ((a - v, z0), (a + v, z0), (b + v, z1), (b - v, z1))]
        self.sheet.block(ramp if np.cross(ramp[1] - ramp[0], ramp[2] - ramp[0])[2] > 0 else ramp[::-1])
        for w in (-v, v):
            for h in (-0.16, 0.02):
                self.bar((*(a + w), z0 + 0.10 + h), (*(b + w), z1 + h), 0.03, colour, sides=4)
            self.fence([a + w, b + w], (z0, z1), colour)


def _bow(w: float, s0: float, s1: float, t: float) -> list:
    """The outline of a step of the block: blunt in front, straight sides, its end at the wall."""
    return [(s1, t - w), (s0 + 0.75 * w, t - w), (s0, t - 0.36 * w), (s0, t + 0.36 * w), (s0 + 0.75 * w, t + w), (s1, t + w)]


def reactor(p) -> None:
    h = Hall(p)
    L, W, sheet = h.long, h.across, h.sheet
    if p.high < 12 or L < 26 or W < 19:
        from .furnish import hallroom
        hallroom(p)
        return
    top, rim, water = 7.2, 7.95, 7.55
    S, t = L - 20.5, W / 2 - 0.9
    for w, s0, z0, z1 in ((5.0, S, 0.0, 2.5), (4.15, S + 0.9, 2.5, 4.8), (3.5, S + 1.8, 4.8, 6.9)):
        h.prism(_bow(w, s0, L, t), z0, z1, CONCRETE, "paint", top=CONCRETE)
    ledge = _bow(4.5, S + 0.7, L, t)
    h.prism(ledge, top - 0.3, top, (0.03, 0.032, 0.035), "paint", top=LEDGE)
    for a in np.arange(S + 4.2, L - 0.3, 1.2):  # what carries the ledge
        for side in (-1, 1):
            h.prism([(a, t + side * 3.5), (a + 0.08, t + side * 3.5), (a + 0.08, t + side * 4.4), (a, t + side * 4.4)], top - 0.75, top - 0.3, (0.22, 0.25, 0.245), "paint", solid=False)
    _pool(h, S, t, top, rim, water)
    _bridge(h, S + 7.2, t, top, rim)
    # The way up: along one side of the block to a landing at the height of the pool.
    a, b, side = L - 2.0, L - 13.0, t + 5.75
    h.stairs((a, side), (b, side), 0.0, top, 1.1, BLACK, (0.24, 0.25, 0.25))
    h.prism([(b, t + 4.5), (b - 1.7, t + 4.5), (b - 1.7, t + 6.35), (b, t + 6.35)], top - 0.12, top, BLACK, "metal", top=(0.24, 0.25, 0.25))
    for s in (b - 0.1, b - 1.6):
        h.bar((s, t + 6.25, 0), (s, t + 6.25, top - 0.1), 0.06, BLACK, sides=8)
    h.fence([(b, t + 5.15), (b, t + 4.5)], top, BLACK, pickets=0.16)
    h.fence([(b, t + 6.35), (b - 1.7, t + 6.35), (b - 1.7, t + 4.5)], top, BLACK, pickets=0.16)
    front = ledge[1:5]
    h.fence([(L - 0.05, ledge[0][1]), *front, (b - 1.7, t + 4.5)], top, BLACK, pickets=0.16)
    h.fence([(b, t + 4.5), (L - 0.05, t + 4.5)], top, BLACK, pickets=0.16)
    _walls(p, h)
    _crane(h, S + 13.0, p.high)
    _floor(p, h, S, t)


def _pool(h: Hall, S: float, t: float, top: float, rim: float, water: float) -> None:
    from .fabric import flat
    L, w = h.long, 2.2
    s0 = S + 3.7
    s1 = s0 + 6.4 * w
    outer, inner = [(s1 + 0.6, t - w - 0.55), (s0 - 0.1, t - w - 0.55), (s0 - 1.0, t - 1.0), (s0 - 1.0, t + 1.0), (s0 - 0.1, t + w + 0.55), (s1 + 0.6, t + w + 0.55)], [(s0, t - w), (s1, t - w), (s1, t + w), (s0, t + w)]
    h.prism(outer, top, rim, (0.29, 0.33, 0.33), "paint", solid=False)
    h.prism(inner, water - 0.02, rim, (0.36, 0.37, 0.36), "metal", inside=True, solid=False)
    flat(h.sheet, Polygon(h.ring(outer), [h.ring(inner)]), rim, (0.40, 0.42, 0.42), "paint", True)
    for a, b in zip(outer, [*outer[1:], outer[0]]):
        h.sheet.wall(h.spot(*a)[:2], h.spot(*b)[:2], top - 0.1, rim + 0.42)
    q = [h.spot(*c, rim) for c in inner]
    h.sheet.block(q if np.cross(q[1] - q[0], q[2] - q[0])[2] > 0 else q[::-1])  # nobody falls in
    h.sheet.basin([h.spot(*c)[:2] for c in inner], water, deep=True)
    for side in (-1, 1):
        h.bar((s0 - 0.4, t + side * (w + 0.30), rim + 0.03), (s1 + 0.5, t + side * (w + 0.30), rim + 0.03), 0.035, (0.05, 0.05, 0.05), sides=4)  # rails of the bridge
        for s in np.arange(s0 + 0.8, s1, 1.25):  # slots through which the water runs off
            h.sheet.quad(*[h.spot(s + d, t + side * (w - 0.004), z) for d, z in (((-0.35, rim - 0.20), (0.35, rim - 0.20), (0.35, rim - 0.12), (-0.35, rim - 0.12)) if (side < 0) == _upright(h) else ((0.35, rim - 0.20), (-0.35, rim - 0.20), (-0.35, rim - 0.12), (0.35, rim - 0.12)))], (0.03, 0.035, 0.035), "metal")
    steel = (0.42, 0.44, 0.44)
    for s in (s0 + 9.0, s0 + 9.5):  # the ladder that leads into it
        h.bar((s, t - w + 0.12, water - 0.03), (s, t - w + 0.12, rim + 0.75), 0.022, steel)
        h.bar((s, t - w + 0.12, rim + 0.75), (s, t - w - 0.30, rim + 0.55), 0.022, steel)
        h.bar((s, t - w - 0.30, rim + 0.55), (s, t - w - 0.30, rim), 0.022, steel)
    for a, b in (((s0 + 6.2, t - w), (s0 + 6.2, t - w + 1.1)), ((s0 + 6.2, t - w + 1.1), (s0 + 7.6, t - w + 1.1)), ((s0 + 7.6, t - w + 1.1), (s0 + 7.6, t - w))):  # a frame for samples
        h.bar((*a, rim - 0.1), (*b, rim - 0.1), 0.05, steel, sides=4)
    put = lambda kind, s, q, look, colour=(1, 1, 1), z=top: h.p.put(kind, *h.at(s, q), look, colour, z=z, loose=True)
    # At the end of the pool: a cabin with a dark window, instruments on a shelf, ropes and a lifebuoy.
    h.prism([(L - 2.0, t - 4.3), (L - 0.1, t - 4.3), (L - 0.1, t - 2.3), (L - 2.0, t - 2.3)], top, top + 2.2, (0.60, 0.57, 0.47), "paint", top=(0.60, 0.57, 0.47))
    glass = [h.spot(L - 2.012, t - 3.9 + 1.2 * k, z) for k, z in ((0, top + 1.0), (1, top + 1.0), (1, top + 1.8), (0, top + 1.8))]
    h.sheet.quad(*(glass if _upright(h) else glass[::-1]), (0.02, 0.025, 0.028), "gloss")
    put("gear_shelf", L - 0.35, t + 3.2, h.way(-1, 0)), put("rack", L - 0.6, t + 1.8, h.way(-1, 0)), put("table", L - 0.5, t + 0.2, h.way(-1, 0), (0.42, 0.43, 0.42))
    put("oscilloscope", L - 0.5, t + 0.4, h.way(-1, 0), z=top + 0.745), put("carton", L - 0.8, t - 1.2, 20), put("carton", L - 1.5, t + 3.9, 70)
    put("lifebuoy", S + 6.0, t - 4.42, h.way(0, 1), z=top + 0.35), put("lifebuoy", L - 5.0, t + 4.42, h.way(0, -1), z=top + 0.35)


def _upright(h: Hall) -> bool:
    """Whether s, t and the height make a right hand, as x, y and z do."""
    a, b, c = h.spot(0, 0), h.spot(1, 0), h.spot(0, 1)
    return bool(np.cross((b - a)[:2], (c - a)[:2]) > 0)


def _bridge(h: Hall, s: float, t: float, top: float, rim: float) -> None:
    """The yellow bridge on its rails, the drives of the control rods in the middle of it, and the steps at its side."""
    z, w = rim + 0.42, 3.05
    box = lambda a, b, c, d, z0, z1, colour, material="paint", solid=False, over=True: h.prism([(a, c), (b, c), (b, d), (a, d)], z0, z1, colour, material, top=colour if over else None, solid=solid)
    box(s - 1.35, s + 1.35, t - w, t + w, z - 0.26, z, YELLOW, solid=True)
    for a in (s - 1.05, s + 1.05):
        for side in (-1, 1):
            box(a - 0.14, a + 0.14, t + side * 2.5 - 0.07, t + side * 2.5 + 0.07, rim + 0.02, z - 0.2, (0.06, 0.06, 0.065), "metal")
    # Steps down to the ledge on the side of the landing, along the pool.
    e = t + w + 0.42
    h.stairs((s + 1.35 + 1.55, e), (s + 1.35 - 0.05, e), top, z, 0.74, YELLOW, YELLOW)
    box(s + 0.45, s + 1.35, t + w, t + w + 0.79, z - 0.10, z, YELLOW, solid=True)
    h.fence([(s + 1.35, e - 0.37), (s + 1.35, t - w), (s - 1.35, t - w), (s - 1.35, t + w), (s + 0.45, t + w), (s + 0.45, t + w + 0.79), (s + 1.35, t + w + 0.79)], z, YELLOW, every=1.0, r=0.026)
    grey, frame = (0.40, 0.41, 0.40), (0.24, 0.25, 0.25)
    box(s - 0.62, s + 0.62, t - 0.62, t + 0.62, z, z + 0.16, grey, "metal", solid=True)
    for a, c in ((-0.5, -0.5), (0.5, -0.5), (0.5, 0.5), (-0.5, 0.5)):  # the tower that holds the core goes down into the water
        h.bar((s + a, t + c, rim - 0.45), (s + a, t + c, z - 0.2), 0.045, frame, sides=4)
        h.bar((s + a * 0.8, t + c * 0.8, z + 0.16), (s + a * 0.8, t + c * 0.8, z + 1.55), 0.025, frame, sides=4)
    for a, c, high in ((-0.26, -0.24, 1.75), (0.0, -0.24, 1.95), (0.26, -0.24, 1.75), (-0.14, 0.18, 1.6)):
        box(s + a - 0.10, s + a + 0.10, t + c - 0.13, t + c + 0.13, z + 0.16, z + high, BLUE)
        box(s + a - 0.12, s + a + 0.12, t + c - 0.15, t + c + 0.15, z + high, z + high + 0.10, grey, "metal")
    box(s + 0.12, s + 0.5, t + 0.05, t + 0.45, z + 0.16, z + 0.95, grey, "metal")
    for a, c, high in ((0.42, -0.42, 2.3), (-0.42, 0.42, 2.1), (0.05, 0.42, 2.5)):
        h.bar((s + a, t + c, z), (s + a, t + c, z + high), 0.014, (0.55, 0.56, 0.56))
    loop = [(s + 0.30, t + 0.10 + 0.16 * np.cos(a), z + 2.55 + 0.42 * np.sin(a)) for a in np.linspace(np.pi, 0, 9)]
    for a, b in zip([(s + 0.30, t - 0.06, z + 0.9), *loop], [*loop, (s + 0.30, t + 0.26, z + 0.9)]):
        h.bar(a, b, 0.012, BLACK, "rubber")
    for c in (-1.9, -1.6, 1.7):
        box(s - 0.4, s - 0.05, t + c - 0.13, t + c + 0.13, z, z + 0.55, (0.30, 0.31, 0.30) if c < 0 else (0.45, 0.43, 0.38))
    h.p.put("trefoil", *h.at(s - 1.40, t + 1.2), h.way(-1, 0), z=z - 1.35, loose=True)


def _walls(p, h: Hall) -> None:
    """The blue foot of the walls, the coffers of the ceiling, pipes and cables along the hall."""
    from .fabric import holes
    for a, u, n, long, taken in p.walls():
        o, x, y = p.o + p.u * a[0] + p.n * a[1], p.u * u[0] + p.n * u[1], p.u * n[0] + p.n * n[1]
        for s0, s1, z0, z1 in holes(long, 0.0, 2.1, [v for v in taken if v[3] - v[2] > 1.5]):
            q = [(*(o + x * s + y * 0.012), z) for s, z in ((s1, z0), (s0, z0), (s0, z1), (s1, z1))]
            h.sheet.quad(*q, DADO, "paint")
    L, W, high = h.long, h.across, p.high
    h.prism([(0.02, 0.02), (L - 0.02, 0.02), (L - 0.02, W - 0.02), (0.02, W - 0.02)], high - 0.60, high - 0.02, TEAL, "paint", inside=True, solid=False)
    for t in np.linspace(0, W, 7)[1:-1]:
        h.sheet.box((0, -0.22, high - 0.85), (L, 0.22, high), TEAL, "paint", frame=_frame(h, 0, t), sides="yYz")
    for s in np.linspace(0, L, 5)[1:-1]:
        h.sheet.box((-0.18, 0, high - 0.60), (0.18, W, high), TEAL, "paint", frame=_frame(h, s, 0), sides="xXz")
    for t, z, r, c in ((0.14, 13.6, 0.05, (0.50, 0.10, 0.03)), (W - 0.14, 13.6, 0.05, (0.50, 0.10, 0.03)), (0.16, 4.4, 0.07, (0.38, 0.40, 0.40)), (0.16, 4.15, 0.05, (0.10, 0.30, 0.16)), (W - 0.18, 3.2, 0.09, (0.40, 0.42, 0.42))):
        h.bar((0.1, t, z), (L - 0.1, t, z), r, c, "paint", 8)


def _frame(h: Hall, s: float, t: float) -> tuple:
    o = h.spot(s, t)[:2]
    return o, h.spot(s + 1, t)[:2] - o, h.spot(s, t + 1)[:2] - o


def _crane(h: Hall, s: float, high: float) -> None:
    """Rails along both walls, a bridge from one to the other, its hook on black ropes above the pool."""
    L, W, z = h.long, h.across, high - 3.6
    for t0, t1 in ((0.02, 0.55), (W - 0.55, W - 0.02)):
        h.sheet.box((0, t0, z - 0.75), (L, t1, z), (0.56, 0.54, 0.46), "paint", frame=_frame(h, 0, 0), sides="xXyYzZ")
        h.sheet.box((0, (t0 + t1) / 2 - 0.035, z), (L, (t0 + t1) / 2 + 0.035, z + 0.10), (0.08, 0.08, 0.08), "metal", frame=_frame(h, 0, 0), sides="yYZ")
    for d in (-0.9, 0.9):
        h.sheet.box((d - 0.17, 0.10, z + 0.14), (d + 0.17, W - 0.10, z + 0.80), YELLOW, "paint", frame=_frame(h, s, 0))
    for t in (0.30, W - 0.30):
        h.sheet.box((-1.5, t - 0.14, z + 0.06), (1.5, t + 0.14, z + 0.36), (0.12, 0.12, 0.125), "metal", frame=_frame(h, s, 0))
    t = W * 0.36
    h.sheet.box((-1.15, t - 0.6, z + 0.82), (1.15, t + 0.6, z + 1.45), (0.30, 0.31, 0.31), "paint", frame=_frame(h, s, 0))
    for a, b in ((-0.10, -0.06), (0.10, -0.06), (-0.10, 0.06), (0.10, 0.06)):
        h.bar((s + a, t + b, 11.2), (s + a, t + b, z + 0.9), 0.009, BLACK, sides=4)
    h.sheet.box((-0.16, t - 0.13, 10.75), (0.16, t + 0.13, 11.25), YELLOW, "paint", frame=_frame(h, s, 0))
    hook = [(s + 0.11 * np.sin(a), t, 10.52 + 0.11 * np.cos(a)) for a in np.linspace(0, 4.2, 9)]
    for a, b in zip([(s, t, 10.76), *hook[:-1]], hook):
        h.bar(a, b, 0.026, (0.10, 0.10, 0.105), sides=6)


def _floor(p, h: Hall, S: float, t: float) -> None:
    """What stands around the block: lids of the beams in its foot, shielding, the bunker for the patients, pumps, cabinets."""
    L, W = h.long, h.across
    taken = [(S - 0.6, t - 5.0, L, t + 6.5)]
    bunker = (S + 7.5, S + 14.0, t - 8.3, t - 5.0) if t - 8.3 > 1.9 else None
    if bunker:
        a, b, c, d = bunker
        h.prism([(a, c), (b, c), (b, d), (a, d)], 0, 2.7, (0.42, 0.41, 0.385), "concrete", top=(0.42, 0.41, 0.385))
        for s in np.arange(a + 1.3, b - 0.2, 1.3):
            h.sheet.box((-0.012, -0.004, 0), (0.012, 0.012, 2.7), (0.10, 0.10, 0.095), "concrete", frame=_frame(h, s, c), sides="yxX")
        h.sheet.box((a + 1.6, c - 0.09, 0), (a + 3.0, c, 2.15), (0.34, 0.40, 0.44), "metal", frame=_frame(h, 0, 0), sides="xXyZ")
        h.bar((a + 1.75, c - 0.13, 0.8), (a + 1.75, c - 0.13, 1.4), 0.018, STEEL)
        h.sheet.box((a + 2.18, c - 0.14, 2.32), (a + 2.42, c, 2.46), (0.75, 0.04, 0.02), "lamp", frame=_frame(h, 0, 0))
        p.put("trefoil", *h.at(a + 3.5, c - 0.03), h.way(0, -1), loose=True)
        taken.append((a, c - 1.2, b, d))
    lid = lambda s, q, look: p.put("beam_port", *h.at(s, q), look, loose=True)
    lid(S - 0.07, t, h.way(-1, 0)), lid(S + 4.6, t - 5.07, h.way(0, -1)), lid(S + 4.4, t + 5.07, h.way(0, 1)), lid(L - 4.2, t - 5.07, h.way(0, -1))
    n = np.array([-1.0, -1.17]) / 1.54
    for side in (-1, 1):  # on the slanted faces of the bow
        c = np.array([S + 1.9, t + side * 3.45]) + n * (1, -side) * 0.075
        lid(*c, h.way(n[0], -side * n[1]))
    for x0, y0, x1, y1 in taken:
        (a, b), (c, d) = h.at(x0, y0), h.at(x1, y1)
        a, c, b, d = min(a, c), max(a, c), min(b, d), max(b, d)
        for i in range(int(a // 2), int(c // 2) + 1):
            for j in range(int(b // 2), int(d // 2) + 1):
                p.near.setdefault((i, j), []).append((a, b, c, d))
    for a, b, c, d in ((S - 1.5, S - 1.4, t - 4.0, t + 4.0), (S - 1.5, L - 1.0, t - 9.1, t - 9.0), (S - 1.5, L - 1.0, t + 7.4, t + 7.5)):
        if 0.3 < c and d < W - 0.3:
            p.storey.marks.append((h.ring([(a, c), (b, c), (b, d), (a, d)]), (0.60, 0.42, 0.03)))
    inward, outward = h.way(0, 1), h.way(0, -1)
    p.put("shield_blocks", *h.at(S - 2.6, t - 3.2), h.way(-1, 0)), p.put("shield_blocks", *h.at(S - 3.4, t + 3.6), h.way(-1, 0.4)), p.put("lead_bricks", *h.at(S - 2.2, t + 0.2), h.way(-1, 0))
    p.put("instrument", *h.at(S - 1.9, t - 0.9), h.way(-1, 0), (0.30, 0.36, 0.40)), p.put("rack", *h.at(S - 1.9, t + 1.6), h.way(-1, 0))
    p.put("heat_exchanger", *h.at(S + 3.0, W - 1.1), outward), p.put("heat_exchanger", *h.at(S + 7.4, W - 1.1), outward), p.put("pump", *h.at(S + 11.0, W - 1.0), outward, BLUE)
    p.put("tank", *h.at(S + 14.0, W - 1.3), outward, (0.42, 0.44, 0.44))
    for k, kind in enumerate(("switchboard", "switchboard", "switchboard", "rack", "lockers", "lockers", "lockers", "cabinet", "workbench", "gas_bottle", "gas_bottle", "store_shelf", "store_shelf", "switchboard")):
        p.put(kind, *h.at(S - 7.0 + 1.75 * k, 0.55), inward)
    for kind in ("workbench", "ladder", "lead_bricks", "mop_bucket", "bins", "folded_tables", "coats", "trophy_case"):
        p.spot(kind)
    for _ in range(3):
        p.hang("trefoil")
    p.hang("clock", scale=(2.0, 1, 2.0)), p.hang("warning"), p.hang("wall_chart"), p.hang("wall_chart"), p.hang("first_aid")


MAKE = {"reactor": reactor, "control": control}
