"""Yulao viewpoint on the pass at 1450 m: a timber deck over the valley with a small pavilion, and a walkway of planks along the road.

Built from one photo and the aerial picture; the sizes are read from both.
"""

from __future__ import annotations

import numpy as np
from shapely.geometry import Polygon

from ..mesh import Mesh
from . import _county_mountains as M
from . import _hsinchu_parts as H

NAME = "宇老觀景台"
POSITION = (24.667600, 121.282000)
VIEW = ((24.667590, 121.282000), (24.667700, 121.282300))
REACH = 60.0
SOURCES = [
    M.MAP, M.DTM, M.ORTHO,
    {"source": "宇老觀景台：木棧道、欄杆與涼亭照片（只用於比對）", "license": "facts only", "credit": "Wikimedia Commons", "url": "https://commons.wikimedia.org/wiki/File:%E5%AE%87%E8%80%81%E8%A7%80%E6%99%AF%E5%8F%B0.jpg"},
]
DECK = [(-1.4, 1.0), (3.6, 7.4), (6.2, 4.8), (9.0, 1.6), (6.6, -3.2)]  # the first edge lies along the road
PAVILION = (5.2, 1.3)
WALK = [(-1.6, -48.0), (-2.6, -40.0), (-3.4, -30.0), (-4.2, -22.0), (-4.6, -17.0)]  # beside the road
OPEN = [[(-2, 2), (4, 9), (22, 8), (26, -6), (8, -6)], [(-2, -49), (-5, -16), (8, -16), (10, -30), (8, -49)]]
ANCHORS = {"宇老觀景台": (3.8, -9.0), "宇老派出所": (-16.9, 15.4), "綠木頭": (0.6, -8.0)}
BROWN, FLOOR, ROOF = H.tone("#4a342b"), H.tone("#6b594c"), H.tone("#7f7f49")


def amend(features) -> None:
    M.clear(features, "county_yulao", ANCHORS, OPEN, ground=("natural", "heath"))


def site(frame, ground, features) -> list[dict]:
    return []


def replaces(feature: dict) -> bool:
    return False


def build(frame, ground, features) -> Mesh:
    mesh = Mesh()
    ox, oy = frame.to_local(*POSITION)
    ring = np.add(DECK, (ox, oy))
    edge = np.linspace(ring[0], ring[1], 7)
    z = float(np.max(ground(*edge.T))) + 0.08
    m = H.Placed(mesh, 0.0, 0.0, z, 180.0)  # map axes with the deck as height 0
    deck = Polygon(ring)
    H.slab(m, deck, -0.08, 0.0, "wood", FLOOR)
    H.slab(m, deck.difference(deck.buffer(-0.12)), -0.4, -0.08, "wood", BROWN)
    middle = ring.mean(0)
    for p in [middle, *(middle + (q - middle) * 0.95 for q in ring), *(middle + ((q + n) / 2 - middle) * 0.95 for q, n in zip(ring, np.roll(ring, -1, 0)))]:
        mesh.beam((*middle, z - 0.2), (*p, z - 0.2), 0.14, 0.22, "wood", BROWN) if p is not middle else None
        foot = float(ground(*p)) - 0.8
        mesh.box((*p, foot), (0.24, 0.24, max(z - 0.1 - foot, 0.3)), "wood", BROWN)
    side = np.array([-(ring[1] - ring[0])[1], (ring[1] - ring[0])[0]]) / np.hypot(*(ring[1] - ring[0]))
    H.slab(mesh, Polygon([ring[0], ring[1], ring[1] + side * 0.35, ring[0] + side * 0.35]), float(np.min(ground(*edge.T))) - 0.6, z, "concrete", H.CONCRETE)
    M.palisade(m, [(*p, 0.0) for p in [*ring[1:], ring[0]]], BROWN)
    # Pavilion: six posts, a bell of a roof with yellow-green tiles, benches between the posts
    c = np.add(PAVILION, (ox, oy))
    a = np.radians(np.arange(6) * 60 + 30)
    around = lambda r, z: np.c_[c[0] + r * np.cos(a), c[1] + r * np.sin(a), np.full(6, z)]
    for p in around(1.75, 0.0):
        m.lathe(p, [(0.11, 0), (0.1, 2.55)], "wood", BROWN, segments=10)
    for p, q in zip(around(1.75, 2.45), np.roll(around(1.75, 2.45), -1, 0)):
        m.beam(p, q, 0.12, 0.2, "wood", BROWN)
    for p, q in list(zip(around(1.6, 0.42), np.roll(around(1.6, 0.42), -1, 0)))[:4]:
        m.beam(p, q, 0.34, 0.08, "wood", FLOOR)
    rows = [(2.45, 2.42), (1.6, 2.85), (0.85, 3.4), (0.12, 4.05)]
    for (r0, z0), (r1, z1) in zip(rows, rows[1:]):
        for p, q, s, t in zip(around(r0, z0), np.roll(around(r0, z0), -1, 0), np.roll(around(r1, z1), -1, 0), around(r1, z1)):
            m.quad(p, q, s, t, "roof_tiles", ROOF)
            m.quad(t - [0, 0, 0.1], s - [0, 0, 0.1], q - [0, 0, 0.1], p - [0, 0, 0.1], "wood", BROWN)
            m.beam(p, t, 0.1, 0.12, "roof_tiles", ROOF, solid=False)
    m.lathe((*c, 3.98), [(0.16, 0), (0.22, 0.12), (0.06, 0.26), (0.13, 0.36), (0.0, 0.52)], "roof_tiles", ROOF, segments=12)
    # Walkway along the road
    line = H.stations(np.add(WALK, (ox, oy)), 33, smooth=False)
    run = np.gradient(line, axis=0)
    run /= np.hypot(*run.T)[:, None]
    side = np.c_[run[:, 1], -run[:, 0]] * 0.9  # to the right, over the valley
    walk = np.asarray(ground(*(line - side).T), float) + 0.1
    walk = np.convolve(np.pad(walk, 3, mode="edge"), np.ones(7) / 7, mode="valid")
    walk = np.maximum(walk, np.max([ground(*(line + side * s).T) for s in (-1, 0, 1)], 0) + 0.05)
    _, right = M.gangway(mesh, ground, line, walk, 0.9, "wood", FLOOR, ("wood", BROWN), posts=3.0)
    for k in range(0, 32, 4):
        M.palisade(mesh, [right[k], right[k + 4]], BROWN)
    at = ring[4] + (middle - ring[4]) * 0.16
    M.board(mesh, lambda p, q: z, *at, 325.0, ["宇老觀景台"], width=2.0, height=0.5, foot=1.25, size=0.3)
    return mesh


def trees(frame, features) -> list[dict]:
    ox, oy = frame.to_local(*POSITION)
    return [{"species": s, "x": ox + x, "y": oy + y, "height": h} for s, x, y, h in (("shrub", 7.0, -24.0, 2.2), ("shrub", 6.0, -31.0, 1.8), ("shrub", 6.5, -38.0, 2.4), ("broadleaf", 20.0, 2.0, 6.0))]
