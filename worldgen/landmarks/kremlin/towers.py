"""The twenty towers. Places and outlines come from the map, heights from published tables."""

from __future__ import annotations

import numpy as np
from shapely.geometry import Polygon

from . import shapes as S
from .shapes import BRICK, DARK, GOLD, GREEN, GREEN_LIGHT, GREEN_PALE, RIB, WHITE

# Height to the tip in metres, with star or weather vane.
# https://ru.wikipedia.org/wiki/Башни_Московского_Кремля, table of the towers
HEIGHTS = {
    "kutafya": 13.5, "troitskaya": 80.0, "komendantskaya": 41.25, "oruzheynaya": 38.9, "borovitskaya": 54.05, "vodovzvodnaya": 61.25,
    "blagoveshchenskaya": 32.45, "taynitskaya": 38.4, "first_unnamed": 34.15, "second_unnamed": 30.2, "petrovskaya": 27.15,
    "beklemishevskaya": 46.2, "konstantino_eleninskaya": 36.8, "nabatnaya": 38.0, "tsarskaya": 16.7, "spasskaya": 71.0,
    "senatskaya": 34.3, "nikolskaya": 70.4, "uglovaya_arsenalnaya": 60.2, "srednyaya_arsenalnaya": 38.9,
}
STARS = {"spasskaya", "nikolskaya", "troitskaya", "borovitskaya", "vodovzvodnaya"}

# Square towers from the foot up. Sizes are (long side, short side) of the mapped outline of each tier.
#   shaft: height of its corbels; parapet: height of its top; tier: size, top, arches in a long side;
#   tent: top, fraction left at the top, dormers in a side; belfry: size, top, arches in a side; roof: tip of the small tent
SQUARE = {
    "komendantskaya": dict(shaft=20.9, parapet=23.0, tier=(9.2, 6.5, 25.6, 1), tent=(32.4, 0.62, 2), belfry=(5.6, 4.2, 36.6, 2), roof=39.6),
    "oruzheynaya": dict(shaft=16.6, parapet=18.9, tier=(7.2, 7.0, 21.4, 2), tent=(27.6, 0.55, 2), belfry=(4.2, 4.1, 32.2, 2), roof=37.0),
    "blagoveshchenskaya": dict(shaft=9.6, parapet=11.9, tier=(8.3, 6.8, 14.4, 3), tent=(20.8, 0.66, 2), belfry=(5.3, 4.3, 25.0, 3), roof=30.6),
    "taynitskaya": dict(shaft=9.0, parapet=11.5, tier=(14.3, 11.6, 15.4, 4), tent=(24.2, 0.55, 2), belfry=(8.0, 6.4, 29.8, 4), roof=36.6),
    "first_unnamed": dict(shaft=10.0, parapet=12.4, tier=(9.5, 8.7, 15.6, 2), tent=(24.6, 0.70, 2), belfry=(6.5, 5.9, 28.8, 2), roof=32.4),
    "second_unnamed": dict(shaft=10.4, parapet=12.9, tier=(7.4, 6.8, 15.2, 2), tent=(21.6, 0.58, 1), belfry=(4.2, 3.9, 25.0, 2), roof=28.6, sides=8),
    "petrovskaya": dict(shaft=10.6, parapet=13.2, tier=(7.2, 6.6, 16.6, 2), tent=None, belfry=(6.1, 5.7, 19.8, 1), roof=25.4),
    "konstantino_eleninskaya": dict(shaft=11.6, parapet=14.4, tier=(13.0, 12.4, 18.0, 3), tent=(25.6, 0.60, 3), belfry=(7.2, 6.4, 30.2, 2), roof=35.0),
    "nabatnaya": dict(shaft=12.4, parapet=14.8, tier=(8.0, 7.9, 18.2, 2), tent=(27.6, 0.62, 2), belfry=(5.0, 4.9, 32.8, 2), roof=36.2),
    "senatskaya": dict(shaft=13.2, parapet=15.6, tier=(8.0, 6.9, 18.6, 2), tent=(26.0, 0.68, 2), belfry=(5.6, 4.9, 29.6, 3), roof=32.8, colour=GREEN_PALE),
    "srednyaya_arsenalnaya": dict(shaft=17.6, parapet=20.0, tier=(8.2, 6.9, 23.2, 1), tent=(29.4, 0.68, 2), belfry=(5.3, 4.2, 33.6, 2), roof=37.2),
}


def oriented(ring):
    """Middle, long side, short side and direction of the long side (degrees from east)."""
    box = np.asarray(Polygon(ring).minimum_rotated_rectangle.exterior.coords)[:4]
    s, t = box[1] - box[0], box[2] - box[1]
    if np.hypot(*s) < np.hypot(*t):
        s, t = t, s
    return box.mean(0), float(np.hypot(*s)), float(np.hypot(*t)), float(np.degrees(np.arctan2(s[1], s[0])))


def shaft(m, ring, foot: float, base: float, top: float, slits: int = 2, batter: float = 0.35, colour=BRICK, plinth: float = 1.6) -> None:
    """Brick walls that lean in a little, on a course of white stone, with rows of slits."""
    ring = np.asarray(ring)
    wide = S.grow(ring, batter)
    S.loft(m, wide, [(1, foot), (1, base + 0.2)], "stone_blocks", WHITE, close=False)
    low, high = S.grow(ring, batter * 0.9), ring
    n = len(ring)
    v = np.concatenate([np.c_[low, np.full(n, base + plinth * 0.4)], np.c_[high, np.full(n, top)]])
    S.loft(m, wide, [(1, base + 0.2), (1, base + plinth * 0.4)], "stone_blocks", WHITE)
    i = np.arange(n)
    j = np.roll(i, -1)
    m.add(v, np.concatenate([np.c_[i, j, j + n], np.c_[i, j + n, i + n]]), "brick", colour)
    S.lid(m, ring, top, "brick", colour)
    for k, z in enumerate(np.linspace(base + (top - base) * 0.42, base + (top - base) * 0.78, slits)):
        for a, b in S.sides(ring):
            length = float(np.linalg.norm(b - a))
            for x in S.spread(length, max(1, int(length // 6)) if n < 9 else (1 if k % 2 else 0) or 1):
                S.panel(m, a, b, z, S.arch(x, 0, 0.55, 1.3, 4), 0, "glass", DARK, back=False, out=batter * 0.9 * (top - z) / (top - base) + 0.03)


def finish(m, name: str, centre, z: float, base: float, angle: float) -> None:
    """Star or weather vane, up to the published height."""
    tip = base + HEIGHTS[name]
    if name in STARS:
        span = {"spasskaya": 3.75, "troitskaya": 3.75, "nikolskaya": 3.75, "borovitskaya": 3.2, "vodovzvodnaya": 3.0}[name]
        S.star(m, centre, tip - span * 0.526, span, angle)
    else:
        S.vane(m, centre, z, tip - z)


def square(m, name: str, ring, base: float, foot: float) -> None:
    spec = SQUARE[name]
    centre, long, short, angle = oriented(ring)
    out = 0.5
    body = S.rect(centre, long - 2 * out, short - 2 * out, angle)
    colour = spec.get("colour", GREEN)
    shaft(m, body, foot, base, base + spec["shaft"], slits=2)
    corbels = 1.1
    S.parapet(m, body, base + spec["shaft"], out, corbels, spec["parapet"] - spec["shaft"] - corbels, teeth=0)
    deck = base + spec["shaft"] + corbels
    w, d, top, arches = spec["tier"]
    tier = S.rect(centre, min(w, long - 1.6), min(d, short - 1.6), angle)
    count = lambda length: max(1, round(arches * length / w))
    S.storey(m, tier, deck, base + top, count, 1.7, (base + top - deck) * 0.72, (base + top - deck) * 0.1, thick=0.7, trim=("stone", WHITE, 0.16))
    S.lid(m, tier, base + top - 0.05, "brick", BRICK)
    z = base + top
    under = tier
    if spec["tent"]:
        end, left, dormers = spec["tent"]
        S.tent(m, tier, z + 0.3, base + end, left, colour, RIB, dormers=dormers, dormer_size=(1.05, 1.25), dormer_at=0.12)
        under, z = S.scaled(tier, left), base + end
    w, d, top, arches = spec["belfry"]
    bells = S.rect(centre, w, d, angle)
    if spec["tent"]:
        S.band(m, bells, z - 0.1, 0.35, 0.3)
    else:
        S.band(m, under, z, 0.3, 0.35)
        z += 0.3
    height = base + top - z
    S.storey(m, bells, z, base + top, lambda length: max(1, round(arches * length / w)), 1.25, height * 0.62, height * 0.16, thick=0.55, trim=("stone", WHITE, 0.1), margin=0.5)
    S.lid(m, bells, z + 0.4, "stone", S.STONE)
    S.band(m, bells, z + height * 0.9, 0.22, 0.14)
    S.lid(m, bells, base + top - 0.02, "brick", BRICK)
    roof = S.regular(centre, min(w, d) * 1.02, 8, angle) if spec.get("sides") == 8 else bells
    S.tent(m, roof, base + top + 0.3, base + spec["roof"], 0.0, colour, RIB, dormers=0 if spec["roof"] - top < 4.5 else 1, dormer_size=(0.6, 0.8), dormer_at=0.25, middle=False)
    finish(m, name, centre, base + spec["roof"] - 0.3, base, angle)


def tube(m, centre, rows, base: float, surface="brick", colour=BRICK, segments: int = 32) -> None:
    m.lathe((*centre, base), rows, surface, colour, segments)


def windows_around(m, centre, r: float, z: float, count: int, w: float, h: float, turn: float = 0.0) -> None:
    for a in np.radians(turn) + np.arange(count) * 2 * np.pi / count:
        n, u = np.array([np.cos(a), np.sin(a)]), np.array([-np.sin(a), np.cos(a)])
        p = np.asarray(centre) + n * r
        S.panel(m, p, p + u, z, S.arch(0, 0, w, h, 6), 0, "glass", DARK, back=False, out=0.05)


def round_tower(m, name: str, ring, base: float, foot: float) -> None:
    centre, long, short, angle = oriented(ring)
    b = lambda z: base + z
    r = {"vodovzvodnaya": 5.5, "beklemishevskaya": 4.1, "uglovaya_arsenalnaya": 7.65}[name]
    if name == "vodovzvodnaya":
        tube(m, centre, [(r + 0.9, foot - base), (r + 0.9, 0.6), (r + 0.45, 3.2), (r + 0.45, 3.4)], base, "stone_blocks", WHITE)
        tube(m, centre, [(r + 0.4, 3.4), (r + 0.1, 12.0), (r, 21.0)], base)
        for z in (5.4, 7.4, 9.4, 11.4):  # the lower half is laid in relief courses
            tube(m, centre, [(r + 0.35, z), (r + 0.42, z + 0.05), (r + 0.42, z + 0.35), (r + 0.1, z + 0.4)], base, colour=S.BRICK_DARK)
        tube(m, centre, [(r, 12.4), (r + 0.22, 12.45), (r + 0.22, 12.8), (r, 12.85)], base, "stone", WHITE)
        windows_around(m, centre, r + 0.06, b(14.6), 8, 0.9, 2.2)
        S.parapet(m, S.regular(centre, 2 * r, 24, angle), b(20.4), 0.62, 1.4, 0.9, 1.9, w=1.0, gap=0.55)
        drum1, drum2 = S.regular(centre, 8.2, 16, angle), S.regular(centre, 7.0, 8, angle)
        S.storey(m, drum1, b(21.8), b(28.6), 1, 0.8, 2.6, 2.6, open_=False, trim=("stone", WHITE, 0.12))
        S.band(m, drum1, b(28.4), 0.4, 0.3)
        S.storey(m, drum2, b(28.8), b(32.6), 1, 1.1, 2.4, 0.6, open_=False, trim=("stone", WHITE, 0.14))
        S.tent(m, drum2, b(32.9), b(41.6), 0.52, GREEN_PALE, S.RIB, dormers=1, dormer_size=(1.0, 1.4), dormer_at=0.05)
        lantern = S.regular(centre, 3.5, 8, angle)
        S.storey(m, lantern, b(41.6), b(46.6), 1, 0.75, 3.0, 0.8, thick=0.3, trim=("stone", WHITE, 0.1))
        S.band(m, lantern, b(41.6), 0.3, 0.25)
        S.tent(m, lantern, b(46.9), b(57.6), 0.06, GREEN_PALE, S.RIB, dormers=1, dormer_size=(0.55, 0.7), dormer_at=0.05)
        finish(m, name, centre, b(57.6), base, angle)
    elif name == "beklemishevskaya":
        tube(m, centre, [(r + 0.8, foot - base), (r + 0.8, 0.5), (r + 0.55, 1.2)], base, "stone_blocks", WHITE)
        tube(m, centre, [(r + 0.5, 1.2), (r + 0.05, 14.0), (r, 20.2)], base)
        windows_around(m, centre, r + 0.2, b(8.0), 6, 0.45, 1.2)
        windows_around(m, centre, r + 0.05, b(15.0), 6, 0.45, 1.2, 30)
        S.parapet(m, S.regular(centre, 2 * r, 20, angle), b(19.6), 0.55, 2.3, 2.6, 0)
        drum1, drum2 = S.regular(centre, 6.6, 16, angle), S.regular(centre, 5.4, 8, angle)
        S.storey(m, drum1, b(21.9), b(27.4), 1, 0.7, 1.5, 3.4, open_=False)
        S.band(m, drum1, b(27.2), 0.35, 0.3)
        S.tent(m, drum2, b(27.8), b(36.4), 0.52, GREEN_PALE, S.RIB, dormers=1, dormer_size=(0.95, 1.5), dormer_at=0.12)
        lantern = S.regular(centre, 2.8, 8, angle)
        S.storey(m, lantern, b(36.4), b(39.8), 1, 0.62, 2.1, 0.7, thick=0.25, trim=("stone", WHITE, 0.08))
        S.tent(m, lantern, b(40.1), b(44.6), 0.0, GREEN_PALE, S.RIB)
        finish(m, name, centre, b(44.4), base, angle)
    else:
        facets = S.regular(centre, 2 * r, 16, angle)
        S.loft(m, facets, [(1.14, foot), (1.13, b(0.8)), (1.05, b(4.0)), (1.045, b(4.3))], "stone_blocks", WHITE)
        S.loft(m, facets, [(1.04, b(4.3)), (1.0, b(23.0))], "brick", BRICK)
        windows_around(m, centre, r + 0.1, b(15.0), 8, 0.6, 1.6)
        S.parapet(m, facets, b(22.4), 0.65, 2.4, 3.6, 0)
        drum1, drum2 = S.regular(centre, 12.0, 16, angle), S.regular(centre, 9.8, 16, angle)
        S.loft(m, drum1, [(1, b(24.6)), (1, b(33.2)), (0.9, b(34.4))], "brick", BRICK)
        S.band(m, drum1, b(32.6), 0.35, 0.25)
        S.storey(m, drum2, b(33.4), b(37.0), 1, 0.7, 1.6, 0.9, open_=False)
        eight = S.regular(centre, 8.2, 8, angle)
        S.tent(m, eight, b(37.3), b(49.6), 0.40, GREEN, S.RIB, dormers=1, dormer_size=(1.1, 1.6), dormer_at=0.10)
        lantern = S.regular(centre, 3.1, 8, angle)
        S.storey(m, lantern, b(49.6), b(54.0), 1, 0.7, 2.4, 0.8, thick=0.3, trim=("stone", WHITE, 0.08))
        S.tent(m, lantern, b(54.3), b(58.4), 0.0, GREEN, S.RIB)
        finish(m, name, centre, b(58.2), base, angle)


def pinnacle(m, centre, z: float, h: float, w: float = 0.7, colour=WHITE, tip=True) -> None:
    """A small white stone spire."""
    m.box((*centre[:2], z), (w, w, h * 0.3), "stone", colour, heading=45, solid=False)
    m.box((*centre[:2], z + h * 0.3), (w * 1.35, w * 1.35, h * 0.05), "stone", colour, heading=45, solid=False)
    m.lathe((*centre[:2], z + h * 0.35), [(w * 0.52, 0), (0.04, h * 0.62)], "stone", colour, 6, solid=False)
    if tip:
        S.ball(m, centre, z + h * 0.95, w * 0.16, segments=6)


def passage(m, centre, facing: float, w: float, d: float, foot: float, base: float, top: float, gate, colour=BRICK, surface="brick", side: float = 0.0, frame=True) -> np.ndarray:
    """A block with a vaulted way through it. facing is the outward direction in degrees. Returns its outline."""
    a = np.radians(facing)
    n, u = np.array([np.cos(a), np.sin(a)]), np.array([-np.sin(a), np.cos(a)])
    left, right = np.asarray(centre) + n * d / 2 - u * w / 2, np.asarray(centre) + n * d / 2 + u * w / 2
    gate_w, gate_h = gate
    x = w / 2 + side
    hole = S.arch(x, base - foot, gate_w, gate_h, 12)
    body = Polygon([(0, 0), (w, 0), (w, top - foot), (0, top - foot)], [hole.exterior.coords[::-1]])
    S.panel(m, left, right, foot, body, d, surface, colour)
    back = left - n * d, right - n * d
    if frame:
        for p, q in ((left, right), (back[1], back[0])):
            around = Polygon(S.arch(x if p is left else w - x, base - foot, gate_w + 1.3, gate_h + 0.65, 12).exterior.coords, [S.arch(x if p is left else w - x, base - foot, gate_w, gate_h, 12).exterior.coords[::-1]])
            S.panel(m, p, q, foot, around, 0.3, "stone_blocks", WHITE, back=False, out=0.18)
    near, far = left + u * (x - gate_w / 2), left + u * (x + gate_w / 2)
    m.quad(*[(*p, base + 0.02) for p in (near, far, far - n * d, near - n * d)], "cobble", (0.20, 0.19, 0.18))
    return np.array([left, right, right - n * d, left - n * d])


def leaves(m, centre, facing: float, d: float, base: float, gate, inside: float = 2.2) -> None:
    """Open wooden doors that rest against the walls of the way."""
    a = np.radians(facing)
    n, u = np.array([np.cos(a), np.sin(a)]), np.array([-np.sin(a), np.cos(a)])
    for side in (-1, 1):
        p = np.asarray(centre) + n * (d / 2 - inside) + u * side * (gate[0] / 2 - 0.12)
        m.beam((*p, base + gate[1] * 0.33), (*(p - n * gate[0] * 0.48), base + gate[1] * 0.33), 0.14, gate[1] * 0.64, "wood", (0.12, 0.07, 0.04))


STROKES = {"I": [((0, -1), (0, 1))], "V": [((-0.5, 1), (0, -1)), ((0.5, 1), (0, -1))], "X": [((-0.5, 1), (0.5, -1)), ((0.5, 1), (-0.5, -1))]}
WIDTH = {"I": 0.55, "V": 1.15, "X": 1.15}


def clock(m, a, b, x: float, z: float, r: float = 3.06) -> None:
    """The Kremlin clock: black dial 6.12 m across, gilded ring, Roman numbers 0.72 m high, hands of 2.97 and 3.27 m."""
    circle = lambda q, n=48: np.c_[x + q * np.cos(np.arange(n) * 2 * np.pi / n), q * np.sin(np.arange(n) * 2 * np.pi / n)]
    S.panel(m, a, b, z, Polygon(circle(r)), 0.25, "painted_metal", (0.010, 0.010, 0.011), back=False, out=0.22)
    S.panel(m, a, b, z, Polygon(circle(r * 1.04), [circle(r * 0.955)[::-1]]), 0.12, "gold", GOLD, back=False, out=0.32)
    S.panel(m, a, b, z, Polygon(circle(r * 0.665), [circle(r * 0.645)[::-1]]), 0.05, "gold", GOLD, back=False, out=0.26)
    a_, b_ = np.asarray(a, float), np.asarray(b, float)

    def bar(p, q, width, out):
        p, q = np.asarray(p, float), np.asarray(q, float)
        along = (q - p) / np.linalg.norm(q - p)
        side = np.array([-along[1], along[0]]) * width / 2
        S.panel(m, a_, b_, z, Polygon([p - side, q - side, q + side, p + side]), 0, "gold", GOLD, back=False, out=out)

    for hour, text in enumerate(("XII", "I", "II", "III", "IIII", "V", "VI", "VII", "VIII", "IX", "X", "XI")):
        turn = np.radians(90 - 30 * hour)
        up, right = np.array([np.cos(turn), np.sin(turn)]), np.array([np.sin(turn), -np.cos(turn)])
        middle = np.array([x, 0]) + up * r * 0.80
        total = sum(WIDTH[c] for c in text)
        at = -total / 2
        for c in text:
            for p, q in STROKES[c]:
                place = lambda s: middle + (right * (at + WIDTH[c] / 2 + s[0] * 0.8) + up * s[1]) * 0.36
                bar(place(p), place(q), 0.085, 0.27)
            at += WIDTH[c]
    for minute in range(60):
        if minute % 5:
            t = np.radians(6 * minute)
            d = np.array([np.cos(t), np.sin(t)])
            bar(np.array([x, 0]) + d * r * 0.935, np.array([x, 0]) + d * r * 0.965, 0.05, 0.27)
    for turn, length, width, out in ((90 - 305, 2.97 * 0.72, 0.20, 0.32), (90 - 60, 3.27 * 0.86, 0.14, 0.35)):  # ten past ten
        d = np.array([np.cos(np.radians(turn)), np.sin(np.radians(turn))])
        bar(np.array([x, 0]) - d * 0.5, np.array([x, 0]) + d * length, width, out)


def arcade(m, ring, z: float, h: float, count, spires: float = 3.2, w: float = 1.2) -> None:
    """The white stone lace on top of the Trinity and Saviour towers: arches, gables and pinnacles."""
    S.band(m, ring, z - 0.35, 0.35, 0.35)
    S.storey(m, ring, z, z + h, count, w, h * 0.72, h * 0.12, "stone", WHITE, thick=0.5, pointed=0.5)
    S.band(m, ring, z + h - 0.1, 0.22, 0.2)
    S.lid(m, S.grow(ring, -0.4), z + 0.05, "stone", S.STONE)
    for a, b in S.sides(ring):
        length = float(np.linalg.norm(b - a))
        n = count(length) if callable(count) else count
        u = (b - a) / length
        pinnacle(m, a, z + h * 0.2, spires * 1.7, 0.95)
        steps = max(1, n // 2)
        for s in S.spread(length, steps):
            gable = Polygon([(s - length / steps * 0.42, 0), (s + length / steps * 0.42, 0), (s + length / steps * 0.16, 0.8), (s, 1.9), (s - length / steps * 0.16, 0.8)])
            S.panel(m, a, b, z + h + 0.1, gable, 0.35, "stone", WHITE, out=0.05)
        for s in np.arange(1, steps) * length / steps:
            pinnacle(m, a + u * s, z + h * 0.6, spires, 0.6)


def octagon_top(m, name, centre, facing, w: float, z0: float, z1: float, tip: float, colour, rib, base) -> None:
    """Open eight-sided belfry with gables, the tall tent and the star."""
    ring = S.regular(centre, w, 8, facing)
    h = z1 - z0
    S.band(m, ring, z0, 0.35, 0.35)
    S.storey(m, ring, z0 + 0.3, z1, 1, w * 0.24, h * 0.62, h * 0.12, thick=0.6, trim=("stone", WHITE, 0.16))
    S.lid(m, ring, z0 + 0.5, "stone", S.STONE)
    S.lid(m, ring, z1, "brick", BRICK)
    for a, b in S.sides(ring):
        length = float(np.linalg.norm(b - a))
        gable = Polygon([(0.05, 0), (length - 0.05, 0), (length * 0.72, w * 0.13), (length / 2, w * 0.27), (length * 0.28, w * 0.13)])
        S.panel(m, a, b, z1, gable, 0.4, "stone", WHITE, out=0.2)
        S.panel(m, a, b, z1 + 0.05, S.arch(length / 2, 0.1, length * 0.42, w * 0.13, 6), 0, "brick", BRICK, back=False, out=0.24)
        m.beam((*a, z0), (*a, z1 + 0.2), 0.32, 0.32, "stone", WHITE, solid=False)
        pinnacle(m, a, z1, w * 0.24, 0.42)
    S.tent(m, S.regular(centre, w * 0.86, 8, facing), z1 + 0.2, tip, 0.05, colour, rib, eaves=0.1, dormers=1 if rib else 0, dormer_size=(w * 0.09, w * 0.12), dormer_at=0.22)
    finish(m, name, centre, tip, base, facing)


def spasskaya(m, ring, base, foot) -> None:
    c, facing = np.array([242.15, 56.95]), 47.4
    a = np.radians(facing)
    n, u = np.array([np.cos(a), np.sin(a)]), np.array([-np.sin(a), np.cos(a)])
    b = lambda z: base + z
    gate = (4.8, 7.2)
    front = c + n * (16.7 / 2 + 4.4)
    barbican = passage(m, front, facing, 11.2, 9.4, foot, base, b(13.0), (4.4, 6.6))
    S.parapet(m, barbican, b(12.4), 0.35, 0.8, 0.5, 1.9, w=1.15)
    # The icon of the Saviour above the gate, in its white frame
    for size, colour, out, surface in (((3.0, 4.0), WHITE, 0.30, "stone"), ((2.2, 3.1), GOLD, 0.34, "gold"), ((1.7, 2.6), (0.30, 0.16, 0.10), 0.38, "painted_metal")):
        S.panel(m, front + n * 4.7 - u * 5.6, front + n * 4.7 + u * 5.6, b(8.3), S.arch(5.6, (4.0 - size[1]) / 2, size[0], size[1], 10), 0.3 if surface == "stone" else 0, surface, colour, back=False, out=out)
    for side in (-1, 1):  # white guard houses beside the gate
        booth = S.rect(front + n * 5.4 + u * side * 4.6, 2.4, 2.8, facing)
        S.walls(m, booth, foot, b(2.9), "plaster", WHITE)
        S.tent(m, booth, b(3.1), b(4.3), 0.0, WHITE, None, "stone", eaves=0.18)
        S.storey(m, S.grow(booth, 0.03), b(0.3), b(2.8), 1, 0.75, 1.7, 0.3, "plaster", WHITE, thick=0.05, open_=False)
    S.tent(m, S.rect(front - n * 0.2, 5.4, 5.4, facing), b(14.4), b(20.0), 0.03, GREEN, RIB)
    S.vane(m, front - n * 0.2, b(19.9), 1.8)
    body = passage(m, c, facing, 18.1, 16.7, foot, base, b(27.6), gate)
    leaves(m, c, facing, 16.7, base, gate)
    for z in (9.5, 19.5):
        S.band(m, body, b(z), 0.3, 0.12)
    for p, q in S.sides(body):
        for z in (14.0, 22.0):
            for x in S.spread(float(np.linalg.norm(q - p)), 3):
                if z > 14 or abs(x - np.linalg.norm(q - p) / 2) > 3:
                    S.panel(m, p, q, b(z), S.arch(x, 0, 1.0, 2.4, 6), 0, "glass", DARK, back=False, out=0.04)
                    S.panel(m, p, q, b(z), Polygon(S.arch(x, -0.2, 1.6, 2.9, 6).exterior.coords, [S.arch(x, 0, 1.0, 2.4, 6).exterior.coords[::-1]]), 0.2, "stone", WHITE, back=False, out=0.14)
    arcade(m, S.grow(body, 0.35), b(27.9), 3.0, lambda length: 8, 3.4)
    # The square storey that carries the four dials
    tier = S.rect(c, 8.9, 8.9, facing)
    S.storey(m, tier, b(28.0), b(35.6), 3, 1.0, 3.4, 2.4, open_=False, trim=("stone", WHITE, 0.14))
    S.band(m, tier, b(35.4), 0.4, 0.35)
    S.loft(m, tier, [(1, b(35.6)), (1, b(43.4))], "brick", BRICK)
    S.band(m, tier, b(43.0), 0.4, 0.3)
    for p, q in S.sides(tier):
        clock(m, p, q, 4.45, b(39.4))
        m.beam((*p, b(35.6)), (*p, b(43.6)), 0.6, 0.6, "stone", WHITE)
        pinnacle(m, p, b(43.4), 4.4, 0.8)
        gable = Polygon([(0.6, 0), (8.3, 0), (6.3, 1.0), (4.45, 2.8), (2.6, 1.0)])
        S.panel(m, p, q, b(43.4), gable, 0.45, "stone", WHITE, out=0.1)
        S.panel(m, p, q, b(43.4), S.arch(4.45, 0.2, 3.0, 1.4, 8), 0, "brick", BRICK, back=False, out=0.14)
    octagon_top(m, "spasskaya", c, facing, 7.6, b(43.6), b(51.6), b(67.0), GREEN_PALE, RIB, base)


def troitskaya(m, ring, base, foot) -> None:
    c, facing = np.array([-181.75, 29.95]), 163.8
    a = np.radians(facing)
    n = np.array([np.cos(a), np.sin(a)])
    b = lambda z: base + z
    gate = (5.0, 7.0)
    front = c + n * (10.1 + 5.2)
    barbican = passage(m, front, facing, 16.4, 11.2, foot, base, b(20.6), gate)
    S.band(m, barbican, b(11.5), 0.3, 0.12)
    S.band(m, barbican, b(20.4), 0.4, 0.25)
    S.tent(m, barbican, b(20.9), b(25.6), 0.25, GREEN, None)
    for p, q in S.sides(barbican):
        length = float(np.linalg.norm(q - p))
        for x in S.spread(length, max(2, round(length / 4))):
            S.panel(m, p, q, b(13.6), S.arch(x, 0, 2.6, 5.4, 10), 0, "brick", S.BRICK_DARK, back=False, out=0.03)
            S.panel(m, p, q, b(13.6), Polygon(S.arch(x, 0, 3.0, 5.6, 10).exterior.coords, [S.arch(x, 0.001, 2.6, 5.4, 10).exterior.coords[::-1]]), 0.2, "stone", WHITE, back=False, out=0.12)
            S.panel(m, p, q, b(14.2), S.arch(x, 0, 0.9, 2.2, 6), 0, "glass", DARK, back=False, out=0.06)
    body = passage(m, c, facing, 19.6, 20.2, foot, base, b(32.8), gate)
    leaves(m, c, facing, 20.2, base, gate)
    for z in (10.0, 24.0):
        S.band(m, body, b(z), 0.3, 0.12)
    for p, q in S.sides(body):
        length = float(np.linalg.norm(q - p))
        for z, count in ((13.0, 4), (18.5, 4), (27.0, 5)):
            for x in S.spread(length, count):
                S.panel(m, p, q, b(z), S.arch(x, 0, 0.95, 2.1, 6), 0, "glass", DARK, back=False, out=0.04)
                S.panel(m, p, q, b(z), Polygon(S.arch(x, -0.2, 1.5, 2.6, 6).exterior.coords, [S.arch(x, 0, 0.95, 2.1, 6).exterior.coords[::-1]]), 0.2, "stone", WHITE, back=False, out=0.12)
    arcade(m, S.grow(body, 0.35), b(33.2), 3.4, lambda length: 8, 3.8, 1.4)
    tier = S.rect(c, 12.1, 12.1, facing)
    S.storey(m, tier, b(33.4), b(42.6), 3, 1.5, 5.2, 2.0, open_=False, trim=("stone", WHITE, 0.2), pointed=0.4)
    S.band(m, tier, b(38.6), 0.35, 0.3)
    arcade(m, S.grow(tier, 0.1), b(42.6), 2.2, lambda length: 4, 3.2, 1.0)
    middle = S.regular(c, 10.0, 8, facing)
    S.storey(m, middle, b(42.8), b(49.0), 2, 0.8, 3.2, 1.4, open_=False, trim=("stone", WHITE, 0.14))
    octagon_top(m, "troitskaya", c, facing, 9.0, b(49.0), b(56.4), b(76.0), GREEN_LIGHT, (0.16, 0.26, 0.12), base)


def nikolskaya(m, ring, base, foot) -> None:
    c, facing = np.array([16.6, 277.1]), 45.4
    a = np.radians(facing)
    n, u = np.array([np.cos(a), np.sin(a)]), np.array([-np.sin(a), np.cos(a)])
    b = lambda z: base + z
    gate = (4.6, 7.0)
    front = c + n * (7.3 + 5.4)
    barbican = passage(m, front, facing, 13.3, 11.4, foot, base, b(17.4), gate)
    S.band(m, barbican, b(17.2), 0.4, 0.3)
    S.tent(m, barbican, b(17.7), b(19.6), 0.4, GREEN, None)
    left, right = front + n * 5.7 - u * 6.65, front + n * 5.7 + u * 6.65
    icon = S.arch(6.65, 8.4, 2.2, 3.6, 10)
    S.panel(m, left, right, base, Polygon(S.arch(6.65, 8.0, 3.2, 4.6, 10, 0.8).exterior.coords, [icon.exterior.coords[::-1]]), 0.3, "stone", WHITE, back=False, out=0.2)
    S.panel(m, left, right, base, icon, 0, "gold", (0.45, 0.28, 0.12), back=False, out=0.12)
    for x in (2.0, 11.3):  # white gothic blind tracery beside the gate
        S.panel(m, left, right, b(1.0), Polygon(S.arch(x, 0, 2.4, 14.5, 8, 1.2).exterior.coords, [S.arch(x, 0.3, 1.8, 13.6, 8, 1.2).exterior.coords[::-1]]), 0.25, "stone", WHITE, back=False, out=0.15)
    body = passage(m, c, facing, 15.6, 14.6, foot, base, b(19.2), gate)
    leaves(m, c, facing, 14.6, base, gate)
    S.band(m, body, b(18.9), 0.5, 0.35)
    S.lid(m, body, b(19.4), "roof_metal", S.ROOF_GREEN)
    for p in S.grow(body, -1.1):
        turret = S.regular(p, 1.9, 8, facing)
        S.storey(m, turret, b(19.3), b(25.4), 1, 0.45, 3.6, 1.0, "stone", WHITE, thick=0.2, open_=False, pointed=0.8)
        S.tent(m, turret, b(25.6), b(30.4), 0.03, WHITE, None, "stone", eaves=0.15)
    square_ = S.rect(c, 12.0, 12.0, facing)
    S.storey(m, square_, b(19.4), b(26.4), 4, 1.5, 5.0, 0.8, open_=False, trim=("stone", WHITE, 0.24), pointed=0.9)
    arcade(m, S.grow(square_, 0.1), b(26.4), 1.5, lambda length: 8, 2.2, 0.8)
    for w, z0, z1, rows in ((9.2, 26.6, 38.4, 2), (7.4, 38.4, 49.2, 2)):
        eight = S.regular(c, w, 8, facing)
        for k in range(rows):
            lo, hi = z0 + (z1 - z0) * k / rows, z0 + (z1 - z0) * (k + 1) / rows
            S.storey(m, eight, b(lo), b(hi), 1, w * 0.23, (hi - lo) * 0.8, 0.5, open_=False, trim=("stone", WHITE, 0.26), pointed=1.0)
        for p in eight:
            m.beam((*p, b(z0)), (*p, b(z1 + 0.6)), 0.5, 0.5, "stone", WHITE, solid=False)
            pinnacle(m, p, b(z1), 2.4, 0.5)
        S.band(m, eight, b(z1 - 0.3), 0.5, 0.45)
        S.lid(m, eight, b(z1), "stone", WHITE)
    S.tent(m, S.regular(c, 6.0, 8, facing), b(49.6), b(65.9), 0.06, (0.05, 0.17, 0.12), (0.08, 0.22, 0.16), "roof_metal", eaves=0.15)
    finish(m, "nikolskaya", c, b(65.9), base, facing)


def borovitskaya(m, ring, base, foot) -> None:
    # The way runs through the lower block north of the tower, as the road on the map does.
    c, facing, axis = np.array([-312.4, -346.6]), 210.6, 30.6
    way = np.array([-314.9, -338.3])
    a = np.radians(facing)
    n, u = np.array([np.cos(a), np.sin(a)]), np.array([-np.sin(a), np.cos(a)])
    b = lambda z: base + z
    gate = (4.2, 6.2)
    block = passage(m, way - u * 0.9, facing, 8.6, 10.0, foot, base, b(15.0), gate, side=0.9)
    S.parapet(m, block, b(14.2), 0.2, 0.7, 0.9, 0)
    leaves(m, way, facing, 10.0, base, gate)
    body = S.rect(c, 15.6, 13.4, axis)
    S.loft(m, body, [(1, foot), (1, b(15.0))], "brick", BRICK)
    S.parapet(m, body, b(14.2), 0.2, 0.7, 0.9, 0)
    S.band(m, body, b(8.0), 0.3, 0.12)
    for p, q in S.sides(body):
        length = float(np.linalg.norm(q - p))
        for x in S.spread(length, 3):
            S.panel(m, p, q, b(9.8), S.arch(x, 0, 0.9, 2.0, 6), 0, "glass", DARK, back=False, out=0.05)
    z = 15.4
    for w, d, top, count in ((10.7, 9.2, 21.2, 4), (8.4, 7.2, 25.8, 3), (7.3, 6.0, 30.4, 3)):
        tier = S.rect(c, w, d, axis)
        S.storey(m, tier, b(z), b(top), count, 0.95, (top - z) * 0.5, (top - z) * 0.22, open_=False, trim=("stone", WHITE, 0.12))
        S.band(m, tier, b(top - 0.75), 0.25, 0.15)
        S.band(m, tier, b(top - 0.25), 0.35, 0.3)
        S.lid(m, tier, b(top), "brick", BRICK)
        z = top
    octagon_top(m, "borovitskaya", c, facing, 5.7, b(30.4), b(35.6), b(50.3), GREEN_LIGHT, (0.36, 0.40, 0.18), base)


def tsarskaya(m, ring, base, foot, wall_top: float) -> None:
    """A tent on four stout pillars that stands on the wall itself."""
    c, long, short, angle = oriented(ring)
    b = lambda z: wall_top + z
    # Its 16.7 m count from the brick base that starts 2.3 m below the walkway: merlons of 2.2 m
    # in a photo put the tip about 14.4 m above the walkway.
    tip = wall_top - 2.3 + HEIGHTS["tsarskaya"]
    k = (tip - wall_top) / 12.6
    square_ = S.rect(c, 4.6, 4.2, angle)
    S.loft(m, S.rect(c, 5.2, 4.6, angle), [(1, foot), (1, b(0.5 * k))], "brick", BRICK)
    S.band(m, S.rect(c, 5.2, 4.6, angle), b(0.3 * k), 0.25, 0.1)
    for p in S.grow(square_, -0.45):
        m.lathe((*p, b(0.5 * k)), [(0.42 * r, h * k) for r, h in ((1.1, 0), (1.1, 0.25), (0.8, 0.35), (1.35, 0.9), (1.45, 1.3), (1.2, 1.8), (0.85, 2.0), (1.1, 2.1), (1.1, 2.3))], "brick", BRICK, 14)
        m.lathe((*p, b(1.4 * k)), [(0.62, 0), (0.64, 0.1), (0.62, 0.2)], "stone", WHITE, 14)
    S.storey(m, square_, b(2.7 * k), b(4.9 * k), 1, 2.4, 1.3 * k, -0.02, thick=0.45, trim=("stone", WHITE, 0.1), back=True)
    S.band(m, square_, b(4.8 * k), 0.25, 0.25)
    S.lid(m, square_, b(4.9 * k), "brick", BRICK)
    for p in square_:
        m.box((*p, b(4.9 * k)), (0.7, 0.7, 0.9 * k), "brick", BRICK, heading=-angle)
        S.onion(m, p, b(5.8 * k), 0.42, 1.2 * k, "stone", WHITE, 10)
        S.vane(m, p, b(6.9 * k), 0.9 * k)
    S.tent(m, S.regular(c, 3.9, 8, angle), b(5.1 * k), b(11.0 * k), 0.0, GREEN, RIB, eaves=0.15)
    S.vane(m, c, b(10.8 * k), tip - b(10.8 * k))


def kutafya(m, ring, base, foot) -> np.ndarray:
    """The low white tower at the outer end of the bridge, open to the sky, with a way through."""
    c, long, short, angle = oriented(ring)
    facing = 164.9
    a = np.radians(facing)
    n, u = np.array([np.cos(a), np.sin(a)]), np.array([-np.sin(a), np.cos(a)])
    b = lambda z: base + z
    # An oval of straight pieces whose two ends stand square to the way
    half_long, half_short, end = long / 2 - 0.7, short / 2 - 0.7, 3.4
    start = np.arcsin(end / half_short)
    turn = np.linspace(start, np.pi - start, 8)
    side = np.c_[np.cos(turn) / np.cos(start) * half_long, np.sin(turn) * half_short]
    oval = np.array([c + n * x + u * y for x, y in np.concatenate([side, -side])])
    for k, (p, q) in enumerate(S.sides(oval)):
        length = float(np.linalg.norm(q - p))
        gate = k in (7, 15)
        shape = S.box_shape(0, 0, length, b(8.0) - foot)
        if gate:
            hole = S.arch(length / 2, base - foot, min(4.4, length * 0.7), 5.4, 12)
            shape = Polygon(shape.exterior.coords, [hole.exterior.coords[::-1]])
            around = Polygon(S.arch(length / 2, base - foot, min(4.4, length * 0.7) + 1.0, 5.9, 12).exterior.coords, [hole.exterior.coords[::-1]])
            S.panel(m, p, q, foot, around, 0.35, "stone_blocks", WHITE, back=False, out=0.3)
        S.panel(m, p, q, foot, shape, 1.6, "plaster", WHITE)
        # Brick corbel table, then the open crown of arches between white pillars
    S.parapet(m, oval, b(7.4), 0.5, 1.0, 0.5, 0, thick=0.9)
    crown = S.grow(oval, 0.4)
    S.storey(m, crown, b(8.9), b(12.6), lambda length: max(2, round(length / 2.0)), 1.15, 2.7, 0.35, thick=0.5, trim=("stone", WHITE, 0.2))
    S.band(m, crown, b(12.5), 0.25, 0.15)
    for p, q in S.sides(crown):
        length = float(np.linalg.norm(q - p))
        w = (q - p) / length
        count = max(2, round(length / 2.0))
        for s in np.arange(count) * length / count:
            pinnacle(m, p + w * s, b(12.7), 0.9, 0.42, tip=False)
    return oval


SPECIAL = {"spasskaya": spasskaya, "troitskaya": troitskaya, "nikolskaya": nikolskaya, "borovitskaya": borovitskaya}
ROUND = ("vodovzvodnaya", "beklemishevskaya", "uglovaya_arsenalnaya")


def build(m, name: str, ring, base: float, foot: float, wall_top: float = 0.0) -> None:
    if name in SQUARE:
        square(m, name, ring, base, foot)
    elif name in ROUND:
        round_tower(m, name, ring, base, foot)
    elif name in SPECIAL:
        SPECIAL[name](m, ring, base, foot)
    elif name == "tsarskaya":
        tsarskaya(m, ring, base, foot, wall_top)
    else:
        kutafya(m, ring, base, foot)
