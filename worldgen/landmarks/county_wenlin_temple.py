"""文林閣 in 芎林, a temple of the god of letters: wide steps with a carved slab, an arcade of red posts, a hall under red double roofs on top."""

from __future__ import annotations

import numpy as np
from shapely.geometry import box

from ..geo import LocalFrame
from ..mesh import Mesh
from . import _county_north as N
from . import _hsinchu_parts as H
from ._hsinchu_parts import tone

NAME = "芎林文林閣"
POSITION = (24.773572, 121.082815)
REACH = 45.0
VIEW = ((24.773170, 121.082660), (24.773450, 121.082770))
SOURCES = [
    H.OSM, N.SURVEY,
    N.photos("Wen-Lin Temple", "front with steps, slab, posts, balcony and roofs; heights are estimated from the steps"),
]
KEY = "county_wenlin_temple"
FACING = 196.0
HALF, DEPTH, UP, RISE = 13.4, 30.5, 4.9, 2.0  # balcony above the arcade, arcade above the yard
RED, ROOF, GREEN, BODY = tone("#c22a20"), tone("#a8402c", 0.72), tone("#4a5a54"), tone("#b9a596")
replaces = N.marked(KEY)


def _axes(frame, mesh: Mesh, z: float = 0.0) -> H.Placed:
    x, y = frame.to_local(*POSITION)
    return H.Placed(mesh, x - 4.25, y - 14.7, z, FACING)


def amend(features: list[dict]) -> None:
    N.mark(features, KEY, "文林閣", [(0.0, 0.0)])
    N.paved(features, KEY, N.find(features, "文林閣"), (0.0, 0.0), lambda: [N.corners(_axes(LocalFrame(*POSITION), Mesh()), -14.2, 14.2, -17.0, DEPTH + 1.0)])


def _slab(m: H.Placed) -> None:
    """The sloping slab with a dragon in relief between the two flights."""
    a, b, low, high = -12.0, -6.6, -RISE + 0.35, 1.2
    pale = tone("#c3c6bf")
    m.add(np.array([(-3.4, a, low), (3.4, a, low), (2.7, b, high), (-2.7, b, high), (-3.4, a, -RISE - 0.5), (3.4, a, -RISE - 0.5), (2.7, b, -RISE - 0.5), (-2.7, b, -RISE - 0.5)]), [[0, 1, 2], [0, 2, 3], [4, 5, 1], [4, 1, 0], [5, 6, 2], [5, 2, 1], [6, 7, 3], [6, 3, 2], [7, 4, 0], [7, 0, 3]], "stone", pale)
    slope = lambda t, x: (x * (3.4 - 0.7 * t), a + (b - a) * t, low + (high - low) * t)
    for t0, x0, t1, x1 in ((0.04, -0.94, 0.04, 0.94), (0.96, -0.94, 0.96, 0.94), (0.04, -0.94, 0.96, -0.94), (0.04, 0.94, 0.96, 0.94)):
        m.beam(slope(t0, x0), slope(t1, x1), 0.22, 0.16, "stone", tone("#aeb2ab"), solid=False)
    path = [np.add(slope(t, 0.52 * np.sin(t * 9.0)), (0, 0, 0.05)) for t in np.linspace(0.12, 0.88, 26)]
    N.tube(m, path, 0.2, "stone", tone("#a3a8a2"), 6, solid=False)
    N.ball(m, slope(0.9, 0.0), (0.42, 0.42, 0.26), "stone", tone("#a3a8a2"), solid=False)
    for t in np.linspace(0.1, 0.9, 9):
        for x in (-0.72, 0.72):
            N.ball(m, slope(t, x), (0.3, 0.26, 0.12), "stone", tone("#b3b7b0"), segments=7, solid=False)


def _lower(m: H.Placed) -> None:
    """Terrace, steps, the arcade with red posts, and the closed ground floor behind it."""
    H.block(m, -HALF, HALF, -8.0, 3.0, -RISE - 2.0, 0.0, "stone", tone("#9d9a92"))
    H.stairs(m, -9.6, 9.6, -8.0, -RISE, 0.0, "stone", H.GRANITE, run=0.34)
    _slab(m)
    for s in (-1, 1):
        N.railing_stone(m, [(s * 9.7, -12.2, -RISE), (s * 9.7, -8.1, 0.0)], 0.95, GREEN)
        N.railing_stone(m, [(s * 9.7, -8.0, 0.0), (s * 13.2, -8.0, 0.0), (s * 13.2, 2.8, 0.0)], 0.95, GREEN)
        N.guardian(m, s * 4.2, -12.6, -RISE, 0.45, N.WHITE, s, base=0.5)
    H.block(m, -HALF, HALF, 3.0, DEPTH, -RISE - 2.0, UP, "plaster", BODY)
    H.block(m, -9.4, 9.4, -3.6, 3.0, UP - 0.35, UP, "concrete", BODY, bottom=True)
    for x in (-8.6, -3.5, 3.5, 8.6):
        H.blocks(m, [(x - 0.32, x + 0.32, -3.4, -2.76, 0.0, UP - 0.35), (x - 0.4, x + 0.4, -3.5, -2.66, 0.0, 0.3)], "painted_metal", RED)
        H.panel(m, H.opening(x, 0.6, 0.42, 3.2), -3.42, "wood", tone("#7d1b14"), depth=0.03, solid=False)
        H.sign(m, {-8.6: "文章華國", -3.5: "詩禮傳家", 3.5: "聖教昌明", 8.6: "學海無涯"}[x], x, -3.46, 0.9, 0.36, H.GILT, vertical=True, depth=0.015)
    for x in (-6.8, 6.8):
        H.column(m, x, 0.4, 0.0, UP - 0.35, 0.28, "painted_metal", RED)
    H.painted_beam(m, -9.3, 9.3, -3.1, UP - 0.95, 0.6, 0.3)
    H.panel(m, box(-3.0, 0.5, 3.0, 3.3), 2.95, "stone", tone("#7d9189"), depth=0.06)
    for k in np.linspace(-2.4, 2.4, 9):  # trees and figures of the relief
        N.ball(m, (k, 2.92, 1.7 + 0.5 * np.sin(k * 5)), (0.32, 0.08, 0.45), "stone", tone("#93a59d"), segments=7, solid=False)
    for s in (-1, 1):
        H.panel(m, H.opening(s * 6.2, 0.0, 3.6, 3.2), 2.96, "painted_metal", tone("#8f9493"), solid=False)
        H.blocks(m, [(s * 6.2 - 1.8, s * 6.2 + 1.8, 2.93, 2.96, z, z + 0.03) for z in np.arange(0.2, 3.2, 0.18)], "painted_metal", tone("#777c7b"), solid=False)


def _upper(m: H.Placed) -> None:
    """The balcony with its rail of dark green stone, the hall of letters, two pavilions, a side stair at each end."""
    H.block(m, -7.0, 7.0, -3.9, -3.7, UP - 0.3, UP + 0.95, "painted_metal", tone("#24272a"), bottom=True)
    N.railing_stone(m, [(-9.4, -3.5, UP), (9.4, -3.5, UP)], 1.05, GREEN)
    for s, words in ((-1, "金榜題名"), (1, "魁星點斗")):
        H.plaque(m, words, s * 8.2, -3.72, UP - 0.42, 2.3, 0.5, 0.36, ground=tone("#8e1f17"))
        N.railing_stone(m, [(s * 9.4, -3.5, UP), (s * 9.4, 3.0, UP)], 1.05, GREEN)
        # The stairs climb beside the arcade and reach the roof of the ground floor
        x = sorted((s * 10.2, s * 12.6))
        H.stairs(m, *x, 3.0, 0.0, UP, "stone", H.GRANITE, run=0.30, foot=0.5)
        for q in x:
            N.railing_stone(m, [(q, 3.0 - 9.3, 0.1), (q, 3.0, UP)], 0.95, GREEN)
        N.railing_stone(m, [(s * 12.8, 3.1, UP), (s * 13.2, 3.1, UP), (s * 13.2, DEPTH - 0.3, UP)], 1.05, GREEN)
        N.railing_stone(m, [(s * 9.4, 3.1, UP), (s * 10.0, 3.1, UP)], 1.05, GREEN)
        N.turret(m, s * 11.0, 17.5, UP, [("open", 1.9, 2.9, "roof"), ("open", 1.4, 0.8, "roof")], 6, ROOF, ("plaster", tone("#7a2a20")), RED, dragons=0.0)
    y0, y1 = 2.4, 19.5
    H.block(m, -8.9, 8.9, y0 - 0.6, y1, UP, UP + 0.32, "stone", H.GRANITE)
    H.stairs(m, -3.0, 3.0, y0 - 0.6, UP, UP + 0.32, "stone", H.GRANITE)
    floor = UP + 0.32
    doors = [H.opening(x, floor, w, 2.9) for x, w in ((0, 2.6), (-4.6, 1.9), (4.6, 1.9))]
    wall = box(-8.3, floor, 8.3, floor + 4.0)
    for door in doors:
        wall = wall.difference(door)
        H.panel(m, door.buffer(0.14, join_style="mitre").difference(door).intersection(box(-9, floor, 9, 20)), y0 + 2.8, "wood", H.GILT, depth=0.06, solid=False)
    H.panel(m, wall, y0 + 2.86, "wood", tone("#7d2a1c"), depth=0.3, back=True)
    H.blocks(m, [(s * 8.3 - 0.15, s * 8.3 + 0.15, y0 + 2.86, y1 - 0.3, floor, floor + 4.0) for s in (-1, 1)] + [(-8.3, 8.3, y1 - 0.5, y1 - 0.2, floor, floor + 4.0)], "plaster", BODY)
    H.block(m, -8.4, 8.4, y0, y1 - 0.2, floor + 3.95, floor + 4.1, "wood", tone("#4a1c12"), bottom=True)
    for x in np.linspace(-8.2, 8.2, 6):
        H.temple_column(m, x, y0 + 0.2, floor, 3.9, 0.24, tone("#6f8b88") if abs(x) < 2 else RED, carved=abs(x) < 2)
    H.painted_beam(m, -8.4, 8.4, y0 + 0.2, floor + 2.9, 0.42)
    H.painted_beam(m, -8.4, 8.4, y0 + 0.2, floor + 3.4, 0.55, 0.24)
    H.altar(m, 0.0, 14.5, floor, 5.0, 3.4)
    H.burner(m, 0.0, y0 - 2.6, UP, 0.8, tone("#8a6c34"))
    N.hall_tiers(m, -8.6, 8.6, y0 - 0.1, y1 - 3.0, floor + 3.95, [(0.15, 0.0), (1.5, 1.2)], ROOF, ("plaster", N.WHITE), RED, over=1.7, bay=3.3, figures=0.0, lift=0.75)
    H.plaque(m, "文林閣", 0.0, y0 + 1.0, floor + 5.9, 2.6, 0.78, 0.6)


def _yard(frame, ground) -> float:
    p = _axes(frame, Mesh()).world([(x, -15.0, 0) for x in np.linspace(-9, 9, 9)])[:, :2]
    return float(np.median(ground(*p.T)))


def site(frame, ground, features) -> list[dict]:
    at = _axes(frame, Mesh())
    level = _yard(frame, ground)
    return [
        N.pad(ground, N.corners(at, -14.2, 14.2, -6.0, 2.8), level + RISE - 0.15, 3.0),
        N.pad(ground, N.corners(at, -11.0, 11.0, -16.5, -9.0), level - 0.03, 4.0),
        N.pad(ground, N.corners(at, -HALF + 1.0, HALF - 1.0, 0.0, DEPTH - 1.5), level + RISE - 0.5, 0.0),
    ]


def build(frame, ground, features) -> Mesh:
    mesh = Mesh()
    m = _axes(frame, mesh, _yard(frame, ground) + 0.03 + RISE)
    _lower(m)
    _upper(m)
    return mesh


def trees(frame, features) -> list[dict]:
    at = _axes(frame, Mesh())
    return H.plants(at, "banyan", [(-14.5, -13.0), (15.0, -14.0)], 9.0) + H.plants(at, "broadleaf", [(s * 17.5, y) for s in (-1, 1) for y in (0.0, 9.0, 18.0)], 8.0)
