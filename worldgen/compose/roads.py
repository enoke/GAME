"""Road surfaces with lane markings, and railway tracks, as strips that lie on the ground."""

from __future__ import annotations

from collections import defaultdict

import numpy as np
import shapely
from scipy import ndimage

from ..geo import Grid
from .bridges import RAILS, is_bridge
from .ground import ROAD_WIDTH, road_width
from .terrain import _along, sample

# What the shader draws on a strip.
LANE, STREET, AVENUE, ONEWAY, TRACK, SIDEWALK, CAMPUS = range(7)
WIDE_ENOUGH = 3.5
STEP = 4.0
LIFT = 0.05
PAVEMENT, KERB = 2.4, 0.13  # width and height of a pavement for walkers
STONE = 0.18  # width of a kerb without a pavement
MAJOR = {"motorway", "trunk", "primary", "secondary"}
CROSSED = {"trunk", "primary", "secondary", "tertiary", "residential", "unclassified"}


def _style(item: dict, width: float) -> int:
    if item["kind"] == "railway":
        return TRACK
    if item["tags"].get("oneway") == "yes" or item["type"] in ("motorway", "trunk"):
        return ONEWAY if width >= 6 else LANE
    if item["type"] == "service" and width >= 5.5 and "name" in item["tags"]:
        return CAMPUS  # wide enough for two cars and with a name: the roads inside of universities, parks and works
    if width >= 11:
        return AVENUE
    return STREET if width >= 6 and item["type"] not in ("service", "track") else LANE


def is_road(item: dict) -> bool:
    if item["shape"] == "point" or len(item["points"]) < 2 or item["tags"].get("tunnel", "no") != "no" or is_bridge(item):
        return False
    if item["kind"] == "railway":
        return item["type"] in RAILS
    unpaved = item["tags"].get("surface", "") in ("unpaved", "gravel", "dirt", "ground", "grass", "sand", "compacted", "fine_gravel", "earth", "mud")
    return item["kind"] == "highway" and item["shape"] == "line" and item["type"] in ROAD_WIDTH and item["type"] != "track" and not unpaved and road_width(item) >= WIDE_ENOUGH


def _key(point) -> tuple:
    return round(point[0], 1), round(point[1], 1)


def lines(features: list[dict], limit: float) -> list[dict]:
    """Every road and track near the square as an even row of points: line, run (metres along), ahead, side, width,
    away (metres to the next junction, 99 when far) and crossings (place and direction of arrival where larger roads meet)."""
    roads = [item for item in features if is_road(item)]
    arms: dict[tuple, list] = defaultdict(list)  # at every node: width and importance of each arm
    for item in roads:
        if item["kind"] != "railway":
            arm = road_width(item), item["type"] in ("trunk", "primary", "secondary", "tertiary")
            for i, point in enumerate(item["points"]):
                arms[_key(point)] += [arm] if i in (0, len(item["points"]) - 1) else [arm, arm]
    result = []
    for item in roads:
        rough = np.asarray(item["points"], float)
        if (np.abs(rough).min(1) > limit + 500).all() and np.abs(rough).min(0).max() > limit + 500:
            continue
        rail = item["kind"] == "railway"
        width = 3.6 if rail else road_width(item)
        length = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(rough, axis=0).T))])
        line = _along(item["points"], STEP)
        run = np.linspace(0, length[-1], len(line))
        line = ndimage.gaussian_filter1d(line, 0.6, axis=0, mode="nearest") if len(line) > 4 else line
        line[0], line[-1] = rough[0], rough[-1]
        ahead = np.gradient(line, axis=0)
        ahead /= np.maximum(np.hypot(*ahead.T), 1e-6)[:, None]
        away, crossings = np.full(len(line), 99.0), []
        if not rail:
            for i, point in enumerate(item["points"]):
                there = arms[_key(point)]
                if len(there) > 2:  # half the width of the road that it meets
                    away = np.minimum(away, np.abs(run - length[i]) - max(w for w, _ in there) / 2 - 0.5)
                    if sum(large for _, large in there) > 2:
                        way = ahead[int(np.abs(run - length[i]).argmin())]
                        crossings += [np.array([*point, *way])] * (i > 0) + [np.array([*point, *-way])] * (i < len(item["points"]) - 1 and item["tags"].get("oneway") != "yes")
        result.append({"item": item, "line": line, "run": run, "ahead": ahead, "side": np.column_stack([-ahead[:, 1], ahead[:, 0]]), "width": width, "away": away, "crossings": crossings})
    return result


def build(roads: list[dict], height: np.ndarray, grid: Grid, limit: float, wet: np.ndarray | None = None, urban: np.ndarray | None = None) -> dict[str, np.ndarray] | None:
    """Strips over the middle of a square, from lines(). Position (game axes), place across and along in metres, width, distance to the next junction and style."""
    parts = defaultdict(list)
    count = 0
    cell = lambda p: tuple(np.clip(np.rint(v).astype(int), 0, grid.size - 1) for v in grid.index(p[:, 0], p[:, 1]))

    def strip(rows, across, run, look, i):
        nonlocal count
        n = len(run)
        parts["vertex"].append(np.concatenate(rows))
        parts["place"].append(np.concatenate([np.column_stack([np.full(n, s), run]) for s in across]))
        parts["look"].append(np.tile(look, (len(rows), 1)))
        for k in range(len(rows) - 1):
            a, b = k * n, (k + 1) * n
            parts["index"].append(np.concatenate([np.column_stack([i + a, i + a + 1, i + b + 1]), np.column_stack([i + a, i + b + 1, i + b])]) + count)
        count += len(rows) * n

    paved = shapely.STRtree([shapely.LineString(r["line"]) for r in roads]) if roads else None
    halves = np.array([r["width"] / 2 for r in roads])
    for number, road in enumerate(roads):
        item, line, run, side, width, away = (road[k] for k in ("item", "line", "run", "side", "width", "away"))
        kind = _style(item, width)
        middle = (line[1:] + line[:-1]) / 2
        i = np.nonzero((np.abs(middle) < limit).all(1))[0]
        if wet is not None and len(i):
            i = i[~wet[cell(middle[i])]]
        if not len(i):
            continue
        z = [sample(height, grid, line[:, 0] + side[:, 0] * s, line[:, 1] + side[:, 1] * s) for s in (width / 2, width / 4, 0.0, -width / 4, -width / 2)]
        left, right, crown = np.maximum(z[0], z[1] * 2 - z[2]), np.maximum(z[4], z[3] * 2 - z[2]), z[2]
        # The strip bends once in the middle, as real roads do, which keeps it above the ground.
        edges = np.maximum(left, z[1]) + LIFT, np.maximum(crown, (z[1] + z[3]) / 2) + LIFT + 0.02, np.maximum(right, z[3]) + LIFT
        n = len(line)
        strip([np.column_stack([line + side * s, e]) for s, e in zip((width / 2, 0, -width / 2), edges)], (-width / 2, 0.0, width / 2), run,
              np.column_stack([np.full(n, width), np.clip(away, -9, 99), np.full(n, kind), np.full(n, float(item["type"] in CROSSED or kind == CAMPUS))]), i)
        if urban is None or not (kind == CAMPUS or width >= 9 and item["type"] in CROSSED):
            continue
        broad = STONE if kind == CAMPUS else PAVEMENT
        for hand, edge in ((1, edges[0]), (-1, edges[2])):
            walk = line + side * hand * (width / 2 + broad / 2)
            free = (away > 0.5) & (urban[cell(walk)] > (-1.0 if kind == CAMPUS else 0.2))
            spot, other = paved.query(shapely.points(walk), predicate="dwithin", distance=12.0)
            gap = shapely.distance(shapely.points(walk[spot]), paved.geometries[other]) - halves[other] - broad / 2
            free[spot[(gap < -0.1) & (other != number)]] = False
            j = i[free[i] & free[i + 1]]
            if not len(j):
                continue
            outer = line + side * hand * (width / 2 + broad)
            low = np.maximum(sample(height, grid, outer[:, 0], outer[:, 1]), edge - 0.4) + LIFT
            rows = [(0.0, edge - 0.02), (0.02, edge + KERB), (broad, (edge if kind == CAMPUS else np.maximum(low, edge)) + KERB), (broad + 0.02 if kind == CAMPUS else broad + 0.05, low - 0.3)]
            strip([np.column_stack([line + side * hand * (width / 2 + s), e]) for s, e in rows], [s for s, _ in rows], run, np.column_stack([np.full(n, broad), np.clip(away, -9, 99), np.full(n, SIDEWALK), np.zeros(n)]), j)
    if not count:
        return None
    data = {k: np.concatenate(v) for k, v in parts.items()}
    used, index = np.unique(data["index"], return_inverse=True)
    v = data["vertex"][used]
    return {"vertex": np.column_stack([v[:, 0], v[:, 2], -v[:, 1]]).astype("<f4"), "place": data["place"][used].astype("<f4"), "look": data["look"][used].astype("<f4"), "index": index.reshape(-1).astype("<i4")}
