import json, sys; sys.path.insert(0, "C:/Users/enoke/Desktop/Program/GAME")
import numpy as np
from pathlib import Path
from worldgen.compose.planting import NAMES, RECORD, TALLEST
base = Path("C:/Users/enoke/Desktop/Program/GAME/data/scenes")
def trees(f, listing, mid=(0, 0)):
    out = []; raw = open(f, "rb")
    for t in listing:
        raw.seek(t["at"] + 257 * 4); d = np.frombuffer(raw.read(t["count"] * RECORD.itemsize), RECORD)
        out.append(np.column_stack([t["x"] + d["x"] / 64 + mid[0], t["z"] + d["z"] / 64 + mid[1], d["look"] // 2, (d["size"] / 255.0) ** 2 * TALLEST, t["low"] + d["y"] / 16]))
    return np.concatenate(out)
s = json.loads((base / "清華大學與交通大學/scene.json").read_text("utf-8")); t = trees(base / "清華大學與交通大學/trees.bin", s["woods"]["tiles"])
for n in ("bald_cypress", "araucaria"):
    k = NAMES.index(n); m = t[(t[:, 2] == k) & (np.hypot(t[:, 0], t[:, 1]) < 900)]; m = m[np.argsort(-m[:, 3])]
    near = [(np.hypot(*(m[:, :2] - p[:2]).T) < 25).sum() for p in m[:60]]; print(n, len(m)); [print("   ", m[i].round(1).tolist(), near[i]) for i in np.argsort(near)[::-1][:5]]
r = json.loads((base / "新竹/scene.json").read_text("utf-8")); k = NAMES.index("cedar")
best = []
for q in r["squares"]:
    c, w = q["column"], q["row"]
    if w < 4: continue
    m = trees(base / f"新竹/squares/{c}_{w}.wood", q["woods"], ((c + .5) * 2048, (w + .5) * 2048)); best.append(((m[:, 2] == k).mean(), (m[:, 2] == k).sum(), c, w, np.ptp(m[:, 4])))
for b in sorted(best)[::-1][:6]: print(b)
