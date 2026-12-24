"""Shapes that the campus repeats: framed facades, paths that follow the ground, railings, lamps, pavilions and signs.

Everything is given in campus metres: x east and y north of ORIGIN. The mesh moves it to the scene, whose
centre may lie anywhere. Outlines run counter-clockwise; for a side a -> b the outside is on the right hand.
"""

from __future__ import annotations

import zlib
from contextlib import contextmanager
from functools import lru_cache

import numpy as np
from shapely import constrained_delaunay_triangles
from shapely.geometry import LineString, Point, Polygon, box
from shapely.geometry.polygon import orient

from ...geo import LocalFrame
from ...indoors import shell
from ...indoors.house import Door, House, Side, Volume
from ...lettering import outlines
from ...lettering import write as _write
from ...mesh import Mesh

ORIGIN = (24.7905, 120.9945)

# Linear reflectance, estimated from daylight photographs.
WHITE, CREAM, GREY, PALE = (0.62, 0.61, 0.58), (0.52, 0.48, 0.40), (0.30, 0.29, 0.27), (0.44, 0.43, 0.40)
CONCRETE, DARK, STEEL = (0.27, 0.26, 0.24), (0.035, 0.036, 0.040), (0.34, 0.345, 0.35)
PINK, BRICK, TERRACOTTA = (0.40, 0.235, 0.195), (0.34, 0.115, 0.070), (0.36, 0.15, 0.10)
ASPHALT, PAVING, PATH = (0.070, 0.070, 0.073), (0.20, 0.19, 0.17), (0.155, 0.15, 0.14)
TIMBER, TIMBER_DARK, PLANK = (0.105, 0.048, 0.032), (0.045, 0.027, 0.020), (0.19, 0.115, 0.080)
PURPLE, NAVY, RED, GOLD = (0.115, 0.018, 0.130), (0.030, 0.045, 0.075), (0.46, 0.022, 0.028), (0.60, 0.40, 0.10)
ROOF, SOLAR, WATER, RUST = (0.20, 0.195, 0.185), (0.020, 0.032, 0.075), (0.040, 0.062, 0.040), (0.20, 0.060, 0.025)


CUT = 0.3  # how far the ground stays below a floor
FLOOR = "worldgen:floor"  # marks the paved areas that amend() adds


def _whole(shape) -> list[Polygon]:
    """Pieces without holes, because the ground is painted by outlines alone."""
    pieces = []
    for part in getattr(shape, "geoms", [shape]):
        if part.geom_type != "Polygon" or part.area < 0.5:
            continue
        if part.interiors:
            x = Polygon(part.interiors[0]).centroid.x
            west, south, east, north = part.bounds
            for half in (box(west - 1, south - 1, x, north + 1), box(x, south - 1, east + 1, north + 1)):
                pieces += _whole(part.intersection(half))
        else:
            pieces.append(part)
    return pieces


def floor(features: list[dict], name: str, shape, asphalt: bool = False) -> None:
    """Add a paved area to the map, where nothing grows. shape is in metres of the scene."""
    for part in _whole(shape):
        features.append({"kind": "highway", "type": "service" if asphalt else "pedestrian", "shape": "area", "points": [[float(v) for v in p[:2]] for p in part.exterior.coords],
                         "tags": {"area": "yes", "surface": "asphalt" if asphalt else "paving_stones", FLOOR: name}})


def glazing(colour) -> tuple:
    """The nearest colour of window frames for which the 'office' surface draws whole panes, see surface.gdshader."""
    r, g, b = colour
    for step in range(60):
        blue = round(b + 0.001 * step, 3)
        if 0.62 < (round(r, 3) * 91.7 + round(g, 3) * 57.3 + blue * 33.1) % 1 < 0.95:
            return round(r, 3), round(g, 3), blue
    raise ValueError(f"no such glazing: {colour}")


FRAME_DARK, FRAME_WHITE, FRAME_GREY = glazing((0.05, 0.052, 0.055)), glazing((0.50, 0.50, 0.48)), glazing((0.22, 0.225, 0.23))


class Campus(Mesh):
    """A mesh whose parts are given in campus metres."""

    def __init__(self, frame, ground, far: bool = False):
        super().__init__()
        self.far = far  # the simple version for great distances: painted windows, no doors, steps, letters and furniture
        plain = LocalFrame(*ORIGIN)
        spots = np.array([frame.to_local(*plain.to_latlon(x, y)) for x, y in ((0.0, 0.0), (500.0, 0.0), (0.0, 500.0))])
        # North is not quite the same direction everywhere, so a campus far from the centre of the scene is turned a little.
        self._foot, self._turn = spots[0], (spots[1:] - spots[0]) / 500.0
        self._back = np.linalg.inv(self._turn)
        self._ground = ground
        self.houses: list[House] = []  # what the insides are made from
        self.open: House | None = None  # the one that is being built

    @contextmanager
    def house(self, name: str, shape: Polygon, kind: str = "teaching", **spec):
        """Walls that block() raises in here enclose rooms. facade() tells their windows, door() the ways in."""
        x, y = np.round(np.array(shape.centroid.coords[0]) / 4)
        self.open = house = House(f"{zlib.crc32(f'{name}{x:.0f}{y:.0f}'.encode()):08x}", name, kind, spec)
        since = {key: len(parts) for key, parts in self.groups.items()}
        yield house
        if house.volumes and not house.doors:
            way_in(self, house)
        self.open = None
        if house.volumes:
            self.houses.append(house)
            if not self.far:
                shell.open_up(self, house, since)

    def add(self, vertices, faces, surface, colour=(0.5, 0.5, 0.5), **options):
        v = np.asarray(vertices, float).reshape(-1, 3)
        super().add(np.c_[self.scene(v[:, :2]), v[:, 2]], faces, surface, colour, **options)

    def scene(self, points) -> np.ndarray:
        """Campus metres to metres of the scene."""
        return np.asarray(points, float)[..., :2] @ self._turn + self._foot

    def campus(self, points) -> np.ndarray:
        """Metres of the scene to campus metres."""
        return (np.asarray(points, float)[..., :2] - self._foot) @ self._back

    def at(self, x, y):
        """Height of the terrain."""
        p = self.scene(np.stack(np.broadcast_arrays(np.asarray(x, float), np.asarray(y, float)), -1))
        z = np.asarray(self._ground(p[..., 0], p[..., 1]), float)
        return float(z) if z.ndim == 0 else z

    def points(self, feature: dict) -> np.ndarray:
        return self.campus(np.reshape([p[:2] for p in feature["points"]], (-1, 2)))

    def shape(self, feature: dict) -> Polygon:
        polygon = Polygon(self.points(feature), [self.campus(h) for h in feature.get("holes", ()) if len(h) > 3])
        return polygon if polygon.is_valid else polygon.buffer(0)

    def stamp(self, template: Mesh, places, headings=0.0, scale=1.0) -> None:
        """Copies of a small model, each on (x, y, z) and turned clockwise by a heading in degrees."""
        o = np.asarray(places, float).reshape(-1, 3)
        if not len(o) or self.far:
            return
        a = np.radians(-np.broadcast_to(np.asarray(headings, float), len(o)))
        turn = np.zeros((len(o), 3, 3))
        turn[:, 0, 0], turn[:, 0, 1], turn[:, 1, 0], turn[:, 1, 1], turn[:, 2, 2] = np.cos(a), -np.sin(a), np.sin(a), np.cos(a), 1
        o = np.c_[self.scene(o[:, :2]), o[:, 2]]
        for key, parts in template.groups.items():
            v, n, uv = (np.concatenate([p[i] for p in parts]) for i in range(3))
            place = np.einsum("kij,vj->kvi", turn, v * scale) + o[:, None]
            self.groups.setdefault(key, []).append((place.reshape(-1, 3), np.einsum("kij,vj->kvi", turn, n).reshape(-1, 3), np.tile(uv, (len(o), 1))))


# ---------------------------------------------------------------- outlines

def rect(x: float, y: float, w: float, d: float, heading: float = 0.0) -> np.ndarray:
    """Outline w wide and d deep around a point. With heading 0 the front, side 0, faces south; it turns clockwise."""
    a = np.radians(-heading)
    turn = np.array([[np.cos(a), -np.sin(a)], [np.sin(a), np.cos(a)]])
    return np.array([[-w / 2, -d / 2], [w / 2, -d / 2], [w / 2, d / 2], [-w / 2, d / 2]]) @ turn.T + (x, y)


def circle(x: float, y: float, radius: float, sides: int = 24, start: float = 0.0) -> np.ndarray:
    a = np.radians(start) + np.linspace(0, 2 * np.pi, sides, endpoint=False)
    return np.c_[x + radius * np.cos(a), y + radius * np.sin(a)]


def compass(a, b) -> float:
    """Heading that a side a -> b faces, as a compass direction."""
    d = np.asarray(b, float) - np.asarray(a, float)
    return float(np.degrees(np.arctan2(d[1], -d[0])) % 360)


def outward(heading: float) -> np.ndarray:
    return np.array([np.sin(np.radians(heading)), np.cos(np.radians(heading))])


def rightward(heading: float) -> np.ndarray:
    """To the right of somebody who looks at a wall that faces heading."""
    return np.array([-np.cos(np.radians(heading)), np.sin(np.radians(heading))])


def along(line, step: float = 1.0) -> np.ndarray:
    line = np.asarray(line, float)[:, :2]
    run = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(line, axis=0).T))])
    at = np.linspace(0, run[-1], max(2, int(np.ceil(run[-1] / step)) + 1))
    return np.c_[np.interp(at, run, line[:, 0]), np.interp(at, run, line[:, 1])]


def curve(line, step: float = 1.0) -> np.ndarray:
    """A smooth line through the points."""
    from scipy.interpolate import PchipInterpolator, make_interp_spline
    line = np.asarray(line, float)[:, :2]
    run = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(line, axis=0).T))])
    at = np.linspace(0, run[-1], max(2, int(np.ceil(run[-1] / step)) + 1))
    make = (lambda v: make_interp_spline(run, v, k=3)) if len(line) > 3 else (lambda v: PchipInterpolator(run, v))
    return np.c_[make(line[:, 0])(at), make(line[:, 1])(at)]


def sideways(line: np.ndarray) -> np.ndarray:
    """Vectors to the left of a line, one per point, longer in a bend so that a band along the line keeps its width."""
    ahead = np.diff(line, axis=0)
    ahead /= np.maximum(np.hypot(*ahead.T), 1e-9)[:, None]
    left = np.c_[-ahead[:, 1], ahead[:, 0]]
    before, after = np.vstack([left[:1], left]), np.vstack([left, left[-1:]])
    middle = before + after
    return middle / np.maximum((middle * before).sum(1), 0.5)[:, None]


@lru_cache(4096)
def _cut(wkb: bytes) -> np.ndarray:
    from shapely import from_wkb
    return np.concatenate([np.asarray(orient(t).exterior.coords)[:3, :2] for t in constrained_delaunay_triangles(from_wkb(wkb)).geoms])


def lid(m: Mesh, shape, z: float, surface: str, colour, up: bool = True, **options) -> None:
    shape = shape if hasattr(shape, "geom_type") else Polygon(shape)
    shape = shape if shape.is_valid else shape.buffer(0)
    for part in getattr(shape, "geoms", [shape]):
        if part.geom_type != "Polygon" or part.area < 1e-3:
            continue
        flat = _cut(orient(part).wkb)
        order = np.arange(len(flat)).reshape(-1, 3)
        m.add(np.c_[flat, np.full(len(flat), z)], order if up else order[:, ::-1], surface, colour, **options)


def carpet(m: Campus, shape, lift: float, surface: str, colour, cell: float = 2.0, **options) -> None:
    """A thin cover on the terrain with any outline, such as a paved square."""
    shape = shape if hasattr(shape, "bounds") else Polygon(shape)
    x0, y0, x1, y1 = shape.bounds
    from shapely import box as boxes, intersection
    xs, ys = np.arange(np.floor(x0 / cell), np.ceil(x1 / cell)) * cell, np.arange(np.floor(y0 / cell), np.ceil(y1 / cell)) * cell
    cells = boxes(*(v.ravel() for v in np.broadcast_arrays(xs[:, None], ys[None], xs[:, None] + cell, ys[None] + cell)))
    flat = []
    for part in intersection(cells, shape):
        for piece in getattr(part, "geoms", [part]):
            if piece.geom_type == "Polygon" and piece.area > 1e-3:
                ring = np.asarray(orient(piece).exterior.coords)[:-1, :2]
                if len(ring) == 4 or Polygon(ring).convex_hull.area < piece.area * 1.0001:
                    flat += [np.array([ring[0], ring[i], ring[i + 1]]) for i in range(1, len(ring) - 1)]
                else:
                    flat += list(_cut(orient(piece).wkb).reshape(-1, 3, 2))
    if flat:
        flat = np.concatenate(flat)
        m.add(np.c_[flat, m.at(*flat.T) + lift], np.arange(len(flat)).reshape(-1, 3), surface, colour, **options)


# ---------------------------------------------------------------- paths and railings

def ribbon(m: Mesh, line: np.ndarray, z, left: float, right: float, surface: str, colour, **options) -> None:
    """A band along a line, from left to right of it in metres (left is positive). z has one height per point, or one row per edge."""
    n, side = len(line), sideways(line)
    z = np.broadcast_to(np.asarray(z, float), (2, n)) if np.ndim(z) < 2 else np.asarray(z, float)
    run = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(line, axis=0).T))])
    i = np.arange(n - 1)
    v = np.concatenate([np.c_[line + side * left, z[0]], np.c_[line + side * right, z[1]]])
    m.add(v, np.concatenate([np.c_[i, i + n, i + n + 1], np.c_[i, i + n + 1, i + 1]]), surface, colour, uv=np.concatenate([np.c_[run, np.full(n, left)], np.c_[run, np.full(n, right)]]), **options)


def pavement(m: Campus, line, width: float, surface: str, colour, lift: float = 0.06, step: float = 1.0, columns: int = 4) -> np.ndarray:
    """A path that lies on the terrain. Returns its middle line."""
    middle = along(line, step)
    side = sideways(middle)
    edges = np.linspace(width / 2, -width / 2, columns + 1)
    heights = [m.at(*(middle + side * e).T) + lift for e in edges]
    for k in range(columns):
        ribbon(m, middle, np.stack([heights[k], heights[k + 1]]), edges[k], edges[k + 1], surface, colour)
    for e, h, out in ((edges[0], heights[0], 1), (edges[-1], heights[-1], -1)):  # the edge must not show a gap on a cross slope
        rows = np.stack([h - 0.25, h] if out > 0 else [h, h - 0.25])
        ribbon(m, middle + side * e, rows, 0.0, 0.0, surface, colour, solid=False)
    return middle


def wall_along(m: Mesh, line: np.ndarray, low, high, width: float, surface: str, colour, **options) -> None:
    """A kerb, wall or hedge along a line, with one height per point."""
    n = len(line)
    low, high = np.broadcast_to(low, n), np.broadcast_to(high, n)
    side = sideways(line) * width / 2
    left, right = line + side, line - side
    ribbon(m, line, high, width / 2, -width / 2, surface, colour, **options)
    i = np.arange(n - 1)
    run = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(line, axis=0).T))])
    for edge, flip in ((left, True), (right, False)):
        faces = np.concatenate([np.c_[i, i + 1, i + n + 1], np.c_[i, i + n + 1, i + n]])
        m.add(np.concatenate([np.c_[edge, low], np.c_[edge, high]]), faces[:, ::-1] if flip else faces, surface, colour, uv=np.concatenate([np.c_[run, low * 0], np.c_[run, high - low]]), **options)
    for k, j in ((0, 1), (-1, -2)):
        a, b = (right[k], left[k]) if k else (left[k], right[k])
        m.quad((*a, low[k]), (*b, low[k]), (*b, high[k]), (*a, high[k]), surface, colour, **options)


def tube(m: Mesh, points, radius: float, surface: str, colour, sides: int = 6, **options) -> None:
    """A round bar through points in space."""
    if getattr(m, "far", False):
        return
    p = np.asarray(points, float)
    ahead = np.gradient(p, axis=0) if len(p) > 2 else np.repeat(p[-1:] - p[:1], len(p), 0)
    ahead /= np.maximum(np.linalg.norm(ahead, axis=1, keepdims=True), 1e-9)
    up = np.where(np.abs(ahead[:, 2:]) > 0.9, [[1.0, 0, 0]], [[0, 0, 1.0]])
    side = np.cross(up, ahead)
    side /= np.linalg.norm(side, axis=1, keepdims=True)
    up = np.cross(ahead, side)
    a = np.linspace(0, 2 * np.pi, sides, endpoint=False)
    rows = p[:, None] + radius * (np.cos(a)[None, :, None] * side[:, None] + np.sin(a)[None, :, None] * up[:, None])
    n = len(p)
    r, c = np.meshgrid(np.arange(n - 1), np.arange(sides), indexing="ij")
    i, j = (r * sides + c).ravel(), (r * sides + (c + 1) % sides).ravel()
    m.add(rows.reshape(-1, 3), np.concatenate([np.c_[i, j, j + sides], np.c_[i, j + sides, i + sides]]), surface, colour, smooth=True, **{"solid": False, **options})


def posts(m: Mesh, line: np.ndarray, z: np.ndarray, spacing: float, size: float, height: float, surface: str, colour, sink: float = 0.0, **options) -> np.ndarray:
    """Square posts along a line with one height per point. Returns where they stand."""
    run = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(line, axis=0).T))])
    at = np.linspace(0, run[-1], max(2, int(round(run[-1] / spacing)) + 1))
    spots = np.c_[np.interp(at, run, line[:, 0]), np.interp(at, run, line[:, 1]), np.interp(at, run, z)]
    ahead = np.gradient(line, axis=0)
    for s, (x, y, foot) in zip(at, spots):
        k = min(int(np.searchsorted(run, s)), len(line) - 1)
        m.box((x, y, foot - sink), (size, size, height + sink), surface, colour, heading=float(-np.degrees(np.arctan2(ahead[k][1], ahead[k][0]))), **{"solid": False, **options})
    return spots


def log_railing(m: Mesh, line: np.ndarray, z: np.ndarray, colour=TIMBER, spacing: float = 1.9, height: float = 1.0, bars=(0.48, 0.86)) -> None:
    """Posts and two bars of concrete made to look like tree trunks, as on the old bridges of the lake."""
    posts(m, line, z, spacing, 0.17, height, "wood", colour, sink=0.3)
    for h in bars:
        tube(m, np.c_[line, z + h], 0.065, "wood", colour)


# ---------------------------------------------------------------- facades

def facade(m: Mesh, a, b, base: float, foot: float, storeys: int, sh: float, wall=WHITE, surface: str = "plaster", glass=FRAME_DARK, bay: float = 3.6, pier: float = 0.6,
           sill: float = 0.95, head: float = 0.45, depth: float = 0.35, corner: float = 0.7, parapet: float = 1.0, panes: int = 1, down: int = 0, ground: str = "", pier_colour=None, blank: bool = False, band=None, band_out: float = 0.0) -> None:
    """One side of a building: glass set back behind real piers and spandrels, so that light and shade fall on it.

    base is the floor of the first storey, foot the depth to which the wall reaches. down adds storeys below base for a slope.
    ground 'open' leaves the first storey without piers and sill, 'glass' without a sill. blank gives a plain wall.
    band is the colour of the spandrels where it differs from the piers, band_out how far they stand out.
    """
    a, b = np.asarray(a, float)[:2], np.asarray(b, float)[:2]
    length = float(np.hypot(*(b - a)))
    if length < 0.05:
        return
    u = (b - a) / length
    n = np.array([u[1], -u[0]])
    low, top = base - down * sh, base + storeys * sh
    face = lambda s0, s1, z0, z1, into, name, colour, uv=None: m.add([(*(a + u * s0 - n * into), z0), (*(a + u * s1 - n * into), z0), (*(a + u * s1 - n * into), z1), (*(a + u * s0 - n * into), z1)], [[0, 1, 2], [0, 2, 3]], name, colour,
                                                                                                 uv=uv if uv is not None else [(s0, z0 - base), (s1, z0 - base), (s1, z1 - base), (s0, z1 - base)])
    if blank or length < 2 * corner + 0.8:
        face(0, length, foot, top + parapet, 0, surface, wall)
        return
    if m.far:
        wide = max(1, round(length / 2.8)) * 2.8
        face(0, length, foot, top, 0, "facade", wall, [(0, (foot - base) / sh * 3.3), (wide, (foot - base) / sh * 3.3), (wide, storeys * 3.3), (0, storeys * 3.3)])
        face(0, length, top, top + parapet, 0, surface, band or wall)
        return
    count = max(1, round(length / bay))
    if m.open is not None:
        edge = np.array([corner, *(length * k / count + s * pier / 2 for k in range(1, count) for s in (-1, 1)), length - corner]).reshape(-1, 2)
        m.open.sides.append(Side(a, b, np.array([(s0, s1, base + (i - down) * sh + (0.12 if ground and i == down else sill), base + (i - down + 1) * sh - head) for i in range(storeys + down) for s0, s1 in edge]), depth))
    wide = count * panes * 2.8
    face(0, length, low, top, depth, "office", glass, [(0, 0), (wide, 0), (wide, (storeys + down) * 3.3), (0, (storeys + down) * 3.3)])
    band = band or wall

    def spandrel(z0, z1, colour):
        out = -band_out
        face(0, length, z0, z1, out, surface, colour)
        for z, up in ((z1, True), (z0, False)):
            p, q = (*(a - n * out), z), (*(b - n * out), z)
            r, s = (*(b - n * depth), z), (*(a - n * depth), z)
            m.quad(p, q, r, s, surface, colour) if up else m.quad(s, r, q, p, surface, colour)

    levels = [low + i * sh for i in range(storeys + down + 1)]
    for i, z in enumerate(levels):
        first, last = i == 0, i == storeys + down
        open_ = ground and i == down
        z0 = foot if first else z - head
        z1 = top + parapet if last else z + (0.12 if open_ else sill)
        spandrel(z0, z1, wall if first else band)
    piers = [(0.0, corner), (length - corner, length)] + [(length * k / count - pier / 2, length * k / count + pier / 2) for k in range(1, count)]
    start = low + (sh if ground == "open" and not down else 0)
    tint = pier_colour or wall
    for k, (s0, s1) in enumerate(piers):
        z0 = foot if k < 2 else start
        face(s0, s1, z0, top, -0.02 if pier_colour else 0.0, surface, tint)
        for s, turn in ((s0, True), (s1, False)):
            if 0.01 < s < length - 0.01:
                p, q = a + u * s, a + u * s - n * depth
                p, q = (q, p) if turn else (p, q)
                m.quad((*p, z0), (*q, z0), (*q, top), (*p, top), surface, tint)


def level(m: Campus, shape: Polygon) -> float:
    """Height of the ground floor of a house: the middle height of the terrain around it.

    cuts() takes away the earth that rises above that. The heights around a house whose ground has been cut end in a
    flat top just below its floor, so the same house gets the same floor before and after.
    """
    ground = m.at(*np.asarray(shape.exterior.segmentize(4.0).coords)[:, :2].T)
    top = float(np.percentile(ground, 97))
    base = top + CUT if (np.abs(ground - top) < 0.04).mean() > 0.25 else float(np.median(ground))
    if m.open is not None:
        m.open.grounds.append((shape, base))
    return base


def cuts(m: Campus) -> list[dict]:
    """Places where the terrain must not rise above the floors of the houses that were built, and before their doors."""
    result = []
    for house in m.houses:
        for shape, base in house.grounds:
            ring = Polygon(shape.exterior).buffer(2.6, join_style="mitre").simplify(0.5)
            rise = max(0.0, float(m.at(*np.asarray(ring.exterior.coords)[:, :2].T).max()) - base)
            result.append({"ring": m.scene(np.asarray(ring.exterior.coords)[:, :2]).tolist(), "height": base - CUT, "fade": float(np.clip(1.5 * rise, 2.0, 9.0)), "only": "cut"})
        for door in house.doors:
            base = min((b for _, b in house.grounds), key=lambda b: abs(b - door.z), default=door.z)
            out, side = outward(door.heading), rightward(door.heading) * (door.width / 2 + 1.2)
            ring = [door.place - side - out, door.place + side - out, door.place + side + out * 6.5, door.place - side + out * 6.5]
            result.append({"ring": m.scene(np.array(ring)).tolist(), "height": min(door.z, base) - CUT, "fade": 4.0, "only": "cut"})
    return result


def way_in(m: Campus, house: House) -> None:
    """A plain entrance for a house whose builder gave it none: in the middle of a long side, where the ground is not far from the floor."""
    low = min(v.base for v in house.volumes)
    volume = max((v for v in house.volumes if v.base < low + 1.0), key=lambda v: v.shape.area)
    ring, best = corners(volume.shape), None
    for a, b in zip(ring, np.roll(ring, -1, 0)):
        long = float(np.hypot(*(b - a)))
        if long < 1.6:
            continue
        p = (a + b) / 2
        ahead = p + outward(compass(a, b)) * 3.0
        if any(v.shape.contains(Point(ahead)) for v in house.volumes):
            continue
        score = min(long, 30.0) - 6.0 * abs(m.at(*ahead) - volume.base)
        if best is None or score > best[0]:
            best = score, p, long
    if best is not None:
        small = volume.shape.area < 200
        entrance(m, volume.shape, *best[1], volume.base, volume.sh, min(best[2] - 1.0, 1.4 if small else 3.0), 1.0 if small else 1.8, min(volume.sh - 0.35, 2.6), PALE, posts_=False, wing=0.5)


def corners(shape: Polygon, simplify: float = 0.35) -> np.ndarray:
    return np.asarray(orient(shape.simplify(simplify)).exterior.coords)[:-1, :2]


def faces(a, b, heading: float, reach: float = 32.0) -> bool:
    return abs((compass(a, b) - heading + 180) % 360 - 180) < reach


def front(shape: Polygon, heading: float, simplify: float = 0.35, near=None) -> tuple[np.ndarray, np.ndarray]:
    """The longest side that faces a compass direction, or the one nearest to a point, from its left to its right end as seen from outside."""
    ring = corners(shape, simplify)
    sides = [(a, b) for a, b in zip(ring, np.roll(ring, -1, 0)) if faces(a, b, heading)]
    return max(sides, key=lambda s: np.hypot(*(s[1] - s[0]))) if near is None else min(sides, key=lambda s: LineString(s).distance(Point(near)))


def block(m: Campus, shape: Polygon, storeys: int, sh: float = 3.6, base: float | None = None, foot: float | None = None, roof=ROOF, blank=(), sides=(), down: int | None = None, simplify: float = 0.35, inside: bool = True, **style) -> tuple[float, float]:
    """A whole building over an outline. Returns the height of its lowest floor above ground and of its roof.

    blank lists the directions of walls without windows, sides pairs of a direction and a style of its own.
    With foot the building stands on another one, otherwise its walls reach below the lowest ground.
    inside=False keeps it free of rooms.
    """
    shape = orient(shape.simplify(simplify))
    ground = m.at(*np.asarray(shape.exterior.segmentize(4.0).coords)[:, :2].T)
    base = level(m, shape) if base is None else base
    if m.open is not None and inside:
        m.open.volumes.append(Volume(shape, base, storeys, sh))
    if foot is None:
        down = max(0, int((base - float(ground.min())) / sh + 0.25)) if down is None else down
        foot = min(float(ground.min()) - 1.0, base - down * sh)
    down = down or 0
    top = base + storeys * sh
    for line in (shape.exterior, *shape.interiors):
        ring = np.asarray(line.coords)[:, :2]
        for a, b in zip(ring[:-1], ring[1:]):
            own = {}
            for heading, extra in sides:
                if faces(a, b, heading):
                    own.update(extra)
            facade(m, a, b, base, foot, storeys, sh, down=down, **{**style, "blank": any(faces(a, b, h) for h in blank), **own})
    lid(m, shape, top, "concrete", roof)
    if style.get("parapet", 1.0) > 0.15:
        rim(m, shape, top, top + style.get("parapet", 1.0), 0.22, style.get("surface", "plaster"), style.get("band") or style.get("wall", WHITE))
    return base, top


def plate(m: Mesh, a, b, shape, out: float, back: float, surface: str, colour, **options) -> None:
    """A flat piece on a wall a -> b. shape is an outline in (metres from a, height); it reaches from back to out metres in front of the wall."""
    a, b = np.asarray(a, float)[:2], np.asarray(b, float)[:2]
    u = (b - a) / np.hypot(*(b - a))
    n = np.array([u[1], -u[0]])
    shape = shape if isinstance(shape, Polygon) else Polygon(shape)
    place = lambda p, d: np.c_[a + p[:, :1] * u + n * d, p[:, 1]]
    for part in getattr(shape, "geoms", [shape]):
        part = orient(part)
        flat = _cut(part.wkb)
        m.add(place(flat, out), np.arange(len(flat)).reshape(-1, 3), surface, colour, **options)
        for line in (part.exterior, *part.interiors):
            p = np.asarray(line.coords)[:, :2]
            k, i = len(p), np.arange(len(p) - 1)
            m.add(np.concatenate([place(p, back), place(p, out)]), np.concatenate([np.c_[i, i + 1, i + k + 1], np.c_[i, i + k + 1, i + k]]), surface, colour, **options)


def entrance(m: Campus, shape: Polygon, x: float, y: float, base: float, sh: float = 3.6, width: float = 6.0, deep: float = 3.0, high: float = 3.2, colour=WHITE, surface: str = "plaster", posts_: bool = True, frame=DARK, wing: float = 1.2, step=CONCRETE, up: int = 0) -> tuple[np.ndarray, float, float]:
    """A door in the side of a building that is nearest to (x, y), with a roof over it and steps down to the ground. Returns its place, heading and floor.

    up is the storey it leads to, for a door on the uphill side.
    """
    line = orient(shape).exterior
    s = line.project(Point(x, y))
    p = np.asarray(line.interpolate(s).coords[0])
    a, b = (np.asarray(line.interpolate((s + d) % line.length).coords[0]) for d in (-0.6, 0.6))
    heading = compass(a, b)
    out, side = outward(heading), rightward(heading)
    reach = deep + 1.6
    z = base + up * sh
    door(m, *(p + out * 0.02), heading, width, z, min(high - 0.4, 2.7), frame)
    stairs(m, *p, heading, width + wing, z + 0.02, "concrete", step, landing=reach)
    slab(m, rect(*(p + out * deep / 2), width + wing, deep, heading + 180), z + high, z + high + 0.45, surface, colour)
    if posts_:
        for t in (-1, 1):
            q = p + out * (deep - 0.35) + side * t * (width + wing - 0.6) / 2
            slab(m, rect(*q, 0.42, 0.42, heading + 180), z - 0.1, z + high, surface, colour)
    return p, heading, z


def rim(m: Mesh, shape: Polygon, low: float, high: float, width: float, surface: str, colour) -> None:
    """The inner side and the top of a parapet."""
    inner = shape.buffer(-width, join_style="mitre")
    if inner.is_empty:
        return
    lid(m, shape.difference(inner), high, surface, colour)
    for part in getattr(inner, "geoms", [inner]):
        part = orient(part)
        for line in (part.exterior, *part.interiors):
            p = np.asarray(line.coords)[:, :2]
            i, k = np.arange(len(p) - 1), len(p)
            m.add(np.concatenate([np.c_[p, np.full(k, low)], np.c_[p, np.full(k, high)]]), np.concatenate([np.c_[i + 1, i, i + k], np.c_[i + 1, i + k, i + k + 1]]), surface, colour)


def slab(m: Mesh, ring, low: float, high: float, surface: str = "concrete", colour=CONCRETE, **options) -> None:
    ring = ring if isinstance(ring, Polygon) else Polygon(ring)
    m.prism(ring.exterior.coords, low, high, surface, colour, bottom=True, holes=[h.coords for h in ring.interiors], **options)


def roof_boxes(m: Mesh, top: float, boxes, surface: str = "plaster", colour=WHITE) -> None:
    """Stair heads, lift houses and tanks: (x, y, width, depth, height, heading)."""
    for x, y, w, d, h, heading in boxes:
        slab(m, rect(x, y, w, d, heading), top, top + h, surface, colour)


def solar(m: Mesh, x: float, y: float, w: float, d: float, heading: float, z: float, rows: int = 4) -> None:
    """Rows of solar panels on a roof, tilted to the south."""
    a = np.radians(-heading)
    u, v = np.array([np.cos(a), np.sin(a)]), np.array([-np.sin(a), np.cos(a)])
    deep = d / rows
    for k in range(rows):
        c = np.array([x, y]) + v * (-d / 2 + deep * (k + 0.5))
        p, q = c - v * deep * 0.42, c + v * deep * 0.42
        m.quad((*(p - u * w / 2), z + 0.35), (*(p + u * w / 2), z + 0.35), (*(q + u * w / 2), z + 0.35 + 0.16 * deep), (*(q - u * w / 2), z + 0.35 + 0.16 * deep), "glass", SOLAR, solid=False)


def stairs(m: Campus, x: float, y: float, heading: float, width: float, top: float, surface: str = "concrete", colour=CONCRETE, tread: float = 0.34, landing: float = 1.4, cheeks: bool = True) -> float:
    """Steps down from the front of a door at (x, y), facing heading as a compass direction, until they reach the ground. Returns their length.

    The player glides over slopes but hangs on edges, so a ramp hidden inside the steps carries the feet.
    """
    c, out, side = np.array([x, y], float), outward(heading), rightward(heading)
    if m.far:
        return landing
    count = 0
    while count < 60 and top - 0.16 * count > m.at(*(c + out * (landing + tread * count))) + 0.08:
        count += 1
    deep = landing + tread * count
    line = np.array([c, c + out * landing, c + out * (deep + 0.02)])
    low = min(top - 0.16 * count, m.at(*line[-1])) - 0.6
    slab(m, rect(*(c + out * landing / 2), width, landing, heading + 180), low, top, surface, colour)
    if count:
        for k in range(count):
            slab(m, rect(*(c + out * (landing + tread * (k + 0.5))), width, tread, heading + 180), low, top - 0.16 * (k + 1), surface, colour, solid=False)
        wall_along(m, line[1:], low, np.array([top - 0.01, top - 0.16 * count - 0.17]), width - 0.02, surface, colour)
    if cheeks:
        for s in (-1, 1):
            wall_along(m, line + side * s * (width / 2 + 0.15), low, np.array([top + 0.25, top + 0.25, top - 0.16 * count + 0.25]), 0.3, surface, colour)
    return deep


def door(m: Mesh, x: float, y: float, heading: float, width: float, z: float, height: float = 2.6, frame=DARK, leaves: int = 4) -> None:
    """A glass door in front of a wall, facing heading. In a house it becomes an opening that one can walk through."""
    if getattr(m, "open", None) is not None:
        m.open.doors.append(Door(np.array([x, y], float), heading, width, z, height, not m.open.doors, frame))
        return
    if getattr(m, "far", False):
        return
    out, side = outward(heading), rightward(heading)
    c = np.array([x, y]) + out * 0.05
    p, q = c - side * width / 2, c + side * width / 2
    m.quad((*p, z), (*q, z), (*q, z + height), (*p, z + height), "glass", (0.03, 0.036, 0.04))
    for s in np.linspace(-width / 2, width / 2, leaves + 1):
        m.box((*(c + side * s + out * 0.03), z), (0.09, 0.09, height), "painted_metal", frame, heading=heading, solid=False)
    m.box((*(c + out * 0.03), z + height), (width + 0.1, 0.12, 0.12), "painted_metal", frame, heading=heading, solid=False)


# ---------------------------------------------------------------- furniture

@lru_cache(8)
def lamp_post(height: float = 5.0, arm: float = 1.1, colour=(0.33, 0.34, 0.34)) -> Mesh:
    """A street lamp with a bent arm that points to heading 0 (north)."""
    m = Mesh()
    m.lathe((0, 0, 0), [(0.11, 0), (0.11, 0.9), (0.055, 1.0), (0.045, height - 0.55)], "painted_metal", colour, segments=8)
    t = np.linspace(0, np.pi / 2, 7)
    r = min(arm, 0.55)
    bend = np.c_[np.zeros(7), r - r * np.cos(t), height - 0.55 + r * np.sin(t)]
    tube(m, np.vstack([bend, [0, arm, height]]), 0.04, "painted_metal", colour)
    m.box((0, arm, height - 0.09), (0.22, 0.6, 0.12), "painted_metal", colour, solid=False)
    m.quad((-0.09, arm - 0.27, height - 0.10), (-0.09, arm + 0.27, height - 0.10), (0.09, arm + 0.27, height - 0.10), (0.09, arm - 0.27, height - 0.10), "lamp", (0.95, 0.90, 0.78), solid=False)
    return m


@lru_cache(8)
def bollard_lamp(height: float = 0.95) -> Mesh:
    m = Mesh()
    m.lathe((0, 0, 0), [(0.085, 0), (0.085, height - 0.22)], "painted_metal", (0.10, 0.11, 0.115), segments=10)
    m.lathe((0, 0, height - 0.22), [(0.075, 0), (0.075, 0.14)], "lamp", (0.85, 0.80, 0.66), segments=10, solid=False)
    m.lathe((0, 0, height - 0.08), [(0.09, 0), (0.09, 0.06), (0.0, 0.08)], "painted_metal", (0.33, 0.34, 0.34), segments=10)
    return m


@lru_cache(8)
def globe_lamp(height: float = 3.4, colour=(0.03, 0.032, 0.033)) -> Mesh:
    m = Mesh()
    m.lathe((0, 0, 0), [(0.13, 0), (0.13, 0.25), (0.055, 0.4), (0.045, height - 0.5)], "painted_metal", colour, segments=8)
    m.lathe((0, 0, height - 0.5), [(0.12, 0), (0.24, 0.42)], "lamp", (0.80, 0.76, 0.64), segments=10, solid=False)
    m.lathe((0, 0, height - 0.08), [(0.27, 0), (0.05, 0.14), (0.0, 0.15)], "painted_metal", colour, segments=10, solid=False)
    return m


@lru_cache(4)
def bench() -> Mesh:
    m = Mesh()
    for x in (-0.7, 0.7):
        m.box((x, 0, 0), (0.1, 0.42, 0.40), "painted_metal", DARK, solid=False)
    for y in (-0.15, 0.0, 0.15):
        m.box((0, y, 0.40), (1.7, 0.13, 0.05), "wood", PLANK)
    return m


def write(m: Mesh, *words, **options) -> None:
    """Raised letters, see lettering.write."""
    if not getattr(m, "far", False):
        _write(m, *words, **options)


def paint(m: Mesh, words: str, foot, heading: float, size: float, colour=(0.8, 0.8, 0.8), font: str = "hei", align: str = "centre", vertical: bool = False, width: float | None = None) -> None:
    """Flat letters, as printed on a sign. width spreads them evenly over that many metres. foot and heading are as in lettering.write."""
    if getattr(m, "far", False):
        return
    side, base = rightward(heading), np.asarray(foot, float)
    if vertical or width:
        for i, letter in enumerate(words):
            shift = (0, -i * size * 1.15) if vertical else ((i / max(len(words) - 1, 1) - 0.5) * (width - size), 0)
            paint(m, letter, (*(base[:2] + side * shift[0]), base[2] + shift[1]), heading, size, colour, font)
        return
    parts, wide = outlines(words, font)
    start = {"left": 0.0, "centre": -wide / 2, "right": -wide}[align]
    for part in parts:
        part = part.simplify(0.012)
        if part.is_valid and part.area > 1e-4:
            flat = _cut(orient(part).wkb)
            m.add(np.c_[base[:2] + (flat[:, :1] + start) * size * side, base[2] + flat[:, 1] * size], np.arange(len(flat)).reshape(-1, 3), "painted_metal", colour, solid=False)


def board(m: Mesh, x: float, y: float, z: float, heading: float, width: float, height: float, colour, lines, ink=(0.80, 0.80, 0.80), legs: float = 1.0, font: str = "hei", vertical: bool = False, size: float | None = None, surface: str = "painted_metal") -> None:
    """A sign on two posts (legs is the height of its lower edge), with rows of words or, if vertical, columns from right to left."""
    out, side = outward(heading), rightward(heading)
    m.box((x, y, z + legs), (width, 0.05, height), surface, colour, heading=heading, solid=False)
    if legs > 0.05:
        for s in ((-1, 1) if width > 0.7 else (0,)):
            m.box((*(np.array([x, y]) + side * s * width * 0.42 - out * 0.05), z - 0.3), (0.06, 0.06, legs + 0.3 + height * 0.9), "painted_metal", STEEL, heading=heading, solid=False)
    face = np.array([x, y]) + out * 0.032
    if vertical:
        longest = max(len(w) for w in lines)
        tall = size or min(height * 0.88 / (longest * 1.15), width * 0.8 / (len(lines) * 1.25))
        for k, words in enumerate(lines):
            c = face + side * (width / 2 - width * (k + 0.5) / len(lines))
            paint(m, words, (*c, z + legs + height * 0.94 - tall), heading, tall, ink, font, vertical=True)
        return
    share = height * 0.9 / len(lines)
    for k, words in enumerate(lines):
        words, scale = words if isinstance(words, tuple) else (words, 1.0)
        tall = (size or share * 0.72) * scale
        paint(m, words, (*face, z + legs + height * 0.95 - share * (k + 1) + (share - tall) / 2), heading, tall, ink, font)


def pavilion(m: Campus, x: float, y: float, z: float, sides: int, radius: float, eaves: float, peak: float, heading: float = 0.0, column=TIMBER, column_radius: float = 0.13, roof=("roof_tiles", (0.10, 0.10, 0.10)), over: float = 0.9,
             beam=TIMBER, curved: float = 0.35, columns: bool = True) -> None:
    """A pointed roof on posts around a middle, with eaves that turn up when curved."""
    turn = 90 - heading + 180 / sides
    if columns:
        for px, py in circle(x, y, radius, sides, turn):
            m.lathe((px, py, z), [(column_radius, 0), (column_radius, eaves)], "wood" if column == TIMBER else "plaster", column, segments=8)
    ring = circle(x, y, radius, sides, turn)
    for p, q in zip(ring, np.roll(ring, -1, 0)):
        m.beam((*p, z + eaves - 0.18), (*q, z + eaves - 0.18), 0.16, 0.34, "wood" if beam == TIMBER else "plaster", beam, solid=False)
    levels = 6
    rows = []
    for k in range(levels + 1):
        t = k / levels
        r = (radius + over) * (1 - t) + 0.05 * t
        rise = (peak - eaves) * (t + curved * (t * t - t))
        rows.append(np.c_[circle(x, y, r, sides, turn), np.full(sides, z + eaves + rise + (0.18 * curved if k == 0 else 0))])
    v = np.concatenate(rows)
    i, j = np.arange(sides), (np.arange(sides) + 1) % sides
    for k in range(levels):
        r0 = k * sides
        m.add(v, np.concatenate([np.c_[i + r0, j + r0, j + r0 + sides], np.c_[i + r0, j + r0 + sides, i + r0 + sides]]), *roof)
    lid(m, circle(x, y, radius + over, sides, turn), z + eaves, "wood" if beam == TIMBER else "plaster", beam, up=False, solid=False)
    m.lathe((x, y, z + peak - 0.1), [(0.12, 0), (0.16, 0.18), (0.07, 0.34), (0.0, 0.62)], roof[0], roof[1], segments=8, solid=False)
    for p in circle(x, y, radius + over, sides, turn):
        tube(m, [(*p, z + eaves + 0.2 * curved + 0.05), (*(p * 0.5 + np.array([x, y]) * 0.5), z + eaves + (peak - eaves) * (0.5 - curved * 0.25) + 0.05), (x, y, z + peak)], 0.07, roof[0], tuple(c * 0.8 for c in roof[1]))
