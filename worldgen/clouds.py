"""The noise that clouds are carved from: one block that repeats without seams in all directions."""

from __future__ import annotations

from pathlib import Path

import numpy as np
from scipy.ndimage import map_coordinates
from scipy.spatial import cKDTree

from .config import ROOT

TARGET = ROOT / "godot" / "assets" / "sky" / "clouds.land"
SIZE = (96, 48, 96)  # z, y (up), x


def _waves(cells: int, dice) -> np.ndarray:
    """Smooth random values that repeat."""
    grid = dice.random((cells, max(2, cells // 2), cells))
    at = np.meshgrid(*(np.arange(n) / n * c for n, c in zip(SIZE, grid.shape)), indexing="ij")
    return map_coordinates(grid, at, order=3, mode="grid-wrap")


def _bubbles(count: int, dice) -> np.ndarray:
    """1 in the middle of round cells, 0 at their borders."""
    points = dice.random((count, 3))
    around = np.concatenate([points + (i, j, k) for i in (-1, 0, 1) for j in (-1, 0, 1) for k in (-1, 0, 1)])
    stretch = np.array([1.0, 0.5, 1.0])
    at = np.stack(np.meshgrid(*((np.arange(n) + 0.5) / n for n in SIZE), indexing="ij"), -1)
    away, _ = cKDTree(around * stretch).query(at.reshape(-1, 3) * stretch, workers=2)
    away = away.reshape(SIZE) / (0.5 / count) ** (1 / 3)
    return np.clip(1 - away, 0, 1)


def make(target: Path = TARGET) -> Path:
    from .region import files

    dice = np.random.default_rng(11)
    waves = sum(_waves(4 * 2**i, dice) * 0.5**i for i in range(4)) / 1.875
    even = lambda a: np.argsort(np.argsort(a, axis=None), axis=None).reshape(a.shape) / a.size
    round_shapes = 0.6 * _bubbles(40, dice) + 0.27 * _bubbles(320, dice) + 0.13 * _bubbles(2200, dice)
    shape = even(0.55 * even(waves) + 0.45 * even(round_shapes))
    detail = even(0.55 * _bubbles(700, dice) + 0.3 * _bubbles(4500, dice) + 0.15 * _waves(24, dice))
    pack = lambda a: np.round(a * 255).astype(np.uint8)
    files.write(target, {"noise": np.stack([pack(shape), pack(detail)], -1)}, {"size": [SIZE[2], SIZE[1], SIZE[0]]})
    return target
