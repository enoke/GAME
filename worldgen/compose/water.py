"""Water of a region: ponds and lakes, rivers that fall along their course, brooks and the sea.

plan() looks at the whole region once and gives every body of water its level, so that all squares agree.
apply() then cuts the beds into the ground of one square, and surface() builds the sheet of water for the game.
"""

from __future__ import annotations

import numpy as np
import shapely
from PIL import Image, ImageDraw
from scipy import ndimage
from scipy.spatial import cKDTree
from shapely.geometry import LineString, Polygon

from ..geo import Grid
from .terrain import _along, sample

FLOWING = {"river", "stream", "canal", "ditch", "drain", "stream_pool"}
WIDTH = {"river": 10.0, "canal": 5.0, "stream": 3.0}
STEP = 10.0  # metres between the points of a course
SHIFT = np.arange(-32.0, 33.0, 8.0)  # how far a course may be moved sideways to run in the valley of the height data
BANK = 14.0
REACH = 26.0
DRY = -1e5
SHEET = 4  # cells of the terrain per cell of the sheet of water


def _is_water(item: dict) -> bool:
    return (item["kind"] == "natural" and item["type"] == "water") or item["type"] in ("reservoir", "riverbank", "basin", "salt_pond")


def _shape(item: dict):
    shape = Polygon(item["points"], [h for h in item.get("holes") or () if len(h) > 3])
    return shape if shape.is_valid else shape.buffer(0)


def _courses(features: list[dict]) -> list[tuple[str, LineString]]:
    """Lines of running water, joined where one follows the other. The map draws them downstream."""
    result = []
    for kind in WIDTH:
        lines = [LineString(f["points"]) for f in features if f["kind"] == "waterway" and f["type"] == kind and f["shape"] == "line" and len(f["points"]) > 1 and f["tags"].get("tunnel", "no") == "no"]
        if lines:
            merged = shapely.line_merge(shapely.multilinestrings(lines), directed=True)
            result += [(kind, line) for line in getattr(merged, "geoms", [merged]) if line.length > 25]
    order = {"river": 0, "canal": 1, "stream": 1}
    return sorted(result, key=lambda c: (order[c[0]], -c[1].length))


def _valley(line: np.ndarray, height) -> np.ndarray:
    """Move a course sideways to the lowest ground beside it, without jumps."""
    ahead = np.gradient(line, axis=0)
    ahead /= np.maximum(np.hypot(*ahead.T), 1e-6)[:, None]
    side = np.column_stack([-ahead[:, 1], ahead[:, 0]])
    spots = line[:, None] + side[:, None] * SHIFT[None, :, None]
    cost = height(spots[..., 0], spots[..., 1]) + 0.02 * np.abs(SHIFT)
    turn = 0.8 * np.abs(SHIFT[:, None] - SHIFT[None]) / 8.0
    total, back = cost[0], np.zeros(cost.shape, int)
    for i in range(1, len(line)):
        ways = total[None] + turn
        back[i] = ways.argmin(1)
        total = ways.min(1) + cost[i]
    k = int(total.argmin())
    chosen = np.zeros(len(line), int)
    for i in range(len(line) - 1, -1, -1):
        chosen[i] = k
        k = back[i][k]
    shift = ndimage.gaussian_filter1d(SHIFT[chosen], 1.5, mode="nearest")
    return line + side * shift[:, None]


def falling(level: np.ndarray) -> np.ndarray:
    """The closest course that never rises: the mean of the lowest so far and the highest still to come."""
    return (np.minimum.accumulate(level) + np.maximum.accumulate(level[::-1])[::-1]) / 2


def plan(features: list[dict], height) -> dict:
    """Everything wet in a region. height(x, y) reads the ground as surveyed."""
    pools, wide = [], []
    for item in features:
        if not _is_water(item) or item["shape"] != "area" or item["tags"].get("intermittent") == "yes" or item["tags"].get("location") == "underground":
            continue
        shape = _shape(item)
        for part in getattr(shape, "geoms", [shape]):
            if part.geom_type == "Polygon" and part.area > 60:
                moving = item["type"] == "riverbank" or item["tags"].get("water") in FLOWING
                (wide if moving else pools).append((part, item["tags"].get("name", "")))
    wide_tree = shapely.STRtree([p for p, _ in wide]) if wide else None
    courses, done = [], []
    for kind, line in _courses(features):
        points = _along(np.asarray(line.coords), STEP)
        if len(points) < 3:
            continue
        covered = np.zeros(len(points), bool)
        if wide_tree is not None:
            covered[wide_tree.query(shapely.points(points), predicate="within")[0]] = True
        path = points if covered.mean() > 0.6 or kind == "canal" else _valley(points, height)
        ground = height(path[:, 0], path[:, 1])
        if ground[-1] > ground[0] + 2:  # drawn the wrong way round
            points, path, ground, covered = points[::-1], path[::-1], ground[::-1], covered[::-1]
        level = falling(ndimage.gaussian_filter1d(ground, 1.0, mode="nearest")) - 0.4
        courses.append({"kind": kind, "path": path, "level": level, "covered": covered, "width": WIDTH[kind]})
        done.append(LineString(points))
    # A tributary ends in the middle of the course that it joins, and not below it.
    tree = shapely.STRtree(done) if done else None
    for number, course in enumerate(courses):
        for end in (0, -1):
            spot = shapely.get_point(done[number], end)
            for other in sorted(tree.query(spot.buffer(1.0), predicate="intersects")):
                if other >= number:
                    break
                main = courses[other]
                at = done[other].project(spot) / max(done[other].length, 1e-6) * (len(main["path"]) - 1)
                where = np.arange(len(main["path"]))
                target = np.array([np.interp(at, where, main["path"][:, k]) for k in (0, 1)])
                fade = np.clip(1 - np.arange(len(course["path"])) / 5.0, 0, 1)
                fade = fade if end == 0 else fade[::-1]
                course["path"] = course["path"] + (target - course["path"][end]) * fade[:, None]
                floor = float(np.interp(at, where, main["level"]))
                course["level"] = np.maximum(course["level"], floor) if end == -1 else np.minimum(course["level"], max(floor, course["level"].min()))
                break
    still = []
    for shape, name in pools:
        west, south, east, north = shape.bounds
        step = max(4.0, np.sqrt(shape.area) / 30)
        gx, gy = np.meshgrid(np.arange(west + step / 2, east, step), np.arange(south + step / 2, north, step))
        inside = shapely.contains_xy(shape, gx, gy)
        spots = np.column_stack([gx[inside], gy[inside]]) if inside.any() else np.asarray(shape.representative_point().coords)
        ground = height(spots[:, 0], spots[:, 1])
        still.append({"shape": shape, "name": name, "level": float(np.percentile(ground, 50 if shape.area > 2e4 else 20)) - 0.2, "deepest": float(np.clip(np.sqrt(shape.area) / 12, 0.9, 9.0))})
    return {"courses": courses, "wide": [p for p, _ in wide], "still": still}


class Local:
    """The part of a plan that lies in one square, in metres of that square."""

    def __init__(self, whole: dict, grid: Grid):
        east, north = grid.origin
        reach = grid.half + 60
        self.lines = []
        for course in whole["courses"]:
            path = course["path"] - (east, north)
            if (np.abs(path).min(0) < reach).all() and (np.abs(path) < reach).all(1).any():
                self.lines.append(course | {"path": path})
        window = shapely.box(east - reach, north - reach, east + reach, north + reach)
        move = lambda shape: shapely.transform(shape.intersection(window), lambda p: p - (east, north))
        self.wide = [move(s) for s in whole["wide"] if s.intersects(window)]
        self.still = [s | {"shape": move(s["shape"])} for s in whole["still"] if s["shape"].intersects(window)]


def _mask(shape, grid: Grid) -> np.ndarray:
    sheet = Image.new("L", (grid.size, grid.size))
    pen = ImageDraw.Draw(sheet)
    cells = lambda ring: [(float(c), float(r)) for r, c in zip(*grid.index(*np.asarray(ring.coords).T[:2]))]
    for part in getattr(shape, "geoms", [shape]):
        if part.geom_type == "Polygon" and not part.is_empty:
            pen.polygon(cells(part.exterior), fill=1)
            for hole in part.interiors:
                pen.polygon(cells(hole), fill=0)
    return np.asarray(sheet, bool)


def _dig(height, level, wet, mask, surface, deepest, slope, spacing) -> None:
    """Cut one body of water into the ground and lift the banks that lie below it. surface is a number or a field."""
    if not mask.any():
        return
    rows, cols = np.nonzero(mask.any(1))[0], np.nonzero(mask.any(0))[0]
    pad = int(24 / spacing)
    box = slice(max(rows[0] - pad, 0), rows[-1] + pad + 1), slice(max(cols[0] - pad, 0), cols[-1] + pad + 1)
    part = np.pad(mask[box], pad, mode="edge")  # water that reaches the edge goes on beyond it
    inside = np.where(part, ndimage.distance_transform_edt(part) - 0.5, 0.5 - ndimage.distance_transform_edt(~part)).astype(np.float32) * spacing
    inside = ndimage.gaussian_filter(inside, 1.2)[pad:-pad, pad:-pad]
    top = surface if np.isscalar(surface) else surface[box]
    land = height[box]
    depth = 0.15 + deepest * (1 - np.exp(-np.maximum(inside, 0) * slope / deepest))
    shore = np.where(inside > -BANK, np.maximum(land, top + 0.12 + np.clip(-inside * 0.08, 0.0, 0.8)), land)
    # High ground beside the water ends in a bank and not in a wall.
    shore = np.where(inside > -24, np.minimum(shore, np.maximum(top + 0.3 - inside * 1.1, top + 0.4)), land)
    height[box] = np.where(inside > 0, np.minimum(land, top - depth), shore)
    wet[box] |= inside > 0
    level[box] = np.where(inside > 0, top, level[box])


def apply(local: Local, height: np.ndarray, grid: Grid, sea: np.ndarray | None = None) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Ground with beds, the level of the water (DRY where there is none) and where it is wet."""
    height, spacing = height.astype(np.float32).copy(), grid.spacing
    level, wet = np.full(height.shape, DRY, np.float32), np.zeros(height.shape, bool)
    points, tops, widths, covered = [], [], [], []
    for course in local.lines:
        path = _along(course["path"], 2.0)
        run = np.linspace(0, len(course["path"]) - 1, len(path))
        near = (np.abs(path) < grid.half + 40).all(1)
        points.append(path[near])
        tops.append(np.interp(run, np.arange(len(course["level"])), course["level"])[near])
        widths.append(np.full(int(near.sum()), course["width"]))
        covered.append(np.interp(run, np.arange(len(course["covered"])), course["covered"].astype(float))[near] > 0.5)
    points = np.concatenate(points) if points else np.zeros((0, 2))
    tops, widths, covered = (np.concatenate(v) if len(v) else np.zeros(0) for v in (tops, widths, covered))
    open_run = ~covered.astype(bool)
    if open_run.any():
        spots, top, half = points[open_run], tops[open_run], widths[open_run] / 2
        row, col = (np.rint(v).astype(int) for v in grid.index(spots[:, 0], spots[:, 1]))
        inside = (row >= 0) & (col >= 0) & (row < grid.size) & (col < grid.size)
        near = np.zeros(height.shape, bool)
        near[row[inside], col[inside]] = True
        near = ndimage.binary_dilation(near, iterations=int(REACH / spacing))
        rows, cols = np.nonzero(near)
        if rows.size:
            away, which = cKDTree(spots).query(np.column_stack([grid.x()[cols], grid.y()[rows]]), k=min(3, len(spots)), workers=2)
            away, which = away.reshape(len(rows), -1), which.reshape(len(rows), -1)
            share = 1 / (away + 0.5) ** 2
            surface = (top[which] * share).sum(1) / share.sum(1)
            out = away[:, 0] - half[which[:, 0]]
            land = height[rows, cols]
            depth = 0.15 + np.clip(-out * 0.3, 0, 0.6)
            bank = np.maximum(land, np.where(out < 6, surface + 0.12, -np.inf))
            bank = np.minimum(bank, surface + 0.35 + out * (0.75 + out * 0.03))
            height[rows, cols] = np.where(out < 0, np.minimum(land, surface - depth), bank)
            there = out < 0
            wet[rows[there], cols[there]] = True
            level[rows[there], cols[there]] = surface[there]
    if local.wide:
        mask = _mask(shapely.union_all(local.wide), grid)
        if mask.any() and len(points):
            zone = ndimage.binary_dilation(mask, iterations=int(28 / spacing))
            coarse = zone[::4, ::4]
            rows, cols = np.nonzero(coarse)
            away, which = cKDTree(points).query(np.column_stack([grid.x()[::4][cols], grid.y()[::4][rows]]), k=min(4, len(points)), workers=2)
            away, which = away.reshape(len(rows), -1), which.reshape(len(rows), -1)
            share = 1 / (away + 4.0)
            field, weight = np.zeros(coarse.shape, np.float32), np.zeros(coarse.shape, np.float32)
            field[rows, cols], weight[rows, cols] = (tops[which] * share).sum(1) / share.sum(1), 1
            field = ndimage.gaussian_filter(field, 4) / np.maximum(ndimage.gaussian_filter(weight, 4), 1e-3)
            at = np.arange(grid.size) / 4
            surface = ndimage.map_coordinates(field, np.meshgrid(at, at, indexing="ij"), order=1, mode="nearest").astype(np.float32)
            _dig(height, level, wet, mask, surface, 1.5, 0.12, spacing)
        elif mask.any():
            _dig(height, level, wet, mask, float(np.percentile(height[mask], 25)) - 0.3, 1.5, 0.12, spacing)
    for pool in sorted(local.still, key=lambda p: -p["shape"].area):
        _dig(height, level, wet, _mask(pool["shape"], grid), pool["level"], pool["deepest"], 0.16, spacing)
    if sea is not None and sea.any():
        away = ndimage.distance_transform_edt(np.pad(sea, 100, mode="edge"))[100:-100, 100:-100] * spacing
        away = ndimage.gaussian_filter(away.astype(np.float32), 2)
        height = np.where(sea, np.minimum(height, -0.25 - 9 * (1 - np.exp(-away / 700))), height)
        level = np.where(sea & (level == DRY), 0.0, level)
        wet |= sea
    return height.astype(np.float32), level, wet


def surface(local: Local, level: np.ndarray, wet: np.ndarray, sea: np.ndarray | None, grid: Grid, core: tuple) -> dict[str, np.ndarray] | None:
    """The sheet of water over the middle of a square as triangles: position (game axes), foam and flow."""
    vertices, foam, flow, faces = [], [], [], []
    count = 0
    limit = (core[0].stop - core[0].start) * grid.spacing / 2

    def put(v, f, w, triangles):
        nonlocal count
        vertices.append(v), foam.append(f), flow.append(w), faces.append(triangles + count)
        count += len(v)

    courses, tangents = [], []
    for course in local.lines:
        path = _along(course["path"], 5.0)
        if len(path) < 2:
            continue
        run = np.linspace(0, len(course["path"]) - 1, len(path))
        top = np.interp(run, np.arange(len(course["level"])), course["level"])
        hidden = np.interp(run, np.arange(len(course["covered"])), course["covered"].astype(float)) > 0.5
        ahead = np.gradient(path, axis=0)
        ahead /= np.maximum(np.hypot(*ahead.T), 1e-6)[:, None]
        courses.append(path), tangents.append(ahead)
        fall = np.maximum(-np.gradient(top) / 5.0, 0)
        speed = np.clip(0.35 + 3.2 * np.sqrt(fall), 0.3, 3.0)
        side = np.column_stack([-ahead[:, 1], ahead[:, 0]]) * (course["width"] / 2 + 1.8)
        # The course is wet over its whole width only where no wider water covers it.
        n = len(path)
        v = np.concatenate([np.column_stack([path + side, top]), np.column_stack([path - side, top])])
        i = np.arange(n - 1)
        middle = (path[1:] + path[:-1]) / 2
        keep = (np.abs(middle) < limit).all(1) & ~(hidden[1:] & hidden[:-1])
        if keep.any():
            i = i[keep]
            put(v, np.tile(ndimage.gaussian_filter1d(np.clip((fall - 0.05) / 0.35, 0, 1), 1.0), 2), np.tile(np.column_stack([ahead[:, 0], -ahead[:, 1]]) * speed[:, None], (2, 1)),
                np.concatenate([np.column_stack([i, i + 1, i + n + 1]), np.column_stack([i, i + n + 1, i + n])]))
    wide = np.zeros(level.shape, bool)
    shapes = [s for s in local.wide] + [p["shape"] for p in local.still]
    if shapes:
        wide = _mask(shapely.union_all(shapes), grid) & wet
    if sea is not None:
        wide &= ~sea
    if wide.any():
        where = np.where(wide, level, np.nan)
        row, col = ndimage.distance_transform_edt(~wide, return_distances=False, return_indices=True)
        filled = where[row, col]
        a, b = core[0].start, core[0].stop
        block = ndimage.maximum_filter(wide, 2 * SHEET + 1)[a:b, a:b].reshape((b - a) // SHEET, SHEET, (b - a) // SHEET, SHEET).any((1, 3))
        r, c = np.nonzero(block)
        corner = np.unique(np.concatenate([(r + dr) * 100000 + c + dc for dr in (0, 1) for dc in (0, 1)]))
        cr, cc = corner // 100000, corner % 100000
        gr, gc = np.minimum(a + cr * SHEET, grid.size - 1), np.minimum(a + cc * SHEET, grid.size - 1)
        x, y = grid.x()[gc], grid.y()[gr]
        way = np.zeros((len(x), 2))
        if courses:
            line, tangent = np.concatenate(courses), np.concatenate(tangents)
            away, which = cKDTree(line).query(np.column_stack([x, y]))
            moving = _mask(shapely.union_all(local.wide), grid) if local.wide else np.zeros(level.shape, bool)
            moving = ndimage.binary_dilation(moving, iterations=6)[gr, gc]
            way = np.column_stack([tangent[which, 0], -tangent[which, 1]]) * np.where(moving, 0.8, 0.0)[:, None]
        at = lambda dr, dc: np.searchsorted(corner, (r + dr) * 100000 + c + dc)
        put(np.column_stack([x, y, filled[gr, gc]]), np.zeros(len(x)), way, np.concatenate([np.column_stack([at(0, 0), at(0, 1), at(1, 1)]), np.column_stack([at(0, 0), at(1, 1), at(1, 0)])]))
    if not vertices:
        return None
    v = np.concatenate(vertices)
    f = np.concatenate(faces)
    used, index = np.unique(f, return_inverse=True)
    v = v[used]
    return {"vertex": np.column_stack([v[:, 0], v[:, 2], -v[:, 1]]).astype("<f4"), "foam": np.column_stack([np.concatenate(foam)[used], np.zeros(len(used))]).astype("<f4"),
            "flow": np.concatenate(flow)[used].astype("<f4"), "index": index.reshape(-1).astype("<i4")}
