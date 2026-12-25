import sys; sys.path.insert(0, "C:/Users/enoke/AppData/Local/Temp/claude/s/579422097956/scratchpad/onemap/root")
import numpy as np
from worldgen.region import files, SIDE, CELLS
base = "C:/Users/enoke/AppData/Local/Temp/claude/s/579422097956/scratchpad/onemap/made/scenes/新竹/squares/"
def show(c, r, x, y, reach=6):
    a, s = files.read(f"{base}{c}_{r}.land".replace("//", "/")); m = np.array([(c + .5) * SIDE, 0, (r + .5) * SIDE])
    h = np.frombuffer(s["height"], "<f4").reshape(CELLS, CELLS)
    col, row = (x - c * SIDE) / 2, (-y - r * SIDE) / 2
    print("square", c, r, "cell", col, row); i, j = int(round(row)), int(round(col))
    print(h[max(i - 3, 0):i + 4, max(j - 4, 0):j + 5].round(2))
    for t in a.get("roads", ()):
        v = np.frombuffer(s[f"road.{t}.vertex"], "<f4").reshape(-1, 3) + m; l = np.frombuffer(s[f"road.{t}.look"], "<f4").reshape(-1, 4); p = np.frombuffer(s[f"road.{t}.place"], "<f4").reshape(-1, 2)
        for k in np.nonzero(np.hypot(v[:, 0] - x, v[:, 2] + y) < reach)[0]: print("  ", (v[k] * [1, 1, -1]).round(2), "style", l[k, 2], "wide", l[k, 0].round(1), "place", p[k].round(1))
x, y = float(sys.argv[1]), float(sys.argv[2])
for sq in sys.argv[3:]: show(*map(int, sq.split(",")), x, y)
