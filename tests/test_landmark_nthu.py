"""The campus of 國立清華大學: right features, right heights, nothing in the air, doors and bridges that can be reached on foot."""

import copy
import json

import numpy as np
import pytest
from shapely.geometry import Point, Polygon
from test_landmark_qingjiao_path import SCENE, STEP, Walk

from worldgen.compose import terrain
from worldgen.geo import Grid, LocalFrame
from worldgen.landmarks import TREES, nthu
from worldgen.landmarks.nthu import buildings, garden, gate, grounds, lake, north, south
from worldgen.landmarks.nthu import kit as K

GROUND = 60.0
FRAME = LocalFrame(*K.ORIGIN)


def level(x, y):
    return np.full(np.shape(x), GROUND)


def slope(x, y):
    return GROUND + 0.08 * np.asarray(x, float)


def item(kind, type_, ring, shape="area", **tags):
    return {"kind": kind, "type": type_, "shape": shape, "points": [list(map(float, p)) for p in ring], "tags": tags}


def rect(x, y, w, d):
    return [(x, y), (x + w, y), (x + w, y + d), (x, y + d), (x, y)]


def points(m):
    return np.concatenate([v for parts in m.groups.values() for v, _, _ in parts])


@pytest.fixture
def small():
    """A square campus whose middle is where the middle of the real one lies."""
    x, y = nthu.MIDDLE
    return [
        item("amenity", "university", rect(x - 700, y - 700, 1400, 1400), name=nthu.NAME),
        item("building", "university", rect(-400, 100, 40, 30), name="工程一館"),
        item("building", "university", rect(5000, 100, 40, 30), name="工程一館"),
        item("building", "university", rect(-159, 261, 28, 38), name="小吃部"),
        item("building", "yes", rect(-129, 251, 20, 20), name="小吃部"),
        item("building", "university", rect(-300, -100, 40, 30), name="研教四區"),
        item("building", "dormitory", rect(-200, -200, 40, 30), name="某新宿舍"),
        item("highway", "footway", [(37, 324), (55, 336)], "line", name="克恭橋", bridge="yes"),
        item("highway", "footway", [(37, 0), (55, 12)], "line", name="另一座橋", bridge="yes"),
        item("natural", "tree", [(48, 452)], "point"),
    ]


def test_replaces_only_what_stands_on_this_campus(small):
    nthu.amend(small)
    marked = [i for i, f in enumerate(small) if nthu.replaces(f)]
    assert marked == [1, 3, 4, 5, 6, 7]  # all houses of the campus, because one can walk into each; not the namesake 5 km away


def test_other_houses_get_a_model_and_storeys_and_keep_what_the_map_knows(small):
    small[6]["tags"]["building:levels"] = "9"
    nthu.amend(small)
    assert small[6]["tags"]["building:levels"] == "9" and buildings.PLAIN in small[6]["tags"]
    assert small[4]["tags"]["building:levels"].isdigit() and buildings.PLAIN in small[4]["tags"]
    assert "building:levels" not in small[2]["tags"]  # belongs to another school


def test_amend_twice_changes_nothing(small):
    nthu.amend(small)
    again = copy.deepcopy(small)
    nthu.amend(again)
    assert again == small


def test_paved_floors_have_no_holes_and_spare_the_lawn(small):
    nthu.amend(small)
    floors = [f for f in small if f["tags"].get(K.FLOOR) == nthu.NAME]
    assert len(floors) > 10 and not any(f.get("holes") for f in floors)
    lawn = Point(-449.8, 408.0)
    assert not any(Polygon(f["points"]).contains(lawn) for f in floors)


@pytest.mark.parametrize("name, low, high", [("教育館", 10, 16), ("台達館", 24, 32), ("化學館", 28, 36), ("總圖書館", 20, 34)])
def test_heights_of_known_buildings(name, low, high):
    shape = next((f for f in _features() if f["tags"].get("name") == name and f["kind"] == "building"), None)
    m = K.Campus(FRAME, level)
    north.LOOKS[name](m, m.shape(shape))
    assert low < points(m)[:, 2].max() - GROUND < high


def test_bell_tower_is_80_metres_high():
    """The height is on the map."""
    m = K.Campus(FRAME, level)
    south.LOOKS["人文社會館"](m, m.shape(next(f for f in _features() if f["tags"].get("name") == "人文社會館" and f["kind"] == "building")))
    assert points(m)[:, 2].max() - GROUND == pytest.approx(80, abs=1.5)


def _features():
    if not (SCENE / "features.json").exists():
        pytest.skip("the scene has not been built")
    return json.loads((SCENE / "features.json").read_text("utf-8"))


@pytest.mark.parametrize("ground", [level, slope])
@pytest.mark.parametrize("heading", [0, 90, 180, 270])
def test_a_door_can_be_reached_on_foot(ground, heading):
    """As the package does it: first the earth that rises above the floor is taken away, then the house is built."""
    def raise_house(m):
        shape = Polygon(rect(-20, -15, 40, 30))
        with m.house("館", shape):
            base, _ = K.block(m, shape, 4)
            return K.entrance(m, shape, *(K.outward(heading) * 40), base)

    grid, plain = Grid(256, 1.0), K.Campus(FRAME, ground, far=True)
    raise_house(plain)
    near = terrain.level_sites(np.asarray(ground(*np.meshgrid(grid.x(), grid.y())), np.float32), grid, K.cuts(plain))
    after = lambda x, y: terrain.sample(near, grid, np.asarray(x, float), np.asarray(y, float))
    m = K.Campus(FRAME, after)
    p, way, z = raise_house(m)
    route = [p + K.outward(way) * 16, p + K.outward(way) * 0.6]
    heights, walls = Walk(after, m).along(m.scene(route))
    assert walls == [] and np.abs(np.diff(heights)).max() < STEP
    assert heights[-1] == pytest.approx(z, abs=0.1)


def test_foundations_reach_below_a_slope():
    for name, spec in list(buildings.TABLE.items())[:12]:
        m = K.Campus(FRAME, slope)
        buildings.raise_block(m, Polygon(rect(-30, -12, 60, 24)), spec, name)
        v = points(m)
        assert v[v[:, 0] < -28][:, 2].min() < slope(-30, 0)


def test_pylon_of_the_gate_stands_in_the_ground_and_carries_the_name():
    m = K.Campus(FRAME, level)
    gate._pylon(m, *gate.PYLON)
    v = points(m)
    assert v[:, 2].min() < GROUND and 12.5 < v[:, 2].max() - GROUND < 15
    assert any(surface == "painted_metal" and not solid for surface, _, solid in m.groups)


def test_courts_have_their_official_sizes():
    m = K.Campus(FRAME, level)
    grounds.tennis(m)
    blue = np.concatenate([v for (_, c, _), parts in m.groups.items() if c == grounds.COURT_BLUE for v, _, _ in parts])
    assert Polygon(blue[:, :2]).convex_hull.area > 0 and len(blue) == 4 * 6
    long = np.hypot(*(blue[:6, :2][:, None] - blue[:6, :2][None]).reshape(-1, 2).T).max()
    assert long == pytest.approx(np.hypot(23.8, 11.0), abs=0.1)
    inner = grounds.OVAL.buffer(grounds.INNER + 0.3, quad_segs=24).exterior.length
    assert 385 < inner < 400  # the lane inside is nearly 400 m long


def test_the_garden_stands_in_the_ground():
    m = K.Campus(FRAME, slope)
    garden.build(m)
    v = points(m)
    for x, y in (garden.SUNDIAL, garden.CLOCK, garden.ARCH, garden.RING, garden.SHELL, garden.GRAVE, (-26, 533), (-104, 404), (-599, -364), (-396.5, 328)):
        near = v[np.hypot(v[:, 0] - x, v[:, 1] - y) < 7]
        assert len(near) and near[:, 2].min() < slope(x, 0)


@pytest.fixture(scope="module")
def real():
    if not (SCENE / "near.r32").exists():
        pytest.skip("the scene has not been built")
    scene = json.loads((SCENE / "scene.json").read_text("utf-8"))
    frame, grid = LocalFrame(scene["lat"], scene["lon"]), Grid(2048, 2.0)
    height = np.fromfile(SCENE / "near.r32", "<f4").reshape(2048, 2048)
    features = _features()
    nthu.amend(features)
    return frame, lambda x, y: terrain.sample(height, grid, np.asarray(x, float), np.asarray(y, float)), features


def test_bridges_and_walk_of_the_lake_can_be_crossed(real):
    frame, ground, features = real
    m = K.Campus(frame, ground)
    lake.build(m, features)
    walk = Walk(ground, m)
    for name in (lake.WALK, lake.HEART, lake.STRAIT, lake.RED):
        line = m.points(lake._find(m, features, name))
        line = K.curve(line, 1.0) if len(line) > 3 else line
        heights, walls = walk.along(m.scene(line))
        assert walls == [], name
        assert np.abs(np.diff(heights)).max() < STEP, name


def test_whole_campus_keeps_the_budget(real):
    frame, ground, features = real
    whole, far = nthu.build(frame, ground, features), nthu.build_far(frame, ground, features)
    assert 300_000 < whole.triangles < 950_000 and far.triangles < 70_000  # the shade adds an eighth, see shelter.bake()
    low, high = (np.array(b) for b in whole.bounds())
    assert high[2] - ground(np.array([-547.0]), np.array([-82.5]))[0] == pytest.approx(80, abs=1.5)


def test_start_and_trees(real):
    frame, ground, features = real
    trees = nthu.trees(frame, features)
    assert {t["species"] for t in trees} <= set(TREES) and 100 < len(trees) < 2000
    (x, y), goal = (frame.to_local(*p) for p in nthu.VIEW)
    m = K.Campus(frame, ground)
    assert not any(m.shape(f).contains(Point(m.campus([x, y]))) for f in features if f["kind"] == "building" and f["shape"] == "area" and len(f["points"]) > 3)
    water = m.shape(lake._find(m, features, "成功湖", "natural"))
    assert not water.contains(Point(m.campus([x, y]))) and water.buffer(12).contains(Point(m.campus([x, y])))
