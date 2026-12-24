"""The market of Zhudong: halls of sheet metal inside a ring of shop houses, stalls under awnings along 仁愛路, and the Catholic church on its corner.

Outlines and heights of the houses and halls come from the national survey of buildings, the lanes and the church from
the map. The front of the church, the stalls and the colours were read from photos. The halls stand open so that one
can walk between the stalls; how the stalls are placed inside is made up.
"""

from __future__ import annotations

import numpy as np
from shapely.geometry import LineString, Polygon, box
from shapely.ops import unary_union

from ..mesh import Mesh
from . import _county_south as S
from . import _county_south_houses as houses
from . import _hsinchu_parts as H
from ._hsinchu_parts import tone

NAME = "竹東中央市場"
POSITION = (24.73750, 121.09120)
VIEW = ((24.73778, 121.09075), (24.73735, 121.09070))
FLOODLIGHT = 0.1
SOURCES = [
    H.OSM,
    S.SURVEY,
    {"source": "竹東中央市場：約 600 攤、竹東客家市場的紅字遮棚", "license": "facts only", "credit": "yam 旅遊、聯合報", "url": "https://travel.yam.com/article/121386"},
    {"source": "竹東天主堂與市場街景照片（比例與顏色，只供觀看）", "license": "facts only", "credit": "yam 旅遊、工商時報", "url": "https://travel.yam.com/article/121386"},
]
CHURCH = [(24.736789, 121.090823), (24.736777, 121.09114), (24.736853, 121.091143), (24.736885, 121.091114), (24.736894, 121.090875), (24.736868, 121.090827)]
WORDS = ["牛肉麵", "客家粄條", "米苔目", "蔥油餅", "鮮魚", "豬肉舖", "水果行", "南北雜貨", "菜包", "黑糖包", "青草茶", "服飾", "花布", "五金行", "鞋店", "素食", "炸粿", "鹹湯圓", "糯米飯", "魷魚羹", "滷味", "醬菜", "菸酒行", "香舖"]
SIGNS = ["", "牛肉麵", "", "粄條", "", "百貨", "", "藥局", "", "眼鏡", ""]
STREETS = ("仁愛路", "商華街")
LANES = ("仁愛路310巷", "仁愛路330巷")
PINK_GREY, SLAB, BLOCK_YELLOW, GREEN = tone("#b5a7a8"), tone("#6d4b48"), tone("#c9a660"), tone("#3a7d6c")
SHEET = [tone(c) for c in ("#7f9793", "#8d8f8c", "#6c8a7c", "#97a0a4")]
CANVAS = [tone(c, 0.8) for c in ("#2f7a58", "#2f7a58", "#d08a3a", "#3c5f9a", "#b23a34")]
claim = H.Claim()


def _rows(frame, table) -> list[tuple[float, np.ndarray]]:
    base, rows = table
    return [(height, S.ring(frame, np.asarray(base) + np.asarray(points) * 1e-6)) for height, points in rows]


def _church_ring(frame, features) -> np.ndarray:
    found = S.find(features, "竹東天主堂", np.array(frame.to_local(24.73684, 121.09098)), 40)
    ring = np.asarray(found["points"], float)[:, :2] if found else S.ring(frame, CHURCH)
    return ring[:-1] if np.allclose(ring[0], ring[-1]) else ring


def site(frame, ground, features) -> list[dict]:
    hall = S.find(features, "中央市場", np.array(frame.to_local(*POSITION)), 60)
    claim.set(*(Polygon(p).buffer(0.2) for table in (houses.ZHUDONG, houses.MARKET) for _, p in _rows(frame, table)), Polygon(_church_ring(frame, features)).buffer(0.5), *([Polygon(hall["points"]).buffer(0.2)] if hall else []))
    return []


def replaces(feature: dict) -> bool:
    return claim.holds(feature)


# --- houses, stalls, halls -------------------------------------------------------------------------------------

def _booth(mesh: Mesh, ground, outline: np.ndarray, height: float, seed: int, words: str) -> None:
    """A low eating place of the market: a kitchen of steel behind a counter, a big board, a canvas roof over the guests."""
    a, b = outline[0], outline[1]
    w = float(np.hypot(*(b - a)))
    out = np.array([b[1] - a[1], a[0] - b[0]]) / w
    if Polygon(outline).buffer(0).contains(H.spot(*((a + b) / 2 + out * 0.3))):
        out = -out
    mid = (a + b) / 2
    z = float(ground(*(mid + out * 0.8))) + 0.05
    m = H.Placed(mesh, *mid, z, float(np.degrees(np.arctan2(*out))))
    d = float(max(np.abs(m.local(outline[:, 0], outline[:, 1])[:, 1])))
    pick = S.Pick(seed)
    x0, x1 = -w / 2, w / 2
    H.block(m, x0, x1, 0.0, d, -0.8, 0.02, "concrete", tone("#8f8a80"))
    H.blocks(m, [(x0, x0 + 0.1, 0.1, d, 0, height - 0.5), (x1 - 0.1, x1, 0.1, d, 0, height - 0.5), (x0, x1, d * 0.6, d * 0.6 + 0.1, 0, height - 0.5)], "painted_metal", tone("#b9b9b0"))
    H.block(m, x0 + 0.1, x1 - 0.1, d * 0.6 - 0.05, d * 0.6, 0.9, 2.4, "painted_metal", pick.of([tone(c, 0.8) for c in ("#c9b98f", "#b23a34", "#d8d5ca", "#7f9aa0")]), solid=False)
    shade = pick.of(SHEET)
    m.quad((x0, -0.4, height - 0.55), (x1, -0.4, height - 0.55), (x1, d, height), (x0, d, height), "roof_metal", shade)
    m.quad((x0, d, height - 0.05), (x1, d, height - 0.05), (x1, -0.4, height - 0.6), (x0, -0.4, height - 0.6), "roof_metal", shade)
    board, ink = pick.of(S.BOARDS)
    H.block(m, x0 + 0.05, x1 - 0.05, -0.42, -0.34, height - 1.35, height - 0.55, "floodlit", board, bottom=True, solid=False)
    size = min(0.52, (w - 0.8) / len(words) / 1.1)
    S.letters(S.Lit(m), words, 0.0, -0.43, height - 0.95 - size * 0.45, size, ink, width=min(w - 0.6, size * 1.4 * len(words)))
    S.awning(m, x0 + 0.05, x1 - 0.05, height - 1.35, pick(1.6, 2.3), pick.of(CANVAS), 0.45)
    side = 1 if pick(0, 1) < 0.5 else -1
    p, q = sorted((side * (w / 2 - 0.2), side * 0.7))
    H.block(m, p, q, 0.15, 0.85, 0.0, 0.85, "painted_metal", tone("#b9bdbd"))
    H.block(m, p, q, 0.12, 0.15, 0.1, 0.82, "painted_metal", pick.of(S.CLOTHS), solid=False)
    for x in np.arange(p + 0.35, q - 0.2, 0.7):  # pots and trays
        m.lathe((x, 0.5, 0.85), [(0.24, 0.0), (0.26, pick(0.08, 0.32)), (0.0, 0.1)], "painted_metal", S.STEEL, segments=10, solid=False)
    x = -side * w * 0.22  # a table with stools
    H.block(m, x - 0.5, x + 0.5, 0.4, 1.1, 0.72, 0.76, "painted_metal", tone("#c9c5b5"), bottom=True)
    H.block(m, x - 0.04, x + 0.04, 0.7, 0.8, 0.0, 0.72, "painted_metal", S.IRON)
    H.blocks(m, [(x + u - 0.15, x + u + 0.15, v - 0.15, v + 0.15, 0.0, 0.44) for u in (-0.3, 0.3) for v in (0.2, 1.35)], "painted_metal", tone("#b23a34", 0.8))
    for x in (x0 + w * 0.25, x0 + w * 0.75):
        m.lathe((x, 0.3, height - 1.25), [(0.0, 0.0), (0.09, 0.04), (0.10, 0.12), (0.03, 0.2)], "lamp", tone("#ffd79a", 0.9), segments=6, solid=False)
        H.block(m, x - 0.007, x + 0.007, 0.293, 0.307, height - 1.07, height - 0.4, "painted_metal", S.IRON, solid=False)


def _hall(mesh: Mesh, ground, outline: np.ndarray, height: float, seed: int) -> None:
    """A market hall: steel posts, a low roof of sheet metal with a raised light, rows of stalls below."""
    shape = Polygon(outline).buffer(0)
    pick = S.Pick(seed)
    z = float(np.median(ground(outline[:, 0], outline[:, 1])))
    steel, shade = tone("#7d8a86"), SHEET[seed % len(SHEET)]
    edge = shape.buffer(-0.35)
    line = np.array(edge.exterior.segmentize(5.0).coords)[:-1]
    for x, y in line:
        mesh.box((x, y, z + height / 2 - 0.6), (0.18, 0.18, height + 0.2), "painted_metal", steel)
    H.slab(mesh, shape.buffer(0.35), z + height - 0.42, z + height - 0.3, "roof_metal", shade, bottom=True)
    H.slab(mesh, shape.buffer(0.35).difference(shape.buffer(0.05)), z + height - 0.95, z + height - 0.42, "painted_metal", tone("#4f7f74"), bottom=True, solid=False)
    m = H.plot(shape, 271.0).placed(mesh, z)
    local = Polygon(m.local(outline[:, 0], outline[:, 1])).buffer(0)
    x0, y0, x1, y1 = local.bounds
    core = local.buffer(-2.6)
    if not core.is_empty and x1 - x0 > 9:  # the raised strip that lets light in
        c = local.representative_point()
        a = box(c.x - 1.3, y0 + 2.5, c.x + 1.3, y1 - 2.5).intersection(core)
        if a.area > 8:
            p, q, r, s = a.bounds
            H.block(m, p, r, q, s, height - 0.35, height + 0.35, "glass", (0.3, 0.33, 0.33), solid=False)
            S.gable(m, p, r, q, s, height + 0.35, 0.4, shade, None, 0.4, 0.3, along_x=False, ridge=None, surface="roof_metal")
    inside = local.buffer(-0.9)
    for y in np.arange(y0 + 1.0, y1 - 1.2, 3.3):  # rows of tables, lanes of about two metres between them
        for x in np.arange(x0 + 0.9, x1 - 2.4, 2.75):
            table = box(x, y, x + 2.3, y + 1.15)
            if not inside.contains(table):
                continue
            S.stall(m, x, x + 2.3, y, y + 1.15, pick, step=0.55)
            if pick(0, 1) < 0.6:
                H.blocks(m, [(x + 0.02, x + 0.06, y + 0.55, y + 0.59, 0.8, 2.3), (x + 2.24, x + 2.28, y + 0.55, y + 0.59, 0.8, 2.3)], "painted_metal", S.STEEL, solid=False)
                board, ink = pick.of(S.BOARDS)
                words = pick.of(WORDS)
                H.block(m, x, x + 2.3, y + 0.53, y + 0.61, 2.25, 2.7, "painted_metal", board, bottom=True, solid=False)
                S.letters(m, words, x + 1.15, y + 0.52, 2.32, 0.3, ink)
            m.lathe((x + 1.15, y + 0.4, 2.0), [(0.0, 0.0), (0.09, 0.04), (0.11, 0.12), (0.03, 0.2)], "lamp", tone("#ffcf8a", 0.9), segments=6, solid=False)
            H.block(m, x + 1.143, x + 1.157, y + 0.393, y + 0.407, 2.18, height - 0.4, "painted_metal", S.IRON, solid=False)


def _body(mesh: Mesh, ground, outline: np.ndarray, height: float, seed: int) -> None:
    """A house behind the first row, of which only the upper floors are seen."""
    surface, wall = S.Pick(seed).of(S.FRONTS)
    z = np.asarray(ground(outline[:, 0], outline[:, 1]), float)
    mesh.prism(outline, float(z.min()) - 0.8, float(np.median(z)) + height, surface, wall, top="concrete", top_colour=tone("#8f8b82"))


def _lane_roofs(mesh: Mesh, ground, line: LineString, seed: int) -> None:
    """Canvas from both sides over a lane between the stalls."""
    pick = S.Pick(seed)
    p = np.array(line.coords)
    for a, b in zip(p[:-1], p[1:]):
        length = float(np.hypot(*(b - a)))
        if length < 6:
            continue
        at, _ = H.between(mesh, a, b)
        for i, x in enumerate(np.arange(0.5, length - 3.5, 3.6)):
            z = float(ground(*(a + (b - a) * (x + 1.6) / length)))
            tall = 3.25 + 0.25 * (i % 2)
            shade = pick.of(CANVAS)
            at.add([(x, -1.7, z + tall - 0.5), (x + 3.3, -1.7, z + tall - 0.5), (x + 3.3, 0.0, z + tall), (x, 0.0, z + tall), (x, 1.7, z + tall - 0.5), (x + 3.3, 1.7, z + tall - 0.5)],
                   [[0, 1, 2], [0, 2, 3], [3, 2, 5], [3, 5, 4], [2, 1, 0], [3, 2, 0], [5, 2, 3], [4, 5, 3]], "painted_metal", shade, solid=False)
            H.blocks(at, [(x + 0.02, x + 0.07, y - 0.025, y + 0.025, z - 0.1, z + tall - 0.5) for y in (-1.68, 1.68)], "painted_metal", S.STEEL, solid=False)


def _entrance(mesh: Mesh, frame, ground) -> None:
    """The canvas with six red letters over the lane that leads from 仁愛路 into the halls."""
    x, y = frame.to_local(24.73727, 121.09082)
    m = H.Placed(mesh, float(x), float(y), float(ground(x, y)), 272.0)
    H.blocks(m, [(a - 0.06, a + 0.06, -0.06, 0.06, -0.5, 3.6) for a in (-2.4, 2.4)], "painted_metal", S.STEEL)
    m.quad((-2.6, -1.1, 3.35), (2.6, -1.1, 3.35), (2.6, 0.6, 4.1), (-2.6, 0.6, 4.1), "painted_metal", tone("#dedbd0", 0.85), solid=False)
    m.quad((-2.6, 0.6, 4.08), (2.6, 0.6, 4.08), (2.6, -1.1, 3.33), (-2.6, -1.1, 3.33), "painted_metal", tone("#a9a69c"), solid=False)
    H.block(m, -2.6, 2.6, -1.14, -1.08, 2.65, 3.37, "painted_metal", tone("#e6e2d6", 0.9), bottom=True, solid=False)
    S.letters(m, "竹東客家市場", 0.0, -1.15, 2.76, 0.52, tone("#c4281e", 0.95), width=4.4)


# --- the church ------------------------------------------------------------------------------------------------

def _breeze(m, x0: float, x1: float, z0: float, z1: float, y: float) -> None:
    """A field of pierced yellow blocks."""
    H.block(m, x0, x1, y, y + 0.05, z0, z1, "concrete", tone("#6d5a3c"), solid=False)
    nx, nz = max(1, round((x1 - x0) / 0.3)), max(1, round((z1 - z0) / 0.3))
    u, v = (x1 - x0) / nx, (z1 - z0) / nz
    rows = [(x0 + i * u - 0.035, x0 + i * u + 0.035, y - 0.05, y, z0, z1) for i in range(nx + 1)] + [(x0, x1, y - 0.05, y, z0 + k * v - 0.035, z0 + k * v + 0.035) for k in range(nz + 1)]
    rows += [(x0 + (i + 0.5) * u - 0.05, x0 + (i + 0.5) * u + 0.05, y - 0.04, y, z0 + (k + 0.5) * v - 0.05, z0 + (k + 0.5) * v + 0.05) for i in range(nx) for k in range(nz)]
    H.blocks(m, rows, "concrete", BLOCK_YELLOW, bottom=True, solid=False)


def _church(mesh: Mesh, ground, ring: np.ndarray) -> None:
    """Three floors round a cut corner: a cross with 天主堂 in a field of pierced blocks, above it the tablet 萬有真原."""
    shape = Polygon(ring)
    ring = ring if shape.exterior.is_ccw else ring[::-1]
    z = float(np.median(ground(ring[:, 0], ring[:, 1])))
    top = 10.1
    n = len(ring)
    for i in range(n):
        a, b = ring[i], ring[(i + 1) % n]
        w = float(np.hypot(*(b - a)))
        out = np.array([b[1] - a[1], a[0] - b[0]]) / w
        heading = float(np.degrees(np.arctan2(*out)) % 360)
        m = H.Placed(mesh, *((a + b) / 2), z, heading)
        half = w / 2
        corner = 280 < heading < 345
        near = lambda q: abs((heading - q + 180) % 360 - 180) < 30
        holes = []
        if corner:
            s = min(1.45, half - 0.5)
            holes = [H.opening(x, 3.75, 0.95, 2.45) for x in (-s - 0.42, s + 0.42)]
        elif near(272):  # the short side towards 仁愛路: words and a dove
            holes = [H.opening(half - 1.1 - 2.6 * k, 7.3, 1.0, 1.7) for k in range(int((w - 1) / 2.6))]
        else:
            count = int((w - 1.0) / 2.5)
            holes = [H.opening(-half + (k + 0.5) * w / max(count, 1) + s * 0.42, z0, 0.7, tall) for k in range(count) for s in (-1, 1) for z0, tall in ((3.8, 2.3), (7.2, 1.9))]
        front = corner or near(2) or near(45)
        doors = [H.opening(-half + (k + 0.5) * w / max(int(w / 3.4), 1), 0.0 if k % 3 == 1 else 0.9, 2.2, 2.6 if k % 3 == 1 else 1.7) for k in range(max(int(w / 3.4), 1))] if front and w > 4 else []
        H.wall(m, (-half, -0.8, half, top), holes, "concrete", PINK_GREY, reveal=0.15, bars=(2, 4), frame=tone("#d9dbd8"), pane=(0.16, 0.22, 0.26))
        for door in doors:
            p, q, r, s = door.bounds
            H.block(m, p, r, -0.04, 0.0, q, s, "glass", S.GLASS, bottom=True, solid=False)
            H.blocks(m, [(p + (r - p) * k / 3 - 0.03, p + (r - p) * k / 3 + 0.03, -0.07, -0.03, q, s) for k in range(4)] + [(p, r, -0.07, -0.03, s - 0.03, s + 0.05)], "painted_metal", tone("#8f9190"), bottom=True, solid=False)
        for k in range(int(w / 2.5) + 1):  # ribs between the windows
            x = -half + k * w / max(int(w / 2.5), 1)
            if not corner and not near(272):
                H.block(m, x - 0.1, x + 0.1, -0.1, 0.0, 3.5, 9.7, "concrete", tone("#a59a9b"), solid=False)
        if corner:
            _breeze(m, -1.45, 1.45, 3.55, 6.45, -0.02)
            cross = box(-0.42, 3.55, 0.42, 6.45).union(box(-1.2, 4.95, 1.2, 5.75))
            H.panel(m, cross, -0.09, "plaster", tone("#cfc6c4"), depth=0.06, solid=False)
            for k, letter in enumerate("天主堂"):
                S.letters(m, letter, 0.0, -0.10, 5.72 - 0.88 * k, 0.55, GREEN, "kai")
            _breeze(m, -half + 0.3, half - 0.3, 7.0, 9.7, -0.02)
            H.block(m, -2.05, 2.05, -0.18, -0.08, 7.65, 9.1, "wood", tone("#8a2f2a", 0.8), bottom=True, solid=False)
            H.block(m, -1.85, 1.85, -0.20, -0.17, 7.83, 8.92, "stone", tone("#4f5550"), bottom=True, solid=False)
            for k, letter in enumerate("原真有萬"):
                S.letters(m, letter, -1.29 + 0.86 * k, -0.21, 8.05, 0.62, tone("#dcb646", 0.95), "kai")
        if near(272) and w > 6:
            S.letters(m, "基督的平安", -half + 1.4, -0.03, 6.05, 0.5, tone("#cfa03a", 0.9), "kai", vertical=True)
            # Relief: praying hands, a thin cross, and a dove that flies down before them
            red, pale = tone("#7d2f34"), tone("#dcd6d3")
            hands = Polygon([(-0.35, 4.75), (0.5, 4.75), (0.62, 5.4), (0.42, 6.0), (0.12, 6.52), (-0.1, 6.45), (-0.2, 5.8), (-0.38, 5.5)])
            dove = Polygon([(-1.25, 5.05), (-0.85, 4.95), (-0.3, 4.45), (0.35, 4.55), (1.0, 4.95), (0.95, 4.6), (0.55, 4.2), (0.65, 3.85), (0.45, 3.68), (0.1, 3.78), (-0.35, 3.95), (-0.75, 4.15), (-0.95, 4.35)])
            for shape_, y in ((hands, 0.0), (dove, -0.03)):
                H.panel(m, shape_.buffer(0.08, join_style="mitre"), y - 0.05, "plaster", red, depth=0.05, solid=False)
                H.panel(m, shape_, y - 0.08, "plaster", pale, depth=0.04, solid=False)
            H.blocks(m, [(-0.75, -0.69, -0.14, -0.10, 3.6, 6.25), (-1.05, -0.39, -0.14, -0.10, 5.72, 5.8)], "painted_metal", tone("#6d6f72"), bottom=True, solid=False)
    for low, high, over in ((3.25, 3.42, 0.35), (6.62, 6.82, 0.5), (top, top + 0.2, 0.7)):
        H.slab(mesh, shape.buffer(over, join_style="mitre"), z + low, z + high, "concrete", SLAB, bottom=True)
    # A parapet of slats on the roof
    line = np.array(shape.buffer(0.2, join_style="mitre").exterior.coords)
    fence = tone("#5f7d80")
    for a, b in zip(line[:-1], line[1:]):
        w = float(np.hypot(*(b - a)))
        at, _ = H.between(mesh, a, b)
        H.blocks(at, [(x - 0.05, x + 0.05, -0.12, 0.12, z + top + 0.2, z + top + 1.0) for x in np.arange(0.1, w, 0.3)], "concrete", fence)
        H.block(at, 0, w, -0.14, 0.14, z + top + 1.0, z + top + 1.12, "concrete", fence, bottom=True)
    H.flat(mesh, shape, z + top + 0.21, "concrete", tone("#8f8b82"))


# --- all of it --------------------------------------------------------------------------------------------------

def _street(mesh: Mesh, frame, ground, features, built, halls, ring) -> None:
    """Asphalt, and on 仁愛路 a row of tables under parasols on either side of the way."""
    x, y = frame.to_local(*POSITION)
    area = H.spot(x, y).buffer(112)
    streets = S.lanes(features, STREETS, area, 7.0).difference(built)
    S.paving(mesh, ground, streets)
    # The floor of the halls and lanes, and slabs round the church
    S.paving(mesh, ground, unary_union([unary_union([Polygon(p) for p in halls]).convex_hull.buffer(4.0), Polygon(ring).buffer(4.0)]).difference(unary_union([built, streets])), "concrete", tone("#8c887f"))
    pick = S.Pick(90)
    for f in features:
        if f["kind"] == "highway" and f["shape"] == "line" and f["tags"].get("name") == "仁愛路" and len(f["points"]) > 1:
            line = LineString(np.asarray(f["points"], float)[:, :2]).intersection(box(x - 90, y - 60, x + 90, y + 56))
            for part in (p for p in getattr(line, "geoms", [line]) if p.length > 10):
                for s in np.arange(4.0, part.length - 4, 6.2):
                    p, q = np.array(part.interpolate(s).coords[0]), np.array(part.interpolate(s + 0.5).coords[0])
                    u = (q - p) / np.hypot(*(q - p))
                    for side in (-1, 1):
                        spot = p + side * 3.6 * np.array([-u[1], u[0]])
                        if pick(0, 1) < 0.2:
                            continue
                        m = H.Placed(mesh, *spot, float(ground(*spot)) + 0.05, float(np.degrees(np.arctan2(*(-side * np.array([-u[1], u[0]]))))))
                        S.stall(m, -1.4, 1.4, -0.5, 0.6, pick)
                        S.umbrella(m, 0.0, 0.75, 0.0, 1.6, pick.of([tone(c, 0.85) for c in ("#c8433a", "#3c5fa9", "#d9d5c8", "#cf6f8a", "#2f7a58")]), 2.55)


def build(frame, ground, features) -> Mesh:
    mesh = Mesh()
    lanes = [LineString(np.asarray(f["points"], float)[:, :2]) for f in features if f["kind"] == "highway" and f["shape"] == "line" and f["tags"].get("name") in LANES and len(f["points"]) > 1]
    ring = _church_ring(frame, features)
    front, inner = _rows(frame, houses.ZHUDONG), _rows(frame, houses.MARKET)
    for i, (height, points) in enumerate(front):
        words = WORDS[(i * 7) % len(WORDS)]
        if height < 5:
            _booth(mesh, ground, points, height, 700 + i, words)
        else:
            S.street_house(mesh, ground, points, height, 700 + i, words, SIGNS[(i * 5) % len(SIGNS)])
    for i, (height, points) in enumerate(inner):
        _hall(mesh, ground, points, height, 800 + i) if height < 8 else _body(mesh, ground, points, height, 800 + i)
    for i, line in enumerate(lanes):
        _lane_roofs(mesh, ground, line, 850 + i)
    _entrance(mesh, frame, ground)
    _church(mesh, ground, ring)
    built = unary_union([Polygon(p).buffer(0.05) for h, p in front] + [Polygon(p).buffer(0.05) for h, p in inner if h >= 8] + [Polygon(ring)])
    _street(mesh, frame, ground, features, built, [p for h, p in inner if h < 8], ring)
    return mesh


def build_far(frame, ground, features) -> Mesh:
    """Bodies, the roofs of the halls, and the church with its slabs."""
    mesh = Mesh()
    for i, (height, points) in enumerate(_rows(frame, houses.ZHUDONG) + _rows(frame, houses.MARKET)):
        z = float(np.median(ground(points[:, 0], points[:, 1])))
        if height < 8:
            H.slab(mesh, Polygon(points).buffer(0), z + height - 0.6, z + height - 0.3, "roof_metal", SHEET[i % len(SHEET)], bottom=True)
        else:
            mesh.prism(points, z - 1.5, z + height, *S.FRONTS[i % len(S.FRONTS)], top="concrete", top_colour=tone("#8f8b82"))
    ring = _church_ring(frame, features)
    z = float(np.median(ground(ring[:, 0], ring[:, 1])))
    H.slab(mesh, Polygon(ring), z - 0.8, z + 10.1, "concrete", PINK_GREY)
    for low, over in ((3.25, 0.35), (6.62, 0.5), (10.1, 0.7)):
        H.slab(mesh, Polygon(ring).buffer(over, join_style="mitre"), z + low, z + low + 0.2, "concrete", SLAB, bottom=True)
    return mesh


def trees(frame, features) -> list[dict]:
    """The street trees beside the church."""
    ring = _church_ring(frame, features)
    m = H.plot(ring, 2.0).placed(Mesh(), 0.0)
    return H.plants(m, "broadleaf", [(-6.0, -3.0), (2.0, -3.2), (11.0, -3.0)], 9.0)
