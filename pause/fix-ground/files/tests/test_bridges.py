import numpy as np
import pytest

from worldgen.compose import bridges
from worldgen.compose.terrain import sample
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
    features = [way((0, 0), (50, 0), tunnel="yes"), way((0, 50), (50, 50), name="x"), way((3000, 0), (3100, 0)), way((0, 90), (50, 90), kind="proposed", proposed="primary")]
    mesh, count = bridges.build(features, FLAT, GRID, replaced=lambda f: f["tags"].get("name") == "x")
    assert count == 0 and not mesh.groups


def test_no_earth_comes_through_a_low_deck():
    """A short bridge over a ditch between two level banks: the ground is as high as the deck there, and rough. At its ends nothing changes."""
    rough = (10 + 0.12 * np.sin(X * 1.7) * np.cos(Y * 2.3) + 0.25 * (np.abs(Y) > 2.5)).astype(np.float32)
    decks = bridges.plan([way((-8, 0), (8, 0), kind="service", lanes="2")], lambda x, y: sample(rough, GRID, x, y), GRID.half)
    line, z = decks[0][0].line, decks[0][1]
    half = decks[0][0].width / 2 - 0.3
    over = lambda ground: np.max([sample(ground, GRID, line[:, 0], line[:, 1] + a) for a in np.linspace(-half, half, 9)], 0) - z
    free = bridges.clear(rough, GRID, decks)
    assert over(rough)[1:-1].max() > 0.1 and over(free)[3:-3].max() < 0.0 and over(free)[1:-1].max() < 0.06
    assert np.abs(free - rough)[np.abs(X) > 9].max() == 0 and np.abs(free - rough)[np.abs(Y) > half + 3].max() == 0
    ditch = bridges.clear(VALLEY, GRID, bridges.plan([way((-120, 0), (120, 0))], lambda x, y: sample(VALLEY, GRID, x, y), GRID.half))
    assert np.abs(ditch - VALLEY)[np.abs(X) < 60].max() == 0, "far below a high deck nothing is dug"


def test_parallel_fast_tracks_share_one_level():
    """The map tags the tracks at the platforms as slow ones with another layer."""
    grid = Grid(1025, 2.0)
    ground = np.zeros((1025, 1025), np.float32)
    track = lambda y, a, b, **tags: {"kind": "railway", "type": "rail", "shape": "line", "name": "", "points": [(a, y), (b, y)], "tags": {"bridge": "viaduct", "name": "台灣高速鐵路", **tags}}
    features = [track(0, -900, 0, highspeed="yes"), track(0, 0, 900, highspeed="yes"), track(8, -900, 200, highspeed="no", layer="2"), track(8, 200, 900, layer="2")]
    decks = bridges.plan(features, lambda x, y: sample(ground, grid, x, y), 1000)
    levels = [float(z[np.abs(way.line[:, 0] - x).argmin()]) for x in (-300, 100, 400) for way, z in decks if np.abs(way.line[:, 0] - x).min() < 1]
    assert len(levels) == 6
    for a, b in zip(levels[::2], levels[1::2]):
        assert abs(a - b) < 0.05
    left, right = decks[0][1][-1], decks[1][1][0]
    assert abs(left - right) < 0.1


def test_the_way_comes_up_to_the_end_of_a_bridge():
    """Where the ground lies a little below the end of a deck, it rises to it, but not where the bridge ends at a wall. A footbridge that ends on the road beside it ends at the height of that deck."""
    dip = (10 - 0.3 * (np.hypot(X - 8, Y) < 5) - 3.0 * (np.abs(X) < 5)).astype(np.float32)
    bridge, onward = way((-8, 0), (8, 0)), way((8, 0), (40, 0), bridge="no")
    for features, rises in (([bridge], False), ([bridge, onward], True)):
        decks = bridges.plan(features, lambda x, y: np.full(np.shape(x), 10.0), GRID.half)
        done = bridges.clear(dip, GRID, decks)
        assert (sample(done, GRID, np.array([8.5, 9.0]), np.zeros(2)).min() > 9.9) == rises and done.max() <= 10.001
        assert np.array_equal(done[np.abs(X) > 18], dip[np.abs(X) > 18])
    lean = lambda x, y: 10 + 0.05 * np.asarray(y, float)
    (_, road), (_, foot) = bridges.plan([way((-20, 0), (20, 0), kind="service", lanes="2"), way((-20, 9), (20, 3), kind="footway")], lean, GRID.half)
    assert abs(foot[-1] - road[-1]) < 0.02 and abs(foot[0] - lean(-20, 9)) < 0.05
