"""What lies under a pixel of the Skógafoss pictures: water, curtain, ground."""
import sys, json, numpy as np
sys.path.insert(0, "."); from worldgen.region import files; from pathlib import Path
S = Path("data/scenes/skogafoss"); info = json.load(open(S / "scene.json", encoding="utf8")); a, s = files.read(S / "water.land")
print({k: len(v) for k, v in s.items()}); print(json.dumps(a, ensure_ascii=False)[:900])
n, sp = info["near"]["size"] if "size" in info["near"] else int((S / "near.r32").stat().st_size / 4) ** .5, info["near"]["spacing"]
h = np.fromfile(S / "near.r32", "<f4"); n = int(len(h) ** .5); h = h.reshape(n, n)
def ground(x, z):
    c, r = x / sp + n // 2, z / sp + n // 2; i, j = np.floor(r).astype(int), np.floor(c).astype(int); u, v = r - i, c - j
    i, j = np.clip(i, 0, n - 2), np.clip(j, 0, n - 2)
    return h[i, j] * (1 - u) * (1 - v) + h[i, j + 1] * (1 - u) * v + h[i + 1, j] * u * (1 - v) + h[i + 1, j + 1] * u * v
def ray(eye, look, fov, px, py):
    e = np.array([eye[0], ground(np.array(eye[0]), np.array(eye[2])) + eye[1], eye[2]], float); t = np.array([look[0], ground(np.array(look[0]), np.array(look[2])) + look[1], look[2]], float)
    f = t - e; f /= np.linalg.norm(f); right = np.cross(f, [0, 1, 0]); right /= np.linalg.norm(right); up = np.cross(right, f); k = np.tan(np.radians(fov / 2))
    d = f + right * (px - 960) / 540 * k + up * (540 - py) / 540 * k
    return e, d / np.linalg.norm(d)
def hits(e, d):
    out = []
    for name in [k[:-7] for k in s if k.endswith(".vertex")]:
        v = np.frombuffer(s[name + ".vertex"], "<f4").reshape(-1, 3).astype(float); q = v[np.frombuffer(s[name + ".index"], "<i4").reshape(-1, 3)]
        p0, u, w = q[:, 0], q[:, 1] - q[:, 0], q[:, 2] - q[:, 0]; c = np.cross(d, w); det = (u * c).sum(1); ok = np.abs(det) > 1e-9; inv = np.where(ok, 1 / np.where(ok, det, 1), 0)
        g = e - p0; a1 = inv * (g * c).sum(1); r = np.cross(g, u); b1 = inv * (r @ d); t = inv * (w * r).sum(1)
        for j in np.flatnonzero(ok & (a1 >= 0) & (b1 >= 0) & (a1 + b1 <= 1) & (t > 0.1)): out.append((round(float(t[j]), 1), name, np.round(q[j], 1).tolist()))
    t = np.arange(0.5, 900, 0.25); p = e + d * t[:, None]; below = np.nonzero(ground(p[:, 0], p[:, 2]) > p[:, 1])[0]
    if len(below): out.append((float(t[below[0]]), "ground", np.round(p[below[0]], 1).tolist()))
    return sorted(out, key=lambda o: o[0])[:6]
if __name__ == "__main__":
    E, L, F = (-93, 1.7, 190), (-40, 8, 60), 50
    e, d = ray(E, L, F, 960, 540); print("eye", e)
    for px, py in ((805, 592), (788, 597), (803, 580), (1140, 668), (830, 480), (1200, 400), (1310, 300), (880, 400)):
        print(px, py); [print("    ", o) for o in hits(*ray(E, L, F, px, py))]
