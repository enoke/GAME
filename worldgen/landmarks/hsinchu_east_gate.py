"""The east gate of Hsinchu, Yingxi Gate of 1827, with the sunken plaza and the passage below the roundabout.

Place, direction and base come from the map. No published heights were found, so they are measured from photos
with the base (12.3 m long on the map) as the scale. The plaza is drawn as it is since its last rebuilding.
"""

from __future__ import annotations

import numpy as np
from shapely.affinity import translate
from shapely.geometry import LineString, Polygon, box
from shapely.ops import unary_union

from ..mesh import Mesh
from . import _hsinchu_parts as H
from ._hsinchu_parts import tone

NAME = "新竹東門城（迎曦門）"
POSITION = (24.80422, 120.97025)
VIEW = ((24.80420, 120.97068), (24.80422, 120.97025))  # from the court, up the steps to the gate
FLOODLIGHT = 0.45
SOURCES = [
    H.OSM,
    {"source": "維基百科：竹塹城（年代、二十四根立柱、重簷歇山、石造城座、迎曦石額）", "license": "facts only", "credit": "Wikipedia contributors", "url": "https://zh.wikipedia.org/wiki/竹塹城"},
    {"source": "Photos of the gate and the plaza (proportions and colours, looked at only)", "license": "facts only", "credit": "Openverse / Flickr", "url": "https://openverse.org/search/?q=hsinchu+east+gate"},
]
# Heights above the threshold of the gate
BASE, CORNICE, EAVE, UPPER, TOP_EAVE, RIDGE = 4.55, 4.95, 7.35, 8.6, 9.7, 11.5
COURT = -3.05  # floor of the sunken plaza and of the passage
STEP = 0.15  # the island above the road
HALF = 4.0  # half the width of the passage
EDGE = 8.0  # from the line of the roundabout on the map to the outer edge of its road
STONE, BRICK, PAVING, SLATE = tone("#c9ae84"), tone("#9c5a44"), tone("#c4beb2"), tone("#6e7174")
LAWN, WALL = (0.070, 0.092, 0.032), tone("#a5a39b")


def _feature(features, name, kind, near, reach=60.0):
    return H.named(features, name, (kind,), near, reach)


def layout(frame, features) -> dict:
    """Outlines in the axes of the gate: x to the north, y negative towards the plaza in the east."""
    spot = np.array(frame.to_local(*POSITION), float)
    gate = H.plot(H.named(features, "竹塹城迎曦門", near=spot)["points"], 90.0)
    flat = gate.placed(Mesh(), 0.0)
    into = lambda points: Polygon(flat.local(*np.asarray(points, float).T)).buffer(0)
    island = into(_feature(features, "東門", "leisure", spot)["points"])
    ring = into(_feature(features, "東門圓環", "highway", spot)["points"])
    half = [(8.3, -2.4), (8.3, -12.0), (9.0, -13.0), (9.5, -24.0), (10.2, -35.0), (8.6, -42.0), (4.8, -46.0), (0.0, -47.5)]
    court = Polygon(half + [(-x, y) for x, y in half[-2::-1]])
    # The passage follows the footway on the map from the northern to the southern moat park.
    way = next(f for f in features if f["kind"] == "highway" and f["shape"] == "line" and f["tags"].get("tunnel") == "yes" and f["type"] == "footway"
               and LineString(f["points"]).length > 60 and np.hypot(*(np.mean(f["points"], 0) - spot)) < 80)
    axis = LineString(flat.local(*np.asarray(way["points"]).T))
    ends = np.array(axis.coords)[[0, -1]]
    north, south = (ends[0], ends[1]) if ends[0][0] > ends[1][0] else (ends[1], ends[0])
    middle = np.array([0.0, -28.5])
    axis = LineString([north, middle + [12.0, 0.0], middle - [12.0, 0.0], south])
    return {"gate": gate, "flat": flat, "island": island, "ring": unary_union([ring.buffer(EDGE), island]), "court": court, "axis": axis, "strip": axis.buffer(HALF, cap_style="flat", join_style="mitre")}


def amend(features) -> None:
    """The map has the roundabout as one line. It is as wide as three lanes and more, so two more lines fill its road."""
    name = "東門圓環"
    if any(f["kind"] == "highway" and f["shape"] == "line" and f["tags"].get("name") == name for f in features):
        return
    for f in [f for f in features if f["kind"] == "highway" and f["shape"] == "area" and f["tags"].get("name") == name]:
        shape = Polygon(f["points"])
        for off in (-6.5, -2.5, 4.0):
            line = np.round(np.array(shape.buffer(off).exterior.coords), 2).tolist()
            features.append({"kind": "highway", "type": f["type"], "shape": "line", "tags": {"highway": f["type"], "name": name, "surface": "asphalt"}, "points": line})


def replaces(feature: dict) -> bool:
    return feature["kind"] == "building" and feature["tags"].get("name") == "竹塹城迎曦門"


def road_level(ground, plan) -> float:
    line = np.array(plan["ring"].exterior.segmentize(3.0).coords)[:, :2]
    p = plan["flat"].world(np.c_[line, np.zeros(len(line))])
    return float(np.median(ground(p[:, 0], p[:, 1])))


def site(frame, ground, features) -> list[dict]:
    """The roundabout is level; the plaza and the passage are dug one cell of the terrain wider than their walls."""
    plan = layout(frame, features)
    road = road_level(ground, plan)
    out = lambda shape: plan["flat"].world(np.c_[np.array(shape.exterior.coords)[:, :2], np.zeros(len(shape.exterior.coords))])[:, :2].tolist()
    pit = unary_union([plan["court"], plan["strip"]]).buffer(2.9, join_style="mitre")
    pit = Polygon(pit.exterior)
    return [{"ring": out(plan["ring"].buffer(1.0)), "height": road, "fade": 22.0}, {"ring": out(pit), "height": road + STEP + COURT - 0.25, "fade": 0.0}]


def _prisms(m, shape, low, high, surface, colour, **options) -> None:
    for part in getattr(shape, "geoms", [shape]):
        if part.geom_type == "Polygon" and part.area > 0.02:
            m.prism(part.exterior.coords, low, high, surface, colour, holes=[r.coords for r in part.interiors], **options)


def _tower(m: H.Placed, width: float, depth: float) -> None:
    """Stone base with the vaulted way through, and the open hall with two roofs on top."""
    w, d = width / 2, depth
    outer, inner, step = H.arch(0, -0.2, 3.2, 3.1), H.arch(0, -0.2, 4.4, 4.1), 2.7
    # The way through is low and narrow on the outer side, wider and higher behind.
    front, back = m, m.side(w, d, 180.0)
    body = lambda: Polygon([(-w, -4.4), (w, -4.4), (w, BASE), (-w, BASE)])
    H.panel(front, body().difference(outer), 0.0, "stone_blocks", STONE)
    rear = body().difference(inner)
    H.panel(back, translate(rear, w, 0), 0.0, "stone_blocks", STONE)
    lining = tone("#8a7a62")
    for shape, y, deep in ((outer, 0.0, step), (inner, step, d - step)):
        line = np.array(shape.exterior.coords)[:, :2]
        p, q = line[:-1], line[1:]
        n = len(p)
        i = np.arange(n)
        at = lambda s, off: np.c_[s[:, 0], np.full(n, y + off), s[:, 1]]
        m.add(np.concatenate([at(p, 0), at(q, 0), at(q, deep), at(p, deep)]), np.concatenate([np.c_[i, i + 2 * n, i + n], np.c_[i, i + 3 * n, i + 2 * n]])[:, ::-1], "stone_blocks", lining)
    H.panel(back, translate(inner.difference(outer), w, 0), d - step, "stone_blocks", lining)
    for x, turn, y in ((w, 270.0, 0.0), (-w, 90.0, d)):
        H.panel(m.side(x, y, turn), box(0, -4.4, d, BASE), 0.0, "stone_blocks", STONE)
    # Voussoirs around both arches
    for face, shape in ((front, outer), (back, translate(inner, w, 0))):
        x0, _, x1, _ = shape.bounds
        H.panel(face, shape.buffer(0.42).difference(shape).intersection(box(x0 - 1, 1.2, x1 + 1, 9)), -0.03, "stone_blocks", tone("#bfa278"), depth=0.03, solid=False)
    H.blocks(m, [(-w - 0.10, w + 0.10, -0.10, d + 0.10, BASE, BASE + 0.16), (-w - 0.22, w + 0.22, -0.22, d + 0.22, BASE + 0.16, CORNICE)], "stone", tone("#ded4bd"), bottom=True)
    # Parapet: brick merlons over the moat, a stone wall on the other three sides
    t = 0.32
    H.blocks(m, [(-w, w, d - t, d, CORNICE, CORNICE + 0.72), (-w, -w + t, 1.0, d - t, CORNICE, CORNICE + 0.72), (w - t, w, 1.0, d - t, CORNICE, CORNICE + 0.72)], "stone", tone("#cfc7b2"))
    H.blocks(m, [(-w - 0.05, w + 0.05, d - t - 0.05, d + 0.05, CORNICE + 0.72, CORNICE + 0.84), (-w - 0.05, -w + t + 0.05, 1.0, d - t, CORNICE + 0.72, CORNICE + 0.84), (w - t - 0.05, w + 0.05, 1.0, d - t, CORNICE + 0.72, CORNICE + 0.84)], "stone", tone("#ded4bd"), bottom=True)
    H.blocks(m, [(-w, w, 0.0, t, CORNICE, CORNICE + 0.12)], "brick", BRICK)
    size, gap = 2.05, (width - 5 * 2.05) / 4
    merlons = [(-w + k * (size + gap), -w + k * (size + gap) + size) for k in range(5)]
    H.blocks(m, [(a, b, 0.0, t, CORNICE + 0.12, CORNICE + 0.58) for a, b in merlons], "brick", BRICK)
    H.blocks(m, [(a - 0.04, b + 0.04, -0.04, t + 0.04, CORNICE + 0.58, CORNICE + 0.66) for a, b in merlons], "brick", tone("#b0705a"), bottom=True)
    H.blocks(m, [((a + b) / 2 - 0.16, (a + b) / 2 + 0.16, -0.012, 0.0, CORNICE + 0.24, CORNICE + 0.42) for a, b in merlons], "brick", tone("#4a2a20"), solid=False)
    # Two rings of twelve columns, tied by beams
    mid = d / 2
    posts = lambda a, b: [(x, mid + y) for x in np.linspace(-a, a, 4) for y in (-b, b)] + [(x, mid + y) for y in (-b / 3, b / 3) for x in (-a, a)]
    out, core = (w - 0.75, mid - 0.75), (4.15, 2.80)
    for x, y in posts(*out):
        H.column(m, x, y, CORNICE, EAVE - CORNICE + 0.25, 0.17, "wood", H.COLUMN, base=H.GRANITE)
    for x, y in posts(*core):
        H.column(m, x, y, CORNICE, UPPER - CORNICE + 0.5, 0.19, "wood", H.COLUMN, base=H.GRANITE)
    frame = lambda a, b, t, low, high: [(-a - t, a + t, mid - b - t, mid - b + t, low, high), (-a - t, a + t, mid + b - t, mid + b + t, low, high), (-a - t, -a + t, mid - b, mid + b, low, high), (a - t, a + t, mid - b, mid + b, low, high)]
    dark = tone("#5a2a20")
    H.blocks(m, frame(*out, 0.09, EAVE - 0.45, EAVE - 0.12) + frame(*out, 0.11, EAVE - 0.02, EAVE + 0.2) + frame(*core, 0.10, EAVE - 0.2, EAVE + 0.15), "wood", dark, bottom=True)
    H.block(m, -core[0], core[0], mid - core[1], mid + core[1], UPPER - 0.55, UPPER - 0.4, "wood", tone("#7a4a36"), bottom=True)
    ties = [(x - 0.07, x + 0.07, mid - out[1], mid + out[1], EAVE - 0.4, EAVE - 0.15) for x in np.linspace(-core[0], core[0], 4)]
    H.blocks(m, ties, "wood", dark, bottom=True)
    # Carved drops below the eaves, in front of every outer column
    drop = tone("#a9c4c4")
    for x, y in posts(*out):
        n = np.array([np.sign(x) if abs(abs(x) - out[0]) < 0.01 else 0, np.sign(y - mid) if abs(abs(y - mid) - out[1]) < 0.01 else 0]) * 0.62
        H.block(m, min(x, x + n[0]) - 0.05, max(x, x + n[0]) + 0.05, min(y, y + n[1]) - 0.05, max(y, y + n[1]) + 0.05, EAVE - 0.02, EAVE + 0.12, "wood", dark, bottom=True, solid=False)
        m.lathe((x + n[0], y + n[1], EAVE - 0.52), [(0.0, 0.0), (0.07, 0.05), (0.13, 0.16), (0.10, 0.26), (0.13, 0.34), (0.06, 0.44), (0.05, 0.56)], "plaster", drop, segments=8, solid=False)
    # Lower roof, upper storey, upper roof
    reach = 1.0
    x0, x1, y0, y1 = -w - reach + 0.05, w + reach - 0.05, -reach + 0.05, d + reach - 0.05
    run = x1 - 4.3
    H.skirt_roof(m, x0, x1, y0, y1, EAVE + 0.02, run, UPPER - EAVE, lift=0.62, reach=3.4)
    a, b = 4.3, mid - (y0 + run)
    white, pane = tone("#e6e2d6"), (0.03, 0.028, 0.026)
    for face, length in ((m.side(-a, mid - b, 0.0), 2 * a), (m.side(a, mid + b, 180.0), 2 * a), (m.side(a, mid - b, 270.0), 2 * b), (m.side(-a, mid + b, 90.0), 2 * b)):
        holes = [H.opening(length / 2, UPPER + 0.42, 0.95, 0.62)] if length > 7 else [H.opening(length / 2, UPPER + 0.42, 0.75, 0.62)]
        H.wall(face, (0, UPPER - 0.35, length, TOP_EAVE + 0.35), holes, "plaster", white, reveal=0.14, bars=(1, 1), frame=dark, pane=pane)
        H.blocks(face, [(k - 0.09, k + 0.09, -0.05, 0.05, UPPER - 0.2, TOP_EAVE + 0.2) for k in np.linspace(0.1, length - 0.1, 4 if length > 7 else 3)], "wood", H.COLUMN, solid=False)
    H.blocks(m, frame(a + 0.62, b + 0.62, 0.07, TOP_EAVE - 0.08, TOP_EAVE + 0.08), "wood", dark, bottom=True)
    for x in (-a, -a / 3, a / 3, a):
        for y in (mid - b, mid + b):
            s = 1 if y > mid else -1
            m.lathe((x, y + s * 0.62, TOP_EAVE - 0.5), [(0.0, 0.0), (0.12, 0.14), (0.09, 0.24), (0.11, 0.32), (0.05, 0.42)], "plaster", drop, segments=8, solid=False)
    H.hip_gable_roof(m, -a - 1.3, a + 1.3, mid - b - 1.3, mid + b + 1.3, TOP_EAVE + 0.02, RIDGE - TOP_EAVE, 1.45, lift=0.55, reach=2.8, crown=0.42, tail=0.62)
    # Name stone over the outer arch, read from right to left, and the tablet beside it
    H.block(m, -1.05, 1.05, -0.05, 0.05, 3.42, 4.30, "stone", tone("#a99a80"), bottom=True, solid=False)
    H.panel(m, box(-1.05, 3.42, 1.05, 4.30).difference(box(-0.95, 3.52, 0.95, 4.20)), -0.08, "stone", tone("#c0ae8c"), depth=0.03, solid=False)
    for letter, x in (("曦", -0.42), ("迎", 0.42)):
        H.sign(m, letter, x, -0.05, 3.60, 0.56, tone("#574a3a"), depth=0.02, surface="stone")
    H.panel(m, H.arch(4.45, 0.0, 1.75, 3.5, 0.45), -0.30, "stone", tone("#8f8a7c"), depth=0.30)
    H.panel(m, H.arch(4.45, 0.45, 1.35, 2.85, 0.35), -0.34, "stone", tone("#7f8c80"), depth=0.04, solid=False)
    H.block(m, 3.4, 5.5, -0.55, 0.0, -0.1, 0.35, "stone", tone("#a39c8c"))


def _plaza(m: H.Placed, plan: dict) -> None:
    """Paving at street level, planted decks, the court below, the passage and the remains of the old bridge."""
    island, court, strip, ring = plan["island"], plan["court"], plan["strip"], plan["ring"]
    steps = box(-8.3, -12.0, 8.3, -2.4)
    under = unary_union([court, strip])
    # Floors
    _prisms(m, under.buffer(0.3), COURT - 0.7, COURT, "concrete", tone("#bdb8aa"))
    H.block(m, -8.9, 8.9, -15.4, -12.2, COURT - 0.2, COURT + 0.012, "stone", SLATE)
    for y in np.arange(-44, -16, 5.6):  # joints between the slabs
        wide = min(9.0, 9.0 * np.sqrt(max(0.0, 1 - ((min(y, -35) + 35) / 12.5) ** 2)))
        H.block(m, -wide, wide, y - 0.02, y + 0.02, COURT - 0.05, COURT + 0.006, "concrete", tone("#8c887c"), solid=False)
    # Steps: seventeen of them in two flights around a landing
    landing = H.stairs(m, -8.3, 8.3, -2.4, -1.15, 0.0, "stone", tone("#b3aa98"), run=0.36, rise=0.165, foot=2.2)
    H.block(m, -8.3, 8.3, landing - 2.2, landing, COURT - 0.2, -1.15, "stone", tone("#c2baa8"))
    H.stairs(m, -8.3, 8.3, landing - 2.2, COURT, -1.15, "stone", tone("#b3aa98"), run=0.36, rise=0.165)
    H.blocks(m, [(-8.3, 8.3, -2.44, -2.36, -0.02, 0.012)], "stone", tone("#e4dcc9"), solid=False)
    # Paving around the gate and along the road, planted decks between them and the court
    path = island.difference(island.buffer(-2.6)).union(island.intersection(box(-40, -2.4, 40, 40)))
    open_air = unary_union([court.buffer(0.4), steps]).difference(box(-40, -2.4, 40, 40))
    gate = box(-plan["gate"].width / 2, 0, plan["gate"].width / 2, plan["gate"].depth)
    _prisms(m, path.difference(open_air).difference(gate), -0.75, 0.0, "stone", PAVING)
    H.block(m, -plan["gate"].width / 2, plan["gate"].width / 2, 0.02, plan["gate"].depth - 0.02, -0.4, 0.0, "stone", tone("#b3aa98"))
    planted = island.buffer(-2.6).difference(open_air).difference(box(-40, -2.4, 40, 40))
    _prisms(m, planted, -0.75, 0.55, "concrete", WALL, top="grass", top_colour=LAWN)
    rim = planted.difference(planted.buffer(-0.3))
    _prisms(m, rim, 0.5, 0.92, "concrete", WALL)
    # Walls of the court, open where the passage crosses it
    shell = court.buffer(0.4, join_style="mitre").difference(court).difference(box(-8.3, -12, 8.3, 0))
    _prisms(m, shell.difference(strip), COURT - 0.5, 0.92, "concrete", WALL)
    _prisms(m, shell.intersection(strip), -0.42, 0.92, "concrete", WALL, bottom=True)
    for s in (-1, 1):  # flat roofs over the mouths of the passage, with a glass parapet
        a, b = sorted((s * 6.3, s * 12.5))
        H.block(m, a, b, -34.0, -23.0, -0.36, 0.02, "concrete", tone("#b7b4ab"), bottom=True)
        for p, q in (((s * 6.35, -33.95), (s * 6.35, -23.05)), ((s * 6.35, -23.05), (s * 10.0, -23.05)), ((s * 6.35, -33.95), (s * 10.0, -33.95))):
            H.railing(m, [(*p, 0.02), (*q, 0.02)], 1.0, tone("#a9adab"), post=1.8, bars=1)
            m.beam((*p, 0.5), (*q, 0.5), 0.02, 0.8, "glass", tone("#9fb4b0"), solid=False)
        for y in (-33.2, -23.8):
            H.block(m, s * 6.7 - 0.12, s * 6.7 + 0.12, y - 0.12, y + 0.12, COURT, -0.36, "painted_metal", tone("#565a5c"))
        # A slim mast with two spotlights
        x = s * 5.6
        mast = tone("#d2502c", 0.9)
        m.lathe((x, -22.2, COURT), [(0.10, 0.0), (0.08, 7.6)], "painted_metal", mast, segments=8)
        for z in (6.7, 7.4):
            m.beam((x, -22.2, COURT + z), (x + 0.1 * s, -21.6, COURT + z - 0.25), 0.2, 0.2, "painted_metal", mast, solid=False)
            H.block(m, x + 0.1 * s - 0.08, x + 0.1 * s + 0.08, -21.62, -21.56, COURT + z - 0.34, COURT + z - 0.18, "lamp", tone("#fff0d0", 1.0), bottom=True, solid=False)
    # The passage below the road
    tube = strip.intersection(ring).difference(court.buffer(0.4))
    sides = strip.buffer(0.45, cap_style="flat", join_style="mitre").difference(strip).difference(court.buffer(0.4)).intersection(ring)
    _prisms(m, sides, COURT - 0.5, -0.40, "concrete", tone("#9a978e"))
    _prisms(m, unary_union([tube, sides]), -0.42, -STEP - 0.05, "concrete", tone("#a7a49b"), bottom=True)
    for part in getattr(tube, "geoms", [tube]):
        line = plan["axis"].intersection(part)
        for k in np.arange(2.0, line.length, 4.0):
            q = line.interpolate(k)
            H.block(m, q.x - 0.9, q.x + 0.9, q.y - 0.12, q.y + 0.12, -0.47, -0.42, "lamp", tone("#ffe2b0", 0.8), bottom=True, solid=False)
    # The road runs over it on a slab, level with the asphalt around it
    deck = plan["axis"].buffer(HALF + 6.4, cap_style="flat").intersection(ring.difference(island))
    _prisms(m, deck, -0.6, -STEP + 0.025, "asphalt", (0.075, 0.075, 0.078))
    _curbs(m, plan)
    _remains(m)


def _curbs(m: H.Placed, plan: dict) -> None:
    """Lane marks on the roundabout, stone seats and chains along the edge of the island."""
    island = plan["island"]
    z = -STEP + 0.04
    for off in (4.2, 7.8):
        line = island.buffer(off).exterior
        for k in np.arange(0, line.length - 4, 8.0):
            p, q = line.interpolate(k), line.interpolate(k + 3.0)
            _strip(m, (p.x, p.y), (q.x, q.y), 0.06, z, tone("#e8e8e4"))
    for off, shade in ((0.45, tone("#c23a2c")),):  # no stopping
        line = np.array(island.buffer(off).exterior.segmentize(1.5).coords)[:, :2]
        for p, q in zip(line, line[1:]):
            _strip(m, p, q, 0.05, z, shade)
    edge = island.buffer(-0.7).exterior
    seats = []
    for k in np.arange(0, edge.length, 4.6):
        p, q = edge.interpolate(k), edge.interpolate(k + 1.5)
        if min(p.y, q.y) > 1.0 or abs(p.x) > 12:
            seats.append((np.array([p.x, p.y]), np.array([q.x, q.y])))
    for p, q in seats:
        m.beam((*p, 0.22), (*q, 0.22), 0.5, 0.44, "stone", tone("#cfc5b2"))
    for (_, a), (b, _) in zip(seats, seats[1:]):
        if 0.5 < np.hypot(*(b - a)) < 5:
            middle = (a + b) / 2
            for p, q in ((a, middle), (b, middle)):
                m.beam((*p, 0.42), (*q, 0.24), 0.03, 0.03, "painted_metal", H.DARK, solid=False)


def _strip(m, p, q, half: float, z: float, colour) -> None:
    p, q = np.asarray(p, float), np.asarray(q, float)
    n = np.array([-(q - p)[1], (q - p)[0]]) / max(np.hypot(*(q - p)), 1e-6) * half
    m.quad((*(p - n), z), (*(q - n), z), (*(q + n), z), (*(p + n), z), "painted_metal", colour, solid=False)


def _remains(m: H.Placed) -> None:
    """Broken masonry of the old bridge in the middle of the court, and a stump of an arch below each roof."""
    dice = np.random.default_rng(1827)
    H.block(m, -4.9, 4.9, -43.0, -34.4, COURT - 0.1, COURT + 0.16, "concrete", tone("#8f8c83"))
    rows = []
    for level, (half, deep, top) in enumerate(((3.9, 3.1, 0.85), (3.4, 2.6, 1.55), (2.6, 1.9, 2.2))):
        low = COURT + (0.1 if level == 0 else (0.75, 1.4)[level - 1])
        for x in np.arange(-half, half, 0.95):
            for y in np.arange(-deep, deep, 1.05):
                if level == 2 and dice.random() < 0.3:
                    continue
                w, d = dice.uniform(0.9, 1.25), dice.uniform(0.95, 1.3)
                rows.append((x, x + w, -38.7 + y, -38.7 + y + d, low, COURT + top + dice.uniform(-0.16, 0.12)))
    H.blocks(m, rows[::2], "stone_blocks", tone("#a59a86"))
    H.blocks(m, rows[1::2], "concrete", tone("#8d8576"))
    for s in (-1, 1):
        side = m.side(s * 7.2, -30.5 if s > 0 else -26.5, 270.0 if s > 0 else 90.0)
        shape = Polygon([(-2.6, COURT), (2.6, COURT), (2.6, COURT + 1.5), (1.9, COURT + 2.25), (0.4, COURT + 2.4), (-1.2, COURT + 2.2), (-2.3, COURT + 1.6)]).difference(H.arch(0.2, COURT - 0.1, 2.4, 1.75))
        H.panel(side, shape, 0.0, "stone_blocks", tone("#9d927e"), depth=0.9, back=True)


def build(frame, ground, features) -> Mesh:
    mesh = Mesh()
    plan = layout(frame, features)
    floor = road_level(ground, plan) + STEP
    m = plan["gate"].placed(mesh, floor)
    _tower(m, plan["gate"].width, plan["gate"].depth)
    _plaza(m, plan)
    return mesh


def trees(frame, features) -> list[dict]:
    """Two rows of small-leaved terminalia on the decks north and south of the court."""
    plan = layout(frame, features)
    result = []
    for x, y in [(s * a, b) for s in (-1, 1) for a, b in ((12.2, -8.0), (12.6, -15.0), (13.2, -38.5), (10.6, -44.0), (6.5, -49.0))]:
        if plan["island"].buffer(-2.8).contains(H.spot(x, y)):
            p = plan["flat"].world([(x, y, 0.0)])[0]
            result.append({"species": "broadleaf", "x": p[0], "y": p[1], "height": 6.5})
    return result
