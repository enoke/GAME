"""tiers.py: reads the steps of the campus houses, their wings and towers, from the national 3D map into worldgen/landmarks/nthu/tiers.json.

The map of the streets knows only one outline and one number of storeys for a house. Here every storey gets an
outline of its own, so that low wings stay low. Heights of storeys follow from the survey as well. What stands
above the "storeys" of the main part are towers on its roof: stairs, lifts and tanks.
"""

import json
import sys
from pathlib import Path

import numpy as np
import shapely
from shapely.geometry import Polygon

sys.path.insert(0, ".")
sys.stdout.reconfigure(encoding="utf-8")
from worldgen.geo import LocalFrame
from worldgen.landmarks import nthu, nycu
from worldgen.landmarks.nthu import buildings
from worldgen.landmarks.nthu import kit as K
from worldgen.landmarks.nycu import blocks
from worldgen.sources import houses_taiwan

EDGE, SCREEN = 1.0, 2.6  # metres of parapet above the last floor, and of the screens around the machines on the roof of a laboratory
FLAT = {"固態電子系統大樓"}  # have a builder of their own
LOW = {"人社三館"}  # with small low parts and gaps that the aerial photograph confirms; at others these come from the shift between map and survey
square = dict(join_style="mitre")


def clean(shape, least: float = 45.0):
    """Without slivers, small holes and scraps."""
    shape = shape.buffer(1.2, **square).buffer(-3.2, **square).buffer(2.0, **square).simplify(0.9)
    parts = [Polygon(p.exterior, [h for h in p.interiors if Polygon(h).area > 25]) for p in getattr(shape, "geoms", [shape]) if p.geom_type == "Polygon" and p.area > least]
    return shapely.union_all(parts)


def tiers(shape: Polygon, parts: list[tuple], storeys: int, sh: float, dorm: bool, low: bool = False) -> dict | None:
    inside = [(p.intersection(shape), h) for p, h in parts if p.intersects(shape)]
    inside = [(p, h) for p, h in inside if p.area > 4]
    known = sum(p.area for p, _ in inside)
    if known < 0.3 * shape.area:
        return None
    # Parts of nearly the same height are one part: the survey measures to half a metre.
    inside.sort(key=lambda part: part[1])
    heights = np.array([h for _, h in inside])
    group = np.r_[0, np.cumsum(np.diff(heights) > 1.0)]
    weight = np.array([p.area for p, _ in inside])
    heights = np.array([np.average(heights[group == g], weights=weight[group == g]) for g in group])
    inside = [(p, h) for (p, _), h in zip(inside, heights)]
    share = np.array([sum(p.area for p, q in inside if abs(q - h) < 1.2) for h in heights]) / known
    top = heights[share >= min(0.3, share.max())].max()  # of the main part; stairs, lifts and stages stand higher
    asked, most = storeys, 3.75 if dorm else 4.7
    if (top - EDGE) / storeys < 2.9 or (top - SCREEN) / storeys > most:
        storeys = max(1, round((top - EDGE) / (3.3 if dorm else max(sh, 3.6))))
    sh = float(np.clip((top - EDGE) / storeys, 2.9, most if storeys > 1 else 6.0))
    edge = float(np.clip(top - storeys * sh, 0.6, SCREEN))
    count = lambda h: int(np.clip(round((h - edge) / sh), 1, storeys + 3))
    if known < 0.55 * shape.area and abs(count(heights.max()) - asked) > 1:
        return None  # another house stood there then
    # What nobody surveyed is a low part if it is large, else a gap between two maps that belongs to its neighbours.
    gap = shape.difference(shapely.union_all([p for p, _ in inside]).buffer(0.4, **square))
    gap = gap.difference(clean(gap, 120.0 if low else max(400.0, 0.2 * shape.area)))
    for reach in (0.8, 2.0, 4.0, 7.0, 12.0):
        for i, (p, h) in enumerate(inside):
            mine = gap.intersection(p.buffer(reach, **square))
            gap = gap.difference(mine)
            inside[i] = p.union(mine), h
    result, below = [], shape
    for k in range(2, storeys + 4):
        level = clean(below.intersection(shapely.union_all([p for p, h in inside if count(h) >= k]).buffer(0.45, **square)))
        level = level.intersection(below)
        if level.is_empty or level.area < 0.05 * shape.area:
            break
        if level.area > 0.93 * below.area and not (low and clean(below.difference(level), 80.0).area):
            level = below
        result.append(level)
        below = level
    runs = [[0, 1, shape]]
    for k, level in enumerate(result, 1):
        if level is runs[-1][2]:
            runs[-1][1] += 1
        else:
            runs.append([k, 1, level])
    rings = lambda s: [[np.round(r.coords, 2)[:-1].tolist() for r in (p.exterior, *p.interiors)] for p in getattr(s, "geoms", [s])]
    return {"spot": np.round(shape.centroid.coords[0], 1).tolist(), "storeys": min(storeys, len(result) + 1), "sh": round(sh, 2), "edge": round(edge, 2), "first": runs[0][1], "steps": [[first, n, rings(s)] for first, n, s in runs[1:]]}


def main() -> None:
    scene = Path("data/scenes/清華大學與交通大學")
    about = json.loads((scene / "scene.json").read_text("utf-8"))
    m = K.Campus(LocalFrame(about["lat"], about["lon"]), lambda x, y: 0 * np.asarray(x, float))
    parts = [(Polygon(np.array(q["points"])[:, :2]).buffer(0), q["tags"]["height"]) for q in houses_taiwan.features(LocalFrame(*K.ORIGIN), 1500.0)]
    tree, found = shapely.STRtree([p for p, _ in parts]), {}
    for module, table in ((nthu, buildings.TABLE | {name: dict(storeys=count, sh=sh) for name, (count, sh) in buildings.STEPPED.items()}), (nycu, blocks.TABLE)):
        features = json.loads((scene / "features.json").read_text("utf-8"))
        module.amend(features)
        for f in features:
            name = f["tags"].get("name", "")
            if f["kind"] != "building" or f["shape"] != "area" or not module.replaces(f) or name not in table or name in FLAT or "worldgen:plain" in f["tags"]:
                continue
            shape, spec = m.shape(f), table[name]
            shape = max(getattr(shape, "geoms", [shape]), key=lambda s: s.area)
            entry = tiers(shape, [parts[i] for i in tree.query(shape)], spec["storeys"], spec.get("sh", blocks.STOREY), "舍" in name or "齋" in name or "軒" in name, name in LOW)
            if entry:
                found.setdefault(name, []).append(entry)
                print(f"{name:14} {spec['storeys']}x{spec.get('sh', 3.6)} -> {entry['storeys']}x{entry['sh']}  whole for {entry['first']}, then", [(a, n, round(sum(Polygon(p[0]).area for p in s) / shape.area, 2)) for a, n, s in entry["steps"]])
            else:
                print(name, "not surveyed")
    Path("worldgen/landmarks/nthu/tiers.json").write_text(json.dumps(found, ensure_ascii=False, separators=(",", ":")), "utf-8", newline="\n")


if __name__ == "__main__":
    main()
