"""Bus stops and stations of rental scooters: what stands there, on which side of the road and how far from it."""

import numpy as np
from shapely.geometry import Point

from worldgen.compose import roads, street
from worldgen.geo import Grid
from worldgen.landmarks.nthu import stops
from worldgen.mesh import Mesh

GRID = Grid(256, 2.0)
FLAT, OPEN, FREE = np.zeros((256, 256), np.float32), np.zeros((256, 256), bool), np.full((256, 256), 20.0, np.float32)
ROAD = {"kind": "highway", "type": "service", "shape": "line", "points": [[-150, 0], [150, 0]], "tags": {"highway": "service", "name": "環校道路", "width": "8"}}
SCHOOL = {"kind": "amenity", "type": "university", "shape": "area", "points": [[-200, -200], [200, -200], [200, 200], [-200, 200], [-200, -200]], "tags": {}}


def spot(kind, value, x, y, **tags):
    return {"kind": kind, "type": value, "shape": "point", "points": [[x, y]], "tags": {kind: value, **tags}}


def test_buses_wait_on_the_right_side_and_only_within_the_school():
    halts = [spot("highway", "bus_stop", x, y) for x, y in ((-140, 6), (-60, -6), (0, 6), (60, -6), (140, 6))]
    lines = roads.lines([ROAD], 250)
    assert not street.stops([ROAD, *halts], lines, FLAT, GRID, 250, 1)
    buses = np.concatenate([street.stops([ROAD, SCHOOL, *halts], lines, FLAT, GRID, 250, seed)["bus"] for seed in range(4)])
    assert len(buses) > 3
    way, y = buses[:, 0], -buses[:, 11]
    assert (np.abs(np.abs(y) - (4 - 1.25)) < 0.05).all()
    assert (np.sign(way) == -np.sign(y)).all()  # who drives east has the kerb in the south


def test_kick_scooters_have_docks_of_their_own():
    found = street.rentals([ROAD, spot("amenity", "kick-scooter_rental", 0, 6)], roads.lines([ROAD], 250), FLAT, GRID, 250, OPEN, FREE, 1)
    assert set(found) <= {"escooter", "stand"} and sum(map(len, found.values())) > 6


def test_a_sign_stands_beside_the_road_and_looks_at_it():
    seen = []
    stops.build(Mesh(), [ROAD, spot("highway", "bus_stop", 10, 9, name="台積館站"), spot("highway", "bus_stop", 11, 9, name="台積館站")], lambda p: p.within(Point(0, 0).buffer(100)), lambda x, y: 0.0, lambda *a: seen.append(a[1:]))
    ((x, y, z, heading, name),) = seen
    assert (x, name) == (10, "台積館") and abs(y - 5.0) < 1e-6 and abs(abs(heading) - 180) < 1e-6
    for draw in (stops.pylon, stops.sign):
        m = Mesh()
        draw(m, 0, 0, 0.0, 0.0, "工程六館")
        low, high = m.bounds()
        assert low[2] < 0 and 2.2 < high[2] < 2.8 and m.triangles < 900
