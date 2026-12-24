"""Ground without houses and trees, from a surface model that shows them as bumps."""

from __future__ import annotations

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage

from ..geo import Grid
from ..sources.landcover import BUILT, TREE
from .ground import ramp


def bare_ground(height: np.ndarray, grid: Grid, cover: np.ndarray, features=()) -> np.ndarray:
    """Take houses and tree tops off a surface model that shows them as bumps.

    The ground is the lower envelope of the surface, measured after the slope of the land has been
    taken away, so hills wider than a block of houses stay. Where the map shows open places away from
    every building, their height is trusted and pulls the envelope up again. Only ground near houses
    and trees changes, and it is never raised.
    """
    step = max(1, round(12 / grid.spacing))
    cell = grid.spacing * step
    pad = -height.shape[0] % step
    shrink = lambda a: np.pad(a, ((0, pad), (0, pad)), mode="edge").reshape((height.shape[0] + pad) // step, step, -1, step).mean((1, 3)).astype(np.float32)
    small, built, trees = shrink(height), shrink(cover == BUILT), shrink(cover == TREE)
    if (built + trees).mean() < 0.002:
        return height
    blur = lambda a, metres: ndimage.gaussian_filter(a, metres / cell)
    town = ramp(blur(built, 150), 0.35, 0.75)

    def envelope(reach, low):
        ground = small
        for window in reach:
            side = max(3, int(window / cell) | 1)
            trend = blur(ground, window / 3)  # comes from the previous, already lower estimate
            rest = small - trend
            ground = np.minimum(small, trend + blur(ndimage.percentile_filter(ndimage.minimum_filter(rest, 2) * 0.5 + rest * 0.5, low, size=side), window / 4))
        return ground, trend

    gentle, trend = envelope((240, 150), 22)
    ground = gentle
    if town.max() > 0:
        strong, _ = envelope((420, 300), 6)
        ground = gentle + (strong - gentle) * town
    steep = np.degrees(np.arctan(np.hypot(*np.gradient(trend, cell))))
    drop = (small - ground) * (1 - ramp(steep, 14, 28))
    drop = np.clip(drop, 0, 18 + 90 * town)

    # Open places on the map: no building within 25 m, no trees.
    sheet = Image.new("L", small.shape[::-1])
    pen, seen = ImageDraw.Draw(sheet), 0
    for item in features:
        if item["kind"] == "building" and item["shape"] == "area":
            pen.polygon([(float(c) / step, float(r) / step) for r, c in (grid.index(x, y) for x, y in item["points"])], fill=255, outline=255)
            seen += 1
    if seen > 20:
        away = ndimage.distance_transform_edt(np.asarray(sheet) == 0) * cell
        trust = ramp(away, 14, 34) * (trees < 0.2) * (blur(built, 60) > 0.05)
        near = blur(trust, 45)
        drop = np.clip(drop - blur(trust * drop, 45) / np.maximum(near, 1e-3) * near / (near + 0.12), 0, None)
    covered = ndimage.maximum_filter(np.maximum(built, trees), max(1, int(45 / cell) | 1))
    drop = blur(drop * ramp(covered, 0.05, 0.5), 10)
    at = (np.arange(height.shape[0]) - (step / 2 - 0.5)) / step
    return (height - ndimage.map_coordinates(drop, np.meshgrid(at, at, indexing="ij"), order=1, mode="nearest")).astype(np.float32)
