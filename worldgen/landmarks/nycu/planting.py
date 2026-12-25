"""Single trees that belong to the look of 交大, set after photographs: clipped ones beside the steps of 固態, the wood behind the wall of 北大門,
the tree in the court of 第二餐廳 and those before 工程三館, 中正堂 and 電子資訊大樓."""

from __future__ import annotations

import numpy as np
from shapely import STRtree
from shapely.geometry import LineString, Point, Polygon

from . import parts as P

MIDDLE = (272.56, -412.57)  # of the campus, in the coordinates used here
CLEARING = "worldgen:clearing"
# Species, place and height
TREES = [("clipped", 601.5, -475.6, 6.0), ("clipped", 596.0, -478.5, 4.6), ("clipped", 598.9, -481.2, 4.8), ("clipped", 599.5, -451.8, 4.2), ("clipped", 602.2, -470.1, 5.0), ("clipped", 605.5, -445.3, 4.4), ("clipped", 609.5, -447.0, 5.2),
         ("laurel", 449.0, -244.5, 17.0),
         ("broadleaf", 278.0, -346.0, 11.5), ("broadleaf", 272.5, -342.5, 10.5),
         ("banyan", 567.5, -139.0, 11.0),
         *(("juniper", x, y, high) for x, y, high in ((487, -349.5, 7.0), (491.5, -353, 8.0), (488.5, -357.5, 6.2), (494, -360, 7.4), (497.2, -355.8, 6.4))),
         *(("araucaria", x, y, high) for x, y, high in ((520, -403, 23), (524, -409.5, 25), (528.5, -404, 21), (532, -411, 24), (536, -407, 20)))]
COURT = [("broadleaf", 281.0, -126.3, 17.0),  # grows through the deck, its crown above the roofs
         ("date_palm", 526.0, -356.6, 5.2), ("date_palm", 533.2, -356.6, 6.0), ("date_palm", 540.6, -356.6, 5.6), ("date_palm", 552.4, -356.6, 6.2)]  # in the beds of 人社二館
GARDEN_WALK = [(513.0, -347.0), (502.0, -366.0)]  # clipped trees and low hedges along the garden side of the footway before 人社二館
ROW = [(697.0, -434.0), (712.5, -399.5)]  # slender trees with pale trunks between the pond and the road, 電子資訊大樓 behind them
GATE_WOOD = Polygon([(503, -110), (532, -116), (537, -130), (533, -140), (527, -158), (519, -158), (512, -150), (508, -138), (512, -128), (500, -119)])
CLEAR = [[(590, -476), (612, -478), (610, -469), (598, -463), (590, -466)]]  # no other tree before 固態


def _shift(features: list[dict]) -> np.ndarray | None:
    outline = P.campus(features)
    return None if outline is None else np.array(outline.centroid.coords[0]) - MIDDLE


def mark(features: list[dict]) -> None:
    """Areas that only the trees below may stand in. amend() may run again."""
    features[:] = [f for f in features if f["tags"].get(CLEARING) != "nycu"]
    shift = _shift(features)
    for ring in CLEAR if shift is not None else ():
        features.append({"kind": "worldgen", "type": "clearing", "shape": "area", "points": (np.array(ring + ring[:1], float) + shift).tolist(), "holes": [], "tags": {CLEARING: "nycu"}})


def trees(features: list[dict]) -> list[dict]:
    shift, turn, result = _shift(features), np.random.default_rng(31), []
    if shift is None:
        return result
    here = P.on_campus(features)
    taken = [P.area(f).buffer(2.5) for f in here if f["kind"] == "building" and f["shape"] == "area" and len(f["points"]) > 3]
    taken += [LineString([p[:2] for p in f["points"]]).buffer(2.4) for f in here if f["kind"] == "highway" and f["shape"] == "line" and len(f["points"]) > 1]
    taken += [P.area(f) for f in here if f["kind"] == "highway" and f["shape"] == "area" and len(f["points"]) > 3]
    blocked = STRtree(taken)

    def plant(species: str, x: float, y: float, high: float) -> None:
        x, y = np.array((x, y)) + shift
        if not len(blocked.query(Point(x, y), predicate="intersects")):
            result.append({"species": species, "x": float(x), "y": float(y), "height": float(high * turn.uniform(0.95, 1.05))})

    for tree in TREES:
        plant(*tree)
    line = P.K.along(GARDEN_WALK, 1.0)
    side = P.K.sideways(line)
    side = side * (-1 if side[0][0] > 0 else 1)  # to the west
    ahead = float(np.arctan2(*(line[-1] - line[0])[::-1]))
    for i in range(1, len(line), 5):
        plant("clipped", *(line[i] + side[i] * 4.4), turn.uniform(3.2, 4.2))
        for k in (i + 2, i + 3):
            if k < len(line):
                x, y = line[k] + side[k] * 2.6 + shift
                result.append({"species": "hedge", "x": float(x), "y": float(y), "height": 1.0, "turn": ahead})
    for p in P.K.along(ROW, 4.2):
        plant("poplar", *p, turn.uniform(9.0, 11.5))
    west, south, east, north = GATE_WOOD.bounds
    for x in np.arange(west, east, 6.0):
        for y in np.arange(south, north, 6.0):
            p = (x + turn.uniform(-1.8, 1.8), y + turn.uniform(-1.8, 1.8))
            if GATE_WOOD.contains(Point(p)):
                plant(str(turn.choice(["camphor", "banyan", "broadleaf", "acacia"], p=[0.35, 0.3, 0.2, 0.15])), *p, turn.uniform(10, 14.5))
    for x in np.arange(west, east, 2.8):  # closed down to the ground
        for y in np.arange(south, north, 2.8):
            p = (x + turn.uniform(-0.8, 0.8), y + turn.uniform(-0.8, 0.8))
            if GATE_WOOD.contains(Point(p)):
                plant("bush", *p, turn.uniform(2.2, 3.8))
    for species, x, y, high in COURT:
        result.append({"species": species, "x": float(x + shift[0]), "y": float(y + shift[1]), "height": high, "court": True})
    return result
