import re
from pathlib import Path

import numpy as np
import pytest
import shapely

from worldgen.compose import planting
from worldgen.geo import Grid
from worldgen.materials import INDEX, MATERIALS
from worldgen.plants.growth import KINDS, NAMES
from worldgen.sources import landcover as lc

GRID = Grid(256, 2.0)
SIDE = GRID.size
TAIWAN, ICELAND = (24.8, 121.0), (63.5, -19.5)


def crowns(spots, tall=16.0, wide=4.0):
    """A map of leaves with round crowns at x, y."""
    column, row = np.meshgrid(np.arange(SIDE), np.arange(SIDE))
    leaves = np.zeros((SIDE, SIDE), np.float32)
    for x, y in spots:
        r, c = GRID.index(np.array([x]), np.array([y]))
        leaves = np.maximum(leaves, tall * np.sqrt(np.clip(1 - ((row - r) ** 2 + (column - c) ** 2) * GRID.spacing**2 / wide**2, 0, 1)))
    return leaves.astype(np.float32)


def plant(leaves=None, cover=lc.GRASS, where=TAIWAN, material="grass", height=0.0, features=(), houses=None, **more):
    share = np.zeros((len(MATERIALS), SIDE, SIDE), np.float32)
    share[INDEX[material]] = 1
    solid = np.zeros((SIDE, SIDE), bool) if houses is None else houses
    light = np.broadcast_to(np.array([0.05, 0.07, 0.04, 0.35], np.float32), (SIDE, SIDE, 4)).copy()
    return planting.scatter(np.full((SIDE, SIDE), height, np.float32), GRID, share, np.full((SIDE, SIDE), cover, np.uint8), light, list(features), solid, where[0], lon=where[1], leaves=leaves, houses=houses, **more)


def names(trees):
    return {NAMES[k] for k in np.unique(trees["kind"])}


def test_every_crown_on_the_map_becomes_one_tree_of_its_height():
    spots = np.array([(-120, 40), (-60, -90), (10, 10), (90, 130), (150, -150)], float)
    trees = plant(crowns(spots))
    big = trees["height"] > 8
    assert big.sum() == len(spots)
    away = np.hypot(trees["x"][big][:, None] - spots[:, 0], trees["y"][big][:, None] - spots[:, 1]).min(0)
    assert away.max() < 3 and np.abs(trees["height"][big] - 17).max() < 5


def test_open_heath_stays_bare():
    assert len(plant(cover=lc.MOSS, material="moss", where=ICELAND)["x"]) == 0


def test_no_tree_in_a_house_or_on_asphalt():
    houses = np.zeros((SIDE, SIDE), bool)
    houses[100:140, 100:140] = True
    trees = plant(np.full((SIDE, SIDE), 12.0, np.float32), cover=lc.TREE, material="forest", houses=houses)
    row, column = (np.rint(v).astype(int) for v in GRID.index(trees["x"], trees["y"]))
    assert len(trees["x"]) > 500 and not houses[row, column].any()
    assert len(plant(np.full((SIDE, SIDE), 12.0, np.float32), material="asphalt")["x"]) == 0


@pytest.mark.parametrize("where, height, expected, never", [
    (TAIWAN, 60, {"acacia", "camphor", "broadleaf"}, {"fir", "birch", "larch", "hemlock"}),
    (TAIWAN, 3000, {"hemlock", "fir"}, {"camphor", "banyan", "acacia", "betel"}),
    (ICELAND, 50, {"birch"}, {"camphor", "column_cypress", "cedar", "bamboo"})])
def test_woods_hold_the_trees_of_their_climate(where, height, expected, never):
    found = names(plant(np.random.default_rng(2).uniform(6, 18, (SIDE, SIDE)).astype(np.float32), cover=lc.TREE, material="forest", where=where, height=height))
    assert expected <= found and not never & found


def test_named_trees_and_hedges_of_the_map():
    features = [{"kind": "natural", "type": "tree", "shape": "point", "points": [(20.0, 30.0)], "tags": {"species:zh": "榕樹", "height": "14"}},
                {"kind": "barrier", "type": "hedge", "shape": "line", "points": [(-100.0, 0.0), (-80.0, 0.0)], "tags": {}}]
    trees = plant(np.zeros((SIDE, SIDE), np.float32), features=features)
    banyan = trees["kind"] == NAMES.index("banyan")
    assert banyan.sum() == 1 and trees["height"][banyan][0] == pytest.approx(14)
    hedge = trees["kind"] == NAMES.index("hedge")
    assert 18 <= hedge.sum() <= 22 and np.allclose(np.sin(trees["turn"][hedge]), 0, atol=0.05)


def test_a_record_keeps_what_the_game_needs():
    trees = plant(np.full((SIDE, SIDE), 12.0, np.float32), cover=lc.TREE, material="forest")
    parts = planting.tiles(trees, planting.TILE / 2)  # a terrain is at least one tile wide
    assert sum(p["count"] for p in parts) == len(trees["x"])
    records = np.concatenate([p["records"] for p in parts])
    assert planting.RECORD.itemsize == 12 and records["look"].max() < 2 * len(KINDS)
    assert np.isclose(np.sort((records["size"] / 255.0) ** 2 * planting.TALLEST).max(), trees["height"].max(), atol=0.3)
    assert records["crowd"].mean() > 100  # deep in a wood


def test_a_wood_consists_of_the_trees_that_the_map_names():
    ring = [[-200, -200], [0, -200], [0, 200], [-200, 200], [-200, -200]]
    leaves = np.full((SIDE, SIDE), 12.0, np.float32)
    grove = {"kind": "landuse", "type": "forest", "shape": "area", "points": ring, "tags": {"name": "松林", "leaf_type": "needleleaved", "height": "20"}}
    trees = plant(leaves, cover=lc.TREE, material="forest", features=[grove])
    big = trees["height"] > 5
    inside = (trees["x"] > -195) & (trees["x"] < -5) & (np.abs(trees["y"]) < 195)
    pines = trees["kind"] == NAMES.index("pine")
    assert pines[big & inside].mean() > 0.75 and pines[big & ~inside].mean() < 0.2
    assert np.median(trees["height"][big & inside]) > 15 > np.median(trees["height"][big & ~inside])


def test_no_trunk_stands_on_a_road():
    road = {"kind": "highway", "type": "residential", "shape": "line", "points": [[-210.0, -150.0], [0.0, 13.0], [210.0, 40.0]], "tags": {"lanes": "2"}}
    row = {"kind": "natural", "type": "tree_row", "shape": "line", "points": [[-100.0, -100.0], [100.0, 100.0]], "tags": {}}
    trees = plant(np.full((SIDE, SIDE), 9.0, np.float32), cover=lc.TREE, material="forest", features=[road, row])
    away = shapely.distance(shapely.LineString(road["points"]), shapely.points(trees["x"], trees["y"]))
    assert len(away) > 1000 and away.min() > 4.1 + 0.75


def test_no_trunk_stands_on_a_footpath():
    path = shapely.LineString([[-90, 5], [90, 5]]).buffer(1.2, cap_style="flat")
    spots = [(-60.0, 5.0), (-30.0, 5.8), (0.0, 7.0), (40.0, 5.0)]
    usual, kept = (plant(crowns(spots), paths=paths) for paths in ((), [path]))
    inside = lambda trees: int(shapely.contains_xy(path, trees["x"], trees["y"]).sum())
    assert inside(usual) and not inside(kept) and len(kept["x"]) >= len(usual["x"]) - 1


@pytest.mark.parametrize("outlined", [True, False])
def test_no_leaves_hang_before_the_face_on_a_footpath(outlined):
    trail = {"kind": "highway", "type": "footway", "shape": "line", "points": [[-200.0, 5.0], [200.0, 5.0]], "tags": {}}  # a mountain path has no outline of its own
    path = shapely.LineString(trail["points"]).buffer(1.0, cap_style="flat")
    trees = plant(np.full((SIDE, SIDE), 6.0, np.float32), cover=lc.TREE, material="forest", where=ICELAND, paths=[path] * outlined, features=[trail] * (not outlined))
    kinds = [KINDS[NAMES[k]] for k in trees["kind"]]
    low = np.array([kind.clear for kind in kinds]) * trees["height"] < 1.6
    reach = np.array([kind.width for kind in kinds]) * trees["height"] / 2
    away = shapely.distance(path, shapely.points(trees["x"], trees["y"]))
    assert low.sum() > 1000 and (away >= np.minimum(reach - 0.2, 1.75))[low].all()


def test_the_first_picture_of_a_scene_is_not_full_of_leaves():
    leaves = np.full((SIDE, SIDE), 9.0, np.float32)
    trees = plant(leaves, cover=lc.TREE, material="forest", start=(20.0, -30.0, 90.0))
    east, north = trees["x"] - 20, trees["y"] + 30
    away = np.hypot(east, north)
    assert away.min() > 10
    assert not ((away < 30) & (np.abs(north) < 0.6 * east)).any()
    assert ((away < 30) & (east < 0)).any()  # what stands behind the visitor stays


SQUARE = np.array([(-20.0, -14.0), (20.0, -14.0), (20.0, 14.0), (-20.0, 14.0), (-20.0, -14.0)])


def test_no_tree_stands_in_a_house_whose_model_is_not_loaded():
    house = {"kind": "building", "type": "yes", "shape": "area", "points": (SQUARE + (60, 0)).tolist(), "tags": {"worldgen:model": "nthu"}}
    floor = {"kind": "worldgen", "type": "base", "shape": "area", "points": (SQUARE - (60, 0)).tolist(), "tags": {"worldgen:base": 0.0}}  # from the survey, no building of the map
    trees = plant(np.full((SIDE, SIDE), 9.0, np.float32), cover=lc.TREE, material="forest", features=[house, floor], rooms=[SQUARE + (60, 80)],
                  chosen=[{"x": 60.0, "y": 0.0, "species": "banyan", "height": 9.0}, {"x": 0.0, "y": 0.0, "species": "banyan", "height": 9.0}])
    away = lambda middle: np.maximum(np.abs(trees["x"] - middle) - 20, np.abs(trees["y"]) - 14)
    assert not ((np.abs(trees["x"] - 60) < 20) & (np.abs(trees["y"] - 80) < 14)).any()
    for middle in (60, -60):
        assert away(middle).min() > 0
        assert (away(middle) < 12).sum() > 5  # the wood goes on beside the house
    assert (np.hypot(trees["x"], trees["y"]) < 0.1).any()  # what a landmark asks for outside a house stays


def test_planting_stops_at_a_tree_in_a_house(monkeypatch):
    monkeypatch.setattr(planting, "covered", lambda homes, grid, margin: np.zeros((SIDE, SIDE), bool))
    monkeypatch.setattr(planting, "_walls", lambda homes, grid, houses: np.full((SIDE, SIDE), 1e3))
    house = {"kind": "building", "type": "yes", "shape": "area", "points": SQUARE.tolist(), "tags": {}}
    with pytest.raises(ValueError, match="inside houses"):
        plant(np.full((SIDE, SIDE), 9.0, np.float32), cover=lc.TREE, material="forest", features=[house])


def test_only_clipped_plants_stand_before_a_door():
    sight = {"kind": "worldgen", "type": "sight", "shape": "area", "points": SQUARE.tolist(), "tags": {}}
    asked = [{"x": x, "y": 0.0, "species": name, "height": 6.0} for x, name in ((-10.0, "banyan"), (10.0, "juniper"), (40.0, "banyan"))]
    trees = plant(np.full((SIDE, SIDE), 9.0, np.float32), cover=lc.TREE, material="forest", features=[sight], chosen=asked)
    before = (np.abs(trees["x"]) < 20) & (np.abs(trees["y"]) < 14)
    assert [NAMES[k] for k in trees["kind"][before]] == ["juniper"]
    assert (np.hypot(trees["x"] - 40, trees["y"]) < 0.1).any()


def test_a_tree_alone_in_a_lawn_has_a_trunk_and_a_high_crown():
    spots = [(x, y) for x in range(-200, 201, 25) for y in range(-200, 201, 25)]
    lawn = {"kind": "leisure", "type": "park", "shape": "area", "points": [(-250, -250), (250, -250), (250, 250), (-250, 250)], "tags": {}}
    mown, wild = (plant(crowns(spots, tall=3.6, wide=3.0), features=features) for features in ([lawn], []))
    high = lambda trees: np.median(trees["height"])
    clear = lambda trees: np.mean([KINDS[NAMES[k]].clear for k in trees["kind"]])
    assert high(mown) > 6 > 4.5 > high(wild)
    assert clear(mown) > 0.28 > clear(wild)


def test_a_wood_on_a_slope_hides_its_floor_and_has_no_hole_where_only_the_map_of_leaves_has_one():
    slope = 60 + np.arange(SIDE)[:, None] * np.ones(SIDE) * 0.9
    leaves = np.random.default_rng(3).uniform(13, 16, (SIDE, SIDE)).astype(np.float32)
    leaves[100:122, 100:122] = 0
    trees = plant(leaves, cover=lc.TREE, material="forest", height=slope)
    inside = (np.abs(trees["x"]) < 200) & (np.abs(trees["y"]) < 200)
    x, y, reach = trees["x"], trees["y"], np.array([KINDS[n].width for n in NAMES])[trees["kind"]] * trees["height"] / 2
    spots = np.random.default_rng(4).uniform(-190, 190, (1500, 2))
    covered = [(np.hypot(x - a, y - b) < reach * 1.1).any() for a, b in spots]
    assert inside.sum() > 500 and np.mean(covered) > 0.88
    row, column = GRID.index(x, y)
    hole = (row > 104) & (row < 118) & (column > 104) & (column < 118)
    assert trees["height"][hole].max() > 9


def test_creeping_juniper_covers_the_slopes_above_the_last_trees():
    slope = 3650 + np.arange(SIDE)[:, None] * np.ones(SIDE) * 0.9
    bare = np.zeros((SIDE, SIDE), np.float32)
    trees = plant(bare, cover=lc.TREE, height=slope)
    creeping = trees["kind"] == NAMES.index("creeper")
    assert creeping.sum() > 5000 and trees["height"][creeping].max() < 4.5 and np.median(trees["height"]) < 1.6
    assert (plant(bare, cover=lc.GRASS, height=slope)["kind"] == NAMES.index("creeper")).sum() < 100  # dwarf bamboo
    assert "creeper" not in names(plant(bare, cover=lc.TREE, height=slope - 1200))


def test_nothing_grows_where_the_tide_comes_in():
    east = np.arange(SIDE) * np.ones((SIDE, 1))
    height = np.where(east < 100, -0.5, np.where(east < 180, 1.0, np.where(east < 184, 4.0, 1.0)))  # sea, mud, dike, fields
    trees = plant(np.full((SIDE, SIDE), 9.0, np.float32), cover=np.where(east < 100, lc.WATER, lc.TREE), height=height)
    column = GRID.index(trees["x"], trees["y"])[1]
    assert not ((column > 112) & (column < 168)).any() and (column > 190).sum() > 100


def test_the_game_has_room_for_every_kind():
    game = Path(__file__).parents[1] / "godot"
    looks = 2 * len(KINDS)
    assert looks <= int(re.search(r"frames\[(\d+)\]", (game / "shaders/plant_far.gdshader").read_text("utf-8")).group(1))
    assert looks * 4 <= int(re.search(r"PLOTS := (\d+)", (game / "scripts/trees.gd").read_text("utf-8")).group(1))


def test_groves_on_mown_ground_are_open_below():
    leaves = np.random.default_rng(5).uniform(11, 14, (SIDE, SIDE)).astype(np.float32)
    leaves[:, 120:136] = 0  # an aisle, so that there is an edge
    park = {"kind": "leisure", "type": "park", "shape": "area", "points": [[-260, -260], [260, -260], [260, 260], [-260, 260], [-260, -260]], "tags": {}}
    low = [np.isin(plant(leaves, cover=lc.TREE, material="forest", features=f)["kind"], [NAMES.index(n) for n in ("bush", "shrub", "tree_fern")]).sum() for f in ([], [park])]
    assert low[1] < 0.45 * low[0]


def test_neighbours_plant_the_same_trees():
    """Two squares of a region that overlap see one wood, with the same trees in it, down to the bushes."""
    def grown(east, known):
        grid = Grid(SIDE, 2.0, (east, 0.0))
        x, y = np.meshgrid(grid.x() + east, grid.y())
        share = np.zeros((len(MATERIALS), SIDE, SIDE), np.float32)
        share[INDEX["forest"]] = np.sin(x / 40) * np.sin(y / 55) > -0.2
        share[INDEX["grass"]] = 1 - share[INDEX["forest"]]
        light = np.dstack([np.full(x.shape, v, np.float32) for v in (0.03, 0.06, 0.03, 0.30)])
        leaves = share[INDEX["forest"]] * (9 + 4 * np.sin(x / 9) * np.sin(y / 11)).astype(np.float32) if known else None
        trees = planting.scatter((5 + 0.01 * x).astype(np.float32), grid, share, np.where(share[INDEX["forest"]] > 0, lc.TREE, lc.GRASS).astype(np.uint8), light, [], np.zeros(x.shape, bool), 24.8, lon=121.0, leaves=leaves)
        rows = np.column_stack([trees["x"] + east, trees["y"], trees["kind"], trees["height"], trees["turn"]])
        return rows[(np.abs(rows[:, 0] - 32) < SIDE - 100) & (np.abs(rows[:, 1]) < SIDE - 60)]

    for known in (True, False):
        one, two = (rows[np.lexsort(rows.T[:2])] for rows in (grown(0.0, known), grown(64.0, known)))
        assert len(one) > 300 and one.shape == two.shape and np.abs(one - two).max() < 1e-3
