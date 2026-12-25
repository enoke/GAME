"""moved_build.py ROOT NAME: site() and build() of a landmark in the frame of the scene and in one moved by whole metres, compared part by part."""
import json, sys, copy, time
from pathlib import Path
import numpy as np
G = "C:/Users/enoke/Desktop/Program/GAME"; sys.path.insert(0, sys.argv[1])
from worldgen.geo import LocalFrame
from worldgen.sources import osm
from worldgen import landmarks
t0 = time.time(); say = lambda *a: print(round(time.time() - t0), "s", *a, flush=True)
about = json.loads(Path(G, "data/scenes/清華大學與交通大學/scene.json").read_text("utf-8")); one = LocalFrame(about["lat"], about["lon"]); move = np.array([400.0, -300.0]); two = one.moved(*move)
famous = landmarks.inside(one, 2048); A = osm.fetch(one, 2048.0)
B = [copy.deepcopy(f) | {"points": np.round(np.asarray(f["points"], float)[:, :2] - move, 2).tolist()} | ({"holes": [np.round(np.asarray(h, float)[:, :2] - move, 2).tolist() for h in f["holes"]]} if f.get("holes") else {}) for f in A]
for m in famous:
    if hasattr(m, "amend"): m.amend(A); m.amend(B)
hill = lambda x, y: 70 + 9 * np.sin(np.asarray(x, float) / 170 + 1) * np.cos(np.asarray(y, float) / 210) + 2 * np.sin(np.asarray(x, float) / 41) * np.sin(np.asarray(y, float) / 37)
moved = lambda x, y: hill(np.asarray(x, float) + move[0], np.asarray(y, float) + move[1])
m = next(q for q in famous if q.__name__.rsplit(".", 1)[-1] == sys.argv[2])
if hasattr(m, "site"):
    s, t = m.site(one, hill, A), m.site(two, moved, B); say("sites", len(s), len(t)); n = 0
    for p, q in zip(s, t):
        a, b = np.asarray(p["ring"], float)[:, :2], np.asarray(q["ring"], float)[:, :2] + move
        d = np.abs(a - b).max() if a.shape == b.shape else np.inf; h = np.abs(np.asarray(p["height"], float).ravel() - np.asarray(q["height"], float).ravel()).max() if np.size(p.get("height", 0)) == np.size(q.get("height", 0)) and "height" in p and np.size(p["height"]) < 4 else 0
        if d > .1 or h > .05:
            n += 1
            if n < 15: print("   site differs", np.round(a.mean(0), 1), "by", round(float(d), 2), "height", round(float(h), 2), {k: v for k, v in p.items() if k not in ("ring", "keep")})
    print("   sites that differ", n)
a = m.build(one, hill, A); say("built in the scene", a.triangles); b = m.build(two, moved, B); say("built moved", b.triangles)
print("groups", len(a.groups), len(b.groups), [k for k in set(a.groups) ^ set(b.groups)][:10]); bad = 0
for key in a.groups:
    p, q = a.groups[key], b.groups.get(key, [])
    if len(p) != len(q): print("   parts", key, len(p), len(q)); bad += 1; continue
    for u, v in zip(p, q):
        d = np.abs(u[0].mean(0) - v[0].mean(0) - (*move, 0)).max() if len(u[0]) == len(v[0]) else np.inf
        if d > .15:
            bad += 1
            if bad < 60: print("   part", key[0], key[1], "triangles", len(u[0]) // 3, len(v[0]) // 3, "at", u[0].mean(0).round(1), "moved", (v[0].mean(0) + (*move, 0)).round(1))
say("parts that differ", bad)
