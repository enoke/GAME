import json

import numpy as np
import pytest
from PIL import Image

from worldgen import colour
from worldgen.analysis import photo_colours
from worldgen.compose import drainage, ground, guess, planting
from worldgen.config import SCENES_DIR
from worldgen.geo import Grid
from worldgen.materials import INDEX, MATERIALS, neutral
from worldgen.sources import geology
from worldgen.sources import landcover as lc

GRID = Grid(256, 2.0)
SCENES = sorted(p.parent for p in SCENES_DIR.glob("*/control.u32"))


def flat(rgbn, size=GRID.size):
    return np.broadcast_to(np.array(rgbn, np.float32), (size, size, 4)).copy()


def lay(code, rgbn, height=None, features=()):
    height = np.zeros((GRID.size, GRID.size), np.float32) if height is None else height
    return ground.weights(height, GRID, np.full(height.shape, code, np.uint8), flat(rgbn), list(features))


def test_colour_round_trip():
    values = np.linspace(0, 1, 50, dtype=np.float32)
    assert np.allclose(colour.to_linear(colour.to_srgb(values)), values, atol=1e-4)


def test_neutral_texture_has_a_grey_average():
    picture = np.random.default_rng(1).uniform(0.2, 0.6, (64, 64, 3)) * [1.0, 0.7, 0.4]
    mean = colour.to_linear(neutral(picture) / 255).mean((0, 1))
    assert np.ptp(mean) < 0.01


@pytest.mark.parametrize("code, rgbn, expected", [
    (lc.GRASS, (0.06, 0.08, 0.04, 0.40), "grass"), (lc.TREE, (0.03, 0.04, 0.02, 0.25), "forest"), (lc.SNOW, (0.8, 0.8, 0.8, 0.7), "snow"),
    (lc.BARE, (0.45, 0.32, 0.18, 0.50), "sand"), (lc.BARE, (0.08, 0.075, 0.07, 0.09), "gravel"), (lc.MOSS, (0.08, 0.09, 0.05, 0.18), "moss")])
def test_flat_ground_follows_cover_and_colour(code, rgbn, expected):
    share = lay(code, rgbn)
    assert np.allclose(share.sum(0), 1, atol=1e-4)
    assert MATERIALS[int(share.mean((1, 2)).argmax())].key == expected


def test_cliffs_become_rock():
    x = np.tile(np.arange(GRID.size, dtype=np.float32) * 2.0, (GRID.size, 1))
    assert lay(lc.GRASS, (0.06, 0.08, 0.04, 0.40), x * np.tan(np.radians(68)))[INDEX["rock"]].mean() > 0.9
    assert lay(lc.GRASS, (0.06, 0.08, 0.04, 0.40), x * np.tan(np.radians(15)))[INDEX["rock"]].max() < 0.05


def test_paths_and_streams_are_drawn():
    path = {"kind": "highway", "type": "path", "shape": "line", "tags": {}, "points": [[-200, 100], [200, 100]]}
    stream = {"kind": "waterway", "type": "stream", "shape": "line", "tags": {"width": "6"}, "points": [[-200, -100], [200, -100]]}
    share = lay(lc.GRASS, (0.06, 0.08, 0.04, 0.40), features=[path, stream])
    row, col = (int(v) for v in GRID.index(0, 100))
    assert share[INDEX["path"], row, col] > 0.4
    row, col = (int(v) for v in GRID.index(0, -100))
    assert share[INDEX["gravel"], row, col] > 0.6


def test_control_map_bits():
    share = np.zeros((len(MATERIALS), 1, 2), np.float32)
    share[3, 0], share[7, 0] = [0.75, 0.2], [0.25, 0.8]
    packed = ground.control_map(share)
    assert list(packed[0] >> 27) == [3, 7] and list((packed[0] >> 22) & 31) == [7, 3]
    assert list((packed[0] >> 14) & 255) == [64, 51] and not (packed & 0x3FFF).any()


def test_palette_without_any_evidence_uses_defaults():
    share = lay(lc.GRASS, (0.06, 0.08, 0.04, 0.40))
    table = ground.palette(share, np.full((GRID.size, GRID.size, 4), np.nan, np.float32), {})
    assert all(m["confidence"] == "低" for m in table)
    assert np.allclose(table[INDEX["grass"]]["rgb"], MATERIALS[INDEX["grass"]].albedo, atol=1e-3)


def test_haze_is_removed_but_a_bright_roof_is_not():
    picture = flat((0.08, 0.08, 0.05, 0.35))
    picture[40:140, 40:140] = (0.3, 0.33, 0.34, 0.45)
    picture[200:204, 200:204] = (0.5, 0.5, 0.5, 0.5)
    cleaned = ground.clear_haze(picture, np.full(picture.shape[:2], lc.GRASS, np.uint8))
    assert np.isnan(cleaned[60:120, 60:120]).all() and np.isfinite(cleaned[200:204, 200:204]).all() and np.isfinite(cleaned[230:, :30]).all()


def test_stream_follows_the_valley():
    size, y = 512, np.arange(512, dtype=np.float32)[:, None]
    x = np.arange(size, dtype=np.float32)[None, :] - 256
    lines = drainage.streams(np.abs(x) * 0.8 + (size - y) * 0.2, Grid(size, 4.0), step=2)
    longest = max(lines, key=lambda l: len(l["points"]))
    points = np.array(longest["points"])
    assert np.abs(points[len(points) // 2:, 0]).max() < 30 and np.ptp(points[:, 1]) > 800


def test_photos_decide_the_cover_when_there_is_no_map():
    share, origin = guess.shares({"used": 12, "seen": {"tree": 0.4, "grass": 0.1, "earth": 0.0}}, 24)
    assert origin == "photos" and share[lc.TREE] == pytest.approx(0.8)
    height = np.random.default_rng(2).normal(500, 2, (256, 256)).astype(np.float32)
    assert 0.6 < (guess.cover(height, GRID, 24, share) == lc.TREE).mean() < 0.95
    assert guess.shares(None, 24)[1] == "climate"


def test_photo_filters():
    grey = Image.fromarray(np.random.default_rng(3).integers(0, 255, (60, 60, 1), np.uint8).repeat(3, 2))
    assert photo_colours.colourless(grey)
    green = np.zeros((60, 60, 3), np.uint8)
    green[..., 1] = 120
    assert not photo_colours.colourless(Image.fromarray(green))
    summary = photo_colours.summarise([{"grass": {"rgb": np.array([0.08, 0.1, 0.03])}}] * 4 + [{"rock": {"rgb": np.array([0.1, 0.1, 0.1])}}])
    assert summary["grass"]["red_green"] == pytest.approx(0.8, abs=0.01) and "rock" not in summary


def test_stone_takes_its_colour_from_the_photographs():
    # Left a grey wall, right a green slope, which the labels both call a mountain.
    image = np.zeros((128, 128, 3), np.float32)
    image[:, :64], image[:, 64:] = colour.to_srgb(np.array([0.11, 0.10, 0.10])), colour.to_srgb(np.array([0.07, 0.10, 0.03]))
    masks = {name: np.zeros((128, 128), bool) for name in ("mountain", "rock", "earth")} | {"mountain": np.ones((128, 128), bool)}
    seen = photo_colours.measure(Image.fromarray((image * 255).astype(np.uint8)), masks)
    assert seen["stone"]["share"] == pytest.approx(0.5) and seen["stone"]["rgb"][2] / seen["stone"]["rgb"][1] == pytest.approx(1.0, abs=0.05)
    share = np.zeros((len(MATERIALS), GRID.size, GRID.size), np.float32)
    share[INDEX["rock"]] = 1
    brown = flat([0.12, 0.10, 0.06, 0.12])
    before, after = (next(m for m in ground.palette(share, brown, photos) if m["key"] == "rock")["rgb"] for photos in ({}, photo_colours.summarise([seen] * 12)))
    assert before[2] / before[1] < 0.65 and after[2] / after[1] > 0.90


@pytest.mark.parametrize("words, metres", [(["Slate Formation"], 0.14), (["Sediment", "Limestone"], 0.50), (["Alluvium", "Basalt flows"], 0.0), ([], 0.0)])
def test_the_geological_map_tells_how_rock_splits(words, metres):
    assert geology.thickness([{"name": word, "lith": "sedimentary" if word == "Sediment" else ""} for word in words]) == metres


@pytest.mark.parametrize("folder", SCENES, ids=lambda p: p.name)
def test_ground_of_built_scenes(folder):
    info = json.loads((folder / "scene.json").read_text("utf-8"))
    control = np.fromfile(folder / "control.u32", "<u4")
    assert control.size == info["near"]["size"] ** 2 and (control >> 27).max() < len(MATERIALS) and ((control >> 22) & 31).max() < len(MATERIALS)
    assert Image.open(folder / "tint.png").size == (info["near"]["size"],) * 2 and Image.open(folder / "far_colour.png").size == (info["far"]["size"],) * 2
    # New materials are added at the end, so packages from before still fit.
    keys = [m["key"] for m in info["ground"]["materials"]]
    assert len(keys) >= 10 and keys == [m.key for m in MATERIALS][:len(keys)]
    assert sum(m["share"] for m in info["ground"]["materials"]) == pytest.approx(1, abs=0.01)
    assert (folder / "report.html").stat().st_size > 20_000


def test_paths_are_level_across_and_even_along():
    from worldgen.compose.terrain import lay_paths, sample, slope_degrees

    grid = Grid(512, 2.0)
    x = np.tile(grid.x().astype(np.float32), (512, 1))
    height = x * 0.8 + np.random.default_rng(4).normal(0, 0.4, x.shape).astype(np.float32)
    path = {"kind": "highway", "type": "path", "shape": "line", "tags": {}, "points": [[0, -250], [0, 250]]}
    done = lay_paths(height, grid, [path])
    along = np.arange(-200, 200, 5.0)
    across = np.abs(sample(done, grid, along * 0 + 1, along) - sample(done, grid, along * 0 - 1, along))
    assert across.max() < 0.35 < np.abs(sample(height, grid, along * 0 + 1, along) - sample(height, grid, along * 0 - 1, along)).mean()
    assert np.array_equal(done[:, :100], height[:, :100])


def test_only_steep_ground_gets_extra_relief():
    from worldgen.compose.terrain import roughen

    x = np.tile(np.arange(256, dtype=np.float32) * 2.0, (256, 1))
    assert np.abs(roughen(x, GRID, 20.0) - x).std() > 0.3 and np.abs(roughen(x * 0, GRID, 20.0)).max() < 0.4


def test_relation_borders_are_joined_in_any_order():
    from worldgen.sources.osm import _join

    node = lambda x, y: {"lat": y, "lon": x}
    a, b, c, d = node(0, 0), node(1, 0), node(1, 1), node(0, 1)
    rings = _join([[a, b], [d, c], [b, c], [a, d], [node(5, 5), node(6, 6)]])
    closed = [r for r in rings if r[0] == r[-1]]
    assert len(closed) == 1 and len(closed[0]) == 5 and len(rings) == 2


def test_islands_stay_out_of_an_area():
    ring = lambda r: [[-r, -r], [r, -r], [r, r], [-r, r], [-r, -r]]
    area = {"kind": "natural", "type": "sand", "shape": "area", "tags": {}, "points": ring(150), "holes": [ring(50)]}
    share = lay(lc.GRASS, (0.06, 0.08, 0.04, 0.40), features=[area])[INDEX["sand"]]
    middle = [int(v) for v in GRID.index(0, 0)]
    beside = [int(v) for v in GRID.index(100, 0)]
    assert share[middle[0], middle[1]] < 0.05 and share[beside[0], beside[1]] > 0.8


def test_unseen_path_follows_the_dark_gravel_around_it():
    share = np.zeros((ground.COUNT, GRID.size, GRID.size), np.float32)
    share[ground.INDEX["gravel"]] = 1
    reflect = np.full((GRID.size, GRID.size, 4), 0.05, np.float32)
    table = {m["key"]: m for m in ground.palette(share, reflect, {})}
    usual = {m.key: m.albedo for m in ground.MATERIALS}
    assert table["path"]["rgb"][1] < 0.6 * usual["path"][1]
    assert table["grass"]["rgb"][1] == pytest.approx(usual["grass"][1], abs=0.01)  # plants are not kin of gravel


def test_every_material_has_a_colour_in_the_report():
    from worldgen.compose.package import CHART

    assert len(CHART) == len(MATERIALS)


def test_flat_fields_are_paddies_where_rice_grows():
    height = np.zeros((GRID.size, GRID.size), np.float32)
    height[:, 128:] = np.arange(128) * 1.0  # 27 degrees
    cover, light = np.full(height.shape, lc.CROP, np.uint8), flat((0.06, 0.08, 0.04, 0.40))
    share = ground.weights(height, GRID, cover, light, [], rice=ground.rice_grows(24.8, 121.0))
    assert share[INDEX["paddy"], 100, 20:100].min() > 0.9 and share[INDEX["paddy"], 100, 160:240].max() < 0.1
    assert not ground.weights(height, GRID, cover, light, [], rice=ground.rice_grows(46.6, 8.0))[INDEX["paddy"]].any()


def test_lanes_and_parking_places_are_hard_where_people_live():
    ring = lambda x, r: [[x - r, -r], [x + r, -r], [x + r, r], [x - r, r], [x - r, -r]]
    lot = lambda x, tags: {"kind": "amenity", "type": "parking", "shape": "area", "tags": tags, "points": ring(x, 15)}
    lane = {"kind": "highway", "type": "service", "shape": "line", "tags": {}, "points": [[-200, 60], [200, 60]]}
    cover = np.full((GRID.size, GRID.size), lc.GRASS, np.uint8)
    cover[90:160, 20:90] = lc.BUILT
    share = ground.weights(np.zeros(cover.shape, np.float32), GRID, cover, flat((0.06, 0.08, 0.04, 0.40)), [lot(-140, {}), lot(150, {}), lot(60, {"surface": "asphalt"}), lane])
    at = lambda key, x, y: share[(INDEX[key], *(int(v) for v in GRID.index(x, y)))]
    assert at("asphalt", -140, 0) > 0.7 and at("gravel", 150, 0) > 0.7 and at("asphalt", 60, 0) > 0.7
    assert at("asphalt", -140, 60) > 0.7 and at("path", 150, 60) > 0.7


def test_ground_is_wet_beside_water_and_in_hollows():
    height = np.zeros((GRID.size, GRID.size), np.float32)
    height[:, 140:] = 3.0
    height[60:70, 30:40] = -1.5
    wet = np.zeros(height.shape, bool)
    wet[:, 120:130] = True
    damp = ground.dampness(height, GRID, wet, np.where(wet, -0.2, -np.inf))
    assert damp[200, 118] > 0.6 and damp[200, 141] < 0.1 and damp[200, 20] < 0.05 and damp[65, 35] > 0.2


def test_stones_lie_under_water():
    share = np.zeros((ground.COUNT, 32, 32), np.float32)
    share[INDEX["forest"]] = 1
    wet = np.zeros((32, 32), bool)
    wet[10:20, 10:20] = True
    ground.bed(share, wet)
    assert np.allclose(share.sum(0), 1) and share[INDEX["gravel"], 15, 15] > 0.95 and share[INDEX["forest"], 2, 2] == 1


def test_canopy_opens_meadows_in_woods_and_shades_the_ground_below_single_trees():
    n = GRID.size
    height, light = np.zeros((n, n), np.float32), flat((0.04, 0.09, 0.03, 0.45))
    leaves = np.full((n, n), 9.0, np.float32)
    leaves[: n // 2] = 0
    share = ground.weights(height, GRID, np.full((n, n), lc.TREE, np.uint8), light, [], leaves=leaves)
    assert share[INDEX["forest"], : n // 2 - 8].max() < 0.05 and share[INDEX["grass"], : n // 2 - 8].mean() > 0.6
    assert share[INDEX["forest"], n // 2 + 8 :].mean() > 0.8
    share = ground.weights(height, GRID, np.full((n, n), lc.GRASS, np.uint8), light, [], leaves=leaves)
    assert share[INDEX["forest"], : n // 2 - 8].max() < 0.05 and share[INDEX["forest"], n // 2 + 8 :].mean() > 0.5


def test_meadows_reach_down_to_a_lake():
    n = GRID.size
    cover = np.full((n, n), lc.GRASS, np.uint8)
    cover[80:160, 80:160] = lc.WATER
    lakes = np.zeros((n, n), bool)
    lakes[88:152, 88:152] = True
    share = ground.weights(np.zeros((n, n), np.float32), GRID, cover, flat((0.04, 0.09, 0.03, 0.45)), [], lakes=lakes)
    ground.bed(share, lakes, "soil")
    assert share[INDEX["gravel"]].max() < 0.05 and share[INDEX["grass"], 84, 120] > 0.8 and share[INDEX["soil"], 120, 120] > 0.95


def test_trees_beside_a_road_do_not_stand_in_the_tar():
    n = GRID.size
    way = {"kind": "highway", "type": "service", "shape": "line", "tags": {"surface": "asphalt", "width": "8"}, "points": [(-200.0, 0.0), (200.0, 0.0)]}
    row = {"kind": "natural", "type": "tree_row", "shape": "line", "tags": {}, "points": [(-100.0, 4.0), (100.0, 4.0)]}
    plain, green = (ground.weights(np.zeros((n, n), np.float32), GRID, np.full((n, n), lc.GRASS, np.uint8), flat((0.04, 0.09, 0.03, 0.45)), items) for items in ([way], [way, row]))
    r, c = (int(round(float(v))) for v in GRID.index(0.0, 4.0))
    assert plain[INDEX["asphalt"], r, c] > 0.4 and green[INDEX["asphalt"], r, c] < 0.15 and np.allclose(green.sum(0), 1, atol=1e-5)


def test_the_paint_below_a_floor_of_a_landmark_stays_inside_it():
    floor = lambda x0, y0, x1, y1: {"kind": "highway", "type": "pedestrian", "shape": "area", "points": [(x0, y0), (x1, y0), (x1, y1), (x0, y1), (x0, y0)], "tags": {"highway": "pedestrian", ground.OWN: "x"}}
    marks = ground._draw([floor(-40, -40, 40, 40), floor(60, 60, 63, 120)], GRID)  # the second is too narrow to be painted
    x, y = np.meshgrid(GRID.x(), GRID.y())
    outside = np.maximum(np.abs(x), np.abs(y)) > 41
    assert marks["floor"][outside].max() < 0.1 and marks["floor"][np.maximum(np.abs(x), np.abs(y)) < 34].min() > 0.95


def test_above_the_tree_line_lie_stones_and_no_leaves():
    line = planting.tree_line(23.5, 121.0)
    assert 3500 < line < 3800 and 2300 < planting.tree_line(35.4, 138.7) < 2700 and planting.tree_line(66.5, 100.5) > 2000
    grid = Grid(64, 2.0)
    cover, green = np.full((64, 64), lc.TREE, np.uint8), np.dstack([np.full((64, 64), v, np.float32) for v in (0.03, 0.04, 0.02, 0.24)])
    wood = {"kind": "natural", "type": "wood", "shape": "area", "tags": {}, "points": [[-60, -60], [60, -60], [60, 60], [-60, 60], [-60, -60]]}  # the whole mountain, as maps have it
    level = lambda metres: ground.weights(np.full((64, 64), metres, np.float32), grid, cover, green, [wood], tree_line=line)[:, 32, 32]
    assert level(line - 300)[INDEX["forest"]] > 0.8 and level(line + 300)[INDEX["scree"]] > 0.6 and level(line + 300)[INDEX["forest"]] < 0.05


def test_a_wide_yard_of_a_school_is_paved_and_a_strip_at_a_wall_is_lawn():
    ring = lambda west, south, east, north: [[west, south], [east, south], [east, north], [west, north], [west, south]]
    school = {"kind": "amenity", "type": "school", "shape": "area", "tags": {}, "points": ring(-150, -150, 150, 150)}
    house = {"kind": "building", "type": "school", "shape": "area", "tags": {}, "points": ring(-60, -20, 60, 20)}
    picture = np.broadcast_to(np.array((0.05, 0.08, 0.04, 0.40), np.float32), (256, 256, 4)).copy()
    x, y = GRID.x()[None, :], GRID.y()[:, None]
    picture[(np.abs(x) < 66) & (np.abs(y) < 26) | (np.abs(x) < 40) & (y > 20) & (y < 70)] = (0.2, 0.2, 0.19, 0.21)  # grey: the house, a strip of 6 m around it, and a yard
    share = ground.weights(np.zeros((256, 256), np.float32), GRID, np.full((256, 256), lc.BUILT, np.uint8), picture, [school, house])
    here = lambda name, x, y: float(share[INDEX[name]][tuple(int(round(float(v))) for v in GRID.index(x, y))])
    assert here("paving", 0, 45) > 0.9 and here("paving", 50, 23) < 0.15 and here("lawn", 50, 23) > 0.6 and here("lawn", 100, 100) > 0.9


def test_thin_green_beside_the_houses_of_a_school_is_lawn_and_no_heath():
    school = {"kind": "amenity", "type": "university", "shape": "area", "tags": {}, "points": [[-150, -150], [0, -150], [0, 150], [-150, 150], [-150, -150]]}
    for code in (lc.GRASS, lc.TREE):
        share = lay(code, (0.09, 0.11, 0.07, 0.24), features=[school])
        assert share[INDEX["lawn"]][128, 90] > 0.85 and share[INDEX["lawn"]][128, 160] < 0.1


def test_the_lawn_of_a_park_goes_on_under_pines_but_not_under_camphors():
    park = {"kind": "leisure", "type": "park", "shape": "area", "tags": {}, "points": [[-200, -200], [200, -200], [200, 200], [-200, 200], [-200, -200]]}
    x, y = (v.ravel() for v in np.meshgrid(np.arange(-60, 61, 6.0), np.arange(-40, 41, 6.0)))
    wood = lambda kind: {"x": x, "y": y, "kind": np.full(len(x), planting.NAMES.index(kind)), "height": np.full(len(x), 14.0)}
    lawn = {}
    for kind in ("pine", "camphor"):
        share = np.zeros((len(MATERIALS), 256, 256), np.float32)
        share[INDEX["forest"]] = 1
        ground.under_crowns(share, wood(kind), GRID, [park])
        lawn[kind] = share[INDEX["lawn"]][118:138, 108:148].mean()
        assert np.allclose(share.sum(0), 1, atol=1e-4)
    assert lawn["pine"] > 0.6 and lawn["camphor"] < 0.01


def test_grass_grows_under_the_trees_between_the_houses_of_a_school():
    school = {"kind": "amenity", "type": "university", "shape": "area", "tags": {}, "points": [[-200, -200], [200, -200], [200, 200], [-200, 200], [-200, -200]]}
    path = {"kind": "highway", "type": "footway", "shape": "line", "tags": {}, "points": [[-200, 0], [200, 0]]}
    x, y = (v.ravel() for v in np.meshgrid(np.arange(-60, 61, 6.0), np.arange(-80, 81, 6.0)))
    wood = {"x": x, "y": y, "kind": np.full(len(x), planting.NAMES.index("camphor")), "height": np.full(len(x), 12.0)}
    lawn = []
    for height in (np.zeros((256, 256), np.float32), np.broadcast_to(GRID.x()[None, :] * 0.6, (256, 256)).astype(np.float32)):
        share = np.zeros((len(MATERIALS), 256, 256), np.float32)
        share[INDEX["forest"]] = 1
        ground.under_crowns(share, wood, GRID, [school, path], height)
        assert np.allclose(share.sum(0), 1, atol=1e-4)
        lawn.append([float(share[INDEX["lawn"]][rows, 108:148].mean()) for rows in (slice(124, 132), slice(92, 98))])  # beside the path, and 65 m from it
    assert 0.4 < lawn[0][0] < 0.9 and lawn[0][1] < 0.05 and max(lawn[1]) < 0.05
