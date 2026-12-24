"""Parts that the landmarks in the north of Hsinchu County share: curved sheets, curtain walls, paved yards, farmhouses with halls and wings, low temple walls.

Buildings are drawn in the axes of _hsinchu_parts.Placed: x to the right as seen from the front, y into the building, z up.
"""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
from shapely.geometry import LineString, MultiPolygon, Point, Polygon, box
from shapely.ops import unary_union

from ..mesh import Mesh
from . import _hsinchu_parts as H
from ._hsinchu_parts import tone

SURVEY = {"source": "三維建物模型 (I3S)：房屋的外框與高度", "license": "free public web service", "credit": "內政部國土測繪中心", "url": "https://3dmaps.nlsc.gov.tw/"}
BRICK, STONE, WHITE, TIMBER, IRON = tone("#c4a08e", 0.85), tone("#a39d90"), tone("#e6e3da"), tone("#553827"), tone("#54585a")
ORANGE, PLAIN_TILE, OLD_TILE = tone("#d2733c", 0.70), tone("#a86a4e", 0.62), tone("#8d5b46", 0.6)
TERRACOTTA = ("stone_blocks", tone("#bf704e"))  # the smooth orange blocks of the old houses around 新埔
PAVING, STEEL = tone("#b3aca0"), tone("#c4c9ca")
DARK_PANE = (0.022, 0.026, 0.030)


def photos(category: str, what: str) -> dict:
    """An entry for SOURCES: free photos that were looked at for proportions and colours."""
    return {"source": f"Photos in Category:{category} ({what}, looked at only)", "license": "facts only", "credit": "Wikimedia Commons", "url": "https://commons.wikimedia.org/wiki/Category:" + category.replace(" ", "_")}


# --- features of the map ----------------------------------------------------------------------------------------

def middle(feature: dict) -> np.ndarray:
    return np.asarray(Polygon(feature["points"]).buffer(0).centroid.coords[0]) if feature["shape"] == "area" and len(feature["points"]) > 3 else np.mean(np.asarray(feature["points"], float)[:, :2], 0)


def find(features: list[dict], name: str, kinds=("building",), near=None, reach: float = 500.0) -> dict | None:
    """The largest area with this name, or None. near keeps places of the same name elsewhere out."""
    try:
        return H.named(features, name, kinds, near, reach)
    except LookupError:
        return None


def mark(features: list[dict], key: str, anchor, spots, kinds=("building", "building:part"), least: float = 0.0) -> None:
    """Tag the areas that a landmark stands in for, so that replaces() knows them in any frame.

    anchor is the name of a building or an (x, y); spots are points inside the wanted areas, in metres east and north of its middle.
    """
    if isinstance(anchor, str):
        found = find(features, anchor)
        if found is None:
            return
        anchor = middle(found)
    points = [Point(anchor[0] + x, anchor[1] + y) for x, y in spots]
    for f in features:
        if f["kind"] in kinds and f["shape"] == "area" and len(f["points"]) > 3:
            low, high = np.min(f["points"], 0), np.max(f["points"], 0)
            close = [p for p in points if low[0] <= p.x <= high[0] and low[1] <= p.y <= high[1]]
            if close:
                shape = Polygon(f["points"]).buffer(0)
                if shape.area >= least and any(shape.contains(p) for p in close):
                    f["tags"]["landmark"] = key


def paved(features: list[dict], key: str, house: dict | None, spot, rings) -> None:
    """Adds floors and yards that the map does not know, once: neither trees nor weeds grow there. For amend(), which is not told the frame.

    house is a building of the map and spot its middle in the landmark's own frame; rings() gives the outlines in that frame.
    """
    if house is None or any(f["tags"].get("yard") == key for f in features):
        return
    move = middle(house) - spot
    for ring in rings():
        points = (np.asarray(ring, float)[:, :2] + move).round(2).tolist()
        features.append({"kind": "highway", "type": "pedestrian", "shape": "area", "points": [*points, points[0]], "tags": {"highway": "pedestrian", "yard": key}})


def marked(key: str):
    """replaces() for everything that mark() has tagged."""
    return lambda feature: feature["tags"].get("landmark") == key


def outline(frame, places) -> np.ndarray:
    """An outline copied from the map or the survey, [(lat, lon), ...], in local metres."""
    p = np.asarray(places, float)
    return np.c_[frame.to_local(p[:, 0], p[:, 1])]


def streets(features: list[dict], around_: Polygon, extra: float = 0.6):
    """The land that roads take up near a shape. Footpaths do not count."""
    wide = {"motorway": 16, "trunk": 14, "primary": 14, "secondary": 11, "tertiary": 8, "residential": 6, "unclassified": 6, "service": 4.5, "living_street": 5}
    found = []
    for f in features:
        if f["kind"] == "highway" and f["shape"] == "line" and f["type"].removesuffix("_link") in wide:
            line = LineString(f["points"])
            if line.distance(around_) < 1:
                try:
                    width = float(f["tags"].get("width", "").split()[0])
                except (ValueError, IndexError):
                    width = wide[f["type"].removesuffix("_link")]
                found.append(line.buffer(width / 2 + extra, cap_style="flat"))
    return unary_union(found) if found else Polygon()


def corners(at: H.Placed, x0: float, x1: float, y0: float, y1: float) -> np.ndarray:
    """A rectangle in the axes of a building as a ring on the map."""
    return at.world([(x0, y0, 0), (x1, y0, 0), (x1, y1, 0), (x0, y1, 0)])[:, :2]


def level_of(ground, shape) -> float:
    """The usual height of the ground along an outline."""
    return H.levels(ground, np.asarray(max(H.parts(shape), key=lambda g: g.area).exterior.coords)[:, :2])[0]


class Fine(Mesh):
    """Draws into another mesh, with bricks of the size they have in Hsinchu. The shared texture shows the large stones of a castle."""

    def __init__(self, target: Mesh, scale: float = 2.2):
        self.target, self.scale = target, scale

    def add(self, vertices, faces, surface, colour=(0.5, 0.5, 0.5), uv=None, **options) -> None:
        if surface == "brick" and uv is None:
            corner = np.asarray(vertices, float).reshape(-1, 3)[np.asarray(faces, int).reshape(-1, 3)]
            normal = np.cross(corner[:, 1] - corner[:, 0], corner[:, 2] - corner[:, 0])
            normal /= np.maximum(np.linalg.norm(normal, axis=1, keepdims=True), 1e-9)
            uv = self._metres(corner, np.repeat(normal[:, None], 3, axis=1)).reshape(-1, 2) * self.scale
            vertices, faces = corner.reshape(-1, 3), np.arange(3 * len(corner)).reshape(-1, 3)
        self.target.add(vertices, faces, surface, colour, uv=uv, **options)


# --- bodies -----------------------------------------------------------------------------------------------------

def bars(m: Mesh, starts, ends, width: float, depth: float, surface: str, colour, **options) -> None:
    """Many straight bars at once: m.beam() for whole arrays of end points."""
    a, b = np.asarray(starts, float).reshape(-1, 3), np.asarray(ends, float).reshape(-1, 3)
    along = b - a
    length = np.linalg.norm(along, axis=1)
    a, b, along = a[length > 1e-6], b[length > 1e-6], along[length > 1e-6] / length[length > 1e-6][:, None]
    if not len(a):
        return
    up = np.where(np.abs(along[:, 2:]) < 0.95, [[0, 0, 1.0]], [[0, 1.0, 0]])
    side = np.cross(up, along)
    side /= np.linalg.norm(side, axis=1, keepdims=True)
    up = np.cross(along, side)
    foot = np.stack([a + side * sx * width / 2 + up * sy * depth / 2 for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))], 1)
    v = np.concatenate([foot, foot + (b - a)[:, None]], 1).reshape(-1, 3)
    faces = np.array([[0, 1, 5], [0, 5, 4], [1, 2, 6], [1, 6, 5], [2, 3, 7], [2, 7, 6], [3, 0, 4], [3, 4, 7], [3, 2, 1], [3, 1, 0], [4, 5, 6], [4, 6, 7]])
    m.add(v, (faces[None] + 8 * np.arange(len(a))[:, None, None]).reshape(-1, 3), surface, colour, **options)


def sheet(m: Mesh, grid, surface: str, colour, thick: float = 0.0, under=None, edge=None, smooth: bool = True, down: bool = False, **options) -> None:
    """A curved plate given by the points of its upper face, (rows, columns, 3). under and edge are (surface, colour). down shows a thin plate from below."""
    g = np.asarray(grid, float)
    rows, cols = g.shape[:2]
    r, c = np.meshgrid(np.arange(rows - 1), np.arange(cols - 1), indexing="ij")
    i = (r * cols + c).ravel()
    faces = np.concatenate([np.c_[i, i + 1, i + cols + 1], np.c_[i, i + cols + 1, i + cols]])
    v = g.reshape(-1, 3)
    corner = v[faces]
    if (np.cross(corner[:, 1] - corner[:, 0], corner[:, 2] - corner[:, 0])[:, 2].sum() < 0) != down:
        faces = faces[:, ::-1]
    m.add(v, faces, surface, colour, smooth=smooth, **options)
    if thick:
        low = v - [0, 0, thick]
        m.add(low, faces[:, ::-1], *(under or (surface, colour)), smooth=smooth, **options)
        rim = np.concatenate([np.arange(cols), np.arange(1, rows) * cols + cols - 1, (rows - 1) * cols + np.arange(cols - 1)[::-1], np.arange(1, rows - 1)[::-1] * cols])
        nxt, n = np.roll(np.arange(len(rim)), -1), len(rim)
        k = np.arange(n)
        ring = v[rim]
        area = (ring[:, 0] * np.roll(ring[:, 1], -1) - np.roll(ring[:, 0], -1) * ring[:, 1]).sum()
        side = np.concatenate([np.c_[k + n, nxt + n, nxt], np.c_[k + n, nxt, k]])
        m.add(np.concatenate([ring, low[rim]]), side if area > 0 else side[:, ::-1], *(edge or under or (surface, colour)), **options)


def wall_between(m: Mesh, low, high, surface: str, colour, **options) -> None:
    """Upright faces between two lines above each other. Its right side, seen along the lines, looks out."""
    a, b = np.asarray(low, float), np.asarray(high, float)
    i, n = np.arange(len(a) - 1), len(a)
    m.add(np.concatenate([a, b]), np.concatenate([np.c_[i, i + 1, i + 1 + n], np.c_[i, i + 1 + n, i + n]]), surface, colour, **options)


def tube(m: Mesh, path, radius: float, surface: str, colour, segments: int = 8, **options) -> None:
    """A round pipe along a line in space."""
    p = np.asarray(path, float)
    t = np.gradient(p, axis=0)
    t /= np.linalg.norm(t, axis=1, keepdims=True)
    up = np.where(np.abs(t[:, 2:]) < 0.95, [[0, 0, 1.0]], [[0, 1.0, 0]])
    a = np.cross(up, t)
    a /= np.linalg.norm(a, axis=1, keepdims=True)
    b = np.cross(t, a)
    q = np.linspace(0, 2 * np.pi, segments + 1)
    v = p[:, None] + radius * (np.cos(q)[None, :, None] * a[:, None] + np.sin(q)[None, :, None] * b[:, None])
    r, c = np.meshgrid(np.arange(len(p) - 1), np.arange(segments), indexing="ij")
    i = (r * (segments + 1) + c).ravel()
    n = segments + 1
    m.add(v.reshape(-1, 3), np.concatenate([np.c_[i, i + 1, i + n + 1], np.c_[i, i + n + 1, i + n]]), surface, colour, smooth=True, **options)


def curtain(m: Mesh, path, low: float, top, rows, pane=tone("#5f7f8c", 0.45), frame=STEEL, bar: float = 0.09, deep: float = 0.16, sill: float = 0.5, doors=()) -> None:
    """A glass wall along a line on the plan. Its right side, seen along the line, looks out.

    top gives the height at every point of the line, rows the heights of the level bars. The panes are seen from outside
    only, so that a visitor inside looks out through them; a sill keeps him in. doors are (first, last) points without glass below rows[1].
    """
    p, top = np.asarray(path, float)[:, :2], np.broadcast_to(np.asarray(top, float), (len(path),))
    levels = np.asarray(rows, float)
    run = np.diff(p, axis=0)
    out = np.c_[run[:, 1], -run[:, 0]] / np.maximum(np.hypot(*run.T), 1e-9)[:, None]
    opened = np.zeros(len(p) - 1, bool)
    for a, b in doors:
        opened[a:b] = True
    a, b = p[:-1], p[1:]
    foot = np.where(opened, levels[1], low)
    k = np.arange(len(a))
    n = len(a)
    v = np.concatenate([np.c_[a, foot], np.c_[b, foot], np.c_[b, top[1:]], np.c_[a, top[:-1]]])
    m.add(v, np.concatenate([np.c_[k, k + n, k + 2 * n], np.c_[k, k + 2 * n, k + 3 * n]]), "glass", pane)
    inside = np.zeros(len(p), bool)
    inside[1:-1] = opened[:-1] & opened[1:]
    foot = np.where(inside, levels[1], low)
    bars(m, np.c_[p, foot], np.c_[p, top], bar, deep, "painted_metal", frame, solid=False)
    for z in levels:
        on = (top[:-1] > z + 0.05) & (top[1:] > z + 0.05) & ~(opened & (z < levels[1] - 0.01))
        bars(m, np.c_[a[on], np.full(on.sum(), z)], np.c_[b[on], np.full(on.sum(), z)], deep, bar, "painted_metal", frame, solid=False)
    bars(m, np.c_[a, top[:-1]], np.c_[b, top[1:]], deep, bar * 1.6, "painted_metal", frame, solid=False)
    if sill:
        s = ~opened
        inner = -out * 0.18
        bars(m, np.c_[a[s] + inner[s], np.full(s.sum(), low + sill / 2)], np.c_[b[s] + inner[s], np.full(s.sum(), low + sill / 2)], 0.28, sill, "stone", tone("#8f8c86"))


def lamps(m: Mesh, spots, size=(0.3, 0.3), thick: float = 0.06, colour=tone("#fff2dc", 1.0)) -> None:
    """Flat lights under a ceiling, given by the middle of their lower face."""
    s = np.asarray(spots, float).reshape(-1, 3)
    H.blocks(m, np.c_[s[:, 0] - size[0] / 2, s[:, 0] + size[0] / 2, s[:, 1] - size[1] / 2, s[:, 1] + size[1] / 2, s[:, 2], s[:, 2] + thick], "lamp", colour, bottom=True, solid=False)


def pave(m: Mesh, ground, shape, colour=PAVING, surface: str = "stone", lift: float = 0.05, thick: float = 0.6, step: float = 4.0) -> None:
    """A paved yard that follows the ground, with a visible kerb."""
    for part in H.parts(shape):
        part = part.buffer(0)
        H.flat(m, _split(part, step), lambda x, y: np.asarray(ground(x, y), float) + lift, surface, colour)
        for line in (part.exterior, *part.interiors):
            p = np.asarray(line.segmentize(step).coords)[:, :2]
            z = np.asarray(ground(p[:, 0], p[:, 1]), float) + lift
            i, n = np.arange(len(p) - 1), len(p)
            turn = 1 if line.is_ccw == (line is part.exterior) else -1
            m.add(np.concatenate([np.c_[p, z - thick], np.c_[p, z]]), np.concatenate([np.c_[i, i + 1, i + 1 + n], np.c_[i, i + 1 + n, i + n]])[:, ::turn], surface, colour)


def _split(shape, step: float) -> MultiPolygon:
    """The same area in squares, so that a flat cover can follow uneven ground."""
    x0, y0, x1, y1 = shape.bounds
    pieces = []
    for x in np.arange(np.floor(x0 / step) * step, x1, step):
        column = shape.intersection(box(x, y0 - 1, x + step, y1 + 1))
        for y in np.arange(np.floor(y0 / step) * step, y1, step) if not column.is_empty else ():
            pieces += H.parts(column.intersection(box(x - 1, y, x + step + 1, y + step)))
    return MultiPolygon(pieces)


# --- old houses of southern Fujian and Hakka style ----------------------------------------------------------------

@dataclass
class Look:
    """Walls and roof of a farmhouse or a clan hall."""
    wall: tuple = ("brick", BRICK)
    base: tuple = ("stone", STONE)
    end: tuple | None = None  # gable walls, like the others by default
    foot: float = 0.9  # height of the stone below the wall
    tile: tuple = PLAIN_TILE
    ridge: tuple = (OLD_TILE, WHITE, tone("#6d6d6a"))
    crown: float = 0.5  # how far the ends of the ridge rise
    tail: float = 0.55
    frame: tuple = field(default_factory=lambda: tone("#6b4a35"))
    post: tuple = STONE  # columns of a porch
    leaf: tuple = tone("#8c2f24")  # doors


def house(m: Mesh, w: float, d: float, eave: float, rise: float, look: Look, openings=(), back=(), gables=((), ()), floor: float = 0.1, deep: float = 1.2, over: float = 0.55, side: float = 0.25, recess: tuple | None = None, plain: bool = False) -> None:
    """A long low house, front on y = 0, middle on x = 0. openings and back are [(x, sill, width, height, kind)] with kind door, window, bars or open.

    gables has the same for the left and the right end wall, x counted from the middle of that wall. recess is
    (x0, x1, depth): this part of the front lies back as a porch.
    """
    h, end = w / 2, look.end or look.wall
    H.block(m, -h, h, 0.0, d, -deep, floor, *look.base)
    turned = H.Placed(m, 0.0, d, 0.0, 0.0)
    for at, holes, step in ((m, openings, recess), (turned, back, None)):
        spans = [(-h, h, 0.0)] if not step else [(-h, step[0], 0.0), (step[0], step[1], step[2]), (step[1], h, 0.0)]
        for x0, x1, y in spans:
            _face(at, x0, x1, y, floor, eave, look, [o for o in holes if x0 <= o[0] < x1])
        if step:
            for x, s in ((step[0], 1), (step[1], -1)):
                H.block(at, min(x, x - s * 0.24), max(x, x - s * 0.24), 0.0, step[2], floor, eave, *look.wall)
            H.painted_beam(at, step[0], step[1], 0.12, eave - 0.42, 0.34, 0.14)
    for x0, x1, holes, turn in ((-h, -h + 0.28, gables[0], 90.0), (h - 0.28, h, gables[1], 270.0)):
        H.block(m, x0, x1, 0.02, d - 0.02, floor, eave, *end)
        H.block(m, x0 - (0.02 if x0 < 0 else 0), x1 + (0.02 if x0 > 0 else 0), 0.0, d, floor, floor + look.foot, *look.base)
        if holes:
            face = H.Placed(m, -h - 0.02 if x0 < 0 else h + 0.02, d / 2, 0.0, 180.0 + turn)
            for x, sill, a, b, kind in holes:
                shape = H.opening(x, floor + sill, a, b)
                H.panel(face, shape, -0.01, "wood", look.leaf if kind == "door" else (0.02, 0.018, 0.015), solid=False)
                H.panel(face, shape.buffer(0.10, join_style="mitre").difference(shape), -0.05, "stone", STONE, depth=0.05, solid=False)
                if kind != "door":
                    H.blocks(face, [(q - 0.035, q + 0.035, -0.05, 0.0, floor + sill, floor + sill + b) for q in np.linspace(x - a / 2, x + a / 2, 7)[1:-1]], "stone", STONE, solid=False)
    H.gable_roof(m, -h - side, h + side, -over, d + over, eave, rise, look.tile, crown=look.crown, tail=min(look.tail, 0.1 * w) if look.crown else 0.1, ridge_height=0.36, gable=end, wall_y=(0.0, d), decorated=not plain, colours=look.ridge, sag=0.06, pitch=0.46)


def _face(m: Mesh, x0: float, x1: float, y: float, low: float, high: float, look: Look, holes) -> None:
    """One wall: stone below, brick or plaster above, doors and windows."""
    shapes = [(H.opening(x, low + sill, w, h), kind) for x, sill, w, h, kind in holes]
    cut = unary_union([s for s, _ in shapes]) if shapes else Polygon()
    for z0, z1, skin in ((low, low + look.foot, look.base), (low + look.foot, high, look.wall)):
        H.panel(m, box(x0, z0, x1, z1).difference(cut), y, *skin, depth=0.22)
    for shape, kind in shapes:
        a, z0, b, z1 = shape.bounds
        if kind == "open":
            continue
        if kind == "door":
            H.panel(m, shape, y + 0.18, "wood", look.leaf)
            H.blocks(m, [((a + b) / 2 - 0.012, (a + b) / 2 + 0.012, y + 0.16, y + 0.19, z0, z1)], "wood", H.DARK, solid=False)
        elif kind == "bars":
            H.glazing(m, shape, y + 0.12, (5, 1), STONE, (0.02, 0.018, 0.015), 0.06, "stone")
        else:
            H.glazing(m, shape, y + 0.12, (2, 2), look.frame, DARK_PANE, 0.06, "wood")
        H.panel(m, shape.buffer(0.09, join_style="mitre").difference(shape), y - 0.03, "stone" if kind == "bars" else "wood", STONE if kind == "bars" else look.frame, depth=0.03, solid=False)


def wing(m: H.Placed, x0: float, x1: float, y0: float, y1: float, opens: float, eave: float, rise: float, look: Look, up: float = 0.0, doors: int = 3, plain: bool = True, over: float = 0.6) -> None:
    """A long house along one side of a court; its gable end looks to the front. opens is +1 when the court lies to its right."""
    length = y1 - y0
    at = H.Placed(m, x1 if opens > 0 else x0, (y0 + y1) / 2, up, 180.0 + (270.0 if opens > 0 else 90.0))
    step = length / doors
    k = -length / 2 + step * (np.arange(doors) + 0.5)
    holes = [(x, 0.0, 1.05, 2.1, "door") for x in k] + [(x + s * step * 0.31, 0.95, 0.8, 0.95, "window") for x in k for s in (-1, 1) if step > 3.2]
    front = [(0.0, 1.05, 0.95, 1.25, "bars")]
    house(at, length, x1 - x0, eave, rise, look, holes, gables=(front, ()) if opens > 0 else ((), front), plain=plain, over=over)


def porch_hall(m: H.Placed, w: float, d: float, centre: float, eave: float, rise: float, look: Look, name: str = "", porch: float = 2.4, step: float = 0.42, floor: float = 0.3, opened: bool = False, altar: bool = True, board=tone("#2a2320"), columns: int = 2, reach: float = 0.95) -> None:
    """The hall of a clan: a middle part under a higher roof with a porch on columns, a lower room at each side, ridges like the tail of a swallow.

    opened leaves the back of the middle part open towards a court.
    """
    h, c, t = w / 2, centre / 2, 0.3
    H.block(m, -h, h, -0.5, d, -1.2, floor, "stone", H.GRANITE)
    H.stairs(m, -c * 0.6, c * 0.6, -0.5, -0.02, floor, "stone", H.GRANITE, run=0.34)
    end = look.end or look.wall
    for s in (-1, 1):
        a, b = sorted((s * c, s * h))
        if b - a > 0.8:
            window = [((a + b) / 2, 1.0, 0.95, 1.2, "bars")] if b - a > 1.8 else []
            _face(m, a, b, 0.25, floor, eave - step, look, window)
            H.gable_roof(m, a - (0.35 if s < 0 else -0.1), b + (0.35 if s > 0 else -0.1), -reach + 0.2, d + 0.5, eave - step, rise, look.tile, crown=look.crown * min(1.0, (b - a) / 6), tail=min(look.tail, 0.1 * (b - a)), ridge_height=0.38, gable=end, wall_y=(0.25, d), colours=look.ridge, sag=0.07, pitch=0.4)
        H.blocks(m, [(s * h - (t if s > 0 else 0), s * h + (0 if s > 0 else t), 0.25, d, floor, eave - step)], *end)
        H.blocks(m, [(s * h - (t + 0.02 if s > 0 else 0.02), s * h + (0.02 if s > 0 else t + 0.02), 0.2, d + 0.02, floor, floor + look.foot)], *look.base)
        x = s * c
        H.blocks(m, [(x - t / 2, x + t / 2, 0.25, d if not opened else d - 0.8, floor, eave + 0.1)], *look.wall)
        if not opened or b - a > 0.8:
            H.blocks(m, [(a, b, d - t, d, floor, eave - step)], *end)
    if not opened:
        H.blocks(m, [(-c, c, d - t, d, floor, eave)], *end)
    # Wall behind the porch: open double doors between two windows
    wide = min(2.6, centre * 0.32)
    door = H.opening(0.0, floor, wide, 2.5)
    side = (c + wide / 2) / 2
    windows = [H.opening(s * side, floor + 1.0, min(1.1, (c - wide / 2) * 0.55), 1.2) for s in (-1, 1)]
    for z0, z1, skin in ((floor, floor + look.foot, look.base), (floor + look.foot, eave, look.wall)):
        H.panel(m, box(-c, z0, c, z1).difference(unary_union([door, *windows])), porch, *skin, depth=0.24, back=True)
    for window in windows:
        H.glazing(m, window, porch + 0.1, (5, 1), look.frame, (0.02, 0.018, 0.015), 0.06, "wood")
        H.panel(m, window.buffer(0.10, join_style="mitre").difference(window), porch - 0.03, "wood", look.frame, depth=0.03, solid=False)
    H.blocks(m, [(-wide / 2 - 0.14, -wide / 2, porch - 0.05, porch + 0.28, floor, floor + 2.64), (wide / 2, wide / 2 + 0.14, porch - 0.05, porch + 0.28, floor, floor + 2.64), (-wide / 2, wide / 2, porch - 0.05, porch + 0.28, floor + 2.5, floor + 2.64)], "wood", look.frame, bottom=True)
    H.blocks(m, [(s * wide / 2 - 0.04, s * wide / 2 + 0.04, porch + 0.28, porch + 0.24 + wide / 2, floor + 0.02, floor + 2.5) for s in (-1, 1)], "wood", look.leaf, bottom=True)
    x = np.linspace(-c * 0.88, c * 0.88, columns) if columns > 2 else np.array([-c * 0.52, c * 0.52])[:columns]
    for q in x:
        H.column(m, q, 0.3, floor, eave - floor + 0.05, 0.17, "stone", look.post, base=H.GRANITE)
        m.beam((q, 0.0, eave - 0.05), (q, porch, eave + 0.35), 0.16, 0.24, "wood", look.frame, solid=False)
    m.beam((-c, 0.3, eave - 0.18), (c, 0.3, eave - 0.18), 0.18, 0.34, "wood", look.frame)
    m.beam((-c, 0.3, eave - 0.62), (c, 0.3, eave - 0.62), 0.12, 0.2, "wood", look.leaf, solid=False)
    H.gable_roof(m, -c - 0.3, c + 0.3, -reach, d + 0.55, eave, rise + 0.1, look.tile, crown=look.crown, tail=min(look.tail, 0.1 * centre), ridge_height=0.46, gable=end, wall_y=(0.0, d), colours=look.ridge, sag=0.07, pitch=0.4)
    H.block(m, -c, c, porch, d - 0.3, eave + 0.02, eave + 0.08, "wood", tone("#3a2418"), bottom=True)
    if altar:
        H.altar(m, 0.0, d - 2.7, floor, min(centre * 0.5, 3.6), 2.5)
    if name:
        H.plaque(m, name, 0.0, porch - 0.08, floor + 2.72, 0.62 * len(name) + 0.2, 0.66, 0.44, ground=board)
    for s in (-1, 1):
        H.lantern(m, s * wide * 0.75, porch * 0.5, eave - 0.35, 0.2)


def yard_wall(m: H.Placed, x0: float, x1: float, y: float, height: float = 1.7, gate: float = 2.2, tall: float = 2.6, foot: float = 0.55, base=("cobble", tone("#a89a80")), body=("brick", BRICK), cap=OLD_TILE, lattice: bool = True, bars_: bool = True, frame=STONE, words: str = "") -> None:
    """The wall in front of a court with a gate in its middle: cobbles, brick with lattice panels, a coping of tiles."""
    middle = (x0 + x1) / 2
    for a, b in ((x0, middle - gate / 2 - 0.35), (middle + gate / 2 + 0.35, x1)):
        H.blocks(m, [(a, b, y - 0.03, y + 0.33, -0.7, foot)], *base)
        H.blocks(m, [(a, b, y, y + 0.3, foot, height)], *body)
        H.blocks(m, [(a, b, y - 0.12, y + 0.42, height, height + 0.10), (a, b, y - 0.02, y + 0.32, height + 0.10, height + 0.2)], "roof_tiles", cap, bottom=True)
        if lattice:
            for x in np.linspace(a, b, max(1, round((b - a) / 3.2)) + 1)[:-1] + (b - a) / max(1, round((b - a) / 3.2)) / 2:
                for face, side in ((m, y - 0.02), (H.Placed(m, 0, 0, 0, 0.0), -y - 0.32)):
                    q = x if face is m else -x
                    H.panel(face, H.opening(q, foot + 0.25, 1.1, height - foot - 0.45), side, "brick", tuple(0.55 * c for c in body[1]), solid=False)
                    H.blocks(face, [(q + k * 0.22 - 0.05, q + k * 0.22 + 0.05, side - 0.02, side, foot + 0.25, height - 0.2) for k in range(-2, 3)], *body, solid=False)
    for s in (-1, 1):
        x = middle + s * (gate / 2 + 0.18)
        H.blocks(m, [(x - 0.22, x + 0.22, y - 0.08, y + 0.38, -0.7, tall), (x - 0.3, x + 0.3, y - 0.16, y + 0.46, tall, tall + 0.14)], "stone", frame, bottom=True)
        if bars_:  # leaves of iron bars that stand open
            for k in np.linspace(0.05, gate / 2 - 0.05, 6):
                H.blocks(m, [(x - s * 0.26 - 0.015, x - s * 0.26 + 0.015, y + 0.35 + k - 0.015, y + 0.35 + k + 0.015, 0.05, tall * 0.8)], "painted_metal", IRON, solid=False)
            H.blocks(m, [(x - s * 0.26 - 0.02, x - s * 0.26 + 0.02, y + 0.38, y + 0.32 + gate / 2, z, z + 0.05) for z in (0.12, tall * 0.45, tall * 0.8 - 0.03)], "painted_metal", IRON, bottom=True, solid=False)
    if words:
        H.blocks(m, [(middle - gate / 2 - 0.4, middle + gate / 2 + 0.4, y - 0.08, y + 0.38, tall - 0.25, tall + 0.05)], "stone", frame, bottom=True)
        H.plaque(m, words, middle, y - 0.1, tall - 0.62, 0.42 * len(words) + 0.2, 0.42, 0.3)


def low_wall(m: Mesh, path, height: float, thick: float = 0.3, body=("brick", BRICK), cap=ORANGE, foot: float = 0.8, base=("stone", STONE), windows: float = 0.0) -> None:
    """A garden or temple wall with a small tiled coping. Heights of the path are those of the ground at its foot."""
    p = np.asarray(path, float)
    for a, b in zip(p[:-1], p[1:]):
        at, length = H.between(m, a[:2], b[:2])
        low, high = min(a[2], b[2]), max(a[2], b[2])
        H.block(at, 0, length, -thick / 2, thick / 2, low - 0.6, high + height, *body)
        if foot:
            H.block(at, 0, length, -thick / 2 - 0.03, thick / 2 + 0.03, low - 0.6, high + foot, *base)
        top = high + height
        H.blocks(at, [(0, length, -thick / 2 - 0.2, thick / 2 + 0.2, top, top + 0.10), (0, length, -thick / 2 - 0.06, thick / 2 + 0.06, top + 0.10, top + 0.24)], "roof_tiles", cap, bottom=True)
        if windows:
            for x in np.arange(windows / 2, length, windows):
                for turn in (0.0, 180.0):
                    face = at.side(x, -thick / 2 - 0.02, 0.0) if turn == 0 else at.side(x, thick / 2 + 0.02, 180.0)
                    H.panel(face, H.disc(0.0, high + height * 0.62, 0.42, 8), 0.0, "stone", H.RIDGE_GREEN, solid=False)


def pavilion(m: Mesh, x: float, y: float, z: float, radius: float, height: float, sides: int = 6, roof=ORANGE, posts=tone("#a33a28"), floors: int = 1, rise: float = 0.0, base: float = 0.35, seat: bool = True) -> None:
    """A small open pavilion with a pointed roof, or a bell tower when it has more floors."""
    a = np.linspace(0, 2 * np.pi, sides + 1)[:-1] + np.pi / sides
    ring = lambda r: np.c_[x + r * np.cos(a), y + r * np.sin(a)]
    m.prism(ring(radius * 1.12), z - 1.2, z + base, "stone", H.GRANITE)
    rise = rise or radius * 0.7
    for k in range(floors):
        low = z + base + k * (height + rise * 0.45)
        r = radius * (0.9 - 0.12 * k)
        for px, py in ring(r):
            H.column(m, px, py, low, height, 0.13, "painted_metal", posts, segments=8)
        p = ring(r)
        q = np.roll(p, -1, 0)
        if seat and k == 0:
            bars(m, np.c_[p[1:], np.full(sides - 1, low + 0.42)], np.c_[q[1:], np.full(sides - 1, low + 0.42)], 0.3, 0.1, "stone", H.GRANITE)
        elif k:
            m.prism(ring(r * 1.12), low - 0.12, low, "wood", tone("#7a4a36"), bottom=True)
            bars(m, np.c_[p, np.full(sides, low + 0.8)], np.c_[q, np.full(sides, low + 0.8)], 0.08, 0.1, "wood", posts, solid=False)
        bars(m, np.c_[p, np.full(sides, low + height - 0.22)], np.c_[q, np.full(sides, low + height - 0.22)], 0.14, 0.34, "wood", H.RIDGE_GREEN)
        spire(m, x, y, low + height, r * 1.45, rise if k == floors - 1 else rise * 0.55, sides, roof, 0.05 if k == floors - 1 else r * 0.85)
    m.lathe((x, y, z + base + (floors - 1) * (height + rise * 0.45) + height + rise - 0.05), [(0.10, 0), (0.20, 0.10), (0.10, 0.25), (0.15, 0.36), (0.02, 0.62)], "plaster", H.GILT, segments=8, solid=False)


def spire(m: Mesh, x: float, y: float, z: float, radius: float, rise: float, sides: int = 6, colour=ORANGE, top: float = 0.05, rings: int = 5) -> None:
    """A pointed tiled roof whose corners turn up."""
    a = np.linspace(0, 2 * np.pi, sides * 2 + 1) + np.pi / sides
    corner = np.where(np.arange(sides * 2 + 1) % 2 == 0, 1.0, np.cos(np.pi / sides))
    t = np.linspace(0, 1, rings + 1)
    r = radius + (top - radius) * t
    high = z + rise * t**1.35
    v = np.stack([np.stack([x + r_ * corner * np.cos(a), y + r_ * corner * np.sin(a), h + 0.16 * radius * (1 - t_) ** 3 * (corner == 1.0)], -1) for r_, h, t_ in zip(r, high, t)])
    sheet(m, v, "roof_tiles", colour, 0.12, ("wood", H.SOFFIT), ("roof_tiles", tuple(0.8 * c for c in colour)), smooth=False)
    for k in range(0, sides * 2, 2):
        H.ribbon(m, v[:, k], -0.03, 0.14, 0.07, "plaster", H.RIDGE_GREEN, solid=False)


# --- modern buildings -----------------------------------------------------------------------------------------------

def volume(m: Mesh, shape, floor: float, low: float, high: float, surface: str = "facade", colour=BRICK, cap=H.CONCRETE, rim: float = 0.6, out: float = 0.12, bay: float = 2.8, storey: float = 3.3) -> None:
    """A plain modern building over an outline of the map, windows by texture, a coping around its flat roof.

    low is the lowest ground at its foot. storey is the height of one floor, which the texture shows as 3.3 m.
    """
    k = 3.3 / storey
    for part in H.parts(shape):
        H.slab(m, part, low - 1.0, high, surface, colour, v_range=((low - 1.0 - floor) * k, (high - floor) * k), bay=bay, top="concrete", top_colour=tone("#8f8c85"))
        if rim:
            H.slab(m, part.buffer(out, join_style="mitre").difference(part.buffer(-0.3, join_style="mitre")), high - rim * 0.6, high + rim * 0.6, "concrete", cap, bottom=True)


def ground_under(ground, shape) -> tuple[float, float]:
    """Usual and lowest height of the ground along the outline of a shape."""
    return H.levels(ground, np.asarray(max(H.parts(shape), key=lambda g: g.area).exterior.coords)[:, :2])


def shape_of(feature: dict) -> Polygon:
    shape = Polygon(feature["points"], feature.get("holes", ())).buffer(0)
    return max(H.parts(shape), key=lambda g: g.area)


def dome(m: Mesh, shape, height, surface: str, colour, step: float = 4.0, thick: float = 0.4, under=None) -> None:
    """A roof over any outline whose height varies in both directions."""
    pieces = _split(shape, step)
    H.flat(m, pieces, height, surface, colour)
    ring = np.asarray(shape.exterior.segmentize(step / 2).coords)[:, :2]
    ring = ring if shape.exterior.is_ccw else ring[::-1]
    z = height(ring[:, 0], ring[:, 1])
    wall_between(m, np.c_[ring, z - thick], np.c_[ring, z], surface, under or colour)


# --- temples --------------------------------------------------------------------------------------------------------

def ball(m: Mesh, centre, radii, surface: str, colour, turn: float = 0.0, segments: int = 12, **options) -> None:
    """An ellipsoid, for figures of stone told by their outline. turn is clockwise in degrees seen from above."""
    q, t = np.linspace(-np.pi / 2, np.pi / 2, segments // 2 + 1), np.linspace(0, 2 * np.pi, segments + 1)
    x, y, z = np.cos(q)[:, None] * np.cos(t) * radii[0], np.cos(q)[:, None] * np.sin(t) * radii[1], np.sin(q)[:, None] * np.ones_like(t) * radii[2]
    a = np.radians(-turn)
    v = np.stack([centre[0] + x * np.cos(a) - y * np.sin(a), centre[1] + x * np.sin(a) + y * np.cos(a), centre[2] + z], -1).reshape(-1, 3)
    r, c = np.meshgrid(np.arange(segments // 2), np.arange(segments), indexing="ij")
    i, n = (r * (segments + 1) + c).ravel(), segments + 1
    m.add(v, np.concatenate([np.c_[i, i + 1, i + n + 1], np.c_[i, i + n + 1, i + n]]), surface, colour, smooth=True, **options)


def guardian(m: Mesh, x: float, y: float, z: float, size: float = 1.0, colour=tone("#9b988c"), side: float = 1.0, base: float = 0.9, sphere: float = 0.0, stone=H.GRANITE) -> None:
    """A stone lion that sits on a pedestal and looks to the front, one paw on a ball. side is +1 when the ball is to its right on the picture."""
    s = size
    H.blocks(m, [(x - 0.75 * s, x + 0.75 * s, y - 1.0 * s, y + 1.0 * s, z - 0.6, z + base), (x - 0.86 * s, x + 0.86 * s, y - 1.1 * s, y + 1.1 * s, z + base - 0.14, z + base)], "stone", stone, bottom=True)
    z += base
    ball(m, (x, y + 0.35 * s, z + 0.62 * s), (0.50 * s, 0.72 * s, 0.62 * s), "stone", colour)
    ball(m, (x, y - 0.15 * s, z + 1.05 * s), (0.44 * s, 0.42 * s, 0.62 * s), "stone", colour)
    ball(m, (x, y - 0.40 * s, z + 1.72 * s), (0.44 * s, 0.44 * s, 0.42 * s), "stone", colour)
    ball(m, (x, y - 0.78 * s, z + 1.60 * s), (0.27 * s, 0.22 * s, 0.20 * s), "stone", colour)
    H.blocks(m, [(x - 0.2 * s, x + 0.2 * s, y - 0.98 * s, y - 0.7 * s, z + 1.50 * s, z + 1.57 * s)], "stone", tuple(0.35 * c for c in colour), bottom=True, solid=False)
    for k in np.linspace(-0.9, 0.9, 7):  # curls of the mane
        for h, back in ((1.72, 0.0), (1.42, 0.12)):
            ball(m, (x + 0.50 * s * np.sin(k * 1.7), y - (0.30 - back) * s + 0.42 * s * (1 - np.cos(k * 1.7)), z + h * s + 0.22 * s * np.cos(k * 1.7)), (0.14 * s,) * 3, "stone", tuple(0.9 * c for c in colour), segments=6)
    for k in (-1, 1):
        m.beam((x + k * 0.28 * s, y - 0.42 * s, z), (x + k * 0.26 * s, y - 0.25 * s, z + 1.0 * s), 0.24 * s, 0.26 * s, "stone", colour)
        ball(m, (x + k * 0.42 * s, y + 0.55 * s, z + 0.32 * s), (0.26 * s, 0.42 * s, 0.32 * s), "stone", colour, segments=8)
        ball(m, (x + k * 0.30 * s, y - 0.34 * s, z + 2.08 * s), (0.09 * s, 0.07 * s, 0.13 * s), "stone", colour, segments=6)
    ball(m, (x, y + 1.02 * s, z + 1.0 * s), (0.16 * s, 0.14 * s, 0.42 * s), "stone", colour, segments=8)
    r = sphere or 0.26 * s
    ball(m, (x + side * 0.36 * s, y - 0.72 * s, z + r), (r, r, r), "stone", tuple(0.92 * c for c in colour), segments=10)


def coping(m: Mesh, x0: float, x1: float, y0: float, y1: float, z: float, colour=ORANGE, rise: float = 0.32) -> None:
    """The small tiled roof on top of a wall."""
    H.gable_roof(m, x0, x1, y0, y1, z, rise, colour, sag=0.02, crown=0.0, tail=0.04, ridge_height=0.22, gable=None, decorated=False, pitch=0.30)


def archway(m: H.Placed, posts, heights, roofs, depth: float = 1.0, words=(), roof=tone("#8a6a44", 0.62), stone=tone("#aaa79f"), size: float = 0.62, thick: float = 0.62, ridge=(tone("#3f7a62"), tone("#c9c3ae"), H.RIDGE_BLUE), solid_base: bool = True) -> None:
    """A gate of honour: stone posts, painted beams and brackets, tiled roofs in steps.

    posts gives the middle of the posts along x, heights the height of the opening between each pair, roofs one
    (x0, x1, height of the eave) per roof. words are (text for the front, text for the back) of the middle bay.
    """
    tops = [max(z for a, b, z in roofs if a - 0.3 <= p <= b + 0.3) for p in posts]
    for p, top in zip(posts, tops):
        H.blocks(m, [(p - thick / 2, p + thick / 2, -depth / 2, depth / 2, -1.2, top - 0.3)], "stone", stone)
        if solid_base:
            H.blocks(m, [(p - thick / 2 - 0.12, p + thick / 2 + 0.12, -depth / 2 - 0.16, depth / 2 + 0.16, -1.2, 0.8)], "stone", H.GRANITE)
        for s in (-1, 1):  # dark strips with golden couplets
            y = s * (depth / 2 + 0.02)
            face = m.side(p, y, 0.0 if s < 0 else 180.0)
            H.panel(face, H.opening(0.0, 1.5, thick * 0.6, min(top - 2.6, 4.2)), 0.0, "stone", tone("#2b2c30"), solid=False)
    for a, b, high in zip(posts, posts[1:], heights):
        over = max(z for c, d, z in roofs if c - 0.3 <= (a + b) / 2 <= d + 0.3)
        z = high
        while z < over - 0.55:
            for s in (-1, 1):
                H.painted_beam(m, a, b, s * depth * 0.32, z, 0.42, 0.18)
            z += 0.62
        H.blocks(m, [(a, b, -depth * 0.25, depth * 0.25, high, over - 0.3)], "wood", tone("#27506b"), bottom=True)
    for a, b, z in roofs:
        # Rows of brackets that widen towards the eave
        for k in range(3):
            H.blocks(m, [(a + 0.55 - 0.15 * k, b - 0.55 + 0.15 * k, -depth / 2 - 0.12 - 0.22 * k, depth / 2 + 0.12 + 0.22 * k, z - 0.62 + 0.2 * k, z - 0.44 + 0.2 * k)], "wood", (H.RIDGE_GREEN, tone("#2d5f8f"), H.RIDGE_GREEN)[k], bottom=True, solid=False)
        H.hip_gable_roof(m, a, b, -depth / 2 - 0.95, depth / 2 + 0.95, z, 1.05, 0.55, roof, lift=0.42, reach=1.6, crown=0.28, tail=0.45, ridge_height=0.36, pitch=0.28, colours=ridge)
    middle = (posts[len(posts) // 2 - 1] + posts[len(posts) // 2]) / 2
    top = max(z for *_, z in roofs)
    for text, turn in zip(words, (0.0, 180.0)):
        face = m.side(middle, -depth / 2 - 0.12 if turn == 0 else depth / 2 + 0.12, turn)
        H.plaque(face, text, 0.0, -0.1, top - 1.75, (size + 0.16) * len(text) + 0.3, size * 1.5, size, ground=tone("#1f3a5c"), ink=tone("#e6c65a"))


def pad(ground, ring, height: float | None = None, fade: float = 4.0) -> dict:
    """An entry of site(): level ground below an outline."""
    ring = np.asarray(ring, float)[:, :2]
    return {"ring": ring.tolist(), "height": float(level_of(ground, Polygon(ring)) if height is None else height), "fade": fade}


def turret(m: H.Placed, x: float, y: float, z: float, stages, sides: int = 8, roof=ORANGE, wall=("stone", tone("#8d8d8a")), post=tone("#b02a22"), rail=WHITE, beam=H.RIDGE_GREEN, dragons: float = 1.0) -> float:
    """A drum or bell tower with several roofs. stages are (kind, radius, height, cap): wall, window or open; roof or rail. Returns the height of its tip."""
    a = np.linspace(0, 2 * np.pi, sides + 1)[:-1] + np.pi / sides
    ring = lambda r: np.c_[x + r * np.cos(a), y + r * np.sin(a)]
    lines = lambda r, h: (np.c_[ring(r), np.full(sides, h)], np.c_[np.roll(ring(r), -1, 0), np.full(sides, h)])
    for k, (kind, r, tall, cap) in enumerate(stages):
        body = r * (0.72 if kind == "open" else 1.0)
        m.prism(ring(body), z - (1.4 if k == 0 else 0.1), z + tall, *wall)
        for t in np.degrees(a - np.pi / sides) if kind != "wall" else ():
            face = m.side(x + body * np.cos(np.pi / sides) * np.cos(np.radians(t)), y + body * np.cos(np.pi / sides) * np.sin(np.radians(t)), -90.0 - t, z)
            size = min(0.55, body * np.sin(np.pi / sides) * 0.62)
            H.panel(face, H.disc(0.0, tall * 0.55, size, 8), -0.04, "stone", WHITE, depth=0.04, solid=False)
            H.panel(face, H.disc(0.0, tall * 0.55, size * 0.78, 8), -0.05, "wood", (0.03, 0.028, 0.025), solid=False)
        if kind == "open":
            for px, py in ring(r):
                H.column(m, px, py, z, tall, 0.13, "painted_metal", post, segments=8)
        z += tall
        if cap == "rail":
            m.prism(ring(r * 1.22), z - 0.12, z + 0.16, "stone", rail, bottom=True)
            z += 0.16
            p, q = lines(r * 1.18, z + 0.78)
            bars(m, p, q, 0.16, 0.14, "stone", rail)
            bars(m, p - [0, 0, 0.42], q - [0, 0, 0.42], 0.09, 0.5, "stone", rail)
            bars(m, p - [0, 0, 0.78], p + [0, 0, 0.18], 0.2, 0.2, "stone", rail)
            continue
        bars(m, *[e - [0, 0, 0.24] for e in lines(r, z)], 0.16, 0.44, "wood", beam)
        last = k == len(stages) - 1
        wide, inner = r * 1.42, 0.05 if last else stages[k + 1][1] * 0.98
        rise = wide * 0.62 if last else (wide - inner) * 0.55
        spire(m, x, y, z, wide, rise, sides, roof, inner)
        if dragons:
            for t in a:
                out = np.array([np.cos(t), np.sin(t)])
                path = [(*(np.array([x, y]) + out * wide * f), z + g * dragons) for f, g in ((0.72, 0.42), (0.9, 0.26), (1.02, 0.42), (1.12, 0.85), (1.04, 1.12))]
                tube(m, path, 0.085 * dragons, "plaster", H.RIDGE_GREEN, 5, solid=False)
                ball(m, path[-1], (0.17 * dragons,) * 3, "plaster", tone("#b98a4a"), segments=6, solid=False)
        z += rise
    m.lathe((x, y, z - 0.05), [(0.10, 0), (0.24, 0.12), (0.12, 0.3), (0.2, 0.5), (0.1, 0.8), (0.14, 0.95), (0.02, 1.15)], "plaster", H.GILT, segments=8, solid=False)
    return z


def hall_tiers(m: H.Placed, x0: float, x1: float, y0: float, y1: float, z: float, levels, roof=ORANGE, wall=("plaster", tone("#a33e2c")), post=tone("#b02a22"), over: float = 1.4, bay: float = 3.4, ridge=(H.TILE_RED, H.RIDGE_CREAM, H.RIDGE_BLUE), pitch: float = 0.5, figures: float = 1.2, lift: float = 0.6) -> float:
    """The upper hall of a palace with one roof above the other. levels are (height of the wall, how far it lies back from the one below). Returns the height of the ridge."""
    for k, (tall, back) in enumerate(levels):
        x0, x1, y0, y1 = x0 + back, x1 - back, y0 + back, y1 - back
        H.block(m, x0 + 0.5, x1 - 0.5, y0 + 0.5, y1 - 0.5, z - 0.6, z + tall, *wall)
        n = max(3, round((x1 - x0) / bay) + 1)
        for x in np.linspace(x0 + 0.2, x1 - 0.2, n):
            H.column(m, x, y0 + 0.2, z - 0.1, tall, 0.15, "painted_metal", post, segments=8)
        if tall > 1.6:  # lattice between the columns
            for a, b in zip(np.linspace(x0 + 0.2, x1 - 0.2, n), np.linspace(x0 + 0.2, x1 - 0.2, n)[1:]):
                H.glazing(m, H.opening((a + b) / 2, z + 0.35, (b - a) - 0.9, tall - 1.1), y0 + 0.48, (4, 3), tone("#c49a48"), (0.03, 0.028, 0.025), 0.05, "wood")
        for s, y in ((0, y0), (1, y1)):
            H.painted_beam(m, x0, x1, y + (0.2 if s == 0 else -0.2), z + tall - 0.55, 0.5)
        for x in (x0 + 0.2, x1 - 0.2):
            m.beam((x, y0, z + tall - 0.3), (x, y1, z + tall - 0.3), 0.16, 0.5, "wood", H.RIDGE_GREEN)
        z += tall
        if k < len(levels) - 1:
            run = over + levels[k + 1][1] + 0.5
            H.skirt_roof(m, x0 - over, x1 + over, y0 - over, y1 + over, z, run, run * 0.5, roof, lift=lift, pitch=pitch, colours=ridge)
            z += run * 0.5
        else:
            half = (y1 - y0) / 2 + over
            top = H.hip_gable_roof(m, x0 - over, x1 + over, y0 - over, y1 + over, z, half * 0.62, min(half * 0.55, (x1 - x0) * 0.2), roof, lift=lift, crown=0.5, tail=0.8, ridge_height=0.55, pitch=pitch, colours=ridge)
            if figures:
                H.figures(m, top, figures)
            z += half * 0.62
    return z


def stone_front(m: H.Placed, w: float, porch: float, eave: float, bays: int = 3, colour=tone("#6f7274")) -> None:
    """Carved dark stone on the front wall of an H.hall, around its doors, instead of the red boards."""
    edge = np.linspace(-w / 2 + 0.4, w / 2 - 0.4, bays + 1)
    doors = []
    for i, x in enumerate((edge[:-1] + edge[1:]) / 2):
        wide, tall = (2.5, 3.0) if abs(i - (bays - 1) / 2) < 0.6 else (1.7, 2.7)
        doors.append(H.opening(x, -0.1, min(edge[1] - edge[0] - 0.9, wide) + 0.24, min(eave - 0.85, tall) + 0.24))
    H.panel(m, box(-w / 2 + 0.32, 1.0, w / 2 - 0.32, eave).difference(unary_union(doors)), porch - 0.012, "stone", colour, depth=0.03, solid=False)
    for x in edge[1:-1]:
        for z, high in ((1.0, 0.1), (2.75, 0.1), (3.35, 0.1)):
            H.blocks(m, [(x - 0.62, x + 0.62, porch - 0.05, porch, z, z + high)], "stone", tuple(1.5 * c for c in colour), bottom=True, solid=False)


def railing_stone(m: Mesh, path, height: float = 0.95, colour=WHITE, step: float = 2.2, panel=None) -> None:
    """A stone rail with solid panels and square posts with knobs."""
    p = np.asarray(path, float)
    for a, b in zip(p[:-1], p[1:]):
        n = max(1, round(np.linalg.norm(b - a) / step))
        q = a + (b - a) * np.linspace(0, 1, n + 1)[:, None]
        bars(m, a[None] + [0, 0, height - 0.06], b[None] + [0, 0, height - 0.06], 0.16, 0.13, "stone", colour)
        bars(m, a[None] + [0, 0, height * 0.42], b[None] + [0, 0, height * 0.42], 0.08, height * 0.62, "stone", panel or colour)
        H.blocks(m, np.c_[q[:, 0] - 0.1, q[:, 0] + 0.1, q[:, 1] - 0.1, q[:, 1] + 0.1, q[:, 2], q[:, 2] + height + 0.12], "stone", colour)
        for k in q:
            ball(m, (k[0], k[1], k[2] + height + 0.2), (0.11, 0.11, 0.12), "stone", colour, segments=6, solid=False)
