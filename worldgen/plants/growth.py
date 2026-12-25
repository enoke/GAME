"""Grow trees: a trunk whose limbs reach for the light, twigs at their ends, and cards with pictures of leaves on the twigs.

Lengths are metres for a tree of the kind's usual height. Axes are those of the game: y up.
A plant is a list of arrays: position, normal, uv, colour. Colour holds the layer of the picture (/64), how much of the sky
can be seen from there, how far the part swings in the wind, and whether it is bark (0) or leaf (1).
Every plant is made three times: for close up, for 15 to 40 m, and for up to 120 m. All three carry their leaves in the same places.
A fourth one is only there to throw the shadows of the others.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from functools import lru_cache

import numpy as np
from scipy.cluster.vq import kmeans2
from scipy.ndimage import gaussian_filter
from scipy.spatial import cKDTree

from .leaves import LAYERS, outline, span

BARK = {name: i for i, name in enumerate(("hackberry", "smooth", "ringed", "camphor", "cedar", "pine", "sakura", "maple", "birch", "dead", "fir", "shaft"))}
LEVELS = 4


@dataclass(frozen=True)
class Kind:
    leaf: str
    bark: str
    height: float  # usual height
    form: str = "crown"  # crown, cone, palm, bamboo, tuft
    width: float = 0.8  # of the crown, in shares of the height
    clear: float = 0.28  # height of the lowest leaves, in shares of the height
    trunk: float = 0.018  # radius at the foot, in shares of the height
    lobes: int = 16  # masses of leaves that make up the crown
    close: float = 0.66  # size of a mass against the room it has. Small ones leave gaps of sky
    flat: float = 0.7  # height of a mass against its width
    belly: float = 0.42  # where the crown is widest, from its foot to its top
    foot: float = 0.55  # width at the foot of the crown against the belly
    fork: float = 0.35  # how far the trunk goes on into the crown
    twigs: int = 1500  # small cards close up
    cards: int = 340  # boughs from some way off
    droop: float = 0.0  # twigs hang down
    stems: int = 1
    crooked: float = 1.0
    hanging: float = 0.0
    storeys: int = 0  # masses lie in flat layers around the trunk
    parts: float = 0.0  # the stems stand together as one trunk up to here, in shares of the height, and bow outwards from there
    clipped: bool = False  # masses are cushions on bare arms, one of them on top
    solid: bool = True  # the trunk stops the player


KINDS = {
    "broadleaf": Kind("broadleaf", "hackberry", 11, width=0.82, clear=0.26),
    "banyan": Kind("banyan", "smooth", 11, width=1.25, clear=0.30, trunk=0.021, lobes=22, close=0.72, flat=0.62, belly=0.35, foot=0.75, twigs=2300, cards=460, stems=8, parts=0.13, hanging=1.0),
    "sweetgum": Kind("sweetgum", "maple", 14, width=0.50, clear=0.18, lobes=20, belly=0.32, fork=0.85, flat=0.8, twigs=1300, cards=330, crooked=0.5),
    "flame": Kind("pinnate", "smooth", 10, width=1.35, clear=0.42, lobes=14, close=0.62, flat=0.36, belly=0.62, foot=0.4, twigs=950, cards=300, crooked=1.3),
    "cedar": Kind("cedar", "cedar", 21, form="cone", width=0.24, clear=0.28, trunk=0.0105, twigs=650, cards=620),
    "bald_cypress": Kind("cypress", "cedar", 14, form="cone", width=0.36, clear=0.10, trunk=0.016, twigs=450, cards=560),
    "pine": Kind("pine", "pine", 14, width=0.56, clear=0.52, trunk=0.0118, lobes=17, close=0.60, flat=0.36, belly=0.45, fork=0.85, twigs=850, cards=330, crooked=1.0),
    "royal_palm": Kind("palm", "ringed", 13, form="palm", width=0.55, trunk=0.018, cards=17),
    "cherry": Kind("cherry", "sakura", 5.5, width=1.1, clear=0.24, trunk=0.020, lobes=13, flat=0.55, belly=0.5, twigs=800, cards=170, crooked=1.4),
    "bamboo": Kind("bamboo", "ringed", 11, form="bamboo", width=0.6, clear=0.25, trunk=0.004, twigs=620, cards=130, stems=20, solid=False),
    "shrub": Kind("shrub", "hackberry", 1.7, width=1.15, clear=0.04, trunk=0.010, lobes=9, close=0.75, belly=0.4, foot=0.8, twigs=230, cards=60, stems=3, solid=False),
    "reed": Kind("reed", "smooth", 1.9, form="tuft", cards=7, solid=False),
    "fern": Kind("fern", "smooth", 0.7, form="tuft", cards=5, solid=False),
    # New ones only at the end: built scenes store the number.
    "fir": Kind("fir", "fir", 18, form="cone", width=0.30, clear=0.12, trunk=0.013, twigs=450, cards=620),
    "hemlock": Kind("fir", "fir", 19, form="cone", width=0.52, clear=0.30, trunk=0.018, twigs=450, cards=560, flat=1.0),
    "snag": Kind("fir", "dead", 13, form="cone", width=0.22, clear=0.25, trunk=0.015, twigs=0, cards=0),
    "birch": Kind("birch", "birch", 5, width=0.95, clear=0.10, trunk=0.011, lobes=14, close=0.70, belly=0.5, foot=0.6, twigs=900, cards=200, stems=4, crooked=1.6),
    "laurel": Kind("laurel", "hackberry", 13, width=0.84, clear=0.30, trunk=0.015, lobes=24, close=0.76, flat=0.72, belly=0.45, foot=0.6, twigs=1700, cards=380),
    "acacia": Kind("acacia", "camphor", 11, width=1.0, clear=0.46, trunk=0.013, lobes=17, close=0.60, flat=0.5, belly=0.50, foot=0.6, twigs=1200, cards=270, stems=3, parts=0.17, crooked=3.2),
    "betel": Kind("betel", "ringed", 11, form="palm", width=0.36, trunk=0.0065, cards=9),
    "larch": Kind("larch", "fir", 17, form="cone", width=0.34, clear=0.20, trunk=0.013, twigs=450, cards=440),
    "bush": Kind("shrub", "hackberry", 3.0, width=1.05, clear=0.03, trunk=0.010, lobes=12, close=0.72, belly=0.42, foot=0.85, twigs=420, cards=110, stems=4, crooked=1.4, solid=False),
    "camphor": Kind("camphor", "camphor", 13, width=0.98, clear=0.24, trunk=0.026, lobes=22, close=0.66, flat=0.68, belly=0.45, foot=0.6, twigs=2000, cards=430, crooked=1.2),
    "linden": Kind("linden", "maple", 16, width=0.62, clear=0.16, trunk=0.018, lobes=24, close=0.68, belly=0.38, foot=0.6, fork=0.7, twigs=1700, cards=400, crooked=0.6),
    "stone_pine": Kind("pine", "pine", 17, width=0.80, clear=0.66, trunk=0.017, lobes=30, close=0.96, flat=0.46, belly=0.28, foot=0.92, fork=0.12, twigs=2400, cards=560, crooked=0.8),
    "column_cypress": Kind("scale", "cedar", 15, form="cone", width=0.18, clear=0.03, trunk=0.012, twigs=700, cards=1000),
    "tree_fern": Kind("tree_fern", "cedar", 5, form="palm", width=0.8, trunk=0.016, cards=13),
    "poplar": Kind("birch", "birch", 17, width=0.34, clear=0.20, trunk=0.011, lobes=20, close=0.68, belly=0.4, foot=0.6, fork=0.95, twigs=1500, cards=360, crooked=0.5),
    "juniper": Kind("scale", "cedar", 5, width=0.64, clear=0.04, trunk=0.022, lobes=52, close=0.72, flat=1.5, belly=0.16, foot=0.9, fork=0.9, twigs=2600, cards=1000, droop=-1.2, crooked=0.6),
    "hedge": Kind("shrub", "hackberry", 1.1, form="hedge", width=1.0, solid=False),
    "alstonia": Kind("laurel", "hackberry", 11, width=0.62, clear=0.36, trunk=0.012, lobes=30, flat=0.11, storeys=5, fork=0.96, twigs=1100, cards=290, crooked=0.35),
    "araucaria": Kind("cedar", "cedar", 22, form="cone", width=0.27, clear=0.07, trunk=0.011, twigs=1200, cards=1200),
    "creeper": Kind("mat", "cedar", 1.5, width=1.75, clear=0.02, trunk=0.022, lobes=18, close=0.78, flat=0.80, belly=0.25, foot=0.95, twigs=520, cards=130, stems=4, droop=-0.8, crooked=1.5, solid=False),
    "clipped": Kind("shrub", "cedar", 4.5, width=0.74, clear=0.24, trunk=0.021, lobes=8, close=0.70, flat=0.50, fork=0.80, twigs=2300, cards=560, crooked=1.8, clipped=True),
    "terminalia": Kind("linden", "smooth", 11, width=0.74, clear=0.36, trunk=0.0105, lobes=42, flat=0.07, storeys=6, fork=0.97, twigs=1000, cards=270, crooked=0.3),
    "date_palm": Kind("palm", "cedar", 5.5, form="palm", width=0.95, trunk=0.045, cards=30),
}
NAMES = list(KINDS)
DEEP = 0.8  # metres that a trunk goes on below the ground, which may slope or lie a little lower than planned
VARIANTS = 2


@dataclass
class Plant:
    points: list = field(default_factory=list)
    normals: list = field(default_factory=list)
    uvs: list = field(default_factory=list)
    colours: list = field(default_factory=list)

    def triangles(self, corners, normals, uvs, layer: int, shade, swing, leaf: float) -> None:
        """corners and normals have the shape (triangles, 3, 3), uvs (triangles, 3, 2)."""
        n = len(corners)
        self.points.append(np.asarray(corners, np.float32).reshape(-1, 3))
        self.normals.append(np.asarray(normals, np.float32).reshape(-1, 3))
        self.uvs.append(np.asarray(uvs, np.float32).reshape(-1, 2))
        full = lambda v: np.broadcast_to(np.asarray(v, np.float32), (n, 3)).reshape(-1)
        self.colours.append(np.stack([full(layer / 64), full(shade), full(swing), full(leaf)], 1))

    def arrays(self) -> list[np.ndarray]:
        values = [np.concatenate(v).astype(np.float32) for v in (self.points, self.normals, self.uvs, self.colours)]
        # The outer leaves first, so that the card need not draw much of what they hide.
        middle = values[0].reshape(-1, 3, 3).mean(1)
        low, high = middle.min(0), middle.max(0)
        out = np.linalg.norm((middle - (low + high) / 2) / np.maximum(high - low, 1e-3), axis=1)
        order = np.argsort(-np.round(out * 12) * (values[3][::3, 3] > 0.5), kind="stable")
        return [v.reshape(len(order), 3, -1)[order].reshape(v.shape) for v in values]

    def thinned(self, share: float) -> Plant:
        """With fewer cards. The boughs of the simplest model are few and large, and sunbeams find their way where some are left out."""
        sparse = Plant()
        for points, normals, uvs, colours in zip(self.points, self.normals, self.uvs, self.colours):
            # All triangles of a card swing alike, and hardly any other card swings like it.
            keep = np.repeat((colours[::3, 3] < 0.5) | (len(points) < 60) | (colours[::3, 2] * 977.7 % 1 < share), 3)
            for values, part in zip((sparse.points, sparse.normals, sparse.uvs, sparse.colours), (points, normals, uvs, colours)):
                values.append(part[keep])
        return sparse

    @property
    def count(self) -> int:
        return sum(len(p) for p in self.points) // 3


def unit(v):
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)


def _tube(plant: Plant, path: np.ndarray, radius: np.ndarray, sides: int, bark: int, shade=1.0, swing=0.0, roots: float = 0.0, tile: float = 1.2, flutes: float = 0.05) -> None:
    """A stem through the points of path. shade and swing hold for the whole stem or for every point. roots: how far they spread at the foot.
    flutes: how far it is from round, in shares of its radius."""
    ahead = unit(np.gradient(path, axis=0))
    if roots:  # cut level, or the end of a leaning trunk would show
        ahead[0] = [0, 1, 0]
    side = np.cross(ahead, np.where(np.abs(ahead[:, 1:2]) < 0.9, [[0, 1, 0]], [[1, 0, 0]]))
    # Carry the first side along the stem, or the tube would twist.
    for i in range(1, len(side)):
        side[i] = side[i - 1] - ahead[i] * (side[i - 1] @ ahead[i])
    side = unit(side)
    up = np.cross(ahead, side)
    angle = np.linspace(0, 2 * np.pi, sides + 1)
    ring = side[:, None] * np.cos(angle)[None, :, None] + up[:, None] * np.sin(angle)[None, :, None]
    wide, facing = np.broadcast_to(np.asarray(radius, float)[:, None], (len(path), sides + 1)).copy(), ring
    if roots:
        low = np.exp(-np.maximum(path[:, 1], 0) / (1.5 * float(radius[0]) + 0.10))[:, None]
        wide *= 1 + roots * low * (0.35 + 0.75 * np.maximum(np.cos(angle * 3 + 1.0) * 0.6 + np.cos(angle * 5) * 0.5, 0) ** 1.5) + flutes * (np.cos(angle * 3 + path[:, 1:2] * 0.6 + path[0, 0] * 9) + 0.6 * np.cos(angle * 2 - path[:, 1:2] * 1.3 + path[0, 2] * 9))
        slope = np.gradient(np.concatenate([wide[:, -2:-1], wide, wide[:, 1:2]], 1), angle[1], axis=1)[:, 1:-1] / wide
        facing = unit(ring - slope[..., None] * (up[:, None] * np.cos(angle)[None, :, None] - side[:, None] * np.sin(angle)[None, :, None]))
    v = path[:, None] + ring * wide[..., None]
    run = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))])
    around = max(1.0, round(2 * np.pi * float(np.median(radius)) / tile))
    uv = np.stack([np.broadcast_to(angle / (2 * np.pi) * around, v.shape[:2]), np.broadcast_to(-run[:, None] / tile, v.shape[:2])], 2)
    each = lambda f: np.broadcast_to(np.reshape(f, (-1, 1, 1)) if np.ndim(f) else f, (len(path), sides + 1, 1))
    corners, normals, uvs, shades, swings = [], [], [], [], []
    for a, b, c in (((0, 0), (1, 0), (1, 1)), ((0, 0), (1, 1), (0, 1))):
        pick = lambda f: np.stack([f[r:len(path) - 1 + r, s:sides + s] for r, s in (a, b, c)], 2).reshape(-1, 3, f.shape[2])
        corners.append(pick(v)), normals.append(pick(facing)), uvs.append(pick(uv)), shades.append(pick(each(shade))[..., 0]), swings.append(pick(each(swing))[..., 0])
    plant.triangles(np.concatenate(corners), np.concatenate(normals), np.concatenate(uvs), bark, np.concatenate(shades), np.concatenate(swings), 0.0)


def _cards(plant: Plant, foot, up, facing, size, normals, layer: str, shade, swing, fold: float = 0.0) -> None:
    """Flat pictures of twigs. foot is the middle of the lower edge, size a factor for the true size. fold: both halves rise towards the viewer.
    shade: a number for every card, or a function that tells it for the corners, so that a bough gets darker towards the inside of the tree."""
    n = len(foot)
    wide, high = span(layer)
    size = np.broadcast_to(np.asarray(size, float), n)[:, None]
    side, up = unit(np.cross(up, facing)), unit(up)
    front = np.cross(side, up)
    top = up * high * size
    # Corners lean outwards, so a card is lit like a small bulge and not like a sheet of paper.
    lean = lambda s, t: unit(normals + side * s * 0.45 + up * t * 0.3)
    swing = np.broadcast_to(np.asarray(swing, float), n)[:, None]
    dark = shade if callable(shade) else lambda corner: np.broadcast_to(np.asarray(shade, float), n)
    for left, right in ((0, 0.5), (0.5, 1)) if fold else ((0, 1),):
        ring = outline(layer, left, right)
        corners, turned, shades = [], [], []
        for u, v in ring:
            s = 2 * u - 1
            corners.append(foot + (side * s * (1 - 0.13 * bool(fold)) + front * abs(s) * fold) * wide / 2 * size + top * (1 - v))
            turned.append(lean(s, 1 - 2 * v))
            shades.append(dark(corners[-1]))
        for i in range(1, len(ring) - 1):
            pick = lambda values: np.stack([values[0], values[i], values[i + 1]], 1)
            plant.triangles(pick(corners), pick(turned), np.tile(ring[[0, i, i + 1]], (n, 1, 1)), LAYERS.index(layer), pick(shades), swing, 1.0)


def _curve(start, end, rise: float, steps: int) -> np.ndarray:
    """From start to end, leaving steeply and levelling out."""
    t = np.linspace(0, 1, steps)[:, None]
    middle = start + (end - start) * 0.5 + np.array([0, rise, 0])
    return (1 - t) ** 2 * start + 2 * t * (1 - t) * middle + t**2 * end


class Sky:
    """How much of the sky can be seen through the leaves, worked out on a grid of half metres."""

    WAYS = unit(np.array([(np.cos(a) * np.cos(e), np.sin(e), np.sin(a) * np.cos(e)) for e, n in ((0.12, 6), (0.6, 6), (1.05, 4), (1.5, 1)) for a in np.arange(n) * 2 * np.pi / n + e]))
    HEAVY = np.array([np.sin(e) + 0.35 for e, n in ((0.12, 6), (0.6, 6), (1.05, 4), (1.5, 1)) for _ in range(n)])

    def __init__(self, spots: np.ndarray, area: float, high: float):
        self.cell = max(high / 34, 0.12)
        self.low = spots.min(0) - 3 * self.cell
        shape = np.ceil((spots.max(0) + 3 * self.cell - self.low) / self.cell).astype(int) + 1
        at = ((spots - self.low) / self.cell).astype(int)
        leaves = np.zeros(shape, np.float32)
        np.add.at(leaves, tuple(at.T), area)
        self.dense = gaussian_filter(leaves, 0.7) / self.cell**3

    def seen(self, points: np.ndarray, off: float = 1.0) -> np.ndarray:
        steps = (np.arange(20) + off) * self.cell
        spots = points[:, None, None] + self.WAYS[None, :, None] * steps[None, None, :, None]
        at = ((spots - self.low) / self.cell).astype(int)
        inside = ((at >= 0) & (at < self.dense.shape)).all(-1)
        at = np.where(inside[..., None], at, 0)
        thick = np.where(inside, self.dense[at[..., 0], at[..., 1], at[..., 2]], 0).sum(2) * self.cell * 0.5
        return (np.exp(-thick) * self.HEAVY).sum(1) / self.HEAVY.sum()


def _colonise(points: list, parents: list, goals: np.ndarray, step: float, kill: float, dice, wander: float) -> tuple[np.ndarray, np.ndarray]:
    """Shoots grow towards the places where leaves want light, and fork where these lie on different sides."""
    points, parents = np.array(points, float), list(parents)
    for _ in range(120):
        if not len(goals):
            break
        _, near = cKDTree(points).query(goals)
        pull = np.zeros_like(points)
        np.add.at(pull, near, unit(goals - points[near]))
        tips = np.unique(near)
        new = points[tips] + unit(unit(pull[tips]) + np.array([0, 0.12, 0]) + dice.normal(0, 0.17 * wander, (len(tips), 3))) * step
        fresh = cKDTree(points).query(new)[0] > step * 0.45
        if not fresh.any():
            break
        parents += list(tips[fresh])
        points = np.concatenate([points, new[fresh]])
        goals = goals[cKDTree(new[fresh]).query(goals)[0] > kill]
    return points, np.array(parents)


def _branches(points: np.ndarray, parents: np.ndarray, thick: float, thin: float, least: np.ndarray) -> tuple[list, np.ndarray]:
    """Paths from fork to fork, the thickest child carrying on. Thickness adds up like the wood in a rope. least: what the first points have at any rate."""
    n = len(points)
    tips = np.ones(n)
    tips[parents[parents >= 0]] = 0
    power = np.log(max(tips.sum(), 2)) / np.log(thick / thin)
    load = tips.copy()
    for i in range(n - 1, 0, -1):
        load[parents[i]] += load[i]
    radius = thin * np.maximum(load, 1) ** (1 / max(power, 1.0))
    radius[: len(least)] = np.maximum(radius[: len(least)], least)
    heir = np.full(n, -1)
    for i in range(n - 1, 0, -1):
        if heir[parents[i]] < 0 or radius[i] > radius[heir[parents[i]]]:
            heir[parents[i]] = i
    paths = []
    for i in range(n):
        if i and heir[parents[i]] == i:
            continue
        line = [parents[i]] if i else []
        k = i
        while k >= 0:
            line.append(k)
            k = heir[k]
        if len(line) > 1:
            path, wide = points[line].copy(), radius[line].copy()
            if i:
                wide[0] = min(wide[0], wide[1] * 1.25)
            for _ in range(2):
                path[1:-1] = path[1:-1] * 0.5 + (path[:-2] + path[2:]) * 0.25
            paths.append((path, wide))
    return paths, radius


def _thinned(path, wide, keep: int):
    """Every keep-th point of a path, and its end."""
    pick = np.unique(np.concatenate([np.arange(0, len(path), keep), [len(path) - 1]]))
    return path[pick], wide[pick]


TWIG = 0.18  # as much leaf as a twig has against a bough
BULKY = 1.5  # the corners of the largest boughs reach out of the crown into the light, though their leaves are inside


def _foliage(plant: Plant, kind: Kind, dice, level: int, spot, way, heart, reach, sky: Sky, masses=None) -> None:
    """Cards on the ends of the shoots. Close up twigs surround larger boughs, further off boughs do for all. masses: the middles of the heaps of leaves in a crown."""
    def lay(layer: str, foot, way, size) -> None:
        centre = foot + way * (span(layer)[1] * 0.5 * size)[:, None]
        outward = unit(centre - heart)
        if masses is not None:  # every mass has its own bright top and dark underside
            flat = np.array([1, kind.flat, 1])
            _, near = cKDTree(masses / flat).query(centre / flat)
            outward = unit(outward * 0.6 + unit(centre - masses[near]))
        # A twig shows its broad side to the light above and outside.
        facing = unit(outward + np.array([0, 0.5, 0]) + dice.normal(0, 0.55, foot.shape))
        seen = lambda points: np.clip(sky.seen(points) * 1.15 + 0.06, 0, 1) ** (1.0, 1.0, BULKY)[level]
        swing = 0.25 + 0.75 * np.clip(np.linalg.norm(centre - heart, axis=1) / reach, 0, 1)
        _cards(plant, foot, way, facing, size, unit(outward + np.array([0, 0.35, 0])), layer, seen, swing, fold=0.45 if level < 2 else 0.0)

    if level == 0:
        lay(kind.leaf, spot, way, dice.uniform(0.85, 1.2, len(spot)))
    wider = (1.0, 1.0, 1.9)[level]
    want = max(16, int((kind.cards + (TWIG * kind.twigs if level else 0)) / wider**2))
    _, group = kmeans2(spot, min(want, len(spot)), minit="points", seed=1, iter=4)
    used = np.unique(group)
    middle = np.array([spot[group == g].mean(0) for g in used])
    lean = unit(np.array([way[group == g].mean(0) for g in used]) + dice.normal(0, 0.15, (len(used), 3)))
    size = dice.uniform(0.82, 1.15, len(used)) * wider
    lay(kind.leaf + "+", middle - lean * (span(kind.leaf + "+")[1] * 0.42 * size)[:, None], lean, size)


def _limbs(plant: Plant, paths: list, kind: Kind, level: int, sky: Sky | None, roots: float) -> None:
    thinnest = (0.0045, 0.022, 0.06)[level]
    bark = BARK[kind.bark]
    laid, moves = np.zeros((0, 2, 3)), np.zeros((0, 2))  # all pieces so far, and how far the wind bends them
    for i, (path, wide) in enumerate(paths):
        if wide[0] < thinnest and i:
            continue
        path, wide = _thinned(path, wide, (1, 2, 4)[level] if len(path) > 3 else 1)
        sides = (12 if wide[0] > 0.1 else 7 if wide[0] > 0.035 else 4 if wide[0] > 0.012 else 3) if level == 0 else (7 if wide[0] > 0.1 else 4 if wide[0] > 0.04 else 3) if level == 1 else (5 if i == 0 else 3)
        shade = np.clip(sky.seen(path, 1.5) * 1.1 + 0.05, 0, 1) if sky else 1.0
        thin = np.clip(1 - wide / (0.25 * paths[0][1][0]), 0, 1) ** 2 * 0.5
        if i >= kind.stems:  # A branch begins on the one that bears it and moves with it, or it would hang in the air.
            along = laid[:, 1] - laid[:, 0]
            t = np.clip(((path[0] - laid[:, 0]) * along).sum(1) / np.maximum((along**2).sum(1), 1e-9), 0, 1)
            near = laid[:, 0] + along * t[:, None]
            k = np.linalg.norm(near - path[0], axis=1).argmin()
            path = np.concatenate([near[[k]], path[1:]])
            thin = np.clip(moves[k, 0] + (moves[k, 1] - moves[k, 0]) * t[k] + thin - thin[0], 0, 0.5)
        laid, moves = np.concatenate([laid, np.stack([path[:-1], path[1:]], 1)]), np.concatenate([moves, np.stack([thin[:-1], thin[1:]], 1)])
        _tube(plant, path, wide, sides, bark, shade, thin, roots if i < kind.stems else 0.0, flutes=0.11 if kind.parts else 0.05)


@lru_cache(maxsize=4)
def _crown_frame(name: str, variant: int) -> tuple:
    """Skeleton of a tree whose crown is a heap of rounded masses of leaves, and where its twigs sit."""
    kind = KINDS[name]
    dice, high = np.random.default_rng(1000 * variant + NAMES.index(name)), kind.height
    reach, low = kind.width * high / 2, kind.clear * high
    tall = high - low
    # Masses: spread as far apart as they can be inside the outline of the crown, mostly near its surface.
    n = 900
    share = dice.uniform(0.02, 1, n)
    outline = np.where(share < kind.belly, kind.foot + (1 - kind.foot) * np.sin(np.pi / 2 * share / kind.belly), np.sqrt(np.clip(1 - ((share - kind.belly) / (1 - kind.belly)) ** 2, 0, 1)))
    turn = dice.uniform(0, 2 * np.pi, n)
    lopsided = 1 + 0.16 * np.cos(turn - dice.uniform(0, 6)) + 0.10 * np.cos(2 * turn - dice.uniform(0, 6))
    out = np.sqrt(dice.uniform(0.12, 1, n)) * outline * lopsided
    room = np.stack([np.cos(turn) * out * reach, low + share * tall, np.sin(turn) * out * reach], 1)
    size = kind.close * (np.pi * reach**2 * tall * 0.62 / kind.lobes) ** (1 / 3)
    shrink = 1 - 0.75 * size / np.array([reach, tall / 2 / kind.flat, reach])
    centre_of = np.array([0, low + tall / 2, 0])
    room = centre_of + (room - centre_of) * np.clip(shrink, 0.25, 1)
    chosen = [int(np.argmax(room[:, 1]))]
    away = np.linalg.norm((room - room[chosen[0]]) / [1, kind.flat, 1], axis=1)
    for _ in range(kind.lobes - 1):
        chosen.append(int(np.argmax(away * dice.uniform(0.85, 1, n))))
        away = np.minimum(away, np.linalg.norm((room - room[chosen[-1]]) / [1, kind.flat, 1], axis=1))
    centre, sizes = room[chosen], size * dice.uniform(0.75, 1.25, kind.lobes)
    if kind.storeys:
        floor = np.arange(kind.lobes) * kind.storeys // kind.lobes
        steps = np.cumsum(dice.uniform(0.6, 1.4, kind.storeys))
        rise = ((steps - steps[0] / 2) / steps[-1])[floor]
        out = reach * (1 - 0.5 * rise**2) * dice.uniform(0.35, 0.68, kind.lobes)
        turn = np.arange(kind.lobes) * 2 * np.pi * kind.storeys / kind.lobes + floor * 0.7 + dice.normal(0, 0.2, kind.lobes)
        centre = np.stack([np.cos(turn) * out, low + tall * rise + dice.normal(0, 0.008 * high, kind.lobes), np.sin(turn) * out], 1)
        sizes = reach * (1 - 0.4 * rise**2) * dice.uniform(0.36, 0.52, kind.lobes)
    if kind.clipped:  # as gardeners in Taiwan and Japan keep pines and 羅漢松
        rise, turn = np.linspace(0, 1, kind.lobes), np.arange(kind.lobes) * 2.4 + dice.normal(0, 0.25, kind.lobes)
        out = reach * (0.66 - 0.22 * rise) * dice.uniform(0.88, 1.08, kind.lobes) * (rise < 1)
        centre = np.stack([np.cos(turn) * out, low + tall * (0.06 + 0.76 * rise), np.sin(turn) * out], 1)
        sizes = reach * np.where(rise < 1, 0.40 - 0.10 * rise, 0.46) * dice.uniform(0.92, 1.08, kind.lobes)

    # Where leaves want light: on the upper and outer side of every mass.
    count = int(np.clip(kind.twigs * 0.6, 110, 1100))
    which = dice.choice(kind.lobes, count, p=sizes**2 / (sizes**2).sum())
    way = unit(dice.normal(0, 1, (count, 3)) + np.array([0, 0.45, 0]) + 0.5 * unit(centre[which] - centre_of))
    goals = centre[which] + way * (sizes[which] * dice.uniform(0.35, 1, count) ** 0.5)[:, None] * [1, kind.flat, 1]
    goals = goals[goals[:, 1] > low * 0.7]

    points, parents, least = [], [], []  # least: old wood is thicker than the few leaves of each stem ask for
    step = max(0.027 * high, 0.09)
    slant = dice.normal(0, 0.08 * kind.crooked, 3) * [1, 0, 1] + [0, 1, 0] if kind.parts else None
    for s in range(kind.stems):
        around = s * 2 * np.pi / kind.stems + dice.uniform(0, 1)
        foot = np.array([np.cos(around), 0, np.sin(around)]) * kind.trunk * high * (1.2 if kind.stems > 1 else 0)
        top = foot * (5.0 if kind.stems > 1 else 1) + np.array([dice.normal(0, 0.035) * high * kind.crooked, low + tall * kind.fork * dice.uniform(0.8, 1.1), dice.normal(0, 0.035) * high * kind.crooked])
        path = _curve(foot, top, 0, max(4, int(np.linalg.norm(top - foot) / step) + 1))
        if kind.parts:
            foot = foot / 1.2 * 0.26 * kind.stems
            apart = foot * 0.9 + slant * kind.parts * high * dice.uniform(0.7, 1.4)
            out, turned = reach * dice.uniform(0.30, 0.68), around + dice.normal(0, 0.25)
            goal = np.array([np.cos(turned) * out, low + tall * dice.uniform(0.12, 0.45), np.sin(turned) * out])
            bow = _curve(apart, goal, min(0.11 * high, 0.40 * (goal[1] - apart[1])), max(5, int(np.linalg.norm(goal - apart) * 1.1 / step)))
            path = np.concatenate([np.linspace(foot, apart, max(3, int(apart[1] / step)))[:-1], bow])
            path[1:-1] = gaussian_filter(path, (1.2, 0))[1:-1]
        bow = gaussian_filter(np.cumsum(dice.normal(0, 0.005 * high * kind.crooked, (len(path), 3)) * [1, 0, 1], 0), (1.5, 0))
        path += bow - bow[0] - np.linspace(0, 1, len(path))[:, None] * (bow[-1] - bow[0])
        path[0] = foot + [0, -DEEP * min(1, high / 6), 0]
        parents += [-1 if s == 0 and i == 0 else 0 if i == 0 else len(points) + i - 1 for i in range(len(path))]
        points += list(path)
        old = kind.trunk * high * 0.75 * np.interp(np.linspace(0, 1, len(path)), [0, 0.3, 0.75, 1], [1.0, 0.80, 0.42, 0.12]) * (dice.uniform(0.62, 1.0) if kind.parts else 0)
        least += list(old)
        if kind.parts:  # each stem forks once more below the leaves
            k = int(len(path) * dice.uniform(0.42, 0.6))
            turned, out = turned + dice.choice([-1, 1]) * dice.uniform(0.5, 1.0), reach * dice.uniform(0.35, 0.7)
            goal = np.array([np.cos(turned) * out, low + tall * dice.uniform(0.2, 0.5), np.sin(turned) * out])
            limb = _curve(path[k], goal, 0.05 * high, max(4, int(np.linalg.norm(goal - path[k]) / step)))[1:]
            limb[:-1] += gaussian_filter(dice.normal(0, 0.012 * high * min(kind.crooked, 2), (len(limb) - 1, 3)), (0.8, 0))
            parents += [len(points) - len(path) + k] + [len(points) + i for i in range(len(limb) - 1)]
            points += list(limb)
            least += list(old[k] * np.linspace(0.8, 0.2, len(limb)))
    # The first shoots leave the trunk above its bare part.
    bare = np.array(points)[:, 1] < low * 0.75
    points, parents = np.array(points), np.array(parents)
    lift = points.copy()
    lift[bare] += [0, -1e3, 0]
    grown, parents = _colonise(lift, parents, goals, step, step * 1.25, dice, kind.crooked)
    grown[: len(points)] = points
    paths, radius = _branches(grown, parents, kind.trunk * high * (1.0 if kind.stems == 1 else 1.25), max(0.0045, 0.00045 * high), np.array(least))
    trunks = []
    for path, wide in paths:
        trunks.append((path, wide))
    order = sorted(range(len(paths)), key=lambda i: -(paths[i][1].max() + (100 if paths[i][0][0][1] < 0.02 * high else 0)))
    paths = [trunks[i] for i in order]
    if kind.stems > 1:
        paths = [(p, np.minimum(w, kind.trunk * high * 0.75)) for p, w in paths]

    # Twigs sit on the thin shoots, most of them at the ends.
    ahead = unit(grown - grown[np.maximum(parents, 0)])
    outer = np.ones(len(grown), bool)
    outer[parents[parents >= 0]] = False
    fine = (radius < np.quantile(radius, 0.86)) & (np.arange(len(grown)) >= len(points))
    weight = np.where(fine, np.where(outer, 2.2, 1.0), 0.0)
    pick = dice.choice(len(grown), max(kind.twigs, 60), p=weight / weight.sum())
    back = dice.uniform(0, 1, len(pick)) * ~outer[pick]
    spot = grown[pick] - ahead[pick] * (back * step)[:, None]
    heart = np.array([0, low + tall * 0.35, 0])
    way = unit((ahead[pick] * 0.75 + 0.45 * unit(spot - heart) + np.array([0, 0.25 - 0.6 * kind.droop, 0]) + dice.normal(0, 0.42, spot.shape)) * [1, 0.35 if kind.storeys else 1, 1])
    return paths, spot, way, heart, reach, centre


def _crown(kind: Kind, name: str, variant: int, level: int) -> Plant:
    plant, high = Plant(), kind.height
    dice = np.random.default_rng([variant, NAMES.index(name), level])
    paths, spot, way, heart, reach, masses = _crown_frame(name, variant)
    wide, tall = span(kind.leaf)
    sky = Sky(spot + way * tall / 2, 0.36 * wide * tall, high)
    _limbs(plant, paths, kind, level, sky, 0.9)
    if kind.hanging:  # Roots of a banyan that have reached the ground become posts beside the stems.
        for i in range(9):
            path, wide = paths[i % kind.stems]
            k = int(np.searchsorted(path[:, 1], high * dice.uniform(0.14, 0.30)))
            if k < len(path):
                top, thick = path[k], high * dice.uniform(0.0016, 0.0042)
                foot = top * [0.9, 0, 0.9] + dice.normal(0, 0.012 * high, 3) * [1, 0, 1]
                line = np.linspace(foot - [0, 0.3, 0], top, 5) + dice.normal(0, 0.004 * high, (5, 3)) * [1, 0, 1]
                line[-1] = top
                _tube(plant, line, thick * np.array([2.0, 1.2, 0.9, 1.0, 1.5]), (6, 4, 3)[level], BARK[kind.bark], 0.5)
    if kind.hanging and level < 2:  # aerial roots
        for path, thick in paths[1:]:
            if thick[0] < 0.035 or level == 1 and dice.uniform() < 0.5:
                continue
            for _ in range(5):  # they hang in bunches, most of them short
                knot, long = path[int(dice.integers(len(path)))], dice.uniform(0.15, 1.0) ** 1.7 * 3.2
                for _ in range(4 if level == 0 else 1):
                    a = knot + dice.normal(0, 0.07, 3)
                    b = a - [0, min(long * dice.uniform(0.6, 1.1), a[1] - 0.2), 0]
                    if b[1] < a[1]:
                        _tube(plant, np.stack([a, (a + b) / 2 + dice.normal(0, 0.03, 3), b + dice.normal(0, 0.05, 3)]), np.array([0.008, 0.006, 0.0025]) * high / 11, 3, BARK[kind.bark], 0.45, np.array([0, 0.2, 0.5]))
    _foliage(plant, kind, dice, level, spot, way, heart, reach, sky, masses)
    return plant


@lru_cache(maxsize=4)
def _cone_frame(name: str, variant: int) -> tuple:
    """Trunk and branches of a conifer. Each branch is a flat fan of twigs."""
    kind = KINDS[name]
    dice, high = np.random.default_rng(1000 * variant + NAMES.index(name)), kind.height
    old, dead, slim, upright, whorled = name == "hemlock", name == "snag", name in ("cedar", "column_cypress", "araucaria"), name == "column_cypress", name == "araucaria"
    steps = np.linspace(0, 1, 16)
    sway = np.cumsum(dice.normal(0, 0.0035 * high * (1.6 if old or dead else 0.7), (16, 3)) * [1, 0, 1], 0)
    trunk = sway * steps[:, None] + np.stack([np.zeros(16), steps * high * 0.985 - DEEP * (steps == 0), np.zeros(16)], 1)
    thick = kind.trunk * high * np.interp(steps, [0, 0.04, 0.5, 1], [1.15, 1.0, 0.62, 0.05 if not dead else 0.3])
    at = lambda level: np.stack([np.interp(level, steps, trunk[:, k]) for k in range(3)], -1)
    paths = [(trunk, thick)]
    fans = []  # branches that bear leaves
    count = {"cedar": 150, "column_cypress": 170, "bald_cypress": 120, "larch": 110, "fir": 150, "hemlock": 74, "snag": 34, "araucaria": 224}[name]
    share = (np.arange(count) + dice.uniform(0, 1, count)) / count
    share = 1 - (1 - share) ** (0.85 if not old else 1.0)
    if old:  # branches stand in separate storeys
        storeys = np.sort(dice.uniform(0, 1, 9)) * 0.6 + np.linspace(0, 0.4, 9)
        share = np.clip(storeys[dice.integers(0, 9, count)] / storeys.max() + dice.normal(0, 0.012, count), 0, 0.99)
        lengths = dice.uniform(0.55, 1.0, 9)[np.argmin(np.abs(share[:, None] - storeys / storeys.max()), 1)]
    turn = np.arange(count) * 2.39996 + dice.normal(0, 0.25, count)
    if whorled:  # seven branches at the same height, like the spokes of a wheel
        ring = np.arange(count) // 7
        share = 1 - (1 - (ring + 0.3) / (count / 7)) ** 0.9 + dice.normal(0, 0.003, count)
        turn = np.arange(count) * 2 * np.pi / 7 + ring * 0.45 + dice.normal(0, 0.10, count)
    for i in range(count):
        s, level = share[i], kind.clear + (1 - kind.clear) * share[i]
        if old:
            long = kind.width * high / 2 * (1 - s**3.0) ** 0.7 * lengths[i] * dice.uniform(0.7, 1.1) + 0.25
        elif name == "column_cypress":
            long = kind.width * high / 2 * np.sin(np.pi * min(0.18 + 0.72 * s, 1)) ** 0.8 * dice.uniform(0.85, 1.1)
        else:
            # Lowest branches of trees in a wood are short and half dead.
            long = kind.width * high / 2 * (1 - s) ** (0.72 if slim else 0.9) * min(1, 0.45 + 4 * s) * dice.uniform(0.72, 1.12) + 0.12
        way = np.array([np.cos(turn[i]), 0, np.sin(turn[i])])
        lift = {"cedar": 0.15 + 0.5 * s, "column_cypress": 1.1, "bald_cypress": 0.10 + 0.6 * s, "larch": 0.0 + 0.5 * s, "fir": -0.12 + 0.62 * s, "hemlock": 0.05 + 0.35 * s, "snag": 0.0, "araucaria": 0.02 + 0.45 * s}[name] + dice.normal(0, 0.10)
        t = np.linspace(0, 1, 6)[:, None]
        sag = {"fir": -0.10, "hemlock": 0.10, "larch": -0.14, "cedar": -0.10, "bald_cypress": -0.05, "snag": -0.08, "column_cypress": 0.25, "araucaria": 0.12}[name]
        path = at(level) + way * long * t * np.cos(lift) + np.array([0, 1.0, 0]) * long * (np.sin(lift) * t + sag * t**2 + (0.10 if name in ("fir", "larch") else 0) * t**4)
        path[1:-1] += dice.normal(0, 0.02 * long, (4, 3))
        wide = float(np.interp(level, steps, thick)) * np.clip(0.16 + 0.22 * long / (kind.width * high / 2), 0.1, 0.5)
        if dead:
            path = path[: int(dice.integers(2, 6))]
        paths.append((path, np.linspace(max(wide, 0.012), 0.006, len(path))))
        if not dead:
            fans.append((path, long, s))
    if not old:  # dead twigs under the green crown
        for _ in range(0 if upright or name == "bald_cypress" else 26):
            level = dice.uniform(0.10, kind.clear + 0.06)
            a, turned = at(level), dice.uniform(0, 6.3)
            b = a + np.array([np.cos(turned), dice.uniform(-0.35, 0.1), np.sin(turned)]) * dice.uniform(0.3, 1.1)
            paths.append((np.stack([a, (a + b) / 2 + dice.normal(0, 0.04, 3), b]), np.array([0.012, 0.009, 0.004])))
    if dead:
        return paths, np.zeros((0, 3)), np.zeros((0, 3)), np.zeros((0, 3)), fans
    # Twigs left and right along every branch, in its plane
    total = max(kind.cards * 3, 1200)
    weight = np.array([f[1] ** (1.6 if name != "araucaria" else 1.1) + 0.05 for f in fans])
    which = np.repeat(np.arange(len(fans)), np.maximum(2, np.round(weight / weight.sum() * total).astype(int)))
    m = len(which)
    along = 1 - dice.uniform(0, 1, m) ** 1.15 * 0.82
    lines = np.stack([f[0] for f in fans])
    k = np.minimum((along * 5).astype(int), 4)
    base = lines[which, k] + (lines[which, k + 1] - lines[which, k]) * (along * 5 - k)[:, None]
    ahead = unit(lines[which, k + 1] - lines[which, k])
    side = unit(np.cross(ahead, [0, 1.0, 0])) * np.where(dice.uniform(0, 1, m) < 0.5, 1, -1)[:, None]
    spread = np.radians(dice.normal(48, 10, m)) * np.clip(1.4 - along, 0.15, 1) * (0.55 if upright else 1)
    hang = {"fir": -0.12, "hemlock": -0.02, "larch": -0.35, "cedar": 0.22, "bald_cypress": -0.15, "column_cypress": 0.9, "araucaria": 0.10}[name]
    way = unit(ahead * np.cos(spread)[:, None] + side * np.sin(spread)[:, None] + np.array([0, 1.0, 0]) * (hang + dice.normal(0, 0.16, m))[:, None])
    return paths, base, way, ahead, fans


def _cone(kind: Kind, name: str, variant: int, level: int) -> Plant:
    """Conifers: one straight trunk and branches in tiers."""
    plant, high = Plant(), kind.height
    dice = np.random.default_rng([variant, NAMES.index(name), level])
    paths, base, way, ahead, fans = _cone_frame(name, variant)
    if not len(base):
        _limbs(plant, paths, kind, level, None, 0.8)
        return plant
    bough = kind.leaf + "+"
    wide, tall = span(bough)
    sky = Sky(base + way * tall * 0.4, 0.30 * wide * tall * kind.cards / len(base), high)
    _limbs(plant, paths, kind, level, sky, 0.6)
    axis = lambda p: np.stack([np.zeros(len(p)), p[:, 1], np.zeros(len(p))], 1)
    reach, upright = kind.width * high / 2, name == "column_cypress"
    closed = upright or name == "araucaria"  # no gaps, from afar neither

    def lay(count: int, layer: str, size: float, outer: bool) -> None:
        """Fans of needles, lying flat or a little on edge so that the tree is closed from every side."""
        pool = np.arange(len(base))
        if outer:
            pool = pool[np.linalg.norm(base - axis(base), axis=1) > 0.35 * reach * (1.02 - base[:, 1] / high)]
        pick = pool[np.linspace(0, len(pool) - 1, min(count, len(pool))).astype(int)]
        foot, up, along = base[pick], way[pick], ahead[pick]
        small = np.clip(np.linalg.norm(foot - axis(foot), axis=1) * 0.9 + 0.35, 0.45, 1.0) if layer == bough else 1.0
        sizes = size * dice.uniform(0.8, 1.15, len(pick)) * small
        foot = foot - up * (span(layer)[1] * 0.22 * sizes)[:, None]
        outward = unit(foot + up * 0.5 - axis(foot) + [0, 1e-3, 0])
        flat = unit(np.cross(np.cross(up, [0, 1.0, 0]), up))
        tilt = dice.normal(0, {"cedar": 0.9, "larch": 0.9, "fir": 1.2}.get(name, 1.0), len(pick))[:, None]  # twigs hang from a bough, or nothing would be seen of it from the side
        facing = unit(flat * np.cos(tilt) + unit(np.cross(up, flat)) * np.sin(tilt))
        if upright:
            facing = unit(outward + dice.normal(0, 0.4, outward.shape))
        centre = foot + up * (span(layer)[1] * 0.5 * sizes)[:, None]
        seen = lambda points: np.clip(sky.seen(points) * 1.2 + 0.05, 0, 1) ** (1.0, 1.0, BULKY)[level]
        if upright:  # so dense that only its skin is seen
            out = np.linalg.norm(centre - axis(centre), axis=1)
            rim = np.array([np.percentile(out[np.abs(centre[:, 1] - y) < 0.09 * high], 92) for y in centre[:, 1]])
            seen = 0.12 + 0.75 * np.clip(out / np.maximum(rim, 0.05), 0, 1) ** 2.5
        _cards(plant, foot, up, facing, sizes, unit(outward * 0.8 + np.array([0, 0.75, 0])), layer, seen, 0.15 + 0.45 * foot[:, 1] / high, fold=-0.25 if level == 0 else 0.0)

    if level == 0:
        lay(kind.cards, bough, 1.0, False)
        lay(kind.twigs, kind.leaf, 1.0, True)
    elif level == 1:
        lay(int(kind.cards * (0.60 if closed else 0.52)), bough, 1.3, False)
    else:
        lay(int(kind.cards * (0.34 if closed else 0.20)), bough, 1.7 if upright else 1.9, False)
    tip = paths[0][0][-1]
    long = 0.7 if level < 2 else 1.0
    _cards(plant, np.tile(tip - [0, 0.75 * span(bough)[1] * long, 0], (2, 1)), np.array([[0, 1.0, 0]] * 2), np.array([[1.0, 0, 0], [0, 0, 1.0]]), long, np.array([[0, 1.0, 0.1]] * 2), bough, 1.0, 0.6)
    return plant


def _palm(kind: Kind, name: str, variant: int, level: int) -> Plant:
    """Palms and tree ferns: a column and feather fronds that bend down."""
    plant, high = Plant(), kind.height
    dice = np.random.default_rng(1000 * variant + NAMES.index(name))
    top = high - {"royal_palm": 0.9, "betel": 0.8, "tree_fern": 0.35, "date_palm": 2.9}[name]
    rough = name in ("tree_fern", "date_palm")
    steps = np.linspace(0, 1, (18, 9, 5)[level])
    bow = dice.normal(0, 0.012, 2) * high * (1.8 if rough else 1)
    path = np.stack([np.sin(steps * 2) * bow[0], steps * top - DEEP * (steps == 0), np.sin(steps * 1.7) * bow[1]], 1)
    swell = {"royal_palm": ([0, 0.05, 0.10, 0.5, 0.80, 0.815, 1], [1.5, 1.15, 0.95, 1.12, 0.80, 0.70, 0.34]), "betel": ([0, 0.03, 0.84, 0.86, 0.92, 1], [1.5, 1.0, 0.9, 1.35, 1.25, 0.6]), "tree_fern": ([0, 0.15, 1], [1.7, 1.0, 0.8]), "date_palm": ([0, 0.2, 0.8, 1], [1.15, 1.0, 1.1, 0.7])}[name]
    _tube(plant, path, kind.trunk * high * np.interp(steps, *swell), (14, 8, 5)[level], BARK["cedar" if rough else "ringed"], 0.9)
    if not rough:  # the green shaft of leaf sheaths
        low = 0.80 if name == "royal_palm" else 0.84
        green = np.linspace(low, 1, 5)
        line = np.stack([np.interp(green, steps, path[:, k]) for k in range(3)], 1)
        _tube(plant, line, kind.trunk * high * (np.interp(green, *swell) * [1.12, 1.06, 1.05, 1.05, 1.1]), (14, 8, 5)[level], BARK["shaft"], 0.85)
    fronds = kind.cards if level < 2 else max(6, int(kind.cards * 0.7))
    bends = (7, 4, 2)[level]
    wide, long = span(kind.leaf)
    crown = path[-1] - [0, 0.05, 0]
    for i in range(fronds):
        share = i / fronds
        turn, lift = i * 2.39996 + dice.normal(0, 0.12), {"royal_palm": 1.25 - 1.55 * share, "betel": 1.30 - 1.25 * share, "tree_fern": 0.95 - 0.75 * share, "date_palm": 1.40 - 1.75 * share}[name] + dice.normal(0, 0.07)
        drop = {"royal_palm": 1.35, "betel": 0.75, "tree_fern": 1.05, "date_palm": 1.45}[name] * dice.uniform(0.85, 1.15)
        out, twist = np.array([np.cos(turn), 0, np.sin(turn)]), dice.normal(0, 0.25)
        size = dice.uniform(0.88, 1.08)
        line = [crown + out * 0.04]
        for r in lift - drop * (np.arange(bends) + 0.35) / bends:
            line.append(line[-1] + (out * np.cos(r) + np.array([0, 1, 0]) * np.sin(r)) * long * size / bends)
        across = unit(np.cross(out, [0, 1.0, 0]) + np.array([0, twist, 0])) * wide / 2 * size
        for k in range(bends):
            a, b = line[k], line[k + 1]
            n = unit(np.cross(across, b - a))
            n = n if n[1] > 0 else -n
            normal = unit(n + out * 0.25)
            v0, v1 = 1 - k / bends, 1 - (k + 1) / bends
            fold = -n * wide * 0.5 * (0.34 if name != "tree_fern" else 0.12)  # both halves of a frond hang a little
            # Leaflets of a royal palm stand in several rows, so its fronds look like feather dusters.
            rows = ((-1, 0.0, 1), (1, 1.0, 1), (-1, 1.0, -0.9), (1, 0.0, -0.9)) if name == "royal_palm" and level < 2 else ((-1, 0.0, 1), (1, 1.0, 1))
            for sign, u, hang in rows:
                e0, e1 = a + across * sign * 0.92 + fold * hang, b + across * sign * 0.92 + fold * hang
                corners = np.array([[a, e0, e1], [a, e1, b]])
                uv = np.array([[[0.5, v0], [u, v0], [u, v1]], [[0.5, v0], [u, v1], [0.5, v1]]])
                swing = 0.2 + 0.8 * np.array([[k, k, k + 1], [k, k + 1, k + 1]]) / bends
                plant.triangles(corners, np.broadcast_to(unit(normal + across * sign * 0.25), (2, 3, 3)), uv, LAYERS.index(kind.leaf), 0.55 + 0.4 * k / bends - 0.15 * share, swing, 1.0)
    return plant


def _bamboo(kind: Kind, name: str, variant: int, level: int) -> Plant:
    """A clump of thin canes that lean outwards and nod at the tip."""
    plant, high = Plant(), kind.height
    dice = np.random.default_rng(1000 * variant + NAMES.index(name))
    lines, spots, ways = [], [], []
    for i in range(kind.stems):
        turn, tall = i * 2.39996 + dice.normal(0, 0.3), high * dice.uniform(0.72, 1.04)
        out = np.array([np.cos(turn), 0, np.sin(turn)])
        foot = out * np.sqrt((i + 0.3) / kind.stems) * 0.85
        t = np.linspace(0, 1, 13)[:, None]
        lean = kind.width * high * 0.5 * dice.uniform(0.1, 1.0)
        path = foot + out * lean * t**2.4 + np.array([0, 1, 0]) * tall * (t - 0.16 * t**4)
        path[0, 1] = -0.3
        lines.append((path, 0.042 * dice.uniform(0.75, 1.2) * np.interp(t[:, 0], [0, 0.55, 1], [1, 0.85, 0.12])))
        each = kind.twigs // kind.stems
        at = kind.clear + (1 - kind.clear) * ((np.arange(each) + dice.uniform(0, 1, each)) / each) ** 0.8
        spots.append(np.stack([np.interp(at, t[:, 0], path[:, k]) for k in range(3)], 1))
        ahead = np.stack([np.interp(at, t[:, 0], np.gradient(path[:, k])) for k in range(3)], 1)
        ways.append(unit(unit(dice.normal(0, 1, (each, 3)) * [1, 0.2, 1]) + unit(ahead) * 0.55 + out * 0.2))
    spot, way = np.concatenate(spots), np.concatenate(ways)
    wide, tall = span(kind.leaf)
    sky = Sky(spot + way * tall / 2, 0.24 * wide * tall, high)
    for i, (path, thick) in enumerate(lines):
        if level == 2 and i % 3:
            continue
        path, thick = _thinned(path, thick, (1, 2, 4)[level])
        _tube(plant, path, thick, (6, 4, 3)[level], BARK["ringed"], np.clip(sky.seen(path, 1.5) + 0.08, 0, 1), np.linspace(0, 1, len(path)) ** 2 * 0.6)
    _foliage(plant, kind, np.random.default_rng([variant, level]), level, spot, way, np.array([0, high * 0.45, 0]), high * 0.6, sky)
    return plant


def _tuft(kind: Kind, name: str, variant: int, level: int) -> Plant:
    plant, dice = Plant(), np.random.default_rng(1000 * variant + NAMES.index(name))
    n = kind.cards if level < 2 else 3
    turn = np.arange(n) * np.pi / n + dice.uniform(0, 1)
    facing = np.stack([np.cos(turn), np.zeros(n), np.sin(turn)], 1)
    foot = np.stack([dice.normal(0, 0.12, n), np.full(n, -0.05), dice.normal(0, 0.12, n)], 1)
    _cards(plant, foot, np.tile([0, 1.0, 0], (n, 1)) + facing * 0.12, facing, dice.uniform(0.85, 1.1, n), np.tile([0, 1.0, 0], (n, 1)), kind.leaf, 0.9, 0.8)
    return plant


def _hedge(kind: Kind, name: str, variant: int, level: int) -> Plant:
    """A piece of a clipped hedge, one metre and a bit along x: twigs that all end at the same flat faces."""
    plant, dice = Plant(), np.random.default_rng(1000 * variant + NAMES.index(name))
    long, deep, high = 0.62, 0.36, kind.height
    layer = kind.leaf if level == 0 else kind.leaf + "+"
    n, size = ((330, 0.62), (46, 0.55), (15, 0.95))[level]
    wide, tall = span(layer)
    # Top, front and back; the ends touch the next piece.
    face = dice.choice(3, n, p=[0.36, 0.32, 0.32])
    along, share = dice.uniform(-long, long, n), dice.uniform(0, 1, n)
    out = np.array([[0, 1.0, 0], [0, 0, 1.0], [0, 0, -1.0]])[face]
    tip = np.where((face == 0)[:, None], np.stack([along, np.full(n, high), (share * 2 - 1) * deep], 1), np.stack([along, 0.06 + share * (high - 0.06), out[:, 2] * deep], 1))
    tip += dice.normal(0, 0.012, (n, 3)) + out * dice.uniform(-0.05, 0.03, n)[:, None]
    way = unit(out + np.array([0, 0.55, 0]) + dice.normal(0, 0.45, (n, 3)))
    size = size * dice.uniform(0.8, 1.15, n)
    facing = unit(out + dice.normal(0, 0.45, (n, 3)))
    seen = np.clip(0.35 + 0.65 * tip[:, 1] / high, 0, 1)
    _cards(plant, tip - way * (tall * 0.94 * size)[:, None], way, facing, size, unit(out + [0, 0.3, 0]), layer, seen, 0.15, fold=0.4 if level == 0 else 0.0)
    if level < 2:
        for at in np.arange(-2, 3) * 0.24:
            _tube(plant, np.array([[at, -0.2, 0], [at + dice.normal(0, 0.05), high * 0.4, dice.normal(0, 0.06)], [at + dice.normal(0, 0.12), high * 0.85, dice.normal(0, 0.12)]]), np.array([0.018, 0.013, 0.005]), 4, BARK[kind.bark], 0.35)
    return plant


FORMS = {"crown": _crown, "cone": _cone, "palm": _palm, "bamboo": _bamboo, "tuft": _tuft, "hedge": _hedge}


def grow(name: str, variant: int, level: int = 0) -> Plant:
    """level 0 is for close up, 1 from about 15 m, 2 from about 40 m, 3 throws the shadows."""
    kind = KINDS[name]
    plant = FORMS[kind.form](kind, name, variant, min(level, 2))
    return plant.thinned(0.55) if level == 3 else plant
