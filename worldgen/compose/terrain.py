from __future__ import annotations

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage
from scipy.spatial import cKDTree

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


def roughen(height: np.ndarray, grid: Grid, resolution: float) -> np.ndarray:
    """Add the relief that coarse height data lacks: strong on steep ground, hardly any on flat ground."""
    if resolution <= 5:
        return height
    steep = ndimage.gaussian_filter(slope_degrees(height, grid.spacing), 3)
    strength = 0.04 + np.clip((steep - 18) / 30, 0, 1)
    extra, wave, seed = np.zeros_like(height), min(2.0 * resolution, 48.0), 41
    while wave >= 3 * grid.spacing:
        field = noise(grid, wave, seed)
        # Folding the noise gives ridges and gullies instead of round bumps.
        extra += (0.5 - np.abs(field)) * wave * 0.085
        wave, seed = wave / 2, seed + 1
    return (height + extra * strength).astype(np.float32)


def noise(grid: Grid, wavelength: float, seed: int) -> np.ndarray:
    """Smooth random field, roughly -1 to 1, with the given size of its patches in metres."""
    cells = max(4, int(np.ceil(grid.size * grid.spacing / wavelength)) + 3)
    field = np.random.default_rng(seed).normal(0, 0.5, (cells, cells)).astype(np.float32)
    scale = (cells - 3) / grid.size
    return np.asarray(Image.fromarray(field).resize((grid.size, grid.size), Image.BICUBIC, box=(1, 1, 1 + scale * grid.size, 1 + scale * grid.size)))


WALKED = {"path", "footway", "steps", "track", "bridleway", "cycleway", "pedestrian"}


def _along(points: list, step: float = 1.0) -> np.ndarray:
    line = np.asarray(points, float)
    length = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(line, axis=0).T))])
    at = np.linspace(0, length[-1], max(2, int(length[-1] / step) + 1))
    return np.stack([np.interp(at, length, line[:, 0]), np.interp(at, length, line[:, 1])], 1)


def lay_paths(height: np.ndarray, grid: Grid, features: list[dict], wet: np.ndarray | None = None) -> np.ndarray:
    """Level the ground across paths and roads and even it out along them, so they can be walked."""
    spots, levels, widths = [], [], []
    for item in features:
        if item["kind"] != "highway" or item["shape"] == "point" or len(item["points"]) < 2 or item["tags"].get("bridge") or item["tags"].get("tunnel"):
            continue
        line = _along(item["points"])
        inside = np.abs(line).max(1) < grid.half - 200
        if wet is not None:  # a path across water is a bridge or a pier
            row, col = (np.clip(np.rint(v).astype(int), 0, grid.size - 1) for v in grid.index(line[:, 0], line[:, 1]))
            inside &= ~wet[row, col]
        if inside.sum() < 4:
            continue
        level = ndimage.gaussian_filter1d(sample(height, grid, line[:, 0], line[:, 1]), 5, mode="nearest")
        spots.append(line[inside])
        levels.append(level[inside])
        widths.append(np.full(int(inside.sum()), 1.6 if item["type"] in WALKED else 3.5))
    if not spots:
        return height
    spots, levels, widths = np.concatenate(spots), np.concatenate(levels), np.concatenate(widths)
    row, col = grid.index(spots[:, 0], spots[:, 1])
    near = np.zeros(height.shape, bool)
    near[np.rint(row).astype(int), np.rint(col).astype(int)] = True
    near = ndimage.binary_dilation(near, iterations=int(np.ceil(8 / grid.spacing)))
    rows, cols = np.nonzero(near)
    distance, which = cKDTree(spots).query(np.stack([grid.x()[cols], grid.y()[rows]], 1), workers=4)
    t = np.clip((distance - widths[which]) / 3.5, 0, 1)
    share = 1 - t * t * (3 - 2 * t)
    result = height.copy()
    result[rows, cols] += (levels[which] - height[rows, cols]) * share
    return result


def level_sites(height: np.ndarray, grid: Grid, sites: list[dict]) -> np.ndarray:
    """Level the ground for a structure: [{"ring": [[x, y], ...], "height": z, "fade": metres}, ...], applied in order."""
    result = height.copy()
    for site in sites:
        sheet = Image.new("L", (grid.size, grid.size))
        ImageDraw.Draw(sheet).polygon([(float(c), float(r)) for r, c in (grid.index(x, y) for x, y in site["ring"])], fill=1)
        away = ndimage.distance_transform_edt(np.asarray(sheet) == 0) * grid.spacing
        t = np.clip(1 - away / max(site.get("fade", 0.0), 1e-6), 0, 1)
        result += (site["height"] - result) * (t * t * (3 - 2 * t))
    return result.astype(np.float32)


def settle(far: np.ndarray, far_grid: Grid, near: np.ndarray, near_grid: Grid, fixed: np.ndarray, reach: float = 1800) -> np.ndarray:
    """Bring the backdrop to the level of the detailed terrain around their common border.

    The backdrop shows tree tops and roofs, the terrain may show the ground. fixed marks water, which keeps its height.
    """
    gx, gy = np.meshgrid(far_grid.x(), far_grid.y())
    out = np.maximum(np.abs(gx), np.abs(gy)) - near_grid.half
    known = (out < -far_grid.spacing) & (out > -700) & ~fixed
    if known.sum() < 50:
        return far
    middle = ndimage.uniform_filter(near, max(1, int(far_grid.spacing / near_grid.spacing)))
    gap = np.zeros_like(far)
    gap[known] = np.clip(sample(middle, near_grid, gx[known], gy[known]) - far[known], -40, 40)
    weight = ndimage.gaussian_filter(known.astype(np.float32), 5)
    gap = ndimage.gaussian_filter(gap, 5) / np.maximum(weight, 1e-4)
    row, col = ndimage.distance_transform_edt(weight < 0.02, return_distances=False, return_indices=True)
    t = np.clip(1 - np.maximum(out, 0) / reach, 0, 1)
    return np.where(fixed, far, far + ndimage.gaussian_filter(gap[row, col], 3) * t * t * (3 - 2 * t)).astype(np.float32)


def tuck_under(far: np.ndarray, far_grid: Grid, near: np.ndarray, near_grid: Grid) -> np.ndarray:
    """Lower the backdrop below the detailed terrain, or tree tops in it would stick out of the ground."""
    result = far.copy()
    gx, gy = np.meshgrid(far_grid.x(), far_grid.y())
    inside = np.maximum(np.abs(gx), np.abs(gy)) < near_grid.half - far_grid.spacing
    lowest = ndimage.minimum_filter(near, int(2 * far_grid.spacing / near_grid.spacing) + 1)
    result[inside] = np.minimum(far[inside], sample(lowest, near_grid, gx[inside], gy[inside]))
    return result


def _reaches(slope: np.ndarray, grid: Grid, radii):
    """Spots around the centre that lie inside the grid, as (radius, x, y, row, column)."""
    for radius in radii:
        for angle in np.radians(np.arange(0, 360, 10)) if radius else (0.0,):
            x, y = radius * np.sin(angle), radius * np.cos(angle)
            row, col = (int(round(float(v))) for v in grid.index(x, y))
            if 8 <= row < grid.size - 8 and 8 <= col < grid.size - 8:
                yield radius, float(x), float(y), row, col


def _open_heading(height: np.ndarray, grid: Grid, x: float, y: float) -> float:
    """The direction in which the land falls away most, for a view from high ground."""
    angles = np.radians(np.arange(0, 360, 15))
    reach = np.linspace(150, 1500, 10)
    drop = [float(sample(height, grid, x + np.sin(a) * reach, y + np.cos(a) * reach).max()) for a in angles]
    return float(np.degrees(angles[int(np.argmin(drop))]))


def find_spawn(height: np.ndarray, grid: Grid, features: list[dict] = (), blocked: np.ndarray | None = None) -> dict:
    """A flat, dry spot 120-450 m from the centre that looks up at it.

    Steep mountains may have none. Then it is the least steep spot nearby, which can be the summit itself.
    """
    slope = ndimage.maximum_filter(slope_degrees(height, grid.spacing), 7)
    if blocked is not None:  # nobody can stand inside a building or on water
        slope = np.where(blocked, 90, slope)
    best = None
    for radius, x, y, row, col in _reaches(slope, grid, range(120, 460, 30)):
        if slope[row, col] > 14 or height[row, col] < 0.5:
            continue
        # Prefer low ground (the view rises), then a middle distance.
        score = float(height[row, col]) + abs(radius - 240) * 0.05
        if not visible(height, grid, (x, y), (0.0, 0.0)):
            score += 1000
        if best is None or score < best[0]:
            best = (score, x, y)
    if best is None:
        near = ndimage.uniform_filter(slope_degrees(height, grid.spacing), 5)
        spots = [(float(near[row, col]) + radius * 0.01, x, y) for radius, x, y, row, col in _reaches(slope, grid, (0, *range(6, 460, 12))) if height[row, col] >= 0.5]
        for item in features:
            if item["kind"] == "highway" and item["type"] in WALKED and item["shape"] != "point" and len(item["points"]) > 1:
                for x, y in _along(item["points"], 10.0):
                    radius = float(np.hypot(x, y))
                    if radius < 460:
                        row, col = (int(round(float(v))) for v in grid.index(x, y))
                        spots.append((float(near[row, col]) + radius * 0.01 - 12, float(x), float(y)))  # a trail is worth 12 degrees
        best = min(spots) if spots else (0.0, 0.0, 0.0)
    x, y = best[1], best[2]
    if np.hypot(x, y) < 60:
        heading = _open_heading(height, grid, x, y)
    else:
        heading = float(np.degrees(np.arctan2(-x, -y)) % 360)
    return {"x": x, "y": y, "height": float(sample(height, grid, x, y)), "heading": heading}


def hillshade(height: np.ndarray, spacing: float, azimuth: float = 315, altitude: float = 40) -> np.ndarray:
    dy, dx = np.gradient(height, spacing)
    normal = np.dstack([-dx, dy, np.ones_like(height)])
    normal /= np.linalg.norm(normal, axis=2, keepdims=True)
    a, b = np.radians(azimuth), np.radians(altitude)
    light = np.array([np.sin(a) * np.cos(b), np.cos(a) * np.cos(b), np.sin(b)])
    return np.clip(normal @ light, 0, 1)
