"""Decide where trees stand and of what kind they are.

A map of the height of the leaves, made from pictures of one metre, says where trees stand and how tall they are. Where it
is missing, the land cover and the satellite say where it is wooded. The map of the streets knows single trees, rows and
orchards. What kind they are follows from the part of the world, the usual temperature at that height, and their size.
"""

from __future__ import annotations

import re

import numpy as np
import shapely
from PIL import Image, ImageDraw
from scipy import ndimage
from scipy.spatial import cKDTree
from scipy.special import ndtr, ndtri

from ..colour import luminance
from ..geo import Grid
from ..materials import INDEX
from ..plants.growth import KINDS, NAMES
from ..sources import landcover as lc
from .bridges import is_bridge
from .buildings import cover as covered, is_sunk
from .ground import ROAD_WIDTH, fill, ramp, road_width, vegetation_index
from .terrain import _along, _dice, chance as luck_at, noise, sample
from .walks import WIDTH as WAY_WIDTH, aside

TILE, FAR_CELL, NEAR_CELL = 1024.0, 256.0, 64.0
TALLEST = 60.0
# Three pixels of four bytes, read by plant_far.gdshader. crowd: 0 for a tree that stands alone, 255 deep in a wood.
RECORD = np.dtype([("x", "<u2"), ("z", "<u2"), ("y", "<u2"), ("look", "u1"), ("size", "u1"), ("yaw", "u1"), ("hue", "u1"), ("light", "u1"), ("crowd", "u1")])
STEP = 6.0  # metres between trees in a closed wood, where only the land cover is known
LOWEST = 2.6  # metres; what is lower on the map of heights may be grass or a car
CROWNS = ((14.0, 99.0, 5.6), (9.0, 14.0, 4.8), (5.0, 9.0, 3.8), (LOWEST, 5.0, 2.4))  # trees of this height keep that distance
# Yearly mean temperature at sea level by latitude.
SEA_LEVEL = ((0, 15, 25, 35, 45, 55, 63, 70, 90), (27, 27, 22.5, 15.5, 11, 7, 4, -7, -18))
# Parts of the world with their own trees: south, north, west, east.
REGIONS = {"taiwan": (21.5, 26.5, 119.0, 122.4), "japan": (24.0, 46.0, 122.4, 146.0), "iceland": (63.0, 67.0, -25.0, -13.0), "mediterranean": (30.0, 44.6, -10.0, 37.0), "russia": (50.0, 70.0, 27.0, 90.0)}
# Share of every kind of tree in a wood, by yearly mean temperature.
WOODS = {
    "taiwan": {
        22: {"acacia": 0.34, "broadleaf": 0.18, "laurel": 0.15, "camphor": 0.09, "bamboo": 0.12, "banyan": 0.04, "betel": 0.02, "bush": 0.06},
        19: {"laurel": 0.34, "broadleaf": 0.20, "bamboo": 0.14, "cedar": 0.12, "camphor": 0.05, "acacia": 0.05, "tree_fern": 0.05, "bush": 0.05},
        15: {"laurel": 0.40, "cedar": 0.32, "broadleaf": 0.12, "tree_fern": 0.05, "bamboo": 0.05, "sweetgum": 0.06},
        11: {"hemlock": 0.30, "laurel": 0.25, "cedar": 0.23, "pine": 0.15, "sweetgum": 0.04, "bush": 0.03},
        7: {"hemlock": 0.51, "fir": 0.23, "pine": 0.23, "bush": 0.03},
        4: {"fir": 0.72, "hemlock": 0.20, "snag": 0.05, "creeper": 0.03}, 2.6: {"fir": 0.45, "creeper": 0.45, "shrub": 0.10}, 1.5: {"creeper": 0.8, "shrub": 0.2},
    },
    "japan": {
        16: {"laurel": 0.34, "broadleaf": 0.24, "cedar": 0.26, "bamboo": 0.08, "camphor": 0.04, "bush": 0.04},
        12: {"cedar": 0.34, "broadleaf": 0.28, "pine": 0.14, "sweetgum": 0.12, "laurel": 0.08, "bush": 0.04},
        9: {"broadleaf": 0.26, "larch": 0.24, "pine": 0.18, "cedar": 0.16, "sweetgum": 0.12, "bush": 0.04},
        6: {"larch": 0.32, "fir": 0.24, "hemlock": 0.18, "broadleaf": 0.14, "birch": 0.12},
        3: {"fir": 0.50, "larch": 0.32, "birch": 0.18}, 1: {"larch": 0.5, "birch": 0.3, "shrub": 0.2}, 0: {"shrub": 1.0},
    },
    "iceland": {3: {"birch": 0.72, "fir": 0.12, "larch": 0.07, "pine": 0.04, "bush": 0.05}, 1: {"birch": 0.9, "shrub": 0.1}, 0: {"shrub": 1.0}},
    "mediterranean": {
        # The sea keeps these coasts some 3 degrees warmer than temperature() says for their latitude.
        12: {"laurel": 0.36, "stone_pine": 0.28, "broadleaf": 0.18, "column_cypress": 0.08, "bush": 0.10},
        7: {"broadleaf": 0.62, "laurel": 0.10, "pine": 0.10, "linden": 0.08, "fir": 0.05, "bush": 0.05}, 2: {"fir": 0.55, "broadleaf": 0.30, "pine": 0.15}, -2: {"pine": 0.5, "shrub": 0.5}, -3: {"shrub": 1.0},
    },
    "russia": {6: {"poplar": 0.32, "fir": 0.22, "linden": 0.16, "broadleaf": 0.14, "pine": 0.12, "bush": 0.04}, 1: {"fir": 0.45, "poplar": 0.30, "pine": 0.25}, 0: {"fir": 0.5, "birch": 0.5}},
    "elsewhere": {
        22: {"broadleaf": 0.42, "laurel": 0.30, "banyan": 0.08, "bamboo": 0.08, "bush": 0.12},
        17: {"broadleaf": 0.40, "laurel": 0.34, "pine": 0.10, "bamboo": 0.06, "bush": 0.10},
        12: {"broadleaf": 0.56, "linden": 0.12, "pine": 0.14, "fir": 0.12, "bush": 0.06},
        8: {"broadleaf": 0.38, "fir": 0.30, "poplar": 0.12, "linden": 0.08, "pine": 0.12}, 4: {"fir": 0.62, "larch": 0.14, "pine": 0.14, "birch": 0.10}, 2: {"fir": 0.5, "birch": 0.25, "shrub": 0.25}, 0: {"shrub": 1.0},
    },
}
TOWN = {
    "taiwan": {20: {"camphor": 0.23, "banyan": 0.16, "broadleaf": 0.18, "alstonia": 0.04, "terminalia": 0.05, "araucaria": 0.02, "laurel": 0.06, "acacia": 0.05, "flame": 0.04, "sweetgum": 0.03, "cherry": 0.05, "royal_palm": 0.03, "bald_cypress": 0.02, "clipped": 0.02, "bush": 0.05}, 14: {"broadleaf": 0.35, "sweetgum": 0.2, "cherry": 0.2, "cedar": 0.15, "bush": 0.1}},
    "japan": {14: {"broadleaf": 0.34, "camphor": 0.14, "cherry": 0.20, "sweetgum": 0.14, "pine": 0.08, "clipped": 0.05, "bush": 0.05}, 8: {"cherry": 0.24, "sweetgum": 0.24, "broadleaf": 0.24, "pine": 0.15, "clipped": 0.05, "bush": 0.08}},
    "iceland": {4: {"birch": 0.6, "poplar": 0.25, "fir": 0.15}},
    "mediterranean": {12: {"broadleaf": 0.26, "stone_pine": 0.32, "laurel": 0.22, "linden": 0.06, "column_cypress": 0.08, "bush": 0.06}, 5: {"broadleaf": 0.6, "linden": 0.3, "bush": 0.1}},
    "russia": {6: {"linden": 0.44, "poplar": 0.20, "broadleaf": 0.22, "birch": 0.06, "fir": 0.04, "bush": 0.04}},
    "elsewhere": {20: {"broadleaf": 0.46, "banyan": 0.16, "royal_palm": 0.10, "flame": 0.08, "laurel": 0.12, "bush": 0.08}, 12: {"broadleaf": 0.5, "linden": 0.2, "sweetgum": 0.14, "cherry": 0.08, "bush": 0.08}, 4: {"broadleaf": 0.4, "linden": 0.3, "birch": 0.15, "fir": 0.15}},
}
# What stands under trees and along the edge of a wood, down to the ground.
UNDER = {"taiwan": {"bush": 0.62, "shrub": 0.26, "tree_fern": 0.06, "bamboo": 0.06}, "japan": {"bush": 0.6, "shrub": 0.4}, "iceland": {"birch": 0.4, "shrub": 0.6}}
SPECIES = ((r"podocarpus|羅漢松", "clipped"), (r"ficus|榕", "banyan"), (r"terminalia|欖仁", "terminalia"), (r"alstonia|黑板樹", "alstonia"), (r"araucaria|南洋杉", "araucaria"), (r"pinus pinea", "stone_pine"), (r"pinus|\bpine\b|松(?!柏)", "pine"), (r"taxodium|落羽", "bald_cypress"), (r"cinnamomum|樟", "camphor"), (r"acacia|相思", "acacia"), (r"\bcupressus", "column_cypress"), (r"larix|落葉松", "larch"),
           (r"abies|picea|冷杉|雲杉|ель", "fir"), (r"tsuga|鐵杉", "hemlock"), (r"juniperus|龍柏|圓柏", "juniper"), (r"cryptomeria|chamaecyparis|cunninghamia|taiwania|柳杉|檜|柏|杉", "cedar"), (r"liquidambar|acer|楓|槭", "sweetgum"), (r"betula|樺|берез", "birch"), (r"tilia|椴|липа", "linden"), (r"populus|楊|тополь", "poplar"),
           (r"areca|檳榔", "betel"), (r"phoenix|butia|海棗", "date_palm"), (r"roystonea|palm|livistona|cocos|椰|棕|蒲葵", "royal_palm"), (r"prunus|櫻|梅|桃|李", "cherry"), (r"delonix|鳳凰", "flame"), (r"bambus|phyllostachys|竹", "bamboo"), (r"citrus|柚|文旦|柑|橘|茶花|camellia|杜鵑|桂花", "bush"), (r"quercus ilex|laurus|楠|青剛櫟", "laurel"))


CONIFER = {"taiwan": "cedar", "japan": "cedar", "mediterranean": "stone_pine"}  # what "needleleaved" on the map means there, elsewhere it is a fir
NEEDLES = ("cedar", "pine", "fir", "hemlock", "snag", "larch", "stone_pine", "column_cypress", "juniper", "bald_cypress", "araucaria", "creeper")
# How the leaves of a kind differ from the mean of its picture: hue (above 0 yellower, below bluer) and brightness, and how much single trees differ.
TONES = {"camphor": (-0.14, -0.27, 1.0), "sweetgum": (-0.05, -0.16, 1.2), "banyan": (-0.24, -0.30, 0.8), "laurel": (-0.20, -0.22, 1.2), "acacia": (0.02, -0.16, 0.8), "bamboo": (0.14, 0.05, 1.0), "broadleaf": (-0.02, -0.06, 1.8), "bush": (-0.03, -0.10, 1.6),
         "stone_pine": (-0.06, -0.10, 1.0), "column_cypress": (-0.16, -0.20, 0.7), "flame": (0.08, 0.05, 1.0), "birch": (0.04, -0.12, 1.5), "cherry": (0.02, -0.04, 1.2), "linden": (0.10, 0.04, 1.2), "cedar": (-0.08, -0.08, 1.0), "pine": (0.02, 0.04, 1.2), "alstonia": (-0.02, -0.08, 0.9), "terminalia": (0.10, 0.10, 0.7), "date_palm": (-0.30, 0.05, 0.6), "araucaria": (-0.12, -0.20, 0.7), "juniper": (-0.16, -0.22, 0.8), "creeper": (0.10, -0.16, 1.2), "clipped": (-0.10, -0.22, 0.6)}


def flora(lat: float, lon: float | None) -> str:
    """Which part of the world the trees belong to."""
    for name, (south, north, west, east) in REGIONS.items():
        if lon is not None and south <= lat <= north and west <= lon <= east:
            return name
    return "elsewhere"


def temperature(lat: float, height):
    """Yearly mean in degrees Celsius."""
    return np.interp(abs(lat), *SEA_LEVEL) - 0.0055 * np.maximum(height, 0)


def tree_line(lat: float, lon: float | None) -> float:
    """Metres above the sea from which on only shrubs grow. In the north the summers decide, not the mean of the year, so nothing is said there."""
    last = max((degrees for degrees, kinds in WOODS[flora(lat, lon)].items() if set(kinds) <= {"shrub", "creeper"}), default=-20.0)
    line = float(np.interp(abs(lat), *SEA_LEVEL) - last - 1.3) / 0.0055
    return line if line > 1000 else np.inf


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


def _choose(shares: np.ndarray, luck: np.ndarray) -> np.ndarray:
    limit = np.cumsum(shares, 1)
    return (luck[:, None] * limit[:, -1:] > limit).sum(1).clip(0, len(NAMES) - 1)


class Dice:
    """Chance that hangs on the place alone, to a sixteenth of a metre: two squares of a region that both see a tree make the same of it, and one tree more changes no other. number tells one throw from another."""

    def __init__(self, grid: Grid):
        self.grid = grid

    def uniform(self, low: float, high: float, x, y, number: int) -> np.ndarray:
        east, north = self.grid.origin
        return low + (high - low) * luck_at(np.floor((np.asarray(y, float) + north) * 16), np.floor((np.asarray(x, float) + east) * 16), number)

    def normal(self, middle: float, wide: float, x, y, number: int) -> np.ndarray:
        return middle + wide * ndtri(self.uniform(1e-4, 1 - 1e-4, x, y, number))

    def field(self, low: float, high: float, number: int) -> np.ndarray:
        """One for every cell of the grid."""
        return self.uniform(low, high, self.grid.x()[None, :], self.grid.y()[:, None], number).astype(np.float32)

    def spots(self, step: float, spread: float, number: int) -> tuple[np.ndarray, np.ndarray]:
        """One place in every cell of a coarser net that lies the same in all squares."""
        lines = []
        for start in np.array(self.grid.origin) - self.grid.half:
            first = np.ceil(start / step)
            lines.append((np.arange(first, np.floor((start + 2 * self.grid.half) / step)) + 0.5) * step - start - self.grid.half)
        x, y = (v.ravel() for v in np.meshgrid(*lines))
        return x + step * self.uniform(-spread, spread, x, y, number), y + step * self.uniform(-spread, spread, x, y, number + 1)


def _company(x: np.ndarray, y: np.ndarray, size: float, seed: int) -> np.ndarray:
    """A number between 0 and 1 that neighbours share: trees of one kind were planted, or sowed themselves, side by side."""
    u = (x + 0.30 * size * np.sin(y / size * 2.3 + seed) + 0.15 * size * np.sin(y / size * 5.1)) / size
    v = (y + 0.30 * size * np.sin(x / size * 2.1 + seed) + 0.15 * size * np.sin(x / size * 4.7)) / size
    return ndtr(2 * _dice(np.floor(v), np.floor(u), seed))


def clear_of(features: list[dict], grid: Grid, height: np.ndarray, blocked: np.ndarray) -> np.ndarray:
    """Where no tree can stand: on roads, paths, railways, tracks, pitches and water, before the doors of a campus, and against walls."""
    sheet = Image.new("L", (grid.size, grid.size))
    pen = ImageDraw.Draw(sheet)
    cells = lambda points: [(float(c), float(r)) for r, c in zip(*grid.index(*np.asarray(points, float).T))]
    for item in features:
        kind, tags = item["kind"], item["tags"]
        if kind in ("highway", "railway") and item["shape"] != "point" and not tags.get("tunnel") and len(item["points"]) > 1:
            width = 7 if kind == "railway" else road_width(item) + (3.0 if item["type"] in ROAD_WIDTH else 1.4)
            width += 4 if is_bridge(item) else 0  # the crowns beside it are no lower than its deck
            if item["shape"] == "area" and item["type"] in ("pedestrian", "platform", "service"):
                pen.polygon(cells(item["points"]), fill=255)
            pen.line(cells(item["points"]), fill=255, width=max(2, round(width / grid.spacing)), joint="curve")
        elif item["shape"] == "area" and item["type"] in ("pitch", "track", "swimming_pool", "parking", "water", "motorcycle_parking", "quarry", "sight", "clearing"):
            pen.polygon(cells(item["points"]), fill=255)
        elif kind == "waterway" and item["shape"] == "line" and item["type"] in ("river", "stream", "canal"):
            pen.line(cells(item["points"]), fill=255, width=max(2, round((14 if item["type"] == "river" else 4) / grid.spacing)), joint="curve")
    return (np.asarray(sheet) > 0) | blocked


def _within(shapes: list, x: np.ndarray, y: np.ndarray) -> np.ndarray:
    hit = np.zeros(len(x), bool)
    if shapes:
        hit[shapely.STRtree(shapes).query(shapely.points(x, y), predicate="within")[0]] = True
    return hit


def _houses(features: list[dict]) -> list[shapely.Polygon]:
    """All houses that the map knows, also those that a landmark builds: its models may not be loaded when trees are planted. The landmark writes
    the floors of its houses into the map (worldgen:base), because some of them come from the survey and not from the map."""
    shapes = [shapely.Polygon(item["points"]).buffer(0) for item in features if item["shape"] == "area" and len(item["points"]) > 3
              and ("worldgen:base" in item["tags"] or item["kind"] == "building" and item["type"] not in ("no", "demolished") and not is_sunk(item["tags"])
                   and not {"min_height", "building:min_level"} & item["tags"].keys())]
    return [part for shape in shapes for part in shapely.get_parts(shape) if part.area > 0]


def _on_road(features: list[dict], x: np.ndarray, y: np.ndarray) -> np.ndarray:
    """What would stand on a carriageway or less than 0.8 m beside it. The cells of clear_of() are too coarse to tell."""
    strips = [shapely.LineString(np.asarray(item["points"], float)[:, :2]).buffer(road_width(item) / 2 + 0.8) for item in features
              if item["kind"] == "highway" and item["shape"] == "line" and item["type"] in ROAD_WIDTH and len(item["points"]) > 1 and not item["tags"].get("tunnel") and not is_bridge(item)]
    return _within(strips, x, y)


def _trails(features: list[dict], paths: list) -> list[shapely.Polygon]:
    """Strips along the ways of the map that are no paths with an outline of their own, such as trails in the mountains."""
    ways = [item for item in features if item["kind"] == "highway" and item["shape"] == "line" and item["type"] in WAY_WIDTH and len(item["points"]) > 1
            and not item["tags"].get("tunnel") and not is_bridge(item)]
    if not ways:
        return []
    lines = np.array([shapely.LineString(np.asarray(item["points"], float)[:, :2]) for item in ways], object)
    wide = np.array([WAY_WIDTH[item["type"]] for item in ways])
    middle = shapely.get_coordinates(shapely.line_interpolate_point(lines, 0.5, normalized=True))
    return list(shapely.buffer(lines, wide / 2, cap_style="flat")[~_within(paths, *middle.T)])


def _in_picture(spot: tuple[float, float, float], x: np.ndarray, y: np.ndarray, wide: np.ndarray) -> np.ndarray:
    """What would fill the first picture of a scene, seen from x, y in the direction heading: all within 10 m, and crowns in the next 20 m of the view."""
    east, north, way = x - spot[0], y - spot[1], np.radians(spot[2])
    ahead, side = east * np.sin(way) + north * np.cos(way), np.abs(east * np.cos(way) - north * np.sin(way))
    away = np.hypot(east, north) - wide / 2
    return (away < 10) | (away < 30) & (ahead > 0) & (side - wide / 2 < 0.7 * ahead)


def _named(tags: dict) -> str | None:
    text = " ".join(str(tags.get(k, "")) for k in ("species", "genus", "species:zh", "taxon", "name", "species:en")).lower()
    for pattern, kind in SPECIES:
        if re.search(pattern, text):
            return kind
    return "royal_palm" if tags.get("leaf_type") == "palm" else None


def _metres(tags: dict) -> float:
    """Height that the map gives, or 0"""
    try:
        high = float(str(tags.get("height", "0")).split()[0])
    except (ValueError, IndexError):
        return 0.0
    return high if 0 < high < TALLEST else 0.0


def _told(features: list[dict], shares: np.ndarray, tall: np.ndarray, x: np.ndarray, y: np.ndarray, dice) -> None:
    """Woods whose entry in the map names the trees or their height, or at least says whether they have needles."""
    needles = np.array([name in NEEDLES for name in NAMES])
    for item in features:
        if item["shape"] != "area" or item["type"] not in ("wood", "forest", "scrub", "grove") or len(item["points"]) < 4:
            continue
        kind, leaf = _named(item["tags"]), item["tags"].get("leaf_type")
        if kind or leaf in ("needleleaved", "broadleaved"):
            ring = np.asarray(item["points"], float)[:, :2]
            box = np.nonzero((x >= ring[:, 0].min()) & (x <= ring[:, 0].max()) & (y >= ring[:, 1].min()) & (y <= ring[:, 1].max()))[0]
            here = box[shapely.contains_xy(shapely.Polygon(ring).buffer(0), x[box], y[box])]
            if high := _metres(item["tags"]):
                tall[here] = np.maximum(tall[here], high * dice.uniform(0.7, 1.05, x[here], y[here], 1))
            if kind:
                others = 0.15 * min(1.0, shapely.Polygon(ring).area / 5000)  # a small grove was planted
                shares[here] *= others / np.maximum(shares[here].sum(1, keepdims=True), 1e-9)
                shares[here, NAMES.index(kind)] += 1 - others
            else:
                shares[here] *= np.where(needles == (leaf == "needleleaved"), 1.0, 0.05)


def _mapped(features: list[dict], place: str, dice) -> list[tuple]:
    """Trees that the map knows one by one: x, y, kind or -1, height or 0, a number that the trees of one row share, and the direction of a hedge."""
    result = []
    for item in features:
        if item["kind"] == "barrier" and item["type"] == "hedge" and len(item["points"]) > 1:
            spots = _along(item["points"], 1.0)
            ahead = np.gradient(spots, axis=0)
            result += [(x, y, NAMES.index("hedge"), 1.2, 0.0, turn) for (x, y), turn in zip(spots, np.arctan2(ahead[:, 1], ahead[:, 0]))]
        if item["kind"] != "natural" or item["type"] not in ("tree", "tree_row"):
            continue
        kind = _named(item["tags"]) or (CONIFER.get(place, "fir") if item["tags"].get("leaf_type") == "needleleaved" else None)
        number, luck, tall = NAMES.index(kind) if kind else -1, float(luck_at(*np.floor(np.array(item.get("spot", item["points"][0][:2])) * 16)[::-1], 2)), _metres(item["tags"])
        if item["type"] == "tree":
            result.append((*item["points"][0], number, tall, luck, np.nan))
        elif len(item["points"]) > 1:
            spots = _along(item["points"], 7.0)
            result += [(x, y, number, tall, luck, np.nan) for x, y in spots + np.column_stack([dice.normal(0, 0.4, *spots.T, k) for k in (3, 4)])]
    return result


def _tended(features: list[dict], grid: Grid) -> np.ndarray:
    """Where somebody mows the grass and saws off low branches."""
    sheet = Image.new("L", (grid.size, grid.size))
    pen = ImageDraw.Draw(sheet)
    for item in features:
        if item["shape"] == "area" and item["type"] in ("university", "college", "school", "park", "garden", "grass", "village_green", "recreation_ground", "hospital", "place_of_worship"):
            pen.polygon([(float(c), float(r)) for r, c in zip(*grid.index(*np.asarray(item["points"], float).T))], fill=255)
    return np.asarray(sheet) > 0


def _walls(homes: list, grid: Grid, houses: np.ndarray | None) -> np.ndarray:
    """Metres to the next house. homes: their outlines, houses: where they stand, with what the map does not know and with a margin of 3 m."""
    sheet = Image.new("L", (grid.size, grid.size))
    pen = ImageDraw.Draw(sheet)
    for home in homes:
        pen.polygon([(float(c), float(r)) for r, c in zip(*grid.index(*np.asarray(home.exterior.coords).T))], fill=255)
    built = np.asarray(sheet) > 0
    if houses is not None:
        built |= ndimage.binary_erosion(houses, iterations=max(1, round(3.0 / grid.spacing)))
    return ndimage.distance_transform_edt(~built) * grid.spacing if built.any() else np.full(built.shape, 1e3)


def tops(leaves: np.ndarray, closed: np.ndarray, spacing: float, dice) -> tuple[np.ndarray, np.ndarray]:
    """Rows and columns of single trees in a map of the height of the leaves: first where it is highest, then wherever leaves are left over."""
    rough = ndimage.gaussian_filter(leaves, 0.6) + dice.field(0, 1.5, 5)
    free, found = (leaves >= LOWEST) & ~closed, np.zeros(leaves.shape, bool)
    for low, high, room in CROWNS:
        reach = int(np.ceil(room / spacing))
        disk = np.hypot(*np.mgrid[-reach:reach + 1, -reach:reach + 1]) * spacing <= room
        here = free & (leaves >= low) & (leaves < high)
        for _ in range(3):
            value = np.where(here, rough, 0)
            found |= here & (value == ndimage.maximum_filter(value, footprint=disk))
            if not found.any():
                break
            taken = ndimage.distance_transform_edt(~found) * spacing <= room
            here &= ~taken
        free &= ~here if not found.any() else ~taken
    return np.nonzero(found)


def _tidal(height: np.ndarray, slope: np.ndarray, cover: np.ndarray, built: np.ndarray) -> np.ndarray:
    """Flats that every tide covers: nearly level, below 2 m, and joined to the sea without a dike between."""
    low, _ = ndimage.label((height < 2.0) & (built < 0.1))
    wet = np.unique(low[(cover == lc.WATER) & (height < 0.3)])
    return np.isin(low, wet[wet > 0]) & (slope < 0.02)


def _closed(x, y, tall, kind, wood: np.ndarray, leaves: np.ndarray, grid: Grid, dice) -> tuple[np.ndarray, ...]:
    """More trees where a wood still shows its floor between the crowns: x, y, height and kind, the kind being that of a neighbour."""
    wide, last = np.array([KINDS[n].width for n in NAMES]), int(12 / grid.spacing)
    away = np.hypot(*np.mgrid[-last:last + 1, -last:last + 1])
    old = cKDTree(np.column_stack([x, y]))
    more = [np.zeros((0, 2)), np.zeros(0), np.zeros(0, int)]
    inside = ndimage.binary_erosion(wood)
    for _ in range(3):
        spots, high, which = (np.concatenate(pair) for pair in zip((np.column_stack([x, y]), tall, kind), more))
        row, column = (np.clip(np.rint(v).astype(int), 0, grid.size - 1) for v in grid.index(*spots.T))
        reach = np.clip(np.rint(0.55 * wide[which] * high / grid.spacing), 0, last).astype(int)
        under = np.zeros(wood.shape, bool)
        for r in np.unique(reach):
            down, right = np.nonzero(away <= r + 0.2)
            under[np.clip(row[reach == r][:, None] + down - last, 0, grid.size - 1), np.clip(column[reach == r][:, None] + right - last, 0, grid.size - 1)] = True
        room = np.where(inside, ndimage.distance_transform_edt(~under) * grid.spacing, 0) + dice.field(0, 0.4, 6)
        row, column = np.nonzero((room > 2.4) & (room == ndimage.maximum_filter(room, size=max(3, int(5 / grid.spacing) | 1))))
        if not len(row):
            break
        new = np.column_stack([column * grid.spacing - grid.half, grid.half - row * grid.spacing])
        new = new + np.column_stack([dice.uniform(-0.4, 0.4, *new.T, k) for k in (7, 8)]) * grid.spacing
        # A tree between others fills the gap that they leave.
        _, near = old.query(new, k=min(4, len(x)))
        near = near.reshape(len(new), -1)
        near = near[np.arange(len(new)), (dice.uniform(0, 1, *new.T, 9) * near.shape[1]).astype(int)]
        size = np.minimum(np.maximum(tall[near], leaves[row, column]) * dice.uniform(0.6, 0.95, *new.T, 10), 2.6 * (room[row, column] + 1) / wide[kind[near]])
        more = [np.concatenate(pair) for pair in zip(more, (new, size, kind[near]))]
    return more[0][:, 0], more[0][:, 1], more[1], more[2]


def _scrub(grid: Grid, cover: np.ndarray, reflect: np.ndarray, green: np.ndarray, leaves: np.ndarray, warm: np.ndarray, closed: np.ndarray, dice) -> tuple[np.ndarray, np.ndarray]:
    """Creeping juniper above the last woods: it covers whole slopes. The land cover takes it for a wood, the map of leaves finds no tree."""
    x, y = dice.spots(2.3, 0.45, 11)
    dark = np.nan_to_num(luminance(reflect[..., :3]), nan=0.05)
    chance = ramp(green, 0.30, 0.55) * np.where(cover == lc.TREE, 1, ramp(dark, 0.050, 0.038)) * ramp(warm, 6.6, 5.4) * (leaves < LOWEST) * ~closed * ramp(noise(grid, 11, 311), -0.75, 0.25)
    row, column = (np.clip(np.rint(v).astype(int), 0, grid.size - 1) for v in grid.index(x, y))
    keep = dice.uniform(0, 1, x, y, 13) < 0.9 * chance[row, column]
    return x[keep], y[keep]


def _guessed(height, grid: Grid, share, cover, green, built, closed, dice) -> tuple[np.ndarray, np.ndarray]:
    """Where trees stand if only the land cover and the satellite are known."""
    x, y = dice.spots(STEP, 0.42, 14)
    wood, grass, heath, lawn = (share[INDEX[name]] for name in ("forest", "grass", "moss", "lawn"))
    crop = ndimage.uniform_filter((cover == lc.CROP).astype(np.float32), 5)
    chance = 0.94 * ramp(wood, 0.25, 0.7)
    # Single trees in the open belong to land that has woods. Where the land cover knows none far and wide, wind, cold or sheep keep it bare.
    wooded = ramp(_around((cover == lc.TREE).astype(np.float32), int(500 / grid.spacing)), 0.005, 0.10)
    # In towns the satellite mixes trees with roofs, so a strong green there means trees.
    chance = np.maximum(chance, grass * ramp(green, 0.55, 0.8) * np.where(built > 0.15, 0.30, 0.05 * wooded) * (1 - 0.9 * crop))
    chance = np.maximum(chance, lawn * ramp(green, 0.55, 0.8) * 0.12)
    chance = np.maximum(chance, heath * 0.10 * (1 - crop) * wooded)
    chance = chance * (1 - ramp(np.hypot(*np.gradient(height.astype(np.float32), grid.spacing)), 1.7, 2.7))  # nothing holds on to a wall of rock
    chance[closed] = 0
    row, column = (np.clip(np.rint(v).astype(int), 0, grid.size - 1) for v in grid.index(x, y))
    keep = dice.uniform(0, 1, x, y, 16) < chance[row, column]
    return x[keep], y[keep]


def _undergrowth(grid: Grid, wood: np.ndarray, built: np.ndarray, walls: np.ndarray, closed: np.ndarray, mown: np.ndarray, dice) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Bushes: a wood is closed down to the ground at its edge and beside its paths. In towns they stand in runs at the foot of houses. The third array marks these."""
    x, y = dice.spots(3.2, 0.45, 17)
    row, column = (np.clip(np.rint(v).astype(int), 0, grid.size - 1) for v in grid.index(x, y))
    at = lambda field: field[row, column]
    here, around = (at(ndimage.gaussian_filter(wood.astype(np.float32), metres / grid.spacing)) for metres in (4, 25))
    free = at(ndimage.distance_transform_edt(~closed)) * grid.spacing
    town, house = at(built), at(walls)
    edge = 0.42 * ramp(here, 0.10, 0.30) * (1 - ramp(here, 0.62, 0.85)) * ramp(around, 0.28, 0.5)
    path = 0.26 * ramp(around, 0.4, 0.6) * (free < 5.0)
    deep = 0.03 * ramp(around, 0.6, 0.9)
    chance = np.maximum(np.maximum(edge, path), deep) * (1 - 0.8 * ramp(town, 0.15, 0.4)) * (1 - 0.85 * at(mown))
    hedge = (house > 1.4) & (house < 3.6) & (_company(x + grid.origin[0], y + grid.origin[1], 14.0, 905) < 0.22) & (town > 0.1)
    keep = (dice.uniform(0, 1, x, y, 19) < np.where(hedge, 0.8, chance)) & (free > 1.0) & (house > 1.4)
    return x[keep], y[keep], hedge[keep]


def _closed_in(x: np.ndarray, y: np.ndarray, width: np.ndarray, half: float) -> np.ndarray:
    """How much the crowns of its neighbours shade a tree, 0 to 1."""
    cell, blur = 4.0, 1.75
    n = int(np.ceil(2 * half / cell))
    column, row = (np.clip((v / cell).astype(int), 0, n - 1) for v in (x + half, half - y))
    area = np.pi / 4 * width**2
    cover = np.zeros((n, n), np.float32)
    np.add.at(cover, (row, column), (area / cell**2).astype(np.float32))
    cover = ndimage.gaussian_filter(cover, blur)
    own = area / (2 * np.pi * (blur * cell) ** 2)
    return np.clip((cover[row, column] - own - 0.20) / 0.75, 0, 1)


def _tones(x, y, east, north, at, reflect, kind, dice) -> tuple[np.ndarray, np.ndarray]:
    """Hue (yellower above 0.5) and brightness of every crown: partly what the satellite sees there, partly its kind's and its own nature."""
    colour = np.nan_to_num(np.stack([at(reflect[..., k], x, y) for k in range(3)], 1).astype(np.float32), nan=0.05).clip(0.003, 1)
    warm, bright = np.log(colour[:, 0] / colour[:, 1]), np.log(luminance(colour))
    seen = lambda v: np.clip((v - np.median(v)) / max(float(np.percentile(v, 84) - np.percentile(v, 16)), 0.05), -1.2, 1.2) if len(v) else v
    side = _company(east, north, 38.0, 911) - 0.5, _company(east, north, 38.0, 912) - 0.5
    yellow, pale, own = np.array([TONES.get(name, (0.0, 0.0, 1.0)) for name in NAMES])[kind].T
    # As much as crowns differ on photographs from the air
    hue = 0.5 + yellow + 0.17 * seen(warm) + (0.32 * side[0] + dice.normal(0, 0.17, x, y, 20)) * own
    light = 0.5 + pale + 0.13 * seen(bright) + (0.30 * side[1] + dice.normal(0, 0.15, x, y, 21)) * own
    return np.clip(hue, 0, 1), np.clip(light, 0, 1)


def scatter(height: np.ndarray, grid: Grid, share: np.ndarray, cover: np.ndarray, reflect: np.ndarray, features: list[dict], blocked: np.ndarray, lat: float, chosen: list[dict] = (),
            lon: float | None = None, leaves: np.ndarray | None = None, houses: np.ndarray | None = None, paths: list = (),
            start: tuple[float, float, float] | None = None, rooms: list = ()) -> dict[str, np.ndarray]:
    """All trees of the terrain as arrays x, y (north), z, kind, height, turn, hue, light, crowd. leaves: height of the leaves above the ground, from sources/canopy.py. blocked is where nothing can stand, houses the part of it that is built. paths: outlines of what one walks on, see walks.footways(). start: x, y and heading where a visitor begins, who wants to see the place and not leaves. rooms: outlines of houses that one can walk into, see walks.outlines()."""
    dice = Dice(grid)
    place = flora(lat, lon)
    homes = _houses(features) + [shapely.Polygon(ring).buffer(0) for ring in rooms]
    blocked = blocked | covered(homes, grid, 3.0)
    closed, walls = clear_of(features, grid, height, blocked) | (share[INDEX["asphalt"]] > 0.3), _walls(homes, grid, houses)
    green = fill(vegetation_index(reflect), 0.5)
    at = lambda field, x, y: field[tuple(np.clip(np.rint(v).astype(int), 0, grid.size - 1) for v in grid.index(x, y))]
    built = ndimage.gaussian_filter((cover == lc.BUILT).astype(np.float32), 20 / grid.spacing)
    slope = np.hypot(*np.gradient(ndimage.gaussian_filter(height, 6 / grid.spacing), grid.spacing))
    closed |= _tidal(height, slope, cover, built)
    known = leaves is not None and np.isfinite(leaves).mean() > 0.8
    if known:
        leaves = np.where((cover == lc.WATER) | ~np.isfinite(leaves), 0, leaves).astype(np.float32)
        # Nobody mows a steep slope: where it is green without high trees, bushes and young trees cover it, in some places higher than in others.
        wild = (slope > 0.27) & (cover == lc.TREE) & (leaves < LOWEST) & (green > 0.55)
        # Where it has the colour of the wood beside it, that wood goes on, and only the map has a hole there.
        near = ndimage.gaussian_filter((leaves > 6).astype(np.float32), 40 / grid.spacing) + 1e-3
        beside = lambda field: ndimage.gaussian_filter(np.where(leaves > 6, field, 0).astype(np.float32), 40 / grid.spacing) / near
        dark = np.nan_to_num(luminance(reflect[..., :3]), nan=1.0)
        same = wild & (near > 0.15) & (green > beside(green) - 0.07) & (dark < 1.35 * beside(dark))
        cold = temperature(lat, height)
        low = np.where(cold < 6.0, 0, np.clip(5.0 + 3.5 * noise(grid, 45, 307) + 2.5 * noise(grid, 13, 308), LOWEST, 12))  # in the cold it is scrub, see _scrub()
        leaves = np.where(same, beside(leaves) * (0.8 + 0.25 * noise(grid, 13, 308)), np.where(wild, np.maximum(low, leaves), leaves)).astype(np.float32)
        row, column = tops(leaves, closed, grid.spacing, dice)
        x, y = column * grid.spacing - grid.half, grid.half - row * grid.spacing
        tall = leaves[row, column] * np.exp(dice.normal(0.10, 0.07, x, y, 22))  # the map smooths over the tips
        x, y = x + dice.uniform(-0.45, 0.45, x, y, 23) * grid.spacing, y + dice.uniform(-0.45, 0.45, x, y, 24) * grid.spacing
        wood = leaves > 3.5
    else:
        x, y = _guessed(height, grid, share, cover, green, built, closed, dice)
        tall, wood = np.zeros(len(x)), share[INDEX["forest"]] > 0.4
    inside = np.maximum(np.abs(x), np.abs(y)) < grid.half - 6
    x, y, tall = x[inside], y[inside], tall[inside]
    wooded = ndimage.gaussian_filter(wood.astype(np.float32), 12 / grid.spacing)
    grounds = _tended(features, grid)
    lawn = grounds & (wooded < 0.2) & known
    planted = grounds & (ndimage.gaussian_filter(wood.astype(np.float32), 45 / grid.spacing) < 0.5) & (slope < 0.25)  # no wild wood on a hill
    if len(alone := np.nonzero(at(lawn, x, y))[0]):  # small crowns may have several tops on the map
        pairs = alone[cKDTree(np.column_stack([x, y])[alone]).query_pairs(5.5, output_type="ndarray")]
        lower = np.where(tall[pairs[:, 0]] < tall[pairs[:, 1]], pairs[:, 0], pairs[:, 1])
        x, y, tall = (np.delete(v, lower) for v in (x, y, tall))
    warmth, alone = temperature(lat, at(height, x, y)), at(lawn, x, y)
    # A tree alone in a lawn has a trunk one can walk around, and the map of leaves shows such a small crown lower than it is.
    tall = np.where(alone, np.maximum(tall, 5.5 + 0.4 * tall), tall)
    town, forest = (at(built, x, y) > 0.2) | alone | at(planted, x, y), at(wooded, x, y) > 0.4  # somebody chose the kinds in a park, as in a town
    east, north = x + grid.origin[0], y + grid.origin[1]
    shares = np.where(town[:, None], _mix(TOWN[place], warmth), _mix(WOODS[place], warmth))
    usual = np.array([KINDS[n].height for n in NAMES])
    alike = np.where(np.array(NAMES) == "snag", KINDS["fir"].height, usual)  # dead firs are no smaller than living ones
    # Bamboo and conifer plantations grow in groves of their own.
    if len(x):
        for name, low, wide, number in (("bamboo", 0.35, 130, 301), ("cedar", 0.15, 260, 302), ("betel", 0.55, 90, 303)):
            k = NAMES.index(name)
            boost = np.where((at(noise(grid, wide, number), x, y) > low) & ~town, 5.0, 0.12)
            shares[:, k] *= np.where((shares[:, k] > 0) & (shares[:, k] < 0.5), boost, 1.0)
    if known:  # a tree of this height is most likely one of a kind that grows as high, whose leaves then have their true size
        guide = tall.copy()
        if town.sum() > 1:  # those that were planted together are of one kind, though not equally high
            spots = np.column_stack([x, y])[town]
            _, near = cKDTree(spots).query(spots, k=min(10, len(spots)))
            guide[town] = np.median(tall[town][near], 1)
        shares = shares * np.exp(-0.5 * (np.log(np.maximum(guide, 1)[:, None] / alike) / 0.30) ** 2) + shares * 1e-6
    else:  # alone in the open stand bushes as often as trees
        shares[~forest & ~town, NAMES.index("bush")] += 0.9
    shares[alone] *= np.clip((np.array([KINDS[n].clear for n in NAMES]) - 0.2) / 0.1, 0.05, 2.0)
    _told(features, shares, tall, x, y, dice)
    luck = np.where(dice.uniform(0, 1, x, y, 25) < np.where(town, 0.75, 0.45), _company(east, north, 46.0, 901), dice.uniform(0, 1, x, y, 26))
    kind = _choose(shares, luck)
    alive = warmth > (-1.5 if known else -3)  # what the map of leaves shows higher up is rock and huts
    x, y, tall, kind, warmth, forest = (v[alive] for v in (x, y, tall, kind, warmth, forest))
    if known and len(x):
        more = _closed(x, y, tall, kind, (wooded > 0.7) & wood & ~closed, leaves, grid, dice)
        x, y, tall, kind = (np.concatenate(pair) for pair in zip((x, y, tall, kind), more))
    if not known:
        kind = np.where(warmth < 1.5, NAMES.index("shrub"), kind)
        # Trees get shorter towards the tree line, and old woods in mild rain are tall.
        tall = usual[kind] * np.clip(0.55 + warmth / 16, 0.6, 1.15) * np.exp(dice.normal(0, 0.17, x, y, 27)) * np.where(forest, 1.1, 0.9)
    turn = dice.uniform(0, 2 * np.pi, x, y, 28)

    single = _mapped(features, place, dice)
    asked = [(t["x"], t["y"], NAMES.index(t["species"]), t["height"], 0.0, t.get("turn", np.nan)) for t in chosen if not t.get("court")]
    if single and (grown := [t[:2] for t in asked if t[2] != NAMES.index("hedge")]):  # a landmark knows better than the map what stands there
        away = cKDTree(grown).query([t[:2] for t in single])[0]
        single = [t for t, d in zip(single, away) if d > 3.5 or t[2] == NAMES.index("hedge")]
    single += asked
    if single:
        extra = np.column_stack([np.array(single, float), np.arange(len(single)) >= len(single) - len(asked)])
        extra = extra[(np.maximum(np.abs(extra[:, 0]), np.abs(extra[:, 1])) < grid.half - 6) & ~_within(homes, extra[:, 0], extra[:, 1])]
        which, high = extra[:, 2].astype(int), extra[:, 3].copy()
        if known:
            grown = at(ndimage.maximum_filter(leaves, 3), extra[:, 0], extra[:, 1])
            high = np.where((high < 0.5) & (grown > LOWEST), grown * 1.1, high)
        unknown = which < 0
        if unknown.any():
            guess = _mix(TOWN[place], temperature(lat, at(height, extra[:, 0], extra[:, 1])))
            guess[:, [NAMES.index("shrub"), NAMES.index("bush")]] = 0
            if known:
                guess = guess * np.exp(-0.5 * (np.log(np.where(high > 0.5, high, 9.0)[:, None] / usual) / 0.45) ** 2) + guess * 1e-6
            which = np.where(unknown, _choose(guess, extra[:, 4]), which)
        high = np.where(high > 0.5, high, usual[which] * dice.uniform(0.70, 1.0, extra[:, 0], extra[:, 1], 29))
        # Before the main doors of a campus stand clipped plants and palms at most, whoever asked for a tree there.
        doors = _within([shapely.Polygon(item["points"]) for item in features if item["type"] == "sight"], extra[:, 0], extra[:, 1])
        fits = ~doors | np.isin(which, [NAMES.index(n) for n in ("juniper", "clipped", "hedge", "shrub", "royal_palm")])
        extra, which, high = extra[fits], which[fits], high[fits]
        if len(x) and len(extra):  # a known tree takes the place of guessed ones
            near, _ = cKDTree(extra[:, :2]).query(np.stack([x, y], 1), distance_upper_bound=6.5)
            free = ~np.isfinite(near)
            x, y, kind, tall, turn = (v[free] for v in (x, y, kind, tall, turn))
        placed = extra[:, 6] > 0  # a landmark has chosen their place
        ways = np.where(np.isfinite(extra[:, 5]), extra[:, 5], dice.uniform(0, 2 * np.pi, extra[:, 0], extra[:, 1], 30))
        x, y, kind, tall, turn = (np.concatenate(pair) for pair in ((x, extra[:, 0]), (y, extra[:, 1]), (kind, which), (tall, high), (turn, ways)))
    # A crown has no room inside a house: next to one the tree is smaller, and right at the wall it is a bush.
    room, width = at(walls, x, y), np.array([KINDS[n].width for n in NAMES])
    if single:  # steps and low walls beside a tree that a landmark asked for are no house
        room[len(x) - len(placed):][placed] = np.inf
    limit = 2 * (room + 0.7) / width[kind]
    small = (limit < np.minimum(0.4 * tall, 3.5)) & (kind != NAMES.index("hedge"))
    kind, tall = np.where(small, NAMES.index("shrub"), kind), np.where(small, dice.uniform(0.9, 1.6, x, y, 31), np.minimum(tall, limit))
    stays = ~small | (room > 0.8)
    x, y, kind, tall, turn = (v[stays] for v in (x, y, kind, tall, turn))

    if abs(lat) < 66:
        bx, by, hedge = _undergrowth(grid, wood, built, walls, closed, grounds & (slope < 0.2), dice)
        warm = temperature(lat, at(height, bx, by))
        inside = (np.maximum(np.abs(bx), np.abs(by)) < grid.half - 6) & (warm > 1)
        bx, by, hedge = bx[inside], by[inside], hedge[inside]
        under = UNDER.get(place, {"bush": 0.65, "shrub": 0.35})
        plants = _choose(np.tile([[under.get(name, 0.0) for name in NAMES]], (len(bx), 1)), np.where(hedge, 0.0, dice.uniform(0, 1, bx, by, 32)))
        tender = np.isin(plants, [NAMES.index("bamboo"), NAMES.index("tree_fern")]) & (warm[inside] < 14)
        plants = np.where(hedge, NAMES.index("shrub"), np.where(tender, NAMES.index("bush"), plants))
        if place == "taiwan":  # high up juniper and small rhododendrons
            plants = np.where(~hedge & (dice.uniform(0, 1, bx, by, 33) < ramp(warm[inside], 7.8, 6.0)), np.where(dice.uniform(0, 1, bx, by, 34) < 0.7, NAMES.index("creeper"), NAMES.index("shrub")), plants)
        size = usual[plants] * np.exp(dice.normal(-0.08, 0.26, bx, by, 35))
        size = np.where(plants == NAMES.index("bamboo"), size * 0.6, np.where(hedge, 1.1, size))
        if single and len(bx):  # gardens stay open under their trees
            free = cKDTree(extra[:, :2]).query(np.stack([bx, by], 1))[0] > 3.0
            bx, by, plants, size = bx[free], by[free], plants[free], size[free]
        if place == "taiwan" and known:
            mx, my = _scrub(grid, cover, reflect, green, leaves, temperature(lat, height), closed, dice)
            bx, by, plants = np.concatenate([bx, mx]), np.concatenate([by, my]), np.concatenate([plants, np.full(len(mx), NAMES.index("creeper"))])
            size = np.concatenate([size, usual[NAMES.index("creeper")] * np.exp(dice.normal(-0.25, 0.3, mx, my, 36))])
        x, y, kind, tall, turn = (np.concatenate(pair) for pair in ((x, bx), (y, by), (kind, plants), (tall, size), (turn, dice.uniform(0, 2 * np.pi, bx, by, 37))))
    # Trunks step off the footpaths, and whatever has leaves at the height of a face with most of them; clear_of() knows them to 2 m only.
    wide = np.array([KINDS[n].width for n in NAMES])[kind] * tall
    low = np.array([KINDS[n].clear for n in NAMES])[kind] * tall < 1.6
    before = np.column_stack([x, y])
    places, free = aside([*paths, *_trails(features, list(paths))], before, np.where(low, np.clip(wide / 2 - 0.15, 0.3, 1.8), 0.3 + 0.01 * tall))
    x, y = places.T
    beside = free & ~_on_road(features, x, y) & ~(at(blocked, x, y) & (places != before).any(1))
    if start:
        beside &= ~_in_picture(start, x, y, wide)
    x, y, kind, tall, turn = (v[beside] for v in (x, y, kind, tall, turn))
    if rooms and len(x):  # nobody has leaves in his room
        which, away = shapely.STRtree([shapely.Polygon(ring) for ring in rooms]).query_nearest(shapely.points(x, y), max_distance=12.0, return_distance=True, all_matches=False)
        limit = np.full(len(x), np.inf)
        limit[which[0]] = 2 * (away + 0.2) / width[kind[which[0]]]
        limit[kind == NAMES.index("hedge")] = np.inf
        stays = limit > 0.5 * tall
        x, y, kind, tall, turn = (v[stays] for v in (x, y, kind, np.minimum(tall, limit), turn))
    if (wrong := _within(homes, x, y)).any():  # better no scene than one with trees in its rooms
        raise ValueError(f"{wrong.sum()} trees stand inside houses, the first {NAMES[kind[wrong][0]]} at {x[wrong][0]:.0f}, {y[wrong][0]:.0f}")
    if court := [t for t in chosen if t.get("court")]:  # these grow through a floor in the open, which counts as a house above
        more = np.array([(t["x"], t["y"], NAMES.index(t["species"]), t["height"], dice.uniform(0, 2 * np.pi, t["x"], t["y"], 38)) for t in court], float).T
        x, y, kind, tall, turn = (np.concatenate(pair) for pair in zip((x, y, kind, tall, turn), (*more[:2], more[2].astype(int), *more[3:])))
    hue, light = _tones(x, y, x + grid.origin[0], y + grid.origin[1], at, reflect, kind, dice)
    if place != "iceland":  # high up the bushes are rhododendrons, junipers and dwarf pines
        high = np.isin(kind, [NAMES.index("bush"), NAMES.index("shrub")]) * ramp(temperature(lat, at(height, x, y)), 10, 6)
        hue, light = np.clip(hue - 0.14 * high, 0, 1), np.clip(light - 0.18 * high, 0, 1)
    # On a slope the neighbours below leave the light to a tree, so its crown reaches further down.
    crowd = _closed_in(x, y, np.array([KINDS[n].width for n in NAMES])[kind] * tall, grid.half) * (1 - np.clip(0.8 * at(slope, x, y), 0, 0.6))
    crowd[np.isin(kind, [NAMES.index(n) for n in ("column_cypress", "juniper", "clipped")])] *= 0.3  # these stay green down to the ground
    crowd[len(x) - len(court):] = 0.8  # between walls a tree has leaves only where it reaches the light
    tall = np.clip(tall, 0.4, TALLEST)
    return {"x": x, "y": y, "z": sample(height, grid, x, y), "kind": kind, "height": tall, "turn": turn, "hue": hue, "light": light, "crowd": crowd}


def tiles(trees: dict[str, np.ndarray], half: float) -> list[dict]:
    """Records for the game by squares of 1024 m, sorted by cells of 256 m and then of 64 m, with the start of every small cell."""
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
            data["look"] = trees["kind"][here][order] * 2 + np.floor((trees["x"] + trees["y"])[here][order] * 37).astype(int) % 2  # one of two shapes, whichever square asks
            data["size"] = np.rint(np.sqrt(trees["height"][here][order] / TALLEST) * 255)
            data["yaw"] = np.rint(trees["turn"][here][order] / (2 * np.pi) * 256).astype(int) % 256
            for name in ("hue", "light", "crowd"):
                data[name] = np.rint(trees[name][here][order] * 255)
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
