"""The houses of the land around a scene as plain boxes, for the view from a roof, a hill or an upper window."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import shapely

from ..geo import Grid, LocalFrame
from ..region import files
from ..sources import houses_taiwan
from .terrain import sample
from .town import BRICK, PAINTED, ROOF, ROOF_SHEET, ROOF_TILES, SHEET, TILED, TONES, _polygons

REACH = 10240.0  # metres from the middle of the scene
CELL = 1024.0
SMALL = 70.0  # square metres; a shed is no longer seen
CREDIT = houses_taiwan.CREDIT


def boxes(houses: list[dict], height: np.ndarray, grid: Grid, inner: float) -> np.ndarray:
    """One row for each house outside the detailed square: middle, half sizes, direction, foot, top, colour of the walls, colour of the roof."""
    shapes = _polygons(houses)
    tall = np.array([float(h["tags"]["height"]) for h in houses])
    area = shapely.area(shapes)
    middle = shapely.get_coordinates(shapely.centroid(shapes)) if len(shapes) else np.zeros((0, 2))
    seen = (area > SMALL) & (tall > 3.0) & (np.abs(middle).max(1, initial=0) > inner)
    houses, shapes, tall, area, middle = [h for h, ok in zip(houses, seen) if ok], shapes[seen], np.minimum(tall[seen], 250), area[seen], middle[seen]
    if not len(shapes):
        return np.zeros((0, 14), np.float32)
    ring = shapely.get_coordinates(shapely.oriented_envelope(shapes)).reshape(-1, 5, 2)
    a, b = ring[:, 1] - ring[:, 0], ring[:, 2] - ring[:, 1]
    la, lb = np.hypot(*a.T), np.hypot(*b.T)
    slim = np.sqrt(np.clip(area / np.maximum(la * lb, 1), 0.3, 1))  # a house with wings keeps its floor space
    ground = sample(height, grid, *middle.T)
    seed = ((np.abs(np.round(middle * 10)).astype(np.int64) * (73856093, 19349663)).sum(1) % 1000003) / 1000003.0
    dice = lambda k: np.modf(seed * (k * 7.13 + 3.7) * 91.7)[0]
    pick = lambda key, k: TONES[key][(dice(k) * len(TONES[key])).astype(int) % len(TONES[key])]
    survey = np.array([h["tags"].get("survey", "R") for h in houses])
    metal, brick = np.isin(survey, ("M", "T")) | (survey == "S") & (tall < 12), (survey == "B") & (tall < 8)
    choose = lambda rules, rest: np.select([m[:, None] for m, _ in rules], [c for _, c in rules], rest)
    wall = choose([(metal, pick(SHEET, 5)), (brick & (dice(1) < 0.45), pick(BRICK, 5)), (dice(3) < np.where(tall > 8, 0.62, 0.35), pick(TILED, 5))], pick(PAINTED, 5)) * (0.72 + 0.36 * dice(6))[:, None]
    roof = choose([(metal, pick(ROOF_SHEET, 9)), (brick, pick(ROOF_TILES, 9))], pick(ROOF, 9)) * (0.75 + 0.4 * dice(10))[:, None]
    # The land in the distance has one height for 60 m, so walls reach a little deeper.
    return np.column_stack([ring[:, :4].mean(1), la / 2 * slim, lb / 2 * slim, a / np.maximum(la, 1e-6)[:, None], ground - 3, ground + tall, wall, roof]).astype(np.float32)


def instances(far: np.ndarray, reach: float = REACH, cell: float = CELL, move=(0.0, 0.0)) -> dict[str, np.ndarray]:
    """Rows of boxes() as copies of a unit box: a 3 x 4 matrix in the axes of the game, the colour of the walls, that of the roof packed in alpha.

    Sorted by cells and then from tall to low, so the game can leave out the low ones far away.
    """
    count = int(2 * reach / cell)
    column, row = (np.clip(np.floor((v + reach) / cell).astype(int), 0, count - 1) for v in (far[:, 0], -far[:, 1]))
    code = row * count + column
    far = far[np.lexsort((far[:, 6] - far[:, 7], code))]
    starts = np.concatenate([[0], np.cumsum(np.bincount(code, minlength=count * count))]).astype("<i4")
    x, y, hx, hy, dx, dy, foot, top = far[:, :8].T
    tall, zero = top - foot, np.zeros(len(far), np.float32)
    # Columns: along (x), up (y), across (z). North is -z in the game.
    rows = [2 * hx * dx, zero, 2 * hy * dy, x + move[0], zero, tall, zero, foot, -2 * hx * dy, zero, 2 * hy * dx, -(y + move[1])]
    steps = np.clip(np.round(np.sqrt(np.clip(far[:, 11:14], 0, 1)) * 15), 0, 15)
    packed = (steps[:, 0] * 256 + steps[:, 1] * 16 + steps[:, 2]) / 4095.0
    return {"far": np.column_stack([*rows, far[:, 8:11], packed]).astype("<f4"), "far.starts": starts}


def write(folder: Path, frame: LocalFrame, inner: float, height: np.ndarray, grid: Grid, log) -> dict | None:
    """The list of all houses of a country is needed for this, and so far only that of Taiwan is known."""
    if not houses_taiwan.covers(frame.lat, frame.lon):
        return None
    houses_taiwan.download(frame.bounds(REACH), log)
    far = boxes(houses_taiwan.features(frame, REACH), height, grid, inner)
    if not len(far):
        return None
    files.write(folder / "skyline.land", instances(far), {"reach": REACH, "cell": CELL})
    log(f"      {len(far):,} houses in the distance")
    return {"file": "skyline.land"}
