"""The footbridge 細茅埔吊橋 over the lake of Emei, built in 1960: two gates of grey washed stone, a deck of boards, yellow-brown rails, red wind ropes."""

from __future__ import annotations

import numpy as np

from ..mesh import Mesh
from . import _county_south as S
from . import _hsinchu_parts as H
from ._hsinchu_parts import tone

NAME = "細茅埔吊橋"
POSITION = (24.68385, 120.98807)
VIEW = ((24.68452, 120.98850), (24.68343, 120.98774))
SOURCES = [
    H.OSM,
    {"source": "細茅埔吊橋：民國 49 年興建", "license": "facts only", "credit": "yam 旅遊、滿分的旅遊札記（照片只供觀看）", "url": "https://fullfenblog.tw/"},
]
ENDS = [(24.68344, 120.98774), (24.68426, 120.98840)]  # towards the temple, towards the village
STONE, ROPE = tone("#a6a49c"), tone("#a8402f", 0.8)
CLEAR = 8.5  # metres between the water and the deck, estimated from photos
WATER = 66.6


def _line(frame, features) -> np.ndarray:
    ends = S.ring(frame, ENDS)
    for f in features:
        if f["kind"] == "highway" and f["shape"] == "line" and f["tags"].get("name") == NAME:
            p = np.asarray(f["points"], float)[:, :2]
            if np.hypot(*(p.mean(0) - ends.mean(0))) < 80:
                return p[[0, -1]] if np.hypot(*(p[0] - ends[0])) < np.hypot(*(p[-1] - ends[0])) else p[[-1, 0]]
    return ends


def _levels(ground, line) -> tuple[float, float]:
    """The deck ends on the height of the bank, but never lower than the bridge hangs over the lake."""
    u = (line[1] - line[0]) / np.hypot(*(line[1] - line[0]))
    return tuple(max(float(ground(*(p + v * 5.0))), WATER + CLEAR) for p, v in ((line[0], -u), (line[1], u)))


def site(frame, ground, features) -> list[dict]:
    """A level place behind each gate, with a slope that leads up to it."""
    line = _line(frame, features)
    u = (line[1] - line[0]) / np.hypot(*(line[1] - line[0]))
    n = np.array([-u[1], u[0]])
    ring = lambda p, v: [(p + n * a + v * b).tolist() for a, b in ((-2.6, 0.5), (2.6, 0.5), (2.6, 7.0), (-2.6, 7.0))]
    return [{"ring": ring(p, v), "height": z - 0.06, "fade": 14.0} for p, v, z in zip(line, (-u, u), _levels(ground, line))]


def replaces(feature: dict) -> bool:
    return feature["kind"] == "highway" and feature["tags"].get("name") == NAME


def _blossoms(m, y: float, low: float) -> None:
    """Reliefs of tung flowers on the stone of the gates."""
    for x, z, r in ((-0.05, 1.2, 0.20), (0.10, 1.75, 0.16), (-0.12, 2.25, 0.14)):
        for k in range(5):
            a = 2 * np.pi * k / 5
            H.panel(m, H.disc(x + r * 0.55 * np.cos(a), low + z + r * 0.55 * np.sin(a), r * 0.42, 7), y - 0.03, "stone", tone("#e9e6da"), depth=0.03, solid=False)
        H.panel(m, H.disc(x, low + z, r * 0.2, 6), y - 0.045, "stone", tone("#b8573a"), solid=False)


def build(frame, ground, features) -> Mesh:
    mesh = Mesh()
    line = _line(frame, features)
    level = _levels(ground, line)
    S.cable_bridge(mesh, ground, line[0], line[1], half=0.95, towers=(0.02, 0.98), tower=7.2, legs=0.85, tower_colour=STONE, tower_surface="stone", deck=("wood", tone("#8a6f52")), rails=tone("#b98a45"), cable=ROPE, posts=1.8, net=True, guard=True, level=level, rise=0.9, sag=5.2)
    at, length = H.between(mesh, *line)
    for k, turn, z in ((0.02 * length, 90.0, level[0]), (0.98 * length, 270.0, level[1])):
        face = at.side(k + (-0.36 if turn == 90.0 else 0.36), 0.0, turn)
        H.block(face, -0.85, 0.85, -0.10, 0.0, z + 3.05, z + 3.55, "stone", tone("#3a3d3c"), bottom=True, solid=False)
        S.letters(face, NAME[::-1], 0.0, -0.11, z + 3.16, 0.27, tone("#d9bd62", 0.9), "kai", width=1.5)
        for s in (-1, 1):
            _blossoms(H.Placed(face, s * 1.5, 0.0, 0.0, 180.0), 0.0, z)
    return mesh
