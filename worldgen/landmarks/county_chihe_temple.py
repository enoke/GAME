"""池和宮 at the old harbour of 紅毛港: a temple between two drum towers, a gate of pale stone on the quay, the red office of the temple beside it."""

from __future__ import annotations

import numpy as np
from shapely.geometry import Polygon, box
from shapely.ops import unary_union

from ..geo import LocalFrame
from ..mesh import Mesh
from . import _county_north as N
from . import _hsinchu_parts as H
from ._hsinchu_parts import Hall, tone

NAME = "新豐池和宮"
POSITION = (24.910142, 120.976228)
REACH = 110.0
VIEW = ((24.909640, 120.976620), (24.910060, 120.976280))
FLOODLIGHT = 0.35
SOURCES = [
    H.OSM, N.SURVEY,
    N.photos("ChiHe Temple", "front, towers, gate by day and night, office; heights are measured on the pictures against the mapped widths"),
]
KEY = "county_chihe_temple"
FACING = 141.0
HOUSE, YARD = (-17.5, 18.5, -7.5, 26.0), (-23.0, 20.0, -46.0, -3.4)  # level ground of the temple, and the square before it
STONE, PALE, ROOF = tone("#55575a"), tone("#bdb7a6"), tone("#cf6a38", 0.72)
replaces = N.marked(KEY)


def _axes(frame, mesh: Mesh, z: float = 0.0) -> H.Placed:
    """x = 0 is the middle of the temple, y = 0 its front. It looks to the harbour."""
    base = H.Placed(Mesh(), *frame.to_local(*POSITION), 0.0, FACING)
    x, y = base.world([(-1.65, -9.2, 0)])[0, :2]
    return H.Placed(mesh, x, y, z, FACING)


def amend(features: list[dict]) -> None:
    """Every part of the temple, found from the middle of its front hall."""
    front = N.find(features, "三川門", near=None)
    if front is None:
        return
    at = H.Placed(Mesh(), *N.middle(front), 0.0, FACING)
    spots = [(0, 0), (0, 17.2), (-5.7, 8), (6.2, 8), (0, 10.6), (-11.6, 0.2), (12.2, -0.5), (-11.6, 10.5), (11.5, 10), (-25.8, -2.9), (-18.1, 3.4), (-2.0, -50.6), (41.0, -26.0)]
    N.mark(features, KEY, tuple(N.middle(front)), at.world([(x, y, 0) for x, y in spots])[:, :2] - N.middle(front))
    N.paved(features, KEY, front, (2.55, -5.88), lambda: [N.corners(_axes(LocalFrame(*POSITION), Mesh()), *area) for area in (HOUSE, YARD, (-18.0, 14.0, -51.0, -46.0))])


def _wall_field(m: H.Placed, x0: float, x1: float, y: float, z: float, tall: float) -> None:
    """A wall of dark carved stone: a round medallion in a frame between fields."""
    H.block(m, x0, x1, y, y + 0.35, z, z + tall, "stone", STONE)
    middle, size = (x0 + x1) / 2, min((x1 - x0) * 0.36, tall * 0.27)
    H.panel(m, H.disc(middle, z + tall * 0.5, size, 10), y - 0.05, "stone", tone("#84867f"), depth=0.05, solid=False)
    H.panel(m, H.disc(middle, z + tall * 0.5, size * 0.8, 10), y - 0.055, "stone", tone("#3b3d40"), solid=False)
    for a in np.linspace(0, 2 * np.pi, 7)[:-1]:
        N.ball(m, (middle + size * 0.45 * np.cos(a), y - 0.05, z + tall * 0.5 + size * 0.45 * np.sin(a)), (size * 0.24, 0.07, size * 0.24), "stone", tone("#84867f"), segments=6, solid=False)
    for low, high in ((0.10, 0.22), (0.80, 0.93)):
        H.blocks(m, [(x0 + 0.15, x1 - 0.15, y - 0.04, y, z + tall * low, z + tall * high)], "stone", tone("#76787a"), solid=False)


def _temple(m: H.Placed) -> None:
    """Three doors between columns with dragons, walls of dark stone at both ends, roofs in three steps with a second one over the middle."""
    wall = tone("#9a9a96")
    H.block(m, -8.9, 8.9, -3.6, 25.2, -1.6, 0.0, "stone", H.GRANITE)
    H.stairs(m, -5.6, 5.6, -3.6, -0.6, 0.0, "stone", H.GRANITE, run=0.34)
    H.hall(m, Hall(10.8, 6.6, eave=4.2, rise=2.0, porch=2.5, bays=3, back="open", carved=True, stepped=0.3, raised=1.0, name="池和宮", lanterns=4, plinth=0.0, figures=1.7, overhang=1.3, roof=ROOF, brick=wall))
    N.stone_front(m, 10.8, 2.5, 4.2)
    for s in (-1, 1):
        a, b = sorted((s * 5.4, s * 8.65))
        _wall_field(m, a, b, 0.5, 0.0, 3.7)
        H.blocks(m, [(a, b, 0.85, 6.4, -0.2, 3.7)], "stone", wall)
        H.gable_roof(m, a - (0.9 if s < 0 else 0.0), b + (0.9 if s > 0 else 0.0), -0.9, 7.0, 3.7, 1.8, ROOF, crown=0.8, tail=0.9, ridge_height=0.45, wall_y=(0.5, 6.4), pitch=0.4)
        H.corridor(m, (*sorted((s * 5.6, s * 8.6)), 6.6, 15.7), 3.4, -s)
        # Towers: dark stone below, a balcony with a white rail, red columns and two roofs
        x = -11.55 if s < 0 else 12.2
        N.turret(m, x, 2.8, -0.6, [("window", 3.2, 3.6, "rail"), ("window", 2.75, 2.7, "roof"), ("open", 2.05, 0.9, "roof")], roof=ROOF, wall=("stone", wall))
        for t in np.linspace(0, 2 * np.pi, 9)[:-1] + np.pi / 8:
            H.column(m, x + 2.85 * np.cos(t), 2.8 + 2.85 * np.sin(t), 3.1, 2.7, 0.14, "painted_metal", tone("#c0241f"), segments=8)
        H.plaque(m, "鼓暮" if s < 0 else "鐘晨", x, 2.8 - 2.62, 5.2, 1.1, 0.5, 0.36)
    H.block(m, -5.6, 5.6, 6.6, 15.7, -0.2, 0.02, "stone", tone("#a39a8a"))
    H.hall(H.Placed(m, 0.0, 15.7, 0.35, 180.0), Hall(17.2, 9.2, eave=4.8, rise=2.6, porch=2.2, bays=5, front="open", altar=True, stepped=0.4, lanterns=5, figures=1.4, plinth=0.35, roof=ROOF, brick=wall, name="池府王爺"))
    # Rooms along both sides: the office and the hall of the sixty years
    for x0, x1, y0, y1 in ((-15.6, -9.0, 6.4, 20.3), (9.0, 17.1, 6.2, 19.6)):
        H.block(m, x0, x1, y0, y1, -1.4, 3.7, "brick", tone("#b9705a", 0.8))
        H.blocks(m, [(x0 - 0.3, x1 + 0.3, y0 - 0.3, y1 + 0.3, 3.7, 3.95)], "concrete", H.CONCRETE, bottom=True)
        face = m.side((x0 + x1) / 2, y0, 0.0)
        H.glazing(face, H.opening(0.0, 0.0, 2.2, 2.3), -0.02, (2, 2), tone("#8a2a1e"), H.PANE, 0.08, "wood")


def _square(m: H.Placed) -> None:
    """What stands before the steps: lions on high pedestals, an incense burner in the shape of a pagoda."""
    for s in (-1, 1):
        N.guardian(m, s * 8.9, -5.6, 0.0, 1.05, tone("#6b665e"), s, base=1.55, stone=tone("#6f706e"))
    H.burner(m, 0.0, -5.2, 0.0, 0.75)
    N.spire(m, 0.0, -5.2, 2.05, 0.95, 0.35, 6, tone("#7d8288"), 0.4)
    N.spire(m, 0.0, -5.2, 2.6, 0.72, 0.4, 6, tone("#7d8288"))
    for x in (-13.5, -11.6, 11.6, 13.5):  # bowls with plants
        m.lathe((x, -4.6, 0.0), [(0.35, 0), (0.2, 0.15), (0.22, 0.6), (0.75, 0.75), (0.8, 1.0), (0.7, 1.0)], "stone", tone("#b9c4b2"), segments=10)
    # Furnace for paper money, an octagon under two roofs
    N.turret(m, -25.8, 0.2, -0.1, [("window", 3.9, 3.0, "roof"), ("window", 2.3, 1.4, "roof")], roof=ROOF, wall=("brick", tone("#b9705a", 0.8)))
    m.lathe((-18.1, 6.4, -0.2), [(1.5, 0), (1.5, 2.4), (1.0, 2.9), (0.45, 3.0), (0.45, 5.6)], "painted_metal", tone("#a9acab"), segments=16)


def _gate(m: H.Placed) -> None:
    """The gate of honour: three arches and two low ones, solid ends with medallions, nine small roofs in steps, all of pale stone."""
    arches = [(0.0, 2.45, 7.6), (-5.2, 1.4, 5.3), (5.2, 1.4, 5.3), (-9.2, 1.35, 3.7), (9.2, 1.35, 3.7)]
    skyline = Polygon([(-15.6, -1.0), (15.6, -1.0), (15.6, 4.4), (11.0, 4.4), (11.0, 6.0), (7.3, 6.0), (7.3, 8.1), (3.2, 8.1), (3.2, 10.6), (-3.2, 10.6), (-3.2, 8.1), (-7.3, 8.1), (-7.3, 6.0), (-11.0, 6.0), (-11.0, 4.4), (-15.6, 4.4)])
    holes = [H.arch(x, -1.5, 2 * r, 1.5 + top, r, 12) for x, r, top in arches]
    grid = [box(a, 8.75, a + 0.8, 9.35) for a in np.arange(-2.7, 2.5, 1.1)]
    H.panel(m, skyline.difference(unary_union(holes + grid)), -0.55, "stone", PALE, depth=1.1, back=True)
    dark = tone("#8d8a80")
    for turn in (0.0, 180.0):
        face = m.side(0.0, -0.55 if turn == 0 else 0.55, turn)
        for (x, r, top), hole in zip(arches, holes):
            H.panel(face, hole.buffer(0.42).difference(hole).intersection(box(-20, top - r, 20, 20)), -0.10, "stone", dark, depth=0.10, solid=False)
            for k in np.linspace(0.3, np.pi - 0.3, 7):
                N.ball(face, (x + (r + 0.21) * np.cos(k), -0.12, top - r + (r + 0.21) * np.sin(k)), (0.17, 0.08, 0.17), "stone", PALE, segments=6, solid=False)
        for x, z, w, h in ((0, 9.6, 5.6, 0.7), (-5.2, 6.2, 3.4, 0.6), (5.2, 6.2, 3.4, 0.6), (-5.2, 7.1, 3.4, 0.6), (5.2, 7.1, 3.4, 0.6), (-9.2, 4.4, 3.0, 0.5), (9.2, 4.4, 3.0, 0.5), (-9.2, 5.1, 3.0, 0.5), (9.2, 5.1, 3.0, 0.5)):
            H.blocks(face, [(x - w / 2, x + w / 2, -0.06, 0.0, z, z + h)], "stone", dark, bottom=True, solid=False)
            for k in np.linspace(-0.42, 0.42, max(3, round(w / 0.6))):
                N.ball(face, (x + k * w, -0.07, z + h / 2), (0.2, 0.07, h * 0.34), "stone", PALE, segments=6, solid=False)
        for x in (-13.4, 13.4):
            H.panel(face, H.disc(x, 2.2, 1.15, 14), -0.08, "stone", dark, depth=0.08, solid=False)
            H.panel(face, H.disc(x, 2.2, 0.9, 14), -0.09, "stone", PALE, solid=False)
            for k in np.linspace(0, 2 * np.pi, 6)[:-1]:
                N.ball(face, (x + 0.5 * np.cos(k), -0.1, 2.2 + 0.5 * np.sin(k)), (0.24, 0.08, 0.24), "stone", dark, segments=6, solid=False)
        H.plaque(face, "池和宮", 0.0, -0.14, 7.85, 3.0, 0.85, 0.66, ground=tone("#a89f8a"), rim=PALE, ink=tone("#6b4a20"))
        for x in (-7.3, -3.0, 3.0, 7.3):  # small lions before the posts
            N.guardian(face, x, -1.0, 0.0, 0.62, PALE, 1.0 if x > 0 else -1.0, base=0.95, stone=PALE)
            H.blocks(face, [(x - 0.14, x + 0.14, -2.0, -1.8, 0.0, 0.16)], "lamp", tone("#ffdf9a", 1.0), solid=False)
    for x in (-15.4, -11.0, -7.3, -3.0, 3.0, 7.3, 11.0, 15.4):
        top = 10.5 if abs(x) < 4 else 8.0 if abs(x) < 8 else 6.0 if abs(x) < 12 else 4.4
        H.blocks(m, [(x - 0.42, x + 0.42, -0.78, 0.78, -1.0, top), (x - 0.6, x + 0.6, -1.0, 1.0, -1.0, 0.7)], "stone", PALE)
    tiles = tone("#a8a08c")
    for a, b, z in ((-4.9, 4.9, 10.6), (-9.0, -3.5, 8.1), (3.5, 9.0, 8.1), (-12.8, -7.6, 6.0), (7.6, 12.8, 6.0), (-16.4, -11.4, 4.4), (11.4, 16.4, 4.4)):
        top = H.hip_gable_roof(m, a, b, -1.7, 1.7, z, 1.0, 0.5, tiles, lift=0.4, reach=1.5, crown=0.3, tail=0.5, ridge_height=0.34, pitch=0.4, colours=(tone("#8f8a7c"), PALE, dark))
        n = 3 if b - a > 9 else 2
        for k in np.linspace(-0.36, 0.36, n):  # warriors and dragons on the ridge
            x = (a + b) / 2 + k * (b - a)
            m.lathe((x, 0.0, z + 1.2), [(0.2, 0), (0.42, 0.25), (0.2, 0.7), (0.3, 1.05), (0.12, 1.3), (0.18, 1.5), (0.02, 1.85)], "stone", tone("#6f7268"), segments=7, solid=False)
        for x, s in ((a, -1), (b, 1)):
            N.tube(m, [(x + s * u, 0.0, z + v) for u, v in ((-0.9, 1.0), (-0.3, 0.7), (0.3, 0.9), (0.55, 1.5), (0.2, 1.95))], 0.12, "stone", tone("#6f7268"), 5, solid=False)


def _fence(m: H.Placed, x0: float, x1: float) -> None:
    """The low wall along the quay with panels of grille and a coping of tiles."""
    n = max(1, round(abs(x1 - x0) / 3.0))
    x = np.linspace(x0, x1, n + 1)
    H.blocks(m, [(k - 0.2, k + 0.2, -0.2, 0.2, -0.8, 2.0) for k in x] + [(min(x0, x1), max(x0, x1), -0.15, 0.15, -0.8, 0.6)], "stone", PALE)
    bars = np.arange(min(x0, x1) + 0.3, max(x0, x1), 0.3)
    N.bars(m, np.c_[bars, 0 * bars, 0 * bars + 0.6], np.c_[bars, 0 * bars, 0 * bars + 1.85], 0.07, 0.07, "stone", tone("#a7a18f"))
    H.gable_roof(m, min(x0, x1) - 0.2, max(x0, x1) + 0.2, -0.5, 0.5, 1.95, 0.3, tone("#a8a08c"), crown=0.0, tail=0.05, ridge_height=0.2, gable=None, decorated=False, pitch=0.4)


def _office(m: H.Placed) -> None:
    """The red house of the temple with five floors, a rounded corner and orange eaves."""
    ring = np.array([(31.0, -22.5), (32.4, -24.4), (46.4, -15.9), (54.9, -30.6), (45.2, -36.5), (37.4, -40.6), (38.0, -41.8), (36.7, -42.9), (35.2, -43.6), (32.9, -42.8), (25.1, -28.2), (28.0, -23.0)]) + [1.65, 9.2]
    red = tone("#b5392e", 0.85)
    shape = Polygon(ring).buffer(0)
    N.volume(m, shape, 0.0, 0.0, 15.6, "facade", red, cap=red, storey=3.3, rim=0.5)
    H.slab(m, shape.buffer(0.45), 13.2, 13.5, "roof_tiles", ROOF, bottom=True)
    corner = ring[7]
    m.lathe((corner[0] + 0.6, corner[1] + 1.4, -1.0), [(2.9, 0), (2.9, 18.2), (0.0, 18.3)], "plaster", red, segments=24)
    N.spire(m, *shape.centroid.coords[0], 16.0, 5.4, 3.0, 8, ROOF)
    out = np.degrees(np.arctan2(*(shape.centroid.coords[0] - corner)[::-1]))  # the letters stand on the round corner
    face = m.side(corner[0] + 0.6 - 2.95 * np.cos(np.radians(out)), corner[1] + 1.4 - 2.95 * np.sin(np.radians(out)), 90.0 - out)
    for i, letter in enumerate("池和宮"):
        H.sign(face, letter, 0.0, 0.0, 13.6 - 3.0 * i, 1.2, tone("#e0b84a"), depth=0.06)


def _floor(frame, ground) -> float:
    return N.level_of(ground, Polygon(N.corners(_axes(frame, Mesh()), -16.0, 17.4, -5.0, 22.0)))


def site(frame, ground, features) -> list[dict]:
    at = _axes(frame, Mesh())
    level = _floor(frame, ground)
    return [N.pad(ground, N.corners(at, *HOUSE), level, 6.0)]


def build(frame, ground, features) -> Mesh:
    mesh = Mesh()
    level = _floor(frame, ground)
    _temple(_axes(frame, N.Fine(mesh), level + 0.62))
    _square(_axes(frame, mesh, level + 0.05))
    flat = _axes(frame, Mesh())
    foot = lambda x, y: float(ground(*flat.world([(x, y, 0)])[0, :2]))
    at = _axes(frame, mesh)
    gate = H.Placed(mesh, *flat.world([(-2.0, -47.5, 0)])[0, :2], foot(-2.0, -47.5) + 0.05, FACING)
    _gate(gate)
    for a, b in ((-37.0, -18.6), (14.6, 27.0)):
        x, y = (a + b) / 2, -47.5
        _fence(H.Placed(mesh, *flat.world([(x, y, 0)])[0, :2], foot(x, y), FACING), a - x, b - x)
    _office(_axes(frame, mesh, foot(41.0, -24.0)))
    yard = Polygon(N.corners(at, *YARD))
    N.pave(mesh, ground, yard.difference(N.streets(features, yard)), tone("#87857f"), "concrete")
    return mesh


def trees(frame, features) -> list[dict]:
    at = _axes(frame, Mesh())
    return H.plants(at, "royal_palm", [(x, 28.5) for x in (-15, -8, 8, 14, 19)], 13.0) + H.plants(at, "broadleaf", [(x, 34.0) for x in np.arange(-30, 34, 7.0)], 9.0)
