"""Guanwu forest recreation area: the visitor centre with its fan of a roof, the salamander centre, and the timber houses of the lodge.

Plans are those of the map and of the aerial picture. Heights, and all walls that no photo shows, are estimates.
"""

from __future__ import annotations

import numpy as np
from shapely.geometry import LineString, Point, Polygon
from shapely.ops import split, unary_union

from ..mesh import Mesh
from . import _county_mountains as M
from . import _hsinchu_parts as H

NAME = "觀霧國家森林遊樂區"
POSITION = (24.505000, 121.114200)
VIEW = ((24.506620, 121.114150), (24.506550, 121.114450))
REACH = 275.0
SOURCES = [
    M.MAP, M.ORTHO,
    {"source": "觀霧山莊、霧社櫻王與山椒魚生態中心：外觀照片（只用於比對）", "license": "facts only", "credit": "Wikimedia Commons", "url": "https://commons.wikimedia.org/wiki/Category:Guanwu_National_Forest_Recreation_Area"},
]
GREY, BLUE, RED, BRICK_RED = H.tone("#6a7073"), H.tone("#56626d"), H.tone("#a65243", 0.5), H.tone("#93675a", 0.4)
DARK = H.tone("#4a3a30")
# Timber houses of the lodge: middle, front, width, depth, roof
LODGES = [
    (5.8, -170.4, 143, 35.4, 6.0, BLUE), (-20.1, -191.0, 143, 17.2, 5.8, BLUE), (-33.2, -208.1, 141, 17.3, 5.4, RED), (55.6, -166.8, 305, 15.3, 7.5, RED), (28.8, -142.3, 143, 12.1, 5.8, RED),
    (40.8, -136.0, 143, 7.2, 6.2, BRICK_RED), (-64.5, -242.0, 121, 8.4, 8.2, GREY), (-51.9, -224.0, 120, 10.2, 5.0, GREY), (-34.0, -198.4, 143, 7.4, 5.4, GREY), (-27.2, -182.1, 143, 17.9, 6.0, GREY),
    (6.3, -157.5, 143, 18.0, 5.5, GREY), (-8.4, -169.2, 143, 10.7, 4.0, GREY), (17.5, -146.4, 143, 12.0, 7.0, RED), (64.1, -152.5, 303, 5.0, 4.8, RED), (-57.5, -232.8, 120, 6.6, 5.4, RED),
]
# Fan of the visitor centre and the ends of its ridge, then its other wings: middle, front, width, depth, eaves
FAN = [(-46.0, 116.3), (-55.0, 110.3), (-61.0, 101.3), (-63.5, 92.3), (-61.5, 88.3), (-55.0, 85.8), (-45.0, 86.8), (-38.0, 90.3), (-32.5, 96.3), (-36.5, 103.3), (-40.5, 106.3), (-44.0, 111.3)]
RIDGE = ((-61.0, 89.0), (-40.5, 106.0))
CENTRE = [(-26.0, 109.0, 95, 27.0, 11.4, 5.4, GREY), (-38.0, 114.6, 2, 12.0, 11.0, 3.6, GREY)]
SALAMANDER = [(24.0, 163.6, 310, 34.0, 11.3, 6.2, GREY), (35.6, 181.2, 40, 25.0, 12.4, 6.6, GREY), (45.6, 189.6, 40, 11.4, 11.2, 4.0, GREY)]
STATION = (-42.2, 160.0, 268, 25.0, 9.0, 3.4, BLUE)
POND = (11.0, 194.0, 5.0)
OPEN = [
    [(-72, 78), (-66, 112), (-58, 146), (-40, 128), (-14, 126), (-12, 90), (-30, 80), (-52, 74)],
    [(0, 158), (14, 141), (30, 148), (64, 184), (62, 206), (42, 230), (22, 216), (8, 206), (0, 196)],
    [(-76, -250), (-44, -208), (-24, -170), (18, -132), (46, -124), (72, -146), (64, -178), (44, -176), (-26, -232), (-56, -262)],
    [(-56, 176), (-56, 144), (-34, 144), (-34, 176)],
]
# Car park of the lodge and the paved yards of both centres
PARK = [(-47, -232), (-28, -210), (-21, -200.5), (0.8, -184.5), (14.8, -174.5), (27.8, -163.5), (35.8, -161), (39.8, -164.5), (14.8, -184.5), (-10.2, -203.5), (-28.2, -219.5)]
YARDS = [
    [(10, 208), (24, 202), (28, 198), (34, 193), (27, 187), (21, 181), (26, 174), (17, 166), (8, 155), (4, 151), (2, 164), (-2, 179), (0, 192), (4, 202)],
    [(-63, 141), (-56, 143), (-41, 132), (-29, 129), (-32, 122), (-46, 121), (-53, 117), (-62, 115), (-64, 129)],
]
# The height data comes from space and shows one even slope here. These rows of houses stand on terraces instead:
# numbers of the houses, height above the car park, room in front, distance over which the slope returns
TERRACES = [((9, 11, 10, 12), 5.0, 3.0, 12.0), ((4, 5), 5.0, 3.0, 5.0), ((8,), 5.0, 1.5, 3.0), ((0,), 1.5, 5.2, 3.4), ((1, 2), 1.5, 3.2, 3.4)]
ANCHORS = {"觀霧山莊": (0.7, -179.0), "中研院衛星點 S032": (-22.0, 167.2), "觀霧派出所": (-43.3, 162.4), "觀霧山莊餐廳": (2.6, -172.0)}
claim = H.Claim()


def amend(features) -> None:
    M.clear(features, "county_guanwu", ANCHORS, OPEN)
    M.add_areas(features, "county_guanwu_yards", ANCHORS, [("highway", "service", ring) for ring in (PARK, *YARDS)])


def _plans(ox: float, oy: float) -> list[Polygon]:
    houses = [M.outline(ox + h[0], oy + h[1], *h[2:5]) for h in [*LODGES, *CENTRE, *SALAMANDER, STATION]]
    return [*houses, Polygon([(ox + x, oy + y) for x, y in FAN])]


def site(frame, ground, features) -> list[dict]:
    at = frame.to_local(*POSITION)
    claim.set(*(p.buffer(1.5) for p in _plans(*at)))
    park = H.level(ground, np.add(PARK, at), 7.0)
    rings = [park]
    for numbers, rise, room, fade in TERRACES:
        for k in numbers:
            x, y, facing, width, depth, _ = LODGES[k]
            m = H.Placed(Mesh(), at[0] + x, at[1] + y, 0.0, facing)
            ring = m.world([(-width / 2 - 1, -depth / 2 - room, 0), (width / 2 + 1, -depth / 2 - room, 0), (width / 2 + 1, depth / 2 + 1, 0), (-width / 2 - 1, depth / 2 + 1, 0)])[:, :2]
            rings.append({"ring": ring.tolist(), "height": park["height"] + rise, "fade": fade})
    return rings


def replaces(feature: dict) -> bool:
    return claim.holds(feature)


def _fan(mesh: Mesh, ground, ox: float, oy: float) -> None:
    """The exhibition hall: a drop-shaped plan under two planes of roof that meet in a slanting ridge."""
    ring = np.array(FAN) + (ox, oy)
    a, b = np.array(RIDGE) + (ox, oy)
    land = np.asarray(ground(ring[:, 0], ring[:, 1]), float)
    floor, foot = float(np.median(land)) + 0.15, float(land.min()) - 0.8
    along = (b - a) / np.hypot(*(b - a))
    normal = np.array([-along[1], along[0]])

    def roof(x, y):
        p = np.stack([np.asarray(x, float) - a[0], np.asarray(y, float) - a[1]], -1)
        return floor + 5.2 + 0.10 * (p @ along) - 0.17 * np.abs(p @ normal)

    plan = Polygon(ring)
    for half in split(plan.buffer(1.1, join_style="mitre"), LineString([a - along * 30, b + along * 30])).geoms:
        for sign, high in ((1, 0.0), (-1, -0.28)):
            points, _ = H._cut(half.wkb)
            tops = np.c_[points, roof(*points.T) + high]
            faces = np.arange(len(points)).reshape(-1, 3)
            mesh.add(tops, faces if sign > 0 else faces[:, ::-1], "roof_metal" if sign > 0 else "wood", GREY if sign > 0 else M.PLANK)
        edge = np.array(half.exterior.segmentize(3.0).coords)[::-1 if half.exterior.is_ccw else 1]
        for p, q in zip(edge, edge[1:]):
            zp, zq = float(roof(*p)), float(roof(*q))
            mesh.quad((*q, zq - 0.28), (*p, zp - 0.28), (*p, zp), (*q, zq), "painted_metal", H.tone("#c9ccca"))
    # Walls: concrete at the foot, glass between slim posts above, red brick towards the wings
    if not plan.exterior.is_ccw:
        ring = ring[::-1]
    for k, (p, q) in enumerate(zip(ring, np.roll(ring, -1, 0))):
        m, length = H.between(mesh, p, q)
        zp, zq = float(roof(*p)) - 0.1, float(roof(*q)) - 0.1
        glazed = q[1] < oy + 104 and length > 4
        sill = floor + 0.9
        side = H.Placed(m, 0.0, 0.0, 0.0, 180.0)
        shape = lambda low, inset=0.0: Polygon([(inset, low), (length - inset, low), (length - inset, zq + (zp - zq) * inset / length - inset), (inset, zp + (zq - zp) * inset / length - inset)])
        H.panel(side, Polygon([(0, foot), (length, foot), (length, sill), (0, sill)]) if glazed else shape(foot), 0.0, "concrete" if glazed else "brick", H.CONCRETE if glazed else BRICK_RED)
        if glazed:
            H.panel(side, shape(sill), 0.12, "glass", H.PANE)
            for s in np.linspace(0.1, length - 0.1, max(2, round(length / 1.8)) + 1):
                top = zp + (zq - zp) * s / length
                H.block(side, s - 0.07, s + 0.07, -0.02, 0.16, sill, top, "painted_metal", H.tone("#6b7274"))
            H.block(side, 0.0, length, -0.05, 0.2, sill - 0.08, sill + 0.06, "stone", H.GRANITE)


def _canopy(mesh: Mesh, ground, ox: float, oy: float) -> None:
    """The curved glass roof before the entrance of the salamander centre."""
    line = H.stations([(ox + x, oy + y) for x, y in ((30.0, 195.4), (22.6, 190.4), (17.6, 183.0), (16.6, 175.0), (18.6, 170.4))], 15)
    run = np.gradient(line, axis=0)
    run /= np.hypot(*run.T)[:, None]
    side = np.c_[-run[:, 1], run[:, 0]] * 1.6
    z = float(np.median(ground(*line.T))) + 4.1
    H.lane(mesh, line + side, line - side, z, z + 0.05, "glass", H.tone("#9fb4b2"))
    for s in (-1, 1):
        H.lane(mesh, line + side * s + side / 16, line + side * s - side / 16, z - 0.28, z + 0.1, "painted_metal", H.tone("#d8dad8"))
    for k in range(0, 15, 2):
        mesh.beam((*(line[k] + side[k]), z - 0.08), (*(line[k] - side[k]), z - 0.08), 0.08, 0.14, "painted_metal", H.tone("#d8dad8"))
    for k in (1, 5, 9, 13):
        p = line[k] + side[k] * 0.9
        foot = float(ground(*p))
        mesh.lathe((*p, foot - 0.3), [(0.14, 0), (0.14, z - foot + 0.1)], "painted_metal", H.tone("#a9adab"), segments=10)


def _pond(mesh: Mesh, ground, ox: float, oy: float) -> None:
    """The pond on the forecourt behind a wall of slate, with three flagpoles."""
    x, y, r = POND[0] + ox, POND[1] + oy, POND[2]
    a = np.linspace(0, 2 * np.pi, 24, endpoint=False)
    low = float(np.min(ground(x + r * np.cos(a), y + r * np.sin(a))))
    rim = Point(x, y).buffer(r, 12)
    top = float(np.max(ground(x + r * np.cos(a), y + r * np.sin(a)))) + 0.45
    slate = H.tone("#6d6a66")
    H.slab(mesh, rim.difference(Point(x, y).buffer(r - 0.55, 12)), low - 0.5, top, "stone_blocks", slate)
    H.flat(mesh, Point(x, y).buffer(r - 0.5, 12), top - 0.18, "glass", H.tone("#3c4a45"))
    m = H.Placed(mesh, x, y, top, 325.0)
    H.block(m, -2.2, 2.2, -0.9, 0.9, -0.9, 0.25, "stone_blocks", slate)
    for s, tall in ((-1.6, 7.6), (0.0, 8.6), (1.6, 7.6)):
        m.lathe((s, 0.0, 0.25), [(0.07, 0), (0.045, tall), (0.08, tall + 0.05), (0.0, tall + 0.14)], "painted_metal", H.tone("#dfe2e0"), segments=8, solid=False)
    # The national flag on the middle pole
    for side, y0 in ((1, 0.0), (-1, 0.02)):
        at = H.Placed(m, 0.0, y0, 0.0, 180.0 if side > 0 else 0.0)
        x0 = 0.06 if side > 0 else -1.86
        H.panel(at, H.opening(x0 + 0.9, 7.6, 1.8, 1.2), 0.0, "painted_metal", H.tone("#b3202a", 0.9), solid=False)
        corner = 0.45 if side > 0 else 1.35
        H.panel(at, H.opening(x0 + corner, 8.2, 0.9, 0.6), -0.006, "painted_metal", H.tone("#1f2f7a", 0.9), solid=False)
        H.panel(at, H.disc(x0 + corner, 8.5, 0.16, 12), -0.012, "painted_metal", H.tone("#eeeeea"), solid=False)


def build(frame, ground, features) -> Mesh:
    mesh = Mesh()
    ox, oy = frame.to_local(*POSITION)
    wood = ("wood", H.tone("#8a6348", 0.6))
    for k, (x, y, facing, width, depth, roof) in enumerate(LODGES):
        M.lodge(mesh, ground, ox + x, oy + y, facing, width, depth, 2.9, 0.42, "gable", ("roof_metal", roof), wood, trim=DARK, overhang=0.6, porch=1.6 if k in (1, 2, 3, 4, 9, 10) else 0.0, frame=DARK)
    # Terrace of the restaurant with its dark rail, above the car park
    x, y, facing, width, depth, _ = LODGES[0]
    front = np.array([ox + x, oy + y]) + np.array([np.sin(np.radians(facing)), np.cos(np.radians(facing))]) * depth / 2
    edge = H.Placed(Mesh(), *front, 0.0, facing).world([(s, t, 0) for s in np.linspace(-width / 2, width / 2, 9) for t in (0, -4.5)])
    land = np.asarray(ground(edge[:, 0], edge[:, 1]), float)
    m = H.Placed(mesh, *front, max(float(np.median(land[::2])), float(land[1::2].max())) + 0.12, facing)
    low = float(land.min()) - m.origin[2] - 0.8
    H.block(m, -width / 2, width / 2, -4.5, 0.0, low, 0.0, "stone_blocks", M.STONE)
    H.block(m, -width / 2, width / 2, -4.45, 0.0, 0.0, 0.05, "wood", H.tone("#7d6a58"))
    M.crossed_rail(m, [(-width / 2, -4.4, 0.05), (-2.0, -4.4, 0.05)], colour=DARK)
    M.crossed_rail(m, [(0.6, -4.4, 0.05), (width / 2, -4.4, 0.05), (width / 2, -0.2, 0.05)], colour=DARK)
    M.steps(m, ground, -0.7, -4.5, ("stone_blocks", M.STONE), 1.2)
    M.board(mesh, ground, *m.world([(-3.2, -6.0, 0)])[0, :2], facing, ["觀霧山莊"], width=1.8, height=0.5, foot=0.7, size=0.34)

    _fan(mesh, ground, ox, oy)
    for x, y, facing, width, depth, eaves, roof in CENTRE:
        M.lodge(mesh, ground, ox + x, oy + y, facing, width, depth, eaves, 0.3, "gable", ("roof_metal", roof), ("concrete", H.CONCRETE), trim=BRICK_RED, overhang=0.6, frame=H.tone("#6b7274"), base=("concrete", H.CONCRETE), panes=(1.7, 1.5))
    x, y, facing, width, depth, eaves, roof = STATION
    M.lodge(mesh, ground, ox + x, oy + y, facing, width, depth, eaves, 0.32, "gable", ("roof_metal", roof), ("plaster", H.PALE), trim=H.tone("#8f8b82"), overhang=0.7, porch=1.8, base=("brick", BRICK_RED))
    for k, (x, y, facing, width, depth, eaves, roof) in enumerate(SALAMANDER):
        m = M.lodge(mesh, ground, ox + x, oy + y, facing, width, depth, eaves, 0.3, "gable", ("roof_metal", roof), ("brick", BRICK_RED) if k == 0 else ("concrete", H.CONCRETE), trim=H.tone("#8b8e8d"), overhang=0.7, door=0.0 if k else None, frame=H.tone("#46504f"), base=("concrete", H.CONCRETE), panes=(2.2, 1.7))
        if k == 0:  # glazed hall along the valley side
            s = m.side(width / 2, depth, 180.0)
            H.block(s, 1.0, width - 1.0, -4.6, 0.0, -2.2, 0.0, "concrete", H.CONCRETE)
            H.wall(s, (1.0, 0.0, width - 1.0, 3.4), [H.opening(c, 0.5, 3.3, 2.6) for c in np.linspace(3.4, width - 3.4, 8)], "painted_metal", H.tone("#7f8a89"), y=-4.6, bars=(2, 2), frame=H.tone("#46504f"))
            for c, turn in ((1.0, 90.0), (width - 1.0, -90.0)):
                H.wall(s.side(c, 0.0 if turn > 0 else -4.6, turn), Polygon([(0, 0), (4.6, 0), (4.6, 3.4 if turn > 0 else 5.2), (0, 5.2 if turn > 0 else 3.4)]), [], "painted_metal", H.tone("#7f8a89"))
            s.quad((1.0, -4.9, 3.3), (width - 1.0, -4.9, 3.3), (width - 1.0, 0.0, 5.3), (1.0, 0.0, 5.3), "glass", H.tone("#b9cccb"))
    _canopy(mesh, ground, ox, oy)
    _pond(mesh, ground, ox, oy)
    M.board(mesh, ground, ox + 13.5, oy + 178.0, 300.0, ["觀霧山椒魚生態中心"], width=3.6, height=0.62, foot=0.3, size=0.34)
    M.board(mesh, ground, ox - 52.0, oy + 122.5, 330.0, ["觀霧國家森林遊樂區", "遊客中心"], width=3.0, height=0.95, foot=0.5, size=0.3)
    return mesh


def trees(frame, features) -> list[dict]:
    """The old white cherry before the restaurant, and the maples and firs of the gardens."""
    ox, oy = frame.to_local(*POSITION)
    taken = unary_union([p.buffer(1.0) for p in _plans(ox, oy)] + [*(Polygon(np.add(ring, (ox, oy))) for ring in (PARK, *YARDS)), Polygon([(ox + x, oy + y) for x, y in ((-26, -232), (44, -176), (58, -160), (28, -160), (-40, -216))])])
    kinds = (("cherry", 4, 5, 9), ("sweetgum", 3, 9, 15), ("cedar", 2, 10, 18), ("shrub", 6, 0.8, 1.8))
    return [{"species": "cherry", "x": ox + 27.0, "y": oy - 168.0, "height": 13.0}] + M.scattered(frame, features, POSITION, OPEN, taken, kinds, 90, 31, room=1.5)
