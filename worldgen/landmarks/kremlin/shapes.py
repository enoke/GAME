"""Shapes that the Kremlin repeats: merlons, tents, belfries, onion domes, crosses and stars.

Outlines run counter-clockwise. An upright side is described by its two foot points a and b with
the outside on the right hand of a -> b, so that a stands on the left for someone in front of it.
"""

from __future__ import annotations

from functools import lru_cache

import numpy as np
from shapely import constrained_delaunay_triangles
from shapely.errors import GEOSException
from shapely.geometry import Polygon
from shapely.geometry.polygon import orient
from shapely.ops import unary_union

from ...mesh import Mesh

# Linear reflectance.
BRICK, BRICK_DARK = (0.34, 0.105, 0.060), (0.25, 0.076, 0.046)
WHITE, STONE = (0.68, 0.66, 0.60), (0.52, 0.50, 0.44)
YELLOW, CREAM = (0.62, 0.41, 0.13), (0.66, 0.56, 0.36)
GREEN, GREEN_PALE, GREEN_LIGHT = (0.022, 0.085, 0.052), (0.16, 0.36, 0.25), (0.13, 0.24, 0.10)
RIB, DARK, GOLD, RUBY = (0.50, 0.43, 0.22), (0.012, 0.013, 0.015), (0.83, 0.56, 0.16), (0.55, 0.012, 0.02)
ROOF_GREEN, ROOF_GREY = (0.09, 0.26, 0.17), (0.24, 0.25, 0.26)


class Model(Mesh):
    """A mesh whose parts are given in metres around the reference point of the plan."""

    def __init__(self, east: float = 0.0, north: float = 0.0):
        super().__init__()
        self.shift = np.array([east, north, 0.0])

    def add(self, vertices, faces, surface, colour=(0.5, 0.5, 0.5), **options):
        super().add(np.asarray(vertices, float).reshape(-1, 3) + self.shift, faces, surface, colour, **options)

    def stamp(self, template: Mesh, origins, directions, scale=1.0) -> None:
        """Put copies of a small model at every origin, with its x axis turned to the direction."""
        o, u = np.asarray(origins, float).reshape(-1, 3), np.asarray(directions, float).reshape(-1, 2)
        if not len(o):
            return
        turn = np.zeros((len(o), 3, 3))
        turn[:, 0, 0], turn[:, 0, 1], turn[:, 1, 0], turn[:, 1, 1], turn[:, 2, 2] = u[:, 0], -u[:, 1], u[:, 1], u[:, 0], 1
        grow = np.broadcast_to(np.asarray(scale, float), (len(o),))
        for key, parts in template.groups.items():
            v, n, uv = (np.concatenate([p[i] for p in parts]) for i in range(3))
            place = np.einsum("kij,vj->kvi", turn, v) * grow[:, None, None] + (o + self.shift)[:, None]
            self.groups.setdefault(key, []).append((place.reshape(-1, 3), np.einsum("kij,vj->kvi", turn, n).reshape(-1, 3), np.tile(uv, (len(o), 1))))


def rect(centre, w: float, d: float, angle: float) -> np.ndarray:
    """Outline w long in the direction of angle (degrees from east) and d deep. Side 0 is the right-hand side of that direction."""
    a = np.radians(angle)
    u, v = np.array([np.cos(a), np.sin(a)]), np.array([-np.sin(a), np.cos(a)])
    return np.array([np.asarray(centre[:2], float) + u * x * w / 2 + v * y * d / 2 for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))])


def regular(centre, across: float, sides: int, angle: float = 0.0) -> np.ndarray:
    """Regular outline, measured across its flat sides. One side faces the direction of angle."""
    a = np.radians(angle) + np.pi / sides * (2 * np.arange(sides) + 1)
    return np.asarray(centre[:2], float) + across / 2 / np.cos(np.pi / sides) * np.c_[np.cos(a), np.sin(a)]


def grow(ring, out: float) -> np.ndarray:
    """The outline moved outwards (or inwards when negative), corner by corner, for convex outlines."""
    p = np.asarray(ring, float)
    e = np.roll(p, -1, 0) - p
    e /= np.linalg.norm(e, axis=1, keepdims=True)
    n = np.c_[e[:, 1], -e[:, 0]]
    before = np.roll(n, 1, 0)
    return p + (n + before) * out / (1 + (n * before).sum(1))[:, None]


def scaled(ring, factor) -> np.ndarray:
    p = np.asarray(ring, float)
    c = p.mean(0)
    return c + (p - c) * factor


@lru_cache(4096)
def _cut(wkb: bytes):
    from shapely import from_wkb
    shape = orient(from_wkb(wkb))
    try:
        pieces = constrained_delaunay_triangles(shape).geoms
    except GEOSException:  # an opening touches the border
        shape = shape.buffer(-0.002, join_style="mitre")
        shape = orient(shape if shape.geom_type == "Polygon" else max(shape.geoms, key=lambda g: g.area))
        pieces = constrained_delaunay_triangles(shape).geoms
    triangles = [np.asarray(orient(t).exterior.coords)[:3, :2] for t in pieces]
    return np.concatenate(triangles), [np.asarray(line.coords)[:, :2] for line in (shape.exterior, *shape.interiors)]


def cut(shape: Polygon):
    """Triangles and border lines of a flat shape."""
    return _cut(shape.wkb)


def panel(m: Mesh, a, b, z: float, shape: Polygon, depth: float, surface: str, colour, edge=None, back: bool = True, out: float = 0.0, front=True, **options) -> None:
    """An upright slab with any outline. The shape is given in metres along a -> b and above z."""
    a, b = np.asarray(a, float)[:2], np.asarray(b, float)[:2]
    u = (b - a) / np.linalg.norm(b - a)
    n = np.array([u[1], -u[0]])
    a = a + n * out
    flat, lines = cut(shape)
    place = lambda p, into: np.c_[a + p[:, :1] * u - n * into, z + p[:, 1]]
    order = np.arange(len(flat)).reshape(-1, 3)
    if front:
        m.add(place(flat, 0), order, surface, colour, **options)
    if back:
        m.add(place(flat, depth), order[:, ::-1], surface, colour, **options)
    if depth > 0:
        rim_surface, rim_colour = edge or (surface, colour)
        for line in lines:
            p, q = line[:-1], line[1:]
            i, k = np.arange(len(p)), len(p)
            v = np.concatenate([place(p, 0), place(q, 0), place(q, depth), place(p, depth)])
            m.add(v, np.concatenate([np.c_[i, i + 2 * k, i + k], np.c_[i, i + 3 * k, i + 2 * k]]), rim_surface, rim_colour, **options)


def arch(x: float, sill: float, w: float, h: float, segments: int = 8, pointed: float = 0.0) -> Polygon:
    """An opening around x with a round top (or an ogee when pointed), h high in all."""
    t = np.linspace(0, np.pi, segments + 1)
    r = w / 2
    rise = min(r, h * 0.7)
    top = np.c_[x + r * np.cos(t), sill + h - rise + rise * np.sin(t)]
    if pointed:
        top[:, 1] += pointed * np.maximum(0, 1 - np.abs(np.cos(t)) * 2.2) * r
    return Polygon([(x - r, sill), (x + r, sill), *top])


def box_shape(x0, z0, x1, z1) -> Polygon:
    return Polygon([(x0, z0), (x1, z0), (x1, z1), (x0, z1)])


def spread(length: float, count: int, margin: float = 0.0) -> np.ndarray:
    return margin + (length - 2 * margin) * (np.arange(count) + 0.5) / count


def sides(ring):
    p = np.asarray(ring, float)
    return zip(p, np.roll(p, -1, 0))


def walls(m: Mesh, ring, z0: float, z1: float, surface: str, colour, **options) -> None:
    for a, b in sides(ring):
        m.quad((*a, z0), (*b, z0), (*b, z1), (*a, z1), surface, colour, **options)


def lid(m: Mesh, ring, z: float, surface: str, colour, up: bool = True, **options) -> None:
    flat, _ = cut(Polygon(ring))
    order = np.arange(len(flat)).reshape(-1, 3)
    m.add(np.c_[flat, np.full(len(flat), z)], order if up else order[:, ::-1], surface, colour, **options)


def band(m: Mesh, ring, z: float, h: float, out: float, surface="stone", colour=WHITE, **options) -> None:
    """A moulding that runs around the outline."""
    wide = grow(ring, out)
    walls(m, wide, z, z + h, surface, colour, **options)
    lid(m, wide, z + h, surface, colour, **options)
    lid(m, wide, z, surface, colour, up=False, **options)


def loft(m: Mesh, ring, profile, surface: str, colour, smooth: bool = False, close: bool = True, **options) -> None:
    """Skin through scaled copies of an outline: profile = [(scale, z), ...] from bottom to top."""
    p = np.asarray(ring, float)
    c, n = p.mean(0), len(p)
    rows = [np.c_[c + (p - c) * s, np.full(n, z)] for s, z in profile]
    v = np.concatenate(rows)
    i = np.arange(n)
    j = np.roll(i, -1)
    faces = np.concatenate([np.concatenate([np.c_[i + r * n, j + r * n, j + r * n + n], np.c_[i + r * n, j + r * n + n, i + r * n + n]]) for r in range(len(rows) - 1)])
    m.add(v, faces, surface, colour, smooth=smooth, **options)
    if close and profile[-1][0] > 0.02:
        lid(m, rows[-1][:, :2], profile[-1][1], surface, colour, **options)


def openings(length: float, count: int, w: float, h: float, sill: float, margin: float = 0.0, segments: int = 8, pointed: float = 0.0) -> list[Polygon]:
    return [arch(x, sill, w, h, segments, pointed) for x in spread(length, count, margin)]


def storey(m: Mesh, ring, z0: float, z1: float, count, w: float, h: float, sill: float, surface="brick", colour=BRICK, thick: float = 0.5, open_=True, trim=None, margin: float = 0.0, pointed: float = 0.0, back=None, segments: int = 8) -> None:
    """Walls with rows of arches. count is a number or a function of the length of the side."""
    for a, b in sides(ring):
        length = float(np.linalg.norm(b - a))
        number = count(length) if callable(count) else count
        wide = min(w, (length - 2 * margin) / max(number, 1) * 0.82)
        high = min(h, z1 - z0 - sill - 0.12 - pointed * wide / 2)
        holes = openings(length, number, wide, high, sill, margin, segments, pointed) if number else []
        shape = box_shape(0, 0, length, z1 - z0)
        body = Polygon(shape.exterior.coords, [g.exterior.coords[::-1] for g in holes]) if sill > 0 else shape.difference(unary_union(holes))
        panel(m, a, b, z0, body, thick, surface, colour, back=open_ if back is None else back)
        for g in holes:
            if not open_:
                panel(m, a, b, z0, g, 0, "glass", DARK, back=False, out=-min(thick, 0.35))
            if trim:
                wide = Polygon(g.buffer(trim[2], join_style="mitre").intersection(box_shape(0, g.bounds[1], length, z1 - z0)).exterior.coords, [g.exterior.coords[::-1]])
                panel(m, a, b, z0, wide, 0.12, trim[0], trim[1], back=False, out=0.1)


def swallowtail(w: float, h: float) -> Polygon:
    """The Kremlin merlon: two horns with a notch between them."""
    half = [(0.5, 0), (0.5, 0.74), (0.45, 0.90), (0.33, 1.0), (0.2, 0.97), (0.10, 0.84)]
    return Polygon([(x * w, z * h) for x, z in half] + [(0, 0.70 * h)] + [(-x * w, z * h) for x, z in half[::-1]])


@lru_cache(64)
def merlon(w: float, h: float, thick: float, colour=BRICK) -> Mesh:
    m = Mesh()
    panel(m, (0, 0), (1, 0), 0, swallowtail(w, h), thick, "brick", colour, edge=("stone", (0.42, 0.33, 0.27)))
    return m


def merlons(m: Model, line, z, w: float = 1.45, h: float = 2.2, thick: float = 0.7, gap: float = 0.62, colour=BRICK, closed: bool = False, out: float = 0.0) -> int:
    """A row of merlons whose outer face follows the line. z is one height or one per point of the line."""
    p = np.asarray(line, float)
    z = np.broadcast_to(np.asarray(z, float), (len(p),))
    if closed:
        p, z = np.concatenate([p, p[:1]]), np.concatenate([z, z[:1]])
    origins, directions = [], []
    for a, b, za, zb in zip(p[:-1], p[1:], z[:-1], z[1:]):
        length = float(np.linalg.norm(b - a))
        count = int((length + gap * 0.5) // (w + gap))
        if not count:
            continue
        u = (b - a) / length
        for s in spread(length, count):
            origins.append((*(a + u * s + np.array([u[1], -u[0]]) * out), za + (zb - za) * s / length))
            directions.append(u)
    m.stamp(merlon(round(w, 3), round(h, 3), round(thick, 3), colour), origins, directions)
    return len(origins)


@lru_cache(64)
def corbel(w: float, h: float, out: float, colour) -> Mesh:
    m = Mesh()
    y = -out
    v = [(-w / 2, 0, 0), (w / 2, 0, 0), (w / 2, y, h * 0.55), (-w / 2, y, h * 0.55), (w / 2, y, h), (-w / 2, y, h), (w / 2, 0, h), (-w / 2, 0, h)]
    m.add(v, [[0, 1, 2], [0, 2, 3], [3, 2, 4], [3, 4, 5], [1, 6, 4], [1, 4, 2], [0, 3, 5], [0, 5, 7]], "brick", colour)
    return m


def parapet(m: Model, ring, z: float, out: float = 0.55, corbels: float = 1.3, h: float = 1.6, teeth: float = 1.3, colour=BRICK, trim=WHITE, thick: float = 0.5, w: float = 1.15, gap: float = 0.5) -> float:
    """Machicolation: corbels, a wall that stands out on them and merlons. Returns the height of the walkway."""
    ring = np.asarray(ring, float)
    origins, directions = [], []
    for a, b in sides(ring):
        length = float(np.linalg.norm(b - a))
        for s in spread(length, max(1, round(length / 0.95))):
            origins.append((*(a + (b - a) * s / length), z))
            directions.append((b - a) / length)
    m.stamp(corbel(0.42, corbels, out, colour), origins, directions)
    wide = grow(ring, out)
    walls(m, ring, z, z + corbels, "brick", colour)
    lid(m, wide, z + corbels, "brick", colour, up=False)
    walls(m, wide, z + corbels, z + corbels + h, "brick", colour)
    inner = grow(wide, -thick)
    walls(m, inner[::-1], z + corbels, z + corbels + h, "brick", colour)
    if teeth:
        for a, b, c, d in zip(wide, np.roll(wide, -1, 0), np.roll(inner, -1, 0), inner):
            m.quad(*[(*p, z + corbels + h) for p in (a, b, c, d)], "stone", trim)
        merlons(m, wide, z + corbels + h, w, teeth, thick, gap, colour, closed=True)
    else:
        band(m, wide, z + corbels + h, 0.18, 0.08, "stone", trim)
    lid(m, inner, z + corbels + 0.02, "stone", STONE)
    return z + corbels


def dormer(m: Mesh, centre, u, z: float, w: float, h: float, depth: float, roof=ROOF_GREEN, colour=BRICK) -> None:
    """A small gabled window on a sloping roof. centre is the foot of its front."""
    u = np.asarray(u, float)
    a, b = np.asarray(centre[:2]) - u * w / 2, np.asarray(centre[:2]) + u * w / 2
    rise = w * 0.75
    front = Polygon([(0, 0), (w, 0), (w, h), (w / 2, h + rise), (0, h)])
    hole = arch(w / 2, 0.15 * h, w * 0.48, h * 0.85, 6)
    panel(m, a, b, z, Polygon(front.exterior.coords, [hole.exterior.coords[::-1]]), depth, "brick", colour, back=False)
    panel(m, a, b, z, hole, 0, "glass", DARK, back=False, out=-0.25)
    n = np.array([u[1], -u[0]]) * 0.15
    into = -np.array([u[1], -u[0]]) * depth
    ridge = np.asarray(centre[:2])
    for side in (-1, 1):
        low = ridge + side * u * (w / 2 + 0.18)
        p = [(*(low + n), z + h - 0.16), (*(ridge + n), z + h + rise + 0.1), (*(ridge + into), z + h + rise + 0.1), (*(low + into), z + h - 0.16)]
        m.quad(*p, "roof_metal", roof)
        m.quad(*p[::-1], "roof_metal", roof)


def tent(m: Mesh, ring, z0: float, z1: float, top: float = 0.0, colour=GREEN, rib=RIB, surface="roof_tiles", dormers: int = 0, dormer_size=(1.0, 1.3), dormer_at: float = 0.2, eaves: float = 0.35, middle: bool = True) -> None:
    """A tiled roof that narrows to the fraction top, with yellow ribs along its edges."""
    ring = np.asarray(ring, float)
    wide = grow(ring, eaves)
    c = ring.mean(0)
    band(m, ring, z0 - 0.32, 0.32, eaves * 0.8, "stone", WHITE)
    high = c + (ring - c) * max(top, 0.012)
    v = np.concatenate([np.c_[wide, np.full(len(ring), z0)], np.c_[high, np.full(len(ring), z1)]])
    i = np.arange(len(ring))
    j, k = np.roll(i, -1), len(ring)
    m.add(v, np.concatenate([np.c_[i, j, j + k], np.c_[i, j + k, i + k]]), surface, colour)
    if rib:
        for p, q in zip(wide, high):
            m.beam((*p, z0), (*q, z1), 0.22, 0.22, "stone", rib, solid=False)
        if middle and len(ring) <= 4:
            for (a, b), (d, e) in zip(sides(wide), sides(high)):
                m.beam((*(a + b) / 2, z0), (*(d + e) / 2, z1), 0.14, 0.14, "stone", rib, solid=False)
    for a, b in sides(wide) if dormers else ():
        length = float(np.linalg.norm(b - a))
        u = (b - a) / length
        inward = np.array([-u[1], u[0]])
        apothem = abs(float((a - c) @ inward))
        run = apothem * (1 - max(top, 0.012)) / (z1 - z0)
        w, h = dormer_size
        z = z0 + (z1 - z0) * dormer_at
        for s in spread(length, dormers, length * 0.16):
            foot = a + u * s + inward * (z - z0) * run
            dormer(m, foot, u, z, w, h, run * (h + w) + 0.3)


def ball(m: Mesh, centre, z: float, r: float, surface="gold", colour=GOLD, segments: int = 12) -> None:
    t = np.linspace(-np.pi / 2, np.pi / 2, 7)
    m.lathe((*centre[:2], z + r), np.c_[r * np.cos(t), r * np.sin(t)], surface, colour, segments, solid=False)


def vane(m: Mesh, centre, z: float, h: float, heading: float = 20.0) -> None:
    """Gilded ball, pole and flag."""
    c = np.asarray(centre[:2], float)
    m.lathe((*c, z - 0.3), [(0.30, 0), (0.10, 0.9), (0.06, h * 0.9)], "gold", GOLD, 8, solid=False)
    ball(m, c, z + h * 0.18, 0.26)
    u = np.array([np.cos(np.radians(heading)), np.sin(np.radians(heading))])
    flag = Polygon([(0, 0), (1.5, 0.05), (1.15, 0.38), (1.5, 0.72), (0, 0.8)])
    panel(m, c, c + u, z + h * 0.62, flag, 0.05, "gold", GOLD, solid=False)
    m.box((*c, z + h * 0.85), (0.09, 0.09, h * 0.15), "gold", GOLD, solid=False)


def star(m: Mesh, centre, z: float, span: float, angle: float) -> None:
    """A ruby star with golden edges that turns its faces to the direction of angle. z is its middle."""
    c = np.array([*centre[:2], z], float)
    a = np.radians(angle)
    n, u = np.array([np.cos(a), np.sin(a), 0]), np.array([-np.sin(a), np.cos(a), 0])
    r = span / 2 / np.cos(np.radians(18))
    turn = np.radians(90) + np.arange(10) * np.pi / 5
    reach = np.where(np.arange(10) % 2 == 0, r, r * 0.42)[:, None]
    rim = c + reach * (np.cos(turn)[:, None] * u + np.sin(turn)[:, None] * np.array([0, 0, 1.0]))
    i = np.arange(10)
    j = np.roll(i, -1)
    m.add(np.concatenate([rim, [c + n * span * 0.13]]), np.c_[i, j, np.full(10, 10)], "lamp", RUBY, solid=False)
    m.add(np.concatenate([rim, [c - n * span * 0.13]]), np.c_[j, i, np.full(10, 10)], "lamp", RUBY, solid=False)
    for p, q in zip(rim, np.roll(rim, -1, 0)):
        m.beam(p, q, 0.09, 0.09, "gold", GOLD, solid=False)
    m.lathe((c[0], c[1], z - r * 0.81 - span * 0.42), [(0.42, 0), (0.22, span * 0.2), (0.16, span * 0.45)], "gold", GOLD, 8, solid=False)


def cross(m: Mesh, centre, z: float, h: float, angle: float = 0.0) -> None:
    """A gilded Orthodox cross on a ball. Its bars run along the direction of angle."""
    c = np.asarray(centre[:2], float)
    u = np.array([np.cos(np.radians(angle)), np.sin(np.radians(angle))])
    t = max(0.05, h * 0.035)
    ball(m, c, z - h * 0.06, h * 0.085, segments=10)
    m.beam((*c, z), (*c, z + h), t, t, "gold", GOLD, solid=False)
    for at, wide, tilt in ((0.86, 0.13, 0), (0.70, 0.30, 0), (0.42, 0.17, 0.06)):
        m.beam((*(c - u * wide * h), z + (at + tilt) * h), (*(c + u * wide * h), z + (at - tilt) * h), t, t, "gold", GOLD, solid=False)


ONION = np.array([(0.80, 0.0), (0.93, 0.07), (1.0, 0.18), (0.99, 0.28), (0.90, 0.40), (0.73, 0.52), (0.52, 0.63), (0.33, 0.73), (0.18, 0.83), (0.08, 0.92), (0.03, 1.0)])
HELMET = np.array([(0.98, 0.0), (1.0, 0.10), (0.97, 0.25), (0.88, 0.42), (0.72, 0.58), (0.50, 0.73), (0.28, 0.85), (0.11, 0.94), (0.03, 1.0)])


def onion(m: Mesh, centre, z: float, r: float, h: float, surface="gold", colour=GOLD, segments: int = 24, profile=ONION, crossed: float = 0.0, angle: float = 0.0) -> None:
    m.lathe((*centre[:2], z), np.c_[profile[:, 0] * r, profile[:, 1] * h], surface, colour, segments, solid=False)
    if crossed:
        cross(m, centre, z + h, crossed, angle)


def drum(m: Mesh, centre, r: float, z0: float, z1: float, colour=WHITE, windows: int = 8, surface="plaster", segments: int = 24, glass: float = 0.55) -> None:
    """A round tower under a dome, with narrow windows and an arcaded band."""
    m.lathe((*centre[:2], 0), [(r, z0), (r, z1)], surface, colour, segments)
    h = z1 - z0
    m.lathe((*centre[:2], z1 - h * 0.08), [(r, 0), (r * 1.06, h * 0.02), (r * 1.06, h * 0.08), (r * 0.9, h * 0.081)], "stone", colour, segments)
    m.lathe((*centre[:2], z0), [(r * 1.05, 0), (r * 1.05, h * 0.07), (r, h * 0.08)], "stone", colour, segments)
    for a in np.arange(windows) * 2 * np.pi / max(windows, 1):
        n, u = np.array([np.cos(a), np.sin(a)]), np.array([-np.sin(a), np.cos(a)])
        w = min(r * 0.26, 0.8)
        # The outside is on the right of a -> b, so the side runs against the turning direction seen from above.
        p = np.asarray(centre[:2]) + n * (r * 1.005)
        shape = arch(0, h * 0.2, w, h * glass, 6)
        panel(m, p, p + u, z0, shape, 0, "glass", DARK, back=False, out=0.03)
        frame = Polygon(arch(0, h * 0.2 - w * 0.2, w * 1.5, h * glass + w * 0.45, 6).exterior.coords, [shape.exterior.coords[::-1]])
        panel(m, p, p + u, z0, frame, 0.15, "stone", colour, back=False, out=0.1)
