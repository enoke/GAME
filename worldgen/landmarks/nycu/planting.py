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
TREES = [("clipped", 598.0, -468.8, 4.6), ("clipped", 601.0, -475.0, 3.6), ("clipped", 596.0, -478.5, 4.1), ("clipped", 605.5, -445.3, 4.0), ("clipped", 609.5, -447.0, 4.6),
         ("camphor", 449.0, -244.5, 16.0),
         ("broadleaf", 278.0, -346.0, 11.5), ("broadleaf", 272.5, -342.5, 10.5),
         ("banyan", 567.5, -139.0, 11.0)]
COURT = ("sweetgum", 281.0, -126.3, 9.0)  # grows through the deck
ROW = [(698.6, -450.4), (712.0, -420.4)], [(725.3, -390.4), (730.0, -380.0)]  # slender trees between the road and 電子資訊大樓
GATE_WOOD = Polygon([(503, -110), (532, -116), (537, -130), (533, -140), (527, -158), (519, -158), (512, -150), (508, -138), (512, -128), (500, -119)])
CLEAR = [[(590, -476), (612, -478), (610, -469), (598, -463), (590, -466)]]  # no other tree before 固態


def _shift(features: list[dict]) -> np.ndarray | None:
    outline = P.campus(features)
    return None if outline is None else np.array(outline.centroid.coords[0]) - MIDDLE


def mark(features: list[dict]) -> None:
    """Areas that only the trees below may stand in. amend() may run again."""
    features[:] = [f for f in features if CLEARING not in f["tags"]]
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
    for line in ROW:
        for p in P.K.along(line, 7.5):
            plant("bald_cypress", *p, turn.uniform(7.5, 9.5))
    west, south, east, north = GATE_WOOD.bounds
    for x in np.arange(west, east, 6.0):
        for y in np.arange(south, north, 6.0):
            p = (x + turn.uniform(-1.8, 1.8), y + turn.uniform(-1.8, 1.8))
            if GATE_WOOD.contains(Point(p)):
                plant(str(turn.choice(["camphor", "banyan", "broadleaf", "acacia"], p=[0.35, 0.3, 0.2, 0.15])), *p, turn.uniform(10, 14.5))
    species, x, y, high = COURT
    result.append({"species": species, "x": float(x + shift[0]), "y": float(y + shift[1]), "height": high, "court": True})
    return result
