"""How much of the sky every corner of a model sees, worked out when the model is built.

The sky lights a wall from all sides, but not the inside of an arch or the space below wide eaves. The game would need
rays to know that. Here the model becomes small cubes, rays walk through them, and the result is stored with the corners.
Where the light changes within a large wall the wall is divided, because the game only blends between corners.
"""

from __future__ import annotations

import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components

RAYS = 40
BOUNCE = 0.20  # what a surface that is in the way sends on of the light it gets
TILE = 128  # cubes; rays are followed in one block of the model after the other
REACH = 40  # cubes, about how far a ray goes
ROOM = 48_000_000  # cubes in one grid
STRIDES = [1] * 12 + [2] * 7 + [3] * 4  # early steps are short, because thin things matter most close by


def _directions(count: int) -> np.ndarray:
    i = np.arange(count) + 0.5
    z = 1 - 2 * i / count
    turn = np.pi * (1 + 5**0.5) * i
    return np.c_[np.sqrt(1 - z * z) * np.cos(turn), np.sqrt(1 - z * z) * np.sin(turn), z]


def numbers(*columns) -> np.ndarray:
    """One number for every row of whole numbers, equal rows get equal numbers."""
    rows = np.column_stack(columns).astype(np.int64)
    mixed = np.zeros(len(rows), np.uint64)
    for column in rows.T.astype(np.uint64):
        mixed = (mixed ^ column) * np.uint64(0x9E3779B97F4A7C15)
        mixed ^= mixed >> np.uint64(29)
    return mixed


def _corner_key(points: np.ndarray, normals: np.ndarray) -> np.ndarray:
    return numbers(*np.round(points * 500).T, *np.round(normals * 4).T)


def _distinct(numbers: np.ndarray) -> np.ndarray:
    """np.unique without its table, which takes fifty times as long for millions of numbers."""
    numbers = np.sort(numbers)
    return numbers[np.r_[True, numbers[1:] != numbers[:-1]]]


class Cubes:
    """The cubes that the surface of a model passes through."""

    def __init__(self, corner: np.ndarray, fine: float):
        edge = np.linalg.norm(corner[:, [1, 2, 0]] - corner, axis=2)
        area = np.linalg.norm(np.cross(corner[:, 1] - corner[:, 0], corner[:, 2] - corner[:, 0]), axis=1) / 2
        self.size = float(np.clip(np.sqrt(area.sum() / 6e6) / 0.8, fine, 1.5))
        self.low = corner.reshape(-1, 3).min(0) - 2 * self.size
        step = 0.8 * self.size
        first = edge.argmax(1)  # the longest side lies along the rows of samples
        turned = np.take_along_axis(corner, ((first[:, None] + np.arange(3)) % 3)[..., None], 1)
        long = edge.max(1)
        across, up = (np.maximum(1, 2 ** np.ceil(np.log2(np.maximum(v / step, 1)))).astype(int) for v in (long, 2 * area / np.maximum(long, 1e-9)))
        found = []
        for a, u in np.unique(np.c_[across, up], axis=0):
            chosen = turned[(across == a) & (up == u)]
            s, t = np.meshgrid(np.linspace(0, 1, a + 1), np.linspace(0, 1, u + 1))
            s, t = (s * (1 - t)).ravel(), t.ravel()
            for part in np.array_split(chosen, max(1, len(chosen) * len(s) // 2_000_000)):
                points = part[:, None, 0] + s[:, None] * (part[:, 1] - part[:, 0])[:, None] + t[:, None] * (part[:, 2] - part[:, 0])[:, None]
                found.append(_distinct(self._number(points.reshape(-1, 3))))
        filled = _distinct(np.concatenate(found))
        cubes = np.stack([filled >> 40, (filled >> 20) & 0xFFFFF, filled & 0xFFFFF], 1).astype(np.int32)
        blocks, which = np.unique(cubes[:, :2] // TILE, axis=0, return_inverse=True)
        order = np.argsort(which.ravel(), kind="stable")
        ends = np.cumsum(np.bincount(which.ravel()))
        self.blocks = {tuple(block): part for block, part in zip(blocks.tolist(), np.split(cubes[order], ends[:-1]))}

    def _number(self, points: np.ndarray) -> np.ndarray:
        x, y, z = np.floor((points - self.low) / self.size).astype(np.int64).T
        return (x << 40) | (y << 20) | z

    def open(self, points: np.ndarray, normals: np.ndarray) -> np.ndarray:
        """Share of the light of the sky that arrives, 0 to 1. Points should lie a little inside their surface."""
        if not len(points):
            return np.ones(0, np.float32)
        # Fine ornaments have many corners in one place, which all see the same.
        _, first, same = np.unique(numbers(*np.floor((points - self.low) / self.size * 2.5).T, *np.round(normals * 3).T), return_index=True, return_inverse=True)
        points, normals = points[first], normals[first]
        result = np.ones(len(points), np.float32)
        at = (points - self.low) / self.size
        blocks, which = np.unique(np.floor(at[:, :2] / TILE).astype(int), axis=0, return_inverse=True)
        order, ends = np.argsort(which.ravel(), kind="stable"), np.r_[0, np.cumsum(np.bincount(which.ravel()))]
        rooms = []
        for i, (column, row) in enumerate(blocks):
            close = [self.blocks[key] for key in ((column + a, row + b) for a in (-1, 0, 1) for b in (-1, 0, 1)) if key in self.blocks]
            if not close:
                continue
            # Room on all sides, so that no ray leaves the grid and nothing has to be checked on the way.
            mine = order[ends[i]:ends[i + 1]]
            low, high = np.floor(at[mine].min(0)).astype(int) - REACH, np.ceil(at[mine].max(0)).astype(int) + REACH + 1
            cubes = np.concatenate(close)
            rooms.append((high - low, low, mine, cubes[((cubes >= low) & (cubes < high)).all(1)]))
        # Several rooms stand side by side in one grid, because many short walks take longer than a long one.
        rooms.sort(key=lambda room: room[0][2] * room[0][1])
        while rooms:
            size, count = rooms[-1][0].copy(), 1
            while count < len(rooms) and (size[0] + rooms[-count - 1][0][0]) * max(size[1], rooms[-count - 1][0][1]) * size[2] < ROOM:
                size = np.r_[size[0] + rooms[-count - 1][0][0], np.maximum(size[1:], rooms[-count - 1][0][1:])]
                count += 1
            grid, chosen, starts, first = np.zeros(size, bool), [], [], 0
            for wide, low, mine, cubes in rooms[-count:]:
                x, y, z = (cubes - low).T
                grid[x + first, y, z] = True
                chosen.append(mine)
                starts.append(at[mine] - low + (first, 0, 0))
                first += wide[0]
            del rooms[-count:]
            chosen, starts = np.concatenate(chosen), np.concatenate(starts).astype(np.float32)
            for part in np.array_split(np.arange(len(chosen)), len(chosen) // 100_000 + 1):
                result[chosen[part]] = self._walk(grid, starts[part], normals[chosen[part]])
        return result[same.ravel()]

    @staticmethod
    def _walk(grid: np.ndarray, at: np.ndarray, normal: np.ndarray) -> np.ndarray:
        flat, (_, side, tall) = grid.ravel(), grid.shape
        total, light = np.zeros(len(at)), np.zeros(len(at))
        start = at + normal.astype(np.float32) * 1.05
        for way in _directions(RAYS):
            lean = normal @ way
            chosen = np.flatnonzero(lean > 0.06)
            weight = lean[chosen] * (1.0 if way[2] > -0.05 else 0.3)  # from below comes only what the ground sends back
            total[chosen] += weight
            light[chosen] += weight * BOUNCE
            x, y, z = (start[chosen] + way * 0.6).astype(np.float32).T
            free = chosen
            for step in STRIDES:
                clear = ~flat[(x.astype(np.int32) * side + y.astype(np.int32)) * tall + z.astype(np.int32)]
                x, y, z, free, weight = x[clear], y[clear], z[clear], free[clear], weight[clear]
                x += np.float32(way[0] * step)
                y += np.float32(way[1] * step)
                z += np.float32(way[2] * step)
            light[free] += weight * (1 - BOUNCE)
        return (light / np.maximum(total, 1e-9)).astype(np.float32)


def _probe(cubes: Cubes, key: np.ndarray, points: np.ndarray, normals: np.ndarray, middle: np.ndarray) -> np.ndarray:
    """Light at corners. Those with the same key get the same value, taken a little towards the middle of all their triangles."""
    _, first, same = np.unique(key, return_index=True, return_inverse=True)
    same = same.ravel()
    inward = middle - points
    far = np.linalg.norm(inward, axis=1, keepdims=True)
    inward = inward / np.maximum(far, 1e-9) * np.minimum(far * 0.4, cubes.size * 0.9)
    pull = np.stack([np.bincount(same, inward[:, k]) for k in range(3)], 1) / np.bincount(same)[:, None]
    return cubes.open(points[first] + pull, normals[first])[same]


def bake(corner: np.ndarray, others: np.ndarray, fine: float, short: float = 3.0, rounds: int = 4, narrow: float = 1.0, fault: float = 0.12, calm: np.ndarray | None = None) -> tuple[np.ndarray, np.ndarray]:
    """corner: triangles as (n, 3, 3). others: (n, 3, m), normals first. fine: metres of the smallest cubes. Returns both with walls divided where the light needs it, and the light as last column.

    Sides shorter than short stay whole, and triangles narrower than narrow never ask for a division: a window bar
    has one value at each corner. Neither do those marked as calm, such as panes. There is room for a twelfth more
    triangles, the worst faults come first.
    """
    others = np.concatenate([others, np.broadcast_to(np.zeros(1) if calm is None else calm[:, None, None], (len(corner), 3, 1))], 2)
    cubes, normals = Cubes(corner, fine), others[..., :3]
    light = _probe(cubes, _corner_key(corner.reshape(-1, 3), normals.reshape(-1, 3)), corner.reshape(-1, 3), normals.reshape(-1, 3), np.repeat(corner.mean(1), 3, 0)).reshape(-1, 3)
    room = max(len(corner) // 12, 20_000)
    done_corner, done_other, done_light = [], [], []
    for _ in range(rounds):
        after = [1, 2, 0]
        long = np.linalg.norm(corner[:, after] - corner, axis=2)
        busy = long.max(1) > short
        for store, part in ((done_corner, corner), (done_other, others), (done_light, light)):
            store.append(part[~busy])
        corner, others, light, long = corner[busy], others[busy], light[busy], long[busy]
        if not len(corner):
            break
        wide = np.linalg.norm(np.cross(corner[:, 1] - corner[:, 0], corner[:, 2] - corner[:, 0]), axis=1) / long.max(1) > narrow
        wide &= others[:, 0, -1] < 0.5
        # Three spots on every long side, seen the same way from both triangles that share it.
        a, b = corner.reshape(-1, 3), corner[:, after].reshape(-1, 3)
        na, nb = others[..., :3].reshape(-1, 3), others[:, after, :3].reshape(-1, 3)
        la, lb = light.ravel(), light[:, after].ravel()
        side = _corner_key(a + b, na + nb)
        middle = np.repeat(corner.mean(1), 3, 0)
        wrong = np.zeros(len(a), np.float32)  # how far the light is from what the corners alone would show
        wanted = np.flatnonzero((long.ravel() > short) & np.isin(side, side[np.repeat(wide, 3)]))
        # Both triangles must ask for the same spot, whichever way round they see the side.
        swap = (np.round(a[wanted] * 500) @ [1.0, 1000.7, 1000003.3]) > (np.round(b[wanted] * 500) @ [1.0, 1000.7, 1000003.3])
        s = np.stack([np.where(swap, 1 - share, share) for share in (0.5, 0.25, 0.75)])[..., None]
        spot, lean = a[wanted] * (1 - s) + b[wanted] * s, na[wanted] * (1 - s) + nb[wanted] * s
        lean /= np.maximum(np.linalg.norm(lean, axis=2, keepdims=True), 1e-9)
        key = (side[wanted] + np.arange(3, dtype=np.uint64)[:, None]).ravel()
        seen = _probe(cubes, key, spot.reshape(-1, 3), lean.reshape(-1, 3), np.tile(middle[wanted], (3, 1))).reshape(3, -1)
        wrong[wanted] = np.abs(seen - (la[wanted] * (1 - s[..., 0]) + lb[wanted] * s[..., 0])).max(0)
        halfway = (la + lb) / 2
        halfway[wanted] = seen[0]
        # The middle of a large triangle may be dark although its sides are not.
        inner = np.flatnonzero(wide & (np.sort(long, 1)[:, 1] > 2 * short))
        lean = others[inner, :, :3].mean(1)
        seen = cubes.open(corner[inner].mean(1), lean / np.maximum(np.linalg.norm(lean, axis=1, keepdims=True), 1e-9))
        spot = inner * 3 + long[inner].argmax(1)
        wrong[spot] = np.maximum(wrong[spot], np.abs(seen - light[inner].mean(1)))
        # Every side that is cut makes one more triangle on each of its faces.
        rough = np.flatnonzero(wrong > fault)
        if len(rough) > room // 2:
            rough = rough[np.argsort(-(wrong * np.minimum(long.ravel(), 12.0))[rough], kind="stable")[:room // 2]]
        cut = np.isin(side, side[rough]).reshape(-1, 3)
        whole = ~cut.any(1)
        for store, part in ((done_corner, corner), (done_other, others), (done_light, light)):
            store.append(part[whole])
        corner, others, light, cut = corner[~whole], others[~whole], light[~whole], cut[~whole]
        if not len(corner):
            break
        room = max(0, room - int(cut.sum()))
        mids = (corner + corner[:, after]) / 2, (others + others[:, after]) / 2, halfway.reshape(-1, 3)[~whole]
        mids[1][..., :3] /= np.maximum(np.linalg.norm(mids[1][..., :3], axis=2, keepdims=True), 1e-9)
        corner, others, light = (_divide(v, m, cut) for v, m in zip((corner, others, light), mids))
    if len(corner):
        done_corner.append(corner)
        done_other.append(others)
        done_light.append(light)
    return np.concatenate(done_corner), np.concatenate([np.concatenate(done_other)[..., :-1], np.concatenate(done_light)[..., None]], 2)


def _divide(v: np.ndarray, m: np.ndarray, cut: np.ndarray) -> np.ndarray:
    """Triangles with corners v and middles of the sides m, divided at the sides that are cut."""
    result = []
    count = cut.sum(1)
    for turn in range(3):
        order = [turn, (turn + 1) % 3, (turn + 2) % 3]
        a, b, c = (v[:, k] for k in order)
        ab, bc, ca = (m[:, k] for k in order)
        one = (count == 1) & cut[:, turn]
        two = (count == 2) & ~cut[:, turn]  # side ab stays whole
        for rows, triangles in ((one, ((a, ab, c), (ab, b, c))), (two, ((a, b, bc), (a, bc, ca), (ca, bc, c)))):
            result += [np.stack([p[rows] for p in triangle], 1) for triangle in triangles]
    all_three = count == 3
    a, b, c, ab, bc, ca = v[:, 0], v[:, 1], v[:, 2], m[:, 0], m[:, 1], m[:, 2]
    result += [np.stack([p[all_three] for p in triangle], 1) for triangle in ((a, ab, ca), (ab, b, bc), (ca, bc, c), (ab, bc, ca))]
    return np.concatenate(result)


def tops(corner: np.ndarray, normals: np.ndarray) -> np.ndarray:
    """For every triangle the height from which water runs down its wall. A wall is everything that hangs together and looks the same way."""
    _, spot = np.unique(_corner_key(corner.reshape(-1, 3), normals.reshape(-1, 3)), return_inverse=True)
    n, spot = len(corner), spot.ravel()
    links = coo_matrix((np.ones(3 * n, bool), (np.repeat(np.arange(n), 3), n + spot)), (n + spot.max() + 1,) * 2)
    _, wall = connected_components(links, directed=False)
    high, low = np.full(wall.max() + 1, -np.inf), np.full(wall.max() + 1, np.inf)
    np.maximum.at(high, wall[:n], corner[..., 2].max(1))
    np.minimum.at(low, wall[:n], corner[..., 2].min(1))
    # Little dirt runs down over narrow bands and frames, so to them the edge seems further away.
    return (high + 2.0 * np.clip(1.6 - (high - low), 0, None))[wall[:n]]


def sizes(corner: np.ndarray) -> np.ndarray:
    """For every triangle the middle one of the three measures of the body it belongs to: a rail of any length counts by its thickness, a pane by its shorter side, the frame around it by the width of its bars."""
    _, spot = np.unique(numbers(*np.round(corner.reshape(-1, 3) * 500).T), return_inverse=True)
    n, spot = len(corner), spot.ravel()
    links = coo_matrix((np.ones(3 * n, bool), (np.repeat(np.arange(n), 3), n + spot)), (n + spot.max() + 1,) * 2)
    count, body = connected_components(links, directed=False)
    body, points = np.repeat(body[:n], 3), corner.reshape(-1, 3)
    heavy = np.maximum(np.bincount(body, minlength=count), 1)
    away = points - (np.stack([np.bincount(body, points[:, k], count) for k in range(3)], 1) / heavy[:, None])[body]
    spread = np.stack([np.stack([np.bincount(body, away[:, i] * away[:, j], count) for j in range(3)], 1) for i in range(3)], 1) / heavy[:, None, None]
    _, axes = np.linalg.eigh(spread)
    along = np.einsum("nk,nkj->nj", away, axes[body])
    low, high = np.full((count, 3), np.inf), np.full((count, 3), -np.inf)
    np.minimum.at(low, body, along)
    np.maximum.at(high, body, along)
    _, middle, long = np.maximum(np.sort(high - low, 1), 1e-6).T
    area = np.bincount(body[::3], np.linalg.norm(np.cross(corner[:, 1] - corner[:, 0], corner[:, 2] - corner[:, 0]), axis=1) / 2, count)
    return np.where(area < 0.5 * middle * long, 0.6 * area / long, middle)[body[::3]]
