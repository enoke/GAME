"""The ordinary buildings of the campus: outline from the map, storeys and look from photographs.

Storeys, floor heights and colours are read from photographs unless the map gives them. What has a shape of its own
is in specials.py.
"""

from __future__ import annotations

from shapely.geometry import Polygon

from . import kit as K

GRID = dict(wall=K.WHITE, bay=3.1, pier=1.15, sill=1.15, head=0.75, depth=0.5)
RIBBON = dict(wall=K.WHITE, bay=7.2, pier=0.55, sill=1.05, head=0.6, depth=0.35)
WARD = dict(bay=3.4, pier=1.5, sill=1.0, head=0.7, depth=0.35, parapet=1.1)
OLD_WHITE, WARM, SAND, ASH = (0.50, 0.49, 0.45), (0.46, 0.41, 0.34), (0.40, 0.33, 0.25), (0.24, 0.235, 0.225)
GREEN_ROOF, SHEET, RED_ROOF = (0.085, 0.115, 0.050), (0.42, 0.42, 0.41), (0.26, 0.085, 0.055)

# name: storeys, metres per storey, look; door: a point in front of the entrance; letters: words beside it; up: the storey it leads to.
TABLE: dict[str, dict] = {
    "第一綜合大樓: 行政大樓": dict(storeys=3, sh=3.7, look=dict(RIBBON, bay=5.4, sill=1.2, head=0.9), door=(14, 455), wide=7.0),
    "第四綜合大樓": dict(storeys=2, sh=3.8, look=dict(wall=OLD_WHITE, bay=4.0, pier=0.5, sill=1.1, head=0.7, depth=0.55, band=K.CREAM), door=(192, 566), wide=6.0),
    "創新育成中心": dict(storeys=2, sh=3.6, look=dict(RIBBON, wall=WARM), roof=(0.42, 0.38, 0.27), door=(188, 520)),
    "科儀中心": dict(storeys=2, sh=3.9, look=dict(WARD, wall=K.BRICK, surface="brick", bay=5.5, pier=2.6, depth=0.3), roof=K.TERRACOTTA, door=(158, 425)),
    "工程三館": dict(storeys=6, sh=3.6, look=dict(RIBBON, bay=4.2, pier=0.9), roof=SHEET, door=(-195, 630)),
    "材料科技館: 工程四館": dict(storeys=4, sh=3.8, look=dict(RIBBON, bay=5.0, pier=0.8), door=(-275, 636), wide=8.0),
    "材料實驗館": dict(storeys=5, sh=3.0, look=dict(RIBBON, bay=4.4, pier=1.0), roof=SHEET, door=(-350, 670)),
    "合金實驗館": dict(storeys=1, sh=5.0, look=dict(wall=(0.36, 0.38, 0.38), surface="painted_metal", bay=6.0, pier=2.2, sill=2.6, head=0.8), roof=(0.20, 0.20, 0.20), door=(-440, 665)),
    "動機化學實驗室": dict(storeys=2, sh=3.4, look=dict(RIBBON, wall=OLD_WHITE, bay=5.0, pier=1.0), roof=(0.30, 0.29, 0.28), door=(75, 670)),
    "醫輔中心": dict(storeys=2, sh=3.2, look=dict(RIBBON, bay=4.5, pier=1.2), roof=SHEET, door=(12, 622)),
    "加速器館": dict(storeys=2, sh=4.2, look=dict(RIBBON, bay=6.0, pier=2.2, sill=1.6), roof=SHEET, door=(-212, -190)),
    "高能光電實驗室": dict(storeys=3, sh=4.4, look=dict(RIBBON, bay=6.0, pier=2.0, sill=1.6), door=(-262, -206)),
    "生物科技館": dict(storeys=6, sh=3.7, look=dict(RIBBON, wall=WARM, bay=4.4, pier=0.9), door=(-340, -55), wide=7.0),
    "生醫工程與環境科學館": dict(storeys=4, sh=3.7, look=dict(RIBBON, bay=4.4, pier=0.9), door=(-325, -132)),
    "同位素館": dict(storeys=2, sh=4.2, look=dict(GRID, bay=4.4, pier=2.0, sill=2.0, head=0.6), door=(-233, -160), wide=8.0, deep=4.0, letters=("原科中心同位素館", 0.42)),
    "社團辦公室": dict(storeys=2, sh=3.0, look=dict(RIBBON, wall=OLD_WHITE, bay=4.2, pier=0.8), door=(-3, 300)),
    "莊敬樓": dict(storeys=4, sh=3.2, look=dict(WARD, wall=OLD_WHITE)),
    "自強樓": dict(storeys=4, sh=3.2, look=dict(WARD, wall=OLD_WHITE)),
    "駐衛警察隊": dict(storeys=2, sh=3.3, look=dict(WARD, wall=K.TERRACOTTA, surface="brick"), door=(-260, 122), wide=2.6),
    "電工房": dict(storeys=2, sh=3.2, look=dict(WARD, wall=OLD_WHITE)),
    "藝術工坊": dict(storeys=1, sh=3.2, look=dict(WARD, wall=OLD_WHITE)),
    "陶藝教室": dict(storeys=1, sh=3.2, look=dict(WARD, wall=OLD_WHITE)),
    "清齋": dict(storeys=11, sh=3.3, look=dict(WARD, wall=K.WHITE, bay=3.0, pier=1.2, sill=1.05, head=0.6), roof=(0.33, 0.27, 0.23), door=(-104, 74), wide=7.0, deep=4.0),
    "儒齋": dict(storeys=9, sh=3.2, look=dict(WARD, wall=(0.40, 0.385, 0.36)), door=(6, 26), wide=5.0),
    "學齋": dict(storeys=8, sh=3.2, look=dict(WARD, wall=(0.42, 0.39, 0.35)), door=(-108, -48), wide=5.0),
    "鴻齋": dict(storeys=9, sh=3.2, look=dict(WARD, wall=(0.42, 0.36, 0.32)), door=(-50, 24), wide=3.0),
    "碩齋": dict(storeys=7, sh=3.2, look=dict(WARD, wall=K.WHITE), door=(230, 95), wide=5.0),
    "新齋": dict(storeys=5, sh=3.3, look=dict(WARD, wall=(0.36, 0.26, 0.21), surface="brick"), door=(-155, 112), wide=5.0),
    "仁齋": dict(storeys=4, sh=3.2, look=dict(WARD, wall=(0.40, 0.31, 0.24), bay=3.0, pier=1.0), door=(150, 116), wide=4.0),
    "實齋": dict(storeys=3, sh=3.2, look=dict(WARD, wall=(0.40, 0.31, 0.24), bay=3.0, pier=1.0), door=(70, 118), wide=4.0),
    "實齋交誼廳": dict(storeys=2, sh=3.4, look=dict(WARD, wall=OLD_WHITE, bay=4.0, pier=0.8), door=(18, 104), wide=4.0, up=1),
    "信齋A": dict(storeys=6, sh=3.2, look=dict(WARD, wall=(0.44, 0.40, 0.34)), door=(135, 60), wide=3.4),
    "信齋B": dict(storeys=6, sh=3.2, look=dict(WARD, wall=(0.44, 0.40, 0.34)), door=(135, 50), wide=3.4),
    "信齋C": dict(storeys=6, sh=3.2, look=dict(WARD, wall=(0.44, 0.40, 0.34)), door=(82, 46), wide=3.4),
    "禮齋": dict(storeys=5, sh=3.2, look=dict(WARD, wall=(0.44, 0.40, 0.34)), door=(92, 84), wide=3.4),
    "義齋": dict(storeys=5, sh=3.2, look=dict(WARD, wall=(0.44, 0.41, 0.36)), door=(-82, 56), wide=3.4),
    "誠齋": dict(storeys=5, sh=3.2, look=dict(WARD, wall=(0.44, 0.41, 0.36)), door=(-78, 94), wide=3.4),
    "華齋": dict(storeys=4, sh=3.2, look=dict(WARD, wall=(0.44, 0.41, 0.36)), door=(-33, 122), wide=3.4),
    "善齋": dict(storeys=3, sh=3.2, look=dict(WARD, wall=OLD_WHITE), door=(-80, 170), wide=3.0),
    "明齋": dict(storeys=3, sh=3.2, look=dict(WARD, wall=OLD_WHITE), door=(-100, 244), wide=3.4),
    "平齋": dict(storeys=3, sh=3.2, look=dict(WARD, wall=OLD_WHITE), door=(-96, 226), wide=3.4),
    "雅齋": dict(storeys=6, sh=3.2, look=dict(WARD, wall=(0.36, 0.26, 0.21), surface="brick"), door=(-262, 220), wide=4.0),
    "靜齋": dict(storeys=5, sh=3.2, look=dict(WARD, wall=OLD_WHITE), door=(-300, 236), wide=4.0),
    "慧齋": dict(storeys=5, sh=3.2, look=dict(WARD, wall=OLD_WHITE), door=(-300, 150), wide=4.0),
    "文齋": dict(storeys=6, sh=3.2, look=dict(WARD, wall=(0.44, 0.42, 0.38)), door=(-350, 170), wide=4.0),
}


def raise_block(m: K.Campus, shape: Polygon, spec: dict, name: str) -> tuple[float, float]:
    """A building from the table, with a stair head on its roof and its entrance."""
    base, top = K.block(m, shape, spec["storeys"], spec["sh"], roof=spec.get("roof", K.ROOF), **spec["look"])
    wall, surface = spec["look"].get("wall", K.WHITE), spec["look"].get("surface", "plaster")
    inner = shape.buffer(-3.0)
    if not inner.is_empty and shape.area > 300 and spec["storeys"] > 2:
        part = max(getattr(inner, "geoms", [inner]), key=lambda p: p.area)
        x, y = part.representative_point().coords[0]
        box = Polygon(K.rect(x, y, 6.5, 5.0, 0)).intersection(inner)
        if box.geom_type == "Polygon" and box.area > 8:
            K.slab(m, box, top, top + 3.4, surface, wall)
    if "door" in spec:
        place, heading, z = K.entrance(m, shape, *spec["door"], base, spec["sh"], spec.get("wide", 4.0), spec.get("deep", 2.6), min(3.2, spec["sh"] - 0.2), wall, surface, up=spec.get("up", 0))
        words, size = spec.get("letters", (name, 0.0))
        if size:
            K.write(m, words, (*(place + 0.08 * K.outward(heading) + 0.62 * spec.get("wide", 4.0) * K.rightward(heading)), z + 5.6), heading, size, surface="gold", colour=K.GOLD, font="kai", vertical=True)
    return base, top
