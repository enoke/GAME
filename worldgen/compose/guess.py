"""What probably covers the ground when no land cover map could be fetched: photographs first, then climate."""

from __future__ import annotations

import numpy as np

from ..geo import Grid
from ..sources import landcover as lc
from .ground import ramp
from .terrain import noise, slope_degrees

FROM_PHOTOS = {lc.GRASS: ("grass", "plant"), lc.TREE: ("tree",), lc.BARE: ("earth", "sand", "rock")}


def shares(photos: dict | None, lat: float) -> tuple[dict[int, float], str]:
    """Share of each cover class, and where the answer comes from."""
    seen = (photos or {}).get("seen", {})
    if (photos or {}).get("used", 0) >= 3:
        amount = {code: sum(seen.get(g, 0.0) for g in groups) for code, groups in FROM_PHOTOS.items()}
        # The network does not say what grows on a mountain, but green slopes hold little blue.
        blue = (photos.get("colours") or {}).get("mountain", {}).get("blue_green", 0.75)
        green = float(np.clip((0.95 - blue) / 0.42, 0.05, 0.92))
        amount[lc.GRASS] += seen.get("mountain", 0.0) * green
        amount[lc.BARE] += seen.get("mountain", 0.0) * (1 - green)
        total = sum(amount.values())
        if total > 0.02:
            return {code: value / total for code, value in amount.items()}, "photos"
    zone = abs(lat)
    table = ((12, (0.2, 0.75, 0.05)), (33, (0.2, 0.05, 0.75)), (45, (0.45, 0.4, 0.15)), (66, (0.3, 0.6, 0.1)), (75, (0.45, 0.05, 0.5)), (91, (0.05, 0.0, 0.95)))
    grass, tree, bare = next(row for edge, row in table if zone < edge)
    return {lc.GRASS: grass, lc.TREE: tree, lc.BARE: bare}, "climate"


def tree_line(lat: float) -> float:
    return float(np.clip(4000 - 0.75 * max(abs(lat) - 15, 0) ** 2.0, 0, 4000))


def cover(height: np.ndarray, grid: Grid, lat: float, share: dict[int, float]) -> np.ndarray:
    """Place the classes where they fit: bare ground on steep and high land, trees low and not too steep."""
    slope = slope_degrees(height, grid.spacing)
    patch = noise(grid, max(180, grid.spacing * 8), 31) + 0.4 * noise(grid, max(45, grid.spacing * 3), 32)
    line = tree_line(lat)
    barren = ramp(slope, 20, 50) * 2.5 + ramp(height, line, line + 900) * 2 + patch * 0.6
    result = np.full(height.shape, lc.GRASS, np.uint8)
    bare = share.get(lc.BARE, 0)
    is_bare = barren > np.quantile(barren, 1 - bare) if bare > 0.01 else np.zeros(height.shape, bool)
    result[is_bare] = lc.BARE
    trees = share.get(lc.TREE, 0) / max(1 - bare, 0.01)
    if trees > 0.01:
        wood = -patch - ramp(height, line - 250, line) * 6 - ramp(slope, 40, 55) * 2
        open_land = ~is_bare
        if open_land.any():
            result[open_land & (wood > np.quantile(wood[open_land], max(0, 1 - trees))) & (height < line)] = lc.TREE
    result[height > snow_line(lat)] = lc.SNOW
    result[height <= -5] = lc.WATER
    return result


def snow_line(lat: float) -> float:
    """Rough height of lasting snow: about 5000 m in the tropics, 1000 m in Iceland."""
    return max(0.0, 5200.0 - 66.0 * abs(lat))
