"""中正堂: walls of orange tiles, a way in at the corner of the square below a flat white roof, and the motto of the university in white letters.

Heights of the parts from the national 3D map, everything else from photographs.
"""

from __future__ import annotations

import numpy as np
import shapely
from shapely.geometry import box
from shapely.geometry.polygon import orient

from ...indoors.house import Volume, whole
from ..nthu import kit as K
from . import parts as P

ORANGE, SEAM, FAINT, PLASTER, TILE, RAW = (0.36, 0.155, 0.010), (0.11, 0.055, 0.015), (0.22, 0.10, 0.014), (0.50, 0.49, 0.44), (0.60, 0.60, 0.57), (0.30, 0.29, 0.265)
SH, PANEL, COURSE = 3.8, 1.21, 2.42  # metres per storey, and between two upright and two level seams of the tiles
SQUARE = (442.0, -262.0)  # on the road before the steps
WEST, WING, HALL, STAGE = box(370, -270, 390.9, -222), box(429.5, -252.4, 436.2, -229.4), box(400.5, -256.5, 429.5, -224.5), box(401.0, -224.5, 430.0, -212.5)
RECESS, PIER, CORNER, SOUTH = ((431.9, -265.0), (432.1, -255.9)), ((432.1, -255.9), (436.0, -252.7)), ((428.0, -269.0), (431.9, -265.0)), ((390.9, -269.0), (428.0, -269.0))
EDGE = np.array([(391.5, -272.6), (430.0, -272.6), (437.0, -265.6), (437.0, -254.5)])  # of the terrace, above the steps
WINDOWS = (8.4, 26.4)  # metres along the southern side
LOOK = dict(wall=ORANGE, surface="tiles", pipes=False)


def build(m: K.Campus, shape, ground) -> float:
    floor = float(m.at(*SQUARE)) + 1.0
    west, wing, hall, stage = (whole(shape.intersection(part))[0] for part in (WEST, WING, HALL, STAGE))
    low = whole(shape.difference(shapely.union_all([west, wing, hall, stage]).buffer(0.01, join_style="mitre")))[0]
    if m.open is not None:
        m.open.grounds.append((shape, floor))
        m.open.volumes += [Volume(orient(shape), floor, 2, SH), Volume(orient(shapely.union_all([hall, stage]).buffer(0)), floor, 4, SH)]
        m.crowns.append((m.open, low, floor + 2 * SH, 0.7, "tiles", ORANGE, False))
    foot = float(m.at(*np.asarray(shape.exterior.coords)[:, :2].T).min()) - 1.0
    outline = shape.exterior
    for part, high, parapet, look, over in ((low, 2 * SH, 0.7, LOOK, shapely.union_all([west, wing, hall, stage])), (west, 2 * SH + 1.6, 0.5, dict(LOOK, wall=PLASTER, surface="plaster"), None), (wing, 3 * SH, 0.7, LOOK, hall), (hall, 4 * SH, 0.4, LOOK, stage), (stage, 5.5 * SH, 0.6, LOOK, None)):
        ring = np.asarray(orient(part).exterior.coords)[:, :2]
        for a, b in zip(ring[:-1], ring[1:]):
            outside = outline.distance(shapely.Point((a + b) / 2)) < 0.1
            if outside or part is not low:
                _side(m, a, b, floor, foot if outside else floor + 2 * SH, high, parapet, look, outside)
        K.lid(m, part, floor + high, "concrete", K.ROOF)
        K.rim(m, part, floor + high, floor + high + parapet, 0.24, look["surface"], look["wall"], over)
    door = P.Face(*RECESS)
    K.door(m, *door.at(door.length / 2, 0.02), door.heading, 7.8, floor, 2.9, leaves=8)
    K.door(m, 414.0, -269.02, 180.0, 3.6, floor, 2.7)
    _roofs(m, floor)
    if not m.far:
        _pier(m, floor, foot)
        _motto(m, floor)
        _terrace(m, floor)
    return floor + 5.5 * SH


def _side(m, a, b, floor: float, foot: float, high: float, parapet: float, look: dict, outside: bool) -> None:
    """One wall. Only the southern side and the back of the house have windows, all of them upstairs."""
    f = P.Face(a, b)
    top = floor + high + parapet
    blank = lambda p, q, z0, z1: K.facade(m, p, q, floor, z0, 0, SH, parapet=z1 - floor, blank=True, **look)
    south, back = outside and f.length > 30 and f.n[1] < -0.9, outside and f.length > 9 and f.a[0] < 400 and (f.n[0] < -0.5 or f.n[1] > 0.5)
    if south:
        p, q = f.at(WINDOWS[0]), f.at(WINDOWS[1])
        blank(a, p, foot, top)
        blank(q, b, foot, top)
        blank(p, q, foot, floor + SH)
        K.facade(m, p, q, floor + SH, floor + SH, 1, SH, bay=6.0, pier=0.7, corner=0.35, sill=0.35, head=1.35, depth=0.35, split=3, mullion=0.07, parapet=parapet, ledge=0.0, **look)
    elif back:
        blank(a, b, foot, floor + SH)
        K.facade(m, a, b, floor + SH, floor + SH, 1, SH, bay=4.2, pier=2.4, corner=1.4, sill=1.0, head=0.9, depth=0.35, parapet=top - floor - 2 * SH, **look)
    else:
        blank(a, b, foot, top)
    if m.far or look["surface"] != "tiles":
        return
    upstairs = lambda z: floor + SH + 0.1 < z < floor + 2 * SH - 0.1
    for s in np.arange(PANEL, f.length - 0.3, PANEL):
        if not back and not (south and WINDOWS[0] - 0.1 < s < WINDOWS[1] + 0.1):
            f.trim(m, s, s + 0.015, 0.012, max(foot, floor - 1.2), top, FAINT, "tiles")
    for z in np.arange(floor + 1.62 - COURSE, top, COURSE):
        if z > foot and not (back and upstairs(z)):
            for s0, s1 in ((0.0, WINDOWS[0]), (WINDOWS[1], f.length)) if south and upstairs(z) else ((0.0, f.length),):
                f.trim(m, s0, s1, 0.014, z, z + 0.025, SEAM, "tiles")


def _roofs(m, floor: float) -> None:
    """Flat roofs with a high edge of white tiles over both ways in, dark ribs of concrete below them."""
    for ring, back in (([(430.7, -266.3), (437.0, -266.6), (437.0, -253.2), (435.4, -253.2), RECESS[1], RECESS[0]], 3), ([(406.0, -269.0), (406.0, -273.4), (422.0, -273.4), (422.0, -269.0)], 3)):
        shape, z = shapely.Polygon(ring), floor + 3.1
        K.slab(m, orient(shape), z + 0.2, z + 0.85, "concrete", (0.10, 0.10, 0.098))
        if m.far:
            continue
        for a, b in zip(ring[:back], ring[1:back + 1]):
            K.plate(m, a, b, box(-0.06, z, float(np.hypot(*np.subtract(b, a))) + 0.06, z + 1.05), 0.10, -0.12, "mosaic", TILE)
        west, south, east, north = shape.bounds
        for x in np.arange(west + 0.6, east, 0.75):
            rib = shape.intersection(box(x, south + 0.15, x + 0.09, north))
            for part in getattr(rib, "geoms", [rib]):
                if part.geom_type == "Polygon" and part.area > 0.05:
                    m.prism(np.asarray(orient(part).exterior.coords), z + 0.02, z + 0.2, "concrete", (0.15, 0.148, 0.14), bottom=True, solid=False)
        for t in (0.2, 0.5, 0.8):
            spot = (west + (east - west) * t, (south + north) / 2) if east - west > north - south else ((west + east) / 2 + 0.6, south + (north - south) * t)
            K.downlight(m, spot, z + 0.14, 90.0)
    for x in (406.7, 421.3):
        m.prism(K.rect(x, -272.6, 0.5, 0.5), floor - 1.0, floor + 3.3, "concrete", RAW)


def _pier(m, floor: float, foot: float) -> None:
    """Raw concrete around the corner beside the doors, and the plates that tell what the house is."""
    f, side = P.Face(*PIER), P.Face(PIER[1], (435.9, -229.3))
    f.box(m, 2.7, f.length + 0.1, -0.1, 0.22, foot, floor + 8.75, "concrete", RAW)
    side.box(m, -0.1, 1.0, -0.1, 0.22, foot, floor + 8.75, "concrete", RAW)
    f.box(m, 0.75, 2.15, 0.0, 0.03, floor + 1.35, floor + 2.15, "painted_metal", (0.05, 0.052, 0.055), solid=False)
    for words, size, z, font in (("中正堂", 0.17, 1.86, "hei"), ("藝文中心", 0.17, 1.62, "hei"), ("Auditorium", 0.09, 1.46, "latin")):
        K.paint(m, words, (*f.at(0.9, 0.034), floor + z), f.heading, size, font=font, align="left")
    c = P.Face(*CORNER)
    c.box(m, c.length - 0.75, c.length - 0.35, 0.0, 0.04, floor + 0.9, floor + 2.9, "painted_metal", (0.60, 0.60, 0.58), solid=False)
    K.paint(m, "中正堂", (*c.at(c.length - 0.55, 0.045), floor + 2.45), c.heading, 0.3, (0.05, 0.05, 0.05), "kai", vertical=True)
    K.guide_board(m, 438.6, -268.9, m.at(438.6, -268.9), 135.0, "中正堂")


def _motto(m, floor: float) -> None:
    """A frame of white metal around the corner of the house, a few lines like sails in it, and the words."""
    south, corner, white = P.Face(*SOUTH), P.Face(*CORNER), (0.62, 0.62, 0.60)
    left, right, z0, z1 = south.length - 5.9, 2.4, floor + 2.95, floor + 7.35
    for f, s0, s1 in ((south, left, south.length + 0.05), (corner, -0.05, right)):
        for z in (z0, z1):
            f.box(m, s0, s1, 0.0, 0.07, z - 0.05, z + 0.05, "painted_metal", white, solid=False)
    for f, s in ((south, left), (corner, right)):
        f.box(m, s - 0.05, s + 0.05, 0.0, 0.07, z0, z1, "painted_metal", white, solid=False)
    for line in ([(0.2, 6.75), (2.35, 7.2)], [(0.95, 5.65), (0.95, 6.3), (1.75, 6.95), (1.75, 6.15), (0.95, 5.65)], [(1.35, 5.95), (1.35, 7.0)]):
        K.tube(m, [(*corner.at(s, 0.05), floor + z) for s, z in line], 0.028, "painted_metal", white, sides=4)
    for k, words in enumerate(("BE", "THE", "LIGHT", "OF THE", "WORLD")):
        K.write(m, words, (*south.at(left + 0.45, 0.02), floor + 6.45 - 0.66 * k), south.heading, 0.52, 0.06, "painted_metal", white, "latin", "left")


def _terrace(m, floor: float) -> None:
    """The floor before the doors, steps all along it, and boxes of concrete with a hedge."""
    house = [(434.6, -253.8), PIER[0], RECESS[0], CORNER[0], (391.5, -269.0)]
    low, tread, rise = floor - 2.0, 0.36, 0.165
    K.slab(m, orient(shapely.Polygon([*EDGE, *house])), low, floor, "stone", (0.25, 0.245, 0.23))
    side = -K.sideways(EDGE)
    drop = floor - float(min(m.at(*p) for p in EDGE + side * 2.2))
    count = max(1, int(np.ceil(drop / rise - 0.1)))
    for k in range(1, count + 1):
        m.prism(np.concatenate([EDGE + side * tread * k, EDGE[::-1]]), low, floor - rise * k, "concrete", (0.27, 0.262, 0.24), solid=False)
    # The player glides over slopes but hangs on edges.
    near, far = np.c_[EDGE, np.full(len(EDGE), floor - 0.01)], np.c_[EDGE + side * tread * (count + 1), np.full(len(EDGE), floor - rise * (count + 1) - 0.01)]
    for i in range(len(EDGE) - 1):
        m.quad(far[i], far[i + 1], near[i + 1], near[i], "ramp", RAW)
    f = P.Face(EDGE[-1], EDGE[-2])  # rails at the end of the steps, seen by somebody who comes up
    for s in (0.25, 2.1):
        p, q = (*f.at(s, 0.25), floor), (*f.at(s, -tread * count - 0.1), floor - rise * count)
        for h in (0.5, 0.88):
            K.tube(m, [(*p[:2], p[2] + h), (*q[:2], q[2] + h)], 0.024, "painted_metal", K.STAINLESS, sides=5)
        for t in (0.0, 0.5, 1.0):
            r = np.array(p) * (1 - t) + np.array(q) * t
            K.tube(m, [(*r[:2], r[2] - 0.2), (*r[:2], r[2] + 0.88)], 0.024, "painted_metal", K.STAINLESS, sides=4)
    for ring in PLANTERS:
        shape = shapely.Polygon(ring)
        m.prism(np.asarray(orient(shape).exterior.coords), low, floor + 0.52, "concrete", RAW, holes=[np.asarray(orient(shape.buffer(-0.22, join_style="mitre")).exterior.coords)])
        K.lid(m, shape.buffer(-0.2, join_style="mitre"), floor + 0.42, "asphalt", (0.07, 0.055, 0.04))


PLANTERS = ([(423.0, -269.05), (427.95, -269.05), (430.9, -266.15), (432.2, -267.5), (428.75, -270.95), (423.0, -270.95)], [(437.0, -254.3), (439.0, -254.3), (439.0, -243.0), (437.0, -243.0)])
HEDGES = ([(423.6, -270.0), (428.3, -270.0), (431.4, -266.9)], [(438.0, -253.8), (438.0, -243.5)])


def hedges() -> list[dict]:
    """Plants for the boxes. They root in the ground below and reach half a metre over the edge."""
    found = []
    for line, high in zip(HEDGES, (1.55, 2.3)):
        for a, b in zip(line[:-1], line[1:]):
            f = P.Face(a, b)
            found += [{"species": "hedge", "x": float(x), "y": float(y), "height": high, "turn": float(np.arctan2(f.u[1], f.u[0]))} for x, y in (f.at(s) for s in np.arange(0.4, f.length, 0.9))]
    return found
