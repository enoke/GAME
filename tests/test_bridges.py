import numpy as np
import pytest

from worldgen.compose import bridges
from worldgen.geo import Grid

GRID = Grid(1024, 2.0)
X, Y = np.meshgrid(GRID.x(), GRID.y())
VALLEY = (30 - 22 * np.exp(-0.5 * (X / 40) ** 2)).astype(np.float32)
FLAT = np.full((1024, 1024), 10.0, np.float32)


def way(*points, kind="primary", **tags):
    return {"kind": "highway", "type": kind, "shape": "line", "points": [list(map(float, p)) for p in points], "tags": {"bridge": "yes", **tags}}


def deck(features, height, **options):
    mesh, count = bridges.build(features, height, GRID, **options)
    tops = np.concatenate([p[0] for key, parts in mesh.groups.items() if key[0] in ("asphalt", "cobble") for p in parts])
    normals = np.concatenate([p[1] for key, parts in mesh.groups.items() if key[0] in ("asphalt", "cobble") for p in parts])
    assert (normals[:, 2] > 0.7).all()  # the road looks up
    return tops, count


def test_bridge_spans_a_valley_level_and_meets_both_banks():
    tops, count = deck([way((-120, 0), (120, 0))], VALLEY)
    assert count == 1
    assert tops[:, 2].min() > 28 and tops[:, 2].max() < 36
    ends = tops[np.abs(tops[:, 0]) > 119]
    assert np.abs(ends[:, 2] - VALLEY[512, 512 - 60]).max() < 0.4


def test_two_ways_of_one_bridge_join_without_a_step():
    tops, _ = deck([way((-120, 0), (10, 0)), way((10, 0), (120, 0))], VALLEY)
    joint = tops[np.abs(tops[:, 0] - 10) < 0.3]
    assert np.ptp(joint[:, 2]) < 0.1 and joint[:, 2].min() > 26


def test_long_raised_road_climbs_gently_and_clears_the_street():
    tops, _ = deck([way((-400, 0), (400, 0), kind="motorway", layer="2")], FLAT)
    middle = tops[np.abs(tops[:, 0]) < 200]
    assert middle[:, 2].min() > 19
    order = np.argsort(tops[:, 0])
    assert tops[order[0], 2] == pytest.approx(10.06, abs=0.1)


def test_deck_stays_above_the_water():
    tops, _ = deck([way((-60, 0), (60, 0))], VALLEY, water=lambda x, y: np.where(np.abs(x) < 50, 29.5, -np.inf))
    assert tops[np.abs(tops[:, 0]) < 20][:, 2].min() > 30.5


def test_tunnels_ruled_out_ways_and_the_outside_are_left_out():
    features = [way((0, 0), (50, 0), tunnel="yes"), way((0, 50), (50, 50), name="x"), way((3000, 0), (3100, 0))]
    mesh, count = bridges.build(features, FLAT, GRID, replaced=lambda f: f["tags"].get("name") == "x")
    assert count == 0 and not mesh.groups
