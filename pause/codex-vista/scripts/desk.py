"""desk.py: where chairs and screens stand in the measure of their loft bed, by the side of the room."""
import sys, numpy as np
sys.path[:0] = ["C:/Users/enoke/Desktop/Program/GAME", "C:/Users/enoke/Desktop/Program/GAME/tests"]
from collections import Counter
import test_indoors as T
from worldgen.indoors import furnish as F
found = []
old = F.fit
F.fit = lambda p, kind: (found.append((p, kind)), old(p, kind))[1]
from worldgen.indoors import store
from pathlib import Path
style = {"beds": "loft", "each": int(sys.argv[1]), **eval(sys.argv[2])}
h = T.house(T.BLOCK, 3, "dormitory", ordered=True, shared=True, lift=False, sizes={"dorm": (2.9, 3.35, 4.0, 3.4)}, style=style, floors={k: [("dorm", 60)] for k in (1, 2, 3)})
print("lost", store.build(h, Path(__file__).parent / "t.land")["lost"])
beds, rooms, seats, steps = Counter(), Counter(), [], 0
for p, kind in found:
    if kind != "dorm": continue
    lofts = [i for i, *_ in p.items if i[0].startswith("loft")]
    rooms[len(lofts)] += 1
    for k, x, y, z, turn, *_ in lofts:
        c, s = np.cos(turn), np.sin(turn)
        rel = lambda q: (round(float((q[1] - x) * c + (q[2] - y) * s), 2), round(float(-(q[1] - x) * s + (q[2] - y) * c), 2))
        side = "left" if (np.cos(turn + np.pi / 2) * p.u[0] + np.sin(turn + np.pi / 2) * p.u[1]) > 0 else "right"
        for i, *_ in p.items:
            a, b = rel(i)
            if i[0].split("_")[0] in ("chair", "office", "computer", "laptop", "stair") and abs(a) < 1.4 and abs(b) < 1.3: seats.append((side, i[0].split("_")[0], a, b))
print("beds in a room", rooms)
for k, n in sorted(Counter(seats).items()): print(k, n) if n > 1 else None
