"""The City God Temple of Hsinchu, the Buddhist Falian Temple beside it, and the food hall that hides both from the street.

The map gives every hall and corridor with its outline. Heights are estimated from photos.
"""

from __future__ import annotations

import numpy as np
from shapely.geometry import Polygon

from ..mesh import Mesh
from . import _hsinchu_parts as H
from ._hsinchu_parts import Hall, tone

NAME = "新竹都城隍廟"
POSITION = (24.80433, 120.96613)
FLOODLIGHT = 0.18
SOURCES = [
    H.OSM,
    {"source": "維基百科：新竹都城隍廟（三川殿、正殿、後殿與鐘鼓樓的格局）", "license": "facts only", "credit": "Wikipedia contributors", "url": "https://zh.wikipedia.org/wiki/新竹都城隍廟"},
    {"source": "Photos in Category:Hsinchu City God Temple (proportions and colours, looked at only)", "license": "facts only", "credit": "Wikimedia Commons", "url": "https://commons.wikimedia.org/wiki/Category:Hsinchu_City_God_Temple"},
]
TEMPLE, MARKET = "新竹都城隍廟", "廟口小吃"
FACING = 282.0  # the temple looks west-north-west
DISHES = ("貢丸湯", "炒米粉", "肉圓", "潤餅", "魷魚羹", "肉燥飯", "燒麻糬", "蚵仔煎", "米粉湯", "四神湯", "鴨肉麵", "青草茶")
STEEL, SHEET = tone("#6f7672"), tone("#8d9694")
claim = H.Claim()


def _plan(features) -> tuple[H.Plot, dict, H.Plot]:
    """The precinct, the outlines of its halls in the axes of the precinct, and the food hall."""
    yard = max((f for f in features if f["kind"] == "amenity" and f["shape"] == "area" and f["tags"].get("name") == TEMPLE), key=lambda f: Polygon(f["points"]).area)
    plot = H.plot(yard["points"], FACING)
    flat = plot.placed(Mesh(), 0.0)
    halls = {}
    for f in H.around(features, Polygon(yard["points"]).buffer(1.0)):
        p = flat.local(*np.asarray(f["points"], float).T)
        x0, y0, x1, y1 = Polygon(p).minimum_rotated_rectangle.bounds
        x0, y0, x1, y1 = (*p.min(0) + 0.1, *p.max(0) - 0.1)
        halls[(f["tags"].get("name", ""), "left" if (x0 + x1) / 2 < 0 else "right", round(y0))] = (x0, x1, y0, y1)
    return plot, halls, H.plot(H.named(features, MARKET, near=(plot.x, plot.y), reach=90)["points"], FACING)


def _pick(halls: dict, name: str, side: str | None = None) -> tuple:
    return min(((k, v) for k, v in halls.items() if k[0] == name and side in (None, k[1])), key=lambda kv: kv[0][2])[1]


def amend(features) -> None:
    """The two plain houses at the southern edge of the precinct have two storeys."""
    for yard in [f for f in features if f["kind"] == "amenity" and f["shape"] == "area" and f["tags"].get("name") == TEMPLE]:
        for f in H.around(features, Polygon(yard["points"]).buffer(1.0)):
            if "name" not in f["tags"] and Polygon(f["points"]).area > 80:
                f["tags"].setdefault("building:levels", "2")


def site(frame, ground, features) -> list[dict]:
    plot, _, market = _plan(features)
    named = [f for f in H.around(features, Polygon(plot.ring(1.0))) if f["tags"].get("name") or Polygon(f["points"]).area < 40]
    claim.set(*(Polygon(f["points"]).buffer(0.5) for f in named), Polygon(market.ring(0.5)))
    both = np.vstack([plot.ring(1.0), market.ring(1.0)])
    hull = np.array(Polygon(both).convex_hull.exterior.coords)[:, :2]
    return [H.level(ground, hull, 10.0)]


def replaces(feature: dict) -> bool:
    return claim.holds(feature)


def _belfry(m: H.Placed, x: float, y: float, z: float, drum: bool) -> None:
    """The small upper pavilion of the bell or the drum."""
    r = 1.05
    H.block(m, x - r - 0.2, x + r + 0.2, y - r - 0.2, y + r + 0.2, z - 1.2, z, "wood", H.TEMPLE_RED)
    for i in (-1, 1):
        for j in (-1, 1):
            H.column(m, x + i * r, y + j * r, z, 1.9, 0.09, "wood", H.TEMPLE_RED, segments=8)
        H.block(m, x - r, x + r, y + i * r - 0.03, y + i * r + 0.03, z + 0.35, z + 0.5, "wood", H.RIDGE_GREEN, bottom=True, solid=False)
        H.block(m, x + i * r - 0.03, x + i * r + 0.03, y - r, y + r, z + 0.35, z + 0.5, "wood", H.RIDGE_GREEN, bottom=True, solid=False)
    if drum:
        m.beam((x - 0.5, y, z + 1.1), (x + 0.5, y, z + 1.1), 0.75, 0.75, "wood", tone("#a03022"), solid=False)
    else:
        m.lathe((x, y, z + 0.6), [(0.40, 0), (0.36, 0.15), (0.31, 0.6), (0.18, 0.8), (0.04, 0.85)], "painted_metal", tone("#5a5236"), segments=12, solid=False)
    H.hip_gable_roof(m, x - r - 0.75, x + r + 0.75, y - r - 0.6, y + r + 0.6, z + 1.9, 1.05, 0.6, lift=0.35, reach=1.3, crown=0.15, tail=0.3, ridge_height=0.28)


def _market(m: H.Placed, w: float, d: float) -> None:
    """A steel hall over the forecourt: rows of food stalls with their boards and lamps, and the lane to the temple doors."""
    a = w / 2
    H.block(m, -a, a, 0.0, d + 2.0, -1.4, 0.02, "stone", tone("#8f8a80"))
    for x in (-a + 0.3, -(a + 3.3) / 2, -3.3, 3.3, (a + 3.3) / 2, a - 0.3):  # none in the lane
        for y in np.linspace(0.4, d - 0.4, 5):
            H.block(m, x - 0.11, x + 0.11, y - 0.11, y + 0.11, 0.0, 5.0, "painted_metal", STEEL)
        m.beam((x, 0.3, 5.0), (x, d - 0.3, 5.0), 0.16, 0.34, "painted_metal", STEEL)
    for y in np.linspace(0.4, d - 0.4, 5):
        m.beam((-a + 0.2, y, 5.0), (a - 0.2, y, 5.0), 0.16, 0.30, "painted_metal", STEEL)
    # Two lean-to roofs and a raised strip of light over the lane
    for x0, x1, z0, z1 in ((-a - 0.7, -3.2, 5.2, 6.0), (3.2, a + 0.7, 6.0, 5.2)):
        m.quad((x0, -1.0, z0), (x1, -1.0, z1), (x1, d + 0.3, z1), (x0, d + 0.3, z0), "roof_metal", SHEET)
        m.quad((x0, d + 0.3, z0 - 0.1), (x1, d + 0.3, z1 - 0.1), (x1, -1.0, z1 - 0.1), (x0, -1.0, z0 - 0.1), "roof_metal", tone("#c6c9c4"))
        m.beam((x0, -1.0, z0 - 0.05), (x1, -1.0, z1 - 0.05), 0.12, 0.3, "painted_metal", STEEL)
    for s in (-1, 1):
        m.beam((s * 3.2, -1.0, 6.45), (s * 3.2, d + 0.3, 6.45), 0.04, 0.8, "glass", tone("#a8b8b4"), solid=False)
        lo, hi = sorted((s * 3.7, 0.0))
        z = {lo: 6.95 if s < 0 else 7.6, hi: 7.6 if s < 0 else 6.95}
        m.quad((lo, -1.2, z[lo]), (hi, -1.2, z[hi]), (hi, d + 0.5, z[hi]), (lo, d + 0.5, z[lo]), "roof_metal", SHEET)
        m.quad((lo, d + 0.5, z[lo] - 0.08), (hi, d + 0.5, z[hi] - 0.08), (hi, -1.2, z[hi] - 0.08), (lo, -1.2, z[lo] - 0.08), "roof_metal", tone("#d8dad4"))
    # Stalls
    dice = np.random.default_rng(1748)
    boards = (tone("#c23a24"), tone("#e0a92c"), tone("#2f6d52"), tone("#2d5a8c"), tone("#f0ead8"))
    n = 0
    for x in (-a + 2.6, -5.4, 5.4, a - 2.6):
        for y in np.arange(2.2, d - 2.6, 4.4):
            side = 1 if x < 0 else -1  # counters face the lane
            H.block(m, x - 0.45, x + 0.45, y - 1.6, y + 1.6, 0.0, 0.92, "painted_metal", tone("#b9bcbb"))
            H.block(m, x - 0.5, x + 0.5, y - 1.65, y + 1.65, 0.92, 0.97, "painted_metal", tone("#d6d8d6"))
            for k in np.arange(-1.2, 1.3, 0.6):
                m.lathe((x, y + k, 0.97), [(0.19, 0), (0.21, 0.02), (0.21, 0.26 + 0.1 * dice.random()), (0.17, 0.30)], "painted_metal", tone("#a7a9a8"), segments=8, solid=False)
            for k in (-1.6, 1.6):
                H.block(m, x - 0.04, x + 0.04, y + k - 0.04, y + k + 0.04, 0.9, 3.0, "painted_metal", STEEL, solid=False)
            shade = boards[n % len(boards)]
            H.block(m, x - 0.06, x + 0.06, y - 1.65, y + 1.65, 2.25, 3.0, "painted_metal", shade, bottom=True, solid=False)
            ink = tone("#f6eed8") if n % len(boards) != 4 else tone("#b02a1c")
            for turn in (1, -1):
                H.sign(m.side(x + turn * 0.07, y, 270.0 if turn > 0 else 90.0), DISHES[n % len(DISHES)], 0.0, 0.0, 2.40, 0.46, ink, "hei", depth=0.01)
            H.block(m, x + side * 0.3 - 0.05, x + side * 0.3 + 0.05, y - 1.3, y + 1.3, 2.12, 2.18, "lamp", tone("#fff2d8", 0.7), bottom=True, solid=False)
            for k in (-0.9, 0.9):  # a table with stools beside the counter
                tx = x + side * 1.55
                H.block(m, tx - 0.35, tx + 0.35, y + k - 0.55, y + k + 0.55, 0.70, 0.74, "wood", tone("#9a5a34"), bottom=True)
                H.block(m, tx - 0.04, tx + 0.04, y + k - 0.04, y + k + 0.04, 0.0, 0.7, "painted_metal", STEEL, solid=False)
                for q in (-0.3, 0.3):
                    m.lathe((tx + side * 0.6, y + k + q, 0.0), [(0.13, 0), (0.10, 0.44), (0.16, 0.44), (0.16, 0.48), (0.0, 0.48)], "painted_metal", tone("#a83426"), segments=8, solid=False)
            n += 1
    for y in np.arange(2.0, d, 3.4):
        for x in (-2.4, 2.4):
            H.lantern(m, x, y, 4.75, 0.26)


def build(frame, ground, features) -> Mesh:
    mesh = Mesh()
    plot, halls, food = _plan(features)
    floor = float(np.median(ground(*plot.ring().T)))
    m = plot.placed(mesh, floor + 0.12)
    _market(food.placed(mesh, floor + 0.02), food.width, food.depth)

    def put(which, side, **look):
        x0, x1, y0, y1 = _pick(halls, which, side)
        rise = look.pop("up", 0.0)
        H.hall(H.Placed(m, (x0 + x1) / 2, y0, rise, 180.0), Hall(x1 - x0, y1 - y0, **look))
        return x0, x1, y0, y1

    H.block(m, -plot.width / 2, plot.width / 2, 0.0, plot.depth, -1.2, -0.10, "stone", tone("#a39c90"))
    front = put("三川殿", "left", eave=4.4, rise=1.9, porch=2.2, back="open", name="都城隍廟", raised=1.35, lanterns=8)
    main = put("正殿", "left", eave=5.2, rise=3.0, porch=3.0, front="open", altar=True, name="金門保障", up=0.30, figures=1.0, lanterns=8)
    put("後殿", "left", eave=4.6, rise=1.9, porch=1.2, front="open", altar=False, up=0.45, figures=0.7, lanterns=4)
    put("三川殿", "right", eave=4.0, rise=1.2, porch=0.9, back="open", name="法蓮寺", figures=0.6, lanterns=5)
    put("法蓮寺", "right", eave=4.7, rise=2.4, porch=2.2, front="open", altar=True, up=0.30, lanterns=5)
    put("彌勒殿", "right", eave=4.5, rise=2.4, porch=2.0, altar=True, up=0.30, lanterns=4, name="彌勒殿")
    for (name, side, _), box in halls.items():
        x0, x1, y0, y1 = box
        if name in ("鼓樓", "鐘樓", "左廊", "右廊") or (not name and (x1 - x0) * (y1 - y0) < 40):
            inner = (front[0] + front[1]) / 2 if side == "left" else (sum(_pick(halls, "法蓮寺", "right")[:2]) / 2)
            H.corridor(m, box, 3.7 if y0 < main[3] else 3.9, 1.0 if (x0 + x1) / 2 < inner else -1.0)
            if name in ("鼓樓", "鐘樓"):
                _belfry(m, (x0 + x1) / 2, (y0 + y1) / 2 - 0.6, 5.1, name == "鼓樓")
    x0, x1, y0, y1 = _pick(halls, "金亭")
    x, y, r = (x0 + x1) / 2, (y0 + y1) / 2, (x1 - x0) / 2
    m.lathe((x, y, -0.3), [(r, 0), (r, 0.7), (r * 0.82, 0.8), (r * 0.82, 2.6), (r * 0.95, 2.7)], "brick", tone("#b0603f"), segments=6, smooth=False)
    m.lathe((x, y, 2.35), [(r * 1.35, 0), (r * 1.3, 0.08), (r * 0.75, 0.55), (r * 0.6, 0.6), (r * 0.6, 1.2), (r * 1.0, 1.25), (r * 0.5, 1.7), (0.1, 2.0), (0.14, 2.3), (0.02, 2.5)], "roof_tiles", H.TILE_RED, segments=6, smooth=False)
    middle = (front[0] + front[1]) / 2
    H.burner(m, middle, front[3] + 3.2, -0.1, 1.0)
    for s in (-1, 1):
        H.lion(m, middle + s * 3.3, front[2] - 0.75, -0.1, -s)
    return mesh
