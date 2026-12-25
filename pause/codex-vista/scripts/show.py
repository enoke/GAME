"""show.py OUT NAME...|all[:FROM:TO] : pieces drawn small, seen from the front left, without the game."""
import sys; sys.path.insert(0, "C:/Users/enoke/Desktop/Program/GAME")
import numpy as np
from PIL import Image, ImageDraw
from worldgen.indoors import furnish, machines, pieces
from worldgen.indoors.fabric import MATERIALS
SHEET = np.asarray(Image.open("C:/Users/enoke/Desktop/Program/GAME/godot/assets/indoors/prints.png").convert("RGB")).astype(float) / 255
N = 230
def draw(p, tint=(0.30, 0.16, 0.10), yaw=-28, pitch=20):
    P = np.concatenate([q[0] for q in p.parts]); M = np.concatenate([q[1] for q in p.parts]); T = np.concatenate([np.broadcast_to(q[2], len(q[0])) for q in p.parts]); C = np.concatenate([q[3] for q in p.parts])
    a, b = np.radians(yaw), np.radians(pitch)
    right, up, to = np.array([-np.cos(a), np.sin(a), 0]), np.array([-np.sin(a) * np.sin(b), -np.cos(a) * np.sin(b), np.cos(b)]), np.array([np.sin(a) * np.cos(b), np.cos(a) * np.cos(b), np.sin(b)])
    x, y, z = P @ right, P @ up, P @ to
    s = (N - 12) / max(np.ptp(x), np.ptp(y), 0.05)
    x, y = (x - (x.min() + x.max()) / 2) * s + N / 2, N / 2 - (y - (y.min() + y.max()) / 2) * s
    img, depth = np.full((N, N, 3), 0.75), np.full((N, N), -1e9)
    light = np.array([0.45, 0.6, 0.66])
    shows = p.shows and furnish.prints.one(p.shows, 1)
    for k in range(0, len(P), 3):
        X, Y, Z = x[k:k+3], y[k:k+3], z[k:k+3]
        area = (X[1]-X[0])*(Y[2]-Y[0]) - (X[2]-X[0])*(Y[1]-Y[0])
        if area > -1e-6 and False or abs(area) < 1e-6: continue
        back = area < 0
        x0, x1, y0, y1 = max(int(X.min()), 0), min(int(X.max()) + 2, N), max(int(Y.min()), 0), min(int(Y.max()) + 2, N)
        gx, gy = np.meshgrid(np.arange(x0, x1) + 0.5, np.arange(y0, y1) + 0.5)
        w0 = ((X[1]-gx)*(Y[2]-gy) - (X[2]-gx)*(Y[1]-gy)) / area; w1 = ((X[2]-gx)*(Y[0]-gy) - (X[0]-gx)*(Y[2]-gy)) / area; w2 = 1 - w0 - w1
        inside = (w0 >= -1e-4) & (w1 >= -1e-4) & (w2 >= -1e-4)
        zz = w0*Z[0] + w1*Z[1] + w2*Z[2]
        inside &= zz > depth[y0:y1, x0:x1]
        if not inside.any(): continue
        n = (M[k:k+3]).mean(0); n = n / max(np.linalg.norm(n), 1e-6)
        if (n @ to) < 0: continue
        c = C[k:k+3]
        mat = MATERIALS[int(c[0, 3] * 32)]
        lit = 0.45 + 0.6 * max(n @ light, 0)
        if mat == "print":
            uv = np.floor(c[:, :2] * 255 + 0.5) / 256
            if T[k] > 0.02 and shows: uv = uv + np.array(shows[:2])
            u = w0*uv[0,0] + w1*uv[1,0] + w2*uv[2,0]; v = w0*uv[0,1] + w1*uv[1,1] + w2*uv[2,1]
            H, W = SHEET.shape[:2]
            col = SHEET[np.clip((v*H).astype(int), 0, H-1), np.clip((u*W).astype(int), 0, W-1)] * min(lit + 0.1, 1)
        else:
            base = c[0, :3] ** 2 * (1 - T[k]) + c[0, :3] ** 2 * np.array(tint) * T[k] if T[k] > 0 else c[0, :3] ** 2
            col = np.broadcast_to(np.clip(base * lit * 1.35, 0, 1) ** (1 / 2.2), (*inside.shape, 3))
        img[y0:y1, x0:x1][inside] = col[inside]; depth[y0:y1, x0:x1][inside] = zz[inside]
    return Image.fromarray((np.clip(img, 0, 1) * 255).astype(np.uint8))
names = list(pieces.PIECES)
if sys.argv[2].startswith("all"):
    q = sys.argv[2].split(":"); names = names[int(q[1]) if len(q) > 1 else 0:int(q[2]) if len(q) > 2 else None]
else: names = sys.argv[2:]
cols = min(8, len(names)); out = Image.new("RGB", (cols * N, -(-len(names) // cols) * N))
pen = ImageDraw.Draw(out)
for k, n in enumerate(names):
    out.paste(draw(pieces.PIECES[n]), (k % cols * N, k // cols * N)); pen.text((k % cols * N + 4, k // cols * N + 2), n + " " + "x".join(f"{v:.2f}" for v in pieces.PIECES[n].size), fill="black")
out.save(sys.argv[1], quality=90)
