"""Shared parts for the landmarks of the coast, the south and the science park of Hsinchu City."""

from __future__ import annotations

import numpy as np
from shapely.geometry import LineString, Point, Polygon, box
from shapely.geometry.polygon import orient

from ..mesh import Mesh

MAP = {"source": "OpenStreetMap", "license": "ODbL 1.0", "credit": "© OpenStreetMap contributors", "url": "https://www.openstreetmap.org/copyright"}
WHITE, PALE, GREY, DARK = (0.62, 0.62, 0.60), (0.48, 0.48, 0.46), (0.28, 0.28, 0.28), (0.07, 0.075, 0.08)
CONCRETE, STEEL, TIMBER, GLASS = (0.32, 0.31, 0.29), (0.34, 0.35, 0.36), (0.17, 0.11, 0.065), (0.05, 0.08, 0.09)


def named(features: list[dict], name: str, *kinds: str) -> list[dict]:
    """Features with exactly this name, of the given kinds if any are given."""
    return [f for f in features if f["tags"].get("name") == name and (not kinds or f["kind"] in kinds)]


def polygon(feature: dict) -> Polygon:
    shape = Polygon(feature["points"], feature.get("holes", ()))
    shape = shape if shape.is_valid else shape.buffer(0)
    return max(shape.geoms, key=lambda g: g.area) if shape.geom_type == "MultiPolygon" else shape


def near(frame, feature: dict, position, reach: float) -> bool:
    """Whether a feature lies within reach metres of (lat, lon). Names such as 'fishing harbour' occur more than once."""
    middle = np.mean(np.asarray(feature["points"], float)[:, :2], 0)
    return bool(np.hypot(*(middle - np.asarray(frame.to_local(*position)))) < reach)


def axes(shape: Polygon) -> tuple[np.ndarray, np.ndarray, np.ndarray, float, float]:
    """Middle, long direction, short direction, length and width of the tightest box around an outline."""
    ring = np.array(shape.minimum_rotated_rectangle.exterior.coords)[:4]
    a, b = ring[1] - ring[0], ring[2] - ring[1]
    if np.hypot(*a) < np.hypot(*b):
        a, b = b, a
    u = a / np.hypot(*a)
    u = u if u[0] > 0 or (u[0] == 0 and u[1] > 0) else -u
    return ring.mean(0), u, np.array([-u[1], u[0]]), float(np.hypot(*a)), float(np.hypot(*b))


def heading(direction) -> float:
    """Compass direction of a vector, in degrees."""
    return float(np.degrees(np.arctan2(direction[0], direction[1])))


def floor_of(ground, shape: Polygon) -> tuple[float, float]:
    """Median and lowest ground along an outline."""
    p = np.array([shape.exterior.interpolate(d).coords[0] for d in np.arange(0, shape.exterior.length, 2.0)])
    z = np.asarray(ground(p[:, 0], p[:, 1]), float)
    return float(np.median(z)), float(z.min())


def along(points, step: float) -> np.ndarray:
    """Evenly spaced points on a line, with both ends."""
    line = LineString(np.asarray(points, float)[:, :2])
    return np.array([line.interpolate(t, normalized=True).coords[0] for t in np.linspace(0, 1, max(2, int(round(line.length / step)) + 1))])


def sides(points) -> np.ndarray:
    """Unit vectors to the left of a line, one per point."""
    p = np.asarray(points, float)[:, :2]
    run = np.gradient(p, axis=0)
    run /= np.maximum(np.hypot(*run.T), 1e-9)[:, None]
    return np.c_[-run[:, 1], run[:, 0]]


def ribbon(mesh: Mesh, points, z, half: float, thick: float, surface: str, colour, under=None) -> None:
    """A deck with thickness that follows a line; z gives the height of its top at every point."""
    p, n, z = np.asarray(points, float)[:, :2], sides(points), np.broadcast_to(np.asarray(z, float), (len(points),))
    left, right = p + n * half, p - n * half
    i = np.arange(len(p) - 1)
    k = len(p)
    v = np.concatenate([np.c_[left, z], np.c_[right, z], np.c_[right, z - thick], np.c_[left, z - thick]])
    quads = lambda a, b: np.concatenate([np.c_[a + i, b + i, b + i + 1], np.c_[a + i, b + i + 1, a + i + 1]])
    mesh.add(v, quads(0, k), surface, colour)
    mesh.add(v, np.concatenate([quads(k, 2 * k), quads(2 * k, 3 * k), quads(3 * k, 0)]), surface, under or colour)
    for e, turn in ((0, 1), (k - 1, -1)):
        mesh.add(v[[e, k + e, 2 * k + e, 3 * k + e]], np.array([[0, 2, 1], [0, 3, 2]])[:, ::turn], surface, under or colour)


def railing(mesh: Mesh, points, z, colour, tall: float = 1.1, step: float = 2.0, bars: int = 2, surface: str = "painted_metal", thick: float = 0.05) -> None:
    """Posts and rails along a line; z is the height of the ground at every point."""
    p, z = np.asarray(points, float)[:, :2], np.broadcast_to(np.asarray(z, float), (len(points),))
    run = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(p, axis=0).T))])
    at = np.linspace(0, run[-1], max(2, int(round(run[-1] / step)) + 1))
    q = np.c_[np.interp(at, run, p[:, 0]), np.interp(at, run, p[:, 1]), np.interp(at, run, z)]
    for a in q:
        mesh.beam(a - (0, 0, 0.1), a + (0, 0, tall), thick, thick, surface, colour, solid=False)
    for a, b in zip(q[:-1], q[1:]):
        for h in np.linspace(tall, tall * 0.35, bars):
            mesh.beam(a + (0, 0, h), b + (0, 0, h), thick, thick * 0.9, surface, colour, solid=False)


def wave_roof(mesh: Mesh, shape: Polygon, origin, direction, height, thick: float, surface: str, colour, under=None, cell: float = 1.5) -> None:
    """A roof over any outline that curves in one direction. height(s) gives its top, s metres from origin along direction."""
    from shapely import constrained_delaunay_triangles

    u = np.asarray(direction, float) / np.hypot(*direction)
    n, origin = np.array([-u[1], u[0]]), np.asarray(origin, float)
    turned = lambda p: np.c_[(p - origin) @ u, (p - origin) @ n]
    back = lambda q: origin + q[:, :1] * u + q[:, 1:2] * n
    flat = orient(Polygon(turned(np.asarray(shape.exterior.coords)[:, :2])))
    low, _, high, _ = flat.bounds
    cuts = np.linspace(low, high, max(2, int(np.ceil((high - low) / cell)) + 1))
    for a, b in zip(cuts[:-1], cuts[1:]):
        slab = flat.intersection(box(a, flat.bounds[1] - 1, b, flat.bounds[3] + 1))
        for part in getattr(slab, "geoms", [slab]):
            if part.geom_type != "Polygon" or part.area < 1e-3:
                continue
            t = np.concatenate([np.asarray(orient(x).exterior.coords)[:3, :2] for x in constrained_delaunay_triangles(part).geoms])
            z, xy, order = height(t[:, 0]), back(t), np.arange(len(t)).reshape(-1, 3)
            mesh.add(np.c_[xy, z], order, surface, colour)
            mesh.add(np.c_[xy, z - thick], order[:, ::-1], surface, under or colour)
    ring = np.asarray(flat.exterior.coords)[:, :2]
    edge = np.concatenate([np.linspace(a, b, max(2, int(np.ceil(abs(b[0] - a[0]) / cell)) + 1))[:-1] for a, b in zip(ring[:-1], ring[1:])])
    edge = np.vstack([edge, edge[:1]])
    xy, z, i, k = back(edge), height(edge[:, 0]), np.arange(len(edge) - 1), len(edge)
    mesh.add(np.concatenate([np.c_[xy, z - thick], np.c_[xy, z]]), np.concatenate([np.c_[i, i + 1, i + 1 + k], np.c_[i, i + 1 + k, i + k]]), surface, under or colour)


def arch_wall(mesh: Mesh, at, half: float, foot: float, top: float, depth: float, openings, surface: str, colour, inner=None) -> None:
    """An upright slab with round-headed openings [(middle, half width, height of the crown)].

    at(a, d, z) turns metres along the wall, metres back from its face, and height into a position.
    """
    from shapely import constrained_delaunay_triangles

    face = box(-half, foot, half, top)
    for middle, r, crown in openings:
        q = np.linspace(0, np.pi, 17)
        face = face.difference(Polygon([(middle - r, foot - 1), (middle + r, foot - 1), *np.c_[middle + r * np.cos(q), crown - r + r * np.sin(q)]]))
    place = lambda p, d: np.array([at(a, d, z) for a, z in p])
    for part in getattr(face, "geoms", [face]):
        part = orient(part)
        t = np.concatenate([np.asarray(orient(x).exterior.coords)[:3, :2] for x in constrained_delaunay_triangles(part).geoms])
        order = np.arange(len(t)).reshape(-1, 3)
        mesh.add(place(t, 0.0), order, surface, colour)
        mesh.add(place(t, depth), order[:, ::-1], surface, colour)
        p = np.asarray(part.exterior.coords)[:, :2]
        for a, b in zip(p[:-1], p[1:]):
            inside = abs(a[0]) < half - 1e-6 or abs(b[0]) < half - 1e-6
            flat = abs(a[1] - b[1]) < 1e-9 and (abs(a[1] - top) < 1e-6 or abs(a[1] - foot) < 1e-6)
            mesh.quad(at(a[0], depth, a[1]), at(b[0], depth, b[1]), at(b[0], 0.0, b[1]), at(a[0], 0.0, a[1]), surface, inner if inner and inside and not flat else colour)


def stairs(mesh: Mesh, points, low: float, high: float, half: float, surface: str, colour, rise: float = 0.17) -> None:
    """Open steps along a line from its low end to its high end."""
    line = LineString(np.asarray(points, float)[:, :2])
    count = max(2, int(np.ceil((high - low) / rise)))
    cut = np.linspace(0, line.length, count + 1)
    p = np.array([line.interpolate(d).coords[0] for d in cut])
    n = sides(p)
    for i in range(count):
        z = low + (high - low) * (i + 1) / count
        ring = [p[i] + n[i] * half, p[i] - n[i] * half, p[i + 1] - n[i + 1] * half, p[i + 1] + n[i + 1] * half]
        mesh.prism([*ring, ring[0]], z - 0.32, z, surface, colour, bottom=True)


BED, QUAY = -3.5, 6.0  # depth of a harbour basin; width of its concrete edge, enough to hide the slope of the terrain grid behind it
HULLS = [(0.55, 0.56, 0.55), (0.10, 0.22, 0.38), (0.50, 0.52, 0.50), (0.09, 0.30, 0.28)]


def quays(basin: Polygon, ground) -> list[tuple[np.ndarray, np.ndarray, np.ndarray]]:
    """Sides of the basin with land behind them: both ends and the direction away from the water."""
    ring = np.asarray(basin.exterior.coords)[:, :2]
    ring = ring if basin.exterior.is_ccw else ring[::-1]
    result = []
    for a, b in zip(ring[:-1], ring[1:]):
        length = np.hypot(*(b - a))
        out = np.array([b[1] - a[1], a[0] - b[0]]) / length
        t = a + (b - a) * np.linspace(0.05, 0.95, 12)[:, None] + out * 12
        if length > 6 and np.median(ground(t[:, 0], t[:, 1])) > 1.5:
            result.append((a, b, out))
    return result


def quay_level(edges, ground) -> float:
    """The usual height of the land behind the quays."""
    spots = np.concatenate([a + (b - a) * np.linspace(0.05, 0.95, 20)[:, None] + out * 12 for a, b, out in edges])
    return round(float(np.median(ground(spots[:, 0], spots[:, 1]))), 2)


def quay_site(basin: Polygon, edges, level: float) -> list[dict]:
    """Level land behind the quays, and deep water up to them. Two rings only, because each one costs a pass over the whole terrain."""
    from shapely.ops import unary_union

    def around(wide: float, *more) -> list:
        whole = unary_union([basin, *(Polygon([a, b, b + out * wide, a + out * wide]).buffer(0.01) for a, b, out in edges), *more])
        whole = max(whole.geoms, key=lambda g: g.area) if whole.geom_type == "MultiPolygon" else whole
        return np.asarray(whole.exterior.coords)[:, :2].tolist()

    # The land fades out over 8 m. In front of the open mouth that would raise the sea bed, so the deep part reaches out there.
    mouth = [line.buffer(12, cap_style="flat") for line in _mouth(basin, edges)]
    return [{"ring": around(QUAY + 5), "height": level, "fade": 8.0}, {"ring": around(QUAY - 3, *mouth), "height": BED, "fade": 0.0}]


def _mouth(basin: Polygon, edges) -> list[LineString]:
    """Sides of the basin that have no quay."""
    key = lambda a, b: tuple(sorted([tuple(np.round(a, 3)), tuple(np.round(b, 3))]))
    known = {key(a, b) for a, b, _ in edges}
    ring = np.asarray(basin.exterior.coords)[:, :2]
    return [LineString([a, b]) for a, b in zip(ring[:-1], ring[1:]) if key(a, b) not in known]


def quay_walls(mesh: Mesh, basin: Polygon, edges, level: float, arms, seed: int, berths: float = 0.62) -> None:
    """Concrete edge, bollards, fenders and moored boats. arms is the area of the jetties, which boats keep clear of."""
    from shapely.ops import unary_union

    random = np.random.default_rng(seed)
    edge = unary_union([LineString([a, b]).buffer(QUAY, cap_style="square") for a, b, _ in edges]).difference(basin.buffer(-0.1))
    mouth = _mouth(basin, edges)
    edge = edge.difference(unary_union([line.buffer(QUAY * 0.9, cap_style="flat") for line in mouth])) if mouth else edge
    for part in getattr(edge, "geoms", [edge]):
        if part.area > 20:
            mesh.prism(part.exterior.coords, BED - 0.5, level + 0.06, "concrete", CONCRETE, holes=[h.coords for h in part.interiors])
    for a, b, out in edges:
        length = np.hypot(*(b - a))
        u, turn = (b - a) / length, heading(b - a) - 90
        for s in np.arange(8, length - 6, 16):
            mesh.lathe((*(a + u * s + out * 0.5), level + 0.06), [(0.18, 0), (0.15, 0.3), (0.26, 0.36), (0.26, 0.46), (0.0, 0.5)], "painted_metal", (0.42, 0.30, 0.03), segments=8)
            mesh.box((*(a + u * (s + 8) - out * 0.22), 0.4), (0.5, 0.25, level - 0.7), "painted_metal", DARK, heading=turn, solid=False)
        if length < 60:
            continue
        for s in np.arange(18, length - 18, 13):
            size = random.uniform(9, 15)
            spot = a + u * s - out * (size / 2 + 1.0)
            if random.random() < berths and basin.buffer(-3).contains(Point(spot)) and not arms.buffer(size / 2).contains(Point(spot)):
                boat(mesh, spot, out if random.random() < 0.7 else -out, size, HULLS[int(random.integers(len(HULLS)))])


def boat(mesh: Mesh, spot, direction, length: float, colour) -> None:
    """A small coastal fishing boat, afloat at the middle of the tide."""
    u = np.asarray(direction, float)
    n = np.array([-u[1], u[0]])
    w = length * 0.14
    sections = [(-0.5, 0.85, 1.0), (-0.2, 1.0, 1.0), (0.2, 0.95, 1.15), (0.38, 0.6, 1.5), (0.5, 0.06, 1.9)]
    rings = np.array([[(*(spot + u * length * t + n * w * s * side), z) for side, z in ((-0.7, -0.5), (0.7, -0.5), (1.0, h), (-1.0, h))] for t, s, h in sections])
    v, faces = rings.reshape(-1, 3), []
    for i in range(len(sections) - 1):
        for j in range(4):
            a, b = i * 4 + j, i * 4 + (j + 1) % 4
            faces += [[a, b, b + 4], [a, b + 4, a + 4]]
    mesh.add(v, faces + [[0, 2, 1], [0, 3, 2]], "painted_metal", colour)
    at = lambda t, side, z: (*(spot + u * length * t + n * side), z)
    turn = heading(u) - 90
    mesh.box(at(-0.18, 0, 0.9), (length * 0.26, w * 1.25, 1.9), "painted_metal", WHITE, heading=turn)
    mesh.box(at(-0.15, 0, 2.75), (length * 0.13, w, 1.3), "painted_metal", WHITE, heading=turn)
    mesh.box(at(-0.15, 0, 3.2), (length * 0.135, w * 1.02, 0.5), "glass", GLASS, heading=turn, solid=False)
    mesh.beam(at(-0.2, 0, 4.0), at(-0.2, 0, 6.6), 0.09, 0.09, "painted_metal", WHITE, solid=False)
    mesh.beam(at(0.3, 0, 1.2), at(0.3, 0, 4.4), 0.09, 0.09, "painted_metal", WHITE, solid=False)
