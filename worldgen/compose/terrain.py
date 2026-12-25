from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor

import numpy as np
import shapely
from PIL import Image, ImageDraw
from scipy import ndimage
from scipy.spatial import cKDTree
from scipy.special import ndtri
from shapely.geometry import Polygon

from ..geo import Grid


def sample(height: np.ndarray, grid: Grid, x, y) -> np.ndarray:
    row, col = np.broadcast_arrays(*grid.index(x, y))
    points = np.stack([row.ravel(), col.ravel()]).astype(float)
    return ndimage.map_coordinates(height, points, order=1, mode="nearest").reshape(row.shape)


def blend_edges(near: np.ndarray, near_grid: Grid, far: np.ndarray, far_grid: Grid, width: float) -> np.ndarray:
    """Fade the border of the near terrain into the backdrop so the seam closes."""
    return keep_edge(sample(far, far_grid, *np.meshgrid(near_grid.x(), near_grid.y())), near, near_grid, width)


def keep_edge(before: np.ndarray, after: np.ndarray, grid: Grid, width: float) -> np.ndarray:
    """The changed ground, but at the border of the map as it was before, so that a seam closed once stays closed."""
    gx, gy = np.meshgrid(grid.x(), grid.y())
    last = grid.half - grid.spacing
    inside = np.minimum(np.minimum(gx + grid.half, last - gx), np.minimum(grid.half - gy, gy + last))
    t = np.clip(inside / width, 0, 1)
    t = t * t * (3 - 2 * t)
    return (before + (after - before) * t).astype(np.float32)


def slope_degrees(height: np.ndarray, spacing: float) -> np.ndarray:
    dy, dx = np.gradient(height, spacing)
    return np.degrees(np.arctan(np.hypot(dx, dy))).astype(np.float32)


def visible(height: np.ndarray, grid: Grid, start, end, eye: float = 1.7, target: float = 8.0) -> bool:
    t = np.linspace(0.02, 0.97, 120)
    xs, ys = start[0] + (end[0] - start[0]) * t, start[1] + (end[1] - start[1]) * t
    a = float(sample(height, grid, start[0], start[1])) + eye
    b = float(sample(height, grid, end[0], end[1])) + target
    return bool(np.all(sample(height, grid, xs, ys) < a + (b - a) * t))


def comb(height: np.ndarray, grid: Grid, resolution: float) -> np.ndarray:
    """Smooth coarse height data along ridges and gullies, not across them.

    Enlarging a coarse grid turns slanting ridges into a row of beads. A ridge runs in the direction of least bending.
    """
    dy, dx = np.gradient(ndimage.gaussian_filter(height, 0.6 * resolution / grid.spacing))
    dyy, dyx = np.gradient(dy)
    dxy, dxx = np.gradient(dx)
    angle = 0.5 * np.arctan2(dxy + dyx, dxx - dyy)
    first = dxx * np.cos(angle) ** 2 + dyy * np.sin(angle) ** 2 + (dxy + dyx) * np.sin(angle) * np.cos(angle)
    second = dxx + dyy - first
    # Both axes are used, each by how little the land bends along it, so the result has no seams.
    favour = (second**2 + 1e-9) / (first**2 + second**2 + 2e-9)
    row, col = np.indices(height.shape, dtype=np.float32)
    result = np.zeros(height.shape, np.float32)
    for axis, part in ((angle, favour), (angle + np.pi / 2, 1 - favour)):
        down, right = np.sin(axis).astype(np.float32), np.cos(axis).astype(np.float32)
        total, amount = height.astype(np.float32), 1.0
        for reach in (0.35, 0.7, 1.05, 1.4):
            far, weight = reach * resolution / grid.spacing, float(np.exp(-0.5 * (reach / 0.8) ** 2))
            for sign in (-far, far):
                total = total + weight * ndimage.map_coordinates(height, [row + down * sign, col + right * sign], order=1, mode="nearest")
                amount += weight
        result += part * total / amount
    # Give summits and valley floors their height back.
    result += ndimage.gaussian_filter(height - result, 0.55 * resolution / grid.spacing)
    # A summit is known for its height, so what is still missing there comes back as a small peak.
    lost = np.where(height == ndimage.maximum_filter(height, int(6 * resolution / grid.spacing) | 1), np.maximum(height - result, 0), 0)
    width = 0.8 * resolution / grid.spacing
    return (result + ndimage.gaussian_filter(lost, width) * 2 * np.pi * width**2).astype(np.float32)


def roughen(height: np.ndarray, grid: Grid, resolution: float, bare: np.ndarray | float = 0.5) -> np.ndarray:
    """Add the relief that the height data lacks: ledges and gullies on bare cliffs, little under plants and none on flat ground.

    bare is 1 where nothing grows and 0 under dense plants, whose roots and soil smooth the ground.
    """
    if resolution <= 5:  # the large shapes are known, only what lies between the measured points is missing
        return (height + _worn(height, grid, bare)).astype(np.float32)
    height = comb(height, grid, resolution)
    steep = ndimage.gaussian_filter(slope_degrees(height, grid.spacing), 3)
    strength = 0.04 + np.clip((steep - 18) / 30, 0, 1) * (0.35 + 0.65 * bare)
    extra, wave, seed = np.zeros_like(height), min(2.0 * resolution, 48.0), 41
    while wave >= 3 * grid.spacing:
        # Folding the noise gives ridges and gullies instead of round bumps.
        extra += (0.5 - np.abs(noise(grid, wave, seed))) * wave * 0.05
        wave, seed = wave / 2, seed + 1
    layers = beds(height, grid) * 3.4
    cliff = np.clip((steep - 34) / 10, 0, 1) * np.clip(1.5 * bare, 0, 1) * np.clip(0.8 + noise(grid, 70, 63) * 0.6, 0, 1)
    return (height + extra * strength + layers * cliff + _worn(height, grid, bare)).astype(np.float32)


def beds(height: np.ndarray, grid: Grid) -> np.ndarray:
    """Hardness of the rock, -1 to 1: slightly tilted and bent beds, which stand out as ledges. land_beds() in ground_look.gdshaderinc paints the same ones."""
    x, y = np.meshgrid(grid.x().astype(np.float32) + grid.origin[0], grid.y().astype(np.float32) + grid.origin[1])
    at = height + 0.20 * x + 0.12 * y + 9 * np.sin(0.011 * x + 1.7 * np.sin(0.007 * y)) + 6 * np.sin(0.017 * y + 1.5 * np.sin(0.009 * x))
    return np.tanh(1.3 * np.sin(0.19 * at) + np.sin(0.47 * at + 1.3) + 0.7 * np.sin(0.83 * at + 2.1))


def _worn(height: np.ndarray, grid: Grid, bare: np.ndarray | float) -> np.ndarray:
    """What water and creeping soil do to slopes: troughs and ribs that run downhill in groups, and low mounds between them."""
    steep = ndimage.gaussian_filter(slope_degrees(height, grid.spacing), 4)
    lines = np.zeros_like(height)
    for wave, depth, seed in ((42.0, 0.10, 71), (19.0, 0.088, 72), (9.0, 0.077, 73)):
        run = _downhill(height, grid, wave, seed)
        some = np.clip(noise(grid, wave * 5, seed + 10) * 1.4 + 0.55, 0, 1)
        lines += (np.clip((run - 0.7) / 1.6, 0, 1) * 0.55 - np.clip((-run - 0.35) / 1.5, 0, 1.2)) * wave * depth * some
    mounds = noise(grid, 14, 81) * 0.35 + noise(grid, 7, 82) * 0.22
    # A wall would grow teeth along its edge.
    return lines * (0.55 + 0.45 * bare) * np.clip((steep - 8) / 20, 0, 1) * np.clip(1.9 - steep / 38, 0.1, 1) + mounds * np.clip((steep - 2) / 12, 0, 1) * np.clip(1.9 - steep / 38, 0.1, 1)


def _downhill(height: np.ndarray, grid: Grid, wave: float, seed: int) -> np.ndarray:
    """Noise drawn out along the way that water takes. Its patches are wave metres wide and several times as long."""
    step = max(1, int(wave / 4.5 / grid.spacing))
    part, field, reach = height[::step, ::step], noise(grid, wave, seed)[::step, ::step], 0.55 * wave / grid.spacing / step
    dy, dx = np.gradient(ndimage.gaussian_filter(part, 0.6 * wave / grid.spacing / step))
    size = np.hypot(dx, dy) + 1e-3 * grid.spacing * step
    down, right = (dy / size).astype(np.float32), (dx / size).astype(np.float32)
    shares = [1 - k / 5.5 for k in range(1, 5)]

    def trace(way: float) -> np.ndarray:
        (row, col), total = np.indices(part.shape, dtype=np.float32), 0.0
        for share in shares:
            here = [row, col]
            row = row + way * ndimage.map_coordinates(down, here, order=1, mode="nearest")
            col = col + way * ndimage.map_coordinates(right, here, order=1, mode="nearest")
            total = total + share * ndimage.map_coordinates(field, [row, col], order=1, mode="nearest")
        return total

    with ThreadPoolExecutor(2) as pool:
        total = (field + sum(pool.map(trace, (-reach, reach)))) / (0.5 * np.sqrt(1 + 2 * np.sum(np.square(shares))))
    if step == 1:
        return total.astype(np.float32)
    # Every kept point lies in the corner of its block, not in the middle.
    row, col = np.indices(height.shape, dtype=np.float32) / step
    return ndimage.map_coordinates(total, [row, col], order=1, mode="nearest").astype(np.float32)


def noise(grid: Grid, wavelength: float, seed: int) -> np.ndarray:
    """Smooth random field, roughly -1 to 1, with the given size of its patches in metres. It continues in neighbouring squares."""
    west, north = (grid.origin[0] - grid.half) / wavelength, -(grid.origin[1] + grid.half) / wavelength
    column, row = int(np.floor(west)) - 3, int(np.floor(north)) - 3
    side = grid.size * grid.spacing / wavelength
    count = int(np.ceil(side)) + 8
    field = _dice(np.arange(row, row + count)[:, None], np.arange(column, column + count)[None, :], seed)
    left, top = west - column, north - row
    return np.asarray(Image.fromarray(field).resize((grid.size, grid.size), Image.BICUBIC, box=(left, top, left + side, top + side)))


def chance(row: np.ndarray, column: np.ndarray, seed: int) -> np.ndarray:
    """Random numbers from 0 to 1 that depend only on the place."""
    with np.errstate(over="ignore"):
        code = (row.astype(np.int64).astype(np.uint64) * np.uint64(0x9E3779B97F4A7C15)) ^ (column.astype(np.int64).astype(np.uint64) * np.uint64(0xC2B2AE3D27D4EB4F)) ^ np.uint64(seed * 0x165667B19E3779F9 & 0xFFFFFFFFFFFFFFFF)
        for shift, factor in ((30, 0xBF58476D1CE4E5B9), (27, 0x94D049BB133111EB)):
            code = (code ^ (code >> np.uint64(shift))) * np.uint64(factor)
        code ^= code >> np.uint64(31)
    return (code >> np.uint64(11)).astype(np.float64) / 2.0**53


def _dice(row: np.ndarray, column: np.ndarray, seed: int) -> np.ndarray:
    """Normally spread, half as wide as usual."""
    return (0.5 * ndtri(chance(row, column, seed) * 0.9999 + 0.00005)).astype(np.float32)


WALKED = {"path", "footway", "steps", "track", "bridleway", "cycleway", "pedestrian"}


def _along(points: list, step: float = 1.0) -> np.ndarray:
    line = np.asarray(points, float)
    length = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(line, axis=0).T))])
    at = np.linspace(0, length[-1], max(2, int(length[-1] / step) + 1))
    return np.stack([np.interp(at, length, line[:, 0]), np.interp(at, length, line[:, 1])], 1)


def _ease(level: np.ndarray, step: float = 1.0, grade: float = 0.6) -> np.ndarray:
    """Limit the rise along a path: the mean of the closest gentler lines above and below."""
    at = np.arange(len(level)) * step * grade
    above = np.maximum(np.maximum.accumulate(level + at) - at, np.maximum.accumulate((level - at)[::-1])[::-1] + at)
    below = np.minimum(np.minimum.accumulate(level - at) + at, np.minimum.accumulate((level + at)[::-1])[::-1] - at)
    return (above + below) / 2


def _join(height: np.ndarray, rows: np.ndarray, cols: np.ndarray, spacing: float, grade: float = 0.8) -> np.ndarray:
    """Limit the rise between neighbouring trodden cells. Hairpins lie so close together that walls stay between them."""
    index = np.full(height.shape, -1, np.int32)
    index[rows, cols] = np.arange(len(rows))
    links = []
    for down, right in ((0, 1), (1, 0), (1, 1), (1, -1)):
        r, c = np.clip(rows + down, 0, height.shape[0] - 1), np.clip(cols + right, 0, height.shape[1] - 1)
        other = index[r, c]
        ok = (other >= 0) & (other != np.arange(len(rows)))
        links.append((np.nonzero(ok)[0], other[ok], grade * spacing * float(np.hypot(down, right))))
    above = height[rows, cols].astype(np.float64)
    below = above.copy()
    for _ in range(24):
        before = float(above.sum() - below.sum())
        for a, b, rise in links:
            for i, j in ((a, b), (b, a)):
                above[i] = np.maximum(above[i], above[j] - rise)
                below[i] = np.minimum(below[i], below[j] + rise)
        if above.sum() - below.sum() - before < 0.01:
            break
    result = height.copy()
    result[rows, cols] = (above + below) / 2
    return result


def _half_width(item: dict) -> float:
    from .ground import road_width  # imports this module

    return road_width(item) / 2 + 0.8


def lay_paths(height: np.ndarray, grid: Grid, features: list[dict], wet: np.ndarray | None = None) -> np.ndarray:
    """Level the ground across paths and roads and limit the rise along them, so they can be walked."""
    lines, dry, widths = [], [], []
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
        lines.append(line)
        dry.append(inside)
        widths.append(np.full(int(inside.sum()), 1.6 if item["type"] in WALKED else max(3.5, _half_width(item))))
    if not lines:
        return height
    spots, widths = np.concatenate([line[inside] for line, inside in zip(lines, dry)]), np.concatenate(widths)
    row, col = grid.index(spots[:, 0], spots[:, 1])
    near = np.zeros(height.shape, bool)
    near[np.rint(row).astype(int), np.rint(col).astype(int)] = True
    near = ndimage.binary_dilation(near, iterations=int(np.ceil(12 / grid.spacing)))
    rows, cols = np.nonzero(near)
    # A place belongs to the line whose edge is closest: all of a road is level, also where a footpath runs along its kerb.
    places = np.stack([grid.x()[cols], grid.y()[rows]], 1)
    drive, walk = np.nonzero(widths > 2)[0], np.nonzero(widths <= 2)[0]
    beside, which = np.full(len(places), np.inf), np.zeros(len(places), int)
    for some in (drive, walk):
        if len(some):
            distance, found = cKDTree(spots[some]).query(places, workers=4)
            closer = distance - widths[some][found] < beside
            which = np.where(closer, some[found], which)
            beside = np.minimum(beside, distance - widths[some][found])
    # Pavements lie as high as their road; the bank begins behind them.
    kerb, held = np.zeros(len(walk), int), np.zeros(len(walk))
    if len(drive) and len(walk):
        distance, found = cKDTree(spots[drive]).query(spots[walk], workers=4)
        kerb = drive[found]
        held = np.clip((4.0 - (distance - widths[kerb])) / 2.0, 0, 1)
    result = height.copy()
    stops = np.cumsum([0, *(int(inside.sum()) for inside in dry)])
    level = sample(height, grid, spots[:, 0], spots[:, 1])
    for blur in (5, 2, 2):  # later rounds settle crossings and hairpins, where paths pull at each other. Flat streets too: whether one is flat, two squares may see differently
        for k in range(len(lines)):
            part = slice(stops[k], stops[k + 1])
            at = np.arange(len(lines[k]))
            whole = ndimage.gaussian_filter1d(np.interp(at, at[dry[k]], level[part]), blur, mode="nearest")  # straight across water
            level[part] = (_ease(whole) if np.abs(np.diff(whole)).max() > 0.5 else whole)[dry[k]]
        off = level[kerb] - level[walk]
        level[walk] += off * held * (np.abs(off) < 3.0)
        change = level[which] - height[rows, cols]
        t = np.clip(beside / np.clip(np.abs(change), 3.5, 8), 0, 1)  # the bank is as wide as it is high, so it is no wall
        result[rows, cols] = height[rows, cols] + change * (1 - t * t * (3 - 2 * t))
        level = sample(result, grid, spots[:, 0], spots[:, 1])
    trodden = beside < 1.75
    return _join(result, rows[trodden], cols[trodden], grid.spacing)


ROADSIDE = 4.0  # metres beside a road in which the ground may go over to a levelled place


def _plane(height: np.ndarray, inside: np.ndarray, grid: Grid, even: float) -> np.ndarray:
    """The plane that lies closest to the ground inside, flatter than the ground if that is steep."""
    row, col = np.indices(height.shape, dtype=float) * grid.spacing
    row, col = row - row[inside].mean(), col - col[inside].mean()
    middle = height[inside].mean()
    fall = np.linalg.lstsq(np.column_stack([row[inside], col[inside]]), height[inside] - middle, rcond=None)[0] if inside.sum() > 3 else np.zeros(2)
    steep = float(np.hypot(*fall))
    fall = fall * min(1.0, (0.05 + even * max(steep - 0.05, 0.0)) / max(steep, 1e-6))
    return middle + fall[0] * row + fall[1] * col


def _ramp(grid: Grid, rows: slice, cols: slice, ramp: list) -> np.ndarray:
    """Heights between places on a line, see level_sites()."""
    x, y = np.meshgrid(grid.x()[cols], grid.y()[rows])
    places = np.array(ramp, float)
    way = places[-1, :2] - places[0, :2]
    way /= max(np.hypot(*way), 1e-9)
    along = (places[:, :2] - places[0, :2]) @ way
    return np.interp((x - places[0, 0]) * way[0] + (y - places[0, 1]) * way[1], along, places[:, 2])


def level_sites(height: np.ndarray, grid: Grid, sites: list[dict]) -> np.ndarray:
    """Level the ground for a structure: [{"ring": [[x, y], ...], "height": z, "fade": metres}, ...], applied in order. "only": "cut" lowers it and never fills.

    "even" instead of "height" lays a plane through what is there, which falls by that share of the steepness beyond 5 % only.
    "ramp" instead of it, [[x, y, z], ...] along a line, climbs evenly from each place to the next and is level before the first and behind the last.
    "keep" are outlines of roads beside it, towards which the change dies out. A cut reaches its whole ring all the same, for a house stands there,
    unless it has a "wall" as well, outlines again: only inside of them a cut goes before the roads and the width of one cell beside them."""
    result = height.copy()
    for site in sites:
        spots = np.array([grid.index(x, y) for x, y in site["ring"]], float)
        reach = int(site.get("fade", 0.0) / grid.spacing) + 3  # nothing changes beyond the fade
        (r0, c0), (r1, c1) = (np.clip(v, 0, grid.size).astype(int) for v in (spots.min(0) - reach, spots.max(0) + reach + 1))
        if r1 <= r0 or c1 <= c0:
            continue
        sheet = Image.new("L", (int(c1 - c0), int(r1 - r0)))
        ImageDraw.Draw(sheet).polygon([(float(c - c0), float(r - r0)) for r, c in spots], fill=1)
        if sheet.getbbox() is None:
            continue
        away = ndimage.distance_transform_edt(np.asarray(sheet) == 0) * grid.spacing
        t = np.clip(1 - away / max(site.get("fade", 0.0), 1e-6), 0, 1)
        part = result[r0:r1, c0:c1]
        t = t * t * (3 - 2 * t)
        cut = site.get("only") == "cut"
        if site.get("keep"):
            sheet = Image.new("L", sheet.size)
            for ring in site["keep"]:
                ImageDraw.Draw(sheet).polygon([(float(c - c0), float(r - r0)) for r, c in (grid.index(x, y) for x, y in ring)], fill=1)
            if sheet.getbbox():
                free = np.clip(ndimage.distance_transform_edt(np.asarray(sheet) == 0) * grid.spacing / ROADSIDE, 0, 1)
                t = np.where(cut & (away == 0), t, t * free * free * (3 - 2 * free))
                if site.get("wall"):
                    x, y = np.meshgrid(grid.x()[c0:c1], grid.y()[r0:r1])
                    roads, wall = (shapely.union_all([Polygon(ring).buffer(wide) for ring in site[k]]) for k, wide in (("keep", grid.spacing), ("wall", 0.0)))
                    t[shapely.contains_xy(roads, x, y) & ~shapely.contains_xy(wall, x, y)] = 0
        change = (_plane(part, away == 0, grid, site["even"]) if "even" in site else _ramp(grid, slice(r0, r1), slice(c0, c1), site["ramp"]) if "ramp" in site else site["height"]) - part
        part += (np.minimum(change, 0) if cut else change) * t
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


def enclosed(blocked: np.ndarray, height: np.ndarray, grid: Grid, smallest: float = 8000.0) -> np.ndarray:
    """Blocked cells plus the yards that nobody could walk out of."""
    free = ~blocked & (slope_degrees(height, grid.spacing) < 40)
    label, count = ndimage.label(free)
    if not count:
        return blocked
    size = np.bincount(label.ravel()) * grid.spacing**2
    size[0] = 0
    small = size < smallest
    return blocked | small[label] if (~small).any() else blocked


def view_spawn(height: np.ndarray, grid: Grid, spot, target, blocked: np.ndarray) -> dict | None:
    """The free place closest to a known viewpoint, facing the sight."""
    row, col = np.nonzero(~blocked)
    if not row.size:
        return None
    x, y = grid.x()[col], grid.y()[row]
    away = np.hypot(x - spot[0], y - spot[1])
    i = int(away.argmin())
    if away[i] > 120:
        return None
    x, y = float(x[i]), float(y[i])
    return {"x": x, "y": y, "height": float(sample(height, grid, x, y)), "heading": float(np.degrees(np.arctan2(target[0] - x, target[1] - y)) % 360)}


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
