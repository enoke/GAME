"""The campus of 國立陽明交通大學 on a small made-up map: right features, right heights, nothing in the air, paths open."""

import copy

import numpy as np
import pytest
from shapely.geometry import Point, Polygon

from worldgen.compose import ground, walks
from worldgen.geo import Grid, LocalFrame
from worldgen.landmarks import TREES, nycu
from worldgen.landmarks.nthu import buildings
from worldgen.landmarks.nthu import kit as K
from worldgen.landmarks.nycu import blocks, gates, grounds, humanities, library, office, rooms, sports
from worldgen.landmarks.nycu import parts as P
from worldgen.mesh import Mesh

GROUND = 80.0
FLOOR = GROUND + K.CUT  # On a graded site the terrain stops below the finished floor.


def level(x, y):
    return np.full(np.shape(x), GROUND)


def slope(x, y):
    return GROUND + 0.05 * np.asarray(x, float)


def campus(ground):
    """An empty campus whose metres are those of the scene."""
    return K.Campus(LocalFrame(*K.ORIGIN), ground)


def item(kind, type_, ring, shape="area", **tags):
    return {"kind": kind, "type": type_, "shape": shape, "points": [list(p) for p in ring], "tags": {k.replace("__", ":"): v for k, v in tags.items()}}


def rect(x, y, w, d):
    return [(x, y), (x + w, y), (x + w, y + d), (x, y + d), (x, y)]


@pytest.fixture(scope="module")
def world():
    features = [
        item("amenity", "university", rect(-500, -500, 1000, 1000), name=P.UNIVERSITY),
        item("amenity", "university", rect(2000, 2000, 100, 100), name=P.UNIVERSITY),
        item("building", "university", rect(100, -150, 54, 105), name="浩然圖書資訊中心", building__levels="9"),
        item("building", "university", rect(-100, 0, 59, 48), name="體育館"),
        item("building", "school", rect(900, 900, 59, 48), name="體育館"),
        item("building", "permanent", rect(-300, 0, 52, 41), name="綜合球館"),
        item("building", "university", rect(0, 200, 60, 40), name="科學三館", building__levels="9"),
        item("building", "university", rect(0, 300, 60, 40), name="奈米電子研究大樓", building__levels=">2"),
        item("building", "hut", rect(300, 300, 10, 3), name="北大門"),
        item("leisure", "track", rect(-300, -300, 93, 178), name="操場"),
        item("leisure", "pitch", rect(-289, -262, 71, 101), name="足球場"),
        item("leisure", "pitch", rect(-100, -300, 100, 50), name="籃球場A  &  排球場"),
        item("natural", "water", rect(200, 0, 90, 120), name="竹湖"),
        item("amenity", "fountain", [(240, 60)], "point", name="噴泉"),
        item("highway", "path", [(-400, 200), (-300, 200)], "line", name="交大落羽松步道"),
        item("leisure", "park", rect(300, -100, 60, 40), name="百竹園"),
    ]
    nycu.amend(features)
    return features


@pytest.fixture(scope="module")
def whole(world):
    return nycu.build(LocalFrame(*nycu.POSITION), level, world)


def named(world, name):
    return [f for f in world if f["tags"].get("name") == name]


def test_replaces_only_what_stands_on_this_campus(world):
    assert {f["tags"]["name"] for f in world if nycu.replaces(f)} == {"浩然圖書資訊中心", "體育館", "綜合球館", "北大門", "科學三館", "奈米電子研究大樓"}
    here, elsewhere = named(world, "體育館")
    assert nycu.replaces(here) and not nycu.replaces(elsewhere)


def test_amend_twice_changes_nothing(world):
    again = copy.deepcopy(world)
    nycu.amend(again)
    assert again == world
    assert named(world, "科學三館")[0]["tags"]["building:levels"] == "9"  # what the map knows stays


def test_the_roof_before_the_library_is_not_raised_as_a_shed():
    m, kept = campus(level), []
    ring = library.canopy(m, Polygon(rect(0, 0, 54, 105))).buffer(-1.5)
    survey = {"houses": [{"ring": list(ring.exterior.coords), "height": 5.0, "walls": "R"}, {"ring": rect(300, 0, 8, 6), "height": 5.0, "walls": "R"}]}
    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(buildings, "surveyed", lambda folder: survey)
        patch.setattr(buildings, "raise_block", lambda m, shape, *rest: kept.append(shape.centroid.x))
        features = [item("building", "university", rect(0, 0, 54, 105), name="浩然圖書資訊中心")]
        features[0]["tags"][nycu.OWN] = "nycu"
        nycu._houses(m, features)
    assert kept == [304.0]


def test_library_has_eight_storeys_over_the_map_outline():
    shape, m = Polygon(rect(0, 0, 54, 105)), campus(level)
    top = library.build(m, shape, level)
    assert top - FLOOR == pytest.approx(8 * 3.9)
    low, high = m.bounds()
    assert high[2] < top + 6 and high[0] - low[0] < 54 + 25


def test_no_tall_house_without_a_name_is_drawn_with_one_storey():
    """Three towers of flats stood there one storey high: the survey did not know them, and nobody asked the map."""
    x, y, high = next(h for h in buildings.surveyed(nycu.FOLDER)["heights"] if h[2] > 16)
    box = lambda x, y: rect(x - 10, y - 10, 20, 20)
    spots = {(1200, 1200): {"height": "28.8"}, (1300, 1200): {"building:levels": "7"}, (x, y): {}}
    features = [{"kind": "building", "type": "residential", "shape": "area", "points": box(*spot), "tags": {**tags, nycu.OWN: "nycu", buildings.PLAIN: "yes"}} for spot, tags in spots.items()]
    m = K.Campus(LocalFrame(*K.ORIGIN), level, far=True)
    buildings.others(m, features, nycu.replaces, rooms.plain, nycu.FOLDER)
    for spot in spots:
        house = next(h for h in m.houses if h.volumes[0].shape.distance(K.Point(spot)) < 1)
        assert sum(v.storeys for v in house.volumes) >= 5, spot


def test_heights_of_the_sports_halls():
    shape = Polygon(rect(0, 0, 59, 48))
    assert 11 < sports.gymnasium(campus(level), shape, level) - GROUND < 15
    assert 17 < sports.arena(campus(level), shape, level) - GROUND < 20


@pytest.mark.parametrize("model", [library.build, sports.gymnasium, sports.arena])
def test_foundations_reach_below_a_slope(model):
    m = campus(slope)
    shape = Polygon(rect(0, 0, 54, 105))
    model(m, shape, slope)
    points = np.concatenate([v for parts in m.groups.values() for v, _, _ in parts])
    assert points[:, 2].min() < slope(0, 0)


def test_fields_are_level_and_can_be_stepped_on(world):
    sites = grounds.site(world, slope)
    assert len([s for s in sites if s["fade"] == 8.0]) == 2  # track and courts, the others are the banks below the terraces
    m = Mesh()
    grounds.build(m, world, level)
    floor = np.concatenate([v for (surface, _, solid), parts in m.groups.items() if solid and surface == "asphalt" for v, n, _ in parts if n[0][2] > 0.9])  # the terraces are of concrete
    assert floor[:, 2].max() < GROUND + 0.4


def test_trees_have_known_species(world):
    found = nycu.trees(LocalFrame(*nycu.POSITION), world)
    assert {t["species"] for t in found} >= {"bald_cypress", "bamboo"}
    assert {t["species"] for t in found} <= set(TREES) and len(found) < 2000


def test_budget(whole):
    assert 5_000 < whole.triangles < 600_000


def test_clock_tower_rises_above_the_low_office():
    m = campus(level)
    top = office.build(m, Polygon(rect(0, 0, 53, 25)), level)
    assert top - FLOOR == pytest.approx(21) and m.bounds()[1][2] == pytest.approx(top, abs=0.2)


def test_name_wall_stands_in_the_ground_and_carries_letters():
    m = Mesh()
    gates.name_wall(m, [(0, 0), (8, 1), (16, 0)], slope, 1.9)
    low, high = m.bounds()
    assert low[2] < slope(0, 0) and high[2] == pytest.approx(slope(8, 0) + 1.9)  # its top is level, while the lane climbs beside it
    gates.name_wall(steep := Mesh(), [(0, 0), (8, 1), (16, 0)], lambda x, y: slope(6 * np.asarray(x, float), y), 1.9)
    assert steep.bounds()[1][2] == pytest.approx(slope(96, 0) + 0.6)
    assert any(surface == "painted_metal" and not solid for surface, _, solid in m.groups)


def test_infield_lies_on_the_grass():
    m, shape = Mesh(), Polygon([(0, 0), (90, 0), (80, 50), (50, 80), (0, 90)])
    grounds.infield(m, shape, slope)
    points = np.concatenate([v for parts in m.groups.values() for v, _, _ in parts])
    above = points[:, 2] - slope(points[:, 0], points[:, 1])
    assert 0 < above.min() and above.max() < 0.2
    assert shape.buffer(0.1).contains(Polygon(points[:3, :2]).representative_point())


def test_courts_lie_on_a_hard_floor_added_once(world):
    floors = [f for f in world if f["tags"].get(grounds.FLOOR, nycu.NAME) != nycu.NAME]  # without those under the houses
    assert {f["tags"][grounds.FLOOR] for f in floors} == {"籃球場A  &  排球場", "操場"}  # walks.py lays the track, stadium.py what stands around it
    nycu.amend(world)
    assert sum(f["tags"].get(grounds.FLOOR) == "籃球場A  &  排球場" for f in world) == 1
    m = Mesh()
    grounds.build(m, world, level)
    greens = [v for (surface, colour, _), parts in m.groups.items() if colour == grounds.GREEN for v, _, _ in parts]
    assert len(greens) >= 6  # several fields fit on 100 by 50 metres


def test_the_lawns_before_the_library_are_grass_and_no_hard_floor():
    features = [item("amenity", "university", rect(-500, -500, 1000, 1000), name=P.UNIVERSITY), item("highway", "pedestrian", rect(-60, -60, 70, 100), name=grounds.PLAZA, surface="sett")]
    for _ in range(2):  # again changes nothing
        grounds.pave(features)
    lawns = [f for f in features if (f["kind"], f["type"]) == ("landuse", "grass")]
    size = 128
    laid = walks.plan(features, np.zeros((size, size), np.float32), Grid(size, 2.0), np.zeros((size, size), bool), np.ones((size, size)), cobbles=False)
    middle = Polygon(lawns[0]["points"]).representative_point()
    assert len(lawns) == 4 and not laid.floors
    assert laid.pieces[0].style == walks.TILED and not any(p.shape.contains(middle) for p in laid.pieces)
    assert "floor" not in ground._draw(features, Grid(size, 2.0), laid.done)


def test_teaching_blocks_have_the_storeys_of_the_map():
    m = campus(level)
    assert blocks.builder("科學三館")(m, Polygon(rect(0, 0, 60, 40)), level) - FLOOR == pytest.approx(9 * blocks.STOREY)


def test_third_storey_of_the_humanities_reaches_over_its_door():
    m, shape = campus(level), Polygon(K._outlines()["人社一館"][0])
    with m.house("人社一館", shape):
        humanities.build(m, shape, level)
    house = m.houses[0]
    door = house.doors[0]
    before = Point(door.place + K.outward(door.heading) * 1.5)
    assert [v.base - door.z for v in house.volumes if v.shape.contains(before)] == [pytest.approx(2 * humanities.SH)]
    assert humanities.COURT.contains(before) and shape.buffer(0.1).contains(humanities.GROUND)


def test_stairs_lead_from_the_square_of_the_second_house_of_humanities_to_its_door_and_to_the_garden():
    m, shape = campus(level), Polygon(K._outlines()["人社二舘"][0])
    square, foot = humanities.second_site(m, shape)
    with m.house("人社二館", shape):
        humanities.second(m, shape, level)
    door = m.houses[0].doors[0]
    assert door.z - square["height"] == pytest.approx(humanities.STEPS * humanities.RISER + 0.06)
    assert humanities.PAVED.contains(Point(door.place + K.outward(door.heading) * 1.5)) and humanities.PLAZA.intersection(shape).area < 0.1
    assert 15 * 0.16 < square["height"] - foot["height"] < 17 * 0.16
    assert not Polygon(square["ring"]).intersects(Polygon(foot["ring"]))
