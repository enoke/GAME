"""The county hall of Hsinchu in Zhubei: a long front of brick and grey plaster with arcades two storeys high, a gable and a porch of stone in its middle, taller blocks behind."""

from __future__ import annotations

import numpy as np
from shapely.affinity import translate
from shapely.geometry import LineString, Polygon, box
from shapely.ops import unary_union

from ..mesh import Mesh
from . import _county_north as N
from . import _hsinchu_parts as H
from ._hsinchu_parts import tone

NAME = "新竹縣政府"
POSITION = (24.82700, 121.01290)
REACH = 230.0
VIEW = ((24.82592, 121.01228), (24.82690, 121.01287))
FLOODLIGHT = 0.18
SOURCES = [
    H.OSM,
    {"source": "新竹縣政府（位置、地址）", "license": "CC BY-SA 4.0", "credit": "Wikipedia contributors", "url": "https://zh.wikipedia.org/wiki/新竹縣政府"},
    N.photos("Hsinchu County Hall", "front; its heights are measured from these photos"),
]
KEY = "county_hall"
FACING = 209.0
WINGS = {"A棟": 32.0, "B棟": 32.0, "W棟": 14.5, "E棟": 14.5, "大禮堂": 13.0}  # heights, estimated from the photos
PLASTER, BRICK, RED, PORCH = tone("#a5a49a"), N.BRICK, tone("#94604f"), tone("#bfa88c")
CORNICE, SPRING, ARCADE = 17.0, 7.9, 12.0  # of the long front: top, springing of the arches, top of the arcade
replaces = N.marked(KEY)


def amend(features: list[dict]) -> None:
    """The map has every wing twice, once by its letter and once with the name of the whole house."""
    front = N.find(features, "F棟")
    if front is None:
        return
    here = N.middle(front)
    for f in features:
        if f["kind"] in ("building", "building:part") and f["shape"] == "area" and f["tags"].get("name") in ("新竹縣政府", "F棟", "C棟", "好客食堂", *WINGS) and np.hypot(*(N.middle(f) - here)) < 200:
            f["tags"]["landmark"] = KEY
    square = _square(features)
    for f in features if square is not None else ():
        if f["shape"] == "line" and f["type"] in ("service", "footway") and LineString(f["points"]).intersection(N.shape_of(square)).length > 5:
            f["tags"].setdefault("surface", "paving_stones")  # else stones and weeds would lie on the lanes across the square
    plot = H.plot(front["points"], FACING)
    N.paved(features, KEY, front, here, lambda: [N.corners(plot.placed(Mesh(), 0.0), -plot.width / 2, plot.width / 2, -4.0, 8.0)])


def _square(features) -> dict | None:
    return next((f for f in features if f["shape"] == "area" and f["tags"].get("name") == "新竹縣政府前廣場"), None)


def _read(features) -> tuple[H.Plot, dict]:
    front = N.find(features, "F棟")
    near = N.middle(front)
    return H.plot(front["points"], FACING), {name: N.shape_of(N.find(features, name, near=near, reach=200)) for name in ("F棟", *WINGS)}


def site(frame, ground, features) -> list[dict]:
    front, _ = _read(features)
    m = front.placed(Mesh(), 0.0)
    ring = m.world([(-58, -4, 0), (58, -4, 0), (58, 26, 0), (-58, 26, 0)])
    return [H.level(ground, ring, 10.0)]


def _side(m: H.Placed, x0: float, x1: float, turned: int) -> None:
    """The arcade between the porch and the pavilion at the end: brick piers, round arches of plaster, rooms far behind."""
    y, count = 5.2, 10
    k = np.linspace(x0, x1, count + 1)
    step = k[1] - k[0]
    wide = step - 0.95
    crown = SPRING + wide / 2
    arches = [H.arch((a + b) / 2, SPRING - 0.6, wide, crown - SPRING + 0.6) for a, b in zip(k, k[1:])]
    H.wall(m, (x0, SPRING, x1, ARCADE), arches, "plaster", PLASTER, y=y, reveal=0.7, filled=False)
    H.blocks(m, [(p - 0.48, p + 0.48, y, y + 0.9, -0.8, SPRING - 0.3) for p in k], "brick", BRICK)
    H.blocks(m, [(p - 0.58, p + 0.58, y - 0.1, y + 1.0, SPRING - 0.3, SPRING) for p in k], "plaster", PLASTER, bottom=True)
    H.moulding(m, x0, x1, [(ARCADE - 0.25, ARCADE, 0.12)], "plaster", tone("#b9b7ab"), y=y, ends=False)
    # Rooms behind the arcade, with a gallery at half height
    back = y + 3.2
    H.blocks(m, [(x0, x1, back, back + 0.3, -0.8, ARCADE)], "plaster", tone("#6f4a3f", 0.5))
    H.blocks(m, [(x0, x1, y + 0.9, back, 4.5, 4.75), (x0, x1, y + 0.7, back, ARCADE - 0.2, ARCADE)], "plaster", tone("#c2beb2"), bottom=True)
    H.blocks(m, [(x0, x1, y + 0.75, y + 0.9, 4.45, 5.55)], "plaster", PLASTER, bottom=True)
    for z in (0.9, 5.7):
        H.panel(m, unary_union([H.opening(q, z, 1.7, 2.0) for q in (k[:-1] + k[1:]) / 2]), back - 0.02, "glass", H.PANE, solid=False)
        H.panel(m, unary_union([H.opening(q, z, 0.06, 2.0) for q in (k[:-1] + k[1:]) / 2]), back - 0.05, "painted_metal", N.WHITE, solid=False)
    # Upper floor: windows between brick, then the tall parapet
    windows = [H.opening(q, ARCADE + 0.45, 0.95, 1.95) for a, b in zip(k, k[1:]) for q in (a + step * 0.27, a + step * 0.73)]
    H.wall(m, (x0, ARCADE, x1, 14.7), windows, "brick", BRICK, y=y + 0.05, reveal=0.2, bars=(1, 2), frame=N.WHITE)
    H.wall(m, (x0, 14.7, x1, CORNICE), [], "plaster", PLASTER, y=y)
    H.moulding(m, x0, x1, [(14.7, 14.95, 0.15), (CORNICE - 0.35, CORNICE, 0.45)], "plaster", tone("#b9b7ab"), y=y, ends=False)


def _pavilion(m: H.Placed, x0: float, x1: float, y: float, top: float, inner: bool) -> None:
    """A brick tower between two parts of the front, with a grey head."""
    middle = (x0 + x1) / 2
    holes = [H.opening(middle, z, 1.1, h) for z, h in ((1.0, 2.2), (5.6, 2.2), (9.4, 1.3), (12.3, 2.1))] if inner else [H.arch(middle, 1.0, 2.0, 3.4)] + [H.opening(middle + s, z, 1.1, 2.0) for z in (6.2, 9.6, 12.3) for s in (-1.7, 1.7)]
    H.wall(m, (x0, -0.8, x1, 14.9), holes, "brick", BRICK, y=y, reveal=0.25, bars=(1, 2), frame=N.WHITE)
    H.wall(m, (x0, 14.9, x1, top), [], "plaster", PLASTER, y=y - 0.05)
    for x, turn in ((x0, 90.0), (x1, 270.0)):
        side = m.side(x, 12.0 if turn == 90 else y, turn)
        H.wall(side, (0, -0.8, 12.0 - y, 14.9), [], "brick", BRICK)
        H.wall(side, (0, 14.9, 12.0 - y, top), [], "plaster", PLASTER)
    H.moulding(m, x0, x1, [(14.9, 15.15, 0.2), (top - 0.4, top, 0.5)], "plaster", tone("#b9b7ab"), y=y)
    H.blocks(m, [(x0 - 0.5, x1 + 0.5, y - 0.5, 12.0, top - 0.02, top + 0.02)], "concrete", H.CONCRETE)


def _middle(m: H.Placed) -> None:
    """The gable with emblem and flag above the stone porch."""
    y = 4.0
    for x in (-10.2, 6.6):
        _pavilion(m, x, x + 3.6, y - 0.4, 17.6, True)
    k = np.linspace(-6.6, 6.6, 8)
    windows = [H.opening((a + b) / 2, z, 1.05, h) for a, b in zip(k, k[1:]) for z, h in ((8.4, 2.1), (12.0, 2.5))]
    H.wall(m, (-6.6, -0.8, 6.6, 14.9), [*windows, H.opening(0, 0.05, 7.0, 4.6)], "brick", BRICK, y=y, reveal=0.25, bars=(1, 2), frame=N.WHITE)
    H.moulding(m, -6.6, 6.6, [(7.9, 8.3, 0.12), (10.7, 11.8, 0.12), (14.6, 14.95, 0.2)], "plaster", PLASTER, y=y, ends=False)
    gable = Polygon([(-6.6, 14.9), (6.6, 14.9), (6.6, 18.0), (4.9, 18.2), (0.0, 21.0), (-4.9, 18.2), (-6.6, 18.0)])
    H.panel(m, gable, y - 0.05, "plaster", PLASTER, depth=1.4, back=True)
    rim = [(-6.9, 18.05), (-4.9, 18.3), (0.0, 21.1), (4.9, 18.3), (6.9, 18.05)]
    for (a, p), (b, q) in zip(rim, rim[1:]):
        m.beam((a, y + 0.55, p + 0.1), (b, y + 0.55, q + 0.1), 1.9, 0.3, "plaster", tone("#b9b7ab"))
    H.panel(m, H.disc(0, 18.4, 0.85, 24), y - 0.12, "painted_metal", tone("#d77b52"), depth=0.07, solid=False)
    H.panel(m, unary_union([H.disc(q, 18.2 + (0.18 if q == 0 else 0), 0.24, 12) for q in (-0.36, 0.0, 0.36)]), y - 0.15, "painted_metal", tone("#2f7a4c"), solid=False)
    flag(m, 0.0, 15.35, y - 0.09, 4.4)
    # Porch: a flat stone box with wide low arches on three sides
    px, top, front = 7.9, 8.1, 0.0
    arch = Polygon([(-5.3, -0.1), (5.3, -0.1), (5.3, 3.4), (4.6, 4.3), (3.2, 4.75), (-3.2, 4.75), (-4.6, 4.3), (-5.3, 3.4)])
    H.wall(m, (-px, -0.8, px, top), [arch], "stone", PORCH, y=front, reveal=1.1, filled=False)
    side_arch = H.arch(2.3, -0.1, 2.6, 4.6)
    for x, turn, start in ((px, 270.0, front), (-px, 90.0, y)):
        H.wall(m.side(x, start, turn), (0, -0.8, y - front, top), [translate(side_arch, 0 if turn == 270 else -0.6, 0)], "stone", PORCH, reveal=0.8, filled=False)
    H.blocks(m, [(-px, px, front + 0.02, y, 5.2, top - 0.02)], "stone", PORCH, bottom=True)
    H.blocks(m, [(-px - 0.15, px + 0.15, front - 0.15, y, top - 0.02, top + 0.18)], "stone", tone("#c9b397"), bottom=True)
    H.sign(m, "新竹縣政府", 0.0, front - 0.02, 6.55, 0.95, tone("#8a6a35"), "kai", depth=0.05)
    H.sign(m, "Hsinchu County Government", 0.0, front - 0.02, 5.85, 0.48, tone("#8a6a35"), "serif", depth=0.03)
    N.lamps(m, [(x, 2.2, 5.16) for x in (-3.5, 0.0, 3.5)], (0.5, 0.5))
    poles = np.r_[np.linspace(-7.4, -1.6, 7), np.linspace(1.6, 7.4, 7)]
    for x in poles:
        m.beam((x, 0.5, top + 0.1), (x, 0.5, top + 2.6), 0.05, 0.05, "painted_metal", N.WHITE, solid=False)
        flag(m, x + 0.28, top + 1.75, 0.46, 0.75, narrow=True)


def flag(m: H.Placed, x: float, z: float, y: float, w: float, narrow: bool = False) -> None:
    """The national flag, hanging flat on a wall or from a small pole. z is its lower edge."""
    h = w * (1.0 if narrow else 2 / 3)
    w = w * (0.6 if narrow else 1.0)
    H.panel(m, H.opening(x, z, w, h), y, "painted_metal", tone("#c8202c"), solid=False)
    H.panel(m, H.opening(x - w / 4, z + h / 2, w / 2, h / 2), y - 0.012, "painted_metal", tone("#1f2c74"), solid=False)
    H.panel(m, H.disc(x - w / 4, z + h * 0.75, h * 0.13, 12), y - 0.02, "painted_metal", tone("#f2f2f2"), solid=False)
    if narrow:
        H.panel(m.side(x, y, 180.0), H.opening(0, z, w, h), 0.0, "painted_metal", tone("#c8202c"), solid=False)


def _lamp(m: H.Placed, x: float, y: float) -> None:
    """One of the tall lamps at the corners of the square, in the colours of the flag."""
    for low, high, colour in ((-0.5, 5.0, tone("#c8202c")), (5.0, 9.0, tone("#e8e6e0")), (9.0, 13.0, tone("#27357c"))):
        m.lathe((x, y, 0), [(0.16, low), (0.13, high)], "painted_metal", colour, segments=10)
    H.blocks(m, [(x - 1.3, x + 1.3, y - 0.08, y + 0.08, 13.0, 13.15)], "painted_metal", N.WHITE, bottom=True, solid=False)
    for q in (-1.1, -0.4, 0.4, 1.1):
        m.lathe((x + q, y, 13.15), [(0.10, 0), (0.24, 0.16), (0.2, 0.42), (0.05, 0.5)], "lamp", tone("#fff2dc"), segments=8, solid=False)


def build(frame, ground, features) -> Mesh:
    mesh = Mesh()
    front, wings = _read(features)
    floor = float(np.median(ground(*front.ring(1.0).T))) + 0.12
    m = front.placed(mesh, floor)
    end = front.width / 2
    _side(m, -end + 9.0, -10.2, -1)
    _side(m, 10.2, end - 9.0, 1)
    for x in (-end, end - 9.0):
        _pavilion(m, x, x + 9.0, 2.5, 18.4, False)
    _middle(m)
    local = lambda shape: Polygon(m.local(*np.asarray(shape.exterior.coords)[:, :2].T)).buffer(0)
    low = floor - 1.0
    body = local(wings["F棟"]).intersection(box(-80, 8.4, 80, 60))
    H.slab(m, body, -1.4, CORNICE - 0.6, "facade", RED, v_range=(-1.4, CORNICE - 0.6), bay=2.8, top="concrete", top_colour=H.CONCRETE)
    H.blocks(m, [(-end + 0.3, end - 0.3, -3.2, 5.4, -1.2, 0.0)], "stone", tone("#a8a297"))
    for name, high in WINGS.items():
        shape = wings[name]
        _, lowest = N.ground_under(ground, shape)
        N.volume(mesh, shape, floor, min(low, lowest), floor + high - 4.0, "facade", RED, cap=PLASTER, storey=4.2)
        N.volume(mesh, shape, floor, floor + high - 3.4, floor + high, "facade", PLASTER, cap=tone("#b9b7ab"), rim=1.0, out=0.45, storey=4.2)
        if high > 20:
            c = shape.minimum_rotated_rectangle.buffer(-8.0, join_style="mitre").intersection(shape)
            N.volume(mesh, c, floor + high, floor + high + 0.5, floor + high + 3.0, "plaster", PLASTER)
            N.volume(mesh, c.centroid.buffer(6.5, quad_segs=1), floor + high + 3.0, floor + high + 3.0, floor + high + 5.8, "facade", RED, cap=PLASTER)
    # The square in front: grey pavers with reddish bands
    square = _square(features)
    if square is not None:
        shape = N.shape_of(square)
        N.pave(mesh, ground, shape, tone("#aaa498"), "stone", 0.05, step=6.0)
        at = local(shape)
        x0, y0, x1, y1 = at.bounds
        z = lambda a, b: np.asarray(ground(*(m.world(np.c_[a, b, np.zeros(len(a))])[:, :2].T)), float) - floor + 0.065
        lines = [box(q, y0 + 2, q + 0.9, y1 - 2) for q in np.arange(x0 + 8, x1 - 4, 9.0)] + [box(x0 + 2, q, x1 - 2, q + 0.9) for q in np.arange(y0 + 6, y1 - 4, 9.0)]
        H.flat(m, N._split(unary_union(lines).intersection(at.buffer(-0.5)), 12.0), z, "stone", tone("#a0685a"))
        for x in (x0 + 4, x1 - 4):
            spot = m.world([(x, y1 - 8, 0)])[0]
            _lamp(H.Placed(mesh, spot[0], spot[1], float(ground(*spot[:2])), front.heading), 0.0, 0.0)
    return mesh


def trees(frame, features) -> list[dict]:
    """A row of royal palms in front of each arcade, broad old trees at both ends of the front."""
    front, _ = _read(features)
    m = front.placed(Mesh(), 0.0)
    row = [(s * x, 1.0) for s in (-1, 1) for x in np.linspace(13.5, 41.0, 8)]
    return H.plants(m, "royal_palm", row, 11.5) + H.plants(m, "broadleaf", [(s * x, -6.0) for s in (-1, 1) for x in (52, 60)], 11.0) + H.plants(m, "shrub", [(s * x, -1.8) for s in (-1, 1) for x in np.linspace(11.5, 43, 9)], 2.2)
