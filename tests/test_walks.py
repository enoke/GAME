"""Footpaths, stairs, parking places and sports grounds: what is laid, how it lies on the ground, and the map of the edges."""

import numpy as np
import pytest
from shapely.geometry import Point

from worldgen.compose import ground, roads, street, terrain, walks
from worldgen.geo import Grid
from worldgen.sources import landcover as lc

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
    top = np.abs(place[:, 0]) <= 1.0001
    above = v[:, 2] - terrain.sample(HILL, GRID, v[:, 0], v[:, 1])
    assert (above[top] > 0.03).all() and above[top].max() < 0.15 and above[~top].max() < -0.05


def test_paths_end_at_roads_and_houses_and_leave_out_water():
    wet = DRY.copy()
    wet[:, 180:190] = True
    items = [way("footway", [[-100, 0], [200, 0]], surface="concrete"), way("tertiary", [[-50, -100], [-50, 100]]), area("building", "yes", 0, -10, 20, 10)]
    shapes = [p.shape for p in lay(items, wet=wet).pieces]
    assert len(shapes) == 4  # before the road, up to the house, to the water and beyond it
    for x in (-50, 10, 110):
        assert not any(s.intersects(walks.box(x - 1, -1, x + 1, 1)) for s in shapes)


def test_trails_far_from_houses_stay_earth():
    items = [way("path", [[-100, 0], [100, 0]]), way("footway", [[-100, 20], [100, 20]], surface="gravel"), way("track", [[-100, 40], [100, 40]])]
    found = lay(items, lived=FLAT)
    assert not found.pieces and not found.done
    assert lay(items[:1]).pieces


def test_stairs_have_real_steps_and_a_slope_to_walk_on():
    height = np.clip(GRID.x()[None, :] * 0.4, 0, 6).repeat(256, 0).astype(np.float32)
    v, _, look, ramp = corners(lay([way("steps", [[0, 0], [15, 0]], surface="concrete")], height), height)
    levels = np.unique(np.round(v[look[:, 1] > 0][:, 2], 2))  # the low walls beside them have no width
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
    assert found.pieces[0].style == walks.GRANITE and not laid.contains(Point(0, 20)) and laid.contains(Point(0, -20)) and laid.contains(Point(38, 38))
    assert 300 < 6400 - laid.area < 1300
