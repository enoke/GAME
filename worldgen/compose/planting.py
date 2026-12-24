"""Decide where trees stand and of what kind they are.

The land cover and the satellite say where it is wooded, the map knows single trees, rows and
orchards, and the usual temperature at that height says what can grow there.
"""

from __future__ import annotations

import re

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage

from ..geo import Grid
from ..materials import INDEX
from ..plants.growth import KINDS, NAMES
from ..sources import landcover as lc
from .ground import ROAD_WIDTH, fill, ramp, vegetation_index
from .terrain import _along, noise, sample

TILE, FAR_CELL, NEAR_CELL = 1024.0, 256.0, 64.0
TALLEST = 60.0
# Three pixels of four bytes, read by plant_far.gdshader.
RECORD = np.dtype([("x", "<u2"), ("z", "<u2"), ("y", "<u2"), ("look", "u1"), ("size", "u1"), ("yaw", "u1"), ("hue", "u1"), ("light", "u1"), ("spare", "u1")])
STEP = 6.0  # metres between trees in a closed wood
# Yearly mean temperature at sea level by latitude.
SEA_LEVEL = ((0, 15, 25, 35, 45, 55, 63, 70, 90), (27, 27, 22.5, 15.5, 11, 7, 4, -7, -18))
# Share of every kind of tree in a wood, by yearly mean temperature.
WOODS = {
    22: {"broadleaf": 0.62, "banyan": 0.13, "bamboo": 0.12, "shrub": 0.13},
    17: {"broadleaf": 0.62, "cedar": 0.12, "bamboo": 0.12, "banyan": 0.02, "shrub": 0.12},
    13: {"broadleaf": 0.45, "cedar": 0.42, "sweetgum": 0.05, "shrub": 0.08},
    9: {"broadleaf": 0.35, "cedar": 0.36, "pine": 0.16, "sweetgum": 0.13},
    5: {"cedar": 0.60, "pine": 0.32, "broadleaf": 0.08},
    2: {"cedar": 0.75, "pine": 0.10, "shrub": 0.15},
    0: {"shrub": 1.0},
}
TOWN = {20: {"banyan": 0.28, "broadleaf": 0.44, "royal_palm": 0.05, "flame": 0.05, "cherry": 0.06, "shrub": 0.12}, 12: {"broadleaf": 0.55, "sweetgum": 0.2, "cherry": 0.1, "cedar": 0.05, "shrub": 0.1},
        0: {"broadleaf": 0.6, "sweetgum": 0.25, "cedar": 0.15}}
SPECIES = ((r"ficus|榕", "banyan"), (r"pinus|松", "pine"), (r"taxodium|落羽", "bald_cypress"), (r"cryptomeria|chamaecyparis|cunninghamia|abies|picea|juniperus|taiwania|柳杉|檜|柏|冷杉|雲杉", "cedar"), (r"liquidambar|acer|楓|槭", "sweetgum"),
           (r"roystonea|arec|palm|phoenix|livistona|cocos|椰|棕|蒲葵", "royal_palm"), (r"prunus|櫻|梅|桃|李", "cherry"), (r"delonix|鳳凰", "flame"), (r"bambus|phyllostachys|竹", "bamboo"))


def temperature(lat: float, height):
    """Yearly mean in degrees Celsius."""
    return np.interp(abs(lat), *SEA_LEVEL) - 0.0055 * np.maximum(height, 0)


def _mix(table: dict, degrees: np.ndarray) -> np.ndarray:
    """Share of every kind in NAMES for each temperature, blended between the rows of the table."""
    steps = sorted(table)
    rows = np.array([[table[s].get(name, 0.0) for name in NAMES] for s in steps])
    return np.stack([np.interp(degrees, steps, rows[:, k]) for k in range(len(NAMES))], 1)


def _around(field: np.ndarray, reach: int) -> np.ndarray:
    """Mean within reach cells, worked out on a coarse copy."""
    n = 16
    coarse = field[:field.shape[0] // n * n, :field.shape[1] // n * n].reshape(field.shape[0] // n, n, -1, n).mean((1, 3))
    smooth = ndimage.gaussian_filter(coarse, reach / n, mode="nearest")
    at = (np.arange(field.shape[0]) - (n - 1) / 2) / n, (np.arange(field.shape[1]) - (n - 1) / 2) / n
    return ndimage.map_coordinates(smooth, np.meshgrid(*at, indexing="ij"), order=1, mode="nearest").astype(np.float32)


def _choose(shares: np.ndarray, dice: np.random.Generator) -> np.ndarray:
    limit = np.cumsum(shares, 1)
    return (dice.uniform(0, 1, len(shares))[:, None] * limit[:, -1:] > limit).sum(1).clip(0, len(NAMES) - 1)


def clear_of(features: list[dict], grid: Grid, height: np.ndarray, blocked: np.ndarray) -> np.ndarray:
    """Where no tree can stand: on roads, paths, railways, tracks, pitches and water, and against walls."""
    sheet = Image.new("L", (grid.size, grid.size))
    pen = ImageDraw.Draw(sheet)
    cells = lambda points: [(float(c), float(r)) for r, c in zip(*grid.index(*np.asarray(points, float).T))]
    for item in features:
        kind, tags = item["kind"], item["tags"]
        if kind in ("highway", "railway") and item["shape"] != "point" and not tags.get("tunnel") and len(item["points"]) > 1:
            width = 7 if kind == "railway" else ROAD_WIDTH.get(item["type"], 2) + (3.0 if item["type"] in ROAD_WIDTH else 1.4)
            if item["shape"] == "area" and item["type"] in ("pedestrian", "platform", "service"):
                pen.polygon(cells(item["points"]), fill=255)
            pen.line(cells(item["points"]), fill=255, width=max(2, round(width / grid.spacing)), joint="curve")
        elif item["shape"] == "area" and item["type"] in ("pitch", "track", "swimming_pool", "parking", "water", "motorcycle_parking", "quarry"):
            pen.polygon(cells(item["points"]), fill=255)
        elif kind == "waterway" and item["shape"] == "line" and item["type"] in ("river", "stream", "canal"):
            pen.line(cells(item["points"]), fill=255, width=max(2, round((14 if item["type"] == "river" else 4) / grid.spacing)), joint="curve")
    return (np.asarray(sheet) > 0) | blocked


def _named(tags: dict) -> str | None:
    text = " ".join(str(tags.get(k, "")) for k in ("species", "genus", "species:zh", "taxon", "name", "species:en")).lower()
    for pattern, kind in SPECIES:
        if re.search(pattern, text):
            return kind
    return {"needleleaved": "cedar", "palm": "royal_palm"}.get(tags.get("leaf_type", ""))


def _mapped(features: list[dict], grid: Grid, dice) -> list[tuple]:
    """Trees that the map knows one by one: (x, y, kind or -1, height or 0)."""
    result = []
    for item in features:
        if item["kind"] != "natural" or item["type"] not in ("tree", "tree_row"):
            continue
        kind = _named(item["tags"])
        number = NAMES.index(kind) if kind else -1
        try:
            tall = float(str(item["tags"].get("height", "0")).split()[0])
        except ValueError:
            tall = 0.0
        if item["type"] == "tree":
            result.append((*item["points"][0], number, tall))
        elif len(item["points"]) > 1:
            result += [(x, y, number, tall) for x, y in _along(item["points"], 7.0) + dice.normal(0, 0.4, (len(_along(item["points"], 7.0)), 2))]
    return result


def scatter(height: np.ndarray, grid: Grid, share: np.ndarray, cover: np.ndarray, reflect: np.ndarray, features: list[dict], blocked: np.ndarray, lat: float, chosen: list[dict] = (), seed: int = 0) -> dict[str, np.ndarray]:
    """All trees of the terrain as arrays x, y (north), z, kind, height."""
    dice = np.random.default_rng([seed, 77])
    closed = clear_of(features, grid, height, blocked)
    green = fill(vegetation_index(reflect), 0.5)
    at = lambda field, x, y: field[tuple(np.clip(np.rint(v).astype(int), 0, grid.size - 1) for v in grid.index(x, y))]
    side = int(2 * grid.half / STEP)
    gx, gy = np.meshgrid(np.arange(side), np.arange(side))
    x = -grid.half + (gx.ravel() + 0.5 + dice.uniform(-0.42, 0.42, side * side)) * STEP
    y = grid.half - (gy.ravel() + 0.5 + dice.uniform(-0.42, 0.42, side * side)) * STEP

    built = ndimage.gaussian_filter((cover == lc.BUILT).astype(np.float32), 20 / grid.spacing)
    wood, grass, heath = share[INDEX["forest"]], share[INDEX["grass"]], share[INDEX["moss"]]
    crop = ndimage.uniform_filter((cover == lc.CROP).astype(np.float32), 5)
    # In towns the satellite mixes trees with roofs, so a strong green there means trees.
    chance = 0.94 * ramp(wood, 0.25, 0.7)
    # Single trees in the open belong to land that has woods. Where the land cover knows none far and wide, wind, cold or sheep keep it bare.
    wooded = ramp(_around((cover == lc.TREE).astype(np.float32), int(500 / grid.spacing)), 0.005, 0.10)
    chance = np.maximum(chance, grass * ramp(green, 0.55, 0.8) * np.where(built > 0.15, 0.30, 0.05 * wooded) * (1 - 0.9 * crop))
    chance = np.maximum(chance, heath * 0.10 * (1 - crop) * wooded)
    chance = chance * (1 - ramp(np.hypot(*np.gradient(height.astype(np.float32), grid.spacing)), 1.3, 2.2))  # nothing holds on to a wall of rock
    chance[closed] = 0
    keep = dice.uniform(0, 1, len(x)) < at(chance, x, y)
    x, y = x[keep], y[keep]
    inside = np.maximum(np.abs(x), np.abs(y)) < grid.half - 6
    x, y = x[inside], y[inside]
    warmth = temperature(lat, at(height, x, y))
    town = at(built, x, y) > 0.2
    forest = at(wood, x, y) > 0.4
    shares = np.where(town[:, None], _mix(TOWN, warmth), _mix(WOODS, warmth))
    # Bamboo and conifer plantations grow in groves of their own.
    if len(x):
        grove = at(noise(grid, 130, 301), x, y)
        for name, low in (("bamboo", 0.35), ("cedar", 0.15)):
            k = NAMES.index(name)
            there = grove if name == "bamboo" else at(noise(grid, 260, 302), x, y)
            inside = there > low
            boost = np.where(inside & ~town, 5.0, 0.12)
            shares[:, k] *= np.where((shares[:, k] > 0) & (shares[:, k] < 0.5), boost, 1.0)
    # Alone in the open stand bushes as often as trees.
    shares[~forest & ~town, NAMES.index("shrub")] += 0.9
    kind = _choose(shares, dice)
    kind = np.where((warmth < 1.5) & (warmth > -3), NAMES.index("shrub"), kind)
    alive = warmth > -3
    x, y, kind, warmth, forest = (v[alive] for v in (x, y, kind, warmth, forest))
    usual = np.array([KINDS[n].height for n in NAMES])
    # Trees get shorter towards the tree line, and old woods in mild rain are tall.
    tall = usual[kind] * np.clip(0.55 + warmth / 16, 0.6, 1.15) * dice.lognormal(0, 0.17, len(kind)) * np.where(forest, 1.1, 0.9)

    single = _mapped(features, grid, dice) + [(t["x"], t["y"], NAMES.index(t["species"]), t["height"]) for t in chosen]
    if single:
        extra = np.array(single, float)
        extra = extra[np.maximum(np.abs(extra[:, 0]), np.abs(extra[:, 1])) < grid.half - 6]
        which = extra[:, 2].astype(int)
        unknown = which < 0
        if unknown.any():
            guess = _mix(TOWN, temperature(lat, at(height, extra[:, 0], extra[:, 1])))
            guess[:, NAMES.index("shrub")] = 0
            which = np.where(unknown, _choose(guess, dice), which)
        high = np.where(extra[:, 3] > 0.5, extra[:, 3], usual[which] * dice.uniform(0.75, 1.05, len(extra)))
        if len(x) and len(extra):  # a known tree takes the place of guessed ones
            from scipy.spatial import cKDTree

            near, _ = cKDTree(extra[:, :2]).query(np.stack([x, y], 1), distance_upper_bound=4.5)
            free = ~np.isfinite(near)
            x, y, kind, tall = x[free], y[free], kind[free], tall[free]
        x, y, kind, tall = np.concatenate([x, extra[:, 0]]), np.concatenate([y, extra[:, 1]]), np.concatenate([kind, which]), np.concatenate([tall, high])
    return {"x": x, "y": y, "z": sample(height, grid, x, y), "kind": kind, "height": np.clip(tall, 0.4, TALLEST)}


def tiles(trees: dict[str, np.ndarray], half: float, seed: int = 0) -> list[dict]:
    """Records for the game by squares of 1024 m, sorted by cells of 256 m and then of 64 m, with the start of every small cell."""
    dice = np.random.default_rng([seed, 78])
    n = len(trees["x"])
    east, south = trees["x"] + half, half - trees["y"]
    column, row = (east // TILE).astype(int), (south // TILE).astype(int)
    result = []
    for r in range(int(2 * half // TILE)):
        for c in range(int(2 * half // TILE)):
            here = np.nonzero((column == c) & (row == r))[0]
            if not len(here):
                continue
            x, z, y = east[here] - c * TILE, south[here] - r * TILE, trees["z"][here]
            far = (z // FAR_CELL) * 4 + x // FAR_CELL
            near = ((z % FAR_CELL) // NEAR_CELL) * 4 + (x % FAR_CELL) // NEAR_CELL
            cell = (far * 16 + near).astype(int)
            order = np.argsort(cell, kind="stable")
            low = float(np.floor(y.min()))
            data = np.zeros(len(here), RECORD)
            data["x"], data["z"], data["y"] = np.clip(x * 64, 0, 65535)[order], np.clip(z * 64, 0, 65535)[order], np.clip((y - low) * 16, 0, 65535)[order]
            data["look"] = trees["kind"][here][order] * 2 + dice.integers(0, 2, len(here))
            data["size"] = np.rint(np.sqrt(trees["height"][here][order] / TALLEST) * 255)
            for name in ("yaw", "hue", "light"):
                data[name] = dice.integers(0, 256, len(here))
            starts = np.concatenate([[0], np.cumsum(np.bincount(cell, minlength=256))]).astype("<u4")
            result.append({"column": c, "row": r, "x": -half + c * TILE, "z": -half + r * TILE, "low": low, "count": len(here), "starts": starts, "records": data})
    return result


def write(path, parts: list[dict]) -> list[dict]:
    """One file for all squares of a scene. Returns what the game needs to find them."""
    listing, at = [], 0
    with open(path, "wb") as handle:
        for part in parts:
            body = part["starts"].tobytes() + part["records"].tobytes()
            handle.write(body)
            listing.append({k: part[k] for k in ("x", "z", "low", "count")} | {"high": round(int(part["records"]["y"].max()) / 16, 1), "at": at})
            at += len(body)
    return listing
