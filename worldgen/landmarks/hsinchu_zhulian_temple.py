"""Zhulian Temple, the temple of Guanyin in the south of the old town: a wide front with raised roofs, the hall behind it and two towers.

The map gives every hall with its outline. Heights are estimated from photos.
"""

from __future__ import annotations

import numpy as np

from ..mesh import Mesh
from . import _hsinchu_parts as H
from ._hsinchu_parts import tone

NAME = "新竹竹蓮寺"
POSITION = (24.79893, 120.97009)
FLOODLIGHT = 0.12
SOURCES = [
    H.OSM,
    {"source": "Photos in Category:Hsinchu Zhulian Temple (proportions and colours, looked at only)", "license": "facts only", "credit": "Wikimedia Commons", "url": "https://commons.wikimedia.org/wiki/Category:Hsinchu_Zhulian_Temple"},
]
FRONT, MAIN, REAR = (0.0, 3.8), (0.0, 18.0), (0.0, 29.5)
SIDES = [(-12.5, 13.0), (12.3, 13.0)]
BACK = [(7.3, 23.0), (-7.7, 23.0)]
LODGES = [(-12.7, -6.0), (12.8, -4.0)]
OVEN = (12.7, -13.4)
temple = H.Precinct(POSITION, 218.6, "三川殿", [FRONT, MAIN, REAR, *SIDES, *BACK, *LODGES, OVEN], (-15.6, 15.6, -16.4, 31.0))
site, replaces = temple.site, temple.claim.holds
ORANGE, STONE = tone("#c98a4a", 0.7), tone("#8f8b80")
TRIM = (tone("#c98a4a", 0.7), H.RIDGE_CREAM, H.RIDGE_GREEN)


def _tower(m: H.Placed, box, height: float) -> None:
    """A side building of three floors: open below, red brick above, a roof with four eaves."""
    x0, x1, y0, y1 = box
    H.block(m, x0, x1, y1 - 0.4, y1, 0.0, height, "brick", H.TEMPLE_BRICK)
    for x in (x0 + 0.3, x1 - 0.3):
        for y in np.linspace(y0 + 0.4, y1 - 0.5, 3):
            H.block(m, x - 0.28, x + 0.28, y - 0.28, y + 0.28, -0.6, 3.6, "stone", STONE)
    H.block(m, x0, x1, y0 + 0.1, y1, 3.6, 4.1, "stone", STONE, bottom=True)
    H.painted_beam(m, x0 + 0.4, x1 - 0.4, y0 + 0.08, 3.1, 0.5)
    H.skirt_roof(m, x0 - 0.7, x1 + 0.7, y0 - 0.7, y1 + 0.5, 4.3, 1.2, 0.8, ORANGE, lift=0.4, reach=1.6, colours=TRIM)
    a, b, c, d = x0 + 0.5, x1 - 0.5, y0 + 0.6, y1 - 0.4
    H.block(m, a, b, c, d, 4.1, height, "brick", tone("#7a5548", 0.62))
    for at, wide in ((m.side(a, c - 0.02, 0.0), b - a), (m.side(b + 0.02, c, 270.0), d - c), (m.side(a - 0.02, d, 90.0), d - c)):
        for k in np.linspace(wide * 0.27, wide * 0.73, 2):
            H.glazing(at, H.opening(k, 5.6, wide * 0.3, 1.2), 0.0, (3, 2), tone("#5e1d13"))
            H.glazing(at, H.opening(k, height - 1.7, wide * 0.3, 1.1), 0.0, (3, 2), tone("#5e1d13"))
        H.moulding(at, 0.0, wide, [(height - 2.3, height - 2.1, 0.08)], "plaster", H.RIDGE_CREAM)
    H.hip_gable_roof(m, x0 - 0.6, x1 + 0.6, y0 - 0.5, y1 + 0.4, height, 1.7, 1.1, ORANGE, lift=0.6, reach=2.0, crown=0.35, tail=0.6, ridge_height=0.42, colours=TRIM)


def build(frame, ground, features) -> Mesh:
    mesh = Mesh()
    m = temple.begin(mesh, frame, ground, features, ("stone", tone("#9a968c")))
    up = 0.48
    x0, x1, y0, y1 = temple.box(*FRONT)
    core = temple.box(*MAIN)
    # The front hall is as wide as the main hall; open passages join it to the towers at both ends
    H.stairs(m, core[0] - 1.0, core[1] + 1.0, y0 - 0.05, 0.0, up, "stone", tone("#b9b3a5"), run=0.36)
    temple.hall(m, (core[0], core[1], y0, y1), up=up, eave=4.6, rise=2.1, porch=2.2, back="open", name="竹蓮寺", stepped=0.55, lanterns=6, figures=1.1, plinth=0.0, brick=STONE, roof=ORANGE)
    for a, b in ((x0 + 5.4, core[0]), (core[1], x1 - 5.4)):
        H.block(m, a, b, y0 + 0.6, y1, -0.6, up, "stone", H.GRANITE)
        H.painted_beam(m, a, b, y0 + 0.9, 3.3)
        H.gable_roof(m, a - 0.1, b + 0.1, y0 - 0.1, y1, 3.8, 1.5, ORANGE, crown=0.0, tail=0.05, ridge_height=0.4, gable=None, colours=TRIM)
        H.stairs(m, a, b, y0 + 0.6, 0.0, up, "stone", tone("#b9b3a5"))
    for box in ((x0, x0 + 5.4, y0, y1), (x1 - 5.4, x1, y0, y1)):
        _tower(m, box, 9.6)
    temple.hall(m, core, up=up, eave=5.4, rise=3.6, porch=3.0, front="open", altar=True, raised=1.1, lanterns=6, figures=1.0, plinth=0.0, brick=STONE, roof=ORANGE)
    for (x, y), name in zip(SIDES, ("境主殿", "註生殿")):
        temple.hall(m, temple.box(x, y), up=up, eave=4.2, rise=1.8, porch=1.6, altar=True, name=name, lanterns=2, figures=0.5, plinth=0.0, brick=STONE, roof=ORANGE, carved=False)
    for x, y in BACK:
        temple.hall(m, temple.box(x, y), up=up, eave=4.2, rise=1.7, porch=1.2, lanterns=0, figures=0.0, plinth=0.0, brick=STONE, roof=ORANGE, carved=False)
    # The house at the back closes the temple with two plain floors
    _, shape = temple.outline(*REAR)
    H.slab(m, shape, -1.0, 7.2, "plaster", tone("#b9a48c"), top="concrete", top_colour=H.CONCRETE)
    for (x, y), turn, tall in zip(LODGES, (270.0, 90.0), (6.4, 6.4)):
        a, b, c, d = temple.box(x, y)
        H.block(m, a, b, c, d, -1.0, tall, "plaster", tone("#93513f", 0.6))
        at, long = (m.side(b, c, 270.0), d - c) if turn == 270.0 else (m.side(a, d, 90.0), d - c)
        for k in np.linspace(long * 0.2, long * 0.8, 3):
            H.glazing(at, H.opening(k, 0.1, 2.0, 2.4), -0.05, (3, 1), tone("#5e1d13"))
            H.glazing(at, H.opening(k, 4.0, 1.5, 1.4), -0.05, (3, 2), tone("#5e1d13"))
        H.gable_roof(H.Placed(m, *((b, (c + d) / 2) if turn == 270.0 else (a, (c + d) / 2)), 0.0, 180.0 + turn), -long / 2 - 0.4, long / 2 + 0.4, -0.8, b - a + 0.4, tall, 1.6, ORANGE, crown=0.45, tail=0.6, ridge_height=0.4, colours=TRIM)
        H.gable_roof(H.Placed(m, *((b, (c + d) / 2) if turn == 270.0 else (a, (c + d) / 2)), 0.0, 180.0 + turn), -long / 2, long / 2, -1.5, 0.3, 3.0, 0.55, ORANGE, crown=0.0, tail=0.05, ridge_height=0.2, gable=None, colours=TRIM)
    # Round oven for paper offerings with a roof in three tiers
    a, b, c, d = temple.box(*OVEN)
    x, y, r = (a + b) / 2, (c + d) / 2, (b - a) / 2
    m.lathe((x, y, -0.3), [(r, 0), (r, 1.0), (r * 0.8, 1.1), (r * 0.8, 3.0), (r * 0.9, 3.1)], "stone", STONE, segments=8, smooth=False)
    for z, k in ((2.7, 1.0), (4.0, 0.75), (5.1, 0.5)):
        m.lathe((x, y, z), [(r * 1.25 * k, 0), (r * 1.2 * k, 0.08), (r * 0.6 * k, 0.55), (r * 0.55 * k, 1.35), (0.02, 1.4)], "roof_tiles", ORANGE, segments=8, smooth=False)
    H.burner(m, 0.0, -9.0, 0.0, 1.25, tone("#8a7a3e"))
    # A low wall with a railing keeps the street out, open at both flights of steps
    for a, b in ((-15.4, -10.2), (-6.4, 6.0), (10.0, 10.6)):
        H.block(m, a, b, -16.3, -16.0, -1.0, 0.75, "stone", H.GRANITE)
        H.railing(m, [(a, -16.15, 0.75), (b, -16.15, 0.75)], 0.5, bars=2)
    for x in (-10.0, 10.0):
        m.lathe((x, -14.8, 0.0), [(0.22, 0), (0.22, 0.5), (0.09, 0.6), (0.08, 5.6)], "painted_metal", tone("#9c2a20"), segments=8)
        for k in range(6):
            q = np.array([np.cos(k * np.pi / 3), np.sin(k * np.pi / 3)])
            m.beam((x, -14.8, 5.5), (x + q[0] * 0.9, -14.8 + q[1] * 0.9, 5.7), 0.05, 0.05, "painted_metal", tone("#9c2a20"), solid=False)
            m.lathe((x + q[0] * 0.9, -14.8 + q[1] * 0.9, 5.15), [(0.05, 0), (0.17, 0.08), (0.19, 0.42), (0.04, 0.55)], "lamp", tone("#ffe2b0", 0.9), segments=6, solid=False)
    return mesh
