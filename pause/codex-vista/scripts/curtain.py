"""The shader of the curtain on paper: present and new look beside two photographs. Brightness is brought to the picture's by the present look."""
import sys; sys.path.insert(0, "."); sys.stdout.reconfigure(encoding="utf-8")
import numpy as np
from PIL import Image
from scipy import ndimage as nd
from worldgen.region import files; from pathlib import Path
V = Path(__file__).parent
a, s = files.read(Path("godot/assets/water/water.land")); tex = np.frombuffer(s["fall"], np.uint8).reshape(1024, 1024, 4) / 255.0
sm = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
mix = lambda a, b, t: a + (b - a) * t
def sample(u, v, blur=None):
    t = tex if blur is None else blur
    return np.stack([nd.map_coordinates(t[..., k], [v * 1024 - .5, u * 1024 - .5], order=1, mode="grid-wrap") for k in range(4)], -1)
W, H, HALF, DROP = 540, 1040, 13.5, 63.0
x = (np.arange(W) + .5) / W * 2 * HALF - HALF; z = (np.arange(H) + .5) / H * DROP
time = 24 / 9.81 * np.arccosh(np.exp(9.81 * z / 24**2))
X, T = np.meshgrid(x, time); side_in = HALF - np.abs(X)
def look(new, clock=3.7):
    seen = np.full((H, W, 3), 0.06) * 1.0
    for layer in range(3):
        px = X / (1 + 0.10 * (z / DROP))[:, None]
        w = sample((px + layer * 5.3) / 16.0, (T - clock * (1 - layer * .04)) / 2.0)
        r1 = sample(px / 41 + layer * .07, np.full_like(px, .31 + clock * .004))[..., 2]; r2 = sample(px / 15 + layer * .03, np.full_like(px, .77 - clock * .007))[..., 2]
        ropes = r1 * .6 + r2 * .4; age = T / 3
        side = sm(0, 2.4, side_in + (w[..., 2] - .5) * 1.6); sheet = 1 - sm(-.3, .4, T)
        if not new:
            amount = mix(.3, 1.6, sm(.22, .68, ropes)) * side
            much = amount * (w[..., 0] * 3.9 + .04 + .8 * age**2) - .62
            much = mix(much, amount * (.35 + w[..., 3] * 1.1), sheet); alpha = 1 - np.exp(-np.maximum(much, 0) * mix(1, 1.6, sheet))
            bright = np.clip(mix(w[..., 1] * 1.3, .45 + .5 * w[..., 3], sheet), 0, 1)
            bright = mix(bright, .8, .35 * sm(.4, 1, age)) * mix(.68, 1, sm(.25, .65, ropes)); f = .52 + .14 * layer
        else:
            big = sample((px + layer * 7.1) / 43.0, (T - clock * (1 - layer * .04)) / 5.0 + .4)
            across = px + (big[..., 2] - .5) * 5 * age + (w[..., 2] - .5) * 1.2 * age
            r1 = sample(across / 41 + layer * .07, np.full_like(px, .31 + clock * .004))[..., 2]; r2 = sample(across / 15 + layer * .03, np.full_like(px, .77 - clock * .007))[..., 2]
            ropes = sm(.24, .56, r1 * .6 + r2 * .4)
            amount = mix(P[0] + .75 * age, 1.35, ropes) * side
            clump = w[..., 0] * .6 + big[..., 0] * .4
            much = amount * (clump * 3.7 + .04 + .5 * age**2) - .62
            much = mix(much, amount * (.25 + w[..., 3] * 1.1), sheet); alpha = 1 - np.exp(-np.maximum(much, 0) * 1.6)
            bright = sm(P[2], P[1], w[..., 1] * .55 + big[..., 1] * .45)
            if layer == 1 and not hasattr(look, "said"): look.said = print("clump", np.percentile(clump, (5, 25, 50, 75, 95)).round(2), "light", np.percentile(w[..., 1] * .55 + big[..., 1] * .45, (5, 25, 50, 75, 95)).round(2), "ropes", np.percentile(ropes, (5, 25, 50, 75, 95)).round(2))
            bright = mix(mix(.2, 1, bright), .15 + .95 * w[..., 3], np.maximum(sheet, .55 * (1 - sm(.2, 1.3, T))))
            bright = mix(bright, .6, .5 * sm(.5, 1.2, age)) * mix(.6, 1, ropes); f = P[3] + P[4] * layer
        c = (np.array([.93, .965, .98]) * (1 - sheet[..., None]) + np.array([.72, .84, .82]) * sheet[..., None]) * bright[..., None] * f
        seen = seen * (1 - alpha[..., None]) + c * alpha[..., None]
    return seen
P = [float(v) for v in sys.argv[1:6]] if len(sys.argv) > 5 else [.12, .85, .25, .22, .14]
small = lambda im: im.reshape(H // 4, 4, W // 4, 4, 3).mean((1, 3))
old, new = small(look(False)), small(look(True))
game = np.asarray(Image.open("shots/photo/fix-vista/sk1/gravel.jpg").convert("RGB")).astype(float)[262:440, 940:1068].mean(-1)  # upper part, free of spray
from worldgen.film import develop
srgb = lambda v: 255 * np.where(v < .0031308, 12.92 * v, 1.055 * np.maximum(v, 1e-9) ** (1 / 2.4) - .055)
part = lambda im: im[2:143, 10:-10]
def film2(im, e=None): return srgb(np.clip(develop(im * (e or E)), 0, 1)).mean(-1)
E = min(np.geomspace(.3, 12, 60), key=lambda e: abs(np.median(film2(part(old), e)) - np.median(game))); print("light", round(E, 2), "present on paper", np.percentile(film2(part(old)), (5, 25, 50, 75, 95)).round(), "in the picture", np.percentile(game, (5, 25, 50, 75, 95)).round())
A, B = film2(old), film2(new)
for n, im in (("present", A), ("new", B)): print(n, np.percentile(im[2:143], (5, 25, 50, 75, 95)).round())
g = Image.open(V / "ph/gje.jpg").convert("L").crop((495, 165, 605, 260)); j = Image.open(V / "ph/s1318.jpg").convert("L").crop((375, 185, 495, 300))
for n, im in (("overcast photograph", g), ("sunny photograph", j)): print(n, np.percentile(np.asarray(im), (5, 25, 50, 75, 95)).round())
sheet = Image.new("L", (1500, 800)); k = 0
for im in (Image.fromarray(np.clip(A, 0, 255).astype(np.uint8)), Image.fromarray(np.clip(B, 0, 255).astype(np.uint8)), Image.open(V / "ph/gje.jpg").convert("L").crop((495, 160, 620, 380)), Image.open(V / "ph/s1318.jpg").convert("L").crop((365, 170, 505, 400))):
    im = im.resize((int(im.width * 780 / im.height), 780), 3); sheet.paste(im, (k, 10)); k += im.width + 10
sheet.crop((0, 0, min(k, 1900), 800)).save(V / "curtain.jpg", quality=90)
