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
LANE, STREET, AVENUE, ONEWAY, TRACK, SIDEWALK, CAMPUS, MEDIAN = range(8)
WIDE_ENOUGH = 3.5
STEP = 4.0
LIFT = 0.05
PAVEMENT, KERB = 2.4, 0.13  # width and height of a pavement for walkers
STONE = 0.18  # width of a kerb without a pavement
MAJOR = {"motorway", "trunk", "primary", "secondary"}
LARGE = {"trunk", "primary", "secondary", "tertiary"}  # side roads give way to these, and have a yellow grid before their mouth
CROSSED = {"trunk", "primary", "secondary", "tertiary", "residential", "unclassified"}
DIVIDED = CROSSED | {"motorway"}
ISLAND = 0.7  # least width of what divides two carriageways


def parked(item: dict) -> np.ndarray:
    """Whether the map tells of cars that stand on the road, at its left and at its right edge."""
    tags = item["tags"]
    return np.array([tags.get(f"parking:{side}", tags.get("parking:both")) == "lane" for side in ("left", "right")])


def _style(item: dict, width: float) -> int:
    if item["kind"] == "railway":
        return TRACK
    if item["tags"].get("oneway") == "yes" or item["type"] in ("motorway", "trunk"):
        return ONEWAY if width >= 6 else LANE
    if item["type"] == "service" and width >= 5.5 and ("name" in item["tags"] or parked(item).any()):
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
    away (metres to the next junction, 99 when far), boxed (there a yellow grid keeps the mouth of a side road free), stand (whether cars are parked at the left and at the right edge)
    and crossings (place and direction of arrival where larger roads meet)."""
    roads = [item for item in features if is_road(item)]
    arms: dict[tuple, list] = defaultdict(list)  # at every node: width and importance of each arm, and a number that is its own
    for item in roads:
        if item["kind"] != "railway":
            arm = road_width(item), item["type"] in LARGE, _dice(item)[0]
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
        away, boxed, crossings = np.full(len(line), 99.0), np.zeros(len(line), bool), []
        if not rail:
            for i, point in enumerate(item["points"]):
                there = arms[_key(point)]
                if len(there) > 2:  # half the width of the road that it meets
                    here, many = np.abs(run - length[i]) - max(w for w, *_ in there) / 2 - 0.5, sum(large for _, large, _ in there)
                    boxed = np.where(here < away, item["type"] in LARGE and many <= 2 and any(not large and w >= 5.5 and own < 0.4 for w, large, own in there), boxed)
                    away = np.minimum(away, here)
                    if many > 2:
                        way = ahead[int(np.abs(run - length[i]).argmin())]
                        crossings += [np.array([*point, *way])] * (i > 0) + [np.array([*point, *-way])] * (i < len(item["points"]) - 1 and item["tags"].get("oneway") != "yes")
        result.append({"item": item, "line": line, "run": run, "ahead": ahead, "side": np.column_stack([-ahead[:, 1], ahead[:, 0]]), "width": width, "away": away, "boxed": boxed, "stand": _stand(item, width, run, away), "crossings": crossings})
    return result


def _dice(item: dict, count: int = 1) -> np.ndarray:
    """Numbers from 0 to 1 that belong to one road in every scene and square."""
    return np.random.default_rng([int(abs(v) * 10) for v in item.get("spot", item["points"][0][:2])]).random(count)


def _stand(item: dict, width: float, run: np.ndarray, away: np.ndarray) -> np.ndarray:
    """On the roads of a campus cars stand along one edge of a stretch of 64 m, or none do, unless the map tells. There is no room for two rows."""
    stand = np.zeros((len(run), 2), bool)
    if item["kind"] != "railway" and (told := parked(item)).any():
        return told & (away > 9)[:, None]
    if item["kind"] != "railway" and _style(item, width) == CAMPUS and width >= 7.5:
        dice = _dice(item, int(run[-1] / 64) + 1)[(run / 64).astype(int)]
        stand[:, 0], stand[:, 1] = (dice < 0.26) & (away > 14), (dice > 0.74) & (away > 14)
    return stand


def _opposite(roads: list[dict], number: int, paved: shapely.STRtree) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """What lies to the left of every point of a carriageway: metres to the edge of the one that leads back (inf if there is none), its number, and metres to its next junction."""
    road, count = roads[number], len(roads[number]["line"])
    gap, whose, open_road = np.full(count, np.inf), np.full(count, -1), np.full(count, 99.0)
    divided = lambda r: r["item"]["kind"] == "highway" and r["item"]["type"] in DIVIDED and (r["item"]["tags"].get("oneway") == "yes" or r["item"]["type"] == "motorway")
    if divided(road):
        points = shapely.points(road["line"])
        for k, other in zip(*paved.query(points, predicate="dwithin", distance=25.0)):
            if other == number or not divided(roads[other]):
                continue
            far = roads[other]["line"] - road["line"][k]
            q = int(np.hypot(*far.T).argmin())
            if roads[other]["ahead"][q] @ road["ahead"][k] < -0.9 and far[q] @ road["side"][k] > 0:
                free = shapely.distance(points[k], paved.geometries[other]) - (road["width"] + roads[other]["width"]) / 2
                if free < gap[k]:
                    gap[k], whose[k], open_road[k] = free, other, roads[other]["away"][q]
    return gap, whose, open_road


def build(roads: list[dict], height: np.ndarray, grid: Grid, limit: float, wet: np.ndarray | None = None, urban: np.ndarray | None = None, lots=()) -> dict[str, np.ndarray] | None:
    """Strips over the middle of a square, from lines(). Position (game axes), place across and along in metres, width, distance to the next junction and style.

    lots are parking places with a floor of their own: lanes that lead over one end at its edge.
    """
    lots = shapely.union_all(lots)
    shapely.prepare(lots)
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
        if item["type"] == "service":
            on_lot = shapely.contains_xy(lots, line)
            i = i[~(on_lot[i] & on_lot[i + 1])]
        if not len(i):
            continue
        z = [sample(height, grid, line[:, 0] + side[:, 0] * s, line[:, 1] + side[:, 1] * s) for s in (width / 2, width / 4, 0.0, -width / 4, -width / 2)]
        left, right, crown = np.maximum(z[0], z[1] * 2 - z[2]), np.maximum(z[4], z[3] * 2 - z[2]), z[2]
        # The strip bends once in the middle, as real roads do, which keeps it above the ground.
        edges = np.maximum(left, z[1]) + LIFT, np.maximum(crown, (z[1] + z[3]) / 2) + LIFT + 0.02, np.maximum(right, z[3]) + LIFT
        n = len(line)
        strip([np.column_stack([line + side * s, e]) for s, e in zip((width / 2, 0, -width / 2), edges)], (-width / 2, 0.0, width / 2), run,
              np.column_stack([np.full(n, width), np.clip(away, -9, 99), np.full(n, kind), float(item["type"] in CROSSED or kind == CAMPUS) + road["boxed"] + road["stand"] @ (4, 8)]), i)
        gap, whose, open_road = _opposite(roads, number, paved)
        divided = (gap > -2.0) & (gap < 8.0)
        # Only one of the two carriageways brings what stands between them. A side road from the right does not break it.
        j = i[(divided & (whose > number) & (np.maximum(away, open_road) > 4.4))[[i, i + 1]].all(0)] if len(i) else i
        if len(j):
            wall = item["type"] in ("motorway", "trunk")  # concrete, else a low kerb around a bed of plants
            half = np.where(divided, np.maximum(gap, ISLAND), ISLAND) / 2
            half = np.minimum(half, 0.3) if wall else half
            at = line + side * (width / 2 + np.where(divided, gap, 0.0) / 2)[:, None]
            foot = np.maximum(edges[0], sample(height, grid, *(at + side * half[:, None]).T) + LIFT)
            shape = [(1.0, -0.3), (0.95, 0.10), (0.45, 0.35), (0.35, 0.90)] if wall else [(1.0, -0.3), (0.98, KERB), (0.0, KERB + 0.02)]
            profile = shape + [(-s, up) for s, up in reversed(shape[:-1] if not wall else shape)]
            strip([np.column_stack([at + side * (half * s)[:, None], foot + up]) for s, up in profile], [half * s for s, _ in profile], run,
                  np.column_stack([half * 2, np.full(n, 99.0), np.full(n, MEDIAN), np.full(n, float(not wall))]), j)
        if urban is None or not (kind == CAMPUS or width >= 9 and item["type"] in CROSSED):
            continue
        broad = STONE if kind == CAMPUS else PAVEMENT
        for hand, edge in ((1, edges[0]), (-1, edges[2])):
            walk = line + side * hand * (width / 2 + broad / 2)
            free = (away > 0.5) & (urban[cell(walk)] > (-1.0 if kind == CAMPUS else 0.2))
            spot, other = paved.query(shapely.points(walk), predicate="dwithin", distance=12.0)
            room = shapely.distance(shapely.points(walk[spot]), paved.geometries[other]) - halves[other] - broad / 2
            free[spot[(room < -0.1) & (other != number)]] = False
            if hand > 0:
                free &= ~divided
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
