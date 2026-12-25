"""shore.py : standpoints at the edge of the campus ponds, where no tree hides the water."""
import json, sys
import numpy as np
from shapely import contains_xy
from shapely.geometry import LineString, Polygon
sys.path.insert(0, "C:/Users/enoke/Desktop/Program/GAME")
from worldgen.compose.planting import RECORD
D = "C:/Users/enoke/Desktop/Program/GAME/data/scenes/清華大學與交通大學/"
s = json.load(open(D + "scene.json", encoding="utf-8"))["woods"]
raw = open(D + "trees.bin", "rb").read()
spots = []
for t in s["tiles"]:
    r = np.frombuffer(raw, RECORD, t["count"], t["at"] + 257 * 4)
    spots.append(np.c_[t["x"] + r["x"] / 64, -(t["z"] + r["z"] / 64), (r["size"] / 255.0) ** 2 * 40])
trees = np.concatenate(spots)
f = json.load(open(D + "features.json", encoding="utf-8"))
out = []
for x in f:
    n = x.get("tags", {}).get("name", "")
    if x["kind"] == "natural" and n in ("成功湖", "昆明湖", "相思湖", "竹湖", "荷塘"):
        p = Polygon(x["points"]).buffer(0)
        near = trees[contains_xy(p.buffer(40), trees[:, 0], trees[:, 1])]
        ring = p.buffer(1.6).exterior
        best = []
        for d in np.arange(0, ring.length, 3):
            e = np.array(ring.interpolate(d).coords[0])
            c = np.array(p.representative_point().coords[0])
            for a in np.arange(0, 360, 12):
                u = np.array([np.cos(np.radians(a)), np.sin(np.radians(a))])
                line = LineString([e, e + u * 160]).intersection(p)
                g = line.length
                q = near[:, :2] - e
                along, off = q @ u, np.abs(q @ np.array([-u[1], u[0]]))
                bad = ((along > -1) & (along < min(g, 60)) & (off < 1.5 + along * 0.35)).sum()
                best.append((g - 25 * bad, g, bad, *e, a))
        best.sort(reverse=True)
        first = best[0]
        second = next((b for b in best if np.hypot(b[3] - first[3], b[4] - first[4]) > 0.35 * p.length / 3.14), best[1])
        for k, b in enumerate((first, second)):
            u = np.array([np.cos(np.radians(b[5])), np.sin(np.radians(b[5]))])
            t = np.array(b[3:5]) + u * 60
            name = {"成功湖": "cheng", "昆明湖": "kun", "相思湖": "sia", "竹湖": "zhu", "荷塘": "he"}[n] + str(k + 1)
            out.append(f"{name},{b[3]:.0f},1.7,{-b[4]:.0f},{t[0]:.0f},-3,{-t[1]:.0f},{(10, 15.5)[k]}")
            print(n, round(p.area), out[-1], [round(float(v)) for v in b], file=sys.stderr)
print(";".join(out))
