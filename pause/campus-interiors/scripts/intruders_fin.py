"""intruders.py campus: outer faces that stand in the rooms of a house (outlines and storeys from the pickle)."""
import sys, pickle, json, collections; sys.path.insert(0, 'dev10')
import numpy as np, shapely
from outer import triangles, S
from worldgen.indoors.plan import storeys
c = sys.argv[1]; T, M = triangles(S/f"models/{c}.glb"); P = np.concatenate([T.mean(1)[:, None], (T[:, [0, 1, 2]] + T[:, [1, 2, 0]]) / 2, T * 0.9 + T.mean(1)[:, None] * 0.1], 1).astype(float)  # seven points of every face
X, Y, Z = P[..., 0], -P[..., 2], P[..., 1]; size = 0.5 * np.linalg.norm(np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]), axis=1)
index = {e["key"]: e for e in json.loads((S/'indoors'/c/'index.json').read_text('utf8'))}; total = 0
for h in pickle.load(open(f'fin_{c}.pkl', 'rb')):
    e = index.get(h.key)
    if e is None: continue
    h.settle(); found = collections.Counter(); where = {}
    for lv in storeys(h):
        shape = h.outside if False else None
        for part in getattr(lv.shape, "geoms", [lv.shape]):
            ring = shapely.Polygon(h.outside(np.asarray(part.exterior.coords)), [h.outside(np.asarray(q.coords)) for q in part.interiors]).buffer(-0.2)
            if ring.is_empty: continue
            x0, y0, x1, y1 = ring.bounds; near = np.nonzero(((X > x0) & (X < x1) & (Y > y0) & (Y < y1) & (Z > lv.z + 0.06) & (Z < lv.z + lv.high - 0.45)).any(1) & (size > 0.004))[0]
            if not len(near): continue
            ok = (Z[near] > lv.z + 0.06) & (Z[near] < lv.z + lv.high - 0.45) & shapely.contains_xy(ring, X[near], Y[near])
            for j in near[ok.any(1)]: key = (lv.index, str(M[j])); found[key] += float(size[j]); where.setdefault(key, []).append(P[j][ok[np.nonzero(near == j)[0][0]]][0])
    if found:
        total += 1; print(h.name, h.key[:4], round(sum(found.values()), 1), "m2:", "; ".join(f"{k[0]}F {k[1]} {v:.1f} at {np.round(h.local(np.array([[w[0], -w[2]] for w in where[k]])).mean(0), 1).tolist()}" for k, v in found.most_common(6)))
print(c, total, "houses with outer faces in their rooms")
