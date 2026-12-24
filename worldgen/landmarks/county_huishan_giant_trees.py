"""The giant cypresses of Huishan near Guanwu, five trees at the end of an old forest road.

Girths, diameters and heights are those of the forestry agency and of the map. The limbs are drawn by lot.
"""

from __future__ import annotations

from ..mesh import Mesh
from . import _county_mountains as M

NAME = "檜山巨木群"
POSITION = (24.504850, 121.093800)
VIEW = ((24.504372, 121.093563), (24.504265, 121.093557))
REACH = 120.0
SWITCH = 260.0
SOURCES = [
    M.MAP, M.DTM,
    {"source": "檜山巨木群步道：巨木編號、胸圍與樹高", "license": "facts only", "credit": "農業部林業及自然保育署", "url": "https://recreation.forest.gov.tw/"},
]
TREES = [  # name on the map, latitude, longitude, girth, height
    ("一號巨木", 24.504265, 121.093557, 16.3, 47, {"label": ["檜山巨木一號"]}), ("二號巨木", 24.504399, 121.094325, 17.2, 34, {"label": ["檜山巨木二號"], "limbs": [(8.0, 80, 3.6, 0.45), (10.5, -95, 3.8, 0.45), (13.0, 180, 3.0, 0.40), (15.5, 10, 2.6, 0.36)]}),
    ("三號巨木", 24.505158, 121.093758, 5.5, 26, {"label": ["檜山巨木三號"]}), ("四號巨木", 24.505319, 121.093697, 9.2, 33, {"label": ["檜山巨木四號"]}), ("五號巨木", 24.505180, 121.093408, 8.2, 30, {"label": ["檜山巨木五號"]}),
]


def amend(features) -> None:
    M.quiet(features, {t[0] for t in TREES})
    M.glade(features, "county_huishan_giant_trees", TREES)


def replaces(feature: dict) -> bool:
    return False


def build(frame, ground, features) -> Mesh:
    mesh = Mesh()
    M.grove(mesh, frame, ground, features, TREES, 940)
    return mesh


def build_far(frame, ground, features) -> Mesh:
    mesh = Mesh()
    M.grove(mesh, frame, ground, features, TREES, 940, fence=False, detail=0.12)
    return mesh
