"""Paved squares before the main doors of both campuses.

They go into the map, before the ground is painted, paths are laid and trees are planted, so that all of these follow them.
"""

from __future__ import annotations

import numpy as np
import shapely
from shapely import STRtree
from shapely.geometry import LineString, Point, Polygon
from shapely.ops import substring

from ...compose.ground import road_width
from ...compose.roads import is_road
from . import kit as K

SMALL, LARGE = 60.0, 260.0  # square metres of a house that gets a doormat of slabs, and of one that gets a square
SIGHT = 20.0  # metres before a door where no trunk stands
FAR = 60.0  # metres to a road or path from where on none is laid
BUSY = {"pitch", "track", "parking", "motorcycle_parking", "bicycle_parking", "water", "swimming_pool", "playground"}
DORMITORIES = {"dormitory", "house"}


def _map(features: list[dict], m: K.Campus) -> tuple:
    """Roads with their width and paths as lines, what is paved already, and everything else that a square must leave free."""
    lines, paved, busy = [], [], []
    for f in features:
        kind, tags = f["kind"], f["tags"]
        if K.COURT in tags or f["shape"] == "point" or len(f["points"]) < 2:
            continue
        if f["shape"] == "line":
            if kind == "highway" and tags.get("tunnel", "no") == "no" and tags.get("bridge", "no") == "no":
                lines.append((LineString(m.campus(np.asarray(f["points"], float)[:, :2])), road_width(f) if is_road(f) else 0.0))
        elif len(f["points"]) > 3:
            if kind == "highway":
                paved.append(m.shape(f).buffer(0))
            elif f["type"] in BUSY or kind in ("building", "building:part") and f["type"] not in ("roof", "carport"):
                busy.append(m.shape(f).buffer(0))
    busy += [v.shape for house in m.houses for v in house.volumes]
    return lines, paved, busy


def _part(shape, spot: np.ndarray) -> Polygon | None:
    """The piece of a cut square that lies before the door."""
    parts = [p for p in shapely.get_parts(shape.buffer(-0.7, join_style="mitre").buffer(0.7, join_style="mitre")) if p.geom_type == "Polygon" and p.area > 6.0]
    best = min(parts, key=lambda p: p.distance(Point(spot)), default=None)
    return best if best is not None and best.distance(Point(spot)) < 1.5 else None


def lay(m: K.Campus, features: list[dict], campus: str) -> None:
    """A square before every main door, as wide as the house asks for, hedges at its sides, a way to the nearest road or path, and no trunk in front."""
    features[:] = [f for f in features if not f["tags"].get(K.COURT, "").startswith(campus)]  # site() may run again, and the other campus has squares in the same map
    lines, paved, busy = _map(features, m)
    if not lines:
        return
    ways, floors, walls = STRtree([line for line, _ in lines]), STRtree(paved), STRtree(busy)
    lanes = lambda shape: [lines[i][0].buffer(lines[i][1] / 2 + 0.15) for i in ways.query(shape.buffer(12.0)) if lines[i][1]]
    found = lambda tree, shape: list(tree.geometries[tree.query(shape, predicate="intersects")])

    def add(kind: str, type_: str, form: str, points, name: str, **tags) -> None:
        features.append({"kind": kind, "type": type_, "shape": form, "points": m.scene(np.asarray(points)[:, :2]).tolist(), "holes": [], "tags": {K.COURT: f"{campus} {name}", **tags}})

    for house in m.houses:
        size = shapely.union_all([v.shape for v in house.volumes]).area if house.volumes else 0.0
        for door in [d for d in house.doors if d.main and not d.roof][:1] if size > SMALL else ():
            out, side = K.outward(door.heading), K.rightward(door.heading)
            ray = lambda reach: LineString([door.place + out * 0.05, door.place + out * reach])
            under = max((ray(12.0).intersection(v.shape).length for v in house.volumes), default=0.0)  # some doors stand back under the storeys above
            front = door.place + out * (under + 0.05 if under > 0.3 else 0.0)
            at = lambda s, t: front + side * s + out * t
            rect = lambda s0, s1, t0, t1: Polygon([at(s0, t0), at(s1, t0), at(s1, t1), at(s0, t1)])
            rise = max(0.0, door.z - float(m.at(*at(0.0, 7.0))))
            steps = (4.6 if door.width > 3.2 else 3.4) + 0.34 * np.ceil(rise / 0.16)  # porch and stairs, see entrance()
            if size > LARGE:
                half, deep = float(np.clip(door.width / 2 + 2.4 + size / 1500.0, 4.0, 10.0)), float(np.clip(6.0 + size / 160.0, 8.0, 14.0))
            else:
                half, deep = door.width / 2 + 0.9, 4.0
            deep = max(deep, steps + 2.5)
            path = LineString([at(0.0, deep), at(0.0, deep + 7.0)])
            if (roads := lanes(path)) and path.intersects(kerb := shapely.union_all(roads)):  # a last strip of grass before the road is paved too
                deep += path.intersection(kerb).distance(Point(at(0.0, deep))) + 0.5
            whole = rect(-half, half, -0.1, deep)
            old = shapely.union_all(found(floors, whole))
            known = old.intersection(whole).area > 0.45 * whole.area  # a builder or the map has a square here
            square = None if known else _part(whole.difference(shapely.union_all([old, *found(walls, whole), *lanes(whole)])), at(0.0, min(deep, steps) / 2))
            surface = "paving_stones" if house.kind in DORMITORIES or size < LARGE else "concrete:plates" if house.kind in ("engineering", "lab", "sports") else "paving_stones"
            if square is not None:
                add("highway", "pedestrian", "area", square.exterior.coords, house.name, area="yes", surface=surface)
                if size > LARGE:
                    for s in (-half - 0.7, half + 0.7):
                        rest = LineString([at(s, 1.0), at(s, deep - 1.5)]).difference(shapely.union_all([g.buffer(0.7) for g in (old, *found(walls, whole.buffer(3)), *lanes(whole), *[line.buffer(1.4) for line in found(ways, whole.buffer(3))])]))
                        for part in shapely.get_parts(rest):
                            if part.geom_type == "LineString" and part.length > 2.5:
                                add("barrier", "hedge", "line", part.coords, house.name)
            # From the end of the square to the closest road or path that nothing stands before.
            here = Point(at(0.0, deep - 0.5)) if square is None or square.distance(Point(at(0.0, deep - 0.5))) < 0.1 else square.representative_point()
            ground = square if square is not None else whole
            if not any(line.distance(ground) < wide / 2 + 0.6 for line, wide in (lines[i] for i in ways.query(ground.buffer(12.0)))):
                near = sorted(ways.query(here.buffer(FAR)), key=lambda i: lines[i][0].distance(here))[:12]
                for i in near:
                    line, wide = lines[i]
                    way = LineString([here, line.interpolate(line.project(here))])
                    if wide / 2 + 0.5 < way.length < FAR and not found(walls, way.buffer(1.3)):
                        add("highway", "footway", "line", substring(way, 0.0, way.length - max(wide / 2 - 0.3, 0.0)).coords, house.name, surface=surface, width="3.0" if size > LARGE else "1.8")
                        break
            add("worldgen", "sight", "area", rect(-half, half, 0.0, SIGHT if size > LARGE else 8.0).exterior.coords, house.name)
