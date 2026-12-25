"""What flat roofs carry here: a steel rail on the parapet, the head of the stairs, water tanks of steel, condensers in a row.

It goes over the finished houses, so that nothing stands in the way of the stairs that lead up, of a lantern or of a higher wing.
"""

from __future__ import annotations

import numpy as np
import shapely
from shapely.geometry import Point, Polygon

from . import kit as K


DUCTS = {"生物科技館": 1.0, "固態電子系統大樓": 0.6}  # laboratories whose roofs lie under pipes, as the aerial photograph shows, and how densely


def _ducts(m: K.Campus, room, top: float, heading: float, share: float, dice) -> None:
    """Wide pale pipes in both directions on low trestles, some of which end in a chimney."""
    out, side = K.outward(heading), K.rightward(heading)
    middle = np.array(room.centroid.coords[0])
    reach = float(np.hypot(*(np.subtract(room.bounds[2:], room.bounds[:2]))))
    for along, across, step, lift in ((side, out, 2.1, 0.55), (out, side, 5.5, 1.45)):
        for t in np.arange(-reach / 2, reach / 2, step / share):
            line = shapely.LineString([middle + across * t - along * reach, middle + across * t + along * reach]).intersection(room)
            for part in getattr(line, "geoms", [line]):
                if part.is_empty or part.length < 4.5:
                    continue
                s0, s1 = part.length * dice.uniform(0.0, 0.25), part.length * dice.uniform(0.7, 1.0)
                a, b = (np.array(part.interpolate(s).coords[0]) for s in (s0, s1))
                z, radius = top + lift + dice.uniform(0.0, 0.35), float(dice.choice([0.13, 0.18, 0.26]))
                end = top - 0.1 if dice.random() < 0.6 else z + dice.uniform(1.2, 2.4)
                K.tube(m, [(*a, top - 0.1), (*a, z), (*b, z), (*b, end)], radius, "painted_metal", (0.50, 0.485, 0.44), sides=7)
                for s in np.arange(1.5, np.hypot(*(b - a)) - 1.0, 4.0):
                    m.box((*(a + (b - a) / np.hypot(*(b - a)) * s), top), (0.08, 0.08, z - radius - top), "painted_metal", K.STEEL, heading=heading, solid=False)


def furnish(m: K.Campus) -> None:
    if m.far or not m.crowns:
        return
    corners = np.concatenate([p[0].reshape(-1, 3, 3) for parts in m.groups.values() for p in parts])
    low, high = corners.min(1), corners.max(1)
    for house, shape, top, parapet, surface, wall, rail in m.crowns:
        wings = [v.shape for v in house.volumes if v.base + v.storeys * v.sh > top + 0.6 and v.base < top + 2.0]
        free = shape.difference(shapely.union_all(wings).buffer(0.5, join_style="mitre")) if wings else shape
        if rail:
            edge = shape.buffer(-0.12, join_style="mitre").boundary.simplify(0.3).intersection(free)
            for line in getattr(shapely.line_merge(edge) if edge.geom_type == "MultiLineString" else edge, "geoms", [edge]):
                if line.geom_type == "LineString" and line.length > 2.0:
                    K.rail(m, np.asarray(line.coords)[:, :2], top + parapet)
        if shape.area < 100:
            continue
        (x0, y0), (x1, y1) = (f(m.scene(np.asarray(shape.exterior.coords)[:, :2]), 0) for f in (np.min, np.max))
        near = (high[:, 0] > x0) & (low[:, 0] < x1) & (high[:, 1] > y0) & (low[:, 1] < y1) & (high[:, 2] > top + 0.2) & (low[:, 2] < top + 7.0)
        lines = m.campus(corners[near][:, [0, 1, 2, 0], :2].reshape(-1, 2)).reshape(-1, 4, 2)
        solid = shapely.union_all(shapely.buffer(shapely.convex_hull(shapely.multipoints(lines)), 0.35, quad_segs=1))
        exits = [d for d in house.doors if d.roof and abs(d.z - top) < 0.3]
        ways = [Polygon(K.rect(*(d.place + K.outward(d.heading) * 2.0), 2.0, 4.0, d.heading)) for d in exits]
        room = free.buffer(-2.4).difference(shapely.union_all([solid, *ways]))
        if room.is_empty:
            continue
        shapely.prepare(room)
        a, b = max(zip(K.corners(shape, 0.8), np.roll(K.corners(shape, 0.8), -1, 0)), key=lambda s: np.hypot(*(s[1] - s[0])))
        heading = K.compass(a, b)
        out, side = K.outward(heading), K.rightward(heading)
        dice = np.random.default_rng([int(abs(shape.centroid.x) * 10), int(abs(shape.centroid.y) * 10)])
        west, south, east, north = room.bounds
        grid = np.stack(np.meshgrid(np.arange(west, east + 1.5, 1.5), np.arange(south, north + 1.5, 1.5)), -1).reshape(-1, 2)
        grid = grid[np.argsort(np.abs((grid - shape.centroid.coords[0]) @ side) + 1.4 * np.abs((grid - shape.centroid.coords[0]) @ out))]

        def place(wide: float, deep: float):
            """The free place nearest to the middle for something so large. It is taken from then on."""
            nonlocal room
            for p in grid:
                if room.contains(ring := Polygon(K.rect(*p, wide, deep, heading))):
                    room = room.difference(ring.buffer(0.8, join_style="mitre"))
                    shapely.prepare(room)
                    return p
            return None

        head = np.array(house.spec["head"][0]) if exits else None
        over = top + 3.04  # the lid of the little house over the stairs, see shell._head()
        if head is None or not shape.contains(Point(head)):
            head = place(6.2, 4.6) if shape.area > 300 and top - min(v.base for v in house.volumes) > 9 else None
            if head is not None:
                ring = Polygon(K.rect(*head, 6.2, 4.6, heading))
                K.slab(m, ring, top, top + 2.9, surface, wall)
                K.slab(m, ring.buffer(0.3, join_style="mitre"), top + 2.9, over, "concrete", K.CONCRETE)
                K.door(m, *(head + out * 2.32), heading, 1.0, top, 2.1, frame=(0.20, 0.21, 0.21), leaves=1, real=False)
        if head is not None:
            m.stamp(K.water_tank(), [(*(head + side * t), over) for t in (-0.8, 0.8)], heading)
        elif (p := place(1.6, 1.6)) is not None:
            m.stamp(K.water_tank(), [(*p, top)], heading)
        count = int(dice.integers(3, 8 if shape.area > 400 else 5))
        for _ in range(1 + int(shape.area > 900)):
            if (p := place(1.25 * count, 1.0)) is not None:
                m.stamp(K.condenser(), [(*(p + side * (1.25 * (k - (count - 1) / 2))), top) for k in range(count)], heading)
        if share := DUCTS.get(house.name):
            _ducts(m, room, top, heading, share, dice)
