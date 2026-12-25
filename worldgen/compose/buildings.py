"""Ordinary buildings from map outlines. Height, roof and colour follow the map where it knows them."""

from __future__ import annotations

import re
import zlib

import numpy as np
from PIL import Image, ImageColor, ImageDraw
from scipy import ndimage
from scipy.spatial import cKDTree
from shapely import STRtree
from shapely.geometry import Polygon

from ..colour import to_linear
from ..geo import Grid
from ..mesh import Mesh
from . import cottages
from .terrain import sample

STOREY = 3.3
OPEN = ("roof", "carport")  # roofs on posts
LEVELS = {"house": 2, "detached": 2, "farm": 2, "cabin": 1, "hut": 1, "shed": 1, "garage": 1, "garages": 1, "barn": 2, "farm_auxiliary": 1, "greenhouse": 1, "roof": 1, "kiosk": 1,
          "apartments": 5, "residential": 3, "hotel": 5, "office": 6, "commercial": 4, "retail": 2, "industrial": 2, "warehouse": 2, "school": 3, "university": 4, "hospital": 5,
          "church": 4, "chapel": 2, "temple": 2, "shrine": 1, "train_station": 2, "stadium": 5}
PLASTER = ["#d8cbb2", "#cfb98f", "#c98f62", "#b8a894", "#dcd6c8", "#a89f92", "#c7a27c", "#e4ddcf"]
MODERN = ["#b9bab6", "#8f9496", "#c9c5ba", "#a39a8c", "#6f767a", "#d9d8d2", "#7d6a5c", "#9aa3a8"]
ROOF_FLAT, ROOF_TILE, ROOF_METAL = "#6d6b66", "#9a5237", "#5a5f61"
WALLS = {"brick": "brick", "stone": "stone_blocks", "sandstone": "stone_blocks", "limestone": "stone_blocks", "marble": "marble", "wood": "wood", "timber_framing": "plaster", "metal": "painted_metal"}
ROOFS = {"metal": "roof_metal", "copper": "roof_metal", "tile": "roof_tiles", "roof_tiles": "roof_tiles", "concrete": "concrete", "gold": "gold"}
TIMBER_FAITHS = {"buddhist", "shinto", "taoist", "confucian", "chinese_folk"}
SKIP = {"no", "demolished", "construction", "underground"}
BARNS = {"barn", "farm_auxiliary", "cowshed", "stable", "sty", "shed", "garage", "garages", "industrial", "warehouse", "hangar", "hut", "boathouse"}
CROWD = 1500  # so many buildings are a town: they get simple shapes


def number(text) -> float | None:
    match = re.match(r"\s*(-?\d+(?:[.,]\d+)?)\s*(m|ft|')?", str(text or ""))
    if not match:
        return None
    value = float(match[1].replace(",", "."))
    return value * 0.3048 if match[2] in ("ft", "'") else value


def linear(name: str, fallback: str) -> tuple:
    try:
        rgb = ImageColor.getrgb(name.replace("_", "").replace(" ", "")) if name else None
    except ValueError:
        rgb = None
    rgb = rgb or ImageColor.getrgb(fallback)
    # Tagged colours are often pure screen colours. No wall is that bright or that vivid.
    value = to_linear(np.array(rgb[:3]) / 255)
    vivid = 1 - value.min() / max(value.max(), 1e-3)
    value = value * 0.62 * (1 - 0.4 * vivid)
    grey = value.mean()
    return tuple(float(v) for v in np.clip(grey + (value - grey) * 0.8, 0.02, 0.75))


class Outline:
    def __init__(self, item: dict):
        self.item, self.tags = item, item["tags"]
        shape = Polygon(item["points"], item.get("holes", ()))
        self.shape = shape if shape.is_valid else shape.buffer(0)
        if self.shape.geom_type == "MultiPolygon":
            self.shape = max(self.shape.geoms, key=lambda g: g.area)
        self.kind = item["type"] if item["type"] != "yes" else self.tags.get("building", "yes")
        self.low = number(self.tags.get("min_height")) or (number(self.tags.get("building:min_level")) or 0) * STOREY
        self.roof = number(self.tags.get("roof:height"))
        levels = number(self.tags.get("building:levels"))
        self.high = number(self.tags.get("height")) or (levels * STOREY + (number(self.tags.get("roof:levels")) or 0) * 2.5 if levels else None)
        self.ruin = self.kind == "ruins" or self.tags.get("ruins", "no") != "no" or self.tags.get("historic") in ("ruins", "archaeological_site")
        # Halls of East Asia: timber, tiled roofs with wide eaves, no rows of windows. A temple in Rome is something else.
        self.sacred = not self.ruin and (self.kind in ("shrine", "pagoda") or self.kind == "temple" and self.tags.get("religion") in TIMBER_FAITHS)
        self.carries = 0.0  # the lowest part that rests on this building, such as a dome
        self.seed = zlib.crc32(repr(item.get("spot", item["points"][0])).encode())


def is_sunk(tags: dict) -> bool:
    """Whether the map says that a building lies under the ground."""
    return tags.get("location") == "underground" or str(tags.get("layer", "")).strip().startswith("-")


def outlines(features: list[dict], half: float, replaced=lambda f: False) -> list[Outline]:
    """Buildings inside the terrain. Where a building is mapped in parts, the parts replace the whole."""
    whole, parts = [], []
    for item in features:
        if item["kind"] not in ("building", "building:part") or item["shape"] != "area" or item["type"] in SKIP or is_sunk(item["tags"]) or replaced(item):
            continue
        outline = Outline(item)
        if outline.shape.is_empty or outline.shape.area < 6 or max(abs(v) for v in outline.shape.bounds) > half - 170:
            continue
        (parts if item["kind"] == "building:part" else whole).append(outline)
    if parts and whole:
        tree = STRtree([p.shape for p in parts])
        kept = []
        for house in whole:
            inside = [parts[i] for i in tree.query(house.shape) if house.shape.buffer(0.5).contains(parts[i].shape)]
            if sum(p.shape.area for p in inside) < 0.6 * house.shape.area:
                kept.append(house)
                house.carries = min((p.low for p in inside if p.low > 0.5), default=0.0)
            for part in inside:
                for key in ("building:colour", "roof:colour", "building:material", "building:levels"):
                    if key in house.tags:
                        part.tags.setdefault(key, house.tags[key])
                part.kind = house.kind
                part.high = part.high or house.high
        whole = kept
    return whole + parts


def guess_heights(found: list[Outline]) -> None:
    """Unknown heights follow the known neighbours, else the use and size of the building."""
    known = [o for o in found if o.high and o.item["kind"] == "building"]
    tree = STRtree([o.shape.centroid for o in known]) if len(known) >= 8 else None
    middles = np.array([o.shape.centroid.coords[0] for o in found]).reshape(-1, 2)
    crowd = [len(near) for near in cKDTree(middles).query_ball_point(middles, 200)] if found else []
    for o, neighbours in zip(found, crowd):
        if o.high and o.high > o.low:
            continue
        if o.ruin:
            o.high = o.low + 1.2 + 1.8 * (o.seed % 100) / 100
            continue
        # In the country a large building is a barn, in a town it is a block.
        country = neighbours < 40
        levels = LEVELS.get(o.kind) or (1 if o.shape.area < (200 if country else 35) else 2 if country or o.shape.area < 160 else 3)
        levels = min(levels, 2) if country and o.kind not in ("church", "apartments") else levels
        height = levels * STOREY
        if tree is not None and o.kind not in ("garage", "garages", "shed", "hut", "kiosk", *OPEN, "greenhouse") and o.shape.area > 40:
            near = [known[i].high for i in tree.query(o.shape.centroid.buffer(180)) if known[i].high < 60]
            if len(near) >= 3:
                height = float(np.median(near)) * (0.75 + 0.5 * (o.seed % 100) / 100)
        o.high = max(o.low + max(2.6, height), o.carries)


def rest_on_something(found: list[Outline]) -> None:
    """A part that starts high up needs something below it. Where the map leaves that out, the part reaches down.

    A bridge or a gate hangs on its neighbour, which stands beside it and is taller, so it may float.
    """
    raised = [o for o in found if o.low > 0.5]
    if not raised:
        return
    tree = STRtree([o.shape for o in found])
    for o in sorted(raised, key=lambda o: o.low):
        beside = (found[i] for i in tree.query(o.shape.buffer(0.5), predicate="intersects"))
        if any(b is not o and b.low < o.low < b.high - 0.3 for b in beside):
            continue
        core = o.shape.buffer(-0.3)
        core = o.shape if core.is_empty else core
        below = [found[i] for i in tree.query(core, predicate="intersects")]
        support = max((b.high for b in below if b is not o and b.low < o.low), default=0.0)
        if support < o.low - 0.3:
            o.low = support if support > 0.5 else 0.0


def _roof(mesh: Mesh, o: Outline, ring: np.ndarray, eaves: float, top: float, surface: str, colour) -> None:
    """A roof that rises from the eaves to a ridge along the long side, or to one point."""
    shape = o.tags.get("roof:shape", "")
    centre = np.array(o.shape.centroid.coords[0])
    if shape in ("dome", "onion", "round") and o.shape.area > 4:
        radius = float(np.sqrt(o.shape.area / np.pi))
        angle = np.linspace(0, np.pi / 2, 9)
        profile = [(radius * np.cos(a), (top - eaves) * np.sin(a)) for a in angle]
        if shape == "onion":
            profile = [(radius * r, (top - eaves) * z) for r, z in ((0.8, 0), (1.05, 0.15), (1.1, 0.3), (0.9, 0.48), (0.5, 0.66), (0.18, 0.82), (0.03, 1))]
        mesh.lathe((*centre, eaves), profile, surface, colour, segments=24)
        return
    box = np.array(o.shape.minimum_rotated_rectangle.exterior.coords)[:4]
    sides = np.roll(box, -1, 0) - box
    long = sides[int(np.argmax(np.hypot(*sides.T)))]
    length = float(np.hypot(*long))
    along = long / max(length, 1e-6)
    across = np.array([-along[1], along[0]])
    offset = ring - centre
    if shape in ("pyramidal", "hipped") or shape == "":
        half_width = np.abs(offset @ across).max()
        ridge = 0.0 if shape == "pyramidal" else max(0.0, length / 2 - half_width * (0.9 if shape == "hipped" else 0.0))
    else:
        ridge = length / 2
    q = np.roll(ring, -1, 0)
    for a, b in zip(ring, q):
        ta, tb = (float(np.clip((p - centre) @ along, -ridge, ridge)) for p in (a, b))
        ra, rb = (np.array([*(centre + along * t), top]) for t in (ta, tb))
        lower = [np.array([*a, eaves]), np.array([*b, eaves])]
        run = np.hypot(*(b - a))
        rise = float(np.linalg.norm((lower[0] + lower[1]) / 2 - (ra + rb) / 2))
        mesh.add([*lower, rb, ra], [[0, 1, 2], [0, 2, 3]], surface, colour, uv=[[0, 0], [run, 0], [run, rise], [0, rise]])


def _posts(mesh: Mesh, o: Outline, height: np.ndarray, grid: Grid, top: float) -> None:
    """What carries a roof without walls: steel posts at its corners and along its edges."""
    inner = o.shape.buffer(-0.5, join_style="mitre")
    for part in getattr(inner, "geoms", [inner]):
        ring = np.asarray(part.simplify(0.4).exterior.coords)[:, :2]
        for a, b in zip(ring[:-1], ring[1:]):
            for t in np.arange(count := max(1, round(float(np.hypot(*(b - a))) / 6.0))) / count:
                x, y = a + (b - a) * t
                low = float(sample(height, grid, x, y)) - 0.4
                mesh.lathe((x, y, low), [(0.09, 0.0), (0.09, top - low)], "painted_metal", (0.30, 0.31, 0.31), segments=8, smooth=True)


def _cottage(mesh: Mesh, o: Outline, floor: float, foot: float, country: str) -> bool:
    """Draw it as a house of the country, if it is one: with a gabled roof, not too large, and of angles that are square."""
    shape = o.tags.get("roof:shape")
    if o.item["kind"] != "building" or o.low > 0.5 or o.sacred or o.ruin or o.carries or o.high > 14 or shape not in (None, "gabled") or o.kind in (*OPEN, "greenhouse", "kiosk", "apartments", "stadium") or o.shape.interiors:
        return False
    use = "church" if o.kind in ("church", "chapel") else "barn" if o.kind in BARNS or o.kind == "yes" and o.shape.area > 330 and not {"name", "tourism", "amenity"} & o.tags.keys() else "home"
    known = lambda key, surfaces, fallback: (surfaces.get(o.tags.get(f"{key}:material", "")), linear(o.tags[f"{key}:colour"], fallback) if f"{key}:colour" in o.tags else None)
    exact = number(o.tags.get("height"))
    return cottages.build(mesh, o.shape.simplify(0.15), floor, foot, max(1, round(o.high / STOREY)), country, o.seed, use, exact, known("building", WALLS, "#d8cbb2"), known("roof", ROOFS, ROOF_TILE))


def build(found: list[Outline], height: np.ndarray, grid: Grid, place: tuple | None = None) -> Mesh:
    """place: latitude and longitude, for houses in the style of the country."""
    mesh = Mesh()
    guess_heights(found)
    rest_on_something(found)
    dense = len(found) > CROWD
    country = cottages.look_of(*place) if place and not dense else None
    for o in found:
        ring = np.array(o.shape.simplify(0.15).exterior.coords)[:-1, :2]
        if len(ring) < 3:
            continue
        if Polygon(ring).exterior.is_ccw is False:
            ring = ring[::-1]
        ground = sample(height, grid, ring[:, 0], ring[:, 1])
        floor = float(np.median(ground))
        foot = float(ground.min()) - 1.0 if o.low <= 0.5 else floor + o.low
        top = floor + o.high
        if o.ruin and not (o.tags.get("height") or o.tags.get("roof:shape")):
            inner = o.shape.buffer(-0.7)
            holes = [r.exterior.coords for r in getattr(inner, "geoms", [inner]) if not r.is_empty and r.area > 4]
            mesh.prism(o.shape.simplify(0.15).exterior.coords, foot, top, WALLS.get(o.tags.get("building:material", ""), "stone_blocks"), linear("", "#a08c72"), holes=holes)
            continue
        if country and _cottage(mesh, o, floor, foot, country):
            continue
        sacred = o.sacred
        old = sacred or o.kind in ("house", "detached", "farm", "church", "chapel", "cabin", "barn") or not dense
        tall = o.high - o.low > 22
        shades = MODERN if tall or (dense and o.seed % 3) else PLASTER
        colour = linear(o.tags.get("building:colour") or o.tags.get("building:facade:colour"), shades[o.seed % len(shades)])
        material = o.tags.get("building:material") or o.tags.get("building:facade:material", "")
        shape = o.tags.get("roof:shape")
        if sacred and shape is None:
            shape = o.tags["roof:shape"] = "hipped"
        if shape is None and o.item["kind"] == "building" and old and not tall and o.shape.area < 450 and o.shape.minimum_rotated_rectangle.area < o.shape.area * 1.25 and o.kind not in ("garage", "garages", *OPEN, "greenhouse", "kiosk"):
            shape = o.tags["roof:shape"] = "gabled"
        pitched = shape not in (None, "flat", "skillion") and len(ring) >= 3
        roof_colour = linear(o.tags.get("roof:colour"), ROOF_FLAT if sacred else ROOF_TILE if pitched and not dense else ROOF_METAL if pitched else ROOF_FLAT)
        roof_surface = ROOFS.get(o.tags.get("roof:material", ""), "roof_tiles" if pitched else "concrete")
        eaves = top
        if pitched:
            width = np.sqrt(o.shape.minimum_rotated_rectangle.area)
            rise = o.roof or min(width * 0.35, (top - foot) * 0.45, 6.0)
            eaves = top - rise if o.tags.get("height") or o.tags.get("building:part") else top
            top = eaves + rise
        if standing := o.kind in OPEN and o.low <= 0.5 and eaves - floor > 2.2:
            _posts(mesh, o, height, grid, eaves - 0.3)
            foot = eaves - 0.35
        windows = not sacred and not o.ruin and material not in ("wood", "metal") and o.kind not in ("garage", "garages", "shed", "roof", "greenhouse", "barn", "hut") and eaves - foot > 3 and o.shape.area > 25
        surface = "facade" if windows and material in ("", "plaster", "concrete", "glass", "cement_block", "brick") else WALLS.get(material, "glass" if o.kind == "greenhouse" else "wood" if sacred else "plaster")
        if surface == "facade" and shades is MODERN and (tall or o.seed % 2):
            surface = "office"
        # Whole storeys and whole window bays, so no window is cut by an edge.
        walls = {}
        if surface in ("facade", "office"):
            base = min(floor, eaves - 1) if o.low <= 0.5 else foot
            storeys = max(1, round((eaves - base) / STOREY))
            walls = {"bay": 2.8, "v_range": ((foot - base) * storeys * STOREY / (eaves - base), storeys * STOREY)}
        if eaves - foot > 0.2:
            mesh.prism(o.shape.simplify(0.15).exterior.coords, foot, eaves, surface, colour, top=roof_surface, top_colour=roof_colour,
                       holes=[h.coords for h in o.shape.interiors], bottom=o.low > 0.5 or standing, **walls)
        if sacred and pitched:
            wide = o.shape.buffer(min(2.4, 0.08 * float(np.sqrt(o.shape.area))), join_style="mitre")
            ring = np.array(wide.exterior.coords)[:-1, :2]
            ring = ring if wide.exterior.is_ccw else ring[::-1]
            mesh.prism(np.vstack([ring, ring[:1]]), eaves - 0.35, eaves, "wood", colour, top=roof_surface, top_colour=roof_colour, bottom=True)
        if pitched:
            _roof(mesh, o, ring, eaves + 0.01, top, roof_surface, roof_colour)
    return mesh


def mask(found: list[Outline], grid: Grid, margin: float = 3.0) -> np.ndarray:
    """Where nobody can stand because a building is there."""
    return cover([o.shape for o in found if o.low < 2.5], grid, margin)


def obstacles(mesh: Mesh, height: np.ndarray, grid: Grid, margin: float = 3.0) -> np.ndarray:
    """Where the solid parts of a model stand in the way of somebody on the ground."""
    parts = [part[0].reshape(-1, 3, 3) for key, group in mesh.groups.items() if key[2] for part in group]
    result = np.zeros((grid.size, grid.size), bool)
    if not parts:
        return result
    corner = np.concatenate(parts)
    middle = corner.mean(1)
    ground = sample(height, grid, middle[:, 0], middle[:, 1])
    corner = corner[(corner[..., 2].max(1) > ground + 0.4) & (corner[..., 2].min(1) < ground + 2.2)]
    sheet = Image.new("1", (grid.size, grid.size))
    pen = ImageDraw.Draw(sheet)
    rows, cols = grid.index(corner[..., 0], corner[..., 1])
    for r, c in zip(rows.tolist(), cols.tolist()):
        pen.polygon(list(zip(c, r)), fill=1, outline=1)
    for ring in getattr(mesh, "footprints", ()):  # houses that one can walk into
        rows, cols = grid.index(*np.asarray(ring).T)
        pen.polygon(list(zip(cols.tolist(), rows.tolist())), fill=1)
    return ndimage.binary_dilation(np.asarray(sheet), iterations=max(1, round(margin / grid.spacing)))


def cover(shapes: list, grid: Grid, margin: float = 3.0) -> np.ndarray:
    sheet = Image.new("1", (grid.size, grid.size))
    pen = ImageDraw.Draw(sheet)
    for shape in shapes:
        pen.polygon([(float(c), float(r)) for r, c in (grid.index(x, y) for x, y in shape.exterior.coords)], fill=1)
    return ndimage.binary_dilation(np.asarray(sheet), iterations=max(1, round(margin / grid.spacing)))
