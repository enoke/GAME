"""代勸堂 on 飛鳳山: a temple of dark carved stone below red double roofs, half way up the hill, and the pavilions of the path around it."""

from __future__ import annotations

import numpy as np
from shapely.geometry import Point, Polygon, box
from shapely.ops import unary_union

from ..geo import LocalFrame
from ..mesh import Mesh
from . import _county_north as N
from . import _hsinchu_parts as H
from ._hsinchu_parts import tone

NAME = "飛鳳山代勸堂"
POSITION = (24.764500, 121.108207)
REACH = 215.0
VIEW = ((24.764330, 121.107950), (24.764470, 121.108160))
SOURCES = [
    H.OSM, N.SURVEY,
    {"source": "Photos of the trail on 飛鳳山 (front of 代勸堂, pavilion 展望亭; heights are estimated against cars and people, looked at only)", "license": "facts only", "credit": "Wikimedia Commons", "url": "https://commons.wikimedia.org/wiki/File:飛鳳山牌樓_Feifengshan_Archway_-_panoramio.jpg"},
]
KEY = "county_feifeng_mountain"
FACING = 236.7
HALF, DEPTH, WALL = 20.3, 26.7, 4.1
LEVEL, YARD = (-21.5, 21.5, -12.5, 27.5), (-20.0, 16.0, -11.5, -1.6)  # level ground, and the asphalt before the temple
BLACK, RED, ROOF, GOLD = tone("#43464a"), tone("#b3271e"), tone("#9c3526", 0.72), tone("#c9a24a")
# Pavilions of the path: 展望亭 first, then 第一涼亭 and two without a name
PAVILIONS = [((24.764736, 121.106284), N.ORANGE), ((24.766294, 121.110029), tone("#8a7a66", 0.6)), ((24.764386, 121.107829), N.ORANGE), ((24.765044, 121.108865), N.ORANGE)]
replaces = N.marked(KEY)


def _axes(frame, mesh: Mesh, z: float = 0.0) -> H.Placed:
    base = H.Placed(Mesh(), *frame.to_local(*POSITION), 0.0, FACING)
    x, y = base.world([(0.0, -13.3, 0)])[0, :2]
    return H.Placed(mesh, x, y, z, FACING)


def amend(features: list[dict]) -> None:
    N.mark(features, KEY, "代勸堂", [(0.0, 0.0)])
    N.paved(features, KEY, N.find(features, "代勸堂"), (0.0, 0.0), lambda: [N.corners(_axes(LocalFrame(*POSITION), Mesh()), *LEVEL)])


def _carved(m: H.Placed, x0: float, x1: float, tall: float) -> None:
    """A wall of black stone with small carved fields around a round picture."""
    H.block(m, x0, x1, 0.0, 0.5, -1.0, tall, "stone", BLACK)
    middle, radius = (x0 + x1) / 2, 1.05
    grid = [(a, b) for a in np.arange(x0 + 0.15, x1 - 0.7, 0.8) for b in np.arange(0.35, tall - 0.6, 0.9) if np.hypot(a + 0.35 - middle, b + 0.4 - 2.1) > radius + 0.55]
    H.blocks(m, [(a, a + 0.7, -0.03, 0.0, b, b + 0.8) for a, b in grid], "stone", tone("#5b5f63"), solid=False)
    H.blocks(m, [(a + 0.18, a + 0.5, -0.05, -0.03, b + 0.14, b + 0.62) for a, b in grid], "stone", tone("#7a7d7e"), solid=False)
    for r, y, colour in ((radius, -0.05, tone("#8fb3a6")), (radius * 0.82, -0.06, tone("#c7cbb9")), (radius * 0.62, -0.07, tone("#54685f"))):
        H.panel(m, H.disc(middle, 2.1, r, 24), y, "stone", colour, depth=0.03, solid=False)
    for a in np.linspace(0, 2 * np.pi, 8)[:-1]:
        N.ball(m, (middle + 0.36 * np.cos(a), -0.09, 2.1 + 0.36 * np.sin(a)), (0.17, 0.05, 0.17), "stone", GOLD, segments=6, solid=False)


def _rail(m: H.Placed, path) -> None:
    """The balcony rail of red fields between golden posts."""
    N.railing_stone(m, path, 1.0, GOLD, 1.8, tone("#8e2c22"))


def _temple(m: H.Placed) -> None:
    porch = 4.9
    for s in (-1, 1):
        a, b = sorted((s * porch, s * 14.6))
        _carved(m, a, b, WALL)
        H.block(m, a, b, 0.5, DEPTH, -1.5, WALL, "brick", tone("#b9705a", 0.8))
        side = sorted((s * 14.6, s * HALF))
        H.block(m, *side, 0.6, DEPTH, -1.5, WALL - 0.3, "brick", tone("#a85c48", 0.8))
        H.panel(m, H.opening(s * 17.4, 0.0, 3.4, 2.7), 0.58, "painted_metal", tone("#8c9090"), solid=False)
        H.blocks(m, [(*sorted((s * porch, s * HALF)), 0.0, DEPTH, WALL, WALL + 0.2)], "concrete", H.CONCRETE, bottom=True)
        _rail(m, [(s * porch, 0.25, WALL + 0.2), (s * HALF, 0.25, WALL + 0.2), (s * HALF, 14.0, WALL + 0.2)])
        # A pavilion on the flat roof at each side
        N.turret(m, s * 12.0, 5.2, WALL + 0.2, [("open", 2.7, 2.6, "roof"), ("open", 1.9, 0.8, "roof")], 6, ROOF, ("plaster", tone("#7a2a20")), RED, dragons=1.2)
        H.blocks(m, [(*sorted((s * porch, s * (porch + 0.5))), -0.25, 0.6, -0.5, WALL + 1.2)], "stone", BLACK)
        H.sign(m, "飛鳳鍾靈" if s > 0 else "代天宣化", s * (porch + 0.25), -0.27, 0.9, 0.34, GOLD, vertical=True, depth=0.015)
    # Porch: three doors behind columns with dragons
    H.block(m, -porch, porch, -1.4, DEPTH, -1.5, 0.0, "stone", H.GRANITE)
    H.stairs(m, -porch, porch, -1.4, -0.45, 0.0, "stone", H.GRANITE)
    doors = [H.opening(x, 0.0, w, h) for x, w, h in ((0, 2.0, 3.0), (-3.2, 1.3, 2.7), (3.2, 1.3, 2.7))]
    H.panel(m, box(-porch, 0, porch, 5.3).difference(unary_union(doors)), 3.2, "stone", BLACK, depth=0.4, back=True)
    for door in doors:
        a, _, b, d = door.bounds
        H.panel(m, door.buffer(0.14, join_style="mitre").difference(door).intersection(box(-porch, 0, porch, 5)), 3.14, "wood", RED, depth=0.06, solid=False)
        H.blocks(m, [(k - 0.04, k + 0.04, 3.6, 3.6 + (b - a) / 2, 0.0, d) for k in (a + 0.04, b - 0.04)], "wood", RED, bottom=True)
    H.block(m, -porch, porch, 0.4, DEPTH, 5.1, 5.3, "wood", tone("#4a1c12"), bottom=True)
    H.blocks(m, [(s * porch - 0.15, s * porch + 0.15, 0.4, DEPTH, 0.0, 5.3) for s in (-1, 1)] + [(-porch, porch, DEPTH - 0.3, DEPTH, 0.0, 5.3)], "stone", BLACK)
    for x in (-2.0, 2.0):
        H.temple_column(m, x, 0.0, 0.0, 4.6, 0.3, tone("#8b8f90"), carved=True)
    for x in (-4.5, 4.5):
        H.temple_column(m, x, 0.0, 0.0, 4.6, 0.26, tone("#6d7174"))
    H.painted_beam(m, -porch, porch, 0.0, 4.0, 0.5, 0.2)
    H.painted_beam(m, -porch, porch, 0.0, 4.6, 0.6, 0.26)
    H.altar(m, 0.0, 14.0, 0.0, 5.2, 3.6)
    for x in (-3.4, 3.4):
        H.altar(m, x, 17.0, 0.0, 2.4, 3.0)
        H.lantern(m, x, 1.4, 4.3, 0.28)
    # Roofs: two over the porch, with the name between them, and a third over the main hall behind
    N.hall_tiers(m, -5.8, 5.8, -0.6, 9.8, 4.2, [(1.1, 0.0), (1.9, 0.9)], ROOF, ("wood", tone("#6e241a")), RED, over=1.5, bay=3.0, figures=1.6, lift=0.7)
    H.plaque(m, "代勸堂", 0.0, 0.12, 7.25, 3.2, 0.9, 0.7)
    N.hall_tiers(m, -10.5, 10.5, 13.0, 25.0, WALL + 0.2, [(3.6, 0.0)], ROOF, ("plaster", tone("#7a2a20")), RED, over=1.5, bay=3.4, figures=1.4, lift=0.7)


def _yard(m: H.Placed) -> None:
    """The bronze burner and parking places before the temple."""
    m.lathe((0.0, -6.2, 0.0), [(0.75, 0), (0.75, 0.2)], "stone", H.GRANITE, segments=16)
    H.burner(m, 0.0, -6.2, 0.2, 0.95, tone("#8a6c34"))
    H.blocks(m, [(x, x + 0.1, -10.2, -5.2, 0.0, 0.012) for x in np.arange(-19.0, -3.9, 2.5)] + [(x, x + 0.1, -10.2, -5.2, 0.0, 0.012) for x in np.arange(4.0, 17.0, 2.5)] + [(-19.0, -3.9, -10.3, -10.2, 0.0, 0.012), (4.0, 14.1, -10.3, -10.2, 0.0, 0.012)], "plaster", N.WHITE, solid=False)


def _floor(frame, ground) -> float:
    """The ground along the front decides: behind the temple the hill rises."""
    p = _axes(frame, Mesh()).world([(x, -2.5, 0) for x in np.linspace(-16, 8, 13)])[:, :2]
    return float(np.median(ground(*p.T)))


def _spots(frame) -> list[tuple[float, float]]:
    return [tuple(float(v) for v in frame.to_local(*place)) for place, _ in PAVILIONS]


def site(frame, ground, features) -> list[dict]:
    at = _axes(frame, Mesh())
    level = _floor(frame, ground)
    rings = [N.pad(ground, N.corners(at, *LEVEL), level, 7.0)]
    for x, y in _spots(frame):
        ring = np.array(Point(x, y).buffer(3.6, 6).exterior.coords)[:-1]
        rings.append(N.pad(ground, ring, fade=3.0))
    return rings


def build(frame, ground, features) -> Mesh:
    mesh = Mesh()
    level = _floor(frame, ground)
    _temple(_axes(frame, N.Fine(mesh), level + 0.45))
    at = _axes(frame, Mesh())
    yard = Polygon(N.corners(at, *YARD))
    N.pave(mesh, ground, yard.difference(N.streets(features, yard)), tone("#77756f"), "asphalt")
    _yard(_axes(frame, mesh, level + 0.05))
    for (x, y), (_, roof) in zip(_spots(frame), PAVILIONS):
        z = float(ground(x, y))
        N.pavilion(mesh, x, y, z, 2.4, 2.9, 6, roof, tone("#b5301f"), rise=2.2, base=0.32)
        mesh.lathe((x, y, z + 0.32), [(0.2, 0), (0.16, 0.6), (0.6, 0.66), (0.6, 0.76)], "stone", tone("#7f8a82"), segments=12)
        for a in np.arange(0, 2 * np.pi, np.pi / 2):
            mesh.lathe((x + 1.05 * np.cos(a), y + 1.05 * np.sin(a), z + 0.32), [(0.16, 0), (0.2, 0.2), (0.16, 0.42)], "stone", tone("#7f8a82"), segments=8)
    return mesh


def trees(frame, features) -> list[dict]:
    """The wood on the slope behind the temple."""
    at = _axes(frame, Mesh())
    rng = np.random.default_rng(3)
    spots = [(x, y) for x, y in zip(rng.uniform(-32, 34, 60), rng.uniform(30, 52, 60))]
    return H.plants(at, "broadleaf", spots, 10.0) + H.plants(at, "pine", [(23.5, -3.0), (24.5, 3.0), (25.0, -8.0)], 9.0)
