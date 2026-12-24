"""Chung Hua, Hsuan Chuang and Yuanpei University in the hills of Xiangshan: storeys for their buildings and the names on the main ones.

Storeys that the map gives are kept. The others are estimates from the use and size of a building.
"""

from __future__ import annotations

import numpy as np
from shapely.ops import unary_union

from ..lettering import write
from ..mesh import Mesh
from . import _coast as C

NAME = "中華大學與玄奘大學"
POSITION = (24.76600, 120.94800)
REACH = 1700.0  # three campuses on neighbouring hills
SOURCES = [C.MAP]
UNIVERSITIES = ("中華大學", "玄奘大學", "元培醫事科技大學")
# Sign on the wall, and the building that carries it.
SIGNS = {"行政暨圖書資訊大樓 (L棟)": "中華大學", "圖書資訊大樓": "玄奘大學"}
STOREYS = {
    "工程一館 (E棟)": 6, "工程二館 (S棟)": 7, "體育館暨活動中心": 3, "華大宿舍勤樓 (一宿)": 6, "華大宿舍正樓 (四宿)": 7,
    "圖書資訊大樓": 7, "妙然樓": 5, "廣欽樓": 5, "行政中心": 4, "善導活動中心": 3, "學生宿舍": 6, "雲來會館": 4, "慈恩精舍": 2, "松筠軒": 1,
    "光寰大樓": 5, "光瀚圖書資訊大樓": 6, "光恩大樓": 6, "光禧大樓": 7, "光輝大樓": 5, "光宇大樓": 5, "集賢大樓": 6, "影醫館": 4, "光涵樂活館": 4,
}
CREAM = "#e2dbcb"


def _ours(features) -> list[dict]:
    """Buildings with a name on the grounds of the universities. Names such as 'student hostel' occur on every campus of the city."""
    grounds = unary_union([C.polygon(f).buffer(15) for name in UNIVERSITIES for f in C.named(features, name, "amenity") if f["shape"] == "area"])
    named = [f for f in features if f["kind"] == "building" and f["shape"] == "area" and (f["tags"].get("name") in STOREYS or f["tags"].get("name") in SIGNS)]
    return [f for f in named if grounds.contains(C.polygon(f).centroid)]


def amend(features) -> None:
    for f in _ours(features):
        tags = f["tags"]
        if tags["name"] in STOREYS:
            tags.setdefault("building:levels", str(STOREYS[tags["name"]]))
        tags.setdefault("building:colour", CREAM)
        tags.setdefault("roof:shape", "flat")


def replaces(feature: dict) -> bool:
    return False


def build(frame, ground, features) -> Mesh:
    """The names of the two universities, high on the longest wall that faces the entrance side."""
    mesh = Mesh()
    here = np.asarray(frame.to_local(*POSITION))
    for f in _ours(features):
        text = SIGNS.get(f["tags"]["name"])
        if text is None:
            continue
        shape = C.polygon(f).simplify(0.15)
        ring = np.asarray(shape.exterior.coords)[:, :2]
        ring = ring if shape.exterior.is_ccw else ring[::-1]
        floor, _ = C.floor_of(ground, shape)
        top = floor + 3.3 * float(f["tags"].get("building:levels", 6))
        toward = (here - ring[:-1].mean(0)) / np.hypot(*(here - ring[:-1].mean(0)))
        out = lambda a, b: np.array([b[1] - a[1], a[0] - b[0]]) / np.hypot(*(b - a))
        a, b = max(zip(ring[:-1], ring[1:]), key=lambda e: np.hypot(*(e[1] - e[0])) * (1 + out(*e) @ toward))
        size = min(2.4, np.hypot(*(b - a)) / 7)
        middle, foot = (a + b) / 2, top - size * 1.35 - 1.2
        mesh.box((*(middle + out(a, b) * 0.08), foot - size * 0.3), (size * 5.0, 0.2, size * 1.65), "plaster", C.WHITE, heading=C.heading(b - a) - 90, solid=False)  # dark letters vanish on windows
        write(mesh, text, (*(middle + out(a, b) * 0.2), foot), C.heading(out(a, b)), size, 0.14, colour=(0.10, 0.12, 0.13), font="kai")
    return mesh
