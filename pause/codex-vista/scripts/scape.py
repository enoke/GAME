"""scape.py OUT RAW : the walls beside Skógafoss as the rules of the current folder make them, seen on foot (ground only, water blue, curtain white)."""
import sys, json, numpy as np
sys.path.insert(0, "."); from PIL import Image
from worldgen.geo import Grid; from worldgen.compose import package, falls
f = json.load(open("data/scenes/skogafoss/features.json", encoding="utf8")); g = Grid(2048, 2.0); H = np.load(sys.argv[2]).astype(np.float32); far = Grid(1025, 60.0)
near, run = package.run_water(f, H, g, np.zeros((1025, 1025), np.float32), far, np.zeros(H.shape, bool), 2.0, lambda *a: None)
near = np.where(run["wet"], run["level"], near).astype(np.float32); wet = run["wet"]
fall = run["local"].falls[0]; print({k: np.round(v, 2).tolist() if not isinstance(v, (str, bool)) else v for k, v in fall.items()})
def at(a, x, y):
    c, r = x / 2 + 1024, -y / 2 + 1024; i, j = np.clip(np.floor(r).astype(int), 0, 2046), np.clip(np.floor(c).astype(int), 0, 2046); u, v = r - i, c - j
    return a[i, j] * (1 - u) * (1 - v) + a[i, j + 1] * (1 - u) * v + a[i + 1, j] * u * (1 - v) + a[i + 1, j + 1] * u * v
gy, gx = np.gradient(near, 2.0); gy = -gy
ahead, side = np.array(fall["ahead"]), np.array([-fall["ahead"][1], fall["ahead"][0]]); lip = np.array(fall["lip"])
rows = []
for eye, look, fov in (((-93, 1.7, 190), (-40, 8, 60), 50), ((-88, 1.7, 132), (-12, 28, 14), 60), ((-150, 1.7, 230), (-12, 30, 14), 26)):
    W, Hh = 960, 540; e = np.array([eye[0], -eye[2], at(near, np.array(eye[0]), np.array(-eye[2])) + eye[1]]); t = np.array([look[0], -look[2], at(near, np.array(look[0]), np.array(-look[2])) + look[1]])
    d = t - e; d /= np.linalg.norm(d); R = np.cross(d, [0, 0, 1]); R /= np.linalg.norm(R); U = np.cross(R, d); k = np.tan(np.radians(fov / 2))
    px, py = np.meshgrid((np.arange(W) + .5 - W / 2) / (Hh / 2) * k, (Hh / 2 - np.arange(Hh) - .5) / (Hh / 2) * k); D = d + px[..., None] * R + py[..., None] * U
    hit = np.full(px.shape, np.nan); s = 2.0; alive = np.ones(px.shape, bool)
    while s < 420 and alive.any():
        q = e + D[alive] * s; low = q[:, 2] < at(near, q[:, 0], q[:, 1]); r = hit[alive]; r[low] = s; hit[alive] = r; alive[alive] = ~low; s += max(.25, s * .003)
    P = e + D * np.nan_to_num(hit, nan=1)[..., None]; n = np.stack([-at(gx, P[..., 0], P[..., 1]), -at(gy, P[..., 0], P[..., 1]), np.ones(px.shape)], -1); n /= np.linalg.norm(n, axis=-1)[..., None]
    sun = np.array([.45, -.62, .64]); shade = .22 + .78 * np.clip(n @ sun, 0, 1); rock = np.clip((.72 - n[..., 2]) * 6, 0, 1)[..., None]
    im = shade[..., None] * (rock * [.5, .47, .44] + (1 - rock) * [.45, .55, .25]); w = at(wet.astype(np.float32), P[..., 0], P[..., 1]) > .6; im[w & (n[..., 2] > .97)] = (.2, .3, .4)
    v = lip + side * 0; im[np.isnan(hit)] = (.6, .75, .9)
    # the curtain as a plane in front of the ledge
    o = lip + ahead * (fall["line"][0] + 2.0); T = ((o - e[:2]) @ ahead) / (D[..., :2] @ ahead); Q = e + D * T[..., None]; along = (Q[..., :2] - o) @ side; half = 13.6
    im[(T > 0) & (T < np.nan_to_num(hit, nan=1e9)) & (np.abs(along) < half) & (Q[..., 2] < fall["top"] - 3) & (Q[..., 2] > fall["foot"])] = (.9, .92, .95)
    rows.append(im)
Image.fromarray((np.clip(np.vstack(rows), 0, 1) ** (1 / 1.6) * 255).astype(np.uint8)).save(sys.argv[1], quality=90)
