"""The old Catholic church of Hukou, 老湖口天主堂: a gabled hall of the 1960s behind thin upright fins, on a terrace above the west end of the old street."""

from __future__ import annotations

import numpy as np
from shapely.geometry import Polygon, box
from shapely.ops import unary_union

from ..geo import LocalFrame
from ..mesh import Mesh
from . import _county_north as N
from . import _hsinchu_parts as H
from ._hsinchu_parts import tone

NAME = "老湖口天主堂"
POSITION = (24.876574, 121.055193)
REACH = 60.0
VIEW = ((24.876845, 121.055215), (24.876600, 121.055193))
SOURCES = [
    H.OSM, N.SURVEY,
    {"source": "老湖口天主堂：滿思謙神父主持，1965 年落成，歷史建築，彩繪玻璃 36 面", "license": "facts only", "credit": "文化部國家文化資產網", "url": "https://nchdb.boch.gov.tw/"},
    {"source": "Photo 老湖口天主堂 (fins, windows with lozenges, canopies, colours; heights are estimated from it, looked at only)", "license": "facts only", "credit": "Wikimedia Commons", "url": "https://commons.wikimedia.org/wiki/Category:Hukou_Old_Street"},
]
KEY = "county_hukou_church"
HALF, DEPTH, EAVE, APEX = 6.1, 24.1, 6.4, 10.4
FINS = [1.6, 3.05, 4.4, 5.45, HALF - 0.08]
RECESS = 0.9
DROP = 2.7  # from the terrace down to the yard at the gate
WALL, FIN, BASE = tone("#7b8a9e"), tone("#c3c8cd"), tone("#d9bf86")
BLUE, RED, OAK = (0.02, 0.05, 0.30), (0.33, 0.06, 0.05), tone("#7a5a34")
replaces = N.marked(KEY)


def amend(features: list[dict]) -> None:
    N.mark(features, KEY, "老湖口天主堂文物館", [(0.0, 0.0)])
    N.paved(features, KEY, N.find(features, "老湖口天主堂文物館"), (0.0, 0.0), lambda: [N.corners(_axes(LocalFrame(*POSITION), Mesh()), *ring) for ring in ((-9.0, 10.0, -14.0, -2.0), (-HALF, HALF, 0.0, DEPTH))])


def _axes(frame, mesh: Mesh, z: float = 0.0) -> H.Placed:
    """Front on y = 0. It looks north."""
    x, y = frame.to_local(*POSITION)
    return H.Placed(mesh, x, y + 12.05, z, 0.0)


def _top(x) -> np.ndarray:
    return APEX - np.abs(x) * (APEX - EAVE) / HALF


def _pane(m: H.Placed, x: float, low: float, w: float, high: float, y: float, rows: int = 4) -> None:
    """A tall window: panes of blue glass with a red lozenge in each, wooden bars."""
    H.panel(m, H.opening(x, low, w, high - low), y, "glass", BLUE, solid=False)
    step = (high - low) / rows
    z = low + step * np.arange(rows)
    for k in z:
        H.panel(m, Polygon([(x - w * 0.3, k + step / 2), (x, k + step * 0.3), (x + w * 0.3, k + step / 2), (x, k + step * 0.7)]), y - 0.01, "glass", RED, solid=False)
        for s in (-1, 1):
            H.panel(m, Polygon([(x + s * w / 2, k), (x + s * w / 2, k + step * 0.3), (x + s * w * 0.12, k)][::s]), y - 0.01, "glass", RED, solid=False)
        N.bars(m, [(x - w / 2, y - 0.03, k + step / 2), (x + w / 2, y - 0.03, k + step / 2)] * 2, [(x, y - 0.03, k + 0.03), (x, y - 0.03, k + 0.03), (x, y - 0.03, k + step - 0.03), (x, y - 0.03, k + step - 0.03)], 0.03, 0.03, "wood", OAK, solid=False)
    H.blocks(m, [(x - w / 2 - 0.05, x + w / 2 + 0.05, y - 0.07, y, k - 0.04, k + 0.04) for k in [*z, high]] + [(x + s * w / 2 - 0.05, x + s * w / 2 + 0.05, y - 0.07, y, low, high) for s in (-1, 1)], "wood", OAK, solid=False)


def _hall(m: H.Placed) -> None:
    """The church itself, floor on z = 0."""
    H.block(m, -HALF, HALF, 0.0, DEPTH, -4.2, 0.0, "stone", tone("#8d8a84"))
    gable = Polygon([(-HALF, 0), (HALF, 0), (HALF, EAVE), (0, APEX), (-HALF, EAVE)])
    bays = [(s * (a + b) / 2, b - a - 0.42) for a, b in zip(FINS[:3], FINS[1:4]) for s in (-1, 1)]
    door = H.opening(bays[3][0], 0.0, 1.0, 2.3)
    lights = [H.opening(x, 1.35, w, 3.5) for i, (x, w) in enumerate(bays) if i != 3]
    H.panel(m, gable.difference(unary_union([door, *lights])), RECESS, "plaster", WALL, depth=0.25, back=True)
    H.panel(m, box(-HALF, 0, HALF, 1.25).difference(unary_union([door, *lights])), RECESS - 0.06, "plaster", BASE, depth=0.06)
    for i, (x, w) in enumerate(bays):
        if i != 3:
            _pane(m, x, 1.35, w, 4.85, RECESS + 0.12)
    # The door stands open below two thin slabs
    x, _ = bays[3]
    H.blocks(m, [(x + 0.46, x + 0.52, RECESS - 0.95, RECESS, 0.02, 2.3)], "wood", tone("#7d3b22"), bottom=True)
    H.blocks(m, [(x + 0.44, x + 0.54, RECESS - 0.9 + 0.44 * k, RECESS - 0.55 + 0.44 * k, z, z + 0.36) for k in (0, 1) for z in (0.15, 0.6, 1.05, 1.5, 1.88)], "wood", tone("#64301c"), solid=False)
    H.blocks(m, [(x - 0.62, x + 0.62, -0.45, RECESS, 2.62, 2.72), (x - 0.62, x + 0.62, -0.75, RECESS, 3.12, 3.22), (x - 0.4, x + 0.4, 0.2, RECESS, 5.0, 5.08)], "concrete", FIN, bottom=True)
    # Fins up to the slab of the roof
    for f in FINS:
        for s in (-1, 1):
            top = _top(f - 0.08)
            H.block(m, s * f - 0.08, s * f + 0.08, 0.0, RECESS, 1.25, top, "plaster", FIN)
            H.block(m, s * f - 0.10, s * f + 0.10, -0.03, RECESS, 0.0, 1.25, "plaster", BASE)
    for side, turn in ((-HALF, 90.0), (HALF, 270.0)):
        at = m.side(side, DEPTH if turn == 90.0 else 0.0, turn)
        # In these axes the wall runs along x from 0 to DEPTH, and its fins stand on y = 0
        x = np.linspace(RECESS, DEPTH, 16)
        holes = [H.opening((a + b) / 2, 1.35, 0.95, 3.9) for a, b in list(zip(x, x[1:]))[1:-1:2]]
        H.panel(at, box(0, 0, DEPTH, EAVE).difference(unary_union(holes)), 0.55, "plaster", WALL, depth=0.25, back=True)
        H.panel(at, box(0, 0, DEPTH, 1.25), 0.49, "plaster", BASE, depth=0.06)
        H.blocks(at, [(k - 0.07, k + 0.07, 0.0, 0.55, 1.25, EAVE) for k in x], "plaster", FIN)
        H.blocks(at, [(k - 0.09, k + 0.09, -0.02, 0.55, 0.0, 1.25) for k in x], "plaster", BASE)
        for hole in holes:
            _pane(at, hole.centroid.x, 1.35, 0.95, 5.25, 0.67)
    H.panel(m, gable, DEPTH - 0.25, "plaster", WALL, back=True)
    H.panel(m.side(0.0, DEPTH, 180.0), gable, 0.0, "plaster", WALL)
    # Roof slab with a visible edge, tiles above
    for y0, y1, lift, surface, colour in ((-0.18, DEPTH + 0.2, 0.0, "concrete", FIN), (-0.05, DEPTH + 0.1, 0.17, "roof_metal", tone("#56616a"))):
        x = np.array([-HALF - 0.35, 0.0, HALF + 0.35])
        z = _top(x) + lift
        N.sheet(m, np.stack([np.c_[x, np.full(3, y), z] for y in (y0, y1)]), surface, colour, 0.17, smooth=False)
    H.blocks(m, [(-0.14, 0.14, RECESS - 0.16, RECESS, 5.0, 7.8), (-1.03, 1.03, RECESS - 0.16, RECESS, 6.43, 6.71)], "plaster", N.WHITE, bottom=True, solid=False)
    for x, z, letter in ((-0.68, 7.75, "堂"), (0.0, 8.25, "主"), (0.68, 7.75, "天")):
        H.sign(m, letter, x, RECESS - 0.05, z, 0.48, N.WHITE)
    # Inside: benches on both sides of an aisle, an altar on two steps
    H.blocks(m, [(s * 2.7 - 1.7, s * 2.7 + 1.7, y, y + 0.4, 0.38, 0.45) for y in np.arange(4.0, 17.5, 1.25) for s in (-1, 1)] + [(s * 2.7 - 1.7, s * 2.7 + 1.7, y + 0.38, y + 0.44, 0.45, 0.95) for y in np.arange(4.0, 17.5, 1.25) for s in (-1, 1)], "wood", tone("#7a4e2e"), bottom=True)
    H.blocks(m, [(s * 2.7 + k * 1.6 - 0.03, s * 2.7 + k * 1.6 + 0.03, y, y + 0.44, 0.0, 0.45) for y in np.arange(4.0, 17.5, 1.25) for s in (-1, 1) for k in (-1, 1)], "wood", tone("#7a4e2e"), solid=False)
    H.blocks(m, [(-HALF + 0.8, HALF - 0.8, 19.0, DEPTH - 0.3, 0.0, 0.16), (-4.0, 4.0, 19.8, DEPTH - 0.3, 0.16, 0.32)], "stone", tone("#a49c90"))
    H.block(m, -1.2, 1.2, 21.0, 21.8, 0.32, 1.3, "stone", tone("#d8d3c8"))
    H.blocks(m, [(-0.09, 0.09, DEPTH - 0.4, DEPTH - 0.25, 3.0, 6.0), (-0.8, 0.8, DEPTH - 0.4, DEPTH - 0.25, 4.9, 5.1)], "wood", N.TIMBER, bottom=True, solid=False)
    N.lamps(m, [(x, y, 6.6) for x in (-2.4, 2.4) for y in (5.0, 11.0, 17.0)], (0.4, 1.2))


def _terrace(m: H.Placed) -> None:
    """The terrace before the church, a niche with a statue below it, one flight of steps to the front and one along the wall."""
    front, low = -3.6, -DROP
    H.block(m, -8.0, 8.0, front + 0.3, 0.0, low - 1.2, 0.0, "stone", tone("#a7a197"))
    grey = tone("#8a8a88")
    niche = H.arch(-0.6, low, 1.5, 2.25, 0.7)
    grids = [H.opening(x, low + 1.35, 1.1, 0.9) for x in (-2.3, 1.1)]
    H.panel(m, box(-8.0, low - 1.0, 8.0, 0.0).difference(unary_union([niche, *grids])), front, "plaster", grey, depth=0.3)
    H.panel(m, niche, front + 0.28, "plaster", tone("#5d6a72"), solid=False)
    for grid in grids:  # pierced blocks
        H.panel(m, grid, front + 0.2, "stone", (0.03, 0.03, 0.03), solid=False)
        a, b, c, d = grid.bounds
        cells = [H.disc(x, z, 0.09, 8) for x in np.arange(a + 0.14, c, 0.205) for z in np.arange(b + 0.15, d, 0.2)]
        H.panel(m, grid.difference(unary_union(cells)), front + 0.04, "plaster", N.WHITE, solid=False)
    m.lathe((-0.6, front - 0.05, low), [(0.36, 0), (0.36, 0.75), (0.42, 0.8)], "stone", H.GRANITE, segments=10)
    m.lathe((-0.6, front - 0.02, low + 0.8), [(0.22, 0), (0.24, 0.1), (0.17, 0.7), (0.2, 0.95), (0.07, 1.12), (0.1, 1.2), (0.11, 1.32), (0.03, 1.42)], "stone", N.WHITE, segments=10, solid=False)
    # A garage below the left end, steps along the wall above it
    H.panel(m, H.opening(-6.6, low, 2.3, 2.1), front - 0.02, "wood", tone("#3c3a3a"), solid=False)
    H.stairs(m, 3.2, 5.6, front, low, 0.0, "stone", H.GRANITE, run=0.30)
    steps = int(np.ceil(DROP / 0.16))
    side = m.side(-8.0, -1.4, 90.0)
    H.stairs(side, 0.0, 1.9, 0.0, low, 0.0, "stone", H.GRANITE, run=0.30)
    iron = tone("#3b3c3e")
    for path in ([(-8.0, front + 0.12, 0), (3.1, front + 0.12, 0)], [(5.7, front + 0.12, 0), (7.9, front + 0.12, 0)], [(-7.9, -1.3, 0), (-7.9, -0.2, 0)], [(7.9, front + 0.12, 0), (7.9, -0.2, 0)],
                 [(3.1, front, 0), (3.1, front - 0.3 * steps, low)], [(5.7, front, 0), (5.7, front - 0.3 * steps, low)]):
        H.railing(m, path, 0.95, iron, 1.2, 4)


def _gate(m: H.Placed, y: float) -> None:
    """Pillar with the name of the church, an iron gate that stands open, a fence on a low wall."""
    pillar = tone("#b6b1a5")
    H.blocks(m, [(-3.5, -2.6, y - 0.3, y + 0.3, -0.8, 2.75), (-6.5, -6.0, y - 0.25, y + 0.25, -0.8, 2.4)], "stone", pillar)
    m.lathe((-3.05, y, 2.75), [(0.16, 0), (0.16, 0.4), (0.22, 0.42), (0.02, 0.6)], "lamp", tone("#fff0cc", 0.8), segments=10, solid=False)
    H.sign(m, NAME, -3.05, y - 0.32, 0.45, 0.33, tone("#34312c"), vertical=True, depth=0.015)
    H.block(m, -2.6, 8.0, y - 0.15, y + 0.15, -0.8, 0.7, "stone", tone("#a49f94"))
    iron = tone("#33353a")
    x = np.arange(-2.5, 8.0, 0.16)
    N.bars(m, np.c_[x, np.full(len(x), y), np.full(len(x), 0.7)], np.c_[x, np.full(len(x), y), np.full(len(x), 1.75)], 0.02, 0.02, "painted_metal", iron, solid=False)
    H.blocks(m, [(-2.6, 8.0, y - 0.02, y + 0.02, z, z + 0.05) for z in (0.8, 1.2, 1.65)], "painted_metal", iron, bottom=True)
    for hinge, s in ((-3.5, 1), (-6.0, -1)):  # two leaves turned inward
        k = np.arange(0.1, 1.25, 0.14)
        N.bars(m, np.c_[np.full(len(k), hinge - s * 0.05), y + 0.3 + k, np.full(len(k), 0.1)], np.c_[np.full(len(k), hinge - s * 0.05), y + 0.3 + k, 1.9 + 0.3 * k], 0.02, 0.02, "painted_metal", iron, solid=False)
        H.blocks(m, [(hinge - s * 0.05 - 0.02, hinge - s * 0.05 + 0.02, y + 0.3, y + 1.6, z, z + 0.05) for z in (0.12, 0.9, 1.8)], "painted_metal", iron, bottom=True)


def _shelter(m: H.Placed, x: float, y: float) -> None:
    """The wooden shelter with benches before the fence."""
    wood = tone("#5f4c3d")
    H.block(m, x - 2.6, x + 2.6, y - 1.8, y + 1.8, -0.7, 0.1, "stone", N.PAVING)
    for a in (-2.2, 2.2):
        for b in (-1.4, 1.4):
            H.blocks(m, [(x + a - 0.09, x + a + 0.09, y + b - 0.09, y + b + 0.09, 0.1, 2.6)], "wood", wood)
    H.blocks(m, [(x - 2.5, x + 2.5, y + s * 1.4 - 0.07, y + s * 1.4 + 0.07, 2.45, 2.68) for s in (-1, 1)] + [(x - 2.0, x + 2.0, y + 1.0, y + 1.35, 0.42, 0.5), (x - 2.0, x + 2.0, y + 1.38, y + 1.44, 0.5, 0.95)], "wood", wood, bottom=True)
    H.plain_roof(m, x - 3.0, x + 3.0, y - 2.1, y + 2.1, 2.7, 1.1, 0.0, colour=N.OLD_TILE)


def _levels(frame, ground) -> tuple[float, float]:
    """Floor of the church, from the ground along its sides and back, and the yard below it."""
    at = _axes(frame, Mesh())
    p = at.world([(x, y, 0) for x in (-HALF, HALF) for y in np.arange(4.0, DEPTH + 0.1, 2.0)])[:, :2]
    return (floor := float(np.median(ground(*p.T))) + 0.15), floor - DROP


def site(frame, ground, features) -> list[dict]:
    at = _axes(frame, Mesh())
    floor, yard = _levels(frame, ground)
    return [
        N.pad(ground, N.corners(at, -7.6, 7.6, 0.0, DEPTH + 0.6), floor - 0.15, 1.5),
        N.pad(ground, N.corners(at, -9.8, 9.8, -13.5, -6.0), yard - 0.05, 3.0),
        N.pad(ground, N.corners(at, -7.9, 7.9, -7.0, -1.6), yard - 0.05, 0.0),  # up to the wall below the terrace
    ]


def build(frame, ground, features) -> Mesh:
    mesh = Mesh()
    floor, yard = _levels(frame, ground)
    at = _axes(frame, mesh, floor)
    _hall(at)
    _terrace(at)
    low = _axes(frame, mesh, yard)
    H.block(low, -8.0, 10.0, -12.0, -3.7, -1.0, 0.0, "stone", N.PAVING)
    _gate(low, -12.0)
    x, y = at.world([(4.6, -15.6, 0)])[0, :2]
    _shelter(_axes(frame, mesh, float(ground(x, y))), 4.6, -15.6)
    return mesh


def trees(frame, features) -> list[dict]:
    at = _axes(frame, Mesh())
    return H.plants(at, "cedar", [(-9.0, 1.0), (-9.2, 7.0), (9.8, -2.0)], 9.0) + H.plants(at, "shrub", [(x, -10.6) for x in np.arange(-1.6, 7.6, 1.1)], 1.0)
