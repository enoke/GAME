"""The gate of Hsinchu Zoo on the square behind the baseball stadium, opened anew in 2019, and the round fountain inside.

The map gives the square, its edge towards the zoo and the paths. The size of the gate is estimated from photos.
The paths, trees and houses of the zoo itself come from the map with the rest of the scene.
"""

from __future__ import annotations

import numpy as np
from shapely.geometry import Polygon

from ..mesh import Mesh
from . import _hsinchu_parts as H
from ._hsinchu_parts import tone

NAME = "新竹市立動物園"
POSITION = (24.80016, 120.98010)
SOURCES = [
    H.OSM,
    {"source": "Photos in Category:Hsinchu Zoo main gate (2019) (proportions and colours, looked at only)", "license": "facts only", "credit": "Wikimedia Commons", "url": "https://commons.wikimedia.org/wiki/Category:Hsinchu_Zoo_main_gate_(2019)"},
]
FACING, FOUNTAIN = 163.0, "噴水池"
WHITE, STEEL, MESH, TIMBER, LETTERS = tone("#e6e6e2"), tone("#6e7573"), tone("#b9b7ac"), tone("#a8632f", 0.8), tone("#8c9498")


def _axes(frame) -> H.Placed:
    """The gate stands where the footway from the zoo reaches the square, a point read from the map."""
    x, y = frame.to_local(*POSITION)
    return H.Placed(Mesh(), float(x), float(y), 0.0, FACING)


def _pad() -> Polygon:
    return Polygon([(-16.0, -11.0), (16.5, -11.0), (16.5, 4.5), (-16.0, 4.5)])


def _on_map(at: H.Placed, shape) -> np.ndarray:
    return at.world([(x, y, 0.0) for x, y in shape.exterior.coords[:-1]])[:, :2]


def _pool(frame, features) -> tuple[np.ndarray, float]:
    ring = np.array(H.named(features, FOUNTAIN, ("amenity",), frame.to_local(*POSITION), 300)["points"], float)
    middle = ring.mean(0)
    return middle, float(np.hypot(*(ring - middle).T).mean())


def site(frame, ground, features) -> list[dict]:
    middle, radius = _pool(frame, features)
    basin = [(middle[0] + (radius + 0.6) * np.cos(a), middle[1] + (radius + 0.6) * np.sin(a)) for a in np.linspace(0, 2 * np.pi, 24, endpoint=False)]
    return [H.level(ground, _on_map(_axes(frame), _pad()), 10.0), H.level(ground, basin, 3.0)]


def replaces(feature: dict) -> bool:
    return False


def _fence(m: H.Placed, x0: float, x1: float, y: float, height: float) -> None:
    """Panels of expanded metal in steel frames."""
    n = max(1, round((x1 - x0) / 2.4))
    for a, b in zip(np.linspace(x0, x1, n + 1), np.linspace(x0, x1, n + 1)[1:]):
        H.block(m, a - 0.05, a + 0.05, y - 0.05, y + 0.05, -0.6, height, "painted_metal", MESH)
        H.blocks(m, [(a, b, y - 0.03, y + 0.03, z, z + 0.06) for z in (0.1, height / 2, height - 0.06)], "painted_metal", MESH, bottom=True, solid=False)
        H.blocks(m, [(x - 0.012, x + 0.012, y - 0.012, y + 0.012, 0.1, height) for x in np.arange(a + 0.2, b - 0.1, 0.2)], "painted_metal", MESH, solid=False)
        H.blocks(m, [(a, b, y - 0.01, y + 0.01, z, z + 0.02) for z in np.arange(0.5, height - 0.2, 0.4)], "painted_metal", MESH, bottom=True, solid=False)
    H.block(m, x1 - 0.05, x1 + 0.05, y - 0.05, y + 0.05, -0.6, height, "painted_metal", MESH)
    m.quad((x0, y + 0.02, 0.0), (x1, y + 0.02, 0.0), (x1, y + 0.02, 0.06), (x0, y + 0.02, 0.06), "painted_metal", MESH)


def _gate(m: H.Placed) -> None:
    H.block(m, -16.0, 16.5, -11.0, 4.5, -1.2, 0.03, "asphalt", tone("#7d7c78"))
    # Roof over the entrance: a wedge with a dark rim and a ceiling of boards
    low, high = 3.15, 3.55
    wedge = [(-11.0, -3.2), (12.0, -5.8), (12.0, 2.4), (-11.0, 2.4)]
    m.prism(wedge, low, high, "painted_metal", tone("#343a38"), top="concrete", top_colour=H.CONCRETE, bottom=True)
    m.prism([(-10.8, -3.0), (11.8, -5.5), (11.8, 2.2), (-10.8, 2.2)], low - 0.03, low + 0.02, "wood", TIMBER, bottom=True)
    H.blocks(m, [(x - 0.35, x + 0.35, -1.6, -1.45, low - 0.06, low - 0.02) for x in (-7.5, -3.5, 0.5, 4.5, 8.5)], "lamp", tone("#fff1d6", 0.9), bottom=True, solid=False)
    # Ticket office on the left, a white box above it, six passages with turnstiles on the right
    H.block(m, -10.2, 2.6, -0.4, 2.0, 0.0, low, "plaster", WHITE)
    H.block(m, -11.0, -3.6, -0.6, 2.2, high, 5.35, "plaster", WHITE)
    H.blocks(m, [(-10.6, -7.9, -0.64, -0.58, z, z + 0.07) for z in np.arange(3.8, 5.0, 0.16)], "painted_metal", tone("#9b9d99"), bottom=True, solid=False)
    H.block(m, -5.0, 0.4, -0.46, -0.38, 0.95, 2.15, "glass", H.PANE, bottom=True)
    H.blocks(m, [(x - 0.04, x + 0.04, -0.5, -0.4, 0.95, 2.15) for x in np.linspace(-5.0, 0.4, 5)] + [(-5.1, 0.5, -0.75, -0.4, 0.87, 0.95)], "painted_metal", STEEL, bottom=True)
    H.sign(m, "歡迎來到新竹市立動物園", -2.3, -0.41, 2.48, 0.30, tone("#4d5452"), "hei", depth=0.02)
    edge = np.linspace(3.4, 10.4, 7)
    for x in edge:
        H.block(m, x - 0.11, x + 0.11, -0.9, 0.5, 0.0, 1.0, "painted_metal", tone("#a5a9a8"))
    for a, b in zip(edge, edge[1:]):
        for k in (0.45, 0.65, 0.85):
            m.beam(((a + b) / 2 - 0.28, -0.2, k), ((a + b) / 2 + 0.28, -0.2, k), 0.03, 0.03, "painted_metal", STEEL, solid=False)
    for x, y in ((2.9, -0.5), (11.5, -4.4), (11.5, 1.6)):
        H.block(m, x - 0.1, x + 0.1, y - 0.1, y + 0.1, 0.0, low, "painted_metal", WHITE)
    # Name on the edge of the roof
    face = m.side(-11.0, -3.2, 360.0 - np.degrees(np.arctan2(-2.6, 23.0)))
    H.sign(face, "新竹市立動物園", 11.3, 0.1, high + 0.02, 1.02, LETTERS, "hei", depth=0.12)
    H.sign(face, "HSINCHU ZOO", 18.4, 0.1, high + 0.02, 0.80, LETTERS, "hei", depth=0.12)
    # The mesh wall runs on behind the roof, held by slanted white struts
    _fence(m, -16.0, -11.0, 2.0, 4.9)
    _fence(m, 12.0, 16.5, 2.0, 4.9)
    H.blocks(m, [(-3.6, 12.0, 1.9, 2.0, z, z + 0.07) for z in (3.7, 4.3, 4.85)], "painted_metal", MESH, bottom=True, solid=False)
    H.blocks(m, [(x - 0.012, x + 0.012, 1.93, 1.96, high, 4.9) for x in np.arange(-3.4, 12.0, 0.2)], "painted_metal", MESH, solid=False)
    for x in np.arange(-2.4, 11.0, 2.7):
        m.beam((x, -1.8, high), (x + 1.4, 1.9, 4.85), 0.08, 0.08, "painted_metal", WHITE, solid=False)
    # Low railings beside the waiting area, and benches of concrete with timber seats
    for a, b in ((-16.0, -10.4), (12.6, 16.5)):
        H.railing(m, [(a, -1.2, 0.03), (b, -1.2, 0.03)], 1.15, tone("#a9adab"), 2.0, 2)
        H.blocks(m, [(x - 0.012, x + 0.012, -1.212, -1.188, 0.1, 1.1) for x in np.arange(a + 0.15, b, 0.15)], "painted_metal", tone("#a9adab"), solid=False)
    for k in range(3):
        H.block(m, -14.6, -9.4, -4.2 - 2.6 * k, -3.2 - 2.6 * k, -0.3, 0.42, "concrete", H.CONCRETE)
        H.block(m, -14.5, -9.5, -4.15 - 2.6 * k, -3.25 - 2.6 * k, 0.42, 0.48, "wood", tone("#8a5a3a"))


def _fountain(mesh: Mesh, x: float, y: float, z: float, radius: float) -> None:
    """A round basin of stone with a bowl in the middle."""
    m = H.Placed(mesh, x, y, z, 180.0)
    m.lathe((0, 0, 0), [(radius, -0.8), (radius, 0.45), (radius + 0.08, 0.5), (radius + 0.08, 0.58), (radius - 0.42, 0.58), (radius - 0.42, 0.1)], "stone", H.GRANITE, segments=36)
    m.lathe((0, 0, 0), [(radius - 0.4, 0.34), (0.0, 0.34)], "glass", H.WATER, segments=36)
    m.lathe((0, 0, 0), [(0.7, 0.0), (0.55, 0.5), (0.32, 0.8), (0.32, 1.3), (1.5, 1.62), (1.55, 1.7), (1.35, 1.66), (0.25, 1.5), (0.2, 2.1), (0.7, 2.3), (0.72, 2.35), (0.0, 2.3)], "stone", H.PALE, segments=20)


def build(frame, ground, features) -> Mesh:
    mesh = Mesh()
    at = _axes(frame)
    rim = _on_map(at, _pad())
    _gate(H.Placed(mesh, *at.origin[:2], H.levels(ground, rim)[0], FACING))
    middle, radius = _pool(frame, features)
    turn = np.linspace(0, 2 * np.pi, 12)
    z = float(np.median(ground(middle[0] + radius * np.cos(turn), middle[1] + radius * np.sin(turn))))
    _fountain(mesh, *middle, z, radius)
    return mesh
