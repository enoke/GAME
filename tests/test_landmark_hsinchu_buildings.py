"""The public buildings in the centre of Hsinchu, tried in the built scene: sizes against map and sources, entrances open on foot."""

import numpy as np
import pytest
from shapely.geometry import Point
from test_landmark_hsinchu_city import check, corners, flat, landmark, scene, walk


def highest(name):
    return float(corners(landmark(name)[1])[:, :, 2].max())


def ground_at(axes, x, y):
    p = axes.world([(x, y, 0)])[:, :2]
    return float(scene()[1](p[:, 0], p[:, 1])[0])


def test_east_gate_and_the_passage_below_the_court():
    check("east_gate", ["竹塹城迎曦門"], trees=7)
    plan = landmark("east_gate")[0].layout(*scene()[::2])
    at, way = plan["flat"], np.array(plan["axis"].coords)
    walk("east_gate", at, [(0, -30), (0, -8), (0, 13)])
    walk("east_gate", at, [way[0], (14, way[1][1]), (13, -26.2), (0, -26.2), (0, -30.8), (-13, -30.8), (-14, way[2][1]), way[3]])


def test_station():
    check("station", ["新竹火車站", "月台連通天橋"], trees=5)
    station = landmark("station")[0]
    assert 2 * station.HALF * station.DEEP == pytest.approx(103.1 * 3.306, rel=0.02)  # 103.1 坪
    walk("station", flat(station._place(scene()[2])), [(station.MIDDLE, -14), (station.MIDDLE, station.FRONT + 5)])


def test_city_hall():
    check("city_hall", ["新竹市政府"], unnamed=1, trees=66)
    plot = landmark("city_hall")[0]._place(scene()[2])[0]
    assert plot.width == pytest.approx(113.4, abs=0.5)
    walk("city_hall", flat(plot), [(0, -22), (0, -1.0)])


def test_stadium_has_the_published_field_and_open_ways_to_the_seats():
    check("baseball_stadium", ["新竹市立棒球場"], trees=8)
    stadium = landmark("baseball_stadium")[0]
    bowl = stadium.Bowl(scene()[2])
    for pole in (bowl.left, bowl.right):
        assert np.hypot(*(pole - bowl.home)) == pytest.approx(328 * 0.3048, rel=0.02)
    deepest = max(t for t in np.arange(90, 140, 0.5) if bowl.field.contains(Point(*(bowl.home + bowl.out * t))))
    assert deepest == pytest.approx(400 * 0.3048, rel=0.02)
    spot = lambda k, d: tuple(np.interp(k, np.arange(stadium.COUNT), bowl.at(d)[:, j]) for j in (0, 1))
    walk("baseball_stadium", None, [spot(45, -14), spot(45, 7)])
    for turned, door in ((False, 34.2), (True, 31.8)):
        # up the stairs beside the entrance, through a door, along the second floor, up again, through a passage to the seats
        path = [(45, -10), (45, 7.2), (door, 7.2), (door, 4.2), (6.4, 4.2), (6.4, 7.2), (15, 7.2), (15, 3.5), (27, 3.5), (27, stadium.BODY + 0.6)]
        fine = [np.array(a) + (np.array(b) - a) * t for a, b in zip(path, path[1:]) for t in np.linspace(0, 1, max(1, int(abs(b[0] - a[0]))), endpoint=False)] + [path[-1]]
        assert walk("baseball_stadium", None, [spot(90 - k if turned else k, d) for k, d in fine]) == pytest.approx(stadium.RING, abs=0.3)


def test_art_gallery():
    check("art_gallery", ["新竹市美術館暨開拓館"], trees=12)
    assert 0.4 < walk("art_gallery", flat(landmark("art_gallery")[0]._plot(scene()[2])), [(0, -14), (0, -0.5)]) < 1.0  # three steps, and the pavement


def test_image_museum():
    check("image_museum", ["影像博物館"], trees=7)
    assert walk("image_museum", flat(landmark("image_museum")[0]._plot(scene()[2])), [(0, -14), (0, -0.5)]) == pytest.approx(0.48, abs=0.2)


def test_fire_museum():
    check("fire_museum", ["第一大隊中山分隊", "新竹市消防博物館"])
    walk("fire_museum", flat(landmark("fire_museum")[0]._plots(scene()[2])[0]), [(0, -14), (0, -0.5)])


def test_state_library():
    check("state_library", ["星巴克"], trees=6)
    plot = landmark("state_library")[0]._plot(scene()[2])
    assert plot.width == pytest.approx(42.5, abs=0.5)
    assert walk("state_library", flat(plot), [(0, -18), (0, -0.2)]) > 0.5


def test_house_of_the_principal():
    check("principal_house", ["辛志平校長故居"], trees=9)
    walk("principal_house", flat(landmark("principal_house")[0]._plan(*scene()[::2])[0]), [(-5.1, -6), (-5.1, -0.5)])


def test_hotel_has_its_published_height():
    check("towers", ["新竹客運商業大樓", "新竹國賓大飯店"], unnamed=2, reach=850)
    hotel = landmark("towers")[0]._plan(*scene()[::2])[0]
    assert highest("towers") - ground_at(flat(hotel), 0, -4) == pytest.approx(120.4, abs=1.0)
