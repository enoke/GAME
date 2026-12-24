"""Shared parts for the mountains of Hsinchu County: rock towers and cliffs, giant trees, timber houses, hanging bridges."""

from __future__ import annotations

from functools import lru_cache

import numpy as np
from shapely.geometry import LineString, Point, Polygon
from shapely.ops import nearest_points, unary_union

from ..mesh import Mesh
from . import _hsinchu_parts as H

MAP = H.OSM
DTM = {"source": "內政部 20 公尺網格數值地形模型", "license": "政府資料開放授權條款 1.0", "credit": "內政部地政司", "url": "https://data.gov.tw/dataset/35430"}
ORTHO = {"source": "國土測繪圖資服務雲 正射影像（量測位置與屋頂用，不含影像本身）", "license": "facts only", "credit": "內政部國土測繪中心", "url": "https://maps.nlsc.gov.tw/"}

ROCK = tuple(H.tone(c) for c in ("#756d64", "#6b645b", "#625b53", "#57514b", "#7a7165", "#6d675a"))
OCHRE = tuple(H.tone(c) for c in ("#97775a", "#87694c"))
MOSS = H.tone("#5d6338")
BARK = tuple(H.tone(c, 0.6) for c in ("#80705f", "#716052"))
LEAF = tuple(H.tone(c) for c in ("#6f8450", "#5d7345", "#80935a"))
PLANK, BEAM, SHAKE = H.tone("#8a6242"), H.tone("#5a3f2c"), H.tone("#55504a")
STEEL, ROPE = H.tone("#8f9290"), H.tone("#3a3c3d")


def add_areas(features: list, key: str, anchors: dict, areas) -> None:
    """Adds ground that the map does not know, once. For amend(), which is not told the frame.

    anchors gives named things of the map with their distance (east, north) from the origin of areas; the first one that is
    found is enough. areas are (kind, type, points). An area of the type "quarry" keeps the woods away and is not drawn.
    """
    if any(f["tags"].get("landmark") == key for f in features):
        return
    known = [f for f in features if f["tags"].get("name") in anchors and f["shape"] != "line" and f["points"]]
    if known:
        order = list(anchors)
        f = min(known, key=lambda f: order.index(f["tags"]["name"]))
        origin = np.mean(np.asarray(f["points"], float)[:, :2], 0) - anchors[f["tags"]["name"]]
        features += [{"kind": kind, "type": sort, "shape": "area", "tags": {kind: sort, "landmark": key}, "points": (np.asarray(points, float) + origin).round(2).tolist()} for kind, sort, points in areas]


def clear(features: list, key: str, anchors: dict, rings, ground=("landuse", "grass")) -> None:
    """Open land where the land cover data shows closed forest, such as the yards and fields of a village."""
    add_areas(features, key, anchors, [(*ground, ring) for ring in rings] + [("landuse", "quarry", ring) for ring in rings])


def ragged(ring, seed: int, step: float = 6.0, swing: float = 9.0) -> list:
    """The same outline with a border that wavers, as the edge of a wood does. Straight sides of a few hundred metres look cut."""
    line = np.array(Polygon(ring).exterior.segmentize(step).coords)[:-1]
    run = np.roll(line, -1, 0) - np.roll(line, 1, 0)
    side = np.c_[run[:, 1], -run[:, 0]] / np.maximum(np.hypot(*run.T), 1e-9)[:, None]
    # The noise depends on the place, not on the number of the point, so that it stays when a corner is moved.
    wave = noise(line[:, 0] / 26, line[:, 1] / 26, seed) + 0.6 * noise(line[:, 0] / 10, line[:, 1] / 10, seed + 1)
    parts = Polygon(line + side * wave[:, None] * swing).buffer(0)
    return np.array(max(getattr(parts, "geoms", [parts]), key=lambda part: part.area).exterior.coords)[:-1].round(1).tolist()


def scattered(frame, features, position, rings, taken, kinds, count: int, seed: int, room: float = 3.0) -> list[dict]:
    """For trees(): single trees on cleared land. taken is what they keep away from, kinds are (species, share, lowest, highest)."""
    random = np.random.default_rng(seed)
    x, y = frame.to_local(*position)
    land = unary_union([Polygon(ring).buffer(0) for ring in rings])
    low, high = np.array(land.bounds[:2]), np.array(land.bounds[2:])
    ways = trails(features, (x, y), float(np.hypot(*(high - low))) + 200)
    closed = unary_union([taken.buffer(room), *([ways.buffer(3.0)] if ways is not None else [])])
    share = np.array([k[1] for k in kinds], float)
    result, tries = [], 0
    while len(result) < count and tries < 40 * count:
        tries += 1
        p = random.uniform(low, high)
        species, _, shortest, tallest = kinds[random.choice(len(kinds), p=share / share.sum())]
        if land.contains(Point(p)) and not closed.contains(Point(p + [x, y])):
            result.append({"species": species, "x": x + p[0], "y": y + p[1], "height": random.uniform(shortest, tallest)})
    return result


# --- rock ------------------------------------------------------------------------------------------------------

def noise(u, v, seed: int, wrap: int = 0) -> np.ndarray:
    """Smooth random field between about -1 and 1 with cells of size 1. wrap makes it repeat after that many cells in u."""
    u, v = np.broadcast_arrays(np.asarray(u, float), np.asarray(v, float))
    i, j = np.floor(u).astype(int), np.floor(v).astype(int)
    s, t = u - i, v - j
    s, t = s * s * (3 - 2 * s), t * t * (3 - 2 * t)
    table = np.random.default_rng(seed).uniform(-1, 1, (256, 256))
    column = lambda k: (k % wrap if wrap else k) % 256
    at = lambda a, b: table[b % 256, column(a)]
    return (at(i, j) * (1 - s) + at(i + 1, j) * s) * (1 - t) + (at(i, j + 1) * (1 - s) + at(i + 1, j + 1) * s) * t


def relief(arc, z, length: float, seed: int, column: float = 8.0, bed: float = 9.0) -> np.ndarray:
    """How far a rock face stands out: upright joints split it into columns, beds step it in and out, noise breaks both.

    arc is the distance along the face and length the whole way round, so that both ends of a tower meet.
    """
    random = np.random.default_rng(seed)
    whole = lambda size: max(3, int(round(length / size)))
    waved = z + noise(arc / length * whole(30), z / 60, seed + 1, whole(30)) * bed * 0.35
    edges = np.cumsum(random.uniform(0.45, 1.6, 400) * bed)
    level = np.searchsorted(edges, waved - z.min() + 4 * bed)
    out = random.uniform(-1, 1, 500)[level] * bed * 0.12
    storey = level // 3
    count = whole(column)
    joints = (np.arange(count) + random.uniform(-0.38, 0.38, (200, count))) * length / count
    for s in np.unique(storey):
        here = storey == s
        place = arc[here] + noise(waved[here] / 7, 0.0, seed + 2) * 0.5
        k = np.searchsorted(joints[s], place) % count
        out[here] += random.uniform(-1, 1, (200, count))[s, k] * column * 0.24
        gap = np.min(np.abs((place[:, None] - joints[s][None] + length / 2) % length - length / 2), 1)
        out[here] -= np.clip(1 - gap / 0.9, 0, 1) * column * 0.17
    for size, share in ((38, 2.6), (15, 1.3), (6, 0.55), (2.5, 0.25)):
        out += noise(arc / length * whole(size), z / size, seed + int(size) + 3, whole(size)) * share * column / 8
    return out


def paint(mesh: Mesh, vertices, faces, uv, arc, z, length: float, seed: int, ochre=0.0, green: float = 0.5, colours=ROCK, wall: float = 0.62, pairs: bool = False, **options) -> None:
    """Colours the faces of a rock: grey in bands and upright streaks, ochre where it broke off, plants on the ledges.

    arc and z belong to the vertices. pairs tells that the second half of the faces completes the squares of the first. ochre is a number or one value per vertex; green lies between 0 and 1.
    """
    v, f = np.asarray(vertices, float), np.asarray(faces)
    corner = v[f]
    normal = np.cross(corner[:, 1] - corner[:, 0], corner[:, 2] - corner[:, 0])
    # The two ends of the way round meet in one face, whose middle must not land on the far side.
    a = arc[f]
    a = np.where(a < a.max(1, keepdims=True) - length / 2, a + length, a).mean(1)
    h = z[f].mean(1)
    if pairs:  # both halves of a square look the same
        half = len(f) // 2
        a, h, normal = (np.concatenate([(q[:half] + q[half:]) / 2] * 2) for q in (a, h, normal))
    up = normal[:, 2] / np.maximum(np.linalg.norm(normal, axis=1), 1e-9)
    whole = lambda size: max(3, int(round(length / size)))
    streak = noise(a / length * whole(4), h / 30, seed + 71, whole(4))
    bands = noise(a / length * whole(45), h / 4, seed + 72, whole(45))
    patch = noise(a / length * whole(22), h / 16, seed + 73, whole(22))
    shade = np.clip(((streak * 0.8 + bands * 0.8 + patch * 0.5) * 0.5 + 0.5) * len(colours), 0, len(colours) - 1).astype(int)
    warm = np.broadcast_to(np.asarray(ochre, float), len(v))[f].mean(1)
    warm = np.concatenate([(warm[:half] + warm[half:]) / 2] * 2) if pairs else warm
    fine = noise(a / length * whole(3), h / 14, seed + 75, whole(3))
    warm = warm * 0.75 + patch * 0.35 + streak * 0.4 + fine * 0.35 > 0.72
    plants = (up > wall) & (noise(a / length * whole(7), h / 5, seed + 74, whole(7)) + (up - wall) * 1.2 > 1 - 2 * green)
    for k, colour in enumerate(colours):
        mesh.add(v, f[(shade == k) & ~warm & ~plants], "rock", colour, uv=uv, **options)
    for k, colour in enumerate(OCHRE):
        mesh.add(v, f[(shade % 2 == k) & warm & ~plants], "rock", colour, uv=uv, **options)
    mesh.add(v, f[plants], "grass", MOSS, uv=uv, **options)


def reach_of(ground, x: float, y: float, theta, levels, far: float) -> np.ndarray:
    """Distance from (x, y) at which the ground falls below each level for good, as (levels, directions).

    A rock mesh that stays outside of this hides the smooth slope that the height data has in its place.
    """
    r = np.arange(0.0, far, 1.0)
    h = np.asarray(ground(x + r[:, None] * np.sin(theta)[None], y + r[:, None] * np.cos(theta)[None]), float)
    # A dip narrower than 8 m does not count as the end of the slope.
    crest = np.stack([h[i:i + 8].max(0) for i in range(len(r))])
    out = np.empty((len(levels), len(theta)))
    for k, z in enumerate(levels):
        below = crest < z
        out[k] = np.where(below.any(0), r[np.argmax(below, 0)], far)
    return out


def tower(mesh: Mesh, x: float, y: float, theta, radius, height, seed: int, column: float = 8.0, bed: float = 9.0, strength: float = 1.0, least=None, ochre=0.0, **colouring) -> None:
    """A rock that rises from a closed foot. radius and height are (rows, directions) from the foot to the top; theta runs clockwise from north.

    least is the smallest radius that is allowed after the relief has been added. ochre is a number or a value for every point.
    """
    rows, n = radius.shape
    mean = radius[: max(2, rows // 2)].mean(0)
    p = np.c_[mean * np.sin(theta), mean * np.cos(theta)]
    step = np.hypot(*(np.roll(p, -1, 0) - p).T)
    arc = np.concatenate([[0], np.cumsum(step)])
    length = float(arc[-1])
    grid = np.broadcast_to(arc[:-1], radius.shape)
    fade = np.linspace(1.0, 0.45, rows)[:, None]
    r = radius + strength * fade * relief(grid, height, length, seed, column, bed)
    r = np.maximum(r, least if least is not None else 0.5)
    v = np.stack([x + r * np.sin(theta), y + r * np.cos(theta), height], 2)
    climb = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(v, axis=0), axis=2).mean(1))])
    # One more column with the same points closes the way round without a jump of the texture.
    v = np.concatenate([v, v[:, :1]], 1)
    around = np.broadcast_to(arc * (max(1, round(length / 6)) * 6 / length), (rows, n + 1))
    uv = np.stack([-around, np.broadcast_to(climb[:, None], (rows, n + 1))], 2)
    a, i = np.meshgrid(np.arange(rows - 1), np.arange(n), indexing="ij")
    k = (a * (n + 1) + i).ravel()
    w = n + 1
    # Directions run clockwise, so the outside is on the left of the way round.
    faces = np.concatenate([np.c_[k, k + w + 1, k + 1], np.c_[k, k + w, k + w + 1]])
    flat = v.reshape(-1, 3)
    warm = np.broadcast_to(np.asarray(ochre, float), radius.shape)
    warm = np.concatenate([warm, warm[:, :1]], 1).ravel()
    paint(mesh, flat, faces, uv.reshape(-1, 2), np.broadcast_to(arc, (rows, n + 1)).ravel(), flat[:, 2], length, seed, warm, pairs=True, **colouring)
    top = v[-1]
    centre = np.r_[top[:-1, :2].mean(0), top[:-1, 2].mean() + 0.02 * np.ptp(top[:, 0])]
    cap = np.concatenate([top, [centre]])
    j = np.arange(n)
    paint(mesh, cap, np.c_[j + 1, j, np.full(n, n + 1)], cap[:, :2], np.r_[arc, 0.0], cap[:, 2], length, seed, **colouring)


@lru_cache(1)
def _ball() -> tuple[np.ndarray, np.ndarray]:
    """A sphere of 80 triangles."""
    t = (1 + 5**0.5) / 2
    points = [np.array(p) / np.hypot(1, t) for p in ((-1, t, 0), (1, t, 0), (-1, -t, 0), (1, -t, 0), (0, -1, t), (0, 1, t), (0, -1, -t), (0, 1, -t), (t, 0, -1), (t, 0, 1), (-t, 0, -1), (-t, 0, 1))]
    faces = [(0, 11, 5), (0, 5, 1), (0, 1, 7), (0, 7, 10), (0, 10, 11), (1, 5, 9), (5, 11, 4), (11, 10, 2), (10, 7, 6), (7, 1, 8), (3, 9, 4), (3, 4, 2), (3, 2, 6), (3, 6, 8), (3, 8, 9), (4, 9, 5), (2, 4, 11), (6, 2, 10), (8, 6, 7), (9, 8, 1)]
    known = {}

    def middle(a: int, b: int) -> int:
        key = min(a, b), max(a, b)
        if key not in known:
            m = points[a] + points[b]
            known[key] = len(points)
            points.append(m / np.linalg.norm(m))
        return known[key]

    fine = []
    for a, b, c in faces:
        ab, bc, ca = middle(a, b), middle(b, c), middle(c, a)
        fine += [(a, ab, ca), (b, bc, ab), (c, ca, bc), (ab, bc, ca)]
    return np.array(points), np.array(fine)


def boulders(mesh: Mesh, ground, spots, sizes, seed: int, colours=ROCK) -> None:
    """Loose rocks that lie partly in the ground."""
    random = np.random.default_rng(seed)
    ball, faces = _ball()
    spots = np.asarray(spots, float).reshape(-1, 2)
    if not len(spots):
        return
    level = np.asarray(ground(spots[:, 0], spots[:, 1]), float)
    for (x, y), size, z in zip(spots, sizes, level):
        shape = ball * random.uniform(0.55, 1.0, 3) * (1 + random.uniform(-0.22, 0.22, (len(ball), 1)))
        turn = random.uniform(0, 2 * np.pi)
        c, s = np.cos(turn), np.sin(turn)
        shape = shape @ np.array([[c, s, 0], [-s, c, 0], [0, 0, 0.8]]) * size / 2
        mesh.add(shape + [x, y, z + size * 0.12], faces, "rock", colours[random.integers(len(colours))])


def stone(mesh: Mesh, centre, axes, turn: float = 0.0, seed: int = 1, colour=ROCK[0], tilt: float = 0.0, rough: float = 0.12, surface: str = "rock", detail: int = 20) -> None:
    """One large rounded rock, or a body carved from one. axes are its half lengths, turn and tilt degrees: around the upright, and the lift of its long end."""
    a, b = np.linspace(0, 2 * np.pi, detail + 1), np.linspace(-np.pi / 2, np.pi / 2, detail // 2 + 1)
    b, a = np.meshgrid(b, a, indexing="ij")
    p = np.stack([np.cos(b) * np.cos(a), np.cos(b) * np.sin(a), np.sin(b)], 2)
    wave = noise(a / (2 * np.pi) * 5, b * 1.6 + 9, seed, 5) + 0.5 * noise(a / (2 * np.pi) * 11, b * 3.2 + 20, seed + 1, 11)
    p = p * (1 + rough * wave * np.cos(b))[..., None] * np.asarray(axes, float)
    s, c = np.sin(np.radians(tilt)), np.cos(np.radians(tilt))
    p = p @ np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])
    s, c = np.sin(np.radians(turn)), np.cos(np.radians(turn))
    p = p @ np.array([[c, s, 0], [-s, c, 0], [0, 0, 1]]) + np.asarray(centre, float)
    uv = np.stack([a * max(axes[:2]), b * max(axes)], 2)
    w = detail + 1
    j, i = np.meshgrid(np.arange(detail // 2), np.arange(detail), indexing="ij")
    k = (j * w + i).ravel()
    mesh.add(p.reshape(-1, 3), np.concatenate([np.c_[k, k + 1, k + w + 1], np.c_[k, k + w + 1, k + w]]), surface, colour, uv=uv.reshape(-1, 2), smooth=True)


# --- giant trees -----------------------------------------------------------------------------------------------

def tube(mesh: Mesh, points, radii, surface: str, colour, sides: int = 8, tile: float = 1.5, **options) -> None:
    """A round body along a line in space whose thickness changes: a limb, a cable, a log."""
    p = np.asarray(points, float)
    radii = np.broadcast_to(np.asarray(radii, float), len(p))
    run = np.gradient(p, axis=0)
    run /= np.maximum(np.linalg.norm(run, axis=1, keepdims=True), 1e-9)
    # The frame is carried along the line, which keeps the bark from twisting.
    side = np.cross(run[0], (0.0, 0.0, 1.0) if abs(run[0][2]) < 0.9 else (1.0, 0.0, 0.0))
    rings, a = [], np.linspace(0, 2 * np.pi, sides + 1)
    for q, t, r in zip(p, run, radii):
        side = side - t * (side @ t)
        side /= max(np.linalg.norm(side), 1e-9)
        up = np.cross(side, t)
        rings.append(q + r * (np.cos(a)[:, None] * side + np.sin(a)[:, None] * up))
    v = np.array(rings)
    climb = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]
    around = a / (2 * np.pi) * max(1, round(2 * np.pi * radii.max() / tile)) * tile
    uv = np.stack([np.broadcast_to(around, v.shape[:2]), np.broadcast_to(climb[:, None], v.shape[:2])], 2)
    w = sides + 1
    j, i = np.meshgrid(np.arange(len(p) - 1), np.arange(sides), indexing="ij")
    k = (j * w + i).ravel()
    mesh.add(v.reshape(-1, 3), np.concatenate([np.c_[k, k + w + 1, k + 1], np.c_[k, k + w, k + w + 1]]), surface, colour, uv=uv.reshape(-1, 2), **{"smooth": True, **options})


def curve(points, count: int) -> np.ndarray:
    """count points on a smooth line through the given ones."""
    from scipy.interpolate import PchipInterpolator

    p = np.asarray(points, float)
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]
    return PchipInterpolator(s, p)(np.linspace(0, s[-1], count))


def foliage(mesh: Mesh, clumps, random, sprays: int) -> None:
    """Flat drooping sprays of scale leaves in cushions: rows of (x, y, z, radius).

    Every spray is drawn from one side only. Two in three show it downward, because people stand below.
    """
    c = np.asarray(clumps, float).reshape(-1, 4)
    if not len(c):
        return
    n = len(c) * sprays
    r = np.repeat(c[:, 3], sprays)
    d = random.normal(0, 1, (n, 3))
    d /= np.linalg.norm(d, axis=1, keepdims=True)
    d *= (random.uniform(0.1, 1, n) ** 0.5)[:, None] * r[:, None] * (1.0, 1.0, 0.5)
    centre = np.repeat(c[:, :3], sprays, 0) + d
    turn = np.arctan2(d[:, 1], d[:, 0]) + random.normal(0, 0.8, n)
    droop = random.normal(-0.45, 0.4, n)
    along = np.c_[np.cos(turn) * np.cos(droop), np.sin(turn) * np.cos(droop), np.sin(droop)]
    across = np.c_[-np.sin(turn), np.cos(turn), random.normal(0, 0.5, n)]
    long, wide = random.uniform(0.30, 0.62, n)[:, None], random.uniform(0.09, 0.19, n)[:, None]
    v = np.concatenate([centre - along * long, centre + across * wide - along * long * 0.2, centre + along * long, centre - across * wide - along * long * 0.2])
    i = np.arange(n)
    tone, below = random.integers(0, len(LEAF), n), random.random(n) < 0.67
    for k, colour in enumerate(LEAF):
        for down in (False, True):
            j = i[(tone == k) & (below == down)]
            faces = np.concatenate([np.c_[j + n, j, j + 3 * n], np.c_[j + n, j + 3 * n, j + 2 * n]])
            mesh.add(v, faces[:, ::-1] if down else faces, "grass", colour, solid=False)


def giant(mesh: Mesh, ground, x: float, y: float, girth: float, height: float, seed: int, limbs=None, crown: float = 0.45, lean=(0.0, 0.0), dead: float = 0.0, hollow=None, detail: float = 1.0) -> float:
    """An old cypress: a fluted trunk that widens towards its roots, limbs that turn upright like the arms of a candlestick.

    girth is measured 1.3 m above the ground, as for the published lists. limbs are (height, compass direction, length,
    thickness as a share of the trunk) and are drawn by lot when they are not known. dead is the share of the top
    without leaves, hollow an opening in the trunk as (compass direction, height, half width, half height), and detail
    below 1 makes a simple tree for the distance. Returns the height of the ground at the foot.
    """
    random = np.random.default_rng(seed)
    r = girth / (2 * np.pi)
    a = np.linspace(0, 2 * np.pi, 24, endpoint=False)
    z0 = float(ground(x, y))
    low = float(np.min(ground(x + 1.6 * r * np.cos(a), y + 1.6 * r * np.sin(a))))
    sides = int(np.clip(round(girth * 2.6), 20, 44) * (0.45 + 0.55 * detail))
    levels = np.r_[np.linspace(min(low - z0, -0.2) - 0.8, 0.0, 4)[:-1], np.linspace(0, 1, int(12 + 22 * detail)) ** 1.6 * height]
    share = np.clip(levels / height, 0, 1)
    stout = float(np.clip(r / height / 0.068, 0.5, 1.1))  # thick old trees lose their girth faster
    slim = 1 - (1 - np.array([1.0, 0.90, 0.60, 0.44, 0.38, 0.28])) * stout
    taper = np.interp(share, [0, 0.04, 0.1, 0.2, 0.3, 0.6, 0.85, 1], [*slim, slim[-1] * 0.6, 0.04])
    root = 0.55 * r + 0.35
    flare = 0.42 * np.exp(-np.maximum(levels, 0) / root) + 0.05 * np.clip(-levels, 0, 3)
    body = r * (taper + flare) / np.interp(1.3, levels, taper + flare)
    around = np.linspace(0, 1, sides + 1)
    ribs = max(5, int(girth * 0.9))
    twist = levels[:, None] / height * random.uniform(-0.12, 0.12)
    depth = (0.05 + 0.15 * np.exp(-np.maximum(levels, 0) / (1.6 * r)))[:, None]
    wave = noise((around[None] + twist) * ribs, levels[:, None] / 9, seed + 1, ribs) * depth + noise((around[None] + twist) * ribs * 3, levels[:, None] / 5, seed + 2, ribs * 3) * 0.045
    wave[:, -1] = wave[:, 0]
    radius = body[:, None] * (1 + wave)
    if hollow:
        bearing, middle, wide, tall = hollow
        off = (np.degrees(np.pi / 2 - around * 2 * np.pi) - bearing + 180) % 360 - 180
        radius *= 1 - 0.62 * np.clip(1.5 * (1 - np.hypot(np.radians(off)[None] * body[:, None] / wide, (levels[:, None] - middle) / tall)), 0, 1)
    sway = np.c_[noise(levels / (0.45 * height), 0.3, seed + 3), noise(levels / (0.45 * height), 0.7, seed + 4)] * r * 0.5 * np.clip(share * 4, 0, 1)[:, None] + np.outer(np.maximum(levels, 0), lean)
    axis = np.c_[x + sway[:, 0], y + sway[:, 1], z0 + levels]
    angle = around * 2 * np.pi
    v = np.stack([axis[:, None, 0] + radius * np.cos(angle), axis[:, None, 1] + radius * np.sin(angle), np.broadcast_to(axis[:, None, 2], radius.shape)], 2)
    uv = np.stack([np.broadcast_to(around * max(1, round(girth / 1.5)) * 1.5, radius.shape), np.broadcast_to(levels[:, None], radius.shape)], 2)
    w = sides + 1
    j, i = np.meshgrid(np.arange(len(levels) - 1), np.arange(sides), indexing="ij")
    k = (j * w + i).ravel()
    faces = np.concatenate([np.c_[k, k + 1, k + w + 1], np.c_[k, k + w + 1, k + w]])
    mossy = np.tile(v[:, :, 2].reshape(-1)[k] - z0 < 1.0 + 2.2 * noise(i.ravel() / sides * 7, seed % 7, seed + 5, 7), 2)
    mesh.add(v.reshape(-1, 3), faces[~mossy], "bark", BARK[seed % 2], uv=uv.reshape(-1, 2), smooth=True)
    mesh.add(v.reshape(-1, 3), faces[mossy], "bark", H.tone("#7b7a4c"), uv=uv.reshape(-1, 2), smooth=True)

    at = lambda z: np.array([np.interp(z, levels, axis[:, n]) for n in range(3)])
    thick = lambda z: float(np.interp(z, levels, body))
    if limbs is None:
        count = int(random.integers(3, 6))
        limbs = [(height * h, random.uniform(0, 360), random.uniform(1.6, 3.2) * r + 1.2, random.uniform(0.28, 0.5)) for h in np.sort(random.uniform(0.24, 0.6, count))]
    clumps = []
    for z, bearing, length, stout in limbs:
        d = np.array([np.sin(np.radians(bearing)), np.cos(np.radians(bearing)), 0.0])
        q, rl = at(z), thick(z) * stout
        rise = min(height * random.uniform(0.78, 0.97), z + height * 0.5) - z
        # Out from the trunk, a round bend, then upright and a little wavering to the crown
        n, reach = 25, thick(z) + length
        t = np.linspace(0, 1, n)
        out = reach * (1 - (1 - np.clip(t / 0.42, 0, 1)) ** 2.2) + 0.12 * length * t
        up = rise * np.clip((t - 0.12) / 0.88, 0, 1) ** 1.55 + 0.10 * length * np.clip(t / 0.3, 0, 1)
        waver = np.c_[noise(t * 4, 0.5, seed + int(z * 10)), noise(t * 4, 9.5, seed + int(z * 10))] * 0.13 * length * np.clip(t * 3, 0, 1)[:, None]
        line = q + d * out[:, None] + np.c_[waver, up]
        tube(mesh, line, rl * np.interp(t, [0, 0.10, 0.3, 0.6, 1], [1.5, 1.05, 0.9, 0.6, 0.10]), "bark", BARK[(seed + 1) % 2], 9)
        for t in np.linspace(0.5, 1.0, 6):
            p = line[int(round(t * (n - 1)))]
            clumps.append((*(p + random.normal(0, 0.6, 3) + [0, 0, 0.4]), random.uniform(1.5, 2.6)))
            if random.random() < 0.7:  # short side branches carry the outer cushions
                e = p + np.r_[random.normal(0, 1.9, 2), random.uniform(0.2, 1.2)]
                tube(mesh, [p, (p + e) / 2 + [0, 0, 0.15], e], [0.09, 0.06, 0.03], "bark", BARK[0], 5, solid=False)
                clumps.append((*e, random.uniform(1.3, 2.2)))
    for z in np.arange(height * (1 - crown), height * (1 - dead), max(1.1, height * 0.035)):
        spread = np.interp(z / height, [1 - crown, 1 - crown * 0.55, 1], [2.2, 3.4, 0.9]) * (0.7 + 0.1 * r + height / 90)
        for bearing in random.uniform(0, 2 * np.pi, 2):
            e = at(z) + np.r_[np.array([np.cos(bearing), np.sin(bearing)]) * (thick(z) + spread * random.uniform(0.5, 1.1)), random.uniform(-0.3, 0.8)]
            tube(mesh, [at(z), (at(z) + e) / 2 + [0, 0, 0.25], e], [0.05 + 0.12 * thick(z), 0.07, 0.03], "bark", BARK[0], 5, solid=False)
            clumps.append((*e, random.uniform(1.2, 2.1)))
    foliage(mesh, clumps, random, max(6, int(80 * detail)))
    return z0


def pickets(mesh: Mesh, ground, path, height: float = 0.75, gap: float = 0.2, colour=PLANK) -> None:
    """A low fence of split wood that follows the ground."""
    line = LineString(np.asarray(path, float)[:, :2])
    n = max(2, int(line.length / gap))
    p = np.array([line.interpolate(d).coords[0] for d in np.linspace(0, line.length, n + 1)])
    z = np.asarray(ground(p[:, 0], p[:, 1]), float)
    for k, (q, h) in enumerate(zip(p, z)):
        post = k % 9 == 0
        w = 0.05 if post else 0.035
        mesh.box((q[0], q[1], h - 0.25), (2 * w, 2 * w if post else 0.03, height * (1.2 if post else 0.95 + 0.05 * (k % 3)) + 0.25), "wood", colour, solid=False)
    for a, b in zip(range(0, n, 3), range(3, n + 1, 3)):
        for h in (0.25, 0.6):
            mesh.beam((*p[a], z[a] + height * h), (*p[b], z[b] + height * h), 0.03, 0.06, "wood", colour, solid=False)


def spot(frame, features, name: str, lat: float, lon: float, reach: float = 60.0) -> np.ndarray:
    """Where the map has a named point. Without the map, the position noted here."""
    at = np.asarray(frame.to_local(lat, lon), float)
    found = [np.asarray(f["points"][0], float)[:2] for f in features if f["shape"] == "point" and f["tags"].get("name") == name]
    found = [p for p in found if np.hypot(*(p - at)) < reach]
    return min(found, key=lambda p: np.hypot(*(p - at))) if found else at


def trails(features, centre, reach: float):
    """All mapped ways near a point as one shape, or None."""
    lines = [LineString(np.asarray(f["points"], float)[:, :2]) for f in features if f["kind"] == "highway" and f["shape"] == "line" and len(f["points"]) > 1]
    near = [line for line in lines if line.distance(Point(centre)) < reach]
    return unary_union(near) if near else None


def quiet(features, names, height: dict | None = None) -> None:
    """For amend(): the game plants an ordinary tree at every mapped tree. The giants modelled here only leave a mark."""
    for f in features:
        if f["kind"] == "natural" and f["type"] == "tree" and f["tags"].get("name") in names and (height is None or f["tags"].get("height") in (None, str(height[f["tags"]["name"]]))):
            f["type"] = "tree_stump"


def glade(features: list, key: str, trees) -> None:
    """For amend(): keeps the ordinary woods away from the named giants of a grove(), the further the thicker they are, so that people see them from the trail."""
    names = {name: 5.0 + girth / 2 for name, _, _, girth, *_ in trees}
    a = np.linspace(0, 2 * np.pi, 13)
    known = {f["tags"].get("landmark") for f in features}
    for f in [f for f in features if f["kind"] == "natural" and f["shape"] == "point" and f["tags"].get("name") in names]:
        mark = f"{key} {f['tags']['name']}"
        if mark not in known:
            known.add(mark)
            (x, y), radius = f["points"][0][:2], names[f["tags"]["name"]]
            features.append({"kind": "landuse", "type": "quarry", "shape": "area", "tags": {"landuse": "quarry", "landmark": mark}, "points": np.c_[x + radius * np.cos(a), y + radius * np.sin(a)].round(2).tolist()})


def grove(mesh: Mesh, frame, ground, features, trees, seed: int, fence: bool = True, reach: float = 40.0, detail: float = 1.0) -> None:
    """Giant trees with a low fence and a name board towards the trail. trees are (name, latitude, longitude, girth, height, options for giant, and label for the board)."""
    for k, (name, lat, lon, girth, height, options) in enumerate(trees):
        p = spot(frame, features, name, lat, lon)
        ways = trails(features, p, reach)
        toward = np.array([0.0, -1.0])
        if ways is not None:
            near = np.array(nearest_points(ways, Point(p))[0].coords[0])
            if np.hypot(*(near - p)) > 0.5:
                toward = (near - p) / np.hypot(*(near - p))
        facing = float(np.degrees(np.arctan2(toward[0], toward[1])))
        options = dict(options)
        label = options.pop("label", [name])
        if "hollow" in options:
            options["hollow"] = (facing + options["hollow"][0], *options["hollow"][1:])
        if "limbs" in options:  # known limbs are given as seen from the trail
            options["limbs"] = [(z, facing + turn, length, thick) for z, turn, length, thick in options["limbs"]]
        giant(mesh, ground, p[0], p[1], girth, height, seed + k, detail=detail, **options)
        if not fence:
            continue
        r = girth / (2 * np.pi)
        ring = np.array([p + (1.5 * r + 1.3) * np.array([np.sin(a), np.cos(a)]) for a in np.radians(facing + np.linspace(-80, 80, 13))])
        free = LineString(ring) if ways is None else LineString(ring).difference(ways.buffer(1.0))
        for part in getattr(free, "geoms", [free]):
            if part.length > 1.5:
                pickets(mesh, ground, part.coords)
        sign = p + toward * (1.5 * r + 1.7)
        if ways is None or ways.distance(Point(sign)) > 0.9:
            board(mesh, ground, sign[0], sign[1], facing, label)


def board(mesh: Mesh, ground, x: float, y: float, heading: float, lines, width: float = 0.9, height: float = 0.42, foot: float = 0.55, size: float = 0.15, colour=PLANK, ink=H.tone("#efe9d8")) -> None:
    """A wooden notice on two posts that faces the compass direction heading."""
    at = H.Placed(mesh, x, y, float(ground(x, y)), heading)
    for s in (-1, 1):
        H.block(at, s * width / 2 - 0.05, s * width / 2 + 0.05, 0.0, 0.1, -0.4, foot + height + 0.08, "wood", BEAM)
    H.block(at, -width / 2, width / 2, -0.03, 0.02, foot, foot + height, "wood", colour, bottom=True)
    step = height / (len(lines) + 0.4)
    for i, text in enumerate(lines):
        H.sign(at, text, 0.0, -0.03, foot + height - (i + 1) * step - 0.02 * size / 0.15, min(size, step * 0.75, 0.9 * width / max(len(text), 1)), ink, "hei", depth=0.012)


# --- houses ----------------------------------------------------------------------------------------------------

RED, BRIGHT_RED, SLATE, BROWN_ROOF, PALE_ROOF, GREEN_ROOF = H.tone("#98423e", 0.42), H.tone("#ad3a2a", 0.42), H.tone("#5c5b5d"), H.tone("#5d4c49"), H.tone("#b9b5ac"), H.tone("#4f7a68")
LOG, OCHRE_PLANK, WHITE = H.tone("#6e5140", 0.55), H.tone("#8c6649", 0.6), H.tone("#e4e1d8")
STONE = H.tone("#8d877c")


def pitched(m: Mesh, x0: float, x1: float, y0: float, y1: float, z: float, slope: float, along: str = "x", surface: str = "roof_metal", colour=RED, thick: float = 0.14, under=PLANK) -> float:
    """A gable roof as two boards with an open underside. The ridge runs along x or y. Returns its height."""
    half = ((y1 - y0) if along == "x" else (x1 - x0)) / 2
    top = z + slope * half
    middle = ((y0 + y1) if along == "x" else (x0 + x1)) / 2
    length = np.hypot(half, slope * half)
    a, b = (x0, x1) if along == "x" else (y0, y1)
    place = (lambda s, t, h: (s, t, h)) if along == "x" else (lambda s, t, h: (t, s, h))
    for sign in (-1, 1):
        e = middle + sign * half
        flip = (sign > 0) != (along == "y")
        ring = [place(a, e, z), place(b, e, z), place(b, middle, top), place(a, middle, top)]
        low = [(p[0], p[1], p[2] - thick) for p in ring]
        order = np.array([[0, 1, 2], [0, 2, 3]])
        m.add(ring, order[:, ::-1] if flip else order, surface, colour, uv=[[0, 0], [b - a, 0], [b - a, length], [0, length]])
        m.add(low, order if flip else order[:, ::-1], "wood", under)
        for i, j in ((0, 1), (1, 2), (3, 0)):  # the edges
            quad = [low[i], low[j], ring[j], ring[i]]
            m.add(quad, order[:, ::-1] if flip else order, "wood", under)
    return top


def openings(width: float, floor: float, eaves: float, door: float | None, storey: float = 2.9, size=(1.3, 1.25), gap: float = 1.5) -> tuple[list, list]:
    """Doors and windows of a wall from -width/2 to width/2, one row for every storey."""
    levels = max(1, int(round((eaves - floor) / storey)))
    count = max(1, int((width - 0.8) // (size[0] + gap)))
    middles = (np.arange(count) - (count - 1) / 2) * (width - 0.4) / count
    doors = [H.opening(door, floor, 1.7, 2.15)] if door is not None else []
    windows = []
    for k in range(levels):
        for x in middles:
            if k == 0 and door is not None and abs(x - door) < 1.0 + size[0] / 2:
                continue
            if floor + k * storey + 0.95 + size[1] < eaves - 0.1:
                windows.append(H.opening(x, floor + k * storey + 0.95, *size))
    return doors, windows


def outline(x: float, y: float, facing: float, width: float, depth: float, grow: float = 0.0) -> Polygon:
    """Plan of a house around its middle."""
    w, d = width / 2 + grow, depth / 2 + grow
    return Polygon(H.Placed(Mesh(), x, y, 0.0, facing).world([(-w, -d, 0), (w, -d, 0), (w, d, 0), (-w, d, 0)])[:, :2])


def lodge(mesh: Mesh, ground, x: float, y: float, facing: float, width: float, depth: float, eaves: float = 3.2, slope: float = 0.45, roof: str = "gable", tiles=("roof_metal", RED), wall=("wood", LOG), trim=BEAM, overhang: float = 0.8, porch: float = 0.0, door: float | None = 0.0, frame=PLANK, base=("stone_blocks", STONE), sunk: float = 1.2, panes=(1.3, 1.25)) -> H.Placed:
    """A house of planks or logs on a stone foot. (x, y) is the middle of its plan, eaves the height of the walls above the floor.

    porch is the depth of an open veranda in front of the door. Returns the axes of the house, whose z is the floor.
    """
    d = np.array([np.sin(np.radians(facing)), np.cos(np.radians(facing))])
    front = np.array([x, y]) + d * depth / 2
    probe = H.Placed(Mesh(), front[0], front[1], 0.0, facing)
    line = lambda yy: probe.world([(s, yy, 0) for s in np.linspace(-width / 2, width / 2, 7)])
    h = lambda p: np.asarray(ground(p[:, 0], p[:, 1]), float)
    ahead, behind = h(line(-porch - 0.4)), h(line(depth + 0.4))
    lowest = min(ahead.min(), behind.min(), h(probe.world([(s * (width / 2 + 0.4), t, 0) for s in (-1, 1) for t in np.linspace(0, depth, 5)])).min())
    floor = max(float(np.median(ahead)), float(np.median(behind)) - sunk) + 0.15
    m = H.Placed(mesh, front[0], front[1], floor, facing)
    w = width / 2
    foot = lowest - floor - 0.6
    H.block(m, -w - 0.08, w + 0.08, -0.08, depth + 0.08, foot, 0.0, *base)
    ridge_x = width >= depth
    for k, (axes, length, gable) in enumerate(((m, width, not ridge_x), (m.side(w, 0, -90.0), depth, ridge_x), (m.side(w, depth, 180.0), width, not ridge_x), (m.side(-w, depth, 90.0), depth, ridge_x))):
        at = H.Placed(axes, length / 2 if k else 0.0, 0.0, 0.0, 180.0)
        doors, windows = openings(length, 0.0, eaves, door if k == 0 else None, size=panes)
        outline = [(-length / 2, 0.0), (length / 2, 0.0), (length / 2, eaves)] + ([(0.0, eaves + slope * length / 2)] if gable and roof == "gable" else []) + [(-length / 2, eaves)]
        H.wall(at, Polygon(outline), windows, *wall, reveal=0.12, bars=(2, 2), frame=frame, filled=True)
        for hole in doors:
            H.panel(at, hole.buffer(0.09, join_style="mitre").difference(hole), -0.04, "wood", trim, depth=0.05, solid=False)
            H.panel(at, hole, -0.03, "wood", tuple(0.75 * c for c in frame), depth=0.02)
            x0, z0, x1, z1 = hole.bounds
            H.panel(at, H.opening((x0 + x1) / 2 - 0.4, z0 + 1.0, 0.5, 0.95).union(H.opening((x0 + x1) / 2 + 0.4, z0 + 1.0, 0.5, 0.95)), -0.036, "glass", H.PANE, solid=False)
        for s in (-1, 1):  # corner posts and the beam under the eaves
            H.block(at, s * (length / 2) - 0.1, s * (length / 2) + 0.1, -0.05, 0.08, 0.0, eaves, "wood", trim)
        for z in [eaves - 0.12] + [2.9 * n - 0.1 for n in range(1, int(round(eaves / 2.9)))]:
            H.block(at, -length / 2, length / 2, -0.04, 0.05, z, z + 0.16, "wood", trim, bottom=True)
    o = overhang
    if roof == "gable":
        pitched(m, -w - o, w + o, -o, depth + o, eaves - slope * o + 0.1, slope, "x" if ridge_x else "y", *tiles, under=trim)
    else:
        rise = slope * (min(width, depth) / 2 + o)
        H.plain_roof(m, -w - o, w + o, -o, depth + o, eaves - slope * o + 0.16, rise, surface=tiles[0], colour=tiles[1], edge=trim, soffit=("wood", frame))
    if porch:
        H.block(m, -w, w, -porch, 0.0, foot, 0.0, *base)
        n = max(2, round(width / 3.2) + 1)
        for s in np.linspace(-w + 0.15, w - 0.15, n):
            m.lathe((s, -porch + 0.18, 0.0), [(0.13, 0), (0.11, 1.2), (0.12, 2.35)], "wood", trim, segments=7)
        z = min(2.75, eaves - 0.1)
        m.quad((-w - 0.3, -porch - 0.35, 2.35), (w + 0.3, -porch - 0.35, 2.35), (w + 0.3, 0.0, z), (-w - 0.3, 0.0, z), *tiles, uv=[[0, 0], [width, 0], [width, porch], [0, porch]])
        m.quad((-w - 0.3, 0.0, z - 0.08), (w + 0.3, 0.0, z - 0.08), (w + 0.3, -porch - 0.35, 2.27), (-w - 0.3, -porch - 0.35, 2.27), "wood", trim)
        H.block(m, -w - 0.3, w + 0.3, -porch - 0.36, -porch - 0.24, 2.2, 2.36, "wood", trim, bottom=True)
    if door is not None:
        p = m.world([(door, -porch - 0.9, 0)])[0]
        if float(ground(p[0], p[1])) - floor < -0.2:
            steps(m, ground, door, -porch, base)
    return m


def steps(m: H.Placed, ground, x: float, y: float, base, half: float = 0.9, rise: float = 0.165, run: float = 0.3) -> int:
    """Steps from the height 0 of a house down to wherever the slope in front of it meets them. Returns their number."""
    for n in range(1, 60):
        p = m.world([(x, y - n * run, 0)])[0]
        if float(ground(p[0], p[1])) - m.origin[2] >= -(n + 1) * rise:
            break
    H.blocks(m, [(x - half, x + half, y - (k + 1) * run, y - k * run, -(k + 1) * rise - 1.2, -(k + 1) * rise) for k in range(n)], *base)
    return n


def boardwalk(mesh: Mesh, ground, points, half: float = 0.8, lift: float = 0.35, colour=PLANK, rail=None) -> None:
    """A path of planks on posts that follows a line over uneven ground. rail is the colour of a timber rail on both sides."""
    line = LineString(np.asarray(points, float)[:, :2])
    n = max(2, int(round(line.length / 0.9)))
    p = np.array([line.interpolate(d).coords[0] for d in np.linspace(0, line.length, n + 1)])
    run = np.gradient(p, axis=0)
    run /= np.maximum(np.hypot(*run.T), 1e-9)[:, None]
    side = np.c_[-run[:, 1], run[:, 0]] * half
    z = np.max([ground(*(p + side * s).T) for s in (-1, 0, 1)], 0)
    smooth = np.array([z[max(0, i - 2):i + 3].max() for i in range(n + 1)])
    ease = np.clip(np.minimum(np.arange(n + 1), np.arange(n + 1)[::-1]) / 2, 0, 1)  # level with the path at both ends
    top = z + 0.06 + (np.mean([smooth[np.clip(np.arange(n + 1) + k, 0, n)] for k in range(-2, 3)], 0) - z + lift - 0.06) * ease
    H.lane(mesh, p + side, p - side, top - 0.07, top, "wood", colour)
    for s in (-1, 1):
        H.lane(mesh, p + side * s + side / half * 0.05, p + side * s - side / half * 0.05, top - 0.2, top + 0.09, "wood", BEAM)
    for i in range(0, n + 1, 2):
        for s in (-0.85, 0.85):
            q = p[i] + side[i] * s
            foot = float(ground(*q)) - 0.4
            if top[i] - 0.1 > foot:
                mesh.box((*q, foot), (0.12, 0.12, top[i] - 0.1 - foot), "wood", BEAM, solid=False)
    if rail:
        for s in (-1, 1):
            edge = np.c_[p + side * s, top]
            for h in (0.15, 1.0):
                H.lane(mesh, edge[:, :2] + side / half * 0.045, edge[:, :2] - side / half * 0.045, top + h, top + h + 0.09, "wood", rail)
            for i in range(n + 1):
                mesh.box((*edge[i, :2], top[i]), (0.12, 0.12, 1.2) if i % 2 == 0 else (0.05, 0.05, 1.0), "wood", rail, solid=False)


def crossed_rail(m: Mesh, path, height: float = 1.05, colour=PLANK, bay: float = 1.5) -> None:
    """A timber rail with crossed bars between its posts, along points of a terrace."""
    for a, b in zip(path, path[1:]):
        a, b = np.asarray(a, float), np.asarray(b, float)
        n = max(1, round(float(np.linalg.norm(b - a)) / bay))
        for k in range(n + 1):
            p, q = a + (b - a) * k / n, a + (b - a) * min(k + 1, n) / n
            m.beam(p, p + [0, 0, height], 0.1, 0.1, "wood", colour)
            if k < n:
                for low, high in ((0.1, 0.9), (0.9, 0.1)):
                    m.beam(p + [0, 0, low * height], q + [0, 0, high * height], 0.05, 0.05, "wood", colour, solid=False)
        for h in (0.1, 0.95):
            m.beam(a + [0, 0, h * height], b + [0, 0, h * height], 0.08, 0.08, "wood", colour)


def cross(m: Mesh, x: float, y: float, z: float, height: float, arm: float, colour, thick: float = 0.12, surface: str = "painted_metal") -> None:
    """A Latin cross that stands at z and looks to the front."""
    H.block(m, x - thick / 2, x + thick / 2, y - thick / 2, y + thick / 2, z, z + height, surface, colour)
    H.block(m, x - arm / 2, x + arm / 2, y - thick / 2, y + thick / 2, z + height * 0.68, z + height * 0.68 + thick, surface, colour, bottom=True)


def diamonds(m: Mesh, x0: float, x1: float, y: float, z: float, size: float, colour, surface: str = "painted_metal") -> None:
    """A row of rhombs, the eyes of the ancestors in Atayal weaving."""
    n = max(1, int((x1 - x0) / size))
    for k in range(n):
        c = x0 + (k + 0.5) * (x1 - x0) / n
        a, b = 0.46 * (x1 - x0) / n, size * 0.6
        ring = lambda s: Polygon([(c - a * s, z), (c, z - b * s), (c + a * s, z), (c, z + b * s)])
        H.panel(m, ring(1.0).difference(ring(0.62)).union(ring(0.3)), y, surface, colour, solid=False)


def person(mesh: Mesh, x: float, y: float, z: float, heading: float, height: float, colour, skirt: bool = False, seated: bool = False, surface: str = "painted_metal") -> None:
    """A simple statue of a man or a woman."""
    m = H.Placed(mesh, x, y, z, heading)
    h = height / 1.75
    low = 0.0
    if seated:
        H.block(m, -0.2 * h, 0.2 * h, -0.42 * h, 0.12 * h, 0.36 * h, 0.56 * h, surface, colour, bottom=True)
        H.blocks(m, [(s * 0.12 * h - 0.07 * h, s * 0.12 * h + 0.07 * h, -0.46 * h, -0.32 * h, 0.0, 0.5 * h) for s in (-1, 1)], surface, colour)
        low = -0.42 * h
    elif skirt:
        m.lathe((0, 0, 0), [(0.24 * h, 0.12 * h), (0.2 * h, 0.5 * h), (0.15 * h, 0.95 * h)], surface, colour, segments=10)
        H.blocks(m, [(s * 0.08 * h - 0.05 * h, s * 0.08 * h + 0.05 * h, -0.1 * h, 0.08 * h, 0.0, 0.2 * h) for s in (-1, 1)], surface, colour)
    else:
        H.blocks(m, [(s * 0.1 * h - 0.075 * h, s * 0.1 * h + 0.075 * h, -0.08 * h, 0.08 * h, 0.0, 0.92 * h) for s in (-1, 1)], surface, colour)
    m.lathe((0, 0, low), [(0.15 * h, 0.9 * h), (0.19 * h, 1.1 * h), (0.2 * h, 1.36 * h), (0.07 * h, 1.46 * h), (0.065 * h, 1.52 * h)], surface, colour, segments=10)
    m.lathe((0, 0, low), [(0.05 * h, 1.5 * h), (0.1 * h, 1.57 * h), (0.105 * h, 1.66 * h), (0.02 * h, 1.76 * h)], surface, colour, segments=10)
    for s in (-1, 1):
        m.beam((s * 0.22 * h, 0, low + 1.36 * h), (s * 0.25 * h, -0.05 * h, low + 0.86 * h), 0.09 * h, 0.09 * h, surface, colour)


def palisade(mesh: Mesh, path, colour, height: float = 1.1, bay: float = 1.9, gap: float = 0.2, cap=None) -> None:
    """A timber rail along points in space: square posts with a cap, two rails and upright bars between them."""
    for a, b in zip(path, path[1:]):
        a, b = np.asarray(a, float), np.asarray(b, float)
        length = float(np.linalg.norm(b - a))
        if length < 0.2:
            continue
        turn = -float(np.degrees(np.arctan2(b[1] - a[1], b[0] - a[0])))
        n = max(1, round(length / bay))
        for k in range(n + 1):
            p = a + (b - a) * k / n
            mesh.box((p[0], p[1], p[2] - 0.15), (0.17, 0.17, height + 0.27), "wood", colour, heading=turn)
            mesh.box((p[0], p[1], p[2] + height + 0.12), (0.21, 0.21, 0.05), "wood", cap or colour, heading=turn)
        for h, thick in ((0.12, 0.06), (height - 0.08, 0.12)):
            mesh.beam(a + [0, 0, h], b + [0, 0, h], thick, 0.09, "wood", colour)
        for s in np.arange(gap, length - gap / 2, gap):
            p = a + (b - a) * s / length
            mesh.box((p[0], p[1], p[2] + 0.12), (0.045, 0.045, height - 0.2), "wood", colour, heading=turn, solid=False)


def gangway(mesh: Mesh, ground, points, z, half: float, surface: str, colour, beam, posts: float = 4.0, thick: float = 0.08) -> tuple[np.ndarray, np.ndarray]:
    """A level walkway high above uneven ground: deck, two girders, posts down to the ground. z is one height or one for every point. Returns its two edges as points in space."""
    p = np.asarray(points, float)
    z = np.broadcast_to(np.asarray(z, float), len(p))
    run = np.gradient(p, axis=0)
    run /= np.maximum(np.hypot(*run.T), 1e-9)[:, None]
    side = np.c_[-run[:, 1], run[:, 0]] * half
    H.lane(mesh, p + side, p - side, z - thick, z, surface, colour)
    for s in (-0.8, 0.8):
        H.lane(mesh, p + side * (s + 0.06 / half), p + side * (s - 0.06 / half), z - thick - 0.28, z - thick, *beam)
    along = np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))]
    for d in np.arange(posts / 2, along[-1], posts) if posts else ():
        k = int(np.searchsorted(along, d))
        for s in (-0.8, 0.8):
            q = p[k] + side[k] * s
            foot = float(ground(*q)) - 0.8
            if z[k] - thick - 0.2 > foot + 0.8:
                mesh.box((*q, foot), (0.2, 0.2, z[k] - thick - 0.2 - foot), *beam)
    return np.c_[p + side, z], np.c_[p - side, z]


# --- hanging bridges -------------------------------------------------------------------------------------------

def crossing(frame, features, name: str, start, end) -> tuple[np.ndarray, np.ndarray]:
    """Both ends of a mapped foot bridge. Without the map, the positions noted here as (latitude, longitude)."""
    a, b = (np.asarray(frame.to_local(*p), float) for p in (start, end))
    for f in features:
        if f["kind"] == "highway" and f["shape"] == "line" and f["tags"].get("name") == name and f["tags"].get("bridge"):
            p = np.asarray(f["points"], float)[:, :2]
            for q in (p, p[::-1]):
                if np.hypot(*(q[0] - a)) < 60 and np.hypot(*(q[-1] - b)) < 60:
                    return q[0], q[-1]
    return a, b


def hanging_bridge(mesh: Mesh, ground, start, end, width: float = 1.6, sag: float = 0.015, tower: float = 6.0, style: str = "steel", post=H.tone("#9c3a2e"), title: str = "", cable=ROPE, metal=H.tone("#5c6a73"), deck=PLANK, rail=H.tone("#5c6a73"), hand=PLANK, spread: float = 0.28, wind: float = 0.0) -> None:
    """A suspension bridge for walkers: plank deck, cables over two towers, hangers, a rail on each side and anchor blocks.

    sag is how deep the deck hangs in the middle as a share of its length, tower the height above the deck. style is
    "steel" for slender frames or "concrete" for portals with crossed panels. rail is the colour of its posts, None
    leaves only ropes. The main cables hang spread metres outside of the deck; wind bows a second pair out below it.
    """
    a, b = np.asarray(start, float), np.asarray(end, float)
    length = float(np.hypot(*(b - a)))
    u, side = (b - a) / length, np.array([-(b - a)[1], (b - a)[0]]) / length
    n = max(8, int(round(length / 2.0)))
    t = np.linspace(0, 1, n + 1)
    line = a + np.outer(t, b - a)
    land = np.max([ground(*(line + side * s * width / 2).T) for s in (-1, 0, 1)], 0)
    level = (land[0] + (land[-1] - land[0]) * t) + 0.08 - 4 * sag * length * t * (1 - t)
    # Where the bank rises above the straight line, the deck stays over it and eases back.
    lift = np.maximum(land + 0.08 - level, 0)
    z = level + np.array([np.max(lift * np.clip(1.6 - np.abs(np.arange(n + 1) - k) * 0.12, 0, 1)) if 0 < k < n else 0.0 for k in range(n + 1)])
    half = width / 2
    at = lambda s, h: np.c_[line + side * s, z + h]
    H.lane(mesh, line + side * half, line - side * half, z - 0.07, z, "wood", deck)
    for s in (-half + 0.12, half - 0.12):
        H.lane(mesh, line + side * (s + 0.06), line + side * (s - 0.06), z - 0.24, z - 0.07, "painted_metal", rail or metal)
    for s in (-1, 1):
        edge = s * (half + 0.05)
        if rail:
            H.lane(mesh, line + side * (edge + 0.05), line + side * (edge - 0.05), z + 1.05, z + 1.13, "wood", hand)  # solid: nobody falls off
            for k in range(n + 1):
                mesh.beam((*(line[k] + side * edge), z[k] - 0.1), (*(line[k] + side * edge), z[k] + 1.05), 0.05, 0.05, "painted_metal", rail, solid=False)
        else:
            tube(mesh, at(edge, 1.0), 0.02, "painted_metal", cable, 4)
        for h in (0.3, 0.55, 0.8):
            tube(mesh, at(edge, h), 0.012, "painted_metal", cable, 3, solid=False)
        # Main cable: a parabola between the tower heads that nearly touches the rail in the middle
        out = s * (half + spread)
        head = z[0] + tower + (z[-1] - z[0]) * t
        main = head - (head - z - 1.5) * 4 * t * (1 - t)
        tube(mesh, np.c_[line + side * out, main], 0.045, "painted_metal", cable, 6, solid=False)
        for k in range(1, n):
            mesh.beam((*(line[k] + side * edge), z[k] - 0.1), (*(line[k] + side * out), main[k]), 0.022, 0.022, "painted_metal", cable, solid=False)
        if wind:
            bow = half + 0.5 + wind * (2 * t - 1) ** 2
            low = z - 1.0 - 0.6 * wind * (2 * t - 1) ** 2
            tube(mesh, np.c_[line + side * (s * bow)[:, None], low], 0.03, "painted_metal", cable, 5, solid=False)
            for k in range(1, n):
                mesh.beam((*(line[k] + side * edge), z[k] - 0.1), (*(line[k] + side * s * bow[k]), low[k]), 0.018, 0.018, "painted_metal", cable, solid=False)
        for end_, way, foot in ((0, -1, a), (-1, 1, b)):
            back = foot + u * way * tower * 1.5 + side * out * 1.3
            ground_z = float(ground(*back))
            tube(mesh, [(*(foot + side * out), z[end_] + tower), (*back, max(ground_z + 0.3, z[end_] - 3))], 0.045, "painted_metal", cable, 6, solid=False)
            mesh.box((*back, ground_z - 0.8), (1.1, 1.3, 1.5), "concrete", STONE, heading=-float(np.degrees(np.arctan2(u[1], u[0]))))
    for foot, height, facing in ((a, z[0], -u), (b, z[-1], u)):
        heading = float(np.degrees(np.arctan2(facing[0], facing[1])))
        m = H.Placed(mesh, foot[0], foot[1], height, heading)
        base = min(float(ground(*m.world([(x, y, 0)])[0][:2])) for x in (-half - 1, half + 1) for y in (-1, 1)) - height - 1.0
        x = half + spread + 0.07
        if style == "concrete":
            for s in (-1, 1):
                H.block(m, *sorted((s * x, s * (x + 0.7))), -0.35, 0.35, base, tower, "concrete", metal)
            H.block(m, -x - 0.7, x + 0.7, -0.3, 0.3, tower - 0.7, tower + 0.05, "concrete", metal, bottom=True)
            H.block(m, -x - 0.1, x + 0.1, -0.2, 0.2, 2.7, 3.1, "concrete", metal, bottom=True)
            for p, q in (((-x, 0, 3.1), (x, 0, tower - 0.7)), ((x, 0, 3.1), (-x, 0, tower - 0.7))):
                m.beam(p, q, 0.22, 0.22, "concrete", metal)
        else:
            for s in (-1, 1):
                for y in (-0.35, 0.35):
                    m.beam((s * (x + 0.25), y * 2.2, base), (s * (x + 0.02), y * 0.6, tower), 0.16, 0.16, "painted_metal", metal)
                for h in np.arange(1.0, tower - 0.4, 1.3):
                    m.beam((s * (x + 0.2), -0.55, h), (s * (x + 0.2), 0.55, h + 0.65), 0.07, 0.07, "painted_metal", metal, solid=False)
                H.block(m, *sorted((s * x - s * 0.1, s * (x + 0.65))), -1.0, 1.0, base, 0.15, "concrete", STONE)
            for h in (2.75, tower - 0.15):
                H.block(m, -x - 0.05, x + 0.05, -0.1, 0.1, h, h + 0.2, "painted_metal", metal, bottom=True)
        H.block(m, -half, half, -1.6, 0.05, base, 0.0, "concrete", STONE)  # landing
        if post is not None:  # painted posts of the entrance with the eyes of the ancestors
            for s in (-1, 1):
                H.block(m, *sorted((s * (half + 0.02), s * (half + 0.34))), -1.75, -1.43, base, 1.75, "concrete", post)
                H.block(m, *sorted((s * (half - 0.02), s * (half + 0.38))), -1.79, -1.39, 1.75, 1.85, "concrete", STONE, bottom=True)
                for q in (0.55, 0.95, 1.35):
                    diamonds(m, *sorted((s * (half + 0.05), s * (half + 0.31))), -1.76, q, 0.3, WHITE)
        if title:
            w = max(1.2, 0.34 * len(title) + 0.3)
            H.block(m, -w / 2, w / 2, -0.16, -0.1, 2.98, 3.48, "wood", BEAM, bottom=True, solid=False)
            H.sign(m, title, 0.0, -0.16, 3.1, 0.28, H.tone("#efe9d8"), "kai", depth=0.02)
