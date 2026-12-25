"""strip.py C,R|C,R X,Y: the ground of two neighbours around one place, and what the files hold."""
import sys, pickle; sys.path.insert(0, "C:/Users/enoke/AppData/Local/Temp/claude/s/579422097956/scratchpad/onemap/root")
import numpy as np
from worldgen.region import Region, square as S, SIDE, CELLS, MARGIN, files
from worldgen.compose import roads, terrain
b = S.Builder(Region.load("新竹")); one, two = (tuple(map(int, s.split(","))) for s in sys.argv[1].split("|")); x, y = map(float, sys.argv[2].split(","))
got = []
for c, r in (one, two):
    land = b.shape(c, r, lambda t: None); g = land["grid"]; col, row = (int(round(v)) for v in ((x - g.origin[0] + g.half) / 2, (g.half - (y - g.origin[1])) / 2))
    n = land["near"]; w = n[row - 6:row + 7, col - 8:col + 9]; got.append(n[row - 90:row + 91, col - 90:col + 91]); print((c, r), "\n", w.round(2))
    raw = np.frombuffer(files.read(b.region.folder / "squares" / f"{c}_{r}.land", lambda k: k == "height")[1]["height"], "<f4").reshape(CELLS, CELLS)
    print("file against now", np.abs(raw - n[S.CORE]).max(), np.argwhere(np.abs(raw - n[S.CORE]) > 0.05)[:5].tolist())
    rows = roads.lines(land["features"], S.HALF); near = [q for q in rows if np.hypot(*(q["line"] + g.origin - (x, y)).T).min() < 6]
    for q in near:
        k = np.hypot(*(q["line"] + g.origin - (x, y)).T).argmin(); print(q["item"]["type"], q["width"], len(q["line"]), (q["line"][k] + g.origin).round(2), round(float(terrain.sample(n, g, *q["line"][k][:, None])[0]), 3), q["run"][k].round(1))
d = np.abs(got[0] - got[1]); print("differ", d.max(), (d > .05).sum(), np.argwhere(d > .05)[:20].tolist())
