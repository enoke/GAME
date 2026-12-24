"""Zhudong Station of 1947: a long low house with white walls and red-brown tiles, a porch of washed stone with a big name board, and a square before it.

The map gives the outline, the square and the platforms. How the front divides was read from photos, with the
measured width of 29.7 m as the scale. Heights are estimates from the same photos.
"""

from __future__ import annotations

import numpy as np
from shapely.geometry import Polygon, box
from shapely.ops import unary_union

from ..mesh import Mesh
from . import _county_south as S
from . import _hsinchu_parts as H
from ._hsinchu_parts import tone

NAME = "竹東車站"
POSITION = (24.73824, 121.09469)
VIEW = ((24.73795, 121.09440), (24.73824, 121.09469))
FLOODLIGHT = 0.15
SOURCES = [
    H.OSM,
    {"source": "竹東車站：1947 年啟用、磚木結構單層、洗石子與馬賽克小口磚", "license": "facts only", "credit": "食尚玩家", "url": "https://supertaste.tvbs.com.tw/esg/352242"},
    {"source": "Zhudong railway station (opened 15 November 1947)", "license": "facts only", "credit": "Wikipedia contributors", "url": "https://en.wikipedia.org/wiki/Zhudong_railway_station"},
    {"source": "竹東車站正面照片（比例與顏色，只供觀看）", "license": "facts only", "credit": "卡卡愛旅行、Brian", "url": "https://supertaste.tvbs.com.tw/"},
]
OUTLINE = [(24.738302, 121.094546), (24.738104, 121.094739), (24.738187, 121.094846), (24.738381, 121.094649)]
FACING = 228.0
RISE = 0.92  # six steps from the square to the floor
WALL, TILES, FRAME, BASE = tone("#d9d6ca"), tone("#4f3336"), tone("#5e2b28"), tone("#8f8779")
WASHED, STEP = tone("#978c79"), tone("#b9b6ad")
BLUE, WHITE = tone("#2c4183", 0.85), tone("#eceae4", 0.95)
RED_PAINT, GREEN_PAINT = tone("#7a5152"), tone("#6f7d73")
claim = H.Claim()


def _place(frame, features) -> H.Plot:
    x, y = frame.to_local(*POSITION)
    near = next((f for f in features if f["kind"] == "building" and f["shape"] == "area" and f["type"] == "train_station" and np.hypot(*(np.mean(np.asarray(f["points"], float)[:, :2], 0) - (x, y))) < 40), None)
    return H.plot(np.asarray(near["points"], float)[:, :2] if near else S.ring(frame, OUTLINE), FACING)


def _square(ground, plot: H.Plot) -> float:
    line = S.area(plot, -10, 10, -14, -7)
    return float(np.median(ground(line[:, 0], line[:, 1])))


def site(frame, ground, features) -> list[dict]:
    plot = _place(frame, features)
    low = _square(ground, plot)
    claim.set(Polygon(plot.ring(0.5)))
    found = []
    platforms = S.platforms(features, plot)
    if platforms:  # the bed of the tracks lies below the platforms, which are level with the floor
        yard = unary_union([p.buffer(3.0, join_style="mitre") for p in platforms]).convex_hull
        found += [{"ring": np.array(p.exterior.coords)[:, :2].tolist(), "height": low + RISE - 0.95, "fade": 8.0} for p in H.parts(yard)]
    return found + [{"ring": S.area(plot, -18, 18, -30, -3.9).tolist(), "height": low, "fade": 6.0}, {"ring": S.area(plot, -15.5, 15.5, -1.8, plot.depth).tolist(), "height": low + RISE - 0.15, "fade": 0.0}]


def replaces(feature: dict) -> bool:
    return claim.holds(feature)


def _porch(m) -> None:
    """The entrance: square piers of washed stone, a beam with a zigzag relief, the boards on top."""
    for x in (-4.35, -0.35):
        H.block(m, x - 0.34, x + 0.34, -0.7, 0.0, 0.0, 3.0, "stone", WASHED)
        H.block(m, x - 0.40, x + 0.40, -0.76, 0.06, 0.0, 0.45, "stone", BASE)
    H.block(m, -4.9, 0.2, -0.85, 3.4, 3.0, 3.75, "stone", WASHED, bottom=True)
    for z, t in ((3.02, 0.10), (3.62, 0.12)):
        H.block(m, -4.95, 0.25, -0.92, -0.85, z, z + t, "stone", tone("#a89d89"), bottom=True, solid=False)
    zigzag = [(-4.7 + 0.27 * i, 3.18 + (0.36 if i % 2 else 0.0)) for i in range(18)]
    for p, q in zip(zigzag, zigzag[1:]):
        m.beam((p[0], -0.88, p[1]), (q[0], -0.88, q[1]), 0.07, 0.06, "stone", tone("#b7ad9a"), solid=False)
    H.block(m, -4.7, 0.0, -0.75, 1.4, 3.75, 5.05, "stone", tone("#6f685c"))
    # 歡迎光臨 below, the name of the station with the wheel of the railway above
    H.block(m, -4.1, -0.7, -0.84, -0.75, 3.95, 4.72, "painted_metal", WHITE, bottom=True, solid=False)
    S.letters(m, "歡迎光臨", -2.4, -0.85, 4.24, 0.38, tone("#c4502c", 0.9), width=2.2)
    S.letters(m, "Welcome to Zhudong Station", -2.4, -0.85, 4.03, 0.13, tone("#c4502c", 0.9))
    H.block(m, -4.75, 0.05, -0.98, -0.74, 4.85, 6.15, "painted_metal", WHITE, bottom=True)
    S.letters(m, "竹東車站", -1.75, -0.99, 5.36, 0.62, BLUE, width=3.0)
    S.letters(m, "Zhudong Station", -1.75, -0.99, 4.99, 0.24, BLUE)
    wheel = H.disc(-4.05, 5.52, 0.44, 24).difference(H.disc(-4.05, 5.52, 0.34, 24))
    bars = unary_union([box(-4.08, 5.12, -4.02, 5.92), box(-4.36, 5.60, -3.74, 5.67), box(-4.30, 5.36, -3.80, 5.43), box(-4.22, 5.20, -3.88, 5.26)])
    H.panel(m, wheel.union(bars), -0.99, "painted_metal", BLUE, solid=False)
    H.block(m, -2.42, -2.36, 0.3, 0.36, 5.05, 8.0, "painted_metal", S.STEEL)
    H.panel(m, box(-3.6, 2.35, -1.1, 2.75), 2.55, "lamp", tone("#fff0d6", 0.85), solid=False)


def _house(m, w: float, d: float) -> None:
    a, b = -w / 2, w / 2
    left, hall, right = -4.9, 0.2, 9.2  # rooms of the staff, passage, waiting hall; then the open way out
    rear = d - 0.6
    bars, look = (4, 3), dict(frame=FRAME, reveal=0.12)
    H.block(m, a - 0.6, b + 0.6, -4.6, d, -1.6, 0.0, "stone", tone("#a9a79e"))
    # Staff rooms: white wall, base of washed stone, tall windows with dark red frames, one red door
    windows = [H.opening(x, 0.95, 1.5, 1.95) for x in (-3.4, 3.4)] + [H.opening(-0.1, 0.0, 1.5, 2.9)]
    S.room(m, a, left, 1.4, rear, 0.0, 3.55, "plaster", WALL, {"front": windows, "left": [H.opening(x, 0.95, 1.5, 1.95) for x in (-3.0, 0.0, 3.0)], "back": [H.opening(x, 0.95, 1.5, 1.95) for x in (-3.2, 0.0, 3.2)]}, bars=bars, **look)
    span = left - a
    H.blocks(m, [(a - 0.05, a + span / 2 - 0.85, 1.32, 1.4, 0, 0.75), (a + span / 2 + 0.65, left, 1.32, 1.4, 0, 0.75), (a - 0.05, a, 1.4, rear, 0, 0.75)], "stone", BASE)
    for x in (a + span / 2 - 3.4, a + span / 2 + 3.4):
        H.block(m, x - 0.9, x + 0.9, 1.22, 1.4, 0.83, 0.95, "stone", BASE, bottom=True, solid=False)
    H.blocks(m, [(a + 2.55, a + 3.35, 0.95, 1.35, 2.95, 3.4), (a + 3.1, a + 4.0, 0.9, 1.35, 0.35, 1.05)], "painted_metal", tone("#d6d6cf"), bottom=True)  # air conditioners
    # Passage from the porch to the trains, with doors of dark red wood that stand open
    H.block(m, left, hall, 0.0, d, 0.0, 0.015, "stone", tone("#a39d90"), solid=False)
    H.block(m, left, hall, 3.2, rear, 3.3, 3.42, "plaster", tone("#cfcbbd"), bottom=True)
    H.block(m, left - 0.02, left + 0.1, 1.4, rear, 0.0, 3.5, "plaster", WALL)
    H.block(m, hall - 0.1, hall + 0.02, 6.4, rear, 0.0, 3.5, "plaster", WALL)
    for y in (3.2, rear - 0.12):
        H.blocks(m, [(left, left + 0.85, y, y + 0.12, 0, 3.4), (hall - 0.85, hall, y, y + 0.12, 0, 3.4), (left, hall, y, y + 0.12, 2.75, 3.4)], "plaster", WALL, bottom=True)
        H.blocks(m, [(left + 0.85, left + 0.95, y - 0.02, y + 0.1, 0, 2.75), (hall - 0.95, hall - 0.85, y - 0.02, y + 0.1, 0, 2.75), (left + 0.85, hall - 0.85, y - 0.02, y + 0.1, 2.2, 2.3)], "wood", FRAME, bottom=True, solid=False)
    for x in (left + 0.95, hall - 1.0):
        H.block(m, x, x + 0.05, 2.35, 3.2, 0.02, 2.18, "wood", FRAME)
        H.block(m, x - 0.005, x + 0.055, 2.45, 3.1, 1.0, 2.0, "glass", S.GLASS, solid=False)
    for x in (-3.6, -1.1):
        H.block(m, x - 0.6, x + 0.6, 5.6, 5.8, 3.22, 3.3, "lamp", tone("#fff2dc", 0.9), bottom=True, solid=False)
    # Waiting hall behind the open porch
    wide = right - hall
    windows = [H.opening(x, 0.95, 1.9, 1.95) for x in (-2.7, 0.6)]
    S.room(m, hall, right, 3.2, rear, 0.0, 3.55, "plaster", WALL, {"front": windows, "back": [H.opening(x, 0.95, 1.8, 1.95) for x in (-2.8, 0.0, 2.8)], "right": [H.opening(x, 0.95, 1.6, 1.95) for x in (-2.2, 2.0)]}, bars=(4, 3), **look)
    H.block(m, hall, right, 3.1, 3.2, 0.0, 0.8, "stone", BASE)
    H.block(m, hall + wide / 2 + 2.2, hall + wide / 2 + 2.85, 3.06, 3.2, 0.95, 2.75, "painted_metal", tone("#3d2a26"), bottom=True, solid=False)
    H.block(m, right - 1.4, right - 0.2, 2.75, 3.05, 0.42, 0.48, "wood", tone("#7a5a3e"), bottom=True)
    # Porch with round columns, and the way out on the right with a low gate
    for x in (4.6, 9.4, b - 0.35):
        H.column(m, x, 0.35, 0.0, 3.05, 0.27, "stone", WASHED, segments=14)
        m.lathe((x, 0.35, 0.0), [(0.36, 0.0), (0.36, 0.42), (0.28, 0.5)], "stone", BASE, segments=14)
    for y in (5.0, 9.4):
        H.block(m, b - 0.55, b - 0.2, y - 0.17, y + 0.17, 0, 3.05, "stone", WASHED)
    H.blocks(m, [(hall, b, 0.15, 0.5, 3.05, 3.3), (b - 0.5, b - 0.2, 0.5, rear, 3.05, 3.3)], "plaster", WALL, bottom=True)
    H.railing(m, [(right, rear - 1.0, 0), (right + 1.8, rear - 1.0, 0)], 1.05, S.STEEL, 0.9, 4)
    H.railing(m, [(b - 1.6, rear - 1.0, 0), (b - 0.3, rear - 1.0, 0)], 1.05, S.STEEL, 0.9, 4)
    # Roofs: one long hipped roof, and a lower one over the porch and the way out
    soffit = ("wood", tone("#cbc6b8"))
    S_edge = tone("#e0ddd3")
    H.plain_roof(m, a - 0.75, right + 0.75, 0.75, d + 0.3, 3.75, 2.55, 5.2, colour=TILES, edge=S_edge, soffit=soffit)
    _lean(m, hall - 0.1, b + 0.7, -0.55, 4.2, 3.46, 1.25, S_edge)
    H.plain_roof(m, right - 2.0, b + 0.7, 2.0, d + 0.3, 3.5, 1.6, 3.0, colour=TILES, edge=S_edge, soffit=soffit)
    top = 3.75 + 2.55
    H.block(m, a + 4.6, right - 4.6, d / 2 + 0.40, d / 2 + 0.66, top - 0.12, top + 0.14, "roof_tiles", tone("#5f3733"))
    for y in (0.72, d + 0.32):
        S.rail(m, [(a - 0.75, y, 3.62), (right + 0.75, y, 3.62)], 0.06, S_edge, 6)


def _lean(m, x0: float, x1: float, y0: float, y1: float, z: float, rise: float, edge) -> None:
    """The roof of the porch, hipped at its right end."""
    run = float(np.hypot(y1 - y0, rise))
    reach = y1 - y0
    m.add([(x0, y0, z), (x1, y0, z), (x1 - reach, y1, z + rise), (x0, y1, z + rise)], [[0, 1, 2], [0, 2, 3]], "roof_tiles", TILES, uv=[[0, 0], [x1 - x0, 0], [x1 - x0 - reach, run], [0, run]])
    m.add([(x1, y0, z), (x1, y1, z), (x1 - reach, y1, z + rise)], [[0, 1, 2]], "roof_tiles", TILES, uv=[[0, 0], [reach, 0], [reach, run]])
    H.blocks(m, [(x0, x1, y0, y1, z - 0.16, z - 0.01)], "plaster", edge, bottom=True)
    S.rail(m, [(x0, y0 - 0.04, z - 0.02), (x1, y0 - 0.04, z - 0.02)], 0.06, edge, 6)


def _terrace(m, w: float) -> None:
    """Six broad steps with hand rails, beds with a blue rim, white vases beside the entrance."""
    a, b = -w / 2 - 0.6, w / 2 + 0.6
    foot = H.stairs(m, a, b, -4.6, -RISE, 0.0, "stone", STEP, run=0.36, rise=0.155)
    for x in (-10.8, -6.2, 3.6, 8.4):
        for h in (0.5, 0.9):
            S.rail(m, [(x, foot - 0.1, -RISE + h), (x, -4.6, h), (x, -4.0, h)], 0.028, S.STEEL, 6)
        for y, z in ((foot + 0.1, -RISE), (-4.55, 0.0)):
            S.rail(m, [(x, y, z - 0.05), (x, y, z + 0.9)], 0.028, S.STEEL, 6)
    H.block(m, -11.4, -7.6, -2.2, -1.2, 0.0, 0.32, "stone", tone("#4a86a8", 0.75))
    H.block(m, -11.3, -7.7, -2.1, -1.3, 0.32, 1.0, "grass", tone("#4f7038"), solid=False)
    H.block(m, a + 0.3, a + 2.4, -4.2, -2.6, 0.0, 0.4, "stone", tone("#a9a79e"))
    for x in (-5.3, 0.45):
        m.lathe((x, -1.5, 0.0), [(0.26, 0.0), (0.26, 0.1), (0.1, 0.3), (0.12, 0.45), (0.34, 0.65), (0.42, 1.0), (0.36, 1.02), (0.0, 0.95)], "plaster", WHITE, segments=14)
        m.lathe((x, -1.5, 0.95), [(0.33, 0.0), (0.42, 0.22), (0.26, 0.45), (0.0, 0.52)], "grass", tone("#9a9a3c"), segments=8, solid=False)


def _paint(mesh: Mesh, ground, plot: H.Plot, square: Polygon) -> None:
    """The square: concrete with worn green and red paint, joints, and cars' lines."""
    S.paving(mesh, ground, square, "concrete", GREEN_PAINT, 0.03, 4.0)
    for x0, x1, y0, y1 in ((-9.5, 2.5, -14.0, -6.9), (-4.0, 9.5, -22.5, -14.4)):
        S.paving(mesh, ground, Polygon(S.area(plot, x0, x1, y0, y1)).intersection(square), "concrete", RED_PAINT, 0.036, 4.0)
    lines = unary_union([Polygon(S.area(plot, x - 0.025, x + 0.025, -40, -6.8)) for x in np.arange(-15, 16, 5)] + [Polygon(S.area(plot, -18, 18, y - 0.025, y + 0.025)) for y in np.arange(-36, -7, 5)])
    S.paving(mesh, ground, lines.intersection(square), "concrete", tone("#6b6f69"), 0.041, 6.0)


def build(frame, ground, features) -> Mesh:
    mesh = Mesh()
    plot = _place(frame, features)
    m = plot.placed(mesh, _square(ground, plot) + RISE)
    _house(m, plot.width, plot.depth)
    _porch(m)
    _terrace(m, plot.width)
    found = S.platforms(features, plot)
    for shape in found:
        S.platform(mesh, shape, float(m.origin[2]) - 0.01, FACING - 90, "竹東", "Zhudong", boards=(-38.0, 38.0))
    if found:
        S.canopy(m, -30.0, -8.0, plot.depth + 0.5, plot.depth + 4.6, 3.5, tone("#8f9a98"))
        S.canopy(m, -8.0, 14.0, plot.depth + 0.5, plot.depth + 4.6, 3.5, tone("#8f9a98"))
    if len(found) > 1:
        line = np.array(m.local(*np.asarray(found[1].minimum_rotated_rectangle.exterior.coords)[:4].T))
        S.canopy(m, -30.0, 30.0, line[:, 1].min() + 0.6, line[:, 1].max() - 0.6, 3.7, tone("#8f9a98"))
    square = Polygon(S.area(plot, -17, 15, -34, -6.75))
    _paint(mesh, ground, plot, square)
    return mesh


def trees(frame, features) -> list[dict]:
    """Big trees on the left edge of the square, a palm and dark conifers behind the right end."""
    m = _place(frame, features).placed(Mesh(), 0.0)
    return H.plants(m, "broadleaf", [(-18.5, -9.0), (-19.0, -15.0)], 9.5) + H.plants(m, "royal_palm", [(18.5, 3.5)], 9.0) + H.plants(m, "cedar", [(21.0, 6.0), (23.5, 4.0)], 7.5)
