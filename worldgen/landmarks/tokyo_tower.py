"""Tokyo Tower: a riveted steel lattice of 333 m, built bar by bar.

Heights count from the foot of the tower, which lies 18 m above sea level. Positions in
this file are (u, v, h): u and v run along the faces of the tower, which are turned 35.2
degrees from north. Every side is the same, so one side is built and turned four times.
"""

from __future__ import annotations

import numpy as np

from ..mesh import Mesh

NAME = "東京鐵塔"
POSITION = (35.65858, 139.74543)
SWITCH = 650.0
SOURCES = [
    {"source": "Wikipedia 日本語版「東京タワー」", "license": "CC BY-SA 4.0", "credit": "Wikipedia contributors", "url": "https://ja.wikipedia.org/wiki/東京タワー"},
    {"source": "Wikipedia \"Tokyo Tower\"", "license": "CC BY-SA 4.0", "credit": "Wikipedia contributors", "url": "https://en.wikipedia.org/wiki/Tokyo_Tower"},
    {"source": "OpenStreetMap relation 4247312 and its parts", "license": "ODbL 1.0", "credit": "OpenStreetMap contributors", "url": "https://www.openstreetmap.org/relation/4247312"},
    {"source": "Tokyo Tower-20091017-RM-102813.jpg (measured, no pixels used)", "license": "CC BY-SA 4.0", "credit": "Reinhold Möller", "url": "https://commons.wikimedia.org/wiki/File:Tokyo_Tower-20091017-RM-102813.jpg"},
    {"source": "Views from Azabudai Hills Mori JP Tower (measured, no pixels used)", "license": "CC0", "credit": "Syced", "url": "https://commons.wikimedia.org/wiki/Category:Views_from_Azabudai_Hills_Mori_JP_Tower"},
]

HEIGHT = 332.6
LEG_SPACING = 88.0
CENTRE = np.array([1.7, 1.2])       # metres east and north of POSITION
FACE = np.radians(35.2)             # compass direction of the u axis
FOOTING = 7.0
ROOF = 20.5                         # FootTown
LOWER_FLOOR, DECK_FLOOR = 120.5, 125.0
DECK = (119.5, 130.0)
TOP_FLOOR = 223.55
DRUM = (237.6, 249.8)

# Half the width of a side, measured at the outer edge of the corner columns.
PROFILE = np.array([(7, 45.1), (14, 40.3), (20, 36.5), (27, 32.4), (34, 28.6), (41, 25.2), (53, 20.7), (66, 16.9), (77, 15.0), (88, 13.4), (97, 12.2), (106, 11.1),
                    (120, 9.9), (130, 9.2), (141, 8.45), (151.8, 7.9), (161.5, 7.45), (172, 6.8), (182, 6.15), (190.5, 5.65), (199.2, 5.2), (207.7, 4.7), (216.8, 4.2), (226, 3.8), (252, 3.0)])
LEG_LEVELS = (7.0, 9.2, 14.5, 20.5, 27.0, 34.0, 41.0)
LEVELS = (41.0, 53.0, 66.0, 77.0, 88.0, 97.0, 106.0)
UPPER_LEVELS = (130.0, 141.0, 151.8, 161.5, 172.0, 182.0, 190.5, 199.2, 207.7, 216.8)
# Seven equal bands above the Main Deck, orange first and last, by the aviation rules of 1986.
BANDS = DECK[1] + (HEIGHT - DECK[1]) / 7 * np.arange(8)

ORANGE, WHITE = (0.42, 0.034, 0.012), (0.52, 0.52, 0.5)
DEEP, GREY, DARK = (0.2, 0.022, 0.011), (0.24, 0.245, 0.25), (0.04, 0.042, 0.045)
CONCRETE, WALL, PANE = (0.27, 0.27, 0.255), (0.02, 0.0125, 0.014), (0.03, 0.04, 0.047)
AXES = np.array([[np.sin(FACE), np.cos(FACE)], [np.cos(FACE), -np.sin(FACE)]])

FOOT_TOWN = np.array([(45.6, -1.4), (-17.8, 41.0), (-43.8, 3.3), (1.9, -27.7), (0.0, -30.5), (1.2, -34.9), (16.4, -44.6)])     # from the map, metres from POSITION
LIFT = np.array([(11.1, 3.0), (4.9, 7.0), (-2.6, -4.3), (3.5, -8.5)])
STAIRS = np.array([(4.9, 7.0), (-0.5, 10.6), (-8.0, -0.8), (-2.6, -4.3)])

_middle: list = [None]


def half(h):
    return np.interp(h, PROFILE[:, 0], PROFILE[:, 1])


def inner(h):
    """The inner columns of a leg run straight from the footing to a quarter of the beam above the arch."""
    return np.interp(h, (FOOTING, 41.0), (40.1, half(41.0) / 2))


def colour_at(h: float) -> tuple:
    """Orange up to the Main Deck, then seven bands."""
    return ORANGE if h < BANDS[0] or int(np.searchsorted(BANDS[1:-1], h, "right")) % 2 == 0 else WHITE


def turned(points, turns: int) -> np.ndarray:
    p = np.array(points, float)
    for _ in range(turns % 4):
        p = np.stack([-p[..., 1], p[..., 0], p[..., 2]], -1)
    return p


class Builder:
    """Collects bars in tower coordinates and writes them to the mesh in one go."""

    def __init__(self, mesh: Mesh, origin):
        self.mesh, self.origin, self.bars = mesh, np.asarray(origin, float), {}

    def place(self, points) -> np.ndarray:
        """Tower coordinates to metres of the scene."""
        p = np.asarray(points, float)
        return np.concatenate([p[..., :2] @ AXES + self.origin[:2], p[..., 2:] + self.origin[2]], -1)

    def bar(self, a, b, width: float, depth: float | None = None, normal=(0, 1, 0), colour=None, solid=False, surface="floodlit", caps=False) -> None:
        """A straight bar. depth is measured along normal. Without a colour it is painted in the bands of its height."""
        a, b = np.asarray(a, float), np.asarray(b, float)
        depth = width if depth is None else depth
        if colour is not None:
            self.bars.setdefault((surface, colour, solid, caps), []).append((a, b, width, depth, normal))
            return
        low, high = min(a[2], b[2]), max(a[2], b[2])
        cuts = [low] + [h for h in BANDS[1:-1] if low + 0.05 < h < high - 0.05] + [high]
        for bottom, top in zip(cuts, cuts[1:]) if len(cuts) > 2 else [(None, None)]:
            p, q = (a, b) if bottom is None else (a + (b - a) * (bottom - a[2]) / (b[2] - a[2]), a + (b - a) * (top - a[2]) / (b[2] - a[2]))
            self.bars.setdefault((surface, colour_at((p[2] + q[2]) / 2), solid, caps), []).append((p, q, width, depth, normal))

    def laced(self, a, b, width: float, depth: float, normal=(0, 1, 0), step: float = 1.0, colour=None, solid=False) -> None:
        """A riveted member: two plates held apart by a zigzag of flat bars on both sides."""
        a, b, n = np.asarray(a, float), np.asarray(b, float), np.asarray(normal, float)
        along = b - a
        length = np.linalg.norm(along)
        along /= length
        n = n - along * (n @ along)
        n /= np.linalg.norm(n)
        side = np.cross(n, along)
        for s in (-1, 1):
            self.bar(a + n * s * depth / 2, b + n * s * depth / 2, width, 0.09, n, colour, solid)
        count = max(2, int(round(length / (depth * step))))
        for s in (-1, 1):
            edge = side * s * (width / 2 - 0.05)
            for i in range(count):
                flip = 1 if i % 2 else -1
                p, q = a + along * length * i / count + edge - n * flip * depth / 2, a + along * length * (i + 1) / count + edge + n * flip * depth / 2
                self.bar(p, q, 0.11, 0.04, side, colour)

    def flush(self) -> None:
        sides = np.array([[0, 1, 5], [0, 5, 4], [1, 2, 6], [1, 6, 5], [2, 3, 7], [2, 7, 6], [3, 0, 4], [3, 4, 7]])
        ends = np.array([[3, 2, 1], [3, 1, 0], [4, 5, 6], [4, 6, 7]])
        for (surface, colour, solid, caps), bars in self.bars.items():
            a, b, normal = (np.array([bar[i] for bar in bars], float) for i in (0, 1, 4))
            width, depth = (np.array([bar[i] for bar in bars], float)[:, None] for i in (2, 3))
            along = b - a
            along /= np.linalg.norm(along, axis=1, keepdims=True)
            normal = normal - along * (normal * along).sum(1, keepdims=True)
            weak = np.linalg.norm(normal, axis=1) < 1e-3
            normal[weak] = np.cross(along[weak], (0.31, 0.95, 0.05))
            normal /= np.linalg.norm(normal, axis=1, keepdims=True)
            side = np.cross(normal, along)
            corner = [side * sx * width / 2 + normal * sy * depth / 2 for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
            v = np.stack([a + c for c in corner] + [b + c for c in corner], 1)
            pattern = np.concatenate([sides, ends]) if caps else sides
            # The axes of the tower are mirrored against the scene, which turns every triangle around.
            faces = (np.arange(len(v))[:, None, None] * 8 + pattern[None]).reshape(-1, 3)[:, ::-1]
            self.mesh.add(self.place(v.reshape(-1, 3)), faces, surface, colour, solid=solid)
        self.bars = {}

    def panel(self, corners, surface, colour, **options) -> None:
        """A flat outline seen from both sides."""
        p = self.place(corners)
        fan = np.array([[0, i, i + 1] for i in range(1, len(p) - 1)])
        self.mesh.add(p, np.concatenate([fan, fan[:, ::-1]]), surface, colour, **options)

    def ring(self, points) -> np.ndarray:
        return self.place(np.c_[np.asarray(points, float), np.zeros(len(points))])[:, :2]

    def prism(self, points, low, high, surface, colour, **options) -> None:
        holes = [self.ring(hole) for hole in options.pop("holes", ())]
        self.mesh.prism(self.ring(points), self.origin[2] + low, self.origin[2] + high, surface, colour, holes=holes, **options)

    def lathe(self, profile, surface, colour, **options) -> None:
        self.mesh.lathe((*self.origin[:2], self.origin[2]), profile, surface, colour, **options)

    def rail(self, a, b, colour=None, solid=False, height=1.1) -> None:
        """A handrail with posts, both ends given at floor level."""
        a, b, up = np.asarray(a, float), np.asarray(b, float), np.array([0, 0, height])
        for share in (1.0, 0.5):
            self.bar(a + up * share, b + up * share, 0.06, colour=colour, solid=solid)
        count = max(1, int(np.linalg.norm(b - a) / 2.2))
        for i in range(count + 1):
            p = a + (b - a) * i / count
            self.bar(p, p + up, 0.05, colour=colour)

    def dish(self, at, facing: float, size: float, colour=GREY) -> None:
        """A microwave antenna: a shallow bowl that looks along the compass direction facing (tower axes)."""
        n = np.array([np.cos(facing), np.sin(facing), 0.0])
        s = np.array([-n[1], n[0], 0.0])
        angle = np.linspace(0, 2 * np.pi, 13)[:-1]
        rim = np.cos(angle)[:, None] * s + np.sin(angle)[:, None] * np.array([0, 0, 1.0])
        rows = [np.asarray(at) + rim * size / 2 * r + n * d * size for r, d in ((0.18, -0.32), (0.75, -0.16), (1.0, 0.0), (1.0, 0.12), (0.0, 0.16))]
        v, i, j = np.concatenate(rows), np.arange(12), np.roll(np.arange(12), -1)
        faces = np.concatenate([np.concatenate([np.c_[i, j, j + 12], np.c_[i, j + 12, i + 12]]) + 12 * k for k in range(4)])
        self.mesh.add(self.place(v), faces[:, ::-1], "painted_metal", colour, solid=False)


def _middle_of(frame) -> np.ndarray:
    return np.array(frame.to_local(*POSITION)) + CENTRE


def _floor(ground, middle) -> float:
    return float(ground(*middle))


def site(frame, ground, features) -> list[dict]:
    """The map gives no hint of the place to replaces(), so remember it here. The ground needs one level floor under FootTown."""
    _middle[0] = _middle_of(frame)
    ring = FOOT_TOWN + _middle[0] - CENTRE
    return [{"ring": ring.tolist(), "height": _floor(ground, _middle[0]), "fade": 0.0}]


def replaces(feature: dict) -> bool:
    """Everything mapped between the footings: FootTown, the decks and the lattice drawn as roofs."""
    if feature["kind"] not in ("building", "building:part", "man_made") or feature.get("shape") == "line":
        return False
    if "東京タワー" in feature["tags"].get("name", "") and feature["kind"] != "building:part":
        return True
    if _middle[0] is None:
        return False
    p = np.asarray(feature["points"], float).reshape(-1, 2)
    u, v = ((p.min(0) + p.max(0)) / 2 - _middle[0]) @ AXES.T
    return bool(max(abs(u), abs(v)) < 50 and np.hypot(u, v) < 66)


def _leg(b: Builder, turn: int, fine: bool) -> None:
    """One foot: four columns that lean together, laced on all four sides."""
    def post(k, h):
        c, i = float(half(h)), float(inner(h))
        return turned([(c if k in "AC" else i), (c if k in "AB" else i), h], turn)

    normals = {"AB": turned([0, 1, 0], turn), "AC": turned([1, 0, 0], turn), "BD": turned([1, 0, 0], turn), "CD": turned([0, 1, 0], turn)}
    for k, (low, high) in enumerate(zip(LEG_LEVELS, LEG_LEVELS[1:])):
        for name, size in (("A", 1.45), ("B", 1.0), ("C", 1.0), ("D", 0.8)):
            top = post(name, high)
            foot = post(name, low)
            b.bar(foot, top, size, size, normals["AB"], solid=fine and low < 28)
        for pair in ("AB", "AC", "BD", "CD"):
            p, q, n = pair[0], pair[1], normals[pair]
            outer = pair in ("AB", "AC")
            size = 0.55 if outer else 0.42
            swap = (k + (pair in ("AC", "BD"))) % 2
            start, end = (post(p, low), post(q, high)) if swap else (post(q, low), post(p, high))
            solid = fine and low < 9
            if not fine:
                b.bar(start, end, size, size, n)
                b.bar(post(p, high), post(q, high), size, size, n)
                continue
            b.laced(start, end, size, size, n, solid=solid)
            b.laced(post(p, high), post(q, high), size, size, n, solid=solid)
            if k == 0:
                b.laced(post(p, low + 0.35), post(q, low + 0.35), size, size, n, solid=True)
            elif high < 41:
                # Thin bars halve the free length of the diagonal.
                middle = (start + end) / 2
                h = middle[2]
                b.bar(middle, post(p, h), 0.18, 0.12, n)
                b.bar(middle, post(q, h), 0.18, 0.12, n)
        if fine and k in (1, 3, 5):
            b.bar(post("A", high), post("D", high), 0.3, 0.2, (0, 0, 1))
            b.bar(post("B", high), post("C", high), 0.3, 0.2, (0, 0, 1))


def _arch(b: Builder, turn: int, fine: bool) -> None:
    """The curved rib between two feet, tangent to the inner columns and to the beam above it."""
    spring = np.array([inner(31.0), 31.0])
    slope = (41.0 - FOOTING) / (inner(41.0) - inner(FOOTING))
    knee = np.array([spring[0] + (40.0 - 31.0) / slope, 40.0])
    t = np.linspace(0, 1, 15 if fine else 7)[:, None]
    curve = spring * (1 - t) ** 2 + knee * 2 * t * (1 - t) + np.array([0, 40.0]) * t ** 2
    n = turned([0, 1, 0], turn)
    for s in (-1, 1):
        points = [turned([s * u, half(h), h], turn) for u, h in curve]
        for p, q in zip(points, points[1:]):
            b.bar(p, q, 0.75, 0.9, n)
        if fine:
            for u, share in ((inner(35.5), 0.32), (inner(41.0), 0.55), (inner(41.0) * 0.55, 0.75)):
                i = int(round(share * (len(points) - 1)))
                h = 35.5 if u > inner(41.0) + 0.1 else 41.0
                b.bar(turned([s * u, half(h), h], turn), points[i], 0.4, 0.4, n)


def _node(turn: int, x: float, h: float) -> np.ndarray:
    """A joint on a side: x runs from -1 at one corner to 1 at the other."""
    c = float(half(h))
    return turned([x * c, c, h], turn)


def _side(b: Builder, turn: int, fine: bool) -> None:
    """One side between the arch and the Main Deck: a zigzag whose joints change between the middle and the quarters."""
    n = turned([0, 1, 0], turn)

    def member(p, q, size, laced=True):
        if fine and laced and min(p[2], q[2]) < 60:
            b.laced(p, q, size, size, n, step=1.15)
        else:
            b.bar(p, q, size, size, n)

    for k, h in enumerate(LEVELS):
        size = 0.75 if h < 60 else 0.6
        points = [_node(turn, x, h) for x in (-1, -0.5, 0, 0.5, 1)]
        for p, q in zip(points, points[1:]):
            member(p, q, size)
        if not fine:
            continue
        if h > 50:
            out = turned([0, 0.45, 0], turn)
            b.rail(points[0] + out, points[-1] + out)
            b.bar(points[0] + out / 2, points[-1] + out / 2, 0.9, 0.08, (0, 0, 1))
        for x, p in zip((-1, -0.5, 0, 0.5, 1), points):
            # Riveted plates where the bars meet, and one of the round lamps of the evening lighting.
            size = 1.5 if (k % 2 == 1) == (abs(x) == 0.5) else 0.9
            if abs(x) < 1:
                b.bar(p - (0, 0, size), p + (0, 0, size), 2 * size, 0.7, n, caps=True)
            _lamp(b, p + turned([0, 0.9, 0], turn) + (0, 0, 0.5))
    for k, (low, high) in enumerate(zip(LEVELS, LEVELS[1:])):
        size = 0.62 if low < 60 else 0.5
        if k == 0:
            pairs = [(x, y) for x in (-1, -0.5, 0, 0.5) for y in ((x, x + 0.5), (x + 0.5, x))]
            pairs = [p for _, p in pairs]
        elif k % 2 == 1:
            pairs = [(-0.5, -1), (-0.5, 0), (0.5, 0), (0.5, 1)]
        else:
            pairs = [(-1, -0.5), (0, -0.5), (0, 0.5), (1, 0.5)]
        for x, y in pairs:
            member(_node(turn, x, low), _node(turn, y, high), size)
        for x in (-0.5, 0, 0.5):
            member(_node(turn, x, low), _node(turn, x, high), 0.4, laced=low < 50)
        if fine and k:
            middle = (low + high) / 2
            for x, y in pairs:
                p, q = _node(turn, x, low), _node(turn, y, high)
                m = p + (q - p) * 0.5
                edge = _node(turn, (np.sign(x + y)) if abs(x) + abs(y) > 1 else 0, middle)
                b.bar(m, edge, 0.2, 0.15, n)
                b.bar(m, _node(turn, (0.5 if x + y > 0 else -0.5), middle), 0.2, 0.15, n)
                b.bar(m, _node(turn, y if abs(x) == 0.5 else x, low if abs(x) == 0.5 else high), 0.16, 0.12, n)


def _lamp(b: Builder, at, size: float = 0.32) -> None:
    offsets = np.array([(1, 0, 0), (0, 1, 0), (-1, 0, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)], float) * size
    faces = [(i, (i + 1) % 4, 4) for i in range(4)] + [((i + 1) % 4, i, 5) for i in range(4)]
    b.mesh.add(b.place(np.asarray(at) + offsets), np.array(faces)[:, ::-1], "lamp", (0.85, 0.8, 0.68), solid=False, smooth=True)


def _inside(b: Builder, turn: int) -> None:
    """The second lattice behind the sides, and the flat frames that tie it to them on every level."""
    n = turned([0, 1, 0], turn)
    core = lambda x, h: turned([x * half(h) / 2, half(h) / 2, h], turn)
    for k, h in enumerate(LEVELS):
        b.bar(core(-1, h), core(1, h), 0.4, 0.4, n)
        b.bar(core(1, h), _node(turn, 0.5, h), 0.35, 0.35, (0, 0, 1))
        b.bar(core(-1, h), _node(turn, -0.5, h), 0.35, 0.35, (0, 0, 1))
        b.bar(core(1, h), _node(turn, 1, h), 0.3, 0.3, (0, 0, 1))
        b.bar(core(1, h), _node(turn, 0, h), 0.22, 0.2, (0, 0, 1))
        b.bar(core(-1, h), _node(turn, 0, h), 0.22, 0.2, (0, 0, 1))
        b.bar(_node(turn, 0.5, h), _node(turn - 1, -0.5, h), 0.3, 0.25, (0, 0, 1))
    for k, (low, high) in enumerate(zip(LEVELS, LEVELS[1:])):
        middle = (low + high) / 2
        b.bar(core(1, low), core(1, high), 0.55, 0.55, n)
        b.bar(core(-1, low), core(0, high), 0.25, 0.2, n)
        b.bar(core(1, low), core(0, high), 0.25, 0.2, n)
        b.bar(core(-1, middle), core(1, middle), 0.22, 0.2, n)
        b.bar(core(1, middle), _node(turn, 1, middle), 0.22, 0.2, (0, 0, 1))
        b.bar(core(1, low), _node(turn, 0.5, high), 0.22, 0.2, turned([1, 0, 0], turn))
        b.bar(core(-1, high), _node(turn, -0.5, low), 0.22, 0.2, turned([1, 0, 0], turn))
        b.bar(core(1, low), _node(turn, 1, high), 0.2, 0.2, (0, 0, 1))


def _corner_columns(b: Builder, fine: bool) -> None:
    joints = [p for p in PROFILE[:, 0] if p >= 41]
    for turn in range(4):
        for low, high in zip(joints, joints[1:]):
            size = 1.3 if low < 60 else 1.1 if low < 106 else 0.95 if low < 160 else 0.75 if low < 215 else 0.55
            b.bar(_node(turn, 1, low), _node(turn, 1, high), size, size, turned([0, 1, 0], turn), solid=fine and 115 < low < 135)


def _neck(b: Builder, fine: bool) -> None:
    """The closed transmitter room under the Main Deck with its crossed bars and the struts of the deck."""
    room = float(half(113)) - 1.3
    square = [(-room, -room), (room, -room), (room, room), (-room, room)]
    shafts = _plan(np.concatenate([LIFT[[3, 0, 1]], STAIRS[[1, 2, 3]]]))
    b.prism(square, 107.0, DECK[0] - 0.05, "floodlit", DEEP, bottom=True, holes=[shafts] if fine else [])
    for turn in range(4):
        n = turned([0, 1, 0], turn)
        for low, high in ((106.0, 112.8), (112.8, 119.5)):
            for x, y in ((-1, -0.5), (-0.5, 0), (0, 0.5), (0.5, 1)):
                joint, plain = (x, y) if abs(x) == 0.5 else (y, x)
                rows = ((plain, low), (joint, high)) if low < 110 else ((joint, low), (plain, high))
                b.bar(_node(turn, *rows[0]), _node(turn, *rows[1]), 0.4, 0.35, n)
            for x in (-0.5, 0, 0.5):
                b.bar(_node(turn, x, low), _node(turn, x, high), 0.3, 0.3, n)
            b.bar(_node(turn, -1, low), _node(turn, 1, low), 0.45, 0.45, n)
            if fine:
                out = turned([0, 0.9, 0], turn)
                b.bar(_node(turn, -1, low) + out / 2, _node(turn, 1, low) + out / 2, 1.1, 0.1, (0, 0, 1))
                b.rail(_node(turn, -1, low) + out, _node(turn, 1, low) + out)
                for x in (-0.75, -0.25, 0.25, 0.75):
                    _lamp(b, _node(turn, x, low) + out + (0, 0, 0.3))
        for x in (-1, -0.5, 0, 0.5, 1):
            foot = _node(turn, x, 112.8)
            b.bar(foot, turned([x * half(120) * 1.25, 14.2, DECK[0]], turn), 0.28, 0.28, n)


def _plan(points) -> np.ndarray:
    """Metres from POSITION (east, north) to the axes of the tower."""
    return (np.asarray(points, float) - CENTRE) @ AXES.T


def _octagon(apothem: float) -> np.ndarray:
    side = apothem - 5.0
    return np.array([(apothem, -side), (apothem, side), (side, apothem), (-side, apothem), (-apothem, side), (-apothem, -side), (-side, -apothem), (side, -apothem)])


STEP_RUN, LANE, LANDING = 0.3, 1.5, 1.5
FLIGHTS = 40


def _stair_axes():
    """The corner, the long direction and the short direction of the stair tower."""
    p = _plan(STAIRS)
    corner, along, across = p[3], p[0] - p[3], p[2] - p[3]
    return corner, along / np.linalg.norm(along), across / np.linalg.norm(across), np.linalg.norm(along), np.linalg.norm(across)


def _stair_hole(margin: float = 0.0) -> np.ndarray:
    corner, e, s, _, _ = _stair_axes()
    x0, x1, y0, y1 = 3.0 - margin, 10.5 + margin, 1.6 - margin, 4.8 + margin
    return np.array([corner + e * x + s * y for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))])


def _stairs(b: Builder) -> int:
    """The open stairs from the roof of FootTown to the Main Deck. Returns the number of steps up to the lower floor."""
    corner, e, s, _, _ = _stair_axes()
    at = lambda x, y, h: np.array([*(corner + e * x + s * y), h])
    lanes, ends = ((1.6, 3.1), (3.3, 4.8)), (4.5, 9.0)
    height, total = ROOF, 0
    flights = [((LOWER_FLOOR - ROOF) / FLIGHTS, 15 if i % 4 else 14) for i in range(FLIGHTS)] + [((DECK_FLOOR - LOWER_FLOOR) / 2, 14)] * 2
    for i, (rise, steps) in enumerate(flights):
        lane, (start, end) = lanes[i % 2], ends if i % 2 == 0 else ends[::-1]
        a, z = [at(x, y, h) for x, h in ((start, height), (end, height + rise)) for y in lane], np.array([0, 0, 0.12])
        # The slope carries the player, the treads are only drawn.
        for low in (0.0, 0.12):
            b.panel([a[0] - z * (low > 0), a[1] - z * (low > 0), a[3] - z * (low > 0), a[2] - z * (low > 0)], "painted_metal", GREY)
        for k in range(steps):
            x = start + (end - start) * (k + 0.5) / steps
            h = height + rise * (k + 1) / steps
            b.bar(at(x, lane[0], h), at(x, lane[1], h), 0.3, 0.04, (0, 0, 1), GREY, caps=True)
        for y in lane:
            b.rail(at(start, y, height), at(end, y, height + rise), GREY, solid=True)
        height += rise
        far = end + (LANDING if i % 2 == 0 else -LANDING)
        ring = [corner + e * x + s * y for x, y in ((end, 1.6), (far, 1.6), (far, 4.8), (end, 4.8))]
        b.prism(ring, height - 0.1, height, "painted_metal", GREY, bottom=True)
        if min(abs(height - LOWER_FLOOR), abs(height - DECK_FLOOR)) > 0.1:      # on the floors of the deck the way is open
            b.rail(at(far, 1.6, height), at(far, 4.8, height), GREY, solid=True)
            for y in (1.6, 4.8):
                b.rail(at(end, y, height), at(far, y, height), GREY, solid=True)
        if i < FLIGHTS:
            total += steps
    return total


def _shaft(b: Builder, ring, low: float, high: float, floor: float, colour, size: float, posts: float = 0.0, crossed: bool = True, fine: bool = True) -> None:
    """An open steel cage around lifts or stairs."""
    p = np.asarray(ring, float)
    count = max(1, int(round((high - low) / floor)))
    levels = np.linspace(low, high, count + 1)
    for i in range(len(p)):
        q, r = p[i], p[(i + 1) % len(p)]
        n = np.array([(r - q)[1], -(r - q)[0], 0]) / np.linalg.norm(r - q)
        for a, c in zip(levels[:-1:4], [*levels[4::4], high] if count % 4 else levels[4::4]):
            b.bar([*q, a], [*q, c], size, size, n, colour)
            if posts and fine:
                parts = max(1, int(round(np.linalg.norm(r - q) / posts)))
                for k in range(1, parts):
                    b.bar([*(q + (r - q) * k / parts), a], [*(q + (r - q) * k / parts), c], 0.1, 0.1, n, colour)
        for k, h in enumerate(levels[1:]):
            if fine or k % 3 == 0:
                b.bar([*q, h], [*r, h], size * 0.55, size * 0.55, n, colour)
            if crossed and fine:
                start, end = (q, r) if k % 2 else (r, q)
                b.bar([*start, levels[k]], [*end, h], size * 0.45, size * 0.3, n, colour)


def _deck(b: Builder, fine: bool) -> None:
    """The Main Deck: two storeys with windows all around, wider at the top."""
    low, high = DECK
    wide = lambda h: 14.6 + 0.65 * (h - low) / (high - low)
    rows = [(low, 120.65, None), (120.65, 123.75, PANE), (123.75, 125.35, None), (125.35, 128.95, PANE), (128.95, high + 0.25, None)]
    for bottom, top, glass in rows:
        p, q = _octagon(wide(bottom)), _octagon(wide(top))
        for i in range(8):
            j = (i + 1) % 8
            corners = np.array([[*p[i], bottom], [*p[j], bottom], [*q[j], top], [*q[i], top]])
            if glass is None:
                b.panel(corners, "floodlit", WHITE)
                continue
            # Seen from inside there is no pane, so the view is open.
            n = np.array([*(p[i] + p[j]), 0]) / np.linalg.norm(p[i] + p[j])
            b.mesh.add(b.place(corners - n * 0.1), [[2, 1, 0], [3, 2, 0]], "glass", glass, solid=False)
            count = 15 if i % 2 == 0 else 5
            if not fine:
                count = count // 3
            for k in range(count + 1):
                t = k / count
                b.bar(corners[0] + (corners[1] - corners[0]) * t, corners[3] + (corners[2] - corners[3]) * t, 0.2 if fine else 0.3, 0.2, n, WHITE, solid=fine)
            for share in ((0.34, 0.62) if fine else ()):
                b.bar(corners[0] + (corners[3] - corners[0]) * share, corners[1] + (corners[2] - corners[1]) * share, 0.12, 0.16, n, WHITE, solid=True)
    lift, hole = _plan(LIFT), _stair_hole()
    if fine:
        b.prism(_octagon(14.6), low, low + 0.15, "floodlit", DEEP, bottom=True, holes=[lift, hole])
        b.prism(_octagon(14.6), LOWER_FLOOR - 0.2, LOWER_FLOOR, "wood", (0.2, 0.17, 0.14), holes=[lift, hole], bottom=True)
        b.prism(_octagon(wide(124.8)), DECK_FLOOR - 0.35, DECK_FLOOR, "wood", (0.2, 0.17, 0.14), holes=[lift, hole], bottom=True)
        b.prism(_octagon(wide(129.4)), high - 0.35, high, "roof_metal", (0.12, 0.12, 0.12), bottom=True)
        b.prism(lift, LOWER_FLOOR - 1.0, high - 0.4, "plaster", (0.3, 0.29, 0.27), bottom=True)
        ring = _stair_hole(0.05)
        for i in (0, 1, 2):
            b.rail([*ring[i], DECK_FLOOR], [*ring[i + 1], DECK_FLOOR], GREY, solid=True)
        for i in (0, 1, 2):
            b.rail([*ring[i], LOWER_FLOOR], [*ring[i + 1], LOWER_FLOOR], GREY, solid=True)
        roof = _octagon(wide(high) - 0.3)
        for i in range(8):
            b.rail([*roof[i], high], [*roof[(i + 1) % 8], high], DARK, height=1.9)
        for u in (-11.0, -5.5, 5.5, 11.0):
            b.bar([u, -13.5, low - 0.25], [u, 13.5, low - 0.25], 0.35, 0.5, (0, 0, 1), DEEP)
            b.bar([-13.5, u, low - 0.3], [13.5, u, low - 0.3], 0.35, 0.5, (0, 0, 1), DEEP)
    else:
        b.prism(_octagon(14.6), low, low + 0.15, "floodlit", DEEP, bottom=True)
        b.prism(_octagon(wide(high)), high - 0.3, high, "roof_metal", (0.12, 0.12, 0.12))
    # The machine house on the roof.
    b.prism([(-5.6, -6.2), (6.4, -6.2), (6.4, 5.8), (-5.6, 5.8)], high, high + 3.2, "plaster", WHITE)
    b.prism([(-3.6, -4.4), (5.2, -4.4), (5.2, 4.0), (-3.6, 4.0)], high + 3.2, high + 7.6, "plaster", WHITE)
    if fine:
        b.prism([(-3.75, -4.55), (5.35, -4.55), (5.35, 4.15), (-3.75, 4.15)], high + 5.2, high + 6.9, "glass", PANE)
        for u, v in ((-7.6, 3.0), (8.0, -2.0), (1.0, -8.4), (-2.0, 7.9)):
            b.prism([(u - 0.9, v - 0.7), (u + 0.9, v - 0.7), (u + 0.9, v + 0.7), (u - 0.9, v + 0.7)], high, high + 1.8, "painted_metal", GREY)


def _upper(b: Builder, fine: bool) -> None:
    """From the Main Deck to the Top Deck: a V in every panel, and balconies with antennas at the corners."""
    for turn in range(4):
        n = turned([0, 1, 0], turn)
        for k, (low, high) in enumerate(zip(UPPER_LEVELS, UPPER_LEVELS[1:])):
            size = 0.5 if low < 160 else 0.42
            for s in (-1, 1):
                b.bar(_node(turn, 0, low), _node(turn, s, high), size, size, n)
            b.bar(_node(turn, -1, high), _node(turn, 1, high), size, size, n)
            if not fine:
                continue
            middle = (low + high) / 2
            for s in (-1, 1):
                b.bar(_node(turn, s * 0.5, middle), _node(turn, s, middle), 0.16, 0.14, n)
                b.bar(_node(turn, s * 0.5, middle), _node(turn, s, low), 0.16, 0.14, n)
                b.bar(_node(turn, s * 0.5, middle), _node(turn, s * 0.5, high), 0.14, 0.12, n)
                b.bar(_node(turn, s * 0.5, high), turned([s * 2.4, 2.2, high], turn), 0.2, 0.2, (0, 0, 1))
            out = turned([0, 0.35, 0], turn)
            b.rail(_node(turn, -1, high) + out, _node(turn, 1, high) + out)
            _lamp(b, _node(turn, 0, high) + out, 0.26)
            if high < 205:
                corner = _node(turn, 1, high)
                away = turned([1, 1, 0], turn) / np.sqrt(2)
                aside = turned([-1, 1, 0], turn) / np.sqrt(2)
                b.bar(corner - away * 0.3, corner + away * 3.0, 3.2, 0.14, (0, 0, 1), caps=True)
                b.bar(corner + away * 2.6, _node(turn, 1, high - 2.2), 0.18, 0.18, aside)
                for s in (-1, 1):
                    b.rail(corner + aside * s * 1.55, corner + aside * s * 1.55 + away * 3.0)
                b.rail(corner + away * 3.0 - aside * 1.55, corner + away * 3.0 + aside * 1.55)
                facing = np.arctan2(away[1], away[0])
                for s in ((-1, 1) if k % 3 else (1,)):
                    b.bar(corner + away * 1.9 + aside * s * 0.8, corner + away * 1.9 + aside * s * 0.8 + (0, 0, 1.5), 0.2, colour=DARK)
                    b.dish(corner + away * 2.2 + aside * s * 0.8 + (0, 0, 1.6), facing + s * 0.5, 1.5 if (k + turn) % 3 else 1.1, DARK if (k + turn) % 2 else GREY)
    if fine:
        for turn, h, size in ((0, 147.0, 2.9), (0, 199.0, 3.2), (1, 171.0, 2.6), (2, 206.0, 3.0), (2, 156.0, 2.8), (3, 190.0, 3.2), (3, 140.0, 2.6)):
            at = _node(turn, 0.9, h) + turned([0.6, 1.3, 0], turn)
            b.dish(at, np.arctan2(*turned([0, 1, 0], turn)[[1, 0]]), size, (0.42, 0.43, 0.42))
            b.bar(_node(turn, 0.9, h), at, 0.3)


def _top(b: Builder, fine: bool) -> None:
    """The Top Deck, the drum of the television antenna above it and the mast."""
    n = 40 if fine else 16
    c = float(half(222))
    b.lathe([(c, 217.6), (4.9, 218.6), (6.0, 219.9), (6.8, 221.6), (7.1, 223.2)], "floodlit", WHITE, segments=n, solid=False)
    b.lathe([(7.0, 223.2), (7.0, 225.3)], "glass", PANE, segments=n, solid=False)
    b.lathe([(7.0, 225.3), (7.6, 225.4), (7.6, 226.0), (6.6, 226.5), (0.0, 226.7)], "roof_metal", (0.09, 0.095, 0.1), segments=n, solid=False)
    around = lambda k, count, r, h: np.array([r * np.cos(2 * np.pi * k / count), r * np.sin(2 * np.pi * k / count), h])
    low, high = DRUM
    split, ribs = BANDS[4], 5
    for bottom, top, colour in ((low, split, WHITE), (split, high, ORANGE)):
        step = (top - bottom) / ribs
        rows = [(6.4 if 0 < part < 1 else 6.12, bottom + step * (i + part)) for i in range(ribs) for part in ((0.0, 0.12, 0.88) if fine else (0.0, 0.5))] + [(6.12, top)]
        b.lathe(rows, "floodlit", colour, segments=n, smooth=False, solid=False)
    b.lathe([(4.2, 231.6), (6.1, low)], "painted_metal", (0.07, 0.075, 0.08), segments=n, solid=False)
    b.lathe([(6.12, high), (5.6, 250.7), (3.2, 251.8), (0.0, 252.2)], "floodlit", ORANGE, segments=n, solid=False)
    for turn in range(4):
        face = turned([0, 1, 0], turn)
        for bottom, top in ((217.0, 221.6), (226.5, 231.6)):
            for s in (-1, 1):
                b.bar(_node(turn, 0, bottom), _node(turn, s, top), 0.35, 0.35, face, WHITE)
        b.bar(_node(turn, 1, 226.0), _node(turn, 1, 233.0), 0.6, 0.6, face, WHITE)
        b.bar(_node(turn, -1, 231.6), _node(turn, 1, 231.6), 0.5, 0.5, face, WHITE)
        # Side frames at the foot of the mast.
        for s in (-1, 1):
            b.bar(turned([s * 1.9, 2.25, 252], turn), turned([s * 1.9, 2.25, 265], turn), 0.3, 0.2, face, ORANGE)
        for h in np.arange(253, 265.1, 1.5 if fine else 4):
            b.bar(turned([-1.9, 2.25, h], turn), turned([1.9, 2.25, h], turn), 0.18, 0.12, face, ORANGE)
    if fine:
        for h, r in ((227.2, 6.3), (231.8, 6.0)):
            b.lathe([(r - 1.4, h - 0.15), (r, h - 0.15), (r, h), (r - 1.4, h)], "painted_metal", GREY, segments=24, smooth=False, solid=False)
            for k in range(24):
                b.rail(around(k, 24, r, h), around(k + 1, 24, r, h), WHITE)
        for k in range(20):
            for h, r in ((233.3, 6.2), (235.3, 6.4)):
                p, away = around(k, 20, r, h), around(k, 20, 1, 0)
                b.bar(p - (0, 0, 0.75), p + (0, 0, 0.75), 1.1, 0.35, away, WHITE, caps=True)
                b.bar(p, around(k, 20, 4.8, h), 0.12, 0.12, (0, 0, 1), GREY)
        for k, size in ((0, 1.9), (3, 1.4), (5, 1.4), (8, 1.7), (11, 1.4), (13, 1.9)):
            p = around(k, 16, 5.9, 229.4)
            b.dish(p, 2 * np.pi * k / 16, size, (0.42, 0.42, 0.42))
            b.bar(p, around(k, 16, 3.6, 229.4), 0.16, colour=GREY)
        for k in range(16):
            # The frames of the FM antennas around the foot of the Top Deck.
            p, q = around(k, 16, 7.2, 215.2), around(k + 0.8, 16, 7.2, 215.2)
            for a, z in ((p, q), (p + (0, 0, 3.6), q + (0, 0, 3.6)), (p + (0, 0, 1.8), q + (0, 0, 1.8)), (p, p + (0, 0, 3.6)), (q, q + (0, 0, 3.6)), ((p + q) / 2, (p + q) / 2 + (0, 0, 3.6))):
                b.bar(a, z, 0.1, colour=GREY)
            b.bar((p + q) / 2 + (0, 0, 1.8), around(k + 0.4, 16, 4.6, 218.6), 0.1, colour=GREY)
    # The mast: a square lattice full of antenna elements, then a thin pole.
    for bottom, top, r in ((252.0, 291.0, 1.4), (291.0, 304.0, 1.2), (304.0, 312.0, 1.05)):
        for turn in range(4):
            face = turned([0, 1, 0], turn)
            b.bar(turned([r, r, bottom], turn), turned([r, r, top], turn), 0.34, 0.34, face)
            step = 0.95 if fine else 6.0
            for k, h in enumerate(np.arange(bottom + step, top + 0.01, step)):
                b.bar(turned([-r, r, h], turn), turned([r, r, h], turn), 0.16, 0.12, face)
                if fine:
                    s = 1 if k % 2 else -1
                    b.bar(turned([-s * r, r, h - step], turn), turned([s * r, r, h], turn), 0.1, 0.08, face)
                    if h > 266 and k % 2:
                        b.bar(turned([-0.75, r + 0.35, h], turn), turned([0.75, r + 0.35, h], turn), 0.5, 0.06, face)
        b.bar([0, 0, bottom], [0, 0, top], 0.9 if fine else 1.5)
    b.bar([0, 0, 312.0], [0, 0, HEIGHT], 0.5, caps=True)
    if fine:
        for h in np.arange(313.2, 331.5, 1.15):
            b.bar([-0.8, 0, h], [0.8, 0, h], 0.09)
            b.bar([0, -0.8, h], [0, 0.8, h], 0.09)


LETTERS = {
    "T": [((0, 1), (1, 1)), ((0.5, 1), (0.5, 0))], "O": [((0, 0), (0, 1)), ((0, 1), (1, 1)), ((1, 1), (1, 0)), ((1, 0), (0, 0))],
    "K": [((0, 0), (0, 1)), ((0, 0.45), (1, 1)), ((0.25, 0.55), (1, 0))], "Y": [((0, 1), (0.5, 0.5)), ((1, 1), (0.5, 0.5)), ((0.5, 0.5), (0.5, 0))],
    "W": [((0, 1), (0.25, 0)), ((0.25, 0), (0.5, 0.8)), ((0.5, 0.8), (0.75, 0)), ((0.75, 0), (1, 1))], "E": [((0, 0), (0, 1)), ((0, 1), (1, 1)), ((0, 0.52), (0.8, 0.52)), ((0, 0), (1, 0))],
    "R": [((0, 0), (0, 1)), ((0, 1), (1, 1)), ((1, 1), (1, 0.5)), ((1, 0.5), (0, 0.5)), ((0.4, 0.5), (1, 0))],
}


def _foot_town(b: Builder, ground, fine: bool) -> None:
    """The building between the feet: dark walls, framed windows, a roof for walking and outdoor stairs up to it."""
    ring = _plan(FOOT_TOWN)
    b.prism(ring, -1.5, ROOF, "plaster", WALL, top="concrete", top_colour=(0.2, 0.2, 0.19))
    if not fine:
        return
    sides = [(ring[i], ring[(i + 1) % len(ring)]) for i in range(len(ring))]

    def along(side, distance, h, out=0.0):
        p, q = sides[side]
        e = (q - p) / np.linalg.norm(q - p)
        # Outwards is to the left here, because these axes are mirrored against the map.
        return np.array([*(p + e * distance + np.array([-e[1], e[0]]) * out), h])

    length = [np.linalg.norm(q - p) for p, q in sides]
    outward = [along(i, 0, 0, 1) - along(i, 0, 0) for i in range(len(sides))]
    for i, size in enumerate(length):
        if size < 5:
            continue
        gap = (size - 9.5, size - 2.5) if i == 1 else None       # where the outdoor stairs reach the roof
        pieces = [(0, size)] if gap is None else [(0, size - 2.4)]
        for start, end in pieces:
            b.bar(along(i, start, ROOF + 0.1, -0.15), along(i, end, ROOF + 0.1, -0.15), 0.3, 0.3, outward[i], (0.3, 0.3, 0.29), solid=True, surface="concrete")
            b.rail(along(i, start, ROOF + 0.2, -0.2), along(i, end, ROOF + 0.2, -0.2), GREY, solid=True)
        b.bar(along(i, 0, 16.0 if i else 14.4, 0.05), along(i, size, 16.0 if i else 14.4, 0.05), 0.18, 0.2, outward[i], (0.32, 0.32, 0.31), surface="concrete")
    # Glazed bays with crossed steel behind them.
    for i, start, count in ((0, 24.0, 6), (6, 14.0, 5), (2, 8.0, 5), (1, 6.0, 3)):
        for k in range(count):
            left, right = start + k * 7.0 + 0.5, start + k * 7.0 + 6.5
            if right > length[i] - 3:
                break
            for storey in range(1, 4):
                foot, head = storey * 4.1 + 0.8, storey * 4.1 + 3.6
                if i in (1, 2) and foot < 7.5:
                    continue                                     # below the ground of the hill
                corners = [along(i, x, h, 0.06) for x, h in ((left, foot), (right, foot), (right, head), (left, head))]
                b.panel(corners, "glass", PANE, solid=False)
                for x in np.linspace(left, right, 5):
                    b.bar(along(i, x, foot, 0.1), along(i, x, head, 0.1), 0.14, 0.14, outward[i], GREY)
                for h in (foot, (foot + head) / 2, head):
                    b.bar(along(i, left, h, 0.1), along(i, right, h, 0.1), 0.14, 0.14, outward[i], GREY)
                middle = (left + right) / 2
                b.bar(along(i, left, foot, 0.2), along(i, middle, head, 0.2), 0.28, 0.14, outward[i], (0.09, 0.09, 0.095))
                b.bar(along(i, right, foot, 0.2), along(i, middle, head, 0.2), 0.28, 0.14, outward[i], (0.09, 0.09, 0.095))
    # Entrance on the north-east side.
    for x in np.arange(26.0, 62.0, 4.0):
        b.panel([along(0, x + 0.2, 0.0, 0.08), along(0, x + 3.8, 0.0, 0.08), along(0, x + 3.8, 3.4, 0.08), along(0, x + 0.2, 3.4, 0.08)], "glass", PANE, solid=False)
        b.bar(along(0, x, 0, 0.15), along(0, x, 3.6, 0.15), 0.35, 0.3, outward[0], GREY)
    b.prism([along(0, x, 0, o)[:2] for x, o in ((25, 0), (63, 0), (63, 5.0), (25, 5.0))], 3.7, 4.1, "painted_metal", GREY, bottom=True)
    for x in np.arange(27.0, 62.0, 8.5):
        b.bar(along(0, x, -0.5, 4.5), along(0, x, 3.7, 4.5), 0.25, colour=GREY, solid=True)
        for shift in (-2, 2):
            _lamp(b, along(0, x + shift, 3.55, 2.5), 0.22)
    # The name, near the east corner.
    pen, tall, wide = 5.0, 1.7, 0.95
    for letter in "TOKYO TOWER":
        if letter != " ":
            for (x0, y0), (x1, y1) in LETTERS[letter]:
                b.bar(along(0, pen + x0 * wide, 17.6 + y0 * tall, 0.15), along(0, pen + x1 * wide, 17.6 + y1 * tall, 0.15), 0.22, 0.2, outward[0], WHITE, caps=True)
        pen += 1.35 if letter != " " else 0.9
    # Machines on the roof.
    for u, v, w, d, h in ((-24, 14, 7, 4, 2.6), (-27, -4, 4, 6, 2.2), (17, -20, 6, 4, 2.4), (22, 4, 3, 8, 2.0), (-8, 20, 5, 3, 1.8), (10, 18, 3, 3, 2.8), (-13, -17, 5, 3, 2.2)):
        b.prism([(u - w / 2, v - d / 2), (u + w / 2, v - d / 2), (u + w / 2, v + d / 2), (u - w / 2, v + d / 2)], ROOF, ROOF + h, "painted_metal", GREY)
    # Outdoor stairs along the north-west wall. They are not on the map: they only let the player reach the roof.
    size, x = length[1], length[1] - 2.4
    start = max(float(ground(*b.place(along(1, d, 0, out))[:2])) for d in (5.0, 8.0) for out in (0.3, 1.3, 2.3)) - b.origin[2] + 0.02
    rise, run = ROOF - start, x - 8.0
    corners = [along(1, *p) for p in ((8.0, start, 0.3), (8.0, start, 2.3), (x, ROOF, 2.3), (x, ROOF, 0.3))]
    for drop in (0.0, 0.2):
        b.panel([p - (0, 0, drop) for p in corners], "painted_metal", GREY)
    for k in range(int(rise / 0.17)):
        t = (k + 0.5) / int(rise / 0.17)
        b.bar(along(1, 8 + run * t, start + rise * t + 0.05, 0.3), along(1, 8 + run * t, start + rise * t + 0.05, 2.3), 0.28, 0.04, (0, 0, 1), GREY, caps=True)
    for out in (0.3, 2.3):
        b.rail(along(1, 8, start, out), along(1, x, ROOF, out), GREY, solid=True)
    b.prism([along(1, d, 0, o)[:2] for d, o in ((x, -0.6), (size, -0.6), (size, 2.3), (x, 2.3))], ROOF - 0.15, ROOF + 0.02, "painted_metal", GREY, bottom=True)
    b.rail(along(1, x, ROOF, 2.3), along(1, size, ROOF, 2.3), GREY, solid=True)
    b.rail(along(1, size, ROOF, 0), along(1, size, ROOF, 2.3), GREY, solid=True)
    for t in (0.35, 0.65, 0.98):
        d = 8 + run * t
        b.bar(along(1, d, start - 3, 2.2), along(1, d, start + rise * t - 0.2, 2.2), 0.22, colour=GREY, solid=True)


def _footing(b: Builder, turn: int, ground) -> None:
    """A concrete block that spreads towards the ground."""
    middle = (float(half(FOOTING)) + float(inner(FOOTING))) / 2
    square = np.array([(-1, -1), (1, -1), (1, 1), (-1, 1)], float)
    top = square * 3.9 + middle
    heights = [float(ground(*b.place(turned([*p, 0], turn))[:2])) for p in square * 5.4 + LEG_SPACING / 2]
    low = min(min(heights) - b.origin[2] - 0.8, 0.0)
    share = (FOOTING - low) / FOOTING
    foot = square * (3.9 + 1.4 * share) + middle + (LEG_SPACING / 2 - middle) * share
    v = b.place(turned([[*p, low] for p in foot] + [[*p, FOOTING] for p in top], turn))
    faces = [f for i in range(4) for f in ((i, (i + 1) % 4, (i + 1) % 4 + 4), (i, (i + 1) % 4 + 4, i + 4))] + [(4, 5, 6), (4, 6, 7)]
    b.mesh.add(v, np.array(faces)[:, ::-1], "concrete", CONCRETE)


def _model(frame, ground, fine: bool) -> Mesh:
    mesh = Mesh()
    middle = _middle_of(frame)
    b = Builder(mesh, [*middle, _floor(ground, middle)])
    for turn in range(4):
        _footing(b, turn, ground)
        _leg(b, turn, fine)
        _arch(b, turn, fine)
        _side(b, turn, fine)
        if fine:
            _inside(b, turn)
    _corner_columns(b, fine)
    _neck(b, fine)
    _deck(b, fine)
    _upper(b, fine)
    _top(b, fine)
    _foot_town(b, ground, fine)
    _shaft(b, _plan(LIFT), ROOF, DECK[0], 3.3, DEEP, 0.55, posts=2.6 if fine else 0, fine=fine)
    _shaft(b, _plan(STAIRS), ROOF, DECK[0], 2.5, GREY, 0.4, posts=1.6 if fine else 0, crossed=False, fine=fine)
    lift = [(-2.3, -2.3), (2.3, -2.3), (2.3, 2.3), (-2.3, 2.3)]
    for low, high in zip(np.r_[DECK[1] + 3.0, BANDS[1:4]], np.r_[BANDS[1:4], 217.0]):
        if high > low:
            _shaft(b, lift, low, high, 2.9, colour_at((low + high) / 2), 0.36, posts=1.5 if fine else 0, fine=fine)
    if fine:
        _stairs(b)
    b.flush()
    return mesh


def build(frame, ground, features) -> Mesh:
    return _model(frame, ground, True)


def build_far(frame, ground, features) -> Mesh:
    return _model(frame, ground, False)
