"""near.py X Y R …: trees of the campus scene around a spot (x east, y north): kind, place, height, crown"""
import sys, json, numpy as np
sys.path.insert(0, "C:/Users/enoke/Desktop/Program/GAME")
from pathlib import Path
from worldgen.compose.planting import RECORD, TALLEST, NAMES, KINDS
S = Path("C:/Users/enoke/Desktop/Program/GAME/data/scenes/清華大學與交通大學"); s = json.loads((S / "scene.json").read_text("utf8")); raw = (S / "trees.bin").read_bytes(); X = []
for t in s["woods"]["tiles"]:
    d = np.frombuffer(raw, RECORD, t["count"], t["at"] + 257 * 4); X.append(np.column_stack([t["x"] + d["x"] / 64, -(t["z"] + d["z"] / 64), t["low"] + d["y"] / 16, d["look"] // 2, (d["size"] / 255) ** 2 * TALLEST]))
X = np.concatenate(X); a = list(map(float, sys.argv[1:]))
for x, y, r in zip(a[::3], a[1::3], a[2::3]):
    k = np.hypot(X[:, 0] - x, X[:, 1] - y) < r; print("==", x, y, r, k.sum())
    for t in sorted(X[k].tolist(), key=lambda t: -t[4]): print("  ", NAMES[int(t[3])], round(t[0], 1), round(t[1], 1), "h", round(t[4], 1), "w", round(KINDS[NAMES[int(t[3])]].width * t[4], 1))
