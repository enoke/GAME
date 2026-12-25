"""What stands along streets: lamps, poles with wires, traffic lights, hydrants, mirrors at corners, parked bicycles, scooters and cars.

models() builds one simple model of each once for all scenes. place() decides where they stand in a square and
returns matrices, so the game can draw thousands of them as copies.
"""

from __future__ import annotations

from functools import partial
from pathlib import Path

import numpy as np
import shapely
from scipy import ndimage

from ..config import ROOT
from ..geo import Grid
from ..mesh import Mesh
from . import vehicles
from .terrain import sample
from .walks import aside

TARGET = ROOT / "godot" / "assets" / "town" / "props.land"
VEHICLES = {"scooter": vehicles.scooter, "car": vehicles.sedan, "hatch": vehicles.hatch, "suv": vehicles.suv, "van": vehicles.van, "truck": vehicles.truck, "bicycle": vehicles.bicycle, "rental": vehicles.rental, "dock": vehicles.dock, "hoop": vehicles.hoop,
            "bus": vehicles.minibus, "escooter": vehicles.escooter, "stand": vehicles.stand}
KINDS = ("lamp", "post", "pole", "wire", "signal", "hydrant", "mirror", "cone", "stake", "chain", *VEHICLES)
# How a vertex is shown, kept in the alpha of its colour: plain, painted in the colour of the copy, glass, shining, bare metal.
PLAIN, PAINT, PANE, SHINE, METAL = 0.0, 0.25, 0.5, 0.75, 1.0
BLACK, GREY, STEEL = (0.025, 0.025, 0.027), (0.30, 0.30, 0.29), (0.42, 0.43, 0.43)
PAINTS = np.array([[0.62, 0.62, 0.60], [0.62, 0.62, 0.60], [0.33, 0.34, 0.35], [0.33, 0.34, 0.35], [0.03, 0.03, 0.035], [0.05, 0.055, 0.065], [0.55, 0.55, 0.53], [0.20, 0.21, 0.22], [0.025, 0.04, 0.10], [0.24, 0.02, 0.02], [0.17, 0.15, 0.12], [0.10, 0.15, 0.20]], np.float32)
TAXI = np.array([0.55, 0.30, 0.015])
CARS = ((0.08, "van"), (0.30, "hatch"), (0.62, "suv"), (1.0, "car"))  # what stands on parking lots, as rising shares
SCOOTERS = np.array([[0.60, 0.60, 0.58], [0.60, 0.60, 0.58], [0.03, 0.03, 0.035], [0.03, 0.03, 0.035], [0.50, 0.50, 0.48], [0.10, 0.10, 0.11], [0.28, 0.02, 0.02], [0.04, 0.08, 0.20], [0.28, 0.29, 0.30], [0.20, 0.21, 0.22], [0.42, 0.30, 0.10], [0.12, 0.22, 0.21], [0.36, 0.25, 0.25]], np.float32)

BICYCLES = np.array([[0.03, 0.03, 0.035], [0.03, 0.03, 0.035], [0.45, 0.45, 0.45], [0.30, 0.31, 0.32], [0.02, 0.05, 0.14], [0.28, 0.02, 0.02], [0.04, 0.14, 0.20], [0.52, 0.52, 0.50], [0.10, 0.16, 0.08], [0.36, 0.30, 0.20], [0.40, 0.18, 0.20]], np.float32)


def _lamp() -> Mesh:
    """Eight metres tall; the arm reaches along x over the road."""
    m = Mesh()
    m.lathe((0, 0, 0), [(0.0, 0.0), (0.16, 0.0), (0.14, 0.9), (0.09, 0.95), (0.055, 7.4)], "painted_metal", STEEL, segments=8)
    m.beam((0, 0, 7.35), (0.7, 0, 7.95), 0.07, 0.07, "painted_metal", STEEL)
    m.beam((0.7, 0, 7.95), (1.9, 0, 8.1), 0.06, 0.06, "painted_metal", STEEL)
    m.box((2.15, 0, 8.05), (0.75, 0.26, 0.10), "painted_metal", STEEL)
    m.box((2.15, 0, 8.03), (0.55, 0.20, 0.025), "lamp", (0.65, 0.62, 0.54))
    return m


def _post() -> Mesh:
    """The low black lamp beside footpaths of schools and parks: a flat head on a slim pole."""
    m, black = Mesh(), (0.030, 0.031, 0.034)
    m.lathe((0, 0, 0), [(0.0, 0.0), (0.075, 0.0), (0.075, 0.55), (0.045, 0.60), (0.038, 4.55), (0.0, 4.55)], "painted_metal", black, segments=8)
    m.box((0.27, 0, 4.42), (0.66, 0.24, 0.055), "painted_metal", black)
    m.box((0.36, 0, 4.408), (0.40, 0.18, 0.014), "lamp", (0.65, 0.62, 0.54))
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


def _hydrant() -> Mesh:
    """Red, 80 cm tall, with an outlet to each side and one to the street (x)."""
    m, red = Mesh(), (0.36, 0.028, 0.018)
    m.lathe((0, 0, 0), [(0.0, 0.0), (0.16, 0.0), (0.16, 0.05), (0.095, 0.06), (0.09, 0.50), (0.12, 0.52), (0.12, 0.58), (0.10, 0.60), (0.09, 0.68), (0.05, 0.74), (0.03, 0.75), (0.03, 0.80), (0.0, 0.80)], "painted_metal", red, segments=12)
    for way, r in (((1, 0), 0.055), ((0, 1), 0.042), ((0, -1), 0.042)):
        w = np.array(way, float)
        for near, far, thick, colour in ((0.07, 0.15, r, red), (0.15, 0.19, r * 1.25, (0.45, 0.44, 0.42))):
            m.beam((*w * near, 0.44), (*w * far, 0.44), 2 * thick, 2 * thick, "painted_metal", colour)
    return m


def _mirror() -> Mesh:
    """The round mirror at blind corners: an orange post, the glass bulges towards x under a small hood."""
    m, orange = Mesh(), (0.62, 0.17, 0.02)
    m.lathe((0, 0, 0), [(0.0, 0.0), (0.045, 0.0), (0.045, 2.75), (0.0, 2.75)], "painted_metal", orange, segments=8)
    a = np.linspace(0, 2 * np.pi, 25)
    rows = [np.column_stack([np.full(25, 0.05 + x), r * np.cos(a), 2.45 + r * np.sin(a)]) for r, x in ((0.40, 0.03), (0.385, 0.05), (0.30, 0.085), (0.16, 0.115), (0.0, 0.125))]
    i = np.arange(24)
    grid = lambda k, n: np.concatenate([np.column_stack([i + k * 25, i + k * 25 + 1, i + k * 25 + 26]), np.column_stack([i + k * 25, i + k * 25 + 26, i + k * 25 + 25])])
    m.add(np.concatenate(rows[1:]), np.concatenate([grid(k, 25) for k in range(3)]), vehicles.METAL, (0.80, 0.82, 0.84), smooth=True)
    m.add(np.concatenate(rows[:2]), grid(0, 25), "painted_metal", orange)
    m.add(rows[0], [[0, k + 1, k] for k in range(1, 23)], "painted_metal", orange)
    hood = np.concatenate([np.column_stack([np.full(13, x), 0.42 * np.cos(a[:13]), 2.45 + 0.42 * np.sin(a[:13])]) for x in (0.05, 0.24)])
    k = np.arange(12)
    m.add(hood, np.concatenate([np.column_stack([k, k + 13, k + 14]), np.column_stack([k, k + 14, k + 1])]), "painted_metal", orange)
    return m


def _cone() -> Mesh:
    m = Mesh()
    m.box((0, 0, 0), (0.36, 0.36, 0.035), "painted_metal", (0.40, 0.055, 0.015))
    for z0, z1, colour in ((0.035, 0.30, (0.52, 0.075, 0.018)), (0.30, 0.44, (0.62, 0.62, 0.60)), (0.44, 0.70, (0.52, 0.075, 0.018))):
        r = lambda z: 0.145 - 0.165 * z
        m.lathe((0, 0, 0), [(r(z0), z0), (r(z1), z1)] + ([(0.0, z1)] if z1 > 0.6 else []), "painted_metal", colour, segments=12)
    return m


RUST = (0.075, 0.040, 0.026)


def _stake() -> Mesh:
    """An iron post beside a mountain path, driven into the scree."""
    m = Mesh()
    m.lathe((0, 0, 0), [(0.0, -0.4), (0.032, -0.4), (0.032, 1.12), (0.0, 1.13)], "painted_metal", RUST, segments=7)
    m.box((0, 0, 0.98), (0.09, 0.09, 0.05), "painted_metal", (0.055, 0.032, 0.022))
    return m


def _chain() -> Mesh:
    """One metre along x stands for the way between two iron posts, with a chain hanging down in between. Its links stand crosswise."""
    m, links = Mesh(), 26
    t = np.linspace(0, 1, links + 1)
    line = 0.98 - 0.26 * 4 * t * (1 - t)
    for k in range(links):
        a, b, across = (t[k] - 0.006, 0.0, line[k]), (t[k + 1] + 0.006, 0.0, line[k + 1]), 0.020
        side = np.array([0, across, 0]) if k % 2 else np.array([0, 0, across])
        m.add(np.array([a + side, b + side, b - side, a - side]), np.array([[0, 1, 2], [0, 2, 3]]), "painted_metal", RUST)
    return m


def models(target: Path = TARGET) -> Path:
    """Write the model of every kind into one file for the game. Vehicles have a second, simple one for further away."""
    from ..region import files

    sections = {}
    makers = {"lamp": _lamp, "post": _post, "pole": _pole, "wire": _wire, "signal": _signal, "hydrant": _hydrant, "mirror": _mirror, "cone": _cone, "stake": _stake, "chain": _chain, **VEHICLES, **{f"{kind}_far": partial(make, True) for kind, make in VEHICLES.items()}}
    for kind, make in makers.items():
        mesh = make()
        rows = []
        for (surface, colour, _), parts in mesh.groups.items():
            paint = np.allclose(colour, vehicles.MARKER, atol=2e-3)
            how = PAINT if paint else PANE if surface == "glass" else SHINE if surface == "lamp" else METAL if surface == vehicles.METAL else PLAIN
            for v, n, _ in parts:
                rows.append(np.column_stack([v, n, np.broadcast_to([*((1.0, 1.0, 1.0) if paint else colour), how], (len(v), 4))]))
        data = np.concatenate(rows)
        unique, index = np.unique(np.round(data, 4), axis=0, return_inverse=True)
        game = lambda v: np.column_stack([v[:, 0], v[:, 2], -v[:, 1]]).astype("<f4")
        sections |= {f"{kind}.vertex": game(unique[:, :3]), f"{kind}.normal": game(unique[:, 3:6]), f"{kind}.colour": unique[:, 6:].astype("<f4"), f"{kind}.index": index.reshape(-1, 3)[:, ::-1].reshape(-1).astype("<i4")}
    files.write(target, sections, {"kinds": list(makers)})
    return target


# ---------------------------------------------------------------- where they stand

def _matrix(x, y, z, way, tint, length=1.0) -> np.ndarray:
    """Rows for the game: a 3 x 4 matrix that turns the x axis of the model towards way, then a colour."""
    x, y, z = (np.asarray(v, float) for v in (x, y, z))
    n, zero = len(x), np.zeros(len(x))
    dx, dy = way[:, 0], way[:, 1]
    length = np.broadcast_to(length, n)
    return np.column_stack([length * dx, zero, dy, x, zero, zero + 1, zero, z, -length * dy, zero, dx, -y, np.broadcast_to(tint, (n, 3)), zero]).astype(np.float32)


def park(cars: list[np.ndarray], scooters: list[np.ndarray], height: np.ndarray, grid: Grid, seed: int, bikes: list[np.ndarray] = ()) -> dict[str, np.ndarray]:
    """Vehicles on the places of parking lots: rows of x, y and the direction in which a place opens. Some lots are full, others nearly empty."""
    dice = np.random.default_rng([seed, 6])
    found: dict[str, list] = {}
    for kinds, rows in ((CARS, cars), (((1.0, "scooter"),), scooters)):
        for lot in rows:
            full = dice.uniform(0.25, 0.9)
            spot = lot[dice.random(len(lot)) < full]
            if not len(spot):
                continue
            n = len(spot)
            turn = np.where(dice.random(n) < 0.55, 1.0, -1.0) if kinds is CARS else -np.ones(n)
            way = spot[:, 2:4] * turn[:, None] + dice.normal(0, 0.02 if kinds is CARS else 0.09, (n, 2))
            way /= np.hypot(*way.T)[:, None]
            at = spot[:, :2] + dice.normal(0, 0.09, (n, 2))
            z = sample(height, grid, *at.T) + 0.045
            paints = PAINTS if kinds is CARS else SCOOTERS
            tint, sort, low = paints[dice.integers(0, len(paints), n)], dice.random(n), 0.0
            for high, name in kinds:
                chosen = (sort >= low) & (sort < high)
                low = high
                if chosen.any():
                    found.setdefault(name, []).append(_matrix(*at[chosen].T, z[chosen], way[chosen], tint[chosen]))
    for lot in bikes:
        if not len(lot):
            continue
        n = len(lot)
        z, way = sample(height, grid, *lot[:, :2].T) + 0.03, lot[:, 2:4]
        found.setdefault("hoop", []).append(_matrix(*(lot[::2, :2] + 0.27 * np.column_stack([-way[::2, 1], way[::2, 0]])).T, z[::2], way[::2], (1, 1, 1)))
        # They stand close together in some places and leave gaps in others, a few the other way round.
        near = np.clip(np.sin(np.arange(n) / 4.5 + dice.uniform(0, 6)) * 0.4 + dice.uniform(0.35, 0.8), 0.05, 0.97)
        i = np.nonzero(dice.random(n) < near)[0]
        angle = np.radians(dice.normal(0, 7, len(i))) + np.pi * (dice.random(len(i)) < 0.15)
        way = np.column_stack([way[i, 0] * np.cos(angle) - way[i, 1] * np.sin(angle), way[i, 0] * np.sin(angle) + way[i, 1] * np.cos(angle)])
        at = lot[i, :2] + way * dice.normal(0, 0.10, len(i))[:, None]
        found.setdefault("bicycle", []).append(_matrix(*at.T, z[i], way, BICYCLES[dice.integers(0, len(BICYCLES), len(i))]))
    return {k: np.concatenate(v) for k, v in found.items()}


def rails(features: list[dict], height: np.ndarray, grid: Grid, limit: float, above: float) -> dict[str, np.ndarray]:
    """Iron posts with a chain where a path crosses steep bare ground above the last trees, on the side where one would fall. above: metres of the last trees."""
    posts, chains, gap = [], [], 2.2
    east, south = np.gradient(ndimage.gaussian_filter(height, 1.5), grid.spacing, axis=(1, 0)) if np.isfinite(above) else (None, None)  # upwards
    for item in features:
        if east is None or item["kind"] != "highway" or item["type"] not in ("path", "footway", "steps") or item["shape"] != "line" or len(item["points"]) < 2:
            continue
        line = shapely.LineString(np.asarray(item["points"], float)[:, :2])
        p = shapely.get_coordinates(shapely.line_interpolate_point(line, np.arange(0.0, line.length, gap)))
        if len(p) < 6:
            continue
        way = np.gradient(p, axis=0)
        way /= np.maximum(np.hypot(*way.T), 1e-6)[:, None]
        fall = np.column_stack([-sample(east, grid, *p.T), sample(south, grid, *p.T)])
        steep = (np.hypot(*fall.T) > 0.62) & (sample(height, grid, *p.T) > above) & (np.abs(p).max(1) < limit)
        steep = ndimage.binary_opening(ndimage.binary_closing(steep, iterations=4), iterations=3)
        out = np.column_stack([-way[:, 1], way[:, 0]])
        # The rail stays on one side as long as the slope does, and does not cross the path at every bend.
        side = np.where(ndimage.uniform_filter1d((out * fall).sum(1), 9, mode="nearest") < 0, -1.0, 1.0)
        q = p + out * side[:, None] * 0.85
        z = sample(height, grid, *q.T)
        posts.append(_matrix(*q[steep].T, z[steep], way[steep], (1, 1, 1)))
        a = np.nonzero(steep[:-1] & steep[1:] & (side[:-1] == side[1:]))[0]
        if len(a):
            run = q[a + 1] - q[a]
            long = np.maximum(np.hypot(*run.T), 0.1)
            hung = _matrix(*q[a].T, z[a], run / long[:, None], (1, 1, 1), long)
            hung[:, 4] = z[a + 1] - z[a]
            chains.append(hung[long < 2 * gap])
    return {k: np.concatenate(v) for k, v in (("stake", posts), ("chain", chains)) if v and sum(map(len, v))}


def off_paths(found: dict[str, np.ndarray], paths: list, height: np.ndarray, kerb: np.ndarray, grid: Grid) -> dict[str, np.ndarray]:
    """Nothing blocks a footpath: lamps along roads stand at its edge, low lamps beside it, and vehicles that would stand on it are left out. Power poles stay, as they do."""
    result = {}
    for kind, rows in found.items():
        places = np.column_stack([rows[:, 3], -rows[:, 11]]).astype(float)
        if kind in ("lamp", "hydrant", "mirror"):
            moved, free = aside(paths, places, -0.3)
        elif kind == "post":
            moved, free = aside(paths, places, 0.25)
            free &= kerb[tuple(np.clip(np.rint(v).astype(int), 0, grid.size - 1) for v in grid.index(*moved.T))] > 0
        elif kind in ("pole", "wire", "signal", "stake", "chain"):
            result[kind] = rows
            continue
        else:
            moved = places
            free = np.hypot(*(aside(paths, places, -0.25)[0] - places).T) < 1e-6
        rows = rows.copy()
        rows[:, 7] += sample(height, grid, *moved.T) - sample(height, grid, *places.T)
        rows[:, 3], rows[:, 11] = moved[:, 0], -moved[:, 1]
        if free.any():
            result[kind] = rows[free]
    return result


def rentals(features: list[dict], lines: list[dict], height: np.ndarray, grid: Grid, limit: float, walled: np.ndarray, kerb: np.ndarray, seed: int) -> dict[str, np.ndarray]:
    """Stations of rental bicycles and kick scooters: a row of docks along the closest road, most of them taken."""
    import shapely

    dice, found = np.random.default_rng([seed, 9]), {"rental": [], "dock": [], "escooter": [], "stand": []}
    roads = [shapely.LineString(road["line"][:, :2]) for road in lines if len(road["line"]) > 1]
    look = lambda field, p: field[tuple(np.clip(np.rint(v).astype(int), 0, grid.size - 1) for v in grid.index(p[:, 0], p[:, 1]))]
    if not roads:
        return {}
    tree = shapely.STRtree(roads)
    for f in features:
        if f["type"] not in ("bicycle_rental", "kick-scooter_rental"):
            continue
        small = f["type"] != "bicycle_rental"
        spot = np.reshape([p[:2] for p in f["points"]], (-1, 2)).mean(0)
        if np.abs(spot).max() > limit:
            continue
        road = roads[tree.nearest(shapely.Point(spot))]
        s = road.project(shapely.Point(spot))
        foot, ahead = (np.asarray(road.interpolate(v).coords[0]) for v in (s, min(s + 1.0, road.length)))
        along = ahead - foot if s + 0.5 < road.length else foot - np.asarray(road.interpolate(road.length - 1.0).coords[0])
        along = along / max(np.hypot(*along), 1e-6)
        out = np.array([-along[1], along[0]])
        out = out * (1.0 if (spot - foot) @ out > 0 else -1.0)
        count = int(dice.integers(9, 22))
        p = spot + along * ((np.arange(count) - (count - 1) / 2) * 0.72)[:, None]
        p = p[~look(walled, p) & ~look(walled, p + out * 1.0) & (look(kerb, p - out * 0.9) > 0) & (look(kerb, p + out * 1.1) > 0)]
        if len(p) < 4:
            continue
        taken = dice.random(len(p)) < dice.uniform(0.4, 0.95)
        z, way = sample(height, grid, *p.T) + 0.04, np.broadcast_to(out, p.shape)
        for name, chosen in (("escooter" if small else "rental", taken), ("stand" if small else "dock", ~taken)):
            if chosen.any():
                found[name].append(_matrix(*p[chosen].T, z[chosen], way[chosen], (1, 1, 1)))
    return {k: np.concatenate(v) for k, v in found.items() if v}


def stops(features: list[dict], lines: list[dict], height: np.ndarray, grid: Grid, limit: float, seed: int) -> dict[str, np.ndarray]:
    """White minibuses that wait at the stops within a university, on the right side of the road."""
    import shapely

    grounds = [shapely.Polygon(f["points"]).buffer(0) for f in features if f["kind"] == "amenity" and f["type"] == "university" and f["shape"] == "area" and len(f["points"]) > 3]
    roads = [road for road in lines if len(road["line"]) > 1 and road["width"] >= 5.5]
    if not grounds or not roads:
        return {}
    campus, tree, dice, rows, taken = shapely.union_all(grounds), shapely.STRtree([shapely.LineString(road["line"][:, :2]) for road in roads]), np.random.default_rng([seed, 10]), [], []
    for f in features:
        if f["type"] != "bus_stop":
            continue
        spot = np.reshape([p[:2] for p in f["points"]], (-1, 2)).mean(0)
        if np.abs(spot).max() > limit or not campus.contains(shapely.Point(spot)) or dice.random() > 0.4 or any(np.hypot(*(spot - t)) < 40 for t in taken):
            continue
        road = roads[tree.nearest(shapely.Point(spot))]
        line = shapely.LineString(road["line"][:, :2])
        s = float(np.clip(line.project(shapely.Point(spot)), 5.0, max(line.length - 5.0, 5.0)))
        foot, ahead = np.asarray(line.interpolate(s).coords[0]), np.asarray(line.interpolate(min(s + 1.0, line.length)).coords[0]) - np.asarray(line.interpolate(max(s - 1.0, 0.0)).coords[0])
        ahead /= max(np.hypot(*ahead), 1e-6)
        if np.hypot(*(spot - foot)) > 25 or line.length < 12:
            continue
        right = np.array([ahead[1], -ahead[0]])
        if (spot - foot) @ right < 0:
            ahead, right = -ahead, -right
        taken.append(spot)
        at = foot + right * (road["width"] / 2 - 1.25)
        rows.append((*at, *ahead))
    if not rows:
        return {}
    p = np.array(rows)
    return {"bus": _matrix(*p[:, :2].T, sample(height, grid, *p[:, :2].T) + 0.045, p[:, 2:], (0.62, 0.62, 0.60))}


def lanterns(features: list[dict], lines: list[dict], height: np.ndarray, grid: Grid, limit: float, walled: np.ndarray, kerb: np.ndarray) -> dict[str, np.ndarray]:
    """Lamps that the map knows, high ones at roads and low ones elsewhere, and low ones along the footpaths of schools and parks where it knows none."""
    import shapely

    look = lambda field, p: field[tuple(np.clip(np.rint(v).astype(int), 0, grid.size - 1) for v in grid.index(p[:, 0], p[:, 1]))]
    known = _known_lamps(features, limit)
    found: dict[str, list] = {"lamp": [], "post": []}
    roads = [road for road in lines if road["item"]["kind"] == "highway" and road["width"] >= 3.5 and len(road["line"]) > 1]
    ways, walks = [shapely.LineString(road["line"][:, :2]) for road in roads], []
    for f in features:
        if f["kind"] == "highway" and f["type"] in ("footway", "pedestrian", "cycleway") and f["shape"] == "line" and len(f["points"]) > 1 and f["tags"].get("tunnel", "no") == "no":
            walks.append(shapely.LineString(np.asarray(f["points"], float)[:, :2]))
    tree, paths = shapely.STRtree(ways), shapely.STRtree(walks)

    def beside(line, p):
        foot = np.asarray(line.interpolate(line.project(shapely.Point(p))).coords[0])
        out = p - foot
        far = float(np.hypot(*out))
        return foot, out / far if far > 0.05 else np.array([1.0, 0.0]), far

    for p in known:
        if ways:
            i = tree.nearest(shapely.Point(p))
            foot, out, far = beside(ways[i], p)
            if far < roads[i]["width"] / 2 + 3.0:
                found["lamp"].append((*(foot + out * (roads[i]["width"] / 2 + 0.6)), *-out))
                continue
        found["post"].append((*p, *(-beside(walks[paths.nearest(shapely.Point(p))], p)[1] if walks else (1.0, 0.0))))
    places = [shapely.Polygon(f["points"]).buffer(0) for f in features if f["shape"] == "area" and len(f["points"]) > 3 and (f["kind"], f["type"]) in (("amenity", "university"), ("leisure", "park"))]
    if places and walks:
        stand = [np.array(v[:2]) for rows in found.values() for v in rows]
        for line in walks:
            for part in shapely.get_parts(shapely.intersection(line, shapely.union_all([g for g in places if g.intersects(line)]))):
                if part.geom_type != "LineString" or part.length < 20:
                    continue
                for k, s in enumerate(np.arange(10.0, part.length - 4.0, 26.0)):
                    a, b = (np.asarray(part.interpolate(v).coords[0]) for v in (s - 0.5, s + 0.5))
                    out = np.array([a[1] - b[1], b[0] - a[0]]) / max(np.hypot(*(b - a)), 1e-6) * (1 if k % 2 else -1)
                    p = (a + b) / 2 + out * 1.7
                    if np.abs(p).max() < limit and all(np.hypot(*(p - q)) > 18 for q in stand) and not (len(known) and np.hypot(*(known - p).T).min() < 45):
                        stand.append(p)
                        found["post"].append((*p, *-out))
    result = {}
    for kind, rows in found.items():
        if rows:
            rows = np.array(rows, float)
            ok = ~look(walled, rows[:, :2]) & (look(kerb, rows[:, :2]) > (0.0 if kind == "lamp" else 0.5))
            if ok.any():
                result[kind] = _matrix(*rows[ok, :2].T, sample(height, grid, *rows[ok, :2].T), rows[ok, 2:], (1, 1, 1))
    return result


def _known_lamps(features: list[dict], limit: float) -> np.ndarray:
    spots = np.array([f["points"][0][:2] for f in features if f["type"] == "street_lamp" and f["shape"] == "point"], float).reshape(-1, 2)
    return spots[np.abs(spots).max(1) < limit] if len(spots) else spots


def place(lines: list[dict], height: np.ndarray, grid: Grid, limit: float, walled: np.ndarray, kerb: np.ndarray, urban: np.ndarray, seed: int, features: list[dict] = ()) -> dict[str, np.ndarray]:
    """lines from roads.lines(). walled: no room here. kerb: metres to the closest carriageway, 0 on it. urban: 0 to 1. features: where the map knows lamps, lanterns() puts them."""
    known = _known_lamps(features, limit + 60)
    dark = lambda p: np.hypot(*(p[:, None] - known).transpose(2, 0, 1)).min(1) > 32 if len(known) else np.ones(len(p), bool)
    dice = np.random.default_rng([seed, 5])
    found: dict[str, list] = {k: [] for k in KINDS}
    look = lambda field, p: field[tuple(np.clip(np.rint(v).astype(int), 0, grid.size - 1) for v in grid.index(p[:, 0], p[:, 1]))]
    level = lambda p: sample(height, grid, p[:, 0], p[:, 1])
    here = lambda p: (p >= -limit).all(1) & (p < limit).all(1)

    def parked(q, facing):
        """Cars of all kinds, those left out that would touch a wall."""
        clear = here(q) & ~look(walled, q)
        q, facing = q[clear], facing[clear]
        sort, paint = dice.random(len(q)), PAINTS[dice.integers(0, len(PAINTS), len(q))]
        for name, low, high, tint in (("truck", 0, 0.10, np.array([0.035, 0.12, 0.33])), ("van", 0.10, 0.26, None), ("hatch", 0.26, 0.46, None), ("suv", 0.46, 0.70, None), ("car", 0.70, 0.95, None), ("car", 0.95, 1.0, TAXI)):
            chosen = (sort >= low) & (sort < high)
            if chosen.any():
                found[name].append(_matrix(*q[chosen].T, level(q[chosen]) + 0.05, facing[chosen], paint[chosen] if tint is None else tint))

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
                ok = here(q) & (away > 4) & ~look(walled, q) & (look(kerb, q) > 0) & (look(urban, q) > 0.12) & dark(q)
                found["lamp"].append(_matrix(*q[ok].T, level(q[ok]), (-left * hand)[ok], (1, 1, 1)))
        elif width >= 3.5 and kind == "service" and "name" in item["tags"]:  # the roads of a campus or a park
            made = spots(road, 30.0, 10.0)
            if made:
                p, way, away = made
                left = np.column_stack([-way[:, 1], way[:, 0]])
                hand = np.where(np.arange(len(p)) % 2, 1.0, -1.0)[:, None]
                q = p + left * hand * (width / 2 + 0.6)
                ok = here(q) & (away > 2) & ~look(walled, q) & (look(kerb, q) > 0) & dark(q)
                found["lamp"].append(_matrix(*q[ok].T, level(q[ok]), (-left * hand)[ok], (1, 1, 1)))
        elif width >= 3.5 and kind in ("residential", "unclassified", "tertiary", "living_street"):
            made = spots(road, 36.0, 6.0)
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
        if kind not in ("trunk", "track") and (kind != "service" or "name" in item["tags"]):
            made = spots(road, 95.0, float(dice.uniform(15, 80)))
            if made and width >= 5.5:
                p, way, away = made
                left = np.column_stack([-way[:, 1], way[:, 0]])
                q = p - left * (width / 2 + 0.45)
                ok = here(q) & (away > 6) & ~look(walled, q) & (look(kerb, q) > 0) & ((look(urban, q) > 0.12) | (kind == "service"))
                found["hydrant"].append(_matrix(*q[ok].T, level(q[ok]), left[ok], (1, 1, 1)))
            made = spots(road, 1.0, 0.5)
            if made and width < 9 and len(made[0]) > 2:
                p, way, away = made
                left = np.column_stack([-way[:, 1], way[:, 0]])
                on = np.where(np.gradient(away) < 0, 1.0, -1.0)[:, None]  # towards the junction
                q = p + way * on * 0.8 + left * on * (width / 2 + 0.5)
                ok = here(q) & (away >= 1.0) & (away < 2.0) & (dice.random(len(p)) < 0.22) & ~look(walled, q) & (look(kerb, q) > 0)
                found["mirror"].append(_matrix(*q[ok].T, level(q[ok]), ((way * on - left * on) * 0.7071)[ok], (1, 1, 1)))
                i = np.nonzero(here(p) & (away > 1.0) & (dice.random(len(p)) < 0.006))[0]
                for n in i:  # a few cones that somebody left at the edge
                    q = p[n] + way[n] * np.arange(dice.integers(1, 4))[:, None] * 1.3 + left[n] * dice.choice((-1, 1)) * (width / 2 - 0.35) + dice.normal(0, 0.12, 2)
                    q = q[here(q) & ~look(walled, q)]
                    turn = dice.uniform(0, 2 * np.pi, len(q))
                    found["cone"].append(_matrix(*q.T, level(q) + 0.05, np.column_stack([np.cos(turn), np.sin(turn)]), (1, 1, 1)))
        if road["stand"].any() and (made := spots(road, 6.2, 4.0)):  # the bays that the shader paints on the roads of a campus
            p, way, away = made
            left = np.column_stack([-way[:, 1], way[:, 0]])
            row = np.searchsorted(road["run"], np.arange(len(p)) * 6.2 + 4.0)
            for side, hand in ((0, 1.0), (1, -1.0)):
                i = np.nonzero(road["stand"][row - 1, side] & road["stand"][np.minimum(row, len(road["run"]) - 1), side] & (dice.random(len(p)) < 0.72))[0]
                parked(p[i] + left[i] * hand * (width / 2 - 1.12) + dice.normal(0, 0.07, (len(i), 2)), way[i] * -hand)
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
                parked(q[i] + dice.normal(0, 0.10, (len(i), 2)), facing)
        # Traffic lights where two larger streets meet.
        if kind in ("primary", "secondary", "trunk") and width >= 9:
            for end in road["crossings"]:
                p, way = end[:2], end[2:4]
                left = np.array([-way[1], way[0]])
                q = (p + way * (width / 2 + 3.0) - left * (width / 2 + 0.6))[None]
                if here(q)[0] and not look(walled, q)[0]:
                    found["signal"].append(_matrix(*q.T, level(q), left[None], (1, 1, 1)))
    return {k: np.concatenate(v) for k, v in found.items() if v and sum(map(len, v))}
