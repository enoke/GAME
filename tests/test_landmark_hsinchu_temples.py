"""The temples and old houses in the centre of Hsinchu, tried in the built scene: right features, ways from the street to the altar."""

import numpy as np
import pytest
from test_landmark_hsinchu_city import check, flat, landmark, scene, walk


def test_city_god_temple_behind_its_food_hall():
    check("city_god_temple", ["法蓮寺", "彌勒殿", "金亭", "廟口小吃", "三川殿", "三川殿", "正殿", "後殿", "鼓樓", "鐘樓", "左廊", "右廊"], unnamed=2)
    temple = landmark("city_god_temple")[0]
    plot, halls, food = temple._plan(scene()[2])
    at, stalls = flat(plot), flat(food)
    front, main = temple._pick(halls, "三川殿", "left"), temple._pick(halls, "正殿", "left")
    lane = [at.local(*stalls.world([(1.3, y, 0)])[0, :2])[0] for y in (-4, food.depth - 1)]
    middle, altar = (front[0] + front[1]) / 2, (main[0] + main[1]) / 2
    walk("city_god_temple", at, [*lane, (middle + 1.7, front[2] - 1), (middle, front[2] + 2), (middle + 1.8, front[3] + 1.0), (middle + 1.8, main[2] - 1), (altar, main[2] + 2), (altar, main[2] + 6)])


def test_confucius_temple():
    check("confucius_temple", ["新竹孔廟"], trees=12)
    plot = landmark("confucius_temple")[0]._place(scene()[2])
    assert plot.width == pytest.approx(63, abs=1)
    walk("confucius_temple", flat(plot), [(0, -24), (3.5, -20), (3.5, -13), (7.3, -12), (7.3, -3), (0, -2), (0, 10), (0, 30)])


@pytest.mark.parametrize("name, replaced, unnamed, way", [
    ("guandi_temple", ["文昌殿", "正殿", "岳武穆王殿"], 10, [(2.6, -34), (2.6, -27), (1.9, -18), (0.4, -10), (0.4, -5), (0, 2), (0, 9)]),
    ("matsu_temple", ["正殿", "三川殿"], 3, [(1.8, -16), (1.8, -3), (0, 1), (0, 20)]),
    ("zhulian_temple", ["金亭", "三川殿", "正殿", "境主殿", "註生殿", "聖母殿", "祖師殿"], 3, [(8, -20), (8, -14), (3, -5), (0, -1), (0, 14)]),
])
def test_temples_with_halls_in_a_row(name, replaced, unnamed, way):
    check(name, replaced, unnamed)
    walk(name, landmark(name)[0].temple.axes, way)


def test_old_houses_of_beimen_street():
    check("beimen_street", ["鄭進第宅第", "鄭氏家廟", "金長和水仙文教大樓", "金爐", "三川殿", "三川殿", "正殿", "正殿", "後殿"], unnamed=8)
    street = landmark("beimen_street")[0]
    houses = street._houses(*scene()[::2])
    scholar, shrine = houses["鄭進第宅第"], houses["鄭氏家廟"]
    walk("beimen_street", street.temple.axes, [(2.8, -36), (2.8, -27), (0.7, -24), (0.4, -20), (0.4, -11.5)])  # 長和宮
    walk("beimen_street", street.temple.axes, [(10, -36), (10, -16)])  # 水仙宮
    walk("beimen_street", flat(scholar), [(-scholar.width * 0.135, -4), (-scholar.width * 0.135, 1.5)])
    walk("beimen_street", flat(shrine), [(0, -4), (0, shrine.depth * 0.75)])
