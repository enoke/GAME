"""Guanwu waterfall at the end of its trail. The shared code cuts the ledge and hangs the water; here are the rock beside it and the foot bridge before it.

The height data allows a drop of 18 m, the real fall is said to be a little over 30 m. A taller one would end in a pit below the valley.
"""

from __future__ import annotations

import numpy as np

from ..mesh import Mesh
from . import _county_mountains as M
from . import _hsinchu_parts as H

NAME = "觀霧瀑布"
POSITION = (24.495616, 121.121650)
VIEW = ((24.495427, 121.121778), (24.495544, 121.121611))
REACH = 32.0
SOURCES = [
    M.MAP, M.ORTHO,
    {"source": "觀霧瀑布：高約 30 餘公尺（引自搜尋結果的摘要，原頁未核對）", "license": "facts only", "credit": "林業及自然保育署", "url": "https://recreation.forest.gov.tw/"},
]
# Ribs of rock on both sides of the water: middle, half depth, half length along the ledge
RIBS = [(-7.0, 13.5, 5.2, 9.0), (-7.0, -19.0, 5.4, 8.0)]
BRIDGE = [(4.3, -30.5), (11.7, -25.5)]
OPEN = [[(-10, -20), (-10, 13), (3, 14), (14, 2), (24, -12), (24, -22), (18, -34), (4, -36), (-7, -36)]]
ANCHORS = {"觀霧瀑布": (0.0, 0.0)}
# The map lets the brook end on ground that lies above the pool, and the water below the fall would be lifted to it. It leaves by the lower side of the valley
MOUTH, OUTLET, DROP = (0.6, -66.0), (-2.0, -55.0), 18.0


def amend(features) -> None:
    M.clear(features, "county_guanwu_waterfall", ANCHORS, OPEN, ground=("natural", "scree"))
    falls = [np.asarray(f["points"], float)[0, :2] for f in features if f["type"] == "waterfall" and f["tags"].get("name") == NAME]
    for f in features if falls else ():
        if f["type"] == "waterfall" and f["tags"].get("name") == NAME:
            f["tags"].setdefault("height", str(DROP))
        elif f["kind"] == "waterway" and f["shape"] == "line" and np.hypot(*(np.asarray(f["points"][-1], float)[:2] - falls[0] - MOUTH)) < 5:
            f["points"] = [*f["points"][:-1], (falls[0] + OUTLET).round(2).tolist()]


def site(frame, ground, features) -> list[dict]:
    return []


def replaces(feature: dict) -> bool:
    return False


def build(frame, ground, features) -> Mesh:
    mesh = Mesh()
    ox, oy = frame.to_local(*POSITION)
    theta = np.linspace(0, 2 * np.pi, 40, endpoint=False)
    s, c = np.sin(theta), np.cos(theta)
    for k, (x, y, deep, long) in enumerate(RIBS):
        plan = (np.abs(s / deep) ** 2.6 + np.abs(c / long) ** 2.6) ** (-1 / 2.6)
        rim = np.asarray(ground(ox + x + (plan + 1.5) * s, oy + y + (plan + 1.5) * c), float)
        low, high = float(rim.min()) - 1.5, float(rim.max())
        share = np.r_[0, np.linspace(0.05, 1, 15)][:, None]
        # The front falls away below the brink, the back runs into the forest floor.
        top = np.maximum(high - 3.5 * np.clip(s, 0, 1) - 4.0 * np.abs(c) ** 3, rim + 0.3)
        M.tower(mesh, ox + x, oy + y, theta, plan * (1.12 - 0.25 * share), low + share * (top - low), 51 + k, column=4.0, bed=3.0, strength=0.8, ochre=0.05, green=0.55)
    random = np.random.default_rng(12)
    spots = np.c_[random.uniform(-3, 16, 44), random.uniform(-20, 8, 44)] + [ox, oy]
    M.boulders(mesh, ground, spots, random.uniform(0.6, 2.4, 44), 13)
    for x, y, axes, turn in ((-1.5, 4.5, (2.6, 1.9, 1.5), 30), (6.5, -14.5, (3.0, 2.2, 1.7), 110), (8.0, -2.0, (1.8, 1.4, 1.0), 70)):
        M.stone(mesh, (ox + x, oy + y, float(ground(ox + x, oy + y)) + 0.35 * axes[2]), axes, turn, int(turn), M.ROCK[turn % 5])
    a, b = np.add(BRIDGE, (ox, oy))
    line = a + np.linspace(0, 1, 15)[:, None] * (b - a)
    ends = float(ground(*a)), float(ground(*b))
    share = np.linspace(0, 1, 15)
    z = ends[0] + (ends[1] - ends[0]) * share + 0.1 + 0.55 * np.sin(np.pi * share)
    z = np.maximum(z, np.asarray(ground(*line.T), float) + 0.1)
    for edge in M.gangway(mesh, ground, line, z, 0.8, "wood", H.tone("#6f5a49"), ("wood", M.BEAM), posts=0):
        for p, q in ((0, 5), (5, 9), (9, 14)):
            M.palisade(mesh, [edge[p], edge[q]], H.tone("#5e4636"), bay=2.4)
    M.board(mesh, ground, ox + 6.0, oy + 8.0, 120.0, ["觀霧瀑布"], width=1.2, height=0.42)
    return mesh
