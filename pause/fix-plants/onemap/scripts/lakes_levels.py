"""Levels and outlines of the lakes of the campus scene beside those of the region. usage: ROOT REGION"""
import json, sys
import numpy as np
root, name = sys.argv[1], sys.argv[2]
sys.path.insert(0, "C:/Users/enoke/Desktop/Program/GAME")
from worldgen.geo import LocalFrame
from worldgen.region import files
from pathlib import Path
scene = json.load(open("C:/Users/enoke/Desktop/Program/GAME/data/scenes/清華大學與交通大學/scene.json", encoding="utf-8"))
region = json.load(open(Path(root) / name / "scene.json", encoding="utf-8")) if (Path(root) / name / "scene.json").exists() else json.load(open(f"C:/Users/enoke/Desktop/Program/GAME/data/scenes/{name}/scene.json", encoding="utf-8"))
home, land = LocalFrame(scene["lat"], scene["lon"]), LocalFrame(region["lat"], region["lon"])
for lake in scene["lakes"][:5]:
    ring = np.array(lake["outline"], float)
    x, y = land.to_local(*home.to_latlon(ring[:, 0], ring[:, 1]))
    mid = np.array([x.mean(), y.mean()])
    c, r = int(np.floor(mid[0] / 2048)), int(np.floor(-mid[1] / 2048))
    path = Path(root) / name / "squares" / f"{c}_{r}.land"
    if not path.exists():
        print(lake["name"], c, r, "no square"); continue
    about, s = files.read(path)
    v = np.frombuffer(s["water.vertex"], "<f4").reshape(-1, 3) + [(c + .5) * 2048, 0, (r + .5) * 2048]
    from shapely import Polygon, contains_xy
    inside = contains_xy(Polygon(np.column_stack([x, y])).buffer(15), v[:, 0], -v[:, 2])
    lev = v[inside, 1]
    print(lake["name"] or "?", (c, r), "scene", lake["level"], "region", np.unique(np.round(lev, 2), return_counts=True) if inside.any() else "none", "points", inside.sum(), "scene box", np.ptp(ring, 0), "region box", (np.ptp(v[inside][:, 0]), np.ptp(v[inside][:, 2])) if inside.any() else None)
