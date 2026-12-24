"""Grow trees from a few numbers: a trunk, limbs that reach for the parts of the crown, and cards of leaves.

Lengths are metres for a tree of the kind's usual height. Axes are those of the game: y up.
A plant is a list of arrays: position, normal, uv, colour. Colour holds the layer of the picture, the shade
inside the crown, how far the part swings in the wind, and whether it is bark (0) or leaf (1).
"""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
from scipy.cluster.vq import kmeans2

from .leaves import LAYERS

BARK = {"rough": 0, "smooth": 1, "ringed": 2}


@dataclass(frozen=True)
class Kind:
    leaf: str
    bark: str
    height: float  # usual height
    form: str = "crown"  # crown, cone, palm, bamboo, tuft
    width: float = 0.8  # of the crown, in shares of the height
    clear: float = 0.28  # height of the lowest leaves, in shares of the height
    trunk: float = 0.022  # radius at the foot, in shares of the height
    lobes: int = 8
    cards: int = 300
    card: float = 1.7  # metres
    flat: float = 0.75  # height of a lobe against its width
    stems: int = 1
    hanging: float = 0.0
    solid: bool = True  # the trunk stops the player


KINDS = {
    "broadleaf": Kind("broadleaf", "rough", 11, width=0.85, lobes=9, cards=330),
    "banyan": Kind("banyan", "smooth", 11, width=1.25, clear=0.24, trunk=0.045, lobes=11, cards=420, stems=3, hanging=1.0),
    "sweetgum": Kind("sweetgum", "rough", 14, width=0.5, clear=0.2, lobes=9, cards=330, card=1.6, flat=0.9),
    "flame": Kind("pinnate", "smooth", 10, width=1.35, clear=0.45, lobes=9, cards=300, card=1.9, flat=0.4),
    "cedar": Kind("fir", "rough", 20, form="cone", width=0.30, clear=0.18, trunk=0.016, cards=420, card=2.4),
    "bald_cypress": Kind("cypress", "rough", 14, form="cone", width=0.36, clear=0.10, trunk=0.017, cards=420, card=1.8),
    "pine": Kind("pine", "rough", 14, width=0.62, clear=0.42, lobes=10, cards=300, card=1.7, flat=0.42),
    "royal_palm": Kind("palm", "ringed", 13, form="palm", width=0.55, trunk=0.018, cards=17, card=3.9),
    "cherry": Kind("cherry", "smooth", 5.5, width=1.1, clear=0.26, trunk=0.022, lobes=7, cards=230, card=1.1, flat=0.6),
    "bamboo": Kind("bamboo", "ringed", 11, form="bamboo", width=0.6, clear=0.25, trunk=0.004, cards=260, card=1.7, stems=16, solid=False),
    "shrub": Kind("shrub", "smooth", 1.7, width=1.15, clear=0.02, trunk=0.012, lobes=6, cards=90, card=0.62, solid=False),
    "reed": Kind("reed", "smooth", 1.9, form="tuft", cards=7, card=1.9, solid=False),
    "fern": Kind("fern", "smooth", 0.7, form="tuft", cards=5, card=0.85, solid=False),
}
NAMES = list(KINDS)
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
        self.colours.append(np.stack([full(layer / 32), full(shade), full(swing), full(leaf)], 1))

    def arrays(self) -> list[np.ndarray]:
        return [np.concatenate(v).astype(np.float32) for v in (self.points, self.normals, self.uvs, self.colours)]

    @property
    def count(self) -> int:
        return sum(len(p) for p in self.points) // 3


def unit(v):
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)


def _tube(plant: Plant, path: np.ndarray, radius: np.ndarray, sides: int, bark: int, shade=1.0, swing=0.0) -> None:
    """A stem through the points of path."""
    ahead = unit(np.gradient(path, axis=0))
    side = np.cross(ahead, np.where(np.abs(ahead[:, 1:2]) < 0.9, [[0, 1, 0]], [[1, 0, 0]]))
    # Carry the first side along the stem, or the tube would twist.
    for i in range(1, len(side)):
        side[i] = side[i - 1] - ahead[i] * (side[i - 1] @ ahead[i])
    side = unit(side)
    up = np.cross(ahead, side)
    angle = np.linspace(0, 2 * np.pi, sides + 1)
    ring = side[:, None] * np.cos(angle)[None, :, None] + up[:, None] * np.sin(angle)[None, :, None]
    v = path[:, None] + ring * np.asarray(radius)[:, None, None]
    run = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))])
    around = max(1.0, round(2 * np.pi * float(np.max(radius)) / 0.8))
    uv = np.stack([np.broadcast_to(angle / (2 * np.pi) * around, v.shape[:2]), np.broadcast_to(run[:, None] / 1.6, v.shape[:2])], 2)
    corners, normals, uvs = [], [], []
    for a, b, c in (((0, 0), (1, 0), (1, 1)), ((0, 0), (1, 1), (0, 1))):
        pick = lambda f: np.stack([f[r:len(path) - 1 + r, s:sides + s] for r, s in (a, b, c)], 2).reshape(-1, 3, f.shape[2])
        corners.append(pick(v)), normals.append(pick(ring)), uvs.append(pick(uv))
    plant.triangles(np.concatenate(corners), np.concatenate(normals), np.concatenate(uvs), bark, shade, swing, 0.0)


def _cards(plant: Plant, foot, up, facing, width, height, normals, layer: int, shade, swing) -> None:
    """Flat pictures of twigs. foot is the middle of the lower edge."""
    side = unit(np.cross(up, facing)) * np.asarray(width).reshape(-1, 1) / 2
    top = unit(up) * np.asarray(height).reshape(-1, 1)
    a, b, c, d = foot - side, foot + side, foot + side + top, foot - side + top
    corners = np.concatenate([np.stack([a, b, c], 1), np.stack([a, c, d], 1)])
    # Corners lean outwards, so a card is lit like a small bulge and not like a sheet of paper.
    lean = lambda s, t: unit(normals + unit(side) * s * 0.55 + unit(top) * t * 0.35)
    na, nb, nc, nd = lean(-1, -1), lean(1, -1), lean(1, 1), lean(-1, 1)
    corner_normals = np.concatenate([np.stack([na, nb, nc], 1), np.stack([na, nc, nd], 1)])
    n = len(foot)
    uvs = np.concatenate([np.tile([[0, 1], [1, 1], [1, 0]], (n, 1, 1)), np.tile([[0, 1], [1, 0], [0, 0]], (n, 1, 1))])
    double = lambda v: np.tile(np.broadcast_to(np.asarray(v, float), n), 2)[:, None]
    plant.triangles(corners, corner_normals, uvs, layer, double(shade), double(swing), 1.0)


def _curve(start, end, rise: float, steps: int) -> np.ndarray:
    """From start to end, leaving steeply and levelling out."""
    t = np.linspace(0, 1, steps)[:, None]
    middle = start + (end - start) * 0.5 + np.array([0, rise, 0])
    return (1 - t) ** 2 * start + 2 * t * (1 - t) * middle + t**2 * end


def _crown(kind: Kind, dice, detail: float) -> Plant:
    """Trees whose crown is a heap of rounded lobes, each held by one limb."""
    plant, high = Plant(), kind.height
    reach, low = kind.width * high / 2, kind.clear * high
    layer, bark = LAYERS.index(kind.leaf), BARK[kind.bark]
    # Lobes: one on top, the others around it at different heights.
    n = kind.lobes
    turn = np.arange(n) * 2.39996 + dice.uniform(0, 6)
    level = np.linspace(0.12, 0.9, n) + dice.uniform(-0.06, 0.06, n)
    out = np.sqrt(np.clip(1 - ((level - 0.32) / 0.72) ** 2, 0.02, 1)) * 0.66 * reach * dice.uniform(0.85, 1.1, n)
    centre = np.stack([np.cos(turn) * out, low + (high - low) * (0.16 + 0.68 * level), np.sin(turn) * out], 1)
    size = reach * dice.uniform(0.40, 0.56, n) * (1.08 - 0.3 * level)
    size = np.minimum(size, (high - centre[:, 1]) / max(kind.flat, 0.55) + 0.25 * reach)
    heart = np.array([0, low + (high - low) * 0.42, 0])

    trunks = []
    for s in range(kind.stems):
        around = s * 2 * np.pi / kind.stems + dice.uniform(0, 1)
        foot = np.array([np.cos(around), 0, np.sin(around)]) * kind.trunk * high * (0.9 if kind.stems > 1 else 0)
        top = foot * (4.0 if kind.stems > 1 else 1) + np.array([dice.normal(0, 0.03) * high, low + (high - low) * (0.55 if kind.stems == 1 else 0.35), dice.normal(0, 0.03) * high])
        path = _curve(foot, top, 0, 7 if detail > 0.5 else 4)
        path[1:-1] += dice.normal(0, 0.012 * high, (len(path) - 2, 3)) * [1, 0, 1]
        thick = kind.trunk * high * (1.0 if kind.stems == 1 else 0.7) * np.interp(np.linspace(0, 1, len(path)), [0, 0.06, 0.5, 1], [1.5, 1.05, 0.8, 0.42])
        path[0, 1] = -0.4
        _tube(plant, path, thick, 9 if detail > 0.5 else 5, bark, 0.85)
        trunks.append((path, thick))
    for i in range(n):
        path, thick = trunks[i % len(trunks)]
        at = float(np.clip(0.40 + 0.5 * (level[i] + dice.uniform(-0.1, 0.1)), 0.35, 0.97)) * (len(path) - 1)
        start = np.array([np.interp(at, np.arange(len(path)), path[:, k]) for k in range(3)])
        radius = float(np.interp(at, np.arange(len(path)), thick)) * 0.72
        limb = _curve(start, centre[i], 0.12 * reach, 6 if detail > 0.5 else 3)
        _tube(plant, limb, np.linspace(radius, radius * 0.35, len(limb)), 6 if detail > 0.5 else 3, bark, 0.62, np.linspace(0, 0.15, 3))
        if detail > 0.5:
            for _ in range(4):
                a = limb[int(dice.integers(2, len(limb)))]
                b = centre[i] + unit(dice.normal(0, 1, 3)) * size[i] * 0.75 * [1, kind.flat, 1]
                _tube(plant, _curve(a, b, 0.05 * reach, 4), np.linspace(radius * 0.32, radius * 0.08, 4), 3, bark, 0.5, 0.2)
        if kind.hanging and detail > 0.5 and level[i] < 0.6:  # aerial roots of a banyan
            for _ in range(3):
                a = limb[int(dice.integers(1, len(limb) - 1))] + dice.normal(0, 0.1, 3)
                b = np.array([a[0], a[1] * dice.uniform(0.05, 0.6), a[2]])
                _tube(plant, np.stack([a, (a + b) / 2 + dice.normal(0, 0.05, 3), b]), np.array([0.02, 0.014, 0.008]) * high / 8, 3, bark, 0.55, 0.3)

    # Cards sit in the outer half of every lobe, evenly spread, none deep inside the crown.
    count = max(24, int(kind.cards * detail))
    weight = size**2 / np.sum(size**2)
    which = dice.choice(n, count * 5, p=weight)
    way = unit(dice.normal(0, 1, (count * 5, 3)))
    spot = centre[which] + way * (size[which] * dice.uniform(0.55, 1.0, count * 5) ** 0.6)[:, None] * [1, kind.flat, 1]
    relative = (spot[:, None] - centre[None]) / (size[None, :, None] * np.array([1, kind.flat, 1]))
    buried = (np.linalg.norm(relative, axis=2) < 0.72).sum(1) - (np.linalg.norm(relative[np.arange(len(spot)), which], axis=1) < 0.72)
    spot, way, which = (v[(buried == 0) & (spot[:, 1] > low * 0.8)] for v in (spot, way, which))
    _, group = kmeans2(spot, min(count, len(spot)), minit="points", seed=1, iter=3)
    first = np.array([np.argmax(group == g) for g in np.unique(group)])
    spot, way, which = spot[first], way[first], which[first]
    outward = unit(unit(spot - heart) * [1, 1.15, 1] + way * 0.7)
    up = unit(outward * 0.75 + np.array([0, 0.5 - 0.9 * kind.hanging * 0.4, 0]) + dice.normal(0, 0.38, spot.shape))
    facing = unit(np.cross(up, dice.normal(0, 1, spot.shape)) + 0.5 * outward)
    side = kind.card * (high / kind.height) * (0.5 / max(detail, 0.12)) ** 0.42 * dice.uniform(0.85, 1.2, len(spot)) if detail < 0.5 else kind.card * dice.uniform(0.85, 1.2, len(spot))
    depth = np.linalg.norm((spot - heart) / [reach, (high - low) * 0.55, reach], axis=1)
    shade = np.clip(0.30 + 0.62 * depth + 0.16 * (spot[:, 1] - low) / (high - low), 0.3, 1.0)
    _cards(plant, spot - up * side[:, None] * 0.45, up, facing, side, side, outward, layer, shade, 0.35 + 0.65 * np.clip(depth, 0, 1))
    return plant


def _cone(kind: Kind, dice, detail: float) -> Plant:
    """Conifers: one straight trunk, branches in tiers that get shorter towards the tip."""
    plant, high = Plant(), kind.height
    layer, bark = LAYERS.index(kind.leaf), BARK[kind.bark]
    steps = np.linspace(0, 1, 8 if detail > 0.5 else 4)
    trunk = np.stack([np.sin(steps * 3 + dice.uniform(0, 6)) * 0.006 * high, steps * high * 0.97 - 0.4 * (steps == 0), np.cos(steps * 2) * 0.006 * high], 1)
    _tube(plant, trunk, kind.trunk * high * np.interp(steps, [0, 0.05, 1], [1.45, 1.0, 0.08]), 8 if detail > 0.5 else 5, bark, 0.8)
    count = max(24, int(kind.cards * detail))
    level = kind.clear + (1 - kind.clear) * (np.arange(count) + dice.uniform(0, 1, count)) / count
    level = 1 - (1 - level) ** 0.75 * (1 - kind.clear) ** 0.25  # more branches where the cone is wide
    reach = kind.width * high / 2 * np.clip(1 - (level - kind.clear) / (1 - kind.clear), 0.02, 1) ** 0.8 * np.clip((level - kind.clear) * 6 + 0.55, 0, 1)
    turn = np.arange(count) * 2.39996
    out = np.stack([np.cos(turn), np.zeros(count), np.sin(turn)], 1)
    place = dice.uniform(0.25, 0.75, count)
    side = kind.card * (0.5 / max(detail, 0.12)) ** 0.42 * np.ones(count) if detail < 0.5 else kind.card * dice.uniform(0.85, 1.15, count)
    side = np.minimum(side, 0.55 * side + reach * 0.9)
    foot = out * (reach * place)[:, None] - out * side[:, None] * 0.25 + np.array([0, 1, 0]) * (level * high + 0.10 * reach)[:, None]
    up = unit(out + np.array([0, 1, 0]) * (-0.28 + 0.75 * level)[:, None] + dice.normal(0, 0.14, (count, 3)))
    # Half of the sprays lie flat, half stand on edge, so the tree is closed from every side.
    flat = np.where((np.arange(count) % 2 == 0)[:, None], np.array([[0, 1.0, 0]]), np.cross(up, [0, 1.0, 0]))
    normal = unit(out * 0.8 + np.array([0, 0.75, 0]))
    shade = np.clip(0.42 + 0.6 * place, 0, 1)
    _cards(plant, foot, up, flat + dice.normal(0, 0.18, (count, 3)), side, side, normal, layer, shade, 0.2 + 0.5 * level)
    tip = np.array([[0, high * 0.99 - kind.card * 0.6, 0]] * 2)
    _cards(plant, tip, np.array([[0, 1.0, 0]] * 2), np.array([[1.0, 0, 0], [0, 0, 1.0]]), kind.card * 0.45, kind.card * 0.62, np.array([[0, 1.0, 0.1]] * 2), layer, 1.0, 0.8)
    return plant


def _palm(kind: Kind, dice, detail: float) -> Plant:
    """Royal palm: a smooth column, a green shaft, and feather fronds that bend down."""
    plant, high = Plant(), kind.height
    layer = LAYERS.index(kind.leaf)
    top = high - 0.9
    steps = np.linspace(0, 1, 8 if detail > 0.5 else 4)
    path = np.stack([np.sin(steps * 2) * 0.05, steps * top - 0.4 * (steps == 0), np.zeros_like(steps)], 1)
    _tube(plant, path, kind.trunk * high * np.interp(steps, [0, 0.08, 0.5, 0.86, 0.9, 1], [1.25, 0.95, 1.1, 0.75, 0.62, 0.3]), 10 if detail > 0.5 else 5, BARK[kind.bark], 1.0)
    fronds = kind.cards if detail > 0.5 else 11
    bends = 4 if detail > 0.5 else 2
    for i in range(fronds):
        turn, lift = i * 2.39996, 1.15 - 1.55 * i / fronds + dice.normal(0, 0.06)
        out = np.array([np.cos(turn), 0, np.sin(turn)])
        t = np.linspace(0, 1, bends + 1)
        rise = lift - 1.45 * t  # the frond starts upwards and curves down
        step = kind.card / bends
        path = np.concatenate([[[path_x, top - 0.1, path_z]] for path_x, path_z in [(0.05 * out[0], 0.05 * out[2])]])
        for r in rise[:-1]:
            path = np.vstack([path, path[-1] + (out * np.cos(r) + np.array([0, 1, 0]) * np.sin(r)) * step])
        across = np.cross(out, [0, 1.0, 0]) * 0.95
        for k in range(bends):
            a, b = path[k], path[k + 1]
            n = unit(np.cross(across, b - a))
            n = n if n[1] > 0 else -n
            normal = unit(n + out * 0.3)
            v0, v1 = 1 - k / bends, 1 - (k + 1) / bends
            fold = np.array([0, -0.30, 0])  # both halves of a frond hang a little
            for sign, u in ((-1, 0.0), (1, 1.0)):
                e0, e1 = a + across * sign + fold, b + across * sign + fold
                corners = np.array([[a, e0, e1], [a, e1, b]])
                uv = np.array([[[0.5, v0], [u, v0], [u, v1]], [[0.5, v0], [u, v1], [0.5, v1]]])
                swing = 0.25 + 0.75 * np.array([[k, k, k + 1], [k, k + 1, k + 1]]) / bends
                plant.triangles(corners, np.broadcast_to(normal, (2, 3, 3)), uv, layer, 0.75 + 0.25 * k / bends, swing, 1.0)
    return plant


def _bamboo(kind: Kind, dice, detail: float) -> Plant:
    """A clump of thin canes that lean outwards and nod at the tip."""
    plant, high = Plant(), kind.height
    stems = kind.stems if detail > 0.5 else 7
    each = max(4, int(kind.cards * detail / stems))
    layer = LAYERS.index(kind.leaf)
    for i in range(stems):
        turn, tall = i * 2.39996, high * dice.uniform(0.75, 1.0)
        out = np.array([np.cos(turn), 0, np.sin(turn)])
        foot = out * np.sqrt(i / stems) * 0.75
        t = np.linspace(0, 1, 8 if detail > 0.5 else 4)[:, None]
        lean = kind.width * high * 0.5 * dice.uniform(0.5, 1.0)
        path = foot + out * lean * t**2.6 + np.array([0, 1, 0]) * tall * (t - 0.12 * t**4)
        path[0, 1] = -0.3
        _tube(plant, path, 0.045 * np.interp(t[:, 0], [0, 0.6, 1], [1, 0.8, 0.15]), 5 if detail > 0.5 else 3, BARK["ringed"], 0.8, 0.0)
        at = kind.clear + (1 - kind.clear) * (np.arange(each) + dice.uniform(0, 1, each)) / each
        spot = np.stack([np.interp(at, t[:, 0], path[:, k]) for k in range(3)], 1)
        way = unit(dice.normal(0, 1, (each, 3)) * [1, 0.35, 1] + out * 0.35 + [0, 0.25, 0])
        side = kind.card * dice.uniform(0.8, 1.2, each) * (1.0 if detail > 0.5 else 1.75)
        _cards(plant, spot, way, np.cross(way, dice.normal(0, 1, (each, 3))), side, side, unit(way + out * 0.5 + [0, 0.6, 0]), layer, 0.5 + 0.5 * at, 0.4 + 0.6 * at)
    return plant


def _tuft(kind: Kind, dice, detail: float) -> Plant:
    plant = Plant()
    n = kind.cards if detail > 0.5 else 3
    turn = np.arange(n) * np.pi / n + dice.uniform(0, 1)
    facing = np.stack([np.cos(turn), np.zeros(n), np.sin(turn)], 1)
    foot = np.stack([dice.normal(0, 0.12, n), np.full(n, -0.05), dice.normal(0, 0.12, n)], 1)
    size = kind.card * dice.uniform(0.85, 1.1, n)
    _cards(plant, foot, np.tile([0, 1.0, 0], (n, 1)) + facing * 0.12, facing, size, size, np.tile([0, 1.0, 0], (n, 1)), LAYERS.index(kind.leaf), 0.9, 0.8)
    return plant


FORMS = {"crown": _crown, "cone": _cone, "palm": _palm, "bamboo": _bamboo, "tuft": _tuft}


def grow(name: str, variant: int, detail: float = 1.0) -> Plant:
    """detail 1 is for close up, 0.25 for the middle distance."""
    kind = KINDS[name]
    return FORMS[kind.form](kind, np.random.default_rng(1000 * variant + NAMES.index(name)), detail)
