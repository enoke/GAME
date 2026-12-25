"""leaf.py OUT: lotus and stones, drawn without the game."""
import sys; sys.path.insert(0, "C:/Users/enoke/Desktop/Program/GAME")
import numpy as np
from PIL import Image
from shapely.geometry import Point
from worldgen.landmarks.nthu import lake
from worldgen.mesh import Mesh
from worldgen.landmarks.nthu import kit as K
class Flat(K.Campus):
    def __init__(self): Mesh.__init__(self); self.far = False
    def scene(self, p): return np.asarray(p, float)
def draw(m, yaw, pitch, W, H, box=None):
    P, C, N = [], [], []
    for (s, c, _), parts in m.groups.items():
        for v, n, _ in parts: P.append(v); N.append(n); C.append(np.tile(c, (len(v), 1)))
    P, N, C = map(np.concatenate, (P, N, C)); print(len(P) // 3, "triangles")
    a, b = np.radians(yaw), np.radians(pitch)
    right, up, to = np.array([-np.cos(a), np.sin(a), 0]), np.array([-np.sin(a) * np.sin(b), -np.cos(a) * np.sin(b), np.cos(b)]), np.array([np.sin(a) * np.cos(b), np.cos(a) * np.cos(b), np.sin(b)])
    x, y, z = P @ right, P @ up, P @ to
    s = min((W - 10) / np.ptp(x), (H - 10) / np.ptp(y)) if box is None else W / box
    x, y = (x - (x.min() + x.max()) / 2) * s + W / 2, H / 2 - (y - (y.min() + y.max()) / 2) * s
    img, depth = np.full((H, W, 3), (0.16, 0.19, 0.15)) ** 1, np.full((H, W), -1e9); light = np.array([0.4, 0.5, 0.77])
    for k in range(0, len(P), 3):
        X, Y, Z = x[k:k+3], y[k:k+3], z[k:k+3]; area = (X[1]-X[0])*(Y[2]-Y[0]) - (X[2]-X[0])*(Y[1]-Y[0])
        if area > -1e-6: continue  # seen from behind
        x0, x1, y0, y1 = max(int(X.min()), 0), min(int(X.max()) + 2, W), max(int(Y.min()), 0), min(int(Y.max()) + 2, H)
        if x0 >= x1 or y0 >= y1: continue
        gx, gy = np.meshgrid(np.arange(x0, x1) + .5, np.arange(y0, y1) + .5)
        w0 = ((X[1]-gx)*(Y[2]-gy) - (X[2]-gx)*(Y[1]-gy)) / area; w1 = ((X[2]-gx)*(Y[0]-gy) - (X[0]-gx)*(Y[2]-gy)) / area; w2 = 1 - w0 - w1
        ok = (w0 >= 0) & (w1 >= 0) & (w2 >= 0); zz = w0*Z[0] + w1*Z[1] + w2*Z[2]; ok &= zz > depth[y0:y1, x0:x1]
        n = w0[..., None]*N[k] + w1[..., None]*N[k+1] + w2[..., None]*N[k+2]
        col = np.clip(C[k] * (0.6 + 2.2 * np.clip(n @ light, 0, 1))[..., None], 0, 1) ** (1/2.2)
        img[y0:y1, x0:x1][ok] = col[ok]; depth[y0:y1, x0:x1][ok] = zz[ok]
    return Image.fromarray((img * 255).astype(np.uint8))
a = Flat(); lake._lotus(a, Point(0, 0).buffer(22), 0.0)
b = Flat()
for k in range(5): b.stamp(lake._boulder(k), [(k * 1.15, 0, 0)], [40 * k], 0.75 + 0.13 * k)
out = Image.new("RGB", (1400, 1150)); out.paste(draw(a, 20, 18, 1400, 700, 16), (0, 0)); out.paste(draw(b, 20, 25, 1400, 450), (0, 700)); out.save(sys.argv[1], quality=90)
