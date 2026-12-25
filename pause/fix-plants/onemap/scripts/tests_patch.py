"""Tests for the rules of the squares: usage tests_patch.py ROOT [apply]"""
import sys
from pathlib import Path

root = Path(sys.argv[1])
walks = root / "tests/test_walks.py"
region = root / "tests/test_region.py"
code = root / "worldgen/compose/walks.py"

a = walks.read_text(encoding="utf-8")
anchor = "def test_paths_end_at_roads_and_houses_and_leave_out_water():\n"
assert a.count(anchor) == 1
a = a.replace(anchor, '''def test_a_path_goes_on_in_the_next_square():
    half, sides = 128, []
    world = [way("footway", [[-60, 3], [100, 5], [180, 60], [330, 90]]), way("path", [[60, -90], [127, -40], [131, -20], [127, 0], [200, 20]]), way("steps", [[124, 60], [130, 60]], width="2")]
    for middle in (0, 256):
        here = [f | {"points": [[x - middle, y] for x, y in f["points"]], "spot": [i * 10.0, 7.0]} for i, f in enumerate(world)]
        x, y = np.meshgrid(GRID.x() + middle, GRID.y())
        height = (x * 0.05 + 2 * np.sin(y / 20)).astype(np.float32)
        tiles, _ = walks.build(walks.plan(here, height, GRID, DRY, TOWN, limit=half + 60), height, GRID, DRY, half)
        vertex = np.concatenate([t["vertex"][t["index"]] for t in tiles.values()])
        sides.append(vertex)
    edges = [np.unique(np.round(v[(np.abs(v[:, 0] - at) < 0.02) & (v[:, 2] > -50)][:, [2, 1]], 1), axis=0) for v, at in zip(sides, (half, -half))]
    assert len(edges[0]) >= 12, "both paths come to the border, one of them three times"
    for one, other in (edges, edges[::-1]):
        assert max(np.abs(other - p).max(1).min() for p in one) < 0.11, "side by side without a step"
    middle = lambda v: v.reshape(-1, 3, 3).mean(1)[:, 0]
    assert middle(sides[0]).max() < half + 3 and middle(sides[1]).min() > -half - 0.01, "stairs stay whole, in the square of their middle"


''' + anchor)

b = region.read_text(encoding="utf-8")
anchor = "def test_an_outline_that_cannot_be_cut_does_not_stop_a_square(monkeypatch):\n"
assert b.count(anchor) == 1
b = b.replace(anchor, '''def test_chance_hangs_on_the_place_on_the_map():
    element = {"type": "way", "id": 1, "tags": {"highway": "footway"}, "geometry": [{"lat": 24.79, "lon": 120.99}, {"lat": 24.7905, "lon": 120.991}]}
    marks = []
    for frame in (LocalFrame(24.79, 120.99), LocalFrame(24.82, 121.02)):
        x, y = frame.to_local(24.791, 120.992)
        found = osm.read(frame, [element]) + [house(x, y, 8, 8)]  # the last one was added by a landmark, in metres
        osm.mark(frame, found)
        marks.append([f["spot"] for f in found])
    assert marks[0] == marks[1] and len(set(map(tuple, marks[0]))) == 2


def test_a_gap_of_the_survey_is_filled_in_one_way(monkeypatch):
    from worldgen.compose.terrain import sample
    from worldgen.region import sources

    land = lambda x, y: 1500 + 0.1 * x + 20 * np.sin(y / 900)
    def at(grid):
        return np.meshgrid(grid.x() + grid.origin[0], grid.y() + grid.origin[1])
    gap = lambda x, y: (np.abs(x) < 3000) & (y < -300)  # larger than a square, and one of them has nothing else
    monkeypatch.setattr(sources.elevation, "polar", lambda frame, grid: None)
    monkeypatch.setattr(sources.elevation, "copernicus", lambda frame, grid: (land(*at(grid)) + 15).astype(np.float32))  # it sees the tops of the wood
    monkeypatch.setattr(sources.elevation, "national", lambda frame, grid: (np.where(gap(*at(grid)), np.nan, land(*at(grid))).astype(np.float32), 20.0, "內政部 DTM 20 m", {}))
    wide = Grid(1024, 16.0)
    whole, _ = sources.heights(None, wide)
    assert np.abs(whole - land(*at(wide))).max() < 2.5
    north, south = Grid(704, 2.0, (0.0, 0.0)), Grid(704, 2.0, (0.0, -1024.0))
    upper, lower = (sources.heights(None, g, lambda x, y: sample(whole, wide, x, y))[0] for g in (north, south))
    assert np.isnan(np.where(gap(*at(south)), np.nan, 0)).all() and not gap(*at(north)).all()
    assert np.abs(upper[512:, :] - lower[:192, :])[60:130].max() < 0.01, "both squares know the same ground along their border"
    assert np.abs(upper - land(*at(north))).max() < 2.5


def test_landmarks_wait_for_those_that_levelled_the_ground_before(monkeypatch, tmp_path):
    frame, places = LocalFrame(24.8, 121.0), {"a": (0, 0), "b": (1500, 0), "c": (9000, 0), "d": (2800, 0)}
    modules = []
    for name, spot in places.items():
        lat, lon = frame.to_latlon(*spot)
        modules.append(SimpleNamespace(__name__=f"landmarks.{name}", POSITION=(float(lat), float(lon)), site=None))
    monkeypatch.setattr(build.landmarks, "everything", lambda: modules)
    region = SimpleNamespace(frame=frame, work=tmp_path)
    assert build._rounds(region, list("abcd")) == [[("a", []), ("c", [])], [("b", ["a"])], [("d", ["b"])]]
    assert build._rounds(region, ["b"]) == [[("b", [])]], "nothing is known of a yet"
    (tmp_path / "ground").mkdir()
    (tmp_path / "ground" / "a_place.pkl").touch()
    assert build._rounds(region, ["b"]) == [[("b", ["a"])]]


def test_lanes_end_at_a_car_park_with_a_floor():
    lane = way([[-60, 0], [60, 0]], "service", service="parking_aisle")
    flat = np.full((512, 512), 10.0, np.float32)
    plain, over = (roads.build(roads.lines([lane], 400), flat, GRID, 400, lots=lots) for lots in ((), [shapely.box(-20, -30, 20, 30)]))
    across = lambda strips: np.abs(strips["vertex"][:, 0])
    assert across(plain).min() < 5 and 14 < across(over).min() < 21 and across(over).max() == across(plain).max()


''' + anchor)
anchor = "\n\nclass TestFiles:\n"
assert b.count(anchor) == 1
b = b.replace(anchor, '''
    def test_a_brook_runs_under_a_road_without_a_bridge(self):
        from worldgen.compose.terrain import sample

        height = slope(rise=0.02)
        brook = {"kind": "waterway", "type": "stream", "shape": "line", "tags": {"waterway": "stream"}, "points": [[400.0, 0.0], [-400.0, 0.0]]}
        ways = [way([[100, -80], [100, 80]]), way([[0, -80], [0, 80]], bridge="yes"), way([[-100, -80], [-100, 80]], "path"), way([[-200, -80], [-200, 80]], "service", ford="yes"), way([[113, -80], [113, 80]], "footway")]
        plan = water.plan([brook, *ways], lambda x, y: sample(height, GRID, x, y))
        ground, level, wet = water.apply(water.Local(plan, GRID), height, GRID)
        row = GRID.index(0, 0)[0]
        dry = GRID.x()[~wet[int(row), :]]
        dry = dry[np.abs(dry) < 380]
        assert dry.min() == pytest.approx(92, abs=3) and dry.max() == pytest.approx(117, abs=3), "a pipe under the first road only"
        assert np.diff(dry).max() < 3, "no hole between a road and the footpath beside it"
        assert np.abs(ground - height)[:, np.abs(GRID.x() - 100) < 3.2][int(row) - 40:int(row) + 40].max() < 0.35
        sheet = water.surface(water.Local(plan, GRID), level, wet, None, GRID, (slice(64, 448), slice(64, 448)))
        middle = sheet["vertex"][sheet["index"]].reshape(-1, 3, 3).mean(1)[:, 0]
        assert not (np.abs(middle - 100) < 3).any() and (np.abs(middle) < 3).any()

    def test_a_road_crosses_a_pond_on_a_dam(self):
        ring = [[-60, -50], [60, -50], [60, 50], [-60, 50], [-60, -50]]
        pond = {"kind": "natural", "type": "water", "shape": "area", "tags": {"natural": "water"}, "points": ring}
        plan = water.plan([pond, way([[0, -90], [0, 90]]), way([[30, -90], [30, 90]], bridge="yes")], lambda x, y: np.full(np.shape(x), 40.0))
        _, _, wet = water.apply(water.Local(plan, GRID), np.full((GRID.size, GRID.size), 40.0, np.float32), GRID)
        across = wet[int(GRID.index(0, 0)[0])]
        assert len(plan["still"]) == 2 and not across[np.abs(GRID.x()) < 3].any() and across[np.abs(GRID.x() - 30) < 12].all()

    def test_a_lake_goes_on_in_the_next_square_with_its_colour(self):
        ring = [[-20, -90], [180, -90], [180, 90], [-20, 90], [-20, -90]]
        lake = {"kind": "natural", "type": "water", "shape": "area", "tags": {"natural": "water"}, "points": ring}
        plan = water.plan([lake], lambda x, y: np.where((np.abs(np.asarray(x) - 80) < 100) & (np.abs(y) < 90), 40.0, 42.0))
        assert plan["still"][0]["level"] == 40.0, "a level survey shows the surface itself"
        edges = []
        for middle in (0, 256):
            grid = Grid(512, 2.0, (middle, 0))
            x, y = np.meshgrid(grid.x() + middle, grid.y())
            ground, level, wet = water.apply(water.Local(plan, grid), np.full(x.shape, 42.0, np.float32), grid)
            reflect = np.stack([0.02 + x * 1e-4, 0.06 + y * 1e-4, 0.05 + 0 * x, 0 * x], 2)
            sheet = water.surface(water.Local(plan, grid), level, wet, None, grid, (slice(192, 320), slice(192, 320)), ground, reflect)
            edge = np.abs(sheet["vertex"][:, 0] - (128 - middle)) < 0.1
            edges.append(np.column_stack([sheet["vertex"][edge], sheet["tone"][edge]])[np.argsort(sheet["vertex"][edge, 2])][:, 1:])
        assert edges[0].shape == edges[1].shape and len(edges[0]) > 15 and np.abs(edges[0] - edges[1]).max() < 1e-3
        assert np.ptp(edges[0][:, 3]) > 0.005 and (edges[0][:, 5] == 0.5).all(), "it is small, so it is muddy"
        assert water.surface(water.Local(plan, grid), level, wet, None, grid, (slice(192, 320), slice(192, 320))).keys() == {"vertex", "foam", "flow", "index"}
''' + anchor)
b = b.replace("import json\n", "import json\nfrom types import SimpleNamespace\n", 1) if "from types import SimpleNamespace\n" not in b.split("GRID = ")[0] else b
b = b.replace("from worldgen.region import CELLS, SIDE, SPACING, Region, files\n", "from worldgen.region import CELLS, SIDE, SPACING, Region, build, files\n", 1)
b = b.replace("from worldgen.sources import houses_taiwan as survey\n", "from worldgen.sources import houses_taiwan as survey, osm\n", 1)

c = code.read_text(encoding="utf-8")
old, new = "_dice(round(x), round(y)), 0.02, frame=_frame(shape)[:3]", "_dice(round(shape.area), round(shape.length)), 0.02, frame=_frame(shape)[:3]"
assert c.count(old) == 1
c = c.replace(old, new).replace('''            x, y = shape.centroid.coords[0]
            if shape.within(edge):
                put(Piece(POURED, shape.buffer(1.0''', '''            if shape.within(edge):
                put(Piece(POURED, shape.buffer(1.0''')
if "apply" in sys.argv:
    walks.write_text(a, encoding="utf-8", newline="\n"), region.write_text(b, encoding="utf-8", newline="\n"), code.write_text(c, encoding="utf-8", newline="\n")
print("fits")
