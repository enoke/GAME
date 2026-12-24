"""Baishi hanging bridge on the Syakaro trail: 145 m of planks between white ropes, high above the Sakayachin stream.

The map draws only 36 m of it. The aerial picture shows its line, and the trail reaches both banks at about 1,300 m,
which gives the published length.
"""

from __future__ import annotations

import numpy as np

from ..mesh import Mesh
from . import _county_mountains as M
from . import _hsinchu_parts as H

NAME = "白石吊橋"
POSITION = (24.554460, 121.227230)
VIEW = ((24.554390, 121.227990), (24.554430, 121.227400))
REACH = 100.0
SOURCES = [
    M.MAP, M.DTM, M.ORTHO,
    {"source": "白石吊橋：全長 145 公尺，距溪谷約 90 公尺", "license": "facts only", "credit": "農業部", "url": "https://www.moa.gov.tw/ws.php?id=2517160"},
    {"source": "橋面與鋼索照片（只用於比對）", "license": "facts only", "credit": "方格子 vocus", "url": "https://vocus.cc/article/63ba4cfcfd89780001aff89f"},
]
ENDS = np.array([(-73.8, 4.8), (71.2, -5.3)])  # metres from POSITION
SHIFT = np.array([(-73.0, 2.2), (37.0, 3.2)])  # from the ends that the map draws to the true ones


def amend(features) -> None:
    """Moves the ends of the bridge, and of the trails that meet it, up to where it really starts."""
    for f in features:
        if f["kind"] == "highway" and f["tags"].get("name") == NAME and f["shape"] == "line" and not f["tags"].get("landmark"):
            old = np.asarray([f["points"][0], f["points"][-1]], float)[:, :2]
            old = old[np.argsort(old[:, 0])]
            for g in features:
                if g["kind"] == "highway" and g["shape"] == "line" and g is not f and len(g["points"]) > 1:
                    for k in (0, -1):
                        for p, move in zip(old, SHIFT):
                            if np.hypot(*(np.asarray(g["points"][k], float)[:2] - p)) < 0.5:
                                g["points"][k] = (p + move).round(2).tolist()
            f["points"] = (old + SHIFT).round(2).tolist()
            f["tags"]["landmark"] = "county_baishi_bridge"


def replaces(feature: dict) -> bool:
    return feature["kind"] in ("highway", "man_made") and feature["tags"].get("name") == NAME


def build(frame, ground, features) -> Mesh:
    mesh = Mesh()
    a, b = ENDS + frame.to_local(*POSITION)
    M.hanging_bridge(mesh, ground, a, b, 1.1, 0.02, 9.0, post=None, title=NAME, cable=H.tone("#c3c5c2"), metal=H.tone("#8d9390"), deck=H.tone("#a06a58", 0.6), rail=None, spread=1.9, wind=7.0)
    return mesh
