"""Jianshi rock: the pointed blade on the tongue of land between two streams that gave its name to the township.

From the bridge in the north it is a slender spike, from the road in the west a broad block with a head and a
wooded back. Its height is an estimate from photos and from its shadow, about half of the "more than 50 m" of the
tourist pages. On the west bank stands the open Fuhui shrine, and by the river below it the second rock, called its mother.
"""

from __future__ import annotations

import numpy as np
from shapely.geometry import Point, box

from ..mesh import Mesh
from . import _county_mountains as M
from . import _hsinchu_parts as H

NAME = "尖石岩"
POSITION = (24.706698, 121.204950)
VIEW = ((24.707830, 121.204770), (24.706698, 121.204950))
REACH = 125.0
SOURCES = [
    M.MAP, M.DTM, M.ORTHO,
    {"source": "尖石岩：岩體外觀照片（只用於比對）", "license": "facts only", "credit": "Wikimedia Commons", "url": "https://commons.wikimedia.org/wiki/Category:Jianshi_Rock"},
]
HEIGHT = 24.0
MOTHER, SHRINE = (-1.5, 104.0), (-40.0, 63.0, 20.0)  # east, north in metres from the rock; the shrine looks to 20 degrees
OPEN = [[(-13, -14), (-16, 10), (-8, 24), (2, 44), (18, 40), (22, 14), (12, 2), (9, -10), (-2, -16)]]
ANCHORS = {"尖石岩": (0.0, 0.0), "土地公廟": (-37.0, 75.0), "鑛務課 551": (73.0, -122.0)}
PALE = tuple(H.tone(c) for c in ("#8f877b", "#857c70", "#7a7268", "#998f80", "#8b8274"))
WARM = tuple(H.tone(c) for c in ("#a08972", "#96806a", "#8b7a68", "#a5937e"))


def amend(features) -> None:
    M.clear(features, "county_jianshi_rock", ANCHORS, OPEN)


def _blade(mesh: Mesh, ground, x: float, y: float) -> None:
    n = 52
    theta = np.linspace(0, 2 * np.pi, n, endpoint=False)
    foot = np.asarray(ground(x + 9 * np.sin(theta), y + 9 * np.cos(theta)), float)
    share = np.r_[0, np.linspace(0.05, 1, 27)]
    base = float(foot.min()) - 2.5
    s, c = np.sin(theta), np.cos(theta)
    # The crest runs down from the head in the north towards the wooded back.
    height = base + share[:, None] * (float(np.median(foot)) + HEIGHT - base) - share[:, None] ** 3 * 5.0 * np.clip(-c, 0, 1)
    row = lambda known: np.interp(share, *np.array(known).T)[:, None]
    # Half widths: thin from east to west, broad from north to south; the head leans out to the north over a notch.
    east = row([(0, 5.4), (0.15, 4.9), (0.32, 4.3), (0.36, 3.7), (0.55, 3.2), (0.62, 2.5), (0.8, 1.5), (0.92, 0.7), (1, 0.15)])
    west = row([(0, 5.8), (0.2, 4.9), (0.4, 4.4), (0.45, 3.5), (0.65, 2.6), (0.7, 2.0), (0.88, 1.1), (1, 0.15)])
    north = row([(0, 6.2), (0.25, 5.6), (0.30, 5.0), (0.46, 4.4), (0.5, 4.5), (0.56, 6.0), (0.78, 6.3), (0.9, 5.0), (0.96, 3.6), (1, 2.2)])
    south = row([(0, 9.8), (0.3, 8.8), (0.36, 8.2), (0.6, 7.6), (0.66, 6.6), (0.82, 5.8), (0.93, 4.4), (1, 2.6)])
    radius = (np.abs(s / np.where(s > 0, east, west)) ** 2.2 + np.abs(c / np.where(c > 0, north, south)) ** 2.2) ** (-1 / 2.2)
    M.tower(mesh, x, y, theta, radius, height, 41, column=5.6, bed=3.4, strength=1.0, least=0.12, ochre=0.12, green=0.16, colours=PALE)


def _back(mesh: Mesh, ground, x: float, y: float) -> None:
    """The low overgrown ridge of rock behind the blade."""
    n = 30
    theta = np.linspace(0, 2 * np.pi, n, endpoint=False)
    shape = (np.abs(np.sin(theta) / 6.0) ** 2 + np.abs(np.cos(theta) / 12.0) ** 2) ** -0.5
    share = np.array([0, 0.25, 0.5, 0.75, 0.92, 1.0])
    low = np.asarray(ground(x + shape * np.sin(theta), y + shape * np.cos(theta)), float).min() - 1.5
    high = float(ground(x, y)) + 6.5
    height = low + share[:, None] * (high - low + 1.5 * np.cos(theta))
    M.tower(mesh, x, y, theta, shape * np.interp(share, [0, 0.5, 0.8, 1], [1.0, 0.86, 0.6, 0.3])[:, None], height, 47, column=4.0, bed=4.0, strength=0.7, least=0.4, green=0.9, wall=0.35, colours=PALE)


def _mother(mesh: Mesh, ground, x: float, y: float) -> None:
    """The bare block of rock at the bank: 16 m long, steep towards the water, its beds dipping along it."""
    n = 36
    theta = np.linspace(0, 2 * np.pi, n, endpoint=False)
    turn = theta - np.radians(18)
    shape = (np.abs(np.sin(turn) / 3.4) ** 2.6 + np.abs(np.cos(turn) / 8.2) ** 2.6) ** (-1 / 2.6)
    ring = np.asarray(ground(x + 4 * np.sin(theta), y + 4 * np.cos(theta)), float)
    share = np.array([0, 0.2, 0.4, 0.55, 0.7, 0.85, 0.95, 1.0])
    low, high = ring.min() - 2.5, np.median(ring) + 5.0
    height = low + share[:, None] * (high - low + 1.4 * np.cos(turn))
    M.tower(mesh, x, y, theta, shape * np.interp(share, [0, 0.4, 0.7, 0.9, 1], [1.0, 1.02, 0.95, 0.72, 0.45])[:, None], height, 53, column=3.6, bed=2.6, strength=0.7, least=0.6, ochre=0.45, green=0.28, colours=WARM)


def _shrine(mesh: Mesh, ground, x: float, y: float) -> None:
    """An open hall on red pillars with a tiled roof, a small altar inside and an iron rail towards the river."""
    w, d = 5.0, 8.0
    plan = H.Placed(Mesh(), x, y, 0.0, SHRINE[2]).world([(s, t, 0) for s in (-w, w) for t in np.linspace(0, d, 5)])
    z = np.asarray(ground(plan[:, 0], plan[:, 1]), float)
    m = H.Placed(mesh, x, y, float(np.median(z)) + 0.1, SHRINE[2])
    red, tiles = H.tone("#a63328"), H.tone("#6b4a3c")
    H.block(m, -w - 0.4, w + 0.4, -0.4, d + 0.4, float(z.min()) - m.origin[2] - 1.0, 0.0, "concrete", H.CONCRETE)
    for s in (-w, 0.0, w):
        for t in (0.0, d / 2, d):
            if not (s == 0.0 and t == d / 2):
                m.lathe((s, t, 0.0), [(0.15, 0), (0.15, 3.2)], "painted_metal", red, segments=10)
    for t in (0.0, d):
        H.block(m, -w, w, t - 0.09, t + 0.09, 2.95, 3.2, "painted_metal", red, bottom=True)
    M.pitched(m, -w - 1.0, w + 1.0, -1.1, d + 1.1, 3.25, 0.36, "x", "roof_tiles", tiles, under=M.BEAM)
    H.block(m, -1.9, 1.9, -0.14, -0.08, 2.35, 2.95, "painted_metal", H.tone("#c9cac6"), bottom=True)
    for k, letter in enumerate("祠惠福"):  # read from the right
        H.sign(m, letter, (k - 1) * 1.1, -0.14, 2.42, 0.42, H.tone("#2b2422"), "kai", depth=0.03)
    at = m.world([(0.0, d - 2.2, 0.0)])[0]
    small = H.Placed(mesh, at[0], at[1], m.origin[2], SHRINE[2])
    H.block(small, -1.5, 1.5, 0.0, 1.9, 0.0, 0.8, "stone", H.tone("#8c8780"))
    H.wall(small, (-1.3, 0.8, 1.3, 2.3), [H.opening(0.0, 0.95, 1.5, 1.05)], "plaster", red, y=0.35, reveal=0.5, filled=False)
    H.panel(small, H.opening(0.0, 0.95, 1.5, 1.05), 0.85, "plaster", H.tone("#7a1f18"))
    H.block(small, -1.3, 1.3, 0.86, 1.9, 0.8, 2.3, "plaster", red)
    M.pitched(small, -1.6, 1.6, 0.0, 2.1, 2.3, 0.5, "x", "roof_tiles", H.tone("#b5482f"), under=red)
    m.lathe((0.0, d - 3.1, 0.0), [(0.2, 0), (0.12, 0.25), (0.14, 0.6), (0.32, 0.8), (0.3, 1.0)], "painted_metal", H.tone("#7c6536"), segments=10)
    H.railing(m, [(-w, d, 0), (w, d, 0), (w, 0.6, 0)], 1.05, H.tone("#33393a"), bars=3)


def replaces(feature: dict) -> bool:
    return False


def build(frame, ground, features) -> Mesh:
    mesh = Mesh()
    x, y = M.spot(frame, features, NAME, *POSITION)
    _blade(mesh, ground, x + 1.0, y - 2.0)
    _back(mesh, ground, x + 1.5, y - 17.0)
    _mother(mesh, ground, x + MOTHER[0], y + MOTHER[1])
    _shrine(mesh, ground, x + SHRINE[0], y + SHRINE[1])
    # Concrete block of a former cableway at its foot, seen from the bridge
    at = (x + 4.5, y + 8.0)
    low = float(np.min(ground(at[0] + np.array([-5, 5, 0]), at[1] + np.array([0, 0, 4]))))
    H.block(H.Placed(mesh, *at, low, 10.0), -4.2, 4.2, 0.0, 4.5, -1.0, 2.6, "concrete", H.tone("#6f6d66"))
    random = np.random.default_rng(3)
    spots = np.c_[x + random.uniform(-14, 14, 26), y + random.uniform(-14, 26, 26)]
    M.boulders(mesh, ground, spots, random.uniform(0.6, 1.8, len(spots)), 9, PALE)
    return mesh


def trees(frame, features) -> list[dict]:
    """The wood on the back of the rock."""
    x, y = M.spot(frame, features, NAME, *POSITION)
    random = np.random.default_rng(8)
    result = []
    for angle in np.arange(80, 285, 13):
        r = random.uniform(1.15, 1.35)
        result.append({"species": "broadleaf", "x": x + 1.5 + 6.5 * r * np.sin(np.radians(angle)), "y": y - 19 + 12.5 * r * np.cos(np.radians(angle)), "height": random.uniform(6.5, 11)})
    rock = box(-7, -16, 9, 8)
    land = [(random.uniform(-14, 18), random.uniform(-12, 38)) for _ in range(60)]
    return result + [{"species": "shrub", "x": x + a, "y": y + b, "height": random.uniform(0.7, 1.7)} for a, b in land if not rock.contains(Point(a, b))]
