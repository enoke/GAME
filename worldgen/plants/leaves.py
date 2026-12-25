"""Pictures of twigs and boughs. Every leaf is a small bent surface in space, at its real size, seen by an upright camera.

A picture shows one square metre or so of foliage. The stem starts in the middle of the lower edge. Beside its colour each
picture has a second one: which way the leaf faces there, how many leaves lie behind one another, and how glossy it is.
Colours are linear reflectance. What shines through a leaf is about as much again, see plant.gdshader.
"""

from __future__ import annotations

import io
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass, replace
from functools import lru_cache

import numpy as np
import requests
from PIL import Image
from scipy import ndimage
from scipy.spatial import ConvexHull

from ..colour import encode, luminance, to_linear
from ..config import USER_AGENT
from ..sources.http import request_json

SIDE = 512
FINE = 3  # painted this much larger
LEAF = 1.25  # The colours below are those of whole crowns. A single leaf is brighter, because a crown is full of shade.
AHEAD = np.array([0.0, 0.0, 1.0])  # towards the camera


@dataclass(frozen=True)
class Leaf:
    long: float  # metres
    wide: float  # share of the length
    colour: tuple[float, float, float]  # of the upper side
    outline: tuple[float, float] = (0.6, 0.75)  # how fast it widens from the stalk and from the tip
    lobes: tuple[tuple[float, float], ...] = ()  # angle and length of the parts of a lobed leaf
    young: tuple[float, float, float] | None = None  # colour of the leaves at the very tips
    pale: float = 1.45  # the lower side against the upper
    stalk: float = 0.18
    fold: float = 0.22  # both halves rise from the middle rib
    curl: float = 0.5  # the tip bends down, radians
    gloss: float = 0.5
    needle: bool = False  # a line and not a surface


@dataclass(frozen=True)
class Spray:
    """How a twig branches and carries its leaves."""

    leaf: Leaf
    long: float  # of the twig, in metres
    sides: int  # shoots on either side of the twig, both sides together
    gap: float  # metres between leaves along a shoot
    angle: float = 54.0  # between a twig and its shoots
    reach: float = 0.55  # length of the first shoot against the twig
    taper: float = 0.6  # how much shorter the last one is
    lean: float = 52.0  # between a shoot and its leaves
    ranks: int = 2  # rows of leaves along a shoot; 0 is a spiral
    start: float = 0.12  # share of a shoot without leaves
    plane: float = 0.5  # how far shoots leave the plane of the twig, radians
    droop: float = 0.0  # of the leaves
    hang: float = 0.0  # of the shoots
    loose: float = 0.45  # how far leaves turn away from the common direction
    bough: float = 1.5  # metres of the larger picture, 0 for none
    boughs: int = 11  # twigs on it
    loosely: float = 0.5  # shoots on each of these twigs, against those of a twig close up. Between them one looks into the dark of the crown
    twigs: int = 0  # compound leaves on a twig
    extra: int = 0  # 1 if every leaf is itself a twig with leaflets
    wood: tuple[float, float, float] = (0.065, 0.052, 0.034)
    thick: float = 0.0035


def _tint(colour, k):
    return tuple(c * k for c in colour)


BROAD = Leaf(0.085, 0.46, (0.036, 0.062, 0.020), (0.65, 0.8), young=(0.075, 0.105, 0.030), gloss=0.55)
FIR = Leaf(0.021, 0.10, (0.024, 0.042, 0.022), pale=1.7, stalk=0.0, gloss=0.35, needle=True)

# The first 13 keep their numbers: others use them too (the ferns under trees are number 11).
SPRAYS = {
    "broadleaf": Spray(BROAD, 0.56, 20, 0.024, plane=0.8),
    "banyan": Spray(Leaf(0.066, 0.52, (0.030, 0.050, 0.016), (0.6, 0.7), young=(0.080, 0.110, 0.030), gloss=0.75), 0.48, 22, 0.018, plane=0.9),
    "sweetgum": Spray(Leaf(0.105, 0.95, (0.045, 0.076, 0.022), lobes=((0, 1.0), (62, 0.86), (-62, 0.86)), young=(0.080, 0.090, 0.028), stalk=0.45, gloss=0.35), 0.62, 15, 0.040, plane=0.8, droop=0.35),
    "pinnate": Spray(Leaf(0.014, 0.36, (0.046, 0.080, 0.022), (0.5, 0.5), stalk=0.02, gloss=0.3, curl=0.1), 0.66, 34, 0.0052, angle=66, reach=0.24, taper=0.35, plane=0.15, lean=68, start=0.02, twigs=9, extra=1, bough=1.5, boughs=8, thick=0.003),
    "fir": Spray(FIR, 0.50, 18, 0.0022, angle=56, reach=0.50, taper=0.75, lean=64, plane=0.22, loose=0.4, start=0.02, bough=1.4, boughs=15),
    "pine": Spray(Leaf(0.085, 0.017, (0.030, 0.050, 0.022), pale=1.1, stalk=0.0, gloss=0.4, needle=True), 0.46, 17, 0.0013, angle=50, reach=0.46, taper=0.35, lean=26, ranks=0, start=0.45, plane=0.9, loose=0.6, bough=1.25, boughs=12),
    "bamboo": Spray(Leaf(0.145, 0.125, (0.058, 0.090, 0.026), (0.35, 0.9), stalk=0.03, curl=0.7, gloss=0.4, pale=1.3), 0.72, 24, 0.016, angle=52, reach=0.48, lean=34, start=0.40, plane=0.9, droop=0.8, hang=0.45, wood=(0.09, 0.10, 0.04), thick=0.002, bough=1.6, boughs=13),
    "palm": Spray(Leaf(0.80, 0.055, (0.036, 0.066, 0.018), (0.3, 0.8), stalk=0.0, curl=0.8, gloss=0.6), 3.9, 0, 0.018, lean=58, start=0.10, loose=0.30, droop=0.15, wood=(0.09, 0.11, 0.04), thick=0.022, bough=0),
    "cherry": Spray(Leaf(0.085, 0.48, (0.046, 0.076, 0.022), (0.7, 0.6), young=(0.080, 0.085, 0.030), gloss=0.35, stalk=0.25), 0.54, 16, 0.030, plane=0.8, droop=0.4, wood=(0.065, 0.046, 0.038), bough=1.25),
    "shrub": Spray(Leaf(0.048, 0.50, (0.040, 0.064, 0.021), (0.6, 0.6), young=(0.085, 0.110, 0.032), gloss=0.45), 0.36, 19, 0.014, plane=0.9, bough=0.85, thick=0.0025),
    "cypress": Spray(Leaf(0.015, 0.11, (0.050, 0.084, 0.024), stalk=0.0, gloss=0.2, needle=True), 0.48, 34, 0.0024, angle=62, reach=0.34, taper=0.3, lean=66, plane=0.6, bough=1.3, boughs=13, thick=0.002),
    "fern": None,
    "reed": None,
    "laurel": Spray(Leaf(0.115, 0.33, (0.027, 0.048, 0.017), (0.8, 0.8), young=(0.100, 0.115, 0.035), gloss=0.8), 0.56, 17, 0.013, ranks=0, start=0.50, lean=60, plane=0.9, loose=0.6),
    "camphor": Spray(Leaf(0.080, 0.44, (0.046, 0.078, 0.022), (0.6, 0.95), young=(0.110, 0.105, 0.030), gloss=0.7, stalk=0.3), 0.54, 19, 0.021, plane=0.8, droop=0.25),
    "acacia": Spray(Leaf(0.100, 0.115, (0.047, 0.068, 0.025), (0.5, 0.6), stalk=0.02, curl=0.7, fold=0.05, gloss=0.35, pale=1.05), 0.52, 22, 0.012, lean=44, plane=0.8, droop=0.3, boughs=13),
    "birch": Spray(Leaf(0.042, 0.72, (0.050, 0.084, 0.024), (0.5, 0.95), stalk=0.35, gloss=0.4), 0.42, 20, 0.017, plane=0.8, droop=0.55, hang=0.35, wood=(0.045, 0.030, 0.026), thick=0.002, bough=1.15),
    "linden": Spray(Leaf(0.080, 0.86, (0.042, 0.074, 0.021), (0.35, 0.8), stalk=0.4, gloss=0.3), 0.54, 16, 0.034, plane=0.7, droop=0.35),
    "cedar": Spray(Leaf(0.013, 0.16, (0.030, 0.052, 0.022), stalk=0.0, gloss=0.3, needle=True), 0.40, 34, 0.0007, angle=42, reach=0.46, taper=0.5, lean=36, ranks=0, start=0.0, plane=0.9, bough=1.15, boughs=13, wood=(0.05, 0.05, 0.028), thick=0.002),
    "larch": Spray(Leaf(0.026, 0.040, (0.055, 0.092, 0.030), stalk=0.0, gloss=0.2, needle=True), 0.50, 18, 0.0008, angle=58, reach=0.46, lean=62, ranks=0, start=0.03, plane=0.5, hang=0.25, loose=0.8, bough=1.3, boughs=14, thick=0.0025),
    "scale": Spray(Leaf(0.007, 0.42, (0.032, 0.054, 0.021), stalk=0.0, gloss=0.25, needle=True), 0.32, 40, 0.0009, angle=36, reach=0.40, taper=0.4, lean=24, ranks=0, start=0.0, plane=0.7, bough=0.72, boughs=17, wood=(0.035, 0.042, 0.020), thick=0.0014),
    "betel": Spray(Leaf(0.62, 0.095, (0.034, 0.066, 0.018), (0.2, 0.45), stalk=0.0, curl=0.35, gloss=0.6), 2.2, 0, 0.030, lean=52, start=0.08, loose=0.15, wood=(0.08, 0.10, 0.035), thick=0.018, bough=0),
    "tree_fern": Spray(Leaf(0.017, 0.34, (0.044, 0.080, 0.020), (0.3, 0.9), stalk=0.0, curl=0.2, gloss=0.35), 1.9, 60, 0.0055, angle=74, reach=0.30, taper=0.15, lean=72, plane=0.12, start=0.02, loose=0.2, wood=(0.05, 0.055, 0.02), thick=0.008, bough=0),
    "mat": Spray(Leaf(0.007, 0.42, (0.053, 0.051, 0.021), young=(0.088, 0.074, 0.028), stalk=0.0, gloss=0.2, needle=True), 0.32, 40, 0.0009, angle=36, reach=0.40, taper=0.4, lean=24, ranks=0, start=0.0, plane=0.7, bough=0.72, boughs=17, wood=(0.045, 0.040, 0.026), thick=0.0014),
    "bare": Spray(Leaf(0.007, 0.30, (0.070, 0.045, 0.034), stalk=0.0, gloss=0.3, needle=True), 0.60, 15, 0.035, angle=46, reach=0.55, taper=0.45, lean=22, plane=0.8, start=0.10, wood=(0.105, 0.086, 0.070), thick=0.0032),  # any tree in winter
}
LATER = ("mat", "bare")  # sprays of later: at the end, because the shape of every bough hangs on its place in the list
LAYERS = [n for n in SPRAYS if n not in LATER] + [n + "+" for n, spray in SPRAYS.items() if spray and spray.bough and n not in LATER] + [n + end for n in LATER for end in ("", "+")]


def _unit(v):
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)


def _path(start, way, long: float, hang: float, dice, steps: int = 7) -> np.ndarray:
    """A shoot that wavers a little and gives way to its weight."""
    points, way = [np.asarray(start, float)], np.asarray(way, float)
    for _ in range(steps - 1):
        way = _unit(way + dice.normal(0, 0.06, 3) + np.array([0, -hang * 1.6 / steps, 0]))
        points.append(points[-1] + way * long / (steps - 1))
    return np.array(points)


def _at(path: np.ndarray, t):
    """Place and direction at the shares t of a path."""
    k = np.clip(np.asarray(t, float), 0, 1) * (len(path) - 1)
    i = np.minimum(k.astype(int), len(path) - 2)
    step = path[i + 1] - path[i]
    return path[i] + step * (k - i)[..., None], _unit(step)


def _shoots(spray: Spray, dice, start, way, long: float, depth: int, thick: float, large: bool = False, part: int = 0) -> list:
    """The twig and everything that branches off it: path, radius, share of its length that bears no leaves, and which part of a large picture it is."""
    path = _path(start, way, long, spray.hang, dice)
    result = [(path, thick, spray.start if depth == 0 or not spray.sides else 0.55, part)]
    if depth == 0 or not spray.sides:
        return result
    count = spray.sides if depth == 1 else spray.twigs if depth == 1 + spray.extra else spray.boughs
    if large and depth == 1:
        count = max(3, round(count * spray.loosely))
    t = 0.10 + 0.86 * (np.arange(count) + dice.uniform(0.1, 0.8, count)) / count
    spots, ways = _at(path, t)
    for i in range(count):
        across = _unit(np.cross(ways[i], AHEAD)) * (1 if i % 2 else -1)
        off = dice.normal(0, spray.plane)
        side = across * np.cos(off) + AHEAD * np.sin(off)
        a = np.radians(spray.angle + dice.normal(0, 7)) * (1 - 0.25 * t[i])
        reach = (spray.reach if depth == 1 else 0.55 if depth == 1 + spray.extra else 0.48) * long * (1 - spray.taper * t[i]) * dice.uniform(0.75, 1.15)
        result += _shoots(spray, dice, spots[i], ways[i] * np.cos(a) + side * np.sin(a), reach, depth - 1, thick * 0.55, large, i + 1 if large and depth == 2 + spray.extra else part)
    return result


def _dress(spray: Spray, shoots: list, dice) -> tuple[np.ndarray, ...]:
    """Leaves of all shoots: foot, direction, the way the upper side faces, size, youth, part of the picture."""
    feet, ways, ups, sizes, ages, parts = [], [], [], [], [], []
    for path, _, bare, part in shoots:
        long = float(np.linalg.norm(np.diff(path, axis=0), axis=1).sum())
        n = max(2, int(long * (1 - bare) / spray.gap))
        t = bare + (1 - bare) * (np.arange(n) + 1) / n
        foot, ahead = _at(path, t)
        across = _unit(np.cross(ahead, AHEAD))
        if spray.ranks == 2:
            turn = np.where(np.arange(n) % 2 == 0, 0, np.pi) + dice.normal(0, 0.35 * spray.loose, n)
        else:
            turn = np.arange(n) * 2.39996 + dice.normal(0, 0.3, n)
        side = across * np.cos(turn)[:, None] + np.cross(across, ahead) * np.sin(turn)[:, None]
        lean = np.radians(spray.lean + dice.normal(0, 9, n)) * np.where(np.arange(n) == n - 1, 0.15, 1.0)
        way = _unit(ahead * np.cos(lean)[:, None] + side * np.sin(lean)[:, None] + np.array([0, -spray.droop, 0]) * dice.uniform(0.6, 1.3, n)[:, None])
        up = AHEAD * 0.8 + np.array([0, 0.35, 0]) + dice.normal(0, spray.loose, (n, 3))
        up = _unit(up - way * (up * way).sum(1, keepdims=True))
        whole = np.sin(np.pi * np.clip(0.18 + 0.72 * t, 0, 1)) if not spray.sides else 1.0  # the leaflets of a frond are longest in its middle
        feet.append(foot), ways.append(way), ups.append(up), sizes.append(dice.uniform(0.72, 1.12, n) * whole), ages.append(np.clip((t - 0.8) * 5, 0, 1) * dice.uniform(0, 1, n)), parts.append(np.full(n, part))
    return tuple(np.concatenate(v) for v in (feet, ways, ups, sizes, ages, parts))


@lru_cache(maxsize=None)
def plan(layer: str) -> tuple:
    """Shoots and leaves of a picture, and how many metres it is wide and high. Fronds fill a narrow picture, or their leaflets would have few pixels."""
    name, large = layer.rstrip("+"), layer.endswith("+")
    spray = SPRAYS[name]
    dice = np.random.default_rng(100 + LAYERS.index(layer))
    shoots = _shoots(spray, dice, (0, 0, 0), (0, 1, 0), spray.bough * 0.86 if large else spray.long, 1 + spray.extra + large, spray.thick * (2.4 if large else 1), large)
    leaves = _dress(spray, shoots, dice)
    tips = np.concatenate([leaves[0] + leaves[1] * (leaves[3] * spray.leaf.long * (1 + spray.leaf.stalk))[:, None]] + [s[0] for s in shoots])
    wide, high = 2.06 * float(np.percentile(np.abs(tips[:, 0]), 99.7)), 1.03 * float(np.percentile(tips[:, 1], 99.8))
    return shoots, leaves, np.array([wide, high] if not spray.bough else [max(wide, high)] * 2)


def span(layer: str) -> np.ndarray:
    """Width and height of a picture in metres."""
    return np.array({"fern": (0.85, 0.85), "reed": (1.9, 1.9)}[layer]) if SPRAYS[layer.rstrip("+")] is None else plan(layer)[2]


@lru_cache(maxsize=None)
def outline(layer: str, left: float, right: float) -> np.ndarray:
    """Corners, across and down the picture from 0 to 1, that enclose its leaves between two uprights. Half of a picture is empty, and drawing nothing takes time too."""
    if SPRAYS[layer.rstrip("+")] is None:
        return np.array([[left, 1], [right, 1], [right, 0], [left, 0]], float)
    spray, (shoots, (foot, way, up, size, *_), wide) = SPRAYS[layer.rstrip("+")], plan(layer)
    side, long = np.cross(way, up) * (spray.leaf.wide / 2), (size * spray.leaf.long)[:, None]
    spots = np.concatenate([foot + long * (way * (spray.leaf.stalk + t) + side * s) for t in (0, 0.5, 1) for s in (-1, 1)] + [path for path, *_ in shoots])
    spots = np.stack([spots[:, 0] / wide[0] + 0.5, 1 - spots[:, 1] / wide[1]], 1)
    middle = spots[np.abs(spots[:, 0] - 0.5) < 0.05]
    spots = np.concatenate([spots, np.stack([np.full(len(middle), 0.5), middle[:, 1]], 1)]).clip(0, 1)
    spots = spots[(spots[:, 0] >= left - 1e-9) & (spots[:, 0] <= right + 1e-9)]
    ring = spots[ConvexHull(spots, qhull_options="QJ").vertices]
    # Give up the shortest corner again and again: two neighbouring sides are drawn on until they meet.
    while len(ring) > 4:
        a, b = ring, np.roll(ring, -1, 0)
        back, on = a - np.roll(ring, 1, 0), b - np.roll(ring, -2, 0)
        cross = back[:, 0] * on[:, 1] - back[:, 1] * on[:, 0]
        way = b - a
        with np.errstate(divide="ignore", invalid="ignore"):
            t, s = (way[:, 0] * on[:, 1] - way[:, 1] * on[:, 0]) / cross, (way[:, 0] * back[:, 1] - way[:, 1] * back[:, 0]) / cross
            meet = a + back * t[:, None]
            area = np.abs(way[:, 0] * (meet - a)[:, 1] - way[:, 1] * (meet - a)[:, 0])
        # A little outside of the picture there is nothing to see, but the fold in the middle must stay.
        good = (t >= 0) & (s >= 0) & (meet >= [left - 1e-6 if left == 0.5 else -0.1, -0.1]).all(1) & (meet <= [right + 1e-6 if right == 0.5 else 1.1, 1.1]).all(1)
        if not good.any():
            break
        i = int(np.argmin(np.where(good, area, np.inf)))
        ring = np.delete(np.where((np.arange(len(ring)) == i)[:, None], meet[i], ring), (i + 1) % len(ring), 0)
    return ring


def _surface(leaf: Leaf, fine: float) -> tuple[np.ndarray, ...]:
    """Points of one leaf of length 1 lying flat: across, along, and how bright the picture is there. fine: distance between points."""
    if leaf.needle:
        along = np.arange(fine / 2, 1, fine)
        across = np.linspace(-0.5, 0.5, max(2, int(np.ceil(leaf.wide / fine)) + 1)) * leaf.wide
        x, y = (v.ravel() for v in np.meshgrid(across, along))
        return x * (1 - 0.6 * y**4), y, np.ones(len(x))
    x, y = (v.ravel() for v in np.meshgrid(np.arange(-0.6, 0.6, fine), np.arange(0, 1, fine)))
    if leaf.lobes:
        inside, rib = np.zeros(len(x), bool), np.zeros(len(x))
        for angle, long in leaf.lobes:
            c, s = np.cos(np.radians(angle)), np.sin(np.radians(angle))
            u, v = (x * c - (y - 0.12) * s) / long, ((y - 0.12) * c + x * s) / long / 0.88
            half = 0.21 * np.clip(v, 0, 1) ** 0.4 * np.clip(1 - v, 0, 1) ** 0.75 * 1.9
            inside |= (np.abs(u) < half) & (v > 0) & (v < 1)
            rib = np.maximum(rib, np.exp(-((u / 0.016) ** 2)) * (v > 0))
        half = np.full(len(x), 1.0)
    else:
        a, b = leaf.outline
        top = a / (a + b)
        half = leaf.wide / 2 * (y / top) ** a * ((1 - y) / (1 - top)) ** b
        inside, rib = np.abs(x) < half, np.exp(-((x / (0.03 * leaf.wide + 0.004)) ** 2))
    veins = 0.05 * np.cos((y - np.abs(x) * 0.9) * 2 * np.pi * 9) * (1 - rib)
    bright = 1 + 0.38 * rib + veins - 0.16 * (np.abs(x) / np.maximum(half, 1e-3)) ** 6
    return x[inside], y[inside], bright[inside]


def paint(layer: str) -> tuple[Image.Image, Image.Image]:
    """Colour with coverage, and direction (red, green), light that gets through (blue), gloss (alpha)."""
    spray, (shoots, (foot, way, up, size, age, part), wide) = SPRAYS[layer.rstrip("+")], plan(layer)
    dice = np.random.default_rng(900 + LAYERS.index(layer))
    n, fine = SIDE * FINE, SIDE * FINE / float(wide.min())
    leaf = spray.leaf
    spots, facing, colours, gloss, solid = [], [], [], [], []

    # Leaves
    x, y, bright = _surface(leaf, max(0.6 / (fine * leaf.long), 0.004))
    if not leaf.needle:
        bend = leaf.curl * dice.uniform(0.3, 1.6, len(foot))[:, None]
        along, down = np.sin(bend * y) / bend, (1 - np.cos(bend * y)) / bend
        rise = np.abs(x) * leaf.fold * 1.6
        face = np.stack([np.broadcast_to(-np.sign(x) * leaf.fold * 1.6, along.shape), np.sin(bend * y), np.cos(bend * y)], 2)
    else:
        along, down, rise = np.broadcast_to(y, (len(foot), len(y))), np.zeros((1, 1)), 0.0
        round_ = x / max(leaf.wide / 2, 1e-6)
        face = np.broadcast_to(np.stack([round_ * 0.8, np.zeros(len(x)), np.ones(len(x))], 1), (len(foot), len(x), 3))
    side = np.cross(way, up)
    long = (size * leaf.long)[:, None, None]
    begin = foot + way * (size * leaf.long * leaf.stalk)[:, None]
    points = begin[:, None] + long * (x[None, :, None] * side[:, None] + along[..., None] * way[:, None] + (rise - down)[..., None] * up[:, None])
    face = _unit(face[..., :1] * side[:, None] + face[..., 1:2] * way[:, None] + face[..., 2:] * up[:, None])
    top = (face[..., 2] > 0)[..., None]
    base = np.array(leaf.colour) * LEAF * dice.lognormal(0, 0.30, (len(foot), 1)) * (1 + dice.normal(0, 0.10, (len(foot), 3)) * [1, 0.3, 0.6])
    base *= dice.lognormal(0, 0.24, part.max() + 1)[part][:, None]
    if leaf.young:
        base = base + (np.array(leaf.young) * LEAF - base) * (age**2)[:, None]
    under = (base * 0.75 + luminance(base)[:, None] * 0.25) * leaf.pale
    colour = np.where(top, base[:, None], under[:, None]) * np.broadcast_to(bright, along.shape)[..., None]
    old = dice.uniform(0, 1, len(foot)) < 0.012  # a few yellow or brown ones
    colour[old] = np.array([0.16, 0.115, 0.035]) * np.broadcast_to(bright, along.shape)[old][..., None] * dice.uniform(0.5, 1.2, (int(old.sum()), 1, 1))
    spots.append(points.reshape(-1, 3)), facing.append(np.where(top, face, -face).reshape(-1, 3)), colours.append(colour.reshape(-1, 3))
    gloss.append(np.where(top[..., 0], leaf.gloss, leaf.gloss * 0.35).reshape(-1)), solid.append(np.zeros(points.shape[0] * points.shape[1]))
    leaves = len(spots[0])

    # Wood, and the stalks of the leaves
    stalks = [(np.stack([foot[i], begin[i]]), spray.thick * 0.35) for i in range(len(foot))] if leaf.stalk > 0.05 and not leaf.needle else []
    for path, thick, *_ in shoots + stalks:
        long = float(np.linalg.norm(np.diff(path, axis=0), axis=1).sum())
        t = np.linspace(0, 1, max(2, int(long * fine * 1.3)))
        middle, ahead = _at(path, t)
        thin = thick * (1 - 0.6 * t)
        rows = np.linspace(-1, 1, max(3, int(np.ceil(2 * thick * fine * 1.3))))
        across = _unit(np.cross(ahead, AHEAD))
        spots.append((middle[:, None] + across[:, None] * (rows[None] * thin[:, None])[..., None] + AHEAD * (np.sqrt(np.clip(1 - rows**2, 0, 1)) * thin[:, None])[..., None]).reshape(-1, 3))
        facing.append(_unit(across[:, None] * rows[None, :, None] + AHEAD * 0.7).reshape(-1, 3) if len(rows) else np.zeros((0, 3)))
        green = np.array(leaf.colour) * 1.3 if thick < spray.thick * 0.5 else np.array(spray.wood)
        m = len(t) * len(rows)
        colours.append(np.broadcast_to(green * np.repeat(dice.uniform(0.8, 1.2, len(t)), len(rows))[:, None], (m, 3))), gloss.append(np.full(m, 0.15)), solid.append(np.ones(m))
    spots, facing, colours, gloss, solid = (np.concatenate(v) for v in (spots, facing, colours, gloss, solid))

    column, row = np.floor((spots[:, 0] / wide[0] + 0.5) * n).astype(int), np.floor((1 - spots[:, 1] / wide[1]) * n).astype(int)
    seen = (column >= 0) & (column < n) & (row >= 0) & (row < n)
    order = np.nonzero(seen)[0][np.argsort(spots[seen, 2], kind="stable")]  # the nearest is painted last
    cell = row[order] * n + column[order]
    front = np.full(n * n, -1)
    front[cell] = order
    ink = front >= 0
    # How many leaves lie behind one another. Points lie closer together than pixels.
    number = np.repeat(np.arange(len(foot)), points.shape[1])[order[order < leaves]]
    pairs = np.sort(cell[order < leaves].astype(np.int64) * len(foot) + number)
    pairs = pairs[np.r_[True, pairs[1:] != pairs[:-1]]]
    depth = np.bincount(pairs // len(foot), minlength=n * n).astype(np.float32)
    small = lambda v: np.asarray(v, np.float32).reshape(SIDE, FINE, SIDE, FINE, -1).mean((1, 3))
    alpha = small(ink)
    mean = lambda v: small(np.where(ink[:, None], v[front], 0)) / np.maximum(alpha, 1e-4)
    rgb, turned, shine = mean(colours), mean(facing), mean(gloss[:, None])
    through = mean((1 - solid)[:, None]) * np.exp(-0.9 * np.maximum(small(depth.reshape(-1, 1)) / np.maximum(alpha, 1e-4) - 1, 0))
    # What lies behind other leaves gets less light: a little behind its neighbours, and on a bough far behind the foremost twigs.
    near, full = mean(spots[:, 2:3])[..., 0], (alpha[..., 0] > 0.2).astype(np.float32)
    for blur, room, dark in ((6, 0.6 * leaf.long + 0.02, 0.55), (26, 0.22, 0.65))[: 1 + layer.endswith("+")]:
        front = ndimage.gaussian_filter(near * full, blur) / np.maximum(ndimage.gaussian_filter(full, blur), 1e-3)
        rgb *= 1 - dark * np.clip((front - near) / room, 0, 1)[..., None]
    alpha = alpha[..., 0]
    # Spread colours under the clear parts, so that no dark rim shows.
    hold = alpha > 0.35
    r, c = ndimage.distance_transform_edt(~hold, return_distances=False, return_indices=True)
    rgb, turned, through, shine = (v[r, c] for v in (rgb, turned, through, shine))
    turned = _unit(turned)
    alpha[0] = alpha[:, 0] = alpha[:, -1] = 0  # an outline may reach past the picture, where its last row would go on
    byte = lambda v: (np.clip(v, 0, 1) * 255 + 0.5).astype(np.uint8)
    shape = np.dstack([byte(turned[..., 0] * 0.5 + 0.5), byte(turned[..., 1] * 0.5 + 0.5), byte(through[..., 0]), byte(shine[..., 0])])
    return Image.fromarray(np.dstack([encode(np.clip(rgb, 0, 1)), byte(alpha)]), "RGBA"), Image.fromarray(shape, "RGBA")


def _plain(picture: Image.Image) -> Image.Image:
    """The second picture of a layer that has none: leaves that face the camera."""
    return Image.new("RGBA", picture.size, (128, 128, 200, 60))


FERN = [((0.08, 0.10, 0.25, 0.96)), ((0.31, 0.01, 0.46, 0.78)), ((0.70, 0.10, 0.85, 0.92))]  # fronds in the scan: left, top, right, bottom


def _fern() -> Image.Image:
    """A crown of fronds, from a CC0 scan of Poly Haven."""
    dice, parts = np.random.default_rng(111), []
    files = request_json("GET", "https://api.polyhaven.com/files/fern_02")
    for part in ("Diffuse", "Alpha"):
        entry = files[part]["1k"]
        reply = requests.get((entry.get("jpg") or entry["png"])["url"], headers={"User-Agent": USER_AGENT}, timeout=60)
        reply.raise_for_status()
        parts.append(Image.open(io.BytesIO(reply.content)))
    scan = parts[0].convert("RGB")
    scan.putalpha(parts[1].convert("L").resize(scan.size))
    fronds = []
    for box in FERN:
        frond = scan.crop(tuple(round(v * scan.size[i % 2]) for i, v in enumerate(box)))
        alpha = np.asarray(frond.getchannel("A")) > 110
        label, count = ndimage.label(ndimage.binary_dilation(alpha, iterations=3))
        keep = label == 1 + int(np.argmax(ndimage.sum(alpha, label, range(1, count + 1))))
        frond.putalpha(Image.fromarray(np.where(keep & alpha, np.asarray(frond.getchannel("A")), 0).astype(np.uint8)))
        fronds.append(frond.crop(frond.getchannel("A").point(lambda v: 255 * (v > 60)).getbbox()))
    pad = SIDE // 2
    sheet = Image.new("RGBA", (SIDE + 2 * pad,) * 2)
    for angle in np.linspace(-62, 62, 5):
        frond = fronds[int(dice.integers(len(fronds)))]
        long = 0.80 * dice.uniform(0.75, 1.0) * SIDE
        frond = frond.resize((max(2, round(frond.size[0] * long / frond.size[1])), round(long)), Image.LANCZOS)
        square = Image.new("RGBA", (2 * frond.size[1] + 4,) * 2)
        square.paste(frond, (square.size[0] // 2 - frond.size[0] // 2, square.size[1] // 2 - frond.size[1]))
        square = square.rotate(-(angle + dice.uniform(-6, 6)), Image.BICUBIC)
        sheet.alpha_composite(square, (round(pad + 0.5 * SIDE) - square.size[0] // 2, round(pad + 0.98 * SIDE) - square.size[1] // 2))
    return sheet.crop((pad, pad, pad + SIDE, pad + SIDE))


def _reed() -> Image.Image:
    """Silvergrass: arching blades and a few pale plumes."""
    from PIL import ImageDraw

    dice, big = np.random.default_rng(112), Image.new("RGBA", (SIDE * 2,) * 2)
    pen, n = ImageDraw.Draw(big), SIDE * 2
    for i in range(80):
        plume = i % 20 == 0
        lean, height = dice.uniform(-1, 1) * (0.35 if plume else 1.0), dice.uniform(0.75, 0.97) if plume else dice.uniform(0.4, 0.82)
        t = np.linspace(0, 1, 14)
        x = n / 2 + n * (0.05 * lean + 0.42 * lean * t**2.2)
        y = n * (1 - height * (t - 0.18 * abs(lean) * t**3))
        shade = dice.uniform(0.7, 1.2)
        for a in range(13):
            pen.line([(x[a], y[a]), (x[a + 1], y[a + 1])], fill=(int(116 * shade), int(126 * shade), int(66 * shade), 255), width=max(2, round((4 if plume else 9) * (1 - 0.8 * t[a]))))
        if plume:
            for _ in range(90):
                k = dice.uniform(0.72, 1.0)
                px, py = np.interp(k, t, x), np.interp(k, t, y)
                pen.line([(px, py), (px + dice.uniform(-16, 26), py - dice.uniform(6, 34))], fill=(168, 152, 118, 255), width=2)
    return big.resize((SIDE, SIDE), Image.LANCZOS)


def _settle(picture: Image.Image, colour) -> Image.Image:
    """Give the leaves their average colour, and spread it under the clear parts so that no dark rim shows."""
    data = np.asarray(picture, np.float32) / 255
    alpha, rgb = data[..., 3], to_linear(data[..., :3])
    ink = alpha > 0.5
    rgb = rgb * (luminance(np.array(colour)) / luminance(rgb[ink].mean(0)))
    hue = np.array(colour) / np.maximum(rgb[ink].mean(0), 1e-4)
    rgb = rgb * (0.45 + 0.55 * hue)  # keep part of the scanned differences
    row, col = ndimage.distance_transform_edt(~ink, return_distances=False, return_indices=True)
    rgb = np.where(ink[..., None], rgb, rgb[row, col])
    return Image.fromarray(np.dstack([encode(np.clip(rgb, 0, 1)), (np.clip(alpha, 0, 1) * 255).astype(np.uint8)]), "RGBA")


def _make(layer: str) -> tuple[Image.Image, Image.Image]:
    if layer in ("fern", "reed"):
        picture = _settle(_fern(), (0.045, 0.074, 0.024)) if layer == "fern" else _settle(_reed(), (0.105, 0.105, 0.055))
        return picture, _plain(picture)
    return paint(layer)


def make() -> list[tuple[Image.Image, Image.Image]]:
    """Two pictures per layer."""
    with ProcessPoolExecutor(4) as pool:
        return list(pool.map(_make, LAYERS))
