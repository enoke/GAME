"""The Fire Museum of Hsinchu: the old fire hall with its watch tower, and the balconies of the fire station beside it.

The outlines come from the map. No height is published; the tower was measured in photos with the mapped width
of the hall as scale, and it has six storeys according to the city.
"""

from __future__ import annotations

import numpy as np

from ..mesh import Mesh
from . import _hsinchu_parts as H
from ._hsinchu_parts import tone

NAME = "新竹市消防博物館"
POSITION = (24.80641, 120.96808)
FLOODLIGHT = 0.2
STATION = "第一大隊中山分隊"
SOURCES = [
    H.OSM,
    {"source": "維基百科：新竹市消防博物館（六層塔樓、兩層樓房）", "license": "facts only", "credit": "Wikipedia contributors", "url": "https://zh.wikipedia.org/wiki/新竹市消防博物館"},
    {"source": "Photos in Category:Hsinchu City Fire Museum (proportions and colours, looked at only)", "license": "facts only", "credit": "Wikimedia Commons", "url": "https://commons.wikimedia.org/wiki/Category:Hsinchu_City_Fire_Museum"},
]
BRICK, GREY, RED, RAIL = tone("#8d7c62", 0.62), tone("#a7a49b"), tone("#a02a22"), tone("#7fae9c")
EAVE, TOWER = 9.0, 18.4


def _plots(features) -> tuple[H.Plot, H.Plot]:
    hall = H.plot(H.named(features, NAME)["points"], 146.0)  # Zhongshan Road lies in the south-east
    station = H.named(features, STATION, near=(hall.x, hall.y), reach=60)
    return hall, H.plot(station["points"], 146.0)


def site(frame, ground, features) -> list[dict]:
    hall, station = _plots(features)
    both = H.unary_union([H.Polygon(hall.ring(1.5)), H.Polygon(station.ring(1.5))]).convex_hull
    return [H.level(ground, np.array(both.exterior.coords)[:, :2], 4.0)]


def replaces(feature: dict) -> bool:
    return feature["kind"] == "building" and feature["tags"].get("name") in (NAME, STATION)


def _tower(m: H.Placed, x0: float, x1: float, deep: float) -> None:
    """The watch tower: a shaft of brick, a cornice on brackets and an eight-sided lookout."""
    a, x = (x1 - x0) / 2, (x0 + x1) / 2
    for turn, ox, oy, width in ((0.0, x, 0.0, 2 * a), (270.0, x1, deep / 2, deep), (90.0, x0, deep / 2, deep), (180.0, x, deep, 2 * a)):
        at = m.side(ox, oy, turn)
        w = width / 2
        rows = [H.opening(0.3 if turn == 0 else 0, z, 1.15, 1.9) for z in ((5.2, 8.6, 12.2, 15.4) if turn == 0 else (12.2, 15.4))]
        H.wall(at, (-w, 4.62 if turn == 0 else 0, w, TOWER), rows, "brick", BRICK, bars=(3, 3), frame=tone("#5d6e66"), trim=(0.12, 0.03, "stone", GREY))
        H.moulding(at, -w, w, [(TOWER - 0.45, TOWER - 0.2, 0.35), (TOWER - 0.2, TOWER + 0.75, 0.75)], "brick", BRICK)
        H.blocks(at, [(k - 0.14, k + 0.14, -0.78, -0.72, TOWER + 0.05, TOWER + 0.5) for k in np.arange(-w - 0.3, w + 0.4, 0.5)], "stone", H.DARK, solid=False)
    H.panel(m.side(x, 0.0, 0.0), H.unary_union([H.opening(0.3, z, 1.25, h) for z, h in ((7.25, 1.2), (10.65, 1.4), (14.25, 1.0))]), -0.03, "concrete", GREY, depth=0.03)
    y = deep / 2
    m.lathe((x, y, TOWER + 0.75), [(a * 1.0, 0), (a * 1.0, 0.9)], "concrete", GREY, segments=8, smooth=False)
    m.lathe((x, y, TOWER + 1.65), [(a * 0.96, 0), (a * 0.96, 1.0)], "glass", H.PANE, segments=8, smooth=False)
    for k in range(8):
        t = 2 * np.pi * k / 8
        p = (x + a * 0.98 * np.cos(t), y + a * 0.98 * np.sin(t))
        m.beam((*p, TOWER + 1.6), (*p, TOWER + 2.7), 0.12, 0.12, "concrete", GREY)
    m.lathe((x, y, TOWER + 2.65), [(0.0, 0.0), (a * 1.28, 0.0), (a * 1.28, 0.28), (0.0, 0.29)], "concrete", tone("#bcb9b0"), segments=8, smooth=False)
    ring = [(x + a * 1.2 * np.cos(t), y + a * 1.2 * np.sin(t), TOWER + 2.93) for t in np.linspace(0, 2 * np.pi, 9)]
    H.railing(m, ring, 1.0, tone("#c9cbc8"), post=0.9, bars=2)
    m.beam((x, y, TOWER + 2.9), (x, y, TOWER + 6.0), 0.07, 0.07, "painted_metal", tone("#c9cbc8"), solid=False)


def build(frame, ground, features) -> Mesh:
    mesh = Mesh()
    hall, station = _plots(features)
    floor = H.levels(ground, hall.ring())[0] + 0.05
    m = hall.placed(mesh, floor)
    w, d = hall.width / 2, hall.depth
    split = -w + 4.5  # the tower takes the left end
    H.block(m, -w, w, 0, d, -1.4, 0.02, "concrete", GREY)
    # Hall: two wide doors below, brick storey above, a roof whose ridge follows the street
    wide = (w - split - 1.6) / 2
    gates = [H.opening(split + 0.55 + wide / 2, 0.0, wide - 0.2, 3.7), H.opening(w - 0.6 - wide / 2, 0.0, wide - 0.2, 3.7)]
    H.wall(m, (split, 0, w, 4.3), gates, "concrete", GREY, reveal=0.35, filled=False)
    for g in gates:
        H.glazing(m, g, 0.35, (5, 7), RED, frame=0.12)
    H.wall(m, (-w, 0, split, 4.3), [H.opening(-w + 2.3, 0.05, 2.4, 2.8)], "concrete", GREY, reveal=0.3, bars=(3, 2), frame=tone("#8c918f"))
    H.block(m, -w - 0.2, w + 0.5, -1.7, 0.05, 4.3, 4.62, "concrete", GREY, bottom=True)
    c = (split + w) / 2
    H.wall(m, (split, 4.62, w, EAVE), [H.opening(split + 1.5, 5.3, 1.05, 2.0), H.opening(split + 3.9, 5.3, 1.2, 2.2), H.disc(split + 6.3, 6.6, 0.55), H.opening(w - 2.2, 5.6, 1.5, 2.3)], "brick", BRICK, bars=(3, 4), frame=tone("#5d6e66"), trim=(0.12, 0.03, "stone", GREY))
    H.moulding(m, split, w, [(EAVE - 0.95, EAVE, 0.06)], "concrete", tone("#b4b1a8"), ends=False)
    H.sign(m, NAME, split + 0.55 + wide / 2, 0.30, 3.18, 0.36, tone("#e0c070"), "kai")
    for x in (split + 0.3, c, w - 0.25):
        m.beam((x, -0.08, 4.6), (x, -0.08, EAVE - 0.2), 0.09, 0.09, "painted_metal", tone("#7a4634"), solid=False)
    gable = [(0, 0), (d, 0), (d, EAVE), (d / 2, EAVE + 2.9), (0, EAVE)]
    right, left, back = m.side(w, 0, 270.0), m.side(split, d, 90.0), m.side(w, d, 180.0)
    H.wall(right, H.Polygon(gable), [H.opening(k, 5.3, 1.1, 2.0) for k in (2.4, 6.2, 9.8)], "brick", BRICK, bars=(3, 3), frame=tone("#5d6e66"))
    H.panel(right, H.Polygon([(0, EAVE - 0.95), (d, EAVE - 0.95), (d, EAVE + 0.2), (0, EAVE + 0.2)]).intersection(H.Polygon(gable)), -0.05, "concrete", tone("#c3c0b6"), depth=0.05)
    H.wall(left, H.Polygon(gable), [], "brick", BRICK)
    H.wall(back, (0, 0, 2 * w, EAVE), [H.opening(2 * w * (k + 0.5) / 5, z, 1.2, 1.7) for k in range(5) for z in (1.3, 5.6)], "brick", BRICK, bars=(3, 3), frame=tone("#5d6e66"))
    H.plain_roof(m, split - 0.1, w + 0.55, -0.7, d + 0.7, EAVE, 3.1, 0.0, "roof_tiles", tone("#6b675f"), edge=tone("#7a4634"))
    H.wall(m.side(-w, d, 90.0), (0, 0, d, EAVE), [], "concrete", GREY)
    H.block(m, -w, split, 5.6, d, EAVE - 0.3, EAVE, "concrete", GREY)
    _tower(m, -w, split, 5.6)
    # The fire station: four storeys behind long balconies
    s = station.placed(mesh, floor)
    a, deep = station.width / 2, station.depth
    H.block(s, -a, a, 0.9, deep, -1.4, 14.6, "facade", tone("#b9b2a4"))
    H.block(s, -a, a, 0.4, 0.9, 0.0, 3.2, "concrete", GREY)
    for k in range(4):
        z = 4.0 + 3.3 * k
        H.block(s, -a, a + 0.05, -1.4, 0.95, z, z + 0.28, "concrete", GREY, bottom=True)
        if k < 3:
            H.railing(s, [(-a + 0.1, 0.8, z + 0.28), (-a + 0.1, -1.3, z + 0.28), (a - 0.05, -1.3, z + 0.28)], 1.0, RAIL, post=0.6, bars=2)
    gate = H.opening(0, 0.0, 2 * a - 1.6, 3.4)
    H.glazing(H.Placed(s, 0, 0.36, 0, 180.0), gate, 0.0, (5, 4), RED, frame=0.12)
    H.railing(s, [(-a + 0.2, 1.1, 14.6), (a - 0.2, 1.1, 14.6), (a - 0.2, deep - 0.2, 14.6), (-a + 0.2, deep - 0.2, 14.6), (-a + 0.2, 1.1, 14.6)], 1.0, tone("#aeb1ae"), post=2.0, bars=3)
    return mesh
