"""Parts that the landmarks of Hsinchu share: walls with windows, tiled roofs of southern Fujian, ridges, columns, stairs.

Everything is drawn in the axes of one building, see Placed: x to the right as seen by somebody who
stands in front of it, y into the building, z up from its floor. The front lies on y = 0.
"""

from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache

import numpy as np
from PIL import ImageColor
from scipy.interpolate import splev, splprep
from scipy.spatial import cKDTree
from shapely import constrained_delaunay_triangles, from_wkb
from shapely.affinity import affine_transform, translate
from shapely.geometry import Point, Polygon
from shapely.geometry.polygon import orient
from shapely.ops import unary_union

from .. import lettering
from ..colour import to_linear
from ..mesh import Mesh

OSM = {"source": "OpenStreetMap", "license": "ODbL 1.0", "credit": "© OpenStreetMap contributors", "url": "https://www.openstreetmap.org/copyright"}


def tone(name: str, strength: float = 0.72) -> tuple:
    """Reflectance for a colour picked from a sunlit photo."""
    return tuple(float(v) * strength for v in to_linear(np.array(ImageColor.getrgb(name)[:3]) / 255))


GRANITE, CONCRETE, PALE, DARK = tone("#b5ada0"), tone("#a9a69e"), tone("#d9d3c6"), (0.035, 0.035, 0.038)
PANE, WATER = (0.030, 0.042, 0.050), (0.030, 0.045, 0.032)
TILE_RED, SOFFIT, COLUMN = tone("#b0694f", 0.66), tone("#5d2c20"), tone("#4a3128")
RIDGE_CREAM, RIDGE_BLUE, RIDGE_GREEN = tone("#c9c3ae"), tone("#3d5f94"), tone("#3f7a62")


class Placed(Mesh):
    """Draws into another mesh, in the axes of a building that faces the compass direction heading."""

    def __init__(self, target: Mesh, x: float, y: float, z: float, heading: float):
        a = np.radians(heading)
        self.target, self.origin, self.heading = target, np.array([x, y, z], float), heading
        self.axes = np.array([[-np.cos(a), np.sin(a), 0.0], [-np.sin(a), -np.cos(a), 0.0], [0.0, 0.0, 1.0]])

    def add(self, vertices, faces, surface, colour=(0.5, 0.5, 0.5), **options) -> None:
        self.target.add(self.world(vertices), faces, surface, colour, **options)

    def world(self, points) -> np.ndarray:
        return self.origin + np.asarray(points, float).reshape(-1, 3) @ self.axes

    def local(self, x, y) -> np.ndarray:
        """Map position in the axes of the building, as (n, 2)."""
        return (np.c_[np.atleast_1d(x), np.atleast_1d(y)] - self.origin[:2]) @ self.axes[:2, :2].T

    def side(self, x: float, y: float, turn: float, z: float = 0.0) -> "Placed":
        """Axes of another wall: its left end stands at (x, y), turned clockwise by turn degrees."""
        return Placed(self, x, y, z, 180.0 + turn)


@dataclass
class Plot:
    """An outline on the map as an upright box: middle of the front, direction the front faces, width and depth."""
    x: float
    y: float
    heading: float
    width: float
    depth: float

    def placed(self, mesh: Mesh, z: float) -> Placed:
        return Placed(mesh, self.x, self.y, z, self.heading)

    def ring(self, grow: float = 0.0) -> np.ndarray:
        w, d = self.width / 2 + grow, self.depth
        return self.placed(Mesh(), 0.0).world([(-w, -grow, 0), (w, -grow, 0), (w, d + grow, 0), (-w, d + grow, 0)])[:, :2]


def plot(points, facing: float) -> Plot:
    """The smallest rectangle around an outline. Its front is the side that looks most towards the compass direction facing."""
    shape = Polygon(points) if not hasattr(points, "minimum_rotated_rectangle") else points
    ring = np.array(orient(shape.minimum_rotated_rectangle).exterior.coords)[:4]
    best = None
    for i in range(4):
        a, b, c = ring[i], ring[(i + 1) % 4], ring[(i + 2) % 4]
        out = np.array([b[1] - a[1], a[0] - b[0]]) / np.hypot(*(b - a))
        heading = float(np.degrees(np.arctan2(out[0], out[1])) % 360)
        off = abs((heading - facing + 180) % 360 - 180)
        if best is None or off < best[0]:
            best = off, Plot(*((a + b) / 2).tolist(), heading, float(np.hypot(*(b - a))), float(np.hypot(*(c - b))))
    return best[1]


def named(features: list[dict], name: str, kinds=("building",), near=None, reach: float = 400.0) -> dict:
    """The largest area of the map with this name. near keeps places of the same name elsewhere out."""
    found = [f for f in features if f["kind"] in kinds and f["shape"] == "area" and f["tags"].get("name") == name]
    if near is not None:
        found = [f for f in found if np.hypot(*(np.mean(f["points"], 0) - near)) < reach]
    if not found:
        raise LookupError(f"not on the map: {name}")
    return max(found, key=lambda f: Polygon(f["points"]).area)


def around(features: list[dict], shape, kinds=("building",)) -> list[dict]:
    """Areas of the map whose middle lies inside a shape."""
    x0, y0, x1, y1 = shape.buffer(300).bounds  # a whole city is on the map, so most areas are sorted out by their first corner
    near = [f for f in features if f["kind"] in kinds and f["shape"] == "area" and x0 < f["points"][0][0] < x1 and y0 < f["points"][0][1] < y1]
    return [f for f in near if shape.contains(Polygon(f["points"]).buffer(0).representative_point())]


class Claim:
    """The land a landmark covers in the scene that is being built. site() sets it, because replaces() is not told the frame."""

    def __init__(self) -> None:
        self.shape = None

    def set(self, *shapes) -> None:
        self.shape = unary_union([s if hasattr(s, "geom_type") else Polygon(s) for s in shapes])
        self.box = self.shape.bounds

    def holds(self, feature: dict, kinds=("building", "building:part")) -> bool:
        if self.shape is None or feature["kind"] not in kinds or feature["shape"] != "area":
            return False
        x, y = feature["points"][0]
        if not (self.box[0] - 200 < x < self.box[2] + 200 and self.box[1] - 200 < y < self.box[3] + 200):
            return False
        return self.shape.contains(Polygon(feature["points"]).buffer(0).representative_point())


def levels(ground, ring) -> tuple[float, float]:
    """Usual and lowest height of the ground along an outline."""
    line = np.array(Polygon(ring).exterior.segmentize(2.0).coords)[:, :2]
    z = np.asarray(ground(line[:, 0], line[:, 1]), float)
    return float(np.median(z)), float(z.min())


def level(ground, ring, fade: float = 8.0, lower: float = 0.0) -> dict:
    """An entry for site(): this ground becomes flat at its own middle height."""
    return {"ring": np.asarray(ring, float)[:, :2].tolist(), "height": levels(ground, ring)[0] - lower, "fade": fade}


# --- simple bodies ---------------------------------------------------------------------------------------------

_BOX = np.array([[0, 1, 5], [0, 5, 4], [1, 2, 6], [1, 6, 5], [2, 3, 7], [2, 7, 6], [3, 0, 4], [3, 4, 7], [4, 5, 6], [4, 6, 7], [3, 2, 1], [3, 1, 0]])


def blocks(m: Mesh, rows, surface: str, colour, bottom: bool = False, **options) -> None:
    """Upright boxes given as (x0, x1, y0, y1, z0, z1)."""
    r = np.asarray(rows, float).reshape(-1, 6)
    if not len(r):
        return
    x0, x1, y0, y1, z0, z1 = r.T
    v = np.stack([np.stack(c, -1) for c in ((x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0), (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1))], 1)
    faces = _BOX if bottom else _BOX[:10]
    m.add(v.reshape(-1, 3), (faces[None] + 8 * np.arange(len(r))[:, None, None]).reshape(-1, 3), surface, colour, **options)


def block(m: Mesh, x0, x1, y0, y1, z0, z1, surface: str, colour, **options) -> None:
    blocks(m, [(x0, x1, y0, y1, z0, z1)], surface, colour, **options)


def stairs(m: Mesh, x0: float, x1: float, y: float, low: float, high: float, surface: str, colour, run: float = 0.32, rise: float = 0.16, foot: float = 0.4) -> float:
    """Steps that climb inward and end at y on the level high. Returns where the lowest step starts."""
    n = max(1, int(np.ceil((high - low) / rise - 1e-6)))
    h = (high - low) / n
    blocks(m, [(x0, x1, y - (n - i) * run, y, low - foot, low + (i + 1) * h) for i in range(n)], surface, colour)
    return y - n * run


def railing(m: Mesh, path, height: float = 1.05, colour=tone("#8f9290"), post: float = 2.0, bars: int = 3, width: float = 0.045, surface: str = "painted_metal") -> None:
    """Posts and level bars along a line of points."""
    p = np.asarray(path, float)
    up = np.array([0, 0, 1.0])
    for a, b in zip(p, p[1:]):
        length = np.linalg.norm(b - a)
        if length < 0.05:
            continue
        for k in range(bars):
            h = height * (k + 1) / bars
            m.beam(a + up * h, b + up * h, width * (1.3 if k == bars - 1 else 0.7), width * (1.3 if k == bars - 1 else 0.7), surface, colour, solid=False)
        n = max(1, round(length / post))
        for i in range(n + 1):
            q = a + (b - a) * i / n
            m.beam(q, q + up * height, width, width, surface, colour, solid=False)


def balustrade(m: Mesh, path, height: float = 0.95, surface: str = "stone", colour=GRANITE, post: float = 2.0, thick: float = 0.16) -> None:
    """A stone parapet: posts with a cap, slabs between them. Paths run along x or y of the building."""
    p = np.asarray(path, float)
    for a, b in zip(p, p[1:]):
        length = float(np.hypot(*(b - a)[:2]))
        if length < 0.1:
            continue
        n = max(1, round(length / post))
        u = (b - a) / length
        for i in range(n + 1):
            q = a + (b - a) * i / n
            blocks(m, [(q[0] - thick * 0.75, q[0] + thick * 0.75, q[1] - thick * 0.75, q[1] + thick * 0.75, q[2], q[2] + height * 1.15)], surface, colour)
        for i in range(n):
            s, e = a + (b - a) * i / n + u * thick * 0.7, a + (b - a) * (i + 1) / n - u * thick * 0.7
            up = np.array([0, 0, 1.0])
            m.beam(s + up * height * 0.45, e + up * height * 0.45, thick * 0.6, height * 0.62, surface, colour)
            m.beam(s + up * height * 0.92, e + up * height * 0.92, thick, height * 0.14, surface, colour)


def column(m: Mesh, x: float, y: float, z: float, height: float, radius: float, surface: str, colour, base=None, segments: int = 10, capital=None) -> None:
    """A round column. base and capital are colours of a stone foot and of a head."""
    low, high = 0.0, height
    if base:
        m.lathe((x, y, z), [(radius * 1.45, 0), (radius * 1.45, 0.10), (radius * 1.65, 0.22), (radius * 1.45, 0.36), (radius * 1.05, 0.42)], "stone", base, segments=segments)
        low = 0.40
    if capital:
        m.lathe((x, y, z), [(radius * 0.95, height - 0.34), (radius * 1.15, height - 0.24), (radius * 1.5, height - 0.12), (radius * 1.5, height)], surface, capital, segments=segments)
        high = height - 0.3
    m.lathe((x, y, z), [(radius, low), (radius, low + (high - low) * 0.4), (radius * 0.92, high)], surface, colour, segments=segments)


# --- walls with openings ---------------------------------------------------------------------------------------

def opening(x: float, z: float, w: float, h: float) -> Polygon:
    """A window or door: middle, sill, width, height."""
    return Polygon([(x - w / 2, z), (x + w / 2, z), (x + w / 2, z + h), (x - w / 2, z + h)])


def arch(x: float, z: float, w: float, h: float, rise: float | None = None, segments: int = 10) -> Polygon:
    """An opening with a round top. rise is the height of the curve, a half circle by default."""
    r = w / 2
    rise = r if rise is None else rise
    radius = (r * r + rise * rise) / (2 * rise)
    half = np.arcsin(min(1.0, r / radius)) if rise <= r else np.pi / 2
    t = np.linspace(half, -half, segments + 1)
    top = np.c_[x + radius * np.sin(t), z + h - radius + radius * np.cos(t)]
    return Polygon([(x - r, z), (x + r, z), *top])


def disc(x: float, z: float, radius: float, segments: int = 20) -> Polygon:
    t = np.linspace(0, 2 * np.pi, segments, endpoint=False)
    return Polygon(np.c_[x + radius * np.cos(t), z + radius * np.sin(t)])


@lru_cache(8192)
def _cut(wkb: bytes):
    shape = from_wkb(wkb)
    flat, lines = [], []
    for part in getattr(shape, "geoms", [shape]):
        if part.geom_type != "Polygon" or part.area < 1e-5:
            continue
        part = orient(part)
        flat += [np.asarray(orient(t).exterior.coords)[:3, :2] for t in constrained_delaunay_triangles(part).geoms]
        lines += [np.asarray(line.coords)[:, :2] for line in (part.exterior, *part.interiors)]
    return np.concatenate(flat) if flat else np.zeros((0, 2)), lines


def panel(m: Mesh, shape, y: float, surface: str, colour, depth: float = 0.0, front: bool = True, back: bool = False, edge=None, **options) -> None:
    """A flat upright shape in x and z that looks to the front. depth is the thickness that shows along its border."""
    flat, lines = _cut(shape.wkb)
    order = np.arange(len(flat)).reshape(-1, 3)
    at = lambda p, d: np.c_[p[:, 0], np.full(len(p), y + d), p[:, 1]]
    if front:
        m.add(at(flat, 0.0), order, surface, colour, **options)
    if back:
        m.add(at(flat, depth), order[:, ::-1], surface, colour, **options)
    if depth > 0:
        rim_surface, rim_colour = edge or (surface, colour)
        for line in lines:
            p, q = line[:-1], line[1:]
            i, k = np.arange(len(p)), len(p)
            m.add(np.concatenate([at(p, 0.0), at(q, 0.0), at(q, depth), at(p, depth)]), np.concatenate([np.c_[i, i + 2 * k, i + k], np.c_[i, i + 3 * k, i + 2 * k]]), rim_surface, rim_colour, **options)


def glazing(m: Mesh, hole: Polygon, y: float, bars: tuple[int, int] = (2, 3), colour=tone("#e8e6de"), pane=PANE, frame: float = 0.07, surface: str = "painted_metal", glass: str = "glass") -> None:
    """Pane, frame and bars of a window that stands in an opening. bars counts the fields across and up."""
    panel(m, hole, y + 0.03, glass, pane)
    inner = hole.buffer(-frame, join_style="mitre")
    if inner.is_empty:
        return
    panel(m, hole.difference(inner), y, surface, colour, solid=False)
    x0, z0, x1, z1 = hole.bounds
    t = frame * 0.45
    strips = [Polygon([(x - t, z0), (x + t, z0), (x + t, z1), (x - t, z1)]) for x in np.linspace(x0, x1, bars[0] + 1)[1:-1]]
    strips += [Polygon([(x0, z - t), (x1, z - t), (x1, z + t), (x0, z + t)]) for z in np.linspace(z0, z1, bars[1] + 1)[1:-1]]
    if strips:
        panel(m, unary_union(strips).intersection(inner), y, surface, colour, solid=False)


def wall(m: Mesh, outline, holes, surface: str, colour, y: float = 0.0, reveal: float = 0.18, bars=(2, 3), trim=None, frame=tone("#e8e6de"), pane=PANE, filled: bool = True, edge=None, **glass) -> None:
    """A wall with openings that lie back by reveal. outline is (x0, z0, x1, z1) or a shape. trim draws a surround: (width, step, surface, colour)."""
    if not hasattr(outline, "difference"):
        x0, z0, x1, z1 = outline
        outline = Polygon([(x0, z0), (x1, z0), (x1, z1), (x0, z1)])
    holes = list(holes)
    body = outline.difference(unary_union(holes)) if holes else outline
    panel(m, body, y, surface, colour)
    rims = [h for h in holes if outline.intersects(h)]
    for hole in rims:
        ring = Polygon(hole.exterior.coords[::-1])
        _, lines = _cut(ring.wkb)
        for line in lines:
            p, q = line[1:], line[:-1]
            i, k = np.arange(len(p)), len(p)
            at = lambda s, d: np.c_[s[:, 0], np.full(len(s), y + d), s[:, 1]]
            rim_surface, rim_colour = edge or (surface, colour)
            m.add(np.concatenate([at(p, 0.0), at(q, 0.0), at(q, reveal), at(p, reveal)]), np.concatenate([np.c_[i, i + 2 * k, i + k], np.c_[i, i + 3 * k, i + 2 * k]]), rim_surface, rim_colour)
        if trim:
            width, step, trim_surface, trim_colour = trim
            around_it = hole.buffer(width, join_style="mitre").difference(hole)
            panel(m, around_it, y - step, trim_surface, trim_colour, depth=step, solid=False)
        if filled:
            glazing(m, hole, y + reveal, bars, frame, pane, **glass)


def moulding(m: Mesh, x0: float, x1: float, steps, surface: str, colour, y: float = 0.0, ends: bool = True, **options) -> None:
    """Straight bands along a wall: [(z0, z1, how far it stands out), ...]."""
    for z0, z1, out in steps:
        e = out if ends else 0.0
        blocks(m, [(x0 - e, x1 + e, y - out, y + 0.02, z0, z1)], surface, colour, bottom=True, **options)


def sign(m: Mesh, text: str, x: float, y: float, z: float, size: float, colour=tone("#e0dcd0"), font: str = "kai", vertical: bool = False, depth: float = 0.04, surface: str = "painted_metal", align: str = "centre") -> None:
    """Letters on a wall of the building, readable from its front. Up to a depth of 2 cm they are painted: faces only, coarser when small."""
    if depth <= 0.02:
        for i, line in enumerate(text if vertical else [text]):
            shapes, width = lettering.outlines(line, font)
            start = {"left": 0.0, "centre": -width / 2, "right": -width}[align]
            for shape in shapes:
                panel(m, affine_transform(shape.simplify(0.006 / size), [size, 0, 0, size, x + start * size, z - i * size * 1.15]), y - depth, surface, colour, solid=False)
        return
    lettering.write(m, text, (x, y, z), 180.0, size, depth, surface, colour, font, align, vertical)


def plaque(m: Mesh, text: str, x: float, y: float, z: float, w: float, h: float, size: float, ground=tone("#2a1a12"), rim=tone("#b08a3c"), ink=tone("#d8b35a"), font: str = "kai") -> None:
    """A framed name board, written from right to left as on temples."""
    block(m, x - w / 2 - 0.06, x + w / 2 + 0.06, y - 0.06, y + 0.1, z - 0.06, z + h + 0.06, "painted_metal", rim, bottom=True, solid=False)
    block(m, x - w / 2, x + w / 2, y - 0.09, y, z, z + h, "wood", ground, bottom=True, solid=False)
    step = (w - 0.1) / len(text)
    for i, letter in enumerate(text[::-1]):
        sign(m, letter, x - w / 2 + 0.05 + step * (i + 0.5), y - 0.09, z + (h - size) / 2 + size * 0.08, size, ink, font, depth=0.015)


# --- tiled roofs -----------------------------------------------------------------------------------------------

@dataclass
class Slope:
    """One side of a curved roof over a straight eave from start to end, rising inward."""
    start: np.ndarray
    end: np.ndarray
    inward: np.ndarray
    run: float
    rise: float
    hips: tuple = (0.0, 0.0)  # how far the hips cut in at both ends
    stop: float = 1.0  # share of the slope that is built
    sag: float = 0.10
    lift: float = 0.0  # how much the corners turn up
    reach: float = 3.0  # length of the part that turns up
    crown: float = 0.0  # how much the ends of the ridge rise

    @property
    def length(self) -> float:
        return float(np.linalg.norm((self.end - self.start)[:2]))

    def limit(self, x) -> np.ndarray:
        x = np.asarray(x, float)
        t = np.full(x.shape, self.stop)
        for d, hip in ((x, self.hips[0]), (self.length - x, self.hips[1])):
            if hip > 0:
                t = np.where(d < hip, np.minimum(t, d / self.run), t)
        return np.maximum(t, 0.0)

    def at(self, x, t) -> np.ndarray:
        """Point x metres along the eave and the share t up the slope."""
        x, t = np.broadcast_arrays(np.asarray(x, float), np.asarray(t, float))
        along = (self.end - self.start) / max(self.length, 1e-9)
        p = self.start + x[..., None] * along + (t * self.run)[..., None] * np.r_[self.inward, 0.0]
        near = np.clip(1 - np.minimum(x, self.length - x) / self.reach, 0, 1)
        far = np.abs(2 * x / max(self.length, 1e-9) - 1)
        p[..., 2] += self.rise * (t - self.sag * 4 * t * (1 - t)) + self.lift * near**2.2 * (1 - np.clip(t, 0, 1)) ** 2 + self.crown * far**3 * t
        return p


def tiles(m: Mesh, s: Slope, colour=TILE_RED, pitch: float = 0.34, rows: int = 5, soffit=SOFFIT, surface: str = "roof_tiles", bump: float = 0.07, thick: float = 0.14) -> None:
    """Rows of half-round tiles running down the slope, a front edge and the boards below."""
    count = max(3, round(s.length / pitch))
    step = s.length / count
    offset, high = np.array([0.0, 0.40, 0.52, 0.88]), np.array([0.0, 0.0, 1.0, 1.0])
    x = np.append((np.arange(count)[:, None] + offset).ravel() * step, s.length)
    up = np.append(np.tile(high, count), 0.0) * bump
    t = np.linspace(0, 1, rows + 1)[:, None] * s.limit(x)[None]
    grid = s.at(np.broadcast_to(x, t.shape), t)
    grid[..., 2] += up
    n = len(x)
    j, i = np.meshgrid(np.arange(rows), np.arange(n - 1), indexing="ij")
    a = (j * n + i).ravel()
    m.add(grid.reshape(-1, 3), np.concatenate([np.c_[a, a + 1, a + n + 1], np.c_[a, a + n + 1, a + n]]), surface, colour)
    # Front edge with the round ends of the tiles, then the underside
    edge = np.concatenate([grid[0], s.at(x, np.zeros(n)) - [0, 0, thick]])
    i = np.arange(n - 1)
    m.add(edge, np.concatenate([np.c_[i + n, i + n + 1, i + 1], np.c_[i + n, i + 1, i]]), surface, tuple(0.8 * c for c in colour))
    if soffit:
        x = np.unique(np.concatenate([np.linspace(0, s.length, max(8, count // 6) + 1), [h for h in s.hips if h > 0], [s.length - h for h in s.hips if h > 0]]))
        t = np.linspace(0, 1, 4)[:, None] * s.limit(x)[None]
        under = s.at(np.broadcast_to(x, t.shape), t) - [0, 0, thick]
        n = len(x)
        j, i = np.meshgrid(np.arange(3), np.arange(n - 1), indexing="ij")
        a = (j * n + i).ravel()
        m.add(under.reshape(-1, 3), np.concatenate([np.c_[a, a + n + 1, a + 1], np.c_[a, a + n, a + n + 1]]), "wood", soffit)


def ribbon(m: Mesh, path, low, high, half, surface: str, colour, **options) -> None:
    """An upright band along a line in space. low and high are measured from the line, half is half its thickness; all may vary."""
    p = np.asarray(path, float)
    n = len(p)
    low, high, half = (np.broadcast_to(np.asarray(v, float), n) for v in (low, high, half))
    run = np.gradient(p[:, :2], axis=0)
    run /= np.maximum(np.linalg.norm(run, axis=1, keepdims=True), 1e-9)
    side = np.c_[run[:, 1], -run[:, 0]] * half[:, None]
    corner = lambda sign, z: np.c_[p[:, :2] + sign * side, p[:, 2] + z]
    v = np.concatenate([corner(1, low), corner(1, high), corner(-1, high), corner(-1, low)])
    i = np.arange(n - 1)
    faces = []
    for a, b in ((0, 1), (1, 2), (2, 3), (3, 0)):
        faces += [np.c_[i + a * n, i + 1 + a * n, i + 1 + b * n], np.c_[i + a * n, i + 1 + b * n, i + b * n]]
    ends = [[0, n, 2 * n], [0, 2 * n, 3 * n], [n - 1, 3 * n - 1, 2 * n - 1], [n - 1, 4 * n - 1, 3 * n - 1]]
    m.add(v, np.concatenate([*faces, ends]), surface, colour, **options)


def ridge(m: Mesh, start, end, height: float = 0.45, thick: float = 0.26, rise: float = 0.5, tail: float = 0.9, colours=(TILE_RED, RIDGE_CREAM, RIDGE_BLUE), decorated: bool = True) -> np.ndarray:
    """The curved main ridge whose two ends sweep up like the tail of a swallow. Returns its upper line."""
    a, b = np.asarray(start, float), np.asarray(end, float)
    length = float(np.linalg.norm(b - a))
    u = (b - a) / length
    x = np.concatenate([np.linspace(-tail, 0, 6)[:-1], np.linspace(0, length, 21), np.linspace(length, length + tail, 6)[1:]])
    middle = np.abs(2 * x / length - 1)
    path = a + x[:, None] * u
    path[:, 2] += rise * middle**3 * np.where(middle > 1, 1.12, 1.0)
    out = np.clip(np.maximum(-x, x - length) / tail, 0, 1)
    slim, low = 1 - 0.80 * out, 0.75 * out * height
    base, field, cap = colours
    ribbon(m, path, low - 0.10, height * 0.30 * slim + low, thick / 2 * slim, "plaster", base)
    ribbon(m, path, height * 0.28 * slim + low, height * 0.80 * slim + low, thick * 0.36 * slim, "plaster", field)
    ribbon(m, path, height * 0.78 * slim + low, height * slim + low, thick / 2 * slim, "plaster", cap)
    if decorated:  # inlaid shards show as short strokes of colour
        k = np.arange(int(length / 0.42)) + 0.5
        spots = np.interp(k * 0.42 + (length - len(k) * 0.42) / 2, x, np.arange(len(x)))
        i = spots.astype(int)
        w = (spots - i)[:, None]
        p = path[i] * (1 - w) + path[np.minimum(i + 1, len(path) - 1)] * w
        n = np.array([u[1], -u[0], 0.0])
        for j, shade in enumerate((RIDGE_GREEN, tone("#c0643c"), RIDGE_BLUE)):
            q = p[j::3]
            for sign in (1, -1):
                c = q + n * sign * (thick * 0.36 + 0.012)
                v = np.concatenate([c - u * 0.13 + [0, 0, height * 0.36], c + u * 0.13 + [0, 0, height * 0.36], c + u * 0.13 + [0, 0, height * 0.70], c - u * 0.13 + [0, 0, height * 0.70]])
                r, f = np.arange(len(q)), len(q)
                face = np.concatenate([np.c_[r, r + f, r + 2 * f], np.c_[r, r + 2 * f, r + 3 * f]])
                m.add(v, face if sign > 0 else face[:, ::-1], "plaster", shade, solid=False)
    return path + np.array([0, 0, 1.0]) * (height * slim + low)[:, None]


def hip_ridge(m: Mesh, s: Slope, end: int, t0: float = 0.0, t1: float = 1.0, colours=(TILE_RED, RIDGE_BLUE), height: float = 0.26, thick: float = 0.2, curl: float = 0.35) -> None:
    """The ridge over a corner of the roof. It ends in a point that turns up. end is 0 for the left corner of the slope, 1 for the right."""
    t = np.linspace(t1, t0, 9)
    x = t * s.run
    path = s.at(x if end == 0 else s.length - x, t)
    out = path[-1] - path[-2]
    out[2] = 0
    out /= max(np.linalg.norm(out), 1e-9)
    path = np.concatenate([path, [path[-1] + out * curl * 0.6 + [0, 0, curl * 0.45], path[-1] + out * curl + [0, 0, curl * 1.1]]])
    slim = np.r_[np.ones(len(path) - 3), 0.9, 0.6, 0.15]
    ribbon(m, path, -0.05, height * 0.7 * slim, thick / 2 * slim, "plaster", colours[0])
    ribbon(m, path, height * 0.68 * slim, height * slim, thick * 0.62 * slim, "plaster", colours[1])


def verge(m: Mesh, s: Slope, end: int, t0: float = 0.0, colours=(TILE_RED, RIDGE_BLUE), height: float = 0.26, thick: float = 0.24, curl: float = 0.45) -> None:
    """The ridge that runs down along the gable and turns up at its foot."""
    t = np.linspace(1.0, t0, 9)
    x = 0.0 if end == 0 else s.length
    path = s.at(np.full(len(t), x), t)
    out = -np.r_[s.inward, 0.0]
    if t0 == 0.0:
        path = np.concatenate([path, [path[-1] + out * curl * 0.5 + [0, 0, curl * 0.3], path[-1] + out * curl + [0, 0, curl]]])
    slim = np.r_[np.ones(len(path) - 3), 0.9, 0.6, 0.2] if t0 == 0.0 else np.ones(len(path))
    ribbon(m, path, -0.12, height * 0.7 * slim, thick / 2 * slim, "plaster", colours[0])
    ribbon(m, path, height * 0.68 * slim, height * slim, thick * 0.6 * slim, "plaster", colours[1])


def gable_roof(m: Mesh, x0: float, x1: float, y0: float, y1: float, z: float, rise: float, colour=TILE_RED, sag: float = 0.09, crown: float = 0.45, lift: float = 0.0, tail: float = 0.7, ridge_height: float = 0.45, gable=("plaster", tone("#a8452f")), wall_y: tuple | None = None, decorated: bool = True, pitch: float = 0.34, colours=(TILE_RED, RIDGE_CREAM, RIDGE_BLUE)) -> np.ndarray:
    """The roof of a temple hall or an old house: two curved slopes between gable walls and a swallowtail ridge.

    wall_y gives where the gable walls stand below the roof. Returns the upper line of the ridge.
    """
    run = (y1 - y0) / 2
    front = Slope(np.array([x0, y0, z]), np.array([x1, y0, z]), np.array([0.0, 1.0]), run, rise, sag=sag, lift=lift, crown=crown)
    back = Slope(np.array([x1, y1, z]), np.array([x0, y1, z]), np.array([0.0, -1.0]), run, rise, sag=sag, lift=lift, crown=crown)
    for s in (front, back):
        tiles(m, s, colour, pitch)
        for end in (0, 1):
            verge(m, s, end, colours=(colours[0], colours[2]))
    if gable:
        t = np.linspace(0, 1, 7)
        inset = 0.12
        low = wall_y or (y0, y1)
        for end, x in ((0, x0 + inset), (1, x1 - inset)):
            line = np.concatenate([front.at(np.full(7, end * front.length), t), back.at(np.full(7, (1 - end) * back.length), t[::-1])[1:]])
            line = line[(line[:, 1] >= low[0] - 1e-6) & (line[:, 1] <= low[1] + 1e-6)]
            middle = np.array([x, (low[0] + low[1]) / 2, z - 0.2])
            rim = np.concatenate([[[x, low[0], z - 0.2]], np.c_[np.full(len(line), x), line[:, 1:] - [0, 0.06]], [[x, low[1], z - 0.2]]])
            faces = np.array([[0, i + 1, i + 2] for i in range(len(rim) - 1)])
            m.add(np.concatenate([[middle], rim]), faces if end == 1 else faces[:, ::-1], *gable)
            m.add(np.concatenate([[middle], rim]), faces if end == 0 else faces[:, ::-1], *gable)
    top = (y0 + y1) / 2
    return ridge(m, (x0, top, z + rise), (x1, top, z + rise), ridge_height, rise=crown, tail=tail, decorated=decorated, colours=colours)


def hip_gable_roof(m: Mesh, x0: float, x1: float, y0: float, y1: float, z: float, rise: float, side: float, colour=TILE_RED, lift: float = 0.55, reach: float = 3.0, sag: float = 0.10, crown: float = 0.35, tail: float = 0.6, ridge_height: float = 0.45, gable=("plaster", tone("#e6e0d2")), pitch: float = 0.34, colours=(TILE_RED, RIDGE_CREAM, RIDGE_BLUE)) -> np.ndarray:
    """A roof with four eaves whose short sides end in small gables, side metres in from the edge."""
    run, stop = (y1 - y0) / 2, side / ((y1 - y0) / 2)
    options = {"sag": sag, "lift": lift, "reach": reach}
    front = Slope(np.array([x0, y0, z]), np.array([x1, y0, z]), np.array([0.0, 1.0]), run, rise, (side, side), crown=crown, **options)
    back = Slope(np.array([x1, y1, z]), np.array([x0, y1, z]), np.array([0.0, -1.0]), run, rise, (side, side), crown=crown, **options)
    left = Slope(np.array([x0, y1, z]), np.array([x0, y0, z]), np.array([1.0, 0.0]), run, rise, (side, side), stop=stop, **options)
    right = Slope(np.array([x1, y0, z]), np.array([x1, y1, z]), np.array([-1.0, 0.0]), run, rise, (side, side), stop=stop, **options)
    for s in (front, back, left, right):
        tiles(m, s, colour, pitch, soffit=SOFFIT)
    pair = colours[0], colours[2]
    for s in (front, back):
        for end in (0, 1):
            hip_ridge(m, s, end, 0.0, stop, pair)
            t = np.linspace(1.0, stop, 7)
            path = s.at(np.full(7, side if end == 0 else s.length - side), t)
            ribbon(m, path, -0.12, 0.20, 0.13, "plaster", pair[0])
            ribbon(m, path, 0.18, 0.28, 0.16, "plaster", pair[1])
    top = (y0 + y1) / 2
    t = np.linspace(stop, 1, 6)
    for x, flip in ((side, True), (front.length - side, False)):
        line = np.concatenate([front.at(np.full(6, x), t), back.at(np.full(6, back.length - x), t[::-1])[1:]]) - [0, 0, 0.03]
        faces = np.array([[0, i, i + 1] for i in range(1, len(line) - 1)])
        m.add(line, faces[:, ::-1] if flip else faces, *gable)
    return ridge(m, (x0 + side, top, z + rise), (x1 - side, top, z + rise), ridge_height, rise=crown, tail=tail, colours=colours)


def skirt_roof(m: Mesh, x0: float, x1: float, y0: float, y1: float, z: float, run: float, rise: float, colour=TILE_RED, lift: float = 0.6, reach: float = 3.2, sag: float = 0.08, pitch: float = 0.34, colours=(TILE_RED, RIDGE_CREAM, RIDGE_BLUE), band: float = 0.35) -> None:
    """The lower of two roofs: four slopes around a body that rises through them, with a low ridge where they meet it."""
    options = {"sag": sag, "lift": lift, "reach": reach}
    corners = [np.array(c) for c in ((x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z))]
    inward = [np.array(v) for v in ((0.0, 1.0), (-1.0, 0.0), (0.0, -1.0), (1.0, 0.0))]
    for i in range(4):
        s = Slope(corners[i], corners[(i + 1) % 4], inward[i], run, rise, (run, run), **options)
        tiles(m, s, colour, pitch, rows=4)
        hip_ridge(m, s, 0, 0.0, 1.0, (colours[0], colours[2]))
    a, b, c, d = x0 + run, x1 - run, y0 + run, y1 - run
    top = z + rise
    rows = lambda out, low, high: [(a - out, b + out, c - out, c + 0.02, low, high), (a - out, b + out, d - 0.02, d + out, low, high), (a - out, a + 0.02, c, d, low, high), (b - 0.02, b + out, c, d, low, high)]
    blocks(m, rows(0.12, top - 0.1, top + band * 0.75), "plaster", colours[1], bottom=True)
    blocks(m, rows(0.17, top + band * 0.75, top + band), "plaster", colours[2], bottom=True)


def plain_roof(m: Mesh, x0: float, x1: float, y0: float, y1: float, z: float, rise: float, hip: float | None = None, surface: str = "roof_tiles", colour=tone("#4b4b4c"), edge=tone("#8a8478"), thick: float = 0.16, soffit=("wood", tone("#7a6a55"))) -> None:
    """A straight roof over a rectangle, ridge along the longer side. hip is how far the ridge stops short of the ends; 0 gives gables."""
    turned = y1 - y0 > x1 - x0
    if turned:  # work along the longer side
        swap = Placed(m, x0, y0, 0.0, 180.0)
        inner = lambda v: np.c_[np.asarray(v, float)[:, 1], np.asarray(v, float)[:, 0], np.asarray(v, float)[:, 2]]
        w, d = y1 - y0, x1 - x0
    else:
        swap, w, d = Placed(m, x0, y0, 0.0, 180.0), x1 - x0, y1 - y0
        inner = lambda v: np.asarray(v, float)
    hip = d / 2 if hip is None else hip
    flip = lambda f: np.asarray(f)[:, ::-1] if turned else np.asarray(f)
    run = np.hypot(d / 2, rise)
    e = [(0, 0, z), (w, 0, z), (w, d, z), (0, d, z)]
    r = [(hip, d / 2, z + rise), (w - hip, d / 2, z + rise)]
    swap.add(inner([e[0], e[1], r[1], r[0]]), flip([[0, 1, 2], [0, 2, 3]]), surface, colour, uv=[[0, 0], [w, 0], [w - hip, run], [hip, run]])
    swap.add(inner([e[2], e[3], r[0], r[1]]), flip([[0, 1, 2], [0, 2, 3]]), surface, colour, uv=[[0, 0], [w, 0], [w - hip, run], [hip, run]])
    if hip > 0:
        for a, b, top in ((e[1], e[2], r[1]), (e[3], e[0], r[0])):
            swap.add(inner([a, b, top]), flip([[0, 1, 2]]), surface, colour, uv=[[0, 0], [d, 0], [d / 2, np.hypot(hip, rise)]])
    blocks(m, [(x0, x1, y0, y1, z - thick, z)], "plaster", edge, bottom=False)
    m.quad((x0, y1, z - thick), (x1, y1, z - thick), (x1, y0, z - thick), (x0, y0, z - thick), *soffit)


def joined_roof(m: Mesh, rects, z: float, slope: float, surface: str = "roof_tiles", colour=tone("#4b4b4c"), edge=tone("#8a8478"), thick: float = 0.16, soffit=("wood", tone("#7a6a55")), gables=()) -> None:
    """One hipped roof over several rectangles (x0, x1, y0, y1) that run into each other, all with the same slope.

    Every point gets the highest of the roofs that the single rectangles would have. gables names ends without
    a hip as (rectangle, side) with the sides 0 front, 1 right, 2 back, 3 left; the wall must close them.
    """
    planes = []  # region in plan and its height as a * x + b * y + c
    for k, (x0, x1, y0, y1) in enumerate(rects):
        half = min(x1 - x0, y1 - y0) / 2
        corners = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
        long_x = x1 - x0 >= y1 - y0
        ends = [(x0 + (0 if (k, 3) in gables else half), (y0 + y1) / 2), (x1 - (0 if (k, 1) in gables else half), (y0 + y1) / 2)] if long_x else [((x0 + x1) / 2, y0 + (0 if (k, 0) in gables else half)), ((x0 + x1) / 2, y1 - (0 if (k, 2) in gables else half))]
        tops = {0: [ends[1], ends[0]], 1: [ends[1]], 2: [ends[0], ends[1]], 3: [ends[0]]} if long_x else {0: [ends[0]], 1: [ends[1], ends[0]], 2: [ends[1]], 3: [ends[0], ends[1]]}
        for side, (a, b, c) in enumerate(((0, slope, -slope * y0), (-slope, 0, slope * x1), (0, -slope, slope * y1), (slope, 0, -slope * x0))):
            if (k, side) not in gables:
                planes.append((k, side, Polygon([corners[side], corners[(side + 1) % 4], *tops[side]]), np.array([a, b, c], float)))
    everything = unary_union([Polygon([(x0, y0), (x1, y0), (x1, y1), (x0, y1)]) for x0, x1, y0, y1 in rects])
    box = everything.buffer(5.0).bounds
    for k, side, region, plane in planes:
        for other, _, there, height in planes:
            if other == k or not region.intersects(there):
                continue
            a, b, c = height - plane
            if abs(a) + abs(b) < 1e-9:
                higher = there if c > 1e-6 or (abs(c) <= 1e-6 and other < k) else None
            else:  # the half of the plan where the other roof lies above this one
                n = np.array([a, b]) / np.hypot(a, b)
                far = 2.0 * max(box[2] - box[0], box[3] - box[1])
                middle = np.array([(box[0] + box[2]) / 2, (box[1] + box[3]) / 2])
                foot = middle - n * (n @ middle + c / np.hypot(a, b))
                t = np.array([-n[1], n[0]])
                higher = there.intersection(Polygon([foot - t * far, foot + t * far, foot + t * far + n * far, foot - t * far + n * far]))
            if higher is not None:
                region = region.difference(higher)
        flat, _ = _cut(region.buffer(0).wkb)
        if len(flat):
            high = flat @ plane[:2] + plane[2]
            along = flat[:, 0] if side in (0, 2) else flat[:, 1]
            m.add(np.c_[flat, z + high], np.arange(len(flat)).reshape(-1, 3), surface, colour, uv=np.c_[along, high * np.hypot(1, slope) / slope])
    for part in getattr(everything, "geoms", [everything]):
        m.prism(np.array(part.exterior.coords)[:-1], z - thick, z - 0.005, "plaster", edge, top=soffit[0], top_colour=soffit[1], bottom=True, holes=[np.array(h.coords)[:-1] for h in part.interiors])


def lantern(m: Mesh, x: float, y: float, z: float, radius: float = 0.32, colour=tone("#b4281e", 0.9)) -> None:
    """A round red lantern that glows after dark, hanging with its top at z."""
    m.lathe((x, y, z - radius * 2.1), [(0.0, 0.0), (radius * 0.45, 0.02), (radius * 0.9, radius * 0.5), (radius, radius), (radius * 0.9, radius * 1.5), (radius * 0.45, radius * 1.95), (0.0, radius * 2.0)], "lamp", colour, segments=10, solid=False)
    block(m, x - 0.01, x + 0.01, y - 0.01, y + 0.01, z - 0.05, z + 0.25, "painted_metal", DARK, solid=False)


def street_lamp(m: Mesh, x: float, y: float, z: float, height: float = 4.2, colour=tone("#3a3d3e"), light=tone("#ffe9c4", 1.0)) -> None:
    m.lathe((x, y, z), [(0.13, -0.3), (0.13, 0.25), (0.06, 0.4), (0.05, height)], "painted_metal", colour, segments=8)
    m.lathe((x, y, z + height), [(0.05, 0), (0.17, 0.05), (0.21, 0.30), (0.14, 0.46), (0.02, 0.5)], "lamp", light, segments=8, solid=False)


def plants(m: Placed, species: str, spots, height: float) -> list[dict]:
    """Entries for trees(), given in the axes of a building."""
    p = m.world([(x, y, 0.0) for x, y in spots])
    return [{"species": species, "x": float(x), "y": float(y), "height": height} for x, y, _ in p]


def spot(x: float, y: float) -> Point:
    return Point(float(x), float(y))


# --- ground, water and bridges ---------------------------------------------------------------------------------

def parts(shape) -> list[Polygon]:
    """The single areas of a shape that are worth drawing."""
    return [g for g in getattr(shape, "geoms", [shape]) if g.geom_type == "Polygon" and g.area > 0.02]


def slab(m: Mesh, shape, low: float, high: float, surface: str, colour, **options) -> None:
    """A flat plate with the outline of a shape."""
    for part in parts(shape):
        m.prism(part.exterior.coords, low, high, surface, colour, holes=[r.coords for r in part.interiors], **options)


def flat(m: Mesh, shape, z, surface: str, colour, step: float = 0.0, **options) -> None:
    """Only the upper face of a shape. z is a height or a function of (x, y); step puts points along its border for that."""
    for part in parts(shape):
        points, _ = _cut((part.segmentize(step) if step else part).wkb)
        high = z(points[:, 0], points[:, 1]) if callable(z) else np.full(len(points), z)
        m.add(np.c_[points, high], np.arange(len(points)).reshape(-1, 3), surface, colour, **options)


def shore(ground, shape, reach: float):
    """Height of the ground around a pit, reach metres outside of it, as a function that also works inside the pit."""
    line = np.concatenate([np.array(p.exterior.segmentize(1.0).coords)[:-1, :2] for p in parts(shape.buffer(reach))])
    high = np.asarray(ground(line[:, 0], line[:, 1]), float)
    tree = cKDTree(line)

    def height(x, y):
        away, near = tree.query(np.c_[np.ravel(x), np.ravel(y)], k=12)
        weight = 1 / (away + 0.5) ** 2
        return ((high[near] * weight).sum(1) / weight.sum(1)).reshape(np.shape(x))

    return height


def band(m: Mesh, x, z, y0: float, y1: float, low: float, high: float, surface: str, colour, **options) -> None:
    """A strip that runs along x and follows the heights z: a road deck, a kerb, a rail. low and high are measured from z."""
    x, z = np.asarray(x, float), np.asarray(z, float)
    n = len(x)
    v = np.concatenate([np.c_[x, np.full(n, y), z + h] for y, h in ((y0, low), (y1, low), (y1, high), (y0, high))])
    i = np.arange(n - 1)
    faces = [np.stack([np.c_[i + a * n, i + 1 + a * n, i + 1 + b * n], np.c_[i + a * n, i + 1 + b * n, i + b * n]]).reshape(-1, 3) for a, b in ((0, 3), (3, 2), (2, 1), (1, 0))]
    ends = [[0, 3 * n, 2 * n], [0, 2 * n, n], [n - 1, 2 * n - 1, 3 * n - 1], [n - 1, 3 * n - 1, 4 * n - 1]]
    m.add(v, np.concatenate([*faces, ends]), surface, colour, **options)


def lane(m: Mesh, a, b, low, high, surface: str, colour, ends: bool = True, bottom: bool = True, **options) -> None:
    """A body between two lines on the plan with the same number of points: a curved balcony, a row of a stand. a lies to the left of b, seen along the lines."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    n = len(a)
    low, high = np.broadcast_to(np.asarray(low, float), n), np.broadcast_to(np.asarray(high, float), n)
    v = np.concatenate([np.c_[a, low], np.c_[b, low], np.c_[b, high], np.c_[a, high]])
    i = np.arange(n - 1)
    faces = [np.concatenate([np.c_[i + p * n, i + 1 + q * n, i + 1 + p * n], np.c_[i + p * n, i + q * n, i + 1 + q * n]]) for p, q in ((1, 2), (2, 3), (3, 0), *(((0, 1),) if bottom else ()))]
    if ends:
        faces.append([[0, 3 * n, 2 * n], [0, 2 * n, n], [n - 1, 2 * n - 1, 3 * n - 1], [n - 1, 3 * n - 1, 4 * n - 1]])
    m.add(v, np.concatenate(faces)[:, ::-1], surface, colour, **options)


def stations(points, count: int, smooth: bool = True) -> np.ndarray:
    """count points at even distances along a line, on a smooth curve through its corners."""
    p = np.asarray(points, float)
    if smooth and len(p) > 3:
        (tck, _) = splprep(p.T, s=0.0, k=3)
        p = np.array(splev(np.linspace(0, 1, 400), tck)).T
    s = np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))]
    at = np.linspace(0, s[-1], count)
    return np.c_[np.interp(at, s, p[:, 0]), np.interp(at, s, p[:, 1])]


def between(m: Mesh, start, end) -> tuple[Placed, float]:
    """Axes of something that runs from start to end: x along it, y to its left, heights as on the map."""
    a, b = np.asarray(start, float), np.asarray(end, float)
    u = (b - a) / np.hypot(*(b - a))
    return Placed(m, a[0], a[1], 0.0, float(np.degrees(np.arctan2(u[1], -u[0])))), float(np.hypot(*(b - a)))


def bridge(m: Mesh, ground, start, end, road: float, walk: float, name: str = "", surface: str = "cobble", colour=tone("#a39b8c"), stone=GRANITE, thick: float = 0.75, arch: float = 0.12) -> None:
    """A short bridge over a canal: a carriageway between raised pavements, granite posts and iron panels."""
    at, length = between(m, start, end)
    p = at.world([(0, 0, 0), (length, 0, 0)])
    za, zb = np.asarray(ground(p[:, 0], p[:, 1]), float) + 0.04
    x = np.linspace(0, length, max(3, round(length / 1.6) + 1))
    z = za + (zb - za) * x / length + arch * np.sin(np.pi * x / length) ** 2
    half = road / 2 + walk
    band(at, x, z, -half, half, -thick, -0.02, "concrete", tone("#9a958a"))
    if road:
        band(at, x, z, -road / 2, road / 2, -0.05, 0.0, surface, colour)
    for s in (-1, 1):
        inner, outer = sorted((s * road / 2, s * half))
        band(at, x, z, inner, outer, -0.05, 0.12 if road else 0.0, "stone", tone("#c0b7a5"))
        edge = s * (half - 0.16)
        n = max(2, round(length / 2.6))
        k = np.linspace(0.3, length - 0.3, n + 1)
        high = np.interp(k, x, z)
        blocks(at, [(q - 0.17, q + 0.17, edge - 0.17, edge + 0.17, h - 0.4, h + 1.02) for q, h in zip(k, high)] + [(q - 0.23, q + 0.23, edge - 0.23, edge + 0.23, h + 1.02, h + 1.16) for q, h in zip(k, high)], "stone", stone, bottom=True)
        for q in (k[0], k[-1]):  # taller posts at the ends carry the name
            h = float(np.interp(q, x, z))
            blocks(at, [(q - 0.27, q + 0.27, edge - 0.27, edge + 0.27, h - 0.4, h + 1.25), (q - 0.34, q + 0.34, edge - 0.34, edge + 0.34, h + 1.25, h + 1.42)], "stone", stone, bottom=True)
            if name:
                front = at.side(q, edge - 0.275, 0.0) if s > 0 else at.side(q, edge + 0.275, 180.0)
                block(front, -0.15, 0.15, -0.02, 0.0, h + 0.18, h + 1.14, "stone", DARK, bottom=True, solid=False)
                for i, letter in enumerate(name):
                    sign(front, letter, 0.0, -0.02, h + 1.10 - (i + 1) * 0.92 / len(name) + 0.03, 0.80 / max(len(name), 3), tone("#cbb27a"), depth=0.01)
        band(at, x[(x >= 0.2) & (x <= length - 0.2)], z[(x >= 0.2) & (x <= length - 0.2)], edge - 0.09, edge + 0.09, 0.86, 1.0, "stone", stone)
        band(at, x[(x >= 0.2) & (x <= length - 0.2)], z[(x >= 0.2) & (x <= length - 0.2)], edge - 0.11, edge + 0.11, 0.0, 0.26, "stone", stone)
        iron = np.concatenate([np.arange(a + 0.3, b - 0.25, 0.22) for a, b in zip(k, k[1:])])
        h = np.interp(iron, x, z)
        blocks(at, np.c_[iron - 0.012, iron + 0.012, np.full(len(iron), edge - 0.012), np.full(len(iron), edge + 0.012), h + 0.26, h + 0.86], "painted_metal", tone("#3f4a44"), solid=False)


# --- temple halls ----------------------------------------------------------------------------------------------

TEMPLE_BRICK, TEMPLE_RED, TEMPLE_STONE, GILT = tone("#b08a76", 0.7), tone("#96402e"), tone("#a7a59b"), tone("#c9a13c")


def figures(m: Mesh, top: np.ndarray, size: float = 0.8) -> None:
    """What stands on the main ridge of a temple: a pearl of flames in the middle and a wave of coloured shards on both sides."""
    middle = len(top) // 2
    c = top[middle]
    u = (top[-1] - top[0])[:2] / np.linalg.norm((top[-1] - top[0])[:2])
    m.lathe(c, [(0.10, 0.0), (0.20, 0.08), (0.14, 0.2), (0.26 * size, 0.2 + 0.25 * size), (0.02, 0.2 + 0.55 * size)], "plaster", GILT, segments=8, solid=False)
    length = np.linalg.norm(np.diff(top[:, :2], axis=0), axis=1).sum()
    for side in (-1, 1):
        s = np.linspace(0.8 * size, min(3.4 * size, length * 0.36), 22)
        x = c[:2] + side * s[:, None] * u
        base = np.interp(side * s, (top[:, :2] - c[:2]) @ u, top[:, 2])
        wave = 0.42 * size + 0.24 * size * np.sin(np.linspace(0.3, 9.0, 22)) + 0.16 * size * np.linspace(1, 0, 22)
        body = np.linspace(0.20, 0.07, 22) * size
        path = np.c_[x, base + wave]
        ribbon(m, path, -body, body * 0.6, 0.07 * size, "plaster", RIDGE_GREEN, solid=False)
        ribbon(m, path, body * 0.6, body * 1.15, 0.05 * size, "plaster", tone("#c98a3a"), solid=False)
        m.lathe((*x[0], base[0] + wave[0] - 0.12 * size), [(0.03, 0), (0.17 * size, 0.10 * size), (0.15 * size, 0.26 * size), (0.04, 0.42 * size)], "plaster", RIDGE_GREEN, segments=7, solid=False)
        for k in (3, 9, 15, 20):
            m.beam((*x[k], base[k]), (*x[k], base[k] + wave[k]), 0.05, 0.05, "plaster", tone("#c0643c"), solid=False)


def temple_column(m: Mesh, x: float, y: float, z: float, height: float, radius: float = 0.21, colour=TEMPLE_STONE, carved: bool = False) -> None:
    """A stone column; a carved one has a band of relief winding around the shaft."""
    column(m, x, y, z, height, radius, "stone", colour, base=GRANITE, segments=8 if not carved else 12)
    if carved:
        t = np.linspace(0, 1, 34)
        turn = t * 2 * np.pi * 1.9
        swing = radius + 0.06 + 0.03 * np.sin(t * 40)
        path = np.c_[x + swing * np.cos(turn), y + swing * np.sin(turn), z + 0.5 + t * (height - 0.9)]
        for p, q in zip(path, path[1:]):
            m.beam(p, q, 0.13, 0.16, "stone", tuple(0.9 * c for c in colour), solid=False)


def painted_beam(m: Mesh, x0: float, x1: float, y: float, z: float, height: float = 0.42, thick: float = 0.16) -> None:
    """A beam in the colours of temple woodwork: green, blue and gold fields between red ends."""
    block(m, x0, x1, y - thick / 2, y + thick / 2, z, z + height, "wood", TEMPLE_RED, bottom=True)
    n = max(1, round((x1 - x0) / 1.5))
    e = np.linspace(x0 + 0.12, x1 - 0.12, n + 1)
    fields = [(a + 0.08, b - 0.08) for a, b in zip(e, e[1:])]
    for shade, part in ((RIDGE_GREEN, fields[::2]), (RIDGE_BLUE, fields[1::2])):
        blocks(m, [(a, b, y - thick / 2 - 0.015, y + thick / 2 + 0.015, z + 0.07, z + height - 0.07) for a, b in part], "wood", shade, solid=False)
    blocks(m, [((a + b) / 2 - 0.14, (a + b) / 2 + 0.14, y - thick / 2 - 0.028, y + thick / 2 + 0.028, z + 0.12, z + height - 0.12) for a, b in fields], "wood", GILT, solid=False)


def altar(m: Mesh, x: float, y: float, z: float, width: float, tall: float = 2.6) -> None:
    """A table with a red cloth in front of a gilded shrine, seen from the door."""
    block(m, x - width / 2, x + width / 2, y, y + 1.0, z, z + 1.0, "wood", tone("#8a2018"))
    blocks(m, [(x - width / 2 - 0.05, x + width / 2 + 0.05, y - 0.05, y + 1.05, z + 1.0, z + 1.08)], "wood", tone("#5a2a18"), bottom=True)
    blocks(m, [(x - width / 2, x + width / 2, y + 1.3, y + 2.0, z, z + tall)], "wood", TEMPLE_RED)
    blocks(m, [(x + k * width / 4 - width * 0.10, x + k * width / 4 + width * 0.10, y + 1.24, y + 1.32, z + 1.2, z + tall - 0.35) for k in (-1.4, 0, 1.4)], "gold", tone("#d9b04a"), solid=False)
    blocks(m, [(x + k * width / 4 - width * 0.07, x + k * width / 4 + width * 0.07, y + 1.20, y + 1.25, z + 1.3, z + tall - 0.6) for k in (-1.4, 0, 1.4)], "wood", (0.03, 0.02, 0.015), solid=False)
    for k in (-0.42, 0.42):
        m.lathe((x + k * width, y + 0.4, z + 1.08), [(0.05, 0), (0.05, 0.3), (0.03, 0.34)], "lamp", tone("#e0503a", 0.7), segments=6, solid=False)
    m.lathe((x, y + 0.4, z + 1.08), [(0.10, 0), (0.22, 0.12), (0.24, 0.26), (0.20, 0.27)], "painted_metal", tone("#7a6a3a"), segments=10, solid=False)


@dataclass
class Hall:
    """What a temple hall looks like. Heights are above its floor."""
    width: float
    depth: float
    eave: float = 4.0
    rise: float = 2.0
    bays: int = 3
    porch: float = 2.0  # how far the front wall lies back
    front: str = "doors"  # doors, open or closed
    back: str = "closed"  # closed or open
    name: str = ""
    raised: float = 0.0  # height of a second roof over the middle
    stepped: float = 0.0  # how much the middle of the roof stands above its two ends
    plinth: float = 0.25
    carved: bool = True  # front columns in the middle
    altar: bool = False
    overhang: float = 0.9
    lanterns: int = 6
    figures: float = 0.8
    brick: tuple = TEMPLE_BRICK
    roof: tuple = TILE_RED


def hall(m: Mesh, h: Hall) -> None:
    """A temple hall between two gable walls, with a porch, painted beams and a swallowtail roof."""
    w, d, e = h.width / 2, h.depth, h.eave
    block(m, -w, w, 0.0, d, -1.6, 0.0, "stone", GRANITE)
    if h.plinth > 0:
        for y, s in ((0.0, -1), *(((d, 1),) if h.back == "open" else ())):
            blocks(m, [(-w * 0.8, w * 0.8, *sorted((y, y + s * 0.34)), -h.plinth - 0.5, -h.plinth / 2)], "stone", tone("#bdb6a8"))
    t = 0.32
    blocks(m, [(-w, -w + t, 0.25, d - (0.25 if h.back == "open" else 0), 0.0, e), (w - t, w, 0.25, d - (0.25 if h.back == "open" else 0), 0.0, e)], "brick", h.brick)
    blocks(m, [(-w - 0.03, -w + t + 0.03, 0.22, d, 0.0, 0.9), (w - t - 0.03, w + 0.03, 0.22, d, 0.0, 0.9)], "stone", TEMPLE_STONE)
    edge = np.linspace(-w + 0.4, w - 0.4, h.bays + 1)
    doors = []
    for i, (a, b) in enumerate(zip(edge, edge[1:])):
        middle = abs(i - (h.bays - 1) / 2) < 0.6
        doors.append(((a + b) / 2, min(b - a - 0.9, 2.5 if middle else 1.7), min(e - 0.85, 3.0 if middle else 2.7)))
    if h.front == "closed":
        doors = [(x, wide * 0.75, tall) for x, wide, tall in doors]
    # Front wall: stone below, painted wood above, doors that stand open
    if h.front in ("doors", "closed"):
        y = h.porch
        holes = [opening(x, -0.02, wide, tall) for x, wide, tall in doors]
        base = Polygon([(-w + t, 0), (w - t, 0), (w - t, e), (-w + t, e)])
        face = m.side(-w, y, 0.0) if hasattr(m, "side") else m
        body = translate(base.difference(unary_union(holes)), w, 0)
        panel(face, body.intersection(Polygon([(0, 0), (2 * w, 0), (2 * w, 1.0), (0, 1.0)])), 0.0, "stone", TEMPLE_STONE, depth=0.24, back=True)
        panel(face, body.intersection(Polygon([(0, 1.0), (2 * w, 1.0), (2 * w, e), (0, e)])), 0.03, "wood", tone("#7d2a1c"), depth=0.18, back=True)
        for (x, wide, tall) in doors:
            blocks(m, [(x - wide / 2 - 0.12, x - wide / 2, y - 0.06, y + 0.26, 0.0, tall + 0.14), (x + wide / 2, x + wide / 2 + 0.12, y - 0.06, y + 0.26, 0.0, tall + 0.14), (x - wide / 2, x + wide / 2, y - 0.06, y + 0.26, tall, tall + 0.14)], "wood", tone("#5e1d13"), bottom=True)
            if h.front == "doors":
                for s in (-1, 1):
                    a = x + s * wide / 2
                    blocks(m, [(a - 0.04, a + 0.04, y + 0.26, y + 0.26 + wide / 2 - 0.05, 0.03, tall)], "wood", TEMPLE_RED, bottom=True)
            else:
                blocks(m, [(x - wide / 2, x + wide / 2, y + 0.10, y + 0.16, 0.0, tall)], "wood", TEMPLE_RED)
                blocks(m, [(x - 0.015, x + 0.015, y + 0.08, y + 0.11, 0.0, tall)], "wood", DARK, solid=False)
        # Carved stone windows between the doors
        for a, b in zip(doors, doors[1:]):
            x = ((a[0] + a[1] / 2) + (b[0] - b[1] / 2)) / 2
            wide = (b[0] - b[1] / 2) - (a[0] + a[1] / 2) - 0.5
            if wide > 0.35:
                at = face
                panel(at, translate(disc(x, 1.95, min(wide / 2, 0.62), 8), w, 0), -0.02, "stone", tone("#5f8f7f"), depth=0.05, solid=False)
                panel(at, translate(disc(x, 1.95, min(wide / 2, 0.62) * 0.72, 8), w, 0), -0.035, "stone", tone("#c5b48f"), depth=0.02, solid=False)
    else:
        y = 0.6
        for x in edge[1:-1]:
            temple_column(m, x, d * 0.45, 0.0, e + 0.4, 0.2, tone("#6b2a1c"))
    if h.back == "closed":
        block(m, -w, w, d - t, d, 0.0, e, "brick", h.brick)
    # Columns and beams of the porch, and of the back where it is open
    for y, on in ((0.45, True), (d - 0.45, h.back == "open")):
        if on:
            for i, x in enumerate(edge):
                temple_column(m, x, y, 0.0, e - 0.05, 0.19, TEMPLE_STONE, carved=h.carved and 0 < i < h.bays and y < 1)
            painted_beam(m, edge[0], edge[-1], y, e - 0.95)
            painted_beam(m, edge[0], edge[-1], y, e - 0.42, 0.34, 0.12)
            for a, b in zip(edge, edge[1:]):
                blocks(m, [(a + 0.2, a + 0.6, y - 0.05, y + 0.05, e - 1.25, e - 0.95), (b - 0.6, b - 0.2, y - 0.05, y + 0.05, e - 1.25, e - 0.95)], "wood", RIDGE_GREEN, bottom=True, solid=False)
    for x in edge:
        m.beam((x, 0.1, e - 0.1), (x, max(h.porch, 1.0) + 0.1, e + 0.1), 0.14, 0.2, "wood", TEMPLE_RED, solid=False)
    block(m, -w + t, w - t, 0.6, d - 0.4, e + 0.02, e + 0.1, "wood", tone("#4a1c12"), bottom=True)
    o = h.overhang
    top = gable_roof(m, -w - 0.35, w + 0.35, -o, d + (o if h.back == "open" else 0.5), e, h.rise, h.roof, crown=0.10 * h.width ** 0.75, tail=0.55 + 0.04 * h.width, ridge_height=0.55, wall_y=(0.0, d), gable=("plaster", tone("#b5523a")))
    if h.stepped > 0:  # the roof of the middle bays lies on that of the ends
        a = w * 0.56
        top = gable_roof(m, -a, a, -o - 0.05, d + (o if h.back == "open" else 0.5) + 0.05, e + h.stepped, h.rise, h.roof, crown=0.14 * h.width ** 0.75, tail=0.55 + 0.04 * h.width, ridge_height=0.55, gable=("plaster", tone("#b5523a")))
    if h.raised > 0:  # a smaller roof on short posts over the middle bay
        a = w * 0.52
        z = e + h.rise * 0.55
        middle = (d + (o if h.back == "open" else 0.5) - o) / 2
        half = d * 0.36
        blocks(m, [(-a + 0.5, a - 0.5, middle - half + 0.6, middle + half - 0.6, z - 0.6, z + h.raised + 0.1)], "wood", tone("#7d2a1c"))
        painted_beam(m, -a + 0.3, a - 0.3, middle - half + 0.55, z + h.raised - 0.4, 0.34)
        painted_beam(m, -a + 0.3, a - 0.3, middle + half - 0.55, z + h.raised - 0.4, 0.34)
        top = hip_gable_roof(m, -a - 0.5, a + 0.5, middle - half - 0.3, middle + half + 0.3, z + h.raised, h.rise * 0.75, min(1.2, half * 0.5), h.roof, lift=0.45, reach=2.2, crown=0.4, tail=0.7, ridge_height=0.5)
    if h.figures:
        figures(m, top, h.figures)
    if h.altar:
        altar(m, 0.0, d - 3.2, 0.0, min(h.width * 0.55, 5.0), min(3.0, e - 0.6))
    if h.name:
        x, wide, tall = doors[len(doors) // 2]
        size = 0.42
        plaque(m, h.name, 0.0, (h.porch - 0.04) if h.front != "open" else 0.36, min(tall + 0.2, e - 0.75) if h.front != "open" else e - 1.55, 0.62 * len(h.name) + 0.2, 0.62, size)
    if h.lanterns:
        for x in np.linspace(-w + 0.8, w - 0.8, h.lanterns):
            lantern(m, x, -0.15, e - 0.32, 0.24)


def corridor(m: Placed, box, height: float, opens: float) -> None:
    """A covered way along one side of a court. opens is +1 when the court lies to its right."""
    x0, x1, y0, y1 = box
    at = m.side(x1, y0, 270.0) if opens > 0 else m.side(x0, y1, 90.0)
    length, deep = y1 - y0, x1 - x0
    block(at, 0, length, 0, deep, -1.4, 0.1, "stone", GRANITE)
    block(at, 0, length, deep - 0.25, deep, 0.1, height, "brick", TEMPLE_BRICK)
    for k in np.linspace(0.3, length - 0.3, max(2, round(length / 2.6) + 1)):
        temple_column(at, k, 0.25, 0.1, height - 0.1, 0.13)
    painted_beam(at, 0.2, length - 0.2, 0.25, height - 0.4, 0.34, 0.12)
    gable_roof(at, -0.1, length + 0.1, -0.5, deep + 0.2, height, 0.85, crown=0.0, tail=0.05, ridge_height=0.3, gable=None, decorated=False)


class Precinct:
    """A temple of several halls, all of them outlines on the map.

    A place inside it is told in the axes of its anchor, one named hall: x to the right, y inward from the
    front of that hall. spots are points inside the buildings that the module draws, court is (x0, x1, y0, y1).
    """

    def __init__(self, position, facing: float, anchor: str, spots, court):
        self.position, self.facing, self.anchor, self.spots, self.court = position, facing, anchor, spots, court
        self.claim = Claim()

    def read(self, frame, features) -> None:
        self.plot = plot(named(features, self.anchor, near=frame.to_local(*self.position), reach=60)["points"], self.facing)
        self.axes = self.plot.placed(Mesh(), 0.0)
        self.found = []
        for f in features:
            if f["kind"] == "building" and f["shape"] == "area" and np.hypot(*(np.mean(f["points"], 0) - (self.plot.x, self.plot.y))) < 80:
                self.found.append((f, Polygon(self.axes.local(*np.asarray(f["points"], float).T)).buffer(0)))

    def outline(self, x: float, y: float) -> tuple[dict, Polygon]:
        """The building over a point, with its outline in the axes of the temple."""
        for f, shape in self.found:
            if shape.contains(Point(x, y)):
                return f, shape
        raise LookupError(f"{self.anchor}: no building at {x}, {y}")

    def box(self, x: float, y: float, inset: float = 0.05) -> tuple:
        x0, y0, x1, y1 = self.outline(x, y)[1].bounds
        return x0 + inset, x1 - inset, y0 + inset, y1 - inset

    def yard(self, grow: float = 0.0) -> Polygon:
        x0, x1, y0, y1 = self.court
        ring = self.axes.world([(x0, y0, 0), (x1, y0, 0), (x1, y1, 0), (x0, y1, 0)])[:, :2]
        return Polygon(ring).buffer(grow, join_style="mitre")

    def site(self, frame, ground, features) -> list[dict]:
        """Level ground, sunk under the paving so that no wild plants grow through it."""
        self.read(frame, features)
        self.claim.set(*(Polygon(self.outline(*s)[0]["points"]).buffer(0.3) for s in self.spots))
        whole = np.array(self.yard(1.5).exterior.coords)
        inner = level(ground, whole, 6.0, lower=1.0)
        return [level(ground, whole, 6.0), {**inner, "ring": np.array(self.yard(-1.2).exterior.coords)[:, :2].tolist(), "fade": 0.0}]

    def begin(self, m: Mesh, frame, ground, features, paving=("stone", tone("#a39c90"))) -> Placed:
        """The paved court. Returns the axes to draw in, with z = 0 on the paving."""
        self.read(frame, features)
        rim = np.array(self.yard(1.0).exterior.segmentize(2.0).coords)[:, :2]
        self.floor = float(np.median(ground(*rim.T))) + 0.06
        at = self.plot.placed(m, self.floor)
        x0, x1, y0, y1 = self.court
        block(at, x0, x1, y0, y1, -1.7, 0.0, *paving)
        return at

    def hall(self, m: Placed, box, turn: float = 0.0, up: float = 0.0, **look) -> None:
        """A hall that fills a box. turn 270 makes it look to the right of the temple, 90 to the left."""
        x0, x1, y0, y1 = box
        middle = {0.0: ((x0 + x1) / 2, y0), 270.0: (x1, (y0 + y1) / 2), 90.0: (x0, (y0 + y1) / 2)}[turn]
        size = (x1 - x0, y1 - y0) if turn == 0 else (y1 - y0, x1 - x0)
        hall(Placed(m, *middle, up, 180.0 + turn), Hall(*size, **look))


def lion(m: Mesh, x: float, y: float, z: float, turn: float = 1.0) -> None:
    """A guardian of stone on a pedestal, told by its outline only."""
    c = tone("#9b988c")
    block(m, x - 0.36, x + 0.36, y - 0.5, y + 0.5, z - 0.3, z + 0.7, "stone", GRANITE)
    m.lathe((x, y + 0.12, z + 0.7), [(0.30, 0), (0.33, 0.2), (0.24, 0.55), (0.12, 0.75)], "stone", c, segments=10)
    m.lathe((x + 0.03 * turn, y - 0.14, z + 1.22), [(0.05, 0), (0.24, 0.08), (0.29, 0.26), (0.22, 0.46), (0.05, 0.54)], "stone", c, segments=10)
    for s in (-0.16, 0.16):
        m.beam((x + s, y - 0.28, z + 0.7), (x + s, y - 0.20, z + 1.25), 0.13, 0.13, "stone", c)


def burner(m: Mesh, x: float, y: float, z: float, size: float = 1.0, colour=tone("#6d6350")) -> None:
    """A round incense burner on three legs under a small roof."""
    m.lathe((x, y, z), [(r * size, h * size) for r, h in ((0.42, 0.0), (0.42, 0.18), (0.30, 0.25), (0.34, 0.5), (0.62, 0.75), (0.70, 1.05), (0.62, 1.22), (0.55, 1.22))], "painted_metal", colour, segments=16)
    for k in range(4):
        a = np.pi / 4 + k * np.pi / 2
        m.beam((x + 0.55 * size * np.cos(a), y + 0.55 * size * np.sin(a), z + 1.15 * size), (x + 0.55 * size * np.cos(a), y + 0.55 * size * np.sin(a), z + 2.1 * size), 0.06, 0.06, "painted_metal", colour, solid=False)
    m.lathe((x, y, z + 2.05 * size), [(r * size, h * size) for r, h in ((1.0, 0.0), (0.98, 0.06), (0.5, 0.28), (0.14, 0.52), (0.16, 0.62), (0.02, 0.8))], "roof_metal", tone("#9a6a3a"), segments=12)
