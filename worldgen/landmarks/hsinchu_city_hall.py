"""Hsinchu City Hall, built in 1925 and 1926 as the seat of Hsinchu Prefecture: red brick, grey washed stone and a porch between two towers.

The plan comes from the map. Heights and the widths of the middle part were measured in front views, with
the known width of the building and a van in the porch as scale; the porch on the map is too narrow for it.
"""

from __future__ import annotations

import numpy as np
from shapely.geometry import Polygon

from ..mesh import Mesh
from . import _hsinchu_parts as H
from ._hsinchu_parts import tone

NAME = "新竹市政府"
POSITION = (24.80686, 120.96902)
FLOODLIGHT = 0.22
SOURCES = [
    H.OSM,
    {"source": "維基百科：新竹州廳（1925 至 1926 年、兩層、ㄇ字形、加強磚造、突出的門廊與兩側小塔）", "license": "facts only", "credit": "Wikipedia contributors", "url": "https://zh.wikipedia.org/wiki/新竹州廳"},
    {"source": "Photos in Category:Hsinchu Municipal Government Hall (proportions and colours, looked at only)", "license": "facts only", "credit": "Wikimedia Commons", "url": "https://commons.wikimedia.org/wiki/Category:Hsinchu_Municipal_Government_Hall"},
]
FACING = 235.0
BRICK, STONE, STONE_LIGHT = tone("#ab6a55", 0.8), tone("#a59f92"), tone("#b7b1a3")
FRAME, IVY, TILES = tone("#94473a"), tone("#5f8a34", 0.6), tone("#57585a")
EAVE, FLOOR2, TOWER = 9.2, 5.35, 13.5
MIDDLE, PAVILION, CORNER = 10.1, 17.2, 44.7  # half widths where the parts of the front end
claim = H.Claim()


def _place(features) -> tuple[H.Plot, dict, dict]:
    hall = H.named(features, NAME, kinds=("building",))
    points = np.asarray(hall["points"], float)
    # The front wall runs between the two outermost corners that look to the street; the porch lies before it
    flat = H.Placed(Mesh(), *points.mean(0), 0.0, FACING)
    p = flat.local(*points.T)
    left, right = points[np.argmin(p[:, 0] + p[:, 1])], points[np.argmin(-p[:, 0] + p[:, 1])]
    x, y = (left + right) / 2
    along = right - left
    heading = float(np.degrees(np.arctan2(along[1], -along[0])) % 360)
    width = float(np.hypot(*along))
    rear = max((f for f in features if f["kind"] == "building" and f["shape"] == "area" and f is not hall and Polygon(f["points"]).distance(Polygon(points)) < 0.5 and Polygon(f["points"]).area > 800), key=lambda f: Polygon(f["points"]).area)
    return H.Plot(float(x), float(y), heading, width, 82.0), hall, rear


def site(frame, ground, features) -> list[dict]:
    plot, hall, rear = _place(features)
    claim.set(Polygon(hall["points"]).buffer(0.6), Polygon(rear["points"]).buffer(0.6))
    flat = plot.placed(Mesh(), 0.0)
    ring = flat.world([(-58, -2, 0), (-22, -2, 0), (-22, -17, 0), (22, -17, 0), (22, -2, 0), (58, -2, 0), (58, 97, 0), (-58, 97, 0)])[:, :2]
    return [H.level(ground, ring, 6.0)]


def replaces(feature: dict) -> bool:
    return claim.holds(feature)


def trees(frame, features) -> list[dict]:
    """Royal palms along the front and a hedge below its windows."""
    flat = _place(features)[0].placed(Mesh(), 0.0)
    return H.plants(flat, "royal_palm", [(s * x, -6.0) for s in (-1, 1) for x in (24, 33, 42, 51)], 11.0) + H.plants(flat, "shrub", [(s * x, -0.75) for s in (-1, 1) for x in np.arange(12.5, 56, 1.5)], 1.2)


def _pavilion(m: Mesh, x0: float, x1: float, count: int) -> None:
    """A piece of front with tall windows in both storeys, set in a field of grey stone."""
    edge = 0.75
    x = np.linspace(x0 + edge, x1 - edge, count + 1)
    mid, pitch = (x[:-1] + x[1:]) / 2, x[1] - x[0]
    low, high = [H.opening(c, 0.95, pitch * 0.66, 3.1) for c in mid], [H.opening(c, 5.95, pitch * 0.66, 2.15) for c in mid]
    H.wall(m, (x0, 0.0, x1, EAVE), low + high, "brick", BRICK, reveal=0.28, bars=(3, 5), frame=FRAME, edge=("stone", STONE))
    field = Polygon([(x[0] - 0.1, 0.9), (x[-1] + 0.1, 0.9), (x[-1] + 0.1, 5.65), (x[0] - 0.1, 5.65)])
    for hole in low:
        field = field.difference(hole)
    H.panel(m, field, -0.10, "stone", STONE, depth=0.10)
    for c in mid:
        H.panel(m, H.opening(c, 4.35, pitch * 0.66, 0.95).difference(H.opening(c, 4.43, pitch * 0.66 - 0.16, 0.79)), -0.14, "stone", STONE_LIGHT, depth=0.04, solid=False)
        H.block(m, c - 0.12, c + 0.12, -0.14, -0.1, 4.7, 4.94, "stone", STONE_LIGHT, bottom=True, solid=False)
    H.blocks(m, [(c - 0.16, c + 0.16, -0.16, 0.0, 7.75, 8.12) for c in x], "stone", STONE_LIGHT, bottom=True)
    H.moulding(m, x0, x1, [(0.0, 0.9, 0.12), (5.65, 5.85, 0.20), (8.12, EAVE, 0.08)], "stone", STONE, ends=False)


def _arcade(m: Mesh, x0: float, x1: float, count: int) -> None:
    """Glazed arches below, an open gallery with ivy on its parapet above."""
    x = np.linspace(x0, x1, count + 1)
    mid, pitch = (x[:-1] + x[1:]) / 2, x[1] - x[0]
    arches = [H.arch(c, 0.7, pitch - 1.35, 3.1, rise=(pitch - 1.35) * 0.38) for c in mid]
    gaps = [H.opening(c, FLOOR2 + 0.95, pitch - 0.85, EAVE - 0.75 - FLOOR2 - 0.95) for c in mid]
    body = Polygon([(x0, 0), (x1, 0), (x1, EAVE), (x0, EAVE)])
    for gap in gaps:
        body = body.difference(gap)
    H.wall(m, body, arches, "brick", BRICK, reveal=0.35, bars=(4, 4), trim=(0.34, 0.08, "stone", STONE), frame=FRAME)
    H.panel(m, Polygon([(x0, FLOOR2 + 0.6), (x1, FLOOR2 + 0.6), (x1, EAVE), (x0, EAVE)]).intersection(body), 0.4, "brick", BRICK, front=False, back=True)
    H.moulding(m, x0, x1, [(0.0, 0.7, 0.10), (EAVE - 0.75, EAVE, 0.10)], "stone", STONE, ends=False)
    rng = np.random.default_rng(round(abs(x0) * 10))
    for c in mid:
        w = pitch - 0.85
        H.block(m, c - w / 2, c + w / 2, -0.08, 0.42, FLOOR2 + 0.87, FLOOR2 + 0.99, "stone", STONE, bottom=True)
        H.blocks(m, [(c - w / 2 - 0.02, c - w / 2 + 0.01, 0.0, 0.4, FLOOR2 + 0.95, EAVE - 0.75), (c + w / 2 - 0.01, c + w / 2 + 0.02, 0.0, 0.4, FLOOR2 + 0.95, EAVE - 0.75)], "brick", BRICK)
        for k in np.arange(-w / 2 + 0.15, w / 2 - 0.1, 0.3):
            if rng.random() < 0.85:
                drop = 0.5 + rng.random() * 0.8
                H.block(m, c + k - 0.17, c + k + 0.17, -0.20 - 0.1 * rng.random(), -0.02, FLOOR2 + 1.02 - drop, FLOOR2 + 1.05 + 0.15 * rng.random(), "grass", IVY, bottom=True, solid=False)
    # The gallery behind: floor, ceiling and a white wall with doors
    H.block(m, x0, x1, 0.35, 2.6, FLOOR2 - 0.2, FLOOR2, "concrete", tone("#a49d92"))
    m.quad((x0, 2.6, EAVE - 0.3), (x1, 2.6, EAVE - 0.3), (x1, 0.0, EAVE - 0.3), (x0, 0.0, EAVE - 0.3), "plaster", tone("#d8d4c8"))
    H.wall(m, (x0, FLOOR2, x1, EAVE), [H.opening(c, FLOOR2, 1.5, 2.6) for c in mid], "plaster", tone("#d8d2c2"), y=2.55, reveal=0.12, bars=(2, 4), frame=FRAME)


def _plain(m: Mesh, length: float, high: float = EAVE) -> None:
    """The simpler walls of the court and of the rear wing: brick between bands of stone, windows two by two."""
    n = max(1, round((length - 1.2) / 3.3))
    x = np.linspace(0.6, length - 0.6, n + 1)
    holes = [H.opening(c + s, z, 1.0, h) for c in (x[:-1] + x[1:]) / 2 for s in (-0.62, 0.62) for z, h in ((1.1, 2.6), (5.95, 2.1))]
    H.wall(m, (0.0, 0.0, length, high), holes, "brick", BRICK, reveal=0.2, bars=(2, 4), frame=FRAME)
    H.moulding(m, 0, length, [(0.0, 0.8, 0.08), (FLOOR2 + 0.1, FLOOR2 + 0.4, 0.08), (high - 0.7, high, 0.06)], "stone", STONE, ends=False)


def _tower(m: Mesh, x: float) -> None:
    """One of the two square towers beside the porch, five metres wide."""
    a, y0, d = 2.55, -1.0, 6.2
    low, high = [H.opening(0, 1.0, 1.75, 3.2)], [H.opening(0, 5.6, 1.75, 3.9)]
    for turn, (ox, oy), width in ((0.0, (x, y0), 2 * a), (270.0, (x + a, y0 + d / 2), d), (90.0, (x - a, y0 + d / 2), d), (180.0, (x, y0 + d), 2 * a)):
        at = m.side(ox, oy, turn)
        w = width / 2
        shown = turn == 0.0
        H.wall(at, (-w, 0.0, w, TOWER - 0.6), [*(low + high if shown else []), *([H.opening(s * 0.55, 11.55, 0.62, 0.85) for s in (-1, 1)])], "brick", BRICK, reveal=0.25, bars=(3, 5), frame=FRAME, edge=("stone", STONE))
        if shown:
            H.panel(at, H.opening(0, 4.2, 1.75, 1.4), -0.06, "stone", STONE, depth=0.06)
            for s in (-1, 1):
                H.block(at, s * 1.03 - 0.16, s * 1.03 + 0.16, -0.10, 0, 0.9, 9.6, "stone", STONE)
            for z in (6.9, 8.2):  # bars across the tall window
                H.block(at, -0.87, 0.87, 0.05, 0.25, z, z + 0.14, "painted_metal", FRAME, bottom=True, solid=False)
        H.moulding(at, -w, w, [(0.0, 0.9, 0.42), (0.9, 2.55, 0.12), (9.65, 11.0, 0.10), (12.4, TOWER - 0.55, 0.06)], "stone", STONE)
        H.moulding(at, -w, w, [(11.0, 11.14, 0.55), (11.14, 11.3, 0.85), (TOWER - 0.55, TOWER - 0.35, 0.6), (TOWER - 0.35, TOWER, 0.95)], "stone", STONE)
        H.blocks(at, [(k - 0.12, k + 0.12, -0.45, 0, 10.78, 11.0) for k in np.arange(-w + 0.3, w, 0.62)], "stone", STONE, bottom=True, solid=False)
    H.block(m, x - a, x + a, y0, y0 + d, TOWER - 0.5, TOWER - 0.02, "concrete", tone("#7e7d78"))
    m.lathe((x, y0 + d / 2, TOWER - 0.02), [(0.12, 0), (0.12, 0.3), (0.24, 0.36), (0.2, 0.5), (0.0, 0.58)], "painted_metal", H.DARK, segments=8, solid=False)


def _porch(m: Mesh) -> None:
    """The porch for cars: two pairs of brick piers on high pedestals, round caps, the name over the drive."""
    front, back = -8.3, -1.0
    for s in (-1, 1):
        H.blocks(m, [(*sorted((s * 2.25, s * 6.75)), front - 0.15, front + 2.05, -0.8, 0.85), (*sorted((s * 2.4, s * 6.6)), front, front + 1.9, 0.85, 2.4)], "stone_blocks", STONE)
        for x in (s * 3.05, s * 5.6):
            for y in (front + 0.75, *((back - 0.6,) if abs(x) > 4 else ())):
                H.block(m, x - 0.62, x + 0.62, y - 0.62, y + 0.62, 0.0 if y > front + 1 else 2.4, 5.0, "brick", BRICK)
                H.blocks(m, [(x - 0.68, x + 0.68, y - 0.68, y + 0.68, 2.4, 2.75), (x - 0.65, x + 0.65, y - 0.65, y + 0.65, 4.95, 5.3), (x - 0.72, x + 0.72, y - 0.72, y + 0.72, 5.5, 6.35)], "stone", STONE, bottom=True)
                H.block(m, x - 0.62, x + 0.62, y - 0.62, y + 0.62, 5.3, 5.5, "brick", BRICK)
                if y < front + 1:
                    H.panel(m, H.arch(x, 6.35, 1.3, 0.95, rise=0.62), y - 0.65, "stone", STONE_LIGHT, depth=1.3, back=True)
    # Beams, deck and parapet
    H.blocks(m, [(-6.2, 6.2, front + 0.35, back, 4.75, 5.35), (-6.25, 6.25, front + 0.2, front + 0.75, 5.35, 6.5), (-6.25, -5.7, front + 0.75, back, 5.35, 6.5), (5.7, 6.25, front + 0.75, back, 5.35, 6.5)], "stone", STONE, bottom=True)
    H.moulding(m, -6.25, 6.25, [(6.4, 6.55, 0.12)], "stone", STONE_LIGHT, y=front + 0.2)
    for x in (-1.6, 0.0, 1.6):
        H.block(m, x - 0.14, x + 0.14, front + 0.75, back, 4.45, 4.75, "stone", STONE_LIGHT, bottom=True)
    H.block(m, -2.35, 2.35, front + 0.08, front + 0.2, 5.50, 6.25, "marble", tone("#d9dad6"), bottom=True)
    for i, letter in enumerate("府政市竹新"):
        H.sign(m, letter, (i - 2) * 0.86, front + 0.08, 5.64, 0.46, tone("#c59a3a"), "kai", depth=0.03)
    rng = np.random.default_rng(1926)
    H.blocks(m, [(x, x + 0.5, front + 0.8, front + 1.3, 6.3, 6.6 + 0.5 * rng.random()) for x in [*np.arange(-5.0, -2.4, 0.45), *np.arange(2.2, 4.9, 0.45)]], "grass", IVY, solid=False)
    for x in (-2.9, 2.9):
        H.block(m, x - 0.12, x + 0.12, back - 1.6, back - 1.36, 4.2, 4.44, "lamp", tone("#ffe8c0"), bottom=True, solid=False)


def _middle(m: Mesh) -> None:
    """The wall between the towers, with the three doors below and the balustrade on top."""
    doors = [H.opening(x, 0.12, 1.9, 3.4) for x in (-3.2, 0.0, 3.2)]
    upper = [H.opening(x, 6.0, 1.1, 3.0) for x in (-3.6, -1.8, 0.0, 1.8, 3.6)]
    H.wall(m, (-5.0, 0.0, 5.0, 11.3), doors + upper, "stone", STONE, reveal=0.35, bars=(2, 5), frame=tone("#7d2c22"))
    for x in (-3.2, 0.0, 3.2):
        H.block(m, x - 0.95, x + 0.95, 0.28, 0.34, 0.12, 2.55, "wood", tone("#3a1d15"))
    H.moulding(m, -5.0, 5.0, [(9.5, 9.7, 0.12), (11.0, 11.14, 0.55), (11.14, 11.3, 0.85)], "stone", STONE, ends=False)
    H.blocks(m, [(k - 0.12, k + 0.12, -0.45, 0, 10.72, 11.0) for k in np.arange(-4.7, 5, 0.55)], "stone", STONE, bottom=True, solid=False)
    H.block(m, -5.1, 5.1, 0.0, 6.0, EAVE, 11.29, "stone", STONE)
    H.blocks(m, [(-3.35, 3.35, -0.35, 0.05, 11.3, 11.48), (-3.4, 3.4, -0.4, 0.1, 12.0, 12.2), (-3.4, -2.75, -0.38, 0.08, 11.3, 12.05), (2.75, 3.4, -0.38, 0.08, 11.3, 12.05)], "stone", STONE_LIGHT, bottom=True)
    for x in np.arange(-2.5, 2.6, 0.36):
        m.lathe((x, -0.15, 11.48), [(0.07, 0), (0.11, 0.18), (0.06, 0.4), (0.09, 0.52)], "stone", STONE_LIGHT, segments=6, solid=False)
    m.beam((0, 1.5, 11.2), (0, 1.5, 17.0), 0.09, 0.09, "painted_metal", tone("#d0d0cc"), solid=False)
    m.quad((0.05, 1.5, 15.4), (1.9, 1.5, 15.2), (1.9, 1.5, 16.45), (0.05, 1.5, 16.65), "painted_metal", tone("#b5202a"), solid=False)
    m.quad((1.9, 1.51, 15.2), (0.05, 1.51, 15.4), (0.05, 1.51, 16.65), (1.9, 1.51, 16.45), "painted_metal", tone("#b5202a"), solid=False)
    for y, order in ((1.49, 1), (1.52, -1)):
        q = [(0.05, y, 16.02), (0.97, y, 15.92), (0.97, y, 16.55), (0.05, y, 16.65)][::order]
        m.quad(*q, "painted_metal", tone("#25357c"), solid=False)


def build(frame, ground, features) -> Mesh:
    mesh = Mesh()
    plot, hall, rear = _place(features)
    floor = float(np.median(ground(*plot.ring().T)))
    m = plot.placed(mesh, floor + 0.05)
    w = plot.width / 2
    p, q = m.local(*np.asarray(hall["points"], float).T), m.local(*np.asarray(rear["points"], float).T)
    inner = float(np.median(p[(np.abs(p[:, 1] - 16.7) < 2.0), 1]))  # back of the front wing
    lx = float(max(x for x, y in p if x < -30 and inner - 2 < y < inner + 2))  # inner side of the left wing
    rx = float(min(x for x, y in p if x > 30 and inner - 2 < y < inner + 2))
    left_end, right_end = float(max(y for x, y in q if x < -w + 3)), float(max(y for x, y in p if x > 30))
    back = float(max(y for x, y in q))
    stair = p[(p[:, 1] > inner + 4) & (np.abs(p[:, 0]) < 12)]
    sx0, sx1, sy = stair[:, 0].min(), stair[:, 0].max(), stair[:, 1].max()
    front_back = float(np.median(q[(q[:, 1] < back - 15) & (q[:, 0] > lx), 1]))  # court side of the rear wing
    side = float(q[:, 0].max())

    # Ground slab and paving before the porch
    outline = Polygon([(-w, 0), (w, 0), (w, right_end), (rx, right_end), (rx, inner), (lx, inner), (lx, left_end), (-w, left_end)])
    mesh_ring = lambda shape: np.array(shape.exterior.coords)[:-1, :2]
    m.prism(mesh_ring(outline), -1.5, 0.0, "stone", STONE)
    H.block(m, -20.0, 20.0, -16.5, 0.0, -0.8, 0.03, "stone", tone("#a5a39d"))
    H.blocks(m, [(x0, x1, -1.4, -1.25, -0.4, 0.45) for x0, x1 in ((-w, -12.0), (12.0, w))], "stone", STONE)

    _middle(m)
    for s in (-1, 1):
        _tower(m, s * (MIDDLE - 2.55))
    _porch(m)
    corner = min(CORNER, w - 8.0)
    for s in (-1, 1):
        for part, x0, x1, n in ((_pavilion, MIDDLE, PAVILION, 4), (_arcade, PAVILION, corner, 6), (_pavilion, corner, w, 6)):
            part(m, *sorted((s * x0, s * x1)), n)
    H.block(m, -MIDDLE, MIDDLE, 0.6, inner, 0.0, EAVE, "brick", BRICK)

    # Outer sides of the wings: tall windows at the corner, then arcades
    for s, end in ((1, right_end), (-1, left_end)):
        at = m.side(s * w, 0.0 if s > 0 else end, 270.0 if s > 0 else 90.0)
        turn = (lambda a, b: (a, b)) if s > 0 else (lambda a, b: (end - b, end - a))
        _pavilion(at, *turn(0.0, 12.0), 6)
        n = max(2, round((end - 24.0) / 4.55))
        _arcade(at, *turn(12.0, end - 12.0), n)
        _pavilion(at, *turn(end - 12.0, end), 6)
    # Ends of the wings and the walls of the court
    _plain(m.side(w, right_end, 180.0), w - rx)
    _plain(m.side(rx, right_end, 90.0), right_end - inner)
    _plain(m.side(rx, inner, 180.0), rx - sx1)
    _plain(m.side(sx1, inner, 270.0), sy - inner)
    _plain(m.side(sx1, sy, 180.0), sx1 - sx0)
    _plain(m.side(sx0, sy, 90.0), sy - inner)
    _plain(m.side(sx0, inner, 180.0), sx0 - lx)
    _plain(m.side(lx, inner, 270.0), front_back - inner)
    # Rear wing
    m.prism(mesh_ring(Polygon([(lx - 0.5, left_end), (lx - 0.5, front_back), (side, front_back), (side, back), (float(q[q[:, 1] > back - 1, 0].min()), back)])), -1.5, 0.0, "stone", STONE)
    x0 = float(q[q[:, 1] > back - 1, 0].min())
    _plain(m.side(lx, front_back, 0.0), side - lx)
    _plain(m.side(side, front_back, 270.0), back - front_back)
    _plain(m.side(side, back, 180.0), side - x0)
    _plain(m.side(x0, back, 90.0), back - left_end)
    _plain(m.side(x0, left_end, 180.0), x0 + w)
    o = 0.95
    H.joined_roof(m, [(-w - o, w + o, -o, inner + o), (rx - o, w + o, -o, right_end + o), (-w - o, lx + o, -o, left_end + o), (x0 - o, side + o, front_back - o, back + o), (sx0 - o, sx1 + o, inner - 4.0, sy + o)], EAVE, 0.42, colour=TILES, edge=tone("#77736a"), gables=())
    return mesh
