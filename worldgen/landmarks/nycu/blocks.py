"""The teaching buildings, institutes and halls of residence: storeys and look of each, with windows set into the walls.

Outlines and most storeys come from the map, heights from the national 3D map, colours and kinds of wall from photographs.
"""

from __future__ import annotations

import numpy as np
from shapely.geometry import Polygon
from shapely.geometry.polygon import orient

from ...colour import to_linear
from ..nthu import kit as K
from ..nthu.buildings import GRID, RIBBON, SHEET, WARD, raise_block
from . import garden
from . import parts as P

BEIGE, SAND, ASH, SLATE = (0.47, 0.41, 0.32), (0.52, 0.44, 0.31), (0.33, 0.33, 0.32), (0.15, 0.18, 0.21)
STOREY = 3.6  # metres, estimated
CLAY, RUST, ORANGE = (0.185, 0.060, 0.045), (0.36, 0.125, 0.065), (0.40, 0.155, 0.030)  # glazed tiles
# The houses of the seventies: a cream frame of concrete, filled with dark red tiles below the windows.
FRAME = dict(RIBBON, wall=(0.49, 0.45, 0.365), pier_colour=(0.52, 0.48, 0.395), surface="plaster", stripes=((0.0, 0.98, CLAY, "tiles"),))
CURTAIN = dict(surface="painted_metal", bay=2.8, pier=0.16, sill=0.55, head=0.30, depth=0.16, corner=0.3, parapet=0.9)


def tone(code: str) -> tuple:
    """Linear colour of the shade that an aerial photograph shows in the sun."""
    return tuple(round(float(v) * 0.85, 3) for v in to_linear([int(code[i:i + 2], 16) / 255 for i in (1, 3, 5)]))


# name: storeys, metres per storey, look; door: a point in front of the entrance, in metres of the campus; a house without one gets its door beside a path.
TABLE: dict[str, dict] = {
    "工程三館": dict(storeys=8, door=(292, -350), wide=5.2, porch=dict(guide=False), look=dict(GRID, wall=(0.53, 0.51, 0.45), surface="plaster", bay=3.4, pier=0.8, sill=1.1, head=0.6, units=0.4, stripes=((0.72, 1.04, RUST, "tiles"),))),
    "工程四館": dict(storeys=9, door=(232, -348), wide=5.2, porch=dict(guide=False), look=dict(GRID, wall=(0.30, 0.235, 0.185), bay=5.4, pier=1.0, split=2, sill=1.05, head=0.65, pier_colour=(0.33, 0.265, 0.21), units=0.25)),
    "工程五館": dict(storeys=10, look=dict(RIBBON, wall=BEIGE, bay=5.2, pier=1.0, band_out=0.12, band=(0.36, 0.30, 0.26))),
    "工程六館": dict(storeys=7, sh=3.9, look=dict(GRID, wall=(0.36, 0.295, 0.215), surface="mosaic", bay=3.3, pier=0.95, sill=0.95, head=0.75, depth=0.7, glass=K.FRAME_GREY)),
    "綜合一館": dict(storeys=11, look=dict(GRID, wall=BEIGE, bay=3.8, pier=1.2)),
    "管理二館": dict(storeys=6, look=dict(RIBBON, wall=BEIGE, bay=5.0, pier=0.9)),
    "科學三館": dict(storeys=9, look=dict(RIBBON, wall=ASH, bay=4.6, pier=0.8, band=P.PALE, pier_colour=SLATE)),
    "科學二館": dict(storeys=5, door=(174, -161), look=dict(GRID, wall=P.PALE, bay=3.6, pier=0.9, band=(0.22, 0.32, 0.38), pier_colour=P.WHITE)),
    "田家炳光電大樓": dict(storeys=8, look=dict(RIBBON, wall=SLATE, bay=4.2, pier=0.5, depth=0.25)),
    "交映樓": dict(storeys=7, look=dict(RIBBON, wall=SLATE, bay=4.2, pier=0.5, depth=0.25)),
    "電子資訊大樓": dict(storeys=8, look=dict(GRID, wall=(0.48, 0.45, 0.37), bay=3.9, pier=0.8, sill=0.75, head=0.55, depth=0.8, glass=K.FRAME_GREY)),
    "人社三館": dict(storeys=6, look=dict(CURTAIN, surface="concrete", wall=(0.47, 0.47, 0.455), bay=7.2, pier=4.2, corner=2.4, sill=0.3, head=0.3, depth=0.8, split=2, mullion=0.12)),
    "研三舍": dict(storeys=11, sh=3.3, look=dict(WARD, wall=(0.41, 0.41, 0.395), surface="plaster")),
    "研二舍": dict(storeys=8, sh=3.3, look=dict(WARD, wall=BEIGE)),
    "學十二舍": dict(storeys=7, sh=3.2, look=dict(WARD, wall=BEIGE)),
    "學生十三舍": dict(storeys=9, sh=3.2, look=dict(WARD, wall=(0.245, 0.080, 0.055), stripes=((-0.45, 0.25, (0.40, 0.385, 0.355), "concrete"),))),
    "女二舍A棟": dict(storeys=10, sh=3.2, look=dict(WARD, wall=SAND)),
    "女二舍B棟": dict(storeys=10, sh=3.2, look=dict(WARD, wall=SAND)),
    "科學一館": dict(storeys=4, sh=3.5, look=dict(FRAME, bay=4.2, pier=0.7, split=2)),
    "工程一館": dict(storeys=3, sh=3.6, look=dict(FRAME, bay=4.0, pier=0.6, split=2, units=0.25)),
    "工程二館": dict(storeys=4, sh=3.8, look=dict(FRAME, bay=4.0, pier=0.6, split=2, units=0.25)),
    "資訊技術服務中心": dict(storeys=3, sh=3.8, look=dict(FRAME, wall=(0.44, 0.43, 0.39), pier_colour=(0.46, 0.45, 0.41), bay=5.4, pier=0.6, split=2)),
    "人社一館": dict(storeys=4, sh=3.6, look=dict(FRAME, bay=4.6, pier=0.6, split=2, glass=K.FRAME_DARK)),
    "人社二舘": dict(storeys=4, sh=3.5, door=(545, -379), wide=5.0, deep=4.4, porch=dict(colour=(0.060, 0.060, 0.062), surface="painted_metal", fascia=1.1, wing=3.0, ink=K.GOLD), look=dict(FRAME, wall=(0.47, 0.40, 0.235), pier_colour=(0.49, 0.42, 0.25), bay=4.4, pier=0.8, split=2, units=0.2)),
    "管理一館": dict(storeys=5, sh=3.5, look=dict(RIBBON, wall=(0.41, 0.41, 0.395), bay=5.6, pier=1.3, split=2)),
    "固態電子系統大樓": dict(storeys=4, sh=3.9, look=dict(GRID, wall=(0.60, 0.61, 0.60), bay=2.9, pier=1.45, sill=1.15, head=0.95, depth=0.3)),
    "奈米電子研究大樓": dict(storeys=6, sh=3.9, look=dict(RIBBON, wall=P.WHITE, bay=6.4, pier=1.4)),
    "土木結構實驗室": dict(storeys=6, sh=3.4, look=dict(RIBBON, wall=BEIGE, bay=5.0, pier=1.2)),
    "環境工程研究所": dict(storeys=6, sh=3.6, look=dict(GRID, wall=P.CREAM, bay=3.8, pier=1.2)),
    "防災工程研究中心": dict(storeys=3, sh=3.1, look=dict(RIBBON, wall=P.PALE, bay=4.4, pier=0.8)),
    "服務大樓": dict(storeys=5, sh=3.3, look=dict(WARD, wall=P.CREAM)),
    "水質淨化廠": dict(storeys=2, sh=4.0, look=dict(RIBBON, wall=P.CREAM, bay=5.0, pier=1.6, sill=1.6), roof=SHEET),
    "第三招待所": dict(storeys=4, sh=3.1, look=dict(WARD, wall=P.CREAM)),
    "學生七舍": dict(storeys=4, sh=3.0, look=dict(WARD, wall=P.WHITE)),
    "學生八舍": dict(storeys=5, sh=3.3, look=dict(WARD, wall=P.CREAM)),
    "學生九舍": dict(storeys=5, sh=3.3, look=dict(WARD, wall=P.CREAM)),
    "學生十舍": dict(storeys=5, sh=3.5, look=dict(WARD, wall=P.CREAM)),
    "學生十一舍": dict(storeys=6, sh=3.4, look=dict(WARD, wall=BEIGE)),
    "研一舍": dict(storeys=6, sh=3.4, look=dict(WARD, wall=BEIGE)),
    "竹軒宿舍": dict(storeys=5, sh=3.4, look=dict(WARD, wall=P.TAN)),
    "交誼廳與自習室": dict(storeys=2, sh=3.6, look=dict(RIBBON, wall=P.CREAM, bay=3.6, pier=0.5)),
    "第二餐廳": dict(storeys=3, sh=3.5, look=dict(RIBBON, surface="concrete", wall=(0.33, 0.33, 0.315), bay=5.2, pier=1.7, corner=1.0, sill=0.75, head=0.55, depth=0.2, parapet=1.1, ground="glass", ledge=0.0)),
    "學生活動中心": dict(storeys=6, sh=3.6, door=(466, -437), wide=5.0, deep=4.6, porch=dict(gable=1.5, saddle=("painted_metal", (0.13, 0.30, 0.25)), wing=2.4), look=dict(RIBBON, wall=(0.58, 0.58, 0.56), bay=5.0, pier=2.4)),
    "中正堂": dict(storeys=4, sh=3.9, door=(445, -241), wide=7.0, deep=4.6, porch=dict(surface="plaster", colour=(0.62, 0.62, 0.59), fascia=1.15, wing=11.0), look=dict(GRID, wall=ORANGE, surface="tiles", bay=6.4, pier=4.4, sill=1.5, head=0.9, blank=(90, 180))),
    "游泳館": dict(storeys=2, sh=4.15, look=dict(RIBBON, wall=tone("#e6e7e4"), bay=5.0, pier=0.8, band=(0.29, 0.43, 0.46), parapet=0.65), roof=P.PALE),
    "羽球館": dict(storeys=3, sh=3.4, look=dict(RIBBON, wall=tone("#d8d6cf"), bay=5.4, pier=2.4, sill=2.0, surface="painted_metal"), roof=SHEET),
    "24k": dict(storeys=3, sh=4.0, look=dict(RIBBON, wall=P.CREAM, bay=4.6, pier=0.5)),
    "小木屋鬆餅": dict(storeys=1, sh=3.4, look=dict(RIBBON, wall=K.PLANK, surface="wood", bay=2.8, pier=0.4, parapet=0.3), roof=(0.16, 0.10, 0.07)),
}


# Spacing of the deep fins in window bays. The narrow ones on the old labs shade every window.
FINS = {"科學一館": 2, "科學二館": 1, "管理二館": 1, "綜合一館": 3}
LABS = {"奈米電子研究大樓", "田家炳光電大樓", "交映樓"}
PLAIN = {"工程三館", "工程六館", "電子資訊大樓", "人社三館", "固態電子系統大樓", "工程一館", "科學一館", "中正堂", "綜合一館"}  # without a slab over each row of windows
SIGNED = {"工程三館": "Engineering Building 3", "工程四館": "Engineering Building 4"}  # their name stands on a wall of raw concrete beside the steps


def _balconies(m, f, base, top, sh, bays, colour, paired):
    """Recessed galleries on the older dorms, paired projecting bays on the towers."""
    span = f.length / bays
    for i in range(0, bays - 1, 4 if paired else 8):
        a, b = i * span + 0.35, min(bays, i + (2 if paired else 7)) * span - 0.35
        for z in np.arange(base + sh, top - 0.1, sh):
            f.box(m, a, b, -0.03, 1.18, z - 0.24, z, "concrete", P.PALE, solid=False)
            f.box(m, a, b, 1.04, 1.18, z, z + 0.73, "tiles", colour, solid=False)
            m.beam(f.at(a, 1.11, z + 1.02), f.at(b, 1.11, z + 1.02), 0.06, 0.07, "painted_metal", P.STEEL, solid=False)
            for x in np.linspace(a, b, max(3, round((b - a) / span) + 1)):
                f.trim(m, x - 0.04, x + 0.04, 1.12, z + 0.73, z + 1.02)
        for x in (a, b):
            f.box(m, x - 0.08, x + 0.08, -0.02, 1.20, base + sh - 0.25, top, "concrete", colour, solid=False)
        f.box(m, a, b, 0, 1.25, top - 0.2, top + 0.05, "concrete", P.PALE, solid=False)


def _shades(m, name, f, spec, base, top):
    style, sh = spec["look"], spec["sh"]
    bays = max(1, round(f.length / style["bay"]))
    if "舍" in name:
        _balconies(m, f, base, top, sh, bays, style["wall"], spec["storeys"] > 6)
        return
    if name in FINS:
        for i in range(1, bays, FINS[name]):
            x = i * f.length / bays
            f.box(m, x - 0.13, x + 0.13, -0.01, 0.84, base + sh - 0.15, top + 0.65, "concrete", style.get("pier_colour", style["wall"]), solid=False)
    if name == "工程六館":  # sunshades of steel over the two upper storeys
        for z in np.arange(top - 2 * sh + 0.5, top - 0.2, 0.62):
            f.box(m, 0.3, f.length - 0.3, 0.30, 0.46, z, z + 0.09, "painted_metal", P.STEEL, solid=False)
    if name in PLAIN:
        return
    for z in np.arange(base + sh, top + 0.1, sh):
        deep = 1.42 if name == "學生活動中心" else 0.78 if name in LABS else 0.5
        h = z - style["head"] + 0.12
        f.box(m, 0.18, f.length - 0.18, 0, deep, h, h + 0.18, "concrete", style.get("band", style["wall"]), solid=False)
        if name in ("學生活動中心", "工程二館", "工程五館") and z < top - 1:
            f.box(m, 0.18, f.length - 0.18, deep - 0.14, deep, h + 0.18, z + 0.62, "tiles", style["wall"], solid=False)
        if name in LABS:
            f.trim(m, 0.1, f.length - 0.1, 0.035, h + 0.26, h + 0.46, SLATE)


def _roof(m, name, shape, sides, top):
    """Keep plant near a roof edge, off the central stair head and out of light wells."""
    if name == "游泳館":
        f = P.Face(*K.front(shape, 180))
        for x in np.arange(5, f.length - 4, 6):
            if shape.contains(Polygon(f.ring(x - 1, x + 1, -18, -4))):
                f.box(m, x - 0.85, x + 0.85, -18, -4, top, top + 0.47, "painted_metal", P.WHITE, solid=False)
                f.box(m, x - 0.74, x + 0.74, -17.8, -4.2, top + 0.47, top + 0.55, "glass", P.GLASS, solid=False)
        return
    if name == "中正堂":
        f = P.Face(*K.front(shape, 90))
        if shape.contains(Polygon(f.ring(1, f.length - 1, -34, -10))):
            f.box(m, 1, f.length - 1, -34, -10, top, top + 3.8, "tiles", ORANGE)
    if name == "工程六館":  # a thin flat roof on posts stands over the whole house, and a tower beside its corner
        inner, brim = P.shrink(shape, 2.2), shape.buffer(1.3, join_style="mitre")
        K.slab(m, Polygon(brim.exterior.coords, [inner.exterior.coords]), top + 3.1, top + 3.4, "painted_metal", (0.30, 0.27, 0.22))
        for f in P.faces(shape):
            for x in np.linspace(0.6, f.length - 0.6, max(2, round(f.length / 5.5) + 1)):
                f.box(m, x - 0.11, x + 0.11, -0.7, -0.48, top, top + 3.12, "painted_metal", P.STEEL)
        tower = Polygon(K.rect(155.0, -505.5, 10.0, 11.0))
        if shape.contains(tower):
            K.slab(m, tower, top, top + 10.5, "mosaic", (0.33, 0.265, 0.19))
    count = 5 if name in LABS else 2
    for f in sides:
        for x in np.arange(6, f.length - 4, 4.2):
            if not shape.contains(Polygon(f.ring(x - 2.1, x + 2.1, -7.5, -2.0))):
                continue
            P.cooling(m, f, x, -3.2, top, 1.35 if name in LABS else 0.85)
            count -= 1
            if not count:
                return


def _name_wall(m, door, name, english, spec):
    """A low wall of raw concrete beside the foot of the steps, with the name of the house in black letters."""
    out, side = K.outward(door.heading), K.rightward(door.heading)
    spot = door.place + out * (spec.get("deep", 2.6) + 3.4) + side * (spec["wide"] / 2 + 4.4)
    left, right = spot - side * 2.7, spot + side * 2.7
    z = max(m.at(*left), m.at(*right))
    for p, q, first, last in ((left, right, 1.75, 2.0), (right, left, 2.0, 1.75)):
        K.plate(m, p, q, Polygon([(0, z - 1.5), (5.4, z - 1.5), (5.4, z + last), (0, z + first)]), 0.13, 0.0, "concrete", (0.36, 0.36, 0.345))
    K.write(m, name, (*(spot + out * 0.13 + side * 1.0), z + 1.02), door.heading, 0.50, 0.035, "painted_metal", (0.03, 0.03, 0.03), "hei")
    K.write(m, english, (*(spot + out * 0.13 + side * 1.0), z + 0.74), door.heading, 0.17, 0.02, "painted_metal", (0.03, 0.03, 0.03), "latin")


def terrace(shape: Polygon) -> np.ndarray | None:
    """The deck of 第二餐廳, in the corner between its two wings: four points, the first in the corner."""
    ring = np.asarray(orient(shape.simplify(1.5)).exterior.coords)[:-1, :2]
    a, b = np.roll(ring, 1, 0) - ring, np.roll(ring, -1, 0) - ring
    long = np.hypot(*a.T) * np.hypot(*b.T)
    inner = (a[:, 0] * b[:, 1] - a[:, 1] * b[:, 0] > 0) & (np.abs((a * b).sum(1)) < 0.25 * long)
    if not inner.any():
        return None
    k = int(np.argmax(np.where(inner, long, 0)))
    c, u, v = ring[k], 0.8 * a[k], 0.8 * b[k]
    return np.array([c, c + v, c + u + v, c + u])


def _canteen(m, shape, spec, base, top, name):
    """Screens of dark steel between windows that stand out like boxes, and tables on a deck of wood before the glass front."""
    look, sh, dark = spec["look"], spec["sh"], (0.060, 0.066, 0.072)
    for f in P.faces(shape.simplify(0.35)):
        bays = max(1, round(f.length / look["bay"]))
        if f.length < 4.5:
            continue
        for k in range(bays + 1):
            for s in k * f.length / bays + np.arange(-0.62, 0.7, 0.31):
                if 0.05 < s < f.length - 0.05:
                    f.box(m, s - 0.03, s + 0.03, 0.05, 0.24, base + sh - 0.1, top + 0.75, "painted_metal", dark, solid=False)
        f.box(m, 0, f.length, 0, 0.5, base + sh - 0.5, base + sh - 0.1, "painted_metal", dark, solid=False)
        for k in range(bays):
            s0, s1 = (k * f.length / bays + (0.85 if k else 1.0), (k + 1) * f.length / bays - (0.85 if k < bays - 1 else 1.0))
            for z in base + sh * np.arange(1, spec["storeys"]):
                z0, z1 = z + look["sill"], z + sh - look["head"]
                for q in ((s0 - 0.07, s1 + 0.07, z0 - 0.07, z0), (s0 - 0.07, s1 + 0.07, z1, z1 + 0.07), (s0 - 0.07, s0, z0, z1), (s1, s1 + 0.07, z0, z1)):
                    f.box(m, *q[:2], 0, 0.42, *q[2:], "painted_metal", dark, solid=False)
    deck = terrace(shape)
    if deck is None:
        return
    c, side, _, out = deck
    long, deep = np.hypot(*(side - c)), np.hypot(*(out - c))
    u, n = (side - c) / long, (out - c) / deep
    turn = lambda way: float(np.degrees(np.arctan2(*way)))
    K.slab(m, Polygon([c + (u + n) * 0.04, c + u * long + n * 0.04, c + u * long + n * deep, c + u * 0.04 + n * deep]), base - 1.4, base, "wood", (0.135, 0.050, 0.032))
    for place, way, wide in ((c + u * long / 2 + n * deep, n, long - 1.0), (c + u * long + n * (deep / 2 + 0.3), u, deep - 1.6)):
        K.stairs(m, *place, turn(way), wide, base, landing=0.02, cheeks=False)
    K.door(m, *(c + u * long * 0.55 + n * 0.02), turn(n), 4.4, base, 2.5)
    K.write(m, name, (*(c + u * long * 0.55 + n * 0.02), base + sh + 0.06), turn(n), 0.46, 0.04, "painted_metal", (0.03, 0.03, 0.03), "hei")
    K.guide_board(m, *(spot := c + u * (long + 1.6) + n * (deep + 1.2)), m.at(*spot), turn(n), name)
    m.stamp(garden.picnic(), [(*(c + u * s + n * t), base) for s, t in ((2.0, 5.4), (long - 1.7, 5.8), (long - 1.7, 3.0))], [turn(n) + 4, turn(n) - 6, turn(n) + 87])


def builder(name: str):
    spec = {"sh": STOREY, **TABLE[name]}
    spec["look"] = {"surface": "tiles" if "舍" in name or name.startswith("工程") else "mosaic", **spec["look"]}

    def build(m: K.Campus, shape: Polygon, ground) -> float:
        base, top = raise_block(m, shape, spec, name)
        if m.far or spec["storeys"] < 2:
            return top
        if name in SIGNED and m.open is not None and m.open.doors:
            _name_wall(m, m.open.doors[0], name, SIGNED[name], spec)
        if name == "第二餐廳":
            _canteen(m, shape, spec, base, top, name)
            return top
        sides = [f for f in P.faces(shape.simplify(0.35)) if f.length >= 15]
        for f in sides[:2 if "舍" in name else 5]:
            _shades(m, name, f, spec, base, top)
        _roof(m, name, shape, sides, top)
        return top

    return build
