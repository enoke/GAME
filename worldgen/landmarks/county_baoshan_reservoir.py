"""寶山水庫: the crest of the earth dam with its road, the stone facing on the side of the water, and the white monument with the name.

The body of the dam is in the height data. The monument was modelled after a photo; the photo does not tell where it stands, so it is put on the
flat ground beside the road at the south end of the dam.
"""

from __future__ import annotations

import numpy as np
from shapely.geometry import LineString

from ..mesh import Mesh
from . import _county_south as S
from . import _hsinchu_parts as H
from ._hsinchu_parts import tone

NAME = "寶山水庫"
POSITION = (24.74910, 121.04280)
REACH = 200.0
VIEW = ((24.74898, 121.04188), (24.74830, 121.04420))
SOURCES = [
    H.OSM,
    {"source": "Photo of the monument in Category:Baoshan Reservoir (looked at only)", "license": "facts only", "credit": "Wikimedia Commons", "url": "https://commons.wikimedia.org/wiki/Category:Baoshan_Reservoir"},
]
CREST = [(39.0, 54.0), (22.0, 42.0), (-16.0, 16.0), (-49.0, -4.0), (-82.0, -27.0), (-93.0, -35.0)]  # the road over the dam, in metres from POSITION
GAP = [(-93.0, -35.0), (-104.0, -43.0), (-119.0, -53.0), (-134.0, -63.5)]  # the road goes on over the outlet of the lake
MONUMENT, MONUMENT_FACING, TALL = (-147.0, -97.0), 325.0, 12.0
CONCRETE = tone("#a8a49a")


def _line(frame, points) -> LineString:
    x, y = frame.to_local(*POSITION)
    return LineString(np.asarray(points, float) + (float(x), float(y)))


def _crest(frame, ground) -> float:
    p = np.asarray(_line(frame, CREST).segmentize(5).coords)
    return float(np.median(ground(p[:, 0], p[:, 1])))


def site(frame, ground, features) -> list[dict]:
    x, y = frame.to_local(*POSITION)
    spot = H.spot(float(x) + MONUMENT[0], float(y) + MONUMENT[1]).buffer(8.0, 6)
    ring = lambda shape: np.asarray(shape.exterior.coords)[:-1].tolist()
    return [{"ring": ring(_line(frame, GAP).buffer(5.0, cap_style="flat", join_style="mitre")), "height": _crest(frame, ground), "fade": 1.0}, H.level(ground, ring(spot), 5.0)]


def replaces(feature: dict) -> bool:
    """The map has no building here that the model stands in for."""
    return False


def build(frame, ground, features) -> Mesh:
    mesh = Mesh()
    line = _line(frame, CREST)
    S.crest_walls(mesh, ground, _line(frame, CREST + GAP[1:]), 5.0, CONCRETE)
    slope = line.buffer(-46.0, single_sided=True, cap_style="flat").difference(line.buffer(6.2, cap_style="flat"))
    S.facing(mesh, ground, slope, 90.0, 143.8, tone("#8f8a7d"))
    _monument(mesh, frame, ground)
    return mesh


def _monument(mesh: Mesh, frame, ground) -> None:
    """Two white pillars that lean together, a panel with the name between them, the sign of the water company above."""
    x, y = frame.to_local(*POSITION)
    x, y = float(x) + MONUMENT[0], float(y) + MONUMENT[1]
    m = H.Placed(mesh, x, y, float(ground(x, y)), MONUMENT_FACING)
    white = tone("#d8d7d1")
    m.lathe((0, 0, 0), [(5.6, -0.6), (5.6, 0.08), (3.0, 0.08), (3.0, 0.24), (0.0, 0.24)], "concrete", tone("#aaa69c"), segments=36)
    for s in (-1, 1):
        rows = [(0.0, 1.42, 0.38, 0.62), (3.9, 1.16, 0.36, 0.5), (TALL - 0.55, 0.36, 0.12, 0.22)]
        rings = [[(s * a, -d, z), (s * b, -d, z), (s * b, d, z), (s * a, d, z)] for z, a, b, d in rows]
        rings[-1] = [(px, py, pz + (0.55 if abs(px) < 0.2 else 0.0)) for px, py, pz in rings[-1]]
        for low, high in zip(rings, rings[1:]):
            m.add([*low, *high], H._BOX if s < 0 else H._BOX[:, ::-1], "concrete", white)
    H.block(m, -0.78, 0.78, -0.66, 0.2, 3.9, 8.1, "concrete", tone("#e3e2dc"), bottom=True)
    for i, letter in enumerate(NAME):
        S.letters(m, letter, 0.05, -0.67, 7.15 - 1.02 * i, 0.62, tone("#6b4a36"), "kai")
    H.panel(m, H.disc(0.0, 10.55, 0.34), -0.32, "painted_metal", tone("#f0f2f2", 0.9), depth=0.14, back=True)
    blue = tone("#2f7fa8", 0.9)
    H.panel(m, H.disc(0.0, 10.55, 0.34).difference(H.disc(0.0, 10.55, 0.28)), -0.33, "painted_metal", blue, solid=False)
    H.blocks(m, [(a - 0.02, a + 0.02, -0.335, -0.32, 10.55 - k, 10.55 + k) for a, k in ((-0.14, 0.13), (0.0, 0.22), (0.14, 0.13))], "painted_metal", blue, bottom=True, solid=False)


def trees(frame, features) -> list[dict]:
    x, y = frame.to_local(*POSITION)
    m = H.Placed(Mesh(), float(x) + MONUMENT[0], float(y) + MONUMENT[1], 0.0, MONUMENT_FACING)
    return H.plants(m, "broadleaf", [(-6.0, 8.0), (-1.5, 10.0), (4.0, 8.5), (8.5, 6.0), (-9.5, 4.0)], 9.0)
