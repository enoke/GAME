"""Clan halls in the old town of Xinpu: 陳氏宗祠, 林氏家廟, 范氏家廟, 朱氏家廟, 劉家祠 and the house of the Pan family, all within two hundred metres."""

from __future__ import annotations

from dataclasses import replace

import numpy as np
from shapely.geometry import Polygon

from ..geo import LocalFrame
from ..mesh import Mesh
from . import _county_north as N
from . import _hsinchu_parts as H
from ._hsinchu_parts import tone

NAME = "新埔宗祠群"
POSITION = (24.82800, 121.07590)
REACH = 230.0
VIEW = ((24.827270, 121.075970), (24.827519, 121.076038))
FLOODLIGHT = 0.12
SOURCES = [
    H.OSM, N.SURVEY,
    {"source": "新埔六家祠與潘宅：劉家祠 1866 年、陳氏宗祠 1868 年、范氏家廟 1860 年代、林氏家廟 1917 年、潘宅 1861 年", "license": "facts only", "credit": "文化部文化資產局 國家文化資產網", "url": "https://nchdb.boch.gov.tw/"},
    N.photos("Xinpu Chen Ancestral Hall", "seen from the air"),
    N.photos("Xinpu Fan Family Shrine", "from the air, porch and gable"),
    N.photos("Xinpu Pan House", "front wall, gables, from the air"),
    N.photos("Xinpu", "林氏家廟, 劉家祠 and 朱氏家廟 from the street"),
]
MAPPED = {"潘屋", "朱氏家廟", "劉家祠"}
GREY, RED, PALE = tone("#7d7f80", 0.62), tone("#c0714a", 0.6), tone("#c9c5ba")
COBBLE = ("cobble", tone("#a99a80"))
BLUE, BLACK = tone("#3d4f9a"), tone("#26272a")

CHEN = N.Look(wall=("plaster", N.WHITE), base=("stone", N.STONE), foot=0.7, tile=GREY, ridge=(GREY, PALE, tone("#a8a49a")), crown=1.0, tail=0.9, frame=tone("#5a3a2c"), post=N.STONE)
LIN = N.Look(wall=("plaster", N.WHITE), base=COBBLE, end=N.TERRACOTTA, foot=0.8, tile=RED, ridge=(tone("#c9bfae"), BLUE, tone("#d8d2c4")), crown=0.85, tail=0.8, frame=tone("#5a2a24"), post=tone("#dedad0"), leaf=tone("#2f4f9a"))
FAN = N.Look(wall=("plaster", N.WHITE), base=("stone", tone("#bdb8ad")), foot=0.35, tile=RED, ridge=(tone("#d8cbb8"), BLUE, tone("#8b7a6a")), crown=1.15, tail=0.9, frame=tone("#2f4f9a"), post=BLACK, leaf=tone("#a0302c"))
ZHU = N.Look(wall=("plaster", tone("#e0dbd0")), base=("brick", tone("#a8705c")), end=("brick", tone("#b28d7c")), foot=1.0, tile=tone("#a4614a", 0.6), ridge=(N.WHITE, N.WHITE, N.WHITE), crown=0.45, tail=0.3, frame=tone("#4a2a24"), post=tone("#cfcabd"))
LIU = N.Look(wall=("plaster", N.WHITE), base=("stone", N.STONE), end=N.TERRACOTTA, foot=0.6, tile=GREY, ridge=(GREY, PALE, tone("#8f8c84")), crown=0.85, tail=0.8, frame=tone("#3a2a24"), post=tone("#8f8579"), leaf=tone("#4a2620"))
PAN = N.Look(wall=N.TERRACOTTA, base=COBBLE, foot=0.6, tile=GREY, ridge=(N.WHITE, PALE, GREY), crown=0.15, tail=0.12, frame=N.STONE, leaf=tone("#3a2620"))


def replaces(feature: dict) -> bool:
    return feature["kind"].startswith("building") and feature["tags"].get("name") in MAPPED


def _slab(m: H.Placed, x0, x1, y0, y1, colour, high: float = 0.06) -> None:
    H.block(m, x0, x1, y0, y1, -0.9, high, "stone", colour)


def chen(m: H.Placed) -> None:
    """Two halls of three parts around a small dark court, white side walls with a brown line in steps."""
    front, main = H.Placed(m, 0.0, -5.6, 0.0, 180.0), H.Placed(m, 0.0, 6.6, 0.0, 180.0)
    N.porch_hall(front, 16.8, 6.4, 7.6, 4.0, 2.0, CHEN, "陳氏宗祠", porch=2.0, floor=0.3, opened=True, altar=False, reach=0.9)
    N.porch_hall(main, 16.8, 10.0, 7.6, 4.4, 2.5, CHEN, "", porch=2.6, floor=0.45, reach=0.9)
    _slab(m, -8.4, 8.4, 0.7, 6.3, tone("#6f6e69"), 0.1)
    for s in (-1, 1):  # rooms between the halls
        at = H.Placed(m, s * 3.3, 3.6, 0.0, 180.0 + (270.0 if s < 0 else 90.0))
        N.house(at, 5.9, 5.0, 3.2, 1.55, replace(CHEN, crown=0.5, tail=0.5), [(0.0, 0.0, 1.5, 2.2, "door"), (-1.9, 0.9, 0.9, 1.1, "window"), (1.9, 0.9, 0.9, 1.1, "window")], floor=0.25, plain=True)
        face = m.side(s * 8.42, 16.6 if s < 0 else 6.6, 90.0 if s < 0 else 270.0)
        line = [(0.2, 3.1), (2.2, 3.1), (2.2, 3.6), (4.2, 3.6), (4.2, 4.2), (6.2, 4.2), (6.2, 3.6), (8.0, 3.6), (8.0, 3.1), (9.8, 3.1)]
        for (a, z0), (b, z1) in zip(line, line[1:]):
            H.blocks(face, [(min(a, b) - 0.07, max(a, b) + 0.07, -0.04, 0.05, min(z0, z1) - 0.07, max(z0, z1) + 0.07)], "plaster", tone("#7a4a38"), bottom=True, solid=False)
    _slab(m, -8.6, 8.6, -21.4, -6.0, tone("#a5a199"))
    N.yard_wall(m, -8.6, 8.6, -21.4, height=1.0, gate=3.4, tall=1.7, foot=0.4, base=("stone", N.STONE), body=("concrete", tone("#8d8c88")), cap=tone("#8d8c88"), lattice=False)


def lin(m: H.Placed) -> None:
    """Hall and two wings behind a wall of brick on cobbles with a white iron gate."""
    middle = 0.95
    N.porch_hall(H.Placed(m, middle, -2.0, 0.0, 180.0), 22.9, 11.0, 10.4, 4.4, 2.25, LIN, "林氏家廟", porch=2.6, floor=0.35, columns=4)
    wing = replace(LIN, wall=N.TERRACOTTA, crown=0.6, tail=0.6)
    N.wing(m, -10.5, -5.0, -13.0, -2.4, 1.0, 2.9, 1.35, wing, doors=2)
    N.wing(m, 6.9, 12.4, -13.0, -2.4, -1.0, 2.9, 1.35, wing, doors=2)
    _slab(m, -10.6, 12.5, -14.4, -2.0, tone("#a9a59b"))
    N.yard_wall(m, -10.7, 12.6, -14.6, height=1.95, gate=2.4, tall=2.6, foot=0.7, body=N.TERRACOTTA, cap=tone("#a39f95"), frame=tone("#a4553a"), bars_=False)
    _iron_gate(m, middle, -14.4, 2.4, 2.1, tone("#dfe2e0"))
    H.block(m, middle - 1.7, middle + 1.7, -14.66, -14.3, -0.9, 0.06, "stone", N.STONE)
    H.stairs(m, middle - 1.7, middle + 1.7, -14.65, -0.95, 0.06, "stone", N.STONE, run=0.32)


def fan(m: H.Placed) -> None:
    """One low hall under a three-part roof of orange tiles, a paved yard with a white wall."""
    N.porch_hall(H.Placed(m, 0.5, -5.2, 0.0, 180.0), 19.4, 11.8, 11.4, 3.1, 1.75, FAN, "范氏家廟", porch=2.7, floor=0.3, step=0.3, reach=0.9)
    _slab(m, -7.9, 8.9, -15.6, -5.2, tone("#77777a"))
    low, white = 1.35, ("plaster", N.WHITE)
    for path in ([(-7.9, -5.4, 0), (-7.9, -15.6, 0), (-1.2, -15.6, 0)], [(2.2, -15.6, 0), (8.9, -15.6, 0), (8.9, -5.4, 0)]):
        N.low_wall(m, path, low, 0.24, body=white, cap=N.WHITE, base=white)


def zhu(m: H.Placed) -> None:
    """A small hall with two granite columns between two gables of pale brick outlined in white."""
    middle = -2.2
    N.porch_hall(H.Placed(m, middle, -3.0, 0.0, 180.0), 20.6, 6.3, 9.0, 3.1, 1.45, ZHU, "朱氏家廟", porch=1.9, floor=0.3, step=0.35, reach=0.8)
    wing = replace(ZHU, wall=ZHU.end, base=("brick", tone("#b28d7c")), crown=0.12, tail=0.1)
    N.wing(m, -12.5, -7.3, -12.4, -3.3, 1.0, 2.5, 1.15, wing, doors=2)
    N.wing(m, 2.9, 8.2, -12.4, -3.3, -1.0, 2.5, 1.15, wing, doors=2)
    _slab(m, -12.6, 8.3, -13.8, -3.0, tone("#b9b4a8"))
    N.yard_wall(m, -12.7, 8.4, -14.0, height=1.15, gate=2.6, tall=1.75, foot=0.25, base=("stone", N.STONE), body=("brick", tone("#a8705c")), cap=tone("#b8846c"), bars_=False)
    _iron_gate(m, middle, -13.8, 2.6, 1.6, tone("#dfe2e0"))


def liu(m: H.Placed) -> None:
    """The shrine of the Liu family: an open front of five bays, brick wings with tails on their ridges."""
    N.porch_hall(H.Placed(m, 0.0, 1.6, 0.0, 180.0), 13.4, 9.7, 11.2, 4.4, 2.4, LIU, "劉氏家廟", porch=2.5, floor=0.4, step=0.5, columns=4, reach=1.1)
    at = H.Placed(m, 0.0, 1.6, 0.0, 180.0)
    H.plaque(at, "文魁", -2.6, 2.4, 3.16, 1.3, 0.6, 0.42, ground=tone("#2a2320"))
    H.plaque(at, "恩元", 2.6, 2.4, 3.16, 1.3, 0.6, 0.42, ground=tone("#2a2320"))
    for s in (-1, 1):  # black lozenges on the white field above the windows
        H.panel(at, Polygon([(s * 3.9 - 0.75, 3.35), (s * 3.9, 2.95), (s * 3.9 + 0.75, 3.35), (s * 3.9, 3.75)]), 2.47, "wood", BLACK, solid=False)
    wing = replace(LIU, wall=N.TERRACOTTA, foot=0.8, crown=0.7, tail=0.7, frame=tone("#9fb0c8"))
    N.wing(m, -10.4, -5.1, -9.8, 1.3, 1.0, 3.0, 1.45, wing, doors=2, plain=False)
    N.wing(m, 5.1, 10.4, -9.6, 1.3, -1.0, 3.0, 1.45, wing, doors=2, plain=False)
    side = replace(LIU, wall=("plaster", N.WHITE), crown=0.15, tail=0.15)
    N.wing(m, -16.0, -10.9, -12.8, 11.2, 1.0, 2.8, 1.3, side, doors=5)
    N.wing(m, 11.6, 17.0, -11.2, 12.0, -1.0, 2.6, 1.3, side, doors=5)
    N.house(H.Placed(m, -8.7, 1.5, 0.0, 180.0), 4.2, 9.6, 3.2, 1.7, side, [(0.0, 0.0, 1.1, 2.1, "door")], plain=True)
    N.house(H.Placed(m, 9.1, 1.5, 0.0, 180.0), 4.6, 10.2, 3.2, 1.7, side, [(0.0, 0.0, 1.1, 2.1, "door")], plain=True)
    _slab(m, -10.6, 11.4, -14.6, 1.7, tone("#a5a199"))
    H.burner(m, 0.0, -1.6, 0.06, 0.55)


def pan(m: H.Placed) -> None:
    """The house of the Pan family: four brick gables with blue lozenges behind a long wall, its stone gate in the middle, a lawn before it."""
    N.porch_hall(H.Placed(m, -0.2, 0.6, 0.0, 180.0), 22.4, 7.9, 8.6, 3.2, 1.6, replace(PAN, crown=0.25, tail=0.2), "", porch=1.4, floor=0.3, step=0.35, altar=False, reach=0.7)
    for x0, x1, y0, y1, opens in ((-11.4, -5.0, -10.8, 0.4, 1.0), (4.6, 11.0, -10.8, 0.4, -1.0), (-21.2, -14.6, -13.6, 8.4, 1.0), (14.2, 20.8, -13.6, 8.4, -1.0)):
        N.wing(m, x0, x1, y0, y1, opens, 2.6, 1.6, PAN, doors=round((y1 - y0) / 4.6))
        at, x = H.Placed(m, 0, y0, 0, 180.0), (x0 + x1) / 2
        ring = lambda k: Polygon([(x - k, 3.3), (x, 3.3 - k), (x + k, 3.3), (x, 3.3 + k)])
        H.panel(at, ring(0.42).difference(ring(0.30)), -0.05, "plaster", tone("#5a7fb0"), depth=0.06, solid=False)
        H.panel(at, ring(0.30), -0.02, "plaster", tone("#33523f"), solid=False)
    _slab(m, -14.5, 14.2, -14.0, 0.6, tone("#a08c74"))
    N.yard_wall(m, -21.3, 20.9, -14.5, height=1.9, gate=1.5, tall=3.1, foot=0.55, body=N.TERRACOTTA, cap=GREY, frame=tone("#b5ada0"), bars_=False)
    at = H.Placed(m, -0.2, -14.5, 0.0, 180.0)
    H.blocks(at, [(-1.1, 1.1, -0.08, 0.38, 2.45, 3.1), (-1.45, 1.45, -0.16, 0.46, 3.1, 3.28), (-0.95, 0.95, -0.05, 0.35, 3.28, 3.6), (-1.1, 1.1, -0.12, 0.42, 3.6, 3.72)], "stone", tone("#9c958a"), bottom=True)
    H.blocks(at, [(s * 0.72 - 0.03, s * 0.72 + 0.03, 0.34, 1.0, 0.1, 2.45) for s in (-1, 1)], "wood", tone("#2a211d"), bottom=True)
    H.stairs(at, -1.0, 1.0, -0.08, -0.25, 0.08, "stone", N.STONE)


def _iron_gate(m: H.Placed, x: float, y: float, width: float, height: float, colour) -> None:
    """Two leaves of an iron gate that stand open to the inside, their tops rising in a curve."""
    for s in (-1, 1):
        at = x + s * (width / 2 - 0.04)
        k = np.linspace(0.04, width / 2 - 0.06, 7)
        tops = height * (0.86 + 0.14 * np.sin(k / k.max() * np.pi / 2))
        H.blocks(m, [(at - 0.014, at + 0.014, y + 0.3 + a - 0.014, y + 0.3 + a + 0.014, 0.08, t) for a, t in zip(k, tops)], "painted_metal", colour, solid=False)
        H.blocks(m, [(at - 0.02, at + 0.02, y + 0.3, y + 0.24 + width / 2, z, z + 0.05) for z in (0.1, height * 0.45, height * 0.82)], "painted_metal", colour, bottom=True, solid=False)


PLACES = [  # drawing, where, facing, level yard (x0, x1, y0, y1)
    (chen, (24.828241, 121.076468), 194.0, (-9.5, 9.5, -22.5, 17.5)),
    (lin, (24.829146, 121.076132), 192.0, (-11.5, 13.5, -15.5, 10.0)),
    (fan, (24.829132, 121.076649), 194.0, (-10.0, 11.0, -16.2, 7.5)),
    (zhu, (24.827266, 121.076404), 194.0, (-13.3, 9.0, -14.6, 3.6)),
    (liu, (24.827188, 121.075154), 180.0, (-16.8, 17.8, -15.0, 12.6)),
    (pan, (24.827519, 121.076038), 194.0, (-22.0, 21.6, -15.5, 9.2)),
]


def _yards(frame) -> list[np.ndarray]:
    return [N.corners(H.Placed(Mesh(), *frame.to_local(*where), 0.0, facing), *yard) for _, where, facing, yard in PLACES]


def amend(features: list[dict]) -> None:
    N.paved(features, "county_xinpu_halls", N.find(features, "潘屋"), (15.51, -51.62), lambda: _yards(LocalFrame(*POSITION)))


def site(frame, ground, features) -> list[dict]:
    return [N.pad(ground, ring, fade=2.5) for ring in _yards(frame)]


def build(frame, ground, features) -> Mesh:
    mesh = Mesh()
    for draw, where, facing, yard in PLACES:
        flat = H.Placed(Mesh(), *frame.to_local(*where), 0.0, facing)
        x0, x1, y0, y1 = yard
        draw(H.Placed(N.Fine(mesh, 1.6), *flat.origin[:2], N.level_of(ground, Polygon(N.corners(flat, x0 + 0.2, x1 - 0.2, y0 + 0.2, y1 - 0.2))) + 0.04, facing))
        if draw is pan:
            lawn = Polygon(N.corners(flat, -20.0, 20.0, -36.0, -14.9))
            N.pave(mesh, ground, lawn.difference(N.streets(features, lawn, 1.5)), tone("#7f8f4e"), "grass", lift=0.09)
    return mesh


def build_far(frame, ground, features) -> Mesh:
    """Each house as a hall across the back of its yard and two wings, under plain roofs."""
    mesh = Mesh()
    for _, where, facing, yard in PLACES:
        x0, x1, y0, y1 = np.add(yard, (1.5, -1.5, 1.6, -1.5))
        flat = H.Placed(Mesh(), *frame.to_local(*where), 0.0, facing)
        at = H.Placed(mesh, *flat.origin[:2], N.level_of(ground, Polygon(N.corners(flat, *yard))), facing)
        middle = max(y1 - 8.0, (y0 + y1) / 2)
        for a, b, c, d, high in ((x0, x1, middle, y1, 3.9), (x0, x0 + 4.0, y0 + 2.0, middle, 2.9), (x1 - 4.0, x1, y0 + 2.0, middle, 2.9)):
            H.block(at, a, b, c, d, -1.0, high, *N.TERRACOTTA)
            H.plain_roof(at, a - 0.4, b + 0.4, c - 0.6, d + 0.6, high, 1.7, 0.0, colour=N.OLD_TILE)
    return mesh


def trees(frame, features) -> list[dict]:
    at = lambda i: H.Placed(Mesh(), *frame.to_local(*PLACES[i][1]), 0.0, PLACES[i][2])
    return (H.plants(at(0), "royal_palm", [(-6.5, -19.0), (-3.8, -19.6), (3.8, -19.6), (6.5, -19.0)], 13.0) + H.plants(at(1), "shrub", [(-3.4, -12.6), (5.4, -12.4)], 2.2)
            + H.plants(at(3), "shrub", [(-9.4, -13.2), (4.4, -13.2)], 1.6) + H.plants(at(5), "shrub", [(-5.5, -19.0), (6.5, -20.0)], 2.6) + H.plants(at(5), "banyan", [(-16.0, 15.0), (-6.0, 17.0), (5.0, 16.0)], 8.0))
