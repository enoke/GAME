"""Shapes that the campus repeats: framed facades, paths that follow the ground, railings, lamps, pavilions and signs.

Everything is given in campus metres: x east and y north of ORIGIN. The mesh moves it to the scene, whose
centre may lie anywhere. Outlines run counter-clockwise; for a side a -> b the outside is on the right hand.
"""

from __future__ import annotations

import json
import zlib
from contextlib import contextmanager
from functools import lru_cache
from pathlib import Path

import numpy as np
from shapely import STRtree, constrained_delaunay_triangles, get_coordinates, union_all
from shapely.geometry import LineString, Point, Polygon, box
from shapely.geometry.polygon import orient

from ...geo import LocalFrame
from ...indoors import shell
from ...indoors.house import Door, House, Side, Volume, whole
from ...lettering import outlines
from ...lettering import write as _write
from ...mesh import Mesh

ORIGIN = (24.7905, 120.9945)

# Linear reflectance, estimated from daylight photographs.
WHITE, CREAM, GREY, PALE = (0.62, 0.61, 0.58), (0.52, 0.48, 0.40), (0.30, 0.29, 0.27), (0.44, 0.43, 0.40)
CONCRETE, DARK, STEEL, STAINLESS = (0.27, 0.26, 0.24), (0.035, 0.036, 0.040), (0.34, 0.345, 0.35), (0.42, 0.425, 0.43)
PINK, BRICK, TERRACOTTA = (0.370, 0.256, 0.250), (0.34, 0.145, 0.078), (0.36, 0.15, 0.10)
ASPHALT, PAVING, PATH = (0.070, 0.070, 0.073), (0.20, 0.19, 0.17), (0.155, 0.15, 0.14)
TIMBER, TIMBER_DARK, PLANK = (0.105, 0.048, 0.032), (0.045, 0.027, 0.020), (0.19, 0.115, 0.080)
PURPLE, NAVY, RED, GOLD = (0.115, 0.018, 0.130), (0.030, 0.045, 0.075), (0.46, 0.022, 0.028), (0.60, 0.40, 0.10)
GRANITE, INK = (0.075, 0.072, 0.070), (0.05, 0.05, 0.055)  # polished stone around doors, metal letters
ROOF, SOLAR, WATER, RUST = (0.20, 0.195, 0.185), (0.020, 0.032, 0.075), (0.040, 0.062, 0.040), (0.20, 0.060, 0.025)


CUT = 0.3  # how far the ground stays below a floor
BESIDE = 2.6  # metres around a house in which it does
CLOSE = 2.1  # nearer than that it has to, for the ground knows a height every 2 m only, and between them it would come through the wall
FLOOR = "worldgen:floor"  # marks the paved areas that amend() adds
COURT = "worldgen:court"  # marks the squares before main doors, see courts.py
KERB = "worldgen:kerb"  # house key and distance to the road across its entrance
BASE = "worldgen:base"  # tells the height of the ground floor of a house, see cuts()
DOOR = "worldgen:door"  # tells the house whose door way_in() put here, see cuts()
LIFTED = "worldgen:lifted"  # metres by which lift() has moved the floor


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


@lru_cache(1)
def _outlines() -> dict:
    """Ground plans of the houses that the map draws wrong: after the national survey, whose roofs lie on those of the aerial photograph of 2024."""
    return json.loads((Path(__file__).parent / "outlines.json").read_text("utf-8"))


def redraw(features: list[dict], shift=(0.0, 0.0)) -> None:
    """Give those houses on the map their true outline and their courts, so that planting, paths and rooms follow it as well."""
    for f in features:
        rings = _outlines().get(f["tags"].get("name")) if f["kind"] == "building" and f["shape"] == "area" and len(f["points"]) > 3 else None
        if rings and Polygon(f["points"]).centroid.distance(Polygon(np.add(rings[0], shift)).centroid) < 25:
            f["points"], *f["holes"] = [np.add([*ring, ring[0]], shift).tolist() for ring in rings]


def glazing(colour) -> tuple:
    """The nearest colour for which the 'office' surface draws whole panes, see surface.gdshader. A file holds 255 steps of every colour."""
    r, g, b = (round(255 * c) for c in colour)
    for blue in range(b, b + 40):
        if 0.62 < (r * 91.7 + g * 57.3 + blue * 33.1) / 255 % 1 < 0.95:
            return round(r / 255, 3), round(g / 255, 3), round(blue / 255, 3)
    raise ValueError(f"no such glazing: {colour}")


# Aluminium of window frames: anodised black, brown and silver, painted white and green.
FRAME_DARK, FRAME_WHITE, FRAME_GREY, FRAME_BROWN, FRAME_GREEN = FRAMES = (0.045, 0.046, 0.048), (0.52, 0.52, 0.50), (0.30, 0.305, 0.31), (0.075, 0.048, 0.032), (0.045, 0.155, 0.115)


class Campus(Mesh):
    """A mesh whose parts are given in campus metres."""

    FINE = 1.0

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
        self.crowns: list[tuple] = []  # flat roofs, see roofs.py
        self.ways: STRtree | None = None  # roads and paths, so that doors look towards them
        self.built: STRtree | None = None  # outlines of all houses, so that no door opens into a wall
        self.known: tuple | None = None  # outlines of houses whose floors are settled, and their heights
        self.chosen: dict[str, np.ndarray] = {}  # doors that way_in() found, by the key of the house
        self.flights: list[Polygon] = []  # steps before doors: nobody walks through the walls beside them
        self.kerbs: dict[str, float] = {}
        self._yards: tuple | None = None

    @contextmanager
    def house(self, name: str, shape: Polygon, kind: str = "teaching", **spec):
        """Walls that block() raises in here enclose rooms. facade() tells their windows, door() the ways in."""
        x, y = np.round(np.array(shape.centroid.coords[0]) / 4)
        around = self.open
        self.open = house = House(f"{zlib.crc32(f'{name}{x:.0f}{y:.0f}'.encode()):08x}", name, kind, spec)
        since = {key: len(parts) for key, parts in self.groups.items()}
        yield house
        shell.part(house, self.houses)
        if house.volumes and not house.doors:
            way_in(self, house)
        self.open = around
        if house.volumes:
            self.houses.append(house)
            if not self.far:
                shell.open_up(self, house, since)

    def add(self, vertices, faces, surface, colour=(0.5, 0.5, 0.5), **options):
        v = np.asarray(vertices, float).reshape(-1, 3)
        super().add(np.c_[self.scene(v[:, :2]), v[:, 2]], faces, surface, colour, **options)

    def learn_ways(self, features: list[dict]) -> None:
        """Remember where people walk and drive, and where houses stand or will stand."""
        lines = [self.campus(np.asarray(f["points"], float)[:, :2]) for f in features if f["kind"] == "highway" and len(f["points"]) > 1 and FLOOR not in f["tags"] and COURT not in f["tags"]]
        self.ways = STRtree([LineString(p) for p in lines]) if lines else None
        self.built = STRtree([self.shape(f) for f in features if f["kind"] == "building" and f["type"] != "roof" and f["shape"] == "area" and len(f["points"]) > 3] + self.stands(features))
        self.kerbs = dict(f["tags"][KERB] for f in features if KERB in f["tags"])
        # On the final pass the map also has flights between the squares and the roads.
        self.flights = [LineString(self.points(f)).buffer(float(f["tags"]["width"]) / 2 + 0.3, cap_style="flat")
                        for f in features if f["type"] == "steps" and COURT in f["tags"] and "width" in f["tags"]]
        settled = [f for f in features if BASE in f["tags"]]
        self.known = (STRtree([self.shape(f) for f in settled]), [f["tags"][BASE] for f in settled])
        self.chosen = {f["tags"][DOOR]: self.points(f)[0] for f in features if DOOR in f["tags"]}

    def yards(self) -> list[Polygon]:
        """Yards that houses close all round and no path leads into."""
        if self._yards is None or self._yards[0] is not self.built:
            walls = union_all([q.buffer(0.4) for q in self.built.geometries]) if self.built is not None else Polygon()
            holes = [Polygon(h) for q in getattr(walls, "geoms", [walls]) for h in q.interiors]
            self._yards = self.built, [h for h in holes if self.ways is None or not len(self.ways.query(h, predicate="intersects"))]
        return self._yards[1]

    def stands(self, features: list[dict]) -> list[Polygon]:
        """Rows of bicycles below their roofs: no door shall open into them either."""
        return [self.shape(f) for f in features if f["type"] == "bicycle_parking" and f["shape"] == "area" and len(f["points"]) > 3]

    @property
    def footprints(self) -> list[np.ndarray]:
        """Outlines of all houses with rooms, in metres of the scene. Nothing grows and nobody starts in there."""
        return [self.scene(np.asarray(v.shape.exterior.coords)[:, :2]) for house in self.houses for v in house.volumes]

    @property
    def zones(self) -> list[tuple]:
        return [(self.scene(np.asarray(v.shape.exterior.coords)[:, :2]), self.scene(house.volumes[0].shape.centroid.coords[0])) for house in self.houses for v in house.volumes]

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


def carpet(m: Campus, shape, lift: float, surface: str, colour, cell: float = 2.0, along: float | None = None, **options) -> None:
    """A thin cover on the terrain with any outline, such as a paved square. Its tiles lie along the axes of the map or along a heading."""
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
        if along is not None:
            options["uv"] = np.c_[flat @ rightward(along), flat @ outward(along)]
        m.add(np.c_[flat, m.at(*flat.T) + lift], np.arange(len(flat)).reshape(-1, 3), surface, colour, **options)


def court(m: Campus, shape: Polygon, heading: float, cell: float, surface: str, colour, joint, lift: float = 0.05, wide: float = 0.22, corner=None) -> None:
    """A square of large slabs on the terrain with light joints between them. The joints run along the heading and across it."""
    x, y = shape.centroid.coords[0] if corner is None else corner
    out, side = outward(heading), rightward(heading)
    reach = int(np.hypot(*(np.subtract(shape.bounds[2:], shape.bounds[:2]))) / cell) + 1
    lines = [Polygon(rect(*(np.array([x, y]) + way * cell * k), *size, heading)) for k in range(-reach, reach + 1) for way, size in ((side, (wide, 2 * reach * cell)), (out, (2 * reach * cell, wide)))]
    grid = union_all(lines).intersection(shape)
    carpet(m, shape.difference(grid), lift, surface, colour, cell=4.0)
    carpet(m, grid, lift, surface, joint, cell=4.0)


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

def _sashes(m: Mesh, a, u, n, depth: float, frame, rows, panes: int, division: int | None = None) -> None:
    """The windows of a wall that starts at a and runs along u, n is its outside: (low, high, [(from, to), ...]) for every storey. A wide window has more than one pair of sashes.

    division tells the shader how they are divided, else every house has its own: 0 fixed lights above wide sashes, 1 above and below narrow ones, 2 wide sashes alone, 3 fixed lights above narrow ones; 4 to 7 are the same with green glass, 8 to 11 without curtains before a room that is lit by day.
    """
    first = int(abs(a[0]) * 7 + abs(a[1]) * 13) % 80  # walls beside each other shall not have the same curtains
    if division is None:
        division = zlib.crc32(m.open.name.encode()) % 4 if getattr(m, "open", None) is not None else 0
    corners_, cells = [], []
    for i, (z0, z1, spans) in enumerate(rows):
        s0, s1 = np.asarray(spans, float).T
        pairs = np.maximum(panes, np.rint((s1 - s0) / 2.5)).astype(int).clip(1)
        c1 = first + np.cumsum(pairs)
        s0, s1, z0, z1 = s0 - 0.015, s1 + 0.015, z0 - 0.015, z1 + 0.015  # no light through the joints
        for s, c, z, v in ((s0, c1 - pairs, z0, i), (s1, c1, z0, i), (s1, c1, z1, i + 1), (s0, c1 - pairs, z1, i + 1)):
            corners_.append(np.c_[a + s[:, None] * u - n * depth, np.full(len(s), z)])
            cells.append(np.c_[c * 2.8, np.full(len(s), (v + 40 * division) * 3.3)])
    at, uv = (np.concatenate([np.stack(part[k:k + 4], 1) for k in range(0, len(part), 4)]).reshape(-1, width) for part, width in ((corners_, 3), (cells, 2)))
    k = np.arange(0, len(at), 4)
    m.add(at, np.concatenate([np.c_[k, k + 1, k + 2], np.c_[k, k + 2, k + 3]]), "window", frame, uv=uv)


def lattice(a, b, bay: float, below: Polygon | None = None) -> np.ndarray:
    """Where the piers of a wall a -> b stand, in metres from a. Over a lower storey, below, they go on in its lines."""
    a, b = np.asarray(a, float)[:2], np.asarray(b, float)[:2]
    length = float(np.hypot(*(b - a)))
    u = (b - a) / length
    if below is not None:
        ring = np.asarray(orient(below).exterior.coords)[:, :2]
        for p, q in zip(ring[:-1], ring[1:]):
            long = float(np.hypot(*(q - p)))
            if long > length + 0.3 and (q - p) @ u > 0.998 * long and abs((a - p) @ [u[1], -u[0]]) < 0.4 and (a - p) @ u > -0.4 and (b - p) @ u < long + 0.4:
                step = long / max(1, round(long / bay))
                at = np.arange(1, round(long / step)) * step - (a - p) @ u
                return at[(at > 0.5 * step) & (at < length - 0.5 * step)]
    count = max(1, round(length / bay))
    return np.arange(1, count) * length / count


def facade(m: Mesh, a, b, base: float, foot: float, storeys: int, sh: float, wall=WHITE, surface: str = "plaster", glass=FRAME_DARK, bay: float = 3.6, pier: float = 0.6,
           sill: float = 0.95, head: float = 0.45, depth: float = 0.35, corner: float = 0.7, parapet: float = 1.0, panes: int = 1, down: int = 0, ground: str = "", pier_colour=None, blank: bool = False, band=None, band_out: float = 0.0, note: bool = True,
           split: int = 1, mullion: float = 0.2, ledge: float = 0.06, fins: float = 0.0, fin_wide: float = 0.3, hood: float = 0.0, stripes=(), units: float = 0.0, pipes: bool = True, axes=None, lintel=None, division: int | None = None, buried: bool = False) -> None:
    """One side of a building: glass set back behind real piers and spandrels, so that light and shade fall on it.

    base is the floor of the first storey, foot the depth to which the wall reaches. down adds storeys below base for a slope.
    ground 'open' leaves the first storey without piers and sill, 'glass' without a sill. blank gives a plain wall.
    band is the colour of the spandrels where it differs from the piers, band_out how far they stand out.
    split divides each bay into so many windows with narrow mullions between them. ledge is how far their sills stand out.
    fins and hood are sunshades that stand out so far: upright ones at the piers, level ones over the windows.
    stripes are bands of other tiles, (from, to, colour) in metres above each floor, with a surface of their own if a fourth word names one. units is the share of windows with an air conditioner (0.4 at most).
    With note=False the rooms behind are not told of these windows. axes are the places of the piers, see lattice(), or of every window: (from, to).
    division is the pattern of the sashes, see _sashes().
    lintel is a panel over the glass, as deep in the wall as the glass itself: (height, surface, colour). head counts from the glass.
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
    levels = [low + i * sh for i in range(storeys + down + 1)]
    lines = [(z + z0, z + z1, colour, *(other or [surface])) for z in levels[:-1] for z0, z1, colour, *other in stripes if not m.far]
    if blank or length < 2 * corner + 0.8:
        face(0, length, foot, top + parapet, 0, surface, wall)
        for z0, z1, colour, name in lines:
            face(0, length, z0, z1, -0.015, name, colour)
        return
    if m.far:
        wide = max(1, round(length / 2.8)) * 2.8
        face(0, length, foot, top, 0, "facade", wall, [(0, (foot - base) / sh * 3.3), (wide, (foot - base) / sh * 3.3), (wide, storeys * 3.3), (0, storeys * 3.3)])
        face(0, length, top, top + parapet, 0, surface, band or wall)
        return
    axes = lattice(a, b, bay) if axes is None else axes
    edge = np.array(axes, float) if np.ndim(axes) == 2 else np.array([corner, *(s + t * pier / 2 for s in axes for t in (-1, 1)), length - corner]).reshape(-1, 2)
    if len(edge) > 1:
        edge = edge[edge[:, 1] - edge[:, 0] > 0.7]
    if not len(edge):  # its piers leave no room for a window
        return face(0, length, foot, top + parapet, 0, surface, wall)
    ribs, bays = [], edge  # narrow mullions between the windows of a bay
    if split > 1:
        parts = []
        for s0, s1 in edge:
            own = split if s1 - s0 > split * (0.7 + mullion) else 1
            w = (s1 - s0 - (own - 1) * mullion) / own
            starts = s0 + np.arange(own) * (w + mullion)
            parts += [(s, s + w) for s in starts]
            ribs += [(s - mullion, s) for s in starts[1:]]
        edge = np.array(parts)
    first_s, last_s = (float(bays.min()), float(bays.max())) if len(bays) else (0.0, length)  # what lies behind the wall ends here, else it comes out of the next wall at a sharp corner
    sill_at = lambda i: 0.12 if ground and i == down else sill
    if m.open is not None and note:
        m.open.sides.append(Side(a, b, np.array([(s0, s1, levels[i] + sill_at(i), levels[i + 1] - head) for i in range(storeys + down) for s0, s1 in edge]), depth))
    if glass in FRAMES:
        _sashes(m, a, u, n, depth, glass, [(z + sill_at(i), z + sh - head, np.array([(corner, length - corner)]) if ground == "open" and i == 0 and not down else edge) for i, z in enumerate(levels[:-1])], panes, division)
    else:
        wide = (len(axes) + 1) * panes * 2.8
        u0, u1 = wide * first_s / length, wide * last_s / length
        face(first_s, last_s, low, top, depth, "office", glass, [(u0, 0), (u1, 0), (u1, (storeys + down) * 3.3), (u0, (storeys + down) * 3.3)])
    if lintel:
        for z in levels[1:]:
            for s0, s1 in bays:
                face(s0, s1, z - head, z - head + lintel[0], depth - 0.015, lintel[1], lintel[2])
        head -= lintel[0]  # from here on it is the wall above the opening
    band = band or wall
    tint = pier_colour or wall
    # A continuous pier runs behind each band. A small lip keeps the two faces apart.
    if band_out == 0 and tint == band:
        band_out = 0.015

    def spandrel(z0, z1, colour):
        out = -band_out
        face(0, length, z0, z1, out, surface, colour)
        for z, up in ((z1, True), (z0, False)):
            if buried and not up and z == foot:
                continue  # underside of the foundation
            p, q = (*(a - n * out), z), (*(b - n * out), z)
            r, s = (*(a + u * last_s - n * depth), z), (*(a + u * first_s - n * depth), z)
            m.quad(p, q, r, s, surface, colour) if up else m.quad(s, r, q, p, surface, colour)

    def bar(s0, s1, z0, z1, out, colour, back=0.0, name=surface):  # a box on the wall without its back
        at = lambda s, d, z: (*(a + u * s + n * d), z)
        v = [at(s0, back, z0), at(s1, back, z0), at(s1, back, z1), at(s0, back, z1), at(s0, out, z0), at(s1, out, z0), at(s1, out, z1), at(s0, out, z1)]
        m.add(v, [[4, 5, 6], [4, 6, 7], [7, 6, 2], [7, 2, 3], [0, 1, 5], [0, 5, 4], [0, 4, 7], [0, 7, 3], [5, 1, 2], [5, 2, 6]], name, colour, solid=False)

    for i, z in enumerate(levels):
        first, last = i == 0, i == storeys + down
        spandrel(foot if first else z - head, top + parapet if last else z + sill_at(i), wall if first else band)
    for z0, z1, colour, name in lines:
        face(0, length, z0, z1, -band_out - 0.015, name, colour)
    walls = np.r_[0.0, bays.ravel(), length].reshape(-1, 2)
    piers = [walls[0], walls[-1], *walls[1:-1]]
    start = low + (sh if ground == "open" and not down else 0)
    apart = -0.03 if band_out == 0.0 and tint != band else 0.0  # two colours never lie in one plane
    for k, (s0, s1) in enumerate(piers + ribs):
        rib = k >= len(piers)
        z0, z1 = foot if k < 2 else start, top  # the mullions run on behind the spandrels
        face(s0, s1, z0, z1, 0.06 if rib else apart, surface, tint)
        for s, turn in ((s0, True), (s1, False)):
            if 0.01 < s < length - 0.01:
                p, q = a + u * s, a + u * s - n * depth
                p, q = (q, p) if turn else (p, q)
                m.quad((*p, z0), (*q, z0), (*q, z1), (*p, z1), surface, tint)
    if fins > 0.0:
        for s in (0.0, *axes, length):
            end = not 0 < s < length
            s = np.clip(s, fin_wide / 2, length - fin_wide / 2)
            bar(s - fin_wide / 2, s + fin_wide / 2, foot if end else start, top + min(parapet, 0.25), fins, tint)
    if hood > 0.0:
        for i in range(storeys + down):
            bar(0.0, length, levels[i + 1] - head, levels[i + 1] - head + 0.14, hood, band, -band_out)
    if ledge > 0.0 and depth > 0.2:  # one slope of tiles for each bay: a campus has twenty thousand
        pale, out = tuple(0.85 * c + 0.05 for c in band), band_out + ledge
        s0, s1 = bays[:, 0] - 0.05, bays[:, 1] + 0.05
        for i in range(storeys + down):
            if sill_at(i) > 0.3:
                at = lambda s, d, z: np.c_[a + s[:, None] * u + n * d, np.full(len(s), levels[i] + sill + z)]
                k = np.arange(len(bays))
                m.add(np.concatenate([at(s0, out, -0.07), at(s1, out, -0.07), at(s0, band_out, 0.015), at(s1, band_out, 0.015)]), np.concatenate([np.c_[k, k + len(k), k + 3 * len(k)], np.c_[k, k + 3 * len(k), k + 2 * len(k)]]), "concrete", pale, solid=False)
    dice = np.random.default_rng([int(abs(v) * 10) for v in (*a, *b)])
    if units > 0.0:
        # They hang one below the other under the same end of a window: where one room of a stack has one, most others have too.
        columns, end = edge[dice.random(len(edge)) < 0.4], 0.5 if dice.random() < 0.5 else -0.5
        middle = columns.mean(1) + 2 * end * np.maximum((columns[:, 1] - columns[:, 0]) / 2 - 0.55, 0.0)
        spots = [(*(a + u * s + n * (max(band_out, 0.0) + 0.02)), levels[i] + sill - 0.70) for s in middle for i in range(storeys + down) if sill_at(i) > 0.8 and dice.random() < units / 0.4]
        m.stamp(conditioner(), spots, compass(a, b))
    if pipes and length > 9.0 and depth > 0.2:
        for s in (corner * 0.4, length - corner * 0.4) if length > 24 else (corner * 0.4,):
            p = a + u * s + n * (max(band_out, fins if s < fin_wide else 0.0) + 0.09)
            m.lathe((*p, foot - 0.6), [(0.055, 0), (0.055, top + 0.75 - foot)], "plaster", tuple(0.8 * c + 0.04 for c in wall), segments=6, solid=False)


def rail(m: Mesh, line, z: float, high: float = 0.32, spacing: float = 6.0, colour=STAINLESS) -> None:
    """A low steel rail on the edge of a roof: a round bar on short posts."""
    line = np.asarray(line, float)[:, :2]
    for p, q in zip(line[:-1], line[1:]):
        long = float(np.hypot(*(q - p)))
        if long < 0.3:
            continue
        tube(m, [(*p, z + high), (*q, z + high)], 0.03, "painted_metal", colour, sides=4)
        for t in np.linspace(0, 1, max(2, round(long / spacing) + 1))[:-1]:
            tube(m, [(*(p + (q - p) * t), z), (*(p + (q - p) * t), z + high)], 0.02, "painted_metal", colour, sides=3)


@lru_cache(2)
def water_tank() -> Mesh:
    """The steel water tank that stands on every roof of Taiwan."""
    m = Mesh()
    for x, y in ((-0.4, -0.4), (0.4, -0.4), (0.4, 0.4), (-0.4, 0.4)):
        tube(m, [(x, y, 0.0), (x, y, 0.5)], 0.045, "painted_metal", STEEL, sides=3)  # hundreds of tanks stand there
    m.lathe((0, 0, 0), [(0.60, 0.42), (0.60, 1.14), (0.63, 1.20), (0.60, 1.26), (0.60, 2.0), (0.0, 2.2)], "painted_metal", (0.50, 0.51, 0.52), segments=8)
    return m


@lru_cache(2)
def condenser() -> Mesh:
    """The larger outdoor unit that stands on a roof, with two fans one above the other. It looks to heading 0."""
    m = Mesh()
    m.box((0, 0, 0.03), (0.95, 0.36, 1.41), "painted_metal", (0.50, 0.50, 0.47))
    for z in (0.46, 1.09):
        _fan(m, -0.1, 0.184, z, 0.27)
    return m


def _fan(m: Mesh, x: float, y: float, z: float, radius: float, guard: bool = True, corners: int = 8) -> None:
    """A dark round opening, with a guard of wire over it, in a face that looks to heading 0."""
    turn = np.linspace(0, 2 * np.pi, corners + 1)[:-1]
    ring = np.c_[x + radius * np.cos(turn), np.full(corners, y), z + radius * np.sin(turn)]
    m.add(ring, [[0, i + 1, i] for i in range(1, corners - 1)], "painted_metal", (0.06, 0.06, 0.06), solid=False)
    for h in (-0.33 * radius, 0.33 * radius) if guard else ():
        half = float(np.sqrt(radius ** 2 - h ** 2))
        m.quad((x + half, y + 0.008, z + h - 0.008), (x - half, y + 0.008, z + h - 0.008), (x - half, y + 0.008, z + h + 0.008), (x + half, y + 0.008, z + h + 0.008), "painted_metal", (0.36, 0.36, 0.34), solid=False)


@lru_cache(2)
def conditioner() -> Mesh:
    """The outdoor unit of an air conditioner on its bracket. It hangs on a wall behind it and looks to heading 0."""
    m = Mesh()
    v = [(x, y, z) for z in (0.06, 0.62) for x, y in ((-0.4, 0.06), (0.4, 0.06), (0.4, 0.36), (-0.4, 0.36))]  # a box without its back
    m.add(v, [[1, 2, 6], [1, 6, 5], [2, 3, 7], [2, 7, 6], [3, 0, 4], [3, 4, 7], [3, 2, 1], [3, 1, 0], [4, 5, 6], [4, 6, 7]], "painted_metal", (0.50, 0.50, 0.47), solid=False)
    _fan(m, -0.10, 0.364, 0.34, 0.22, guard=False, corners=6)  # thousands hang there, high up
    return m


def _yard_floor(m: Campus, shape: Polygon) -> float | None:
    """A cut fills the entire outer ring, including its yard. Small houses inside share that floor."""
    return min((v.base for h in m.houses for v in h.volumes for ring in v.shape.interiors
                if Polygon(ring).covers(shape)), default=None)


def level(m: Campus, shape: Polygon) -> float:
    """Height of the ground floor of a house: the middle height of the terrain around it.

    cuts() takes away the earth that rises above that, and writes the height into the map: the cuts of the neighbours change
    the ground, but the same house needs the same floor before and after. Without that, the heights around a house whose
    ground has been cut end in a flat top just below its floor.
    """
    base = settled(m, shape)
    if base is None:
        base = _yard_floor(m, shape)
    if base is None:
        ground = m.at(*np.asarray(shape.exterior.segmentize(4.0).coords)[:, :2].T)
        top = float(np.percentile(ground, 97))
        base = top + CUT if (np.abs(ground - top) < 0.04).mean() > 0.25 else float(np.median(ground))
    if m.open is not None:
        m.open.grounds.append((shape, base))
    return base


def settled(m: Campus, shape: Polygon) -> float | None:
    """The floor that cuts() has written into the map for this outline."""
    if m.known is None:
        return None
    outlines, heights = m.known
    found = [(outlines.geometries[i].intersection(shape).area / max(outlines.geometries[i].area, shape.area), heights[i]) for i in outlines.query(shape, predicate="intersects")]
    share, height = max(found, default=(0.0, None))
    return height if share > 0.7 else None


def cuts(m: Campus, features: list[dict]) -> list[dict]:
    """Places where the terrain must not rise above the floors of the houses that were built, and before their doors.

    The floors are written into the map, and the doors that way_in() chose: on the levelled ground it would choose others."""
    result = []
    features[:] = [f for f in features if f["tags"].get(DOOR) not in m.chosen]
    features += [{"kind": "worldgen", "type": "door", "shape": "point", "points": m.scene(place[None]).tolist(), "holes": [], "tags": {DOOR: key}} for key, place in m.chosen.items()]
    for house in m.houses:
        for shape, base in house.grounds:
            if settled(m, shape) is None:
                features.append({"kind": "worldgen", "type": "base", "shape": "area", "points": m.scene(np.asarray(shape.exterior.coords)[:, :2]).tolist(), "holes": [], "tags": {BASE: round(base, 3)}})
        low = min(v.base for v in house.volumes)
        bare = [(v.shape, v.base) for v in house.volumes if v.base < low + 1.0 and not any(shape.buffer(0.5).contains(v.shape) for shape, _ in house.grounds)]  # what the builder set down without asking for the ground
        for shape, base in (*house.grounds, *bare):
            ring = Polygon(shape.exterior).buffer(BESIDE, join_style="mitre").simplify(0.5)
            rise = max(0.0, float(m.at(*np.asarray(ring.exterior.coords)[:, :2].T).max()) - base)
            result.append({"ring": m.scene(np.asarray(ring.exterior.coords)[:, :2]).tolist(), "height": base - CUT, "fade": float(np.clip(1.5 * rise, 2.0, 9.0)), "only": "cut",
                           "wall": [m.scene(np.asarray(Polygon(shape.exterior).buffer(CLOSE).exterior.coords)[:, :2]).tolist()]})
        for door in house.doors:
            base = min((b for _, b in house.grounds), key=lambda b: abs(b - door.z), default=door.z)
            out, side = outward(door.heading), rightward(door.heading) * (door.width / 2 + 1.2)
            ring = [door.place - side - out, door.place + side - out, door.place + side + out * 6.5, door.place - side + out * 6.5]
            result.append({"ring": m.scene(np.array(ring)).tolist(), "height": min(door.z, base) - CUT, "fade": 4.0, "only": "cut"})
            if door.main and not door.roof:
                result[-1]["entry"] = house.key
    return result


def lift(m: Campus, features: list[dict], fixed=()) -> bool:
    """A house on a slope is entered where its floor meets the ground: when earth stands higher than the floor before the main door, the floor goes up to it,
    by half a storey at most, and the other side gets a higher base. Changes what cuts() has written into the map; the houses have to be built again then.
    fixed are names of houses whose surroundings are shaped by their builders."""
    settled_, moved = [f for f in features if BASE in f["tags"]], False
    if not settled_:
        return False
    outlines = STRtree([m.shape(f) for f in settled_])
    for house in m.houses:
        door = next((d for d in house.doors if d.main and not d.roof), None)
        levels = [b for _, b in house.grounds]
        if house.name in fixed or door is None or not levels or max(levels) - min(levels) > 0.1 or abs(door.z - levels[0]) > 0.4 or min(v.base for v in house.volumes) < levels[0] - 0.1:
            continue
        ahead = np.array([door.place + outward(door.heading) * t for t in (2.5, 3.5, 4.5, 5.5)])
        more = float(np.clip(np.median(m.at(*ahead.T)) + 0.1 - levels[0], 0.0, 1.6))
        if more < 0.35 or any(_yard_floor(m, shape) is not None for shape, _ in house.grounds):
            continue
        for shape, _ in house.grounds:
            for i in outlines.query(shape, predicate="intersects"):
                own = outlines.geometries[i]
                if own.intersection(shape).area > 0.7 * max(own.area, shape.area) and LIFTED not in settled_[i]["tags"]:
                    settled_[i]["tags"] |= {BASE: round(settled_[i]["tags"][BASE] + more, 3), LIFTED: round(more, 2)}
                    moved = True
    return moved


def rooms(m: Campus, shape: Polygon, base: float, storeys: int, sh: float) -> None:
    """Tell of storeys whose walls block() did not raise."""
    if m.open is not None:
        m.open.volumes.append(Volume(orient(shape), base, storeys, sh))


def windows(m: Campus, a, b, rows, depth: float = 0.0) -> None:
    """Tell of openings (from, to, low, high) in a wall a -> b that facade() did not raise, with glass so far behind it."""
    if m.open is not None and len(rows):
        m.open.sides.append(Side(np.asarray(a, float)[:2], np.asarray(b, float)[:2], np.array(rows, float), depth))


def way_in(m: Campus, house: House) -> None:
    """A plain entrance for a house whose builder gave it none: in a long side, near a path, where the ground is not far from the floor."""
    low = min(v.base for v in house.volumes)
    volume = max((v for v in house.volumes if v.base < low + 1.0), key=lambda v: v.shape.area)
    broad = whole(volume.shape.buffer(-1.0, join_style="mitre").buffer(1.0, join_style="mitre").intersection(volume.shape))  # nobody can stand in a narrow strip at its side
    # A chord that cuts across a shallow corner can lose the only free wall of a small annex.
    ring, best = corners(broad[0] if broad else volume.shape, 0.08), None
    old = m.chosen.get(house.key)
    if old is not None and volume.shape.exterior.distance(Point(old)) > 0.4:
        old = None  # the outline has changed since
    for a, b in zip(ring, np.roll(ring, -1, 0)):
        long = float(np.hypot(*(b - a)))
        if long < 1.6 or volume.shape.exterior.distance(Point((a + b) / 2)) > 0.1:
            continue
        p = (a + b) / 2
        out = outward(compass(a, b))
        ahead = p + out * 3.0
        score = min(long, 30.0) - 6.0 * abs(m.at(*ahead) - volume.base)
        lane = LineString([p + out * 1.0, p + out * (1.7 + LANE)]).buffer(0.8)
        near = [m.built.geometries[i] for i in m.built.query(lane, predicate="intersects")] if m.built is not None else []
        # Once the court has been paved, fit the stairs to the gap in entrance().
        # Its own continuation can already be visible at the end of this lane.
        if old is None:
            near += [q for q in m.flights if q.intersects(lane)]
        near += [v.shape for other in m.houses if other is not house for v in other.volumes if v.base < volume.base + 2.5 and v.shape.intersects(lane)]
        shut = any(v.shape.contains(Point(ahead)) for v in house.volumes if v.base < volume.base + 2.2) or any(q.intersection(volume.shape).area < 0.8 * min(q.area, volume.shape.area) for q in near)
        enclosed = any(yard.contains(Point(ahead)) for yard in m.yards())
        if _room_before(m, p, out, 1.9) < 1.2 + TREAD * _steps(m, p, out, 1.2, volume.base, 1.9) + LANE:
            score -= 12.0  # its steps would have to turn to the side
        if m.ways is not None:
            score -= 0.6 * min(40.0, m.ways.query_nearest(Point(ahead), return_distance=True, all_matches=False)[1][0])
        if old is not None:
            score = -float(np.hypot(*(p - old)))
        # A yard may be the only way in through a neighbouring house. Prefer its open side to a wall.
        score -= 1000.0 * shut + 250.0 * enclosed
        if best is None or score > best[0]:
            best = score, p, long
    if best is not None:
        m.chosen[house.key] = best[1]
        area = sum(v.shape.area * v.storeys for v in house.volumes)
        if area > 2500 and best[2] > 9.0:
            entrance(m, volume.shape, *best[1], volume.base, volume.sh, 5.0, 3.0, min(volume.sh - 0.3, 3.0), PALE)
        else:
            small = volume.shape.area < 200
            entrance(m, volume.shape, *best[1], volume.base, volume.sh, min(best[2] - 1.0, 1.4 if small else 3.0), 1.0 if small else 1.8, min(volume.sh - 0.35, 2.6), PALE, posts_=False, wing=0.5)


def corners(shape: Polygon, simplify: float = 0.35) -> np.ndarray:
    return np.asarray(orient(shape.simplify(simplify)).exterior.coords)[:-1, :2]


def faces(a, b, heading: float, reach: float = 32.0) -> bool:
    return abs((compass(a, b) - heading + 180) % 360 - 180) < reach


def _meant(a, b, which) -> bool:
    return faces(a, b, which) if np.isscalar(which) else LineString([a, b]).distance(Point(which)) < 0.3


def front(shape: Polygon, heading: float, simplify: float = 0.35, near=None) -> tuple[np.ndarray, np.ndarray]:
    """The longest side that faces a compass direction, or the one nearest to a point, from its left to its right end as seen from outside."""
    ring = corners(shape, simplify)
    sides = [(a, b) for a, b in zip(ring, np.roll(ring, -1, 0)) if faces(a, b, heading)]
    return max(sides, key=lambda s: np.hypot(*(s[1] - s[0]))) if near is None else min(sides, key=lambda s: LineString(s).distance(Point(near)))


def block(m: Campus, shape: Polygon, storeys: int, sh: float = 3.6, base: float | None = None, foot: float | None = None, roof=ROOF, blank=(), sides=(), down: int | None = None, simplify: float = 0.35, inside: bool = True, rail: bool = True, over=None, below: Polygon | None = None, cover: str = "concrete", **style) -> tuple[float, float]:
    """A whole building over an outline. Returns the height of its lowest floor above ground and of its roof.

    blank lists the directions of walls without windows, sides pairs of a direction and a style of its own. A point on a wall means this one alone.
    With foot the building stands on another one, otherwise its walls reach below the lowest ground.
    inside=False keeps it free of rooms, rail=False its parapet free of a steel rail.
    over is what stands on it as the next storey, below the outline of the ground floor, so that both walls match.
    cover is the surface of the roof.
    """
    shape = orient(shape.simplify(simplify))
    ground = m.at(*np.asarray(shape.exterior.segmentize(4.0).coords)[:, :2].T)
    base = level(m, shape) if base is None else base
    if m.open is not None and inside:
        m.open.volumes.append(Volume(shape, base, storeys, sh))
    buried = foot is None
    if buried:
        down = max(0, int((base - float(ground.min())) / sh + 0.25)) if down is None else down
        foot = min(float(ground.min()) - 1.0, base - down * sh)
    down = down or 0
    top = base + storeys * sh
    for line in (shape.exterior, *shape.interiors):
        ring = np.asarray(line.coords)[:, :2]
        for a, b in zip(ring[:-1], ring[1:]):
            own = {}
            for heading, extra in sides:
                if _meant(a, b, heading):
                    own.update(extra)
            look = {"axes": lattice(a, b, {**style, **own}.get("bay", 3.6), below) if below is not None else None, **style, "blank": any(_meant(a, b, h) for h in blank), **own}
            if over is not None:
                look["parapet"] = 0.0
            facade(m, a, b, base, foot, storeys, sh, down=down, buried=buried, **look)
    lid(m, shape, top, cover, roof)
    if m.open is not None and inside and style.get("parapet", 1.0) > 0.15:
        m.open.roofs.append((shape, top, style.get("surface", "plaster"), style.get("wall", WHITE)))
        m.crowns.append((m.open, shape, top, style.get("parapet", 1.0), style.get("surface", "plaster"), style.get("wall", WHITE), rail and storeys > 1 and "metal" not in style.get("surface", "plaster")))
    if style.get("parapet", 1.0) > 0.15:
        rim(m, shape, top, top + style.get("parapet", 1.0), 0.22, style.get("surface", "plaster"), style.get("band") or style.get("wall", WHITE), over, style.get("band_out", 0.0))
    return base, top


def plate(m: Mesh, a, b, shape, out: float, back: float, surface: str, colour, **options) -> None:
    """A flat piece on a wall a -> b. shape is an outline in (metres from a, height); it reaches from back to out metres in front of the wall."""
    a, b = np.asarray(a, float)[:2], np.asarray(b, float)[:2]
    u = (b - a) / np.hypot(*(b - a))
    n = np.array([u[1], -u[0]])
    shape = shape if hasattr(shape, "geom_type") else Polygon(shape)
    place = lambda p, d: np.c_[a + p[:, :1] * u + n * d, p[:, 1]]
    for part in getattr(shape, "geoms", [shape]):
        part = orient(part)
        flat = _cut(part.wkb)
        m.add(place(flat, out), np.arange(len(flat)).reshape(-1, 3), surface, colour, **options)
        for line in (part.exterior, *part.interiors):
            p = np.asarray(line.coords)[:, :2]
            k, i = len(p), np.arange(len(p) - 1)
            m.add(np.concatenate([place(p, back), place(p, out)]), np.concatenate([np.c_[i, i + 1, i + k + 1], np.c_[i, i + k + 1, i + k]]), surface, colour, **options)


def downlight(m: Mesh, spot, z: float, heading: float) -> None:
    """A square lamp in a ceiling at height z. After dark it lights the steps below it, see lamps.gd."""
    m.add(np.c_[rect(*spot, 0.45, 0.45, heading), np.full(4, z - 0.006)], [[0, 2, 1], [0, 3, 2]], "lamp", (0.85, 0.82, 0.72), solid=False)


def _doorstep(shape: Polygon, spot: np.ndarray, width: float) -> tuple[np.ndarray, float, float]:
    """Where a door of this width goes that shall be near a spot: its place, heading and width. It never goes around a corner, rather a little aside or narrower."""
    line = orient(shape).exterior
    s = line.project(Point(spot))
    on = lambda d: np.asarray(line.interpolate((s + d) % line.length).coords[0])[:2]
    if np.hypot(*(on(width / 2) - on(-width / 2))) > 0.99 * width:
        return on(0.0), compass(on(-0.6), on(0.6)), width
    ring, best = corners(shape, 0.1), None
    for a, b in zip(ring, np.roll(ring, -1, 0)):
        long, u = float(np.hypot(*(b - a))), (b - a) / max(np.hypot(*(b - a)), 1e-9)
        wide = min(width, long - 0.5)
        if wide < min(width, 1.3):
            continue
        p = a + u * np.clip((on(0.0) - a) @ u, wide / 2 + 0.25, long - wide / 2 - 0.25)
        score = float(np.hypot(*(p - on(0.0))) + 0.1 * np.hypot(*(p - spot))) + 1.5 * (width - wide)
        if best is None or score < best[0]:
            best = score, p, compass(a, b), wide
    return best[1:] if best else (on(0.0), compass(on(-0.6), on(0.6)), width)


def entrance(m: Campus, shape: Polygon, x: float, y: float, base: float, sh: float = 3.6, width: float = 6.0, deep: float = 3.0, high: float = 3.2, colour=WHITE, surface: str = "plaster", posts_: bool = True, frame=DARK, wing: float = 1.2, step=CONCRETE, up: int = 0,
             sign: str | None = None, ink=None, stone=GRANITE, fascia: float = 0.5, guide: bool = True, gable: float = 0.0, saddle=None) -> tuple[np.ndarray, float, float]:
    """A door in the side of a building that is nearest to (x, y), with a roof over it and steps down to the ground. Returns its place, heading and floor.

    up is the storey it leads to, for a door on the uphill side. The main door carries the name of the house (or sign) on the edge of its roof and
    has a guide board beside it; stone is the colour of the polished slabs around the door, None for a door without any. gable is the height of a
    saddle roof over it, saddle its surface and colour where they differ. The letters are dark, or of pale steel on a dark edge.
    """
    p, heading, width = _doorstep(shape, np.array([x, y], float), width)
    out, side = outward(heading), rightward(heading)
    reach = deep + 1.6
    z = base + up * sh
    first = m.open is not None and not m.open.doors
    leaf = min(high - 0.4, 2.7)
    door(m, *(p + out * 0.02), heading, width, z, leaf, frame)
    room = _room_before(m, p, out, width + wing) - LANE
    if first and m.open.key in m.kerbs:
        room = min(room, m.kerbs[m.open.key])
    fall = lambda landing: landing + TREAD * _steps(m, p, out, landing, z + 0.02, width + wing)
    if fall(reach) > room:  # the next house stands so near that the steps would end at its wall
        reach = max(1.2, min(reach, room - TREAD * _steps(m, p, out, 1.2, z + 0.02, width + wing)))
        deep = min(deep, reach)
    if fall(reach) > room + 0.3:
        reach, posts_ = float(np.clip(room, 1.2, 1.8)), False  # posts would stand in the way
        deep = min(deep, reach)
        long = _side_stairs(m, p, heading, width + wing, z + 0.02, reach, step)
    else:
        long = stairs(m, *p, heading, width + wing, z + 0.02, "concrete", step, landing=reach)
    if m.far:
        slab(m, rect(*(p + out * deep / 2), width + wing, deep, heading + 180), z + high, z + high + fascia, surface, colour)
        return p, heading, z
    half = (width + wing) / 2
    if stone is not None:
        left, right = p - side * half, p + side * half
        frame_ = box(0.02, z + 0.02, 2 * half - 0.02, z + high).difference(box(half - width / 2, z - 1, half + width / 2, z + leaf))
        plate(m, left, right, frame_, 0.07, 0.0, "marble", stone)
    # The roof is thin at the wall and has a taller edge that carries the letters.
    over = rect(*(p + out * deep / 2), width + wing, deep, heading + 180)
    slab(m, over, z + high, z + high + 0.22, surface, colour)
    edge = [(p - side * half, p - side * half + out * deep), (p - side * half + out * deep, p + side * half + out * deep), (p + side * half + out * deep, p + side * half)]
    for q, r in edge:
        plate(m, q, r, box(-0.02, z + high - 0.12, float(np.hypot(*(r - q))) + 0.02, z + high - 0.12 + fascia), 0.06, -0.06, surface, colour)
        plate(m, q, r, box(-0.08, z + high - 0.12 + fascia, float(np.hypot(*(r - q))) + 0.08, z + high - 0.07 + fascia), 0.10, -0.10, "painted_metal", STEEL)
    if gable > 0.0:
        z1, tin = z + high - 0.07 + fascia, saddle or (surface, colour)
        eaves = [p + side * t * (half + 0.35) + out * d for t in (-1, 1) for d in (-0.05, deep + 0.4)]
        ridge = [(*(p + out * d), z1 + gable) for d in (-0.05, deep + 0.4)]
        m.quad((*eaves[1], z1), (*ridge[1],), (*ridge[0],), (*eaves[0], z1), *tin)
        m.quad((*eaves[2], z1), (*ridge[0],), (*ridge[1],), (*eaves[3], z1), *tin)
        front_ = [eaves[1] - out * 0.4 + side * 0.35, eaves[3] - out * 0.4 - side * 0.35]
        m.add([(*front_[0], z1), (*front_[1], z1), (*(p + out * deep), z1 + gable * 0.93)], [[0, 1, 2]], surface, colour)
    for t in np.linspace(-half, half, max(2, round(2 * half / 2.4)) + 1)[:-1] + half / max(2, round(2 * half / 2.4)):
        downlight(m, p + side * t + out * deep * 0.5, z + high, heading)
    if posts_:
        for t in (-1, 1):
            q = p + out * (deep - 0.35) + side * t * (width + wing - 0.6) / 2
            slab(m, rect(*q, 0.42, 0.42, heading + 180), z - 0.1, z + high, surface, colour)
    name = sign if sign is not None else m.open.name.split("　")[-1] if first and m.open.kind not in PLAIN_KINDS else ""
    if name:
        size = min(0.72 * fascia, 0.8 * (width + wing) / (1.15 * len(name)))
        ink = ink or (INK if colour[1] > 0.16 else (0.60, 0.60, 0.58))  # green is most of what the eye calls bright
        paint(m, name, (*(p + out * (deep + 0.07)), z + high - 0.12 + (fascia - size) / 2 + 0.02), heading, size, ink, "kai")  # flat: with sides, the names over two hundred doors would need as much as twenty houses
        if guide and first:
            spot = p + out * (long + 1.6) + side * (half + 1.4)
            taken = m.built.query(Point(spot).buffer(1.5), predicate="intersects") if m.built is not None else [v for h in (*m.houses, m.open) for v in h.volumes if v.shape.distance(Point(spot)) < 1.5]
            if not len(taken):
                guide_board(m, *spot, m.at(*spot), heading, name)
    return p, heading, z


PLAIN_KINDS = {"flats", "house", "shed", "offices", "booth", "plant", "parking"}  # nobody writes a name over their doors
ENGLISH = {"工程一館": "Engineering Building I", "化學館": "Chemistry Building", "化工館": "Chemical Engineering Building", "物理館": "Physics Building", "台達館": "Delta Building", "教育館": "Education Building",
           "行政大樓": "Administration Building", "第二綜合大樓": "General Building II", "第三綜合大樓": "General Building III", "第四綜合大樓": "General Building IV", "劉炯朗館": "Dr. C. L. Liu Building", "資訊電機館": "Electrical Engineering & Computer Science Building",
           "材料科技館": "Materials Science & Technology Building", "工程三館": "Engineering Building III", "工科館": "Engineering & System Science Building", "生命科學一館": "Life Science Building I", "生命科學二館": "Life Science Building II",
           "生物科技館": "Biological Science & Technology Building", "人文社會學院": "College of Humanities & Social Sciences", "人文社會館": "Humanities & Social Science Building", "台積館": "TSMC Building", "旺宏館": "Macronix Building", "學習資源中心": "Learning Resources Center",
           "風雲樓": "Feng Yun Building", "水木生活中心": "Shui Mu Student Center", "蒙民偉樓": "Mong Man Wai Building", "體育館": "Gymnasium", "桌球館": "Table Tennis Arena", "名人堂": "Hall of Fame", "小吃部": "Food Court", "李存敏館": "Lee Tsen Min Building",
           "資電館": "Electrical Engineering & Computer Science Building", "捷英文物館": "Heritage Museum, Jie Ying Hall", "王默人周安儀文學館": "Museum of Literature", "宏亮美術館": "Museum of Art", "清華實驗室": "Tsing Hua Laboratory",
           "竹師教育學院": "College of Education", "創新育成大樓": "Innovation & Incubation Center", "駐衛警察隊": "Campus Security", "清華會館": "Guest House",
           "浩然圖書資訊中心": "Hao Ran Library & Information Center", "工程四館": "Engineering Building IV", "工程五館": "Engineering Building V", "工程六館": "Engineering Building VI", "工程二館": "Engineering Building II",
           "科學一館": "Science Building I", "科學二館": "Science Building II", "科學三館": "Science Building III", "管理一館": "Management Building I", "管理二館": "Management Building II", "綜合一館": "Assembly Building I",
           "人社一館": "Humanities Building I", "人社二舘": "Humanities Building II", "人社三館": "Humanities Building III", "電子資訊大樓": "Microelectronics & Information Research Center", "資訊技術服務中心": "Information Technology Service Center",
           "學生活動中心": "Student Activity Center", "中正堂": "Auditorium", "游泳館": "Swimming Pool", "綜合球館": "Indoor Arena", "羽球館": "Badminton Hall", "第二餐廳": "Restaurant II", "奈米電子研究大樓": "Nano Electronics Research Building",
           "固態電子系統大樓": "Solid State Electronics Building", "環境工程研究所": "Institute of Environmental Engineering", "田家炳光電大樓": "Photonics Building"}


def guide_board(m: Mesh, x: float, y: float, z: float, heading: float, name: str, more=(), wide: float = 1.75) -> None:
    """The black board that stands before every house of the campus: two posts, a round bar over them, white words in two languages."""
    if getattr(m, "far", False):
        return
    out, side = outward(heading), rightward(heading)
    black, c = (0.022, 0.021, 0.022), np.array([x, y])
    english = ENGLISH.get(name, "")
    rows = [(name, 0.21, "hei")] + ([(english, 0.085, "latin")] if english else [])
    for zh, en in more:
        rows += [(zh, 0.13, "hei"), (en, 0.065, "latin")]
    tall = sum(size * 1.55 for _, size, _ in rows) + 0.22
    foot = 1.75 - tall if tall < 1.2 else 0.45
    for t in (-1, 1):
        m.box((*(c + side * t * (wide / 2 + 0.05)), z - 0.4), (0.075, 0.075, foot + tall + 0.52), "painted_metal", black, heading=heading)
    m.box((*c, z + foot), (wide, 0.045, tall), "painted_metal", black, heading=heading)
    tube(m, [(*(c - side * (wide / 2 + 0.24)), z + foot + tall + 0.10), (*(c + side * (wide / 2 + 0.24)), z + foot + tall + 0.10)], 0.045, "painted_metal", black, sides=8)
    top = z + foot + tall - 0.11
    for words, size, font in rows:
        size = min(size, 0.92 * wide / outlines(words, font)[1])
        top -= size * 1.12
        paint(m, words, (*(c + out * 0.026), top), heading, size, (0.72, 0.72, 0.70), font)
        top -= size * 0.43


def rim(m: Mesh, shape: Polygon, low: float, high: float, width: float, surface: str, colour, over=None, out: float = 0.0) -> None:
    """The inner side and the top of a parapet. Where over, a higher part of the house, stands at the edge there is none; its outer side is made here then."""
    inner = shape.buffer(-width, join_style="mitre")
    if inner.is_empty:
        return
    if over is not None:
        wall = shape.buffer(out, join_style="mitre").difference(inner).difference(over.buffer(max(out, 0.0) + 0.02, join_style="mitre"))
        for part in getattr(wall, "geoms", [wall]):
            if part.geom_type == "Polygon" and part.area > 0.1:
                m.prism(orient(part).exterior.coords, low, high, surface, colour, holes=[h.coords for h in part.interiors])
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
    """Rows of solar panels on a roof, tilted to the south. They end before the edge of the roof."""
    a = np.radians(-heading)
    u, v = np.array([np.cos(a), np.sin(a)]), np.array([-np.sin(a), np.cos(a)])
    deep = d / rows
    roofs = [shape for shape, top, *_ in m.open.roofs if abs(top - z) < 1.5] if getattr(m, "open", None) is not None else []
    free = union_all(roofs).buffer(-0.9) if roofs else None
    for k in range(rows):
        c = np.array([x, y]) + v * (-d / 2 + deep * (k + 0.5))
        p, q = c - v * deep * 0.42, c + v * deep * 0.42
        left, right = -w / 2, w / 2
        for e in (p, q) if free is not None else ():
            line = LineString([e + u * left, e + u * right]).intersection(free) if right > left else LineString()
            along = (np.asarray(max(getattr(line, "geoms", [line]), key=lambda part: part.length).coords).reshape(-1, 2) - c) @ u
            left, right = (along.min(), along.max()) if len(along) > 1 else (0.0, 0.0)
        if right - left > 1.0:
            m.quad((*(p + u * left), z + 0.35), (*(p + u * right), z + 0.35), (*(q + u * right), z + 0.35 + 0.16 * deep), (*(q + u * left), z + 0.35 + 0.16 * deep), "glass", SOLAR, solid=False)


LANE, TREAD = 1.5, 0.34  # metres that stay free between the foot of outdoor steps and the next house, and of one step


def _room_before(m: Campus, p, out, width: float, far: float = 14.0) -> float:
    """Metres before a wall until the next house, another wing of this one, or the steps before another door."""
    if m.built is None:
        return far
    lane = LineString([p + out * 0.6, p + out * far]).buffer(width / 2 - 0.1, cap_style="flat")
    parts = [m.built.geometries[i].intersection(lane) for i in m.built.query(lane, predicate="intersects")] + [q.intersection(lane) for q in m.flights if q.intersects(lane)]
    starts = [float(((get_coordinates(q) - p) @ out).min()) for q in parts if q.area > 0.05]
    return min((s for s in starts if s > 0.7), default=far)  # what begins at the door is a porch that the map shows


def _steps(m: Campus, p, out, landing: float, top: float, width: float, tread: float = TREAD) -> int:
    """How many steps lead down to the ground from a landing before a wall, on its lower side where the ground falls along the wall."""
    count, feet = 0, p + np.array([out[1], -out[0]]) * width * np.array([[-0.45], [0.0], [0.45]])
    while count < 60 and top - 0.16 * count > float(np.min(m.at(*(feet + out * (landing + tread * count)).T))) + 0.05:
        count += 1
    return count


def _side_stairs(m: Campus, p, heading: float, width: float, top: float, deep: float, colour) -> float:
    """A landing before a door, and steps that lead down from it along the wall, where the next house stands too near. Returns how far the landing reaches."""
    out, side = outward(heading), rightward(heading)
    way = lambda s: p + out * (deep / 2 + 0.05) + side * s * width / 2
    free = {s: _room_before(m, way(s), side * s, deep) for s in (-1, 1)}
    fall = {s: TREAD * _steps(m, way(s), side * s, 0.05, top, deep) for s in (-1, 1)}
    s = min((-1, 1), key=lambda s: (free[s] - LANE < fall[s], fall[s]))
    low = min(m.at(*(p + out * deep + side * t * width / 2)) for t in (-1, 1)) - 0.6
    slab(m, rect(*(p + out * deep / 2), width, deep, heading + 180), low, top, "concrete", colour)
    line = np.array([p - side * s * (width / 2 + 0.15), p - side * s * (width / 2 + 0.15) + out * (deep + 0.15), p + side * s * width / 2 + out * (deep + 0.15)])
    wall_along(m, line, low, np.full(3, top + (0.95 if fall[s] > 2.5 * TREAD else 0.25)), 0.3, "concrete", colour)
    stairs(m, *way(s), heading - 90 * s, deep - 0.1, top, "concrete", colour, landing=0.05)
    m.flights.append(Polygon(rect(*(p + out * (deep / 2 + 0.15)), width + 0.6, deep + 0.3, heading + 180)))
    return deep


def ramp(m: Mesh, begin, end, low: float, high: float, sunk: float, width: float) -> None:
    """What carries the feet from the edge of a floor down over steps. It goes on for one step more, into the ground."""
    wall_along(m, np.array([begin, end]), low, np.array([high - 0.01, sunk - 0.01]), width - 0.02, "ramp", CONCRETE)


def stairs(m: Campus, x: float, y: float, heading: float, width: float, top: float, surface: str = "concrete", colour=CONCRETE, tread: float = TREAD, landing: float = 1.4, cheeks: bool | tuple = True) -> float:
    """Steps down from the front of a door at (x, y), facing heading as a compass direction, until they reach the ground. Returns their length. cheeks are the walls beside them, with a surface and colour of their own if two words name them.

    The player glides over slopes but hangs on edges, so an unseen ramp over the edges of the steps carries the feet.
    """
    c, out, side = np.array([x, y], float), outward(heading), rightward(heading)
    count = _steps(m, c, out, landing, top, width, tread)
    deep = landing + tread * count
    m.flights.append(Polygon(rect(*(c + out * (deep / 2 + 0.05)), width + 0.6, deep, heading + 180)))
    if m.far:
        return landing
    line = np.array([c, c + out * landing, c + out * (deep + 0.02)])
    low = min(top - 0.16 * count, m.at(*line[-1])) - 0.6
    slab(m, rect(*(c + out * landing / 2), width, landing, heading + 180), low, top, surface, colour)
    if count:
        for k in range(count):
            z = top - 0.16 * (k + 1)
            if cheeks:  # the side walls and the next tread cover all but the top and the riser
                a = c + out * (landing + tread * k)
                left, right = a + side * width / 2, a - side * width / 2
                p, q = left + out * tread, right + out * tread
                m.quad((*left, z), (*right, z), (*q, z), (*p, z), surface, colour, solid=False)
                bottom = low if k + 1 == count else z - 0.16
                m.quad((*q, bottom), (*p, bottom), (*p, z), (*q, z), surface, colour, solid=False)
            else:
                slab(m, rect(*(c + out * (landing + tread * (k + 0.5))), width, tread, heading + 180), low, z, surface, colour, solid=False)
        ramp(m, line[1], c + out * (deep + tread), low, top, top - 0.16 * (count + 1), width)
    if cheeks:
        for s in (-1, 1):
            wall_along(m, line + side * s * (width / 2 + 0.15), low, np.array([top + 0.25, top + 0.25, top - 0.16 * count + 0.25]), 0.3, *(cheeks if isinstance(cheeks, tuple) else (surface, colour)))
    if count > 2:  # steel handrails, one more in the middle of wide steps
        begin, end = c + out * (landing - 0.25), c + out * (deep + 0.15)
        for t in (-width / 2 + 0.12, width / 2 - 0.12) if width < 7.5 else (-width / 2 + 0.12, 0.0, width / 2 - 0.12):
            p, q = (*(begin + side * t), top), (*(end + side * t), top - 0.16 * count)
            for h in (0.55, 0.88):
                tube(m, [(*p[:2], p[2] + h), (*q[:2], q[2] + h)], 0.022, "painted_metal", STAINLESS, sides=5)
            for k in np.linspace(0, 1, max(2, round(np.hypot(*(end - begin)) / 1.6) + 1)):
                r = np.array(p) * (1 - k) + np.array(q) * k
                tube(m, [(*r[:2], r[2] - 0.2), (*r[:2], r[2] + 0.88)], 0.022, "painted_metal", STAINLESS, sides=4)
    return deep


def door(m: Mesh, x: float, y: float, heading: float, width: float, z: float, height: float = 2.6, frame=DARK, leaves: int = 4, real: bool = True) -> None:
    """A glass door in front of a wall, facing heading. In a house it becomes an opening that one can walk through, unless real=False."""
    if real and getattr(m, "open", None) is not None:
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
    parts, wide = outlines(words, font, 1.2 if size > 0.8 else 2.2)
    start = {"left": 0.0, "centre": -wide / 2, "right": -wide}[align]
    for part in parts:
        part = part.simplify(0.012 if size > 0.15 else 0.025)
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
        tall = min((size or share * 0.72) * scale, 0.92 * width / max(sum(1.0 if ord(c) > 255 else 0.56 for c in words), 1.0))  # no letter beyond the edge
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
