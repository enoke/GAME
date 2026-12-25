"""Signs at the stops of the campus buses, and where the stations of rental scooters are. Both campuses use this."""

from __future__ import annotations

import numpy as np
from shapely import STRtree
from shapely.geometry import LineString, Point

from ...compose.ground import road_width
from ...compose.roads import is_road
from ...mesh import Mesh
from . import kit as K

CREAM, PAPER, INK = (0.56, 0.53, 0.45), (0.60, 0.60, 0.57), (0.05, 0.05, 0.055)


class Roads:
    """Finds the edge of the closest road."""

    def __init__(self, features: list[dict]):
        found = [f for f in features if is_road(f) and f["kind"] == "highway"]
        self.lines, self.widths = [LineString(np.asarray(f["points"], float)[:, :2]) for f in found], [road_width(f) for f in found]
        self.tree = STRtree(self.lines) if found else None

    def edge(self, spot, out: float, reach: float = 30.0):
        """The place that lies out metres beside the road, on the side of spot, and the direction from there to the road. None if there is no road."""
        if self.tree is None:
            return None
        spot = np.asarray(spot, float)[:2]
        i = int(self.tree.nearest(Point(spot)))
        foot = np.asarray(self.lines[i].interpolate(self.lines[i].project(Point(spot))).coords[0])
        way = spot - foot
        far = float(np.hypot(*way))
        if not 0.1 < far < reach:
            return None
        return foot + way / far * (self.widths[i] / 2 + out), -way / far

    def cover(self, spot, margin: float = 0.4) -> bool:
        """Whether a place lies on a road."""
        return self.tree is not None and any(self.lines[i].distance(Point(spot)) < self.widths[i] / 2 + margin for i in self.tree.query(Point(spot).buffer(12.0)))


def pylon(m: Mesh, x: float, y: float, z: float, heading: float, name: str) -> None:
    """A cream steel column under a flat roof, with a screen and timetables."""
    out, side, c = K.outward(heading), K.rightward(heading), np.array([x, y])
    m.box((x, y, z - 0.3), (0.64, 0.44, 0.36), "concrete", K.CONCRETE, heading=heading)
    m.box((x, y, z + 0.06), (0.46, 0.24, 2.34), "painted_metal", CREAM, heading=heading)
    m.box((x, y, z + 2.40), (0.10, 0.10, 0.13), "painted_metal", CREAM, heading=heading, solid=False)
    m.beam((*(c - out * 0.38), z + 2.52), (*(c + out * 0.42), z + 2.59), 1.15, 0.05, "painted_metal", CREAM, solid=False)
    for low, wide, high, colour in ((1.46, 0.29, 0.24, (0.02, 0.022, 0.025)), (1.05, 0.33, 0.33, PAPER), (0.66, 0.33, 0.33, PAPER)):
        m.box((*(c + out * 0.123), z + low), (wide, 0.012, high), "painted_metal", colour, heading=heading, solid=False)
    size = min(0.105, 0.42 / max(len(name), 1))
    K.paint(m, name, (*(c + out * 0.1225), z + 2.02), heading, size, INK)
    K.paint(m, "公車站", (*(c + out * 0.1225), z + 1.84), heading, 0.075, INK)


def sign(m: Mesh, x: float, y: float, z: float, heading: float, name: str) -> None:
    """A grey board on two posts with the name in white over the timetable."""
    out, side, c = K.outward(heading), K.rightward(heading), np.array([x, y])
    for t in (-0.31, 0.31):
        m.box((*(c + side * t), z - 0.3), (0.05, 0.05, 2.62), "painted_metal", K.STEEL, heading=heading)
    m.box((x, y, z + 1.18), (0.57, 0.035, 0.84), "painted_metal", (0.47, 0.48, 0.48), heading=heading, solid=False)
    m.box((x, y, z + 2.02), (0.57, 0.045, 0.24), "painted_metal", K.PURPLE, heading=heading, solid=False)
    for low in (1.24, 1.62):
        m.box((*(c + out * 0.022), z + low), (0.46, 0.008, 0.33), "painted_metal", PAPER, heading=heading, solid=False)
    K.paint(m, name, (*(c + out * 0.0235), z + 2.09), heading, min(0.10, 0.50 / max(len(name), 1)), PAPER)


def build(m: Mesh, features: list[dict], inside, ground, draw, place=lambda p: p) -> None:
    """One sign for every stop. inside(point) tells whether it is on the campus, place turns metres of the scene into those of m."""
    roads, stood = Roads(features), []
    for f in features:
        if f["type"] != "bus_stop" or f["kind"] != "highway":
            continue
        spot = np.reshape([p[:2] for p in f["points"]], (-1, 2)).mean(0)
        if not inside(Point(spot)) or (found := roads.edge(spot, 1.0)) is None:
            continue
        at, way = (np.asarray(place(v), float) for v in found[:1] + (found[0] + found[1],))
        way = way - at
        if any(np.hypot(*(at - s)) < 6 for s in stood):
            continue
        stood.append(at)
        draw(m, *at, float(ground(*at)), float(np.degrees(np.arctan2(*way))), f["tags"].get("name", "").removesuffix("站").split("/")[0].split("(")[0].split("（")[0])
