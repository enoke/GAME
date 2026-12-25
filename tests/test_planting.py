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
