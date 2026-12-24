import numpy as np
import pytest

from worldgen.compose import buildings, terrain
from worldgen.geo import Grid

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
    parts = [house(0, 0, 20, 10, "building:part", height="10"), house(0, 10, 20, 10, "building:part", height="50", min_height="20")]
    found, top = height_of([whole, *parts])
    assert len(found) == 2 and top == pytest.approx(50) and found[1].low == 20


def test_replaced_and_ruined_buildings_are_left_out():
    found = buildings.outlines([house(0, 0), house(50, 0, name="Tower"), house(100, 0, building="ruins"), house(5000, 0)], GRID.half, lambda f: f["tags"].get("name") == "Tower")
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
