"""The six wind turbines of Taipower on the shore of Xiangshan. They stand where the map shows them, turning into the north-east monsoon."""

from __future__ import annotations

import numpy as np

from ..mesh import Mesh
from . import _coast as C

NAME = "香山風力發電機"
POSITION = (24.76161, 120.90461)
REACH = 4000.0  # six turbines in a row along the coast
SOURCES = [
    {**C.MAP, "url": "https://www.openstreetmap.org/node/2341005136"},
    {"source": "香山風力：六部，每部 2,000 瓩", "license": "facts only", "credit": "台灣電力公司", "url": "https://www.taipower.com.tw/"},
]
# From the map, because the scene keeps no power stations: nodes 1673767170, 1851122710, 1851122714, 2341005135, 2341005136, 3716396701.
TOWERS = ((24.73484, 120.88030), (24.73726, 120.88360), (24.73993, 120.88720), (24.74582, 120.89917), (24.76161, 120.90461), (24.76305, 120.90346))
HUB, BLADE = 67.0, 40.0  # usual sizes of a 2 MW machine of those years; Taipower does not publish these
WIND = 35.0  # degrees from north
WHITE = (0.60, 0.61, 0.62)


def replaces(feature: dict) -> bool:
    return False


def _turbine(mesh: Mesh, x: float, y: float, z: float, start: float) -> None:
    mesh.lathe((x, y, z - 1.5), [(4.6, 0), (4.6, 1.8), (2.1, 1.85)], "concrete", C.CONCRETE, segments=20, smooth=False)
    mesh.lathe((x, y, z), [(2.05, 0), (1.95, 8), (1.6, 34), (1.2, HUB - 1.6)], "painted_metal", WHITE, segments=24)
    out = np.array([np.sin(np.radians(WIND)), np.cos(np.radians(WIND)), 0.0])
    side = np.array([-out[1], out[0], 0.0])
    up = np.array([0, 0, 1.0])
    top = np.array([x, y, z + HUB])
    mesh.beam(top - out * 6.2, top + out * 2.6, 3.2, 3.4, "painted_metal", WHITE)
    hub = top + out * 4.2
    rings = [(0.0, 1.45), (1.0, 1.35), (1.9, 0.75), (2.3, 0.05)]
    q = np.linspace(0, 2 * np.pi, 13)
    v = np.concatenate([[hub + out * (d - 1.2) + (side * np.cos(a) + up * np.sin(a)) * r for a in q] for d, r in rings])
    mesh.add(v, [f for i in range(3) for j in range(12) for f in ([i * 13 + j, i * 13 + j + 14, i * 13 + j + 1], [i * 13 + j, i * 13 + j + 13, i * 13 + j + 14])], "painted_metal", WHITE, smooth=True)
    for turn in np.radians(start + np.array([0, 120, 240])):
        along = side * np.cos(turn) + up * np.sin(turn)
        across = -side * np.sin(turn) + up * np.cos(turn)
        # Round at the root, widest at a fifth of the length, thin at the tip.
        stations = [(1.0, 0.9, 0.9), (4.0, 1.4, 0.8), (8.5, 3.2, 0.55), (22.0, 1.9, 0.3), (34.0, 1.1, 0.16), (BLADE, 0.25, 0.05)]
        cut = np.array([[hub + along * r + across * w * a + out * d * b for a, b in ((0.35, -0.5), (0.35, 0.5), (-0.65, 0.12), (-0.65, -0.12))] for r, w, d in stations]).reshape(-1, 3)
        faces = []
        for i in range(len(stations) - 1):
            for j in range(4):
                a, b = i * 4 + j, i * 4 + (j + 1) % 4
                faces += [[a, b, b + 4], [a, b + 4, a + 4], [a, b + 4, b], [a, a + 4, b + 4]]
        mesh.add(cut, faces, "painted_metal", WHITE, solid=False)


def build(frame, ground, features) -> Mesh:
    mesh = Mesh()
    for i, spot in enumerate(TOWERS):
        x, y = (float(v) for v in frame.to_local(*spot))
        # A small scene cuts some of them off. A larger one shows all six.
        if _inside(ground, x, y):
            _turbine(mesh, x, y, max(float(ground(x, y)), 0.0), 17.0 + 41.0 * i)
    return mesh


def _inside(ground, x: float, y: float) -> bool:
    """Whether the terrain goes on 60 m past this spot: beyond its edge, ground() only repeats the last value."""
    out = np.array([1.0 if x > 0 else -1.0, 0.0]) if abs(x) > abs(y) else np.array([0.0, 1.0 if y > 0 else -1.0])
    row = np.array([x, y]) + out * np.linspace(0, 60, 7)[:, None]
    return bool(np.ptp(np.asarray(ground(row[:, 0], row[:, 1]), float)) > 1e-3)
