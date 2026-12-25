"""Waterfalls. Height data rounds them off: spray hides the rock, and a cell is wider than the ledge.

find() looks where a course drops, steepen() turns the slope back into a wall, sheets() hangs the water in front of it.
"""

from __future__ import annotations

import numpy as np
from scipy import ndimage

from ..geo import Grid
from ..materials import INDEX
from .terrain import _along, sample

LEDGE = 0.60  # share of the drop at which the wall stands
WALL = 0.04   # half its thickness, as a share of the drop
GATHER = (4.0, 8.0, 12.0, 16.0, 22.0)  # metres behind the ledge at which the river is measured
FASTEST = 24.0  # metres per second at which air holds falling water back
EXACT = "worldgen:ledge"  # tag with which a landmark tells how high the ledge lies, which is then right where the map has the fall


def _number(text) -> float | None:
    try:
        return float(str(text).replace("m", "").replace(",", ".").strip())
    except ValueError:
        return None


def find(features: list[dict], courses: list[dict], height, step: float, least: float = 4.0) -> list[dict]:
    """The falls on the map that lie on a course: place of the ledge, direction, height above and below."""
    result = []
    for item in features:
        if not (item["kind"] == "waterway" and item["type"] == "waterfall") or not item["points"]:
            continue
        spot = np.asarray(item["points"], float).reshape(-1, 2).mean(0)
        best = None
        for number, course in enumerate(courses):
            away = np.hypot(*(course["path"] - spot).T)
            i = int(away.argmin())
            if away[i] < 45 and (best is None or away[i] < best[0]):
                best = float(away[i]), number, i
        if best is None:
            continue
        _, number, i = best
        course = courses[number]
        fine = _along(course["path"], 1.0)
        run = np.arange(len(fine), dtype=float)
        ground = ndimage.gaussian_filter1d(height(fine[:, 0], fine[:, 1]).astype(float), 2.0, mode="nearest")
        middle = int(np.hypot(*(fine - spot).T).argmin())
        told = _number(item["tags"].get("height"))
        # Widen the view until it holds the drop that the map tells, or as long as the ground still falls steeply.
        reach, top, foot = 6, ground[middle], ground[middle]
        limit = int(np.clip((told or 25.0) * 1.7 + 8, 20, 170))
        while reach < limit:
            a, b = max(middle - reach, 0), min(middle + reach, len(fine) - 1)
            fresh = ground[a:middle + 1].max(), ground[middle:b + 1].min()
            gained = (fresh[0] - fresh[1]) - (top - foot)
            top, foot = fresh
            if told and top - foot >= told * 0.97 or not told and reach > 14 and gained < 0.6:
                break
            reach += 4
        exact = _number(item["tags"].get(EXACT))
        if told and exact is not None:
            top, foot = exact, exact - told
        elif told:  # rapids above the ledge do not belong to the fall
            back = ground[max(middle - reach - 10, 0):middle + 1][::-1]
            brink = np.nonzero((back[10:] - back[:-10] < 1.0) & (back[:-10] > (top + foot) / 2))[0]
            top = float(back[brink[0]]) if len(brink) else top
        drop = top - foot
        if told and told > drop > told * 0.5:  # the pool is hollowed out deeper than the data shows
            foot, drop = top - told, told
        if told and exact is None:  # spray hides the wall from the survey, which shows a slope of rubble there. The river lies as low as where it flows on.
            ahead_of = ground[middle:middle + int(2.4 * told) + 26]
            calm = np.nonzero((ahead_of[:-25] - ahead_of[25:] < 1.0) & (ahead_of[:-25] < (top + foot) / 2))[0]
            low = float(ahead_of[calm[0]]) if len(calm) and ahead_of[calm[0]] < foot else foot
            if top - low <= 1.25 * told:
                foot = max(low, top - 1.08 * told)
                drop = top - foot
        if drop < least:
            continue
        window = slice(max(middle - reach, 0), min(middle + reach, len(fine) - 1) + 1)
        share = (ground[window] - foot) / drop
        below = np.nonzero(share < LEDGE)[0]
        at = middle if exact is not None else window.start + (int(below[0]) if len(below) else reach)
        ahead = fine[min(at + 8, len(fine) - 1)] - fine[max(at - 8, 0)]
        ahead = ahead / max(np.hypot(*ahead), 1e-6)
        result.append({"name": item["tags"].get("name", ""), "x": float(fine[at, 0]), "y": float(fine[at, 1]), "ahead": ahead.tolist(), "top": float(top), "foot": float(foot),
                       "course": number, "run": float(run[at] / max(run[-1], 1) * (len(course["path"]) - 1)), "width": float(course["width"]), "radius": float(1.25 * drop + 18), "exact": exact is not None})
    result.sort(key=lambda f: f["foot"] - f["top"])
    kept = []
    for fall in result:  # two entries for one and the same fall
        if all(np.hypot(fall["x"] - k["x"], fall["y"] - k["y"]) > 0.6 * k["radius"] for k in kept):
            kept.append(fall)
    return kept


def _bent(share: np.ndarray) -> np.ndarray:
    """Heights within the drop, 0 at the foot and 1 at the top: a slope of rubble, then the wall, then the brink."""
    low = 0.14 * np.clip(share / (LEDGE - WALL), 0, 1) ** 2.2
    high = 0.95 + 0.05 * np.clip((share - LEDGE - WALL) / (1 - LEDGE - WALL), 0, 1)
    t = np.clip((share - LEDGE + WALL) / (2 * WALL), 0, 1)
    return low + (high - low) * t


def steepen(height: np.ndarray, grid: Grid, falls: list[dict]) -> np.ndarray:
    if not falls:
        return height
    height = height.copy()
    for fall in falls:
        rows, cols = grid.index(np.array([fall["x"]]), np.array([fall["y"]]))
        r, c, n = int(round(float(rows[0]))), int(round(float(cols[0]))), int(np.ceil(fall["radius"] / grid.spacing)) + 2
        box = slice(max(r - n, 0), min(r + n + 1, grid.size)), slice(max(c - n, 0), min(c + n + 1, grid.size))
        if box[0].stop <= box[0].start or box[1].stop <= box[1].start:
            continue
        part = height[box].astype(np.float64)
        gx, gy = np.meshgrid(grid.x()[box[1]] - fall["x"], grid.y()[box[0]] - fall["y"])
        away = np.hypot(gx, gy) / fall["radius"]
        weight = 1 - np.clip((away - 0.55) / 0.45, 0, 1) ** 2 * (3 - 2 * np.clip((away - 0.55) / 0.45, 0, 1))
        drop = fall["top"] - fall["foot"]
        if fall.get("exact"):
            ahead, half = fall["ahead"], fall["width"] / 2
            forward, beside = gx * ahead[0] + gy * ahead[1], np.abs(gy * ahead[0] - gx * ahead[1])
            soft = lambda v: np.clip(v, 0, 1) ** 2 * (3 - 2 * np.clip(v, 0, 1))
            near = soft((half + 11 - beside) / 8) * soft((forward + 20) / 8) * soft((1.5 * drop + 16 - forward) / 8)
            target = np.where(forward < 0, np.maximum(part, fall["top"]), np.minimum(part, fall["foot"] + 0.3))
            height[box] = (part + (target - part) * near).astype(height.dtype)
            continue
        share = (ndimage.gaussian_filter(part, 1.5) - fall["foot"]) / drop
        inside = (share > 0) & (share < 1)
        target = fall["foot"] + _bent(share) * drop + (part - ndimage.gaussian_filter(part, 1.5)) * 0.5
        height[box] = np.where(inside, part + (target - part) * weight, part).astype(height.dtype)
    return height


def split(course_number: int, falls: list[dict]) -> list[dict]:
    return sorted((f for f in falls if f["course"] == course_number), key=lambda f: f["run"])


def levels(ground: np.ndarray, breaks: list[dict], falling) -> np.ndarray:
    """Water level along a course that is cut into pieces by its falls."""
    level, start = np.empty(len(ground)), 0
    ends = [int(np.floor(f["run"])) + 1 for f in breaks] + [len(ground)]
    for end in ends:
        if end > start:
            level[start:end] = falling(ndimage.gaussian_filter1d(ground[start:end], 1.0, mode="nearest")) - 0.4
            start = end
    for fall in breaks:
        k = int(np.floor(fall["run"]))
        lip = fall["top"] - 0.05 * (fall["top"] - fall["foot"]) - 0.4
        level[:k + 1] = np.maximum(level[:k + 1], lip)
        if fall.get("exact"):  # the survey may have the ground behind the ledge too high
            level[:k + 1] = np.minimum(level[:k + 1], lip + 0.4 * np.arange(k, -1, -1.0) ** 2)
        if k + 1 < len(level):
            level[k + 1:] = np.minimum(level[k + 1:], fall["foot"] + 0.3)
    return level


def between(course: dict, run: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Water level at places along a course, counted in its points, and where the water falls freely."""
    top = np.interp(run, np.arange(len(course["level"])), course["level"])
    loose = np.zeros(len(run), bool)
    for fall in course.get("falls", ()):
        k = int(np.floor(fall["run"]))
        if k + 1 >= len(course["level"]):
            continue
        upper = (run >= k) & (run <= fall["run"])
        lower = (run > fall["run"]) & (run <= k + 1)
        top[upper], top[lower] = course["level"][k], course["level"][k + 1]
        loose |= (run > fall["run"]) & (run < fall["run"] + 0.35)
    return top, loose


def _ledge(fall: dict, wide=None) -> tuple[np.ndarray, np.ndarray, np.ndarray, float]:
    """Direction of the water, direction along the ledge, its middle and half its width."""
    import shapely
    from shapely.geometry import LineString

    ahead = np.array(fall["ahead"])
    side = np.array([-ahead[1], ahead[0]])
    lip = np.array([fall["x"], fall["y"]])
    half = fall["width"] / 2
    if wide is not None:
        cuts = []
        for back in GATHER:  # the ledge itself may lie just outside of the mapped water, and where the map joins river and pool it is too wide
            middle = lip - ahead * back
            cut = shapely.intersection(LineString([middle - side * 45, middle + side * 45]), wide)
            parts = [p for p in getattr(cut, "geoms", [cut]) if p.geom_type == "LineString" and p.length > 1 and p.distance(shapely.Point(middle)) < 6]
            if parts:
                cuts.append(sorted(np.dot(np.asarray(q) - middle, side) for q in np.asarray(max(parts, key=lambda p: p.length).coords)[[0, -1]]))
        if cuts:
            a, b = min(cuts, key=lambda c: c[1] - c[0])
            lip, half = lip + side * (a + b) / 2, (b - a) / 2
    return ahead, side, lip, float(np.clip(half, 1.2, 40))


def beside(fall: dict, wide):
    """The rock at both sides of a ledge, where the map draws the river as wide as the pool below."""
    from shapely import union_all
    from shapely.geometry import Polygon

    ahead, side, lip, half = _ledge(fall, wide)
    place = lambda across, forward: lip + side * across + ahead * forward
    return union_all([Polygon([place(s * (half + 1), 2), place(s * (half + 30), 2), place(s * (half + 30), -GATHER[-1]), place(s * (half + 1), -GATHER[-1])]) for s in (-1, 1)])


def _brink(fall: dict, height, side, ahead, lip, half) -> tuple[float, float] | None:
    """The ledge as a straight line: how far it lies ahead of the middle, and its slant along the width."""
    drop = fall["top"] - fall["foot"]
    across, reach = np.linspace(-half, half, 13), np.arange(-14.0, 0.5 * drop + 12, 0.5)
    spots = lip[None, None] + side * across[:, None, None] + ahead * reach[None, :, None]
    stands = height(spots[..., 0].ravel(), spots[..., 1].ravel()).reshape(len(across), -1) > fall["foot"] + 0.6 * drop
    known = stands.any(1)
    if known.sum() < 3:
        return None
    x, y = across[known], reach[stands.shape[1] - 1 - stands[known][:, ::-1].argmax(1)]
    i, j = np.triu_indices(len(x), 1)
    slant = float(np.clip(np.median((y[j] - y[i]) / (x[j] - x[i])), -0.8, 0.8))
    return float(np.median(y - slant * x)), slant


def clear(height: np.ndarray, grid: Grid, falls: list[dict], wide=None) -> np.ndarray:
    """Take away the rock that would stand in the falling water, so that it leaves the ledge in one line. Notes the line in every fall."""
    for fall in falls:
        ahead, side, lip, half = _ledge(fall, wide)
        drop, level = fall["top"] - fall["foot"], fall["top"] - 0.05 * (fall["top"] - fall["foot"]) - 0.4
        line = _brink(fall, lambda x, y: sample(height, grid, x, y), side, ahead, lip, half)
        fall["line"], fall["lip"] = line or (0.0, 0.0), lip.tolist()
        if line is None:
            continue
        gx, gy = np.meshgrid(grid.x() - lip[0], grid.y() - lip[1])
        along = gx * side[0] + gy * side[1]
        forward, beside = gx * ahead[0] + gy * ahead[1] - line[0] - line[1] * along, np.abs(along) - half - 1.0
        most = level - 0.5 - 0.86 * drop * np.clip(forward / max(0.10 * drop, 2.5), 0, 1) + 2.5 * np.maximum(beside, 0)
        near = (forward > -18) & (forward < 0.5 * drop + 14) & (beside < 0.4 * drop)
        height = np.where(near, np.minimum(height, np.maximum(most, fall["foot"])), height).astype(height.dtype)
    return height


def blunt(height: np.ndarray, grid: Grid, falls: list[dict]) -> np.ndarray:
    """Where a wall has been cut, a single cell may be left standing at its corner like a needle. The ledge under the water stays as it is."""
    if not falls:
        return height
    gx, gy = np.meshgrid(grid.x(), grid.y())
    near = np.zeros(height.shape, bool)
    for fall in falls:
        lip = fall.get("lip", (fall["x"], fall["y"]))
        near |= np.hypot(gx - fall["x"], gy - fall["y"]) < fall["radius"]
        near &= np.hypot(gx - lip[0], gy - lip[1]) > fall["width"] / 2 + 6
    if not near.any():
        return height
    rows, cols = (slice(max(int(v.min()) - 1, 0), int(v.max()) + 2) for v in np.nonzero(near))
    part = height[rows, cols]
    lone = part - ndimage.median_filter(part, 3)
    height = height.copy()
    height[rows, cols] = part - np.where(near[rows, cols], np.maximum(lone - 1.5, 0), 0).astype(height.dtype)
    return height


def bare(share: np.ndarray, height: np.ndarray, grid: Grid, falls: list[dict]) -> None:
    """Falling water and its spray leave no soil on the walls beside it. Changes the shares of the materials in place."""
    for fall in falls:
        rows, cols = grid.index(np.array([fall["x"]]), np.array([fall["y"]]))
        r, c, n = int(round(float(rows[0]))), int(round(float(cols[0]))), int(np.ceil(fall["radius"] / grid.spacing)) + 2
        box = slice(max(r - n, 0), min(r + n + 1, grid.size)), slice(max(c - n, 0), min(c + n + 1, grid.size))
        if box[0].stop - box[0].start < 3 or box[1].stop - box[1].start < 3:
            continue
        away = np.hypot(*np.meshgrid(grid.x()[box[1]] - fall["x"], grid.y()[box[0]] - fall["y"])) / fall["radius"]
        steep = np.degrees(np.arctan(np.hypot(*np.gradient(ndimage.gaussian_filter(height[box].astype(float), 0.6), grid.spacing))))
        amount = (np.clip((steep - 38) / 12, 0, 1) * np.clip((1 - away) / 0.3, 0, 1)).astype(share.dtype)
        share[(slice(None), *box)] *= 1 - amount
        share[(INDEX["rock"], *box)] += amount


def beyond(fall: dict, x: np.ndarray, y: np.ndarray) -> np.ndarray:
    """How far places lie in front of the ledge, in metres; behind it below zero."""
    if "lip" not in fall:
        return np.full(np.shape(x), -np.inf)
    ahead, dx, dy = fall["ahead"], x - fall["lip"][0], y - fall["lip"][1]
    return dx * ahead[0] + dy * ahead[1] - fall["line"][0] - fall["line"][1] * (dy * ahead[0] - dx * ahead[1])


def sheets(falls: list[dict], height, wide=None) -> tuple[dict[str, np.ndarray], list[dict]] | None:
    """Curtains of falling water as triangles in game axes. place: metres across (a thousand is added for every layer), seconds since the ledge. look: metres to the side, share of the way down."""
    vertices, place, look, faces, notes, count = [], [], [], [], [], 0
    for fall in falls:
        ahead, side, lip, half = _ledge(fall, wide)
        drop = fall["top"] - fall["foot"]
        level = fall["top"] - 0.05 * drop - 0.35
        end = fall["foot"] - 0.2
        n = max(4, int(2 * half / 1.2))
        across = np.linspace(-half, half, n + 1)
        rows = np.concatenate([[0, 0.02], np.linspace(0.06, 1, max(10, int(drop / 1.6))) ** 1.15])
        # Where the wall stands at each height, so that the water always falls in front of it.
        reach = np.arange(-14.0, 0.9 * drop + 12, 0.5)
        spots = lip[None, None] + side[None, None] * across[:, None, None] + ahead[None, None] * reach[None, :, None]
        wall = height(spots[..., 0].ravel(), spots[..., 1].ravel()).reshape(len(across), len(reach))
        dice = np.random.default_rng(int(abs(fall["x"] * 7 + fall["y"] * 13)))
        line = fall.get("line", (0.0, 0.0))
        edge = line[0] + line[1] * across + 0.35 * ndimage.gaussian_filter1d(dice.normal(0, 1, n + 1), 1.5, mode="nearest")
        z = level - (level - end) * rows
        front = np.stack([np.where((wall > level_here).any(1), reach[wall.shape[1] - 1 - (wall > level_here)[:, ::-1].argmax(1)], edge) for level_here in z], 1)
        front = np.maximum.accumulate(np.minimum(front, edge[:, None] + 0.32 * (level - z)[None] + 1.5), 1)
        front = ndimage.gaussian_filter(front, (0.8, 1.2), mode="nearest")
        for layer, (speed, gap) in enumerate(((1.6, 0.45), (2.3, 0.9), (3.0, 1.5))):
            time = FASTEST / 9.81 * np.arccosh(np.exp(9.81 * (level - z) / FASTEST**2))
            throw = speed * (1 + 0.25 * ndimage.gaussian_filter1d(dice.normal(0, 1, n + 1), 1.2))
            out = np.maximum(edge[:, None] + throw[:, None] * time[None], front + gap * np.minimum(1, rows * 9)[None])
            grow = 1 + 0.10 * rows * np.sign(1.0)  # the curtain widens a little on its way
            p = lip + side * (across[:, None, None] * grow[None, :, None]) + ahead * out[..., None]
            v = np.dstack([p, np.broadcast_to(z, out.shape)])
            before = np.dstack([lip + side * across[:, None, None] + ahead * (edge[:, None, None] - 5.0), np.full((n + 1, 1), level + 0.03)])
            v = np.concatenate([before, v], 1)
            m = v.shape[1]
            t = np.concatenate([[-0.8], time])
            vertices.append(v.reshape(-1, 3))
            place.append(np.column_stack([np.repeat(across + layer * 1000.0, m), np.tile(t, n + 1)]))
            look.append(np.column_stack([np.repeat(half - np.abs(across), m), np.tile(np.concatenate([[0], rows]), n + 1)]))
            i = (np.arange(n)[:, None] * m + np.arange(m - 1)[None]).ravel() + count
            faces.append(np.concatenate([np.column_stack([i, i + 1, i + m + 1]), np.column_stack([i, i + m + 1, i + m])]))
            count += v.shape[0] * m
        landing = lip + ahead * float(np.median(front[:, -1]) + 2.5)
        notes.append({"name": fall["name"], "x": round(float(landing[0]), 1), "y": round(float(landing[1]), 1), "foot": round(float(end), 1), "drop": round(float(level - end), 1), "width": round(2 * half, 1), "ahead": [round(float(a), 3) for a in ahead]})
    if not vertices:
        return None
    v, f = np.concatenate(vertices), np.concatenate(faces)
    a = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])
    normal = np.zeros_like(v)
    for k in range(3):
        np.add.at(normal, f[:, k], a)
    normal /= np.maximum(np.linalg.norm(normal, axis=1), 1e-9)[:, None]
    return {"vertex": np.column_stack([v[:, 0], v[:, 2], -v[:, 1]]).astype("<f4"), "place": np.concatenate(place).astype("<f4"), "look": np.concatenate(look).astype("<f4"), "normal": np.column_stack([normal[:, 0], normal[:, 2], -normal[:, 1]]).astype("<f4"), "index": f.reshape(-1).astype("<i4")}, notes
