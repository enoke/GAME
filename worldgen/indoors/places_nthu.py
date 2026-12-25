"""Rooms of the campus of 清大 that nobody else has: the pool, the gymnasium, the halls, the street of food, the pods of the library.

After photographs: 千紫游泳館 and 體育館 on the pages of the office of physical education, 旺宏館 in the library's own tour.
"""

from __future__ import annotations

import numpy as np
from shapely.geometry import Point, Polygon

from .pieces import ANY, DARK, FOOD, OAK, PLY, STEEL, WALNUT, WHITE, clear, heap, piece
from .programme import ROOMS as STANDARD
from .props import PALE

ROOMS = {
    "gym": dict(STANDARD["court"], name="綜合球場", floor="wood"),
    "assembly": dict(STANDARD["theatre"], name="大禮堂", ceiling="paint"),
    "recital": dict(STANDARD["theatre"], name="演藝廳"),
    "food_street": dict(STANDARD["canteen"], name="美食街"),
    "coffee": dict(STANDARD["cafe"], name="咖啡館", floor="wood", ceiling="slats"),
    "pods": dict(STANDARD["media"], name="輕學區", floor="planks", ceiling="paint"),
    "judo": dict(STANDARD["dance"], name="柔道教室", floor="rubber"),
    "weights_room": dict(STANDARD["fitness"], name="重訓室"),
}
MATS, SAND = (0.05, 0.20, 0.12), (0.46, 0.36, 0.20)


# ---------------------------------------------------------------- pieces

@piece(0.7, 0.7)
def lifeguard(p):
    """The high chair beside a pool, with the ring that hangs on it."""
    for i in (-1, 1):
        for j in (-1, 1):
            p.tube((i * 0.33, j * 0.33, 0), (i * 0.22, j * 0.20, 1.75), 0.022, WHITE, "gloss", 7)
        for z in (0.35, 0.70, 1.05, 1.40):
            p.tube((-0.31 + z * 0.055, 0.32 - z * 0.075, z), (0.31 - z * 0.055, 0.32 - z * 0.075, z), 0.016, WHITE, "gloss", 6) if i > 0 else None
    p.pad(-0.25, 0.25, -0.22, 0.24, 1.75, 1.80, 0.015, WHITE, "gloss")
    p.pad(-0.25, 0.25, -0.26, -0.21, 1.90, 2.30, 0.015, WHITE, "gloss")
    ring = [(0.36, 0.20 * np.cos(t), 1.25 + 0.20 * np.sin(t)) for t in np.linspace(0, 2 * np.pi, 17)]
    p.wire(ring, 0.045, (0.55, 0.16, 0.03), "gloss", 8)


@piece(1.6, 0.5, 1.2)
def kickboards(p):
    """A rack of boards to learn swimming with."""
    for x in (-0.78, 0.78):
        p.tube((x, 0, 0), (x, 0, 1.2), 0.016, STEEL)
    for z in (0.25, 0.75):
        p.b(-0.78, 0.78, -0.22, 0.22, z - 0.015, z, STEEL, "metal")
        for k, x in enumerate(np.linspace(-0.70, 0.70, 15)):
            p.pad(x - 0.018, x + 0.018, -0.15, 0.15, z, z + 0.40, 0.015, [(0.05, 0.22, 0.46), (0.52, 0.10, 0.06), (0.55, 0.42, 0.06), (0.10, 0.34, 0.16)][k % 4], "rubber")


@piece(1.0, 0.16)
def lane_rope(p):
    """1 m of the floats between two lanes."""
    for k, x in enumerate(np.linspace(-0.45, 0.45, 10)):
        p.tube((x - 0.043, 0, 0), (x + 0.043, 0, 0), 0.055, [ANY, WHITE][k % 2], "gloss", 10, 1 - k % 2)


@piece(1.0, 0.25)
def ball_net(p):
    """1 m of the green net between two courts, 5 m high."""
    for x in np.linspace(-0.4, 0.4, 5):
        p.quad((x - 0.004, 0, 0.05), (x + 0.004, 0, 0.05), (x + 0.004, 0, 5.0), (x - 0.004, 0, 5.0), (0.04, 0.24, 0.12), "carpet")
        p.quad((x + 0.004, 0, 0.05), (x - 0.004, 0, 0.05), (x - 0.004, 0, 5.0), (x + 0.004, 0, 5.0), (0.04, 0.24, 0.12), "carpet")
    for z in np.arange(0.05, 5.0, 0.25):
        for s in (1, -1):
            p.quad((-0.5 * s, 0, z), (0.5 * s, 0, z), (0.5 * s, 0, z + 0.008), (-0.5 * s, 0, z + 0.008), (0.04, 0.24, 0.12), "carpet")
    p.tube((-0.5, 0, 5.0), (0.5, 0, 5.0), 0.010, STEEL)


@piece(1.6, 0.25)
def scoreboard(p):
    p.pad(-0.8, 0.8, -0.12, 0.05, 3.2, 4.1, 0.02, DARK, "gloss")
    for x in (-0.45, 0.45):  # 72 to 68, as so often
        for k, (dx, lit) in enumerate(((-0.13, "abcfgd" if x < 0 else "acdfge"), (0.13, "abged" if x < 0 else "abcdefg"))):
            s = {"a": (0, 1, 1), "b": (1, 0.5, 0), "c": (1, 0, 0), "d": (0, 0, 1), "e": (0, 0, 0), "f": (0, 0.5, 0), "g": (0, 0.5, 1)}
            for c in lit:
                u, v, flat = s[c]
                cx, cz = -x - dx - (0 if flat else (u - 0.5) * 0.16), 3.46 + v * 0.36
                p.b(cx - (0.07 if flat else 0.013), cx + (0.07 if flat else 0.013), 0.05, 0.054, cz - (0.013 if flat else -0.015), cz + (0.013 if flat else 0.165), (0.80, 0.10, 0.03), "lamp", sides="Y")


@piece(2.4, 0.9, 1.35)
def stall(p):
    """A counter of the food street under its lit sign; the guests stand at +y."""
    p.b(-1.2, 1.2, -0.40, 0.34, 0, 0.88, (0.46, 0.45, 0.42), "gloss", sides="xXyY")
    p.b(-1.2, 1.2, 0.34, 0.346, 0.10, 0.80, (0.30, 0.17, 0.08), "timber", sides="xXYzZ")
    p.pad(-1.2, 1.2, -0.45, 0.45, 0.88, 0.92, 0.008, STEEL, "metal")
    turn = np.random.default_rng(9)
    order = turn.permutation(12) % len(FOOD)
    for k, (x, y) in enumerate((x, y) for x in np.linspace(-0.98, 0.98, 6) for y in (-0.24, 0.04)):
        p.b(x - 0.185, x + 0.185, y - 0.135, y + 0.135, 0.92, 0.935, (0.36, 0.37, 0.38), "metal", sides="xXyYZ")
        heap(p, x, y, 0.33, 0.23, 0.935, FOOD[order[k]], turn)
        p.tube((x + 0.10, y + 0.02, 0.97), (x + 0.17, y + 0.17, 1.04), 0.006, STEEL, "metal", 5)  # tongs
    clear(p, -1.18, 1.18, 0.40, 0.93, 0.25, 1.36)
    p.b(-1.2, 1.2, -0.25, 0.26, 1.36, 1.39, STEEL, "metal")
    p.quad((-1.1, 0.10, 1.359), (1.1, 0.10, 1.359), (1.1, -0.05, 1.359), (-1.1, -0.05, 1.359), (0.90, 0.72, 0.45), "lamp")
    for x in (-1.18, 1.18):
        p.b(x - 0.02, x + 0.02, -0.40, -0.36, 0.92, 2.5, STEEL, "metal", sides="xXyY")
    p.pad(-1.2, 1.2, -0.45, -0.25, 2.02, 2.66, 0.01, DARK, "gloss")
    p.front(-1.18, 1.18, -0.2495, 2.045, 2.635, "menu", how="screen")
    p.round(0.95, -0.25, 1.39, 1.55, 0.09, WHITE, "gloss", sides=12)
    for z in np.linspace(1.42, 1.60, 7):
        p.round(-0.95, -0.15, z, z + 0.012, 0.10, PALE, "gloss", sides=14, r1=0.115)


@piece(2.9, 2.1, 2.4)
def pod(p):
    """A cabin like an egg, of white boards, open to one side (+y): a padded bench along its wall and a lamp over the table."""
    white, brown = (0.62, 0.61, 0.58), (0.17, 0.10, 0.06)
    full = lambda z: float(np.interp(z, [0, 0.4, 0.9, 1.4, 1.8, 2.1, 2.3, 2.4], [0.88, 0.96, 1.0, 0.985, 0.92, 0.80, 0.64, 0.45]))
    def ring(z, r=1.0, wide=2.27, count=19):  # from one edge of the opening round the back to the other
        a = np.linspace(-wide, wide, count)
        s, c = np.sin(a), -np.cos(a)
        return [(1.44 * r * np.sign(u) * abs(u) ** 0.8, 1.02 * r * np.sign(v) * abs(v) ** 0.8, z) for u, v in zip(s, c)]
    p.skin([ring(z, full(z)) for z in (0, 0.2, 0.4, 0.65, 0.9, 1.15, 1.4, 1.6, 1.8, 1.95, 2.1, 2.2, 2.3, 2.4)], 0.05, white, "paint")
    p.round(0, -0.02, 2.36, 2.41, 0.66, white, "paint", sides=20, bottom=True)
    for z in np.arange(0.17, 2.2, 0.165):  # the joints between the boards, outside and inside
        for r, back in ((full(z) + 0.003, False), (full(z) - 0.039, True)):
            low, high = np.array(ring(z, r)), np.array(ring(z + 0.008, r))
            k = np.arange(len(low) - 1)
            faces = np.concatenate([np.c_[k, k + 1, k + 1 + len(low)], np.c_[k, k + 1 + len(low), k + len(low)]])
            p.add(np.concatenate([low, high]), faces[:, ::-1] if back else faces, (0.20, 0.19, 0.17), "rubber")
    seat = [(0.60, 0.04), (0.59, 0.30), (0.60, 0.42), (0.64, 0.46), (0.78, 0.46), (0.86, 0.47), (0.895, 0.56), (0.905, 0.90), (0.93, 0.97), (0.955, 0.96)]
    p.skin([[(x, y, z) for x, y, _ in ring(0, r, 1.75, 15)][::-1] for r, z in seat], 0.0, brown, "gloss")
    p.round(0, 0.12, 0.68, 0.71, 0.36, PLY, "timber", sides=24, bottom=True)
    p.round(0, 0.12, 0, 0.68, 0.035, DARK, "metal", sides=8, top=False)
    p.round(0, 0.12, 0, 0.02, 0.24, DARK, "metal", sides=16)
    p.tube((0, 0.12, 1.80), (0, 0.12, 2.38), 0.004, DARK, "rubber", 4)
    p.lathe(0, 0.12, [(0.16, 1.52), (0.19, 1.60), (0.16, 1.70), (0.05, 1.80)], (0.42, 0.40, 0.36), "gloss", 20)
    p.lathe(0, 0.12, [(0.03, 1.58), (0.05, 1.63), (0.03, 1.68)], (0.95, 0.80, 0.55), "lamp", 10)


@piece(0.9, 0.5, 1.9)
def poster_stand(p):
    """A frame on feet with a poster on both sides."""
    for y, show in ((0.016, p.front), (-0.016, p.rear)):
        show(-0.43, 0.43, y, 0.62, 1.81, "poster", how="gloss")
    for x0, x1, z0, z1 in ((-0.45, -0.43, 0, 1.83), (0.43, 0.45, 0, 1.83), (-0.43, 0.43, 0.60, 0.62), (-0.43, 0.43, 1.81, 1.83)):
        p.b(x0, x1, -0.02, 0.02, z0, z1, STEEL, "metal")
    for x in (-0.44, 0.44):
        p.b(x - 0.03, x + 0.03, -0.25, 0.25, 0, 0.018, STEEL, "metal")


@piece(1.5, 0.05)
def long_banner(p):
    """Cloth that hangs into a high hall, from 0.9 m below the roof."""
    for y, show in ((0.004, p.front), (-0.004, p.rear)):
        show(-0.68, 0.68, y, -3.05, -1.16, "poster")
    cloth = (0.62, 0.61, 0.57)
    for s in (1, -1):
        p.quad((0.72 * s, 0.0, -5.2), (-0.72 * s, 0.0, -5.2), (-0.72 * s, 0.0, -0.92), (0.72 * s, 0.0, -0.92), cloth, "carpet")
        for k, z in enumerate((-3.5, -3.75, -4.0, -4.6)):
            p.quad((0.60 * s, 0.003 * s, z - 0.07), ((-0.2 - 0.12 * k) * s, 0.003 * s, z - 0.07), ((-0.2 - 0.12 * k) * s, 0.003 * s, z), (0.60 * s, 0.003 * s, z), DARK, "carpet")
    for z in (-0.92, -5.2):
        p.tube((-0.74, 0, z), (0.74, 0, z), 0.018, DARK, "metal", 8)
    for x in (-0.7, 0.7):
        p.tube((x, 0, -0.92), (x, 0, 0), 0.003, DARK, "rubber", 4)


@piece(1.1, 0.75, 1.45)
def book_drop(p):
    """Where books are given back when nobody is there."""
    p.pad(-0.55, 0.55, -0.37, 0.34, 0, 1.42, 0.02, (0.075, 0.08, 0.085), "gloss")
    p.b(-0.40, 0.40, 0.341, 0.346, 0.96, 1.12, (0.004, 0.004, 0.004), "rubber", sides="Y")
    p.slope(-0.42, 0.42, 0.34, 0.95, 0.40, 0.99, 0.01, STEEL, "metal")
    p.front(-0.20, 0.20, 0.3465, 1.17, 1.37, "label", 0, how="gloss")


@piece(2.6, 1.0, 0.9)
def info_desk(p):
    """A white desk with a rounded front, a lamp and a screen; the guests stand at +y."""
    a = np.linspace(-1.25, 1.25, 15)
    front = lambda z, r=0.0: [(1.3 * np.sin(k) / np.sin(1.25) * 0.96, 0.46 - r - 0.42 * (1 - np.cos(k)), z) for k in a[::-1]]
    p.skin([front(z) for z in (0.0, 0.08, 1.0, 1.06)], 0.04, (0.62, 0.61, 0.58), "gloss")
    p.plate([(x, y) for x, y, _ in front(0, -0.02)] + [(-1.25, -0.30), (1.25, -0.30)], 1.04, 1.08, OAK, "timber")
    p.b(-1.2, 1.2, -0.28, 0.18, 0.70, 0.735, PALE, "paint")
    p.b(-0.95, -0.40, -0.02, 0.0, 0.86, 1.18, DARK, "gloss")
    p.quad((-0.93, -0.0205, 0.88), (-0.42, -0.0205, 0.88), (-0.42, -0.0205, 1.16), (-0.93, -0.0205, 1.16), (0.30, 0.42, 0.55), "lamp")
    p.b(-0.72, -0.63, -0.03, 0.05, 0.735, 0.90, DARK, "gloss")


@piece(0.7, 0.72, 0.7)
def leather_chair(p):
    """Low and brown, on splayed legs, as in the coffee shop below the library."""
    hide = (0.19, 0.085, 0.04)
    p.pad(-0.27, 0.27, -0.26, 0.30, 0.34, 0.46, 0.045, hide, "gloss")
    line = [(-0.24, 0.40, 1.0), (-0.29, 0.55, 1.05), (-0.33, 0.70, 1.0), (-0.35, 0.78, 0.85)]
    p.skin([[(0.32 * w * np.sin(s), y + 0.34 * (1 - np.cos(s)), z - 0.10 * (1 - np.cos(s)) * (z > 0.5)) for s in np.linspace(-1.35, 1.35, 11)] for y, z, w in line], 0.045, hide, "gloss")
    for i in (-1, 1):
        for j in (-1, 1):
            p.tube((i * 0.20, j * 0.18, 0.34), (i * 0.29, j * 0.27, 0), 0.016, WALNUT, "timber", 7)


@piece(2.6, 0.75, 1.1)
def coffee_bar(p):
    """Machine, grinder, cakes behind glass; the guests stand at +y."""
    p.b(-1.3, 1.3, -0.32, 0.30, 0, 0.98, (0.09, 0.085, 0.08), "gloss")
    for x in np.arange(-1.27, 1.28, 0.06):
        p.b(x - 0.022, x + 0.022, 0.30, 0.318, 0.08, 0.96, OAK, "timber", sides="xXY")
    p.pad(-1.32, 1.32, -0.36, 0.36, 0.98, 1.02, 0.008, (0.40, 0.385, 0.36), "stone")
    p.pad(-1.15, -0.45, -0.28, 0.12, 1.06, 1.42, 0.02, STEEL, "metal")
    for x in (-0.98, -0.62):
        p.tube((x, 0.12, 1.20), (x, 0.24, 1.18), 0.012, DARK, "gloss", 6)
        p.round(x, 0.17, 1.12, 1.16, 0.032, STEEL, "metal", sides=12)
        p.round(x, 0.17, 1.02, 1.09, 0.035, PALE, "gloss", sides=12, r1=0.042)
    for x in (-1.05, -0.92, -0.79, -0.66, -0.53):
        p.round(x, -0.08, 1.42, 1.49, 0.034, PALE, "gloss", sides=10, r1=0.042)
    p.lathe(-0.25, -0.05, [(0.08, 1.02), (0.08, 1.24), (0.05, 1.30), (0.10, 1.44), (0.10, 1.46)], DARK, "gloss", 14)
    p.b(0.10, 0.95, -0.22, 0.24, 1.02, 1.06, DARK, "gloss")
    for x, c in ((0.24, (0.30, 0.12, 0.05)), (0.42, (0.55, 0.42, 0.18)), (0.60, (0.40, 0.06, 0.06)), (0.80, (0.20, 0.10, 0.05))):
        p.pad(x - 0.06, x + 0.06, -0.10, 0.12, 1.06, 1.15, 0.015, c, "gloss")
    clear(p, 0.10, 0.95, 0.24, 1.06, 0.17, 1.32)
    p.b(0.10, 0.95, -0.22, 0.17, 1.32, 1.335, STEEL, "metal")
    p.pad(1.02, 1.24, -0.12, 0.10, 1.02, 1.08, 0.01, DARK, "gloss")
    p.slope(1.04, 1.22, 0.02, 1.08, -0.06, 1.26, 0.01, DARK, "gloss")


# ---------------------------------------------------------------- rooms

def gym(p) -> None:
    """Three courts across the hall with green nets between them, benches of wood along the walls."""
    from .furnish import _circle, _lines
    flat = p.wide >= p.deep
    long, across = max(p.wide, p.deep), min(p.wide, p.deep)
    if across < 17 or long < 30:
        from .furnish import court
        court(p)
        return
    white, blue = (0.62, 0.62, 0.60), (0.05, 0.18, 0.42)
    n = max(1, int((long - 2) // 17.5))
    full, wide = min(26.0, across - 3.4), 14.0
    at = lambda s, t: (p.x0 + s, p.y0 + t) if flat else (p.x0 + t, p.y0 + s)  # along the hall, across it
    for k in range(n):
        s = long * (k + 0.5) / n
        c = at(s, across / 2)
        w, d = (wide, full) if flat else (full, wide)
        _lines(p, *c, w, d, white, [(-w / 2, -0.025, w / 2, 0.025) if flat else (-0.025, -d / 2, 0.025, d / 2)])
        _circle(p, *c, 1.8, white)
        _lines(p, *c, *((9.0, 18.0) if flat else (18.0, 9.0)), blue)  # the court of the volleyball players lies in the same place
        for e in (-1, 1):
            q = at(s, across / 2 + e * (full / 2 - 0.55))
            inward = (0, -e) if flat else (-e, 0)
            p.put("hoop", *q, round(float(np.degrees(np.arctan2(*inward)))), loose=True)
            m = at(s, across / 2 + e * (full / 2 - 2.9))
            _lines(p, *m, *((4.9, 5.8) if flat else (5.8, 4.9)), white)
            _circle(p, *at(s, across / 2 + e * (full / 2 - 5.8)), 1.8, white)
        if k:
            line = long * k / n
            for t in np.arange(1.0, across - 0.5, 1.0):
                p.put("ball_net", *at(line, t), 90 if flat else 0, loose=True)
    for side in (("far", "door") if flat else ("right", "left")):
        p.row("bench", side, 1.5, gap=2.2, off=0.1)
    p.against("scoreboard", "left" if flat else "far", (p.deep if flat else p.wide) / 2, loose=True)
    for _ in range(9):
        side = p.pick(["left", "right", "far", "door"])
        s = p.turn.uniform(1, p.edge(side) - 1)
        p.against("basketball", side, s, off=p.turn.uniform(0.1, 1.2), loose=True)


def pool(p) -> None:
    """Lanes in a raised basin, water in it, chairs of the lifeguards, benches and boards along the walls."""
    from .furnish import block
    flat = p.wide >= p.deep
    long, across = max(p.wide, p.deep), min(p.wide, p.deep)
    length = 50.0 if long > 57 else 25.0 if long > 31 else max(8.0, long - 6.5)
    lanes = max(2, min(8, int((across - 5.5) / 2.3)))
    broad, deep = lanes * 2.3, 0.35
    if across < 8:
        return
    s0, t0 = (long - length) / 2, (across - broad) / 2
    at = lambda s, t: (p.x0 + s, p.y0 + t) if flat else (p.x0 + t, p.y0 + s)
    tiles = (0.50, 0.55, 0.55)
    edge = 0.32
    for a, b in (((s0 - edge, t0 - edge), (s0 + length + edge, t0)), ((s0 - edge, t0 + broad), (s0 + length + edge, t0 + broad + edge)), ((s0 - edge, t0), (s0, t0 + broad)), ((s0 + length, t0), (s0 + length + edge, t0 + broad))):
        (x0, y0), (x1, y1) = at(*a), at(*b)
        block(p, lambda x, y: (x, y), (min(x0, x1), min(y0, y1), 0.0), (max(x0, x1), max(y0, y1), deep), tiles, "wall_tiles", solid=False)
        block(p, lambda x, y: (x, y), (min(x0, x1), min(y0, y1), deep), (max(x0, x1), max(y0, y1), deep + 0.012), (0.10, 0.12, 0.14), "wall_tiles", solid=False, sides="xXyYZ")
    ring = [p.o + p.u * x + p.n * y for x, y in (at(s0 - edge, t0 - edge), at(s0 + length + edge, t0 - edge), at(s0 + length + edge, t0 + broad + edge), at(s0 - edge, t0 + broad + edge))]
    for a, b in zip(ring, ring[1:] + ring[:1]):
        p.storey.sheet.wall(a, b, 0.0, 1.1)
    p.storey.sheet.basin([p.o + p.u * x + p.n * y for x, y in (at(s0, t0), at(s0 + length, t0), at(s0 + length, t0 + broad), at(s0, t0 + broad))], deep - 0.09)
    red = [(0.50, 0.05, 0.04), (0.04, 0.14, 0.40)]
    for k in range(1, lanes):
        for s in np.arange(0.5, length, 1.0):
            p.put("lane_rope", *at(s0 + s, t0 + k * 2.3), 0 if flat else 90, red[0] if s < 5 or s > length - 5 else red[1], z=deep - 0.10, loose=True)
    x0, y0 = at(s0 - 0.5, t0 - 0.5)
    x1, y1 = at(s0 + length + 0.5, t0 + broad + 0.5)
    taken = (min(x0, x1), min(y0, y1), max(x0, x1), max(y0, y1))
    for i in range(int(taken[0] // 2), int(taken[2] // 2) + 1):
        for j in range(int(taken[1] // 2), int(taken[3] // 2) + 1):
            p.near.setdefault((i, j), []).append(taken)
    for k in range(lanes):
        for s, look in ((s0 - 0.75, 90 if flat else 0), (s0 + length + 0.75, 270 if flat else 180)):
            p.put("starting_block", *at(s, t0 + (k + 0.5) * 2.3), look)
    for s in (0.25, 0.75):
        p.put("lifeguard", *at(s0 + length * s, t0 - 1.05), 0 if flat else 90, loose=True)
        p.put("lifeguard", *at(s0 + length * (1 - s), t0 + broad + 1.05), 180 if flat else 270, loose=True)
    for side in (("door", "far") if flat else ("left", "right")):
        p.row("bench", side, 2.0, gap=2.6)
    p.spot("kickboards")
    p.spot("kickboards")
    p.hang("clock", scale=(2.4, 1, 1), z=0.0)


def _hall(p, seat, rise: float, stage: float, music: bool = True) -> None:
    from .furnish import _stage
    from .places_nycu import tribune
    walls = {"left": (0, p.x0), "right": (0, p.x1), "door": (1, p.y0), "far": (1, p.y1)}
    doors = lambda s: sum(abs(d[0][walls[s][0]] - walls[s][1]) < 1.6 for d in p.doors)
    side = max(walls, key=lambda s: p.faced(s)[1] + (3 if s == "far" else 0) - 100 * doors(s))
    P, Q, at, look = p.faced(side)
    deep = min(stage, Q * 0.28)
    _stage(p, at, P, deep)
    p.put("canvas", *at(P / 2, 0.4), look + 180, scale=(2.2, 1, 1.6), loose=True)
    p.put("lectern", *at(P * 0.82, deep * 0.7), look + 180, z=0.9, loose=True)
    if music:
        p.put("grand_piano", *at(P * 0.2, deep * 0.5), look + 180, z=0.9, loose=True)
    for k in range(5):
        x = P * (0.38 + 0.06 * k)
        if music:
            p.put("music_stand", *at(x, deep * (0.45 + 0.08 * (k % 2))), look + 180, z=0.9, loose=True)
            p.put("chair", *at(x, deep * (0.45 + 0.08 * (k % 2)) - 0.6), look + 180, (0.05, 0.05, 0.055), z=0.9, loose=True)
        elif k < 4:  # those who answer questions sit in a row
            s = P * 0.40 + (k - 1.5) * 1.45
            p.put("table", *at(s, deep * 0.62), look + 180, (0.13, 0.072, 0.042), z=0.9, loose=True)
            for d in (-0.35, 0.35):
                p.put("chair", *at(s + d, deep * 0.62 - 0.55), look + 180, (0.05, 0.05, 0.055), z=0.9, loose=True)
            p.put(("bottle", "papers", "mug", "bottle")[k], *at(s + 0.3, deep * 0.62), look, z=1.642, loose=True)
    n = int((P - 1.2 * 4 - 3.2) / 3 / 0.56)
    blocks = (n - 1, n + 2, n - 1) if n > 5 else (max(2, int((P - 3.6 - 3.2) / 2 / 0.56)),) * 2
    while sum(blocks) * 0.56 + 1.2 * (len(blocks) + 1) > P - 3.2:  # one walks past the seats on both sides
        blocks = tuple(b - 1 for b in blocks)
    rows = int((Q - deep - 4.2) / 0.93)
    tribune(p, side, deep + 2.6, rows, blocks, (6,) if rows > 12 else (), min(rise, (p.high - 2.6) / max(rows, 1)), seat, trim=2)


def assembly(p) -> None:
    """大禮堂 as it was before its rebuilding: a white hall, a stage behind a red curtain, folding seats that rise to the back."""
    _hall(p, (0.30, 0.035, 0.04), 0.11, 8.0)


def recital(p) -> None:
    _hall(p, (0.05, 0.08, 0.15), 0.17, 8.5)


def auditorium(p) -> None:
    """For talks: where the hall is high, its seats rise towards the back."""
    if p.part or p.high < 5.5 or min(p.wide, p.deep) < 13:
        from .furnish import auditorium as flat
        flat(p)
    else:
        _hall(p, (0.24, 0.045, 0.05), 0.12, 6.0, music=False)


# Enamel and brushed aluminium at the main doors. A directory is part of its
# wall, since the lettering depends on the rooms that actually fit upstairs.
_SIGN_COLOURS = {
    "library": (0.055, 0.103, 0.138), "theatre": (0.24, 0.052, 0.039), "sports": (0.035, 0.118, 0.20),
    "canteen": (0.12, 0.175, 0.068), "computing": (0.035, 0.124, 0.134), "teaching": (0.195, 0.10, 0.045),
    "engineering": (0.075, 0.085, 0.105), "science": (0.098, 0.080, 0.15),
}


def _destinations(house):
    """Prefer public rooms to service rooms, and real names to repeated room numbers."""
    rows = []
    for level in reversed(house.levels):
        if level.roof:
            continue
        rooms = [r for r in level.rooms if r.label and r.kind not in ("corridor", "toilet", "stairs", "lift", "void", "plant", "storage")]
        names = []
        for room in sorted(rooms, key=lambda r: (r.group != "hall", r.kind in ("office", "graduate"), -r.shape.area)):
            name = room.label.split()[0]
            if name not in names and len("　".join([*names, name])) <= 12:
                names.append(name)
            if len(names) == 2:
                break
        if names:
            rows.append((level.floor, "　".join(names)))
    return rows


def _inscription(sheet, frame, words, x, y, z, size, colour):
    from ..lettering import outlines
    from .fabric import _cut
    o, u, n = frame
    parts, width = outlines(words)
    triangles = [_cut(part.simplify(0.009)) for part in parts]
    if not triangles:
        return
    points = np.concatenate(triangles)
    xy = o + n * y + u * (x + size * (width / 2 - points[:, :1]))
    sheet.add(np.c_[xy, z + points[:, 1] * size], np.arange(len(points)).reshape(-1, 3), colour, "paint")


def directory(p):
    """Find a wall near the entrance, reserving the same space as a hung fitting."""
    level, house = p.storey.level, p.storey.house
    doors = [p._point(w.place) for w in level.ways if w.style == "entrance" and any(i >= 0 and level.rooms[i] is p.room for i in w.rooms)]
    if not doors or p.high < 2.18:
        return
    if p.hung is None:
        p.hung = p.walls()
    rows = _destinations(house)
    title = house.spec["directory"]
    spots = []
    high = min(2.39, p.high - 0.08)
    for k, (a, u, n, length, taken) in enumerate(p.hung):
        if length < 1.20:
            continue
        for width in (2.36, 1.66, 1.04):
            half = width / 2 + 0.07
            s = np.arange(half, length - half, 0.16)
            for s0, s1, low, top in taken:
                bottom = high - min(0.30, (width - 0.14) / len(title)) - 0.23 - 0.157 * len(rows)
                if low < high + 0.04 and top > max(0.76, bottom):
                    s = s[(s + half <= min(s0, s1)) | (s - half >= max(s0, s1))]
            if not len(s):
                continue
            for door in doors:
                t = s[np.argmin(abs(s - (door - a) @ u))]
                front = a + u * t
                dist = np.linalg.norm(front - door)
                if dist > 14 or (door - front) @ n < -0.6:
                    continue
                if not p.inside.contains(Point(front + n * 0.94)):
                    continue
                spots.append((abs(dist - 3.1) - 2.1 * width, k, t, width))
    world = lambda v: p.u * v[0] + p.n * v[1]
    if spots:
        _, k, s, width = min(spots)
        a, u, n, _, taken = p.hung[k]
        taken.append((s - width / 2 - 0.05, s + width / 2 + 0.05, 0.76, high + 0.04))
        frame = (p.o + world(a + u * s), world(u), world(n))
    else:
        # The shops in 水木 open on glass. Hang the board from two rods above the aisle.
        if p.room.kind != "food_street" or p.high < 3.03 or len(rows) > 4:
            return
        width, high = 1.92, p.high - 0.09
        gate = next(w for w in level.ways if w.style == "entrance" and any(i >= 0 and level.rooms[i] is p.room for i in w.rooms))
        along = np.array(gate.along)
        front = np.array([-along[1], along[0]])
        if p.inner.contains(Point(gate.place + front * 0.9)):
            along, front = -along, -front
        for distance in (2.8, 3.4, 2.3, 1.7):
            c = gate.place - front * distance
            if not p.inner.covers(Point(c).buffer(1.05)):
                continue
            if all(abs((np.asarray(lamp[:2]) - c) @ front) > 0.76 or abs((np.asarray(lamp[:2]) - c) @ along) > 1.56 for lamp in p.storey.lamps):
                frame = (c, along, front)
                break
        else:
            return
    w = width / 2
    sheet, ink = p.storey.sheet, _SIGN_COLOURS.get(house.kind, (0.08, 0.11, 0.12))
    def panel(x0, x1, y0, y1, z0, z1, colour, material="paint"):
        sheet.box((x0, y0, z0), (x1, y1, z1), colour, material, frame=frame, sides="xXYzZ")

    size = min(0.30 if spots else 0.16, (width - 0.14) / len(title))
    lip = high - size - 0.14
    pitch = min(0.157 if spots else 0.104, (lip - (0.82 if spots else 2.32)) / max(len(rows), 1))
    base = lip - pitch * len(rows)
    if not spots:
        for x in (-0.65, 0.65):
            sheet.box((x - 0.012, 0.009, high), (x + 0.012, 0.033, p.high), STEEL, "metal", frame=frame)
    sheet.box((-w, 0.001, base - 0.035), (w, 0.039, high), STEEL, "metal", frame=frame)
    panel(-w + 0.014, w - 0.014, 0.039, 0.055, lip, high - 0.014, ink, "gloss")
    _inscription(sheet, frame, title, 0, 0.058, lip + 0.06, size, (0.92, 0.87, 0.74))
    for j, (floor, words) in enumerate(rows):
        z = lip - (j + 1) * pitch
        here = floor == level.floor
        panel(-w + 0.014, w - 0.014, 0.039, 0.049, z, z + pitch - 0.004, (0.68, 0.53, 0.29) if here else (0.64, 0.635, 0.59))
        panel(w * 0.66, w - 0.014, 0.049, 0.052, z, z + pitch - 0.004, ink)
        height = min(pitch * 0.63, (width * 0.80 - 0.06) / len(words))
        _inscription(sheet, frame, f"{floor}F", w * 0.83, 0.054, z + pitch * 0.2, min(pitch * 0.65, w * 0.14), WHITE)
        _inscription(sheet, frame, words, -0.17 * w, 0.052, z + (pitch - height) / 2, height, DARK)
    p.storey.directory = True


def _faces(p, wall) -> tuple[str, list[tuple]]:
    """What lies behind a wall of a high hall (a kind of room, hall for a large one, nothing for the open air), and its openings with those of upper storeys."""
    from .fabric import HALF
    a, u, n, long, taken = wall
    out = lambda q: p.o + p.u * q[0] + p.n * q[1]
    behind = Point(out(a + u * long / 2 - n * 0.5))
    room = next((r for r in p.storey.level.rooms if r is not p.room and r.shape.contains(behind)), None)
    openings = [t for t in taken]
    for place, along, width, low, top, *_ in p.room.holes:
        q = p._point(place)
        if abs((q - a) @ n) < HALF + 0.4:
            s = (q - a) @ u
            openings.append((s - width / 2 - 0.05, s + width / 2 + 0.05, low, top + 0.05))
    return ("" if room is None else room.kind if room.kind in ("auditorium", "study", "void") else "hall" if room.group == "hall" else room.kind), openings


def atrium(p) -> None:
    """The hall of glass between library and auditorium: bands of timber at every storey, the brick of the auditorium goes on inside,
    a desk, benches, posters and long banners below the roof."""
    if p.part or p.high < 9:
        from .furnish import atrium as low
        low(p)
        return
    from .fabric import BRICK, holes
    sheet, frame = p.storey.sheet, lambda a, u, n: (p.o + p.u * a[0] + p.n * a[1], p.u * u[0] + p.n * u[1], p.u * n[0] + p.n * n[1])
    if (p.x0, p.y0, p.x1, p.y1) == tuple(p.spaces[0]):
        for wall in p.walls():
            a, u, n, long, _ = wall
            kind, openings = _faces(p, wall)
            o, x, y = frame(a, u, n)
            if kind == "hall":
                # Grilles in the continuous soffit below the first gallery.
                for s0, s1, z0, z1 in holes(long, 2.71, 3.03, openings):
                    if s1 - s0 < 1.6 or z1 - z0 < 0.28:
                        continue
                    sheet.box((s0, 0, z0), (s1, 0.052, z1), STEEL, "metal", frame=(o, x, y), sides="xXYzZ")
                    for start in np.arange(s0 + 0.25, s1 - 0.75, 3.5):
                        end = min(start + 2.64, s1 - 0.22)
                        for z in z0 + np.arange(4) * 0.048 + 0.047:
                            sheet.box((start, 0.052, z), (end, 0.055, z + 0.028), DARK, "paint", frame=(o, x, y), sides="Y")
                # Thin timber battens stop at the actual glazing, even on the angled bays.
                face = lambda s, z, off: (*(o + x * s + y * off), z)
                for level in p.storey.house.levels:
                    rise = level.z - p.storey.level.z
                    if not 0 < rise < p.high:
                        continue
                    for s0, s1, z0, z1 in holes(long, rise - 1.13, rise + 0.98, openings):
                        if s1 - s0 < 0.04 or z1 - z0 < 0.02:
                            continue
                        sheet.box((s0, 0.002, z0), (s1, 0.044, z1), WALNUT, "timber", frame=(o, x, y), sides="xXYzZ")
                        for j in range(19):
                            foot = rise - 1.13 + 0.111 * j
                            lo, hi = max(z0, foot), min(z1, foot + 0.104)
                            if hi > lo:
                                colour = (0.36, 0.215, 0.105) if j % 3 else (0.325, 0.19, 0.094)
                                sheet.quad(face(s1, lo, 0.048), face(s0, lo, 0.048), face(s0, hi, 0.048), face(s1, hi, 0.048), colour, "timber")
                for place, along, width, low, top, door, _ in p.room.holes:
                    q = p._point(place)
                    if door or abs((q - a) @ n) > 0.36:
                        continue
                    s = (q - a) @ u
                    if not 0 < s < long:
                        continue
                    # Uprights only at the edges and middle of a fixed window.
                    for mid in (s - width / 2, s, s + width / 2):
                        sheet.box((mid - 0.022, -0.06, low), (mid + 0.022, 0.025, top), DARK, "metal", frame=(o, x, y), sides="xXyY")
                    for z in (low, top - 0.04):
                        sheet.box((s - width / 2, -0.05, z), (s + width / 2, 0.026, z + 0.04), DARK, "metal", frame=(o, x, y), sides="yYzZ")
            elif kind in ("auditorium", "study", "void"):
                at = lambda s, h: (*(o + x * s + y * 0.012), h)
                for s0, s1, z0, z1 in holes(long, 0.0, p.high, openings):
                    sheet.quad(at(s1, z0), at(s0, z0), at(s0, z1), at(s1, z1), BRICK, "wall_tiles")
    flat = p.wide >= p.deep
    long, across = max(p.wide, p.deep), min(p.wide, p.deep)
    at = lambda s, t: (p.x0 + s, p.y0 + t) if flat else (p.x0 + t, p.y0 + s)
    look = 0 if flat else 90
    # Short runs of polished stone set into the slate, with a joint at every slab.
    for s in np.arange(2.4, long - 5.4, 9.6):
        for t in (across * 0.31, across * 0.69):
            for j in range(4):
                x0, y0 = at(s + j * 1.2, t - 0.155)
                x1, y1 = at(s + j * 1.2 + 1.184, t + 0.155)
                points = np.array([(x0, y0), (x1, y0), (x1, y1), (x0, y1)])
                if p.inside.contains(Polygon(points)):
                    sheet.quad(*[(*(p.o + p.u * x + p.n * y), 0.003) for x, y in points], (0.025, 0.027, 0.030), "gloss")
    if across < 4:
        return
    # Keep a broad line through the middle. The desk faces two short queues.
    if long > 14 and across > 8 and p.put("info_desk", *at(long * 0.50, across - 1.75), look + 180):
        for sign in (-1, 1):
            if across > 13:
                p.put("belt_posts", *at(long * 0.50 + sign * 1.28, across - 3.72), look + 90)
        p.put("book_drop", *at(long * 0.50 + 2.4, across - 1.70), look + 180)
        p.put("bins", *at(long * 0.50 - 2.7, across - 1.70), look + 180)
    for k, s in enumerate(np.arange(3.5, long - 1.9, 7.2)):
        if k % 3 == 1 and across > 9:
            # This week's books and the poster that goes with them.
            p.put("book_table", *at(s, 2.1), look)
            p.put("poster_stand", *at(s - 1.45, 1.94), look + 7, gap=0.08)
            p.put("poster_stand", *at(s + 1.45, 1.94), look - 7, gap=0.08)
        else:
            p.put("bench", *at(s - 0.96, 1.55), look)
            if p.put("planter", *at(s + 0.79, 1.55), look):
                p.put("bench", *at(s + 2.52, 1.55), look)
        if across < 9 or abs(s - long / 2) < 4.1:
            continue
        if k % 2 and p.put("low_table", *at(s, across - 2.0), look):
            for d in (-1, 1):
                p.put("leather_chair", *at(s + d * 1.13, across - 2.0), -d * 90 if flat else 90 + d * 90, gap=0.08)
            p.put("plant", *at(s + 1.96, across - 1.83), scale=(1.2, 1.2, 1.26))
        else:
            p.put("rolling_board", *at(s, across - 1.54), look + 180)
            p.put("poster_stand", *at(s - 1.46, across - 1.7), look + 171, gap=0.08)
            p.put("poster_stand", *at(s + 1.46, across - 1.7), look + 189, gap=0.08)
    for s in np.arange(5.0, long - 3.5, 8.4):
        if across > 15:
            p.put("bench", *at(s, across * 0.36), look)
        if p.inside.contains(Point(at(s, across * 0.74)).buffer(0.8)):
            p.put("long_banner", *at(s, across * 0.74), look, z=p.high, loose=True)
    if p.spot("umbrellas"):
        p.spot("bins")


@piece(1.86, 0.34, 0.92)
def belt_posts(p):
    """A pair of retractable belt stanchions on weighted feet."""
    for x in (-0.76, 0.76):
        p.round(x, 0, 0, 0.048, 0.164, DARK, "rubber", sides=12)
        p.round(x, 0, 0.048, 0.885, 0.029, STEEL, "metal", sides=8, top=False)
        p.round(x, 0, 0.885, 0.975, 0.048, DARK, "gloss", sides=10)
    p.b(-0.72, 0.72, -0.005, 0.005, 0.902, 0.952, (0.19, 0.025, 0.017), "cloth")


@piece(1.52, 0.72, 0.65)
def planter(p):
    """A low trough of broad leaves, with the new growth standing upright."""
    p.b(-0.57, 0.57, -0.19, 0.19, 0.0, 0.06, DARK, "rubber", sides="xXyY")
    p.b(-0.65, 0.65, -0.26, 0.26, 0.06, 0.44, (0.35, 0.33, 0.30), "terrazzo", sides="xXyYZ")
    p.b(-0.61, 0.61, -0.22, 0.22, 0.44, 0.446, (0.038, 0.026, 0.015), "carpet", sides="Z")
    for i in range(30):
        angle = i * 2.40
        u = np.array([np.cos(angle), np.sin(angle), 0])
        side = np.array([-u[1], u[0], 0])
        shoot = np.array([0.24 * (i % 5 - 2), 0.04 * np.cos(i), 0.445])
        blade = []
        for t in np.linspace(0, 1, 5):
            mid = shoot + u * (0.09 + 0.03 * (i % 7)) * t + np.array([0, 0, (0.26 + 0.07 * (i % 6)) * (t - 0.54 * t ** 4)])
            w = 0.055 * np.sin(np.pi * (0.05 + 0.94 * t))
            blade.append([mid + side * j * w + (0, 0, abs(j) * w * 0.35) for j in (-1, 0, 1)])
        p.skin(blade, 0.0015, (0.026 + 0.012 * (i % 4), 0.095 + 0.024 * (i % 5), 0.027), "gloss")


def food_street(p) -> None:
    """Stalls along the longest wall without windows, tables of many kinds before them, and what a canteen needs."""
    from .furnish import CLOTH, DESKS, _round
    lit = lambda side: sum(np.hypot(*(b - a)) for a, b in p.lit if {"left": abs(a[0] - p.x0) < 0.5 and abs(b[0] - p.x0) < 0.5, "right": abs(a[0] - p.x1) < 0.5 and abs(b[0] - p.x1) < 0.5, "far": abs(a[1] - p.y1) < 0.5 and abs(b[1] - p.y1) < 0.5, "door": abs(a[1] - p.y0) < 0.5 and abs(b[1] - p.y0) < 0.5}[side])
    side = max(("left", "right", "far", "door"), key=lambda s: p.edge(s) - 1.6 * lit(s) - 2.5 * sum(1 for q, _ in p.doors if {"left": q[0] - p.x0, "right": p.x1 - q[0], "far": p.y1 - q[1], "door": q[1] - p.y0}[s] < 1.2))
    P, Q, at, look = p.faced(side)
    k = 0
    for s in np.arange(1.6, P - 1.3, 2.62):
        if p.put("stall", *at(s, 1.85), look + 180):
            k += 1
            p.put(p.pick(["range", "fridge", "sink", "range"]), *at(s, 0.47), look + 180)
    q = 4.6
    row = 0
    while q < Q - 1.1:
        kind = row % 4
        step = 2.9 if kind == 1 else 1.95
        x = 1.0
        while x < P - 1.0:
            if kind == 1:
                _round(p, *at(x + 0.4, q + 0.35))
                x += 2.7
            elif kind == 3:
                if p.put("table", *at(x, q), look, DESKS[3]):
                    for s in (-0.35, 0.35):
                        p.put("stool", *at(x + s, q - 0.55), 0, p.style["seat"], loose=True)
                        p.put("stool", *at(x + s, q + 0.55), 0, p.style["seat"], loose=True)
                x += 1.46 if int(x / 1.46) % 3 else 2.3
            else:
                p.put("canteen_table", *at(x, q), look, p.pick([p.style["top"], (0.60, 0.57, 0.50)]))
                x += 2.35
        q += step
        row += 1
    p.spot("bins"), p.spot("fountain"), p.spot("bins")
    p.spot("vending", p.pick(CLOTH)), p.spot("plant"), p.spot("plant"), p.spot("television")
    p.things = ("tray", "tray", "drink", "noodles")


def coffee(p) -> None:
    """Brown leather, round tables, lamps on long cords, a bar of slats."""
    from .furnish import CLOTH
    side = "far" if not any(abs((a[1] + b[1]) / 2 - p.y1) < 0.5 for a, b in p.lit) else "left"
    P, Q, at, look = p.faced(side)
    n = max(1, int((P - 1.0) // 2.62)) if P < 9 else 2
    for k in range(n):
        p.put("coffee_bar", *at(P / 2 + (k - (n - 1) / 2) * 2.62, 1.75), look + 180)
    for k in range(3):
        p.put("stool", *at(P / 2 - 0.9 + 0.9 * k, 2.55), 0, (0.19, 0.085, 0.04))
    nx, ny = max(1, int((P - 0.6) // 2.3)), max(1, int((Q - 3.6) // 2.3))
    for i in range(nx):
        for j in range(ny):
            x, y = at(0.3 + (P - 0.6) * (i + 0.5) / nx, 3.4 + (Q - 3.6) * (j + 0.5) / ny)
            if (i + 2 * j) % 5 == 4 and p.put("low_table", x, y):
                p.put("sofa", x, y - 1.02, 0, p.pick([(0.19, 0.085, 0.04), (0.10, 0.11, 0.12)]))
                p.put("leather_chair", x, y + 1.02, 180)
            elif p.put("round_table", x, y, 0, (0.16, 0.095, 0.055), scale=(0.66, 0.66, 0.97)):
                start = p.turn.uniform(0, 180)
                for k in range(2 + (i + j) % 2):
                    a = np.radians(start + 360 / (2 + (i + j) % 2) * k)
                    p.put("leather_chair", x + 0.78 * np.sin(a), y + 0.78 * np.cos(a), float(np.degrees(a)) + 180, loose=True)
            p.put("pendant", x, y, 0, p.pick([(0.03, 0.03, 0.032), (0.42, 0.26, 0.07)]), z=p.high, loose=True)
            p.above.append(np.array([x, y]))
    p.spot("bookcase"), p.spot("plant"), p.spot("plant"), p.spot("magazines")
    p.things = ("mug", "mug", "laptop", "books", "drink")


def pods(p) -> None:
    """White cabins to talk in, sofas and low tables between them."""
    from .furnish import CLOTH
    nx, ny = max(1, int(p.wide // 4.6)), max(1, int(p.deep // 4.2))
    for i in range(nx):
        for j in range(ny):
            x, y = p.x0 + p.wide * (i + 0.5) / nx, p.y0 + p.deep * (j + 0.5) / ny
            k = (i + 2 * j) % 4
            if k in (0, 2) and p.put("pod", x, y, 0 if (i + j) % 2 else 180, gap=0.3):
                continue
            if p.put("low_table", x, y):
                cloth = p.pick([(0.13, 0.13, 0.145), *CLOTH])
                p.put("sofa", x, y + 1.05, 180, cloth)
                p.put("armchair", x - 1.05, y, 90, cloth)
                p.put("wing_chair", x + 1.1, y, 270, p.pick(CLOTH))
    p.things = ("laptop", "books", "mug", "headphones")


def judo(p) -> None:
    """Green mats from wall to wall, red ones around the place of the fight."""
    step = 1.0
    for x in np.arange(p.x0 + 0.5, p.x1 - 0.5, step):
        for y in np.arange(p.y0 + 1.3, p.y1 - 0.4, 2 * step):
            inside = p.x0 + 2 < x < p.x1 - 2 and p.y0 + 2.6 < y < p.y1 - 1.8
            q = [p.o + p.u * a + p.n * b for a, b in ((x + 0.006, y + 0.006), (x + step - 0.006, y + 0.006), (x + step - 0.006, y + 2 * step - 0.006), (x + 0.006, y + 2 * step - 0.006))]
            if x + step < p.x1 and y + 2 * step < p.y1:
                p.storey.marks.append((q, MATS if inside else (0.34, 0.05, 0.04)))
    p.spot("soft_mats"), p.spot("bench"), p.spot("bench")


def weights_room(p) -> None:
    """Iron: racks and benches in the middle, machines and dumbbells along the walls, a mirror."""
    from .furnish import looking_glass
    looking_glass(p)
    p.row("cable_station", "far", 0.6, p.wide - 0.6, gap=0.5, most=3, middle=True)
    p.row("dumbbells", "left", 1.3, gap=0.3, most=3)
    nx, ny = max(1, int((p.wide - 2.0) // 2.7)), max(1, int((p.deep - 4.0) // 2.9))
    for i in range(nx):
        for j in range(ny):
            p.put(("power_rack", "weights", "weights")[(i + 2 * j) % 3], p.x0 + 1.4 + (p.wide - 2.0) * (i + 0.5) / nx, p.y0 + 1.8 + (p.deep - 4.0) * (j + 0.5) / ny, 0)
    p.spot("kettlebells"), p.spot("soft_mats"), p.spot("standing_fan"), p.spot("bench"), p.spot("fountain")


MAKE = {name: globals()[name] for name in ROOMS} | {"pool": pool, "auditorium": auditorium, "atrium": atrium}
SPREAD = {"food_street", "coffee", "pods"}
