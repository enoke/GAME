"""buried.py SCENEDIR [INDEXDIR]: houses in whose lowest storey the ground stands above the floor (it would be seen in the rooms)."""
import json, sys
from pathlib import Path
import numpy as np, shapely
s = Path(sys.argv[1]); i = json.loads((s / "scene.json").read_text("utf8")); n, d = i["near"]["size"], i["near"]["spacing"]
near = np.fromfile(s / "near.r32", "<f4").reshape(n, n)
print("control", (s / "control.u32").stat().st_mtime > 0, n, d)
hole = (np.fromfile(s / "control.u32", "<u4").reshape(-1) >> 2 & 1)  # bit of Terrain3D: hole
hole = hole.reshape(int(len(hole) ** .5), -1)
bad = 0
for which in ("nthu", "nycu"):
    f = Path(sys.argv[2] if len(sys.argv) > 2 else s / "indoors") / which / "index.json"
    if not f.exists(): continue
    houses = json.loads(f.read_text("utf8"))
    for h in houses:
        c, q = np.cos(h["turn"]), np.sin(h["turn"])
        ring = np.array(h["outline"]); p = shapely.Polygon(ring).buffer(-0.7)
        if p.is_empty: continue
        x0, y0, x1, y1 = p.bounds; gx, gy = np.meshgrid(np.arange(x0, x1, 1.0), np.arange(y0, y1, 1.0))
        ok = shapely.contains_xy(p, gx, gy); a = np.column_stack([gx[ok], gy[ok]])
        if not len(a): continue
        for sign in (1, -1):
            pass
        X = h["at"][0] + a[:, 0] * c - a[:, 1] * q; Z = -(h["at"][1] + a[:, 0] * q + a[:, 1] * c)  # to the game: z = -y
        if len(sys.argv) > 3: Z = h["at"][1] - (a[:, 0] * q + a[:, 1] * c)
        r, k = np.clip(Z / d + n // 2, 0, n - 2), np.clip(X / d + n // 2, 0, n - 2)
        r0, k0 = r.astype(int), k.astype(int); u, v = r - r0, k - k0
        g = near[r0, k0] * (1-u) * (1-v) + near[r0+1, k0] * u * (1-v) + near[r0, k0+1] * (1-u) * v + near[r0+1, k0+1] * u * v
        o = hole[np.clip(np.round(r).astype(int), 0, hole.shape[0]-1), np.clip(np.round(k).astype(int), 0, hole.shape[1]-1)]
        over = (g > h["z"] + 0.02) & (o == 0)
        if over.any():
            bad += 1; print(which, h["name"], h["key"], f"floor {h['z']:.2f} ground {g.min():.2f}..{g.max():.2f} share {over.mean():.2f} by {(g[over]-h['z']).max():.2f} m, holes {o.mean():.2f}")
    print(which, len(houses), "houses,", bad, "with ground above the floor")
