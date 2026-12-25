"""borders.py REGION: do the squares of a region fit together? Reads the finished files, builds nothing.

Every pair of neighbours is compared along its common border: height of the ground, look of the ground, roads and tracks,
paths, running and still water, bridges, houses. What cannot be judged by itself, such as a step in rough ground, is
compared with the same measure a little further inside. Prints numbers and writes every fault with its place to
data/regions/REGION/borders.json. x is east and y north, in metres of the region.
"""
import json
import pickle
import struct
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np
from scipy.spatial import cKDTree
from shapely import STRtree, points, polygons
from shapely.geometry import Polygon

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
from worldgen.region import CELLS, SIDE, SPACING, Region, files

HALF = SIDE / 2
STEP = 0.05  # metres, what is felt as a step on a road or path
INSIDE = 256.0  # metres from the border to the line inside a square that shows what is usual
NEAR = 4.5  # pieces of a strip are up to 4 m long and belong to the square of their middle
SIDES = {"east": (0, 1), "west": (0, -1), "south": (2, 1), "north": (2, -1)}  # axis of the game and direction


def numbers(raw: bytes, columns: int = 1, kind: str = "<f4") -> np.ndarray:
    found = np.frombuffer(raw, kind)
    return found.reshape(-1, columns) if columns > 1 else found


def rim(field: np.ndarray, side: str, deep: int) -> np.ndarray:
    """The outermost lines of a field, the border first. Runs from west to east or from north to south."""
    return {"west": field[:, :deep].T, "east": field[:, ::-1][:, :deep].T, "north": field[:deep], "south": field[::-1][:deep]}[side]


def loose(index: np.ndarray) -> np.ndarray:
    """Edges that belong to one triangle only."""
    pairs = np.sort(np.concatenate([index[:, [0, 1]], index[:, [1, 2]], index[:, [2, 0]]]), axis=1)
    found, count = np.unique(pairs, axis=0, return_counts=True)
    return found[count == 1]


def models(path: Path, surfaces: tuple) -> np.ndarray:
    """Corners of the surfaces of a model that are asked for."""
    data = path.read_bytes()
    size = struct.unpack_from("<I", data, 12)[0]
    head = json.loads(data[20:20 + size])
    start, found = 28 + size, [np.zeros((0, 3), np.float32)]
    for mesh in head["meshes"]:
        if mesh["name"].split("@")[0].split("-")[0] in surfaces:
            entry = head["accessors"][mesh["primitives"][0]["attributes"]["POSITION"]]
            found.append(np.frombuffer(data, "<f4", entry["count"] * 3, start + head["bufferViews"][entry["bufferView"]]["byteOffset"]).reshape(-1, 3))
    return np.concatenate(found)


def boxes(rows: np.ndarray) -> list[Polygon]:
    middle, a, b = rows[:, [3, 11]], rows[:, [0, 8]] / 2, rows[:, [2, 10]] / 2
    return [Polygon([m - p - q, m + p - q, m + p + q, m - p + q]) for m, p, q in zip(middle.astype(float), a, b)]


def doubled(one: np.ndarray, two: np.ndarray) -> list[tuple]:
    """Houses of one list that stand in a house of the other: whether it is the same one again, size and place. The survey draws structures on a roof as houses of their own, so some always do."""
    shapes, found = [boxes(one), boxes(two)], []
    if all(shapes):
        tree = STRtree(shapes[1])
        for shape in shapes[0]:
            for k in tree.query(shape):
                shared = shape.intersection(shapes[1][k]).area / max(min(shape.area, shapes[1][k].area), 1.0)
                if shared > 0.3:
                    again = shape.centroid.distance(shapes[1][k].centroid) < 0.5 and shared > 0.95 and 0.95 < shape.area / shapes[1][k].area < 1.05
                    found.append((again, min(shape.area, shapes[1][k].area), shape.centroid.coords[0]))
    return found


def carried(ends: np.ndarray, sheet: np.ndarray, ahead: float = 0.10) -> np.ndarray:
    """Step in height from the end of a strip to the road that goes on 10 cm behind it, NaN where none does. sheet: triangles of both squares."""
    result = np.full(len(ends), np.nan)
    if not len(ends) or not len(sheet):
        return result
    middle, along = (ends[:, :3] + ends[:, 3:6]) / 2, ends[:, 3:6] - ends[:, :3]
    out = np.column_stack([-along[:, 2], along[:, 0]]) / np.maximum(np.hypot(along[:, 0], along[:, 2]), 1e-6)[:, None] * ahead
    tree = STRtree(polygons(sheet[:, :, [0, 2]]))
    steps = []
    for way in (1, -1):
        spot = middle[:, [0, 2]] + way * out
        which, on = tree.query(points(spot), predicate="intersects")
        a, u, v = sheet[on, 0], sheet[on, 1] - sheet[on, 0], sheet[on, 2] - sheet[on, 0]
        n = np.cross(u, v)
        z = a[:, 1] - ((spot[which] - a[:, [0, 2]]) * n[:, [0, 2]]).sum(1) / np.where(np.abs(n[:, 1]) < 1e-9, 1e-9, n[:, 1])
        step = np.full(len(ends), np.nan)
        for k, off in zip(which, np.abs(z - middle[which, 1])):  # the layer that lies closest is the one that goes on
            step[k] = np.fmin(step[k], off)
        steps.append(step)
    return np.maximum(*steps)  # NaN if there is road on one side only


def gather(folder: Path, key: tuple[int, int], decks: bool) -> dict:
    """What lies at the four sides of a square, places in metres of the region in the axes of the game."""
    wanted = ("height", "rim", "control", "level", "far", *(f"water.{k}" for k in ("vertex", "flow", "index")))
    about, parts = files.read(folder / f"{key[0]}_{key[1]}.land", lambda n: n in wanted or n.startswith(("walk.", "road.")))
    middle = np.array([(key[0] + 0.5) * SIDE, 0, (key[1] + 0.5) * SIDE])
    height = numbers(parts["height"]).reshape(CELLS, CELLS)
    control = numbers(parts["control"], kind="<u4").reshape(CELLS, CELLS) >> 27
    level = numbers(parts["level"]).reshape(CELLS // 4, -1) if "level" in parts else np.full((CELLS // 4, CELLS // 4), -1e5, np.float32)
    result = {"about": about, "sides": {}, "paths": 0}
    beyond = dict(zip(("west", "east", "north", "south"), numbers(parts["rim"]).reshape(4, -1))) if "rim" in parts else {}
    ends, flows, walks, natural = {s: [] for s in SIDES}, {s: [] for s in SIDES}, {s: [] for s in SIDES}, {s: 0 for s in SIDES}
    lanes = {s: [np.zeros((0, 3, 3))] for s in SIDES}
    for head in ["road"] if "road.vertex" in parts else [f"road.{tile}" for tile in about.get("roads", ())]:
        vertex, place, look = (numbers(parts[f"{head}.{k}"], n) for k, n in (("vertex", 3), ("place", 2), ("look", 4)))
        index = numbers(parts[f"{head}.index"], 3, "<i4")
        edge = loose(index)
        across = np.abs(place[edge[:, 0], 1] - place[edge[:, 1], 1]) < 1e-3
        edge = edge[across]
        for side, (axis, way) in SIDES.items():
            mine = edge[(np.abs(vertex[edge][:, :, axis] * way - HALF) < NEAR).any(1)]
            from_border = np.abs(vertex[index][:, :, axis] * way - HALF)
            lanes[side].append(vertex[index[(from_border < 8).any(1)]].astype(float) + middle)
            usual = edge[np.abs(vertex[edge][:, :, axis].mean(1) * way - HALF + INSIDE) < 2.6]
            natural[side] += int(np.isnan(carried(vertex[usual].reshape(-1, 6).astype(float), vertex[index[(np.abs(from_border - INSIDE) < 8).any(1)]].astype(float))).sum())
            ends[side].append(np.column_stack([vertex[mine].reshape(-1, 6) + np.tile(middle, 2), look[mine[:, 0], 2], look[mine[:, 0], 0]]))
    if "water.vertex" in parts:
        vertex, flow = numbers(parts["water.vertex"], 3), numbers(parts["water.flow"], 2)
        edge = loose(numbers(parts["water.index"], 3, "<i4"))
        along, stream = vertex[edge[:, 1]] - vertex[edge[:, 0]], flow[edge[:, 0]]
        long, fast = np.hypot(along[:, 0], along[:, 2]), np.hypot(*stream.T)
        square = np.abs(along[:, 0] * stream[:, 0] + along[:, 2] * stream[:, 1]) < 0.3 * long * np.maximum(fast, 1e-6)
        for side, (axis, way) in SIDES.items():
            there = vertex[edge][:, :, axis] * way - HALF
            flat = (np.abs(there) < 0.02).all(1)  # a sheet that is cut along the border
            walks[side].append(("water", vertex[edge[flat]].astype(float) + middle))
            mine = edge[(np.abs(there) < 5.5).any(1) & ~flat & square & (fast > 0.05)]
            flows[side] = vertex[mine].reshape(-1, 6) + np.tile(middle, 2)
    for tile in about.get("walks", ()):
        vertex, index = numbers(parts[f"walk.{tile}.vertex"], 3), numbers(parts[f"walk.{tile}.index"], 3, "<i4")
        result["paths"] += len(index)
        for side, (axis, way) in SIDES.items():
            if (vertex[:, axis] * way > HALF - 0.05).any():
                edge = loose(index)
                flat = (np.abs(vertex[edge][:, :, axis] * way - HALF) < 0.02).all(1)
                walks[side].append(("path", vertex[edge[flat]].astype(float) + middle))
    far = numbers(parts["far"], 16) if "far" in parts else np.zeros((0, 16), np.float32)
    deck = models(folder / about["bridges"], ("asphalt", "cobble")) + middle if decks and "bridges" in about else np.zeros((0, 3))
    for side, (axis, way) in SIDES.items():
        across = (far[:, 3 if axis == 0 else 11] - middle[axis]) * way - HALF
        close, inner = np.abs(across) < 40, np.abs(across + INSIDE) < 40
        result["sides"][side] = {
            "height": rim(height, side, 12).copy(), "control": rim(control, side, 12).copy(), "level": rim(level, side, 2).copy(), "ends": np.concatenate([np.zeros((0, 8)), *ends[side]]), "flows": np.reshape(flows[side], (-1, 6)),
            "sheets": walks[side], "houses": far[close].copy(), "beyond": beyond.get(side), "natural": natural[side], "lanes": np.concatenate(lanes[side]),
            "usual": len(doubled(far[inner & (across < -INSIDE)], far[inner & (across >= -INSIDE)])), "deck": deck[np.abs(deck[:, axis] - middle[axis] - way * HALF) < 6]}
    result["houses"] = np.column_stack([far[:, 3], far[:, 11]]) if len(far) else np.zeros((0, 2))
    return result


def cover(sheets: list, kind: str, axis: int, start: float) -> np.ndarray:
    """Height of what is cut at the border, every 0.25 m along it, NaN where there is nothing."""
    line = np.full(int(SIDE / 0.25), np.nan)
    spots = start + (np.arange(len(line)) + 0.5) * 0.25
    for name, edges in sheets:
        if name == kind:
            for a, b in edges:
                a, b = (a, b) if a[2 - axis] < b[2 - axis] else (b, a)
                i, j = np.searchsorted(spots, (a[2 - axis], b[2 - axis]))
                if j > i:
                    line[i:j] = np.fmax(line[i:j], np.interp(spots[i:j], (a[2 - axis], b[2 - axis]), (a[1], b[1])))
    return line


def pieces(flags: np.ndarray, least: int) -> list[tuple[int, int]]:
    change = np.flatnonzero(np.diff(np.concatenate([[0], flags.astype(int), [0]])))
    return [(int(a), int(b)) for a, b in zip(change[::2], change[1::2]) if b - a >= least]


def match(a: np.ndarray, b: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """Ends of strips at both sides of a border: step in height and gap on the map of those that meet, and those that nothing meets."""
    middles = [(e[:, :3] + e[:, 3:6]) / 2 for e in (a, b)]
    if not len(a) or not len(b):
        return np.zeros((0, 3)), np.zeros((0, 2)), a, b
    away, which = cKDTree(middles[1][:, [0, 2]]).query(middles[0][:, [0, 2]])
    fits = away < 1.0
    first, second = a[fits], b[which[fits]]
    turned = np.hypot(*(first[:, [0, 2]] - second[:, [0, 2]]).T) > np.hypot(*(first[:, [0, 2]] - second[:, [3, 5]]).T)
    second = np.where(turned[:, None], second[:, [3, 4, 5, 0, 1, 2]], second)
    step = np.abs(first[:, [1, 4]] - second[:, [1, 4]]).max(1)
    free = np.ones(len(b), bool)
    free[which[fits]] = False
    return middles[0][fits], np.column_stack([step, away[fits]]), a[~fits], b[free]


def compare(one: dict, two: dict, names: tuple[str, str], axis: int, border: float, start: float, faults: list, sums: dict) -> None:
    """one lies to the west or north of two."""
    a, b = one["sides"][names[0]], two["sides"][names[1]]
    spot = lambda along, across=border: [round(float(v), 1) for v in ((across, -along) if axis == 0 else (along, -across))]
    pair = f"{one['about']['column']},{one['about']['row']} | {two['about']['column']},{two['about']['row']}"
    fault = lambda kind, size, where, **more: faults.append({"kind": kind, "size": round(float(size), 3), "at": where, "squares": pair, **more})

    # The ground: how far the border lies off the line that its neighbours make, against the same further inside.
    line = np.concatenate([a["height"][::-1], b["height"]])
    bend = np.abs(line[1:-2] - line[2:-1] - 0.5 * (line[:-3] - line[1:-2]) - 0.5 * (line[2:-1] - line[3:]))
    here, usual = bend[len(bend) // 2], np.concatenate([bend[1:7], bend[-7:-1]])
    excess = here - usual.max(0)
    sums["ground"].append(np.column_stack([here, np.median(usual, 0), excess]))
    if a["beyond"] is not None and b["beyond"] is not None:  # the squares say themselves what they expect beyond their border
        apart = np.maximum(np.abs(a["beyond"] - b["height"][0]), np.abs(b["beyond"] - a["height"][0]))
        sums["agree"].append(apart)
        excess = apart
    for i, j in pieces(excess > STEP, 1 if a["beyond"] is not None else 2):
        k = i + int(excess[i:j].argmax())
        fault("ground", excess[k], spot(start + k * SPACING), long=(j - i) * SPACING)
    same = [np.mean(x != y) for x, y in ((a["control"][0], b["control"][0]), (a["control"][5], a["control"][6]), (b["control"][5], b["control"][6]))]
    sums["look"].append(same)

    sums["natural ends"].append((a["natural"] + b["natural"]) / 2)
    ends = np.concatenate([a["ends"], b["ends"]])
    ends = ends[np.abs((ends[:, axis] + ends[:, 3 + axis]) / 2 - border) < 2.6]
    steps = carried(ends, np.concatenate([a["lanes"], b["lanes"]]))
    sums["road"].append(steps[np.isfinite(steps)])
    for end, step in zip(ends, steps):
        middle, about = (end[:3] + end[3:6]) / 2, {"style": int(end[6]), "wide": round(float(end[7]), 1)}
        if not np.isfinite(step):
            fault("road ends", middle[axis] - border, spot(middle[2 - axis], middle[axis]), **about)
        elif step > STEP:
            fault("road", step, spot(middle[2 - axis], middle[axis]), **about)

    meet, size, only_a, only_b = match(a["flows"], b["flows"])
    sums["river"].append(size)
    for where, (step, gap) in zip(meet, size):
        if step > STEP or gap > 0.25:
            fault("river", max(step, gap), spot(where[2 - axis], where[axis]))
    for ends in (only_a, only_b):
        for end in ends:
            middle = (end[:3] + end[3:6]) / 2
            if abs(middle[axis] - border) < 2.6:
                fault("river ends", np.hypot(end[0] - end[3], end[2] - end[5]), spot(middle[2 - axis], middle[axis]))

    for kind, least in (("path", 0.5), ("water", 1.0)):
        x, y = (cover(s["sheets"], kind, axis, start) for s in (a, b))
        both, alone = np.isfinite(x) & np.isfinite(y), np.isfinite(x) != np.isfinite(y)
        sums[kind].append([both.sum() * 0.25, alone.sum() * 0.25])
        if both.any():
            step = np.where(both, np.abs(x - y), 0)
            sums[kind + " step"].append(step[both])
            for i, j in pieces(step > STEP, 2):
                fault(kind, step[i:j].max(), spot(start + (i + j) / 8), long=(j - i) / 4)
        if kind == "water" or one["paths"] and two["paths"]:
            for i, j in pieces(alone, int(least / 0.25)):
                fault(kind + " ends", (j - i) / 4, spot(start + (i + j) / 8))

    wet = [s["level"][0] > -9e4 for s in (a, b)]
    sums["wet"].append([(wet[0] & wet[1]).sum(), (wet[0] != wet[1]).sum(), ((a["level"][0] > -9e4) != (a["level"][1] > -9e4)).sum()])

    twice = doubled(a["houses"], b["houses"])
    for again, area, at in twice:
        if again:
            fault("house twice", area, spot(at[1 if axis == 0 else 0], at[0 if axis == 0 else 1]))
    sums["houses in houses"].append(len(twice))
    sums["usual houses"].append((a["usual"] + b["usual"]) / 2)
    for offset, name in ((0.0, "houses at border"), (INSIDE, "houses inside")):
        across = np.concatenate([s["houses"][:, 0 if axis == 0 else 1] - border for s in (one, two)])
        sums[name].append(sum(int((np.abs(across - o) < 10).sum()) for o in {offset, -offset}) / (2 if offset else 1))


def crossings(region: Region) -> dict:
    """Where planned bridges cross a border: (column, row, axis) of the square to the west or north -> bridges."""
    with open(region.work / "plan.pkl", "rb") as handle:  # written by worldgen/region/plan.py
        planned = pickle.load(handle)["bridges"]
    found = defaultdict(list)
    for way, z in planned:
        middle = (way.line[1:] + way.line[:-1]) / 2
        square = np.floor(np.column_stack([middle[:, 0], -middle[:, 1]]) / SIDE).astype(int)
        for i in np.flatnonzero((np.diff(square, axis=0) != 0).sum(1) == 1):
            axis = int(square[i, 0] == square[i + 1, 0])
            found[(*np.minimum(square[i], square[i + 1]).tolist(), axis)].append((way.line[i + 1], float(z[i + 1]), way.width, way.type, way.item["tags"].get("name", "")))
    return found


def main(name: str) -> None:
    region = Region.load(name)
    folder = region.folder / "squares"
    built = sorted({tuple(int(v) for v in p.stem.split("_")) for p in folder.glob("*.land")}, key=lambda k: (k[1], k[0]))
    bridges = crossings(region)
    faults, sums, open_rows, pairs = [], defaultdict(list), {}, 0
    for key in built:
        needed = any((c, r, axis) in bridges for c, r, axis in ((*key, 0), (*key, 1), (key[0] - 1, key[1], 0), (key[0], key[1] - 1, 1)))
        open_rows[key] = gather(folder, key, needed)
        for other, axis, names in (((key[0] - 1, key[1]), 0, ("east", "west")), ((key[0], key[1] - 1), 1, ("south", "north"))):
            if other not in open_rows:
                continue
            pairs += 1
            border, start = (key[0] * SIDE, key[1] * SIDE) if axis == 0 else (key[1] * SIDE, key[0] * SIDE)
            compare(open_rows[other], open_rows[key], names, 2 * axis, border, start, faults, sums)
            for at, z, width, kind, title in bridges.get((*other, axis), ()):
                sums["bridges"].append(1)
                there = [d["deck"][(np.hypot(d["deck"][:, 0] - at[0], d["deck"][:, 2] + at[1]) < width / 2 + 0.5) & (np.abs(d["deck"][:, 1] - z - 0.06) < 0.3)] for d in (open_rows[other]["sides"][names[0]], open_rows[key]["sides"][names[1]])]
                about = {"at": np.round(at, 1).tolist(), "squares": f"{other} | {key}", "type": kind, "name": title}
                if not all(len(t) for t in there):
                    faults.append({"kind": "bridge ends", "size": round(width, 1), **about, "sides": [len(t) for t in there]})
                    continue
                away = max(float(cKDTree(there[1]).query(there[0])[0].min()), 0.0)  # both pieces have the corners of their common end
                if away > STEP:
                    faults.append({"kind": "bridge", "size": round(away, 3), **about})
        for old in [k for k in open_rows if k[1] < key[1] - 1 or k[1] == key[1] - 1 and k[0] < key[0]]:
            del open_rows[old]
    report(region, len(built), pairs, faults, sums)


def report(region: Region, count: int, pairs: int, faults: list, sums: dict) -> None:
    many, of = defaultdict(int), lambda kind: [f for f in faults if f["kind"] == kind]
    for fault in faults:
        many[fault["kind"]] += 1
    say = lambda v: "/".join(f"{x:.3f}" for x in np.percentile(v, [50, 95, 99, 100])) if len(v) else "none"
    ground = np.concatenate(sums["ground"])
    print(f"{count} squares, {pairs} borders of {SIDE / 1000:.3f} km. Median, 95, 99 and 100 %:")
    print(f"ground   bend at the border {say(ground[:, 0])} m, inside {say(ground[:, 1])} m; steps above {STEP} m that are not usual there: {many['ground']} places, {sum(f['long'] for f in of('ground')):.0f} m, largest {max((f['size'] for f in of('ground')), default=0)} m")
    if sums["agree"]:
        print(f"         ground that two squares give for the same place differs by {say(np.concatenate(sums['agree']))} m, asked at {len(sums['agree'])} borders")
    look = np.array(sums["look"]).mean(0)
    print(f"look     another material across the border {look[0]:.1%}, inside {look[1:].mean():.1%}")
    road = np.concatenate(sums["road"])
    print(f"roads    {len(road)} ends of strips with road before them, step {say(road)} m; {many['road']} above the limit, {many['road ends']} ends without, {sum(sums['natural ends']):.0f} at lines {INSIDE:.0f} m inside")
    river = np.concatenate(sums["river"])
    print(f"rivers   {len(river)} meet, step {say(river[:, 0])} m; {many['river']} above the limit, {many['river ends']} end without another")
    for kind in ("path", "water"):
        both, alone = np.sum(sums[kind], 0)
        step = np.concatenate(sums[kind + " step"]) if sums[kind + " step"] else []
        print(f"{kind:8s} {both:.0f} m meet, step {say(step)} m; {alone:.0f} m at one side only, {many[kind]} steps, {many[kind + ' ends']} ends")
    wet = np.sum(sums["wet"], 0)
    print(f"wet      {wet[0]} cells of 8 m wet at both sides, {wet[1]} at one side only, inside {wet[2]}")
    print(f"bridges  {len(sums['bridges'])} cross a border, {many['bridge']} with a step, {many['bridge ends']} end there")
    print(f"houses   {sum(sums['houses at border'])} within 10 m of a border, {sum(sums['houses inside']):.0f} at lines inside; {many['house twice']} drawn twice; {sum(sums['houses in houses'])} stand in one of the next square, {sum(sums['usual houses']):.0f} across the lines inside")
    out = region.work / "borders.json"
    out.write_text(json.dumps(sorted(faults, key=lambda f: (f["kind"], -abs(f["size"]))), ensure_ascii=False, indent=0), "utf-8")
    print(f"{len(faults)} places in {out}")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main(sys.argv[1])
