"""The cultural centre of Hsinchu County in Zhubei: the round performance hall behind its ring of columns, library, art gallery and county archive in red brick."""

from __future__ import annotations

import numpy as np
from shapely.geometry import Point, Polygon, box
from shapely.ops import unary_union

from ..mesh import Mesh
from . import _county_north as N
from . import _hsinchu_parts as H
from ._hsinchu_parts import tone

NAME = "新竹縣政府文化局"
POSITION = (24.82990, 121.01250)
REACH = 150.0
VIEW = ((24.82985, 121.01165), (24.83003, 121.01225))
SOURCES = [
    H.OSM, N.SURVEY,
    N.photos("Cultural Affairs Bureau of Hsinchu County Government", "facades and gates"),
]
KEY = "county_cultural_centre"
THEATRE, GALLERY, ARCHIVE, LIBRARY = "演藝廳", "美術館", "史料文獻館", "圖書館"
BRICK, GREY, DARK_TILE, GREEN = tone("#98604e"), tone("#aaa79d"), tone("#45423f"), tone("#2f6f62")
AXIS = 240.0  # the way the theatre, the library gate and the plaza look
PARTS = [(-55, -1), (-46, 8), (-85, -10)]  # unnamed areas of the map around the theatre: stairs, forecourt, ring of the open stage
replaces = N.marked(KEY)


def amend(features: list[dict]) -> None:
    """Library and gallery are common names, so everything hangs on the archive, whose name occurs once."""
    archive = N.find(features, ARCHIVE)
    if archive is None:
        return
    here = N.middle(archive)
    archive["tags"]["landmark"] = KEY
    for f in features:
        if f["kind"] == "building" and f["shape"] == "area" and f["tags"].get("name") in (THEATRE, GALLERY, LIBRARY) and np.hypot(*(N.middle(f) - here)) < 170:
            f["tags"]["landmark"] = KEY
    N.mark(features, KEY, here, [(x - 50.0, y - 57.0) for x, y in PARTS])


def _read(frame, features) -> dict:
    near = frame.to_local(*POSITION)
    return {name: N.shape_of(N.find(features, name, near=near, reach=170)) for name in (THEATRE, GALLERY, ARCHIVE, LIBRARY)}


def site(frame, ground, features) -> list[dict]:
    return [H.level(ground, np.array(_read(frame, features)[THEATRE].exterior.coords), 8.0)]


def _theatre(mesh: Mesh, ground, shape: Polygon) -> tuple[np.ndarray, float]:
    """A drum with a wide flat eave: concrete base, a ring of green glass, a band of brick; the stage tower stands behind."""
    floor, low = N.ground_under(ground, shape)
    ring = np.asarray(shape.exterior.coords)[:, :2]
    c = np.array(shape.centroid.coords[0])
    u = np.array([np.sin(np.radians(AXIS)), np.cos(np.radians(AXIS))])
    N.volume(mesh, shape, floor, low, floor + 3.6, "concrete", GREY, rim=0)
    N.volume(mesh, shape.buffer(-0.5), floor, floor + 3.6, floor + 6.0, "glass", tone("#3f6f66", 0.5), rim=0)
    p = np.asarray(shape.buffer(-0.45).exterior.segmentize(1.6).coords)[:, :2]
    N.bars(mesh, np.c_[p, np.full(len(p), floor + 3.6)], np.c_[p, np.full(len(p), floor + 6.0)], 0.12, 0.12, "painted_metal", GREEN, solid=False)
    N.volume(mesh, shape, floor, floor + 6.0, floor + 6.9, "concrete", GREY, rim=0)
    H.slab(mesh, shape.buffer(-0.1), floor + 6.0, floor + 6.05, "concrete", GREY, bottom=True)
    N.volume(mesh, shape.buffer(-0.2), floor, floor + 6.9, floor + 9.2, "brick", N.BRICK, rim=0)
    drum = shape.buffer(6).buffer(-4.0)  # the eave runs in one soft line
    H.slab(mesh, drum, floor + 9.2, floor + 9.55, "concrete", tone("#c1beb2"), bottom=True)
    H.slab(mesh, drum.buffer(0.15), floor + 9.55, floor + 10.0, "roof_metal", DARK_TILE)
    # Stage tower: the part of the hall away from the street
    v = np.array([-u[1], u[0]])
    away = ((ring - c) @ -u).max()
    tower = Polygon([c - u * (away - 24) + v * 11, c - u * (away - 24) - v * 11, c - u * (away - 5) - v * 11, c - u * (away - 5) + v * 11])
    N.volume(mesh, tower.intersection(shape), floor, floor + 9.9, floor + 17.5, "concrete", tone("#cdc3ae"), rim=0.4)
    return c, floor


def _stairs(mesh: Mesh, ground, theatre: Polygon, floor: float) -> None:
    """The broad open stairs to the foyer, with four rough posts of concrete that carry nothing."""
    c = np.array(theatre.centroid.coords[0])
    at = H.Placed(mesh, *c, floor, AXIS)
    ring = at.local(*np.asarray(theatre.exterior.coords)[:, :2].T)
    wall = ring[:, 1].min()
    front = wall - 2.2  # the last step ends before the drum
    out = at.world([(0, front - 9.0, 0)])[0]
    low = float(ground(*out[:2])) - floor
    H.stairs(at, -7.0, 7.0, front + 1.6, low, 3.6, "stone", tone("#9a968c"), run=0.34)
    H.blocks(at, [(-7.0, 7.0, front + 1.5, wall + 7.0, 0.0, 3.6)], "stone", tone("#9a968c"))
    for s in (-1, 1):
        x = s * 7.4
        at.beam((x, front - 6.5, low + 0.7), (x, front + 1.6, 4.0), 0.7, 1.6, "brick", N.BRICK)
        for y, top in ((front - 6.0, 6.4), (front - 0.5, 7.6)):
            H.blocks(at, [(x - s * 1.2 - 0.45, x - s * 1.2 + 0.45, y - 0.3, y + 0.3, low - 0.8, top)], "concrete", tone("#b7b2a3"))
    H.railing(at, [(0.0, front - 6.2, low + 0.1), (0.0, front + 1.4, 3.6)], 1.0, tone("#c9cdce"))
    for q in (-3.0, 0.0, 3.0):
        H.panel(at, H.opening(q, 3.62, 2.2, 2.3), wall + 0.42, "glass", H.PANE, solid=False)
    H.block(at, -8.0, 8.0, front - 0.6, wall + 6.0, 6.2, 6.5, "roof_metal", DARK_TILE, bottom=True)
    H.plaque(at, "演藝廳", 0.0, front - 0.66, 5.0, 2.6, 0.95, 0.6, ground=tone("#8f2a1c"), ink=tone("#e6cf9a"))


def _ring(mesh: Mesh, ground, shape: Polygon) -> None:
    """The half round colonnade about the open stage: a concrete band on square posts."""
    floor = N.ground_under(ground, shape)[0]
    H.slab(mesh, shape, floor + 3.3, floor + 3.9, "concrete", GREY, bottom=True)
    line = np.asarray(shape.buffer(-1.0).exterior.segmentize(3.6).coords if not shape.buffer(-1.0).is_empty else shape.exterior.segmentize(3.6).coords)[:, :2]
    placed = []
    for p in line:
        if all(np.hypot(*(p - q)) > 3.2 for q in placed):
            placed.append(p)
            z = float(ground(*p))
            mesh.box((*p, z - 0.8), (0.5, 0.5, floor + 3.4 - z + 0.8), "concrete", GREY, heading=30)


def _brick_house(mesh: Mesh, ground, shape: Polygon, high: float, tiled: bool = True) -> float:
    """Two or three floors of brick under a grey cornice; dark roofs lie behind it."""
    floor, low = N.ground_under(ground, shape)
    N.volume(mesh, shape, floor, low, floor + high - 1.9, "facade", BRICK, rim=0, storey=3.9)
    N.volume(mesh, shape.buffer(0.1), floor, floor + high - 1.9, floor + high - 0.6, "concrete", GREY, rim=0.3)
    if tiled:
        core = shape.buffer(-5.0, join_style="mitre")
        for part in H.parts(core):
            box_ = np.array(part.minimum_rotated_rectangle.exterior.coords)[:4]
            plan = H.plot(box_, AXIS)
            if min(plan.width, plan.depth) > 5:
                H.plain_roof(plan.placed(mesh, floor + high - 0.6), -plan.width / 2, plan.width / 2, 0.0, plan.depth, 0.35, min(plan.width, plan.depth) * 0.16, colour=DARK_TILE)
    return floor


def _gate(mesh: Mesh, ground, spot, heading: float, words: str, board, ink, wall: float = 12.0) -> None:
    """A white gate house with a dark tiled roof in a brick wall, the board above its door."""
    z = float(ground(*spot)) + 0.1
    m = H.Placed(mesh, *spot, z, heading)
    door = H.opening(0.0, 0.0, 2.0, 2.7)
    H.wall(m, (-2.2, -0.8, 2.2, 4.2), [door], "plaster", N.WHITE, y=0.0, reveal=0.5, filled=False)
    H.wall(H.Placed(m, 0, 3.0, 0, 0.0), (-2.2, -0.8, 2.2, 4.2), [door], "plaster", N.WHITE, reveal=0.5, filled=False)
    H.blocks(m, [(-2.2, -1.6, 0.0, 3.0, -0.8, 4.2), (1.6, 2.2, 0.0, 3.0, -0.8, 4.2), (-2.2, 2.2, 0.4, 2.6, 2.95, 3.1)], "plaster", N.WHITE, bottom=True)
    H.plain_roof(m, -3.1, 3.1, -0.9, 3.9, 4.35, 1.7, hip=0.0, colour=DARK_TILE)
    gable = Polygon([(-0.9, 4.2), (3.9, 4.2), (1.5, 5.95)])
    for x, turn in ((2.2, 270.0), (-2.2, 90.0)):
        side = m.side(x, 0.0 if turn == 270 else 3.0, turn)
        H.panel(side, gable if turn == 270 else Polygon([(3.0 - a, b) for a, b in gable.exterior.coords]), 0.0, "plaster", N.WHITE, solid=False)
    H.plaque(m, words, 0.0, -0.05, 3.0, 2.3, 0.78, 0.5, ground=board, ink=ink)
    H.blocks(m, [(-2.2 - wall, -2.2, 1.0, 1.3, -0.8, 2.9), (2.2, 2.2 + wall * 0.4, 1.0, 1.3, -0.8, 2.9)], "brick", N.BRICK)
    H.blocks(m, [(-2.2 - wall, -2.2, 0.9, 1.4, 2.9, 3.05), (2.2, 2.2 + wall * 0.4, 0.9, 1.4, 2.9, 3.05)], "roof_tiles", DARK_TILE, bottom=True)


def build(frame, ground, features) -> Mesh:
    mesh = Mesh()
    shapes = _read(frame, features)
    c, floor = _theatre(mesh, ground, shapes[THEATRE])
    _stairs(mesh, ground, shapes[THEATRE], floor)
    for name, high in ((GALLERY, 13.0), (ARCHIVE, 13.0), (LIBRARY, 14.0)):  # heights of the national survey
        _brick_house(mesh, ground, shapes[name], high)
    # The round reading room at the southern end of the library
    ring = shapes[LIBRARY]
    south = min(ring.exterior.coords, key=lambda p: p[1])
    drum = Point(south[0] + 0.8, south[1] + 8.8).buffer(8.4, quad_segs=6)
    dfloor, dlow = N.ground_under(ground, drum)
    N.volume(mesh, drum, dfloor, dlow, dfloor + 6.4, "facade", BRICK, storey=3.4)
    N.spire(mesh, *drum.centroid.coords[0], dfloor + 6.8, 9.4, 2.6, 12, DARK_TILE, 0.6)
    marked = [N.shape_of(f) for f in features if replaces(f) and not f["tags"].get("name")]
    here = np.array(frame.to_local(*POSITION))
    for shape in marked:
        if shape.area / shape.length < 3.5 and shape.length > 120:
            _ring(mesh, ground, shape)
    for (x, y), turn, words, board, ink in (((-9.0, -45.0), AXIS, "圖書館", tone("#24407a"), tone("#e6cf7a")), ((-57.0, 39.0), 200.0, "美術館", tone("#8a7440"), tone("#e9dfc0")), ((28.0, 62.0), AXIS, "縣史館", tone("#6d4a22"), tone("#d9b860"))):
        _gate(mesh, ground, here + (x, y), turn, words, board, ink, 7.0)
    yard = unary_union([Point(*(here + (-62, -8))).buffer(17), Polygon([here + p for p in ((-40, -22), (-22, -12), (-26, 0), (-48, 24), (-58, 14))])])
    solid = unary_union([*shapes.values(), *[s for s in marked if s.area / s.length < 3.5]])
    N.pave(mesh, ground, yard.difference(solid.buffer(0.2)), tone("#9d978c"))
    return mesh


def trees(frame, features) -> list[dict]:
    here = np.array(frame.to_local(*POSITION))
    spots = [(-30, -30), (-24, -40), (-38, -36), (-70, 40), (-76, 28), (-44, 34), (12, 24), (22, 34), (5, 40), (60, 10), (66, 0), (-95, -20), (-90, -36), (-76, -44)]
    return [{"species": "broadleaf", "x": float(here[0] + x), "y": float(here[1] + y), "height": 8.0} for x, y in spots]
