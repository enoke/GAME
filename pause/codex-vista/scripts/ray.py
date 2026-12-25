"""ray.py: what stands between points in the reactor hall and the sun, in the model of the shells."""
import json, struct, pickle, sys
from pathlib import Path
import numpy as np
V = Path(__file__).parent; R = Path("C:/Users/enoke/Desktop/Program/GAME")
raw = next((R / "data/scenes/_rooms/models").glob("*nthu*.glb")).read_bytes()
n = struct.unpack("<I", raw[12:16])[0]; g = json.loads(raw[20:20 + n]); blob = raw[28 + n:]
print(g.get("extensionsUsed"), len(g["meshes"]), [k for k in g["nodes"][0]])
KIND = {5126: "<f4", 5123: "<u2", 5125: "<u4", 5122: "<i2", 5121: "<u1", 5120: "<i1"}; SIZE = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}
def read(i):
    a = g["accessors"][i]; v = g["bufferViews"][a["bufferView"]]; w = SIZE[a["type"]]; d = np.dtype(KIND[a["componentType"]])
    at = v.get("byteOffset", 0) + a.get("byteOffset", 0); step = v.get("byteStride", w * d.itemsize)
    return np.lib.stride_tricks.as_strided(np.frombuffer(blob, d, offset=at, count=1 + (step * (a["count"] - 1) + (w - 1) * d.itemsize) // d.itemsize), (a["count"], w), (step, d.itemsize)).astype(float)
index = json.load(open(R / "data/scenes/_rooms/indoors/nthu/index.json", encoding="utf-8")); e = next(e for e in index if e["name"] == "原子爐")
print({k: v for k, v in e.items() if k in ("at", "z", "turn", "box", "high")})
c, s = np.cos(e["turn"]), np.sin(e["turn"])
def world(p):  # house (x, y up north, z) -> model
    x, y, z = p; X, Z = x, -y
    return np.array([e["at"][0] + c * X + s * Z, e["z"] + z, -e["at"][1] - s * X + c * Z])
tris = []
for node in g["nodes"]:
    if "mesh" not in node: continue
    t, k = np.array(node.get("translation", [0, 0, 0]), float), np.array(node.get("scale", [1, 1, 1]), float)
    for p in g["meshes"][node["mesh"]]["primitives"]:
        v = read(p["attributes"]["POSITION"]) * k + t
        a = g["accessors"][p["attributes"]["POSITION"]]
        if a.get("normalized"): v = (read(p["attributes"]["POSITION"]) / 32767) * k + t
        i = read(p["indices"]).astype(int).ravel() if "indices" in p else np.arange(len(v))
        q = v[i].reshape(-1, 3, 3); m = world((-5, -8, 8))
        near = np.abs(q.mean(1) - m).max(1) < 80
        name = g["materials"][p["material"]]["name"] if "material" in p else "?"
        tris.append((name, q[near]))
print(sum(len(q) for _, q in tris), "triangles near")
def hits(o, d):
    out = []
    for name, q in tris:
        if not len(q): continue
        a, u, v = q[:, 0], q[:, 1] - q[:, 0], q[:, 2] - q[:, 0]
        h = np.cross(d, v); det = (u * h).sum(1); ok = np.abs(det) > 1e-9; f = np.where(ok, 1 / np.where(ok, det, 1), 0)
        w = o - a; x = f * (w * h).sum(1); r = np.cross(w, u); y = f * (r @ d); t = f * (v * r).sum(1)
        for j in np.flatnonzero(ok & (x >= 0) & (y >= 0) & (x + y <= 1) & (t > 0.01)):
            out.append((round(float(t[j]), 1), name, "front" if det[j] < 0 else "back"))
    return sorted(out)[:8]
for hour in (float(x) for x in sys.argv[1:]):
    dec = np.radians(23.44) * np.sin(2 * np.pi * (284 + 196) / 365.0); lat = np.radians(24.79); ha = np.radians(15 * (hour - 12))
    el = np.sin(lat) * np.sin(dec) + np.cos(lat) * np.cos(dec) * np.cos(ha)
    east, north = -np.cos(dec) * np.sin(ha), np.cos(lat) * np.sin(dec) - np.sin(lat) * np.cos(dec) * np.cos(ha)
    d = np.array([east, el, -north]); print(hour, d.round(2))
    for p in ((-8, 2, 0.1), (-8, 3.9, 5), (-14, -5, 0.1), (5, -14, 0.5), (-5, -8, 12)):
        print(p, hits(world(p), d))
