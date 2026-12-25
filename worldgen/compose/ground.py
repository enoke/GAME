"""Decide which ground texture lies where, and what colour it has."""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor

import numpy as np
import shapely
from PIL import Image, ImageChops, ImageDraw
from scipy import ndimage
from shapely.geometry import Polygon

from ..colour import encode, luminance
from ..geo import Grid
from ..materials import INDEX, MATERIALS, NEUTRAL
from ..plants.growth import NAMES
from ..sources import houses_taiwan, landcover as lc
from .terrain import noise, slope_degrees

COUNT = len(MATERIALS)
RATIO_LIMIT = (0.55, 1.6)
HUE_LIMIT = (0.8, 1.25)
NARROW = ("asphalt", "paving", "path", "sett")  # too narrow for the satellite, which sees the grass beside them
PHOTO_GROUPS = {"grass": ("grass", "plant"), "lawn": ("grass",), "paddy": ("grass", "plant"), "moss": ("grass", "grass", "grass", "plant", "mountain"), "rock": ("stone", "rock"), "scree": ("stone", "rock"), "gravel": ("earth", "rock"),
                "sand": ("sand",), "path": ("earth",), "soil": ("earth",)}
KIN = (("grass", "moss", "forest", "lawn", "paddy"), ("rock", "scree", "gravel", "path", "soil"))  # what is dark in one place makes its kin dark there too
NOON = np.array([1.04, 1.0, 0.89])  # what the sun of the game makes of grey stone, which a camera shows as grey
YARD = [0.118, 0.114, 0.106]  # old concrete, grey from dust and rain
SETTS = {"sett", "cobblestone", "unhewn_cobblestone"}
PAVED = {"asphalt", "paved", "concrete", "chipseal"}
OWN = "worldgen:floor"  # floors that a landmark lays itself, see kit.py of the campus of 清華
AIRY = ("pine", "stone_pine", "royal_palm", "betel")  # bare trunks and high crowns: the sun reaches the grass below them
LOOSE = {"gravel", "fine_gravel", "compacted", "pebblestone", "ground", "dirt", "earth", "unpaved", "grass"}
ROAD_WIDTH = {"motorway": 14, "trunk": 9, "primary": 8, "secondary": 7, "tertiary": 6, "motorway_link": 6, "trunk_link": 6, "primary_link": 6, "secondary_link": 5, "tertiary_link": 5, "living_street": 4, "unclassified": 5, "residential": 5, "service": 4, "track": 3}
AREAS = {("natural", "sand"): "sand", ("natural", "beach"): "sand", ("natural", "bare_rock"): "rock", ("natural", "rock"): "rock",
         ("natural", "scree"): "scree", ("natural", "shingle"): "gravel", ("natural", "glacier"): "snow", ("natural", "wood"): "forest",
         ("landuse", "forest"): "forest", ("landuse", "meadow"): "grass", ("landuse", "grass"): "lawn", ("landuse", "cemetery"): "lawn", ("landuse", "recreation_ground"): "lawn", ("landuse", "village_green"): "lawn", ("natural", "grassland"): "grass",
         ("natural", "heath"): "moss", ("amenity", "parking"): "parking", ("natural", "mud"): "soil", ("landuse", "farmland"): "field", ("leisure", "park"): "lawn", ("leisure", "garden"): "lawn", ("leisure", "pitch"): "lawn", ("leisure", "track"): "lawn", ("leisure", "golf_course"): "lawn",
         **{("amenity", kind): "campus" for kind in ("university", "college", "school", "kindergarten", "hospital")}}


def road_width(item: dict) -> float:
    """Metres from kerb to kerb: as mapped, else from the number of lanes, else as usual for its kind."""
    tags = item["tags"]
    for key, each, extra in (("width", 1.0, 0.0), ("lanes", 3.3, 1.6)):
        try:
            value = float(str(tags.get(key, "")).split()[0]) * each + extra
        except (ValueError, IndexError):
            continue
        if 1.0 <= value <= 40:
            return max(value, 5.0 if key == "lanes" else 1.0)
    return ROAD_WIDTH.get(item["type"], 2)


def ramp(value, low: float, high: float):
    t = np.clip((value - low) / (high - low), 0, 1)
    return t * t * (3 - 2 * t)


def smooth(fields: list[np.ndarray], sigma: float) -> list[np.ndarray]:
    """Blur several fields at once."""
    with ThreadPoolExecutor(6) as pool:
        return list(pool.map(lambda f: ndimage.gaussian_filter(f, sigma, truncate=3), fields))


def vegetation_index(reflect: np.ndarray) -> np.ndarray:
    red, infrared = reflect[..., 0], reflect[..., 3]
    return (infrared - red) / np.maximum(infrared + red, 1e-3)


def open_green(reflect: np.ndarray, leaves: np.ndarray | None) -> np.ndarray:
    """Vegetation index of the ground itself, zero below trees and where nothing is known."""
    green = np.nan_to_num(vegetation_index(reflect))
    return green if leaves is None else np.where(np.nan_to_num(leaves) < 3, green, 0)


def fill(field: np.ndarray, fallback=0.0) -> np.ndarray:
    """Replace NaN with the nearest known value."""
    gaps = ~np.isfinite(field)
    if not gaps.any():
        return field
    if gaps.all():
        return np.full_like(field, fallback)
    row, col = ndimage.distance_transform_edt(gaps, return_distances=False, return_indices=True)
    return field[row, col]


def bareness(reflect: np.ndarray | None) -> np.ndarray | float:
    """1 where nothing grows, 0 under dense plants."""
    return 0.5 if reflect is None else 1 - ramp(fill(vegetation_index(reflect), 0.55), 0.3, 0.62)


def _soft_classes(cover: np.ndarray, grid: Grid) -> dict[int, np.ndarray]:
    """Share of each class per vertex. Borders are bent by noise, which hides the 10 m squares of the source."""
    if grid.spacing < 10:
        reach, line = 9.0 / grid.spacing, np.arange(grid.size)
        rows = np.clip(np.rint(line[:, None] + noise(grid, 28, 11) * reach), 0, grid.size - 1).astype(np.int32)
        cols = np.clip(np.rint(line[None, :] + noise(grid, 28, 12) * reach), 0, grid.size - 1).astype(np.int32)
        cover = cover[rows, cols]
    blur = 5.0 / grid.spacing
    present = [int(c) for c in np.unique(cover)]
    masks = [(cover == c).astype(np.float32) for c in present]
    return dict(zip(present, smooth(masks, blur) if blur > 0.3 else masks))


def _worn(field: Polygon, metre: float) -> list[Polygon]:
    """Where a field for ball games is played bare: a long spot around its middle and one before each goal."""
    ring = np.asarray(field.oriented_envelope.exterior.coords)[:4]
    sides = np.roll(ring, -1, 0) - ring
    k = int(np.argmax(np.hypot(*sides.T)[:2]))
    long, short, middle = sides[k], sides[k + 1], ring.mean(0)
    turn = np.linspace(0, 2 * np.pi, 24, endpoint=False)
    oval = lambda at, a, b: Polygon(at + np.outer(np.cos(turn), a) + np.outer(np.sin(turn), b))
    way = long / max(np.hypot(*long), 1e-6) * metre
    return [oval(middle, long * 0.27, short * 0.20), *(oval(middle + hand * (long / 2 - way * 6), way * 6, short / max(np.hypot(*short), 1e-6) * metre * 7) for hand in (1, -1))]


def _draw(features: list[dict], grid: Grid, laid: set = frozenset()) -> dict[str, np.ndarray]:
    """Masks from the map: areas by material, plus paths, roads and streams. laid: ids of the features that lie on the ground as sheets, see walks.py."""
    sheets: dict[str, Image.Image] = {}

    def pen(name: str) -> ImageDraw.ImageDraw:
        if name not in sheets:
            sheets[name] = Image.new("L", (grid.size, grid.size))
        return ImageDraw.Draw(sheets[name])

    cells = lambda ring: [(float(c), float(r)) for r, c in (grid.index(x, y) for x, y in ring)]
    for item in features:
        tags, shape = item["tags"], item["shape"]
        if id(item) in laid and not (item["type"] in ROAD_WIDTH and shape == "line"):
            continue
        points = cells(item["points"])
        if shape == "area" and OWN in tags and len(points) > 3:  # its edges are straight, so the paint stays well inside
            for part in shapely.get_parts(Polygon(points).buffer(-2.4 / grid.spacing)):
                if not part.is_empty:
                    pen("floor").polygon(list(part.exterior.coords), fill=255)
        elif shape == "area" and (item["kind"], item["type"]) in AREAS:
            name = AREAS[item["kind"], item["type"]]
            if item["type"] == "pitch" and {"soccer", "football", "rugby"} & set(tags.get("sport", "").split(";")) and tags.get("surface", "grass") == "grass":
                for spot in _worn(Polygon(points), 1 / grid.spacing):
                    pen("worn").polygon(list(spot.exterior.coords), fill=255)
            if name == "parking" and tags.get("surface"):
                name = "road" if tags["surface"] in PAVED else "gravel" if tags["surface"] in LOOSE else "paving"
            area = Image.new("L", (grid.size, grid.size)) if item.get("holes") else None
            (ImageDraw.Draw(area) if area else pen(name)).polygon(points, fill=255)
            if area:
                for hole in item["holes"]:
                    ImageDraw.Draw(area).polygon(cells(hole), fill=0)
                pen(name)
                sheets[name] = ImageChops.lighter(sheets[name], area)
        elif item["kind"] == "building" and shape == "area" and len(points) > 3:
            pen("house").polygon(points, fill=255)
        elif item["kind"] == "highway" and shape == "area" and item["type"] in ("pedestrian", "footway", "service", "platform"):
            pen("sett" if tags.get("surface") in SETTS else "paving" if item["type"] != "service" else "road").polygon(points, fill=255)
        elif item["kind"] == "highway" and shape != "point" and not tags.get("tunnel") and tags.get("bridge", "no") == "no" and not str(tags.get("layer", "0")).startswith("-"):
            width = road_width(item) if item["type"] in ROAD_WIDTH else 2
            surface = tags.get("surface", "")
            hard = surface in PAVED or (not surface and width > 4)
            name = "sett" if surface in SETTS else "paving" if surface == "paving_stones" else "road" if hard and width > 3 else "gravel_road" if width > 3 else "trail" if item["type"] == "path" and "width" not in tags else "path"
            if id(item) in laid:  # the road lies on top with straight edges, so the paint stays well inside
                name, width = "lane", width - 2.5
            pen(name).line(points, fill=255, width=max(1, round(width / grid.spacing)), joint="curve")
        elif item["kind"] == "natural" and item["type"] in ("tree", "tree_row"):
            for col, row in points if shape == "point" else []:
                pen("verge").point((round(col), round(row)), fill=255)
            if shape == "line":
                pen("verge").line(points, fill=255, width=2)
        elif item["kind"] == "waterway" and shape == "line" and item["type"] in ("river", "stream"):
            try:
                width = float(tags["width"])
            except (KeyError, ValueError):
                width = 12 if item["type"] == "river" else 3
            pen("stream").line(points, fill=255, width=max(1, round(width * 1.6 / grid.spacing)), joint="curve")
    soft = {name: ndimage.gaussian_filter(np.asarray(sheet, np.float32) / 255, 0.7) for name, sheet in sheets.items()}
    # Lines one cell wide lose half their strength in the blur and would look broken. What feet alone have trodden is only a metre wide.
    return {name: np.minimum(mask * 1.3, 1) if name == "trail" else np.minimum(mask * 2.0, 1) if name in ("verge", "path", "road", "lane", "gravel_road", "stream", "paving", "sett") else mask for name, mask in soft.items()}


def clear_haze(reflect: np.ndarray, cover: np.ndarray, usual: dict[int, float] | None = None) -> np.ndarray:
    """Remove cloud and snow remnants: far brighter than the same cover elsewhere, and not coloured like soil.

    usual holds the brightness of every cover class in a larger region; without it this picture is its own measure.
    """
    light = luminance(reflect[..., :3])
    pale = reflect[..., 2] > reflect[..., 0] * 0.72
    veil = np.zeros(light.shape, bool)
    for code in np.unique(cover):
        if code in (lc.SNOW, lc.WATER, lc.BUILT):
            continue
        area = (cover == code) & np.isfinite(light)
        if usual is not None or area.sum() > 200:
            level = np.median(light[area]) if usual is None else usual.get(int(code), 1.0)
            veil |= area & pale & (light > 1.45 * level)
    # Lone bright cells are roofs or rocks. A veil covers a wide area, and its rim is thinner than its core.
    veil = ndimage.uniform_filter(veil.astype(np.float32), 31) > 0.35
    if not veil.any():
        return reflect
    veil = ndimage.binary_dilation(veil, iterations=14)
    cleaned = reflect.copy()
    cleaned[veil] = np.nan
    return cleaned


def hide_buildings(reflect: np.ndarray, grid: Grid, features: list[dict]) -> np.ndarray:
    """Forget the colour of roofs, which would otherwise stain the ground around them."""
    sheet = Image.new("L", (grid.size, grid.size))
    pen = ImageDraw.Draw(sheet)
    for item in features:
        if item["kind"] == "building" and item["shape"] == "area":
            pen.polygon([(float(c), float(r)) for r, c in (grid.index(x, y) for x, y in item["points"])], fill=255)
    roofs = np.asarray(sheet) > 0
    if not roofs.any():
        return reflect
    cleaned = reflect.copy()
    # The satellite sees 10 m cells, so a roof reaches about that far beyond its walls.
    cleaned[ndimage.binary_dilation(roofs, iterations=max(1, round(12 / grid.spacing)))] = np.nan
    return cleaned


def rice_grows(lat: float, lon: float) -> bool:
    """Whether flat fields are paddies here."""
    return -11 < lat < 39 and (88 < lon < 146 or 73 < lon and lat < 27)


def weights(height: np.ndarray, grid: Grid, cover: np.ndarray, reflect: np.ndarray, features: list[dict], resolution: float = 2.0, town=None, rice: bool = False, laid: set = frozenset(), leaves: np.ndarray | None = None, lakes: np.ndarray | None = None, tree_line: float = np.inf) -> np.ndarray:
    """How much of each material lies at every vertex. Shape (materials, size, size), summing to one.

    resolution is the real detail of the height data in metres. town, 0 to 1, says how urban the place is;
    without it the share of built-up land in this square decides. rice: flat fields are paddies.
    laid: ids of the features that are not painted, because walks.py and roads.py lay them.
    leaves: height of the leaves above the ground, from sources/canopy.py. lakes: where still water stands.
    tree_line: metres above the sea, see planting.tree_line().
    """
    slope = slope_degrees(ndimage.gaussian_filter(height, 1.0) if grid.spacing < 10 else height, grid.spacing)
    green = fill(vegetation_index(reflect), 0.55)
    bright = fill(luminance(reflect[..., :3]), 0.12)
    warm = fill(reflect[..., 0] / np.maximum(reflect[..., 2], 1e-3), 1.2)
    share = _soft_classes(cover, grid)
    if leaves is not None and grid.spacing < 10:
        clearings(share, leaves, grid)
    if lakes is not None and lakes.any():
        banks(share, lakes, grid)
    zero = np.zeros_like(height, np.float32)
    part = lambda *codes: sum((share[c] for c in codes if c in share), zero)
    out = np.zeros((COUNT, *height.shape), np.float32)
    rough = noise(grid, max(14, grid.spacing * 4), 21) * 0.5 + noise(grid, max(55, grid.spacing * 9), 22) * 0.5
    # Water rounds stones, so pebbles lie on valley floors and plains. Higher up the stones are broken rock.
    reach = max(3, int(round(300 / grid.spacing)))
    floor = 1 - ramp(height - ndimage.gaussian_filter(ndimage.minimum_filter(height, reach), reach / 6), 15, 40)
    steep = ramp(slope + rough * 6, 14, 26)

    # Bare ground: bright and reddish is sand, steep or high is scree, the rest is gravel or soil.
    bare = part(lc.BARE)
    sand = ramp(bright, 0.17, 0.26) * ramp(warm, 1.35, 1.8) * (1 - ramp(slope, 33, 38))
    scree = steep * (1 - sand)
    soil = (1 - sand - scree) * ramp(warm, 1.5, 2.1) * 0.7
    out[INDEX["sand"]] += bare * sand
    out[INDEX["scree"]] += bare * (scree + (1 - sand - scree - soil) * (1 - floor))
    out[INDEX["soil"]] += bare * soil
    out[INDEX["gravel"]] += bare * (1 - sand - scree - soil) * floor

    level_ground = 1 - ramp(slope, 2.0, 5.0)
    if rice and lc.CROP in share:
        fields = share[lc.CROP] * level_ground
        out[INDEX["paddy"]] += fields
        share[lc.CROP] = share[lc.CROP] - fields
    # Plants: dense green is grass, a weaker green is moss and heath, hardly any is soil, or stones on slopes.
    lush = ramp(green + rough * 0.08, 0.42, 0.62)
    thin = 1 - ramp(green + rough * 0.06, 0.16, 0.34)
    for codes, grass_bias in (((lc.GRASS, lc.CROP, lc.WETLAND), 0.25), ((lc.SHRUB,), 0.0), ((lc.MOSS,), -0.6)):
        area = part(*codes)
        grass = np.clip(lush + grass_bias, 0, 1) * (1 - thin)
        out[INDEX["grass"]] += area * grass
        out[INDEX["moss"]] += area * (1 - thin) * (1 - grass)
        out[INDEX["soil"]] += area * thin * 0.5 * (1 - steep)
        out[INDEX["gravel"]] += area * thin * 0.5 * (1 - steep) * floor
        out[INDEX["scree"]] += area * thin * (1 - (1 - steep) * (0.5 + 0.5 * floor))
    trees = part(lc.TREE, lc.MANGROVE)
    # Weak green under "trees" means scrub with stones between it, as above the tree line.
    scrub = trees * (1 - ramp(green + rough * 0.05, 0.42, 0.58))
    trees = trees - scrub
    # What the satellite takes for woods up there is juniper between broken stones.
    bald = ramp(height, tree_line - 120, tree_line + 120) if tree_line < height.max() + 120 else zero
    high = trees * bald
    trees = trees - high
    out[INDEX["scree"]] += high * 0.75
    out[INDEX["moss"]] += high * 0.25
    out[INDEX["forest"]] += trees * 0.93
    out[INDEX["moss"]] += trees * 0.07 + scrub * 0.55
    out[INDEX["scree"]] += scrub * 0.45
    built = part(lc.BUILT)
    if town is None:
        town = ramp(float(built.mean()), 0.06, 0.2)
    if grid.spacing < 10:  # the middle of a village is a town as well
        town = np.maximum(town, ramp(ndimage.gaussian_filter(built[::8, ::8], 90 / grid.spacing / 8), 0.28, 0.5).repeat(8, 0).repeat(8, 1)[:built.shape[0], :built.shape[1]])
    # Yards in a town are paved, on a farm they are gravel.
    out[INDEX["paving"]] += built * (1 - lush) * town
    out[INDEX["gravel"]] += built * (1 - lush) * (1 - town)
    out[INDEX["lawn"]] += built * lush * town
    out[INDEX["grass"]] += built * lush * (1 - town)
    out[INDEX["gravel"]] += part(lc.WATER)
    out[INDEX["snow"]] += part(lc.SNOW)

    marks = _draw(features, grid, laid) if grid.spacing < 10 else {}
    if "campus" in marks:  # between the houses of schools lie lawns, and nobody paves the ground under trees
        crowns = 0 if leaves is None else ndimage.gaussian_filter((np.nan_to_num(leaves) > 4).astype(np.float32), 1.0)
        even = 1 - ramp(slope, 14, 22)
        # Beside a house the satellite sees less green, which elsewhere means heath and stones.
        for name, tended in (("paving", np.maximum(ramp(green + rough * 0.08, 0.20, 0.38), 0.85 * crowns)), ("grass", even), *((name, even * (1 - trees)) for name in ("moss", "scree", "gravel"))):
            yard = out[INDEX[name]] * marks["campus"] * tended
            out[INDEX[name]] -= yard
            out[INDEX["lawn"]] += yard
        # What the satellite saw as grey is a yard if it is wide. A strip at a wall is lawn, and worn: the lanes and paths there have been laid.
        grey = (out[INDEX["paving"]] > 0.4) & (marks.get("house", zero) < 0.1)
        yards = ndimage.gaussian_filter(ndimage.binary_opening(grey, iterations=max(1, round(5 / grid.spacing))).astype(np.float32), 0.6)
        strips = out[INDEX["paving"]] * marks["campus"] * (1 - yards)
        out[INDEX["paving"]] -= strips
        out[INDEX["lawn"]] += strips * 0.75
        out[INDEX["soil"]] += strips * 0.25
    if "field" in marks:
        marks["paddy" if rice else "grass"] = np.maximum(marks["field"] * (level_ground if rice else 1), marks.get("paddy" if rice else "grass", 0))
    if "forest" in marks:  # one outline on the map often takes in a whole mountain
        marks["forest"] = marks["forest"] * (1 - bald)
    # Where people live, lanes and parking places have a hard surface.
    lived = np.clip(built * town * 1.5, 0, 1)
    if grid.spacing < 10 and lc.BUILT in share:
        lived = np.maximum(lived, ramp(ndimage.gaussian_filter(built[::8, ::8], 60 / grid.spacing / 8), 0.05, 0.2).repeat(8, 0).repeat(8, 1)[:built.shape[0], :built.shape[1]])
    if "parking" in marks:
        for name, part_ in (("road", lived), ("gravel", 1 - lived)):
            marks[name] = np.maximum(marks["parking"] * part_, marks.get(name, 0))
    for name in ("grass", "lawn", "paddy", "moss", "soil", "sand", "gravel", "scree", "rock", "snow", "forest"):
        if name in marks:
            strength = marks[name] * (0.9 if name in ("sand", "snow", "rock", "scree", "gravel", "lawn", "paddy") else 0.6)
            out *= 1 - strength
            out[INDEX[name]] += strength

    if "worn" in marks:
        bare_ = np.clip(ndimage.gaussian_filter(marks["worn"], 5 / grid.spacing) * (0.45 + 0.55 * noise(grid, 9, 23)), 0, 0.6) * out[INDEX["lawn"]]
        out[INDEX["lawn"]] -= bare_
        out[INDEX["soil"]] += bare_

    # Rock shows where soil cannot hold. Roots hold it on steeper ground, and loose stones collect in hollows.
    # Coarse height data gives one slope for a whole hillside, so there the green counts for more.
    hold = 11 if resolution <= 5 else 19
    limit = 37 + 30 * part(lc.BUILT) + hold * ramp(green, 0.3, 0.62) + rough * 3
    if resolution > 5:  # a closed wood stands on soil, whatever the coarse height data says
        limit = limit + 16 * part(lc.TREE, lc.MANGROVE) * ramp(green, 0.62, 0.78)
    if grid.spacing < 10:
        limit = limit + 6 * np.clip((ndimage.gaussian_filter(height, 14 / grid.spacing) - height) / 2.0, -1, 1)
    cliff = ramp(slope, limit, limit + 13) if grid.spacing < 10 else ramp(slope, 28 + rough * 4, 45)
    cliff = cliff * (1 - 0.7 * part(lc.SNOW) * (1 - ramp(slope, 45, 60)))
    out *= 1 - cliff
    out[INDEX["rock"]] += cliff
    # Where the map gives no surface, lanes and paths in a town are paved, and brooks run between walls.
    street = np.clip(built * town * 1.5, 0, 1) * (1 - marks.get("campus", 0))
    if "lane" in marks:
        marks["road"] = np.maximum(marks.get("road", 0), marks["lane"] * street)
    if "road" in marks and np.any(street > 0):  # asphalt reaches up to the houses
        marks["road"] = np.maximum(marks["road"], ndimage.grey_dilation(marks["road"], size=(5, 5)) * street)
    for name, target, paved in (("stream", "gravel", "paving"), ("paving", "paving", None), ("trail", "path", "paving"), ("path", "path", "paving"), ("gravel_road", "path", "asphalt"), ("sett", "sett", None), ("road", "asphalt", None), ("floor", "asphalt", None)):
        if name in marks:
            strength = marks[name] * 0.95
            hard = lived if name == "gravel_road" else street
            out *= 1 - strength
            out[INDEX[target]] += strength * (1 - hard if paved else 1)
            if paved:
                out[INDEX[paved]] += strength * hard
    if "verge" in marks:  # trees in a row stand in a strip of lawn or in open soil, not in the tar
        for name in ("asphalt", "paving", "path", "sett", "gravel"):
            freed = out[INDEX[name]] * marks["verge"]
            out[INDEX[name]] -= freed
            out[INDEX["lawn"]] += freed * 0.6
            out[INDEX["soil"]] += freed * 0.4
    out /= np.maximum(out.sum(0), 1e-6)
    return out


def clearings(share: dict[int, np.ndarray], leaves: np.ndarray, grid: Grid) -> None:
    """The land cover knows woods in squares of ten metres. Between the crowns of a wood lies a meadow, and below a single tree the floor of a wood. Changes the shares in place."""
    if not np.isfinite(leaves).any():
        return
    share.setdefault(lc.TREE, np.zeros(leaves.shape, np.float32))
    crowns = ndimage.gaussian_filter(np.where(np.isfinite(leaves), leaves > 2.5, True).astype(np.float32), 2.5 / grid.spacing)
    open_ = share[lc.TREE] * (1 - ramp(crowns, 0.10, 0.40))
    tall = ramp(ndimage.gaussian_filter((np.nan_to_num(leaves) > 4).astype(np.float32), 1.5 / grid.spacing), 0.3, 0.8) * 0.7
    share[lc.TREE] = share[lc.TREE] - open_
    for code in (lc.GRASS, lc.SHRUB, lc.CROP):
        if code in share:
            shaded = share[code] * tall
            share[code] = share[code] - shaded
            share[lc.TREE] = share[lc.TREE] + shaded
    share[lc.GRASS] = share.get(lc.GRASS, 0) + open_


def banks(share: dict[int, np.ndarray], lakes: np.ndarray, grid: Grid) -> None:
    """What grows around a lake reaches down to its water; only rivers and the sea have beaches of stones. Changes the shares in place."""
    if lc.WATER not in share:
        return
    reach = ndimage.distance_transform_edt(~lakes) * grid.spacing < 40
    water = share[lc.WATER] * reach
    share[lc.WATER] = share[lc.WATER] - water
    rest = [c for c in share if c not in (lc.WATER, lc.BARE)] or [lc.GRASS]
    soft = {c: ndimage.gaussian_filter(share[c], 8 / grid.spacing) + 1e-6 * (c == lc.GRASS) for c in rest if c in share} or {lc.GRASS: np.ones_like(water)}
    total = sum(soft.values()) + 1e-9
    for code, part in soft.items():
        share[code] = share.get(code, 0) + water * part / total


def bed(share: np.ndarray, wet: np.ndarray, key: str = "gravel") -> None:
    """Stones or mud under water that is too narrow for the satellite, where grass and ferns would grow otherwise. Changes the shares in place."""
    if wet.any():
        under = np.minimum(ndimage.gaussian_filter(wet.astype(np.float32), 0.8) * 1.2, 1).astype(share.dtype)
        under[under < 0.02] = 0
        share *= 1 - under
        share[INDEX[key]] += under


def under_crowns(share: np.ndarray, trees: dict[str, np.ndarray], grid: Grid, features: list[dict] = (), height: np.ndarray | None = None) -> None:
    """Under trees on a lawn the grass is thin. There lie trodden soil and fallen leaves. Under the pines and palms of a park it is mown up to the trunks,
    and between the houses of a school and along the paths of a park it grows under every tree, if height says that the ground is level enough. Changes the shares in place."""
    lawn = share[INDEX["lawn"]]
    row, col = grid.index(trees["x"], trees["y"])
    airy, tall = np.isin(trees["kind"], [NAMES.index(n) for n in AIRY]), trees["height"] > 3.5

    def crowns(chosen: np.ndarray, reach: np.ndarray) -> np.ndarray:
        sheet = Image.new("L", (grid.size, grid.size))
        pen = ImageDraw.Draw(sheet)
        for r, c, wide in zip(row[chosen].tolist(), col[chosen].tolist(), (reach[chosen] / grid.spacing).tolist()):
            pen.ellipse((c - wide, r - wide, c + wide, r + wide), fill=255)
        return np.asarray(sheet, np.float32) / 255

    marks = _draw([f for f in features if f["shape"] == "area" and AREAS.get((f["kind"], f["type"])) in ("campus", "lawn")], grid)
    if marks and (airy & tall).any():
        bright = crowns(airy & tall, trees["height"] * 0.45) * (1 - crowns(~airy & tall, trees["height"] * 0.35)) * np.maximum(marks.get("campus", 0), marks.get("lawn", 0))
        groves = ndimage.binary_opening(bright > 0.5, iterations=max(1, round(6 / grid.spacing)))  # a single pine in a wood gets no lawn
        bright = ndimage.gaussian_filter(bright * groves, 1.0) * 0.95
        for name in ("forest", "soil", "moss", "grass"):
            mown = share[INDEX[name]] * bright
            share[INDEX[name]] -= mown
            lawn += mown
    tended = np.zeros_like(lawn)
    if height is not None and marks:
        used = _draw([f for f in features if f["kind"] in ("highway", "building") and f["shape"] != "point"], grid)
        away = ndimage.distance_transform_edt(np.max([used[k] for k in used if k != "lane"], 0) < 0.3) * grid.spacing if used else np.full(lawn.shape, np.inf)
        slope = slope_degrees(ndimage.gaussian_filter(height, 1.0), grid.spacing)
        tended = np.maximum(marks.get("campus", 0), marks.get("lawn", 0)) * (1 - ramp(away + 9 * noise(grid, 14, 33), 16, 36)) * (1 - ramp(slope, 14, 22))
        for name in ("forest", "moss", "grass"):
            mown = share[INDEX[name]] * tended * 0.95
            share[INDEX[name]] -= mown
            lawn += mown
    on = tall & (lawn[np.clip(np.rint(row).astype(int), 0, grid.size - 1), np.clip(np.rint(col).astype(int), 0, grid.size - 1)] > 0.1)
    if not on.any():
        return
    worn = ndimage.gaussian_filter(crowns(on, np.where(airy, 0.8, np.clip(trees["height"] * 0.30, 1.5, 5.0))), 0.9) * lawn * np.clip(0.75 - 0.30 * tended + 0.45 * noise(grid, 18, 31), 0, 1)
    leaves = np.clip(0.45 - 0.33 * tended + (0.8 - 0.5 * tended) * noise(grid, 9, 32), 0, 1)  # gardeners sweep: bare earth with single leaves on it
    lawn -= worn
    share[INDEX["forest"]] += worn * leaves
    share[INDEX["soil"]] += worn * (1 - leaves)


def doubtful_woods(cover: np.ndarray, height: np.ndarray, grid: Grid) -> np.ndarray:
    """Land cover without the "woods" that are only the dark side of a ravine: small, steep, and with no other trees around."""
    trees = cover == lc.TREE
    if not trees.any():
        return cover
    around = ndimage.gaussian_filter(trees[::8, ::8].astype(np.float32), 500 / grid.spacing / 8)
    if around.max() < 1e-6:
        return cover
    patch, count = ndimage.label(ndimage.binary_closing(trees, iterations=3) | trees)
    number = np.arange(1, count + 1)
    size = ndimage.sum_labels(trees, patch, number) * grid.spacing**2
    slope = ndimage.mean(slope_degrees(ndimage.gaussian_filter(height, 2.0), grid.spacing), patch, number)
    where = np.array(ndimage.center_of_mass(patch > 0, patch, number)).reshape(-1, 2) / 8
    near = ndimage.map_coordinates(around, where.T, order=1, mode="nearest")
    wrong = (size < 40000) & (slope > 24) & (near < 0.10)
    return np.where(np.concatenate([[False], wrong])[patch] & trees, lc.GRASS, cover).astype(cover.dtype)


def control_map(share: np.ndarray) -> np.ndarray:
    """Pack the two strongest materials per vertex into the bit layout of Terrain3D."""
    order = np.argpartition(share, COUNT - 2, axis=0)[-2:]
    values = np.take_along_axis(share, order, axis=0)
    swap = values[0] > values[1]
    first, second = np.where(swap, order[0], order[1]), np.where(swap, order[1], order[0])
    high, low = values.max(0), values.min(0)
    blend = np.round(255 * low / np.maximum(high + low, 1e-6)).astype(np.uint32)
    return (first.astype(np.uint32) << 27) | (second.astype(np.uint32) << 22) | (blend << 14)


def shares(control: np.ndarray) -> np.ndarray:
    """The way back from control_map(): how much of each material lies at every vertex."""
    share = np.zeros((COUNT, *control.shape), np.float32)
    low = (control >> 14 & 255).astype(np.float32) / 255
    np.put_along_axis(share, (control >> 22 & 31).astype(np.int64)[None], low[None], 0)
    np.put_along_axis(share, (control >> 27).astype(np.int64)[None], 1 - low[None], 0)
    return share


def _kin_light(key: str, medians: dict) -> float:
    """How much darker or lighter than usual the related materials are here. Stands in for a material the satellite cannot see."""
    kin = [m for group in KIN if key in group for m in MATERIALS if m.key in group and m.key in medians]
    if not kin:
        return 1.0
    return float(np.clip(np.exp(np.mean([np.log(max(luminance(medians[m.key]), 1e-3) / luminance(np.array(m.albedo))) for m in kin])), 0.4, 1.5))


def palette(share: np.ndarray, reflect: np.ndarray, photos: dict) -> list[dict]:
    """Colour of every material: brightness from the satellite, hue from the satellite and the photographs."""
    colour = reflect[..., :3]
    known = np.isfinite(colour).all(2)
    result = []
    # Under a closed cover of plants the satellite does not see the stone or the soil.
    bare = vegetation_index(reflect) < 0.4 if reflect.shape[-1] > 3 else known
    areas = [known & (share[index] > 0.6) & (bare if material.key in KIN[1] else True) for index, material in enumerate(MATERIALS)]
    medians = {m.key: np.median(colour[area], axis=0) for m, area in zip(MATERIALS, areas) if area.sum() >= 300 and (m.key not in NARROW or m.key == "paving" and area.sum() > 20000)}  # squares and yards of a whole town are wide enough
    for index, material in enumerate(MATERIALS):
        default = np.array(material.albedo, np.float32)
        pixels = int(areas[index].sum())
        seen = material.key in medians
        base = medians[material.key] if seen else default * _kin_light(material.key, medians)
        # Cliffs and woods look darker from space than they are, because of their own shadows.
        floor = 0.6 if material.key in ("rock", "forest") else 0.45 if material.key in ("scree", "gravel") else 0.2
        level = luminance(base)
        if seen and material.key == "rock":  # about half of every cliff lies in its own shade
            level = np.percentile(luminance(colour[areas[index]]), 75)
        light = float(np.clip(level, luminance(default) * floor, luminance(default) * 1.9))
        groups = [photos[g] for g in PHOTO_GROUPS.get(material.key, ()) if g in photos]
        hue, count = np.log(np.maximum(base / max(base[1], 1e-4), 1e-3)), 0
        if groups:
            count = sum(photos[g]["photos"] for g in set(PHOTO_GROUPS[material.key]) if g in photos)
            photo = np.log([[g["red_green"], 1.0, max(g["blue_green"], 0.35)] for g in groups])
            photo = np.average(photo, axis=0, weights=[g["photos"] for g in groups])
            # The satellite image averages the whole year. Photos show the green season.
            weight = (0.85 if material.key in KIN[0] and photo[0] < hue[0] else 0.6) * count / (count + 5)
            if "stone" in PHOTO_GROUPS[material.key] and "stone" in photos:  # the satellite mixes it with what grows and lies between
                weight, photo = count / (count + 1), photo - np.log(NOON)
            hue = hue * (1 - weight) + photo * weight
        elif seen and material.key in KIN[0]:
            # Without photos the yearly average may show autumn or dry colours. Lean towards summer.
            usual = np.log(default / default[1])
            hue = hue * 0.6 + usual * 0.4
        mixed = np.exp(hue)
        final = np.clip(mixed / luminance(mixed) * light, 0.004, 0.95)
        level = "高" if seen and count >= 10 else "中" if seen or count >= 10 else "低"
        result.append({"key": material.key, "label": material.label, "rgb": [round(float(v), 4) for v in final], "satellite_pixels": pixels,
                       "satellite_rgb": [round(float(v), 4) for v in base] if seen else None, "photos": count, "confidence": level,
                       "share": round(float(share[index].mean()), 4)})
    return result


def complete(table: list[dict]) -> list[dict]:
    """A table from before some materials were added, with their usual colours at its end."""
    return table + [{"key": m.key, "label": m.label, "rgb": list(m.albedo), "satellite_pixels": 0, "satellite_rgb": None, "photos": 0, "confidence": "低", "share": 0.0} for m in MATERIALS[len(table):]]


def under_trees(table: list[dict]) -> list[dict]:
    """The same materials for ground with trees standing on it. The satellite saw their crowns, not the litter below."""
    litter = MATERIALS[INDEX["forest"]].albedo
    return [{**m, "rgb": list(litter), "satellite_rgb": None} if m["key"] == "forest" else m for m in table]


def colours(share: np.ndarray, reflect: np.ndarray, table: list[dict]) -> np.ndarray:
    """Linear colour per vertex: the satellite's local variation around the chosen material colours."""
    chosen = np.array([m["rgb"] for m in table], np.float32)
    seen = np.array([m["satellite_rgb"] or m["rgb"] for m in table], np.float32)
    expected = np.tensordot(share, chosen, (0, 0))
    gain = np.tensordot(share, np.clip(chosen / np.maximum(seen, 1e-3), 0.5, 2.0), (0, 0))
    made = sum(share[i] for i, m in enumerate(table) if m["key"] in NARROW or m["satellite_rgb"] is None and m["satellite_pixels"] > 300)[..., None]
    local = reflect[..., :3] * gain * (1 - made) + expected * made
    # Green over rock comes from what grows on its ledges. The stone itself keeps its colour.
    stony = sum((share[i] for i, m in enumerate(table) if m["key"] in ("rock", "scree", "gravel", "paving")), np.zeros(share.shape[1:], np.float32))
    if reflect.shape[-1] > 3 and np.any(stony > 0.05):
        grown = (stony * 0.85 * ramp(fill(vegetation_index(reflect), 0.0), 0.35, 0.6))[..., None]
        light = (luminance(np.nan_to_num(local)) / np.maximum(luminance(expected), 1e-3))[..., None]
        local = local * (1 - grown) + expected * np.clip(light, 0.7, 1.3) * grown
    # Plants of one kind differ in brightness more than in hue. A yearly average mixes in the dry weeks of some fields.
    living = 0.55 * sum(share[i] for i, m in enumerate(table) if m["key"] in KIN[0])[..., None]
    light = (luminance(np.nan_to_num(local)) / np.maximum(luminance(expected), 1e-3))[..., None]
    local = local * (1 - living) + np.where(np.isfinite(local), expected * light, 0) * living
    known = np.isfinite(local)
    reach = ndimage.uniform_filter(known[..., 0].astype(np.float32), 15)[..., None]
    return np.where(known, expected + (np.nan_to_num(local) - expected) * ramp(reach, 0.5, 1.0), expected).astype(np.float32)


def dampness(height: np.ndarray, grid: Grid, wet: np.ndarray, level: np.ndarray, falls: list[dict] = ()) -> np.ndarray:
    """0 for dry ground, 1 where it is soaked: along water, where water gathers, and in the spray of a waterfall. level is that of the water where wet."""
    around = ndimage.gaussian_filter(height, 14 / grid.spacing)
    gathers = ramp((around - height) / 1.1, 0.25, 1.0) * (1 - ramp(slope_degrees(ndimage.gaussian_filter(height, 2.0), grid.spacing), 12, 25))
    damp = 0.45 * gathers
    if wet.any():
        away, (row, col) = ndimage.distance_transform_edt(~wet, return_indices=True)
        above = np.maximum(height - level[row, col], 0)
        damp = np.maximum(damp, np.exp(-((away * grid.spacing / 7.0) ** 2)) * np.exp(-((above / 0.8) ** 2)))
    x, y = grid.x(), grid.y()
    for fall in falls:
        drop = fall["top"] - fall["foot"]
        middle = np.array([fall["x"], fall["y"]]) + np.array(fall["ahead"]) * 0.3 * drop
        damp = np.maximum(damp, 0.9 * np.exp(-((np.hypot(x[None] - middle[0], y[:, None] - middle[1]) / (1.05 * drop + 6)) ** 2)))
    return damp.astype(np.float32)


def tint(local: np.ndarray, share: np.ndarray, table: list[dict], grid: Grid, damp: np.ndarray | float = 0.0) -> np.ndarray:
    """RGBA map that moves the tiled textures towards the local colour. Alpha is 128 on dry ground and 2 where it is
    soaked, for packed pictures forget the colour of what is wholly transparent."""
    chosen = np.array([m["rgb"] for m in table], np.float32)
    ratio = local / np.maximum(np.tensordot(share, chosen, (0, 0)), 1e-3)
    light = (luminance(local) / np.maximum(luminance(np.tensordot(share, chosen, (0, 0))), 1e-3))[..., None]
    ratio = light * np.clip(ratio / np.maximum(light, 1e-3), *HUE_LIMIT)
    ratio = np.stack(smooth([ratio[..., c] for c in range(3)], 6.0 / grid.spacing), 2)
    ratio = np.clip(ratio, *RATIO_LIMIT) / RATIO_LIMIT[1]
    return np.dstack([encode(ratio), np.broadcast_to(np.round(128 - 126 * np.clip(damp, 0, 1)), ratio.shape[:2]).astype(np.uint8)])


def albedo_factor(rgb: list[float]) -> list[float]:
    """What the neutral texture must be multiplied with, given the scale of the tint map."""
    return [round(v / NEUTRAL * RATIO_LIMIT[1], 4) for v in rgb]


def listing(table: list[dict], lat: float, lon: float) -> list[dict]:
    """The materials as scene.json tells them to the game."""
    result = [{**m, "factor": albedo_factor(m["rgb"]), "tile": MATERIALS[i].tile} for i, m in enumerate(table)]
    if houses_taiwan.covers(lat, lon):  # yards of concrete, not slabs of stone
        result[INDEX["paving"]] |= {"texture": "concrete", "rgb": YARD, "factor": albedo_factor(YARD)}
    return result


def backdrop(height: np.ndarray, grid: Grid, cover: np.ndarray, reflect: np.ndarray, table: list[dict]) -> np.ndarray:
    """sRGB image of the distant land in the same colours as the near ground. Lakes keep their own colour."""
    reflect = clear_haze(reflect, cover)
    share = weights(height, grid, cover, reflect, [])
    # Cells beside a lake or the sea are half water in the image, which would paint the shore blue.
    water = cover == lc.WATER
    beside = ndimage.binary_dilation(water, structure=np.ones((3, 3))) & ~water
    colour = colours(share, np.where(beside[..., None], np.nan, reflect), table)
    lake = np.where(np.isfinite(reflect[..., :3]), reflect[..., :3], np.array([0.012, 0.03, 0.04], np.float32))
    return encode(np.where(water[..., None], lake, colour))
