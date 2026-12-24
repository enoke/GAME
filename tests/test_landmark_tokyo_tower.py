"""The model of Tokyo Tower against its published and measured sizes."""

import numpy as np
import pytest

from worldgen.geo import LocalFrame
from worldgen.landmarks import tokyo_tower as tower

GROUND = 18.5


@pytest.fixture(scope="module")
def frame():
    return LocalFrame(*tower.POSITION)


@pytest.fixture(scope="module")
def near(frame):
    return tower.build(frame, lambda x, y: GROUND, [])


@pytest.fixture(scope="module")
def points(near):
    """Corners in tower axes with the paint: u, v, height above the foot, colour."""
    rows = []
    for (surface, colour, _), parts in near.groups.items():
        for v, _, _ in parts:
            uv = (v[:, :2] - tower.CENTRE) @ tower.AXES.T
            rows.append(np.c_[uv, v[:, 2] - GROUND, np.tile(colour, (len(v), 1)), np.full(len(v), surface == "painted_metal")])
    return np.concatenate(rows)


def width_at(points, height, colours=(tower.ORANGE, tower.WHITE)):
    """Outer width of the corner columns next to a height."""
    paint = np.any([np.all(np.isclose(points[:, 3:6], c, atol=2e-3), 1) for c in colours], 0)
    near = points[paint & (abs(points[:, 2] - height) < 0.75)]
    return near[:, 0].max() - near[:, 0].min()


def test_total_height(points):
    assert points[:, 2].max() == pytest.approx(333.0, abs=0.6)


def test_leg_spacing_is_88_metres_on_the_ground(near):
    v = np.concatenate([p[0] for (surface, colour, _), parts in near.groups.items() if surface == "concrete" and np.allclose(colour, tower.CONCRETE, atol=2e-3) for p in parts])
    uv = (v[:, :2] - tower.CENTRE) @ tower.AXES.T
    foot = uv[v[:, 2] < GROUND + 0.2]
    for axis in (0, 1):
        spread = foot[foot[:, axis] > 0, axis], foot[foot[:, axis] < 0, axis]
        middles = [(side.min() + side.max()) / 2 for side in spread]
        assert middles[0] - middles[1] == pytest.approx(tower.LEG_SPACING, abs=1.0)


@pytest.mark.parametrize("height, width", [(66, 33.6), (77, 30.8), (88, 28.0), (97, 25.1), (106, 22.3), (161.5, 15.3), (216.8, 8.3)])
def test_taper_follows_the_map(height, width):
    assert 2 * tower.half(height) == pytest.approx(width, rel=0.06)


def test_sides_are_concave():
    slope = np.diff(tower.PROFILE[:, 1]) / np.diff(tower.PROFILE[:, 0])
    assert (slope < 0).all() and slope[0] < 5 * slope[-1]


def test_decks(points):
    floor = points[(np.hypot(points[:, 0], points[:, 1]) > 13) & (points[:, 6] == 0)]
    for height in (tower.LOWER_FLOOR, tower.DECK_FLOOR):
        assert (abs(floor[:, 2] - height) < 0.02).any()
    assert tower.DECK_FLOOR == 125.0 and tower.TOP_FLOOR == 223.55
    around = points[abs(points[:, 2] - tower.TOP_FLOOR) < 2.5]
    assert 13 < around[:, 0].max() - around[:, 0].min() < 16


def test_seven_equal_bands_from_the_main_deck_to_the_tip():
    middles = (tower.BANDS[:-1] + tower.BANDS[1:]) / 2
    assert len(middles) == 7 and np.allclose(np.diff(tower.BANDS), np.diff(tower.BANDS)[0])
    assert [tower.colour_at(h) for h in middles] == [tower.ORANGE, tower.WHITE] * 3 + [tower.ORANGE]
    assert tower.colour_at(60) == tower.ORANGE


def test_paint_on_the_corner_columns(points):
    for low, high in zip(tower.BANDS[:-1], tower.BANDS[1:]):
        if high > 216:
            break
        column = points[(points[:, 2] > low + 1) & (points[:, 2] < high - 1) & (abs(points[:, 0]) > tower.half(points[:, 2]) - 0.6) & (abs(points[:, 1]) > tower.half(points[:, 2]) - 0.6)]
        wanted = tower.colour_at((low + high) / 2)
        other = tower.WHITE if wanted == tower.ORANGE else tower.ORANGE
        assert not np.all(np.isclose(column[:, 3:6], other, atol=2e-3), 1).any()


@pytest.mark.parametrize("turn", range(4))
def test_way_between_the_feet_is_free(near, turn):
    """From one foot to the next a passage of at least 60 m carries nothing solid below 2.2 m."""
    solid = np.concatenate([p[0].reshape(-1, 3, 3) for key, parts in near.groups.items() if key[2] for p in parts])
    uvh = tower.turned(np.concatenate([(solid[..., :2] - tower.CENTRE) @ tower.AXES.T, solid[..., 2:] - GROUND], 2), turn)
    gate = uvh[(uvh[..., 2].min(1) < 2.2) & (uvh[..., 1].max(1) > 42) & (uvh[..., 1].min(1) < 50)]
    left, right = gate[gate[..., 0].mean(1) < 0], gate[gate[..., 0].mean(1) > 0]
    assert right[..., 0].min() - left[..., 0].max() > 60


def test_stairs_have_590_steps_and_reach_the_deck(frame):
    from worldgen.mesh import Mesh
    b = tower.Builder(Mesh(), [0, 0, 0])
    assert tower._stairs(b) == 590
    slopes = [p for (_, _, solid), parts in b.mesh.groups.items() if solid for p in parts]
    top = max(p[0][:, 2].max() for p in slopes)
    assert top == pytest.approx(tower.DECK_FLOOR, abs=0.01)


def test_normals_point_outwards(frame):
    """A closed bar has a positive volume only when its triangles face outwards."""
    from worldgen.mesh import Mesh
    b = tower.Builder(Mesh(), [0, 0, 0])
    b.bar([0, 0, 0], [3, 2, 9], 0.5, 0.3, colour=tower.GREY, caps=True)
    b.flush()
    corner = next(iter(b.mesh.groups.values()))[0][0].reshape(-1, 3, 3)
    volume = np.einsum("ij,ij->i", corner[:, 0], np.cross(corner[:, 1], corner[:, 2])).sum() / 6
    assert volume == pytest.approx(0.5 * 0.3 * np.sqrt(94), rel=1e-6)


def test_triangle_budget(frame, near):
    assert near.triangles < 400_000
    assert tower.build_far(frame, lambda x, y: GROUND, []).triangles < 20_000


def test_replaces_only_the_tower():
    """The place comes from the frame of the scene, also when the tower is not in its middle."""
    frame = LocalFrame(35.6560, 139.7480)
    tower.site(frame, lambda x, y: GROUND, [])
    middle = tower._middle_of(frame)
    square = lambda at, size, **tags: {"kind": "building", "type": "yes", "shape": "area", "tags": tags, "points": [[at[0] + x * size, at[1] + y * size] for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))]}
    assert tower.replaces(square(middle, 15, height="130"))
    assert tower.replaces(square(middle + tower.AXES.T @ (42.0, 42.0), 4, height="7"))
    assert not tower.replaces(square(middle + tower.AXES.T @ (21.0, -59.0), 9))
    assert not tower.replaces(square([0, 0], 15))
    assert not tower.replaces({**square(middle, 3), "kind": "highway"})


def test_uneven_ground_reaches_every_footing(frame):
    slope = lambda x, y: 18.5 + 0.05 * np.asarray(x) - 0.04 * np.asarray(y)
    mesh = tower.build(frame, slope, [])
    v = np.concatenate([p[0] for (s, c, _), parts in mesh.groups.items() if s == "concrete" and np.allclose(c, tower.CONCRETE, atol=2e-3) for p in parts])
    for turn in range(4):
        corner = tower.turned([1, 1, 0], turn)[:2]
        mine = v[(((v[:, :2] - tower.CENTRE) @ tower.AXES.T) @ corner) > 70]
        assert (mine[:, 2].min() <= slope(mine[:, 0], mine[:, 1]).min() + 0.05)
