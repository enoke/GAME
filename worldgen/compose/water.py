"""Water of a region: ponds and lakes, rivers that fall along their course, brooks and the sea.

plan() looks at the whole region once and gives every body of water its level, so that all squares agree.
apply() then cuts the beds into the ground of one square, and surface() builds the sheet of water for the game.
"""

from __future__ import annotations

from bisect import insort

import numpy as np
import shapely
from PIL import Image, ImageDraw
from scipy import ndimage
from scipy.spatial import cKDTree
from shapely.geometry import LineString, Polygon

from ..geo import Grid
from . import falls as waterfalls
from .terrain import _along, sample

FLOWING = {"river", "stream", "canal", "ditch", "drain", "stream_pool"}
WIDTH = {"river": 10.0, "canal": 5.0, "stream": 3.0}
STEP = 10.0  # metres between the points of a course
SHIFT = np.arange(-32.0, 33.0, 8.0)  # how far a course may be moved sideways to run in the valley of the height data
BANK = 14.0
REACH = 26.0
DRY = -1e5
OFF = 9.0  # metres between a course and the ground at which the map cannot be right
LEVEL = "worldgen:level"  # tag with which a landmark tells how high a lake stands
GRAVEL = ("shingle", "gravel", "scree", "sand")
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
    """The closest course that never rises, measured by the sum of the differences.

    Where the ground rises, the places on both sides take their common median. A spur that the map draws the river
    over, or a pit in the data, is outvoted by the ground around it and neither lifts nor sinks the whole river.
    """
    pools = []
    for value in np.asarray(level, float):
        pools.append((value, [value]))
        while len(pools) > 1 and pools[-1][0] > pools[-2][0]:
            (_, fewer), (_, more) = sorted((pools.pop(), pools.pop()), key=lambda p: len(p[1]))
            if len(fewer) * 12 > len(more):
                more = sorted(more + fewer)
            else:
                for one in fewer:
                    insort(more, one)
            pools.append(((more[(len(more) - 1) // 2] + more[len(more) // 2]) / 2, more))
    if not pools:
        return np.zeros(0)
    # Rounded off, so that the water runs down between two levels and does not jump.
    return ndimage.gaussian_filter1d(np.concatenate([np.full(len(members), middle) for middle, members in pools]), 1.5, mode="nearest")


def plan(features: list[dict], height, fall: bool = False) -> dict:
    """Everything wet in a region. height(x, y) reads the ground as surveyed."""
    pools, wide = [], []
    for item in features:
        if not _is_water(item) or item["shape"] != "area" or item["tags"].get("intermittent") == "yes" or item["tags"].get("location") == "underground":
            continue
        shape = _shape(item)
        for part in getattr(shape, "geoms", [shape]):
            if part.geom_type == "Polygon" and part.area > 60:
                moving = item["type"] == "riverbank" or item["tags"].get("water") in FLOWING
                if moving:
                    wide.append(part)
                else:
                    pools.append((part, item["tags"].get("name", ""), item["tags"].get(LEVEL)))
    wide_tree = shapely.STRtree(wide) if wide else None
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
    # Where the map knows a waterfall, the water keeps its level up to the ledge.
    drops = waterfalls.find(features, courses, height, STEP) if fall else []
    if drops and wide:
        rock = shapely.union_all([waterfalls.beside(f, shapely.union_all(wide)) for f in drops])
        wide = [part for shape in wide for part in shapely.get_parts(shape.difference(rock) if shape.intersects(rock) else shape) if part.geom_type == "Polygon"]
    for number in {f["course"] for f in drops}:
        course, breaks = courses[number], waterfalls.split(number, drops)
        course["falls"] = breaks
        course["level"] = waterfalls.levels(height(course["path"][:, 0], course["path"][:, 1]), breaks, falling)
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
    for course in courses:  # where the map draws a stream over a ridge, it runs under ground or the line is wrong
        off = np.abs(course["level"] + 0.4 - ndimage.gaussian_filter1d(height(course["path"][:, 0], course["path"][:, 1]).astype(float), 1.0, mode="nearest")) > OFF
        for one in course.get("falls", ()):  # there the difference is real
            k = int(one["run"])
            off[max(k - 8, 0):k + 10] = False
        course["lost"] = ndimage.binary_dilation(off, iterations=1)
    still = []
    for shape, name, told in pools:
        west, south, east, north = shape.bounds
        step = max(4.0, np.sqrt(shape.area) / 30)
        gx, gy = np.meshgrid(np.arange(west + step / 2, east, step), np.arange(south + step / 2, north, step))
        inside = shapely.contains_xy(shape, gx, gy)
        spots = np.column_stack([gx[inside], gy[inside]]) if inside.any() else np.asarray(shape.representative_point().coords)
        still.append({"shape": shape, "name": name, "level": float(told) if told else _lake_level(shape, height(spots[:, 0], spots[:, 1]), height), "deepest": float(np.clip(np.sqrt(shape.area) / 12, 0.9, 9.0))})
    banks = [shape for f in features if drops and f["kind"] == "natural" and f["type"] in GRAVEL and f["shape"] == "area" for shape in [_shape(f)]
             if any(shape.distance(shapely.Point(d["x"], d["y"])) < d["radius"] for d in drops)]
    return {"courses": courses, "wide": wide, "still": still, "falls": drops, "banks": banks}


def _lake_level(shape, ground: np.ndarray, height) -> float:
    """The survey sees the surface of a lake, unless it is older than the dam: then it shows a valley, and the shore on the map tells how full it is."""
    if shape.area > 2e4 and np.subtract(*np.percentile(ground, (80, 20))) > 4:
        shore = np.asarray(shape.exterior.segmentize(20.0).coords)
        return max(float(np.percentile(height(shore[:, 0], shore[:, 1]), 50)), float(np.median(ground))) - 0.2
    return float(np.percentile(ground, 50 if shape.area > 2e4 else 20)) - 0.2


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
        self.falls = [f | {"x": f["x"] - east, "y": f["y"] - north} for f in whole.get("falls", ()) if max(abs(f["x"] - east), abs(f["y"] - north)) < reach + f["radius"]]
        self.wide = [move(s) for s in whole["wide"] if s.intersects(window)]
        self.banks = [move(s) for s in whole.get("banks", ()) if s.intersects(window)]
        self.still = [s | {"shape": move(s["shape"])} for s in whole["still"] if s["shape"].intersects(window)]


def tone(photos: dict) -> list[float]:
    """Colour of deep running water: blue green unless photographs show that it is grey or brown here."""
    usual = np.array([0.015, 0.04, 0.04])
    seen = photos.get("water")
    if not seen:
        return usual.tolist()
    # Foam and the mirrored sky take most colour out of a photograph, so only a part of its hue counts.
    hue = np.array([seen["red_green"], 1.0, seen["blue_green"]])
    weight = 0.8 * seen["photos"] / (seen["photos"] + 6) * float(np.clip((seen["red_green"] - 0.55) / 0.35, 0, 1))
    mixed = np.exp(np.log(usual / usual[1]) * (1 - weight) + np.log(hue) * weight)
    return [round(float(v), 4) for v in mixed / mixed.mean() * usual.mean()]


def _lost(course: dict, run: np.ndarray) -> np.ndarray:
    return np.interp(run, np.arange(len(course["path"])), course["lost"].astype(float)) > 0.01 if "lost" in course else np.zeros(len(run), bool)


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


def _dig(height, level, wet, mask, surface, deepest, slope, spacing, cut: bool = True) -> None:
    """Cut one body of water into the ground and lift the banks that lie below it. surface and deepest are numbers or fields."""
    if not mask.any():
        return
    rows, cols = np.nonzero(mask.any(1))[0], np.nonzero(mask.any(0))[0]
    pad = int(24 / spacing)
    box = slice(max(rows[0] - pad, 0), rows[-1] + pad + 1), slice(max(cols[0] - pad, 0), cols[-1] + pad + 1)
    part = np.pad(mask[box], pad, mode="edge")  # water that reaches the edge goes on beyond it
    inside = np.where(part, ndimage.distance_transform_edt(part) - 0.5, 0.5 - ndimage.distance_transform_edt(~part)).astype(np.float32) * spacing
    inside = ndimage.gaussian_filter(inside, 1.2)[pad:-pad, pad:-pad]
    top, deepest = (v if np.isscalar(v) else v[box] for v in (surface, deepest))
    land = height[box]
    depth = 0.15 + deepest * (1 - np.exp(-np.maximum(inside, 0) * slope / deepest))
    shore = np.where(inside > -BANK, np.maximum(land, top + 0.12 + np.clip(-inside * 0.08, 0.0, 0.8)), land)
    # High ground beside the water ends in a bank and not in a wall.
    if cut:
        shore = np.where(inside > -24, np.minimum(shore, np.maximum(top + 0.3 - inside * 1.1, top + 0.4)), land)
    height[box] = np.where(inside > 0, np.minimum(land, top - depth), shore)
    wet[box] |= inside > 0
    level[box] = np.where(inside > 0, top, level[box])


def apply(local: Local, height: np.ndarray, grid: Grid, sea: np.ndarray | None = None, cut: bool = True) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Ground with beds, the level of the water (DRY where there is none) and where it is wet.

    cut: slope high ground beside the water, as coarse height data needs it. Finer data shows the real walls.
    """
    height = waterfalls.steepen(height, grid, local.falls)
    height, spacing = height.astype(np.float32).copy(), grid.spacing
    level, wet = np.full(height.shape, DRY, np.float32), np.zeros(height.shape, bool)
    points, tops, widths, covered = [], [], [], []
    for course in local.lines:
        path = _along(course["path"], 2.0)
        run = np.linspace(0, len(course["path"]) - 1, len(path))
        near = (np.abs(path) < grid.half + 40).all(1)
        points.append(path[near])
        top, loose = waterfalls.between(course, run)
        near &= ~(loose | _lost(course, run))
        points[-1] = path[near]
        tops.append(top[near])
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
            if cut:
                bank = np.minimum(bank, surface + 0.35 + out * (0.75 + out * 0.03))
            if local.falls:  # each cell belongs to the water above or below the ledge, never to a mixture
                surface, near_fall = _split(local.falls, surface, land, grid.x()[cols], grid.y()[rows])
                bank = np.where(near_fall, land, bank)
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
            deepest = np.clip(0.07 * np.maximum(np.hypot(*np.gradient(surface, spacing)), 1e-5) ** -0.3, 0.35, 1.5)  # the faster it runs, the shallower, after Manning
            if local.falls:
                surface, _ = _split(local.falls, surface, height, *np.meshgrid(grid.x(), grid.y()))
            _dig(height, level, wet, mask, surface, deepest, 0.12, spacing, cut)
        elif mask.any():
            _dig(height, level, wet, mask, float(np.percentile(height[mask], 25)) - 0.3, 1.5, 0.12, spacing)
    for pool in sorted(local.still, key=lambda p: -p["shape"].area):
        spot = pool["shape"].centroid
        walled = any(np.hypot(spot.x - f["x"], spot.y - f["y"]) < f["radius"] for f in local.falls)  # the wall behind the pool stays upright
        _dig(height, level, wet, _mask(pool["shape"], grid), pool["level"], pool["deepest"], 0.16, spacing, cut=not walled)
    if sea is not None and sea.any():
        away = ndimage.distance_transform_edt(np.pad(sea, 100, mode="edge"))[100:-100, 100:-100] * spacing
        away = ndimage.gaussian_filter(away.astype(np.float32), 2)
        height = np.where(sea, np.minimum(height, -0.25 - 9 * (1 - np.exp(-away / 700))), height)
        level = np.where(sea & (level == DRY), 0.0, level)
        wet |= sea
    if local.banks and wet.any():
        height = _bare_banks(local, height, level, wet, grid)
    if local.falls:
        height = waterfalls.clear(height, grid, local.falls, shapely.union_all(local.wide) if local.wide else None)
        height = waterfalls.blunt(height, grid, local.falls)
    return height.astype(np.float32), level, wet


def _bare_banks(local: Local, height: np.ndarray, level: np.ndarray, wet: np.ndarray, grid: Grid) -> np.ndarray:
    """Gravel in front of a waterfall lies flat beside the river. The survey has a hill of spray there."""
    out = ndimage.distance_transform_edt(~_mask(shapely.union_all(local.banks), grid)) * grid.spacing
    away, (row, col) = ndimage.distance_transform_edt(~wet, return_indices=True)
    x, y = np.meshgrid(grid.x(), grid.y())
    for fall in local.falls:
        low = level[row, col] < fall["foot"] + 0.5 * (fall["top"] - fall["foot"])
        near = low & ~wet & (out < 16) & (np.hypot(x - fall["x"], y - fall["y"]) < 1.6 * fall["radius"])
        height = np.where(near, np.minimum(height, level[row, col] + 0.2 + 0.03 * away * grid.spacing + 1.1 * np.maximum(out - 1, 0)), height).astype(height.dtype)
    return height


def _split(drops: list[dict], surface: np.ndarray, land: np.ndarray, x: np.ndarray, y: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Around a waterfall the ground itself says whether a place lies above or below it."""
    surface, close = surface.copy(), np.zeros(surface.shape, bool)
    for fall in drops:
        near = np.hypot(x - fall["x"], y - fall["y"]) < 0.75 * fall["radius"]
        drop = fall["top"] - fall["foot"]
        high = land > fall["foot"] + 0.5 * drop
        above, below = fall["top"] - 0.05 * drop - 0.4, fall["foot"] + 0.3
        surface = np.where(near, np.where(high, np.maximum(surface, above), np.minimum(surface, below)), surface)
        close |= near
    return surface, close


def _put_fine(put, triangles, x, y, top, white, way, wide, level, height, grid: Grid, drops: list[dict]) -> None:
    """Triangles beside a ledge, cut into small ones that lie flat above or below it and never reach out into the air."""
    n = SHEET
    parts = [((i, j), (i + 1, j), (i, j + 1)) for i in range(n) for j in range(n - i)] + [((i + 1, j), (i + 1, j + 1), (i, j + 1)) for i in range(n) for j in range(n - i - 1)]
    share = np.array(parts, float) / n
    share = np.dstack([1 - share.sum(2), share])  # part, corner, share of the three corners of the large triangle
    spread = lambda field: np.einsum("pck,tk->tpc", share, field[triangles]).reshape(-1, 3)
    px, py, pz = spread(x), spread(y), spread(top)
    row, col = (np.clip(np.rint(v).astype(int), 0, grid.size - 1) for v in grid.index(px.mean(1), py.mean(1)))
    here = level[row, col]
    pz = np.where((np.abs(pz - here[:, None]) > 0.5), here[:, None], pz)
    keep = ndimage.binary_dilation(wide, iterations=2)[row, col]
    if height is not None:
        keep &= wide[row, col] | (height[row, col] > here - 0.3)
        for one in drops:  # above the ledge the bed lies close below the water, in front of it far below
            high = (here > one["foot"] + 0.5 * (one["top"] - one["foot"])) & (np.hypot(px.mean(1) - one["x"], py.mean(1) - one["y"]) < one["radius"])
            keep &= ~(high & ((height[row, col] < here - min(3.0, 0.4 * (one["top"] - one["foot"]))) | (waterfalls.beyond(one, px, py).max(1) > -3.0)))
    m = int(keep.sum())
    put(np.column_stack([px[keep].ravel(), py[keep].ravel(), pz[keep].ravel()]), spread(white)[keep].ravel(), np.column_stack([spread(way[:, k])[keep].ravel() for k in (0, 1)]), np.arange(3 * m).reshape(-1, 3))


def surface(local: Local, level: np.ndarray, wet: np.ndarray, sea: np.ndarray | None, grid: Grid, core: tuple, height: np.ndarray | None = None) -> dict[str, np.ndarray] | None:
    """The sheet of water over the middle of a square as triangles: position (game axes), foam and flow.

    height: the ground with its beds. With it, no water reaches out into the air beside a waterfall.
    """
    vertices, foam, flow, faces = [], [], [], []
    count = 0
    limit = (core[0].stop - core[0].start) * grid.spacing / 2

    def put(v, f, w, triangles):
        nonlocal count
        vertices.append(v), foam.append(f), flow.append(w), faces.append(triangles + count)
        count += len(v)

    courses, tangents, drops = [], [], []
    for course in local.lines:
        path = _along(course["path"], 5.0)
        if len(path) < 2:
            continue
        run = np.linspace(0, len(course["path"]) - 1, len(path))
        top, loose = waterfalls.between(course, run)
        hidden = (np.interp(run, np.arange(len(course["covered"])), course["covered"].astype(float)) > 0.5) | loose | _lost(course, run)
        cliff = np.abs(np.diff(top)) > 2
        ahead = np.gradient(path, axis=0)
        ahead /= np.maximum(np.hypot(*ahead.T), 1e-6)[:, None]
        courses.append(path), tangents.append(ahead)
        fall = np.maximum(-np.gradient(top) / 5.0, 0)
        calm = np.where(ndimage.binary_dilation(np.append(cliff, False), iterations=2), 0, fall)
        drops.append(np.concatenate([ndimage.gaussian_filter1d(part, 5.0, mode="nearest") for part in np.split(calm, np.nonzero(cliff)[0] + 1)]))  # rapids above a ledge do not make the pool white
        speed = np.clip(0.35 + 3.2 * np.sqrt(fall), 0.3, 3.0)
        side = np.column_stack([-ahead[:, 1], ahead[:, 0]]) * (course["width"] / 2 + 1.8)
        # The course is wet over its whole width only where no wider water covers it.
        n = len(path)
        v = np.concatenate([np.column_stack([path + side, top]), np.column_stack([path - side, top])])
        i = np.arange(n - 1)
        middle = (path[1:] + path[:-1]) / 2
        keep = (np.abs(middle) < limit).all(1) & ~(hidden[1:] & hidden[:-1]) & ~cliff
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
        way, steep = np.zeros((len(x), 2)), np.zeros(len(x))
        if courses:
            line, tangent = np.concatenate(courses), np.concatenate(tangents)
            away, which = cKDTree(line).query(np.column_stack([x, y]))
            moving = _mask(shapely.union_all(local.wide), grid) if local.wide else np.zeros(level.shape, bool)
            moving = ndimage.binary_dilation(moving, iterations=6)[gr, gc]
            steep = np.concatenate(drops)[which] * moving
            way = np.column_stack([tangent[which, 0], -tangent[which, 1]]) * np.where(moving, np.clip(0.8 + 25 * steep, 0.8, 2.6), 0.0)[:, None]
        at = lambda dr, dc: np.searchsorted(corner, (r + dr) * 100000 + c + dc)
        top = filled[gr, gc]
        triangles = np.concatenate([np.column_stack([at(0, 0), at(0, 1), at(1, 1)]), np.column_stack([at(0, 0), at(1, 1), at(1, 0)])])
        white, close = np.clip((steep - 0.03) / 0.15, 0, 0.5), np.zeros(len(x), bool)
        for one in local.falls:
            drop = one["top"] - one["foot"]
            away = np.hypot(x - one["x"] - one["ahead"][0] * 0.2 * drop, y - one["y"] - one["ahead"][1] * 0.2 * drop)
            white = np.maximum(white, np.where(top < one["foot"] + 0.5 * drop, np.clip(1.25 - away / (0.26 * drop + 5), 0, 1), np.clip(0.75 - (back := np.hypot(x - one["x"], y - one["y"])) / (1.2 * drop + 15), 0, 0.6) + 0.35 * np.clip(1.5 - back / 16, 0, 1)))  # the pool below, the rapids above
            white = np.maximum(white, np.where(top < one["foot"] + 0.5 * drop, 0.3 * np.clip(1.2 - away / (1.1 * drop), 0, 1), 0))  # flecks drift on for a while
            close |= away < one["radius"]
        fine = close[triangles].any(1) | (np.ptp(top[triangles], axis=1) > 2)
        put(np.column_stack([x, y, top]), white, way, triangles[~fine])
        if fine.any():
            _put_fine(put, triangles[fine], x, y, top, white, way, wide, filled, height, grid, local.falls)
    if not vertices:
        return None
    v = np.concatenate(vertices)
    f = np.concatenate(faces)
    used, index = np.unique(f, return_inverse=True)
    v = v[used]
    return {"vertex": np.column_stack([v[:, 0], v[:, 2], -v[:, 1]]).astype("<f4"), "foam": np.column_stack([np.concatenate(foam)[used], np.zeros(len(used))]).astype("<f4"),
            "flow": np.concatenate(flow)[used].astype("<f4"), "index": index.reshape(-1).astype("<i4")}
