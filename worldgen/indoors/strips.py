"""Rooms that are much longer than deep: every few metres along them something else is done.

Such a room lies behind other rooms or along a slanted wall. s runs along its longer wall with fewer windows, the bare
one, and q goes from that wall across to the other. A way along the middle stays free.
"""

from __future__ import annotations

import numpy as np
from shapely import contains_xy

from .pieces import PIECES

CLOTH = [(0.16, 0.18, 0.21), (0.28, 0.22, 0.16), (0.09, 0.15, 0.20), (0.25, 0.08, 0.07), (0.11, 0.17, 0.12), (0.36, 0.32, 0.26)]
PAINTS = [(0.45, 0.10, 0.06), (0.06, 0.20, 0.38), (0.48, 0.35, 0.08), (0.10, 0.28, 0.18), (0.30, 0.14, 0.32), (0.10, 0.10, 0.11)]


class Strip:
    def __init__(self, p):
        self.p = p
        pair = ("door", "far") if p.wide >= p.deep else ("left", "right")
        glass = {side: sum(np.hypot(*(b - a)) for a, b in p.lit if self._on(side, a, b)) for side in pair}
        self.bare = min(pair, key=lambda side: glass[side])
        self.long, self.across, self.at, self.look = p.faced(self.bare)
        self.back = self.look + 180  # from the bare wall into the room

    def _on(self, side: str, a, b) -> bool:
        p = self.p
        value, k = {"door": (p.y0, 1), "far": (p.y1, 1), "left": (p.x0, 0), "right": (p.x1, 0)}[side]
        return abs(a[k] - value) < 0.5 and abs(b[k] - value) < 0.5

    def wall(self, kind: str, s: float, colour=(1, 1, 1), **options) -> bool:
        """With its back to the bare wall."""
        return self.p.against(kind, self.bare, s if self.bare in ("left", "far") else self.long - s, colour, **options)

    def end(self, s: float, half: float) -> float:
        """Where the other wall, which may be slanted, leaves off for something half as wide."""
        q = np.arange(self.across - 1.2, self.across + 1.5, 0.03)
        clear = np.all([contains_xy(self.p.shape, *np.broadcast_arrays(*self.at(s + d, q))) for d in (-half, 0, half)], 0)
        return float(q[clear.argmin() - 1]) if clear[0] and not clear.all() else self.across

    def rim(self, kind: str, s: float, look: float, depth: float, colour=(1, 1, 1), **options) -> bool:
        """At the other wall, where the windows are."""
        half = PIECES[kind].size[0 if round((look - self.look) / 90) % 2 == 0 else 1] / 2
        return self.p.put(kind, *self.at(s, self.end(s, half) - depth / 2 - 0.02), look, colour, **options)

    def seat(self, kind: str, s: float, q: float, look: float, colour) -> None:
        self.p.put(kind, *self.at(s, q), look, colour, loose=True)


def desks(t: Strip, a: float, b: float) -> None:
    """Desks in a row before the windows, a second row at the bare wall if there is room."""
    p, top = t.p, t.p.style["top"]
    for k in range(int((b - a) // 1.45)):
        s = a + 0.73 + 1.45 * k
        for q, look, room in ((t.end(s, 0.7) - 0.37, t.back, 0.0), (0.37, t.look, 5.0)):
            if t.across > room and p.put("desk", *t.at(s, q), look, top):
                way = 1 if look == t.look else -1
                p.put(p.pick(["computer", "computer", "computer_two"]), *t.at(s, q - 0.08 * way), look, z=0.745, loose=True)
                t.seat("office_chair", s, q + 0.62 * way, look, p.style["cloth"])
    if t.across <= 5.0:
        t.wall(p.pick(["cabinet", "bookcase", "small_board", "store_shelf"]), a + (b - a) * 0.5)


def tables(t: Strip, a: float, b: float) -> None:
    """Tables that stand out from the windows, two or four people at each."""
    p, seat, top = t.p, t.p.style["seat"], t.p.style["top"]
    for k in range(int((b - a) // 2.1)):
        s = a + 1.05 + 2.1 * k
        for q in (t.end(s, 0.35) - 0.75, *((0.75,) if t.across > 5.0 else ())):
            if p.put("table", *t.at(s, q), t.look + 90, top):
                for d, e in ((-0.55, -0.34), (-0.55, 0.34), (0.55, -0.34), (0.55, 0.34)):
                    t.seat("chair", s + d, q + e, _toward(t, -np.sign(d)), seat)


def _toward(t: Strip, way: float) -> float:
    """The direction of growing (way 1) or falling s."""
    a, b = np.asarray(t.at(0, 0)), np.asarray(t.at(way, 0))
    return float(np.degrees(np.arctan2(*(b - a))))


def sofas(t: Strip, a: float, b: float) -> None:
    p, m = t.p, (a + b) / 2
    cloth = p.pick([p.style["cloth"], *CLOTH])
    p.put("rug", *t.at(m, min(1.5, t.across / 2)), t.look, p.pick(PAINTS), loose=True)
    t.wall("sofa", m, cloth)
    if t.across > 3.4:
        p.put("low_table", *t.at(m, 1.42), t.look)
    if t.across > 4.4:
        for d in (-0.5, 0.5):
            p.put("armchair", *t.at(m + d, 2.45), t.look, cloth)
    t.wall("plant", m + 1.35)
    t.wall(p.pick(["magazines", "low_shelf", "bookcase"]), m - 1.6)
    t.rim(p.pick(["foosball", "low_shelf", "shelf_cubes", "piano"]), m, t.look, 0.70)


def shelves(t: Strip, a: float, b: float) -> None:
    """A wall of books and two chairs in the light."""
    p, m = t.p, (a + b) / 2
    count = int((b - a - 0.4) // 0.9)
    for k in range(count):
        t.wall("bookcase", m + (k - (count - 1) / 2) * 0.9)
    cloth = p.pick(CLOTH)
    for d, turn in ((-0.95, 25), (0.95, -25)):
        t.rim("armchair", m + d, t.look, 0.85, cloth)
    t.rim("low_table", m, t.look, 0.95)


def quiet(t: Strip, a: float, b: float) -> None:
    """Armchairs that look out of the window."""
    p, cloth = t.p, t.p.pick(CLOTH)
    for s in np.arange(a + 0.7, b - 0.5, 1.5):
        p.put("armchair", *t.at(s, t.end(s, 0.4) - 1.25), t.back, cloth)
        t.rim("plant" if p.chance(0.3) else "shelf_cubes", s + 0.75, t.look, 0.5)
    t.wall(p.pick(["trophy_case", "magazines", "low_shelf", "sofa"]), (a + b) / 2)


def show(t: Strip, a: float, b: float) -> None:
    """Pictures on the bare wall, sculpture and glass cases before the windows, a bench between them."""
    p, m = t.p, (a + b) / 2
    count = max(1, int((b - a) // 1.75))
    for k in range(count):
        t.wall("picture" if p.chance(0.7) else "small_picture", a + (b - a) * (k + 0.5) / count, loose=True)
    if p.chance(0.4):
        t.rim("glass_case", m - 0.8, t.look, 0.65)
        t.rim("plinth", m + 1.1, t.look, 0.75, p.pick(PAINTS))
    else:
        for s in np.arange(a + 0.8, b - 0.3, 2.2):
            t.rim("plinth", s, t.look, 0.75, p.pick(PAINTS))
    if t.across > 4.2:
        p.put("bench", *t.at(m, t.across / 2), t.look)


def stands(t: Strip, a: float, b: float) -> None:
    """Posters of a conference or of a club."""
    p = t.p
    for k, s in enumerate(np.arange(a + 0.7, b - 0.5, 1.25)):
        if t.across > 3.6 or k % 2:
            t.wall("poster_stand", s, off=0.12)
        else:
            t.wall("framed_poster", s, loose=True)
    t.rim("bench", (a + b) / 2, t.look, 0.45)


def talk(t: Strip, a: float, b: float) -> None:
    """A board and a few chairs that were drawn up to it."""
    p, m = t.p, (a + b) / 2
    p.put("rolling_board", *t.at(m, 0.45), t.back)
    for k in range(6):
        d, q = (k % 3 - 1) * 0.72, 1.75 + 0.85 * (k // 3)
        if q < t.across - 0.45:
            p.put("chair", *t.at(m + d + p.turn.uniform(-0.1, 0.1), q + p.turn.uniform(-0.1, 0.1)), t.look, p.style["seat"], gap=-0.06)
    t.wall(p.pick(["cabinet", "chair_stack", "folded_tables"]), b - 0.75)


def pantry(t: Strip, a: float, b: float) -> None:
    """Where everybody ends up: a fridge, a kitchen and a table."""
    p, m = t.p, (a + b) / 2
    t.wall("fridge", m - 1.55)
    t.wall("kitchen_unit", m)
    t.wall("bins", m + 1.7)
    if t.across > 4.0:
        x, y = t.at(m, t.across - 0.95)
        if p.put("round_table", x, y, 0, p.style["top"]):
            for k in range(4):
                r = np.radians(90 * k + 40)
                p.put("chair", x + 0.84 * np.sin(r), y + 0.84 * np.cos(r), 90 * k + 220, p.style["seat"], loose=True)


def play(t: Strip, a: float, b: float) -> None:
    p, m = t.p, (a + b) / 2
    if t.across > 5.2:
        p.put("ping_pong", *t.at(m, t.across / 2), t.look + 90)
        return
    t.wall(p.pick(["arcade", "piano", "arcade"]), a + 1.0)
    t.rim("foosball", m, t.look, 0.70)
    t.wall("lockers", b - 0.6)
    t.wall("lockers", b - 1.05)


# What follows one another in a room, and how many metres each takes.
MIX = {"commons": ("tables", "sofas", "talk", "shelves", "play", "tables", "quiet", "pantry", "stands"), "exhibition": ("show", "quiet", "show", "stands", "show", "shelves"), "graduate": ("desks", "desks", "sofas", "desks", "talk", "desks", "pantry"),
       "study": ("tables", "desks", "shelves", "tables", "quiet"), "lounge": ("sofas", "play", "shelves", "tables", "pantry", "quiet"), "meeting": ("talk", "tables", "shelves"), "seminar": ("talk", "tables", "stands"), "club": ("sofas", "talk", "play", "shelves", "pantry")}
METRES = {"desks": 5.8, "tables": 6.4, "sofas": 5.2, "shelves": 5.0, "quiet": 5.0, "show": 6.6, "stands": 5.6, "talk": 4.8, "pantry": 5.2, "play": 5.0}
BORDER = ("plant", "partition", None, "shelf_cubes", None)


def suits(p) -> bool:
    """Whether a place is such a room."""
    low, high = sorted((p.wide, p.deep))
    return p.room.kind in MIX and p.room.group == "room" and high > 12.5 and high > 3.0 * low and low > 1.9


def strip(p) -> None:
    t, mix = Strip(p), MIX[p.room.kind]
    k, s = int(p.turn.integers(len(mix))), 0.35
    while s < t.long - 2.6:
        name = mix[k % len(mix)]
        end = min(s + METRES[name] * p.turn.uniform(0.92, 1.08), t.long - 0.3)
        globals()[name](t, s, end)
        wall = p.pick(BORDER)
        if wall:
            t.rim(wall, end + 0.12, t.look, p.pick([0.55, 0.9]), p.style["cloth"] if wall == "partition" else (1, 1, 1))
        s, k = end + 0.45, k + 1
    p.things = ("snacks", "headphones", "drink", "chess_board", "noodles")
