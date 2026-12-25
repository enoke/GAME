"""人社一館: three storeys around a court that opens to the lawn, with a tower of stairs beside it. The uppermost storey reaches out over walls of dark red tiles.
人社二館: two wings, and between them a dark canopy like the bow of a ship over steps of granite, below a leaning wall of concrete with six small windows.

Their roofs are drawn after the aerial photograph of 2024, see outlines.json, all below them after photographs from the lawn, the courts and the garden.
"""

from __future__ import annotations

import numpy as np
from shapely import MultiPoint, unary_union, voronoi_polygons
from shapely.geometry import LineString, Polygon, box
from shapely.geometry.polygon import orient

from ..nthu import kit as K
from . import parts as P

SH, UNDER = 3.7, 0.45  # metres per storey, and how far the uppermost one hangs below its floor
CREAM, PIER, CLAY, SOFFIT = (0.52, 0.46, 0.345), (0.55, 0.49, 0.375), (0.320, 0.100, 0.092), (0.44, 0.42, 0.37)
GROUND = Polygon([(395.0, -330.9), (395.0, -358.7), (440.3, -358.7), (440.3, -353.5), (446.2, -353.5), (446.2, -347.5), (450.4, -347.5), (450.4, -332.6), (438.5, -332.6), (438.5, -329.3),
                  (431.3, -329.3), (431.3, -343.6), (420.8, -343.6), (420.8, -338.2), (414.4, -338.2), (414.4, -330.9)])
TOWER = box(431.2, -336.0, 438.6, -329.2)
COURT = Polygon([(397.0, -324.6), (431.2, -324.6), (431.2, -343.6), (420.8, -343.6), (420.8, -338.2), (414.4, -338.2), (414.4, -330.9), (397.0, -330.9)])
WAY = (421.6, 425.8)  # where the path from the lawn comes into it
# Points on single walls: of the door, of the closed wing beside it (its front and its side to the court), of its far end, and of the tower.
DOOR, FRONT, FLANK, END, SHAFT = (417.6, -338.2), (404.7, -330.9), (414.4, -334.5), (395.0, -344.0), (434.9, -329.3)

LOOK = dict(wall=CREAM, pier_colour=PIER, surface="mosaic", bay=4.8, pier=0.6, corner=0.5, ledge=0.0, glass=K.FRAME_DARK, division=2, parapet=0.0)
BRICK = dict(wall=CLAY, pier_colour=CLAY, surface="tiles", stripes=(), pipes=False)
SHADE = dict(wall=PIER, stripes=(), pipes=False)


def _floor(m: K.Campus, shape: Polygon) -> float:
    """The ground floor lies level with the lawn before the court. At the other side the ground falls by a storey."""
    base = K.settled(m, shape)
    if base is None:
        base = float(np.median(m.at(np.linspace(400.0, 428.0, 15), np.full(15, -324.0)))) + 0.05
    if m.open is not None:
        m.open.grounds.append((shape, base))
    return base


def site(m: K.Campus, shape: Polygon) -> list[dict]:
    """The court is level, up to its walls and a little below them."""
    x0, _, x1, y1 = COURT.bounds
    return [{"ring": K.rect((x0 + x1) / 2, y1 - 10.5, x1 - x0 + 4.0, 23.0), "height": _floor(m, shape) - 0.06, "fade": 3.0}]


def build(m: K.Campus, shape: Polygon, ground) -> float:
    base = _floor(m, shape)
    first, second, top = (base + k * SH for k in (1, 2, 3))
    red = lambda z0, z1: ((z0, z1, CLAY, "tiles"),)
    K.block(m, GROUND, 1, SH, base=base, blank=(END, SHAFT), sides=((FRONT, dict(BRICK, axes=((0.7, 5.9), (11.2, 12.4)))), (FLANK, dict(BRICK, axes=((0.7, 6.9),))), (END, BRICK), (DOOR, dict(axes=((0.7, 5.7),))), (SHAFT, SHADE)),
            **{**LOOK, "ground": "glass", "head": 1.0, "stripes": red(SH - 1.0, SH)})
    K.block(m, GROUND, 1, SH, base=first, foot=first, blank=(FLANK, END, SHAFT), sides=((FRONT, dict(BRICK, axes=((11.2, 12.4),))), (FLANK, BRICK), (END, BRICK), (DOOR, dict(axes=((0.7, 5.7),))), (SHAFT, SHADE)),
            **{**LOOK, "sill": 1.5, "head": UNDER, "stripes": red(0.0, 1.5)})
    K.block(m, shape, 1, SH, base=second, foot=second - UNDER, blank=((434.9, -329.2),), rail=False, **{**LOOK, "bay": 4.2, "pier": 0.35, "split": 2, "mullion": 0.1, "sill": 1.5, "head": 0.8, "parapet": 0.9, "pipes": False})
    for storeys, z, blank, more in ((2, top, (0, 90), 0.0), (1, top + 2 * SH, (90,), 1.0)):
        K.block(m, TOWER, storeys, SH, base=z, foot=z, inside=False, rail=False, blank=blank, sides=((0, dict(SHADE, axes=((3.4, 6.4),))), (90, SHADE)), **{**LOOK, "bay": 3.6, "pier": 0.8, "sill": 1.5, "head": 0.8, "stripes": red(0.0, 1.5), "parapet": more})
    door = P.Face((420.8, -338.2), (414.4, -338.2))
    K.door(m, *door.at(3.2, 0.02), door.heading, 5.0, base, 2.6)
    if m.far:
        return top
    K.lid(m, shape.difference(GROUND), second - UNDER, "plaster", SOFFIT, up=False)
    for s in (1.4, 5.0):
        K.downlight(m, door.at(s, 1.9), second - UNDER, door.heading)
    K.write(m, "人社一舘", (*door.at(3.2, 0.04), first - 0.42), door.heading, 0.95, 0.05, "painted_metal", (0.50, 0.33, 0.055), "kai")
    # Piers of the frame carry the storey above where the walls stand back.
    front, end = P.Face((414.4, -330.9), (395.0, -330.9)), P.Face((395.0, -330.9), (395.0, -358.7))
    for face, places in ((door, (0.3, 6.1)), (front, (0.3, 6.6, 13.0, 19.1)), (end, (7.0, 14.0, 21.0, 27.5))):
        for s in places:
            face.box(m, s - 0.3, s + 0.3, 0.0, 0.45, base - 1.2, second - UNDER, "mosaic", PIER)
    _court(m, base)
    return top


def _court(m: K.Campus, base: float) -> None:
    """Small white tiles with grey ways across them and thin red lines between; bands of flat broken stones curve through them. A low wall keeps the lawn out."""
    x0, y0, x1, y1 = COURT.bounds
    strip = lambda at, wide, across: box(x0, at - wide / 2, x1, at + wide / 2) if across else box(at - wide / 2, y0, at + wide / 2, y1)
    grey = unary_union([strip(420.2, 0.95, False), strip(426.0, 0.6, False), strip(-330.3, 0.9, True)]).intersection(COURT)
    red = unary_union([strip(x, 0.14, False) for x in (405.0, 411.3, 417.4, 423.3)] + [strip(y, 0.14, True) for y in (-326.9, -333.8, -337.4)]).intersection(COURT).difference(grey)
    stones = unary_union([_arc(*q) for q in ((424.6, -325.2, 2.9, 200.0, 300.0), (419.6, -323.4, 3.6, 175.0, 250.0), (426.2, -329.4, 4.2, 125.0, 225.0), (408.6, -326.2, 3.2, 110.0, 230.0))]).intersection(COURT).difference(unary_union([grey, red]).buffer(0.1))
    K.carpet(m, COURT.difference(unary_union([grey, red, stones])), 0.05, "mosaic", (0.39, 0.38, 0.345), cell=4.0)
    K.carpet(m, grey, 0.05, "mosaic", (0.14, 0.14, 0.145), cell=8.0)
    K.carpet(m, red, 0.05, "tiles", (0.36, 0.125, 0.065), cell=8.0)
    K.carpet(m, stones, 0.055, "concrete", (0.16, 0.15, 0.13), cell=8.0)
    dice = np.random.default_rng(5)
    x0, y0, x1, y1 = stones.bounds
    flags = [q.intersection(stones).buffer(-0.035, join_style="mitre").simplify(0.03) for q in voronoi_polygons(MultiPoint(np.c_[dice.uniform(x0, x1, 1100), dice.uniform(y0, y1, 1100)])).geoms if q.intersects(stones)]
    for k, tone in enumerate(((0.52, 0.48, 0.40), (0.44, 0.33, 0.20), (0.40, 0.385, 0.35))):
        K.carpet(m, unary_union([q for q in flags[k::3] if q.area > 0.02]), 0.07, "stone", tone, cell=8.0)
    for a, b in ((397.0, WAY[0]), (WAY[1], 431.2)):
        line = np.c_[np.linspace(a, b, 8), np.full(8, -324.5)]
        K.wall_along(m, line, np.full(8, base - 1.0), np.full(8, base + 0.34), 0.34, "concrete", (0.27, 0.255, 0.225))
    stool = K.Mesh()
    stool.prism(K.rect(0, 0, 0.42, 0.42), 0.0, 0.44, "tiles", (0.32, 0.25, 0.115))
    seats = [(422.3 + 0.62 * k, -339.6 - 0.55 * (k % 2) - 1.1 * row) for row in (0, 1) for k in range(11)]
    m.stamp(stool, [(*p, base - 0.02) for p in seats], [0.0] * len(seats))
    for p in ((422.0, -337.4), (429.6, -337.2), (430.2, -340.8)):
        m.lathe((*p, base - 0.05), [(0.07, 0.0), (0.07, 0.86), (0.05, 0.9), (0.085, 0.99), (0.0, 1.07)], "painted_metal", (0.03, 0.03, 0.032), segments=7)
    K.guide_board(m, 428.2, -322.6, m.at(428.2, -322.6), -20.0, "人社一館")


def _arc(x: float, y: float, radius: float, start: float, end: float) -> Polygon:
    turn = np.radians(np.linspace(start, end, 14))
    return LineString(np.c_[x + radius * np.sin(turn), y + radius * np.cos(turn)]).buffer(0.65, cap_style="flat")


# ---------------------------------------------------------------- 人社二館

HIGH, STEPS, RISER = 3.9, 9, 0.15  # metres per storey; the steps up to its door
EAST, WING = 561.5, -380.3  # the wall with the door, and the long wing to the right of it
CANOPY = box(553.8, WING, EAST, -368.8)
WELL, ANNEX = box(EAST - 1, -381.8, 573.0, -371.5).union(box(EAST - 1, -371.6, 565.0, -366.0)), box(576.5, -402.0, 595.0, -391.0)  # they have two storeys only
PALE = [(531.3, -384.2), (526.8, -387.0), (526.8, -395.2), (537.0, -395.2)]
EDGE = P.Face((521.0, -352.0), (505.5, -373.8))  # of the square, where broad stairs lead down to the garden
FLIGHTS = ((7.5, 14.9), (18.9, 26.3))  # along it, with a planted slope between
PALMS = ((526.0, -356.6), (533.2, -356.6), (540.6, -356.6), (552.4, -356.6))  # in beds with a pale kerb to sit on
PLAZA = Polygon([(521.0, -352.0), (568.2, -352.0), (568.2, -366.2), (EAST, -366.2), (EAST, WING), (537.0, WING), (533.5, -380.9), (512.0, -380.0), (505.5, -373.8)]).difference(unary_union([box(x - 1.7, y - 1.5, x + 1.7, y + 1.5) for x, y in PALMS]))
PAVED = PLAZA.union(unary_union([Polygon(EDGE.ring(a - 0.3, b + 0.3, -0.5, 5.6)) for a, b in FLIGHTS]))
SHELL = dict(wall=(0.49, 0.43, 0.29), pier_colour=(0.51, 0.45, 0.31), surface="plaster", bay=5.0, pier=0.55, corner=0.6, split=2, mullion=0.08, glass=K.FRAME_WHITE, units=0.10, depth=0.35)
SLATE, GRAVEL, DARK = (0.105, 0.108, 0.110), (0.30, 0.295, 0.28), (0.105, 0.092, 0.078)
WINDOWS = tuple((0.5 + 2.65 * k, 2.7 + 2.65 * k) for k in range(9))  # of the long wing


def _landing(m: K.Campus, shape: Polygon) -> float:
    """The floor behind the door, nine steps above the square."""
    base = K.settled(m, shape)
    if base is None:
        base = float(np.median(m.at(np.linspace(530.0, 548.0, 10), np.full(10, -366.0)))) + STEPS * RISER + 0.06
    if m.open is not None:
        m.open.grounds.append((shape, base))
    return base


def plants(mark: str) -> list[dict]:
    """Bushes on the slopes beside the stairs, which the map does not know. The palms of the square are in planting.py."""
    rows = [[EDGE.at(s, out).tolist() for out in (0.5, 5.0)] for s in (1.2, 2.7, 4.2, 5.7, 15.9, 16.9, 17.9)]
    return [{"kind": "barrier", "type": "hedge", "shape": "line", "points": row, "holes": [], "tags": {mark: "nycu"}} for row in rows]


def second_site(m: K.Campus, shape: Polygon) -> list[dict]:
    """The square is level, and so is the foot of its stairs, 16 steps lower. Between the two the ground stays below the steps."""
    ring, z = PLAZA.intersection(Polygon(EDGE.ring(-20.0, 60.0, -80.0, -3.0))), _landing(m, shape) - STEPS * RISER
    return [{"ring": np.asarray(ring.exterior.coords)[:, :2], "height": z - 0.06, "fade": 4.0}, {"ring": np.array(EDGE.ring(5.0, 29.0, 5.2, 9.0)), "height": z - 2.62, "fade": 2.5}]


def second(m: K.Campus, shape: Polygon, ground) -> float:
    base = _landing(m, shape)
    f, top = P.Face((EAST, -366.2), (EAST, WING)), base + 3 * HIGH
    link, blind = f.at(7.0), tuple((np.add(a, b) / 2).tolist() for a, b in zip(PALE[:-1], PALE[1:]))
    wing, flank, stair = (549.2, WING), (568.2, -360.5), ((534.55, -382.2), (532.4, -382.3))
    bronze, red = dict(glass=K.FRAME_DARK, units=0.0, pipes=False), ((0.0, 0.98, CLAY, "tiles"),)
    beside = (flank, dict(bronze, axes=((5.0, 7.8), (8.3, 10.9))))
    turn = tuple((spot, dict(bronze, stripes=(), sill=0.1, head=HIGH - 1.75, axes=((0.12, 3.1),))) for spot in stair)  # windows around the corner light the landings
    plain = {**SHELL, "parapet": 0.0, "head": 0.85}
    K.block(m, shape, 1, HIGH, base=base, blank=(*blind, *stair), sides=((link, dict(bronze, ground="glass", stripes=(), head=0.0, split=1, division=3, axes=((0.5, 3.1), (3.7, 10.3), (10.9, 13.5)))), (wing, dict(axes=WINDOWS[3:])), beside), **plain)
    middle = shape.difference(box(EAST - 1.0, WING, EAST + 1.4, -366.2))
    K.block(m, middle, 1, HIGH, base=base + HIGH, foot=base + HIGH, below=shape, blank=(*blind, (EAST + 1.4, -373.0)), sides=((wing, dict(axes=WINDOWS)), beside, *turn, *((spot, dict(stripes=())) for spot in blind)), **{**plain, "stripes": red})
    upper = shape.difference(WELL).difference(ANNEX)
    K.block(m, orient(max(getattr(upper, "geoms", [upper]), key=lambda g: g.area)), 1, HIGH, base=base + 2 * HIGH, foot=base + 2 * HIGH, below=shape, blank=blind,
            sides=((wing, dict(axes=WINDOWS)), beside, *turn), **{**SHELL, "sill": 1.2, "head": 0.95, "pier": 0.35, "parapet": 0.95})
    for low in (box(EAST + 3.4, -380.4, 573.0, -371.5), ANNEX.intersection(shape)):
        K.lid(m, low, base + 2 * HIGH + 0.02, "concrete", K.ROOF)
    tower = Polygon([(531.3, -390.4), (531.3, -383.6), (533.5, -381.0), (535.6, -383.4), (535.6, -390.4)][::-1])
    K.block(m, orient(tower), 1, 4.6, base=top, foot=top, inside=False, rail=False, blank=range(0, 360, 15), **{**SHELL, "parapet": 0.4, "pipes": False, "units": 0.0})
    K.door(m, *f.at(7.0, 0.02), f.heading, 6.6, base, 2.5)
    K.slab(m, CANOPY, base + 3.1, base + 4.75, "tiles", SLATE)
    for k in range(STEPS)[::STEPS - 1 if m.far else 1]:  # they turn around the corner, with a landing on half their height
        out = 0.36 * k + (1.5 if k > 3 else 0.0)
        K.slab(m, box(553.4 - out, WING, EAST, -368.4 + out), base - 1.8, base - RISER * k, "concrete", GRAVEL)
    _bow(m, f, base, top)
    f.box(m, 0.0, f.length, -0.3, -0.06, base + HIGH - 0.02, base + 5.05, "glass", (0.02, 0.022, 0.025), solid=False)
    square = base - STEPS * RISER
    K.slab(m, orient(PLAZA), square - 1.6, square, "concrete", DARK)
    for a, b in FLIGHTS:
        K.stairs(m, *EDGE.at((a + b) / 2, -0.3), EDGE.heading, b - a, square, "concrete", DARK, tread=0.30, landing=0.3)
    if m.far:
        return top
    _square(m, square)
    west = P.Face((553.8, -368.8), (553.8, WING))
    K.write(m, "人社二館", (*west.at(8.6, 0.04), base + 3.55), west.heading, 0.85, 0.06, "painted_metal", (0.50, 0.33, 0.055), "kai")
    K.lid(m, CANOPY.buffer(-0.12, join_style="mitre"), base + 3.12, "wood", (0.050, 0.026, 0.013), up=False)
    for y in np.arange(WING + 0.3, -369.0, 0.42):  # slats of wood below the canopy
        K.slab(m, box(553.95, y, EAST - 0.05, y + 0.06), base + 2.98, base + 3.12, "wood", (0.150, 0.072, 0.034), solid=False)
    for y in (-378.0, -374.0, -370.6):
        K.downlight(m, (557.6, y), base + 2.98, f.heading)
    for s, wide in ((0.25, 0.5), (3.4, 0.6), (10.6, 0.6), (13.8, 0.5)):
        f.box(m, s - wide / 2, s + wide / 2, 0.0, 0.30, base - 1.8, base + (3.1 if s > 5 else 5.05), "tiles", CLAY)
    for s in (1.15, 1.8, 2.45):
        f.box(m, s - 0.03, s + 0.03, -0.06, 0.02, base + HIGH - 0.02, base + 5.05, "painted_metal", K.FRAME_DARK, solid=False)
    K.lid(m, box(553.6, WING, EAST, -368.6), base + 0.012, "stone", (0.20, 0.195, 0.185))
    side = P.Face((EAST, WING), (537.0, WING))
    side.box(m, 0.3, 7.7, 0.0, 0.06, base, base + 3.0, "marble", (0.235, 0.085, 0.055))
    K.write(m, "館 生 新", (*side.at(4.4, 0.07), base + 1.95), side.heading, 0.42, 0.03, "painted_metal", (0.50, 0.33, 0.055), "kai")
    side.box(m, 3.3, 5.5, 0.06, 0.075, base + 0.9, base + 1.65, "painted_metal", (0.20, 0.125, 0.035), solid=False)
    side.box(m, 8.4, side.length - 0.4, 0.05, 0.12, base - 1.7, base - 0.15, "wood", (0.17, 0.10, 0.06), solid=False)
    K.tube(m, [(EAST - 0.2, -364.2, base + 0.85), (553.6, -364.2, base + 0.55), (549.2, -363.8, base - 0.55), (549.2, -363.8, base - 1.4)], 0.03, "painted_metal", (0.33, 0.33, 0.32), sides=5)


def _bow(m: K.Campus, f: P.Face, base: float, top: float) -> None:
    """The leaning wall over the door hides the roof behind it. Its small windows stand out of the slope in boxes."""
    low, high, lean, wall = base + 5.0, top + 0.95, 3.9, (0.50, 0.44, 0.30)
    at = lambda s, out, z: (*f.at(s, out), z)
    long = f.length
    m.quad(at(0, 0.35, low), at(long, 0.35, low), at(long, -lean, high), at(0, -lean, high), "plaster", wall)
    m.quad(at(0, -lean, high), at(long, -lean, high), at(long, -lean - 0.5, high), at(0, -lean - 0.5, high), "plaster", wall)
    m.quad(at(long, -0.3, low), at(0, -0.3, low), at(0, -lean - 0.5, high), at(long, -lean - 0.5, high), "plaster", wall)
    m.quad(at(0, -0.3, low), at(long, -0.3, low), at(long, 0.35, low), at(0, 0.35, low), "plaster", wall)
    m.add([at(0, 0.35, low), at(0, -lean, high), at(0, -lean - 0.5, high), at(0, -lean - 0.5, low)], [[0, 1, 2], [0, 2, 3]], "plaster", wall)
    m.add([at(long, 0.35, low), at(long, -lean, high), at(long, -lean - 0.5, high), at(long, -lean - 0.5, low)], [[0, 2, 1], [0, 3, 2]], "plaster", wall)
    if m.far:
        return
    slope = lambda z: 0.35 - (lean + 0.35) * (z - low) / (high - low)
    z0, z1 = low + 2.2, low + 3.4
    for s in np.linspace(2.4, long - 2.6, 6):
        f.box(m, s - 0.42, s + 0.42, slope(z1) - 0.2, slope(z0) + 0.12, z0, z1, "plaster", wall, solid=False)
        f.trim(m, s - 0.30, s + 0.30, slope(z0) + 0.13, z0 + 0.12, z1 - 0.12, (0.02, 0.022, 0.025), "glass")


def _square(m: K.Campus, z: float) -> None:
    """Fields of dark gravel, some of them ochre, between double bands of smooth concrete, and the kerbs of the beds with the palms."""
    open_floor = PLAZA.difference(box(548.6, WING, EAST, -363.9))
    xs, ys = 521.7 + 3.52 * np.arange(-5, 14), -362.0 + 3.6 * np.arange(-6, 4)
    bands = [box(x + e - 0.11, -385.0, x + e + 0.11, -350.0) for x in xs for e in (-0.17, 0.17)] + [box(500.0, y + e - 0.11, 570.0, y + e + 0.11) for y in ys for e in (-0.17, 0.17)]
    for band in bands:  # one by one, because a grid in one piece has thousands of triangles
        K.lid(m, band.intersection(open_floor), z + 0.012, "concrete", (0.155, 0.142, 0.125))
    dice = np.random.default_rng(3)
    fields = [box(x + 0.3, y + 0.3, x + 3.22, y + 3.3) for x in xs for y in ys]
    for tone, share in (((0.24, 0.175, 0.105), 0.10), ((0.16, 0.14, 0.115), 0.35)):
        K.lid(m, unary_union([q for q in fields if dice.uniform() < share and open_floor.contains(q)]), z + 0.012 if share > 0.2 else z + 0.018, "concrete", tone)
    for x, y in PALMS:
        ring = np.array([(x - 1.7, y - 1.5), (x + 1.7, y - 1.5), (x + 1.7, y + 1.5), (x - 1.7, y + 1.5), (x - 1.7, y - 1.5)])
        K.wall_along(m, ring, z - 0.4, z + 0.42, 0.34, "concrete", (0.42, 0.41, 0.385))
        K.slab(m, box(x - 1.6, y - 1.4, x + 1.6, y + 1.4), z - 0.4, z + 0.30, "grass", (0.070, 0.056, 0.040))
