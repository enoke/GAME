"""Running water: levels that only fall, waterfalls that are walls again, and water that never hangs in the air."""

import numpy as np
import pytest

from worldgen.compose import falls, planting, water
from worldgen.compose.terrain import sample
from worldgen.geo import Grid
from worldgen.materials import INDEX, MATERIALS
from worldgen.sources import landcover as lc

GRID = Grid(256, 2.0)
DROP = 40.0


def valley(blur=9.0):
    """A river that runs south along x = 0 through a gorge and falls over a ledge at y = 0, as rounded off as survey data has it."""
    x, y = np.meshgrid(GRID.x(), GRID.y())
    step = 1 / (1 + np.exp(-y / blur))
    return (20 + 0.01 * y + DROP * step + 0.4 * np.maximum(np.abs(x) - 10, 0)).astype(np.float32)


def features(height="40"):
    line = [[0.0, float(v)] for v in np.arange(250, -251, -10)]
    bank = [[-9, 250], [9, 250], [9, -250], [-9, -250], [-9, 250]]
    return [{"kind": "waterway", "type": "river", "shape": "line", "tags": {}, "points": line},
            {"kind": "natural", "type": "water", "shape": "area", "tags": {"water": "river"}, "points": bank},
            {"kind": "waterway", "type": "waterfall", "shape": "point", "tags": {"name": "Test", "height": height}, "points": [[3.0, 2.0]]}]


@pytest.fixture(scope="module")
def cut():
    ground = valley()
    plan = water.plan(features(), lambda x, y: sample(ground, GRID, x, y), fall=True)
    local = water.Local(plan, GRID)
    height, level, wet = water.apply(local, ground, GRID, None, cut=False)
    return local, height, level, wet


def test_level_never_rises_and_ignores_spurs():
    ground = np.linspace(100, 40, 400)
    ground[150:160] += 60  # the map draws the river over a ridge
    ground[250] -= 50  # a pit in the data
    level = water.falling(ground)
    assert (np.diff(level) <= 1e-9).all()
    away = np.abs(level - np.linspace(100, 40, 400))
    assert away.max() < 3.5  # the ridge and as much of the river below it share one level


def test_course_over_a_ridge_is_left_out():
    x, y = np.meshgrid(GRID.x(), GRID.y())
    ground = (30 + 0.02 * y + 70 * np.exp(-((y / 25) ** 2))).astype(np.float32)
    plan = water.plan(features()[:1], lambda a, b: sample(ground, GRID, a, b))
    after, _, wet = water.apply(water.Local(plan, GRID), ground, GRID)
    assert plan["courses"][0]["lost"].any() and not plan["courses"][0]["lost"].all()
    assert not wet[np.abs(GRID.y()) < 6].any()
    assert (ground - after).max() < 25


def test_waterfall_is_found_with_its_height(cut):
    fall = cut[0].falls[0]
    assert fall["top"] - fall["foot"] == pytest.approx(DROP, abs=4)
    assert np.hypot(fall["x"], fall["y"]) < 12
    assert fall["ahead"][1] < -0.95


def test_slope_becomes_a_wall(cut):
    before, after = valley(), cut[1]
    steep = lambda h: np.abs(np.diff(h[:, 128])).max() / GRID.spacing
    assert steep(before) < 1.5 < 4 < steep(after)
    assert np.abs(before - after)[np.hypot(*np.meshgrid(GRID.x(), GRID.y())) > 120].max() < 3


def test_water_lies_flat_above_and_below(cut):
    _, height, level, wet = cut
    column = wet[:, 128]
    assert column.mean() > 0.9
    top = level[:, 128][column]
    assert ((top > 50) | (top < 26)).all()
    assert (height[wet] < level[wet]).mean() > 0.98


def test_no_water_hangs_in_the_air(cut):
    local, height, level, wet = cut
    everything = (slice(0, GRID.size),) * 2
    sheet = water.surface(local, level, wet, None, GRID, everything, height)
    v, f = sheet["vertex"], sheet["index"].reshape(-1, 3)
    middle = v[f].mean(1)
    ground = sample(height, GRID, middle[:, 0], -middle[:, 2])
    high = middle[:, 1] > 45
    assert high.any() and (~high).any()
    assert (middle[high, 1] - ground[high]).max() < 4
    assert falls.beyond(local.falls[0], middle[high, 0], -middle[high, 2]).max() < 0
    assert np.ptp(v[f][:, :, 1], axis=1).max() < 3


def test_curtain_falls_in_front_of_the_wall(cut):
    local, height, _, _ = cut
    sheet, notes = falls.sheets(local.falls, lambda x, y: sample(height, GRID, x, y), None)
    assert len(notes) == 1 and notes[0]["drop"] == pytest.approx(DROP, abs=5)
    v = sheet["vertex"]
    falling = (sheet["look"][:, 1] > 0.05) & (sheet["look"][:, 1] < 0.95)
    assert (v[falling, 1] > sample(height, GRID, v[falling, 0], -v[falling, 2])).mean() > 0.97
    assert (np.diff(np.unique(np.round(sheet["place"][:, 1], 3))) > 0).all()
    assert sheet["index"].max() < len(v)


def grassland(cover):
    share = np.zeros((len(MATERIALS), GRID.size, GRID.size), np.float32)
    share[INDEX["grass"]] = 1
    light = np.zeros((GRID.size, GRID.size, 4), np.float32)
    light[..., :3], light[..., 3] = 0.04, 0.60  # lush green
    ground = np.full((GRID.size, GRID.size), 30, np.float32)
    return planting.scatter(ground, GRID, share, cover, light, [], np.zeros(ground.shape, bool), 47.0)


def test_single_trees_only_stand_where_woods_are_near():
    bare = np.full((GRID.size, GRID.size), lc.GRASS)
    wooded = bare.copy()
    wooded[:, :60] = lc.TREE
    assert len(grassland(bare)["x"]) < 5
    assert len(grassland(wooded)["x"]) > 40


def test_a_reservoir_younger_than_the_survey_is_filled_to_its_shore():
    lake = lambda **tags: {"kind": "natural", "type": "water", "shape": "area", "tags": {"water": "reservoir", **tags}, "points": [[-150, -150], [150, -150], [150, 150], [-150, 150], [-150, -150]]}
    basin = lambda x, y: 100 + 0.2 * np.maximum(np.abs(x), np.abs(y))  # 130 m along the shore
    level = lambda ground, **tags: water.plan([lake(**tags)], ground)["still"][0]["level"]
    assert level(basin) == pytest.approx(130, abs=1)
    assert level(basin, **{water.LEVEL: "128.5"}) == 128.5
    assert level(lambda x, y: np.where(np.maximum(np.abs(x), np.abs(y)) < 145, 125.0, 131.0)) == pytest.approx(125, abs=0.5)  # the survey saw the water


def test_a_landmark_can_tell_where_the_ledge_is():
    ground = valley()
    told = features(height="40")
    told[2]["points"], told[2]["tags"][falls.EXACT] = [[0.0, -16.0]], "58"
    plan = water.plan(told, lambda x, y: sample(ground, GRID, x, y), fall=True)
    after, level, wet = water.apply(water.Local(plan, GRID), ground, GRID, None, cut=False)
    fall = plan["falls"][0]
    assert fall["y"] == pytest.approx(-16, abs=1) and (fall["top"], fall["foot"]) == (58, 18)
    middle = after[:, 128]
    row = lambda y: int(round(float(GRID.index(np.array([0.0]), np.array([y]))[0][0])))
    assert middle[row(-12)] > fall["top"] - 4 and middle[row(-24)] < fall["foot"] + 2


def test_spray_before_a_waterfall_is_no_hill():
    """As at Skógafoss: rapids above the ledge, and a cone of spray over the pool and the gravel beside it."""
    x, y = np.meshgrid(GRID.x(), GRID.y())
    ground = np.where(y > 0, 60 + 0.05 * y, 20 + 0.01 * y) + 0.4 * np.maximum(np.abs(x) - 40, 0)
    ground = np.maximum(ground, 48 + 0.36 * np.minimum(y, 0) - 0.1 * np.abs(x)).astype(np.float32)
    gravel = {"kind": "natural", "type": "shingle", "shape": "area", "tags": {}, "points": [[9, -10], [30, -10], [30, -120], [9, -120], [9, -10]]}
    plan = water.plan([*features(), gravel], lambda x, y: sample(ground, GRID, x, y), fall=True)
    fall = plan["falls"][0]
    assert fall["top"] == pytest.approx(60, abs=1.5) and fall["foot"] == pytest.approx(18, abs=2.5)
    local = water.Local(plan, GRID)
    height, level, _ = water.apply(local, ground, GRID, cut=False)
    pool, bank = (np.abs(x) < 6) & (y < -20) & (y > -90), (x > 14) & (x < 28) & (y < -20) & (y > -90)
    assert np.ptp(level[pool]) < 2.5
    assert height[bank].max() < level[pool].max() + 1.5 and ground[bank].max() > 38


def test_no_needle_is_left_at_a_waterfall():
    grid = Grid(101, 2.0)
    height = np.where(grid.x()[None, :] > 40, 50.0, 0.0).repeat(101, 0).astype(np.float32)
    height[50, 68] = 50.0  # one cell before the wall
    fall = {"x": 0.0, "y": 0.0, "width": 10.0, "radius": 80.0, "lip": [0.0, 0.0]}
    done = falls.blunt(height, grid, [fall])
    assert done[50, 68] < 2 and (done[:, 72:] == height[:, 72:]).all()
