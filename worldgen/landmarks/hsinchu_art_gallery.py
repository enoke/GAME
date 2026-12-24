"""The Hsinchu City Art Gallery: the brick office of the old town of Hsinchu with its arched stone porch.

The outline comes from the map; heights and openings were measured in a front view, with the mapped width as scale.
"""

from __future__ import annotations

import numpy as np

from ..mesh import Mesh
from . import _hsinchu_parts as H
from ._hsinchu_parts import tone

NAME = "新竹市美術館暨開拓館"
POSITION = (24.80629, 120.9701)
FLOODLIGHT = 0.35
SOURCES = [
    H.OSM,
    {"source": "Photos in Category:Hsinchu City Art Gallery and Reclamation Hall (proportions and colours, looked at only)", "license": "facts only", "credit": "Wikimedia Commons", "url": "https://commons.wikimedia.org/wiki/Category:Hsinchu_City_Art_Gallery_and_Reclamation_Hall"},
]
BRICK, STONE, PORTAL, FRAME = tone("#ab6350", 0.8), tone("#a39c8d"), tone("#c0bbae"), tone("#5a3128")
EAVE = 8.8


def _plot(features) -> H.Plot:
    return H.plot(H.named(features, NAME)["points"], 325.0)  # the front looks to Zhongyang Road


def site(frame, ground, features) -> list[dict]:
    return [H.level(ground, _plot(features).ring(3.0), 5.0)]


def replaces(feature: dict) -> bool:
    return feature["kind"] == "building" and feature["tags"].get("name") == NAME


def trees(frame, features) -> list[dict]:
    flat = _plot(features).placed(Mesh(), 0.0)
    return H.plants(flat, "royal_palm", [(-9.6, -3.4), (-6.8, -3.6), (7.4, -3.6), (10.0, -3.4)], 11.0) + H.plants(flat, "shrub", [(s * x, -1.2) for s in (-1, 1) for x in np.arange(9.5, 13.6, 1.1)], 0.9)


def _windows(m: Mesh, x0: float, x1: float, rows, trim: bool = True) -> None:
    """A brick wall with windows given as (middle, sill, width, height)."""
    H.wall(m, (x0, 0.0, x1, EAVE), [H.opening(*r) for r in rows], "brick", BRICK, reveal=0.2, bars=(3, 5), frame=FRAME, edge=("stone", STONE))
    H.moulding(m, x0, x1, [(0.0, 1.0, 0.10), (EAVE - 0.72, EAVE - 0.45, 0.06), (EAVE - 0.2, EAVE, 0.16)], "stone", STONE, ends=False)
    if trim:
        for x, z, w, h in rows:
            H.blocks(m, [(x - w / 2 - 0.12, x + w / 2 + 0.12, -0.10, 0.0, z - 0.2, z), (x - w / 2 - 0.12, x + w / 2 + 0.12, -0.05, 0.0, z + h, z + h + 0.28)], "stone", STONE, bottom=True)


def _portal(m: H.Placed) -> None:
    """The stone porch: a round arch between piers, a stepped top with a wreath, steps in front."""
    w, out, top = 3.25, 2.7, 6.0
    gate = H.arch(0, -0.3, 3.0, 4.4)
    outline = H.Polygon([(-w, -0.3), (w, -0.3), (w, top), (2.1, top), (2.1, top + 0.32), (-2.1, top + 0.32), (-2.1, top), (-w, top)])
    H.panel(m, outline.difference(gate), -out, "stone_blocks", PORTAL, depth=0.7, back=True)
    for s in (-1, 1):
        at = m.side(s * w, -out if s > 0 else 0.0, 270.0 if s > 0 else 90.0)
        side = H.Polygon([(0, -0.3), (out, -0.3), (out, top), (0, top)]).difference(H.arch(out / 2, 0.9, 1.3, 2.7))
        H.panel(at, side, 0.0, "stone_blocks", PORTAL, depth=0.6, back=True)
        H.blocks(m, [(*sorted((s * 2.25, s * 3.1)), -out - 0.12, -out, 0.0, 0.9), (*sorted((s * 2.3, s * 3.05)), -out - 0.1, -out, 5.1, 5.7), (*sorted((s * 2.45, s * 2.9)), -out - 0.08, -out, 3.6, 5.0)], "stone", STONE, bottom=True)
    H.block(m, -w + 0.5, w - 0.5, -out + 0.5, 0.0, 5.2, 5.5, "plaster", tone("#d8d2c4"), bottom=True)
    H.block(m, -w, w, -out, 0.0, -1.0, 0.45, "stone", STONE)
    H.stairs(m, -2.0, 2.0, -out, 0.0, 0.45, "stone", tone("#b9b2a4"), rise=0.15)
    ring = H.disc(0, 5.55, 0.55).difference(H.disc(0, 5.55, 0.40))
    H.panel(m, ring, -out - 0.12, "stone", STONE, depth=0.12, solid=False)
    H.block(m, -0.16, 0.16, -out - 0.1, -out, 4.1, 5.0, "stone", STONE, bottom=True)
    for s in (-1, 1):
        H.block(m, s * 1.9 - 0.14, s * 1.9 + 0.14, -out - 0.26, -out, 2.6, 3.1, "lamp", tone("#ffe6b8", 0.8), bottom=True, solid=False)


def build(frame, ground, features) -> Mesh:
    mesh = Mesh()
    plot = _plot(features)
    m = plot.placed(mesh, H.levels(ground, plot.ring())[0] + 0.05)
    w, d, step = plot.width / 2, plot.depth, 0.45
    inner = w - 4.1
    H.block(m, -w, w, step, d, -1.4, 0.0, "stone", STONE)
    # Front: two wings that stand out a little, two bays with doors under curved hoods, the porch in the middle
    for s in (-1, 1):
        a, b = sorted((s * inner, s * w))
        c = (a + b) / 2
        _windows(m, a, b, [(c + k, z, 0.85, 2.6) for k in (-0.75, 0.75) for z in (1.55, 5.45)])
        H.block(m, a, b, 0.0, step, -1.4, 0.0, "stone", STONE)
        turn = m.side(s * inner, 0.0 if s < 0 else step, 270.0 if s < 0 else 90.0)
        H.wall(turn, (0, 0, step, EAVE), [], "brick", BRICK)
        at = H.Placed(m, 0, step, 0, 180.0)
        a, b = sorted((s * 1.9, s * inner))
        door = s * 5.9
        rows = [(door, 5.45, 1.75, 2.6), (door - 2.35, 5.45, 0.8, 2.6), (door + 2.35, 5.45, 0.8, 2.6), (door - 2.35, 1.55, 0.8, 2.6), (door + 2.35, 1.55, 0.8, 2.6)]
        _windows(at, a, b, [r for r in rows if a + 0.5 < r[0] < b - 0.5])
        H.panel(at, H.arch(door, 0.45, 2.1, 3.0, rise=0.5), -0.03, "wood", tone("#6b3428"), depth=0.03)
        H.glazing(at, H.arch(door, 0.55, 1.8, 2.75, rise=0.4), -0.06, (4, 5), FRAME)
        hood = [(door + x, 3.95 + 0.62 * np.cos(np.clip(x / 2.1, -1, 1) * np.pi / 2)) for x in np.linspace(-2.1, 2.1, 13)]
        H.panel(at, H.Polygon([*hood, *[(x, z - 0.16) for x, z in hood[::-1]]]), -0.95, "roof_metal", tone("#5c6157"), depth=0.95, back=True)
        for k in (-1.7, 1.7):
            H.blocks(at, [(door + k - 0.1, door + k + 0.1, -0.7, 0.0, 3.75, 3.95), (door + k - 0.1, door + k + 0.1, -0.2, 0.0, 3.2, 3.8)], "stone", STONE, bottom=True)
        H.stairs(at, door - 1.3, door + 1.3, 0.0, 0.0, 0.45, "stone", STONE, rise=0.15)
    middle = H.Placed(m, 0, 0.2, 0, 180.0)
    _windows(middle, -1.9, 1.9, [(0.0, 6.6, 1.9, 1.5)])
    H.panel(middle, H.opening(0, 0.45, 1.8, 3.0), -0.04, "wood", tone("#7a3226"), depth=0.04)
    H.glazing(middle, H.opening(0, 1.5, 1.5, 1.8), -0.07, (4, 3), FRAME)
    for s in (-1, 1):
        H.wall(m.side(s * 1.9, 0.2 if s > 0 else step, 270.0 if s > 0 else 90.0), (0, 0, step - 0.2, EAVE), [], "brick", BRICK)
    _portal(m)
    # Ends and back
    for turn, x, y, length in ((270.0, w, 0.0, d), (90.0, -w, d, d), (180.0, w, d, 2 * w)):
        at = m.side(x, y, turn)
        n = round(length / 3.6)
        _windows(at, 0, length, [(length * (k + 0.5) / n, z, 1.2, 2.6) for k in range(n) for z in (1.55, 5.45)])
    o = 0.75
    slope = 0.5
    H.joined_roof(m, [(-w - o, w + o, step - o, d + o), (-w - o, -inner + o, -o, d + o), (inner - o, w + o, -o, d + o)], EAVE, slope, colour=tone("#4d4e52"), edge=tone("#8d8579"))
    for s in (-1, 1):  # low round dormers
        y = step + 2.4
        z = EAVE + slope * (y + o - step)
        H.panel(H.Placed(m, 0, y, 0, 180.0), H.arch(s * 5.3, z - 0.7, 1.7, 1.45, rise=0.7), 0.0, "roof_metal", tone("#7b3f35"), depth=2.6)
        H.panel(H.Placed(m, 0, y, 0, 180.0), H.arch(s * 5.3, z - 0.05, 1.0, 0.55, rise=0.4), -0.03, "wood", H.DARK, solid=False)
    # A sign on the lawn, and red paving up to the street
    H.block(m, -w - 1.0, w + 1.0, -6.5, 0.0, -0.8, 0.02, "cobble", tone("#a4665a"))
    H.block(m, 4.2, 7.4, -5.2, -4.9, 0.0, 1.0, "stone", H.DARK)
    H.sign(m, "新竹市美術館", 5.8, -5.2, 0.42, 0.34, tone("#e8e4da"), "hei")
    return mesh
