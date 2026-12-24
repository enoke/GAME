"""The chip plants of the Hsinchu Science Park, and storeys and colours for its hundreds of ordinary factories and offices.

Outlines come from the map. The companies do not publish the heights of their plants: the figures here are estimates
from the usual build-up of such a plant (machine floor, clean room, fan floor) and the age of each one.
"""

from __future__ import annotations

import zlib

import numpy as np
from shapely import prepare
from shapely.geometry import Point
from shapely.ops import unary_union

from ..mesh import Mesh
from . import _coast as C, _science_park as S

NAME = "新竹科學園區晶圓廠"
POSITION = (24.77200, 121.00950)
REACH = 2700.0  # the plants on the farthest corner of the park
SOURCES = [
    C.MAP,
    {"source": "台積電全球研發中心：地上 10 層、地下 7 層", "license": "facts only", "credit": "台灣積體電路製造股份有限公司", "url": "https://pr.tsmc.com/chinese/news/3044"},
]
PARK = "新竹科學園區"
# Name on the map and estimated height in metres. Plants for 300 mm wafers are taller than those for 200 mm.
PLANTS = {
    "P1": 38, "P2": 38, "P3": 38, "P4": 36, "P6": 35, "P7": 36, "P8": 38,
    "台積電三、四廠": 25, "台積電七廠": 24, "台積電八廠": 26, "聯華電子 8S廠": 25, "聯電8E": 25, "聯華電子": 28, "聯電": 24,
    "力晶半導體": 30, "力積電P3廠": 28, "旺宏電子五廠": 28, "世界先進": 25, "新唐科技": 23, "茂矽電子 二廠": 23, "漢磊三廠": 22, "鉅晶": 25,
}
WHITES = ["#f0f0ec", "#e4e6e6", "#d6d9da", "#ecebe4", "#c9cdcf", "#dfe3e6"]
KINDS = {"industrial", "factory", "manufacture", "office", "warehouse", "commercial"}
CAMPUS = {"太空計畫室高層廠房": ("4", "#e6e6e2"), "太空計畫室測試大樓": ("4", "#e6e6e2"), "研光大樓": ("4", "#dcd9d0"), "儀光大樓": ("4", "#dcd9d0"), "國家高速網路與計算中心新竹分部": ("5", "#d8d8d4")}


def _park(features):
    """The park, with the plants on its newest extension that the map draws as areas of their own."""
    areas = [C.polygon(f) for f in features if f["kind"] == "landuse" and f["shape"] == "area" and f["tags"].get("name", "").startswith((PARK, "TSMC"))]
    if not areas:
        return None
    whole = unary_union(areas).buffer(5)
    prepare(whole)
    return whole


def amend(features) -> None:
    """Flat roofs, white and grey walls, and the storeys that factories of the park usually have. Tags of the map are kept."""
    park = _park(features)
    if park is None:
        return
    for f in features:
        if f["kind"] != "building" or f["shape"] != "area" or f["type"] not in KINDS or not park.contains(Point(np.mean(np.asarray(f["points"], float)[:, :2], 0))):
            continue
        tags, area = f["tags"], C.polygon(f).area
        if tags.get("name") in PLANTS and area > 900:
            tags["plant"] = PARK  # names such as P1 occur elsewhere as well
        seed = zlib.crc32((tags.get("name") or repr(round(area))).encode())
        levels, colour = CAMPUS.get(tags.get("name"), (None, WHITES[seed % len(WHITES)]))
        if "height" not in tags:
            # A storey for machines is a third higher than one for flats, so a plant of four counts as five here.
            usual = 1 + seed % 2 if area < 350 else 3 + seed % 2 if area < 1500 else 5 + seed % 2
            tags.setdefault("building:levels", levels or str(min(usual, 3) if f["type"] == "warehouse" else usual))
        tags.setdefault("building:colour", colour)
        tags.setdefault("roof:shape", "flat")


def replaces(feature: dict) -> bool:
    return feature["kind"] == "building" and feature["tags"].get("plant") == PARK


def build(frame, ground, features) -> Mesh:
    mesh = Mesh()
    for f in features:
        if replaces(f) and _on_land(ground, f):
            shape, name = C.polygon(f), f["tags"]["name"]
            S.plant(mesh, shape, ground, PLANTS[name], name + str(round(shape.area)))
    return mesh


def _on_land(ground, feature) -> bool:
    """A building that a small scene cuts off stands beyond the edge, where ground() only repeats its last value."""
    p = np.asarray(feature["points"], float)[:, :2]
    return bool(np.ptp(np.asarray(ground(p[:, 0], p[:, 1]), float)) > 0)
