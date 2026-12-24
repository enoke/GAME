"""The temples half way up 五指山 in 北埔: 灶君堂 with the arched red roof over its square, 玉皇宮 beside it, 盤古廟 on the slope above,
and 受北宮, the narrow house of three storeys at the end of the row of shops.

Outlines and heights come from the map and the national survey. The fronts of 受北宮 and of the roof of 灶君堂 follow photos;
the halls themselves are drawn as temple halls of the right size, without a photo of their details. The ridge above is the height data as it stands.
"""

from __future__ import annotations

import numpy as np
from shapely.geometry import Polygon

from ..mesh import Mesh
from . import _county_mountains as M
from . import _county_south as S
from . import _hsinchu_parts as H
from ._hsinchu_parts import tone

NAME = "五指山寺廟群"
POSITION = (24.64240, 121.09050)
REACH = 180.0
VIEW = ((24.64297, 121.08969), (24.64262, 121.08990))
SOURCES = [
    H.OSM,
    S.SURVEY,
    {"source": "灶君堂、玉皇宮、盤古廟的相對位置", "license": "facts only", "credit": "vocus", "url": "https://vocus.cc/article/688f7e63fd8978000101ecf4"},
]
# Middle of the front in metres from POSITION, the way it looks, width, depth
HEARTH = (-65.3, 37.2, 311.3, 22.0, 46.0)
JADE = (-134.5, -45.5, 311.5, 76.0, 30.0)
PANGU = (-34.0, -45.0, 311.0, 24.0, 18.0)
NORTH = (7.9, 123.5, 310.6, 10.9, 24.4)
NAMES = ("灶君堂", "玉皇宮", "盤古廟", "受北宮")
RED, GOLD, ORANGE = tone("#a8262b", 0.85), tone("#e0b23c", 1.0), tone("#c8743a")
ANCHORS = {"玉皇宮": (-120.6, -50.8), "盤古廟": (-27.6, -53.6), "受北宮": (15.4, 118.3)}
YARDS = [[(-69.5, 58.2), (-120.3, 0.3), (-107.2, -11.2), (-56.3, 46.6)], [(-120.3, 0.3), (-170.8, -65.4), (-160.3, -74.7), (-107.2, -11.2)]]  # asphalt before the two large halls
claim = H.Claim()


def _plot(frame, place) -> H.Plot:
    x, y = frame.to_local(*POSITION)
    return H.Plot(float(x) + place[0], float(y) + place[1], *place[2:])


def _levels(frame, ground) -> list[tuple[np.ndarray, float]]:
    """The flat pieces of ground: square and hall of 灶君堂, its wing, 玉皇宮, 盤古廟."""
    rows = []
    for place, box, probe in ((HEARTH, (-12.5, 11.0, -1.5, 47.0), (-10, 10, 0, 12)), (HEARTH, (13.0, 63.5, 1.0, 31.0), (14, 60, 3, 12)), (JADE, (-38.5, 38.5, -1.0, 29.0), (-30, 30, 0, 10)), (PANGU, (-13.5, 13.5, -5.0, 18.5), (-10, 10, 0, 10))):
        plot = _plot(frame, place)
        p = S.area(plot, *probe)
        middle = np.concatenate([p, (p + np.roll(p, 1, 0)) / 2])
        rows.append((S.area(plot, *box), float(np.median(ground(middle[:, 0], middle[:, 1])))))
    return rows


def amend(features: list[dict]) -> None:
    M.add_areas(features, "county_wuzhishan", ANCHORS, [("highway", "service", ring) for ring in YARDS])


def site(frame, ground, features) -> list[dict]:
    claim.set(*(Polygon(ring).buffer(1.0) for ring, _ in _levels(frame, ground)), Polygon(_plot(frame, NORTH).ring(0.4)))
    return [{"ring": ring.tolist(), "height": height, "fade": 4.0} for ring, height in _levels(frame, ground)]


def replaces(feature: dict) -> bool:
    return feature["kind"] == "building" and feature["shape"] == "area" and (feature["tags"].get("name") in NAMES or claim.holds(feature))


def _steps(m: Mesh, ground, x0: float, x1: float, y: float, colour=tone("#a9a49a")) -> None:
    """Stairs from the floor at y, z = 0 down to the ground before them."""
    n = 0
    while n < 24:
        p = m.world([((x0 + x1) / 2, y - 0.34 * (n + 1), 0.0)])[0]
        if p[2] - 0.16 * (n + 1) < float(ground(p[0], p[1])):
            break
        n += 1
    if n:
        H.stairs(m, x0, x1, y, -0.16 * n, 0.0, "stone", colour, run=0.34, foot=0.8)


def _hearth(mesh: Mesh, frame, ground) -> None:
    levels = _levels(frame, ground)
    plot = _plot(frame, HEARTH)
    m = plot.placed(mesh, levels[0][1] + 0.35)
    w = 10.6
    H.block(m, -w - 0.4, w + 0.4, 0.0, 17.0, -3.5, 0.0, "stone", tone("#a39c90"))
    _steps(m, ground, -w, w, 0.0)
    # The arched roof
    t = np.linspace(-1, 1, 21)
    arch = np.c_[(w + 0.9) * t, 5.3 + 2.5 * (1 - t * t)]
    v = np.concatenate([np.c_[arch[:, 0], np.full(21, y), arch[:, 1]] for y in (-1.3, 15.5)])
    k = np.arange(20)
    faces = np.concatenate([np.c_[k, k + 1, k + 22], np.c_[k, k + 22, k + 21]])
    m.add(v, faces, "roof_metal", RED)
    m.add(v - (0, 0, 0.1), faces[:, ::-1], "painted_metal", tone("#c9c3b8"))
    face = Polygon([*arch, *np.c_[arch[::-1, 0], np.maximum(arch[::-1, 1] - 1.7, 4.45)]]).buffer(0)
    H.panel(m, face, -1.36, "painted_metal", RED, depth=0.12, back=True)
    for x, letter in ((-4.4, "堂"), (0.0, "君"), (4.4, "灶")):
        S.letters(m, letter, x, -1.38, 6.25 - 0.4 * (x / 4.4) ** 2, 1.25, GOLD, "kai")
    for y in (0.4, 5.2, 10.0, 14.8):
        H.blocks(m, [(x - 0.13, x + 0.13, y - 0.13, y + 0.13, 0.0, 5.3 + 2.5 * (1 - (x / (w + 0.9)) ** 2)) for x in (-w + 0.3, -3.6, 3.6, w - 0.3)], "painted_metal", RED)
        m.beam((-w, y, 5.25), (w, y, 5.25), 0.12, 0.18, "painted_metal", RED, solid=False)
        for x in np.linspace(-w + 1.5, w - 1.5, 8):
            H.lantern(m, float(x), y, 4.95, 0.2)
    H.burner(m, 0.0, 6.5, 0.0, 1.3, tone("#b88a3a"))
    H.hall(H.Placed(m, 0.0, 17.2, 0.25, 180.0), H.Hall(20.5, 24.0, eave=7.2, rise=4.6, bays=5, front="doors", name="灶君堂", raised=2.0, roof=ORANGE, lanterns=8, figures=1.1, altar=True))
    H.block(m, w + 0.4, w + 1.6, 0.0, 47.0, -3.5, levels[1][1] - levels[0][1] + 0.2, "stone", tone("#8f897d"))
    # The wing: a brick house of two storeys and an open hall with red columns
    m = plot.placed(mesh, levels[1][1] + 0.25)
    H.block(m, 13.2, 63.0, 1.8, 30.0, -3.0, 0.0, "stone", tone("#a39c90"))
    brick, x0, x1, y0, y1 = tone("#96594c"), 13.6, 36.0, 4.4, 29.5
    holes = [H.opening(x, z, 1.7, 1.5) for x in (-8.6, -4.3, 0.0, 4.3, 8.6) for z in (4.5,)]
    S.room(m, x0, x1, y0, y1, 0.0, 6.4, "brick", brick, {"front": holes + [H.opening(x, 0.0, 2.6, 2.6) for x in (-7.0, 0.0, 7.0)], "right": [H.opening(x, 4.5, 1.7, 1.5) for x in (-8, 0, 8)]}, frame=tone("#d8d4ca"))
    H.block(m, x0, x1, 2.0, y0, 3.25, 3.5, "concrete", tone("#b5aea2"), bottom=True)
    H.blocks(m, [(x - 0.17, x + 0.17, 2.1, 2.44, 0.0, 3.25) for x in np.linspace(x0 + 0.3, x1 - 0.3, 6)], "stone", tone("#b9ae98"))
    H.railing(m, [(x0, 2.1, 3.5), (x1, 2.1, 3.5)], 1.0, S.STEEL, 1.6, 3)
    H.gable_roof(m, x0 - 0.8, x1 + 0.8, y0 - 1.6, y1 + 0.8, 6.4, 3.6, ORANGE, tail=0.6, ridge_height=0.5, gable=("brick", brick), wall_y=(y0, y1))
    H.hall(H.Placed(m, 50.0, 3.0, 0.1, 180.0), H.Hall(25.0, 26.0, eave=4.7, rise=3.3, bays=5, front="open", raised=1.1, roof=ORANGE, lanterns=8, altar=True))


def _jade(mesh: Mesh, frame, ground) -> None:
    level = _levels(frame, ground)[2][1]
    m = _plot(frame, JADE).placed(mesh, level + 0.4)
    H.block(m, -38.0, 38.0, 0.0, 29.0, -3.0, 0.0, "stone", tone("#a39c90"))
    for x0, x1 in ((-33.0, -23.0), (-9.0, 9.0), (23.0, 33.0)):
        _steps(m, ground, x0, x1, 0.0)
    H.railing(m, [(-22.5, 0.15, 0.0), (-9.5, 0.15, 0.0)], 1.0, tone("#c5bfb2"), 1.6, 3)
    H.railing(m, [(9.5, 0.15, 0.0), (22.5, 0.15, 0.0)], 1.0, tone("#c5bfb2"), 1.6, 3)
    H.hall(H.Placed(m, 0.0, 5.0, 0.3, 180.0), H.Hall(34.0, 23.0, eave=5.8, rise=3.6, bays=7, front="doors", name="玉皇宮", raised=1.6, stepped=0.5, roof=ORANGE, lanterns=12, figures=1.1, altar=True))
    for x in (-28.0, 28.0):
        H.hall(H.Placed(m, x, 0.8, 0.2, 180.0), H.Hall(18.0, 26.0, eave=4.6, rise=2.9, bays=3, front="doors", roof=ORANGE, lanterns=6, altar=True))
    H.burner(m, 0.0, 2.6, 0.0, 1.4, tone("#b88a3a"))


def _pangu(mesh: Mesh, frame, ground) -> None:
    level = _levels(frame, ground)[3][1]
    m = _plot(frame, PANGU).placed(mesh, level + 0.2)
    H.block(m, -13.0, 13.0, -4.5, 18.0, -4.0, 0.0, "stone", tone("#a39c90"))
    _steps(m, ground, -2.2, 2.2, -4.5)
    H.railing(m, [(-13.0, -4.4, 0.0), (-2.4, -4.4, 0.0)], 1.0, tone("#c5bfb2"), 1.6, 3)
    H.railing(m, [(2.4, -4.4, 0.0), (13.0, -4.4, 0.0)], 1.0, tone("#c5bfb2"), 1.6, 3)
    H.hall(H.Placed(m, 0.0, 0.0, 0.3, 180.0), H.Hall(23.0, 15.0, eave=4.1, rise=2.4, bays=5, front="doors", name="盤古廟", roof=ORANGE, lanterns=8, altar=True))
    H.burner(m, 0.0, -2.2, 0.0, 1.0)


def _north(mesh: Mesh, frame, ground) -> None:
    """受北宮: columns and a dark hall below, a floor of brick full of yellow lanterns, a red shed with a yellow banner on top."""
    plot = _plot(frame, NORTH)
    z, low = S.floor(ground, plot)
    m = plot.placed(mesh, z + 0.3)
    w, d = plot.width / 2, plot.depth
    brick, yellow, ink = tone("#9d6c60"), tone("#e8c93a", 0.95), tone("#c33426", 0.9)
    H.block(m, -w, w, -0.6, d, low - z - 1.0, 0.0, "stone", tone("#9a9488"))
    H.block(m, -w, w, -1.0, -0.6, low - z - 1.0, -0.15, "stone", tone("#9a9488"))
    H.blocks(m, [(-w, -w + 0.25, 0.0, d, 0.0, 9.0), (w - 0.25, w, 0.0, d, 0.0, 9.0), (-w, w, d - 0.25, d, 0.0, 9.0), (-w, w, 3.2, 3.4, 0.0, 3.6)], "brick", brick)
    H.block(m, -w + 0.3, w - 0.3, 3.05, 3.2, 0.0, 3.5, "wood", tone("#3a1410"), solid=False)
    H.altar(m, 0.0, 1.9, 0.0, 4.2, 2.5)
    for x in (-w + 0.35, -2.0, 2.0, w - 0.35):
        H.column(m, x, 0.0, 0.0, 3.6, 0.2, "painted_metal", RED)
    for x, words in ((-2.0, "神恩浩蕩"), (2.0, "福澤綿長")):
        H.block(m, x - 0.2, x + 0.2, -0.26, -0.2, 0.7, 3.0, "painted_metal", yellow, bottom=True, solid=False)
        S.letters(m, words, x, -0.27, 2.5, 0.36, ink, "kai", vertical=True)
    H.block(m, -w, w, 0.0, d, 3.6, 3.9, "concrete", tone("#8f8b82"), bottom=True)
    H.lion(m, -w + 0.9, -0.2, 0.0, 1.0)
    H.lion(m, w - 0.9, -0.2, 0.0, -1.0)
    for z0 in (3.65, 7.7):  # red sheet-metal eaves
        v = [(x, y, k + up) for up in (-0.08, 0.0) for x, y, k in ((-w - 0.2, -1.2, z0 - 0.1), (w + 0.2, -1.2, z0 - 0.1), (w + 0.2, 0.0, z0 + 0.45), (-w - 0.2, 0.0, z0 + 0.45))]
        m.add(v, H._BOX, "roof_metal", RED)
    H.block(m, -2.6, 2.6, -1.1, -1.0, 3.0, 3.55, "wood", tone("#2a1712"), bottom=True, solid=False)
    S.letters(m, "宮北受", 0.0, -1.11, 3.08, 0.4, GOLD, "kai", width=2.2)
    # First floor: brick round a wide opening full of lanterns
    hole = H.opening(0.0, 5.2, 6.6, 1.75)
    H.wall(m, (-w, 3.9, w, 8.0), [hole], "brick", brick, filled=False)
    H.block(m, -3.3, 3.3, 0.5, 0.6, 5.1, 7.0, "wood", tone("#3a1410"), solid=False)
    for x in np.r_[np.linspace(-3.0, -1.0, 5), np.linspace(1.0, 3.0, 5)]:
        for k in (5.35, 5.88, 6.41):
            H.lantern(m, float(x), 0.12, k, 0.2, yellow)
    H.block(m, -3.6, 3.6, -0.08, 0.0, 7.1, 7.6, "painted_metal", ink, bottom=True, solid=False)
    S.letters(m, "北極玄天上帝", 0.0, -0.09, 7.17, 0.36, yellow, width=5.6)
    for x, letter in ((-4.35, "宮"), (0.0, "北"), (4.35, "受")):
        H.block(m, x - 0.55, x + 0.55, -0.12, 0.0, 5.75, 6.85, "painted_metal", yellow, bottom=True, solid=False)
        S.letters(m, letter, x, -0.13, 5.88, 0.82, ink)
    for x, letter in ((-2.6, "廟"), (0.0, "神"), (2.6, "財")):
        H.block(m, x - 0.36, x + 0.36, -0.12, 0.0, 4.3, 5.02, "painted_metal", yellow, bottom=True, solid=False)
        S.letters(m, letter, x, -0.13, 4.39, 0.52, ink)
    H.block(m, -w, w, 0.0, d, 8.6, 9.0, "concrete", tone("#8f8b82"))
    # Top: a banner, the god of wealth, a shed of red sheet metal
    H.block(m, -w + 0.3, w - 0.3, 2.2, d - 6.0, 9.0, 12.2, "painted_metal", tone("#9e2b2e", 0.8))
    H.blocks(m, [(x - 0.9, x + 0.9, 2.15, 2.2, 10.6, 11.8) for x in (-3.2, 0.0, 3.2)], "glass", H.PANE, bottom=True, solid=False)
    v = [(x, y, k + up) for up in (0.0, 0.1) for x, y, k in ((-w, 0.8, 12.75), (w, 0.8, 12.75), (w, d - 5.0, 12.2), (-w, d - 5.0, 12.2))]
    m.add(v, H._BOX, "roof_metal", tone("#a7a39a"))
    H.block(m, -w + 0.4, w - 0.4, 0.2, 0.32, 9.0, 10.7, "painted_metal", yellow, bottom=True)
    S.letters(m, "宮北受", 0.0, 0.19, 9.95, 0.6, ink, width=5.4)
    S.letters(m, "神財路五", 0.0, 0.19, 9.15, 0.66, ink, width=8.2)
    gold = tone("#c99a35", 0.95)
    m.lathe((0.0, -0.35, 8.05), [(0.62, 0.0), (0.7, 0.35), (0.5, 0.8), (0.55, 1.2), (0.28, 1.45), (0.3, 1.75), (0.2, 2.0), (0.0, 2.1)], "gold", gold, segments=12, smooth=True)
    for s in (-1, 1):
        m.beam((s * 0.45, -0.4, 9.2), (s * 0.95, -0.55, 9.75), 0.2, 0.2, "gold", gold, solid=False)


def build(frame, ground, features) -> Mesh:
    mesh = Mesh()
    _hearth(mesh, frame, ground)
    _jade(mesh, frame, ground)
    _pangu(mesh, frame, ground)
    _north(mesh, frame, ground)
    return mesh


def trees(frame, features) -> list[dict]:
    m = _plot(frame, HEARTH).placed(Mesh(), 0.0)
    return H.plants(m, "broadleaf", [(-16.0, 24.0), (-16.0, 34.0), (-18.0, 44.0), (4.0, 52.0), (20.0, 38.0), (32.0, 40.0), (46.0, 41.0)], 9.0)
