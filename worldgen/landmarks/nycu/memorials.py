"""At the gates and in the grass beyond 女二舍. Positions in campus metres."""

import numpy as np
from shapely.geometry import Polygon

from ..nthu import kit as K
from . import parts as P

RED, COAL, JADE = (0.38, 0.047, 0.032), (0.06, 0.043, 0.032), (0.04, 0.24, 0.18)


def temple(m: K.Campus, shape: Polygon, ground) -> float:
    """光明福德宮 faces the gate across 大學路. The tin awning shelters the open forecourt."""
    face = min(P.faces(shape), key=lambda f: sum(f.n))
    w, d = face.length, shape.area / face.length
    base, foot = P.levels(m, shape, ground)
    z = base + 0.1
    m.prism(shape.exterior.coords, foot, z, "tiles", (0.34, 0.21, 0.16))
    K.stairs(m, *face.at(w / 2), face.heading, w * 0.72, z, cheeks=False, landing=0.45)
    for x in (0.28, w - 0.28):
        face.box(m, x - 0.17, x + 0.17, -d, -2.5, z, z + 3.1, "tiles", RED)
        face.box(m, x - 0.08, x + 0.08, -0.3, -0.14, foot, z + 2.82, "painted_metal", RED)
    face.box(m, 0, w, -d, -d + 0.4, z, z + 3.15, "tiles", RED)
    face.box(m, 0.08, w - 0.08, -d, -2.5, z + 2.95, z + 3.15, "wood", COAL)
    face.box(m, -0.6, w + 0.6, -3, 0.68, z + 2.75, z + 2.87, "roof_metal", K.STEEL)
    for x in (1.1, w - 1.1):
        m.lathe(face.at(x, -2.78, z), [(0.32, 0), (0.32, 0.32), (0.22, 0.4), (0.22, 2.58), (0.34, 2.87), (0.34, 3)], "stone", P.GREY, segments=12)
        m.lathe(face.at(x + (0.7 if x < w / 2 else -0.7), -2.75, z + 2.05),
                [(0.08, 0), (0.2, 0.12), (0.23, 0.34), (0.19, 0.52), (0.05, 0.62), (0.04, 0.82)], "lamp", RED, segments=10, solid=False)
    face.box(m, w / 2 - 1.32, w / 2 + 1.32, -2.65, -2.47, z + 2.27, z + 2.89, "wood", COAL)
    K.paint(m, "光明福德宮", face.at(w / 2, -2.45, z + 2.39), face.heading, 0.39, K.GOLD, "kai")
    face.box(m, w * 0.32, w * 0.68, -d + 0.4, -d + 1.33, z, z + 1.04, "stone", K.PINK)
    face.box(m, w * 0.30, w * 0.70, -d + 0.39, -d + 1.40, z + 1.04, z + 1.13, "marble", K.PINK)
    m.lathe(face.at(w / 2, -d + 1, z + 1.13), [(0.2, 0), (0.15, 0.09), (0.32, 0.23), (0.28, 0.37), (0.33, 0.41)], "gold", K.GOLD, segments=12)
    # Swept tile courses between the ridge and the two eaves.
    for side, edge in ((1, -1.8), (-1, -d - 0.5)):
        rows = []
        for t in np.linspace(0, 1, 5):
            out = edge + (-d * 0.58 - edge) * t
            row = [face.at(w / 2 + u * (w / 2 + 0.63 - t * 0.58), out,
                           z + 3.06 + 1.76 * t ** 1.6 + 0.69 * abs(u) ** 5) for u in np.linspace(-1, 1, 13)]
            if rows:
                for a, b, c, e in zip(rows[-1], rows[-1][1:], row[1:], row):
                    m.quad(*([a, b, c, e][::side]), "roof_tiles", (0.42, 0.095, 0.035), solid=False)
            rows.append(row)
        for i in range(13):
            K.tube(m, [row[i] for row in rows], 0.115 if i in (0, 12) else 0.055, "roof_tiles", JADE if i in (0, 12) else RED)
        for a, b in zip(rows[0], rows[0][1:]):
            m.beam(a, b, 0.15, 0.18, "wood", RED, solid=False)
    ridge = np.array(rows[-1])
    K.tube(m, ridge, 0.18, "roof_tiles", JADE)
    K.tube(m, ridge + (0, 0, 0.2), 0.08, "gold", K.GOLD)
    for x, turn in ((0, -1), (w, 1)):
        arc = [face.at(x + turn * u, -d * 0.58, z + h) for u, h in ((-1.4, 5.1), (-0.55, 5.1), (0, 5.5), (0.23, 6.35))]
        K.tube(m, arc, 0.14, "roof_tiles", RED)
        K.tube(m, np.array(arc) + (0, 0, 0.18), 0.065, "gold", K.GOLD)
    return z + 6.6


def tomb(m: K.Campus) -> None:
    """盧源水墓 and the small 后土 stone. Approximate position from the close photograph."""
    face = P.Face((420, -706), (428, -710))
    stone = (0.30, 0.265, 0.175)
    line = np.array([face.at(x, o) for x, o in ((0, 0.7), (0, 0), (1.2, -0.6), (6.8, -0.6), (8, 0), (8, 0.7))])
    heights = m.at(*line.T)
    K.wall_along(m, line, heights - 0.8, heights + 0.43, 0.28, "stone_blocks", stone)
    K.wall_along(m, line, heights + 0.42, heights + 0.5, 0.34, "stone", stone)
    for x, text, w in ((4, "盧源水之墓", 0.88), (-1.85, "后土", 0.56)):
        z = m.at(*face.at(x, -0.22))
        ring = [(x - w / 2, z - 0.5), (x + w / 2, z - 0.5)]
        ring += [(x + 0.42 * w * np.cos(a), z + w * (0.70 + 0.28 * np.sin(a))) for a in np.linspace(0, np.pi, 9)]
        m.prism(face.ring(x - w, x + w, -0.26, 0.32), z - 0.75, z + 0.07, "stone", stone)
        for a, b, out in ((face.a, face.at(face.length), -0.12), (face.at(face.length), face.a, 0.34)):
            points = ring if out < 0 else [(face.length - s, h) for s, h in ring]
            K.plate(m, a, b, points, out, out - 0.11, "stone", stone)
        K.paint(m, text, face.at(x, -0.11, z + w * 0.73), face.heading, 0.108, (0.11, 0.09, 0.06), "kai", vertical=True)
        face.box(m, x - w * 0.64, x + w * 0.64, 0.18, 0.57, z - 0.34, z + w * 0.32, "stone", stone)
        face.box(m, x - w * 0.73, x + w * 0.73, 0.14, 0.61, z + w * 0.32, z + w * 0.42, "stone", P.TAN)
