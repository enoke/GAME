"""Single trees that belong to the look of the campus: banyans at the gate, plum trees around the grave, dense junipers along the way there,
cherry trees and hedges by the road east of the lake."""

from __future__ import annotations

import numpy as np
from shapely import STRtree
from shapely.geometry import LineString, Point, Polygon

from . import kit as K

PLUM = Polygon([(-431, 222), (-405, 232), (-370, 262), (-330, 288), (-318, 304), (-330, 322), (-372, 300), (-410, 268), (-438, 250)])
PLUM_GRAVE = Polygon(K.circle(-446.0, 196.0, 34.0, 24))
CHERRY = Polygon(K.circle(-475.0, -311.0, 32.0, 24))
GATE_ROAD = [(223, 626), (220, 623), (192, 586)]  # beyond the lawn begin the rows of UMBRELLAS
HALL_ROW = [(-13.0, 325.0), (-37.0, 350.0), (-68.0, 364.0)]  # 南洋杉 in front of the auditorium
PINES = Polygon([(-34, 582), (-60, 541), (-46, 531), (-30, 545), (-22, 575)])
PINES_LAKE = [(62, 452), (150, 459), (214, 425), (206, 388), (158, 408), (100, 416), (62, 424)]  # 松樹 between the road and the northern shore
PINES_LIBRARY = [(-1.0, 508.2), (6.5, 504.6), (13.5, 506.6), (22.5, 505.4), (31.0, 508.6), (-17.5, 518.0), (-24.0, 521.5)]  # tall and thin before 旺宏館
NORFOLK = [(-480.5, -92.0, 24), (-477.0, -95.4, 24), (117.0, 475.3, 16), (120.6, 480.0, 17), (124.2, 484.8, 15), (70.0, 585.0, 21), (73.5, 589.0, 20)]
# 南洋杉 below the tower of 人社院, before the corner of 工程一館 and east of 旺宏館, with their height
PINES_ROAD = [(-8, 478), (24, 478), (36, 500), (33, 515), (-4, 508), (-30, 540), (-50, 540), (-44, 518), (-20, 512), (-8, 500)]  # the tall trees around the front of 旺宏館 are pines
UMBRELLAS = [(87.0, 551.0, 8), (133.0, 523.0, 6.5), (128.5, 490.5, 6)]  # the rows between the lawn and the road to 化學館, and before 工程一館, with their height
JUNIPERS = [(-328.0, 380.0), (-328.0, 305.0), (-416.0, 236.0)]
HEDGE_ROAD = [(290.0, 334.0), (229.0, 249.0)]  # cherry trees behind the hedge on its western side
CLIPPED = [(-318.6, 435.8, 6.5), (-317.0, 407.6, 6.0), (-471.0, -80.2, 4.6), (-468.6, -77.8, 4.0), (-466.2, -75.4, 4.8), (-463.8, -73.0, 4.2)]  # junipers before 桌球館 and at the wall of 人社院
HEDGE_WALL = [(-469.0, -82.8), (-462.0, -75.8)]
CLEAR = [K.circle(-203.0, 497.0, 8.0, 12), K.circle(9.0, 486.0, 7.0, 12)]  # open lawn before 資電館, and the free sight of 旺宏館 from the road
CLEARING = "worldgen:clearing"
PALMS = [(-22.0, 157.0), (-31.0, 163.0), (-40.0, 169.0), (-50.0, 175.0), (-60.0, 181.0), (-71.0, 189.0)]


def name_trees(features: list[dict], shift: np.ndarray) -> None:
    """The trees that the map shows around the clock are clipped junipers, and those above the lake are pines."""
    features[:] = [f for f in features if (f["type"] != "grove" or "genus" not in f["tags"]) and f["tags"].get(CLEARING) != "nthu"]  # amend() may run again
    for ring in CLEAR:
        features.append({"kind": "worldgen", "type": "clearing", "shape": "area", "points": (np.array([*ring, ring[0]], float) + shift).tolist(), "holes": [], "tags": {CLEARING: "nthu"}})
    for ring, more in ((PINES_LAKE, {"height": "13"}), (PINES_ROAD, {})):
        features.append({"kind": "natural", "type": "grove", "shape": "area", "points": (np.array(ring + ring[:1], float) + shift).tolist(), "tags": {"genus": "Pinus", **more}})
    for f in features:
        if f["type"] == "tree_row":
            spot = np.mean([p[:2] for p in f["points"]], axis=0) - shift
            for x, y, high in UMBRELLAS:
                if np.hypot(*(spot - (x, y))) < 8:
                    f["tags"].update({"species": "Terminalia mantaly", "height": str(high)})
        if f["type"] == "tree" and f["shape"] == "point" and np.hypot(*(np.asarray(f["points"][0][:2]) - shift - (46.0, 458.0))) < 14:
            f["tags"].setdefault("species", "Juniperus chinensis")
            f["tags"].setdefault("height", "4")


def trees(frame, features: list[dict]) -> list[dict]:
    m, turn, result = K.Campus(frame, lambda x, y: np.zeros(np.shape(x))), np.random.default_rng(29), []
    near = [f for f in features if np.hypot(*(m.points(f).mean(axis=0) - (-170, 130))) < 1100]
    taken = [m.shape(f).buffer(2.5) for f in near if f["kind"] == "building" and f["shape"] == "area" and len(f["points"]) > 3]
    taken += [LineString(m.points(f)).buffer(2.4) for f in near if f["kind"] == "highway" and f["shape"] == "line" and len(f["points"]) > 1]
    taken += [m.shape(f) for f in near if f["kind"] == "highway" and f["shape"] == "area"]
    blocked = STRtree(taken)

    def plant(species: str, x: float, y: float, low: float, high: float) -> None:
        if len(blocked.query(Point(x, y), predicate="intersects")) or any(np.hypot(x - q[0], y - q[1]) < 3.2 for q in placed[-80:]):
            return
        placed.append((x, y))
        east, north = m.scene([x, y])
        result.append({"species": species, "x": float(east), "y": float(north), "height": float(turn.uniform(low, high))})

    placed: list[tuple] = []
    line = K.along(GATE_ROAD, 1.0)
    side = K.sideways(line)
    for s in (-1, 1):
        for i in range(8, len(line) - 4, 9):
            plant("banyan", *(line[i] + side[i] * s * turn.uniform(6.5, 8.0)), 8, 11)
    row = K.along(HALL_ROW, 4.6)
    for x, y in row:
        plant("araucaria", x, y, 11, 15)
    for x, y, high in NORFOLK:
        plant("araucaria", x, y, high, high * 1.12)
    for x, y, high in CLIPPED:
        plant("juniper", x, y, high, high * 1.05)
    ahead = np.arctan2(*(np.subtract(m.scene(HEDGE_WALL[1]), m.scene(HEDGE_WALL[0])))[::-1])
    for p in K.along(HEDGE_WALL, 0.9):
        east, north = m.scene(p)
        result.append({"species": "hedge", "x": float(east), "y": float(north), "height": 1.2, "turn": float(ahead)})
    for x, y in PINES_LIBRARY:
        plant("pine", x, y, 13.5, 16.5)
    for x, y in PALMS:
        plant("royal_palm", x, y, 6, 8)
    line = K.along(JUNIPERS, 1.0)
    side = K.sideways(line)
    for s in (-1, 1):
        for i in range(1, len(line) - 1, 4):
            plant("juniper", *(line[i] + side[i] * s * turn.uniform(3.6, 4.0)), 4.6, 6.6)
    line = K.along(HEDGE_ROAD, 1.0)
    side = K.sideways(line)
    ahead = np.arctan2(*(np.subtract(m.scene(line[-1]), m.scene(line[0])))[::-1])
    for s in (-1, 1):
        for p in line + side * s * 4.4:
            if not len(blocked.query(Point(p), predicate="intersects")):
                east, north = m.scene(p)
                result.append({"species": "hedge", "x": float(east), "y": float(north), "height": 1.15, "turn": float(ahead)})
    west = -1 if side[0][0] > 0 else 1
    for i in range(3, len(line) - 2, 6):
        plant("cherry", *(line[i] + side[i] * west * turn.uniform(7.0, 8.0)), 4.2, 5.4)
    for area, species, spacing, low, high in ((PLUM, "cherry", 6.0, 3.0, 4.5), (PLUM_GRAVE, "cherry", 7.5, 3.0, 4.5), (CHERRY, "cherry", 6.5, 4.0, 6.0), (PINES, "pine", 7.0, 8.0, 12.0)):
        x0, y0, x1, y1 = area.bounds
        for x in np.arange(x0, x1, spacing):
            for y in np.arange(y0, y1, spacing):
                p = (x + turn.uniform(-1.8, 1.8), y + turn.uniform(-1.8, 1.8))
                if area.contains(Point(p)):
                    plant(species, *p, low, high)
    return result
