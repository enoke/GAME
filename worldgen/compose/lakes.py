"""Lakes: where they are, how high their surface lies, and a bed below it.

Elevation data shows the water surface, not the bed. A lake is recognised by that
surface: it is level, while a river drops along its course. The land cover map and
OpenStreetMap say where water is; without them a perfectly level area is enough,
because the source of the backdrop levels every lake it knows.

Order: find() on the heights as downloaded, then carve() on both grids, then blend
the near terrain into the backdrop, then export() and shore_spawn().
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage
from scipy.spatial import cKDTree

from ..geo import Grid
from ..sources import landcover as lc
from .terrain import sample, slope_degrees

SMALLEST = 4000.0  # square metres; smaller ponds are left to the ground texture
SMALLEST_FAR = 60000.0
NARROWEST = 9.0  # metres from the middle to the shore; thinner water is a stream
WADE = 1.3  # depth at which a walker stops sinking
CELL = 4.0  # metres per pixel of the depth map
LARGEST_MAP = 1600
SHORE_SLOPE = 0.10
ISLAND = 120.0  # square metres
SEA_LEVELS = (0.0, -12.0)  # open sea as downloaded, and after package.py lowered it
ALL = np.ones((3, 3), bool)
WALKWAYS = ("footway", "path", "cycleway", "pedestrian", "viewpoint", "steps")


# ---------------------------------------------------------------- finding

def _polygons(features, grid: Grid) -> tuple[list[tuple[np.ndarray, str]], np.ndarray]:
    """Lakes of the map as masks with their names, and one mask of all rivers. Inner rings are islands."""
    result, rivers = [], np.zeros((grid.size, grid.size), bool)
    for item in features or ():
        tags = item.get("tags", {})
        water = (item["kind"] == "natural" and item["type"] == "water") or item["type"] == "reservoir"
        moving = tags.get("water") in ("river", "stream", "canal", "ditch", "basin", "fountain", "wastewater")
        if not water or item["shape"] != "area" or tags.get("intermittent") == "yes":
            continue
        sheet = Image.new("L", (grid.size, grid.size))
        pen = ImageDraw.Draw(sheet)

        def pixels(ring):
            return [(float(c), float(r)) for r, c in (grid.index(x, y) for x, y in ring)]

        pen.polygon(pixels(item["points"]), fill=1)
        for hole in item.get("holes") or ():
            if len(hole) > 2:
                pen.polygon(pixels(hole), fill=0)
        mask = np.array(sheet, bool)
        if moving:
            rivers |= mask
        elif mask.any():
            result.append((mask, tags.get("name", "")))
    return result, rivers


def _parts(mask: np.ndarray, smallest: float):
    """Connected areas as (slices, mask inside the slices), largest first."""
    label, count = ndimage.label(mask, ALL)
    if not count:
        return []
    sizes = np.bincount(label.ravel())[1:]
    boxes = ndimage.find_objects(label)
    return [(boxes[i], label[boxes[i]] == i + 1) for i in np.argsort(sizes)[::-1] if sizes[i] >= smallest]


def _surface(height: np.ndarray, mask: np.ndarray, spacing: float) -> tuple[float, float, float]:
    """Level of a water area, its drop from end to end, and how uneven it is."""
    # The rim mixes water and bank, so look at the inside.
    deep = ndimage.distance_transform_edt(np.pad(mask, 1))[1:-1, 1:-1]
    core = deep >= min(deep.max() * 0.6, max(15.0 / spacing, 1.5))
    row, col = np.nonzero(core)
    values = height[core].astype(float)
    if values.size > 20000:
        keep = np.random.default_rng(0).choice(values.size, 20000, replace=False)
        row, col, values = row[keep], col[keep], values[keep]
    level = float(np.median(values))
    if values.size < 6:
        return level, 0.0, float(np.ptp(values))
    r, c = (row - row.mean()) * spacing, (col - col.mean()) * spacing
    trusted = np.abs(values - level) <= max(1.0, 3 * float(np.median(np.abs(values - level))))
    plane = np.linalg.lstsq(np.stack([r, c, np.ones_like(r)], 1)[trusted], values[trusted], rcond=None)[0]
    drop = float(np.hypot(plane[0], plane[1]) * max(np.ptp(r), np.ptp(c)))
    low, high = np.percentile(values, [10, 90])
    return level, drop, float(high - low)


def _level_areas(height: np.ndarray, spacing: float) -> np.ndarray:
    """Cells in a completely level neighbourhood. Real ground is never that even."""
    limit = 0.02 if spacing > 10 else 0.012 * spacing
    even = ndimage.maximum_filter(height, 3) - ndimage.minimum_filter(height, 3) <= limit
    return ndimage.binary_dilation(even, ALL) & (np.abs(height - ndimage.median_filter(height, 3)) <= limit)


def _far_lakes(far: np.ndarray, grid: Grid, cover: np.ndarray | None) -> list[dict]:
    land = ~np.isin(far, SEA_LEVELS)
    even = _level_areas(far, grid.spacing) & land
    result = []
    for box, mask in _parts(even, 0.5 * SMALLEST_FAR / grid.spacing**2):
        level, drop, uneven = _surface(far[box], mask, grid.spacing)
        if uneven > 0.5 or drop > 0.6:
            continue
        whole = np.zeros(far.shape, bool)
        whole[box] = mask & (np.abs(far[box] - level) < 1.5)
        if cover is not None:
            # Some ground is this even without water. Reeds and floating plants may hide part of a lake.
            water = cover == lc.WATER
            if water[whole].mean() < 0.4:
                continue
            whole = ndimage.binary_propagation(whole, mask=whole | (water & (np.abs(far - level) < 1)), structure=ALL)
            # A slow river is a row of level steps. A lake has one level.
            if (even & whole & (np.abs(far - level) > 0.2)).sum() > 0.08 * whole.sum():
                continue
        if whole.sum() * grid.spacing**2 >= SMALLEST_FAR and not any((k["far"] & whole).any() for k in result):
            result.append({"level": level, "far": whole})
    return result


def _grow(core: np.ndarray, height: np.ndarray, level: float, spacing: float) -> np.ndarray:
    """Add level cells that join the water: floating plants, boats and piers hide it from above."""
    calm = np.abs(ndimage.uniform_filter(height, 3) - level) <= 0.3
    calm &= ndimage.uniform_filter(np.abs(height - level), max(3, int(12 / spacing) | 1)) <= 0.25
    return core | ndimage.binary_propagation(core & calm, mask=calm, structure=ALL)


def _tidy(mask: np.ndarray, height: np.ndarray, level: float, spacing: float, keep: np.ndarray | None = None) -> np.ndarray:
    """Close narrow gaps and fill the holes that are not islands."""
    reach = max(1, round(6 / spacing))
    closed = ndimage.binary_closing(np.pad(mask, reach + 1, mode="edge"), ALL, iterations=reach)
    mask = closed[reach + 1:-reach - 1, reach + 1:-reach - 1]
    if keep is not None:
        mask &= ~keep
    holes, count = ndimage.label(ndimage.binary_fill_holes(mask) & ~mask)
    if count:
        size = np.bincount(holes.ravel(), minlength=count + 1) * spacing**2
        top = np.concatenate([[0], np.atleast_1d(ndimage.maximum(height, holes, range(1, count + 1)))])
        island = (size >= ISLAND) & (top > level + 0.7)
        if keep is not None:
            island[np.unique(holes[keep])] = True
        fill = ~island
        fill[0] = False
        mask = mask | fill[holes]
    return mask


def _colour(lake: dict, reflect, far_reflect) -> list[float]:
    """Colour of the water from space, or a dark blue-green."""
    for picture, mask, rim in ((reflect, lake["near"], 5), (far_reflect, lake["far"], 1)):
        if picture is None or not mask.any():
            continue
        inner = ndimage.binary_erosion(mask, ALL, iterations=rim)
        pixels = picture[..., :3][inner if inner.sum() > 30 else mask]
        pixels = pixels[np.isfinite(pixels).all(1)]
        if len(pixels) > 20:
            return [round(float(np.clip(v, 0.004, 0.2)), 4) for v in np.median(pixels, axis=0)]
    return [0.012, 0.035, 0.036]


def find(near: np.ndarray, near_grid: Grid, cover: np.ndarray | None, far: np.ndarray, far_grid: Grid, far_cover: np.ndarray | None,
         features=(), reflect: np.ndarray | None = None, far_reflect: np.ndarray | None = None, label: str = "") -> list[dict]:
    """Every lake with its level and its masks on both grids. Pass None for a cover map that could not be fetched.

    The heights must be as downloaded: added relief would hide the level surface.
    """
    spacing = near_grid.spacing
    lakes = _far_lakes(far, far_grid, far_cover)
    drawn, rivers = _polygons(features, near_grid)
    coast = float((np.isin(far, SEA_LEVELS)).mean()) > 0.002
    lakes = [lake for lake in lakes if not (coast and abs(lake["level"]) < 1.2)]  # lagoons belong to the sea
    if cover is None:
        seen = _level_areas(ndimage.gaussian_filter(near, 1.0), spacing)
    else:
        seen = cover == lc.WATER
    for mask, _ in drawn:
        seen = seen | mask
    seen = seen | rivers

    # The backdrop cell under every row and column of the near grid.
    row0, col0 = far_grid.index(near_grid.x()[0], near_grid.y()[0])
    steps = np.arange(near_grid.size) * spacing / far_grid.spacing
    rows, cols = (np.clip(np.rint(start + steps), 0, far_grid.size - 1).astype(int) for start in (row0, col0))

    # Without a cover map, small level areas are as likely to be fields as ponds.
    smallest = SMALLEST if cover is not None else 12 * SMALLEST
    for box, mask in _parts(ndimage.binary_closing(seen, ALL, iterations=2) | seen, smallest / spacing**2):
        if ndimage.distance_transform_edt(np.pad(mask, 1)).max() * spacing < NARROWEST:
            continue
        level, drop, uneven = _surface(near[box], mask, spacing)
        if min(abs(level - s) for s in SEA_LEVELS) < (1.2 if coast else 0.05):
            continue
        window = np.ix_(rows[box[0]], cols[box[1]])
        lake = next((k for k in lakes if abs(k["level"] - level) < (0.8 if "near" in k else 6) and (k["far"][window] & mask).sum() > 0.2 * mask.sum()), None)
        if lake is None:
            # Unknown to the backdrop, so the near heights alone must show a level surface.
            # A dammed river in a town can be as level as a lake. Bridges and quays disturb its heights, so look at the middle half.
            river = (rivers[box] & mask).sum() > 0.4 * mask.sum()
            low, high = np.percentile(near[box][ndimage.binary_erosion(mask, ALL, iterations=2)], [25, 75] if river else [10, 90])
            if drop > 0.6 or high - low > (0.6 if river else 0.9):
                continue
            lake = {"level": level, "far": np.zeros(far.shape, bool), "river": river}
            lakes.append(lake)
        whole = lake.setdefault("near", np.zeros(near.shape, bool))
        if not whole.any():
            lake["level"] = level  # largest part first; the finer survey gives the better level
        # Cover maps blur the shore, so allow some height there. Level ground alone must have the level of the lake.
        close = np.abs(near[box] - lake["level"]) < (0.6 if cover is None else 5.0)
        whole[box] |= mask & (close | rivers[box] if lake.get("river") else close)  # bridges in the survey stand above a river

    gx, gy = np.meshgrid(far_grid.x(), far_grid.y())
    inside = np.maximum(np.abs(gx), np.abs(gy)) < near_grid.half - far_grid.spacing / 2
    middle = tuple(int(v) for v in near_grid.index(0, 0))
    result = []
    for lake in sorted(lakes, key=lambda k: -float(k["near"].sum()) if "near" in k else 0.0):
        mask, islands, covered = lake.get("near"), None, 0
        if mask is None:
            mask = np.zeros(near.shape, bool)
        else:
            wet = mask
            if not lake.get("river"):
                mask = _grow(mask, near, lake["level"], spacing)
            whole = int(mask.sum())
            for area, name in drawn:
                shared = int((area & mask).sum())
                if shared <= max(0.5 * area.sum(), covered):
                    continue
                covered = shared
                lake["name"] = name
                if shared > 0.75 * whole:
                    # This shore was drawn by hand, which is finer than 10 m land cover. Keep level water beyond it,
                    # but not a lawn that is as level and only grew on to it.
                    islands = ndimage.binary_fill_holes(area) & ~area
                    beyond = wet & ~ndimage.binary_dilation(area | islands, ALL, iterations=int(40 / spacing)) & (np.abs(near - lake["level"]) < 0.3)
                    mask = area | beyond
            mask = _tidy(mask, near, lake["level"], spacing, islands)
        same = next((k for k in result if (k["near"] & mask).sum() > 0.3 * mask.sum() > 0), None)
        if same is not None:
            continue  # another arm of a lake that is already complete
        lake["near"] = mask
        if mask.any():
            # Where both grids exist, the backdrop takes over the shore of the near grid.
            share = ndimage.uniform_filter(mask.astype(np.float32), round(far_grid.spacing / spacing))
            lake["far"] = np.where(inside, sample(share, near_grid, gx, gy) > 0.5, lake["far"])
        beyond = (lake["far"] & ~inside).sum() if mask.any() else lake["far"].sum()
        area = float(mask.sum() * spacing**2 + beyond * far_grid.spacing**2)
        if area < SMALLEST:
            continue
        lake.update(area=area, deepest=float(np.clip(1.5 + 0.65 * np.sqrt(area / 1e4), 1.5, 30)), name=lake.get("name", ""), touches=bool(mask.any()))
        if not lake["name"] and label and mask[middle[0] - 5:middle[0] + 6, middle[1] - 5:middle[1] + 6].any():
            lake["name"] = label
        lake["colour"] = _colour(lake, reflect, far_reflect)
        result.append(lake)
    return sorted(result, key=lambda lake: (not lake["touches"], -lake["area"]))


# ---------------------------------------------------------------- shaping

def _signed_distance(mask: np.ndarray, spacing: float) -> np.ndarray:
    """Metres to the shore: positive in the water, negative on land. Smoothed on the fine grid, so the shore is a curve."""
    inside = ndimage.distance_transform_edt(mask) - 0.5
    outside = ndimage.distance_transform_edt(~mask) - 0.5
    distance = np.where(mask, inside, -outside).astype(np.float32) * spacing
    return ndimage.gaussian_filter(distance, 1.6) if spacing < 10 else distance


def carve(height: np.ndarray, grid: Grid, lakes: list[dict]) -> np.ndarray:
    """Dig the bed of every lake, and lift banks that would lie below the water."""
    height = height.copy()
    fine = grid.spacing < 10
    for lake in lakes:
        mask = lake["near" if fine else "far"]
        rows, cols = np.nonzero(mask.any(1))[0], np.nonzero(mask.any(0))[0]
        if not rows.size:
            continue
        pad = max(3, int(40 / grid.spacing))
        box = (slice(max(rows[0] - pad, 0), rows[-1] + pad + 1), slice(max(cols[0] - pad, 0), cols[-1] + pad + 1))
        # The edge of the grid is not a shore. Water that reaches it goes on beyond.
        extra = max(4, int(300 / grid.spacing))
        distance = _signed_distance(np.pad(mask[box], extra, mode="edge"), grid.spacing)[extra:-extra, extra:-extra]
        land, level, deepest = height[box], lake["level"], lake["deepest"]
        depth = deepest * (1 - np.exp(-np.maximum(distance, 0) * SHORE_SLOPE / deepest))
        if not fine:
            depth = np.maximum(depth, min(2.0, deepest))
        bank = 14.0 if fine else 1.5 * grid.spacing
        lifted = np.maximum(land, level + np.clip(-distance * SHORE_SLOPE, 0.0, 0.8))
        # An island may be too small for the survey, which then shows it as water. Lift all of it.
        enclosed = ndimage.binary_fill_holes(mask[box]) & ~mask[box]
        shore = np.where((distance > -bank) | enclosed, lifted, land)
        height[box] = np.where(distance > 0, np.minimum(land, level - depth), shore)
    return height


# ---------------------------------------------------------------- output

def _trace(area: np.ndarray, x0: float, y0: float, cell: float) -> list:
    """The border cells of an area in walking order, thinned to about one point per 25 m."""
    area = np.pad(area, 1)
    start = tuple(int(v) for v in np.argwhere(area)[0])
    steps = [(-1, 0), (-1, 1), (0, 1), (1, 1), (1, 0), (1, -1), (0, -1), (-1, -1)]
    here, back, ring = start, 6, []
    for _ in range(4 * int(area.sum()) + 8):
        ring.append(here)
        for k in range(1, 9):
            direction = (back + k) % 8
            following = (here[0] + steps[direction][0], here[1] + steps[direction][1])
            if area[following]:
                here, back = following, (direction + 4) % 8
                break
        else:
            break
        if here == start and len(ring) > 2:
            break
    thin = ring[::max(1, round(25 / cell))]
    return [[round(float(x0 + (c - 1) * cell), 1), round(float(y0 - (r - 1) * cell), 1)] for r, c in thin]


def _rings(mask: np.ndarray, x0: float, y0: float, cell: float) -> tuple[list, list]:
    """Outline and islands of the largest water area, in local metres."""
    label, count = ndimage.label(mask)
    if not count:
        return [], []
    main = label == int(np.argmax(np.bincount(label.ravel())[1:])) + 1
    filled = ndimage.binary_fill_holes(main)
    holes, count = ndimage.label(filled & ~main)
    sizes = np.bincount(holes.ravel())
    return _trace(filled, x0, y0, cell), [_trace(holes == i, x0, y0, cell) for i in range(1, count + 1) if sizes[i] * cell**2 >= ISLAND]


def _floor(deep: np.ndarray, x0: float, y0: float, cell: float) -> list:
    """Rectangles [x, z, width, length] over the deep water: the floor on which a walker wades."""
    step = max(1, round(8 / cell))
    rows, cols = (n // step for n in deep.shape)
    tiles = deep[:rows * step, :cols * step].reshape(rows, step, cols, step).any((1, 3))
    size, open_runs, done = step * cell, {}, []
    for r in range(rows + 1):
        line = tiles[r].astype(np.int8) if r < rows else np.zeros(cols, np.int8)
        change = np.diff(np.concatenate([[0], line, [0]]))
        runs = set(zip(np.nonzero(change == 1)[0].tolist(), np.nonzero(change == -1)[0].tolist()))
        for run in [k for k in open_runs if k not in runs]:
            first = open_runs.pop(run)
            done.append([round(float(x0 + (run[0] * step - 0.5) * cell), 1), round(float(-y0 + (first * step - 0.5) * cell), 1),
                         float((run[1] - run[0]) * size), float((r - first) * size)])
        for run in runs:
            open_runs.setdefault(run, r)
    return done


def export(folder: Path, lakes: list[dict], near: np.ndarray, near_grid: Grid, far: np.ndarray, far_grid: Grid) -> list[dict]:
    """Write one depth map per lake from the finished terrain. Returns the entries for scene.json.

    A pixel holds the square root of the depth; 255 is the deepest point and 0 is not water.
    """
    for old in folder.glob("lake_*.png"):
        old.unlink()
    entries = []
    for lake in lakes:
        spans = []
        for key, grid in (("near", near_grid), ("far", far_grid)):
            row, col = np.nonzero(lake[key].any(1))[0], np.nonzero(lake[key].any(0))[0]
            if row.size:
                gap = grid.spacing + 24
                spans.append((grid.x()[col[0]] - gap, grid.x()[col[-1]] + gap, grid.y()[row[-1]] - gap, grid.y()[row[0]] + gap))
        west, east = min(s[0] for s in spans), max(s[1] for s in spans)
        south, north = min(s[2] for s in spans), max(s[3] for s in spans)
        cell = CELL if lake["touches"] else far_grid.spacing / 4
        cell = float(max(cell, np.ceil(max(east - west, north - south) / LARGEST_MAP / 2) * 2))
        width, length = int((east - west) / cell) + 1, int((north - south) / cell) + 1
        gx, gy = np.meshgrid(west + cell * np.arange(width), north - cell * np.arange(length))
        outward = np.maximum(np.abs(gx), np.abs(gy))
        close = outward < near_grid.half - 2 * near_grid.spacing
        ground = sample(far, far_grid, gx, gy)
        # The 60 m shore of the backdrop is coarse, so there the water may reach one cell beyond the mask.
        # carve() lifted exactly these cells. Further out the land may drop, as it does below a dam.
        reach = sample(ndimage.binary_dilation(lake["far"], ALL).astype(np.float32), far_grid, gx, gy) > 0.97
        if lake["touches"]:
            fine = ndimage.binary_dilation(lake["near"], ALL, iterations=int(10 / near_grid.spacing)).astype(np.float32)
            ground = np.where(close, sample(near, near_grid, gx, gy), ground)
            seam = outward > near_grid.half - 170  # here the near terrain fades into the backdrop
            reach = np.where(close, (sample(fine, near_grid, gx, gy) > 0.5) | (seam & reach), reach)
        depth = np.where(reach, np.maximum(lake["level"] - ground, 0), 0)
        if depth.max() <= 0.05:
            continue
        # A thin rim of "just wet" carries the surface into the bank, where the terrain hides its edge.
        rim = reach & ndimage.binary_dilation(depth > 0, ALL, iterations=max(2, int(8 / cell)))
        code = np.where(rim, np.maximum(np.sqrt(depth / depth.max()) * 255, 1), 0)
        name = f"lake_{len(entries)}.png"
        Image.fromarray(np.rint(code).astype(np.uint8)).save(folder / name)
        outline, islands = _rings(depth > 0, west, north, cell)
        entries.append({
            "name": lake["name"], "level": round(lake["level"], 2), "area": round(lake["area"]), "deepest": round(float(depth.max()), 2), "colour": lake["colour"],
            "map": name, "x": round(float(west), 2), "z": round(float(-north), 2), "cell": cell, "width": width, "length": length,
            "walkable": lake["touches"], "wade": WADE, "floor": _floor((depth > WADE - 0.05) & close, west, north, cell) if lake["touches"] else [],
            "outline": outline, "islands": islands})
    return entries


# ---------------------------------------------------------------- start point

def shore_spawn(height: np.ndarray, grid: Grid, far: np.ndarray, far_grid: Grid, lakes: list[dict], features=(), blocked: np.ndarray | None = None) -> dict | None:
    """A dry, even spot at the water, looking over the widest water towards the grandest mountains.

    For a place that is a lake or lies within 400 m of one. Give the finished terrain, and
    the mask of what stands on it (buildings).
    Returns None when no lake is that close.
    """
    step = 4
    middle = tuple(int(v) // step for v in grid.index(0, 0))
    chosen = None
    for lake in lakes:
        if lake["touches"] and not lake.get("river"):
            gap = ndimage.distance_transform_edt(~lake["near"][::step, ::step]) * grid.spacing * step
            away = float(gap[middle])
            if away <= 400 and (chosen is None or away < chosen[1]):
                chosen = (lake, away, gap)
    if chosen is None:
        return None
    lake, away, gap = chosen
    level, half = lake["level"], grid.half
    slope = ndimage.maximum_filter(slope_degrees(height, grid.spacing), 5)[::step, ::step]
    low = height[::step, ::step]
    # Leave out small islands, because the player could not walk on from there.
    label, _ = ndimage.label(low > level + 0.15)
    big = np.bincount(label.ravel()) * (grid.spacing * step) ** 2 > 30000
    big[0] = False
    gx, gy = np.meshgrid(grid.x()[::step], grid.y()[::step])
    shore = big[label] & (gap > 4) & (gap <= 30) & (low < level + 9) & (np.maximum(np.abs(gx), np.abs(gy)) < half - 220)
    if blocked is not None:
        shore &= ~ndimage.binary_dilation(blocked, ALL, iterations=int(8 / grid.spacing))[::step, ::step]
    if away > 0:
        shore &= np.hypot(gx, gy) < 500
    for steepest in (13, 20, 30):
        row, col = np.nonzero(shore & (slope < steepest))
        if row.size:
            break
    else:
        return None
    if row.size > 700:
        keep = np.random.default_rng(0).choice(row.size, 700, replace=False)
        row, col = row[keep], col[keep]
    x, y = gx[row, col], gy[row, col]

    angles = np.radians(np.arange(0, 360, 10))
    reach = np.concatenate([np.arange(20, 400, 20), np.arange(400, 2600, 60)])
    distant = np.concatenate([np.arange(300, 2000, 150), np.arange(2000, 26000, 500)])
    eye = (low[row, col] + 1.7)[:, None]
    wet_near, wet_far = lake["near"].astype(np.float32), lake["far"].astype(np.float32)
    fetch, rise = np.zeros((row.size, angles.size)), np.zeros((row.size, angles.size))
    for k, angle in enumerate(angles):
        px, py = x[:, None] + np.sin(angle) * reach, y[:, None] + np.cos(angle) * reach
        inside = np.maximum(np.abs(px), np.abs(py)) < half - 4
        wet = np.where(inside, sample(wet_near, grid, px, py), sample(wet_far, far_grid, px, py)) > 0.5
        ground = np.where(inside, sample(height, grid, px, py), sample(far, far_grid, px, py))
        # Water counts until land taller than the eye blocks the view.
        clear = np.cumsum(ground > eye + 1, axis=1) == 0
        fetch[:, k] = (wet & clear) @ np.gradient(reach)
        qx, qy = x[:, None] + np.sin(angle) * distant, y[:, None] + np.cos(angle) * distant
        # The skyline: a distant peak counts more than a near hill that looks equally high.
        steep = np.degrees(np.arctan((sample(far, far_grid, qx, qy) - eye) / distant))
        top = steep.argmax(1)
        rise[:, k] = np.clip(steep[np.arange(row.size), top], 0, 20) * np.sqrt(distant[top] / 1000)

    def view(values: np.ndarray) -> np.ndarray:
        """One look covers about 70 degrees, which is seven directions. The middle counts most."""
        share = np.array([0.4, 0.7, 0.9, 1.0, 0.9, 0.7, 0.4])
        return sum(np.roll(values, shift, axis=1) * share[shift + 3] for shift in range(-3, 4)) / share.sum()

    value = np.minimum(view(fetch), 1500) + 45 * np.minimum(view(rise), 40)
    # Close to the water is better than high above it.
    best = value.max(1) - 60 * np.maximum(low[row, col] - level - 1.5, 0)
    paths = [p for item in features or () if item["kind"] in ("highway", "tourism") and item["type"] in WALKWAYS for p in item["points"]]
    if paths:
        best = best * np.where(cKDTree(np.array(paths)).query(np.stack([x, y], 1))[0] < 25, 1.25, 1.0)
    i = int(np.argmax(best))
    return {"x": float(x[i]), "y": float(y[i]), "height": float(sample(height, grid, x[i], y[i])), "heading": float(np.degrees(angles[int(np.argmax(value[i]))]))}
