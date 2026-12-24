"""合興車站 on the Neiwan line, the "love station": the white timber station with red frames and a blue base, its deck over the old sidings,
the shelter 愛情車站, the blue carriage below a pergola, and the halt of today beside them.

Outlines come from the national survey of buildings, tracks and paths from OpenStreetMap; everything else was read from photos.
"""

from __future__ import annotations

import numpy as np
from shapely.geometry import LineString, Polygon, box
from shapely.ops import unary_union

from ..mesh import Mesh
from . import _county_south as S
from . import _hsinchu_parts as H
from ._hsinchu_parts import tone

NAME = "合興車站"
POSITION = (24.71674, 121.15471)
VIEW = ((24.71669, 121.15434), (24.71664, 121.15449))
SOURCES = [
    H.OSM,
    S.SURVEY,
    {"source": "合興車站的歷史與外觀（一九五〇年代木造站房、愛情車站）", "license": "facts only", "credit": "輕旅行", "url": "https://travel.yam.com/article/125851"},
]
HOUSE = [(24.716686, 121.154430), (24.716597, 121.154469), (24.716592, 121.154456), (24.716551, 121.154474), (24.716573, 121.154538), (24.716704, 121.154477)]
WAITING = [(24.716630, 121.154332), (24.716654, 121.154395), (24.716689, 121.154378), (24.716666, 121.154314)]
CARRIAGE = [(24.717087, 121.155045), (24.716995, 121.154815), (24.716956, 121.154832), (24.717047, 121.155062)]
HOUSE_FACING, WAITING_FACING, SHELTER_FACING, STAIR_FACING, PLATFORM_FACING = 248.3, 157.0, 336.4, 70.0, 146.0
# The rest in metres east and north of POSITION
YARD = [(-38.0, -0.5), (-40.5, -9.0), (-41.5, -12.0), (-41.5, -17.0), (-36.0, -18.5), (-29.0, -22.0), (-23.0, -22.5), (-16.0, -20.0), (-8.0, 2.0), (-8.0, 21.0), (-26.0, 13.5), (-43.0, 6.0)]
DECK = [(-43.0, 0.0), (-40.8, -6.4), (-31.5, -2.6), (-29.3, -4.6), (-30.6, -7.0), (-25.5, -20.0), (-23.5, -19.2), (-28.4, -6.0), (-23.6, -4.0), (-10.0, 4.0), (-9.0, 21.0), (-26.0, 13.6), (-42.6, 6.4)]
PATH = [(-39.8, -15.6), (-39.8, -13.0), (-35.5, -12.6), (-30.0, -9.4), (-28.0, -14.4), (-34.0, -15.8)]
SHELTER, STAIR = (-33.6, 11.4), (-40.0, -14.3)
WHITE, RED, BLUE, TILE = tone("#e9e8e2"), tone("#7a2420"), tone("#1f43b4", 0.85), tone("#4c4f54")
PLATE, SIGN = tone("#1d3fb0", 0.9), tone("#eceff2", 0.95)
WOOD, DARK, DECKING = tone("#6b4634"), tone("#4b2f25"), tone("#8b7868")
CONCRETE, RUST = tone("#a19d94"), tone("#6a5145")
claim = H.Claim()


def _spot(frame) -> np.ndarray:
    return np.array(frame.to_local(*POSITION), float)


def _facing(normal) -> float:
    """The compass direction of a vector."""
    return float(np.degrees(np.arctan2(normal[0], normal[1])) % 360)


def _shape(frame, points) -> Polygon:
    return Polygon(_spot(frame) + np.asarray(points, float))


def _level(frame, ground) -> float:
    x, y = (_spot(frame) + np.array([(-30, -9), (-29, -12), (-28, 2), (-20, 6), (-33, 2)])).T
    return float(np.median(ground(x, y)))


def site(frame, ground, features) -> list[dict]:
    claim.set(Polygon(S.ring(frame, HOUSE)).buffer(0.6), Polygon(S.ring(frame, WAITING)).buffer(0.6), Polygon(S.ring(frame, CARRIAGE)).buffer(0.6))
    return [{"ring": (_spot(frame) + np.asarray(YARD)).tolist(), "height": _level(frame, ground), "fade": 2.0}]


def replaces(feature: dict) -> bool:
    return feature["kind"] == "building" and feature["shape"] == "area" and (feature["tags"].get("name") == NAME or claim.holds(feature))


# --- houses ----------------------------------------------------------------------------------------------------

def _boards(m: H.Placed, x0: float, x1: float, z1: float, holes, y: float = 0.0, z0: float = 0.0) -> None:
    """A wall of white boards on a blue base."""
    S.timber_wall(m, x0, x1, z0, z1, holes, WHITE, y=y, base=(0.42, "painted_metal", BLUE), frame=RED, bars=(3, 3), step=0.2)


def _little_roof(m: Mesh, x0: float, x1: float, z: float, out: float = 0.8) -> None:
    """A narrow tiled roof over a window or a door, on slanting struts."""
    v = [(x, y, z + (0.3 if y else 0.0) + up) for up in (-0.08, 0.05) for x, y in ((x0, -out), (x1, -out), (x1, 0.0), (x0, 0.0))]
    m.add(v, H._BOX[:8], "wood", RED)
    m.add(v[4:], [[0, 1, 2], [0, 2, 3]], "roof_tiles", TILE, uv=[[0, 0], [x1 - x0, 0], [x1 - x0, out], [0, out]])
    for x in (x0 + 0.25, x1 - 0.25):
        m.beam((x, -0.02, z - 0.55), (x, -out + 0.15, z - 0.02), 0.07, 0.07, "wood", RED, solid=False)


def _front_gable(m: Mesh, x0: float, x1: float, y0: float, y1: float, z: float, rise: float) -> None:
    """A roof whose gable looks to the front, with a red edge and a round tile on top."""
    S.gable(m, x0, x1, y0, y1, z, rise, TILE, ("wood", WHITE), 0.45, 0.5, along_x=False, ridge=TILE, edge=RED)
    middle = (x0 + x1) / 2
    m.lathe((middle, y0 - 0.45, z + rise), [(0.16, 0.0), (0.2, 0.18), (0.08, 0.34), (0.13, 0.46), (0.0, 0.6)], "roof_tiles", TILE, segments=8, solid=False)


def _station(mesh: Mesh, frame, z: float) -> None:
    corner = S.ring(frame, HOUSE)[0]
    m = H.Placed(mesh, *corner, z, HOUSE_FACING)
    wing, long, end, deep = 5.2, 10.55, 15.4, 5.1
    door, window = H.opening(1.65, 0.0, 1.55, 2.7), H.opening(3.55, 0.75, 1.75, 1.95)
    _boards(m, 0.0, wing, 3.25, [door, window])
    _boards(m.side(0.0, deep / 2, 90.0), -deep / 2, deep / 2, 3.25, [H.opening(0.2, 0.8, 1.7, 1.55)])
    _boards(m.side(wing / 2, deep, 180.0), -wing / 2, wing / 2, 3.25, [H.opening(0.0, 0.9, 1.6, 1.4)])
    _little_roof(m, 0.45, wing + 0.1, 2.78)
    _little_roof(m.side(0.0, deep / 2, 90.0), -0.95, 1.35, 2.42, 0.65)
    H.blocks(m, [(x - 0.07, x + 0.07, -0.05, 0.05, 0.0, 3.25) for x in (0.05, wing - 0.05)], "wood", RED, solid=False)
    H.block(m, wing - 0.1, wing, 0.0, deep, 2.5, 3.25, "wood", WHITE)
    _front_gable(m, 0.0, wing, 0.0, deep, 3.25, 1.62)
    for i, letter in enumerate("合興車站"):
        x = 0.98 + 1.08 * i
        H.block(m, x - 0.28, x + 0.28, -0.05, 0.0, 3.32, 3.88, "painted_metal", PLATE, bottom=True, solid=False)
        S.letters(m, letter, x, -0.06, 3.4, 0.42, SIGN, "kai")
    # The low wing: open porch with doors behind it
    back = 1.15
    _boards(m, wing, long, 2.62, [H.opening(wing + 0.55, 0.95, 0.75, 1.5), H.opening(wing + 2.75, 0.0, 2.5, 2.35), H.opening(long - 0.72, 0.95, 1.15, 1.5)], y=back)
    _boards(m.side((wing + long) / 2, deep, 180.0), -(long - wing) / 2, (long - wing) / 2, 2.62, [H.opening(0.0, 0.9, 2.4, 1.4)])
    H.blocks(m, [(x - 0.07, x + 0.07, -0.02, 0.12, 0.0, 2.55) for x in (wing + 0.25, wing + 2.6, long - 0.2)] + [(wing, long, -0.02, 0.12, 2.42, 2.6)], "wood", RED, bottom=True)
    S.gable(m, wing + 0.1, long + 0.4, 0.0, deep, 2.62, 1.25, TILE, None, 0.45, 0.0, ridge=TILE, edge=RED)
    H.block(m, long - 1.35, long - 0.1, back - 0.12, back, 0.0, 0.8, "painted_metal", BLUE, solid=False)
    # The annex at the south end, a little in front of the rest
    front = -1.4
    annex = m.side((long + end) / 2, front, 0.0)
    half = (end - long) / 2
    H.wall(annex, (-half, 0.0, half, 2.75), [H.opening(0.75, 0.0, 2.6, 2.25)], "wood", WHITE, frame=RED, bars=(4, 2))
    H.wall(m.side(end, (front + deep) / 2, 270.0), (-(deep - front) / 2, 0.0, (deep - front) / 2, 2.75), [H.opening(0.0, 0.9, 2.0, 1.3)], "wood", WHITE, frame=RED)
    H.wall(m.side(long, front / 2, 90.0), (front / 2, 0.0, -front / 2, 2.75), [], "wood", WHITE)
    H.wall(m.side((long + end) / 2, deep, 180.0), (-half, 0.0, half, 2.75), [], "wood", WHITE)
    _front_gable(m, long, end, front, deep, 2.75, 1.2)
    # The red booth before it, and the signs on the wall
    x0, x1, y0 = long + 0.35, long + 2.35, front - 1.1
    H.blocks(m, [(x0, x1, y0, front - 0.05, 0.0, 0.95)], "painted_metal", SIGN)
    H.blocks(m, [(x - 0.05, x + 0.05, y - 0.05, y + 0.05, 0.0, 2.15) for x in (x0 + 0.05, x1 - 0.05) for y in (y0 + 0.05, front - 0.1)] + [(x0, x1, y0, y0 + 0.1, z0, z0 + 0.1) for z0 in (0.95, 2.05)], "wood", tone("#a5302a"), bottom=True)
    S.gable(m, x0, x1, y0, front - 0.05, 2.15, 0.42, TILE, ("wood", tone("#a5302a")), 0.15, 0.15, along_x=False, ridge=None, edge=tone("#a5302a"))
    S.stall(m.side(0.0, 0.0, 0.0, 0.2), x0 + 0.12, x1 - 0.12, y0 + 0.12, front - 0.35, S.Pick(7), 0.0, 0.2)
    for i, (shade,) in enumerate(((tone("#e7d489"),), (tone("#23272b"),), (tone("#23272b"),))):
        H.block(annex, -half + 0.05, -half + 0.3, -0.4, -0.02, 2.2 - 0.42 * i, 2.52 - 0.42 * i, "painted_metal", shade, bottom=True, solid=False)
    # Things that stand on the deck
    _bicycle(H.Placed(m, 3.6, -0.55, 0.0, 180.0))
    for i, shade in enumerate(("#8fcfc4", "#e8dfc6", "#e39a55", "#e6c04a")):
        _chair(m.side(-0.75, deep / 2, 90.0), -0.95 + 0.62 * i, 0.0, tone(shade, 0.85))
    for x in (4.4, 5.6):
        H.blocks(m, [(x - 0.42, x + 0.42, -3.6, -2.85, -0.4, 0.38), (x - 0.42, x + 0.42, -2.98, -2.78, -0.4, 1.0)], "concrete", tone("#a89f8c"))
    # Floor: dark between the walls
    H.block(m, 0.05, end, 0.05, deep - 0.05, -0.8, 0.01, "wood", tone("#4a3a30"))


def _chair(m: Mesh, x: float, y: float, colour) -> None:
    H.blocks(m, [(x - 0.22, x + 0.22, y - 0.2, y + 0.22, 0.4, 0.45), (x - 0.21, x + 0.21, y + 0.18, y + 0.24, 0.45, 0.85)], "painted_metal", colour, bottom=True, solid=False)
    H.blocks(m, [(x + s * 0.16 - 0.02, x + s * 0.16 + 0.02, y + v - 0.02, y + v + 0.02, 0.0, 0.4) for s in (-1, 1) for v in (-0.15, 0.17)], "painted_metal", S.IRON, solid=False)


def _bicycle(m: Mesh) -> None:
    """An old bicycle with a basket of flowers, seen from the side."""
    t = np.linspace(0, 2 * np.pi, 17)
    for x in (-0.55, 0.55):
        S.rail(m, np.c_[x + 0.34 * np.cos(t), np.zeros(17), 0.35 + 0.34 * np.sin(t)], 0.02, tone("#3a2c25"), 4)
        for k in range(4):
            a = k * np.pi / 4
            m.beam((x - 0.33 * np.cos(a), 0, 0.35 - 0.33 * np.sin(a)), (x + 0.33 * np.cos(a), 0, 0.35 + 0.33 * np.sin(a)), 0.008, 0.008, "painted_metal", S.STEEL, solid=False)
    rust = tone("#5a3a2a")
    for p, q in (((-0.55, 0.35), (-0.12, 0.85)), ((-0.12, 0.85), (0.4, 0.88)), ((-0.05, 0.32), (0.42, 0.78)), ((-0.55, 0.35), (-0.05, 0.32)), ((-0.05, 0.32), (-0.14, 0.95)), ((0.55, 0.35), (0.38, 1.05))):
        m.beam((p[0], 0, p[1]), (q[0], 0, q[1]), 0.035, 0.035, "painted_metal", rust, solid=False)
    H.blocks(m, [(-0.28, 0.0, -0.08, 0.08, 0.95, 1.02), (0.36, 0.42, -0.28, 0.28, 1.03, 1.07), (0.45, 0.85, -0.2, 0.2, 0.75, 0.95)], "wood", tone("#6b4a34"), bottom=True, solid=False)
    H.block(m, 0.47, 0.83, -0.18, 0.18, 0.95, 1.15, "grass", tone("#9a8fc0"), solid=False)


def _waiting(mesh: Mesh, frame, z: float) -> None:
    """The small house across the yard: open to the south-east, with paintings on its closed walls."""
    ring = S.ring(frame, WAITING)
    plot = H.Plot(*((ring[0] + ring[1]) / 2).tolist(), WAITING_FACING, 6.9, 4.2)
    m = plot.placed(mesh, z)
    w, d, top = plot.width / 2, plot.depth, 2.6
    H.block(m, -w, w, 0.0, d, -0.8, 0.02, "concrete", tone("#8f8b83"))
    H.blocks(m, [(-w, w, d - 0.18, d, 0.0, top), (-w, -w + 0.18, 1.1, d, 0.0, top), (w - 0.18, w, 1.1, d, 0.0, top)], "plaster", WHITE)
    H.blocks(m, [(x - 0.07, x + 0.07, 0.02, 0.16, 0.0, top) for x in np.linspace(-w + 0.1, w - 0.1, 5)] + [(-w, w, 0.0, 0.16, top - 0.2, top)], "wood", RED, bottom=True)
    H.block(m, -w + 0.2, w - 0.2, d - 0.75, d - 0.2, 0.0, 0.48, "painted_metal", BLUE)
    S.gable(m, -w, w, 0.0, d, top, 1.35, TILE, ("wood", WHITE), 0.5, 0.45, ridge=TILE, edge=RED)
    for face, half, tall in ((m.side(0.0, d, 180.0), w, 2.45), (m.side(-w, d / 2, 90.0), d / 2 - 0.55, 2.5)):
        _painting(face, half, tall, 3 if half > 3 else 5)


def _painting(m: Mesh, half: float, tall: float, seed: int) -> None:
    """Waves in blue and pink with birds above them."""
    random = np.random.default_rng(seed)
    low = 0.35
    H.panel(m, box(-half + 0.1, low, half - 0.1, tall), -0.01, "painted_metal", tone("#6a4f86", 0.8), solid=False)
    x = np.linspace(-half + 0.1, half - 0.1, 25)
    for k, shade in enumerate(("#c2607e", "#dd8f96", "#4f83b4", "#2f5f9c", "#254a80")):
        base = low + (tall - low) * (0.72 - 0.15 * k)
        wave = base + 0.16 * np.sin(x * (1.3 + 0.35 * k) + random.uniform(0, 6)) + 0.08 * np.sin(x * 3.1 + k)
        H.panel(m, Polygon([(x[0], low), (x[-1], low), *np.c_[x, wave][::-1]]), -0.014 - 0.004 * k, "painted_metal", tone(shade, 0.8), solid=False)
    for _ in range(7):
        a, b, s = random.uniform(-half + 0.6, half - 0.6), random.uniform(low + (tall - low) * 0.45, tall - 0.25), random.uniform(0.16, 0.3)
        H.panel(m, Polygon([(a - s, b + 0.5 * s), (a, b - 0.1 * s), (a + s, b + 0.6 * s), (a + 0.2 * s, b - 0.4 * s), (a, b - 0.8 * s), (a - 0.2 * s, b - 0.35 * s)]).buffer(0), -0.04, "painted_metal", tone("#27325f", 0.8), solid=False)


# --- shelter, tracks and carriage ------------------------------------------------------------------------------

def _shelter(mesh: Mesh, frame, z: float) -> None:
    """愛情車站: a timber platform with a roof, boards with the names of the stops, and coloured seats."""
    m = H.Placed(mesh, *(_spot(frame) + SHELTER), z, SHELTER_FACING)
    w, d = 4.2, 2.7
    H.block(m, -w, w, 0.0, d, -1.0, 0.3, "wood", DECKING)
    H.block(m, -w - 0.9, -w, 0.2, d, -1.0, 0.12, "wood", DECKING)
    m = m.side(0.0, 0.0, 0.0, 0.3)
    posts = np.linspace(-w + 0.15, w - 0.15, 4)
    H.blocks(m, [(x - 0.07, x + 0.07, y - 0.07, y + 0.07, 0.0, 2.75 if y < 1 else 2.5) for x in posts for y in (0.45, d - 0.12)], "wood", WOOD)
    slope = (2.95 - 2.55) / (d + 0.9)
    high = lambda y: 2.62 + (d - 0.12 - y) * slope
    v = [(x, y, high(y) + up) for up in (0.0, 0.14) for x, y in ((-w - 0.4, -0.5), (w + 0.4, -0.5), (w + 0.4, d + 0.4), (-w - 0.4, d + 0.4))]
    m.add(v, H._BOX, "wood", DARK)
    for x in np.arange(-w - 0.1, w + 0.2, 0.75):
        m.beam((x, -0.45, high(-0.45) - 0.06), (x, d + 0.35, high(d + 0.35) - 0.06), 0.06, 0.1, "wood", WOOD, solid=False)
    for y in (0.45, d - 0.12):
        H.block(m, -w, w, y - 0.05, y + 0.05, high(y) - 0.24, high(y) - 0.08, "wood", WOOD, bottom=True, solid=False)
    # Railings: balusters at the back and the west end, a low bench along the front
    H.blocks(m, [(-w, w, d - 0.16, d - 0.08, 0.92, 1.02)] + [(x - 0.03, x + 0.03, d - 0.15, d - 0.09, 0.0, 0.92) for x in np.arange(-w + 0.3, w, 0.17)] + [(w - 0.12, w - 0.04, 0.45, d - 0.1, 0.92, 1.02)] + [(w - 0.11, w - 0.05, y - 0.03, y + 0.03, 0.0, 0.92) for y in np.arange(0.65, d - 0.2, 0.17)], "wood", WOOD, bottom=True)
    H.blocks(m, [(-w + 0.9, w, 0.05, 0.27, 0.36, 0.46)] + [(x - 0.06, x + 0.06, 0.09, 0.23, 0.0, 0.36) for x in np.linspace(-w + 1.0, w - 0.15, 6)], "wood", WOOD, bottom=True)
    blue = tone("#24489c", 0.9)
    for x, wide in ((-2.75, 1.7), (-0.95, 1.3)):
        H.blocks(m, [(x - wide / 2 - 0.06, x + wide / 2 + 0.06, d - 0.36, d - 0.28, 1.0, 2.2)] + [(x + s * wide / 2 - 0.04, x + s * wide / 2 + 0.04, d - 0.36, d - 0.28, 0.0, 1.0) for s in (-1, 1)], "wood", DARK, bottom=True)
        for turn in (0.0, 180.0):
            face = H.Placed(m, x, d - 0.37 if turn == 0 else d - 0.27, 0.0, 180.0 - turn)
            H.block(face, -wide / 2, wide / 2, -0.01, 0.02, 1.06, 2.14, "painted_metal", SIGN, bottom=True, solid=False)
            if wide > 1.5:
                S.letters(face, "合興", 0.0, -0.03, 1.8, 0.27, blue, width=0.75)
                S.letters(face, "Hexing", 0.0, -0.03, 1.65, 0.11, blue)
                S.letters(face, "愛情", -0.5, -0.03, 1.36, 0.19, blue)
                S.letters(face, "幸福", 0.5, -0.03, 1.36, 0.19, blue)
                arrow = Polygon([(-0.2, 1.455), (-0.13, 1.5), (-0.13, 1.47), (0.13, 1.47), (0.13, 1.5), (0.2, 1.455), (0.13, 1.41), (0.13, 1.44), (-0.13, 1.44), (-0.13, 1.41)])
                H.panel(face, arrow, -0.03, "painted_metal", blue, solid=False)
            else:  # the plan of the place
                H.blocks(face, [(-0.5, 0.45, -0.016, -0.01, 1.78, 1.84), (-0.55, -0.45, -0.016, -0.01, 1.62, 2.0)] + [(-0.5 + 0.3 * i, -0.28 + 0.3 * i, -0.016, -0.01, 1.2, 1.36) for i in range(4)], "painted_metal", tone("#d9b83f", 0.85), bottom=True, solid=False)
    for i, shade in enumerate(("#8fcfa8", "#e8dfc6", "#dfe6e8", "#e0834a", "#e6c437")):
        _chair(H.Placed(m, 0.55 + 0.66 * i, d - 0.75, 0.0, 180.0), 0.0, 0.0, tone(shade, 0.85))
    H.block(m, -2.35, -0.55, 0.36, 0.42, 2.25, 2.62, "painted_metal", SIGN, bottom=True, solid=False)
    S.letters(m, "愛情車站", -1.45, 0.35, 2.31, 0.25, tone("#3f86c2", 0.9), width=1.5)


def _tracks(features) -> list[np.ndarray]:
    return [np.asarray(f["points"], float)[:, :2] for f in features if f["kind"] == "railway" and f["type"] == "disused" and f["shape"] == "line" and len(f["points"]) > 1]


def _sidings(mesh: Mesh, ground, lines, middle, deck: Polygon, z: float) -> None:
    """Rusty rails: on sleepers in the grass, flush with the boards where the deck covers them."""
    half = 0.5335
    for line in lines:
        s = LineString(line)
        n = max(2, round(s.length / 2.0))
        p = np.array([s.interpolate(k / n, normalized=True).coords[0] for k in range(n + 1)])
        keep = np.hypot(*(p - middle).T) < 170
        if keep.sum() < 3:
            continue
        p = p[np.flatnonzero(keep).min():np.flatnonzero(keep).max() + 1]
        g = np.asarray(ground(p[:, 0], p[:, 1]), float)
        g = np.convolve(np.pad(g, 2, mode="edge"), np.ones(5) / 5, "valid")
        inside = np.array([deck.covers(H.spot(*q)) for q in p])
        h = np.where(inside, z + 0.02, np.maximum(g, np.asarray(ground(p[:, 0], p[:, 1]), float)) + 0.16)
        way = np.gradient(p, axis=0)
        way /= np.linalg.norm(way, axis=1, keepdims=True)
        left = np.c_[-way[:, 1], way[:, 0]]
        for side in (-1, 1):
            H.lane(mesh, p + left * (side * half + 0.035), p + left * (side * half - 0.035), h - 0.13, h, "painted_metal", RUST, solid=False)
        for a, b, u, v in zip(p[:-1][~inside[:-1]], p[1:][~inside[:-1]], h[:-1][~inside[:-1]], h[1:][~inside[:-1]]):
            for k in (0.17, 0.5, 0.83):
                c, d = a + (b - a) * k, (b - a) / np.linalg.norm(b - a)
                at = H.Placed(mesh, *c, u + (v - u) * k - 0.13, float(np.degrees(np.arctan2(*d))))
                H.block(at, -0.95, 0.95, -0.1, 0.1, -0.2, 0.0, "wood", tone("#5c5047"), solid=False)


def _carriage(mesh: Mesh, frame, ground, tracks) -> None:
    """A blue passenger carriage with a white line, below a pergola of steel posts and slats."""
    ring = S.ring(frame, CARRIAGE)
    middle = ring.mean(0)
    way = ring[1] - ring[0]
    way /= np.linalg.norm(way)
    near = min((LineString(t) for t in tracks), key=lambda t: t.distance(H.spot(*middle)), default=None)
    if near is not None and near.distance(H.spot(*middle)) < 4:
        s = near.project(H.spot(*middle))
        a, b = (np.array(near.interpolate(s + k).coords[0]) for k in (-8, 8))
        middle, way = (a + b) / 2, (b - a) / np.linalg.norm(b - a)
    way = way if way[0] > 0 else -way
    m = H.Placed(mesh, *middle, float(np.max(ground(*(middle + way * np.linspace(-9, 9, 7)[:, None]).T))) + 0.18, _facing((-way[1], way[0])))  # one long side looks to the north
    blue, dark = tone("#2f62a8", 0.8), tone("#2c2d2f")
    half, long = 1.4, 9.8
    t = np.linspace(0, np.pi, 9)
    outline = Polygon([(-half, 0.95), (half, 0.95), *np.c_[half * np.cos(t), 2.95 + 0.62 * np.sin(t)]])
    roof = Polygon([*np.c_[(half + 0.04) * np.cos(t), 3.0 + 0.62 * np.sin(t)], (-half - 0.04, 2.9), (half + 0.04, 2.9)]).buffer(0)
    end = m.side(-long, 0.0, 90.0)
    H.panel(end, outline, 0.0, "painted_metal", blue, depth=2 * long, back=True)
    H.panel(end, roof, 0.02, "painted_metal", tone("#7d8488"), depth=2 * long - 0.04, back=True, solid=False)
    for face, span in ((m.side(0, -half, 0.0), long), (m.side(0, half, 180.0), long)):
        H.block(face, -span, span, -0.015, 0.0, 1.55, 1.72, "painted_metal", SIGN, bottom=True, solid=False)
        for x in np.linspace(-span + 2.0, span - 2.0, 10):
            H.block(face, x - 0.55, x + 0.55, -0.02, 0.0, 1.95, 2.75, "glass", H.PANE, bottom=True, solid=False)
            H.blocks(face, [(x - 0.6, x + 0.6, -0.03, 0.0, 1.9, 1.95), (x - 0.6, x + 0.6, -0.03, 0.0, 2.75, 2.8)], "painted_metal", tone("#8f9aa2"), bottom=True, solid=False)
        for x in (-span + 0.7, span - 0.7):
            H.block(face, x - 0.36, x + 0.36, -0.02, 0.0, 1.0, 2.85, "painted_metal", tone("#24508c", 0.8), bottom=True, solid=False)
    for turn, x in ((90.0, -long), (270.0, long)):
        face = m.side(x, 0.0, turn)
        H.block(face, -0.4, 0.4, -0.16, 0.0, 1.0, 2.95, "painted_metal", tone("#24508c", 0.8), bottom=True)
        H.block(face, -0.28, 0.28, -0.17, -0.15, 1.75, 2.75, "glass", H.PANE, bottom=True, solid=False)
        H.blocks(face, [(-0.12, 0.12, -0.4, 0.0, 0.8, 1.0), (-1.2, 1.2, -0.1, 0.0, 0.85, 1.0)], "painted_metal", dark, bottom=True, solid=False)
    H.block(m, -long, long, -1.2, 1.2, 0.75, 0.95, "painted_metal", dark, bottom=True)
    for x in (-long + 2.6, long - 2.6):
        H.blocks(m, [(x - 1.5, x + 1.5, s * 0.95 - 0.08, s * 0.95 + 0.08, 0.3, 0.62) for s in (-1, 1)], "painted_metal", dark, bottom=True, solid=False)
        for a in (-1.05, 1.05):
            for s in (-0.6, 0.5):
                H.panel(m, H.disc(x + a, 0.43, 0.43, 12), s, "painted_metal", dark, depth=0.1, back=True, solid=False)
    steel, slats = tone("#4a4d4c"), tone("#5d5148")
    H.blocks(m, [(x - 0.09, x + 0.09, y - 0.09, y + 0.09, -1.2, 4.75) for x in np.linspace(-11.6, 11.6, 7) for y in (-1.95, 1.95)], "painted_metal", steel)
    H.blocks(m, [(-12.2, 12.2, y - 0.08, y + 0.08, 4.75, 4.97) for y in (-1.95, 1.95)] + [(x - 0.04, x + 0.04, -2.6, 2.6, 4.97, 5.15) for x in np.arange(-12.0, 12.1, 0.6)], "wood", slats, bottom=True, solid=False)
    H.blocks(m, [(-11.6, 11.6, 1.93, 1.99, k, k + 0.09) for k in np.arange(3.5, 4.7, 0.28)], "wood", slats, bottom=True, solid=False)


# --- the yard --------------------------------------------------------------------------------------------------

def _heart(size: float) -> Polygon:
    t = np.linspace(0, 2 * np.pi, 33)[:-1]
    return Polygon(np.c_[16 * np.sin(t) ** 3, 13 * np.cos(t) - 5 * np.cos(2 * t) - 2 * np.cos(3 * t) - np.cos(4 * t)] * size / 32)


def _hearts(mesh: Mesh, ground, spots) -> None:
    """Large hearts between the rails, one of them on a green clover."""
    for i, (x, y, turn) in enumerate(spots):
        m = H.Placed(mesh, x, y, float(ground(x, y)), turn)
        heart = _heart(1.5)
        low = heart.bounds[1]
        up = 0.05 if i else 1.35
        shape = Polygon(np.asarray(heart.exterior.coords) + (0.0, up - low))
        H.panel(m, shape, -0.18, "painted_metal", tone("#efe9e2", 0.9) if i else tone("#c9423c", 0.85), depth=0.36, back=True)
        if not i:
            H.panel(m, Polygon(np.asarray(_heart(1.15).exterior.coords) + (0.0, up - low + 0.03)), -0.2, "painted_metal", tone("#eef0ee", 0.9), depth=0.4, back=True, solid=False)
            green = tone("#5fae3a", 0.85)
            H.blocks(m, [(-0.09, 0.09, -0.08, 0.08, -0.4, 1.5)], "painted_metal", green)
            for a in range(3):
                leaf = Polygon([(0, 0.75), (0.28, 0.95), (0.62, 0.92), (0.75, 0.66), (0.5, 0.42), (0.2, 0.5)])
                r = np.radians(-60 + 60 * a)
                p = (np.asarray(leaf.exterior.coords) - (0, 0.75)) @ np.array([[np.cos(r), -np.sin(r)], [np.sin(r), np.cos(r)]])
                H.panel(m, Polygon(p + (0, 0.75)).buffer(0), -0.06, "painted_metal", green, depth=0.12, back=True, solid=False)


def _entrance(mesh: Mesh, frame, ground, z: float) -> None:
    """Steps between concrete walls from the road, a white gate over them, and the wall that carries the name."""
    m = H.Placed(mesh, *(_spot(frame) + STAIR), z, STAIR_FACING)
    top = m.world([(0.0, 6.2, 0.0)])[0]
    high = float(ground(top[0], top[1])) - z + 0.03
    n = int(np.ceil(high / 0.16))
    y = 0.32 * n
    H.stairs(m, -1.0, 1.0, y, 0.0, high, "concrete", tone("#8b867c"), foot=1.0)
    H.block(m, -1.0, 1.0, y, y + 2.2, -1.0, high, "concrete", tone("#8b867c"))
    for x in (-1.22, 1.0):
        H.blocks(m, [(x, x + 0.22, -0.2 + k * y / 6, -0.2 + (k + 1) * y / 6 + 0.01, -1.0, high * (k + 1) / 6 + 0.75) for k in range(6)] + [(x, x + 0.22, y - 0.2, y + 2.2, -1.0, high + 0.9)], "concrete", CONCRETE)
    H.railing(m, [(-0.92, 0.0, 0.1), (-0.92, y, high + 0.1)], 0.9, S.STEEL, 1.6, 1)
    a, b = y + 0.5, y + 1.9
    white = tone("#e8e9e6", 0.85)
    for x in (-1.1, 1.1):
        S.rail(m, [(x, a, high + 0.8), (x, a, high + 2.4), (x, (a + b) / 2, high + 3.0), (x, b, high + 2.4), (x, b, high + 0.8)], 0.06, white, 6)
    S.rail(m, [(-1.1, (a + b) / 2, high + 3.0), (1.1, (a + b) / 2, high + 3.0)], 0.05, white, 6)
    H.lantern(m, 0.0, (a + b) / 2, high + 2.74, 0.12, tone("#b98a4a"))
    # The wall by the road; its letters stand on top and are read from the road
    p, q = _spot(frame) + (-45.4, -20.6), _spot(frame) + (-38.0, -25.4)
    way = (q - p) / np.linalg.norm(q - p)
    g = float(ground(*(p + way * 1.0)))
    wall = H.Placed(mesh, *((p + q) / 2), g, _facing((way[1], -way[0])))  # the front looks away from the station
    half = float(np.linalg.norm(q - p)) / 2
    H.block(wall, -half, half, 0.0, 0.3, -3.2, 1.0, "concrete", CONCRETE)
    for i, letter in enumerate("合興車站"):
        S.letters(wall, letter, -0.9 + 1.12 * i, 0.12, 1.02, 0.95, SIGN)
        S.letters(wall.side(-0.9 + 1.12 * i, 0.18, 180.0), letter, 0.0, 0.0, 1.02, 0.95, SIGN)
    heart = Polygon(np.asarray(_heart(1.0).exterior.coords) + (-2.2, 1.0 - _heart(1.0).bounds[1]))
    H.panel(wall, heart, 0.08, "painted_metal", tone("#c8352f", 0.9), depth=0.12, back=True, solid=False)


def _yard(mesh: Mesh, frame, ground, z: float) -> None:
    deck, path = _shape(frame, DECK).buffer(0), _shape(frame, PATH).buffer(0)
    houses = unary_union([Polygon(S.ring(frame, r)) for r in (HOUSE, WAITING)])
    H.slab(mesh, deck.difference(houses.buffer(-0.1)), z - 1.4, z, "wood", DECKING)
    for y0 in np.arange(-22, 24, 0.9):  # joints of the boards
        line = LineString([_spot(frame) + (-46, y0 - 6.0), _spot(frame) + (-6, y0 + 11.4)]).intersection(deck.difference(houses.buffer(0.1)))
        for part in getattr(line, "geoms", [line]):
            if part.length > 0.5:
                H.flat(mesh, part.buffer(0.02, cap_style="flat"), z + 0.004, "wood", tone("#4c4038"), solid=False)
    H.slab(mesh, path.difference(deck), z - 1.2, z - 0.06, "concrete", tone("#b3a88c"))
    gravel = _shape(frame, YARD).buffer(-0.6).difference(unary_union([deck, path, houses.buffer(0.1)])).intersection(_shape(frame, [(-41, -18), (-24, -21.6), (-24, 0), (-41, 0)]))
    S.paving(mesh, ground, gravel, "cobble", tone("#7c838a"), 0.05)
    o = _spot(frame)
    for x, y in ((-34.0, -11.6), (-31.4, -14.9), (-36.2, -16.2), (-30.4, -11.0)):
        mesh.lathe((*(o + (x, y)), z - 0.3), [(0.09, 0.0), (0.09, 0.75)], "painted_metal", tone("#2b2d2e"), segments=8)
        mesh.lathe((*(o + (x, y)), z + 0.45), [(0.085, 0.0), (0.085, 0.16), (0.12, 0.17), (0.12, 0.24), (0.0, 0.26)], "lamp", tone("#ffe7b8", 0.9), segments=8, solid=False)
    # A rack with a tiled roof full of wooden tags
    m = H.Placed(mesh, *(o + (-31.0, -1.4)), z, 20.0)
    H.blocks(m, [(x - 0.06, x + 0.06, -0.06, 0.06, -0.2, 2.1) for x in (-1.1, 1.1)] + [(-1.1, 1.1, -0.04, 0.04, k, k + 0.06) for k in (0.5, 1.2, 1.95)], "wood", tone("#dcd8cd"), bottom=True)
    S.gable(m, -1.25, 1.25, -0.35, 0.35, 2.1, 0.3, TILE, ("wood", WHITE), 0.25, 0.1, ridge=TILE, edge=RED)
    tags = [(x, x + 0.13, s * 0.06 - 0.01, s * 0.06 + 0.01, k + 0.02 * ((i * 7) % 3), k + 0.2 + 0.02 * ((i * 5) % 3)) for s in (-1, 1) for k in np.arange(0.58, 1.8, 0.24) for i, x in enumerate(np.arange(-1.0, 0.95, 0.16))]
    H.blocks(m, tags, "wood", tone("#c79a62"), bottom=True, solid=False)
    # Umbrellas on wires over the deck
    shades = [tone(c, 0.9) for c in ("#e9eef2", "#6fc0de", "#e9eef2", "#d9dd8a", "#e9eef2")]
    a, b = o + (-37.0, 2.5), o + (-14.0, 12.4)
    side = np.array([a[1] - b[1], b[0] - a[0]]) / np.linalg.norm(b - a)
    for row in (-1.9, 0.0, 1.9):
        p, q = a + side * row, b + side * row
        n = 11
        for k in range(1, n):
            c = p + (q - p) * k / n
            S.umbrella(mesh, *c, z + 3.0 + 0.25 * ((k + int(row)) % 2), 0.55, shades[(k * 3 + int(row * 2)) % 5], 0.75)
            mesh.beam((*c, z + 3.6), (*c, z + 4.1), 0.015, 0.015, "painted_metal", S.IRON, solid=False)
        mesh.beam((*p, z + 4.1), (*q, z + 4.1), 0.02, 0.02, "painted_metal", S.IRON, solid=False)
        for c in (p, q):
            H.blocks(H.Placed(mesh, *c, z, 0.0), [(-0.06, 0.06, -0.06, 0.06, -0.3, 4.2)], "wood", WOOD)
    for x, y, turn in ((-39.6, 3.6, 30.0), (-18.5, 2.4, 110.0), (-15.0, 6.5, 20.0), (-24.0, 11.2, 60.0)):  # picnic tables
        m = H.Placed(mesh, *(o + (x, y)), z, turn)
        H.blocks(m, [(-0.85, 0.85, -0.36, 0.36, 0.68, 0.74), (-0.85, 0.85, -0.85, -0.58, 0.4, 0.46), (-0.85, 0.85, 0.58, 0.85, 0.4, 0.46)] + [(x0 - 0.05, x0 + 0.05, -0.75, 0.75, 0.3, 0.4) for x0 in (-0.6, 0.6)] + [(x0 - 0.05, x0 + 0.05, y0 - 0.06, y0 + 0.06, 0.0, 0.7) for x0 in (-0.6, 0.6) for y0 in (-0.45, 0.45)], "wood", tone("#6f5a47"), bottom=True)
    for x, y in ((-28.0, -3.4), (-41.8, 4.4), (-11.0, 12.0)):  # lamps on tall timber posts
        m = H.Placed(mesh, *(o + (x, y)), z, 20.0)
        H.block(m, -0.12, 0.12, -0.12, 0.12, -0.3, 3.4, "wood", tone("#7d766a"))
        H.block(m, -0.2, 0.2, -0.2, 0.2, 3.4, 3.75, "lamp", tone("#ffe3b0", 0.8), solid=False)
        H.block(m, -0.36, 0.36, -0.36, 0.36, 3.75, 3.85, "painted_metal", tone("#4b4f50"), bottom=True, solid=False)


def build(frame, ground, features) -> Mesh:
    mesh = Mesh()
    z = _level(frame, ground) + 0.22
    middle = _spot(frame)
    tracks = [t for t in _tracks(features) if LineString(t).distance(H.spot(*middle)) < 60]
    _yard(mesh, frame, ground, z)
    _station(mesh, frame, z)
    _waiting(mesh, frame, z)
    _shelter(mesh, frame, z)
    _entrance(mesh, frame, ground, z - 0.06)
    _sidings(mesh, ground, tracks, middle, _shape(frame, DECK).buffer(0), z)
    _carriage(mesh, frame, ground, tracks)
    _hearts(mesh, ground, [(*(middle + (67.6, 43.9)), 330.0), (*(middle + (48.0, 34.8)), 250.0), (*(middle + (40.0, 32.0)), 250.0)])
    for shape in S.platforms(features, H.Plot(*middle.tolist(), 0.0, 1.0, 1.0), 80.0, 60.0)[:1]:
        g = np.asarray(shape.exterior.coords)[:, :2]
        S.platform(mesh, shape, float(np.median(ground(g[:, 0], g[:, 1]))) + 0.75, PLATFORM_FACING, "合興", "Hexing")
    return mesh


def trees(frame, features) -> list[dict]:
    m = H.Placed(Mesh(), *_spot(frame), 0.0, 180.0)  # x to the east, y to the north
    spots = [(-46.5, 3.0), (-48.0, 9.0), (-14.0, 0.0), (-9.0, -8.0), (-12.0, -16.0), (-20.5, 0.5), (-34.5, -20.0), (4.0, 22.5), (12.0, 32.0), (24.0, 26.5), (31.0, 41.0), (40.0, 45.0)]
    return H.plants(m, "broadleaf", spots, 7.0) + H.plants(m, "royal_palm", [(-6.0, -14.0), (-3.0, -11.0)], 11.0) + H.plants(m, "shrub", [(-38.5, -18.5), (-33.0, -18.8), (-22.0, -22.8), (-17.5, -21.6)], 1.2)
