"""Walk through a finished storey on paper: which rooms can be reached, and along which way.

Uses the same faces that stop the player in the game, so it finds furniture in front of doors as well as walls without one.

python -m worldgen.indoors.check nthu|nycu [NAME...]: which parts of the outer shells stand in the rooms of a campus.
"""

from __future__ import annotations

import os
import pickle
import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np
from scipy.ndimage import distance_transform_edt
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import dijkstra
from shapely import contains_xy, prepare

BODY = 0.36  # half the width of the player, and a little more
STEP = 0.1


class Ground:
    """The places on a storey where the player can stand, as a grid."""

    def __init__(self, storey, extra=()):
        self.storey = storey
        shape = storey.level.shape.buffer(1.4)
        x0, y0, x1, y1 = shape.bounds
        self.x0, self.y0 = x0, y0
        self.nx, self.ny = int((x1 - x0) / STEP) + 2, int((y1 - y0) / STEP) + 2
        solid = np.zeros((self.nx, self.ny), bool)
        a, b = self._walls(np.asarray(storey.sheet.solid))
        count = (np.hypot(*(b - a).T) / (STEP * 0.5)).astype(int) + 2
        first = np.repeat(np.cumsum(count) - count, count)
        t = (np.arange(count.sum()) - first) / np.repeat(count - 1, count)
        solid[self.index(np.repeat(a, count, 0) + np.repeat(b - a, count, 0) * t[:, None])] = True
        self.gap = distance_transform_edt(~solid) * STEP
        gx, gy = np.meshgrid(self.x0 + np.arange(self.nx) * STEP, self.y0 + np.arange(self.ny) * STEP, indexing="ij")
        self.gx, self.gy = gx, gy
        inside = np.zeros_like(solid)
        for room, inner in zip(storey.level.rooms, storey.inner):
            if inner.is_empty or room.group == "lift":
                continue
            part = inner
            if room.group == "stairs":
                part = storey._landing(room.shaft, inner)
            if not part.is_empty:
                window, found = self._mask(part.buffer(0.02))
                inside[window] |= found
        for w in storey.level.ways:  # the thickness of the wall in a doorway
            if w.style != "view":
                n = np.array([-w.along[1], w.along[0]])
                deep = storey.house.depth + 1.3 if w.style == "entrance" else 0.2
                reach = w.width / 2 + deep
                i, j = (max(0, int((c - o - reach) / STEP)) for c, o in ((w.place[0], self.x0), (w.place[1], self.y0)))
                window = slice(i, i + int(2 * reach / STEP) + 3), slice(j, j + int(2 * reach / STEP) + 3)
                d = np.stack([gx[window] - w.place[0], gy[window] - w.place[1]], -1)
                inside[window] |= (np.abs(d @ w.along) < w.width / 2) & (np.abs(d @ n) < deep)
        self.free = inside & (self.gap > BODY - STEP * 0.7)

    def _mask(self, shape) -> tuple[tuple[slice, slice], np.ndarray]:
        """Which cells of a part of the grid lie in a shape."""
        x0, y0, x1, y1 = shape.bounds
        window = slice(max(0, int((x0 - self.x0) / STEP)), int((x1 - self.x0) / STEP) + 2), slice(max(0, int((y0 - self.y0) / STEP)), int((y1 - self.y0) / STEP) + 2)
        prepare(shape)
        return window, contains_xy(shape, self.gx[window], self.gy[window])

    def _walls(self, faces: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        """Lines where solid faces cross the height of the player's body, as their two ends."""
        if not len(faces):
            return np.zeros((0, 2)), np.zeros((0, 2))
        n = np.cross(faces[:, 1] - faces[:, 0], faces[:, 2] - faces[:, 0])
        n = np.abs(n[:, 2]) / np.maximum(np.linalg.norm(n, axis=1), 1e-9)
        faces = faces[(n < 0.6) & (faces[..., 2].max(1) > 0.35) & (faces[..., 2].min(1) < 1.7)]
        p = faces[..., :2]
        side = np.roll(p, -1, 1) - p
        longest = np.argmax((side ** 2).sum(2), axis=1)
        k = np.arange(len(p))
        return p[k, longest], p[k, (longest + 1) % 3]

    def index(self, p) -> tuple[np.ndarray, np.ndarray]:
        p = np.asarray(p, float).reshape(-1, 2)
        return np.clip(((p[:, 0] - self.x0) / STEP).round().astype(int), 0, self.nx - 1), np.clip(((p[:, 1] - self.y0) / STEP).round().astype(int), 0, self.ny - 1)

    def nearest(self, p, reach: float = 1.0) -> int | None:
        """The free cell nearest to a place."""
        i, j = (max(0, int((c - o - reach) / STEP)) for c, o in ((p[0], self.x0), (p[1], self.y0)))
        window = slice(i, i + int(2 * reach / STEP) + 3), slice(j, j + int(2 * reach / STEP) + 3)
        away = np.where(self.free[window], np.hypot(self.gx[window] - p[0], self.gy[window] - p[1]), 1e9)
        if not away.size or away.min() >= reach:
            return None
        a, b = np.unravel_index(int(np.argmin(away)), away.shape)
        return int(np.ravel_multi_index((a + i, b + j), self.free.shape))

    def walk(self, start) -> bool:
        """Find the way from one place to all others."""
        self.away = np.full(self.nx * self.ny, np.inf)
        first = self.nearest(start)
        if first is None:
            return False
        cost = 1.0 + 3.0 * np.clip(0.75 - self.gap, 0, 1)  # rather through the middle
        ids = np.arange(self.nx * self.ny).reshape(self.nx, self.ny)
        rows, cols, data = [], [], []
        for da, db, long in ((1, 0, 1.0), (0, 1, 1.0), (1, 1, 1.4142), (1, -1, 1.4142)):
            sa = (slice(0, self.nx - da), slice(max(0, -db), self.ny - max(0, db)))
            sb = (slice(da, self.nx), slice(max(0, db), self.ny + min(0, db)))
            both = self.free[sa] & self.free[sb]
            rows.append(ids[sa][both]); cols.append(ids[sb][both]); data.append((long * (cost[sa] + cost[sb]) / 2)[both])
        size = self.nx * self.ny
        graph = coo_matrix((np.concatenate(data), (np.concatenate(rows), np.concatenate(cols))), shape=(size, size)).tocsr()
        self.away, self.before = dijkstra(graph, directed=False, indices=first, return_predecessors=True)
        return True

    def reaches(self, i: int) -> bool:
        """Whether some free spot of a room has a way to it."""
        inner = self.storey.inner[i]
        room = self.storey.level.rooms[i]
        shape = inner if room.group != "stairs" else self.storey._landing(room.shaft, inner)
        window, inside = self._mask(shape)
        return bool(np.isfinite(self.away.reshape(self.nx, self.ny)[window][inside & self.free[window]]).any())

    def path(self, end) -> list[np.ndarray] | None:
        """Corners of the way to a place, few enough to walk along."""
        k = self.nearest(end, 1.6)
        if k is None or not np.isfinite(self.away[k]):
            return None
        chain = []
        while k >= 0:
            chain.append(k)
            k = self.before[k]
        chain = chain[::-1]
        p, gap = np.c_[self.gx.ravel()[chain], self.gy.ravel()[chain]], self.gap.ravel()[chain]
        keep, at = [0], 0
        while at < len(p) - 1:
            step = min(len(p) - 1, at + 60)
            while step > at + 1 and not self._clear(p[at], p[step], min(gap[at:step + 1].min() - 0.03, 0.6)):
                step = at + (step - at) * 3 // 4
            keep.append(max(step, at + 1))
            at = keep[-1]
        return [p[k] for k in keep]

    def _clear(self, a, b, least: float) -> bool:
        """Whether a straight line keeps this distance to walls and furniture."""
        t = np.linspace(0, 1, int(np.hypot(*(b - a)) / (STEP * 0.5)) + 2)[:, None]
        i, j = self.index(a + (b - a) * t)
        return bool(self.free[i, j].all() and self.gap[i, j].min() >= least)


def flights(storey, shaft) -> list[tuple[float, float, float]]:
    """The way up a stair to the next storey, as (x, y, height above this floor)."""
    from .plan import TREAD
    o, u, v = storey._frame(shaft)
    from .house import HALF
    wide = shaft.width - 2 * HALF
    lane, high = (wide - 0.12) / 2, storey.level.high
    n = int(np.ceil(high / 0.172 / 2))
    start, end = shaft.landing, shaft.landing + (n - 1) * TREAD
    spots = [(lane / 2, start - 0.55, 0.0), (lane / 2, end + 0.62, high / 2), (wide - lane / 2, end + 0.62, high / 2), (wide - lane / 2, start - 0.55, high)]
    return [(*(o + v * x + u * y), z) for x, y, z in spots]


# ---------------------------------------------------------------- outer faces inside rooms

def _spaces(blob: bytes) -> list[tuple]:
    """The rooms of a house: storey, kind, label, outline a little inside the walls in metres of its builder, floor and ceiling."""
    from .plan import lay_out
    house = pickle.loads(blob)
    try:
        lay_out(house)
    except Exception:  # noqa: BLE001  the insides tell what is wrong with it
        return []
    result = []
    for level in house.levels:
        for room in level.rooms:
            for part in getattr(room.shape.buffer(-0.4), "geoms", [room.shape.buffer(-0.4)]):
                if part.area > 0.2:
                    result.append((level.index, room.kind, room.label, house.outside(part.exterior.coords), level.z, level.z + level.high * room.tall))
    return result


def strangers(m, names=(), workers: int = 6) -> list[dict]:
    """Faces of a finished model that stand in the middle of a room, by house, storey, room and material, largest first."""
    from shapely.geometry import Polygon
    from .shell import subtract
    houses = [h for h in m.houses if not names or h.name in names]
    faces, marks = [], []
    for k, ((surface, colour, *_), parts) in enumerate(m.groups.items()):
        for v, *_ in parts:
            faces.append(np.asarray(v, float).reshape(-1, 3, 3))
            marks.append(np.full(len(faces[-1]), k))
    faces, marks = np.concatenate(faces), np.concatenate(marks)
    low, high, keys = faces.min(1), faces.max(1), list(m.groups)
    area = lambda c: float(np.linalg.norm(np.cross(c[:, 1] - c[:, 0], c[:, 2] - c[:, 0]), axis=1).sum() / 2)
    found = {}
    os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
    with ProcessPoolExecutor(min(workers, max(len(houses), 1))) as pool:
        for house, spaces in zip(houses, pool.map(_spaces, [pickle.dumps(h) for h in houses])):
            if not spaces:
                continue
            corners = np.concatenate([m.scene(np.asarray(v.shape.exterior.coords)[:, :2]) for v in house.volumes])
            (x0, y0), (x1, y1) = corners.min(0), corners.max(0)
            near = np.flatnonzero((low[:, 0] < x1) & (high[:, 0] > x0) & (low[:, 1] < y1) & (high[:, 1] > y0))
            for storey, kind, label, ring, z0, z1 in spaces:
                shape = Polygon(m.scene(np.asarray(ring)[:, :2]))
                x0, y0, x1, y1 = shape.bounds
                at = near[(low[near, 0] < x1) & (high[near, 0] > x0) & (low[near, 1] < y1) & (high[near, 1] > y0) & (low[near, 2] < z1 - 0.5) & (high[near, 2] > z0 + 0.1)]
                for k in np.unique(marks[at]):
                    c = faces[at[marks[at] == k]]
                    blank = np.zeros((len(c) * 3, 5))
                    left = subtract(c.reshape(-1, 3), blank[:, :3], blank[:, 3:], shape, z0 + 0.1, z1 - 0.5)[0].reshape(-1, 3, 3)
                    much = area(c) - area(left)
                    if much > 0.05:
                        entry = found.setdefault((house.name, storey, kind, label, keys[k][0], keys[k][1]), [0.0, 0.0])
                        entry[0] += much
                        entry[1] = max(entry[1], float(np.clip(c[..., 2].max(), z0, z1) - z0))
    rows = [dict(zip(("house", "storey", "kind", "label", "surface", "colour"), key), area=round(v[0], 2), top=round(v[1], 2)) for key, v in found.items()]
    return sorted(rows, key=lambda r: -r["area"])


def _campus(which: str):
    """The finished shells of a campus, on the ground of its built scene."""
    import importlib
    import json
    from ..compose import terrain
    from ..config import SCENES_DIR
    from ..geo import Grid, LocalFrame
    from ..landmarks.nthu import kit
    model = importlib.import_module(f"worldgen.landmarks.{which}")
    folder = SCENES_DIR / "清華大學與交通大學"
    scene, features = (json.loads((folder / f"{name}.json").read_text("utf-8")) for name in ("scene", "features"))
    grid = Grid(scene["near"]["size"], scene["near"]["spacing"])
    near = np.fromfile(folder / "near.r32", "<f4").reshape(grid.size, grid.size)
    if hasattr(model, "amend"):
        model.amend(features)
    return model.build(LocalFrame(scene["lat"], scene["lon"]), lambda x, y: terrain.sample(near, grid, x, y), features)


if __name__ == "__main__":
    for r in strangers(_campus(sys.argv[1]), sys.argv[2:]):
        print(f"{r['house']}  storey {r['storey']}  {r['kind']} {r['label']}  {r['surface']} {tuple(round(c, 2) for c in r['colour'])}  {r['area']} m2, up to {r['top']} m above the floor")
