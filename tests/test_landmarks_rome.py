import numpy as np
import pytest

from worldgen.geo import LocalFrame
from worldgen.landmarks import arch_of_constantine as arch
from worldgen.landmarks import temple_of_venus_and_roma as temple


def level(x, y):
    return np.full(np.shape(x), 10.0)


def test_arch_has_the_published_size_and_three_open_passages():
    frame = LocalFrame(*arch.POSITION)
    model = arch.build(frame, level, [])
    points = np.concatenate([p[0] for parts in model.groups.values() for p in parts])
    c, s = np.cos(arch.TURN), np.sin(arch.TURN)
    along = points[:, 0] * c + points[:, 1] * s
    across = -points[:, 0] * s + points[:, 1] * c
    body = (points[:, 2] > 15.2) & (points[:, 2] < 19.5)
    assert np.ptp(points[:, 2]) == pytest.approx(21, abs=0.1)
    assert np.ptp(along[body]) == pytest.approx(25.9, abs=0.8)
    assert model.triangles < 30_000
    low = points[(points[:, 2] < 12.5) & (points[:, 2] > 10.9)]
    a = low[:, 0] * c + low[:, 1] * s
    for middle, half in ((-arch.SIDE_AT, 1.6), (0, 3.2), (arch.SIDE_AT, 1.6)):
        assert not (np.abs(a - middle) < half).any()
    assert np.abs(across).max() < 7


def test_arch_replaces_only_itself():
    square = [[0, 0], [5, 0], [5, 5]]
    assert arch.replaces({"kind": "building", "type": "triumphal_arch", "tags": {}, "points": square})
    assert not arch.replaces({"kind": "building", "type": "yes", "tags": {"name": "x"}, "points": square})


def test_temple_builds_columns_where_the_map_has_them():
    frame = LocalFrame(*temple.POSITION)
    temple.site(frame, level, [])
    turn = np.linspace(0, 2 * np.pi, 12)
    column = {"kind": "building", "shape": "area", "type": "arch", "tags": {}, "points": np.c_[20 + 0.7 * np.cos(turn), 30 + 0.7 * np.sin(turn)].tolist()}
    house = {"kind": "building", "shape": "area", "type": "yes", "tags": {}, "points": [[0, 40], [15, 40], [15, 50], [0, 50], [0, 40]]}
    assert temple.replaces(column) and not temple.replaces(house)
    model = temple.build(frame, level, [column, house])
    low, high = model.bounds()
    assert low[0] > 18 and high[0] < 22 and 15 < high[2] < 26
