"""The hall behind the main door of 浩然圖書館, after photographs of 2021: a white ring hangs from the ceiling over four
round columns, below it stand a curved wooden desk and low stone walls. The red form on its plinth is our own."""

from __future__ import annotations

import numpy as np
from shapely.geometry import Point, box

from .pieces import ANY, DARK, STEEL, WHITE, piece
from .places_nycu import _letters
from .programme import ROOMS as STANDARD

CREAM, GRANITE, MARBLE = (0.60, 0.565, 0.49), (0.215, 0.215, 0.21), (0.47, 0.43, 0.36)
HONEY, FLAME = (0.40, 0.215, 0.085), (0.52, 0.022, 0.012)
RING, INNER, DROP = 4.5, 3.35, 0.62  # half widths of the ring, and how far it hangs down
POSTS = [(3.0 * a, 2.55 * b) for a in (-1, 1) for b in (-1, 1)]

ROOMS = {"rotunda": dict(STANDARD["library_desk"], name="服務大廳", width=(10.4, 12.0, 16.0), deep=10.0, floor="terrazzo", ceiling="paint")}


def _arc(p, r0, r1, a0, a1, z0, z1, colour, material="paint", steps=10, ends=True, sides="oitb") -> None:
    """A curved wall between two radii, from angle a0 to a1 in degrees, 0 at +y and turning towards +x. sides: outside, inside, top, below."""
    a = np.radians(np.linspace(a0, a1, steps + 1))
    way = np.c_[np.sin(a), np.cos(a), 0 * a]
    i = np.arange(steps)
    rise = np.array([0, 0, 1.0])
    for r, sign, side in ((r1, 1, "o"), (r0, -1, "i")):
        if side in sides:
            v = np.concatenate([way * r + rise * z0, way * r + rise * z1])
            f = np.concatenate([np.c_[i + 1, i, i + steps + 1], np.c_[i + 1, i + steps + 1, i + steps + 2]])
            p.smooth(v, np.concatenate([way, way]) * sign, f if sign > 0 else f[:, ::-1], colour, material)
    for z, up, side in ((z1, 1, "t"), (z0, -1, "b")):
        if side in sides:
            for k in i:
                q = [way[k] * r0, way[k] * r1, way[k + 1] * r1, way[k + 1] * r0]
                q = [c + rise * z for c in q]
                p.quad(*(q[::-1] if up > 0 else q), colour, material)
    if ends:
        for k, turn in ((0, 1), (-1, -1)):
            q = [way[k] * r0 + rise * z0, way[k] * r1 + rise * z0, way[k] * r1 + rise * z1, way[k] * r0 + rise * z1]
            p.quad(*(q if turn < 0 else q[::-1]), colour, material)


@piece(2 * RING, 2 * RING)
def ring_ceiling(p):
    """Hangs from the ceiling."""
    _arc(p, INNER, RING, 0, 360, -DROP, 0, WHITE, "paint", 56, ends=False, sides="oib")
    for x, y in POSTS:
        p.round(x, y, -DROP - 0.34, -DROP, 0.50, CREAM, sides=20, top=False, bottom=True)


@piece(0.25, 0.25)
def recessed_lamp(p):
    p.round(0, 0, -0.018, 0, 0.125, CREAM, "metal", sides=12, top=False, bottom=True)
    p.round(0, 0, -0.020, -0.018, 0.101, DARK, sides=12, top=False, bottom=True)
    p.round(0, 0, -0.022, -0.020, 0.086, (1.0, 0.83, 0.60), "lamp", sides=12, top=False, bottom=True)


@piece(0.74, 0.74, 1.0)
def granite_post(p):
    """One metre high; the place says how high it stands."""
    p.round(0, 0, 0, 1, 0.37, GRANITE, "terrazzo", sides=20, top=False)


def _couplet(p, words):
    p.b(-0.27, 0.27, -0.03, 0, 0, 1.92, (0.055, 0.022, 0.014), "timber", sides="xXYzZ")
    p.b(-0.215, 0.215, 0, 0.004, 0.06, 1.86, (0.63, 0.615, 0.55), sides="Y")
    for k, sign in enumerate(words):
        _letters(p, sign, 0, 0.007, 1.45 - 0.435 * k, 0.33, (0.02, 0.018, 0.016), "kai")


@piece(0.54, 0.04)
def couplet_right(p):
    _couplet(p, "知新致遠")


@piece(0.54, 0.04)
def couplet_left(p):
    _couplet(p, "崇實篤行")


@piece(1.62, 0.50, 0.95)
def stone_curb(p):
    """A piece of 22 degrees of the low wall; the middle of the round lies at -y."""
    for sheet_low, sheet_high, wide in ((0.0, 0.10, 0.02), (0.10, 0.88, 0.0), (0.88, 0.95, 0.03)):
        start = len(p.parts)
        _arc(p, 3.98 - wide, 4.30 + wide, -11, 11, sheet_low, sheet_high, MARBLE if wide != 0.02 else GRANITE, "stone", 4, sides="oit" if sheet_low > 0.8 else "oi")
        p.parts[start:] = [(np.asarray(q[0]) - (0, 4.14, 0), *q[1:]) for q in p.parts[start:]]


@piece(1.36, 0.86, 1.06)
def curved_desk(p):
    """A piece of 32 degrees of the desk where books are lent; the guests stand at +y, the middle of the round lies at -y."""
    start = len(p.parts)
    _arc(p, 1.52, 2.32, -16, 16, 0.0, 0.10, DARK, steps=5, sides="o")
    _arc(p, 2.20, 2.36, -16, 16, 0.10, 1.02, HONEY, "timber", 5, sides="oi")
    _arc(p, 2.10, 2.42, -16, 16, 1.02, 1.06, (0.27, 0.13, 0.05), "timber", 5)
    _arc(p, 1.56, 2.20, -16, 16, 0.70, 0.735, (0.50, 0.42, 0.31), "timber", 5)
    for a in (-15.8, 15.0):
        _arc(p, 1.56, 2.20, a, a + 0.8, 0.10, 0.70, HONEY, "timber", 1, sides="i")
    for a in (-16, -5.3, 5.3):  # joints of the panels
        _arc(p, 2.355, 2.363, a - 0.1, a + 0.1, 0.10, 1.02, (0.10, 0.045, 0.018), steps=1, ends=False, sides="o")
    p.parts[start:] = [(np.asarray(q[0]) - (0, 1.98, 0), *q[1:]) for q in p.parts[start:]]


@piece(1.25, 0.85, 0.72)
def red_form(p):
    """Three blades that turn around each other as they rise, on a block of marble with a small plate."""
    p.b(-0.60, 0.60, -0.40, 0.40, 0, 0.66, MARBLE, "stone", sides="xXyYZ")
    p.b(-0.625, 0.625, -0.425, 0.425, 0.66, 0.72, CREAM, "stone")
    p.b(-0.15, 0.15, 0.40, 0.406, 0.30, 0.48, (0.42, 0.30, 0.10), "metal", sides="Y")
    p.round(0, 0, 0.72, 0.76, 0.24, DARK, "gloss", sides=18)
    t = np.linspace(0, 1, 19)[:, None]
    for k, (high, reach) in enumerate(((1.28, 0.30), (0.98, 0.36), (0.70, 0.40))):
        a = np.radians(120 * k + 200 * t ** 1.2)
        r = 0.04 + reach * np.sin(np.pi * np.minimum(t * 1.05, 1)) ** 0.8
        middle = np.c_[r * np.cos(a), r * np.sin(a) * 0.75, 0.76 + high * t]
        wide = 0.17 * np.sin(np.pi * np.clip(0.12 + 0.88 * t, 0, 1)) ** 0.9 + 0.004
        out = np.c_[np.cos(a + 0.9), np.sin(a + 0.9), 0.35 + 0 * a]
        out /= np.linalg.norm(out, axis=1)[:, None]
        ahead = np.gradient(middle, axis=0)
        normal = np.cross(ahead, out)
        normal /= np.maximum(np.linalg.norm(normal, axis=1), 1e-9)[:, None]
        n = len(t)
        i = np.arange(n - 1)
        for sign in (1, -1):  # a thin body, round in the middle
            v = np.concatenate([middle - out * wide, middle + normal * sign * (0.18 * wide + 0.004), middle + out * wide])
            turn = np.concatenate([normal * sign - out * 0.8, normal * sign, normal * sign + out * 0.8])
            f = np.concatenate([np.concatenate([np.c_[i + s, i + s + n, i + s + n + 1], np.c_[i + s, i + s + n + 1, i + s + 1]]) for s in (0, n)])
            p.smooth(v, turn / np.linalg.norm(turn, axis=1)[:, None], f if sign < 0 else f[:, ::-1], FLAME, "gloss")


@piece(4.96, 0.46, 1.86)
def felt_screen(p):
    """Four grey boards in black frames, for the next exhibition."""
    for k in range(4):
        x = (k - 1.5) * 1.24
        p.b(x - 0.60, x + 0.60, -0.018, 0.018, 0.34, 1.82, (0.185, 0.19, 0.215), "carpet", sides="yY")
        for s in (-1, 1):
            p.b(x + s * 0.60 - 0.016, x + s * 0.60 + 0.016, -0.022, 0.022, 0.05, 1.86, DARK, "metal", sides="xXyYZ")
            p.b(x + s * 0.60 - 0.016, x + s * 0.60 + 0.016, -0.22, 0.22, 0, 0.05, DARK, "metal", sides="xXyYZ")
        for z in (0.32, 1.82):
            p.b(x - 0.60, x + 0.60, -0.02, 0.02, z, z + 0.032, DARK, "metal")


def _stand(p, kind: str, x: float, y: float, look: float, **options) -> None:
    """Set down a piece of a round, whose neighbours touch it, together with the block that stops the player."""
    from .pieces import PIECES
    p.put(kind, x, y, look, loose=True, **options)
    (w, d), a = PIECES[kind].size, np.radians(look)
    w, d = (abs(np.cos(a)) * w + abs(np.sin(a)) * d) / 2 * 0.94, (abs(np.sin(a)) * w + abs(np.cos(a)) * d) / 2 * 0.94
    ring = (x - w, y - d, x + w, y + d)
    item = p.items[-1][0]
    p.items[-1] = (item, ring, PIECES[kind].tall * item[7])
    for i in range(int(ring[0] // 2), int(ring[2] // 2) + 1):
        for j in range(int(ring[1] // 2), int(ring[3] // 2) + 1):
            p.near.setdefault((i, j), []).append(ring)


def rotunda(p) -> None:
    """Everything is set as if the way in lay at -y, and then turned towards the door through which most people come."""
    from . import furnish as F
    if min(p.wide, p.deep) < 2 * RING + 0.6 or p.high < 2.7:
        return F.library_desk(p)
    middle = np.array([(p.x0 + p.x1) / 2, (p.y0 + p.y1) / 2])
    gates = [p._point(w.place) - middle for w in p.storey.level.ways if w.style == "entrance"]
    way = min(gates, key=np.linalg.norm, default=np.array([0.0, -1.0]))
    ahead = (np.array([np.sign(way[0]), 0]) if abs(way[0]) > abs(way[1]) else np.array([0, np.sign(way[1])])) if way.any() else np.array([0.0, -1.0])
    turned = float(np.degrees(np.arctan2(*ahead))) - 180
    room = ((p.wide if ahead[0] else p.deep) - 2 * RING) / 2
    middle = middle - ahead * min(max(room - 0.6, 0), 1.0)  # a little back from the door
    # The curved sections touch one another. Reserve the whole circle before fitting any of them.
    footprint = Point(middle).buffer(RING + 0.16)
    if not p.shape.covers(footprint) or any(footprint.intersects(box(*bounds)) for _, bounds in p.doors):
        return F.library_desk(p)
    a = np.radians(turned)
    u, n = np.array([np.cos(a), -np.sin(a)]), np.array([np.sin(a), np.cos(a)])
    at = lambda x, y: middle + u * x + n * y
    world = lambda q: p.o + p.u * q[0] + p.n * q[1]

    def put(kind, x, y, look=0.0, *rest, block=False, **options):
        return (_stand if block else p.put)(*((p,) if block else ()), kind, *at(x, y), look + turned, *rest, **options)

    column = p.storey.house.spec.get("pillar", "column")
    for k in reversed(range(len(p.items))):
        item, rect, _ = p.items[k]
        if item and item[0] == column and np.linalg.norm(np.array(item[1:3]) - world(middle)) < RING + 0.5:
            del p.items[k]  # here the four posts carry the ceiling
            for nearby in p.near.values():
                if rect in nearby:
                    nearby.remove(rect)
    low = p.high - DROP
    put("ring_ceiling", 0, 0, z=p.high, loose=True)
    p.storey.lamps[:] = [v for v in p.storey.lamps if np.hypot(*(np.array(v[:2]) - world(middle))) > RING + 0.65]
    for r, count, z in (((RING + INNER) / 2, 14, low), (2.45, 9, p.high), (1.1, 5, p.high)):
        for s in 2 * np.pi * (np.arange(count) + 0.5) / count:
            p.storey.lamps.append((*world(at(r * np.sin(s), r * np.cos(s))), z, "recessed_lamp", 0.0))
    for x, y in POSTS:
        put("granite_post", x, y, block=True, scale=(1, 1, low))
    for sign, words in ((-1, "couplet_left"), (1, "couplet_right")):
        height = min(1.92, low - 0.96)
        put(words, sign * 3.0, -2.55 - 0.40, 180, z=0.54, scale=(1, 1, height / 1.92), loose=True)
    # The floor below the ring is red, with a grey band around it.
    s = np.linspace(0, 2 * np.pi, 81)
    for b, c in zip(s[:-1], s[1:]):
        for r0, r1, colour in ((0.0, 3.95, (0.31, 0.168, 0.123)), (3.95, 4.62, (0.20, 0.195, 0.185))):
            points = [(*world(at(r * np.sin(v), r * np.cos(v))), 0.003) for v, r in ((c, r1), (b, r1), (b, r0), (c, r0))]
            p.storey.sheet.quad(*points, colour, "terrazzo")
    for side in (-1, 1):  # low walls left and right, open towards the door and behind
        for k in (-1, 0, 1):
            b = np.radians(90 * side + 22 * k)
            put("stone_curb", 4.14 * np.sin(b), 4.14 * np.cos(b), np.degrees(b), block=True)
    for k in (-1, 0, 1):
        b = np.radians(180 + 32 * k)
        put("curved_desk", 1.98 * np.sin(b), 1.35 + 1.98 * np.cos(b), 180 + 32 * k, block=True)
        put("computer", 1.86 * np.sin(b), 1.35 + 1.86 * np.cos(b), 180 + 32 * k, z=0.735, loose=True)
        if k:
            put("office_chair", 1.05 * np.sin(b), 1.35 + 1.05 * np.cos(b), 180 + 32 * k, p.style["cloth"], loose=True)
    put("red_form", 0, -2.55, 180)
    for sign in (-1, 1):
        put("plant", sign * 4.0, -3.55)
    put("poster_stand", 1.98, -3.28, 188, gap=0.14)
    if p.wide > 2 * RING + 5.6:
        p.put("felt_screen", p.x0 + 2.7, p.y0 + p.deep * 0.4, 180, gap=0.5)


MAKE = {"rotunda": rotunda}
