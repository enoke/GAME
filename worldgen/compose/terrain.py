from __future__ import annotations

import numpy as np
from scipy import ndimage

from ..geo import Grid


def sample(height: np.ndarray, grid: Grid, x, y) -> np.ndarray:
    row, col = np.broadcast_arrays(*grid.index(x, y))
    points = np.stack([row.ravel(), col.ravel()]).astype(float)
    return ndimage.map_coordinates(height, points, order=1, mode="nearest").reshape(row.shape)


def blend_edges(near: np.ndarray, near_grid: Grid, far: np.ndarray, far_grid: Grid, width: float) -> np.ndarray:
    """Fade the border of the near terrain into the backdrop so the seam closes."""
    gx, gy = np.meshgrid(near_grid.x(), near_grid.y())
    backdrop = sample(far, far_grid, gx, gy)
    last = near_grid.half - near_grid.spacing
    inside = np.minimum(np.minimum(gx + near_grid.half, last - gx), np.minimum(near_grid.half - gy, gy + last))
    t = np.clip(inside / width, 0, 1)
    t = t * t * (3 - 2 * t)
    return (backdrop + (near - backdrop) * t).astype(np.float32)


def slope_degrees(height: np.ndarray, spacing: float) -> np.ndarray:
    dy, dx = np.gradient(height, spacing)
    return np.degrees(np.arctan(np.hypot(dx, dy))).astype(np.float32)


def visible(height: np.ndarray, grid: Grid, start, end, eye: float = 1.7, target: float = 8.0) -> bool:
    t = np.linspace(0.02, 0.97, 120)
    xs, ys = start[0] + (end[0] - start[0]) * t, start[1] + (end[1] - start[1]) * t
    a = float(sample(height, grid, start[0], start[1])) + eye
    b = float(sample(height, grid, end[0], end[1])) + target
    return bool(np.all(sample(height, grid, xs, ys) < a + (b - a) * t))


def find_spawn(height: np.ndarray, grid: Grid, focus=(0.0, 0.0)) -> dict:
    """A flat, dry spot 120-450 m from the focus that looks up at it."""
    slope = ndimage.maximum_filter(slope_degrees(height, grid.spacing), 7)
    best = None
    for radius in range(120, 460, 30):
        for angle in np.radians(np.arange(0, 360, 10)):
            x, y = focus[0] + radius * np.sin(angle), focus[1] + radius * np.cos(angle)
            row, col = (int(round(float(v))) for v in grid.index(x, y))
            if not (8 <= row < grid.size - 8 and 8 <= col < grid.size - 8) or slope[row, col] > 14 or height[row, col] < 0.5:
                continue
            # Prefer low ground (the view rises), then a middle distance.
            score = float(height[row, col]) + abs(radius - 240) * 0.05
            if not visible(height, grid, (x, y), focus):
                score += 1000
            if best is None or score < best[0]:
                best = (score, x, y)
    x, y = (best[1], best[2]) if best else (float(focus[0]), float(focus[1]) - 200)
    heading = float(np.degrees(np.arctan2(focus[0] - x, focus[1] - y)) % 360)
    return {"x": float(x), "y": float(y), "height": float(sample(height, grid, x, y)), "heading": heading}


def hillshade(height: np.ndarray, spacing: float, azimuth: float = 315, altitude: float = 40) -> np.ndarray:
    dy, dx = np.gradient(height, spacing)
    normal = np.dstack([-dx, dy, np.ones_like(height)])
    normal /= np.linalg.norm(normal, axis=2, keepdims=True)
    a, b = np.radians(azimuth), np.radians(altitude)
    light = np.array([np.sin(a) * np.cos(b), np.cos(a) * np.cos(b), np.sin(b)])
    return np.clip(normal @ light, 0, 1)
