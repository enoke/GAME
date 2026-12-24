"""The temple of Guandi of Hsinchu: a front hall on a small court, two halls and the hall of Wenchang in one row, long side wings.

The map gives every hall with its outline. Heights are estimated from photos.
"""

from __future__ import annotations

import numpy as np

from ..mesh import Mesh
from . import _hsinchu_parts as H
from ._hsinchu_parts import tone

NAME = "新竹關帝廟"
POSITION = (24.80281, 120.96655)
SOURCES = [
    H.OSM,
    {"source": "Photos in Category:Hsinchu Guandi Temple (proportions and colours, looked at only)", "license": "facts only", "credit": "Wikimedia Commons", "url": "https://commons.wikimedia.org/wiki/Category:Hsinchu_Guandi_Temple"},
]
# Points inside the wings and the way they look: 270 to the right, 90 to the left
WINGS = [(-9.0, 3.0, 270.0), (-9.0, 21.0, 270.0), (9.5, 1.0, 90.0), (9.5, 20.0, 90.0)]
FRONT, MAIN, REAR, LEARNING, GENERAL, OFFICE, SHED = (0.0, -4.0), (0.0, 7.0), (0.0, 21.0), (0.0, 33.0), (-7.6, -20.0), (-8.0, -12.0), (9.5, -12.0)
CORNERS = [(-12.0, 33.0), (9.5, 34.0)]
temple = H.Precinct(POSITION, 160.5, "正殿", [FRONT, MAIN, REAR, LEARNING, GENERAL, OFFICE, SHED, *(w[:2] for w in WINGS), *CORNERS], (-12.4, 14.0, -31.0, 38.2))
site, replaces = temple.site, temple.claim.holds
RED = tone("#8e4a3e", 0.6)


def _gate(m: H.Placed, x: float, y: float) -> None:
    """The pavilion over the lane from the street: four stone piers and a small roof with four eaves."""
    for i in (-1, 1):
        for j in (-1, 1):
            H.block(m, x + i * 2.1 - 0.4, x + i * 2.1 + 0.4, y + j * 0.9 - 0.3, y + j * 0.9 + 0.3, -0.4, 2.2, "stone", H.GRANITE)
            H.column(m, x + i * 2.1, y + j * 0.9, 2.2, 1.7, 0.14, "wood", H.TEMPLE_RED)
        H.painted_beam(m, x - 2.3, x + 2.3, y + i * 0.9, 3.5)
    H.plaque(m, "關帝廟", x, y - 1.05, 2.85, 1.9, 0.62, 0.44, ground=tone("#9a2a1e"))
    H.hip_gable_roof(m, x - 3.2, x + 3.2, y - 1.9, y + 1.9, 3.95, 1.3, 0.9, lift=0.45, reach=1.8, crown=0.25, tail=0.45, ridge_height=0.35)


def build(frame, ground, features) -> Mesh:
    mesh = Mesh()
    m = temple.begin(mesh, frame, ground, features)
    temple.hall(m, temple.box(*FRONT), up=0.18, eave=3.7, rise=1.9, porch=1.5, back="open", name="關帝廟", stepped=0.35, lanterns=4, figures=0.7, bays=3, brick=tone("#a8604c"))
    temple.hall(m, temple.box(*MAIN), up=0.3, eave=4.4, rise=2.8, porch=2.6, front="open", back="open", altar=True, name="威鎮華夏", lanterns=4)
    temple.hall(m, temple.box(*REAR), up=0.3, eave=4.2, rise=2.6, porch=2.2, front="open", altar=True, figures=0.7, lanterns=4)
    temple.hall(m, temple.box(*LEARNING), up=0.3, eave=4.0, rise=2.0, porch=1.4, altar=True, name="文昌殿", figures=0.6, lanterns=2)
    temple.hall(m, temple.box(*GENERAL), eave=3.4, rise=1.6, porch=1.2, altar=True, name="岳武穆王殿", figures=0.5, lanterns=2, carved=False)
    for x, y, turn in WINGS:
        box = temple.box(x, y)
        temple.hall(m, box, turn, eave=3.3, rise=1.3, porch=1.2, bays=max(3, round((box[3] - box[2]) / 3.4)), lanterns=0, figures=0.0, plinth=0.0, carved=False)
    for x, y in CORNERS:
        temple.hall(m, temple.box(x, y), eave=3.3, rise=1.3, porch=1.0, lanterns=0, figures=0.0, plinth=0.0, carved=False)
    # The red house with an upper floor beside the front hall
    x0, x1, y0, y1 = temple.box(*OFFICE)
    H.block(m, x0, x1, y0, y1, -1.0, 6.0, "plaster", RED)
    for k in (2.2, 4.5, 6.8):
        for z in (1.0, 4.1):
            H.glazing(m.side(x1, y0, 270.0), H.opening(k, z, 1.5, 1.3), -0.05, (4, 1), tone("#4e2018"))
    H.gable_roof(H.Placed(m, x1, (y0 + y1) / 2, 0.0, 90.0), (y0 - y1) / 2 - 0.4, (y1 - y0) / 2 + 0.4, -0.6, x1 - x0 + 0.5, 6.0, 1.3, crown=0.4, tail=0.5, ridge_height=0.35)
    # A roof of red sheet metal over the scooters
    x0, x1, y0, y1 = temple.box(*SHED)
    for y in np.linspace(y0 + 0.3, y1 - 0.3, 5):
        H.block(m, x0 + 0.1, x0 + 0.2, y - 0.05, y + 0.05, 0.0, 2.5, "painted_metal", tone("#7f8482"))
    H.block(m, x1 - 0.25, x1, y0, y1, -1.0, 3.3, "brick", H.TEMPLE_BRICK)
    m.quad((x0 - 0.3, y0, 2.5), (x1, y0, 3.3), (x1, y1, 3.3), (x0 - 0.3, y1, 2.5), "roof_metal", tone("#a24a40"))
    m.quad((x0 - 0.3, y1, 2.44), (x1, y1, 3.24), (x1, y0, 3.24), (x0 - 0.3, y0, 2.44), "roof_metal", tone("#8f8a84"))
    front = temple.box(*FRONT)
    middle = (front[0] + front[1]) / 2
    H.burner(m, middle, front[2] - 4.5, 0.0, 0.9)
    for s in (-1, 1):
        H.lion(m, middle + s * 1.9, front[2] - 0.9, 0.0, -s)
    _gate(m, 2.6, -29.0)
    return mesh
