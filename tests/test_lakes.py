import json

import numpy as np
import pytest
from PIL import Image

from worldgen.compose import lakes
from worldgen.compose.terrain import blend_edges, sample
from worldgen.config import SCENES_DIR
from worldgen.geo import Grid
from worldgen.sources import landcover as lc

NEAR, FAR = Grid(512, 4.0), Grid(129, 60.0)
SCENES = [p.parent for p in SCENES_DIR.glob("*/scene.json") if json.loads(p.read_text("utf-8")).get("lakes")]


def world(shape):
    """The same landscape on both grids, as a survey records it: water is a level surface."""
    result = []
    for grid in (NEAR, FAR):
        x, y = np.meshgrid(grid.x(), grid.y())
        result.append(shape(x, y))
    return [r[0].astype(np.float32) for r in result], [np.where(r[1], lc.WATER, lc.GRASS).astype(np.uint8) for r in result]


def bowl(x, y, radius=700, level=500.0, island=True):
    """A round lake among hills, with a small island."""
    r = np.hypot(x, y)
    land = level + np.maximum(r - radius, 0) * 0.15 + 1.0
    wet = r < radius
    if island:
        hill = np.hypot(x - 200, y - 100) < 50
        land, wet = np.where(hill, level + 8, land), wet & ~hill
    return np.where(wet, level, land), wet


def run(shape, cover=True, features=()):
    (near, far), (near_cover, far_cover) = world(shape)
    found = lakes.find(near, NEAR, near_cover if cover else None, far, FAR, far_cover if cover else None, features)
    dug_far = lakes.carve(far, FAR, found)
    dug = blend_edges(lakes.carve(near, NEAR, found), NEAR, dug_far, FAR, 160)
    return found, near, dug, dug_far


@pytest.mark.parametrize("cover", [True, False])
def test_lake_is_found_with_and_without_a_cover_map(cover):
    found, near, dug, _ = run(bowl, cover)
    assert len(found) == 1
    assert found[0]["level"] == pytest.approx(500, abs=0.05)
    assert found[0]["area"] == pytest.approx(np.pi * 700**2, rel=0.06)
    assert float(sample(dug, NEAR, 0, 0)) < 494
    assert float(sample(dug, NEAR, 200, 100)) > 504  # the island stays


def test_bed_slopes_gently_and_the_bank_is_dry():
    _, _, dug, _ = run(bowl)
    line = sample(dug, NEAR, np.arange(0.0, 900, 4), np.zeros(225))
    x = np.arange(0.0, 900, 4)
    assert (line[x > 716] > 500).all() and (line[x < 680] < 500).all()
    assert np.abs(np.diff(line[(x > 600) & (x < 720)])).max() / 4 < 0.6


@pytest.mark.parametrize("name, shape", [
    ("river", lambda x, y: (100 + y * 0.004 + np.where(np.abs(x) < 60, 0, 3), np.abs(x) < 60)),
    ("shadow on a slope", lambda x, y: (300 + x * 0.5, (np.abs(x) < 80) & (np.abs(y) < 80))),
    ("rice terraces", lambda x, y: (200 + np.floor(x / 60) * 1.0, np.zeros(x.shape, bool)))])
def test_what_is_not_a_lake(name, shape):
    found, near, _, _ = run(shape)
    assert found == []


def test_open_sea_is_left_alone():
    found, _, _, _ = run(lambda x, y: (np.where(x < 0, 0.0, 3 + x * 0.02), x < 0))
    assert found == []


def test_floating_plants_belong_to_the_lake():
    def shape(x, y):
        height, wet = bowl(x, y, island=False)
        return height, wet & ~((np.abs(x + 300) < 90) & (np.abs(y) < 90))
    found, *_ = run(shape)
    assert found[0]["near"][tuple(int(v) for v in NEAR.index(-300, 0))]


def test_shore_and_island_of_the_map_win():
    ring = [[float(690 * np.sin(a)), float(690 * np.cos(a))] for a in np.linspace(0, 2 * np.pi, 60)]
    hole = [[-400, -40], [-340, -40], [-340, 20], [-400, 20], [-400, -40]]
    feature = {"kind": "natural", "type": "water", "shape": "area", "tags": {"name": "測試湖", "water": "lake"}, "points": ring, "holes": [hole]}
    found, _, dug, _ = run(lambda x, y: bowl(x, y, island=False), features=[feature])
    assert found[0]["name"] == "測試湖"
    assert float(sample(dug, NEAR, -370, -10)) > 500 and float(sample(dug, NEAR, -250, -10)) < 499


def test_grids_meet_when_the_lake_runs_off_the_near_terrain():
    found, _, dug, dug_far = run(lambda x, y: bowl(x - 900, y, radius=800))
    edge = np.full(NEAR.size, NEAR.x()[-1])
    assert np.abs(sample(dug_far, FAR, edge, NEAR.y()) - dug[:, -1]).max() < 0.05
    assert float(sample(dug, NEAR, 1000, 0)) < 495 and float(sample(dug_far, FAR, 1300, 0)) < 498


def test_export_and_spawn(tmp_path):
    found, _, dug, dug_far = run(lambda x, y: bowl(x, y, island=True))
    entry, = lakes.export(tmp_path, found, dug, NEAR, dug_far, FAR)
    code = np.asarray(Image.open(tmp_path / entry["map"]), float) / 255
    assert code.shape == (entry["length"], entry["width"])
    col, row = int((0 - entry["x"]) / entry["cell"]), int((0 - entry["z"]) / entry["cell"])
    assert code[row, col] ** 2 * entry["deepest"] == pytest.approx(500 - float(sample(dug, NEAR, 0, 0)), rel=0.05)
    wet = sum(w * h for _, _, w, h in entry["floor"])
    assert 0.8 * entry["area"] < wet < 1.1 * entry["area"] and len(entry["islands"]) == 1
    spawn = lakes.shore_spawn(dug, NEAR, dug_far, FAR, found)
    assert 700 < np.hypot(spawn["x"], spawn["y"]) < 740 and spawn["height"] > 500.1
    to_centre = np.degrees(np.arctan2(-spawn["x"], -spawn["y"])) % 360
    assert abs((spawn["heading"] - to_centre + 180) % 360 - 180) < 45
    assert lakes.shore_spawn(dug, NEAR, dug_far, FAR, []) is None


def test_water_stops_above_a_dam():
    def shape(x, y):
        height, wet = bowl(x, y, island=False)
        return np.where(x > 760, 400.0, height), wet
    found, _, dug, dug_far = run(shape)
    import tempfile
    from pathlib import Path
    with tempfile.TemporaryDirectory() as folder:
        entry, = lakes.export(Path(folder), found, dug, NEAR, dug_far, FAR)
    assert entry["deepest"] < 40


@pytest.mark.parametrize("folder", SCENES, ids=lambda p: p.name)
def test_lakes_of_built_scenes(folder):
    info = json.loads((folder / "scene.json").read_text("utf-8"))
    near = np.fromfile(folder / "near.r32", "<f4").reshape(info["near"]["size"], -1)
    grid = Grid(info["near"]["size"], info["near"]["spacing"])
    for lake in info["lakes"]:
        assert Image.open(folder / lake["map"]).size == (lake["width"], lake["length"])
        assert lake["deepest"] < 40 and lake["area"] >= lakes.SMALLEST
    spawn = info["spawn"]
    here = float(sample(near, grid, spawn["x"], spawn["y"]))
    for lake in info["lakes"]:
        if not lake["walkable"]:
            continue
        code = np.asarray(Image.open(folder / lake["map"]))
        col, row = round((spawn["x"] - lake["x"]) / lake["cell"]), round((-spawn["y"] - lake["z"]) / lake["cell"])
        if 0 <= row < lake["length"] and 0 <= col < lake["width"] and code[row, col] > 40:
            assert here > lake["level"], "the start point is under water"


def dammed(x, y, drop=0.0):
    """A river 120 m wide between banks, crossed by a bridge that the survey recorded as ground."""
    wet = np.abs(y - 200 * np.sin(x / 500)) < 60
    water = 120.0 - drop * x / 1000
    land = 122 + np.abs(y) * 0.01
    height = np.where(wet, np.where(np.abs(x - 300) < 12, 127.0, water), land)
    return height, wet & (np.abs(x - 300) >= 12)


@pytest.mark.parametrize("drop, count", [(0.0, 1), (3.0, 0)])
def test_only_a_level_river_becomes_a_water_surface(drop, count):
    line = np.arange(-1200.0, 1201, 20)
    bank = [[x, 200 * np.sin(x / 500) + 60] for x in line] + [[x, 200 * np.sin(x / 500) - 60] for x in line[::-1]]
    river = {"kind": "natural", "type": "water", "shape": "area", "tags": {"water": "river"}, "points": bank + bank[:1]}
    found, _, dug, _ = run(lambda x, y: dammed(x, y, drop), features=[river])
    rivers = [lake for lake in found if lake.get("river")]
    assert len(rivers) == count
    if count:
        assert rivers[0]["level"] == pytest.approx(120, abs=0.1)
        assert float(sample(dug, NEAR, 300, 200 * np.sin(0.6))) < 119  # the water runs on below the bridge
        assert lakes.shore_spawn(dug, NEAR, np.full((129, 129), 122, np.float32), FAR, rivers) is None  # a river is not the sight
