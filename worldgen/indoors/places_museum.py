"""Halls of museums: walls that stand free, scrolls and pictures, cases with a light inside, sculpture. What a hall shows follows from the
wish `shows` of the house: relics, art or history, one after the other."""

from __future__ import annotations

import numpy as np

from . import prints
from .exhibits import BRONZE
from .pieces import ANY, DARK, OAK, WALNUT, WHITE, clear, piece
from .props import _ball

INK = (0, 1, 2, 3, 4, 5, 6)  # of the tall pictures those that are painted with ink
WALLS = {"relics": ((0.085, 0.105, 0.095), (0.20, 0.055, 0.035), (0.42, 0.40, 0.35)), "art": ((0.74, 0.73, 0.71),), "history": ((0.115, 0.045, 0.15), (0.66, 0.65, 0.62))}


# ---------------------------------------------------------------- pieces

def _wall(p, w: float) -> None:
    p.b(-w, w, -0.15, 0.15, 0.05, 2.9, ANY, "paint", 1)
    p.b(-w + 0.03, w - 0.03, -0.12, 0.12, 0, 0.05, DARK, "paint", sides="xXyY")


@piece(3.6, 0.3, 2.9)
def show_wall(p):
    _wall(p, 1.8)


@piece(2.4, 0.3, 2.9)
def show_wall_b(p):
    _wall(p, 1.2)


@piece(0.62, 0.04)
def scroll(p):
    """Ink on paper, mounted on silk between two rollers."""
    p.front(-0.23, 0.23, 0.0, 1.27, 1.90, "tall")
    p.ring(-0.25, 0.25, 1.24, 1.93, 0.027, 0.032, 0.004, (0.56, 0.52, 0.42))
    p.ring(-0.29, 0.29, 0.865, 2.305, 0.044, 0.385, 0.008, (0.40, 0.36, 0.25), "carpet")
    p.tube((-0.325, 0.014, 0.865), (0.325, 0.014, 0.865), 0.017, WALNUT, "gloss", 8)
    p.tube((-0.295, 0.008, 2.305), (0.295, 0.008, 2.305), 0.009, WALNUT, "gloss", 6)
    for x in (-0.12, 0.12):  # two ribbons, as in the time of Song
        p.b(x - 0.011, x + 0.011, 0.008, 0.012, 1.93, 2.295, (0.30, 0.24, 0.13), "carpet", sides="Y")
    p.wire([(-0.15, 0.004, 2.31), (0.0, 0.004, 2.43), (0.15, 0.004, 2.31)], 0.003, WALNUT, "rubber", 4)


@piece(1.75, 0.05)
def great_picture(p):
    """A canvas without a frame."""
    p.b(-0.85, 0.85, -0.02, 0.02, 0.88, 2.24, (0.62, 0.61, 0.58), "carpet", sides="xXzZ")
    p.front(-0.85, 0.85, 0.02, 0.88, 2.24, "art")


@piece(0.62, 0.05)
def tall_picture(p):
    for x0, x1, z0, z1 in ((-0.31, 0.31, 1.06, 1.08), (-0.31, 0.31, 1.96, 1.98), (-0.31, -0.29, 1.08, 1.96), (0.29, 0.31, 1.08, 1.96)):
        p.b(x0, x1, -0.02, 0.012, z0, z1, DARK, "timber")
    p.front(-0.215, 0.215, -0.004, 1.227, 1.813, "tall", how="gloss")
    p.ring(-0.29, 0.29, 1.08, 1.96, 0.081, 0.153, 0.0, (0.66, 0.65, 0.62))


def _caption(p, k: int) -> None:
    p.b(-0.08, 0.08, -0.004, 0.0, 1.30, 1.396, (0.70, 0.70, 0.68), "paint", sides="xXzZ")
    p.front(-0.08, 0.08, 0.0, 1.304, 1.392, "words", k)


@piece(0.16, 0.01)
def caption(p):
    _caption(p, 4)


@piece(0.16, 0.01)
def caption_b(p):
    _caption(p, 5)


def _story(p, *stops) -> None:
    """A board with a title and two pictures, each with what is to be said about it."""
    p.b(-0.46, 0.46, -0.012, 0.0, 0.70, 2.30, ANY, "paint", 1, sides="xXYzZ")
    p.b(-0.40, 0.40, 0.0, 0.001, 2.045, 2.05, (0.75, 0.74, 0.70), "paint", sides="Y")
    p.front(-0.02, 0.40, 0.001, 2.10, 2.163, "words", stops[0][1], part=prints.TITLE)
    for z, (art, words) in zip((1.62, 1.14), stops):
        p.front(-0.40, -0.06, 0.001, z, z + 0.36, "art", art, part=(0.12, 0.88, 0.0, 1.0))
        p.front(-0.02, 0.40, 0.001, z + 0.129, z + 0.36, "words", words)
    p.b(-0.40, 0.40, 0.0, 0.001, 0.84, 1.02, (0.46, 0.31, 0.09), "paint", sides="Y")


@piece(0.92, 0.03)
def story(p):
    _story(p, (5, 1), (11, 2))


@piece(0.92, 0.03)
def story_b(p):
    _story(p, (3, 0), (8, 3))


@piece(0.92, 0.03)
def story_c(p):
    _story(p, (9, 7), (0, 5))


@piece(3.4, 0.03)
def timeline(p):
    """Years along a line, each with a picture and a few words."""
    p.b(-1.7, 1.7, -0.012, 0.0, 0.85, 2.15, (0.70, 0.69, 0.66), "paint", sides="xXYzZ")
    p.b(-1.7, 1.7, 0.0, 0.001, 1.49, 1.51, (0.20, 0.07, 0.26), "paint", sides="Y")
    for k, x in enumerate(np.linspace(-1.36, 1.36, 6)):
        up = 1 if k % 2 else -1
        z = 1.62 if up > 0 else 1.02
        p.front(-x - 0.22, -x + 0.22, 0.001, z, z + 0.36, "art", (11, 5, 8, 3, 9, 0)[k])
        p.front(-x - 0.11, -x + 0.11, 0.001, 1.17 if up > 0 else 1.56, 1.36 if up > 0 else 1.75, "words", (2, 1, 3, 0, 7, 5)[k])
        p.b(-x - 0.03, -x + 0.03, 0.001, 0.004, 1.47, 1.53, (0.20, 0.07, 0.26), "paint", sides="xXYzZ")
        p.b(-x - 0.002, -x + 0.002, 0.0, 0.001, 1.38 if up < 0 else 1.51, 1.49 if up < 0 else 1.62, (0.20, 0.07, 0.26), "paint", sides="Y")


def _case(p, w: float, back: bool) -> None:
    """The glass, base and light of a case that is taller than a man."""
    d = 0.32
    p.b(-w, w, -d, d, 0.04, 0.72, DARK, "paint")
    p.b(-w + 0.04, w - 0.04, -d + 0.04, d - 0.04, 0, 0.04, DARK, "paint", sides="xXyY")
    p.b(-w + 0.012, w - 0.012, -d + 0.012, d - 0.012, 0.72, 0.725, (0.36, 0.33, 0.27), "carpet", sides="Z")
    p.b(-w, w, -d, d, 2.06, 2.24, DARK, "paint")
    p.b(-w + 0.06, w - 0.06, d - 0.10, d - 0.04, 2.050, 2.06, (1.0, 0.86, 0.66), "lamp", sides="z")
    if back:
        p.b(-w, w, -d, -d + 0.03, 0.72, 2.06, (0.40, 0.37, 0.30), "carpet", sides="yY")
    for y in (d - 0.004,) if back else (d - 0.004, -d + 0.004):
        for a, b in zip(np.linspace(-w, w, round(w / 0.6) + 1)[:-1], np.linspace(-w, w, round(w / 0.6) + 1)[1:]):
            clear(p, a + 0.002, b - 0.002, y, 0.72, y, 2.06)
    for x in (-w + 0.008, w - 0.008):
        for y in (-d + 0.008, d - 0.008):
            p.b(x - 0.008, x + 0.008, y - 0.008, y + 0.008, 0.72, 2.06, DARK, "metal", sides="xXyY")


def _stand(p, x, y, z, w=0.13, h=0.05) -> float:
    p.b(x - w, x + w, y - w * 0.8, y + w * 0.8, z, z + h, (0.62, 0.60, 0.55), "paint", sides="xXyYZ")
    return z + h


VASES = ([(0.05, 0), (0.06, 0.01), (0.10, 0.10), (0.125, 0.20), (0.115, 0.27), (0.06, 0.33), (0.035, 0.37), (0.035, 0.43), (0.055, 0.46), (0.045, 0.46), (0.02, 0.42)],
         [(0.07, 0), (0.075, 0.015), (0.075, 0.03), (0.13, 0.08), (0.17, 0.16), (0.175, 0.17), (0.16, 0.165), (0.10, 0.09), (0.0, 0.06)],
         [(0.06, 0), (0.07, 0.02), (0.12, 0.12), (0.13, 0.19), (0.10, 0.25), (0.055, 0.275), (0.06, 0.30), (0.045, 0.30), (0.03, 0.27)])


@piece(2.4, 0.64, 2.24)
def tall_case(p):
    """Pots on stands before a scroll."""
    _case(p, 1.2, True)
    p.b(-0.17, 0.17, -0.288, -0.286, 0.92, 1.92, (0.56, 0.52, 0.42), "paint", sides="Y")
    p.front(-0.15, 0.15, -0.2855, 1.36, 1.769, "tall", 4)
    for x, k, s, c, h in ((-0.92, 0, 1.0, (0.20, 0.29, 0.24), 0.10), (-0.48, 2, 0.9, (0.055, 0.03, 0.02), 0.22), (0.44, 1, 0.95, (0.34, 0.40, 0.38), 0.10), (0.88, 0, 0.82, (0.52, 0.50, 0.45), 0.26)):
        z = _stand(p, x, -0.02, 0.725, 0.15, h)
        p.lathe(x, -0.02, [(r * s, z + t * s) for r, t in VASES[k]], c, "gloss", 22, bent=True)
        p.b(x - 0.05, x + 0.05, 0.19, 0.192, 0.74, 0.80, (0.70, 0.70, 0.68), "paint", sides="Y")


@piece(2.4, 0.64, 2.24)
def tall_case_b(p):
    """Old books, letters on slopes, a seal and a brush stand."""
    _case(p, 1.2, True)
    turn = np.random.default_rng(5)
    for x in (-0.86, -0.30, 0.30):  # sloping boards with letters
        p.skin([[(x - 0.23, 0.14, 0.74), (x + 0.23, 0.14, 0.74)], [(x - 0.23, -0.16, 0.92), (x + 0.23, -0.16, 0.92)]], 0.01, (0.62, 0.60, 0.55), "paint")
        k = int(turn.integers(20))
        p.show((x - 0.18, 0.112, 0.772), (x + 0.18, 0.112, 0.772), (x + 0.18, -0.132, 0.918), (x - 0.18, -0.132, 0.918), "paper", k)
    for k in range(6):  # books with blue covers
        w = 0.13 - 0.004 * (k % 3)
        p.b(0.88 - w, 0.88 + w, -0.11, 0.08, 0.73 + 0.022 * k, 0.75 + 0.022 * k, (0.035, 0.065, 0.13), "paint", sides="xXyYZ")
        p.b(0.88 + w - 0.03, 0.88 + w - 0.028, 0.08, 0.0805, 0.73 + 0.022 * k, 0.75 + 0.022 * k, WHITE, "paint", sides="Y")
    for x, k in ((-0.72, 0), (-0.30, 5), (0.12, 3), (0.54, 6)):
        p.b(x - 0.15, x + 0.15, -0.288, -0.284, 1.18, 1.86, (0.56, 0.52, 0.42), "paint", sides="Y")
        p.front(x - 0.125, x + 0.125, -0.2835, 1.36, 1.701, "tall", k)


@piece(2.4, 0.64, 2.24)
def tall_case_c(p):
    """Bronzes: a tripod, a bell and a mirror."""
    _case(p, 1.2, True)
    z = _stand(p, -0.78, 0, 0.725, 0.21, 0.12)
    green = (0.10, 0.15, 0.11)
    for a in (0.5, 2.6, 4.7):
        p.tube((-0.78 + 0.10 * np.cos(a), 0.10 * np.sin(a), z), (-0.78 + 0.08 * np.cos(a), 0.08 * np.sin(a), z + 0.16), 0.022, green, "metal", 8)
    p.lathe(-0.78, 0, [(0.02, z + 0.13), (0.10, z + 0.14), (0.15, z + 0.20), (0.155, z + 0.30), (0.17, z + 0.31), (0.165, z + 0.325), (0.14, z + 0.31), (0.13, z + 0.20), (0.0, z + 0.17)], green, "metal", 20)
    for s in (-1, 1):
        x = -0.78 + 0.145 * s
        p.wire([(x, -0.05, z + 0.32), (x, -0.05, z + 0.41), (x, 0.05, z + 0.41), (x, 0.05, z + 0.32)], 0.011, green, "metal", 6)
    z = _stand(p, 0.0, 0, 0.725, 0.24, 0.06)  # a bell in a frame
    for x in (-0.2, 0.2):
        p.b(x - 0.015, x + 0.015, -0.015, 0.015, z, z + 0.62, WALNUT, "timber")
    p.b(-0.25, 0.25, -0.018, 0.018, z + 0.62, z + 0.655, WALNUT, "timber")
    p.lathe(0, 0, [(0.12, z + 0.12), (0.125, z + 0.13), (0.105, z + 0.30), (0.09, z + 0.42), (0.05, z + 0.47), (0.0, z + 0.48)], BRONZE, "metal", 20)
    p.tube((0, 0, z + 0.47), (0, 0, z + 0.63), 0.012, BRONZE, "metal", 6)
    z = _stand(p, 0.78, 0, 0.725, 0.2, 0.16)
    a = np.linspace(0, 2 * np.pi, 28)
    for r0, r1, y, c in ((0.0, 0.03, 0.022, BRONZE), (0.03, 0.11, 0.004, green), (0.11, 0.17, 0.010, BRONZE)):
        p.skin([[(0.78 + r * np.cos(t), -0.02 + y, z + 0.19 + r * np.sin(t)) for t in a[::-1]] for r in (r1, r0)], 0.01, c, "metal")


def _podium(p, w: float = 0.65, high: float = 0.12) -> float:
    p.b(-w, w, -w, w, 0.02, high, (0.68, 0.67, 0.65), "paint", sides="xXyYZ")
    p.b(-w + 0.03, w - 0.03, -w + 0.03, w - 0.03, 0, 0.02, DARK, "paint", sides="xXyY")
    return high


@piece(1.3, 1.3, 1.9)
def sculpture_fold(p):
    """Two sheets of steel leaning on each other."""
    z, red = _podium(p), (0.42, 0.035, 0.02)
    p.skin([[(-0.45, -0.30, z), (0.10, -0.42, z)], [(-0.12, -0.05, z + 0.9), (0.40, -0.10, z + 0.8)], [(-0.28, 0.18, z + 1.75), (0.05, 0.10, z + 1.6)]], 0.012, red, "gloss")
    p.skin([[(-0.05, 0.42, z), (0.48, 0.20, z)], [(-0.30, 0.10, z + 0.55), (0.22, -0.02, z + 0.72)], [(0.12, -0.34, z + 1.30), (0.46, -0.30, z + 1.42)]], 0.012, red, "gloss")


@piece(1.3, 1.3, 2.0)
def sculpture_stack(p):
    """Beams of an old house, laid crosswise."""
    z = _podium(p)
    turn = np.random.default_rng(8)
    for k in range(9):
        h, long = 0.17 + 0.05 * (k % 3), 0.52 - 0.03 * k
        a = np.pi / 2 * (k % 2) + turn.uniform(-0.25, 0.25)
        c, s = np.cos(a), np.sin(a)
        for side in (-1, 1) if k < 6 else (0,):
            q = [(c * i - s * (j + side * 0.20), s * i + c * (j + side * 0.20)) for i, j in ((-long, -0.075), (long, -0.075), (long, 0.075), (-long, 0.075))]
            tone = tuple(v * (0.65 + 0.12 * ((k + side) % 4)) for v in OAK)
            for (x0, y0), (x1, y1) in zip(q, [*q[1:], q[0]]):
                p.quad((x0, y0, z), (x1, y1, z), (x1, y1, z + h - 0.012), (x0, y0, z + h - 0.012), tone, "timber")
            p.quad(*((x, y, z + h - 0.012) for x, y in q), tone, "timber")
            p.quad(*((x, y, z) for x, y in q[::-1]), tone, "timber")
        z += h


@piece(1.3, 1.3, 1.6)
def sculpture_seed(p):
    """A large pebble of white marble with a hole."""
    z = _podium(p, 0.65, 0.35) + 0.52
    a, b = np.linspace(0, 2 * np.pi, 34, endpoint=False), np.linspace(0, 2 * np.pi, 15, endpoint=False)
    thick = 0.20 + 0.07 * np.cos(a - 0.6)
    ring = lambda s, r: [((0.30 + r * np.cos(t)) * np.cos(s) * 1.05, 0.72 * r * np.sin(t) * (1 + 0.25 * np.sin(s)), z + (0.30 + r * np.cos(t)) * np.sin(s)) for t in b]
    p.skin([ring(s, r) for s, r in zip((*a, a[0]), (*thick, thick[0]))], 0.0, (0.66, 0.65, 0.62), "gloss", 0, closed=True)


@piece(0.55, 0.55, 1.7)
def bust(p):
    """Somebody in bronze: no face that anybody would know."""
    p.b(-0.22, 0.22, -0.20, 0.20, 0, 1.10, (0.10, 0.105, 0.10), "gloss")
    p.front(-0.09, 0.09, 0.2015, 0.82, 0.94, "words", 0, part=prints.TITLE)
    p.b(-0.12, 0.12, -0.10, 0.10, 1.10, 1.14, BRONZE, "metal")
    rows = [(1.14, 0.11, 0.08, 0), (1.20, 0.18, 0.10, 0), (1.27, 0.215, 0.105, 0), (1.32, 0.19, 0.095, 0), (1.355, 0.10, 0.075, 0.005), (1.38, 0.062, 0.062, 0.01), (1.43, 0.058, 0.064, 0.015),
            (1.455, 0.066, 0.085, 0.025), (1.50, 0.078, 0.098, 0.022), (1.56, 0.082, 0.102, 0.012), (1.62, 0.080, 0.104, 0.002), (1.67, 0.062, 0.086, -0.006), (1.70, 0.03, 0.045, -0.01), (1.705, 0.001, 0.001, -0.01)]
    a = np.linspace(0, 2 * np.pi, 20, endpoint=False)
    p.skin([[(w * np.cos(t), y + d * np.sin(t), z) for t in a] for z, w, d, y in rows], 0.0, BRONZE, "metal", 0, closed=True)
    p.skin([[(-0.013, 0.105, 1.535), (0.0, 0.135, 1.53), (0.013, 0.105, 1.535)], [(-0.008, 0.108, 1.585), (0.0, 0.116, 1.588), (0.008, 0.108, 1.585)]], 0.004, BRONZE, "metal")
    for x in (-1, 1):
        _ball(p, 0.084 * x, 0.005, 1.55, (0.010, 0.018, 0.030), BRONZE, "metal", sides=8, rows=5)


@piece(2.4, 1.5, 1.2)
def campus_model(p):
    """The campus in white card under a glass lid: slopes, houses, the lake and trees of moss."""
    p.b(-1.2, 1.2, -0.75, 0.75, 0.06, 0.80, (0.68, 0.67, 0.65), "paint", sides="xXyYZ")
    p.b(-1.14, 1.14, -0.69, 0.69, 0, 0.06, DARK, "paint", sides="xXyY")
    turn = np.random.default_rng(1956)
    rise = lambda x, y: 0.82 + 0.10 * np.clip((0.35 - y) / 1.0, 0, 1) ** 1.5 + 0.03 * np.clip(x + 0.3, 0, 2)
    xs, ys = np.linspace(-1.15, 1.15, 17), np.linspace(-0.70, 0.70, 11)
    p.skin([[(x, y, rise(x, y)) for x in xs] for y in ys], 0.0, (0.48, 0.50, 0.42), "carpet")
    a = np.linspace(0, 2 * np.pi, 18, endpoint=False)
    p.skin([[(-0.62 + r * 0.26 * np.cos(t), 0.36 + r * 0.17 * np.sin(t) * (1 + 0.3 * np.cos(t)), rise(-0.62, 0.36) + 0.02) for t in a] for r in (1.0, 0.0)], 0.0, (0.05, 0.12, 0.11), "gloss", 0, closed=True)
    placed = []
    for _ in range(150):
        x, y = turn.uniform(-1.05, 1.05), turn.uniform(-0.6, 0.6)
        w, d, h = turn.uniform(0.05, 0.15), turn.uniform(0.03, 0.055), turn.uniform(0.03, 0.10)
        w, d = (w, d) if turn.random() < 0.6 else (d, w)
        if (x + 0.62) ** 2 / 0.12 + (y - 0.36) ** 2 / 0.06 < 1 or any(abs(x - q[0]) < w + q[2] + 0.02 and abs(y - q[1]) < d + q[3] + 0.02 for q in placed) or len(placed) > 34:
            continue
        placed.append((x, y, w, d))
        p.b(x - w, x + w, y - d, y + d, rise(x, y) - 0.05, rise(x, y) + h, (0.72, 0.71, 0.68), "paint", sides="xXyYZ")
    for _ in range(90):
        x, y = turn.uniform(-1.1, 1.1), turn.uniform(-0.65, 0.65)
        if any(abs(x - q[0]) < q[2] + 0.02 and abs(y - q[1]) < q[3] + 0.02 for q in placed) or (x + 0.62) ** 2 / 0.08 + (y - 0.36) ** 2 / 0.035 < 1:
            continue
        _ball(p, x, y, rise(x, y) + 0.018, (0.022, 0.022, 0.026), (0.07, 0.11, 0.045), "carpet", sides=6, rows=4)
    for y in (-0.72, 0.72):
        clear(p, -1.17, 1.17, y, 0.80, y, 1.16)
    for x in (-1.17, 1.17):
        p.tube((x, -0.72, 1.16), (x, 0.72, 1.16), 0.004, (0.20, 0.34, 0.30), "gloss", 5)


@piece(3.0, 0.34, 2.6)
def film_wall(p):
    """A dark wall with a film on it."""
    p.b(-1.5, 1.5, -0.17, 0.17, 0, 2.6, (0.035, 0.036, 0.040), "paint")
    p.front(-1.20, 1.20, 0.172, 0.80, 2.15, "screen", how="screen")
    for x in (-1.35, 1.35):
        p.b(x - 0.05, x + 0.05, 0.17, 0.24, 1.2, 1.75, DARK, "rubber", sides="xXYzZ")


@piece(1.8, 0.06)
def spots(p):
    """Three lamps on a rail under the ceiling, turned to a wall in front of them."""
    p.b(-0.9, 0.9, -0.018, 0.018, -0.035, 0.0, DARK, "metal", sides="xXyYz")
    for x in (-0.62, 0.02, 0.60):
        p.tube((x, 0, -0.035), (x, 0, -0.10), 0.008, DARK, "metal", 6)
        a, b = np.array([x, -0.04, -0.09]), np.array([x, 0.055, -0.21])
        p.tube(a, b, 0.036, DARK, "gloss", 12)
        p.tube(b, b + (b - a) * 0.02, 0.029, (1.0, 0.90, 0.72), "lamp", 12)


@piece(1.9, 0.5, 0.45)
def long_seat(p):
    """A bench of oak in the middle of a hall."""
    p.pad(-0.95, 0.95, -0.25, 0.25, 0.36, 0.44, 0.01, OAK, "timber")
    for x in (-0.80, 0.80):
        p.b(x - 0.03, x + 0.03, -0.22, 0.22, 0, 0.36, OAK, "timber", sides="xXyY")


# ---------------------------------------------------------------- the hall

def _along(p, sort: str, room: float, turn: int) -> list[tuple[str, float, tuple]]:
    """What hangs side by side on a wall with so much room, as piece, distance from the middle and colour."""
    k = int(p.turn.integers(3)) if turn < 0 else turn
    if sort == "relics":
        kind, n, wide = (("scroll", 3, 1.05), ("scroll", 2, 1.25), ("tall_picture", 3, 1.05))[k % 3]
        look = lambda: p.print("tall", INK)
    elif sort == "art":
        kind, n, wide = (("great_picture", 1, 2.2), ("picture", 2, 1.65), ("tall_picture", 3, 1.05))[k % 3]
        look = lambda: (1, 1, 1)
    else:
        kind, n, wide = (("timeline", 1, 3.45), ("story", 3, 1.12), ("picture", 2, 1.65))[k % 3]
        look = lambda: p.pick([(0.115, 0.045, 0.15), (0.04, 0.09, 0.13), (0.42, 0.40, 0.35)]) if kind == "story" else (1, 1, 1)
    n = min(n, int(room / wide))
    if not n and room > 1.7:
        return _along(p, sort, room, k + 1)
    return [(kind, (i - (n - 1) / 2) * wide, look()) for i in range(n)]


def _hung(p, x: float, y: float, look: float, room: float, sort: str, turn: int = -1) -> None:
    """Pictures on a wall that looks into a direction, with the middle of its face at x, y."""
    from .pieces import PIECES
    a = np.radians(look)
    ahead, right = np.array([np.sin(a), np.cos(a)]), np.array([np.cos(a), -np.sin(a)])
    for kind, s, colour in _along(p, sort, room, turn):
        w, d = PIECES[kind].size
        q = np.array([x, y]) + right * s + ahead * (d / 2 + 0.004)
        p.put(kind, *q, look, colour, loose=True)
        if kind in ("scroll", "tall_picture", "great_picture"):
            q = np.array([x, y]) + right * (s - w / 2 - 0.14) + ahead * 0.008
            p.put("caption" if sort == "relics" else "caption_b", *q, look, loose=True)


def _free(p, x: float, y: float, look: float, sort: str, count: int) -> bool:
    """A wall that stands free, hung on both sides, with a bench or cases before it."""
    long = p.pick(["show_wall", "show_wall", "show_wall_b"])
    if not p.put(long, x, y, look, p.pick(WALLS[sort]), scale=(1, 1, min(1.0, (p.high - 0.25) / 2.9)), gap=0.85):
        return False
    a, room = np.radians(look), 3.5 if long == "show_wall" else 2.3
    ahead = np.array([np.sin(a), np.cos(a)])
    for side in (1, -1):
        _hung(p, *(np.array([x, y]) + ahead * 0.15 * side), look + (0 if side > 0 else 180), room, sort, (count + (side < 0)) % 3)
        if p.high > 3.1:
            p.put("spots", *(np.array([x, y]) + ahead * 1.05 * side), look + (180 if side > 0 else 0), z=p.high, loose=True)
    q = np.array([x, y]) + ahead * 2.3 * p.pick([-1, 1])
    p.put("long_seat", *q, look, gap=0.5)
    return True


def _film(p, x: float, y: float, look: float) -> bool:
    if not p.put("film_wall", x, y, look, gap=0.85):
        return False
    a = np.radians(look)
    ahead = np.array([np.sin(a), np.cos(a)])
    for off in (2.3, 3.4):
        p.put("long_seat", *(np.array([x, y]) + ahead * off), look, gap=0.2)
    return True


def _cases(p, x: float, y: float, look: float, sort: str) -> bool:
    """Two tall cases back to back, or a row of tables under glass."""
    a = np.radians(look)
    ahead, right = np.array([np.sin(a), np.cos(a)]), np.array([np.cos(a), -np.sin(a)])
    c = np.array([x, y])
    if sort == "relics" and p.high > 2.6 and p.chance(0.7):
        done = p.put("tall_case", *(c + ahead * 0.33), look)
        return p.put("tall_case", *(c - ahead * 0.33), look + 180) or done
    return sum(p.put("glass_case", *(c + right * s), look, gap=0.2) for s in (-1.1, 1.1)) > 0


def exhibition(p) -> None:
    """Free walls and cases in the middle, pictures along every bare wall."""
    shows = p.storey.house.spec.get("shows", ("art", "history", "relics"))
    sort = shows[(p.storey.level.index + p.storey.level.rooms.index(p.room)) % len(shows)]
    x0, y0, x1, y1 = p.shape.bounds
    nx, ny = max(1, round((x1 - x0) / 5.6)), max(1, round((y1 - y0) / 5.2))
    single = {"relics": ("cases", "wall", "cases", "vases", "wall"), "art": ("wall", "sculpture", "wall", "vases", "sculpture"), "history": ("wall", "busts", "cases", "wall", "model")}[sort]
    count, film, model = int(p.turn.integers(5)), sort != "art", False
    for i in range(nx):
        for j in range(ny):
            x, y = x0 + (x1 - x0) * (i + 0.5) / nx, y0 + (y1 - y0) * (j + 0.5) / ny
            if nx * ny > 2:
                x, y = x + p.turn.uniform(-0.4, 0.4), y + p.turn.uniform(-0.4, 0.4)
            what, look = single[count % 5], 90.0 * ((i + j + count // 5) % 2)
            if film and p.shape.area > 130 and (i, j) == (nx - 1, ny - 1):
                film = not _film(p, x, y, look + 180)
                done = not film
            elif what == "wall":
                done = _free(p, x, y, look, sort, count) or _free(p, x, y, look + 90, sort, count)
            elif what == "cases":
                done = _cases(p, x, y, look, sort) or _cases(p, x, y, look + 90, sort)
            elif what == "sculpture":
                done = p.put(p.pick(["sculpture_fold", "sculpture_stack", "sculpture_seed"]), x, y, look, gap=0.6)
            elif what == "model" and not model:
                done = model = p.put("campus_model", x, y, look, gap=0.6) or p.put("campus_model", x, y, look + 90, gap=0.6)
            else:
                kind = "plinth" if what == "vases" else "bust"
                done = sum(p.put(kind, x + dx, y + dy, look, p.pick([(0.20, 0.29, 0.24), (0.34, 0.09, 0.04), (0.05, 0.10, 0.20)]) if kind == "plinth" else (1, 1, 1), gap=0.4) for dx, dy in ((-1.3, -0.5), (0.0, 0.6), (1.3, -0.5))) > 0
            count += bool(done)
    if sort != "art" and p.high > 2.6:  # tall cases also along straight walls
        for side in ("left", "far", "right"):
            if p.edge(side) > 7:
                p.against("tall_case", side, p.edge(side) * p.turn.uniform(0.3, 0.7))
    _around(p, sort)
    p.spot("plant") if sort == "history" else None


def _around(p, sort: str) -> None:
    """Pictures on every wall of the room, where neither window nor door nor case is."""
    turn = int(p.turn.integers(3))
    for a, u, n, long, taken in p.walls():
        look = float(np.degrees(np.arctan2(*n)))
        for s in np.arange(2.0, long - 1.9, 4.2) + (long % 4.2) / 2 if long > 3.9 else ([long / 2] if long > 2.4 else ()):
            room = min(3.6, long - 0.3)
            if any(t[0] < s + room / 2 and t[1] > s - room / 2 and t[2] < 2.4 and t[3] > 0.75 for t in taken):
                continue
            q = a + u * s
            _hung(p, *q, look, room, sort, turn % 3)
            if p.high > 3.1 and long > 3.4:
                p.put("spots", *(q + n * 1.1), look + 180, z=p.high, loose=True)
            turn += 1


MAKE = {"exhibition": exhibition}
