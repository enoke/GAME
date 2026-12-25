"""outer.py campus [key or name...]: which outer faces stand in the way of the walk through each house (or before its door)?"""
import json, struct, sys
import numpy as np
from pathlib import Path
S = Path('C:/Users/enoke/Desktop/Program/GAME/data/scenes/清華大學與交通大學')
KINDS = {5126: "<f4", 5125: "<u4", 5123: "<u2", 5121: "u1", 5120: "i1", 5122: "<i2"}; WIDE = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}
def triangles(path):
    """All solid triangles of a model, and the material of each."""
    with open(path, "rb") as f:
        f.read(12); n, _ = struct.unpack("<II", f.read(8)); a = json.loads(f.read(n)); start = 12 + 8 + n + 8
    raw = np.memmap(path, mode="r", offset=start)
    def get(i):
        c = a["accessors"][i]; v = a["bufferViews"][c["bufferView"]]; w = WIDE[c["type"]]; t = np.dtype(KINDS[c["componentType"]]); at = v.get("byteOffset", 0) + c.get("byteOffset", 0); step = v.get("byteStride", 0) or t.itemsize * w
        b = np.lib.stride_tricks.as_strided(raw[at:at + step * (c["count"] - 1) + t.itemsize * w], (c["count"], t.itemsize * w), (step, 1))
        return np.ascontiguousarray(b).view(t).reshape(c["count"], w)
    out, names = [], []
    for node in a["nodes"]:
        if "mesh" not in node or "-pass" in node.get("name", ""): continue
        assert "matrix" not in node and "rotation" not in node, node
        for p in a["meshes"][node["mesh"]]["primitives"]:
            v = get(p["attributes"]["POSITION"]).astype("f8") * node.get("scale", [1, 1, 1]) + node.get("translation", [0, 0, 0]); i = get(p["indices"]).ravel().astype(np.int64)
            out.append(v[i].reshape(-1, 3, 3).astype("f4")); names += [a["materials"][p["material"]]["name"] if "material" in p else "?"] * (len(i) // 3)
    return np.concatenate(out), np.array(names)
def near_segment(tri, p, low, high):
    """Least distance of triangles from an upright line at p between two heights: tried at 9 heights and by the edges."""
    a, b, c = tri[:, 0], tri[:, 1], tri[:, 2]; best = np.full(len(tri), 9.0)
    for h in np.linspace(low, high, 8):
        q = np.array([p[0], h, p[1]]); ab, ac, ap = b - a, c - a, q - a
        d1, d2 = (ab * ap).sum(1), (ac * ap).sum(1); aa, bb, cc = (ab * ab).sum(1), (ab * ac).sum(1), (ac * ac).sum(1); det = np.maximum(aa * cc - bb * bb, 1e-12)
        v, w = (cc * d1 - bb * d2) / det, (aa * d2 - bb * d1) / det; ok = (v >= 0) & (w >= 0) & (v + w <= 1)
        d = np.where(ok, np.linalg.norm(ap - ab * v[:, None] - ac * w[:, None], axis=1), 9.0)
        for u, z in ((a, b), (b, c), (c, a)):
            e = z - u; t = np.clip(((q - u) * e).sum(1) / np.maximum((e * e).sum(1), 1e-12), 0, 1); d = np.minimum(d, np.linalg.norm(q - u - e * t[:, None], axis=1))
        best = np.minimum(best, d)
    return best
if __name__ == "__main__":
    c = sys.argv[1]; T, M = triangles(S/f"models/{c}.glb"); lo, hi = T.min(1), T.max(1); N = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); N /= np.maximum(np.linalg.norm(N, axis=1), 1e-12)[:, None]
    print(len(T), "triangles"); bad = 0; list_ = json.loads((S/'indoors'/c/'index.json').read_text('utf8'))
    for e in list_:
        if len(sys.argv) > 2 and e["key"] not in sys.argv[2:] and e["name"] not in sys.argv[2:]: continue
        b = (S/'indoors'/c/(e["key"] + ".land")).read_bytes(); a = json.loads(b[4:4 + struct.unpack_from("<I", b)[0]]); t = np.array(a["tour"], float)
        if len(t) < 2: continue
        steps = np.concatenate([u + (v - u) * np.linspace(0, 1, max(2, int(np.linalg.norm(v - u) / 0.15)), endpoint=False)[:, None] for u, v in zip(t[:-1], t[1:])])
        lifts = [[l["at"][0] + np.cos(l["face"]) * r, l["at"][1] + np.sin(l["face"]) * r, a["levels"][int(k)]["z"]] for l in a.get("lifts", []) for k in l["stops"] for r in np.arange(-1.0, 1.3, 0.15)]
        steps = np.concatenate([steps, np.array(lifts).reshape(-1, 3)])
        co, si = np.cos(e["turn"]), np.sin(e["turn"]); x = e["at"][0] + steps[:, 0] * co - steps[:, 1] * si; z = -(e["at"][1] + steps[:, 0] * si + steps[:, 1] * co); y = e["z"] + steps[:, 2]
        box = np.nonzero((hi[:, 0] > x.min() - 1) & (lo[:, 0] < x.max() + 1) & (hi[:, 2] > z.min() - 1) & (lo[:, 2] < z.max() + 1) & (hi[:, 1] > y.min()) & (lo[:, 1] < y.max() + 2) & (N[:, 1] < 0.6))[0]
        hits = {}
        for i in range(len(x)):
            s = box[(hi[box, 0] > x[i] - .35) & (lo[box, 0] < x[i] + .35) & (hi[box, 2] > z[i] - .35) & (lo[box, 2] < z[i] + .35) & (hi[box, 1] > y[i] + .3) & (lo[box, 1] < y[i] + 1.8)]
            if not len(s): continue
            d = near_segment(T[s].astype(float), (x[i], z[i]), y[i] + .4, y[i] + 1.45); 
            for j in s[d < 0.27]: hits.setdefault(str(M[j]), []).append(tuple(float(round(q, 1)) for q in steps[i]))
        if hits: bad += 1; print(e["name"], e["key"], {k: (len(v), sorted(set(v), key=v.index)[:4]) for k, v in hits.items()})
    print(c, bad, "of", len(list_), "houses with something in the way")
