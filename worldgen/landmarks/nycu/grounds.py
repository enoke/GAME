"""The running track and the courts: coloured floors on level ground, with their lines."""

from __future__ import annotations

import numpy as np
from shapely.geometry import MultiPolygon, Point, Polygon, box

from ...mesh import Mesh
from . import parts as P

RED, GREEN, BLUE, LINE, EARTH = (0.17, 0.034, 0.022), (0.10, 0.23, 0.15), (0.035, 0.17, 0.36), (0.70, 0.70, 0.68), (0.25, 0.10, 0.06)
# Floor around the fields, colour of the fields, and the size of one field in metres. Read from aerial photos.
COURTS = {"籃球場A  &  排球場": (RED, GREEN, (15.0, 28.0)), "土木系籃球場": (RED, GREEN, (15.0, 28.0)), "網球場A": (GREEN, BLUE, (10.97, 23.77)), "網球場B": (GREEN, BLUE, (10.97, 23.77)),
          "網球場C": (GREEN, BLUE, (10.97, 23.77)), "溜冰場": (P.PALE, None, None)}
RAISED, LANE = 0.06, 1.22
FLOOR = "worldgen:floor"


def fields(features: list[dict]) -> dict[str, Polygon]:
    # The track is mapped as a ring. What lies inside it at both ends is red as well, so the hole is filled.
    return {f["tags"]["name"]: Polygon(P.area(f).exterior) for f in P.on_campus(features) if f["kind"] == "leisure" and f["shape"] == "area" and f["tags"].get("name") in {*COURTS, "操場", "足球場"}}


def pave(features: list[dict]) -> None:
    """The map paints every pitch as grass. A hard floor under the coloured ones keeps tufts from growing through them."""
    found = fields(features)
    hard = {name: shape for name, shape in found.items() if name in COURTS}
    if "操場" in found:
        # The painter of the ground fills holes in paved areas, so the ring around the pitch is laid in two halves.
        ring, (west, south, east, north) = found["操場"].difference(found.get("足球場", Polygon())), found["操場"].bounds
        middle = (west + east) / 2
        hard["操場"] = MultiPolygon([part for half in (box(west, south, middle, north), box(middle, south, east, north)) for part in getattr(ring.intersection(half), "geoms", [ring.intersection(half)]) if part.geom_type == "Polygon"])
    for name, shape in hard.items():
        if any(f["tags"].get(FLOOR) == name for f in features):
            continue
        for part in getattr(shape, "geoms", [shape]):
            features.append({"kind": "highway", "type": "service", "shape": "area", "points": [list(p[:2]) for p in part.exterior.coords], "holes": [], "tags": {"area": "yes", "surface": "asphalt", FLOOR: name}})


def height(shape: Polygon, ground) -> float:
    west, south, east, north = shape.bounds
    x, y = np.meshgrid(np.linspace(west + 4, east - 4, 12), np.linspace(south + 4, north - 4, 12))
    return float(np.median(ground(x.ravel(), y.ravel())))


def site(features: list[dict], ground) -> list[dict]:
    """A field is level, which terrain data with 20 m between its points does not show."""
    return [{"ring": np.asarray(s.buffer(2.0).exterior.coords)[:, :2].tolist(), "height": height(s, ground), "fade": 8.0} for n, s in fields(features).items() if n != "足球場"]


def _stripe(m: Mesh, shape: Polygon, z: float, wide: float = 0.08) -> None:
    """A painted line along the inside of an outline."""
    inner = P.shrink(shape, wide)
    if not inner.is_empty:
        m.prism(shape.exterior.coords, z - 0.005, z + 0.006, "plaster", LINE, holes=[inner.exterior.coords], solid=False)


def build(m: Mesh, features: list[dict], ground) -> None:
    found = fields(features)
    if "操場" in found:
        oval, z = found["操場"], height(found["操場"], ground) + RAISED
        grass = found.get("足球場", Polygon())
        for part in getattr(oval.difference(grass), "geoms", [oval.difference(grass)]):
            m.prism(part.exterior.coords, z - 0.6, z, "asphalt", RED, holes=[h.coords for h in part.interiors])
        for lane in range(9):
            _stripe(m, P.shrink(oval, 0.15 + lane * LANE), z)
    for f in P.on_campus(features):
        if f["kind"] == "leisure" and f["shape"] == "area" and f["tags"].get("name") == "棒壘球場":
            infield(m, P.area(f), ground)
    for name, (floor, field, size) in COURTS.items():
        if name not in found:
            continue
        shape, z = found[name], height(found[name], ground) + RAISED
        m.prism(shape.exterior.coords, z - 0.8, z, "asphalt", floor)
        if field:
            _courts(m, P.shrink(shape, 1.0), z, field, size, "籃球" in name)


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


def _courts(m: Mesh, shape: Polygon, z: float, colour, size, hoops: bool) -> None:
    """As many fields as fit into the outline, all lying the same way."""
    west, south, east, north = shape.bounds
    free, best = shape, []
    for w, d in (size, size[::-1]):  # first across, then along, in what is left
        for y in np.arange(south, north - d + 0.1, 1.0):
            for x in np.arange(west, east - w + 0.1, 1.0):
                spot = Polygon([(x, y), (x + w, y), (x + w, y + d), (x, y + d)])
                if free.contains(spot):
                    best.append((x, y, w, d))
                    free = free.difference(spot.buffer(2.0, join_style="mitre"))
    for x, y, w, d in best:
        ring = Polygon([(x, y), (x + w, y), (x + w, y + d), (x, y + d)])
        m.prism(ring.exterior.coords, z - 0.01, z + 0.035, "asphalt", colour)
        _stripe(m, ring, z + 0.045, 0.06)
        long = np.array([1.0, 0.0]) if w > d else np.array([0.0, 1.0])
        middle, cross = np.array([x + w / 2, y + d / 2]), np.array([-long[1], long[0]])
        half, side = max(w, d) / 2, min(w, d) / 2
        m.beam([*(middle - cross * side), z + 0.045], [*(middle + cross * side), z + 0.045], 0.06, 0.012, "plaster", LINE, solid=False)
        if hoops:
            for end in (-1, 1):
                post, board = middle + long * end * (half + 0.9), middle + long * end * (half - 1.2)
                m.lathe((*post, z - 0.3), [(0.09, 0), (0.09, 3.3)], "painted_metal", P.STEEL, segments=8)
                m.beam([*post, z + 3.0], [*board, z + 3.3], 0.1, 0.1, "painted_metal", P.STEEL, solid=False)
                m.beam([*(board - cross * 0.9), z + 3.4], [*(board + cross * 0.9), z + 3.4], 0.05, 1.05, "painted_metal", P.WHITE, solid=False)
        else:
            for t in (-1, 1):
                m.lathe((*(middle + cross * t * (side + 0.9)), z - 0.3), [(0.05, 0), (0.05, 1.37)], "painted_metal", P.STEEL, segments=8)
            m.beam([*(middle - cross * (side + 0.9)), z + 0.52], [*(middle + cross * (side + 0.9)), z + 0.52], 0.02, 0.95, "painted_metal", P.DARK, solid=False)
