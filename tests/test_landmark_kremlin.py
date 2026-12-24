"""The model of the Moscow Kremlin against published sizes and the map."""

import numpy as np
import pytest
from shapely.geometry import Point, Polygon

from worldgen.geo import LocalFrame
from worldgen.landmarks import kremlin
from worldgen.landmarks.kremlin import cathedrals, shapes, towers, wall

GROUND = 140.0


def level(x, y):
    return np.full(np.shape(x), GROUND)


@pytest.fixture(scope="module")
def frame():
    return LocalFrame(*kremlin.POSITION)


@pytest.fixture(scope="module")
def whole(frame):
    kremlin.site(frame, level, [])
    return kremlin.build(frame, level, [])


@pytest.fixture(scope="module")
def solid(whole):
    """Triangles that stop the player."""
    return np.concatenate([v for (_, _, solid), parts in whole.groups.items() if solid for v, _, _ in parts]).reshape(-1, 3, 3)


def corners(mesh, surfaces=None):
    return np.concatenate([v for (surface, _, _), parts in mesh.groups.items() if surfaces is None or surface in surfaces for v, _, _ in parts])


def hits(triangles, a, b) -> int:
    """How many triangles the straight line from a to b crosses."""
    a, d = np.asarray(a, float), np.asarray(b, float) - a
    e, f = triangles[:, 1] - triangles[:, 0], triangles[:, 2] - triangles[:, 0]
    p = np.cross(d, f)
    det = (e * p).sum(1)
    ok = abs(det) > 1e-9
    inverse = np.where(ok, 1 / np.where(ok, det, 1), 0)
    s = a - triangles[:, 0]
    u = (s * p).sum(1) * inverse
    q = np.cross(s, e)
    v = (q @ d) * inverse
    t = (f * q).sum(1) * inverse
    return int((ok & (u >= 0) & (v >= 0) & (u + v <= 1) & (t >= 0) & (t <= 1)).sum())


def test_wall_is_2235_metres_long():
    chains = wall.chains(kremlin.plan())
    ends = np.array([[c["line"][0], c["line"][-1]] for c in chains])
    # The gaps are the towers: from each end to the nearest end of another piece.
    gaps = 0.0
    for i in range(len(chains)):
        for k in (0, 1):
            others = np.delete(ends, i, 0).reshape(-1, 2)
            gaps += np.linalg.norm(others - ends[i, k], axis=1).min() / 2
    pieces = sum(np.linalg.norm(np.diff(c["line"], axis=0), axis=1).sum() for c in chains)
    assert len(chains) == 18  # nineteen towers stand on it, one of them on top of the wall
    assert pieces + gaps == pytest.approx(2235, rel=0.03)


def test_wall_height_and_merlons():
    mesh = shapes.Model()
    result = wall.build(mesh, kremlin.plan(), level)
    assert all(5 <= height <= 19 for height in wall.SECTIONS.values())
    assert result["merlons"] == pytest.approx(1045, rel=0.1)
    assert mesh.bounds()[1][2] == pytest.approx(GROUND + max(wall.SECTIONS.values()) + wall.MERLON["h"], abs=0.2)


def test_merlon_has_two_horns():
    w, h = 1.45, 2.3
    shape = shapes.swallowtail(w, h)
    assert shape.contains(Point(0.33 * w, 0.95 * h)) and shape.contains(Point(-0.33 * w, 0.95 * h))
    assert not shape.contains(Point(0, 0.8 * h))


def test_there_are_twenty_towers_with_published_heights():
    rings = kremlin.plan()["towers"]
    assert set(rings) == set(towers.HEIGHTS) and len(rings) == 20
    for name, ring in rings.items():
        mesh = shapes.Model()
        ring = np.asarray(ring)
        towers.build(mesh, name, ring, 0.0, -1.0, 12.0)
        low, high = mesh.bounds()
        top = high[2] - (12.0 - 2.3 if name == "tsarskaya" else 0.0)
        assert top == pytest.approx(towers.HEIGHTS[name], abs=0.2), name
        stars = [parts for (surface, colour, _), parts in mesh.groups.items() if surface == "lamp"]
        assert bool(stars) == (name in towers.STARS), name
        # The foot stays on the mapped outline. White booths stand in front of the Saviour gate,
        # and two outlines on the map have a slant or a notch where the model is square.
        foot = corners(mesh)
        foot = foot[foot[:, 2] < 4]
        beyond = max(Polygon(ring).distance(Point(p[:2])) for p in foot[::5])
        assert beyond < {"spasskaya": 2.8, "borovitskaya": 3.6, "srednyaya_arsenalnaya": 2.4}.get(name, 1.0), name


def test_clock_dial_is_six_metres_wide():
    mesh = shapes.Model()
    towers.clock(mesh, (0, 0), (10, 0), 5, 10)
    dial = corners(mesh, {"painted_metal"})
    assert np.ptp(dial[:, 0]) == pytest.approx(6.12, abs=0.05)


def test_gates_can_be_walked_through(frame, solid):
    routes = {name: kremlin._way(name)[:2] for name in kremlin.GATES}
    bridge = np.asarray(kremlin.BRIDGE.exterior.coords)
    routes["bridge and Kutafya"] = ((bridge[0] + bridge[3]) / 2 + np.array([-22, 5.7]), (bridge[1] + bridge[2]) / 2)
    for name, (outer, inner) in routes.items():
        along = (np.asarray(inner) - outer) / np.linalg.norm(np.asarray(inner) - outer)
        side = np.array([-along[1], along[0]])
        for shift in (-0.8, 0, 0.8):
            for height in (0.5, 1.7):
                a, b = np.asarray(outer) + side * shift, np.asarray(inner) + side * shift
                assert hits(solid, (*a, GROUND + height), (*b, GROUND + height)) == 0, (name, shift, height)


def test_towers_and_wall_stop_the_player(solid):
    c = Polygon(kremlin.plan()["towers"]["senatskaya"]).centroid
    assert hits(solid, (c.x + 30, c.y + 30, GROUND + 1.5), (c.x - 30, c.y - 30, GROUND + 1.5)) >= 2


def test_triangle_budget_and_extent(whole):
    assert 200_000 < whole.triangles <= 500_000
    low, high = whole.bounds()
    assert high[2] == pytest.approx(GROUND + 81, abs=1.5)  # Ivan the Great is the highest
    assert low[0] > -330 and high[0] < 400 and low[1] > -450 and high[1] < 470


def test_outer_walls_face_outwards():
    mesh = shapes.Model()
    ring = np.asarray(kremlin.plan()["towers"]["senatskaya"])
    towers.build(mesh, "senatskaya", ring, 0.0, -1.0)
    middle = ring.mean(0)
    for (surface, colour, _), parts in mesh.groups.items():
        if surface == "brick" and colour == tuple(round(c, 3) for c in shapes.BRICK):
            v, n = (np.concatenate([p[i] for p in parts]) for i in (0, 1))
            shaft = (v[:, 2] > 1) & (v[:, 2] < 12) & (abs(n[:, 2]) < 0.2)
            assert (((v[shaft, :2] - middle) * n[shaft, :2]).sum(1) > 0).all()


def test_cathedral_domes():
    big = [d for d in cathedrals.DOMES.values() if d[2] > 4]
    assert len(cathedrals.DOMES) + 1 == 10 and len(big) == 4  # eight churches around the tall one, and the chapel of Saint Basil
    assert len({(d[5], d[6]) for d in cathedrals.DOMES.values()}) >= 7
    mesh = shapes.Model()
    cathedrals.saint_basil(mesh, 0.0)
    assert mesh.bounds()[1][2] == pytest.approx(65, abs=1.0)
    mesh = shapes.Model()
    house, _ = kremlin.plan()["shapes"][1359281]
    cathedrals.ivan(mesh, house["ring"], 0.0, -1.0)
    assert mesh.bounds()[1][2] == pytest.approx(81, abs=0.8)


def test_replaces_only_its_own_buildings(frame):
    kremlin.site(frame, level, [])
    square = lambda x, y: {"kind": "building", "shape": "area", "type": "yes", "tags": {}, "points": [[x, y], [x + 8, y], [x + 8, y + 8], [x, y + 8]]}
    assert kremlin.replaces(square(351, 52)) and kremlin.replaces(square(-100, -230)) and kremlin.replaces(square(250, 300))
    assert not kremlin.replaces(square(700, 0)) and not kremlin.replaces(square(-420, 100))
    assert not kremlin.replaces({**square(0, 0), "kind": "path"})


def test_ground_is_level_under_the_gates(frame):
    sites = kremlin.site(frame, lambda x, y: GROUND + 0.05 * np.asarray(x, float), [])
    assert len(sites) == 3 + len(kremlin.GATES)
    for name in kremlin.GATES:
        outer, inner, _ = kremlin._way(name)
        assert any(Polygon(s["ring"]).buffer(0.1).contains(Point(p)) for s in sites[3:] for p in (outer, inner)), name
