"""The moat of the old city, today a park: low water between river stones, a path on both sides, stone bridges.

The passage below the East Gate comes out on two concrete terraces at its ends. The water lies a little below
them; how deep the channel is under the streets was estimated from photos.
"""

from __future__ import annotations

import numpy as np
from shapely.geometry import LineString, Polygon
from shapely.ops import unary_union

from ..mesh import Mesh
from . import _hsinchu_parts as H
from . import hsinchu_east_gate as gate
from ._hsinchu_parts import tone

NAME = "護城河親水公園"
POSITION = (24.8025, 120.97015)
SOURCES = [
    H.OSM,
    {"source": "Photos in Category:Hsinchu City Moat Park (banks, bridges and planting, looked at only)", "license": "facts only", "credit": "Wikimedia Commons", "url": "https://commons.wikimedia.org/wiki/Category:Hsinchu_City_Moat_Park"},
]
QUAY, BED = 0.85, -0.45  # path above the water, bed below it
REACH = 6.2  # width of the bank that is part of the model
PIT = 2.9  # the terrain is dug wider than the channel, because its cells are two metres wide
COBBLES, PATH, LAWN = tone("#8f8677"), tone("#b9b1a1"), tone("#66803f", 0.42)
ROADS = {"大同橋": (7.0, 2.4), "土城橋": (7.0, 2.0), "成功橋": (9.0, 1.6), "府後橋": (6.0, 1.8), "府院橋": (6.0, 1.6)}
claim = H.Claim()


def _is_bridge(f: dict) -> bool:
    return f["kind"] == "highway" and f["shape"] == "line" and f["tags"].get("bridge") not in (None, "no") and not f["tags"].get("tunnel")


def layout(frame, features) -> dict:
    """The water in three reaches, the terraces at the ends of the passage, and the bridges with their approaches."""
    plan = gate.layout(frame, features)
    spot = np.array([plan["gate"].x, plan["gate"].y])
    out = lambda shape: Polygon(plan["flat"].world(np.c_[np.array(shape.exterior.coords)[:, :2], np.zeros(len(shape.exterior.coords))])[:, :2])
    water = [Polygon(f["points"]).buffer(0) for f in features if f["kind"] == "natural" and f["type"] == "water" and f["shape"] == "area" and "name" not in f["tags"]]
    linked = [w for w in water if w.distance(H.spot(*spot)) < 150 and w.area > 1000]  # both arms that start at the gate
    while True:
        more = [w for w in water if w not in linked and any(w.distance(k) < 1.0 for k in linked) and w.area > 100]
        if not more:
            break
        linked += more
    arms = sorted(linked, key=lambda w: w.distance(H.spot(*spot)))
    near, far = arms[:2], unary_union([w.buffer(0.05) for w in arms[2:]])
    # The terraces: the platforms on the map, the open end of the passage and the steps that lead up beside them
    ring = out(plan["ring"])
    strip = out(plan["strip"]).difference(ring.buffer(0.05))
    decks = [Polygon(f["points"]) for f in features if f["kind"] == "highway" and f["type"] == "pedestrian" and f["shape"] == "area" and f["tags"].get("surface") == "concrete" and min(Polygon(f["points"]).distance(w) for w in near) < 1.0]
    terraces, stairs = [], []
    for deck in decks:
        mouth = min(H.parts(strip), key=lambda p: p.distance(deck))
        terraces.append(max(H.parts(unary_union([deck, mouth]).convex_hull.difference(unary_union([*near, ring]))), key=lambda p: p.area))
        for f in features:
            if f["kind"] == "highway" and f["type"] == "steps" and f["shape"] == "line" and LineString(f["points"]).distance(deck.exterior) < 0.8 and LineString(f["points"]).length < 12:
                a, b = np.asarray(f["points"][0], float), np.asarray(f["points"][-1], float)
                if deck.buffer(0.5).contains(H.spot(*a)) and deck.buffer(0.5).contains(H.spot(*b)):
                    continue
                if deck.distance(H.spot(*a)) > deck.distance(H.spot(*b)):
                    a, b = b, a
                if deck.distance(H.spot(*b)) > 1.5:
                    stairs.append((a, b))
    all_water = unary_union([*near, far])
    roads, walks = [], []
    for f in features:
        if not _is_bridge(f):
            continue
        line = LineString(f["points"])
        if line.distance(all_water) > 4.0:
            continue
        a, b = np.asarray(f["points"][0], float), np.asarray(f["points"][-1], float)
        if f["tags"].get("name") in ROADS:
            u = (b - a) / np.hypot(*(b - a))
            wet = line.intersection(all_water) if line.intersects(all_water) else H.spot(*((a + b) / 2))
            s = [float((np.asarray(c) - a) @ u) for c in (wet.coords if hasattr(wet, "coords") else [c for g in wet.geoms for c in g.coords])]
            roads.append((f["tags"]["name"], a + u * min(0.0, min(s) - 6.5), a + u * max(np.hypot(*(b - a)), max(s) + 6.5)))
        else:
            walks.append(np.asarray(f["points"], float))
    corridor = unary_union([LineString([a, b]).buffer(sum(ROADS[name]) * 0.5 + ROADS[name][1] * 0.5 + 0.5, cap_style="flat") for name, a, b in roads])
    return {"gate": plan, "near": near, "far": far, "water": all_water, "terraces": terraces, "stairs": stairs, "roads": roads, "walks": walks, "corridor": corridor, "ring": ring}


def _levels(ground, plan) -> tuple[float, float]:
    """Heights of the path beside the two arms at the gate and beside the arm further north-west."""
    court = gate.road_level(ground, plan["gate"]) + gate.STEP + gate.COURT
    line = np.array(plan["far"].buffer(13.0).exterior.segmentize(4.0).coords)[:, :2]
    return court + 0.05, min(court - 0.4, float(np.median(ground(line[:, 0], line[:, 1]))) - 1.35)


def site(frame, ground, features) -> list[dict]:
    plan = layout(frame, features)
    claim.set(plan["water"].buffer(7.0))
    high, low = _levels(ground, plan)
    out = lambda shape: [np.array(p.exterior.coords)[:, :2].tolist() for p in H.parts(shape)]
    keep = plan["corridor"].buffer(3.0).union(plan["ring"].buffer(3.0))
    found = []
    for shape, level in ((plan["far"], low), *((w, high) for w in plan["near"])):
        found += [{"ring": ring, "height": level - 0.06, "fade": 3.4} for ring in out(shape.buffer(6.4).difference(keep))]
    for shape, level in ((plan["far"], low), *((w, high) for w in plan["near"])):
        found += [{"ring": ring, "height": level - QUAY + BED - 1.2, "fade": 0.0} for ring in out(shape.buffer(PIT))]
    for terrace in plan["terraces"]:
        found += [{"ring": ring, "height": high - 0.3, "fade": 0.0} for ring in out(terrace.buffer(PIT).difference(plan["ring"]).difference(plan["water"].buffer(PIT)))]
    return found


def replaces(feature: dict) -> bool:
    """The bridges over the water, with their pavements, which the map has as bridges of their own."""
    return claim.shape is not None and _is_bridge(feature) and claim.shape.contains(H.spot(*np.mean(feature["points"], 0)))


def _banks(m: Mesh, shape, level: float, water: float, others, cut) -> None:
    """The lined channel, its water, and the path and lawn along both sides."""
    bed = water + BED
    H.flat(m, shape.buffer(0.3), water, "glass", H.WATER)
    H.slab(m, shape.buffer(0.42).difference(shape).difference(others).difference(cut), bed - 0.4, level + 0.07, "cobble", COBBLES)
    H.slab(m, shape.buffer(2.5).difference(shape.buffer(0.42)).difference(others).difference(cut), level - 0.5, level, "stone", PATH)
    H.slab(m, shape.buffer(REACH).difference(shape.buffer(2.5)).difference(others).difference(cut), level - 0.6, level + 0.03, "grass", LAWN)
    # Loose boulders at the foot of the wall
    dice = np.random.default_rng(int(shape.area))
    line = shape.buffer(-0.25).exterior
    for k in np.arange(0, line.length, 2.4):
        p = line.interpolate(k + dice.uniform(-0.8, 0.8))
        if dice.random() < 0.6 and not others.contains(p):
            r = dice.uniform(0.18, 0.42)
            m.lathe((p.x, p.y, water - 0.15), [(r, 0), (r * 1.05, r * 0.5), (r * 0.6, r * 0.95), (0, r * 1.05)], "stone", COBBLES, segments=6)


def _terrace(m: Mesh, ground, plan, terrace, level: float) -> None:
    """A concrete floor at the mouth of the passage, walls that hold the park around it, steps on both sides."""
    ring, water = plan["ring"], plan["water"]
    runs = []
    for a, b in plan["stairs"]:
        if terrace.distance(H.spot(*a)) > 1.0:
            continue
        u = (b - a) / np.hypot(*(b - a))
        runs.append((a - u * 0.4, b, u))
    foot = unary_union([terrace, *(LineString([a - u * 1.0, b]).buffer(1.35, cap_style="flat") for a, b, u in runs)]).difference(water)
    height = H.shore(ground, foot.union(ring.intersection(foot.buffer(12))), REACH)
    H.slab(m, terrace, level - 0.9, level, "concrete", tone("#bdb8aa"))
    around = foot.buffer(REACH).difference(foot).difference(ring).difference(water.buffer(0.42)).difference(plan["corridor"])
    H.flat(m, around, lambda x, y: np.maximum(height(x, y), level) + 0.02, "grass", LAWN, step=1.5)
    # Retaining walls with a coping and a railing, except towards the water, the passage and the head of the steps
    heads = unary_union([LineString([b - u * 0.1, b + u]).buffer(1.3, cap_style="flat") for a, b, u in runs])
    border = foot.exterior.segmentize(1.5).difference(water.buffer(0.3)).difference(ring.buffer(0.35)).difference(heads)
    for line in getattr(border, "geoms", [border]):
        p = np.array(line.coords)[:, :2]
        if len(p) < 2 or line.length < 0.3:
            continue
        top = np.maximum(height(p[:, 0], p[:, 1]), level) + 0.16
        path = np.c_[p, np.zeros(len(p))]
        H.ribbon(m, path, np.full(len(p), level - 0.9), top, 0.14, "concrete", tone("#a8a398"))
        if (top - level).max() > 0.8:
            H.railing(m, np.c_[p, top], 1.0, tone("#7f8583"), post=1.5, bars=2)
    for a, b, u in runs:
        at, length = H.between(m, a, b)
        high = float(max(height(*b), level + 0.15)) + 0.02
        n = max(1, int(np.ceil((high - level) / 0.17)))
        H.blocks(at, [(length * i / n, length + 0.3, -1.3, 1.3, level - 0.5, level + (high - level) * (i + 1) / n) for i in range(n)], "stone", tone("#a9a294"))
    # Towards the water: a railing on the edge
    edge = terrace.exterior.intersection(water.buffer(0.5))
    for line in getattr(edge, "geoms", [edge]):
        if line.geom_type == "LineString" and line.length > 1:
            H.railing(m, [(x, y, level) for x, y in np.array(line.coords)[:, :2]], 1.05, tone("#9aa09d"), post=1.6, bars=4)
    c = terrace.representative_point()
    for dx in (-2.2, 2.2):
        H.block(m, c.x + dx - 0.8, c.x + dx + 0.8, c.y - 0.2, c.y + 0.2, level, level + 0.42, "painted_metal", tone("#d9a520"))


def _water_steps(m: Mesh, shape, level: float, water: float, cut) -> None:
    """Every fifty metres a few stones lead out of the water."""
    line = shape.exterior
    for k in np.arange(20.0, line.length, 50.0):
        p, q = line.interpolate(k), line.interpolate(k + 0.5)
        if cut.distance(p) < 2.5:
            continue
        a = np.array([p.x, p.y])
        u = np.array([q.x, q.y]) - a
        u /= max(np.hypot(*u), 1e-6)
        n = np.array([-u[1], u[0]])
        if not shape.contains(H.spot(*(a + n))):
            n = -n
        at, _ = H.between(m, a, a + n)
        for i in range(4):
            H.block(at, -0.1, 0.35 * (i + 1), -0.7, 0.7, water + BED - 0.3, level - (i + 0.6) * (level - water - BED) / 4.6, "stone", COBBLES)


def _island(m: Mesh, ground, plan, level: float, water: float) -> None:
    """The round platform in the pond in the north-west, with its small bridges."""
    ends = [w for w in plan["walks"] if len(w) == 2 and 3 < np.hypot(*(w[1] - w[0])) < 8]
    if not ends:
        return
    middle = np.mean([w[np.argmin([np.hypot(*(q - np.mean([v.mean(0) for v in ends], 0))) for q in w])] for w in ends], 0)
    m.lathe((*middle, water + BED), [(3.9, 0.0), (4.0, level - water - BED + 0.15), (4.25, level - water - BED + 0.2), (4.25, level - water - BED + 0.4), (0.0, level - water - BED + 0.4)], "stone", PATH, segments=28, smooth=False)
    t = np.linspace(0, 2 * np.pi, 25)
    gaps = [np.arctan2(*(w[np.argmax(np.hypot(*(w - middle).T))] - middle)[::-1]) for w in ends]
    for a, b in zip(t, t[1:]):
        if min(abs((((a + b) / 2 - g) + np.pi) % (2 * np.pi) - np.pi) for g in gaps) > 0.32:
            H.railing(m, [(middle[0] + 4.0 * np.cos(k), middle[1] + 4.0 * np.sin(k), level + 0.4) for k in (a, b)], 1.0, tone("#7f8583"), post=2.0, bars=3)
    for w in ends:
        a = w[np.argmax(np.hypot(*(w - middle).T))]
        u = (middle - a) / np.hypot(*(middle - a))
        at, length = H.between(m, a - u * 1.5, middle - u * 3.7)
        x = np.linspace(0, length, 7)
        z = np.interp(x, [0, 1.2, length], [level + 0.02, level + 0.18, level + 0.4])
        H.band(at, x, z, -0.9, 0.9, -0.25, 0.0, "concrete", PATH)
        for s in (-0.85, 0.85):
            H.railing(at, np.c_[x[1:], np.full(6, s), z[1:]], 1.0, tone("#7f8583"), post=1.5, bars=3)


def build(frame, ground, features) -> Mesh:
    mesh = Mesh()
    plan = layout(frame, features)
    claim.set(plan["water"].buffer(7.0))
    high, low = _levels_after(ground, plan)
    terraces = unary_union(plan["terraces"])
    cut = terraces.union(plan["ring"])
    far, near = plan["far"], unary_union(plan["near"])
    _banks(mesh, far, low, low - QUAY, near, cut)
    _water_steps(mesh, far, low, low - QUAY, near)
    for arm in plan["near"]:
        _banks(mesh, arm, high, high - QUAY, far.buffer(REACH) if arm.distance(far) < 1 else far, cut)
        _water_steps(mesh, arm, high, high - QUAY, terraces.union(far))
        # The sill where the water falls into the lower reach
        shared = arm.buffer(0.3).intersection(far.buffer(0.3))
        if not shared.is_empty:
            H.slab(mesh, shared.buffer(0.35), low - QUAY + BED - 0.4, high - QUAY + 0.05, "cobble", COBBLES)
            H.slab(mesh, shared.buffer(1.3).intersection(far), low - QUAY - 0.2, low - QUAY + 0.05, "marble", tone("#dfe6e4"), solid=False)
    for terrace in plan["terraces"]:
        _terrace(mesh, ground, plan, terrace, high - 0.05)
    for name, a, b in plan["roads"]:
        road, walk = ROADS[name]
        H.bridge(mesh, ground, a, b, road, walk, name)
        # Abutments, and pillars in the water under the deck
        at, length = H.between(mesh, a, b)
        z = min(float(ground(*a)), float(ground(*b)))
        wet = [k for k in np.linspace(0, length, 60) if plan["water"].contains(H.spot(*at.world([(k, 0, 0)])[0, :2]))]
        if wet:
            half = road / 2 + walk - 0.2
            for x0, x1 in ((0.0, wet[0] - 0.3), (wet[-1] + 0.3, length)):
                H.block(at, x0, x1, -half, half, low - 2.0, z - 0.72, "stone_blocks", COBBLES)
    for walk in plan["walks"]:
        if len(walk) == 2 and np.hypot(*(walk[1] - walk[0])) > 10 and plan["corridor"].buffer(1.5).distance(H.spot(*walk.mean(0))) > 0.5:
            u = (walk[1] - walk[0]) / np.hypot(*(walk[1] - walk[0]))
            H.bridge(mesh, lambda x, y: np.full(np.shape(x), high + 0.25), walk[0] - u, walk[1] + u, 0.0, 1.2, thick=0.35, arch=0.45)
    _island(mesh, ground, plan, low, low - QUAY)
    return mesh


def _levels_after(ground, plan) -> tuple[float, float]:
    """The same two heights, read from the ground that site() has shaped."""
    court = gate.road_level(ground, plan["gate"]) + gate.STEP + gate.COURT
    p = plan["far"].representative_point()
    return court + 0.05, float(ground(np.array([p.x]), np.array([p.y]))[0]) + QUAY - BED + 1.2


def trees(frame, features) -> list[dict]:
    """Camphor and banyan on the slopes, with royal palms on the eastern side."""
    plan = layout(frame, features)
    dice = np.random.default_rng(1827)
    found = []
    keep_out = unary_union([plan["corridor"].buffer(2.0), plan["ring"], *(t.buffer(3.5) for t in plan["terraces"])])
    line = plan["water"].buffer(8.6).exterior if plan["water"].geom_type == "Polygon" else None
    for part in ([line] if line is not None else [p.buffer(8.6).exterior for p in H.parts(plan["water"])]):
        for i, k in enumerate(np.arange(0, part.length, 9.0)):
            p = part.interpolate(k + dice.uniform(-1.5, 1.5))
            if keep_out.contains(p):
                continue
            east = p.x > plan["water"].distance(p) and (i % 3 == 0)
            found.append({"species": "royal_palm" if east else ("banyan" if i % 7 == 3 else "broadleaf"), "x": p.x, "y": p.y, "height": float(dice.uniform(9, 12) if east else dice.uniform(6.5, 9.5))})
    return found
