"""Turn a plan into surfaces: floors, walls with doors and windows, ceilings, stairs, and a simpler set of faces to walk on.

Every room is a closed box seen from within, so nothing of the neighbour or of the outer wall shows through.
Positions are metres of the house, x and y level, z up, 0 at the floor of the storey.
A vertex carries its colour with the number of the material, and its normal. How light falls is told by light.py.
"""

from __future__ import annotations

import zlib

import numpy as np
from shapely.geometry import Point, Polygon
from shapely.geometry.polygon import orient

from . import light, prints
from .house import HALF, House, whole
from .plan import PARAPET, TREAD, Level, Room, Shaft, Way
from .programme import ROOMS

# Must match the list in godot/shaders/indoors.gdshader.
MATERIALS = ("paint", "band", "wall_tiles", "terrazzo", "tiles", "tiles_warm", "vinyl", "carpet", "wood", "epoxy", "concrete", "rubber", "grid", "panel", "metal", "lamp", "timber", "acoustic", "court", "water", "gloss", "stone", "planks", "slats", "print", "cloth", "mirror")
WALL, CEILING, FRAME, STEEL = (0.60, 0.59, 0.555), (0.66, 0.66, 0.64), (0.30, 0.31, 0.32), (0.42, 0.43, 0.44)
FLOORS = {"terrazzo": (0.34, 0.325, 0.295), "tiles": (0.42, 0.42, 0.405), "tiles_warm": (0.47, 0.42, 0.34), "vinyl": (0.36, 0.37, 0.365), "carpet": (0.085, 0.105, 0.135), "wood": (0.36, 0.215, 0.105),
          "epoxy": (0.17, 0.26, 0.225), "concrete": (0.26, 0.255, 0.24), "rubber": (0.045, 0.047, 0.05), "court": (0.05, 0.15, 0.09), "stone": (0.40, 0.385, 0.36), "planks": (0.115, 0.112, 0.108), "slate": (0.075, 0.073, 0.072), "grey_tiles": (0.135, 0.140, 0.145), "lino": (0.475, 0.41, 0.315), "mosaic": (0.20, 0.225, 0.235)}
LAID = {"slate": "stone", "grey_tiles": "tiles", "lino": "vinyl", "mosaic": "wall_tiles"}  # floors that borrow a material
BRICK = (0.225, 0.150, 0.100)
WALLS = [(0.60, 0.545, 0.44), WALL, (0.62, 0.585, 0.50), (0.54, 0.575, 0.52), (0.585, 0.59, 0.60)]  # every house has been painted in its own white
CLEAN = {"library", "cleanroom", "computing", "museum", "sports", "theatre"}  # these in a plain one
FRAMES = [(0.035, 0.034, 0.033), (0.035, 0.034, 0.033), (0.14, 0.085, 0.05), FRAME]
ACCENTS = [(0.30, 0.38, 0.36), (0.44, 0.22, 0.13), (0.14, 0.23, 0.33), (0.50, 0.38, 0.14), (0.24, 0.31, 0.20), (0.33, 0.31, 0.29), (0.42, 0.30, 0.30)]
COSY = {"lounge", "cafe", "coffee", "club", "meeting", "study", "music", "art", "guest", "graduate"}  # rooms in which people paint one wall
SLAB = 0.45  # from a ceiling to the floor above


class Sheet:
    """Faces with the numbers that the shader wants."""

    shows = ""  # what a piece shows of the printed sheet, if its place chooses it

    def __init__(self) -> None:
        self.parts: list[tuple] = []
        self.solid: list[np.ndarray] = []

    def add(self, points, faces, colour, material: str, tint: float = 0.0) -> None:
        """Faces run counter-clockwise seen from the side that shows. tint marks what takes the colour of its place."""
        v, f = np.asarray(points, float).reshape(-1, 3), np.asarray(faces, int).reshape(-1, 3)
        if not len(f):
            return
        corner = v[f]
        (ax, ay, az), (bx, by, bz) = (corner[:, 1] - corner[:, 0]).T, (corner[:, 2] - corner[:, 0]).T
        normal = np.array([ay * bz - az * by, az * bx - ax * bz, ax * by - ay * bx]).T  # np.cross takes four times as long on a few faces
        size = np.sqrt((normal * normal).sum(1))
        keep = size > 1e-8
        if not keep.any():
            return
        normal = np.repeat((normal[keep] / size[keep, None])[:, None], 3, 1)
        paint = np.array([*colour, (MATERIALS.index(material) + 0.5) / 32.0])
        self.parts.append((corner[keep].reshape(-1, 3), normal.reshape(-1, 3), np.full(keep.sum() * 3, float(tint)), np.broadcast_to(paint, (keep.sum() * 3, 4))))

    def quad(self, a, b, c, d, colour, material, tint: float = 0.0, solid: bool = False) -> None:
        self.add([a, b, c, d], [[0, 1, 2], [0, 2, 3]], colour, material, tint)
        if solid:
            self.block([a, b, c, d])

    def smooth(self, points, normals, faces, colour, material: str, tint: float = 0.0) -> None:
        """Faces whose corners have normals of their own, so that few of them look bent."""
        v, n, f = np.asarray(points, float).reshape(-1, 3), np.asarray(normals, float).reshape(-1, 3), np.asarray(faces, int).reshape(-1)
        n = n / np.maximum(np.linalg.norm(n, axis=1), 1e-9)[:, None]
        paint = np.array([*colour, (MATERIALS.index(material) + 0.5) / 32.0])
        self.parts.append((v[f], n[f], np.full(len(f), float(tint)), np.broadcast_to(paint, (len(f), 4))))

    def show(self, a, b, c, d, kind: str, k: int | None = None, how: str = "paper", part=(0.0, 1.0, 0.0, 1.0)) -> None:
        """A cell of the printed sheet (prints.py) on a face whose corners run from the lower left, seen from its front.

        Without k the place of a piece chooses the cell. part = (left, right, top, bottom) shows only a piece of it."""
        if k is None:
            self.shows = kind
        x, y, w, h = prints.cell(kind) if k is None else (*prints.CELLS[kind][k % len(prints.CELLS[kind])], *prints.KINDS[kind][:2])
        left, right, top, bottom = (round(v) for v in (x + w * part[0], x + w * part[1], y + h * part[2], y + h * part[3]))
        q = np.array([a, b, c, a, c, d], float)
        normal = np.cross(q[1] - q[0], q[2] - q[0])
        spot = np.array([(left, bottom), (right, bottom), (right, top), (left, bottom), (right, top), (left, top)], float) / 255
        corner = np.array([2, 3, 1, 2, 1, 0]) + {"paper": 0, "gloss": 128, "screen": 248}[how]  # 1: right, 2: bottom, so that the shader keeps off the edge of the cell
        paint = np.c_[spot**2, (corner / 255) ** 2, np.full(6, (MATERIALS.index("print") + 0.5) / 32.0)]
        self.parts.append((q, np.tile(normal / np.linalg.norm(normal), (6, 1)), np.full(6, 0.0 if k is not None else 1.0), paint))

    def basin(self, ring, z: float, deep: bool = False) -> None:
        """Water with lanes, or that of the reactor, 3.2 times as long as wide. ring runs along the first lane and back along the last. The shader draws the bottom: red says how far across a
        place is, green how far along, blue holds the width in decimetres, and in place of the normal stands the way across."""
        q = np.c_[np.asarray(ring, float), np.full(4, z)]
        if deep and np.cross((q[3] - q[0])[:2], (q[1] - q[0])[:2]) > 0:  # the shader takes the way along for the right hand of the way across
            q = q[[3, 2, 1, 0]]
        across = q[3] - q[0]
        width = np.linalg.norm(across)
        spots = np.array([(0, 0), (0, 1), (1, 1), (1, 0)], float)
        k = [0, 1, 2, 0, 2, 3] if np.cross(q[1] - q[0], q[2] - q[0])[2] > 0 else [0, 2, 1, 0, 3, 2]
        paint = np.c_[spots, np.full(4, 0.0 if deep else (width * 10 / 255) ** 2), np.full(4, (MATERIALS.index("water") + 0.5) / 32.0)][k]
        self.parts.append((q[k], np.tile(across / (20 if deep else width), (6, 1)), np.zeros(6), paint))

    def block(self, quad) -> None:
        """A face that stops the player and does not show."""
        q = np.asarray(quad, float)
        self.solid.append(q[[0, 1, 2]])
        self.solid.append(q[[0, 2, 3]])

    def wall(self, a, b, z0: float, z1: float) -> None:
        """An upright barrier that stops from both sides."""
        q = [(*a, z0), (*b, z0), (*b, z1), (*a, z1)]
        self.block(q)
        self.block(q[::-1])

    def box(self, low, high, colour, material, tint: float = 0.0, frame=None, sides="xXyYzZ", solid: bool = False) -> None:
        """A block between two corners. frame = (origin, x axis, y axis) places it."""
        (x0, y0, z0), (x1, y1, z1) = low, high
        p = np.array([[x0, y0, z0], [x1, y0, z0], [x1, y1, z0], [x0, y1, z0], [x0, y0, z1], [x1, y0, z1], [x1, y1, z1], [x0, y1, z1]], float)
        if frame is not None:
            o, u, v = (np.asarray(k, float) for k in frame)
            flat = o + p[:, :1] * u + p[:, 1:2] * v
            p = np.c_[flat, p[:, 2]]
        quads = {"y": (0, 1, 5, 4), "X": (1, 2, 6, 5), "Y": (2, 3, 7, 6), "x": (3, 0, 4, 7), "Z": (4, 5, 6, 7), "z": (3, 2, 1, 0)}
        flip = frame is not None and np.cross(np.asarray(frame[1], float), np.asarray(frame[2], float)) < 0
        for s in sides:
            q = quads[s][::-1] if flip else quads[s]
            self.quad(*p[list(q)], colour, material, tint, solid=solid)

    def arrays(self, steps: int = 512) -> dict[str, np.ndarray]:
        """Vertices without repeats, and the triangles that use them. Turned to the axes of the game: y up, -z north.

        A vertex is its place in steps of a metre, the colour with the material in its alpha, and the normal with the mark of what takes a colour.
        """
        if not self.parts:
            return {}
        v, n, mark, c = (np.concatenate([p[i] for p in self.parts]) for i in range(4))
        place = np.round(np.stack([v[:, 0], v[:, 2], -v[:, 1]], 1) * steps).astype(np.int32)  # 2 mm pack well
        tint = np.round(np.clip(np.c_[np.sqrt(c[:, :3]), c[:, 3]], 0, 1) * 255).astype(np.int32)  # the root keeps dark tones apart
        way = np.round(np.stack([n[:, 0], n[:, 2], -n[:, 1], np.clip(mark, 0, 1)], 1) * 127).astype(np.int32)
        unique, index = np.unique(np.concatenate([place, tint, way], 1), axis=0, return_inverse=True)
        return {"vertex": (unique[:, :3] / steps).astype("<f4"), "colour": unique[:, 3:7].astype("u1"), "normal": unique[:, 7:11].astype("i1"), "index": index.reshape(-1, 3)[:, ::-1].reshape(-1).astype("<i4")}


def _cut(shape) -> np.ndarray:
    from shapely import constrained_delaunay_triangles
    parts = [np.asarray(orient(t).exterior.coords)[:3, :2] for t in constrained_delaunay_triangles(shape).geoms]
    return np.concatenate(parts) if parts else np.zeros((0, 2))


def flat(sheet: Sheet, shape, z: float, colour, material: str, up: bool, solid: bool = False) -> None:
    for part in whole(shape, 0.005):
        p = _cut(part)
        if not len(p):
            continue
        faces = np.arange(len(p)).reshape(-1, 3)
        sheet.add(np.c_[p, np.full(len(p), z)], faces if up else faces[:, ::-1], colour, material)
        if solid:
            sheet.solid.extend(np.c_[p, np.full(len(p), z)].reshape(-1, 3, 3) if up else np.c_[p, np.full(len(p), z)].reshape(-1, 3, 3)[:, ::-1])


def holes(length: float, z0: float, z1: float, openings: list[tuple]) -> list[tuple]:
    """What is left of a rectangle (0..length, z0..z1) around openings (s0, s1, low, high), as rectangles."""
    cuts = sorted({0.0, length, *(np.clip(v, 0, length) for o in openings for v in o[:2])})
    result = []
    for s0, s1 in zip(cuts[:-1], cuts[1:]):
        if s1 - s0 < 1e-4:
            continue
        middle, at = (s0 + s1) / 2, z0
        for low, high in sorted((o[2], o[3]) for o in openings if o[0] < middle < o[1]):
            if low > at + 1e-4:
                result.append((s0, s1, at, min(low, z1)))
            at = max(at, high)
        if at < z1 - 1e-4:
            result.append((s0, s1, at, z1))
    # Neighbours of the same height become one.
    joined = []
    for r in result:
        for k, q in enumerate(joined):
            if abs(q[1] - r[0]) < 1e-4 and abs(q[2] - r[2]) < 1e-4 and abs(q[3] - r[3]) < 1e-4:
                joined[k] = (q[0], r[1], q[2], q[3])
                break
        else:
            joined.append(r)
    return joined


class Windows:
    """The openings of the facade in metres of the house, to be found from the inner walls."""

    def __init__(self, house: House):
        self.depth = house.depth
        rows = []
        for side in house.sides:
            if not len(side.windows):
                continue
            a, b = house.local(side.a), house.local(side.b)
            rows.append((a, (b - a) / max(np.hypot(*(b - a)), 1e-9), side.windows, side.depth))
        self.rows = rows
        self.a = np.array([r[0] for r in rows]).reshape(-1, 2)
        self.u = np.array([r[1] for r in rows]).reshape(-1, 2)

    def along(self, a: np.ndarray, b: np.ndarray, low: float, high: float) -> list[tuple]:
        """Windows behind an inner wall a -> b with the room on its left, as (s0, s1, z0, z1, distance to the glass). Heights above the sea."""
        if not len(self.rows):
            return []
        long = float(np.hypot(*(b - a)))
        u = (b - a) / long
        n = np.array([u[1], -u[0]])  # out of the room
        middle = (a + b) / 2
        same = (self.u @ u > 0.998) & (np.abs((self.a - middle) @ n - self.depth) < 0.22)
        found = []
        for k in np.flatnonzero(same):
            start, v, windows, depth = self.rows[k]
            t = (start - a) @ u
            for s0, s1, z0, z1 in windows:
                p, q = max(t + s0, 0.05), min(t + s1, long - 0.05)
                r, s = max(z0, low), min(z1, high)
                if q - p > 0.22 and s - r > 0.2:
                    found.append((p, q, r, s, self.depth - depth))
        return found


def ceiling_of(room: Room, level: Level, tops: list[float]) -> float:
    """Height of the ceiling above the floor."""
    if room.group == "lift":
        return 2.35
    if room.group == "hall" and room.tall > 1 or room.kind in ("court", "badminton", "pool", "tennis", "theatre", "hallroom", "store") and level.high > 4.4:
        return room.tall * level.high - 0.35
    usual = 2.55 if ROOMS[room.kind].get("ceiling") == "panel" else 2.75 if room.group == "corridor" else 3.0
    most = level.high - SLAB + (0.1 if level.high < 3.3 else 0.0)
    need = max(tops) + 0.06 if tops else 0.0
    return min(max(usual, need), most)


class Storey:
    """Builds one storey: a sheet of faces, and lists of what stands or hangs in it."""

    def __init__(self, house: House, level: Level, windows: Windows, accent):
        self.house, self.level, self.windows = house, level, windows
        self.sheet = Sheet()
        self.leaves: list[tuple] = []  # hinge x, y, direction of the closed leaf, width, side to which it opens, kind
        self.lamps: list[tuple] = []  # x, y, z, piece, turn
        self.signs: list[dict] = []
        self.inner: list[Polygon] = []
        self.high: list[float] = []
        self.lit: list = []
        self.glass: list = []  # the windows of every room: two ends, from and to a height above the floor
        self.sills: list = []  # how far behind the wall the glass of these windows is
        self.accent = accent
        k = zlib.crc32(house.key.encode())
        self.paint = WALL if house.kind in CLEAN else WALLS[k % len(WALLS)]
        self.frame = FRAMES[k // 7 % len(FRAMES)]
        self.marks: list[tuple] = []  # lines painted on floors: corners, colour
        self.clear: list[tuple] = []  # the glass of windows, as the room sees it: two corners
        self.panes: list[tuple] = []  # mirrors: two ends, low, high
        self.packs: dict[tuple, list] = {}  # prints that this storey has not shown yet
        self.stand: list[tuple] = []  # what blocks the way: middle, its two directions, half sizes, height
        for i, room in enumerate(level.rooms):
            self._room(i, room)
        for way in level.ways:
            self._way(way)

    # -------------------------------------------------------- rooms

    def _room(self, i: int, room: Room) -> None:
        level, look = self.level, self.look(room)
        shapes = whole(room.shape.buffer(-HALF, join_style="mitre"), 0.3)
        inner = shapes[0] if shapes else Polygon()
        if room.group == "lift":
            inner = self._cabin(room) if any(w.style == "lift" and level.rooms[w.rooms[1]] is room for w in level.ways) else Polygon()
        self.inner.append(inner)
        if inner.is_empty:
            self.high.append(0.0)
            self.lit.append([])
            self.glass.append([])
            self.sills.append([])
            return
        ways = [w for w in level.ways if i in w.rooms]
        edges, tops = [], []
        for ring in (inner.exterior, *inner.interiors):
            p = np.asarray(ring.coords)[:, :2]
            for a, b in zip(p[:-1], p[1:]):
                if np.hypot(*(b - a)) > 1e-3:
                    found = [] if room.group == "lift" else self.windows.along(a, b, level.z + 0.02, level.z + room.tall * level.high - 0.4) if room.group != "stairs" else self.windows.along(a, b, level.z + 0.02, level.z + level.high - 0.02)
                    edges.append((a, b, found))
                    tops += [w[3] - level.z for w in found]
        shaft = room.shaft if room.group == "stairs" else None
        high = ceiling_of(room, level, [t for t in tops if t < level.high - 0.3] if room.tall == 1 else tops)
        open_above = shaft is not None and level.index < shaft.high
        wall_high = level.high if open_above else high
        self.high.append(high)
        lit = [(a, b) for a, b, found in edges if found]
        self.lit.append(lit)
        self.glass.append([(a + (b - a) * s0 / np.hypot(*(b - a)), a + (b - a) * s1 / np.hypot(*(b - a)), z0 - level.z, z1 - level.z) for a, b, found in edges for s0, s1, z0, z1, _ in found])
        self.sills.append([w[4] for _, _, found in edges for w in found])
        floor = look.get("floor", "terrazzo")
        colour = room.__dict__.get("floor_colour") or FLOORS[floor]
        material = LAID.get(floor, floor)
        wall, tint = ("wall_tiles", (0.62, 0.63, 0.62)) if look.get("wall") == "tiles" else ("wall_tiles", BRICK) if look.get("wall") == "brick" else ("band" if look.get("band") else "paint", look.get("paint", self.paint))
        if room.kind in ("theatre", "auditorium"):
            wall, tint = "timber", (0.30, 0.17, 0.09)
        elif room.group == "lift":
            wall, tint = "metal", (0.40, 0.40, 0.39)
        ground = inner
        if shaft is not None and level.index > shaft.low:
            ground = self._landing(shaft, inner)
        flat(self.sheet, ground, 0.0, colour, material, True, solid=True)
        roof = {"truss": "panel", "louvres": "cloth"}.get(look.get("ceiling", "paint"), look.get("ceiling", "paint"))
        top = inner if not open_above else self._landing(shaft, inner)
        shade = {"concrete": (0.40, 0.40, 0.39), "slats": (0.11, 0.058, 0.032), "cloth": (0.80, 0.83, 0.85)}.get(roof, CEILING)
        pool = light.skylights(self.house, level).intersection(top)
        if not pool.is_empty:
            flat(self.sheet, pool, high, (0.98, 0.98, 0.96), "cloth", False)  # the shader knows skylights by their white
            top = top.difference(pool)
        flat(self.sheet, top, high, shade, roof, False)
        if open_above:  # the edge of the landing above
            p, q = self._edge(shaft, inner)
            self.sheet.quad((*q, high), (*p, high), (*p, level.high), (*q, level.high), CEILING, "paint")
        bright = zlib.crc32(f"{self.house.key}{level.index} {i}".encode())
        bare = [k for k, (_, _, found) in enumerate(edges) if not found] if room.kind in COSY and wall == "paint" and bright % 3 == 0 and not look.get("plain") else []
        painted = max(bare, key=lambda k: np.hypot(*(edges[k][1] - edges[k][0])), default=-1)
        for k, (a, b, found) in enumerate(edges):
            self._wall(a, b, found, ways, i, wall_high, wall, ACCENTS[bright // 3 % len(ACCENTS)] if k == painted else tint)
        if shaft is not None:
            self._stairs(shaft)
        if room.kind != "stairs" or not open_above:
            self._lamps(room, inner, high)
        elif shaft is not None:
            o, u, v = self._frame(shaft)
            c = o + u * shaft.landing / 2 + v * (shaft.width / 2 - HALF)
            self.lamps.append((*c, high - 0.02, "batten_lamp", float(np.arctan2(v[1], v[0]))))

    def look(self, room: Room) -> dict:
        """What a room is made of. A house may have wishes of its own: looks = {kind or storey: dict(floor, ceiling, wall)}."""
        own = self.house.spec["_looks"]
        return {**ROOMS[room.kind], **(own.get(self.level.index, {}) if room.group == "hall" else {}), **own.get(room.kind, {})}

    def _wall(self, a, b, found: list, ways: list[Way], i: int, high: float, material: str, colour) -> None:
        long = float(np.hypot(*(b - a)))
        u = (b - a) / long
        n = np.array([u[1], -u[0]])
        z = self.level.z
        openings, gaps = [], []
        for w in ways:
            reach = self.house.depth if w.style == "entrance" else HALF
            gap = (w.place - a) @ n
            if abs(abs(w.along @ u) - 1) > 0.02 or not -0.12 < gap - reach < 0.6:
                continue
            s = (w.place - a) @ u
            s0, s1 = max(s - w.width / 2, 0.0), min(s + w.width / 2, long)
            if s1 - s0 < min(0.02, 0.5 * long):  # a wall may come in several pieces, and the door reaches over more than one
                continue
            openings.append((s0, s1, PARAPET if w.style == "view" else 0.0, min(w.high, high)))
            if w.style != "view":
                gaps.append((s0, s1, 0.0, min(w.high, high)))
        for place, along, width, low, top, door, _ in self.level.rooms[i].holes:
            s = (place - a) @ u
            if abs(along @ u) > 0.98 and -0.12 < (place - a) @ n - HALF < 0.6 and min(s + width / 2, long) - max(s - width / 2, 0.0) > min(0.02, 0.5 * long):
                openings.append((max(s - width / 2, 0.0), min(s + width / 2, long), low, min(top, high)))
                if door:
                    gaps.append(openings[-1])
        for s0, s1, z0, z1, deep in found:
            if any(s0 < o[1] and s1 > o[0] for o in gaps):  # a door takes the place of a window
                for part in _outside((s0, s1), [(o[0] - 0.05, o[1] + 0.05) for o in gaps]):
                    if part[1] - part[0] > 0.3:
                        openings.append((*part, z0 - z, z1 - z))
                        self._window(a, u, n, *part, z0 - z, min(z1 - z, high), deep)
                continue
            if z0 - z > high - 0.15:
                continue
            openings.append((s0, s1, z0 - z, min(z1 - z, high)))
            self._window(a, u, n, s0, s1, z0 - z, min(z1 - z, high), deep)
        rows = holes(long, 0.0, high, openings)
        at = lambda s, h: (*(a + u * s), h)
        for s0, s1, h0, h1 in rows:
            self.sheet.quad(at(s1, h0), at(s0, h0), at(s0, h1), at(s1, h1), colour, material)  # seen from the left of a -> b
        for s0, s1, h0, h1 in holes(long, 0.0, high, gaps):
            self.sheet.block([at(s1, h0), at(s0, h0), at(s0, h1), at(s1, h1)])

    def _window(self, a, u, n, s0, s1, z0, z1, deep) -> None:
        """The sides of a window opening and its frame. The glass itself belongs to the outer wall; what it throws back of the room is drawn from inside."""
        p, q = a + u * s0, a + u * s1
        r, s = p + n * deep, q + n * deep
        self.sheet.quad((*q, z0), (*p, z0), (*r, z0), (*s, z0), (0.5, 0.5, 0.48), "stone")
        self.sheet.quad((*p, z1), (*q, z1), (*s, z1), (*r, z1), self.paint, "paint")
        self.sheet.quad((*p, z0), (*p, z1), (*r, z1), (*r, z0), self.paint, "paint")
        self.sheet.quad((*q, z1), (*q, z0), (*s, z0), (*s, z1), self.paint, "paint")
        o, wide, w = r - n * 0.02, s1 - s0, 0.045
        self.clear.append((*s, z0, *r, z1))
        bar = lambda x0, x1, y0, y1: self.sheet.quad((*(o + u * x1), y0), (*(o + u * x0), y0), (*(o + u * x0), y1), (*(o + u * x1), y1), self.frame, "metal")
        bar(0, wide, z0, z0 + w)
        bar(0, wide, z1 - w, z1)
        count = max(1, round(wide / 1.25))
        for k in range(count + 1):
            x = np.clip(wide * k / count, w / 2, wide - w / 2)
            bar(x - w / 2, x + w / 2, z0 + w, z1 - w)
        if z1 - z0 > 1.7:
            bar(0, wide, z1 - 0.62, z1 - 0.62 + w)

    @staticmethod
    def _cabin(room: Room) -> Polygon:
        """The cabin of a lift, behind the wall with its doors."""
        s = room.shaft
        middle, deep = s.origin + s.across * s.width / 2, min(1.75, s.length - 3 * HALF)
        return orient(Polygon([middle + s.across * x + s.along * (HALF + y) for x, y in ((-0.9, 0), (0.9, 0), (0.9, deep), (-0.9, deep))]))

    # -------------------------------------------------------- doors

    def _way(self, way: Way) -> None:
        u = way.along
        i, j = way.rooms
        if way.style == "entrance":
            if self.level.roof:  # a steel door, which opens outwards
                out = way.place - np.asarray(self.level.shape.centroid.coords[0])
                n = np.array([-u[1], u[0]])
                n = n if n @ out > 0 else -n
                self.leaves.append((*(way.place - n * 0.16 - u * way.width / 2), float(np.arctan2(u[1], u[0])), way.width, 1.0 if np.cross(u, n) > 0 else -1.0, "steel"))
            return
        n = np.array([-u[1], u[0]])
        if way.style in ("view", "gallery"):
            self._hole(way, n if not self.level.rooms[i].shape.buffer(0.02).contains(Point(way.place + n * 0.3)) else -n)
            return
        if i >= 0 and j >= 0 and not self.inner[j].is_empty:  # n looks from the corridor into the room
            if (np.array(self.inner[j].representative_point().coords[0]) - way.place) @ n < 0 and self.level.rooms[j].shape.convex_hull.area < 1.2 * self.level.rooms[j].shape.area:
                n = -n
            elif not self.level.rooms[j].shape.buffer(0.02).contains(Point(way.place + n * 0.3)):
                n = -n
        half, high, c = way.width / 2, way.high, way.place
        a, b = c - u * half, c + u * half
        sheet = self.sheet
        floor = self._floor_look(i)
        # the threshold between two rooms
        ring = [a - n * HALF, b - n * HALF, b + n * HALF, a + n * HALF]
        flat(sheet, Polygon(ring), 0.0, *floor, True, solid=True)
        jamb = self.house.spec.get("style", {}).get("jamb", self.frame) if j >= 0 and self.level.rooms[j].kind == "dorm" else self.frame
        colour = jamb if way.style != "open" else self.paint
        material = "metal" if way.style != "open" else "paint"
        flat(sheet, Polygon(ring), high, colour, material, False)
        for p, side in ((a, u), (b, -u)):
            q = [(*(p - n * HALF), 0.0), (*(p + n * HALF), 0.0), (*(p + n * HALF), high), (*(p - n * HALF), high)]
            if np.cross(np.array(q[1][:2]) - q[0][:2], side) < 0:
                q = q[::-1]
            normal_ok = np.cross(np.subtract(q[1], q[0]), np.subtract(q[2], q[0]))[:2] @ side
            q = q if normal_ok > 0 else q[::-1]
            sheet.quad(*q, colour, material, solid=True)
        if way.style == "open":
            return
        if way.style == "lift":  # its frame belongs to the furniture
            for s in (-1, 1):
                self.leaves.append((*(c + u * s * half), float(np.arctan2(*(-u * s)[::-1])), half, 0.0, "lift"))
            self.signs.append({"at": [*(c + u * (half + 0.32) - n * (HALF + 0.02)), 1.62], "face": -n, "number": "", "words": self.level.rooms[j].label})
            return
        f = 0.055
        for s in (-1, 1):  # a frame on both faces of the wall
            o = c + n * s * (HALF + 0.012)
            for x0, x1, z0, z1 in ((-half - f, -half, 0, high + f), (half, half + f, 0, high + f), (-half, half, high, high + f)):
                q = [(*(o + u * x0), z0), (*(o + u * x1), z0), (*(o + u * x1), z1), (*(o + u * x0), z1)]
                normal = np.cross(np.subtract(q[1], q[0]), np.subtract(q[2], q[0]))[:2]
                sheet.quad(*(q if normal @ (n * s) > 0 else q[::-1]), jamb, "metal")
        kind = self._leaf(self.level.rooms[j]) if j >= 0 else "plain"
        if way.style == "double":
            self.leaves.append((*(c - u * half), float(np.arctan2(u[1], u[0])), half, 1.0 if np.cross(u, n) > 0 else -1.0, "glazed" if kind == "plain" else kind))
            self.leaves.append((*(c + u * half), float(np.arctan2(-u[1], -u[0])), half, -1.0 if np.cross(u, n) > 0 else 1.0, "glazed" if kind == "plain" else kind))
        else:
            self.leaves.append((*(c - u * half), float(np.arctan2(u[1], u[0])), way.width, 1.0 if np.cross(u, n) > 0 else -1.0, kind))
        room = self.level.rooms[j]
        if room.group in ("room", "hall", "toilet"):
            face = -n  # out into the corridor
            spot = c + u * (half + 0.32) * (1 if room.group != "toilet" else 1)
            self.signs.append({"at": [*(spot + face * (HALF + 0.02)), 1.62], "face": face, "number": room.number, "words": room.label})

    def _hole(self, way: Way, n) -> None:
        """The sides of an opening into a hall whose floor lies on a lower storey."""
        u, c, sheet, door = way.along, way.place, self.sheet, way.style == "gallery"
        a, b, low = c - u * way.width / 2, c + u * way.width / 2, 0.0 if door else PARAPET
        ring = [a - n * HALF, b - n * HALF, b + n * HALF, a + n * HALF]
        colour, material = (self.frame, "metal") if door else (self.paint, "paint")
        flat(sheet, Polygon(ring), low, *(self._floor_look(way.rooms[0]) if door else ((0.30, 0.20, 0.12), "timber")), True, solid=door)
        flat(sheet, Polygon(ring), way.high, colour, material, False)
        for p, side in ((a, u), (b, -u)):
            q = [(*(p - n * HALF), low), (*(p + n * HALF), low), (*(p + n * HALF), way.high), (*(p - n * HALF), way.high)]
            sheet.quad(*(q if np.cross(np.subtract(q[1], q[0]), np.subtract(q[2], q[0]))[:2] @ side > 0 else q[::-1]), colour, material, solid=door)
        if door:
            half = way.width / 2
            for s in (-1, 1):
                self.leaves.append((*(c + u * s * half), float(np.arctan2(*(-u * s)[::-1])), half, -s * (1.0 if np.cross(u, -n) > 0 else -1.0), "wood"))  # they open into the corridor, away from the seats

    def _leaf(self, room: Room) -> str:
        if room.kind == "dorm" and "door" in self.house.spec.get("style", {}):
            return self.house.spec["style"]["door"]
        return {"classroom": "glazed", "lecture": "glazed", "computer": "glazed", "lab": "glazed", "wetlab": "glazed", "cleanlab": "glazed", "workshop": "steel", "storage": "steel", "plant": "steel", "dorm": "wood", "guest": "wood", "toilet": "wood",
                "court": "steel", "store": "steel", "hallroom": "steel", "reactor": "steel", "control": "steel", "theatre": "wood", "auditorium": "wood", "bedroom": "wood", "bath": "wood"}.get(room.kind, "plain")

    def _floor_look(self, i: int) -> tuple:
        floor = self.look(self.level.rooms[i]).get("floor", "terrazzo") if i >= 0 else "terrazzo"
        return FLOORS[floor], LAID.get(floor, floor)

    # -------------------------------------------------------- lamps

    def _lamp(self, room: Room, high: float) -> str:
        """At home hangs a round one, under a bare ceiling a pair of tubes, and some houses have been fitted with flat ones since."""
        if high > 4.4:
            return "bay_lamp"
        if self.house.kind in ("house", "flats") or room.kind in ("guest", "bedroom", "bath"):
            return "dome_lamp"
        if room.kind == "dorm":
            return "batten_lamp"
        part = zlib.crc32(f"lamp{self.house.key}".encode()) % 3
        if self.look(room).get("ceiling", "paint") == "grid":
            return "flat_lamp" if part == 0 else "panel_lamp"
        return "panel_lamp" if part == 1 else "batten_lamp"

    def _lamps(self, room: Room, inner: Polygon, high: float) -> None:
        """Fittings in rows, about as many as the area needs."""
        from .plan import fill
        lamp = self._lamp(room, high)
        step = 5.5 if lamp == "bay_lamp" else 3.6 if room.group == "corridor" or lamp == "dome_lamp" else 3.0
        if room.group == "corridor":
            for line in self.level.lines:
                path = line.path.intersection(inner)
                for piece in getattr(path, "geoms", [path]):
                    if piece.geom_type != "LineString" or piece.length < 1.0:
                        continue
                    count = max(1, round(piece.length / step))
                    for k in range(count):
                        p, q = (np.array(piece.interpolate(np.clip((k + 0.5) / count * piece.length + d, 0, piece.length)).coords[0]) for d in (-0.2, 0.2))
                        self.lamps.append((*((p + q) / 2), high - 0.02, lamp, float(np.arctan2(*(q - p)[::-1])) - np.pi / 2))
            return
        for x0, y0, x1, y1 in fill(inner, 1.5, 0.9, 3 if inner.area < 300 else 9, merge=0.2, fresh=True):
            nx, ny = max(1, round((x1 - x0) / step)), max(1, round((y1 - y0) / step))
            if inner.area < 5 and self.lamps and x1 - x0 < 1.0:
                continue
            for i in range(nx):
                for j in range(ny):
                    self.lamps.append((x0 + (x1 - x0) * (i + 0.5) / nx, y0 + (y1 - y0) * (j + 0.5) / ny, high - 0.02, lamp, 0.0 if y1 - y0 > x1 - x0 else np.pi / 2))

    # -------------------------------------------------------- stairs

    @staticmethod
    def _frame(shaft: Shaft) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
        """Corner inside the walls, up the first flight, across."""
        return shaft.origin + shaft.along * HALF + shaft.across * HALF, shaft.along, shaft.across

    def _landing(self, shaft: Shaft, inner: Polygon) -> Polygon:
        o, u, v = self._frame(shaft)
        w, d = shaft.width, shaft.landing
        return inner.intersection(Polygon([o - v * 0.5 - u * 0.5, o + v * w - u * 0.5, o + v * w + u * d, o - v * 0.5 + u * d]))

    def _edge(self, shaft: Shaft, inner: Polygon) -> tuple:
        o, u, v = self._frame(shaft)
        return o + u * shaft.landing, o + u * shaft.landing + v * (shaft.width - 2 * HALF)

    def _stairs(self, shaft: Shaft) -> None:
        o, u, v = self._frame(shaft)
        sheet, level = self.sheet, self.level
        wide, long = shaft.width - 2 * HALF, shaft.length - 2 * HALF
        lane = (wide - 0.12) / 2
        at = lambda x, y, z: (*(o + u * y + v * x), z)
        turn = np.cross(v, u) > 0  # whether x, y, z of the stair is right-handed
        def quad(a, b, c, d, colour, material, solid=False):
            q = [a, b, c, d] if turn else [d, c, b, a]
            sheet.quad(*q, colour, material, solid=solid)
        step, tread = FLOORS["terrazzo"], "terrazzo"
        start = shaft.landing
        if level.index == shaft.high:
            if level.index > shaft.low:  # nothing leads further up: a rail along the edge
                self._rail(at, 0.0, wide - lane, start - 0.05, start - 0.05, 0.0, 0.0)
            return
        n = int(np.ceil(level.high / 0.172 / 2))
        rise, half = level.high / 2 / n, level.high / 2
        end = start + (n - 1) * TREAD
        # The first flight goes up along u, the second comes back beside it.
        for x0, x1, y0, sign, z0 in ((0.0, lane, start, 1, 0.0), (wide - lane, wide, end, -1, half)):
            for k in range(n):
                y, z = y0 + sign * k * TREAD, z0 + (k + 1) * rise
                if sign > 0:
                    quad(at(x0, y, z - rise), at(x1, y, z - rise), at(x1, y, z), at(x0, y, z), step, tread)
                    if k < n - 1:
                        quad(at(x0, y, z), at(x1, y, z), at(x1, y + TREAD, z), at(x0, y + TREAD, z), step, tread)
                        quad(at(x0, y, z - 0.004), at(x1, y, z - 0.004), at(x1, y - 0.001, z + 0.003), at(x0, y - 0.001, z + 0.003), (0.10, 0.10, 0.10), "rubber")
                else:
                    quad(at(x1, y, z - rise), at(x0, y, z - rise), at(x0, y, z), at(x1, y, z), step, tread)
                    if k < n - 1:
                        quad(at(x0, y - TREAD, z), at(x1, y - TREAD, z), at(x1, y, z), at(x0, y, z), step, tread)
            low, top = z0, z0 + half
            ya, yb = y0 - sign * TREAD, y0 + sign * (n - 1) * TREAD
            ramp = [at(x0, ya, low), at(x1, ya, low), at(x1, yb, top), at(x0, yb, top)]
            facing = np.cross(np.subtract(ramp[1], ramp[0]), np.subtract(ramp[2], ramp[0]))[2] > 0
            sheet.block(ramp if facing else ramp[::-1])
            # underside and the open side of the flight
            t = 0.24
            soffit = [at(x0, y0, low - 0.06), at(x1, y0, low - 0.06), at(x1, yb, top - t), at(x0, yb, top - t)]
            facing = np.cross(np.subtract(soffit[1], soffit[0]), np.subtract(soffit[2], soffit[0]))[2] < 0
            sheet.quad(*(soffit if facing else soffit[::-1]), CEILING, "paint")
            x = x1 if sign > 0 else x0
            for k in range(n):
                y, z = y0 + sign * k * TREAD, z0 + (k + 1) * rise
                far = y + sign * TREAD if k < n - 1 else y
                b0 = max(low - 0.06 + (half + 0.06 - t) * abs(y - y0) / max(abs(yb - y0), 1e-6), low if z0 == 0 else -9)
                b1 = max(low - 0.06 + (half + 0.06 - t) * abs(far - y0) / max(abs(yb - y0), 1e-6), low if z0 == 0 else -9)
                q = [at(x, y, b0), at(x, far, b1), at(x, far, z), at(x, y, z)]
                normal = np.cross(np.subtract(q[1], q[0]), np.subtract(q[2], q[0]))[:2] @ (v * (1 if sign > 0 else -1))
                sheet.quad(*(q if normal > 0 else q[::-1]), CEILING, "paint")
            self._rail(at, x - 0.05 if sign > 0 else x + 0.05, None, y0, yb, z0 + rise, top)
        # landing half way
        y1 = long
        quad(at(0, end, half), at(wide, end, half), at(wide, y1, half), at(0, y1, half), step, tread, solid=True)
        quad(at(0, y1, half - 0.24), at(wide, y1, half - 0.24), at(wide, end, half - 0.24), at(0, end, half - 0.24), CEILING, "paint")
        quad(at(lane, end, half - 0.24), at(wide - lane, end, half - 0.24), at(wide - lane, end, half), at(lane, end, half), CEILING, "paint")
        if level.index == shaft.low:  # the dead corner under the second flight is walled off
            x = wide - lane - 0.06
            quad(at(x, start, 0), at(wide, start, 0), at(wide, start, level.high - 0.05), at(x, start, level.high - 0.05), self.paint, "band", solid=True)
            q = [at(x, start, 0), at(x, long, 0), at(x, long, half - 0.2), at(x, end, half - 0.2), at(x, start, level.high - 0.2)]
            faces = [[0, 1, 2], [0, 2, 3], [0, 3, 4]]
            normal = np.cross(np.subtract(q[1], q[0]), np.subtract(q[2], q[0]))[:2] @ -v
            sheet.add(q, faces if normal > 0 else np.array(faces)[:, ::-1], self.paint, "band")
            sheet.wall(at(x, start, 0)[:2], at(x, end, 0)[:2], 0.0, 2.0)

    def _rail(self, at, x0: float, x1: float | None, y0: float, y1: float, z0: float, z1: float) -> None:
        """A handrail with bars. With x1 it runs across, otherwise along a flight."""
        sheet, high = self.sheet, 0.92
        p, q = (np.array(at(x0, y0, z0)), np.array(at(x0, y1, z1))) if x1 is None else (np.array(at(x0, y0, z0)), np.array(at(x1, y0, z0)))
        way = q - p
        long = float(np.hypot(*way[:2]))
        side = np.array([-way[1], way[0], 0.0]) / long * 0.022
        up = np.array([0, 0, 1.0])
        a, b = p + up * high, q + up * high
        ring = [side, side + up * 0.045, -side + up * 0.045, -side]
        for k in range(4):
            i, j = ring[k], ring[(k + 1) % 4]
            sheet.quad(a + i, b + i, b + j, a + j, STEEL, "metal")
        for t in np.linspace(0, 1, max(2, int(long / 0.16)) + 1):
            c = p + way * t
            e = way / long * 0.010
            e = np.array([e[0], e[1], 0.0])
            for s in (1, -1):
                sheet.quad(c - e * s, c + e * s, c + e * s + up * high, c - e * s + up * high, STEEL, "metal")
        sheet.block([p, q, q + up * 1.0, p + up * 1.0])
        sheet.block([p + up * 1.0, q + up * 1.0, q, p])


    # -------------------------------------------------------- what furniture leaves behind

    def finish(self) -> None:
        """Add painted lines, mirrors, and blocks for the pieces that stop the player."""
        for ring, colour in self.marks:
            q = [(*p, 0.006) for p in ring]
            up = np.cross(np.subtract(q[1], q[0]), np.subtract(q[2], q[0]))[2] > 0
            self.sheet.quad(*(q if up else q[::-1]), colour, "gloss")
        for (a, b), low, high in self.panes:
            self.sheet.quad((*a, low), (*b, low), (*b, high), (*a, high), (0.72, 0.75, 0.74), "mirror")
        for c, u, v, w, d, tall in self.stand:
            if tall <= 0.3:
                continue
            p = [c - u * w - v * d, c + u * w - v * d, c + u * w + v * d, c - u * w + v * d]
            if np.cross(u, v) < 0:
                p = p[::-1]
            for k in range(4):
                a, b = p[k], p[(k + 1) % 4]
                self.sheet.block([(*a, 0.0), (*b, 0.0), (*b, tall), (*a, tall)])
            self.sheet.block([(*q, tall) for q in p])


def _outside(span: tuple, blocks: list[tuple]) -> list[tuple]:
    parts = [span]
    for a, b in blocks:
        parts = [q for p in parts for q in ((p[0], min(p[1], a)), (max(p[0], b), p[1])) if q[1] - q[0] > 1e-3]
    return parts
