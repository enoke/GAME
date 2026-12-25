import json, sys; sys.path.insert(0, ".")
import shapely, numpy as np
from shapely.geometry import Polygon, Point
from worldgen.landmarks.nycu import blocks as B, parts as P
f = json.load(open("C:/Users/enoke/Desktop/Program/GAME/data/scenes/清華大學與交通大學/features.json", encoding="utf-8"))
for b in f:
    if b["kind"] == "building" and "固態" in str(b["tags"].get("name", "")):
        s = Polygon([p[:2] for p in b["points"]]); print(b["tags"].get("name"), s.centroid, s.area)
        try: step, walk = B.forecourt(s)
        except Exception as e: print(e); continue
        print("steps", np.round(np.array(step.exterior.coords), 1).tolist()); print("pavement", np.round(np.array(walk.exterior.coords), 1).tolist())
        for t in [(601.5, -475.6), (596.0, -478.5), (607.5, -479.4), (599.5, -451.8), (605.0, -453.4), (605.5, -445.3), (609.5, -447.0), (602.2, -470.1), (598, -468.8)]:
            p = Point(t); print(t, "house", round(s.distance(p), 1), "steps", round(step.distance(p), 1), "pavement", round(walk.distance(p), 1))
