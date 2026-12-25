"""sunk.py SCENE: houses whose floor lies below the ground of the scene."""
import json, sys
from pathlib import Path
import numpy as np
from shapely import contains_xy
from shapely.geometry import Polygon
S = Path("C:/Users/enoke/Desktop/Program/GAME/data/scenes") / sys.argv[1]
scene = json.loads((S / "scene.json").read_text("utf-8")); n, step = scene["near"]["size"], scene["near"]["spacing"]
near = np.fromfile(S / "near.r32", "<f4").reshape(n, n)
print([ (m.get("name"), m.get("at") or m.get("position")) for m in scene.get("landmarks", scene.get("models", []))][:4], step, n)
for which in ("nthu", "nycu"):
    f = S / f"indoors/{which}/index.json"
    if not f.exists(): continue
    bad = 0
    for e in json.loads(f.read_text("utf-8")):
        c, s = np.cos(e["turn"]), np.sin(e["turn"])
        ring = np.array(e["outline"]) @ np.array([[c, s], [-s, c]]) + e["at"]
        x0, y0, x1, y1 = *ring.min(0), *ring.max(0)
        i, j = np.meshgrid(np.arange(int((x0) / step + n / 2), int(x1 / step + n / 2) + 1), np.arange(int(-y1 / step + n / 2), int(-y0 / step + n / 2) + 1))
        x, y = (i - (n - 1) / 2) * step, -(j - (n - 1) / 2) * step
        m = contains_xy(Polygon(ring).buffer(-0.8), x, y)
        if not m.any(): continue
        d = near[j[m], i[m]] - e["z"]
        if d.max() > 0.02: bad += 1; print(which, e["name"], e["key"], "ground over the floor", round(float(d.max()), 2), "m, share", round(float((d > 0.02).mean()), 2))
    print(which, bad)
