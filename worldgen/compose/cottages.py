"""Houses of the country with everything one sees from the road: roofs with eaves and gutters, windows that lie back in
the wall, doors with a step, foundations, chimneys. How they look follows the part of the world.

An outline is divided into rectangles, each with a gabled roof of its own. Wings run into the main house up to its ridge.
Drawn in the axes of the house: u along its long side, v across, z up.
"""

from __future__ import annotations

from dataclasses import dataclass, replace

import numpy as np
from shapely.geometry import LineString, Polygon, box
from shapely.geometry.polygon import orient
from shapely.ops import unary_union

from ..landmarks import _hsinchu_parts as parts
from ..mesh import Mesh


@dataclass(frozen=True)
class Look:
    walls: tuple  # (surface, colours) to choose from
    roofs: tuple
    pitch: tuple = (24, 32)  # degrees
    eaves: float = 0.35  # how far the roof reaches beyond the walls, below and at the gables
    verge: float = 0.2
    plinth: float = 0.35
    window: tuple = (1.1, 1.25)
    bars: tuple = (2, 1)
    frame: str = "#e9e8e2"
    trim: float = 0.0  # width of the boards around windows
    shutters: tuple = ()
    chimney: tuple | None = ("brick", "#8f5a45")
    boards: bool = False  # white boards on corners and gables
    doors: tuple = ("#5a3a28", "#2f4a3c", "#6b2a22", "#33475c")
    spacing: float = 2.9  # metres of wall for one window
    storey: float = 2.75
    gate: bool = False  # windows high up, as in a stable


CORRUGATED = "#e8e6de #dedbd0 #e8e6de #d6d0bd #b9bcba #8a3a2e #c9a96a #59666e"
LOOKS = {
    "iceland": Look((("roof_metal", CORRUGATED), ("plaster", "#e3e0d6 #d8d3c5 #c9c7bf"), ("roof_metal", CORRUGATED)), (("roof_metal", "#7d2f27 #3f5a47 #6f7476 #35383a #7d2f27 #4c6072 #8b8f90"),), (24, 42), 0.28, 0.16, 0.45, trim=0.09, chimney=("plaster", "#c9c6bc"), boards=True),
    "nordic": Look((("wood", "#8a3527 #8a3527 #d9b061 #e6e3d8 #b9b7ad"),), (("roof_tiles", "#7e3f2e #4d4b49"), ("roof_metal", "#3a3d3f #7d3a30")), (27, 42), 0.35, 0.25, 0.4, trim=0.10, boards=True),
    "alpine": Look((("plaster", "#e6e1d5 #dcd5c4 #e6e1d5"), ("wood", "#6b4a33 #5a3d2a #7d5a3d")), (("roof_tiles", "#6b5348 #59504a #77594a"),), (20, 26), 1.05, 0.9, 0.4, (1.0, 1.15), shutters=("#3f5a47", "#6b4a33", "#7d3a30"), chimney=("plaster", "#cfc9ba")),
    "south": Look((("plaster", "#d9c29a #cfae80 #e0d5bd #c99f73 #d8b9a0"), ("stone_blocks", "#b3a48c #a69880")), (("roof_tiles", "#a8694a #9c6046 #b0785a"),), (17, 22), 0.35, 0.15, 0.1, (0.95, 1.3), shutters=("#3d5a45", "#6b4a35", "#7b7466"), chimney=("plaster", "#cbb899")),
    "japan": Look((("plaster", "#d9d3c4 #c4bba8 #e2dfd6 #a89f92 #8f8a80"), ("wood", "#5a4636 #6b5646")), (("roof_tiles", "#45494c #383b3e #55595c #5c4a40"),), (22, 27), 0.65, 0.45, 0.4, (1.6, 1.15), chimney=None, frame="#8b8d8c"),
    "russia": Look((("wood", "#8a7a5a #6f7f86 #b59a62 #5f7a6a"), ("brick", "#8f4f3a #a5664c")), (("roof_metal", "#4a6b55 #7a3b30 #7d8285 #5a6f86"),), (34, 42), 0.4, 0.3, 0.4, (0.9, 1.2), (2, 2), trim=0.12, boards=True),
    "america": Look((("wood", "#d9d6cc #c4c7c0 #9fb0b3 #cbb994 #8b9a86"),), (("roof_tiles", "#4a4846 #5c554e #3f4346"),), (27, 38), 0.4, 0.3, 0.4, (1.0, 1.4), (1, 2), trim=0.10, boards=True, chimney=("brick", "#7f4634")),
    "europe": Look((("plaster", "#e0dacb #d5c9b2 #cdbfa6 #dedbd3"), ("brick", "#8f4f3a #9c5a42 #a5664c")), (("roof_tiles", "#7e3f2e #8a4a36 #4d4b49 #5a5653"),), (37, 45), 0.42, 0.22, 0.3, (1.15, 1.3)),
    "taiwan": Look((("plaster", "#d8d4ca #c9c4b8 #cdbfa6 #c2cabd"), ("brick", "#9c5a42 #8f4f3a")), (("roof_tiles", "#8a4a36 #7e3f2e #5a5653"), ("roof_metal", "#4f7a68 #7b4a3c #5a6f86")), (20, 26), 0.5, 0.25, 0.25, (1.5, 1.2), chimney=None, frame="#a5a7a5", storey=3.1),
}
BARN = {"walls": (("roof_metal", "#c9ccc7 #a8aca6 #8f9496 #7d8a80 #d9d8d0"),), "pitch": (14, 20), "eaves": 0.2, "verge": 0.12, "trim": 0.0, "shutters": (), "chimney": None, "spacing": 5.5, "window": (1.4, 0.8), "bars": (2, 1), "boards": False, "gate": True, "storey": 3.6}
FOUNDATION, WHITE, DARK = parts.tone("#9a978f"), parts.tone("#e6e4dc"), (0.05, 0.05, 0.052)


def look_of(lat: float, lon: float) -> str:
    for name, south, north, west, east in (("iceland", 60, 68, -26, 0), ("nordic", 54.5, 72, 4, 32), ("taiwan", 21, 26.5, 117, 123), ("japan", 30, 46, 128, 147), ("alpine", 45.4, 48.0, 5.8, 16.0), ("south", 34, 45.4, -10, 30), ("russia", 48, 75, 27, 180), ("america", 24, 72, -170, -50)):
        if south <= lat <= north and west <= lon <= east:
            return name
    return "europe"


def rectangles(shape: Polygon) -> list[tuple] | None:
    """(u0, u1, v0, v1) that cover an outline along the axes, the main house first. None where it has other angles."""
    p = np.asarray(shape.exterior.coords)[:-1, :2]
    edge = np.abs(np.roll(p, -1, 0) - p)
    if np.hypot(*edge[edge.min(1) > 0.15 * edge.max(1)].T).sum() > 0.15 * shape.length:
        return None
    lines = []
    for k in (0, 1):
        value = np.sort(p[:, k])
        groups = np.split(value, np.nonzero(np.diff(value) > 0.7)[0] + 1)
        lines.append(np.array([g.mean() for g in groups]))
    u, v = lines
    if not (2 <= len(u) <= 14 and 2 <= len(v) <= 14):
        return None
    inside = np.array([[shape.intersection(box(a, c, b, d)).area > 0.5 * (b - a) * (d - c) for c, d in zip(v, v[1:])] for a, b in zip(u, u[1:])])
    size = np.outer(np.diff(u), np.diff(v))
    left, found = inside.copy(), []
    while (size * left).sum() > 0.04 * shape.area and len(found) < 6:
        best = None
        for i in range(len(u) - 1):
            for j in range(len(v) - 1):
                for k in range(i + 1, len(u)):
                    for l in range(j + 1, len(v)):
                        if not inside[i:k, j:l].all():
                            break
                        gain = (size[i:k, j:l] * left[i:k, j:l]).sum()
                        if gain > 0 and (best is None or gain > best[0] + 1e-6 or gain > best[0] - 1e-6 and size[i:k, j:l].sum() > best[1]):
                            best = gain, size[i:k, j:l].sum(), i, k, j, l
        if best is None:
            break
        _, _, i, k, j, l = best
        left[i:k, j:l] = False
        found.append((u[i], u[k], v[j], v[l]))
    whole = unary_union([box(a, c, b, d) for a, b, c, d in found]) if found else Polygon()
    if whole.is_empty or whole.geom_type != "Polygon" or whole.interiors or whole.intersection(shape).area < 0.9 * whole.union(shape).area:
        return None
    return found


@dataclass
class _Gable:
    """The roof over one rectangle. ridge: 0 when it runs along u, 1 along v."""
    rect: tuple
    ridge: int
    half: float
    slope: float
    ends: tuple = (True, True)  # which ends are open gables

    def height(self, p: np.ndarray) -> np.ndarray:
        """Above the eaves, -inf beside the rectangle."""
        across = p[:, 1 - self.ridge]
        a, b = self.rect[2 - 2 * self.ridge:4 - 2 * self.ridge]
        c, d = self.rect[2 * self.ridge:2 * self.ridge + 2]
        along = p[:, self.ridge]
        rise = (self.half - np.abs(across - (a + b) / 2)) * self.slope
        return np.where((rise > -0.01) & (along > c - 0.01) & (along < d + 0.01), rise, -np.inf)


def _roofs(rects: list[tuple], slope: float) -> list[_Gable]:
    a, b, c, d = rects[0]
    turned = d - c > b - a
    roofs = [_Gable(rects[0], int(turned), min(b - a, d - c) / 2, slope)]
    main = roofs[0]
    top = main.half * slope
    for a, b, c, d in rects[1:]:
        r = [a, b, c, d]
        m = main.rect
        across = 1 - main.ridge
        low, high = m[2 * across], m[2 * across + 1]
        middle = (low + high) / 2
        ends = [True, True]
        ridge = main.ridge
        if r[2 * across] < low - 0.5 or r[2 * across + 1] > high + 0.5:
            if r[2 * across] < high and r[2 * across + 1] > low:  # it runs into the main house, up to its ridge
                ridge = across
                if r[2 * across] >= low - 0.5:
                    r[2 * across], ends[0] = middle, False
                elif r[2 * across + 1] <= high + 0.5:
                    r[2 * across + 1], ends[1] = middle, False
            else:
                ridge = int(d - c > b - a)
        half = (r[3 - 2 * ridge] - r[2 - 2 * ridge]) / 2
        roofs.append(_Gable(tuple(r), ridge, half, min(slope, (top - 0.2) / half if half > main.half * 0.97 else slope), tuple(ends)))
    return roofs


class House:
    """One house in its own axes, drawn into the mesh of the scene."""

    def __init__(self, mesh: Mesh, origin, along, floor: float, foot: float, dice):
        self.mesh, self.origin, self.floor, self.foot, self.dice = mesh, np.asarray(origin, float), floor, foot, dice
        self.axes = np.array([along, (-along[1], along[0])])

    def add(self, p, faces, surface: str, colour, **options) -> None:
        p = np.asarray(p, float).reshape(-1, 3)
        self.mesh.add(np.column_stack([self.origin + p[:, :2] @ self.axes, p[:, 2]]), faces, surface, colour, **options)

    def bar(self, a, b, wide: float, high: float, surface: str, colour, **options) -> None:
        m = Mesh()
        m.beam(a, b, wide, high, surface, colour, **options)
        for (surface, colour, solid), found in m.groups.items():
            for v, _, _ in found:
                self.add(v, np.arange(len(v)).reshape(-1, 3), surface, colour, solid=solid)

    def side(self, p: np.ndarray, q: np.ndarray) -> parts.Placed:
        """The axes of a wall from p to q as seen from outside: x from p, y into the house, z from the floor."""
        run = (q - p) @ self.axes
        heading = np.degrees(np.arctan2(run[1], -run[0]))
        return parts.Placed(self.mesh, *(self.origin + p @ self.axes), self.floor, heading)

    def roof(self, g: _Gable, eaves: float, look: Look, surface: str, colour, thick: float) -> None:
        s0, s1 = g.rect[2 * g.ridge:2 * g.ridge + 2]
        t0, t1 = g.rect[2 - 2 * g.ridge:4 - 2 * g.ridge]
        middle = (t0 + t1) / 2
        s0, s1 = s0 - look.verge * g.ends[0], s1 + look.verge * g.ends[1]
        reach = g.half + look.eaves
        top = eaves + g.half * g.slope + thick
        low = eaves - look.eaves * g.slope + thick
        long = float(np.hypot(reach, top - low))
        at = lambda s, t, z: (s, t, z) if g.ridge == 0 else (t, s, z)
        edge_colour = WHITE if look.boards else tuple(c * 0.55 for c in colour)
        for hand in (1, -1):
            out = -hand if g.ridge == 0 else hand
            t = middle + hand * reach
            quad = lambda corners, *more, **options: self.add(corners, ([[0, 1, 2], [0, 2, 3]] if out > 0 else [[2, 1, 0], [3, 2, 0]]), *more, **options)
            uv = [[s1, long], [s0, long], [s0, 0], [s1, 0]]
            quad([at(s1, middle, top), at(s0, middle, top), at(s0, t, low), at(s1, t, low)], surface, colour, uv=uv)
            quad([at(s1, t, low), at(s0, t, low), at(s0, t, low - thick - 0.03), at(s1, t, low - thick - 0.03)], "painted_metal", edge_colour)
            quad([at(s0, middle, top - thick), at(s1, middle, top - thick), at(s1, t, low - thick), at(s0, t, low - thick)], "wood", WHITE if look.boards else parts.tone("#8a7660"))
            for end, s, way in ((0, s0, -1), (1, s1, 1)):  # boards along the gable
                if g.ends[end]:
                    face = [at(s, t, low - thick - 0.05), at(s, middle, top - thick - 0.05), at(s, middle, top + 0.02), at(s, t, low + 0.02)]
                    self.add(face, [[0, 1, 2], [0, 2, 3]] if out * way > 0 else [[2, 1, 0], [3, 2, 0]], "painted_metal", edge_colour)
            # The gutter and the pipe that brings the water down.
            tin = parts.tone("#d9d8d2") if look.boards else parts.tone("#8b8e8d")
            self.bar(at(s0 + 0.02, t + hand * 0.05, low - thick * 0.4), at(s1 - 0.02, t + hand * 0.05, low - thick * 0.4), 0.11, 0.09, "painted_metal", tin, solid=False)
            if g.ends[1 if hand > 0 else 0]:
                s = (s1 - look.verge - 0.12) if hand > 0 else (s0 + look.verge + 0.12)
                wall = middle + hand * (g.half + 0.05)
                self.bar(at(s, t + hand * 0.05, low - thick * 0.4), at(s, wall, low - look.eaves - 0.12), 0.07, 0.07, "painted_metal", tin, solid=False)
                self.bar(at(s, wall, low - look.eaves - 0.12), at(s, wall, self.floor - 0.4), 0.07, 0.07, "painted_metal", tin, solid=False)
        self.bar(at(s0, middle, top + 0.01), at(s1, middle, top + 0.01), 0.30, 0.05, surface if surface != "roof_tiles" else "painted_metal", tuple(c * 0.9 for c in colour), solid=False)

    def chimney(self, spot, low: float, high: float, look: Look, wide: float = 0.62) -> None:
        surface, colour = look.chimney[0], parts.tone(look.chimney[1])
        x, y = spot
        for grow, a, b, s, c in ((0.0, low, high, surface, colour), (0.06, high - 0.16, high, surface, colour), (0.09, high, high + 0.07, "concrete", FOUNDATION)):
            w = wide / 2 + grow
            v = [(x + i * w, y + j * w * 0.8, z) for z in (a, b) for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
            self.add(v, [[0, 1, 5], [0, 5, 4], [1, 2, 6], [1, 6, 5], [2, 3, 7], [2, 7, 6], [3, 0, 4], [3, 4, 7], [4, 5, 6], [4, 6, 7]], s, c)
        self.bar((x, y, high), (x, y, high + 0.34), 0.2, 0.2, "painted_metal", DARK if look.boards else parts.tone("#8f5a45"), solid=False)


def _pick(dice, options: tuple) -> tuple:
    surface, names = options[int(dice.integers(len(options)))]
    names = names.split()
    return surface, parts.tone(names[int(dice.integers(len(names)))])


def _wall(house: House, p, q, eaves: float, roofs: list[_Gable], look: Look, surface: str, colour, storeys: int, door: str | None) -> None:
    """One side of the house, with its gable, windows and perhaps a door."""
    length = float(np.hypot(*(q - p)))
    m = house.side(p, q)
    way = (q - p) / length
    # The upper edge follows the roof, which has bends at the middle of a gable.
    bends = {0.0, length}
    for g in roofs:
        for t in (sum(g.rect[2 - 2 * g.ridge:4 - 2 * g.ridge]) / 2, *g.rect[2 - 2 * g.ridge:4 - 2 * g.ridge]):
            k = 1 - g.ridge
            if abs(way[k]) > 0.5:
                bends.add(float(np.clip((t - p[k]) / way[k], 0, length)))
    x = np.array(sorted(bends))
    inner = p + np.outer(x, way) + 0.03 * np.array([-way[1], way[0]])
    high = eaves - house.floor + np.maximum(np.max([g.height(inner) for g in roofs], 0), 0.0)
    line = Polygon([(length, house.foot - house.floor), *zip(x[::-1], high[::-1]), (0.0, house.foot - house.floor)])
    top = lambda a: float(np.interp(a, x, high))
    w, h = look.window
    openings, entrance = [], None
    count = max(1, round((length - 0.6) / look.spacing)) if length > w + 1.0 else 0
    if door:
        wide, tall = (min(3.6, length * 0.45), min(3.3, eaves - house.floor - 0.5)) if door == "gate" else (0.98, 2.1)
        slot = min(count - 1, int(count * 0.4)) if count else 0
        middle = length * (slot + 0.5) / max(count, 1)
        entrance = parts.opening(middle, 0.03 if door == "gate" else look.plinth, wide, tall)
    for k in range(storeys + 1):
        sill = look.plinth + 0.92 + k * look.storey + (0.9 if look.gate else 0.0)
        for i in range(count):
            a = length * (i + 0.5) / count
            if entrance is not None and k == 0 and abs(a - middle) < (wide + w) / 2 + 0.25:
                continue
            if sill + h + 0.18 > min(top(a - w / 2 - 0.1), top(a + w / 2 + 0.1)) or look.gate and house.dice.random() < 0.35:
                continue
            openings.append(parts.opening(a, sill, w, h))
    frame = parts.tone(look.frame)
    parts.wall(m, line, openings + ([entrance] if entrance is not None else []), surface, colour, reveal=0.10, filled=False, edge=("painted_metal", frame) if look.trim else None)
    for hole in openings:
        parts.glazing(m, hole, 0.10, look.bars, frame, frame=0.065)
        x0, z0, x1, _ = hole.bounds
        s0, s1, front, back = x0 - 0.07 - look.trim, x1 + 0.07 + look.trim, -0.07, 0.10  # of the sill nobody sees more than its front and top
        m.add([(s0, front, z0 - 0.06), (s1, front, z0 - 0.06), (s0, front, z0), (s1, front, z0), (s0, back, z0), (s1, back, z0)], [[0, 1, 3], [0, 3, 2], [2, 3, 5], [2, 5, 4]],
              "painted_metal" if look.trim else "concrete", frame if look.trim else FOUNDATION, solid=False)
        if look.trim:
            parts.panel(m, hole.buffer(look.trim, join_style="mitre").difference(hole), -0.03, "painted_metal", frame, depth=0.03, solid=False)
        if look.shutters:
            leaf = min(w / 2, (length / max(count, 1) - w) / 2 - 0.08)
            if leaf > 0.25:
                parts.blocks(m, [(x0 - leaf - 0.02, x0 - 0.02, -0.055, -0.01, z0, z0 + h), (x1 + 0.02, x1 + leaf + 0.02, -0.055, -0.01, z0, z0 + h)], "wood", house.shutter, bottom=True, solid=False)
    if look.boards:
        for a in (0.0, length - 0.11):
            parts.blocks(m, [(a, a + 0.11, -0.025, 0.02, -0.02, top(a + 0.05) - 0.05)], "painted_metal", frame, solid=False)
    if entrance is None:
        return
    x0, z0, x1, z1 = entrance.bounds
    if door == "gate":
        leaf_colour = tuple(c * 0.75 for c in colour)
        parts.panel(m, entrance, 0.10, "roof_metal", leaf_colour)
        parts.blocks(m, [(a - 0.03, a + 0.03, 0.05, 0.10, z0, z1) for a in (x0 + 0.03, (x0 + x1) / 2, x1 - 0.03)] + [(x0, x1, 0.05, 0.10, z, z + 0.07) for z in (z0 + 1.2, z1 - 0.07)], "painted_metal", tuple(c * 0.6 for c in colour), bottom=True, solid=False)
        parts.blocks(m, [(x0 - 0.3, x1 + 0.3, -1.6, 0.0, house.foot - house.floor, 0.02)], "concrete", FOUNDATION)
        return
    leaf_colour = parts.tone(look.doors[int(house.dice.integers(len(look.doors)))])
    light = parts.opening((x0 + x1) / 2, z0 + 1.25, 0.5, 0.6)
    parts.panel(m, entrance.difference(light), 0.08, "wood", leaf_colour)
    parts.panel(m, light, 0.10, "glass", parts.PANE)
    parts.blocks(m, [(x0, x0 + 0.06, 0.04, 0.10, z0, z1), (x1 - 0.06, x1, 0.04, 0.10, z0, z1), (x0, x1, 0.04, 0.10, z1 - 0.06, z1)], "painted_metal", frame, bottom=True, solid=False)
    m.beam((x1 - 0.14, 0.03, z0 + 1.02), (x1 - 0.14, 0.03, z0 + 1.14), 0.035, 0.05, "gold", (0.4, 0.4, 0.38), solid=False)
    if look.trim:
        parts.panel(m, entrance.buffer(look.trim, join_style="mitre").difference(entrance).intersection(box(-9, z0, 999, 99)), -0.03, "painted_metal", frame, depth=0.03, solid=False)
    parts.blocks(m, [(x0 - 0.35, x1 + 0.35, -1.15, 0.0, house.foot - house.floor, z0 - 0.02), (x0 - 0.35, x1 + 0.35, -1.47, -1.15, house.foot - house.floor, (z0 - 0.02) / 2)], "concrete", FOUNDATION)


def _hidden_gables(house: House, g: _Gable, eaves: float, whole: Polygon, surface: str, colour) -> None:
    """A gable above a lower part of the house is no outer wall, yet its upper part is seen."""
    t0, t1 = g.rect[2 - 2 * g.ridge:4 - 2 * g.ridge]
    at = lambda s, t: np.array([s, t] if g.ridge == 0 else [t, s])
    for end in (0, 1):
        s = g.rect[2 * g.ridge + end]
        inner = LineString([at(s, t0), at(s, t1)]).difference(whole.exterior.buffer(0.06))
        for part in getattr(inner, "geoms", [inner]):
            if not g.ends[end] or part.length < 0.3:
                continue
            low, high = sorted(np.asarray(part.coords)[:, 1 - g.ridge])
            t = np.array(sorted({low, high, float(np.clip((t0 + t1) / 2, low, high))}))
            rise = eaves - house.floor + np.maximum(g.height(np.array([at(s, v) for v in t])), 0)
            forward = (end == 1) == (g.ridge == 0)
            p, q = (at(s, low), at(s, high)) if forward else (at(s, high), at(s, low))
            x = t - low if forward else high - t
            order = np.argsort(x)
            face = Polygon([(high - low, eaves - house.floor - 0.5), *zip(x[order][::-1], rise[order][::-1]), (0.0, eaves - house.floor - 0.5)])
            parts.panel(house.side(p, q), face, 0.0, surface, colour)


def _turret(house: House, g: _Gable, first: bool, eaves: float, body: tuple, cap: tuple, dice) -> None:
    """The small bell tower of a country church, on the ridge above its entrance at the first or the last end."""
    s0, s1 = g.rect[2 * g.ridge:2 * g.ridge + 2]
    middle = sum(g.rect[2 - 2 * g.ridge:4 - 2 * g.ridge]) / 2
    ridge = eaves + g.half * g.slope
    wide = float(np.clip(g.half * 0.62, 1.5, 4.2))
    s = s0 + wide / 2 + 0.25 if first else s1 - wide / 2 - 0.25
    at = lambda a, b, z: (a, b, z) if g.ridge == 0 else (b, a, z)
    low, high = ridge - wide * g.slope, ridge + wide * 1.15
    square = lambda w, z: [at(s + i * w / 2, middle + j * w / 2, z) for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    turn = 1 if g.ridge == 0 else -1
    sides = np.array([[i, (i + 1) % 4, (i + 1) % 4 + 4] for i in range(4)] + [[i, (i + 1) % 4 + 4, i + 4] for i in range(4)])[:, ::turn]
    house.add(square(wide, low) + square(wide, high), sides, *body)
    house.add(square(wide + 0.3, high) + square(wide + 0.3, high + 0.14), np.concatenate([sides, np.array([[3, 2, 1], [3, 1, 0]])[:, ::turn]]), "painted_metal", WHITE)
    tip = high + wide * (1.3 + dice.random())
    for i in range(4):  # one after the other, so that every side has its own edge
        a, b = (square(wide + 0.34, high + 0.14)[k] for k in (i, (i + 1) % 4))
        peak = at(s, middle, tip)
        run = wide + 0.34
        house.add([a, b, peak], [[0, 1, 2][::turn]], *cap, uv=[[0, 0], [run, 0], [run / 2, tip - high]])
    for dx, dy in ((0, -1), (1, 0), (0, 1), (-1, 0)):  # louvres of the bell
        c = np.array([s + dx * (wide / 2 + 0.02), middle + dy * (wide / 2 + 0.02)])
        t = np.array([-dy, dx]) * wide * 0.2
        z0, z1 = low + (high - low) * 0.62, high - 0.25
        face = [at(*(c - t), z0), at(*(c + t), z0), at(*(c + t), z1), at(*(c - t), z1)]
        house.add(face, np.array([[0, 1, 2], [0, 2, 3]])[:, ::turn], "wood", DARK, solid=False)
    house.bar(at(s, middle, tip - 0.1), at(s, middle, tip + 1.1), 0.07, 0.07, "painted_metal", WHITE, solid=False)
    house.bar(at(s, middle - 0.32, tip + 0.72), at(s, middle + 0.32, tip + 0.72), 0.07, 0.07, "painted_metal", WHITE, solid=False)


def build(mesh: Mesh, shape: Polygon, floor: float, foot: float, storeys: int, country: str, seed: int, use: str = "home", height: float | None = None, walls: tuple | None = None, roof: tuple | None = None) -> bool:
    """Draw a house over an outline. use: home, barn or church. walls, roof: (surface, colour) where the map knows them, either may be None.

    Returns False where the outline is no set of rectangles, or too large for a gabled roof.
    """
    frame = np.array(orient(shape.minimum_rotated_rectangle).exterior.coords)[:4]
    sides = np.roll(frame, -1, 0) - frame
    along = sides[int(np.argmax(np.hypot(*sides.T)))]
    along = along / np.hypot(*along)
    origin = np.array(shape.centroid.coords[0])
    turned = Polygon((np.asarray(shape.exterior.coords)[:, :2] - origin) @ np.array([along, (-along[1], along[0])]).T)
    rects = rectangles(turned.buffer(0))
    if not rects or min(rects[0][1] - rects[0][0], rects[0][3] - rects[0][2]) > (26 if use == "barn" else 15):
        return False
    dice = np.random.default_rng(seed)
    look = LOOKS[country]
    if use == "barn":
        look = replace(look, **BARN)
    elif use == "church":
        look = replace(look, pitch=(42, 50), window=(0.8, 1.7), bars=(2, 3), spacing=2.4, chimney=None, shutters=(), storey=9.0)
        storeys = 1
    house = House(mesh, origin, along, floor, foot, dice)
    house.shutter = parts.tone(look.shutters[int(dice.integers(len(look.shutters)))]) if look.shutters else None
    known = walls or (None, None)
    surface, colour = _pick(dice, look.walls[:1] if use == "church" else look.walls)
    if use == "church" and country == "iceland":
        colour = WHITE
    surface, colour = known[0] or surface, known[1] or colour
    roof_surface, roof_colour = _pick(dice, look.roofs)
    roof_surface, roof_colour = ((roof or (None, None))[0] or roof_surface), ((roof or (None, None))[1] or roof_colour)
    slope = float(np.tan(np.radians(dice.uniform(*look.pitch))))
    half = min(rects[0][1] - rects[0][0], rects[0][3] - rects[0][2]) / 2
    if half > 6:  # wide roofs are flatter
        slope = min(slope, max(0.27, 3.6 / half))
    roofs = _roofs(rects, slope)
    eaves = floor + look.plinth + storeys * look.storey + 0.15 if use != "church" else floor + float(np.clip(half * 1.15, 2.8, 7.0))
    if height is not None:
        eaves = max(floor + 2.3, floor + height - half * slope)
        storeys = max(1, round((eaves - floor - look.plinth) / look.storey))
    whole = orient(unary_union([box(a, c, b, d) for a, b, c, d in rects]).simplify(0.01))
    ring = np.asarray(whole.exterior.coords)[:-1]
    lengths = np.hypot(*(np.roll(ring, -1, 0) - ring).T)
    ends = [i for i in range(len(ring)) if _is_gable(ring[i], ring[(i + 1) % len(ring)], roofs[0])]
    if use == "home" or not ends:
        entry = int(np.argmax(lengths * (1 + 0.2 * dice.random(len(ring)))))
    elif use == "barn":
        entry = ends[int(dice.integers(len(ends)))]
    else:  # churches are entered from the west
        entry = min(ends, key=lambda i: float((ring[i] + ring[(i + 1) % len(ring)]) @ house.axes[:, 0]))
    for i, p in enumerate(ring):
        _wall(house, p, ring[(i + 1) % len(ring)], eaves, roofs, look, surface, colour, storeys, None if i != entry else "gate" if use == "barn" else "door")
    base = whole.buffer(0.05, join_style="mitre")
    corners = np.asarray(orient(base).exterior.coords)[:-1]
    top = floor + (0.12 if use == "barn" else look.plinth - 0.03)
    n = len(corners)
    i, j = np.arange(n), np.roll(np.arange(n), -1)
    inner = np.asarray(ring) if len(ring) == n else corners
    order = np.argmin(np.hypot(*(inner[None] - corners[:, None]).transpose(2, 0, 1)), 1)
    rows = np.concatenate([np.c_[corners, np.full(n, foot)], np.c_[corners, np.full(n, top)], np.c_[inner[order], np.full(n, top + 0.03)]])
    house.add(rows, np.concatenate([np.c_[i, j, j + n], np.c_[i, j + n, i + n], np.c_[i + n, j + n, j + 2 * n], np.c_[i + n, j + 2 * n, i + 2 * n]]), "concrete", FOUNDATION)
    thick = 0.08 if roof_surface == "roof_metal" else 0.17
    for g in roofs:
        house.roof(g, eaves, look, roof_surface, roof_colour, thick)
        _hidden_gables(house, g, eaves, whole, surface, colour)
    if look.chimney:
        g = roofs[0]
        s0, s1 = g.rect[2 * g.ridge:2 * g.ridge + 2]
        middle = sum(g.rect[2 - 2 * g.ridge:4 - 2 * g.ridge]) / 2 + 0.35 * dice.choice([-1, 1])
        ridge = eaves + g.half * g.slope
        for share in ((0.3,) if s1 - s0 < 13 else (0.22, 0.75)):
            s = s0 + (s1 - s0) * share
            house.chimney((s, middle) if g.ridge == 0 else (middle, s), ridge - 1.2, ridge + 0.75, look)
    if use == "church":
        g = roofs[0]
        first = abs(ring[entry][g.ridge] - g.rect[2 * g.ridge]) < 0.2
        _turret(house, g, first, eaves, (surface, colour), (roof_surface, roof_colour), dice)
    return True


def _is_gable(p, q, g: _Gable) -> bool:
    """Whether a wall lies at one of the two ends of a roof."""
    ends = g.rect[2 * g.ridge:2 * g.ridge + 2]
    return abs(p[g.ridge] - q[g.ridge]) < 0.1 and min(abs(p[g.ridge] - e) for e in ends) < 0.1
