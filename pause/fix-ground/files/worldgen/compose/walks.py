"""Footpaths, stairs, squares, parking places and sports grounds: sheets with real edges that lie on the ground.

plan() decides from the map what is laid where, build() makes the sheets, and borders() draws a map of how far every
place is from their edges and from the walls of houses, so that grass, weeds and dirt know where to stop.
"""

from __future__ import annotations

import zlib
from collections import Counter, defaultdict
from dataclasses import dataclass, field, replace

import numpy as np
import shapely
from PIL import Image, ImageDraw
from scipy import ndimage
from scipy.spatial import cKDTree
from shapely.affinity import translate
from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import substring

from ..colour import luminance
from ..geo import Grid
from ..sources import landcover
from . import roads
from .bridges import Way, is_bridge
from .ground import LOOSE, OWN, SETTS, ramp, road_width
from .terrain import sample

# How walk.gdshader draws a sheet. The first ones are the layers of LAID in materials.py, the others are painted.
SLABS, PAVERS, WAVES, PEBBLES, GRANITE, TURFSTONE, POURED, TAR, SETT = range(9)
TILED = 9
TILE_SIDE = 0.1875  # metres of a small tile on a square
CARS, SCOOTERS, RUNNING, COURT, SOFT = range(10, 15)
WIDTH = {"footway": 2.0, "path": 1.4, "pedestrian": 4.5, "cycleway": 2.4, "steps": 2.2, "living_street": 3.4, "track": 3.0}
DOOR_FLOORS = ((PEBBLES, 0.26), (SLABS, 0.20), (PAVERS, 0.22), (GRANITE, 0.16), (TILED, 0.16))  # of a square before the houses of a school
TOWN_FLOORS = ((SLABS, 0.28), (PAVERS, 0.26), (WAVES, 0.12), (POURED, 0.16), (PEBBLES, 0.12), (GRANITE, 0.06))
PARK_FLOORS = ((TILED, 0.32), (POURED, 0.20), (PAVERS, 0.20), (PEBBLES, 0.12), (GRANITE, 0.16))  # of paths in parks and schools, where the map tells nothing closer
# What photographs of a place show, by the name that the mark LAID gives it: how it is drawn, the number that picks its colour, and metres between its rows and their colour (1 red, 2 dark, 3 pale).
LAID = "worldgen:laid"
LOOKS = {"pink tiles": (TILED, 0.75, (5.625, 3.0)), "white tiles": (TILED, 0.25, (5.625, 2.0)), "white tiles, red rows": (TILED, 0.25, (1.5, 1.0)), "plates": (POURED, 0.6, (0.0, 0.0)), "pale slabs": (SLABS, 0.1, (0.0, 0.0)),
         "red slabs": (SLABS, 0.7, (0.0, 0.0)), "dark slabs, pale rows": (SLABS, 0.9, (3.8, 3.0)), "slabs in grass": (GRANITE, 0.3, (0.0, 0.0)), "grey stones": (PAVERS, 0.1, (0.0, 0.0)), "washed, pale rows": (PEBBLES, 0.2, (6.0, 3.0))}
CAMPUS = {"university", "school", "college", "kindergarten", "hospital"}
# Metres across and along one court with the free space around it, and its number for the shader. What is not listed is played on grass.
COURTS = {"basketball": (19.0, 32.0, 1), "tennis": (18.0, 36.0, 2), "volleyball": (15.0, 24.0, 3), "badminton": (9.0, 17.0, 4), "multi": (19.0, 32.0, 1)}
GRASSY = {"soccer", "football", "baseball", "softball", "rugby", "cricket", "golf", "archery", "croquet", "rugby_union", "field_hockey"}
LANE = 1.22  # of a running track
BAY, DEEP = 2.5, 5.2  # one parked car
STALL, SHORT = 1.0, 2.0  # one scooter
RISE, HIGH = 0.155, 0.175  # of a step, and where a flight is so steep that one could not set a foot down otherwise
LIP = -1.0  # stands in place of the width of a strip for the edges of steps, see walk.gdshader
STAIR, TOO_STEEP = 0.62, 0.30  # metres that a flight climbs in one at most, and from which on a laid path gets steps
SKIRT = 0.15  # the edge reaches into the soil, so that no light falls through under it
TILE = 512.0
CENTIMETRE = 0.01
REACH = 4.0  # metres to both sides of an edge that the map of borders tells apart


@dataclass
class Piece:
    style: int
    shape: Polygon
    seed: float
    lift: float
    line: np.ndarray | None = None  # middle of a strip
    width: float = 0.0
    size: tuple = (0.0, 0.0)  # what the shader has to know about a pattern
    frame: tuple | None = None  # corner and direction (across, along) of the pattern of a sheet
    steps: bool = False


@dataclass
class Plan:
    pieces: list[Piece] = field(default_factory=list)
    done: set = field(default_factory=set)  # ids of the features that need no painting any more
    cars: list = field(default_factory=list)  # rows of x, y, direction x, direction y
    scooters: list = field(default_factory=list)
    bikes: list = field(default_factory=list)
    floors: list = field(default_factory=list)  # what landmarks lay themselves


def _dice(*numbers) -> float:
    return zlib.crc32(repr(numbers).encode()) / 2**32


def settled(cover: np.ndarray, grid: Grid) -> np.ndarray:
    """0 to 1: how much people live around a place."""
    built = (cover == landcover.BUILT)[::8, ::8].astype(np.float32)
    return ramp(ndimage.gaussian_filter(built, 60 / grid.spacing / 8), 0.05, 0.2).repeat(8, 0).repeat(8, 1)[:cover.shape[0], :cover.shape[1]]


def urban(cover: np.ndarray, grid: Grid) -> np.ndarray:
    """0 to 1: how much of a town a place is."""
    built = (cover == landcover.BUILT)[::8, ::8].astype(np.float32)
    return ramp(ndimage.gaussian_filter(built, 90 / grid.spacing / 8), 0.28, 0.5).repeat(8, 0).repeat(8, 1)[:cover.shape[0], :cover.shape[1]]


def _spot(item: dict, x: float, y: float) -> tuple[float, float]:
    """What the chance of a path hangs on: its place on the map, which is the same in every scene and square."""
    return tuple(item.get("spot", (round(x), round(y))))


def _floor(x: float, y: float, choice=TOWN_FLOORS, apart: float = 170.0) -> int:
    """Neighbouring paths are laid with the same stones. apart: metres from which on they are no neighbours."""
    chance = _dice(round(x / apart), round(y / apart))
    for style, share in choice:
        chance -= share
        if chance < 0:
            return style
    return choice[0][0]


def _style(item: dict, lived: float, x: float, y: float) -> int | None:
    """What a path or square is laid with. None: it stays bare ground."""
    surface, (x, y) = item["tags"].get("surface", ""), _spot(item, x, y)
    if surface in SETTS:
        return SETT
    if surface in ("asphalt", "chipseal"):
        return TAR
    if surface.startswith("concrete"):
        return POURED if surface == "concrete:plates" or _dice(x, y, 3) < 0.7 else PEBBLES
    if surface in ("paving_stones", "bricks", "brick", "tiles"):
        return _floor(x, y, TOWN_FLOORS[:3] + TOWN_FLOORS[5:])
    if surface in LOOSE or surface in ("wood", "metal", "sand", "mud", "woodchips", "stepping_stones", "rock", "stone"):
        return None
    if item["type"] == "steps" and lived > 0.05 or lived > (0.75 if item["type"] == "path" else 0.3) or surface == "paved":
        return None if item["type"] == "track" else _floor(x, y)
    return None


def _polygon(item: dict) -> Polygon | None:
    if len(item["points"]) < 4:
        return None
    shape = Polygon(np.asarray(item["points"], float)[:, :2], [np.asarray(h, float)[:, :2] for h in item.get("holes", ()) if len(h) > 3])
    shape = _tidy(shape)
    return shape if shape.area > 4 else None


def _tidy(shape):
    """On whole centimetres and without knots, which the library cannot cut."""
    return shapely.set_precision(shape if shape.is_valid else shape.buffer(0), CENTIMETRE)


def _parts(shape, kind: str = "Polygon") -> list:
    return [p for p in shapely.get_parts(shape) if p.geom_type == kind and not p.is_empty]


def _frame(shape: Polygon) -> tuple[np.ndarray, np.ndarray, np.ndarray, float, float]:
    """Corner, short direction, long direction and both lengths of the closest rectangle around a shape."""
    ring = np.asarray(shape.oriented_envelope.exterior.coords)[:4]
    sides = np.roll(ring, -1, 0) - ring
    long = np.hypot(*sides.T)
    k = int(np.argmax(long[:2]))
    along, across = sides[k] / max(long[k], 1e-6), sides[k + 1] / max(long[k + 1], 1e-6)
    return ring[k], across, along, float(long[k + 1]), float(long[k])


class _Ground:
    """Heights and masks, asked for by place."""

    def __init__(self, height: np.ndarray, grid: Grid, wet: np.ndarray):
        self.height, self.grid, self.wet = height, grid, wet

    def top(self, x, y) -> np.ndarray:
        """Height of the ground. Its cells are bent along one diagonal or the other, so this takes the higher one."""
        row, col = (np.asarray(v, float) for v in self.grid.index(x, y))
        r, c = np.clip(np.floor(row).astype(int), 0, self.grid.size - 2), np.clip(np.floor(col).astype(int), 0, self.grid.size - 2)
        v, u = np.clip(row - r, 0, 1), np.clip(col - c, 0, 1)
        nw, ne, sw, se = self.height[r, c], self.height[r, c + 1], self.height[r + 1, c], self.height[r + 1, c + 1]
        one = np.where(u > v, nw + (ne - nw) * u + (se - ne) * v, nw + (se - sw) * u + (sw - nw) * v)
        two = np.where(u + v < 1, nw + (ne - nw) * u + (sw - nw) * v, se + (sw - se) * (1 - u) + (ne - se) * (1 - v))
        return np.maximum(one, two)

    def at(self, mask: np.ndarray, x, y) -> np.ndarray:
        return mask[tuple(np.clip(np.rint(v).astype(int), 0, self.grid.size - 1) for v in self.grid.index(x, y))]


# ---------------------------------------------------------------- what is laid where

def plan(features: list[dict], height: np.ndarray, grid: Grid, wet: np.ndarray, lived: np.ndarray, replaced=lambda f: False, limit: float | None = None, green: np.ndarray | None = None, cobbles: bool = True, seen: np.ndarray | None = None, doors=(), rooms=()) -> Plan:
    """replaced: whether a landmark builds this thing itself. limit: metres from the middle to where the sheets end.
    green: the vegetation index where no tree hides the ground. cobbles: False where streets never had any; the map means small concrete stones there.
    seen: colours from space, reflectance, which tell pale slabs from brown bricks on large squares. doors: see doorways(). rooms: see outlines()."""
    ground, result, limit = _Ground(height, grid, wet), Plan(), limit or grid.half - 60
    edge = box(-limit, -limit, limit, limit)
    houses = _Near([p for f in features if f["kind"] == "building" and f["shape"] == "area" and f["type"] not in ("roof", "carport", "canopy") and (p := _polygon(f))])
    if len(rooms):  # their walls stand where the model has them, up to a metre beside the map
        real = _Near([p for r in rooms if len(r) > 2 for p in _parts(_tidy(Polygon(r)))])
        houses = _Near([p for p in houses.shapes if real.share(p) < 0.5] + real.shapes)
    lanes = _Near(_lanes(features))
    campus = _Near([p for f in features if f["kind"] == "amenity" and f["type"] in CAMPUS and f["shape"] == "area" and (p := _polygon(f))])
    parks = _Near(campus.shapes + [p for f in features if f["kind"] == "leisure" and f["type"] in ("park", "garden") and f["shape"] == "area" and (p := _polygon(f))])
    # Floors that a landmark lays itself are marked by the kit of the campuses.
    result.floors = [p for f in features if OWN in f["tags"] and (p := _polygon(f))]
    own = _Near([p for p in result.floors if houses.share(p) < 0.8])  # the others only keep the grass out of a house
    laid: list[Polygon] = list(own.shapes)

    def put(piece: Piece, over=()) -> bool:
        """Add a sheet where nothing else lies yet."""
        shape = piece.shape
        for other in (_Near(laid), *over):  # where edges only touch, a line may be left over
            shape = shapely.MultiPolygon(_parts(other.cut(shape)))
        found = [p for p in _parts(shapely.intersection(shape, edge, grid_size=CENTIMETRE)) if p.area > 6 and p.buffer(-0.35).area > 1.0]
        for part in found:
            result.pieces.append(Piece(piece.style, part, piece.seed, piece.lift, size=piece.size, frame=piece.frame))
        laid.extend(found)
        return bool(found)

    areas = [(f, p) for f in features if f["shape"] == "area" and f["kind"] in ("leisure", "amenity", "highway") and not replaced(f) and (p := _polygon(f)) and p.intersects(edge)]
    fields = [p for f, p in areas if f["type"] == "pitch" and p.area > 2500]
    order = {"track": 0, "pitch": 1, "motorcycle_parking": 2, "bicycle_parking": 3, "parking": 4, "playground": 5}
    for item, shape in sorted(areas, key=lambda entry: order.get(entry[0]["type"], 6)):
        kind, tags, (x, y) = item["type"], item["tags"], shape.centroid.coords[0]
        around, spot = float(ground.at(lived, x, y)), _spot(item, x, y)
        seed = _dice(*spot)
        if OWN in tags or own.share(shape) > 0.4:
            continue
        if ground.at(wet, x, y) or tags.get("building", "no") != "no" or str(tags.get("layer", "0")).startswith("-"):
            continue
        if kind == "track" and item["kind"] == "leisure":
            if (ring := _ring(shape)) is not None:
                line, width = ring
                inner = _inset(line, width)
                result.pieces.append(Piece(RUNNING, _tidy(Polygon(line, [inner])), seed, 0.03, line, width))
                laid.append(result.pieces[-1].shape)
                # Large tracks have the same red floor at both ends of the field, for those who jump and throw.
                field_ = [p for p in fields if Polygon(inner).contains(p.centroid)]
                if field_ and Polygon(shape.exterior).area > 12000:  # some maps draw a ring, others the whole ground
                    corner, across, along, short, _ = _frame(shape)
                    grass = shapely.union_all(field_).buffer(0.01)
                    grass = shapely.union_all([grass, *(translate(grass, *(across * short * k)) for k in (-0.2, -0.1, 0.1, 0.2))])  # to the straights
                    for end in _parts(_tidy(Polygon(inner)).difference(grass)):
                        put(Piece(RUNNING, end, seed, 0.028, size=(0.0, 1.0), frame=(corner, across, along)))
                    _home_straight(line, width, seed, put, houses, lanes)
        elif kind == "pitch" and (court := _court(tags, shape)):
            _, _, number = COURTS[court]
            corner, across, along, size = _module(shape, *COURTS[court][:2])
            if put(Piece(COURT + number * 0.01, shape, seed, 0.04, size=size, frame=(corner, across, along))):
                result.done.add(id(item))
        elif kind == "playground" and around > 0.3:
            corner, across, along, *_ = _frame(shape)
            if shape.area < 1500 and put(Piece(SOFT, shape, seed, 0.035, frame=(corner, across, along))):
                result.done.add(id(item))
        elif kind in ("parking", "motorcycle_parking", "bicycle_parking") and tags.get("surface", "") not in LOOSE and around > 0.2:
            if houses.share(shape) > 0.35:  # below a house, or in it
                continue
            _parking(result, item, shape, seed, put, houses, lanes, campus)
        elif item["kind"] == "highway" and kind in ("pedestrian", "footway", "platform", "service") and tags.get("tunnel", "no") == "no" and not is_bridge(item):
            style = TAR if kind == "service" and "surface" not in tags else _style(item, max(around, 0.31), x, y)
            if style is None:
                continue
            bands = (0.0, 0.0)
            if style == SETT and not cobbles:  # small tiles in a grid, and pale rows between larger fields
                style, seed, bands = LOOKS["pink tiles"]
            if style in (SLABS, PAVERS, WAVES, PEBBLES, GRANITE) and shape.area > 900:
                style, seed = _square(shape, seed, seen, green, ground, houses)
            corner, across, along, short, _ = _frame(shape)
            if style not in (SETT, TAR, POURED, TILED) and 25 < shape.area <= 900 and campus.holds(shape.centroid):  # fields between bands of another stone
                style, bands = _floor(*spot, DOOR_FLOORS, 1.0), (short / max(1, round(short / 3.8)), 1.0 + int(2.99 * _dice(*spot, 5)))
                bands = (round(bands[0] / TILE_SIDE) * TILE_SIDE, bands[1]) if style == TILED else bands
            style, seed, bands = LOOKS.get(tags.get(LAID), (style, seed, bands))
            if green is not None and shape.area > 600 and kind != "service" and not item.get("holes"):
                shape = _tidy(shape.difference(_beds(shape, green, ground)))
            if put(Piece(style, shape, seed, 0.035, size=bands, frame=(corner, across, along))):
                result.done.add(id(item))

    result.done |= {id(f) for f in features if f["kind"] == "highway" and roads.is_road(f)}  # see roads.py
    strips: list[Piece] = []
    for item in features:
        if item["kind"] != "highway" or item["shape"] == "point" or item["type"] not in WIDTH or len(item["points"]) < 2:
            continue
        tags = item["tags"]
        if OWN in tags or tags.get("area") == "yes" or tags.get("tunnel", "no") != "no" or is_bridge(item) or str(tags.get("layer", "0")).startswith("-") or roads.is_road(item) or item["shape"] == "area" and item["type"] == "pedestrian" or replaced(item):
            continue
        points = np.asarray(item["points"], float)[:, :2]
        whole = LineString(points)
        if whole.length < 1.0 or not whole.intersects(edge):
            continue
        if len(doors) and item["type"] != "steps":
            points = _around(points, np.asarray(doors), ground)
            whole = LineString(points)
        x, y = whole.interpolate(0.5, normalized=True).coords[0]
        style, spot, green_joints = _style(item, float(ground.at(lived, x, y)), x, y), _spot(item, x, y), 0.8
        if style is None:
            continue
        if style == SETT and not cobbles:
            style = PAVERS
        elif not cobbles and tags.get("surface", "") in ("", "paved", "paving_stones") and item["type"] != "steps" and parks.holds(Point(x, y)):
            style, green_joints = _floor(*spot, PARK_FLOORS), 0.3
        width = road_width(item) if "width" in tags else WIDTH[item["type"]] * (1.0 if item["type"] == "steps" else 0.85 + 0.45 * _dice(*spot, 1))
        seed = _dice(*spot, 2)
        if style == GRANITE and item["type"] != "steps":  # in parks grass grows between the slabs, see walk.gdshader
            seed = (int(seed * 10.99) + green_joints) / 11
        free = own.cut(houses.cut(lanes.cut(whole.intersection(edge))))
        ends = {tuple(np.round(points[0], 1)), tuple(np.round(points[-1], 1))}
        for part in _parts(shapely.line_merge(free) if free.geom_type == "MultiLineString" else free, "LineString"):
            line = _bend(np.asarray(part.coords)[:, :2], [0.45 * width if tuple(np.round(p, 1)) in ends else 0.25 for p in (part.coords[0], part.coords[-1])])
            for dry in _dry(line, ground):
                for walk, steep in [(dry, True)] if item["type"] == "steps" else _climbs(dry, ground):
                    shape = LineString(walk).buffer(width / 2, cap_style="flat", join_style="mitre", mitre_limit=1.5)
                    strips.append(Piece(style, shape, seed, 0.045, walk, float(width), steps=steep))
        result.done.add(id(item))

    # Where paths meet, the wider one goes on and the others end at its edge, as they do at squares. If two sheets
    # lay on each other, shards of the lower one would come through. Under roads and walls they reach a little.
    strips.sort(key=lambda piece: (not piece.steps, -piece.width))
    beside, crossed = _Near(laid + [p.buffer(-0.25) for p in houses.shapes] + _lanes(features, 0.25)), shapely.STRtree([piece.shape for piece in strips])
    for number, piece in enumerate(strips):
        rest = [piece.shape]
        if not piece.steps:
            before = [strips[i].shape for i in crossed.query(piece.shape, predicate="intersects") if i < number]
            rest = [p for p in _parts(_Near(before).cut(shapely.MultiPolygon(_parts(beside.cut(piece.shape))))) if p.area > 0.5 and not p.buffer(-0.2).is_empty]
        result.pieces += [replace(piece, shape=part) for part in rest]
        laid += rest

    # A gutter of concrete runs around the houses of schools, where the rain drips from the roof.
    for shape in houses.shapes:
        if shape.area > 150 and campus.holds(shape.centroid):
            x, y = shape.centroid.coords[0]
            if shape.within(edge):
                put(Piece(POURED, shape.buffer(1.0, join_style="mitre", mitre_limit=2.0), _dice(round(x), round(y)), 0.02, frame=_frame(shape)[:3]), (houses, lanes))
    return result


def _lanes(features: list[dict], less: float = 0.0) -> list[Polygon]:
    """What roads cover, less so much at both sides."""
    found = [(LineString(np.asarray(f["points"], float)[:, :2]), road_width(f) / 2 - less) for f in features if f["kind"] == "highway" and roads.is_road(f)]
    ends = Counter(tuple(np.round(line.coords[k], 1)) for line, _ in found for k in (0, -1))
    joints = [Point(line.coords[k]).buffer(half) for line, half in found for k in (0, -1) if ends[tuple(np.round(line.coords[k], 1))] > 1]
    return [line.buffer(half, cap_style="flat") for line, half in found] + joints


def doorways(models) -> np.ndarray:
    """The doors of all houses with rooms: x, y, two numbers for the way out, width and height of the floor."""
    found = []
    for model in models:
        for door in (d for h in getattr(model, "houses", ()) or () for d in h.doors if not d.roof):
            turn = np.radians(door.heading)
            here, ahead = model.scene(np.array([door.place, door.place + np.array([np.sin(turn), np.cos(turn)])]))
            found.append([*here, *(ahead - here), door.width, door.z])
    return np.array(found).reshape(-1, 6)


def outlines(models) -> list[np.ndarray]:
    """The walls of all houses with rooms."""
    return [np.asarray(r)[:, :2] for model in models for r in getattr(model, "footprints", ())]


def _around(line: np.ndarray, doors: np.ndarray, ground: _Ground, room: float = 1.4) -> np.ndarray:
    """A path along the wall of a house leads around the porches and steps before its doors, and one that comes to a door ends before the lowest step."""
    x0, y0, x1, y1 = *line.min(0) - 14, *line.max(0) + 14
    for x, y, east, north, width, floor in doors[(doors[:, 0] > x0) & (doors[:, 0] < x1) & (doors[:, 1] > y0) & (doors[:, 1] < y1)]:
        frame = np.array([[north, -east], [east, north]])  # across and out
        rise = floor - float(ground.at(ground.height, x + 6 * east, y + 6 * north))
        half, deep = width / 2 + 0.9 + room, (4.6 if width > 3.2 else 3.4) + 0.34 * np.ceil(np.clip(rise, 0, 6) / 0.16)
        front = deep + room
        way = LineString((line - (x, y)) @ frame.T)
        taken = way.intersection(box(-half, -1.0, half, front))
        if taken.is_empty or way.length < 1.0:
            continue
        along = [way.project(Point(c)) for c in shapely.get_coordinates(taken)]
        first, last = min(along), max(along)
        begins, ends = first < 0.05, last > way.length - 0.05
        rim = []
        for at in (first, last):
            s, d = way.interpolate(at).coords[0]
            rim.append(d if s < 0.01 - half else front + s + half if d > front - 0.01 else front + 2 * half + front - d if s > half - 0.01 else None)
        middle = front + half
        if begins and ends or begins and rim[1] is None or ends and rim[0] is None or not begins and not ends and None in rim:
            continue  # it lies within, or goes through the wall
        a, b = middle if begins else rim[0], middle if ends else rim[1]
        corners = [(c, p) for c, p in ((front, (-half, front)), (front + 2 * half, (half, front))) if min(a, b) < c < max(a, b)]
        turn = [p for _, p in sorted(corners, reverse=bool(b < a))]
        step = [(0.0, deep - 0.3), (0.0, front)]  # else it bends two metres before the porch
        before = step if begins else shapely.get_coordinates(substring(way, 0, max(first - 2.0, 0.0))).tolist()
        after = step[::-1] if ends else shapely.get_coordinates(substring(way, min(last + 2.0, way.length), way.length)).tolist()
        line = np.array([*before, *turn, *after]) @ frame + (x, y)
    return line


def footways(plan_: Plan) -> list[Polygon]:
    """The strips to walk on, for aside()."""
    return [p.shape for p in plan_.pieces if p.line is not None and p.style < CARS]


def aside(paths: list[Polygon], places: np.ndarray, gap) -> tuple[np.ndarray, np.ndarray]:
    """What stands on a footpath steps over its closest edge. Returns the places (x, y) and which of them found room.

    gap: metres to the edge, one number or one for each place; below zero they stay on the path, that far within its edge."""
    places, gap = np.array(places, float).reshape(-1, 2), np.broadcast_to(np.asarray(gap, float), len(places)).copy()
    free = np.ones(len(places), bool)
    if not paths or not len(places):
        return places, free
    tree, shapes, rings = shapely.STRtree(paths), np.array(paths, object), shapely.boundary(np.array(paths, object))
    for turn in range(4):
        spots = shapely.points(places)
        i, j = tree.query(spots, predicate="dwithin", distance=float(max(gap.max(), 0.01)))
        inside = np.where(shapely.contains(shapes[j], spots[i]), 1.0, -1.0)
        deep = shapely.distance(rings[j], spots[i]) * inside + gap[i]
        order = np.argsort(-deep, kind="stable")
        order = order[deep[order] > 0.02]
        i, first = np.unique(i[order], return_index=True)  # of several paths the one that it stands on most
        if turn == 3 or not len(i):
            free[i] = False
            break
        j, inside = j[order][first], inside[order][first]
        foot = shapely.get_coordinates(shapely.shortest_line(rings[j], spots[i]))[::2]
        out = (foot - places[i]) * inside[:, None]
        far = np.hypot(*out.T)[:, None]
        places[i] = foot + np.where(far > 1e-6, out / np.maximum(far, 1e-6), (1.0, 0.0)) * gap[i, None]
    return places, free


def _square(shape: Polygon, seed: float, seen: np.ndarray | None, green: np.ndarray | None, ground: _Ground, houses: _Near) -> tuple[int, float]:
    """What a large square is laid with: pale slabs of stone, or small concrete stones in red or grey where it looks darker from space. The second number picks the colour, see walk.gdshader."""
    if seen is None:
        return GRANITE, seed
    x0, y0, x1, y1 = shape.bounds
    x, y = (v.ravel() for v in np.meshgrid(np.arange(x0, x1, 3.0), np.arange(y0, y1, 3.0)))
    free = houses.cut(shape).buffer(-3)
    inside = shapely.contains_xy(free, x, y)
    colour = ground.at(seen, x[inside], y[inside])[:, :3]
    known = np.isfinite(colour).all(1) & (True if green is None else ground.at(green, x[inside], y[inside]) < 0.35)
    if known.sum() < 10:
        return GRANITE, seed
    red, _, blue = np.median(colour[known], 0)
    if luminance(np.median(colour[known], 0)) > 0.165:
        return GRANITE, seed
    return PAVERS, 0.51 + 0.23 * seed if red > 1.28 * blue else 0.24 * seed


def _beds(shape: Polygon, green: np.ndarray, ground: _Ground, side: float = 6.0) -> Polygon:
    """Lawns within a square: the satellite sees where it is green, they lie in line with its edges."""
    corner, across, along, wide, long = _frame(shape)
    u, v = (np.arange(0, max(1, int(length // side))) * side + side / 2 + length % side / 2 for length in (wide, long))
    u, v = (w.ravel() for w in np.meshgrid(u, v))
    middle = corner + u[:, None] * across + v[:, None] * along
    seen = np.mean([ground.at(green, *(middle + a * across + b * along).T) for a in (-2, 0, 2) for b in (-2, 0, 2)], 0)
    half = side / 2 + 0.01
    cells = [Polygon([p + a * across + b * along for a, b in ((-half, -half), (half, -half), (half, half), (-half, half))]) for p in middle[seen > 0.42]]
    lawns = shapely.union_all(cells, grid_size=CENTIMETRE).intersection(shape.buffer(-2.5, join_style="mitre"))
    return shapely.union_all([p for p in _parts(lawns.buffer(-2.0, join_style="mitre").buffer(1.2, join_style="mitre")) if p.area > 25])


class _Near:
    """Many shapes, of which only the closest are looked at."""

    def __init__(self, shapes: list):
        self.shapes = shapes
        self.tree = shapely.STRtree(shapes)

    def _found(self, shape) -> list:
        return [self.shapes[i] for i in self.tree.query(shape, predicate="intersects")]

    def cut(self, shape):
        """What is left of a shape beside them."""
        found = self._found(shape)
        return shapely.difference(shape, shapely.union_all(found, grid_size=CENTIMETRE), grid_size=CENTIMETRE) if found else shape

    def share(self, shape) -> float:
        found = self._found(shape)
        return shapely.intersection(shape, shapely.union_all(found, grid_size=CENTIMETRE), grid_size=CENTIMETRE).area / max(shape.area, 1e-6) if found else 0.0

    def holds(self, point) -> bool:
        return bool(self._found(point))


def _bend(points: np.ndarray, reach: list[float]) -> np.ndarray:
    """A path with rounded corners, longer by reach at both ends, with a point every two metres at least."""
    line = LineString(points)
    n = max(3, int(line.length / 0.5) + 1)
    fine = np.array([line.interpolate(t).coords[0] for t in np.linspace(0, line.length, n)])
    if n > 6:
        inner = ndimage.gaussian_filter1d(fine, 1.6, axis=0, mode="nearest")
        fine[1:-1] = inner[1:-1]
    for end, before, more in ((0, 1, reach[0]), (-1, -2, reach[1])):
        way = fine[end] - fine[before]
        fine[end] += way / max(np.hypot(*way), 1e-6) * more
    keep = np.asarray(LineString(fine).simplify(0.03).coords)
    result = [keep[:1]]
    for a, b in zip(keep[:-1], keep[1:]):
        pieces = max(1, int(np.ceil(np.hypot(*(b - a)) / 2.0)))
        result.append(a + (b - a) * (np.arange(1, pieces + 1) / pieces)[:, None])
    return np.concatenate(result)


def _dry(line: np.ndarray, ground: _Ground) -> list[np.ndarray]:
    """The pieces of a path that do not lie in water."""
    free = ~ground.at(ground.wet, line[:, 0], line[:, 1])
    cuts = np.nonzero(np.diff(free.astype(int)))[0] + 1
    return [part for part, ok in zip(np.split(line, cuts), np.split(free, cuts)) if ok[0] and len(part) > 1]


def _inset(ring: np.ndarray, away: float) -> np.ndarray:
    """A smooth closed line moved to its left."""
    ahead = np.roll(ring, -1, 0) - np.roll(ring, 1, 0)
    ahead /= np.maximum(np.hypot(*ahead.T), 1e-6)[:, None]
    return ring + np.column_stack([-ahead[:, 1], ahead[:, 0]]) * away


def _ring(shape: Polygon) -> tuple[np.ndarray, float] | None:
    """Outer edge of a running track, counterclockwise, and how wide it is. The map draws the outer edge only."""
    outline = Polygon(shape.exterior)
    quotient = 4 * np.pi * outline.area / outline.length**2
    if outline.area < 2500 or not 0.55 < quotient < 0.97:
        return None
    # Two straights and two half circles, unless the map shows another shape.
    corner, across, along, short, long = _frame(outline)
    middle = corner + across * short / 2
    stadium = LineString([middle + along * short / 2, middle + along * (long - short / 2)]).buffer(short / 2, quad_segs=32)
    if stadium.intersection(outline).area > 0.93 * stadium.union(outline).area:
        outline = stadium
    ring = shapely.geometry.polygon.orient(outline).exterior
    n = int(ring.length / 1.5)
    line = np.array([ring.interpolate(t).coords[0] for t in np.linspace(0, ring.length, n, endpoint=False)])
    line = ndimage.gaussian_filter1d(line, 3.0, axis=0, mode="wrap")
    if shape.interiors:
        width = float(np.median(shapely.distance(shapely.points(line[::10]), Polygon(max(shape.interiors, key=lambda r: Polygon(r).area)))))
        lanes = int(np.clip(round(width / LANE), 3, 8))
    else:
        lanes = 8 if outline.area > 12000 else 6 if outline.area > 7000 else 5
    return line, lanes * LANE + 0.1


def _home_straight(line: np.ndarray, width: float, seed: float, put, houses: _Near, lanes: _Near) -> None:
    """Short races start behind the bend, so one straight goes on past both of them: the one with the stand."""
    corner, across, along, short, long = _frame(Polygon(line))
    if abs(Polygon(line).area / (long * short - (1 - np.pi / 4) * short**2) - 1) > 0.03:  # not two straights and two half circles
        return
    sides = [(corner, across), (corner + across * short, -across)]
    away = [float(shapely.distance(shapely.Point(start + along * long / 2), houses.shapes).min()) if houses.shapes else 0.0 for start, _ in sides]
    start, inward = sides[int(np.argmin(away))]
    strip = Polygon([start, start + along * long, start + along * long + inward * width, start + inward * width])
    put(Piece(RUNNING, strip, seed, 0.03, size=(1e3, 0.0), frame=(start, inward, along)), (houses, lanes))


def _court(tags: dict, shape: Polygon) -> str | None:
    names = [n for n in str(tags.get("sport", "")).split(";") if n]
    if any(n in GRASSY for n in names) or tags.get("surface", "") in LOOSE:
        return None
    for name in names:
        if name in COURTS:
            return name
    _, _, _, short, long = _frame(shape)
    if shape.area / max(short * long, 1e-6) < 0.85 or tags.get("surface") in ("clay", "sand", "artificial_turf"):
        return None
    # A pitch that says nothing of itself: its size does.
    fits = {n: abs(short / COURTS[n][0] - 1) + abs(long / COURTS[n][1] - 1) for n in ("basketball", "tennis", "volleyball")}
    best = min(fits, key=fits.get)
    return best if fits[best] < 0.45 or (short, long) > (12, 20) and shape.area < 3500 else None


def _module(shape: Polygon, wide: float, deep: float) -> tuple[np.ndarray, np.ndarray, np.ndarray, tuple]:
    """How many courts fill a place, and which way they lie: corner, directions, size of each."""
    corner, across, along, short, long = _frame(shape)
    best = None
    for swapped in (False, True):
        w, d = (long, short) if swapped else (short, long)
        size = w / max(1, round(w / wide)), d / max(1, round(d / deep))
        miss = abs(np.log(size[0] / wide)) + abs(np.log(size[1] / deep))
        if best is None or miss < best[0]:
            best = miss, (corner, along, across, size) if swapped else (corner, across, along, size)
    return best[1]


def _parking(result: Plan, item: dict, shape: Polygon, seed: float, put, houses: _Near, lanes: _Near, campus: _Near) -> None:
    """The floor of a parking place and the places on it."""
    corner, across, along, short, long = _frame(shape)
    if item["type"] == "bicycle_parking":
        # On the map roads are lines, so a narrow strip at the kerb may lie on the lane that they get here. It moves away from it.
        if lanes.share(shape) > 0.02:
            ways = [(round(lanes.share(moved) + houses.share(moved), 2), far, hand) for far in np.arange(0.25, 5.1, 0.25) for hand in (1, -1) if (moved := translate(shape, *(across * far * hand)))]
            least, far, hand = min(ways)
            if least < 0.02:
                shape, corner = translate(shape, *(across * far * hand)), corner + across * far * hand
        if put(Piece(POURED, shape, seed, 0.03, frame=(corner, across, along)), (houses, lanes)):
            result.done.add(id(item))
            rows = max(1, round(short / 3.4))  # a wide place has several rows with a way between them
            at = np.arange(0.4, long - 0.3, 0.55)
            for k in range(rows):
                spots = corner + across * short * (k + 0.5) / rows + along * at[:, None]
                inside = shapely.contains_xy(shape.buffer(-0.2), *spots.T) & ~np.array([lanes.holds(p) for p in shapely.points(spots)], bool)
                result.bikes.append(np.column_stack([spots, np.tile(across * (1 if k % 2 else -1), (len(spots), 1))])[inside])
        return
    small = item["type"] == "motorcycle_parking"
    wide, deep, aisle = (STALL, SHORT, 1.7) if small else (BAY, DEEP, 6.2)
    # Two rows share a lane. A narrow place has one row, on the side away from the road.
    single = short < 2 * deep + 0.7 * aisle
    count = 1 if single else max(1, round(short / (2 * deep + aisle)))
    module = short / count
    if single and lanes.shapes:
        middle = corner + across * short / 2 + along * long / 2
        near = lanes.tree.geometries[lanes.tree.nearest(shapely.Point(middle))]
        foot = np.asarray(shapely.shortest_line(shapely.Point(middle), near).coords[-1]) if near is not None else middle
        if (foot - middle) @ across < 0:
            corner, across = corner + across * short, -across
    grassy = not small and campus.holds(shape.centroid) and shape.area < 1300 and item["tags"].get("surface", "") == "" and seed < 0.4
    style = SCOOTERS if small else CARS + (0.5 if grassy else 0.0)
    if not put(Piece(style, shape, seed, 0.03, size=(module, 1.0 if single else 2.0), frame=(corner, across, along)), (houses,)):
        return
    result.done.add(id(item))
    inner = shape.buffer(-0.05)
    shapely.prepare(inner)
    rows = [(k * module + deep / 2, -1.0) for k in range(count)] + ([] if single else [((k + 1) * module - deep / 2, 1.0) for k in range(count)])
    at = (np.arange(int(long / wide)) + 0.5) * wide
    for out, hand in rows:
        spots = corner + across * out + along * at[:, None]
        # The four corners of every place have to lie inside and beside the lanes.
        reach = [across * (deep / 2 - 0.15) * a + along * (wide / 2 - 0.1) * b for a in (-1, 1) for b in (-1, 1)]
        free = np.all([shapely.contains_xy(inner, *(spots + r).T) for r in reach], 0)
        if lanes.shapes:
            hit = lanes.tree.query(shapely.points(spots), predicate="dwithin", distance=deep / 2)[0]
            free[hit] = False
        (result.scooters if small else result.cars).append(np.column_stack([spots, np.tile(across * hand, (len(spots), 1))])[free])


# ---------------------------------------------------------------- sheets

class _Heap:
    """Triangles of all pieces: position, place in the pattern (metres across and along), look."""

    def __init__(self):
        self.parts = defaultdict(list)

    def add(self, vertex: np.ndarray, place: np.ndarray, faces: np.ndarray, piece: Piece) -> None:
        """faces: any winding, they are shown from both sides."""
        size = (piece.width, 0.0) if piece.line is not None else piece.size
        look = np.array([piece.style, *size, piece.seed], np.float32)
        faces = np.asarray(faces).reshape(-1, 3)
        self.parts["vertex"].append(vertex[faces].reshape(-1, 3).astype(np.float32))
        self.parts["place"].append(place[faces].reshape(-1, 2).astype(np.float32))
        self.parts["look"].append(np.broadcast_to(look, (len(faces) * 3, 4)))


def _grid_faces(rows: int, n: int, closed: bool = False) -> np.ndarray:
    """Triangles between rows of n points each."""
    i = np.arange(n if closed else n - 1)
    j = (i + 1) % n
    return np.concatenate([np.concatenate([np.column_stack([a + i, a + j, b + j]), np.column_stack([a + i, b + j, b + i])]) for a, b in ((k * n, (k + 1) * n) for k in range(rows - 1))])


def _sides(line: np.ndarray) -> np.ndarray:
    """To the left of a path at every point, longer in bends so that its edges stay parallel."""
    way = np.diff(line, axis=0)
    way /= np.maximum(np.hypot(*way.T), 1e-6)[:, None]
    before, after = np.vstack([way[:1], way]), np.vstack([way, way[-1:]])
    mean = before + after
    mean /= np.maximum(np.hypot(*mean.T), 1e-6)[:, None]
    stretch = 1 / np.clip((mean * after).sum(1), 0.7, 1)
    return np.column_stack([-mean[:, 1], mean[:, 0]]) * stretch[:, None]


def _track(heap: _Heap, piece: Piece, ground: _Ground) -> None:
    line, n = piece.line, len(piece.line)
    run = np.arange(n) * 1.5
    line, run = np.vstack([line, line[:1]]), np.append(run, n * 1.5)
    ring = line[:-1]
    rows = [(-0.02, -SKIRT), *((s, piece.lift) for s in np.linspace(0, piece.width, 6)), (piece.width + 0.02, -SKIRT)]
    spots = [np.vstack([p := _inset(ring, s), p[:1]]) for s, _ in rows]
    vertex = np.concatenate([np.column_stack([p, ground.top(*p.T) + up]) for p, (_, up) in zip(spots, rows)])
    heap.add(vertex, np.concatenate([np.column_stack([np.full(n + 1, s), run]) for s, _ in rows]), _grid_faces(len(rows), n + 1), piece)


def _place(piece: Piece, spots: np.ndarray) -> np.ndarray:
    """Metres across and along the pattern: from the middle and the beginning of a strip, or from the corner of a sheet."""
    if piece.line is None:
        corner, across, along = piece.frame
        return np.column_stack([(spots - corner) @ across, (spots - corner) @ along])
    line, points, steps = LineString(piece.line), shapely.points(spots), np.diff(piece.line, axis=0)
    run = shapely.line_locate_point(line, points)
    out = spots - shapely.get_coordinates(shapely.line_interpolate_point(line, run))
    way = steps[np.clip(np.searchsorted(np.cumsum(np.hypot(*steps.T)), run), 0, len(steps) - 1)]
    return np.column_stack([np.hypot(*out.T) * np.sign(way[:, 0] * out[:, 1] - way[:, 1] * out[:, 0]), run])


def _sheet(heap: _Heap, piece: Piece, ground: _Ground) -> None:
    """A place of any outline, cut along the cells of the ground so that it follows them exactly."""
    from .town import _triangles

    grid, shape = ground.grid, piece.shape
    s, half = grid.spacing, grid.half
    west, south, east, north = shape.bounds
    cols, rows = np.meshgrid(np.arange(int((west + half) // s), int((east + half) // s) + 1), np.arange(int((half - north) // s), int((half - south) // s) + 1))
    cols, rows = cols.ravel(), rows.ravel()
    left, top = cols * s - half, half - rows * s
    cells = shapely.box(left, top - s, left + s, top)
    shapely.prepare(shape)
    whole = shapely.contains_properly(shape, cells)
    border = shapely.intersects(shape, cells) & ~whole

    def lay(spots: np.ndarray, faces: np.ndarray, up) -> None:
        heap.add(np.column_stack([spots, ground.top(*spots.T) + up]), _place(piece, spots), faces, piece)

    if whole.any():
        x, y = left[whole], top[whole]
        middle = np.column_stack([x + s / 2, y - s / 2])
        ring = np.stack([np.column_stack([x, y]), np.column_stack([x, y - s]), np.column_stack([x + s, y - s]), np.column_stack([x + s, y])], 1)
        n = len(x)
        c = np.arange(n) * 4
        levels = ground.top(*ring.reshape(-1, 2).T).reshape(n, 4)
        bent = np.abs(levels[:, 0] + levels[:, 2] - levels[:, 1] - levels[:, 3]) > 0.02
        level = c[~bent]
        spots = np.concatenate([ring.reshape(-1, 2), middle])
        m, c = 4 * n + np.nonzero(bent)[0], c[bent]
        faces = np.concatenate([np.column_stack([level, level + 1, level + 2]), np.column_stack([level, level + 2, level + 3]), *(np.column_stack([c + a, c + b, m]) for a, b in ((0, 1), (1, 2), (2, 3), (3, 0)))])
        lay(spots, faces, piece.lift)
    if border.any():
        cut = shapely.get_parts(shapely.intersection(shape, cells[border]))
        cut = cut[(shapely.get_type_id(cut) == 3) & (shapely.area(cut) > 1e-3)]
        if len(cut):
            triangles, _ = _triangles(cut)
            spots = shapely.get_coordinates(triangles).reshape(-1, 4, 2)[:, :3].reshape(-1, 2)
            lay(spots, np.arange(len(spots)).reshape(-1, 3), piece.lift)
    for ring in (shape.exterior, *shape.interiors):
        edge = np.asarray(shapely.segmentize(ring, 2.0).coords)[:, :2]
        n = len(edge)
        lay(np.vstack([edge, edge]), _grid_faces(2, n), np.repeat([piece.lift, -SKIRT], n))


def _flight(run: np.ndarray, level: np.ndarray) -> np.ndarray:
    """The lowest way over the ground that nowhere climbs more than a stair can."""
    return np.maximum.reduce([np.maximum.accumulate((level + s * STAIR * run)[::s])[::s] - s * STAIR * run for s in (1, -1)])


def _climbs(line: np.ndarray, ground: _Ground) -> list[tuple[np.ndarray, bool]]:
    """A laid path in pieces, and which of them are so steep that they get steps."""
    length = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(line, axis=0).T))])
    if length[-1] < 3.0:
        return [(line, False)]
    at = np.linspace(0, length[-1], int(length[-1] / 0.5) + 1)
    level = ground.top(*(np.interp(at, length, line[:, k]) for k in (0, 1)))
    rise = np.gradient(_flight(at, level), at)
    marks = np.zeros(len(at), int)
    for sign in (1, -1):
        steep = ndimage.binary_closing(np.pad(rise * sign > TOO_STEEP, 5), iterations=4)[5:-5]  # two or three steps every few metres become one flight
        label, count = ndimage.label(steep)
        for k in range(1, count + 1):
            i = np.nonzero(label == k)[0]
            a, b = max(i[0] - 1, 0), min(i[-1] + 1, len(at) - 1)
            if abs(level[b] - level[a]) > 0.6 and stepped(abs(level[b] - level[a]), at[b] - at[a]) and not marks[a:b].any():
                marks[a:b] = marks.max() + 1
    if not marks.any():
        return [(line, False)]
    cuts = [0, *(np.nonzero(np.diff(marks[:-1]))[0] + 1), len(at) - 1]
    result = []
    for a, b in zip(cuts[:-1], cuts[1:]):
        if b > a:
            part = np.column_stack([np.interp(at[a:b + 1], length, line[:, k]) for k in (0, 1)])
            result.append((part, bool(marks[a])))
    return result


def stepped(climb: float, length: float) -> bool:
    """Whether a mapped flight gets steps. The map often draws the whole way with a few steps in it, and the heights know only its mean slope."""
    return climb >= max(0.35, 0.12 * length)


def _stairs(heap: _Heap, piece: Piece, ground: _Ground, ramps: list) -> None:
    """Real steps between two low walls. ramps: where the player walks, for nobody climbs steps with a capsule."""
    line = piece.line
    length = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(line, axis=0).T))])
    at = np.linspace(0, length[-1], max(8, int(length[-1] / 0.1)))
    fine = np.column_stack([np.interp(at, length, line[:, k]) for k in (0, 1)])
    side = _sides(line)
    left = np.column_stack([np.interp(at, length, side[:, k]) for k in (0, 1)])
    half = piece.width / 2
    level = np.max([ground.top(*(fine + left * s).T) for s in (-half, -half / 2, 0.0, half / 2, half)], 0)
    if level[-1] < level[0]:
        fine, left, level = fine[::-1], -left[::-1], level[::-1]
    soil = level
    level = np.maximum.accumulate(_flight(at, level))
    climb = float(level[-1] - level[0])
    if not stepped(climb, length[-1]):
        return _sheet(heap, piece, ground)
    count = max(2, round(climb / (RISE if climb < 0.58 * length[-1] else HIGH)))
    rise = climb / count
    starts = np.searchsorted(level, level[0] + rise * np.arange(count) + 1e-4)
    starts = np.unique(np.concatenate([starts.clip(0, len(at) - 2)]))
    tops = level[0] + rise * (np.searchsorted(level[0] + rise * np.arange(count), level[starts], side="right"))
    stops = np.append(starts[1:], len(at) - 1)
    vertex, place, faces, run, lips = [], [], [], 0.0, []
    before = level[0] - 0.1
    for a, b, z in zip(starts, stops, tops + piece.lift):
        deep = at[b] - at[a]
        p, q, u, v = fine[a], fine[b], left[a] * half, left[b] * half
        k = len(vertex) * 4
        vertex.append(np.array([[*(p + u), before], [*(p - u), before], [*(p + u), z], [*(p - u), z]]))
        place.append(np.array([[half, run], [-half, run], [half, run + z - before], [-half, run + z - before]]))
        run += z - before
        vertex.append(np.array([[*(p + u), z], [*(p - u), z], [*(q + v), z], [*(q - v), z]]))
        place.append(np.array([[half, run], [-half, run], [half, run + deep], [-half, run + deep]]))
        run += deep
        faces += [[k, k + 1, k + 3], [k, k + 3, k + 2], [k + 4, k + 5, k + 7], [k + 4, k + 7, k + 6]]
        before = z
        ahead = (q - p) / max(deep, 1e-6)
        lips += [np.array([*(p + side - ahead * out), z + up]) for out, up in ((0.008, -0.045), (0.008, 0.004), (-0.05, 0.004)) for side in (u, -u)]
    heap.add(np.concatenate(vertex), np.concatenate(place), np.array(faces), piece)
    # The edge of every step is of paler concrete, else nobody would tell steps from a ramp when looking up.
    k = np.arange(len(lips) // 6)[:, None, None] * 6
    heap.add(np.array(lips), np.tile([[1.0, 1.0], [2.0, 1.0], [1.0, 1.05], [2.0, 1.05], [1.0, 1.1], [2.0, 1.1]], (len(k), 1)), k + [[0, 1, 3], [0, 3, 2], [2, 3, 5], [2, 5, 4]], Piece(POURED, piece.shape, piece.seed, piece.lift, line, LIP))
    pick = np.unique(np.linspace(0, len(at) - 1, max(2, int(length[-1] / 0.7))).astype(int))
    cheek = Piece(POURED, piece.shape, piece.seed, piece.lift, line, 0.0)
    top = level[pick] + rise + 0.10
    for hand in (-1.0, 1.0):
        rows = [(half, top), (half + 0.2, top), (half + 0.2, np.minimum(level, soil)[pick] - 0.5)]
        spots = [np.column_stack([fine[pick] + left[pick] * hand * s, z]) for s, z in rows]
        inner = np.column_stack([fine[pick] + left[pick] * hand * half, np.minimum(level, soil)[pick] - 0.1])
        run = at[pick]
        heap.add(np.concatenate([inner, *spots]), np.concatenate([np.column_stack([np.full(len(pick), s), run]) for s in (0.0, 0.3, 0.5, 1.2)]), _grid_faces(4, len(pick)), cheek)
        for end in (0, -1):
            ring = np.array([inner[end], spots[0][end], spots[1][end], spots[2][end]])
            heap.add(ring, np.array([[0, 0], [0, 0.4], [0.2, 0.4], [0.2, 0]]), np.array([[0, 1, 2], [0, 2, 3]]), cheek)
    slope = level[pick] + rise / 2 + piece.lift
    slope[0], slope[-1] = level[0], level[-1] + 0.02
    a, b = (np.column_stack([fine[pick] + left[pick] * s, slope]) for s in (half + 0.2, -half - 0.2))
    ramps.append(np.concatenate([a, b])[_grid_faces(2, len(pick))].reshape(-1, 3))


def build(plan_: Plan, height: np.ndarray, grid: Grid, wet: np.ndarray) -> tuple[dict, np.ndarray | None]:
    """The sheets by tiles, {"column_row": {vertex, place, look, index}} in the axes of the game, and the triangles to walk on where there are steps."""
    ground, heap, ramps = _Ground(height, grid, wet), _Heap(), []
    for piece in plan_.pieces:
        if piece.style == RUNNING and piece.line is not None:
            _track(heap, piece, ground)
        elif piece.steps:
            _stairs(heap, piece, ground, ramps)
        else:
            _sheet(heap, piece, ground)
    if not heap.parts:
        return {}, None
    data = {k: np.concatenate(v) for k, v in heap.parts.items()}
    game = lambda v: np.column_stack([v[:, 0], v[:, 2], -v[:, 1]]).astype("<f4")
    vertex = game(data["vertex"])
    return tiles({**data, "vertex": lift(vertex, np.arange(len(vertex)), height, grid)}), game(np.concatenate(ramps)) if ramps else None


def lift(vertex: np.ndarray, index: np.ndarray, height: np.ndarray, grid: Grid, most: float = 0.25) -> np.ndarray:
    """Raise a sheet in the axes of the game where the ground would come through between its corners, by no more than feet may sink in."""
    ground, vertex = _Ground(height, grid, height), np.array(vertex, np.float32)
    corners = vertex[index.reshape(-1, 3)].astype(float)
    normal = np.cross(corners[:, 1] - corners[:, 0], corners[:, 2] - corners[:, 0])
    flat = np.abs(normal[:, 1]) > 0.5 * np.linalg.norm(normal, axis=1)
    corners, faces = corners[flat], index.reshape(-1, 3)[flat]
    if not len(faces):
        return vertex
    up = np.full(len(faces), -np.inf)
    for i in range(7):
        for j in range(7 - i):
            spot = (corners * (np.array([i, j, 6 - i - j]) / 6)[:, None]).sum(1)
            up = np.maximum(up, ground.top(spot[:, 0], -spot[:, 2]) + 0.015 - spot[:, 1])
    # What lies above each other or side by side goes up together.
    east, south = np.round(vertex[:, [0, 2]].astype(float) * 100).astype(np.int64).T
    _, place = np.unique(east * 10**7 + south, return_inverse=True)
    rise = np.zeros(len(vertex))
    np.maximum.at(rise, place[faces].reshape(-1), np.repeat(np.clip(up, 0, most), 3))
    vertex[:, 1] += rise[place]
    return vertex


def tiles(data: dict[str, np.ndarray], index: np.ndarray | None = None) -> dict[str, dict]:
    """Cut a large mesh into squares, so that the game only draws those in the picture. vertex, and other lists with a row per vertex."""
    if index is not None:
        data = {k: v[index] for k, v in data.items()}
    middle = data["vertex"].reshape(-1, 3, 3).mean(1)[:, [0, 2]]
    cell = np.floor(middle / TILE).astype(int)
    result = {}
    for column, row in sorted(set(map(tuple, cell.tolist()))):
        mine = np.repeat((cell == (column, row)).all(1), 3)
        rows = np.hstack([v[mine].astype("<f4") for v in data.values()])
        rows, order = np.unique(np.round(rows, 3), axis=0, return_inverse=True)
        stops = np.cumsum([v.shape[1] for v in data.values()])[:-1]
        result[f"{column}_{row}"] = {**{k: np.ascontiguousarray(part) for k, part in zip(data, np.split(rows, stops, axis=1))}, "index": order.reshape(-1).astype("<i4")}
    return result


# ---------------------------------------------------------------- a map of the edges

def _signed(shape, side: int, spacing: float, half: float) -> np.ndarray:
    """Metres to the edge of a shape at every point of a map, positive inside, at most REACH."""
    result = np.full((side, side), -REACH, np.float32)
    parts = [shapely.geometry.polygon.orient(p) for p in _parts(shape)]
    if not parts:
        return result
    sheet = Image.new("1", (side, side))
    pen = ImageDraw.Draw(sheet)
    spots, ways = [], []
    for part in parts:
        for ring, fill in ((part.exterior, 1), *((r, 0) for r in part.interiors)):
            p = np.asarray(ring.coords)[:, :2]
            pen.polygon([(float(c), float(r)) for c, r in zip((p[:, 0] + half) / spacing, (half - p[:, 1]) / spacing)], fill=fill)
            step = np.diff(p, axis=0)
            long = np.hypot(*step.T)
            p, step, long = p[:-1][long > 1e-6], step[long > 1e-6], long[long > 1e-6]
            count = np.maximum(np.ceil(long / 0.25).astype(int), 1)
            which = np.repeat(np.arange(len(p)), count)
            t = (np.arange(count.sum()) - np.repeat(np.cumsum(count) - count, count) + 0.5) / count[which]
            spots.append(p[which] + step[which] * t[:, None])
            ways.append(step[which] / long[which, None])
    spots, ways = np.concatenate(spots), np.concatenate(ways)
    result[np.asarray(sheet)] = REACH
    row, col = np.rint((half - spots[:, 1]) / spacing).astype(int), np.rint((spots[:, 0] + half) / spacing).astype(int)
    ok = (row >= 0) & (row < side) & (col >= 0) & (col < side)
    near = np.zeros((side, side), bool)
    near[row[ok], col[ok]] = True
    near = ndimage.binary_dilation(near, np.ones((3, 3)), iterations=int(np.ceil((REACH + 1) / spacing)))
    rows, cols = np.nonzero(near)
    place = np.column_stack([cols * spacing - half, half - rows * spacing])
    away, which = cKDTree(spots).query(place, distance_upper_bound=REACH + 0.5, workers=4)
    found = np.isfinite(away)
    rows, cols, place, away, which = rows[found], cols[found], place[found], away[found], which[found]
    off = place - spots[which]
    way = ways[which]
    inward = way[:, 0] * off[:, 1] - way[:, 1] * off[:, 0]  # the inside is on the left
    beside = np.abs((way * off).sum(1)) < 0.13
    sign = np.sign(inward)
    shapely.prepare(shape)
    sign[~beside] = np.where(shapely.contains_xy(shape, *place[~beside].T), 1.0, -1.0)  # at a corner two lines meet, and only one of them tells the right side
    result[rows, cols] = np.clip(np.where(beside, inward, sign * away), -REACH, REACH)
    return result


def borders(plan_: Plan, features: list[dict], half: float, rooms=()) -> Image.Image:
    """Red: metres to the edge of what is laid, green: to the walls of houses. 255 is REACH inside, 0 is REACH outside or more, one pixel per metre.

    half: metres from the middle to the edge of the map. rooms: outlines of houses that one can walk into; not all of them are on the map."""
    spacing = 1.0
    side = int(2 * half / spacing)
    lanes = [LineString(np.asarray(f["points"], float)[:, :2]).buffer(road_width(f) / 2 - 0.1, cap_style="flat") for f in features if f["kind"] == "highway" and roads.is_road(f)]
    houses = [p for f in features if f["kind"] == "building" and f["shape"] == "area" and f["type"] not in ("roof", "carport", "canopy") and (p := _polygon(f))] + [_tidy(Polygon(r)) for r in rooms if len(r) > 2]
    decks = [LineString(np.asarray(f["points"], float)[:, :2]).buffer(Way(f, half).width / 2, cap_style="flat") for f in features if is_bridge(f)]  # tall herbs would grow through them
    laid = shapely.union_all([p.shape for p in plan_.pieces] + lanes + decks + plan_.floors, grid_size=CENTIMETRE)
    walls = shapely.union_all(houses, grid_size=CENTIMETRE)
    pack = lambda field_: Image.fromarray(np.round((field_ / REACH * 0.5 + 0.5) * 255).astype(np.uint8))
    return Image.merge("RGB", [pack(_signed(laid, side, spacing, half)), pack(_signed(walls, side, spacing, half)), Image.new("L", (side, side))])
