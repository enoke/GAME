"""The two footbridges over 寶山水庫 on the walk round the lake: 寶湖吊橋 and 碧湖吊橋.

Their ends are taken from the map. Photos show gates faced with round river stones, a brown deck of boards, rails of wire mesh between pale posts,
and that one gate of 碧湖吊橋 stands in the water; which gate of the other bridge does so could not be seen. No bridge of the name 三峰 is on the map:
三峰 is the village next to the lake.
"""

from __future__ import annotations

import numpy as np

from ..mesh import Mesh
from . import _county_south as S
from . import _hsinchu_parts as H
from ._hsinchu_parts import tone

NAME = "寶山水庫吊橋"
POSITION = (24.74800, 121.04930)
REACH = 350.0
VIEW = ((24.74950, 121.04627), (24.74818, 121.04709))
SOURCES = [
    H.OSM,
    {"source": "寶湖吊橋全長 172 公尺、寬 1.2 公尺", "license": "facts only", "credit": "微笑台灣", "url": "https://smiletaiwan.cw.com.tw/article/1083"},
]
BRIDGES = {  # ends, places of the gates as shares of the length, height of the gates above the deck
    "寶湖吊橋": (((24.74944, 121.04631), (24.74818, 121.04709)), (0.05, 0.93), 9.6),
    "碧湖吊橋": (((24.74690, 121.05214), (24.74766, 121.05232)), (0.05, 0.84), 6.2),
}
STONES, POSTS = tone("#b09880"), tone("#c9c3a4")


def replaces(feature: dict) -> bool:
    return feature["kind"] == "highway" and feature["shape"] == "line" and feature["tags"].get("name") in BRIDGES


def ends(frame, features, name: str) -> tuple[np.ndarray, np.ndarray]:
    line = next((np.asarray(f["points"], float)[:, :2] for f in features if replaces(f) and f["tags"]["name"] == name and len(f["points"]) > 1), None)
    line = S.ring(frame, BRIDGES[name][0]) if line is None else line
    return line[0], line[-1]


def build(frame, ground, features) -> Mesh:
    mesh = Mesh()
    bed = lambda x, y: ground(x, y) - 11.0  # the bed of the lake is dug out later
    for name, (_, towers, tall) in BRIDGES.items():
        a, b = ends(frame, features, name)
        S.cable_bridge(mesh, ground, a, b, half=0.62, towers=towers, tower=tall, legs=0.85, tower_colour=STONES, tower_surface="cobble", deck=("wood", tone("#6b4c3a")), rails=POSTS,
                       cable=tone("#3c3d3c"), crossbar=False, rise=1.1, posts=2.0, net=True, bed=bed, pier=(tone("#a39a88"), 1.5))
    return mesh
