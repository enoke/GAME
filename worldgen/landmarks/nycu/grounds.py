"""The courts: coloured floors on level ground, with their lines. What stands around the running track is in stadium.py."""

from __future__ import annotations

import numpy as np
from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import nearest_points, unary_union

from ...mesh import Mesh
from ..nthu import grounds as G
from ..nthu import kit as K
from . import parts as P
from . import stadium

RED, GREEN, BLUE, EARTH = (0.17, 0.034, 0.022), (0.060, 0.150, 0.090), (0.030, 0.105, 0.215), (0.25, 0.10, 0.06)
WORN = (0.20, 0.19, 0.175)  # concrete that was poured decades ago
BASKET, TENNIS = (15.0, 28.0), (10.97, 23.77)
# Floor around the fields, colour of the fields, and the size of one field in metres. Read from aerial photos.
COURTS = {"籃球場A  &  排球場": (RED, GREEN, BASKET), "土木系籃球場": (RED, GREEN, BASKET), "網球場A": (GREEN, BLUE, TENNIS), "網球場B": (GREEN, BLUE, TENNIS), "網球場C": (GREEN, BLUE, TENNIS),
          "溜冰場": (WORN, None, None)}
# Lawns in the square before the library, after the aerial photograph of 2024, and the south-western corner of the square then.
PLAZA, CORNER = "浩然廣場", (305.0, -468.1)
LAWNS = [[(332.8, -379.0), (363.7, -379.0), (363.7, -418.5), (358.6, -418.5), (358.1, -415.6), (354.9, -408.2), (350.1, -402.8), (343.7, -399.8), (332.8, -399.8)],
         [(331.5, -418.0), (343.9, -418.0), (346.0, -419.2), (346.9, -421.2), (346.9, -426.1), (331.5, -426.1)],
         [(314.9, -433.8), (342.6, -433.8), (342.6, -457.2), (314.9, -457.2)], [(317.5, -402.3), (327.4, -402.3), (327.4, -410.8), (317.5, -410.8)]]
RAISED = 0.06
FLOOR, LAWN = "worldgen:floor", "worldgen:lawn"  # grass that is called a floor is painted as asphalt


def fields(features: list[dict]) -> dict[str, Polygon]:
    return {f["tags"]["name"]: Polygon(P.area(f).exterior) for f in P.on_campus(features) if f["kind"] == "leisure" and f["shape"] == "area" and f["tags"].get("name") in {*COURTS, "操場", "足球場"}}


def pave(features: list[dict]) -> None:
    """The map paints every pitch as grass. A hard floor under the coloured ones keeps tufts from growing through them."""
    features[:] = [f for f in features if f["tags"].get(FLOOR) not in {*COURTS, "操場"} and LAWN not in f["tags"]]  # a map that was paved before
    for f in [f for f in P.on_campus(features) if f["tags"].get("name") == PLAZA and f["kind"] == "highway" and f["shape"] == "area"]:
        shift = np.subtract(P.area(f).bounds[:2], CORNER)
        lawns = [(np.array([*ring, ring[0]]) + shift).tolist() for ring in LAWNS]
        f["holes"] = lawns
        features += [{"kind": "landuse", "type": "grass", "shape": "area", "points": ring, "holes": [], "tags": {LAWN: PLAZA}} for ring in lawns]
    for name, shape in fields(features).items():
        if name in COURTS:
            features.append({"kind": "highway", "type": "service", "shape": "area", "points": [list(p[:2]) for p in shape.exterior.coords], "holes": [], "tags": {"area": "yes", "surface": "asphalt", FLOOR: name}})
        elif name == "足球場":
            for part in stadium.floors(shape):
                features.append({"kind": "highway", "type": "service", "shape": "area", "points": [list(p[:2]) for p in part.exterior.coords], "holes": [], "tags": {"area": "yes", "surface": "asphalt", FLOOR: "操場"}})


def height(shape: Polygon, ground) -> float:
    west, south, east, north = shape.bounds
    x, y = np.meshgrid(np.linspace(west + 4, east - 4, 12), np.linspace(south + 4, north - 4, 12))
    return float(np.median(ground(x.ravel(), y.ravel())))


def site(features: list[dict], ground) -> list[dict]:
    """A field is level, which terrain data with 20 m between its points does not show."""
    found = fields(features)
    courts = [{"ring": np.asarray(s.buffer(2.0).exterior.coords)[:, :2].tolist(), "height": height(s, ground), "fade": 8.0} for n, s in found.items() if n not in ("操場", "足球場")]
    if not {"操場", "足球場"} <= found.keys():
        return courts
    level, banks = stadium.site(found["操場"], found["足球場"], height(found["操場"], ground))
    return level + courts + banks


def build(m: Mesh, features: list[dict], ground) -> None:
    found = fields(features)
    for f in P.on_campus(features):
        if f["kind"] == "leisure" and f["shape"] == "area" and f["tags"].get("name") == "棒壘球場":
            infield(m, P.area(f), ground)
    if {"操場", "足球場"} <= found.keys():
        stadium.build(m, found["操場"], found["足球場"], height(found["操場"], ground), ground)
    for name, (floor, field, size) in COURTS.items():
        if name not in found:
            continue
        shape, z = found[name], height(found[name], ground) + RAISED
        m.prism(shape.exterior.coords, z - 0.8, z, "asphalt", floor)
        if not field:
            _joints(m, shape, z)
            continue
        _courts(m, P.shrink(shape, 1.0), z, field, size)
        if size == TENNIS:
            near = unary_union([LineString(f["points"]) for f in features if f["kind"] == "highway" and f["shape"] == "line" and len(f["points"]) > 1 and Point(f["points"][0][:2]).distance(shape) < 200])
            gate = nearest_points(shape.exterior, near)[0].coords[0] if not near.is_empty else shape.exterior.coords[0]
            G.fence(m, shape.buffer(-0.2, join_style="mitre"), 3.6, gap=gate, at=lambda x, y: np.full(np.shape(x), z))


def infield(m: Mesh, shape: Polygon, ground) -> None:
    """The red earth around the bases, laid over the grass in the corner where the two straight sides meet."""
    p = np.asarray(shape.simplify(6.0).exterior.coords)[:-1, :2]
    before, after = np.roll(p, 1, 0) - p, np.roll(p, -1, 0) - p
    lengths = np.minimum(np.hypot(*before.T), np.hypot(*after.T))
    home = p[int(np.argmax(lengths))]
    out = np.asarray(shape.centroid.coords[0]) - home
    middle = home + out / np.linalg.norm(out) * 19.0
    patch = Point(middle).buffer(21.0, quad_segs=8).intersection(shape.buffer(-3.0))
    ring = np.asarray(patch.segmentize(4.0).exterior.coords)[:-1, :2]
    v = np.r_[[[*middle, float(ground(*middle)) + 0.07]], np.c_[ring, np.asarray(ground(*ring.T), float) + 0.05]]
    n = len(ring)
    i = np.arange(n)
    m.add(v, np.c_[np.zeros(n, int), 1 + i, 1 + (i + 1) % n], "asphalt", EARTH, solid=False)


def _joints(m: Mesh, shape: Polygon, z: float, apart: float = 3.0) -> None:
    """The dark seams between the slabs of poured concrete."""
    west, south, east, north = shape.bounds
    for x in np.arange(west + apart, east - 0.5, apart):
        K.lid(m, box(x - 0.008, south, x + 0.008, north).intersection(shape), z + 0.004, "concrete", (0.07, 0.066, 0.06), solid=False)
    for y in np.arange(south + apart, north - 0.5, apart):
        K.lid(m, box(west, y - 0.008, east, y + 0.008).intersection(shape), z + 0.004, "concrete", (0.07, 0.066, 0.06), solid=False)


def _courts(m: Mesh, shape: Polygon, z: float, colour, size) -> None:
    """As many fields as fit into the outline, all lying the same way."""
    west, south, east, north = shape.bounds
    free, best = shape, []
    for w, d in (size, size[::-1]):  # first across, then along, in what is left
        for y in np.arange(south, north - d + 0.1, 1.0):
            for x in np.arange(west, east - w + 0.1, 1.0):
                spot = Polygon([(x, y), (x + w, y), (x + w, y + d), (x, y + d)])
                if free.contains(spot):
                    best.append((x + w / 2, y + d / 2, 0.0 if w > d else 90.0))
                    free = free.difference(spot.buffer(2.0, join_style="mitre"))
    for x, y, turn in best:
        court = G.Court(m, x, y, turn, z)
        if size == BASKET:
            G.play_basketball(court, colour, RED)
        else:
            G.play_tennis(court, colour)
    for x, y in _between([b[:2] for b in best]):
        _mast(m, x, y, z)


def _between(middles: list) -> list:
    """Where masts with lamps stand: half way between two neighbours."""
    found = []
    for i, a in enumerate(middles):
        for b in middles[i + 1:]:
            if np.hypot(a[0] - b[0], a[1] - b[1]) < 21.0:
                found.append(((a[0] + b[0]) / 2, (a[1] + b[1]) / 2))
    return found


def _mast(m: Mesh, x: float, y: float, z: float) -> None:
    """A steel pole with four lamps that look down on both sides."""
    m.lathe((x, y, z - 0.4), [(0.11, 0), (0.06, 9.4)], "painted_metal", P.STEEL, segments=8)
    m.box((x, y, z + 8.7), (1.9, 0.07, 0.07), "painted_metal", P.STEEL, solid=False)
    for dx in (-0.8, 0.8):
        for dy in (-0.22, 0.22):
            m.box((x + dx, y + dy, z + 8.78), (0.42, 0.34, 0.12), "painted_metal", P.STEEL, solid=False)
