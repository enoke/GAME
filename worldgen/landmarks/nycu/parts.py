"""What the campus models share: finding things on the map, faces of a building, blocks with storeys."""

from __future__ import annotations

import numpy as np
from shapely.geometry import Point, Polygon
from shapely.geometry.polygon import orient

from ...mesh import Mesh
from ..nthu import kit as K

UNIVERSITY = "國立陽明交通大學"
BAY, ROW = 2.8, 3.3  # window module of the facade texture in metres
# Linear reflectance, estimated from photos.
TAN, CREAM, WHITE = (0.44, 0.37, 0.29), (0.56, 0.51, 0.42), (0.66, 0.66, 0.63)
GREY, DARK, PALE = (0.27, 0.28, 0.29), (0.035, 0.040, 0.046), (0.50, 0.49, 0.46)
ROOF, GLASS, STEEL = (0.20, 0.19, 0.18), (0.05, 0.075, 0.085), (0.33, 0.34, 0.35)


def area(feature: dict) -> Polygon:
    shape = Polygon(feature["points"], feature.get("holes", ())).buffer(0)
    return max(shape.geoms, key=lambda g: g.area) if shape.geom_type == "MultiPolygon" else shape


def campus(features: list[dict]) -> Polygon | None:
    """The outline of the campus. The university has others, so the largest one counts."""
    found = [area(f) for f in features if f["shape"] == "area" and f["type"] == "university" and f["tags"].get("name") == UNIVERSITY and f["kind"] == "amenity"]
    return max(found, key=lambda s: s.area, default=None)


def on_campus(features: list[dict]) -> list[dict]:
    """Features that belong to the campus. Schools nearby use the same names, such as 體育館."""
    outline = campus(features)
    if outline is None:
        return []
    middle = lambda f: area(f).representative_point() if f["shape"] == "area" and len(f["points"]) > 3 and not area(f).is_empty else Point(np.mean(np.reshape(f["points"], (-1, 2)), 0))
    return [f for f in features if outline.buffer(12).contains(middle(f))]


class Face:
    """One upright side of a building: s metres along it, out metres in front of it, z up."""

    def __init__(self, a, b):
        self.a, b = np.asarray(a, float)[:2], np.asarray(b, float)[:2]
        self.length = float(np.linalg.norm(b - self.a))
        self.u = (b - self.a) / self.length
        self.n = np.array([self.u[1], -self.u[0]])
        self.heading = float(np.degrees(np.arctan2(self.n[0], self.n[1])))

    def at(self, s: float, out: float = 0.0, z: float | None = None) -> np.ndarray:
        p = self.a + self.u * s + self.n * out
        return p if z is None else np.array([*p, z])

    def ring(self, s0: float, s1: float, out0: float, out1: float) -> np.ndarray:
        """Outline of a block in front of the face, or inside it for negative out."""
        return np.array([self.at(s0, out0), self.at(s0, out1), self.at(s1, out1), self.at(s1, out0)])

    def box(self, m: Mesh, s0, s1, out0, out1, z0, z1, surface, colour, **options) -> None:
        m.prism(self.ring(s0, s1, out0, out1), z0, z1, surface, colour, bottom=True, **options)

    def trim(self, m: Mesh, s0, s1, out, z0, z1, colour=STEEL, surface="painted_metal") -> None:
        """Front only, for flush metalwork and the dark seams between panels."""
        m.quad(self.at(s0, out, z0), self.at(s1, out, z0), self.at(s1, out, z1), self.at(s0, out, z1), surface, colour, solid=False)

    def rail(self, m: Mesh, start, end, out, z, high=0.96, spacing=1.8) -> None:
        """Square steel rails on a parapet or landing."""
        for h in (high * 0.53, high):
            m.beam(self.at(start, out, z + h), self.at(end, out, z + h), 0.055, 0.055, "painted_metal", STEEL, solid=False)
        for s in np.linspace(start, end, max(2, round((end - start) / spacing) + 1)):
            m.beam(self.at(s, out, z), self.at(s, out, z + high), 0.045, 0.045, "painted_metal", STEEL, solid=False)


def cooling(m: Mesh, face: Face, s: float, out: float, z: float, size: float = 1.0) -> None:
    """A roof condenser with a louvred intake and a dark fan well."""
    a, b = s - 1.4 * size, s + 1.4 * size
    face.box(m, a, b, out - 2 * size, out, z, z + 1.6 * size, "painted_metal", PALE)
    if getattr(m, "far", False):
        return
    for i in range(6):
        low = z + (0.25 + 0.19 * i) * size
        face.trim(m, a + 0.12, b - 0.12, out + 0.015, low, low + 0.11 * size, DARK)
    m.lathe(face.at(s, out - size, z + 1.6 * size), [(r * size, h * size) for r, h in ((0.89, 0), (0.77, 0.25), (0.65, 0.25), (0.65, 0.04))], "painted_metal", STEEL, segments=10, solid=False)
    K.lid(m, K.circle(*face.at(s, out - size), 0.66 * size, 10), z + 1.65 * size, "painted_metal", DARK, solid=False)


def faces(shape: Polygon) -> list[Face]:
    """Sides of an outline, the outside in front, longest first."""
    p = np.asarray(orient(shape.simplify(0.2)).exterior.coords)[:, :2]
    return sorted((Face(a, b) for a, b in zip(p[:-1], p[1:])), key=lambda f: -f.length)


def levels(m: K.Campus, shape: Polygon, ground) -> tuple[float, float]:
    """Usual height of the terrain at the outline, and a depth that is under the ground everywhere."""
    z = np.asarray(ground(*np.asarray(shape.segmentize(3.0).exterior.coords)[:, :2].T), float)
    return K.level(m, shape), float(z.min()) - 1.5


def windows(m: K.Campus, shape: Polygon, rows, depth: float, pane: float = 3.7, end: float = 0.8, post: float = 0.24) -> None:
    """Tell the rooms of strips of glass between two heights that run around an outline, with a post every few metres to end a wall at."""
    ring = K.corners(shape, 0.2)
    for a, b in zip(ring, np.roll(ring, -1, 0)):
        length = float(np.hypot(*(b - a)))
        if length > 2 * end + 0.8:
            at = np.linspace(end, length - end, max(1, round((length - 2 * end) / pane)) + 1)
            K.windows(m, a, b, [(s0 + post / 2, s1 - post / 2, low, high) for low, high in rows for s0, s1 in zip(at[:-1], at[1:])], depth)


def shrink(shape: Polygon, by: float) -> Polygon:
    inner = shape.buffer(-by, join_style="mitre")
    return max(inner.geoms, key=lambda g: g.area) if inner.geom_type == "MultiPolygon" else inner
