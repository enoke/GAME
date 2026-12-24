"""新豐紅樹林: the red footbridge over 新豐溪, the boardwalk that runs like a tunnel through the mangroves, its look-out of two floors and its shelters."""

from __future__ import annotations

import numpy as np
from shapely.geometry import LineString, MultiPoint, Point, Polygon, box
from shapely.ops import substring, unary_union

from ..mesh import Mesh
from . import _county_north as N
from . import _hsinchu_parts as H
from ._hsinchu_parts import tone

NAME = "新豐紅樹林"
POSITION = (24.907623, 120.971007)
REACH = 240.0
VIEW = ((24.909345, 120.972140), (24.908500, 120.971760))
SOURCES = [
    H.OSM,
    {"source": "新豐紅樹林生態保護區：8.5 公頃，水筆仔與海茄苳混生；紅樹林橋為鋼板梁，2023 年更新欄杆並增設 70 公尺木棧道", "license": "facts only", "credit": "食尚玩家、yam 旅遊（照片只供觀看）", "url": "https://supertaste.tvbs.com.tw/travel/344264"},
]
KEY = "county_xinfeng_mangrove"
BRIDGE = "紅樹林橋"
# Copies of the mapped ways, for the case that the map lacks them: bridge from the wood to the north bank, upper and lower boardwalk
SPAN = [(24.908471, 120.971749), (24.909311, 120.972116)]
UPPER, LOWER, HALF = 4.0, 2.9, 0.95  # levels of the bridge and of the boardwalk above the sea; the ground below them lies at 1 to 2 m
LOOKOUT, SHELTERS = (-36.7, 21.8), [(-15.3, 92.6), (-77.4, 93.4)]
WOOD, POST, RED = tone("#8f857a"), tone("#4a3f38"), tone("#b3202c", 0.85)
replaces = N.marked(KEY)


def amend(features: list[dict]) -> None:
    """Footways on stilts around the wetland, the steps between them, and the bridge."""
    swamp = next((Polygon(f["points"]).buffer(0) for f in features if f["shape"] == "area" and f["tags"].get("name") == "新豐紅樹林生態保護區"), None)
    for f in features:
        if f["kind"] == "highway" and f["shape"] == "line":
            on = swamp is not None and f["type"] == "footway" and f["tags"].get("bridge") == "yes" and LineString(f["points"]).distance(swamp) < 25
            if on or f["tags"].get("name") == BRIDGE:
                f["tags"]["landmark"] = KEY
    walks = [LineString(f["points"]) for f in features if replaces(f) and f["tags"].get("name") != BRIDGE]
    if walks and not any(f["tags"].get("yard") == KEY for f in features):  # keeps the tall trees of the region away: trees() plants the mangroves
        ring = unary_union(walks).buffer(17.0, quad_segs=3).simplify(1.0)
        features += [{"kind": "landuse", "type": "quarry", "shape": "area", "points": [list(p) for p in np.round(part.exterior.coords, 2)], "tags": {"landuse": "quarry", "yard": KEY}} for part in H.parts(ring)]


def _ways(frame, features) -> tuple[np.ndarray, list[LineString], list[LineString]]:
    """The bridge from south to north, the ways on its level and the ways of the lower boardwalk."""
    lines = [(f["tags"].get("name"), np.asarray(f["points"], float)[:, :2]) for f in features if replaces(f)]
    span = next((p[[0, -1]] for name, p in lines if name == BRIDGE), None)
    span = N.outline(frame, SPAN) if span is None else span
    span = span if span[0, 1] < span[1, 1] else span[::-1]
    walks = [LineString(p) for name, p in lines if name != BRIDGE]
    upper = [w for w in walks if w.distance(Point(span[0])) < 0.5]
    return span, upper, [w for w in walks if w not in upper]


def _rail(m: Mesh, ground, line, z: float, foot: bool = True) -> None:
    """Three planks between square posts that go down into the mud."""
    n = max(1, round(line.length / 2.2))
    p = np.array([line.interpolate(k, normalized=True).coords[0] for k in np.linspace(0, 1, n + 1)])
    p = np.array(sorted({*map(tuple, p), *map(tuple, np.asarray(line.coords)[:, :2])}, key=lambda q: line.project(Point(q))))
    low = np.asarray(ground(p[:, 0], p[:, 1]), float) - 0.7 if foot else np.full(len(p), z - 0.2)
    H.blocks(m, np.c_[p[:, 0] - 0.085, p[:, 0] + 0.085, p[:, 1] - 0.085, p[:, 1] + 0.085, np.minimum(low, z - 0.3), np.full(len(p), z + 1.08)], "wood", POST)
    for h in (0.38, 0.68, 0.98):
        N.bars(m, np.c_[p[:-1], np.full(len(p) - 1, z + h)], np.c_[p[1:], np.full(len(p) - 1, z + h)], 0.05, 0.14, "wood", WOOD)


def _deck(m: Mesh, ground, shape, z: float, openings) -> None:
    """A floor of boards with a rail around it. openings are the (x, y, radius) where the rail stops."""
    H.slab(m, shape, z - 0.12, z, "wood", WOOD, bottom=True)
    H.slab(m, shape.buffer(-0.25), z - 0.36, z - 0.12, "wood", POST, bottom=True)
    gaps = unary_union([Point(x, y).buffer(r) for x, y, r in openings])
    for part in H.parts(shape.buffer(-0.09, join_style="mitre")):
        for ring in (part.exterior, *part.interiors):
            rest = LineString(ring.coords).difference(gaps)
            for piece in getattr(rest, "geoms", [rest]):
                if piece.length > 0.4:
                    _rail(m, ground, piece, z)


def _bridge(mesh: Mesh, ground, span) -> None:
    """Steel girders painted red on piers with brick tiles, a grey edge, a brown rail of upright bars."""
    at, length = H.between(mesh, *span)
    z, half = UPPER, 1.7
    H.block(at, 0, length, -half, half, z - 0.22, z, "concrete", tone("#b99a7c"), bottom=True)
    H.blocks(at, [(0, length, s * half - 0.09, s * half + 0.09, z - 0.36, z + 0.06) for s in (-1, 1)], "painted_metal", tone("#a7adb0"), bottom=True)
    for y in (-1.25, 1.25):
        H.blocks(at, [(0, length, y - 0.03, y + 0.03, z - 1.25, z - 0.22), (0, length, y - 0.2, y + 0.2, z - 1.28, z - 1.2), (0, length, y - 0.2, y + 0.2, z - 0.3, z - 0.22)], "painted_metal", RED, bottom=True)
        H.blocks(at, [(x - 0.03, x + 0.03, y - 0.18, y + 0.18, z - 1.2, z - 0.3) for x in np.arange(0.5, length, 1.8)], "painted_metal", RED, solid=False)
    H.blocks(at, [(x - 0.06, x + 0.06, -1.25, 1.25, z - 0.9, z - 0.7) for x in np.arange(1.0, length, 3.6)], "painted_metal", RED, bottom=True, solid=False)
    brown = tone("#5d4a42")
    for s in (-1, 1):
        y = s * (half - 0.12)
        x = np.arange(2.5, length + 0.1, 0.16)  # the platform at the south end stays open
        N.bars(at, np.c_[x, np.full(len(x), y), np.full(len(x), z + 0.12)], np.c_[x, np.full(len(x), y), np.full(len(x), z + 1.08)], 0.025, 0.025, "painted_metal", brown, solid=False)
        H.blocks(at, [(2.5, length, y - 0.04, y + 0.04, z + h, z + h + 0.06) for h in (0.08, 1.06, 1.16)], "painted_metal", brown, bottom=True)
        H.blocks(at, [(k - 0.05, k + 0.05, y - 0.05, y + 0.05, z, z + 1.22) for k in np.arange(2.5, length + 0.1, 2.0)], "painted_metal", brown)
    for x in length * np.array([0.02, 0.27, 0.5, 0.73, 0.98]):  # the piers, their feet in the mud
        px, py = at.world([(x, 0, 0)])[0, :2]
        low = float(ground(px, py))
        H.blocks(at, [(x - 1.6, x + 1.6, -2.3, 2.3, low - 2.0, low + 0.35)], "concrete", tone("#6f6d66"))
        H.blocks(at, [(x - 0.95, x + 0.95, -1.6, 1.6, low, z - 1.6)], "brick", tone("#cfa287", 0.9))
        H.blocks(at, [(x - 1.0, x + 1.0, -1.65, 1.65, z - 1.6, z - 1.28)], "concrete", tone("#8d8a82"))
    H.block(at, length - 0.02, length + 6.0, -4.8, 3.2, UPPER - 1.4, UPPER - 0.004, "stone", tone("#b9aa9a"))
    # The stone with the name stands left of the entrance on the north bank
    stone = H.Placed(mesh, *at.world([(length + 2.4, -3.3, 0)])[0, :2], UPPER, at.heading - 90.0)
    H.blocks(stone, [(-1.3, 1.3, -0.25, 0.25, -0.8, 0.85)], "stone", tone("#b89b7a"))
    for i, letter in enumerate(BRIDGE):
        x = -0.87 + 0.58 * i
        H.blocks(stone, [(x - 0.26, x + 0.26, -0.29, -0.25, 0.2, 0.74)], "wood", tone("#b26a35"), solid=False)
        H.sign(stone, letter, x, -0.295, 0.27, 0.4, tone("#2a1c14"), depth=0.015)


def _shelter(m: Mesh, x: float, y: float, z: float, wide: float, deep: float, heading: float, floors: int = 1) -> None:
    """A timber shelter on the boardwalk; the look-out has a second floor under a wide roof with grey-green tiles."""
    at = H.Placed(m, x, y, z, heading)
    w, d = wide / 2, deep / 2
    brown = tone("#5a4034")
    top = 0.0
    if floors == 2:
        top = 3.1
        H.block(at, -w, w, -d, d, top - 0.25, top, "wood", WOOD, bottom=True)
        # The stairs run along one side, from the deck up to the middle of the floor
        H.stairs(at.side(-w, d - 1.3, 90.0), -0.0, 1.2, 0.0, 0.0, top, "wood", WOOD, run=0.28, rise=0.17)
        N.bars(at, [(-w - 5.2, d - 1.35, 1.0), (-w - 5.2, d - 2.45, 1.0)], [(-w, d - 1.35, top + 1.0), (-w, d - 2.45, top + 1.0)], 0.07, 0.1, "wood", brown)
        H.block(at, -w - 7.0, -w - 5.1, d - 2.6, d - 1.2, -0.12, 0.0, "wood", WOOD, bottom=True)
        for a, b in (((-w, -d), (w, -d)), ((w, -d), (w, d)), ((w, d), (-w, d)), ((-w, -d), (-w, d - 2.6)), ((-w, d - 1.2), (-w, d))):
            n = max(2, round(np.hypot(b[0] - a[0], b[1] - a[1]) / 0.16))
            p = np.linspace(a, b, n)
            N.bars(at, np.c_[p, np.full(n, top + 0.1)], np.c_[p, np.full(n, top + 1.05)], 0.05, 0.05, "wood", brown, solid=False)
            N.bars(at, [(*a, top + 1.05), (*a, top + 0.12)], [(*b, top + 1.05), (*b, top + 0.12)], 0.09, 0.09, "wood", brown)
    height = 2.7
    posts = [(a, b) for a in np.linspace(-w + 0.15, w - 0.15, 4 if wide > 10 else 3) for b in (-d + 0.15, d - 0.15)]
    H.blocks(at, [(a - 0.14, a + 0.14, b - 0.14, b + 0.14, -2.4, top + height) for a, b in posts], "wood", brown)
    H.blocks(at, [(-w - 0.3, w + 0.3, b - 0.09, b + 0.09, top + height - 0.28, top + height) for b in (-d + 0.15, d - 0.15)] + [(a - 0.07, a + 0.07, -d, d, top + height - 0.24, top + height) for a in np.linspace(-w + 0.15, w - 0.15, 4)], "wood", brown, bottom=True)
    H.plain_roof(at, -w - 0.9, w + 0.9, -d - 0.9, d + 0.9, top + height, 1.0 if floors == 2 else 1.3, 0.0, colour=tone("#6f7a70") if floors == 2 else tone("#7d3f33"))
    H.blocks(at, [(-w + 0.6, w - 0.6, d - 0.62, d - 0.25, top + 0.42, top + 0.5)], "wood", WOOD, bottom=True)


def _shape(lines, extra=(), cap: str = "flat") -> Polygon:
    return unary_union([w.buffer(HALF, cap_style=cap, join_style="mitre") for w in lines] + list(extra)).buffer(0.01, join_style="mitre")


def _plan(frame, features):
    """Outlines of the decks, and the end of the boardwalk that goes down to the ground."""
    span, upper, lower = _ways(frame, features)
    houses = []
    for (x, y), w, d, turn in ((LOOKOUT, 8.4, 13.2, 20.0), (SHELTERS[0], 6.4, 9.0, 20.0), (SHELTERS[1], 9.0, 6.0, 9.0)):
        houses.append(Polygon(H.Placed(Mesh(), x, y, 0.0, 180.0 - turn).world([(-w / 2, -d / 2, 0), (w / 2, -d / 2, 0), (w / 2, d / 2, 0), (-w / 2, d / 2, 0)])[:, :2]))
    ramp = None
    for i, w in enumerate(lower):  # the arm to the south ends on the bank
        for end in (0, -1):
            q = w.coords[end]
            if q[1] < -40:
                w = w if end == -1 else LineString(w.coords[::-1])
                ramp = substring(w, w.length - 9.0, w.length)
                lower[i] = substring(w, 0.0, w.length - 9.0)
    return span, _shape(upper, [Point(span[0]).buffer(2.6)]), _shape(lower, houses, "square"), ramp, upper


def site(frame, ground, features) -> list[dict]:
    """Banks on the level of the bridge at its north end, and of the boardwalk at its east end."""
    span, *_ = _plan(frame, features)
    x, y = span[1]
    u = (span[1] - span[0]) / np.hypot(*(span[1] - span[0]))
    n = np.array([-u[1], u[0]])
    ring = [(span[1] + n * a + u * b).tolist() for a, b in ((-4.2, -2.0), (5.4, -2.0), (5.4, 8.0), (-4.2, 8.0))]
    east = np.array(Point(49.0, 44.0).buffer(2.4, 4).exterior.coords)[:-1]
    return [{"ring": ring, "height": UPPER - 0.03, "fade": 5.0}, {"ring": east.tolist(), "height": LOWER - 0.04, "fade": 3.0}]


def build(frame, ground, features) -> Mesh:
    mesh = Mesh()
    span, high, low, ramp, upper = _plan(frame, features)
    _bridge(mesh, ground, span)
    ends = [w.coords[k] for w in upper for k in (0, -1) if Point(w.coords[k]).distance(Point(span[0])) > 2]
    mouth = span[0] + (span[1] - span[0]) * 2.6 / np.hypot(*(span[1] - span[0]))  # where the bridge arrives on the round platform
    _deck(mesh, ground, high, UPPER, [(*mouth, 1.8)] + [(*q, 1.05) for q in ends])
    down = min(ends, key=lambda q: low.distance(Point(q)), default=None)
    openings = [(47.0, 45.0, 1.3)]
    if down is not None and not low.is_empty:  # steps between the two levels
        foot = np.array(low.boundary.interpolate(low.boundary.project(Point(down))).coords[0])
        u = (foot - down) / max(np.hypot(*(foot - down)), 1e-6)
        at = H.Placed(mesh, *down, 0.0, np.degrees(np.arctan2(u[0], u[1])))
        run = -H.stairs(at, -HALF, HALF, 0.0, LOWER, UPPER, "wood", WOOD, run=0.30, rise=0.16)
        landing = down + u * run
        shape = LineString([landing, foot + u * 0.6]).buffer(HALF, cap_style="flat")
        if np.hypot(*(landing - down)) < np.hypot(*(foot - down)):
            H.slab(mesh, shape, LOWER - 0.12, LOWER, "wood", WOOD, bottom=True)
        openings.append((*foot, 1.2))
        N.bars(at, [(s * HALF, 0.0, UPPER + 0.95) for s in (-1, 1)], [(s * HALF, -run, LOWER + 0.95) for s in (-1, 1)], 0.07, 0.14, "wood", WOOD)
    if ramp is not None:
        p = np.asarray(ramp.coords)[:, :2]
        a, b = p[0], p[-1]
        end = float(ground(*b)) + 0.05
        side = np.array([-(b - a)[1], (b - a)[0]]) / np.hypot(*(b - a)) * HALF
        z = np.array([LOWER, end])
        H.lane(mesh, [a + side, b + side], [a - side, b - side], z - 0.15, z, "wood", WOOD)
        for s in (-1, 1):
            q, r = a + s * side, b + s * side
            for h in (0.38, 0.68, 0.98):
                N.bars(mesh, [(*q, LOWER + h)], [(*r, end + h)], 0.05, 0.14, "wood", WOOD)
            H.blocks(mesh, [(c[0] - 0.085, c[0] + 0.085, c[1] - 0.085, c[1] + 0.085, float(ground(*c)) - 0.6, k + 1.08) for c, k in ((q, LOWER), ((q + r) / 2, (LOWER + end) / 2), (r, end))], "wood", POST)
        openings.append((*a, 1.15))
    _deck(mesh, ground, low, LOWER, openings)
    _shelter(mesh, *LOOKOUT, LOWER, 13.2, 8.4, 180.0 - 20.0 - 90.0, 2)
    _shelter(mesh, *SHELTERS[0], LOWER, 9.0, 6.4, 180.0 - 20.0 - 90.0)
    _shelter(mesh, *SHELTERS[1], LOWER, 9.0, 6.0, 180.0 - 9.0)
    return mesh


def trees(frame, features) -> list[dict]:
    """Mangroves close to the rails, so that their crowns meet above the boardwalk, and lower ones farther away."""
    span, high, low, ramp, _ = _plan(frame, features)
    walk = unary_union([low, high, LineString(span).buffer(2.5)] + ([ramp.buffer(1.2)] if ramp is not None else []))
    water = unary_union([Polygon(f["points"]).buffer(0) for f in features if f["shape"] == "area" and f["kind"] == "natural" and f["type"] == "water" and len(f["points"]) > 3])
    swamp = next((Polygon(f["points"]).buffer(0) for f in features if f["shape"] == "area" and f["tags"].get("name") == "新豐紅樹林生態保護區"), low.buffer(40))
    rng = np.random.default_rng(12)
    found = []
    for near, far, step, height in ((0.9, 3.2, 2.3, (3.6, 4.8)), (3.2, 15.0, 2.85, (2.7, 3.7))):
        band = walk.buffer(far).difference(walk.buffer(near)).intersection(swamp.union(low.buffer(17))).difference(water).difference(box(60, 88, 200, 260))
        x0, y0, x1, y1 = band.bounds
        x, y = np.meshgrid(np.arange(x0, x1, step), np.arange(y0, y1, step))
        spots = MultiPoint(np.c_[x.ravel(), y.ravel()] + rng.uniform(-0.35, 0.35, (x.size, 2)) * step).intersection(band)
        found += [{"species": "broadleaf" if height[1] > 4 else "shrub", "x": float(p.x), "y": float(p.y), "height": float(rng.uniform(*height))} for p in getattr(spots, "geoms", [])]
    return found
