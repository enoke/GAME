"""Hsinchu City Baseball Stadium as rebuilt until 2022: a curved concrete front of balconies, a ring of stands, light masts.

The map gives the outline and the field; the foul lines that follow from it are 99 m long and the centre field 122 m,
as published (328 and 400 feet). Heights are estimates from photos: people and the large front columns served as scale.
"""

from __future__ import annotations

import numpy as np
from shapely.geometry import LineString, Polygon
from shapely.ops import unary_union

from ..mesh import Mesh
from . import _hsinchu_parts as H
from ._hsinchu_parts import tone

NAME = "新竹市立棒球場"
POSITION = (24.80675, 120.96090)
SOURCES = [
    H.OSM,
    {"source": "維基百科：新竹市立棒球場（全壘打牆 328／400／328 呎、一萬席、2022 年啟用）", "license": "facts only", "credit": "Wikipedia contributors", "url": "https://zh.wikipedia.org/wiki/新竹市立棒球場"},
    {"source": "Photos in Category:Hsinchu Baseball Stadium (proportions and colours, looked at only)", "license": "facts only", "credit": "Wikimedia Commons", "url": "https://commons.wikimedia.org/wiki/Category:Hsinchu_Baseball_Stadium"},
]
CONCRETE, DEEP_GREY, LIGHT = tone("#a5a39e"), tone("#5f6166"), tone("#c4c1ba")
SEAT, RED, CLAY, TURF, WHITE = tone("#7f868c"), tone("#a5262b"), tone("#a5623f"), tone("#5e7f38", 0.6), tone("#ecebe6")
SECOND, THIRD, FOURTH, ROOF = 4.2, 8.4, 12.6, 16.8  # floors of the building
RING = THIRD  # all stands end on one level walk that runs around the field
BODY = 9.6  # depth of the building behind its front, the open stand begins there
COUNT = 91  # points along the curved front
BAYS = 15
STAIRS, WAYS = (1, BAYS - 2), (4, 7, 10)  # fields with a stair to the third floor and with a way through to the seats


class Bowl:
    """Lines of the stadium, taken from the outline and the field on the map. All of them have their outer side on the left."""

    def __init__(self, features):
        found = H.named(features, NAME)
        outer, inner = np.asarray(found["points"], float)[:-1], np.asarray(found["holes"][0], float)[:-1]
        self.outline, self.field = Polygon(outer), Polygon(inner)
        # The foul lines end in the west and the east corner of the field and meet at a right angle at home
        self.left, self.right = inner[inner[:, 0].argmin()], inner[inner[:, 0].argmax()]
        middle, across = (self.left + self.right) / 2, self.right - self.left
        half = np.hypot(*across) / 2
        self.across = across / (2 * half)
        self.out = np.array([self.across[1], -self.across[0]])  # from home to the centre field
        self.home = middle - self.out * half
        depth = lambda ring: (ring - self.home) @ self.out
        order = lambda points: points[np.argsort(points @ self.across)]
        front, notch = order(outer[depth(outer) < -5]), order(outer[(depth(outer) > -5) & (depth(outer) < 30)])
        back = order(inner[depth(inner) < 30])
        self.front, self.back = H.stations(front, COUNT), H.stations(back, COUNT)
        inward = self.back - self.front
        self.inward = inward / np.hypot(*inward.T)[:, None]
        west, east = outer[outer[:, 0].argmin()], outer[outer[:, 0].argmax()]
        far = lambda ring, a, b: np.array([a, *order(np.array([p for p in ring if (p - middle) @ self.out > 2 and min(np.hypot(*(p - a)), np.hypot(*(p - b))) > 1])), b])
        self.west = H.stations([west, notch[0]], 13), H.stations([self.left, back[0]], 13)
        self.east = H.stations([notch[-1], east], 13), H.stations([back[-1], self.right], 13)
        self.outfield = H.stations(far(outer, west, east), 61)[::-1], H.stations(far(inner, self.left, self.right), 61)[::-1]

    def at(self, depth: float) -> np.ndarray:
        """Line that runs parallel to the front, depth metres behind it, from the west to the east."""
        return self.front + self.inward * depth


def _level(ground, bowl: Bowl) -> float:
    p = bowl.at(-6.0)[20:-20]
    return float(np.median(ground(p[:, 0], p[:, 1])))


def _forecourt(bowl: Bowl) -> Polygon:
    return Polygon(np.r_[bowl.at(-19.0)[14:-14], bowl.at(9.0)[6:-6][::-1]]).buffer(0)


def site(frame, ground, features) -> list[dict]:
    bowl = Bowl(features)
    ring = H.parts(bowl.outline.union(_forecourt(bowl)).buffer(2.0))[0]
    corners = lambda shape: np.array(shape.exterior.coords)[:, :2].tolist()
    level = _level(ground, bowl)
    # Below the field the ground lies deeper, so that no wild grass and no stones look through the turf
    return [{"ring": corners(ring), "height": level, "fade": 5.0}, {"ring": corners(bowl.field.buffer(-1.5)), "height": level - 1.3, "fade": 0.0}]


def replaces(feature: dict) -> bool:
    return feature["kind"] == "building" and feature["tags"].get("name") == NAME


def trees(frame, features) -> list[dict]:
    bowl = Bowl(features)
    spots = ((28, -8.0, 9.0), (62, -8.0, 9.5), (18, -8.5, 5.0), (14, -7.0, 5.0), (23, -14.0, 5.0), (67, -14.0, 5.0), (73, -11.0, 5.0), (77, -8.0, 5.0))
    return [{"species": "broadleaf", "x": float(x), "y": float(y), "height": height} for (x, y), height in ((bowl.at(d)[i], height) for i, d, height in spots)]


# --- stands ----------------------------------------------------------------------------------------------------

def _along(line: np.ndarray, share) -> np.ndarray:
    s = np.r_[0, np.cumsum(np.hypot(*np.diff(line, axis=0).T))]
    return np.stack([np.interp(np.asarray(share) * s[-1], s, line[:, j]) for j in (0, 1)], -1)


def _seats(m: Mesh, line: np.ndarray, inward: np.ndarray, z: float, colour, aisles) -> None:
    """A row of single seats along a line; the aisles, given as shares of its length, stay free."""
    length = np.hypot(*np.diff(line, axis=0).T).sum()
    at = np.arange(0.5, length - 0.3, 0.62)
    at = at[np.all([np.abs(at - a * length) > 0.8 for a in aisles], 0)] / length
    p, n = _along(line, at), np.stack([np.interp(at, np.linspace(0, 1, len(line)), inward[:, j]) for j in (0, 1)], -1)
    n /= np.hypot(*n.T)[:, None]
    u, k = np.c_[-n[:, 1], n[:, 0]] * 0.24, len(at)
    corner = lambda side, fore, h: np.c_[p + side * u + n * fore, np.full(k, z + h)]
    v = np.concatenate([corner(-1, 0.42, 0.42), corner(1, 0.42, 0.42), corner(1, 0.05, 0.38), corner(-1, 0.05, 0.38), corner(1, -0.03, 0.80), corner(-1, -0.03, 0.80)])
    i = np.arange(k)
    quad = lambda a, b, c, d: np.concatenate([np.c_[i + a * k, i + b * k, i + c * k], np.c_[i + a * k, i + c * k, i + d * k]])
    m.add(v, np.concatenate([quad(0, 1, 2, 3), quad(3, 2, 4, 5), quad(5, 4, 2, 3)]), "painted_metal", colour, solid=False)


def _stand(m: Mesh, z: float, outer: np.ndarray, inner: np.ndarray, first: float, rows: int, walk: float, aisles, colours) -> None:
    """Rows of seats that climb from the field to a walk on the level RING."""
    reach = np.hypot(*(inner - outer).T)
    inward = (inner - outer) / reach[:, None]
    line = lambda share: outer + inward * (walk + (reach - walk) * share)[:, None]
    rise = (RING - first) / rows
    H.lane(m, outer, line(0.0), z - 1.0, z + RING, "concrete", CONCRETE, bottom=False)
    for k in range(rows):  # from the top row down to the one at the field
        step, a, b = z + RING - (k + 1) * rise, k / rows, (k + 1) / rows
        H.lane(m, line(a), line(b), z - 1.0, step, "concrete", CONCRETE if k % 2 else tone("#9c9a95"), bottom=False)
        _seats(m, line(a * 0.8 + b * 0.2), inward, step, colours(k), aisles)
        for q in aisles:  # half a step
            at, length = H.between(m, _along(line(a), q), _along(line(b), q))
            H.block(at, 0.0, length * 0.5, -0.55, 0.55, step - 0.1, step + rise / 2, "concrete", tone("#b9ae7a"))
    H.lane(m, line(1.0), line(1.0) + inward * 0.15, z - 0.6, z + first + 0.15, "plaster", tone("#3f4a55"), bottom=False)


def _rail(m: Mesh, line: np.ndarray, z: float, height: float = 1.1, every: int = 2, colour=tone("#b9bcbc"), bars: int = 4) -> None:
    H.railing(m, np.c_[line[::every], np.full(len(line[::every]), z)], height, colour, post=2.4, bars=bars)


def _stands(m: Mesh, bowl: Bowl, z: float) -> None:
    aisles = (0.08, 0.22, 0.36, 0.5, 0.64, 0.78, 0.92)
    _stand(m, z, bowl.at(BODY), bowl.back, 1.2, 18, 1.2, aisles, lambda k: RED if k > 14 else SEAT)
    for q in (aisles[1], aisles[-2]):  # steps down to the field
        foot = _along(bowl.back, q)
        at, _ = H.between(m, foot, foot + bowl.inward[round(q * (COUNT - 1))])
        for i in range(3):
            H.block(at, 0.0, 1.5 - 0.36 * i, -0.8, 0.8, z - 0.5, z + 0.34 * (i + 1), "concrete", LIGHT)
    for outer, inner in (bowl.west, bowl.east):
        _stand(m, z, outer, inner, 2.0, 16, 1.6, (0.06, 0.35, 0.65, 0.94), lambda k: RED if k > 13 else tone("#4d5358"))
        _rail(m, outer + (inner - outer) * 0.01, z + RING, every=3)
    outer, inner = bowl.outfield
    inward = (inner - outer) / np.hypot(*(inner - outer).T)[:, None]
    _stand(m, z, outer, inner, 3.2, 13, 3.4, (0.03, 0.14, 0.26, 0.38, 0.5, 0.62, 0.74, 0.86, 0.97), lambda k: SEAT)
    _rail(m, outer + inward * 0.1, z + RING)
    # The home run wall: dark pads with a yellow line, a fence above
    H.lane(m, inner + inward * 0.15, inner + inward * 0.35, z - 0.5, z + 2.5, "plaster", tone("#4a5058"), bottom=False)
    H.lane(m, inner + inward * 0.12, inner + inward * 0.40, z + 2.5, z + 2.62, "painted_metal", tone("#d8b02e"))
    _rail(m, inner + inward * 0.25, z + 2.6, 1.0, colour=tone("#6b7075"), bars=5)
    # The wedges between the building and the stands stay solid, so that the walk runs on
    everything = Polygon(np.r_[bowl.front, bowl.back[::-1]]).buffer(0.02)
    for end, (outer, inner), k in ((0, bowl.west, -1), (-1, bowl.east, 0)):
        gap = Polygon([bowl.at(BODY)[end], bowl.at(BODY - 5)[end], outer[k], inner[k]]).convex_hull
        H.slab(m, gap.difference(everything).difference(Polygon(np.r_[outer, inner[::-1]]).buffer(0.02)), z - 1.0, z + RING, "concrete", CONCRETE)


# --- the building behind home ----------------------------------------------------------------------------------

def _facade(m: Mesh, line: np.ndarray, a: int, b: int, z: float) -> tuple[H.Placed, float]:
    """Axes of a wall that looks away from the field, between two points of a line. Its right end lies in the west."""
    at, wide = H.between(m, line[b], line[a])
    return H.Placed(at, 0.0, 0.0, z, 180.0), wide


def _building(m: Mesh, bowl: Bowl, z: float) -> None:
    edge = np.linspace(0, COUNT - 1, BAYS + 1).round().astype(int)
    span = lambda i, j: slice(edge[i], edge[j] + 1)
    everywhere, middle = slice(None), BAYS // 2

    def floor(level: float, d0: float, d1: float, part=everywhere) -> None:
        H.lane(m, bowl.at(d0)[part], bowl.at(d1)[part], z + level - 0.45, z + level, "concrete", CONCRETE)

    H.lane(m, bowl.at(0.6), bowl.at(BODY), z - 1.2, z + 0.03, "stone", tone("#a19e98"), bottom=False)
    # The entrance reaches up through two storeys; a stair on either side leads to the second floor, others at the ends to the third
    floor(SECOND, 2.0, 5.2)
    floor(THIRD, 1.0, 5.2)
    floor(FOURTH, 0.7, BODY)
    floor(ROOF, 0.0, BODY)
    for part in (span(0, middle - 1), span(middle + 2, BAYS)):
        floor(SECOND, 5.2, BODY, part)
    for part in (span(0, 1), span(2, BAYS - 2), span(BAYS - 1, BAYS)):
        floor(THIRD, 5.2, BODY, part)
    for i in STAIRS:
        floor(THIRD, 9.0, BODY, span(i, i + 1))
        _rail(m, bowl.at(5.1)[span(i, i + 1)], z + THIRD, every=3)
    _rail(m, bowl.at(5.1)[span(middle - 1, middle + 2)], z + SECOND, every=3)
    # Parapets: smooth bands that step out from floor to floor, with a line of light below two of them
    for level, d, low, high in ((SECOND, 2.0, -0.55, 0.55), (THIRD, 1.0, -0.75, 0.65), (FOURTH, 0.7, -0.75, 0.65), (ROOF, 0.0, -0.9, 1.3)):
        H.lane(m, bowl.at(d), bowl.at(d + 0.22), z + level + low, z + level + high, "concrete", LIGHT if level == ROOF else CONCRETE)
        if level < ROOF:
            _rail(m, bowl.at(d + 0.12), z + level + high, 0.5, every=3, colour=tone("#8d9194"), bars=3)
        if level in (THIRD, FOURTH):
            H.lane(m, bowl.at(d - 0.04), bowl.at(d + 0.05), z + level + low + 0.02, z + level + low + 0.12, "lamp", tone("#f6f4ea", 0.7), solid=False)
    H.lane(m, bowl.at(BODY - 0.2), bowl.at(BODY), z + ROOF - 0.6, z + ROOF + 0.9, "concrete", LIGHT)
    for i in range(BAYS):
        _bay(m, bowl, z, i, edge[i], edge[i + 1])
    for i, k in enumerate(edge):
        at, _ = H.between(m, bowl.front[k], bowl.back[k])
        if i in (middle, middle + 1):
            at.lathe((1.9, 0, z - 1.0), [(0.72, 0), (0.72, THIRD + 0.6)], "concrete", LIGHT, segments=18)
        else:
            H.block(at, 2.4, 3.1, -0.45, 0.45, z - 1.0, z + THIRD - 0.4, "concrete", CONCRETE)
        for level in (THIRD, FOURTH):
            H.block(at, 4.7, 5.4, -0.45, 0.45, z + level, z + level + 3.8, "concrete", CONCRETE)
        # Props under the roof of solar panels
        for x, y in ((1.2, -0.9), (1.2, 0.9), (4.6, 0.0)):
            at.beam((1.2, 0, z + ROOF), (x, y, z + _sun(x)), 0.16, 0.22, "painted_metal", DEEP_GREY, solid=False)
        at.beam((BODY - 0.6, 0, z + ROOF), (13.0, 0, z + _sun(13.0)), 0.24, 0.3, "painted_metal", DEEP_GREY, solid=False)
        at.beam((0.8, 0, z + _sun(0.8) - 0.2), (16.5, 0, z + _sun(16.5) - 0.2), 0.22, 0.34, "painted_metal", DEEP_GREY, solid=False)
    for k, s in ((0, -1), (COUNT - 1, 1)):  # dark ends towards the neighbours
        at, _ = H.between(m, bowl.front[k], bowl.back[k])
        H.block(at, 0.0, BODY, *sorted((0.0, s * 0.5)), z - 1.2, z + ROOF + 1.3, "concrete", tone("#77787b"))
    _solar(m, bowl, z)
    # Name board above the entrance
    at, wide = _facade(m, bowl.at(0.55), edge[middle], edge[middle + 1], z)
    H.block(at, wide / 2 - 4.7, wide / 2 + 4.7, 0.0, 0.35, THIRD - 0.85, THIRD + 1.05, "painted_metal", tone("#23262b"), bottom=True)
    H.sign(at, NAME, wide / 2, 0.0, THIRD - 0.05, 0.95, tone("#f4f3ee", 1.0), "hei", surface="lamp")
    H.sign(at, "Hsinchu City Baseball Stadium", wide / 2, 0.0, THIRD - 0.55, 0.36, tone("#f4f3ee", 1.0), "hei", surface="lamp")


def _bay(m: Mesh, bowl: Bowl, z: float, i: int, a: int, b: int) -> None:
    """One field of the front: walls and windows behind the balconies, stairs, the ways through to the seats."""
    middle, dark, grey = BAYS // 2, tone("#6b6d72"), tone("#8d8b87")
    if abs(i - middle) <= 1:  # the entrance hall
        at, w = _facade(m, bowl.at(BODY - 0.8), a, b, z)
        H.wall(at, (0, -1.0, w, THIRD - 0.4), [H.opening(w / 2, 0.0, w - 1.4, 3.2), H.opening(w / 2, SECOND + 0.3, w - 1.4, 2.8)], "concrete", grey, bars=(5, 2), frame=DEEP_GREY)
        for x in np.arange(0.6, w, 1.25):
            H.block(at, x - 0.06, x + 0.06, 2.7 - BODY, -0.3, THIRD - 0.62, THIRD - 0.52, "lamp", tone("#fff0d2", 0.9), bottom=True, solid=False)
    else:
        at, w = _facade(m, bowl.at(6.4 if i not in STAIRS else BODY - 0.8), a, b, z)
        H.wall(at, (0, -1.0, w, SECOND - 0.4), [H.opening(w * 0.5, 0.0, w - 2.6, 3.0)], "concrete", dark, bars=(4, 2), frame=DEEP_GREY)
        door, window = H.opening(w * 0.30, SECOND, 1.6, 2.5), H.opening(w * 0.70, SECOND + 0.9, w * 0.38, 1.7)
        open_door = abs(i - middle) == 2  # the stair from the entrance ends behind this wall
        H.wall(at, (0, SECOND, w, THIRD - 0.4), [door, window], "concrete", dark, bars=(2, 2), frame=DEEP_GREY, filled=not open_door)
        if open_door:
            H.glazing(at, window, 0.18, (2, 2), DEEP_GREY)
    at, w = _facade(m, bowl.at(5.7), a, b, z)
    if abs(i - middle) == 1:
        _climb(at, w, 1 if i < middle else -1, 0.0, SECOND)
    if i in STAIRS:
        _climb(at, w, -1 if i < middle else 1, SECOND, THIRD)
    for level in (THIRD, FOURTH):
        way = level == THIRD and i in WAYS
        door = level == THIRD and i in (STAIRS[0] + 1, STAIRS[1] - 1)  # from the head of the stair to the balcony
        hole = [H.opening(w / 2, level, 3.4, 2.7)] if way or door else [H.opening(w / 2, level + 0.02, w * 0.46, 2.9)]
        if not (level == THIRD and i in STAIRS):
            at, w = _facade(m, bowl.at(5.4), a, b, z)
            H.wall(at, (0, level, w, level + 3.75), hole, "concrete", dark, bars=(4, 3), frame=DEEP_GREY, filled=not (way or door))
            for s in (-1.83, 1.83) if way else ():  # the building is skewed here, so the sides run from door to door
                start, end = (line[a] + (line[b] - line[a]) * (0.5 + s / np.hypot(*(line[b] - line[a]))) for line in (bowl.at(5.4), bowl.at(BODY)))
                side, length = H.between(m, start, end)
                H.block(side, 0.0, length, -0.13, 0.13, z + level, z + level + 3.75, "concrete", grey)
        back, w = H.between(m, bowl.at(BODY)[a], bowl.at(BODY)[b])
        H.wall(H.Placed(back, 0.0, 0.0, z, 180.0), (0, level, w, level + 3.75), [H.opening(w / 2, level, 3.4, 2.7)] if way else [H.opening(w / 2, level + 0.9, w - 0.9, 2.3)], "concrete", grey, bars=(4, 1), frame=DEEP_GREY, filled=not way)


def _climb(at: H.Placed, w: float, s: int, low: float, high: float, wide: float = 3.0) -> None:
    """A straight stair along the front that ends at the right (s = 1) or left end of the field."""
    n = int(np.ceil((high - low) / 0.2))
    run, rise = min(0.3, (w - 0.3) / n), (high - low) / n
    top = w if s > 0 else 0.0
    H.blocks(at, [(*sorted((top - s * (n - k) * run, top - s * (n - k - 1) * run)), 0.0, wide, max(low - 0.02, low + (k + 1) * rise - 0.45), low + (k + 1) * rise) for k in range(n)], "concrete", tone("#b3b0a8"), bottom=True)
    H.block(at, *sorted((top - s * 0.05, top + s * 0.5)), 0.0, wide, high - 0.4, high - 0.005, "concrete", tone("#b3b0a8"), bottom=True)  # fills the wedge towards the next field of the curve
    for y in (0.05, wide - 0.05):
        H.railing(at, [(top - s * n * run, y, low), (top, y, high)], 1.0, tone("#8d9194"), post=1.5)


def _sun(depth: float) -> float:
    """Height of the roof of solar panels above the floor, it rises towards the field."""
    return 18.95 + (depth - 0.6) * 0.1


def _sheet(m: Mesh, a, b, za: float, zb: float, surface: str, colour, under=None, **options) -> None:
    """A sloping strip between two lines, a on the left. under is the colour seen from below."""
    n, i = len(a), np.arange(len(a) - 1)
    v = np.concatenate([np.c_[a, np.full(n, za)], np.c_[b, np.full(n, zb)]])
    faces = np.concatenate([np.c_[i, i + n, i + n + 1], np.c_[i, i + n + 1, i + 1]])
    m.add(v, faces, surface, colour, **options)
    if under:
        m.add(v - [0, 0, 0.1], faces[:, ::-1], "roof_metal", under, **options)


def _solar(m: Mesh, bowl: Bowl, z: float) -> None:
    d0, d1 = 0.6, 17.0
    _sheet(m, bowl.at(d0), bowl.at(d1), z + _sun(d0), z + _sun(d1), "roof_metal", tone("#c9ccca"), tone("#a9aba8"))
    for d in (d0, d1):
        H.lane(m, bowl.at(d - 0.1), bowl.at(d + 0.1), z + _sun(d) - 0.25, z + _sun(d) + 0.03, "painted_metal", LIGHT, solid=False)
    step = 6
    for k in range(0, COUNT - step, step):  # fields of three by three panels
        for near, far in ((1.3, 5.6), (6.0, 10.6), (11.0, 16.4)):
            for t0, t1 in ((0.04, 0.34), (0.36, 0.66), (0.68, 0.96)):
                a, b = ([bowl.at(d)[k] * (1 - t) + bowl.at(d)[k + step] * t for t in (t0, t1)] for d in (near, far))
                _sheet(m, a, b, z + _sun(near) + 0.12, z + _sun(far) + 0.12, "glass", tone("#1c2740"), solid=False)


# --- field and surroundings ------------------------------------------------------------------------------------

def _field(m: Mesh, bowl: Bowl, z: float) -> None:
    """Grass, clay and lines by the rules of the game: bases 27.43 m apart, the plate of the pitcher 18.44 m from home."""
    home, out, across = bowl.home, bowl.out, bowl.across
    p = lambda forward, side: home + out * forward + across * side
    s = 27.43 / np.sqrt(2)
    mound = H.spot(*p(18.44, 0))
    fair = Polygon([p(-3, 0), p(80, 83), p(80, -83)])
    square = Polygon([p(1.6, 0), p(s, s - 1.6), p(2 * s - 1.6, 0), p(s, 1.6 - s)])
    dirt = mound.buffer(28.96, 24).intersection(fair).difference(square).union(H.spot(*home).buffer(3.96)).union(mound.buffer(2.74))
    track = bowl.field.difference(bowl.field.buffer(-4.6))
    clay = dirt.union(track).intersection(bowl.field)
    lines = []
    for side, pole in ((-1, bowl.left), (1, bowl.right)):
        u = (pole - home) / np.hypot(*(pole - home))
        lines.append(LineString([home + u * 1.2, pole - u * 0.5]).buffer(0.06, cap_style="flat"))
        lines.append(H.spot(*(home + u * 27.2)).buffer(0.22, 1))
        m.lathe((*(pole - u * 0.6), z), [(0.07, 0), (0.07, 12.0)], "painted_metal", tone("#e0b428"), segments=8)
    lines += [H.spot(*p(2 * s, 0)).buffer(0.22, 1), LineString([p(18.44, -0.3), p(18.44, 0.3)]).buffer(0.08, cap_style="flat"), H.spot(*home).buffer(0.25, 1)]
    white = unary_union(lines).intersection(bowl.field)
    H.flat(m, clay.difference(white), z + 0.08, "concrete", CLAY)
    H.flat(m, white, z + 0.08, "concrete", WHITE)
    H.flat(m, bowl.field.difference(clay).difference(white), z + 0.08, "grass", TURF)


def _mast(m: Mesh, x: float, y: float, low: float, top: float, look: float) -> None:
    """A lattice mast with rows of floodlights that look towards the field."""
    at = H.Placed(m, x, y, 0.0, look)
    legs = lambda z: 0.9 - 0.45 * (z - low) / (top - low)
    levels = np.linspace(low, top, 13)
    corners = ((-1, -1), (1, -1), (1, 1), (-1, 1))
    steel = tone("#a9aeb0")
    for a, b in zip(levels, levels[1:]):
        p, q = [np.array([sx * legs(a), sy * legs(a), a]) for sx, sy in corners], [np.array([sx * legs(b), sy * legs(b), b]) for sx, sy in corners]
        for k in range(4):
            at.beam(p[k], q[k], 0.14, 0.14, "painted_metal", steel)
            at.beam(p[k], q[(k + 1) % 4], 0.07, 0.07, "painted_metal", steel, solid=False)
            at.beam(q[k], q[(k + 1) % 4], 0.07, 0.07, "painted_metal", steel, solid=False)
    for row in range(4):
        z = top + 0.2 + row * 1.0
        at.beam((-3.0, -0.3, z), (3.0, -0.3, z), 0.12, 0.12, "painted_metal", steel, solid=False)
        H.blocks(at, [(k - 0.27, k + 0.27, -0.75, -0.35, z - 0.32, z + 0.32) for k in np.linspace(-2.7, 2.7, 7)], "painted_metal", tone("#6d7274"), bottom=True, solid=False)
        H.blocks(at, [(k - 0.22, k + 0.22, -0.78, -0.74, z - 0.27, z + 0.27) for k in np.linspace(-2.7, 2.7, 7)], "lamp", tone("#fbfaf4", 0.9), bottom=True, solid=False)
    H.blocks(at, [(-0.5, 0.5, -0.1, 0.1, top - 0.2, top + 3.4)], "painted_metal", steel, solid=False)


def _surroundings(m: Mesh, bowl: Bowl, z: float) -> None:
    # Six masts behind the stands
    for line, share in ((bowl.west[0], 0.75), (bowl.east[0], 0.25), (bowl.outfield[0], 0.08), (bowl.outfield[0], 0.36), (bowl.outfield[0], 0.64), (bowl.outfield[0], 0.92)):
        p = _along(line, share)
        look = bowl.home + bowl.out * 45 - p
        p = p + look / np.hypot(*look) * 0.95
        _mast(m, *p, z + RING - 0.1, z + 33.0, float(np.degrees(np.arctan2(*look))))
    # The screen above the right field, seen from home on the right
    p = _along(bowl.outfield[0], 0.80)
    look = bowl.home - p
    look /= np.hypot(*look)
    board = H.Placed(m, *(p + look * 2.4), z + RING, float(np.degrees(np.arctan2(*look))))
    H.block(board, -8.2, 8.2, 0.0, 1.2, 1.2, 10.4, "painted_metal", tone("#2a2c30"), bottom=True)
    H.block(board, -7.8, 7.8, -0.05, 0.02, 1.6, 10.0, "glass", (0.012, 0.014, 0.018), bottom=True)
    H.blocks(board, [(x - 0.2, x + 0.2, 0.3, 0.8, -0.3, 1.3) for x in (-6.5, -2.2, 2.2, 6.5)], "painted_metal", DEEP_GREY)
    # Paving of the forecourt: light and dark slabs, mixed
    at, _ = H.between(m, bowl.front[COUNT - 15], bowl.front[14])
    court = Polygon(at.local(*np.array(_forecourt(bowl).exterior.coords).T))
    pick = np.random.default_rng(7)
    x0, y0, x1, y1 = court.bounds
    sets = [[], [], []]
    for x in np.arange(np.floor(x0), x1, 1.8):
        for y in np.arange(np.floor(y0), y1, 1.8):
            stone = Polygon([(x, y), (x + 1.8, y), (x + 1.8, y + 1.8), (x, y + 1.8)]).intersection(court)
            if stone.area > 0.05:
                sets[pick.choice(3, p=(0.55, 0.3, 0.15))].append(stone)
    for stones, colour in zip(sets, (tone("#bdb9b1"), tone("#a3a09a"), tone("#83827f"))):
        for stone in stones:
            H.flat(at, stone, z + 0.04, "stone", colour)


def build(frame, ground, features) -> Mesh:
    mesh, bowl = Mesh(), Bowl(features)
    z = _level(ground, bowl)
    _field(mesh, bowl, z)
    _stands(mesh, bowl, z)
    _building(mesh, bowl, z)
    _surroundings(mesh, bowl, z)
    return mesh
