"""Put furniture into the rooms of a storey, each kind of room in the way it is used.

A room is seen from its door: x runs along the wall with the door, y into the room. What does not fit, or would stand
in front of a door, is left out, and the doors of a room always stay connected.
"""

from __future__ import annotations

from importlib import import_module
from pathlib import Path

import numpy as np
from scipy.ndimage import label
from shapely import contains_xy
from shapely.affinity import affine_transform
from shapely.geometry import Point, Polygon, box
from shapely.geometry.polygon import orient
from shapely.prepared import prep

from . import machines, programme, prints, props, themes  # noqa: F401  machines and props add their pieces
from .fittings import SHADES, fit
from .pieces import NOTICES, PIECES
from .house import whole
from .plan import fill

SEATS = [(0.045, 0.12, 0.26), (0.05, 0.19, 0.13), (0.33, 0.12, 0.05), (0.12, 0.13, 0.14), (0.30, 0.045, 0.05), (0.42, 0.29, 0.06)]
CLOTH = [(0.16, 0.18, 0.21), (0.28, 0.22, 0.16), (0.09, 0.15, 0.20), (0.25, 0.08, 0.07), (0.11, 0.17, 0.12), (0.36, 0.32, 0.26)]
TOPS = [(0.50, 0.49, 0.46), (0.42, 0.31, 0.20), (0.36, 0.37, 0.38), (0.30, 0.19, 0.11)]
SHEETS = [(0.10, 0.16, 0.28), (0.30, 0.12, 0.13), (0.14, 0.24, 0.18), (0.42, 0.36, 0.22), (0.26, 0.26, 0.30), (0.36, 0.22, 0.28)]
PAINTS = [(0.45, 0.10, 0.06), (0.06, 0.20, 0.38), (0.48, 0.35, 0.08), (0.10, 0.28, 0.18), (0.30, 0.14, 0.32), (0.10, 0.10, 0.11)]
USUAL = {"tablet_chair": (0.72, 0.60, 0.42), "school_desk": (0.62, 0.46, 0.29), "slat_chair": (0.55, 0.37, 0.21)}  # of pieces that no style colours
VARIANTS = {"bookcase": ("bookcase", "bookcase_b", "bookcase_c"), "stack": ("stack", "stack_b", "stack_c"), "magazines": ("magazines", "magazines_b"), "low_shelf": ("low_shelf", "low_shelf_b"), "loft_bed": ("loft_bed", "loft_bed", "loft_bed_b"),
            "cabinet": ("cabinet", "cabinet_b", "cabinet_c"), "lockers": ("lockers", "lockers", "lockers_b"), "store_shelf": ("store_shelf", "store_shelf_b", "store_shelf_c"), "fridge": ("fridge", "fridge_b"), "lab_bench": ("lab_bench", "lab_bench_b")}
BACKED = {"rack", "switchboard", "instrument", "deep_freezer", "incubator", "fish_shelf", "growth_shelf", "gondola", "television", "rolling_board", "bookcase"}  # these want a wall behind them
LONG = {"graduate", "lab", "wetlab", "cleanlab", "office", "storage", "dorm", "club", "music", "lounge", "workshop", "kitchen", "study", "fitness", "art", "laundry", "shop", "plant", "shower", "changing"}  # rooms that are used along their longer side
PLATES = [(0.04, 0.10, 0.24), (0.05, 0.20, 0.13), (0.10, 0.10, 0.11), (0.22, 0.09, 0.05), (0.06, 0.17, 0.20)]
BOARDS = [(0.72, 0.60, 0.42), (0.68, 0.66, 0.58), (0.62, 0.46, 0.29), (0.52, 0.56, 0.52)]  # writing boards of chairs
DESKS = [(0.62, 0.46, 0.29), (0.10, 0.19, 0.13), (0.55, 0.55, 0.52), (0.72, 0.60, 0.42)]
SLATS = [(0.55, 0.37, 0.21), (0.12, 0.26, 0.17), (0.55, 0.37, 0.21)]
LOOK = {"far": 0, "right": 90, "door": 180, "left": 270}  # directions in a room, clockwise from into the room


class Place:
    """One room and what stands in it."""

    def __init__(self, storey, i: int, turn: np.random.Generator, style: dict, part=None, several: bool = False):
        self.storey, self.room, self.inner, self.high = storey, storey.level.rooms[i], storey.inner[i] if part is None else part, storey.high[i]
        self.turn, self.style = turn, style
        self.items: list[tuple] = []
        self.hung, self.above = None, []  # what walls and ceiling still have room for
        self.things = ()  # what lies on tables here and not elsewhere
        self.part = part is not None
        self.near: dict[tuple, list] = {}  # what stands in every square of two metres
        room = self.room
        u = np.asarray(room.beside[1], float) if room.beside is not None else np.array([1.0, 0.0])
        ways = [w for w in storey.level.ways if i in w.rooms]
        if room.beside is None and ways:  # look from the door
            u = np.asarray(ways[0].along, float)
        n = np.array([-u[1], u[0]])
        if ways and (np.array(self.inner.representative_point().coords[0]) - ways[0].place) @ n < 0:
            u, n = -u, -n
        self.o = np.array(self.inner.centroid.coords[0])
        if room.kind in LONG and room.group == "room" and ways:
            c = np.asarray(self.inner.exterior.coords)[:, :2]
            w, d = np.ptp(c @ u), np.ptp(c @ n)
            if w > 7 and w > 1.5 * d:
                n = u if (ways[0].place - self.o) @ u < 0 else -u
                u = np.array([n[1], -n[0]])
        self.u, self.n = u, n
        self.last: dict[str, int] = {}  # which variant of a piece stood here last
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
        spaces = fill(self.shape, 14.0, 2.6, 9, merge=0.3, full=0.96, fresh=True) if several else fill(self.shape, 1.2, 0.9, 1, merge=0.15, full=0.985, fresh=True)
        self.spaces = spaces or [self.shape.bounds]
        self.settle(0)
        self.inside = prep(self.shape.buffer(0.012, join_style="mitre"))
        self.lit = [(self._point(np.asarray(a)), self._point(np.asarray(b))) for a, b in storey.lit[i]]
        # Before a window only what is lower than its sill may stand.
        self.windows = [(min(a[0], b[0]) - 0.02, min(a[1], b[1]) - 0.02, max(a[0], b[0]) + 0.02, max(a[1], b[1]) + 0.02) for a, b in self.lit]

    def settle(self, k: int) -> None:
        """Work in one of the rectangles that cover the room."""
        self.x0, self.y0, self.x1, self.y1 = self.spaces[k]
        self.wide, self.deep = self.x1 - self.x0, self.y1 - self.y0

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
            squares = [(i, j) for i in range(int(ring[0] // 2), int(ring[2] // 2) + 1) for j in range(int(ring[1] // 2), int(ring[3] // 2) + 1)]
            if any(ring[0] < b[2] - 0.004 and ring[2] > b[0] + 0.004 and ring[1] < b[3] - 0.004 and ring[3] > b[1] + 0.004 for q in squares for b in self.near.get(q, ())):
                return False
            if not self.inside.contains(box(x - w, y - d, x + w, y + d)):
                return False
            if any(ring[0] < b[2] and ring[2] > b[0] and ring[1] < b[3] and ring[3] > b[1] for _, b in self.doors):
                return False
            if z == 0 and piece.tall > 1.25 and any(x - w < b[2] and x + w > b[0] and y - d < b[3] and y + d > b[1] for b in self.windows) and piece.tall > 1.0 and kind not in ("loft_bed", "cubicle", "shower"):
                return False
            for q in squares:
                self.near.setdefault(q, []).append((x - w, y - d, x + w, y + d))
        if kind in VARIANTS:  # never the same twice in a row
            own = VARIANTS[kind]
            self.last[kind] = (self.last[kind] + int(self.turn.integers(1, len(own))) if kind in self.last else int(self.turn.integers(len(own)))) % len(own)
            kind = own[self.last[kind]]
        colour = self.tone(kind, colour)
        a = np.radians(look)
        ahead = self.u * np.sin(a) + self.n * np.cos(a)
        p = self.o + self.u * x + self.n * y
        self.items.append(((kind, float(p[0]), float(p[1]), z, float(np.arctan2(ahead[1], ahead[0]) - np.pi / 2), *scale, *colour), None if loose else (x - w, y - d, x + w, y + d), piece.tall * scale[2] if not loose else 0.0))
        return True

    def tone(self, kind: str, colour) -> tuple:
        """The colour of a piece; one that shows something printed takes any cell of its sheet."""
        shows = PIECES[kind].shows
        if shows and (tuple(colour) == (1, 1, 1) or colour[2] != 1):
            return prints.one(shows, self.turn.integers(99))
        return USUAL.get(kind, (1, 1, 1)) if tuple(colour) == (1, 1, 1) else tuple(colour)

    def spot(self, kind: str, colour=(1, 1, 1)) -> bool:
        """Somewhere along the walls, where it finds room."""
        half = PIECES[kind].size[0] / 2 + 0.03
        for _ in range(12):
            side = self.pick(["left", "right", "far", "far", "door"])
            if self.edge(side) > 2 * half and self.against(kind, side, float(self.turn.uniform(half, self.edge(side) - half)), colour):
                return True
        return False

    def edge(self, side: str) -> float:
        return self.wide if side in ("door", "far") else self.deep

    def against(self, kind: str, side: str, s: float, colour=(1, 1, 1), off: float = 0.0, **options) -> bool:
        """With its back to a wall, s metres from the left end as seen from the door."""
        for more in (0.0,) if options.get("loose") else (0.0, 0.07, 0.16):  # a slanted wall may leave a gap behind
            d = PIECES[kind].size[1] / 2 + 0.012 + off + more
            x, y, look = {"door": (self.x0 + s, self.y0 + d, 0), "far": (self.x0 + s, self.y1 - d, 180), "left": (self.x0 + d, self.y0 + s, 90), "right": (self.x1 - d, self.y0 + s, 270)}[side]
            if not self.part and not off and not options.get("loose") and PIECES[kind].tall > 1.0:  # the side of a rectangle is not always a wall
                a = np.radians(look)
                if contains_xy(self.shape, x - np.sin(a) * (d + 0.25), y - np.cos(a) * (d + 0.25)):
                    return False
            if self.put(kind, x, y, look, colour, **options):
                return True
        return False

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

    # -------------------------------------------------------- on walls and ceilings

    def walls(self) -> list[tuple]:
        """Every wall as its start, its direction, the way into the room, its length and what is taken of it: rows of from, to, low, high."""
        level, i = self.storey.level, self.storey.level.rooms.index(self.room)
        doors = [(self._point(w.place), np.array([w.along @ self.u, w.along @ self.n]), w.width / 2 + 0.12, w.high + 0.10) for w in level.ways if i in w.rooms]
        glass = [(self._point(a), self._point(b), z0 - 0.05, z1 + 0.05) for a, b, z0, z1 in self.storey.glass[i]]
        glass += [(self._point(b), self._point(a), low, high) for (a, b), low, high in self.storey.panes]
        stand = []
        for item, *_ in self.items:
            if item:
                piece, c, s = PIECES[item[0]], np.cos(item[4]), np.sin(item[4])
                w, d = piece.size[0] * item[5] / 2, piece.size[1] * item[6] / 2
                q = np.array([(a * w, b * d) for a in (-1, 1) for b in (-1, 1)])
                q = np.c_[item[1] + c * q[:, 0] - s * q[:, 1], item[2] + s * q[:, 0] + c * q[:, 1]] - self.o
                stand.append((np.c_[q @ self.u, q @ self.n], item[3] + piece.reach[0] * item[7], item[3] + piece.reach[1] * item[7]))
        result = []
        shape = orient(self.shape)
        for ring in (shape.exterior, *shape.interiors):
            c = np.asarray(ring.coords)[:, :2]
            for a, b in zip(c[:-1], c[1:]):
                long = float(np.hypot(*(b - a)))
                if long < 0.3:
                    continue
                u = (b - a) / long
                n = np.array([-u[1], u[0]])
                taken = [((p - a) @ u - w, (p - a) @ u + w, 0.0, high) for p, along, w, high in doors if abs(along @ u) > 0.98 and abs((p - a) @ n) < 0.35]
                taken += [((p - a) @ u, (q - a) @ u, z0, z1) for p, q, z0, z1 in glass if abs((p - a) @ n) < 0.05 and abs((q - a) @ n) < 0.05]
                for q, z0, z1 in stand:
                    if ((q - a) @ n).min() < 0.30:
                        s = (q - a) @ u
                        taken.append((s.min(), s.max(), z0, z1))
                for sign in self.storey.signs:
                    q = self._point(sign["at"][:2])
                    if abs((q - a) @ n) < 0.12:
                        taken.append(((q - a) @ u - 0.32, (q - a) @ u + 0.32, 1.45, 1.80))
                result.append((a, u, n, long, [t for t in taken if t[1] > 0 and t[0] < long]))
        return result

    def hang(self, kind: str, colour=(1, 1, 1), near=None, z: float = 0.0, gap: float = 0.06, scale=(1, 1, 1), wall: int | None = None) -> bool:
        """On a bare piece of wall, as near as can be to a point of the room, or where chance wants it."""
        if self.hung is None:
            self.hung = self.walls()
        piece = PIECES[kind]
        w, low, top = piece.size[0] * scale[0] / 2 + gap, z + piece.reach[0] * scale[2] - gap, z + piece.reach[1] * scale[2] + gap
        if top - gap > self.high - 0.02:
            return False
        spots = []
        for k, (a, u, n, long, taken) in enumerate(self.hung):
            if wall is not None and k != wall:
                continue
            s = np.arange(w + 0.02, long - w, 0.12)
            for s0, s1, z0, z1 in taken:
                if low < z1 and top > z0:
                    s = s[(s + w <= s0) | (s - w >= s1)]
            spots += [(k, t) for t in s]
        if not spots:
            return False
        if near is None:
            k, s = spots[int(self.turn.integers(len(spots)))]
        else:
            k, s = min(spots, key=lambda q: np.hypot(*(self.hung[q[0]][0] + self.hung[q[0]][1] * q[1] - near)))
        a, u, n, _, taken = self.hung[k]
        q = a + u * s + n * (piece.size[1] * scale[1] / 2 + 0.006)
        self.put(kind, *q, float(np.degrees(np.arctan2(*n))), colour, z, scale, loose=True)
        taken.append((s - w, s + w, low, top))
        return True

    def over(self, kind: str, every: float, most: int = 99, clear: float = 0.6) -> int:
        """Under the ceiling between the lamps, one for so many square metres."""
        lamps = [self._point(v[:2]) for v in self.storey.lamps if abs(v[2] - self.high) < 0.1]
        lamps = [q for q in lamps if self.x0 - 1 < q[0] < self.x1 + 1 and self.y0 - 1 < q[1] < self.y1 + 1]
        count = min(most, max(1, round(self.wide * self.deep / every)))
        nx = max(1, round(np.sqrt(count * self.wide / self.deep)))
        ny = max(1, round(count / nx))
        done, half = 0, max(PIECES[kind].size) / 2 + 0.05
        for i in range(nx):
            for j in range(ny):
                x, y = self.x0 + self.wide * (i + 0.5) / nx, self.y0 + self.deep * (j + 0.5) / ny
                for dx, dy in ((0, 0), (0.6, 0), (-0.6, 0), (0, 0.6), (0, -0.6), (0.9, 0.9), (-0.9, -0.9), (1.2, 0), (0, 1.2)):
                    q = np.array([x + dx, y + dy])
                    if all(max(abs(q - v)) > clear for v in [*lamps, *self.above]) and self.inside.contains(box(*(q - half), *(q + half))):
                        self.put(kind, *q, 0, z=self.high, loose=True)
                        self.above.append(q)
                        done += 1
                        break
        return done

    # -------------------------------------------------------- keep the ways free

    def connect(self) -> None:
        """Take pieces away until every door can be reached from the first one, and there is room to stand behind it."""
        x0, y0, x1, y1 = self.shape.bounds
        step = 0.14
        gx, gy = np.meshgrid(np.arange(x0, x1, step), np.arange(y0, y1, step), indexing="ij")
        empty = contains_xy(self.shape.buffer(-0.36), gx, gy) if self.doors else None
        for _ in range(60):
            solid = [(k, t[1]) for k, t in enumerate(self.items) if t[2] > 0.3 and t[1] is not None]
            if not self.doors or not solid:
                return
            free = empty.copy()
            for _, b in solid:
                i, j, k, m = (max(0, int(np.ceil(v / step))) for v in (b[0] - 0.40 - x0, b[1] - 0.40 - y0, b[2] + 0.40 - x0, b[3] + 0.40 - y0))
                free[i:k, j:m] = False
            marks, _ = label(free)
            at = []
            for p, _ in self.doors:
                near = np.hypot(gx - p[0], gy - p[1]) + np.where(free, 0, 9)
                k = np.unravel_index(np.argmin(near), near.shape)
                at.append(marks[k] if near[k] < 0.8 else -1)
            lost = next((k for k in range(1, len(at)) if at[k] != at[0] or at[k] <= 0), None)
            if lost is None and at[0] > 0 and ((marks == at[0]).sum() > 40 or self.shape.area < 5):
                return
            a, b = self.doors[0][0], self.doors[lost or 0][0]
            d = b - a
            def away(r):
                c = np.array([(r[0] + r[2]) / 2, (r[1] + r[3]) / 2])
                t = np.clip((c - a) @ d / max(d @ d, 1e-6), 0, 1)
                return np.hypot(*(c - a - t * d))
            k, r = min(solid, key=lambda s: away(s[1]))
            last = k + 1
            c = self.o + self.u * (r[0] + r[2]) / 2 + self.n * (r[1] + r[3]) / 2
            while last < len(self.items) and self.items[last][1] is None and self.items[last][0] and np.hypot(*(np.array(self.items[last][0][1:3]) - c)) < 1.3 and self.items[last][0][3] < 1.3:
                last += 1  # what stands on it and around it goes along
            del self.items[k:last]


# ---------------------------------------------------------------- teaching

def _board(p: Place, side: str, black: bool = False) -> None:
    """What the teacher writes on, the projector, and sometimes the screen beside it."""
    long = p.edge(side)
    show = long > 6.6 and p.chance(0.45)
    s = long * (0.36 if show else 0.5)
    if long >= 4.0:
        kind = p.pick(("chalked_board", "chalked_board", "blackboard") if black else ("written_board", "written_board", "whiteboard"))
        for t in (s - 1.85, s + 1.85) if long > 9.4 and not show else (s,):
            p.against(kind, side, t, loose=True)
    elif long > 2.1:
        p.against("small_board", side, s, loose=True)
    if show:
        p.against(p.pick(("canvas", "lit_canvas")), side, long * 0.77, loose=True)
    if p.high > 2.6:
        P, Q, at, look = p.faced(side)
        q = at(P / 2, min(3.4, Q * 0.5))
        p.put("projector", *q, look, z=p.high, loose=True)
        p.above.append(np.array(q))


def _front(p: Place) -> str:
    """The wall with the board: the short side next to the first door."""
    if p.deep > p.wide * 1.25 or not p.doors:
        return "door" if not p.lit else "left"
    return "left" if p.doors[0][0][0] - p.x0 < p.x1 - p.doors[0][0][0] else "right"


def classroom(p: Place) -> None:
    """One of four kinds: chairs with writing boards, desks in pairs, tables in islands, long rows of tables."""
    side = _front(p)
    black = p.chance(0.65 if p.style["black"] else 0.25)
    _board(p, side, black)
    P, Q, at, look = p.faced(side)
    back = look + 180
    p.put("lectern", *at(0.95, 1.15), back)
    kind = p.turn.random()
    if kind < 0.42:
        _rows(p, side, "tablet_chair", p.pick(BOARDS), 0.62, 0.95)
    elif kind < 0.68:
        desk, seat = (DESKS[1], SLATS[1]) if black else (p.pick(DESKS), p.pick(SLATS))
        q = 2.7
        while q < Q - 0.75:
            n = max(1, int((P - 0.9) // 2.05))
            shift = (P - n * 2.05 + 0.69) / 2
            for k in range(n):
                for d in (0.33, 1.01):
                    c = at(shift + k * 2.05 + d, q)
                    if p.put("school_desk", *c, look, desk):
                        p.put("slat_chair", *at(shift + k * 2.05 + d, q + 0.42), look, seat, loose=True)
            q += 1.12
    elif kind < 0.82 and P > 5.5 and Q > 6.5:
        seat = p.style["seat"]
        nx, ny = max(1, int((P - 0.8) // 2.9)), max(1, int((Q - 3.0) // 2.6))
        for i in range(nx):
            for j in range(ny):
                x, q = 0.4 + (P - 0.8) * (i + 0.5) / nx, 2.6 + (Q - 3.0) * (j + 0.5) / ny
                top = p.pick(DESKS[2:])
                for s in (-0.355, 0.355):
                    if p.put("table", *at(x, q + s), look, top):
                        for t in (-0.36, 0.36):
                            p.put("chair", *at(x + t, q + s * 2.35), look if s > 0 else back, seat, loose=True)
        p.put("rolling_board", *at(P - 0.9, Q - 0.6), back)
    else:
        seat, top = p.style["seat"], p.pick(DESKS)
        q, n = 2.8, max(1, int((P - 1.9) // 1.42))
        shift = (P - n * 1.42) / 2
        while q < Q - 0.85:
            for k in range(n):
                if p.put("table", *at(shift + 0.71 + k * 1.42 + (0.45 if n > 3 and k >= n / 2 else -0.45 if n > 3 else 0), q), look, top):
                    for t in (-0.35, 0.35):
                        p.put("chair", *at(shift + 0.71 + t + k * 1.42 + (0.45 if n > 3 and k >= n / 2 else -0.45 if n > 3 else 0), q + 0.52), look, seat, loose=True)
            q += 1.28
    if p.chance(0.7):
        p.against(p.pick(NOTICES), {"left": "right", "right": "left", "door": "far", "far": "door"}[side], p.edge(side) * p.turn.uniform(0.3, 0.7), loose=True)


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
    """A long table, tables in a horseshoe, or small round ones."""
    side = _front(p)
    _board(p, side)
    P, Q, at, look = p.faced(side)
    seat, plan = p.style["cloth"], p.turn.random()
    if plan < 0.25 and P > 4.8 and Q > 6.0:
        reach, k = P / 2 - 1.15, max(2, int((Q - 3.4) // 1.42))
        for s in (-1, 1):
            for j in range(k):
                q = 2.6 + 1.42 * j
                if p.put("table", *at(P / 2 + s * reach, q), look + 90, p.style["top"]):
                    for d in (-0.36, 0.36):
                        p.put("office_chair", *at(P / 2 + s * (reach + 0.66), q + d), look - s * 90, seat, gap=-0.04)
        for j in range(max(1, int((2 * reach - 0.72) // 1.42))):
            x = P / 2 + (j - (max(1, int((2 * reach - 0.72) // 1.42)) - 1) / 2) * 1.42
            if p.put("table", *at(x, 2.6 + 1.42 * k - 0.36), look, p.style["top"]):
                for d in (-0.36, 0.36):
                    p.put("office_chair", *at(x + d, 3.25 + 1.42 * k - 0.36), look, seat, gap=-0.04)
    elif plan < 0.42 and P > 4.4:
        nx, ny = max(1, int((P - 0.6) // 2.7)), max(1, int((Q - 2.2) // 2.7))
        for i in range(nx):
            for j in range(ny):
                _round(p, *at(0.3 + (P - 0.6) * (i + 0.5) / nx, 2.0 + (Q - 2.2) * (j + 0.5) / ny))
    else:
        long = max(1, int((Q - 3.0) // 1.4))
        rows = 2 if P > 4.6 else 1
        q0 = 1.9 + 0.7 + max(0.0, (Q - 3.0 - long * 1.4) / 2)
        for k in range(long):
            q = q0 + k * 1.4
            for s in ([-0.71, 0.71] if rows == 2 and P > 5.6 else [-0.36, 0.36] if P > 3.6 else [0.0]):
                p.put("table", *at(P / 2 + s, q), look + 90, p.style["top"])
            wide = 1.06 if rows == 2 and P > 5.6 else 0.71 if P > 3.6 else 0.35
            for s in (-1, 1):
                for d in (-0.35, 0.35):
                    p.put("office_chair", *at(P / 2 + s * (wide + 0.42), q + d), look - s * 90, seat, gap=-0.04)
    p.against(p.pick(["cabinet", "bookcase", "cabinet"]), {"left": "right", "right": "left", "door": "far", "far": "door"}[side], 0.6)
    p.spot(p.pick(["plant", "rolling_board", "standing_fan", "plant"]))


def _rows(p: Place, side: str, kind: str, colour, wide: float, deep: float, start: float = 2.7) -> None:
    """Single seats in blocks of three with aisles; a few are missing, somebody needed them elsewhere."""
    P, Q, at, look = p.faced(side)
    q = start
    while q < Q - 0.75:
        columns, x = [], 0.35
        while x + wide < P - 0.25:
            columns.append(x + wide / 2)
            x += wide + (0.18 if len(columns) % 3 else 0.72)
        shift = (P - 0.1 - (columns[-1] + 0.33 if columns else P)) / 2
        for c in columns:
            if not p.chance(0.04):
                p.put(kind, *at(c + shift + p.turn.normal(0, 0.02), q + p.turn.normal(0, 0.025)), look, colour)
        q += deep


def _round(p: Place, x: float, y: float, look: float = 0) -> bool:
    if not p.put("round_table", x, y, 0, p.style["top"]):
        return False
    start = p.turn.uniform(0, 90)
    for k in range(4):
        a = np.radians(start + 90 * k)
        p.put("chair", x + 0.84 * np.sin(a), y + 0.84 * np.cos(a), start + k * 90 + 180, p.style["seat"], loose=True)
    return True


def _backed(p: Place, large: tuple) -> tuple:
    """Of the large pieces those that need a wall find one, the others come back."""
    for kind in large:
        if kind in BACKED:
            p.spot(kind, p.pick(PAINTS))
    return tuple(kind for kind in large if kind not in BACKED)


def _apparatus(p: Place, large: tuple) -> None:
    """The large pieces of a field in the middle of a laboratory, benches between them."""
    if p.wide < 5.4 or p.deep < 4.6:
        for kind in large[:1]:
            p.against(kind, "far", p.wide / 2, p.pick(PAINTS))
        return
    w = p.wide - 2.9
    nx, ny = max(1, int(w // 3.1)), max(1, int((p.deep - 2.0) // 2.9))
    for i in range(nx):
        for j in range(ny):
            x, y = p.x0 + 1.45 + w * (i + 0.5) / nx, p.y0 + 1.35 + (p.deep - 2.0) * (j + 0.5) / ny
            k = i + j * nx
            if large and k % 2 == 0 and k // 2 < len(large) + 1:
                p.put(large[k // 2 % len(large)], x, y, p.pick([0, 90]), p.pick(PAINTS), gap=0.35)
            elif p.put("lab_island", x, y, 90, gap=0.3):
                for s in (-1, 1):
                    if p.chance(0.75):
                        p.put("stool", x + s * 0.97, y + p.turn.uniform(-0.5, 0.5), 90, (0.10, 0.11, 0.12))


def _small(p: Place, kind: str) -> bool:
    x, y = (p.x0 + p.x1) / 2, p.y0 + 1.9
    if p.put(kind, x, y, 0, p.style["top"]):
        for s in (-1, 1):
            p.put("chair", x + s * 0.82, y, -90 * s, p.style["seat"], loose=True)
        return True
    return False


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
    """Benches along the walls, in the middle what the field needs."""
    _, large, things = themes.lab(p.room)
    p.things = things
    large = _backed(p, large)
    for side in ("left", "right"):
        p.row("lab_bench" if p.chance(0.7) else "workbench", side, 1.2)
        for s in np.arange(2.1, p.deep - 0.8, 1.8):
            if p.chance(0.45):
                x = p.x0 + 0.42 if side == "left" else p.x1 - 0.42
                p.put("computer", x, p.y0 + s, 270 if side == "left" else 90, z=0.90, loose=True)
                p.put("stool", x + (0.75 if side == "left" else -0.75), p.y0 + s, 0, (0.10, 0.11, 0.12))
    _apparatus(p, large)
    p.row("instrument", "far", 1.0, gap=0.7, most=3)
    p.row("cabinet", "door", 0.4, most=2)


def wetlab(p: Place) -> None:
    _, large, things = themes.lab(p.room)
    p.things = things
    large = _backed(p, large)
    p.row("fume_hood", "left", 1.3, gap=0.05, most=max(1, int(p.deep // 3)))
    p.row("lab_bench", "right", 1.3)
    p.against("sink", "far", p.wide / 2)
    _apparatus(p, large)
    p.row("gas_bottle", "door", 0.3, most=2, colour=p.pick([(0.05, 0.16, 0.30), (0.30, 0.05, 0.04), (0.12, 0.14, 0.15)]))
    p.row("cabinet", "door", 1.4, most=2)


def cleanlab(p: Place) -> None:
    p.row("instrument", "left", 1.2, gap=0.35)
    p.row("instrument", "right", 1.2, gap=0.35)
    p.row("lab_bench", "far", 0.9, p.wide - 0.9)
    if p.wide > 6.5:
        _islands(p, "lab_island", 2.0, False)


def graduate(p: Place) -> None:
    """Desks as close as research students sit, and one corner in which they live."""
    top, plan = p.style["top"], p.turn.random()
    walls = p.chance(0.45)
    def place(x, y, look):
        if p.put("desk", x, y, look, top):
            a = np.radians(look)
            p.put(p.pick(["computer", "computer", "computer_two"]), x + 0.08 * np.sin(a), y + 0.08 * np.cos(a), look, z=0.745, loose=True)
            p.put("office_chair", x - 0.62 * np.sin(a), y - 0.62 * np.cos(a), look, p.style["cloth"], loose=True)
    corner = p.pick(["sofa", "fridge", "rolling_board", "copier", "low_table", "suitcase"]) if p.deep > 5.4 else None
    count = int((p.deep - 1.7 - (1.2 if corner else 0)) // 1.42)
    if plan < 0.65 or p.wide < 5.2:
        for k in range(count):
            y = p.y1 - 0.75 - k * 1.42
            place(p.x0 + 0.37, y, 270)
            place(p.x1 - 0.37, y, 90)
            if walls and k:
                for x in (p.x0 + 0.47, p.x1 - 0.47):
                    p.put("partition", x, y + 0.71, 90, p.style["cloth"], loose=True)
            if p.wide > 5.2:
                m = (p.x0 + p.x1) / 2
                place(m - 0.36, y, 90)
                place(m + 0.36, y, 270)
    else:  # islands across the room
        for y in np.arange(p.y1 - 1.45, p.y0 + 2.2, -2.9):
            n = int((p.wide - 1.0) // 1.42)
            for k in range(n):
                x = p.x0 + 0.1 + 0.71 + k * 1.42
                place(x, y - 0.36, 0)
                place(x, y + 0.36, 180)
    if corner == "sofa":
        p.against("sofa", "left", 1.9, p.pick(CLOTH))
        p.against("fridge", "right", 1.6)
    elif corner:
        p.spot(corner)
        p.spot("standing_fan")
    p.row("bookcase", "door", 0.1, most=3)
    p.things = ("noodles", "headphones", "cactus", "snacks", "drink")
    p.against("small_board", "door", p.wide / 2, loose=True) if p.chance(0.3) and p.wide > 5 else None


def office(p: Place) -> None:
    """Of a teacher: tidy, buried under books, or with what he does on Sundays."""
    habit, plan = int(p.turn.integers(5)), p.turn.random()
    side = p.pick(["left", "right"])
    other = "right" if side == "left" else "left"
    if plan < 0.6 or p.wide < 2.9:
        x, y, look = (p.x0 + p.x1) / 2, p.y1 - min(1.75, p.deep * 0.42), 180
    else:  # along a wall, to look out of the window
        x, y, look = (p.x1 - 0.42 if side == "left" else p.x0 + 0.42), p.y1 - 1.15, 90 if side == "left" else 270
    a = np.radians(look)
    if p.put("desk", x, y, look, p.style["top"]):
        p.put(p.pick(["computer", "computer_two", "laptop"]), x + 0.08 * np.sin(a) + 0.12 * np.cos(a), y + 0.08 * np.cos(a), look, z=0.745, loose=True)
        p.put("office_chair", x - 0.65 * np.sin(a), y - 0.65 * np.cos(a), look, p.style["cloth"], loose=True)
        if look == 180 and p.chance(0.7):
            p.put("chair", x - 0.2, y - 0.75, 0, p.style["seat"])
    p.row("bookcase", side, 1.25, p.deep - (1.4 if plan < 0.6 else 0.2))
    if habit == 0:
        p.things = ("orchid", "tea_set", "trophy")
        if p.deep > 5.4 and p.wide > 3.2:
            p.against("sofa", other, 2.3, p.pick(CLOTH))
            p.put("low_table", (p.x1 - 1.45) if other == "right" else p.x0 + 1.45, p.y0 + 2.3)
    elif habit == 1:
        p.things = ("books", "books", "papers")
        for _ in range(5):
            for x, y in ((p.turn.uniform(p.x0 + 0.2, p.x1 - 0.2), p.pick([p.y0 + 0.2, p.y1 - 0.18])),):
                if p.put("books", x, y, p.turn.uniform(-30, 30)):
                    for k in range(int(p.turn.integers(1, 5))):
                        p.put("books", x + p.turn.uniform(-0.02, 0.02), y, p.turn.uniform(-30, 30), z=0.082 * (k + 1), loose=True)
        p.row("bookcase", other, 1.25, most=2)
    elif habit == 2:
        p.things = ("go_board", "tea_set", "globe")
        if p.deep > 4.6 and _small(p, "round_table"):
            pass
        p.spot(p.pick(["guitar", "telescope", "easel", "suitcase"]))
    elif habit == 3:
        p.against("small_board", other, p.deep * 0.45, loose=True)
        p.row("cabinet", other, 1.25, most=1)
        p.things = ("laptop", "papers", "mug")
    else:
        p.things = ("cactus", "camera", "plush", "mug")
        p.spot("plant")
        p.spot("plant")
        p.row("cabinet", other, 1.25, most=1)
    if p.chance(0.4):
        p.put("plant", p.x1 - 0.3, p.y1 - 0.3)
    p.spot(p.pick(["dehumidifier", "standing_fan", "suitcase", "basketball"]))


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
    """Groups of sofas, tables and games, never quite the same."""
    nx, ny = max(1, int(p.wide // 3.8)), max(1, int((p.deep - 0.6) // 3.4))
    start = int(p.turn.integers(4))
    for i in range(nx):
        for j in range(ny):
            x, y = p.x0 + p.wide * (i + 0.5) / nx, p.y0 + 0.5 + (p.deep - 0.5) * (j + 0.5) / ny
            what = (start + i + 2 * j) % 5
            if what == 0 and _round(p, x, y):
                continue
            if what == 1 and p.wide > 5 and p.put(p.pick(["foosball", "ring_sofa", "foosball"]), x, y, 0, p.style["cloth"], gap=0.4):
                continue
            cloth = p.pick([p.style["cloth"], *CLOTH])
            if p.put("low_table", x, y):
                p.put("sofa", x, y + 1.05, 180, cloth)
                p.put("sofa", x, y - 1.05, 0, cloth) if what == 2 else p.put("armchair", x - 1.0, y, 90, cloth)
                if what == 3:
                    p.put("armchair", x + 1.0, y, 270, cloth)
    p.row("vending", "left", 0.2, most=2, colour=p.pick([(0.45, 0.06, 0.05), (0.04, 0.16, 0.36), (0.60, 0.60, 0.58)]))
    p.against("television", "right", p.deep / 2)
    p.put("plant", p.x1 - 0.3, p.y1 - 0.3)
    p.put("bins", p.x0 + 0.6, p.y0 + 0.25)
    p.things = ("snacks", "go_board", "chess_board", "headphones", "drink")
    if p.chance(0.25):
        p.spot("piano")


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
    """Files, shelves with cartons, or what nobody needs and nobody throws away."""
    habit = int(p.turn.integers(3))
    lumber = [("chair_stack", p.style["seat"]), ("folded_tables", (1, 1, 1)), ("old_screens", (1, 1, 1)), ("ladder", (1, 1, 1)), ("mop_bucket", (1, 1, 1)), ("chair_stack", p.style["seat"]), ("suitcase", p.pick(PAINTS)), ("standing_fan", (1, 1, 1))]
    if habit == 2:
        for k in p.turn.permutation(len(lumber))[:min(len(lumber), 2 + int(p.shape.area / 5))]:
            p.spot(*lumber[k])
        p.row("store_shelf", "left", 0.2)
        p.row(p.pick(["cabinet", "store_shelf"]), "far", 0.2)
        return
    kinds = ["cabinet", "bookcase", "cabinet"] if habit else ["store_shelf", "store_shelf", "lockers"]
    p.row(p.pick(kinds), "left", 0.2)
    p.row(p.pick(kinds), "right", 0.2)
    if p.wide > 6.4:  # a double row in the middle
        for y in np.arange(p.y0 + 2.2, p.y1 - 1.6, 1.0):
            for s in (-1, 1):
                p.put(kinds[1] if habit else "store_shelf", (p.x0 + p.x1) / 2 + s * 0.24, y, 90 * s)
    elif p.wide > 4.2:
        p.row(kinds[0], "far", 0.6)
    p.spot(*lumber[int(p.turn.integers(len(lumber)))])


def plant(p: Place) -> None:
    p.row("switchboard", "left", 1.3)
    if p.high > 2.9 and p.wide > 4.4:
        p.row("tank", "far", 0.6, gap=0.8, most=2, colour=(0.42, 0.44, 0.45))
    nx, ny = int((p.wide - 1.6) // 2.6), int((p.deep - 2.4) // 2.4)
    for i in range(min(nx, 8)):
        for j in range(min(ny, 8)):
            p.put("pump", p.x0 + 1.0 + (p.wide - 1.4) * (i + 0.5) / nx, p.y0 + 1.4 + (p.deep - 2.4) * (j + 0.5) / ny, 0)


def workshop(p: Place) -> None:
    """Benches with their tools on the wall, machines in rows with room for the one who works at them."""
    p.row("workbench", "left", 1.3, gap=0.2)
    p.row("workbench", "far", 1.2, p.wide - 1.2, gap=0.2)
    p.row(p.pick(["cabinet", "store_shelf"]), "right", 1.3, most=5)
    for k in range(int((p.deep + p.wide) // 5)):
        p.hang("tool_wall")
    nx, ny = int((p.wide - 2.6) // 2.8), int((p.deep - 3.2) // 2.5)
    order = [["lathe", "mill", "lathe", "drill_press", "mill", "band_saw", "cnc", "grinder"][k] for k in p.turn.permutation(8)]
    for i in range(nx):
        for j in range(ny):
            x, y = p.x0 + 1.3 + (p.wide - 2.2) * (i + 0.5) / nx, p.y0 + 1.6 + (p.deep - 3.0) * (j + 0.5) / ny
            for k in range(3):  # what is too large gives way
                if p.put(order[(i * ny + j + k) % 8], x, y, 180 if j % 2 else 0, gap=0.1):
                    break


def dorm(p: Place) -> None:
    """Beds above, desks below, along both walls, and what four people own."""
    pairs = 2 if p.wide < 2.75 else 4
    placed = 0
    for side in ("left", "right"):
        s = p.deep - 0.05
        for _ in range(3):
            if s < 2.1 + 1.0 and placed >= 1 or placed >= pairs + 2:
                break
            if p.against("loft_bed", side, s - 1.03, p.pick(SHEETS)):
                x = p.x0 + 1.35 if side == "left" else p.x1 - 1.35
                if p.chance(0.7):
                    p.put(p.pick(["computer", "laptop", "laptop"]), p.x0 + 0.40 if side == "left" else p.x1 - 0.40, p.y0 + s - 1.03 + (0.30 if side == "right" else -0.30), 270 if side == "left" else 90, z=0.745, loose=True)
                p.put("office_chair" if p.chance(0.35) else "chair", x, p.y0 + s - 1.03 - 0.30, 270 if side == "left" else 90, p.pick(CLOTH), gap=-0.02)
                placed += 1
            s -= 2.12
        if pairs == 2:
            break
    if not placed:
        p.row("bed", "far", 0.1, most=2, colour=p.pick(SHEETS))
        p.row("desk", "left", 1.2, most=1, colour=(0.62, 0.46, 0.29))
    p.things = ("headphones", "noodles", "snacks", "plush", "kettle", "cactus", "camera")
    for kind in p.turn.permutation(["standing_fan", "laundry", "suitcase", "basketball", "guitar", "shoes", "drying_rack", "bag", "dehumidifier"])[:int(p.turn.integers(2, 5))]:
        p.spot(str(kind), p.pick(CUPS))
    p.fixtures()


def laundry(p: Place) -> None:
    p.row("washer", "left", 0.9, gap=0.06)
    p.row("dryer", "right", 0.9, gap=0.03, most=max(1, int(p.deep // 1.6)))
    p.row("washer", "right", 0.9, gap=0.06)
    p.against("sink", "far", p.wide / 2)
    p.put("bench", p.x0 + p.wide / 2, p.y0 + p.deep * 0.5, 90) if p.wide > 3.6 else None
    for _ in range(2):
        p.spot("laundry", p.pick(CUPS))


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
    """The room of one club: its things, a table, an old sofa, a wall of what it has won."""
    _, large, things, cloth = themes.club(p.room)
    p.things = things
    lot = int(np.clip(p.wide * p.deep / 30, 1, 5))  # a large room holds more of everything
    p.against("sofa", "far", p.wide / 2, cloth)
    p.row(p.pick(["cabinet", "lockers", "bookcase"]), "left", 1.2, most=1 + lot)
    nx = max(1, round(np.sqrt(lot * p.wide / p.deep)))
    ny = max(1, round(lot / nx))
    for i in range(nx):
        for j in range(ny):
            x, y = p.x0 + p.wide * (i + 0.5) / nx, p.y0 + 0.6 + (p.deep - 1.2) * (j + 0.5) / ny
            if (i + j) % 3 == 2 and p.put("low_table", x, y):
                p.put("sofa", x, y - 1.02, 0, cloth)
                p.put("armchair", x, y + 1.05, 180, p.pick(CLOTH))
            elif p.put("table", x, y, 0, p.pick(DESKS)):
                for sx in (-0.35, 0.35):
                    for s in (-1, 1):
                        p.put("chair", x + sx, y + s * 0.6, 90 + 90 * s, p.style["seat"], loose=True)
    for kind in large * ((lot + 1) // 2):
        p.spot(kind, p.pick(PAINTS))
    for _ in range(lot - 1):
        p.spot(p.pick(["bookcase", "lockers", "cabinet", "fridge", "suitcase", "chair_stack", "standing_fan", "plant", "television", "trophy_case"]), p.pick(PAINTS))
    if p.chance(0.15):
        p.put("cat", (p.x0 + p.x1) / 2 + 0.45, p.y1 - 0.38, 180, p.pick([(0.50, 0.28, 0.10), (0.62, 0.60, 0.55), (0.05, 0.05, 0.05), (0.26, 0.25, 0.23)]), z=0.43, loose=True)
    p.hang(p.pick(NOTICES))


def music(p: Place) -> None:
    _, large = themes.music(p.room)
    if not large:
        if p.wide > 4.2 and p.deep > 4:
            p.put("grand_piano", p.x0 + p.wide / 2, p.y1 - 1.8, 180)
            p.put("stool", p.x0 + p.wide / 2, p.y1 - 2.9, 0, (0.03, 0.03, 0.03))
        else:
            p.against("piano", p.pick(["left", "right"]), p.deep * 0.6)
    for k, kind in enumerate(large):
        p.put(kind, (p.x0 + p.x1) / 2, p.y1 - 1.2, 180, p.pick(PAINTS)) if k == 0 else p.spot(kind, p.pick(PAINTS))
    p.put("chair", p.x1 - 0.4, p.y1 - 0.4, 225, p.style["seat"])
    p.spot("music_stand")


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
                p.against("picture", side, s, loose=True)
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
    """What is sold follows from the sign at the door."""
    ALIAS[p.room.theme or "market"](p)


def _books(p: Place) -> None:
    p.against("cashier", "door", p.wide - 1.0, (0.20, 0.12, 0.07)) or p.against("cashier", "left", 1.6, (0.20, 0.12, 0.07))
    p.row("bookcase", "left", 0.3)
    p.row("bookcase", "far", 0.3)
    p.row("magazines", "right", 0.9, most=3)
    p.row("bookcase", "right", 0.9)
    nx, ny = int((p.wide - 1.6) // 2.5), int((p.deep - 2.4) // 1.9)
    for i in range(nx):
        for j in range(ny):
            p.put(p.pick(["book_table", "book_table", "low_shelf"]), p.x0 + 0.8 + (p.wide - 1.6) * (i + 0.5) / nx, p.y0 + 1.6 + (p.deep - 2.4) * (j + 0.5) / ny, 0, gap=0.3)
    p.spot("plant")


def _copies(p: Place) -> None:
    p.row("copier", "left", 1.0, gap=0.25)
    p.row("store_shelf", "right", 1.0, most=2)
    p.row("copier", "right", 1.0, gap=0.25, most=2)
    for k in range(max(1, int(p.wide // 3.2))):
        x = p.x0 + 1.5 + 2.5 * k
        if p.put("counter", x, p.y1 - 1.7, 180, (0.05, 0.13, 0.30)):
            p.put("computer", x - 0.5, p.y1 - 1.7, 0, z=1.072, loose=True)
    p.row("cabinet", "far", 0.3, most=3)
    for y in np.arange(p.y0 + 2.4, p.y1 - 2.8, 2.2):  # where one cuts, sorts and staples
        if p.put("table", (p.x0 + p.x1) / 2, y, 0, p.style["top"], gap=0.4):
            for s, thing in ((0.3, "carton"), (-0.35, "papers"), (0.0, "papers")):
                p.put(thing, (p.x0 + p.x1) / 2 + s, y, p.turn.uniform(-15, 15), z=0.745, loose=True)
    p.spot("rolling_board"), p.spot("bins")


def _hair(p: Place) -> None:
    for side, look in (("left", 270), ("right", 90)):
        for k in range(min(5, int((p.deep - 1.5) // 1.45))):
            s = 1.9 + 1.45 * k
            x = p.x0 + 1.0 if side == "left" else p.x1 - 1.0
            if p.against("salon_mirror", side, s, loose=True):
                p.put("salon_chair", x, p.y0 + s, look)
    p.against("cashier", "door", p.wide - 1.0, (0.10, 0.10, 0.11))
    p.against("sofa", "far", p.wide / 2, p.pick(CLOTH))
    p.row("sink", "far", 0.3, most=2)
    p.spot("magazines")


def _drinks(p: Place) -> None:
    p.row("coffee_bar", "far", 0.6, p.wide - 0.6, off=1.1)
    p.row("fridge", "far", 0.3, most=2)
    p.row("pot_shelf", "far", 1.8, most=1)
    for k in range(int(p.wide // 2.2) * max(1, int((p.deep - 4.0) // 2.2))):
        n = int(p.wide // 2.2)
        x, y = p.x0 + p.wide * (k % n + 0.5) / n, p.y0 + 1.5 + 2.2 * (k // n)
        if p.put("round_table", x, y, 0, p.style["top"], scale=(0.6, 0.6, 1), gap=0.35):
            for s in (-1, 1):
                p.put("leather_chair", x + 0.72 * s, y, -90 * s, loose=True)


def _gifts(p: Place) -> None:
    p.against("cashier", "door", p.wide - 1.0, (0.30, 0.10, 0.09)) or p.against("cashier", "left", 1.6, (0.30, 0.10, 0.09))
    p.row("bookcase", "far", 0.3, most=2)
    p.row("low_shelf", "far", 0.3)
    p.row("gondola", "left", 1.2)
    nx, ny = int((p.wide - 1.8) // 2.3), int((p.deep - 2.4) // 1.8)
    for i in range(nx):
        for j in range(ny):
            x, y = p.x0 + 1.1 + (p.wide - 1.8) * (i + 0.5) / nx, p.y0 + 1.6 + (p.deep - 2.4) * (j + 0.5) / ny
            if p.put("table", x, y, 0, p.pick(DESKS), gap=0.35):
                thing = p.pick(["plush", "mug", "trophy", "globe", "tea_set", "cactus"])
                for s in np.arange(-0.5, 0.51, 0.25 if PIECES[thing].size[0] < 0.24 else 0.5):
                    for d in (-0.17, 0.17):
                        p.put(thing, x + s, y + d, p.turn.uniform(-20, 20) + 180, p.pick(CUPS), z=0.745, loose=True)


def _flowers(p: Place) -> None:
    p.against("cashier", "door", p.wide - 1.0, (0.12, 0.22, 0.12)) or p.against("cashier", "left", 1.6, (0.12, 0.22, 0.12))
    p.against("sink", "far", 0.8)
    p.row("cooler", "far", 1.6, most=1)
    p.row("growth_shelf", "far", 3.0, most=2, gap=0.3)
    for side in ("left", "right"):
        p.row("plant", side, 1.2, gap=0.12)
    nx, ny = int((p.wide - 2.2) // 2.2), int((p.deep - 2.6) // 1.8)
    for i in range(nx):
        for j in range(ny):
            x, y = p.x0 + 1.1 + (p.wide - 2.2) * (i + 0.5) / nx, p.y0 + 1.6 + (p.deep - 2.6) * (j + 0.5) / ny
            if p.put("table", x, y, 0, p.pick(DESKS), gap=0.3):
                for s in np.arange(-0.52, 0.53, 0.26):
                    for d in (-0.17, 0.17):
                        p.put(p.pick(["orchid", "orchid", "cactus"]), x + s, y + d, p.turn.uniform(0, 360), z=0.745, loose=True)


def _store(p: Place) -> None:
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
    p.row("pot_shelf", "left", 1.2, most=2, gap=0.1)
    p.row("cold_store", "right", 1.2, most=2, gap=0.05)
    p.row("pot_shelf", "right", 1.2, most=2, gap=0.1)
    n = int((p.wide - 2.8) // 2.0)
    for k in range(n):
        for y in np.arange(p.y0 + 2.2, p.y1 - 1.9, 1.7):
            p.put("steel_table", p.x0 + 1.4 + (p.wide - 2.8) * (k + 0.5) / n, y, 0)
    p.spot("mop_bucket")


def _stacks(p: Place, x0: float, y0: float, x1: float, y1: float) -> None:
    """Shelves in rows across the light, a panel with the call numbers at the head of each."""
    flat = (x1 - x0) >= (y1 - y0)
    long, across = (x1 - x0, y1 - y0) if flat else (y1 - y0, x1 - x0)
    rows, bays = int((long - 0.5) // 1.55), int((across - 1.6) // 0.95)
    for r in range(rows):
        s = 0.5 + (long - 0.5) * (r + 0.5) / rows - 0.25
        stood = []
        for b in range(bays):
            t = (across - bays * 0.95) / 2 + 0.95 * (b + 0.5)
            if bays > 13 and b in (bays // 2, bays // 2 + 1):  # a way through long rows
                continue
            if p.put("stack", x0 + s if flat else x0 + t, y0 + t if flat else y0 + s, 90 if flat else 0):
                stood.append(t)
        for t, away in ((stood[0], -1), (stood[-1], 1)) if stood else ():
            t += away * 0.495
            p.put("stack_end", x0 + s if flat else x0 + t, y0 + t if flat else y0 + s, (270 if away > 0 else 90) if flat else 0 if away > 0 else 180, loose=True)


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
            if p.style.get("lamps"):  # a table for four with a lamp
                if p.put("reading_table", x, y):
                    for t in (-0.6, 0.6):
                        p.put("oak_chair", x + t, y + 0.78, 180, p.style["seat"], loose=True)
                        p.put("oak_chair", x + t, y - 0.78, 0, p.style["seat"], loose=True)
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


def terminals(p: Place) -> None:
    """Computers back to back in rows, round tables between them."""
    nx, ny = max(1, int(p.wide // 3.6)), max(1, int((p.deep - 0.4) // 3.2))
    for i in range(nx):
        for j in range(ny):
            x, y = p.x0 + p.wide * (i + 0.5) / nx, p.y0 + p.deep * (j + 0.5) / ny
            if (i + 2 * j) % 4 == 3:
                if p.put("round_table", x, y, 0, (0.50, 0.37, 0.23)):
                    for k in range(4):
                        a = np.pi / 2 * k
                        p.put("chair", x + 0.82 * np.sin(a), y + 0.82 * np.cos(a), k * 90 + 180, p.style["seat"], gap=-0.05)
                continue
            for s, look in ((-0.36, 0), (0.36, 180)):
                for t in (-0.7, 0.7):
                    if p.put("table", x + t, y + s, look, (0.62, 0.62, 0.61)):
                        p.put("computer", x + t, y + s * 0.75, look, z=0.745, loose=True)
                        p.put("office_chair", x + t, y + s + (-0.62 if look == 0 else 0.62), look, p.style["cloth"], loose=True)


def media(p: Place) -> None:
    """Pairs of seats before a screen."""
    nx, ny = max(1, int(p.wide // 3.4)), max(1, int(p.deep // 3.2))
    for i in range(nx):
        for j in range(ny):
            x, y = p.x0 + p.wide * (i + 0.5) / nx, p.y0 + p.deep * (j + 0.5) / ny
            if p.put("television", x, y + 1.1, 180):
                for s in (-0.5, 0.5):
                    p.put("armchair", x + s, y - 0.75, 0, p.style["cloth"])


def outlook(p: Place) -> None:
    """Tall chairs along the windows."""
    for a, b in p.lit:
        d = b - a
        long = float(np.hypot(*d))
        u = d / max(long, 1e-6)
        n = np.array([-u[1], u[0]])
        for s in np.arange(0.9, long - 0.6, 1.7):
            q = a + u * s + n * 0.75
            if p.inside.contains(Point(q)):
                p.put("wing_chair", *q, float(np.degrees(np.arctan2(-n[0], -n[1]))), p.style["cloth"])


def brink(p: Place) -> None:
    """Tables along a slanted front, and a second row behind them."""
    for a, b in p.lit:
        d = b - a
        long = float(np.hypot(*d))
        u = d / max(long, 1e-6)
        n = np.array([-u[1], u[0]])
        for off in (1.7, 4.6):
            for s in np.arange(1.7, long - 1.4, 3.3):
                q = a + u * s + n * off
                look = float(np.degrees(np.arctan2(n[0], n[1])))
                if p.inside.contains(Point(q).buffer(1.35)) and p.put("reading_table", *q, look, gap=0.25):
                    for t in (-0.6, 0.6):
                        p.put("oak_chair", *(q + u * t + n * 0.78), look + 180, p.style["seat"], loose=True)
                        p.put("oak_chair", *(q + u * t - n * 0.78), look, p.style["seat"], loose=True)


def display(p: Place) -> None:
    """New books on low shelves in a broken ring, a round sofa in its middle."""
    x, y, r = (p.x0 + p.x1) / 2, (p.y0 + p.y1) / 2, min(p.wide, p.deep) / 2 - 0.9
    p.put("ring_sofa", x, y, 0, (0.42, 0.035, 0.03))
    for part, away in ((1.0, 1), (0.62, -1)):
        if r * part < 2.0:
            continue
        count = int(2 * np.pi * r * part / 1.02)
        for k in range(count):
            if k % max(count // 3, 1) in (0, 1):  # ways in
                continue
            a = 2 * np.pi * k / count
            p.put("low_shelf", x + r * part * np.sin(a), y + r * part * np.cos(a), np.degrees(a) + (0 if away > 0 else 180), gap=-0.12)


def service(p: Place) -> None:
    """A long counter with staff behind it."""
    n = max(1, int((p.wide - 1.6) // 2.4))
    for k in range(n):
        x, y = (p.x0 + p.x1) / 2 + (k - (n - 1) / 2) * 2.4, p.y1 - 2.2
        if p.put("counter", x, y, 180, (0.62, 0.61, 0.58)):
            p.put("computer", x - 0.4, y + 0.05, 180, z=1.072, loose=True)
            p.put("office_chair", x, y + 0.8, 180, p.style["cloth"], loose=True)
    p.row("cabinet", "far", 0.4, most=6)


def carrel(p: Place) -> None:
    """A cell for one."""
    if p.against("desk", "far", p.wide / 2, p.style["top"]):
        x, y = p.x0 + p.wide / 2, p.y1 - 0.37
        p.put("desk_lamp", x - 0.5, y + 0.15, 0, (0.62, 0.62, 0.60), z=0.742, loose=True)
        p.put("chair", x, y - 0.6, 0, p.style["seat"], loose=True)


def pillars(p: Place) -> None:
    """Columns of a wide floor, at the same places on all storeys."""
    grid = p.storey.house.spec.get("grid", 8.4)
    x0, y0, x1, y1 = p.inner.bounds
    if not grid or p.storey.house.levels[0].shape.area < 420 or p.high > 4.4:
        return
    kind = p.storey.house.spec.get("pillar", "column")
    clear = prep(p.storey.inner[p.storey.level.rooms.index(p.room)].buffer(-1.6))
    for a in np.arange(np.ceil(x0 / grid), x1 / grid):
        for b in np.arange(np.ceil(y0 / grid), y1 / grid):
            if clear.contains(Point(a * grid, b * grid)):
                p.put(kind, *p._point((a * grid, b * grid)), scale=(1, 1, p.high))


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


def looking_glass(p: Place) -> None:
    """A mirror along the longest wall that has neither windows nor doors."""
    best = max(p.walls(), key=lambda w: w[3] - 100 * bool(w[4]))
    a, u, n, long, taken = best
    if taken or long < 2.0:
        return
    q = [a + u * s + n * 0.02 for s in (long - 0.35, 0.35)]
    p.storey.panes.append(([p.o + p.u * x + p.n * y for x, y in q], 0.22, 2.15))


def fitness(p: Place) -> None:
    """Treadmills before the window, bikes, rowers, a corner with weights, a mirror."""
    looking_glass(p)
    p.row("treadmill", "far", 0.4, p.wide - 0.4, gap=0.35)
    p.row("dumbbells", "left", 1.3, gap=0.4, most=2)
    nx, ny = max(1, int((p.wide - 2.2) // 1.5)), max(1, int((p.deep - 4.4) // 2.6))
    kinds = [("bike", "bike", "rower"), ("bike",), ("weights", "bike", "bike"), ("rower", "rower", "weights")][int(p.turn.integers(4))]
    for j in range(ny):
        kind = kinds[j % len(kinds)]
        n = max(1, int((p.wide - 2.2) / (PIECES[kind].size[0] + 0.55)))
        for i in range(n):
            p.put(kind, p.x0 + 1.3 + (p.wide - 1.9) * (i + 0.5) / n, p.y0 + 1.6 + (p.deep - 4.2) * (j + 0.5) / ny, 0)
    p.spot("kettlebells"), p.spot("soft_mats"), p.spot("standing_fan"), p.spot("fountain")


def dance(p: Place) -> None:
    """A mirror along a wall, music, and what dancers leave: bags, mats, a pile of chairs."""
    looking_glass(p)
    p.row("bench", "far", 0.4, most=2, gap=0.6)
    p.spot("amplifier"), p.spot("soft_mats"), p.spot("chair_stack"), p.spot("standing_fan"), p.spot("lockers")
    for _ in range(int(p.turn.integers(2, 6))):
        x, y = p.turn.uniform(p.x0 + 0.3, p.x1 - 0.3), p.pick([p.y0 + 0.25, p.y1 - 0.25])
        p.put(p.pick(["bag", "bag", "bottle"]), x, y, p.turn.uniform(0, 360), p.pick(BAGS))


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
    walls = {"left": (0, p.x0), "right": (0, p.x1), "door": (1, p.y0), "far": (1, p.y1)}
    doors = lambda s: sum(abs(d[0][walls[s][0]] - walls[s][1]) < 1.4 for d in p.doors)
    side = max(walls, key=lambda s: (p.wide if s in ("left", "right") else p.deep) + (3 if s == "far" else 0) - 100 * doors(s))
    P, Q, at, look = p.faced(side)
    deep = min(7.0, Q * 0.28)
    _stage(p, at, P, deep)
    p.put("canvas", *at(P / 2, 0.4), look + 180, scale=(2.2, 1, 1.6), z=0.0, loose=True)
    p.put("grand_piano", *at(P * 0.2, deep * 0.5), look + 180, z=0.9, loose=True)
    p.put("lectern", *at(P * 0.82, deep * 0.7), look + 180, z=0.9, loose=True)
    p.doors.append((np.array(at(P / 2, Q - 0.6)), (0, 0, 0, 0)))
    x0, y0 = at(0, 0)
    x1, y1 = at(P, deep + 1.4)
    ring = (min(x0, x1), min(y0, y1), max(x0, x1), max(y0, y1))  # nothing else on the stage
    for i in range(int(ring[0] // 2), int(ring[2] // 2) + 1):
        for j in range(int(ring[1] // 2), int(ring[3] // 2) + 1):
            p.near.setdefault((i, j), []).append(ring)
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


def atrium(p: Place) -> None:
    """A high hall to walk through: round seats, benches and plants far apart."""
    nx, ny = max(1, int(p.wide // 7.5)), max(1, int(p.deep // 7.5))
    for i in range(nx):
        for j in range(ny):
            x, y = p.x0 + p.wide * (i + 0.5) / nx, p.y0 + p.deep * (j + 0.5) / ny
            if (i + j) % 2:
                p.put("bench", x, y - 0.5) and p.put("bench", x, y + 0.5)
                p.put("plant", x + 1.3, y)
            elif min(p.wide, p.deep) > 5:
                p.put("ring_sofa", x, y, 0, p.style["cloth"])
    p.put("bins", p.x0 + 0.6, p.y0 + 0.3)


# ---------------------------------------------------------------- what people leave behind

BAGS = [(0.03, 0.035, 0.045), (0.05, 0.09, 0.20), (0.22, 0.23, 0.24), (0.28, 0.05, 0.045), (0.08, 0.15, 0.10), (0.34, 0.27, 0.17)]
CUPS = [(0.62, 0.62, 0.60), (0.06, 0.14, 0.32), (0.42, 0.10, 0.06), (0.52, 0.40, 0.12), (0.10, 0.28, 0.24), (0.05, 0.05, 0.055)]
WORK = ("papers", "books", "papers", "laptop", "mug", "drink", "bottle", "pens", "tissue", "desk_lamp")
MEAL = ("tray", "tray", "drink", "bottle")
BENCH = ("papers", "books", "bottle", "carton", "pens")
# Height of a table top, whether its users sit at -y (1), +y (-1) or both sides (0), what lies on it, and where.
TOP = {"desk": (0.742, 1, WORK, ((-0.52, 0.10), (0.52, 0.12), (0.48, -0.18), (-0.45, -0.16), (0.0, -0.17))),
       "table": (0.742, 0, WORK, ((-0.38, -0.14), (0.36, -0.12), (-0.33, 0.15), (0.38, 0.14))),
       "school_desk": (0.752, 1, ("papers", "books", "bottle", "papers", "drink"), ((0.0, 0.0),)),
       "lecture_table": (0.752, 1, ("papers", "books", "laptop", "bottle", "drink"), ((-0.52, 0.0), (0.0, 0.0), (0.52, 0.0))),
       "reading_table": (0.747, 0, WORK[:7], ((-0.6, -0.33), (0.6, -0.33), (-0.6, 0.33), (0.6, 0.33))),
       "round_table": (0.747, 0, WORK[:7], ((0.0, -0.30), (0.28, 0.12), (-0.28, 0.12))),
       "low_table": (0.422, 0, ("books", "mug", "drink", "papers", "tissue"), ((-0.16, 0.1), (0.2, -0.14))),
       "canteen_table": (0.742, 0, MEAL, ((-0.35, -0.18), (0.35, -0.18), (-0.35, 0.18), (0.35, 0.18))),
       "dining_table": (0.742, 0, ("mug", "tray", "tissue", "mug"), ((-0.3, -0.2), (0.3, 0.2), (0.0, 0.05))),
       "loft_bed": (0.742, -1, WORK, ((-0.68, -0.22), (-0.35, -0.04), (0.08, -0.22))),
       "lab_bench": (0.902, -1, BENCH, ((-0.55, 0.12), (0.1, 0.15), (0.62, 0.1))),
       "lab_island": (0.902, 0, BENCH, ((-0.8, -0.45), (0.1, -0.48), (0.75, 0.45), (-0.2, 0.48))),
       "workbench": (0.852, 1, ("papers", "carton", "bottle"), ((-0.45, 0.2), (0.25, -0.2))),
       "counter": (1.072, 1, ("papers", "pens", "books", "tissue"), ((-0.8, 0.02), (0.75, 0.05))),
       "bedside": (0.482, 1, ("mug", "books"), ((-0.14, 0.13),)),
       "bookcase": (1.952, 1, ("carton", "books"), ((-0.18, 0.0),)),
       "cabinet": (1.822, 1, ("carton", "carton"), ((-0.18, 0.0), (0.24, 0.0)))}
# How much lies about: on a table's places, bags and coats at its chairs.
USED = {"classroom": (0.10, 0.05), "lecture": (0.08, 0.04), "computer": (0.10, 0.06), "graduate": (0.60, 0.30), "office": (0.60, 0.25), "admin": (0.55, 0.22), "dorm": (0.75, 0.35),
        "study": (0.28, 0.16), "stacks": (0.22, 0.14), "reading": (0.26, 0.16), "commons": (0.34, 0.18), "periodicals": (0.22, 0.12), "canteen": (0.20, 0.0), "cafe": (0.40, 0.12), "club": (0.60, 0.30),
        "terminals": (0.18, 0.14), "brink": (0.26, 0.16), "media": (0.3, 0.1), "carrel": (0.7, 0.3), "lab": (0.45, 0.10), "wetlab": (0.45, 0.05), "meeting": (0.14, 0.05), "seminar": (0.14, 0.05), "dining": (0.45, 0.05), "bedroom": (0.5, 0.1), "guest": (0.4, 0.05)}
for _kind, _all in VARIANTS.items():
    TOP.update({k: TOP[_kind] for k in _all if _kind in TOP})
# One room of every storey holds something that nobody expects there.
RARE = ["arcade", "robot", "telescope", "skeleton", "bicycle", "sleeping_bag", "foosball", "piano", "trophy_case", "tent", "drum_kit", "fish_shelf", "easel", "arcade", "suitcase", "rower", "optical_table", "bicycle"]
OPEN = {"office", "graduate", "club", "lounge", "dorm", "lab", "study", "storage", "meeting", "computer", "seminar", "admin", "commons", "guest", "workshop", "music"}
SEAT = {"slat_chair": 1.0, "chair": 1.0, "office_chair": 1.13, "oak_chair": 0.86}  # how much higher a coat hangs


def lived(p: Place, kind: str = "") -> None:
    """Things on tables and shelves, coats and bags, chairs that nobody has pushed back, a basket and umbrellas."""
    turn, kind = p.turn, kind or p.room.kind
    lot, coats = USED.get(kind, (0.3, 0.06))
    extra: list[tuple] = []

    def add(what, x, y, z, angle, colour=(1, 1, 1), stretch=1.0):
        extra.append(((what, float(x), float(y), float(z), float(angle), 1, 1, stretch, *p.tone(what, colour)), None, 0.0))

    solid = [b for _, b, tall in p.items if b is not None and tall > 0.3]
    for k, (item, ring, tall) in enumerate(p.items):
        if not item:
            continue
        what, x, y, z, angle, sx, sy, sz, *colour = item
        c, s = np.cos(angle), np.sin(angle)
        if what in SEAT and z < 0.05:
            pushed = turn.random()
            bend = turn.normal(0, 5) if pushed < 0.80 else turn.choice([-1, 1]) * turn.uniform(18, 55)
            back = turn.uniform(-0.03, 0.03) if pushed < 0.80 else -turn.uniform(0.05, 0.16)
            x, y, angle = x - s * back, y + c * back, angle + np.radians(bend)
            q = p._point((x, y))
            if not p.inside.contains(box(q[0] - 0.27, q[1] - 0.27, q[0] + 0.27, q[1] + 0.27)):
                x, y, angle = item[1], item[2], item[4]
            p.items[k] = ((what, float(x), float(y), z, float(angle), sx, sy, sz, *colour), ring, tall)
            c, s = np.cos(angle), np.sin(angle)
            if turn.random() < coats * 0.6:
                add("jacket", x, y, 0.0, angle, p.pick(CLOTH + BAGS), SEAT[what])
            if turn.random() < coats * 0.6:
                side = turn.choice([-1, 1]) * 0.42
                spot = np.array([x + c * side, y + s * side])
                q = p._point(spot)
                if p.inside.contains(box(q[0] - 0.2, q[1] - 0.2, q[0] + 0.2, q[1] + 0.2)) and not any(b[0] - 0.2 < q[0] < b[2] + 0.2 and b[1] - 0.2 < q[1] < b[3] + 0.2 for b in solid):
                    add("bag", *spot, 0.0, turn.uniform(0, 2 * np.pi), p.pick(BAGS))
                elif turn.random() < 0.5 and not any(e[0][0] == "jacket" and e[0][1] == x for e in extra):
                    add("bag", x + s * 0.02, y - c * 0.02, 0.47 if what == "chair" else 0.52, angle + np.pi, p.pick(BAGS))
            continue
        if what not in TOP or z > 0.05:
            continue
        high, user, things, spots = TOP[what]
        things = (*things, *p.things * 2) if what != "cabinet" else things
        above = 0.25 if what in ("bookcase", "cabinet") else 1.0
        if high * sz + 0.3 > p.high:
            continue
        taken = [(i[1], i[2], 0.30) for i, r, _ in p.items if i and r is None and 0.3 < i[3] < 1.3 and abs(i[1] - x) + abs(i[2] - y) < 2.0]
        for u, v in spots:
            if turn.random() > lot * above:
                continue
            thing = things[int(turn.integers(len(things)))]
            u, v = (u + turn.uniform(-0.04, 0.04)) * sx, (v + turn.uniform(-0.03, 0.03)) * sy
            q = x + c * u - s * v, y + s * u + c * v
            half = max(PIECES[thing].size) / 2
            if any(np.hypot(q[0] - a, q[1] - b) < half + r - 0.02 for a, b, r in taken):
                continue
            taken.append((*q, half))
            toward = np.pi if user == -1 or user == 0 and v > 0 else 0.0
            add(thing, *q, high * sz, angle + toward + np.radians(turn.normal(0, 9)), p.pick(CUPS))
    p.items += extra
    if kind in ("graduate", "office", "admin", "dorm", "classroom", "computer", "meeting", "lab", "clinic", "club", "study", "guest", "bedroom", "lecture"):
        for x, y in ((p.x1 - 0.17, p.y0 + 0.17), (p.x0 + 0.17, p.y0 + 0.17), (p.x1 - 0.17, p.y1 - 0.17), (p.x0 + 0.17, p.y1 - 0.17)):
            if p.put("basket", x, y):
                break
        if kind not in ("clinic", "bedroom", "guest") and p.chance(0.4):
            for x, y in ((p.x0 + 0.23, p.y0 + 0.23), (p.x1 - 0.23, p.y0 + 0.23)):
                if p.put("umbrellas", x, y):
                    break
    if kind in ("storage", "store", "workshop", "club", "graduate") and p.chance(0.8):
        for _ in range(3):
            x, y = turn.uniform(p.x0 + 0.3, p.x1 - 0.3), p.pick([p.y0 + 0.2, p.y1 - 0.2])
            if p.put("carton", x, y) and p.chance(0.5):
                p.put("carton", x + turn.uniform(-0.04, 0.04), y, z=0.272, loose=True)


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
                shown = p.pick(NOTICES) if kind == "notice_board" else kind
                p.items.append(((shown, *map(float, c), 0.0, float(np.arctan2(n[1], n[0]) - np.pi / 2), 1, 1, 1, 1, 1, 1), None, 0.0))
                p.storey.stand.append((c, u, n, size[0] / 2, size[1] / 2, PIECES[kind].tall))
                last.setdefault(kind, []).append(c)
                placed.append(c)
    for way in level.ways:
        if way.style == "lift" and level.rooms[way.rooms[0]] is p.room:
            n = -level.rooms[way.rooms[1]].shaft.along
            for part in ("lift_door", "lift_cabin"):
                p.items.append(((part, *map(float, way.place + n * 0.09), 0.0, float(np.arctan2(n[1], n[0]) - np.pi / 2), 1, 1, 1, 1, 1, 1), None, 0.0))


# Large rooms that are furnished rectangle by rectangle.
SPREAD = {"stacks", "reading", "commons", "periodicals", "library_desk", "canteen", "parking", "exhibition", "terminals", "media", "study", "lounge", "lobby", "atrium", "outlook"}
ALIAS = {"study": study, "seminar": meeting, "meeting": meeting, "lobby": lobby, "store": storage, "stairs": None, "lift": None,
         "books": _books, "copies": _copies, "hair": _hair, "gifts": _gifts, "flowers": _flowers, "drinks": _drinks, "market": _store}  # shops without walls, for zones


for _path in sorted(Path(__file__).parent.glob("places_*.py")):  # rooms that only one campus has: ROOMS and KINDS as in programme.py, MAKE = {kind: function(place)}
    _own = import_module(f".{_path.stem}", __package__)
    programme.ROOMS.update(getattr(_own, "ROOMS", {}))
    programme.KINDS.update(getattr(_own, "KINDS", {}))
    ALIAS.update(getattr(_own, "MAKE", {}))
    SPREAD.update(getattr(_own, "SPREAD", ()))


def furnish(storey, turn: np.random.Generator, style: dict) -> list[tuple]:
    """All pieces of a storey as (kind, x, y, z, turn, scale x3, colour x3). Notes in storey.stand what blocks the way."""
    result = []

    def keep(place: Place) -> None:
        for item, ring, tall in place.items:
            if not item:
                continue
            result.append(item)
            if tall > 0.3 and ring is not None:
                c = place.o + place.u * (ring[0] + ring[2]) / 2 + place.n * (ring[1] + ring[3]) / 2
                storey.stand.append((c, place.u, place.n, (ring[2] - ring[0]) / 2, (ring[3] - ring[1]) / 2, tall))

    ripe = [i for i, room in enumerate(storey.level.rooms) if room.kind in OPEN and not storey.inner[i].is_empty]
    rare = ripe[int(turn.integers(len(ripe)))] if len(ripe) > 3 else -1
    for i, room in enumerate(storey.level.rooms):
        if storey.inner[i].is_empty or room.kind in ("stairs", "lift"):
            continue
        make = ALIAS.get(room.kind, globals().get(room.kind))
        if make is None:
            continue
        zones = _zones(storey, i, turn, style) if room.group == "hall" else []
        for place, kind in zones:
            pillars(place)
            for k in range(len(place.spaces)):
                place.settle(k)
                (ALIAS.get(kind) or globals()[kind])(place)
            lived(place, kind)
            fit(place, kind)
            keep(place)
        if zones:
            continue
        place = Place(storey, i, turn, style, several=room.group == "hall" and room.kind in SPREAD)
        if room.kind in SPREAD and room.group == "hall":
            pillars(place)
        for k in range(len(place.spaces)):
            place.settle(k)
            make(place)
        if room.group == "room":
            _rest(place)
        if i == rare:
            for k in turn.permutation(len(RARE)):
                if place.spot(RARE[k], place.pick(PAINTS)):
                    break
        if room.kind != "corridor":
            place.connect()
            lived(place)
        fit(place, room.kind)
        keep(place)
    for sign in storey.signs:  # the plates below the numbers of the rooms
        face, long = np.asarray(sign["face"], float), max(0.25, 0.045 * len(sign["words"]) + 0.05)
        at = np.asarray(sign["at"][:2]) - face * 0.014
        result.append(("door_plate", float(at[0]), float(at[1]), 0.0, float(np.arctan2(face[1], face[0]) - np.pi / 2), long / 0.34, 1, 1, *style["plate"]))
    return result


def _rest(p: Place) -> None:
    """What the largest rectangle of a room with corners leaves over is not left empty."""
    kind = p.room.kind
    if kind in ("toilet", "shower", "carrel", "guard", "bath") or p.part:
        return
    first = p.spaces[0]
    more = fill(p.shape.difference(box(*first).buffer(0.4, join_style="mitre")), 1.9, 1.6, 2, merge=0.2, full=0.96, fresh=True)
    for ring in more:
        p.spaces.append(ring)
        p.settle(len(p.spaces) - 1)
        x, y = (p.x0 + p.x1) / 2, (p.y0 + p.y1) / 2
        if kind in ("lab", "wetlab", "cleanlab", "workshop", "storage", "plant", "kitchen"):
            for side in ("left", "far", "right"):
                p.row(p.pick(["store_shelf", "cabinet", "store_shelf"]), side, 0.1, most=3)
        elif min(p.wide, p.deep) > 2.4 and p.chance(0.6):
            _round(p, x, y)
        elif p.put("low_table", x, y):
            for side in ("left", "right", "far", "door"):
                if p.against("sofa", side, p.edge(side) / 2, p.pick(CLOTH)):
                    break
        p.row("bookcase", p.pick(["left", "right"]), 0.1, most=2) if kind != "dorm" else None
        p.spot("plant")
    p.settle(0)


def _zones(storey, i: int, turn: np.random.Generator, style: dict) -> list[Place]:
    """The parts of a large room that a house asks for: zones = (dict(level, kind, ring in metres of the builder), ...).
    Instead of a ring, share = (x0, x1, y0, y1) cuts them out of the floor of the hall, 0 to 1 in the directions of the house."""
    result, rest = [], storey.inner[i]
    x0, y0, x1, y1 = rest.bounds
    for zone in storey.house.spec["_zones"]:
        if zone["level"] != storey.level.index:
            continue
        if "share" in zone:
            a, b, c, d = zone["share"]
            ring = box(x0 + (x1 - x0) * a, y0 + (y1 - y0) * c, x0 + (x1 - x0) * b, y0 + (y1 - y0) * d)
        else:
            ring = storey.house.local_shape(Polygon(zone["ring"]))
        part = whole(ring.intersection(rest), 6.0)
        if part and part[0].area > 0.4 * ring.intersection(storey.level.shape).area:  # a zone that only touches this hall belongs to the next one
            result.append((Place(storey, i, turn, {**style, **zone.get("style", {})}, part[0], several=zone["kind"] in SPREAD), zone["kind"]))
            rest = rest.difference(part[0].buffer(0.3, join_style="mitre"))
    return result


def style_of(house, turn: np.random.Generator) -> dict:
    """One set of colours for a house, so that its rooms belong together."""
    pick = lambda options: options[int(turn.integers(len(options)))]
    return {"seat": pick(SEATS), "cloth": pick(CLOTH), "top": pick(TOPS), "black": bool(turn.random() < 0.4), "fans": bool(turn.random() < 0.5), "shade": pick(SHADES), "plate": pick(PLATES)}
