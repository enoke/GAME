"""Buildings with a shape of their own in the northern half: around the lawn, the lake and the sports grounds."""

from __future__ import annotations

import numpy as np
from shapely.affinity import scale, translate
from shapely.geometry import LineString, Point, Polygon, box

from . import kit as K
from .buildings import ASH, GRID, OLD_WHITE, RIBBON, SHEET, WARD

TILE = dict(wall=K.PINK, bay=3.3, pier=1.6, sill=1.05, head=0.75, depth=0.35)


def _half(shape: Polygon, a, b) -> Polygon:
    """The part of a shape to the left of the line a -> b."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    u = (b - a) / np.hypot(*(b - a))
    n = np.array([-u[1], u[0]])
    part = shape.intersection(Polygon([a - u * 500, b + u * 500, b + u * 500 + n * 500, a - u * 500 + n * 500]))
    return max(getattr(part, "geoms", [part]), key=lambda p: p.area)


def _floor(m: K.Campus, shape: Polygon) -> float:
    return float(np.median(m.at(*np.asarray(shape.exterior.segmentize(4.0).coords)[:, :2].T)))


def library(m: K.Campus, shape: Polygon) -> None:
    """旺宏館, the 學習資源中心: a curved house of brick in front, a white one with open galleries behind, and glass between them."""
    brick = (0.27, 0.215, 0.165)
    base = _floor(m, shape)
    oval = Polygon(K.circle(0, 0, 1, 72))
    oval = translate(scale(oval, 25.0, 17.0, origin=(0, 0)), 17.0, 525.5)
    white = Polygon([(7, 614), (-43, 552), (-17, 533), (3.5, 559), (24, 562), (51, 553), (65, 572)])
    hall = shape.union(oval).difference(white).difference(oval).buffer(-0.3).buffer(0.3)
    hall = max(getattr(hall, "geoms", [hall]), key=lambda p: p.area)
    # The oval: four storeys of brick with few, narrow bands of windows, open at the foot on the side of the road.
    ring = K.corners(oval, 0.02)
    m_top = base + 16.4
    for k, (a, b) in enumerate(zip(ring, np.roll(ring, -1, 0))):
        x, y = (a + b) / 2
        south = y < 519
        K.facade(m, a, b, base, m.at(x, y) - 1.0, 4, 4.1, wall=brick, surface="brick", corner=0.05, bay=9.0, sill=1.5, head=1.4, depth=0.5, parapet=0.0, blank=not (south and k % 9 in (1, 2, 3, 4, 5, 6)))
    K.lid(m, oval, m_top, "concrete", (0.12, 0.115, 0.11))
    K.rim(m, oval, m_top, m_top + 0.9, 0.4, "brick", brick)
    # The roof over the auditorium leans back and up to the glass.
    sheet = np.array([(2, 515.5), (31, 518), (33.5, 541), (-2, 539)])
    low, high = m_top + 0.9, m_top + 5.4
    z = np.array([low, low, high, high])
    m.quad(*np.c_[sheet, z], "roof_metal", (0.60, 0.60, 0.60))
    for i in range(4):
        j = (i + 1) % 4
        m.quad((*sheet[i], m_top), (*sheet[j], m_top), (*sheet[j], z[j]), (*sheet[i], z[i]), "glass" if i == 2 else "painted_metal", K.DARK if i == 2 else ASH)
    for x, y in ((-3.5, 512.5), (1.5, 509.6), (31, 509.3), (37, 512.4)):  # slanted legs under the curve
        m.beam((x, y, m.at(x, y) - 0.5), (x + (2.0 if x < 17 else -2.0), y + 3.2, base + 4.4), 0.8, 0.8, "plaster", K.WHITE)
    K.block(m, hall, 4, 4.0, base=base, wall=K.DARK, surface="painted_metal", glass=K.FRAME_DARK, bay=2.8, pier=0.12, sill=0.12, head=0.10, depth=0.12, corner=0.12, parapet=0.2, roof=(0.045, 0.05, 0.055))
    # The white house stands on round columns at its western end, where the galleries are open.
    a, b = np.array([-43.0, 552]), np.array([-17.0, 533])
    into = K.outward(K.compass(a, b)) * -7.0
    lower = _half(white, a + into, b + into)
    K.block(m, lower, 2, 4.2, base=base, wall=ASH, bay=2.8, pier=0.14, sill=0.2, head=0.2, depth=0.2, corner=0.4, parapet=0.0)
    under = white.difference(lower)
    K.lid(m, under, base + 8.38, "wood", K.PLANK, up=False)
    floor = base + 8.4
    u = (b - a) / np.hypot(*(b - a))
    back = into / 7.0 * 2.4
    _, top = K.block(m, _half(white, a + back, b + back), 5, 4.05, base=floor, foot=floor - 0.02, wall=K.WHITE, bay=9.0, pier=3.4, sill=1.4, head=1.2, depth=0.4, parapet=1.2, roof=(0.10, 0.10, 0.10),
                     sides=((K.compass(a, b), dict(bay=3.3, pier=0.12, sill=0.15, head=0.15, depth=0.15, corner=0.3)),))
    for i in range(6):  # five open galleries, each with a white balustrade and slender posts
        z = floor + 4.05 * i
        K.slab(m, Polygon([a, b, b + back, a + back]), z - 0.35, z, "plaster", K.WHITE)
        if i < 5:
            K.wall_along(m, np.array([a, b]) + back * 0.05, z - 0.35, z + 1.05, 0.2, "plaster", K.WHITE)
            for s in np.linspace(0.3, np.hypot(*(b - a)) - 0.3, 7):
                K.slab(m, K.rect(*(a + u * s + back * 0.12), 0.3, 0.3, 36), z, z + 3.7, "plaster", K.WHITE)
    for s in (3.0, 10.7, 18.4, 26.1, 30.6):
        x, y = a + u * s + into * 0.23
        m.lathe((x, y, m.at(x, y) - 0.8), [(0.62, 0), (0.62, base + 8.4 - m.at(x, y) + 0.8)], "plaster", K.WHITE, segments=20)
    K.roof_boxes(m, top, [(14, 582, 34, 12, 3.4, 51), (-18, 556, 10, 8, 3.2, 51)], "plaster", (0.20, 0.195, 0.19))
    for x, y in ((-20, 573), (-9, 566)):
        K.solar(m, x, y, 13, 11, 51, top + 0.6)
    K.solar(m, 23, 566, 16, 10, 51, top + 0.6)
    x, y = -15.5, 517.0  # the wall with the name, by the road
    line = K.curve([(-22, 520.5), (-15.5, 517), (-9, 512)], 1.5)
    z = m.at(*line.T)
    K.wall_along(m, line, z - 0.6, float(z.max()) + 1.15, 0.5, "concrete", K.CONCRETE)
    K.write(m, "學習資源中心　旺宏館", (*(np.array([x, y]) + K.outward(208) * 0.27), float(z.max()) + 0.42), 208, 0.52, depth=0.04, colour=K.DARK, font="kai")


def chemistry(m: K.Campus, shape: Polygon) -> None:
    """化學館: eight storeys of pink tiles below an arched crown, a lower wing with a band of blue glass, and a spiral of balconies."""
    base = _floor(m, shape)
    low = shape.intersection(Polygon([(100, 645), (141.5, 619), (155, 641), (128, 664), (118, 672)]))
    low = max(getattr(low, "geoms", [low]), key=lambda p: p.area)
    high = shape.difference(low.buffer(0.05))
    high = max(getattr(high, "geoms", [high]), key=lambda p: p.area)
    K.block(m, low, 5, 3.6, base=base, roof=K.TERRACOTTA, **TILE)
    a, b = K.front(low, 215, 0.35)
    K.plate(m, a, b, box(3.0, base + 11.2, float(np.hypot(*(b - a))) - 2.0, base + 17.2), 0.35, 0.0, "glass", (0.022, 0.075, 0.115))
    _, top = K.block(m, high, 8, 3.55, base=base, **TILE)
    a, b = K.front(high, 217, near=(165, 605))
    wide = float(np.hypot(*(b - a)))
    c = wide * 0.52
    arch = LineString([(c + 7.5 * np.cos(t), top - 0.4 + 4.0 * np.sin(t)) for t in np.linspace(0, np.pi, 17)])
    K.plate(m, a, b, arch.buffer(0.55, cap_style="flat"), 1.6, -0.6, "plaster", K.PALE)
    K.plate(m, a, b, Polygon([*arch.coords, (c - 7.5, top - 0.5)]), 0.3, 0.0, "plaster", K.PINK)
    K.plate(m, a, b, box(c - 8, base + 25.4, c + 8, base + 26.2), 1.5, 0.0, "plaster", K.PALE)
    portal = box(c - 7, base - 1.5, c + 9, base + 14.4).difference(box(c - 4.6, base - 1.5, c + 6.6, base + 3.6))
    holes = [box(c - 5.4 + 3.1 * i, base + 5.4 + 3.5 * k, c - 3.9 + 3.1 * i, base + 7.1 + 3.5 * k) for i in range(5) for k in range(3)]
    for h in holes:
        portal = portal.difference(h)
    K.plate(m, a, b, portal, 1.8, 0.0, "plaster", K.PALE)
    middle = a + (b - a) * (c + 1.0) / wide
    K.entrance(m, high, *(middle + K.outward(K.compass(a, b)) * 4), base, 3.55, 7.0, 3.6, 3.3, K.PALE)
    x, y = 112.5, 643.0  # the stair that winds up at the corner
    for i in range(8):
        z = base + 2.6 + i * 2.9
        turn = 20 + 24 * i
        ring = [(0, 0)] + [(3.0 * np.cos(t), 3.0 * np.sin(t)) for t in np.radians(np.linspace(turn, turn + 230, 14))]
        K.slab(m, translate(Polygon(ring), x, y), z, z + 1.15, "plaster", K.PALE)
    m.lathe((x, y, base - 1.0), [(1.1, 0), (1.1, 27.0)], "plaster", K.PALE, segments=16)
    m.lathe((x, y, base + 26.0), [(3.3, 0), (3.6, 1.6), (3.6, 1.9)], "plaster", K.PALE, segments=20)


def chemical_engineering(m: K.Campus, shape: Polygon) -> None:
    """化工館: pink tiles with paler bands, a gable over the middle, and a wide flight of steps to the sundial."""
    base = _floor(m, shape) + 1.0
    _, top = K.block(m, shape, 7, 3.6, base=base, wall=K.PINK, band=(0.47, 0.33, 0.27), bay=3.2, pier=1.5, sill=1.05, head=0.8, depth=0.35)
    a, b = K.front(shape, 141, near=(76, 623))
    wide = float(np.hypot(*(b - a)))
    K.plate(m, a, b, Polygon([(0.5, top - 0.2), (wide - 0.5, top - 0.2), (wide - 0.5, top + 1.2), (wide / 2, top + 4.2), (0.5, top + 1.2)]), 0.3, -0.6, "plaster", K.PINK)
    K.entrance(m, shape, 78, 621, base, 3.6, 9.0, 4.0, 3.6, K.PALE)


def engineering_one(m: K.Campus, shape: Polygon) -> None:
    """工程一館: a long slab of nine storeys, pink below and pale above, with a tower of pink tiles at the end."""
    base = _floor(m, shape)
    look = dict(bay=3.4, pier=0.6, sill=1.0, head=0.65, depth=0.4)
    _, middle = K.block(m, shape, 6, 3.7, base=base, wall=(0.50, 0.33, 0.27), band=(0.52, 0.38, 0.33), parapet=0.0, **look)
    _, top = K.block(m, shape, 3, 3.7, base=middle, foot=middle, wall=K.PALE, **look)
    a, b = K.front(shape, 306)
    u = (b - a) / np.hypot(*(b - a))
    into = -K.outward(K.compass(a, b))
    tower = Polygon([b - u * 8 - into * 1.4, b - into * 1.4, b + into * 9, b - u * 8 + into * 9])
    K.block(m, tower, 10, 3.75, base=base, wall=K.PINK, bay=8.0, pier=3.0, sill=1.2, head=0.9)
    K.entrance(m, shape, *(a + u * 46 - into * 5), base, 3.7, 8.0, 4.0, 3.4, K.PALE)
    K.roof_boxes(m, top, [(*(a + u * 40 + into * 8), 14, 8, 3.6, K.compass(a, b) + 180)], "plaster", K.PALE)


def education(m: K.Campus, shape: Polygon) -> None:
    """教育館, 1973: three storeys around a court, with a flat roof that reaches far over the walls."""
    base = _floor(m, shape) + 0.3
    x, y = shape.centroid.coords[0]
    court = Polygon(K.rect(x, y, 14, 14, 54))
    ring = Polygon(shape.exterior.coords, [court.exterior.coords])
    _, top = K.block(m, ring, 3, 3.9, base=base, wall=(0.33, 0.315, 0.28), bay=4.2, pier=0.45, sill=1.25, head=0.75, depth=0.7, parapet=0.0)
    K.slab(m, Polygon(shape.simplify(1.0).buffer(1.9, join_style="mitre").exterior.coords, [court.exterior.coords]), top, top + 0.55, "concrete", (0.30, 0.29, 0.26))
    K.lid(m, court.buffer(-0.1), top + 0.3, "glass", (0.03, 0.05, 0.055))
    K.solar(m, x - 11, y + 2, 14, 12, 144, top + 0.7)
    K.entrance(m, shape, -32, 560, base, 3.9, 6.0, 4.0, 3.2, (0.33, 0.315, 0.28))


def third(m: K.Campus, shape: Polygon) -> None:
    """第三綜合大樓: nine storeys, a white grid of square windows, and dark bands over the glass of the entrance."""
    base = _floor(m, shape) + 0.4
    _, top = K.block(m, shape, 9, 3.55, base=base, **dict(GRID, bay=2.9, pier=1.15, sill=1.2, head=0.85, depth=0.6))
    a, b = K.front(shape, 0)
    wide = float(np.hypot(*(b - a)))
    K.plate(m, a, b, box(wide / 2 - 8, base, wide / 2 + 8, base + 10.2), 0.25, 0.0, "glass", (0.02, 0.022, 0.024))
    for i in range(6):
        K.plate(m, a, b, box(wide / 2 - 8, base + 11.8 + 3.55 * i, wide / 2 + 8, base + 13.6 + 3.55 * i), 0.06, 0.0, "glass", (0.025, 0.027, 0.03))
        K.plate(m, a, b, box(wide / 2 - 8.6, base + 13.6 + 3.55 * i, wide / 2 + 8.6, base + 15.35 + 3.55 * i), 0.35, 0.0, "plaster", K.WHITE)
    K.entrance(m, shape, *((a + b) / 2 + K.outward(K.compass(a, b)) * 5), base, 3.55, 8.0, 3.0, 3.4)
    K.roof_boxes(m, top, [(-128, 459, 12, 10, 3.6, 0), (-84, 492, 10, 10, 3.6, 0)])


def second(m: K.Campus, shape: Polygon) -> None:
    """第二綜合大樓: eight white storeys with walls of glass before the hall, towards the road and towards the court."""
    base = _floor(m, shape) + 0.3
    _, top = K.block(m, shape, 8, 3.6, base=base, **dict(GRID, bay=3.4, pier=1.3, sill=1.1, head=0.8, depth=0.55))
    for heading, left in ((180, 38.0), (0, 4.0)):
        a, b = K.front(shape, heading)
        left = min(left, float(np.hypot(*(b - a))) - 21)
        _curtain(m, a, b, left, left + 20, base, base + 10.6, (0.05, 0.05, 0.035))
        middle = a + (b - a) * (left + 10) / np.hypot(*(b - a))
        K.entrance(m, shape, *(middle + K.outward(K.compass(a, b)) * 3), base, 3.6, 8.0, 3.4, 3.2, posts_=False)
    K.roof_boxes(m, top, [(-134, 418, 12, 12, 3.6, 0), (-86, 428, 8, 10, 3.4, 0)])


def _curtain(m: K.Campus, a, b, left: float, right: float, low: float, high: float, colour) -> None:
    """A wall of glass in thin frames, in front of the wall a -> b."""
    K.plate(m, a, b, box(left, low, right, high), 0.4, 0.0, "glass", colour)
    for x in np.linspace(left, right, max(2, round((right - left) / 2.6)) + 1):
        K.plate(m, a, b, box(x - 0.05, low, x + 0.05, high), 0.5, 0.4, "painted_metal", K.DARK, solid=False)
    for z in np.linspace(low, high, max(2, round((high - low) / 1.6)) + 1):
        K.plate(m, a, b, box(left, z - 0.04, right, z + 0.04), 0.5, 0.4, "painted_metal", K.DARK, solid=False)


def second_guest_house(m: K.Campus, shape: Polygon) -> None:
    """第二招待所: eight white storeys with balconies, and a porch below a wide, flat arch."""
    base = _floor(m, shape) + 0.4
    K.block(m, shape, 8, 3.1, base=base, **dict(WARD, wall=K.WHITE, bay=3.6, pier=1.5))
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
    for k in range(2, 8):
        K.plate(m, a, b, box(s - 4.0, base + 3.1 * k - 0.15, s + 4.0, base + 3.1 * k + 0.95), 1.1, 0.0, "plaster", K.WHITE)


def computing(m: K.Campus, shape: Polygon) -> None:
    """資電館, today 劉炯朗館: eight white storeys around a court that opens to the east, with a red diamond over the door."""
    base = _floor(m, shape) + 0.4
    _, top = K.block(m, shape, 8, 3.1, base=base, **dict(GRID, bay=3.3, pier=1.7, sill=1.0, head=0.7, depth=0.3))
    a, b = np.array([-230.0, 483]), np.array([-230.0, 509])
    K.plate(m, a, b, Polygon([(13, base + 12.5), (14.9, base + 14.6), (13, base + 16.7), (11.1, base + 14.6)]), 0.5, 0.0, "plaster", K.RED)
    K.entrance(m, shape, -222, 496, base, 3.1, 8.0, 5.0, 3.0)
    K.roof_boxes(m, top, [(-241, 496, 10, 14, 6.0, 0)])


def physics(m: K.Campus, shape: Polygon) -> None:
    """物理館: frames of bare concrete, stepping up to towers that end in wide coffered crowns."""
    grey = (0.33, 0.32, 0.285)
    base = _floor(m, shape) + 0.6
    look = dict(wall=grey, surface="concrete", bay=5.2, pier=0.9, sill=1.2, head=0.5, depth=1.1, band=(0.40, 0.39, 0.35))
    _, top = K.block(m, shape, 4, 3.9, base=base, roof=(0.23, 0.225, 0.21), **look)
    for x, y, w, d, floors in ((-258, 428, 13, 13, 2), (-240, 428, 14, 13, 1), (-219, 429, 17, 13, 2), (-258, 396, 13, 13, 2), (-219, 398, 17, 13, 2), (-198, 414, 14, 14, 1), (-245, 411, 14, 16, 3)):
        part = Polygon(K.rect(x, y, w, d)).intersection(shape.buffer(0.2))
        if part.geom_type != "Polygon" or part.area < 60:
            continue
        _, roof = K.block(m, part, floors, 3.9, base=top, foot=top, parapet=0.0, **{**look, "corner": 0.9})
        inner, outer = part.minimum_rotated_rectangle, part.minimum_rotated_rectangle.buffer(1.5, join_style="mitre")
        lower, upper = K.corners(inner), K.corners(outer)
        for i in range(4):
            j = (i + 1) % 4
            m.quad((*lower[i], roof - 0.8), (*lower[j], roof - 0.8), (*upper[j], roof + 0.9), (*upper[i], roof + 0.9), "concrete", grey)
            m.quad((*upper[i], roof + 0.9), (*upper[j], roof + 0.9), (*upper[j], roof + 2.0), (*upper[i], roof + 2.0), "concrete", grey)
        # The coffers of the crown, open to the sky.
        K.lid(m, outer, roof + 1.0, "concrete", (0.05, 0.05, 0.048))
        x0, y0, x1, y1 = outer.bounds
        for v in np.linspace(x0, x1, max(3, int((x1 - x0) / 2.6)) + 1):
            m.box((v, (y0 + y1) / 2, roof + 1.0), (0.45, y1 - y0, 1.0), "concrete", grey)
        for v in np.linspace(y0, y1, max(3, int((y1 - y0) / 2.6)) + 1):
            m.box(((x0 + x1) / 2, v, roof + 1.0), (x1 - x0, 0.45, 1.0), "concrete", grey)
    K.entrance(m, shape, -184, 414, base, 3.9, 6.0, 5.0, 3.5, grey, "concrete")


def delta(m: K.Campus, shape: Polygon) -> None:
    """台達館, 27 m high with nine levels: a square around a court, its front of glass in a frame of terracotta."""
    base = _floor(m, shape)
    _, top = K.block(m, shape, 9, 3.0, base=base, wall=(0.47, 0.38, 0.32), band=(0.40, 0.36, 0.33), bay=4.6, pier=1.4, sill=0.95, head=0.55, depth=0.9, parapet=0.9)
    a, b = K.front(shape, 180)
    wide = float(np.hypot(*(b - a)))
    K.plate(m, a, b, box(9, base + 3.4, wide - 15, base + 21), 0.9, 0.0, "glass", (0.045, 0.06, 0.068))
    for x in np.arange(9, wide - 14.9, 2.8):
        K.plate(m, a, b, box(x - 0.05, base + 3.4, x + 0.05, base + 21), 1.0, 0.9, "painted_metal", K.STEEL, solid=False)
    for z in np.arange(3.4, 21.1, 2.2):
        K.plate(m, a, b, box(9, base + z - 0.05, wide - 15, base + z + 0.05), 1.0, 0.9, "painted_metal", K.STEEL, solid=False)
    K.plate(m, a, b, box(7.4, base + 2.4, wide - 13.4, base + 23.4).difference(box(9, base + 3.4, wide - 15, base + 21)), 1.7, 0.0, "plaster", K.TERRACOTTA)
    K.write(m, "台達館", (*(a + (b - a) * 0.5 + K.outward(180) * 1.72), base + 21.5), 180, 1.3, depth=0.1, colour=K.WHITE, font="hei")
    K.entrance(m, shape, *((a + b) / 2 + K.outward(180) * 4), base, 3.0, 9.0, 3.6, 2.9, K.TERRACOTTA)
    K.solar(m, -236, 560, 22, 10, 0, top + 0.5)
    K.solar(m, -253, 603, 34, 8, 0, top + 0.5)


def table_tennis(m: K.Campus, shape: Polygon) -> None:
    """桌球館, 1971, by 張昌華: thin shells of concrete that open towards both sides like umbrellas, five to a side."""
    base = _floor(m, shape) + 0.2
    ring = K.corners(shape, 1.0)
    west, south, east, north = shape.bounds
    walls = Polygon([(west + 4.2, south + 1.2), (east - 4.2, south + 1.2), (east - 4.2, north - 1.2), (west + 4.2, north - 1.2)])
    K.block(m, walls, 2, 3.0, base=base, wall=K.WHITE, bay=(north - south - 2.4) / 5, pier=2.6, sill=1.0, head=0.7, depth=0.3, parapet=0.0, blank=(0, 180))
    eaves, bay, rise = base + 8.2, (north - south) / 5, 2.6
    middle = (west + east) / 2
    # Each bay is a pointed vault: from low springings between the bays to a ridge over its middle, lifted at the free edge.
    for side, edge in ((-1, west), (1, east)):
        for k in range(5):
            y0, y1, yc = south + k * bay, south + (k + 1) * bay, south + (k + 0.5) * bay
            wall = edge - side * 4.2
            for ya, yb, flip in ((y0, yc, False), (y1, yc, True)):
                spots = [(edge, ya, eaves + 0.4), (edge, yb, eaves + 0.7), (wall, yb, eaves - 0.3), (wall, ya, eaves - rise)]
                spots = spots if (side < 0) == flip else spots[::-1]
                m.quad(*spots, "plaster", K.WHITE)
                m.quad((edge, ya, eaves + 0.4), (edge, yb, eaves + 0.7), (edge, yb, eaves + 0.92), (edge, ya, eaves + 0.62), "plaster", K.WHITE) if (side < 0) == flip else m.quad((edge, yb, eaves + 0.7), (edge, ya, eaves + 0.4), (edge, ya, eaves + 0.62), (edge, yb, eaves + 0.92), "plaster", K.WHITE)
                # the wall in the pointed arch, with its dark window
                tri = [(wall, ya, base + 5.4), (wall, yb, base + 5.4), (wall, yb, eaves - 0.3), (wall, ya, eaves - rise)]
                tri = tri if (side < 0) == flip else tri[::-1]
                m.quad(*tri, "plaster", K.WHITE)
                w = wall + side * 0.06
                win = [(w, ya + (yb - ya) * 0.42, base + 6.0), (w, yb, base + 6.0), (w, yb, eaves - 0.9), (w, ya + (yb - ya) * 0.42, base + 6.5)]
                win = win if (side < 0) == flip else win[::-1]
                m.quad(*win, "glass", (0.03, 0.035, 0.04))
            for y in ((y0, y1) if k == 4 else (y0,)):
                y = np.clip(y, south + 0.25, north - 0.25)
                fin = Polygon([(0, base - 1.4), (3.6, base - 1.4), (1.0, eaves - rise + 0.2), (0, eaves - rise + 0.2)])
                K.plate(m, (wall, y), (wall + side, y), fin, 0.2, -0.2, "plaster", K.WHITE)
        K.wall_along(m, np.array([(edge - side * 3.3, south + 1.2), (edge - side * 3.3, north - 1.2)]), base + 2.9, base + 3.9, 0.25, "plaster", K.WHITE)
        K.slab(m, box(min(edge - side * 4.3, edge - side * 3.2), south + 1.2, max(edge - side * 4.3, edge - side * 3.2), north - 1.2), base + 2.8, base + 3.0, "plaster", K.WHITE)
    xs, rows = np.linspace(west, east, 13), 41
    ys = np.linspace(south, north, rows)
    # The upper side: ribs over the springings, a slow rise to the middle.
    gx, gy = np.meshgrid(xs, ys)
    wave = np.abs(((gy - south) / bay) % 1.0 - 0.5) * 2
    gz = eaves + 0.62 + 0.3 * (1 - wave) + 1.5 * (1 - (np.abs(gx - middle) / (east - middle)) ** 2)
    index = np.arange(gx.size).reshape(gx.shape)
    q = np.stack([index[:-1, :-1], index[:-1, 1:], index[1:, 1:], index[1:, :-1]], -1).reshape(-1, 4)
    m.add(np.c_[gx.ravel(), gy.ravel(), gz.ravel()], np.concatenate([q[:, [0, 1, 2]], q[:, [0, 2, 3]]]), "plaster", (0.62, 0.62, 0.60))
    for y, sign in ((south, 1), (north, -1)):
        j = 0 if sign > 0 else rows - 1
        for i in range(12):
            quad = [(xs[i], y, eaves + 0.4), (xs[i + 1], y, eaves + 0.4), (xs[i + 1], y, gz[j, i + 1]), (xs[i], y, gz[j, i])]
            m.quad(*(quad if sign > 0 else quad[::-1]), "plaster", K.WHITE)
        w = Polygon([(west + 4.2, y + sign * 1.2), (east - 4.2, y + sign * 1.2), (east - 4.2, y + sign * 1.5), (west + 4.2, y + sign * 1.5)])
        K.slab(m, w, base + 5.9, eaves + 0.5, "plaster", K.WHITE)
        K.lid(m, box(west, min(y, y + sign * 1.5), east, max(y, y + sign * 1.5)), eaves + 0.4, "plaster", K.WHITE, up=False)
    K.lid(m, walls, base + 5.98, "concrete", K.ROOF)
    K.entrance(m, walls, west, (south + north) / 2, base, 3.0, 4.0, 3.4, 2.7, posts_=False)
    K.board(m, west - 4, south + 8, m.at(west - 4, south + 8), 270, 1.3, 0.6, K.DARK, ["桌球館"], legs=0.7)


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
        K.facade(m, p, q, base, foot, 1, high - 0.3, wall=K.WHITE, glass=K.FRAME_DARK, bay=wide / count, pier=0.05, sill=0.4, head=0.4, corner=0.05, depth=0.02, parapet=0.0, panes=3)
    K.lid(m, shape.simplify(1.0), base + high - 0.4, "concrete", K.ROOF)
    K.rim(m, shape.simplify(1.0), base + high - 0.4, base + high, 0.9, "plaster", K.WHITE)
    west, south, east, north = shape.bounds
    for y in np.linspace(south + 12, north - 12, 4):
        K.solar(m, (west + east) / 2 - 8, y, 12, (north - south) / 5, 0, base + high - 0.2)
        K.solar(m, (west + east) / 2 + 8, y, 12, (north - south) / 5, 0, base + high - 0.2)
    p, heading, z = K.entrance(m, shape, *door_at, base, 4.0, 7.0, 4.6, 3.4)
    K.write(m, name, (*(p + K.outward(heading) * 4.61), z + 3.42), heading, 0.42, depth=0.04, colour=(0.10, 0.02, 0.10), font="kai")


def gymnasium(m: K.Campus, shape: Polygon) -> None:
    _gym(m, shape, "體育館", 14.0, (-322, 331))


def swimming_hall(m: K.Campus, shape: Polygon) -> None:
    _gym(m, shape, "千紫游泳館", 12.0, (-326, 494))


def meng_min_wei(m: K.Campus, shape: Polygon) -> None:
    """蒙民偉樓: white, with coloured pipes in front of the glass and two tall banners on the stair tower."""
    base = _floor(m, shape) + 0.3
    _, top = K.block(m, shape, 4, 3.5, base=base, wall=K.WHITE, bay=3.4, pier=0.7, sill=0.9, head=0.6, depth=0.4, roof=(0.085, 0.115, 0.050))
    west, south, east, north = shape.bounds
    tower = box(east - 11, south - 0.6, east + 0.6, south + 9)
    K.block(m, tower, 5, 3.9, base=base, wall=K.WHITE, bay=6.0, pier=3.4, sill=1.0, head=0.8)
    a, b = np.array([east + 0.6, south - 0.6]), np.array([east + 0.6, south + 9.0])
    for s, words in ((2.0, "WORK HARD"), (6.8, "DREAM BIG")):
        K.plate(m, a, b, box(s, base + 3.0, s + 1.6, base + 18.0), 0.12, 0.0, "plaster", (0.22, 0.09, 0.27))
    blue, orange = (0.05, 0.22, 0.42), (0.50, 0.16, 0.02)
    x = east + 2.2
    for z, colour in ((base + 3.6, blue), (base + 7.1, orange), (base + 10.6, blue)):
        K.tube(m, [(x, south + 11, z), (x, north - 1, z)], 0.12, "painted_metal", colour)
    for y in np.linspace(south + 11, north - 1, 6):
        K.tube(m, [(x, y, base - 1.0), (x, y, base + 10.6)], 0.10, "painted_metal", orange if int(y) % 2 else blue)
    K.entrance(m, shape, east, (south + north) / 2 + 2, base, 3.5, 6.0, 2.4, 3.0, posts_=False)


def alumni_gym(m: K.Campus, shape: Polygon) -> None:
    """校友體育館, 2012: three storeys behind ribbed metal, pale above and dark over the entrance, with a corner that is round."""
    base = _floor(m, shape)
    west, south, east, north = shape.bounds
    pale, dark = (0.52, 0.53, 0.54), (0.19, 0.185, 0.18)
    long = shape.intersection(box(west - 1, south + 16, east + 1, north + 1))
    head = shape.intersection(box(west - 1, south - 1, east + 1, south + 16))
    K.block(m, long, 2, 4.4, base=base, wall=pale, surface="roof_metal", bay=6.0, pier=1.2, sill=2.2, head=0.9, depth=0.25, roof=SHEET)
    _, top = K.block(m, head, 3, 4.6, base=base, wall=pale, surface="roof_metal", bay=9.0, pier=6.0, sill=2.2, head=1.2, depth=0.3, parapet=1.4, roof=SHEET)
    for y in np.arange(south + 22, north - 3, 7.0):
        K.solar(m, (west + east) / 2, y, 16, 4.0, 0, base + 9.0, 1)
    a, b = K.front(head, 180, 1.0)
    wide = float(np.hypot(*(b - a)))
    K.plate(m, a, b, box(wide * 0.42, base + 3.3, wide + 0.6, base + 8.6), 2.4, 0.0, "roof_metal", dark)
    K.plate(m, a, b, box(wide * 0.52, base + 4.4, wide * 0.94, base + 7.4), 2.45, 2.4, "glass", (0.03, 0.033, 0.036))
    for s in (0.5, 0.96):
        x, y = a + (b - a) * s + K.outward(180) * 1.9
        m.lathe((x, y, m.at(x, y) - 0.5), [(0.28, 0), (0.28, base + 3.4 - m.at(x, y) + 0.5)], "plaster", K.WHITE, segments=14)
    K.write(m, "校友體育館", (*((a + b) / 2 + K.outward(180) * 0.03), top - 1.6), 180, 1.5, depth=0.12, colour=(0.07, 0.07, 0.07), font="kai")
    K.entrance(m, head, *(a + (b - a) * 0.72 + K.outward(180) * 3), base, 4.6, 7.0, 2.4, 3.2, dark, posts_=False)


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
    K.entrance(m, shape, -30, 447, base, 3.4, 5.0, 3.0, 2.9)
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
    K.entrance(m, shape, -158, 366, base, 3.7, 5.0, 3.0, 3.0)


def food_court(m: K.Campus, shape: Polygon) -> None:
    """小吃部, 1963: one long white storey behind wide steps, with a small tiled roof over the door."""
    base = _floor(m, shape) + 1.0
    _, top = K.block(m, shape, 1, 4.6, base=base, wall=K.WHITE, bay=5.0, pier=1.6, sill=1.9, head=0.6, depth=0.3, down=0, roof=(0.17, 0.21, 0.13))
    a, b = K.front(shape, 0, 1.0)
    p, heading, z = K.entrance(m, shape, *((a + b) / 2 + (0, 4)), base, 4.6, 8.0, 3.0, 2.9, posts_=True)
    x, y = p + K.outward(heading) * 1.5
    ridge = z + 4.5
    for s in (-1, 1):
        q = [(x - 5.4, y + s * 2.2, z + 3.3), (x + 5.4, y + s * 2.2, z + 3.3), (x + 5.0, y, ridge), (x - 5.0, y, ridge)]
        m.quad(*(q if s < 0 else q[::-1]), "roof_tiles", (0.24, 0.24, 0.23))
    for s in (-1, 1):
        t = [(x + s * 5.2, y - 2.1, z + 3.3), (x + s * 5.2, y + 2.1, z + 3.3), (x + s * 5.0, y, ridge)]
        m.add(t, [[0, 1, 2]] if s > 0 else [[0, 2, 1]], "plaster", K.WHITE)
    K.write(m, "小吃部", (*(p + K.outward(heading) * 0.05), top - 1.1 + 0.9), heading, 0.8, depth=0.08, colour=K.RED, font="kai")


def fengyun(m: K.Campus, shape: Polygon) -> None:
    """風雲樓, 1991: white, a drum of glass on slanted legs towards the roundabout, and a tower with the words 風雲際會 水木清華."""
    base = _floor(m, shape)
    drum = max((p for p in [shape.intersection(Point(20, 190).buffer(15))]), key=lambda p: p.area)
    rest = shape.difference(drum)
    rest = max(getattr(rest, "geoms", [rest]), key=lambda p: p.area)
    K.block(m, rest, 4, 4.0, base=base, simplify=0.6, wall=K.WHITE, bay=4.4, pier=1.1, sill=1.15, head=0.8, depth=0.4)
    # The drum begins one storey up.
    ring = drum.simplify(0.4)
    z = base + 4.6
    for p in np.asarray(ring.exterior.segmentize(6.5).coords)[:-1]:
        q = np.asarray(ring.centroid.coords[0]) + (p[:2] - np.asarray(ring.centroid.coords[0])) * 0.72
        m.beam((*q, m.at(*q) - 0.6), (*p[:2], z + 0.2), 0.7, 0.7, "plaster", K.WHITE)
    K.lid(m, ring, z, "plaster", K.WHITE, up=False)
    _, top = K.block(m, ring, 3, 3.9, base=z, foot=z, wall=K.WHITE, glass=K.glazing((0.10, 0.24, 0.28)), bay=2.8, pier=0.14, sill=0.5, head=0.3, depth=0.2, corner=0.1, parapet=1.3)
    core = Polygon(K.rect(26, 184, 12, 9, 35))
    K.block(m, core, 2, 4.0, base=base, wall=ASH, bay=2.8, pier=0.12, sill=0.2, head=0.2, depth=0.1)
    tower = Polygon(K.rect(37, 173, 9.5, 7.5, 35))
    K.block(m, tower, 6, 4.0, base=base, wall=K.WHITE, bay=9.0, pier=6.0, sill=1.5, head=1.5, parapet=0.6)
    a, b = K.front(tower, 215, 0.1)
    up = base + 22.6
    for s, words in ((0.62, "風雲際會"), (0.38, "水木清華")):
        K.write(m, words, (*(a + (b - a) * s + K.outward(215) * 0.02), up), 215, 1.35, depth=0.1, colour=(0.06, 0.06, 0.065), font="kai", vertical=True)
    K.entrance(m, core, *(np.array([26, 184]) + K.outward(215) * 9), base, 4.0, 6.0, 1.6, 3.0, posts_=False)


def shuimu(m: K.Campus, shape: Polygon) -> None:
    """水木生活中心, 1982: white, with windows like quarter circles upstairs and green awnings below."""
    base = _floor(m, shape) + 0.6
    _, top = K.block(m, shape, 3, 3.7, base=base, wall=(0.56, 0.55, 0.51), bay=5.4, pier=1.1, sill=1.0, head=0.8, depth=0.4, roof=(0.15, 0.15, 0.15))
    a, b = K.front(shape, 217, 1.0)
    wide = float(np.hypot(*(b - a)))
    count = round(wide / 5.4)
    for k in range(count):
        c = wide * (k + 0.5) / count
        arch = [(c + 2.3 * np.cos(t), base + 8.1 + 2.3 * np.sin(t)) for t in np.linspace(0, np.pi, 13)]
        K.plate(m, a, b, Polygon([(c + 2.6, base + 7.6), (c + 2.6, base + 11.0), (c - 2.6, base + 11.0), (c - 2.6, base + 7.6)]).difference(Polygon([(c + 2.3, base + 7.9), *arch, (c - 2.3, base + 7.9)])), 0.06, -0.1, "plaster", (0.56, 0.55, 0.51))
        if k % 2:
            u = (b - a) / wide
            n = K.outward(K.compass(a, b))
            p, q = a + u * (c - 2.4), a + u * (c + 2.4)
            m.quad((*(p + n * 1.3), base + 2.6), (*(q + n * 1.3), base + 2.6), (*(q + n * 0.05), base + 3.5), (*(p + n * 0.05), base + 3.5), "painted_metal", (0.02, 0.15, 0.07), solid=False)
    p, heading, z = K.entrance(m, shape, -62, 190, base, 3.7, 6.0, 3.0, 3.0)
    x, y = -78.0, 201.0
    z = m.at(x, y)
    K.slab(m, Polygon(K.rect(x, y, 5.0, 0.4, 57)), z - 0.8, z + 6.4, "plaster", (0.56, 0.55, 0.51))
    for t, words in ((0.8, "水木"), (-0.8, "生活中心")):
        K.write(m, words, (*(np.array([x, y]) + K.outward(237) * 0.21 + K.rightward(237) * t), z + 4.9), 237, 0.95, depth=0.06, colour=K.PURPLE, font="kai", vertical=True)
    K.solar(m, -40, 205, 30, 12, 36, top + 0.5)


def guest_house(m: K.Campus, shape: Polygon) -> None:
    """清華會館, 2006: ten storeys, white, stepping back at the sides, behind a brown wall with the name."""
    base = _floor(m, shape) + 0.4
    K.block(m, shape, 10, 3.3, base=base, **dict(WARD, wall=(0.56, 0.55, 0.52), bay=3.0, pier=1.1))
    ring = K.corners(shape, 1.5)
    a, b = max(zip(ring, np.roll(ring, -1, 0)), key=lambda s: np.hypot(*(s[1] - s[0])) * (s[0][1] + s[1][1] < 2 * shape.centroid.y))
    middle = (a + b) / 2 + K.outward(K.compass(a, b)) * 9
    heading = K.compass(a, b)
    K.entrance(m, shape, *middle, base, 3.3, 5.0, 3.0, 3.0)
    x, y = middle + K.rightward(heading) * 7
    z = m.at(x, y)
    K.slab(m, K.rect(x, y, 6.5, 0.4, heading + 180), z - 0.6, z + 1.9, "brick", (0.12, 0.05, 0.035))
    K.write(m, "清華會館", (*(np.array([x, y]) + K.outward(heading) * 0.21), z + 0.6), heading, 0.85, depth=0.05, colour=(0.45, 0.42, 0.36), font="kai")


def indoor_tennis(m: K.Campus, shape: Polygon) -> None:
    """室內網球場: a pale green barrel roof over an open hall. The map shows half of it; its size comes from the aerial photograph."""
    ring = np.array([(-440, 664), (-433, 626), (-397, 633), (-406, 670)])
    base = float(m.at(*ring.T).max())
    frame, sheet = (0.30, 0.34, 0.32), (0.38, 0.44, 0.38)
    a, b, c, d = ring  # the roof bends from the side a-b to the side d-c
    u = np.linspace(0, 1, 13)
    z = base + 5.0 + 5.2 * np.sin(np.pi * u)
    for i in range(12):
        p, q = a + (d - a) * u[i], b + (c - b) * u[i]
        r, s = a + (d - a) * u[i + 1], b + (c - b) * u[i + 1]
        m.quad((*p, z[i]), (*q, z[i]), (*s, z[i + 1]), (*r, z[i + 1]), "roof_metal", sheet)
        m.quad((*r, z[i + 1] - 0.15), (*s, z[i + 1] - 0.15), (*q, z[i] - 0.15), (*p, z[i] - 0.15), "roof_metal", frame)
    for p, q in ((a, b), (d, c)):
        for t in np.linspace(0, 1, 7):
            x, y = p + (q - p) * t
            m.lathe((x, y, m.at(x, y) - 0.5), [(0.16, 0), (0.16, base + 5.1 - m.at(x, y) + 0.5)], "painted_metal", frame, segments=8)


LOOKS = {"總圖書館": library, "化學館": chemistry, "化工館": chemical_engineering, "工程一館": engineering_one, "教育館": education, "第三綜合大樓": third, "第二綜合大樓": second, "劉炯朗館": computing, "物理館": physics,
         "台達館": delta, "桌球館": table_tennis, "新體育館": gymnasium, "游泳池": swimming_hall, "蒙民偉樓": meng_min_wei, "校友體育館": alumni_gym, "大禮堂": auditorium, "第二招待所": second_guest_house, "合勤演藝廳": zyxel_hall, "名人堂": hall_of_fame,
         "小吃部": food_court, "風雲樓": fengyun, "水木生活中心": shuimu, "清華會館": guest_house, "室內網球場": indoor_tennis}
