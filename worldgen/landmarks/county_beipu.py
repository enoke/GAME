"""The old street of Beipu: the temple 慈天宮 at its end, the houses of the 姜 family behind it, and the shops on both sides.

The map gives the outlines of the temple and of the old houses, the national survey outlines and heights of the shops.
How the old houses divide behind their fronts, and all heights of the old houses, were read from photos.
"""

from __future__ import annotations

import numpy as np
from shapely.affinity import translate
from shapely.geometry import LineString, Polygon, box
from shapely.ops import unary_union

from ..mesh import Mesh
from . import _county_south as S
from . import _county_south_houses as houses
from . import _hsinchu_parts as H
from ._hsinchu_parts import tone

NAME = "北埔老街"
POSITION = (24.7000, 121.0573)
REACH = 200.0
VIEW = ((24.69981, 121.05778), (24.69982, 121.05825))
FLOODLIGHT = 0.25
SOURCES = [
    H.OSM,
    S.SURVEY,
    {"source": "維基百科：姜阿新洋樓（1946–1949 年、坐東朝西、洗石子、唭哩岸石基座、門廊與露臺、兩側凸窗）", "license": "facts only", "credit": "Wikipedia contributors", "url": "https://zh.wikipedia.org/wiki/姜阿新洋樓"},
    {"source": "客語辭典附錄：金廣福公館", "license": "facts only", "credit": "教育部", "url": "https://hakkadict.moe.edu.tw/"},
    {"source": "旅遊經、Smile Cat 與 Tang Tang 生活札記的北埔照片（比例與顏色，只供觀看）", "license": "facts only", "credit": "tony60533.com, travel.yam.com", "url": "https://travel.yam.com/"},
]
GOLD, FRIEZE, YELLOW = tone("#cf8a34"), tone("#2c4aa0"), tone("#d3c39a")
WASHED, SAND, SEAM, SHADE = tone("#e2ddd0", 0.8), tone("#c6ae86"), tone("#a9a59c"), tone("#a29d92")
ORANGE, DRESSED, WAVE = tone("#cf8a60"), tone("#a39a7c"), tone("#2f57a8")
ROOF, PALE_RIDGE = tone("#5a5750"), tone("#b8b3a4")
RED_TILE = tone("#a4483a")
# Where the map has them, with (lat, lon) and the direction they look, and a copy of the outline in case the name is gone
TEMPLE = ("北埔慈天宮", (24.69984, 121.05836), 273.5, [(24.699933, 121.058340), (24.699948, 121.058512), (24.699658, 121.058531), (24.699644, 121.058253), (24.699850, 121.058239), (24.699857, 121.058345)])
VILLA = ("姜阿新洋樓", (24.70018, 121.05796), 284.9, None)
MANSION = ("天水堂", (24.70049, 121.05808), 296.3, None)
OFFICE = ("金廣福公館", (24.70085, 121.05776), 193.5, None)
WORDS = ["客家擂茶", "柿餅", "客家菜", "粄條", "東方美人茶", "福菜", "桔醬", "菜包", "鹹豬肉", "仙草", "番薯餅", "客家小炒", "膨風茶", "麻糬", "手工豆腐", "梅干扣肉", "花生糖", "古早味", "茶葉", "醃脆瓜"]
SIGNS = ["擂茶", "柿餅", "粄條", "東方美人茶", "客家菜", "", "樟腦油", "", "麻糬", "菜包", ""]
claim = H.Claim()


def _plot(frame, features, entry) -> H.Plot:
    name, at, facing, outline = entry
    found = S.find(features, name, np.array(frame.to_local(*at)), 60)
    if found:
        return H.plot(found["points"], facing)
    x, y = frame.to_local(*at)
    if outline:
        return H.plot(S.ring(frame, outline), facing)
    width, depth = {"姜阿新洋樓": (17.9, 21.5), "天水堂": (49.7, 29.6), "金廣福公館": (32.0, 21.7)}[name]
    back = Mesh()
    middle = H.Placed(back, x, y, 0.0, facing).world([(0, -depth / 2, 0)])[0]
    return H.Plot(float(middle[0]), float(middle[1]), facing, width, depth)


def _axes(frame, features) -> dict[str, H.Placed]:
    """Axes of the four old buildings at height 0, with x = 0 where their door is."""
    temple, villa, mansion, office = (_plot(frame, features, e) for e in (TEMPLE, VILLA, MANSION, OFFICE))
    shift = lambda plot, x: H.Placed(Mesh(), *plot.placed(Mesh(), 0.0).world([(x, 0, 0)])[0], plot.heading)
    return {"temple": shift(temple, 4.65), "villa": shift(villa, 0.0), "mansion": shift(mansion, -4.2), "office": shift(office, 6.7)}


def _rows(frame) -> list[tuple[float, np.ndarray]]:
    base, rows = houses.BEIPU
    return [(height, S.ring(frame, np.asarray(base) + np.asarray(points) * 1e-6)) for height, points in rows]


def _area(at: H.Placed, x0: float, x1: float, y0: float, y1: float) -> np.ndarray:
    return at.world([(x0, y0, 0), (x1, y0, 0), (x1, y1, 0), (x0, y1, 0)])[:, :2]


def _level(ground, at: H.Placed, x0: float, x1: float, y0: float, y1: float) -> float:
    return H.levels(ground, _area(at, x0, x1, y0, y1))[0]


def _terrace(ground, at: H.Placed) -> float:
    """The forecourt of the temple lies a flight of steps above the end of the street."""
    street = at.world([(x, -11.5, 0) for x in (-4, 0, 4)])
    return float(np.median(ground(street[:, 0], street[:, 1]))) + 0.96


def site(frame, ground, features) -> list[dict]:
    at = _axes(frame, features)
    rings = [_area(at["temple"], -11.6, 11.6, -7.5, 28.4), _area(at["temple"], -20.9, -11.6, 10.7, 28.4), _area(at["villa"], -9, 9, 0, 21.6), _area(at["mansion"], -20.8, 29.2, 0, 29.7), _area(at["office"], -22.8, 9.4, 0, 21.8)]
    claim.set(*(Polygon(r).buffer(0.5) for r in rings), *(Polygon(p).buffer(0.2) for _, p in _rows(frame)))
    terrace = _terrace(ground, at["temple"])
    return [{"ring": _area(at["temple"], -9.0, 9.0, -13.0, -9.0).tolist(), "height": terrace - 0.96, "fade": 4.0}, {"ring": _area(at["temple"], -11.0, 11.0, -4.8, 28.0).tolist(), "height": terrace - 0.4, "fade": 2.2},
            H.level(ground, _area(at["villa"], -9.5, 9.5, -7.0, 21.6), 5.0),
            H.level(ground, _area(at["mansion"], -20.8, 29.2, -8.0, 29.7), 6.0),
            H.level(ground, _area(at["office"], -12.6, 9.4, -4.0, 21.8), 5.0)]


def replaces(feature: dict) -> bool:
    return claim.holds(feature)


def amend(features) -> None:
    """The other old houses of the 姜 family are low and tiled."""
    for f in features:
        if f["kind"] == "building" and f["tags"].get("name") in ("下天水堂(新姜故居)", "天水堂二房", "水堂"):
            f["tags"].update({"building:levels": "1", "building:colour": "#a8583a", "building:material": "brick", "roof:shape": "gabled", "roof:colour": "#5a5750"})


# --- the temple -------------------------------------------------------------------------------------------------

def _bunch(m, x: float, y: float, z: float, seed: int, size: float = 1.0) -> None:
    """Figures, flowers and small pavilions of coloured shards that crowd the lower end of a roof edge."""
    pick = S.Pick(seed)
    for k in range(9):
        a, r = pick(0, 6.28), pick(0.05, 0.34) * size
        shade = pick.of([H.RIDGE_GREEN, tone("#c0643c"), H.RIDGE_BLUE, tone("#c9b48a"), tone("#a8332a"), tone("#d9a441")])
        tall = pick(0.35, 1.05) * size
        m.lathe((x + r * np.cos(a), y + r * np.sin(a), z), [(0.10 * size, 0), (0.15 * size, tall * 0.35), (0.08 * size, tall * 0.6), (0.13 * size, tall * 0.75), (0.02, tall)], "plaster", shade, segments=6, solid=False)


def _crest(m, x0: float, x1: float, y0: float, y1: float, z: float, rise: float, crown: float, size: float, seed: int, gable=None) -> None:
    """One section of the temple roof: golden tiles, a steep swallowtail ridge, dragons, and bunches of figures on its edges."""
    top = H.gable_roof(m, x0, x1, y0, y1, z, rise, GOLD, crown=crown, tail=0.9, ridge_height=0.62, gable=gable or ("plaster", tone("#b5523a")), colours=(tone("#a8452f"), H.RIDGE_BLUE, H.RIDGE_GREEN), sag=0.12)
    H.figures(m, top, size)
    for k, x in enumerate((x0 + 0.1, x1 - 0.1)):
        _bunch(m, x, y0 + 0.95, z + 0.35, seed + k, size)


def _bars(m, x: float, z: float, w: float, h: float, n: int = 5, frame=tone("#a5a196")) -> None:
    """A stone window with upright bars."""
    H.block(m, x - w / 2, x + w / 2, -0.01, 0.06, z, z + h, "stone", (0.02, 0.02, 0.02), bottom=True, solid=False)
    H.blocks(m, [(x - w / 2 - 0.2, x - w / 2, -0.06, 0.05, z - 0.18, z + h + 0.18), (x + w / 2, x + w / 2 + 0.2, -0.06, 0.05, z - 0.18, z + h + 0.18), (x - w / 2, x + w / 2, -0.06, 0.05, z - 0.18, z), (x - w / 2, x + w / 2, -0.06, 0.05, z + h, z + h + 0.18)], "stone", frame, bottom=True, solid=False)
    p = np.linspace(x - w / 2, x + w / 2, n + 1)
    H.blocks(m, [(a - 0.055, a + 0.055, -0.045, 0.0, z, z + h) for a in (p[:-1] + p[1:]) / 2], "stone", frame, solid=False)


def _side_wall(at, length: float, eave: float) -> None:
    """The long outer wall of a wing: stone foot with air holes, red brick, windows with stone bars, a painted band below the eaves."""
    H.block(at, 0, length, 0.0, 0.32, -1.6, 0.9, "stone_blocks", tone("#8d897c"))
    H.block(at, 0, length, 0.02, 0.30, 0.9, eave, "brick", tone("#b98468"))
    H.block(at, 0, length, -0.05, 0.02, eave - 0.42, eave - 0.05, "plaster", FRIEZE, bottom=True, solid=False)
    H.block(at, 0, length, -0.07, 0.02, eave - 0.50, eave - 0.43, "plaster", H.RIDGE_CREAM, bottom=True, solid=False)
    for x in np.arange(2.4, length - 1.0, 3.5):
        _bars(at, float(x), 1.35, 0.72, 1.45)
        H.panel(at, H.arch(float(x), 0.15, 0.62, 0.5, 0.12), -0.012, "stone", (0.02, 0.02, 0.02), solid=False)


def _temple(m) -> None:
    w, front, court, back = 11.45, 7.4, 16.4, 28.2
    paving = ("stone", tone("#9a958a"))
    H.block(m, -w - 0.4, w + 0.4, -7.2, back, -2.4, 0.0, *paving)
    H.stairs(m, -w - 0.4, w + 0.4, -7.2, -0.96, 0.0, "stone", tone("#a7a296"))
    H.block(m, -w, w, 0.0, front, -0.2, 0.3, "stone", H.GRANITE)
    H.blocks(m, [(-6.9, 6.9, -0.36, 0.0, -0.1, 0.15)], "stone", tone("#bdb6a8"))
    up = H.Placed(m, 0, 0, 0.3, 180.0)
    # Outer sections: pale yellow brick, a barred window, a band of reliefs below the eaves
    for s in (-1, 1):
        a, b = sorted((s * 7.2, s * w))
        middle = (a + b) / 2
        H.block(up, a, b, 0.0, 0.32, -0.9, 0.55, "stone", H.GRANITE)
        H.block(up, a, b, 0.0, 0.32, 0.55, 3.75, "brick", YELLOW)
        H.block(up, a, b, -0.06, 0.0, 2.75, 3.2, "plaster", tone("#c4bca6"), bottom=True, solid=False)
        pick = S.Pick(3 + s)
        for x in np.arange(a + 0.2, b - 0.1, 0.22):
            H.block(up, x, x + 0.14, -0.10, -0.06, 2.80, 2.80 + pick(0.18, 0.36), "plaster", pick.of([H.RIDGE_GREEN, tone("#b8803c"), tone("#8f4a38"), tone("#7f8fa8")]), solid=False)
        H.block(up, a, b, -0.05, 0.0, 3.25, 3.75, "plaster", FRIEZE, bottom=True, solid=False)
        _bars(up, middle, 0.75, 1.0, 1.35)
        H.block(up, *sorted((s * 7.2, s * 6.9)), -0.1, 2.4, -0.3, 4.0, "stone", H.TEMPLE_STONE)
        H.block(up, *sorted((s * w, s * (w - 0.3))), 0.0, front, -0.9, 3.75, "brick", tone("#b98468"))
        H.block(up, a, b, front - 0.3, front, -0.3, 3.6, "brick", YELLOW)
    # The porch: carved stone below, dark carved wood above, three doors of which the middle one is barred
    doors = [(-4.9, 1.7, 2.75), (0.0, 2.5, 3.0), (4.9, 1.7, 2.75)]
    holes = [H.opening(x, -0.02, wide, tall) for x, wide, tall in doors]
    face = up.side(-7.0, 2.3, 0.0)
    solid = Polygon([(0, 0), (14, 0), (14, 4.2), (0, 4.2)]).difference(unary_union([translate(h, 7.0) for h in holes]))
    H.panel(face, solid.intersection(box(0, 0, 14, 3.05)), 0.0, "stone", H.TEMPLE_STONE, depth=0.3, back=True)
    H.panel(face, solid.intersection(box(0, 3.05, 14, 4.2)), 0.04, "wood", tone("#5e3a22"), depth=0.2, back=True)
    for x, wide, tall in doors:
        H.blocks(up, [(x - wide / 2 - 0.16, x - wide / 2, 2.2, 2.62, 0, tall + 0.16), (x + wide / 2, x + wide / 2 + 0.16, 2.2, 2.62, 0, tall + 0.16), (x - wide / 2, x + wide / 2, 2.2, 2.62, tall, tall + 0.16)], "stone", tone("#8f8a7c"), bottom=True)
        for s in (-1, 1):
            H.block(up, *sorted((x + s * (wide / 2 - 0.04), x + s * (wide / 2 + 0.02))), 2.62, 2.62 + wide / 2, 0.02, tall, "wood", H.TEMPLE_RED)
    for x in (-2.45, 2.45):  # stone windows between the doors
        H.panel(up, box(x - 0.55, 1.35, x + 0.55, 2.55), 2.24, "stone", tone("#4f7d6e"), depth=0.05, solid=False)
        for k in np.linspace(-0.42, 0.42, 4):
            H.blocks(up, [(x + k - 0.03, x + k + 0.03, 2.19, 2.25, 1.4, 2.5), (x - 0.5, x + 0.5, 2.19, 2.25, 1.95 + k - 0.03, 1.95 + k + 0.03)], "stone", tone("#c5b48f"), bottom=True, solid=False)
    H.blocks(up, [(-1.25, 1.25, 2.28, 2.32, z, z + 0.05) for z in (0.12, 0.5, 0.9)] + [(k - 0.018, k + 0.018, 2.28, 2.32, 0.02, 0.92) for k in np.linspace(-1.2, 1.2, 17)], "wood", tone("#b4261c", 0.9), bottom=True)
    for x in (-2.95, 2.95):
        H.temple_column(up, x, 0.45, 0.0, 3.55, 0.24, tone("#a5a08c"), carved=True)
    H.lion(up, -1.75, 1.75, 0.0, 1)
    H.lion(up, 1.75, 1.75, 0.0, -1)
    H.painted_beam(up, -7.0, 7.0, 0.45, 3.5, 0.5, 0.2)
    for x in np.linspace(-6.4, 6.4, 11):  # gilded brackets under the eaves
        H.blocks(up, [(x - 0.16, x + 0.16, 0.05, 0.85, 3.3, 3.5), (x - 0.10, x + 0.10, -0.25, 0.45, 3.52, 3.72)], "gold", tone("#a9803a"), bottom=True, solid=False)
    for x in (-7.0, -2.95, 2.95, 7.0):
        up.beam((x, 0.1, 3.85), (x, 2.5, 3.95), 0.18, 0.28, "wood", tone("#7d4a2a"), solid=False)
    H.block(up, -7.0, 7.0, 0.3, front, 4.02, 4.1, "wood", tone("#3a2018"), bottom=True)
    H.plaque(up, "慈天宮", 0.0, 2.18, 3.25, 2.2, 0.68, 0.5, ground=tone("#27583f"))
    for x in np.linspace(-6.6, 6.6, 12):
        H.lantern(up, float(x), -0.35, 3.62, 0.25)
    for s in (-1, 1):
        _crest(up, *sorted((s * 6.9, s * (w + 0.35))), -0.95, front + 0.7, 3.78, 2.0, 0.9, 0.62, 10 + s)
    for s in (-1, 1):
        _crest(up, *sorted((s * 3.4, s * 7.1)), -1.0, front + 0.75, 4.05, 2.2, 0.95, 0.62, 20 + s)
    _crest(up, -3.75, 3.75, -1.05, front + 0.8, 4.35, 2.45, 1.35, 1.0, 30)
    # Wings along both sides of the court
    for s, at in ((-1, m.side(-w, back, 90.0)), (1, m.side(w, front, 270.0))):
        length = back - front
        _side_wall(at, length, 3.55)
        for a, b, z in ((0.0, length / 2, 3.55 + (0.3 if s < 0 else 0)), (length / 2, length, 3.55 + (0.3 if s > 0 else 0))):
            top = H.gable_roof(at, a - 0.1, b + 0.1, -0.7, 4.6, z, 1.35, GOLD, crown=0.75, tail=0.7, ridge_height=0.45, colours=(tone("#a8452f"), H.RIDGE_BLUE, H.RIDGE_GREEN))
            H.figures(at, top, 0.5)
        H.block(at, 0, length, 0.3, 4.2, -0.2, 0.18, "stone", H.GRANITE)
        a, b = (0.0, court - front) if s > 0 else (back - court, back - front)
        for x in np.linspace(a + 0.4, b - 0.4, 4):
            H.temple_column(at, x, 3.95, 0.18, 3.2, 0.15)
        H.painted_beam(at, a, b, 3.95, 3.05, 0.4, 0.14)
        c, d = (court - front, length) if s > 0 else (0.0, back - court)
        H.block(at, c, d, 4.0, 4.2, 0.0, 3.5, "brick", tone("#b98468"))
    H.burner(m, 0.0, front + 3.2, 0.0, 0.9)
    H.burner(m, 0.0, -4.6, 0.0, 1.0)
    H.hall(H.Placed(m, 0, court, 0.35, 180.0), H.Hall(14.6, back - court, eave=4.5, rise=3.0, bays=5, front="open", altar=True, name="慈天宮", stepped=0.4, roof=GOLD, figures=1.0, lanterns=6, overhang=1.0))
    # The low building behind the left wing
    H.block(m, -20.7, -w, 10.8, back, -2.2, 3.3, "brick", tone("#b08a78"))
    S.gable(m, -20.7, -w - 0.4, 10.8, back, 3.3, 1.2, tone("#8a5a46"), ("brick", tone("#b08a78")), along_x=False)
    H.wall(m.side(-20.7, 10.8, 0.0), (0.2, 0.2, 9.0, 3.2), [H.opening(2.4, 0.9, 1.4, 1.3), H.opening(6.4, 0.9, 1.4, 1.3)], "brick", tone("#b08a78"), y=-0.02, reveal=0.02)
    for x in (-10.4, -8.4, 8.3, 10.5):  # shrubs in pots
        m.lathe((x, -0.7, 0.0), [(0.22, 0), (0.32, 0.45), (0.28, 0.46)], "stone", tone("#8a5a44"), segments=8)
        m.lathe((x, -0.7, 0.42), [(0.1, 0), (0.42, 0.3), (0.46, 0.62), (0.28, 0.95), (0.0, 1.05)], "grass", tone("#4d6b34"), segments=8, solid=False)


# --- the villa of 姜阿新 ----------------------------------------------------------------------------------------

def _joints(at, x0: float, x1: float, z0: float, z1: float, holes, row: float = 0.45, stone: float = 1.05) -> None:
    """The fine lines between the blocks that the washed plaster imitates."""
    cut = unary_union([h.buffer(0.02) for h in holes]) if holes else Polygon()
    lines = []
    for i, z in enumerate(np.arange(z0, z1 - 0.05, row)):
        lines.append(LineString([(x0, z), (x1, z)]))
        lines += [LineString([(x, z), (x, min(z + row, z1))]) for x in np.arange(x0 + stone * (0.5 + 0.5 * (i % 2)), x1 - 0.1, stone)]
    v, f = [], []
    for line in lines:
        rest = line.difference(cut)
        for p in getattr(rest, "geoms", [rest]):
            if p.length < 0.06:
                continue
            (a, c), (b, d) = p.coords[0], p.coords[-1]
            t = 0.011
            k = len(v)
            v += [(a - t * (a == b), -0.006, c - t * (c == d)), (b + t * (a == b), -0.006, c - t * (c == d)), (b + t * (a == b), -0.006, d + t * (c == d)), (a - t * (a == b), -0.006, d + t * (c == d))]
            f += [[k, k + 1, k + 2], [k, k + 2, k + 3]]
    at.add(v, f, "plaster", SEAM, solid=False)


def _shell_window(at, x: float, z: float, w: float = 1.12, door: bool = False) -> None:
    """An upper window: a scallop shell in the arch above it, fluting below it."""
    r = w / 2
    tall = 1.62
    if door:
        H.glazing(at, H.opening(x, z - 0.95, w, tall + 0.95), 0.12, (2, 3), tone("#4a3a30"), S.GLASS)
    else:
        H.glazing(at, H.opening(x, z, w, tall), 0.12, (4, 3), S.WHITE, S.GLASS)
        ribs = np.linspace(x - r, x + r, 10)
        H.blocks(at, [((a + b) / 2 - 0.035, (a + b) / 2 + 0.035, -0.035, 0.0, z - 1.0, z - 0.1) for a, b in zip(ribs, ribs[1:])], "plaster", tone("#dad8d3"), solid=False)
        H.block(at, x - r - 0.08, x + r + 0.08, -0.09, 0.02, z - 0.09, z, "plaster", WASHED, bottom=True, solid=False)
    fan = np.linspace(0, np.pi, 19)
    H.panel(at, H.arch(x, z + tall, w, r), 0.07, "plaster", tone("#aeaaa2"), solid=False)
    for k in range(9):  # raised ribs of the shell
        a, b = fan[2 * k] + 0.05, fan[2 * k + 2] - 0.05
        p = [(x + 0.12 * np.cos((a + b) / 2), z + tall + 0.04), *[(x + r * 0.94 * np.cos(t), z + tall + 0.02 + r * 0.94 * np.sin(t)) for t in (a, (a + b) / 2, b)]]
        H.panel(at, Polygon(p).buffer(0), 0.02, "plaster", tone("#d8d5cd"), depth=0.05, solid=False)
    ring = H.arch(x, z + tall - 0.1, w + 0.24, r + 0.22).difference(H.arch(x, z + tall - 0.2, w, r + 0.2)).intersection(box(x - 9, z + tall, x + 9, 99))
    H.panel(at, ring, -0.05, "plaster", WASHED, depth=0.06, solid=False)
    H.blocks(at, [(x - r - 0.1, x - r, -0.03, 0.12, z, z + tall), (x + r, x + r + 0.1, -0.03, 0.12, z, z + tall)], "plaster", WASHED, solid=False)


def _bay(m, x: float, ground_z: float) -> None:
    """A bay window with slanting sides, white bars, and a cornice of its own."""
    ring = [(x - 1.95, 0.0), (x - 1.35, -0.85), (x + 1.35, -0.85), (x + 1.95, 0.0)]
    m.prism(ring, ground_z, 1.15, "plaster", tone("#c0bbae"))
    m.prism([(x - 2.2, 0.0), (x - 1.5, -1.05), (x + 1.5, -1.05), (x + 2.2, 0.0)], 3.35, 3.55, "plaster", SHADE, bottom=True)
    m.prism([(x - 2.05, 0.0), (x - 1.42, -0.95), (x + 1.42, -0.95), (x + 2.05, 0.0)], 3.2, 3.35, "plaster", tone("#c0bbae"), bottom=True)
    for (a, b) in zip(ring, ring[1:]):
        length = float(np.hypot(b[0] - a[0], b[1] - a[1]))
        at = m.side(*a, float(np.degrees(np.arctan2(-(b[1] - a[1]), b[0] - a[0]))))
        wide = length - 0.42
        hole = H.opening(length / 2, 1.3, wide, 1.75)
        H.wall(at, (0, 1.15, length, 3.2), [hole], "plaster", tone("#c0bbae"), reveal=0.1, bars=(2 if wide > 1 else 1, 2), frame=S.WHITE, pane=S.GLASS)
        n = max(3, round(wide / 0.17))
        H.blocks(at, [(length / 2 - wide / 2 + wide * i / n - 0.012, length / 2 - wide / 2 + wide * i / n + 0.012, 0.0, 0.025, 1.3, 3.05) for i in range(n + 1)] + [(length / 2 - wide / 2, length / 2 + wide / 2, 0.0, 0.03, z, z + 0.03) for z in (1.75, 2.2, 2.65)], "painted_metal", tone("#e6e4de"), bottom=True, solid=False)


def _villa(m) -> None:
    w, top, foot = 8.9, 7.75, -1.2
    H.block(m, -w, w, 0.0, 9.9, foot, 0.5, "stone_blocks", SAND)
    H.block(m, -5.85, 4.1, 9.9, 21.5, foot, 0.5, "stone_blocks", SAND)
    upper = [-6.95, -4.95, -2.45, 2.45, 4.95, 6.95]
    holes = [H.opening(x, 5.05, 1.12, 1.62) for x in upper] + [H.arch(x, 6.6, 1.12, 0.63) for x in upper] + [H.opening(0, 4.1, 1.5, 2.57), H.arch(0, 6.6, 1.5, 0.82), H.opening(0, 0.5, 2.0, 2.9)]
    holes += [H.opening(s * 5.9, 0.6, 3.7, 2.7) for s in (-1, 1)]
    H.wall(m, (-w, 0.5, w, top), holes, "plaster", WASHED, filled=False, reveal=0.14)
    _joints(m, -w, w, 1.4, top - 0.6, holes)
    for x in upper:
        _shell_window(m, x, 5.05)
    _shell_window(m, 0.0, 5.05, 1.5, True)
    for s in (-1, 1):
        _bay(m, s * 5.9, foot)
        H.block(m, *sorted((s * 3.6, s * w)), -0.10, 0.0, foot, 1.4, "stone_blocks", SAND)
    # Doorway behind the porch: a dark door in a stepped surround
    H.blocks(m, [(-1.5, -1.0, -0.12, 0.3, 0.45, 3.4), (1.0, 1.5, -0.12, 0.3, 0.45, 3.4), (-1.5, 1.5, -0.12, 0.3, 3.4, 3.75)], "plaster", tone("#77736b"), bottom=True)
    H.glazing(m, H.opening(0, 0.5, 2.0, 2.9), 0.3, (2, 3), tone("#33261f"), (0.05, 0.036, 0.028), glass="wood")
    # Side walls and the rear block
    for at, length, high in ((m.side(-w, 9.9, 90.0), 9.9, top), (m.side(w, 0.0, 270.0), 9.9, top), (m.side(-5.85, 21.5, 90.0), 11.6, top - 0.35), (m.side(4.1, 9.9, 270.0), 11.6, top - 0.35), (m.side(4.1, 21.5, 180.0), 9.95, top - 0.35)):
        x = np.linspace(0, length, 5)[1:-1]
        gaps = [H.opening(k, z, 1.05, 1.6) for k in x for z in (1.6, 5.05)]
        H.wall(at, (0, 0.5, length, high), gaps, "plaster", WASHED, reveal=0.1, bars=(4, 3), frame=S.WHITE, pane=S.GLASS)
        _joints(at, 0, length, 1.4, high - 0.6, gaps)
        H.block(at, 0, length, -0.08, 0.0, foot, 1.4, "stone_blocks", SAND)
    for a, b, y in ((-w, -5.85, 9.9), (4.1, w, 9.9)):
        H.block(m, a, b, y - 0.2, y, 0.5, top, "plaster", WASHED)
    # Frieze of small scrolls under wide eaves, and the roof of red tiles
    for at, length in ((m, None), (m.side(-w, 9.9, 90.0), 9.9), (m.side(w, 0.0, 270.0), 9.9)):
        a, b = (-w, w) if length is None else (0.0, length)
        H.moulding(at, a, b, [(top - 0.62, top - 0.52, 0.07), (top - 0.12, top, 0.12)], "plaster", tone("#b3afa7"), solid=False)
        n = round((b - a) / 0.42)
        x = np.linspace(a, b, n + 1)
        H.blocks(at, [((p + q) / 2 - 0.13, (p + q) / 2 + 0.13, -0.06, 0.0, top - 0.46, top - 0.18) for p, q in zip(x, x[1:])], "plaster", tone("#8d8a83"), bottom=True, solid=False)
    H.plain_roof(m, -w - 1.05, w + 1.05, -1.05, 10.9, top + 0.16, 1.9, 5.2, colour=RED_TILE, edge=tone("#5b3a2a"), soffit=("wood", tone("#cdbfa3")))
    H.plain_roof(m, -6.6, 4.85, 8.0, 22.3, top - 0.2, 1.7, 5.0, colour=RED_TILE, edge=tone("#5b3a2a"), soffit=("wood", tone("#cdbfa3")))
    for x in (-w + 0.12, -3.55, 3.55, w - 0.12):  # brown pipes from the eaves
        S.rail(m, [(x, -1.0, top), (x, -0.14, top - 0.55), (x, -0.10, 1.3), (x, -0.16, foot)], 0.05, tone("#5b3326"), 6)
    # Porch with a terrace on it
    H.block(m, -3.6, 3.6, -4.6, 0.0, foot, 0.42, "stone", tone("#a7a49c"))
    H.stairs(m, -2.0, 2.0, -4.6, 0.0, 0.42, "stone", tone("#b3b0a8"), rise=0.14)
    H.blocks(m, [(s * 2.75 - 0.36, s * 2.75 + 0.36, y - 0.36, y + 0.36, 0.42, 3.55) for s in (-1, 1) for y in (-4.1, -0.5)], "plaster", tone("#c4bfb3"))
    H.blocks(m, [(-3.15, 3.15, -4.5, 0.0, 3.55, 3.95)], "plaster", tone("#a5a095"), bottom=True)
    H.blocks(m, [(-3.75, 3.75, -5.1, 0.0, 3.95, 4.12)], "plaster", tone("#6f6b63"), bottom=True)
    for at, a, b in ((H.Placed(m, 0, -5.0, 0, 180.0), -3.65, 3.65), (m.side(-3.65, 0.0, 90.0), 0.0, 5.0), (m.side(3.65, -5.0, 270.0), 0.0, 5.0)):
        n = 6 if b - a > 6 else 4
        x = np.linspace(a, b, 2 * n + 1)[1::2]
        gaps = [box(k - 0.24, 4.34, k + 0.24, 4.80) for k in x]
        H.panel(at, box(a, 4.12, b, 5.0).difference(unary_union(gaps)), 0.0, "plaster", tone("#b9b4a8"), depth=0.16, back=True)
        for k in x:  # four petals in every opening
            for q in range(4):
                c = np.radians(45 + 90 * q)
                H.panel(at, H.disc(k + 0.12 * np.cos(c), 4.57 + 0.12 * np.sin(c), 0.105, 8), 0.05, "plaster", tone("#bdb9b0"), depth=0.06, back=True, solid=False)
        H.block(at, a - 0.05, b + 0.05, -0.05, 0.21, 5.0, 5.1, "plaster", tone("#8a867e"), bottom=True)
    for s in (-1, 1):
        m.lathe((s * 3.3, -4.1, 2.75), [(0.0, 0.0), (0.14, 0.06), (0.17, 0.17), (0.12, 0.3), (0.0, 0.34)], "lamp", tone("#f3ead4", 1.0), segments=10, solid=False)
        S.rail(m, [(s * 3.1, -4.1, 2.72), (s * 3.3, -4.1, 2.72)], 0.03, S.IRON)


# --- old houses of brick ---------------------------------------------------------------------------------------

def _plates(m, x: float, y: float, z: float, words=("國恩", "家慶")) -> None:
    """Two red plates with golden words on the leaves of a door."""
    for s, word in zip((1, -1), words):
        H.block(m, x + s * 0.38 - 0.2, x + s * 0.38 + 0.2, y - 0.03, y, z, z + 0.72, "wood", tone("#a8432f"), bottom=True, solid=False)
        S.letters(m, word, x + s * 0.38, y - 0.035, z + 0.38, 0.27, tone("#d9b45a", 0.9), "kai", vertical=True)


def _old_gate(m) -> None:
    """The gate of 天水堂: a small house of stone and brick with a swallowtail roof."""
    w = 2.55
    H.block(m, -w, w, 1.4, 6.4, -1.2, 0.36, "stone", DRESSED)
    H.stairs(m, -1.5, 1.5, 1.4, 0.0, 0.36, "stone", tone("#aaa38e"), rise=0.12)
    for s in (-1, 1):
        a, b = sorted((s * w, s * (w - 0.45)))
        H.block(m, a, b, 2.0, 6.4, 0.36, 1.75, "stone_blocks", DRESSED)
        H.block(m, a, b, 2.0, 6.4, 1.75, 3.25, "brick", ORANGE)
        a, b = sorted((s * (w - 0.45), s * 0.75))
        H.block(m, a, b, 3.0, 3.35, 0.36, 1.75, "stone_blocks", DRESSED)
        H.block(m, a, b, 3.0, 3.35, 1.75, 3.25, "brick", ORANGE)
        H.block(m, *sorted((s * (w - 0.42), s * (w - 0.08))), 1.96, 2.0, 0.6, 2.9, "wood", tone("#b23b52", 0.9), solid=False)
        H.lantern(m, s * 1.35, 2.35, 3.05, 0.2)
    H.block(m, -0.75, 0.75, 3.0, 3.3, 2.62, 3.25, "wood", tone("#2a211d"), bottom=True)
    H.blocks(m, [(-0.75, -0.015, 3.14, 3.2, 0.36, 2.62), (0.015, 0.75, 3.14, 3.2, 0.36, 2.62)], "wood", tone("#26221f"))
    _plates(m, 0.0, 3.13, 1.55)
    H.blocks(m, [(-w, w, y, y + 0.14, 3.1, 3.3) for y in (2.05, 6.2)], "wood", tone("#4a2a1c"), bottom=True)
    H.gable_roof(m, -w - 0.3, w + 0.3, 1.15, 6.9, 3.25, 1.5, ROOF, crown=0.95, tail=0.75, ridge_height=0.5, gable=("brick", ORANGE), wall_y=(2.0, 6.4), colours=(tone("#a8452f"), WAVE, S.PALE), decorated=True)


def _wing(m, x0: float, x1: float, y0: float, y1: float, eave: float = 3.0, wall=("brick", ORANGE), base=("stone_blocks", DRESSED), tall: float = 0.85, rise: float | None = None, window: bool = True) -> None:
    """A long low wing whose gable end looks to the front."""
    H.block(m, x0, x1, y0, y1, -1.4, tall, *base)
    H.block(m, x0 + 0.03, x1 - 0.03, y0 + 0.03, y1 - 0.03, tall, eave, *wall)
    S.horseback(m, x0, x1, y0, y1, eave, rise or (x1 - x0) * 0.28, ROOF, wall, along_x=False, band=WAVE)
    if window:
        S.lattice(H.Placed(m, 0, y0 + 0.03, 0, 180.0), (x0 + x1) / 2, 1.35, 0.95, 1.05)
    for x, turn in ((x0 + 0.03, 90.0), (x1 - 0.03, 270.0)):
        at = m.side(x, y1 if turn == 90.0 else y0, turn)
        for k in np.arange(2.5, y1 - y0 - 1.5, 4.2):
            S.lattice(at, float(k), 1.25, 1.0, 1.1)
            if turn == 270.0:
                H.block(at, k + 1.4, k + 2.4, -0.04, 0.02, 0.05, 2.3, "wood", tone("#33261f"), solid=False)


def _mansion(m) -> None:
    """天水堂: a hall across the back of a court, long wings on both sides, a gate of its own; an outer wall towards the lane."""
    H.block(m, -9.0, 9.0, 3.4, 20.6, -1.4, 0.05, "stone", tone("#8f897b"))
    _old_gate(m)
    for a, b in ((-8.4, -2.5), (2.5, 8.8)):
        H.block(m, a, b, 4.4, 4.75, -1.4, 0.9, "stone_blocks", DRESSED)
        H.block(m, a, b, 4.42, 4.73, 0.9, 2.5, "brick", ORANGE)
        H.block(m, a, b, 4.25, 4.9, 2.5, 2.66, "roof_tiles", ROOF, bottom=True)
    # x is measured from the gate, 4.2 m left of the middle of the outline
    for x0, x1, y0 in ((-13.1, -8.4, 0.2), (-18.0, -14.0, 0.1), (8.8, 13.5, 0.9), (15.2, 19.4, 0.6), (21.4, 25.6, 0.3)):
        _wing(m, x0, x1, y0, 29.0 if abs(x0) > 14 else 20.4)
    for a, b in ((-14.0, -13.1), (13.5, 15.2), (19.4, 21.4)):
        H.block(m, a, b, 1.6, 1.95, -1.4, 2.2, "brick", ORANGE)
    for s in (-1, 1):  # the wings behind the hall's own line
        H.block(m, *sorted((s * 8.6, s * 13.2)), 20.4, 29.2, -1.4, 3.0, "brick", ORANGE)
        S.horseback(m, *sorted((s * 8.4, s * 13.3)), 20.4, 29.2, 3.0, 1.6, ROOF, ("brick", ORANGE), band=WAVE)
    H.hall(H.Placed(m, 0, 20.6, 0.3, 180.0), H.Hall(17.0, 8.9, eave=3.5, rise=2.1, bays=5, porch=1.6, front="closed", name="天水堂", lanterns=2, figures=0.0, carved=False, brick=ORANGE, roof=ROOF, altar=False, plinth=0.3))
    # The outer wall of washed concrete with balusters, and its gate posts with round lamps
    y = -10.0
    grey = ("concrete", tone("#8b867a"))
    gate = -1.6
    for a, b in ((-18.5, gate - 1.75), (gate + 1.75, 24.5)):
        n = max(1, round((b - a) / 3.2))
        x = np.linspace(a, b, n + 1)
        H.blocks(m, [(a, b, y, y + 0.2, -1.6, 0.9), (a, b, y - 0.05, y + 0.25, 1.9, 2.05)], *grey)
        H.blocks(m, [(k - 0.14, k + 0.14, y - 0.04, y + 0.24, -1.6, 2.1) for k in x], *grey)
        H.blocks(m, [(k - 0.045, k + 0.045, y + 0.04, y + 0.16, 0.9, 1.9) for p, q in zip(x, x[1:]) for k in np.arange(p + 0.35, q - 0.2, 0.3)], *grey)
        t = np.linspace(-1, 1, 13)
        for p, q in zip(x, x[1:]):  # the solid part hangs down between the posts in a curve
            H.panel(m, Polygon([(q, 0.9), *np.c_[(p + q) / 2 + t[::-1] * (q - p) / 2, 0.95 + 0.42 * np.abs(t[::-1]) ** 1.6], (p, 0.9)][::-1]).buffer(0), y, *grey, depth=0.2, back=True)
    for x in (gate - 2.6, gate - 1.35, gate + 1.35, gate + 2.6):
        inner = abs(x - gate) < 2
        H.block(m, x - 0.36, x + 0.36, y - 0.36, y + 0.36, -1.6, 2.35 if inner else 2.1, "stone_blocks", tone("#8b867a"))
        H.block(m, x - 0.42, x + 0.42, y - 0.42, y + 0.42, 2.35 if inner else 2.1, 2.47 if inner else 2.22, "concrete", tone("#9a958a"), bottom=True)
        if inner:
            m.lathe((x, y, 2.47), [(0.05, 0), (0.17, 0.1), (0.21, 0.26), (0.15, 0.42), (0.0, 0.48)], "lamp", tone("#f0ead8", 1.0), segments=12, solid=False)
    for s in (-1, 1):  # leaves of iron, open
        S.rail(m, [(gate + s * 0.98, y + 0.05, 0.1), (gate + s * 0.98, y + 1.0, 0.1)], 0.025, S.IRON)
        H.blocks(m, [(gate + s * 0.98 - 0.012, gate + s * 0.98 + 0.012, y + k, y + k + 0.03, 0.05, 1.75 - 0.25 * k) for k in np.arange(0.05, 1.0, 0.11)], "painted_metal", tone("#2f3030"), solid=False)


def _office(m) -> None:
    """金廣福公館: a front of stone and brick with a recessed door between two white gable ends."""
    a, b, deep, eave = -4.7, 4.7, 5.0, 3.35
    door, wall = 1.55, 1.45
    H.block(m, -1.6, 1.6, -0.5, 1.2, -1.2, 0.12, "stone", DRESSED)
    H.block(m, a, b, 0.0, deep, -1.4, 0.10, "stone", DRESSED)
    rough = tone("#8b8468")
    for s in (-1, 1):
        x0, x1 = sorted((s * 1.55, s * 4.7))
        H.block(m, x0, x1, 0.0, 0.4, 0.0, wall, "stone_blocks", rough)
        H.block(m, x0, x1, 0.03, 0.4, wall, eave, "brick", tone("#b9806c"))
        H.blocks(m, [(*sorted((s * 1.55, s * 2.0)), 0.0, 0.42, wall, eave)], "brick", tone("#c48d70"))
        S.lattice(H.Placed(m, 0, 0.03, 0, 180.0), s * 3.25, wall + 0.05, 1.25, 1.35, bars=9, colour=tone("#aeb9dc"))
        x0, x1 = sorted((s * door / 2, s * 1.6))
        H.block(m, x0, x1, 1.2, 1.5, 0.0, wall, "stone_blocks", tone("#9d9576"))
        H.block(m, x0, x1, 1.22, 1.5, wall, eave, "brick", tone("#b9806c"))
        H.block(m, *sorted((s * 1.55, s * 1.62)), 0.0, 1.3, 0.0, eave, "brick", tone("#b9806c"))
        H.block(m, *sorted((s * door / 2, s * (door / 2 + 0.2))), 1.1, 1.5, 0.0, 2.75, "stone", DRESSED)
        H.lantern(m, s * 1.12, 0.85, 3.05, 0.2)
    H.block(m, -door / 2 - 0.2, door / 2 + 0.2, 1.1, 1.5, 2.55, 2.8, "stone", DRESSED, bottom=True)
    H.block(m, -1.6, 1.6, 1.22, 1.5, 2.8, eave, "brick", tone("#b9806c"), bottom=True)
    H.blocks(m, [(-door / 2, -0.012, 1.28, 1.34, 0.12, 2.55), (0.012, door / 2, 1.28, 1.34, 0.12, 2.55)], "wood", tone("#4c4843"))
    _plates(m, 0.0, 1.27, 1.6)
    H.block(m, a, b, -0.35, 0.25, eave - 0.22, eave + 0.02, "wood", tone("#2e2521"), bottom=True)
    S.gable(m, a - 0.2, b + 0.2, 0.0, deep, eave, 1.35, ROOF, None, 0.45, 0.0, ridge=PALE_RIDGE)
    H.block(m, a, b, deep - 0.3, deep, 0.0, eave, "brick", tone("#b9806c"))
    # White gable ends on a foot of round stones
    white, foot = ("plaster", tone("#dedcd4")), ("cobble", tone("#8c8573"))
    for x0, x1, y1 in ((-12.4, -4.7, 8.8), (4.7, 9.3, 21.6)):
        H.block(m, x0, x1, 0.0, y1, -1.4, 0.55, *foot)
        H.block(m, x0 + 0.02, x1 - 0.02, 0.02, y1, 0.55, 2.9, *white)
        S.horseback(m, x0, x1, 0.0, y1, 2.9, (x1 - x0) * 0.24, ROOF, white, along_x=False, band=tone("#4c4a46"), rim=tone("#8f8a7e"))
        S.lattice(H.Placed(m, 0, 0.02, 0, 180.0), (x0 + x1) / 2, 1.1, 1.1, 1.35, bars=7, colour=tone("#aeb9dc"))
    # Behind: the hall on the court, and the wing to the left
    H.block(m, -4.7, 4.7, deep, 10.9, -1.4, 0.08, "stone", tone("#8f897b"))
    H.hall(H.Placed(m, 0, 10.9, 0.25, 180.0), H.Hall(9.4, 10.7, eave=3.3, rise=2.0, bays=3, porch=1.6, front="closed", name="金廣福", lanterns=2, figures=0.0, carved=False, brick=tone("#b9806c"), roof=ROOF))
    H.block(m, -22.6, -4.7, 8.9, 21.6, -1.4, 3.0, *white)
    S.gable(m, -22.6, -4.9, 8.9, 21.6, 3.0, 2.3, ROOF, white, ridge=PALE_RIDGE)
    at = H.Placed(m, 0, 8.9, 0, 180.0)
    for x in (-20.0, -17.0, -14.2):
        S.lattice(at, x, 1.1, 1.1, 1.35, colour=tone("#aeb9dc"))


# --- the street -------------------------------------------------------------------------------------------------

def _yards(mesh: Mesh, frame, ground, features, at) -> None:
    """Paving of the old street, lawns before the villa and the mansion, slabs before 金廣福."""
    rows = _rows(frame)
    houses_ = unary_union([Polygon(p).buffer(0.05) for _, p in rows] + [Polygon(_area(at["temple"], -12, 12, -9.2, 29)), Polygon(_area(at["villa"], -9, 9, 0, 21.6)), Polygon(_area(at["mansion"], -20.8, 29.2, 0, 29.7)), Polygon(_area(at["office"], -22.8, 9.4, 0, 21.8))])
    x, y = frame.to_local(*POSITION)
    street = S.lanes(features, ("北埔街", "廟前街"), H.spot(x, y).buffer(190), 6.4).union(Polygon(_area(at["temple"], -11, 11, -14, -9.2)))
    S.paving(mesh, ground, street.buffer(0.8, join_style="mitre").buffer(-0.8).difference(houses_))
    lawn = tone("#7f9a52")
    S.paving(mesh, ground, unary_union([Polygon(_area(at["villa"], -9.5, 9.5, -13.5, -5.4)), Polygon(_area(at["villa"], -9.5, -3.7, -5.4, 0)), Polygon(_area(at["villa"], 3.7, 9.5, -5.4, 0))]).difference(street).difference(houses_), "grass", lawn, 0.03)
    path = unary_union([Polygon(_area(at["mansion"], -2.4, 1.6, -10, 1.0)), Polygon(_area(at["mansion"], -8.4, 8.8, 0.2, 4.4))])
    S.paving(mesh, ground, Polygon(_area(at["mansion"], -18.5, 24.5, -9.8, 4.4)).difference(path).difference(houses_), "grass", lawn, 0.03)
    S.paving(mesh, ground, path.difference(houses_), "cobble", tone("#9a9484"))
    S.paving(mesh, ground, Polygon(_area(at["office"], -4.6, 4.6, -7.0, 0.0)).difference(street).difference(houses_), "cobble", tone("#a19a88"))
    S.paving(mesh, ground, unary_union([Polygon(_area(at["office"], -12.4, -4.6, -5.0, 0)), Polygon(_area(at["office"], 4.6, 9.3, -5.0, 0))]).difference(street).difference(houses_), "grass", lawn, 0.03)


def _street(mesh: Mesh, frame, ground) -> None:
    """The shops, and umbrellas over the tables before them."""
    for i, (height, points) in enumerate(_rows(frame)):
        S.street_house(mesh, ground, points, height, 100 + i, WORDS[(i * 7) % len(WORDS)], SIGNS[(i * 5) % len(SIGNS)])
        a, b = points[0], points[1]
        width = float(np.hypot(*(b - a)))
        pick = S.Pick(500 + i)
        if width > 4 and height > 4.6 and pick(0, 1) < 0.55:
            out = np.array([b[1] - a[1], a[0] - b[0]]) / width
            out = -out if Polygon(points).buffer(0).contains(H.spot(*((a + b) / 2 + out * 0.3))) else out
            x, y = (a + b) / 2 + out * 1.75 + (b - a) / width * pick(-0.8, 0.8)
            S.umbrella(mesh, x, y, float(ground(x, y)), 1.25, pick.of([tone("#c8323a", 0.9), tone("#c8323a", 0.9), tone("#6d4a9a", 0.8), tone("#2f6fa8", 0.8), tone("#d9d4c6")]), 2.45)


def build(frame, ground, features) -> Mesh:
    mesh = Mesh()
    at = _axes(frame, features)
    axes = lambda key, z: H.Placed(mesh, *at[key].origin[:2], z, at[key].heading)
    _temple(axes("temple", _terrace(ground, at["temple"])))
    _villa(axes("villa", _level(ground, at["villa"], -9.5, 9.5, -7.0, 21.6)))
    _mansion(axes("mansion", _level(ground, at["mansion"], -20.8, 29.2, -8.0, 29.7) + 0.04))
    _office(axes("office", _level(ground, at["office"], -12.6, 9.4, -4.0, 21.8) + 0.04))
    _yards(mesh, frame, ground, features, at)
    _street(mesh, frame, ground)
    return mesh


def build_far(frame, ground, features) -> Mesh:
    """Bodies and roofs only."""
    mesh = Mesh()
    at = _axes(frame, features)
    for height, points in _rows(frame):
        z = float(np.median(ground(points[:, 0], points[:, 1])))
        mesh.prism(points, z - 2, z + height, "plaster", tone("#b9ae9e"), top="concrete", top_colour=tone("#8f8b82"))
    for key, (x0, x1, y0, y1), eave, rise, wall, roof in (("temple", (-11.4, 11.4, 0, 7.4), 4.2, 2.6, YELLOW, GOLD), ("temple", (-11.4, 11.4, 16.4, 28.2), 4.6, 3.2, tone("#a8553c"), GOLD), ("villa", (-8.9, 8.9, 0, 9.9), 7.9, 1.9, WASHED, RED_TILE),
                                                         ("villa", (-5.8, 4.1, 9.9, 21.5), 7.5, 1.7, WASHED, RED_TILE), ("mansion", (-18, 25.6, 20.6, 29.5), 3.4, 2.2, ORANGE, ROOF), ("mansion", (-18, -8.4, 0, 20), 3.0, 1.6, ORANGE, ROOF),
                                                         ("mansion", (8.8, 25.6, 0, 20), 3.0, 1.6, ORANGE, ROOF), ("office", (-12.4, 9.3, 0, 21.6), 3.2, 2.0, tone("#c9c2b4"), ROOF)):
        base = at[key].world([(x0, y0, 0), (x1, y1, 0)])
        m = H.Placed(mesh, *at[key].origin[:2], float(np.median(ground(base[:, 0], base[:, 1]))), at[key].heading)
        H.block(m, x0, x1, y0, y1, -2.0, eave, "plaster", wall)
        H.plain_roof(m, x0 - 0.5, x1 + 0.5, y0 - 0.5, y1 + 0.5, eave, rise, 0.4, colour=roof)
    return mesh


def trees(frame, features) -> list[dict]:
    """Palms and shrubs in the garden of the villa, trees before the gate of 天水堂."""
    at = _axes(frame, features)
    return H.plants(at["villa"], "broadleaf", [(-7.6, -5.2)], 4.0) + H.plants(at["villa"], "shrub", [(-8.0, -2.6), (-5.6, -2.4), (5.8, -2.6), (8.0, -2.2), (-3.9, -6.4), (3.9, -6.4)], 0.9) + \
        H.plants(at["mansion"], "broadleaf", [(-6.5, 1.8), (-13.0, -5.0), (12.0, -5.5), (20.0, -6.0)], 4.5) + H.plants(at["mansion"], "shrub", [(-7.5, 0.0), (-5.0, 0.4), (4.4, 1.2), (6.6, 1.0)], 1.0) + H.plants(at["office"], "broadleaf", [(5.4, -4.0), (-6.6, -3.6)], 4.0)
