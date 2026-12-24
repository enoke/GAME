"""The Confucius Temple of Hsinchu: gate, court with side halls, the Dacheng Hall under two roofs, the half-moon pond and the plaza.

The map draws the whole temple as one outline; its corners give the front row, the side halls and the court.
The size of the two main halls and all heights were measured in photos, with a person and the balustrade as scale.
"""

from __future__ import annotations

import numpy as np
from shapely.geometry import Polygon
from shapely.ops import unary_union

from ..mesh import Mesh
from . import _hsinchu_parts as H
from ._hsinchu_parts import tone

NAME = "新竹孔廟"
POSITION = (24.80008, 120.97822)
FLOODLIGHT = 0.18
SOURCES = [
    H.OSM,
    {"source": "維基百科：新竹孔廟（1958 年以拆下的木石遷建於公園、大成殿、大成門、東西廡）", "license": "facts only", "credit": "Wikipedia contributors", "url": "https://zh.wikipedia.org/wiki/新竹孔廟"},
    {"source": "Photos in Category:Hsinchu Confucian Temple (proportions and colours, looked at only)", "license": "facts only", "credit": "Wikimedia Commons", "url": "https://commons.wikimedia.org/wiki/Category:Hsinchu_Confucian_Temple"},
]
PLAZA = "孔廟廣場"
FACING = 168.0
ROW = 9.6  # depth of the front row
SIDE = 9.4  # width of the halls on both sides of the court
INNER = 23.5  # from the axis to the outer walls of the side halls
DEEP = 46.8  # from the front to the wall behind the main hall
EDGE = 13.5  # the terrace in front of the gate ends here with steps down to the plaza
DROP = 1.0  # from the terrace to the plaza
HALL_Y, FLOOR = 24.5, 0.76  # front of the terrace that carries the main hall, and its height
WHITE, STONE, RED, BRICK = tone("#e9e4da"), tone("#a49d90"), tone("#a3392b"), tone("#ab6a52")
claim = H.Claim()


def _place(features) -> H.Plot:
    """The front of the temple is the straight side of the outline that looks to the south."""
    ring = np.asarray(H.named(features, NAME)["points"], float)
    a = np.radians(FACING)
    out, right = np.array([np.sin(a), np.cos(a)]), np.array([-np.cos(a), np.sin(a)])
    front = ring[ring @ out > (ring @ out).max() - 3.0]
    start, end = front[(front @ right).argmin()], front[(front @ right).argmax()]
    run = (end - start) / np.hypot(*(end - start))
    return H.Plot(*((start + end) / 2).tolist(), float(np.degrees(np.arctan2(run[1], -run[0])) % 360), float(np.hypot(*(end - start))), DEEP)


def _plaza(features) -> Polygon:
    return Polygon(H.named(features, PLAZA, ("highway",))["points"]).buffer(0)


def _level(ground, plot: H.Plot, depths) -> float:
    p = plot.placed(Mesh(), 0.0).world([(x, y, 0) for x in np.linspace(-20, 20, 9) for y in depths])
    return float(np.median(ground(p[:, 0], p[:, 1])))


def site(frame, ground, features) -> list[dict]:
    plot = _place(features)
    claim.set(plot.ring(1.0))
    flat, w = plot.placed(Mesh(), 0.0), plot.width / 2
    ring = lambda rows: flat.world([(x, y, 0) for x, y in rows])[:, :2].tolist()
    level = _level(ground, plot, (-4, 4, 14))
    # Below floors and paving the ground lies deeper, so that nothing grows through them
    sunk = [(-15, -EDGE + 1.5), (15, -EDGE + 1.5), (15, 0), (INNER - 2, 0), (INNER - 2, DEEP - 2), (2 - INNER, DEEP - 2), (2 - INNER, 0), (-15, 0)]
    return [{"ring": np.array(_plaza(features).buffer(1.5).exterior.coords)[:, :2].tolist(), "height": level - DROP, "fade": 6.0},
            {"ring": ring([(-w - 1, -EDGE), (w + 1, -EDGE), (w + 1, ROW + 1), (INNER + 1, ROW + 1), (INNER + 1, DEEP + 0.5), (-INNER - 1, DEEP + 0.5), (-INNER - 1, ROW + 1), (-w - 1, ROW + 1)]), "height": level, "fade": 2.0},
            {"ring": ring([(-30, -EDGE - 1.8), (30, -EDGE - 1.8), (30, -EDGE - 5), (-30, -EDGE - 5)]), "height": level - DROP, "fade": 1.0},
            {"ring": ring(sunk), "height": level - 1.3, "fade": 0.0}]


def replaces(feature: dict) -> bool:
    return feature["kind"] == "building" and feature["tags"].get("name") == NAME


def trees(frame, features) -> list[dict]:
    flat = _place(features).placed(Mesh(), 0.0)
    rows = [(s * x, y) for s in (-1, 1) for x, y in ((11.5, -8.5), (16.0, -7.5), (20.5, -9.0), (25.0, -7.5))]
    return H.plants(flat, "broadleaf", rows, 6.0) + H.plants(flat, "royal_palm", [(s * x, -4.0) for s in (-1, 1) for x in (18.0, 27.0)], 9.0)


def _pond() -> list[tuple]:
    """The half-moon pond: its straight side towards the gate, 12.4 m wide as on the map."""
    t = np.linspace(np.pi, 2 * np.pi, 15)
    return [(6.2 * np.cos(a), -5.7 + 6.6 * np.sin(a)) for a in t]


# --- halls -----------------------------------------------------------------------------------------------------

def _doors(at, x: float, wide: float, tall: float, shade, leaves: int = 2) -> None:
    """Painted leaves folded back on both sides of an open door: a coloured field above, a pale one below."""
    for s in (-1, 1):
        for k in range(leaves):
            a, b = sorted((x + s * (wide / 2 + k * 0.62 + 0.02), x + s * (wide / 2 + k * 0.62 + 0.60)))
            H.block(at, a, b, 0.0, 0.08, 0.05, tall, "wood", tone("#b04a3c"), solid=False)
            H.blocks(at, [(a + 0.09, b - 0.09, -0.015, 0.0, tall * 0.42, tall * 0.88)], "wood", shade, bottom=True, solid=False)
            H.blocks(at, [(a + 0.09, b - 0.09, -0.015, 0.0, tall * 0.08, tall * 0.34)], "wood", tone("#d8d4c4"), bottom=True, solid=False)
            H.blocks(at, [(a + 0.09, b - 0.09, -0.015, 0.0, tall * 0.91, tall * 0.97)], "wood", H.GILT, bottom=True, solid=False)


def _post(m, x: float, y: float, z: float, height: float) -> None:
    """A column with a stone shaft below and a red wooden part above, as on the main hall."""
    H.column(m, x, y, z, height * 0.62, 0.19, "stone", STONE, base=H.GRANITE)
    H.column(m, x, y, z + height * 0.6, height * 0.4, 0.19, "wood", RED)


def _main_hall(m) -> None:
    """The Dacheng Hall on its terrace. Heights above the terrace: lower eave 3.9, upper eave 6.1, ridge 8.6 m."""
    low, upper, ridge = 3.9, 6.1, 8.0
    out, body = (7.6, 1.6, 14.4), (5.3, 3.7, 12.3)  # half width, front, back of the columns outside and of the walls
    deep = 16.0
    paving, stone = tone("#b48a74"), tone("#8f897c")
    H.block(m, -8.6, 8.6, 0.0, deep, -FLOOR - 1.0, 0.0, "stone", stone)
    H.block(m, -8.45, 8.45, 0.15, deep - 0.15, -0.05, 0.012, "brick", paving)
    edge = [((-8.45, 0.15), (-1.3, 0.15)), ((1.3, 0.15), (8.45, 0.15))]
    for s in (-1, 1):  # openings for the steps on both sides, near the front
        edge += [((s * 8.45, 0.15), (s * 8.45, 1.0)), ((s * 8.45, 3.0), (s * 8.45, deep - 0.15))]
        steps = m.side(s * 8.6, 1.05 if s > 0 else 2.95, 270.0 if s > 0 else 90.0)
        H.stairs(steps, 0.0, 1.9, 0.0, -FLOOR, 0.0, "stone", stone, run=0.32, rise=0.19)
    edge.append(((-8.45, deep - 0.15), (8.45, deep - 0.15)))
    for a, b in edge:
        H.balustrade(m, [(*a, 0.0), (*b, 0.0)], 0.85, "stone", stone, post=1.7)
    # The carved ramp in the middle of the front, between two low walls with lions
    m.beam((0, -2.0, -FLOOR - 0.05), (0, 0.1, -0.06), 1.9, 0.12, "stone", tone("#c2bbab"))
    for k in range(3):
        H.block(m, -0.62, 0.62, -1.75 + k * 0.55, -1.35 + k * 0.55, -FLOOR + 0.06 + k * 0.2, -FLOOR + 0.17 + k * 0.2, "stone", tone("#a9a293"), solid=False)
    for s in (-1, 1):
        m.beam((s * 1.12, -2.0, -FLOOR + 0.1), (s * 1.12, 0.1, 0.35), 0.26, 0.7, "stone", stone)
        m.lathe((s * 1.12, -1.95, -FLOOR + 0.4), [(0.12, 0), (0.18, 0.15), (0.13, 0.32), (0.16, 0.45), (0.05, 0.6)], "stone", tone("#a9a293"), segments=8)
    # Columns of the gallery
    x_front, y_side = (-out[0], -5.5, -2.35, 2.35, 5.5, out[0]), np.linspace(out[1], out[2], 5)
    ring = {(x, y) for x in x_front for y in out[1:]} | {(s * out[0], float(y)) for s in (-1, 1) for y in y_side}
    for x, y in ring:
        _post(m, x, y, 0.0, low - 0.1)
    beams = lambda half, a, b, t, z0, z1: [(-half - t, half + t, a - t, a + t, z0, z1), (-half - t, half + t, b - t, b + t, z0, z1), (-half - t, -half + t, a, b, z0, z1), (half - t, half + t, a, b, z0, z1)]
    H.blocks(m, beams(*out, 0.10, low - 0.55, low - 0.2), "wood", RED, bottom=True)
    H.blocks(m, beams(*out, 0.12, low - 0.1, low + 0.12), "wood", H.RIDGE_BLUE, bottom=True)
    drop = tone("#c9d3cf")
    for x, y in ring:
        n = np.array([np.sign(x) if abs(x) > 7 else 0, -1 if y < 2 else 1 if y > 14 else 0]) * 0.55
        m.lathe((x + n[0], y + n[1], low - 0.72), [(0.0, 0.0), (0.09, 0.06), (0.17, 0.2), (0.12, 0.32), (0.16, 0.44), (0.07, 0.56), (0.06, 0.72)], "plaster", drop, segments=8, solid=False)
        m.beam((x, y, low - 0.05), (x + n[0], y + n[1], low - 0.05), 0.12, 0.18, "wood", RED, solid=False)
    # Walls: white at the sides and behind, three open doors between stone pillars in front
    half, front, back = body
    H.blocks(m, [(-half, -half + 0.3, front, back, 0.0, low + 0.5), (half - 0.3, half, front, back, 0.0, low + 0.5), (-half, half, back - 0.3, back, 0.0, low + 0.5)], "plaster", WHITE)
    face = m.side(0.0, front, 0.0)
    holes = [H.opening(0, 0.0, 1.9, 2.95), H.opening(-3.85, 0.0, 1.45, 2.95), H.opening(3.85, 0.0, 1.45, 2.95)]
    H.wall(face, (-half, 0.0, half, low + 0.5), holes, "wood", RED, reveal=0.25, filled=False)
    H.panel(face, Polygon([(-half, 0), (half, 0), (half, low + 0.5), (-half, low + 0.5)]).difference(unary_union(holes)), 0.25, "wood", RED, front=False, back=True)
    _doors(face.side(0, -0.1, 0.0), 0.0, 1.9, 2.95, tone("#3f6a52"))
    for x in (-3.85, 3.85):
        _doors(face.side(0, -0.1, 0.0), x, 1.45, 2.95, tone("#3a5a94"), 1)
    for x in (-half + 0.1, -2.35, 2.35, half - 0.1):
        H.block(face, x - 0.2, x + 0.2, -0.22, 0.05, 0.0, low - 0.2, "stone", STONE)
    # Inside: the shrine under two boards
    for x, y in ((-2.35, 6.4), (2.35, 6.4), (-2.35, 9.6), (2.35, 9.6)):
        H.column(m, x, y, 0.0, upper + 0.2, 0.2, "wood", RED, base=H.GRANITE)
    H.altar(m, 0.0, 9.4, 0.0, 3.4, 3.2)
    H.plaque(m, "有教無類", 0.0, 9.5, 3.4, 2.5, 0.62, 0.40)
    H.plaque(m, "萬世師表", 0.0, 9.5, 4.3, 2.9, 0.72, 0.46, ground=tone("#1f3a78"))
    H.block(m, -0.6, 0.6, 7.6, 7.9, 3.3, 3.4, "lamp", tone("#ffe9c4", 0.8), bottom=True, solid=False)
    # Lower roof, the band of lattice above it, upper roof
    x1, y0, y1 = 9.1, 0.2, deep - 0.2
    run = x1 - 6.0
    H.skirt_roof(m, -x1, x1, y0, y1, low + 0.12, run, upper - low - 0.65, lift=0.55, reach=3.4)
    a, b0, b1 = 6.0, y0 + run, y1 - run
    H.blocks(m, [(-a, a, b0, b0 + 0.25, low + 0.6, upper + 0.4), (-a, a, b1 - 0.25, b1, low + 0.6, upper + 0.4), (-a, -a + 0.25, b0, b1, low + 0.6, upper + 0.4), (a - 0.25, a, b0, b1, low + 0.6, upper + 0.4)], "wood", tone("#7d2a1c"))
    for at in (m.side(0, b0, 0.0), m.side(0, b1, 180.0)):
        H.blocks(at, [(x - 0.95, x + 0.95, -0.02, 0.0, upper - 0.42, upper + 0.02) for x in (-4.6, -2.3, 2.3, 4.6)], "wood", tone("#5f6a5a"), solid=False)
        H.blocks(at, [(x - 0.09, x + 0.09, -0.08, 0.0, upper - 0.55, upper + 0.2) for x in (-5.8, -3.45, -1.15, 1.15, 3.45, 5.8)], "wood", RED, solid=False)
    H.block(m, -0.42, 0.42, b0 - 0.16, b0 - 0.04, upper - 0.72, upper + 0.24, "wood", tone("#3a1a12"), bottom=True, solid=False)
    for i, letter in enumerate("大成殿"):
        H.sign(m, letter, 0.0, b0 - 0.16, upper + 0.04 - (i + 1) * 0.26, 0.24, H.GILT)
    top = H.hip_gable_roof(m, -a - 1.5, a + 1.5, b0 - 1.4, b1 + 1.4, upper + 0.05, ridge - upper, 1.7, lift=0.55, reach=3.0, crown=0.75, tail=1.0, ridge_height=0.5)
    _pagoda(m, top)


def _pagoda(m, top: np.ndarray) -> None:
    """The small pagoda in the middle of the ridge and a dragon at each end."""
    m.lathe(top[len(top) // 2], [r for k in range(5) for r in ((0.24 - k * 0.035, k * 0.2), (0.30 - k * 0.04, k * 0.2 + 0.05), (0.15 - k * 0.02, k * 0.2 + 0.1))] + [(0.02, 1.3)], "plaster", tone("#b99a4a"), segments=8, solid=False)
    n = len(top)
    for a, b in ((n // 5, n // 5 + 5), (n - 1 - n // 5, n - 6 - n // 5)):
        path = np.array([top[a] * (1 - t) + top[b] * t + [0, 0, 0.12 + 0.20 * abs(np.sin(4.2 * t + 0.6)) + 0.45 * (1 - t) ** 3] for t in np.linspace(0, 1, 13)])
        H.ribbon(m, path, -0.28, 0.13, 0.07, "plaster", tone("#3f6aa8"), solid=False)
        H.ribbon(m, path, 0.12, 0.2, 0.05, "plaster", tone("#b5553a"), solid=False)


def _gate(m) -> None:
    """The Dacheng Gate: five fields behind two dragon columns, a roof in three parts, 18.4 m wide."""
    half, eave, porch = 9.2, 4.5, 2.4
    H.block(m, -half, half, -0.4, ROW, -1.8, 0.18, "stone", STONE)
    H.stairs(m, -half + 0.8, half - 0.8, -0.4, 0.0, 0.18, "stone", STONE, rise=0.1)
    f = m.side(0.0, porch, 0.0, 0.18)
    doors = [H.opening(0, 0.0, 2.0, 3.0), H.opening(-7.6, 0.0, 1.5, 2.8), H.opening(7.6, 0.0, 1.5, 2.8)]
    outline = Polygon([(-half, 0), (half, 0), (half, eave), (-half, eave)])
    H.panel(f, outline.difference(unary_union(doors)), 0.0, "plaster", WHITE, depth=0.22, back=True, edge=("wood", RED))
    H.blocks(f, [(x - 0.13, x + 0.13, -0.05, 0.0, 0.0, eave - 0.3) for x in (-8.6, -6.6, -6.0, -3.5, -2.9, -1.2, 1.2, 2.9, 3.5, 6.0, 6.6, 8.6)] + [(a, b, -0.04, 0.0, z, z + 0.16) for z in (1.05, 3.15) for a, b in ((-6.0, -1.2), (1.2, 6.0))], "wood", RED, bottom=True)
    H.panel(f, outline.intersection(Polygon([(-6.0, 0), (6.0, 0), (6.0, 1.05), (-6.0, 1.05)])).difference(unary_union(doors)), -0.02, "stone", tone("#b9b2a4"), depth=0.02, solid=False)
    for s in (-1, 1):  # windows of carved stone, green and red
        H.block(f, s * 4.7 - 0.62, s * 4.7 + 0.62, -0.07, 0.0, 1.45, 2.95, "wood", tone("#7d2a1c"), bottom=True, solid=False)
        H.panel(f, H.disc(s * 4.7, 2.2, 0.55, 8), -0.10, "stone", tone("#5f8f7f"), depth=0.03, solid=False)
        H.panel(f, H.disc(s * 4.7, 2.2, 0.36, 8), -0.12, "stone", tone("#c5b48f"), depth=0.02, solid=False)
        for x, wide, tall in ((0.0, 2.0, 3.0), (s * 7.6, 1.5, 2.8)):  # leaves open into the hall
            H.block(f, x + s * wide / 2 - 0.05, x + s * wide / 2 + 0.05, 0.22, 0.2 + wide / 2, 0.0, tall, "wood", RED)
        # Stone pillars, dragon columns, lions
        H.block(m, s * (half - 0.3) - 0.3, s * (half - 0.3) + 0.3, 0.1, 0.7, 0.18, eave + 0.1, "stone", STONE)
        H.block(m, *sorted((s * half, s * (half - 0.28))), 0.4, ROW - 0.4, 0.18, eave + 0.1, "plaster", tone("#b9c0bb"))
        H.block(m, s * 6.0 - 0.2, s * 6.0 + 0.2, 0.3, 0.7, 0.18, eave, "stone", STONE)
        H.temple_column(m, s * 2.8, 0.5, 0.18, eave - 0.2, 0.22, STONE, carved=True)
        H.lion(m, s * 1.7, 1.5, 0.18, -s)
        for x in (s * 2.8, s * 6.0):
            H.temple_column(m, x, ROW - 1.0, 0.18, eave - 0.2, 0.2)
    for x0, x1 in ((-9.0, -6.0), (-6.0, -2.8), (-2.8, 2.8), (2.8, 6.0), (6.0, 9.0)):
        for y in (0.5, ROW - 1.0):
            H.painted_beam(m, x0, x1, y, eave - 0.65)
    H.block(m, -0.36, 0.36, 0.22, 0.34, 3.15, 4.05, "wood", tone("#1f4a3a"), bottom=True, solid=False)
    for i, letter in enumerate("大成門"):
        H.sign(m, letter, 0.0, 0.22, 3.98 - (i + 1) * 0.28, 0.25, H.GILT)
    for x in (-7.6, -5.2, -4.0, -1.4, 1.4, 4.0, 5.2, 7.6):
        H.lantern(m, x, 1.4, eave - 0.25, 0.2, tone("#f0e2c0", 0.9))
    H.block(m, -half + 0.3, half - 0.3, 0.8, ROW - 0.6, eave + 0.05, eave + 0.12, "wood", tone("#4a1c12"), bottom=True)
    wall_y = (0.0, ROW)
    for x0, x1 in ((-half - 0.5, -5.9), (5.9, half + 0.5)):
        H.gable_roof(m, x0, x1, -1.2, ROW + 0.8, eave + 0.1, 2.0, crown=0.3, lift=0.0, tail=0.6, ridge_height=0.45, wall_y=wall_y)
    top = H.gable_roof(m, -6.1, 6.1, -1.35, ROW + 0.95, eave + 0.42, 2.25, crown=0.75, tail=1.0, ridge_height=0.5, wall_y=wall_y)
    _pagoda(m, top)


def _low_hall(at, length: float, deep: float, eave: float, front: str, rise: float = 1.5) -> None:
    """A plain long hall: white walls with green windows, or an open front of red columns and lattice doors."""
    H.block(at, 0.0, length, 0.0, deep, -1.8, 0.15, "stone", STONE)
    n = max(2, round(length / 3.6))
    edge = np.linspace(0.25, length - 0.25, n + 1)
    mid = (edge[:-1] + edge[1:]) / 2
    H.blocks(at, [(0.0, 0.3, 0.0 if front == "windows" else 1.8, deep, 0.1, eave + 0.1), (length - 0.3, length, 0.0 if front == "windows" else 1.8, deep, 0.1, eave + 0.1)], "plaster", WHITE)
    for turned in (False, True):
        f = at.side(length, deep, 180.0) if turned else at
        if front == "doors" and not turned:
            f = at.side(0.0, 1.8, 0.0)
            wide = edge[1] - edge[0]
            H.wall(f, (0.0, 0.15, length, eave + 0.1), [H.opening(x, 0.17, wide * 0.44, 2.3) for x in mid], "wood", tone("#5f2a20"), bars=(4, 5), frame=tone("#8a4a38"), pane=tone("#cbbf9f"), glass="plaster")
            for x in edge:
                H.column(at, x, 0.25, 0.15, eave - 0.1, 0.14, "wood", tone("#6a2a20"), base=H.GRANITE, segments=8)
            H.block(at, 0.0, length, 0.17, 0.33, eave - 0.35, eave - 0.05, "wood", tone("#5f2a20"), bottom=True)
        else:
            H.wall(f, (0.0, -1.0, length, eave + 0.1), [H.opening(length - x if turned else x, 1.15, 1.3, 1.25) for x in mid], "plaster", WHITE, reveal=0.14, bars=(6, 1), frame=tone("#3f5f4c"))
            H.block(f, 0.0, length, -0.05, 0.02, -1.0, 0.85, "stone", tone("#b0a898"))
    H.gable_roof(at, -0.15, length + 0.15, -0.8, deep + 0.5, eave, rise, crown=0.12, tail=0.25, ridge_height=0.35, decorated=False, pitch=0.42, gable=("plaster", WHITE), wall_y=(0.0, deep))


# --- court, terrace and plaza ----------------------------------------------------------------------------------

def _grounds(m, w: float) -> None:
    court = INNER - SIDE
    H.block(m, -court, court, ROW, DEEP, -1.8, 0.04, "brick", BRICK)
    white = tone("#cfc6b4")
    lines = [(-court, court, y, y + 0.3) for y in (ROW + 0.5, HALL_Y - 3.2, DEEP - 3.0)] + [(x - 0.15, x + 0.15, ROW, DEEP) for x in (-10.4, 10.4)]
    H.blocks(m, [(a, b, c, d, 0.0, 0.055) for a, b, c, d in lines], "stone", white, solid=False)
    H.block(m, -1.0, 1.0, HALL_Y - 5.0, HALL_Y - 3.9, 0.0, 0.06, "stone", white, solid=False)
    # Behind the main hall the land rises: a wall of pale blocks holds it, a white parapet stands on top
    H.block(m, -court, court, DEEP - 0.6, DEEP + 0.2, -1.0, 1.9, "stone_blocks", tone("#cfcbc0"))
    H.block(m, -court, court, DEEP - 0.35, DEEP - 0.05, 1.9, 3.1, "plaster", WHITE)
    H.block(m, -court, court, DEEP - 0.5, DEEP + 0.1, 3.1, 3.25, "roof_tiles", H.TILE_RED, bottom=True)
    # Terrace before the gate: old stone slabs around the pond, a dark balustrade, wide steps
    pond = Polygon(_pond())
    deck = Polygon([(-w, -EDGE), (w, -EDGE), (w, 0), (-w, 0)]).difference(pond)
    H.slab(m, deck.intersection(Polygon([(-16, -99), (16, -99), (16, 9), (-16, 9)])), -DROP - 0.8, 0.0, "stone", tone("#a08b78"))
    H.slab(m, deck.difference(Polygon([(-16, -99), (16, -99), (16, 9), (-16, 9)])), -DROP - 0.8, 0.02, "stone", tone("#a9a294"), top="grass", top_colour=tone("#55703a", 0.55))
    H.flat(m, pond, -0.45, "glass", H.WATER, solid=False)
    H.slab(m, pond.buffer(0.25).difference(pond), -1.8, 0.12, "stone", tone("#6f6a60"))
    dark = tone("#6b665c")
    around = np.array(pond.buffer(0.15, join_style="mitre").exterior.segmentize(2.0).coords)[:, :2]
    for a, b in zip(around, around[1:]):
        at, length = H.between(m, a, b)
        H.balustrade(at, [(0.0, 0.0, 0.1), (length, 0.0, 0.1)], 0.75, "stone", dark, post=0.7, thick=0.14)
    H.stairs(m, -8.0, 8.0, -EDGE, -DROP, 0.0, "stone", tone("#a49a8a"), run=0.36, rise=0.17)
    for s in (-1, 1):
        a, b = s * 8.0, s * (w - 0.2)
        H.balustrade(m, [(min(a, b), -EDGE + 0.15, 0.0), (max(a, b), -EDGE + 0.15, 0.0)], 0.95, "stone", dark, post=2.0)
        H.block(m, *sorted((a, b)), -EDGE - 0.02, -EDGE + 0.3, -DROP - 0.8, 0.05, "stone", dark)


def _paving(m, plaza: Polygon, low: float) -> None:
    """Grey slabs with single white ones, laid in the direction of the temple, and lamps with globes."""
    area = Polygon(m.local(*np.array(plaza.exterior.coords)[:, :2].T))
    dice = np.random.default_rng(1810)
    x0, y0, x1, y1 = area.bounds
    slabs = [Polygon([(x, y), (x + 2.4, y), (x + 2.4, y + 0.8), (x, y + 0.8)]) for x in np.arange(np.floor(x0), x1, 2.4) for y in np.arange(np.floor(y0), y1, 0.8) if dice.random() < 0.13]
    white = unary_union([s for s in slabs if area.contains(s)])
    H.flat(m, area.difference(white), low + 0.05, "stone", tone("#8f8f8d"))
    H.flat(m, white, low + 0.05, "stone", tone("#d2d0ca"))
    for x, y in [(s * x, y) for s in (-1, 1) for x, y in ((12.5, -18.0), (13.5, -34.0))] + [(-4.0, -52.0), (16.0, -52.0)]:
        if area.contains(H.spot(x, y)):
            m.lathe((x, y, low), [(0.12, 0), (0.12, 0.3), (0.05, 0.4), (0.04, 3.6)], "painted_metal", H.DARK, segments=8)
            for s in (-1, 1):
                m.beam((x, y, low + 3.5), (x + s * 0.6, y, low + 3.5), 0.05, 0.05, "painted_metal", H.DARK, solid=False)
                m.lathe((x + s * 0.6, y, low + 3.5), [(0.0, 0), (0.17, 0.08), (0.22, 0.22), (0.17, 0.38), (0.0, 0.45)], "lamp", tone("#fdf6e6", 0.9), segments=10, solid=False)


def build(frame, ground, features) -> Mesh:
    mesh = Mesh()
    plot = _place(features)
    m = plot.placed(mesh, _level(ground, plot, (-17, -20, -24)) + DROP + 0.05)  # the plaza keeps its height, the ground below the floors does not
    w = plot.width / 2
    _grounds(m, w)
    _gate(m)
    for s in (-1, 1):
        flank = w - 9.4
        _low_hall(H.Placed(m, -w if s < 0 else 9.4, 0.8, 0.0, 180.0), flank, ROW - 1.0, 3.3, "windows")
        side = m.side(-INNER + SIDE, ROW + 0.6, 270.0) if s < 0 else m.side(INNER - SIDE, DEEP, 90.0)
        _low_hall(side, DEEP - ROW - 0.6, SIDE, 3.0, "doors")
    _main_hall(m.side(0.0, HALL_Y, 0.0, FLOOR + 0.04))
    _paving(m, _plaza(features), -DROP)
    return mesh
