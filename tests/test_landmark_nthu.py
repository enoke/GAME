"""The campus of 國立清華大學: right features, right heights, nothing in the air, doors and bridges that can be reached on foot."""

import copy
import json

import numpy as np
import pytest
from shapely.geometry import Point, Polygon
from test_landmark_qingjiao_path import SCENE, STEP, Walk

from worldgen.compose import terrain
from worldgen.geo import Grid, LocalFrame
from worldgen.landmarks import TREES, nthu, nycu
from worldgen.landmarks.nthu import buildings, courts, garden, gate, grounds, lake, north, south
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


def test_a_part_that_touches_a_modelled_house_belongs_to_it(small):
    small += [item("building:part", "yes", rect(-364, 110, 20, 20), height="80"), item("building:part", "yes", rect(-340, 110, 20, 20), height="80")]
    nthu.amend(small)
    touching, apart = [f for f in small if f["kind"] == "building:part"]
    assert nthu.replaces(touching) and not nthu.replaces(apart)  # else it is drawn as a tower beside the house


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


@pytest.mark.parametrize("name, low, high", [("教育館", 10, 16), ("台達館", 34, 42), ("化學館", 34, 42), ("總圖書館", 20, 34)])
def test_heights_of_known_buildings(name, low, high):
    shape = next((f for f in _features() if f["tags"].get("name") == name and f["kind"] == "building"), None)
    m = K.Campus(FRAME, level)
    north.LOOKS[name](m, m.shape(shape))
    assert low < points(m)[:, 2].max() - GROUND < high


TOWER = 58.6  # metres, after the national survey (foot 88.6, top 147.2). A photograph from 400 m away gives 58. The map says 80 and has the tower 12 m too far from the road, where a photograph from there gave 66


def test_bell_tower_is_as_high_as_on_its_photograph():
    m = K.Campus(FRAME, level)
    south.LOOKS["人文社會館"](m, m.shape(next(f for f in _features() if f["tags"].get("name") == "人文社會館" and f["kind"] == "building")))
    assert points(m)[:, 2].max() - GROUND == pytest.approx(TOWER, abs=1.5)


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
    near = terrain.level_sites(np.asarray(ground(*np.meshgrid(grid.x(), grid.y())), np.float32), grid, K.cuts(plain, []))
    after = lambda x, y: terrain.sample(near, grid, np.asarray(x, float), np.asarray(y, float))
    m = K.Campus(FRAME, after)
    p, way, z = raise_house(m)
    route = [p + K.outward(way) * 16, p + K.outward(way) * 0.6]
    heights, walls = Walk(after, m).along(m.scene(route))
    assert walls == [] and np.abs(np.diff(heights)).max() < STEP
    assert heights[-1] == pytest.approx(z, abs=0.1)


@pytest.mark.parametrize("gap", [12.0, 7.0, 5.0, 3.0])
def test_steps_before_a_door_leave_a_way_to_the_next_house(gap):
    """The door lies twelve steps above the ground and looks at the wall of a neighbour."""
    house, other = Polygon(rect(-20, 0, 40, 30)), Polygon(rect(-20, -gap - 20, 40, 20))
    m = K.Campus(FRAME, level)
    m.learn_ways([item("building", "yes", s.exterior.coords) for s in (house, other)])
    for name, shape in (("甲館", house), ("乙館", other)):
        with m.house(name, shape):
            K.block(m, shape, 2, base=GROUND + 1.9)
            if shape is house:
                p, way, z = K.entrance(m, shape, 0.0, 0.0, GROUND + 1.9)
    walk = Walk(level, m)
    free = [y for y in np.arange(-gap + 0.05, 0.0, 0.05) if walk.floor(p[0], y, GROUND + 3) < GROUND + 0.1]
    assert len(free) * 0.05 > min(1.4, gap - 1.9)
    lane = -gap + 0.7
    routes = [[(16, lane), (0, lane), (0, -0.6)]] + [[(16 * s, lane), (13 * s, lane), (13 * s, -0.7), (0, -0.7)] for s in (-1, 1)]
    reached = []
    for route in routes:
        heights, walls = walk.along(m.scene(route))
        reached.append(walls == [] and np.abs(np.diff(heights)).max() < STEP and heights[-1] == pytest.approx(z, abs=0.1))
    assert reached[0] == (gap > 6.0) and any(reached)


def test_no_door_opens_into_a_closed_yard_or_onto_the_steps_of_another_house():
    """The road is nearest behind the yard, and the ground is highest there."""
    low, around = Polygon(rect(0, 0, 30, 10)), Polygon([(-8, 0), (0, 0), (0, 30), (30, 30), (30, 0), (38, 0), (38, 38), (-8, 38), (-8, 0)])
    ways = item("highway", "service", [(-60, 44), (90, 44)], "line")

    def door_of(ground, *others):
        m = K.Campus(FRAME, ground)
        m.learn_ways([ways, *(item("building", "yes", s.exterior.coords) for s in (low, *others))])
        with m.house("館", low):
            K.block(m, low, 2, base=GROUND)
        return m, m.houses[0].doors[0].place

    assert door_of(level)[1][1] == pytest.approx(10, abs=0.2)
    m, place = door_of(level, around)
    assert place[1] == pytest.approx(0, abs=0.2)
    second = Polygon(rect(0, -14, 30, 10))  # its long side looks at the door of the first
    with m.house("館二", second):
        K.block(m, second, 2, base=GROUND)
    assert m.houses[1].doors[0].place[1] == pytest.approx(-14, abs=0.2)


def test_a_flight_beyond_the_porch_does_not_move_the_door_off_its_paving():
    shape = Polygon(rect(-10, 0, 20, 12))
    ways = [item("highway", "service", [(-30, -10), (30, -10)], "line")]

    def build():
        m = K.Campus(FRAME, level)
        m.learn_ways(ways)
        with m.house("倉庫", shape):
            K.block(m, shape, 1, base=GROUND + K.CUT)
        return m

    first = build()
    K.cuts(first, ways)
    ways.append(item("highway", "steps", first.scene([[0, -3.5], [0, -7]]), "line", width="2.4", **{K.COURT: "nthu 倉庫"}))
    final = build()
    door = final.houses[0].doors[0]
    assert door.place == pytest.approx(first.houses[0].doors[0].place)
    assert door.heading == pytest.approx(180)
    assert len(final.flights) >= 2


def test_an_annex_in_a_courtyard_opens_toward_the_free_side_at_yard_level():
    yard = rect(-17, 0, 34, 24)
    hall = Polygon(rect(-24, -6, 48, 38), [yard])
    hut = Polygon(rect(-7, 3, 14, 5))
    m = K.Campus(FRAME, lambda x, y: level(x, y) + 3.5)
    m.learn_ways([item("building", "yes", hall.exterior.coords) | {"holes": [yard]},
                  item("building", "yes", hut.exterior.coords),
                  item("highway", "service", [(-35, -9), (35, -9)], "line")])
    with m.house("館", hall):
        K.block(m, hall, 2, base=GROUND)
        K.door(m, 0, -6, 180, 2, GROUND)
    with m.house("小屋", hut):
        K.block(m, hut, 1)
    door = m.houses[-1].doors[0]
    assert door.z == GROUND and door.place[1] > 8
    features = []
    K.cuts(m, features)
    assert not K.lift(m, features)


def test_a_shallow_corner_does_not_hide_the_free_side_of_a_small_annex():
    hut = Polygon([(0, 0), (7, 0), (7, 3), (2, 3), (0, 2.7)])
    wall = Polygon(rect(-4, -5, 16, 5))
    m = K.Campus(FRAME, level)
    m.learn_ways([item("building", "yes", q.exterior.coords) for q in (hut, wall)])
    with m.house("小屋", hut):
        K.block(m, hut, 1, base=GROUND + K.CUT, simplify=0.0)
    door = m.houses[0].doors[0]
    assert door.place[1] > 3 and 2 < door.place[0] < 7


def test_a_house_keeps_its_floor_when_the_ground_of_its_neighbour_is_cut():
    def raise_both(m, features):
        m.learn_ways(features)
        for y, wide, deep in ((-22, 60, 40), (4, 12, 7)):  # a small one above a large one
            shape = Polygon(rect(0, y, wide, deep))
            with m.house(f"館{y}", shape):
                K.block(m, shape, 2)
        return [min(v.base for v in house.volumes) for house in m.houses]

    steep = lambda x, y: 50 + 0.25 * np.asarray(y, float) + 0 * np.asarray(x, float)
    grid, plain, features = Grid(256, 1.0), K.Campus(FRAME, steep, far=True), []
    floors = raise_both(plain, features)
    near = terrain.level_sites(np.asarray(steep(*np.meshgrid(grid.x(), grid.y())), np.float32), grid, K.cuts(plain, features))
    after = lambda x, y: terrain.sample(near, grid, np.asarray(x, float), np.asarray(y, float))
    again = K.Campus(FRAME, after)
    assert raise_both(again, features) == pytest.approx(floors, abs=0.01)
    for floor, y in zip(floors, (-22, 4)):
        spots = again.scene(np.stack(np.meshgrid(np.arange(-5, 6), np.arange(y - 3, y + 4)), -1).reshape(-1, 2))
        assert after(*spots.T).max() < floor


def test_a_road_above_a_deep_house_does_not_break_away():
    """The floor lies 5 m below the road, 3 m of ground between the two: the road moves aside, its whole width keeps its height, and no earth gets into the rooms."""
    bank = lambda x, y: GROUND + 5 * np.clip((np.asarray(y, float) - 4) / 8, 0, 1) + 0.0 * np.asarray(x, float)
    features = [item("highway", "service", [(-60, 25), (-30, 25), (100, 25)], "line"), item("highway", "footway", [(-30, 25), (-30, -30)], "line"), item("highway", "footway", [(-60, 21.6), (100, 21.6)], "line")]
    grid, m, shape = Grid(256, 2.0), K.Campus(FRAME, bank, far=True), Polygon(rect(0, 0, 40, 20))
    shift = m.scene(np.zeros((1, 2)))[0]
    for f in features:
        f["points"] = (np.asarray(f["points"], float) + shift).tolist()
    with m.house("館", shape):
        base, _ = K.block(m, shape, 3, base=GROUND)
    cuts = K.cuts(m, features)
    courts.aside(m, features, cuts)
    road, path, foot = (np.asarray(f["points"]) - shift for f in features[:3])
    assert road[0, 1] == road[-1, 1] == 25 and road[(road[:, 0] > 0) & (road[:, 0] < 40), 1].min() > 26 and np.hypot(*np.diff(road, axis=0).T).max() < 60
    assert np.array_equal(path, [[-30, 25], [-30, -30]]) and np.all(foot[:, 1] == 21.6), "what leads past and what lies at the foot of the wall stays"
    x, y = np.meshgrid(grid.x(), grid.y())
    near = terrain.level_sites(np.asarray(bank(x - shift[0], y - shift[1]), np.float32), grid, courts.beside(features, cuts))
    along = np.arange(2, 38, 0.5)
    edges = np.array([terrain.sample(near, grid, along + shift[0], np.interp(along, *road.T) + side + shift[1]) for side in (-2.2, 0, 2.2)])
    assert edges.min() > GROUND + 4.9
    rooms = np.stack(np.meshgrid(np.arange(0.2, 40, 0.8), np.arange(0.2, 20, 0.8)), -1).reshape(-1, 2) + shift
    assert terrain.sample(near, grid, *rooms.T).max() < base
    courts.aside(m, features, cuts)
    assert np.array_equal(np.asarray(features[0]["points"]) - shift, road), "refresh() comes by here again"


def test_the_road_across_a_short_court_limits_the_porch_and_its_steps():
    shape = Polygon(rect(-8, 0, 16, 10))
    features = [item("highway", "service", [(-30, 15), (30, 15)], "line", width="4")]

    def build():
        m = K.Campus(FRAME, level, far=True)
        m.learn_ways(features)
        with m.house("館", shape):
            K.block(m, shape, 2, base=GROUND + K.CUT)
            K.entrance(m, shape, 0, 10, GROUND + K.CUT, width=3, deep=1.8)
        return m

    plain = build()
    cuts = K.cuts(plain, features)
    courts.lay(plain, features, "nthu")
    final = build()
    assert 2.7 < final.kerbs[final.houses[0].key] < 3.0
    assert max(f.bounds[3] for f in final.flights) <= 13.0
    assert all("wall" in site for site in courts.beside(features, cuts) if "entry" in site)
    assert courts.unpaved(final, features) == []


def test_a_bicycle_stand_beside_a_deep_house_keeps_a_level_surface():
    grid = Grid(128, 2.0)
    m = K.Campus(FRAME, lambda x, y: level(x, y) + 4, far=True)
    house = Polygon(rect(-20, 0, 40, 15))
    with m.house("舍", house):
        K.block(m, house, 2, base=GROUND + K.CUT)
    stand = item("amenity", "bicycle_parking", rect(-18, -7, 36, 5))
    road = item("highway", "service", [(-40, -14), (40, -14)], "line", width="4")
    features = [stand, road]
    cuts = K.cuts(m, features)
    shelves = courts.aside(m, features, cuts)
    assert len(shelves) == 1
    near = terrain.level_sites(np.full((grid.size, grid.size), GROUND + 4, np.float32), grid, cuts + shelves)
    x, y = np.meshgrid(np.arange(-18, 18, 0.5), np.arange(-7, -2, 0.5))
    assert np.allclose(terrain.sample(near, grid, x, y), GROUND, atol=0.05)
    assert terrain.sample(near, grid, 0, -14) == pytest.approx(GROUND + 4)


def test_stair_treads_face_up_and_the_risers_face_out():
    m = K.Campus(FRAME, level)
    K.stairs(m, 0, 0, 0, 2, GROUND + 0.6)
    normals = np.concatenate([n for (surface, _, solid), parts in m.groups.items()
                              if surface == "concrete" and not solid for _, n, _ in parts])
    assert np.any(normals[:, 2] > 0.99) and np.any(normals[:, 1] > 0.99)
    assert np.all(normals[:, 2] > -0.01)


def test_a_door_below_a_slope_is_reached_by_a_level_square_and_steps():
    """The land climbs 5 m from the house to the road before its main door. The floor goes up as far as it may, paving lies nearly level, and steps climb the rest."""
    bank = lambda x, y: GROUND + 5 * np.clip((np.asarray(y, float) - 14) / 16, 0, 1) + 0.0 * np.asarray(x, float)
    grid, shape = Grid(256, 2.0), Polygon(rect(0, 0, 40, 20))
    shift = K.Campus(FRAME, bank, far=True).scene(np.zeros((1, 2)))[0]
    land = lambda x, y: bank(np.asarray(x) - shift[0], np.asarray(y) - shift[1])
    features = [item("highway", "residential", (np.array([(-60, 40), (100, 40)]) + shift).tolist(), "line"), item("highway", "footway", (np.array([(20, 21), (20, 40)]) + shift).tolist(), "line")]

    def raise_house():
        m = K.Campus(FRAME, land, far=True)
        m.learn_ways(features)
        with m.house("館", shape):
            base = K.level(m, shape)
            K.block(m, shape, 3, base=base)
            K.entrance(m, shape, 20, 20, base)
        return m, base

    m, first = raise_house()
    K.cuts(m, features)
    assert K.lift(m, features)
    m, floor = raise_house()
    assert first + 0.35 < floor <= first + 1.61
    assert not K.lift(m, features), "a floor goes up once"
    cuts = K.cuts(m, features)
    courts.lay(m, features, "nthu")
    courts.lay(m, features, "nthu")
    x, y = np.meshgrid(grid.x(), grid.y())
    near = terrain.level_sites(np.asarray(land(x, y), np.float32), grid, courts.sites(features, "nthu") + courts.beside(features, cuts) + courts.ramps(features, "nthu"))
    after = lambda x, y: terrain.sample(near, grid, np.asarray(x, float), np.asarray(y, float))
    squares = [f for f in features if f["type"] == "pedestrian"]
    flights = [f for f in features if f["type"] == "steps"]
    assert len(squares) == 1 and flights
    planned = K.Campus(FRAME, land)
    planned.learn_ways(features)
    assert len(planned.flights) == len(flights)
    assert all(area.covers(Point(planned.points(f).mean(axis=0))) for area, f in zip(planned.flights, flights))
    inner = Polygon(np.asarray(squares[0]["points"])).buffer(-2.6)
    spots = np.array([p for p in np.stack(np.meshgrid(np.arange(-20, 60), np.arange(24, 40)), -1).reshape(-1, 2) + shift if inner.contains(Point(p))])
    assert np.hypot(*[(after(*(spots + d).T) - after(*(spots - d).T)) / 2 for d in np.eye(2)]).max() < 0.13
    way = np.arange(20.5, 39.5, 0.25)
    level = after(20 + shift[0], way + shift[1])
    assert level[0] < floor and abs(level[-1] - GROUND - 5) < 0.1 and np.abs(np.diff(level) / 0.25).max() < 0.75
    ends = np.array([f["points"][k] for f in flights for k in (0, -1)]) - shift
    assert after(*(ends[np.argmax(ends[:, 1])] + shift)) == pytest.approx(land(*(ends[np.argmax(ends[:, 1])] + shift)), abs=0.35)
    path = next(f for f in features if f["type"] == "footway" and K.COURT not in f["tags"]) if any(f["type"] == "footway" and K.COURT not in f["tags"] for f in features) else None
    assert path is None or np.asarray(path["points"])[:, 1].min() - shift[1] > ends[:, 1].max(), "the mapped path gives way to the steps"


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


def test_every_main_door_gets_a_square_that_the_other_campus_leaves_alone():
    features = [item("highway", "service", [(-100, -22), (300, -22)], "line")]
    squares = lambda: [f for f in features if K.COURT in f["tags"] and f["type"] == "pedestrian"]
    for campus, x in (("nthu", 0.0), ("nycu", 100.0), ("nthu", 0.0)):  # the second run of a campus replaces its own
        m = K.Campus(FRAME, level)
        with m.house("某館", Polygon(rect(x, 0, 40, 20)), "teaching"):
            K.block(m, Polygon(rect(x, 0, 40, 20)), 3)
            K.entrance(m, Polygon(rect(x, 0, 40, 20)), x + 20, 0, GROUND, 3.4, 5.0, 3.0, 3.2)
        courts.lay(m, features, campus)
    assert sorted(f["tags"][K.COURT] for f in squares()) == ["nthu 某館", "nycu 某館"]
    for f, x in zip(sorted(squares(), key=lambda f: f["tags"][K.COURT]), (20.0, 120.0)):
        assert Polygon(f["points"]).contains(Point(x, -4.0)) and Polygon(f["points"]).bounds[1] > -20.0


def test_no_main_door_opens_onto_bare_earth():
    """A hut of 30 m2 gets a few slabs, a hall a square; without them the list names both."""
    features = [item("highway", "service", [(-100, -40), (300, -40)], "line")]
    m = K.Campus(FRAME, level)
    for name, x, wide, deep in (("哨", 0.0, 6.0, 5.0), ("館", 60.0, 40.0, 20.0)):
        with m.house(name, Polygon(rect(x, 0, wide, deep)), "teaching"):
            K.block(m, Polygon(rect(x, 0, wide, deep)), 1)
            K.entrance(m, Polygon(rect(x, 0, wide, deep)), x + wide / 2, 0, GROUND, 1.6, 2.0, 2.6, 2.2)
    assert courts.unpaved(m, features) == ["哨", "館"]
    courts.lay(m, features, "nthu")
    assert courts.unpaved(m, features) == []
    hut, hall = (Polygon(next(f["points"] for f in features if f["tags"].get(K.COURT) == f"nthu {name}" and f["type"] == "pedestrian")).area for name in ("哨", "館"))
    assert 5 < hut < 20 and hall > 60


def test_every_main_door_of_the_real_campus_has_paving_before_it(real):
    """Test the current doors against their own paving, even when the saved scene has older entrances."""
    frame, ground, _ = real
    features = _features()
    for campus in (nthu, nycu):
        campus.amend(features)
        campus.site(frame, ground, features)
        m = K.Campus(frame, ground, far=True)
        campus._houses(m, features)
        assert courts.unpaved(m, features) == [], campus.__name__


def test_no_hump_comes_through_a_square_of_the_builders():
    """One with a hump of 0.3 m becomes a plane with its old fall. One on two levels stays, and so does one that is levelled elsewhere."""
    hill = lambda x, y: GROUND + 0.02 * np.asarray(x, float) + 0.3 * np.exp(-((np.asarray(x, float) - 15) ** 2 + (np.asarray(y, float) - 15) ** 2) / 20) + 2.0 * (np.asarray(x, float) > 115)
    features = []
    for x in (0, 100, 0):
        K.floor(features, "館", Polygon(rect(x, 0, 30, 30)))
    m, grid = K.Campus(FRAME, hill), Grid(256, 2.0)
    shift = m.scene(np.zeros((1, 2)))[0]
    for f in features:
        f["points"] = (np.asarray(f["points"], float) + shift).tolist()
    found = courts.humps(m, features[:2], "館", [])
    assert len(found) == 1 and found[0]["even"] == 1.0 and courts.humps(m, features[:1], "館", [found[0]]) == []
    at = lambda x, y: hill(*(np.asarray(v, float) - s for v, s in zip((x, y), shift)))
    near = terrain.level_sites(np.asarray(at(*np.meshgrid(grid.x(), grid.y())), np.float32), grid, found)
    line = np.linspace(4, 26, 12)
    z = terrain.sample(near, grid, line + shift[0], np.full(12, 15.0) + shift[1])
    assert np.abs(z - np.polyval(np.polyfit(line, z, 1), line)).max() < 0.02 and np.polyfit(line, z, 1)[0] == pytest.approx(0.02, abs=0.01)


def test_a_door_stays_where_it_was_chosen():
    """site() levels the ground and paves before it, and build() looks for it again on that ground."""
    ways = [item("highway", "service", [(-100, -12), (100, -12)], "line"), item("highway", "service", [(-100, 28), (100, 28)], "line")]
    hill = lambda x, y: GROUND + np.maximum(0.0, 0.4 * (np.asarray(y, float) - 18)) + 0.0 * np.asarray(x, float)

    def raised(ground, features, deep=20.0):
        m = K.Campus(FRAME, ground, far=True)
        m.learn_ways(features)
        with m.house("倉庫", Polygon(rect(0, 0, 30, 20)), "shed"):
            K.block(m, Polygon(rect(0, 0, 30, deep)), 1, base=GROUND)
        return m, m.houses[0].doors[0].place

    m, first = raised(hill, ways)
    assert first[1] == pytest.approx(0.0, abs=0.1)
    near = [*ways, item("highway", "footway", [(-100, 21), (100, 21)], "line")]  # a door on the other side would look better now
    assert raised(level, near)[1][1] == pytest.approx(20.0, abs=0.1)
    for _ in range(2):  # site() may run again
        K.cuts(m, near)
    assert sum(K.DOOR in f["tags"] for f in near) == 1
    m, again = raised(level, near)
    assert again == pytest.approx(first, abs=0.05)
    near[-1 if K.DOOR in near[-1]["tags"] else -2]["points"] = m.scene(np.array([[15.0, -3.0]])).tolist()  # the house has another outline since
    assert raised(level, near)[1][1] == pytest.approx(20.0, abs=0.1)


def test_courts_have_their_official_sizes():
    m = K.Campus(FRAME, level)
    grounds.tennis(m)
    blue = np.concatenate([v for (_, c, _), parts in m.groups.items() if c == grounds.COURT_BLUE for v, _, _ in parts])
    assert Polygon(blue[:, :2]).convex_hull.area > 0 and len(blue) == 4 * 6
    long = np.hypot(*(blue[:6, :2][:, None] - blue[:6, :2][None]).reshape(-1, 2).T).max()
    assert long == pytest.approx(np.hypot(23.8, 11.0), abs=0.1)
    inner = grounds.OVAL.buffer(grounds.INNER + 0.3, quad_segs=24).exterior.length
    assert 385 < inner < 400  # the lane inside is nearly 400 m long


def test_only_real_stairs_have_a_handrail():
    """Steps themselves are laid by compose/walks.py; a way that rises 8 cm per metre is a path."""
    flight = [item("highway", "steps", [(0, 0), (12, 0)], "line")]
    everywhere = Polygon(rect(-50, -50, 100, 100))
    for ground, rails in ((slope, False), (lambda x, y: GROUND + 0.3 * np.asarray(x, float), True)):
        m = K.Campus(FRAME, ground)
        grounds.flights(m, flight, everywhere)
        assert bool(m.groups) == rails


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
    assert high[2] - ground(np.array([-547.0]), np.array([-104.0]))[0] == pytest.approx(TOWER, abs=1.5)


def test_start_and_trees(real):
    frame, ground, features = real
    trees = nthu.trees(frame, features)
    assert {t["species"] for t in trees} <= set(TREES) and 100 < len(trees) < 2000
    (x, y), goal = (frame.to_local(*p) for p in nthu.VIEW)
    m = K.Campus(frame, ground)
    assert not any(m.shape(f).contains(Point(m.campus([x, y]))) for f in features if f["kind"] == "building" and f["shape"] == "area" and len(f["points"]) > 3)
    water = m.shape(lake._find(m, features, "成功湖", "natural"))
    assert not water.contains(Point(m.campus([x, y]))) and water.buffer(12).contains(Point(m.campus([x, y])))
