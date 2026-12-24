"""The large teaching buildings and halls of residence: rows of windows in the right number and colour.

The ordinary builder gives tall buildings a skin of glass. These have tiled or concrete walls with single windows.
"""

from __future__ import annotations

import numpy as np
from shapely.geometry import Polygon

from ...mesh import Mesh
from . import parts as P

BEIGE, SAND, ASH, SLATE = (0.47, 0.41, 0.32), (0.52, 0.44, 0.31), (0.33, 0.33, 0.32), (0.15, 0.18, 0.21)
# Storeys from the map, colour and kind of wall from photos.
LOOKS = {"工程三館": (8, BEIGE, "facade"), "工程四館": (9, BEIGE, "facade"), "工程五館": (10, BEIGE, "facade"), "工程六館": (7, ASH, "office"), "綜合一館": (11, BEIGE, "facade"), "管理二館": (6, BEIGE, "facade"),
         "科學三館": (9, ASH, "facade"), "科學二館": (5, P.CREAM, "facade"), "田家炳光電大樓": (8, SLATE, "facade"), "交映樓": (7, SLATE, "facade"), "電子資訊大樓": (8, P.PALE, "facade"), "人社三館": (6, SLATE, "office"),
         "研三舍": (11, BEIGE, "facade"), "研二舍": (8, BEIGE, "facade"), "學十二舍": (7, BEIGE, "facade"), "學生十三舍": (9, BEIGE, "facade"), "女二舍A棟": (10, SAND, "facade"), "女二舍B棟": (10, SAND, "facade")}
STOREY = 3.6  # metres, estimated


def builder(name: str):
    storeys, colour, surface = LOOKS[name]

    def build(m: Mesh, shape: Polygon, ground) -> float:
        floor, foot = P.levels(shape, ground)
        top = P.block(m, shape, foot, floor, storeys, STOREY, surface, colour, parapet=1.1)
        # The room with the lifts and tanks stands on the roof, near the middle of the plan.
        spot = shape.buffer(-4.0)
        spot = shape.representative_point() if spot.is_empty else spot.representative_point()
        side = P.faces(shape)[0]
        turn = float(np.degrees(np.arctan2(side.u[1], side.u[0])))
        room = min(8.0, 1.6 * shape.exterior.distance(spot))
        if room > 3:
            m.box((spot.x, spot.y, top), (room, room * 0.7, 3.4), "concrete", colour, heading=-turn)
        return top

    return build
