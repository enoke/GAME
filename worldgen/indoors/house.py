"""What an outer shell tells the inside: outlines with storeys, windows and doors.

A builder of shells opens a House, raises walls as usual and notes them here. Heights are metres above the sea,
places the metres of whatever frame the builder uses. Outlines run counter-clockwise.
"""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
from shapely import union_all
from shapely.geometry import Polygon
from shapely.geometry.polygon import orient

HALF = 0.075  # half the thickness of an inner wall
SKIN = 0.08  # between the sheet of glass and the inner face of the outer wall


@dataclass
class Volume:
    """A part of the building with storeys of its own."""
    shape: Polygon
    base: float
    storeys: int
    sh: float


@dataclass
class Side:
    """Windows of one straight wall a -> b, the outside on its right: rows of (from, to, low, high), and how deep the glass lies."""
    a: np.ndarray
    b: np.ndarray
    windows: np.ndarray
    depth: float


@dataclass
class Door:
    """A way in from outside. place lies on the outer face of the wall, heading is the compass direction one looks when leaving."""
    place: np.ndarray
    heading: float
    width: float
    z: float
    high: float
    main: bool = True
    frame: tuple = (0.035, 0.036, 0.040)
    roof: bool = False  # it leads out on the roof


@dataclass
class House:
    key: str
    name: str
    kind: str = "teaching"
    spec: dict = field(default_factory=dict)
    volumes: list[Volume] = field(default_factory=list)
    sides: list[Side] = field(default_factory=list)
    doors: list[Door] = field(default_factory=list)
    grounds: list = field(default_factory=list)  # (outline, height of the terrain that the builder counted from)
    roofs: list = field(default_factory=list)  # flat ones with a parapet: (outline, height, surface and colour of the walls)
    levels: list = field(default_factory=list)  # filled in by plan.lay_out
    shafts: list = field(default_factory=list)

    @property
    def depth(self) -> float:
        """How far the inner face of the outer walls lies behind the outline."""
        return max((s.depth for s in self.sides), default=0.25) + SKIN

    def settle(self) -> None:
        """Choose the frame of the house: its origin, and the direction in which most of its walls run."""
        outline = union_all([v.shape for v in self.volumes])
        self.origin = np.round(np.array(outline.centroid.coords[0]), 2)
        angles, weights = [], []
        for v in self.volumes:
            ring = np.asarray(v.shape.exterior.coords)[:, :2]
            step = np.diff(ring, axis=0)
            angles.append(np.arctan2(step[:, 1], step[:, 0]) % (np.pi / 2))
            weights.append(np.hypot(*step.T))
        angles, weights = np.concatenate(angles), np.concatenate(weights)
        if "turn" in self.spec:
            turn = np.radians(self.spec["turn"])
        else:
            near = lambda t: np.maximum(0, 1 - np.abs((angles - t + np.pi / 4) % (np.pi / 2) - np.pi / 4) / 0.06)
            options = np.linspace(0, np.pi / 2, 180, endpoint=False)
            best = max(options, key=lambda t: float((near(t) * weights).sum()))
            off = (angles - best + np.pi / 4) % (np.pi / 2) - np.pi / 4
            share = near(best) * weights
            turn = best + float((off * share).sum() / max(share.sum(), 1e-9))
        # The long direction becomes x, so that numbers of rooms run along the building.
        c, s = np.cos(turn), np.sin(turn)
        ring = np.concatenate([np.asarray(v.shape.exterior.coords)[:, :2] for v in self.volumes]) @ np.array([[c, -s], [s, c]])
        if np.ptp(ring[:, 1]) > np.ptp(ring[:, 0]) * 1.05 and "turn" not in self.spec:
            turn += np.pi / 2
        self.turn = float(turn)
        self.axes = np.array([[np.cos(turn), np.sin(turn)], [-np.sin(turn), np.cos(turn)]])  # rows: x and y of the house

    def local(self, points) -> np.ndarray:
        return (np.asarray(points, float)[..., :2] - self.origin) @ self.axes.T

    def outside(self, points) -> np.ndarray:
        return np.asarray(points, float)[..., :2] @ self.axes + self.origin

    def local_shape(self, shape) -> Polygon:
        parts = [Polygon(self.local(p.exterior.coords), [self.local(h.coords) for h in p.interiors]) for p in getattr(shape, "geoms", [shape]) if p.geom_type == "Polygon"]
        return union_all(parts)


def whole(shape, smallest: float = 0.0) -> list[Polygon]:
    """The polygons of a shape, largest first."""
    parts = [orient(p) for p in getattr(shape, "geoms", [shape]) if p.geom_type == "Polygon" and p.area > smallest]
    return sorted(parts, key=lambda p: -p.area)
