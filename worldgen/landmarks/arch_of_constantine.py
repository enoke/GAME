"""The Arch of Constantine, west of the Colosseum. Place and direction come from the map, sizes from published measurements."""

from __future__ import annotations

import numpy as np

from ..mesh import Mesh
from .colosseum import Builder, entablature

NAME = "君士坦丁凱旋門"
POSITION = (41.8897621, 12.4906667)
FLOODLIGHT = 0.5
SOURCES = [
    {"source": "OpenStreetMap", "license": "ODbL 1.0", "credit": "© OpenStreetMap contributors", "url": "https://www.openstreetmap.org/way/23590989"},
    {"source": "Wikipedia, Arch of Constantine (21 × 25.9 × 7.4 m, arches 11.5 × 6.5 m and 7.4 × 3.4 m)", "license": "facts only", "credit": "Wikipedia contributors", "url": "https://en.wikipedia.org/wiki/Arch_of_Constantine"},
]
TURN = np.radians(-12.95)  # direction of the long side, from the map
WIDTH, DEPTH, HEIGHT = 25.7, 7.4, 21.0
MIDDLE, SIDE = (3.25, 11.45), (1.68, 7.4)  # half width and height of the arches
SIDE_AT, COLUMNS = 7.62, (-11.15, -4.6, 4.6, 11.15)
PLINTH, HEAD, ATTIC = 4.0, 12.5, 14.4

MARBLE, SHADE, YELLOW, VEINED, DARK = (0.50, 0.46, 0.39), (0.40, 0.36, 0.30), (0.45, 0.36, 0.23), (0.46, 0.44, 0.42), (0.12, 0.10, 0.085)


def _side(x: float, y: float, z: float, turn: float):
    """Axes of one face: x to the right seen from outside, y inward, z up."""
    c, s = np.cos(turn), np.sin(turn)
    return lambda a, b, h: np.stack(np.broadcast_arrays(x + np.asarray(a, float) * c - np.asarray(b, float) * s, y + np.asarray(a, float) * s + np.asarray(b, float) * c, z + np.asarray(h, float)), -1)


def _figure(b: Builder, at, x: float, y: float, foot: float, tall: float, colour) -> None:
    """A standing man in a long cloak, seen from the ground."""
    spot = at(x, y, foot)
    shape = [(0.0, 0.0), (0.40, 0.0), (0.38, 0.1), (0.30, 0.3), (0.34, 0.45), (0.37, 0.62), (0.40, 0.76), (0.30, 0.82), (0.11, 0.84), (0.10, 0.87), (0.17, 0.91), (0.16, 0.96), (0.09, 1.0), (0.0, 1.005)]
    b.mesh.lathe(spot, [(r * tall / 3, h * tall) for r, h in shape], "marble", colour, segments=10)


def replaces(feature: dict) -> bool:
    return feature["kind"] in ("building", "building:part") and (feature["type"] == "triumphal_arch" or feature["tags"].get("name") == "Arco di Costantino")


def site(frame, ground, features) -> list[dict]:
    x, y = (float(v) for v in frame.to_local(*POSITION))
    at = _side(x, y, 0.0, TURN)
    ring = at([-21, 21, 21, -21], [-13, -13, 13, 13], 0.0)[:, :2]
    return [{"ring": ring.tolist(), "height": float(np.median(ground(ring[:, 0], ring[:, 1]))), "fade": 15.0}]


def build(frame, ground, features) -> Mesh:
    x, y = (float(v) for v in frame.to_local(*POSITION))
    c, s = np.cos(TURN), np.sin(TURN)
    spots = np.array([[a * c - d * s + x, a * s + d * c + y] for a in (-13, 0, 13) for d in (-6, 6)])
    z = float(np.min(ground(spots[:, 0], spots[:, 1])))
    b = Builder(None)
    b.random = np.random.default_rng(315)
    half, deep = WIDTH / 2, DEPTH / 2
    front, rear = _side(x + deep * s, y - deep * c, z, TURN), _side(x - deep * s, y + deep * c, z, TURN + np.pi)

    # The body: three passages, each cut through a wall as thick as the monument
    for centre, x0, x1, (r, top) in ((-SIDE_AT, -half + SIDE_AT, SIDE_AT - 4.6, SIDE), (0.0, -4.6, 4.6, MIDDLE), (SIDE_AT, 4.6 - SIDE_AT, half - SIDE_AT, SIDE)):
        at = lambda a, d, h, centre=centre: front(np.asarray(a, float) + centre, d, h)
        b.wall(at, x0, x1, 0.0, ATTIC, DEPTH, "marble", b.shade(MARBLE, 0.03), hole=(r, 0.0, top - r, 16), inner=("marble", SHADE), ends=(centre < 0, centre > 0))
    b.box(lambda a, d, h: front(a, d, h), -half + 0.25, half - 0.25, 0.25, DEPTH - 0.25, ATTIC, HEIGHT - 0.9, "marble", b.shade(MARBLE, 0.03), back=True)

    for face in (front, rear):
        for centre, (r, top) in ((-SIDE_AT, SIDE), (0.0, MIDDLE), (SIDE_AT, SIDE)):
            at = lambda a, d, h, centre=centre: face(np.asarray(a, float) + centre, d, h)
            q, spring = np.linspace(np.pi, 0, 17), top - r
            ring = lambda radius, d: np.stack([radius * np.cos(q), np.full(17, d), spring + radius * np.sin(q)], -1)
            for r0, r1, out in ((r, r + 0.3, -0.12), (r + 0.3, r + 0.55, -0.22)):
                i, o, e = ring(r0, out), ring(r1, out), ring(r1, 0.0)
                b.quads(at, np.concatenate([np.stack([i[:-1], i[1:], o[1:], o[:-1]], 1), np.stack([o[:-1], o[1:], e[1:], e[:-1]], 1)]), "marble", MARBLE, solid=False)
            b.box(at, -0.35, 0.35, -0.45, 0.1, top - 0.05, top + 0.95, "marble", MARBLE, solid=False)
        for left, right in ((-half, -SIDE_AT - SIDE[0]), (-SIDE_AT + SIDE[0], -MIDDLE[0]), (MIDDLE[0], SIDE_AT - SIDE[0]), (SIDE_AT + SIDE[0], half)):
            b.moulding(face, left, right, [(0, 5.2), (0.18, 5.3), (0.22, 5.7), (0, 5.75)], "marble", MARBLE, ends=(True, True), steps=1)
            b.moulding(face, left, right, [(0, 0.0), (0.3, 0.0), (0.3, 0.5), (0.1, 0.8), (0, 0.85)], "marble", SHADE, ends=(True, True), steps=1)
        # Long frieze and pairs of round reliefs above the side passages
        for centre in (-SIDE_AT, SIDE_AT):
            b.box(face, centre - 2.3, centre + 2.3, -0.1, 0.1, 8.05, 9.05, "marble", b.shade(SHADE), solid=False)
            for k in range(14):
                a = centre - 2.15 + k * 0.33
                b.box(face, a - 0.1, a + 0.1, -0.2, 0.0, 8.12, 8.12 + b.random.uniform(0.6, 0.85), "marble", b.shade(MARBLE), solid=False)
            b.box(face, centre - 2.5, centre + 2.5, -0.06, 0.1, 9.25, 12.2, "stone", (0.19, 0.12, 0.105), solid=False)  # porphyry
            for a in (centre - 1.22, centre + 1.22):
                turn = np.linspace(0, 2 * np.pi, 25)
                disc = lambda radius, d: np.stack([a + radius * np.cos(turn), np.full(25, d), 10.7 + radius * np.sin(turn)], -1)
                for r0, r1, d0, d1, tone in ((0.0, 0.95, -0.12, -0.12, SHADE), (0.95, 1.02, -0.12, -0.24, MARBLE), (1.02, 1.17, -0.24, -0.24, MARBLE), (1.17, 1.2, -0.24, 0.0, MARBLE)):
                    i, o = disc(r0, d0), disc(r1, d1)
                    b.quads(face, np.stack([i[1:], i[:-1], o[:-1], o[1:]], 1), "marble", tone, solid=False)
                for _ in range(5):
                    p, h = b.random.uniform(-0.55, 0.55), b.random.uniform(0.6, 1.2)
                    b.box(face, a + p - 0.12, a + p + 0.12, -0.24, 0.0, 10.05, 10.05 + h, "marble", b.shade(MARBLE), solid=False)
        # Free columns on tall pedestals, the entablature that steps out over them, and the statues of captives
        for a in COLUMNS:
            b.box(face, a - 1.05, a + 1.05, -2.0, 0.1, 0.0, 0.55, "marble", SHADE)
            b.box(face, a - 0.88, a + 0.88, -1.83, 0.1, 0.55, PLINTH - 0.45, "marble", b.shade(MARBLE))
            b.box(face, a - 1.02, a + 1.02, -1.97, 0.1, PLINTH - 0.45, PLINTH, "marble", MARBLE)
            for k in (-0.45, 0.45):
                b.box(face, a + k - 0.22, a + k + 0.22, -1.93, -1.8, 0.8, 3.1, "marble", b.shade(SHADE), solid=False)
            foot = face(a, -1.05, PLINTH)
            b.box(face, a - 0.66, a + 0.66, -1.71, -0.39, PLINTH, PLINTH + 0.22, "marble", MARBLE)
            shaft = [(0.62, 0.22), (0.64, 0.34), (0.54, 0.46), (0.58, 0.56), (0.47, 0.68), (0.47, 3.0), (0.41, 7.2), (0.45, 7.26), (0.42, 7.32)]
            b.mesh.lathe(foot, shaft, "marble", YELLOW, segments=20)
            b.mesh.lathe(foot, [(0.42, 7.32), (0.46, 7.55), (0.58, 7.72), (0.50, 7.75), (0.54, 7.95), (0.70, 8.15), (0.60, 8.2)], "marble", MARBLE, segments=16)
            b.box(face, a - 0.62, a + 0.62, -1.67, -0.43, PLINTH + 8.2, HEAD, "marble", MARBLE)
            b.box(face, a - 0.45, a + 0.45, -0.14, 0.1, PLINTH, HEAD, "marble", MARBLE, solid=False)  # pilaster on the wall
            out = lambda p, d, h, a=a: face(np.asarray(p, float) + a, np.asarray(d, float) - 1.0, h)
            steps = [(p * 0.75, h) for p, h in entablature(HEAD, ATTIC)]
            b.moulding(out, -0.62, 0.62, steps, "marble", b.shade(MARBLE), ends=(True, True), steps=1)
            b.box(face, a - 0.62, a + 0.62, -1.0, 0.1, HEAD, ATTIC, "marble", MARBLE, solid=False)
            b.box(face, a - 0.85, a + 0.85, -1.65, 0.3, ATTIC, ATTIC + 1.35, "marble", b.shade(MARBLE))
            b.box(face, a - 0.62, a + 0.62, -0.35, 0.3, ATTIC + 1.35, HEIGHT - 0.9, "marble", MARBLE)
            _figure(b, face, a, -0.95, ATTIC + 1.35, 3.1, VEINED)
        edges = [-half] + [v for a in COLUMNS for v in (a - 0.62, a + 0.62)] + [half]
        for left, right in zip(edges[::2], edges[1::2]):
            if right - left > 0.1:
                b.moulding(face, left, right, [(p * 0.75, h) for p, h in entablature(HEAD, ATTIC)], "marble", b.shade(MARBLE), ends=(True, True), steps=1)
        # Inscription in the middle of the attic, two framed reliefs on each side
        b.box(face, -3.4, 3.4, 0.05, 0.4, ATTIC + 1.0, HEIGHT - 1.5, "marble", (0.54, 0.51, 0.45), solid=False)
        for row in range(8):
            a = -3.0
            while a < 2.9:
                w = b.random.uniform(0.15, 0.6)
                h = HEIGHT - 2.15 - row * 0.5
                b.quads(face, [[(a, 0.045, h), (min(a + w, 3.0), 0.045, h), (min(a + w, 3.0), 0.045, h + 0.24), (a, 0.045, h + 0.24)]], "marble", DARK, solid=False)
                a += w + 0.16
        for centre in (-SIDE_AT, SIDE_AT):
            for a in (centre - 1.2, centre + 1.2):
                b.box(face, a - 1.08, a + 1.08, 0.1, 0.4, ATTIC + 1.2, HEIGHT - 1.4, "marble", b.shade(SHADE), solid=False)
                for _ in range(9):
                    p, h = b.random.uniform(-0.85, 0.85), b.random.uniform(1.4, 2.6)
                    b.box(face, a + p - 0.17, a + p + 0.17, -0.05, 0.2, ATTIC + 1.3, ATTIC + 1.3 + h, "marble", b.shade(MARBLE), solid=False)
        b.moulding(face, -half, half, [(0, ATTIC), (0.15, ATTIC), (0.15, ATTIC + 0.6), (-0.1, ATTIC + 0.75)], "marble", MARBLE, steps=1)
    # Short sides and the cornice that closes the top
    ends = [_side(x + sign * half * c, y + sign * half * s, z, TURN + (np.pi / 2 if sign > 0 else -np.pi / 2)) for sign in (1, -1)]
    crown = [(-0.25, HEIGHT - 1.1), (0.05, HEIGHT - 1.0), (0.1, HEIGHT - 0.7), (0.5, HEIGHT - 0.5), (0.6, HEIGHT - 0.1), (0.6, HEIGHT)]
    for face, reach in ((front, half), (rear, half), (ends[0], deep), (ends[1], deep)):
        b.moulding(face, -reach - 0.6, reach + 0.6, crown, "marble", MARBLE, steps=1)
    for face in ends:
        b.moulding(face, -deep, deep, [(p * 0.75, h) for p, h in entablature(HEAD, ATTIC)], "marble", MARBLE, steps=1, ends=(True, True))
        b.moulding(face, -deep, deep, [(0, 0.0), (0.3, 0.0), (0.3, 0.5), (0.1, 0.8), (0, 0.85)], "marble", SHADE, steps=1)
        turn = np.linspace(0, 2 * np.pi, 25)
        disc = np.stack([1.25 * np.cos(turn), np.full(25, -0.12), 10.7 + 1.25 * np.sin(turn)], -1)
        b.quads(face, np.stack([np.broadcast_to([0, -0.12, 10.7], (24, 3)), np.broadcast_to([0, -0.12, 10.7], (24, 3)), disc[:-1], disc[1:]], 1), "marble", SHADE, solid=False)
    b.quads(front, [[(-half - 0.6, -0.6, HEIGHT), (half + 0.6, -0.6, HEIGHT), (half + 0.6, DEPTH + 0.6, HEIGHT), (-half - 0.6, DEPTH + 0.6, HEIGHT)]], "marble", SHADE)
    return b.mesh
