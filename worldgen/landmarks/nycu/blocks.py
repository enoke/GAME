"""The teaching buildings, institutes and halls of residence: storeys and look of each, with windows set into the walls.

Outlines and most storeys come from the map, heights from the national 3D map, colours and kinds of wall from photographs.
"""

from __future__ import annotations

import numpy as np
from shapely import unary_union
from shapely.geometry import Polygon, box
from shapely.geometry.polygon import orient

from ...colour import to_linear
from ...indoors.house import whole
from ..nthu import kit as K
from ..nthu.buildings import GRID, RIBBON, SHEET, WARD, as_surveyed, parts, raise_block
from . import garden
from . import parts as P

BEIGE, SAND, ASH, SLATE = (0.47, 0.41, 0.32), (0.52, 0.44, 0.31), (0.33, 0.33, 0.32), (0.15, 0.18, 0.21)
STOREY = 3.6  # metres, estimated
CLAY, RUST = (0.320, 0.100, 0.092), (0.36, 0.125, 0.065)  # glazed tiles
# The houses of the seventies: a cream frame of concrete, filled with dark red tiles below the windows.
FRAME = dict(RIBBON, wall=(0.49, 0.45, 0.365), pier_colour=(0.52, 0.48, 0.395), surface="plaster", stripes=((0.0, 0.98, CLAY, "tiles"),), glass=K.FRAME_GREY)
CURTAIN = dict(surface="painted_metal", bay=2.8, pier=0.16, sill=0.55, head=0.30, depth=0.16, corner=0.3, parapet=0.9)


def tone(code: str) -> tuple:
    """Linear colour of the shade that an aerial photograph shows in the sun."""
    return tuple(round(float(v) * 0.85, 3) for v in to_linear([int(code[i:i + 2], 16) / 255 for i in (1, 3, 5)]))


# name: storeys, metres per storey, look; door: a point in front of the entrance, in metres of the campus; a house without one gets its door beside a path.
SOUTH_FRONT = (*((5.54 * k + 0.65, 5.54 * k + 4.89) for k in range(6)), (33.9, 35.6), *((5.54 * k + 0.65, 5.54 * k + 4.89) for k in range(8, 12)))  # windows of 管理一館, none where a part of it comes forward
TABLE: dict[str, dict] = {
    "工程三館": dict(storeys=8, door=(292, -350), wide=5.2, deep=0.5, porch=dict(sign="", wing=1.0, fascia=0.3, posts_=False, step=(0.20, 0.105, 0.075)), look=dict(GRID, wall=(0.60, 0.585, 0.53), surface="plaster", bay=3.4, pier=1.1, sill=1.05, head=1.15, depth=0.45, ledge=0.0, units=0.24, lintel=(0.70, "brick", (0.38, 0.125, 0.065)), stripes=((0.02, 0.05, (0.22, 0.215, 0.20)), (0.80, 0.83, (0.22, 0.215, 0.20))))),
    "工程四館": dict(storeys=9, door=(232, -348), wide=5.2, porch=dict(guide=False), look=dict(GRID, wall=(0.50, 0.425, 0.385), bay=5.4, pier=1.1, split=2, sill=1.15, head=0.7, depth=0.8, pier_colour=(0.53, 0.455, 0.415), units=0.09)),
    "工程五館": dict(storeys=10, look=dict(RIBBON, wall=BEIGE, bay=5.2, pier=1.0, band_out=0.12, band=(0.36, 0.30, 0.26))),
    "工程六館": dict(storeys=7, sh=3.9, door=(158, -462), wide=9.0, deep=3.6, porch=dict(colour=P.STEEL, surface="painted_metal", fascia=0.3, wing=1.2), look=dict(GRID, wall=(0.36, 0.295, 0.215), surface="mosaic", bay=3.3, pier=0.95, sill=0.95, head=0.75, depth=0.7, glass=K.FRAME_GREY)),
    "綜合一館": dict(storeys=11, look=dict(GRID, wall=BEIGE, bay=3.8, pier=1.2)),
    "管理二館": dict(storeys=6, look=dict(RIBBON, wall=BEIGE, bay=5.0, pier=0.9)),
    "科學三館": dict(storeys=9, yard=(120.0, -255.5), look=dict(RIBBON, wall=ASH, bay=4.6, pier=0.8, band=P.PALE, pier_colour=SLATE)),
    "科學二館": dict(storeys=5, door=(174, -161), look=dict(GRID, wall=P.PALE, bay=3.6, pier=0.9, band=(0.22, 0.32, 0.38), pier_colour=P.WHITE)),
    "田家炳光電大樓": dict(storeys=8, look=dict(GRID, wall=(0.140, 0.149, 0.180), bay=4.4, pier=2.2, sill=1.75, head=0.95, depth=0.25)),
    "交映樓": dict(storeys=7, look=dict(RIBBON, wall=SLATE, bay=4.2, pier=0.5, depth=0.25)),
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
    "資訊技術服務中心": dict(storeys=3, sh=3.8, look=dict(FRAME, wall=(0.47, 0.46, 0.42), pier_colour=(0.49, 0.48, 0.44), stripes=(), bay=5.4, pier=0.6, split=2, blank=((336.1, -274),))),
    "管理一館": dict(storeys=5, sh=3.5, roof=(0.40, 0.265, 0.215), door=(609.3, -338), wide=3.6, deep=0.5, porch=dict(sign="", wing=0.2, fascia=0.3, posts_=False), look=dict(RIBBON, wall=(0.47, 0.465, 0.45), surface="plaster", bay=5.6, pier=1.3, split=2, cover="roof_metal", sides=(((609.3, -336.1), dict(axes=SOUTH_FRONT)),))),
    "固態電子系統大樓": dict(storeys=4, sh=3.9, look=dict(GRID, wall=(0.58, 0.575, 0.55), surface="squares", bay=3.1, pier=1.25, sill=1.05, head=0.85, depth=0.3, glass=K.FRAME_WHITE, division=4)),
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
    "第二餐廳": dict(storeys=3, sh=3.5, look=dict(RIBBON, surface="concrete", wall=(0.46, 0.455, 0.43), bay=5.2, pier=1.7, corner=1.0, sill=0.75, head=0.55, depth=0.2, parapet=1.1, ground="open", ledge=0.0, glass=K.FRAME_DARK, division=10)),
    "學生活動中心": dict(storeys=6, sh=3.6, door=(580.3, -449.4), wide=5.0, deep=11.5, porch=dict(gable=1.5, saddle=("painted_metal", (0.13, 0.30, 0.25)), wing=2.4), look=dict(RIBBON, wall=(0.58, 0.58, 0.56), surface="squares", bay=5.0, pier=2.4, blank=((590.55, -430.0),))),
    "游泳館": dict(storeys=2, sh=4.15, look=dict(RIBBON, wall=tone("#e6e7e4"), bay=5.0, pier=0.8, band=(0.29, 0.43, 0.46), parapet=0.65), roof=P.PALE),
    "羽球館": dict(storeys=3, sh=3.4, look=dict(RIBBON, wall=tone("#d8d6cf"), bay=5.4, pier=2.4, sill=2.0, surface="painted_metal"), roof=SHEET),
    "小木屋鬆餅": dict(storeys=1, sh=3.4, look=dict(RIBBON, wall=K.PLANK, surface="wood", bay=2.8, pier=0.4, parapet=0.3), roof=(0.16, 0.10, 0.07)),
}


# Spacing of the deep fins in window bays. The narrow ones on the old labs shade every window.
FINS = {"科學一館": 2, "科學二館": 1, "管理二館": 1, "綜合一館": 3}
LABS = {"奈米電子研究大樓", "田家炳光電大樓", "交映樓"}
PLAIN = {"工程三館", "工程六館", "人社三館", "固態電子系統大樓", "田家炳光電大樓", "工程一館", "科學一館", "綜合一館"}  # without a slab over each row of windows
SIGNED = {"工程四館": "Engineering Building 4"}  # its name stands on a wall of raw concrete beside the steps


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
        _glass_stair(m, top)
    count = 5 if name in LABS else 2
    for f in sides:
        for x in np.arange(6, f.length - 4, 4.2):
            if not shape.contains(Polygon(f.ring(x - 2.1, x + 2.1, -7.5, -2.0))):
                continue
            P.cooling(m, f, x, -3.2, top, 1.35 if name in LABS else 0.85)
            count -= 1
            if not count:
                return


GLASS_STAIR = box(123.3, -478.5, 134.5, -472.7)  # with the way across to the house


def _glass_stair(m, top) -> None:
    """The stair tower of 工程六館. It stands free before the north-western corner, glass from the ground to a tall block under its top."""
    tan, east, (west, south, _, north) = (0.33, 0.265, 0.19), 131.1, GLASS_STAIR.bounds
    foot, high = float(m.at((west + east) / 2, north)) - 0.6, top + 3.6
    K.slab(m, box(west, south, east, north), foot, high, "mosaic", tan)
    K.slab(m, box(east, -478.2, 134.5, -474.7), foot, top, "mosaic", tan)  # the way across to the house
    for a, b, first in (((east, north), (west, north), 1.7), ((west, north), (west, south), 0.0)):
        a, b = np.array(a), np.array(b)
        last = float(np.hypot(*(b - a)))
        K.plate(m, a, b, box(first, foot + 1.0, last, high - 5.6), 0.12, 0.0, "glass", P.GLASS)
        for z in np.arange(foot + 1.0, high - 5.5, 1.28):
            K.plate(m, a, b, box(first, z, last + 0.1, z + 0.1), 0.26, 0.1, "painted_metal", P.STEEL, solid=False)
        for x in np.linspace(first, last, 4 if first else 3):
            K.plate(m, a, b, box(x - 0.05, foot + 1.0, x + 0.05, high - 5.6), 0.2, 0.1, "painted_metal", P.STEEL, solid=False)


def _name_wall(m, door, name, english):
    """A curved wall of raw concrete from the house to the footway, beside the steps, with the name in black letters, and a low one at the edge of the grass."""
    out, side, raw = K.outward(door.heading), K.rightward(door.heading), (0.40, 0.40, 0.385)
    at = lambda s, d: door.place - side * s + out * d
    line = K.curve([at(5.3, 1.5), at(5.4, 6.0), at(6.2, 11.0), at(7.8, 15.2)], 0.55)
    ground = m.at(*line.T)
    K.wall_along(m, line, ground - 1.2, np.maximum(float(ground.max()) + 1.5, float(ground[-1]) + 2.35), 0.24, "concrete", raw)
    i = len(line) - 5
    ahead = (line[i + 1] - line[i - 1]) / np.hypot(*(line[i + 1] - line[i - 1]))
    spot, heading = line[i] + np.array([ahead[1], -ahead[0]]) * 0.13, K.compass(line[i - 1], line[i + 1])
    if (K.outward(heading) @ side) > 0:  # it is read from the side away from the steps
        spot, heading = line[i] - np.array([ahead[1], -ahead[0]]) * 0.13, (heading + 180) % 360
    z = max(float(ground.max()) + 1.5, float(ground[-1]) + 2.35)
    K.write(m, name, (*spot, z - 0.78), heading, 0.50, 0.035, "painted_metal", (0.03, 0.03, 0.03), "hei")
    K.write(m, english, (*spot, z - 1.02), heading, 0.17, 0.02, "painted_metal", (0.03, 0.03, 0.03), "latin")
    low = K.along([at(15.4, 12.2), at(11.6, 13.8), at(12.6, 16.4)], 0.8)
    K.wall_along(m, low, m.at(*low.T) - 0.6, m.at(*low.T) + np.interp(np.arange(len(low)), (0, len(low) - 3, len(low) - 1), (0.5, 0.5, 0.16)), 0.34, "concrete", raw)


def _globes(m, door, spec):
    """Three balls of polished steel on white feet stand in the grass on the other side of the steps of 工程四館."""
    out, side = K.outward(door.heading), K.rightward(door.heading)
    for right, ahead, r, high in ((16.6, 4.8, 0.42, 1.05), (17.6, 6.4, 0.24, 0.55), (15.8, 6.6, 0.18, 0.38)):
        x, y = door.place - side * (spec["wide"] / 2 + right) + out * (spec.get("deep", 2.6) + ahead)
        z, turn = m.at(x, y), np.linspace(-np.pi / 2 + 0.25, np.pi / 2, 11)
        m.lathe((x, y, z - 0.3), [(0.55 * r, 0.0), (0.55 * r, 0.3), (0.22 * r, 0.3 + 0.6 * high), (0.35 * r, 0.3 + high)], "plaster", (0.62, 0.62, 0.60), segments=14, smooth=True)
        m.lathe((x, y, z + high + 0.93 * r), [(r * np.cos(t), r * np.sin(t)) for t in turn], "gold", (0.60, 0.61, 0.62), segments=20, smooth=True)


def planter(shape: Polygon) -> tuple:
    """The box of plants before the glass of 資訊技術服務中心: the wall it stands at, and from where to where."""
    f = P.Face(*K.front(shape, 0, near=(345, -286)))
    return f, 0.35, door_bay(f)[0] - 0.35


def door_bay(f: P.Face) -> tuple[float, float]:
    """The piers of that front between which the door of 資訊技術服務中心 lies."""
    piers = K.lattice(f.at(0), f.at(f.length), TABLE["資訊技術服務中心"]["look"]["bay"])
    k = int(np.searchsorted(piers, float((np.array([345, -286]) - f.a) @ f.u)))
    return float(piers[k - 1]), float(piers[k])


def _portico(m, shape, spec) -> tuple[float, float]:
    """資訊技術服務中心: behind a row of piers, two storeys of glass stand back below the third. Between them hangs a band of white metal, under it people walk in."""
    f, sh, look, back = P.Face(*K.front(shape, 0, near=(345, -286))), spec["sh"], spec["look"], 2.6
    left, right = door_bay(f)
    base, door = K.level(m, shape), (left + right) / 2
    low = whole(shape.difference(Polygon(f.ring(0.3, right, -back, 0.5))))[0]
    behind = f.at(right / 2, -back)
    glass = dict(bay=right / 3, split=3, mullion=0.09, corner=0.12, pier=0.12, pier_colour=P.PALE, band=P.PALE, surface="painted_metal", glass=K.FRAME_WHITE, division=2, pipes=False, ledge=0.0, depth=look["depth"])
    for k, own in enumerate((dict(glass, ground="glass", head=0.62), dict(glass, sill=0.06, head=0.45))):
        K.block(m, low, 1, sh, base=base + k * sh, foot=base + sh if k else None, **{**look, "parapet": 0.0, "sides": ((behind, own),)})
    top = base + 3 * sh
    K.block(m, shape, 1, sh, base=base + 2 * sh, foot=base + 2 * sh, below=shape, **{**look, "sides": ()})
    K.door(m, *f.at(door, 0.02 - back), f.heading, 3.6, base, 2.5, frame=(0.45, 0.45, 0.44))
    hall = Polygon(f.ring(0.3, right, -back, 0.0))
    K.slab(m, hall, base - 1.2, base - 0.01, "brick", RUST)
    if m.far:
        return base, top
    K.stairs(m, *f.at(door, -0.02), f.heading, right - left - 0.6, base, "brick", RUST, landing=0.02, cheeks=False)
    K.lid(m, hall, base + 2 * sh - 0.35, "wood", (0.035, 0.026, 0.020), up=False)
    f.box(m, 0.0, right, -0.3, 0.0, base + 2 * sh - 0.5, base + 2 * sh, look["surface"], look["wall"])
    for s in (0.3, *K.lattice(f.at(0), f.at(f.length), look["bay"])):
        if s < right + 0.1:
            f.box(m, s - 0.3, s + 0.3, -0.6, 0.0, base - 1.2, base + 2 * sh - 0.4, look["surface"], look["pier_colour"])
    for s in np.arange(2.8, right, 2.9):
        K.downlight(m, f.at(s, -1.3), base + 2 * sh - 0.35, f.heading)
    return base, top


def _computer_centre(m, shape, spec, base):
    """資訊技術服務中心: wide steps climb along a wall with panels of dark red tiles to a landing on the first floor. The wall says 資訊館, as the house was called."""
    f, sh, wall = P.Face(*K.front(shape, 90, near=(336, -274))), spec["sh"], spec["look"]["wall"]
    first = base + sh
    for s0, s1 in ((3.0, 9.2), (10.1, 17.6), (18.5, 26.0)):
        f.box(m, s0, s1, 0.0, 0.03, first + 0.6, base + spec["storeys"] * sh - 0.7, "tiles", CLAY, solid=False)
    for k, word in enumerate("資訊館"):
        K.write(m, word, (*f.at(6.6, 0.04), first + 4.5 - 1.5 * k), f.heading, 1.15, 0.06, "painted_metal", (0.60, 0.585, 0.53), "kai")
    f.box(m, 0.0, 8.5, 0.0, 3.9, base - 1.2, first, "concrete", wall)
    long = K.stairs(m, *f.at(8.5, 2.0), f.heading - 90, 3.4, first, "brick", RUST, landing=0.3, cheeks=("concrete", wall))
    if not m.far:  # the lowest five steps widen like a fan
        spot = f.at(8.5 + long - 5 * 0.34, 2.0)
        foot = float(m.at(*f.at(8.5 + long, 2.0)))
        for j in range(5):
            fan = Polygon(K.circle(*spot, 2.1 + 0.36 * j, 28)).intersection(Polygon(f.ring(8.5 + long - 5 * 0.34 - 0.4, 60.0, -9.0, 30.0))).difference(shape)
            K.slab(m, fan, foot - 0.5, foot + 0.16 * (5 - j) - 0.03, "brick", RUST)
    K.door(m, *f.at(1.6, 0.02), f.heading, 1.8, first, 2.4)
    f.rail(m, 0.1, 8.5, 3.75, first, 1.0)
    court = Polygon(terrace(shape)).difference(shape.buffer(0.05))  # slabs of washed gravel between bands of brick
    bands = unary_union([Polygon(K.rect(*f.at(s, out), 1.0, 90.0, f.heading + turn)) for s, out, turn in ((13.0, 6.0, 90), (13.0, 14.0, 90), (11.0, 10.0, 0), (22.0, 10.0, 0))]).intersection(court)
    slabs = court.difference(bands)
    K.carpet(m, slabs, 0.05, "concrete", (0.105, 0.094, 0.084), cell=4.0)
    for turn, long in ((0.0, 40.0), (90.0, 40.0)):
        joints = [Polygon(K.rect(*(f.at(20.0, 12.0) + (f.n if turn == 0.0 else f.u) * 1.25 * k), long, 0.05, f.heading + turn)) for k in range(-16, 17)]
        K.carpet(m, unary_union(joints).intersection(slabs), 0.06, "concrete", (0.165, 0.153, 0.138), cell=8.0)
    K.carpet(m, bands, 0.05, "brick", (0.20, 0.075, 0.048), cell=4.0)
    door = m.open.doors[0]
    a, b = K.front(shape, door.heading, near=door.place)
    front = P.Face(a, b)
    _, s0, s1 = planter(shape)
    for q in ((s0, s1, -0.2, 0.05), (s0, s1, -1.1, -0.95)):
        front.box(m, *q, base - 1.0, base + 0.5, "concrete", wall)
    front.box(m, s0, s1, -0.95, -0.2, base - 1.0, base + 0.42, "grass", (0.075, 0.062, 0.045))
    K.write(m, "資訊技術服務中心", (*front.at(door_bay(front)[0], 0.04), base + 6.6), front.heading, 0.50, 0.05, "painted_metal", (0.30, 0.30, 0.29), "kai", vertical=True)
    m.stamp(K.globe_lamp(), [(*f.at(7.8, 3.4), first), (*f.at(3.2, 3.4), first), (*(p := f.at(18.5, 4.6)), m.at(*p))])


def _broad_steps(m, shape, spec, base):
    """工程三館: a terrace before the door, broad steps along its whole edge, and at their right a wall of raw concrete with the name of the house."""
    door = m.open.doors[0]
    out, side = K.outward(door.heading), K.rightward(door.heading)
    at = lambda s, t: door.place + side * s + out * t
    left, right, deep, top, raw = -6.8, 4.2, 6.4, base - 0.16, (0.36, 0.36, 0.345)
    K.slab(m, Polygon([at(left, 0.02), at(right, 0.02), at(right, deep), at(left, deep)]), base - 1.9, top, "concrete", (0.34, 0.335, 0.315))
    K.stairs(m, *at((left + right) / 2, deep - 0.02), door.heading, right - left, top, colour=(0.33, 0.33, 0.31), tread=0.42, landing=0.02, cheeks=False)
    a, b = at(right + 0.3, 3.2), at(right + 0.3, 11.0)
    foot, high = float(min(m.at(*a), m.at(*b))) - 0.6, base + 1.15
    K.slab(m, Polygon([a, a - side * 0.3, b - side * 0.3, b]), foot, high, "concrete", raw)
    K.write(m, "工程三館", (*(at(right, 8.6)), high - 0.78), door.heading + 90, 0.50, 0.035, "painted_metal", (0.03, 0.03, 0.03), "hei")
    K.write(m, "Engineering Building 3", (*(at(right, 8.6)), high - 1.05), door.heading + 90, 0.17, 0.02, "painted_metal", (0.03, 0.03, 0.03), "latin")


def _management(m, shape, spec, base):
    """管理一館: a frame of concrete two storeys high before the door, with a gallery in it. Three red tiles and a board of lights carry the name and a welcome."""
    door, sh, wall = m.open.doors[0], spec["sh"], spec["look"]["wall"]
    f = P.Face(*K.front(shape, 180, near=door.place))
    s, out = float((door.place - f.a) @ f.u), 2.8
    left, right, first, top = s - 7.8, s + 2.7, base + sh, base + 2 * sh
    for x in (left, s - 2.7, right - 0.5):
        f.box(m, x, x + 0.5, out - 0.7, out, base - 1.5, top - 0.5, "concrete", wall)
    f.box(m, left, right, 0.0, out, first - 0.3, first, "concrete", wall)
    f.box(m, left, right, 0.0, out, top - 0.5, top + 0.35, "concrete", wall)
    f.box(m, left, s - 2.2, out - 0.16, out - 0.04, first, first + 0.75, "concrete", wall)
    f.box(m, s - 2.2, right - 0.5, out - 0.16, out - 0.04, base + 2.75, first + 0.75, "concrete", wall)
    f.rail(m, left + 0.5, right - 0.5, out - 0.1, first + 0.75, 0.34)
    for x, word in zip((-1.25, 0.0, 1.25), "館理管"):  # read from the right
        f.box(m, s + x - 0.31, s + x + 0.31, out - 0.05, out + 0.03, base + 2.86, base + 3.48, "tiles", RUST, solid=False)
        K.write(m, word, (*f.at(s + x, out + 0.03), base + 2.96), f.heading, 0.48, 0.03, "painted_metal", (0.56, 0.55, 0.50), "kai")
    f.box(m, s - 2.0, s + 2.1, out - 0.05, out + 0.10, first + 0.18, first + 0.62, "painted_metal", (0.02, 0.02, 0.022), solid=False)
    K.paint(m, "歡迎您~", (*f.at(s - 1.3, out + 0.11), first + 0.25), f.heading, 0.30, (0.95, 0.22, 0.02))
    K.downlight(m, f.at(s, out / 2), first - 0.3, f.heading)
    # At the right a plain wall comes forward, with broad windows towards its corner. At the left a cage of dark slats hides the machines for the cooling.
    end, dark, steel = right + 7.6, (0.030, 0.029, 0.029), (0.22, 0.30, 0.34)
    f.box(m, right, end, 0.0, out, base - 1.5, base + 3 * sh - 0.4, "concrete", wall)
    for z in (first + 0.15, top + 0.15):
        f.trim(m, end - 4.3, end - 0.12, out + 0.02, z, z + 1.9, (0.03, 0.036, 0.04), "glass")
        for x in (end - 4.3, end - 2.9, end - 0.18):
            f.box(m, x, x + 0.07, out, out + 0.06, z, z + 1.9, "painted_metal", K.FRAME_DARK, solid=False)
        for edge in (z - 0.04, z + 1.86):
            f.box(m, end - 4.3, end - 0.11, out, out + 0.06, edge, edge + 0.07, "painted_metal", K.FRAME_DARK, solid=False)
    for z in np.arange(first - 0.25, first + 2.35, 0.21):
        f.box(m, left - 5.6, left - 0.1, 0.35, 2.1, z, z + 0.05, "painted_metal", dark, solid=False)
    f.box(m, left - 5.4, left - 0.3, 0.45, 1.9, first - 0.4, first - 0.27, "painted_metal", dark)
    f.box(m, left - 0.1, s - 1.9, 0.0, 2.3, base - 1.6, base - 0.02, "concrete", (0.30, 0.29, 0.27))
    foot = left - 6.5  # of a ramp that comes up along the wall to the porch, between rails
    K.wall_along(m, np.array([f.at(foot, 1.5), f.at(left, 1.5)]), base - 1.6, np.array([m.at(*f.at(foot, 1.5)) + 0.02, base - 0.03]), 1.5, "concrete", (0.30, 0.29, 0.27))
    for across in (0.8, 2.2):
        low, high = np.array([*f.at(foot, across), m.at(*f.at(foot, across))]), np.array([*f.at(left - 0.1, across), base])
        for lift in (0.45, 0.68, 0.9):
            K.tube(m, [low + (0, 0, lift), high + (0, 0, lift)], 0.024, "painted_metal", steel, sides=5)
        for k in np.linspace(0.0, 1.0, 5):
            K.tube(m, [low * (1 - k) + high * k + (0, 0, z) for z in (-0.2, 0.9)], 0.024, "painted_metal", steel, sides=5)


def activity_site(m: K.Campus, shape: Polygon) -> list[dict]:
    """The square between the main door of 學生活動中心 and the road is level with its floor."""
    return [{"ring": np.array([(580.6, -458.5), (595.6, -458.5), (595.6, -443.2), (580.6, -443.2)]), "height": K.level(m, shape) - 0.12, "fade": 4.0}]


def _bollards(m, shape, spec, base):
    """學生活動中心: a row of short granite posts keeps the cars of 環校道路 off the square before the door. Another door leads into the garden with 九思亭."""
    door = m.open.doors[0]
    out, side = K.outward(door.heading), K.rightward(door.heading)
    K.entrance(m, shape, 495.5, -447.4, base, spec["sh"], 2.8, 1.8, colour=spec["look"]["wall"], surface="squares", stone=None, wing=1.6)
    for k in range(-6, 7):
        x, y = door.place + out * 15.0 + side * 1.55 * k
        z = m.at(x, y)
        m.lathe((x, y, z - 0.3), [(0.16, 0.0), (0.16, 0.92), (0.13, 0.98), (0.0, 0.99)], "stone", (0.40, 0.39, 0.365), segments=12, smooth=True)
    x, y = ART
    z, steel = m.at(x, y), (0.50, 0.50, 0.51)
    m.lathe((x, y, z - 0.2), [(1.95, 0.0), (1.95, 0.24), (1.6, 0.24)], "stone", K.GRANITE, segments=32, smooth=False)
    m.lathe((x, y, z), [(1.5, 0.04), (1.18, 0.86), (0.72, 0.86), (0.72, 1.12), (0.0, 1.12)], "gold", steel, segments=32, smooth=False)
    t = np.linspace(-0.6, 1.6 * np.pi, 22)
    for turned, dx, dz, r in ((25.0, -0.28, 0.52, 0.50), (150.0, 0.30, 0.42, 0.40), (75.0, 0.05, 1.18, 0.42)):  # open rings that lean on one another
        u = K.outward(turned)
        K.tube(m, [(x + dx + u[0] * r * np.cos(a), y + u[1] * r * np.cos(a), z + 1.12 + dz + r * np.sin(a)) for a in t], 0.12, "gold", steel, sides=8)


ART = (597.5, -436.0)  # the rings of polished steel on the lawn beside its main door
ENTRANCES = {"工程三館": _broad_steps, "資訊技術服務中心": _computer_centre, "管理一館": _management, "學生活動中心": _bollards}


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
        rows = []
        for z in base + sh * np.arange(1, spec["storeys"]):
            z0, z1, spans = z + look["sill"], z + sh - look["head"], []
            for k in range(bays):  # the pane in the middle of a window stands out in a box of concrete
                s = (k + 0.5) * f.length / bays
                spans.append((s - 0.77, s + 0.77))
                K.plate(m, f.a, f.at(f.length), box(s - 0.84, z0 - 0.16, s + 0.84, z1 + 0.07).difference(box(s - 0.77, z0, s + 0.77, z1)), 0.55, 0.0, "concrete", (0.35, 0.345, 0.325), solid=False)
            rows.append((z0, z1, spans))
        K._sashes(m, f.a, f.u, f.n, -0.5, look["glass"], rows, 1, look["division"])
    deck = terrace(shape)
    if deck is None:
        return
    c, side, _, out = deck
    long, deep = np.hypot(*(side - c)), np.hypot(*(out - c))
    u, n = (side - c) / long, (out - c) / deep
    turn = lambda way: float(np.degrees(np.arctan2(*way)))
    K.slab(m, Polygon([c + (u + n) * 0.04, c + u * long + n * 0.04, c + u * long + n * deep, c + u * 0.04 + n * deep]), base - 1.4, base, "wood", (0.112, 0.042, 0.028))
    for place, way, wide in ((c + u * long / 2 + n * deep, n, long - 1.0), (c + u * long + n * (deep / 2 + 0.3), u, deep - 1.6)):
        K.stairs(m, *place, turn(way), wide, base, landing=0.02, cheeks=False)
    K.door(m, *(c + u * long * 0.55 + n * 0.02), turn(n), 4.4, base, 2.5)
    K.write(m, name, (*(c + u * long * 0.55 + n * 0.5), base + sh - 0.47), turn(n), 0.33, 0.03, "painted_metal", (0.62, 0.62, 0.60), "hei")  # on the edge of the canopy
    K.guide_board(m, *(spot := c + u * (long + 1.6) + n * (deep + 1.2)), m.at(*spot), turn(n), name)
    m.stamp(garden.picnic(), [(*(c + u * s + n * t), base) for s, t in ((2.0, 5.4), (long - 1.7, 5.8), (long - 1.7, 3.0))], [turn(n) + 4, turn(n) - 6, turn(n) + 87])
    for way, along_, much in ((n, u, long), (u, n, deep)):  # lamps under the edge of the canopy, before the glass
        for s in np.arange(1.6, much - 0.8, 2.4):
            K.downlight(m, c + along_ * s + way * 0.34, base + sh - 0.5, turn(way))


# The parts of 固態電子系統大樓 after the survey, with their storeys. The rest of its outline has one.
SOLID_STATE = [([(590, -505), (616.5, -450), (632.4, -461.0), (620.9, -484.4), (630.6, -488.6), (622.8, -504.8), (613.0, -500.3), (609.6, -508.4)], 4),
               ([(604, -515), (624.7, -476.6), (674.4, -490.2), (661.9, -517.3), (668.0, -519.5), (661.5, -534.0)], 3), ([(668.0, -477.8), (680.0, -482.0), (674.4, -490.5), (664.2, -486.0)], 3), ([(624.6, -476.8), (631.9, -461.2), (668.0, -477.8), (664.2, -486.4)], 2)]


# Two flights of steps lead from the pavement of 環校道路 up to its porch: from, to along the front, and where they begin and end before it.
UPPER, LOWER = (7.4, 17.8, 0.7, 4.3), (0.9, 17.8, 6.9, 10.1)
FOOTWAY = 13.6  # so far before the front lies the kerb
WASHED = (0.30, 0.285, 0.26)  # cement with small stones in it


def forecourt(shape: Polygon) -> tuple[Polygon, Polygon]:
    """The steps before 固態電子系統大樓 and the pavement at their foot."""
    f = P.Face(*K.front(shape, 295))
    return Polygon(f.ring(LOWER[0], LOWER[1], 0.0, LOWER[3])), Polygon(f.ring(-2.0, f.length, LOWER[3], FOOTWAY))


def forecourt_site(m: K.Campus, shape: Polygon) -> list[dict]:
    """The pavement lies as high as the road beside it, and the ground stays below the steps."""
    f = P.Face(*K.front(shape, 295))
    place = lambda s0, s1, out0, out1, s: {"ring": np.array(f.ring(s0, s1, out0, out1)), "height": float(m.at(*f.at(s, 17.0))), "fade": 1.5}
    return [place(a, b, LOWER[3] + 0.6, FOOTWAY, (a + b) / 2) for a, b in ((-2.0, 8.0), (8.0, 20.0), (20.0, 34.0), (34.0, f.length))] + [place(LOWER[0] + 0.6, LOWER[1] - 1.2, 3.0, LOWER[3] + 0.6, 9.0)]


def _forecourt(m: K.Campus, f: P.Face, base: float) -> None:
    foot = float(m.at(*f.at(9.0, 17.0))) + 0.05
    count = round((base - foot) / 0.155)
    rise, half = (base - foot) / count, count - count // 2
    middle, low = base - half * rise, foot - 0.6
    step = lambda s0, s1, out0, out1, z, **more: K.slab(m, Polygon(f.ring(s0, s1, out0, out1)), low, z, "concrete", WASHED, **more)
    step(UPPER[0], UPPER[1], 0.0, UPPER[2], base)
    step(LOWER[0], LOWER[1], UPPER[3], LOWER[2], middle)
    step(LOWER[0], UPPER[0], 0.0, UPPER[3], base - 0.12)  # a block beside the narrower upper flight
    for (s0, s1, near, far), top, number in ((UPPER, base, half), (LOWER, middle, count - half)):
        deep = (far - near) / number
        for k in range(number):
            step(s0, s1, near + deep * k, near + deep * (k + 1), top - rise * (k + 1), solid=False)
        K.ramp(m, f.at((s0 + s1) / 2, near), f.at((s0 + s1) / 2, far + deep), low, top, top - rise * (number + 1), s1 - s0)
    line = np.array([f.at(LOWER[1] + 0.17, out) for out in (0.0, UPPER[2], UPPER[3], LOWER[2], LOWER[3] + 0.25)])
    K.wall_along(m, line, low, np.array([base + 0.35, base + 0.35, middle + 0.55, middle + 0.45, foot + 0.7]), 0.34, "concrete", K.CONCRETE)
    ends = np.linspace(LOWER[1] + 0.34, f.length, 5)
    line = np.array([f.at(s, LOWER[3] + 0.12) for s in ends])  # holds the lawn before the house
    paved = np.array([float(m.at(*f.at(s, 17.0))) for s in ends])
    K.wall_along(m, line, paved - 0.6, paved + 0.9, 0.25, "concrete", K.CONCRETE)
    wall = P.Face(f.at(1.5, 7.35), f.at(7.2, 7.35))
    wall.box(m, 0, wall.length, -0.6, 0.0, low, middle, "stone_blocks", (0.33, 0.32, 0.30))
    wall.box(m, 0, wall.length, -0.6, 0.0, middle, middle + 1.05, "stone", (0.42, 0.39, 0.35))
    K.write(m, "奈米中心", (*wall.at(wall.length * 0.36, 0.0), middle + 0.46), f.heading, 0.42, 0.03, "painted_metal", (0.03, 0.03, 0.03), "kai")
    K.write(m, "Nano Facility Center", (*wall.at(wall.length * 0.36, 0.0), middle + 0.2), f.heading, 0.16, 0.02, "painted_metal", (0.03, 0.03, 0.03), "serif")


def _porch(m, shape, spec, name) -> float:
    """固態電子系統大樓: the ground floor stands back behind round columns at the northern end of its long side to 環校道路."""
    f, sh, white = P.Face(*K.front(shape, 295)), spec["sh"], spec["look"]["wall"]
    s0, s1, back = 1.4, 26.6, 6.4
    room = Polygon(f.ring(s0, s1, -back, 0.5))
    base = K.level(m, shape)
    K.block(m, shape.difference(room), 1, sh, base=base, **{**spec["look"], "parapet": 0.0, "pipes": False})
    left, top = shape, base + spec["storeys"] * sh
    for ring, storeys in SOLID_STATE:  # behind the high front lie the hall with the clean rooms and lower sheds
        part = left.intersection(Polygon(ring))
        left = left.difference(Polygon(ring).buffer(0.01, join_style="mitre"))
        K.block(m, whole(part)[0], storeys - 1, sh, base=base + sh, foot=base + sh, below=shape, **spec["look"])
    K.door(m, *f.at(15.0, 0.02 - back), f.heading, 5.0, base, 2.7)
    if m.far:
        return top
    inner = Polygon(f.ring(s0, s1, -back, 0.0))
    K.slab(m, inner, base - 1.6, base, "stone", (0.27, 0.265, 0.25))
    K.lid(m, inner, base + sh - 0.45, "plaster", (0.60, 0.60, 0.58), up=False)
    for s in np.arange(3.0, s1, 4.0):
        K.downlight(m, f.at(s, -back / 2), base + sh - 0.45, f.heading)
    f.box(m, s0, s1, -0.45, 0.0, base + sh - 0.62, base + sh, "squares", white)
    for s in (8.4, 16.4, 24.4):
        m.lathe((*f.at(s, -0.75), base), [(0.42, 0), (0.42, sh - 0.5)], "squares", white, segments=20, smooth=True)
    _forecourt(m, f, base)
    K.write(m, name, (*f.at(23.0, 0.02), base + sh + 0.12), f.heading, 0.72, 0.05, "painted_metal", (0.10, 0.095, 0.085), "kai")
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
        base, top = _portico(m, shape, own) if name == "資訊技術服務中心" else raise_block(m, shape, own, name)
        if m.far or own["storeys"] < 2:
            return top
        if name in ENTRANCES and m.open is not None and m.open.doors:
            ENTRANCES[name](m, shape, own, base)
        if name in SIGNED and m.open is not None and m.open.doors:
            _name_wall(m, m.open.doors[0], name, SIGNED[name])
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
                if name == "資訊技術服務中心" and f.n[1] > 0.9 and part.boundary.distance(P.Point(345, -288.8)) < 1.0 and abs((f.a - (345, -288.8)) @ f.n) < 1.0:
                    continue  # its glass stands back behind piers
                _shades(m, name, f, own, base + first * sh, base + (first + count) * sh, first == 0, above is None, shape)
            if first + count == own["storeys"] and (highest is None or part.area > highest[0].area):
                highest = part, sides
        if highest is not None:
            _roof(m, name, *highest, top)
        return top

    return build
