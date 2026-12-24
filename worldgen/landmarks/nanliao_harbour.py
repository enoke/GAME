"""Nanliao fishing harbour of Hsinchu: basin and quays, the terraced sea stair, both markets, the bell wall and the visitor centre.

Outlines and positions come from the map. No plans are published, so heights are estimates unless SOURCES names them.
"""

from __future__ import annotations

import numpy as np
from shapely.geometry import LineString, Point, Polygon
from shapely.ops import unary_union

from ..lettering import write
from ..mesh import Mesh
from . import _coast as C

NAME = "南寮漁港"
POSITION = (24.84798, 120.92230)
VIEW = ((24.85206, 120.92527), (24.85313, 120.92456))  # on the promenade above the sea stair, looking out to sea
FLOODLIGHT = 0.25
SOURCES = [
    C.MAP,
    {"source": "新竹漁港：碼頭、泊區水深、波光市集與直銷中心年份", "license": "facts only", "credit": "維基百科編者", "url": "https://zh.wikipedia.org/wiki/新竹漁港"},
    {"source": "魚鱗天梯：石塊階梯與兩側延伸長度", "license": "facts only", "credit": "TVBS 新聞", "url": "https://news.tvbs.com.tw/life/1176771"},
    {"source": "竹風漁市：曲面屋頂、攤位與餐廳數量", "license": "facts only", "credit": "聯合新聞網", "url": "https://udn.com/news/story/7324/9297743"},
]
REACH = 1500.0  # everything within this distance belongs to the harbour; names such as 'lighthouse' occur along the whole coast
KERB = 0.2  # the paving stands clear of the soil: far away the game draws the terrain more coarsely, and a thin gap would close
STAIR, RISE, TREAD, SCALE, BULGE = 300.0, 0.38, 2.0, 6.0, 1.5  # length of the stair; height, depth, width and roundness of one scale
MARKETS, STALLS, CENTRE, BELLS = "竹風漁市", "波光市集", "南寮旅遊服務中心", ("許願鐘樓", "風車時鐘")
PAVILION = "南寮白色涼亭"
STONE, SAND, BLUE, BRONZE = (0.33, 0.30, 0.26), (0.50, 0.38, 0.20), (0.05, 0.24, 0.34), (0.10, 0.13, 0.09)


def _ours(frame, features: list[dict], name: str, *kinds: str) -> list[dict]:
    return [f for f in C.named(features, name, *kinds) if C.near(frame, f, POSITION, REACH)]


def amend(features) -> None:
    """The bell wall and the windmill also have a nameless house outline. The other sheds of the harbour are low and white."""
    signs = [f for f in features if f["tags"].get("name") in BELLS and f["shape"] == "point"]
    port = [f for f in C.named(features, "新竹漁港") if f["shape"] == "area"]
    if not port:
        return
    ground, coast = C.polygon(port[0]).buffer(140), C.polygon(port[0]).buffer(900)
    for f in features:
        if f["kind"] != "building" or f["shape"] != "area":
            continue
        shape = C.polygon(f)
        # The only building that the map of the harbour calls a tower. Which of the white pavilions it is, the map does not say.
        if f["tags"].get("man_made") == "tower" and not f["tags"].get("name") and shape.area < 40 and coast.contains(shape):
            f["tags"]["name"] = PAVILION
        for sign in signs:
            if not f["tags"].get("name") and shape.distance(Point(sign["points"][0][:2])) < 6:
                f["tags"]["name"] = sign["tags"]["name"]
        if ground.contains(shape) and "building:levels" not in f["tags"] and "height" not in f["tags"]:
            f["tags"] |= {"building:levels": "1" if shape.area < 700 else "2", "roof:shape": "flat", "building:colour": "#e8e8e4"}


def replaces(feature: dict) -> bool:
    name = feature["tags"].get("name")
    return feature["kind"] == "building" and name in (MARKETS, STALLS, CENTRE, PAVILION, *BELLS) or feature["kind"] == "highway" and name == "彩虹人行橋"


def _basin(frame, features) -> Polygon | None:
    found = [f for f in _ours(frame, features, "新竹漁港") if f["shape"] == "area"]
    return C.polygon(found[0]) if found else None


def _stair(frame, features, basin) -> tuple[np.ndarray, np.ndarray, np.ndarray] | None:
    """Start, direction and seaward direction of the crest along which the stair lies."""
    sign = _ours(frame, features, "魚鱗天梯")
    walls = [f for f in features if f["kind"] == "man_made" and f["type"] == "groyne" and f["shape"] == "line"]
    if not sign or not walls:
        return None
    spot = np.asarray(sign[0]["points"][0][:2], float)
    wall = min(walls, key=lambda f: LineString(np.asarray(f["points"])[:, :2]).distance(Point(spot)))
    p = np.asarray(wall["points"], float)[:, :2]
    i = int(np.argmin(np.hypot(*(p - spot).T)))
    ends = [p[j] for j in (i - 1, i + 1) if 0 <= j < len(p)]
    far = max(ends, key=lambda q: q[0])  # the stair runs east of the corner, on the side of the open beach
    u = (far - p[i]) / np.hypot(*(far - p[i]))
    n = np.array([-u[1], u[0]])
    if basin is not None and (np.asarray(basin.centroid.coords[0]) - p[i]) @ n > 0:
        n = -n
    return p[i] + u * 12, u, n


def _crest(start, u, n, ground) -> tuple[float, int]:
    """Height of the promenade above the stair, and the number of steps down to the beach."""
    s = start + u * np.linspace(0, STAIR, 60)[:, None]
    # Measured where site() makes the ground level, so that a second call on levelled ground gives the same height.
    top = round(float(np.median([np.asarray(ground(*(s - n * d).T)) for d in (7, 8, 9)])) + KERB, 2)
    # As many steps as it takes until the last one is a step above the beach, wherever along the stair that is lowest.
    beach = lambda k: float(np.min(ground(*(s + n * (k * TREAD + 4)).T)))
    return top, next((k for k in range(4, 24) if top - k * RISE - beach(k) <= RISE), 24)


_kept: dict = {}


def site(frame, ground, features) -> list[dict]:
    """Quays at one height with deep water in front, and a bed for the stair."""
    result = []
    _kept.clear()
    basin = _basin(frame, features)
    if basin is not None and (edges := C.quays(basin, ground)):
        _kept["quay"] = C.quay_level(edges, ground)
        result += C.quay_site(basin, edges, _kept["quay"])
    if stair := _stair(frame, features, basin):
        start, u, n = stair
        top, rows = _kept["stair"] = _crest(*stair, ground)
        band = lambda a, b: [(start + u * s + n * d).tolist() for s, d in ((-3, a), (STAIR + 3, a), (STAIR + 3, b), (-3, b))]
        result.append({"ring": band(-11, -4.4), "height": top - KERB, "fade": 6.0})
        for first in range(0, rows, 3):
            last = min(first + 3, rows)
            # The bed ends below the last row, or there would be a trench between the stair and the beach.
            near, far = first * TREAD + 1.2 if first else -4.6, min(last * TREAD + 1.2, rows * TREAD - 2.2)
            if far > near + 0.5:
                result.append({"ring": band(near, far), "height": top - (last + 1) * RISE - 0.25, "fade": 0.0})
    return result


def _scales(mesh: Mesh, start, u, n, top: float, rows: int) -> None:
    """Steps of rough stone laid in overlapping arcs, like the scales of a fish."""
    random = np.random.default_rng(17)
    along = np.arange(0, STAIR + 0.01, SCALE / 8)
    # Each arc bulges towards the sea; the arcs of the next row sit between them.
    bulge = lambda s, k: BULGE * np.sqrt(np.clip(1 - (2 * ((s / SCALE + 0.5 * (k % 2)) % 1.0) - 1) ** 2, 0, 1))
    place = lambda s, d: start + u * s + n * d
    for k in range(rows):
        z = top - (k + 1) * RISE
        inner = np.zeros(len(along)) if k == 0 else k * TREAD + bulge(along, k - 1)
        outer = (k + 1) * TREAD + bulge(along, k)
        for i in range(len(along) - 1):
            if i % 2 == 0:  # two pieces to a stone, so that its edge is round
                tone, lift = random.uniform(0.80, 1.20), random.uniform(-0.01, 0.01)
                colour = tuple(c * tone for c in STONE)
            a, b = along[i] + 0.02 * (i % 2 == 0), along[i + 1] - 0.02 * (i % 2)
            corners = [place(a, inner[i] - 0.15), place(a, outer[i]), place(b, outer[i + 1]), place(b, inner[i + 1] - 0.15)]
            mesh.prism([*corners, corners[0]], z - RISE - 0.25, z + lift, "stone", colour)


def _promenade(mesh: Mesh, start, u, n, top: float) -> None:
    walk = [start + u * s - n * 3.7 for s in (-3, STAIR + 3)]
    C.ribbon(mesh, C.along(walk, 10), top, 3.7, 1.6, "concrete", (0.36, 0.35, 0.33))
    for s in np.arange(8, STAIR, 24):
        x, y = start + u * s - n * 6.4
        mesh.box((x, y, top - 0.05), (2.4, 0.5, 0.45), "concrete", C.WHITE, heading=C.heading(n))


def _harbour(mesh: Mesh, features, basin: Polygon, ground) -> None:
    """Quay walls, bollards, jetties and boats."""
    edges = C.quays(basin, ground)
    if not edges:
        return
    level = _kept.get("quay") or C.quay_level(edges, ground)
    piers = [f for f in features if f["kind"] == "man_made" and f["type"] == "pier" and f["shape"] == "line" and basin.buffer(8).contains(LineString(np.asarray(f["points"])[:, :2]).centroid)]
    arms = unary_union([LineString(np.asarray(f["points"])[:, :2]).buffer(9) for f in piers]) if piers else Polygon()
    C.quay_walls(mesh, basin, edges, level, arms, seed=5)
    for feature in piers:
        p = np.asarray(feature["points"], float)[:, :2]
        if Point(p[-1]).distance(basin.exterior) < Point(p[0]).distance(basin.exterior):
            p = p[::-1]
        line = C.along(p, 6)
        shore = line[0] + (line[0] - line[1]) / np.hypot(*(line[0] - line[1])) * max(0.0, Point(line[0]).distance(basin.exterior) + 1)
        line = np.vstack([shore, line])
        run = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(line, axis=0).T))])
        floating = run[-1] > 70 and LineString(line).distance(Point(basin.centroid)) > 230  # the pontoons in the northern corner
        if floating:
            z, half = np.interp(run, [0, 4, 18], [level, level, 1.0]), 1.5
            C.ribbon(mesh, line, z, half, 0.5, "wood", C.TIMBER, under=C.GREY)
        else:
            z, half = np.full(len(run), level), 3.5
            C.ribbon(mesh, line, z, half, level - C.BED + 0.4, "concrete", C.CONCRETE)


def _light(mesh: Mesh, x: float, y: float, z: float, colour) -> None:
    """A harbour light: a slim tower with a gallery and a lantern."""
    mesh.lathe((x, y, z - 1.0), [(1.9, 0), (1.9, 1.5), (1.15, 1.6), (0.85, 7.4), (1.35, 7.6), (1.35, 7.8), (0.0, 7.8)], "painted_metal", colour, segments=16)
    mesh.lathe((x, y, z + 6.8), [(0.62, 0), (0.62, 1.1)], "lamp", (0.75, 0.7, 0.55), segments=10)
    mesh.lathe((x, y, z + 7.9), [(0.85, 0), (0.0, 0.7)], "painted_metal", colour, segments=10)


def _lights(mesh: Mesh, frame, features, basin: Polygon, ground) -> None:
    """Coming in from the sea, red stands on the right and green on the left."""
    middle = np.asarray(basin.centroid.coords[0])
    for feature in features:
        if feature["kind"] != "man_made" or feature["type"] != "lighthouse" or feature["shape"] != "point" or not C.near(frame, feature, POSITION, REACH):
            continue
        x, y = feature["points"][0][:2]
        z = float(ground(x, y))
        if basin.buffer(5).contains(Point(x, y)):
            z = _kept.get("quay", 3.5)
        inward = np.array([1.0, -0.15])
        right = inward[0] * (y - middle[1]) - inward[1] * (x - middle[0]) < 0
        mesh.lathe((x, y, min(z, 0) - 4), [(3.0, 0), (3.0, max(z, 2.6) - min(z, 0) + 4), (0.0, max(z, 2.6) - min(z, 0) + 4)], "concrete", C.CONCRETE, segments=16, smooth=False)
        _light(mesh, x, y, max(z, 2.6), (0.40, 0.045, 0.035) if right else (0.03, 0.22, 0.09))


def _market(mesh: Mesh, frame, features, ground) -> None:
    """The fish market: glass and white walls below one long curved roof."""
    parts = [C.polygon(f) for f in _ours(frame, features, MARKETS, "building")]
    if not parts:
        return
    shape = unary_union([p.buffer(0.3, join_style="mitre") for p in parts])
    shape = max(shape.geoms, key=lambda g: g.area) if shape.geom_type == "MultiPolygon" else shape
    shape = Polygon(shape.exterior).simplify(0.6)
    floor, low = C.floor_of(ground, shape)
    middle, u, n, length, _ = C.axes(shape)
    u, n = (u, n) if u[1] > 0 else (-u, -n)
    origin = middle - u * length / 2
    top = lambda s: floor + 9.6 + 1.7 * np.sin(2 * np.pi * np.asarray(s) / (length / 2.5) - 0.6)
    _walls(mesh, shape, origin, u, floor, low, lambda s: top(s) - 0.45, "office", (0.55, 0.56, 0.55))
    C.wave_roof(mesh, shape.buffer(2.6, join_style="mitre"), origin, u, top, 0.45, "painted_metal", C.WHITE, under=C.PALE)
    ring = np.asarray(shape.simplify(4).exterior.coords)[:, :2]
    if not Polygon(ring).exterior.is_ccw:
        ring = ring[::-1]
    # The name faces the harbour, on the longest wall of that side.
    west = max(((a, b) for a, b in zip(ring[:-1], ring[1:]) if (b[1] - a[1]) < 0), key=lambda e: np.hypot(*(e[1] - e[0])))
    a, b = west
    mesh.box((*((a + b) / 2), floor + 4.9), (10.5, 0.16, 2.6), "painted_metal", C.WHITE, heading=C.heading(b - a) - 90, solid=False)  # letters straight on the windows cannot be read
    _sign(mesh, MARKETS, a, b, floor + 5.25, 1.9)


def _walls(mesh: Mesh, shape: Polygon, origin, u, floor: float, low: float, top, surface: str, colour, step: float = 2.8) -> None:
    """Walls of an outline that end below a curved roof."""
    ring = np.asarray(shape.exterior.coords)[:, :2]
    ring = ring if shape.exterior.is_ccw else ring[::-1]
    for a, b in zip(ring[:-1], ring[1:]):
        length = np.hypot(*(b - a))
        count = max(1, int(round(length / step)))
        p = a + (b - a) * np.linspace(0, 1, count + 1)[:, None]
        z, i, k = top((p - origin) @ u), np.arange(count), count + 1
        run = np.arange(k) * step
        v = np.concatenate([np.c_[p, np.full(k, low - 1)], np.c_[p, z]])
        uv = np.concatenate([np.c_[run, np.full(k, low - 1 - floor)], np.c_[run, z - floor]])
        mesh.add(v, np.concatenate([np.c_[i, i + 1, i + 1 + k], np.c_[i, i + 1 + k, i + k]]), surface, colour, uv=uv)


def _sign(mesh: Mesh, text: str, a, b, z: float, size: float, colour=(0.10, 0.16, 0.20)) -> None:
    """Letters in the middle of a wall that runs counter-clockwise from a to b."""
    out = np.array([b[1] - a[1], a[0] - b[0]]) / np.hypot(*(b - a))
    write(mesh, text, (*((a + b) / 2 + out * 0.12), z), C.heading(out), size, 0.1, colour=colour)


def _stalls(mesh: Mesh, frame, features, ground) -> None:
    """The open market: one storey, 7 m high on the map, a wave of a roof on slim columns."""
    for feature in _ours(frame, features, STALLS, "building"):
        shape = C.polygon(feature)
        floor, low = C.floor_of(ground, shape)
        middle, u, _, length, _ = C.axes(shape)
        origin = middle - u * length / 2
        top = lambda s: floor + 5.75 + 1.25 * np.sin(2 * np.pi * np.asarray(s) / 19.0)
        mesh.prism(shape.buffer(1.0, join_style="mitre").exterior.coords, low - 0.8, floor + 0.12, "concrete", C.PALE)
        C.wave_roof(mesh, shape.buffer(1.8, join_style="mitre"), origin, u, top, 0.3, "painted_metal", SAND, under=C.PALE)
        rim = shape.buffer(-0.6).exterior
        for d in np.arange(0, rim.length, 5.6):
            p = np.asarray(rim.interpolate(d).coords[0])
            mesh.lathe((*p, floor), [(0.16, 0), (0.16, float(top((p - origin) @ u)) - floor - 0.2)], "painted_metal", C.WHITE, segments=8)
        core = shape.buffer(-4.0)
        for part in getattr(core, "geoms", [core]):
            if part.is_empty:
                continue
            for d in np.arange(2, part.exterior.length - 3, 6.5):
                p, q = (np.asarray(part.exterior.interpolate(v).coords[0]) for v in (d, d + 3))
                mesh.box((*((p + q) / 2), floor + 0.12), (3.4, 1.3, 1.0), "painted_metal", C.WHITE, heading=C.heading(q - p) - 90)
                mesh.box((*((p + q) / 2), floor + 1.12), (3.5, 1.4, 0.06), "painted_metal", C.STEEL, heading=C.heading(q - p) - 90)
        ring = np.asarray(shape.exterior.coords)[:, :2]
        ring = ring if shape.exterior.is_ccw else ring[::-1]
        west = max(((a, b) for a, b in zip(ring[:-1], ring[1:]) if (b[1] - a[1]) < 0), key=lambda e: np.hypot(*(e[1] - e[0])))
        a, b = west
        spot, turn = (a + b) / 2, C.heading(b - a) - 90
        mesh.box((*spot, floor + 2.75), (5.2, 0.16, 1.4), "painted_metal", C.WHITE, heading=turn, solid=False)  # hangs from the roof between two columns
        for s in (-2.2, 2.2):
            p = spot + (b - a) / np.hypot(*(b - a)) * s
            mesh.beam((*p, floor + 4.1), (*p, float(top((p - origin) @ u)) - 0.1), 0.07, 0.07, "painted_metal", C.STEEL, solid=False)
        _sign(mesh, STALLS, a, b, floor + 2.97, 0.95, colour=BLUE)


def _centre(mesh: Mesh, frame, features, ground) -> None:
    """The visitor centre: white, rounded, with blue bands and a terrace on the roof."""
    for feature in _ours(frame, features, CENTRE, "building"):
        shape = C.polygon(feature)
        floor, low = C.floor_of(ground, shape)
        ring = shape.exterior.coords
        mesh.prism(ring, low - 1, floor + 9.9, "facade", C.WHITE, top="concrete", top_colour=C.PALE, v_range=(low - 1 - floor, 9.9))
        for z in (3.15, 6.45, 9.75):
            mesh.prism(shape.buffer(0.35).exterior.coords, floor + z, floor + z + 0.35, "plaster", BLUE, bottom=True, top_colour=C.PALE, holes=[shape.buffer(-0.3).exterior.coords] if z > 9 else ())
        edge = shape.buffer(-0.2).exterior
        loop = np.array([edge.interpolate(d).coords[0] for d in np.linspace(0, edge.length, 48)])
        C.railing(mesh, loop, floor + 10.1, C.WHITE, step=2.5, bars=3)
        core = shape.buffer(-9)
        if not core.is_empty:
            spot = np.asarray(core.centroid.coords[0])
            mesh.lathe((*spot, floor + 9.8), [(3.2, 0), (3.2, 3.4), (3.5, 3.5), (3.5, 3.8), (0, 4.0)], "plaster", C.WHITE, segments=24)
            mesh.lathe((*spot, floor + 10.6), [(3.24, 0), (3.24, 1.7)], "glass", C.GLASS, segments=24, solid=False)
        a, b = max(((np.asarray(a), np.asarray(b)) for a, b in zip(ring[:-1], ring[1:])), key=lambda e: np.hypot(*(e[1] - e[0])))
        if not shape.exterior.is_ccw:
            a, b = b, a
        _sign(mesh, "旅遊服務中心", a, b, floor + 7.2, 1.1, colour=BLUE)


def _bells(mesh: Mesh, frame, features, ground) -> None:
    """The wishing bells: a white wall with two arches below and one above, the insides of the arches blue."""
    for feature in _ours(frame, features, BELLS[0], "tourism"):
        x, y = feature["points"][0][:2]
        turn = np.radians(20)
        c, s = np.cos(turn), np.sin(turn)
        at = lambda a, d, z: (x + a * c - d * s, y + a * s + d * c, z)
        spots = [at(a, d, 0) for a in (-3.6, 3.6) for d in (-1, 1)]
        z = float(np.max(ground(*np.array(spots)[:, :2].T)))
        low = float(np.min(ground(*np.array(spots)[:, :2].T))) - 0.8
        front = lambda half: lambda a, d, h: at(a, d - half, h)
        C.arch_wall(mesh, front(0.6), 3.4, low, z + 5.0, 1.2, [(-1.62, 1.15, z + 4.3), (1.62, 1.15, z + 4.3)], "plaster", C.WHITE, inner=BLUE)
        mesh.box(at(0, 0, z + 5.0), (5.6, 1.3, 0.95), "plaster", C.WHITE, heading=-np.degrees(turn))
        C.arch_wall(mesh, front(0.5), 1.75, z + 5.95, z + 9.2, 1.0, [(0, 1.1, z + 8.6)], "plaster", C.WHITE, inner=BLUE)
        for a, h, r in ((-1.62, 3.0, 0.46), (1.62, 3.0, 0.42), (0, 7.45, 0.44)):
            mesh.beam(at(a - 1.15, 0, z + h + 0.12), at(a + 1.15, 0, z + h + 0.12), 0.1, 0.1, "wood", C.TIMBER, solid=False)
            mesh.lathe(at(a, 0, z + h - 2.0 * r), [(r, 0), (r * 0.98, 0.08), (r * 0.72, r * 0.5), (r * 0.6, r * 1.3), (r * 0.45, r * 1.75), (0, r * 1.95)], "painted_metal", BRONZE, segments=16, solid=False)
        mesh.prism([at(a, d, 0)[:2] for a, d in ((-5, -3), (5, -3), (5, 3), (-5, 3), (-5, -3))], low, z + 0.05, "stone", C.PALE)


def _windmill(mesh: Mesh, frame, features, ground) -> None:
    """The windmill with a clock: a white tapering tower, a blue cap and four sails."""
    for feature in _ours(frame, features, BELLS[1], "tourism"):
        x, y = feature["points"][0][:2]
        z = float(ground(x, y))
        mesh.lathe((x, y, z - 1.0), [(2.5, 0), (2.5, 1.3), (2.3, 1.4), (1.6, 7.6), (1.8, 7.7), (1.8, 8.0)], "plaster", C.WHITE, segments=20)
        mesh.lathe((x, y, z + 7.0), [(1.85, 0), (1.5, 0.9), (0.8, 1.7), (0.0, 2.0)], "roof_metal", BLUE, segments=20)
        out = np.array([-0.35, -0.94])
        side = np.array([-out[1], out[0]])
        hub = np.array([*(np.array([x, y]) + out * 2.3), z + 7.4])
        mesh.beam((*(np.array([x, y]) + out * 1.2), z + 7.4), tuple(hub + (*(out * 0.3), 0)), 0.3, 0.3, "wood", C.TIMBER, solid=False)
        for turn in np.radians((30, 120, 210, 300)):
            along = np.array([*(side * np.cos(turn)), np.sin(turn)])
            across = np.array([*(-side * np.sin(turn)), np.cos(turn)])
            mesh.beam(hub, hub + along * 4.2, 0.12, 0.12, "wood", C.TIMBER, solid=False)
            sail = [hub + along * r + across * w for r, w in ((0.9, 0.05), (4.1, 0.05), (4.1, 0.95), (0.9, 0.95))]
            mesh.quad(*sail, "painted_metal", C.WHITE, solid=False)
            mesh.quad(*sail[::-1], "painted_metal", C.WHITE, solid=False)
        face = np.array([*(np.array([x, y]) + out * 2.06), z + 4.6])
        q = np.linspace(0, 2 * np.pi, 25)
        rim = np.array([face + np.array([*(side * np.cos(t)), np.sin(t)]) * 0.95 for t in q])
        mesh.add(np.vstack([face, rim]), [[0, i, i + 1] for i in range(1, 25)], "painted_metal", (0.66, 0.66, 0.62), solid=False)
        for angle, length in ((58, 0.5), (90, 0.75)):
            tip = face + np.array([*(side * np.cos(np.radians(angle))), np.sin(np.radians(angle))]) * length + np.array([*(out * 0.03), 0])
            mesh.beam(face + np.array([*(out * 0.03), 0]), tip, 0.07, 0.03, "painted_metal", C.DARK, solid=False)


def _belvedere(mesh: Mesh, frame, features, ground) -> None:
    """A white pavilion on four columns: arches, an eight-sided lantern and a blue dome."""
    for feature in _ours(frame, features, PAVILION, "building"):
        middle, u, n, _, _ = C.axes(C.polygon(feature))
        floor, low = C.floor_of(ground, C.polygon(feature))
        at = lambda a, d, z: (*(middle + u * a + n * d), z)
        mesh.prism([at(a, d, 0)[:2] for a, d in ((-3.4, -3.4), (3.4, -3.4), (3.4, 3.4), (-3.4, 3.4), (-3.4, -3.4))], low - 0.8, floor + 0.15, "stone", C.PALE)
        for a in (-2.2, 2.2):
            for d in (-2.2, 2.2):
                mesh.lathe(at(a, d, floor + 0.15), [(0.5, 0), (0.5, 0.25), (0.34, 0.35), (0.3, 3.0), (0.5, 3.3), (0.5, 3.6)], "stone", C.WHITE, segments=14)
        for side in range(4):
            c, s = np.cos(side * np.pi / 2), np.sin(side * np.pi / 2)
            face = lambda a, d, z, c=c, s=s: at(a * c - (d - 2.6) * s, a * s + (d - 2.6) * c, z)
            C.arch_wall(mesh, face, 2.6, floor + 3.7, floor + 6.3, 0.7, [(0, 1.8, floor + 5.6)], "plaster", C.WHITE, inner=BLUE)
        mesh.lathe(at(0, 0, floor + 6.3), [(2.9, 0), (2.9, 0.3), (0, 0.3)], "plaster", C.WHITE, segments=8, smooth=False)
        for k in range(8):
            q = np.radians(22.5 + 45 * k)
            mesh.box(at(1.9 * np.cos(q), 1.9 * np.sin(q), floor + 6.6), (0.45, 0.45, 2.3), "plaster", C.WHITE, heading=C.heading(u * np.cos(q) + n * np.sin(q)))
        mesh.lathe(at(0, 0, floor + 8.9), [(2.3, 0), (2.5, 0.35), (2.5, 0.5), (1.5, 0.5)], "plaster", C.WHITE, segments=8, smooth=False)
        mesh.lathe(at(0, 0, floor + 9.4), [(1.6 * np.cos(q), 0.9 * np.sin(q)) for q in np.linspace(0, np.pi / 2, 7)], "roof_metal", BLUE, segments=20)
        mesh.beam(at(0, 0, floor + 10.2), at(0, 0, floor + 11.4), 0.07, 0.07, "painted_metal", C.GREY, solid=False)


def _footbridge(mesh: Mesh, frame, features, ground) -> None:
    """The humpbacked footbridge over the inlet of the old harbour, with rails in the colours of the rainbow."""
    for feature in _ours(frame, features, "彩虹人行橋", "highway"):
        p = np.asarray(feature["points"], float)[:4, :2]
        if len(p) < 4:
            continue
        ends = [(p[0] + p[1]) / 2, (p[2] + p[3]) / 2]
        line = C.along(ends, 2.0)
        z0, z1 = (float(ground(*e)) for e in ends)
        t = np.linspace(0, 1, len(line))
        z = z0 + (z1 - z0) * t + 2.2 * np.sin(np.pi * t)
        half = min(4.2, float(np.hypot(*(p[1] - p[0]))) / 2)
        C.ribbon(mesh, line, z + 0.05, half, 0.6, "wood", C.TIMBER, under=C.WHITE)
        colours = [(0.42, 0.04, 0.03), (0.50, 0.17, 0.02), (0.50, 0.38, 0.03), (0.05, 0.28, 0.07), (0.04, 0.20, 0.42), (0.10, 0.05, 0.28)]
        n = C.sides(line)
        for side in (-1, 1):
            edge = line + n * side * (half - 0.2)
            cuts = np.linspace(0, len(line) - 1, len(colours) + 1).astype(int)
            for colour, a, b in zip(colours, cuts[:-1], cuts[1:]):
                C.railing(mesh, edge[a:b + 1], z[a:b + 1] + 0.05, colour, bars=3, thick=0.08)


def build(frame, ground, features) -> Mesh:
    mesh = Mesh()
    basin = _basin(frame, features)
    if basin is not None:
        _harbour(mesh, features, basin, ground)
        _lights(mesh, frame, features, basin, ground)
    if stair := _stair(frame, features, basin):
        top, rows = _kept.get("stair") or _crest(*stair, ground)
        _scales(mesh, *stair, top, rows)
        _promenade(mesh, *stair, top)
    for part in (_market, _stalls, _centre, _bells, _windmill, _belvedere, _footbridge):
        part(mesh, frame, features, ground)
    return mesh


def trees(frame, features) -> list[dict]:
    """Pines behind the sea wall and palms in front of the visitor centre."""
    result = []
    if stair := _stair(frame, features, _basin(frame, features)):
        start, u, n = stair
        result += [{"species": "pine", "x": float(p[0]), "y": float(p[1]), "height": 4.5 + (i % 3) * 0.6} for i, p in enumerate(start + u * s - n * 14 for s in np.arange(6, STAIR, 14))]
    for feature in _ours(frame, features, CENTRE, "building"):
        rim = C.polygon(feature).buffer(8).exterior
        result += [{"species": "royal_palm", "x": p.x, "y": p.y, "height": 7.0} for p in (rim.interpolate(d) for d in np.arange(0, rim.length, 16))]
    return result
