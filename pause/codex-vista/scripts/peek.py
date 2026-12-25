"""peek.py COUNT SEED [LABEL...]: random rooms of the built campuses, seen from their doors, for the task inside."""
import json, sys
from pathlib import Path
import numpy as np
sys.path.insert(0, "C:/Users/enoke/Desktop/Program/GAME")
from worldgen.region import files
count, turn, wanted = int(sys.argv[1]), np.random.default_rng(int(sys.argv[2])), sys.argv[3:]
root = Path("data/scenes/清華大學與交通大學")
found = []
for index in root.rglob("index.json"):
    for e in json.loads(index.read_text("utf-8")):
        path = index.parent / f"{e['key']}.land"
        if path.exists():
            found.append((e, path))
result, seen = [], {}
for i in turn.permutation(len(found) * 40):
    if len(result) >= count: break
    e, path = found[i % len(found)]
    if seen.get(e["key"], 0) >= 2: continue
    about, data = files.read(path)
    lv = about["levels"][int(turn.integers(len(about["levels"])))]
    plan, k = about["plans"][lv["plan"]], lv["plan"]
    if not lv["signs"]: continue
    j = int(turn.integers(len(lv["signs"])))
    number, label = lv["signs"][j]
    if wanted and label not in wanted or sum(r[1] == label for r in result) >= 2: continue
    x, y, z, a = plan["signs"][j]
    leaves = np.frombuffer(data[f"p{k}.leaves"], "<f4").reshape(-1, 6)
    face = np.array([np.cos(a), np.sin(a)])
    d = leaves[:, :2] + np.c_[np.cos(leaves[:, 2]), np.sin(leaves[:, 2])] * leaves[:, 3:4] / 2
    q = d[np.argmin(np.hypot(*(d - (x, y)).T))]
    if np.hypot(*(q - (x, y))) > 2: continue
    p = q - face * 0.75
    seen[e["key"]] = seen.get(e["key"], 0) + 1
    result.append((f"{e['key'][:4]}_{number}", label, f"{e['key']},{lv['floor']},{p[0]:.2f},{p[1]:.2f},1.6,{np.degrees(np.arctan2(-face[1], -face[0])):.0f},-7", e["name"]))
print(";".join(f"{n},{s}" for n, _, s, _ in result))
print("\n".join(f"{n} {name} {label}" for n, label, _, name in result), file=sys.stderr)
