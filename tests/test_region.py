"""The parts that make whole cities: surveyed buildings, roads, water and the files of the squares."""

import json

import numpy as np
import pytest
import shapely

from worldgen.compose import roads, skyline, street, town, water
from worldgen.geo import Grid, LocalFrame
from worldgen.region import CELLS, SIDE, SPACING, Region, files
from worldgen.region import square as squares
from worldgen.sources import houses_taiwan as survey

GRID = Grid(512, 2.0)


def slope(grid=GRID, rise=0.02):
    x, y = np.meshgrid(grid.x(), grid.y())
    return (50 + x * rise).astype(np.float32)


def house(x, y, w, d, tall=9.0, kind="R", **tags):
    ring = [[x, y], [x + w, y], [x + w, y + d], [x, y + d], [x, y]]
    return {"kind": "building", "type": "yes", "shape": "area", "tags": {"building": "yes", "height": tall, "survey": kind, **tags}, "points": ring}


def way(points, kind="residential", **tags):
    return {"kind": "highway", "type": kind, "shape": "line", "tags": tags, "points": points}


def solid_of(ring, height):
    """Triangles of a house: a flat roof over a ring that is seen from every point, walls, and the floor."""
    ring = np.asarray(ring, float)
    hull = shapely.constrained_delaunay_triangles(shapely.Polygon(ring))
    top = [np.column_stack([np.asarray(t.exterior.coords)[:3], np.full(3, height)]) for t in hull.geoms]
    walls = []
    for a, b in zip(ring, np.roll(ring, -1, 0)):
        walls += [[[*a, 0], [*b, 0], [*b, height]], [[*a, 0], [*b, height], [*a, height]]]
    return np.concatenate([np.array(top), np.array(walls, float)])


class TestSurvey:
    def test_outline_of_an_l_shape(self):
        ring = [(0, 0), (12, 0), (12, 5), (5, 5), (5, 14), (0, 14)]
        foot, roofs = survey.outlines(solid_of(ring, 10.5))
        assert foot == 0 and len(roofs) == 1
        top, shape = roofs[0]
        assert top == pytest.approx(10.5)
        assert shape.symmetric_difference(shapely.Polygon(ring)).area < 0.1

    def test_fast_outline_agrees_with_the_union(self, monkeypatch):
        rng = np.random.default_rng(3)
        for _ in range(20):
            turn = np.sort(rng.uniform(0, 2 * np.pi, 9))
            ring = np.column_stack([np.cos(turn), np.sin(turn)]) * rng.uniform(4, 12, (9, 1))
            body = solid_of(ring, 8)
            fast = survey.outlines(body)[1]
            with monkeypatch.context() as patch:
                patch.setattr(survey, "_border", lambda corner: None)
                slow = survey.outlines(body)[1]
            assert sum(s.area for _, s in fast) == pytest.approx(sum(s.area for _, s in slow), rel=0.01, abs=0.3)

    def test_cells_come_back_where_they_were(self, tmp_path, monkeypatch):
        monkeypatch.setattr(survey, "FOLDER", tmp_path)
        survey._read.cache_clear()
        frame = LocalFrame(24.79, 120.99)
        ring = np.array([[120.9901, 24.7901], [120.9903, 24.7901], [120.9903, 24.7902], [120.9901, 24.7902]])
        cell = survey._cells((120.9902, 24.79015, 120.9902, 24.79015))[0]
        survey._write(cell, [("B", 40.0, 47.5, [ring])])
        found = survey.features(frame, 200)
        survey._read.cache_clear()
        assert len(found) == 1 and found[0]["tags"]["survey"] == "B" and found[0]["tags"]["height"] == pytest.approx(7.5)
        back = frame.to_latlon(*np.array(found[0]["points"][:4]).T)
        assert np.abs(np.column_stack([back[1], back[0]]) - ring).max() < 2e-7


class TestTown:
    def test_survey_replaces_ordinary_houses_but_not_temples(self):
        plain, named = house(0, 0, 20, 10, name="市場"), house(100, 0, 20, 10, name="長和宮", amenity="place_of_worship")
        for h in (plain, named):
            del h["tags"]["height"], h["tags"]["survey"]
        kept, others = town.merge([plain, named], [house(0, 0, 10, 10, 6), house(10, 0, 10, 10, 9), house(100, 0, 20, 10, 12)])
        assert [k["tags"]["name"] for k in kept] == ["長和宮"]
        assert kept[0]["tags"]["height"] == 12
        assert len(others) == 2

    def test_walls_between_neighbours_are_left_out(self):
        alone = town.build([house(0, 0, 10, 10)], slope(rise=0), GRID, [], 512)
        pair = town.build([house(0, 0, 10, 10), house(10, 0, 10, 10)], slope(rise=0), GRID, [], 512)
        walls = lambda crowd: sum(int(((np.abs(p["normal"][:, 1]) < 0.1) & (np.rint(p["colour"][:, 3] * 255).astype(int) & 15 <= 4)).sum()) for p in crowd["parts"].values())
        assert alone["count"] == 1 and pair["count"] == 2
        assert walls(pair) < 2 * walls(alone)

    def test_fronts_and_shops(self):
        rows = [house(0, 6, 10, 10), house(0, 200, 10, 10)]
        crowd = town.build(rows, slope(rise=0), GRID, [way([[-200, 0], [200, 0]], "primary", width="10")], 512)
        kinds = np.concatenate([np.rint(p["colour"][:, 3] * 255).astype(int) for p in crowd["parts"].values()])
        north = np.concatenate([p["vertex"][:, 2] < -150 for p in crowd["parts"].values()])
        assert ((kinds & town.SHOPS) > 0)[~north].any() and not ((kinds & town.SHOPS) > 0)[north].any()

    def test_faces_look_outwards_and_reach_the_ground(self):
        crowd = town.build([house(-5, -5, 10, 10, 9.0)], slope(), GRID, [], 512)
        part = next(iter(crowd["parts"].values()))
        a, b, c = (part["vertex"][part["index"].reshape(-1, 3)[:, k]] for k in range(3))
        turned = np.cross(b - a, c - a)
        normal = part["normal"][part["index"].reshape(-1, 3)[:, 0]]
        assert ((turned * normal).sum(1) <= 1e-6).all()  # clockwise from outside
        corners = np.concatenate([p["vertex"] for p in crowd["parts"].values()])
        assert corners[:, 1].min() < 50 - 0.1 and corners[:, 1].max() > 58
        assert crowd["far"].shape == (1, 14)

    def test_a_scene_gets_the_houses_that_no_landmark_covers(self, tmp_path):
        rows = [house(0, 0, 10, 10), house(200, 200, 10, 10)]
        solid = np.zeros((GRID.size, GRID.size), bool)
        i, j = (np.rint(v).astype(int) for v in GRID.index(np.array([200.0, 210.0]), np.array([200.0, 210.0])))
        solid[min(i):max(i) + 1, min(j):max(j) + 1] = True
        left = town.outside(rows, solid, GRID)
        assert left == rows[:1]
        porch, neighbour = house(210.5, 202, 4, 6, 3.5), house(210.5, 202, 4, 6, 9.0)  # leaning on the landmark: its porch in the survey, or a house of its own
        assert town.outside([porch, neighbour], solid, GRID) == [neighbour]
        assert town.write(tmp_path / "town.land", left, slope(), GRID, []) == 1
        about, found = files.read(tmp_path / "town.land")
        half, across = about["half"], int(2 * about["half"] / about["solid"])
        assert about["parts"] and all(f"town.{c}_{r}.vertex" in found for c, r in about["parts"])
        starts = np.frombuffer(found["solid.starts"], "<i4")
        assert len(starts) == across ** 2 + 1
        cell = np.nonzero(np.diff(starts))[0]
        assert set(cell % across) <= {int((v + half) // about["solid"]) for v in (0, 9.9)}


class TestRoads:
    def test_strip_lies_on_the_ground_and_knows_its_junctions(self):
        height = slope()
        items = [way([[-300, 0], [0, 0], [300, 0]], "secondary", width="12"), way([[0, 0], [0, 250]], "residential", width="7")]
        strips = roads.build(roads.lines(items, 400), height, GRID, 400)
        x, y, z = strips["vertex"].T
        above = y - (50 + x * 0.02)
        assert above.min() > 0.03 and above.max() < 0.2
        wide = strips["look"][:, 0] == 12
        assert set(strips["look"][wide, 2]) == {roads.AVENUE}
        close = wide & (np.abs(x) < 3)
        assert (strips["look"][close, 1] < 3).all() and strips["look"][wide & (np.abs(x) > 150), 1].min() > 90

    def test_paths_tunnels_and_bridges_get_no_strip(self):
        items = [way([[0, 0], [100, 0]], "footway"), way([[0, 9], [100, 9]], "primary", tunnel="yes"), way([[0, 30], [100, 30]], "primary", bridge="yes"), way([[0, 50], [90, 50]], surface="gravel")]
        assert roads.build(roads.lines(items, 400), slope(), GRID, 400) is None

    def test_an_island_divides_two_carriageways(self):
        ways = [way([[-150, y], [150, y]][::turn], "secondary", oneway="yes", lanes="3") for y, turn in ((0, -1), (-12.5, 1))]
        strips = roads.build(roads.lines(ways, 200), slope(), GRID, 200, urban=np.ones((GRID.size, GRID.size)))
        island = strips["look"][:, 2] == roads.MEDIAN
        assert island.any() and np.ptp(strips["vertex"][island, 2]) == pytest.approx(1.0, abs=0.05)  # it fills the metre between both, built once
        paved = strips["look"][:, 2] == roads.SIDEWALK
        assert paved.any() and not ((-strips["vertex"][paved, 2] > -12) & (-strips["vertex"][paved, 2] < 0)).any()  # nobody walks there


class TestStreet:
    items = [way([[-300, 0], [0, 0], [300, 0]], "secondary", width="12"), way([[0, -300], [0, 0], [0, 300]], "primary", width="14"), way([[-300, 120], [300, 120]], "residential", width="7")]
    rows = [house(x, 10, 9, 14) for x in range(-280, 280, 9)] + [house(x, 126, 9, 14) for x in range(-280, 280, 9)]

    def furniture(self):
        lines = roads.lines(self.items, 500)
        walled = town.outlines_mask(self.rows, GRID, 0)
        return street.place(lines, slope(), GRID, 500, walled, town.streets(self.items, GRID)[0], np.ones((512, 512), np.float32), 1), walled

    def test_everything_stands_on_the_ground_outside_of_houses(self):
        found, walled = self.furniture()
        assert {"lamp", "pole", "wire", "signal", "scooter", "car"} <= set(found)
        for kind, rows in found.items():
            x, y, z = rows[:, 3], -rows[:, 11], rows[:, 7]
            assert np.abs(z - (50 + x * 0.02)).max() < 0.1, kind
            if kind != "wire":
                row, col = (np.rint(v).astype(int) for v in GRID.index(x, y))
                assert not walled[row, col].any(), kind

    def test_copies_are_turned_and_never_mirrored(self):
        for kind, rows in self.furniture()[0].items():
            m = rows[:, :12].reshape(-1, 3, 4)[:, :, :3]
            assert (np.linalg.det(m) > 0.9).all(), kind

    def test_scooters_face_the_houses_and_cars_keep_right(self):
        found = self.furniture()[0]
        s = found["scooter"][np.abs(-found["scooter"][:, 11] - 8) < 4]
        assert len(s) and (-s[:, 8] > 0.8).all()  # their front points north, where the houses are
        c = found["car"][(np.abs(-found["car"][:, 11]) < 7) & (np.abs(found["car"][:, 3]) > 20)]
        assert (np.sign(c[:, 0]) == np.sign(c[:, 11])).all()  # eastbound cars stand on the southern side

    def test_lights_face_the_traffic(self):
        m = self.furniture()[0]["signal"]
        for row in m:
            spot, arm = np.array([row[3], -row[11]]), np.array([row[0], -row[8]])
            faces = np.array([-arm[1], arm[0]])  # left of the arm
            assert np.dot(faces, spot) < 0  # back over the junction, at those who come from there

    def test_models_are_of_the_right_size(self, tmp_path):
        about, parts = files.read(street.models(tmp_path / "props.land"))
        size = lambda kind: np.ptp(np.frombuffer(parts[f"{kind}.vertex"], "<f4").reshape(-1, 3), 0)
        for kind, (long, tall, wide) in {  # with mirrors
                "scooter": (1.8, 1.25, 0.75), "car": (4.6, 1.45, 2.05), "truck": (4.7, 1.9, 1.9), "lamp": (2.7, 8.2, 0.33)}.items():
            assert size(kind) == pytest.approx([long, tall, wide], rel=0.12), kind


class TestWater:
    def test_river_falls_and_pond_is_level(self):
        height = slope(rise=0.03)
        river = {"kind": "waterway", "type": "river", "shape": "line", "tags": {"waterway": "river"}, "points": [[400.0, 0.0], [0.0, 10.0], [-400.0, 0.0]]}
        pond = {"kind": "natural", "type": "water", "shape": "area", "tags": {"natural": "water", "water": "pond"}, "points": [[0, 200], [60, 200], [60, 260], [0, 260], [0, 200]]}
        from worldgen.compose.terrain import sample

        plan = water.plan([river, pond], lambda x, y: sample(height, GRID, x, y))
        assert len(plan["courses"]) == 1 and len(plan["still"]) == 1
        local = water.Local(plan, GRID)
        ground, level, wet = water.apply(local, height, GRID)
        assert (ground[wet] < level[wet]).all()
        row, col = (int(round(float(v))) for v in GRID.index(30, 230))
        assert wet[row, col]
        around = level[row - 5:row + 5, col - 5:col + 5]
        assert np.ptp(around) == 0
        line = [level[tuple(int(round(float(v))) for v in GRID.index(x, 10 - abs(x) / 40))] for x in (300, 100, -100, -300)]
        assert all(a > b for a, b in zip(line, line[1:]))
        sheet = water.surface(local, level, wet, None, GRID, (slice(64, 448), slice(64, 448)))
        assert np.hypot(*sheet["flow"].T).max() > 0.3 and sheet["index"].max() < len(sheet["vertex"])


class TestFiles:
    def test_square_file(self, tmp_path):
        height = np.arange(16, dtype="<f4").reshape(4, 4)
        files.write(tmp_path / "a.land", {"height": height, "tint": b"picture"}, {"column": -3})
        about, parts = files.read(tmp_path / "a.land")
        assert about["column"] == -3 and parts["tint"] == b"picture"
        assert (np.frombuffer(parts["height"], "<f4").reshape(4, 4) == height).all()
        json.dumps(about)

    def test_boxes_are_sorted_from_tall_to_low_in_their_cells(self):
        far = np.zeros((40, 14), np.float32)
        rng = np.random.default_rng(1)
        far[:, 0], far[:, 1], far[:, 2:4], far[:, 4], far[:, 7] = rng.uniform(-900, 900, 40), rng.uniform(-900, 900, 40), 5, 1, rng.uniform(3, 90, 40)
        made = skyline.instances(far, SIDE / 2, 512.0, (4096.0, 0.0))
        starts, rows = made["far.starts"], made["far"]
        assert starts[-1] == 40 and rows.shape == (40, 16)
        for cell in range(16):
            part = rows[starts[cell]:starts[cell + 1]]
            assert (np.diff(part[:, 5]) <= 0).all()
            assert (np.floor((part[:, 3] - 4096 + SIDE / 2) / 512) == cell % 4).all() and (np.floor((part[:, 11] + SIDE / 2) / 512) == cell // 4).all()

    def test_only_houses_outside_the_square_stand_in_the_distance(self):
        rows = skyline.boxes([house(100, 100, 20, 20), house(300, 40, 40, 10, 21.0), house(300, 90, 5, 5)], slope(), GRID, 256.0)
        assert len(rows) == 1 and np.allclose(rows[0][:2], (320, 45)) and np.allclose(sorted(rows[0][2:4]), (5, 20)) and np.isclose(rows[0][7] - rows[0][6], 24)

    def test_walls_are_found_by_their_cell(self):
        rng = np.random.default_rng(2)
        triangles = (rng.uniform(-1000, 1000, (200, 1, 3)) + rng.uniform(-3, 3, (200, 3, 3))).astype(np.float32)
        made = squares._solid(triangles)
        across = int(SIDE / 64)
        assert made["solid.starts"].shape == (across * across + 1,) and made["solid.starts"][-1] == 200
        i = int(np.argmax(np.diff(made["solid.starts"])))
        middle = made["solid"][made["solid.starts"][i]][:, [0, 2]].mean(0)
        assert int((middle[0] + 1024) // 64) == i % across and int((middle[1] + 1024) // 64) == i // across


def test_squares_of_a_region_share_their_edges():
    region = Region("x", 24.7, 121.1, {"a": shapely.box(121.05, 24.65, 121.15, 24.75)})
    found = region.squares("a")
    assert len(found) == len(set(found)) and all(max(abs(a[0] - b[0]), abs(a[1] - b[1])) <= 2 for a, b in zip(found, found[1:]))
    (_, left), (_, right) = region.square(-2, 1), region.square(-1, 1)
    assert left.origin[0] + left.x()[192 + CELLS] == right.origin[0] + right.x()[192]
    assert left.origin[0] + left.x()[192] == -2 * SIDE and SPACING * CELLS == SIDE


def test_an_outline_that_cannot_be_cut_does_not_stop_a_square(monkeypatch):
    cut = shapely.constrained_delaunay_triangles
    odd = shapely.box(20, 0, 30, 9)

    def fussy(shapes):
        if any(s.equals_exact(odd, 0) for s in np.atleast_1d(shapes)):
            raise shapely.errors.GEOSException("Unable to find shell join index with interior join line")
        return cut(shapes)

    monkeypatch.setattr(town.shapely, "constrained_delaunay_triangles", fussy)
    triangles, of = town._triangles(np.array([shapely.box(0, 0, 10, 8), odd]))
    assert shapely.area(triangles[of == 0]).sum() == pytest.approx(80)
    assert shapely.area(triangles[of == 1]).sum() == pytest.approx(90, rel=0.02)


def test_buildings_under_the_ground_are_left_out():
    under = [house(0, 0, 10, 10) | {"tags": {"building": "yes", "layer": "-1"}}, house(20, 0, 10, 10) | {"tags": {"building": "yes", "location": "underground"}}, house(40, 0, 10, 10)]
    from worldgen.compose import buildings

    assert len(buildings.outlines(under, 1000)) == 1


def test_a_list_that_packs_to_its_own_length_is_read_back(tmp_path, monkeypatch):
    lists = {"starts": np.arange(17, dtype="<i4") * 7919, "none": np.zeros((0, 16), "<f4"), "flat": np.zeros(500, "<f4")}
    pack = files.zlib.compress
    monkeypatch.setattr(files.zlib, "compress", lambda raw, level: pack(raw, level).ljust(len(raw), b"-") if len(raw) == 68 else pack(raw, level))
    files.write(tmp_path / "a.land", lists, {})
    back = files.read(tmp_path / "a.land")[1]
    for name, content in lists.items():
        assert back[name] == content.tobytes()


def test_a_landmark_claims_its_land_in_the_frame_of_every_square():
    from types import SimpleNamespace

    from worldgen import landmarks
    from worldgen.landmarks._hsinchu_parts import Claim

    def temple(lat, lon):
        claim, box = Claim(), lambda x, y, r: [(x - r, y - r), (x + r, y - r), (x + r, y + r), (x - r, y + r)]

        def site(frame, ground, features):
            x, y = frame.to_local(lat, lon)
            if abs(x) > 5000:
                raise LookupError
            claim.set(box(x, y, 50))

        house = lambda frame: {"kind": "building", "shape": "area", "tags": {}, "points": box(*frame.to_local(lat, lon), 5)}
        return SimpleNamespace(claim=claim, site=site, house=house, replaces=claim.holds)

    module = temple(24.8, 121.0)
    for frame in (LocalFrame(24.8, 121.0), LocalFrame(24.81, 121.01)):
        landmarks.settle([module], frame, lambda x, y: 0 * x, [])
        assert module.replaces(module.house(frame))
    landmarks.settle([module], LocalFrame(24.8, 121.3), lambda x, y: 0 * x, [])
    assert module.claim.shape is None


def test_the_tide_covers_level_ground_up_to_the_dike():
    height = np.full((400, 400), 1.0, np.float32)
    height[:, :60], height[:, 200:206] = -3.0, 4.0  # sea, flat, dike, land behind it
    flat = squares.tide_flats(height, height < 0)
    assert flat[200, 100] == 1 and flat[200, 180] == 1 and flat[200, 300] == 0


def test_a_square_moves_the_walls_and_both_ends_of_a_ramp_with_the_house():
    ring = [[0, 0], [0, 4], [5, 4], [5, 0]]
    site = {"ring": ring, "wall": [ring], "keep": [ring], "ramp": [[1, 2, 32], [4, 2, 33]]}
    tile = squares._moved_site(site, np.array([110, -60]))
    assert tile["ring"][0] == [110, -60]
    assert tile["wall"] == tile["keep"] == [tile["ring"]]
    assert tile["ramp"] == [[111, -58, 32], [114, -58, 33]]
    assert site["ramp"][0] == [1, 2, 32]
