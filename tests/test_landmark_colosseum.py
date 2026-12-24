import numpy as np
import pytest
from shapely.geometry import Polygon

from worldgen.geo import LocalFrame
from worldgen.landmarks import colosseum


@pytest.fixture(scope="module")
def frame():
    return LocalFrame(41.8902, 12.4922)


@pytest.fixture(scope="module")
def level():
    return lambda x, y: np.full(np.shape(x), 23.0)


@pytest.fixture(scope="module")
def model(frame, level):
    return colosseum.build(frame, level, [])


@pytest.fixture(scope="module")
def oval(frame, level):
    return colosseum._oval(frame, level)


def corners(mesh):
    return np.concatenate([p[0] for parts in mesh.groups.values() for p in parts])


def upright(oval, points):
    """Positions along the long axis, the short axis and up, seen from the centre."""
    x, y = points[:, 0] - oval.x, points[:, 1] - oval.y
    c, s = np.cos(colosseum.TURN), np.sin(colosseum.TURN)
    return np.stack([x * c + y * s, -x * s + y * c, points[:, 2] - oval.z], 1)


def blocked(mesh, start, end):
    """Number of solid triangles that a straight line of sight passes through."""
    tri = np.concatenate([p[0] for (_, _, solid), parts in mesh.groups.items() if solid for p in parts]).reshape(-1, 3, 3)
    start, way = np.asarray(start, float), np.asarray(end, float) - np.asarray(start, float)
    e1, e2 = tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0]
    h = np.cross(way, e2)
    a = (e1 * h).sum(1)
    good = np.abs(a) > 1e-9
    f = np.where(good, 1 / np.where(good, a, 1), 0)
    s = start - tri[:, 0]
    u = f * (s * h).sum(1)
    q = np.cross(s, e1)
    v, t = f * (q @ way), f * (e2 * q).sum(1)
    return int((good & (u >= 0) & (v >= 0) & (u + v <= 1) & (t > 0) & (t < 1)).sum())


def test_outer_size_matches_the_published_measurements(model, oval):
    p = upright(oval, corners(model))
    assert 2 * colosseum.A == pytest.approx(188, abs=1.5) and 2 * colosseum.B == pytest.approx(156, abs=3)
    assert 527 <= oval.around <= 545
    wall = p[p[:, 2] > 12]  # above the paving and the plinths
    assert np.ptp(wall[:, 0]) == pytest.approx(188, abs=6)
    assert p[:, 2].max() == pytest.approx(48, abs=0.5)


def test_arena_and_cellar(model, oval):
    edge = oval.flat(np.arange(0, 80, 20), colosseum.ARENA)
    assert abs(edge[0, 0] - edge[2, 0]) == pytest.approx(86.5, abs=1.5)
    assert abs(edge[1, 1] - edge[3, 1]) == pytest.approx(54, abs=1.5)
    assert upright(oval, corners(model))[:, 2].min() == pytest.approx(-6.2, abs=0.2)


def test_outer_wall_stands_only_on_the_north(model, oval):
    p = upright(oval, corners(model))
    high = p[p[:, 2] > 37]
    assert high[:, 1].min() > -2
    assert p[p[:, 1] < -20][:, 2].max() == pytest.approx(36, abs=0.5)


def test_three_storeys_of_open_arches(model, oval):
    """Look level through each bay of the outer wall: 31 bays are open and the first two were walled up."""
    for height in (3.0, 15.0, 27.0):
        count = [blocked(model, oval(i, -3.0, height), oval(i, 3.0, height)) == 0 for i in range(colosseum.FIRST, colosseum.LAST + 1)]
        assert not any(count[:2]) and all(count[2:]) and len(count) == 33


def test_ground_arches_are_open_all_round(model, oval):
    b = colosseum.RING_B
    assert all(blocked(model, oval(i, b - 1, 1.5), oval(i, b + 3, 1.5)) == 0 for i in range(80))


def test_the_gates_lead_to_the_arena(model, oval):
    for axis in range(0, 80, 20):
        gate = oval.gate(axis)
        assert blocked(model, gate(0.0, -10.0, 1.7), gate(0.0, 49.0, 1.7)) == 0
        assert blocked(model, gate(1.5, -10.0, 1.7), gate(-1.5, 49.0, 1.7)) == 0


def test_budget_and_values(model, frame, level):
    far = colosseum.build_far(frame, level, [])
    assert 100_000 < model.triangles <= 400_000 and far.triangles < model.triangles
    for mesh in (model, far):
        for (surface, colour, solid), parts in mesh.groups.items():
            assert all(0 <= c <= 1 for c in colour)
            assert all(np.isfinite(a).all() for part in parts for a in part)


def test_faces_point_outwards(model, oval):
    """Seen from the square, the first thing hit is the front of a face."""
    for u in (5.4, 12.4, 20.4, 30.4, 50.4, 65.4):
        eye, goal = oval(u, -30.0, 7.4), oval(u, 20.0, 7.4)
        way = goal - eye
        nearest = (2.0, 0.0)
        for parts in model.groups.values():
            for v, n, _ in parts:
                tri, normal = v.reshape(-1, 3, 3), n.reshape(-1, 3, 3).mean(1)
                e1, e2 = tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0]
                h = np.cross(way, e2)
                a = (e1 * h).sum(1)
                good = np.abs(a) > 1e-9
                f = np.where(good, 1 / np.where(good, a, 1), 0)
                s = eye - tri[:, 0]
                w = f * (s * h).sum(1)
                q = np.cross(s, e1)
                g, t = f * (q @ way), f * (e2 * q).sum(1)
                hit = good & (w >= 0) & (g >= 0) & (w + g <= 1) & (t > 0) & (t < 1)
                if hit.any():
                    k = np.flatnonzero(hit)[t[hit].argmin()]
                    nearest = min(nearest, (float(t[k]), float(normal[k] @ way)))
        assert nearest[0] < 1 and nearest[1] < 0


def test_ground_is_levelled_and_dug(frame):
    slope = lambda x, y: 25 + np.asarray(x) * 0.03
    pad, pit = colosseum.site(frame, slope, [])
    assert 21 < pad["height"] < 26 and pit["height"] == pytest.approx(pad["height"] - 6.5)
    assert Polygon(pad["ring"]).buffer(-15).contains(Polygon(pit["ring"]))


def test_replaces_the_mapped_building_and_its_parts(frame, level):
    colosseum.site(frame, level, [])
    square = lambda x, y: [[x, y], [x + 5, y], [x + 5, y + 5], [x, y + 5]]
    part = {"kind": "building:part", "type": "yes", "tags": {}, "points": square(60, 10)}
    assert colosseum.replaces(part)
    assert not colosseum.replaces({**part, "points": square(200, 10)})
    assert not colosseum.replaces({**part, "kind": "highway"})
    assert colosseum.replaces({**part, "points": square(200, 10), "tags": {"name": "Colosseo"}})
