"""The insides of made-up houses: every room can be reached, nothing sticks out of the walls, stairs join the storeys, and the file says what is in it."""

import numpy as np
import pytest
from shapely.geometry import Point, Polygon, box

from worldgen.indoors import store
from worldgen.indoors.house import Door, House, Side, Volume
from worldgen.indoors.programme import KINDS
from worldgen.region import files

FLOOR = 80.0
HIGH = 3.6


def house(ring, storeys=3, kind="teaching", name="測試館", door=((20.0, 0.0), 180), **spec):
    """A house on a ring that runs counter-clockwise, with a window every 4 m and one door."""
    result = House(name, name, kind, dict(spec), [Volume(Polygon(ring), FLOOR, storeys, HIGH)])
    for a, b in zip(ring, [*ring[1:], ring[0]]):
        a, b = np.array(a, float), np.array(b, float)
        long = float(np.hypot(*(b - a)))
        rows = [(s + 0.8, s + 3.2, FLOOR + HIGH * k + 1.0, FLOOR + HIGH * k + 2.7) for k in range(storeys) for s in np.arange(0, long - 3.9, 4.0)]
        rows = [r for r in rows if r[2] > FLOOR + HIGH or np.hypot(*(a + (b - a) * (r[0] + r[1]) / 2 / long - door[0])) > 3.5]
        result.sides.append(Side(a, b, np.array(rows).reshape(-1, 4), 0.2))
    result.doors.append(Door(np.array(door[0]), door[1], 2.4, FLOOR, 2.4))
    result.grounds.append((Polygon(ring), FLOOR - 0.1))
    result.settle()
    return result


def steps(raw, columns):
    """What the game makes of the steps that a file holds."""
    return np.frombuffer(raw, "<i4").reshape(columns, -1).T.cumsum(0)


BLOCK = [(0, 0), (44, 0), (44, 17), (0, 17)]
ANGLE = [(0, 0), (52, 0), (52, 40), (36, 40), (36, 16), (0, 16)]
HALL = [(0, 0), (44, 0), (44, 40), (0, 40)]


@pytest.fixture(scope="module")
def built(tmp_path_factory):
    folder = tmp_path_factory.mktemp("rooms")
    wishes = {"block": house(BLOCK), "angle": house(ANGLE, 4, "engineering"), "dorm": house(BLOCK, 5, "dormitory"), "sports": house(HALL, 3, "sports", hall="court"), "hut": house([(0, 0), (6, 0), (6, 5), (0, 5)], 1, "guard", door=((3.0, 0.0), 180))}
    return {k: (h, store.build(h, folder / f"{k}.land"), folder / f"{k}.land") for k, h in wishes.items()}


NAMES = ("block", "angle", "dorm", "sports", "hut")


@pytest.mark.parametrize("name", NAMES)
def test_every_room_can_be_reached(built, name):
    h, entry, _ = built[name]
    assert entry["lost"] == []
    assert entry["storeys"] == h.volumes[0].storeys and entry["rooms"] >= 1
    assert len(entry["doors"]) == 1


@pytest.mark.parametrize("name", NAMES)
def test_rooms_fill_the_storey_without_overlap(built, name):
    h, _, _ = built[name]
    outline = Polygon(h.local(h.volumes[0].shape.exterior.coords))
    for level in h.levels:
        rooms = [r for r in level.rooms if not r.shape.is_empty]
        assert all(r.shape.within(outline.buffer(0.02)) for r in rooms)
        for i, a in enumerate(rooms):
            assert all(a.shape.intersection(b.shape).area < 0.05 for b in rooms[:i]), (level.floor, a.kind)


@pytest.mark.parametrize("name", NAMES)
def test_nothing_sticks_out_of_the_house(built, name):
    h, entry, path = built[name]
    outline = Polygon(h.local(h.volumes[0].shape.exterior.coords))
    x0, y0, x1, y1 = outline.bounds
    about, parts = files.read(path)
    for k, plan in enumerate(about["plans"]):
        points = steps(parts[f"p{k}.stops"], 3) / 512
        door = np.hypot(points[:, 0] - entry["doors"][0]["place"][0], -points[:, 2] - entry["doors"][0]["place"][1]) < 3.0
        x, y = points[~door][:, 0], -points[~door][:, 2]
        assert x.min() > x0 - 0.01 and x.max() < x1 + 0.01 and y.min() > y0 - 0.01 and y.max() < y1 + 0.01
        assert points[:, 1].min() > -0.5
        rows = steps(parts[f"p{k}.pieces"], 8)
        kinds = [kind for kind, count in plan["pieces"].items() for _ in range(count)]
        assert len(kinds) == len(rows)
        assert [kind for kind, x, z in zip(kinds, rows[:, 0] / 512, rows[:, 2] / 512) if not outline.buffer(0.05).contains(Point(x, -z))] == []


@pytest.mark.parametrize("name", NAMES)
def test_no_room_is_a_long_strip_and_stairs_have_wide_doors(built, name):
    h, _, _ = built[name]
    for level in h.levels:
        for room in level.rooms:
            if room.group != "room" or room.kind in ("carrel", "exhibition"):
                continue
            x, y = room.shape.minimum_rotated_rectangle.exterior.coords.xy
            long = max(np.hypot(x[1] - x[0], y[1] - y[0]), np.hypot(x[2] - x[1], y[2] - y[1]))
            assert long < 9.1 or room.shape.area / long > 3.2, (level.floor, room.kind)
        for way in level.ways:
            if any(i >= 0 and level.rooms[i].group == "stairs" for i in way.rooms):
                assert way.width > 0.89


def test_a_house_names_its_halls_by_storey(tmp_path):
    """The entrance need not be on the lowest storey, so a storey is named by its number."""
    h = house(HALL, 3, "library", open={2: "stacks", 3: "reading"}, strip=9.0)
    entry = store.build(h, tmp_path / "library.land")
    assert entry["lost"] == [] and [{r.kind for r in level.rooms if r.group == "hall"} for level in h.levels[:3]] == [set(), {"stacks"}, {"reading"}]


@pytest.mark.parametrize("name", ("block", "angle", "dorm", "sports"))
def test_the_walk_goes_from_the_street_to_the_top(built, name):
    h, entry, path = built[name]
    tour = np.array(files.read(path)[0]["tour"])
    door = np.array(entry["doors"][0]["place"])
    outline = Polygon(h.local(h.volumes[0].shape.exterior.coords))
    assert not outline.contains(Point(tour[0][:2])) and np.hypot(*(tour[0][:2] - door)) < 4
    assert tour[:, 2].max() == pytest.approx(HIGH * (h.volumes[0].storeys - 1), abs=0.01)
    steps = np.diff(tour, axis=0)
    assert np.all(np.abs(steps[:, 2]) < 0.72 * np.hypot(*steps[:, :2].T) + 0.01)  # no steeper than a stair


def test_stairs_stand_above_each_other(built):
    for name in ("block", "angle", "dorm"):
        h = built[name][0]
        for shaft in h.shafts:
            for level in h.levels:
                if shaft.low <= level.index <= shaft.high:
                    assert any(r.shaft is shaft for r in level.rooms), (name, level.floor)


def test_doors_do_not_open_into_furniture(built):
    """Half a metre before and behind every door is free on paper, or the rooms behind it would be lost."""
    h = built["block"][0]
    for level in h.levels:
        for way in level.ways:
            if way.style in ("leaf", "double", "entrance"):
                n = np.array([-way.along[1], way.along[0]])
                assert any(level.ground.nearest(way.place + n * s, 0.5) is not None for s in (-0.6, 0.6)), (level.floor, way.style)


def test_same_house_gives_the_same_file(tmp_path):
    a, b = (store.build(house(BLOCK), tmp_path / f"{k}.land") for k in "ab")
    assert (tmp_path / "a.land").read_bytes() == (tmp_path / "b.land").read_bytes() and a == b


def test_houses_of_one_kind_differ(built, tmp_path):
    other = house(BLOCK, name="另一館")
    store.build(other, tmp_path / "other.land")
    kinds = lambda h: [[r.kind for r in lv.rooms] for lv in h.levels]
    widths = lambda h: [[round(r.shape.area, 1) for r in lv.rooms] for lv in h.levels]
    assert kinds(other) != kinds(built["block"][0]) or widths(other) != widths(built["block"][0])


@pytest.mark.parametrize("ring, storeys", [([(0, 0), (6, 0), (6, 4.4), (0, 4.4)], 1), ([(0, 0), (15, 0), (7, 8.5), (0, 8.5)], 5), ([(0, 0), (9.3, 0), (9.3, 8), (0, 8)], 2)])
def test_small_and_crooked_houses_have_rooms(tmp_path, ring, storeys):
    entry = store.build(house(ring, storeys, "shed" if len(ring) > 3 and ring[1][0] < 7 else "clubs", door=((3.0, 0.0), 180)), tmp_path / "small.land")
    assert entry["rooms"] >= 1 and entry["lost"] == []


@pytest.mark.parametrize("kind, wide, deep", [("offices", 11.6, 4.8), ("flats", 11.6, 5.4), ("shed", 9.0, 5.2), ("dormitory", 34.0, 8.0), ("offices", 14.0, 6.5)])
def test_every_storey_of_a_small_house_has_a_stair(tmp_path, kind, wide, deep):
    entry = store.build(house([(0, 0), (wide, 0), (wide, deep), (0, deep)], 4, kind, door=((wide / 2, 0.0), 180)), tmp_path / "stair.land")
    assert entry["storeys"] == 4 and entry["lost"] == []


def test_two_bedrooms_share_a_bathroom(tmp_path):
    h = house(BLOCK, 3, "dormitory", ordered=True, shared=True, lift=False, sizes={"dorm": (2.6, 3.2, 4.0, 3.4)}, style={"beds": "loft", "each": 2}, floors={k: [("dorm", 60)] for k in (1, 2, 3)})
    entry = store.build(h, tmp_path / "shared.land")
    assert entry["lost"] == []
    for level in h.levels:
        baths = [i for i, r in enumerate(level.rooms) if r.kind == "bath"]
        assert len(baths) >= 4
        for i in baths:
            beside = [level.rooms[k].kind for w in level.ways if i in w.rooms for k in w.rooms if k != i]
            assert beside == ["dorm", "dorm"]


def test_faces_come_back_as_they_were():
    turn = np.random.default_rng(3)
    corners = turn.integers(-40000, 40000, (30, 3)) / 512
    faces = corners[turn.integers(0, 30, (200, 3))]
    lean = store._solid(faces)
    places, back, new = steps(lean["stops"].tobytes(), 3) / 512, [], 0
    for step in lean["faces"].tolist():
        back.append(new - step)
        new += step == 0
    assert np.array_equal(places[back].reshape(-1, 3, 3), (faces[..., [0, 2, 1]] * (1, 1, -1))[:, ::-1])


def test_every_kind_of_house_gets_rooms(tmp_path):
    for kind in KINDS:
        h = house(HALL if KINDS[kind].get("mode") else BLOCK, 2, kind)
        entry = store.build(h, tmp_path / "kind.land")
        assert entry["rooms"] >= 1 and not [r for r in entry["lost"] if "no " in r], (kind, entry["lost"])


def test_thin_layers_keep_apart():
    """A label a hair in front of its box, or a picture on its mount, cut each other along a crooked line on the screen."""
    from worldgen.indoors import furnish, layers, pieces
    assert furnish
    for name, piece in pieces.PIECES.items():
        for low, high in layers.covered(layers.leaves(layers.apart(piece.parts)), 0.9 * layers.STEP):
            raise AssertionError(f"{name}: {low['look']} and {high['look']} lie {(high['out'] - low['out']) * 1000:.1f} mm apart")


def test_printed_cells_survive_the_file():
    """The colour that moves a print to another cell of the sheet is kept as the root in 255 steps."""
    from worldgen.indoors import prints
    for kind, cells in prints.CELLS.items():
        for k, (x, y) in enumerate(cells):
            kept = [round(c**0.5 * 255) for c in prints.one(kind, k)]
            assert ((cells[0][0] + kept[0]) % prints.SIDE, (cells[0][1] + kept[1]) % prints.SIDE, kept[2]) == (x, y, 254)


def test_pieces_have_normals():
    """One corner without a direction gives a pixel that is no number, and the camera then makes the whole picture white."""
    from worldgen.indoors import furnish, pieces
    assert furnish  # its import fills the list
    for name, piece in pieces.PIECES.items():
        for part in piece.parts:
            assert np.allclose(np.linalg.norm(part[1], axis=-1), 1.0, atol=0.02), name
