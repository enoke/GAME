"""Streams that follow from the shape of the land, for places where no map data could be fetched."""

from __future__ import annotations

import heapq

import numpy as np

from ..geo import Grid

STREAM_AREA = 0.5e6  # square metres of land that drain through a point before a stream shows
RIVER_AREA = 12e6


def flow(height: np.ndarray, inflow: np.ndarray | None = None) -> tuple[np.ndarray, np.ndarray]:
    """Flood the grid from its border. Returns the cell each cell drains to (-1 at the border) and the cells upstream."""
    rows, cols = height.shape
    level = height.astype(float).ravel().tolist()
    target = np.full(rows * cols, -1, np.int32)
    seen = bytearray(rows * cols)
    heap, order = [], []
    for r in range(rows):
        for c in (range(cols) if r in (0, rows - 1) else (0, cols - 1)):
            i = r * cols + c
            seen[i] = 1
            heap.append((level[i], i))
    heapq.heapify(heap)
    around = (-cols - 1, -cols, -cols + 1, -1, 1, cols - 1, cols, cols + 1)
    while heap:
        here, i = heapq.heappop(heap)
        order.append(i)
        if i < cols or i >= (rows - 1) * cols or i % cols in (0, cols - 1):
            inner = [j for j in (i + s for s in around) if 0 <= j < rows * cols and abs(j % cols - i % cols) <= 1]
        else:
            inner = [i + s for s in around]
        for j in inner:
            if not seen[j]:
                seen[j] = 1
                target[j] = i
                heapq.heappush(heap, (max(level[j], here + 1e-4), j))
    total = np.ones(rows * cols) if inflow is None else 1 + inflow.ravel().astype(float)
    for i in reversed(order):
        if target[i] >= 0:
            total[target[i]] += total[i]
    return target.reshape(height.shape), total.reshape(height.shape)


def streams(height: np.ndarray, grid: Grid, far: np.ndarray | None = None, far_grid: Grid | None = None, step: int = 4) -> list[dict]:
    """River lines in the same form as the map data. Water from outside the near terrain is counted too."""
    small = height[::step, ::step]
    cell = grid.spacing * step
    inflow = np.zeros_like(small, np.float32)
    if far is not None:
        jump = 2
        wide, wide_cell = far[::jump, ::jump], far_grid.spacing * jump
        target, area = flow(wide)
        r, c = np.unravel_index(np.arange(wide.size), wide.shape)
        x, y = -far_grid.half + c * wide_cell, far_grid.half - r * wide_cell
        inside = np.maximum(np.abs(x), np.abs(y)) < grid.half - wide_cell / 2
        to = target.ravel()
        for i in np.nonzero(~inside & (to >= 0) & inside[to] & (area.ravel() * wide_cell**2 > STREAM_AREA))[0]:
            row, col = grid.index(x[i], y[i])
            row, col = (int(np.clip(v / step, 0, small.shape[0] - 1)) for v in (row, col))
            reach = int(2 * wide_cell / cell)
            r0, c0 = max(0, row - reach), max(0, col - reach)
            window = small[r0:row + reach + 1, c0:col + reach + 1]
            low = np.unravel_index(int(np.argmin(window)), window.shape)
            inflow[r0 + low[0], c0 + low[1]] += area.ravel()[i] * wide_cell**2 / cell**2
    target, count = flow(small, inflow)
    area, to = count.ravel() * cell**2, target.ravel()
    wet = area > STREAM_AREA
    fed = np.zeros(wet.size, bool)
    fed[to[wet & (to >= 0)]] = True
    done, lines = np.zeros(wet.size, bool), []
    for head in np.nonzero(wet & ~fed)[0]:
        i, path = int(head), []
        while i >= 0:
            path.append(i)
            if done[i]:
                break
            done[i] = True
            i = int(to[i])
        if len(path) < 6:
            continue
        r, c = np.unravel_index(path, small.shape)
        points = np.stack([-grid.half + c * cell, grid.half - r * cell], 1).astype(float)
        # Three rounds of averaging turn the staircase of cells into a curve.
        for _ in range(3):
            points[1:-1] = (points[:-2] + 2 * points[1:-1] + points[2:]) / 4
        size = float(area[path[len(path) // 2]])
        lines.append({"kind": "waterway", "type": "river" if size > RIVER_AREA else "stream", "shape": "line",
                      "tags": {"width": str(round(float(np.clip(1.2 * (size / 1e6) ** 0.5, 1.5, 40)), 1)), "source": "terrain"},
                      "points": np.round(points, 1).tolist()})
    return lines
