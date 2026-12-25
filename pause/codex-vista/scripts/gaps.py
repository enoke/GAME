"""Pairs of faces of one piece that lie less than 1.6 mm apart, look the same way and overlap."""
import sys, collections
import numpy as np
sys.path.insert(0, "C:/Users/enoke/Desktop/Program/GAME")
import worldgen.indoors.furnish
from worldgen.indoors.pieces import PIECES
from shapely.geometry import Polygon
from shapely import STRtree
LIMIT = float(sys.argv[1]) if len(sys.argv) > 1 else 0.0016
total = collections.Counter(); where = {}
for name, p in PIECES.items():
    a = p.arrays(); v = np.asarray(a["vertex"], float).reshape(-1, 3); t = v[np.asarray(a["index"]).reshape(-1, 3)]
    n = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]); area = np.linalg.norm(n, axis=1) / 2
    ok = area > 2e-5; t, n, area = t[ok], n[ok], area[ok]; n /= np.linalg.norm(n, axis=1)[:, None]
    key = np.round(n, 2); d = (t.mean(1) * n).sum(1)
    groups = collections.defaultdict(list)
    for i, k in enumerate(map(tuple, key + 0.0)): groups[k].append(i)
    for k, ids in groups.items():
        ids = sorted(ids, key=lambda i: d[i])
        u = np.cross(k, (0, 0, 1) if abs(k[2]) < 0.9 else (1, 0, 0)); u /= np.linalg.norm(u); w = np.cross(k, u)
        flat = {i: Polygon(np.c_[t[i] @ u, t[i] @ w]) for i in ids}
        for x, i in enumerate(ids):
            for j in ids[x + 1:]:
                if d[j] - d[i] > LIMIT: break
                common = flat[i].intersection(flat[j]).area
                if common > 4e-5:
                    total[name] += 1; g = where.setdefault(name, collections.defaultdict(float)); g[(round((d[j] - d[i]) * 1000, 2), tuple(np.round(k, 1)))] += common
for name, c in total.most_common():
    print(name, c, " ".join(f"{gap}mm{k}:{area * 1e4:.0f}cm2" for (gap, k), area in sorted(where[name].items(), key=lambda e: -e[1])[:5]))
print(len(total), "pieces")
