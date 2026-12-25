"""Buildings with a shape of their own in the northern half: around the lawn, the lake and the sports grounds."""

from __future__ import annotations

import numpy as np
from shapely import contains_xy
from shapely.affinity import scale, translate
from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import nearest_points, unary_union

from ...indoors.house import whole
from . import kit as K
from .buildings import ASH, OLD_WHITE, RIBBON, SHEET, STEPPED, TABLE, WARD, mass, raise_block

ROSE = (0.51, 0.430, 0.425)  # the paler of the two tiles
TILE = dict(wall=K.PINK, surface="tiles", bay=3.3, pier=1.5, sill=1.05, head=0.75, depth=0.35, split=2, mullion=0.18, stripes=((0.30, 0.46, ROSE), (0.72, 0.88, ROSE)))
PAIRS = {**TILE, "bay": 6.4, "pier": 3.1, "mullion": 0.8, "sill": 1.1, "corner": 1.4}  # two windows and a piece of plain wall, as at both houses of chemistry
TEAL = (0.030, 0.095, 0.100)  # coated glass of the nineties
CLEAN = (0.70, 0.695, 0.67)  # the white of the three 綜合大樓
CRATE = dict(wall=CLEAN, bay=2.35, pier=0.55, sill=1.0, head=0.5, depth=0.7, corner=3.4, ledge=0.0, pipes=False)


def _half(shape: Polygon, a, b) -> Polygon:
    """The part of a shape to the left of the line a -> b."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    u = (b - a) / np.hypot(*(b - a))
    n = np.array([-u[1], u[0]])
    part = shape.intersection(Polygon([a - u * 500, b + u * 500, b + u * 500 + n * 500, a - u * 500 + n * 500]))
    return max(getattr(part, "geoms", [part]), key=lambda p: p.area)


def _floor(m: K.Campus, shape: Polygon) -> float:
    return K.level(m, shape)


def _stepped(m: K.Campus, shape: Polygon, name: str, base: float, roof=K.ROOF, **look) -> tuple[float, float]:
    """The blocks of a house with the steps of the survey. Returns the height of its storeys and of its roof."""
    storeys, sh = STEPPED[name]
    _, spec = mass(m, shape, {"storeys": storeys, "sh": sh, "roof": roof, "look": look}, name, base)
    return spec["sh"], base + spec["storeys"] * spec["sh"]


def _blades(m: K.Campus, hall: Polygon, top: float) -> None:
    """Girders under a roof of glass, and blades above it that keep half of the sun out."""
    u, n = np.array([0.628, 0.778]), np.array([0.778, -0.628])
    x0, y0, x1, y1 = hall.bounds
    middle, reach, inner = np.array([(x0 + x1) / 2, (y0 + y1) / 2]), np.hypot(x1 - x0, y1 - y0) / 2, hall.buffer(-0.2)
    for way, across, pitch, wide, deep, up in ((n, u, 3.0, 0.22, 0.4, 0.2), (u, n, 1.0, 0.38, 0.05, 0.6)):
        for s in np.arange(-reach, reach, pitch):
            line = LineString([middle + across * s - way * reach, middle + across * s + way * reach]).intersection(inner)
            for part in getattr(line, "geoms", [line]):
                if part.length > 0.3:
                    a, b = part.coords[0], part.coords[-1]
                    m.beam((*a, top + up), (*b, top + up), wide, deep, "painted_metal", K.DARK, solid=False)


def library(m: K.Campus, shape: Polygon) -> None:
    """旺宏館, the 學習資源中心: a curved house of brick in front, a white one with galleries of concrete at its ends behind, and glass between them."""
    brick, grey = (0.30, 0.235, 0.175), (0.30, 0.285, 0.255)
    base, sh = _floor(m, shape), 4.2
    oval = Polygon(K.circle(0, 0, 1, 72))
    oval = translate(scale(oval, 25.0, 17.0, origin=(0, 0)), 17.0, 525.5)
    a, b, c, d = np.array([-43.0, 552]), np.array([-17.0, 533]), np.array([48.0, 548]), np.array([65.0, 572])  # the ends of the white house towards the road and towards the lawn
    white = Polygon([(7, 614), a, b, (3.5, 559), (24, 562), c, d])
    hall = shape.union(oval).difference(white).difference(oval).buffer(-0.3).buffer(0.3)
    hall = max(getattr(hall, "geoms", [hall]), key=lambda p: p.area)
    _auditorium(m, oval, base, sh, brick)
    _outer_stair(m, oval, base, brick)
    _, top = K.block(m, hall, 4, sh, base=base, wall=K.DARK, surface="painted_metal", glass=K.FRAME_DARK, bay=2.8, pier=0.12, sill=0.12, head=0.10, depth=0.12, corner=0.12, parapet=0.2, cover="glass", roof=(0.045, 0.05, 0.055))
    if not m.far:
        _blades(m, hall, top)
    K.entrance(m, hall, -6.2, 540.0, base, sh, 3.4, 2.4, 3.2, K.DARK, "painted_metal", sign="旺宏館", ink=(0.62, 0.62, 0.60))
    # The white house stands on round columns at both ends. Its lower storeys are glass there.
    ends = [(p, q, (q - p) / np.hypot(*(q - p)), K.outward(K.compass(p, q))) for p, q in ((a, b), (c, d))]
    lower = white
    for (p, q, _, out), back in zip(ends, (7.0, 5.0)):
        lower = _half(lower, p - out * back, q - out * back)
    K.block(m, lower, 2, sh, base=base, wall=ASH, bay=2.8, pier=0.14, sill=0.2, head=0.2, depth=0.2, corner=0.4, parapet=0.0)
    K.lid(m, white.difference(lower), base + 8.38, "wood", K.PLANK, up=False)
    floor = base + 2 * sh
    for (p, _, u, out), places in zip(ends, ((3.0, 10.7, 18.4, 26.1, 30.6), (4.0, 12.0, 20.0, 27.5))):
        for s in places:
            x, y = p + u * s - out * 1.6
            m.lathe((x, y, m.at(x, y) - 0.8), [(0.62, 0), (0.62, floor - m.at(x, y) + 0.8)], "concrete", (0.42, 0.41, 0.385), segments=20)
    # Three storeys of galleries are cut out of each end, two metres deep. Beside them small windows look towards the road and long ribbons towards the lawn.
    at = lambda end, s, t: ends[end][0] + ends[end][2] * s + ends[end][3] * t
    cuts = ((0, 13.0, 40.0), (1, -9.0, 12.9))
    upper = white
    for end, s0, s1 in cuts:
        upper = upper.difference(Polygon([at(end, s0, -2.0), at(end, s1, -2.0), at(end, s1, 3.0), at(end, s0, 3.0)]))
    glass = dict(surface="painted_metal", wall=K.DARK, bay=1.8, pier=0.10, sill=0.12, head=0.45, depth=0.12, corner=0.12)
    look = dict(wall=CLEAN, surface="painted_metal", bay=9.0, pier=3.4, sill=1.4, head=1.2, depth=0.4, pipes=False)
    road, lawn, side, inner = at(0, 6.0, 0), at(1, 20.0, 0), (d + (7.0, 614.0)) / 2, [(at(0, 20.0, -2.0), glass), (at(1, 6.0, -2.0), glass)]
    ribbon = lambda *axes: dict(axes=list(axes), sill=1.25, head=1.65)
    K.block(m, white, 1, sh, base=floor, foot=floor - 0.35, blank=(road, lawn), parapet=0.0, **look)
    K.block(m, white, 1, sh, base=floor + sh, foot=floor + sh, parapet=0.0, sides=((road, ribbon((0.4, 26.0))), (lawn, ribbon((4.6, 23.2))), (side, ribbon((18.5, 47.0), (52.5, 65.0)))), **look)
    small = lambda *places: dict(axes=[(s, s + 0.8) for s in places], sill=1.7, head=1.4)
    K.block(m, upper, 1, sh, base=floor + 2 * sh, foot=floor + 2 * sh, parapet=0.0, sides=((road, small(2.4, 9.6)), (lawn, dict(axes=[(10.1, 16.2)], sill=0.8, head=0.9, depth=0.8)), (side, dict(axes=[(0.3, 3.6), (18.5, 47.0), (52.5, 65.0)], sill=0.8, head=0.9, depth=0.8)), *inner), **look)
    _, top = K.block(m, upper, 2, sh, base=floor + 3 * sh, foot=floor + 3 * sh, roof=(0.10, 0.10, 0.10), parapet=1.2, sides=((road, small(4.8, 8.2)), (lawn, ribbon((3.8, 16.2))), (side, ribbon((0.3, 6.0), (18.5, 47.0), (52.5, 65.0))), *inner), **look)
    piece = lambda end, s0, s1, t0, t1, low, high, surface, colour: K.slab(m, Polygon([at(end, s0, t1), at(end, s1, t1), at(end, s1, t0), at(end, s0, t0)]), low, high, surface, colour)
    for end, s0, s1, fins in ((0, 13.0, float(np.hypot(*(b - a))), np.arange(13.5, 29.6, 1.78)), (1, 0.0, 12.9, np.arange(1.0, 12.6, 1.78))):
        for i in range(2, 6):
            z = floor + sh * i
            piece(end, s0 - (0.6 if end else 0.0), s1, -2.0, 0.35, z - 0.38, z + (0.3 if i == 5 else 0.0), "concrete", grey)
            for s in fins if i < 5 else ():
                piece(end, s, s + 0.28, -1.6, 0.05, z, z + sh - 0.38, "concrete", grey)
        piece(end, s0, s1, -0.22, 0.0, top + 0.3, top + 1.2, "painted_metal", CLEAN)
    K.plate(m, d, white.exterior.coords[0], box(11.0, floor + 0.6, 17.6, top - 1.6), 0.02, 0.0, "tiles", (0.13, 0.125, 0.12))
    piece(1, 12.9, 14.2, 0.0, 0.35, floor + 2 * sh, top + 0.3, "concrete", grey)
    K.roof_boxes(m, top, [(-18, 556, 10, 8, 3.2, 51)], "plaster", (0.20, 0.195, 0.19))
    K.roof_boxes(m, top, [(57, 572.8, 7, 9, 4.2, 51)], "tiles", (0.13, 0.125, 0.12))
    K.roof_boxes(m, top, [(14, 582, 34, 12, 3.4, 51)], "plaster", CLEAN)
    K.slab(m, K.rect(14, 582, 39, 17, 51), top + 3.4, top + 3.8, "painted_metal", CLEAN)
    for x, y in ((-20, 573), (-9, 566)):
        K.solar(m, x, y, 13, 11, 51, top + 0.6)
    K.solar(m, 23, 566, 16, 10, 51, top + 0.6)
    x, y = -15.5, 517.0  # the wall with the name, by the road
    line = K.curve([(-22, 520.5), (-15.5, 517), (-9, 512)], 1.5)
    z = m.at(*line.T)
    K.wall_along(m, line, z - 0.6, float(z.max()) + 1.15, 0.5, "concrete", K.CONCRETE)
    K.write(m, "學習資源中心　旺宏館", (*(np.array([x, y]) + K.outward(208) * 0.27), float(z.max()) + 0.42), 208, 0.52, depth=0.04, colour=K.DARK, font="kai")


def _auditorium(m: K.Campus, oval: Polygon, base: float, sh: float, brick) -> None:
    """The curved house: three storeys of brick over a ground floor of glass and white pillars, a recessed balcony, and a storey of glass under a wide roof with six corners that rises to the north."""
    K.rooms(m, oval, base, 4, sh)
    middle, top = np.array(oval.centroid.coords[0]), base + 4 * sh
    turn = lambda x, y: float(np.degrees(np.arctan2((y - middle[1]) / 17.0, (x - middle[0]) / 25.0)) % 360)
    ring = K.corners(oval, 0.02)
    plain = dict(wall=brick, surface="tiles", ledge=0.0, pipes=False, corner=0.05, bay=9.0, parapet=0.0)
    for a, b in zip(ring, np.roll(ring, -1, 0)):
        t = turn(*(a + b) / 2)
        south, pair = 194 < t < 346, 216 < t < 231
        K.facade(m, a, b, base, m.at(*(a + b) / 2) - 1.0, 1, sh, **plain, ground="glass", head=0.5, depth=0.5, blank=not south, note=t < 239)
        K.facade(m, a, b, base + sh, base + sh, 1, sh, **plain, sill=1.4, head=1.3, depth=0.3, blank=not (pair or 233.5 < t < 251))
        balcony = 233.5 < t < 296
        K.facade(m, a, b, base + 2 * sh, base + 2 * sh, 1, sh, **{**plain, "wall": CLEAN if balcony else brick, "surface": "plaster" if balcony else "tiles"}, sill=1.1 if balcony else 1.4, head=0.6 if balcony else 1.3, depth=1.0 if balcony else 0.3, blank=not (pair or balcony))
        K.facade(m, a, b, base + 3 * sh, base + 3 * sh, 1, sh, **plain, sill=0.95, head=0.2, depth=0.9, blank=not south)
    for t in (203, 212, 221, 230, *range(243, 340, 8)):
        x, y = middle + np.array([25.0, 17.0]) * (np.cos(np.radians(t)), np.sin(np.radians(t)))
        out = np.array([(x - middle[0]) / 25.0 ** 2, (y - middle[1]) / 17.0 ** 2])
        K.slab(m, K.rect(x, y, 0.55, 1.3, np.degrees(np.arctan2(out[0], out[1])) + 180), m.at(x, y) - 0.6, base + sh - 0.45, "plaster", K.WHITE)
    # The roof leans up to the north, wood below and metal above, with the tower of the lift through it.
    K.lid(m, oval, top, "concrete", (0.12, 0.115, 0.11))
    cover = K.orient(Polygon([middle + np.array([25.0, 17.0]) * 1.18 * (np.cos(t), np.sin(t)) for t in np.radians(range(10, 370, 60))]))
    high = lambda p: top + 0.18 + 0.06 * (np.asarray(p, float).reshape(-1, 2)[:, 1] - 507.0)
    flat = K._cut(cover.wkb)
    order = np.arange(len(flat)).reshape(-1, 3)
    m.add(np.c_[flat, high(flat)], order, "roof_metal", (0.34, 0.34, 0.335))
    m.add(np.c_[flat, high(flat) - 0.35], order[:, ::-1], "wood", K.PLANK)
    for line, low, up, surface, colour in ((np.asarray(cover.exterior.coords), lambda p: high(p) - 0.36, high, "painted_metal", (0.10, 0.10, 0.105)), (np.vstack([ring, ring[:1]]), lambda p: np.full(len(p), top - 0.01), lambda p: np.maximum(high(p) - 0.3, top), "painted_metal", K.DARK)):
        z0, z1 = low(line), up(line)
        for i in range(len(line) - 1):
            m.quad((*line[i], z0[i]), (*line[i + 1], z0[i + 1]), (*line[i + 1], z1[i + 1]), (*line[i], z1[i]), surface, colour)
    K.slab(m, K.rect(14, 531, 7, 6), top, base + 22.0, "tiles", brick)


def _outer_stair(m: K.Campus, oval: Polygon, base: float, colour) -> None:
    """The stair that climbs along the curve of the oval behind a solid wall of brick, from the road to the second floor. Beyond its foot the wall floats."""
    line = K.along(np.asarray(oval.buffer(1.35).exterior.coords)[::-1, :2], 1.0)
    south = np.flatnonzero((line[:, 1] < 516) & (line[:, 0] > 3) & (line[:, 0] < 33))
    line = line[south[np.argsort(line[south, 0])]]
    run = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(line, axis=0).T))])
    ground = m.at(*line.T)
    walk = np.maximum(base + np.clip((run - 1.0) * 0.52, 0, 8.4), ground + 0.03)
    low = np.where(run < 9.0, ground - 0.4, np.maximum(ground - 0.4, ground[0] + (run - 9.0) * 0.52))
    low = np.minimum(low, walk - 0.4)
    K.ribbon(m, line, walk, 1.15, -1.15, "concrete", K.CONCRETE)
    K.ribbon(m, line, low, -1.15, 1.15, "plaster", K.WHITE, solid=False)
    K.wall_along(m, line - K.sideways(line) * 1.2, low, walk + 1.1, 0.24, "tiles", colour)
    end = line[-1] - line[-2]
    K.wall_along(m, np.array([line[-1] + K.sideways(line)[-1] * t for t in (-1.2, 1.2)]) + end * 0.05, low[-1], walk[-1] + 1.1, 0.24, "tiles", colour)
    x, y = line[-5] + K.sideways(line)[-5] * 1.33
    K.door(m, x, y, K.compass(line[-5], line[-4]), 1.8, base + 8.4, 2.4, real=False)


def chemistry(m: K.Campus, shape: Polygon) -> None:
    """化學館: seven storeys of pink tiles and a high parapet, a crown over the middle, a wing with ribbons of blue glass over a lower front, and a spiral stair at its end."""
    base, sh, crest = _floor(m, shape), 4.4, 4.4
    low = shape.intersection(Polygon([(100, 645), (141.5, 619), (155, 641), (128, 664), (118, 672)]))
    low = max(getattr(low, "geoms", [low]), key=lambda p: p.area)
    high = shape.difference(low.buffer(0.05)).difference(Polygon([(138.0, 626.0), (149.6, 622.9), (153.4, 628.0), (146.4, 633.2)]))  # an open passage before the tower
    high = max(getattr(high, "geoms", [high]), key=lambda p: p.area).simplify(0.7)
    look = {**PAIRS, "head": 1.45, "parapet": crest, "division": 6}
    front = K.front(high, 217, near=(165, 611))
    c = 21.2  # the middle of the crown
    axes = [(5.4, 6.9), (8.9, 10.4), (11.8, 13.3), (c - 5.2, c - 3.7), (c - 2.4, c - 0.9), (c + 1.5, c + 3.0), (c + 4.3, c + 5.8), (29.8, 31.3), (32.4, 33.9), (35.0, 36.4)]
    K.block(m, low, 3, sh, base=base, roof=K.TERRACOTTA, over=high, **{**look, "parapet": 1.9})
    _, top = K.block(m, high, 7, sh, base=base, sides=[(tuple((front[0] + front[1]) / 2), {"axes": axes, "split": 1})], rail=False, **look)
    tower = Polygon([(151.8, 629.2), (146.4, 633.2), (159.6, 650.8), (165.0, 646.8)]).buffer(0.1, join_style="mitre")
    K.slab(m, tower.difference(tower.buffer(-0.4, join_style="mitre")), top, top + crest + 3.4, "tiles", K.PINK)
    K.lid(m, tower.buffer(-0.35, join_style="mitre"), top + crest + 2.6, "concrete", K.ROOF)
    for part in whole(tower.difference(high.buffer(0.02))):  # what stands out before the wall below
        K.slab(m, part, base + 3 * sh, top + 0.02, "tiles", K.PINK)
    dark, frame = (0.040, 0.046, 0.052), (0.10, 0.11, 0.115)
    a, b = K.front(tower, 217)
    wide = float(np.hypot(*(b - a)))
    for i in range(3, 7):  # small balconies at the edge of the tower
        K.plate(m, a, b, box(wide - 2.4, base + sh * i - 0.1, wide - 0.4, base + sh * i + 1.1), 1.3, 0.0, "concrete", K.PALE)
        K.plate(m, a, b, box(wide - 2.1, base + sh * i + 0.9, wide - 0.7, base + sh * i + 2.3), 0.05, 0.0, "glass", TEAL)
    a, b = K.front(high, 215, near=(140, 655))
    wide = float(np.hypot(*(b - a)))
    K.plate(m, a, b, box(0.6, base + sh * 3 + 0.4, wide - 0.4, base + sh * 7 - 0.4), 0.10, 0.0, "painted_metal", dark)
    for i in range(3, 7):  # the laboratories look out over the lower roof through long ribbons of coated glass
        K.plate(m, a, b, box(1.0, base + sh * i + 1.0, wide - 0.8, base + sh * i + 3.1), 0.14, 0.05, "glass", TEAL)
        for x in np.arange(1.0, wide - 0.7, 1.45):
            K.plate(m, a, b, box(x - 0.035, base + sh * i + 1.0, x + 0.035, base + sh * i + 3.1), 0.19, 0.14, "painted_metal", frame, solid=False)
    a, b = K.front(high, 37)  # towards 光復路 a shaft of glass at the corner
    u, out = (b - a) / np.hypot(*(b - a)), K.outward(K.compass(a, b))
    turn = np.linspace(-1, 1, 9)
    bow = np.array([a + u * (5.2 + 3.4 * t) + out * 1.5 * (1 - t * t) for t in turn])
    z0, z1 = base + 4.6, top + crest - 5.0
    for p, q in zip(bow[:-1], bow[1:]):
        m.quad((*p, z0), (*q, z0), (*q, z1), (*p, z1), "glass", TEAL)
        m.beam((*p, z0), (*p, z1), 0.09, 0.12, "painted_metal", K.STEEL, solid=False)
        for z in np.arange(z0, z1, 2.2):
            m.beam((*p, z), (*q, z), 0.09, 0.10, "painted_metal", K.STEEL, solid=False)
    for z, up in ((z0, False), (z1, True)):
        K.lid(m, bow, z, "tiles", K.PINK, up=up)
    a, b = front
    K.plate(m, a, b, box(0.0, base + sh, 4.1, top + crest - 0.9), 0.10, 0.0, "painted_metal", dark)  # the dark joint beside the tower
    for i in range(1, 7):
        K.plate(m, a, b, box(0.8, base + sh * i + 1.2, 3.7, base + sh * i + 2.8), 0.14, 0.05, "glass", TEAL)
    for x in (1.77, 2.73):
        K.plate(m, a, b, box(x - 0.03, base + sh, x + 0.03, top + crest - 0.9), 0.17, 0.10, "painted_metal", frame, solid=False)
    # The crown: posts at both sides, a flat arch between them, and two panels that hang before the highest windows.
    rim, half = top + crest, 7.1
    arch = LineString([(c + (half + 0.3) * t, rim - 0.5 + 2.4 * (1 - t * t)) for t in np.linspace(-1, 1, 13)])
    K.plate(m, a, b, Polygon(arch.coords), 0.75, -0.5, "tiles", K.PINK)
    K.plate(m, a, b, arch.buffer(0.17, cap_style="flat"), 0.95, -0.7, "plaster", K.PALE)
    portal_top = base + 4 * sh + 0.9
    for x, wide, out, high_ in ((c - half, 0.8, 1.15, rim - 0.3), (c + half, 0.8, 1.15, rim - 0.3), (c + 0.3, 0.45, 1.05, rim + 1.6)):
        K.plate(m, a, b, box(x - wide / 2, portal_top, x + wide / 2, high_), out, 0.0, "plaster", K.PALE)
    for x0, x1 in ((c - 6.0, c - 0.3), (c + 0.9, c + 6.4)):
        panel = box(x0, base + 6 * sh - 0.7, x1, rim - 0.9)
        for s0, s1 in axes[3:7]:
            panel = panel.difference(box(s0 - 0.05, base + 6 * sh + 1.0, s1 + 0.05, base + 7 * sh - 1.35))
        K.plate(m, a, b, panel, 0.85, 0.0, "tiles", K.PINK)
        K.plate(m, a, b, box(x0 - 0.08, rim - 1.25, x1 + 0.08, rim - 0.9), 0.95, 0.85, "plaster", K.PALE)
    K.plate(m, a, b, box(c - 5.6, base + 5 * sh - 0.35, c + 5.9, base + 5 * sh + 0.6), 1.45, 0.0, "plaster", K.PALE)
    portal = box(c - 6.6, base - 1.5, c + 8.0, portal_top).difference(box(c - 4.6, base - 1.5, c + 6.6, base + 3.6))
    for i in range(1, 4):
        for s0, s1 in axes[3:7]:
            portal = portal.difference(box(s0 - 0.05, base + sh * i + 1.0, s1 + 0.05, base + sh * (i + 1) - 1.35))
    K.plate(m, a, b, portal, 1.2, 0.0, "tiles", K.PALE)
    middle = a + (b - a) * (c + 1.0) / np.hypot(*(b - a))
    K.entrance(m, high, *(middle + K.outward(K.compass(a, b)) * 4), base, sh, 7.0, 3.6, 3.3, K.PALE, sign="化學館")
    x, y = 124.6, 664.6  # the stair that winds up at the end of the wing
    for i in range(8):
        z = base + 2.6 + i * 3.9
        turn = 20 + 24 * i
        ring = [(0, 0)] + [(3.0 * np.cos(t), 3.0 * np.sin(t)) for t in np.radians(np.linspace(turn, turn + 230, 14))]
        K.slab(m, translate(Polygon(ring), x, y), z, z + 1.15, "plaster", K.PALE)
    m.lathe((x, y, base - 1.0), [(1.1, 0), (1.1, 35.0)], "plaster", K.PALE, segments=16)
    m.lathe((x, y, base + 34.0), [(3.3, 0), (3.6, 1.6), (3.6, 1.9)], "plaster", K.PALE, segments=20)


CHEMICAL = np.array([53.3, 618.5]), np.array([0.602, 0.7985])  # the left end of the front of 化工館, seen from the lawn, and the way along it
CHEMICAL_MAIN = [(0, 0), (34.6, 0), (34.6, -47.6), (25.7, -47.6), (25.7, -45.3), (10.1, -45.3), (10.1, -42.9), (-5.6, -42.9), (-5.6, -34.6), (-8.2, -34.6), (-8.2, -20.9), (-5.4, -20.9), (-5.4, -7.8), (0, -7.8)]
CHEMICAL_COURT = [(11.0, -27.3), (23.1, -27.3), (23.1, -8.0), (11.0, -8.0)]


def chemical_engineering(m: K.Campus, shape: Polygon) -> None:
    """化工館: seven storeys of pink tiles with paler bands around a court. The middle of the front carries a gable that stands out at the top, and a block of three storeys before it a canopy."""
    start, u = CHEMICAL
    out = np.array([u[1], -u[0]])
    at = lambda s, t: start + u * s + out * t
    ring = lambda points: K.orient(Polygon([at(*p) for p in points]))
    base, sh, pale = _floor(m, shape) + 0.6, 3.65, (0.40, 0.355, 0.335)
    top = base + 7 * sh
    look = {**PAIRS, "stripes": ((0.36, 0.62, ROSE), (2.92, 3.10, ROSE)), "division": 6}
    front = [(1.7, 3.2), (5.2, 6.6), (7.5, 8.9), (11.6, 13.1), (14.2, 15.6), (19.0, 20.4), (21.5, 23.0), (25.7, 27.1), (28.0, 29.4), (31.4, 32.9)]
    main = Polygon(ring(CHEMICAL_MAIN).exterior.coords, [ring(CHEMICAL_COURT).exterior.coords])
    high = ring([(10.1, -45.3), (24.1, -45.3), (24.1, -27.4), (10.1, -27.4)])
    K.block(m, main.difference(high.buffer(0.01, join_style="mitre")), 7, sh, base=base, sides=((tuple(at(17.3, 0)), dict(axes=front, split=1)),), **look)
    K.block(m, high, 8, sh, base=base, **look)
    K.slab(m, ring([(-8.0, -7.8), (-0.02, -7.8), (-0.02, -4.0), (-8.0, -4.0)]), base - 3.0, top + 3.4, "tiles", K.PINK)  # stairs with a corner of glass
    for z0, z1, s1 in ((top + 1.0, top + 2.8, 7.8), *((base + k * sh + 0.9, base + (k + 1) * sh - 0.2, 1.6) for k in range(1, 7))):
        K.plate(m, at(-8.0, -4.0), at(0.0, -4.0), box(0.15, z0, s1, z1), 0.03, 0.0, "glass", TEAL, solid=False)

    # The gable, with a slot in its tip and a mast below it.
    a, b, z = at(10.2, 0), at(24.2, 0), base + 6 * sh
    gable = Polygon([(0, z), (14, z), (14, top + 1.1), (7, top + 3.8), (0, top + 1.1)]).difference(box(6.8, top + 1.4, 7.2, top + 4.0))
    panes = [box(s0 - 10.2, z + 1.05, s1 - 10.2, z + sh - 0.75) for s0, s1 in front[3:7]]
    K.plate(m, a, b, gable.difference(unary_union(panes)), 1.3, 0.0, "tiles", K.PINK)
    K.plate(m, b, a, scale(gable.intersection(box(-1, top, 15, top + 4)), -1, 1, origin=(7, 0)), 0.3, 0.0, "tiles", K.PINK)
    for pane in panes:
        K.plate(m, a, b, pane, 1.0, 0.95, "glass", K.DARK, solid=False)
    for s0, s1 in ((0.0, 6.8), (7.2, 14.0)):
        low, up = (top + 1.1 + 2.7 * (1 - abs(s - 7) / 7) for s in (s0, s1))
        m.beam((*(a + u * s0 + out * 0.6), low + 0.12), (*(a + u * s1 + out * 0.6), up + 0.12), 1.7, 0.3, "concrete", K.GREY)
    K.plate(m, a, b, box(6.82, base + 3 * sh, 7.18, top + 1.5), 1.55, 0.0, "concrete", pale)
    for s in (0.25, 34.35):
        K.plate(m, at(0, 0), at(34.6, 0), box(s - 0.25, base - 1.0, s + 0.25, base + 4.9 * sh), 0.22, 0.0, "concrete", pale)

    block = ring([(11.2, 0.02), (23.4, 0.02), (23.4, 9.3), (11.2, 9.3)])
    plain = {**look, "pipes": False}
    K.block(m, block, 2, sh, base=base, over=block, blank=range(0, 360, 45), **{**plain, "stripes": ()})
    K.block(m, block, 1, sh, base=base + 2 * sh, foot=base + 2 * sh, roof=(0.36, 0.32, 0.25), sides=((tuple(at(17.3, 9.3)), dict(blank=False, split=1, axes=[(1.3, 2.7), (4.1, 5.5), (6.7, 8.1), (9.5, 10.9)])),), blank=range(0, 360, 45), **plain)
    place, heading, z = K.entrance(m, block, *at(17.3, 9.4), base, sh, 8.0, 6.3, 3.6, pale, gable=1.5, posts_=False, wing=2.6, step=(0.30, 0.13, 0.095), sign="化工館", fascia=0.8)
    for s in (-4.8, -1.9, 1.9, 4.8):
        m.lathe((*(place + K.rightward(heading) * s + out * 5.7), z - 0.4), [(0.30, 0.0), (0.30, 3.95)], "plaster", K.WHITE, segments=14)


def engineering_one(m: K.Campus, shape: Polygon) -> None:
    """工程一館: a long slab of nine storeys, pink below and pale above, with a higher head of pale tiles at the northern end."""
    base, sh = _floor(m, shape), 3.9
    pale, pink = (0.365, 0.35, 0.335), (0.300, 0.205, 0.195)
    look = dict(surface="tiles", bay=8.8, pier=0.9, sill=1.0, head=0.75, depth=0.4, split=4, mullion=0.16, division=4)
    a, b = K.front(shape, 306)
    u, wide = (b - a) / np.hypot(*(b - a)), float(np.hypot(*(b - a)))
    into = -K.outward(K.compass(a, b))
    cut = a + u * 21.0
    head = max((_half(shape, *line) for line in ((cut, cut + into), (cut + into, cut))), key=lambda p: -p.centroid.distance(Point(a)))
    rest = shape.difference(head.buffer(0.01, join_style="mitre"))
    rest = max(getattr(rest, "geoms", [rest]), key=lambda p: p.area)
    hall = shape.intersection(Polygon([(161.2, 486.9), (161.0, 475.0), (184.0, 475.0), (184.0, 490.2), (171.1, 500.4)]))  # the round hall in the corner has two storeys
    rest = rest.difference(hall.buffer(0.02)).difference(Polygon([b - u * 2.4 - into, b + u - into, b + u + into * 2.2, b - u * 2.4 + into * 2.2]))  # the last bay stands back
    rest = max(getattr(rest, "geoms", [rest]), key=lambda p: p.area)
    head = head.union(Polygon([a + u * 1.6 - into * 0.7, cut - into * 0.7, cut + into, a + u * 1.6 + into])).buffer(0)  # the northern third stands out a little and is higher
    K.block(m, head, 9, sh, base=base, wall=pale, parapet=4.2, sides=[(tuple((a + u * 1.6 + cut) / 2 - into * 0.7), {"axes": [(1.4, 8.8), (10.0, 13.7), (14.6, 18.4)], "split": 2})], **look)
    _, middle = K.block(m, rest, 6, sh, base=base, wall=pink, parapet=0.0, stripes=((-0.10, 0.02, pale), (0.44, 0.56, pale)), **look)
    _, top = K.block(m, rest, 3, sh, base=middle, foot=middle, wall=pale, **look)
    K.block(m, hall, 2, sh, base=base, wall=pink, simplify=0.1, **{**look, "bay": 3.4, "split": 1, "pier": 0.7})
    for i in range(9):  # a level blade before the windows, where the small panes above meet the large ones
        z = base + sh * i + 2.3
        for p, q, out in ((a + u * 1.8 - into * 0.7, cut - u * 0.2 - into * 0.7, 0.30), (cut + u * 0.3, b - u * 2.7, 0.30)):
            K.plate(m, p, q, box(0.0, z, float(np.hypot(*(q - p))), z + 0.07), out, 0.0, "painted_metal", (0.20, 0.20, 0.20), solid=False)
        if i:  # small bays of glass below a hood at the southern end
            spot = b - u * 1.1 + into * 1.5
            K.slab(m, K.rect(*spot, 1.5, 1.4, K.compass(a, b) + 180), base + sh * i + 0.9, base + sh * i + 2.7, "glass", TEAL)
            K.slab(m, K.rect(*(spot - into * 0.15), 2.3, 1.9, K.compass(a, b) + 180), base + sh * i + 2.7, base + sh * i + 2.85, "painted_metal", (0.16, 0.17, 0.17))
            K.slab(m, K.rect(*(b + u * 0.5 + into * 13), 1.6, 4.5, K.compass(a, b) + 180), base + sh * i - 0.2, base + sh * i, "concrete", K.PALE)
    K.entrance(m, head, *(a + u * 9.5 - into * 5), base, sh, 9.0, 3.6, 3.5, pale, "tiles", sign="工程一館")
    K.roof_boxes(m, top, [(*(a + u * 40 + into * 8), 14, 8, 3.6, K.compass(a, b) + 180)], "plaster", K.PALE)


def education(m: K.Campus, shape: Polygon) -> None:
    """教育館, 1973: three storeys around a court, with a flat roof that reaches far over the walls."""
    base = _floor(m, shape) + 0.3
    x, y = shape.centroid.coords[0]
    court = Polygon(K.rect(x, y, 14, 14, 54))
    ring = Polygon(shape.exterior.coords, [court.exterior.coords])
    _, top = K.block(m, ring, 3, 3.9, base=base, wall=(0.42, 0.41, 0.375), bay=4.2, pier=0.45, sill=1.25, head=0.75, depth=0.7, parapet=0.0, split=2, hood=0.95, fins=0.45, units=0.13)
    K.slab(m, Polygon(shape.simplify(1.0).buffer(1.9, join_style="mitre").exterior.coords, [court.exterior.coords]), top, top + 0.55, "concrete", (0.30, 0.29, 0.26))
    K.lid(m, court.buffer(-0.1), top + 0.3, "glass", (0.03, 0.05, 0.055))
    K.solar(m, *(np.array([x, y]) + K.outward(324) * 14.5), 14, 12, 144, top + 0.7)
    K.entrance(m, shape, -32, 560, base, 3.9, 6.0, 4.0, 3.2, (0.36, 0.35, 0.32), frame=(0.42, 0.33, 0.01), sign="教育館")


def third(m: K.Campus, shape: Polygon) -> None:
    """第三綜合大樓: nine storeys, a white grid of square windows, and dark bands over the glass of the entrance."""
    base = _floor(m, shape) + 0.4
    sh, top = _stepped(m, shape, "第三綜合大樓", base, **CRATE)
    a, b = K.front(shape, 0)
    wide = float(np.hypot(*(b - a)))
    _curtain(m, a, b, wide / 2 - 8, wide / 2 + 8, base, base + 10.2, (0.035, 0.040, 0.042))
    for i in range(6):
        _curtain(m, a, b, wide / 2 - 8, wide / 2 + 8, base + 11.8 + sh * i, base + 13.6 + sh * i, (0.035, 0.040, 0.042), 0.06)
        K.plate(m, a, b, box(wide / 2 - 8.6, base + 13.6 + sh * i, wide / 2 + 8.6, base + 11.8 + sh * (i + 1)), 0.35, 0.0, "plaster", K.WHITE)
    K.entrance(m, shape, *((a + b) / 2 + K.outward(K.compass(a, b)) * 5), base, sh, 8.0, 3.0, 3.4, CLEAN, sign="第三綜合大樓")
    K.roof_boxes(m, top, [(-128, 459, 12, 10, 3.6, 0), (-84, 492, 10, 10, 3.6, 0)])


def second(m: K.Campus, shape: Polygon) -> None:
    """第二綜合大樓: eight white storeys with walls of glass before the hall, towards the road and towards the court."""
    base = _floor(m, shape) + 0.3
    sh, _ = _stepped(m, shape, "第二綜合大樓", base, **CRATE)
    for heading, left in ((180, 38.0), (0, 4.0)):
        a, b = K.front(shape, heading)
        left = min(left, float(np.hypot(*(b - a))) - 21)
        _curtain(m, a, b, left, left + 20, base, base + 10.6, (0.05, 0.05, 0.035))
        middle = a + (b - a) * (left + 10) / np.hypot(*(b - a))
        K.entrance(m, shape, *(middle + K.outward(K.compass(a, b)) * 3), base, sh, 8.0, 3.4, 3.2, posts_=False)


def _curtain(m: K.Campus, a, b, left: float, right: float, low: float, high: float, colour, out: float = 0.4) -> None:
    """A wall of glass in thin frames, in front of the wall a -> b."""
    K.plate(m, a, b, box(left, low, right, high), out, 0.0, "glass", colour)
    for x in np.linspace(left, right, max(2, round((right - left) / 2.6)) + 1):
        K.plate(m, a, b, box(x - 0.05, low, x + 0.05, high), out + 0.1, out, "painted_metal", K.DARK, solid=False)
    for z in np.linspace(low, high, max(2, round((high - low) / 1.6)) + 1):
        K.plate(m, a, b, box(left, z - 0.04, right, z + 0.04), out + 0.1, out, "painted_metal", K.DARK, solid=False)


def second_guest_house(m: K.Campus, shape: Polygon) -> None:
    """第二招待所: eight white storeys with balconies, and a porch below a wide, flat arch."""
    base = _floor(m, shape) + 0.4
    sh, _ = _stepped(m, shape, "第二招待所", base, **dict(WARD, wall=K.WHITE, bay=3.6, pier=1.5))
    ring = K.corners(shape, 1.0)
    a, b = max(zip(ring, np.roll(ring, -1, 0)), key=lambda s: np.hypot(*(s[1] - s[0])))
    wide = float(np.hypot(*(b - a)))
    s = wide / 2
    arch = [(s + 4.6 * np.cos(t), base + 2.6 + 1.3 * np.sin(t)) for t in np.linspace(0, np.pi, 13)]
    porch = box(s - 5.6, base - 1.2, s + 5.6, base + 4.7).difference(Polygon([(s + 4.6, base - 1.3), *arch, (s - 4.6, base - 1.3)]))
    K.plate(m, a, b, porch, 4.0, 0.0, "plaster", K.WHITE)
    p, heading = (a + b) / 2, K.compass(a, b)
    K.door(m, *p, heading, 4.0, base, 2.5)
    K.stairs(m, *p, heading, 8.8, base + 0.02, landing=4.6, cheeks=False)
    if m.open is not None:  # the storeys above stand back from the porch
        a, b = K.front(m.open.volumes[-1].shape, heading, near=p)
        s = float((p - a) @ (b - a) / np.hypot(*(b - a)))
    for k in range(2, 8):
        K.plate(m, a, b, box(s - 4.0, base + sh * k - 0.15, s + 4.0, base + sh * k + 0.95), 1.1, 0.0, "plaster", K.WHITE)


def computing(m: K.Campus, shape: Polygon) -> None:
    """資電館, today 劉炯朗館: nine storeys of white square tiles around a court that opens to the east. One wing comes down in terraces of red tiles, round balconies on both, a red diamond over the door."""
    base, sh = _floor(m, shape) + 0.4, 3.86
    top = base + 9 * sh
    ends = (-202.9, -211.4, -220.0, -228.4)  # the terraces step back by two storeys each
    wing = lambda x: shape.difference(box(x, 460, -190, 483.5))
    windows = [(1.0, 3.6), (8.6, 11.8), (15.4, 18.0)]
    court = [(0.9, 3.5), (3.9, 6.5), (7.6, 9.4), (9.8, 11.6), (14.0, 15.8), (16.2, 18.0), (19.1, 21.7), (22.1, 24.7)]
    sides = (((-230.45, 496), dict(axes=court, units=0.2)), ((-203.05, 519), dict(axes=[(0.9, 1.8), (6.6, 10.4)], units=0.0)), *(((x, 474), dict(axes=windows, units=0.0)) for x in ends))
    look = dict(wall=CLEAN, surface="squares", glass=K.FRAME_WHITE, bay=4.4, pier=1.15, sill=0.9, head=0.6, depth=0.3, corner=1.0, split=2, mullion=0.4, units=0.12, sides=sides)
    mass(m, shape, {"storeys": 9, "sh": sh, "first": 3, "steps": [(3 + 2 * k, 2, wing(x)) for k, x in enumerate(ends[1:])], "roof": K.TERRACOTTA, "look": look}, "劉炯朗館", base)
    _round_balconies(m, (-202.9, 509.0), (-203.2, 529.3), 8.4, [base + k * sh for k in range(1, 9)])
    for k, x in enumerate(ends):
        first = base + (2 * k + 1) * sh
        a, b = (x, 464.4), (x, 483.0)
        _round_balconies(m, a, b, 10.2, [z for z in (first, first + sh) if z > base + sh or k == 0])
        K.slab(m, K.rect(x + 1.25, 464.4 + 8.0, 2.5, 0.24), first - sh if k == 0 else first, first + 2 * sh + 1.9, "squares", CLEAN)  # a fin that rises over the edge of the terrace
    a, b = np.array([-230.0, 483]), np.array([-230.0, 509])
    porch = box(6.0, base - 1.0, 20.0, base + 9.2).union(box(10.4, base + 9.0, 15.6, base + 11.4)).difference(box(8.8, base - 1.2, 17.2, base + 3.2))
    for x in (7.4, 10.2, 15.8, 18.6):
        porch = porch.difference(box(x - 0.85, base + 4.6, x + 0.85, base + 6.4))
    K.plate(m, a, b, porch, 1.3, 0.0, "squares", CLEAN)
    diamond = lambda r: Polygon([(13, base + 9.8 - r), (13 + r, base + 9.8), (13, base + 9.8 + r), (13 - r, base + 9.8)])
    K.plate(m, a, b, diamond(2.2), 1.34, 1.3, "glass", K.DARK, solid=False)
    cross = box(12.9, base + 7.7, 13.1, base + 11.9).union(box(10.9, base + 9.7, 15.1, base + 9.9)).intersection(diamond(2.2))
    K.plate(m, a, b, diamond(2.35).difference(diamond(2.05)).union(cross), 1.42, 1.34, "painted_metal", (0.33, 0.035, 0.045), solid=False)
    K.entrance(m, shape, -222, 496, base, sh, 7.6, 1.3, 2.9, CLEAN, "squares", posts_=False, frame=(0.33, 0.035, 0.045), wing=0.6, sign="", fascia=0.3, stone=None)
    _computing_terrace(m, base - 0.1)
    K.guide_board(m, -206.6, 502.6, m.at(-206.6, 502.6), 90, "資訊電機館", (("電機工程學系", "Department of Electrical Engineering"), ("資訊工程學系", "Department of Computer Science"), ("電子工程研究所", "Institute of Electronics Engineering")))
    K.roof_boxes(m, top, [(-237.6, 496, 13, 15.5, 7.0, 0), (-207.8, 513.8, 9.0, 9.0, 6.2, 0)], "squares", CLEAN)


COMPUTING_TERRACE = Polygon([(-230.7, 483.6), (-213.4, 483.9), (-213.4, 508.8), (-230.7, 508.4)])
COMPUTING_WAY = box(-210.6, 484.6, -199.5, 508.0)  # the lower ground before it
COMPUTING_AXIS, COMPUTING_FALL = 495.9, 1.4


def floors(add) -> None:
    add(BRICKS)
    add(COMPUTING_TERRACE.union(box(-213.5, 484.0, -209.2, 508.6)).union(box(-209.3, COMPUTING_AXIS - 4.2, -199.5, COMPUTING_AXIS + 4.2)))


def sites(plain: K.Campus) -> list[dict]:
    """The court of 資電館 is level with its door, and the way from the east arrives nine steps lower."""
    floor = next((z for house in plain.houses for shape, z in house.grounds if shape.contains(Point(-245.0, 500.0))), None)
    if floor is None:
        return []
    top = floor + 0.3
    return [{"ring": plain.scene(np.asarray(shape.exterior.coords)).tolist(), "height": z, "fade": fade} for shape, z, fade in ((COMPUTING_TERRACE, top - 0.08, 3.0), (COMPUTING_WAY, top - COMPUTING_FALL - 0.02, 5.0))]


def hedges(m: K.Campus) -> list[dict]:
    """Clipped hedges on the walls beside the steps of 資電館, and bushes in the bed between them. They root in the ground below."""
    found = [("hedge", -212.2, y, 1.8, np.pi / 2) for a, b in ((484.4, 491.4), (500.4, 508.4)) for y in np.arange(a, b, 0.9)]
    found += [("shrub", x, COMPUTING_AXIS + 0.12 * (-1) ** i, 1.1 + 0.22 * (i % 3) if x < -213 else 2.5 + 0.25 * (i % 3), None) for i, x in enumerate(np.arange(-218.6, -204.4, 1.25))]
    return [{"species": kind, "x": float(p[0]), "y": float(p[1]), "height": high, **({} if turn is None else {"turn": turn})} for kind, x, y, high, turn in found for p in [m.scene([x, y])]]


def _computing_terrace(m: K.Campus, top: float) -> None:
    """The paved court of 資電館: bands of red tiles, beds behind tiled walls, and two flights of steps on both sides of the bed in the middle."""
    tile, red, wall, y0 = (0.40, 0.365, 0.32), (0.34, 0.16, 0.115), (0.46, 0.435, 0.375), COMPUTING_AXIS
    foot = top - COMPUTING_FALL
    K.slab(m, COMPUTING_TERRACE.union(box(-213.5, y0 - 4.2, -212.3, y0 + 4.2)), foot - 0.6, top, "squares", tile)
    if m.far:
        return
    band = box(-229.2, y0 - 8.4, -225.4, y0 + 8.4).union(box(-225.5, y0 - 0.8, -212.3, y0 + 0.8))
    K.lid(m, band.difference(box(-230, y0 - 7.0, -226.9, y0 + 7.0)), top + 0.006, "squares", red, solid=False)

    def bed(x0: float, y_0: float, x1: float, y_1: float, high: float) -> None:
        outer = box(x0, y_0, x1, y_1)
        inner = outer.buffer(-0.18, join_style="mitre")
        K.slab(m, outer.difference(inner), foot - 0.6, high, "squares", wall)
        K.slab(m, inner, high - 0.5, high - 0.07, "grass", (0.055, 0.045, 0.03))

    bed(-219.4, y0 - 0.8, -212.3, y0 + 0.8, top + 0.16)
    bed(-212.3, y0 - 0.8, -203.8, y0 + 0.8, top + 0.16)
    for a, b in ((484.0, y0 - 4.2), (y0 + 4.2, 508.6)):
        bed(-213.4, a, -211.1, b, top + 0.14)
        bed(-211.1, a, -209.2, b, top - 0.62)
    rise, tread = COMPUTING_FALL / 9, 0.33
    for a, b in ((y0 - 4.2, y0 - 0.8), (y0 + 0.8, y0 + 4.2)):
        x, z = -212.3, top
        for count in (4, 5):
            K.ramp(m, (x, (a + b) / 2), (x + (count + 1) * tread, (a + b) / 2), foot - 0.6, z, z - rise * (count + 1), b - a)
            for _ in range(count):
                z -= rise
                K.slab(m, box(x, a, x + tread, b), foot - 0.6, z, "squares", tile, solid=False)
                x += tread
            if count == 4:
                K.slab(m, box(x, a, x + 1.3, b), foot - 0.6, z, "squares", tile)
                x += 1.3


def _round_balconies(m: K.Campus, a, b, s: float, floors, radius: float = 2.4) -> None:
    """Half round balconies one above the other on a wall a -> b, with a wall of tiles and a red bar over it."""
    a, u = np.asarray(a, float), np.subtract(b, a) / np.hypot(*np.subtract(b, a))
    n, turn = np.array([u[1], -u[0]]), np.linspace(0, np.pi, 11)
    arc = lambda r: a + u * s + r * (np.cos(turn)[:, None] * u + np.sin(turn)[:, None] * n)
    for z in floors:
        K.slab(m, arc(radius), z - 0.22, z, "squares", CLEAN)
        K.slab(m, np.concatenate([arc(radius), arc(radius - 0.14)[::-1]]), z, z + 0.72, "squares", CLEAN)
        K.tube(m, np.c_[arc(radius - 0.07), np.full(len(turn), z + 1.08)], 0.03, "painted_metal", (0.33, 0.035, 0.045))


def _crown(m: K.Campus, part: Polygon, roof: float, high: float, grey) -> None:
    """An open storey of piers on a roof, up to the height high, and above it a crown of concrete that grows wider upwards."""
    inner, outer = part, part.buffer(1.5, join_style="mitre")
    ring = K.corners(inner)
    for p, q in zip(ring, np.roll(ring, -1, 0)):
        wide = float(np.hypot(*(q - p)))
        n = -K.outward(K.compass(p, q)) * 0.45
        for t in np.linspace(0.45 / wide, 1 - 0.45 / wide, max(2, round(wide / 4.4)) + 1):
            K.slab(m, K.rect(*(p + (q - p) * t + n), 0.9, 0.9, K.compass(p, q)), roof, high, "concrete", grey)
        K.plate(m, p, q, box(0, high - 0.9, wide, high), 0.0, -0.9, "concrete", grey)
    lower, upper = K.corners(inner), K.corners(outer)
    for i in range(4):
        j = (i + 1) % 4
        m.quad((*lower[i], high - 0.1), (*lower[j], high - 0.1), (*upper[j], high + 0.9), (*upper[i], high + 0.9), "concrete", grey)
        m.quad((*upper[i], high + 0.9), (*upper[j], high + 0.9), (*upper[j], high + 2.0), (*upper[i], high + 2.0), "concrete", grey)
    # The coffers of the crown, open to the sky.
    K.lid(m, outer, high + 1.0, "concrete", K.ROOF)
    K.lid(m, inner, high - 0.05, "concrete", grey, up=False)
    x0, y0, x1, y1 = outer.bounds
    for v in np.linspace(x0, x1, max(3, int((x1 - x0) / 2.6)) + 1):
        m.box((v, (y0 + y1) / 2, high + 1.0), (0.45, y1 - y0, 1.0), "concrete", grey)
    for v in np.linspace(y0, y1, max(3, int((y1 - y0) / 2.6)) + 1):
        m.box(((x0 + x1) / 2, v, high + 1.0), (x1 - x0, 0.45, 1.0), "concrete", grey)


def physics(m: K.Campus, shape: Polygon) -> None:
    """物理館: panels of bare concrete between ribs, windows with round heads, and roofs that end in open storeys below wide coffered crowns."""
    grey, sh = (0.33, 0.32, 0.285), 4.2
    base = _floor(m, shape) + 0.6
    long, tall = (shape.intersection(box(-270, 380, x, 440)) for x in (-207.4, -230.2))
    towers = tall.difference(box(-254.3, 425.7, -242.8, 440)).difference(box(-253.4, 380, -241.9, 401.2))
    look = dict(wall=grey, surface="concrete", bay=3.5, pier=2.1, sill=1.1, head=1.0, depth=0.45, band=(0.40, 0.39, 0.35), fins=0.35, fin_wide=0.55, hood=0.22, units=0.07)
    mass(m, shape, {"storeys": 7, "sh": sh, "first": 1, "steps": [(1, 2, long), (3, 3, tall), (6, 1, towers)], "roof": (0.23, 0.225, 0.21), "look": look}, "物理館", base)
    for side in m.open.sides if m.open is not None else ():
        wall = lambda s, z, out: (*(side.a + (side.b - side.a) / np.hypot(*(side.b - side.a)) * s + K.outward(K.compass(side.a, side.b)) * out), z)
        for s0, s1, _, z1 in side.windows:  # only what one sees of the two corners above the arch: hundreds of windows have them
            c, r = (s0 + s1) / 2, (s1 - s0) / 2
            arch = [(c + r * np.cos(t), z1 - r + r * np.sin(t)) for t in np.linspace(0, np.pi, 7)]
            for k, (p, q) in enumerate(zip(arch[:-1], arch[1:])):
                m.add([wall(s1 if k < 3 else s0, z1, -0.02), wall(*q, -0.02), wall(*p, -0.02)], [[0, 1, 2]], "concrete", grey, solid=False)
                m.quad(wall(*q, -0.38), wall(*p, -0.38), wall(*p, -0.02), wall(*q, -0.02), "concrete", grey, solid=False)
    for x, y, w, d, floors, high in ((-260.4, 427.0, 11.6, 13.0, 7, 4.8), (-259.6, 398.6, 11.6, 13.0, 7, 4.8), (-236.6, 426.4, 11.8, 13.0, 7, 4.8), (-235.8, 400.0, 11.6, 13.0, 7, 4.8), (-214.4, 400.6, 10.4, 13.0, 3, 5.6), (-215.6, 428.2, 10.4, 13.0, 3, 5.6), (-195.2, 413.8, 10.6, 15.6, 1, 9.6)):
        _crown(m, Polygon(K.rect(x, y, w, d)), base + floors * sh, base + floors * sh + high, grey)
    K.slab(m, K.rect(-250.0, 412.0, 15.0, 11.0), base + 7 * sh, base + 7 * sh + 4.6, "concrete", grey)
    K.entrance(m, shape, -184, 414, base, sh, 6.0, 5.0, 3.5, grey, "concrete", sign="物理館")


def delta(m: K.Campus, shape: Polygon) -> None:
    """台達館: nine storeys, a square around a court, its front of glass in a frame of terracotta."""
    base = _floor(m, shape)
    sh, top = _stepped(m, shape, "台達館", base, wall=(0.43, 0.345, 0.30), surface="tiles", band=(0.385, 0.33, 0.305), split=2, bay=4.6, pier=1.4, sill=0.95, head=0.95, depth=0.9, parapet=0.9)
    high = base + 7 * sh  # of the glass
    a, b = K.front(shape, 180)
    wide = float(np.hypot(*(b - a)))
    K.plate(m, a, b, box(9, base + 3.4, wide - 15, high), 0.9, 0.0, "glass", (0.045, 0.06, 0.068))
    for x in np.arange(9, wide - 14.9, 2.8):
        K.plate(m, a, b, box(x - 0.05, base + 3.4, x + 0.05, high), 1.0, 0.9, "painted_metal", K.STEEL, solid=False)
    for z in np.linspace(base + 3.4, high, 12):
        K.plate(m, a, b, box(9, z - 0.05, wide - 15, z + 0.05), 1.0, 0.9, "painted_metal", K.STEEL, solid=False)
    K.plate(m, a, b, box(7.4, base + 2.4, wide - 13.4, high + 2.8).difference(box(9, base + 3.4, wide - 15, high)), 1.7, 0.0, "tiles", (0.36, 0.20, 0.155))
    K.write(m, "台達館", (*(a + (b - a) * 0.5 + K.outward(180) * 1.72), high + 0.6), 180, 1.6, depth=0.1, colour=K.WHITE, font="hei")
    K.entrance(m, shape, *((a + b) / 2 + K.outward(180) * 4), base, sh, 9.0, 3.6, 2.9, (0.36, 0.20, 0.155), "tiles", sign="")
    K.guide_board(m, *((a + b) / 2 + K.outward(180) * 8 + K.rightward(180) * 9), m.at(*((a + b) / 2 + K.outward(180) * 8 + K.rightward(180) * 9)), 180, "台達館")
    K.solar(m, -236, 560, 22, 10, 0, top + 0.5)
    K.solar(m, -253, 603, 34, 8, 0, top + 0.5)


def table_tennis(m: K.Campus, shape: Polygon) -> None:
    """桌球館, 1971, by 張昌華: thin shells of concrete that open towards both sides like umbrellas, five to a side."""
    base = _floor(m, shape) + 0.2
    west, south, east, north = shape.bounds
    white, washed = (0.70, 0.695, 0.665), (0.27, 0.235, 0.19)
    out, bay = 4.2, (north - south) / 5  # how far the shells reach over the walls
    walls = Polygon([(west + out, south + 1.2), (east - out, south + 1.2), (east - out, north - 1.2), (west + out, north - 1.2)])
    K.block(m, walls, 2, 3.0, base=base, wall=white, bay=(north - south - 2.4) / 5, pier=3.3, sill=1.0, head=0.7, depth=0.3, parapet=0.0, blank=(0, 180), units=0.42)
    eaves, low, ridge = base + 9.0, base + 5.5, base + 8.3
    middle = (west + east) / 2
    ys = np.linspace(south, north, 5 * 12 + 1)
    peak = 1 - np.abs(((ys - south) / bay) % 1.0 - 0.5) * 2  # 0 between two shells, 1 in the middle of one
    foot = low + (ridge - low) * peak ** 0.75
    grid_ = lambda rows: m.add(np.concatenate(rows), np.concatenate([np.r_[np.c_[i, i + 1, i + n + 1], np.c_[i, i + n + 1, i + n]] + k * n for k in range(len(rows) - 1)]), "plaster", white, smooth=True,
                               uv=np.concatenate([np.c_[ys - south, np.full(n, 0.55 * k)] for k in range(len(rows))]))
    n, i = len(ys), np.arange(len(ys) - 1)
    for side, edge in ((-1, west), (1, east)):
        wall = edge - side * out
        # The soffit leaves the wall steeply and lies level where it ends.
        rows = [np.c_[np.full(n, wall + side * out * u), ys, foot + (eaves - foot) * (1 - (1 - u) ** 2.2)] for u in np.linspace(0, 1, 9)]
        grid_(rows[::-1] if side < 0 else rows)
        a, b = (np.array([edge, v]) for v in ((north, south) if side < 0 else (south, north)))
        K.plate(m, a, b, box(0, eaves - 0.02, north - south, eaves + 0.34), 0.05, -0.1, "tiles", (0.42, 0.41, 0.38))
        # The wall in the pointed arches, with a window in each that follows their outline.
        a, b = a - (side * out, 0), b - (side * out, 0)
        arch = np.interp(np.linspace(0, north - south, n), ys - south, foot)
        K.plate(m, a, b, Polygon([(0, base + 5.9), (north - south, base + 5.9), *np.c_[ys - south, np.maximum(arch + 0.05, base + 5.92)][::-1]]).difference(unary_union([_arch_window(bay * (k + 0.5), base) for k in range(5)])), 0.0, -0.3, "plaster", white)
        for k in range(5):
            pane = _arch_window(bay * (k + 0.5), base)
            K.plate(m, a, b, pane, -0.22, -0.3, "glass", (0.03, 0.035, 0.04))
            K.plate(m, a, b, pane.difference(pane.buffer(-0.07, join_style="mitre")), -0.14, -0.24, "painted_metal", K.DARK, solid=False)
            for x in (-0.75, 0.0, 0.75):
                bar = box(bay * (k + 0.5) + x - 0.03, base + 6, bay * (k + 0.5) + x + 0.03, base + 9).intersection(pane)
                K.plate(m, a, b, bar, -0.15, -0.24, "painted_metal", K.DARK, solid=False)
        for k in range(6):  # legs that lean out under the springings
            y = np.clip(south + k * bay, south + 0.25, north - 0.25)
            K.plate(m, (wall, y), (wall + side, y), Polygon([(0, base - 1.4), (3.5, base - 1.4), (0.75, low + 0.5), (0, low + 0.5)]), 0.2, -0.2, "plaster", white)
        # The balcony, white above and of washed concrete below.
        strip = lambda near, far: box(min(wall + side * near, wall + side * far), south + 1.2, max(wall + side * near, wall + side * far), north - 1.2)
        K.slab(m, strip(0.0, 1.15), base + 2.75, base + 2.95, "concrete", washed)
        K.slab(m, strip(1.03, 1.2), base + 2.55, base + 3.2, "concrete", washed)
        K.slab(m, strip(1.0, 1.23), base + 3.2, base + 3.75, "plaster", white)
    # The upper side rises a little to the middle.
    xs = np.linspace(west, east, 13)
    top = lambda x: eaves + 0.34 + 1.2 * (1 - (np.abs(x - middle) / (east - middle)) ** 2)
    v = np.concatenate([np.c_[xs, np.full(13, y), top(xs)] for y in (south, north)])
    k = np.arange(12)
    m.add(v, np.concatenate([np.c_[k, k + 1, k + 14], np.c_[k, k + 14, k + 13]]), "concrete", (0.36, 0.355, 0.33), smooth=True)
    for y, heading in ((south, 180), (north, 0)):
        a, b = ((west, y), (east, y)) if heading else ((east, y), (west, y))
        line = np.c_[np.linspace(0, east - west, 13), top(xs)]
        K.plate(m, a, b, Polygon([(0, eaves - 0.02), (east - west, eaves - 0.02), *line[::-1]]), 0.0, -0.2, "plaster", white)
        inset = 1.2 if heading else -1.2
        K.plate(m, (a[0] + (out if heading else -out), y + inset), (b[0] - (out if heading else -out), y + inset), box(0, base + 5.9, east - west - 2 * out, eaves + 0.2), 0.0, -0.3, "plaster", white)
        K.lid(m, box(west, min(y, y + inset), east, max(y, y + inset)), eaves, "plaster", white, up=False)
    K.lid(m, walls, base + 5.98, "concrete", K.ROOF)
    K.entrance(m, walls, west, (south + north) / 2, base, 3.0, 4.0, 1.0, 2.5, white, posts_=False, fascia=0.3, sign="")
    K.guide_board(m, west - 4, south + 8, m.at(west - 4, south + 8), 270, "桌球館")


def _arch_window(x: float, base: float) -> Polygon:
    """The five-sided window under the ridge of a shell of 桌球館."""
    return Polygon([(x - 1.5, base + 6.25), (x + 1.5, base + 6.25), (x + 1.5, base + 7.0), (x + 0.75, base + 7.65), (x - 0.75, base + 7.65), (x - 1.5, base + 7.0)])


def _gym(m: K.Campus, shape: Polygon, name: str, high: float, door_at) -> None:
    """The gymnasium and the swimming hall: white walls with tall windows whose upper corners are cut off."""
    base = _floor(m, shape) + 0.3
    ring = K.corners(shape, 1.0)
    foot = float(m.at(*np.asarray(shape.exterior.segmentize(4.0).coords)[:, :2].T).min()) - 1.0
    for a, b in zip(ring, np.roll(ring, -1, 0)):
        wide = float(np.hypot(*(b - a)))
        count = max(1, int(wide // 11.5))
        wall = box(0, foot, wide, base + high)
        for k in range(count):
            c = wide * (k + 0.5) / count
            w = min(7.6, wide / count - 3.4) / 2
            top = base + high - 2.6
            window = Polygon([(c - w, base + 4.2), (c + w, base + 4.2), (c + w, top - 1.6), (c + w - 1.6, top), (c - w + 1.6, top), (c - w, top - 1.6)])
            wall = wall.difference(window)
            wall = wall.difference(box(c - w * 0.8, base + 1.3, c + w * 0.8, base + 2.7))
        K.plate(m, a, b, wall, 0.0, -0.9, "plaster", K.WHITE)
        n = K.outward(K.compass(a, b))
        p, q = a - n * 0.9, b - n * 0.9
        K.facade(m, p, q, base, foot, 1, high - 0.3, wall=K.WHITE, glass=K.FRAME_DARK, bay=wide / count, pier=0.05, sill=0.4, head=0.4, corner=0.05, depth=0.02, parapet=0.0, panes=3, note=False)
        middles = [(wide * (k + 0.5) / count, min(7.6, wide / count - 3.4) / 2) for k in range(count)]
        K.windows(m, a, b, [row for c, w in middles for row in ((c - w * 0.98, c + w * 0.98, base + 4.2, base + high - 3.4), (c - w * 0.8, c + w * 0.8, base + 1.3, base + 2.7))], 0.92)
    K.lid(m, shape.simplify(1.0), base + high - 0.4, "concrete", K.ROOF)
    storeys = round(high / 4.6)
    K.rooms(m, shape.simplify(1.0), base, storeys, (high - 0.8) / storeys)
    K.rim(m, shape.simplify(1.0), base + high - 0.4, base + high, 0.9, "plaster", K.WHITE)
    west, south, east, north = shape.bounds
    for y in np.linspace(south + 12, north - 12, 4):
        K.solar(m, (west + east) / 2 - 8, y, 12, (north - south) / 5, 0, base + high - 0.2)
        K.solar(m, (west + east) / 2 + 8, y, 12, (north - south) / 5, 0, base + high - 0.2)
    K.entrance(m, shape, *door_at, base, 4.0, 7.0, 4.6, 3.4, sign=name, ink=(0.10, 0.02, 0.10), fascia=0.7)


def gymnasium(m: K.Campus, shape: Polygon) -> None:
    _gym(m, shape, "體育館", 23.2, (-322, 331))


def swimming_hall(m: K.Campus, shape: Polygon) -> None:
    _gym(m, shape, "千紫游泳館", 17.8, (-326, 494))


def meng_min_wei(m: K.Campus, shape: Polygon) -> None:
    """蒙民偉樓: white, with coloured pipes in front of the glass. Both wings end in two straight blades, those of the northern one with tall banners."""
    base = _floor(m, shape) + 0.3
    white = (0.66, 0.655, 0.63)
    look = dict(wall=white, surface="mosaic", bay=2.7, pier=0.6, sill=1.05, head=0.6, depth=0.55, ledge=0.0, units=0.04, parapet=3.0)
    ends = [tuple(np.mean(K.front(shape, 90, near=(-240, y)), axis=0)) for y in (314.0, 348.0)]
    K.block(m, shape, 5, 3.4, base=base, roof=(0.085, 0.115, 0.050), blank=ends, **look)
    west, south, east, north = shape.bounds
    high = base + 20.3
    for start, words in ((north - 11.0, ("DREAM BIG", "WORK HARD")), (south - 0.5, ())):
        a = np.array([east + 0.5, start])
        foot = float(m.at(east + 2, start + 5.5)) - 1.2
        for i, s0 in enumerate((0.0, 6.9)):
            s1 = s0 + 4.6
            K.slab(m, Polygon([a + p for p in ((0, s0 + 0.9), (0, s1 - 0.9), (-0.9, s1), (-6.0, s1), (-6.0, s0), (-0.9, s0))]), foot, high, "mosaic", white)
            if words:
                K.plate(m, a, a + (0, 11.5), box(s0 + 1.0, base + 1.0, s1 - 1.0, high - 0.4), 0.03, 0.0, "plaster", (0.30, 0.31, 0.38), solid=False)
                K.write(m, words[i], (a[0] + 0.04, a[1] + s0 + 2.62, base + 9.0), 90, 0.9, depth=0.02, colour=white, font="latin", align="left", climb=True)
        # The slit between them, with a window in every storey of the northern wing.
        K.slab(m, Polygon([a + p for p in ((-0.9, 4.6), (-0.9, 6.9), (-6.0, 6.9), (-6.0, 4.6))]), foot, high - 1.6, "mosaic", white)
        for z in base + 3.4 * np.arange(5 if words else 0):
            K.plate(m, a + (-0.9, 0), a + (-0.9, 11.5), box(4.7, z + 1.2, 6.8, z + 2.9), 0.03, 0.0, "glass", K.DARK, solid=False)
            K.plate(m, a + (-0.9, 0), a + (-0.9, 11.5), box(4.6, z + 0.75, 6.9, z + 1.2), 0.6, 0.0, "mosaic", white)
    bay = Polygon([(-251.9, 326.6), (-251.1, 326.6), (-249.8, 328.8), (-249.8, 334.8), (-251.1, 337.0), (-251.9, 337.0)])  # a bay of glass above the door
    K.slab(m, bay.buffer(-0.12, join_style="mitre"), base + 3.4, base + 16.6, "glass", (0.030, 0.036, 0.038))
    for z in base + 3.4 * np.arange(1, 6):
        K.slab(m, bay, z - 0.35, z + 0.55 if z < base + 16 else z + 0.9, "mosaic", white)
    if not m.far:
        edge = np.asarray(bay.exterior.coords)[1:5]
        for x, y in np.concatenate([K.along(edge[k:k + 2], 1.3) for k in range(3)]):
            m.box((x, y, base + 3.4), (0.09, 0.09, 13.2), "painted_metal", K.DARK, solid=False)
    # In the court between the wings stands a frame of blue steel, some of its bars are orange.
    blue, orange = (0.045, 0.17, 0.27), (0.50, 0.20, 0.02)
    x0, y0, y1 = (west + east) / 2 + 1.5, south + 11.5, north - 12.5
    ys, levels = np.linspace(y0, y1, 8), base + 3.4 * np.arange(1, 5) - 0.2  # an even number, so that no post stands before the door
    for x in (x0, x0 + 3.0):
        for i, y in enumerate(ys):
            K.slab(m, K.rect(x, y, 0.16, 0.16), base - 1.0, base + 13.6, "painted_metal", orange if i == 1 and x > x0 else blue)
        for z in levels:
            m.beam((x, y0, z), (x, y1, z), 0.12, 0.16, "painted_metal", blue, solid=False)
            m.beam((x, y0, z + 0.95), (x, y1, z + 0.95), 0.06, 0.06, "painted_metal", blue, solid=False)
    for y in ys:
        for z in levels:
            m.beam((x0, y, z), (x0 + 3.0, y, z), 0.12, 0.12, "painted_metal", blue, solid=False)
    m.beam((x0 + 3.0, y0, levels[-1] + 0.2), (x0 + 3.0, ys[4], levels[-1] + 0.2), 0.14, 0.18, "painted_metal", orange, solid=False)
    for k, (start, end) in enumerate(((north - 11.5, north + 4.0), (north - 8.0, north + 4.8), (north - 8.0, north + 5.4))):  # terraces of concrete at the foot of the northern blades
        front = east + 2.3 + 1.2 * k
        K.slab(m, box(east + 0.4, start, front, end), float(m.at(front, (start + end) / 2)) - 1.0, base - 0.3 - 0.42 * k, "concrete", (0.29, 0.27, 0.225))
    if not m.far:  # the sign of the house: two orange posts with a yellow plate on a block of concrete
        x, y = -238.6, 340.4
        z = m.at(x, y)
        K.slab(m, box(x - 0.8, y - 1.3, x + 0.8, y + 1.3), z - 0.6, z + 1.0, "concrete", K.CONCRETE)
        for side in (-0.85, 0.85):
            K.slab(m, box(x - 0.16, y + side - 0.16, x + 0.16, y + side + 0.16), z + 1.0, z + 5.0, "painted_metal", orange)
        K.slab(m, box(x - 0.09, y - 0.62, x + 0.09, y + 0.62), z + 1.9, z + 5.2, "painted_metal", (0.56, 0.33, 0.02))
        K.paint(m, "蒙民偉樓", (x + 0.10, y, z + 4.6), 90, 0.42, (0.06, 0.05, 0.03), "kai", vertical=True)
    K.entrance(m, shape, x0, (y0 + y1) / 2, base, 3.4, 6.0, 2.4, 2.9, white, "mosaic", posts_=False, frame=(0.35, 0.04, 0.04), sign="蒙民偉樓")
    _brick_square(m)


BRICKS = box(-236.9, 338.7, -205.9, 372.7)  # the square before 蒙民偉樓


def _brick_square(m: K.Campus) -> None:
    """The square before 蒙民偉樓: worn red bricks with moss in the joints of the fields, and in the middle a ring around a yellow figure with wings."""
    middle, (west, south, east, north) = np.array([-220.0, 351.0]), BRICKS.bounds
    moss = unary_union([box(x - 0.2, south, x + 0.2, north) for x in (-229.4, -211.6)] + [box(west, y - 0.2, east, y + 0.2) for y in (342.2, 359.8)])
    ring = Point(middle).buffer(7.2).difference(Point(middle).buffer(6.5)).difference(box(-214.6, 349.0, -212.0, 353.0))
    # Seen from the east: v towards the house, u to the right.
    figure = [[(-1.6, -4.4), (1.6, -4.4), (2.7, -2.4), (2.7, -2.0), (1.6, -1.4), (-1.6, -1.4), (-2.7, -2.0), (-2.7, -2.4)], [(-0.9, 1.5), (0.9, 1.5), (0.9, 2.2), (-0.9, 2.2)]]
    figure += [[(k * 1.5, v + 0.7), (k * long, v), (k * long, v - 0.6), (k * 1.5, v + 0.1)] for k in (-1, 1) for v, long in ((0.8, 6.0), (-0.3, 5.2))]
    figure += [[(-1.6, v), (1.6, v), (1.6, v + 0.3), (-1.6, v + 0.3)] for v in (0.1, 0.7, 1.3)] + [[(u - 0.25, -1.6), (u + 0.25, -1.6), (u + 0.25, 1.6), (u - 0.25, 1.6)] for u in (-1.35, -0.45, 0.45, 1.35)]
    figure = unary_union([Polygon(part) for part in figure])
    us, vs = np.meshgrid(np.arange(-6.1, 6.2, 0.2), np.arange(-4.5, 2.4, 0.2))  # laid of whole stones, so its edges are steps
    stones = contains_xy(figure, us, vs)
    figure = unary_union([box(middle[0] - v - 0.1, middle[1] + u - 0.1, middle[0] - v + 0.1, middle[1] + u + 0.1) for u, v in zip(us[stones], vs[stones])])
    K.carpet(m, BRICKS.difference(unary_union([moss, ring, figure])), 0.05, "brick", (0.255, 0.088, 0.058))
    for part, surface, colour in ((moss, "brick", (0.075, 0.088, 0.036)), (ring, "brick", (0.115, 0.112, 0.110)), (figure, "squares", (0.50, 0.245, 0.010))):
        K.carpet(m, part, 0.05, surface, colour)


def alumni_gym(m: K.Campus, shape: Polygon) -> None:
    """校友體育館, 2012: four storeys behind ribbed metal, pale above and dark over the entrance, with a corner that is round."""
    base = _floor(m, shape)
    west, south, east, north = shape.bounds
    pale, dark = (0.52, 0.53, 0.54), (0.19, 0.185, 0.18)
    long = shape.intersection(box(west - 1, south + 16, east + 1, north + 1))
    head = shape.intersection(box(west - 1, south - 1, east + 1, south + 16))
    K.block(m, long, 4, 4.4, base=base, wall=pale, surface="roof_metal", bay=6.0, pier=1.2, sill=2.2, head=0.9, depth=0.25, parapet=2.0, roof=SHEET, rail=False)
    _, top = K.block(m, head, 4, 4.4, base=base, wall=pale, surface="roof_metal", bay=9.0, pier=6.0, sill=2.2, head=1.2, depth=0.3, parapet=1.4, roof=SHEET)
    for y in np.arange(south + 22, north - 3, 7.0):
        K.solar(m, (west + east) / 2, y, 16, 4.0, 0, top + 0.3, 1)
    a, b = K.front(head, 180, 1.0)
    wide = float(np.hypot(*(b - a)))
    K.plate(m, a, b, box(wide * 0.42, base + 3.3, wide + 0.6, base + 8.6), 2.4, 0.0, "roof_metal", dark)
    K.plate(m, a, b, box(wide * 0.52, base + 4.4, wide * 0.94, base + 7.4), 2.45, 2.4, "glass", (0.03, 0.033, 0.036))
    for s in (0.5, 0.96):
        x, y = a + (b - a) * s + K.outward(180) * 1.9
        m.lathe((x, y, m.at(x, y) - 0.5), [(0.28, 0), (0.28, base + 3.4 - m.at(x, y) + 0.5)], "plaster", K.WHITE, segments=14)
    K.write(m, "校友體育館", (*((a + b) / 2 + K.outward(180) * 0.03), top - 1.6), 180, 1.5, depth=0.12, colour=(0.07, 0.07, 0.07), font="kai")
    K.entrance(m, head, *(a + (b - a) * 0.72 + K.outward(180) * 3), base, 4.4, 7.0, 2.4, 3.2, dark, posts_=False)


def auditorium(m: K.Campus, shape: Polygon) -> None:
    """大禮堂 as photographs of December 2026 show it: front and roof are gone, the side walls, the gallery and the stage house still stand."""
    base = _floor(m, shape)
    grey = (0.46, 0.455, 0.43)
    axis = np.array([-45.0, 322.0]) - (-80, 293)
    axis = axis / np.hypot(*axis)  # from the front in the southwest to the stage
    side = np.array([-axis[1], axis[0]])
    origin = np.array([-68.0, 306.0])
    at = lambda s, t: origin + axis * s + side * t
    for t in (-17.0, 17.0):  # the folded walls, tooth by tooth
        for k in range(6):
            s = -8 + k * 5.2
            high = 10.5 if k < 5 else 9.0
            p = [at(s, t), at(s + 5.2, t - np.sign(t) * 1.4), at(s + 5.2, t - np.sign(t) * 1.4 + np.sign(t) * 0.6), at(s, t + np.sign(t) * 0.6)]
            K.slab(m, Polygon(p).buffer(0), base - 1.2, base + high, "concrete", grey)
            K.slab(m, Polygon([at(s, t + 0.1), at(s + 0.7, t + 0.1), at(s + 0.7, t + np.sign(t) * 1.7), at(s, t + np.sign(t) * 1.7)]).buffer(0), base - 1.2, base + high, "concrete", grey)
    # The gallery with its rows, open to the front.
    for k in range(7):
        s = 8 + k * 1.5
        K.slab(m, Polygon([at(s, -15), at(s + 1.5, -15), at(s + 1.5, 15), at(s, 15)]), base + 4.2 + 0.5 * k, base + 5.0 + 0.55 * k, "concrete", (0.36, 0.355, 0.34))
    for t in (-10, -3.5, 3.5, 10):
        K.slab(m, K.rect(*at(10, t), 0.7, 0.7, 0), base - 1.0, base + 4.6, "concrete", grey)
    back = Polygon([at(19.2, -17), at(19.9, -17), at(19.9, 17), at(19.2, 17)])
    K.slab(m, back, base - 1.0, base + 9.6, "concrete", grey)
    K.slab(m, Polygon([at(-6, -14), at(19, -14), at(19, 14), at(-6, 14)]), base - 1.0, base + 0.25, "concrete", (0.20, 0.17, 0.14))
    turn = np.random.default_rng(5)
    for _ in range(26):  # rubble on the floor
        s, t = turn.uniform(-10, 7), turn.uniform(-13, 13)
        w = turn.uniform(0.3, 1.1)
        m.box((*at(s, t), base + 0.05), (w, w * turn.uniform(0.4, 1.0), turn.uniform(0.15, 0.5)), "concrete", (0.34, 0.32, 0.29), heading=turn.uniform(0, 90), solid=False)
    wing = shape.difference(Polygon([at(-60, -19), at(20.2, -19), at(20.2, 19), at(-60, 19)]))
    for part in getattr(wing, "geoms", [wing]):
        if part.area > 60:
            K.block(m, part.simplify(1.0), 2, 3.4, base=base, **dict(RIBBON, wall=OLD_WHITE, bay=5.0))
    # A site fence of green sheet towards the roads, as around every building site here.
    front_ = [at(-26, -24), at(-26, 24)]
    line = K.along(np.array([at(12, -24), *front_, at(12, 24)]), 2.0)
    z = m.at(*line.T)
    K.wall_along(m, line, z - 0.2, z + 2.2, 0.08, "roof_metal", (0.045, 0.16, 0.085))


def zyxel_hall(m: K.Campus, shape: Polygon) -> None:
    """合勤演藝廳: low and white, with a terrace of timber in front."""
    base = _floor(m, shape) + 0.2
    K.block(m, shape, 2, 3.4, base=base, wall=K.WHITE, bay=3.4, pier=0.5, sill=0.7, head=0.5, depth=0.35)
    K.entrance(m, shape, -30, 447, base, 3.4, 5.0, 3.0, 2.9, sign="合勤演藝廳", guide=False)
    x, y = -46.0, 448.6
    z = max(m.at(x, y), m.at(x + 8, y)) + 0.35
    K.slab(m, K.rect(x, y, 18, 6.5), z - 0.9, z, "wood", K.PLANK)
    K.board(m, -20, 449.5, m.at(-20, 449.5), 0, 1.2, 0.8, K.DARK, ["合勤演藝廳", ("ZyXEL Auditorium", 0.6)], legs=0.6)


def hall_of_fame(m: K.Campus, shape: Polygon) -> None:
    """名人堂, once 百齡堂: two white storeys, the western end curved, with tall brown posts in groups of three."""
    base = _floor(m, shape) + 0.3
    K.block(m, shape, 2, 3.7, base=base, simplify=0.15, wall=K.WHITE, glass=K.FRAME_WHITE, bay=2.6, pier=0.35, sill=0.5, head=0.6, depth=0.5, corner=0.35, band_out=0.35)
    ring = shape.buffer(1.0).exterior
    for x, y in ((-178, 373), (-167, 369.5), (-152, 369.5), (-140, 369.5)):
        s = ring.project(Point(x, y))
        for k in range(3):
            px, py = ring.interpolate(s + 0.75 * k).coords[0]
            m.box((px, py, m.at(px, py) - 0.4), (0.24, 0.24, base + 7.2 - m.at(px, py) + 0.4), "wood", K.TIMBER)
    K.entrance(m, shape, -158, 366, base, 3.7, 5.0, 3.0, 3.0, sign="名人堂")


def food_court(m: K.Campus, shape: Polygon) -> None:
    """小吃部, 1963: one low white storey behind wide dark steps; its middle rises above the roof with a band of windows, a ribbed roof hangs out over the door."""
    base = _floor(m, shape) + 1.0
    white = (0.64, 0.64, 0.62)
    _, top = K.block(m, shape, 1, 4.2, base=base, wall=white, bay=5.0, pier=1.6, sill=1.0, head=0.7, depth=0.3, down=0, parapet=0.5, blank=(0,), units=0.06, roof=(0.17, 0.21, 0.13))
    a, b = K.front(shape, 0, 1.0)
    u, wide = (b - a) / np.hypot(*(b - a)), float(np.hypot(*(b - a)))
    into, middle = -K.outward(K.compass(a, b)), (a + b) / 2
    hall = Polygon([middle - u * 7.5 - into * 0.25, middle + u * 7.5 - into * 0.25, middle + u * 7.5 + into * 16, middle - u * 7.5 + into * 16])
    K.slab(m, hall, top + 0.2, top + 1.5, "glass", K.DARK)
    for t in np.linspace(-7.4, 7.4, 8):
        K.plate(m, middle - u * 7.5, middle + u * 7.5, box(7.5 + t - 0.05, top + 0.2, 7.5 + t + 0.05, top + 1.5), 0.31, 0.24, "painted_metal", K.STEEL, solid=False)
    K.slab(m, hall.buffer(1.1, join_style="mitre"), top + 1.5, top + 2.1, "plaster", white)
    p, heading, z = K.entrance(m, shape, *(middle - into * 4), base, 4.2, 8.0, 3.4, 3.0, white, posts_=False, stone=None, step=(0.13, 0.075, 0.065), fascia=0.34, sign="")
    out = K.outward(heading)
    for t in np.arange(-4.4, 4.5, 0.55):  # the ribs below the roof
        c = p + K.rightward(heading) * t
        m.beam((*c, z + 2.90), (*(c + out * 3.3), z + 2.90), 0.12, 0.22, "plaster", white, solid=False)
    m.box((*(p + out * 2.2), z + 3.45), (6.4, 0.16, 0.62), "painted_metal", (0.02, 0.02, 0.022), heading=heading, solid=False)
    K.write(m, "小吃部　FOOD COURT", (*(p + out * 2.29), z + 3.56), heading, 0.40, depth=0.01, surface="lamp", colour=(0.55, 0.03, 0.02), font="hei")
    K.guide_board(m, *(p + out * 9 + K.rightward(heading) * 8), m.at(*(p + out * 9 + K.rightward(heading) * 8)), heading, "小吃部")


def fengyun(m: K.Campus, shape: Polygon) -> None:
    """風雲樓, 1991: white, a drum of glass on slanted legs towards the roundabout, and a tower with the words 風雲際會 水木清華."""
    base = _floor(m, shape)
    drum = max((p for p in [shape.intersection(Point(20, 190).buffer(15))]), key=lambda p: p.area)
    rest = shape.difference(drum)
    rest = max(getattr(rest, "geoms", [rest]), key=lambda p: p.area)
    K.block(m, rest, 4, 4.0, base=base, simplify=0.6, wall=(0.66, 0.655, 0.63), surface="mosaic", bay=4.4, pier=1.1, sill=1.15, head=0.8, depth=0.4, split=2, units=0.05)
    # The drum begins one storey up.
    ring = drum.simplify(0.4)
    z = base + 4.0
    for p in np.asarray(ring.exterior.segmentize(6.5).coords)[:-1]:
        q = np.asarray(ring.centroid.coords[0]) + (p[:2] - np.asarray(ring.centroid.coords[0])) * 0.72
        m.beam((*q, m.at(*q) - 0.6), (*p[:2], z + 0.2), 0.7, 0.7, "plaster", K.WHITE)
    K.lid(m, ring, z, "plaster", K.WHITE, up=False)
    _, top = K.block(m, ring, 3, 4.0, base=z, foot=z, wall=(0.66, 0.655, 0.63), surface="mosaic", glass=K.glazing((0.10, 0.24, 0.28)), bay=2.8, pier=0.14, sill=0.5, head=0.3, depth=0.2, corner=0.1, parapet=1.3)
    core = Polygon(K.rect(*(np.array([26, 184]) - 0.75 * K.rightward(35)), 13.5, 9, 35))  # reaches into the wing, so that no wedge stays open between them
    a, b = (np.array(p.coords[0]) for p in nearest_points(rest, core))
    core = whole(core.union(LineString([a, b]).buffer(3.0, cap_style="square")).difference(rest))[0]  # the glass hall leads into the old wing
    if m.open is not None:  # one hall behind the glass, not a row of rooms
        m.open.spec["rooms"] = [dict(level=1, kind="lobby", ring=[tuple(p) for p in np.asarray(core.exterior.coords)[:-1]])]
    K.block(m, core, 1, 4.0, base=base, wall=ASH, bay=2.8, pier=0.12, sill=0.2, head=0.2, depth=0.1)
    tower = Polygon(K.rect(37, 173, 9.5, 7.5, 35))
    K.block(m, tower, 6, 4.0, base=base, wall=(0.66, 0.655, 0.63), surface="mosaic", bay=9.0, pier=6.0, sill=1.5, head=1.5, parapet=0.6)
    a, b = K.front(tower, 215, 0.1)
    up = base + 22.6
    for s, words in ((0.62, "風雲際會"), (0.38, "水木清華")):
        K.write(m, words, (*(a + (b - a) * s + K.outward(215) * 0.02), up), 215, 1.35, depth=0.1, colour=(0.06, 0.06, 0.065), font="kai", vertical=True)
    K.entrance(m, core, *(np.array([26, 184]) + K.outward(215) * 9), base, 4.0, 6.0, 1.6, 3.0, posts_=False, sign="風雲樓")


def shuimu(m: K.Campus, shape: Polygon) -> None:
    """水木生活中心, 1982: white, with windows like quarter circles upstairs and green awnings below."""
    base = _floor(m, shape) + 0.6
    _, top = K.block(m, shape, 3, 3.7, base=base, wall=(0.62, 0.615, 0.585), surface="mosaic", split=2, bay=5.4, pier=1.1, sill=1.0, head=0.8, depth=0.4, roof=(0.15, 0.15, 0.15))
    a, b = K.front(shape, 217, 1.0)
    wide = float(np.hypot(*(b - a)))
    count = round(wide / 5.4)
    for k in range(count):
        c = wide * (k + 0.5) / count
        arch = [(c + 2.3 * np.cos(t), base + 8.1 + 2.3 * np.sin(t)) for t in np.linspace(0, np.pi, 13)]
        K.plate(m, a, b, Polygon([(c + 2.6, base + 7.6), (c + 2.6, base + 11.0), (c - 2.6, base + 11.0), (c - 2.6, base + 7.6)]).difference(Polygon([(c + 2.3, base + 7.9), *arch, (c - 2.3, base + 7.9)])), 0.06, -0.1, "mosaic", (0.62, 0.615, 0.585))
        for x in np.linspace(-1.5, 1.5, 3):  # the panes of the half circle
            K.plate(m, a, b, box(c + x - 0.04, base + 7.9, c + x + 0.04, base + 7.9 + float(np.sqrt(2.3 ** 2 - x * x)) + 0.1), 0.0, -0.06, "painted_metal", K.STEEL, solid=False)
        if k % 2:
            u = (b - a) / wide
            n = K.outward(K.compass(a, b))
            p, q = a + u * (c - 2.4), a + u * (c + 2.4)
            m.quad((*(p + n * 1.3), base + 2.6), (*(q + n * 1.3), base + 2.6), (*(q + n * 0.05), base + 3.5), (*(p + n * 0.05), base + 3.5), "painted_metal", (0.02, 0.15, 0.07), solid=False)
    p, heading, z = K.entrance(m, shape, -62, 190, base, 3.7, 6.0, 3.0, 3.0, sign="水木生活中心", ink=K.PURPLE)
    x, y = -78.0, 201.0
    z = m.at(x, y)
    K.slab(m, Polygon(K.rect(x, y, 5.0, 0.4, 57)), z - 0.8, z + 6.4, "plaster", (0.56, 0.55, 0.51))
    for t, words in ((0.8, "水木"), (-0.8, "生活中心")):
        K.write(m, words, (*(np.array([x, y]) + K.outward(237) * 0.21 + K.rightward(237) * t), z + 4.9), 237, 0.95, depth=0.06, colour=K.PURPLE, font="kai", vertical=True)
    K.solar(m, -40, 205, 30, 12, 36, top + 0.5)


def guest_house(m: K.Campus, shape: Polygon) -> None:
    """清華會館, 2006: ten storeys, white, stepping back at the sides, behind a brown wall with the name."""
    base = _floor(m, shape) + 0.4
    sh, _ = _stepped(m, shape, "清華會館", base, **dict(WARD, wall=(0.60, 0.59, 0.56), surface="tiles", bay=3.0, pier=1.1))
    ring = K.corners(shape, 1.5)
    a, b = max(zip(ring, np.roll(ring, -1, 0)), key=lambda s: np.hypot(*(s[1] - s[0])) * (s[0][1] + s[1][1] < 2 * shape.centroid.y))
    middle = (a + b) / 2 + K.outward(K.compass(a, b)) * 9
    heading = K.compass(a, b)
    K.entrance(m, shape, *middle, base, sh, 5.0, 3.0, 3.0, sign="清華會館", guide=False)
    x, y = middle + K.rightward(heading) * 7
    z = m.at(x, y)
    K.slab(m, K.rect(x, y, 6.5, 0.4, heading + 180), z - 0.6, z + 1.9, "brick", (0.12, 0.05, 0.035))
    K.write(m, "清華會館", (*(np.array([x, y]) + K.outward(heading) * 0.21), z + 0.6), heading, 0.85, depth=0.05, colour=(0.45, 0.42, 0.36), font="kai")


def indoor_tennis(m: K.Campus, shape: Polygon) -> None:
    """室內網球場: a pale green barrel roof over an open hall. The map shows half of it; its size comes from the aerial photograph."""
    ring = np.array([(-438.4, 662.6), (-433, 626), (-397, 633), (-406, 670)])  # its first column leaves the door of the house behind it free
    base = float(m.at(*ring.T).max())
    frame, sheet = (0.30, 0.34, 0.32), (0.38, 0.44, 0.38)
    a, b, c, d = ring  # the roof bends from the side a-b to the side d-c
    u = np.linspace(0, 1, 13)
    z = base + 5.6 + 8.0 * np.sin(np.pi * u)
    for i in range(12):
        p, q = a + (d - a) * u[i], b + (c - b) * u[i]
        r, s = a + (d - a) * u[i + 1], b + (c - b) * u[i + 1]
        m.quad((*p, z[i]), (*q, z[i]), (*s, z[i + 1]), (*r, z[i + 1]), "roof_metal", sheet)
        m.quad((*r, z[i + 1] - 0.15), (*s, z[i + 1] - 0.15), (*q, z[i] - 0.15), (*p, z[i] - 0.15), "roof_metal", frame)
    for p, q in ((a, b), (d, c)):
        for t in np.linspace(0, 1, 7):
            x, y = p + (q - p) * t
            m.lathe((x, y, m.at(x, y) - 0.5), [(0.16, 0), (0.16, base + 5.7 - m.at(x, y) + 0.5)], "painted_metal", frame, segments=8)


def clinic(m: K.Campus, shape: Polygon) -> None:
    """醫輔中心: strips of pink tiles and white plaster, a red cross high on the front."""
    base, top = raise_block(m, shape, TABLE["醫輔中心"], "醫輔中心")
    a, b = K.front(shape, 130, 1.0)
    s = float(np.hypot(*(b - a))) / 2 + 9.2
    K.plate(m, a, b, box(s - 0.95, top - 0.75, s + 0.95, top + 1.0), 0.09, 0.0, "plaster", (0.62, 0.62, 0.60))
    for w, h in ((0.55, 0.18), (0.18, 0.55)):
        K.plate(m, a, b, box(s - w, top + 0.12 - h, s + w, top + 0.12 + h), 0.12, 0.09, "painted_metal", (0.42, 0.03, 0.035))


LOOKS = {"醫輔中心": clinic, "總圖書館": library, "化學館": chemistry, "化工館": chemical_engineering, "工程一館": engineering_one, "教育館": education, "第三綜合大樓": third, "第二綜合大樓": second, "劉炯朗館": computing, "物理館": physics,
         "台達館": delta, "桌球館": table_tennis, "新體育館": gymnasium, "游泳池": swimming_hall, "蒙民偉樓": meng_min_wei, "校友體育館": alumni_gym, "大禮堂": auditorium, "第二招待所": second_guest_house, "合勤演藝廳": zyxel_hall, "名人堂": hall_of_fame,
         "小吃部": food_court, "風雲樓": fengyun, "水木生活中心": shuimu, "清華會館": guest_house, "室內網球場": indoor_tennis}
