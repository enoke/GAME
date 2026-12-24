"""The Moscow Kremlin with its wall, twenty towers, cathedrals and palaces, and the buildings of Red Square.

Outlines, positions and the heights of buildings come from a copy of the OpenStreetMap data in plan.json,
so the model does not depend on a busy map server. The towers follow published heights.
"""

from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path

import numpy as np
from shapely import STRtree
from shapely.geometry import Point, Polygon
from shapely.ops import unary_union

from . import cathedrals, facades, parts, towers, wall
from . import shapes as S

NAME = "克里姆林宮與紅場"
POSITION = (55.7520, 37.6175)
VIEW = ((55.7541, 37.6206), (55.7525, 37.6231))  # on Red Square, towards Saint Basil's
FLOODLIGHT = 0.5
SOURCES = [
    {"source": "Moscow Kremlin and Red Square: outlines, building parts, heights and roof shapes", "license": "ODbL 1.0", "credit": "OpenStreetMap contributors", "url": "https://www.openstreetmap.org/relation/1360641"},
    {"source": "Heights of the towers (table)", "license": "CC BY-SA 4.0", "credit": "Wikipedia contributors", "url": "https://ru.wikipedia.org/wiki/Башни_Московского_Кремля"},
    {"source": "Moscow Kremlin Wall: length, height, thickness, merlons", "license": "CC BY-SA 4.0", "credit": "Wikipedia contributors", "url": "https://en.wikipedia.org/wiki/Moscow_Kremlin_Wall"},
    {"source": "Spasskaya Tower: clock dial, hands and star", "license": "CC BY-SA 4.0", "credit": "Wikipedia contributors", "url": "https://ru.wikipedia.org/wiki/Спасская_башня"},
    {"source": "Ivan the Great Bell Tower: height", "license": "CC BY-SA 4.0", "credit": "Wikipedia contributors", "url": "https://ru.wikipedia.org/wiki/Колокольня_Ивана_Великого"},
    {"source": "Saint Basil's Cathedral: height", "license": "CC BY-SA 4.0", "credit": "Wikipedia contributors", "url": "https://ru.wikipedia.org/wiki/Храм_Василия_Блаженного"},
]
# Gates with a way through: outward direction in degrees from east, middle of the tower, level ground in front and behind.
GATES = {"spasskaya": (47.4, (242.15, 56.95), 24.0, 16.0), "nikolskaya": (45.4, (16.6, 277.1), 25.0, 15.0), "troitskaya": (163.8, (-181.75, 29.95), 20.5, 18.0), "borovitskaya": (210.6, (-314.9, -338.3), 14.0, 14.0)}
# The square between the cathedrals is level, which a height model with 30 m steps does not show.
SQUARE = [(-62, -92), (55, -92), (62, -155), (40, -222), (-20, -240), (-55, -235), (-30, -180), (-55, -140)]
DEFAULTS = {"Grand Kremlin Palace": 14.0, "Assumption Cathedral": 20.0, "Patriarch's Palace": 12.0}


@lru_cache(1)
def plan() -> dict:
    data = json.loads((Path(__file__).parent / "plan.json").read_text("utf-8"))
    houses = [(h, Polygon(h["ring"]).buffer(0)) for h in data["houses"]]
    houses.sort(key=lambda h: h[1].area)
    tree = STRtree([s.buffer(1.0) for _, s in houses])
    data["groups"] = {h["id"]: [] for h, _ in houses}
    for q in data["parts"]:
        spot = Polygon(q["ring"]).buffer(0).representative_point()
        inside = sorted(i for i in tree.query(spot) if houses[i][1].buffer(1.0).contains(spot))
        if inside:
            data["groups"][houses[inside[0]][0]["id"]].append(q)
    data["shapes"] = {h["id"]: (h, s) for h, s in houses}
    return data


@lru_cache(1)
def covered():
    """Everything on the map that this model stands in for."""
    p = plan()
    shapes = [Polygon(p["outline"]).buffer(1.5), *(s.buffer(1.0) for _, s in p["shapes"].values()), *(Polygon(r).buffer(1.5) for r in p["towers"].values()), *(Polygon(w["ring"]).buffer(1.5) for w in p["walls"]), BRIDGE.buffer(3)]
    area = unary_union(shapes)
    from shapely import prepare
    prepare(area)
    return area


BRIDGE = Polygon([(-287.4, 51.5), (-203.1, 30.9), (-200.5, 40.7), (-284.8, 61.3)])
_offset: tuple | None = None


def replaces(feature: dict) -> bool:
    """Buildings and walls inside the fortress and those around Red Square. The positions need the frame of the scene, see site()."""
    bridge = feature.get("kind") == "highway" and "bridge" in feature.get("tags", {})  # the one at the Trinity gate is modelled
    if not bridge and feature.get("kind") not in ("building", "building:part", "wall", "barrier") or _offset is None:
        return False
    points = np.asarray(feature.get("points", ()), float).reshape(-1, 2)
    if not len(points):
        return False
    middle = Polygon(points).buffer(0).representative_point() if feature.get("shape") == "area" and len(points) > 3 else Point(points.mean(0))
    return covered().contains(Point(middle.x - _offset[0], middle.y - _offset[1]))


def _way(name: str) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Outer end, inner end and sideways direction of the way through a gate."""
    facing, middle, ahead, behind = GATES[name]
    n = np.array([np.cos(np.radians(facing)), np.sin(np.radians(facing))])
    return np.asarray(middle) + n * ahead, np.asarray(middle) - n * behind, np.array([-n[1], n[0]])


def _strip(a, b, side, half: float) -> np.ndarray:
    return np.array([a - side * half, b - side * half, b + side * half, a + side * half])


def site(frame, ground, features) -> list[dict]:
    """Level ground under the gates and between the cathedrals, and the dip that the Trinity bridge crosses."""
    global _offset
    _offset = tuple(float(v) for v in frame.to_local(*POSITION))
    at = lambda x, y: np.asarray(ground(np.asarray(x) + _offset[0], np.asarray(y) + _offset[1]), float)
    move = lambda ring: (np.asarray(ring) + _offset).tolist()
    result = []
    x, y = np.meshgrid(np.linspace(-10, 12, 8), np.linspace(-180, -130, 12))
    result.append({"ring": move(SQUARE), "height": float(np.median(at(x, y))), "fade": 22.0})
    levels = {}
    for name in GATES:
        outer, inner, side = _way(name)
        line = np.linspace(outer, inner, 12)
        levels[name] = float(np.median(at(*line.T)))
        if name == "troitskaya":  # its outer end is the bridge
            levels[name] = float(np.median(at(*np.linspace(inner, (inner + outer) / 2, 8).T)))
    ends = np.array([BRIDGE.exterior.coords[0], BRIDGE.exterior.coords[3]]).mean(0), np.array([BRIDGE.exterior.coords[1], BRIDGE.exterior.coords[2]]).mean(0)
    u = (ends[1] - ends[0]) / np.linalg.norm(ends[1] - ends[0])
    dip = _strip(ends[0] + u * 16, ends[1] - u * 14, np.array([-u[1], u[0]]), 32)
    result.append({"ring": move(dip), "height": float(np.median(at(*dip.T))) - 4.5, "fade": 13.0})
    ring = np.asarray(plan()["towers"]["kutafya"])
    result.append({"ring": move(ring), "height": float(np.median(at(*ring.T))), "fade": 7.0})
    for name in GATES:
        outer, inner, side = _way(name)
        result.append({"ring": move(_strip(outer, inner, side, 5.0)), "height": levels[name], "fade": 9.0})
    return result


def _bridge(m, ground, start: float, end: float) -> None:
    """The Trinity bridge on nine arches, with merlons along both sides."""
    corners = np.asarray(BRIDGE.exterior.coords)[:4]
    a, b = corners[0], corners[1]
    length, width = float(np.linalg.norm(b - a)), float(np.linalg.norm(corners[3] - a))
    low = float(np.min(ground(*np.linspace(corners[:2].mean(0) * 0 + a, b, 12).T))) - 1.5
    level = lambda s: start + (end - start) * s / length
    holes = []
    for s in S.spread(length, 9, 4.0):
        top = level(s) - 1.5 - low
        if top > 2.5:
            holes.append(S.arch(s, 0.05, 6.2, top, 10))
    shape = Polygon([(0, 0), (length, 0), (length, end - low), (0, start - low)], [h.exterior.coords[::-1] for h in holes])
    S.panel(m, a, b, low, shape, width, "brick", S.BRICK)
    lift = 0.03
    m.quad((*a, start + lift), (*b, end + lift), (*corners[2], end + lift), (*corners[3], start + lift), "cobble", (0.20, 0.19, 0.18))
    for p, q, zp, zq in ((a, b, start, end), (corners[2], corners[3], end, start)):
        run = float(np.linalg.norm(q - p))
        S.panel(m, p, q, min(zp, zq) - 0.6, Polygon([(0, 0), (run, 0), (run, zq - min(zp, zq) + 1.4), (0, zp - min(zp, zq) + 1.4)]), 0.6, "brick", S.BRICK, edge=("stone", S.WHITE), out=0.12)
        S.merlons(m, np.array([p, q]), np.array([zp + 0.8, zq + 0.8]), 1.2, 1.5, 0.5, 0.7, out=0.1)


def _house(m, house: dict, shape: Polygon, found: list[dict], ground, detail: bool) -> None:
    name = house["name"]
    ring = np.asarray(shape.segmentize(8.0).exterior.coords)[:, :2]
    heights = ground(*ring.T)
    floor, foot = float(np.median(heights)), float(heights.min()) - 1.5
    style = dict(parts.STYLES.get(name, parts.PLAIN))
    style["height"] = DEFAULTS.get(name)
    style.pop("facade", None)
    standing = sum(Polygon(q["ring"]).area for q in found if parts.number(q.get("min_height")) in (None, 0.0) or parts.number(q.get("min_height")) < 1)
    if standing < 0.55 * shape.area:
        size = house.get("height") or (parts.number(house.get("levels")) or 0) * 4.2 or (4.0 if shape.area < 150 else 8.0 if shape.area < 700 else 12.0)
        found = [*found, {**house, "height": str(size), "min_height": None}]
    whole = found
    if name == "Saint Basil's Cathedral":
        found = [q for q in found if not cathedrals.on_dome(q)]
        for i, q in enumerate(found):
            low, high = parts.number(q.get("min_height")) or 0, parts.number(q.get("height")) or 0
            if len(q["ring"]) >= 6 and 0 < high - low <= 1.25 and not q.get("roof_shape"):
                found[i] = {**q, "colour": "white", "roof_colour": "white"}
        cathedrals.saint_basil(m, floor)
        lower = [q for q in found if (parts.number(q.get("min_height")) or 0) < 1 and (parts.number(q.get("height")) or 0) <= 16]
        if detail:
            facades.rows(m, lower, floor, facades.ROWS[name], 8.0, foot)
    elif name == "Ivan the Great Bell Tower":
        cathedrals.ivan(m, house["ring"], floor, foot)
        found = [q for q in found if not cathedrals.replaced_by_bells(q)]
        whole = []
    elif name == "Assumption Belfry":
        found = whole = [q for q in found if not cathedrals.replaced_by_bells(q)]
        cathedrals.belfry(m, floor)
        cathedrals.bells(m, floor)
    elif name == "Cathedral of the Archangel":
        found = whole = [q for q in found if not cathedrals.on_drum(q, cathedrals.ARCHANGEL)]
        cathedrals.five_domes(m, floor, cathedrals.ARCHANGEL)
    elif name == "Assumption Cathedral":
        found = whole = [q for q in found if not cathedrals.on_drum(q, cathedrals.DORMITION)]
        cathedrals.five_domes(m, floor, cathedrals.DORMITION)
        cathedrals.dormition(m, house["ring"], floor)
    elif name == "Grand Kremlin Palace":
        found = whole = [q for q in found if not facades.on_crown(q)]
        facades.palace_crown(m, floor)
    elif name == "Vladimir Lenin's Mausoleum":
        cathedrals.lenin(m, floor)
    for q in found:
        parts.part(m, q, floor, foot, style)
    if detail and name not in ("Vladimir Lenin's Mausoleum", "Place of Execution", "The State Kremlin Palace", "Saint Basil's Cathedral") and shape.area > 60:
        facades.rows(m, whole, floor, facades.ROWS.get(name, facades.PLAIN), style["height"] or 8.0, foot)


def build(frame, ground, features):
    p = plan()
    east, north = (float(v) for v in frame.to_local(*POSITION))
    at = lambda x, y: np.asarray(ground(np.asarray(x, float) + east, np.asarray(y, float) + north), float)
    m = S.Model(east, north)
    wall.build(m, p, at)
    levels = {}
    for name, ring in p["towers"].items():
        ring = np.asarray(ring)
        around = at(*np.asarray(Polygon(ring).buffer(1.5).exterior.segmentize(3.0).coords)[:, :2].T)
        base, foot = float(np.median(around)), float(around.min()) - 1.5
        if name in GATES:
            outer, inner, _ = _way(name)
            base = float(np.median(at(*np.linspace(inner, outer, 9)[1:6].T)))
        if name == "kutafya":
            base = float(at(*Polygon(ring).centroid.coords[0]))
        levels[name] = base
        top = wall.top_near(wall.chains(p), at, Polygon(ring).centroid.coords[0]) if name == "tsarskaya" else 0.0
        towers.build(m, name, ring, base, foot, top)
    _bridge(m, at, levels["kutafya"], levels["troitskaya"])
    for key, (house, shape) in p["shapes"].items():
        _house(m, house, shape, p["groups"][key], at, True)
    return m
