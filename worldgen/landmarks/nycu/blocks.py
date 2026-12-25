"""The teaching buildings, institutes and halls of residence: storeys and look of each, with windows set into the walls.

Outlines and most storeys come from the map, heights from the national 3D map, colours and kinds of wall from photographs.
"""

from __future__ import annotations

import numpy as np
from shapely.geometry import Polygon
from shapely.geometry.polygon import orient

from ...colour import to_linear
from ..nthu import kit as K
from ..nthu.buildings import GRID, RIBBON, SHEET, WARD, as_surveyed, parts, raise_block
from . import garden
from . import parts as P

BEIGE, SAND, ASH, SLATE = (0.47, 0.41, 0.32), (0.52, 0.44, 0.31), (0.33, 0.33, 0.32), (0.15, 0.18, 0.21)
STOREY = 3.6  # metres, estimated
CLAY, RUST = (0.185, 0.060, 0.045), (0.36, 0.125, 0.065)  # glazed tiles
# The houses of the seventies: a cream frame of concrete, filled with dark red tiles below the windows.
FRAME = dict(RIBBON, wall=(0.49, 0.45, 0.365), pier_colour=(0.52, 0.48, 0.395), surface="plaster", stripes=((0.0, 0.98, CLAY, "tiles"),), glass=K.FRAME_GREY)
CURTAIN = dict(surface="painted_metal", bay=2.8, pier=0.16, sill=0.55, head=0.30, depth=0.16, corner=0.3, parapet=0.9)


def tone(code: str) -> tuple:
    """Linear colour of the shade that an aerial photograph shows in the sun."""
    return tuple(round(float(v) * 0.85, 3) for v in to_linear([int(code[i:i + 2], 16) / 255 for i in (1, 3, 5)]))


# name: storeys, metres per storey, look; door: a point in front of the entrance, in metres of the campus; a house without one gets its door beside a path.
TABLE: dict[str, dict] = {
    "工程三館": dict(storeys=8, door=(292, -350), wide=5.2, porch=dict(guide=False), look=dict(GRID, wall=(0.53, 0.51, 0.45), surface="plaster", bay=3.4, pier=0.8, sill=1.1, head=0.6, units=0.24, stripes=((0.72, 1.04, RUST, "tiles"),))),
    "工程四館": dict(storeys=9, door=(232, -348), wide=5.2, porch=dict(guide=False), look=dict(GRID, wall=(0.37, 0.285, 0.245), bay=5.4, pier=1.1, split=2, sill=1.15, head=0.7, depth=0.8, pier_colour=(0.395, 0.31, 0.27), units=0.09)),
    "工程五館": dict(storeys=10, look=dict(RIBBON, wall=BEIGE, bay=5.2, pier=1.0, band_out=0.12, band=(0.36, 0.30, 0.26))),
    "工程六館": dict(storeys=7, sh=3.9, look=dict(GRID, wall=(0.36, 0.295, 0.215), surface="mosaic", bay=3.3, pier=0.95, sill=0.95, head=0.75, depth=0.7, glass=K.FRAME_GREY)),
    "綜合一館": dict(storeys=11, look=dict(GRID, wall=BEIGE, bay=3.8, pier=1.2)),
    "管理二館": dict(storeys=6, look=dict(RIBBON, wall=BEIGE, bay=5.0, pier=0.9)),
    "科學三館": dict(storeys=9, look=dict(RIBBON, wall=ASH, bay=4.6, pier=0.8, band=P.PALE, pier_colour=SLATE)),
    "科學二館": dict(storeys=5, door=(174, -161), look=dict(GRID, wall=P.PALE, bay=3.6, pier=0.9, band=(0.22, 0.32, 0.38), pier_colour=P.WHITE)),
    "田家炳光電大樓": dict(storeys=8, look=dict(GRID, wall=(0.140, 0.149, 0.180), bay=4.4, pier=2.2, sill=1.75, head=0.95, depth=0.25)),
    "交映樓": dict(storeys=7, look=dict(RIBBON, wall=SLATE, bay=4.2, pier=0.5, depth=0.25)),
    "電子資訊大樓": dict(storeys=8, look=dict(GRID, wall=(0.48, 0.45, 0.37), bay=3.9, pier=0.8, sill=0.75, head=0.55, depth=0.8, glass=K.FRAME_GREY)),
    "人社三館": dict(storeys=6, look=dict(CURTAIN, surface="concrete", wall=(0.47, 0.47, 0.455), bay=7.2, pier=4.2, corner=2.4, sill=0.3, head=0.3, depth=0.8, split=2, mullion=0.12)),
    "研三舍": dict(storeys=11, sh=3.3, look=dict(WARD, wall=(0.35, 0.345, 0.33), surface="concrete", bay=3.8, pier=0.9)),
    "研二舍": dict(storeys=8, sh=3.3, look=dict(WARD, wall=BEIGE)),
    "學十二舍": dict(storeys=7, sh=3.2, look=dict(WARD, wall=BEIGE)),
    "學生十三舍": dict(storeys=9, sh=3.2, look=dict(WARD, wall=(0.245, 0.080, 0.055), stripes=((-0.68, 0.55, (0.34, 0.33, 0.31), "concrete"),))),
    "女二舍A棟": dict(storeys=10, sh=3.2, look=dict(WARD, wall=SAND)),
    "女二舍B棟": dict(storeys=10, sh=3.2, look=dict(WARD, wall=SAND)),
    "科學一館": dict(storeys=4, sh=3.5, look=dict(FRAME, bay=4.2, pier=0.7, split=2)),
    "工程一館": dict(storeys=3, sh=3.6, look=dict(FRAME, bay=4.0, pier=0.6, split=2, units=0.15)),
    "工程二館": dict(storeys=4, sh=3.8, look=dict(FRAME, bay=4.0, pier=0.6, split=2, units=0.15)),
    "資訊技術服務中心": dict(storeys=3, sh=3.8, look=dict(FRAME, wall=(0.44, 0.43, 0.39), pier_colour=(0.46, 0.45, 0.41), bay=5.4, pier=0.6, split=2)),
    "人社一館": dict(storeys=4, sh=3.6, look=dict(FRAME, bay=4.6, pier=0.6, split=2, glass=K.FRAME_WHITE)),
    "人社二舘": dict(storeys=4, sh=3.5, door=(545, -379), wide=5.0, deep=4.4, porch=dict(colour=(0.060, 0.060, 0.062), surface="painted_metal", fascia=1.1, wing=3.0, ink=K.GOLD), look=dict(FRAME, wall=(0.47, 0.40, 0.235), pier_colour=(0.49, 0.42, 0.25), bay=4.4, pier=0.8, split=2, units=0.12, glass=K.FRAME_WHITE)),
    "管理一館": dict(storeys=5, sh=3.5, look=dict(RIBBON, wall=(0.41, 0.41, 0.395), bay=5.6, pier=1.3, split=2)),
    "固態電子系統大樓": dict(storeys=4, sh=3.9, look=dict(GRID, wall=(0.58, 0.575, 0.55), bay=3.1, pier=1.25, sill=1.05, head=0.85, depth=0.3, glass=K.FRAME_WHITE)),
    "奈米電子研究大樓": dict(storeys=6, sh=3.9, look=dict(RIBBON, wall=P.WHITE, bay=6.4, pier=1.4)),
    "土木結構實驗室": dict(storeys=6, sh=3.4, look=dict(RIBBON, wall=BEIGE, bay=5.0, pier=1.2, glass=K.FRAME_GREEN)),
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
    "游泳館": dict(storeys=2, sh=4.15, look=dict(RIBBON, wall=tone("#e6e7e4"), bay=5.0, pier=0.8, band=(0.29, 0.43, 0.46), parapet=0.65), roof=P.PALE),
    "羽球館": dict(storeys=3, sh=3.4, look=dict(RIBBON, wall=tone("#d8d6cf"), bay=5.4, pier=2.4, sill=2.0, surface="painted_metal"), roof=SHEET),
    "小木屋鬆餅": dict(storeys=1, sh=3.4, look=dict(RIBBON, wall=K.PLANK, surface="wood", bay=2.8, pier=0.4, parapet=0.3), roof=(0.16, 0.10, 0.07)),
}


# Spacing of the deep fins in window bays. The narrow ones on the old labs shade every window.
FINS = {"科學一館": 2, "科學二館": 1, "管理二館": 1, "綜合一館": 3}
LABS = {"奈米電子研究大樓", "田家炳光電大樓", "交映樓"}
PLAIN = {"工程三館", "工程六館", "電子資訊大樓", "人社三館", "固態電子系統大樓", "田家炳光電大樓", "工程一館", "科學一館", "綜合一館"}  # without a slab over each row of windows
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


def _boxes(m, f, base, top, sh, bay, colour):
    """研三舍: balconies of raw concrete and closed boxes of dark sheet metal, set off from storey to storey, and three storeys of deep frames above them."""
    bays, dark = max(1, round(f.length / bay)), (0.105, 0.105, 0.108)
    span, crown = f.length / bays, top - 3 * sh
    for z in np.arange(crown, top + 0.1, sh):
        f.box(m, 0.1, f.length - 0.1, -0.01, 0.95, z - 0.28, z, "concrete", colour, solid=False)
    for s in np.arange(1, 2 * bays) * span / 2:
        f.box(m, s - 0.11, s + 0.11, -0.01, 0.92, crown, top - 0.28, "concrete", colour, solid=False)
    for k, z in enumerate(np.arange(base + sh, crown - 0.1, sh)):
        for i in range(bays):
            kind, a = (i * 5 + k * 3 + i // 4) % 7, i * span
            if kind in (0, 1, 4):
                f.box(m, a + 0.15, min(a + 1.55 * span, f.length - 0.15), -0.01, 1.25, z - 0.25, z + 0.95, "concrete", colour, solid=False)
            elif kind == 3:
                f.box(m, a + 0.4 * span, a + 1.0 * span, -0.01, 1.45, z - 0.25, z + sh - 0.3, "painted_metal", dark, solid=False)


def _shades(m, name, f, spec, base, top, ground=True, ends=True, whole=None):
    """What stands out from one side of a block. ground: it stands on the earth, ends: nothing stands on it, whole: the outline of the ground floor."""
    style, sh = spec["look"], spec["sh"]
    if name == "研三舍":
        _boxes(m, f, base if ground else base - sh, top, sh, style["bay"], style["wall"])
        return
    if "舍" in name:
        _balconies(m, f, base if ground else base - sh, top, sh, max(1, round(f.length / style["bay"])), style["wall"], spec["storeys"] > 6)
        return
    if name in FINS:
        for x in K.lattice(f.at(0), f.at(f.length), style["bay"], whole)[::FINS[name]]:
            f.box(m, x - 0.13, x + 0.13, -0.01, 0.84, base + sh - 0.15 if ground else base, top + 0.65 * ends, "concrete", style.get("pier_colour", style["wall"]), solid=False)
    if name == "工程六館" and ends:  # sunshades of steel over the two upper storeys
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


def _globes(m, door, spec):
    """Three balls of polished steel on white feet stand in the grass on the other side of the steps of 工程四館."""
    out, side = K.outward(door.heading), K.rightward(door.heading)
    for right, ahead, r, high in ((3.4, 4.6, 0.42, 1.05), (4.6, 6.0, 0.24, 0.55), (2.8, 6.6, 0.18, 0.38)):
        x, y = door.place - side * (spec["wide"] / 2 + right) + out * (spec.get("deep", 2.6) + ahead)
        z, turn = m.at(x, y), np.linspace(-np.pi / 2 + 0.25, np.pi / 2, 11)
        m.lathe((x, y, z - 0.3), [(0.55 * r, 0.0), (0.55 * r, 0.3), (0.22 * r, 0.3 + 0.6 * high), (0.35 * r, 0.3 + high)], "plaster", (0.62, 0.62, 0.60), segments=14, smooth=True)
        m.lathe((x, y, z + high + 0.93 * r), [(r * np.cos(t), r * np.sin(t)) for t in turn], "gold", (0.60, 0.61, 0.62), segments=20, smooth=True)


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
    K.write(m, name, (*(c + u * long * 0.55 + n * 0.5), base + sh - 0.47), turn(n), 0.33, 0.03, "painted_metal", (0.62, 0.62, 0.60), "hei")  # on the edge of the canopy
    K.guide_board(m, *(spot := c + u * (long + 1.6) + n * (deep + 1.2)), m.at(*spot), turn(n), name)
    m.stamp(garden.picnic(), [(*(c + u * s + n * t), base) for s, t in ((2.0, 5.4), (long - 1.7, 5.8), (long - 1.7, 3.0))], [turn(n) + 4, turn(n) - 6, turn(n) + 87])


def _porch(m, shape, spec, name) -> float:
    """固態電子系統大樓: the ground floor stands back behind round columns at the northern end of its long side to 環校道路, wide steps lead up to it."""
    f, sh, white = P.Face(*K.front(shape, 295)), spec["sh"], spec["look"]["wall"]
    s0, s1, back = 1.4, 26.6, 6.4
    room = Polygon(f.ring(s0, s1, -back, 0.5))
    base = K.level(m, shape)
    K.block(m, shape.difference(room), 1, sh, base=base, **{**spec["look"], "parapet": 0.0, "pipes": False})
    _, top = K.block(m, shape, spec["storeys"] - 1, sh, base=base + sh, foot=base + sh, **spec["look"])
    K.door(m, *f.at(15.0, 0.02 - back), f.heading, 5.0, base, 2.7)
    if m.far:
        return top
    inner = Polygon(f.ring(s0, s1, -back, 0.0))
    K.slab(m, inner, base - 1.6, base, "stone", (0.27, 0.265, 0.25))
    K.lid(m, inner, base + sh - 0.45, "plaster", (0.60, 0.60, 0.58), up=False)
    for s in np.arange(3.0, s1, 4.0):
        K.downlight(m, f.at(s, -back / 2), base + sh - 0.45, f.heading)
    f.box(m, s0, s1, -0.45, 0.0, base + sh - 0.62, base + sh, "mosaic", white)
    for s in (8.4, 16.4, 24.4):
        m.lathe((*f.at(s, -0.75), base), [(0.42, 0), (0.42, sh - 0.5)], "mosaic", white, segments=20, smooth=True)
    K.stairs(m, *f.at(12.4, 0.0), f.heading, 15.6, base, landing=0.7)
    for s in (4.0, 20.8):  # low walls hold the lawn beside the steps
        z = float(m.at(*f.at(s, 6.0)))
        f.box(m, s - 0.18, s + 0.18, 0.0, 5.6, z - 0.8, base + 0.35, "concrete", K.CONCRETE)
    z = [float(m.at(*f.at(s, 5.6))) for s in np.arange(21.0, f.length, 3.0)]
    f.box(m, 20.8, f.length, 5.3, 5.6, min(z) - 0.6, max(z) + 0.42, "concrete", K.CONCRETE)
    K.write(m, name, (*f.at(23.0, 0.02), base + sh + 0.12), f.heading, 0.72, 0.05, "painted_metal", (0.10, 0.095, 0.085), "kai")
    a, b = f.at(1.0, 7.2), f.at(-5.2, 7.2)
    z = float(max(m.at(*a), m.at(*b)))
    wall = P.Face(b, a)
    wall.box(m, 0, wall.length, -0.5, 0.0, z - 0.8, z + 1.55, "stone", K.GRANITE)
    K.write(m, "奈米中心", (*wall.at(wall.length * 0.52, 0.0), z + 0.86), f.heading, 0.46, 0.03, "painted_metal", (0.03, 0.03, 0.03), "kai")
    K.write(m, "Nano Facility Center", (*wall.at(wall.length * 0.52, 0.0), z + 0.58), f.heading, 0.17, 0.02, "painted_metal", (0.03, 0.03, 0.03), "serif")
    sides = [g for g in P.faces(shape.simplify(0.35)) if g.length >= 15]
    _roof(m, name, shape, sides, top)
    return top


def builder(name: str):
    spec = {"sh": STOREY, **TABLE[name]}
    spec["look"] = {"surface": "tiles" if "舍" in name or name.startswith("工程") else "mosaic", **spec["look"]}

    if name == "固態電子系統大樓":
        return lambda m, shape, ground: _porch(m, shape, spec, name)

    def build(m: K.Campus, shape: Polygon, ground) -> float:
        own = as_surveyed(shape, spec, name)
        base, top = raise_block(m, shape, own, name)
        if m.far or own["storeys"] < 2:
            return top
        if name in SIGNED and m.open is not None and m.open.doors:
            _name_wall(m, m.open.doors[0], name, SIGNED[name], own)
            if name == "工程四館":
                _globes(m, m.open.doors[0], own)
        if name == "第二餐廳":
            _canteen(m, shape, own, base, top, name)
            return top
        sh, highest = own["sh"], None
        for part, first, count, above in parts(own, shape):
            if first >= own["storeys"] or "舍" in name and count < 3:
                continue
            sides = [f for f in P.faces(part.simplify(0.35)) if f.length >= 15]
            for f in sides[:2 if "舍" in name else 5]:
                _shades(m, name, f, own, base + first * sh, base + (first + count) * sh, first == 0, above is None, shape)
            if first + count == own["storeys"] and (highest is None or part.area > highest[0].area):
                highest = part, sides
        if highest is not None:
            _roof(m, name, *highest, top)
        return top

    return build
