"""The bronze Maitreya on the lake of Emei, 72 m high with its base, and the temple 天恩彌勒佛院 around it.

The map gives the outlines of the base, of the halls, of the round hall and of the gate. The figure was modelled
after front and air photos, with 56.7 m of bronze over a base of 15.3 m. Heights of the halls are estimates from photos.
"""

from __future__ import annotations

from functools import lru_cache

import numpy as np
from shapely.geometry import Polygon, box

from ..mesh import Mesh
from . import _county_mountains as M
from . import _county_south as S
from . import _hsinchu_parts as H
from ._hsinchu_parts import tone

NAME = "峨眉湖彌勒大佛"
POSITION = (24.68104, 120.98589)
REACH = 330.0
VIEW = ((24.68110, 120.98490), (24.68104, 120.98589))
FLOODLIGHT = 0.6
SOURCES = [
    H.OSM,
    {"source": "彌勒大佛：銅像 56.7 公尺、基座 15.3 公尺、總高 72 公尺", "license": "facts only", "credit": "vocus.cc、yam 旅遊", "url": "https://travel.yam.com/article/131209"},
    {"source": "彌勒殿的高度（三維建物模型 32.5 公尺）", "license": "free public web service", "credit": "內政部國土測繪中心", "url": "https://3dmaps.nlsc.gov.tw/"},
    {"source": "滿分的旅遊札記、Betty's Jump Diary 的照片（姿勢、比例與顏色，只供觀看）", "license": "facts only", "credit": "fullfenblog.tw、Betty's Jump Diary", "url": "https://fullfenblog.tw/"},
]
BASE = 15.3
FACING = 249.0  # figure, halls and gate all look the same way
STATUE = ("彌勒大佛", [(24.681020, 120.985690), (24.681090, 120.985760), (24.681150, 120.985900), (24.681100, 120.986030), (24.681000, 120.986060), (24.680920, 120.986000), (24.680880, 120.985850), (24.680930, 120.985720)])
HALL = ("彌勒大道總會", (24.68221, 120.98583))
ROUND = ("彌勒殿", (24.68140, 120.98829), 24.8)
GATE = ("世界一家山門", (24.68119, 120.98318), 249.6, 37.2, 12.9)
SKIN, ROBE = tone("#b08a5c"), tone("#6b5a4c")
GOLD_BEAD, GOLD = tone("#b98f55"), tone("#d0a94a")
BEIGE, BEIGE_LIGHT, GREY_TILE, RAKE, BROWN = tone("#d6c3aa"), tone("#e2d5c2"), tone("#7f8a8a"), tone("#cfc9ba"), tone("#6d4f3c")
PINK, DARK_RING, GLASS = tone("#c9a897"), tone("#5d4c42"), (0.05, 0.085, 0.12)
# Lawn and paving between the gate and the figure, in metres (east, north) from the middle of the base
LAWN = [(-205, -26), (-158, -35), (-111, -46), (-68, -54), (-22, -42), (32, -14), (34, 32), (16, 36), (-7, 34), (-34, 26), (-58, 24), (-83, 26), (-106, 38), (-132, 46), (-180, 40), (-210, 10)]
claim = H.Claim()


# --- the figure -------------------------------------------------------------------------------------------------
# Metres above the foot of the bronze; x to the right as the visitor sees it, y away from him.

def _join(p, parts, soft: float):
    d = parts[0](p)
    for part in parts[1:]:
        d = S.blend(d, part(p), soft)
    return d


_HEAD = [S.ellipsoid((0.1, -1.2, 50.4), (4.9, 5.3, 6.3)), S.ellipsoid((0.1, -2.0, 47.1), (5.2, 4.9, 3.6)), S.ellipsoid((0.0, -2.4, 45.0), (4.4, 4.3, 1.7))]
_FACE = [part for s in (-1, 1) for part in (S.ellipsoid((s * 2.8, -5.2, 48.8), (1.9, 1.35, 1.6)), S.ellipsoid((s * 2.1, -5.3, 52.0), (1.8, 0.8, 0.6)), S.ellipsoid((s * 0.85, -6.5, 49.25), (0.6, 0.6, 0.5)),
                                             S.ellipsoid((s * 5.2, -0.6, 50.9), (0.75, 1.7, 2.5)), S.limb((s * 5.6, -1.2, 48.9), (s * 6.0, -2.3, 46.3), 0.8, 1.45))] + [S.ellipsoid((0.0, -6.8, 49.6), (0.85, 0.95, 0.95))]
_BODY = [S.limb((0, 0.2, 46), (0, 0.6, 42), 4.0, 5.4), S.ellipsoid((0.0, 0.4, 39.5), (9.6, 6.2, 5.4)), S.ellipsoid((-4.2, -4.0, 39.6), (4.0, 2.7, 2.9)), S.ellipsoid((4.2, -4.0, 39.6), (4.0, 2.7, 2.9)),
         S.ellipsoid((0.3, -2.9, 32.6), (8.3, 7.7, 7.2)), S.limb((-8.8, 0.2, 41.2), (-11.3, -0.8, 36.5), 3.0, 2.6), S.limb((-11.6, -1.5, 33.0), (-11.4, -6.0, 29.6), 1.9, 1.35), S.limb((10.8, -5.6, 29.2), (8.4, -8.4, 27.7), 1.8, 1.5)]
_HANDS = [S.ellipsoid((-11.2, -7.4, 29.2), (2.4, 2.5, 0.75)), *[S.limb((-12.7 + 1.1 * i, -9.0, 29.1), (-12.8 + 1.15 * i, -11.2, 31.0), 0.55, 0.42) for i in range(4)], S.limb((-13.2, -7.4, 29.3), (-15.3, -7.8, 31.6), 0.6, 0.45),
          S.ellipsoid((7.4, -9.3, 26.8), (2.3, 1.5, 2.1)), *[S.limb((6.0 + 0.95 * i, -10.5, 26.2), (5.0 + 1.0 * i, -11.0, 24.3), 0.58, 0.46) for i in range(4)]]
_FEET = [part for s in (-1, 1) for part in (S.ellipsoid((s * 7.7, -8.4, 6.5), (2.6, 4.0, 1.5)), *[S.ellipsoid((s * 7.7 + 0.95 * i, -12.1 + 0.13 * i * i, 6.05), (0.55, 0.85, 0.6)) for i in range(-2, 3)])]
GLOBE = (-11.1, -7.4, 34.1), 4.3


def _skin(p):
    d = S.blend(_join(p, _HEAD, 1.3), _join(p, _FACE, 0.3), 0.45)
    d = S.blend(d, _join(p, _BODY, 1.0), 0.8)
    return np.minimum(S.blend(d, _join(p, _HANDS, 0.25), 0.3), _join(p, _FEET, 0.2))


def _robe(p):
    x, y, z = p[..., 0], p[..., 1], p[..., 2]
    # Cloak: over the left shoulder, slipped down to the elbow on the right, open in front
    cloak = _join(p, [S.ellipsoid((0, 2.0, 38.0), (11.5, 7.0, 8.6)), S.limb((8.6, 0.4, 41.2), (12.0, 0.0, 34.0), 3.6, 3.5)], 1.6)
    left, right = np.interp(z, [26, 30, 36, 37, 45], [-9.5, -9.2, -9.0, -30.0, -30.0]), np.interp(z, [26, 30, 36, 40, 45], [8.6, 8.6, 7.2, 6.2, 5.6])
    cloak = np.maximum(cloak, np.minimum(np.minimum(x - left, right - x), 1.5 - y))
    cloak = np.maximum(cloak, np.where(x < 0, z - 38.5 - 0.25 * (y - 2) - 0.5 * np.clip(x + 9, 0, 9), -9.0))
    sleeves = _join(p, [S.limb((12.0, 0.0, 34.0), (10.6, -4.8, 30.0), 3.4, 2.9), S.ellipsoid((11.5, -1.6, 21.8), (3.0, 5.2, 11.4)), S.ellipsoid((9.8, -7.0, 24.5), (1.6, 1.8, 4.6))], 1.4)
    other = _join(p, [S.limb((-11.6, 0.2, 36.0), (-11.6, -2.4, 32.4), 2.9, 2.9), S.ellipsoid((-11.6, -1.2, 21.6), (2.5, 4.9, 10.6))], 1.4)
    ripple = 0.30 * np.sin(1.5 * y + 0.12 * z) * np.clip((33 - z) / 8, 0, 1)
    sleeves, other = np.minimum(sleeves, other) + ripple, 0
    # Skirt with hanging folds, an apron above it with a waving hem
    a = np.arctan2(x, -y)
    rx, ry = np.interp(z, [5, 12, 20, 28], [12.8, 11.4, 10.4, 8.4]), np.interp(z, [5, 12, 20, 28], [9.4, 8.9, 8.6, 7.7])
    q = np.sqrt((x / rx) ** 2 + (y / ry) ** 2)
    folds = np.clip((26 - z) / 10, 0, 1)
    under = (q - 1) * ry + 0.34 * folds * np.sin(17 * a + 0.10 * z + 1.2 * np.sin(3 * a))
    under = np.maximum(under, np.maximum(z - 27.6, 5.2 + 0.5 * np.sin(7 * a) - z))
    hem = 10.4 + 1.3 * np.cos(0.62 * x) + 0.02 * x * x
    front = (q - 1) * ry - 0.75 + 0.36 * folds * np.sin(13 * a + 0.09 * z) + 0.22 * np.sin(1.0 * (z + 0.055 * x * x)) * folds * np.exp(-((x / 6) ** 2))
    front = np.maximum(front, np.maximum(z - 26.6 - 0.5 * np.cos(0.9 * x), hem - z))
    sash = _join(p, [S.limb((-1.6, -9.0, 24.8), (-5.2, -10.3, 13.0), 0.45, 0.65), S.limb((-1.2, -9.0, 24.8), (3.6, -10.6, 11.8), 0.45, 0.75), S.ellipsoid((-3.1, -9.0, 24.5), (1.6, 0.7, 0.75)), S.ellipsoid((0.2, -9.2, 24.4), (1.6, 0.7, 0.75))], 0.3)
    return np.minimum(np.minimum(S.blend(cloak, sleeves, 0.9), np.minimum(under, front)), sash)


def _sack(p):
    """The bag of cloth that he stands on, tied up in a knot."""
    x, y, z = p[..., 0], p[..., 1], p[..., 2]
    a = np.arctan2(x, -y)
    d = S.ellipsoid((0, 0.3, 1.6), (15.0, 11.4, 4.6))(p) + 0.28 * np.sin(9 * a + 1.1 * z) * np.clip((4.5 - z) / 3, 0, 1)
    knot = _join(p, [S.ellipsoid((10.2, -9.6, 3.0), (1.1, 1.0, 1.1)), S.ellipsoid((12.4, -8.6, 2.2), (2.3, 1.1, 1.7)), S.ellipsoid((8.4, -10.6, 1.6), (2.0, 1.0, 1.5))], 0.4)
    return np.maximum(S.blend(d, knot, 0.5), -z)


@lru_cache(4)
def _figure(step: float) -> list[tuple]:
    return [(*S.skin(field, low, high, step), colour) for field, low, high, colour in ((_skin, (-17, -14.5, 3.5), (13.5, 8.5, 57.6), SKIN), (_robe, (-16, -13, 4.0), (16.5, 10.5, 46.5), ROBE), (_sack, (-16.5, -13, -0.6), (16.5, 13, 7.0), ROBE))]


def _face_of(field, x, z) -> np.ndarray:
    """Where a line of sight from the front first meets the figure."""
    x, z = np.atleast_1d(np.asarray(x, float)), np.atleast_1d(np.asarray(z, float))
    y = np.arange(-15.0, 3.0, 0.06)
    inside = field(np.stack([np.repeat(x[:, None], len(y), 1), np.repeat(y[None], len(x), 0), np.repeat(z[:, None], len(y), 1)], -1)) < 0
    return np.where(inside.any(1), y[inside.argmax(1)], -6.0)


def _beads(m, path, radius: float, gap: float, field, sides: int = 8) -> None:
    line = np.asarray(path, float)
    length = np.hypot(*np.diff(line, axis=0).T).sum()
    spots = H.stations(line, max(3, round(length / gap) + 1))
    depth = _face_of(field, spots[:, 0], spots[:, 1])
    t = np.linspace(-np.pi / 2, np.pi / 2, 5)
    for (x, z), y in zip(spots, depth):
        m.lathe((x, y - radius * 0.45, z), np.c_[radius * np.cos(t), radius * np.sin(t)], "painted_metal", GOLD_BEAD, segments=sides, solid=False)


_LAND = [[(60, 70), (100, 77), (140, 73), (180, 68), (160, 60), (142, 54), (135, 44), (122, 39), (122, 30), (110, 20), (106, 10), (100, 14), (95, 17), (80, 8), (72, 20), (60, 25), (45, 12), (35, 30), (28, 40), (50, 45), (60, 55)],
         [(-10, 37), (0, 50), (5, 60), (25, 71), (60, 70), (60, 55), (50, 45), (28, 40), (15, 38)], [(-17, 15), (-6, 35), (10, 37), (32, 31), (51, 12), (40, -5), (35, -25), (20, -35), (12, -18), (9, 4), (-8, 5)],
         [(114, -22), (130, -12), (142, -11), (153, -27), (147, -38), (132, -32), (116, -34)], [(-165, 65), (-130, 70), (-95, 72), (-60, 55), (-75, 40), (-81, 27), (-97, 25), (-97, 17), (-83, 9), (-105, 20), (-122, 37), (-130, 52)],
         [(-78, 8), (-50, 0), (-35, -7), (-48, -27), (-68, -52), (-74, -45), (-70, -18), (-81, -5)], [(97, 5), (120, 5), (140, -3), (150, -10), (115, -9), (103, -5)]]


def _globe(m, centre, radius: float, sea, land, lines, middle: float = 125.0, segments: int = 28) -> None:
    """A globe with a net of meridians and roughly drawn continents. middle is the meridian that looks to the front."""
    t = np.linspace(-np.pi / 2, np.pi / 2, segments // 2 + 1)
    m.lathe(centre, np.c_[radius * np.cos(t), radius * np.sin(t)], "painted_metal", sea, segments=segments)

    def on(lon, lat, r):
        a, b = np.radians(np.asarray(lon) - middle), np.radians(lat)
        return np.asarray(centre) + r * np.stack(np.broadcast_arrays(np.cos(b) * np.sin(a), -np.cos(b) * np.cos(a), np.sin(b)), -1)

    for outline in _LAND:
        shape = Polygon(outline).buffer(0)
        for lon in range(-180, 180, 20):
            for lat in range(-60, 90, 20):
                for part in H.parts(shape.intersection(box(lon, lat, lon + 20, lat + 20))):
                    flat, _ = H._cut(part.wkb)
                    m.add(on(flat[:, 0], flat[:, 1], radius * 1.012), np.arange(len(flat)).reshape(-1, 3), "painted_metal", land, solid=False)
    if lines:
        for lon in range(0, 180, 30):
            a = np.linspace(0, 360, 25)
            S.rail(m, on(np.where((a > 90) & (a < 270), lon + 180, lon), np.where(a > 270, a - 360, np.where(a > 90, 180 - a, a)), radius * 1.01), radius * 0.011, lines, 3)
        for lat in (-45, -22, 0, 22, 45):
            S.rail(m, on(np.linspace(0, 360, 25), lat, radius * 1.01), radius * 0.011, lines, 3)


def _maitreya(m, step: float = 0.55, scale: float = 1.0, details: bool = True) -> None:
    """The laughing figure, standing on z = 0."""
    for points, faces, colour in _figure(step):
        m.add(points * scale, faces, "painted_metal", colour, smooth=True)
    if not details:
        return
    dark = (0.035, 0.026, 0.02)
    head = lambda p: _skin(p)
    for s in (-1, 1):  # eyes narrow with laughter, brows
        t = np.linspace(0, 1, 9)
        for x, z, r, shade in ((s * (0.9 + 2.5 * t), 50.75 + 0.55 * np.sin(np.pi * t), 0.15, dark), (s * (0.8 + 3.3 * t), 52.0 + 0.85 * np.sin(np.pi * (0.15 + 0.75 * t)), 0.16, tone("#7d5f3e"))):
            S.rail(m, np.c_[x, _face_of(head, x, z) - 0.02, z], r, shade, 5)
    u, v = np.meshgrid(np.linspace(-1, 1, 13), np.linspace(0, 1, 5))  # the open mouth with its row of teeth
    x = 2.05 * u
    upper, lower = 47.75 - 0.30 * (1 - u**2), 47.75 - 1.95 * (1 - u**2) ** 0.8
    for (a, b, lift, shade) in ((0.0, 1.0, 0.10, dark), (0.05, 0.36, 0.16, tone("#cdb48a"))):
        w = a + (b - a) * v
        z = upper + (lower - upper) * w
        y = _face_of(head, x.ravel(), z.ravel()).reshape(x.shape) - lift
        n = x.shape[1]
        j, i = np.meshgrid(np.arange(4), np.arange(n - 1), indexing="ij")
        k = (j * n + i).ravel()
        m.add(np.stack([x, y, z], -1).reshape(-1, 3), np.concatenate([np.c_[k, k + n, k + n + 1], np.c_[k, k + n + 1, k + 1]]), "painted_metal", shade, solid=False)
    lip = np.concatenate([np.c_[x[0], upper[0]], np.c_[x[0], lower[0]][::-1][1:]])
    S.rail(m, np.c_[lip[:, 0], _face_of(head, lip[:, 0], lip[:, 1]) - 0.08, lip[:, 1]], 0.17, tone("#8a6440"), 5)
    # Two strands of beads round the neck, a plate with pendants, a third string in the left hand
    _beads(m, [(-4.7, 44.6), (-4.4, 41.6), (-3.4, 38.8), (-1.6, 37.0), (0.3, 37.7), (2.3, 39.8), (4.0, 42.6), (4.8, 44.8)], 0.52, 1.02, _skin)
    _beads(m, [(-5.4, 44.4), (-5.2, 41.0), (-4.2, 37.6), (-1.8, 35.5), (0.9, 36.6), (3.2, 39.2), (4.9, 42.4), (5.6, 44.6)], 0.52, 1.02, _skin)
    y = float(_face_of(_skin, -1.7, 33.6)[0])
    plate = Polygon([(-4.2, 34.6), (-3.0, 35.6), (-1.7, 35.2), (-0.4, 35.6), (0.8, 34.6), (0.4, 33.0), (-0.7, 32.2), (-1.7, 31.9), (-2.7, 32.2), (-3.8, 33.0)])
    H.panel(m, plate, y - 0.75, "painted_metal", tone("#4f4238"), depth=0.7, back=True, solid=False)
    H.panel(m, H.disc(-1.7, 33.8, 1.15, 14), y - 0.95, "painted_metal", GOLD_BEAD, depth=0.3, solid=False)
    H.panel(m, plate.difference(plate.buffer(-0.28)), y - 0.88, "painted_metal", GOLD_BEAD, depth=0.2, solid=False)
    for x, z0, z1 in ((-4.0, 33.0, 30.9), (-1.7, 32.0, 29.0), (0.6, 33.0, 30.9)):
        at = float(_face_of(_skin, x, (z0 + z1) / 2)[0]) - 0.35
        m.lathe((x, at, z1), [(0.0, 0.0), (0.2, 0.1), (0.2, (z0 - z1) * 0.55), (0.42, (z0 - z1) * 0.65), (0.3, (z0 - z1) * 0.85), (0.1, z0 - z1)], "painted_metal", GOLD_BEAD, segments=8, solid=False)
    both = lambda p: np.minimum(_robe(p), _skin(p))
    t = np.linspace(0.62 * np.pi, 2.52 * np.pi, 27)
    _beads(m, np.c_[6.2 + 3.4 * np.cos(t), 21.4 + 4.4 * np.sin(t)], 0.54, 1.05, both)
    _beads(m, [(5.4, 16.0), (5.2, 14.9), (5.1, 13.8)], 0.6, 1.1, both)
    # The names on the sack read from right to left, round its front
    for letter, a in zip("彌勒佛", (6.0, -15.0, -38.0)):
        c = np.radians(a)
        x, y = 15.3 * np.sin(c), 0.3 - 11.7 * np.cos(c)
        turn = float(np.degrees(np.arctan2(x / 15.0**2, -(y - 0.3) / 11.4**2)))
        S.letters(H.Placed(m, x, y - 0.35, 0.0, 180.0 - turn), letter, 0.0, 0.0, 0.7, 3.5, GOLD, "kai")
    _globe(m, GLOBE[0], GLOBE[1], tone("#5a4a3e"), tone("#a97f48"), tone("#9a7a4c"))


def _plinth(mesh: Mesh, ring: np.ndarray, low: float, top: float, m) -> None:
    """The base of eight sides: walls that lean inward, tall slits, a heavy rim, white paving around it."""
    shape = Polygon(ring).convex_hull.simplify(1.0)
    c = np.array(shape.centroid.coords[0])
    edge = np.asarray(H.orient(shape).exterior.coords)[:-1, :2]
    n = len(edge)
    foot, neck = c + (edge - c) * 0.97, c + (edge - c) * 0.90
    i = np.arange(n)
    j = (i + 1) % n
    mesh.add(np.concatenate([np.c_[foot, np.full(n, low - 2.5)], np.c_[neck, np.full(n, top - 2.2)]]), np.concatenate([np.c_[i, j, j + n], np.c_[i, j + n, i + n]]), "stone_blocks", BEIGE)
    H.slab(mesh, shape, top - 2.2, top, "stone", BEIGE_LIGHT, bottom=True, top="stone", top_colour=tone("#a7ab9f"))
    H.slab(mesh, shape.difference(shape.buffer(-1.2, join_style="mitre")), top, top + 0.55, "stone", BEIGE_LIGHT)
    H.slab(mesh, shape.buffer(6.5, join_style="mitre"), low - 1.2, low + 0.06, "stone", tone("#dcd9d0"))
    for a, b in zip(foot, foot[j]):
        length = float(np.hypot(*(b - a)))
        if length < 9:
            continue
        out = np.array([b[1] - a[1], a[0] - b[0]]) / length
        at = H.Placed(mesh, *((a + b) / 2), low, float(np.degrees(np.arctan2(*out))))
        lean = 0.07 * float(np.hypot(*((a + b) / 2 - c))) / (top - 2.2 - low + 2.5)
        for x in (-length * 0.16, length * 0.16):
            v = [(x - 0.7, lean * 3.8 - 0.05, 1.3), (x + 0.7, lean * 3.8 - 0.05, 1.3), (x + 0.7, lean * 12.6 - 0.05, 10.1), (x - 0.7, lean * 12.6 - 0.05, 10.1)]
            at.add(v, [[0, 1, 2], [0, 2, 3]], "glass", (0.02, 0.025, 0.03), solid=False)


# --- the halls --------------------------------------------------------------------------------------------------

def _curve(half: float, foot: float, apex: float, power: float = 1.55, count: int = 41) -> np.ndarray:
    """The line of a swept gable: steep under its top, nearly level at its ends, which turn up a little."""
    t = np.linspace(-1, 1, count)
    return np.c_[t * half, foot + (apex - foot) * (1 - np.abs(t)) ** power + 0.05 * (apex - foot) * np.abs(t) ** 8]


def _sweep(m, middle: float, half: float, foot: float, apex: float, y0: float, y1: float, band: float, glass_low: float, inset: float = 2.4) -> None:
    """A gable that rises over an entrance with its roof running back to the main ridge, glass below the rake."""
    line = _curve(half, foot, apex) + (middle, 0)
    n = len(line)
    v = np.concatenate([np.c_[line[:, 0], np.full(n, y0), line[:, 1]], np.c_[line[:, 0], np.full(n, y1), line[:, 1]]])
    i = np.arange(n - 1)
    m.add(v, np.concatenate([np.c_[i, i + 1, i + n + 1], np.c_[i, i + n + 1, i + n]]), "roof_tiles", GREY_TILE)
    m.add(v - (0, 0, 0.35), np.concatenate([np.c_[i, i + n + 1, i + 1], np.c_[i, i + n, i + n + 1]]), "plaster", RAKE)
    below = line - np.c_[np.zeros(n), band * (0.75 + 0.5 * (1 - np.abs(np.linspace(-1, 1, n))))]
    H.panel(m, Polygon(np.concatenate([line + (0, 0.45), below[::-1]])).buffer(0), y0 - 0.2, "plaster", RAKE, depth=1.5, back=True)
    under = Polygon(np.concatenate([below, [(middle + half, glass_low), (middle - half, glass_low)]])).buffer(0).intersection(box(middle - half * 0.80, glass_low, middle + half * 0.80, apex))
    H.panel(m, under, y0 + inset, "glass", GLASS)
    for x in np.arange(middle - half * 0.8, middle + half * 0.8 + 0.1, half * 0.1):
        top = float(np.interp(x, below[:, 0], below[:, 1]))
        if top > glass_low + 0.5:
            H.block(m, x - 0.16, x + 0.16, y0 + inset - 0.3, y0 + inset, glass_low, top + 0.4, "painted_metal", RAKE)
    for z in np.arange(glass_low + 2.2, apex - band * 1.6, 2.2):
        inside = below[below[:, 1] > z]
        if len(inside) > 1:
            H.block(m, max(inside[0, 0], middle - half * 0.8), min(inside[-1, 0], middle + half * 0.8), y0 + inset - 0.2, y0 + inset, z - 0.1, z + 0.1, "painted_metal", RAKE, bottom=True, solid=False)
    H.blocks(m, [(middle - 1.0, middle + 1.0, y0 - 0.3, y0 + 1.6, apex - 0.3, apex + 1.3), (middle - 1.5, middle + 1.5, y0 - 0.45, y0 + 1.7, apex + 1.3, apex + 1.9)], "plaster", RAKE, bottom=True)


def _slits(at, x0: float, x1: float, z0: float, z1: float, group: float = 6.4, wide: float = 0.62) -> None:
    """Tall narrow windows in groups of three, a small square one above each."""
    n = max(1, round((x1 - x0) / group))
    rows, squares = [], []
    for k in range(n):
        c = x0 + (x1 - x0) * (k + 0.5) / n
        for d in (-1.35, 0.0, 1.35):
            rows += [(c + d - wide / 2, c + d + wide / 2, -0.03, 0.02, z0, z0 + (z1 - z0) * 0.72)]
            squares += [(c + d - wide / 2, c + d + wide / 2, -0.03, 0.02, z0 + (z1 - z0) * 0.80, z0 + (z1 - z0) * 0.88)]
    H.blocks(at, rows + squares, "glass", (0.03, 0.04, 0.05), bottom=True, solid=False)
    H.blocks(at, [(x0 + (x1 - x0) * k / n - 0.35, x0 + (x1 - x0) * k / n + 0.35, -0.28, 0.0, z0 - 1.5, z1 + 0.6) for k in range(n + 1)], "stone", BEIGE_LIGHT)


def _roof(m, x0, x1, y0, y1, z, rise, side, glass=None) -> None:
    """A grey roof with upturned corners; glass = (x0, x1) puts a band of skylights on its front and rear slopes."""
    run, stop, look = (y1 - y0) / 2, side / ((y1 - y0) / 2), {"sag": 0.11, "lift": 2.2, "reach": 11.0}
    corner = [np.array(c, float) for c in ((x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z))]
    slopes = [H.Slope(corner[i], corner[(i + 1) % 4], np.array(way, float), run, rise, (side, side), crown=1.6 if i % 2 == 0 else 0.0, stop=1.0 if i % 2 == 0 else stop, **look) for i, way in enumerate(((0, 1), (-1, 0), (0, -1), (1, 0)))]
    for s in slopes:
        H.tiles(m, s, GREY_TILE, 1.5, soffit=tone("#b3aa98"))
    for s in slopes[::2]:
        for x, edge in ((0.0, 0), (s.length, 1)):  # hips, then the rakes of the gables
            t = np.linspace(0.0, stop, 9)
            H.ribbon(m, s.at(np.abs(x - t * run), t), -0.3, 0.75, 0.45, "plaster", RAKE)
            H.ribbon(m, s.at(np.full(9, abs(x - side)), np.linspace(1.0, stop, 9)), -0.9, 0.7, 0.5, "plaster", RAKE)
    t = np.linspace(stop, 1, 8)
    for x, flip in ((side, True), (slopes[0].length - side, False)):
        line = np.concatenate([slopes[0].at(np.full(8, x), t), slopes[2].at(np.full(8, slopes[2].length - x), t[::-1])[1:]]) - (0, 0, 0.05)
        faces = np.array([[0, i, i + 1] for i in range(1, len(line) - 1)])
        m.add(line, faces[:, ::-1] if flip else faces, "plaster", tone("#c6baa4"))
    middle = (y0 + y1) / 2
    H.ridge(m, (x0 + side, middle, z + rise), (x1 - side, middle, z + rise), 1.5, 0.9, rise=1.6, tail=1.6, colours=(RAKE, RAKE, RAKE), decorated=False)
    for s, way in ((slopes[0], 1.0), (slopes[2], -1.0)):
        for a, b in glass or ():
            a, b = (a - x0, b - x0) if way > 0 else (x1 - b, x1 - a)
            t = np.linspace(0.36, 0.92, 9)
            for p, q in zip(t, t[1:]):
                v = np.concatenate([s.at(np.array([a, b]), np.array([p, p])), s.at(np.array([b, a]), np.array([q, q]))]) + (0, 0, 0.26)
                m.add(v, [[0, 1, 2], [0, 2, 3]], "glass", GLASS, solid=False)
                m.beam(v[0] + (0, 0, 0.05), v[1] + (0, 0, 0.05), 0.22, 0.12, "painted_metal", RAKE, solid=False)
    middle = (y0 + y1) / 2
    for x, turn, foot in ((x0 + side, 90.0, middle), (x1 - side, 270.0, middle)):  # round ornament on the gable
        at = m.side(x, foot, turn)
        c = z + rise * 0.60
        for r, w in ((rise * 0.16, 0.22), (rise * 0.09, 0.2)):
            H.panel(at, H.disc(0, c, r + w, 20).difference(H.disc(0, c, r, 20)), -0.12, "plaster", tone("#8d8674"), depth=0.12, solid=False)
        for k in range(8):
            a = k * np.pi / 4
            at.beam((rise * 0.09 * np.cos(a), -0.06, c + rise * 0.09 * np.sin(a)), (rise * 0.17 * np.cos(a), -0.06, c + rise * 0.17 * np.sin(a)), 0.2, 0.12, "plaster", tone("#8d8674"), solid=False)


def _halls(m) -> None:
    """Front hall, two wings, rear hall towards the lake, and the round hall under a cone of glass between them."""
    wall = ("stone_blocks", BEIGE)
    eave, wing = 20.5, 17.0
    H.block(m, -64.5, 64.5, 2.5, 61.0, -5.0, 1.0, "stone", BEIGE_LIGHT)
    H.block(m, -25.0, 25.0, -9.0, 2.5, -5.0, 1.0, "stone", tone("#b98f78"))
    H.stairs(m, -25.0, 25.0, -9.0, 0.0, 1.0, "stone", BEIGE_LIGHT, run=0.4)
    H.block(m, -62.5, 62.5, 15.0, 58.0, 1.0, eave, *wall)
    for s in (-1, 1):  # corner pavilions with flat brown roofs
        a, b = sorted((s * 38.0, s * 62.5))
        H.block(m, a, b, 5.0, 15.0, 1.0, 17.5, *wall)
        H.block(m, a - 1.0, b + 1.0, 4.0, 15.0, 17.5, 18.9, "roof_metal", BROWN, bottom=True)
        H.block(m, a - 0.4, b + 0.4, 4.6, 15.0, 18.9, 19.5, "plaster", RAKE)
        _slits(H.Placed(m, (a + b) / 2, 5.0, 0, 180.0), -11.0, 11.0, 3.2, 16.0)
    for x, turn, y in ((-62.5, 90.0, 58.0), (62.5, 270.0, 15.0)):
        at = m.side(x, y, turn)
        _slits(at, 2.0, 41.0, 3.2, 17.0)
        H.block(at, 0, 43.0, -0.6, 0.0, eave - 1.8, eave - 0.4, "roof_metal", BROWN, bottom=True)
    _slits(m.side(62.5, 58.0, 180.0), 2.0, 42.0, 3.2, 17.0)
    _slits(m.side(-19.5, 58.0, 180.0), 2.0, 42.0, 3.2, 17.0)
    _roof(m, -66.5, 66.5, 11.0, 61.5, eave, 17.5, 11.0, [(-52.0, -26.0), (26.0, 52.0)])
    _sweep(m, 0.0, 27.0, eave + 0.5, 40.5, 6.0, 36.0, 1.7, eave - 1.0)
    _sweep(m, 0.0, 21.0, 13.2, 23.5, -1.5, 16.0, 1.3, 12.6, 2.0)
    H.block(m, -20.0, 20.0, 1.0, 15.0, 12.4, 13.2, "plaster", BEIGE_LIGHT, bottom=True)
    for x in (-18.0, -13.4, -8.8, -4.6, 4.6, 8.8, 13.4, 18.0):
        inner = abs(x) < 6
        H.block(m, x - (1.0 if inner else 0.8), x + (1.0 if inner else 0.8), -0.4, 1.6, 1.0, float(np.interp(x, *_curve(21.0, 13.2, 23.5).T)) - 1.2, "stone", BEIGE_LIGHT)
        H.block(m, x - 1.25, x + 1.25, -0.7, 1.9, 1.0, 1.9, "stone", RAKE)
    H.block(m, -3.3, 3.3, -1.0, -0.6, 16.4, 18.6, "gold", GOLD, bottom=True, solid=False)
    H.block(m, -36.0, 36.0, 14.9, 15.0, 1.0, 12.0, "glass", GLASS, solid=False)
    H.blocks(m, [(x - 0.14, x + 0.14, 14.6, 14.9, 1.0, 12.4) for x in np.linspace(-36, 36, 25)] + [(-36.0, 36.0, 14.65, 14.9, z, z + 0.24) for z in (4.2, 8.0, 12.0)], "painted_metal", RAKE, bottom=True, solid=False)
    # Wings along the court
    for x0, x1 in ((-55.8, -33.2), (34.0, 55.6)):
        H.block(m, x0, x1, 58.0, 125.0, -5.0, wing, *wall)
        H.plain_roof(m, x0 - 1.4, x1 + 1.4, 56.0, 127.0, wing + 0.3, 4.6, colour=GREY_TILE, edge=RAKE, soffit=("plaster", RAKE))
        for at in (m.side(x0, 125.0, 90.0), m.side(x1, 58.0, 270.0)):
            H.blocks(at, [(k, k + 1.5, -0.03, 0.02, z, z + 1.9) for k in np.arange(3.0, 64.0, 3.6) for z in (1.6, 5.4, 9.2, 13.0)], "glass", (0.03, 0.04, 0.05), bottom=True, solid=False)
            H.blocks(at, [(0, 67.0, -0.22, 0.0, z, z + 0.35) for z in (4.4, 8.2, 12.0, 15.8)], "stone", BEIGE_LIGHT, bottom=True)
    # Rear hall, whose front looks over the lake
    H.block(m, -56.0, 56.5, 125.0, 151.0, -8.0, wing + 1.0, *wall)
    H.block(m, -20.0, 18.0, 119.5, 160.0, -8.0, wing - 2.0, *wall)
    _roof(m, -60.0, 60.5, 121.0, 155.0, wing + 1.0, 13.5, 9.0, [(-46.0, -24.0), (22.0, 44.0)])
    lake = m.side(56.5, 151.0, 180.0)
    _slits(lake, 2.0, 36.0, 2.0, 15.0)
    _slits(lake, 77.0, 110.0, 2.0, 15.0)
    H.block(lake, 0, 112.5, -0.6, 0.0, wing - 0.8, wing + 0.6, "roof_metal", BROWN, bottom=True)
    _sweep(lake, 56.0, 23.0, wing + 0.5, 35.0, -10.5, 13.0, 1.6, 2.0)
    H.blocks(lake, [(56.0 + x - 0.8, 56.0 + x + 0.8, -10.6, -8.8, -8.0, wing + 1.5 + 6 * (abs(x) < 9)) for x in (-15, -9, -3.6, 3.6, 9, 15)], "stone", BEIGE_LIGHT)
    for x, turn, y in ((-56.0, 90.0, 151.0), (56.5, 270.0, 125.0)):
        _slits(m.side(x, y, turn), 1.5, 24.5, 2.0, 15.0)
    # Round hall and its cone
    c = (-1.0, 60.0)
    m.lathe((*c, -5.0), [(18.0, 0.0), (18.0, 24.0), (19.2, 24.0), (19.2, 25.2), (17.6, 25.4)], "stone_blocks", BEIGE, segments=40)
    m.lathe((*c, 20.4), [(17.8, 0.0), (15.0, 4.0), (10.5, 12.5), (6.0, 20.0), (2.0, 24.8), (0.0, 25.0)], "glass", tone("#7e8f98", 0.5), segments=40)
    t = np.linspace(0, 2 * np.pi, 41)[:-1]
    for a in t[::2]:
        S.rail(m, [(c[0] + r * np.cos(a), c[1] + r * np.sin(a), 20.5 + z) for r, z in ((17.9, 0.0), (15.1, 4.0), (10.6, 12.5), (6.1, 20.0), (2.1, 24.8))], 0.14, RAKE, 4)
    for r, z in ((16.4, 2.0), (13.4, 7.0), (10.6, 12.5), (7.4, 17.6), (4.2, 22.0)):
        S.rail(m, np.c_[c[0] + r * np.cos(np.r_[t, t[0]]), c[1] + r * np.sin(np.r_[t, t[0]]), np.full(41, 20.55 + z)], 0.12, RAKE, 4)
    m.lathe((*c, 45.0), [(2.4, 0.0), (2.6, 0.6), (1.6, 1.4), (1.9, 2.2), (1.2, 3.0), (1.4, 3.8), (0.8, 4.6), (0.9, 5.2), (0.35, 6.2), (0.0, 9.0)], "gold", GOLD, segments=20)
    H.block(m, -33.2, 34.0, 58.0, 119.5, -5.0, 0.05, "stone", tone("#b7ac9a"))


def _round_hall(mesh: Mesh, x: float, y: float, z: float, radius: float) -> None:
    """彌勒殿: a drum of pink granite with tall windows in a ring of columns, two dark rings that stand out, a cone on top."""
    r = radius
    c = (x, y, z)
    mesh.lathe(c, [(r + 3.0, -3.5), (r + 3.0, 0.3), (r + 2.4, 0.3), (r + 2.4, 0.6), (r + 1.8, 0.6), (r + 1.8, 0.9), (0.0, 0.9)], "stone", BEIGE_LIGHT, segments=64, smooth=False)
    mesh.lathe(c, [(r * 0.74, 0.9), (r * 0.74, 22.6), (r * 0.80, 22.6)], "stone_blocks", PINK, segments=48)
    for k in range(16):
        a = 2 * np.pi * k / 16
        if k % 2 == 0:  # window over the whole height
            at = H.Placed(mesh, x + r * 0.742 * np.sin(a), y + r * 0.742 * np.cos(a), z, float(np.degrees(a)))
            H.block(at, -2.4, 2.4, -0.25, 0.8, 3.8, 21.4, "glass", GLASS, bottom=True)
            H.blocks(at, [(p - 0.09, p + 0.09, -0.36, -0.2, 3.8, 21.4) for p in (-2.4, -0.8, 0.8, 2.4)] + [(-2.4, 2.4, -0.36, -0.2, h - 0.09, h + 0.09) for h in np.arange(3.8, 21.5, 2.2)], "painted_metal", RAKE, bottom=True, solid=False)
            if k == 12:  # the door looks to the west
                H.block(at, -2.6, 2.6, -0.8, 0.0, 0.9, 4.6, "wood", tone("#6b3a28"), bottom=True)
        p = (x + r * 0.95 * np.sin(a + np.pi / 16), y + r * 0.95 * np.cos(a + np.pi / 16), z)
        mesh.lathe(p, [(1.35, 0.9), (1.35, 1.6), (1.02, 1.9), (0.95, 21.0), (0.95, 21.6)], "stone", PINK, segments=14)
        mesh.lathe(p, [(0.98, 21.0), (1.25, 21.4), (1.05, 22.0), (1.5, 22.9), (1.6, 23.4)], "gold", GOLD, segments=12)
    mesh.lathe(c, [(r * 0.80, 22.4), (r * 1.02, 22.4), (r * 1.02, 23.2), (r * 0.80, 23.2)], "stone", BEIGE_LIGHT, segments=64, smooth=False)
    mesh.lathe(c, [(r * 0.78, 23.2), (r * 1.10, 24.2), (r * 1.14, 24.8), (r * 1.14, 26.2), (r * 0.98, 26.6)], "roof_metal", DARK_RING, segments=64, smooth=False)
    mesh.lathe(c, [(r * 0.94, 26.2), (r * 0.94, 28.4)], "stone", BEIGE, segments=64)
    mesh.lathe(c, [(r * 0.92, 28.2), (r * 1.10, 28.8), (r * 1.13, 29.2), (r * 1.13, 30.1), (r * 1.04, 30.3), (r * 0.62, 32.5), (r * 0.30, 35.6), (0.9, 39.0), (0.0, 39.0)], "roof_metal", tone("#6d6a66"), segments=64, smooth=False)
    mesh.lathe((x, y, z + 38.8), [(1.0, 0.0), (1.2, 0.5), (0.6, 1.2), (0.7, 1.7), (0.0, 3.2)], "gold", GOLD, segments=14)


def _gate(m, w: float, d: float) -> None:
    """世界一家: three tall openings in white stone, a higher middle with a globe on a lotus, two bronze figures before it."""
    a = w / 2
    white = ("stone_blocks", tone("#dedad2"))
    H.block(m, -a - 2, a + 2, -1.5, d + 1.5, -4.0, 0.0, "stone", tone("#cfcac0"))
    H.stairs(m, -a - 2, a + 2, -1.5, -3.0, 0.0, "stone", tone("#d5d1c7"), run=0.36)
    pillars, side, middle = [(-a, -a + 4.4), (-a + 11.6, -4.0), (4.0, a - 11.6), (a - 4.4, a)], 12.8, 16.8
    y0, y1 = 2.6, d - 2.6
    H.blocks(m, [(p, q, y0, y1, 0.0, side - 3.4) for p, q in pillars], *white)
    H.blocks(m, [(p - 0.5, q + 0.5, y0 - 0.5, y1 + 0.5, 0.0, 1.0) for p, q in pillars], *white)
    H.block(m, -a, a, y0, y1, side - 3.4, side, *white, bottom=True)
    H.blocks(m, [(-a - 0.7, -7.2, y0 - 0.7, y1 + 0.7, side, side + 0.8), (7.2, a + 0.7, y0 - 0.7, y1 + 0.7, side, side + 0.8), (-9.2, 9.2, y0 - 0.9, y1 + 0.9, middle, middle + 0.9)], "stone", tone("#b9b3a5"), bottom=True)
    H.block(m, -8.3, 8.3, y0 - 0.3, y1 + 0.3, side, middle, *white)
    for turn, y in ((180.0, y0), (0.0, y1)):
        at = H.Placed(m, 0.0, y, 0.0, turn)
        for x, words in ((-11.4, "幸福門"), (0.0, "啟春門"), (11.4, "快樂門")):
            H.block(at, x - 2.7, x + 2.7, -0.10, 0.0, side - 3.0, side - 1.1, "stone", tone("#cbc6bb"), bottom=True, solid=False)
            H.block(at, x - 2.5, x + 2.5, -0.14, 0.0, side - 2.8, side - 1.3, *white, bottom=True, solid=False)
            S.letters(at, words[::-1], x, -0.16, side - 2.55, 1.05, GOLD, "kai", width=4.2)
        H.block(at, -6.4, 6.4, -0.42, -0.3, side + 0.6, middle - 0.5, "stone", tone("#cbc6bb"), bottom=True, solid=False)
        S.letters(at, "世界一家"[::-1], 0.0, -0.44, side + 1.0, 1.9, GOLD, "kai", width=10.6)
    c = (0.0, d / 2)
    for k in range(12):  # lotus
        a_ = k * np.pi / 6
        tip = np.array([np.cos(a_), np.sin(a_), 0])
        m.lathe((c[0] + 1.7 * tip[0], c[1] + 1.7 * tip[1], middle + 0.9), [(0.0, 0.0), (0.6, 0.35), (0.35, 0.9), (0.0, 1.35)], "stone", tone("#d9d3c6"), segments=6, solid=False)
    _globe(m, (*c, middle + 3.5), 2.05, tone("#4f6f5a"), GOLD, tone("#a08a4a"), segments=20)
    for x in (-7.4 - 0.3, 7.7):
        H.block(m, x - 1.9, x + 1.9, -1.2, 1.6, 0.0, 0.7, "stone", tone("#cfcac0"))
        _maitreya(H.Placed(m, x, 0.1, 0.7, 180.0), 1.5, 0.085, False)


def _parts(frame, features) -> dict:
    statue = S.find(features, STATUE[0], np.array(frame.to_local(*POSITION)), 60)
    ring = np.asarray(statue["points"], float)[:, :2] if statue else S.ring(frame, STATUE[1])
    hall = S.find(features, HALL[0], np.array(frame.to_local(*HALL[1])), 80)
    if hall:
        plot = H.plot(hall["points"], FACING)
    else:
        x, y = frame.to_local(*HALL[1])
        front = H.Placed(Mesh(), x, y, 0, FACING).world([(0, -38.9, 0)])[0]
        plot = H.Plot(float(front[0]), float(front[1]), FACING, 126.0, 77.8)
    round_ = S.find(features, ROUND[0], np.array(frame.to_local(*ROUND[1])), 60)
    middle = np.array(Polygon(round_["points"]).centroid.coords[0]) if round_ else np.array(frame.to_local(*ROUND[1]), float)
    gate = S.find(features, GATE[0], np.array(frame.to_local(*GATE[1])), 60)
    x, y = frame.to_local(*GATE[1])
    front = H.Placed(Mesh(), x, y, 0, GATE[2]).world([(0, -GATE[4] / 2, 0)])[0]
    return {"ring": ring, "hall": plot, "round": middle, "gate": H.plot(gate["points"], GATE[2]) if gate else H.Plot(float(front[0]), float(front[1]), *GATE[2:])}


def _hall_ring(plot: H.Plot) -> np.ndarray:
    return plot.placed(Mesh(), 0.0).world([(-66, -16, 0), (66, -16, 0), (66, 58, 0), (62, 158, 0), (-61, 158, 0), (-66, 58, 0)])[:, :2]


def _gate_floor(ground, plot: H.Plot) -> tuple[float, np.ndarray]:
    """The gate stands on the height of the square behind it, and steps lead up to it from the road."""
    behind = plot.placed(Mesh(), 0.0).world([(x, plot.depth + 9, 0) for x in (-12, -6, 0, 6, 12)])
    ring = plot.placed(Mesh(), 0.0).world([(-19.5, 0.5, 0), (19.5, 0.5, 0), (19.5, plot.depth + 6, 0), (-19.5, plot.depth + 6, 0)])[:, :2]
    return float(np.median(ground(behind[:, 0], behind[:, 1]))) + 0.5, ring


def amend(features: list[dict]) -> None:
    """The land cover data has closed wood up to the base, photos show an open lawn."""
    M.clear(features, "county_maitreya", {STATUE[0]: (0, 0)}, [LAWN])


def site(frame, ground, features) -> list[dict]:
    p = _parts(frame, features)
    base = Polygon(p["ring"]).convex_hull
    middle = H.spot(*p["round"])
    hall = _hall_ring(p["hall"])
    claim.set(base.buffer(3.0), middle.buffer(27.0), Polygon(hall), Polygon(p["gate"].ring(2.0)))
    floor, ring = _gate_floor(ground, p["gate"])
    out = p["gate"].placed(Mesh(), 0.0).world([(-19.5, -14, 0), (19.5, -14, 0), (19.5, -9.5, 0), (-19.5, -9.5, 0)])[:, :2]
    return [H.level(ground, hall, 10.0), H.level(ground, np.array(base.buffer(8.0).exterior.coords), 7.0), H.level(ground, np.array(middle.buffer(29.0).exterior.coords), 8.0), {"ring": out.tolist(), "height": floor - 3.0, "fade": 6.0}, {"ring": ring.tolist(), "height": floor - 0.1, "fade": 6.0}]


def replaces(feature: dict) -> bool:
    return claim.holds(feature)


def build(frame, ground, features) -> Mesh:
    return _build(frame, ground, features, 0.55)


def _build(frame, ground, features, step: float) -> Mesh:
    mesh = Mesh()
    p = _parts(frame, features)
    base = Polygon(p["ring"]).convex_hull
    low = H.levels(ground, np.array(base.buffer(8.0).exterior.coords))[0]
    c = np.array(base.centroid.coords[0])
    m = H.Placed(mesh, float(c[0]), float(c[1]), low + BASE, FACING)
    _plinth(mesh, p["ring"], low, low + BASE, m)
    _maitreya(m, step)
    _halls(p["hall"].placed(mesh, H.levels(ground, _hall_ring(p["hall"]))[0]))
    _round_hall(mesh, *p["round"].tolist(), H.levels(ground, np.array(H.spot(*p["round"]).buffer(29.0).exterior.coords))[0], ROUND[2])
    _gate(p["gate"].placed(mesh, _gate_floor(ground, p["gate"])[0]), p["gate"].width, p["gate"].depth)
    return mesh


def trees(frame, features) -> list[dict]:
    """Lawns with round trees round the base and along both sides of the way from the gate, bamboo beside the gate."""
    p = _parts(frame, features)
    base = Polygon(p["ring"]).convex_hull
    m = H.Placed(Mesh(), *base.centroid.coords[0], 0.0, FACING)
    gate = p["gate"].placed(Mesh(), 0.0)
    edge = Polygon(LAWN).buffer(-7).exterior
    along = [edge.interpolate(at) for at in np.arange(0, edge.length, 15.0)]
    rows = [(q.x + p["ring"][:, 0].mean(), q.y + p["ring"][:, 1].mean()) for q in along if -185 < q.x < -48]
    return H.plants(H.Placed(Mesh(), 0.0, 0.0, 0.0, 180.0), "broadleaf", rows, 6.0) + H.plants(m, "broadleaf", [(-36, -34), (-24, -42), (-8, -46), (10, -44), (28, -38), (40, -20), (42, 4), (36, 26), (-20, 44), (4, 48), (24, 42)], 7.0) + H.plants(gate, "bamboo", [(s * x, y) for s in (-1, 1) for x, y in ((26, 2), (31, 6), (36, 3), (42, 7), (48, 4))], 11.0)
