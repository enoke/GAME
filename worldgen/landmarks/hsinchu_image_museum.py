"""The Image Museum: the cinema Yulokukan of 1933, plastered walls with ornamental bands and a porch with three flat arches.

The outline comes from the map; everything else was measured in a front view with the mapped width as scale.
"""

from __future__ import annotations

import numpy as np

from ..mesh import Mesh
from . import _hsinchu_parts as H
from ._hsinchu_parts import tone

NAME = "影像博物館"
POSITION = (24.80486, 120.96948)
FLOODLIGHT = 0.35
SOURCES = [
    H.OSM,
    {"source": "維基百科：新竹市影像博物館（有樂館，1933 年落成，2000 年開館）", "license": "facts only", "credit": "Wikipedia contributors", "url": "https://zh.wikipedia.org/wiki/新竹市影像博物館"},
    {"source": "Photos in Category:Image Museum of Hsinchu City (proportions and colours, looked at only)", "license": "facts only", "credit": "Wikimedia Commons", "url": "https://commons.wikimedia.org/wiki/Category:Image_Museum_of_Hsinchu_City"},
]
WALL, BAND, TILE, BROWN = tone("#b9b0a0"), tone("#9a948a"), tone("#c3a284"), tone("#7d5b46")
HEIGHT, FLOOR = 13.0, 0.48


def _plot(features) -> H.Plot:
    return H.plot(H.named(features, NAME)["points"], 56.0)  # towards the square on Zhongzheng Road


def site(frame, ground, features) -> list[dict]:
    plot = _plot(features)
    flat = plot.placed(Mesh(), 0.0)
    w = plot.width / 2 + 2
    return [H.level(ground, flat.world([(-w, -16, 0), (w, -16, 0), (w, plot.depth + 2, 0), (-w, plot.depth + 2, 0)]), 5.0)]


def replaces(feature: dict) -> bool:
    return feature["kind"] == "building" and feature["tags"].get("name") == NAME


def trees(frame, features) -> list[dict]:
    flat = _plot(features).placed(Mesh(), 0.0)
    return H.plants(flat, "broadleaf", [(-11.5, -6.0), (11.5, -5.0), (12.0, -13.0)], 7.0) + H.plants(flat, "shrub", [(s * 8.9, y) for s in (-1, 1) for y in (-0.8, -2.0)], 1.1)


def _trellis(m: Mesh, x: float, z: float, w: float, h: float) -> None:
    """A panel of diagonal bricks in a carved border."""
    H.panel(m, H.opening(x, z, w, h).difference(H.opening(x, z + 0.18, w - 0.36, h - 0.36)), -0.10, "stone", BAND, depth=0.10, solid=False)
    inner = H.opening(x, z + 0.18, w - 0.36, h - 0.36)
    H.panel(m, inner, -0.02, "plaster", TILE, solid=False)
    for s in (-1, 1):
        for k in np.arange(-h, h + w, 0.42):
            a, b = np.array([x - w, z + k]), np.array([x + w, z + k + 2 * w * 1.0])
            bar = H.Polygon([(a[0], a[1] - 0.05), (b[0], b[1] - 0.05), (b[0], b[1] + 0.05), (a[0], a[1] + 0.05)])
            if s < 0:
                from shapely.affinity import scale

                bar = scale(bar, -1, 1, origin=(x, 0))
            bar = bar.intersection(inner)
            if bar.area > 0.01:
                H.panel(m, bar, -0.06, "stone", BROWN, solid=False)


def build(frame, ground, features) -> Mesh:
    mesh = Mesh()
    plot = _plot(features)
    m = plot.placed(mesh, H.levels(ground, plot.ring())[0] + 0.04)
    w, d = plot.width / 2, plot.depth
    H.block(m, -w, w, 0, d, -1.4, FLOOR, "concrete", BAND)
    upper = [H.opening(x + s * 0.62, 7.45, 1.0, 2.75) for x in (-3.65, 0.0, 3.65) for s in (-1, 1)]
    doors = [H.opening(x, FLOOR, 2.1, 3.0) for x in (-4.6, 4.6)] + [H.opening(0, FLOOR, 3.9, 4.0)]
    H.wall(m, (-w, 0, w, HEIGHT), upper + doors, "plaster", WALL, reveal=0.25, bars=(2, 3), frame=tone("#3b3a38"))
    for x in (-3.65, 0.0, 3.65):
        H.panel(m, H.opening(x, 7.05, 2.75, 3.4).difference(H.opening(x, 7.4, 2.3, 2.85)), -0.10, "stone", BAND, depth=0.10, solid=False)
        m.lathe((x, -0.05, 7.4), [(0.11, 0), (0.09, 0.2), (0.11, 0.4), (0.09, 0.8), (0.11, 1.2), (0.09, 1.7), (0.11, 2.2), (0.12, 2.85)], "stone", TILE, segments=8, solid=False)
        H.blocks(m, [(x + s * 0.62 - 0.5, x + s * 0.62 + 0.5, -0.14, 0, 7.14, 7.4) for s in (-1, 1)], "stone", BAND, bottom=True)
    for s in (-1, 1):
        _trellis(m, s * 7.25, 7.05, 1.9, 3.45)
        _trellis(m, s * 7.25, 2.4, 1.9, 3.8)
    # Cornice: a band of lattice between two mouldings, with round rosettes
    H.moulding(m, -w, w, [(HEIGHT - 1.38, HEIGHT - 1.18, 0.14), (HEIGHT - 0.12, HEIGHT + 0.06, 0.16)], "stone", BAND)
    H.moulding(m, -w, w, [(HEIGHT - 1.18, HEIGHT - 0.12, 0.05)], "stone", tone("#a49d90"))
    for x in np.linspace(-w + 0.8, w - 0.8, 6):
        H.panel(m, H.disc(x, HEIGHT - 0.65, 0.36), -0.13, "stone", BAND, depth=0.08, solid=False)
        H.panel(m, H.disc(x, HEIGHT - 0.65, 0.17, 10), -0.18, "stone", tone("#beb7aa"), depth=0.05, solid=False)
    bars = [H.Polygon([(x, HEIGHT - 1.1), (x + 0.05, HEIGHT - 1.1), (x + 0.95, HEIGHT - 0.2), (x + 0.9, HEIGHT - 0.2)]) for x in np.arange(-w, w - 0.95, 0.4)]
    bars += [H.Polygon([(x + 0.9, HEIGHT - 1.1), (x + 0.95, HEIGHT - 1.1), (x + 0.05, HEIGHT - 0.2), (x, HEIGHT - 0.2)]) for x in np.arange(-w, w - 0.95, 0.4)]
    for bar in bars:
        H.panel(m, bar, -0.085, "stone", BAND, solid=False)
    # Porch
    out, wide, top = 4.2, 7.9, 6.55
    piers = (-7.35, -2.55, 2.55, 7.35)
    front = m.side(-0.0, -out, 0.0)
    holes = [H.arch(x, FLOOR, 3.75, 4.55, rise=0.75) for x in (-4.95, 0.0, 4.95)]
    outline = H.Polygon([(-wide, FLOOR), (wide, FLOOR), (wide, top), (-wide, top)])
    H.panel(front, outline.difference(H.unary_union(holes)), 0.0, "plaster", WALL, depth=1.0, back=True)
    for x in piers:
        a = 0.56
        H.block(m, x - a - 0.02, x + a + 0.02, -out - 0.03, -out + 1.03, FLOOR, 3.75, "plaster", TILE)
        H.block(m, x - a - 0.05, x + a + 0.05, -out - 0.06, -out + 1.06, 3.75, 4.0, "stone", BROWN, bottom=True)
    for hole in holes:
        H.panel(front, hole.buffer(0.2, join_style="mitre").difference(hole).intersection(H.Polygon([(-9, 4.0), (9, 4.0), (9, 7), (-9, 7)])), -0.08, "stone", BAND, depth=0.08, solid=False)
    for s in (-1, 1):
        at = m.side(s * wide, -out + 1.0 if s > 0 else 0.0, 270.0 if s > 0 else 90.0)
        H.panel(at, H.Polygon([(0, FLOOR), (out - 1, FLOOR), (out - 1, top), (0, top)]).difference(H.arch((out - 1) / 2, FLOOR, 2.3, 4.4, rise=0.6)), 0.0, "plaster", WALL, depth=0.6, back=True)
    H.block(m, -wide, wide, -out, 0.0, top - 0.55, top, "plaster", WALL, bottom=True)
    H.moulding(m, -wide, wide, [(top - 0.45, top - 0.05, 0.12), (top - 0.05, top + 0.12, 0.28)], "stone", BAND, y=-out)
    H.sign(m, "影像博物館", 0.0, -out, 5.32, 0.42, tone("#54655c"), "hei")
    for x in (-2.55, 2.55):
        H.block(m, x - 0.13, x + 0.13, -out - 0.22, -out, 4.2, 5.2, "lamp", tone("#fff0d2", 0.8), bottom=True, solid=False)
    H.block(m, -wide, wide, -out, 0.0, -0.8, FLOOR, "stone", tone("#b8b0a2"))
    for i in range(3):
        k = 0.42 * (3 - i)
        H.block(m, -wide - k, wide + k, -out - k, 0.0, -0.8, 0.16 * (i + 1) - (0.0 if i < 2 else 0.01), "stone", tone("#a8a196"))
    # Sides, back and the low roof behind the parapet
    for turn, x, y, length in ((270.0, w, 0.0, d), (90.0, -w, d, d), (180.0, w, d, 2 * w)):
        at = m.side(x, y, turn)
        n = round(length / 5.0)
        high = HEIGHT - 1.3
        H.wall(at, (0, 0, length, high), [H.opening(length * (k + 0.5) / n, z, 1.3, 1.9) for k in range(n) for z in (1.8, 7.6)], "plaster", WALL, bars=(2, 2), frame=tone("#3b3a38"))
        H.moulding(at, 0, length, [(high - 0.15, high + 0.05, 0.12)], "stone", BAND, ends=False)
    H.block(m, -w, w, 0.02, 1.2, HEIGHT - 1.4, HEIGHT, "plaster", WALL)
    H.plain_roof(m, -w + 0.02, w - 0.02, 1.0, d - 0.02, HEIGHT - 1.25, 2.0, 0.0, "roof_metal", tone("#80857f"))
    # The square in front
    H.block(m, -w - 1.5, w + 1.5, -15.5, 0.0, -0.8, 0.02, "stone", tone("#beb29a"))
    return mesh
