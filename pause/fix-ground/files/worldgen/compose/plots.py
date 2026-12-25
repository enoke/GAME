"""Parking lots and courts are built level. The height model shows the hill they were dug into, houses and trees that the filter left, and the banks around them."""

from __future__ import annotations

import numpy as np
import shapely
from scipy import sparse
from scipy.sparse.linalg import spsolve
from shapely import STRtree
from shapely.geometry import LineString, Polygon

from ..geo import Grid
from .ground import road_width
from .roads import is_road
from .terrain import level_sites

FALLS = {"pitch": 0.01, "parking": 0.06, "motorcycle_parking": 0.06, "bicycle_parking": 0.06}  # how steep each of them may be
ELSEWHERE = {"underground", "multi-storey", "rooftop", "street_side", "lane", "sheds", "carports"}  # not on the ground, or as high as the road
APART, STEP = 6.0, 0.8  # courts closer together than this lie on one plane, unless the ground would have to change by more
REACH = 25.0  # metres over which a lot bends from the height of a road at its edge to its own plane


def _plane(x: np.ndarray, y: np.ndarray, z: np.ndarray, steepest: float) -> tuple[np.ndarray, float]:
    """The plane on which most of the ground lies already, not steeper than allowed, and how far the rest is from it. A bank at the edge does not tilt it."""
    frame, weight = np.column_stack([np.ones(len(x)), x, y]), np.ones(len(x))
    for _ in range(12):
        plane = np.linalg.lstsq(frame * weight[:, None], z * weight, rcond=None)[0]
        weight = 1 / np.sqrt(np.maximum(np.abs(z - frame @ plane), 0.1))
    steep = float(np.hypot(*plane[1:]))
    if steep > steepest:
        plane[1:] *= steepest / steep
        plane[0] = np.median(z - frame[:, 1:] @ plane[1:])
    return plane, float(np.abs(z - frame @ plane).max())


def _bend(gap: np.ndarray, inside: np.ndarray, road: np.ndarray, spacing: float) -> np.ndarray:
    """How far a lot leaves its plane to meet the roads at its edge: as they do there (gap), and less and less away from them."""
    number = np.full(inside.shape, -1)
    number[inside] = np.arange(inside.sum())
    row, column = np.nonzero(inside)
    own, left, right = np.full(len(row), (spacing / REACH) ** 2), np.zeros(len(row)), []
    for dr, dc in ((0, 1), (0, -1), (1, 0), (-1, 0)):
        beside = row + dr, column + dc
        next_, kerb = number[beside], road[beside]
        own += (next_ >= 0) | kerb
        left += np.where(kerb, gap[beside], 0.0)
        right.append(np.column_stack([np.flatnonzero(next_ >= 0), next_[next_ >= 0]]))
    pairs = np.vstack(right)
    among = sparse.csr_matrix((np.ones(len(pairs)), pairs.T), (len(row), len(row)))
    return spsolve((sparse.diags(own) - among).tocsc(), left)


def level(height: np.ndarray, grid: Grid, features: list[dict]) -> np.ndarray:
    """The ground with its parking lots and courts made level. The roads around them stay as they are, the lanes on them go along."""
    areas = [f for f in features if f["shape"] == "area" and f["type"] in FALLS and len(f["points"]) > 3 and f["tags"].get("parking") not in ELSEWHERE]
    outlines = [Polygon(np.asarray(f["points"], float)[:, :2]).buffer(0) for f in areas]
    lanes = [LineString(np.asarray(f["points"], float)[:, :2]).buffer(road_width(f) / 2) for f in features if f["kind"] == "highway" and f["shape"] == "line" and is_road(f)]
    roads, banks, lots = STRtree(lanes), [], []

    def lay(shapes: list, steepest: float) -> bool:
        whole = shapely.union_all(shapes)
        x0, y0, x1, y1 = whole.bounds
        (r0, c0), (r1, c1) = (np.floor(grid.index(*spot)).astype(int) for spot in ((x0, y1), (x1, y0)))
        r0, c0, r1, c1 = max(r0 - 2, 0), max(c0 - 2, 0), min(r1 + 4, grid.size), min(c1 + 4, grid.size)
        if r1 - r0 < 5 or c1 - c0 < 5:
            return True
        x, y = np.meshgrid(grid.x()[c0:c1], grid.y()[r0:r1])
        inside = shapely.contains_xy(whole, x, y)
        inside[[0, -1]] = inside[:, [0, -1]] = False
        if inside.sum() < 8:
            return True
        z, cx, cy = height[r0:r1, c0:c1], x[inside].mean(), y[inside].mean()
        plane, off = _plane(x[inside] - cx, y[inside] - cy, z[inside], steepest)
        if len(shapes) > 1 and off > STEP:
            return False
        flat = plane[0] + plane[1] * (x - cx) + plane[2] * (y - cy)
        around = whole.buffer(15.0)
        near = [p for i in roads.query(around) for p in shapely.get_parts(lanes[i].intersection(around).difference(whole)) if p.geom_type == "Polygon" and p.area > 1.0]
        kerb = shapely.contains_xy(shapely.union_all(near).buffer(grid.spacing / 2), x, y) & ~inside if near else np.zeros_like(inside)
        lots.append((slice(r0, r1), slice(c0, c1), inside, flat[inside] + _bend(z - flat, inside, kerb, grid.spacing)))
        steep, far = float(np.hypot(*plane[1:])), float(np.hypot(x1 - x0, y1 - y0)) + 10.0
        way = plane[1:] / steep if steep > 1e-6 else np.array([1.0, 0.0])
        ramp = [[cx + way[0] * s, cy + way[1] * s, plane[0] + steep * s] for s in (-far, far)]
        banks.extend({"ring": np.asarray(shape.exterior.coords).tolist(), "ramp": ramp, "fade": float(np.clip(1.7 * off, 2.0, 8.0)), "keep": [np.asarray(p.exterior.coords).tolist() for p in near]} for shape in shapes)
        return True

    for steepest in sorted(set(FALLS.values())):
        own = [p for f, o in zip(areas, outlines) if FALLS[f["type"]] == steepest for p in shapely.get_parts(o) if p.geom_type == "Polygon" and p.area > 30.0]
        near = STRtree(own)
        for group in shapely.get_parts(shapely.union_all([p.buffer(APART / 2) for p in own])):
            members = [own[i] for i in near.query(group, predicate="contains")]
            if not lay(members, steepest):
                for shape in members:
                    lay([shape], steepest)
    result = level_sites(height, grid, banks)
    for rows, columns, inside, heights in lots:  # last of all, for the bank of one may reach into the next
        result[rows, columns][inside] = heights
    return result
