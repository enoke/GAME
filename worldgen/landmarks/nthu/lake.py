"""成功湖 with its bridges, pavilions, piers and the walk of 2023, and the small ponds of the campus.

Lengths of the bridges and the walk are published. Widths and heights are estimated from photographs.
"""

from __future__ import annotations

import numpy as np
from scipy.ndimage import gaussian_filter1d
from shapely.geometry import LineString, Point, Polygon

from ...mesh import Mesh
from . import kit as K
from .stops import Roads

WALK, HEART, STRAIT, RED = "玲玲&國琳生態步道", "克恭橋", "克勤橋", "小紅橋"
FREEBOARD = 0.55  # height of the decks above the water
CREAM_STEEL, HANDRAIL = (0.50, 0.46, 0.37), (0.16, 0.075, 0.045)
SHORE, TIMBER_FROM = 0.35, 88.0  # metres along the walk where the concrete ends and the timber begins
# name: metres above or below the lower quarter of its banks, reach of the banks, and where the map is wider than the water: a circle to keep.
PONDS = {"昆明湖": (0.0, 9.0, None), "相思湖": (0.0, 8.0, None), "荷塘": (0.1, 6.0, None), "慈塘生態池": (0.0, 5.0, None), (-252, 176): (0.0, 7.0, None), (-392, -294): (0.6, 9.0, (-397, -300, 40.0))}
LOTUS = ("荷塘", "荷花池")
PIER = [(6, 346), (15, 356)]
DUCKWEED = (0.17, 0.24, 0.06)


def _find(m: K.Campus, features: list[dict], name: str, kind: str = "highway"):
    return next((f for f in features if f["tags"].get("name") == name and f["kind"] == kind and f["shape"] != "point"), None)


def mark(features: list[dict], spot, own: str) -> None:
    """Mark the bridges over the lakes that have models here. spot moves campus metres to the scene."""
    for f in features:
        if f["kind"] == "highway" and f["shape"] == "line" and f["tags"].get("bridge") not in (None, "no"):
            middle = np.mean([p[:2] for p in f["points"]], axis=0)
            if f["tags"].get("name") in (WALK, HEART, STRAIT, RED) or np.hypot(*(middle - spot(np.mean(PIER, axis=0)))) < 4:
                f["tags"][own] = "nthu"


def level(m: K.Campus, shape: Polygon) -> float:
    """Height of the water: the lower quarter of the bank, because the terrain lies higher where the shore is steep."""
    return float(np.percentile(m.at(*np.asarray(shape.exterior.segmentize(3).coords)[:, :2].T), 25))


def ponds(m: K.Campus, features: list[dict], known: dict = PONDS) -> list[tuple[Polygon, float, float, object]]:
    """Small waters that the terrain data does not show: outline, height of the water, reach of the banks and name."""
    found = []
    for f in features:
        if f["type"] != "water" or f["shape"] != "area":
            continue
        shape = m.shape(f)
        spot = tuple(int(round(v)) for v in shape.centroid.coords[0])
        key = f["tags"].get("name") if f["tags"].get("name") in known else next((k for k in known if isinstance(k, tuple) and np.hypot(k[0] - spot[0], k[1] - spot[1]) < 6), None)
        if key is None or np.hypot(*spot) > 1500:
            continue
        lift, reach, keep = known[key]
        shape = shape.buffer(-0.5).buffer(0.5)
        if keep:
            shape = shape.intersection(Point(keep[:2]).buffer(keep[2]))
        shape = max(getattr(shape, "geoms", [shape]), key=lambda p: p.area)
        found.append((Polygon(shape.exterior), level(m, shape) + lift, reach, key))
    return found


def site(m: K.Campus, features: list[dict], known: dict = PONDS) -> list[dict]:
    """A level bank around every small pond, then the bed. site() runs again on finished ground, where the banks are level already."""
    result = []
    for shape, water, reach, _ in ponds(m, features, known):
        result.append({"ring": m.scene(shape.buffer(2.0).simplify(0.5).exterior.coords).tolist(), "height": water + 0.3, "fade": reach})
        bed = shape.buffer(-1.0)
        for part in getattr(bed, "geoms", [bed]):
            if part.area > 20:
                result.append({"ring": m.scene(part.simplify(0.5).exterior.coords).tolist(), "height": water - 1.1, "fade": 3.0})
    return result


def _deck(m: K.Campus, line: np.ndarray, z: np.ndarray, width: float, surface: str, colour, thick: float = 0.28) -> None:
    K.wall_along(m, line, z - thick, z, width, surface, colour)


def _supports(m: K.Campus, line: np.ndarray, z: np.ndarray, width: float, spacing: float, colour=K.CONCRETE) -> None:
    side = K.sideways(line)
    for i in range(int(spacing / 2), len(line) - 1, int(spacing)):
        for s in (-0.36, 0.36):
            x, y = line[i] + side[i] * width * s
            bed = m.at(x, y)
            if z[i] - bed > 0.4:
                m.lathe((x, y, bed - 0.8), [(0.13, 0), (0.13, z[i] - 0.2 - bed + 0.8)], "concrete", colour, segments=8, solid=False)


def _lie(m: K.Campus, line: np.ndarray, deck: float, blur: float = 2.0) -> np.ndarray:
    """Heights of a deck that meets the ground at both ends without a step."""
    ground = m.at(*line.T) + 0.06
    z = np.maximum(ground, deck)
    return np.maximum(gaussian_filter1d(z, blur, mode="nearest"), ground)


def _walk_railing(m: K.Campus, line: np.ndarray, z: np.ndarray, inward: float) -> None:
    """Cream posts, three wires and a brown handrail that leans over the way."""
    side = K.sideways(line)
    at = np.unique(np.r_[np.arange(0, len(line), 2), len(line) - 1])  # bars are straight from post to post
    K.tube(m, np.c_[line + side * inward * 0.12, z + 1.08][at], 0.045, "wood", HANDRAIL, sides=6, solid=True)
    for h in (0.3, 0.55, 0.8):
        K.tube(m, np.c_[line, z + h][at], 0.012, "painted_metal", K.STEEL, sides=3)
    template = Mesh()
    template.box((0, 0, -0.25), (0.05, 0.12, 1.33), "painted_metal", CREAM_STEEL, solid=False)
    at = np.arange(0, len(line), 2)
    ahead = np.gradient(line, axis=0)[at]
    m.stamp(template, np.c_[line[at], z[at]], -np.degrees(np.arctan2(ahead[:, 1], ahead[:, 0])) + 90)
    glow = Mesh()
    glow.box((0, 0, 0.06), (0.10, 0.05, 0.05), "lamp", (0.85, 0.55, 0.22), solid=False)
    m.stamp(glow, np.c_[line[at[::2]], z[at[::2]]])


def _walk(m: K.Campus, feature: dict, water: float) -> None:
    line = K.curve(m.points(feature), 1.0)
    z = _lie(m, line, water + FREEBOARD)
    run = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(line, axis=0).T))])
    cut = int(np.searchsorted(run, TIMBER_FROM))
    _deck(m, line[: cut + 1], z[: cut + 1], 2.6, "concrete", (0.52, 0.51, 0.47), 0.4)
    _deck(m, line[cut:], z[cut:], 2.8, "wood", K.PLANK)
    _supports(m, line, z, 2.4, 5)
    side = K.sideways(line)
    for s in (-1, 1):
        _walk_railing(m, line + side * s * 1.28, z, -s)
    x, y = line[4] + side[4] * 2.6
    K.board(m, x, y, m.at(x, y), K.compass(line[6], line[2]) - 90, 1.3, 0.75, HANDRAIL, ["玲玲&國琳", "生態步道"], legs=0.6, surface="wood")


def _log_bridge(m: K.Campus, ends, name: str, rise: float, water: float, width: float) -> None:
    """A bridge of concrete whose posts and bars are made to look like the trunks of trees."""
    line = K.along(ends, 0.8)
    t = np.linspace(0, 1, len(line))
    a, b = m.at(*line[0]) + 0.06, m.at(*line[-1]) + 0.06
    z = np.maximum(a + (b - a) * t, 0) + rise * np.sin(np.pi * t)
    z = np.maximum(z, np.where((t > 0.15) & (t < 0.85), water + 0.75, 0))
    _deck(m, line, z, width, "concrete", (0.25, 0.235, 0.205), 0.32)
    _supports(m, line, z, width, max(4, len(line) / 5))
    side = K.sideways(line)
    for s in (-1, 1):
        edge = line + side * s * (width / 2 - 0.12)
        K.log_railing(m, edge, z)
        K.tube(m, np.c_[edge, z + 0.9], 0.03, "wood", K.TIMBER, sides=3, solid=True)
    out = line[0] - line[3]
    heading = float(np.degrees(np.arctan2(out[0], out[1])))
    for i, way in ((0, heading), (-1, heading + 180)):
        for s in (-1, 1):
            x, y = line[i] + side[i] * s * (width / 2 + 0.06)
            m.box((x, y, z[i] - 0.4), (0.30, 0.26, 1.75), "wood", K.TIMBER_DARK, heading=way)
            front = np.array([x, y]) + K.outward(way) * 0.135
            m.box((*(np.array([x, y]) + K.outward(way) * 0.13), z[i] + 0.3), (0.22, 0.02, 0.95), "wood", (0.24, 0.13, 0.07), heading=way, solid=False)
            K.paint(m, name, (*(front + K.outward(way) * 0.012), z[i] + 0.98), way, 0.2, K.DARK, "kai", vertical=True)


def _seats(m: K.Campus, x: float, y: float, z: float) -> None:
    """A round table of stone with stools."""
    m.lathe((x, y, z), [(0.22, 0), (0.14, 0.35), (0.5, 0.68), (0.52, 0.74), (0.0, 0.76)], "stone", (0.42, 0.42, 0.40), segments=16)
    for px, py in K.circle(x, y, 1.05, 5):
        m.lathe((px, py, z), [(0.14, 0), (0.19, 0.2), (0.14, 0.42), (0.0, 0.43)], "stone", (0.42, 0.42, 0.40), segments=10)


def _plaque(m: K.Campus, x: float, y: float, z: float, heading: float, words: str, size: float = 0.32) -> None:
    m.box((x, y, z), (size * (len(words) + 1.4), 0.06, size * 1.7), "wood", (0.012, 0.014, 0.022), heading=heading, solid=False)
    K.paint(m, words[::-1], (*(np.array([x, y]) + K.outward(heading) * 0.036), z + size * 0.35), heading, size, K.GOLD, "kai")


def _heart_pavilion(m: K.Campus, x: float, y: float) -> None:
    """寄梅亭 on the island: six brown posts below a low roof, with the board on the side of the bridge."""
    z = max(m.at(*K.circle(x, y, 3.4, 12).T).max(), m.at(x, y)) + 0.12
    K.slab(m, K.circle(x, y, 4.1, 24), z - 1.6, z, "cobble", (0.22, 0.21, 0.19))
    brown = (0.13, 0.035, 0.030)
    K.pavilion(m, x, y, z, 6, 3.1, 2.7, 3.9, 235, column=(0.16, 0.085, 0.075), column_radius=0.17, roof=("roof_tiles", (0.12, 0.055, 0.045)), over=0.55, beam=brown, curved=0.0)
    K.lid(m, K.circle(x, y, 2.9, 6, 90 - 235 + 30), z + 2.66, "plaster", K.WHITE, up=False, solid=False)
    _seats(m, x, y, z)
    p = np.array([x, y]) + K.outward(235) * 2.86
    _plaque(m, *p, z + 2.35, 235, "寄梅亭")
    ring = K.circle(x, y, 3.1, 6, 90 - 235 + 30)
    for i in (1, 2, 4, 5):  # benches between the posts, open towards the bridge
        a, b = ring[i - 1], ring[i]
        if abs((K.compass(a, b) - 235 + 180) % 360 - 180) > 40:
            m.beam((*(a * 0.93 + b * 0.07), z + 0.42), (*(a * 0.07 + b * 0.93), z + 0.42), 0.35, 0.08, "wood", brown)


def _octagon(m: K.Campus, x: float, y: float) -> None:
    """八角亭, 1976: a green roof with lifted corners on eight trunks, white beams and a white balustrade."""
    z = float(m.at(*K.circle(x, y, 4.2, 16).T).max()) + 0.35
    K.slab(m, K.circle(x, y, 4.2, 8, 22.5), z - 2.2, z, "stone_blocks", (0.40, 0.39, 0.36))
    green = ("roof_tiles", (0.06, 0.17, 0.085))
    K.pavilion(m, x, y, z, 8, 3.1, 3.0, 5.4, 0, column=(0.075, 0.048, 0.036), column_radius=0.17, roof=green, over=1.25, beam=K.WHITE, curved=0.85)
    ring = K.circle(x, y, 3.1, 8, 22.5)
    fence = K.circle(x, y, 3.95, 8, 22.5)
    gaps = (0, 4)  # the ways in lie to the east and to the west, along the path
    for i in range(8):
        a, b = ring[i - 1], ring[i]
        m.beam((*a, z + 2.35), (*b, z + 2.35), 0.14, 0.24, "plaster", K.WHITE, solid=False)
        if i in gaps:
            continue
        a, b = fence[i - 1], fence[i]
        for h in (0.35, 0.8):
            m.beam((*a, z + h), (*b, z + h), 0.12, 0.12, "plaster", K.WHITE)
        for t in (0.0, 0.33, 0.67):
            m.box((*(a + (b - a) * t), z), (0.15, 0.15, 0.95), "plaster", K.WHITE)
    _seats(m, x, y, z)
    p = np.array([x, y]) + K.outward(270) * 2.80
    _plaque(m, *p, z + 2.52, 270, "八極四秩", 0.26)
    for side in (-1, 1):  # low steps
        d = 4.2 * np.cos(np.pi / 8)
        K.stairs(m, x + side * (d - 0.05), y, 90 if side > 0 else 270, 1.9, z + 0.01, landing=0.4, cheeks=False)


def _yuning(m: K.Campus, x: float, y: float, water: float) -> None:
    """昱寧亭, 2023: dark timber under a hipped roof, half over the water of the island."""
    heading, w, d = 255.0, 5.4, 4.0
    z = max(water + 0.9, m.at(x, y) + 0.1)
    ring = K.rect(x, y, w + 1.0, d + 1.0, heading + 180)
    K.slab(m, ring, z - 0.3, z, "wood", K.PLANK)
    for px, py in ring * 0.86 + np.array([x, y]) * 0.14:
        K.slab(m, K.rect(px, py, 0.4, 0.4, heading), m.at(px, py) - 1.2, z - 0.28, "concrete", K.PALE)
    posts = K.rect(x, y, w, d, heading + 180)
    dark = (0.095, 0.030, 0.022)
    for px, py in posts:
        m.box((px, py, z), (0.2, 0.2, 2.5), "wood", dark, heading=heading)
    for a, b in zip(posts, np.roll(posts, -1, 0)):
        m.beam((*a, z + 2.45), (*b, z + 2.45), 0.14, 0.3, "wood", dark, solid=False)
    for a, b in list(zip(posts, np.roll(posts, -1, 0)))[:2] + [(posts[3], posts[0])]:  # open at the back
        for h in (0.45, 1.0):
            m.beam((*a, z + h), (*b, z + h), 0.08, 0.08, "wood", dark)
        for t in np.linspace(0.06, 0.94, 12):
            m.box((*(a + (b - a) * t), z + 0.05), (0.05, 0.05, 0.95), "wood", dark, heading=heading, solid=False)
    eaves = K.rect(x, y, w + 1.7, d + 1.7, heading + 180)
    u = K.rightward(heading) * (w - d) / 2
    ridge = np.array([np.array([x, y]) - u, np.array([x, y]) + u])
    lo, hi = z + 2.65, z + 3.95
    slate = ("roof_tiles", (0.085, 0.095, 0.105))
    near = lambda p: ridge[int(np.argmin(np.hypot(*(ridge - p).T)))]
    for a, b in zip(eaves, np.roll(eaves, -1, 0)):
        p, q = near(a), near(b)
        if np.allclose(p, q):
            m.add([(*a, lo), (*b, lo), (*p, hi)], [[0, 1, 2]], *slate)
        else:
            m.quad((*a, lo), (*b, lo), (*q, hi), (*p, hi), *slate)
    K.lid(m, eaves, lo - 0.02, "wood", dark, up=False, solid=False)
    p = np.array([x, y]) + K.outward(heading + 180) * (d / 2 + 0.1)
    _plaque(m, *p, z + 2.2, heading + 180, "昱寧亭", 0.24)
    back = np.array([x, y]) + K.outward(heading + 180) * (d / 2 + 0.5)
    K.stairs(m, *back, heading + 180, 2.0, z, "wood", K.PLANK, landing=0.4, cheeks=False)


def _square() -> tuple[np.ndarray, Polygon]:
    shore = K.curve([(15.5, 383.5), (20, 391), (28, 399.5), (39, 406), (50, 409), (62, 409.8)], 1.0)
    outer = K.curve([(0.5, 415), (7, 402), (13, 389), (15.5, 383.5)], 1.0)
    square = Polygon([*shore, (62, 421), (48, 420), (36, 417), (26, 411), (19, 403), (15, 397), (9, 407), (4, 417), *outer]).buffer(0)
    return shore, max(getattr(square, "geoms", [square]), key=lambda p: p.area)


def floors(add) -> None:
    add(_square()[1])


def _plaza(m: K.Campus) -> None:
    """The square on the northern shore: paving that looks like stacked cubes, and a terrace of timber along the water."""
    shore, square = _square()
    K.carpet(m, square, 0.05, "stone", (0.36, 0.355, 0.34))
    s = 1.15
    a, b = np.array([s * np.sqrt(3) / 2, s / 2]), np.array([-s * np.sqrt(3) / 2, s / 2])
    c = np.array([0.0, -s])
    x0, y0, x1, y1 = square.bounds
    tones = [((a, b), (0.56, 0.555, 0.54)), ((b, c), (0.17, 0.17, 0.17)), ((c, a), (0.05, 0.05, 0.052))]
    quads: dict = {t: [] for _, t in tones}
    for row in range(int((y1 - y0) / (1.5 * s)) + 2):
        for col in range(int((x1 - x0) / (np.sqrt(3) * s)) + 2):
            o = np.array([x0 + (col + 0.5 * (row % 2)) * np.sqrt(3) * s, y0 + row * 1.5 * s])
            if not square.contains(Point(o).buffer(s * 0.98)):
                continue
            for (p, q), tone in tones:
                quads[tone].append([o, o + p, o + p + q, o + q])
    for tone, group in quads.items():
        v = np.asarray(group).reshape(-1, 2)
        i = np.arange(0, len(v), 4)
        m.add(np.c_[v, m.at(*v.T) + 0.065], np.concatenate([np.c_[i, i + 1, i + 2], np.c_[i, i + 2, i + 3]]), "stone", tone)
    side = K.sideways(shore)
    ground = m.at(*(shore + side * 1.2).T)
    z = np.maximum(gaussian_filter1d(ground, 3), ground) + 0.08
    _deck(m, shore - side * 0.4, z, 3.4, "wood", K.PLANK, 1.4)
    line = shore - side * 1.95
    K.posts(m, line, z, 1.8, 0.09, 1.0, "wood", HANDRAIL, sink=0.2)
    K.tube(m, np.c_[line, z + 1.0], 0.05, "wood", HANDRAIL, solid=True)
    K.tube(m, np.c_[line, z + 0.55], 0.03, "wood", HANDRAIL)
    for i in range(6, len(shore) - 4, 9):
        p = shore[i] + side[i] * 2.4
        ahead = shore[i + 1] - shore[i]
        m.stamp(K.bench(), [(*p, m.at(*p) + 0.05)], -np.degrees(np.arctan2(ahead[1], ahead[0])))


def _piers(m: K.Campus, water: float) -> None:
    """進步碼頭, shaped like a double cross, and the small landing 來于翠堤 on the opposite shore."""
    deck = water + FREEBOARD
    line = K.along(PIER, 0.8)
    z = _lie(m, line, deck, 1.5)
    _deck(m, line, z, 1.8, "wood", K.PLANK)
    side = K.sideways(line)
    for s in (-1, 1):
        _walk_railing(m, line + side * s * 0.85, z, -s)
    middle, heading = np.array([18.6, 359.6]), 42.0
    u, v = K.outward(heading), K.rightward(heading)
    parts = [(0, 0, 3.2, 13.0), (0, -4.6, 9.0, 3.0), (0, 0.2, 9.6, 2.6), (0, 4.9, 9.0, 3.0)]
    shape = None
    for s, t, w, d in parts:
        piece = Polygon(K.rect(*(middle + v * s + u * t), w, d, heading))
        shape = piece if shape is None else shape.union(piece)
    K.slab(m, shape, deck - 0.3, deck, "wood", (0.27, 0.20, 0.15))
    for x, y in K.along(np.asarray(shape.exterior.coords), 4.0):
        m.lathe((x, y, m.at(x, y) - 0.8), [(0.12, 0), (0.12, deck - 0.2 - m.at(x, y) + 0.8)], "concrete", K.CONCRETE, segments=8, solid=False)
        m.lathe((x, y, deck), [(0.07, 0), (0.07, 0.35), (0.09, 0.4), (0.0, 0.45)], "wood", HANDRAIL, segments=8, solid=False)
    x, y = 133.0, 401.5
    z = _lie(m, K.along([(136, 407), (x, y), (131, 398)], 0.8), deck, 1.5)
    _deck(m, K.along([(136, 407), (x, y), (131, 398)], 0.8), z, 3.2, "wood", (0.27, 0.20, 0.15))


def _shore_lamps(m: K.Campus, features: list[dict], lake: Polygon) -> None:
    near, roads = lake.buffer(22), Roads(features)
    for f in features:
        if f["kind"] != "highway" or f["shape"] != "line" or f["type"] not in ("footway", "path") or f["tags"].get("bridge"):
            continue
        line = LineString(m.points(f))
        if line.length < 14 or not near.contains(line.interpolate(0.5, normalized=True)):
            continue
        fine = K.along(m.points(f), 1.0)
        side = K.sideways(fine)
        spots = [fine[i] + side[i] * 1.6 for i in range(7, len(fine) - 3, 15)]
        spots = [p for p in spots if not lake.buffer(0.5).contains(Point(p)) and not roads.cover(m.scene(p))]
        if spots:
            m.stamp(K.bollard_lamp(), [(*p, m.at(*p) - 0.05) for p in spots])


def pond(m: K.Campus, shape: Polygon, water: float, name, features=()) -> None:
    K.lid(m, shape.buffer(1.2), water, "water", K.WATER, solid=False)
    if name in LOTUS:
        _lotus(m, shape, water)
        _winter(m, shape, water)
        return
    edge = K.along(np.asarray(shape.buffer(0.6).exterior.coords), 1.6)
    turn = np.random.default_rng(len(edge))
    spots, headings = np.c_[edge + turn.uniform(-0.25, 0.25, edge.shape), np.full(len(edge), water)], turn.uniform(0, 360, len(edge))
    roads = Roads(features)  # over the bridges between two ponds
    free = np.array([not roads.cover(m.scene(p[:2])) for p in spots])
    spots, headings = spots[free], headings[free]
    for k in range(5):
        m.stamp(_boulder(k), spots[k::5], headings[k::5], 0.75 + 0.13 * k)


def _boulder(seed: int) -> Mesh:
    """A rough stone, half in the ground: what a dozen planes leave of a ball, with worn edges."""
    m, turn = Mesh(), np.random.default_rng(seed)
    n, rings = 8, 4  # there are eight hundred of them
    a, h = np.arange(n) * 2 * np.pi / n, np.linspace(-0.7, 1.45, rings)
    way = np.stack([np.cos(h)[:, None] * np.cos(a), np.cos(h)[:, None] * np.sin(a), np.repeat(np.sin(h)[:, None], n, 1)], -1).reshape(-1, 3)
    cut = turn.normal(size=(12, 3))
    cut /= np.linalg.norm(cut, axis=1)[:, None]
    near = turn.uniform(0.34, 0.52, 12)
    far = (np.maximum(way @ cut.T, 0) / near) ** 9
    r = (far.sum(1) + 1e-4) ** (-1 / 9)
    r *= 1 + 0.035 * np.sin(way @ turn.normal(0, 7, 3) + 1.3) + 0.02 * np.sin(way @ turn.normal(0, 15, 3))
    v = way * r[:, None] * (1.0, 0.82, 0.78)
    k = (np.arange(rings - 1)[:, None] * n + np.arange(n)).ravel()
    on = (np.arange(rings - 1)[:, None] * n + (np.arange(n) + 1) % n).ravel()
    top = n * (rings - 1)
    faces = np.concatenate([np.c_[k, on, on + n], np.c_[k, on + n, k + n], np.c_[top + np.arange(1, n - 1), top + np.arange(2, n), np.full(n - 2, top)]])
    m.add(v, faces, "rock", (0.20, 0.19, 0.175), smooth=True)
    return m


def _leaf(seed: int, kind: str, dress: str = "lotus") -> Mesh:
    """A lotus leaf about its stalk. pad: swims, with a slit. up: a wide bowl above the water. old: brown and hanging. dress: lotus or lotus_dry, see models.gd."""
    m, turn = Mesh(), np.random.default_rng(seed)
    n = 11
    slit = 0.16 if kind == "pad" else 0.0
    a = np.linspace(slit, 2 * np.pi - slit, n) if slit else np.arange(n) * 2 * np.pi / n
    p, q = turn.uniform(0, 6.3, 2)
    wave = lambda r: r * (0.030 * np.sin(3 * a + p) + 0.022 * np.sin(5 * a + q))
    # Keep the wavy outline and the slit. The inner ring was within millimetres of this fan.
    rise = {"pad": 0.022, "up": 0.085, "old": -0.17}[kind]
    rim = np.c_[(1 + 0.04 * np.sin(4 * a + q)) * np.cos(a), np.sin(a), rise + wave(1.0) * (0.35 if kind == "pad" else 1.0)]
    v = np.vstack([np.zeros(3), rim])
    last = n - 1 if slit else n
    i, j = np.arange(last), (np.arange(last) + 1) % n
    faces = np.c_[np.zeros(last, int), 1 + i, 1 + j]
    fresh = [(0.050, 0.105, 0.045), (0.060, 0.125, 0.045), (0.042, 0.088, 0.040), (0.085, 0.120, 0.040)][seed % 4]
    colour = (0.10, 0.070, 0.035) if kind == "old" else fresh
    if kind != "pad":  # it leans on its stalk, so one sees some from below
        v = v + np.c_[np.zeros((len(v), 2)), v[:, 0] * turn.uniform(0.12, 0.38)]
        under = v - (0, 0, 0.006)
        m.add(under, np.c_[np.zeros(n, int), 1 + j, 1 + i], dress, tuple(1.5 * c for c in colour), solid=False, smooth=True)
    m.add(v, faces, dress, colour, solid=False, smooth=True)
    return m


def _withered(seed: int) -> Mesh:
    """What is left of the lotus in winter: some thirty stalks, red-brown, most of them broken, with their tips in the water, and rags of leaves. About 2 m wide."""
    m, turn = Mesh(), np.random.default_rng(60 + seed)
    n = 30
    foot = turn.normal(0, 0.85, (n, 2))
    way, lean = turn.uniform(0, 2 * np.pi, n), turn.uniform(0.25, 1.05, n)
    out = np.c_[np.cos(way), np.sin(way)]
    high, whole = turn.uniform(0.12, 0.50, n), turn.random(n) < 0.18
    bend = np.c_[foot + out * (high * np.tan(lean))[:, None], high]
    far = turn.uniform(0.25, 0.75, n)
    tip = np.where(whole[:, None], bend * (1, 1, 1.25), np.c_[bend[:, :2] + (out * np.cos(turn.normal(0, 0.8, n))[:, None] + out[:, ::-1] * (-1, 1) * turn.normal(0, 0.6, n)[:, None]) * far[:, None], turn.uniform(-0.04, 0.10, n)])
    root = np.c_[foot, np.full(n, -0.10)]
    for i in range(n):
        colour = ((0.190, 0.072, 0.045), (0.140, 0.055, 0.036), (0.230, 0.125, 0.075))[int(turn.choice(3, p=(0.5, 0.3, 0.2)))]
        for a, b in ((bend[i], root[i]), (bend[i], tip[i])):  # taper from the bend toward the water
            along = (b - a) / max(np.linalg.norm(b - a), 1e-6)
            side = np.cross(along, (0, 0, 1.0))
            side *= 0.019 / max(np.linalg.norm(side), 1e-6)
            top = np.cross(side, along)
            m.add([a - side, a + top, a + side, b], [[0, 1, 3], [1, 2, 3]], "lotus_dry", colour, solid=False)
    for i in np.flatnonzero(turn.random(n) < 0.3):  # a crumpled leaf hangs from the bend
        way, long, wide = turn.uniform(0, 2 * np.pi), turn.uniform(0.10, 0.22), turn.uniform(0.05, 0.10)
        out, across = np.array([np.cos(way), np.sin(way), 0]), np.array([-np.sin(way), np.cos(way), 0])
        v = bend[i] + np.array([-across * wide * 0.4, across * wide * 0.4, out * 0.05 + across * wide - (0, 0, long * 0.6), out * 0.05 - across * wide - (0, 0, long * 0.6), -out * 0.02 - (0, 0, long)])
        for faces in ([[0, 1, 2], [0, 2, 3], [3, 2, 4]], [[2, 1, 0], [3, 2, 0], [4, 2, 3]]):
            m.add(v, faces, "lotus_dry", (0.150, 0.080, 0.045), solid=False)
    return m


def _winter(m: K.Campus, shape: Polygon, water: float) -> None:
    """From late autumn on: thickets of broken stalks over two thirds of the pond, a few pads that still swim."""
    turn = np.random.default_rng(8)
    x0, y0, x1, y1 = shape.bounds
    inside = lambda q: np.array([p for p in q if shape.contains(Point(p))])
    gx, gy = np.meshgrid(np.arange(x0, x1, 1.9), np.arange(y0, y1, 1.9))
    spots = np.c_[gx.ravel(), gy.ravel()] + turn.uniform(-0.8, 0.8, (gx.size, 2))
    p = turn.uniform(0, 6.3, 3)
    clear = np.sin(spots[:, 0] * 0.21 + p[0]) + np.sin(spots[:, 1] * 0.26 + p[1]) + np.sin((spots[:, 0] + spots[:, 1]) * 0.42 + p[2])
    spots = inside(spots[clear + turn.normal(0, 0.5, len(spots)) < 0.75])  # here and there open water is left
    for k in range(5):
        mine = spots[k::5]
        m.stamp(_withered(k), np.c_[mine, np.full(len(mine), water)], turn.uniform(0, 360, len(mine)), 0.85 + 0.1 * k)
    pads = inside(turn.uniform((x0, y0), (x1, y1), (70, 2)))
    for k in range(3):
        m.stamp(_leaf((0, 3, 9)[k], "pad", "lotus_dry"), np.c_[pads[k::3], np.full(len(pads[k::3]), water + 0.012 + 0.004 * k)], turn.uniform(0, 360, len(pads[k::3])), (0.13, 0.17, 0.11)[k])


def _lotus(m: K.Campus, shape: Polygon, water: float) -> None:
    """Lotus stands in crowds, the leaves above one another; between them pads swim, and here and there a flower."""
    turn = np.random.default_rng(3)
    x0, y0, x1, y1 = shape.bounds
    inside = lambda q: np.array([p for p in q if shape.contains(Point(p))])
    crowds = inside(turn.uniform((x0, y0), (x1, y1), (60, 2)))[:13]
    stands = inside(np.concatenate([c + turn.normal(0, turn.uniform(1.6, 3.4), (46, 2)) for c in crowds]))
    swims = inside(np.concatenate([turn.uniform((x0, y0), (x1, y1), (150, 2)), *(c + turn.normal(0, 4.2, (14, 2)) for c in crowds)]))
    high = water + turn.uniform(0.18, 0.85, len(stands)) * turn.uniform(0.6, 1.0, len(stands))
    kind = turn.random(len(stands))
    for k in range(4):
        m.stamp(_leaf(k, "pad"), np.c_[swims[k::4], np.full(len(swims[k::4]), water + 0.012 + 0.004 * k)], turn.uniform(0, 360, len(swims[k::4])), (0.16, 0.24, 0.30, 0.20)[k])
        chosen = np.flatnonzero((kind >= 0.09) & (np.arange(len(stands)) % 4 == k))
        m.stamp(_leaf(4 + k, "up"), np.c_[stands[chosen], high[chosen]], turn.uniform(0, 360, len(chosen)), (0.24, 0.31, 0.27, 0.20)[k])
    old = np.flatnonzero(kind < 0.09)
    m.stamp(_leaf(9, "old"), np.c_[stands[old], high[old]], turn.uniform(0, 360, len(old)), 0.22)
    stalk = Mesh()
    ring = lambda z: np.array([(0.006 * np.cos(t), 0.006 * np.sin(t), z) for t in np.arange(3) * 2.094])
    i = np.arange(3)
    stalk.add(np.concatenate([ring(-1.0), ring(0.0)]), np.concatenate([np.c_[i, (i + 1) % 3, (i + 1) % 3 + 3], np.c_[i, (i + 1) % 3 + 3, i + 3]]), "lotus", (0.07, 0.10, 0.04), solid=False)
    m.stamp(stalk, np.c_[stands, high])
    flower = Mesh()
    for tilt, count, long, start in ((0.45, 6, 0.10, 0.0), (0.95, 7, 0.115, 0.4)):
        for t in start + np.arange(count) * 2 * np.pi / count:
            out, side, up = np.array([np.cos(t) * np.sin(tilt), np.sin(t) * np.sin(tilt), np.cos(tilt)]), np.array([-np.sin(t), np.cos(t), 0.0]), np.array([0, 0, 0.012])
            v = np.array([(0, 0, 0), out * 0.5 * long + side * 0.028, out * long + up, out * 0.5 * long - side * 0.028])
            for faces in ([[0, 1, 2], [0, 2, 3]], [[2, 1, 0], [3, 2, 0]]):
                flower.add(v, faces, "lotus", (0.62, 0.30, 0.36), solid=False)
    flower.lathe((0, 0, 0), [(0.0, 0.0), (0.012, 0.015), (0.020, 0.040), (0.0, 0.042)], "lotus", (0.42, 0.36, 0.06), segments=7, solid=False)
    some = turn.permutation(len(stands))[:26]
    blooms = np.c_[stands[some] + 0.12, high[some] + turn.uniform(0.10, 0.30, len(some))]
    m.stamp(flower, blooms, turn.uniform(0, 360, len(some)), 1.1)
    m.stamp(stalk, blooms)


def _red_bridge(m: K.Campus, feature: dict, water: float) -> None:
    """小紅橋 over 昆明湖: dark planks between pale steel rails that end in tall rounded posts."""
    line = K.along(m.points(feature), 0.8)
    t = np.linspace(0, 1, len(line))
    a, b = m.at(*line[0]) + 0.06, m.at(*line[-1]) + 0.06
    z = np.maximum(a + (b - a) * t, water + 0.8) + 0.5 * np.sin(np.pi * t)
    z[0], z[-1] = a, b
    _deck(m, line, z, 2.0, "wood", (0.13, 0.09, 0.07), 0.3)
    _supports(m, line, z, 2.0, 8)
    side = K.sideways(line)
    pale = (0.42, 0.40, 0.36)
    for s in (-1, 1):
        edge = line + side * s * 0.98
        K.posts(m, edge, z, 1.8, 0.1, 1.1, "painted_metal", pale, sink=0.3)
        for h in (0.35, 0.7, 1.08):
            K.tube(m, np.c_[edge, z + h], 0.045, "painted_metal", pale, sides=4, solid=h > 1)
        for i in (0, -1):
            x, y = line[i] + side[i] * s * 1.1
            m.lathe((x, y, z[i] - 0.4), [(0.17, 0), (0.17, 1.7), (0.10, 1.85), (0.0, 1.9)], "painted_metal", pale, segments=10)


def build(m: K.Campus, features: list[dict]) -> None:
    small = {name: water for _, water, _, name in ponds(m, features)}
    for shape, _, _, name in ponds(m, features):
        pond(m, shape, surface(m, shape), name, features)
    red = _find(m, features, RED)
    if red and "昆明湖" in small:
        shape = next(s for s, _, _, n in ponds(m, features) if n == "昆明湖")
        _red_bridge(m, red, surface(m, shape))
    f = _find(m, features, "成功湖", "natural")
    if f is None:
        return
    lake = m.shape(f)
    water = level(m, lake)
    walk, heart, strait = (_find(m, features, n) for n in (WALK, HEART, STRAIT))
    if walk:
        _walk(m, walk, water)
    if heart:
        _log_bridge(m, m.points(heart), HEART, 0.55, water, 2.5)
    if strait:
        _log_bridge(m, m.points(strait), STRAIT, 0.75, water, 2.2)
    _heart_pavilion(m, 62.0, 341.0)
    _octagon(m, 116.0, 414.0)
    _yuning(m, 196.0, 338.0, water)
    _plaza(m)
    _piers(m, water)
    _shore_lamps(m, features, lake)


def surface(m: K.Campus, shape: Polygon) -> float:
    """Height of the water once site() has levelled the bank."""
    return float(np.median(m.at(*np.asarray(shape.buffer(1.5).exterior.segmentize(3).coords)[:, :2].T))) - 0.3
