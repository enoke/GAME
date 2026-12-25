"""Cars, a small lorry, scooters and bicycles as they stand along streets. No make is copied: they are made from plain curves.

A body is a skin over cross-sections that follow each other from the tail (x < 0) to the nose. Windows, lamps, grille and
seams are patches that lie on that skin. Lengths in metres, x ahead, y to the left, z up from the road.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from ..mesh import Mesh

MARKER = (0.901, 0.0, 0.902)  # stands for the paint of the copy while a model is built
RUBBER, PLASTIC, DARK, STEEL = (0.022, 0.022, 0.023), (0.035, 0.036, 0.038), (0.010, 0.010, 0.011), (0.55, 0.56, 0.57)
PANE, LENS, RED, AMBER, PLATE = (0.012, 0.014, 0.015), (0.62, 0.63, 0.63), (0.26, 0.012, 0.010), (0.45, 0.14, 0.01), (0.60, 0.60, 0.58)
METAL = "gold"  # polished metal among the surfaces of mesh.py; the colour is given with it


def _grid(m: Mesh, points: np.ndarray, surface: str, colour, flip: bool = False) -> None:
    """A smooth sheet through rows of points (rows, columns, 3)."""
    rows, cols = points.shape[:2]
    r, c = np.meshgrid(np.arange(rows - 1), np.arange(cols - 1), indexing="ij")
    i = (r * cols + c).ravel()
    faces = np.concatenate([np.c_[i, i + 1, i + cols + 1], np.c_[i, i + cols + 1, i + cols]])
    m.add(points.reshape(-1, 3), faces[:, ::-1] if flip else faces, surface, colour, smooth=True)


def _both(m: Mesh, points: np.ndarray, surface: str, colour, flip: bool = False) -> None:
    """The same sheet on the left and mirrored on the right."""
    _grid(m, points, surface, colour, flip)
    _grid(m, points * (1, -1, 1), surface, colour, not flip)


@dataclass
class Body:
    """Lines that make a car: side view as [(x, z), ...] from tail to nose, and widths."""
    top: list  # bonnet, windscreen, roof, tail
    belt: list  # lower edge of the side windows
    wide: float  # half the width at the shoulder
    roof: float  # half the width of the roof
    front: float  # place of the front axle
    rear: float
    radius: float = 0.32  # of the wheels
    sill: float = 0.21  # height of the lowest edge
    round: float = 0.55  # length over which nose and tail bend round
    crown: float = 0.045

    def __post_init__(self):
        self.tail, self.nose = self.top[0][0], self.top[-1][0]

    def half(self, x) -> np.ndarray:
        """Half the width at the shoulder, seen from above."""
        x = np.asarray(x, float)
        over = np.clip(np.maximum(x - (self.nose - self.round), self.tail + self.round - x) / self.round, 0, 1)
        return self.wide * (1 - over**3.2) ** (1 / 2.6) * (1 - 0.05 * np.clip((x / self.nose) ** 2, 0, 1))

    def height(self, line, x) -> np.ndarray:
        """A line of the side view, with its bends rounded."""
        p = np.array(line, float)
        spread = np.linspace(-0.09, 0.09, 7)
        return np.mean([np.interp(np.asarray(x, float) + s, *p.T) for s in spread], 0)

    def edges(self, x) -> tuple:
        """Lower edge, shoulder and top at x."""
        x = np.asarray(x, float)
        top = self.height(self.top, x)
        belt = np.minimum(self.height(self.belt, x), top - 0.035)
        low = self.sill + 0.10 * np.clip((np.abs(x) - self.nose + 0.5) / 0.5, 0, 1) ** 2
        for axle in (self.front, self.rear):
            low = np.maximum(low, self.radius + np.sqrt(np.clip((self.radius + 0.055) ** 2 - (x - axle) ** 2, 0, None)) * np.where(np.abs(x - axle) < self.radius + 0.055, 1, 0) - np.where(np.abs(x - axle) < self.radius + 0.055, 0.0, 9.0))
        return np.minimum(low, belt - 0.06), belt, top

    def side(self, x, z) -> np.ndarray:
        """Half the width at a height: bulged below the shoulder, leaning in above it."""
        x, z = np.broadcast_arrays(np.asarray(x, float), np.asarray(z, float))
        _, belt, top = self.edges(x)
        w = self.half(x)
        below = np.clip((belt - z) / (belt - self.sill), 0, 1)
        lower = w * (0.955 + 0.045 * np.sin(np.pi * np.clip(below * 1.35, 0, 1)) - 0.075 * np.clip(below - 0.6, 0, 1) ** 1.5 / 0.25)
        inner = np.minimum(self.roof * w / self.wide, 0.93 * w)
        full = np.maximum(top - belt, 0.04)
        rise = np.clip((z - belt) / full, 0, 1)
        tall = np.clip((top - belt) / 0.40, 0, 1)
        lean = w * 0.955 + (inner - w * 0.955) * tall * rise**1.15
        return np.where(z <= belt, lower, lean)

    def lid(self, x, y) -> np.ndarray:
        """Height of bonnet, windscreen and roof."""
        x, y = np.broadcast_arrays(np.asarray(x, float), np.asarray(y, float))
        _, _, top = self.edges(x)
        edge = self.side(x, top)
        return top - self.crown * (np.abs(y) / np.maximum(edge, 1e-3)) ** 2.4

    def skin(self, m: Mesh, coarse: bool = False) -> None:
        bends = [self.tail, self.nose]
        t = np.linspace(0, np.pi / 2, 4 if coarse else 8)[:-1]
        ends = np.concatenate([self.tail + self.round * np.sin(t) ** 2.4, self.nose - self.round * np.sin(t) ** 2.4])
        reach = self.radius + 0.056
        arch = np.cos(np.linspace(0, np.pi, 5 if coarse else 11)) * reach
        x = np.concatenate([bends, ends, *(axle + arch for axle in (self.front, self.rear) if axle > self.tail), np.linspace(self.tail, self.nose, 9 if coarse else 25), *([] if coarse else [[p[0] - 0.06, p[0], p[0] + 0.06] for p in self.top[1:-1]])])
        x = np.unique(np.round(np.clip(x, self.tail, self.nose), 3))
        x = x[np.r_[True, np.diff(x) > 0.006]]
        low, belt, top = self.edges(x)
        rows = []
        for s in (0.0, 0.5, 1.0) if coarse else (0.0, 0.12, 0.35, 0.6, 0.82, 0.95, 1.0):
            z = low + (belt - low) * s
            rows.append(np.c_[x, self.side(x, z), z])
        for s in (0.85,) if coarse else (0.06, 0.45, 0.80, 0.93):
            z = belt + (top - self.crown - belt) * s
            rows.append(np.c_[x, self.side(x, z), z])
        for s in (0.80, 0.0) if coarse else (0.955, 0.88, 0.7, 0.35, 0.0):
            y = self.side(x, top) * s
            rows.append(np.c_[x, y, self.lid(x, y)])
        _both(m, np.stack(rows, 1), "painted_metal", MARKER, flip=True)
        # Dark wheel houses and floor, so that nobody looks through the car.
        for axle in (self.front, self.rear):
            if axle < self.tail:  # the wheels of a lorry stand below its bed
                continue
            high = min(float(self.edges(axle + d)[1]) for d in (-reach, reach)) - 0.03
            m.box((axle, 0, self.sill + 0.06), (2 * reach + 0.02, 2 * (self.wide - 0.24), max(high, 2 * self.radius + 0.03) - self.sill - 0.06), "painted_metal", DARK)
        m.box(((self.nose + self.tail) / 2, 0, self.sill + 0.02), (self.nose - self.tail - 0.35, 2 * (self.wide - 0.12), 0.10), "painted_metal", DARK)

    # Patches on the skin, a few millimetres in front of it

    def on_side(self, m: Mesh, corners, surface: str, colour, off: float = 0.006, cells: int = 5) -> None:
        """corners: (x, z) lower rear, lower front, upper front, upper rear."""
        a, b, c, d = np.array(corners, float)
        s, t = np.meshgrid(np.linspace(0, 1, cells), np.linspace(0, 1, 7), indexing="ij")
        p = (a * (1 - s[..., None]) + b * s[..., None]) * (1 - t[..., None]) + (d * (1 - s[..., None]) + c * s[..., None]) * t[..., None]
        _both(m, np.stack([p[..., 0], self.side(p[..., 0], p[..., 1]) + off, p[..., 1]], 2), surface, colour)

    def on_lid(self, m: Mesh, x0: float, x1: float, wide0: float, wide1: float, surface: str, colour, off: float = 0.008) -> None:
        """Across the car between two places, wide0 and wide1 as shares of the width there."""
        s, t = np.meshgrid(np.linspace(0, 1, 6), np.linspace(-1, 1, 9), indexing="ij")
        x = x0 + (x1 - x0) * s
        _, _, top = self.edges(x)
        y = self.side(x, top) * (wide0 + (wide1 - wide0) * s) * t
        slope = np.gradient(self.lid(x, y), axis=0) / np.gradient(x, axis=0)
        long = np.sqrt(1 + slope**2)
        _grid(m, np.stack([x - slope / long * off, y, self.lid(x, y) + off / long], 2), surface, colour)

    def on_end(self, m: Mesh, way: int, y0: float, y1: float, z0: float, z1: float, surface: str, colour, off: float = 0.008, slant: float = 0.0) -> None:
        """On the nose (way 1) or the tail (-1) between two shares of the width. slant raises the outer end."""
        s, t = np.meshgrid(np.linspace(0, 1, 9), np.linspace(0, 1, 3), indexing="ij")
        share = y0 + (y1 - y0) * s
        z = z0 + (z1 - z0) * t + slant * s
        # Where the skin has this width at this height: found on the bend.
        bend = np.linspace(self.nose - self.round, self.nose, 300) if way > 0 else np.linspace(self.tail + self.round, self.tail, 300)
        x, y = np.zeros_like(z), np.zeros_like(z)
        for k in np.ndindex(z.shape):
            wide = self.side(bend, np.minimum(z[k], self.edges(bend)[2]))
            y[k] = share[k] * wide.max()
            x[k] = np.interp(-y[k], -wide, bend)
        points = np.stack([x + way * off, y + off * share, z], 2)
        _grid(m, points, surface, colour, flip=way < 0)
        _grid(m, points * (1, -1, 1), surface, colour, flip=way > 0)


def wheel(m: Mesh, x: float, y: float, radius: float, width: float, out: int, spokes: int = 7, coarse: bool = False) -> None:
    """A tyre with a rim. out is the side it shows, 1 or -1."""
    n = 12 if coarse else 28
    turn = np.linspace(0, 2 * np.pi, n + 1)
    ring = lambda r, d: np.stack([x + r * np.cos(turn), np.full(n + 1, y + out * d), radius + r * np.sin(turn)], 1)
    h, rim = width / 2, radius * 0.66
    _grid(m, np.stack([ring(rim, -h * 0.9), ring(radius * 0.94, -h), ring(radius, -h * 0.72), ring(radius, h * 0.72), ring(radius * 0.94, h), ring(rim * 1.04, h * 0.93)]), "painted_metal", RUBBER, flip=out > 0)
    if coarse:
        _grid(m, np.stack([ring(rim * 1.04, h * 0.93), ring(0.0, h * 0.7)]), "painted_metal", (0.25, 0.25, 0.26), flip=out > 0)
        return
    _grid(m, np.stack([ring(rim * 1.04, h * 0.93), ring(rim, h * 0.95), ring(rim * 0.95, h * 0.55)]), METAL, STEEL, flip=out > 0)
    _grid(m, np.stack([ring(rim * 0.97, h * 0.10), ring(0.0, h * 0.10)]), "painted_metal", DARK, flip=out > 0)
    a = np.linspace(0, 2 * np.pi, spokes, endpoint=False)
    at = lambda r, angle, d: np.stack([x + r * np.cos(angle), np.full(len(angle), y + out * d), radius + r * np.sin(angle)], 1)
    broad = np.pi / spokes * 0.52
    v = np.concatenate([at(rim * 0.12, a - 1.2, h * 0.62), at(rim * 0.12, a + 1.2, h * 0.62), at(rim * 0.96, a + broad * 0.7, h * 0.80), at(rim * 0.96, a - broad * 0.7, h * 0.80)])
    i = np.arange(spokes)
    face = np.concatenate([np.c_[i, i + spokes, i + 2 * spokes], np.c_[i, i + 2 * spokes, i + 3 * spokes]])
    m.add(v, face if out < 0 else face[:, ::-1], METAL, STEEL)
    m.add(v - np.array([0, out * h * 0.4, 0]), face if out < 0 else face[:, ::-1], METAL, (0.2, 0.2, 0.2))
    _grid(m, np.stack([ring(rim * 0.17, h * 0.60), ring(rim * 0.15, h * 0.70), ring(0.0, h * 0.70)]), METAL, STEEL, flip=out > 0)


def _seam(m: Mesh, body: Body, x0: float, x1: float, z0: float, z1: float) -> None:
    body.on_side(m, [(x0 - 0.004, z0), (x0 + 0.004, z0), (x1 + 0.004, z1), (x1 - 0.004, z1)], "painted_metal", DARK, 0.004, 2)


def _mirror(m: Mesh, body: Body, x: float, z: float) -> None:
    y = float(body.side(x, z))
    t = np.linspace(0, 2 * np.pi, 11)
    rows = [np.c_[x + 0.05 - d + 0.02 * np.cos(t) * size, y + 0.13 + 0.10 * np.cos(t) * size, z + 0.09 + 0.065 * np.sin(t) * size] for d, size in ((0.10, 0.94), (0.07, 1.0), (0.02, 0.9), (0.0, 0.5), (-0.005, 0.0))]
    _both(m, np.stack(rows), "painted_metal", MARKER, flip=True)
    _both(m, np.stack([rows[0], np.repeat(rows[0].mean(0)[None], 11, 0)]), "glass", (0.30, 0.32, 0.33))
    for side in (1, -1):
        m.beam((x, side * (y - 0.02), z), (x, side * (y + 0.07), z + 0.05), 0.05, 0.03, "painted_metal", PLASTIC)


def _car(m: Mesh, body: Body, windows, screen, back, lights, doors, coarse: bool, grille: float = 0.36) -> Mesh:
    """What all cars share. windows: outlines on the side; screen, back: (x0, x1) on the lid; lights: heights of the lamps."""
    body.skin(m, coarse)
    for corners in windows:
        body.on_side(m, corners, "glass", PANE, 0.005)
    body.on_lid(m, screen[1], screen[0], 0.90, 0.92, "glass", PANE)
    if back:
        body.on_lid(m, back[1], back[0], 0.86, 0.80, "glass", PANE)
    low, high = lights
    body.on_end(m, 1, 0.52, 0.985, low, low + 0.13, "glass", LENS, 0.010, 0.045)
    body.on_end(m, -1, 0.55, 0.985, high, high + 0.15, "lamp", RED, 0.010, 0.02)
    body.on_end(m, 1, 0.0, 0.46, low + 0.01, low + 0.11, "painted_metal", DARK, 0.006)
    body.on_end(m, 1, 0.0, 0.70, body.sill + 0.12, body.sill + 0.25, "painted_metal", DARK, 0.006)
    for way, z in ((1, grille), (-1, high - 0.10)):
        x = (body.nose + 0.018) if way > 0 else body.tail - 0.018
        m.box((x, 0, z), (0.02, 0.36, 0.16), "painted_metal", PLATE)
    for s in (body.front, body.rear):
        for out in (1, -1):
            wheel(m, s, out * (body.wide - 0.115), body.radius, 0.205, out, coarse=coarse)
    if coarse:
        return m
    body.on_end(m, -1, 0.0, 0.86, body.sill + 0.10, body.sill + 0.24, "painted_metal", PLASTIC, 0.006)
    body.on_end(m, 1, 0.74, 0.90, body.sill + 0.14, body.sill + 0.21, "glass", (0.35, 0.35, 0.34), 0.010)
    for x0, x1, z0, z1 in doors:
        _seam(m, body, x0, x1, z0, z1)
    _seam(m, body, body.front - body.radius - 0.10, body.front - body.radius - 0.10, body.sill + 0.05, body.sill + 0.06)
    for x in (doors[1][0] + 0.12, doors[2][0] + 0.12):
        z = float(body.edges(x)[1]) - 0.11
        body.on_side(m, [(x, z), (x + 0.20, z), (x + 0.20, z + 0.035), (x, z + 0.03)], "painted_metal", PLASTIC, 0.004, 2)
        y = float(body.side(x + 0.1, z)) + 0.02
        for s in (1, -1):
            m.beam((x + 0.01, s * y, z + 0.02), (x + 0.19, s * y, z + 0.02), 0.022, 0.026, "painted_metal", MARKER)
    _mirror(m, body, windows[0][1][0] - 0.16, float(body.edges(windows[0][1][0] - 0.16)[1]) + 0.01)
    # Rubber along the windows and the lower edge of black plastic
    a, b = windows[-1][0], windows[0][1]
    body.on_side(m, [(a[0], a[1] - 0.022), (b[0], b[1] - 0.022), b, a], "painted_metal", DARK, 0.007, 12)
    front, rear = body.front - body.radius - 0.07, body.rear + body.radius + 0.07
    body.on_side(m, [(rear, body.sill), (front, body.sill), (front, body.sill + 0.085), (rear, body.sill + 0.085)], "painted_metal", PLASTIC, 0.005, 8)
    for s in (1, -1):  # wipers
        m.beam((screen[1] + 0.04, s * 0.35 - 0.1, float(body.lid(screen[1] + 0.04, 0.3)) + 0.012), (screen[1] - 0.16, s * 0.35 + 0.42 * 0.5, float(body.lid(screen[1] - 0.16, 0.3)) + 0.02), 0.012, 0.012, "painted_metal", DARK)
    return m


def sedan(coarse: bool = False) -> Mesh:
    body = Body(top=[(-2.28, 0.93), (-1.72, 1.03), (-0.95, 1.40), (-0.2, 1.46), (0.35, 1.42), (1.12, 0.98), (2.0, 0.80), (2.28, 0.66)], belt=[(-2.28, 0.90), (-1.2, 0.93), (1.1, 0.86), (2.28, 0.62)],
                wide=0.90, roof=0.60, front=1.36, rear=-1.33)
    return _car(Mesh(), body, [[(-0.16, 0.925), (0.98, 0.90), (0.36, 1.345), (-0.12, 1.365)], [(-1.02, 0.945), (-0.26, 0.925), (-0.22, 1.368), (-0.74, 1.345)], [(-1.42, 0.965), (-1.09, 0.95), (-0.83, 1.32), (-0.98, 1.27)]],
                (0.42, 1.04), (-1.62, -0.98), (0.60, 0.74), [(0.92, 0.98, 0.34, 0.87), (-0.21, -0.21, 0.30, 1.38), (-1.02, -1.05, 0.62, 0.93)], coarse)


def hatch(coarse: bool = False) -> Mesh:
    body = Body(top=[(-1.98, 0.96), (-1.80, 1.12), (-1.42, 1.45), (-0.3, 1.52), (0.35, 1.47), (1.10, 1.00), (1.75, 0.84), (1.98, 0.70)], belt=[(-1.98, 0.95), (-1.2, 0.98), (1.1, 0.88), (1.98, 0.66)],
                wide=0.86, roof=0.60, front=1.24, rear=-1.26, radius=0.30, round=0.48)
    return _car(Mesh(), body, [[(-0.20, 0.965), (0.98, 0.93), (0.36, 1.395), (-0.15, 1.42)], [(-1.05, 0.99), (-0.30, 0.965), (-0.25, 1.42), (-0.92, 1.415)], [(-1.55, 1.05), (-1.12, 1.0), (-0.99, 1.405), (-1.30, 1.36)]],
                (0.42, 1.03), (-1.83, -1.49), (0.63, 0.86), [(0.92, 0.98, 0.34, 0.89), (-0.25, -0.25, 0.30, 1.43), (-1.06, -1.09, 0.62, 0.97)], coarse)


def suv(coarse: bool = False) -> Mesh:
    body = Body(top=[(-2.18, 1.02), (-2.02, 1.18), (-1.72, 1.58), (-0.5, 1.69), (0.30, 1.65), (1.05, 1.13), (1.95, 0.98), (2.20, 0.82)], belt=[(-2.18, 1.03), (-1.2, 1.09), (1.05, 1.02), (2.20, 0.78)],
                wide=0.92, roof=0.65, front=1.36, rear=-1.30, radius=0.355, sill=0.27, round=0.48)
    return _car(Mesh(), body, [[(-0.18, 1.085), (0.94, 1.065), (0.33, 1.565), (-0.13, 1.59)], [(-1.06, 1.11), (-0.28, 1.085), (-0.23, 1.592), (-0.95, 1.57)], [(-1.80, 1.17), (-1.13, 1.12), (-1.02, 1.56), (-1.52, 1.50)]],
                (0.37, 0.98), (-2.03, -1.76), (0.74, 0.98), [(0.88, 0.94, 0.42, 1.02), (-0.23, -0.23, 0.38, 1.60), (-1.07, -1.10, 0.70, 1.08)], coarse, 0.46)


def van(coarse: bool = False) -> Mesh:
    """The box on small wheels that brings goods to every shop."""
    body = Body(top=[(-2.18, 1.72), (-2.10, 1.84), (-1.0, 1.90), (0.95, 1.87), (1.30, 1.78), (1.96, 1.12), (2.12, 0.98), (2.18, 0.80)], belt=[(-2.18, 1.02), (1.2, 1.00), (1.9, 0.96), (2.18, 0.76)],
                wide=0.845, roof=0.72, front=1.36, rear=-1.28, radius=0.29, round=0.34, crown=0.04)
    m = _car(Mesh(), body, [[(0.42, 1.05), (1.66, 1.05), (1.20, 1.66), (0.46, 1.70)], [(-0.75, 1.07), (0.30, 1.05), (0.34, 1.70), (-0.71, 1.70)], [(-1.98, 1.09), (-0.87, 1.07), (-0.83, 1.70), (-1.90, 1.69)]],
             (1.28, 1.92), None, (0.66, 0.86), [(1.50, 1.62, 0.34, 1.0), (0.38, 0.38, 0.30, 1.76), (-0.81, -0.81, 0.30, 1.76)], coarse)
    body.on_end(m, -1, 0.0, 0.84, 1.14, 1.62, "glass", PANE, 0.012)
    return m


def truck(coarse: bool = False) -> Mesh:
    """The small lorry of every market and building site."""
    cab = Body(top=[(0.62, 1.76), (0.75, 1.83), (1.35, 1.86), (1.62, 1.80), (2.10, 1.14), (2.24, 1.02), (2.30, 0.80)], belt=[(0.62, 1.05), (1.9, 1.02), (2.30, 0.78)],
               wide=0.82, roof=0.70, front=1.42, rear=-9.0, radius=0.29, sill=0.30, round=0.26, crown=0.04)
    cab.tail = 0.62
    m = Mesh()
    cab.skin(m, coarse)
    cab.on_side(m, [(0.80, 1.09), (1.86, 1.09), (1.52, 1.68), (0.84, 1.70)], "glass", PANE, 0.005)
    cab.on_lid(m, 2.07, 1.62, 0.90, 0.92, "glass", PANE)
    cab.on_end(m, 1, 0.62, 0.985, 0.70, 0.84, "glass", LENS, 0.010)
    cab.on_end(m, 1, 0.0, 0.92, 0.42, 0.60, "painted_metal", PLASTIC, 0.008)
    m.box((2.325, 0, 0.44), (0.02, 0.36, 0.16), "painted_metal", PLATE)
    m.box((0.70, 0, 0.62), (0.10, 1.45, 1.05), "painted_metal", MARKER)
    m.box((-0.82, 0, 0.66), (2.94, 1.64, 0.09), "painted_metal", MARKER)
    m.box((-0.82, 0, 0.752), (2.86, 1.56, 0.012), "painted_metal", (0.10, 0.095, 0.085))
    for s in (1, -1):
        m.box((-0.82, s * 0.81, 0.75), (2.94, 0.035, 0.36), "painted_metal", MARKER)
        m.box((-0.82, s * 0.835, 1.075), (2.94, 0.03, 0.035), "painted_metal", MARKER)
        for x in (-2.26, -1.28, -0.34, 0.62):
            m.box((x, s * 0.835, 0.70), (0.05, 0.04, 0.40), "painted_metal", MARKER)
        m.box((-2.30, s * 0.62, 0.58), (0.03, 0.26, 0.11), "lamp", RED)
        m.box((-1.6, s * 0.70, 0.40), (0.04, 0.10, 0.22), "painted_metal", PLASTIC)
    m.box((-2.27, 0, 0.75), (0.035, 1.62, 0.36), "painted_metal", MARKER)
    m.box((0.62, 0, 0.75), (0.035, 1.62, 0.50), "painted_metal", MARKER)
    for s in (0.42, -0.42):
        m.box((-0.8, s, 0.46), (3.0, 0.07, 0.17), "painted_metal", DARK)
    m.box((-0.2, -0.60, 0.36), (0.75, 0.34, 0.26), "painted_metal", PLASTIC)
    m.box((-2.31, 0.05, 0.42), (0.02, 0.34, 0.15), "painted_metal", PLATE)
    for x in (1.42, -1.25):
        for out in (1, -1):
            wheel(m, x, out * 0.70, 0.29, 0.18, out, coarse=coarse)
    if not coarse:
        _seam(m, cab, 0.78, 0.78, 0.40, 1.74)
        _mirror(m, cab, 1.80, 1.12)
    return m


def minibus(coarse: bool = False) -> Mesh:
    """The white bus with some twenty seats that universities and factories send round their grounds."""
    body = Body(top=[(-3.45, 2.42), (-3.36, 2.56), (-2.4, 2.62), (2.45, 2.62), (2.92, 2.50), (3.30, 1.52), (3.42, 1.20), (3.46, 0.80)], belt=[(-3.45, 1.32), (2.9, 1.30), (3.3, 1.18), (3.46, 0.78)],
                wide=1.01, roof=0.90, front=2.62, rear=-1.72, radius=0.37, sill=0.36, round=0.36, crown=0.07)
    m = Mesh()
    body.skin(m, coarse)
    panes = [(-3.12, -2.36), (-2.30, -1.36), (-1.30, -0.36), (-0.30, 0.60), (0.66, 1.36)]
    for x0, x1 in panes:
        body.on_side(m, [(x0, 1.38), (x1, 1.38), (x1, 2.16), (x0, 2.16)], "glass", PANE, 0.006)
    body.on_side(m, [(2.16, 1.32), (3.02, 1.28), (2.74, 2.12), (2.16, 2.15)], "glass", PANE, 0.006)
    body.on_lid(m, 3.29, 2.90, 0.95, 0.95, "glass", PANE)
    body.on_end(m, -1, 0.0, 0.80, 1.42, 2.16, "glass", PANE, 0.010)
    body.on_end(m, 1, 0.60, 0.97, 0.86, 1.02, "glass", LENS, 0.012)
    body.on_end(m, 1, 0.0, 0.52, 0.86, 1.00, "painted_metal", DARK, 0.008)
    body.on_end(m, 1, 0.0, 0.88, 0.44, 0.62, "painted_metal", (0.40, 0.40, 0.39), 0.014)
    body.on_end(m, -1, 0.80, 0.98, 0.80, 1.16, "lamp", RED, 0.012)
    body.on_end(m, -1, 0.0, 0.92, 0.42, 0.62, "painted_metal", (0.40, 0.40, 0.39), 0.014)
    m.box((3.485, 0, 0.50), (0.02, 0.36, 0.16), "painted_metal", PLATE)
    m.box((-3.475, 0, 0.72), (0.02, 0.36, 0.16), "painted_metal", PLATE)
    m.box((-0.9, 0, 2.60), (1.9, 1.25, 0.16), "painted_metal", (0.55, 0.55, 0.53))  # the cooler on the roof
    for x in (body.front, body.rear):
        for out in (1, -1):
            wheel(m, x, out * 0.88, body.radius, 0.22, out, spokes=6, coarse=True)
    if coarse:
        return m
    for x in (1.42, 2.08):  # the folding door on the right and the driver's door on the left
        _seam(m, body, x, x, 0.42, 2.24)
    body.on_side(m, [(1.47, 0.62), (2.03, 0.62), (2.03, 2.18), (1.47, 2.18)], "glass", PANE, 0.005)
    body.on_side(m, [(1.725, 0.50), (1.775, 0.50), (1.775, 2.24), (1.725, 2.24)], "painted_metal", MARKER, 0.010, 2)
    body.on_side(m, [(-3.30, 0.86), (3.20, 0.86), (3.20, 0.90), (-3.30, 0.90)], "painted_metal", (0.30, 0.31, 0.32), 0.006, 14)
    for a, b in zip(panes[:-1], panes[1:]):
        body.on_side(m, [(a[1], 1.38), (b[0], 1.38), (b[0], 2.16), (a[1], 2.16)], "painted_metal", DARK, 0.005, 2)
    for s in (1, -1):
        m.beam((3.05, s * 0.93, 2.10), (3.34, s * 1.14, 2.02), 0.025, 0.025, "painted_metal", PLASTIC)
        m.box((3.34, s * 1.16, 1.62), (0.07, 0.20, 0.40), "painted_metal", PLASTIC)
        m.beam((3.30, s * 0.30 - 0.1, 1.56), (3.10, s * 0.30 + 0.3, 2.02), 0.012, 0.012, "painted_metal", DARK)
    return m


# ---------------------------------------------------------------- scooters

def _hull(m: Mesh, path, sizes, surface: str, colour, power: float = 2.6, n: int = 14, y: float = 0.0) -> None:
    """A rounded hull along points (x, z), y beside the middle. sizes: half the width and half the thickness at each point."""
    p, size = np.array(path, float), np.array(sizes, float)
    fine = np.linspace(0, len(p) - 1, (len(p) - 1) * 3 + 1)
    at = lambda v: np.stack([np.interp(fine, np.arange(len(p)), v[:, k]) for k in range(2)], 1)
    p, size = at(p), at(size)
    way = np.gradient(p, axis=0)
    way /= np.maximum(np.linalg.norm(way, axis=1, keepdims=True), 1e-9)
    t = np.linspace(0, 2 * np.pi, n + 1)
    round_ = lambda v: np.sign(v) * np.abs(v) ** (2 / power)
    c, s = round_(np.cos(t)), round_(np.sin(t))
    rows = np.stack([p[:, None, 0] - way[:, None, 1] * size[:, None, 1] * s, y + size[:, None, 0] * c, p[:, None, 1] + way[:, None, 0] * size[:, None, 1] * s], 2)
    caps = [np.repeat(rows[i].mean(0)[None, None], n + 1, 1) for i in (0, -1)]
    _grid(m, np.concatenate([caps[0], rows, caps[1]]), surface, colour)


def scooter(coarse: bool = False) -> Mesh:
    m = Mesh()
    n = 8 if coarse else 14
    for x, wide in ((-0.60, 0.115), (0.64, 0.10)):
        for out in (1, -1):
            wheel(m, x, 0.0, 0.225, wide, out, spokes=5, coarse=True)
        if not coarse:
            turn = np.linspace(0, 2 * np.pi, 21)
            for out in (1, -1):
                ring = lambda r, d: np.stack([x + r * np.cos(turn), np.full(21, out * d), 0.225 + r * np.sin(turn)], 1)
                _grid(m, np.stack([ring(0.15, wide * 0.50), ring(0.125, wide * 0.47), ring(0.05, wide * 0.36), ring(0.0, wide * 0.50)]), METAL, (0.35, 0.35, 0.36), flip=out > 0)
    # Rear body with the seat, floor board, leg shield, front mudguard and head
    _hull(m, [(-0.93, 0.70), (-0.72, 0.66), (-0.42, 0.55), (-0.20, 0.44), (-0.13, 0.30)], [(0.07, 0.05), (0.135, 0.11), (0.165, 0.15), (0.15, 0.13), (0.13, 0.05)], "painted_metal", MARKER, n=n)
    _hull(m, [(-0.86, 0.80), (-0.55, 0.80), (-0.25, 0.755), (-0.08, 0.70)], [(0.10, 0.035), (0.145, 0.055), (0.15, 0.055), (0.09, 0.035)], "painted_metal", PLASTIC, 2.4, n)
    _hull(m, [(-0.30, 0.27), (0.05, 0.255), (0.32, 0.27), (0.42, 0.34)], [(0.15, 0.045), (0.165, 0.04), (0.16, 0.045), (0.14, 0.04)], "painted_metal", PLASTIC, 3.5, n)
    _hull(m, [(0.36, 0.30), (0.45, 0.52), (0.435, 0.75), (0.40, 0.93)], [(0.15, 0.045), (0.205, 0.055), (0.20, 0.07), (0.10, 0.05)], "painted_metal", MARKER, 3.0, n)
    _hull(m, [(0.88, 0.40), (0.78, 0.475), (0.62, 0.50), (0.46, 0.44)], [(0.045, 0.012), (0.066, 0.02), (0.07, 0.025), (0.06, 0.02)], "painted_metal", MARKER, 2.2, n)
    _hull(m, [(0.33, 0.98), (0.42, 1.00), (0.50, 0.95), (0.525, 0.88)], [(0.09, 0.04), (0.15, 0.075), (0.13, 0.07), (0.07, 0.04)], "painted_metal", MARKER, 2.2, n)
    m.beam((0.64, -0.055, 0.225), (0.50, -0.045, 0.70), 0.035, 0.035, METAL, (0.35, 0.35, 0.35))
    m.beam((0.36, -0.30, 1.035), (0.36, 0.30, 1.035), 0.028, 0.028, "painted_metal", RUBBER)
    _hull(m, [(0.505, 0.885), (0.575, 0.90)], [(0.075, 0.045), (0.06, 0.035)], "glass", LENS, 2.2, n)
    _hull(m, [(-0.955, 0.665), (-0.90, 0.69)], [(0.075, 0.03), (0.08, 0.035)], "lamp", RED, 2.4, n)
    m.box((-0.935, 0, 0.44), (0.012, 0.21, 0.13), "painted_metal", PLATE)
    if coarse:
        return m
    m.beam((-0.88, 0, 0.60), (-0.95, 0, 0.45), 0.10, 0.02, "painted_metal", PLASTIC)
    _hull(m, [(-0.86, 0.30), (-0.60, 0.285), (-0.28, 0.24)], [(0.045, 0.05), (0.05, 0.055), (0.025, 0.03)], METAL, (0.12, 0.12, 0.12), 2.0, 10)  # drive and silencer
    path = np.array([[-0.92, -0.16, 0.34], [-0.45, -0.15, 0.27]])
    m.beam(path[0], path[1], 0.085, 0.10, METAL, (0.16, 0.16, 0.165))
    m.beam((-0.60, 0.11, 0.24), (-0.28, 0.12, 0.27), 0.05, 0.13, "painted_metal", (0.10, 0.10, 0.105))
    for s in (1, -1):
        m.beam((-0.62, s * 0.10, 0.26), (-0.74, s * 0.10, 0.58), 0.035, 0.035, METAL, (0.35, 0.35, 0.35))
        m.beam((0.37, s * 0.20, 1.05), (0.335, s * 0.27, 1.20), 0.012, 0.012, "painted_metal", RUBBER)
        _hull(m, [(0.315, 1.22), (0.335, 1.225), (0.355, 1.23)], [(0.054, 0.041), (0.055, 0.042), (0.03, 0.02)], "painted_metal", RUBBER, 2.2, 12, s * 0.30)
        _hull(m, [(0.311, 1.219), (0.314, 1.22)], [(0.048, 0.035), (0.048, 0.035)], "glass", (0.34, 0.37, 0.40), 2.2, 12, s * 0.30)
        m.box((-0.90, s * 0.115, 0.625), (0.03, 0.05, 0.035), "glass", AMBER)
        m.box((0.51, s * 0.115, 0.80), (0.03, 0.05, 0.04), "glass", AMBER)
        m.beam((0.42, s * 0.16, 1.03), (0.435, s * 0.31, 1.025), 0.012, 0.02, METAL, (0.35, 0.35, 0.35))
        m.beam((0.36, s * 0.22, 1.035), (0.36, s * 0.335, 1.035), 0.042, 0.042, "painted_metal", RUBBER)
    m.beam((-0.05, 0.12, 0.22), (-0.20, 0.20, 0.02), 0.02, 0.02, METAL, (0.25, 0.25, 0.25))  # the stand it leans on
    m.beam((-0.88, -0.10, 0.80), (-0.98, 0.0, 0.83), 0.022, 0.022, METAL, (0.35, 0.35, 0.35))
    m.beam((-0.88, 0.10, 0.80), (-0.98, 0.0, 0.83), 0.022, 0.022, METAL, (0.35, 0.35, 0.35))
    return m


# ---------------------------------------------------------------- bicycles

def _tyre(m: Mesh, x: float, coarse: bool, radius: float = 0.33) -> None:
    """A narrow wheel with a bright rim and thin spokes."""
    n = 10 if coarse else 26
    turn = np.linspace(0, 2 * np.pi, n + 1)
    ring = lambda r, d: np.stack([x + r * np.cos(turn), np.full(n + 1, d), radius + r * np.sin(turn)], 1)
    for out in (1, -1):
        if coarse:
            _grid(m, np.stack([ring(radius - 0.05, out * 0.018), ring(radius, out * 0.018)]), "painted_metal", (0.05, 0.05, 0.052), flip=out > 0)
            continue
        _grid(m, np.stack([ring(radius - 0.052, out * 0.004), ring(radius - 0.050, out * 0.012), ring(radius - 0.034, out * 0.013)]), METAL, (0.34, 0.34, 0.35), flip=out > 0)
        _grid(m, np.stack([ring(radius - 0.034, out * 0.013), ring(radius - 0.014, out * 0.019), ring(radius, 0.0)]), "painted_metal", RUBBER, flip=out > 0)
    if coarse:
        return
    for a in np.linspace(0, 2 * np.pi, 14, endpoint=False):
        u, v = np.array([np.cos(a), 0, np.sin(a)]), np.array([-np.sin(a), 0, np.cos(a)]) * 0.0022
        hub, rim = np.array([x, 0, radius]) + u * 0.02, np.array([x, 0, radius]) + u * (radius - 0.045)
        m.add([hub - v, rim - v, rim + v, hub + v], [[0, 1, 2], [0, 2, 3], [2, 1, 0], [3, 2, 0]], METAL, (0.40, 0.40, 0.41))
    m.beam((x, -0.05, radius), (x, 0.05, radius), 0.04, 0.04, METAL, (0.35, 0.35, 0.36))


def _guard(m: Mesh, x: float, start: float, end: float, colour, coarse: bool, wide: float = 0.028) -> None:
    """A mudguard over a wheel, between two angles in degrees."""
    a = np.radians(np.linspace(start, end, 4 if coarse else 10))
    rows = [np.stack([x + r * np.cos(a), np.full(len(a), y), 0.33 + r * np.sin(a)], 1) for r, y in ((0.345, wide), (0.362, 0.0), (0.345, -wide))]
    for flip in (False, True):
        _grid(m, np.stack(rows), "painted_metal", colour, flip=flip)


def _basket(m: Mesh, x: float, z: float, coarse: bool, colour=(0.05, 0.05, 0.052)) -> None:
    """A wire basket in front of the handlebar."""
    if coarse:
        m.box((x, 0, z), (0.24, 0.30, 0.21), "painted_metal", (0.10, 0.10, 0.10))
        return
    low, high = np.array([[-0.11, -0.13], [0.11, -0.13], [0.11, 0.13], [-0.11, 0.13]]), np.array([[-0.14, -0.17], [0.16, -0.17], [0.16, 0.17], [-0.14, 0.17]])
    at = lambda k, t, h: np.array([x, 0, z]) + np.array([*((low[k] * (1 - t) + low[(k + 1) % 4] * t) * (1 - h) + (high[k] * (1 - t) + high[(k + 1) % 4] * t) * h), 0.22 * h])
    for h in (0.0, 0.33, 0.66, 1.0):
        for k in range(4):
            m.beam(at(k, 0, h), at(k, 1, h), 0.012 if h == 1 else 0.007, 0.012 if h == 1 else 0.007, "painted_metal", colour)
    for k in range(4):
        for t in (0.0, 0.25, 0.5, 0.75):
            m.beam(at(k, t, 0), at(k, t, 1), 0.006, 0.006, "painted_metal", colour)
    for flip in (1, -1):
        m.add([at(k, 0, 0) for k in range(4)], [[0, 1, 2], [0, 2, 3]] if flip > 0 else [[2, 1, 0], [3, 2, 0]], "painted_metal", colour)


def bicycle(coarse: bool = False) -> Mesh:
    """A plain town bicycle on its stand: low frame, basket, carrier, mudguards."""
    m = Mesh()
    rear, front, crank, seat, head = np.array([-0.53, 0, 0.33]), np.array([0.55, 0, 0.33]), np.array([-0.08, 0, 0.29]), np.array([-0.24, 0, 0.80]), np.array([0.37, 0, 0.86])
    for x in (rear[0], front[0]):
        _tyre(m, x, coarse)
    if coarse:  # the lines that one sees from afar
        for a, b, wide in ((crank, seat, 0.03), (crank, head - (0, 0, 0.12), 0.036), (seat - (-0.05, 0, 0.27), head - (0, 0, 0.05), 0.03), (crank, rear, 0.03), (head, front, 0.036)):
            m.beam(a, b, wide, wide, "painted_metal", MARKER)
        m.beam((-0.38, 0, 0.83), (-0.12, 0, 0.83), 0.14, 0.05, "painted_metal", PLASTIC)
        m.beam((0.28, -0.28, 1.01), (0.28, 0.28, 1.01), 0.03, 0.03, "painted_metal", (0.12, 0.12, 0.12))
        _basket(m, 0.52, 0.80, coarse)
        return m
    _guard(m, rear[0], 60, 200, (0.33, 0.33, 0.34), coarse)
    _guard(m, front[0], 35, 150, (0.33, 0.33, 0.34), coarse)
    tube = lambda a, b, w=0.03, colour=MARKER, surface="painted_metal": m.beam(a, b, w, w, surface, colour)
    tube(crank, seat - (0, 0, 0.12)); tube(crank, head - (-0.03, 0, 0.17), 0.036); tube(seat - (-0.05, 0, 0.27), head - (0, 0, 0.05), 0.030); tube(head - (-0.035, 0, 0.22), head, 0.036)
    for y in (0.045, -0.045):
        tube(crank + (0, y * 0.6, 0), rear + (0, y, 0), 0.016); tube(seat + (0.03, y * 0.4, -0.2), rear + (0, y, 0), 0.014)
        tube(head + (0.035, y, -0.24), front + (0, y, 0), 0.018)
    tube(seat - (0, 0, 0.12), seat, 0.024, STEEL, METAL)
    _hull(m, [(-0.38, 0.84), (-0.26, 0.845), (-0.10, 0.83)], [(0.085, 0.03), (0.075, 0.035), (0.02, 0.018)], "painted_metal", PLASTIC, 2.2, 12)
    tube(head, (0.33, 0, 1.00), 0.024, STEEL, METAL)
    for s in (1, -1):
        m.beam((0.33, 0, 1.00), (0.33, s * 0.17, 1.03), 0.022, 0.022, METAL, STEEL)
        m.beam((0.33, s * 0.17, 1.03), (0.20, s * 0.28, 1.02), 0.022, 0.022, METAL, STEEL)
        m.beam((0.24, s * 0.246, 1.025), (0.13, s * 0.31, 1.01), 0.033, 0.033, "painted_metal", RUBBER)
    _basket(m, 0.52, 0.80, coarse)
    for y in (0.055, -0.055):
        m.beam((-0.30, y, 0.70), (-0.74, y, 0.70), 0.010, 0.010, METAL, (0.33, 0.33, 0.34))
        m.beam((-0.70, y, 0.70), (rear[0], y, 0.33), 0.009, 0.009, METAL, (0.33, 0.33, 0.34))
    for x in (-0.38, -0.50, -0.62, -0.74):
        m.beam((x, -0.055, 0.70), (x, 0.055, 0.70), 0.009, 0.009, METAL, (0.33, 0.33, 0.34))
    turn = np.linspace(0, 2 * np.pi, 15)
    for flip in (False, True):
        _grid(m, np.stack([np.stack([crank[0] + r * np.cos(turn), np.full(15, -0.055), crank[2] + r * np.sin(turn)], 1) for r in (0.092, 0.05)]), METAL, (0.20, 0.20, 0.21), flip=flip)
    m.beam((crank[0], -0.05, crank[2] + 0.06), (rear[0], -0.05, 0.36), 0.008, 0.004, "painted_metal", DARK)
    for s in (1, -1):
        m.beam(crank + (0, s * 0.07, 0), crank + (s * 0.14, s * 0.085, -s * 0.09), 0.016, 0.022, METAL, STEEL)
        m.box((*(crank + (s * 0.14, s * 0.13, 0))[:2], crank[2] - s * 0.09 - 0.01), (0.09, 0.08, 0.02), "painted_metal", PLASTIC)
    m.beam((-0.50, 0.05, 0.30), (-0.42, 0.20, 0.0), 0.016, 0.016, METAL, (0.33, 0.33, 0.34))
    m.box((-0.76, 0, 0.60), (0.012, 0.06, 0.04), "painted_metal", RED)
    m.lathe((0.545, 0, 0.70), [(0.0, 0.0), (0.033, 0.0), (0.033, 0.05), (0.0, 0.06)], "painted_metal", DARK, segments=10)
    return m


def dock(coarse: bool = False) -> Mesh:
    """The post that a rental bicycle is locked to, at the front wheel."""
    m = Mesh()
    m.box((0.98, 0, 0.0), (0.30, 0.20, 0.06), "painted_metal", (0.25, 0.25, 0.26))
    m.beam((1.02, 0, 0.0), (0.98, 0, 0.72), 0.12, 0.10, "painted_metal", (0.42, 0.42, 0.41))
    m.beam((0.99, 0, 0.72), (0.90, 0, 0.86), 0.15, 0.07, "painted_metal", (0.10, 0.10, 0.105))
    if not coarse:
        m.box((0.885, 0, 0.76), (0.012, 0.09, 0.05), "lamp", (0.05, 0.35, 0.12))
    return m


def rental(coarse: bool = False) -> Mesh:
    """A rental bicycle in its dock: one thick low tube, broad mudguards that hide half of the wheels."""
    m = dock(coarse)
    white, sun = (0.60, 0.60, 0.57), (0.60, 0.31, 0.02)
    for x in (-0.50, 0.53):
        _tyre(m, x, coarse, 0.31)
    _guard(m, -0.50, 25, 205, sun, coarse, 0.045)
    _guard(m, 0.53, 25, 165, sun, coarse, 0.045)
    if coarse:
        for a, b, wide in (((-0.46, 0, 0.33), (-0.05, 0, 0.32), 0.09), ((-0.05, 0, 0.32), (0.36, 0, 0.78), 0.08), ((-0.16, 0, 0.32), (-0.30, 0, 0.84), 0.045), ((0.375, 0, 0.72), (0.53, 0, 0.31), 0.08)):
            m.beam(a, b, wide, wide, "painted_metal", white)
        m.beam((-0.44, 0, 0.86), (-0.16, 0, 0.86), 0.15, 0.06, "painted_metal", PLASTIC)
        m.beam((0.26, -0.27, 1.03), (0.26, 0.27, 1.03), 0.03, 0.03, "painted_metal", PLASTIC)
        _basket(m, 0.53, 0.76, coarse)
        return m
    _hull(m, [(-0.46, 0.33), (-0.20, 0.30), (0.05, 0.36), (0.28, 0.58), (0.36, 0.78)], [(0.04, 0.05), (0.05, 0.075), (0.04, 0.06), (0.032, 0.05), (0.03, 0.04)], "painted_metal", white, 2.4, 14)
    m.beam((-0.16, 0, 0.32), (-0.27, 0, 0.72), 0.045, 0.05, "painted_metal", white)
    m.beam((-0.27, 0, 0.70), (-0.30, 0, 0.84), 0.028, 0.028, METAL, STEEL)
    _hull(m, [(-0.44, 0.87), (-0.32, 0.875), (-0.16, 0.86)], [(0.095, 0.035), (0.08, 0.04), (0.025, 0.02)], "painted_metal", PLASTIC, 2.2, 14)
    for y in (0.055, -0.055):
        m.beam((0.375, y, 0.72), (0.53, y, 0.31), 0.024, 0.03, "painted_metal", white)
    m.beam((0.36, 0, 0.74), (0.31, 0, 1.03), 0.035, 0.035, "painted_metal", PLASTIC)
    for s in (1, -1):
        m.beam((0.31, 0, 1.03), (0.22, s * 0.27, 1.05), 0.026, 0.026, "painted_metal", PLASTIC)
    m.box((0.33, 0, 1.03), (0.10, 0.13, 0.05), "painted_metal", PLASTIC)
    _basket(m, 0.53, 0.76, coarse)
    turn = np.linspace(0, 2 * np.pi, 13)
    for flip in (False, True):
        _grid(m, np.stack([np.stack([-0.12 + r * np.cos(turn), np.full(13, -0.07), 0.30 + r * np.sin(turn)], 1) for r in (0.11, 0.0)]), "painted_metal", (0.10, 0.10, 0.105), flip=flip)
    for s in (1, -1):
        m.beam((-0.12, s * 0.08, 0.30), (-0.12 + s * 0.14, s * 0.10, 0.30 - s * 0.09), 0.02, 0.025, METAL, STEEL)
        m.box((-0.12 + s * 0.14, s * 0.145, 0.30 - s * 0.09 - 0.012), (0.09, 0.08, 0.024), "painted_metal", PLASTIC)
    m.box((-0.885, 0, 0.52), (0.03, 0.07, 0.05), "lamp", RED)
    return m


def stand(coarse: bool = False) -> Mesh:
    """A post of green sheet steel with a fork on top, for one electric kick scooter."""
    m, green = Mesh(), (0.055, 0.30, 0.165)
    m.box((0.50, 0, 0.0), (0.42, 0.62, 0.035), "painted_metal", (0.16, 0.16, 0.16))
    m.box((0.60, 0, 0.03), (0.09, 0.17, 0.70), "painted_metal", green)
    m.beam((0.60, 0, 0.72), (0.40, 0, 0.76), 0.24, 0.025, "painted_metal", green)
    if not coarse:
        for s in (1, -1):
            m.beam((0.42, s * 0.085, 0.755), (0.30, s * 0.10, 0.77), 0.07, 0.025, "painted_metal", green)
            m.beam((0.60, s * 0.075, 0.03), (0.44, s * 0.075, 0.03), 0.02, 0.10, "painted_metal", green)
    return m


def escooter(coarse: bool = False) -> Mesh:
    """An electric kick scooter in its stand."""
    m = stand(coarse)
    for x, r in ((-0.62, 0.115), (0.40, 0.125)):
        if coarse:
            _tyre(m, x, True, r)
            continue
        for out in (1, -1):
            wheel(m, x, 0.0, r, 0.055, out, coarse=True)
    m.box((-0.13, 0, 0.12), (0.86, 0.165, 0.075), "painted_metal", PLASTIC)
    m.beam((-0.52, 0, 0.17), (-0.74, 0, 0.25), 0.12, 0.02, "painted_metal", PLASTIC)
    m.beam((0.27, 0, 0.15), (0.35, 0, 0.32), 0.07, 0.05, "painted_metal", PLASTIC)
    m.beam((0.36, 0, 0.24), (0.21, 0, 1.12), 0.055, 0.055, "painted_metal", PLASTIC)
    m.beam((0.21, -0.26, 1.13), (0.21, 0.26, 1.13), 0.035, 0.035, "painted_metal", RUBBER)
    if not coarse:
        m.beam((0.40, 0, 0.125), (0.36, 0, 0.30), 0.09, 0.03, "painted_metal", DARK)
        m.box((0.23, 0, 1.13), (0.07, 0.10, 0.035), "painted_metal", DARK)
        m.beam((0.245, 0.0, 1.02), (0.275, 0.0, 0.86), 0.062, 0.062, "painted_metal", (0.055, 0.30, 0.165))
        m.box((-0.745, 0, 0.20), (0.012, 0.07, 0.035), "lamp", RED)
    return m


def hoop(coarse: bool = False) -> Mesh:
    """A steel hoop in the ground that bicycles are chained to."""
    m = Mesh()
    a = np.linspace(0, np.pi, 4 if coarse else 7)
    path = [(-0.38, 0.0), *((-0.30 - 0.08 * np.cos(t) if t < np.pi / 2 else 0.30 - 0.08 * np.cos(t), 0.72 + 0.08 * np.sin(t)) for t in a), (0.38, 0.0)]
    for (x0, z0), (x1, z1) in zip(path[:-1], path[1:]):
        m.beam((x0, 0, z0), (x1, 0, z1), 0.042, 0.042, METAL, (0.42, 0.42, 0.43))
    return m
