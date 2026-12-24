"""Hsinchu Park at its lake: the Glass Museum of 1936, the lake with its zigzag bridge, and the timber teahouse on the shore.

The museum, the lake and the bridge are on the map. The teahouse is only a point there, so its size and
direction are estimated from photos, as are all heights.
"""

from __future__ import annotations

import numpy as np
from shapely.geometry import LineString, Polygon

from ..mesh import Mesh
from . import _hsinchu_parts as H
from ._hsinchu_parts import tone

NAME = "新竹公園（玻璃工藝博物館、麗池、湖畔料亭）"
POSITION = (24.80145, 120.97815)
SOURCES = [
    H.OSM,
    {"source": "維基百科：新竹市立玻璃工藝博物館（1936 年自治會館、磚造二層）", "license": "facts only", "credit": "Wikipedia contributors", "url": "https://zh.wikipedia.org/wiki/新竹市立玻璃工藝博物館"},
    {"source": "Photos in Category:Glass Museum of Hsinchu City, Category:Lichi Lake, Category:Lakeside Ryōtei in Hsinchu Park (proportions and colours, looked at only)", "license": "facts only", "credit": "Wikimedia Commons", "url": "https://commons.wikimedia.org/wiki/Category:Hsinchu_Park"},
]
MUSEUM, LAKE, BRIDGE, TEAHOUSE = "玻璃工藝博物館", "麗池", "九曲橋", "湖畔料亭"
FACING = 238.0  # front of the museum, towards the stepped square
SHORE = 306.0  # the teahouse looks at the lake
EAVE, STOREY = 8.7, 4.5
BROWN, CREAM, SLATE, FRAME = tone("#75604f", 0.6), tone("#dccfa6"), tone("#4d5356"), tone("#3a3f3d")
TIMBER, DARK_WOOD, WATER = tone("#5a3527"), tone("#3a2a22"), (0.045, 0.062, 0.030)
LOW, DEPTH = 1.25, 1.2  # water below the shore, bed below the water
LAWN = 5.0  # strip around the lake that is part of the model; the terrain dips up to four metres beside the pit
claim = H.Claim()


def _museum(features) -> H.Plot:
    return H.plot(H.named(features, MUSEUM)["points"], FACING)


def _lake(features) -> Polygon:
    return Polygon(H.named(features, LAKE, ("natural",))["points"]).buffer(0)


def _bridge_line(features) -> LineString:
    return LineString(max((f for f in features if f["kind"] == "highway" and f["shape"] == "line" and f["tags"].get("name") == BRIDGE), key=lambda f: len(f["points"]))["points"])


def _teahouse(features) -> H.Plot:
    x, y = next(f for f in features if f["tags"].get("name") == TEAHOUSE)["points"][0]
    a = np.radians(SHORE)
    return H.Plot(float(x + 4.5 * np.sin(a)), float(y + 4.5 * np.cos(a)), SHORE, 25.0, 13.0)


def _shore(ground, lake: Polygon) -> float:
    """Height of the banks: the usual ground a few metres outside of the lake."""
    line = np.array(lake.buffer(5.0).exterior.segmentize(4.0).coords)[:, :2]
    return float(np.quantile(ground(line[:, 0], line[:, 1]), 0.35))


def _front_level(ground, plot: H.Plot) -> float:
    p = plot.placed(Mesh(), 0.0).world([(x, y, 0) for x in np.linspace(0, 18, 7) for y in (-11, -12)])
    return float(np.median(ground(p[:, 0], p[:, 1])))


def site(frame, ground, features) -> list[dict]:
    plot, tea, lake = _museum(features), _teahouse(features), _lake(features)
    claim.set(plot.ring(1.0), tea.ring(2.0))
    flat = plot.placed(Mesh(), 0.0)
    w = plot.width / 2
    ring = lambda place, rows: place.world([(x, y, 0) for x, y in rows])[:, :2].tolist()
    corners = lambda shape: np.array(H.parts(shape)[0].exterior.coords)[:, :2].tolist()
    shore = _shore(ground, lake)
    level = _front_level(ground, plot)
    return [{"ring": ring(flat, [(-w - 1, -13), (w + 1, -13), (w + 1, 20), (-w - 1, 20)]), "height": level, "fade": 5.0},
            {"ring": ring(flat, [(-6.4, -6.6), (19.4, -6.6), (19.4, 3), (-6.4, 3)]), "height": level - 1.2, "fade": 0.0},
            {"ring": tea.ring(1.0).tolist(), "height": H.levels(ground, tea.ring())[0], "fade": 3.0},
            {"ring": corners(lake.buffer(LAWN + 0.6)), "height": shore, "fade": 4.0},
            {"ring": corners(lake.buffer(1.0)), "height": shore - LOW - DEPTH, "fade": 0.0}]


def replaces(feature: dict) -> bool:
    return feature["tags"].get("name") in (MUSEUM, BRIDGE) or claim.holds(feature)


def trees(frame, features) -> list[dict]:
    flat, tea = _museum(features).placed(Mesh(), 0.0), _teahouse(features).placed(Mesh(), 0.0)
    rows = H.plants(flat, "royal_palm", [(-3.0, -2.6), (-4.4, -3.4), (-1.6, -3.6), (-5.6, -2.4)], 14.0)
    rows += H.plants(flat, "pine", [(-17.0, -8.0)], 9.0) + H.plants(flat, "shrub", [(17.5, -1.6), (19.5, -1.8), (15.6, -1.5)], 2.6)
    rows += H.plants(tea, "banyan", [(-16.0, 4.0), (15.5, 5.0), (6.0, 17.0)], 11.0) + H.plants(tea, "cherry", [(-9.0, -7.5), (11.0, -7.0)], 4.5)
    lake = _lake(features)
    line, road = lake.buffer(4.2).exterior, _bridge_line(features).buffer(9.0)
    kinds = ("broadleaf", "banyan", "broadleaf", "cherry", "shrub")
    for i, s in enumerate(np.arange(8.0, line.length, 13.0)):
        p = line.interpolate(s)
        if not road.contains(p) and p.distance(H.spot(*tea.world([(0, 0, 0)])[0, :2])) > 18:
            kind = kinds[i % len(kinds)]
            rows.append({"species": kind, "x": p.x, "y": p.y, "height": {"broadleaf": 7.5, "banyan": 9.0, "cherry": 4.5, "shrub": 1.8}[kind]})
    return rows


# --- glass museum ----------------------------------------------------------------------------------------------

def _museum_wall(m, x0: float, x1: float, pairs, lower: str = "tall", low: float = -4.0) -> None:
    """Brown brick below, cream plaster above, tall windows with dark frames in pairs."""
    x0, x1 = sorted((x0, x1))
    upper = [H.opening(x + s * 0.75, STOREY + 0.75, 0.95, 2.5) for x in pairs for s in (-1, 1)]
    ground = [H.opening(x + s * 0.75, 0.95, 0.95, 2.5) for x in pairs for s in (-1, 1)] if lower == "tall" else [H.opening(x + s * 0.8, z, 1.1, 0.75) for x in pairs for s in (-1, 1) for z in (1.0, 2.4)]
    H.wall(m, (x0, low, x1, STOREY), ground, "brick", BROWN, reveal=0.2, bars=(2, 4) if lower == "tall" else (2, 1), frame=FRAME)
    H.wall(m, (x0, STOREY, x1, EAVE), upper, "plaster", CREAM, reveal=0.2, bars=(2, 4), frame=FRAME)
    H.moulding(m, x0, x1, [(low, 0.45, 0.06), (STOREY - 0.14, STOREY + 0.08, 0.05)], "stone", tone("#8f867a"), ends=False)
    H.moulding(m, x0, x1, [(EAVE - 0.95, EAVE - 0.82, 0.05)], "plaster", tone("#8a8468"), ends=False)


def _museum_house(m: H.Placed, plot: H.Plot, features) -> None:
    """Two wings that meet at the entrance. Their corners come from the outline on the map."""
    w, d = plot.width / 2, plot.depth
    p = m.local(*np.asarray(H.named(features, MUSEUM)["points"], float)[:-1].T)
    corner = p[np.argmin(np.hypot(p[:, 0] - 1.0, p[:, 1] - 26.0))]  # where both wings meet at the back
    x, y = float(corner[0]), float(corner[1])
    bay = -w + 8.5
    H.block(m, -w + 0.05, w - 0.05, 0.6, y - 0.05, -4.0, 0.05, "stone", tone("#8f867a"))
    # Front: a projecting wing on the left, the middle, and the part behind the porch a step further back
    spread = lambda a, b, step=3.6: np.linspace(a, b, max(1, round((b - a) / step)) * 2 + 1)[1::2]
    _museum_wall(m.side(0, -1.2, 0.0), -w, bay, spread(-w, bay))
    _museum_wall(m, bay, 7.4, spread(bay, 7.4), "small")
    _museum_wall(m.side(0, 1.0, 0.0), 7.4, w, spread(7.4, w), "small")
    for at, length in ((m.side(bay, -1.2, 270.0), 1.2), (m.side(7.4, 0.0, 270.0), 1.0)):
        H.wall(at, (0, -4.0, length, STOREY), [], "brick", BROWN)
        H.wall(at, (0, STOREY, length, EAVE), [], "plaster", CREAM)
    for at, length in ((m.side(w, 1.0, 270.0), d - 1.0), (m.side(w, d, 180.0), w - x), (m.side(x, d, 90.0), d - y), (m.side(x, y, 180.0), x + w), (m.side(-w, y, 90.0), y + 1.2)):
        _museum_wall(at, 0.0, length, spread(0.0, length))
    H.joined_roof(m, [(x - 0.7, w + 0.7, 0.3, d + 0.7), (-w - 0.7, 8.1, -0.7, y + 0.7), (-w - 0.7, bay + 0.7, -1.9, y + 0.7)], EAVE + 0.05, 0.27, colour=SLATE, edge=tone("#7a7460"), soffit=("wood", tone("#8a7a5c")))
    _porch(m)


def _porch(m: H.Placed) -> None:
    """The wide flat roof before the doors, on brick piers with corbels."""
    a, b, out = 3.6, 14.4, 6.6
    H.block(m, a - 1.2, b + 1.2, -out - 0.9, 1.0, 4.05, 4.35, "concrete", tone("#8f7f62"), bottom=True)
    H.block(m, a - 1.0, b + 1.0, -out - 0.7, 1.0, 4.35, 4.42, "roof_tiles", tone("#55604a"))
    H.blocks(m, [(a - 0.3, b + 0.3, -out + 0.1, -out + 0.6, 3.45, 4.05), (a - 0.25, a + 0.25, -out + 0.3, 1.0, 3.45, 4.05), (b - 0.25, b + 0.25, -out + 0.3, 1.0, 3.45, 4.05)], "brick", BROWN, bottom=True)
    for x in (a, b):
        for y in (-out + 0.35, -out / 2 + 0.6):
            H.block(m, x - 0.55, x + 0.55, y - 0.55, y + 0.55, 0.0, 1.0, "stone", tone("#8f867a"))
            H.block(m, x - 0.45, x + 0.45, y - 0.45, y + 0.45, 1.0, 3.45, "brick", BROWN)
            H.blocks(m, [(x - 0.45 - k * 0.14, x + 0.45 + k * 0.14, y - 0.45 - k * 0.14, y + 0.45 + k * 0.14, 3.05 + k * 0.2, 3.25 + k * 0.2) for k in (1, 2, 3)], "stone", tone("#8f7f62"), bottom=True)
    H.block(m, a - 1.0, b + 1.0, -out - 0.6, 1.0, -1.0, 0.06, "stone", tone("#a89f8d"))
    at = m.side(0, 0.96, 0.0)
    H.wall(at, (a + 0.3, 0.05, b - 0.3, 3.45), [H.opening((a + b) / 2, 0.06, 5.0, 2.9)], "brick", tone("#6a5646", 0.6), reveal=0.1, bars=(6, 3), frame=tone("#6a5236"))
    H.block(m, (a + b) / 2 - 2.6, (a + b) / 2 + 2.6, -out - 0.94, -out - 0.9, 4.0, 4.4, "painted_metal", tone("#3a332b"), bottom=True, solid=False)
    H.sign(m, "新竹市玻璃工藝博物館", (a + b) / 2, -out - 0.94, 4.06, 0.30, tone("#e6dcc0"))
    H.block(m, (a + b) / 2 - 1.2, (a + b) / 2 + 1.2, -3.2, -2.9, 3.98, 4.05, "lamp", tone("#ffe9c4", 0.8), bottom=True, solid=False)
    # Brick paving with darker strips
    H.block(m, -8.0, 21.0, -9.0, 0.6, -1.0, 0.045, "brick", tone("#a87c6c", 0.6))
    H.blocks(m, [(x - 0.25, x + 0.25, -9.0, 0.6, 0.0, 0.055) for x in (-3.0, 3.0, 9.0, 15.0, 20.0)], "stone", tone("#8a7f6d"), solid=False)


# --- lake and bridge -------------------------------------------------------------------------------------------

def _water(m: Mesh, lake: Polygon, shore: float) -> None:
    H.flat(m, lake, shore - LOW, "glass", WATER, solid=False)
    H.slab(m, lake.buffer(0.5).difference(lake), shore - LOW - DEPTH - 0.8, shore + 0.12, "stone_blocks", tone("#948b7c"))
    # A strip of lawn covers the ground that was dug away behind the wall
    H.slab(m, lake.buffer(LAWN).difference(lake.buffer(0.5)), shore - 1.2, shore + 0.07, "grass", tone("#5c7340", 0.55))
    # A small house for the ducks on a raft
    c = np.array(lake.representative_point().coords[0])
    at = H.Placed(m, *c, shore - LOW, 200.0)
    H.block(at, -1.6, 1.6, -1.2, 1.2, -0.1, 0.12, "wood", DARK_WOOD, bottom=True, solid=False)
    H.block(at, -0.9, 0.9, -0.6, 0.6, 0.12, 0.8, "wood", TIMBER, solid=False)
    for x in (-0.95, 0.95):
        for y in (-0.65, 0.65):
            H.block(at, x - 0.05, x + 0.05, y - 0.05, y + 0.05, 0.1, 1.5, "wood", TIMBER, solid=False)
    H.plain_roof(at, -1.3, 1.3, -0.95, 0.95, 1.5, 0.45, 0.0, colour=DARK_WOOD, edge=DARK_WOOD)


def _zigzag(m: Mesh, ground, line: LineString, shore: float) -> None:
    """A concrete deck on round piers with timber railings and two roofed places to rest."""
    ends = [float(ground(np.array([p[0]]), np.array([p[1]]))[0]) + 0.05 for p in (line.coords[0], line.coords[-1])]
    deck = max(shore + 0.55, *ends)
    ramp = min(9.0, line.length / 4)
    height = lambda s: np.interp(s, [0, ramp, line.length - ramp, line.length], [ends[0], deck, deck, ends[1]])
    at_ends = np.r_[0, np.cumsum(np.hypot(*np.diff(np.array(line.coords), axis=0).T))]
    half, green = 1.25, tone("#8fa596")
    for a, b, s0 in zip(line.coords, line.coords[1:], at_ends):
        at, length = H.between(m, a, b)
        x = np.linspace(0, length, max(2, round(length / 2) + 1))
        z = height(s0 + x)
        H.band(at, x, z, -half, half, -0.12, 0.0, "wood", tone("#6b4c3a"))
        H.band(at, x, z, -half + 0.12, half - 0.12, -0.5, -0.12, "concrete", green)
    for p, s in zip(line.coords, at_ends):
        z = float(height(s))
        m.lathe((p[0], p[1], z - 0.5), [(half - 0.12, 0), (half - 0.12, 0.38), (half, 0.38), (half, 0.5), (0.0, 0.5)], "wood", tone("#6b4c3a"), segments=14)
    for s in np.arange(4.0, line.length - 3.0, 7.0):
        p = line.interpolate(s)
        m.lathe((p.x, p.y, shore - LOW - DEPTH - 0.8), [(0.34, 0), (0.34, height(s) - 0.95 - shore + LOW + DEPTH + 0.8), (0.75, height(s) - 0.5 - shore + LOW + DEPTH + 0.8)], "concrete", green, segments=12)
    for side in (-1, 1):
        edge = line.parallel_offset(half - 0.08, "left" if side > 0 else "right", join_style="mitre", mitre_limit=3.0)
        q = np.array(edge.segmentize(4.0).coords)[:, :2]
        z = height(np.array([line.project(H.spot(*c)) for c in q]))
        H.railing(m, np.c_[q, z], 1.1, TIMBER, post=2.0, bars=4, width=0.10, surface="wood")
    corners = np.array(line.coords)
    for k in np.argsort(-np.diff(at_ends))[:2]:  # roofs over the two longest parts
        a, b = corners[k], corners[k + 1]
        middle, u = (a + b) / 2, (b - a) / np.hypot(*(b - a))
        at, length = H.between(m, middle - u * 3.2, middle + u * 3.2)
        z = float(height(line.project(H.spot(*middle))))
        for x in (0.1, length / 2, length - 0.1):
            for y in (-half - 0.05, half + 0.05):
                H.block(at, x - 0.09, x + 0.09, y - 0.09, y + 0.09, z - 0.4, z + 2.7, "wood", TIMBER, bottom=True)
        H.blocks(at, [(0.0, length, y - 0.07, y + 0.07, z + 2.5, z + 2.72) for y in (-half - 0.05, half + 0.05)], "wood", TIMBER, bottom=True)
        H.plain_roof(at, -0.7, length + 0.7, -half - 0.85, half + 0.85, z + 2.75, 1.05, 1.2, colour=tone("#4a3a32"), edge=TIMBER)


# --- teahouse --------------------------------------------------------------------------------------------------

def _lattice(m, x0: float, x1: float, low: float, high: float) -> None:
    """A wall of sliding windows with fine bars between dark posts, white boards below."""
    n = max(1, round((x1 - x0) / 1.8))
    e = np.linspace(x0, x1, n + 1)
    H.block(m, x0, x1, 0.0, 0.08, low - 0.02, low + 0.55, "plaster", tone("#dedbd0"))
    for a, b in zip(e, e[1:]):
        H.glazing(m, H.opening((a + b) / 2, low + 0.55, b - a - 0.12, high - low - 0.55), 0.05, (4, 5), DARK_WOOD, pane=(0.10, 0.085, 0.06), frame=0.06, surface="wood")
    H.blocks(m, [(x - 0.07, x + 0.07, -0.04, 0.12, low - 0.4, high + 0.1) for x in e] + [(x0, x1, -0.05, 0.12, low + 0.5, low + 0.6), (x0, x1, -0.05, 0.12, high - 0.02, high + 0.14)], "wood", DARK_WOOD, bottom=True)


def _wing(m, x0: float, x1: float, y0: float, y1: float, floor: float) -> None:
    """One part of the house: glazed on three sides, a lower roof of sheet metal around it, a tiled roof above."""
    eave, upper = floor + 2.65, floor + 3.65
    H.block(m, x0, x1, y0, y1, -2.4, floor, "stone", tone("#8a857b"))
    H.block(m, x0 + 0.15, x1 - 0.15, y0 + 0.15, y1 - 0.15, floor - 0.02, floor + 0.03, "wood", tone("#8a6a4a"))
    _lattice(m.side(0, y0, 0.0), x0, x1, floor, eave - 0.1)
    _lattice(m.side(x1, y0, 270.0), 0.0, y1 - y0, floor, eave - 0.1)
    _lattice(m.side(x0, y1, 90.0), 0.0, y1 - y0, floor, eave - 0.1)
    H.wall(m.side(x1, y1, 180.0), (0.0, floor - 0.4, x1 - x0, eave + 0.2), [H.opening((x1 - x0) / 2, floor + 0.02, 1.7, 2.1)], "plaster", tone("#dedbd0"), bars=(4, 4), frame=DARK_WOOD)
    inset = 1.0
    H.plain_roof(m, x0 - 0.8, x1 + 0.8, y0 - 0.8, y1 + 0.8, eave, 0.62, None, surface="roof_metal", colour=tone("#7d4a42"), edge=DARK_WOOD, thick=0.08)
    a, b, c, d = x0 + inset, x1 - inset, y0 + inset, y1 - inset
    H.blocks(m, [(a, b, c, d, eave - 0.1, upper)], "plaster", tone("#e4e1d6"))
    H.blocks(m, [(x - 0.06, x + 0.06, c - 0.04, d + 0.04, eave, upper) for x in np.linspace(a, b, 5)] + [(a - 0.04, b + 0.04, y - 0.06, y + 0.06, eave, upper) for y in (c, d)], "wood", DARK_WOOD)
    H.plain_roof(m, a - 0.85, b + 0.85, c - 0.85, d + 0.85, upper, 1.75, min(d - c, b - a) / 2 * 0.75 + 0.6, colour=SLATE, edge=DARK_WOOD)


def _teahouse_house(m: H.Placed) -> None:
    floor = 0.55
    _wing(m, -11.0, 3.5, 0.0, 8.6, floor)
    _wing(m, 6.2, 12.3, 3.2, 11.6, floor)
    H.block(m, 3.5, 6.2, 5.2, 7.2, -2.4, floor, "stone", tone("#8a857b"))
    H.blocks(m, [(x - 0.06, x + 0.06, y - 0.06, y + 0.06, floor, floor + 2.4) for x in (3.7, 6.0) for y in (5.3, 7.1)], "wood", DARK_WOOD)
    H.plain_roof(m, 3.3, 6.4, 4.8, 7.6, floor + 2.4, 0.5, 0.0, surface="roof_metal", colour=tone("#4a4744"), edge=DARK_WOOD, thick=0.08)
    # Timber terrace on posts above the slope to the lake
    H.block(m, -11.0, 8.0, -4.4, 0.0, floor - 0.28, floor - 0.02, "wood", tone("#7a5a44"), bottom=True)
    H.blocks(m, [(x - 0.09, x + 0.09, y - 0.09, y + 0.09, -3.2, floor - 0.2) for x in np.linspace(-10.8, 7.8, 8) for y in (-4.2, -2.0)], "wood", TIMBER)
    z = floor - 0.02
    H.railing(m, [(-11.0, 0.0, z), (-11.0, -4.35, z), (8.0, -4.35, z), (8.0, -1.8, z)], 1.0, TIMBER, post=1.9, bars=4, width=0.10, surface="wood")
    H.stairs(m.side(8.0, -1.7, 270.0), 0.0, 1.6, 0.0, 0.0, floor - 0.02, "wood", tone("#7a5a44"), run=0.34, rise=0.18)
    for x in (-8.0, -3.5, 1.0):  # tables
        H.block(m, x - 0.5, x + 0.5, -2.8, -2.0, z + 0.70, z + 0.75, "wood", TIMBER, bottom=True)
        H.block(m, x - 0.05, x + 0.05, -2.45, -2.35, z, z + 0.7, "painted_metal", H.DARK, solid=False)
        H.blocks(m, [(x + s * 0.9 - 0.2, x + s * 0.9 + 0.2, -2.6, -2.2, z + 0.42, z + 0.47) for s in (-1, 1)], "wood", TIMBER, bottom=True, solid=False)
    H.blocks(m, [(x - 0.35, x + 0.35, 3.9, 4.6, floor + 2.3, floor + 2.4) for x in (-8.0, -4.0, 0.0)], "lamp", tone("#ffdca8", 0.9), bottom=True, solid=False)


def build(frame, ground, features) -> Mesh:
    mesh = Mesh()
    plot = _museum(features)
    m = plot.placed(mesh, _front_level(ground, plot) + 0.06)
    _museum_house(m, plot, features)
    lake = _lake(features)
    line = np.array(lake.buffer(3.6).exterior.segmentize(4.0).coords)[:, :2]
    shore = float(np.median(ground(line[:, 0], line[:, 1])))
    _water(mesh, lake, shore)
    _zigzag(mesh, ground, _bridge_line(features), shore)
    tea = _teahouse(features)
    _teahouse_house(tea.placed(mesh, H.levels(ground, tea.ring(-0.5))[0]))
    return mesh
