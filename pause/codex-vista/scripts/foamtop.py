"""Foam of the river shader on paper, 90 x 60 m seen from above; the river runs to the right. Upper row: present, lower row: new. White 0.12, 0.3, 0.6, 0.95."""
import sys; sys.path.insert(0, ".")
import numpy as np
from PIL import Image
from scipy import ndimage as nd
from worldgen.region import files; from pathlib import Path
a, s = files.read(Path("godot/assets/water/water.land")); tex = np.frombuffer(s["patches"], np.uint8).reshape(512, 512, 4) / 255.0
sm = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1)); mix = lambda a, b, t: a + (b - a) * t
def T(u, v, k, size):  # size: metres per tile, for the smaller copy of the picture that a pixel of 0.15 m sees
    soft = nd.gaussian_filter(tex[..., k], max(0.15 / size * 512 / 2.4, 0.01), mode="wrap")
    return nd.map_coordinates(soft, [v % 1 * 512 - .5, u % 1 * 512 - .5], order=1, mode="grid-wrap")
y, x = np.mgrid[0:60:.15, 0:90:.15] + 300.0; one, two, speed = .3, .8, 1.2
def old(white):
    steps = T(x / 23, y / 31, 0, 23) * .6 + T(x / 5.5 + .4, y / 9 + .4, 0, 5.5) * .4
    f = lambda k: mix(T((x - speed / .4 * (one - .5)) / 6.5, y / 6.5, k, 6.5), T((x - speed / .4 * (two - .5)) / 6.5 + .37, y / 6.5 + .37, k, 6.5), abs(one * 2 - 1))
    torn = f(2) * .65 + f(3) * .35
    return sm(0, .5, white * 1.5 - .75 * (1 - steps) * (1 - white**2) - .95 * (1 - torn)), torn
def new(white):
    bx, by = T(x / 97, y / 97, 0, 97), T(y / 83 + .5, x / 83, 0, 83)
    X, Y = x + (bx - .5) * 11, y + (by - .5) * 7
    steps = T(X / 23, Y / 31, 0, 23) * .6 + T(X / 5.5 + .4, Y / 9 + .4, 0, 5.5) * .4
    threads = T(X / 37, Y / 9.7, 1, 9.7)
    f = lambda k: mix(T((X - speed / .4 * (one - .5)) / 6.5, Y / 6.5, k, 6.5), T((X - speed / .4 * (two - .5)) / 6.5 + .37, Y / 6.5 + .37, k, 6.5), abs(one * 2 - 1))
    torn = f(2) * .65 + f(3) * .35
    white = white * mix(1.0, mix(.35, 1.5, by * .5 + threads * .5), sm(1.0, .4, white))
    return sm(0, .5, white * 1.5 - .75 * (1 - steps) * (1 - white**2) - .95 * (1 - torn)), torn
rows = []
for g in (old, new):
    row = []
    for w in (.12, .3, .6, .95):
        f, torn = g(w); c = .8 if g is old else .8 * mix(.6, 1, sm(.25, .75, torn)); print(g.__name__, w, "share of white", f.mean().round(3))
        row.append((mix(.03, c, f) ** (1 / 2.2) * 255).astype(np.uint8))
    rows.append(np.hstack(row))
Image.fromarray(np.vstack(rows)).resize((1920, 640)).save(Path(__file__).parent / "foamtop.jpg", quality=90)
