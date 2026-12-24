"""The north of Hsinchu County on small made-up maps: the right features, known sizes, nothing in the air, ways open."""

import copy
from functools import lru_cache
from types import SimpleNamespace

import numpy as np
import pytest
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from shapely import STRtree
from shapely.geometry import box

from worldgen.compose import terrain
from worldgen.geo import Grid, LocalFrame
from worldgen.landmarks import _hsinchu_parts as H
from worldgen.landmarks import (TREES, county_chihe_temple, county_cultural_centre, county_feifeng_archway, county_feifeng_mountain, county_guanxi_bridge, county_guanxi_town, county_gymnasium, county_hall,
                                county_hsr_station, county_hukou_church, county_hukou_old_street, county_leofoo_village, county_liu_twin_halls, county_puyuan_temple, county_wenlin_temple,
                                county_xinfeng_mangrove, county_xinpu_halls, county_xinpu_zhang_hall, county_yimin_temple)
from worldgen.mesh import Mesh

STEP = 0.42  # the highest step that a walker climbs


def item(kind, type_, points, shape="area", **tags):
    points = [[float(v) for v in p] for p in points]
    return {"kind": kind, "type": type_, "shape": shape, "points": points, "tags": tags}


def house(corners, name="", type_="yes", **tags):
    return item("building", type_, [*corners, corners[0]], **tags, **({"name": name} if name else {}))


# What every landmark stands in for: outlines of the map as plain boxes, in metres east and north of the place
MAPS = {
    county_hsr_station: [
        house([(-21.8, -198.8), (17, -21.7), (75, -34.5), (36.2, -211.5)], "公車候車亭", amenity="shelter"),
        item("highway", "footway", [(-45.6, -7.4), (-41, -18.5), (-39.5, -27.6), (-40.8, -35.7), (-44.8, -43.8), (-49.8, -50.2), (-62.6, -58.2)], "line", bridge="yes", name="新竹高鐵台鐵連接步道"),
        house([(-124.9, -177), (20.4, 191.2), (112.7, 154.8), (-32.5, -213.5)], "高鐵新竹站"),
        house([(83.5, -33.7), (51.1, -26.3), (51.7, -23.8), (84, -31.2)], "計程車候車亭", amenity="shelter"),
        house([(24.7, -18.9), (47.5, 3.7), (64.3, -13.2), (41.5, -35.8)], amenity="shelter"),
    ],
    county_hall: [
        house([(41.2, -47.1), (-52.4, 1.3), (-36.8, 31.3), (56.7, -17)], "F棟"),
        house([(48.5, 26.4), (-0.5, 51.6), (21.5, 94.4), (70.5, 69.2)], "大禮堂"),
        house([(-33.8, 77.9), (-13.6, 115.8), (34.3, 90.2), (14.1, 52.3)], "A棟"),
        house([(69.5, 73.2), (114.7, 49.5), (94.7, 11.5), (49.5, 35.2)], "B棟"),
        house([(-53.6, 34.1), (-32, 76.3), (3, 58.3), (-18.5, 16.1)], "W棟"),
        house([(52.2, 34.1), (93.8, 12.9), (71.7, -30.4), (30.1, -9.3)], "E棟"),
        house([(48.5, 26.4), (-0.5, 51.6), (21.5, 94.4), (70.5, 69.2)], "新竹縣政府"),
        house([(52.2, 34.1), (93.8, 12.9), (71.7, -30.4), (30.1, -9.3)], "新竹縣政府"),
        house([(-53.6, 34.1), (-32, 76.3), (3, 58.3), (-18.5, 16.1)], "新竹縣政府"),
        house([(-33.8, 77.9), (-13.6, 115.8), (34.3, 90.2), (14.1, 52.3)], "新竹縣政府"),
        house([(69.5, 73.2), (114.7, 49.5), (94.7, 11.5), (49.5, 35.2)], "新竹縣政府"),
        house([(41.2, -47.1), (-52.4, 1.3), (-36.8, 31.3), (56.7, -17)], "新竹縣政府"),
    ],
    county_gymnasium: [
        house([(17.6, -123.6), (-5.9, -30.5), (106, -2.3), (129.4, -95.4)], "新竹縣立體育館"),
        house([(154.2, 38.2), (185, -89), (133.3, -101.5), (102.6, 25.7)], "新竹縣立游泳館"),
        house([(-76.3, 163), (-16.6, -52.1), (-175.5, -96.2), (-235.2, 118.9)], "新竹縣立體育場"),
        house([(-138.1, 226.9), (185.8, -46), (10.3, -254.2), (-313.5, 18.6)], "新竹縣體育場二樓平台"),
    ],
    county_cultural_centre: [
        house([(31.1, 13.6), (-23.6, -20.3), (-55.9, 31.8), (-1.2, 65.7)], "演藝廳"),
        house([(42.6, 91.4), (77.3, 36.9), (56.5, 23.6), (21.7, 78.1)], "史料文獻館"),
        house([(-56.4, -14.3), (-64.1, -0.6), (-54.4, 4.8), (-46.7, -8.9)]),
        house([(-45.6, 24.7), (-26.3, -9), (-41.6, -17.8), (-60.9, 16)]),
        house([(-66.4, 22.9), (-37.3, -27.8), (-69.8, -46.5), (-98.9, 4.3)]),
        house([(8.9, 71.9), (-49.4, 37.8), (-76, 83.2), (-17.7, 117.3)], "美術館"),
        house([(-18.8, -18.9), (40.6, 15.7), (69.8, -34.5), (10.4, -69.1)], "圖書館"),
    ],
    county_yimin_temple: [
        house([(17.5, 20.3), (10.8, -9), (-8.5, -4.5), (-1.8, 24.7)], "褒忠亭義民廟"),
        house([(-11.7, 27.2), (-18.1, -1.6), (-30.3, 1.1), (-24, 29.9)]),
        house([(42.4, 14.9), (36.2, -14.6), (23.2, -11.8), (29.5, 17.6)]),
        house([(-15.4, 11.7), (-11.7, 27.2), (-1.7, 24.8), (-5.3, 9.3)]),
        house([(29.5, 17.7), (26, 1.2), (13.7, 3.9), (17.3, 20.3)]),
        house([(33.2, -23.3), (34.4, -16.6), (41.2, -17.8), (40, -24.5)], "金亭"),
        house([(-19.7, -69.6), (-5.8, -73), (-6.4, -75.6), (-20.4, -72.3)], "褒忠亭牌樓"),
        house([(22.2, 0.4), (22.5, -6.3), (15.7, -6.6), (15.5, 0.1)]),
        house([(-8.7, 7.8), (-8.3, 1.1), (-15.1, 0.8), (-15.4, 7.4)]),
    ],
    county_liu_twin_halls: [
        house([(4.5, -35.1), (-39.1, 2.2), (-8.3, 38.1), (35.2, 0.8)], "上枋寮劉宅(雙堂屋)"),
    ],
    county_xinpu_halls: [
        house([(28.4, -46.2), (24.9, -63.9), (1.5, -59.2), (5, -41.6)], "潘屋"),
        house([(57.7, -90.4), (41.3, -86.6), (43.7, -76.6), (60, -80.4)], "朱氏家廟"),
        house([(-65.1, -103.3), (-91.9, -103.8), (-92.3, -79.1), (-65.5, -78.7)], "劉家祠"),
    ],
    county_xinpu_zhang_hall: [
        house([(-14.1, -8.5), (-9.3, 13.6), (14.1, 8.5), (9.3, -13.6)], "新埔張氏家廟"),
    ],
    county_hukou_old_street: [
        house([(88.7, 0.2), (94.6, -25.6), (86.6, -27.5), (80.7, -1.6)]),
        house([(88.9, 40.7), (87.1, 51), (94.5, 52.4), (96.4, 42)], "戲台"),
        house([(102.7, 4.9), (101.2, 8.3), (104.6, 9.8), (106.1, 6.4)]),
        house([(89.1, 2.1), (87.6, 5.4), (91, 6.9), (92.4, 3.5)], "金亭"),
        house([(94.5, -25.8), (88.4, 0.7), (107.9, 5.3), (114.1, -21.2)], "湖口三元宮"),
    ],
    county_hukou_church: [
        house([(5.9, 12.1), (6.3, -12), (-6, -12.2), (-6.4, 11.9)], "老湖口天主堂文物館"),
    ],
    county_chihe_temple: [
        house([(43.1, 18), (63.3, 10.3), (54.4, -13.2), (34.2, -5.6)], "池和宮行政大樓"),
        house([(43.4, -39.9), (24.3, -55.3), (22.3, -52.9), (41.4, -37.4)], "池和宫牌樓"),
        house([(-12.1, -20), (-11.5, -28), (-19.5, -28.5), (-20, -20.6)], "金爐"),
        house([(-13.5, -16.8), (-15.8, -14.8), (-13.7, -12.5), (-11.4, -14.5)], "環保金爐"),
        house([(-17.8, 6), (-3.9, 16.6), (1.6, 9.4), (-12.3, -1.2)], "正殿"),
        house([(11.2, -2.7), (-2.2, -13.7), (-6.1, -8.9), (7.3, 2)], "三川門"),
        house([(-7.8, 2.4), (-1.6, -5.4), (-6, -8.9), (-12.2, -1.1)]),
        house([(1.6, 9.4), (7.3, 1.6), (3.4, -1.3), (-2.4, 6.4)]),
        house([(0.5, 2.8), (-4.9, -1.4), (-7.8, 2.4), (-2.4, 6.5)]),
        house([(-11.2, -12.9), (-6, -8.9), (-2.1, -13.9), (-7.3, -17.9)], "鼓樓"),
        house([(16.8, 1), (11.7, -3.3), (7.6, 1.7), (12.7, 5.9)], "鐘樓"),
        house([(-11.7, -13.3), (-20.4, -2), (-14.7, 2.4), (-6, -8.9)], "辦公室"),
        house([(5.6, 17.9), (14.1, 6.7), (7.3, 1.6), (-1.1, 12.8)], "太歲殿"),
    ],
    county_puyuan_temple: [
        house([(27.5, 10.7), (22.1, -21.6), (-28.3, -13.1), (-22.9, 19.1)], "普元佛道院"),
    ],
    county_feifeng_mountain: [
        house([(0.1, -24.4), (-22.3, 9.7), (0, 24.3), (22.4, -9.7)], "代勸堂"),
    ],
    county_feifeng_archway: [
        house([(-2.9, -6.6), (-1, 4.9), (3.3, 4.2), (1.4, -7.3)], "飛鳳山牌樓"),
    ],
    county_wenlin_temple: [
        house([(-17.2, -11), (-8.7, 18.5), (17.2, 11), (8.7, -18.5)], "文林閣"),
    ],
    county_xinfeng_mangrove: [
        item("highway", "footway", [(66, 98.6), (16.3, 121.8), (8.2, 102.1), (-10.6, 109), (-36.6, 21.8), (-18.7, 17.2), (-14.8, 33.9), (1.2, 30.5), (5.6, 46.4), (21.8, 42), (24, 50.5), (46.6, 44.9)], "line", bridge="yes"),
        item("highway", "footway", [(75.2, 93.6), (68.3, 97.4)], "line", bridge="yes"),
        item("highway", "footway", [(-19, 80.9), (-72.2, 92.2)], "line", bridge="yes"),
        item("highway", "footway", [(75.2, 93.6), (80.7, 89.7), (96.2, 73.9)], "line", bridge="yes"),
        item("highway", "footway", [(-36.6, 21.8), (-58.5, 28.2), (-72, -18.8), (-79.2, -17.7), (-85.1, -39.4), (-80.6, -41), (-92, -75.8)], "line", bridge="yes"),
        item("highway", "cycleway", [(75.2, 93.6), (112.3, 187.2)], "line", bridge="yes", name="紅樹林橋"),
    ],
    county_guanxi_bridge: [
        item("highway", "tertiary", [(-24.7, 8.8), (24.4, -8.9)], "line", bridge="yes", name="東安橋"),
        item("highway", "tertiary", [(27.4, -2.9), (-21, 15.4)], "line", bridge="yes", name="東安橋"),
    ],
    county_guanxi_town: [
        house([(-31.7, -128.5), (-51, -125.6), (-48.1, -106.2), (-28.8, -109.1)], "關西分駐所"),
        house([(-124.2, 15.4), (-166.3, 16), (-165.9, 44.2), (-123.8, 43.6)]),
        house([(5.8, -20.6), (-20.8, -5.4), (-5.9, 20.6), (20.7, 5.4)], "關西太和宮"),
    ],
    county_leofoo_village: [
        house([(-147, 87.2), (-135.5, 67.1), (-155.5, 55.5), (-167.1, 75.6)], "阿里巴巴與四十大盜"),
        house([(-233.7, -13), (-224.3, -2.4), (-214.9, -10.8), (-224.2, -21.3)], "大海盜"),
        house([(-166.2, -137.6), (-172.4, -122.3), (-157, -116), (-150.8, -131.3)], "大怒神"),
        house([(-106.9, -31.7), (-110.1, -92.9), (-160.5, -90.2), (-157.3, -29.1)], "深水炸彈"),
        house([(-121.8, 15.4), (-93.8, 9.7), (-97, -6.2), (-125, -0.5)], "炸雞店"),
        house([(-104.9, -92.3), (-81.1, -107.2), (-96, -131), (-119.8, -116.1)], "大海嘯"),
        house([(-100.3, -89.6), (-89.9, -73.5), (-81, -79.3), (-91.4, -95.3)], "大海怪"),
        house([(-46.6, -34.1), (-53.6, -11.4), (-30.8, -4.4), (-23.8, -27)], "醉酒桶"),
        house([(50.7, -21.7), (57.3, -30.7), (50.6, -35.6), (44, -26.6)], "美墨捲餅屋"),
        house([(28, -29.1), (38.6, -44.8), (32, -49.2), (21.4, -33.6)], "冰淇淋店"),
        house([(18.6, -15.5), (28, -29.1), (15.3, -37.9), (5.9, -24.3)], "牛仔派對小屋"),
        house([(1.8, -2.8), (13.3, -19.2), (5.9, -24.4), (-5.6, -7.9)], "野牛屋&懷舊照相館"),
        house([(11.8, -5.7), (18.6, -15.6), (13.3, -19.3), (6.4, -9.4)], "elite deli"),
        house([(44, -26.6), (18.3, 8.7), (37.8, 23), (63.6, -12.4)], "印第安交易站& 山姆叔叔的雜貨店"),
        house([(-6.8, -89.8), (-46.8, -52.2), (-17.8, -21.2), (22.3, -58.9)], "西部瘋狂列車"),
        house([(30.4, -122.7), (7.7, -93.7), (21.6, -82.8), (44.3, -111.7)], "漢堡店"),
        house([(9.7, -174.8), (50.4, -96.3), (73.2, -108.2), (32.5, -186.6)], "笑傲飛鷹"),
        house([(56.3, -99.4), (49.8, -118.1), (46.3, -116.8), (52.8, -98.2)], "笑傲飛鷹"),
        house([(104.8, -71.2), (105.1, -37.8), (132.4, -38.1), (132.2, -71.4)], "牛排館"),
        house([(102.3, 52.4), (102.3, 71.3), (117.9, 71.4), (118, 52.4)], "滑水道設施塔"),
        house([(228.9, 146.2), (213.5, 121), (203.1, 127.3), (218.5, 152.6)], type_="roof"),
        house([(205.4, 129.9), (201, 132.5), (202.8, 135.6), (207.2, 132.9)], "六福村主題遊樂園售票處"),
        house([(208.3, 134.8), (203.9, 137.4), (205.7, 140.4), (210.1, 137.8)], "六福村主題遊樂園售票處"),
        house([(211.5, 139.8), (207.1, 142.4), (208.9, 145.5), (213.3, 142.8)], "六福村主題遊樂園售票處"),
        house([(211.8, 150.7), (216.2, 148.1), (214.4, 145.1), (210, 147.7)], "六福村主題遊樂園售票處"),
    ],
}

# Neighbours that must stay: houses beside a place, the same name elsewhere, other ways
STAY = {
    county_hsr_station: [house([(120, 40), (140, 40), (140, 60), (120, 60)]), house([(420, 0), (424, 0), (424, 9), (420, 9)], amenity="shelter")],
    county_cultural_centre: [house([(150, 150), (190, 150), (190, 190), (150, 190)]), house([(-500, 0), (-470, 0), (-470, 30), (-500, 30)], "圖書館"), house([(-500, 60), (-470, 60), (-470, 90), (-500, 90)], "美術館")],
    county_yimin_temple: [house([(60, 0), (72, 0), (72, 12), (60, 12)]), house([(300, 300), (306, 300), (306, 306), (300, 306)], "金亭")],
    county_guanxi_town: [house([(-456, 131), (-456, 148), (-440, 148), (-440, 131)], "關西分駐所"), house([(30, 0), (42, 0), (42, 12), (30, 12)])],
    county_guanxi_bridge: [item("highway", "tertiary", [(24.4, -8.9), (90, -30)], "line"), item("highway", "tertiary", [(300, 0), (310, 0)], "line", bridge="yes", name="東安橋")],
    county_leofoo_village: [house([(150, 0), (170, 0), (170, 20), (150, 20)]), house([(260, 200), (280, 200), (280, 220), (260, 220)], type_="roof")],
    county_hukou_old_street: [house([(0, -20), (5, -20), (5, 0), (0, 0)]), house([(-300, 0), (-290, 0), (-290, 10), (-300, 10)], "金亭")],
    county_xinfeng_mangrove: [item("highway", "footway", [(400, 400), (440, 400)], "line", bridge="yes"), item("highway", "footway", [(0, 60), (20, 60)], "line")],
}
# What else the modules look for: streets, graves, the wetland
MORE = {
    county_hall: [item("highway", "pedestrian", [(-54, -8), (-99, -96), (-16, -139), (28, -51), (-54, -8)], name="新竹縣政府前廣場"), item("highway", "service", [(-60, -100), (-20, -30)], "line"),
                  item("highway", "unclassified", [(-150, 10), (-90, -170)], "line", name="光明六路")],
    county_yimin_temple: [item("amenity", "grave_yard", [(18, 48), (35, 67), (31, 80), (20, 83), (-1, 69), (-1, 56), (18, 48)], name="義民塚"), item("amenity", "grave_yard", [(55, 46), (72, 43), (73, 68), (60, 61), (55, 46)], name="附塚")],
    county_feifeng_archway: [item("highway", "tertiary", [(-121, 16), (43, -7), (94, -28)], "line")],
    county_hukou_old_street: [item("highway", "residential", [(-238, -26), (82, 20)], "line", name="湖口老街")],
    county_xinfeng_mangrove: [item("natural", "wetland", [(19, 151), (260, 56), (321, 56), (204, 50), (103, 80), (56, 65), (39, 39), (-25, 9), (-60, -61), (-160, -182), (-120, 60), (19, 151)], name="新豐紅樹林生態保護區")],
}


def valley(x, y):
    """The river of 關西 crosses below the bridge, 9.6 m deep."""
    return 141.0 - 9.6 * np.clip((24.5 - np.abs(x)) / 3.0, 0, 1)


def mud(x, y):
    """Ground of the estuary, and the higher bank in the north."""
    return np.where(y > 186, 4.0, 1.4)


GROUND = {county_guanxi_bridge: valley, county_xinfeng_mangrove: mud}


@lru_cache(None)
def world(module):
    """Run a module as the package does: tags first, then the ground, then the model."""
    frame, grid = LocalFrame(*module.POSITION), Grid(360, 2.0)
    height = GROUND.get(module, lambda x, y: np.full(np.shape(x), 40.0))
    near = np.asarray(height(*np.meshgrid(grid.x(), grid.y())), np.float32)
    features = copy.deepcopy(MAPS[module] + MORE.get(module, []) + STAY.get(module, []))
    ground = lambda x, y: terrain.sample(near, grid, x, y)
    if hasattr(module, "amend"):
        module.amend(features)
    if hasattr(module, "site"):
        near = terrain.level_sites(near, grid, module.site(frame, ground, features))
    return SimpleNamespace(module=module, frame=frame, features=features, ground=ground, mesh=module.build(frame, ground, features))


def corners(mesh, solid=None):
    """All triangles as an array (n, 3, 3), or only those that stop a walker."""
    return np.concatenate([v.reshape(-1, 3, 3) for (_, _, hard), parts in mesh.groups.items() if solid in (None, hard) for v, _, _ in parts])


def loose(mesh, ground):
    """Middles of pieces that touch neither the ground nor, by way of other pieces, anything that does."""
    all_ = corners(mesh).reshape(-1, 3)
    _, first, at = np.unique(np.round(all_ * 100).astype(np.int64) @ [1, 1 << 20, 1 << 40], return_index=True, return_inverse=True)
    spots, at = all_[first], at.reshape(-1, 3)
    link = coo_matrix((np.ones(len(at) * 2), (np.r_[at[:, 0], at[:, 1]], np.r_[at[:, 1], at[:, 2]])), (len(spots), len(spots)))
    count, piece = connected_components(link, directed=False)
    low, high = np.full((count, 3), np.inf), np.full((count, 3), -np.inf)
    np.minimum.at(low, piece, spots)
    np.maximum.at(high, piece, spots)
    stands = np.zeros(count, bool)
    np.logical_or.at(stands, piece, spots[:, 2] <= ground(spots[:, 0], spots[:, 1]) + 0.15)
    a, b = STRtree(boxes := [box(*l[:2] - 0.12, *h[:2] + 0.12) for l, h in zip(low, high)]).query(boxes)
    meet = (low[a, 2] < high[b, 2] + 0.12) & (low[b, 2] < high[a, 2] + 0.12)
    _, group = connected_components(coo_matrix((np.ones(meet.sum()), (a[meet], b[meet])), (count, count)), directed=False)
    held = np.zeros(group.max() + 1, bool)
    np.logical_or.at(held, group, stands)
    return np.round((low + high)[~held[group]] / 2, 1).tolist()


# ---------------------------------------------------------------- a walker

def tread(t, x, y):
    """Heights of everything that can be stood on at one spot."""
    near = t[(t[..., 0].min(1) <= x) & (t[..., 0].max(1) >= x) & (t[..., 1].min(1) <= y) & (t[..., 1].max(1) >= y)]
    a, e, h = near[:, 0], near[:, 1] - near[:, 0], near[:, 2] - near[:, 0]
    det = e[:, 0] * h[:, 1] - e[:, 1] * h[:, 0]
    a, e, h, det = (v[abs(det) > 1e-9] for v in (a, e, h, det))
    dx, dy = x - a[:, 0], y - a[:, 1]
    i, j = (dx * h[:, 1] - dy * h[:, 0]) / det, (e[:, 0] * dy - e[:, 1] * dx) / det
    return (a[:, 2] + i * e[:, 2] + j * h[:, 2])[(i >= -1e-6) & (j >= -1e-6) & (i + j <= 1 + 1e-6)]


def blocked(t, a, b):
    """Which of the lines from a to b, all in one direction, pass through a triangle?"""
    t = t[(t.min(1) <= np.maximum(a, b).max(0)).all(1) & (t.max(1) >= np.minimum(a, b).min(0)).all(1)]
    if not len(t):
        return np.zeros(len(a), bool)
    e, h, d = t[:, 1] - t[:, 0], t[:, 2] - t[:, 0], b[0] - a[0]
    q = np.cross(d, h)
    det = (e * q).sum(1)
    det[abs(det) < 1e-12] = np.nan  # the line runs along the triangle
    s = a[:, None] - t[:, 0]
    r = np.cross(s, e)
    u, v, w = (s * q).sum(2) / det, (r @ d) / det, (h * r).sum(2) / det
    return ((u >= 0) & (v >= 0) & (u + v <= 1) & (w >= 0) & (w <= 1)).any(1)


def walk(w, at, path, stride=0.15):
    """Follow a path, given in the axes of a building, as a walker of 1.7 m does. Returns the heights of the feet above the start."""
    path = at.world([(x, y, 0) for x, y in path])[:, :2]
    every = corners(w.mesh, solid=True)
    low, high = every[..., :2].min(1), every[..., :2].max(1)
    p = np.concatenate([path[:1]] + [a + (b - a) * np.linspace(0, 1, max(1, int(np.hypot(*(b - a)) / stride)) + 1)[1:, None] for a, b in zip(path, path[1:])])
    ground = np.asarray(w.ground(p[:, 0], p[:, 1]), float)
    z = [ground[0]]
    for k in range(1, len(p)):
        if k % 12 == 1:  # only what stands along the next steps
            part = p[k - 1:k + 12]
            t = every[(low <= part.max(0) + 0.4).all(1) & (high >= part.min(0) - 0.4).all(1)]
        c = np.r_[tread(t, *p[k]), ground[k]]
        z.append(c[c <= z[-1] + STEP].max(initial=-99.0))
        d, top = p[k] - p[k - 1], max(z[-2:])
        side = np.array([-d[1], d[0]]) / np.hypot(*d) * 0.25
        assert z[-1] > z[-2] - 1.0, f"a hole {k * stride:.1f} m along the way"
        start = np.array([(*(p[k - 1] + side * s), top + rise) for rise in (0.5, 1.0, 1.6) for s in (-1, 1)])
        assert not blocked(t, start, start + [*d, 0]).any(), f"a wall {k * stride:.1f} m along the way"
    return np.array(z) - z[0]


def reach(w, at, x, y):
    """Height of the highest point above a rectangle in the axes of a building."""
    t = corners(w.mesh).reshape(-1, 3)
    p = at.local(t[:, 0], t[:, 1])
    inside = (p[:, 0] >= x[0]) & (p[:, 0] <= x[1]) & (p[:, 1] >= y[0]) & (p[:, 1] <= y[1])
    return t[inside, 2].max()


axes = lambda w: w.module._axes(w.frame, Mesh())


# ---------------------------------------------------------------- rules for all

@pytest.mark.parametrize("module", MAPS, ids=lambda m: m.__name__.split(".")[-1])
def test_only_its_own_features_are_replaced(module):
    w = world(module)
    own, yards = len(MAPS[module]), [f for f in w.features if "yard" in f["tags"]]
    assert all(module.replaces(f) for f in w.features[:own])
    assert not any(module.replaces(f) for f in w.features[own:])
    assert all(f["type"] in ("pedestrian", "quarry") and f["points"][0] == f["points"][-1] for f in yards)
    if hasattr(module, "amend"):
        again = copy.deepcopy(w.features)
        module.amend(again)
        assert again == w.features
        module.amend([])  # squares far away know nothing of the place
        module.amend(rest := copy.deepcopy(STAY.get(module, [])))
        assert not any(module.replaces(f) for f in rest)


@pytest.mark.parametrize("module", MAPS, ids=lambda m: m.__name__.split(".")[-1])
def test_nothing_hangs_in_the_air(module):
    w = world(module)
    assert loose(w.mesh, w.ground) == []


@pytest.mark.parametrize("module", MAPS, ids=lambda m: m.__name__.split(".")[-1])
def test_budget_and_reach(module):
    w = world(module)
    assert 1000 < w.mesh.triangles <= 400_000
    assert hasattr(module, "build_far") == (w.mesh.triangles > 150_000)
    if hasattr(module, "build_far"):
        assert module.build_far(w.frame, w.ground, w.features).triangles < 0.2 * w.mesh.triangles
    p = corners(w.mesh)[..., :2]
    assert abs(p).max() <= getattr(module, "REACH", 300.0) + 1.0
    plants = module.trees(w.frame, w.features) if hasattr(module, "trees") else []
    assert len(plants) <= 2000 and all(t["species"] in TREES for t in plants)


# ---------------------------------------------------------------- ways in

def theatre_front(w):
    """Front of the 演藝廳, below its broad stairs."""
    shape = w.module._read(w.frame, w.features)[w.module.THEATRE]
    at = H.Placed(Mesh(), *shape.centroid.coords[0], 0.0, w.module.AXIS)
    front = at.local(*np.asarray(shape.exterior.coords)[:, :2].T)[:, 1].min()
    return H.Placed(Mesh(), *at.world([(0, front, 0)])[0, :2], 0.0, w.module.AXIS)


def hall_of(number):
    return lambda w: H.Placed(Mesh(), *w.frame.to_local(*w.module.PLACES[number][1]), 0.0, w.module.PLACES[number][2])


def temple_of(w):
    """The 三元宮 at the end of the old street."""
    x, y = axes(w).world([(145.0, -16.6, 0)])[0, :2]
    return H.Placed(Mesh(), x, y, 0.0, w.module.HEADING - 4.4)


on_map = lambda w: H.Placed(Mesh(), 0.0, 0.0, 0.0, 180.0)
WAYS = [  # place, axes, way through it, how much higher it ends
    (county_hsr_station, axes, [(1.5, -48), (1.5, -28), (12, -25.5), (20.5, -23), (20.6, -20.2), (-12.6, -20), (-12.6, -16.2), (30, -16.2)], county_hsr_station.FLOOR),  # square, hall, stairs, platform
    (county_hsr_station, axes, [(-48, -30), (-49.8, -22), (-43.3, -22), (-43.3, -19.7), (-49.7, -19.7), (-49.7, -22)], county_hsr_station.FLOOR / 3),  # open stair tower
    (county_hall, lambda w: w.module._read(w.features)[0].placed(Mesh(), 0.0), [(-30, -12), (-30, 3), (-12, 3)], None),  # arcade
    (county_hall, lambda w: w.module._read(w.features)[0].placed(Mesh(), 0.0), [(0, -12), (0, 3.6)], None),  # porch
    (county_cultural_centre, theatre_front, [(2, -16), (2, 0)], 3.6),
    (county_yimin_temple, lambda w: w.module._gate_axes(w.frame, w.features, Mesh()), [(-4.4, -8), (-4.4, 8)], None),
    (county_yimin_temple, lambda w: w.module._plot(w.features).placed(Mesh(), 0.0), [(2.6, -16), (2.6, -1), (0.4, 0), (0.4, 17)], None),
    (county_liu_twin_halls, axes, [(0, -28), (0, 21)], None),
    (county_xinpu_zhang_hall, axes, [(-1, -20), (-1, -1.5)], None),
    (county_xinpu_halls, hall_of(0), [(0, -26), (0, 11)], None),
    (county_xinpu_halls, hall_of(1), [(0.95, -18), (0.95, 0.4)], None),
    (county_xinpu_halls, hall_of(2), [(0.5, -20), (0.5, -2.7)], None),
    (county_xinpu_halls, hall_of(3), [(-2.2, -18), (-2.2, -1.3)], None),
    (county_xinpu_halls, hall_of(4), [(1.2, -16), (1.2, 3.8)], None),
    (county_xinpu_halls, hall_of(5), [(-0.2, -19), (-0.2, 1.8)], None),
    (county_hukou_old_street, axes, [(3, -2.39), (56, -1.92)], None),  # under the houses, from one arcade to the next
    (county_hukou_old_street, axes, [(18, 9.92), (24.4, 9.95)], None),
    (county_hukou_old_street, axes, [(60, 4), (62, -1.8)], None),
    (county_hukou_old_street, temple_of, [(2.4, -9), (2.4, -1), (0, 2), (0, 18)], None),
    (county_hukou_church, axes, [(4.4, -11), (4.4, -2), (1, -2), (1, 0.4)], county_hukou_church.DROP),
    (county_chihe_temple, axes, [(-2, -52), (-2, -8), (2.4, -5.8), (2.4, -4), (0.4, -1), (0.4, 2), (0, 18)], None),  # gate, square, hall
    (county_puyuan_temple, axes, [(4.2, -8), (4.2, -3), (1.5, -1), (0, 0), (0, 17)], county_puyuan_temple.FLOOR),
    (county_feifeng_mountain, axes, [(2.4, -8), (2.4, -5), (0, -1), (0, 12)], None),
    (county_feifeng_archway, lambda w: w.module._axes(w.frame, w.features, Mesh()), [(-3.2, -5), (-3.2, 5)], 0.0),  # both lanes of the road
    (county_feifeng_archway, lambda w: w.module._axes(w.frame, w.features, Mesh()), [(3.2, -5), (3.2, 5)], 0.0),
    (county_wenlin_temple, axes, [(6, -15), (6, -7), (11.4, -7), (11.4, 4.2), (8, 4), (0, 4), (0, 11)], county_wenlin_temple.RISE + county_wenlin_temple.UP + 0.35),
    (county_xinfeng_mangrove, on_map, [(112.6, 189), (75.2, 93.6), (68.3, 97.4), (66, 98.6), (40, 110.7)], county_xinfeng_mangrove.LOWER - 4.0),  # over the red bridge, down to the boardwalk
    (county_xinfeng_mangrove, on_map, [(49.2, 43.9), (46.6, 44.9), (24, 50.5), (21.8, 42), (5.6, 46.4), (1.2, 30.5), (-14.8, 33.9)], 0.0),  # boardwalk from its eastern end
    (county_guanxi_bridge, lambda w: w.module._plan(w.frame, Mesh())[0], [(-7, 3), (58, 3)], 0.0),
    (county_guanxi_bridge, lambda w: w.module._plan(w.frame, Mesh())[0], [(-7, 10), (58, 10)], 0.0),
    (county_guanxi_town, lambda w: w.module._spots(w.frame)[0][1], [(2, -9), (2, -1), (0, 2), (0, 18)], None),
    (county_guanxi_town, lambda w: w.module._spots(w.frame)[1][1], [(0, -6), (0, 1.8)], 0.45),
    (county_leofoo_village, lambda w: w.module._placed(w.frame, Mesh(), w.module.GATE, 0.0, w.module.GATE_FACING), [(4.9, -12), (4.9, 12)], 0.0),
]


@pytest.mark.parametrize("module, at, path, up", WAYS, ids=lambda v: v.__name__.split(".")[-1] if hasattr(v, "NAME") else "")
def test_ways_are_open(module, at, path, up):
    w = world(module)
    z = walk(w, at(w), path)
    if up is not None:
        assert z[-1] == pytest.approx(up, abs=0.2)


# ---------------------------------------------------------------- sizes against the sources

def test_station_carries_the_fast_line_at_its_height():
    """60.3 m above the sea over ground of 47 m; the roof of the survey is 26 m high and as wide as its mapped corners."""
    w, m = world(county_hsr_station), county_hsr_station
    assert 47.0 + m.RAIL == pytest.approx(60.3) and 1.1 < m.FLOOR - m.RAIL < 1.3
    assert reach(w, axes(w), (-30, 30), (-30, 30)) - 40.0 == pytest.approx(m.TOP, abs=1.0)
    p = axes(w).local(*corners(w.mesh).reshape(-1, 3)[:, :2].T)
    assert 2 * m.HALF == pytest.approx(339, abs=1) and np.ptp(p[abs(p[:, 1]) < 18, 0]) == pytest.approx(2 * m.HALF, abs=12)


def test_county_hall_and_arena_heights():
    w = world(county_hall)
    front = county_hall._read(w.features)[0].placed(Mesh(), 0.0)
    assert reach(w, front, (-60, 60), (-1, 1)) - 40 < county_hall.CORNICE
    assert reach(w, front, (-3, 3), (3, 6)) - 40 == pytest.approx(21, abs=1.0)  # gable
    w = world(county_gymnasium)
    x, y = county_gymnasium._read(w.features)[county_gymnasium.ARENA].centroid.coords[0]
    assert reach(w, H.Placed(Mesh(), x, y, 0.0, 180.0), (-20, 20), (-20, 20)) - 40 == pytest.approx(25, abs=2.0)


def test_old_street_has_its_houses_and_arches():
    m = county_hukou_old_street
    for edges in (m.SOUTH, m.NORTH):
        w = np.diff(edges)
        assert (w > 3.4).all() and (w < 6.6).all()  # narrow houses of the survey, side by side
    assert m.SOUTH[-1] > 120 and m.NORTH[-1] - m.NORTH[0] > 110
    w = world(m)
    assert reach(w, axes(w), (20, 60), (-1.5, 1.0)) - 40 == pytest.approx(m.TOP + 2.0, abs=1.8)  # parapets above one upper floor


def test_bridges_span_the_water():
    w, m = world(county_guanxi_bridge), county_guanxi_bridge
    at, length = m._plan(w.frame, Mesh())
    assert length == pytest.approx(54, abs=3) and 5 * m.PITCH < length  # five arches between the banks
    under = at.world([(length / 2 + k * m.PITCH, 3.0, 0) for k in range(-2, 3)])[:, :2]
    t = corners(w.mesh)
    for x, y in under:  # nothing but the vault above the river
        z = tread(t, x, y)
        assert z.min() - w.ground(np.array([x]), np.array([y]))[0] > m.SPRING + m.RADIUS - 2.6
    piers = at.world([(length / 2 + (k + 0.5) * m.PITCH, 3.0, 0) for k in range(-2, 2)])[:, :2]
    middle = np.c_[piers, np.full(4, 134.0)]
    assert blocked(t, middle - [3, 0, 0], middle + [3, 0, 0]).all()
    w = world(county_xinfeng_mangrove)
    span = county_xinfeng_mangrove._ways(w.frame, w.features)[0]
    assert np.hypot(*(span[1] - span[0])) == pytest.approx(100.8, abs=1.0)


def test_mangroves_stand_in_the_mud_and_not_on_the_ways():
    w = world(county_xinfeng_mangrove)
    plants = np.array([(t["x"], t["y"]) for t in county_xinfeng_mangrove.trees(w.frame, w.features)])
    decks = [f for f in w.features if county_xinfeng_mangrove.replaces(f)]
    from shapely.geometry import LineString, MultiPoint
    assert len(plants) > 300
    assert min(LineString(f["points"]).distance(MultiPoint(plants)) for f in decks) > 1.0


def test_temples_have_the_width_of_the_survey():
    for module, half, high in ((county_puyuan_temple, 26.5, 20), (county_feifeng_mountain, 20.35, 12), (county_wenlin_temple, 13.4, 14)):
        w = world(module)
        t = corners(w.mesh).reshape(-1, 3)
        p = axes(w).local(*t[:, :2].T)
        wall = (t[:, 2] < 42.0) & (p[:, 1] > 0.5) & (p[:, 1] < 25)
        near = abs(p[wall, 0])
        assert near[near < half + 4].max() == pytest.approx(half, abs=1.5)
        assert t[:, 2].max() - 40 > high


def test_theme_park_is_seen_from_far():
    """The drop tower is 56 m high, the coaster 33 m; neither stands on the entrance."""
    w, m = world(county_leofoo_village), county_leofoo_village
    drop = H.Placed(Mesh(), *m._spot(w.frame, *m.FLAT["drop"]), 0.0, 180.0)
    assert reach(w, drop, (-8, 8), (-8, 8)) - 40 == pytest.approx(56, abs=3)
    gate = m._placed(w.frame, Mesh(), m.GATE, 0.0, m.GATE_FACING)
    assert reach(w, gate, (-16, 16), (-8, 8)) - 40 < 16
