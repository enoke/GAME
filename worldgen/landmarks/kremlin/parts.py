"""Buildings from the parts that OpenStreetMap mappers drew: walls, and a roof of the mapped shape on top."""

from __future__ import annotations

import numpy as np
from shapely.geometry import Polygon
from shapely.geometry.polygon import orient

from ...compose.buildings import linear, number
from . import shapes as S

# How a building looks where its parts carry no tags: wall surface and colour, roof colour,
# and for buildings with rows of windows the width of a bay and the height of a storey.
STYLES = {
    "Arsenal": dict(wall=("plaster", S.YELLOW), roof=("roof_metal", S.ROOF_GREEN), facade=(6.2, 9.0)),
    "Kremlin Senate": dict(wall=("plaster", S.YELLOW), roof=("roof_metal", S.ROOF_GREY), facade=(3.6, 5.4)),
    "Grand Kremlin Palace": dict(wall=("plaster", (0.64, 0.43, 0.18)), roof=("roof_metal", S.ROOF_GREEN), facade=(4.3, 6.4)),
    "Armoury": dict(wall=("plaster", (0.64, 0.43, 0.18)), roof=("roof_metal", S.ROOF_GREEN), facade=(4.3, 6.4)),
    "The State Kremlin Palace": dict(wall=("marble", (0.62, 0.61, 0.58)), roof=("concrete", (0.40, 0.40, 0.40))),
    "GUM department store": dict(wall=("plaster", (0.56, 0.47, 0.36)), roof=("roof_metal", S.ROOF_GREY), facade=(4.0, 5.6)),
    "Historical Museum": dict(wall=("brick", (0.27, 0.075, 0.050)), roof=("roof_metal", (0.52, 0.53, 0.53)), facade=(3.8, 5.6)),
    "Kazan Cathedral": dict(wall=("plaster", (0.52, 0.24, 0.17)), roof=("roof_metal", S.ROOF_GREEN)),
    "Iberian Gate and Chapel": dict(wall=("brick", (0.32, 0.066, 0.045)), roof=("roof_metal", S.ROOF_GREEN)),
    "Vladimir Lenin's Mausoleum": dict(wall=("marble", (0.21, 0.052, 0.042)), roof=("marble", (0.21, 0.052, 0.042))),
    "Saint Basil's Cathedral": dict(wall=("brick", (0.31, 0.080, 0.050)), roof=("roof_metal", (0.10, 0.23, 0.13))),
    "Assumption Cathedral": dict(wall=("stone_blocks", (0.62, 0.59, 0.52)), roof=("roof_metal", S.ROOF_GREY)),
    "Cathedral of the Archangel": dict(wall=("plaster", S.WHITE), roof=("roof_metal", S.ROOF_GREY)),
    "Cathedral of the Annunciation": dict(wall=("plaster", S.WHITE), roof=("gold", S.GOLD)),
    "Church of the Twelve Apostles": dict(wall=("plaster", S.WHITE), roof=("roof_metal", S.ROOF_GREY)),
    "Patriarch's Palace": dict(wall=("plaster", S.WHITE), roof=("roof_metal", S.ROOF_GREY), facade=(3.6, 4.6)),
    "Assumption Belfry": dict(wall=("plaster", S.WHITE), roof=("roof_metal", S.ROOF_GREY)),
    "Ivan the Great Bell Tower": dict(wall=("plaster", S.WHITE), roof=("gold", S.GOLD)),
    "Amusement Palace": dict(wall=("plaster", (0.62, 0.40, 0.24)), roof=("roof_metal", S.ROOF_GREEN), facade=(3.4, 4.6)),
    "Place of Execution": dict(wall=("stone_blocks", S.STONE), roof=("stone_blocks", S.STONE)),
}
PLAIN = dict(wall=("plaster", S.YELLOW), roof=("roof_metal", S.ROOF_GREEN), facade=(3.4, 4.2))
SURFACE = {"brick": "brick", "marble": "marble", "stone": "stone_blocks", "granite": "stone", "metal": "roof_metal", "glass": "glass", "concrete": "plaster", "roof_tiles": "roof_tiles", "tar_paper": "asphalt"}
GOLDEN = {"gold", "#ffd700"}
PORPHYRY = {"#d78660", "#c1786c"}  # the map draws the dark red stone of the mausoleum much too light


def paint(q: dict, style: dict):
    """Surface and colour of walls and roof."""
    wall, roof = style["wall"], style["roof"]
    colour, material = str(q.get("colour", "")).lower(), q.get("material")
    if colour in PORPHYRY:
        colour = material = None
    if colour in GOLDEN:
        wall = wall if wall[1] == S.YELLOW or style.get("facade") else ("gold", S.GOLD)
    elif colour in ("#ec8859", "firebrick") or (material == "brick" and not colour):
        wall = ("brick", wall[1] if wall[0] == "brick" else S.BRICK)
    elif colour or material:
        surface = SURFACE.get(material, wall[0] if not colour else "marble" if wall[0] == "marble" else "plaster")
        wall = (surface, linear(colour, "#c8c0b0") if colour else S.WHITE if material == "marble" else wall[1])
    if colour == "white":
        wall = (wall[0] if wall[0] != "brick" else "stone", S.WHITE)
    colour, material = str(q.get("roof_colour", "")).lower(), q.get("roof_material")
    if colour in PORPHYRY:
        colour = material = None
    if colour in GOLDEN:
        roof = ("gold", S.GOLD)
    elif colour == "white":
        roof = ("stone", S.WHITE)
    elif colour == "#ec8859" or material == "brick":
        roof = ("brick", S.BRICK)
    elif colour or material:
        roof = (SURFACE.get(material, "roof_metal"), linear(colour, "#5f6b64") if colour else S.WHITE if material == "marble" else roof[1])
    return wall, roof


def _axes(shape: Polygon, orientation: str | None):
    """Middle, direction of the ridge, and half the size along and across it."""
    box = np.asarray(shape.minimum_rotated_rectangle.exterior.coords)[:4]
    s, t = box[1] - box[0], box[2] - box[1]
    if np.hypot(*s) < np.hypot(*t):
        s, t = t, s
    if orientation == "across":
        s, t = t, s
    return box.mean(0), s / np.hypot(*s), np.hypot(*s) / 2, np.hypot(*t) / 2


PROFILES = {
    "gabled": [(-1, 0), (0, 1), (1, 0)],
    "gambrel": [(-1, 0), (-0.6, 0.62), (0, 1), (0.6, 0.62), (1, 0)],
    "round": [(-np.cos(t), np.sin(t)) for t in np.linspace(0, np.pi, 9)],
}


def _ridged(m, shape: Polygon, foot: float, eaves: float, rise: float, profile, middle, across, half: float, wall, roof, wall_uv) -> None:
    """Walls and roof whose height depends only on the distance from the ridge."""
    t, z = np.array([p[0] for p in profile]) * half, np.array([p[1] for p in profile]) * rise + eaves
    level = lambda p: np.interp((np.asarray(p) - middle) @ across, t, z)
    along = np.array([-across[1], across[0]])
    for a, b in zip(t[:-1], t[1:]):
        far = 1000
        a_, b_ = (a if a > t[0] else -far), (b if b < t[-1] else far)
        strip = Polygon([middle + across * s + along * w for s, w in ((a_, -far), (b_, -far), (b_, far), (a_, far))])
        piece = shape.intersection(strip)
        for g in getattr(piece, "geoms", [piece]):
            if g.geom_type == "Polygon" and g.area > 1e-4:
                flat, _ = S.cut(g)
                m.add(np.c_[flat, level(flat)], np.arange(len(flat)).reshape(-1, 3), *roof)
    for line in (shape.exterior, *shape.interiors):
        points = np.asarray(line.coords)[:, :2]
        for p, q in zip(points[:-1], points[1:]):
            c0, c1 = (p - middle) @ across, (q - middle) @ across
            cuts = [0.0, 1.0] + [float((s - c0) / (c1 - c0)) for s in t[1:-1] if abs(c1 - c0) > 1e-6 and 0.001 < (s - c0) / (c1 - c0) < 0.999]
            row = np.array([p + (q - p) * c for c in sorted(cuts)])
            tops = level(row)
            for a, b, za, zb in zip(row[:-1], row[1:], tops[:-1], tops[1:]):
                m.quad((*a, foot), (*b, foot), (*b, zb), (*a, za), *wall)


def _walls(m, shape: Polygon, foot: float, floor: float, top: float, wall, facade) -> None:
    """Upright walls. With a facade the texture shows whole bays and whole storeys of windows."""
    surface, colour = wall
    for line in (shape.exterior, *shape.interiors):
        points = np.asarray(line.coords)[:, :2]
        for a, b in zip(points[:-1], points[1:]):
            length = float(np.hypot(*(b - a)))
            corners = [(*a, foot), (*b, foot), (*b, top), (*a, top)]
            if facade and length > facade[0] * 0.6 and top - floor > 2.5:
                bays, storeys = max(1, round(length / facade[0])) * 2.8, max(1, round((top - floor) / facade[1])) * 3.3
                low = (foot - floor) / (top - floor) * storeys
                m.quad(*corners, "facade", colour, uv=[(0, low), (bays, low), (bays, storeys), (0, storeys)])
            else:
                m.quad(*corners, surface, colour)


def part(m, q: dict, floor: float, foot: float, style: dict) -> None:
    """One mapped part. floor is the ground level its heights count from, foot how deep walls reach."""
    shape = Polygon(q["ring"], q.get("holes", ()))
    shape = shape if shape.is_valid else shape.buffer(0)
    if shape.is_empty:
        return
    if shape.geom_type != "Polygon":
        shape = max(shape.geoms, key=lambda g: g.area)
    shape = orient(shape.simplify(0.04))
    wall, roof = paint(q, style)
    storey = 3.6
    low = number(q.get("min_height")) or (number(q.get("min_level")) or 0) * storey
    high = number(q.get("height")) or (number(q.get("levels")) or 0) * storey or style.get("height") or low + 4.0
    if high <= low:
        return
    kind, direction = q.get("roof_shape") or "flat", q.get("roof_direction")
    middle, along, half_long, half_wide = _axes(shape, q.get("roof_orientation"))
    across = np.array([-along[1], along[0]])
    rise = number(q.get("roof_height"))
    if rise is None:
        rise = 0 if kind == "flat" else half_wide if kind in ("dome", "round") else min(half_wide * 0.8, (high - low) * 0.6)
    rise = min(rise, high - low)
    eaves, base = floor + high - rise, foot if low < 0.3 else floor + low
    ring = np.asarray(shape.exterior.coords)[:-1, :2]
    if kind in PROFILES and half_wide > 0.02:
        _ridged(m, shape, base, eaves, rise, PROFILES[kind], middle, across, half_wide, wall, roof, None)
        return
    if kind == "skillion" and rise > 0.02:
        if direction is not None and number(direction) is not None:
            a = np.radians(number(direction))
            down = np.array([np.sin(a), np.cos(a)])
        else:
            down = across
        reach = (ring - middle) @ down
        middle = middle + down * (reach.max() + reach.min()) / 2
        _ridged(m, shape, base, eaves, rise, [(-1, 1), (1, 0)], middle, down, max(np.ptp(reach) / 2, 0.01), wall, roof, None)
        return
    facade = style.get("facade") if q.get("material") not in ("marble", "metal", "glass") and shape.area > 20 else None
    if eaves - base > 0.01:
        _walls(m, shape, base, floor if low < 0.3 else base, eaves, wall, facade)
    if low >= 0.3:
        S_lid(m, shape, base, wall, up=False)
    if kind == "flat" or rise < 0.05:
        S_lid(m, shape, floor + high, roof)
    elif kind in ("dome", "onion"):
        smooth = len(ring) >= 8
        if kind == "onion":
            grid = [(r / 0.80 if False else r * 1.18, eaves + h * rise) for r, h in S.ONION]
        else:
            grid = [(np.cos(t), eaves + np.sin(t) * rise) for t in np.linspace(0, np.pi / 2, 9)]
            grid[-1] = (0.01, floor + high)
        S.loft(m, ring, grid, *roof, smooth=smooth, solid=False)
    elif kind == "pyramidal" or (len(ring) <= 8 and shape.convex_hull.area < shape.area * 1.03) or kind == "apse_gabled":
        # Every edge rises to the ridge, or to one point.
        ridge = 0.0 if kind == "pyramidal" else half_long if kind == "apse_gabled" else max(0.0, half_long - half_wide)
        c = np.asarray(shape.centroid.coords[0])
        for a, b in S.sides(ring):
            ta, tb = (float(np.clip((p - c) @ along, -ridge, ridge)) for p in (a, b))
            m.quad((*a, eaves), (*b, eaves), (*(c + along * tb), floor + high), (*(c + along * ta), floor + high), *roof)
    else:
        # Hipped and mansard roofs over any outline: a slope around a level middle.
        inner, step = None, half_wide * (0.35 if kind == "mansard" else 0.8)
        while step > 0.1:
            inner = shape.buffer(-step, join_style="mitre")
            if inner.geom_type == "Polygon" and not inner.is_empty:
                break
            step *= 0.7
        if inner is None or inner.is_empty or inner.geom_type != "Polygon":
            S_lid(m, shape, floor + high, roof)
            return
        slope = shape.difference(inner)
        for g in getattr(slope, "geoms", [slope]):
            if g.geom_type != "Polygon":
                continue
            flat, _ = S.cut(g)
            from shapely import distance, points
            inside = distance(points(flat), inner.exterior) < 0.02
            m.add(np.c_[flat, np.where(inside, floor + high, eaves)], np.arange(len(flat)).reshape(-1, 3), *roof)
        S_lid(m, inner, floor + high, roof)


def S_lid(m, shape: Polygon, z: float, paint_, up: bool = True) -> None:
    flat, _ = S.cut(orient(shape))
    order = np.arange(len(flat)).reshape(-1, 3)
    m.add(np.c_[flat, np.full(len(flat), z)], order if up else order[:, ::-1], *paint_)
