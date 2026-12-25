"""Footpaths, stairs, parking places and sports grounds: what is laid, how it lies on the ground, and the map of the edges."""

import numpy as np
import pytest
import shapely
from shapely.geometry import LineString, Point, Polygon, box

from worldgen.compose import ground, package, roads, street, terrain, walks
from worldgen.geo import Grid, LocalFrame
from worldgen.landmarks.nthu import courts
from worldgen.region import files
from worldgen.sources import landcover as lc, osm

GRID = Grid(256, 2.0)
FLAT = np.zeros((256, 256), np.float32)
DRY, TOWN = np.zeros((256, 256), bool), np.ones((256, 256), np.float32)
HILL = (GRID.x()[None, :] * 0.25 + 3 * np.sin(GRID.y()[:, None] / 20)).astype(np.float32)


def way(kind, points, **tags):
    return {"kind": "highway", "type": kind, "shape": "line", "points": points, "tags": {"highway": kind, **tags}}


def area(kind, value, west, south, east, north, **tags):
    ring = [[west, south], [east, south], [east, north], [west, north], [west, south]]
    return {"kind": kind, "type": value, "shape": "area", "points": ring, "tags": {kind: value, **tags}}


def lay(features, height=FLAT, wet=DRY, lived=TOWN):
    return walks.plan(features, height, GRID, wet, lived)


def corners(found, height=FLAT):
    """All corners of the sheets as x, y, z, and what is known of them."""
    tiles, ramps = walks.build(found, height, GRID, DRY)
    v, place, look = (np.concatenate([t[k][t["index"]] for t in tiles.values()]) for k in ("vertex", "place", "look"))
    return np.column_stack([v[:, 0], -v[:, 2], v[:, 1]]), place, look, ramps


def test_a_path_lies_on_the_ground_with_its_width():
    found = lay([way("footway", [[-80, 3], [0, 5], [60, 40]], surface="paving_stones", width="2")], HILL)
    (piece,) = found.pieces
    assert piece.width == 2 and 135 < piece.shape.area / 2 < 160
    v, place, _, _ = corners(found, HILL)
    above = v[:, 2] - terrain.sample(HILL, GRID, v[:, 0], v[:, 1])
    top = above > -0.02
    assert (above[top] > 0.03).all() and above[top].max() < 0.15 and above[~top].max() < -0.05 and np.abs(place[:, 0]).max() < 1.02
    assert np.abs(place[~top, 0]).min() > 0.9 or np.abs(place[~top, 1] - LineString(piece.line).length / 2).min() > 1  # the edges reach into the soil
    assert np.ptp(place[:, 1]) == pytest.approx(LineString(piece.line).length, abs=0.05)


def test_paths_end_at_roads_and_houses_and_leave_out_water():
    wet = DRY.copy()
    wet[:, 180:190] = True
    items = [way("footway", [[-100, 0], [200, 0]], surface="concrete"), way("tertiary", [[-50, -100], [-50, 100]]), area("building", "yes", 0, -10, 20, 10)]
    shapes = [p.shape for p in lay(items, wet=wet).pieces]
    assert len(shapes) == 4  # before the road, up to the house, to the water and beyond it
    for x in (-50, 10, 110):
        assert not any(s.intersects(walks.box(x - 1, -1, x + 1, 1)) for s in shapes)


def test_paths_that_meet_do_not_lie_on_each_other():
    wide = way("footway", [[-60, 0], [0, 0], [60, 5]], surface="paving_stones", width="3")
    items = [way("footway", [[0, 0], [20, 40]], surface="concrete", width="2"), wide, way("footway", [[30, -40], [30, 40]], surface="concrete", width="2"),
             way("footway", [[-40, 0], [-40, -60]], surface="paving_stones", width="2"), area("highway", "pedestrian", -50, -40, -30, -20, surface="concrete", area="yes")]
    pieces = lay(items).pieces
    shapes = [p.shape for p in pieces]
    assert max(a.intersection(b).area for i, a in enumerate(shapes) for b in shapes[:i]) < 0.02
    assert [p.shape.area for p in pieces if p.width == 3][0] > 350  # the wide one goes through
    for spot in ((1.2, 2.4), (30, 4.6), (30, 0.6), (-40, -1.6), (-40, -19.9), (-40, -40.1)):  # and no gap is left where they meet
        assert min(s.distance(Point(spot)) for s in shapes) < 0.1
    corners(walks.Plan(pieces=pieces), HILL)


def test_the_square_before_a_door_of_a_school_has_bands():
    square = lambda west, surface: area("highway", "pedestrian", west, 0, west + 12, 9, surface=surface, area="yes")
    school = area("amenity", "university", -100, -100, 100, 100)
    found = {round(p.shape.centroid.x): p for p in lay([school, square(0, "paving_stones"), square(40, "concrete:plates"), square(150, "paving_stones")]).pieces}
    assert found[6].size[0] == pytest.approx(4.5) and found[6].size[1] in (1, 2, 3)
    assert found[46].style == walks.POURED and found[46].size == found[156].size == (0, 0)
    look = corners(walks.Plan(pieces=[found[6]]))[2]
    assert (look[:, 1:3] == np.float32(found[6].size)).all()  # so the shader knows it from a path, whose third number is 0


def test_trails_far_from_houses_stay_earth():
    items = [way("path", [[-100, 0], [100, 0]]), way("footway", [[-100, 20], [100, 20]], surface="gravel"), way("track", [[-100, 40], [100, 40]])]
    found = lay(items, lived=FLAT)
    assert not found.pieces and not found.done
    assert lay(items[:1]).pieces


def test_stairs_have_real_steps_and_a_slope_to_walk_on():
    height = np.clip(GRID.x()[None, :] * 0.4, 0, 6).repeat(256, 0).astype(np.float32)
    v, _, look, ramp = corners(lay([way("steps", [[0, 0], [15, 0]], surface="concrete")], height), height)
    levels = np.unique(v[look[:, 1] > 0][:, 2])  # the low walls beside them have no width
    levels = levels[np.append(True, np.diff(levels) > 0.05)]
    assert 30 < len(levels) < 45 and np.diff(levels[1:]).max() < 0.2
    up = np.column_stack([ramp[:, 0], -ramp[:, 2], ramp[:, 1]])
    off = up[:, 2] - terrain.sample(height, GRID, up[:, 0], up[:, 1])
    assert -0.05 < off.min() and off.max() < 0.35


def test_cars_stand_on_their_places_and_not_in_the_lane():
    found = lay([area("amenity", "parking", -30, -20, 30, 13), way("service", [[-60, -3], [60, -3]])])
    assert int(found.pieces[0].style) == walks.CARS
    spots = np.concatenate(found.cars)
    assert len(spots) > 30 and (np.abs(spots[:, 0]) < 29).all() and (spots[:, 1] > -20).all() and (spots[:, 1] < 13).all()
    assert (np.abs(spots[:, 1] + 3) > 4).all()
    parked = street.park(found.cars, found.scooters, FLAT, GRID, 1)
    assert 0 < sum(map(len, parked.values())) <= len(spots) and all(rows.shape[1] == 16 for rows in parked.values())


@pytest.mark.parametrize("sport, size, count", [("basketball", (17, 30), 1), ("basketball", (38, 32), 2), ("tennis", (36, 36), 2), ("soccer", (60, 100), 0)])
def test_courts_fill_their_place(sport, size, count):
    found = lay([area("leisure", "pitch", 0, 0, *size, sport=sport)])
    assert len(found.pieces) == bool(count)
    if count:
        wide, deep = found.pieces[0].size
        assert round(size[0] * size[1] / wide / deep) == count


def test_a_landmark_keeps_its_own_floor():
    own = area("highway", "pedestrian", 0, 0, 30, 30, surface="paving_stones", **{walks.OWN: "x"})
    found = lay([own, area("leisure", "pitch", 2, 2, 20, 28, sport="basketball"), way("footway", [[-20, 10], [15, 10]], surface="concrete")])
    assert len(found.pieces) == 1 and found.pieces[0].shape.bounds[2] < 1 and id(own) not in found.done


def test_the_map_of_edges_knows_how_far_a_place_is_from_them():
    items = [area("highway", "pedestrian", -20, -10, 0, 10, surface="paving_stones"), area("building", "yes", 30, -10, 50, 10)]
    picture = np.asarray(walks.borders(lay(items), items, GRID.half)).astype(float)
    metres = picture / 255 * 2 * walks.REACH - walks.REACH
    at = lambda x, y, k: metres[int(256 - y), int(x + 256), k]
    assert picture.shape == (512, 512, 3)
    for x, expected in ((-10, 4), (-2, 2), (0, 0), (2, -2), (10, -4)):
        assert abs(at(x, 0, 0) - expected) < 0.05
    for x, expected in ((40, 4), (32, 2), (30, 0), (28, -2), (0, -4)):
        assert abs(at(x, 0, 1) - expected) < 0.05


def test_what_is_laid_is_not_painted_and_schools_have_lawns():
    cover = np.full((256, 256), lc.BUILT, np.uint8)
    reflect = np.broadcast_to(np.array((0.06, 0.08, 0.05, 0.13), np.float32), (256, 256, 4)).copy()
    school = area("amenity", "school", -200, -200, 0, 200)
    items = [school, area("amenity", "parking", -100, -20, -60, 20)]
    found = lay(items)
    share = ground.weights(FLAT, GRID, cover, reflect, items, laid=found.done)
    lawn, paving = (share[ground.INDEX[k]] for k in ("lawn", "paving"))
    assert lawn[128, 40:110].mean() > 0.7 and paving[128, 150:240].mean() > 0.7
    assert share[ground.INDEX["asphalt"]].max() < 0.1


def test_cars_stand_where_the_map_tells():
    road = way("service", [[-90, 0], [90, 0]], width="7.5")
    (free,), (full,) = (roads.lines([road | {"tags": road["tags"] | more}], 200) for more in ({}, {"parking:right": "lane"}))
    assert not free["stand"].any() and full["stand"][:, 1].mean() > 0.8 and not full["stand"][:, 0].any()


def test_strips_are_cut_into_squares_without_losing_a_triangle():
    items = [way("tertiary", [[-150, -150], [150, 160]])]
    strips = roads.build(roads.lines(items, 200), HILL, GRID, 200)
    tiles = walks.tiles({k: v for k, v in strips.items() if k != "index"}, strips["index"])
    assert {"-1_0", "0_-1"} <= set(tiles)
    assert sum(len(t["index"]) for t in tiles.values()) == len(strips["index"])


def test_a_green_patch_seen_from_space_becomes_a_lawn_in_a_square():
    square = area("highway", "pedestrian", -40, -40, 40, 40, surface="sett")
    green = np.zeros((256, 256), np.float32)
    green[int(GRID.index(0, 20)[0]) - 8 : int(GRID.index(0, 20)[0]) + 8, 118:138] = 0.7
    found = walks.plan([square], FLAT, GRID, np.zeros((256, 256), bool), np.ones((256, 256)), green=green, cobbles=False)
    laid = found.pieces[0].shape
    assert found.pieces[0].style == walks.TILED and not laid.contains(Point(0, 20)) and laid.contains(Point(0, -20)) and laid.contains(Point(38, 38))
    assert 300 < 6400 - laid.area < 1300


@pytest.mark.parametrize("width", (None, 11.1))  # some maps draw the whole ground, others only the lanes
def test_a_running_track_has_round_ends_and_a_red_floor_beside_the_field(width):
    ring, *hole = (np.asarray(LineString([(-42, 0), (42, 0)]).buffer(46 - w, quad_segs=4).exterior.coords).tolist() for w in (0, width) if w is not None)
    track = {"kind": "leisure", "type": "track", "shape": "area", "tags": {}, "points": ring, "holes": hole}
    field = area("leisure", "pitch", -50, -30, 50, 30, sport="soccer")
    found = [p for p in lay([track, field]).pieces if p.style == walks.RUNNING]
    lanes, ends, starts = [p for p in found if p.line is not None], [p for p in found if p.line is None and p.size[1] == 1], [p for p in found if p.line is None and p.size[1] == 0]
    assert len(starts) == 2 and all(p.shape.bounds[3] < -35 or p.shape.bounds[1] > 35 for p in starts) and {round(np.sign(p.shape.centroid.x)) for p in starts} == {1, -1}
    assert len(lanes) == 1 and len(ends) == 2 and not any(p.shape.contains(Point(0, 0)) for p in found)
    assert np.abs(np.hypot(*(lanes[0].line[lanes[0].line[:, 0] > 43] - (42, 0)).T) - 46).max() < 0.3
    walks.build(walks.Plan(pieces=found), FLAT, GRID, DRY)


def test_a_dark_red_square_is_laid_with_small_stones_and_a_pale_one_with_slabs():
    square = area("highway", "pedestrian", -40, -40, 40, 40, surface="paving_stones")
    kind = lambda colour: walks.plan([square], FLAT, GRID, np.zeros((256, 256), bool), np.ones((256, 256)), seen=np.full((256, 256, 3), colour, np.float32)).pieces[0]
    assert kind((0.13, 0.12, 0.09)).style == walks.PAVERS and int(kind((0.13, 0.12, 0.09)).seed * 3.99) == 2
    assert kind((0.12, 0.12, 0.11)).style == walks.PAVERS and int(kind((0.12, 0.12, 0.11)).seed * 3.99) == 0
    assert kind((0.20, 0.19, 0.15)).style == walks.GRANITE


def test_a_path_around_a_block_is_not_a_square_as_large_as_the_block():
    nodes = [{"lat": 24.79 + a, "lon": 120.99 + b} for a, b in ((0, 0), (0, 0.001), (0.001, 0.001), (0.001, 0), (0, 0))]
    read = lambda **tags: osm.read(LocalFrame(24.79, 120.99), [{"type": "way", "id": 1, "tags": tags, "geometry": nodes}])[0]["shape"]
    assert read(highway="footway") == "line" and read(highway="footway", area="yes") == "area" and read(highway="pedestrian") == "area" and read(building="yes") == "area"


def test_no_ground_comes_through_a_strip():
    rough = (HILL + np.random.default_rng(1).normal(0, 0.10, HILL.shape)).astype(np.float32)
    strips = roads.build(roads.lines([way("tertiary", [[-150, -150], [150, 160]])], 200), rough, GRID, 200)
    ground = walks._Ground(rough, GRID, DRY)
    def least(vertex):
        middle = vertex[strips["index"].reshape(-1, 3)].mean(1).astype(float)
        return (middle[:, 1] - ground.top(middle[:, 0], -middle[:, 2])).min()
    assert least(strips["vertex"]) < 0 < least(walks.lift(strips["vertex"], strips["index"], rough, GRID))


def test_a_path_gets_steps_where_it_is_too_steep_and_only_there():
    bank = np.broadcast_to(np.clip(GRID.x() * 0.9, 0, 4.0)[None, :], (256, 256)).astype(np.float32)
    path = way("footway", [[-60, 3], [60, 3]], surface="concrete", width="2")
    found = lay([path], bank)
    flight, *sheets = sorted(found.pieces, key=lambda p: not p.steps)
    assert flight.steps and len(sheets) == 2 and not any(p.steps for p in sheets)
    west, _, east, _ = flight.shape.bounds
    assert -7 < west < 0 and 4 < east < 7 and sum(p.shape.area for p in found.pieces) == pytest.approx(243.6, abs=3)  # its ends reach on a little
    v, _, _, ramp = corners(found, bank)
    slope = np.ptp(ramp[:, 1]) / np.ptp(ramp[:, 0])
    assert np.ptp(ramp[:, 1]) == pytest.approx(4.0, abs=0.3) and slope < 0.7  # flatter than the bank, for the foot lies further out
    assert not any(p.steps for p in lay([path], bank * 0.25).pieces)


def test_short_steps_become_one_flight_and_a_kerb_none():
    x = GRID.x()
    treads = np.interp(x, [0, 1, 3, 4, 6, 7], [0, 0.7, 0.8, 1.5, 1.6, 2.3])  # three banks two metres apart
    across = lambda profile: np.broadcast_to(profile[None, :], (256, 256)).astype(np.float32)
    path = way("footway", [[-60, 3], [60, 3]], surface="concrete", width="2")
    assert sum(p.steps for p in lay([path], across(treads)).pieces) == 1
    assert not any(p.steps for p in lay([path], across(np.clip(x, 0, 0.45))).pieces)


def test_a_floor_known_from_photographs_is_laid_as_they_show_it():
    school = area("amenity", "university", -100, -100, 100, 100)
    court = area("highway", "pedestrian", -8, -8, 8, 8, surface="paving_stones", **{walks.LAID: "white tiles, red rows"})
    found = walks.plan([school, court], FLAT, GRID, np.zeros(FLAT.shape, bool), np.ones(FLAT.shape, np.float32), cobbles=False).pieces[0]
    assert (found.style, found.seed, found.size) == walks.LOOKS["white tiles, red rows"]
    assert set(courts.FLOORS.values()) <= set(walks.LOOKS)


def test_paths_in_a_park_have_a_floor_of_their_own():
    park = area("leisure", "park", -100, -100, 100, 100)
    paths = [way("footway", [[-60, y], [60, y]], **tags) for y, tags in ((-300, {}), (0, {}), (30, {"surface": "asphalt"}))]
    kinds = {walks._floor(170.0 * k, 0.0, walks.PARK_FLOORS) for k in range(40)}
    assert kinds == {style for style, _ in walks.PARK_FLOORS}
    found = {round(float(p.shape.centroid.y)): p.style for p in walks.plan([park, *paths], FLAT, GRID, np.zeros(FLAT.shape, bool), np.ones(FLAT.shape, np.float32), cobbles=False).pieces}
    assert found[0] in kinds and found[30] == walks.TAR
    abroad = walks.plan([park, paths[1]], FLAT, GRID, np.zeros(FLAT.shape, bool), np.ones(FLAT.shape, np.float32)).pieces
    assert all(p.style != walks.TILED for p in abroad)


def test_a_path_leads_around_a_porch_and_ends_before_the_steps():
    grid = Grid(256, 2.0)
    ground = walks._Ground(np.zeros((256, 256), np.float32), grid, np.zeros((256, 256), bool))
    doors = np.array([[0.0, 0.0, 0.0, 1.0, 5.0, 0.32]])  # it opens to the north, two steps up
    porch = box(-2.9, 0.0, 2.9, 5.2)
    along = LineString(walks._around(np.array([[-20.0, 2.0], [20.0, 2.0]]), doors, ground))
    assert not along.intersects(porch) and along.length < 50
    assert along.coords[0] == (-20.0, 2.0) and along.coords[-1] == (20.0, 2.0)
    to_door = LineString(walks._around(np.array([[-20.0, 2.0], [0.0, 2.0], [0.0, 0.5]]), doors, ground))
    x, y = to_door.coords[-1]
    assert abs(x) < 0.1 and 4.5 < y < 5.5  # at the foot of the steps
    away = np.array([[-20.0, 12.0], [20.0, 12.0]])
    assert np.allclose(walks._around(away, doors, ground), away)
    behind = np.array([[0.5, -10.0], [0.5, 20.0]])  # through the house
    assert np.allclose(walks._around(behind, doors, ground), behind)


def test_nothing_stands_on_a_footpath():
    path, crossing = LineString([[-50, 0], [50, 0]]).buffer(1.0, cap_style="flat"), LineString([[0, -50], [0, 50]]).buffer(1.2, cap_style="flat")
    places, free = walks.aside([path, crossing], [[-20, 0.4], [-20, 1.1], [-20, 3], [0.2, 0.3], [20, 0.0]], 0.3)
    assert np.allclose(places[:3], [[-20, 1.3], [-20, 1.3], [-20, 3]], atol=0.02) and free.all()
    assert min(shape.distance(Point(p)) for shape in (path, crossing) for p in places) > 0.27
    inside, _ = walks.aside([path], [[-20, 0.4], [-20, 0.9]], -0.3)  # lamps of a road stay on the pavement, at its edge
    assert np.allclose(inside, [[-20, 0.7], [-20, 0.9]], atol=0.02)
    rows = street._matrix([-20, -10], [0.1, 9.0], [0, 0], np.array([[1.0, 0.0], [1.0, 0.0]]), (1, 1, 1))
    left = street.off_paths({"scooter": rows, "lamp": rows, "pole": rows}, [path], FLAT, np.full(FLAT.shape, 5.0), GRID)
    assert len(left["scooter"]) == 1 and len(left["lamp"]) == len(left["pole"]) == 2
    assert left["lamp"][0, 11] == pytest.approx(-0.7, abs=0.02) and np.allclose(left["pole"], rows)


def test_a_gutter_runs_along_the_walls_that_a_house_really_has():
    features = [area("amenity", "university", -200, -200, 200, 200), area("building", "university", -10, -10, 10, 10), area("highway", "pedestrian", -9.7, -9.7, 9.3, 9.3, **{ground.OWN: "campus"})]
    walls = box(-10, -10, 9, 9)  # the model is a metre narrower than the map
    laid = walks.plan(features, FLAT, GRID, DRY, TOWN, rooms=[np.asarray(walls.exterior.coords)])
    gutter = [p.shape for p in laid.pieces if p.style == walks.POURED]
    assert len(gutter) == 1 and gutter[0].distance(walls) < 0.02 and gutter[0].intersection(walls).area < 0.1
    assert gutter[0].area == pytest.approx(21 * 21 - 19 * 19, rel=0.02) and len(laid.floors) == 1


def test_bicycles_do_not_stand_on_the_road():
    road, strip = way("tertiary", [[-60, 0], [60, 0]]), area("amenity", "bicycle_parking", -10, 2.2, 10, 3.8)
    lane = LineString(road["points"]).buffer(ground.road_width(road) / 2)
    assert lane.intersects(box(-10, 2.2, 10, 3.8))
    laid = walks.plan([road, strip], FLAT, GRID, DRY, TOWN)
    floor = [p.shape for p in laid.pieces if p.style == walks.POURED]
    assert len(floor) == 1 and floor[0].intersection(lane).area < 0.2 and floor[0].centroid.y > 3 and len(laid.bikes[0]) > 20
    assert not any(lane.contains(Point(p[:2])) for p in laid.bikes[0])


def test_the_file_of_the_streets_tells_replant_where_paths_are(tmp_path):
    features = [way("tertiary", [[-150, 0], [150, 0]]), way("footway", [[-100, 20], [100, 20]]), area("amenity", "parking", 20, 40, 60, 60)]
    laid = walks.plan(features, FLAT, GRID, DRY, TOWN)
    done = package.write_streets(tmp_path, laid, features, FLAT, GRID, DRY, np.full(FLAT.shape, lc.BUILT, np.uint8), DRY, lambda line: None)
    rows = np.frombuffer(files.read(tmp_path / done["file"])[1]["paths"], "<f4").reshape(-1, 3)
    assert len(np.unique(rows[:, 2])) == len(walks.footways(laid)) == 1 and abs(rows[:, 1].mean() - 20) < 0.5


def test_steep_paths_above_the_trees_have_posts_with_a_chain():
    x, y = np.meshgrid(GRID.x(), GRID.y())
    slope = (3000 + 0.9 * y).astype(np.float32)  # falls to the south
    path = [{"kind": "highway", "type": "path", "shape": "line", "tags": {}, "points": [[-100.0, 0.0], [100.0, 0.0]]}]
    found = street.rails(path, slope, GRID, 200, 2900.0)
    assert 80 < len(found["stake"]) < 100 and len(found["chain"]) == len(found["stake"]) - 1
    assert (found["stake"][:, 11] > 0.5).all(), "they stand where one would fall, which is south"
    assert not street.rails(path, slope, GRID, 200, 3100.0) and not street.rails(path, FLAT + 3000, GRID, 200, 2900.0)


def test_no_spot_in_the_middle_of_a_road_counts_as_meadow():
    """Where a path joins a road a gap of a few centimetres may stay between them. Behind its tip the nearest spot of the edge is a corner,
    and of the two lines that meet there only one tells the right side. Weeds grew on roads and in rooms."""
    road = box(-50, -6, 50, 6).difference(shapely.union_all([Polygon([(x, 6.1), (x + 0.05, 6.1), (x + lean, 4.6)]) for x, lean in zip(range(-40, 41, 8), (1.6, -1.6, 0.9) * 4)]))
    away = walks._signed(road, 128, 1.0, 64.0)
    x, y = np.meshgrid(np.arange(128) - 64.0, 64.0 - np.arange(128))
    true = shapely.distance(road.boundary, shapely.points(x, y)) * np.where(shapely.contains_xy(road, x, y), 1, -1)
    assert np.abs(away - np.clip(true, -walks.REACH, walks.REACH)).max() < 0.3
