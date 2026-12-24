"""The National Synchrotron Radiation Research Center: the great ring of the Taiwan Photon Source and the older light source beside it.

Outlines come from the map. The storage ring of 518.4 m runs inside the larger building. Heights are estimates.
"""

from __future__ import annotations

import numpy as np
from shapely.geometry import LineString, Polygon

from ..mesh import Mesh
from . import _coast as C, _science_park as S

NAME = "國家同步輻射研究中心"
POSITION = (24.78264, 120.99315)
SOURCES = [
    {**C.MAP, "url": "https://www.openstreetmap.org/relation/5876147"},
    {"source": "Taiwan Photon Source: storage ring of 518.4 m", "license": "facts only", "credit": "Wikipedia contributors", "url": "https://en.wikipedia.org/wiki/Taiwan_Photon_Source"},
]
RING, OLD, OFFICES = "台灣光子源同步加速器", "儲存環館(TLS)", "行光大樓"
WALL, CREST, INNER = 9.6, 15.0, 10.5  # outer eaves, ridge, and eaves towards the court
METAL = (0.42, 0.45, 0.47)
SPOKES = 144


def replaces(feature: dict) -> bool:
    return feature["kind"] in ("building", "building:part") and feature["tags"].get("name") in (RING, OLD, OFFICES)


def _rays(shape: Polygon, court: Polygon) -> tuple[np.ndarray, np.ndarray]:
    """Points on the outline and on the edge of the court in the same directions, seen from the middle of the court."""
    middle = court.centroid
    outer, inner = [], []
    for q in np.linspace(0, 2 * np.pi, SPOKES + 1)[:-1]:
        ray = LineString([middle, (middle.x + 400 * np.cos(q), middle.y + 400 * np.sin(q))])
        for line, found, pick in ((shape.exterior, outer, max), (court.exterior, inner, min)):
            hit = line.intersection(ray)
            points = [g for g in getattr(hit, "geoms", [hit]) if g.geom_type == "Point"]
            found.append(pick((g.distance(middle), g.x, g.y) for g in points)[1:])
    return np.array(outer), np.array(inner)


def _photon_source(mesh: Mesh, ground, feature) -> None:
    shape = C.polygon(feature)
    floor, low = C.floor_of(ground, shape)
    court = max((Polygon(h) for h in shape.interiors), key=lambda p: p.area, default=None)
    if court is None:
        S.office(mesh, shape, ground, 3)
        return
    outer, inner = _rays(shape, court)
    S.glazed(mesh, Polygon(outer, [inner]), low - 1, floor, floor + WALL, (0.55, 0.57, 0.58))
    # The roof rises from the outer wall to a ridge above the ring and falls to the court.
    rows = [(outer + (outer - inner) * 0.02, WALL), (outer + (inner - outer) * 0.38, CREST), (outer + (inner - outer) * 0.62, CREST), (inner, INNER)]
    v = np.concatenate([np.c_[p, np.full(SPOKES, floor + z)] for p, z in rows])
    i, j = np.arange(SPOKES), (np.arange(SPOKES) + 1) % SPOKES
    for k in range(3):
        a, b = k * SPOKES, (k + 1) * SPOKES
        mesh.add(v, np.concatenate([np.c_[a + i, a + j, b + j], np.c_[a + i, b + j, b + i]]), "painted_metal", METAL if k != 1 else C.PALE)
    mesh.add(np.concatenate([np.c_[inner, np.full(SPOKES, floor + WALL - 0.2)], np.c_[inner, np.full(SPOKES, floor + INNER)]]),
             np.concatenate([np.c_[j, i, SPOKES + i], np.c_[j, SPOKES + i, SPOKES + j]]), "painted_metal", C.WHITE)
    for k in range(0, SPOKES, 6):
        mesh.beam((*outer[k], floor + 0.1), (*outer[k], floor + WALL + 0.1), 0.5, 0.5, "painted_metal", C.WHITE, solid=False)
        a, b = v[k], v[SPOKES + k]
        mesh.beam(a + (0, 0, 0.12), b + (0, 0, 0.12), 0.35, 0.25, "painted_metal", C.WHITE, solid=False)


def _light_source(mesh: Mesh, ground, feature) -> None:
    """The older ring: a round hall with a lower skirt."""
    shape = C.polygon(feature)
    floor, low = C.floor_of(ground, shape)
    S.glazed(mesh, shape, low - 1, floor, floor + 6.6, (0.52, 0.50, 0.46), surface="facade")
    hall = shape.buffer(-12)
    hall = max(hall.geoms, key=lambda g: g.area) if hall.geom_type == "MultiPolygon" else hall
    middle, radius = np.asarray(hall.centroid.coords[0]), float(np.sqrt(hall.area / np.pi)) * 0.9
    mesh.lathe((*middle, floor + 6.5), [(radius, 0), (radius, 5.0), (radius + 0.6, 5.1), (radius + 0.6, 5.6)], "painted_metal", C.WHITE, segments=48)
    mesh.lathe((*middle, floor + 12.1), [(radius + 0.6, 0), (radius * 0.55, 2.2), (4.0, 3.4), (4.0, 4.8), (0, 5.4)], "roof_metal", METAL, segments=48)


def build(frame, ground, features) -> Mesh:
    mesh = Mesh()
    for feature in C.named(features, RING, "building"):
        if feature["shape"] == "area":
            _photon_source(mesh, ground, feature)
    for feature in C.named(features, OFFICES, "building", "building:part"):
        # The offices are a part of the ring on the map. Their walls stand a little outside its walls, columns and eaves.
        S.office(mesh, C.polygon(feature).buffer(1.2, join_style="mitre"), ground, 5)
    for feature in C.named(features, OLD, "building"):
        _light_source(mesh, ground, feature)
    return mesh
