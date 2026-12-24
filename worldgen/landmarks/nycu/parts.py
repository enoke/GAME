"""What the campus models share: finding things on the map, faces of a building, blocks with storeys."""

from __future__ import annotations

import numpy as np
from shapely.geometry import Point, Polygon
from shapely.geometry.polygon import orient

from ...mesh import Mesh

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


def faces(shape: Polygon) -> list[Face]:
    """Sides of an outline, the outside in front, longest first."""
    p = np.asarray(orient(shape.simplify(0.2)).exterior.coords)[:, :2]
    return sorted((Face(a, b) for a, b in zip(p[:-1], p[1:])), key=lambda f: -f.length)


def levels(shape: Polygon, ground) -> tuple[float, float]:
    """Usual height of the terrain at the outline, and a depth that is under the ground everywhere."""
    z = np.asarray(ground(*np.asarray(shape.segmentize(3.0).exterior.coords)[:, :2].T), float)
    return float(np.median(z)), float(z.min()) - 1.5


def block(m: Mesh, shape: Polygon, foot: float, floor: float, storeys: int, storey: float = 3.6, surface: str = "facade", colour=CREAM, parapet: float = 0.9) -> float:
    """Walls with whole storeys of windows and a flat roof behind a parapet. Returns the height of the roof."""
    top, scale = floor + storeys * storey, ROW / storey
    m.prism(shape.exterior.coords, foot, top, surface, colour, top="concrete", top_colour=ROOF, holes=[h.coords for h in shape.interiors], bay=BAY, v_range=((foot - floor) * scale, storeys * ROW))
    inner = shape.buffer(-0.3, join_style="mitre")
    if parapet and inner.geom_type == "Polygon" and not inner.is_empty:
        m.prism(shape.exterior.coords, top, top + parapet, "concrete", colour, holes=[inner.exterior.coords])
    return top


def shrink(shape: Polygon, by: float) -> Polygon:
    inner = shape.buffer(-by, join_style="mitre")
    return max(inner.geoms, key=lambda g: g.area) if inner.geom_type == "MultiPolygon" else inner
