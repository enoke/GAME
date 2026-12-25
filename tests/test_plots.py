"""Parking lots and courts on ground that is neither level nor smooth."""

import numpy as np

from worldgen.compose import plots
from worldgen.compose.terrain import keep_edge, sample
from worldgen.geo import Grid

GRID = Grid(128, 2.0)


def area(type_, ring, **tags):
    return {"kind": "leisure" if type_ == "pitch" else "amenity", "type": type_, "shape": "area", "points": [*ring, ring[0]], "holes": [], "tags": tags}


def box(x0, y0, x1, y1):
    return [[x0, y0], [x1, y0], [x1, y1], [x0, y1]]


def land(slope=0.05):
    """A slope with humps, and a bank of 3 m that reaches into the east of the places."""
    x, y = np.meshgrid(GRID.x(), GRID.y())
    return (50 + slope * x + 0.5 * np.sin(x / 4.0) * np.sin(y / 5.0) + 3.0 / (1 + np.exp(-(x - 38.0)))).astype(np.float32)


def spread(height, x0, y0, x1, y1):
    x, y = (v.ravel() for v in np.meshgrid(np.arange(x0 + 2, x1 - 1, 1.0), np.arange(y0 + 2, y1 - 1, 1.0)))
    z = sample(height, GRID, x, y)
    frame = np.column_stack([np.ones(len(x)), x, y])
    plane = np.linalg.lstsq(frame, z, rcond=None)[0]
    return np.abs(z - frame @ plane).max(), np.hypot(*plane[1:]), np.median(z)


def test_courts_are_level_and_lots_fall_with_the_land():
    height = land()
    court, lot = (0.0, 10.0, 40.0, 40.0), (0.0, -40.0, 40.0, -10.0)
    result = plots.level(height, GRID, [area("pitch", box(*court)), area("parking", box(*lot)), area("parking", box(-60, -60, -30, -30), parking="underground")])
    off, fall, middle = spread(result, *court)
    assert off < 0.05 and fall < 0.011 and abs(middle - 51.0) < 0.5  # the bank does not lift it
    off, fall, _ = spread(result, *lot)
    assert off < 0.05 and 0.03 < fall < 0.061
    assert np.array_equal(result[:, :20], height[:, :20])  # what lies under the ground changes nothing above
    steep = np.hypot(*np.gradient(result, GRID.spacing))
    assert steep.max() < 1.6  # the bank beside them is no wall


def test_a_lot_meets_the_road_at_its_edge():
    height = land()
    road = {"kind": "highway", "type": "residential", "shape": "line", "points": [[-60.0, -2.0], [60.0, -2.0]], "holes": [], "tags": {"width": "7"}}
    result = plots.level(height, GRID, [road, area("parking", box(0.0, -40.0, 30.0, -5.0))])
    x = np.arange(4.0, 27.0, 1.0)
    for y in (-2.0, 0.0):
        assert np.allclose(sample(result, GRID, x, np.full(len(x), y)), sample(height, GRID, x, np.full(len(x), y)), atol=0.02)
    step = np.abs(sample(result, GRID, x, np.full(len(x), -7.0)) - sample(result, GRID, x, np.full(len(x), -5.0)))
    assert step.max() < 0.25


def test_courts_side_by_side_share_a_plane():
    result = plots.level(land(0.02), GRID, [area("pitch", box(-30, 0, -14, 30)), area("pitch", box(-11, 0, 5, 30))])
    off, fall, _ = spread(result, -30, 0, -14, 30)
    left, right = (sample(result, GRID, np.array([x]), np.array([15.0]))[0] for x in (-16.0, -9.0))
    assert off < 0.05 and abs(left - right) < 0.1


def test_a_lot_at_the_border_leaves_the_seam_closed():
    height = land()
    result = plots.level(height, GRID, [area("parking", box(-128, -40, -80, 20))])
    assert np.abs(result[:, 0] - height[:, 0]).max() > 0.1  # by itself it would open it
    kept = keep_edge(height, result, GRID, 20.0)
    for line in (np.s_[0], np.s_[-1], np.s_[:, 0], np.s_[:, -1]):
        assert np.array_equal(kept[line], height[line])
    assert np.allclose(kept[20:-20, 20:-20], result[20:-20, 20:-20])
