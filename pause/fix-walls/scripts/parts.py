"""parts.py: what amend() of the copy leaves unmodelled on or beside the houses of both campuses."""
import sys, json; sys.path.insert(0, "C:/Users/enoke/AppData/Local/Temp/claude/s/579422097956/scratchpad/walls/r3"); sys.stdout.reconfigure(encoding="utf-8")
import numpy as np
from shapely import STRtree
from shapely.geometry import Polygon
from worldgen.landmarks import nthu, nycu
f = json.load(open("data/scenes/清華大學與交通大學/features.json", encoding="utf-8"))
for q in f:
    if q["kind"] in ("building", "building:part") and q["shape"] == "area": q["tags"].pop("worldgen:model", None); q["tags"].pop("worldgen:plain", None)
nthu.amend(f); nycu.amend(f)
own = [(q, Polygon(np.asarray(q["points"], float)[:, :2], [np.asarray(x)[:, :2] for x in q.get("holes") or []]).buffer(0)) for q in f if q["shape"] == "area" and len(q["points"]) > 3 and q["kind"] in ("building", "building:part")]
mine = [(q, s) for q, s in own if q["tags"].get("worldgen:model") in ("nthu", "nycu") and q["kind"] == "building"]
t = STRtree([s for _, s in mine]); parts = [q for q, _ in own if q["kind"] == "building:part"]
print(len(mine), "houses,", len(parts), "parts on the map of the scene,", sum(q["tags"].get("worldgen:model") in ("nthu", "nycu") for q in parts), "belong to them")
for q, s in own:
    if q["tags"].get("worldgen:model"): continue
    near = [mine[i] for i in t.query(s.buffer(20)) if mine[i][1].distance(s) < 20]
    if near and (q["kind"] == "building:part" or min(p.distance(s) for _, p in near) < 1): print(q["kind"], q["type"], round(s.area), np.round(s.centroid.coords[0]).tolist(), "by", [(n["tags"].get("name"), round(p.distance(s), 1), round(p.intersection(s).area)) for n, p in near][:3], q["tags"])
