"""holes.py: roads and paths of the region that run through a brook because the map draws no bridge there."""
import json, pickle, sys
sys.path.insert(0, "C:/Users/enoke/Desktop/Program/GAME/tools"); sys.path.insert(0, sys.argv[1] if len(sys.argv) > 1 else "C:/Users/enoke/Desktop/Program/GAME")
from collections import Counter
import numpy as np, shapely
from shapely.geometry import LineString
from worldgen.compose import roads  # before roadnet, which puts the project first
import roadnet
from worldgen.compose.bridges import is_bridge
from worldgen.region import Region, SIDE
ROOT = sys.argv[1] if len(sys.argv) > 1 else ""
region = Region.load("新竹"); plan = pickle.load(open(region.work / "plan.pkl", "rb")); built = {s for a in region.areas for s in region.squares(a)}
lines, about = [], []
for n, c in enumerate(plan["water"]["courses"]):
    dry = c["lost"] | c["covered"]
    for part in np.split(np.arange(len(dry)), np.flatnonzero(np.diff(dry.astype(int))) + 1):
        if not dry[part[0]] and len(part) > 1: lines.append(LineString(c["path"][part])); about.append((c["kind"], c["width"], n, part[0]))
wide = plan["water"]["wide"]; still = [s["shape"] for s in plan["water"]["still"]]
tree, big = shapely.STRtree(lines), shapely.STRtree(wide + still); count, spots, long = Counter(), [], Counter()
for w in roadnet.ways(region):
    if is_bridge(w) or w["tags"].get("tunnel", "no") != "no": continue
    line = LineString(np.asarray(w["points"], float)[:, :2]); kind = "road" if roads.is_road(w) else "path"
    for k in tree.query(line, predicate="intersects"):
        for p in shapely.get_parts(shapely.get_point(shapely.intersection(line, lines[k]), 0) if shapely.get_type_id(shapely.intersection(line, lines[k])) == 1 else shapely.intersection(line, lines[k])):
            if p.geom_type != "Point" or (int(np.floor(p.x / SIDE)), int(np.floor(-p.y / SIDE))) not in built: continue
            c = plan["water"]["courses"][about[k][2]]; steps = np.hypot(*np.diff(c["path"][about[k][3]:], axis=0).T); run = about[k][3] + np.interp(lines[k].project(p), np.concatenate([[0], np.cumsum(steps)]), np.arange(len(steps) + 1))
            if any(s <= run <= e for s, e in c.get("pipes", ())): count[kind, "piped"] += 1; continue
            count[kind, about[k][0]] += 1; spots.append((kind, about[k][0], w["type"], w["tags"].get("name", ""), round(p.x, 1), round(p.y, 1)))
    for k in big.query(line, predicate="intersects"):
        cut = line.intersection((wide + still)[k]).length
        if cut > 3: long[kind, "wide" if k < len(wide) else "pond"] += 1; spots.append((kind, "wide" if k < len(wide) else "pond", w["type"], w["tags"].get("name", ""), *np.round(line.intersection((wide + still)[k]).centroid.coords[0], 1).tolist(), round(cut)))
print("through a brook without a bridge", dict(count)); print("through wide or still water", dict(long)); print(Counter((s[0], s[1], s[2]) for s in spots).most_common(25)); json.dump(spots, open("C:/Users/enoke/AppData/Local/Temp/claude/s/579422097956/scratchpad/onemap/holes.json", "w", encoding="utf-8"), ensure_ascii=False)
near = [s for s in spots if s[0] == "road" and np.hypot(s[4] + 15170, s[5] - 11500) < 3500]; print(len(near), "on roads within 3.5 km of the campuses", near[:30])
