"""What stands along streets: lamps, poles with wires, traffic lights, parked scooters and cars.

models() builds one simple model of each once for all scenes. place() decides where they stand in a square and
returns matrices, so the game can draw thousands of them as copies.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np

from ..config import ROOT
from ..geo import Grid
from ..mesh import Mesh
from .terrain import sample

TARGET = ROOT / "godot" / "assets" / "town" / "props.land"
KINDS = ("lamp", "pole", "wire", "signal", "scooter", "car", "van", "truck")
# How a vertex is shown, kept in the alpha of its colour: plain, painted in the colour of the copy, glass, shining.
PLAIN, PAINT, PANE, SHINE = 0.0, 0.25, 0.5, 0.75
MARKER = (0.901, 0.0, 0.902)  # stands for the colour of the copy while a model is built
BLACK, GREY, STEEL = (0.025, 0.025, 0.027), (0.30, 0.30, 0.29), (0.42, 0.43, 0.43)
PAINTS = np.array([[0.62, 0.62, 0.60], [0.62, 0.62, 0.60], [0.33, 0.34, 0.35], [0.33, 0.34, 0.35], [0.03, 0.03, 0.035], [0.05, 0.055, 0.065], [0.03, 0.06, 0.20], [0.35, 0.02, 0.02], [0.17, 0.15, 0.12], [0.10, 0.20, 0.30]], np.float32)
SCOOTERS = np.array([[0.60, 0.60, 0.58], [0.60, 0.60, 0.58], [0.03, 0.03, 0.035], [0.03, 0.03, 0.035], [0.42, 0.03, 0.03], [0.05, 0.14, 0.38], [0.28, 0.29, 0.30], [0.55, 0.35, 0.05], [0.10, 0.26, 0.24], [0.45, 0.30, 0.30]], np.float32)


def _profile(mesh: Mesh, outline, half: float, surface="painted_metal", colour=MARKER, taper: float = 1.0) -> None:
    """A side view (x along, z up), drawn out to both sides. taper narrows what is higher than the lowest point."""
    from shapely import constrained_delaunay_triangles
    from shapely.geometry import Polygon
    from shapely.geometry.polygon import orient

    shape = orient(Polygon(outline))
    p = np.asarray(shape.exterior.coords)[:-1]
    low, high = p[:, 1].min(), p[:, 1].max()
    wide = lambda z: half * (1 - (1 - taper) * (z - low) / max(high - low, 1e-6))
    n = len(p)
    v = np.concatenate([np.column_stack([p[:, 0], -wide(p[:, 1]), p[:, 1]]), np.column_stack([p[:, 0], wide(p[:, 1]), p[:, 1]])])
    i, j = np.arange(n), np.roll(np.arange(n), -1)
    mesh.add(v, np.concatenate([np.column_stack([i, i + n, j + n]), np.column_stack([i, j + n, j])]), surface, colour)
    for triangle in constrained_delaunay_triangles(shape).geoms:
        t = np.asarray(orient(triangle).exterior.coords)[:3]
        mesh.add(np.column_stack([t[:, 0], -wide(t[:, 1]), t[:, 1]]), [[0, 1, 2]], surface, colour)
        mesh.add(np.column_stack([t[:, 0], wide(t[:, 1]), t[:, 1]]), [[0, 2, 1]], surface, colour)


def _wheel(mesh: Mesh, x: float, y: float, radius: float, width: float) -> None:
    turn = np.linspace(0, 2 * np.pi, 13)[:-1]
    ring = np.column_stack([x + radius * np.cos(turn), radius + radius * np.sin(turn)])
    n = len(ring)
    v = np.concatenate([np.column_stack([ring[:, 0], np.full(n, y - width / 2), ring[:, 1]]), np.column_stack([ring[:, 0], np.full(n, y + width / 2), ring[:, 1]]), [[x, y - width / 2, radius], [x, y + width / 2, radius]]])
    i, j = np.arange(n), np.roll(np.arange(n), -1)
    mesh.add(v, np.concatenate([np.column_stack([i, i + n, j + n]), np.column_stack([i, j + n, j])]), "painted_metal", BLACK)
    mesh.add(v, np.concatenate([np.column_stack([i, j, np.full(n, 2 * n)]), np.column_stack([j + n, i + n, np.full(n, 2 * n + 1)])]), "painted_metal", (0.10, 0.10, 0.10))


def _scooter() -> Mesh:
    m = Mesh()
    for x in (-0.62, 0.62):
        _wheel(m, x, 0, 0.23, 0.09)
    _profile(m, [(-0.88, 0.42), (-0.30, 0.27), (0.25, 0.25), (0.38, 0.30), (0.52, 0.88), (0.44, 0.92), (0.26, 0.40), (-0.18, 0.42), (-0.22, 0.66), (-0.86, 0.72)], 0.17, taper=0.85)
    _profile(m, [(-0.84, 0.73), (-0.20, 0.67), (-0.14, 0.76), (-0.80, 0.83)], 0.14, colour=BLACK)
    _profile(m, [(0.44, 0.40), (0.86, 0.42), (0.70, 0.52), (0.50, 0.52)], 0.09)
    m.beam((0.60, -0.02, 0.25), (0.45, 0, 0.95), 0.05, 0.05, "painted_metal", STEEL)
    m.beam((0.40, -0.31, 1.02), (0.40, 0.31, 1.02), 0.05, 0.05, "painted_metal", BLACK)
    m.box((0.46, 0, 0.88), (0.18, 0.30, 0.17), "painted_metal", MARKER)
    m.box((0.565, 0, 0.92), (0.03, 0.17, 0.09), "glass", (0.35, 0.35, 0.35))
    for side in (-1, 1):
        m.beam((0.42, side * 0.22, 1.03), (0.36, side * 0.30, 1.20), 0.015, 0.015, "painted_metal", BLACK)
        m.box((0.36, side * 0.32, 1.17), (0.02, 0.11, 0.08), "painted_metal", BLACK)
    m.box((-0.895, 0, 0.60), (0.03, 0.15, 0.07), "lamp", (0.25, 0.01, 0.01))
    return m


def _car() -> Mesh:
    m = Mesh()
    _profile(m, [(-2.2, 0.28), (2.15, 0.26), (2.2, 0.55), (2.0, 0.72), (1.05, 0.90), (-1.75, 0.95), (-2.2, 0.90)], 0.88, taper=0.95)
    _profile(m, [(1.08, 0.90), (0.35, 1.36), (-1.10, 1.40), (-1.85, 0.95)], 0.79, "glass", (0.02, 0.024, 0.028), taper=0.76)
    _profile(m, [(0.30, 1.37), (-1.05, 1.41), (-1.02, 1.45), (0.25, 1.42)], 0.61, taper=0.9)
    for x in (-0.42,):  # the post between the doors
        for side in (-1, 1):
            m.beam((x, side * 0.80, 0.92), (x, side * 0.61, 1.40), 0.07, 0.03, "painted_metal", MARKER)
    _road_gear(m, 1.38, -1.32, 0.80, 0.31, 2.19, -2.2, 0.62)
    return m


def _road_gear(m: Mesh, front: float, rear: float, side: float, radius: float, nose: float, tail: float, light: float) -> None:
    for x in (front, rear):
        for s in (-side, side):
            _wheel(m, x, s, radius, 0.20)
    for s in (-1, 1):
        m.box((nose - 0.10, s * 0.66, light), (0.16, 0.34, 0.12), "glass", (0.45, 0.45, 0.44))
        m.box((tail + 0.02, s * 0.66, light + 0.12), (0.06, 0.28, 0.12), "lamp", (0.22, 0.01, 0.01))
    for x in (nose + 0.012, tail - 0.012):
        m.box((x, 0, light - 0.22), (0.02, 0.34, 0.15), "painted_metal", (0.55, 0.55, 0.53))


def _van() -> Mesh:
    m = Mesh()
    _profile(m, [(-2.15, 0.30), (2.05, 0.28), (2.15, 0.62), (2.0, 0.98), (-2.15, 1.02)], 0.84, taper=0.98)
    _profile(m, [(2.0, 0.98), (1.35, 1.72), (-2.05, 1.76), (-2.15, 1.02)], 0.815, "glass", (0.02, 0.024, 0.028), taper=0.90)
    _profile(m, [(1.38, 1.70), (-2.06, 1.74), (-2.04, 1.88), (1.20, 1.84)], 0.745, taper=0.9)
    _profile(m, [(-0.55, 1.0), (-0.55, 1.74), (-2.13, 1.74), (-2.15, 1.0)], 0.818, taper=0.91)
    _road_gear(m, 1.35, -1.30, 0.76, 0.30, 2.13, -2.15, 0.62)
    return m


def _truck() -> Mesh:
    """The small blue lorry of every market and building site."""
    m = Mesh()
    _profile(m, [(0.75, 0.42), (2.20, 0.40), (2.28, 0.70), (2.18, 1.10), (0.75, 1.10)], 0.80)
    _profile(m, [(2.18, 1.10), (1.80, 1.72), (0.85, 1.74), (0.80, 1.10)], 0.78, "glass", (0.02, 0.024, 0.028), taper=0.92)
    _profile(m, [(1.84, 1.70), (0.82, 1.72), (0.80, 1.10), (0.74, 1.10), (0.76, 1.80), (1.76, 1.79)], 0.73, taper=0.98)
    m.box((-0.75, 0, 0.60), (2.95, 1.66, 0.10), "painted_metal", MARKER)
    for s in (-1, 1):
        m.box((-0.75, s * 0.81, 0.70), (2.95, 0.05, 0.36), "painted_metal", MARKER)
    for x in (-2.2, 0.70):
        m.box((x, 0, 0.70), (0.05, 1.6, 0.36 if x < 0 else 0.85), "painted_metal", MARKER)
    m.box((-0.6, 0, 0.42), (2.8, 0.7, 0.18), "painted_metal", BLACK)
    _road_gear(m, 1.45, -1.25, 0.70, 0.29, 2.26, -2.22, 0.55)
    return m


def _lamp() -> Mesh:
    """Eight metres tall; the arm reaches along x over the road."""
    m = Mesh()
    m.lathe((0, 0, 0), [(0.0, 0.0), (0.16, 0.0), (0.14, 0.9), (0.09, 0.95), (0.055, 7.4)], "painted_metal", STEEL, segments=8)
    m.beam((0, 0, 7.35), (0.7, 0, 7.95), 0.07, 0.07, "painted_metal", STEEL)
    m.beam((0.7, 0, 7.95), (1.9, 0, 8.1), 0.06, 0.06, "painted_metal", STEEL)
    m.box((2.15, 0, 8.05), (0.75, 0.26, 0.10), "painted_metal", STEEL)
    m.box((2.15, 0, 8.03), (0.55, 0.20, 0.025), "lamp", (0.65, 0.62, 0.54))
    return m


def _pole() -> Mesh:
    m = Mesh()
    m.lathe((0, 0, 0), [(0.0, 0.0), (0.17, 0.0), (0.11, 9.2), (0.0, 9.2)], "concrete", (0.36, 0.35, 0.33), segments=8)
    for z in (8.9, 8.1):
        m.beam((0, -0.85, z), (0, 0.85, z), 0.08, 0.08, "painted_metal", GREY)
        for y in (-0.75, 0.0, 0.75):
            m.box((0, y, z + 0.04), (0.07, 0.07, 0.16), "painted_metal", (0.45, 0.42, 0.38))
    for z in range(4):  # yellow and black bands against cars
        m.lathe((0, 0, 0.35 + z * 0.3), [(0.185, 0.0), (0.185, 0.3)], "painted_metal", (0.62, 0.42, 0.03) if z % 2 else BLACK, segments=8)
    m.beam((0, 0, 5.7), (1.15, 0, 5.95), 0.05, 0.05, "painted_metal", STEEL)
    m.box((1.35, 0, 5.94), (0.55, 0.2, 0.09), "painted_metal", STEEL)
    m.box((1.35, 0, 5.885), (0.42, 0.15, 0.025), "lamp", (0.65, 0.62, 0.54))
    m.box((0.32, 0, 6.6), (0.42, 0.42, 0.75), "painted_metal", (0.40, 0.41, 0.40))
    return m


def _wire() -> Mesh:
    """One metre along x stands for the way between two poles, with the wires hanging down in between."""
    m = Mesh()
    t = np.linspace(0, 1, 9)
    for y, z, sag in ((-0.75, 9.08, 0.55), (0.0, 9.08, 0.55), (0.75, 9.08, 0.55), (-0.75, 8.28, 0.75), (0.75, 8.28, 0.75), (0.10, 6.4, 0.95)):
        line = z - sag * 4 * t * (1 - t)
        width = 0.022 if z > 7 else 0.045
        for a, b in (((0, width), (0, -width)), ((width, 0), (-width, 0))):
            v = np.concatenate([np.column_stack([t, np.full(9, y + a[0]), line + a[1]]), np.column_stack([t, np.full(9, y + b[0]), line + b[1]])])
            i = np.arange(8)
            m.add(v, np.concatenate([np.column_stack([i, i + 1, i + 10]), np.column_stack([i, i + 10, i + 9])]), "painted_metal", BLACK)
    return m


def _signal() -> Mesh:
    """Lights lie side by side here. The arm reaches along x, the lights look along y at the traffic that arrives."""
    m = Mesh()
    m.lathe((0, 0, 0), [(0.0, 0.0), (0.13, 0.0), (0.10, 6.2), (0.0, 6.2)], "painted_metal", (0.45, 0.46, 0.44), segments=8)
    m.beam((0, 0, 5.9), (4.6, 0, 6.05), 0.10, 0.10, "painted_metal", (0.45, 0.46, 0.44))
    for x in (1.3, 4.0):
        m.box((x, 0.02, 5.45), (1.25, 0.22, 0.42), "painted_metal", (0.03, 0.05, 0.04))
        for k, colour in enumerate(((0.02, 0.32, 0.14), (0.12, 0.08, 0.01), (0.10, 0.01, 0.01))):
            m.box((x + 0.4 - 0.4 * k, 0.145, 5.53), (0.26, 0.03, 0.26), "lamp" if k == 0 else "painted_metal", colour)
    m.box((0.25, 0, 2.3), (0.34, 0.2, 0.62), "painted_metal", (0.03, 0.05, 0.04))
    return m


def models(target: Path = TARGET) -> Path:
    """Write the model of every kind into one file for the game."""
    from ..region import files

    sections = {}
    for kind in KINDS:
        mesh = globals()[f"_{kind}"]()
        rows = []
        for (surface, colour, _), parts in mesh.groups.items():
            paint = np.allclose(colour, MARKER, atol=2e-3)
            how = PAINT if paint else PANE if surface == "glass" else SHINE if surface == "lamp" else PLAIN
            for v, n, _ in parts:
                rows.append(np.column_stack([v, n, np.broadcast_to([*((1.0, 1.0, 1.0) if paint else colour), how], (len(v), 4))]))
        data = np.concatenate(rows)
        unique, index = np.unique(np.round(data, 4), axis=0, return_inverse=True)
        game = lambda v: np.column_stack([v[:, 0], v[:, 2], -v[:, 1]]).astype("<f4")
        sections |= {f"{kind}.vertex": game(unique[:, :3]), f"{kind}.normal": game(unique[:, 3:6]), f"{kind}.colour": unique[:, 6:].astype("<f4"), f"{kind}.index": index.reshape(-1, 3)[:, ::-1].reshape(-1).astype("<i4")}
    files.write(target, sections, {"kinds": list(KINDS)})
    return target


# ---------------------------------------------------------------- where they stand

def _matrix(x, y, z, way, tint, length=1.0) -> np.ndarray:
    """Rows for the game: a 3 x 4 matrix that turns the x axis of the model towards way, then a colour."""
    x, y, z = (np.asarray(v, float) for v in (x, y, z))
    n, zero = len(x), np.zeros(len(x))
    dx, dy = way[:, 0], way[:, 1]
    length = np.broadcast_to(length, n)
    return np.column_stack([length * dx, zero, dy, x, zero, zero + 1, zero, z, -length * dy, zero, dx, -y, np.broadcast_to(tint, (n, 3)), zero]).astype(np.float32)


def place(lines: list[dict], height: np.ndarray, grid: Grid, limit: float, walled: np.ndarray, kerb: np.ndarray, urban: np.ndarray, seed: int) -> dict[str, np.ndarray]:
    """lines from roads.lines(). walled: no room here. kerb: metres to the closest carriageway, 0 on it. urban: 0 to 1."""
    dice = np.random.default_rng([seed, 5])
    found: dict[str, list] = {k: [] for k in KINDS}
    look = lambda field, p: field[tuple(np.clip(np.rint(v).astype(int), 0, grid.size - 1) for v in grid.index(p[:, 0], p[:, 1]))]
    level = lambda p: sample(height, grid, p[:, 0], p[:, 1])
    here = lambda p: (p >= -limit).all(1) & (p < limit).all(1)

    def spots(road, step: float, first: float = 0.0):
        """Points every step metres along a road: index of the row before, place, direction, metres to the next junction."""
        at = np.arange(first, road["run"][-1] - 1.0, step)
        if not len(at):
            return None
        pick = lambda v: np.interp(at, road["run"], v)
        p = np.column_stack([pick(road["line"][:, 0]), pick(road["line"][:, 1])])
        way = np.column_stack([pick(road["ahead"][:, 0]), pick(road["ahead"][:, 1])])
        return p, way / np.maximum(np.hypot(*way.T), 1e-6)[:, None], pick(road["away"])

    for road in lines:
        item, width = road["item"], road["width"]
        kind = item["type"]
        if item["kind"] != "highway" or kind in ("motorway", "motorway_link", "trunk_link") or np.abs(road["line"]).min(0).max() > limit + 60:
            continue
        cut = lambda p, *more: [v[here(p)] for v in (p, *more)]
        if width >= 9 and kind in ("trunk", "primary", "secondary", "tertiary", "residential", "unclassified"):
            made = spots(road, 34.0, 12.0)
            if made:
                p, way, away = made
                left = np.column_stack([-way[:, 1], way[:, 0]])
                hand = np.where(np.arange(len(p)) % 2, 1.0, -1.0)[:, None]
                q = p + left * hand * (width / 2 + 0.7)
                ok = here(q) & (away > 4) & ~look(walled, q) & (look(kerb, q) > 0) & (look(urban, q) > 0.12)
                found["lamp"].append(_matrix(*q[ok].T, level(q[ok]), (-left * hand)[ok], (1, 1, 1)))
        elif width >= 3.5 and kind in ("residential", "unclassified", "tertiary", "service", "living_street"):
            made = spots(road, 36.0, 6.0) if kind != "service" else None
            if made and len(made[0]) > 1:
                p, way, away = made
                left = np.column_stack([-way[:, 1], way[:, 0]])
                q = p + left * (width / 2 + 0.45)
                ok = ~look(walled, q) & (look(kerb, q) > 0)
                z = level(q)
                inside = ok & here(q)
                found["pole"].append(_matrix(*q[inside].T, z[inside], -left[inside], (1, 1, 1)))
                a = np.nonzero(ok[:-1] & ok[1:] & here(q)[:-1])[0]
                if len(a):
                    run = q[a + 1] - q[a]
                    long = np.hypot(*run.T)
                    wires = _matrix(*q[a].T, z[a], run / long[:, None], (1, 1, 1), long)
                    wires[:, 4] = z[a + 1] - z[a]  # the way climbs with the street
                    found["wire"].append(wires)
        town = float(look(urban, road["line"][len(road["line"]) // 2][None])[0])
        if town < 0.25 or kind in ("track", "trunk"):
            continue
        # Scooters stand side by side with the front wheel at the houses, in groups.
        made = spots(road, 0.78, 2.0)
        if made and kind in ("primary", "secondary", "tertiary", "residential", "unclassified", "living_street"):
            p, way, away = made
            left = np.column_stack([-way[:, 1], way[:, 0]])
            for hand in (-1.0, 1.0):
                wave = np.sin(np.arange(len(p)) * 0.78 / 5.3 + dice.uniform(0, 6)) + np.sin(np.arange(len(p)) * 0.78 / 13.0 + dice.uniform(0, 6)) + dice.normal(0, 0.35, len(p))
                q = p + left * hand * (width / 2 + 1.25)
                inner, outer = p + left * hand * (width / 2 + 0.25), p + left * hand * (width / 2 + 5.0)
                ok = here(q) & (wave > 0.95 - 0.35 * town) & (away > 7) & ~look(walled, q) & ~look(walled, inner) & look(walled, outer) & (look(kerb, inner) >= 0)
                i = np.nonzero(ok)[0]
                if not len(i):
                    continue
                turn = np.radians(dice.normal(0, 7, len(i)) + 12)
                facing = left[i] * hand
                facing = np.column_stack([facing[:, 0] * np.cos(turn) - facing[:, 1] * np.sin(turn), facing[:, 0] * np.sin(turn) + facing[:, 1] * np.cos(turn)])
                q = q[i] + facing * dice.normal(0, 0.12, len(i))[:, None]
                clear = ~look(walled, q)
                q, facing, i = q[clear], facing[clear], i[clear]
                found["scooter"].append(_matrix(*q.T, level(q) + 0.05, facing, SCOOTERS[dice.integers(0, len(SCOOTERS), len(i))]))
        # Cars stand along the kerb.
        made = spots(road, 6.2, 4.0)
        flow = item["tags"].get("oneway") in ("yes", "1", "-1")
        if made and width >= 6 and item["tags"].get("junction") not in ("roundabout", "circular") and kind in ("residential", "unclassified", "tertiary", "secondary"):
            p, way, away = made
            left = np.column_stack([-way[:, 1], way[:, 0]])
            for hand in (-1.0,) if flow else (-1.0, 1.0):  # with one direction only at the right side
                q = p + left * hand * (width / 2 - 1.05)
                ok = here(q) & (dice.random(len(p)) < (0.34 if width < 9 else 0.14)) & (away > 9) & ~look(walled, q)
                i = np.nonzero(ok)[0]
                facing = way[i] * -hand
                q = q[i] + dice.normal(0, 0.10, (len(i), 2))
                clear = ~look(walled, q)
                q, facing, i = q[clear], facing[clear], i[clear]
                sort = dice.random(len(i))
                paint = PAINTS[dice.integers(0, len(PAINTS), len(i))]
                for name, chosen, tint in (("truck", sort < 0.12, np.array([0.035, 0.12, 0.33])), ("van", (sort >= 0.12) & (sort < 0.38), None), ("car", sort >= 0.38, None)):
                    if chosen.any():
                        found[name].append(_matrix(*q[chosen].T, level(q[chosen]) + 0.05, facing[chosen], paint[chosen] if tint is None else tint))
        # Traffic lights where two larger streets meet.
        if kind in ("primary", "secondary", "trunk") and width >= 9:
            for end in road["crossings"]:
                p, way = end[:2], end[2:4]
                left = np.array([-way[1], way[0]])
                q = (p + way * (width / 2 + 3.0) - left * (width / 2 + 0.6))[None]
                if here(q)[0] and not look(walled, q)[0]:
                    found["signal"].append(_matrix(*q.T, level(q), left[None], (1, 1, 1)))
    return {k: np.concatenate(v) for k, v in found.items() if v and sum(map(len, v))}
