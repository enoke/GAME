import numpy as np
import pytest
from scipy import ndimage

from worldgen.compose import ground, terrain
from worldgen.geo import Grid
from worldgen.materials import INDEX
from worldgen.sources import landcover as lc

GRID = Grid(512, 2.0)
X, Y = np.meshgrid(GRID.x(), GRID.y())


def coarse(height, step=10):
    """What is left after storing the height every 20 m and enlarging it again."""
    small = height[::step, ::step]
    row, col = np.indices(height.shape) / step
    return ndimage.map_coordinates(small, [row, col], order=3, mode="nearest").astype(np.float32)


def test_combing_turns_beads_back_into_a_ridge():
    along, across = (X * 2 + Y) / 5**0.5, (Y * 2 - X) / 5**0.5
    ridge = (1000 - 1.2 * np.abs(across)).astype(np.float32)
    beads = coarse(ridge)
    combed = terrain.comb(beads, GRID, 20.0)
    crest = (np.abs(across) < 1) & (np.abs(along) < 350)
    assert np.std(combed[crest]) < 0.5 * np.std(beads[crest])
    assert np.median(combed[crest]) > np.median(beads[crest]) - 2.5


def test_combing_leaves_a_plain_slope_alone():
    plane = (X * 0.5 + Y * 0.2 + 500).astype(np.float32)
    inner = (slice(40, -40), slice(40, -40))
    assert np.abs(terrain.comb(plane, GRID, 20.0) - plane)[inner].max() < 0.01


def test_relief_is_stronger_on_bare_rock_and_weaker_with_fine_data():
    cliff = (X * 1.2 + 800).astype(np.float32)
    rough = [np.std((terrain.roughen(cliff, GRID, 20.0, bare) - cliff)[60:-60, 60:-60]) for bare in (0.0, 1.0)]
    assert rough[1] > 1.6 * rough[0] > 0
    fine = terrain.roughen(cliff, GRID, 2.0, 0.0) - cliff
    assert 0.1 < np.std(fine[60:-60, 60:-60]) < rough[0] * 1.01
    assert np.abs(ndimage.gaussian_filter(fine, 40)).max() < 2.5  # the hill stays where it was measured


def test_flat_ground_stays_flat():
    plain = np.full((GRID.size, GRID.size), 12.0, np.float32)
    assert np.ptp(terrain.roughen(plain, GRID, 2.0)) < 0.01


def test_troughs_run_downhill():
    slope = (X * 0.8 + 800).astype(np.float32)
    worn = (terrain.roughen(slope, GRID, 2.0, 1.0) - slope)[60:-60, 60:-60]
    assert np.std(np.diff(worn, axis=0)) > 1.4 * np.std(np.diff(worn, axis=1))


def test_neighbouring_squares_meet():
    whole, moved = Grid(512, 2.0), Grid(512, 2.0, (256.0, 0.0))
    shape = lambda grid: (np.sin((grid.x()[None] + grid.origin[0]) / 90) * 40 + (grid.y()[:, None] + grid.origin[1]) * 0.6 + 500).astype(np.float32)
    left, right = (terrain.roughen(shape(g), g, 20.0, 0.5) for g in (whole, moved))
    rows = slice(192, -192)
    assert np.abs(left[rows, 256:320] - right[rows, 128:192]).max() < 0.05  # the same places, 128 cells apart


@pytest.mark.parametrize("gap", [3.0, 12.0])
def test_zigzag_trail_on_a_steep_slope_can_be_walked(gap):
    slope = (Y * 1.1 + 800).astype(np.float32)  # 48 degrees
    points = [[(-1) ** k * 30.0, k * gap - 60.0] for k in range(int(120 / gap))]
    trail = {"kind": "highway", "type": "path", "shape": "line", "tags": {}, "points": points}
    result = terrain.lay_paths(slope, GRID, [trail])
    line = terrain._along(points)
    rise = np.abs(np.diff(terrain.sample(result, GRID, line[:, 0], line[:, 1])))
    assert np.degrees(np.arctan(rise.max())) < 45
    assert np.abs(result - slope)[np.abs(X) > 60].max() == 0


def test_round_pebbles_lie_low_and_broken_stones_lie_high():
    height = (1200 - 500 * np.clip(np.abs(X) / 300, 0, 1)).astype(np.float32)  # a ridge between two plains
    height[np.abs(X) < 40] = height[np.abs(X) < 40].max()
    bare = np.full(GRID.size * GRID.size, lc.BARE, np.uint8).reshape(GRID.size, GRID.size)
    light = np.broadcast_to(np.array([0.10, 0.10, 0.09, 0.11], np.float32), (*height.shape, 4))
    share = ground.weights(height, GRID, bare, light, [], 20.0)
    top, plain = np.abs(X) < 15, np.abs(X) > 480
    assert share[INDEX["scree"]][top].mean() > 0.8 and share[INDEX["gravel"]][top].mean() < 0.1
    assert share[INDEX["gravel"]][plain].mean() > 0.7


def test_a_path_across_a_ravine_is_gentle_and_has_no_walls_beside_it():
    height = (100 - 30 * np.exp(-0.5 * (X / 10) ** 2)).astype(np.float32)  # the path crosses it
    path = {"kind": "highway", "type": "path", "shape": "line", "tags": {}, "points": [[-60.0, 0.0], [60.0, 0.0]]}
    result = terrain.lay_paths(height, GRID, [path])
    rise = np.abs(np.diff(terrain.sample(result, GRID, np.arange(-60.0, 60.0), np.zeros(120))))
    assert np.degrees(np.arctan(rise.max())) < 40
    assert np.degrees(np.arctan(np.abs(np.gradient(result, 2.0, axis=0)).max())) < 60


def test_combing_keeps_the_height_of_a_summit():
    cone = coarse((3950 - 0.9 * np.hypot(X - 30, Y + 20)).astype(np.float32))
    combed = terrain.comb(cone, GRID, 20.0)
    assert abs(combed.max() - cone.max()) < 0.5


def test_a_road_on_a_slope_is_level_up_to_its_kerb_and_so_is_the_pavement():
    slope = (GRID.x()[None, :] * 0.35 + np.zeros((GRID.size, 1))).astype(np.float32)
    along = np.arange(-200.0, 201.0, 10.0)
    way = lambda kind, x: {"kind": "highway", "type": kind, "shape": "line", "points": [[x, float(y)] for y in along], "tags": {"highway": kind}}
    laid = terrain.lay_paths(slope, GRID, [way("secondary", 0.0), way("footway", 6.0), way("footway", 30.0)])
    across = terrain.sample(laid, GRID, np.array([-3.0, 0.0, 3.0, 5.0, 6.0]), np.zeros(5))
    assert np.ptp(across) < 0.15
    assert abs(terrain.sample(laid, GRID, np.array([30.0]), np.zeros(1))[0] - 30 * 0.35) < 0.3  # a path further up stays there
