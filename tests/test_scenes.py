"""Checks on every scene package that has been built on this computer."""
import json

import numpy as np
import pytest

from worldgen.compose.terrain import sample
from worldgen.config import SCENES_DIR
from worldgen.geo import Grid

# Regions consist of squares and have checks of their own.
SCENES = sorted(p.parent for p in SCENES_DIR.glob("*/scene.json") if "near" in json.loads(p.read_text("utf-8")))


def load(folder, layer):
    info = json.loads((folder / "scene.json").read_text("utf-8"))
    meta = info[layer]
    data = np.fromfile(folder / meta["file"], "<f4")
    assert data.size == meta["size"] ** 2
    return info, data.reshape(meta["size"], -1), Grid(meta["size"], meta["spacing"])


@pytest.mark.parametrize("folder", SCENES, ids=lambda p: p.name)
def test_package(folder):
    info, near, near_grid = load(folder, "near")
    _, far, far_grid = load(folder, "far")
    for data in (near, far):
        assert np.isfinite(data).all() and data.min() > -500 and data.max() < 9000
    # The four borders of the near terrain sit on the backdrop.
    x, y = near_grid.x(), near_grid.y()
    borders = [(x, np.full_like(x, y[0]), near[0]), (x, np.full_like(x, y[-1]), near[-1]),
               (np.full_like(y, x[0]), y, near[:, 0]), (np.full_like(y, x[-1]), y, near[:, -1])]
    for bx, by, height in borders:
        assert np.abs(sample(far, far_grid, bx, by) - height).max() < 0.05
    # Away from the border both sources agree on the overall height. Copernicus shows tree tops,
    # national surveys show the ground, so in a forest the detailed terrain lies lower.
    if "above_backdrop" in info["elevation"]:  # the backdrop under the terrain is lowered afterwards
        # Also where trees and roofs were taken off the coarse data.
        assert (-3 if info["elevation"]["datum_shift"] else -28) < info["elevation"]["above_backdrop"] < 3
        assert (sample(far, far_grid, *np.meshgrid(x[400:-400:30], y[400:-400:30])) <= near[400:-400:30, 400:-400:30] + 0.5).mean() > 0.97
        return check_rest(folder, info, near, near_grid)
    canopy = 0 if info["elevation"]["datum_shift"] or info["elevation"]["resolution"] >= 30 else 25
    inner = near[400:-400:30, 400:-400:30]
    gx, gy = np.meshgrid(x[400:-400:30], y[400:-400:30])
    assert -3 - canopy < np.median(inner - sample(far, far_grid, gx, gy)) < 3
    check_rest(folder, info, near, near_grid)


def check_rest(folder, info, near, near_grid):
    spawn = info["spawn"]
    assert spawn["height"] == pytest.approx(float(sample(near, near_grid, spawn["x"], spawn["y"])), abs=0.01)
    assert (folder / "credits.csv").stat().st_size > 50


@pytest.mark.skipif(not (SCENES_DIR / "skogafoss").exists(), reason="scene not built")
def test_skogafoss_drop_is_about_60_m():
    _, near, grid = load(SCENES_DIR / "skogafoss", "near")
    lip = float(np.median(sample(near, grid, np.array([-10, 0, 10, 20]), np.array([30, 30, 30, 30]))))
    pool = float(sample(near, grid, -60, -90))
    assert 52 < lip - pool < 72
