"""浩然圖書資訊中心: ribbons of glass between bands of tile, an open hall below, a curved wall before the entrance, a curved reading room, four vaults.

Places are metres in the frame of the house: a runs east along the northern front, b south. They come from the roofs of the government's
survey; heights and openings are measured in photographs whose places were worked out from the corners of those roofs.
"""

from __future__ import annotations

import numpy as np
from shapely import intersection_all
from shapely.geometry import Polygon, box

from ...mesh import Mesh
from ..nthu import kit as K
from . import parts as P

EAST, SOUTH = np.array([0.99961, -0.02792]), np.array([-0.02792, -0.99961])
STOREY, STOREYS = 3.9, 8
SLATE = "cladding"  # upright slabs and a course of small ones between dark joints
TILE, SOFFIT, STONE, PAVING = (0.42, 0.355, 0.275), (0.50, 0.42, 0.33), (0.47, 0.345, 0.255), (0.285, 0.203, 0.144)
SILL, HEAD, UNDER = 1.1, 0.5, 0.5  # of the ribbons; the bands reach so far below a floor
DEEP, THIN = 1.1, 0.25  # the glass lies so far behind the bands, and behind a plain wall
WIDE, LONG, STEP = 54.1, 78.1, (2.3, 63.0)  # the high house, and the corner that is missing in the south-west
ROOF = (0.13, 0.12, 0.112)  # felt that has weathered for thirty years
LOW, ANNEX = (2.3, 26.7, 51.5), (45.6, 93.5)  # western, northern and eastern side of the lower storeys, eastern and southern side of the annex
GROUNDS = (2.29, 3.39, -0.81)  # over the lowest floor: lawn in the north-west, plaza before the main door, garden in the east
WINDOW = (20.9, 34.7, 2.2)  # the large window in the eastern front: from, to, and how far it stands back
BELLY = (-11.75, -1.9, 35.4, 42.75)  # the canopy of stone before the main door: west, east, north, south
CROWN = 3.0  # the top storey stands back so far behind the open frame
ARC = [(-0.05, 26.8), (-1.15, 28.2), (-3.2, 31.4), (-3.55, 32.0), (-5.2, 35.8), (-5.72, 37.4), (-6.39, 39.9), (-6.92, 42.3), (-7.16, 44.4), (-7.18, 47.9)]
BAY = [(51.5, 62.5), (53.45, 61.1), (54.65, 59.6), (55.65, 57.35), (56.55, 55.05), (57.2, 52.65), (57.62, 50.2), (57.8, 47.7), (57.8, 45.2), (57.62, 42.7), (57.2, 40.25), (56.55, 37.8), (55.65, 35.5), (54.65, 33.3), (53.5, 30.9), (52.5, 28.7), (51.5, 26.7)]
UPPER_STAIRS = (42.5, 0.32)  # foot of the broad stairs in the hall, and the depth of a step


class Frame:
    """Where the house stands: its north-western corner, its lowest floor, and the ground around it."""

    def __init__(self, m: K.Campus, shape: Polygon):
        self.corner = P.Face(*K.front(shape, 270)).a + (-0.3, 2.7)  # the map lies so far beside the survey
        self.floor = K.level(m, shape)
        self.lawn, self.plaza, self.garden = (self.floor + rise for rise in GROUNDS)
        self.walk = self.z(1) - 0.02

    def at(self, a: float, b: float) -> np.ndarray:
        return self.corner + EAST * a + SOUTH * b

    def ring(self, *points) -> np.ndarray:
        return np.array([self.at(*p) for p in points])

    def rect(self, a0, a1, b0, b1) -> Polygon:
        return Polygon(self.ring((a0, b0), (a0, b1), (a1, b1), (a1, b0)))

    def face(self, p, q) -> P.Face:
        return P.Face(self.at(*p), self.at(*q))

    def z(self, level: int) -> float:
        return self.floor + level * STOREY


def _outlines(h: Frame) -> dict[int, Polygon]:
    """The rooms of every storey, counted from the garden."""
    west, north, east = LOW
    high = Polygon(h.ring((0, 0), (0, STEP[1]), STEP, (STEP[0], LONG), (WIDE, LONG), (WIDE, 0)))
    third = h.rect(west, east, north, LONG)
    low = third.union(h.rect(west, ANNEX[0], LONG - 1.0, ANNEX[1]))  # they overlap: edges that only touch do not always join
    bay, corner = Polygon(h.ring(*BAY, (east - 1, BAY[-1][1]), (east - 1, BAY[0][1]))), h.rect(east - 1, WIDE, 66.7, LONG)
    foyer = Polygon(h.ring(*ARC[:5], (west + 1, ARC[4][1]), (west + 1, ARC[0][1])))
    window = h.rect(WIDE - WINDOW[2], WIDE + 1, WINDOW[0], WINDOW[1])
    crown = [h.rect(-1, CROWN, -1, STEP[1]), h.rect(-1, 6.4, -1, CROWN), h.rect(15.1, 39.1, -1, CROWN), h.rect(47.8, WIDE + 1, -1, CROWN), h.rect(WIDE - CROWN, WIDE + 1, -1, 19.0),
             h.rect(WIDE - CROWN, WIDE + 1, 36.6, 66.7), h.rect(13.0, 37.0, LONG - CROWN, LONG + 1)]
    top = high.difference(window)
    for strip in crown:
        top = top.difference(strip)
    shapes = {0: low.difference(h.rect(west - 1, 5.0, north - 1, ANNEX[1] + 1)).union(bay), 1: low.union(bay).union(corner), 2: third.union(corner).union(foyer),
              3: high.union(foyer), 4: high.difference(window), 7: top}
    shapes[5] = shapes[6] = shapes[4]
    return {level: K.whole(shape)[0] for level, shape in sorted(shapes.items())}


def build(m: K.Campus, shape: Polygon, ground) -> float:
    h = Frame(m, shape)
    rooms = _outlines(h)
    core = K.whole(intersection_all(list(rooms.values())))[0].buffer(-0.5, join_style="mitre")  # what all storeys share, so that they are counted from the lowest
    K.rooms(m, core, h.floor, STOREYS, STOREY)
    for level, outline in rooms.items():
        K.rooms(m, outline, h.z(level), 1, STOREY)
    _ribbons(m, h)
    _plain(m, h)
    _lower(m, h, rooms)
    _foyer(m, h)
    _bay(m, h)
    _hall(m, h, rooms)
    _window(m, h)
    _crown(m, h, rooms)
    _roof(m, h)
    _annex(m, h)
    _pergolas(m, h, ground)
    _canopy(m, h, ground)
    _terrace(m, h)
    door = h.at(LOW[0], 39.2)
    K.door(m, *door, K.compass(h.at(LOW[0], 38), h.at(LOW[0], 40)), 6.0, h.z(1), 2.7, P.STEEL)
    return h.z(STOREYS)


def canopy(m: K.Campus, shape: Polygon) -> Polygon:
    """The survey takes this roof for a shed of its own."""
    return Frame(m, shape).rect(*BELLY)


def site(m: K.Campus, shape: Polygon) -> list[dict]:
    """The ground around the house, in campus metres: one storey and a half higher before its western front than in the garden behind it."""
    h = Frame(m, shape)
    place = lambda ring, height, fade: {"ring": ring, "height": height, "fade": fade}
    return [place(h.ring((-24, 27), (-24, 62), (4.2, 62), (4.2, 27)), h.plaza, 10.0), place(h.ring((-7.5, 62), (-7.5, 99.5), (4.2, 99.5), (4.2, 62)), h.walk - 0.1, 8.0),
            place(h.ring((-8, -6), (-8, 26.4), (40, 26.4), (40, -6)), h.lawn - 0.1, 8.0), place(h.ring((41, -3), (41, 27), (51, 27), (51, 66), (60, 66), (60, -3)), h.garden, 6.0),
            place(h.ring((5.4, 27), (5.4, 95.2), (51.2, 95.2), (51.2, 27)), h.floor - 0.35, 0.0)]  # to beyond the wall of the annex, for the ground falls over two metres


# ---------------------------------------------------------------- walls

def _ribbon(m: K.Campus, h: Frame, p, q, first: int, count: int, turns=(False, False)) -> None:
    """Storeys with glass from end to end between bands of tile. Where the ribbons go on around a corner there is glass in it too."""
    f = h.face(p, q)
    start, end = DEEP if turns[0] else 0.0, f.length - (DEEP if turns[1] else 0.0)
    for level in range(first, first + count + 1):
        f.box(m, start + 0.12 * turns[0], f.length, -DEEP - 0.12, 0.0, h.z(level) - UNDER, h.z(level) + SILL, SLATE, TILE)
    rows, posts = [(h.z(k) + SILL, h.z(k + 1) - HEAD) for k in range(first, first + count)], np.linspace(start + 0.1, end - 0.1, max(1, round((end - start) / 3.7)) + 1)
    K.windows(m, *h.ring(p, q), [(a + 0.12, b - 0.12, *row) for row in rows for a, b in zip(posts[:-1], posts[1:])], DEEP)
    K._sashes(m, f.a, f.u, f.n, DEEP, K.FRAME_WHITE, [(low, high, [(start - 0.02, end + 0.02)]) for low, high in rows], 1)
    if m.far:
        return
    for s, turned in ((0.0, turns[0]), (f.length, turns[1])):
        if not turned:  # the side of the plain wall that the ribbon runs into
            for low, high in rows:
                a, b = (f.at(s, 0.0), f.at(s, -DEEP)) if s else (f.at(s, -DEEP), f.at(s, 0.0))
                m.quad((*b, low), (*a, low), (*a, high), (*b, high), SLATE, TILE)
    for _, high in rows:  # a louvre of white metal hangs before the head of the glass
        f.box(m, -0.3 * turns[0], f.length + 0.3 * turns[1], -0.55, 0.42, high - 0.34, high - 0.28, "painted_metal", P.PALE, solid=False)
        m.beam(f.at(-0.3 * turns[0], 0.44, high - 0.30), f.at(f.length + 0.3 * turns[1], 0.44, high - 0.30), 0.13, 0.13, "painted_metal", P.WHITE, solid=False)
        for s in np.arange(1.9, f.length, 3.85):
            f.box(m, s - 0.05, s + 0.05, -0.5, 0.36, high - 0.28, high, "painted_metal", P.DARK, solid=False)


def _wall(m: K.Campus, h: Frame, p, q, level: int, count: int, foot: float | None = None, windows=(), **style) -> None:
    """Plain tile, with windows (from, to) in every storey."""
    look = dict(sill=1.0, head=1.4, depth=THIN, parapet=0.0, pipes=False, corner=0.4) | style
    K.facade(m, *h.ring(p, q), h.z(level), h.z(level) if foot is None else foot, count, STOREY, TILE, SLATE, K.FRAME_WHITE, **look, **({"axes": list(windows)} if windows else {"blank": True}))


def _spans(long: float, bay: float, pier: float = 0.5) -> list[tuple]:
    """Windows from pier to pier along a wall."""
    count = max(1, round(long / bay))
    return [(long * k / count + pier / 2, long * (k + 1) / count - pier / 2) for k in range(count)]


def _ribbons(m: K.Campus, h: Frame) -> None:
    south, west = STEP[1], ARC[4][1]
    _ribbon(m, h, (0, 0), (0, ARC[0][1]), 3, 1, (True, False))
    _ribbon(m, h, (0, west), (0, south), 3, 1)
    _ribbon(m, h, (0, 0), (0, south), 4, 3, (True, False))
    _ribbon(m, h, (13.0, LONG), (37.0, LONG), 3, 4)
    _ribbon(m, h, (WIDE, 66.7), (WIDE, 0), 3, 1, (False, True))
    _ribbon(m, h, (WIDE, 66.7), (WIDE, WINDOW[1] + 1.0), 4, 3)
    _ribbon(m, h, (WIDE, WINDOW[0] - 1.0), (WIDE, 0), 4, 3, (False, True))
    _ribbon(m, h, (WIDE, 0), (47.8, 0), 3, 4, (True, False))
    _ribbon(m, h, (39.1, 0), (15.1, 0), 3, 4)
    _ribbon(m, h, (6.4, 0), (0, 0), 3, 4, (False, True))


def _plain(m: K.Campus, h: Frame) -> None:
    slit = dict(sill=2.3, head=0.95)
    _wall(m, h, (0, STEP[1]), STEP, 3, 4, h.z(3) - UNDER)
    _wall(m, h, STEP, (STEP[0], LONG), 1, 7, h.plaza - 1.0, [(2.4, 3.9), (12.6, 14.0)], **slit)
    _wall(m, h, (STEP[0], LONG), (13.0, LONG), 3, 5, h.z(3) - 0.2, [(6.0, 7.6)], **slit)
    _wall(m, h, (37.0, LONG), (WIDE, LONG), 3, 5, h.z(3) - 0.2, [(5.2, 6.8), (13.7, 16.7)])
    _wall(m, h, (WIDE, LONG), (WIDE, 66.7), 1, 7, h.z(1) - UNDER, [(0.4, 3.4), (9.6, 10.9)])
    _wall(m, h, (WIDE, 66.7), (LOW[2], 66.7), 1, 2, h.z(1) - UNDER)
    _wall(m, h, (47.8, 0), (39.1, 0), 3, 5, h.garden - 1.0, [(1.4, 2.6), (5.6, 7.2)], **slit)
    _wall(m, h, (15.1, 0), (6.4, 0), 3, 5, h.lawn - 2.0, [(2.0, 3.6)], **slit)
    for a0, a1, foot in ((0.9, 15.1, h.lawn - 2.0), (39.1, WIDE - 0.2, h.garden - 1.0)):  # the two feet of the northern end
        m.prism(h.ring((a0, 0.05), (a0, 6.9), (a1, 6.9), (a1, 0.05)), foot, h.z(3) - 0.4, SLATE, TILE)
    # Below the south-eastern corner an outer wall with a wide opening hides a yard.
    f = h.face((WIDE, LONG), (WIDE, 66.7))
    K.plate(m, f.a, f.at(f.length), box(0, h.garden - 1.0, f.length, h.z(1) - UNDER).difference(box(1.6, h.garden - 0.1, 8.8, h.z(1) - 1.4)), 0.0, -0.4, SLATE, TILE)
    K.plate(m, *h.ring((LOW[2], LONG), (WIDE, LONG)), box(0, h.garden - 1.0, WIDE - LOW[2], h.z(1) - UNDER), 0.0, -0.4, SLATE, TILE)
    _wall(m, h, (LOW[2], LONG), (WIDE, LONG), 1, 1, h.z(1) - UNDER)
    K.lid(m, h.rect(LOW[2], WIDE, 66.7, LONG), h.z(1) - UNDER, "plaster", SOFFIT, up=False)


def _lower(m: K.Campus, h: Frame, rooms: dict) -> None:
    """The storeys under the ribbons, as far as they are not the foyer or the reading room."""
    west, north, east = LOW
    glass = dict(sill=0.5, head=0.9)
    _wall(m, h, (west, north), (west, 61.0), 1, 1, h.plaza - 1.0, _spans(61.0 - north, 4.4), sill=0.12, head=0.9)
    _wall(m, h, (west, 61.0), STEP, 1, 1, h.plaza - 1.0)
    _wall(m, h, (west, ARC[4][1]), STEP, 2, 1, h.z(2), _spans(STEP[1] - ARC[4][1], 4.4), **glass)
    _wall(m, h, (east, north), (40.0, north), 0, 1, h.garden - 1.0, [(1.0, 5.0), (6.0, 10.0)], **glass)
    _wall(m, h, (40.0, north), (8.6, north), 0, 1, h.garden - 1.0)
    _wall(m, h, (east, north), (8.6, north), 1, 2, None, _spans(east - 8.6, 4.4), sill=0.12, head=0.4)
    _wall(m, h, (east, 66.7), (east, north), 2, 1, None, _spans(66.7 - north, 4.4), **glass)
    for level in (0, 1):
        _wall(m, h, (east, 66.7), BAY[0], level, 1, h.garden - 1.0 if level == 0 else None, [(0.7, 3.2)])
    _wall(m, h, (east, LONG), (east, 66.7), 0, 1, h.garden - 1.0)
    _wall(m, h, (ANNEX[0], LONG), (east, LONG), 0, 2, h.garden - 1.0)
    _wall(m, h, (west, LONG), (WIDE, LONG), 2, 1, None, _spans(WIDE - west, 5.2, 1.4), **glass)


def _foyer(m: K.Campus, h: Frame) -> None:
    """The curved wall before the entrance: letters and two windows over an open porch. Behind its last pillar it goes on as an open frame."""
    under, high = h.z(2) - 0.55, h.z(4) + 0.25
    for k, (p, q) in enumerate(zip(ARC[:4], ARC[1:5])):
        long = float(np.hypot(q[0] - p[0], q[1] - p[1]))
        _wall(m, h, p, q, 2, 1, under)
        _wall(m, h, p, q, 3, 1, None, [(0.12, long - (0.12 if k == 1 else 0.75))] if k in (1, 3) else (), sill=0.55, head=1.45, parapet=0.25, corner=0.1)
        if k in (1, 3) and not m.far:  # small panes, four high and six wide
            f, end = h.face(p, q), long - (0.12 if k == 1 else 0.75)
            for s in np.linspace(0.12, end, 7):
                f.trim(m, s - 0.035, s + 0.035, -0.17, h.z(3) + 0.55, h.z(4) - 1.45, P.WHITE)
            for z in np.linspace(h.z(3) + 0.55, h.z(4) - 1.45, 4):
                f.trim(m, 0.12, end, -0.165, z - 0.03, z + 0.03, P.WHITE)
    west, last = LOW[0], ARC[4]
    porch = Polygon(h.ring(*ARC[:5], (west, last[1]), (west, ARC[0][1])))
    _wall(m, h, last, (0, last[1]), 2, 1, under)
    _wall(m, h, last, (0, last[1]), 3, 1, None, parapet=0.25)
    _wall(m, h, (0, last[1]), (west, last[1]), 2, 1, under)
    K.lid(m, porch, under, "plaster", SOFFIT, up=False)
    K.lid(m, porch, h.z(4) + 0.02, "concrete", ROOF)
    # North of the porch the wall curves back under the house, with four small openings in it.
    f = h.face((1.7, 24.85), (-0.6, 27.5))
    m.prism(h.ring((8.55, 26.75), (8.55, 22.9), (6.2, 22.9), (3.6, 23.65), (2.1, 25.2), (-0.2, 27.85), (2.35, 27.85)), h.lawn - 1.0, h.z(3) - 0.45, SLATE, TILE)
    holes = [box(s, z, s + 1.3, z + 1.25) for s in (0.2, 1.8) for z in (h.z(1) + 0.5, h.z(1) + 2.1)]
    K.plate(m, f.a, f.at(f.length), box(0, h.lawn - 1.0, f.length, h.z(3) - 0.45).difference(K.union_all(holes)), 0.0, -0.55, SLATE, TILE)
    m.prism(h.ring((3.6, 23.65), (1.7, 24.85), (2.1, 25.2)), h.lawn - 1.0, h.z(3) - 0.45, SLATE, TILE)
    _along(m, h, ARC[:2], 0.6, h.lawn - 1.0, under)
    _along(m, h, ARC[4:], 0.9, h.z(4) - 1.3, high)
    _along(m, h, ARC[4:], 0.9, under, under + 1.3)
    pillar = lambda a, b, size, top: m.prism(h.ring((a, b), (a, b + size), (a + size, b + size), (a + size, b)), h.plaza - 1.0, top, SLATE, TILE)
    pillar(-5.2, 34.95, 0.95, under)
    pillar(-7.1, 43.05, 0.9, h.z(4) - 1.2)
    pillar(-7.25, 46.45, 1.5, high)
    for b in (43.1, 46.7):  # from the frame beams reach back to the house, on two heights
        for low, top in ((h.z(4) - 1.3, h.z(4) + 0.1), (h.z(2) + 2.0, h.z(2) + 3.0)):
            m.prism(h.ring((-6.2, b), (-6.2, b + 0.8), (0.1, b + 0.8), (0.1, b)), low, top, SLATE, TILE, bottom=True)
        pillar(-1.5, b, 0.8, h.z(4) - 1.2)
    _belly(m, h)
    if m.far:
        return
    f = h.face(ARC[1], ARC[2])
    K.write(m, "浩然", (*f.at(f.length / 2 - 0.25, 0.0), h.z(2) + 2.1), f.heading, 1.7, 0.07, "painted_metal", P.STEEL, "kai")
    s, line = 0.12, [h.face(p, q) for p, q in zip(ARC[1:4], ARC[2:5])]
    for word in "圖書資訊中心":  # the wall turns, and every letter with it
        s, at = s + 0.88, s + 0.44
        for f in line:
            if at <= f.length:
                break
            at -= f.length
        K.write(m, word, (*f.at(at, 0.03), h.z(2) + 0.4), f.heading, 0.92, 0.06, "painted_metal", P.STEEL, "kai")


def _along(m: Mesh, h: Frame, line, thick: float, low: float, high: float) -> None:
    """A curved beam or wall whose outer face follows a line of the house from north to south."""
    line = np.array(line, float)
    ahead = np.gradient(line, axis=0)
    inward = np.c_[ahead[:, 1], -ahead[:, 0]] / np.hypot(*ahead.T)[:, None]
    m.prism(h.ring(*line, *(line + inward * thick)[::-1]), low, high, SLATE, TILE, bottom=True)


def _belly(m: K.Campus, h: Frame) -> None:
    """The canopy over the way in: a trough of polished slabs with a rounded front, skylights in its top and dark lamps below."""
    (west, east, b0, b1), low, high = BELLY, h.z(2) - 0.02, h.z(2) + 1.5
    t = np.linspace(0, np.pi / 2, 7)
    profile = np.vstack([[(west, high)], np.c_[west + 2.15 - 2.15 * np.cos(t), low + 1.3 - 1.3 * np.sin(t)], [(east, low), (east, high)]])
    n, i = len(profile), np.arange(len(profile) - 1)
    rows = [[(*h.at(a, b), z) for a, z in profile] for b in (b0, b1)]
    m.add(np.concatenate(rows), np.concatenate([np.c_[i, i + 1, i + n + 1], np.c_[i, i + n + 1, i + n]]), "plaster", STONE)
    fan = np.array([[0, k, k + 1] for k in range(1, n - 1)])
    m.add(rows[0], fan[:, ::-1], "plaster", STONE)
    m.add(rows[1], fan, "plaster", STONE)
    K.lid(m, h.rect(west, east, b0, b1), high, "stone", STONE)
    if m.far:
        return
    seam = (0.165, 0.12, 0.09)
    for b in np.linspace(b0, b1, 4)[1:-1]:  # the joints between the slabs
        line = np.array([(*h.at(a, b), z) for a, z in profile[:-1]]) - (0.0, 0.0, 0.004)
        for p, q in zip(line, line[1:]):
            m.beam(p, q, 0.012, 0.012, "plaster", seam, solid=False)
    for a, z in (profile[1], profile[4], profile[7]):
        m.beam((*h.at(a, b0), z - 0.004), (*h.at(a, b1), z - 0.004), 0.012, 0.012, "plaster", seam, solid=False)
    K.lid(m, h.rect(-11.2, -4.0, b0 + 0.5, b1 - 0.5), high + 0.02, "glass", P.GLASS, solid=False)
    for a in np.linspace(-11.2, -4.0, 4):
        m.beam((*h.at(a, b0 + 0.5), high + 0.05), (*h.at(a, b1 - 0.5), high + 0.05), 0.28, 0.12, "concrete", STONE)
    for b in np.linspace(b0 + 0.5, b1 - 0.5, 5):
        m.beam((*h.at(-11.2, b), high + 0.05), (*h.at(-4.0, b), high + 0.05), 0.12, 0.12, "concrete", STONE)
    ahead = K.compass(h.at(0, 0), h.at(0, 1))
    for a, b in ((-8.1, 36.1), (-8.1, 38.4), (-8.1, 40.7), (-6.0, 38.4), (-6.0, 40.9)):
        m.lathe((*h.at(a, b), low - 0.55), [(0.17, 0), (0.17, 0.55)], "painted_metal", P.DARK, segments=10, solid=False)
        K.downlight(m, h.at(a, b), low - 0.55, ahead)


def _bay(m: K.Campus, h: Frame) -> None:
    """The curved reading room in the east: single windows in two rows, large ones with small panes at its northern end."""
    for k, (p, q) in enumerate(zip(BAY[:-1], BAY[1:])):
        long = float(np.hypot(q[0] - p[0], q[1] - p[1]))
        one = [(0.25, long - 0.25)] if k else ()
        _wall(m, h, p, q, 1, 1, None, one, sill=0.9, head=1.4)
        if k < 9:
            _wall(m, h, p, q, 0, 1, h.garden - 1.0, one, sill=1.7, head=0.8)
        else:
            _wall(m, h, p, q, 0, 1, h.garden - 1.0, [(0.05, long - 0.05)] if k in (10, 11, 13, 14) else (), sill=0.7, head=0.8)
        f = h.face(p, q)
        f.box(m, 0.0, f.length, -0.3, 0.0, h.z(2), h.z(2) + 1.3, SLATE, TILE)
    K.lid(m, Polygon(h.ring(*BAY)), h.z(2) + 0.02, "concrete", ROOF)


def _hall(m: K.Campus, h: Frame, rooms: dict) -> None:
    """The open hall under the northern half: one walks from the plaza through the house, and down broad stairs into the garden."""
    low = rooms[2].union(h.rect(LOW[2], WIDE, 66.7, LONG))
    K.lid(m, rooms[3].difference(low), h.z(3) - UNDER, "plaster", SOFFIT, up=False)
    foot, tread = UPPER_STAIRS
    count = round((h.lawn - h.floor) / 0.164)
    top = foot - count * tread
    m.prism(h.ring((-0.6, 0.6), (-0.6, 26.75), (top, 26.75), (top, 0.6)), h.lawn - 1.2, h.lawn, "squares", PAVING)
    m.prism(h.ring((foot - 0.1, 0.3), (foot - 0.1, 26.75), (52.4, 26.75), (52.4, 0.3)), h.garden - 1.0, h.floor, "squares", PAVING)
    for k in range(count):
        high = h.lawn - (k + 1) * (h.lawn - h.floor) / count
        m.prism(h.ring((top + k * tread, 6.9), (top + k * tread, 26.75), (top + (k + 1) * tread, 26.75), (top + (k + 1) * tread, 6.9)), h.floor - 0.6, high + (h.lawn - h.floor) / count, "squares", PAVING)
    for k in range(5):
        m.prism(h.ring((52.3, 6.9), (52.3, 26.75), (52.75 + 0.36 * k, 26.75), (52.75 + 0.36 * k, 6.9)), h.garden - 0.6, h.floor - 0.16 * k, "squares", PAVING)
    for a in (1.5, 14.0, 27.0, 36.5, 52.6):
        for b in (9.9, 18.0, 25.1) if a > 50 else (10.7, 18.9):
            foot_, base = (h.lawn if a < top else h.garden) - 1.0, h.lawn if a < top else h.floor
            m.lathe((*h.at(a, b), foot_), [(0.75, 0), (0.75, h.z(3) - UNDER - foot_)], SLATE, TILE, segments=18)
            if not m.far:
                m.lathe((*h.at(a, b), foot_), [(0.95, 0), (0.95, base + 0.12 - foot_), (0.75, base + 0.12 - foot_)], "concrete", P.PALE, segments=18, solid=False)
    if not m.far:
        for a, b in ((6, 14.5), (20, 14.5), (32, 14.5), (47, 13.5), (47, 21.5), (20, 4), (32, 4)):
            K.downlight(m, h.at(a, b), h.z(3) - UNDER, 0.0)


def _window(m: K.Campus, h: Frame) -> None:
    """The large square window over four storeys: a grid of white steel deep in a frame of tile, its lower corners rounded."""
    b0, b1, deep = WINDOW
    low, high, a = h.z(4) + 0.6, h.z(STOREYS) - 1.45, WIDE - deep
    f = h.face((a, b1), (a, b0))
    for level in range(4, STOREYS):
        z = h.z(level)
        K.windows(m, f.a, f.at(f.length), [(s + 0.1, s + f.length / 4 - 0.1, max(low, z + 0.05), min(high, z + STOREY - 0.05)) for s in np.arange(4) * f.length / 4], THIN)
    f.trim(m, 0.0, f.length, -THIN, low, high, P.DARK, "glass")
    front = h.face((WIDE, b1 + 1.0), (WIDE, b0 - 1.0))
    for s0, s1 in ((0.0, 1.0), (front.length - 1.0, front.length)):
        front.box(m, s0, s1, -deep, 0.0, h.z(4) - UNDER, h.z(STOREYS) + 0.3, SLATE, TILE)
    front.box(m, 1.0, front.length - 1.0, -deep - 0.1, 0.0, h.z(4) - UNDER, low, SLATE, TILE)
    front.box(m, 1.0, front.length - 1.0, -deep - 0.1, 0.0, high, h.z(STOREYS) + 0.3, SLATE, TILE)
    if m.far:
        return
    wide, tall = f.length / 4, (high - low) / 5
    for i in range(13):
        s, bar = f.length * i / 12, 0.17 if i % 3 == 0 else 0.035
        f.box(m, max(s - bar, 0), min(s + bar, f.length), -THIN + 0.01, -THIN + (0.16 if i % 3 == 0 else 0.07), low, high, "painted_metal", P.WHITE, solid=False)
    for i in range(16):
        z, bar = low + tall * i / 3, 0.15 if i % 3 == 0 else 0.035
        f.box(m, 0.0, f.length, -THIN + 0.01, -THIN + (0.15 if i % 3 == 0 else 0.06), max(z - bar, low), min(z + bar, high), "painted_metal", P.WHITE, solid=False)
    t = np.linspace(0, np.pi / 2, 9)
    for x, turn in ((0.0, 1), (f.length, -1)):
        r = min(wide, tall)
        corner = Polygon([(x, low), *zip(x + turn * r * (1 - np.sin(t)), low + r * (1 - np.cos(t)))])
        ring = corner.difference(Polygon([(x, low), *zip(x + turn * (r - 0.25) * (1 - np.sin(t)), low + (r - 0.25) * (1 - np.cos(t)))]))
        K.plate(m, f.a, f.at(f.length), ring, -THIN + 0.2, -THIN + 0.02, "painted_metal", P.WHITE, solid=False)


# ---------------------------------------------------------------- roof

def _crown(m: K.Campus, h: Frame, rooms: dict) -> None:
    """The open frame around the top storey, which stands back behind a terrace with plants. The roof reaches over it as beams."""
    top = h.z(STOREYS)
    beam, high = top - 1.45, top + 0.3
    K.lid(m, rooms[7], top, "concrete", ROOF)
    K.lid(m, rooms[4].difference(rooms[7]), h.z(7) + 0.03, "concrete", ROOF)
    for a, b in zip(rooms[7].exterior.coords[:-1], rooms[7].exterior.coords[1:]):
        a, b = np.array(a[:2]), np.array(b[:2])
        middle, long = (a + b) / 2, float(np.hypot(*(b - a)))
        if long < 0.5 or rooms[4].exterior.distance(K.Point(middle)) < 0.2:
            continue  # in one plane with the front below
        out = K.outward(K.compass(a, b))
        if rooms[4].contains(K.Point(middle + out * 0.5)):
            K.facade(m, a, b, h.z(7), h.z(7), 1, STOREY, TILE, "mosaic", K.FRAME_GREY, axes=_spans(long, 3.85, 0.4), blank=long <= 5, sill=0.15, head=1.0, depth=THIN, parapet=0.3, pipes=False, corner=0.1)
    runs = [((0, 0), (0, STEP[1])), ((13.0, LONG), (37.0, LONG)), ((WIDE, 66.7), (WIDE, 35.7)), ((WIDE, 19.9), (WIDE, 0)), ((WIDE, 0), (47.8, 0)), ((39.1, 0), (15.1, 0)), ((6.4, 0), (0, 0))]
    for p, q in runs:
        f = h.face(p, q)
        f.box(m, 0.0, f.length, -0.45, 0.0, beam, high, SLATE, TILE)
        bays = max(1, round(f.length / 7.7))
        for k in range(2 * bays + 1):
            s = min(max(k * f.length / (2 * bays), 0.5), f.length - 0.5)
            if k % 2 == 0:
                f.box(m, s - 0.5, s + 0.5, -0.8, -0.02, h.z(7) + SILL, beam, SLATE, TILE)
            f.box(m, s - 0.2, s + 0.2, -CROWN, -0.45, top - 0.9, high - 0.02, SLATE, TILE)
        if not m.far:
            f.rail(m, 0.6, f.length - 0.6, -0.35, h.z(7) + SILL, 0.3, 3.85)
    # The plain parts of the front end in a low edge.
    for p, q in (((0, STEP[1]), STEP), (STEP, (STEP[0], LONG)), ((STEP[0], LONG), (13.0, LONG)), ((37.0, LONG), (WIDE, LONG)), ((WIDE, LONG), (WIDE, 66.7)), ((47.8, 0), (39.1, 0)), ((15.1, 0), (6.4, 0))):
        f = h.face(p, q)
        f.box(m, 0.0, f.length, -0.3, 0.0, top, high, SLATE, TILE)
    if not m.far:
        ring = rooms[7].buffer(-0.4, join_style="mitre")
        K.rail(m, np.asarray(ring.exterior.coords)[:, :2], top, 1.0)


def _roof(m: K.Campus, h: Frame) -> None:
    """Four vaults that take light from the north, the sloping glass behind the large window, the lifts, the cooling towers and their pipes."""
    top = h.z(STOREYS)
    a0, a1, wide, tall, curb = 17.0, 33.1, 6.7, 3.3, 0.7
    t = np.linspace(0, np.pi / 2, 8)
    for k in range(4):
        north = 10.3 + 7.95 * k
        arc = [(north + wide * np.sin(v), top + curb + tall * np.cos(v)) for v in t]  # upright in the north, round towards the south
        rows = [[(*h.at(a, b), z) for b, z in arc] for a in (a0, a1)]
        n, i = len(arc), np.arange(len(arc) - 1)
        m.add(np.concatenate(rows), np.concatenate([np.c_[i, i + 1, i + n + 1], np.c_[i, i + n + 1, i + n]]), "concrete", (0.36, 0.29, 0.245))
        m.prism(h.ring((a0, north), (a0, north + wide), (a1, north + wide), (a1, north)), top, top + curb, "concrete", STONE)
        f = h.face((a1, north), (a0, north))
        f.trim(m, 0.0, f.length, 0.0, top + curb, top + curb + tall, P.GLASS, "glass")
        for a, row in zip((a0, a1), rows):  # both ends: glass, and a rim of concrete along the curve
            foot = [(*h.at(a, north), top + curb)]
            fan = np.array([[0, j, j + 1] for j in range(1, n)])
            m.add(foot + row, fan if a == a1 else fan[:, ::-1], "glass", P.GLASS, solid=False)
            if not m.far:
                for p, q in zip(row[:-1], row[1:]):
                    m.beam(p, q, 0.5, 0.45, "concrete", STONE, solid=False)
                m.beam((*h.at(a, north), top + curb), (*h.at(a, north), top + curb + tall), 0.5, 0.45, "concrete", STONE, solid=False)
                for s in (0.33, 0.66):
                    m.beam((*h.at(a, north + wide * s), top + curb), (*h.at(a, north + wide * s), top + curb + tall * np.sqrt(1 - s * s)), 0.07, 0.07, "painted_metal", P.STEEL, solid=False)
        if not m.far:
            for s in np.linspace(0, f.length, 11):
                f.trim(m, max(s - 0.05, 0), min(s + 0.05, f.length), 0.03, top + curb, top + curb + tall, P.STEEL)
            f.trim(m, 0.0, f.length, 0.03, top + curb + tall * 0.5, top + curb + tall * 0.5 + 0.08, P.STEEL)
            f.box(m, 0.0, f.length, -0.2, 0.25, top + curb + tall - 0.1, top + curb + tall + 0.25, "concrete", STONE)
    b0, b1, deep = WINDOW
    slope = [(*h.at(47.6, b1), top + 0.3), (*h.at(52.6, b1), top + 1.7), (*h.at(52.6, b0), top + 1.7), (*h.at(47.6, b0), top + 0.3)]
    m.quad(slope[0], slope[1], slope[2], slope[3], "glass", P.GLASS)
    m.prism(h.ring((47.6, b0), (47.6, b1), (52.6, b1), (52.6, b0)), top, top + 0.3, "concrete", P.PALE)
    m.quad((*h.at(52.6, b1), top + 0.3), (*h.at(52.6, b0), top + 0.3), slope[2], slope[1], "concrete", P.PALE)
    for b, turn in ((b0, 1), (b1, -1)):
        side = [(*h.at(47.6, b), top + 0.3), (*h.at(52.6, b), top + 0.3), (*h.at(52.6, b), top + 1.7)]
        m.add(side, [[0, 1, 2][::-turn]], "concrete", P.PALE)
    m.prism(h.ring((37.2, 59.0), (37.2, 72.5), (47.6, 72.5), (47.6, 59.0)), top, top + 3.6, SLATE, TILE, top="concrete", top_colour=P.ROOF)
    if m.far:
        return
    screen = h.face((36.6, 59.4), (14.5, 59.4))
    screen.box(m, 0.0, screen.length, -0.15, 0.0, top, top + 2.6, "painted_metal", (0.22, 0.215, 0.20))
    north = h.face((WIDE, 0), (0, 0))
    for a in (18.0, 26.3):
        P.cooling(m, north, WIDE - a - 3.9, -61.0, top, 2.6)
    for k in range(3):
        a, z = 9.6 + 0.42 * k, top + 0.45
        K.tube(m, [(*h.at(a, 8.0), z), (*h.at(a, 60.5 + 0.4 * k), z), (*h.at(18.0, 60.5 + 0.4 * k), z)], 0.17, "painted_metal", (0.10, 0.27, 0.50), solid=False)
    for b in np.arange(9.0, 60.0, 5.0):
        m.prism(h.ring((9.3, b), (9.3, b + 0.2), (10.8, b + 0.2), (10.8, b)), top, top + 0.28, "concrete", P.PALE, solid=False)


def _annex(m: K.Campus, h: Frame) -> None:
    """The low house in the south. On its flat roof a long shed: round towards the north, upright glass under a band of tile towards the south."""
    east, south = ANNEX
    west = LOW[0]
    _wall(m, h, (west, LONG), (west, south), 1, 1, h.plaza - 1.0, _spans(south - LONG, 5.0, 0.7), sill=0.4, head=0.9)
    _wall(m, h, (west, south), (east, south), 0, 2, h.garden - 1.0, _spans(east - west, 4.3, 0.7), sill=0.4, head=0.9)
    _wall(m, h, (east, south), (east, LONG), 0, 2, h.garden - 1.0, _spans(south - LONG, 3.8, 0.7))
    top = h.z(2)
    K.lid(m, h.rect(west, east, LONG, south), top, "tiles", (0.30, 0.17, 0.12))
    for p, q in (((west, LONG), (west, south)), ((west, south), (east, south)), ((east, south), (east, LONG))):
        f = h.face(p, q)
        f.box(m, 0.0, f.length, -0.25, 0.0, top, top + 1.1, SLATE, TILE)
    a0, a1, b0, b1, high = 4.0, 37.0, 85.6, 92.6, top + 3.0
    t = np.linspace(0, np.pi / 2, 9)
    arc = [(b0 + (b1 - b0) * 0.62 * (1 - np.cos(v)), top + (high - top) * np.sin(v)) for v in t] + [(b1, high)]
    rows = [[(*h.at(a, b), z) for b, z in arc] for a in (a0, a1)]
    n, i = len(arc), np.arange(len(arc) - 1)
    m.add(np.concatenate(rows), np.concatenate([np.c_[i, i + n + 1, i + 1], np.c_[i, i + n, i + n + 1]]), SLATE, TILE)
    fan = np.array([[0, k, k + 1] for k in range(1, n)])
    for a, row in zip((a0, a1), rows):
        m.add([(*h.at(a, b1), top), *row], fan if a == a0 else fan[:, ::-1], SLATE, TILE)
    f = h.face((a0, b1), (a1, b1))
    f.box(m, 0.0, f.length, -0.3, 0.0, high - 1.1, high, SLATE, TILE)
    f.box(m, 0.0, f.length, -0.3, 0.0, top, top + 0.5, SLATE, TILE)
    f.trim(m, 0.0, f.length, -0.22, top + 0.5, high - 1.1, P.GLASS, "glass")
    if not m.far:
        for s in np.linspace(0.0, f.length, 23):
            f.box(m, max(s - 0.04, 0), min(s + 0.04, f.length), -0.2, -0.1, top + 0.5, high - 1.1, "painted_metal", K.FRAME_GREY, solid=False)


def _pergolas(m: K.Campus, h: Frame, ground) -> None:
    """Frames of white concrete: over the bicycles in the west, along the southern side, down the eastern one, and an open cage in the corner."""
    foot = lambda a, b: float(ground(*h.at(a, b))) - 0.6

    def frame(lines, places, top: float, thick: float, along_b: bool, slats: float = 0.0):
        """Two or more rows of posts at lines, with posts at places, beams over them, and thin slats between."""
        at = (lambda u, v: (u, v)) if along_b else (lambda u, v: (v, u))
        half = thick / 2
        for u in lines:
            m.prism(h.ring(at(u - half, places[0] - half), at(u - half, places[-1] + half), at(u + half, places[-1] + half), at(u + half, places[0] - half)), top - thick * 1.3, top, "mosaic", P.CREAM, bottom=True)
            for v in places:
                m.prism(h.ring(at(u - half, v - half), at(u - half, v + half), at(u + half, v + half), at(u + half, v - half)), foot(*at(u, v)), top - thick * 1.3, "mosaic", P.CREAM)
        for v in places:
            m.prism(h.ring(at(lines[0], v - half), at(lines[0], v + half), at(lines[-1], v + half), at(lines[-1], v - half)), top - thick * 1.3, top - 0.02, "mosaic", P.CREAM, bottom=True)
        if slats and not m.far:
            for v in np.arange(places[0] + slats, places[-1], slats):
                m.beam((*h.at(*at(lines[0], v)), top + 0.06), (*h.at(*at(lines[-1], v)), top + 0.06), 0.09, 0.14, "wood", (0.05, 0.036, 0.027), solid=False)

    top, gallery = h.walk + 3.8, h.walk - 2.31
    frame((-6.4, -0.6), np.linspace(48.6, 72.0, 8), h.walk + 3.4, 0.45, True, 0.65)
    frame((-6.4, -0.6), np.linspace(75.3, 98.4, 8), top, 0.45, True, 0.65)
    frame((95.0, 98.4), np.linspace(3.9, 40.4, 9), top, 0.45, False, 1.1)
    frame((49.0, 52.2), np.linspace(79.5, 91.0, 5), gallery + 3.0, 0.4, True, 0.9)
    for z in (top, h.walk - 0.02):
        frame((45.0, 49.4, 53.8), np.linspace(95.0, 108.6, 4), z, 0.4, True)
    # Under the posts one walks at the level of the main floor around the house, to the stairs in the cage and by these into the garden.
    m.prism(h.ring((-6.8, 62.0), (-6.8, 98.8), (2.4, 98.8), (2.4, 62.0)), h.walk - 0.5, h.walk, "squares", PAVING)
    m.prism(h.ring((2.3, 94.9), (2.3, 98.5), (53.6, 98.5), (53.6, 94.9)), h.walk - 0.9, h.walk + 0.002, "squares", PAVING, bottom=True)
    count = 14
    rise = (h.walk - h.garden) / (2 * count)
    for k in range(count):  # one flight south, a landing, one flight back
        for a, b, z in ((49.6, 98.5 + 0.3 * k, h.walk - rise * (k + 1)), (45.3, 102.7 - 0.3 * (k + 1), h.walk - rise * (count + k + 1))):
            m.prism(h.ring((a, b), (a, b + 0.32), (a + 3.9, b + 0.32), (a + 3.9, b)), z - 0.25, z + 0.001, "squares", PAVING, bottom=True)
    middle = h.walk - rise * count
    m.prism(h.ring((45.2, 102.65), (45.2, 104.6), (53.6, 104.6), (53.6, 102.65)), middle - 0.25, middle, "squares", PAVING, bottom=True)
    for k in range(count):  # and north, down to the gallery along the garden
        z = h.walk - 0.165 * (k + 1)
        m.prism(h.ring((49.2, 94.9 - 0.3 * (k + 1)), (49.2, 94.92 - 0.3 * k), (52.0, 94.92 - 0.3 * k), (52.0, 94.9 - 0.3 * (k + 1))), z - 0.25, z, "squares", PAVING, bottom=True)
    m.prism(h.ring((49.0, 78.6), (49.0, 90.75), (52.2, 90.75), (52.2, 78.6)), gallery - 0.3, gallery + 0.001, "squares", PAVING, bottom=True)
    if m.far:
        return
    rails = [((2.4, 98.45), (49.4, 98.45), h.walk, h.walk), ((45.7, 94.95), (49.1, 94.95), h.walk, h.walk), ((52.1, 94.95), (53.6, 94.95), h.walk, h.walk), ((53.55, 94.95), (53.55, 98.5), h.walk, h.walk),
             ((49.0, 78.7), (52.2, 78.7), gallery, gallery), ((52.1, 78.7), (52.1, 90.7), gallery, gallery), ((49.1, 78.7), (49.1, 90.7), gallery, gallery)]
    rails += [((a, 94.9), (a, 90.7), h.walk, gallery) for a in (49.1, 52.1)] + [((a, 98.5), (a, 102.7), h.walk, middle) for a in (49.5, 53.6)] + [((a, 98.5), (a, 102.7), h.garden, middle) for a in (45.2, 49.3)]
    rails += [((45.2, 104.6), (53.6, 104.6), middle, middle), ((53.6, 102.7), (53.6, 104.6), middle, middle), ((45.2, 102.7), (45.2, 104.6), middle, middle)]
    for p, q, z0, z1 in rails:
        p, q = h.at(*p), h.at(*q)
        for up in (0.2, 0.42, 0.64, 0.86, 1.08):
            m.beam((*p, z0 + up), (*q, z1 + up), 0.05, 0.05, "painted_metal", P.WHITE, solid=up == 1.08)
        for s in np.linspace(0, 1, max(2, round(float(np.hypot(*(q - p))) / 1.5) + 1)):
            at, z = p + (q - p) * s, z0 + (z1 - z0) * s
            m.beam((*at, z), (*at, z + 1.08), 0.05, 0.05, "painted_metal", P.WHITE, solid=False)


def _canopy(m: K.Campus, h: Frame, ground) -> None:
    """The glazed barrel over the way in from the north."""
    a0, a1, low, high = 18.1, 28.5, h.floor + 4.5, h.floor + 9.8
    t, middle, half = np.linspace(0, np.pi, 11), (a0 + a1) / 2, (a1 - a0) / 2
    arc = [(middle - half * np.cos(v), low + (high - low) * np.sin(v)) for v in t]
    rows = [[(*h.at(a, b), z) for a, z in arc] for b in (0.4, -7.8)]
    n, i = len(arc), np.arange(len(arc) - 1)
    m.add(np.concatenate(rows), np.concatenate([np.c_[i, i + 1, i + n + 1], np.c_[i, i + n + 1, i + n], np.c_[i, i + n + 1, i + 1], np.c_[i, i + n, i + n + 1]]), "glass", P.GLASS, solid=False)
    for a in (a0, a1):
        foot = min(float(ground(*h.at(a, b))) for b in (0.0, -4.0, -7.8)) - 0.6
        m.prism(h.ring((a - 0.2, -7.8), (a - 0.2, 0.4), (a + 0.2, 0.4), (a + 0.2, -7.8)), foot, low, SLATE, TILE)
    if m.far:
        return
    for b in np.linspace(0.4, -7.8, 6):
        line = [(*h.at(a, b), z) for a, z in arc]
        for p, q in zip(line[:-1], line[1:]):
            m.beam(p, q, 0.16, 0.16, "painted_metal", P.PALE, solid=False)
    for p, q in zip(*rows):
        m.beam(p, q, 0.09, 0.09, "painted_metal", P.PALE, solid=False)


def _terrace(m: K.Campus, h: Frame) -> None:
    """The paved terrace before the main door, with shallow steps along its curved edge: three down to the plaza, ten down to the lawn."""
    top = h.z(1) - 0.02
    edge = box(-14.5, 27.0, 2.3, 62.0)
    edge = edge.buffer(-6.0).buffer(6.0, quad_segs=6).union(box(-8.0, 27.0, 2.3, 62.0)).union(box(-14.5, 40.0, 2.3, 62.0))
    keep = box(-30.0, 10.0, 2.3, 62.0).difference(box(-0.5, 0.0, 3.0, 27.3))
    for k in range(11):
        ring = edge.buffer(0.36 * k, quad_segs=5).intersection(keep)
        z = top - 0.152 * k
        m.prism(h.ring(*np.asarray(ring.exterior.coords)[:-1, :2]), z - 0.4, z, "squares", PAVING)
    if m.far:
        return
    for a in (-1.6, -4.2):  # hand rails down the northern steps
        line = [(*h.at(a, 27.6), top), (*h.at(a, 27.0), top), (*h.at(a, 23.4), top - 1.5), (*h.at(a, 22.7), top - 1.5)]
        for up in (0.45, 0.85):
            K.tube(m, [(x, y, z + up) for x, y, z in line], 0.03, "painted_metal", P.WHITE, solid=False)
        for x, y, z in line:
            m.lathe((x, y, z - 0.1), [(0.03, 0), (0.03, 0.95)], "painted_metal", P.WHITE, segments=6, solid=False)
