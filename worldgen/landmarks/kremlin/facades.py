"""Rows of framed windows, cornices and plinths for the palaces and the buildings around Red Square."""

from __future__ import annotations

import numpy as np
from shapely import STRtree
from shapely.geometry import Point, Polygon

from ...compose.buildings import number
from . import shapes as S
from .cathedrals import framed
from .shapes import WHITE

FRAME = (0.70, 0.67, 0.60)
# bay and storey in metres; window: width, height, height of its foot in the storey, frame, shape, windows side by side
ROWS = {
    "Arsenal": dict(bay=7.6, storey=9.6, window=(1.25, 3.0, 4.2, 0.42, "round", 2), least=4.0),
    "Kremlin Senate": dict(bay=3.9, storey=6.4, window=(1.35, 2.9, 1.7, 0.30, "flat", 1), pilasters=True),
    "Grand Kremlin Palace": dict(bay=4.6, storey=7.4, window=(0.95, 3.5, 1.9, 0.34, "ogee", 2), pilasters=True),
    "Armoury": dict(bay=4.6, storey=7.4, window=(1.5, 3.8, 1.8, 0.38, "round", 1), pilasters=True),
    "GUM department store": dict(bay=4.6, storey=5.9, window=(1.7, 3.5, 1.1, 0.30, "round", 1), pilasters=True),
    "Historical Museum": dict(bay=4.0, storey=6.2, window=(1.05, 3.0, 1.6, 0.30, "ogee", 1), colour=(0.36, 0.105, 0.070), least=3.4),
    "Patriarch's Palace": dict(bay=3.8, storey=4.8, window=(0.9, 2.0, 1.4, 0.24, "round", 1)),
    "Amusement Palace": dict(bay=3.4, storey=4.4, window=(0.95, 2.0, 1.2, 0.26, "flat", 1)),
    "Kazan Cathedral": dict(bay=3.4, storey=5.4, window=(0.7, 2.2, 1.6, 0.26, "ogee", 1), least=2.6),
    "Iberian Gate and Chapel": dict(bay=3.2, storey=5.2, window=(0.8, 2.1, 1.6, 0.26, "ogee", 1), least=2.6),
    "Assumption Cathedral": dict(bay=9.0, storey=12.5, window=(0.7, 4.2, 7.0, 0.30, "round", 1), least=5.0, cornice=False),
    "Cathedral of the Archangel": dict(bay=6.0, storey=9.6, window=(0.8, 3.6, 3.6, 0.30, "round", 1), least=3.2),
    "Cathedral of the Annunciation": dict(bay=4.6, storey=7.2, window=(0.8, 2.8, 2.6, 0.28, "ogee", 1), least=3.0),
    "Church of the Twelve Apostles": dict(bay=4.8, storey=7.4, window=(0.7, 2.8, 2.8, 0.26, "round", 1), least=2.8),
    "Assumption Belfry": dict(top=27.5, bay=5.0, storey=7.6, window=(0.9, 2.6, 2.6, 0.28, "round", 1), least=3.0),
}
ROWS["Saint Basil's Cathedral"] = dict(bay=3.0, storey=5.3, window=(1.1, 2.5, 1.3, 0.36, "round", 1), least=1.9, colour=WHITE)
PLAIN = dict(bay=3.6, storey=4.4, window=(1.1, 2.1, 1.1, 0.24, "flat", 1), least=3.0)


def rows(m, parts: list[dict], floor: float, spec: dict, default: float, foot: float) -> None:
    """Windows on every wall of a building that no other part of it hides."""
    shapes, spans = [], []
    for q in parts:
        s = Polygon(q["ring"]).buffer(0)
        high = number(q.get("height")) or default
        shapes.append(s)
        spans.append((number(q.get("min_height")) or 0.0, high, high - (number(q.get("roof_height")) or 0.0)))
    tree = STRtree(shapes)
    wide, tall, sill, frame, kind, pair = spec["window"]
    colour = spec.get("colour", FRAME)
    template = framed(wide, tall, frame, colour, kind)
    places, ways = [], []
    for q, s, (low, _, eaves) in zip(parts, shapes, spans):
        if q.get("roof_shape") in ("dome", "onion") or q.get("material") in ("metal", "glass") or s.area < 12 or eaves - low < 3.2 or s.geom_type != "Polygon":
            continue
        ring = np.asarray(s.simplify(0.05).exterior.coords)[:-1]
        ring = ring if Polygon(ring).exterior.is_ccw else ring[::-1]
        holes = [np.asarray(h.simplify(0.05).coords)[:-1] for h in s.interiors] if not q.get("holes") else []
        for line in (ring, *(np.asarray(h) if not Polygon(h).exterior.is_ccw else np.asarray(h)[::-1] for h in [*holes, *q.get("holes", [])])):
            for a, b in S.sides(line):
                length = float(np.linalg.norm(b - a))
                if length < spec.get("least", 3.2):
                    continue
                u = (b - a) / length
                n = np.array([u[1], -u[0]])
                storeys = max(1, round((eaves - (low if low > 1 else 0)) / spec["storey"]))
                start = low if low > 1 else 0.0
                step = (eaves - start) / storeys
                bays = max(1, round(length / spec["bay"]))
                hidden = np.zeros(bays)
                for i, x in enumerate(S.spread(length, bays)):
                    spot = Point(a + u * x + n * 0.5)
                    for k in tree.query(spot):
                        if shapes[k].contains(spot) and spans[k][0] < start + 2:
                            hidden[i] = max(hidden[i], spans[k][1])
                for k in range(storeys):
                    z = start + k * step + sill * step / spec["storey"]
                    if z + tall > min(eaves - 0.3, spec.get("top", 1e3)):
                        continue
                    for i, x in enumerate(S.spread(length, bays)):
                        if hidden[i] > z:
                            continue
                        for j in range(pair):
                            places.append((*(a + u * (x + (j - (pair - 1) / 2) * (wide + frame * 1.7))), floor + z))
                            ways.append(u)
                if hidden.min() > eaves - 1:
                    continue
                if spec.get("cornice", True):
                    for z, h, out in ((eaves - 0.55, 0.55, 0.45), *(((start + step * k - 0.15, 0.3, 0.2) for k in range(1, storeys)) if length > 6 else ())):
                        if hidden.max() < z:
                            _strip(m, a, b, n, floor + z, h, out, WHITE if "colour" not in spec else colour)
                if start == 0 and hidden.max() < 1:
                    _strip(m, a, b, n, foot, floor + 1.1 - foot, 0.14, (0.34, 0.32, 0.29))
                if spec.get("pilasters") and bays > 2:
                    for x in np.arange(1, bays) * length / bays:
                        spot = a + u * x
                        clear = max(start + 1.1, hidden[int(x / length * bays) - 1:][:2].max())
                        if clear < eaves - 3:
                            _post(m, spot, u, n, floor + clear, floor + eaves - 0.55, 0.55, 0.16)
    m.stamp(template, places, ways)


EAGLE = [(0, -1.0), (0.18, -0.55), (0.55, -0.75), (0.95, -0.2), (0.85, 0.75), (0.5, 0.35), (0.3, 0.45), (0.42, 0.85), (0.2, 0.95), (0.1, 0.6), (0, 0.75)]


def on_crown(q: dict) -> bool:
    c = Polygon(q["ring"]).centroid.coords[0]
    low = number(q.get("min_height")) or 0
    return np.hypot(c[0] - CROWN[0], c[1] - CROWN[1]) < 17 and (low >= 27 or (low >= 22 and Polygon(q["ring"]).area > 700))


CROWN = (-107.7, -245.4)


def palace_crown(m, floor: float) -> None:
    """The raised middle of the Grand Kremlin Palace: ogee arches with eagles, the green dome, four clocks and the gilded top."""
    b = lambda z: floor + z
    wall = ("plaster", (0.64, 0.43, 0.18))
    ring = S.rect(CROWN, 28.4, 25.3, 14.0)
    S.walls(m, ring, b(22.4), b(29.4), *wall)
    S.band(m, ring, b(29.4), 0.45, 0.45)
    S.lid(m, ring, b(29.5), "roof_metal", S.ROOF_GREEN)
    for p, q in S.sides(ring):
        length = float(np.linalg.norm(q - p))
        S.panel(m, p, q, b(29.85), S.box_shape(0, 0, length, 0.95), 0.3, "stone", WHITE)
        count = 5 if length > 27 else 4
        w = length / count
        for x in S.spread(length, count):
            outer, inner = S.arch(x, 0.2, w * 0.96, 5.3, 10, 0.55), S.arch(x, 0.0, w * 0.70, 4.3, 10, 0.35)
            S.panel(m, p, q, b(22.6), outer.difference(inner), 0.35, "stone", WHITE, back=False, out=0.3)
            half = np.array(EAGLE)
            bird = np.concatenate([half, (half * [-1, 1])[-2:0:-1]]) * [w * 0.27, 1.45] + [x, 2.1]
            S.panel(m, p, q, b(22.6), Polygon(bird).buffer(0), 0.15, "stone", WHITE, back=False, out=0.15)
    t = np.linspace(0, np.pi / 2, 9)
    S.loft(m, S.rect(CROWN, 23.0, 20.4, 14.0), [(0.42 + 0.58 * np.cos(a), b(29.7 + 5.2 * np.sin(a))) for a in t], "roof_metal", S.ROOF_GREEN, solid=False)
    for p, q in S.sides(S.rect(CROWN, 22.2, 19.6, 14.0)):
        x = float(np.linalg.norm(q - p)) / 2
        frame = Polygon([(x - 2.0, 0), (x + 2.0, 0), (x + 2.3, 1.0), (x + 1.9, 2.8), (x + 0.8, 3.7), (x, 4.7), (x - 0.8, 3.7), (x - 1.9, 2.8), (x - 2.3, 1.0)])
        S.panel(m, p, q, b(30.0), frame, 1.2, "gold", S.GOLD, solid=False)
        ring_ = lambda r: Polygon(np.c_[x + r * np.cos(np.arange(24) * np.pi / 12), 1.9 + r * np.sin(np.arange(24) * np.pi / 12)])
        S.panel(m, p, q, b(30.0), ring_(1.25), 0, "painted_metal", (0.01, 0.01, 0.011), back=False, out=0.06, solid=False)
        for k in range(12):
            d = np.array([np.sin(k * np.pi / 6), np.cos(k * np.pi / 6)])
            e = np.array([d[1], -d[0]]) * 0.05
            S.panel(m, p, q, b(30.0), Polygon([d * 0.9 - e, d * 1.15 - e, d * 1.15 + e, d * 0.9 + e] + np.array([x, 1.9])), 0, "gold", S.GOLD, back=False, out=0.09, solid=False)
    top = S.rect(CROWN, 9.8, 8.8, 14.0)
    S.loft(m, top, [(1.0, b(34.3)), (1.0, b(35.0)), (0.92, b(35.05)), (0.92, b(36.0)), (1.0, b(36.1)), (1.0, b(36.4)), (0.75, b(36.8)), (0.5, b(37.5)), (0.3, b(38.4)), (0.26, b(39.0))], "gold", S.GOLD, solid=False)
    m.lathe((*CROWN, b(38.8)), [(0.9, 0), (1.25, 0.5), (1.0, 1.1), (0.35, 1.5), (0.3, 1.9), (0.55, 2.3), (0.3, 2.7), (0.09, 3.2), (0.07, 8.2)], "gold", S.GOLD, 14, solid=False)


def _strip(m, a, b, n, z, h, out, colour) -> None:
    p, q = a + n * out, b + n * out
    m.quad((*p, z), (*q, z), (*q, z + h), (*p, z + h), "stone", colour)
    m.quad((*p, z + h), (*q, z + h), (*b, z + h), (*a, z + h), "stone", colour)
    m.quad((*a, z), (*b, z), (*q, z), (*p, z), "stone", colour)


def _post(m, spot, u, n, z0, z1, w, out) -> None:
    l, r = spot - u * w / 2, spot + u * w / 2
    lo, ro = l + n * out, r + n * out
    m.quad((*lo, z0), (*ro, z0), (*ro, z1), (*lo, z1), "stone", WHITE)
    m.quad((*l, z0), (*lo, z0), (*lo, z1), (*l, z1), "stone", WHITE)
    m.quad((*ro, z0), (*r, z0), (*r, z1), (*ro, z1), "stone", WHITE)
