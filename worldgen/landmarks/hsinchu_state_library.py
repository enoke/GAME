"""The former library of Hsinchu Prefecture: washed stone, an open gallery on round columns upstairs, a concrete arch as garden gate.

The outline comes from the map. Heights were measured in a front view with the height of the fence as scale, so they are estimates.
"""

from __future__ import annotations

import numpy as np

from ..mesh import Mesh
from . import _hsinchu_parts as H
from ._hsinchu_parts import tone

NAME = "新竹州圖書館"
POSITION = (24.80512, 120.97132)
FLOODLIGHT = 0.35
WIKIDATA = "Q11083990"  # today the map only has the name of the café in it
SOURCES = [
    H.OSM,
    {"source": "維基百科：新竹州圖書館（1925 年）", "license": "facts only", "credit": "Wikipedia contributors", "url": "https://zh.wikipedia.org/wiki/新竹州圖書館"},
    {"source": "Photos in Category:Former Shinchiku Prefecture Library (proportions and colours, looked at only)", "license": "facts only", "credit": "Wikimedia Commons", "url": "https://commons.wikimedia.org/wiki/Category:Former_Shinchiku_Prefecture_Library"},
]
STONE, LIGHT, FRAME, ROOF = tone("#b0a68f"), tone("#c2b9a3"), tone("#6a2c26"), tone("#7f96a6")
EAVE, FLOOR, UPPER = 7.7, 0.55, 4.55
WING = 11.5  # width of the two end wings
YARD = 12.0


def _find(features) -> dict:
    return next(f for f in features if f["kind"] == "building" and f["shape"] == "area" and f["tags"].get("wikidata") == WIKIDATA)


def _plot(features) -> H.Plot:
    return H.plot(_find(features)["points"], 283.0)  # Wenhua Street and the moat lie in the west


def site(frame, ground, features) -> list[dict]:
    plot = _plot(features)
    w = plot.width / 2 + 1
    ring = lambda x, y0, y1: plot.placed(Mesh(), 0.0).world([(-x, y0, 0), (x, y0, 0), (x, y1, 0), (-x, y1, 0)])
    yard = H.level(ground, ring(w, -YARD - 1, plot.depth + 1), 4.0)
    return [yard, {"ring": ring(3.1, 2.6 - YARD, -2.8)[:, :2].tolist(), "height": yard["height"] - 0.6, "fade": 0.0}]  # sunk under the path to the door


def replaces(feature: dict) -> bool:
    return feature["kind"] == "building" and feature["tags"].get("wikidata") == WIKIDATA


def trees(frame, features) -> list[dict]:
    flat = _plot(features).placed(Mesh(), 0.0)
    return H.plants(flat, "royal_palm", [(-9.0, -9.5), (-6.2, -10.0), (12.5, -9.5), (17.0, -9.0)], 11.0) + H.plants(flat, "bamboo", [(-5.6, -2.2), (5.6, -2.2)], 4.0)


def _piers(m: Mesh, xs, low: float, high: float, wide: float = 0.95) -> None:
    """Pilasters cut into courses."""
    rows = [(x - wide / 2, x + wide / 2, -0.16, 0.0, z, z + 0.25) for x in xs for z in np.arange(low, high - 0.2, 0.31)]
    H.blocks(m, rows, "stone", LIGHT, bottom=True)


def _wall(m: Mesh, x0: float, x1: float, count: int, upper: bool = True, piers: bool = True) -> None:
    x = np.linspace(x0, x1, count + 1)
    mid, pitch = (x[:-1] + x[1:]) / 2, x[1] - x[0]
    holes = [H.opening(c, 1.35, min(1.5, pitch * 0.55), 2.2) for c in mid] + ([H.opening(c, 5.35, min(1.5, pitch * 0.55), 1.35) for c in mid] if upper else [])
    H.wall(m, (x0, 0, x1, EAVE if upper else UPPER), holes, "stone", STONE, reveal=0.22, bars=(4, 4), frame=FRAME)
    if piers:
        _piers(m, x[1:-1], 1.1, UPPER - 0.55)
    H.moulding(m, x0, x1, [(0, 1.05, 0.12), (UPPER - 0.35, UPPER, 0.18)] + ([(EAVE - 0.6, EAVE, 0.08)] if upper else []), "stone", LIGHT, ends=False)


def build(frame, ground, features) -> Mesh:
    mesh = Mesh()
    plot = _plot(features)
    m = plot.placed(mesh, H.levels(ground, plot.ring())[0] + 0.05)
    w, d = plot.width / 2, plot.depth
    p = m.local(*np.asarray(_find(features)["points"], float).T)
    back = float(np.median(np.sort(p[(np.abs(p[:, 0]) < w - 5) & (p[:, 1] > 2), 1])))  # depth of the middle part
    inner, step = w - WING, 1.1  # the middle lies back a little
    H.block(m, -w, w, 0, d, -1.4, 0.0, "stone", STONE)
    for s in (-1, 1):
        a, b = sorted((s * inner, s * w))
        _wall(m, a, b, 3)
        # a side door under a small canopy
        c = (a + b) / 2
        H.panel(m, H.opening(c, FLOOR, 1.35, 2.5), -0.05, "wood", FRAME, depth=0.05)
        H.block(m, c - 2.0, c + 2.0, -1.4, 0.0, 3.55, 3.75, "concrete", LIGHT, bottom=True)
        H.stairs(m, c - 1.4, c + 1.4, 0.0, 0.0, FLOOR, "stone", LIGHT, rise=0.18)
        turn = m.side(s * inner, 0.0 if s < 0 else step, 270.0 if s < 0 else 90.0)
        H.wall(turn, (0, 0, step, EAVE), [], "stone", STONE)
    # Middle part: closed below, an open gallery between round columns above
    at = H.Placed(m, 0, step, 0, 180.0)
    for s in (-1, 1):
        _wall(at, *sorted((s * 3.2, s * inner)), 2, upper=False)
        H.blocks(at, [(*sorted((s * 3.2, s * inner)), -0.1, 0.25, UPPER, UPPER + 0.42)], "stone", LIGHT)
    H.block(at, -inner, inner, 0.0, 2.6, UPPER - 0.25, UPPER, "concrete", LIGHT)
    H.wall(at, (-inner, UPPER, inner, EAVE), [H.opening(x, UPPER + 0.7, 1.5, 1.7) for x in np.linspace(-inner + 1.4, inner - 1.4, 7)], "plaster", tone("#b79a86"), y=2.6, bars=(4, 3), frame=FRAME)
    for x in (*np.linspace(-inner + 0.5, -3.4, 3), -2.4, 2.4, *np.linspace(3.4, inner - 0.5, 3)):
        H.column(at, x, 0.1, UPPER, EAVE - UPPER - 0.4, 0.27, "stone", LIGHT, segments=12, capital=LIGHT)
    H.block(at, -inner, inner, -0.15, 0.4, EAVE - 0.42, EAVE, "stone", STONE, bottom=True)
    # Portal
    out, half, top = 2.6, 3.25, 5.0
    gate = H.opening(0, FLOOR, 3.1, 3.1)
    front = H.Placed(m, 0, step - out, 0, 180.0)
    H.panel(front, H.Polygon([(-half, 0), (half, 0), (half, top), (-half, top)]).difference(gate), 0.0, "stone", STONE, depth=1.0, back=True)
    for s in (-1, 1):
        H.wall(m.side(s * half, step - out if s > 0 else step, 270.0 if s > 0 else 90.0), (0, 0, out, top), [], "stone", STONE)
        _piers(front, [s * (half - 0.82)], 1.35, 3.75, 1.45)
        H.panel(front, H.disc(s * 2.35, 4.4, 0.24, 14).difference(H.disc(s * 2.35, 4.4, 0.13, 10)), -0.07, "stone", LIGHT, depth=0.07, solid=False)
    H.block(front, -half, half, 0.0, out, top - 0.3, top, "stone", STONE)
    H.moulding(front, -half, half, [(top - 0.18, top, 0.14)], "stone", LIGHT)
    H.blocks(front, [(-half - 0.1, -1.55, -0.1, 0.02, 0.0, 1.25), (1.55, half + 0.1, -0.1, 0.02, 0.0, 1.25)], "stone", LIGHT)
    H.panel(front, H.opening(0, 4.02, 2.3, 0.62), -0.06, "stone", tone("#7f8f98"), depth=0.06)
    for i, letter in enumerate("館書圖州竹新"):  # the old inscription, right to left
        H.sign(front, letter, (i - 2.5) * 0.35, -0.06, 4.18, 0.29, tone("#39536c"), depth=0.02)
    H.block(front, -half, half, 0.0, out, 0.0, FLOOR, "stone", LIGHT)
    H.stairs(front, -half - 0.8, half + 0.8, 0.0, 0.0, FLOOR, "stone", LIGHT, run=0.4, rise=0.14)
    H.panel(at, H.opening(0, FLOOR, 1.8, 2.7), -0.05, "wood", FRAME, depth=0.05)
    H.glazing(at, H.opening(0, 1.2, 1.5, 1.95), -0.09, (4, 4), FRAME)
    # Sides, back of the wings and of the middle
    for s in (-1, 1):
        _wall(m.side(s * w, 0 if s > 0 else d, 270.0 if s > 0 else 90.0), 0, d, 5, piers=False)
        _wall(m.side(w if s > 0 else -inner, d, 180.0), 0, WING, 3, piers=False)
        _wall(m.side(s * inner, d if s > 0 else back, 90.0 if s > 0 else 270.0), 0, d - back, 2, piers=False)
    _wall(m.side(inner, back, 180.0), 0, 2 * inner, 6, piers=False)
    o = 1.0
    H.joined_roof(m, [(-w - o, w + o, step - o, back + o), (-w - o, -inner + o, -o, d + o), (inner - o, w + o, -o, d + o)], EAVE, 0.42, "roof_metal", ROOF, edge=tone("#4f565a"), soffit=("wood", tone("#8e8778")))
    # The yard with its fence and the parabolic gate
    H.block(m, -half - 1.2, half + 1.2, -YARD, step - out, -0.8, 0.02, "stone", tone("#bdb7aa"))
    t = np.linspace(-1, 1, 17)
    y = -YARD
    outer = [(2.75 * np.sign(k) * abs(k) ** 0.62, 4.6 * (1 - abs(k) ** 1.9)) for k in t]
    inside = [(2.08 * np.sign(k) * abs(k) ** 0.62, 4.0 * (1 - abs(k) ** 1.9)) for k in t]
    H.panel(m, H.Polygon([*outer, *inside[::-1]]).buffer(0), y - 0.45, "concrete", tone("#9a927f"), depth=0.9, back=True)
    for s in (-1, 1):
        H.panel(m, H.Polygon([(s * 2.55, -0.3), (s * 3.1, -0.3), (s * 3.75, 1.95), (s * 2.3, 1.95)]).difference(H.Polygon([*outer, (-2.75, 0)]).buffer(-0.02)).buffer(0), y - 0.3, "concrete", tone("#a29b8a"), depth=0.6, back=True)
        a, b = sorted((s * 3.6, s * (w + 0.6)))
        posts = np.linspace(a, b, 7)
        H.blocks(m, [(a, b, y - 0.12, y + 0.12, -0.8, 0.25)] + [(q - 0.2, q + 0.2, y - 0.2, y + 0.2, -0.8, 1.55) for q in posts], "concrete", tone("#a29b8a"))
        H.blocks(m, [(q - 0.012, q + 0.012, y - 0.012, y + 0.012, 0.25, 1.4) for q in np.arange(a, b, 0.16)] + [(a, b, y - 0.02, y + 0.02, z, z + 0.04) for z in (0.45, 1.25)], "painted_metal", H.DARK, bottom=True)
        # the wings of the gate stand open
        H.blocks(m, [(s * 2.0 - 0.012, s * 2.0 + 0.012, y + 0.5 + k, y + 0.524 + k, 0.1, 1.4) for k in np.arange(0, 1.9, 0.12)] + [(s * 2.0 - 0.02, s * 2.0 + 0.02, y + 0.5, y + 2.4, z, z + 0.05) for z in (0.12, 1.3)], "painted_metal", tone("#3a2723"), bottom=True)
    return mesh
