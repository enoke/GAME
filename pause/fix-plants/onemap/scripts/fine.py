import sys
sys.path.insert(0, "C:/Users/enoke/AppData/Local/Temp/claude/s/579422097956/scratchpad/onemap/root")
import numpy as np
from worldgen.region import CELLS, MARGIN, SIDE, SPACING, Region, square as S
from worldgen.region.sources import heights, use
from worldgen.sources import elevation
r = Region.load("新竹"); use(r)
def get(c, w):
    frame, grid = r.square(c, w)
    base = elevation.copernicus(frame, grid); fine = elevation.national(frame, grid)[0]
    m, _ = elevation.merge(fine, base, above_sea=True); raw = np.where(np.isfinite(fine), fine, np.nan)
    return base, fine, m
a, e = MARGIN, MARGIN + CELLS
p, q = get(-3, 6), get(-3, 7)
for n, x, y in zip(("base", "fine", "merged"), p, q):
    l, m = x[e - 180:e + 180, a:e], y[a - 180:a + 180, a:e]
    print(n, "nan", np.isnan(l).mean().round(3), np.isnan(m).mean().round(3), "max diff", np.nanmax(np.abs(l - m)).round(3), "one nan only", (np.isnan(l) != np.isnan(m)).mean().round(4))
i = 180; print("row at border", [(int(c), round(float(p[0][e, a + c]), 1), round(float(p[1][e, a + c]), 1), round(float(q[1][a, a + c]), 1), round(float(p[2][e, a + c]), 1), round(float(q[2][a, a + c]), 1)) for c in range(0, 1024, 90)])
print("gap share", np.isnan(p[1]).mean(), np.isnan(q[1]).mean())
