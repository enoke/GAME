"""What clouds are made of: maps that say where they stand and how high they grow, and the lumps that their surface is carved from.
Everything repeats without seams."""

from __future__ import annotations

from pathlib import Path

import numpy as np
from scipy.ndimage import gaussian_filter, map_coordinates
from scipy.spatial import cKDTree

from .config import ROOT

TARGET = ROOT / "godot" / "assets" / "sky" / "clouds.land"
SIZE = (96, 48, 96)  # z, y (up), x of the noise for falling water and spray
LUMPS = 96
MAP, SPAN = 1024, 28000.0  # pixels and metres of the maps of heaps
ICE = 2048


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


def _even(a: np.ndarray) -> np.ndarray:
    return np.argsort(np.argsort(a, axis=None), axis=None).reshape(a.shape) / a.size


def _lumps(cells: int, dice) -> np.ndarray:
    """Balls pushed into each other, as on a cauliflower: 1 on top of a ball, 0 in the deepest folds."""
    points = np.stack(np.meshgrid(*[np.arange(cells)] * 3, indexing="ij"), -1).reshape(-1, 3) + dice.random((cells**3, 3))
    around = np.concatenate([points + np.array([i, j, k]) * cells for i in (-1, 0, 1) for j in (-1, 0, 1) for k in (-1, 0, 1)])
    around = around[np.all((around > -1.5) & (around < cells + 1.5), 1)]
    at = np.stack(np.meshgrid(*[(np.arange(LUMPS) + 0.5) / LUMPS * cells] * 3, indexing="ij"), -1)
    away, _ = cKDTree(around).query(at.reshape(-1, 3), workers=2)
    return np.sqrt(np.clip(1 - (away.reshape(at.shape[:3]) / 1.05) ** 2, 0, 1))


def _smooth(shape: tuple, metres: float, dice) -> np.ndarray:
    """Soft random field, mean 0 and width 1, with features of about this many metres."""
    field = gaussian_filter(dice.standard_normal(shape), metres / SPAN * shape[0] / 2.5, mode="wrap")
    return (field - field.mean()) / field.std()


def _heaps(count: int, sizes: tuple, crowded: float, tall: float, dice) -> np.ndarray:
    """Height of the clouds above their common base in metres. Every cloud is a crowd of domes, the largest in the middle.
    crowded: how much the clouds keep to the same districts, as they do over warm land."""
    result = np.zeros((MAP, MAP))
    district = _smooth((256, 256), 9000, dice)
    pixel = SPAN / MAP
    placed = 0
    while placed < count:
        x, y = dice.random(2) * MAP
        if dice.random() > 1 / (1 + np.exp(-crowded * district[int(y) // 4, int(x) // 4])):
            continue
        placed += 1
        size = sizes[0] * (sizes[1] / sizes[0]) ** (dice.random() ** 2.2)  # many small ones, few large ones
        lean = dice.random() * np.pi
        young = np.clip(size / 900, 0, 1)  # small clouds are flat and torn, only large ones tower
        for k in range(int(9 + size / 70)):
            off = dice.standard_normal(2) * size * (0.0 if k == 0 else 1.0 - 0.45 * young) * np.array([1.0, 0.35 + 0.25 * young])
            off = np.array([off[0] * np.cos(lean) - off[1] * np.sin(lean), off[0] * np.sin(lean) + off[1] * np.cos(lean)])
            wide = size * (0.62 if k == 0 else dice.uniform(0.22, 0.5)) * np.exp(-0.25 * (np.hypot(*off) / size) ** 2)
            cx, cy, r = x + off[0] / pixel, y + off[1] / pixel, wide / pixel
            rows, columns = np.arange(int(cy - r), int(cy + r) + 2), np.arange(int(cx - r), int(cx + r) + 2)
            d2 = ((rows[:, None] - cy) ** 2 + (columns[None] - cx) ** 2) / r**2
            dome = np.sqrt(np.clip(1 - d2, 0, 1)) * wide * tall * (0.5 + 0.5 * young)
            spot = np.ix_(rows % MAP, columns % MAP)
            result[spot] = np.maximum(result[spot], dome)
    return result


def _layer(dice) -> np.ndarray:
    """Thickness of a closed layer: lumps of all sizes with thin places between them, 0.5 on average."""
    row, column = np.mgrid[0:MAP, 0:MAP].astype(float)
    bend = [_smooth((MAP, MAP), 5000, dice) * 14 for _ in range(2)]
    total = _smooth((MAP, MAP), 7000, dice) * 1.0
    for metres, share in ((2600, 0.8), (1200, 0.6), (550, 0.34), (240, 0.17), (110, 0.08)):
        rough = np.sqrt(_smooth((MAP, MAP), metres, dice) ** 2 + 0.08)
        total += share * map_coordinates(2.0 * rough, [row + bend[0], column + bend[1]], order=1, mode="grid-wrap")
    return _even(total)


def _ice() -> np.ndarray:
    """High clouds of ice: tufts from which threads are drawn out by the wind, in loose fields with blue between. The threads lie in a soft veil of their own."""
    dice = np.random.default_rng(5)
    row, column = np.mgrid[0:ICE, 0:ICE].astype(np.float32)
    field = lambda cells: gaussian_filter(dice.standard_normal((ICE, ICE)).astype(np.float32), ICE / cells / 2.5, mode="wrap")
    unit = lambda a: (a - a.mean()) / a.std()
    wide = lambda a, share: gaussian_filter(a, share * ICE, mode="wrap")
    turn = unit(field(3)) * 0.34 + unit(field(9)) * 0.13 + unit(field(40)) * 0.05
    bend = [(unit(field(16)) * 5 + unit(field(70)) * 0.8) * ICE / 1024 for _ in range(2)]
    threads = np.zeros((ICE, ICE), np.float32)
    for cells, long, share in ((70, 0.083, 0.8), (190, 0.063, 1.0), (520, 0.039, 0.8)):
        fields = np.clip(unit(field(5)) * 0.8 + unit(field(17)) * 0.6 - 0.35, 0, None)
        heads = np.clip(unit(field(cells)) - 0.7, 0, None) * fields
        y, x, light = row + bend[0], column + bend[1], np.zeros((ICE, ICE), np.float32)
        steps = int(long * ICE)
        for step in range(steps):
            age = step / steps
            light += map_coordinates(heads, [y, x], order=1, mode="grid-wrap") * np.exp(-2.2 * age)
            way = map_coordinates(turn, [y, x], order=1, mode="grid-wrap") * (1.0 + 0.9 * age)
            y, x = y - np.sin(way), x - np.cos(way)
        threads += light / light.std() * share
    veil = np.clip(unit(field(6)) * 0.6 + unit(field(18)) * 0.35 + unit(field(60)) * 0.12 - 0.3, 0, None)
    total = threads * (0.35 + 0.5 * np.clip(unit(field(28)) * 0.5 + 0.7, 0, 2)) + wide(threads, 0.004) * 0.5 + wide(threads, 0.014) * 0.45 + veil * 0.5
    return np.clip(total / np.percentile(total, 99.7), 0, 1)


def make(target: Path = TARGET) -> Path:
    from .region import files

    dice = np.random.default_rng(11)
    pack = lambda a: np.round(np.clip(a, 0, 1) * 255).astype(np.uint8)
    waves = sum(_waves(4 * 2**i, dice) * 0.5**i for i in range(4)) / 1.875
    round_shapes = 0.6 * _bubbles(40, dice) + 0.27 * _bubbles(320, dice) + 0.13 * _bubbles(2200, dice)
    shape = _even(0.55 * _even(waves) + 0.45 * _even(round_shapes))
    detail = _even(0.55 * _bubbles(700, dice) + 0.3 * _bubbles(4500, dice) + 0.15 * _waves(24, dice))
    lumps = 0.58 * _lumps(6, dice) + 0.28 * _lumps(12, dice) + 0.14 * _lumps(24, dice)
    soft = sum(gaussian_filter(dice.standard_normal((LUMPS,) * 3), LUMPS / c / 2.5, mode="wrap") * (LUMPS / c) ** 1.5 * c**-0.9 for c in (5, 10, 20, 40))
    high = 1100.0
    heaps = np.stack([
        _heaps(420, (90, 380), 1.8, 0.55, dice) / high,  # a few flat ones on a clear day
        _heaps(300, (180, 1300), 1.2, 1.05, dice) / high,
        _heaps(700, (260, 1700), 0.6, 0.75, dice) / high,
        _layer(dice)], -1)
    print("share of the sky:", (heaps[..., :3] > 0.02).mean((0, 1)).round(2))
    files.write(target, {"noise": np.stack([pack(shape), pack(detail)], -1), "lumps": np.stack([pack(lumps / lumps.max()), pack(_even(soft))], -1), "heaps": pack(heaps), "ice": pack(_ice())},
                {"size": [SIZE[2], SIZE[1], SIZE[0]], "lumps": LUMPS, "map": MAP, "span": SPAN, "high": high, "ice": ICE})
    return target
