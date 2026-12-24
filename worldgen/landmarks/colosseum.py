"""The Colosseum in Rome as it stands today.

Outline, axes, ring positions and the walls below the arena come from OpenStreetMap. Every
point is described as (bay, depth, height): the 80 bays are counted anticlockwise from the
east end, depth runs inward from the outer wall, height is above the paving.
"""

from __future__ import annotations

import numpy as np
from shapely import contains_xy
from shapely.geometry import Polygon, box as rectangle

from ..mesh import Mesh

NAME = "羅馬競技場"
CENTRE = (41.8902039, 12.4923208)
POSITION = CENTRE
FLOODLIGHT = 0.5
SOURCES = [
    {"source": "OpenStreetMap", "license": "ODbL 1.0", "credit": "© OpenStreetMap contributors", "url": "https://www.openstreetmap.org/relation/1834818"},
    {"source": "Wikipedia, Colosseum (189 × 156 m, wall 48 m, arena 87 × 55 m, floor 83 × 48 m)", "license": "facts only", "credit": "Wikipedia contributors", "url": "https://en.wikipedia.org/wiki/Colosseum"},
    {"source": "Wikipédia, Colisée (arches 7.05 × 4.20 m and 6.45 m)", "license": "facts only", "credit": "Wikipedia contributors", "url": "https://fr.wikipedia.org/wiki/Colis%C3%A9e"},
    {"source": "Politecnico di Torino, thesis 6780 (arches, attic, corridors)", "license": "facts only", "credit": "Politecnico di Torino", "url": "https://webthesis.biblio.polito.it/6780/1/tesi.pdf"},
]
SWITCH = 700.0

A, B, TURN = 93.83, 76.84, np.radians(-19.28)  # half axes and direction, fitted to the map to 0.4 m
BAYS = 80
FIRST, LAST = 3, 35  # bays of the original outer wall that still stand
STOREYS = (0.0, 10.5, 22.35, 33.95, 47.9)
RING_B, RING_C, RING_D, ARENA = 12.2, 28.5, 42.0, 50.5  # depth of the inner rings and of the edge of the arena
FLOOR_2, FLOOR_3, PIT = 11.1, 22.4, -6.0
GATE = 2.3  # half width of the four passages on the axes
FLOOR_EDGE = 20.9  # the rebuilt arena floor lies east of this line
STAIRS = (8, 28, 48, 68)
PAVE = 0.06

TRAVERTINE, PALE, BRICK, TUFA, MORTAR = (0.40, 0.315, 0.21), (0.44, 0.365, 0.26), (0.315, 0.21, 0.135), (0.28, 0.215, 0.15), (0.16, 0.13, 0.097)
HOLE, PLASTER, PAVING, SAND, IRON = (0.035, 0.028, 0.022), (0.50, 0.385, 0.24), (0.20, 0.185, 0.165), (0.30, 0.25, 0.18), (0.10, 0.035, 0.022)

# Walls below the arena in decimetres along and across the long axis; rings split by "/", the first is the outline.
CELLAR = """71,-155 -43,-161 -127,-150 -125,-142 -112,-137 -13,-154 71,-148;
-331,22 -312,-5 -213,-82 -90,-123 60,-126 194,-93 194,-101 117,-124 46,-134 -8,-136 -115,-125 -199,-98 -244,-73 -322,-9 -345,36 -372,34 -373,41 -336,42;
-22,-2 75,2 75,-5 84,-6 84,18 99,17 98,-6 105,-6 106,17 121,16 120,-7 127,-7 128,16 142,15 142,-8 148,-8 149,15 164,14 163,-9 182,-9 182,-15 -297,-1 -313,37 -271,40 -271,31 -298,29 -289,7 -231,5 -231,30 -216,29 -217,5 -210,5 -209,29 -194,29 -195,4 -188,4 -188,28 -173,28 -174,4 -166,4 -165,27 -151,27 -151,3 -144,3 -143,27 -128,26 -129,3 -122,2 -121,26 -106,25 -107,2 -100,2 -100,25 -85,24 -85,2 -78,1 -77,24 -62,23 -63,1 -37,0 -36,22 -21,22/-117,21 -117,6 -111,6 -111,21/-139,21 -139,7 -133,6 -133,21/-162,8 -156,8 -155,23 -161,23/-183,23 -184,8 -178,8 -177,23/-204,24 -205,9 -199,9 -198,24/-226,24 -227,10 -221,9 -220,24/-31,16 -32,1 -26,1 -25,16/-73,19 -73,5 -67,4 -67,19/-96,6 -90,5 -89,20 -95,20/153,-3 159,-4 160,11 153,11/132,12 131,-3 138,-3 138,12/89,12 88,-2 94,-3 95,12/110,-2 116,-2 116,13 110,13;
-191,102 -192,80 -207,81 -206,103 -214,103 -214,81 -229,81 -228,104 -234,111 -223,115 -34,99 171,101 172,95 161,91 161,68 153,68 154,90 149,90 148,68 133,69 134,90 127,91 126,69 112,70 112,91 105,91 105,70 90,70 90,92 84,92 83,71 68,71 69,93 62,93 61,71 46,72 47,93 41,93 41,72 25,73 25,94 18,94 -36,93 -53,85 -53,96 -59,96 -60,76 -75,76 -74,97 -81,97 -82,76 -97,77 -96,98 -104,98 -104,77 -119,78 -119,99 -126,99 -127,78 -142,78 -141,100 -148,100 -149,79 -163,79 -163,101 -170,101 -170,79 -185,80 -185,102/-137,97 -137,82 -131,82 -131,97/-158,97 -159,83 -153,82 -152,97/-180,98 -181,83 -175,83 -174,98/-202,85 -196,85 -195,99 -201,100/-224,101 -224,86 -218,86 -218,101/-70,94 -70,79 -64,79 -64,93/-92,94 -92,79 -86,79 -86,94/-115,80 -109,80 -108,95 -114,95/95,87 94,73 100,72 101,87/117,88 116,73 122,73 123,87/138,88 138,73 144,73 144,88/74,89 73,74 79,74 80,89/52,90 51,75 57,75 58,90/29,90 29,82 37,81 38,90;
-300,95 -309,102 -281,131 -279,108 -292,110;
-126,197 -204,171 -252,143 -258,148 -222,172 -149,202 7,224 57,222 58,215;
-20,235 -147,222 -219,196 -287,149 -294,153 -250,188 -152,229 -46,245 63,242 60,232;
148,-144 136,-146 134,-139 147,-136;
-214,-50 -250,-41 -238,-34 -177,-34 170,-44 171,-50 154,-49 140,-60 126,-55 125,-69 152,-64 154,-69 196,-69 196,-75 118,-104 43,-113 -34,-112 -134,-91 -161,-81 -156,-67 -175,-71 -208,-64 -238,-50 -214,-52 -207,-59 -172,-58 -172,-44 -210,-44/-112,-62 -111,-47 -122,-46 -123,-61/-153,-59 -143,-60 -142,-45 -152,-44/-138,-47 -138,-56 -127,-57 -127,-48/-168,-54 -157,-55 -156,-46 -168,-46/45,-52 17,-56 16,-52 -30,-50 -31,-64 45,-66/-47,-60 -35,-61 -35,-52 -46,-52/-61,-49 -61,-63 -51,-64 -50,-49/-77,-51 -77,-59 -66,-60 -65,-51/-91,-48 -92,-62 -81,-63 -81,-48/-107,-49 -108,-58 -96,-59 -96,-50/-91,-75 -140,-68 -142,-80 -85,-99 21,-107 114,-99 177,-77 14,-78 -15,-72 -15,-78 -24,-72 -90,-70/106,-54 95,-54 95,-67 105,-68/109,-65 121,-65 121,-57 110,-56/64,-67 75,-67 75,-53 65,-53/79,-55 79,-63 90,-64 91,-55/49,-54 49,-62 60,-63 60,-54;
-161,172 -44,177 169,166 170,162 109,159 -23,166 -24,151 174,145 170,139 137,137 1,146 -154,146 -183,148 -184,154 -165,152 -164,165 -198,162/-160,164 -161,155 -149,155 -149,163/-131,156 -120,155 -119,164 -131,164/-135,166 -145,166 -145,154 -135,155/-54,151 -43,151 -43,167 -54,167/-39,164 -39,155 -28,155 -27,163/-70,155 -58,155 -58,163 -69,164/-85,152 -74,152 -73,167 -85,167/-100,164 -101,155 -90,155 -89,164/-115,167 -115,154 -105,154 -104,167"""

_place: "Oval | None" = None  # set by site(), which the scene builder calls before replaces()


class Oval:
    """Turns (bay, depth, height) into positions."""

    def __init__(self, x: float, y: float, z: float):
        t = np.linspace(0, 2 * np.pi, 7201)
        length = np.concatenate([[0], np.cumsum(np.hypot(np.diff(A * np.cos(t)), np.diff(B * np.sin(t))))])
        self.x, self.y, self.z, self.around = x, y, z, length[-1]
        self._t, self._u = t, length / length[-1] * BAYS

    def angle(self, u):
        return np.interp(np.mod(u, BAYS), self._u, self._t)

    def bay(self, degrees: float) -> float:
        return float(np.interp(np.radians(degrees), self._t, self._u))

    def flat(self, u, d) -> np.ndarray:
        """Along the long and the short axis."""
        t, d = self.angle(u), np.asarray(d, float)
        n = np.stack([B * np.cos(t), A * np.sin(t)], -1)
        n /= np.linalg.norm(n, axis=-1, keepdims=True)
        return np.stack([A * np.cos(t), B * np.sin(t)], -1) - n * d[..., None]

    def turned(self, p, z) -> np.ndarray:
        p = np.asarray(p, float)
        x = self.x + p[..., 0] * np.cos(TURN) - p[..., 1] * np.sin(TURN)
        y = self.y + p[..., 0] * np.sin(TURN) + p[..., 1] * np.cos(TURN)
        return np.stack(np.broadcast_arrays(x, y, self.z + np.asarray(z, float)), -1)

    def __call__(self, u, d, z) -> np.ndarray:
        u, d, z = np.broadcast_arrays(np.asarray(u, float), np.asarray(d, float), np.asarray(z, float))
        return self.turned(self.flat(u, d), z)

    def width(self, u, d):
        """Width of one bay in metres."""
        t = self.angle(u)
        bend = A * B / (A**2 * np.sin(t) ** 2 + B**2 * np.cos(t) ** 2) ** 1.5
        return self.around / BAYS * (1 - np.asarray(d) * bend)

    # Local axes: x to the right seen from the face of a wall, y into the wall, z up.
    def ring(self, u, d):
        w = self.width(u, d)
        return lambda x, y, z: self(u + np.asarray(x) / w, d + np.asarray(y), z)

    def across(self, u, d):
        """For a wall that runs inward and faces the way the bays are counted."""
        w = self.width(u, d)
        return lambda x, y, z: self(u - np.asarray(y) / w, d + np.asarray(x), z)

    def gate(self, u, v=0.0):
        """Straight inward along an axis: x sideways, y inward."""
        start, side = self.flat(float(u), 0.0), self.flat(u + 0.01, 0.0) - self.flat(u - 0.01, 0.0)
        side = side / np.linalg.norm(side)
        inward = np.array([-side[1], side[0]])
        return lambda x, y, z: self.turned(start + (np.asarray(x, float) + v)[..., None] * side + np.asarray(y, float)[..., None] * inward, z)

    def fin(self, u):
        """A radial wall: x across, y inward."""
        return lambda x, y, z: self(u + np.asarray(x) / self.width(u, y), y, z)

    def outline(self, d: float, count: int = 160) -> np.ndarray:
        return self(np.arange(count) * BAYS / count, d, 0.0)[:, :2]


class Builder:
    def __init__(self, oval: Oval, detail: bool = True):
        self.oval, self.detail, self.mesh = oval, detail, Mesh()
        self.random = np.random.default_rng(80)

    def shade(self, colour, spread: float = 0.09):
        k = self.random.normal(1, spread)
        warm = self.random.normal(0, spread * 0.25)
        return tuple(float(np.clip(c * k * w, 0.02, 0.8)) for c, w in zip(colour, (1 + warm, 1, 1 - warm)))

    # Basic pieces ------------------------------------------------------------------------

    def quads(self, at, corners, surface, colour, **options) -> None:
        """corners has the shape (n, 4, 3), anticlockwise seen from outside."""
        c = np.asarray(corners, float).reshape(-1, 3)
        i = np.arange(0, len(c), 4)
        self.mesh.add(at(c[:, 0], c[:, 1], c[:, 2]), np.concatenate([np.c_[i, i + 1, i + 2], np.c_[i, i + 2, i + 3]]), surface, colour, **options)

    @staticmethod
    def _opening(hole):
        r, sill, spring, steps = hole
        if not steps:
            return np.array([-r, r]), np.array([spring, spring], float)
        a = np.linspace(np.pi, 0, steps + 1)
        return r * np.cos(a), spring + r * np.sin(a)

    def wall(self, at, x0, x1, low, top, thick, surface, colour, hole=None, back=None, inner=None, cap=False, ends=(False, False), **options) -> None:
        """An upright wall with its face on y = 0. top and thick may be functions of x.

        hole = (half width, sill, spring line, steps) is an opening around x = 0: an arch, or a flat lintel when steps is 0.
        """
        rise = lambda x: np.array(np.broadcast_to(top(x) if callable(top) else top, np.shape(x)), float)
        deep = lambda x: np.array(np.broadcast_to(thick(x) if callable(thick) else thick, np.shape(x)), float)
        back, inner = back or (surface, colour), inner or back or (surface, colour)
        strips = []

        def strip(xs, lows, highs):
            for i in range(len(xs) - 1):
                if highs[i] > lows[i] + 1e-3 or highs[i + 1] > lows[i + 1] + 1e-3:
                    strips.append((xs[i], xs[i + 1], lows[i], lows[i + 1], highs[i], highs[i + 1]))

        def plain(a, b):
            xs = np.linspace(a, b, max(2, int(np.ceil((b - a) / 3.6)) + 1))
            strip(xs, np.full(len(xs), float(low)), np.maximum(rise(xs), low))

        if hole:
            ax, az = self._opening(hole)
            plain(x0, ax[0])
            plain(ax[-1], x1)
            if hole[1] > low:
                strip(ax, np.full(len(ax), float(low)), np.full(len(ax), float(hole[1])))
            strip(ax, az, np.maximum(rise(ax), az))
        else:
            plain(x0, x1)
        xa, xb, la, lb, ha, hb = np.array(strips, float).T
        o, ta, tb = np.zeros_like(xa), deep(xa), deep(xb)
        stack = lambda *p: np.stack([np.stack(q, -1) for q in p], 1)
        self.quads(at, stack((xa, o, la), (xb, o, lb), (xb, o, hb), (xa, o, ha)), surface, colour, **options)
        self.quads(at, stack((xb, tb, lb), (xa, ta, la), (xa, ta, ha), (xb, tb, hb)), *back, **options)
        if cap:
            open_top = np.isclose(ha, rise(xa)) | np.isclose(hb, rise(xb))
            self.quads(at, stack((xa, o, ha), (xb, o, hb), (xb, tb, hb), (xa, ta, ha))[open_top], *inner, **options)
        if hole:
            px, pz = np.r_[-hole[0], hole[0], ax[::-1]], np.r_[hole[1], hole[1], az[::-1]]
            qx, qz = np.roll(px, -1), np.roll(pz, -1)
            keep = np.ones(len(px), bool)
            keep[0] = hole[1] > low
            z = np.zeros_like(px)
            self.quads(at, stack((px, z, pz), (qx, z, qz), (qx, deep(qx), qz), (px, deep(px), pz))[keep], *inner, **options)
        for x, wanted, flip in ((x0, ends[0], False), (x1, ends[1], True)):
            h, t = float(rise(np.array([x]))[0]), float(deep(np.array([x]))[0])
            if wanted and h > low:
                corners = [(x, t, low), (x, 0, low), (x, 0, h), (x, t, h)]
                self.quads(at, [corners[::-1] if flip else corners], *inner, **options)

    def box(self, at, x0, x1, y0, y1, z0, z1, surface, colour, back=False, **options) -> None:
        faces = [[(x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1)], [(x0, y1, z0), (x0, y0, z0), (x0, y0, z1), (x0, y1, z1)], [(x1, y0, z0), (x1, y1, z0), (x1, y1, z1), (x1, y0, z1)],
                 [(x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)], [(x0, y1, z0), (x1, y1, z0), (x1, y0, z0), (x0, y0, z0)]]
        if back:
            faces.append([(x1, y1, z0), (x0, y1, z0), (x0, y1, z1), (x1, y1, z1)])
        self.quads(at, faces, surface, colour, **options)

    def moulding(self, at, x0, x1, profile, surface, colour, ends=(False, False), steps=2) -> None:
        """Sweep a profile [(distance in front of the wall, height), ...], listed upwards."""
        p, xs, faces = np.asarray(profile, float), np.linspace(x0, x1, steps + 1), []
        for (out, z), (out2, z2) in zip(p[:-1], p[1:]):
            for a, b in zip(xs[:-1], xs[1:]):
                faces.append([(a, -out, z), (b, -out, z), (b, -out2, z2), (a, -out2, z2)])
            if ends[1]:
                faces.append([(x1, -out, z), (x1, 0, z), (x1, 0, z2), (x1, -out2, z2)])
            if ends[0]:
                faces.append([(x0, 0, z), (x0, -out, z), (x0, -out2, z2), (x0, 0, z2)])
        self.quads(at, faces, surface, colour, solid=False)

    def column(self, at, x, y, profile, surface, colour, segments=8) -> None:
        """The front half of a round column."""
        p = np.asarray(profile, float)
        a = np.linspace(-0.12 * np.pi, 1.12 * np.pi, segments + 1)
        r, z = np.repeat(p[:, 0], segments + 1), np.repeat(p[:, 1], segments + 1)
        turn = np.tile(a, len(p))
        row, col = np.meshgrid(np.arange(len(p) - 1), np.arange(segments), indexing="ij")
        i, n = (row * (segments + 1) + col).ravel(), segments + 1
        uv = np.stack([-turn * p[:, 0].max(), z], -1)
        self.mesh.add(at(x + r * np.cos(turn), y - r * np.sin(turn), z), np.concatenate([np.c_[i + 1, i, i + n], np.c_[i + 1, i + n, i + n + 1]]), surface, colour, uv=uv, smooth=True)

    def rib(self, at, depths, tops, low, thick, surface, colour, ends=(True, True)) -> None:
        """A wall along y around x = 0 with a stepped or sloping top."""
        d, t, h = np.asarray(depths, float), np.maximum(np.asarray(tops, float), low), thick / 2
        faces = []
        for a, b, ta, tb in zip(d[:-1], d[1:], t[:-1], t[1:]):
            faces += [[(h, a, low), (h, b, low), (h, b, tb), (h, a, ta)], [(-h, b, low), (-h, a, low), (-h, a, ta), (-h, b, tb)], [(-h, a, ta), (h, a, ta), (h, b, tb), (-h, b, tb)]]
        if ends[1]:
            faces.append([(h, d[-1], low), (-h, d[-1], low), (-h, d[-1], t[-1]), (h, d[-1], t[-1])])
        if ends[0]:
            faces.append([(-h, d[0], low), (h, d[0], low), (h, d[0], t[0]), (-h, d[0], t[0])])
        self.quads(at, faces, surface, colour)

    # Vaults and floors, in (bay, depth, height) ------------------------------------------------

    def floor(self, u0, u1, d0, d1, z, surface, colour, steps=1, **options) -> None:
        us = np.linspace(u0, u1, steps + 1)
        self.quads(self.oval, [[(a, d0, z), (b, d0, z), (b, d1, z), (a, d1, z)] for a, b in zip(us[:-1], us[1:])], surface, colour, **options)

    def corridor(self, u0, u1, d0, d1, spring, rise, colour, steps=2) -> None:
        """Barrel vault over a corridor that follows the ring."""
        b = np.linspace(0, np.pi, 7 if self.detail else 3)
        d, z, us = (d0 + d1) / 2 - (d1 - d0) / 2 * np.cos(b), spring + rise * np.sin(b), np.linspace(u0, u1, steps + 1)
        self.quads(self.oval, [[(p, d[k], z[k]), (p, d[k + 1], z[k + 1]), (q, d[k + 1], z[k + 1]), (q, d[k], z[k])] for p, q in zip(us[:-1], us[1:]) for k in range(len(b) - 1)], "brick", colour)

    def wedge(self, left, right, depths, springs, tops, surface, colour, below, rise=0.45, ends=(False, True)) -> None:
        """Vault between two radial walls, with a flat or sloping top. left and right give the bay position at a depth."""
        b = np.linspace(0, np.pi, 7 if self.detail else 4)
        e, lift = -np.cos(b), np.sin(b)
        rows = []
        for d, s, t in zip(depths, springs, tops):
            u0, u1 = left(d), right(d)
            wide = (u1 - u0) * float(self.oval.width((u0 + u1) / 2, d))
            inset = min(0.35, wide * 0.1) / max(wide, 0.1) * (u1 - u0)
            crown = min(rise * wide, t - s - 0.35)
            rows.append((np.interp(e, [-1, 1], [u0 + inset, u1 - inset]), d, s + max(crown, 0.2) * lift, u0, u1, t))
        under, over = [], []
        for (u, d, z, l, r, t), (u2, d2, z2, l2, r2, t2) in zip(rows[:-1], rows[1:]):
            under += [[(u[k], d, z[k]), (u2[k], d2, z2[k]), (u2[k + 1], d2, z2[k + 1]), (u[k + 1], d, z[k + 1])] for k in range(len(b) - 1)]
            m, m2 = (l + r) / 2, (l2 + r2) / 2
            over += [[(l, d, t), (m, d, t), (m2, d2, t2), (l2, d2, t2)], [(m, d, t), (r, d, t), (r2, d2, t2), (m2, d2, t2)]]
        faces = []
        if ends[1]:
            u, d, z, l, r, t = rows[-1]
            faces += [[(u[k + 1], d, z[k + 1]), (u[k], d, z[k]), (u[k], d, t), (u[k + 1], d, t)] for k in range(len(b) - 1)]
        if ends[0]:
            u, d, z, l, r, t = rows[0]
            faces += [[(u[k], d, z[k]), (u[k + 1], d, z[k + 1]), (u[k + 1], d, t), (u[k], d, t)] for k in range(len(b) - 1)]
        self.quads(self.oval, under, "brick", below)
        self.quads(self.oval, over, surface, colour)
        if faces:
            self.quads(self.oval, faces, "brick", below)

    # Layout -------------------------------------------------------------------------------

    def edge_of_gate(self, axis: int, side: int, v: float = GATE + 0.45):
        """Bay position of the wall beside a passage, which runs straight while the bays narrow."""
        return lambda d: axis + side * v / self.oval.width(axis, d)

    def cells(self, depth: float, least: float = 0.0) -> list[tuple]:
        """Rooms between the four passages, as (left, right, bay). Narrow rooms are joined in pairs."""
        found = []
        for axis in range(0, BAYS, BAYS // 4):
            start, stop = self.edge_of_gate(axis, 1), self.edge_of_gate(axis + BAYS // 4, -1)
            edges, last = [start], start(depth)
            for e in np.arange(axis + 0.5, axis + BAYS // 4, 1.0):
                w = float(self.oval.width(e, depth))
                if (e - last) * w >= max(least, 1.9) and (stop(depth) - e) * w >= max(least, 1.9):
                    edges.append(lambda d, e=e: e)
                    last = e
            found += [(a, b, (a(depth) + b(depth)) / 2) for a, b in zip(edges, edges[1:] + [stop])]
        return found


DORIC = [(0.80, 0.1), (0.80, 0.28), (0.72, 0.42), (0.66, 0.5), (0.65, 3.0), (0.56, 7.55), (0.62, 7.62), (0.56, 7.7), (0.72, 8.0)]
SLIM = [(0.76, 0.0), (0.78, 0.18), (0.66, 0.3), (0.72, 0.42), (0.60, 0.55), (0.60, 2.6), (0.52, 6.75)]
IONIC = SLIM + [(0.60, 6.85), (0.66, 7.1), (0.60, 7.2)]
CORINTH = SLIM + [(0.56, 6.8), (0.58, 7.05), (0.72, 7.3), (0.62, 7.35), (0.80, 7.65)]


def entablature(z0: float, z1: float) -> list[tuple]:
    """Architrave, frieze and cornice between two heights."""
    h = z1 - z0
    return [(0, z0), (0.58, z0), (0.58, z0 + 0.16 * h), (0.64, z0 + 0.17 * h), (0.64, z0 + 0.31 * h), (0.74, z0 + 0.35 * h), (0.60, z0 + 0.37 * h), (0.60, z0 + 0.64 * h), (0.78, z0 + 0.70 * h),
            (0.82, z0 + 0.78 * h), (1.18, z0 + 0.82 * h), (1.26, z0 + 0.94 * h), (1.26, z1), (0, z1 + 0.06)]


def facade(b: Builder) -> None:
    """The outer wall: three storeys of arches between half columns, and the attic."""
    o, r = b.oval, b.random
    half = o.around / BAYS / 2
    steps = 12 if b.detail else 5
    # half width, sill, spring line, foot and head of the half columns, top of the storey
    storeys = [(2.10, 0.0, 4.95, 0.0, 8.0, 10.5), (2.10, 12.25, 16.6, 12.3, 19.9, 22.35), (2.10, 24.05, 28.4, 24.1, 31.8, 33.95)]
    reach = (LAST + 3, LAST + 2, LAST + 1)  # the brick buttress of 1827 at the west end steps up in three stages
    for i in range(FIRST, LAST + 4):
        at = o.ring(i, 0.0)
        for s, (w, sill, spring, foot, head, top) in enumerate(storeys):
            if i > reach[s]:
                continue
            modern = i > LAST
            surface, base = ("brick", BRICK) if modern else ("stone_blocks", TRAVERTINE)
            colour, low = b.shade(base), STOREYS[s]
            inside = ("stone_blocks", b.shade(TUFA))
            b.wall(at, -half, half, low, top, 2.3, surface, colour, hole=(w, sill, spring, steps), back=inside, inner=(surface, b.shade(base, 0.05)), ends=(i == FIRST, i == reach[s]))
            if i < FIRST + 2:  # walled up when the eastern buttress was built
                x, z = b._opening((w, sill, spring, steps))
                front = [[(x[k], 0.4, sill), (x[k + 1], 0.4, sill), (x[k + 1], 0.4, z[k + 1]), (x[k], 0.4, z[k])] for k in range(len(x) - 1)]
                b.quads(at, front + [[(p, 1.9, q) for p, _, q in (f[1], f[0], f[3], f[2])] for f in front], "brick", b.shade(BRICK, 0.05))
            trim = b.shade(PALE if modern else TRAVERTINE, 0.06)
            stone = "stone"
            if b.detail:
                # moulded arch with its keystone, and the band it springs from
                q = np.linspace(np.pi, 0, steps + 1)
                ring = lambda radius, y: np.stack([radius * np.cos(q), np.full(len(q), y), spring + radius * np.sin(q)], -1)
                for r0, r1, y0, y1 in ((w, w + 0.34, -0.10, 0.0), (w + 0.34, w + 0.62, -0.18, 0.0)):
                    a, c, e, f = ring(r0, y0), ring(r1, y0), ring(r1, y1), ring(r0, y1)
                    b.quads(at, np.concatenate([np.stack([a[:-1], a[1:], c[1:], c[:-1]], 1), np.stack([c[:-1], c[1:], e[1:], e[:-1]], 1), np.stack([f[:-1], f[1:], a[1:], a[:-1]], 1)]), stone, trim, solid=False)
                for x0, x1 in ((-half + 0.6, -w), (w, half - 0.6)):
                    b.box(at, x0, x1, -0.2, 0.3, spring - 0.45, spring, stone, trim, solid=False)
                if s:  # plinths below the columns, with a rail between them
                    b.box(at, -half - 0.95, -half + 0.95, -0.95, 0.1, low + 0.05, foot, stone, trim, solid=False)
                    b.moulding(at, -half + 0.95, half - 0.95, [(0, foot - 0.3), (0.22, foot - 0.22), (0.22, foot - 0.02), (0, foot + 0.02)], stone, trim)
            shape = (DORIC, IONIC, CORINTH)[s]
            scale = (head - foot) / shape[-1][1]
            columns = [-half] + ([half] if i == reach[s] or i == LAST else [])
            for x in columns:
                tone = b.shade(BRICK if modern and s < 2 else TRAVERTINE, 0.07)
                b.column(at, x, -0.12, [(p, foot + z * scale) for p, z in shape], "brick" if modern and s < 2 else "stone", tone, segments=8 if b.detail else 3)
                b.box(at, x - 0.88, x + 0.88, -1.0, 0.1, head, head + 0.32, "stone", tone, solid=False)
                if s == 1 and b.detail:  # scrolls
                    for side in (-1, 1):
                        b.box(at, x + side * 0.72 - 0.17, x + side * 0.72 + 0.17, -0.98, 0.0, head - 0.5, head, "stone", tone, solid=False)
            b.moulding(at, -half, half, entablature(head + 0.32, top), "stone", trim, ends=(i == FIRST, i == reach[s]), steps=2)
            if b.detail and not modern:
                pits(b, at, half, w, low if s == 0 else foot, spring, 7 if s == 0 else 4)
    attic(b, half)
    at = o.ring(LAST + 1, 0.0)
    b.wall(at, -half, half, STOREYS[3], lambda x: STOREYS[3] + (STOREYS[4] - STOREYS[3]) * np.clip(1 - (np.asarray(x) + half) / 3.4, 0, 1) ** 0.8, 2.4, "brick", b.shade(BRICK), cap=True, ends=(True, False))
    wide = lambda x: 1.9 + 9.6 * np.clip((half * 1.9 - np.asarray(x)) / (half * 3.8), 0, 1)
    # The eastern buttress of 1807: one plain slope of brick from the ground to the cornice.
    b.wall(o.ring(1.55, -0.25), -half * 1.9, half * 1.9, 0.0, lambda x: 47.4 * np.clip((np.asarray(x) + half * 1.9) / (half * 3.8), 0, 1) ** 0.93, lambda x: wide(x) + 0.6, "brick", b.shade(BRICK, 0.03), cap=True, ends=(False, True))


def pits(b: Builder, at, half, w, low, high, count) -> None:
    """Holes left by the people who took the iron clamps."""
    faces = []
    for _ in range(count):
        side, size = b.random.choice([-1, 1]), b.random.uniform(0.07, 0.17)
        x, z = side * b.random.uniform(w + 0.2, half - 0.75), b.random.uniform(low + 0.8, high + 1.2)
        faces.append([(x - size, -0.015, z - size), (x + size, -0.015, z - size), (x + size * 0.8, -0.015, z + size), (x - size, -0.015, z + size * 0.8)])
    b.quads(at, faces, "stone", HOLE, solid=False)


def attic(b: Builder, half: float) -> None:
    o, r, low, top = b.oval, b.random, STOREYS[3], STOREYS[4]
    broken = {6: 45.6, 7: 45.3, 16: 46.4, 27: 46.2}
    for i in range(FIRST, LAST + 1):
        at, colour, trim = o.ring(i, 0.25), b.shade(PALE, 0.07), b.shade(PALE, 0.06)
        head = broken.get(i, top)
        inside = ("brick", b.shade(BRICK))
        if i % 2:  # a window high up in every second bay, a small one low down in the others
            b.wall(at, -half, half, low, head, 1.7, "stone_blocks", colour, hole=(0.85, 39.9, 42.0, 0), back=inside, cap=True, ends=(i == FIRST, i == LAST))
        else:
            b.wall(at, -half, half, low, head, 1.7, "stone_blocks", colour, hole=(0.45, 36.0, 36.9, 0), back=inside, cap=True, ends=(i == FIRST, i == LAST))
        b.moulding(at, -half, half, [(0, low), (0.35, low), (0.35, low + 1.5), (0.5, low + 1.6), (0.5, low + 1.8), (0, low + 1.9)] if i % 2 else [(0, low), (0.35, low), (0.35, low + 1.0), (0, low + 1.1)], "stone", trim, steps=1)
        for x in [-half] + ([half] if i == LAST else []):
            b.box(at, x - 0.55, x + 0.55, -0.28, 0.1, low + 1.0, 45.0, "stone", trim, solid=False)
            b.box(at, x - 0.75, x + 0.75, -0.45, 0.1, 44.1, 45.2, "stone", trim, solid=False)
        # Corbels that carried the masts of the awning
        for k in (-1, 0, 1):
            if r.random() < 0.93:
                x = k * half * 2 / 3
                b.box(at, x - 0.3, x + 0.3, -0.75, 0.1, 42.5, 43.3, "stone", trim, solid=False)
        for x0, x1 in ((-half, 0), (0, half)):
            if i in broken or r.random() < 0.1:
                b.moulding(at, x0, x1, [(0, 45.1), (0.3, 45.2), (0.3, 45.5), (0, 45.55)], "stone", trim, steps=1)
                continue
            b.moulding(at, x0, x1, [(0, 45.1), (0.30, 45.15), (0.30, 46.2), (0.55, 46.5), (1.15, 46.9), (1.25, 47.3), (1.25, 47.6), (0, top)], "stone", trim, ends=(True, True), steps=1)
            if b.detail:
                for k in range(3):
                    x = x0 + (k + 0.5) * half / 3
                    b.box(at, x - 0.18, x + 0.18, -1.0, 0.0, 46.25, 46.75, "stone", trim, solid=False)


def corridors(b: Builder) -> None:
    """The two vaulted walks behind the outer wall and the row of piers between them."""
    o, half = b.oval, b.oval.around / BAYS / 2
    for i in range(FIRST, LAST + 4):
        stone = b.shade(TUFA)
        u0, u1 = i - 0.5, i + 0.5
        levels = [(0.0, FLOOR_2)] + ([(FLOOR_2, FLOOR_3)] if i <= LAST + 2 else [])
        for low, top in levels:
            at, w = o.ring(i, 6.2), float(o.width(i, 6.2)) / 2
            b.wall(at, -w, w, low, top - 0.02, 1.7, "stone_blocks", stone, hole=(1.75, low, low + 4.4, 8 if b.detail else 4), ends=(i == FIRST, False))
            b.corridor(u0, u1, 2.2, 6.3, top - 4.6, 2.3, b.shade(MORTAR))
            b.corridor(u0, u1, 7.8, RING_B + 0.1, top - 4.7, 2.4, b.shade(MORTAR))
            b.floor(u0, u1, 0.4 if top > 20 else 2.0, RING_B + (2.0 if top < 20 else 0.3), top, "stone", b.shade(MORTAR, 0.05), steps=2)
    # Where the buttress ends, a wall with two arches closes the walks towards the west.
    for u, low, top, slope in ((LAST + 3.5, 0.0, 10.5, None), (LAST + 2.5, 10.5, 22.35, None)):
        for x0, x1, w in ((0.0, 6.9, 1.9), (6.9, RING_B + 0.4, 1.8)):
            mid = (x0 + x1) / 2 + (0.6 if x0 == 0 else 0)
            at = o.across(u, mid)
            b.wall(at, x0 - mid, x1 - mid, low, top + (1.0 if low else 1.7), 1.5, "brick", b.shade(BRICK, 0.05), hole=(w, low if not low else FLOOR_2, low + 5.0, 10 if b.detail else 4), cap=True, ends=(True, True))
        b.moulding(o.across(u, 0.0), -0.4, RING_B, [(0, top - 0.9), (0.4, top - 0.7), (0.4, top - 0.2), (0, top)], "stone", b.shade(PALE))
    b.wall(o.across(LAST + 1.5, 0.0), 0.0, 6.0, FLOOR_3, lambda x: 33.95 - 1.7 * np.asarray(x), 1.6, "brick", b.shade(BRICK), cap=True, ends=(True, True))


def ring_b_top(u: float) -> float:
    """Height of the second ring: the upper brick wall is gone at both ends of the long axis."""
    u = u % BAYS
    if 3 <= u < 14:
        return 24.6
    if 14 <= u < 35.4:
        return 32.5
    return 36.0 if 43.4 <= u < 74.6 else 26.6


def second_ring(b: Builder) -> None:
    """The ring that forms the outside of the building on the south, where the outer wall is lost."""
    o, r = b.oval, b.random
    for i in range(BAYS):
        axis = i % 20 == 0
        at, half = o.ring(i, RING_B), float(o.width(i, RING_B)) / 2
        outside = not FIRST <= i <= LAST + 2
        steps = 10 if b.detail else 5
        colour = b.shade(TRAVERTINE if outside else TUFA)
        inside, inner = ("brick", b.shade(TUFA)), ("stone_blocks", b.shade(TRAVERTINE))
        wide = min(half - 0.75, GATE if axis else 2.0)
        ends = (False, False)
        b.wall(at, -half, half, 0.0, 10.8, 1.8, "stone_blocks", colour, hole=(wide, 0.0, 7.1 - wide, steps), back=inside, inner=inner)
        sill = FLOOR_2 + (1.0 if outside else 0.0)
        b.wall(at, -half, half, 10.8, 21.6, 1.8, "stone_blocks", b.shade(TRAVERTINE if outside else TUFA), hole=(wide, sill, 19.2 - wide, steps), back=inside, inner=inner)
        top = ring_b_top(i)
        ragged = lambda x, top=top, i=i: top + (0.0 if top > 30 else 0.9 * np.sin(np.asarray(x) * 2.1 + i * 1.7) + 0.5 * np.sin(np.asarray(x) * 5.3 + i))
        middle = min(top, 28.2)
        upper = (1.6, 23.0, 25.2, steps) if (outside and i % 3 == 1) or (not outside and top > 30) else None
        rough = b.shade(TRAVERTINE if outside and r.random() < 0.35 else BRICK)
        final = middle == top
        b.wall(at, -half, half, 21.6, ragged if final else middle, 1.7, "stone_blocks" if rough[2] > 0.18 else "brick", rough, hole=upper if not final or top > 28 else None, back=inside, cap=final, ends=(ring_b_top(i - 1) != top, ring_b_top(i + 1) != top))
        if not final:
            window = (0.75, 30.2, 32.9, 0) if top > 34 and i % 2 else (0.6, 29.4, 31.0, 0) if top < 34 else None
            b.wall(at, -half, half, middle, top, 1.6, "brick", b.shade(BRICK, 0.06), hole=window, cap=True, ends=(ring_b_top(i - 1) != top, ring_b_top(i + 1) != top))
        if not outside:
            continue
        # Bare stone piers in front of the brick
        for x in (-half,):
            stone, high = b.shade(PALE, 0.08), r.uniform(23.0, 27.5) if top > 34 else r.uniform(20.0, 23.0)
            b.box(at, x - 0.85, x + 0.85, -0.32, 0.1, 0.0, 10.3, "stone_blocks", stone)
            b.box(at, x - 0.75, x + 0.75, -0.25, 0.1, 10.9, high, "stone_blocks", stone, solid=False)
        if b.detail:
            for x0, x1 in ((-half, 0), (0, half)):
                if r.random() < 0.75:
                    b.moulding(at, x0, x1, [(0, 10.1), (0.35, 10.25), (0.45, 10.75), (0.3, 10.95), (0, 11.0)], "stone", b.shade(PALE), ends=(True, True), steps=1)
            b.box(at, -half, -wide, -0.12, 0.1, 7.1 - wide - 0.4, 7.1 - wide, "stone", colour, solid=False)
            b.box(at, wide, half, -0.12, 0.1, 7.1 - wide - 0.4, 7.1 - wide, "stone", colour, solid=False)
            pits(b, at, half + 0.55, wide, 0.0, 6.0, 9)
            pits(b, at, half + 0.55, wide, 11.0, 19.0, 9)


def upper_seats(b: Builder) -> None:
    """Rooms between the second ring and the terrace, with the finger-like walls that carried the seats."""
    o, r, back = b.oval, b.random, RING_B + 1.7
    cells = b.cells(20.0, 2.4)
    taken = {k + n for k in STAIRS for n in (0, 1)}
    for left, right, middle in cells:
        bay = int(round(middle))
        north = 2 < bay < 37
        # First edge of each room: a radial wall, unless a passage runs there
        u = left(20.0)
        if abs(u * 2 - round(u * 2)) < 1e-9 and round(u * 2) % 2:
            head = min(ring_b_top(u), 28.5) - r.uniform(0.3, 2.5) - (0 if north else 0.8)
            foot = r.uniform(15.6, 18.4)
            k = int(round(u - 0.5))
            thick = 1.25
            depths = np.array([back, 16.4, 18.6, 20.8, 22.6, 23.8])
            tops = head + (foot - head) * ((depths - back) / (23.8 - back)) ** 0.9 + r.normal(0, 0.45, 6)
            colour = b.shade(TUFA, 0.12)
            if k in STAIRS or k - 1 in STAIRS or k + 1 in STAIRS:
                tops[0] = tops[1] = FLOOR_2 - 0.04
                depths = np.insert(depths, 2, 16.45)
                tops = np.insert(tops, 2, 24.5)
            ground_end = 25.0 if k in STAIRS else RING_C + 0.1
            b.rib(o.fin(u), depths, tops, 0.0, thick, "brick", colour)
            b.rib(o.fin(u), [23.8, ground_end], [FLOOR_2 - 0.04] * 2, 0.0, thick, "brick", colour)
        below, paving = b.shade(MORTAR, 0.06), b.shade(MORTAR, 0.06)
        stair = bay if bay in taken else None
        if stair is not None and stair - 1 in STAIRS:  # open above the second flight
            b.wedge(left, right, [back, 15.5], [7.4, 7.4], [FLOOR_2] * 2, "stone", paving, below)
            b.wedge(left, right, [24.0, RING_C + 0.1], [8.7, 8.7], [FLOOR_2] * 2, "stone", paving, below, ends=(True, False))
            flight(b, left, right, 25.2, 5.55, 15.5, FLOOR_2)
            landing(b, left, right, 25.2, RING_C + 0.1, 5.55)
            w = float(o.width(bay, 24.0))
            b.box(o.ring(bay, 24.0), -w / 2 + 0.6, w / 2 - 0.6, 0.0, 0.3, FLOOR_2, FLOOR_2 + 0.95, "brick", b.shade(BRICK), back=True)
        else:
            b.wedge(left, right, [back, 21.0, RING_C + 0.1], [7.2, 7.2, 7.2 if stair is None else 9.2], [FLOOR_2] * 3, "stone", paving, below)
            if stair is not None:
                flight(b, left, right, 14.4, PAVE, 25.2, 5.55)
                landing(b, left, right, 25.2, RING_C + 0.1, 5.55)
        if stair is None or stair in STAIRS:
            # What is left of the vault that carried the upper seats
            reach = r.choice([16.2, 18.0, 20.5, 23.0], p=[0.15, 0.25, 0.3, 0.3] if north else [0.3, 0.3, 0.25, 0.15])
            head = min(ring_b_top(middle), 28.0) - 1.6
            slope = lambda d: head + (16.6 - head) * (d - back) / (23.8 - back)
            depths = np.linspace(back, reach, 3)
            b.wedge(left, right, depths, [max(slope(d) - 4.6, FLOOR_2 + 1.2) for d in depths], [slope(d) - 0.7 + r.normal(0, 0.12) for d in depths], "concrete", b.shade(MORTAR, 0.1), b.shade(TUFA))


def flight(b: Builder, left, right, d0, z0, d1, z1) -> None:
    """A straight stair. The player walks on a slope through the inner corners of the steps."""
    inset = lambda f, s: (lambda d: f(d) + s * 0.62 / b.oval.width(f(d), d))
    l, r = inset(left, 1), inset(right, -1)
    u = [[(l(d0), d0, z0), (r(d0), d0, z0), (r(d1), d1, z1), (l(d1), d1, z1)]]
    if d1 < d0:
        u = [q[::-1] for q in u]
    b.quads(b.oval, u, "stone", MORTAR)
    b.quads(b.oval, [[(x, y, z - 0.5) for x, y, z in q[::-1]] for q in u], "brick", MORTAR)
    count = int(round(abs(z1 - z0) / 0.19)) if b.detail else 0
    treads = []
    for k in range(count):
        a, c = d0 + (d1 - d0) * k / count, d0 + (d1 - d0) * (k + 1) / count
        z, h = z0 + (z1 - z0) * k / count, (z1 - z0) / count
        tread, riser = [(l(a), a, z + h), (r(a), a, z + h), (r(c), c, z + h), (l(c), c, z + h)], [(l(a), a, z - 0.1), (r(a), a, z - 0.1), (r(a), a, z + h), (l(a), a, z + h)]
        treads += [tread, riser] if d1 > d0 else [tread[::-1], [riser[1], riser[0], riser[3], riser[2]]]
    if treads:
        b.quads(b.oval, treads, "stone", b.shade(PALE, 0.03), solid=False)


def landing(b: Builder, left, right, d0, d1, z) -> None:
    b.quads(b.oval, [[(left(d0), d0, z), (right(d0), d0, z), (right(d1), d1, z), (left(d1), d1, z)], [(left(d1), d1, z - 0.4), (right(d1), d1, z - 0.4), (right(d0), d0, z - 0.4), (left(d0), d0, z - 0.4)]], "stone", MORTAR)


def lower_seats(b: Builder) -> None:
    """The terrace wall, the lower ring of walls and seats, and the edge of the arena."""
    o, r = b.oval, b.random
    steps = 8 if b.detail else 4
    for left, right, middle in b.cells(RING_C, 2.4):
        near_east = min(middle % BAYS, -middle % BAYS) < 4.5
        half = (right(RING_C) - left(RING_C)) / 2 * float(o.width(middle, RING_C))
        surface, base = ("plaster", PLASTER) if near_east else ("brick", BRICK)
        wide = min(1.45, half - 0.5)
        b.wall(o.ring(middle, RING_C), -half, half, 0.0, FLOOR_2 + 1.05, 1.2, "brick", b.shade(BRICK), hole=(wide, 0.0, 3.1, steps), back=(surface, b.shade(base, 0.05)), inner=("brick", b.shade(BRICK)), cap=True)
        if near_east and b.detail:
            b.quads(o.ring(middle, RING_C + 1.21), [[(0.45, 0, 6.6), (-0.45, 0, 6.6), (-0.45, 0, 8.2), (0.45, 0, 8.2)]], "stone", HOLE, solid=False)
    solid_from, solid_to = o.bay(49), o.bay(140)
    for left, right, middle in b.cells(RING_D, 2.9):
        half = (right(RING_D) - left(RING_D)) / 2 * float(o.width(middle, RING_D))
        whole = solid_from < middle < solid_to and abs(middle - 20) > 1.2
        wide = min(1.25, half - 0.55)
        top = 5.4 if whole else r.uniform(4.4, 5.6)
        jag = r.uniform(0, 6)
        b.wall(o.ring(middle, RING_D), -half, half, 0.0, lambda x: top + (0.0 if whole else 0.35 * np.sin(np.asarray(x) * 2.3 + jag)), 1.1, "brick", b.shade(BRICK if r.random() < 0.6 else TUFA), hole=(wide, 0.0, 2.35, steps), cap=True)
        u, depths = left(36.0), np.array([32.4, 34.5, 36.8, 39.2, 41.0, RING_D + 0.1])
        if abs(u * 2 - round(u * 2)) < 1e-9 and round(u * 2) % 2:
            tops = 10.4 + (5.2 - 10.4) * (depths - 32.4) / (RING_D - 32.4) + r.normal(0, 0.3, 6) + r.uniform(-0.8, 0.5)
            if whole:
                tops = 9.9 + (4.9 - 9.9) * (depths - 32.4) / (RING_D - 32.4)
            b.rib(o.fin(u), depths, tops, 0.0, min(1.0, half * 0.5), "brick", b.shade(TUFA, 0.12))
        if whole:
            b.wedge(left, right, [31.6, 36.8, RING_D + 0.6], [6.2, 4.6, 3.0], [11.0, 8.3, 5.5], "concrete", b.shade(MORTAR, 0.05), b.shade(TUFA), ends=(True, True))
        elif r.random() < 0.75:
            reach = r.uniform(35.0, 40.5)
            slope = lambda d: 9.6 + (4.7 - 9.6) * (d - 32.4) / (RING_D - 32.4)
            b.wedge(left, right, [32.4, reach], [slope(32.4) - 3.0, max(slope(reach) - 2.8, 2.6)], [slope(32.4), slope(reach)], "concrete", b.shade(MORTAR, 0.1), b.shade(TUFA), ends=(True, True))
    # Low remains of the walls behind the podium
    seat_block = lambda u: 74.2 < u % BAYS < 78.6
    podium = (o.bay(67), o.bay(148))
    for left, right, middle in b.cells(46.5, 2.6):
        half = (right(46.5) - left(46.5)) / 2 * float(o.width(middle, 46.5))
        if podium[0] < middle < podium[1] and abs(middle - 20) > 1.0:
            b.wall(o.ring(middle, 47.4), -half, half - 0.9, 0.0, lambda x: 2.7 + 0.25 * np.sin(np.asarray(x) * 1.9 + middle), 1.3, "brick", b.shade(BRICK), cap=True, ends=(True, True))
        elif not seat_block(middle) and r.random() < 0.6:
            size, high = half * r.uniform(0.35, 0.65), r.uniform(0.9, 2.2)
            b.wall(o.ring(middle, 45.9), -size, size, 0.0, lambda x: high + 0.3 * np.sin(np.asarray(x) * 2.7 + middle), r.uniform(0.9, 1.6), "brick", b.shade(BRICK), cap=True, ends=(True, True))
    for k in range(6):  # seats rebuilt in white stone
        d = 43.6 + k * 0.85
        b.quads(o, [f for u in np.arange(74.5, 78.5, 0.5) for z in [2.9 - k * 0.45] for f in ([(u, d, z), (u + 0.5, d, z), (u + 0.5, d + 0.85, z), (u, d + 0.85, z)], [(u + 0.5, d + 0.85, 0), (u, d + 0.85, 0), (u, d + 0.85, z), (u + 0.5, d + 0.85, z)])], "marble", (0.45, 0.41, 0.34))
    b.quads(o, [f for u, side in ((74.5, 0), (78.5, 1)) for k in range(6) for d, z in [(43.6 + k * 0.85, 2.9 - k * 0.45)] for f in [[(u, d + 0.85, 0), (u, d, 0), (u, d, z), (u, d + 0.85, z)][:: 1 if side == 0 else -1]]], "marble", (0.45, 0.41, 0.34))


def gates(b: Builder) -> None:
    """The four passages on the axes, open from the square to the arena."""
    o = b.oval
    back = RING_B + 1.7
    for axis in range(0, BAYS, BAYS // 4):
        for side in (-1, 1):
            at = o.gate(axis, side * (GATE + 0.45))
            b.rib(at, [back, 20.0, RING_C + 1.2, RING_C + 1.25, 33.0, 38.0, RING_D + 1.1], [FLOOR_2 - 0.04, FLOOR_2 - 0.04, FLOOR_2 - 0.04, 9.6, 8.6, 6.4, 4.6], 0.0, 0.9, "brick", b.shade(BRICK))
        at = o.gate(axis)
        q = np.linspace(0, np.pi, 9)
        x, z = -GATE * np.cos(q), 6.4 + GATE * np.sin(q)
        faces = [[(x[k], back, z[k]), (x[k], RING_C + 1.2, z[k]), (x[k + 1], RING_C + 1.2, z[k + 1]), (x[k + 1], back, z[k + 1])] for k in range(8)]
        faces += [[(x[k + 1], RING_C + 1.2, z[k + 1]), (x[k], RING_C + 1.2, z[k]), (x[k], RING_C + 1.2, FLOOR_2 + 1.05), (x[k + 1], RING_C + 1.2, FLOOR_2 + 1.05)] for k in range(8)]
        faces += [[(-GATE - 0.9, RING_C, FLOOR_2), (GATE + 0.9, RING_C, FLOOR_2), (GATE + 0.9, RING_C, FLOOR_2 + 1.05), (-GATE - 0.9, RING_C, FLOOR_2 + 1.05)], [(-GATE - 0.9, RING_C, FLOOR_2 + 1.05), (GATE + 0.9, RING_C, FLOOR_2 + 1.05), (GATE + 0.9, RING_C + 1.2, FLOOR_2 + 1.05), (-GATE - 0.9, RING_C + 1.2, FLOOR_2 + 1.05)]]
        b.quads(at, faces, "brick", b.shade(BRICK))
        b.quads(at, [[(-GATE - 0.9, back, FLOOR_2), (GATE + 0.9, back, FLOOR_2), (GATE + 0.9, RING_C + 0.1, FLOOR_2), (-GATE - 0.9, RING_C + 0.1, FLOOR_2)]], "stone", MORTAR)


def arena(b: Builder) -> None:
    """The open cellar, the rebuilt part of the floor, and the paving."""
    o, r = b.oval, b.random
    us = np.linspace(-20, 20, 4001)
    end = float(us[np.abs(o.flat(us, ARENA)[:, 0] - FLOOR_EDGE + 100 * (us < 0)).argmin()])
    corner = o.flat(end, ARENA)
    rim = np.concatenate([np.linspace(-end, end, 25), np.linspace(end, BAYS - end, 113)[1:]])
    for a, c in zip(rim[:-1], rim[1:]):
        open_side = c <= end + 1e-9
        m, w = (a + c) / 2, float(o.width((a + c) / 2, ARENA - 0.5))
        x = (c - a) / 2 * w
        b.wall(o.ring(m, ARENA - 0.5), -x, x, PIT - 0.2, 0.0 if open_side else 1.0, 0.5, "brick", b.shade(BRICK, 0.07), cap=not open_side)
        b.mesh.add(np.concatenate([o.turned([[0.0, 0.0]], PIT), o([a, c], ARENA, PIT)]), [[0, 1, 2]], "concrete", (0.20, 0.165, 0.115))
        b.floor(a, c, RING_D + 1.0, ARENA, PAVE, "stone", b.shade((0.34, 0.28, 0.20), 0.03))
    # Floor of the arena at the east end
    line = o.flat(np.linspace(-end, end, 41), ARENA)
    outline = o.turned(line, 0.0)[:, :2]
    b.mesh.prism(outline, o.z - 0.6, o.z + PAVE + 0.01, "concrete", SAND, bottom=True)
    edge = lambda x, y, z: o.turned(np.stack([FLOOR_EDGE + np.asarray(y, float), -np.asarray(x, float)], -1), z)  # seen from the west
    reach = float(abs(corner[1]))
    b.wall(edge, -reach, reach, PIT - 0.1, -0.6, 0.8, "brick", BRICK, hole=(1.6, PIT, PIT + 2.8, 8))
    gap = (-19.4, -17.4)  # the stair down, on the north side
    for x0, x1 in ((-reach + 0.3, gap[0]), (gap[1], reach - 0.3)):
        for z in (0.55, 1.05):
            b.box(edge, x0, x1, 0.15, 0.21, z, z + 0.05, "painted_metal", IRON, back=True)
        count = max(1, int((x1 - x0) / 1.6))
        for x in np.linspace(x0, x1, count + 1):
            b.box(edge, x - 0.03, x + 0.03, 0.15, 0.21, 0.0, 1.1, "painted_metal", IRON, back=True)
    run = 11.0
    down = lambda x, y, z: o.turned(np.stack([FLOOR_EDGE - np.asarray(y, float), -np.asarray(x, float)], -1), z)
    slope = [[(gap[0], run, PIT), (gap[1], run, PIT), (gap[1], 0, PAVE), (gap[0], 0, PAVE)]]
    b.quads(down, slope, "wood", (0.2, 0.13, 0.08))
    b.quads(down, [slope[0][::-1]], "wood", (0.2, 0.13, 0.08))
    keep_out = rectangle(FLOOR_EDGE - run - 0.5, 16.9, FLOOR_EDGE + 1, 20.0)
    inside = Polygon(o.flat(np.linspace(0, BAYS, 161)[:-1], ARENA + 1.0)).intersection(rectangle(-60, -60, FLOOR_EDGE - 0.3, 60)).difference(keep_out)
    for text in CELLAR.split(";"):
        rings = [np.array([p.split(",") for p in ring.split()], float) / 10 + (1.3, -4.4) for ring in text.strip().split("/")]
        shape = Polygon(rings[0], rings[1:]).buffer(0).intersection(inside)
        for part in getattr(shape, "geoms", [shape]):
            if part.geom_type == "Polygon" and part.area > 0.5:
                top = -r.uniform(0.3, 1.1)
                b.mesh.prism(o.turned(np.array(part.exterior.coords)[:-1], 0)[:, :2], o.z + PIT - 0.1, o.z + top, "brick", b.shade(TUFA, 0.08), holes=[o.turned(np.array(h.coords)[:-1], 0)[:, :2] for h in part.interiors], top="stone", top_colour=b.shade(MORTAR))
    # Paving inside and around the building
    for i in range(BAYS):
        u0, u1 = i - 0.5, i + 0.5
        b.floor(u0, u1, 0.0, RING_D + 1.0, PAVE, "cobble", b.shade((0.27, 0.235, 0.185), 0.04), steps=2)
        b.floor(u0, u1, -15.0, 0.0, PAVE - 0.01, "cobble", b.shade(PAVING, 0.02), steps=2)
        if not FIRST - 2 <= i <= LAST + 3 and b.detail:  # white slabs mark the piers that are gone
            for d in (0.0, 6.2):
                w = 1.25 / float(o.width(i + 0.5, d))
                b.quads(o, [[(i + 0.5 - w, d, PAVE + 0.03), (i + 0.5 + w, d, PAVE + 0.03), (i + 0.5 + w, d + 2.3, PAVE + 0.03), (i + 0.5 - w, d + 2.3, PAVE + 0.03)]], "marble", b.shade((0.42, 0.39, 0.33), 0.05), solid=False)


def _oval(frame, ground) -> Oval:
    x, y = frame.to_local(*CENTRE)
    oval = Oval(float(x), float(y), 0.0)
    around = oval.outline(-6.0)
    oval.z = float(np.median(ground(around[:, 0], around[:, 1])))
    return oval


def site(frame, ground, features) -> list[dict]:
    global _place
    _place = oval = _oval(frame, ground)
    spots = np.concatenate([oval.outline(d) for d in (-4.0, -12.0, -20.0)])
    level = float(np.percentile(ground(spots[:, 0], spots[:, 1]), 25))
    # The ground of the cellar must not show through the walk around the arena.
    return [{"ring": oval.outline(-22.0).tolist(), "height": level, "fade": 45.0}, {"ring": oval.outline(ARENA - 2.0).tolist(), "height": level + PIT - 0.5, "fade": 2.0}]


def replaces(feature: dict) -> bool:
    if feature["kind"] not in ("building", "building:part"):
        return False
    if feature["tags"].get("name") == "Colosseo" or feature["type"] == "amphitheatre":
        return True
    middle = np.mean(np.asarray(feature["points"], float), axis=0)
    return _place is not None and bool(contains_xy(Polygon(_place.outline(-3.0)), *middle))


def _model(frame, ground, detail: bool) -> Mesh:
    b = Builder(_oval(frame, ground), detail)
    facade(b)
    corridors(b)
    second_ring(b)
    upper_seats(b)
    lower_seats(b)
    gates(b)
    arena(b)
    return b.mesh


def build(frame, ground, features) -> Mesh:
    return _model(frame, ground, True)


def build_far(frame, ground, features) -> Mesh:
    return _model(frame, ground, False)
