"""doors.py INDOORS_DIR SEED NAME:WORD[,WORD...]...: standpoints just inside the doors of rooms with these words on their sign ("hall": along the corridor), from the finished files."""
import json, struct, sys, zlib
from pathlib import Path
import numpy as np
root, seed, *wishes = sys.argv[1:]
index = json.loads((Path(root) / "index.json").read_text("utf8")); turn = np.random.default_rng(int(seed)); out = []
for wish in wishes:
    name, _, words = wish.partition(":")
    entry = next(e for e in index if name in (e["name"], e["key"])); raw = (Path(root) / f"{entry['key']}.land").read_bytes()
    n = struct.unpack("<I", raw[:4])[0]; about = json.loads(raw[4:4 + n])
    doors = []
    for level in about["levels"]:
        k = level["plan"]; a, size, _, *rest = about["sections"][f"p{k}.leaves"]
        packed = raw[4 + n + a:4 + n + a + size]
        for how in (-15, 15):
            try: leaves = np.frombuffer(zlib.decompress(packed, how), "<f4").reshape(-1, 6); break
            except Exception: leaves = np.zeros((0, 6))
        for (x, y, _, face), (number, word) in zip(about["plans"][k]["signs"], level["signs"]):
            f = np.array([np.cos(face), np.sin(face)]); s = np.array([x, y]) - f * 0.09
            for u in (np.array([-f[1], f[0]]), np.array([f[1], -f[0]])):
                for l in leaves:
                    c = s - u * (l[3] / 2 + 0.32)
                    if np.hypot(*(c - u * l[3] / 2 - l[:2])) < 0.14: doors.append((level["floor"], c, -f, u, word, number)); break
                else: continue
                break
    for word in words.split(","):
        some = [d for d in doors if word in ("hall", "") and "寢室" in d[4] or word == d[4]]
        if not some: print("none", name, word, sorted({d[4] for d in doors}), file=sys.stderr); continue
        level, c, n2, u, label, number = some[int(turn.integers(len(some)))]
        if word == "hall":
            same = np.array([d[1] for d in doors if d[0] == level]); way = np.sign(((same - c) @ u).mean()) or 1
            eye, look = c - n2 * 0.95, u * way
        else:
            eye, look = c + n2 * 1.2, n2
        out.append(f"{name}_{level}{word},{entry['key']},{level},{eye[0]:.2f},{eye[1]:.2f},1.6,{np.degrees(np.arctan2(look[1], look[0])):.0f},-7")
print(";".join(out))
