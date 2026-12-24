"""Saint Basil's Cathedral, the Ivan the Great Bell Tower and the domes of the cathedrals."""

from __future__ import annotations

from functools import lru_cache

import numpy as np
from scipy.interpolate import PchipInterpolator
from shapely.geometry import Polygon

from ...mesh import Mesh
from . import shapes as S
from .shapes import BRICK, DARK, GOLD, WHITE

BASIL_BRICK = (0.36, 0.110, 0.064)
RED, PINK, DEEP_GREEN, LEAF = (0.42, 0.05, 0.04), (0.60, 0.22, 0.20), (0.04, 0.20, 0.10), (0.10, 0.30, 0.13)
BLUE, CREAM_, YELLOW_, VIOLET = (0.05, 0.17, 0.44), (0.66, 0.62, 0.42), (0.55, 0.47, 0.10), (0.20, 0.17, 0.26)

# Middle of each dome in the plan, height of its neck, greatest radius, height of the dome, top of the cross, pattern.
# Places and sizes from the map, patterns from photos: see SOURCES.
DOMES = {
    "north": ((343.6, 66.2), 27.0, 4.55, 10.4, 43.0, "stripes", (BLUE, WHITE)),
    "west": ((336.2, 47.1), 29.0, 4.35, 10.4, 45.0, "lattice", (RED, DEEP_GREEN)),
    "south": ((355.9, 41.6), 27.0, 4.55, 10.4, 43.0, "zigzag", (PINK, WHITE)),
    "east": ((362.2, 60.5), 27.0, 4.55, 10.4, 43.0, "swirl", (DEEP_GREEN, CREAM_)),
    "north-west": ((338.5, 56.7), 21.0, 2.95, 5.5, 31.5, "lattice", (YELLOW_, LEAF)),
    "south-west": ((345.3, 43.6), 21.0, 2.95, 5.5, 31.5, "lattice", (LEAF, YELLOW_)),
    "south-east": ((360.5, 51.3), 21.0, 2.95, 5.5, 31.5, "swirl", (DEEP_GREEN, (0.40, 0.55, 0.42))),
    "north-east": ((353.6, 64.6), 21.0, 2.95, 5.5, 31.5, "lattice", (VIOLET, (0.32, 0.24, 0.30))),
    "chapel": ((360.5, 68.2), 14.0, 2.65, 5.0, 24.5, "swirl", (DEEP_GREEN, (0.50, 0.30, 0.10))),
}
BELLS = (376.4, 50.7)
MIDDLE = (349.3, 54.1)

_t = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(S.ONION, axis=0).T))])
_curve = PchipInterpolator(_t / _t[-1], S.ONION)


def patterned(m: Mesh, centre, z: float, r: float, h: float, pattern: str, colours) -> None:
    """An onion dome with raised, coloured ribs, waves or scales."""
    first, second = colours
    c = np.asarray(centre, float)
    big = r > 3.5

    def skin(turn, along, lift=0.0):
        p = _curve(np.clip(along, 0, 1))
        radius = np.maximum(p[..., 0] * r * (1 + lift * np.clip(p[..., 0] * 1.6, 0, 1)), 0.03)
        return np.stack([c[0] + radius * np.cos(turn), c[1] + radius * np.sin(turn), z + p[..., 1] * h], -1)

    if pattern in ("stripes", "swirl"):
        ribs, rows = (16 if big else 12), (22 if big else 15)
        twist = 0.0 if pattern == "stripes" else 1.5
        along = np.linspace(0, 1, rows + 1)
        for k in range(ribs * 2):
            # Each stripe is a gutter of three strips: its middle stands out.
            edge = np.pi / ribs * (k + np.array([0, 0.28, 0.72, 1.0]))
            turn = edge[None] + twist * along[:, None]
            lift = np.array([0, 0.045, 0.045, 0]) if k % 2 == 0 else np.array([0, 0.018, 0.018, 0])
            v = skin(turn, np.repeat(along[:, None], 4, 1), lift)
            i = (np.arange(rows)[:, None] * 4 + np.arange(3)).ravel()
            m.add(v.reshape(-1, 3), np.concatenate([np.c_[i, i + 1, i + 5], np.c_[i, i + 5, i + 4]]), "painted_metal", first if k % 2 == 0 else second, smooth=True, solid=False)
    elif pattern == "zigzag":
        teeth, bands = 12, 15
        turn = np.arange(teeth * 2 + 1) * np.pi / teeth
        wave = np.where(np.arange(teeth * 2 + 1) % 2 == 0, 0.0, 0.055)
        for k in range(-1, bands):
            low, high = k / bands + wave, (k + 1) / bands + wave
            middle = (low + high) / 2
            v = np.stack([skin(turn, low), skin(turn, middle, 0.03), skin(turn, high)])
            n = len(turn)
            i = np.concatenate([np.arange(n - 1), np.arange(n - 1) + n])
            m.add(v.reshape(-1, 3), np.concatenate([np.c_[i, i + 1, i + n + 1], np.c_[i, i + n + 1, i + n]]), "painted_metal", first if k % 2 else second, solid=False)
    else:
        around, rows = (18 if big else 14), (17 if big else 13)
        for k in range(-1, rows):
            for colour in (second if k % 2 else first,):  # rows of scales in turn, so that each touches only the other colour
                j = np.arange(around)
                angle = (j + 0.5 * (k % 2)) * 2 * np.pi / around
                half = np.pi / around
                at = lambda da, dk, lift=0.0: skin(angle + da, np.full(len(j), (k + dk) / rows), lift)
                foot, right, top, left, peak = at(0, 0), at(half, 1), at(0, 2), at(-half, 1), at(0, 0.9, 0.075)
                v, n = np.concatenate([foot, right, top, left, peak]), len(j)
                i = np.arange(n)
                m.add(v, np.concatenate([np.c_[i + a * n, i + b * n, i + 4 * n] for a, b in ((0, 1), (1, 2), (2, 3), (3, 0))]), "painted_metal", colour, solid=False)


def on_dome(q: dict) -> bool:
    """Parts of the map that the smooth domes and crosses replace."""
    ring = np.asarray(q["ring"], float)
    c = Polygon(ring).centroid.coords[0]
    low, high = float(q.get("min_height") or 0), float(q.get("height") or 0)
    for middle, z, r, h, top, *_ in DOMES.values():
        if np.hypot(c[0] - middle[0], c[1] - middle[1]) < 2.6 and low >= z - 0.05:
            return True
    if np.hypot(c[0] - MIDDLE[0], c[1] - MIDDLE[1]) < 2.0 and low >= 40.1:
        return True
    if np.hypot(c[0] - BELLS[0], c[1] - BELLS[1]) < 2.0 and low >= 9.2:
        return True
    return False


@lru_cache(64)
def framed(w: float, h: float, frame: float, colour, kind: str = "round", depth: float = 0.16, pane=DARK) -> Mesh:
    """A window with its frame, standing on the origin."""
    m = Mesh()
    hole = S.box_shape(-w / 2, 0, w / 2, h) if kind == "flat" else S.arch(0, 0, w, h, 4, 0.7 if kind == "ogee" else 0)
    outer = S.box_shape(-w / 2 - frame, -frame * 0.6, w / 2 + frame, h + frame) if kind == "flat" else S.arch(0, -frame * 0.6, w + 2 * frame, h + frame * 1.6, 4, 0.9 if kind == "ogee" else 0)
    # The pane lies just behind the front of the frame, so the thin reveal between them can be left out.
    S.panel(m, (0, 0), (1, 0), 0, hole, 0, "glass", pane, back=False, out=depth - 0.05)
    S.panel(m, (0, 0), (1, 0), 0, Polygon(outer.exterior.coords, [hole.exterior.coords[::-1]]), 0, "stone", colour, back=False, out=depth)
    S.panel(m, (0, 0), (1, 0), 0, outer, depth, "stone", colour, back=False, front=False, out=depth)
    return m


def around(m, ring, z: float, template: Mesh, pitch: float, margin: float = 0.8, least: float = 1.6) -> None:
    """Copies of a window along every side of an outline."""
    origins, directions = [], []
    for a, b in S.sides(ring):
        length = float(np.linalg.norm(b - a))
        if length < least:
            continue
        for s in S.spread(length, max(1, int((length - margin) // pitch))):
            origins.append((*(a + (b - a) * s / length), z))
            directions.append((b - a) / length)
    m.stamp(template, origins, directions)


def belts(m, ring, levels, out: float = 0.18, h: float = 0.35, colour=WHITE) -> None:
    for z in levels:
        S.band(m, ring, z, h, out, "stone", colour)


def saint_basil(m, floor: float) -> None:
    b = lambda z: floor + z
    for name, (c, z, r, h, top, pattern, colours) in DOMES.items():
        patterned(m, c, b(z), r, h, pattern, colours)
        S.ball(m, c, b(z + h - 0.35), r * 0.13)
        S.cross(m, c, b(z + h + r * 0.12), top - z - h - r * 0.12, 117.0)
        neck = r * 0.68
        m.lathe((*c, b(z - 1.1)), [(neck, 0), (neck * 1.12, 0.35), (neck * 1.12, 0.7), (neck * 1.22, 1.0), (r * 0.8, 1.15)], "stone", WHITE, 24)
        drum_top = z - 1.1
        if r > 3.5:
            tall = S.regular(c, 6.2, 8, 27.0)
            around(m, tall, b(drum_top - 5.4), framed(0.7, 3.4, 0.28, WHITE), 9, least=0.5)
            belts(m, S.regular(c, 6.3, 8, 27.0), (b(drum_top - 1.2), b(drum_top - 6.4)), 0.25)
            wide = S.regular(c, 7.9, 8, 27.0)
            around(m, wide, b(13.4), framed(0.8, 3.2, 0.3, WHITE, "ogee"), 9, least=0.5)
            belts(m, wide, (b(12.6), b(17.6), b(18.8)), 0.3, 0.4)
            for p, q in S.sides(S.regular(c, 8.3, 8, 27.0)):  # white gables around the foot of the drum
                length = float(np.linalg.norm(q - p))
                outer = Polygon([(0.1, 0), (length - 0.1, 0), (length * 0.86, 1.0), (length / 2, 2.1), (length * 0.14, 1.0)])
                S.panel(m, p, q, b(19.3), outer, 0.5, "stone", WHITE)
                S.panel(m, p, q, b(19.35), Polygon([(0.45, 0), (length - 0.45, 0), (length * 0.78, 0.8), (length / 2, 1.6), (length * 0.22, 0.8)]), 0, "brick", BASIL_BRICK, back=False, out=0.04)
        else:
            tall = S.regular(c, r * 1.42, 8, 27.0)
            around(m, tall, b(drum_top - 3.6), framed(0.4, 2.2, 0.18, WHITE), 9, least=0.3)
            belts(m, tall, (b(drum_top - 0.5), b(drum_top - 4.4)), 0.22, 0.3)
    # The central church of the Intercession: octagon, tent with coloured tiles, neck and gilded dome
    c, turn = MIDDLE, 27.0
    eight = S.regular(c, 9.0, 8, turn)
    around(m, eight, b(33.6), framed(0.8, 3.6, 0.3, WHITE, "ogee"), 9, least=0.5)
    belts(m, S.regular(c, 9.2, 8, turn), (b(38.9), b(39.7)), 0.45, 0.4)
    around(m, S.regular(c, 13.0, 8, turn), b(23.4), framed(1.0, 3.6, 0.35, WHITE, "ogee"), 9, least=0.5)
    belts(m, S.regular(c, 13.0, 8, turn), (b(28.4),), 0.5, 0.5)
    tent = S.regular(c, 8.6, 8, turn)
    for p, q in S.sides(tent):
        length = float(np.linalg.norm(q - p))
        for k, (w, h) in enumerate(((1.0, 2.6), (0.7, 1.9))):
            u, inward = (q - p) / length, np.array([-(q - p)[1], (q - p)[0]]) / length
            at = p + (q - p) * 0.5 + inward * k * 0.55
            S.panel(m, at - u * length * w / 2, at + u * length * w / 2, b(40.1), Polygon([(0, 0), (length * w, 0), (length * w * 0.86, h * 0.5), (length * w / 2, h), (length * w * 0.14, h * 0.5)]), 0.3, "stone", WHITE)
            S.panel(m, at - u * length * w / 2, at + u * length * w / 2, b(40.1), S.arch(length * w / 2, 0.1, length * w * 0.62, h * 0.62, 6), 0, "brick", BASIL_BRICK, back=False, out=0.04)
    S.tent(m, tent, b(40.2), b(54.4), 0.27, (0.40, 0.13, 0.07), (0.07, 0.22, 0.13), "roof_tiles", eaves=0.1)
    # Green and white glazed tiles in the brick of the tent
    points, ways = [], []
    for p, q in S.sides(tent):
        u = (q - p) / np.linalg.norm(q - p)
        middle = np.asarray(c)
        for row in range(1, 11):
            t = row / 11 * 0.73
            for x in ((0.3, 0.7) if row % 2 else (0.5,)):
                foot = p + (q - p) * x
                points.append((*(foot + (middle - foot) * t), b(40.2 + 14.2 * row / 11)))
                ways.append(u)
    m.stamp(_tile(), points, ways)
    neck = S.regular(c, 2.4, 8, turn)
    S.walls(m, neck, b(54.0), b(57.2), "brick", BASIL_BRICK)
    belts(m, neck, (b(54.2), b(55.0), b(56.7)), 0.28, 0.45)
    S.onion(m, c, b(57.0), 2.05, 4.9, crossed=0)
    S.cross(m, c, b(62.0), 65.0 - 62.0, 117.0)
    # The bell tower at the south-east corner
    base = S.regular(BELLS, 6.6, 8, turn)
    S.storey(m, base, b(9.2), b(13.8), 1, 1.6, 3.4, 0.5, thick=0.6, trim=("stone", WHITE, 0.25))
    S.lid(m, base, b(9.9), "stone", S.STONE)
    belts(m, base, (b(9.0), b(13.5)), 0.3, 0.4)
    S.tent(m, base, b(13.9), b(29.6), 0.07, S.GREEN, WHITE, dormers=1, dormer_size=(0.8, 1.2), dormer_at=0.10, eaves=0.25)
    m.lathe((*BELLS, b(29.2)), [(0.5, 0), (0.5, 1.0)], "stone", WHITE, 10)
    S.onion(m, BELLS, b(30.1), 0.85, 1.7, "painted_metal", DEEP_GREEN, 16)
    S.cross(m, BELLS, b(31.8), 2.5, 117.0)


@lru_cache(4)
def _tile() -> Mesh:
    m = Mesh()
    S.panel(m, (0, 0), (1, 0), 0, Polygon([(0, -0.35), (0.3, 0), (0, 0.35), (-0.3, 0)]), 0.3, "painted_metal", (0.10, 0.30, 0.20), back=False, out=0.14, solid=False)
    return m


def ivan(m, ring, floor: float, foot: float) -> None:
    """The bell tower of 81 m: three octagons that grow slimmer, a round drum with the golden letters, the dome."""
    c, b = np.array([44.75, -143.1]), (lambda z: floor + z)
    turn = 22.5 + float(np.degrees(np.arctan2(*(np.asarray(ring[1]) - ring[0])[::-1]))) % 45 - 22.5
    first, second, third = (S.regular(c, w, 8, turn) for w in (14.2, 10.3, 8.3))
    S.loft(m, S.grow(first, 0.9), [(1, foot), (1, b(1.8))], "stone_blocks", (0.55, 0.53, 0.47))
    S.loft(m, first, [(1.05, b(1.8)), (1.0, b(15.5))], "plaster", WHITE)
    S.storey(m, first, b(15.5), b(23.0), 1, 2.6, 5.4, 0.7, "plaster", WHITE, thick=1.6, trim=("stone", WHITE, 0.3))
    S.lid(m, first, b(16.0), "stone", S.STONE)
    S.loft(m, first, [(1, b(23.0)), (1, b(25.0))], "plaster", WHITE)
    belts(m, first, (b(15.2), b(23.2), b(24.8)), 0.4, 0.4)
    around(m, S.grow(first, 0.25), b(7.0), framed(0.7, 2.6, 0.2, WHITE), 20)
    S.loft(m, second, [(1.04, b(25.2)), (1.0, b(38.5))], "plaster", WHITE)
    S.storey(m, second, b(38.5), b(44.4), 1, 1.8, 4.2, 0.6, "plaster", WHITE, thick=1.2, trim=("stone", WHITE, 0.22))
    S.lid(m, second, b(39.0), "stone", S.STONE)
    S.loft(m, second, [(1, b(44.4)), (1, b(46.0))], "plaster", WHITE)
    belts(m, second, (b(38.2), b(44.6), b(45.8)), 0.35, 0.35)
    around(m, S.grow(second, 0.12), b(31.0), framed(0.5, 1.8, 0.16, WHITE), 20)
    S.storey(m, third, b(46.2), b(51.2), 1, 1.3, 3.2, 0.7, "plaster", WHITE, thick=0.9, trim=("stone", WHITE, 0.18))
    S.lid(m, third, b(46.6), "stone", S.STONE)
    S.lid(m, third, b(51.2), "stone", S.STONE)
    belts(m, third, (b(50.9),), 0.35, 0.4)
    # Two rows of pointed gables lead from the octagon to the drum
    for k, (w, z) in enumerate(((8.1, 51.4), (7.6, 52.6))):
        for p, q in S.sides(S.regular(c, w, 16, turn + 11.25 * k)):
            length = float(np.linalg.norm(q - p))
            S.panel(m, p, q, b(z), Polygon([(0, 0), (length, 0), (length * 0.88, 0.7), (length / 2, 1.5), (length * 0.12, 0.7)]), 0.4, "stone", WHITE)
    S.drum(m, c, 3.65, b(51.2), b(62.6), WHITE, 8, glass=0.45)
    for z in (62.8, 64.0, 65.2):  # three bands of golden letters on blue
        m.lathe((*c, b(z)), [(3.72, 0), (3.72, 0.95)], "painted_metal", (0.02, 0.035, 0.11), 32)
        m.lathe((*c, b(z)), [(3.80, 0.95), (3.80, 1.15), (3.70, 1.16)], "gold", GOLD, 32)
        letters = Polygon([(-0.13, 0.12), (0.13, 0.12), (0.13, 0.28), (0.02, 0.28), (0.02, 0.65), (0.13, 0.65), (0.13, 0.82), (-0.13, 0.82)])
        for a in np.arange(44) * 2 * np.pi / 44:
            u = np.array([-np.sin(a), np.cos(a)])
            p = c + np.array([np.cos(a), np.sin(a)]) * 3.74
            S.panel(m, p, p + u, b(z), letters, 0, "gold", GOLD, back=False, out=0.02)
    S.onion(m, c, b(66.3), 4.15, 9.0, "gold", GOLD, 36, crossed=5.4, angle=60.0)


def belfry(m, floor: float) -> None:
    """Gilded dome and drum of the Assumption Belfry and the small tent of the Filaret annex."""
    c, b = np.array([37.8, -123.5]), (lambda z: floor + z)
    for k, (w, z) in enumerate(((9.0, 38.0), (8.6, 39.4), (8.2, 40.8))):
        for p, q in S.sides(S.regular(c, w, 16, 11.25 * k)):
            length = float(np.linalg.norm(q - p))
            S.panel(m, p, q, b(z), Polygon([(0, 0), (length, 0), (length * 0.88, 0.8), (length / 2, 1.7), (length * 0.12, 0.8)]), 0.4, "stone", WHITE)
    S.drum(m, c, 3.75, b(37.5), b(49.4), WHITE, 8, glass=0.3)
    S.onion(m, c, b(49.4), 4.15, 6.6, "gold", GOLD, 32, S.HELMET, 4.0, 60.0)
    c = np.array([30.2, -109.2])
    S.tent(m, S.regular(c, 5.4, 8, 15), b(36.0), b(42.0), 0.05, S.GREEN_PALE, WHITE, eaves=0.2)
    S.cross(m, c, b(42.0), 2.4, 60.0)


def replaced_by_bells(q: dict) -> bool:
    c = Polygon(q["ring"]).centroid.coords[0]
    low = float(q.get("min_height") or 0)
    if np.hypot(c[0] - 44.7, c[1] + 143.1) < 1.5:
        return True
    if np.hypot(c[0] - 37.8, c[1] + 123.5) < 1.2 and low >= 35:
        return True
    return np.hypot(c[0] - 30.2, c[1] + 109.2) < 1.0 and low >= 32


# Stepped discs of the map become smooth drums and domes: middle, radius of the drum, top of the drum, dome radius and height, surface.
SILVER = ("roof_metal", (0.55, 0.57, 0.60))
ARCHANGEL = [((20.2, -200.7), 3.25, 19.5, 32.5, 3.75, 7.4, ("gold", GOLD))] + [(p, 2.3, 19.5, 29.6, 2.65, 5.9, SILVER) for p in ((15.4, -209.2), (24.9, -191.9), (27.0, -207.7), (13.3, -193.4))]


GILDED = ("gold", GOLD)
DORMITION = [((-24.1, -118.5), 4.6, 20.0, 32.0, 5.15, 8.4, GILDED)] + [(p, 3.7, 20.0, 28.4, 4.15, 5.8, GILDED) for p in ((-13.7, -124.4), (-30.1, -129.0), (-18.4, -107.8), (-34.9, -112.5))]


def on_drum(q: dict, drums) -> bool:
    ring = Polygon(q["ring"])
    c = ring.centroid.coords[0]
    return float(q.get("min_height") or 0) >= 19 and len(q["ring"]) >= 24 and any(np.hypot(c[0] - p[0], c[1] - p[1]) < 0.5 for p, *_ in drums) and ring.area < 80


def five_domes(m, floor: float, drums) -> None:
    for c, r, z0, z1, R, h, skin in drums:
        S.drum(m, c, r, floor + z0, floor + z1, WHITE, 8)
        S.onion(m, c, floor + z1, R, h, *skin, 28, S.HELMET if skin is SILVER or R < 4.5 else S.ONION, 3.2, 60.0)


def dormition(m, ring, floor: float) -> None:
    """The belt of small blind arches half way up the limestone walls."""
    ring = np.asarray(Polygon(ring).simplify(0.4).exterior.coords)[:-1]
    ring = ring if Polygon(ring).exterior.is_ccw else ring[::-1]
    around(m, ring, floor + 8.6, framed(0.95, 2.1, 0.2, (0.60, 0.57, 0.50), pane=(0.50, 0.47, 0.40)), 1.5, 0.3, 1.2)


def bells(m, floor: float) -> None:
    """The great arches of the belfry, with a bell in the middle one."""
    for a, b in ((np.array([28.3, -115.4]), np.array([33.2, -130.5])), (np.array([47.7, -132.8]), np.array([40.3, -110.3]))):
        length = float(np.linalg.norm(b - a))
        u = (b - a) / length
        middle = (a + b) / 2
        m.stamp(framed(4.6, 6.0, 0.4, WHITE), (*middle, floor + 28.6), u)
        for side in (-1, 1):
            m.stamp(framed(3.4, 2.3, 0.3, WHITE), (*(middle + u * side * 5.4), floor + 33.0), u)
            m.stamp(framed(1.3, 2.4, 0.25, WHITE), (*(middle + u * side * 5.4), floor + 28.8), u)
        m.lathe((*middle, floor + 29.4), [(1.45, 0), (1.35, 0.15), (1.05, 0.8), (0.9, 1.6), (0.8, 2.0), (0.3, 2.25), (0.05, 2.7)], "painted_metal", (0.075, 0.07, 0.05), 20, solid=False)


LETTERS = {"Л": [((-0.6, -1), (-0.15, 1)), ((-0.25, 1), (0.6, 1)), ((0.52, 1), (0.52, -1))], "Е": [((-0.5, -1), (-0.5, 1)), ((-0.5, 0.9), (0.5, 0.9)), ((-0.5, 0), (0.35, 0)), ((-0.5, -0.9), (0.5, -0.9))],
           "Н": [((-0.52, -1), (-0.52, 1)), ((0.52, -1), (0.52, 1)), ((-0.52, 0), (0.52, 0))], "И": [((-0.52, -1), (-0.52, 1)), ((0.52, -1), (0.52, 1)), ((-0.52, -0.9), (0.52, 0.9))]}


def lenin(m, floor: float) -> None:
    """The name above the door of the mausoleum: red on a black band."""
    a = np.radians(48.0)
    n, u = np.array([np.cos(a), np.sin(a)]), np.array([-np.sin(a), np.cos(a)])
    front = np.array([157.2, 199.3])
    left, right = front - u * 3.6, front + u * 3.6
    S.panel(m, left, right, floor + 3.3, S.box_shape(0, 0, 7.2, 1.5), 0.3, "marble", (0.02, 0.02, 0.022), back=False, out=0.25)
    for k, letter in enumerate("ЛЕНИН"):
        for p, q in LETTERS[letter]:
            p, q = (np.array([3.6 + (k - 2) * 1.2 + s[0] * 0.72 * 0.55, 0.75 + s[1] * 0.42]) for s in (p, q))
            side = np.array([-(q - p)[1], (q - p)[0]]) / np.linalg.norm(q - p) * 0.07
            S.panel(m, left, right, floor + 3.3, Polygon([p - side, q - side, q + side, p + side]), 0, "marble", (0.30, 0.04, 0.035), back=False, out=0.27)
