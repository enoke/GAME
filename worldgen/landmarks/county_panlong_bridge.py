"""攀龍吊橋: the footbridge over the 油羅溪 at 九芎坪, half way between 合興 and 內灣.

Its two ends come from the map, about 137 m apart and some 22 m above the bed of the river. No photo could be found:
gates, colours and the width of the deck are a plain guess after the other footbridges of the valley.
"""

from __future__ import annotations

import numpy as np

from ..mesh import Mesh
from . import _county_south as S
from . import _hsinchu_parts as H
from ._hsinchu_parts import tone

NAME = "攀龍吊橋"
POSITION = (24.70609, 121.17351)
REACH = 110.0
VIEW = ((24.70668, 121.17386), (24.70555, 121.17320))
SOURCES = [H.OSM]
ENDS = [(24.70555, 121.17320), (24.70664, 121.17383)]


def replaces(feature: dict) -> bool:
    return feature["kind"] == "highway" and feature["shape"] == "line" and feature["tags"].get("name") == NAME


def ends(frame, features) -> tuple[np.ndarray, np.ndarray]:
    line = next((np.asarray(f["points"], float)[:, :2] for f in features if replaces(f) and len(f["points"]) > 1), None)
    line = S.ring(frame, ENDS) if line is None else line
    return line[0], line[-1]


def build(frame, ground, features) -> Mesh:
    mesh = Mesh()
    a, b = ends(frame, features)
    S.cable_bridge(mesh, ground, a, b, half=0.8, towers=(0.03, 0.95), tower=8.5, legs=0.8, tower_colour=tone("#b9b4a8"), deck=("wood", tone("#7d6a55")), rails=tone("#8c3b32"),
                   cable=tone("#4c4e4d"), name=NAME, rise=1.2, posts=2.2, bed=lambda x, y: ground(x, y) - 3.0, pier=(tone("#a39d90"), 1.4))
    return mesh
