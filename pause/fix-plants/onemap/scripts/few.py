import sys, json, pickle
sys.path.insert(0, "C:/Users/enoke/AppData/Local/Temp/claude/s/579422097956/scratchpad/onemap/root")
import numpy as np
from worldgen.geo import LocalFrame
from worldgen.region import Region, SIDE
r = Region.load("新竹"); plan = pickle.load(open(r.work / "plan.pkl", "rb"))
s = json.load(open("C:/Users/enoke/Desktop/Program/GAME/data/scenes/清華大學與交通大學/scene.json", encoding="utf-8")); h = LocalFrame(s["lat"], s["lon"])
found = []
for c in plan["water"]["courses"]:
    for a, b in c.get("pipes", ()):
        m = np.clip((a + b) / 2, 0, len(c["path"]) - 1); i = np.arange(len(c["path"]))
        hidden = np.interp(m, i, (c["lost"] | c["covered"]).astype(float)) > .5
        x, y = h.to_local(*r.frame.to_latlon(*[np.interp(m, i, c["path"][:, k]) for k in (0, 1)]))
        if max(abs(x), abs(y)) < 2048: found.append((round(float(x)), round(float(y)), round((b - a) * 10), c["kind"], bool(hidden)))
found.sort(key=lambda f: f[0] ** 2 + f[1] ** 2)
print(len(found), "in the scene,", sum(np.hypot(f[0], f[1]) < 1200 for f in found), "within 1200 m of its middle; already under ground", sum(f[4] for f in found))
for f in found: print(f)
