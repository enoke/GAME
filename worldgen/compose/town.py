"""Thousands of ordinary buildings at once: walls, roofs and what stands on the roofs, as plain arrays.

buildings.py models a single house with care. A city has a hundred thousand of them, so here every step
works on all of them together, and one shader paints shop fronts, windows, balconies and sheet metal.
"""

from __future__ import annotations

import zlib
from pathlib import Path

import numpy as np
import shapely
from PIL import Image, ImageDraw
from scipy import ndimage

from ..colour import to_linear
from ..geo import Grid, LocalFrame
from ..sources import houses_taiwan
from .buildings import LEVELS, STOREY, number
from .ground import ROAD_WIDTH, road_width
from .terrain import sample

# Kinds of surfaces for town.gdshader.
TILED, PAINTED, SHEET, BRICK, GLASS, ROOF, ROOF_SHEET, ROOF_TILES, STEEL, SHED, SIGN = range(11)
CELL, SOLID = 512.0, 64.0  # metres of a piece that the game loads, and of one that it makes solid
FRONT = 16  # added when the wall faces a street
SHOPS = 32  # added when that street is one with shops
PLAIN = {"yes", "house", "residential", "apartments", "terrace", "detached", "semidetached_house", "commercial", "retail", "industrial", "warehouse", "garage", "garages", "shed", "roof", "farm", "farm_auxiliary", "barn", "hut", "office", "service", "greenhouse", "construction",
         "school", "university", "college", "kindergarten", "hospital", "hotel", "dormitory", "public", "civic", "government", "supermarket", "mall", "parking", "fire_station", "police", "manufacture", "factory", "hangar", "storage_tank", "carport", "kiosk", "transformer_tower", "bungalow", "static_caravan", "semi", "clinic", "library"}
OPEN = {"roof", "greenhouse", "carport", "storage_tank", "static_caravan"}  # no houses of storeys

_shades = lambda names: np.array([to_linear(np.array([int(n[i:i + 2], 16) for i in (1, 3, 5)]) / 255) for n in names.split()], np.float32)
TONES = {
    TILED: _shades("#d9cfbe #c8b8a2 #b9a48c #cfc6bb #e2dccf #a99683 #bfa99a #d6c4b0 #b8b4aa #9c8b7c #c4aca0 #dad4c8 #a7a39b #c9bda4 #b59d86 #cbb9b0 #8f8378 #d3cdbf"
                   " #c98f74 #b9745c #8a4a3c #d8b978 #cfa56a #a8675a #6e564c #e6d3a8"),  # every third is ochre, salmon, brick red or brown
    PAINTED: _shades("#d8d4ca #c9c4b8 #b5b0a5 #e0dbce #cdbfa6 #bdb7ab #d5c9b2 #a9a59c #c2cabd #cfd3d0 #d9c9b8 #b7bbb8"),
    SHEET: _shades("#8fa3a8 #6f8f8b #b8bcb8 #7d97a6 #a8aca6 #5f8478 #c9ccc7 #8c8f8a #9b8f80 #6b8796 #a3b1a9 #7a6a5c"),
    BRICK: _shades("#8f4f3a #9c5a42 #7f4634 #a5664c #87523f"),
    GLASS: _shades("#8d9599 #a5a9a8 #7c8a92 #b9b7b0 #6f7a80 #c4beb2"),
    ROOF: _shades("#8f8c85 #7d7a74 #9a968d #86837c #757a74 #a09a90 #6f7f74"),
    ROOF_SHEET: _shades("#5f7f86 #4f7a68 #8a9196 #a4a8a6 #7b4a3c #5a6f86 #6c8a7c #8c7f70 #b7bab6 #496a78 #94544a #6e7472"),
    ROOF_TILES: _shades("#7e3f2e #8a4a36 #4d4b49 #6f3a2c #5a5653"),
}


def merge(mapped: list[dict], surveyed: list[dict], replaced=lambda f: False) -> tuple[list[dict], list[dict]]:
    """Every building once: (those with a character of their own from the map, all others).

    The survey knows every roof and its height, the map knows names and uses. A mapped building
    without anything special gives way to the survey, which often splits it into single houses.
    Where the survey has none, it joins the others, so that a street looks like one street.
    """
    homes = [f for f in mapped if f["kind"] == "building" and f["shape"] == "area"]
    if not surveyed:
        return homes, []
    shapes = _polygons(surveyed)
    areas = shapely.area(shapes)
    tree = shapely.STRtree(shapes)
    gone, kept, joined = np.zeros(len(surveyed), bool), [], []
    outlines = _polygons(homes)
    where, which = tree.query(outlines, predicate="intersects")
    share = shapely.area(shapely.intersection(outlines[where], shapes[which]))
    order = np.argsort(where, kind="stable")
    where, which, share = where[order], which[order], share[order]
    starts = np.searchsorted(where, np.arange(len(homes) + 1))
    for i, item in enumerate(homes):
        part = slice(starts[i], starts[i + 1])
        found, over = which[part], share[part]
        area = max(float(shapely.area(outlines[i])), 1.0)
        tags = item["tags"]
        special = replaced(item) or item["type"] not in PLAIN or any(k in tags for k in ("building:part", "religion", "historic", "min_height")) or tags.get("amenity") == "place_of_worship" or tags.get("roof:shape", "flat") not in ("flat", "gabled")
        known = float(over.sum()) / area > 0.5
        if known and not special:
            for k in found[over > 0.5 * areas[found]]:
                surveyed[k]["tags"]["use"] = item["type"]
            continue
        if known and not any(k in tags for k in ("height", "building:levels", "building:part")):
            tall = np.array([surveyed[k]["tags"]["height"] for k in found])
            tags["height"] = round(float(np.average(tall, weights=over)), 1)
        if known or special or item["type"] in OPEN:
            kept.append(item)
        else:
            levels = number(tags.get("building:levels")) or min(LEVELS.get(item["type"], 3), 1 if area < 45 else 2 + zlib.crc32(repr(item.get("spot", item["points"][0])).encode()) % 3)
            joined.append({**item, "tags": {**tags, "height": number(tags.get("height")) or levels * STOREY, "survey": "B" if tags.get("building:material") == "brick" else "R"}})
        gone[found[over > 0.4 * areas[found]]] = True
    return kept + [f for f in mapped if f["kind"] == "building:part"], [h for h, away in zip(surveyed, gone) if not away] + joined


def _polygons(items: list[dict]) -> np.ndarray:
    if not items:
        return np.zeros(0, object)
    shapes = np.array([shapely.Polygon(f["points"], f.get("holes", ())) for f in items], object)
    bad = ~shapely.is_valid(shapes)
    shapes[bad] = shapely.buffer(shapes[bad], 0)
    several = shapely.get_type_id(shapes) != 3
    for i in np.nonzero(several)[0]:
        shapes[i] = max(getattr(shapes[i], "geoms", [shapely.Polygon()]), key=lambda g: g.area, default=shapely.Polygon())
    return shapes


class _Arrays:
    def __init__(self) -> None:
        self.rows: dict[str, list] = {k: [] for k in ("vertex", "normal", "uv", "colour", "size", "index")}
        self.count = 0

    def quads(self, corners: np.ndarray, uv: np.ndarray, colour: np.ndarray, kind: np.ndarray, size: np.ndarray) -> None:
        """corners (n, 4, 3) counter-clockwise from outside, uv (n, 4, 2), colour (n, 3), kind (n), size (n, 2): height in metres and a random number."""
        if not len(corners):
            return
        normal = np.cross(corners[:, 1] - corners[:, 0], corners[:, 3] - corners[:, 0])
        length = np.linalg.norm(normal, axis=1, keepdims=True)
        self._put(corners, normal / np.maximum(length, 1e-9), uv, colour, kind, size, [[0, 1, 2], [0, 2, 3]])

    def triangles(self, corners: np.ndarray, uv: np.ndarray, colour: np.ndarray, kind: np.ndarray, size: np.ndarray) -> None:
        if not len(corners):
            return
        normal = np.cross(corners[:, 1] - corners[:, 0], corners[:, 2] - corners[:, 0])
        length = np.linalg.norm(normal, axis=1, keepdims=True)
        self._put(corners, normal / np.maximum(length, 1e-9), uv, colour, kind, size, [[0, 1, 2]])

    def _put(self, corners, normal, uv, colour, kind, size, faces) -> None:
        n, k = corners.shape[:2]
        spread = lambda a: np.repeat(a, k, 0)
        self.rows["vertex"].append(corners.reshape(-1, 3))
        self.rows["normal"].append(spread(normal))
        self.rows["uv"].append(uv.reshape(-1, 2))
        # The game cuts colours down to whole steps of 1/255, so the kind lies a little above its step.
        self.rows["colour"].append(np.column_stack([spread(colour), (spread(kind) + 0.3) / 255.0]))
        self.rows["size"].append(spread(size))
        self.rows["index"].append((np.arange(n)[:, None, None] * k + np.array(faces)[None] + self.count).reshape(-1, 3))
        self.count += n * k

    def result(self) -> dict[str, np.ndarray]:
        return {k: np.concatenate(v) for k, v in self.rows.items()} if self.count else {}


def _boxes(out: _Arrays, centre, half, along, low, high, wall, wall_kind, top, top_kind, size) -> None:
    """Upright boxes: centre (n, 2), half sizes (n, 2) along and across, direction (n, 2)."""
    across = np.column_stack([-along[:, 1], along[:, 0]])
    ring = np.stack([centre + along * half[:, :1] * a + across * half[:, 1:] * b for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))], 1)
    tall = (high - low)[:, None]
    for i in range(4):
        p, q = ring[:, i], ring[:, (i + 1) % 4]
        run = np.hypot(*(q - p).T)[:, None]
        corners = np.stack([np.column_stack([p, low]), np.column_stack([q, low]), np.column_stack([q, high]), np.column_stack([p, high])], 1)
        uv = np.stack([np.hstack([0 * run, 0 * run]), np.hstack([run, 0 * run]), np.hstack([run, tall]), np.hstack([0 * run, tall])], 1)
        out.quads(corners, uv, wall, wall_kind, size)
    out.quads(np.concatenate([ring, np.broadcast_to(high[:, None, None], (len(ring), 4, 1))], 2), ring, top, top_kind, size)


def streets(features: list[dict], grid: Grid) -> tuple[np.ndarray, np.ndarray]:
    """Distance to the kerb of the closest street, and to the closest street with shops, in metres."""
    sheets = [Image.new("L", (grid.size, grid.size)) for _ in range(2)]
    for item in features:
        if item["kind"] == "highway" and item["shape"] == "line" and item["type"] in ROAD_WIDTH and item["type"] not in ("track", "motorway", "motorway_link") and item["tags"].get("tunnel", "no") == "no":
            row, col = grid.index(*np.asarray(item["points"], float).T)
            cells, width = list(zip(col.tolist(), row.tolist())), max(1, round(road_width(item) / grid.spacing))
            for sheet in sheets if item["type"] in ("primary", "secondary", "tertiary") else sheets[:1]:
                ImageDraw.Draw(sheet).line(cells, fill=1, width=width)
    return tuple((ndimage.distance_transform_edt(np.asarray(s) == 0) * grid.spacing).astype(np.float32) for s in sheets)


def _triangles(shapes: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Shapes cut into triangles, and the number of the shape that each belongs to. An outline that GEOS cannot cut is cleaned first."""
    try:
        return shapely.get_parts(shapely.constrained_delaunay_triangles(shapes), return_index=True)
    except shapely.errors.GEOSException:
        pass
    parts, of = [], []
    for number, shape in enumerate(shapes):
        for ready in (lambda: shape, lambda: shapely.set_precision(shape, 0.05), lambda: shape.simplify(0.3).buffer(0), lambda: shape.convex_hull):
            try:
                found = shapely.get_parts(shapely.constrained_delaunay_triangles(ready()))
                break
            except shapely.errors.GEOSException:
                continue
        else:
            continue
        parts.append(found), of.append(np.full(len(found), number))
    return np.concatenate(parts), np.concatenate(of)


def build(houses: list[dict], height: np.ndarray, grid: Grid, features: list[dict], limit: float, cell: float = 512.0) -> dict:
    """Arrays for the game: {"parts": {(column, row): arrays}, "far": boxes for the distance, "solid": triangles to walk against}.

    Only houses whose middle lies in the square are drawn, but all of them hide each other's walls.
    """
    shapes = _polygons(houses)
    fine = ~shapely.is_empty(shapes) & (shapely.area(shapes) > 5)
    houses, shapes = [h for h, ok in zip(houses, fine) if ok], shapes[fine]
    if not len(shapes):
        return {}
    shapes = shapely.orient_polygons(shapely.simplify(shapes, 0.12))
    n = len(shapes)
    middle = shapely.get_coordinates(shapely.centroid(shapes))
    mine = (middle >= -limit).all(1) & (middle < limit).all(1)
    area = shapely.area(shapes)
    tall = np.array([float(h["tags"]["height"]) for h in houses])
    tall = np.clip(tall, 2.2, 250)
    survey = np.array([h["tags"].get("survey", "R") for h in houses])
    begin = np.array([h.get("spot", at) for h, at in zip(houses, (middle + grid.origin).tolist())])
    seed = ((np.abs(np.round(begin * 10)).astype(np.int64) * (73856093, 19349663)).sum(1) % 1000003) / 1000003.0
    dice = lambda k: np.modf(seed * (k * 7.13 + 3.7) * 91.7)[0]
    x, y = shapely.get_coordinates(shapes).T
    owner = np.repeat(np.arange(n), shapely.get_num_coordinates(shapes))
    ground = sample(height, grid, x, y)
    low = np.full(n, np.inf)
    np.minimum.at(low, owner, ground)
    floor = np.bincount(owner, ground, n) / np.bincount(owner, minlength=n)
    floor = np.maximum(floor, low)
    foot, top = low - 0.6, floor + tall

    box = shapely.get_coordinates(shapely.oriented_envelope(shapes)).reshape(-1, 5, 2)
    first, second = box[:, 1] - box[:, 0], box[:, 2] - box[:, 1]
    la, lb = np.hypot(*first.T), np.hypot(*second.T)
    swap = lb > la
    along = np.where(swap[:, None], second, first) / np.maximum(np.where(swap, lb, la), 1e-6)[:, None]
    half = np.column_stack([np.maximum(la, lb), np.minimum(la, lb)]) / 2
    centre = box[:, :4].mean(1)
    square = area / np.maximum(4 * half[:, 0] * half[:, 1], 1e-3) > 0.86

    metal = np.isin(survey, ("M", "T")) | (survey == "S") & (tall < 12)
    brick = (survey == "B") & (tall < 8)
    big = area > 700
    high = tall > 24
    kind = np.where(metal, SHEET, np.where(brick, np.where(dice(1) < 0.45, BRICK, PAINTED), np.where(high & (dice(2) < 0.22) | big & (tall > 14) & (dice(2) < 0.5), GLASS, np.where(dice(3) < np.where(tall > 8, 0.62, 0.35), TILED, PAINTED))))
    # Halls of factories: long bands of windows high up instead of balconies.
    kind = np.where(big & ~metal & (tall < 16) & (dice(4) < 0.6), SHED, kind)
    pick = lambda key, k: TONES[key][(dice(k) * len(TONES[key])).astype(int) % len(TONES[key])]
    wall_colour = np.zeros((n, 3), np.float32)
    for key in (TILED, PAINTED, SHEET, BRICK, GLASS):
        chosen = kind == key if key != PAINTED else np.isin(kind, (PAINTED, SHED))
        wall_colour[chosen] = pick(key, 5)[chosen]
    wall_colour *= (0.72 + 0.36 * dice(6))[:, None]
    gabled = square & (brick & (area < 400) | metal & (area > 60) & (dice(7) < 0.7)) & (tall < 16)
    roof_kind = np.where(metal, ROOF_SHEET, np.where(gabled, np.where(dice(8) < 0.7, ROOF_TILES, ROOF_SHEET), ROOF))
    roof_colour = np.where((roof_kind == ROOF_SHEET)[:, None], pick(ROOF_SHEET, 9), np.where((roof_kind == ROOF_TILES)[:, None], pick(ROOF_TILES, 9), pick(ROOF, 9))) * (0.75 + 0.4 * dice(10))[:, None]
    rise = np.where(gabled, np.where(metal, np.clip(half[:, 1] * 0.22, 0.4, 3.0), np.clip(half[:, 1] * 0.5, 0.7, 2.4)), 0.0)
    eaves = np.where(gabled, np.maximum(top - rise, floor + 2.2), top)

    out = _Arrays()
    size = np.column_stack([tall, seed])

    # Walls. One that stands against a neighbour as tall as itself is never seen.
    rings, of = shapely.get_rings(shapes, return_index=True)
    points, ring_of = shapely.get_coordinates(rings, return_index=True)
    a = np.nonzero(ring_of[1:] == ring_of[:-1])[0]
    p, q, own = points[a], points[a + 1], of[ring_of[a]]
    run = np.hypot(*(q - p).T)
    outward = np.column_stack([(q - p)[:, 1], -(q - p)[:, 0]]) / np.maximum(run, 1e-6)[:, None]
    keep = (run > 0.15) & mine[own] & ~gabled[own]
    p, q, own, run, outward = p[keep], q[keep], own[keep], run[keep], outward[keep]
    tree = shapely.STRtree(shapes)
    hidden, party = np.ones(len(p), bool), np.zeros(len(p), bool)
    for t in (0.12, 0.5, 0.88):
        probe, by = tree.query(shapely.points(p + (q - p) * t + outward * 0.35), predicate="within")
        best = np.full(len(p), -np.inf)
        other = by != own[probe]
        np.maximum.at(best, probe[other], eaves[by[other]])
        hidden &= best >= top[own] - 0.25
        party |= best > foot[own] + 2
    p, q, own, run, outward, party = (v[~hidden] for v in (p, q, own, run, outward, party))
    kerb, shops = streets(features, grid)
    look = lambda field, spot: field[tuple(np.clip(np.rint(v).astype(int), 0, grid.size - 1) for v in grid.index(spot[:, 0], spot[:, 1]))]
    ahead = (p + q) / 2 + outward * 2.5
    front = (look(kerb, ahead) < 4.5) & ~party & (run > 2.0)
    # Along the larger streets every house has a shop, in a dense old town many others as well.
    crowded = ndimage.gaussian_filter(outlines_mask(houses, grid, 0).astype(np.float32), 50 / grid.spacing)
    shop = front & ((look(shops, ahead) < 5.0) | (look(crowded, ahead) > 0.36) & (dice(20)[own] < 0.6)) & ~metal[own]
    lanes = np.where(front, FRONT, 0) + np.where(shop, SHOPS, 0)
    slab = np.where((roof_kind == ROOF) & (area > 45) & (tall > 5), 0.75, 0.0)  # flat roofs lie behind a parapet
    storeys = np.maximum(1, np.round(tall / STOREY))
    bays = np.maximum(1, np.round(run / 3.3)) * 3.3
    down = (foot - floor)[own]
    up = storeys[own] * STOREY
    zero = np.zeros(len(p))
    out.quads(np.stack([np.column_stack([p, foot[own]]), np.column_stack([q, foot[own]]), np.column_stack([q, top[own]]), np.column_stack([p, top[own]])], 1),
              np.stack([np.column_stack([zero, down]), np.column_stack([bays, down]), np.column_stack([bays, up]), np.column_stack([zero, up])], 1),
              wall_colour[own], kind[own] + lanes, np.column_stack([up, seed[own]]))
    inner = slab[own] > 0
    if inner.any():
        pi, qi, oi = p[inner], q[inner], own[inner]
        t, b = top[oi], top[oi] - slab[oi]
        r = run[inner]
        zero = 0 * r
        out.quads(np.stack([np.column_stack([qi, b]), np.column_stack([pi, b]), np.column_stack([pi, t]), np.column_stack([qi, t])], 1),
                  np.stack([np.column_stack([zero, zero]), np.column_stack([r, zero]), np.column_stack([r, zero + 0.75]), np.column_stack([zero, zero + 0.75])], 1),
                  wall_colour[oi] * 0.9, np.full(len(oi), ROOF), size[oi])

    # Upright signs that stand out from the houses over the shops.
    s = np.nonzero(shop & (run > 3.2) & (tall[own] > 7.5) & (dice(21)[own] < 0.62))[0]
    if len(s):
        luck = dice(22)[own[s]]
        wide = 0.40 + 0.12 * luck
        low_edge = floor[own[s]] + 4.7 + 0.8 * dice(23)[own[s]]
        spot = p[s] + (q[s] - p[s]) * (np.where(luck < 0.5, 0.5, run[s] - 0.5) / run[s])[:, None] + outward[s] * (wide + 0.12)[:, None]
        high_edge = np.minimum(low_edge + 2.0 + 1.6 * dice(24)[own[s]], top[own[s]] - 0.2)
        ok = high_edge > low_edge + 1.5
        s, spot, wide, low_edge, high_edge = s[ok], spot[ok], wide[ok], low_edge[ok], high_edge[ok]
        mark = np.column_stack([high_edge - low_edge, np.modf(seed[own[s]] * 37.7 + run[s])[0]])
        plain = np.full((len(s), 3), 0.3, np.float32)
        _boxes(out, spot, np.column_stack([wide, np.full(len(s), 0.08)]), outward[s], low_edge, high_edge, plain, np.full(len(s), SIGN), plain, np.full(len(s), ROOF), mark)

    # Flat roofs.
    flat = np.nonzero(mine & ~gabled)[0]
    if len(flat):
        triangles, of = _triangles(shapes[flat])
        corners = shapely.get_coordinates(shapely.orient_polygons(triangles)).reshape(-1, 4, 2)[:, :3]
        mineral = flat[of]
        level = (top - slab)[mineral]
        out.triangles(np.concatenate([corners, np.repeat(level, 3).reshape(-1, 3, 1)], 2), corners, roof_colour[mineral], roof_kind[mineral], size[mineral])

    # Houses with a ridge along their long side.
    g = np.nonzero(mine & gabled)[0]
    if len(g):
        c, d, h = centre[g], along[g], half[g]
        s = np.column_stack([-d[:, 1], d[:, 0]])
        lowest, wall, ridge = foot[g], eaves[g], eaves[g] + rise[g]
        spot = lambda a, b, z: np.column_stack([c + d * h[:, :1] * a + s * h[:, 1:] * b, z])
        up = np.maximum(1, np.round((wall - floor[g]) / STOREY)) * STOREY
        below = lowest - floor[g]
        number = np.column_stack([up, seed[g]])
        for (a0, b0), (a1, b1), length in (((-1, -1), (1, -1), 2 * h[:, 0]), ((1, -1), (1, 1), 2 * h[:, 1]), ((1, 1), (-1, 1), 2 * h[:, 0]), ((-1, 1), (-1, -1), 2 * h[:, 1])):
            u, zero = np.maximum(1, np.round(length / 3.3)) * 3.3, 0 * length
            face = c + d * h[:, :1] * ((a0 + a1) / 2) + s * h[:, 1:] * ((b0 + b1) / 2)
            to_street = look(kerb, face + (d * (a0 + a1) / 2 + s * (b0 + b1) / 2) * 2.5) < 4.5
            out.quads(np.stack([spot(a0, b0, lowest), spot(a1, b1, lowest), spot(a1, b1, wall), spot(a0, b0, wall)], 1),
                      np.stack([np.column_stack([zero, below]), np.column_stack([u, below]), np.column_stack([u, up]), np.column_stack([zero, up])], 1),
                      wall_colour[g], kind[g] + np.where(to_street, FRONT, 0), number)
        wide = 2 * h[:, 1]
        for end in (-1, 1):
            corner = [spot(end, -end, wall), spot(end, end, wall), spot(end, 0, ridge)]
            blank = -np.ones(len(g))  # above the storeys, no windows
            out.triangles(np.stack(corner, 1), np.stack([np.column_stack([0 * wide, blank * 9]), np.column_stack([wide, blank * 9]), np.column_stack([wide / 2, blank * 9 + rise[g]])], 1), wall_colour[g], kind[g], number)
        over = 0.45
        reach, drop = 1 + over / h[:, 0], over * rise[g] / h[:, 1]
        for side in (-1, 1):
            edge = side * (1 + over / h[:, 1])
            corners = [np.column_stack([c - side * -1 * d * h[:, :1] * reach[:, None] + s * h[:, 1:] * edge[:, None], wall - drop]), np.column_stack([c + side * -1 * d * h[:, :1] * reach[:, None] + s * h[:, 1:] * edge[:, None], wall - drop]),
                       np.column_stack([c + side * -1 * d * h[:, :1] * reach[:, None], ridge]), np.column_stack([c - side * -1 * d * h[:, :1] * reach[:, None], ridge])]
            slope = np.hypot(h[:, 1] + over, rise[g])
            length, zero = 2 * h[:, 0] * reach, 0 * slope
            uv = np.stack([np.column_stack([zero, zero]), np.column_stack([length, zero]), np.column_stack([length, slope]), np.column_stack([zero, slope])], 1)
            faces = np.stack(corners, 1)
            up_facing = np.cross(faces[:, 1] - faces[:, 0], faces[:, 3] - faces[:, 0])[:, 2] > 0
            faces = np.where(up_facing[:, None, None], faces, faces[:, ::-1])
            out.quads(faces, np.where(up_facing[:, None, None], uv, uv[:, ::-1]), roof_colour[g], roof_kind[g], number)

    # On the flat roofs: the head of the stairs, a water tank, and often another storey of sheet metal.
    r = np.nonzero(mine & (roof_kind == ROOF) & (tall > 6) & (area > 38) & (half[:, 1] > 2.2))[0]
    if len(r):
        base = (top - slab)[r]
        d, h, c = along[r], half[r], centre[r]
        s = np.column_stack([-d[:, 1], d[:, 0]])
        inside = shapely.contains_xy(shapes[r], *(c + d * (h[:, :1] - 2.6)).T)
        stairs = inside & (area[r] < 900)
        spot = c + d * (h[:, :1] - 2.6)
        i = np.nonzero(stairs)[0]
        extra = np.column_stack([np.full(len(r), 3.0), seed[r]])
        _boxes(out, spot[i], np.tile([1.7, 1.4], (len(i), 1)) * (0.9 + 0.3 * dice(11)[r][i, None]), d[i], base[i], base[i] + 2.7, wall_colour[r][i] * 0.92, np.full(len(i), PAINTED), roof_colour[r][i], np.full(len(i), ROOF), extra[i] * (0, 1))
        shed = (dice(12)[r] < 0.34) & (tall[r] < 22) & square[r] & (area[r] < 260)
        i = np.nonzero(shed)[0]
        part = 0.42 + 0.4 * dice(13)[r][i]
        tone = pick(ROOF_SHEET, 14)[r][i]
        _boxes(out, c[i] - d[i] * h[i, :1] * (1 - part)[:, None] * 0.9, np.column_stack([h[i, 0] * part, h[i, 1] * 0.94]), d[i], base[i], base[i] + 2.5 + 0.5 * dice(15)[r][i], tone * 1.1, np.full(len(i), SHEET), tone, np.full(len(i), ROOF_SHEET), extra[i])
        tank = np.nonzero(~shed & (dice(16)[r] < 0.75))[0]
        many = np.where(area[r][tank] > 220, 2, 1)
        i = np.concatenate([tank, tank[many > 1]])
        shift = np.concatenate([np.zeros(len(tank)), np.full(int((many > 1).sum()), 2.2)])
        place = c[i] - d[i] * (h[i, 0] * (0.2 + 0.5 * dice(17)[r][i]) - shift)[:, None] + s[i] * (h[i, 1] * 0.35)[:, None]
        ok = shapely.contains_xy(shapes[r[i]], *place.T)
        i, place = i[ok], place[ok]
        radius = 0.55 + 0.3 * dice(18)[r][i]
        turn = np.radians(np.arange(0, 361, 45))
        foot_z, head = base[i] + 0.5, base[i] + 0.5 + 1.5 + 0.7 * dice(19)[r][i]
        steel = np.tile(np.array([0.45, 0.46, 0.46], np.float32), (len(i), 1))
        rim = place[:, None] + radius[:, None, None] * np.column_stack([np.cos(turn), np.sin(turn)])[None]
        for k in range(8):
            a, b = rim[:, k], rim[:, k + 1]
            uv = np.zeros((len(i), 4, 2)) + [[0, 0], [0.5, 0], [0.5, 1], [0, 1]]
            out.quads(np.stack([np.column_stack([a, foot_z]), np.column_stack([b, foot_z]), np.column_stack([b, head]), np.column_stack([a, head])], 1), uv, steel, np.full(len(i), STEEL), extra[i])
            cap = np.stack([np.column_stack([a, head]), np.column_stack([b, head]), np.column_stack([place, head + 0.25])], 1)
            out.triangles(cap, cap[..., :2], steel, np.full(len(i), STEEL), extra[i])

    data = out.result()
    if not data:
        return {}
    game = lambda v: np.column_stack([v[:, 0], v[:, 2], -v[:, 1]])
    vertex, normal = game(data["vertex"]), game(data["normal"])
    faces = data["index"]
    which = np.clip(np.floor((vertex[faces[:, 0]][:, [0, 2]] + limit) / cell).astype(int), 0, int(2 * limit / cell) - 1)
    code = which[:, 1] * 1000 + which[:, 0]
    parts = {}
    for key in np.unique(code):
        used, index = np.unique(faces[code == key], return_inverse=True)
        parts[int(key % 1000), int(key // 1000)] = {
            "vertex": (np.round(vertex[used] * 64) / 64).astype("<f4"), "normal": np.round(normal[used], 3).astype("<f4"), "uv": np.round(data["uv"][used], 2).astype("<f4"),
            "colour": np.round(data["colour"][used], 4).astype("<f4"), "size": np.round(data["size"][used], 3).astype("<f4"), "index": index.reshape(-1, 3)[:, ::-1].reshape(-1).astype("<i4")}  # clockwise from outside, as the game wants it
    solid = vertex[faces].astype(np.float32)
    seen = mine & ((tall > 4.5) | (area > 120))
    far = np.column_stack([centre, half * 0.97, along, foot, top, wall_colour, roof_colour])[seen]
    return {"parts": parts, "solid": solid, "far": far.astype(np.float32), "count": int(mine.sum()), "triangles": len(faces)}


def around(mapped: list[dict], frame: LocalFrame, half: float, replaced=lambda f: False) -> tuple[list[dict], list[dict]]:
    """merge() for the land around a place. Where no survey is known, all houses are those of the map."""
    surveyed = []
    if houses_taiwan.covers(frame.lat, frame.lon):
        houses_taiwan.download(frame.bounds(half + 160.0))
        surveyed = houses_taiwan.features(frame, half + 160.0)  # those on the edge too: the one with its middle inside is drawn here, the others by skyline.py
    return merge(mapped, surveyed, replaced)


def outside(houses: list[dict], solid: np.ndarray, grid: Grid) -> list[dict]:
    """Without the houses that stand mostly where something else stands. What is low and small and leans on it is a porch in the survey."""
    result, beside = [], ndimage.binary_dilation(solid)
    for house in houses:
        p = np.asarray(house["points"], float)
        spots = np.vstack([p, p.mean(0, keepdims=True), (p + p.mean(0)) / 2])
        row, col = (np.clip(np.rint(v).astype(int), 0, grid.size - 1) for v in grid.index(spots[:, 0], spots[:, 1]))
        porch = float(house["tags"].get("height") or 9.0) < 6.0 and shapely.Polygon(p).area < 150.0
        if solid[row, col].mean() < 0.4 and not (porch and beside[row, col].mean() > 0.25):
            result.append(house)
    return result


def write(path: Path, houses: list[dict], height: np.ndarray, grid: Grid, features: list[dict]) -> int:
    """The houses of a scene for town.gd: pieces of 512 m, boxes for the view from far away and triangles to walk against, sorted by cells. Returns how many there are."""
    from ..region import files
    from .skyline import instances

    half = grid.size * grid.spacing / 2
    crowd = build(houses, height, grid, features, half)
    if not crowd:
        return 0
    sections = instances(crowd["far"], half, CELL) if len(crowd["far"]) else {}
    sections |= {f"town.{c}_{r}.{k}": v for (c, r), part in crowd["parts"].items() for k, v in part.items()}
    solid, count = crowd["solid"], int(2 * half / SOLID)
    column, row = np.clip(np.floor((solid[:, :, [0, 2]].mean(1) + half) / SOLID).astype(int), 0, count - 1).T
    code = row * count + column
    sections["solid"] = (np.round(solid[np.argsort(code, kind="stable")] * 32) / 32).astype("<f4")
    sections["solid.starts"] = np.concatenate([[0], np.cumsum(np.bincount(code, minlength=count * count))]).astype("<i4")
    files.write(path, sections, {"half": half, "cell": CELL, "solid": SOLID, "parts": [[int(c), int(r)] for c, r in crowd["parts"]]})
    return crowd["count"]


def outlines_mask(houses: list[dict], grid: Grid, margin: float = 1.0) -> np.ndarray:
    """Where the houses stand."""
    sheet = Image.new("L", (grid.size, grid.size))
    pen = ImageDraw.Draw(sheet)
    for house in houses:
        row, col = grid.index(*np.asarray(house["points"], float).T)
        pen.polygon(list(zip(col.tolist(), row.tolist())), fill=1, outline=1)
    mask = np.asarray(sheet, bool)
    return ndimage.binary_dilation(mask, iterations=max(1, round(margin / grid.spacing))) if margin > 0 else mask
