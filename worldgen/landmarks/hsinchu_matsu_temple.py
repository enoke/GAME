"""The inner temple of Mazu (Nei Tianhou) on Ximen Street: a front hall, a small court with covered ways, the main hall.

The map gives the halls with their outlines. No free photo of the outside was found: heights, colours and
decoration follow the other temples of the old town.
"""

from __future__ import annotations

from ..mesh import Mesh
from . import _hsinchu_parts as H
from ._hsinchu_parts import tone

NAME = "新竹內天后宮"
POSITION = (24.80085, 120.96205)
SOURCES = [H.OSM]
CANOPY, FRONT, LEFT, RIGHT, MAIN = (0.0, -5.0), (0.0, 3.5), (-4.0, 12.0), (4.0, 12.0), (0.0, 22.0)
temple = H.Precinct(POSITION, 146.0, "三川殿", [CANOPY, FRONT, LEFT, RIGHT, MAIN], (-5.9, 6.6, -12.4, 28.6))
site, replaces = temple.site, temple.claim.holds


def build(frame, ground, features) -> Mesh:
    mesh = Mesh()
    m = temple.begin(mesh, frame, ground, features)
    temple.hall(m, temple.box(*FRONT), up=0.15, eave=4.0, rise=1.7, porch=1.6, back="open", name="天后宮", stepped=0.3, lanterns=4, figures=0.7)
    temple.hall(m, temple.box(*MAIN), up=0.3, eave=4.6, rise=2.5, porch=2.4, front="open", altar=True, name="內天后宮", lanterns=4)
    H.corridor(m, temple.box(*LEFT), 3.5, 1.0)
    H.corridor(m, temple.box(*RIGHT), 3.5, -1.0)
    # The steel roof over the forecourt keeps the rain off the front hall
    x0, x1, y0, y1 = temple.box(*CANOPY)
    steel, middle = tone("#7b8380"), (x0 + x1) / 2
    y1 -= 1.2  # clear of the eaves
    for x in (x0 + 0.15, x1 - 0.15):
        for y in (y0 + 0.3, (y0 + y1) / 2, y1 - 0.3):
            H.block(m, x - 0.09, x + 0.09, y - 0.09, y + 0.09, 0.0, 5.0, "painted_metal", steel)
        m.beam((x, y0, 5.0), (x, y1, 5.0), 0.14, 0.24, "painted_metal", steel)
    for y in (y0 + 0.3, (y0 + y1) / 2, y1 - 0.3):
        for x in (x0, x1):
            m.beam((x, y, 5.05), (middle, y, 6.1), 0.12, 0.2, "painted_metal", steel)
    for a, b, za, zb in ((x0 - 0.3, middle, 5.1, 6.25), (middle, x1 + 0.3, 6.25, 5.1)):
        m.quad((a, y0 - 0.3, za), (b, y0 - 0.3, zb), (b, y1 + 0.2, zb), (a, y1 + 0.2, za), "roof_metal", tone("#9fa8a4"))
        m.quad((a, y1 + 0.2, za - 0.05), (b, y1 + 0.2, zb - 0.05), (b, y0 - 0.3, zb - 0.05), (a, y0 - 0.3, za - 0.05), "roof_metal", tone("#cdd2cd"))
    H.burner(m, middle, y0 + 3.0, 0.0, 0.9)
    return mesh
