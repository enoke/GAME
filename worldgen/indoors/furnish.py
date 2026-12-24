"""Put furniture into the rooms of a storey, each kind of room in the way it is used.

A room is seen from its door: x runs along the wall with the door, y into the room. What does not fit, or would stand
in front of a door, is left out, and the doors of a room always stay connected.
"""

from __future__ import annotations

import numpy as np
from shapely import contains_xy
from shapely.affinity import affine_transform
from shapely.geometry import Point, Polygon, box
from shapely.prepared import prep

from .pieces import PIECES
from .plan import fill

SEATS = [(0.045, 0.12, 0.26), (0.05, 0.19, 0.13), (0.33, 0.12, 0.05), (0.12, 0.13, 0.14), (0.30, 0.045, 0.05), (0.42, 0.29, 0.06)]
CLOTH = [(0.16, 0.18, 0.21), (0.28, 0.22, 0.16), (0.09, 0.15, 0.20), (0.25, 0.08, 0.07), (0.11, 0.17, 0.12), (0.36, 0.32, 0.26)]
TOPS = [(0.50, 0.49, 0.46), (0.42, 0.31, 0.20), (0.36, 0.37, 0.38), (0.30, 0.19, 0.11)]
SHEETS = [(0.10, 0.16, 0.28), (0.30, 0.12, 0.13), (0.14, 0.24, 0.18), (0.42, 0.36, 0.22), (0.26, 0.26, 0.30), (0.36, 0.22, 0.28)]
PAINTS = [(0.45, 0.10, 0.06), (0.06, 0.20, 0.38), (0.48, 0.35, 0.08), (0.10, 0.28, 0.18), (0.30, 0.14, 0.32), (0.10, 0.10, 0.11)]
LOOK = {"far": 0, "right": 90, "door": 180, "left": 270}  # directions in a room, clockwise from into the room


class Place:
    """One room and what stands in it."""

    def __init__(self, storey, i: int, turn: np.random.Generator, style: dict):
        self.storey, self.room, self.inner, self.high = storey, storey.level.rooms[i], storey.inner[i], storey.high[i]
        self.turn, self.style = turn, style
        self.items: list[tuple] = []
        room = self.room
        u = np.asarray(room.beside[1], float) if room.beside is not None else np.array([1.0, 0.0])
        ways = [w for w in storey.level.ways if i in w.rooms]
        if room.beside is None and ways:  # look from the door
            u = np.asarray(ways[0].along, float)
        n = np.array([-u[1], u[0]])
        if ways and (np.array(self.inner.representative_point().coords[0]) - ways[0].place) @ n < 0:
            u, n = -u, -n
        self.u, self.n, self.o = u, n, np.array(self.inner.centroid.coords[0])
        self.shape = self._own(self.inner)
        self.doors = []
        for w in ways:
            p, along = self._point(w.place), np.array([w.along @ u, w.along @ n])
            across = np.array([-along[1], along[0]])
            if not contains_xy(self.shape.buffer(0.01), *(p + across * 0.5)):
                across = -across
            deep = 1.5 if w.style == "entrance" else 1.15
            c = np.array([p + along * (w.width / 2 + 0.12), p - along * (w.width / 2 + 0.12), p + along * (w.width / 2 + 0.12) + across * deep, p - along * (w.width / 2 + 0.12) + across * deep])
            self.doors.append((p + across * 0.62, (*c.min(0), *c.max(0))))
        spaces = fill(self.shape, 1.2, 0.9, 4, merge=0.15, full=0.985, fresh=True)
        self.spaces = spaces or [self.shape.bounds]
        self.x0, self.y0, self.x1, self.y1 = self.spaces[0]
        self.wide, self.deep = self.x1 - self.x0, self.y1 - self.y0
        self.inside = prep(self.shape.buffer(0.012, join_style="mitre"))
        self.lit = [(self._point(np.asarray(a)), self._point(np.asarray(b))) for a, b in storey.lit[i]]
        # Before a window only what is lower than its sill may stand.
        self.windows = [(min(a[0], b[0]) - 0.02, min(a[1], b[1]) - 0.02, max(a[0], b[0]) + 0.02, max(a[1], b[1]) + 0.02) for a, b in self.lit]

    def _own(self, shape):
        u, n, o = self.u, self.n, self.o
        return affine_transform(shape, [u[0], u[1], n[0], n[1], -o @ u, -o @ n])

    def _point(self, p) -> np.ndarray:
        d = np.asarray(p, float)[:2] - self.o
        return np.array([d @ self.u, d @ self.n])

    def pick(self, options: list):
        return options[int(self.turn.integers(len(options)))]

    def chance(self, share: float) -> bool:
        return self.turn.random() < share

    def put(self, kind: str, x: float, y: float, look: float = 0, colour=(1, 1, 1), z: float = 0.0, scale=(1, 1, 1), loose: bool = False, gap: float = 0.0) -> bool:
        """Set a piece down looking into a direction in degrees. loose: it hangs, or stands on another piece."""
        piece = PIECES[kind]
        w, d = piece.size[0] * scale[0] / 2, piece.size[1] * scale[1] / 2
        w, d = (d, w) if round(look / 90) % 2 else (w, d)
        ring = (x - w - gap, y - d - gap, x + w + gap, y + d + gap)
        if not loose:
            if not self.inside.contains(box(x - w, y - d, x + w, y + d)):
                return False
            if any(ring[0] < b[2] and ring[2] > b[0] and ring[1] < b[3] and ring[3] > b[1] for _, b in self.doors):
                return False
            if any(ring[0] < b[2] - 0.004 and ring[2] > b[0] + 0.004 and ring[1] < b[3] - 0.004 and ring[3] > b[1] + 0.004 for b in (t[1] for t in self.items if t[1] is not None)):
                return False
            if z == 0 and piece.tall > 1.25 and any(x - w < b[2] and x + w > b[0] and y - d < b[3] and y + d > b[1] for b in self.windows) and piece.tall > 1.0 and kind not in ("loft_bed", "cubicle", "shower"):
                return False
        a = np.radians(look)
        ahead = self.u * np.sin(a) + self.n * np.cos(a)
        p = self.o + self.u * x + self.n * y
        self.items.append(((kind, float(p[0]), float(p[1]), z, float(np.arctan2(ahead[1], ahead[0]) - np.pi / 2), *scale, *colour), None if loose else (x - w, y - d, x + w, y + d), piece.tall * scale[2] if not loose else 0.0))
        return True

    def edge(self, side: str) -> float:
        return self.wide if side in ("door", "far") else self.deep

    def against(self, kind: str, side: str, s: float, colour=(1, 1, 1), off: float = 0.0, **options) -> bool:
        """With its back to a wall, s metres from the left end as seen from the door."""
        d = PIECES[kind].size[1] / 2 + 0.012 + off
        x, y, look = {"door": (self.x0 + s, self.y0 + d, 0), "far": (self.x0 + s, self.y1 - d, 180), "left": (self.x0 + d, self.y0 + s, 90), "right": (self.x1 - d, self.y0 + s, 270)}[side]
        return self.put(kind, x, y, look, colour, **options)

    def row(self, kind: str, side: str, start: float = 0.05, end: float | None = None, gap: float = 0.0, most: int = 99, colour=(1, 1, 1), middle: bool = False, off: float = 0.0) -> int:
        w = PIECES[kind].size[0]
        end = self.edge(side) - 0.05 if end is None else end
        count = min(int((end - start + gap) / (w + gap)), most)
        if count < 1:
            return 0
        s = start + ((end - start) - count * (w + gap) + gap) / 2 if middle else start
        return sum(self.against(kind, side, s + w / 2 + k * (w + gap), colour, off) for k in range(count))

    def faced(self, side: str):
        """Coordinates before a wall: p along it from the left end, seen by somebody who looks at it, q away from it."""
        if side == "left":
            return self.deep, self.wide, lambda p, q: (self.x0 + q, self.y0 + p), 270
        if side == "right":
            return self.deep, self.wide, lambda p, q: (self.x1 - q, self.y1 - p), 90
        if side == "far":
            return self.wide, self.deep, lambda p, q: (self.x0 + p, self.y1 - q), 0
        return self.wide, self.deep, lambda p, q: (self.x1 - p, self.y0 + q), 180

    def fixtures(self) -> None:
        if self.high > 2.5 and self.turn.random() < 0.5:
            for side in ("left", "right"):
                if self.edge(side) > 2 and self.against("aircon", side, self.edge(side) * 0.6, loose=True):
                    break

    # -------------------------------------------------------- keep the ways free

    def connect(self) -> None:
        """Take pieces away until every door can be reached from the first one."""
        for _ in range(30):
            solid = [(k, t[1]) for k, t in enumerate(self.items) if t[2] > 0.3 and t[1] is not None]
            if len(self.doors) < 2 or not solid:
                return
            x0, y0, x1, y1 = self.shape.bounds
            step = 0.14
            xs, ys = np.arange(x0, x1, step), np.arange(y0, y1, step)
            gx, gy = np.meshgrid(xs, ys, indexing="ij")
            free = contains_xy(self.shape.buffer(-0.36), gx, gy)
            for _, b in solid:
                free[(gx > b[0] - 0.40) & (gx < b[2] + 0.40) & (gy > b[1] - 0.40) & (gy < b[3] + 0.40)] = False
            from scipy.ndimage import label
            marks, _ = label(free)
            at = []
            for p, _ in self.doors:
                near = np.hypot(gx - p[0], gy - p[1]) + np.where(free, 0, 9)
                k = np.unravel_index(np.argmin(near), near.shape)
                at.append(marks[k] if near[k] < 0.8 else -1)
            lost = next((k for k in range(1, len(at)) if at[k] != at[0] or at[k] <= 0), None)
            if lost is None and at[0] > 0:
                return
            a, b = self.doors[0][0], self.doors[lost or 0][0]
            d = b - a
            def away(r):
                c = np.array([(r[0] + r[2]) / 2, (r[1] + r[3]) / 2])
                t = np.clip((c - a) @ d / max(d @ d, 1e-6), 0, 1)
                return np.hypot(*(c - a - t * d))
            del self.items[min(solid, key=lambda s: away(s[1]))[0]]


# ---------------------------------------------------------------- teaching

def _board(p: Place, side: str, black: bool = False) -> None:
    long = p.edge(side)
    k = min(1.0, (long - 0.5) / 3.6)
    if k > 0.4:
        p.against("blackboard" if black else "whiteboard", side, long / 2, loose=True, scale=(k, 1, 1), off=0.0)
    if p.high > 2.6:
        P, Q, at, look = p.faced(side)
        p.put("projector", *at(P / 2, min(3.4, Q * 0.5)), look, z=p.high, loose=True)


def _front(p: Place) -> str:
    """The wall with the board: the short side next to the first door."""
    if p.deep > p.wide * 1.25 or not p.doors:
        return "door" if not p.lit else "left"
    return "left" if p.doors[0][0][0] - p.x0 < p.x1 - p.doors[0][0][0] else "right"


def classroom(p: Place) -> None:
    side = _front(p)
    _board(p, side, p.style["black"])
    P, Q, at, look = p.faced(side)
    back = look + 180
    p.put("lectern", *at(0.95, 1.15), back)
    seat = p.style["seat"]
    single = p.style["single"]
    q = 2.7
    while q < Q - 0.75:
        columns, x = [], 0.35
        while x + (0.62 if single else 1.36) < P - 0.25:
            columns += [x + 0.31] if single else [x + 0.33, x + 1.01]
            x += (0.62 if single else 1.36) + (0.18 if single and len(columns) % 3 else 0.72)
        shift = (P - 0.1 - (columns[-1] + 0.33 if columns else P)) / 2
        for c in columns:
            if single:
                p.put("tablet_chair", *at(c + shift, q), look)
            elif p.put("school_desk", *at(c + shift, q), look):
                p.put("chair", *at(c + shift, q + 0.42), look, seat, loose=True)
        q += 0.95 if single else 1.12
    if p.chance(0.6):
        p.against("notice_board", {"left": "right", "right": "left", "door": "far", "far": "door"}[side], p.edge(side) / 2, loose=True)


def lecture(p: Place) -> None:
    side = _front(p)
    _board(p, side)
    P, Q, at, look = p.faced(side)
    p.put("lectern", *at(1.0, 1.2), look + 180)
    p.put("canvas", *at(P * 0.72, 0.16), look + 180, loose=True)
    seat = p.style["seat"]
    blocks = max(1, int((P - 1.0) // 4.4))
    wide = blocks * 3.3 + (blocks - 1) * 1.1
    q = 3.2
    while q < Q - 0.9:
        for b in range(blocks):
            for k in range(2):
                c = (P - wide) / 2 + b * 4.4 + 0.82 + k * 1.64
                if p.put("lecture_table", *at(c, q), look):
                    for s in (-0.52, 0.0, 0.52):
                        p.put("chair", *at(c + s, q + 0.5), look, seat, loose=True)
        q += 1.2


def computer(p: Place) -> None:
    side = _front(p)
    _board(p, side)
    P, Q, at, look = p.faced(side)
    p.put("lectern", *at(0.95, 1.15), look + 180)
    columns = max(1, int((P - 1.3) // 1.42))
    left = (P - columns * 1.42 - (0.9 if columns > 3 else 0)) / 2
    q = 2.9
    while q < Q - 0.9:
        for c in range(columns):
            x = left + 0.71 + c * 1.42 + (0.9 if columns > 3 and c >= columns // 2 else 0)
            if p.put("table", *at(x, q), look, p.style["top"]):
                p.put("computer", *at(x, q - 0.05), look, z=0.745, loose=True)
                p.put("office_chair", *at(x, q + 0.62), look, p.style["cloth"], loose=True)
        q += 1.55


def meeting(p: Place) -> None:
    side = _front(p)
    _board(p, side)
    P, Q, at, look = p.faced(side)
    long = max(1, int((Q - 3.0) // 1.4))
    rows = 2 if P > 4.6 else 1
    q0 = 1.9 + 0.7 + max(0.0, (Q - 3.0 - long * 1.4) / 2)
    seat = p.style["cloth"]
    for k in range(long):
        q = q0 + k * 1.4
        for s in ([-0.71, 0.71] if rows == 2 and P > 5.6 else [-0.36, 0.36] if P > 3.6 else [0.0]):
            p.put("table", *at(P / 2 + s, q), look + 90, p.style["top"])
        wide = 1.06 if rows == 2 and P > 5.6 else 0.71 if P > 3.6 else 0.35
        for s in (-1, 1):
            for d in (-0.35, 0.35):
                p.put("office_chair", *at(P / 2 + s * (wide + 0.42), q + d), look - s * 90, seat, gap=-0.04)
    p.against("cabinet", {"left": "right", "right": "left", "door": "far", "far": "door"}[side], 0.6)
    if p.chance(0.5):
        p.put("plant", p.x1 - 0.3, p.y1 - 0.3)


# ---------------------------------------------------------------- laboratories

def _islands(p: Place, kind: str, start: float, seats: bool = True) -> None:
    """Double benches across the room with room to walk around them."""
    w, d = PIECES[kind].size
    x0, x1 = p.x0 + start, p.x1 - start
    y0, y1 = p.y0 + 1.35, p.y1 - 0.95
    nx, ny = int((x1 - x0 + 1.1) // (d + 1.1)), int((y1 - y0) // w)
    for i in range(max(nx, 0)):
        x = x0 + (x1 - x0) * (i + 0.5) / nx
        for k in range(max(ny, 0)):
            y = (y0 + y1) / 2 + (k - (ny - 1) / 2) * w
            if p.put(kind, x, y, 90) and seats:
                for s in (-1, 1):
                    if p.chance(0.75):
                        p.put("stool", x + s * (d / 2 + 0.22), y + p.turn.uniform(-0.5, 0.5), 90, (0.10, 0.11, 0.12))


def lab(p: Place) -> None:
    n = p.row("lab_bench", "left", 1.2)
    p.row("lab_bench", "right", 1.2)
    for side in ("left", "right"):
        for s in np.arange(2.1, p.deep - 0.8, 1.8):
            if p.chance(0.45):
                x = p.x0 + 0.42 if side == "left" else p.x1 - 0.42
                p.put("computer", x, p.y0 + s, 270 if side == "left" else 90, z=0.90, loose=True)
                p.put("stool", x + (0.75 if side == "left" else -0.75), p.y0 + s, 0, (0.10, 0.11, 0.12))
    if p.wide > 6.2:
        _islands(p, "lab_island", 1.75)
    p.row("instrument", "far", 1.0, gap=0.7, most=3)
    p.row("cabinet", "door", 0.4, most=2)
    if not n:
        p.row("workbench", "far", most=2)


def wetlab(p: Place) -> None:
    p.row("fume_hood", "left", 1.3, gap=0.05, most=max(1, int(p.deep // 3)))
    p.row("lab_bench", "right", 1.3)
    p.against("sink", "far", p.wide / 2)
    if p.wide > 5.6:
        _islands(p, "lab_island", 1.8)
    p.row("gas_bottle", "door", 0.3, most=2, colour=p.pick([(0.05, 0.16, 0.30), (0.30, 0.05, 0.04), (0.12, 0.14, 0.15)]))
    p.row("cabinet", "door", 1.4, most=2)


def cleanlab(p: Place) -> None:
    p.row("instrument", "left", 1.2, gap=0.35)
    p.row("instrument", "right", 1.2, gap=0.35)
    p.row("lab_bench", "far", 0.9, p.wide - 0.9)
    if p.wide > 6.5:
        _islands(p, "lab_island", 2.0, False)


def graduate(p: Place) -> None:
    """Desks back to back, as close as research students sit."""
    top = p.style["top"]
    def place(x, y, look):
        if p.put("desk", x, y, look, top):
            a = np.radians(look)
            p.put("computer", x + 0.08 * np.sin(a), y + 0.08 * np.cos(a), look, z=0.745, loose=True)
            p.put("office_chair", x - 0.62 * np.sin(a), y - 0.62 * np.cos(a), look, p.style["cloth"], loose=True)
    count = int((p.deep - 1.7) // 1.42)
    for k in range(count):
        y = p.y1 - 0.75 - k * 1.42
        place(p.x0 + 0.37, y, 270)
        place(p.x1 - 0.37, y, 90)
        if p.wide > 5.2:
            m = (p.x0 + p.x1) / 2
            place(m - 0.36, y, 90)
            place(m + 0.36, y, 270)
    p.row("bookcase", "door", 0.1, most=3)
    p.against("whiteboard", "door", p.wide / 2, loose=True, scale=(0.4, 1, 1)) if p.chance(0.2) else None


def office(p: Place) -> None:
    x = (p.x0 + p.x1) / 2
    y = p.y1 - min(1.75, p.deep * 0.42)
    look = 180
    if p.put("desk", x, y, look, p.style["top"]):
        p.put("computer", x - 0.25, y, look, z=0.745, loose=True)
        p.put("office_chair", x, y + 0.65, look, p.style["cloth"], loose=True)
        if p.chance(0.7):
            p.put("chair", x - 0.2, y - 0.75, 0, p.style["seat"])
    side = p.pick(["left", "right"])
    p.row("bookcase", side, 1.25, p.deep - 1.4)
    if p.chance(0.5):
        p.row("cabinet", "right" if side == "left" else "left", 1.25, most=2)
    else:
        p.against("whiteboard", "right" if side == "left" else "left", p.deep / 2, loose=True, scale=(0.5, 1, 1))
    if p.deep > 6.2 and p.wide > 3.2:
        p.against("sofa", "right" if side == "left" else "left", 2.3, p.style["cloth"])
    if p.chance(0.4):
        p.put("plant", p.x1 - 0.3, p.y1 - 0.3)


def admin(p: Place) -> None:
    top = p.style["top"]
    start = p.y0 + 1.5
    if p.deep > 5.4 and p.wide > 5.5:
        n = int((p.wide - 1.4) // 2.4)
        for k in range(n):
            p.put("counter", p.x0 + 0.05 + 1.2 + k * 2.4, p.y0 + 2.0, 180, (0.42, 0.30, 0.19))
        start = p.y0 + 3.4
    nx, ny = int((p.wide - 0.6) // 1.9), int((p.y1 - 0.9 - start) // 1.75)
    for i in range(nx):
        for j in range(max(ny, 1 if p.y1 - start > 1.4 else 0)):
            x, y = p.x0 + 0.3 + (p.wide - 0.6) * (i + 0.5) / nx, start + 0.35 + j * 1.75
            if p.put("desk", x, y, 180, top):
                p.put("computer", x - 0.2, y, 180, z=0.745, loose=True)
                p.put("office_chair", x, y + 0.65, 180, p.style["cloth"], loose=True)
    p.row("cabinet", "left", start - p.y0, most=4)
    p.row("cabinet", "door", 0.1, most=6)
    p.put("plant", p.x1 - 0.3, p.y0 + 0.4)


# ---------------------------------------------------------------- places to stay

def lounge(p: Place) -> None:
    cloth = p.style["cloth"]
    nx, ny = max(1, int(p.wide // 3.8)), max(1, int((p.deep - 0.6) // 3.4))
    for i in range(nx):
        for j in range(ny):
            x, y = p.x0 + p.wide * (i + 0.5) / nx, p.y0 + 0.5 + (p.deep - 0.5) * (j + 0.5) / ny
            if (i + j) % 2 and p.wide > 7:
                if p.put("round_table", x, y, 0, p.style["top"]):
                    for k in range(4):
                        a = np.pi / 2 * k
                        p.put("chair", x + 0.82 * np.sin(a), y + 0.82 * np.cos(a), k * 90 + 180, p.style["seat"], gap=-0.05)
            elif p.put("low_table", x, y):
                p.put("sofa", x, y + 1.05, 180, cloth)
                p.put("sofa", x, y - 1.05, 0, cloth) if p.chance(0.5) else p.put("armchair", x - 1.0, y, 90, cloth)
    p.row("vending", "left", 0.2, most=2, colour=(0.45, 0.06, 0.05))
    p.against("television", "right", p.deep / 2)
    p.put("plant", p.x1 - 0.3, p.y1 - 0.3)
    p.put("bins", p.x0 + 0.6, p.y0 + 0.25)


def study(p: Place) -> None:
    nx, ny = int((p.wide + 0.4) // 2.1), int((p.deep - 0.8) // 2.0)
    for i in range(nx):
        for j in range(ny):
            x, y = p.x0 + p.wide * (i + 0.5) / nx, p.y0 + 0.9 + (p.deep - 1.1) * (j + 0.5) / ny
            if p.put("table", x, y, 0, p.style["top"]):
                for sx in (-0.35, 0.35):
                    p.put("chair", x + sx, y + 0.55, 180, p.style["seat"], loose=True)
                    p.put("chair", x + sx, y - 0.55, 0, p.style["seat"], loose=True)
    p.row("bookcase", "door", 0.1, most=2)


def storage(p: Place) -> None:
    kinds = ["cabinet", "lockers", "bookcase"]
    p.row(p.pick(kinds), "left", 0.2)
    p.row(p.pick(kinds), "right", 0.2)
    if p.wide > 4.2:
        p.row("cabinet", "far", 0.6)


def plant(p: Place) -> None:
    p.row("switchboard", "left", 1.3)
    if p.high > 2.9 and p.wide > 4.4:
        p.row("tank", "far", 0.6, gap=0.8, most=2, colour=(0.42, 0.44, 0.45))
    nx, ny = int((p.wide - 1.6) // 2.6), int((p.deep - 2.4) // 2.4)
    for i in range(min(nx, 8)):
        for j in range(min(ny, 8)):
            p.put("pump", p.x0 + 1.0 + (p.wide - 1.4) * (i + 0.5) / nx, p.y0 + 1.4 + (p.deep - 2.4) * (j + 0.5) / ny, 0)


def workshop(p: Place) -> None:
    p.row("workbench", "left", 1.3, gap=0.2)
    p.row("workbench", "far", 1.2, p.wide - 1.2, gap=0.2)
    p.row("cabinet", "right", 1.3, most=5)
    nx, ny = int((p.wide - 2.6) // 2.8), int((p.deep - 3.2) // 2.3)
    for i in range(nx):
        for j in range(ny):
            kind = "lathe" if (i + j) % 2 else "mill"
            p.put(kind, p.x0 + 1.3 + (p.wide - 2.2) * (i + 0.5) / nx, p.y0 + 1.6 + (p.deep - 3.0) * (j + 0.5) / ny, 0)


def dorm(p: Place) -> None:
    """Beds above, desks below, along both walls."""
    pairs = 2 if p.wide < 2.75 else 4
    placed = 0
    for side in ("left", "right"):
        s = p.deep - 0.05
        for _ in range(3):
            if s < 2.1 + 1.0 and placed >= 1 or placed >= pairs + 2:
                break
            if p.against("loft_bed", side, s - 1.03, p.pick(SHEETS)):
                x = p.x0 + 1.35 if side == "left" else p.x1 - 1.35
                p.put("chair", x, p.y0 + s - 1.03 - 0.30, 270 if side == "left" else 90, p.style["seat"], gap=-0.02)
                placed += 1
            s -= 2.12
        if pairs == 2:
            break
    if not placed:
        p.row("bed", "far", 0.1, most=2, colour=p.pick(SHEETS))
        p.row("desk", "left", 1.2, most=1, colour=(1, 1, 1))
    p.fixtures()


def laundry(p: Place) -> None:
    p.row("washer", "left", 0.9, gap=0.06)
    p.row("washer", "right", 0.9, gap=0.06)
    p.against("sink", "far", p.wide / 2)


def shower(p: Place) -> None:
    p.row("shower", "left", 1.25)
    if p.wide > 3.6:
        p.row("shower", "right", 1.25)
    p.row("basin", "far", 1.2, p.wide - 1.2, middle=True)


def toilet(p: Place) -> None:
    men = p.room.label != "女廁"
    n = p.row("cubicle", "left", 1.25)
    if p.wide > 3.7:
        if men:
            p.row("urinal", "right", 1.3, p.deep - 0.1, gap=0.18)
        else:
            p.row("cubicle", "right", 1.25)
        p.row("basin", "far", 1.5, p.wide - 0.6 if men else p.wide - 1.5, middle=True)
    elif n and p.wide > 2.4:
        p.row("basin", "right", 1.3, most=2)
    else:
        p.row("basin", "far", 0.1, most=2)
        if not n:
            p.against("toilet", "far", p.wide - 0.35)
    if not any(t[0][0] == "basin" for t in p.items):
        p.row("basin", "door", 0.05, most=2)


def guest(p: Place) -> None:
    side, other = ("left", "right") if p.chance(0.5) else ("right", "left")
    p.against("double_bed", side, p.deep - 1.5, p.pick(SHEETS))
    p.against("bedside", side, p.deep - 2.6)
    p.against("television", other, p.deep - 1.5)
    p.against("wardrobe", other, 1.9)
    p.put("armchair", (p.x0 + p.x1) / 2 + (0.6 if side == "left" else -0.6), p.y1 - 0.5, 180, p.style["cloth"])
    p.fixtures()


def club(p: Place) -> None:
    p.row("cabinet", "left", 1.2, most=3)
    p.row("bookcase", "right", 1.2, most=2)
    x, y = (p.x0 + p.x1) / 2, p.y0 + p.deep * 0.55
    if p.put("table", x, y, 0, p.style["top"]):
        for sx in (-0.35, 0.35):
            for s in (-1, 1):
                p.put("chair", x + sx, y + s * 0.6, 90 + 90 * s, p.style["seat"], gap=-0.05)
    p.against("sofa", "far", p.wide / 2, p.style["cloth"])
    p.against("notice_board", "right", p.deep / 2, loose=True)


def music(p: Place) -> None:
    if p.wide > 4.2 and p.deep > 4:
        p.put("grand_piano", p.x0 + p.wide / 2, p.y1 - 1.8, 180)
        p.put("stool", p.x0 + p.wide / 2, p.y1 - 2.9, 0, (0.03, 0.03, 0.03))
    else:
        p.against("piano", p.pick(["left", "right"]), p.deep * 0.6)
    p.put("chair", p.x1 - 0.4, p.y1 - 0.4, 225, p.style["seat"])


def art(p: Place) -> None:
    n = max(3, min(14, int(p.wide * p.deep / 6)))
    c, r = np.array([(p.x0 + p.x1) / 2, (p.y0 + p.y1) / 2 + 0.3]), np.array([p.wide / 2 - 1.3, p.deep / 2 - 1.4])
    p.put("plinth", *c, 0, (0.55, 0.53, 0.48))
    for k in range(n):
        a = 2 * np.pi * k / n
        d = np.array([np.sin(a), np.cos(a)])
        q = c + d * r
        if min(r) > 0.6 and p.put("easel", *q, round(np.degrees(np.arctan2(*d)) / 90) * 90):
            p.put("stool", *(q + d * 0.62), 0, (0.30, 0.19, 0.11))
    p.row("cabinet", "left", 1.2, most=3)
    p.against("sink", "far", 0.8)


def exhibition(p: Place) -> None:
    for side in ("left", "far", "right"):
        long = p.edge(side)
        for k in range(int((long - 1.0) // 2.6)):
            s = 0.5 + (long - 1.0) * (k + 0.5) / int((long - 1.0) // 2.6)
            blocked = any(side == "far" and abs(a[1] - p.y1) < 0.4 or side == "left" and abs(a[0] - p.x0) < 0.4 or side == "right" and abs(a[0] - p.x1) < 0.4 for a, b in p.lit)
            if not blocked:
                p.against("picture", side, s, p.pick(PAINTS), loose=True)
    nx, ny = max(1, int((p.wide - 2.4) // 3.4)), max(1, int((p.deep - 2.6) // 3.4))
    for i in range(nx):
        for j in range(ny):
            x, y = p.x0 + 1.2 + (p.wide - 2.4) * (i + 0.5) / nx, p.y0 + 1.5 + (p.deep - 2.7) * (j + 0.5) / ny
            p.put("bench", x, y) if (i + j) % 3 == 2 else p.put("plinth", x, y, 0, p.pick(PAINTS))


def clinic(p: Place) -> None:
    p.against("bed", "left", p.deep - 0.6, (0.45, 0.50, 0.52))
    x, y = p.x1 - 0.9, p.y0 + p.deep * 0.5
    if p.put("desk", x, y, 90, p.style["top"]):
        p.put("computer", x + 0.05, y, 90, z=0.745, loose=True)
        p.put("office_chair", x - 0.62, y, 90, p.style["cloth"], loose=True)
    p.row("cabinet", "far", p.wide - 1.0, most=1)


# ---------------------------------------------------------------- eating, buying, reading

def shop(p: Place) -> None:
    p.row("cooler", "far", 0.3, p.wide - 0.3)
    p.row("cashier", "left", 1.0, most=2, colour=(0.08, 0.27, 0.16))
    nx, ny = int((p.wide - 3.6) // 1.95), int((p.deep - 3.6) // 1.0)
    for i in range(nx):
        for j in range(ny):
            p.put("gondola", p.x0 + 3.0 + (p.wide - 3.8) * (i + 0.5) / nx, p.y0 + 1.9 + j * 1.0 + 0.5, 90)
    p.against("vending", "right", 1.2, (0.05, 0.14, 0.33))


def cafe(p: Place) -> None:
    p.row("counter", "left", 1.6, most=2, colour=(0.20, 0.12, 0.07), off=1.0)
    p.row("cooler", "left", 1.4, most=1)
    nx, ny = int((p.wide - 3.0) // 2.4), int((p.deep - 1.2) // 2.3)
    for i in range(nx):
        for j in range(ny):
            x, y = p.x0 + 2.9 + (p.wide - 3.2) * (i + 0.5) / nx, p.y0 + 1.0 + (p.deep - 1.2) * (j + 0.5) / ny
            if p.put("round_table", x, y, 0, p.style["top"], scale=(0.75, 0.75, 1)):
                for k in range(3):
                    a = 2 * np.pi * k / 4 + (np.pi / 2 if (i + j) % 2 else 0)
                    p.put("chair", x + 0.68 * np.sin(a), y + 0.68 * np.cos(a), np.degrees(a) + 180, p.style["seat"], gap=-0.06)
    p.put("plant", p.x1 - 0.3, p.y1 - 0.3)


def canteen(p: Place) -> None:
    long = "left" if p.deep > p.wide else "far"
    stalls = p.row("food_counter", long, 1.0, p.edge(long) - 1.0, gap=0.5, colour=(0.44, 0.10, 0.05), off=1.1)
    x0, y1 = (p.x0 + 4.2, p.y1 - 0.8) if long == "left" and stalls else (p.x0 + 0.6, p.y1 - (4.2 if stalls else 0.8))
    x1, y0 = p.x1 - 0.6, p.y0 + 1.6
    nx, ny = int((x1 - x0) // 2.2), int((y1 - y0) // 2.15)
    top = p.style["top"]
    for i in range(nx):
        for j in range(ny):
            p.put("canteen_table", x0 + (x1 - x0) * (i + 0.5) / nx, y0 + (y1 - y0) * (j + 0.5) / ny, 0, top)
    p.put("bins", p.x1 - 0.7, p.y0 + 0.4)
    p.row("vending", "door", 0.3, most=2, colour=(0.05, 0.14, 0.33))


def kitchen(p: Place) -> None:
    p.row("range", "far", 0.3, p.wide - 0.3)
    p.row("sink", "left", 1.2, most=3)
    p.row("fridge", "right", 1.2, most=3)
    n = int((p.wide - 2.6) // 2.0)
    for k in range(n):
        p.put("workbench", p.x0 + 1.3 + (p.wide - 2.6) * (k + 0.5) / n, p.y0 + p.deep * 0.5, 0)


def _stacks(p: Place, x0: float, y0: float, x1: float, y1: float) -> None:
    """Shelves in rows across the light."""
    flat = (x1 - x0) >= (y1 - y0)
    long, across = (x1 - x0, y1 - y0) if flat else (y1 - y0, x1 - x0)
    rows, bays = int((long - 0.5) // 1.55), int((across - 1.6) // 0.95)
    for r in range(rows):
        s = 0.5 + (long - 0.5) * (r + 0.5) / rows - 0.25
        for b in range(bays):
            t = (across - bays * 0.95) / 2 + 0.95 * (b + 0.5)
            if bays > 13 and b in (bays // 2, bays // 2 + 1):  # a way through long rows
                continue
            p.put("stack", x0 + s if flat else x0 + t, y0 + t if flat else y0 + s, 90 if flat else 0)


def _tables(p: Place, x0: float, y0: float, x1: float, y1: float, kind: int = 0) -> None:
    nx, ny = int((x1 - x0) // 3.4), int((y1 - y0) // 2.5)
    for i in range(nx):
        for j in range(ny):
            x, y = x0 + (x1 - x0) * (i + 0.5) / nx, y0 + (y1 - y0) * (j + 0.5) / ny
            if kind == 1 and (i + 2 * j) % 3 == 0:
                if p.put("round_table", x, y, 0, p.style["top"]):
                    for k in range(4):
                        a = np.pi / 2 * k
                        p.put("chair", x + 0.82 * np.sin(a), y + 0.82 * np.cos(a), k * 90 + 180, p.style["seat"], gap=-0.05)
                continue
            if kind == 1 and (i + 2 * j) % 3 == 1:
                if p.put("low_table", x, y):
                    p.put("sofa", x, y + 1.0, 180, p.style["cloth"])
                    p.put("armchair", x - 1.0, y, 90, p.style["cloth"])
                continue
            for s in (-0.7, 0.7):
                if p.put("table", x + s, y, 0, (0.42, 0.31, 0.20)):
                    for t in (-0.35, 0.35):
                        p.put("chair", x + s + t, y + 0.55, 180, p.style["seat"], loose=True)
                        p.put("chair", x + s + t, y - 0.55, 0, p.style["seat"], loose=True)
                    if kind == 2 and s < 0:
                        p.put("computer", x + s, y, 0, z=0.745, loose=True)


def stacks(p: Place) -> None:
    """Books in the middle, tables by the windows."""
    t = 3.6 if min(p.wide, p.deep) > 11 else 0.4
    _stacks(p, p.x0 + 0.8, p.y0 + 1.6, p.x1 - 0.8, p.y1 - t)
    if t > 1:
        _tables(p, p.x0 + 0.6, p.y1 - 3.0, p.x1 - 0.6, p.y1 - 0.3)


def reading(p: Place) -> None:
    middle = p.y0 + 1.4 + (p.deep - 1.4) * 0.45
    if p.deep > 12:
        _stacks(p, p.x0 + 0.8, p.y0 + 1.6, p.x1 - 0.8, middle)
        _tables(p, p.x0 + 0.6, middle + 0.8, p.x1 - 0.6, p.y1 - 0.4)
    else:
        _tables(p, p.x0 + 0.6, p.y0 + 1.5, p.x1 - 0.6, p.y1 - 0.4)


def commons(p: Place) -> None:
    _tables(p, p.x0 + 0.6, p.y0 + 1.5, p.x1 - 0.6, p.y1 - 0.4, 1)
    for x in (p.x0 + 0.35, p.x1 - 0.35):
        p.put("plant", x, p.y1 - 0.35)


def periodicals(p: Place) -> None:
    n = p.row("magazines", "left", 1.2, gap=0.0)
    p.row("magazines", "right", 1.2)
    _tables(p, p.x0 + (1.6 if n else 0.6), p.y0 + 1.5, p.x1 - 1.6, p.y1 - 0.4, 1)


def library_desk(p: Place) -> None:
    n = min(4, max(1, int(p.wide // 4)))
    for k in range(n):
        p.put("counter", (p.x0 + p.x1) / 2 + (k - (n - 1) / 2) * 2.4, p.y0 + min(5.0, p.deep * 0.5), 180, (0.34, 0.21, 0.12))
        p.put("office_chair", (p.x0 + p.x1) / 2 + (k - (n - 1) / 2) * 2.4, p.y0 + min(5.0, p.deep * 0.5) + 0.8, 180, p.style["cloth"])
    if p.deep > 9:
        _tables(p, p.x0 + 0.6, p.y0 + 7.0, p.x1 - 0.6, p.y1 - 0.4, 1)
    p.row("bookcase", "left", 1.2, most=8)


# ---------------------------------------------------------------- sports and halls

def _lines(p: Place, x: float, y: float, w: float, d: float, colour, extra=()) -> None:
    """Painted lines of a court: its outline and more pieces (x0, y0, x1, y1) from its middle."""
    t = 0.05
    for x0, y0, x1, y1 in ((-w / 2, -d / 2, w / 2, -d / 2 + t), (-w / 2, d / 2 - t, w / 2, d / 2), (-w / 2, -d / 2, -w / 2 + t, d / 2), (w / 2 - t, -d / 2, w / 2, d / 2), *extra):
        p.storey.marks.append(([p.o + p.u * (x + a) + p.n * (y + b) for a, b in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))], colour))


def _circle(p: Place, x: float, y: float, r: float, colour, start: float = 0.0, end: float = 360.0) -> None:
    a = np.radians(np.linspace(start, end, 33))
    for s, t in zip(a[:-1], a[1:]):
        q = [(x + k * np.cos(v), y + k * np.sin(v)) for v, k in ((s, r), (t, r), (t, r - 0.05), (s, r - 0.05))]
        p.storey.marks.append(([p.o + p.u * a_ + p.n * b_ for a_, b_ in q], colour))


def court(p: Place) -> None:
    """Basketball along the longer side; what is left holds a second court or badminton."""
    white = (0.62, 0.62, 0.60)
    flat = p.wide >= p.deep
    long, across = max(p.wide, p.deep), min(p.wide, p.deep)
    full = min(28.0, long - 3.0), min(15.0, across - 2.4)
    count = max(1, int((across - 1.0) // 18.5)) if long > 24 else 1
    for k in range(count):
        t = (p.y0 if flat else p.x0) + across * (k + 0.5) / count
        c = ((p.x0 + p.x1) / 2, t) if flat else (t, (p.y0 + p.y1) / 2)
        w, d = full if flat else full[::-1]
        middle = (-0.025, -d / 2, 0.025, d / 2) if flat else (-w / 2, -0.025, w / 2, 0.025)
        _lines(p, *c, w, d, white, [middle])
        _circle(p, *c, 1.8, white)
        for s in (-1, 1):
            e = np.array(c) + (np.array([s * full[0] / 2, 0]) if flat else np.array([0, s * full[0] / 2]))
            inward = np.array([-s, 0]) if flat else np.array([0, -s])
            look = round(np.degrees(np.arctan2(*inward)))
            spot = e + inward * 0.55
            p.put("hoop", *spot, look, loose=True)
            q = e + inward * 2.9
            _lines(p, *q, *((5.8, 4.9) if flat else (4.9, 5.8)), white)
            _circle(p, *(e + inward * 5.8), 1.8, white)
    rest = (across - full[1]) / 2 if count == 1 else 0
    if rest > 2.8:
        p.row("bleacher", "far" if flat else "right", 1.0, gap=0.0, colour=p.style["seat"])


def badminton(p: Place) -> None:
    _nets(p, "badminton_net", 6.1, 13.4, 2.2, 2.4)


def _nets(p: Place, net: str, w: float, d: float, gx: float, gy: float) -> None:
    white = (0.62, 0.62, 0.60)
    turned = (p.wide // (w + gx)) * (p.deep // (d + gy)) < (p.wide // (d + gy)) * (p.deep // (w + gx))
    a, b = (d + gy, w + gx) if turned else (w + gx, d + gy)
    nx, ny = int(p.wide // a), int(p.deep // b)
    for i in range(nx):
        for j in range(ny):
            x, y = p.x0 + p.wide * (i + 0.5) / nx, p.y0 + p.deep * (j + 0.5) / ny
            if p.put(net, x, y, 90 if turned else 0):
                if net == "badminton_net":
                    lines = [(-w / 2, 1.98, w / 2, 2.02), (-w / 2, -2.02, w / 2, -1.98), (-0.02, 2.0, 0.02, d / 2), (-0.02, -d / 2, 0.02, -2.0), (-w / 2 + 0.46, -d / 2, -w / 2 + 0.50, d / 2), (w / 2 - 0.50, -d / 2, w / 2 - 0.46, d / 2)]
                else:
                    lines = [(-w / 2, 2.97, w / 2, 3.03), (-w / 2, -3.03, w / 2, -2.97)]
                if turned:
                    lines = [(q[1], q[0], q[3], q[2]) for q in lines]
                _lines(p, x, y, *((d, w) if turned else (w, d)), white, lines)


def tabletennis(p: Place) -> None:
    turned = (p.wide // 3.4) * (p.deep // 6.2) < (p.wide // 6.2) * (p.deep // 3.4)
    a, b = (6.2, 3.4) if turned else (3.4, 6.2)
    nx, ny = max(1, int(p.wide // a)), max(1, int(p.deep // b))
    for i in range(nx):
        for j in range(ny):
            p.put("ping_pong", p.x0 + p.wide * (i + 0.5) / nx, p.y0 + p.deep * (j + 0.5) / ny, 90 if turned else 0)
    p.row("bench", "left", 1.3, gap=1.0)


def tennis(p: Place) -> None:
    _nets(p, "volleyball_net", 9.0, 18.0, 2.0, 2.0)


def pool(p: Place) -> None:
    p.row("bench", "left", 1.6, gap=1.5)
    p.row("bench", "right", 1.6, gap=1.5)


def fitness(p: Place) -> None:
    p.row("treadmill", "far", 0.4, p.wide - 0.4, gap=0.35)
    p.row("dumbbells", "left", 1.3, gap=0.4, most=3)
    nx, ny = int((p.wide - 2.0) // 2.3), int((p.deep - 4.2) // 2.3)
    for i in range(nx):
        for j in range(ny):
            p.put("weights" if (i + j) % 2 else "bike", p.x0 + 1.2 + (p.wide - 1.8) * (i + 0.5) / nx, p.y0 + 1.4 + (p.deep - 4.0) * (j + 0.5) / ny, 0)


def dance(p: Place) -> None:
    for side in ("left", "right"):
        long = p.edge(side)
        if not any(abs((a[0] + b[0]) / 2 - (p.x0 if side == "left" else p.x1)) < 0.5 for a, b in p.lit):
            q = [(p.x0 + 0.03 if side == "left" else p.x1 - 0.03, p.y0 + s) for s in (0.4, long - 0.4)]
            q = q if side == "right" else q[::-1]
            p.storey.panes.append(([p.o + p.u * a + p.n * b for a, b in q], 0.25, 2.15))
            break
    p.row("bench", "far", 0.4, most=2, gap=0.6)


def changing(p: Place) -> None:
    p.row("lockers", "left", 1.2)
    p.row("lockers", "right", 1.2)
    p.row("shower", "far", 0.6, p.wide - 0.6, middle=True)
    p.put("bench", (p.x0 + p.x1) / 2, p.y0 + p.deep * 0.45, 90)


def seats(p: Place, side: str, start: float, end: float | None = None, colour=None) -> None:
    """Rows of folding seats that look at a wall, with aisles along the sides and through the middle."""
    P, Q, at, look = p.faced(side)
    colour = colour or p.style["seat"]
    blocks = 1 if P < 9 else 2 if P < 17 else 3
    aisle = 1.25
    n = int((P - aisle * (blocks + 1)) / blocks / 0.54)
    end = Q - 1.0 if end is None else end
    q = start
    while q < end - 0.2:
        for b in range(blocks):
            left = aisle + b * (n * 0.54 + aisle) + (P - aisle * (blocks + 1) - blocks * n * 0.54) / 2
            for k in range(n):
                p.put("hall_seat", *at(left + 0.27 + k * 0.54, q), look, colour)
        q += 0.98


def block(p: Place, at, low, high, colour, material: str, solid: bool = True, sides: str = "xXyYZ") -> None:
    """A piece of the house itself in the coordinates of faced(): p along the wall, q away from it, z."""
    o, a, b = (np.asarray(at(*c)) for c in ((0, 0), (1, 0), (0, 1)))
    out = lambda d: p.u * d[0] + p.n * d[1]
    frame = (p.o + out(o), out(a - o), out(b - o))
    p.storey.sheet.box(low, high, colour, material, frame=frame, sides=sides, solid=solid)


def _stage(p: Place, at, wide: float, deep: float, high: float = 0.9) -> None:
    """A stage with steps at both ends and curtains beside it."""
    block(p, at, (0.0, 0.0, 0.0), (wide, deep, high), (0.30, 0.18, 0.09), "wood")
    for left in (0.35, wide - 1.55):
        for k in range(5):
            block(p, at, (left, deep, 0.0), (left + 1.2, deep + 0.28 * (5 - k), high * (k + 1) / 6), (0.30, 0.18, 0.09), "wood", solid=False)
        o = [p.o + p.u * x + p.n * y for x, y in (at(left, deep + 1.5), at(left + 1.2, deep + 1.5), at(left + 1.2, deep), at(left, deep))]
        ramp = [(*q, z) for q, z in zip(o, (0.0, 0.0, high, high))]
        up = np.cross(np.subtract(ramp[1], ramp[0]), np.subtract(ramp[2], ramp[0]))[2] > 0
        p.storey.sheet.block(ramp if up else ramp[::-1])
    top = p.high - 0.15
    cloth = (0.23, 0.022, 0.028)
    for k in range(int(wide * 0.16 / 0.22)):  # folds
        for x in (0.05 + 0.22 * k, wide - 0.05 - 0.22 * (k + 1)):
            block(p, at, (x, deep * 0.72 + 0.05 * (k % 2), high), (x + 0.22, deep * 0.72 + 0.14 + 0.05 * (k % 2), top), cloth, "carpet", solid=False, sides="xXyY")
    block(p, at, (0.0, deep * 0.72 + 0.16, top - 0.9), (wide, deep * 0.72 + 0.24, top), cloth, "carpet", solid=False)


def theatre(p: Place) -> None:
    """A stage at the end away from the door, rows of seats before it."""
    side = max(("left", "right", "far"), key=lambda s: (p.wide if s != "far" else p.deep) + (3 if s == "far" else 0))
    P, Q, at, look = p.faced(side)
    deep = min(7.0, Q * 0.28)
    _stage(p, at, P, deep)
    p.put("canvas", *at(P / 2, 0.4), look + 180, scale=(2.2, 1, 1.6), z=0.0, loose=True)
    p.put("grand_piano", *at(P * 0.2, deep * 0.5), look + 180, z=0.9, loose=True)
    p.put("lectern", *at(P * 0.82, deep * 0.7), look + 180, z=0.9, loose=True)
    p.doors.append((np.array(at(P / 2, Q - 0.6)), (0, 0, 0, 0)))
    x0, y0 = at(0, 0)
    x1, y1 = at(P, deep + 1.4)
    p.items.append(((), (min(x0, x1), min(y0, y1), max(x0, x1), max(y0, y1)), 0.0))  # nothing else on the stage
    seats(p, side, deep + 2.4)
    p.doors.pop()


def auditorium(p: Place) -> None:
    side = _front(p)
    P, Q, at, look = p.faced(side)
    p.put("canvas", *at(P / 2, 0.16), look + 180, scale=(1.7, 1, 1.15), loose=True)
    p.put("lectern", *at(1.2, 1.4), look + 180)
    seats(p, side, 3.4)


def hallroom(p: Place) -> None:
    """Large apparatus in a hall."""
    p.row("switchboard", "left", 1.5, most=6)
    p.row("workbench", "right", 1.5, gap=0.3)
    nx, ny = int((p.wide - 4.0) // 4.2), int((p.deep - 4.0) // 4.2)
    for i in range(nx):
        for j in range(ny):
            kind = ("tank", "instrument", "pump", "mill", "rack")[(i * 2 + j * 3) % 5]
            p.put(kind, p.x0 + 2.0 + (p.wide - 4.0) * (i + 0.5) / nx, p.y0 + 2.4 + (p.deep - 4.0) * (j + 0.5) / ny, 0, (0.40, 0.42, 0.43))


def parking(p: Place) -> None:
    rows = max(1, int((p.deep - 1.4) // 4.2))
    for r in range(rows):
        for s in (-1, 1):
            y = p.y0 + 1.6 + (p.deep - 1.8) * (r + 0.5) / rows + s * 1.0
            for x in np.arange(p.x0 + 0.7, p.x1 - 0.6, 0.86):
                if p.chance(0.62):
                    p.put("scooter", x, y, 0 if s < 0 else 180, p.pick([(0.45, 0.45, 0.44), (0.05, 0.05, 0.055), (0.30, 0.05, 0.04), (0.06, 0.12, 0.28), (0.40, 0.30, 0.06), (0.16, 0.30, 0.32)]))


# ---------------------------------------------------------------- homes and small houses

def living(p: Place) -> None:
    side, other = ("left", "right") if p.chance(0.5) else ("right", "left")
    s = min(p.deep - 1.05, p.deep * 0.62)
    p.against("sofa", side, s, p.style["cloth"])
    x = p.x0 + 1.55 if side == "left" else p.x1 - 1.55
    if p.wide > 3.4:
        p.put("low_table", x, p.y0 + s)
    p.against("television", other, s)
    p.put("plant", p.x1 - 0.3, p.y1 - 0.3)
    p.row("bookcase", "door", 0.1, most=1)
    p.fixtures()


def bedroom(p: Place) -> None:
    big = p.wide > 2.9
    p.against("double_bed" if big else "bed", "far", p.wide * 0.5 if big else 0.6, p.pick(SHEETS))
    p.against("bedside", "far", p.wide * 0.5 + 1.1 if big else 1.4)
    p.row("wardrobe", p.pick(["left", "right"]), 0.9, most=1)
    p.fixtures()


def dining(p: Place) -> None:
    p.against("kitchen_unit", "far", 1.15) or p.against("kitchen_unit", "left", p.deep - 1.15)
    p.against("fridge", "far", p.wide - 0.35)
    x, y = (p.x0 + p.x1) / 2, p.y0 + p.deep * 0.45
    if p.put("dining_table", x, y):
        for sx in (-0.3, 0.3):
            for s in (-1, 1):
                p.put("chair", x + sx, y + s * 0.62, 90 + 90 * s, (0.30, 0.19, 0.11), gap=-0.06)


def bath(p: Place) -> None:
    p.against("toilet", "far", 0.3)
    p.against("small_basin", "far", 0.95)
    p.against("bathtub", "right", p.deep - 0.85) if p.wide > 2.2 and p.deep > 2.6 else p.against("shower", "far", p.wide - 0.52)


def booth(p: Place) -> None:
    p.row("range", "far", 0.2, most=2)
    p.row("food_counter", "door", 1.4, most=3, gap=0.1, colour=(0.44, 0.10, 0.05), off=0.6)
    p.against("fridge", "left", p.deep - 0.4)
    nx, ny = int(p.wide // 2.4), int((p.deep - 4.5) // 2.2)
    for i in range(nx):
        for j in range(ny):
            p.put("canteen_table", p.x0 + p.wide * (i + 0.5) / nx, p.y0 + 3.2 + (p.deep - 4.3) * (j + 0.5) / ny, 0, p.style["top"])


def guard(p: Place) -> None:
    x, y = (p.x0 + p.x1) / 2, p.y1 - 0.45
    if p.put("desk", x, y, 0, p.style["top"]):
        p.put("computer", x, y + 0.05, 0, z=0.745, loose=True)
        p.put("office_chair", x, y - 0.62, 0, p.style["cloth"], loose=True)
    p.row("lockers", "left", 0.9, most=3)
    p.row("fountain", "right", 0.9, most=1)


def lobby(p: Place) -> None:
    lounge(p)


# ---------------------------------------------------------------- corridors

def corridor(p: Place) -> None:
    """What stands along the walls of a corridor, well apart: water, a hydrant, notices, benches and plants."""
    level, inner = p.storey.level, p.inner
    turn, last = p.turn, {}
    edges = []
    for ring in (inner.exterior, *inner.interiors):
        c = np.asarray(ring.coords)[:, :2]
        for a, b in zip(c[:-1], c[1:]):
            long = float(np.hypot(*(b - a)))
            if long > 2.0:
                edges.append((a, b, long))
    shape = prep(inner.buffer(0.012, join_style="mitre"))
    every = {"extinguisher": 26.0, "fountain": 55.0, "notice_board": 13.0, "bench": 22.0, "bins": 34.0, "plant": 18.0}
    narrow = level.lines and min(line.width for line in level.lines) < 1.7
    order = ["extinguisher", "fountain", "notice_board", "bench", "bins", "plant"] if not narrow else []
    placed: list[np.ndarray] = []
    lit = p.storey.lit[p.storey.level.rooms.index(p.room)]
    for kind in order:
        size = PIECES[kind].size
        for a, b, long in edges:
            u = (b - a) / long
            n = np.array([-u[1], u[0]])
            windowed = any(abs(np.cross(u, np.asarray(q[0]) - a)) < 0.1 and abs(np.cross(u, np.asarray(q[1]) - a)) < 0.1 for q in lit)
            if windowed and kind in ("extinguisher", "fountain", "notice_board"):
                continue
            for s in np.arange(size[0] / 2 + 0.35, long - size[0] / 2 - 0.3, 0.9):
                c = a + u * s + n * (size[1] / 2 + 0.012)
                if any(np.hypot(*(c - q)) < every[kind] for q in last.get(kind, ())) or any(np.hypot(*(c - q)) < 1.35 for q in placed):
                    continue
                if any(np.hypot(*(c - w.place)) < w.width / 2 + size[0] / 2 + 0.75 for w in level.ways):
                    continue
                # Two metres of free width must remain before it.
                front = [c - u * size[0] / 2 - n * size[1] / 2, c + u * size[0] / 2 - n * size[1] / 2]
                room = 1.25 if kind != "notice_board" and kind != "extinguisher" else 1.0
                if not shape.contains(Polygon([*front, front[1] + n * (size[1] + room), front[0] + n * (size[1] + room)])):
                    continue
                x, y = p._point(c)
                p.items.append(((kind, *map(float, c), 0.0, float(np.arctan2(n[1], n[0]) - np.pi / 2), 1, 1, 1, 1, 1, 1), None, 0.0))
                p.storey.stand.append((c, u, n, size[0] / 2, size[1] / 2, PIECES[kind].tall))
                last.setdefault(kind, []).append(c)
                placed.append(c)
    # Before a lift stands its door.
    for room in level.rooms:
        if room.group != "lift":
            continue
        s = room.shaft
        c = s.origin + s.across * s.width / 2
        n = -s.along
        if shape.contains(Point(c + n * 0.4)):
            p.items.append((("lift_door", *map(float, c + n * 0.09), 0.0, float(np.arctan2(n[1], n[0]) - np.pi / 2), 1, 1, 1, 1, 1, 1), None, 0.0))


ALIAS = {"study": study, "seminar": meeting, "meeting": meeting, "lobby": lobby, "atrium": lobby, "store": storage, "stairs": None, "lift": None}


def furnish(storey, turn: np.random.Generator, style: dict) -> list[tuple]:
    """All pieces of a storey as (kind, x, y, z, turn, scale x3, colour x3, distance to daylight). Notes in storey.stand what blocks the way."""
    result = []
    for i, room in enumerate(storey.level.rooms):
        if storey.inner[i].is_empty or room.kind in ("stairs", "lift"):
            continue
        make = ALIAS.get(room.kind, globals().get(room.kind))
        if make is None:
            continue
        place = Place(storey, i, turn, style)
        make(place)
        if room.kind != "corridor":
            place.connect()
        day = storey._daylight(storey.lit[i])
        for item, ring, tall in place.items:
            if not item:
                continue
            result.append((*item, float(day(np.array([item[1:3]]))[0])))
            if tall > 0.3 and ring is not None:
                c = place.o + place.u * (ring[0] + ring[2]) / 2 + place.n * (ring[1] + ring[3]) / 2
                storey.stand.append((c, place.u, place.n, (ring[2] - ring[0]) / 2, (ring[3] - ring[1]) / 2, tall))
    return result


def style_of(house, turn: np.random.Generator) -> dict:
    """One set of colours for a house, so that its rooms belong together."""
    pick = lambda options: options[int(turn.integers(len(options)))]
    return {"seat": pick(SEATS), "cloth": pick(CLOTH), "top": pick(TOPS), "black": bool(turn.random() < 0.4), "single": bool(turn.random() < 0.55)}
