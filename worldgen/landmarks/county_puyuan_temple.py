"""普元宮 (普元佛道院) at 鳳坑: a red palace of a temple between two octagonal towers, with a golden guardian on its balcony."""

from __future__ import annotations

import numpy as np
from shapely.geometry import Polygon, box
from shapely.ops import unary_union

from ..geo import LocalFrame
from ..mesh import Mesh
from . import _county_north as N
from . import _hsinchu_parts as H
from ._hsinchu_parts import tone

NAME = "鳳坑普元宮"
POSITION = (24.924901, 120.977695)
REACH = 75.0
VIEW = ((24.924420, 120.977600), (24.924750, 120.977670))
SOURCES = [
    H.OSM, N.SURVEY,
    {"source": "Photo 新豐 普元宮.jpg (front; heights are measured on it against the surveyed width of 53 m, looked at only)", "license": "facts only", "credit": "Wikimedia Commons", "url": "https://commons.wikimedia.org/wiki/File:新豐_普元宮.jpg"},
]
KEY = "county_puyuan_temple"
FACING = 190.6
FLOOR, STOREY = 0.55, 7.6  # floor of the porch above the square, balcony above that floor
RED, POST, ROOF = tone("#a5463a", 0.8), tone("#b5291f"), tone("#bb5f38", 0.7)
TOWER = 21.3
LEVEL, YARD = (-26.0, 26.0, -4.5, 36.5), (-28.0, 26.0, -34.0, -1.0)  # ground of the house, and the asphalt before it
replaces = N.marked(KEY)


def _axes(frame, mesh: Mesh, z: float = 0.0) -> H.Placed:
    base = H.Placed(Mesh(), *frame.to_local(*POSITION), 0.0, FACING)
    x, y = base.world([(1.1, -20.0, 0)])[0, :2]
    return H.Placed(mesh, x, y, z, FACING)


def amend(features: list[dict]) -> None:
    N.mark(features, KEY, "普元佛道院", [(0.0, 0.0)])
    N.paved(features, KEY, N.find(features, "普元佛道院"), (-1.39, 0.11), lambda: [N.corners(_axes(LocalFrame(*POSITION), Mesh()), *area) for area in (LEVEL, YARD)])


def _windows(m: H.Placed, spots, y: float, size: float = 0.75) -> None:
    """Octagonal windows with a pale frame."""
    for x, z in spots:
        H.panel(m, H.disc(x, z, size, 8), y - 0.07, "stone", tone("#b9c0b4"), depth=0.07, solid=False)
        H.glazing(m, H.disc(x, z, size * 0.8, 8), y - 0.09, (3, 3), tone("#8fa39a"), (0.03, 0.03, 0.03), 0.05, "stone")


def _ground_floor(m: H.Placed) -> None:
    """A deep porch behind four columns, five doors, red walls beside it."""
    H.block(m, -14.6, 14.6, 4.4, 35.4, -1.6, 0.0, "stone", H.GRANITE)
    H.block(m, -10.2, 10.2, -0.4, 4.4, -1.6, 0.0, "stone", H.GRANITE)
    H.stairs(m, -9.0, 9.0, -0.4, -FLOOR, 0.0, "stone", H.GRANITE, run=0.36)
    doors = [H.arch(x, 0.0, w, h, 0.3, 6) for x, w, h in ((0, 3.0, 4.0), (-4.2, 2.0, 3.6), (4.2, 2.0, 3.6), (-8.3, 2.0, 3.6), (8.3, 2.0, 3.6))]
    back = box(-10.2, 0, 10.2, STOREY)
    H.panel(m, back.difference(unary_union(doors)), 9.0, "stone", tone("#6a6c6c"), depth=0.4, back=True)
    for door in doors:
        H.panel(m, door.buffer(0.35).difference(door).intersection(back), 8.92, "stone", tone("#b89a4e"), depth=0.08, solid=False)
    for s in (-1, 1):
        H.blocks(m, [(*sorted((s * 10.2, s * 14.6)), 4.4, 9.4, 0.0, STOREY), (*sorted((s * 14.2, s * 14.6)), 9.4, 35.4, 0.0, STOREY)], "plaster", RED)
        H.blocks(m, [(*sorted((s * 10.15, s * 10.35)), 4.3, 9.0, 0.0, STOREY)], "stone", tone("#6a6c6c"))
        _windows(m, [(s * 12.4, 5.2)], 4.4)
        H.panel(m, H.opening(s * 12.4, 0.0, 2.6, 3.0), 4.38, "glass", H.PANE, solid=False)
        H.panel(m, H.opening(s * 12.4, 0.0, 2.8, 3.1).difference(H.opening(s * 12.4, 0.0, 2.6, 3.0)), 4.34, "painted_metal", N.WHITE, depth=0.05, solid=False)
    H.block(m, -14.6, 14.6, 35.0, 35.4, 0.0, STOREY, "plaster", RED)
    H.altar(m, 0.0, 21.0, 0.0, 7.0, 4.4)
    for s in (-1, 1):
        H.altar(m, s * 8.4, 18.0, 0.0, 4.0, 3.4)
        for y in (13.0, 20.0, 27.0):
            H.column(m, s * 5.0, y, 0.0, STOREY - 0.1, 0.3, "stone", POST, base=H.GRANITE)
    H.block(m, -10.2, 10.2, 0.0, 9.0, 6.55, STOREY, "wood", tone("#5a2a1c"), bottom=True)
    H.block(m, -14.2, 14.2, 9.0, 35.2, STOREY - 0.3, STOREY, "wood", tone("#5a2a1c"), bottom=True)
    for x, carved in ((-7.6, False), (-3.2, True), (3.2, True), (7.6, False)):
        if carved:
            H.temple_column(m, x, 0.4, 0.0, 5.9, 0.34, tone("#9a9c98"), carved=True)
        else:
            H.column(m, x, 0.4, 0.0, 5.9, 0.27, "painted_metal", POST, base=H.GRANITE)
        H.panel(m, H.opening(x, 1.2, 0.34, 3.4), 0.08, "wood", tone("#2a2320"), depth=0.04, solid=False)
    H.painted_beam(m, -9.4, 9.4, 0.4, 5.9, 0.7, 0.24)
    H.painted_beam(m, -9.4, 9.4, 0.4, 5.2, 0.4, 0.16)
    H.plaque(m, "普元佛道院", 0.0, 0.2, 5.15, 3.6, 0.62, 0.5, ground=tone("#7a1d16"))
    for x in (-5.4, 0.0, 5.4):
        H.lantern(m, x, 1.6, 5.4, 0.3)


def _balcony(m: H.Placed) -> None:
    """The eave above the porch, the white rail on it, and the same between the porch and the towers."""
    colours = (H.TILE_RED, H.RIDGE_CREAM, H.RIDGE_BLUE)
    H.skirt_roof(m, -11.6, 11.6, -1.4, 12.0, STOREY - 1.0, 1.9, 0.95, ROOF, lift=0.45, pitch=0.5, colours=colours, band=0.1)
    H.block(m, -10.2, 10.2, 0.2, 9.0, STOREY - 0.2, STOREY, "stone", N.PAVING)
    for s in (-1, 1):
        a, b = sorted((s * 10.6, s * 17.0))
        rows = np.array([[(a, 2.9, STOREY - 1.0), (b, 2.9, STOREY - 1.0)], [(a, 4.4, STOREY - 0.1), (b, 4.4, STOREY - 0.1)]])
        N.sheet(m, rows, "roof_tiles", ROOF, 0.14, ("wood", H.SOFFIT), smooth=False)
        N.railing_stone(m, [(s * 10.2, 4.7, STOREY), (s * 16.6, 4.7, STOREY)])
        N.railing_stone(m, [(s * 10.2, 0.5, STOREY), (s * 10.2, 4.7, STOREY)])
    N.railing_stone(m, [(-10.2, 0.5, STOREY), (10.2, 0.5, STOREY)])


def _upper(m: H.Placed) -> None:
    """The hall above the porch under two wide roofs, its middle raised under a third."""
    N.hall_tiers(m, -11.4, 11.4, 6.0, 21.0, STOREY, [(5.2, 0.0), (1.2, 1.0)], ROOF, ("plaster", RED), POST, bay=4.4, figures=0.0)
    z, low = 18.4, 14.6
    H.block(m, -5.2, 5.2, 7.2, 14.8, low, z, "plaster", RED)
    _windows(m, [(x, 17.1) for x in (-3.4, 0.0, 3.4)], 7.2, 0.5)
    H.painted_beam(m, -5.4, 5.4, 7.15, z - 0.5, 0.45)
    top = H.hip_gable_roof(m, -6.8, 6.8, 5.7, 16.3, z, 2.7, 1.9, ROOF, lift=0.7, crown=0.9, tail=1.0, ridge_height=0.8, pitch=0.5)
    H.figures(m, top, 1.7)
    for s in (-1, 1):  # dragons at the ends of the wide roof
        for y in (6.0, 21.0):
            N.tube(m, [(s * (11.4 + f), y, 15.0 + g) for f, g in ((-1.2, 0.8), (-0.2, 0.55), (0.8, 0.8), (1.3, 1.6), (0.9, 2.2))], 0.13, "plaster", H.RIDGE_GREEN, 6, solid=False)
        # Rooms behind, one storey higher than the porch
        H.block(m, *sorted((s * 11.0, s * 16.4)), 9.0, 34.0, STOREY, STOREY + 3.4, "plaster", RED)
        _windows(m, [(s * 14.2, STOREY + 1.8)], 9.0, 0.8)
        H.blocks(m, [(*sorted((s * 10.9, s * 16.8)), 8.6, 34.3, STOREY + 3.4, STOREY + 3.7)], "roof_tiles", ROOF, bottom=True)
    H.block(m, -11.0, 11.0, 21.0, 34.6, STOREY, STOREY + 4.2, "plaster", RED)
    H.plain_roof(m, -12.0, 12.0, 20.6, 35.6, STOREY + 4.2, 2.6, 2.6, colour=ROOF)


def _wing(m: H.Placed, s: int) -> None:
    """The wall with a round gate between the porch and a tower, and the building behind it."""
    a, b = sorted((s * 14.6, s * 24.6))
    gate = H.disc(s * 15.9, 1.45, 1.35, 20).union(H.opening(s * 15.9, -0.6, 1.9, 1.2))
    wall = box(*sorted((s * 14.6, s * 18.4))[:1], -1.4, sorted((s * 14.6, s * 18.4))[1], STOREY)
    H.panel(m, wall.difference(gate), 6.6, "plaster", RED, depth=0.4, back=True)
    H.panel(m, gate.buffer(0.18).difference(gate).intersection(wall), 6.54, "stone", tone("#b9c0b4"), depth=0.06, solid=False)
    _windows(m, [(s * 16.0, 5.4)], 6.6, 0.8)
    H.block(m, a, b, 12.6, 34.6, -1.4, STOREY, "plaster", RED)
    H.blocks(m, [(a - 0.5, b + 0.5, 12.2, 35.0, STOREY, STOREY + 0.25)], "roof_tiles", ROOF, bottom=True)
    side = m.side(s * 24.6, 23.6, 90.0 if s < 0 else 270.0)
    _windows(side, [(x, z) for x in (-8.0, -4.0, 0.0, 4.0, 8.0) for z in (2.0, 5.4)], 0.0, 0.7)
    H.block(m, *sorted((s * 14.6, s * 18.6)), 6.6, 12.6, -1.2, -0.02, "stone", H.GRANITE)


def _guardian(target: H.Placed, x: float, y: float, z: float) -> None:
    """The golden guardian who lifts a staff, told by masses only."""
    m = H.Placed(target, x, y, z, 180.0)
    gold, dark = tone("#d8a02c", 0.95), tone("#a87416", 0.9)
    blob = lambda c, r, colour=gold, n=10: N.ball(m, c, r, "gold", colour, segments=n, solid=False)
    H.block(m, -1.1, 1.1, -0.9, 0.9, 0.0, 0.35, "gold", dark)
    for s in (-1, 1):
        blob((s * 0.5, 0.0, 1.0), (0.42, 0.45, 0.85))
        blob((s * 0.55, -0.2, 0.5), (0.4, 0.6, 0.25), dark)
    blob((0, 0, 2.3), (1.05, 0.75, 1.15))
    blob((0, 0, 3.2), (0.85, 0.62, 0.5), dark)
    blob((0, 0, 4.0), (1.1, 0.7, 0.95))
    for s in (-1, 1):
        blob((s * 1.05, 0, 4.5), (0.48, 0.48, 0.42), dark)
    N.tube(m, [(-1.1, 0, 4.4), (-1.75, -0.2, 4.9), (-1.75, -0.3, 6.1)], 0.27, "gold", gold, 8, solid=False)
    N.tube(m, [(1.1, 0, 4.4), (1.7, -0.3, 3.7), (1.1, -0.8, 3.4)], 0.27, "gold", gold, 8, solid=False)
    N.tube(m, [(-1.8, -0.3, 1.2), (-1.75, -0.3, 7.6)], 0.09, "gold", dark, 6, solid=False)
    blob((-1.75, -0.3, 7.7), (0.22, 0.22, 0.35), dark, 8)
    blob((0, -0.05, 5.55), (0.52, 0.52, 0.62))
    blob((0, 0, 6.15), (0.62, 0.55, 0.3), dark)
    blob((0, 0, 6.45), (0.2, 0.2, 0.35))
    for s in (-1, 1):  # the ribbon that flies round his shoulders
        N.tube(m, [(s * 0.9, 0.3, 3.2), (s * 1.8, 0.4, 3.9), (s * 1.75, 0.45, 5.4), (s * 1.0, 0.5, 6.6), (0.0, 0.55, 7.0)], 0.12, "gold", gold, 6, solid=False)
        blob((s * 1.0, 0.1, 1.7), (0.35, 0.4, 0.9), dark)


def _floor(frame, ground) -> float:
    return N.level_of(ground, Polygon(N.corners(_axes(frame, Mesh()), -15.0, 15.0, -2.0, 34.0)))


def site(frame, ground, features) -> list[dict]:
    at = _axes(frame, Mesh())
    return [N.pad(ground, N.corners(at, *LEVEL), _floor(frame, ground), 6.0)]


def build(frame, ground, features) -> Mesh:
    mesh = Mesh()
    level = _floor(frame, ground)
    m = _axes(frame, mesh, level + FLOOR)
    _ground_floor(m)
    _balcony(m)
    _upper(m)
    for s in (-1, 1):
        _wing(m, s)
        N.turret(m, s * TOWER, 8.3, -FLOOR, [("window", 5.0, STOREY - 0.4, "roof"), ("window", 4.3, 4.4, "roof"), ("window", 3.4, 1.7, "roof")], roof=ROOF, wall=("plaster", RED), dragons=1.3)
        for t in np.linspace(0, 2 * np.pi, 9)[:-1] + np.pi / 8:
            H.column(m, s * TOWER + 5.0 * np.cos(t), 8.3 + 5.0 * np.sin(t), -FLOOR, STOREY - 0.5, 0.2, "painted_metal", POST, segments=8)
        a = np.linspace(np.pi, 2 * np.pi, 5) + np.pi / 8 - np.pi / 4 * (s > 0)
        N.railing_stone(m, np.c_[s * TOWER + 6.0 * np.cos(a), 8.3 + 6.0 * np.sin(a), np.full(5, STOREY + 0.05)], 0.9)
    _guardian(m, 4.4, 2.6, STOREY)
    square = _axes(frame, mesh, level + 0.05)
    H.burner(square, 0.0, -4.4, 0.0, 1.1, tone("#6a5a44"))
    H.balustrade(square, [(-2.6, -2.9, 0), (-2.6, -6.2, 0), (2.6, -6.2, 0), (2.6, -2.9, 0)], 0.8, colour=tone("#5e6a78"))
    for x in (-13.0, -11.0, 11.0, 13.0):
        m.lathe((x, 1.6, -FLOOR), [(0.35, 0), (0.2, 0.15), (0.22, 0.5), (0.65, 0.65), (0.7, 0.9), (0.6, 0.9)], "stone", tone("#a9b0a4"), segments=10)
    # The wide square of asphalt with yellow lines
    at = _axes(frame, Mesh())
    yard = Polygon(N.corners(at, *YARD))
    free = yard.difference(unary_union([N.streets(features, yard)] + [Polygon(f["points"]).buffer(0.4) for f in features if f["kind"] == "building" and f["shape"] == "area" and f["tags"].get("landmark") != KEY and len(f["points"]) > 3]))
    N.pave(mesh, ground, free, tone("#6b6a67"), "asphalt")
    high = lambda x, y: np.asarray(ground(x, y), float) + 0.06
    lines = [box(a, -33.0, a + 0.12, -9.0) for a in np.arange(-24.0, 25.0, 5.0)] + [box(-24.0, b, 21.0, b + 0.12) for b in (-33.0, -25.0, -17.0, -9.0)]
    for line in lines:
        x0, y0, x1, y1 = line.bounds
        shape = Polygon(at.world([(x0, y0, 0), (x1, y0, 0), (x1, y1, 0), (x0, y1, 0)])[:, :2]).intersection(free)
        if not shape.is_empty:
            H.flat(mesh, shape, high, "plaster", tone("#c9ad5a"), solid=False)
    return mesh


def trees(frame, features) -> list[dict]:
    at = _axes(frame, Mesh())
    return H.plants(at, "banyan", [(31.0, 8.0), (32.0, 17.0), (-31.0, 14.0)], 8.0)
