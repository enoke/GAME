"""How light falls on a storey, as a small picture of its plan that the shader reads.

Upper half: red is daylight from the windows of a room, green the light of its lamps, blue the shade of furniture on the
floor and alpha the lamps themselves, for their gleam on polished floors. Lower half: red and green say from where the
daylight comes (east and north, 0.5 is nowhere), blue how much a sunbeam through the windows brightens the whole room, and
alpha how high the furniture is that throws the shade. A sky or a lamp is a patch of light; what a place gets follows from
the angle under which it sees the patch. Walls stop it, because every room is reckoned alone; what is bright on one side of
an open passage shines through it like a weaker window.

A storey with halls that reach through several floors has a third part: red is the daylight just below their ceiling, green how
high the middle of their windows lies and blue how high they are. The shader goes from the floor to it with the height.
"""

from __future__ import annotations

import io

import numpy as np
from PIL import Image
from scipy.ndimage import distance_transform_edt, gaussian_filter, map_coordinates
from shapely import contains_xy, prepare, union_all
from shapely.geometry import Polygon

CELL = 0.2  # metres
BOUNCE = 0.55  # share of the light that walls, floor and ceiling give back
WHITE = 0.6  # daylight that fills the red channel, as a share of the light under the open sky
EDGE = 0.30  # how much darker a floor is right beside a wall
TALLEST = 3.0  # height of a cover that fills the alpha of the lower half
HALL = 4.4  # a room higher than this gets the third part
ROOF = 0.45  # share of the sky's light that comes through a roof of glass with louvres
VAULT = 0.16  # the same for the vaults of skylights, whose glass stands upright on the side away from the sun
HIGHEST = (12.0, 25.0)  # heights of windows and of halls that fill green and blue of the third part


def _daylight(p: np.ndarray, glass: list, area: float, high: float, level: float | None = None) -> np.ndarray:
    """Share of the sky's light that places get through windows (two ends, from and to a height above the floor, brightness beside the sky),
    and the same as an arrow towards the windows: from many sides it cancels out. level: height of the places in a hall, whose windows
    may lie far above them."""
    if not glass:
        return np.zeros((len(p), 3))
    if level is not None:  # high windows in pieces, each with its own height
        glass = [(a, b, z0 + (z1 - z0) * i / n, z0 + (z1 - z0) * (i + 1) / n, bright) for a, b, z0, z1, bright in glass for n in [max(1, round((z1 - z0) / 2.5))] for i in range(n)]
    spots, normals, size, rise = [], [], [], []
    for a, b, z0, z1, bright in glass:
        long = float(np.hypot(*(b - a)))
        k = max(1, round(long / 1.1))
        u = (b - a) / long
        spots.append(a + u * ((np.arange(k) + 0.5) / k * long)[:, None])
        normals.append(np.broadcast_to((-u[1], u[0]), (k, 2)))
        size.append(np.full(k, long / k * (z1 - z0) * bright))
        rise.append(np.full(k, 0.7 if level is None else max(((z0 + z1) / 2 - level) ** 2, 0.7)))  # most windows lie about a metre above the places that count
    spots, normals, size, rise = (np.concatenate(v) for v in (spots, normals, size, rise))
    total = np.zeros((len(p), 3))
    for start in range(0, len(p), 20000):
        d = p[start:start + 20000, None] - spots[None]
        ahead = np.maximum((d * normals).sum(2), 0.0)
        away = (d * d).sum(2) + rise
        share = size * (ahead + 0.12) / np.sqrt(away) / (np.pi * away)
        total[start:start + 20000, 0] = share.sum(1)
        total[start:start + 20000, 1:] = -(d * (share / np.sqrt(away))[..., None]).sum(1)
    total[:, 0] += size.sum() / _walls(area, high) * BOUNCE / (1 - BOUNCE) * 0.6
    return total


def skylights(house, level):
    """Where the ceiling of a storey opens to skylights on the roof. A house has them as skylights = [dict(level, ring in campus metres)], storeys
    counted from 1."""
    own = [s["ring"] for s in house.spec.get("skylights", ()) if s["level"] == level.index - house.levels[0].index + 1]
    return union_all([house.local_shape(Polygon(ring)) for ring in own])


def _from_above(p: np.ndarray, shape, drop: float, share: float = ROOF) -> np.ndarray:
    """Share of the sky's light that places get through glass above them, drop metres higher. share: how much of it the glass lets in."""
    x0, y0, x1, y1 = shape.bounds
    size = max(1.0, np.sqrt((x1 - x0) * (y1 - y0) / 900))
    spots = np.stack(np.meshgrid(np.arange(x0 + size / 2, x1, size), np.arange(y0 + size / 2, y1, size)), -1).reshape(-1, 2)
    spots, total = spots[contains_xy(shape, spots[:, 0], spots[:, 1])], np.zeros(len(p))
    for start in range(0, len(p), 20000):
        away = ((p[start:start + 20000, None] - spots[None]) ** 2).sum(2) + drop * drop
        total[start:start + 20000] = (drop * drop / (np.pi * away * away)).sum(1) * size * size
    return share * total


def _passages(storey) -> list[tuple]:
    """Openings between rooms that let light through: middle, direction, half width, height, the rooms before and behind (on the left of the
    direction), -1 outside, and how much gets through."""
    result = []
    for w in storey.level.ways:
        share = {"open": 1.0, "view": 1.0, "entrance": 0.8, "double": 0.4}.get(w.style, 0.0)
        if not share:
            continue
        if w.style == "view" and -1 in w.rooms:  # into a hall below, which is darker than the street
            share = 0.25
        left = np.array([-w.along[1], w.along[0]])
        ends = [next((i for i in w.rooms if i >= 0 and contains_xy(storey.level.rooms[i].shape, *(w.place + left * side * (storey.house.depth + 0.4 if w.style == "entrance" else 0.4)))), -1) for side in (-1, 1)]
        if ends[0] != ends[1]:
            result.append((w.place, w.along, w.width / 2, w.high, *ends, share))
    return result


def _walls(area: float, high: float) -> float:
    return 2 * area + 4 * np.sqrt(area) * high


def _lamplight(p: np.ndarray, lamps: np.ndarray, high: float) -> np.ndarray:
    """Light of the lamps of a room, 1 on the average."""
    if not len(lamps):
        return np.full(len(p), 0.45)
    total, drop = np.zeros(len(p)), max(high - 0.8, 1.2) ** 2
    for start in range(0, len(p), 20000):
        q = p[start:start + 20000, None] - lamps[None]
        total[start:start + 20000] = ((drop / ((q * q).sum(2) + drop)) ** 2).sum(1)
    return BOUNCE + (1 - BOUNCE) * total / max(total.mean(), 1e-6)


def _cover(piece) -> tuple[float, float]:
    """How high the under side of a piece of furniture hangs, and which share of its place on the floor it covers. What stands on the floor
    has none and only darkens what is beside it."""
    if not hasattr(piece, "cover"):
        size, height = 0.0, 0.0
        for points, normals, *_ in piece.parts:
            corner = points.reshape(-1, 3, 3)
            flat = np.cross(corner[:, 1] - corner[:, 0], corner[:, 2] - corner[:, 0])[:, 2] / 2
            under = np.where((flat < 0) & (corner[:, :, 2].min(1) > 0.12), -flat, 0)
            size += under.sum()
            height += (under * corner[:, :, 2].mean(1)).sum()
        share = min(1.0, size / max(piece.size[0] * piece.size[1], 0.01))
        piece.cover = (height / size, share) if share > 0.25 else (0.0, 0.0)
    return piece.cover


def chart(storey, items: list[tuple], pieces: dict) -> tuple[bytes, list[float]]:
    """The picture as a file, its rows from north to south, and where it lies: west and north edge, width and depth in metres."""
    x0, y0, x1, y1 = storey.level.shape.buffer(0.4).bounds
    nx, ny = int(np.ceil((x1 - x0) / CELL)), int(np.ceil((y1 - y0) / CELL))
    xs, ys = x0 + (np.arange(nx) + 0.5) * CELL, y1 - (np.arange(ny) + 0.5) * CELL
    day, lamp, shade, gleam, east, north, beam, tall, above, middle, hall = (np.zeros((ny, nx)) for _ in range(11))
    known = np.zeros((ny, nx), bool)
    lamps = np.array([(v[0], v[1]) for v in storey.lamps]).reshape(-1, 2)
    ways, places, open_sky = _passages(storey), {}, skylights(storey.house, storey.level)
    windows = [[(*w, 1.0) for w in glass] for glass in storey.glass]
    for c, u, half, top, before, behind, share in ways:
        if min(before, behind) < 0:  # a glass door to the street
            windows[max(before, behind)].append((c - u * half, c + u * half, 0.1, top, share) if behind >= 0 else (c + u * half, c - u * half, 0.1, top, share))
    for k, (room, inner, glass, high) in enumerate(zip(storey.level.rooms, storey.inner, windows, storey.high)):
        if inner.is_empty:
            continue
        shape = room.shape.buffer(0.02)
        a, b, c, d = shape.bounds
        at = slice(max(0, int((y1 - d) / CELL)), int((y1 - b) / CELL) + 2), slice(max(0, int((a - x0) / CELL)), int((c - x0) / CELL) + 2)
        gx, gy = np.meshgrid(xs[at[1]], ys[at[0]])
        prepare(shape)
        inside = contains_xy(shape, gx, gy)
        if not inside.any():
            continue
        p = np.c_[gx[inside], gy[inside]]
        if len(p) > 4000:  # a wide floor: reckon every third place, and what lies between from its neighbours
            rows, columns = np.arange(0, gx.shape[0] + 3, 3), np.arange(0, gx.shape[1] + 3, 3)
            q = np.stack(np.meshgrid(gx[0, 0] + columns * CELL, gy[0, 0] - rows * CELL), -1)
            i, j = np.nonzero(inside)
            spread = lambda light, q=q, i=i, j=j: map_coordinates(light.reshape(q.shape[:2]), (i / 3, j / 3), order=1)
            p = q.reshape(-1, 2)
        else:
            spread = lambda light: light
        mine = lamps[contains_xy(shape, lamps[:, 0], lamps[:, 1])] if len(lamps) else lamps
        near = distance_transform_edt(np.pad(inside, 1))[1:-1, 1:-1][inside] * CELL
        corner = 1 - EDGE * np.exp(-np.maximum(near - 0.1, 0) / 0.32)
        high = max(high, 2.0)
        sky = _daylight(p, glass, inner.area, high, 0.8 if high > HALL else None)
        open_roof = high > HALL and storey.look(room).get("ceiling") == "louvres"
        if open_roof:
            sky[:, 0] += _from_above(p, shape, high - 0.8)
        elif shape.intersection(open_sky).area > 1.0:
            sky[:, 0] += _from_above(p, shape.intersection(open_sky), high - 0.8, VAULT)
        day[at][inside] = spread(sky[:, 0]) * corner
        if high > HALL:
            above[at][inside] = spread(_daylight(p, glass, inner.area, high, high - 1.0)[:, 0] + (ROOF * 0.8 if open_roof else 0.0))
            size = [np.hypot(*(b - a)) * (z1 - z0) * bright for a, b, z0, z1, bright in glass]
            middle[at][inside] = sum(v * (z0 + z1) / 2 for v, (_, _, z0, z1, _) in zip(size, glass)) / sum(size) if size else 0.0
            hall[at][inside] = high
        places[k] = at, inside, spread, p, sky, corner, inner.area, high
        beam[at][inside] = sum(np.hypot(*(b - a)) * (z1 - z0) * bright for a, b, z0, z1, bright in glass) / _walls(inner.area, high) * BOUNCE / (1 - BOUNCE)
        lamp[at][inside] = spread(_lamplight(p, mine, high)) * corner
        known[at] |= inside
    seen = lambda q: day[min(ny - 1, max(0, int((y1 - q[1]) / CELL))), min(nx - 1, max(0, int((q[0] - x0) / CELL)))]
    through = {}
    for c, u, half, top, before, behind, share in ways:
        left = np.array([-u[1], u[0]])
        for a, b, way, source in ((c - u * half, c + u * half, behind, c - left * 0.8), (c + u * half, c - u * half, before, c + left * 0.8)):
            if min(before, behind) >= 0 and way in places:
                through.setdefault(way, []).append((a, b, 0.0, top, share * min(seen(source), 1.0)))
    for k, (at, inside, spread, p, sky, corner, area, high) in places.items():
        if k in through:
            sky = sky + _daylight(p, through[k], area, high)
            day[at][inside] = spread(sky[:, 0]) * corner
        for layer, axis in ((east, 1), (north, 2)):
            layer[at][inside] = spread(sky[:, axis] / np.maximum(sky[:, 0], 1e-6))
    for kind, x, y, z, turn, sx, sy, sz, *_ in items:
        w, d = pieces[kind].size[0] * sx / 2, pieces[kind].size[1] * sy / 2
        hanging = kind.endswith("_lamp") and z > 1.5  # a lamp on a desk is not mirrored by the floor
        if z > 0.05 and not hanging or max(w, d) < 0.12 or pieces[kind].reach[0] > 1.0:
            continue
        wide, deep, over, dark, soft = w * 0.94, d * 0.97, 0.0, 1.0, 0.13 if max(w, d) > 0.2 else 0.08
        if kind == "panel_lamp":
            dark = 0.6  # its louvre hides the tubes from whoever looks flat along the ceiling, or along a floor that mirrors it
        if not hanging:
            over, share = _cover(pieces[kind])
            wide, deep, over = w * 0.94, d * 0.94, over * sz
            plate = 4 * w * d / np.pi
            # A plate hides from the floor below it the part of the ceiling from which most of the light comes.
            dark, soft = (min(1.0, 1.7 * share * plate / (plate + over * over)), 0.07 + 0.22 * over) if over else (0.5, 0.18)
            over = over or max(pieces[kind].tall * sz, 0.3)
        reach = np.hypot(wide, deep) + 3 * soft
        at = slice(max(0, int((y1 - y - reach) / CELL)), int((y1 - y + reach) / CELL) + 1), slice(max(0, int((x - x0 - reach) / CELL)), int((x - x0 + reach) / CELL) + 1)
        gx, gy = np.meshgrid(xs[at[1]] - x, ys[at[0]] - y)
        c, s = np.cos(turn), np.sin(turn)
        out = np.hypot(np.maximum(np.abs(gx * c + gy * s) - wide, 0), np.maximum(np.abs(gy * c - gx * s) - deep, 0))
        dark = dark * np.exp(-(out / soft) ** 2)
        layer = gleam if hanging else shade
        if not hanging:
            tall[at] = np.where(dark > np.maximum(layer[at], 0.05), over, tall[at])
        layer[at] = np.maximum(layer[at], dark)
    if not known.all() and known.any():  # what lies between rooms takes after its neighbour
        away, (rows, columns) = distance_transform_edt(~known, return_indices=True)
        near = away < 4
        day, lamp, east, north, beam, above, middle, hall = (np.where(near, layer[rows, columns], 0) for layer in (day, lamp, east, north, beam, above, middle, hall))
    file = io.BytesIO()
    picture = np.stack([np.sqrt(np.clip(day / WHITE, 0, 1)), np.clip(lamp / 2, 0, 1), np.clip(shade, 0, 1), np.clip(gaussian_filter(gleam, 0.6) * 1.2, 0, 1)], -1)
    ways = np.stack([np.clip(east * 0.5 + 0.5, 0, 1), np.clip(north * 0.5 + 0.5, 0, 1), np.clip(beam * 4, 0, 1), np.clip(tall / TALLEST, 0, 1)], -1)
    # As few shades as the eye allows, because they pack well.
    parts = [(picture, np.array([85, 85, 15, 5])), (ways, np.array([51, 51, 51, 15]))]
    if hall.any():
        parts.append((np.stack([np.sqrt(np.clip(above / WHITE, 0, 1)), np.clip(middle / HIGHEST[0], 0, 1), np.clip(hall / HIGHEST[1], 0, 1), np.ones_like(hall)], -1), np.array([85, 51, 51, 1])))
    Image.fromarray(np.concatenate([np.round(part * steps) * (255 // steps) for part, steps in parts]).astype("u1")).save(file, "WEBP", lossless=True, quality=70, method=4, exact=True)
    return file.getvalue(), [round(float(v), 3) for v in (x0, -y1, nx * CELL, ny * CELL)]
