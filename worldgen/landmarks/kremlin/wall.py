"""The brick wall between the towers: its outer edge follows the map, its walkway the ground outside."""

from __future__ import annotations

import numpy as np
from scipy.ndimage import gaussian_filter1d, uniform_filter1d
from shapely.geometry import LineString, Point, Polygon
from shapely.ops import linemerge, unary_union

from . import shapes as S
from .shapes import BRICK, WHITE

# Height of the wall without merlons between two towers, from the map (height of the wall outlines).
SECTIONS = {
    ("spasskaya", "nabatnaya"): 12.0, ("nabatnaya", "konstantino_eleninskaya"): 13.0, ("konstantino_eleninskaya", "beklemishevskaya"): 11.0,
    ("beklemishevskaya", "petrovskaya"): 9.0, ("petrovskaya", "second_unnamed"): 9.0, ("second_unnamed", "first_unnamed"): 9.0,
    ("first_unnamed", "taynitskaya"): 9.0, ("taynitskaya", "blagoveshchenskaya"): 9.0, ("blagoveshchenskaya", "vodovzvodnaya"): 9.0,
    ("vodovzvodnaya", "borovitskaya"): 8.5, ("borovitskaya", "oruzheynaya"): 13.0, ("oruzheynaya", "komendantskaya"): 14.0,
    ("komendantskaya", "troitskaya"): 14.0, ("troitskaya", "srednyaya_arsenalnaya"): 13.0, ("srednyaya_arsenalnaya", "uglovaya_arsenalnaya"): 12.0,
    ("uglovaya_arsenalnaya", "nikolskaya"): 12.0, ("nikolskaya", "senatskaya"): 12.0, ("senatskaya", "spasskaya"): 12.0,
}
THICKNESS, PITCH = 3.9, 2.07
# Five metres on both sides of the middle of the road through the Borovitskaya gate
BOROVITSKY_WAY = LineString([(-332.1, -348.5), (-297.7, -328.1)]).buffer(5.2, cap_style="flat")
MERLON = dict(w=1.45, h=2.3, thick=0.7, gap=PITCH - 1.45)


def chains(plan: dict) -> list[dict]:
    """The outer edge between each pair of towers, with the outside on the right."""
    shape = Polygon(plan["outline"])
    outside = [Polygon(h["ring"]) for h in plan["houses"] if h["id"] in (1360650, 1360646)]  # mapped as part of the fortress, but they stand in front of the wall
    edge = unary_union([Polygon(w["ring"]) for w in plan["walls"]])
    shape = shape.difference(unary_union(outside).buffer(0.3)).union(edge.intersection(shape.buffer(1))).buffer(-0.6).buffer(0.6, join_style="mitre")
    if shape.geom_type != "Polygon":
        shape = max(shape.geoms, key=lambda g: g.area)
    towers = {k: Polygon(r) for k, r in plan["towers"].items() if k not in ("kutafya", "tsarskaya")}
    line = LineString(Polygon(shape.exterior).exterior.coords if shape.exterior.is_ccw else shape.exterior.coords[::-1])
    rest = line.difference(unary_union([t.buffer(0.02) for t in towers.values()]))
    rest = linemerge(rest) if rest.geom_type == "MultiLineString" else rest
    found = []
    for piece in getattr(rest, "geoms", [rest]):
        if piece.length < 6:
            continue
        ends = [min(towers, key=lambda k: towers[k].distance(Point(p))) for p in (piece.coords[0], piece.coords[-1])]
        if ends[0] == ends[1]:
            continue
        if set(ends) == {"borovitskaya", "oruzheynaya"}:  # leave the road through the gate free
            piece = piece.difference(BOROVITSKY_WAY)
            piece = max(getattr(piece, "geoms", [piece]), key=lambda g: g.length)
        points = np.asarray(piece.simplify(0.25).coords)
        # Reach into the towers, which are drawn wider at the top than at the foot.
        for end, other in ((0, 1), (-1, -2)):
            u = points[end] - points[other]
            if ends[end] != "borovitskaya" or "oruzheynaya" not in ends:
                points[end] = points[end] + u / np.linalg.norm(u) * 1.6
        height = SECTIONS.get(tuple(ends)) or SECTIONS.get(tuple(ends[::-1]))
        found.append({"ends": tuple(ends), "line": points, "height": height, "length": piece.length})
    return found


def rows(chain: dict, ground) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Points along the edge with the lowest ground near them and the level of the walkway."""
    line = LineString(chain["line"])
    corners = [line.project(Point(p)) for p in chain["line"]]
    stops = []
    for a, b in zip(corners[:-1], corners[1:]):
        stops += list(np.linspace(a, b, max(1, round((b - a) / 7.6)) + 1)[:-1])
    stops = np.array(stops + [corners[-1]])
    fine = np.arange(0, line.length + 1, 1.0)
    p = np.array([line.interpolate(s).coords[0] for s in fine])
    u = np.gradient(p, axis=0)
    u /= np.linalg.norm(u, axis=1, keepdims=True)
    n = np.c_[u[:, 1], -u[:, 0]]
    level = np.median([ground(*(p + n * d).T) for d in (1.5, 3.0, 5.0)], axis=0)
    lowest = np.min([ground(*(p + n * d).T) for d in (-THICKNESS - 1, -2.0, 0.5, 2.0)], axis=0)
    level = gaussian_filter1d(uniform_filter1d(level, 25, mode="nearest"), 12, mode="nearest")
    points = np.array([line.interpolate(s).coords[0] for s in stops])
    return points, np.interp(stops, fine, lowest) - 1.5, np.interp(stops, fine, level) + chain["height"]


def inwards(points: np.ndarray, distance: float) -> np.ndarray:
    u = np.diff(points, axis=0)
    u /= np.linalg.norm(u, axis=1, keepdims=True)
    n = np.c_[-u[:, 1], u[:, 0]]
    before, after = np.concatenate([n[:1], n]), np.concatenate([n, n[-1:]])
    return points + (before + after) * distance / (1 + (before * after).sum(1))[:, None]


def build(m, plan: dict, ground, far: bool = False) -> dict:
    """Returns the length of the wall through the towers, the number of merlons and the walkway near each tower."""
    total, count, ends = 0.0, 0, {}
    for chain in chains(plan):
        total += chain["length"]
        p, foot, top = rows(chain, ground)
        ends.setdefault(chain["ends"][0], []).append(top[0])
        ends.setdefault(chain["ends"][1], []).append(top[-1])
        chain["top"] = (p, top)
        inner = inwards(p, THICKNESS)
        lip = inwards(p, THICKNESS - 0.45)
        for i in range(len(p) - 1):
            a, b, c, d = p[i], p[i + 1], inner[i + 1], inner[i]
            m.quad((*a, foot[i]), (*b, foot[i + 1]), (*b, top[i + 1]), (*a, top[i]), "brick", BRICK)
            m.quad((*a, top[i]), (*b, top[i + 1]), (*c, top[i + 1]), (*d, top[i]), "stone", S.STONE)
            length = float(np.linalg.norm(c - d))
            low = min(foot[i], foot[i + 1])
            shape = Polygon([(0, 0), (length, 0), (length, top[i] - low + 0.0), (0, top[i + 1] - low)])
            if far or length < 5:
                S.panel(m, c, d, low, shape, 0, "brick", BRICK, back=False)
            else:  # the inner side stands on deep blind arches
                rise = min(top[i], top[i + 1]) - low
                hole = S.arch(length / 2, 0.01, length * 0.70, rise - 1.7, 8)
                S.panel(m, c, d, low, shape.difference(hole), 1.3, "brick", BRICK, back=False)
                S.panel(m, c, d, low, hole, 0, "brick", S.BRICK_DARK, back=False, out=-1.3)
            if not far:
                u = (b - a) / np.linalg.norm(b - a)
                out = np.array([u[1], -u[0]]) * 0.10
                for below, h in ((0.05, 0.28),):  # a roll of brick below the merlons
                    q = [(*(a + out), top[i] - below - h), (*(b + out), top[i + 1] - below - h), (*(b + out), top[i + 1] - below), (*(a + out), top[i] - below)]
                    m.quad(*q, "brick", BRICK)
                    m.quad(q[3], q[2], (*b, top[i + 1] - below), (*a, top[i] - below), "stone", WHITE)
                    m.quad((*a, top[i] - below - h), (*b, top[i + 1] - below - h), q[1], q[0], "brick", BRICK)
                # The low inner parapet
                e, f = lip[i + 1], lip[i]
                for q, z in (((c, d), 0), ((f, e), 0)):
                    za, zb = (top[i + 1], top[i]) if q[0] is c else (top[i], top[i + 1])
                    m.quad((*q[0], za), (*q[1], zb), (*q[1], zb + 0.95), (*q[0], za + 0.95), "brick", BRICK)
                m.quad((*f, top[i] + 0.95), (*e, top[i + 1] + 0.95), (*c, top[i + 1] + 0.95), (*d, top[i] + 0.95), "stone", WHITE)
        # Merlons keep their pitch along each straight run, whatever the bays below them.
        line = LineString(p)
        corner = [LineString(p).project(Point(q)) for q in chain["line"]]
        z = np.interp(corner, [line.project(Point(q)) for q in p], top)
        if far:
            for a, b, za, zb in zip(chain["line"][:-1], chain["line"][1:], z[:-1], z[1:]):
                m.quad((*a, za), (*b, zb), (*b, zb + 1.5), (*a, za + 1.5), "brick", BRICK)
                m.quad((*b, zb), (*a, za), (*a, za + 1.5), (*b, zb + 1.5), "brick", BRICK)
        else:
            runs, heights = [p[0]], [top[0]]
            stops = np.array([line.project(Point(q)) for q in p])
            for a, b in zip(corner[:-1], corner[1:]):
                n = max(1, int((b - a) // 24))
                for s in np.linspace(a, b, n + 1)[1:]:
                    runs.append(line.interpolate(s).coords[0])
                    heights.append(np.interp(s, stops, top))
            count += S.merlons(m, np.array(runs), np.array(heights), **MERLON)
    return {"length": total, "merlons": count, "tops": ends}


def top_near(plan_chains, ground, point) -> float:
    """Level of the walkway beside a point of the wall."""
    best = None
    for chain in plan_chains:
        line = LineString(chain["line"])
        away = line.distance(Point(point))
        if best is None or away < best[0]:
            p, _, top = rows(chain, ground)
            stops = [line.project(Point(q)) for q in p]
            best = (away, float(np.interp(line.project(Point(point)), stops, top)))
    return best[1]
