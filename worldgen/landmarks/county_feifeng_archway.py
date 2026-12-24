"""飛鳳山牌樓: the archway over the road up to 飛鳳山, dark green posts under roofs of brown tiles."""

from __future__ import annotations

import numpy as np
from shapely.geometry import LineString, Point

from ..mesh import Mesh
from . import _county_north as N
from . import _hsinchu_parts as H
from ._hsinchu_parts import tone

NAME = "飛鳳山牌樓"
POSITION = (24.764022, 121.101970)
REACH = 20.0
VIEW = ((24.764130, 121.101560), (24.764022, 121.101970))
SOURCES = [
    H.OSM,
    {"source": "Photo 飛鳳山牌樓 Feifengshan Archway (looked at only; the clear width of 8.4 m is estimated from the road)", "license": "facts only", "credit": "Wikimedia Commons", "url": "https://commons.wikimedia.org/wiki/File:飛鳳山牌樓_Feifengshan_Archway_-_panoramio.jpg"},
]
INNER, OUTER = 4.35, 6.9
GREEN, TILES = tone("#2f4a40"), tone("#a9763f", 0.68)


def replaces(feature: dict) -> bool:
    return feature["kind"] == "building" and feature["tags"].get("name") == NAME


def _axes(frame, features, mesh: Mesh) -> H.Placed:
    """Across the road, its front to the west where one comes up."""
    x, y = frame.to_local(*POSITION)
    heading = 280.0
    roads = [LineString(f["points"]) for f in features if f["kind"] == "highway" and f["shape"] == "line" and f["type"] in ("tertiary", "secondary", "unclassified", "residential")]
    near = min(roads, key=lambda r: r.distance(Point(x, y)), default=None)
    if near is not None and near.distance(Point(x, y)) < 6:
        s = near.project(Point(x, y))
        (a, b), (c, d) = (near.interpolate(max(s + k, 0)).coords[0] for k in (-6, 6))
        heading = np.degrees(np.arctan2(c - a, d - b)) % 360
        heading = heading if 180 < heading < 360 else (heading + 180) % 360
        x, y = near.interpolate(s).coords[0]
    return H.Placed(mesh, x, y, 0.0, heading)


def _roof(m: H.Placed, x0: float, x1: float, eave: float, rise: float, deep: float) -> None:
    """Two plain slopes of round tiles with a fringe of white ends below."""
    for s in (-1, 1):
        rows = np.array([[(x, s * deep * (1 - t), eave + rise * t**1.25) for x in np.linspace(x0, x1, 2)] for t in np.linspace(0, 1, 5)])
        N.sheet(m, rows, "roof_tiles", TILES, 0.12, ("wood", tone("#cfc8b8")), smooth=False)
        for x in np.arange(x0 + 0.12, x1, 0.27):
            path = [(x, s * deep * (1 - t), eave + rise * t**1.25 + 0.05) for t in np.linspace(0, 1, 4)]
            N.bars(m, path[:-1], path[1:], 0.13, 0.1, "roof_tiles", TILES, solid=False)
        H.blocks(m, [(x - 0.06, x + 0.06, *sorted((s * (deep - 0.08), s * (deep - 0.2))), eave - 0.42, eave) for x in np.arange(x0 + 0.2, x1, 0.42)], "wood", tone("#cfc8b8"), bottom=True, solid=False)
    H.block(m, x0, x1, -0.16, 0.16, eave - 0.2, eave + rise + 0.18, "concrete", GREEN)


def build(frame, ground, features) -> Mesh:
    mesh = Mesh()
    m = _axes(frame, features, mesh)
    x, y = m.origin[:2]
    m.origin[2] = float(ground(x, y))
    for s in (-1, 1):
        for k, top, thick in ((INNER, 7.75, 0.62), (OUTER, 5.85, 0.5)):
            H.blocks(m, [(s * k - thick / 2, s * k + thick / 2, -thick / 2, thick / 2, -2.5, top), (s * k - thick / 2 - 0.1, s * k + thick / 2 + 0.1, -thick / 2 - 0.1, thick / 2 + 0.1, -2.5, 1.0)], "concrete", GREEN)
        _roof(m, *sorted((s * (INNER + 0.31), s * (OUTER - 0.25))), 4.35, 1.35, 1.0)
        H.blocks(m, [(*sorted((s * INNER, s * OUTER)), -0.14, 0.14, 4.0, 4.4)], "concrete", GREEN, bottom=True)
        # The middle roof steps up over the board
        _roof(m, *sorted((s * 1.95, s * (INNER - 0.31))), 5.05, 2.3, 1.35)
        H.blocks(m, [(s * 1.95 - 0.09, s * 1.95 + 0.09, -1.25, 1.25, 4.85, 5.75)], "wood", GREEN, bottom=True)
    _roof(m, -1.95, 1.95, 5.65, 1.7, 1.2)
    H.blocks(m, [(-INNER, INNER, -0.17, 0.17, 7.35, 7.6), (-INNER, INNER, -0.14, 0.14, 4.95, 5.2)], "concrete", GREEN, bottom=True)
    for turn in (0.0, 180.0):
        face = m.side(0.0, -0.9 if turn == 0 else 0.9, turn)
        H.plaque(face, "飛鳳山", 0.0, 0.0, 4.75, 3.1, 0.85, 0.62, ground=tone("#5a231c"))
    return mesh
