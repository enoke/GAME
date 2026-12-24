"""Buildings with a shape of their own in the southern half: institutes on the hill and the new houses by the southern gate."""

from __future__ import annotations

import numpy as np
from shapely.affinity import rotate, scale, translate
from shapely.geometry import LineString, Point, Polygon, box

from . import kit as K
from .buildings import ASH, GRID, SHEET, WARD
from .north import _curtain, _floor, _half

RAW = (0.225, 0.225, 0.22)


def reactor(m: K.Campus, shape: Polygon) -> None:
    """原子爐, 1961: halls clad in pale blue ribs, a grey tank and a dark fence."""
    blue, base = (0.21, 0.40, 0.50), _floor(m, shape)
    halls = [(box(-262, -88, -234, -56), 19.0), (box(-259, -100, -233.5, -88), 9.0), (box(-270, -55, -231, -42), 9.5), (box(-272, -81, -262, -66), 7.0), (box(-285, -66, -270, -49), 6.5)]
    for hall, high in halls:
        K.slab(m, hall, base - 5.0, base + high, "painted_metal", blue)
        west, south, east, north = hall.bounds
        for x in np.arange(west + 1.5, east, 3.0):
            for y in (south, north):
                m.box((x, y, base - 2.0), (0.5, 0.7, high + 1.6), "painted_metal", (0.24, 0.45, 0.55))
        for y in np.arange(south + 1.5, north, 3.0):
            for x in (west, east):
                m.box((x, y, base - 2.0), (0.7, 0.5, high + 1.6), "painted_metal", (0.24, 0.45, 0.55))
        K.slab(m, hall.buffer(0.35, join_style="mitre"), base + high, base + high + 0.5, "painted_metal", (0.26, 0.47, 0.57))
    a, b = np.array([-270.0, -42.0]), np.array([-231.0, -42.0])
    K.plate(m, b, a, box(6, base + 3.5, 33, base + 5.2), 0.12, 0.0, "glass", (0.03, 0.05, 0.055))
    K.entrance(m, box(-270, -55, -231, -42), -250, -38, base, 4.0, 5.0, 2.6, 3.0, blue, "painted_metal")
    x, y = -278.0, -74.0
    m.lathe((x, y, m.at(x, y) - 1.0), [(3.2, 0), (3.2, 11.5), (3.0, 11.6), (0.0, 12.2)], "painted_metal", (0.10, 0.105, 0.11), segments=28)
    fence = K.along(np.array([(-290, -44), (-287, -34), (-226, -33), (-222, -44)]), 1.5)
    z = m.at(*fence.T)
    K.posts(m, fence, z, 2.4, 0.08, 1.9, "painted_metal", K.DARK, sink=0.3)
    for h in (0.25, 1.0, 1.75):
        gate = [line for line in (fence[: len(fence) // 2 - 3], fence[len(fence) // 2 + 3:])]
        for part in gate:
            K.tube(m, np.c_[part, m.at(*part.T) + h], 0.03, "painted_metal", K.DARK, sides=4)
    K.board(m, -256.5, -32.2, m.at(-256.5, -32.2), 0, 2.0, 0.9, K.DARK, ["原子爐"], legs=0.7)


def life_science_one(m: K.Campus, shape: Polygon) -> None:
    """生命科學一館, 1986: a white, curved slab."""
    base = _floor(m, shape) + 0.3
    _, top = K.block(m, shape, 7, 3.5, base=base, simplify=0.1, **dict(GRID, bay=3.2, pier=0.9, sill=1.1, head=0.6, corner=0.3))
    K.entrance(m, shape, -398, -70, base, 3.5, 6.0, 3.0, 3.0)
    K.roof_boxes(m, top, [(-392, -83, 8, 8, 3.4, 0)])


def green_energy(m: K.Campus, shape: Polygon) -> None:
    """李存敏館, 2016, 26.5 m: a white perforated skin over an open ground floor, with an orange box for a door."""
    base = _floor(m, shape) + 0.3
    main = shape.intersection(box(-340, 6, -290, 45))
    point = shape.intersection(box(-340, -15, -290, 6))
    skin = (0.60, 0.60, 0.59)
    floor = base + 4.6
    inner = main.buffer(-3.2, join_style="mitre")
    K.block(m, inner, 1, 4.6, base=base, wall=K.WHITE, bay=3.0, pier=0.4, sill=0.5, head=0.5, parapet=0.0)
    for x, y in K.along(np.array(main.buffer(-0.8, join_style="mitre").exterior.coords)[:, :2], 6.0):
        K.slab(m, K.rect(x, y, 0.8, 0.8), m.at(x, y) - 1.0, floor, "plaster", K.WHITE)
    K.lid(m, main, floor - 0.02, "plaster", K.WHITE, up=False)
    _, top = K.block(m, main, 5, 4.2, base=floor, foot=floor - 0.3, wall=skin, surface="roof_metal", bay=9.6, pier=6.4, sill=1.3, head=1.2, depth=0.9, parapet=1.2)
    for z in np.arange(floor + 4.2, top, 4.2):  # shadow lines between the bands of the skin
        K.slab(m, main.buffer(0.12, join_style="mitre"), z - 0.1, z + 0.1, "painted_metal", (0.25, 0.25, 0.25), solid=False)
    K.block(m, point, 1, 4.2, base=base, wall=K.WHITE, bay=4.0, pier=0.8, parapet=0.5)
    x, y = -309.0, 0.5
    z = m.at(x, y)
    orange, heading = (0.56, 0.21, 0.02), 148.0
    a, b = np.array([x, y]) - K.rightward(heading) * 4.2, np.array([x, y]) + K.rightward(heading) * 4.2
    K.plate(m, a, b, box(0, z - 0.8, 8.4, z + 5.4).difference(box(0.7, z + 0.1, 7.7, z + 4.6)), 2.6, -4.0, "plaster", orange)
    K.plate(m, a, b, box(0.7, z + 0.1, 7.7, z + 4.6), -0.6, -0.8, "glass", (0.03, 0.036, 0.04))
    K.plate(m, a, b, box(0.6, z - 0.8, 7.8, z + 0.12), 2.6, -4.0, "concrete", K.CONCRETE)
    K.board(m, -300, -4, m.at(-300, -4), 148, 1.5, 0.7, K.DARK, ["李存敏館"], legs=0.6)


def system_science(m: K.Campus, shape: Polygon) -> None:
    """工科館, 1985: four long white storeys with three tall bays of dark glass in the middle."""
    base = _floor(m, shape) + 0.4
    K.block(m, shape, 4, 3.8, base=base, **dict(GRID, bay=2.5, pier=1.1, sill=1.2, head=0.9, depth=0.5))
    a, b = K.front(shape, 180, 1.0)
    wide = float(np.hypot(*(b - a)))
    c = wide / 2
    frame = box(c - 17, base - 1.4, c + 17, base + 15.6)
    for s in (-1, 0, 1):
        frame = frame.difference(box(c + 11 * s - 4.7, base, c + 11 * s + 4.7, base + 10.2)).difference(box(c + 11 * s - 4.7, base + 11.4, c + 11 * s + 4.7, base + 14.0))
        for low, high in ((base, base + 10.2), (base + 11.4, base + 14.0)):
            K.plate(m, a, b, box(c + 11 * s - 4.7, low, c + 11 * s + 4.7, high), 0.25, 0.0, "glass", (0.018, 0.02, 0.022))
            for x in np.linspace(-4.7, 4.7, 7):
                K.plate(m, a, b, box(c + 11 * s + x - 0.05, low, c + 11 * s + x + 0.05, high), 0.35, 0.25, "painted_metal", K.DARK, solid=False)
    K.plate(m, a, b, frame, 1.6, 0.0, "plaster", K.WHITE)
    K.entrance(m, shape, *((a + b) / 2 + (0, -5)), base, 3.8, 6.0, 3.0, 3.0, posts_=False)
    K.board(m, *((a + b) / 2 + (9, -9)), m.at(*((a + b) / 2 + (9, -9))), 180, 1.4, 0.8, K.DARK, ["工科館"], legs=0.6)


def humanities(m: K.Campus, shape: Polygon) -> None:
    """人文社會學院, 1990: grey and pink wings that climb the hill around a court, and a bell tower 80 m high (from the map) that opens at the top."""
    wall = (0.41, 0.375, 0.35)
    look = dict(wall=wall, bay=3.6, pier=1.3, sill=1.1, head=0.8, depth=0.5)
    ring = Polygon(shape.exterior.coords, [h.coords for h in shape.interiors])
    yard = Polygon(shape.interiors[0]) if shape.interiors else Point(-531, -67).buffer(18)
    corners = K.corners(Polygon(yard.exterior), 1.0)
    centre = np.array(yard.centroid.coords[0])
    level = _floor(m, shape)
    pieces, left = [], ring
    for heading in (315, 135, 225, 45):  # northwest, southeast, southwest, northeast wing
        a, b = K.front(Polygon(yard.exterior), heading, 1.0)
        out = K.outward(heading)
        wing = left.intersection(_half(ring.envelope.buffer(50), b, a) if ((a - centre) @ out) > 0 else ring)
        for part in getattr(wing, "geoms", [wing]):
            if part.geom_type == "Polygon" and part.area > 60:
                pieces.append(part)
        left = left.difference(wing.buffer(0.02))
    for part in getattr(left, "geoms", [left]):
        if part.geom_type == "Polygon" and part.area > 60:
            pieces.append(part)
    for part in pieces:
        own = float(np.median(m.at(*np.asarray(part.exterior.segmentize(4.0).coords)[:, :2].T)))
        steps = round((own - level) / 3.6)
        K.block(m, part, 6 if steps <= 0 else 5, 3.6, base=level + steps * 3.6, simplify=0.8, **look)
    x, y = -547.0, -82.5
    foot, high = m.at(x, y), 80.0
    side = 13.5
    shaft = Polygon(K.rect(x, y, side, side, 45))
    pink = (0.47, 0.40, 0.365)
    K.slab(m, shaft, foot - 3.0, foot + high - 15, "plaster", pink)
    for a, b in zip(K.corners(shaft), np.roll(K.corners(shaft), -1, 0)):
        for z in np.arange(26, high - 17, 7.0):
            K.plate(m, a, b, box(side / 2 - 0.9, foot + z, side / 2 + 0.9, foot + z + 3.2), 0.05, 0.0, "glass", (0.03, 0.034, 0.038))
        for s in (1.0, side - 1.0):  # corner piers around the open bell stage
            K.plate(m, a, b, box(s - 1.0, foot + high - 15, s + 1.0, foot + high - 7), 0.0, -2.0, "plaster", pink)
    K.slab(m, Polygon(K.rect(x, y, 5, 5, 45)), foot + high - 15, foot + high - 7, "plaster", ASH)
    K.slab(m, shaft.buffer(0.6, join_style="mitre"), foot + high - 7.2, foot + high - 5.6, "plaster", pink)
    # A closed cup with eight sides, higher at its four corners.
    z0, z1 = foot + high - 5.6, foot + high
    low, rim, tone = K.circle(x, y, 6.4, 8), K.circle(x, y, 9.4, 8), (0.36, 0.345, 0.33)
    edge = np.c_[rim, [z1 - 1.9 * (i % 2) for i in range(8)]]
    for i in range(8):
        a, b = edge[i - 1], edge[i]
        m.add([(*low[i - 1], z0), (*low[i], z0), b, a], [[0, 1, 2], [0, 2, 3]], "plaster", tone)
        m.add([a, b, (x, y, z0 + 0.8)], [[0, 1, 2]], "plaster", tone)
    gate = np.array([-486.0, -98.0])  # brick posts and a wall with the name, by the road below
    z = m.at(*gate)
    K.slab(m, K.rect(*gate, 1.1, 1.1, 312), z - 0.6, z + 3.4, "brick", K.BRICK)
    K.slab(m, K.rect(*(gate + K.rightward(132) * -2.6), 1.1, 1.1, 312), z - 0.6, z + 3.4, "brick", K.BRICK)
    wall_ = np.array([gate + K.rightward(132) * 0.6, gate + K.rightward(132) * 6.4])
    K.wall_along(m, wall_, z - 0.8, z + 1.9, 0.4, "concrete", K.PALE)
    K.write(m, "人文社會學院", (*(wall_.mean(0) + K.outward(132) * 0.21), z + 0.8), 132, 0.66, depth=0.04, colour=K.DARK, font="kai")


def life_science_two(m: K.Campus, shape: Polygon) -> None:
    """生命科學二館, 1995: a ring of eight storeys on the slope, white with bands of orange and pink."""
    level = _floor(m, shape)
    look = dict(WARD, wall=K.WHITE, bay=4.2, pier=1.4, band=(0.50, 0.36, 0.29))
    _, top = K.block(m, shape, 6, 3.6, base=level, simplify=0.8, **look)
    K.roof_boxes(m, top, [(-466, -128, 8, 8, 5.5, 45)])
    K.entrance(m, shape, -474, -120, level, 3.6, 7.0, 5.0, 3.2)


def tsmc_hall(m: K.Campus, shape: Polygon) -> None:
    """台積館, 2008, by 姚仁喜: red brick, 40 m high, with two gates that reach over eight storeys at the corner of the lawn."""
    brick, base = (0.25, 0.082, 0.055), _floor(m, shape)
    west = Polygon([(-679, -374), (-687, -385), (-653, -408), (-645, -397)])
    main = Polygon([(-642, -391), (-645, -397), (-653, -408), (-670, -434), (-644, -451), (-637, -440), (-617, -408)])
    look = dict(wall=brick, surface="brick", bay=4.2, pier=1.1, sill=1.2, head=0.9, depth=0.6)
    K.block(m, west, 8, 4.4, base=base, roof=(0.40, 0.13, 0.09), **look)
    K.block(m, main, 9, 4.35, base=base, roof=SHEET, **look)
    strip = Polygon([(-617, -408), (-644, -451), (-629, -461), (-600, -419)])
    # Four storeys of small square windows run around the top of the gates.
    lid = base + 39.2
    K.block(m, strip, 2, 4.0, base=lid - 8.0, foot=lid - 8.6, roof=SHEET, **{**look, "bay": 3.0, "pier": 1.7, "sill": 1.4, "head": 1.0})
    K.lid(m, strip, lid - 8.6, "brick", brick, up=False)
    for x, y, w, d in ((-608, -419, 12, 10), (-621.5, -438, 5, 14), (-635.5, -455, 10, 14)):
        pier = Polygon(K.rect(x, y, w, d, -33)).intersection(strip)
        K.block(m, pier, 1, lid - 8.6 - base, base=base, wall=brick, surface="brick", blank=(0, 45, 90, 135, 180, 225, 270, 315), parapet=0.0, simplify=0.1)
    a, b = np.array([-600.0, -419]), np.array([-642.0, -391])  # the other gate, towards the lawn
    wide = float(np.hypot(*(b - a)))
    frame = box(20.5, base - 1.5, wide, base + 39.6).difference(box(25.5, base - 1.5, wide - 5, base + 30.6))
    for s in np.arange(23, wide - 2, 3.0):
        for z in (33.4, 36.6):
            frame = frame.difference(box(s - 0.6, base + z, s + 0.6, base + z + 1.5))
    K.plate(m, a, b, frame, 3.4, 0.0, "brick", brick)
    _curtain(m, a, b, 25.5, wide - 5, base, base + 30.6, (0.03, 0.035, 0.04))
    c, d = np.array([-637.0, -440.0]), np.array([-617.0, -408.0])
    _curtain(m, c, d, 2.0, 36.0, base, base + 30.0, (0.03, 0.035, 0.04))
    K.entrance(m, main, *((c + d) / 2 + K.outward(K.compass(c, d)) * 3), base, 4.35, 8.0, 3.0, 3.4, brick, "brick", posts_=False)
    K.lid(m, Polygon([(-662, -404), (-650, -426), (-634, -416), (-647, -396)]), base + 39.6, "glass", K.SOLAR)
    K.slab(m, K.rect(-622, -404, 14, 0.5, 327), m.at(-622, -404) - 0.6, m.at(-622, -404) + 1.3, "brick", brick)
    K.write(m, "台積館", (*(np.array([-622, -404]) + K.outward(-33) * 0.26), m.at(-622, -404) + 0.35), -33, 0.7, depth=0.05, colour=K.WHITE, font="kai")


def innovation(m: K.Campus, shape: Polygon) -> None:
    """創新育成大樓, 2016, 40 m: a dark base of glass and louvres below a box of pink stone with ribbons of blue glass."""
    base = _floor(m, shape)
    dark = (0.045, 0.047, 0.05)
    K.block(m, shape, 3, 4.4, base=base, wall=dark, surface="painted_metal", bay=2.8, pier=0.18, sill=0.3, head=0.4, depth=0.5, corner=0.3, parapet=0.6, roof=(0.06, 0.06, 0.062))
    K.slab(m, shape.simplify(1.0).buffer(1.8, join_style="mitre"), base + 13.0, base + 13.7, "painted_metal", (0.20, 0.20, 0.21))
    upper = Polygon([(-588, -477.5), (-538, -511), (-526.5, -494), (-577, -460.5)])
    stone = (0.46, 0.34, 0.29)
    K.block(m, upper, 6, 4.2, base=base + 14.6, foot=base + 13.6, wall=stone, glass=K.glazing((0.05, 0.10, 0.17)), bay=60.0, pier=0.5, sill=1.4, head=0.8, depth=0.7, corner=1.6, parapet=1.2, blank=(300, 124))
    a, b = K.front(shape, 34, 1.0)
    for s in np.arange(2.0, np.hypot(*(b - a)) - 1, 1.15):  # upright louvres, a few of them purple and green
        tint = [(0.44, 0.45, 0.45), (0.44, 0.45, 0.45), (0.20, 0.08, 0.24), (0.44, 0.45, 0.45), (0.20, 0.32, 0.08)][int(s * 7) % 5]
        K.plate(m, a, b, box(s, base + 5.0, s + 0.35, base + 12.6), 1.1, 0.5, "painted_metal", tint, solid=False)
    K.entrance(m, shape, *((a + b) / 2 + K.outward(K.compass(a, b)) * 3), base, 4.4, 8.0, 2.4, 3.4, dark, "painted_metal", posts_=False)


def tsinghua_lab(m: K.Campus, shape: Polygon) -> None:
    """清華實驗室, 2018: eight storeys of beige stone, a corner of glass and a thin roof that reaches to its neighbour."""
    base = _floor(m, shape)
    _, top = K.block(m, shape, 8, 4.2, base=base, simplify=0.8, wall=(0.43, 0.36, 0.30), bay=3.4, pier=1.0, sill=1.1, head=0.9, depth=0.5, roof=(0.36, 0.33, 0.29))
    corner = Polygon(K.rect(-506, -513, 15, 15, 34))
    K.block(m, corner, 8, 4.4, base=base, wall=(0.36, 0.38, 0.40), surface="painted_metal", glass=K.glazing((0.12, 0.16, 0.19)), bay=2.8, pier=0.14, sill=0.3, head=0.2, depth=0.25, corner=0.2, parapet=0.2)
    K.slab(m, Polygon(K.rect(-506, -513, 18, 18, 34)), base + 35.4, base + 35.9, "painted_metal", (0.40, 0.40, 0.39))
    a, b = K.front(shape, 34, 1.0)
    mid = (a + b) / 2
    K.slab(m, Polygon(K.rect(*(mid + K.outward(34) * 4), float(np.hypot(*(b - a))) + 6, 9, 214)), base + 8.6, base + 9.1, "plaster", K.PALE)
    for s in (-0.35, 0.0, 0.35):
        x, y = mid + (b - a) * s + K.outward(34) * 7.0
        m.lathe((x, y, m.at(x, y) - 0.5), [(0.3, 0), (0.3, base + 8.6 - m.at(x, y) + 0.5)], "plaster", K.PALE, segments=14)
    K.entrance(m, shape, *(mid + K.outward(34) * 3), base, 4.2, 8.0, 2.4, 3.4, K.PALE, posts_=False)


def education_college(m: K.Campus, shape: Polygon) -> None:
    """竹師教育學院大樓, 2025: eight storeys around a court, and 弘道之門, a gate of red steel across the cut corner."""
    base = _floor(m, shape)
    _, top = K.block(m, shape, 8, 4.0, base=base, simplify=0.8, wall=(0.53, 0.53, 0.52), bay=4.2, pier=0.5, sill=1.35, head=0.9, depth=1.3, band_out=0.25)
    brick = Polygon([(-301.2, -555), (-301.2, -521.3), (-343.5, -521.3), (-343.5, -527)]).envelope.intersection(shape)
    for part in getattr(brick, "geoms", [brick]):
        if part.area > 100:
            K.block(m, part.buffer(0.35, join_style="mitre"), 6, 4.0, base=base, simplify=0.8, wall=K.BRICK, surface="brick", bay=4.2, pier=1.4, sill=1.2, head=0.9, depth=0.8, parapet=0.4)
    a, b = np.array([-349.0, -524.0]), np.array([-388.0, -577.0])
    red, wide = (0.24, 0.035, 0.040), float(np.hypot(*(np.array(a) - b)))
    a, b = (a, b) if (K.outward(306) @ K.outward(K.compass(a, b))) > 0 else (b, a)
    high = base + 33.0
    for s in (0.0, wide - 7.0):
        K.plate(m, a, b, box(s, base - 4.0, s + 7.0, high), 3.0, -3.0, "painted_metal", red)
        for z in np.arange(3.0, 30, 3.4):
            K.plate(m, a, b, box(s + 0.5, base + z, s + 6.5, base + z + 0.35), 3.2, 3.0, "painted_metal", (0.33, 0.06, 0.06), solid=False)
    for z in (high - 6.5, high - 0.8):  # the lattice beam between them
        K.plate(m, a, b, box(7.0, z, wide - 7.0, z + 0.8), 3.0, -3.0, "painted_metal", red)
    count = 9
    for k in range(count):
        s0, s1 = 7 + (wide - 14) * k / count, 7 + (wide - 14) * (k + 1) / count
        bar = LineString([(s0, high - 6), (s1, high - 0.6)] if k % 2 else [(s0, high - 0.6), (s1, high - 6)]).buffer(0.28, cap_style="flat")
        for d in (2.7, -2.7):
            K.plate(m, a, b, bar, d + 0.25, d - 0.25, "painted_metal", red)
    lobby = Polygon(K.rect(*((a + b) / 2 + K.outward(306) * 1.0), 26, 9, 126))
    K.block(m, lobby, 2, 4.6, base=base, wall=K.BRICK, surface="brick", bay=4.4, pier=1.2, sill=0.6, head=0.6, parapet=0.6)
    K.entrance(m, lobby, *((a + b) / 2 + K.outward(306) * 12), base, 4.6, 7.0, 3.0, 3.4, K.BRICK, "brick")


def art_museum(m: K.Campus, shape: Polygon) -> None:
    """宏亮美術館: pale metal boxes that seem to float over a ground floor of glass."""
    base = _floor(m, shape) + 0.5
    pale = (0.55, 0.56, 0.56)
    ground = shape.buffer(-2.2, join_style="mitre")
    ground = max(getattr(ground, "geoms", [ground]), key=lambda p: p.area)
    K.block(m, ground, 1, 4.6, base=base, wall=K.DARK, surface="painted_metal", bay=2.8, pier=0.1, sill=0.1, head=0.1, depth=0.1, corner=0.1, parapet=0.0)
    a, b = np.array([-497.0, -453.0]), np.array([-477.0, -466.5])
    u = np.array([np.cos(np.radians(56.5)), np.sin(np.radians(56.5))])
    for start, length, out, high in ((0.0, 24.0, 0.0, 8.2), (24.6, 19.0, 1.6, 9.4), (44.2, 21.5, -0.6, 7.6)):
        p, q = a + u * start, b + u * start
        across = (q - p) / np.hypot(*(q - p))
        part = Polygon([p - across * out, q + across * out, q + across * out + u * length, p - across * out + u * length])
        K.slab(m, part, base + 4.4, base + 4.4 + high, "roof_metal", pale)
        K.slab(m, part.buffer(-0.4, join_style="mitre"), base + 4.4 + high, base + 4.6 + high, "concrete", SHEET)
    K.entrance(m, ground, -476, -418, base, 4.6, 6.0, 3.0, 3.4, (0.30, 0.10, 0.05), "painted_metal")
    K.board(m, -470, -409, m.at(-470, -409), 326, 2.2, 0.6, K.DARK, ["宏亮美術館"], legs=0.3)


def _swoop(m: K.Campus, shape: Polygon, low: float, height, colour, surface: str = "concrete") -> None:
    """A solid with upright walls whose top follows height(x, y)."""
    shape = K.orient(shape.segmentize(2.5))
    ring = np.asarray(shape.exterior.coords)[:, :2]
    z = height(*ring.T)
    k, i = len(ring), np.arange(len(ring) - 1)
    m.add(np.concatenate([np.c_[ring, np.full(k, low)], np.c_[ring, z]]), np.concatenate([np.c_[i, i + 1, i + k + 1], np.c_[i, i + k + 1, i + k]]), surface, colour)
    from shapely import box as boxes, intersection
    x0, y0, x1, y1 = shape.bounds
    xs, ys = np.meshgrid(np.arange(x0, x1, 2.0), np.arange(y0, y1, 2.0))
    for cell in intersection(boxes(xs.ravel(), ys.ravel(), xs.ravel() + 2.0, ys.ravel() + 2.0), shape):
        for part in getattr(cell, "geoms", [cell]):
            if part.geom_type == "Polygon" and part.area > 1e-3:
                flat = K._cut(K.orient(part).wkb)
                m.add(np.c_[flat, height(*flat.T)], np.arange(len(flat)).reshape(-1, 3), surface, tuple(c * 1.15 for c in colour))


def relics(m: K.Campus, shape: Polygon) -> None:
    """文物館 (捷英館), 2024, by 田中央: grey concrete that bends and rises like cloth."""
    base = _floor(m, shape)
    x0, y0 = shape.centroid.coords[0]
    waves = lambda x, y: base + 10.5 + 3.6 * np.sin((x - x0) * 0.16 + 0.7) + 2.6 * np.cos((y - y0) * 0.21 - 0.4) + 0.04 * (x - x0) * (y - y0) / 4
    foot = float(m.at(*np.asarray(shape.exterior.coords)[:, :2].T).min()) - 1.0
    lower = shape.buffer(-1.6)
    lower = max(getattr(lower, "geoms", [lower]), key=lambda p: p.area)
    K.block(m, lower, 1, 4.4, base=base, wall=(0.12, 0.12, 0.12), surface="concrete", bay=2.8, pier=0.2, sill=0.3, head=0.3, corner=0.3, parapet=0.0, simplify=0.8)
    K.slab(m, shape.buffer(0.6, quad_segs=3), base + 4.2, base + 4.9, "concrete", RAW)
    _swoop(m, shape.buffer(0.9, quad_segs=3).buffer(-0.9, quad_segs=3), base + 4.9, waves, RAW)
    _swoop(m, Polygon(K.circle(-376, -503, 6.5, 18)), base + 4.9, lambda x, y: waves(x, y) + 4.0 + 0.2 * (x + 376), RAW)
    _swoop(m, Polygon(K.circle(-385, -482, 6.0, 16)), foot, lambda x, y: waves(x, y) + 2.6, RAW)
    K.entrance(m, lower, -362, -486, base, 4.4, 5.0, 3.0, 3.2, RAW, "concrete", posts_=False)


def literature(m: K.Campus) -> None:
    """王默人周安儀文學館, 2024, still missing on the map: dark concrete with wide roofs stacked like leaves. Outline and height are read from photographs."""
    centre = np.array([-444.0, 34.0])
    base = float(np.median(m.at(*K.circle(*centre, 14, 16).T))) + 0.3
    six = lambda r, turn=12, k=1.0: Polygon(K.circle(*centre, r, 6, turn))
    look = dict(wall=(0.15, 0.15, 0.148), surface="concrete", bay=2.8, pier=0.45, sill=0.25, head=0.4, depth=1.0, corner=0.8, parapet=0.0)
    K.block(m, six(12.5), 1, 4.4, base=base, **look)
    K.slab(m, six(15.6), base + 4.4, base + 5.0, "concrete", RAW)
    K.block(m, six(12.0), 1, 4.0, base=base + 5.0, foot=base + 5.0, **look)
    K.slab(m, six(13.8), base + 9.0, base + 9.3, "concrete", RAW)
    K.block(m, six(8.6), 1, 3.6, base=base + 9.3, foot=base + 9.3, **look)
    for r, z, rise in ((15.4, base + 8.8, 1.5), (11.2, base + 12.9, 1.2)):  # roofs with lifted corners
        ring, inner = K.circle(*centre, r, 12, 12), K.circle(*centre, r * 0.55, 12, 12)
        lift = np.where(np.arange(12) % 2 == 0, rise, 0.0)
        for i in range(12):
            j = (i + 1) % 12
            m.quad((*ring[i], z + lift[i]), (*ring[j], z + lift[j]), (*inner[j], z + 1.0), (*inner[i], z + 1.0), "roof_metal", (0.12, 0.12, 0.122))
            m.quad((*inner[i], z + 0.72), (*inner[j], z + 0.72), (*ring[j], z + lift[j] - 0.28), (*ring[i], z + lift[i] - 0.28), "concrete", RAW)
            m.quad((*ring[i], z + lift[i] - 0.28), (*ring[j], z + lift[j] - 0.28), (*ring[j], z + lift[j]), (*ring[i], z + lift[i]), "concrete", RAW)
    top = K.circle(*centre, 6.4, 6, 12)
    for i in range(6):
        p, q = top[i], top[(i + 1) % 6]
        m.add([(*p, base + 13.8), (*q, base + 13.8), (*centre, base + 18.4)], [[0, 1, 2]], "roof_metal", (0.12, 0.12, 0.122))
    for i, (x, y) in enumerate(K.circle(*centre, 13.4, 12, 27)):  # leaning fins under the first roof
        inward = (centre - (x, y)) / 13.4
        m.beam((x, y, base + 5.0), (*(np.array([x, y]) + inward * 1.6), base + 9.0), 0.25, 1.5, "concrete", RAW)
    K.entrance(m, six(12.5), -428, 34, base, 4.4, 5.0, 3.4, 3.4, RAW, "concrete", posts_=False)


def courtyard_house(m: K.Campus, shape: Polygon) -> None:
    """三合院: an old farmhouse of three wings around a yard, brick below and red tiles above."""
    west, south, east, north = shape.bounds
    base = float(m.at(*np.asarray(shape.exterior.coords)[:, :2].T).max()) + 0.15
    K.slab(m, shape, base - 1.6, base, "stone_blocks", (0.24, 0.22, 0.19))
    middle = (west + east) / 2
    gabled(m, middle, north - 2.8, east - west - 0.6, 5.2, 0, base, 3.1, 4.7)
    for x in (west + 2.6, east - 2.6):
        gabled(m, x, (south + north) / 2 - 2.6, north - south - 6.2, 4.4, 90, base, 2.7, 4.1)


def gabled(m: K.Campus, x: float, y: float, w: float, d: float, heading: float, z: float, eaves: float, ridge: float, wall=(0.30, 0.10, 0.065), surface: str = "brick", tiles=(0.30, 0.10, 0.065), over: float = 0.6) -> None:
    """A small house with a saddle roof along its width."""
    body = K.rect(x, y, w, d, heading)
    m.prism(body, z - 0.4, z + eaves, surface, wall)
    a = np.radians(-heading)
    u, v = np.array([np.cos(a), np.sin(a)]), np.array([-np.sin(a), np.cos(a)])
    c = np.array([x, y])
    r = [c - u * (w / 2 + 0.25), c + u * (w / 2 + 0.25)]
    drop = (ridge - eaves) * (d / 2 + over) / (d / 2)
    for s in (-1, 1):
        e = [p + v * s * (d / 2 + over) for p in r]
        q = [(*e[0], z + ridge - drop), (*e[1], z + ridge - drop), (*r[1], z + ridge), (*r[0], z + ridge)]
        m.quad(*(q if s < 0 else q[::-1]), "roof_tiles", tiles)
        under = [(px, py, pz - 0.16) for px, py, pz in q]
        m.quad(*(under[::-1] if s < 0 else under), "wood", K.TIMBER_DARK)
        for t in (-0.3, 0.3):
            K.door(m, *(c + u * w * t + v * s * d / 2), heading + (180 if s < 0 else 0), 1.0, z + 0.1, 1.9, K.TIMBER_DARK, 2)
    for t, p in ((-1, body[3:4]), (1, body[1:2])):
        end = c + u * t * w / 2
        tri = [(*(end - v * d / 2), z + eaves), (*(end + v * d / 2), z + eaves), (*end, z + ridge)]
        m.add(tri, [[0, 1, 2]] if t > 0 else [[0, 2, 1]], surface, wall)
    m.beam((*r[0], z + ridge + 0.1), (*r[1], z + ridge + 0.1), 0.3, 0.35, "roof_tiles", tuple(k * 0.8 for k in tiles), solid=False)


def arts_college(m: K.Campus) -> None:
    """藝術學院 with 美齋, still a building site in 2026: an oval ring on columns behind a fence. Read from one photograph and the aerial of 2024."""
    centre = np.array([-650.0, -268.0])
    outer = rotate(translate(scale(Polygon(K.circle(0, 0, 1, 40)), 23, 36, origin=(0, 0)), *centre), 6)
    court = rotate(translate(scale(Polygon(K.circle(0, 0, 1, 32)), 11, 23, origin=(0, 0)), *centre), 6)
    ring = Polygon(outer.exterior.coords, [court.exterior.coords])
    base = float(np.median(m.at(*np.asarray(outer.exterior.coords)[:, :2].T))) + 0.3
    for x, y in K.along(np.asarray(outer.buffer(-3.0).exterior.coords)[:, :2], 8.0):
        m.lathe((x, y, m.at(x, y) - 1.0), [(0.55, 0), (0.55, base + 5.0 - m.at(x, y) + 1.0)], "concrete", K.PALE, segments=14)
    K.lid(m, ring, base + 4.9, "concrete", K.PALE, up=False)
    K.block(m, ring, 4, 3.9, base=base + 5.0, foot=base + 4.9, simplify=0.05, wall=(0.52, 0.52, 0.51), surface="concrete", bay=3.6, pier=0.4, sill=0.9, head=0.6, depth=0.8, corner=0.25, band_out=0.3)
    line = K.along(np.asarray(outer.buffer(9, quad_segs=4).simplify(3).exterior.coords)[:, :2], 2.0)
    z = m.at(*line.T)
    K.wall_along(m, line, z - 0.3, z + 2.3, 0.08, "roof_metal", (0.55, 0.56, 0.56))


LOOKS = {"原子爐": reactor, "生命科學一館": life_science_one, "生命科學二館": life_science_two, "綠色低碳能源大樓": green_energy, "工科館": system_science, "人文社會館": humanities, "台積館": tsmc_hall,
         "國立清華大學創新育成中心": innovation, "清華實驗室": tsinghua_lab, "竹師教育學院大樓": education_college, "宏亮美術館": art_museum, "捷英文物館": relics, "三合院": courtyard_house}
UNMAPPED = (literature, arts_college)
