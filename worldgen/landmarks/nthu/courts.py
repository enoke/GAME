"""Paved squares before the main doors of both campuses.

They go into the map, before the ground is painted, paths are laid and trees are planted, so that all of these follow them.
"""

from __future__ import annotations

import numpy as np
import shapely
from shapely import STRtree
from shapely.geometry import LineString, Point, Polygon
from shapely.ops import nearest_points, substring

from ...compose.bridges import is_bridge
from ...compose.ground import OWN, road_width
from ...compose.plots import FALLS
from ...compose.roads import is_road
from ...compose.walks import LAID
from . import kit as K

SMALL, LARGE = 60.0, 260.0  # square metres of a house up to which it gets a few slabs only, and from which on a square
SIGHT = 20.0  # metres before a door where no trunk stands
FAR = 60.0  # metres to a road or path from where on none is laid
BUSY = {"pitch", "track", "parking", "motorcycle_parking", "bicycle_parking", "water", "swimming_pool", "playground"}
DORMITORIES = {"dormitory", "house"}
# What photographs of 2015 to 2024 show before some doors, see LOOKS in walks.py.
FLOORS = {"nthu 化學館": "white tiles, red rows", "nthu 化工館": "white tiles, red rows", "nthu 工程四館": "pale slabs", "nthu 第二綜合大樓": "washed, pale rows", "nthu 第四綜合大樓": "washed, pale rows", "nthu 教育館": "grey stones",
          "nthu 醫輔中心": "red slabs", "nthu 台積館": "plates", "nthu 蒙民偉樓": "plates", "nycu 工程三館": "plates", "nycu 工程四館": "plates", "nycu 管理一館": "dark slabs, pale rows", "nycu 行政大樓": "slabs in grass",
          "nycu 中正堂": "plates"}
CELL = 2.0  # metres between two heights of the ground
ASIDE = "worldgen:aside"  # a way that has been moved away from a house
RAMP = "worldgen:ramp"  # from where to where the ground below a square or flight climbs, see "ramp" in terrain.level_sites()
FALL, STEEP = 0.10, 0.69  # how much a paved square may rise from one end to the other, and a flight of steps
FLIGHT, LANDING = 4.4, 1.3  # metres that one climbs without a rest, and the length of the place for it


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


def _stands(m: K.Campus, features: list[dict], walls: list[tuple]) -> list[tuple]:
    """Narrow rows of bicycles beside a deep foundation share the shelf of the house."""
    tree = STRtree([wall for wall, _ in walls])
    result = []
    for f in features:
        if f["type"] != "bicycle_parking" or f["shape"] != "area" or len(f["points"]) < 4:
            continue
        stand = Polygon(np.asarray(f["points"])[:, :2])
        if not stand.is_valid or stand.area < 30 or not stand.buffer(-2 * CELL).is_empty:
            continue
        wall, base = walls[tree.nearest(stand)]
        if not 0.0 < wall.distance(stand) < K.BESIDE:
            continue
        edge = m.campus(np.asarray(stand.exterior.segmentize(CELL).coords))
        if np.max(m.at(*edge.T)) > base + 1.0 - K.CUT:
            result.append((stand, base))
    return result


def aside(m: K.Campus, features: list[dict], cuts: list[dict]) -> list[dict]:
    """Ways that pass close to a house whose floor lies far below them move away from it, by up to four metres.

    The ground can go down only from one height to the next, so without room between the road and the wall the edge of the road would break away."""
    deep = [(Polygon(cut["wall"][0]).buffer(-K.CLOSE), cut["height"] + K.CUT) for cut in cuts if "wall" in cut]
    if not deep:
        return []
    stands = _stands(m, features, deep)
    deep.extend((shape.buffer(CELL / 2), base) for shape, base in stands)  # leave space for the bank between a bicycle row and the road
    walls, moved = STRtree([p for p, _ in deep]), {}
    spot = lambda p: tuple(np.round(p[:2], 2))
    ways = [f for f in features if f["kind"] == "highway" and f["shape"] == "line" and len(f["points"]) > 1]
    fixed = {spot(p) for f in ways if is_bridge(f) for p in f["points"]}
    for f in ways:
        half = (road_width(f) if is_road(f) else 2.0) / 2
        room, line = half + CELL + K.BESIDE, LineString(np.asarray(f["points"], float)[:, :2])
        near = [i for i in walls.query(line, predicate="dwithin", distance=room) if is_road(f) or deep[i][0].distance(line) > K.BESIDE + 0.4]  # a path that comes to the foot of the wall goes along down there
        if ASIDE in f["tags"] or is_bridge(f) or f["tags"].get("tunnel", "no") != "no" or not near:
            continue
        p = np.asarray(f["points"], float)
        along = np.r_[0, np.cumsum(np.hypot(*np.diff(p[:, :2], axis=0).T))]
        more = [s for s in np.arange(3.0, along[-1] - 2, 3.0) if np.abs(along - s).min() > 1.5 and min(deep[i][0].distance(line.interpolate(s)) for i in near) < room + 6]  # so that it bends only there
        s = np.sort(np.r_[along, more])
        p = np.column_stack([np.interp(s, along, v) for v in p.T])
        f["points"] = p.tolist()
        for here, z in zip(p[:, :2], m.at(*m.campus(p[:, :2]).T)):
            push = np.zeros(2)
            for i in near:
                lack, drop = room - deep[i][0].distance(Point(here)), np.clip((z - deep[i][1] - 0.6) / 0.8, 0, 1)
                off = here - np.array(nearest_points(deep[i][0], Point(here))[0].coords[0])
                push += off / max(np.hypot(*off), 0.3) * max(lack, 0.0) * drop
            size = np.hypot(*push)
            if size < 0.05 or spot(here) in fixed:
                continue
            push *= min(size, 4.0) / size
            free = lambda q: min(deep[i][0].distance(Point(q)) for i in walls.query(Point(here).buffer(room + 4)))
            share = next(v for v in (1.0, 0.75, 0.5, 0.25, 0.0) if not v or free(here + push * v) >= min(free(here), half + 0.8))  # not into the next house
            if np.hypot(*push) * share > np.hypot(*(moved.get(spot(here), here) - here)):
                moved[spot(here)] = here + push * share
    for f in ways:
        for p in f["points"]:
            if spot(p) in moved:
                p[:2] = moved[spot(p)].tolist()
                f["tags"][ASIDE] = "yes"
    result = []
    if stands:
        roads = STRtree([LineString(np.asarray(f["points"])[:, :2]).buffer(road_width(f) / 2) for f in ways if is_road(f)])
        for stand, base in stands:
            shelf = stand.buffer(1.2 * CELL)  # include the grid points that support the outer edge
            gap = shelf.distance(roads.geometries[roads.nearest(shelf)]) if len(roads) else 4.0
            if gap > 0:
                result.append({"ring": list(shelf.exterior.coords), "height": base - K.CUT, "fade": min(4.0, max(CELL, gap - CELL / 2))})
    return result


def beside(features: list[dict], sites: list[dict]) -> list[dict]:
    """The same sites, which leave the roads around them as high as they are, and the parking lots and courts."""
    plots = [Polygon(np.asarray(f["points"], float)[:, :2]).buffer(0) for f in features if f["shape"] == "area" and f["type"] in FALLS and len(f["points"]) > 3]
    ways = [f for f in features if f["kind"] == "highway" and f["shape"] == "line" and (is_road(f) or ASIDE in f["tags"])]
    lanes = [LineString(np.asarray(f["points"], float)[:, :2]).buffer((road_width(f) if is_road(f) else 2.0) / 2) for f in ways]
    tree, level, result = STRtree(lanes), STRtree(plots), []
    short = dict(f["tags"][K.KERB] for f in features if K.KERB in f["tags"])
    for site in sites:
        if site.get("entry") in short:
            # The doorway still needs a cut at the threshold. Do not dig up the road beyond it.
            a, b, c, d = np.asarray(site["ring"])
            along = (c - b) / np.linalg.norm(c - b)
            end = 1.0 + K.CLOSE  # the ring begins one metre behind the wall
            site = site | {"wall": [np.array([a, b, b + along * end, a + along * end]).tolist()]}
        around = Polygon(site["ring"]).buffer(site["fade"] + 5.0)
        path = around.difference(Polygon(site["ring"]).buffer(0.5))
        near = [p for i in tree.query(around) for p in shapely.get_parts(lanes[i].intersection(around if is_road(ways[i]) else path)) if p.geom_type == "Polygon" and p.area > 1.0]
        near += [p for i in level.query(around) for p in shapely.get_parts(plots[i].intersection(around)) if p.geom_type == "Polygon" and p.area > 1.0]
        result.append(site | {"keep": [np.asarray(p.exterior.coords).tolist() for p in near]})
    return result


def sites(features: list[dict], campus: str) -> list[dict]:
    """What the squares ask of the ground: to be level enough to stand on. The floors of the houses go before, see cuts() in kit.py."""
    return beside(features, [{"ring": f["points"], "even": 0.25, "fade": 6.0} for f in features if f["shape"] == "area" and f["kind"] == "highway" and f["tags"].get(K.COURT, "").startswith(campus) and RAMP not in f["tags"]])


def ramps(features: list[dict], campus: str) -> list[dict]:
    """The squares and flights before doors for which approach() found heights. They come after the floors of the houses, which would cut into the flights."""
    result = []
    for f in features:
        if RAMP in f["tags"] and f["tags"].get(K.COURT, "").startswith(campus):
            p = np.asarray(f["points"], float)[:, :2]
            ring = p if f["shape"] == "area" else np.asarray(LineString(p).buffer(float(f["tags"]["width"]) / 2 + 0.6, cap_style="flat").exterior.coords)
            result.append({"ring": ring.tolist(), **f["tags"][RAMP]})
    return beside(features, result)


def approach(ground, start: float, floor: float, deep: float, stop: float) -> list[tuple] | None:
    """How one comes from a door to a road that lies higher or lower: [("floor" or "steps", from, height, to, height), ...] in metres before the door, or None.

    ground gives the height of the land there. The square begins at start with the height floor and ends at deep, or nearer where steps need the room before stop."""
    for end in [*np.arange(deep, start, -0.5), start]:
        level = floor + float(np.clip(ground(end) - floor, -FALL * (end - start), FALL * (end - start)))
        rest = ground(end) - level
        square = [("floor", start, floor, end, level)]
        if abs(rest) < 0.35:
            return square
        if abs(rest) > 2.5 and end > start + 2.0:  # nobody digs a deep yard into a slope
            continue
        for far in np.arange(end + 0.6, stop + 0.01, 0.2):
            climb = ground(far) - level
            count = max(1, int(np.ceil(abs(climb) / FLIGHT)))
            long = (far - end - (count - 1) * LANDING) / count
            if long > 0.3 and abs(climb) <= STEEP * long * count:
                t, z = end, level
                for k in range(count):
                    if k:
                        square.append(("floor", t, z, t + LANDING, z))
                        t += LANDING
                    square.append(("steps", t, z, t + long, z + climb / count))
                    t, z = t + long, z + climb / count
                return square
    return None


def humps(m: K.Campus, features: list[dict], name: str, known: list[dict]) -> list[dict]:
    """Squares that the builders lay themselves are sheets with few corners, so a hump in the ground would come through. They become planes with the fall
    they have. Those on several levels, and those that a builder levels himself (known), stay as they are."""
    houses = shapely.union_all([v.shape.buffer(0.4) for house in m.houses for v in house.volumes])
    settled, result = STRtree([Polygon(site["ring"]).buffer(0) for site in known]), []
    for f in features:
        for part in shapely.get_parts(m.shape(f).buffer(0).difference(houses)) if f["tags"].get(K.FLOOR) == name else ():
            if part.geom_type != "Polygon" or part.area < 25.0 or part.buffer(-1.0).is_empty:
                continue
            x0, y0, x1, y1 = part.bounds
            x, y = (v.ravel() for v in np.meshgrid(np.arange(x0, x1, 1.0), np.arange(y0, y1, 1.0)))
            inside = shapely.contains_xy(part, x, y)
            x, y = x[inside], y[inside]
            z, frame = m.at(x, y), np.column_stack([np.ones(len(x)), x - x0, y - y0])
            off = np.abs(z - frame @ np.linalg.lstsq(frame, z, rcond=None)[0]).max()
            ring = m.scene(np.asarray(part.exterior.coords)[:, :2])
            if 0.04 < off < 0.6 and not len(settled.query(Polygon(ring).buffer(0), predicate="intersects")):
                result.append({"ring": ring.tolist(), "even": 1.0, "fade": 4.0})
    return beside(features, result)


def _part(shape, spot: np.ndarray, least: float = 6.0) -> Polygon | None:
    """The piece of a cut square that lies before the door."""
    parts = [p for p in shapely.get_parts(shape.buffer(-0.7, join_style="mitre").buffer(0.7, join_style="mitre")) if p.geom_type == "Polygon" and p.area > least]
    best = min(parts, key=lambda p: p.distance(Point(spot)), default=None)
    return best if best is not None and best.distance(Point(spot)) < 1.5 else None


def unpaved(m: K.Campus, features: list[dict]) -> list[str]:
    """Houses whose main door opens onto bare earth. A road, a path or a floor of the house itself counts as paved."""
    lines, paved, _ = _map(features, m)
    paved += [m.shape(f).buffer(0) for f in features if f["shape"] == "area" and len(f["points"]) > 3 and (OWN in f["tags"] or K.COURT in f["tags"] and f["kind"] == "highway")]
    paved += [line.buffer(max(wide / 2, 0.7)) for line, wide in lines]
    tree, bare = STRtree(paved), []
    for house in m.houses:
        for door in [d for d in house.doors if d.main and not d.roof][:1]:
            if not len(tree.query(LineString([door.place + K.outward(door.heading) * t for t in (0.3, 2.5)]).buffer(0.6), predicate="intersects")):
                bare.append(house.name)
    return bare


def _clear(features: list[dict], corridor: Polygon, out: np.ndarray) -> None:
    """Mapped paths along the same line give way to a flight of steps."""
    for f in [f for f in features if f["kind"] == "highway" and f["shape"] == "line" and len(f["points"]) > 1 and K.COURT not in f["tags"] and not is_road(f) and not is_bridge(f)]:
        line = LineString(np.asarray(f["points"], float)[:, :2])
        inside = line.intersection(corridor)
        if inside.length < 1.0 or not any(abs(np.subtract(p.coords[-1], p.coords[0]) @ out) > 0.8 * p.length for p in shapely.get_parts(inside) if p.length > 0.5):
            continue
        rest = [p for p in shapely.get_parts(line.difference(corridor)) if p.length > 1.0]
        at = next(i for i, g in enumerate(features) if g is f)
        features[at:at + 1] = [f | {"points": np.asarray(p.coords).tolist()} for p in rest]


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
        for door in [d for d in house.doors if d.main and not d.roof][:1]:
            out, side = K.outward(door.heading), K.rightward(door.heading)
            ray = lambda reach: LineString([door.place + out * 0.05, door.place + out * reach])
            under = max((ray(12.0).intersection(v.shape).length for v in house.volumes), default=0.0)  # some doors stand back under the storeys above
            front = door.place + out * (under + 0.05 if under > 0.3 else 0.0)
            at = lambda s, t: front + side * s + out * t
            rect = lambda s0, s1, t0, t1: Polygon([at(s0, t0), at(s1, t0), at(s1, t1), at(s0, t1)])
            rise = max(0.0, door.z - float(m.at(*at(0.0, 7.0))))

            wide_bank = 1.7

            def climb(shape: Polygon) -> dict:
                """The heights below a square or a flight, and how wide the banks at its sides are. All of them know the whole way, for their banks overlap."""
                t, z = np.array([legs[0][1:3], *[leg[3:] for leg in legs]], float).T
                edge = np.asarray(shape.exterior.segmentize(2.0).coords)[:, :2]
                off = m.at(*edge.T) - np.interp((edge - front) @ out, t, z)
                return {"ramp": [[*m.scene(at(0.0, a)).tolist(), float(b)] for a, b in zip(t, z)], "fade": round(float(np.clip(wide_bank * np.abs(off).max(), 3.0, 9.0)), 1)}

            steps = (4.6 if door.width > 3.2 else 3.4) + 0.34 * np.ceil(rise / 0.16)  # porch and stairs, see entrance()
            if size > LARGE:
                half, deep = float(np.clip(door.width / 2 + 2.4 + size / 1500.0, 4.0, 10.0)), float(np.clip(6.0 + size / 160.0, 8.0, 14.0))
            elif size > SMALL:
                half, deep = door.width / 2 + 0.9, 4.0
            else:
                half, deep = door.width / 2 + 0.6, 0.0
            deep = max(deep, steps + (2.5 if size > SMALL else 0.6))
            path = LineString([at(0.0, deep), at(0.0, deep + 7.0)])
            if (roads := lanes(path)) and path.intersects(kerb := shapely.union_all(roads)):  # a last strip of grass before the road is paved too
                deep += path.intersection(kerb).distance(Point(at(0.0, deep))) + 0.5
            # How far it is to the first road or path across, and whether that lies much higher or lower.
            axis, stop, kerb = LineString([at(0.0, 0.3), at(0.0, 34.0)]), 34.0, False
            for shape, room in [(lines[i][0], lines[i][1] / 2 + 0.1 if lines[i][1] else 1.0) for i in ways.query(axis, predicate="intersects")] + [(w, 1.0) for w in found(walls, axis) if w.distance(Point(front)) > 1.0]:
                cross = axis.intersection(shape)
                near = min(shapely.get_parts(cross), key=lambda p: p.distance(Point(front)))
                if room == 1.0 and near.geom_type == "Point" and shape.geom_type == "LineString":
                    s = shape.project(near)
                    ahead = np.subtract(shape.interpolate(s + 0.5).coords[0], shape.interpolate(max(s - 0.5, 0.0)).coords[0])
                    if abs(ahead @ out) > 0.8 * np.hypot(*ahead):
                        continue  # a path that comes to the door itself
                if (far := near.distance(Point(front)) - room) < stop:
                    stop, kerb = far, room != 1.0
            porch, base = 4.6 if door.width > 3.2 else 3.4, door.z - K.CUT
            land = lambda t: float(m.at(*at(0.0, t)))
            start = porch if land(porch) >= base else steps
            level = min(base, land(start))
            legs = approach(land, start, level, max(min(deep, stop), start), stop)
            short = kerb and (stop < start or not legs)
            if short:
                # Keep the paving on this side of the kerb. The porch shortens or turns along the wall.
                deep = max(0.3, stop)
                level = min(base, land(deep))
                legs = [("floor", 0.0, level, deep, level)]
            elif legs and len(legs) > 1:
                deep = legs[0][3]
            elif not legs and not kerb:  # a path close by comes down to the door
                legs, wide_bank = [("floor", start, level, deep, level)], 6.0
            whole = rect(-half, half, -0.1, deep)
            old = shapely.union_all(found(floors, whole))
            known = old.intersection(whole).area > 0.45 * whole.area and old.distance(Point(at(0.0, 1.5))) < 0.5  # a builder or the map has a square here
            square = None if known else _part(whole.difference(shapely.union_all([old, *found(walls, whole), *lanes(whole)])), at(0.0, min(deep, steps) / 2), 6.0 if size > SMALL else 2.0)
            surface = "paving_stones" if house.kind in DORMITORIES or size < LARGE else "concrete:plates" if house.kind in ("engineering", "lab", "sports") else "paving_stones"
            if square is not None:
                look = {LAID: FLOORS[f"{campus} {house.name}"]} if f"{campus} {house.name}" in FLOORS else {}
                look |= {RAMP: climb(square)} if legs else {}
                add("highway", "pedestrian", "area", square.exterior.coords, house.name, area="yes", surface=surface, **look)
                if size > LARGE:
                    for s in (-half - 0.7, half + 0.7):
                        rest = LineString([at(s, 1.0), at(s, deep - 1.5)]).difference(shapely.union_all([g.buffer(0.7) for g in (old, *found(walls, whole.buffer(3)), *lanes(whole), *[line.buffer(1.4) for line in found(ways, whole.buffer(3))])]))
                        for part in shapely.get_parts(rest):
                            if part.geom_type == "LineString" and part.length > 2.5:
                                add("barrier", "hedge", "line", part.coords, house.name)
            # From the end of the square to the closest road or path that nothing stands before.
            here = Point(at(0.0, deep - 0.5)) if square is None or square.distance(Point(at(0.0, deep - 0.5))) < 0.1 else square.representative_point()
            ground = square if square is not None else whole
            if square is not None and legs and len(legs) > 1:
                wide = min(2 * half, door.width + 1.0, 6.0)
                _clear(features, Polygon(m.scene(np.asarray(rect(-wide / 2 - 0.8, wide / 2 + 0.8, 0.0, legs[-1][3] + 0.5).exterior.coords))), np.subtract(*m.scene([out, 0 * out])))
                for kind, *leg in legs[1:]:
                    strip = LineString([at(0.0, leg[0]), at(0.0, leg[2])])
                    add("highway", "steps" if kind == "steps" else "footway", "line", strip.coords, house.name, surface="concrete", width=f"{wide:.1f}", **{RAMP: climb(strip.buffer(wide / 2, cap_style="flat"))})
                here = Point(at(0.0, legs[-1][3]))
                ground = here.buffer(wide / 2)
            if not any(line.distance(ground) < wide / 2 + 0.6 for line, wide in (lines[i] for i in ways.query(ground.buffer(12.0)))):
                near = sorted(ways.query(here.buffer(FAR)), key=lambda i: lines[i][0].distance(here))[:12]
                for i in near:
                    line, wide = lines[i]
                    way = LineString([here, line.interpolate(line.project(here))])
                    if wide / 2 + 0.5 < way.length < FAR and not found(walls, way.buffer(1.3)):
                        add("highway", "footway", "line", substring(way, 0.0, way.length - max(wide / 2 - 0.3, 0.0)).coords, house.name, surface=surface, width="3.0" if size > LARGE else "1.8" if size > SMALL else "1.2")
                        break
            sight = {K.KERB: [house.key, max(0.0, stop) + float(np.linalg.norm(front - door.place))]} if short else {}
            add("worldgen", "sight", "area", rect(-half, half, 0.0, SIGHT if size > LARGE else 8.0 if size > SMALL else 4.0).exterior.coords, house.name, **sight)
