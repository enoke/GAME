"""Offices that people know in the science park: the headquarters of TSMC with its museum and research centre, that of MediaTek, and the park's administration.

Outlines come from the map, as do seven storeys for MediaTek. Ten storeys of the research centre are published. Other heights are estimates.
The walls carry plain names, not the marks of the companies.
"""

from __future__ import annotations

import numpy as np
from shapely.geometry import Polygon

from ..mesh import Mesh
from . import _coast as C, _science_park as S

NAME = "竹科企業總部與管理局"
POSITION = (24.77394, 121.01305)
REACH = 1250.0  # MediaTek lies at the other end of the park
FLOODLIGHT = 0.2
SOURCES = [
    C.MAP,
    {"source": "台積電全球研發中心：地上 10 層、地下 7 層，占地約 2 公頃", "license": "facts only", "credit": "台灣積體電路製造股份有限公司", "url": "https://pr.tsmc.com/chinese/news/3044"},
]
MAIN, MUSEUM, RESEARCH, CHIPS, OFFICE = "台積電總部&TSMC Fab 12 A", "台積創新館", "台積電全球研發中心", "聯發科技總部", "新竹科學園區管理局"
BRICK = (0.36, 0.27, 0.21)


def replaces(feature: dict) -> bool:
    return feature["kind"] == "building" and feature["tags"].get("name") in (MAIN, MUSEUM, RESEARCH, CHIPS, OFFICE)


def _shape(features, name: str) -> Polygon | None:
    found = [f for f in C.named(features, name, "building") if f["shape"] == "area"]
    return C.polygon(found[0]) if found else None


def _biggest(shape):
    return max(shape.geoms, key=lambda g: g.area) if hasattr(shape, "geoms") else shape


def _headquarters(mesh: Mesh, ground, shape: Polygon, museum: Polygon | None) -> None:
    """An office slab along the side towards the museum, the first plant of Fab 12 behind it."""
    target = museum.centroid.coords[0] if museum is not None else np.asarray(shape.centroid.coords[0]) + (30, 100)
    a, b = S.facing(shape, target)
    out, u = S.outward(a, b), (b - a) / np.hypot(*(b - a))
    strip = Polygon([a - u * 60, b + u * 60, b + u * 60 - out * 27, a - u * 60 - out * 27])
    slab, rest = _biggest(shape.intersection(strip)), _biggest(shape.difference(strip.buffer(0.5)))
    S.plant(mesh, rest, ground, 34, MAIN)
    floor, top = S.office(mesh, slab, ground, 10, colour=(0.50, 0.52, 0.53), fins=2.8)
    middle = (a + b) / 2
    # Canopy over the entrance and the name above it.
    turn = C.heading(b - a) - 90
    mesh.box((*(middle + out * 5.5), floor + 4.9), (34.0, 12.0, 0.5), "painted_metal", C.WHITE, heading=turn)
    for s in (-14, -5, 5, 14):
        mesh.lathe((*(middle + u * s + out * 10), floor - 0.3), [(0.3, 0), (0.3, 5.3)], "painted_metal", C.PALE, segments=12)
    S.letters(mesh, "台積電", a, b, top - 4.2, 3.0, colour=(0.30, 0.03, 0.03))


def _museum(mesh: Mesh, ground, shape: Polygon, other: Polygon | None) -> None:
    """A low glass building under a flat roof that reaches out over the forecourt."""
    shape = shape.simplify(0.5)
    floor, low = C.floor_of(ground, shape)
    hall = _biggest(shape.buffer(-3.2, join_style="mitre"))
    mesh.prism(shape.exterior.coords, low - 1, floor + 0.1, "stone", C.PALE)
    S.glazed(mesh, hall, low - 1, floor, floor + 9.9, (0.36, 0.39, 0.40))
    mesh.prism(shape.buffer(0.5, join_style="mitre").exterior.coords, floor + 9.9, floor + 11.2, "painted_metal", C.WHITE, bottom=True)
    ring = S.ring_of(_biggest(shape.buffer(-1.2, join_style="mitre")))
    for a, b in zip(ring[:-1], ring[1:]):
        for p in C.along([a, b], 9.0)[:-1]:
            mesh.lathe((*p, floor), [(0.28, 0), (0.28, 9.95)], "painted_metal", C.WHITE, segments=12)
    middle = np.asarray(shape.centroid.coords[0])
    away = 2 * middle - np.asarray(other.centroid.coords[0]) if other is not None else middle + (0, 50)
    a, b = S.facing(shape, away)
    S.letters(mesh, MUSEUM, a, b, floor + 9.95, 1.15, board=False)  # on the edge of the roof


def _research(mesh: Mesh, ground, shape: Polygon) -> None:
    floor, top = S.office(mesh, shape, ground, 10, colour=(0.56, 0.57, 0.57), storey=4.6, fins=5.6)
    ring = S.ring_of(shape)
    a, b = max(zip(ring[:-1], ring[1:]), key=lambda e: np.hypot(*(e[1] - e[0])))
    S.letters(mesh, "全球研發中心", a, b, top - 3.6, 2.4)


def _chips(mesh: Mesh, ground, shape: Polygon) -> None:
    """Two glass wings joined at the root, a lower link between them."""
    floor, top = S.office(mesh, shape.buffer(-0.3), ground, 7, colour=(0.55, 0.57, 0.58), fins=1.4)
    middle = np.asarray(shape.centroid.coords[0])
    a, b = S.facing(shape, middle + (-60, -60))
    S.letters(mesh, "聯發科技", a, b, top - 3.2, 2.2, colour=(0.45, 0.16, 0.02))


def _administration(mesh: Mesh, ground, shape: Polygon) -> None:
    """The administration of the park: a broad block between two round stair towers, which the map draws as bulges."""
    middle, u, n, length, width = C.axes(shape)
    body = _biggest(shape.buffer(-3.6, join_style="mitre").buffer(3.6, join_style="mitre")).intersection(shape)
    body = _biggest(body)
    floor, low = C.floor_of(ground, shape)
    top = floor + 5 * 3.6
    S.glazed(mesh, body, low - 1, floor, top, BRICK, surface="facade")
    mesh.prism(body.buffer(0.4, join_style="mitre").exterior.coords, top - 0.1, top + 0.9, "painted_metal", C.WHITE, bottom=True)
    left = shape.difference(body.buffer(0.3))
    for part in getattr(left, "geoms", [left]):
        if part.geom_type == "Polygon" and part.area > 12:
            spot = np.asarray(part.centroid.coords[0])
            mesh.lathe((*spot, low - 1), [(4.0, 0), (4.0, top - low + 4.2), (4.3, top - low + 4.3), (4.3, top - low + 4.8), (0, top - low + 5.0)], "stone", BRICK, segments=28)
            for q in np.linspace(0, 2 * np.pi, 15)[:-1]:
                face = spot + np.array([np.cos(q), np.sin(q)]) * 4.0
                mesh.box((*face, floor + 2.4), (0.5, 0.12, top - floor), "glass", C.GLASS, heading=90 - np.degrees(q) + 90 + 90, solid=False)
    a, b = S.facing(body, middle - (0, 80))
    S.letters(mesh, OFFICE, a, b, top - 2.6, 1.5, colour=C.WHITE, stand=0.0, board=False)
    out, edge = S.outward(a, b), (b - a) / np.hypot(*(b - a))
    door = (a + b) / 2
    mesh.box((*(door + out * 4.5), floor + 3.9), (15.0, 9.0, 0.5), "painted_metal", C.WHITE, heading=C.heading(b - a) - 90)
    for s in (-6.5, 6.5):
        mesh.box((*(door + edge * s + out * 8.2), floor - 0.3), (0.8, 0.8, 4.3), "stone", BRICK, heading=C.heading(b - a) - 90)
    mesh.box((*(door + out * 0.1), floor), (7.0, 0.3, 3.6), "glass", C.GLASS, heading=C.heading(b - a) - 90, solid=False)


def build(frame, ground, features) -> Mesh:
    mesh = Mesh()
    main, museum = _shape(features, MAIN), _shape(features, MUSEUM)
    if main is not None:
        _headquarters(mesh, ground, main, museum)
    if museum is not None:
        _museum(mesh, ground, museum, main)
    for name, part in ((RESEARCH, _research), (CHIPS, _chips), (OFFICE, _administration)):
        shape = _shape(features, name)
        if shape is not None:
            part(mesh, ground, shape)
    return mesh
