"""Hsinchu Station of 1913: grey washed stone, a tall roof of green tiles with a clock tower, an arched porch, and three platforms behind it.

The map gives one outline for the old building and all its wings, and the platforms. How the outline divides was
read from photos: the measured size of the middle part, 32 by 10.6 m, fits its published floor area of 103.1 ping.
Heights are estimates from front views. The passages under the tracks are not built.
"""

from __future__ import annotations

import numpy as np
from shapely.geometry import LineString, Polygon
from shapely.ops import unary_union

from ..mesh import Mesh
from . import _hsinchu_parts as H
from ._hsinchu_parts import tone

NAME = "新竹火車站"
POSITION = (24.80160, 120.97164)
FLOODLIGHT = 0.3
SOURCES = [
    H.OSM,
    {"source": "維基百科：新竹車站（1913 年、103.1 坪、鐘塔、陡斜屋頂、東西側增建年代、月台配置）", "license": "facts only", "credit": "Wikipedia contributors", "url": "https://zh.wikipedia.org/wiki/新竹車站"},
    {"source": "nippon.com：新竹車站（門廊、瓶形柱、牛眼窗）", "license": "facts only", "credit": "片倉佳史, nippon.com", "url": "https://www.nippon.com/hk/japan-topics/g00845/"},
    {"source": "Photos in Category:TRA Hsinchu Station (proportions and colours, looked at only)", "license": "facts only", "credit": "Wikimedia Commons", "url": "https://commons.wikimedia.org/wiki/Category:TRA_Hsinchu_Station"},
]
FACING = 327.0
WALL, LIGHT, DARK_STONE = tone("#978d7c"), tone("#bab2a3"), tone("#6f6b64")
TILES, SLATE, FRAME, IRON = tone("#84955f"), tone("#93a0a6"), tone("#e4e0d2"), tone("#b9cdd2")
OCHRE, CREAM = tone("#c4a978"), tone("#d5cab0")
FRONT = 3.2  # the wall stands behind the canopy, which is part of the outline on the map
DEEP = 10.6
HALF = 16.2
MIDDLE = -14.0  # axis of the old building from the middle of the whole outline
TOWER = 6.4  # width of the higher pavilion beside it
STEP = 0.45  # floor above the forecourt
TOP = 9.4
FOOTBRIDGE = "月台連通天橋"
claim = H.Claim()


def _place(features) -> H.Plot:
    return H.plot(H.named(features, NAME)["points"], FACING)


def _platforms(features, plot: H.Plot) -> list[Polygon]:
    found = [Polygon(f["points"]).buffer(0) for f in features if f["kind"] == "railway" and f["type"] == "platform" and f["shape"] == "area" and Polygon(f["points"]).distance(H.spot(plot.x, plot.y)) < 90]
    return sorted(found, key=lambda p: p.distance(H.spot(plot.x, plot.y)))


def _footbridge(features, plot: H.Plot) -> dict | None:
    return next((f for f in features if f["kind"] == "highway" and f["shape"] == "line" and f["tags"].get("name") == FOOTBRIDGE and np.hypot(*(np.mean(f["points"], 0) - (plot.x, plot.y))) < 150), None)


def site(frame, ground, features) -> list[dict]:
    plot = _place(features)
    flat = plot.placed(Mesh(), 0.0)
    claim.set(Polygon(plot.ring(0.5)))
    world = lambda rows: flat.world([(x, y, 0) for x, y in rows])[:, :2]
    front = world([(-plot.width / 2 - 5, -23), (plot.width / 2 + 5, -23), (plot.width / 2 + 5, plot.depth), (-plot.width / 2 - 5, plot.depth)])
    line = world([(x, -5.0) for x in np.linspace(-60, 60, 30)])
    level = float(np.median(ground(line[:, 0], line[:, 1])))
    found = [{"ring": front.tolist(), "height": level, "fade": 7.0}]
    platforms = _platforms(features, plot)
    if platforms:
        yard = unary_union([p.buffer(4.0, join_style="mitre") for p in platforms]).convex_hull.difference(Polygon(world([(-90, -30), (90, -30), (90, plot.depth - 1), (-90, plot.depth - 1)])))
        found += [{"ring": np.array(p.exterior.coords)[:, :2].tolist(), "height": level + STEP - 1.0, "fade": 6.0} for p in H.parts(yard) if p.area > 500]
    return found


def replaces(feature: dict) -> bool:
    if feature["kind"] == "building":
        return feature["tags"].get("name") == NAME
    return feature["tags"].get("name") == FOOTBRIDGE and claim.shape is not None and claim.shape.distance(H.spot(*np.mean(feature["points"], 0))) < 150


def trees(frame, features) -> list[dict]:
    plot = _place(features)
    flat = plot.placed(Mesh(), 0.0)
    return H.plants(flat, "royal_palm", [(-37.0, -3.5), (-43.5, -3.5)], 13.0) + H.plants(flat, "broadleaf", [(-56.0, -14.0), (50.0, -9.0), (57.0, -10.0)], 6.5)


# --- the old building ------------------------------------------------------------------------------------------

def _pilaster(m: Mesh, x: float, low: float, high: float, wide: float = 0.95, cap: bool = True) -> None:
    """A pier of alternating courses that ends above the parapet in a small block."""
    z = np.arange(low, high - 0.1, 0.47)
    H.blocks(m, [(x - wide / 2, x + wide / 2, -0.2, 0.0, a, min(a + 0.43, high)) for a in z], "stone", LIGHT, bottom=True)
    if cap:
        H.blocks(m, [(x - wide / 2 - 0.08, x + wide / 2 + 0.08, -0.28, 0.4, TOP - 0.75, TOP - 0.5), (x - wide / 2, x + wide / 2, -0.2, 0.35, TOP - 0.5, TOP + 0.75), (x - wide / 2 - 0.12, x + wide / 2 + 0.12, -0.32, 0.45, TOP + 0.75, TOP + 0.95)], "stone", LIGHT, bottom=True)


def _voussoirs(m: Mesh, x: float, z: float, w: float, h: float, rise: float) -> None:
    """Long stones around an arched window, the one on top larger."""
    r = w / 2
    middle = z + h - rise
    for k, a in enumerate(np.radians([-72, -36, 0, 36, 72])):
        d = np.array([np.sin(a), np.cos(a) * rise / r])
        n = np.array([d[1], -d[0]]) / np.hypot(*d)
        low, high = np.array([x, middle]) + d * r * 1.04, np.array([x, middle]) + d * r * 1.04 + d / np.hypot(*d) * (0.62 if k == 2 else 0.42)
        wide = 0.22 if k == 2 else 0.17
        stone = Polygon([low - n * wide * 0.75, low + n * wide * 0.75, high + n * wide * 1.15, high - n * wide * 1.15])
        H.panel(m, stone.buffer(0), -0.14 if k == 2 else -0.09, "stone", DARK_STONE if k == 2 else LIGHT, depth=0.14 if k == 2 else 0.09, solid=False)


def _eye(m: Mesh, x: float) -> None:
    """A stepped gable with a round window that stands on the parapet."""
    shape = Polygon([(x - 1.75, TOP - 0.1), (x + 1.75, TOP - 0.1), (x + 1.75, TOP + 0.55), (x + 1.25, TOP + 0.9), (x + 1.25, TOP + 1.35), (x + 0.75, TOP + 1.8), (x + 0.45, TOP + 2.25), (x - 0.45, TOP + 2.25), (x - 0.75, TOP + 1.8), (x - 1.25, TOP + 1.35), (x - 1.25, TOP + 0.9), (x - 1.75, TOP + 0.55)])
    hole = H.disc(x, TOP + 0.95, 0.5)
    H.wall(m, shape, [hole], "stone", LIGHT, y=-0.12, reveal=0.2, bars=(3, 3), frame=FRAME)
    H.panel(m, shape, 0.5, "stone", LIGHT, front=False, back=True)
    H.panel(m, shape, -0.12, "stone", LIGHT, depth=0.62, front=False)
    H.panel(m, hole.buffer(0.2).difference(hole), -0.2, "stone", WALL, depth=0.08, solid=False)
    H.panel(m, Polygon([(x - 0.22, TOP + 1.5), (x + 0.22, TOP + 1.5), (x + 0.42, TOP + 2.55), (x - 0.42, TOP + 2.55)]), -0.3, "stone", DARK_STONE, depth=0.8, back=True)


def _bays(m: Mesh, x0: float, x1: float, tall, low, doors=(), edges=(), top: float = TOP) -> None:
    """Two storeys of the old kind: tall windows with round tops or half-round ones above, upright windows below."""
    upper = [H.arch(x, 5.15, 1.35, 2.75) for x in tall] + [H.arch(x, 5.75, 2.3, 1.25, rise=1.15) for x in low]
    lower = [H.opening(x, 1.15, 1.5, 2.85) for x in (*tall, *low) if x not in doors] + [H.opening(x, 0.0, 2.3, 3.0) for x in doors]
    H.wall(m, (x0, -1.6, x1, top), upper + lower, "concrete", WALL, reveal=0.26, bars=(4, 4), frame=FRAME)
    for x in tall:
        _voussoirs(m, x, 5.15, 1.35, 2.75, 0.675)
    for x in low:
        _voussoirs(m, x, 5.75, 2.3, 1.25, 1.15)
    H.moulding(m, x0, x1, [(-1.6, 0.85, 0.12), (top - 0.75, top - 0.5, 0.24), (top - 0.08, top + 0.06, 0.1)], "stone", tone("#a49b8b"), ends=False)
    for x in edges:
        _pilaster(m, x, 0.85, TOP - 0.75)


def _clock_tower(m: H.Placed) -> None:
    """Four clock faces under a helmet, on the middle of the roof."""
    a = 1.45
    y, z = DEEP / 2, 12.4
    H.block(m, -a, a, y - a, y + a, z, 15.0, "wood", SLATE)
    H.blocks(m, [(-a - 0.06, a + 0.06, y - a - 0.06, y + a + 0.06, k, k + 0.05) for k in np.arange(13.0, 15.0, 0.28)], "wood", tone("#7f8c92"), bottom=True)
    H.block(m, -a - 0.12, a + 0.12, y - a - 0.12, y + a + 0.12, 14.95, 15.12, "wood", SLATE, bottom=True)
    H.block(m, -a + 0.15, a - 0.15, y - a + 0.15, y + a - 0.15, 15.1, 17.1, "wood", SLATE)
    for turn, ox, oy in ((0.0, 0, y - a + 0.15), (270.0, a - 0.15, y), (180.0, 0, y + a - 0.15), (90.0, -a + 0.15, y)):
        at = m.side(ox, oy, turn)
        for s in (-1, 1):
            H.blocks(at, [(s * 1.12 - 0.16, s * 1.12 + 0.16, -0.16, 0, 15.1, 16.9), (s * 0.80 - 0.08, s * 0.80 + 0.08, -0.12, 0, 15.1, 16.9)], "wood", tone("#a4b0b5"), bottom=True)
        H.panel(at, H.disc(0, 16.05, 0.74, 24), -0.16, "wood", tone("#7f8c92"), depth=0.16, solid=False)
        H.panel(at, H.disc(0, 16.05, 0.60, 24), -0.18, "lamp", tone("#f2efe2", 0.55), solid=False)
        for k in range(12):
            t = k * np.pi / 6
            H.panel(at, H.disc(0.5 * np.sin(t), 16.05 + 0.5 * np.cos(t), 0.035, 4), -0.19, "painted_metal", H.DARK, solid=False)
        for t, length, wide in ((np.radians(305), 0.34, 0.035), (np.radians(60), 0.48, 0.025)):  # ten past ten
            d, n = np.array([np.sin(t), np.cos(t)]), np.array([np.cos(t), -np.sin(t)])
            c = np.array([0, 16.05])
            H.panel(at, Polygon([c - n * wide, c + n * wide, c + d * length + n * wide * 0.5, c + d * length - n * wide * 0.5]).buffer(0), -0.195, "painted_metal", H.DARK, solid=False)
        # Cornice that bends up over the clock
        curve = [(x, 17.05 + 0.34 * np.exp(-((x / 0.62) ** 4))) for x in np.linspace(-1.72, 1.72, 21)]
        H.panel(at, Polygon([*curve, *[(x, q + 0.24) for x, q in curve[::-1]]]), -0.46, "wood", tone("#a4b0b5"), depth=0.5, back=True)
    m.lathe((0, y, 17.2), [(1.75, 0), (1.72, 0.12), (1.45, 0.3), (1.38, 0.65), (1.2, 1.02), (0.8, 1.32), (0.34, 1.46), (0.26, 1.6), (0.22, 1.9), (0.06, 2.5), (0.03, 3.1), (0.0, 3.15)], "roof_metal", SLATE, segments=16)


def _porch(m: H.Placed) -> None:
    """The arched porch: heavy piers, two bottle-shaped columns, a gable with a large keystone."""
    out, half = 4.4, 3.45
    front = H.Placed(m, 0, -out, 0, 180.0)
    low = -STEP - 0.6
    hole = H.arch(0, low - 0.1, 4.1, 7.0 - low)
    outline = Polygon([(-half, low), (half, low), (half, 7.6), (0, 9.45), (-half, 7.6)])
    H.panel(front, outline.difference(hole), 0.0, "concrete", WALL, depth=1.3, back=True)
    H.panel(front, H.arch(0, 4.9, 4.7, 2.4).difference(hole), -0.1, "stone", LIGHT, depth=0.1, solid=False)
    H.panel(front, H.arch(0, 4.9, 5.4, 2.75).difference(H.arch(0, 4.8, 4.72, 2.52)), -0.05, "stone", LIGHT, depth=0.05, solid=False)
    H.panel(front, Polygon([(-0.28, 6.85), (0.28, 6.85), (0.5, 8.45), (-0.5, 8.45)]), -0.32, "stone", DARK_STONE, depth=0.35, back=True)
    for s in (-1, 1):
        edge = [(s * (half + 0.15), 7.55), (0, 9.6), (0, 9.95), (s * (half + 0.15), 7.85)]
        H.panel(front, Polygon(edge), -0.25, "stone", LIGHT, depth=0.8, back=True)
        x = s * 2.78
        rows = np.arange(1.45, 7.3, 0.62)
        H.blocks(front, [(x - 0.74, x + 0.74, -0.1, 1.4, z, z + 0.57) for z in rows], "stone", LIGHT, bottom=True)
        H.blocks(front, [(x - 0.95, x + 0.95, -0.3, 1.6, low, 0.55)], "stone", DARK_STONE)
        H.blocks(front, [(x - 0.86, x + 0.86, -0.2, 1.5, 0.55, 1.45), (x - 0.98, x + 0.98, -0.32, 1.62, 7.45, 7.75), (x - 0.8, x + 0.8, -0.14, 1.44, 7.75, 8.6), (x - 0.92, x + 0.92, -0.26, 1.56, 8.6, 8.8)], "stone", LIGHT, bottom=True)
        front.beam((x, 0.1, 9.1), (x, 1.1, 9.1), 0.62, 0.62, "stone", DARK_STONE)
        for y in (0.55, out - 0.45):  # columns that swell like a bottle, below the springing of the arch
            c = s * 1.52
            H.blocks(front, [(c - 0.52, c + 0.52, y - 0.55, y + 0.55, low, 0.55)], "stone", DARK_STONE)
            H.blocks(front, [(c - 0.47, c + 0.47, y - 0.5, y + 0.5, 0.55, 1.45), (c - 0.5, c + 0.5, y - 0.52, y + 0.52, 4.05, 4.75), (c - 0.62, c + 0.62, y - 0.64, y + 0.64, 4.75, 4.95)], "stone", LIGHT, bottom=True)
            front.lathe((c, y, 1.45), [(0.45, 0), (0.45, 0.1), (0.37, 0.18), (0.40, 0.7), (0.38, 1.4), (0.29, 2.2), (0.27, 2.35), (0.38, 2.45), (0.42, 2.6)], "stone", tone("#a49b8b"), segments=14)
        side = m.side(s * half, -out + 1.3 if s > 0 else 0.0, 270.0 if s > 0 else 90.0)
        n = out - 1.3
        eye = H.disc(n / 2, 6.0, 0.55)
        H.panel(side, Polygon([(0, 4.4), (n, 4.4), (n, 7.6), (0, 7.6)]).difference(eye), 0.0, "concrete", WALL, depth=0.7, back=True)
        H.glazing(side, eye, 0.3, (3, 3), FRAME)
        H.panel(side, eye.buffer(0.3).difference(eye), -0.08, "stone", LIGHT, depth=0.08, solid=False)
        eave, ridge = (s * (half + 0.1), 7.7), (0.0, 9.55)
        a, b, c, d = (*eave[:1], -out + 0.3, eave[1]), (*eave[:1], 1.2, eave[1]), (0, 1.2, ridge[1]), (0, -out + 0.3, ridge[1])
        m.quad(*((a, b, c, d) if s > 0 else (d, c, b, a)), "roof_metal", SLATE)
    m.quad((-half, 0, 7.3), (half, 0, 7.3), (half, -out + 0.9, 7.3), (-half, -out + 0.9, 7.3), "wood", tone("#5b6064"))
    H.block(m, -0.18, 0.18, -out / 2 - 0.18, -out / 2 + 0.18, 6.3, 6.9, "lamp", tone("#ffe9c0", 0.8), bottom=True, solid=False)
    H.block(m, -half, half, -out, 0.0, low, 0.0, "stone", tone("#8f8a80"))
    H.stairs(m, -1.0, 1.0, -out, -STEP, 0.0, "stone", tone("#a39d92"), run=0.34, rise=0.15)


def _old_building(m: H.Placed) -> None:
    tall, low, edges = (-7.4, -4.35, 4.35, 7.4), (-14.2, -10.7, 10.7, 14.2), (-15.9, -12.45, -9.0, -5.85, 5.85, 9.0, 12.45, 15.9)
    H.block(m, -HALF, HALF, 0.02, DEEP - 0.02, -1.6, 0.0, "stone", tone("#a39d92"))
    # Front: the entrance in the middle is a wide door below an arched window
    _bays(m, -HALF, -3.0, tall[:2], low[:2], edges=edges[:4])
    _bays(m, 3.0, HALF, tall[2:], low[2:], edges=edges[4:])
    H.wall(m, (-3.0, -1.6, 3.0, TOP), [H.opening(0, 0.0, 3.2, 3.1), H.arch(0, 3.6, 3.2, 2.6)], "concrete", WALL, reveal=0.4, bars=(6, 3), frame=FRAME, filled=False)
    H.glazing(m, H.arch(0, 3.6, 3.2, 2.6), 0.4, (6, 4), FRAME)
    for s in (-1, 1):
        _eye(m, s * 4.35)
    # Back: a gable over the middle window, everything below it stands under the platform roof
    back = m.side(0, DEEP, 180.0)
    _bays(back, -HALF, HALF, (*tall, 0.0), low, doors=(0.0, -7.4, 7.4), edges=(*edges, -2.55, 2.55))
    for s in (-1, 1):
        _eye(back, s * 4.35)
    H.panel(back, Polygon([(-2.6, TOP - 0.2), (2.6, TOP - 0.2), (0, TOP + 1.35)]), -0.2, "stone", LIGHT, depth=0.6, back=True)
    for turn, x, y in ((270.0, HALF, 0.0), (90.0, -HALF, DEEP)):
        H.wall(m.side(x, y, turn), (0, -1.6, DEEP, TOP), [], "concrete", WALL)
    # Roof: a hipped one over all and a steeper, higher one over the middle
    H.block(m, -HALF + 0.3, HALF - 0.3, 0.3, DEEP - 0.3, TOP - 0.8, TOP - 0.62, "roof_metal", tone("#6f716e"))
    H.plain_roof(m, -HALF + 0.55, HALF - 0.55, 0.55, DEEP - 0.55, TOP - 0.55, 3.9, 5.0, colour=TILES, edge=TILES)
    H.plain_roof(m, -7.6, 7.6, 0.45, DEEP - 0.45, TOP - 0.55, 4.6, 5.0, colour=TILES, edge=TILES)
    H.block(m, -2.6, 2.6, DEEP / 2 - 0.12, DEEP / 2 + 0.12, 13.4, 13.55, "roof_tiles", TILES)
    _clock_tower(m)
    # Hall behind the doors, seen from the porch: floor, passage to the platform
    for x in (-1.6, 1.6):
        H.block(m, x - 0.12 if x < 0 else x, x if x < 0 else x + 0.12, 0.3, DEEP - 0.3, 0.0, 3.4, "plaster", tone("#d8cfbb"))
    m.quad((-1.6, DEEP - 0.3, 3.35), (1.6, DEEP - 0.3, 3.35), (1.6, 0.3, 3.35), (-1.6, 0.3, 3.35), "plaster", tone("#cfc8b8"))
    H.block(m, -1.2, 1.2, 4.0, 4.3, 3.25, 3.35, "lamp", tone("#fff2dc", 0.8), bottom=True, solid=False)
    _porch(m)


# --- wings, canopies, platforms --------------------------------------------------------------------------------

def _wings(m: H.Placed, left: float, right: float, deep: float) -> None:
    """Right: a higher pavilion and the wing of 1928 in the old style. Left and at the far right: plain blocks of the 1960s and 1970s."""
    a, b = MIDDLE + HALF, MIDDLE + HALF + TOWER
    at = H.Placed(m, 0, 0.15, 0, 180.0)
    H.wall(at, (a, -1.6, b, TOP + 1.1), [H.disc((a + b) / 2, TOP - 0.55, 0.55), H.opening((a + b) / 2, 0.0, 3.2, 3.0)], "concrete", WALL, reveal=0.25, bars=(3, 3), frame=FRAME)
    H.panel(at, H.disc((a + b) / 2, TOP - 0.55, 0.8).difference(H.disc((a + b) / 2, TOP - 0.55, 0.56)), -0.1, "stone", LIGHT, depth=0.1, solid=False)
    H.moulding(at, a, b, [(TOP - 1.5, TOP - 1.3, 0.12), (TOP + 0.95, TOP + 1.15, 0.12)], "stone", LIGHT, ends=False)
    for x in (a + 0.5, b - 0.5):
        _pilaster(at, x, 0.85, TOP - 0.75, cap=False)
        H.blocks(at, [(x - 0.55, x + 0.55, -0.25, 0.4, TOP - 0.75, TOP + 1.5), (x - 0.65, x + 0.65, -0.33, 0.48, TOP + 1.5, TOP + 1.7)], "stone", LIGHT)
    H.block(m, a, b, 0.4, DEEP, -1.6, TOP + 0.6, "concrete", WALL)
    c = b + 3.45 * round((right - 24.5 - b) / 3.45)
    edges = np.linspace(b, c, round((c - b) / 3.45) + 1)
    mids = (edges[:-1] + edges[1:]) / 2
    for wall, turned in ((m, False), (m.side(0, DEEP, 180.0), True)):
        side = -1 if turned else 1
        _bays(wall, *sorted((side * b, side * c)), (), [side * x for x in mids], doors=[side * x for x in mids[1::3]], edges=[side * x for x in edges[1:]], top=TOP - 0.3)
    H.wall(m.side(c, 0, 270.0), (0, -1.6, DEEP, TOP - 0.3), [], "concrete", WALL)
    H.block(m, b, c, 0.3, DEEP - 0.3, 0, TOP - 0.75, "roof_metal", tone("#7d8078"))
    H.plain_roof(m, b, c, 0.4, DEEP - 0.4, TOP - 0.72, 1.5, 0.0, colour=TILES, edge=TILES)
    for x0, x1, shade, top in ((left, MIDDLE - HALF, OCHRE, 8.7), (c, right, CREAM, 8.3)):
        n = max(2, round((x1 - x0) / 3.6))
        e = np.linspace(x0, x1, n + 1)
        mid = (e[:-1] + e[1:]) / 2
        wide = e[1] - e[0] - 0.75
        for wall, side in ((m, 1), (m.side(0, deep, 180.0), -1)):
            lower = [H.opening(side * x, 0.0 if i % 3 == 1 else 0.9, wide, 3.1 if i % 3 == 1 else 2.2) for i, x in enumerate(mid)]
            H.wall(wall, (*sorted((side * x0, side * x1))[:1], -1.6, sorted((side * x0, side * x1))[1], top), [H.opening(side * x, 5.0, wide, 2.1) for x in mid] + lower, "plaster", shade, reveal=0.3, bars=(4, 2), frame=tone("#70685a"))
            H.blocks(wall, [(side * x - 0.2, side * x + 0.2, -0.22, 0.0, -1.6, top - 0.3) for x in e], "concrete", CREAM)
            H.moulding(wall, *sorted((side * x0, side * x1)), [(3.9, 4.25, 0.16), (top - 0.3, top, 0.6)], "concrete", tone("#c1b594"), ends=False)
        for turn, x, y in ((270.0, x1, 0.0), (90.0, x0, deep)):
            H.wall(m.side(x, y, turn), (0, -1.6, deep, top), [], "plaster", shade)
        H.block(m, x0, x1, 0.02, deep - 0.02, top - 0.5, top - 0.02, "concrete", tone("#8d8a82"))
        H.block(m, (x0 + x1) / 2 - 5, (x0 + x1) / 2 + 3, 4, 8, top, top + 2.2, "facade", tone("#cfcdc4"))


def _canopy(m: H.Placed, x0: float, x1: float) -> None:
    """The light roof on iron columns along the front."""
    m.quad((x0, -3.3, 3.95), (x1, -3.3, 3.95), (x1, 0.0, 4.65), (x0, 0.0, 4.65), "roof_metal", tone("#8a8580"))
    m.quad((x0, 0.0, 4.57), (x1, 0.0, 4.57), (x1, -3.3, 3.87), (x0, -3.3, 3.87), "wood", tone("#7c8387"))
    H.blocks(m, [(x0, x1, -3.42, -3.28, 3.83, 4.0)], "painted_metal", IRON, bottom=True)
    n = max(2, round((x1 - x0) / 4.4))
    for x in np.linspace(x0 + 0.5, x1 - 0.5, n + 1):
        m.lathe((x, -2.95, -0.02), [(0.17, 0), (0.17, 0.12), (0.12, 0.2), (0.12, 0.95), (0.085, 1.05), (0.075, 3.55), (0.12, 3.65), (0.12, 3.8)], "painted_metal", IRON, segments=10)
        m.beam((x, -3.2, 3.62), (x, 0.0, 3.62), 0.06, 0.08, "painted_metal", IRON, solid=False)
        for k in np.arange(-3.0, -0.2, 0.6):
            m.beam((x, k, 3.62), (x, k + 0.3, 4.0 + 0.21 * (k + 3.6)), 0.035, 0.035, "painted_metal", IRON, solid=False)
            m.beam((x, k + 0.3, 4.0 + 0.21 * (k + 3.6)), (x, k + 0.6, 3.62), 0.035, 0.035, "painted_metal", IRON, solid=False)
    m.beam((x0, -2.95, 3.72), (x1, -2.95, 3.72), 0.06, 0.18, "painted_metal", IRON, solid=False)


def _walkway(m: H.Placed, start, end, z: float) -> None:
    """A covered way over the forecourt: grey steel posts, a flat glass roof."""
    at, length = H.between(m, start, end)
    n = max(2, round(length / 4.0))
    for x in np.linspace(0.2, length - 0.2, n + 1):
        for y in (0.2, 2.6):
            H.block(at, x - 0.08, x + 0.08, y - 0.08, y + 0.08, z - 0.3, z + 2.75, "painted_metal", tone("#8f9ea3"))
        at.beam((x, -0.1, z + 2.8), (x, 2.9, z + 2.95), 0.08, 0.14, "painted_metal", tone("#8f9ea3"), solid=False)
    for y in (-0.1, 2.9):
        at.beam((0, y, z + 2.85 + 0.04 * y), (length, y, z + 2.85 + 0.04 * y), 0.1, 0.16, "painted_metal", tone("#5f8494"), solid=False)
    at.quad((0, -0.1, z + 2.93), (length, -0.1, z + 2.93), (length, 2.9, z + 3.07), (0, 2.9, z + 3.07), "roof_metal", tone("#5b83a0"))
    at.quad((0, 2.9, z + 3.03), (length, 2.9, z + 3.03), (length, -0.1, z + 2.89), (0, -0.1, z + 2.89), "painted_metal", tone("#a9b6ba"))


def _platform(m: Mesh, shape: Polygon, z: float, cover: tuple[float, float], first: bool, keep: Polygon | None = None) -> None:
    """A platform with its white line and yellow strip, and a roof like open wings on riveted columns."""
    body = shape if keep is None else shape.union(keep).buffer(0)
    H.slab(m, body, z - 1.7, z, "concrete", tone("#b0aa9d"))
    ring = np.array(shape.minimum_rotated_rectangle.exterior.coords)[:4]
    a, b = (0, 1) if np.hypot(*(ring[1] - ring[0])) < np.hypot(*(ring[2] - ring[1])) else (1, 2)
    start, end = (ring[a] + ring[b]) / 2, (ring[(a + 2) % 4] + ring[(b + 2) % 4]) / 2
    at, length = H.between(m, start, end)
    # The middle line follows the platform, which bends a little
    x = np.linspace(2.0, length - 2.0, 60)
    middle, half = [], []
    for k in x:
        cut = LineString(at.world([(k, -30, 0), (k, 30, 0)])[:, :2]).intersection(shape)
        q = np.array([c for g in getattr(cut, "geoms", [cut]) for c in g.coords]) if not cut.is_empty else None
        y = at.local(*q.T)[:, 1] if q is not None and len(q) else np.array([0.0, 0.0])
        middle.append((y.min() + y.max()) / 2); half.append((y.max() - y.min()) / 2)
    middle, half = np.array(middle), np.array(half)
    for s in (-1, 1):
        if first and s < 0:
            continue
        for off, wide, shade in ((0.25, 0.10, tone("#e8e6dc")), (1.0, 0.30, tone("#c9a53a"))):
            y = middle + s * (half - off)
            for i in range(len(x) - 1):
                if min(half[i], half[i + 1]) > 1.2:
                    p, q = (x[i], y[i]), (x[i + 1], y[i + 1])
                    at.quad((p[0], p[1] - wide / 2, z + 0.012), (q[0], q[1] - wide / 2, z + 0.012), (q[0], q[1] + wide / 2, z + 0.012), (p[0], p[1] + wide / 2, z + 0.012), "concrete", shade, solid=False)
    lo, hi = cover[0] * length, cover[1] * length
    on = np.arange(lo, hi, 7.2)
    y, w = np.interp(on, x, middle), np.clip(np.interp(on, x, half), 0, 4.2)
    steel, red, roof = tone("#cfccc0"), tone("#5e241f"), tone("#93a08b")
    for i, k in enumerate(on):
        if w[i] < 1.3:
            continue
        for low, high, shade in ((0.0, 1.55, red), (1.55, 3.5, steel)):
            H.block(at, k - 0.15, k + 0.15, y[i] - 0.15, y[i] + 0.15, z + low, z + high, "painted_metal", shade)
        for s in (-1, 1):
            at.beam((k, y[i], z + 3.3), (k, y[i] + s * (w[i] + 0.3), z + 4.15), 0.12, 0.2, "painted_metal", steel, solid=False)
            at.beam((k, y[i] + s * 0.1, z + 2.7), (k, y[i] + s * w[i] * 0.55, z + 3.7), 0.09, 0.12, "painted_metal", steel, solid=False)
        if i + 1 < len(on) and w[i + 1] >= 1.3:
            n = on[i + 1]
            for s in (-1, 1):
                p = [(k, y[i], z + 3.62), (n, y[i + 1], z + 3.62), (n, y[i + 1] + s * (w[i + 1] + 0.45), z + 4.45), (k, y[i] + s * (w[i] + 0.45), z + 4.45)]
                q = [(a, b, c - 0.1) for a, b, c in p]
                p, q = (p, q[::-1]) if s > 0 else (p[::-1], q)
                at.quad(*p, "roof_metal", roof if not first else tone("#7d4a40"))
                at.quad(*q, "roof_metal", tone("#a8a89c"))
            H.block(at, k + 1.2, n - 1.2, y[i] - 0.06, y[i] + 0.06, z + 3.42, z + 3.5, "lamp", tone("#fff4e0", 0.8), bottom=True, solid=False)
            if i % 2 == 0:  # benches
                H.blocks(at, [(k + 1.6, k + 5.4, y[i] - 0.28, y[i] + 0.28, z + 0.38, z + 0.46)], "painted_metal", tone("#2f5fae"), bottom=True)
                H.blocks(at, [(k + j, k + j + 0.08, y[i] - 0.2, y[i] + 0.2, z, z + 0.4) for j in (1.8, 5.1)], "painted_metal", H.DARK)
            if i % 5 == 2:  # name boards that hang from the lamps
                H.blocks(at, [((k + n) / 2 + j - 0.02, (k + n) / 2 + j + 0.02, y[i] - 0.02, y[i] + 0.02, z + 3.0, z + 3.45) for j in (-0.9, 0.9)], "painted_metal", H.DARK, solid=False)
                for turn in (0.0, 180.0):
                    board = at.side((k + n) / 2, y[i] + (0.05 if turn else -0.05), turn)
                    H.block(board, -1.1, 1.1, 0.0, 0.05, z + 2.35, z + 3.05, "painted_metal", tone("#eceae2"), bottom=True, solid=False)
                    H.sign(board, "新竹", 0.0, 0.0, z + 2.52, 0.4, tone("#2b3a4a"), "hei", depth=0.01)


def _bridge(m: Mesh, way: dict, platforms: list[Polygon], z: float) -> None:
    """The covered footbridge over the tracks, with stairs down to every platform."""
    a, b = np.asarray(way["points"][0], float), np.asarray(way["points"][-1], float)
    at, length = H.between(m, a, b)
    deck, shade = z + 5.9, tone("#b8bcb6")
    H.block(at, -1.6, length + 1.6, -1.5, 1.5, deck - 0.45, deck, "concrete", tone("#a7a49b"), bottom=True)
    for y in (-1.5, 1.4):
        H.block(at, -1.6, length + 1.6, y, y + 0.1, deck, deck + 1.05, "painted_metal", shade, bottom=True)
        H.blocks(at, [(k, k + 0.1, y, y + 0.1, deck + 1.0, deck + 2.4) for k in np.arange(-1.6, length + 1.6, 1.8)], "painted_metal", shade)
    H.block(at, -2.0, length + 2.0, -1.9, 1.9, deck + 2.4, deck + 2.55, "roof_metal", tone("#7f8d86"), bottom=True)
    H.block(at, -1.0, length + 1.0, -0.05, 0.05, deck + 2.32, deck + 2.4, "lamp", tone("#fff4e0", 0.7), bottom=True, solid=False)
    line = LineString([a, b])
    for p in platforms:
        cut = line.intersection(p)
        middle = np.array(cut.centroid.coords[0]) if not cut.is_empty else np.array(p.exterior.interpolate(p.exterior.project(H.spot(*(a if p.distance(H.spot(*a)) < p.distance(H.spot(*b)) else b)))).coords[0])
        s = at.local(*middle)[0, 0]
        s = float(np.clip(s, 0.5, length - 0.5))
        count = int(np.ceil(5.9 / 0.165))
        run, rise = 0.30 * count, 5.9 / count
        steps = H.Placed(at, s, 1.5, 0, 0.0)  # climbs back towards the deck
        H.blocks(steps, [(-1.2, 1.2, -run + i * 0.30, -run + (i + 1.4) * 0.30, z + (i + 1) * rise - 0.3, z + (i + 1) * rise) for i in range(count)], "concrete", tone("#a7a49b"), bottom=True)
        for x in (-1.25, 1.25):
            H.railing(steps, [(x, -run, z), (x, 0.0, deck)], 1.05, shade, post=1.5, bars=3)
        for k in (0.35, 0.95):
            H.blocks(steps, [(x - 0.14, x + 0.14, -run * (1 - k) - 0.14, -run * (1 - k) + 0.14, z - 0.2, z + 5.9 * k - 0.05) for x in (-0.9, 0.9)], "painted_metal", shade)


def build(frame, ground, features) -> Mesh:
    mesh = Mesh()
    plot = _place(features)
    flat = plot.placed(Mesh(), 0.0)
    line = flat.world([(x, -5.0, 0) for x in np.linspace(-60, 60, 30)])
    level = float(np.median(ground(line[:, 0], line[:, 1])))
    m = plot.placed(mesh, level + STEP)
    w = plot.width / 2
    at = H.Placed(m, 0, FRONT, 0, 180.0)
    deep = max(DEEP, plot.depth - FRONT - 0.4)
    _old_building(H.Placed(m, MIDDLE, FRONT, 0, 180.0))
    _wings(at, -w, w, deep)
    a, b = MIDDLE - 3.5, MIDDLE + 3.5
    for x0, x1 in ((MIDDLE - HALF, a), (b, MIDDLE + HALF + TOWER + 34.5)):
        x1 = min(x1, w - 20.0)
        _canopy(at, x0, x1)
        H.block(at, x0, x1, -3.5, 0.0, -1.4, 0.0, "stone", tone("#a39d92"))
        H.stairs(at, x0, x1, -3.5, -STEP, 0.0, "stone", tone("#a39d92"), run=0.36, rise=0.15)
        for x in np.arange(x0 + 6, x1 - 3, 9.0):  # planters
            H.block(at, x - 1.0, x + 1.0, -4.9, -4.1, -STEP - 0.2, 0.25, "stone", LIGHT)
            H.block(at, x - 0.85, x + 0.85, -4.75, -4.25, 0.25, 0.75, "grass", tone("#4f6b35", 0.5), solid=False)
    _walkway(m, (-20.0, -9.0), (-w + 3, -12.0), -STEP)
    _walkway(m, (30.0, -9.0), (w - 4, -19.0), -STEP)
    platforms = _platforms(features, plot)
    z = level + STEP
    for i, shape in enumerate(platforms):
        behind = None
        if i == 0:  # the floor runs on from the building to the first platform
            behind = _between_walls(m, shape, w)
        _platform(mesh, shape, z, (0.18, 0.86) if i == 0 else (0.12, 0.90), i == 0, behind)
    way = _footbridge(features, plot)
    if way and platforms:
        _bridge(mesh, way, platforms, z)
    return mesh


def _between_walls(m: H.Placed, platform: Polygon, w: float) -> Polygon:
    """The floor between the back of the building and the far edge of the first platform."""
    x = np.linspace(-w, w, 40)
    rows = []
    for k in x:
        cut = LineString(m.world([(k, 0, 0), (k, 60, 0)])[:, :2]).intersection(platform)
        if not cut.is_empty:
            q = np.array([c for g in getattr(cut, "geoms", [cut]) for c in g.coords])
            rows.append((k, float(m.local(*q.T)[:, 1].max())))
    ring = [(rows[0][0], FRONT + DEEP - 0.1), (rows[-1][0], FRONT + DEEP - 0.1), *rows[::-1]]
    return Polygon(m.world([(x, y, 0) for x, y in ring])[:, :2]).buffer(0)
