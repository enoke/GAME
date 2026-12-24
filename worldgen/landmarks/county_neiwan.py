"""Neiwan, where the branch line ends: the station above its flight of steps, the old street, the timber cinema of 1950 and the bridge on cables.

The map gives the outlines of the station, the cinema and the temple, the platforms and the line of the bridge; the
national survey gives outlines and heights of the shops. Everything else was read from photos.
"""

from __future__ import annotations

from functools import lru_cache

import numpy as np
from shapely.geometry import Polygon
from shapely.ops import unary_union

from ..mesh import Mesh
from . import _county_south as S
from . import _county_south_houses as houses
from . import _hsinchu_parts as H
from ._hsinchu_parts import tone

NAME = "內灣老街與內灣車站"
POSITION = (24.70464, 121.18178)
REACH = 390.0
VIEW = ((24.70522, 121.18236), (24.70533, 121.18254))
FLOODLIGHT = 0.15
SOURCES = [
    H.OSM,
    S.SURVEY,
    {"source": "維基百科：內灣車站（1951 年 9 月 11 日啟用、車站位於高處以階梯相連）", "license": "facts only", "credit": "Wikipedia contributors", "url": "https://zh.wikipedia.org/wiki/內灣車站"},
    {"source": "內灣戲院（1950 年、木造）", "license": "facts only", "credit": "天下雜誌微笑台灣", "url": "https://smiletaiwan.cw.com.tw/"},
    {"source": "內灣老街、車站與吊橋的遊記照片（比例與顏色，只供觀看）", "license": "facts only", "credit": "eeooa0314、13 幸福食光", "url": "https://eeooa0314.pixnet.net/"},
]
STATION = ("內灣車站", (24.70532, 121.18254), [(24.705244, 121.182520), (24.705370, 121.182458), (24.705413, 121.182563), (24.705288, 121.182625)])
CINEMA = ("內灣戲院", (24.70556, 121.18134), [(24.705620, 121.181244), (24.705669, 121.181360), (24.705458, 121.181466), (24.705410, 121.181350)])
TEMPLE = ("廣濟宮", (24.70663, 121.18183))
BRIDGE = ("內灣吊橋", [(24.70312, 121.18359), (24.70181, 121.18311)])
GATE = ((24.70478, 121.18284), 247.0)  # west end of the passage below the tracks, towards the school
RISE = 2.3  # the station stands 14 steps above the street
MINT, TRIM, GUTTER = tone("#a9c9b4"), tone("#d9d8d0"), tone("#5f7d3c")
RUBBLE, STEP_GREY = tone("#7b6c57"), tone("#8d8a82")
BLACK_WOOD, TURQUOISE, CINEMA_TILE = tone("#2c2a2a"), tone("#5fb0a0"), tone("#5f544b")
SIGN_BLUE, WHITE, INK = tone("#22418f", 0.85), tone("#f2f1ec", 0.95), tone("#26231f")
POEM = ("彩雲瀰漫櫻花間", "火車遨遊賽神仙", "大嬸婆婆來做伴", "世外桃源在內灣")  # read from photos of the tower
WORDS = ["野薑花粽", "客家菜包", "擂茶", "牛汶水", "紫玉菜包", "客家麻糬", "粄條", "童玩", "竹筒飯", "豆花", "醃漬梅子", "滷味", "客家湯圓", "山產", "仙草雞", "古早味童玩", "手工香腸", "桂花釀", "冰沙", "福菜包"]
SIGNS = ["野薑花粽", "", "擂茶", "菜包", "", "粄條", "童玩", "", "豆花", "麻糬", ""]
claim = H.Claim()


def _outline(frame, features, entry) -> np.ndarray:
    name, at, fallback = entry
    found = S.find(features, name, np.array(frame.to_local(*at)), 60)
    return np.asarray(found["points"], float)[:, :2] if found else S.ring(frame, fallback)


def _places(frame, features) -> dict[str, H.Plot]:
    found = {"station": H.plot(_outline(frame, features, STATION), 245.0), "cinema": H.plot(_outline(frame, features, CINEMA), 335.0)}
    x, y = frame.to_local(*GATE[0])
    return found | {"gate": H.Plot(float(x), float(y), GATE[1], 9.0, 3.4)}


def _rows(frame) -> list[tuple[float, np.ndarray]]:
    base, rows = houses.NEIWAN
    return [(height, S.ring(frame, np.asarray(base) + np.asarray(points) * 1e-6)) for height, points in rows]


def _street_level(ground, plot: H.Plot) -> float:
    line = S.area(plot, -4, 3, -11.0, -10.0)
    return float(np.median(ground(line[:, 0], line[:, 1])))


def _ends(frame, features) -> tuple[np.ndarray, np.ndarray]:
    """The two ends of the bridge, the one on the side of the town first."""
    a, b = S.ring(frame, BRIDGE[1])
    for f in features:
        if f["kind"] == "highway" and f["shape"] == "line" and f["tags"].get("name") == BRIDGE[0]:
            p = np.asarray(f["points"], float)[:, :2]
            if min(np.hypot(*(p[0] - a)), np.hypot(*(p[-1] - a))) < 40:
                return (p[0], p[-1]) if np.hypot(*(p[0] - a)) < np.hypot(*(p[-1] - a)) else (p[-1], p[0])
    return a, b


def _landings(frame, ground, features) -> list[tuple[np.ndarray, float]]:
    """A level place at both ends of the bridge, on the height of the ground a few steps further."""
    a, b = _ends(frame, features)
    u = (b - a) / np.hypot(*(b - a))
    n = np.array([-u[1], u[0]])
    return [(np.array([p - n * 2 - v * 0.5, p + n * 2 - v * 0.5, p + n * 2 + v * 4, p - n * 2 + v * 4]), float(ground(*(p + v * 4.5)))) for p, v in ((a, -u), (b, u))]


def site(frame, ground, features) -> list[dict]:
    places = _places(frame, features)
    station = places["station"]
    temple = S.find(features, TEMPLE[0], np.array(frame.to_local(*TEMPLE[1])), 60)
    claim.set(*(Polygon(p.ring(0.5)) for p in places.values()), *(Polygon(p).buffer(0.2) for _, p in _rows(frame)), *([Polygon(temple["points"]).buffer(0.5)] if temple else []))
    street = _street_level(ground, station)
    top = street + RISE
    found = [{"ring": S.area(station, -10, 14, -14.0, -9.5).tolist(), "height": street, "fade": 3.0}]
    platforms = S.platforms(features, station)
    if platforms:
        yard = unary_union([p.buffer(2.6, join_style="mitre") for p in platforms]).convex_hull.difference(Polygon(S.area(station, -90, 90, -40, 10.9)))
        found += [{"ring": np.array(p.exterior.coords)[:, :2].tolist(), "height": top - 0.95, "fade": 6.0} for p in H.parts(yard) if p.area > 400]
    found += [{"ring": S.area(station, -10.5, 18.5, -11.0, -1.2).tolist(), "height": street, "fade": 0.0}, {"ring": S.area(station, 14.5, 19.0, -4.6, 2.0).tolist(), "height": street, "fade": 2.0},
              {"ring": S.area(station, -8.5, 12.5, 0.9, 10.6).tolist(), "height": top - 0.12, "fade": 0.0}]
    found += [H.level(ground, places["cinema"].ring(0.5), 4.0)]
    if temple:
        found += [H.level(ground, H.plot(temple["points"], 147.0).ring(1.0), 6.0)]
    return found + [{"ring": ring.tolist(), "height": z, "fade": 3.0} for ring, z in _landings(frame, ground, features)]


def replaces(feature: dict) -> bool:
    return claim.holds(feature) or (feature["kind"] == "highway" and feature["tags"].get("name") == BRIDGE[0])


# --- the station ------------------------------------------------------------------------------------------------

def _station(m) -> None:
    """Seen from the street: a white tower on the left, a long low hall with a flat canopy, a curved lattice of steel on the right."""
    H.block(m, -8.6, 13.0, -3.4, 11.6, -3.2, 0.0, "concrete", tone("#a3a096"))
    # Steps, walls of rubble and concrete, hand rails of steel
    low = -RISE
    foot = H.stairs(m, -3.9, 0.7, -3.4, low, 0.0, "concrete", STEP_GREY, run=0.31, rise=0.165)
    H.block(m, 0.7, 1.15, foot, -3.4, low - 0.6, 0.12, "concrete", STEP_GREY)
    H.block(m, 1.15, 13.2, -3.75, -3.4, low - 0.8, 0.25, "cobble", RUBBLE)
    H.block(m, 1.15, 13.2, -3.85, -3.35, 0.25, 0.36, "concrete", STEP_GREY, bottom=True)
    H.block(m, -9.0, -3.9, -3.75, -3.4, low - 0.8, 0.25, "concrete", tone("#a8a59c"))
    steel = tone("#b9bcbb")
    for x in (-3.6, -1.6, 0.4):
        for h in (0.55, 0.95):
            S.rail(m, [(x, foot, low + h), (x, -3.4, h), (x, -2.4, h)], 0.028, steel, 6)
        n = 5
        for k in range(n + 1):
            y = foot + (-3.4 - foot) * k / n
            S.rail(m, [(x, y, low + RISE * k / n - 0.1), (x, y, low + RISE * k / n + 0.95)], 0.024, steel, 5)
    H.railing(m, [(-3.9, -3.5, 0.25), (-9.0, -3.5, 0.25), (-9.0, 3.0, 0.25)], 1.05, steel, 1.6, 4)
    H.railing(m, [(13.0, -0.4, 0.0), (13.0, 11.0, 0.0)], 1.05, steel, 1.6, 4)
    at = m.side(13.0, -3.4, 270.0)  # the second flight, on the south side
    H.stairs(at, 0.0, 2.9, 0.0, low, 0.0, "concrete", STEP_GREY, run=0.31, rise=0.165)
    H.block(at, 2.9, 3.2, -4.4, 0.0, low - 0.6, 0.1, "concrete", STEP_GREY)
    # Tower with a relief and a poem by 劉興欽, and blue plates towards the tracks
    x0, x1 = -7.7, -4.6
    H.block(m, x0, x1, 0.6, 4.8, 0.0, 6.0, "stone_blocks", MINT)
    H.block(m, x0 - 0.15, x1 + 0.15, 0.45, 4.95, 6.0, 6.22, "concrete", tone("#97948a"), bottom=True)
    H.block(m, x0 + 0.08, x1 - 0.08, 0.54, 0.6, 1.0, 5.85, "plaster", TRIM, bottom=True)
    middle = (x0 + x1) / 2
    H.block(m, x0 + 0.08, x1 - 0.08, 0.525, 0.54, 1.0, 1.9, "plaster", tone("#9cc3bd"), bottom=True, solid=False)  # a painted valley below the clouds
    for (v, f), shade in zip(_relief(), (tone("#4f4843"), tone("#ddd2c4"))):
        m.add(v + (middle, 0.54, 0.0), f, "plaster", shade, solid=False, smooth=True)
    turn = np.linspace(0, 2 * np.pi, 25)
    for size, y, shade in ((1.0, 0.28, "#6b4d2c"), (0.93, 0.27, "#b98a48"), (0.55, 0.26, "#8a6434"), (0.47, 0.25, "#c39a58"), (0.16, 0.24, "#7c5a30")):  # the round front of the train
        H.panel(m, Polygon(np.c_[middle + 0.27 + 0.36 * size * np.cos(turn), 2.42 + 0.48 * size * np.sin(turn)]), y, "painted_metal", tone(shade), depth=0.54 - y if size == 1.0 else 0.012, solid=False)
    for x in (-0.14, 0.02):  # eyes shut with laughter, and the mouth
        S.rail(m, [(middle + x - 0.05, 0.255, 3.80), (middle + x, 0.245, 3.835), (middle + x + 0.05, 0.255, 3.80)], 0.012, tone("#2a2624"), 4)
    S.rail(m, [(middle - 0.17, 0.262, 3.69), (middle - 0.06, 0.24, 3.62), (middle + 0.05, 0.255, 3.70)], 0.018, tone("#2a2624"), 4)
    for k, line in enumerate(POEM):
        for i, letter in enumerate(line):
            S.letters(m, letter, x1 - 0.86 - 0.40 * k, 0.53, 5.50 - 0.19 * i, 0.165, INK, "kai")
    S.letters(m, "劉興欽", x0 + 0.36, 0.53, 4.75, 0.14, INK, "kai", vertical=True)
    H.block(m, -4.52, -4.02, -1.02, -0.96, 0.3, 3.45, "painted_metal", SIGN_BLUE, bottom=True, solid=False)
    S.letters(m, "內灣車站", -4.27, -1.03, 2.92, 0.40, WHITE, vertical=True)
    back = H.Placed(m, 0, 4.95, 0, 0.0)
    for i, letter in enumerate("內灣車站"):
        x = 6.15 - 1.05 + 0.7 * i
        H.block(back, x - 0.3, x + 0.3, -0.10, -0.02, 5.25, 5.85, "painted_metal", SIGN_BLUE, bottom=True, solid=False)
        S.letters(back, letter, x, -0.11, 5.35, 0.42, WHITE)
    # Hall: a passage from the steps to the platform in the middle, rooms on both sides
    a, b, front, rear, top = -4.6, 7.7, 2.2, 9.2, 3.75
    left, right = -1.9, 2.3
    H.blocks(m, [(a, left, front, rear, 0.0, top), (right, b, front, rear, 0.0, top)], "stone_blocks", MINT)
    H.block(m, a - 0.1, b + 0.2, front - 0.2, rear + 0.2, top, top + 0.2, "concrete", tone("#a7a49a"), bottom=True)
    H.block(m, a + 0.1, b, front + 0.8, front + 1.7, top + 0.2, top + 0.75, "roof_metal", GUTTER)
    H.block(m, left, right, front, rear, 0.0, 0.03, "cobble", tone("#8f8d86"))
    H.blocks(m, [(left, right, front, front + 0.3, 2.9, top), (left, right, rear - 0.3, rear, 2.9, top)], "stone_blocks", MINT, bottom=True)
    for face, spans in ((H.Placed(m, 0, front, 0, 180.0), ((-4.3, -2.1), (2.6, 4.9), (5.2, 7.4))), (H.Placed(m, 0, rear, 0, 0.0), ((-7.4, -5.2), (-4.9, -2.6), (2.2, 4.3)))):
        for p, q in spans:  # tall windows with cream frames, dark behind
            H.block(face, p, q, -0.02, 0.0, 0.8, 2.85, "glass", S.GLASS, solid=False)
            n = 4
            H.blocks(face, [(p + (q - p) * k / n - 0.04, p + (q - p) * k / n + 0.04, -0.07, -0.01, 0.8, 2.85) for k in range(n + 1)] + [(p, q, -0.07, -0.01, z - 0.04, z + 0.04) for z in (0.8, 1.5, 2.2, 2.85)], "wood", tone("#cfc8a8"), bottom=True, solid=False)
    H.block(m, a - 0.1, b + 0.6, -0.9, front, 3.05, 3.38, "concrete", tone("#5f5c57"), bottom=True)
    H.blocks(m, [(x - 0.11, x + 0.11, -0.6, -0.38, 0.0, 3.05) for x in (-1.9, 2.3, 7.4)], "concrete", tone("#8c8981"))
    H.block(m, -8.6, b + 0.6, rear, 11.6, 3.15, 3.42, "concrete", tone("#bdb9ac"), bottom=True)
    H.blocks(m, [(x - 0.17, x + 0.17, rear + 0.05, rear + 0.35, 0.0, 3.15) for x in (-7.7, -4.6, left, right, b)], "concrete", tone("#a29e93"))
    for x in (-3.4, 0.2, 5.0):
        H.block(m, x - 0.6, x + 0.6, 0.4, 0.55, 2.97, 3.05, "lamp", tone("#fff2dc", 0.9), bottom=True, solid=False)
    for x in (left + 0.35, right - 0.35):  # low gates of the ticket barrier
        H.railing(m, [(x, rear - 1.2, 0.03), (x, rear - 0.2, 0.03)], 1.0, tone("#4c6b5e"), 0.5, 3)
    plate = H.Placed(m, 0, rear - 0.0, 0, 0.0)
    H.block(plate, -left + 0.1, -left + 0.7, -0.09, -0.02, 1.2, 2.3, "painted_metal", WHITE, bottom=True, solid=False)
    S.letters(plate, "內灣", -left + 0.4, -0.1, 1.85, 0.32, SIGN_BLUE, vertical=True)
    _lattice(m)


def _grown(parts, soft: float):
    """Several bodies as one."""
    def field(p):
        d = parts[0](p)
        for part in parts[1:]:
            d = S.blend(d, part(p), soft)
        return d

    return field


@lru_cache(1)
def _relief() -> tuple[tuple[np.ndarray, np.ndarray], tuple[np.ndarray, np.ndarray]]:
    """The dark figures and the pale clouds of the relief by 劉興欽: a laughing boy rides a train full of little people. x from the middle of the wall, y out of it, z from the foot."""
    egg = lambda x, z, a, b, turn=0.0, deep=0.13, y=0.0: S.ellipsoid((x, y, z), (a, deep, b), turn)
    boy = [egg(-0.12, 3.78, 0.29, 0.30, 0, 0.27, -0.04), egg(-0.42, 3.15, 0.36, 0.46, 24, 0.24), S.limb((-0.45, -0.06, 3.42), (-0.62, -0.10, 3.80), 0.13, 0.11), S.limb((-0.62, -0.10, 3.80), (-0.98, -0.06, 3.92), 0.11, 0.07),
           egg(-0.92, 4.06, 0.05, 0.11, 0, 0.05), S.limb((-0.12, -0.05, 3.44), (0.28, -0.12, 3.42), 0.11, 0.09), S.limb((0.28, -0.12, 3.42), (0.55, -0.08, 3.62), 0.08, 0.06), S.limb((-0.46, -0.05, 2.90), (-0.12, -0.18, 2.72), 0.19, 0.14),
           S.limb((-0.12, -0.18, 2.72), (-0.30, -0.14, 2.46), 0.13, 0.10), S.limb((-0.06, -0.02, 4.06), (0.10, -0.06, 4.20), 0.035, 0.03)]
    train = [egg(-0.66, 2.36, 0.90, 0.30, -10, 0.15), egg(0.20, 2.12, 0.62, 0.17, 0, 0.12), egg(0.27, 3.03, 0.12, 0.12), egg(0.86, 2.52, 0.16, 0.24), egg(0.94, 2.20, 0.12, 0.20)]
    for x, z, size in ((-1.28, 3.62, 1.2), (-1.30, 2.86, 0.9), (-1.02, 2.98, 1.0), (-0.74, 2.80, 0.9), (-1.16, 2.52, 0.9), (-0.84, 2.50, 0.8), (-0.44, 2.44, 0.8), (0.78, 2.66, 0.8), (0.98, 2.50, 0.8)):
        train += [egg(x, z, 0.085 * size, 0.095 * size, 0, 0.09 * size, -0.12), egg(x + 0.02, z - 0.19 * size, 0.13 * size, 0.13 * size, 0, 0.10, -0.07), S.limb((x, -0.1, z - 0.12 * size), (x + 0.2 * size, -0.14, z - 0.04), 0.035, 0.03)]
    dragon = [S.limb((a, -0.04, b), (c, -0.06, d), 0.085, 0.07) for a, b, c, d in ((-1.30, 1.92, -0.85, 1.70), (-0.85, 1.70, -0.40, 1.78), (-0.40, 1.78, 0.05, 1.58), (0.05, 1.58, 0.50, 1.66), (-0.95, 1.52, -0.45, 1.44), (-0.45, 1.44, 0.10, 1.30), (0.10, 1.30, 0.62, 1.42), (0.50, 1.66, 0.95, 1.86))]
    clouds = [egg(x, z, a, b, 0, 0.12) for x, z, a, b in ((-1.22, 2.02, 0.24, 0.13), (-0.80, 1.99, 0.27, 0.15), (-0.34, 1.96, 0.25, 0.14), (0.10, 1.93, 0.26, 0.14), (0.55, 1.95, 0.27, 0.16), (0.95, 1.99, 0.22, 0.15), (0.16, 3.22, 0.20, 0.20), (0.34, 3.10, 0.14, 0.15), (-0.98, 3.44, 0.24, 0.17), (-1.16, 3.24, 0.20, 0.15), (1.02, 2.12, 0.13, 0.17))]
    return S.skin(_grown(boy + train + dragon, 0.05), (-1.45, -0.42, 1.1), (1.45, 0.06, 4.3), 0.052), S.skin(_grown(clouds, 0.05), (-1.5, -0.24, 1.7), (1.3, 0.06, 3.7), 0.06)


def _lattice(m) -> None:
    """The curved canopy of green pipes with red ornaments that rises from the roof to the right."""
    green, red, dark = tone("#7fa08d"), tone("#a8443c", 0.8), tone("#4a4d4b")
    u = np.linspace(0, 1, 25)
    x = 0.5 + 14.0 * u
    low = np.c_[x, 5.4 - 1.6 * np.sin(np.pi * u * 0.6), 4.35 + 2.6 * u**1.8]
    high = np.c_[x + 0.6 * u, 8.4 - 1.0 * u, 4.75 + 4.6 * u**1.35 - 1.1 * np.clip(u - 0.88, 0, 1) / 0.12]
    middle = lambda t: low + (high - low) * t + np.c_[np.zeros(25), np.zeros(25), 0.55 * np.sin(np.pi * t) * np.sin(np.pi * np.clip(u * 1.1, 0, 1))]
    for t, r in ((0, 0.075), (0.25, 0.035), (0.5, 0.035), (0.75, 0.035), (1, 0.075)):
        S.rail(m, middle(t), r, green, 6)
    for k in range(0, 25, 2):
        S.rail(m, [middle(t)[k] for t in (0, 0.25, 0.5, 0.75, 1)], 0.04, green, 5)
    for k in range(1, 23, 3):  # scrolls of flat red steel
        for t in (0.3, 0.68):
            c = middle(t)[k + 1]
            e, f = (middle(t)[k + 2] - middle(t)[k]) / 2, (middle(min(1, t + 0.2))[k + 1] - middle(max(0, t - 0.2))[k + 1]) / 2
            a = np.linspace(0, 3.6 * np.pi, 22)
            r = 0.95 * (1 - a / a[-1] * 0.85)
            S.rail(m, c + np.outer(r * np.cos(a), e * 1.35) + np.outer(r * np.sin(a), f * 0.95) + (0, 0, 0.05), 0.03, red, 4)
    for k in (15, 21):  # leaning posts
        for foot in ((-1.0, 0.8), (1.2, 0.8)):
            p, q = middle(0.0)[k], middle(1.0)[k]
            S.rail(m, [(low[k, 0] + foot[0], 7.2, 0.0), (p + q) / 2 - (0, 0, 0.6)], 0.11, dark, 8, solid=True)
        S.rail(m, [middle(0)[k], (middle(0)[k] + middle(1)[k]) / 2 - (0, 0, 0.6), middle(1)[k]], 0.09, dark, 7)


# --- cinema, school gate, temple -------------------------------------------------------------------------------

def _cinema(m, w: float, d: float) -> None:
    """The cinema of 1950: black boards above, a tiled pent roof over a turquoise shop front."""
    a, b = -w / 2, w / 2
    eave, sill = 7.0, 3.85
    H.block(m, a, b, 1.6, d, -1.2, sill, "plaster", tone("#7fa79c"))
    H.block(m, a, b, 0.0, 1.6, -1.2, 0.02, "concrete", tone("#8b877d"))
    H.block(m, a, b, 1.55, 1.62, 0.0, 3.0, "wood", (0.05, 0.036, 0.028), solid=False)
    # Front at street level: a wide opening, a ticket window, posters
    H.blocks(m, [(a, a + 0.4, 0.0, 1.6, 0, 3.0), (b - 0.4, b, 0.0, 1.6, 0, 3.0)], "plaster", TURQUOISE)
    H.block(m, a + 0.4, -1.6, 0.15, 0.4, 0.0, 3.0, "plaster", TURQUOISE)
    H.blocks(m, [(-1.6, -0.9, 0.0, 0.5, 0.0, 2.9), (1.5, 2.1, 0.0, 0.5, 0.0, 2.9)], "brick", tone("#a5533f"))
    H.block(m, 2.1, b - 0.4, 0.15, 0.4, 0.0, 1.0, "plaster", TURQUOISE)
    H.block(m, 2.1, b - 0.4, 0.2, 0.3, 1.0, 1.06, "wood", S.TIMBER, bottom=True)
    H.block(m, a, b, 0.0, 0.3, 2.9, 3.25, "wood", tone("#3f7f73"), bottom=True)
    S.awning(m, 2.0, b - 0.2, 2.95, 1.3, tone("#2f7a58", 0.8), posts=False)
    for x, wide, shade in ((-4.9, 1.2, tone("#c8bfa8")), (-3.4, 1.2, tone("#b83a2e", 0.8)), (-2.2, 0.7, tone("#d9c04a", 0.8))):
        H.block(m, x - wide / 2, x + wide / 2, 0.10, 0.15, 0.95, 2.55, "painted_metal", shade, bottom=True, solid=False)
    pick = S.Pick(41)
    S.stall(m, -0.7, 1.3, 0.9, 1.5, pick)
    for x in (-0.6, 0.5, 1.2):
        m.lathe((x, 0.8, 2.6), [(0.0, 0.0), (0.09, 0.04), (0.10, 0.12), (0.03, 0.2)], "lamp", tone("#ffd79a", 0.9), segments=6, solid=False)
    # Pent roof with the words of the restaurant that uses the house
    v = [(a - 0.5, -1.7, 3.05), (b + 0.5, -1.7, 3.05), (b + 0.3, 0.0, 4.1), (a - 0.3, 0.0, 4.1)]
    m.add(v, [[0, 1, 2], [0, 2, 3]], "roof_tiles", CINEMA_TILE, uv=[[0, 0], [w + 1, 0], [w + 0.8, 2], [0.2, 2]])
    m.add([(x, y, z - 0.12) for x, y, z in v], [[0, 2, 1], [0, 3, 2]], "wood", tone("#4a3a30"))
    H.block(m, a - 0.5, b + 0.5, -1.72, -1.62, 2.78, 3.05, "wood", tone("#3b332e"), bottom=True)
    S.letters(m, "廳藝家客文人", 0.0, -1.74, 2.82, 0.22, WHITE, width=4.6)
    H.blocks(m, [(x - 0.06, x + 0.06, -1.6, -1.48, -0.5, 2.8) for x in (a + 0.1, -1.4, 1.8, b - 0.1)], "wood", tone("#3b332e"))
    # Upper storey of black boards, letters from right to left, hand painted bills
    H.wall(m, (a, 3.7, b, eave), [], "wood", BLACK_WOOD, y=0.0)
    rows = np.arange(3.95, eave, 0.24)
    H.blocks(m, [(a, b, -0.03, 0.0, z - 0.03, z) for z in rows], "wood", tone("#191818"), bottom=True, solid=False)
    H.block(m, a, b, 0.0, d, sill, eave, "wood", BLACK_WOOD)
    for x, letter in zip((-2.95, -0.55, 1.85, 4.25), "院戲灣內"):
        S.letters(m, letter, x, -0.05, 5.95, 0.80, WHITE)
    for x0, x1, base, words, ink in ((-3.9, 0.5, tone("#d9a441", 0.85), "黃昏故鄉", tone("#a8231e", 0.9)), (0.55, 5.1, tone("#b8322a", 0.85), "精武門", tone("#f0d060", 0.9))):
        H.block(m, x0, x1, -0.16, -0.10, 4.25, 5.85, "painted_metal", base, bottom=True, solid=False)
        S.letters(m, words, (x0 + x1) / 2, -0.17, 4.4 if len(words) > 3 else 5.0, 0.52, ink, "kai", width=2.7)
        for x in np.linspace(x0 + 0.7, x1 - 0.7, 4):  # heads and shoulders of the players
            z = 5.0 if len(words) > 3 else 4.35
            H.panel(m, H.disc(x, z + 0.36, 0.2, 10), -0.172, "painted_metal", tone("#d8a582"), solid=False)
            H.panel(m, Polygon([(x - 0.32, z - 0.05), (x + 0.32, z - 0.05), (x + 0.16, z + 0.2), (x - 0.16, z + 0.2)]), -0.171, "painted_metal", pick.of(S.CLOTHS), solid=False)
    H.block(m, a - 0.95, a - 0.15, -1.0, -0.9, 3.4, 6.4, "painted_metal", tone("#7a4a8a", 0.7), bottom=True, solid=False)
    S.letters(m, "人文客家菜館", a - 0.55, -1.01, 5.85, 0.36, WHITE, "kai", vertical=True)
    H.plain_roof(m, a - 0.75, b + 0.75, -0.75, d + 0.4, eave + 0.14, 2.1, 5.0, colour=CINEMA_TILE, edge=tone("#3b332e"), soffit=("wood", tone("#4a3a30")))
    H.block(m, -0.9, 0.9, 5.2, 7.2, eave + 1.7, eave + 2.45, "wood", BLACK_WOOD)
    S.gable(m, -0.9, 0.9, 5.2, 7.2, eave + 2.45, 0.45, CINEMA_TILE, ("wood", BLACK_WOOD), 0.3, 0.2, along_x=False)


def _castle(m) -> None:
    """The gate of the primary school, built like a small castle with an engine's face as its clock."""
    grey, dark = tone("#8f959b"), tone("#5d6268")
    H.block(m, -4.6, 4.6, 0.2, 3.0, -1.5, 3.2, "stone_blocks", grey)
    for s in (-1, 1):
        x = s * 3.0
        for (w, z0, z1) in ((1.75, -1.5, 6.6), (1.9, 6.6, 6.85)):
            v = [(x - w, -0.2, z0), (x + w, -0.2, z0), (x + w, 2.9, z0), (x - w, 2.9, z0)]
            t = 0.9 if z0 < 0 else 1.0
            v += [(x + (a - x) * t, 1.35 + (b - 1.35) * t, z1) for a, b, _ in v]
            m.add(v, H._BOX, "stone_blocks", grey)
        for k in np.linspace(-1.45, 1.45, 4):  # battlements
            H.blocks(m, [(x + k - 0.26, x + k + 0.26, -0.25, 0.15, 6.85, 7.35), (x + k - 0.26, x + k + 0.26, 2.5, 2.9, 6.85, 7.35)], "stone_blocks", grey)
        a, b = sorted((s * 1.55, s * 5.0))
        H.block(m, a, b, -0.75, -0.2, -1.5, 2.5, "stone_blocks", tone("#a3a8ac"))
        for k in np.linspace(a + 0.25, b - 0.25, 5):
            H.block(m, k - 0.22, k + 0.22, -0.8, -0.2, 2.5, 2.95, "stone_blocks", tone("#a3a8ac"))
    m.lathe((-3.0, 1.3, 7.0), [(1.05, 0.0), (0.95, 0.15), (0.0, 1.9)], "roof_tiles", tone("#7a3f35"), segments=16)
    # The passage: an arch that leads into the dark. It is only this deep, because the ground of the scene cannot hold a tunnel
    H.panel(m, H.arch(0.0, 0.0, 2.7, 3.1), -0.76, "stone", (0.012, 0.012, 0.014))
    ring = H.arch(0.0, 0.0, 3.3, 3.45).difference(H.arch(0.0, -0.5, 2.7, 3.6))
    H.panel(m, ring, -0.9, "stone", dark, depth=0.3)
    H.panel(m, Polygon([(-1.75, 3.1), (1.75, 3.1), (1.75, 3.3), (1.2, 3.85), (0, 4.1), (-1.2, 3.85), (-1.75, 3.3)]), -0.55, "stone", grey, depth=0.8)
    words = "新竹縣內灣國民小學"
    for i, letter in enumerate(words):
        t = np.radians(-42 + 84 * i / (len(words) - 1))
        S.letters(m, letter, 1.95 * np.sin(t), -0.57, 1.55 + 2.05 * np.cos(t), 0.27, tone("#c9a94f", 0.9), "kai")
    H.block(m, -1.15, 1.15, 0.0, 0.9, 4.0, 5.9, "stone_blocks", dark)
    H.panel(m, H.disc(0.0, 5.0, 0.72, 24), -0.10, "painted_metal", tone("#7da5b5"), depth=0.12, solid=False)
    H.panel(m, H.disc(0.0, 5.0, 0.55, 24), -0.13, "painted_metal", WHITE, depth=0.04, solid=False)
    H.blocks(m, [(-0.02, 0.02, -0.16, -0.14, 5.0, 5.42), (0.0, 0.28, -0.16, -0.14, 4.98, 5.02)], "painted_metal", H.DARK, bottom=True, solid=False)
    m.lathe((0.0, 0.45, 5.9), [(0.4, 0.0), (0.4, 0.5), (0.55, 0.6), (0.5, 0.8), (0.0, 0.85)], "stone", dark, segments=14)


def _temple(mesh, ground, outline: np.ndarray) -> None:
    """廣濟宮: a hall under orange tiles, a rear hall, and the gate towards the lane."""
    plot = H.plot(outline, 147.0)
    z, _ = H.levels(ground, plot.ring(1.0))
    m = plot.placed(mesh, z + 0.05)
    w, d = plot.width, plot.depth
    orange = tone("#c0683a")
    H.block(m, -w / 2, w / 2, 0.0, d, -2.0, 0.0, "stone", tone("#9a958a"))
    H.stairs(m, -5.0, 5.0, 0.0, -0.3, 0.0, "stone", H.GRANITE)
    H.hall(H.Placed(m, 0.0, 6.0, 0.3, 180.0), H.Hall(min(16.0, w - 6), 10.5, eave=4.4, rise=2.6, bays=5, name="廣濟宮", stepped=0.45, back="open", roof=orange, figures=1.1, lanterns=8, brick=tone("#b5806a")))
    H.hall(H.Placed(m, 0.0, 22.0, 0.45, 180.0), H.Hall(min(16.0, w - 6), 11.0, eave=4.6, rise=3.0, bays=5, front="open", altar=True, roof=orange, figures=0.9, lanterns=4, brick=tone("#b5806a")))
    for s in (-1, 1):
        a, b = sorted((s * min(8.0, w / 2 - 3), s * w / 2))
        H.block(m, a, b, 8.0, d - 1.0, -0.2, 3.6, "brick", tone("#b5806a"))
        S.gable(m, a, b, 8.0, d - 1.0, 3.6, 1.0, orange, ("brick", tone("#b5806a")), along_x=False)
    for x, tall in ((-3.6, 3.6), (-1.7, 4.4), (1.7, 4.4), (3.6, 3.6)):
        H.block(m, x - 0.28, x + 0.28, 0.6, 1.3, 0.0, tall, "stone", H.TEMPLE_STONE)
    H.painted_beam(m, -1.8, 1.8, 0.95, 3.6, 0.7, 0.3)
    for s in (-1, 1):
        H.painted_beam(m, *sorted((s * 1.8, s * 3.8)), 0.95, 2.9, 0.6, 0.3)
        H.hip_gable_roof(m, *sorted((s * 1.9, s * 4.5)), -0.1, 2.0, 3.7, 0.8, 0.5, orange, lift=0.4, reach=1.2, crown=0.3, tail=0.4, ridge_height=0.3)
    H.plaque(m, "廣濟宮", 0.0, 0.72, 3.62, 1.9, 0.62, 0.44)
    H.figures(m, H.hip_gable_roof(m, -2.6, 2.6, -0.35, 2.25, 4.5, 1.1, 0.7, orange, lift=0.5, reach=1.8, crown=0.55, tail=0.6, ridge_height=0.4), 0.8)


# --- the bridge -------------------------------------------------------------------------------------------------

def _bridge(mesh: Mesh, frame, ground, features) -> None:
    """White portals on tall piers of dark concrete, a brown deck that climbs to the far bank."""
    a, b = _ends(frame, features)
    level = tuple(z + 0.05 for _, z in _landings(frame, ground, features))
    S.cable_bridge(mesh, ground, a, b, half=1.02, towers=(0.31, 0.72), tower=7.6, legs=0.95, tower_colour=tone("#d4d3cc"), deck=("wood", tone("#7d6a54")), rails=tone("#6f5b48"), cable=tone("#4c4a47"), posts=1.9, net=True, guard=False, level=level,
                   pier=(tone("#77746b"), 1.7), rise=0.4)


def build(frame, ground, features) -> Mesh:
    mesh = Mesh()
    places = _places(frame, features)
    station, cinema, gate = places["station"], places["cinema"], places["gate"]
    top = _street_level(ground, station) + RISE
    _station(station.placed(mesh, top))
    for shape in S.platforms(features, station):
        S.platform(mesh, shape, top - 0.02, 155.0, "內灣", "Neiwan")
    _cinema(cinema.placed(mesh, S.floor(ground, cinema)[0] + 0.03), cinema.width, cinema.depth)
    _castle(gate.placed(mesh, S.floor(ground, gate)[0]))
    temple = S.find(features, TEMPLE[0], np.array(frame.to_local(*TEMPLE[1])), 60)
    if temple:
        _temple(mesh, ground, np.asarray(temple["points"], float)[:, :2])
    for i, (height, points) in enumerate(_rows(frame)):
        S.street_house(mesh, ground, points, height, 300 + i, WORDS[(i * 7) % len(WORDS)], SIGNS[(i * 5) % len(SIGNS)])
    _bridge(mesh, frame, ground, features)
    x, y = frame.to_local(*POSITION)
    built = unary_union([Polygon(p).buffer(0.05) for _, p in _rows(frame)] + [Polygon(p.ring()) for p in (cinema, gate)] + [Polygon(S.area(station, *box)) for box in ((-9, 13.2, -3.9, 11.6), (-4.0, 1.2, -9.2, -3.4), (13, 19, -3.6, -0.4))])
    square = Polygon(S.area(station, -12, 20, -14, -3.6))
    S.paving(mesh, ground, S.lanes(features, ("中正路", "廣濟路"), H.spot(x, y).buffer(330), 5.6).union(square).difference(built))
    S.paving(mesh, ground, Polygon(S.area(cinema, -cinema.width / 2, cinema.width / 2, -10, 0)).difference(built), "cobble", tone("#7d7a76"))
    return mesh


def build_far(frame, ground, features) -> Mesh:
    """Bodies, roofs, and the bridge as a line with its two gates."""
    mesh = Mesh()
    places = _places(frame, features)
    for height, points in _rows(frame):
        z = float(np.median(ground(points[:, 0], points[:, 1])))
        mesh.prism(points, z - 2, z + height, "plaster", tone("#b9b2a4"), top="concrete", top_colour=tone("#8f8b82"))
    station = places["station"]
    m = station.placed(mesh, _street_level(ground, station) + RISE)
    H.blocks(m, [(-8.6, 13.0, -3.4, 11.6, -3.2, 0.0), (-4.6, 7.7, 0.0, 9.2, 0.0, 3.9), (-7.7, -4.6, 0.6, 4.8, 0.0, 6.2)], "concrete", tone("#a9b5a8"))
    for shape in S.platforms(features, station):
        H.slab(mesh, shape, m.origin[2] - 1.6, m.origin[2], "concrete", tone("#9c998f"))
    cinema = places["cinema"]
    m = cinema.placed(mesh, S.floor(ground, cinema)[0])
    H.block(m, -cinema.width / 2, cinema.width / 2, 0, cinema.depth, -1.2, 7.0, "wood", BLACK_WOOD)
    H.plain_roof(m, -cinema.width / 2 - 0.7, cinema.width / 2 + 0.7, -0.7, cinema.depth + 0.4, 7.1, 2.1, 5.0, colour=CINEMA_TILE)
    temple = S.find(features, TEMPLE[0], np.array(frame.to_local(*TEMPLE[1])), 60)
    if temple:
        plot = H.plot(temple["points"], 147.0)
        m = plot.placed(mesh, H.levels(ground, plot.ring(1.0))[0])
        for y0, y1 in ((6.0, 16.5), (22.0, 33.0)):
            H.block(m, -8, 8, y0, y1, -1.0, 4.6, "brick", tone("#b5806a"))
            H.plain_roof(m, -8.8, 8.8, y0 - 0.9, y1 + 0.9, 4.7, 2.8, 0.4, colour=tone("#c0683a"))
    _bridge(_Coarse(mesh), frame, ground, features)
    return mesh


class _Coarse(Mesh):
    """Lets only the larger bodies of the bridge through."""
    far = True

    def __init__(self, target: Mesh):
        self.target = target

    def add(self, vertices, faces, surface, colour=(0.5, 0.5, 0.5), **options) -> None:
        if options.get("solid", True):
            self.target.add(vertices, faces, surface, colour, **options)


def trees(frame, features) -> list[dict]:
    """The clipped round bushes before the station, tall trees behind it, and shade along the way to the river."""
    station = _places(frame, features)["station"].placed(Mesh(), 0.0)
    return H.plants(station, "shrub", [(3.0, -1.9), (5.9, -1.9), (8.8, -1.8), (11.2, -1.8)], 2.3) + H.plants(station, "cedar", [(-11.0, 6.0), (15.5, 1.5)], 13.0) + H.plants(station, "broadleaf", [(-13.0, -1.0), (18.5, -1.0)], 8.0)
