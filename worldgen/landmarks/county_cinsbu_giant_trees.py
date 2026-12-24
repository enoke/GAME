"""The giant cypresses of Cinsbu, along the loop in the eastern part of the forest reserve.

The places are those of the map. Only the height of the King is published. All girths, and the heights of the
others, are estimates by eye from photos of the trail.
"""

from __future__ import annotations

from ..mesh import Mesh
from . import _county_mountains as M

NAME = "鎮西堡巨木群"
POSITION = (24.540000, 121.295500)
VIEW = ((24.540260, 121.294800), (24.540300, 121.294970))
REACH = 330.0
SWITCH = 260.0
SOURCES = [
    M.MAP, M.DTM,
    {"source": "巨木的泰雅語名稱、圍籬與步道", "license": "facts only", "credit": "Taiwan Trails and Tales", "url": "https://taiwantrailsandtales.com/2024/10/26/zhenxibao-cinsbu-giant-tree-grove/"},
    {"source": "國王神木：樹高 35 公尺以上", "license": "facts only", "credit": "方格子 vocus", "url": "https://vocus.cc/article/690601ecfd897800012b8f9c"},
]
TREES = [  # name on the map, latitude, longitude, girth, height
    ("國王神木", 24.541496, 121.297743, 14.5, 36, {"label": ["賽互 波塔", "Sehu Buta"], "limbs": [(9.0, 70, 4.0, 0.42), (11.5, -75, 3.6, 0.46), (14.0, 170, 3.2, 0.40), (17.0, 20, 2.8, 0.36), (19.0, -140, 2.4, 0.34)]}),
    ("亞當神木", 24.540212, 121.294652, 8.6, 32, {"label": ["哈路斯", "Halus"]}),
    ("夏娃神木", 24.540300, 121.294970, 9.4, 31, {"label": ["人變鷹", "Wal-m'kuali"], "hollow": (0, 1.5, 0.75, 1.7)}),
    ("五福神木", 24.539530, 121.296191, 10.5, 30, {}), ("神木", 24.539946, 121.293914, 7.5, 30, {}),
    ("#1神木", 24.539476, 121.294670, 7.2, 30, {}), ("#2神木", 24.539717, 121.294617, 7.8, 31, {}), ("#3神木", 24.540577, 121.295036, 8.0, 32, {}),
    ("#4神木", 24.540612, 121.296085, 7.4, 29, {}), ("#5神木", 24.540434, 121.296425, 8.2, 31, {}), ("#17神木", 24.539124, 121.296441, 7.0, 28, {}), ("#18神木", 24.539356, 121.296166, 7.6, 30, {}),
]


def amend(features) -> None:
    M.quiet(features, {t[0] for t in TREES})
    M.glade(features, "county_cinsbu_giant_trees", TREES)


def replaces(feature: dict) -> bool:
    return False


def build(frame, ground, features) -> Mesh:
    mesh = Mesh()
    M.grove(mesh, frame, ground, features, TREES, 5400)
    return mesh


def build_far(frame, ground, features) -> Mesh:
    mesh = Mesh()
    M.grove(mesh, frame, ground, features, TREES, 5400, fence=False, detail=0.12)
    return mesh
