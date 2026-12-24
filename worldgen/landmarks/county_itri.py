"""The main buildings of ITRI in its Zhongxing campus: hall 51 as a broad slab above a raised square, halls 52 and 53 as two curved wings round a sunk garden.

All outlines and heights come from the national survey of buildings, cut into parts (see houses.ITRI):
wing, slab, tower (blank and round), stair (round, with windows), end (round end of the slab), core (box on a roof),
low (lower bodies and the arms along the raised square), terrace (roof garden), arcade (columns below),
drum (the round entrance hall) and podium (the raised square). The rows of windows, the steps and the gardens were
read from photos. The other halls keep the shapes of the map; amend() gives the red ones their colour.
"""

from __future__ import annotations

import numpy as np
from shapely import affinity
from shapely.geometry import LineString, Polygon, box
from shapely.ops import unary_union

from ..mesh import Mesh
from . import _county_south as S
from . import _county_south_houses as houses
from . import _hsinchu_parts as H
from ._hsinchu_parts import tone

NAME = "工業技術研究院中興院區"
POSITION = (24.77440, 121.04490)
REACH = 330.0
VIEW = ((24.77505, 121.04550), (24.77381, 121.04416))
SOURCES = [
    H.OSM,
    S.SURVEY,
    {"source": "Photos in Category:ITRI Zhongxing Campus (proportions and colours, looked at only)", "license": "facts only", "credit": "Wikimedia Commons", "url": "https://commons.wikimedia.org/wiki/Category:ITRI_Zhongxing_Campus"},
]
TILE, PANE, FRAME = tone("#b3b1ab"), (0.075, 0.15, 0.165), tone("#7d8a8c")
PAVING, LAWN, LEAVES = tone("#b9b7af"), tone("#7fa04a"), tone("#4f7038")
AXIS = 40.0  # the way from hall 51 across the garden to the north-east, as a compass direction
GARDEN = (5.0, 26.0, 26.0, 21.0)  # middle of the sunk garden from POSITION, half its width across and along the axis
SUNK = 3.9
RED_HALLS = {"77館": (17.0, "#8d5145"), "89館": (40.1, "#7a4640"), "90館": (36.3, "#7a4640")}
GREY_HALLS = {"64館": 17.4, "78館": 16.0, "71館": 12.5, "74館": 12.9, "11館": 14.0, "14館": 12.9, "15館": 9.6, "17館": 13.8, "21&22館": 10.0, "62館": 8.8}
claim = H.Claim()


def amend(features) -> None:
    """Heights of the other halls from the survey, and red tiles for the three that have them. The names are only taken together with hall 51."""
    halls = {f["tags"]["name"]: f for f in features if f["kind"] == "building" and f["shape"] == "area" and f["tags"].get("name", "").endswith("館")}
    if not {"51館", "52館", "53館"} <= halls.keys():
        return
    here = np.mean(np.asarray(halls["51館"]["points"], float)[:, :2], 0)
    for name, hall in halls.items():
        if np.hypot(*(np.mean(np.asarray(hall["points"], float)[:, :2], 0) - here)) > 700:
            continue
        if name in RED_HALLS:
            height, colour = RED_HALLS[name]
            hall["tags"].update({"height": str(height), "building:colour": colour, "building:material": "brick", "roof:shape": "flat"})
        elif name in GREY_HALLS:
            hall["tags"].update({"height": str(GREY_HALLS[name]), "roof:shape": "flat"})


def _parts(frame) -> list[tuple[str, float, Polygon]]:
    base, rows = houses.ITRI
    return [(kind, height, Polygon(S.ring(frame, np.asarray(base) + np.asarray(points) * 1e-6)).buffer(0)) for kind, height, points in rows]


def _ellipse(frame, grow: float = 0.0) -> Polygon:
    x, y = frame.to_local(*POSITION)
    across, along = GARDEN[2] + grow, GARDEN[3] + grow
    shape = affinity.scale(H.spot(0, 0).buffer(1.0, 24), across, along)
    return affinity.translate(affinity.rotate(shape, -AXIS, origin=(0, 0)), float(x) + GARDEN[0], float(y) + GARDEN[1])


def _level(frame, ground) -> float:
    x, y = frame.to_local(*POSITION)
    p = np.array([(x + a, y + b) for a, b in ((52, 62), (62, 75), (-60, 100), (20, -60), (90, 20), (-85, 30))])
    return float(np.median(ground(p[:, 0], p[:, 1])))


def site(frame, ground, features) -> list[dict]:
    parts = _parts(frame)
    whole = unary_union([s for _, _, s in parts])
    claim.set(whole.buffer(1.0), *(Polygon(np.asarray(f["points"], float)[:, :2]).buffer(0.3) for f in features if f["kind"] == "building" and f["shape"] == "area" and f["tags"].get("name") in ("51館", "52館", "53館")))
    z = _level(frame, ground)
    ring = lambda s: np.array(s.exterior.coords)[:-1].tolist()
    return [{"ring": ring(whole.buffer(3.0).convex_hull), "height": z, "fade": 14.0}, {"ring": ring(_ellipse(frame, 1.6)), "height": z - SUNK, "fade": 0.0}]


def replaces(feature: dict) -> bool:
    return claim.holds(feature)


# --- walls with rows of windows --------------------------------------------------------------------------------

def _along(line, step: float):
    """Points every step metres along the lines of a shape, with the direction to the right of the line."""
    for part in getattr(line, "geoms", [line]):
        p = np.asarray(part.coords)[:, :2]
        for a, b in zip(p[:-1], p[1:]):
            length = float(np.hypot(*(b - a)))
            if length < 0.3:
                continue
            u = (b - a) / length
            for s in np.arange(step / 2, length, step) if length > step / 2 else [length / 2]:
                yield a + u * s, u, np.array([u[1], -u[0]])


def _bars(mesh: Mesh, line, z: np.ndarray, step: float) -> None:
    """Thin upright frames in the rows of windows. z holds the lower and upper edge of every row."""
    rows = []
    for p, u, out in _along(line, step):
        a, b = p - u * 0.035 + out * 0.01, p + u * 0.035 + out * 0.01
        for low, high in z:
            rows.append([(*a, low), (*b, low), (*b, high), (*a, high)])
    if rows:
        v = np.array(rows).reshape(-1, 3)
        mesh.add(v, (np.array([[0, 1, 2], [0, 2, 3]])[None] + 4 * np.arange(len(rows))[:, None, None]).reshape(-1, 3), "painted_metal", FRAME, solid=False)


def _banded(mesh: Mesh, shape: Polygon, z: float, rows, low: float, high: float, step: float = 2.4) -> None:
    """A body whose windows run round it in rows, given as (sill, head)."""
    edges = [low, *(k for row in rows for k in row), high]
    for a, b in zip(edges[::2], edges[1::2]):
        H.slab(mesh, shape, z + a, z + b, "concrete", TILE, bottom=True)
    if rows:
        inner = shape.buffer(-0.14, join_style="mitre")
        H.slab(mesh, inner, z + rows[0][0] - 0.02, z + rows[-1][1] + 0.02, "glass", PANE)
        _bars(mesh, LineString(shape.buffer(-0.05, join_style="mitre").exterior.coords), z + np.array(rows), step)


def _rows(first: float, floor: float, count: int, sill: float = 1.0, tall: float = 1.65) -> list[tuple[float, float]]:
    return [(first + k * floor + sill, first + k * floor + sill + tall) for k in range(count)]


def _green(mesh: Mesh, line, z: float) -> None:
    """Plants that hang over the edge of a terrace."""
    for part in getattr(line, "geoms", [line]):
        p = np.asarray(part.coords)[:, :2]
        for a, b in zip(p[:-1], p[1:]):
            length = float(np.hypot(*(b - a)))
            if length < 0.4:
                continue
            at, _ = H.between(mesh, a, b)
            for s in np.arange(0, length, 2.2):  # uneven, so that it does not look like a cornice
                e = min(length, s + 2.2)
                deep = 0.35 + 0.3 * abs(np.sin(s * 1.7 + a[0]))
                H.block(at, s, e, -0.75, 0.16, z - deep, z + 0.25 + 0.6 * deep, "grass", LEAVES, solid=False)


# --- the parts -------------------------------------------------------------------------------------------------

def _wings(mesh: Mesh, parts, z: float) -> None:
    taller = unary_union([s for kind, h, s in parts if kind in ("wing", "tower", "stair", "slab", "end", "drum", "low")])
    for kind, h, shape in parts:
        if kind == "wing":
            _banded(mesh, shape, z, _rows(0.0, 4.6, 1) + _rows(4.6, 3.5, 7, 0.95, 1.6), -1.0, h + 0.6)
        elif kind == "stair":
            _banded(mesh, shape, z, _rows(4.6, 3.5, 7, 0.95, 1.6), -1.0, h + 0.9, 1.6)
        elif kind == "tower":
            H.slab(mesh, shape, z - 1.0, z + h, "concrete", TILE)
            H.slab(mesh, shape.buffer(0.08), z + h - 0.5, z + h - 0.38, "stone", tone("#8f8d88"), bottom=True, solid=False)
        elif kind == "core":
            H.slab(mesh, shape, z + 25.0, z + h, "stone", tone("#bdbbb5"))
        elif kind == "low" and h < 12:
            _banded(mesh, shape, z, _rows(0.0, 4.6, 1) + (_rows(4.6, 3.5, 2) if h > 9 else []), -1.0, h, 2.4)
            _green(mesh, shape.exterior.difference(taller.difference(shape.buffer(0.3)).buffer(0.6)), z + h)
        elif kind == "terrace":
            others = unary_union([taller] + [s for k, g, s in parts if k == kind and s is not shape])
            free = shape.exterior.difference(others.buffer(0.6))
            _banded(mesh, shape, z, _rows(4.6, 3.5, 1), -1.0, h)
            _green(mesh, free, z + h)
        elif kind == "arcade":
            others = unary_union([s for k, g, s in parts if k not in ("arcade", "core")])
            free = shape.exterior.difference(others.buffer(0.6))
            H.slab(mesh, shape, z + 3.45, z + h, "concrete", TILE, bottom=True)
            H.slab(mesh, shape.buffer(-3.0), z - 0.5, z + 3.45, "glass", PANE)
            _bars(mesh, shape.buffer(-2.98).exterior if shape.buffer(-2.98).geom_type == "Polygon" else unary_union([p.exterior for p in H.parts(shape.buffer(-2.98))]), z + np.array([(0.0, 3.45)]), 1.8)
            for p, _, out in _along(free, 4.6):
                q = p - out * 0.75
                mesh.lathe((*q, z), [(0.38, -0.6), (0.38, 3.45)], "stone", tone("#a9a7a1"), segments=12)
            _green(mesh, free, z + h)


def _slab(mesh: Mesh, frame, parts, z: float) -> None:
    """Hall 51: twelve floors with blank ends, a shallow bay in the middle, and the round entrance hall before it."""
    slab = next((h, s) for kind, h, s in parts if kind == "slab")
    plot = H.plot(slab[1], AXIS)
    m = plot.placed(mesh, z)
    a, b, d = -plot.width / 2, plot.width / 2, plot.depth
    H.slab(mesh, slab[1], z - 1.0, z + slab[0], "concrete", TILE)
    for kind, h, shape in parts:
        if kind == "end":
            H.slab(mesh, shape, z - 1.0, z + h, "concrete", TILE)
        elif kind == "low" and h > 12:
            _banded(mesh, shape, z, _rows(0.0, 4.6, 1) + _rows(4.6, 3.9, 2, 1.0, 1.7), -1.0, h, 2.6)
    local = Polygon(m.local(*np.asarray(slab[1].exterior.coords)[:, :2].T))
    cut = LineString([(a + 14, -5), (a + 14, d / 2)]).intersection(local)
    y = cut.bounds[1]  # the front wall; the ends of the outline step back from it
    rows = _rows(4.7, 3.55, 11, 1.0, 1.7)
    for face, front in ((m, y), (H.Placed(m, 0, 0, 0, 0.0), -max(local.intersection(box(-5, 0, 5, 99)).bounds[3], 0))):
        x0, x1 = a + 8.5, b - 8.5
        for low, high in rows:
            H.block(face, x0, x1, front - 0.05, front + 0.1, low, high, "glass", PANE, bottom=True, solid=False)
        n = round((x1 - x0) / 2.6)
        H.blocks(face, [(x0 + (x1 - x0) * k / n - 0.035, x0 + (x1 - x0) * k / n + 0.035, front - 0.08, front, low, high) for k in range(n + 1) for low, high in rows], "painted_metal", FRAME, bottom=True, solid=False)
        H.block(face, x0, x1, front - 0.12, front, rows[-1][1] + 0.4, rows[-1][1] + 0.55, "stone", tone("#a5a39d"), bottom=True, solid=False)
    drum = next((h, s) for kind, h, s in parts if kind == "drum")
    centre = m.local(*np.array(drum[1].centroid.coords[0]))[0, 0]
    t = np.linspace(-1, 1, 15)
    bay = Polygon([(centre + 12.5 * k, y + 0.5 - 2.9 * (1 - k * k) - 0.5) for k in t] + [(centre + 12.5, y + 1.0), (centre - 12.5, y + 1.0)])
    world = Polygon(m.world(np.c_[np.asarray(bay.exterior.coords)[:, :2], np.zeros(len(bay.exterior.coords))])[:, :2])
    _banded(mesh, world, z, _rows(4.7, 3.55, 11, 1.0, 1.7)[4:], drum[0] - 1.0, slab[0] + 3.0, 2.5)
    # Entrance hall: glass behind tall columns, then two solid bands with a row of windows between them
    H.slab(mesh, drum[1].buffer(-1.4), z + 4.7, z + 11.6, "glass", PANE)
    _bars(mesh, LineString(drum[1].buffer(-1.38).exterior.coords), z + np.array([(4.7, 11.6)]), 2.0)
    _banded(mesh, drum[1], z, [(14.4, 16.4)], 11.0, drum[0], 2.2)
    front = drum[1].exterior.difference(slab[1].buffer(1.5))
    for p, _, out in _along(front, 3.6):
        mesh.lathe((*(p - out * 0.7), z + 4.7), [(0.42, 0.0), (0.42, 6.4)], "stone", tone("#a9a7a1"), segments=12)
    e = np.asarray(drum[1].exterior.coords)[:, :2]
    line = m.local(e[:, 0], e[:, 1])
    line = line[line[:, 1] < y - 1.0]
    order = line[np.argsort(line[:, 0])]
    words = "工業技術研究院"
    for i, letter in enumerate(words):
        x = centre - 4.8 + 9.6 * i / (len(words) - 1)
        g, k = np.interp(x, order[:, 0], order[:, 1]), 0.4
        slope = (np.interp(x + k, order[:, 0], order[:, 1]) - np.interp(x - k, order[:, 0], order[:, 1])) / (2 * k)
        at = H.Placed(m, x, g, 0.0, 180.0 - float(np.degrees(np.arctan(slope))))
        S.letters(at, letter, 0.0, -0.12, 17.35, 1.15, tone("#2f5f9a", 0.85))


def _podium(mesh: Mesh, frame, parts, z: float) -> None:
    """The raised square with its trees in stone beds, and the fan of steps that leads down to the garden."""
    h, shape = next((h, s) for kind, h, s in parts if kind == "podium")
    H.slab(mesh, shape, z - 1.0, z + h, "stone", tone("#a9a7a1"), top="cobble", top_colour=PAVING)
    x, y = frame.to_local(*POSITION)
    nose = np.array([float(x) - 24.5, float(y) - 14.5])
    others = unary_union([s for kind, _, s in parts if kind != "podium"])
    a = np.radians(AXIS)
    ahead, side = np.array([np.sin(a), np.cos(a)]), np.array([np.cos(a), -np.sin(a)])
    n = 28
    fan = Polygon([nose - side * 7 - ahead * 2, nose + side * 7 - ahead * 2, nose + side * 21 + ahead * 26, nose - side * 21 + ahead * 26])
    for i in range(1, n):
        step = H.spot(*nose).buffer(9.2 + 0.36 * (n - i), 20).intersection(fan).difference(unary_union([shape, others.buffer(0.3)]))
        H.slab(mesh, step, z - 0.5, z + h * i / n, "stone", tone("#c5c3bb"))
    for s in (-1, 1):  # green beds in the steps
        for k in range(3):
            c = nose + ahead * (11.0 + 2.9 * k) + side * s * (5.5 + 1.6 * k)
            top = z + h * (1 - (np.hypot(*(c - nose)) - 9.2) / (0.36 * n))
            m = H.Placed(mesh, *c, top, AXIS)
            H.block(m, -2.4, 2.4, -0.7, 0.7, -1.5, 0.35, "stone", tone("#b9b7af"))
            H.block(m, -2.25, 2.25, -0.55, 0.55, 0.35, 0.95, "grass", LEAVES, solid=False)
    top = z + h
    star = Polygon([(np.sin(k * np.pi / 4) * (4.6 if k % 2 == 0 else 1.0), np.cos(k * np.pi / 4) * (4.6 if k % 2 == 0 else 1.0)) for k in range(8)])
    H.flat(mesh, affinity.translate(affinity.rotate(star, -AXIS, origin=(0, 0)), *nose), top + 0.012, "stone", tone("#4d5052"))
    middle = nose - ahead * 24
    for u in (-13.0, 13.0):
        for v in (-6.0, 6.0):
            m = H.Placed(mesh, *(middle + side * u + ahead * v), top, AXIS)
            H.block(m, -3.0, 3.0, -3.0, 3.0, 0.0, 0.5, "stone", tone("#a5a39b"))
            H.block(m, -2.7, 2.7, -2.7, 2.7, 0.5, 0.62, "grass", LAWN)
    rim = shape.exterior.difference(others.buffer(0.8)).difference(fan.buffer(1.0))
    for part in getattr(rim, "geoms", [rim]):
        if part.length > 1.5:
            H.railing(mesh, [(*p, top) for p in np.asarray(part.simplify(0.3).coords)[:, :2]], 1.0, S.STEEL, 2.4, 3)


def _spiral(mesh: Mesh, x: float, y: float, z: float, start: float) -> None:
    """A round stair of concrete from the walk down into the garden."""
    pale = tone("#c5c3bb")
    n = 25
    mesh.lathe((x, y, z - SUNK), [(0.45, 0.0), (0.45, SUNK + 1.0), (0.0, SUNK + 1.0)], "stone", pale, segments=12)
    for i in range(n):
        a = start + np.radians(16) * i
        m = H.Placed(mesh, x, y, z - SUNK * (i + 1) / (n + 1), float(np.degrees(a)))
        H.block(m, -0.42, 0.42, -2.3, -0.3, -0.24, 0.0, "stone", pale, bottom=True)
        H.block(m, -0.36, 0.36, -2.4, -2.28, -0.3, 0.95, "stone", pale, bottom=True)


def _gardens(mesh: Mesh, frame, ground, parts, z: float) -> None:
    x, y = frame.to_local(*POSITION)
    hole, walk = _ellipse(frame), _ellipse(frame, 5.0)
    built = unary_union([s for _, _, s in parts])
    solid = unary_union([s.buffer(-2.8) if kind == "arcade" else s for kind, _, s in parts])
    a = np.radians(AXIS)
    ahead, side = np.array([np.sin(a), np.cos(a)]), np.array([np.cos(a), -np.sin(a)])
    middle = np.array([x + GARDEN[0], y + GARDEN[1]])
    H.slab(mesh, walk.difference(hole), z - 0.35, z + 0.05, "cobble", PAVING, bottom=True)
    H.slab(mesh, _ellipse(frame, 2.6).difference(_ellipse(frame, 2.2)), z - SUNK - 0.5, z - 0.3, "stone", tone("#a5a39b"))
    H.slab(mesh, _ellipse(frame, 0.02).difference(_ellipse(frame, -0.3)), z - 0.75, z + 0.35, "concrete", TILE, bottom=True)
    for p, u, out in _along(_ellipse(frame, 0.6).exterior, 5.2):
        mesh.lathe((*p, z - SUNK), [(0.25, -0.3), (0.25, SUNK - 0.3)], "stone", tone("#a9a7a1"), segments=8)
    rail = [(*p, z + 0.35) for p in np.asarray(_ellipse(frame, -0.15).exterior.simplify(0.2).coords)]
    H.railing(mesh, rail, 0.75, S.STEEL, 3.0, 2)
    for s, start in ((1, 0.0), (-1, np.pi)):
        c = middle + ahead * s * (GARDEN[3] - 3.0) + side * s * 9.0
        _spiral(mesh, *c, z, start - a)
    # Lawns between the walk and the arcades, cut by the ways that lead to it
    ring = built.convex_hull.intersection(H.spot(*middle).buffer(62)).difference(unary_union([built.buffer(2.6), walk.buffer(0.4)]))
    ways = unary_union([LineString([middle - ahead * 80, middle + ahead * 95]).buffer(6.5, cap_style="flat"), LineString([middle - side * 70, middle + side * 70]).buffer(2.4, cap_style="flat")])
    square = built.buffer(3.0).convex_hull.intersection(H.spot(*middle).buffer(75)).union(LineString([middle, middle + ahead * 82]).buffer(9.0, cap_style="flat")).difference(unary_union([solid.buffer(-0.5), walk]))
    S.paving(mesh, ground, square, "cobble", PAVING, 0.03, 4.0)
    lawns = ring.difference(ways).buffer(-0.4).buffer(0.3)
    S.paving(mesh, ground, lawns, "grass", LAWN, 0.07, 4.0)
    for part in H.parts(lawns):
        if part.area > 25:
            line = part.exterior.simplify(0.3)
            for p, u, out in _along(line, 2.0):
                m = H.Placed(mesh, *p, z, float(np.degrees(np.arctan2(*out))))
                H.block(m, -1.02, 1.02, 0.0, 0.18, -0.1, 0.16, "stone", tone("#a5a39b"))
    # Two rows of planters with clipped shrubs on the way in from the north-east
    for s in (-1, 1):
        for k in range(7):
            c = middle + ahead * (GARDEN[3] + 9.0 + 3.4 * k) + side * s * 2.4
            m = H.Placed(mesh, *c, z, AXIS)
            H.block(m, -0.85, 0.85, -0.85, 0.85, -0.2, 0.95, "concrete", tone("#a5a197"))
            m.lathe((0, 0, 0.95), [(0.72, 0.0), (0.98, 0.28), (0.9, 0.65), (0.5, 0.95), (0.0, 1.05)], "grass", LEAVES, segments=9, smooth=True)
    ball = middle - side * 31.5 + ahead * 14.0
    t = np.linspace(-np.pi / 2, np.pi / 2, 11)
    mesh.lathe((*ball, z + 1.2), np.c_[1.15 * np.cos(t), 1.15 * np.sin(t)].tolist(), "gold", tone("#4a3d2a"), segments=20, smooth=True)


def build(frame, ground, features) -> Mesh:
    mesh = Mesh()
    parts = _parts(frame)
    z = _level(frame, ground)
    _wings(mesh, parts, z)
    _slab(mesh, frame, parts, z)
    _podium(mesh, frame, parts, z)
    _gardens(mesh, frame, ground, parts, z)
    return mesh


def trees(frame, features) -> list[dict]:
    """Trees of the sunk garden and of the raised square."""
    x, y = frame.to_local(*POSITION)
    a = np.radians(AXIS)
    ahead, side = np.array([np.sin(a), np.cos(a)]), np.array([np.cos(a), -np.sin(a)])
    middle, nose = np.array([x + GARDEN[0], y + GARDEN[1]], float), np.array([float(x) - 24.5, float(y) - 14.5])
    low = [middle + side * u + ahead * v for u, v in ((-9, 3), (-3, -6), (5, 5), (10, -4), (2, 0))]
    high = [nose - ahead * (24 - v) + side * u for u in (-13, 13) for v in (-6, 6)]
    return [{"species": "broadleaf", "x": float(p[0]), "y": float(p[1]), "height": h} for group, h in ((low, 7.5), (high, 5.0)) for p in group]
