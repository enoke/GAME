"""moved.py: does a landmark do the same when the frame lies elsewhere? amend(), trees() in the frame of the scene and in one moved by whole metres."""
import json, sys, copy
from pathlib import Path
import numpy as np
G = "C:/Users/enoke/Desktop/Program/GAME"; R = sys.argv[1] if len(sys.argv) > 1 else G; sys.path.insert(0, R)
from worldgen.geo import LocalFrame
from worldgen.sources import osm
from worldgen import landmarks
from worldgen.compose import package
about = json.loads(Path(G, "data/scenes/清華大學與交通大學/scene.json").read_text("utf-8")); one = LocalFrame(about["lat"], about["lon"]); move = np.array([400.0, -300.0]); two = one.moved(*move)
famous = landmarks.inside(one, 2048); print([m.__name__.rsplit(".", 1)[-1] for m in famous])
A = osm.fetch(one, 2048.0)
B = [copy.deepcopy(f) | {"points": np.round(np.asarray(f["points"], float)[:, :2] - move, 2).tolist()} | ({"holes": [np.round(np.asarray(h, float)[:, :2] - move, 2).tolist() for h in f["holes"]]} if f.get("holes") else {}) for f in A]
n = len(A); print(n, "features")
for m in famous:
    if hasattr(m, "amend"):
        a, b = len(A), len(B); m.amend(A); m.amend(B); name = m.__name__.rsplit(".", 1)[-1]; print(name, "features", a, "->", len(A), len(B))
off = lambda f, g: np.inf if len(f["points"]) != len(g["points"]) else np.abs(np.asarray(f["points"], float)[:, :2] - np.asarray(g["points"], float)[:, :2] - move).max(initial=0)
bad = 0
for f, g in zip(A, B):
    d = off(f, g) if len(A) == len(B) else 0; same = f["tags"] == g["tags"] and f["type"] == g["type"]
    if d > 0.05 or not same:
        bad += 1
        if bad < 40: print("  differs", f["kind"], f["type"], f["tags"].get("name"), {k: v for k, v in f["tags"].items() if k.startswith("worldgen")}, "by", d, "tags" if not same else "", np.round(f["points"][0], 1), np.round(g["points"][0], 1))
print("features that differ", bad)
for m in famous:
    if hasattr(m, "trees"):
        t, u = package.chosen_trees([m], one, A, print), package.chosen_trees([m], two, B, print); name = m.__name__.rsplit(".", 1)[-1]
        if len(t) != len(u): print(name, "trees", len(t), len(u)); 
        k = min(len(t), len(u)); d = np.array([[p["x"] - q["x"] - move[0], p["y"] - q["y"] - move[1], p["height"] - q["height"]] for p, q in zip(t[:k], u[:k])]).reshape(-1, 3); far = np.abs(d).max(1) > 0.05
        print(name, "trees", len(t), "that differ", far.sum(), [(t[i]["species"], round(t[i]["x"]), round(t[i]["y"]), d[i].round(2).tolist()) for i in np.nonzero(far)[0][:5]])
from collections import Counter
from scipy.spatial import cKDTree
import worldgen.landmarks.nycu as N
t, u = N.trees(one, A), N.trees(two, B); print(Counter(p["species"] for p in t), Counter(p["species"] for p in u))
a, b = np.array([[p["x"], p["y"]] for p in t]), np.array([[p["x"], p["y"]] for p in u]) + move
for name, x, y, w in (("only in the scene", a, b, t), ("only in the moved one", b, a, u)):
    i = np.nonzero(cKDTree(y).query(x)[0] > 0.3)[0]; print(name, len(i), [(w[k]["species"], x[k].round(1).tolist()) for k in i[:12]])
