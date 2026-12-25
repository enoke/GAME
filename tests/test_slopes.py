"""Beams over the banks behind houses that stand in a hill."""

import numpy as np
from shapely.geometry import box

from worldgen.geo import LocalFrame
from worldgen.landmarks.nthu import kit as K, slopes


def _campus(ground, *shapes):
    m = K.Campus(LocalFrame(24.7905, 120.9945), ground)
    for k, shape in enumerate(shapes):
        with m.house(f"house {k}", shape):
            K.block(m, shape, 2, 3.5, base=0.0)
    m.groups.clear()
    return m


def _bank(x, y):
    """Level around the house, and a bank of six metres to the north of it."""
    return np.clip((np.asarray(y, float) - 23.0) * 1.2, 0.0, 6.0)


def test_beams_lie_on_the_steep_bank_only():
    m = _campus(_bank, box(-15.0, 0.0, 15.0, 20.0))
    assert 20 < slopes.lay(m, []) < 60
    low, high = m.bounds()
    assert low[1] > 20.0 and high[1] < 31.0 and high[2] < 6.5


def test_no_beams_on_a_gentle_slope_nor_for_the_far_view():
    m = _campus(lambda x, y: 0.4 * np.asarray(y, float), box(-15.0, 0.0, 15.0, 20.0))
    assert slopes.lay(m, []) == 0
    m.far = True
    assert slopes.lay(m, []) == 0
