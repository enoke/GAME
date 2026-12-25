"""Walk through a finished storey on paper: which rooms can be reached, and along which way.

Uses the same faces that stop the player in the game, so it finds furniture in front of doors as well as walls without one.
"""

from __future__ import annotations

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
        cost = 1.0 + 3.0 * np.clip(0.75 - self.gap, 0, 1) + 15.0 * (self.gap <= BODY - STEP * 0.3)  # rather through the middle, and a long way round to one where the player just fits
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
