"""Parts that the landmarks in the southern hills of Hsinchu County share: houses of old streets, footbridges on cables, low tiled houses, figures.

Buildings are drawn in the axes of _hsinchu_parts.Placed: x to the right as seen from the front, y into the building, z up.
"""

from __future__ import annotations

import numpy as np
import shapely
from shapely.geometry import LineString, Polygon, box
from shapely.ops import unary_union

from ..mesh import Mesh
from . import _hsinchu_parts as H
from ._hsinchu_parts import tone
from .nthu.kit import paint, tube

SURVEY = {"source": "三維建物模型 (I3S)：老街店屋的外框與高度", "license": "free public web service", "credit": "內政部國土測繪中心", "url": "https://3dmaps.nlsc.gov.tw/"}
BRICK, STONE, WHITE, TIMBER, TILE = tone("#b4866c"), tone("#9a9280"), tone("#e4e2da"), tone("#4a3426"), tone("#55524e")
STEEL, PALE, IRON = tone("#a9adab"), tone("#cfcabd"), tone("#5b5e5e")
GLASS = (0.035, 0.05, 0.058)


def rail(m: Mesh, points, radius: float, colour, sides: int = 5, surface: str = "painted_metal", solid: bool = False) -> None:
    tube(m, points, radius, surface, colour, sides, solid=solid)


def letters(m: Mesh, words: str, x: float, y: float, z: float, size: float, colour, font: str = "hei", vertical: bool = False, width: float | None = None, heading: float = 180.0) -> None:
    """Painted words on the front of a building."""
    paint(m, words, (x, y, z), heading, size, colour, font, vertical=vertical, width=width)


def find(features: list[dict], name: str, near, reach: float, kinds=("building",), shape: str = "area") -> dict | None:
    """The feature with this name whose middle is closest to a point, or None."""
    found = [(float(np.hypot(*(np.mean(np.asarray(f["points"], float)[:, :2], 0) - near))), i) for i, f in enumerate(features) if f["tags"].get("name") == name and f["shape"] == shape and f["kind"] in kinds]
    return features[min(found)[1]] if found and min(found)[0] < reach else None


def ring(frame, places) -> np.ndarray:
    """An outline copied from the map, [(lat, lon), ...], in local metres."""
    p = np.asarray(places, float)
    return np.c_[frame.to_local(p[:, 0], p[:, 1])]


def area(plot: H.Plot, x0: float, x1: float, y0: float, y1: float) -> np.ndarray:
    """The corners of a rectangle in the axes of a plot, in local metres."""
    return plot.placed(Mesh(), 0.0).world([(x0, y0, 0), (x1, y0, 0), (x1, y1, 0), (x0, y1, 0)])[:, :2]


def floor(ground, plot: H.Plot, deep: float = 0.0) -> tuple[float, float]:
    """Height of the ground in front of a plot, and the lowest ground below it."""
    flat = plot.placed(Mesh(), 0.0)
    x = np.linspace(-plot.width / 2, plot.width / 2, 9)
    front = flat.world(np.c_[x, np.full(9, -0.6), np.zeros(9)])
    whole = np.concatenate([flat.world(np.c_[x, np.full(9, y), np.zeros(9)]) for y in np.linspace(0, deep or plot.depth, 6)])
    return float(np.median(ground(front[:, 0], front[:, 1]))), float(np.min(ground(whole[:, 0], whole[:, 1])))


# --- low houses with tiled roofs --------------------------------------------------------------------------------

def gable(m: Mesh, x0: float, x1: float, y0: float, y1: float, z: float, rise: float, colour=TILE, wall=("plaster", WHITE), over: float = 0.5, end: float = 0.25, along_x: bool = True,
          ridge=tone("#b9b2a2"), edge=tone("#6d6257"), surface: str = "roof_tiles", closed: bool = True, thick: float = 0.12) -> None:
    """A plain roof of two slopes over the rectangle of the walls, and the gables below it. z is the top of the walls."""
    if not along_x:
        turned = H.Placed(m, (x0 + x1) / 2, (y0 + y1) / 2, 0.0, 270.0)
        w, d = (y1 - y0) / 2, (x1 - x0) / 2
        gable(turned, -w, w, -d, d, z, rise, colour, wall, over, end, True, ridge, edge, surface, closed, thick)
        return
    middle, half = (y0 + y1) / 2, (y1 - y0) / 2
    slope = rise / half
    low = z - over * slope
    a, b = x0 - end, x1 + end
    run = float(np.hypot(half + over, rise + over * slope))
    top = z + rise
    for s in (-1, 1):
        y = middle + s * (half + over)
        p = [(a, y, low), (b, y, low), (b, middle, top), (a, middle, top)]
        uv = [[0, 0], [b - a, 0], [b - a, run], [0, run]]
        under = [(px, py, pz - thick) for px, py, pz in p]
        m.add(p, [[0, 1, 2], [0, 2, 3]] if s < 0 else [[0, 2, 1], [0, 3, 2]], surface, colour, uv=uv)
        m.add(under, [[0, 2, 1], [0, 3, 2]] if s < 0 else [[0, 1, 2], [0, 2, 3]], "wood", edge)
        m.add([p[0], p[1], under[1], under[0]], [[0, 2, 1], [0, 3, 2]] if s < 0 else [[0, 1, 2], [0, 2, 3]], "wood", edge)
        for q, flip in ((0, False), (1, True)):
            faces = np.array([[0, 1, 2], [0, 2, 3]])
            side = [p[q], p[3 - q], under[3 - q], under[q]]
            m.add(side, faces if flip == (s > 0) else faces[:, ::-1], "wood", edge)
    if ridge is not None:
        H.blocks(m, [(a, b, middle - 0.13, middle + 0.13, top - 0.1, top + 0.16)], "plaster", ridge, bottom=True)
    if closed and wall:
        for x, faces in ((x0, [[0, 2, 1]]), (x1, [[0, 1, 2]])):
            m.add([(x, y0, z), (x, y1, z), (x, middle, top - 0.02)], faces, *wall)


def horseback(m: Mesh, x0: float, x1: float, y0: float, y1: float, z: float, rise: float, colour=TILE, wall=("brick", BRICK), over: float = 0.35, along_x: bool = True, band=H.RIDGE_BLUE, rim=PALE) -> None:
    """The roof of an old Hakka or southern Fujianese house: tiles between raised gable edges whose top is round like a horse's back."""
    if not along_x:
        turned = H.Placed(m, (x0 + x1) / 2, (y0 + y1) / 2, 0.0, 270.0)
        w, d = (y1 - y0) / 2, (x1 - x0) / 2
        horseback(turned, -w, w, -d, d, z, rise, colour, wall, over, True, band, rim)
        return
    gable(m, x0, x1, y0, y1, z, rise, colour, None, over, 0.0, ridge=rim, edge=tone("#3a2f2a"))
    middle, half = (y0 + y1) / 2, (y1 - y0) / 2
    t = np.linspace(-1, 1, 25)
    line = z + rise * (1 - np.abs(t)) + 0.24 + 0.30 * np.exp(-((t / 0.17) ** 2)) - 0.10 * np.sin(np.pi * np.abs(t)) + 0.16 * np.clip(np.abs(t) - 0.86, 0, 1) / 0.14
    y = middle + t * (half + over * 0.5)
    for x, turn in ((x0, 90.0), (x1, 270.0)):
        at = m.side(x, middle, turn)
        s = y - middle if turn == 270.0 else -(y - middle)
        order = np.argsort(s)
        s, high = s[order], line[order]
        H.panel(at, Polygon([(-half, z - 0.02), (half, z - 0.02), *np.c_[s, high][::-1][1:-1]]).buffer(0), 0.0, *wall, depth=0.2, back=True)
        H.panel(at, Polygon([*np.c_[s, high - 0.16], *np.c_[s, high + 0.02][::-1]]).buffer(0), -0.10, "plaster", rim, depth=0.42, back=True)
        H.panel(at, Polygon([*np.c_[s, high - 0.46], *np.c_[s, high - 0.18][::-1]]).buffer(0), -0.02, "plaster", band, depth=0.02, solid=False)


def lattice(m: Mesh, x: float, z: float, w: float, h: float, y: float = 0.0, bars: int = 7, colour=tone("#7d93c4"), frame=tone("#2f2c2b")) -> None:
    """A window of upright wooden bars in a dark frame, set on a wall that looks to the front."""
    H.block(m, x - w / 2, x + w / 2, y - 0.03, y + 0.02, z, z + h, "wood", (0.02, 0.02, 0.022), bottom=True, solid=False)
    H.blocks(m, [(x - w / 2 - 0.09, x - w / 2, y - 0.08, y, z - 0.09, z + h + 0.09), (x + w / 2, x + w / 2 + 0.09, y - 0.08, y, z - 0.09, z + h + 0.09), (x - w / 2, x + w / 2, y - 0.08, y, z - 0.09, z), (x - w / 2, x + w / 2, y - 0.08, y, z + h, z + h + 0.09)], "wood", frame, bottom=True, solid=False)
    step = w / bars
    H.blocks(m, [(x - w / 2 + (i + 0.28) * step, x - w / 2 + (i + 0.72) * step, y - 0.07, y - 0.03, z, z + h) for i in range(bars)], "wood", colour, solid=False)


def timber_wall(m: Mesh, x0: float, x1: float, z0: float, z1: float, holes, colour, y: float = 0.0, base=None, frame=tone("#7a5a42"), bars=(3, 4), step: float = 0.24, reveal: float = 0.08, surface: str = "wood") -> None:
    """A wall of overlapping boards. base = (height, surface, colour) is the plinth below them."""
    H.wall(m, (x0, z0, x1, z1), holes, surface, colour, y=y, reveal=reveal, bars=bars, frame=frame)
    z = np.arange(z0 + step, z1 - 0.05, step)
    solid = unary_union(list(holes)) if holes else None
    rows = []
    for k in z:
        line = LineString([(x0, k), (x1, k)])
        line = line.difference(solid.buffer(0.05)) if solid is not None else line
        rows += [(p.coords[0][0], p.coords[-1][0], y - 0.025, y, k - 0.03, k) for p in getattr(line, "geoms", [line]) if p.length > 0.1]
    H.blocks(m, rows, surface, tuple(0.78 * c for c in colour), bottom=True, solid=False)
    if base:
        tall, kind, shade = base
        strip = LineString([(x0, z0), (x1, z0)])
        doors = unary_union([h for h in holes if h.bounds[1] < z0 + tall]) if holes else None
        strip = strip.difference(doors) if doors is not None and not doors.is_empty else strip
        H.blocks(m, [(p.coords[0][0], p.coords[-1][0], y - 0.05, y, z0, z0 + tall) for p in getattr(strip, "geoms", [strip]) if p.length > 0.05], kind, shade)


def room(m: Mesh, x0: float, x1: float, y0: float, y1: float, z0: float, z1: float, surface: str, colour, holes: dict | None = None, **look) -> None:
    """Four walls. holes = {"front": [...], "right": [...], ...}; places along a wall count from its middle, as seen from outside."""
    x, y = (x0 + x1) / 2, (y0 + y1) / 2
    for name, (a, b, turn, wide) in {"front": (x, y0, 0.0, x1 - x0), "right": (x1, y, 270.0, y1 - y0), "back": (x, y1, 180.0, x1 - x0), "left": (x0, y, 90.0, y1 - y0)}.items():
        H.wall(m.side(a, b, turn), (-wide / 2, z0, wide / 2, z1), (holes or {}).get(name, []), surface, colour, **look)


def canopy(m: Mesh, x0: float, x1: float, y0: float, y1: float, z: float, colour, posts=tone("#6f7f78"), step: float = 5.5, rows: int = 1, rise: float = 0.35, low: float = 0.0) -> None:
    """A roof of sheet metal on steel posts, as over a railway platform. z is the height of its edge."""
    n = max(1, round((x1 - x0 - 1.5) / step))
    y = [(y0 + y1) / 2] if rows == 1 else np.linspace(y0 + 0.5, y1 - 0.5, rows)
    for a in np.linspace(x0 + 0.75, x1 - 0.75, n + 1):
        H.blocks(m, [(a - 0.09, a + 0.09, b - 0.09, b + 0.09, low, z + rise * 0.6) for b in y], "painted_metal", posts)
        H.blocks(m, [(a - 0.06, a + 0.06, y0 + 0.1, y1 - 0.1, z - 0.02, z + 0.12)], "painted_metal", posts, bottom=True, solid=False)
    gable(m, x0, x1, y0 + 0.3, y1 - 0.3, z + 0.12, rise, colour, None, 0.3, 0.0, ridge=None, edge=tone("#8f9694"), surface="roof_metal", thick=0.06)


def platforms(features, plot: H.Plot, reach: float = 60.0, least: float = 100.0) -> list[Polygon]:
    """The platforms of the map near a station, kept clear of the trains; the nearest one first."""
    middle = H.spot(plot.x, plot.y)
    tracks = unary_union([LineString(np.asarray(f["points"], float)[:, :2]) for f in features if f["kind"] == "railway" and f["type"] == "rail" and f["shape"] == "line" and len(f["points"]) > 1])
    shapes = [Polygon(np.asarray(f["points"], float)[:, :2]).buffer(0) for f in features if f["kind"] == "railway" and f["type"] == "platform" and f["shape"] == "area" and len(f["points"]) > 3]
    return sorted((p for s in shapes if s.distance(middle) < reach for p in H.parts(s.difference(tracks.buffer(1.65))) if p.area > least), key=lambda p: p.distance(middle))


def platform(mesh: Mesh, shape: Polygon, z: float, facing: float, name: str, latin: str, boards=(-24.0, 24.0), lamp: float = 22.0, bench: float = 26.0) -> None:
    """A railway platform: white edge, yellow line, boards with the name of the station, lamps and benches."""
    white, blue = tone("#f2f1ec", 0.95), tone("#22418f", 0.85)
    H.slab(mesh, shape, z - 1.6, z, "concrete", tone("#9c998f"))
    H.flat(mesh, shape.difference(shape.buffer(-0.3)), z + 0.012, "stone", tone("#d8d6cc"))
    inner = shape.buffer(-0.75)
    H.flat(mesh, inner.difference(inner.buffer(-0.28)), z + 0.012, "stone", tone("#d2ab38"))
    axis = H.plot(shape, facing)
    at = axis.placed(mesh, z)
    middle = axis.depth / 2
    for y in (middle + b for b in boards):
        H.blocks(at, [(x - 0.04, x + 0.04, y - 0.04, y + 0.04, 0.0, 2.1) for x in (-0.9, 0.9)], "painted_metal", tone("#3b4a6b"))
        for turn in (0.0, 180.0):  # the name can be read from both sides
            board = H.Placed(at, 0.0, y, 0.0, turn)
            H.block(board, -1.05, 1.05, -0.04, 0.0, 1.15, 2.05, "painted_metal", white, bottom=True, solid=False)
            letters(board, name, 0.0, -0.045, 1.55, 0.36, blue, width=1.1)
            letters(board, latin, 0.0, -0.045, 1.26, 0.17, blue)
    for y in np.arange(12, axis.depth - 8, lamp):
        H.street_lamp(at, 0.0, float(y), 0.0, 3.6, tone("#54605c"))
    for y in np.arange(20, axis.depth - 10, bench):
        H.block(at, -0.9, 0.9, y - 0.2, y + 0.2, 0.42, 0.48, "wood", tone("#7a5a3e"), bottom=True)
        H.blocks(at, [(x - 0.05, x + 0.05, y - 0.18, y + 0.18, 0.0, 0.42) for x in (-0.7, 0.7)], "painted_metal", IRON)


# --- houses of an old street ------------------------------------------------------------------------------------

FRONTS = [("plaster", tone(c)) for c in ("#cbbfae", "#d8d2c5", "#b7a48f", "#c8b3a3", "#b9bfb8", "#a69c8e", "#d3c5a8", "#c2b9b2")] + [("brick", tone("#a98272")), ("brick", tone("#b5937c")), ("concrete", tone("#a39e94"))]
AWNINGS = [tone(c, 0.8) for c in ("#2f7a58", "#b23a34", "#3c5f9a", "#7a2f38", "#35586b", "#c08a3a", "#4b4e52", "#2f7a58")]
BOARDS = [(tone("#c9372c", 0.85), tone("#f3e6c2", 1.0)), (tone("#e5b93c", 0.8), tone("#a8231e", 0.9)), (tone("#efe9da", 0.85), tone("#23201e")), (tone("#2c4f96", 0.8), tone("#f5f2e8", 1.0)), (tone("#2d6b46", 0.8), tone("#f5ecd0", 1.0)), (tone("#5a3a24"), tone("#ecd9a6", 1.0))]
GOODS = [tone(c) for c in ("#c58a45", "#7d3a2c", "#6b7a45", "#d9c492", "#a8623a", "#e6dcc6", "#5a4436", "#b0503c", "#c9a85a", "#8a8f6a")]
CLOTHS = [tone(c, 0.8) for c in ("#c23a2e", "#e2c13f", "#d6d2c6", "#3f7f9a", "#8a5a3a", "#9fa3a2")]


class Pick:
    """Repeatable choices for one house."""

    def __init__(self, seed: int):
        self.random = np.random.default_rng(seed)

    def of(self, rows):
        return rows[int(self.random.integers(len(rows)))]

    def __call__(self, low: float, high: float) -> float:
        return float(self.random.uniform(low, high))


def awning(m: Mesh, x0: float, x1: float, z: float, out: float, colour, drop: float = 0.65, stripes=None, posts: bool = True, base: float = 0.0) -> None:
    """A cloth roof on a thin frame over a shop front, with a scalloped edge."""
    n = max(4, int((x1 - x0) / 0.42))
    x = np.linspace(x0, x1, n + 1)
    for i in range(n):
        shade = stripes if stripes is not None and i % 2 else colour
        p = [(x[i], -out, z - drop), (x[i + 1], -out, z - drop), (x[i + 1], 0.0, z), (x[i], 0.0, z)]
        m.quad(*p, "painted_metal", shade, solid=False)
        m.quad(*[(a, b, c - 0.02) for a, b, c in p[::-1]], "painted_metal", tuple(0.7 * c for c in shade), solid=False)
        t = np.linspace(0, np.pi, 5)
        c = (x[i] + x[i + 1]) / 2
        w = (x[i + 1] - x[i]) / 2
        flap = [(c - w, -out, z - drop), *[(c - w * np.cos(a), -out, z - drop - 0.16 - 0.09 * np.sin(a)) for a in t], (c + w, -out, z - drop)]
        fan = np.array([[0, k, k + 1] for k in range(1, len(flap) - 1)])
        m.add(flap, np.concatenate([fan, fan[:, ::-1]]), "painted_metal", tuple(0.85 * v for v in shade), solid=False)
    if posts:
        H.blocks(m, [(a - 0.02, a + 0.02, -out + 0.02, -out + 0.06, base - 0.3, z - drop) for a in (x0 + 0.05, x1 - 0.05)], "painted_metal", STEEL)
    H.blocks(m, [(x0, x1, -out + 0.02, -out + 0.06, z - drop - 0.06, z - drop - 0.02)], "painted_metal", STEEL, bottom=True, solid=False)


def stall(m: Mesh, x0: float, x1: float, y0: float, y1: float, pick: Pick, low: float = 0.0, step: float = 0.32) -> None:
    """A table with a cloth in front, full of small goods in rows. step is the size of a tray."""
    H.block(m, x0, x1, y0, y1, low - 0.3, 0.78, "painted_metal", pick.of(CLOTHS))
    H.block(m, x0 - 0.03, x1 + 0.03, y0 - 0.03, y1 + 0.03, 0.78, 0.83, "wood", tone("#8a7358"), bottom=True)
    rows = {}
    wide = step - 0.03
    for x in np.arange(x0 + 0.03, x1 - wide * 0.7, step):
        for y in np.arange(y0 + 0.03, y1 - wide * 0.7, step):
            tall = pick(0.05, 0.17) * step / 0.32
            rows.setdefault(pick.of(GOODS), []).append([(x + a, y + b, 0.86 + c) for c, i in ((0.0, 0.02), (tall, 0.09)) for a, b in ((i, i), (wide - i, i), (wide - i, wide - i), (i, wide - i))])
            H.block(m, x, x + wide, y, y + wide, 0.83, 0.87, "painted_metal", STEEL, solid=False)
    for shade, heaps in rows.items():
        m.add(np.concatenate(heaps), (H._BOX[None, :10] + 8 * np.arange(len(heaps))[:, None, None]).reshape(-1, 3), "plaster", shade, solid=False)


class Lit:
    """Draws with lamps shining on the parts after dark: boards of shops, and the letters on them."""

    def __init__(self, m: Mesh) -> None:
        self.m = m

    def add(self, vertices, faces, surface: str, colour, **options) -> None:
        self.m.add(vertices, faces, "floodlit", colour, **options)


def hanging(m: Mesh, words: str, x: float, z: float, size: float, colours, wide: float = 0.62) -> None:
    """An upright sign with light inside that stands out from the wall and reads from both directions of the street."""
    board, ink = colours
    tall = len(words) * size * 1.15 + 0.25
    H.block(m, x - 0.07, x + 0.07, -0.18 - wide, -0.18, z, z + tall, "floodlit", board, bottom=True, solid=False)
    H.blocks(m, [(x - 0.02, x + 0.02, -0.2, 0.05, z + k, z + k + 0.05) for k in (0.2, tall - 0.25)], "painted_metal", IRON, bottom=True, solid=False)
    top = z + tall - 0.12 - size
    for turn, side in ((90.0, -0.08), (270.0, 0.08)):
        at = m.side(x + side, -0.18 - wide / 2, turn)
        letters(Lit(at), words, 0.0, 0.0, top, size, ink, vertical=True)


def shop(m: H.Placed, outline: Polygon, w: float, height: float, foot: float, seed: int, words: str, hang: str = "", plain: bool = False) -> None:
    """A concrete house of two to five storeys with an open shop below: board, awning, tables, windows, balconies, sheds and tanks on the roof.

    outline is given in the axes of m, whose origin is the middle of the front wall on the level of the shop floor.
    """
    pick = Pick(seed)
    surface, wall = pick.of(FRONTS)
    first = min(3.5, height - 0.4)
    deep = 1.5
    inner = box(-w / 2 + 0.24, -1.0, w / 2 - 0.24, deep)
    lower = outline.difference(inner)
    for part in H.parts(lower):
        m.prism(part.exterior.coords, foot, first, surface, wall, holes=[h.coords for h in part.interiors])
    for part in H.parts(outline):
        m.prism(part.exterior.coords, first, height, surface, wall, top="concrete", top_colour=tone("#8f8b82"), bottom=True)
    H.block(m, -w / 2 + 0.2, w / 2 - 0.2, 0.0, deep, foot, 0.0, "concrete", tone("#9b958a"))
    # The shop: a dark room with shelves, lamps and goods on tables
    a, b = -w / 2 + 0.24, w / 2 - 0.24
    H.block(m, a, b, deep - 0.06, deep - 0.01, 0.0, first - 0.02, "wood", (0.045, 0.036, 0.030), solid=False)
    H.blocks(m, [(a, b, deep - 0.42, deep - 0.06, z, z + 0.04) for z in (1.2, 1.65, 2.1)], "wood", tone("#6b5238"), bottom=True, solid=False)
    for z in (1.24, 1.69, 2.14):
        cuts = np.sort(np.r_[a + 0.08, pick.random.uniform(a + 0.4, b - 0.4, 3), b - 0.08])
        for p, q in zip(cuts, cuts[1:]):  # jars and packets of one kind side by side
            tall, wide = pick(0.14, 0.32), pick(0.10, 0.22)
            H.blocks(m, [(v + 0.01, v + wide - 0.01, deep - 0.36, deep - 0.12, z, z + tall) for v in np.arange(p, q - wide, wide)], "plaster", pick.of(GOODS), solid=False)
    if w > 3.2:
        side = 1 if pick(0, 1) < 0.5 else -1
        edge = sorted((side * (w / 2 - 0.3), side * 0.55))
        stall(m, *edge, -0.75, 0.25, pick, foot)
    lamps = np.linspace(a, b, max(2, int(w / 1.3)) + 1)[1:-1] if w > 2.6 else [0.0]
    for x in lamps:
        m.lathe((x, 0.35, 2.42), [(0.0, 0.0), (0.09, 0.04), (0.10, 0.12), (0.03, 0.2)], "lamp", tone("#ffd79a", 0.9), segments=6, solid=False)
    board, ink = pick.of(BOARDS)
    lit = seed % 5 < 3
    if not plain:
        awning(m, -w / 2 + 0.05, w / 2 - 0.05, 3.15, pick(1.5, 2.1), pick.of(AWNINGS), stripes=tone("#d9d5c8") if pick(0, 1) < 0.3 else None, base=foot)
    H.block(m, -w / 2 + 0.12, w / 2 - 0.12, -0.12, 0.0, 3.2, 4.05 if height > 4.3 else min(height, 4.0), "floodlit" if lit else "painted_metal", board, bottom=True, solid=False)
    if height > 4.3:
        size = min(0.58, (w - 0.8) / max(len(words), 1) / 1.05)
        letters(Lit(m) if lit else m, words, 0.0, -0.13, 3.62 - size * 0.45, size, ink, width=min(w - 0.7, size * 1.35 * len(words)) if len(words) > 1 else None)
    if hang and height > 6.0:
        hanging(m, hang, (w / 2 - 0.3) * (1 if seed % 2 else -1), 4.3, 0.46, pick.of(BOARDS))
    # Upper floors
    count = max(0, round((height - first) / 3.2))
    storey = (height - first) / max(count, 1)
    kind = pick.of(("window", "window", "balcony", "cage", "pair"))
    frame = pick.of((tone("#d5d4cc"), tone("#8f8f8a"), tone("#4d4f50")))
    for k in range(count):
        z = first + k * storey
        self_kind = "window" if kind == "balcony" and w < 3 else kind
        wide = [(0.0, w - 1.1)] if self_kind != "pair" or w < 3.6 else [(-w / 4, w / 2 - 0.7), (w / 4, w / 2 - 0.7)]
        sill, tall = (0.15, 2.25) if self_kind == "balcony" else (0.95, 1.45)
        for x, size in wide:
            size = max(size, 0.7)
            H.block(m, x - size / 2, x + size / 2, -0.03, 0.02, z + sill, z + sill + tall, "glass", GLASS, bottom=True, solid=False)
            bars = max(2, round(size / 0.85))
            H.blocks(m, [(x - size / 2 + size * i / bars - 0.03, x - size / 2 + size * i / bars + 0.03, -0.07, -0.02, z + sill, z + sill + tall) for i in range(bars + 1)]
                     + [(x - size / 2, x + size / 2, -0.07, -0.02, z + sill + h - 0.03, z + sill + h + 0.03) for h in (0, tall * 0.7, tall)], "painted_metal", frame, bottom=True, solid=False)
            if self_kind == "cage":
                n = max(3, round(size / 0.16))
                H.blocks(m, [(x - size / 2 + size * i / n - 0.008, x - size / 2 + size * i / n + 0.008, -0.5, -0.484, z + sill - 0.1, z + sill + tall) for i in range(n + 1)]
                         + [(x - size / 2 - 0.02, x + size / 2 + 0.02, -0.51, -0.02, z + sill + h, z + sill + h + 0.03) for h in (-0.1, tall)]
                         + [(x - size / 2, x + size / 2, -0.505, -0.48, z + sill + h, z + sill + h + 0.025) for h in (0.4, 0.8, 1.15)], "painted_metal", STEEL, bottom=True, solid=False)
            else:
                H.blocks(m, [(x - size / 2 - 0.1, x + size / 2 + 0.1, -0.38, 0.0, z + sill + tall + 0.06, z + sill + tall + 0.14)], "concrete", tone("#a8a398"), bottom=True, solid=False)
        if self_kind == "balcony":
            H.blocks(m, [(-w / 2, w / 2, -0.95, 0.0, z - 0.14, z), (-w / 2, w / 2, -0.95, -0.85, z, z + 0.95), (-w / 2, -w / 2 + 0.1, -0.85, 0.0, z, z + 0.95), (w / 2 - 0.1, w / 2, -0.85, 0.0, z, z + 0.95)], surface, tuple(0.92 * c for c in wall), bottom=True)
        elif pick(0, 1) < 0.5:
            x = pick(-w / 2 + 0.5, w / 2 - 0.5)
            H.block(m, x - 0.38, x + 0.38, -0.36, -0.03, z + 0.2, z + 0.75, "painted_metal", tone("#cfcfc8"), bottom=True, solid=False)
    if height > 6:  # the roof: a parapet, often a shed of sheet metal, a water tank of steel
        H.blocks(m, [(-w / 2, w / 2, 0.0, 0.14, height, height + 0.8)], surface, wall)
        far = float(np.clip(outline.bounds[3], 5.0, 14.0))
        if pick(0, 1) < 0.55:
            y0, y1 = pick(0.6, 2.5), far - 0.8
            shade = pick.of([tone(c) for c in ("#5f8a86", "#6f8f6a", "#9aa3a5", "#8a4a40", "#587a94")])
            H.block(m, -w / 2 + 0.05, w / 2 - 0.05, y0, y1, height, height + 2.2, "painted_metal", shade)
            gable(m, -w / 2 + 0.05, w / 2 - 0.05, y0, y1, height + 2.2, 0.6, shade, ("painted_metal", shade), 0.25, 0.1, ridge=None, surface="roof_metal")
        else:
            x = pick(-w / 5, w / 5)
            m.lathe((x, far * 0.6, height), [(0.5, 0.0), (0.5, 0.5), (0.62, 0.55), (0.62, 1.75), (0.4, 1.95), (0.1, 2.0), (0.0, 2.0)], "painted_metal", tone("#c4c8c8"), segments=10)


def old_shop(m: H.Placed, outline: Polygon, w: float, height: float, foot: float, seed: int, words: str, lanterns: bool = True) -> None:
    """An old house of one storey: brick piers, a wooden front that is open by day, a tiled roof with its ridge along the street."""
    pick = Pick(seed)
    deep = float(np.clip(outline.bounds[3], 4.0, 9.0))
    eave = float(np.clip(height - 0.7, 2.75, 3.3))
    shell = outline.intersection(box(-w, -1, w, deep))
    back = outline.difference(box(-w, -1, w, deep))
    a, b = -w / 2 + 0.38, w / 2 - 0.38
    for part in H.parts(shell.difference(box(a, -1, b, 1.7))):
        m.prism(part.exterior.coords, foot, eave, "brick", BRICK)
    for part in H.parts(back):
        m.prism(part.exterior.coords, foot, eave - 0.3, "brick", tone("#8f6a58"), top="roof_metal", top_colour=tone("#7d7f7c"))
    H.block(m, a, b, 0.0, 1.7, foot, 0.0, "concrete", tone("#8f8a80"))
    H.block(m, a, b, 1.62, 1.68, 0.0, eave, "wood", (0.045, 0.034, 0.027), solid=False)
    n = max(2, round((b - a) / 1.0))
    x = np.linspace(a, b, n + 1)
    H.blocks(m, [(v - 0.05, v + 0.05, 1.45, 1.6, 0.0, eave - 0.3) for v in x] + [(a, b, 1.45, 1.6, z, z + 0.07) for z in (0.75, 2.05, eave - 0.4)], "wood", TIMBER, bottom=True, solid=False)
    H.block(m, a, b, 1.5, 1.56, 0.0, 0.75, "wood", tone("#6b4a34"), solid=False)
    H.blocks(m, [(-w / 2, w / 2, 0.0, 0.22, eave - 0.24, eave)], "wood", TIMBER, bottom=True)
    H.blocks(m, [(v, v + 0.07, -0.6, 0.05, eave - 0.13, eave - 0.04) for v in np.arange(-w / 2 + 0.1, w / 2, 0.55)], "wood", TIMBER, bottom=True, solid=False)
    left, right = max(outline.bounds[0], -w / 2 - 0.4), min(outline.bounds[2], w / 2 + 0.4)
    gable(m, left, right, 0.0, deep, eave, deep * 0.22, pick.of((TILE, tone("#6d5a50"), tone("#8a5a46"))), ("brick", BRICK), 0.75, 0.12)
    if w > 3:
        side = 1 if pick(0, 1) < 0.5 else -1
        stall(m, *sorted((side * (w / 2 - 0.45), side * 0.6)), 0.1, 0.95, pick, foot)
    board, ink = pick.of(BOARDS[2:3] + BOARDS[5:])
    size = min(0.5, (w - 1.2) / max(len(words), 1) / 1.1)
    H.block(m, -w / 2 + 0.5, w / 2 - 0.5, -0.1, -0.02, eave - 0.24 - size * 1.3, eave - 0.24, "wood", board, bottom=True, solid=False)
    letters(m, words, 0.0, -0.11, eave - 0.24 - size * 1.12, size, ink, "kai", width=min(w - 1.2, size * 1.6 * len(words)) if len(words) > 1 else None)
    if lanterns:
        for v in np.arange(-w / 2 + 0.5, w / 2 - 0.3, 0.9):
            H.lantern(m, float(v), -0.55, eave - 0.18, 0.17)


def street_house(mesh: Mesh, ground, outline: np.ndarray, height: float, seed: int, words: str, hang: str = "") -> None:
    """A house of the survey. The first two corners of its outline are the ends of the front."""
    a, b = outline[0], outline[1]
    shape = Polygon(outline).buffer(0)
    shape = max(shape.geoms, key=lambda g: g.area) if shape.geom_type == "MultiPolygon" else shape
    w = float(np.hypot(*(b - a)))
    out = np.array([b[1] - a[1], a[0] - b[0]]) / w
    if shape.contains(H.spot(*((a + b) / 2 + out * 0.3))):
        out = -out
    front = a + (b - a) * np.linspace(0.1, 0.9, 5)[:, None] + out * 0.5
    z = float(np.median(ground(front[:, 0], front[:, 1]))) + 0.06
    edge = np.asarray(shape.exterior.coords)[:, :2]
    foot = float(np.min(ground(edge[:, 0], edge[:, 1]))) - z - 0.7
    m = H.Placed(mesh, *((a + b) / 2), z, float(np.degrees(np.arctan2(*out))))
    local = Polygon(m.local(edge[:, 0], edge[:, 1])).buffer(0)
    local = local.intersection(box(-99, 0, 99, 99)) if local.bounds[1] < -0.05 else local
    local = max(local.geoms, key=lambda g: g.area) if local.geom_type == "MultiPolygon" else local
    if height < 4.6:
        old_shop(m, local, w, height, foot, seed, words)
    else:
        shop(m, local, w, height, foot, seed, words, hang)


def _drape(mesh: Mesh, ground, shape, x, y, cell: float, lift: float, surface: str, colour) -> None:
    """Lay the cells of a grid that lie in a shape on the ground: whole cells in one go, those at the edge cut to the shape."""
    on = lambda a, b: np.asarray(ground(a, b), float) + lift
    shapely.prepare(shape)
    cells = shapely.box(x, y, x + cell, y + cell)
    whole = shapely.contains(shape, cells)
    if whole.any():
        a, b = x[whole], y[whole]
        v = np.stack([np.stack([p, q, on(p, q)], 1) for p, q in ((a, b), (a + cell, b), (a + cell, b + cell), (a, b + cell))], 1).reshape(-1, 3)
        k = 4 * np.arange(len(a))[:, None]
        mesh.add(v, np.concatenate([k + (0, 1, 2), k + (0, 2, 3)]), surface, colour)
    for c in cells[shapely.intersects(shape, cells) & ~whole]:
        H.flat(mesh, shape.intersection(c), on, surface, colour)


def _cells(shape, cell: float) -> tuple[np.ndarray, np.ndarray]:
    x0, y0, x1, y1 = shape.bounds
    return tuple(v.ravel() for v in np.meshgrid(np.arange(np.floor(x0 / cell), np.ceil(x1 / cell)) * cell, np.arange(np.floor(y0 / cell), np.ceil(y1 / cell)) * cell))


def paving(mesh: Mesh, ground, shape, surface: str = "asphalt", colour=tone("#75736e"), lift: float = 0.045, cell: float = 2.0) -> None:
    """A thin cover that follows the ground: the street between the fronts, a lawn, the slabs of a yard."""
    if not shape.is_empty:
        _drape(mesh, ground, shape, *_cells(shape, cell), cell, lift, surface, colour)


def facing(mesh: Mesh, ground, shape, low: float, high: float, colour, cell: float = 4.0, lift: float = 0.12, surface: str = "rock") -> None:
    """Stones on the slope of a dam or a bank: the cells of an area whose ground lies between two heights."""
    x, y = _cells(shape, cell)
    middle = np.asarray(ground(x + cell / 2, y + cell / 2), float)
    keep = (middle >= low) & (middle < high)
    _drape(mesh, ground, shape, x[keep], y[keep], cell, lift, surface, colour)


def crest_walls(mesh: Mesh, ground, line, half: float, colour, tall: float = 0.85, step: float = 6.0) -> None:
    """Low walls with a coping along both sides of the road on a dam. line is the middle of the road."""
    for side in (-half, half):
        edge = np.asarray(line.offset_curve(side).segmentize(step).coords)[:, :2]
        for a, b in zip(edge, edge[1:]):
            at, length = H.between(mesh, a, b)
            if length < 0.2:
                continue
            s = np.array([0.0, length])
            z = np.asarray(ground(np.array([a[0], b[0]]), np.array([a[1], b[1]])), float)
            H.band(at, s, z, -0.16, 0.16, -0.9, tall, "concrete", colour)
            H.band(at, s, z, -0.22, 0.22, tall, tall + 0.09, "concrete", tuple(1.15 * c for c in colour))


def lanes(features, names, area, half: float) -> Polygon:
    """The land of streets with these names inside an area."""
    lines = [LineString(np.asarray(f["points"], float)[:, :2]) for f in features if f["kind"] == "highway" and f["shape"] == "line" and f["tags"].get("name") in names and len(f["points"]) > 1]
    return unary_union([line.buffer(half, cap_style="flat") for line in lines if line.intersects(area)]).intersection(area) if lines else Polygon()


def umbrella(m: Mesh, x: float, y: float, z: float, radius: float, colour, tall: float = 2.5) -> None:
    H.block(m, x - 0.03, x + 0.03, y - 0.03, y + 0.03, z - 0.1, z + tall, "painted_metal", STEEL)
    t = np.linspace(0, 2 * np.pi, 9)[:-1]
    rim = np.c_[x + radius * np.cos(t), y + radius * np.sin(t), np.full(8, z + tall - 0.45)]
    v = np.concatenate([rim, [[x, y, z + tall]]])
    k = np.arange(8)
    faces = np.c_[k, (k + 1) % 8, np.full(8, 8)]
    m.add(v, np.concatenate([faces, faces[:, ::-1]]), "painted_metal", colour, solid=False)


def boulders(mesh: Mesh, ground, spots, colour, seed: int = 1) -> None:
    """Rounded stones that lie half in the ground. spots = (x, y, size)."""
    random = np.random.default_rng(seed)
    n, k = 8, 5
    t, u = np.meshgrid(np.linspace(0, 2 * np.pi, n, endpoint=False), np.linspace(-np.pi / 2, np.pi / 2, k))
    i = np.arange((k - 1) * n).reshape(k - 1, n)
    j = np.roll(i, -1, 1)
    faces = np.concatenate([np.c_[i.ravel(), j.ravel(), (j + n).ravel()], np.c_[i.ravel(), (j + n).ravel(), (i + n).ravel()]])
    for x, y, size in spots:
        r = size * random.uniform(0.75, 1.1, t.shape)
        turn, flat = random.uniform(0, np.pi), random.uniform(0.6, 0.95)
        p, q = r * np.cos(u) * np.cos(t), flat * r * np.cos(u) * np.sin(t)
        v = np.c_[(x + p * np.cos(turn) - q * np.sin(turn)).ravel(), (y + p * np.sin(turn) + q * np.cos(turn)).ravel(), (float(ground(x, y)) + 0.12 * size + 0.6 * r * np.sin(u)).ravel()]
        shade = random.uniform(0.8, 1.15)
        mesh.add(v, faces, "rock", tuple(c * shade for c in colour))


# --- footbridges that hang on cables ----------------------------------------------------------------------------

def cable_bridge(mesh: Mesh, ground, start, end, half: float = 0.75, towers=(0.0, 1.0), tower: float = 8.0, legs: float = 0.6, tower_colour=WHITE, tower_surface: str = "concrete", deck=("wood", tone("#8a6d50")), rails=tone("#a98a4c"),
                 cable=tone("#6f7472"), name: str = "", rise: float = 0.5, posts: float = 2.0, net: bool = False, guard: bool = True, level=None, bed=None, taper: float = 0.0, sag: float | None = None, pier=None, crossbar: bool = True) -> np.ndarray:
    """A suspension footbridge from start to end. towers gives the shares of its length where gates stand; between two of them the cables hang.

    tower is the height of a gate above the deck, half is half the width of the deck. level gives the height of the deck at both ends,
    bed(x, y) the height on which piers end. pier = (colour, half length) puts the gates on solid blocks that
    reach up to the deck. Without crossbar a gate has only its thick lintel. Returns the deck line as (x, y, z).
    """
    a, b = np.asarray(start, float)[:2], np.asarray(end, float)[:2]
    length = float(np.hypot(*(b - a)))
    z0, z1 = level or (float(ground(*a)) + 0.12, float(ground(*b)) + 0.12)
    at, _ = H.between(mesh, a, b)
    n = max(8, round(length / posts))
    s = np.linspace(0, length, n + 1)
    on = np.array(towers) * length
    between = [(on[i], on[i + 1]) for i in range(len(on) - 1)]
    z = z0 + (z1 - z0) * s / length
    for p, q in between:  # every span bends a little on its own
        inside = (s > p) & (s < q)
        z[inside] += rise * np.sin(np.pi * (s[inside] - p) / (q - p))
    H.band(at, s, z, -half, half, -0.16, 0.0, *deck)
    H.band(at, s, z, -half - 0.02, -half + 0.12, -0.42, -0.12, "painted_metal", rails)
    H.band(at, s, z, half - 0.12, half + 0.02, -0.42, -0.12, "painted_metal", rails)
    for side in (-1, 1):
        y = side * half
        H.blocks(at, [(k - 0.045, k + 0.045, y - 0.045, y + 0.045, h - 0.1, h + 1.12) for k, h in zip(s, z)], "painted_metal", rails, bottom=True)
        for h, thick in ((1.12, 0.07), (0.62, 0.03), (0.14, 0.03)):
            H.band(at, s, z, y - thick, y + thick, h - 0.05, h + 0.02, "painted_metal", rails, solid=h > 1)
        if net:  # crossed wires between the posts
            rows = [((s[i], y, z[i] + low), (s[i + 1], y, z[i + 1] + high)) for i in range(n) for low, high in ((0.15, 0.62), (0.62, 0.15), (0.62, 1.05), (1.05, 0.62))]
            for p, q in rows:
                at.beam(p, q, 0.014, 0.014, "painted_metal", tone("#b9b5a8"), solid=False)
    under = bed or ground
    wide = half + legs / 2 + 0.12
    for k in on:
        spot = at.world([(k, 0, 0)])[0]
        low = float(under(spot[0], spot[1])) - 1.5
        h = float(np.interp(k, s, z))
        if pier:
            shade, long = pier
            p, q = wide + legs / 2 + 0.15, (h - low) * 0.035
            v = [(k + i * (long + c), j * (p + c), u) for u, c in ((low, q), (h - 0.45, 0.0)) for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
            at.add(v, H._BOX, "concrete", shade)
            low = h - 0.5
        for side in (-1, 1):
            y = side * wide
            foot = y + side * taper
            v = [(k - legs * 0.62, foot - legs / 2, low), (k + legs * 0.62, foot - legs / 2, low), (k + legs * 0.62, foot + legs / 2, low), (k - legs * 0.62, foot + legs / 2, low),
                 (k - legs * 0.42, y - legs / 2, h + tower), (k + legs * 0.42, y - legs / 2, h + tower), (k + legs * 0.42, y + legs / 2, h + tower), (k - legs * 0.42, y + legs / 2, h + tower)]
            at.add(v, H._BOX, tower_surface, tower_colour)
        bars = [(k - legs * 0.4, k + legs * 0.4, -wide - legs * 0.55, wide + legs * 0.55, h + tower - (0.7 if crossbar else 1.5), h + tower)]
        if crossbar:
            bars.append((k - legs * 0.32, k + legs * 0.32, -wide, wide, h + min(3.0, tower * 0.5), h + min(3.0, tower * 0.5) + 0.6))
        H.blocks(at, bars, tower_surface, tower_colour, bottom=True)
        H.blocks(at, [(k - legs * 0.4, k + legs * 0.4, -wide, wide, h - 1.1, h - 0.45)], tower_surface, tower_colour, bottom=True)
        if name:
            for turn, step in ((270.0 if k > length / 2 else 90.0, 0.36), ):
                face = at.side(k + (step if turn == 270.0 else -step) * legs, 0.0, turn)
                deep = h + min(3.0, tower * 0.5)
                H.block(face, -min(half, 0.24 * len(name) + 0.1), min(half, 0.24 * len(name) + 0.1), -0.04, 0.0, deep + 0.08, deep + 0.52, "painted_metal", (0.03, 0.035, 0.05), bottom=True, solid=False)
                letters(face, name[::-1], 0.0, -0.05, deep + 0.15, min(0.32, half * 1.7 / len(name)), tone("#e0bf55", 0.9), "kai")
    # Cables: a hanging curve in every span, straight stays behind the outer gates
    for side in (-1, 1):
        y = side * wide
        for p, q in between:
            t = np.linspace(0, 1, max(12, round((q - p) / 3)) + 1)
            top0, top1 = np.interp([p, q], s, z) + tower - 0.35
            lowest = float(np.interp((p + q) / 2, s, z)) + 1.45
            dip = sag if sag is not None else max(0.8, (top0 + top1) / 2 - lowest)
            curve = np.c_[p + (q - p) * t, np.full(len(t), y), top0 + (top1 - top0) * t - 4 * dip * t * (1 - t)]
            rail(at, curve, 0.055, cable)
            for k in s[(s > p + 1.2) & (s < q - 1.2)]:
                h = float(np.interp(k, curve[:, 0], curve[:, 2]))
                deck_z = float(np.interp(k, s, z))
                if h > deck_z + 1.0:
                    at.beam((k, y, h), (k, side * half, deck_z - 0.2), 0.022, 0.022, "painted_metal", cable, solid=False)
        for k, way, far in ((on[0], -1, on[0]), (on[-1], 1, length - on[-1])):
            h = float(np.interp(k, s, z)) + tower - 0.35
            reach = max(far, tower * 1.5)
            tail = at.world([(k + way * reach, y, 0)])[0]
            low = float(ground(tail[0], tail[1]))
            at.beam((k, y, h), (k + way * reach, y, low), 0.09, 0.09, "painted_metal", cable, solid=False)
            H.block(at, k + way * reach - 0.8, k + way * reach + 0.8, y - 0.6, y + 0.6, low - 1.0, low + 0.45, "concrete", H.CONCRETE)
            if far > posts * 2:  # a side span hangs on this stay
                for v in s[(s < k - 1) if way < 0 else (s > k + 1)]:
                    share = abs(v - k) / reach
                    top, deck_z = h + (low - h) * share, float(np.interp(v, s, z))
                    if top > deck_z + 1.2:
                        at.beam((v, y, top), (v, side * half, deck_z - 0.2), 0.022, 0.022, "painted_metal", cable, solid=False)
        if guard:  # wind ropes: flat curves below and beside the deck
            for p, q in between:
                t = np.linspace(0, 1, 17)
                line = np.c_[p + (q - p) * t, side * (half + 0.5 + 0.09 * (q - p) * (1 - 4 * t * (1 - t))), np.interp(p + (q - p) * t, s, z) - 0.6 - 0.035 * (q - p) * (1 - 4 * t * (1 - t))]
                rail(at, line, 0.025, cable, 4)
    return at.world(np.c_[s, np.zeros(len(s)), z])


# --- figures ----------------------------------------------------------------------------------------------------

def ellipsoid(centre, radii, turn: float = 0.0):
    """Distance from the surface of an ellipsoid, roughly. turn rolls it in the plane of the front (x, z), in degrees."""
    c, r, a = np.asarray(centre, float), np.asarray(radii, float), np.radians(turn)

    def field(p):
        q = p - c
        q = np.stack([q[..., 0] * np.cos(a) + q[..., 2] * np.sin(a), q[..., 1], -q[..., 0] * np.sin(a) + q[..., 2] * np.cos(a)], -1)
        k = np.linalg.norm(q / r, axis=-1)
        return (k - 1) * k / np.maximum(np.linalg.norm(q / r**2, axis=-1), 1e-6)

    return field


def limb(a, b, ra: float, rb: float):
    """Distance from a bar whose thickness changes from one end to the other."""
    a, b = np.asarray(a, float), np.asarray(b, float)

    def field(p):
        t = np.clip(((p - a) @ (b - a)) / ((b - a) @ (b - a)), 0, 1)
        return np.linalg.norm(p - a - t[..., None] * (b - a), axis=-1) - (ra + (rb - ra) * t)

    return field


def blend(d, e, soft: float):
    """Two bodies in one, with a rounded joint."""
    h = np.clip(0.5 + 0.5 * (e - d) / soft, 0, 1)
    return e + (d - e) * h - soft * h * (1 - h)


def skin(field, low, high, step: float) -> tuple[np.ndarray, np.ndarray]:
    """The surface where a field is zero, as points and triangles (surface nets)."""
    low = np.asarray(low, float)
    size = np.ceil((np.asarray(high, float) - low) / step).astype(int) + 1
    axes = [low[i] + step * np.arange(size[i]) for i in range(3)]
    grid = np.stack(np.meshgrid(*axes, indexing="ij"), -1)
    f = field(grid)
    inside = f < 0
    corners = [(i, j, k) for i in (0, 1) for j in (0, 1) for k in (0, 1)]
    cut = lambda a, o: a[o[0]:a.shape[0] - 1 + o[0], o[1]:a.shape[1] - 1 + o[1], o[2]:a.shape[2] - 1 + o[2]]
    count = sum(cut(inside, o).astype(int) for o in corners)
    mixed = (count > 0) & (count < 8)
    total, hits = np.zeros((*mixed.shape, 3)), np.zeros(mixed.shape)
    for a in corners:
        for axis in range(3):
            if a[axis]:
                continue
            b = tuple(v + (i == axis) for i, v in enumerate(a))
            fa, fb = cut(f, a), cut(f, b)
            cross = (fa < 0) != (fb < 0)
            t = np.where(cross, fa / np.where(fa == fb, 1, fa - fb), 0)
            spot = np.array(a, float) + t[..., None] * (np.arange(3) == axis)
            total += np.where(cross[..., None], spot, 0)
            hits += cross
    index = np.full(mixed.shape, -1)
    index[mixed] = np.arange(mixed.sum())
    cell = np.argwhere(mixed)
    points = low + step * (cell + (total[mixed] / hits[mixed][:, None]))
    faces = []
    for axis in range(3):
        u, v = (axis + 1) % 3, (axis + 2) % 3
        take = lambda o: tuple(slice(o[i], inside.shape[i] - 1 + o[i]) if i == axis else slice(1, inside.shape[i] - 1) for i in range(3))
        here, there = inside[take((0, 0, 0))], inside[take(tuple(int(i == axis) for i in range(3)))]
        for sign in (True, False):
            at = np.argwhere(here & ~there if sign else ~here & there)
            at[:, u] += 1
            at[:, v] += 1
            eu, ev = np.eye(3, dtype=int)[u], np.eye(3, dtype=int)[v]
            q = [index[tuple((at - du * eu - dv * ev).T)] for du, dv in ((1, 1), (0, 1), (0, 0), (1, 0))]
            q = q if sign else q[::-1]
            faces += [np.c_[q[0], q[1], q[2]], np.c_[q[0], q[2], q[3]]]
    return points, np.concatenate(faces)
