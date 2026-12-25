"""Buildings with a shape of their own in the southern half: institutes on the hill and the new houses by the southern gate."""

from __future__ import annotations

import numpy as np
from shapely.affinity import rotate, scale, translate
from shapely.geometry import LineString, Point, Polygon, box

from . import kit as K
from .buildings import ASH, GRID, SHEET, TABLE, WARD, raise_block
from .north import _curtain, _floor, _half, _stepped

RAW = (0.232, 0.248, 0.236)  # concrete with a green tone, still new


def reactor(m: K.Campus, shape: Polygon) -> None:
    """原子爐, 1961: halls clad in pale blue ribs, a grey tank and a dark fence."""
    blue, base = (0.21, 0.40, 0.50), _floor(m, shape)
    halls = [(box(-262, -88, -234, -56), 19.0), (box(-259, -100, -233.5, -88), 9.0), (box(-270, -55, -231, -42), 9.5), (box(-272, -81, -262, -66), 7.0), (box(-285, -66, -270, -49), 6.5)]
    for hall, high in halls:
        K.slab(m, hall, base - 5.0, base + high, "painted_metal", blue)
        K.rooms(m, hall, base, max(1, int(high / 4.4)), 4.4)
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
    K.windows(m, b, a, [(6, 33, base + 3.5, base + 5.2)])
    K.entrance(m, box(-270, -55, -231, -42), -250, -38, base, 4.0, 5.0, 2.6, 3.0, blue, "painted_metal", sign="", stone=None)
    x, y = -278.0, -74.0
    m.lathe((x, y, m.at(x, y) - 1.0), [(3.2, 0), (3.2, 11.5), (3.0, 11.6), (0.0, 12.2)], "painted_metal", (0.10, 0.105, 0.11), segments=28)
    fence = K.along(np.array([(-290, -44), (-287, -34), (-226, -33), (-222, -44)]), 1.5)
    z = m.at(*fence.T)
    middle = int(np.hypot(*(fence - (-250, -33)).T).argmin())  # the gate before the stairs
    for part in (fence[: middle - 3], fence[middle + 4:]):
        K.posts(m, part, m.at(*part.T), 2.4, 0.08, 1.9, "painted_metal", K.DARK, sink=0.3)
        for h in (0.25, 1.0, 1.75):
            K.tube(m, np.c_[part, m.at(*part.T) + h], 0.03, "painted_metal", K.DARK, sides=4)
    K.board(m, -256.5, -32.2, m.at(-256.5, -32.2), 0, 2.0, 0.9, K.DARK, ["原子爐"], legs=0.7)


def life_science_one(m: K.Campus, shape: Polygon) -> None:
    """生命科學一館, 1986: a white, curved slab."""
    base = _floor(m, shape) + 0.3
    sh, _ = _stepped(m, shape, "生命科學一館", base, simplify=0.1, **dict(GRID, wall=(0.64, 0.635, 0.61), surface="tiles", bay=3.2, pier=0.9, sill=1.1, head=0.6, corner=0.3, units=0.04))
    K.entrance(m, shape, -398, -70, base, sh, 6.0, 3.0, min(3.0, sh - 0.2), sign="生命科學一館")


def green_energy(m: K.Campus, shape: Polygon) -> None:
    """李存敏館, 2016, 26.5 m: a white perforated skin over an open ground floor, with an orange box for a door."""
    base = _floor(m, shape) + 0.3
    main = shape.intersection(box(-340, 6, -290, 45))
    point = shape.intersection(box(-340, -15, -290, 6))
    skin = (0.60, 0.60, 0.59)
    floor = base + 4.2
    inner = main.buffer(-3.2, join_style="mitre").union(point.union(shape.intersection(box(-340, 5, -300, 12))))  # the wing behind the orange door leads into it
    K.block(m, inner, 1, 4.2, base=base, wall=K.WHITE, bay=3.0, pier=0.4, sill=0.5, head=0.5, parapet=0.0)
    for x, y in K.along(np.array(main.buffer(-0.8, join_style="mitre").exterior.coords)[:, :2], 6.0):
        K.slab(m, K.rect(x, y, 0.8, 0.8), m.at(x, y) - 1.0, floor, "plaster", K.WHITE)
    K.lid(m, main, floor - 0.02, "plaster", K.WHITE, up=False)
    _, top = K.block(m, main, 5, 4.2, base=floor, foot=floor - 0.3, wall=skin, surface="roof_metal", bay=9.6, pier=6.4, sill=1.3, head=1.2, depth=0.9, parapet=1.2)
    for z in np.arange(floor + 4.2, top, 4.2):  # shadow lines between the bands of the skin
        K.slab(m, main.buffer(0.12, join_style="mitre"), z - 0.1, z + 0.1, "painted_metal", (0.25, 0.25, 0.25), solid=False)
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
    sh, _ = _stepped(m, shape, "工科館", base, **dict(GRID, wall=(0.64, 0.635, 0.61), surface="tiles", bay=2.5, pier=1.1, sill=1.3, head=1.2, depth=0.5))
    a, b = K.front(shape, 180, 1.0)
    wide = float(np.hypot(*(b - a)))
    c, tall, attic = wide / 2, base + 3 * sh - 1.0, base + 3 * sh + 0.4
    frame = box(c - 17, base - 1.4, c + 17, base + 4 * sh + 0.5)
    for s in (-1, 0, 1):
        frame = frame.difference(box(c + 11 * s - 4.7, base, c + 11 * s + 4.7, tall)).difference(box(c + 11 * s - 4.7, attic, c + 11 * s + 4.7, attic + 3.0))
        for low, high in ((base, tall), (attic, attic + 3.0)):
            K.plate(m, a, b, box(c + 11 * s - 4.7, low, c + 11 * s + 4.7, high), 0.25, 0.0, "glass", (0.018, 0.02, 0.022))
            for x in np.linspace(-4.7, 4.7, 7):
                K.plate(m, a, b, box(c + 11 * s + x - 0.05, low, c + 11 * s + x + 0.05, high), 0.35, 0.25, "painted_metal", K.DARK, solid=False)
    K.plate(m, a, b, frame, 1.6, 0.0, "tiles", (0.64, 0.635, 0.61))
    K.entrance(m, shape, *((a + b) / 2 + (0, -5)), base, sh, 6.0, 3.0, 3.0, posts_=False, sign="工科館")


def humanities(m: K.Campus, shape: Polygon) -> None:
    """人文社會學院, 1990: grey and pink wings that climb the hill around a court, a low hall with hardly a window towards the road, and a bell tower that opens
    at the top. The map has the tower 20 m too far north and 80 m high: a leaning roof in its aerial picture. Seen from the road it is 66 m high."""
    wall, grey = (0.435, 0.385, 0.360), (0.36, 0.355, 0.335)
    look = dict(wall=wall, surface="tiles", bay=3.9, pier=1.0, sill=1.1, head=0.8, depth=0.5, split=2, mullion=0.25, units=0.08, stripes=((0.62, 0.98, grey),))
    ring = Polygon(shape.exterior.coords, [h.coords for h in shape.interiors])
    yard = Polygon(shape.interiors[0]) if shape.interiors else Point(-531, -67).buffer(18)
    corners = K.corners(Polygon(yard.exterior), 1.0)
    centre = np.array(yard.centroid.coords[0])
    level = _floor(m, shape)
    part = Polygon([(-480.0, -31.6), (-457.6, -56.2), (-488.6, -86.2), (-512.0, -60.4)])  # from the aerial picture, its gable stands 5 m farther back than on the map
    hall = shape.intersection(part)
    down = round((float(np.median(m.at(*np.asarray(hall.exterior.segmentize(4.0).coords)[:, :2].T))) - level) / 3.6)
    K.block(m, hall, 3 - down, 3.6, base=level + down * 3.6, simplify=0.8, wall=(0.50, 0.40, 0.375), surface="tiles", bay=7.8, pier=6.1, corner=3.0, sill=1.15, head=0.95, depth=0.5, split=2)
    pieces, left = [], ring.difference(_half(part.buffer(20, join_style="mitre"), (-486.0, -37.0), (-506.0, -55.0)))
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
    K.entrance(m, shape, -497, -23, level, 3.6, 8.0, 5.0, 3.3, wall, "tiles", sign="人文社會學院")  # where the drive from the north ends
    x, y = -547.0, -104.0
    foot, high = m.at(x, y), 66.0
    side = 9.0
    shaft = Polygon(K.rect(x, y, side, side, 45))
    pink = (0.47, 0.385, 0.360)
    K.slab(m, shaft, foot - 3.0, foot + high - 15, "tiles", pink)
    for a, b in zip(K.corners(shaft), np.roll(K.corners(shaft), -1, 0)):
        for z in np.arange(26, high - 17, 7.0):
            K.plate(m, a, b, box(side / 2 - 0.6, foot + z, side / 2 + 0.6, foot + z + 2.6), 0.05, 0.0, "glass", (0.03, 0.034, 0.038))
        for s in (1.0, side - 1.0):  # corner piers around the open bell stage
            K.plate(m, a, b, box(s - 1.0, foot + high - 15, s + 1.0, foot + high - 7), 0.0, -2.0, "tiles", pink)
    K.slab(m, Polygon(K.rect(x, y, 3.4, 3.4, 45)), foot + high - 15, foot + high - 7, "plaster", ASH)
    K.slab(m, shaft.buffer(0.6, join_style="mitre"), foot + high - 7.2, foot + high - 5.6, "concrete", (0.40, 0.385, 0.36))
    # A closed cup with eight sides, higher at its four corners.
    z0, z1 = foot + high - 5.6, foot + high
    low, rim, tone = K.circle(x, y, 4.3, 8), K.circle(x, y, 6.4, 8), (0.36, 0.345, 0.33)
    edge = np.c_[rim, [z1 - 1.9 * (i % 2) for i in range(8)]]
    for i in range(8):
        a, b = edge[i - 1], edge[i]
        m.add([(*low[i - 1], z0), (*low[i], z0), b, a], [[0, 1, 2], [0, 2, 3]], "concrete", tone)
        m.add([a, b, (x, y, z0 + 0.8)], [[0, 1, 2]], "concrete", tone)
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
    look = dict(WARD, wall=(0.62, 0.61, 0.585), surface="tiles", bay=4.2, pier=1.4, band=(0.43, 0.30, 0.255), split=2, units=0.05)
    sh, _ = _stepped(m, shape, "生命科學二館", level, simplify=0.8, **look)
    K.entrance(m, shape, -474, -120, level, sh, 7.0, 5.0, 3.2, (0.62, 0.61, 0.585), "tiles", sign="生命科學二館")


def tsmc_hall(m: K.Campus, shape: Polygon) -> None:
    """台積館, 2008, by 姚仁喜: brown brick, a square of 50 m and 37 m high. Its corner towards the lawn is a gate of 31 m that is open to two sides, beside it columns of concrete balconies."""
    brick, line, base, sh = (0.31, 0.125, 0.086), (0.44, 0.40, 0.36), _floor(m, shape), 4.12
    top, soffit = base + 9 * sh, base + 7.5 * sh
    corner, along, back = np.array([-600.5, -419.1]), np.array([-0.829, 0.560]), np.array([-0.560, -0.829])
    at = lambda s, t: corner + along * s + back * t  # metres along the lawn from the corner of the gate, and away from the lawn
    stripes = ((0.50, 0.57, line), (sh - 0.42, sh - 0.35, line))
    look = dict(wall=brick, surface="brick", bay=4.6, pier=1.0, sill=0.75, head=0.45, depth=0.6, pipes=False, stripes=stripes)
    slits = dict(look, bay=2.25, pier=1.05, sill=0.7, head=0.5, corner=1.3)
    shut = tuple(range(0, 360, 45))
    west = Polygon([(-679, -374), (-687, -385), (-653, -408), (-645, -397)])
    body = Polygon([at(21, 0), at(49.8, 0), at(49.8, 50.8), at(0, 50.8), at(0, 31), at(21, 31)])
    gate = Polygon([at(0, 0), at(21, 0), at(21, 31), at(0, 31)])
    K.block(m, west, 8, sh, base=base, roof=K.ROOF, rail=False, ground="open", **look)
    balconies = {"lawn": (at(21, 0), at(49.8, 0), 13.6, 4.0), "road": (at(0, 50.8), at(0, 31), 10.6, 4.9)}
    sides = ((at(35, 0), dict(axes=[(2.0, 5.4), (5.8, 9.2), (13.6, 17.4), (18.6, 22.4)])), (at(0, 40), dict(axes=[(5.7, 9.3), (10.8, 15.3)])),
             (at(21, 14), dict(axes=[(0.9, 4.4), (5.3, 8.8), (9.7, 13.2), (14.1, 17.6)])), (at(10, 31), dict(axes=[(1.2, 4.6), (5.8, 9.2), (10.4, 13.8), (15.0, 18.4)])))
    K.block(m, body, 7, sh, base=base, over=body, sides=sides, **look)
    K.block(m, body, 1, sh, base=base + 7 * sh, foot=base + 7 * sh, over=body, sides=sides[:2], blank=(at(21, 14), at(10, 31)), **look)  # the ceiling of the gate cuts through this storey
    K.block(m, body, 1, sh, base=base + 8 * sh, foot=base + 8 * sh, roof=SHEET, rail=False, blank=(at(21, 14), at(10, 31)), **slits)
    # What bridges the gate has a row of slits as well, and a smooth ceiling.
    K.block(m, gate, 1, 1.5 * sh, base=soffit, foot=soffit, roof=SHEET, rail=False, inside=False, note=False, blank=(at(21, 14), at(10, 31)), **{**slits, "sill": sh / 2 + 0.7, "stripes": ((sh / 2 - 0.42, sh / 2 - 0.35, line), *((a + sh / 2, b + sh / 2, c) for a, b, c in stripes))})
    K.lid(m, gate, soffit, "concrete", K.CONCRETE, up=False)
    pier = Polygon([at(0, 0), at(5.2, 0), at(5.2, 11), at(0, 11)])
    leg = dict(wall=brick, surface="brick", parapet=0.0, inside=False, note=False, pipes=False)
    K.block(m, pier, 2, sh, base=base, blank=(at(5.2, 5), at(3, 11), at(3, 0)), sides=((at(0, 5), dict(axes=[(1.3, 4.8), (8.9, 10.0)])),), stripes=stripes, **{**leg, "sill": 0.5, "head": 0.4, "depth": 0.5})
    K.block(m, pier, 5, sh, base=base + 2 * sh, foot=base + 2 * sh, blank=shut, stripes=stripes, **leg)
    K.block(m, pier, 1, sh / 2, base=base + 7 * sh, foot=base + 7 * sh, blank=shut, stripes=stripes[:1], **leg)
    K.carpet(m, gate.difference(pier), 0.05, "brick", brick)
    for a, b, s, wide in balconies.values():
        for k in range(1, 8):
            z = base + k * sh
            K.plate(m, a, b, box(s - 0.2, z - 0.65, s + wide, z + 1.05), 1.25, 1.1, "concrete", K.CONCRETE)
            for x in (s - 0.2, s + wide - 0.15):
                K.plate(m, a, b, box(x, z - 0.65, x + 0.15, z + 1.05), 1.1, 0.0, "concrete", K.CONCRETE)
            K.plate(m, a, b, box(s - 0.05, z - 0.25, s + wide - 0.15, z), 1.1, 0.0, "concrete", K.CONCRETE)
    # The entrance stands beside the gate under a roof of its own, with glass over two storeys.
    a, b = at(21, 0), at(49.8, 0)
    K.plate(m, a, b, box(0.0, base - 1.5, 12.0, base + 12.2).difference(box(1.1, base - 2, 10.9, base + 8.6)), 3.4, 0.0, "brick", brick)
    for z in (0.50, 3.70, 4.62, 7.82, 8.74, 11.94):
        for s0, s1 in ((0.0, 1.1), (10.9, 12.0)) if z < 8.6 else ((0.0, 12.0),):
            K.plate(m, a, b, box(s0, base + z, s1, base + z + 0.07), 3.415, 3.4, "brick", line, solid=False)
    K.rail(m, [at(21.2, -3.2), at(32.8, -3.2)], base + 12.2, 1.0, 1.9)
    _curtain(m, a, b, 1.1, 10.9, base, base + 8.6, (0.03, 0.035, 0.04))
    K.entrance(m, body, *at(27, -3), base, sh, 5.0, 2.6, 3.0, (0.10, 0.10, 0.105), "painted_metal", posts_=False, sign="", fascia=0.3)
    # A black board with the names hangs on the wall at the back of the gate.
    heading = K.compass(at(0, 31), at(21, 31))
    spot, right = at(8.4, 31), K.rightward(heading)
    K.slab(m, K.rect(*(spot + K.outward(heading) * 0.2), 13.0, 0.36, heading + 180), base + 4.3, base + 7.5, "painted_metal", (0.03, 0.03, 0.033))
    K.write(m, "台積館", (*(spot + K.outward(heading) * 0.4 - right * 3.9), base + 5.35), heading, 1.25, depth=0.05, colour=(0.7, 0.7, 0.68), font="kai")
    K.write(m, "科技管理學院", (*(spot + K.outward(heading) * 0.4 + right * 3.4), base + 5.5), heading, 0.55, depth=0.03, colour=(0.7, 0.7, 0.68), font="kai")
    # Bent bars of steel run from wall to wall through the gate, a red cube and two dark ones among them.
    t = np.linspace(11.0, 31.0, 41)
    for k, (near, far) in enumerate(((22.2, 22.6), (23.0, 25.4), (24.2, 24.2), (24.8, 28.3), (25.6, 29.6))):  # heights at the pier and at the house
        K.tube(m, np.c_[at(2.4 + 0.8 * k, 0) + back * t[:, None], base + near + (far - near) * (t - 11.0) / 20.0 + 0.8 * np.sin(t * 0.5 + k * 1.3)], 0.10, "painted_metal", K.STAINLESS)
    for x, y, z, size, colour in ((3.5, 23.4, 29.0, 1.5, K.RED), (3.5, 14.3, 18.7, 1.1, K.DARK), (4.5, 19.5, 21.5, 0.8, K.DARK)):
        K.slab(m, K.rect(*at(x, y), size, size, 20), base + z, base + z + size, "painted_metal", colour, solid=False)
    K.lid(m, Polygon([(-662, -404), (-650, -426), (-634, -416), (-647, -396)]), top + 0.5, "glass", K.SOLAR)


def innovation(m: K.Campus, shape: Polygon) -> None:
    """創新育成大樓, 2016, 40 m: a dark base of glass and louvres below a box of pink stone with ribbons of blue glass."""
    base = _floor(m, shape)
    dark = (0.045, 0.047, 0.05)
    K.block(m, shape, 3, 4.4, base=base, wall=dark, surface="painted_metal", bay=2.8, pier=0.18, sill=0.3, head=0.4, depth=0.5, corner=0.3, parapet=0.6, roof=(0.06, 0.06, 0.062))
    K.slab(m, shape.simplify(1.0).buffer(1.8, join_style="mitre"), base + 13.0, base + 13.7, "painted_metal", (0.20, 0.20, 0.21))
    upper = Polygon([(-588, -477.5), (-538, -511), (-526.5, -494), (-577, -460.5)])
    stone = (0.46, 0.34, 0.29)
    K.block(m, upper, 6, 4.4, base=base + 13.2, foot=base + 13.6, wall=stone, glass=K.glazing((0.05, 0.10, 0.17)), surface="tiles", bay=60.0, pier=0.5, sill=1.4, head=0.8, depth=0.7, ledge=0.0, pipes=False, corner=1.6, parapet=1.2, blank=(300, 124), rail=False)
    dice = np.random.default_rng(11)
    for way in (34, 124, 304):
        a, b = K.front(shape, way, 1.0)
        wide = float(np.hypot(*(b - a)))
        for z in (4.8, 12.8):
            K.plate(m, a, b, box(0.5, base + z, wide - 0.5, base + z + 0.22), 1.2, 0.3, "painted_metal", (0.10, 0.10, 0.105), solid=False)
        for s in np.arange(1.0, wide - 0.8, 0.62):  # upright louvres of three lengths, every other one yellow-green
            tint = [(0.36, 0.46, 0.05), (0.36, 0.46, 0.05), (0.025, 0.026, 0.028), (0.20, 0.205, 0.21)][int(dice.integers(4))]
            low, high = [(5.0, 12.8), (5.0, 9.5), (7.4, 12.8), (5.0, 12.8)][int(dice.integers(4))]
            K.plate(m, a, b, box(s, base + low, s + 0.10, base + high), 1.05, 0.55, "painted_metal", tint, solid=False)
    a, b = K.front(shape, 34, 1.0)
    K.entrance(m, shape, *((a + b) / 2 + K.outward(K.compass(a, b)) * 3), base, 4.4, 8.0, 2.4, 3.4, dark, "painted_metal", posts_=False, sign="創新育成大樓", ink=(0.6, 0.6, 0.6))


def tsinghua_lab(m: K.Campus, shape: Polygon) -> None:
    """清華實驗室, 2018: eight storeys of beige stone, a corner of glass and a thin roof that reaches to its neighbour."""
    base = _floor(m, shape)
    _, top = K.block(m, shape, 8, 4.2, base=base, simplify=0.8, wall=(0.43, 0.36, 0.30), surface="tiles", bay=3.4, pier=1.0, sill=1.1, head=0.9, depth=0.5, roof=(0.36, 0.33, 0.29), rail=False)
    corner = Polygon(K.rect(-506, -513, 15, 15, 34))
    K.block(m, corner, 8, 4.4, base=base, wall=(0.36, 0.38, 0.40), surface="painted_metal", glass=K.glazing((0.12, 0.16, 0.19)), bay=2.8, pier=0.14, sill=0.3, head=0.2, depth=0.25, corner=0.2, parapet=0.2)
    K.slab(m, Polygon(K.rect(-506, -513, 18, 18, 34)), base + 35.4, base + 35.9, "painted_metal", (0.40, 0.40, 0.39))
    a, b = K.front(shape, 34, 1.0)
    mid = (a + b) / 2
    K.slab(m, Polygon(K.rect(*(mid + K.outward(34) * 4), float(np.hypot(*(b - a))) + 6, 9, 214)), base + 8.6, base + 9.1, "plaster", K.PALE)
    for s in (-0.38, -0.14, 0.14, 0.38):
        x, y = mid + (b - a) * s + K.outward(34) * 7.0
        m.lathe((x, y, m.at(x, y) - 0.5), [(0.3, 0), (0.3, base + 8.6 - m.at(x, y) + 0.5)], "plaster", K.PALE, segments=14)
    K.entrance(m, shape, *(mid + K.outward(34) * 3), base, 4.2, 8.0, 2.4, 3.4, K.PALE, posts_=False, sign="清華實驗室")


def education_college(m: K.Campus, shape: Polygon) -> None:
    """竹師教育學院大樓, 2025: eight storeys around a court, and 弘道之門, a gate of red steel across the cut corner."""
    base = _floor(m, shape)
    _, top = K.block(m, shape, 8, 4.0, base=base, simplify=0.8, wall=(0.60, 0.60, 0.585), surface="tiles", split=2, bay=4.2, pier=0.5, sill=1.35, head=0.9, depth=1.3, band_out=0.25, rail=False)
    brick = Polygon([(-301.2, -555), (-301.2, -521.3), (-343.5, -521.3), (-343.5, -527)]).envelope.intersection(shape)
    for part in getattr(brick, "geoms", [brick]):
        if part.area > 100:
            K.block(m, part.buffer(0.35, join_style="mitre"), 6, 4.0, base=base, simplify=0.8, wall=(0.33, 0.135, 0.085), surface="tiles", bay=4.2, pier=1.4, sill=1.2, head=0.9, depth=0.8, parapet=0.4)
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
    K.block(m, lobby, 2, 4.6, base=base, wall=(0.33, 0.135, 0.085), surface="tiles", bay=4.4, pier=1.2, sill=0.6, head=0.6, parapet=0.6)
    K.entrance(m, lobby, *((a + b) / 2 + K.outward(306) * 12), base, 4.6, 7.0, 3.0, 3.4, (0.33, 0.135, 0.085), "tiles", sign="竹師教育學院")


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
    K.entrance(m, ground, -476, -418, base, 4.6, 6.0, 3.0, 3.4, (0.30, 0.10, 0.05), "painted_metal", sign="宏亮美術館", ink=(0.7, 0.7, 0.68))


def _swoop(m: K.Campus, shape: Polygon, low: float, height, colour, surface: str = "concrete") -> None:
    """A solid with upright walls whose top follows height(x, y)."""
    shape = K.orient(shape.segmentize(2.5))
    for line in (shape.exterior, *shape.interiors):
        ring = np.asarray(line.coords)[:, :2]
        k, i = len(ring), np.arange(len(ring) - 1)
        m.add(np.concatenate([np.c_[ring, np.full(k, low)], np.c_[ring, height(*ring.T)]]), np.concatenate([np.c_[i, i + 1, i + k + 1], np.c_[i, i + k + 1, i + k]]), surface, colour)
    from shapely import box as boxes, intersection
    x0, y0, x1, y1 = shape.bounds
    xs, ys = np.meshgrid(np.arange(x0, x1, 2.0), np.arange(y0, y1, 2.0))
    for cell in intersection(boxes(xs.ravel(), ys.ravel(), xs.ravel() + 2.0, ys.ravel() + 2.0), shape):
        for part in getattr(cell, "geoms", [cell]):
            if part.geom_type == "Polygon" and part.area > 1e-3:
                flat = K._cut(K.orient(part).wkb)
                m.add(np.c_[flat, height(*flat.T)], np.arange(len(flat)).reshape(-1, 3), surface, tuple(c * 1.15 for c in colour))


def _loft(m: K.Campus, rings, surface: str, colour) -> None:
    """Walls through rings of as many points each, (x, y, z), from the lowest to the highest."""
    for low, high in zip(rings[:-1], rings[1:]):
        for i in range(len(low)):
            m.quad(low[i - 1], low[i], high[i], high[i - 1], surface, colour)


def relics(m: K.Campus, shape: Polygon) -> None:
    """捷英文物館, 2024, by 田中央: folded concrete with a green tone over a slate base. In the west a closed block hangs over the
    place before the door, in the east a ribbon of windows runs around the upper floor, a tower bent inwards stands behind them."""
    base = _floor(m, shape)
    slate, tan, sh = (0.088, 0.093, 0.104), (0.40, 0.27, 0.14), 4.4
    lower = shape.buffer(-1.0, join_style="mitre").difference(box(-400, -520, -378, -506.5))
    lower = max(getattr(lower, "geoms", [lower]), key=lambda p: p.area)
    K.block(m, lower, 1, sh, base=base, wall=slate, surface="plaster", bay=3.6, pier=1.4, sill=0.5, head=0.7, corner=0.6, ledge=0.0, parapet=0.0, simplify=0.8, pipes=False)
    K.slab(m, shape.buffer(0.7, join_style="mitre").difference(box(-400, -520, -378.5, -500)), base + 4.1, base + 4.85, "concrete", RAW)
    west = Polygon([(-396.6, -516.4), (-378.6, -515.6), (-377.4, -501.0), (-380.5, -497.0), (-396.6, -497.0)])
    K.rooms(m, west, base + sh, 2, sh)
    _swoop(m, west, base + sh - 0.3, lambda x, y: base + 14.4 + np.where(x < -389, 1.5 * np.clip((-389 - x) / 7, 0, 1) - 2.2 * np.clip((y + 508) / 11, 0, 1), 0.10 * (x + 389) - 1.6 * np.clip((x + 383) / 6, 0, 1) ** 2), RAW)
    K.lid(m, west, base + sh - 0.3, "plaster", tan, up=False)
    for y in (-514.6, -509.4, -504.2):  # ribs that lean against the western wall
        m.beam((-397.6, y, base + 4.6), (-396.6, y + 3.4, base + 13.6), 0.35, 1.0, "concrete", RAW)
    x, y = -379.7, -514.6
    K.slab(m, K.rect(x, y, 0.9, 0.9), float(m.at(x, y)) - 1.0, base + sh - 0.3, "plaster", tan)
    north = shape.intersection(box(-400, -497.2, -384, -470))
    K.rooms(m, north, base + sh, 1, sh)
    _swoop(m, north, base + sh, lambda x, y: base + 9.6 + 2.2 * np.clip((y + 490) / 14, 0, 1) ** 2, RAW)
    east = K.orient(shape.intersection(box(-380.5, -520, -355, -480)).simplify(0.6))
    ring, c = np.asarray(east.exterior.coords)[:-1, :2], np.asarray(east.centroid.coords[0])
    inner = c + (ring - c) * 0.90
    K.block(m, Polygon(inner), 1, sh, base=base + sh, foot=base + sh, wall=RAW, surface="concrete", blank=range(0, 360, 45), parapet=0.0, simplify=0.01)
    _loft(m, [np.c_[c + (ring - c) * 0.898, np.full(len(ring), base + 7.4)], np.c_[ring, np.full(len(ring), base + 2 * sh)]], "concrete", RAW)
    K.block(m, east, 1, sh, base=base + 2 * sh, foot=base + 2 * sh, wall=RAW, surface="concrete", bay=1.35, pier=0.08, sill=0.12, head=2.3, depth=0.3, corner=0.4, ledge=0.0, parapet=0.0, simplify=0.01, blank=(270,), pipes=False)
    _swoop(m, east.difference(east.buffer(-0.5, join_style="mitre")), base + 3 * sh, lambda x, y: base + 13.9 + 0.05 * (x + 380) + 0.5 * np.sin((x + y) * 0.21), RAW)
    x, y = -379.5, -496.0
    z = base + 3 * sh - 1.0
    square = lambda k, h: np.c_[K.rect(x, y, 9.0 * k, 7.5 * k, 12), np.full(4, z + h) + (np.array([0.0, 0.0, 0.9, 0.9]) if h > 7 else 0.0)]
    _loft(m, [square(1.55, 0.0), square(1.28, 1.4), square(1.10, 2.9), square(1.0, 4.6), square(0.95, 6.4), square(0.96, 7.6)], "concrete", RAW)
    top = square(0.96, 7.6)
    m.quad(*top, "concrete", RAW)
    K.entrance(m, lower, -386, -509, base, sh, 5.0, 2.0, 3.0, RAW, "concrete", posts_=False, sign="捷英文物館", ink=(0.62, 0.62, 0.60))


def guards(m: K.Campus, shape: Polygon) -> None:
    """駐衛警察隊: two storeys of red tiles, and on the roof a green lookout of steel."""
    base, top = raise_block(m, shape, TABLE["駐衛警察隊"], "駐衛警察隊")
    green, dark = (0.055, 0.135, 0.105), (0.035, 0.05, 0.045)
    x, y = -269.5, 127.5
    turn = K.compass(*K.front(shape, 160, 1.0))
    ring = K.rect(x, y, 1.9, 1.9, turn)
    for i in range(4):
        p, q = ring[i - 1], ring[i]
        m.beam((*p, top), (*p, top + 5.0), 0.10, 0.10, "painted_metal", green)
        m.beam((*p, top + 0.1), (*q, top + 2.5), 0.05, 0.05, "painted_metal", green, solid=False)
        m.beam((*q, top + 0.1), (*p, top + 2.5), 0.05, 0.05, "painted_metal", green, solid=False)
        m.beam((*p, top + 3.1), (*q, top + 3.1), 0.04, 0.9, "painted_metal", green, solid=False)
        m.beam((*p, top + 3.75), (*q, top + 3.75), 0.05, 0.05, "painted_metal", green, solid=False)
    K.slab(m, K.rect(x, y, 2.4, 2.4, turn), top + 2.55, top + 2.68, "painted_metal", green)
    eaves = K.rect(x, y, 3.4, 3.4, turn)
    for i in range(4):
        m.add([(*eaves[i - 1], top + 4.9), (*eaves[i], top + 4.9), (x, y, top + 5.9)], [[0, 1, 2]], "painted_metal", dark)
    m.add(np.c_[eaves, np.full(4, top + 4.88)], [[0, 2, 1], [0, 3, 2]], "painted_metal", dark)


def literature(m: K.Campus) -> None:
    """王默人周安儀文學館, 2024, still missing on the map: dark concrete with wide roofs stacked like leaves. Outline and height are read from photographs."""
    centre = np.array([-444.0, 34.0])
    six = lambda r, turn=12, k=1.0: Polygon(K.circle(*centre, r, 6, turn))
    base = K.level(m, six(14.0))
    look = dict(wall=(0.15, 0.15, 0.148), surface="concrete", bay=2.8, pier=0.45, sill=0.25, head=0.4, depth=1.0, corner=0.8, parapet=0.0)
    K.block(m, six(12.5), 1, 4.4, base=base, inside=False, **look)
    K.rooms(m, six(12.5), base, 1, 5.0)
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
    K.entrance(m, six(12.5), -428, 34, base, 4.4, 5.0, 3.4, 3.4, RAW, "concrete", posts_=False, sign="王默人周安儀文學館", ink=(0.62, 0.62, 0.60))


def courtyard_house(m: K.Campus, shape: Polygon) -> None:
    """三合院: an old farmhouse of three wings around a yard, brick below and red tiles above."""
    west, south, east, north = shape.bounds
    base = float(m.at(*np.asarray(shape.exterior.coords)[:, :2].T).max()) + 0.15
    K.slab(m, shape, base - 1.6, base, "stone_blocks", (0.24, 0.22, 0.19))
    middle = (west + east) / 2
    with m.house("三合院　正廳", box(west, north - 5.4, east, north), "house"):
        gabled(m, middle, north - 2.8, east - west - 0.6, 5.2, 0, base, 3.1, 4.7, doors=(-0.1, 0.1))  # between the wings
    for x, turn, side in ((west + 2.6, 270, "西"), (east - 2.6, 90, "東")):  # their doors look into the yard
        with m.house(f"三合院　{side}廂房", box(x - 2, south, x + 2, north - 6), "house"):
            gabled(m, x, (south + north) / 2 - 2.6, north - south - 6.2, 4.4, turn, base, 2.7, 4.1)


def gabled(m: K.Campus, x: float, y: float, w: float, d: float, heading: float, z: float, eaves: float, ridge: float, wall=(0.30, 0.10, 0.065), surface: str = "brick", tiles=(0.30, 0.10, 0.065), over: float = 0.6, doors=(-0.3, 0.3)) -> None:
    """A small house with a saddle roof along its width."""
    body = K.rect(x, y, w, d, heading)
    m.prism(body, z - 0.4, z + eaves, surface, wall)
    K.rooms(m, Polygon(body), z, 1, eaves + 0.1)
    for a, b in zip(body[:3:2], body[1::2]):
        K.windows(m, a, b, [(w * t - 0.5, w * t + 0.5, z + 1.0, z + 2.0) for t in (0.38, 0.5, 0.62)])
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
        for t in doors:
            K.door(m, *(c + u * w * t + v * s * d / 2), heading + (180 if s < 0 else 0), 1.0, z, 2.05, K.TIMBER_DARK, 2, real=s < 0 and t < 0)
    for t, p in ((-1, body[3:4]), (1, body[1:2])):
        end = c + u * t * w / 2
        tri = [(*(end - v * d / 2), z + eaves), (*(end + v * d / 2), z + eaves), (*end, z + ridge)]
        m.add(tri, [[0, 1, 2]] if t > 0 else [[0, 2, 1]], surface, wall)
    m.beam((*r[0], z + ridge + 0.1), (*r[1], z + ridge + 0.1), 0.3, 0.35, "roof_tiles", tuple(k * 0.8 for k in tiles), solid=False)


def arts_college(m: K.Campus) -> None:
    """藝術學院 with 美齋, still a building site in 2026 and closed: an oval ring on columns behind a fence. Read from one photograph and the aerial of 2024."""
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
         "國立清華大學創新育成中心": innovation, "清華實驗室": tsinghua_lab, "竹師教育學院大樓": education_college, "宏亮美術館": art_museum, "捷英文物館": relics, "三合院": courtyard_house, "駐衛警察隊": guards}
