import numpy as np
import pytest

from worldgen.compose import buildings, terrain
from worldgen.geo import Grid
from worldgen.mesh import Mesh

GRID = Grid(1024, 2.0)
FLAT = np.full((1024, 1024), 10.0, np.float32)


def house(x, y, w=10, d=8, kind="building", **tags):
    ring = [[x, y], [x + w, y], [x + w, y + d], [x, y + d], [x, y]]
    tags = {k.replace("__", ":"): v for k, v in tags.items()}
    return {"kind": kind, "type": tags.get("building", "yes"), "shape": "area", "tags": tags, "points": ring}


def height_of(features):
    found = buildings.outlines(features, GRID.half)
    mesh = buildings.build(found, FLAT, GRID)
    low, high = mesh.bounds()
    return found, high[2] - 10


@pytest.mark.parametrize("tags, expected", [({"height": "12.5"}, 12.5), ({"height": "40 ft"}, 12.19), ({"building__levels": "4", "roof__shape": "flat"}, 13.2)])
def test_height_follows_the_map(tags, expected):
    assert height_of([house(0, 0, **tags)])[1] == pytest.approx(expected, abs=0.05)


def test_unknown_height_follows_the_neighbours():
    known = [house(i * 20, 0, height="30", building="office") for i in range(10)]
    found, _ = height_of([*known, house(50, 30, 12, 12, building="office")])
    assert 20 < found[-1].high < 40


def test_parts_replace_the_whole_and_carry_their_levels():
    whole = house(0, 0, 20, 20, height="50")
    parts = [house(0, 0, 20, 10, "building:part", height="30"), house(0, 10, 20, 10, "building:part", height="50", min_height="20")]
    found, top = height_of([whole, *parts])
    assert len(found) == 2 and top == pytest.approx(50) and found[1].low == 20


def test_replaced_and_demolished_buildings_are_left_out():
    found = buildings.outlines([house(0, 0), house(50, 0, name="Tower"), house(100, 0, building="demolished"), house(5000, 0)], GRID.half, lambda f: f["tags"].get("name") == "Tower")
    assert len(found) == 1


def test_gabled_roof_rises_to_a_ridge():
    _, top = height_of([house(0, 0, 14, 8, building="house", building__levels="1", roof__shape="gabled", roof__height="3")])
    assert top == pytest.approx(3.3 + 3, abs=0.1)


def test_nobody_starts_inside_a_building():
    x, y = np.meshgrid(GRID.x(), GRID.y())
    hill = (np.maximum(0, 60 - np.hypot(x, y)) + 5).astype(np.float32)
    first = terrain.find_spawn(hill, GRID)
    found = buildings.outlines([house(first["x"] - 20, first["y"] - 20, 40, 40)], GRID.half)
    second = terrain.find_spawn(hill, GRID, blocked=buildings.mask(found, GRID))
    assert np.hypot(first["x"] - second["x"], first["y"] - second["y"]) > 15


def test_level_site_and_backdrop():
    slope = (np.tile(GRID.x(), (1024, 1)) * 0.2).astype(np.float32)
    done = terrain.level_sites(slope, GRID, [{"ring": [[-50, -50], [50, -50], [50, 50], [-50, 50]], "height": 3.0, "fade": 30}])
    assert np.allclose(terrain.sample(done, GRID, np.array([-40, 0, 40]), np.array([0, 0, 0])), 3.0) and np.array_equal(done[:300], slope[:300])
    far_grid = Grid(65, 60.0)
    far = np.full((65, 65), 40.0, np.float32)
    tucked = terrain.tuck_under(far, far_grid, FLAT, GRID)
    assert tucked[32, 32] == 10 and tucked[0, 0] == 40


def test_an_even_place_falls_gently_and_the_road_beside_it_stays():
    x, y = np.meshgrid(GRID.x(), GRID.y())
    rough = (x * 0.25 + 0.8 * np.sin(x / 5) * np.cos(y / 6)).astype(np.float32)
    ring, road = [[-20, -20], [20, -20], [20, 20], [-20, 20]], [[-40, 23], [40, 23], [40, 28], [-40, 28]]
    inside, lane = (np.abs(x) < 18) & (np.abs(y) < 18), (np.abs(x) < 36) & (y > 23) & (y < 28)
    done = terrain.level_sites(rough, GRID, [{"ring": ring, "even": 0.25, "fade": 6.0, "keep": [road]}])
    fall = np.linalg.lstsq(np.column_stack([x[inside], y[inside], np.ones(inside.sum())]), done[inside], rcond=None)
    assert np.hypot(*fall[0][:2]) == pytest.approx(0.05 + 0.25 * 0.20, abs=0.02) and fall[1].item() < 1e-3
    assert np.array_equal(done[lane], rough[lane])
    cut = {"ring": ring, "height": -8.0, "fade": 9.0, "only": "cut"}
    free, held = (terrain.level_sites(rough, GRID, [cut | more]) for more in ({}, {"keep": [road]}))
    assert np.abs(free - rough)[lane].max() > 1 and np.array_equal(held[lane], rough[lane]) and held[inside].max() <= -7.9


def test_houses_and_tree_tops_are_taken_off_but_the_hill_stays():
    from worldgen.compose.bare_earth import bare_ground

    x, y = np.meshgrid(GRID.x(), GRID.y())
    hill = (40 * np.exp(-(x ** 2 + y ** 2) / (2 * 350 ** 2)) + 100).astype(np.float32)
    houses = ((x % 60 < 30) & (y % 60 < 34) & (np.abs(x) < 500) & (np.abs(y) < 500)).astype(np.float32) * 14
    cover = np.where((np.abs(x) < 500) & (np.abs(y) < 500), 50, 30).astype(np.uint8)
    done = bare_ground(hill + houses, GRID, cover)
    town = cover == 50
    assert np.abs(np.mean((done - hill)[town])) < 2.5 and np.mean((hill + houses - hill)[town]) > 3.5
    assert np.abs(done - hill)[np.hypot(x, y) > 850].max() < 0.5


def test_backdrop_meets_the_terrain_at_its_border():
    far_grid = Grid(129, 60.0)
    far = np.full((129, 129), 22.0, np.float32)
    fixed = np.zeros(far.shape, bool)
    fixed[64, 100] = True
    done = terrain.settle(far, far_grid, FLAT, GRID, fixed)
    border = int(64 + GRID.half / 60)
    assert done[64, border] == pytest.approx(10, abs=0.8) and done[64, 128] == pytest.approx(22, abs=0.5) and done[64, 100] == 22


def test_temple_has_wooden_walls_and_no_office_windows():
    ring = [[0, 0], [30, 0], [30, 20], [0, 20], [0, 0]]
    item = {"kind": "building", "type": "temple", "shape": "area", "points": ring, "tags": {"building": "temple", "religion": "buddhist", "height": "15"}}
    found = buildings.outlines([item], 1000)
    mesh = buildings.build(found, np.zeros((GRID.size, GRID.size), np.float32), GRID)
    surfaces = {key[0] for key in mesh.groups}
    assert "wood" in surfaces and not surfaces & {"facade", "office"}
    low, high = mesh.bounds()
    assert high[2] == pytest.approx(15, abs=0.1) and low[0] < -0.5  # the roof reaches beyond the wall


def test_ruin_is_a_hollow_low_wall():
    mesh = buildings.build(buildings.outlines([house(0, 0, 20, 12, building="yes", ruins="yes")], GRID.half), FLAT, GRID)
    assert {key[0] for key in mesh.groups} == {"stone_blocks"}
    points = np.concatenate([part[0] for parts in mesh.groups.values() for part in parts])
    assert points[:, 2].max() < 13.1
    assert (np.abs(points[:, 0] - 0.7) < 0.01).any()  # an inner face


def test_building_reaches_up_to_the_dome_it_carries():
    features = [house(0, 0, 40, 40, building="church"), house(10, 10, 10, 10, kind="building:part", building__part="yes", min_height="30", height="38", roof__shape="dome")]
    found = buildings.outlines(features, GRID.half)
    buildings.guess_heights(found)
    assert max(o.high for o in found if o.low == 0) >= 30


def test_floating_part_reaches_down_to_the_roof_below_it():
    features = [house(0, 0, 40, 40, "building:part", building__part="yes", height="12"), house(10, 10, 8, 8, "building:part", building__part="yes", min_height="20", height="24"),
                house(100, 0, 8, 8, "building:part", building__part="yes", min_height="15", height="18")]
    found = buildings.outlines(features, GRID.half)
    buildings.guess_heights(found)
    buildings.rest_on_something(found)
    assert [o.low for o in found] == [0, 12, 0]


def test_start_point_keeps_out_of_models_and_closed_yards():
    mesh = Mesh()
    ring = lambda a: [(-a, -a), (a, -a), (a, a), (-a, a), (-a, -a)]
    mesh.prism(ring(30), 9.0, 18.0, "stone", holes=[ring(28)])  # a walled yard
    mesh.box((200, 0, 14.0), (20, 20, 3), "stone")  # a roof overhead is no obstacle
    stands = buildings.obstacles(mesh, FLAT, GRID, margin=1)
    at = lambda mask, x, y: bool(mask[tuple(int(round(float(v))) for v in GRID.index(x, y))])
    assert at(stands, 29, 0) and not at(stands, 0, 0) and not at(stands, 200, 0)
    blocked = terrain.enclosed(stands, FLAT, GRID)
    assert at(blocked, 0, 0) and not at(blocked, 100, 0)
    spawn = terrain.view_spawn(FLAT, GRID, (0, 5), (300, 5), blocked)
    assert max(abs(spawn["x"]), abs(spawn["y"])) > 30 and np.hypot(spawn["x"], spawn["y"]) < 45
