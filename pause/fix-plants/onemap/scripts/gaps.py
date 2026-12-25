import sys, json
sys.path.insert(0, "C:/Users/enoke/AppData/Local/Temp/claude/s/579422097956/scratchpad/onemap/root")
import numpy as np
from scipy import ndimage
from worldgen.region import CELLS, MARGIN, SIDE, SPACING, Region
from worldgen.region.sources import use, wide_grid
from worldgen.sources import elevation, elevation_taiwan as et
r = Region.load("新竹"); use(r); g = wide_grid()
base = elevation.copernicus(r.frame, g); fine = et.read(r.frame, g)[0]; raw = np.load(r.work / "plan_raw.npy", mmap_mode="r")
hole = np.isnan(fine) & (base > 0.4); lab, n = ndimage.label(hole); sizes = np.bincount(lab.ravel())
squares = {s for a in r.areas for s in r.squares(a)}
print("squares", len(squares), "centre sheet missing:", [s for s in sorted(squares) if not et.covers(r.square(*s)[0].lat, r.square(*s)[0].lon)])
for i in np.argsort(-sizes[1:])[:12] + 1:
    row, col = np.nonzero(lab == i); x, y = g.x()[col], g.y()[row]
    hit = {(int(np.floor(a / SIDE)), int(np.floor(-b / SIDE))) for a, b in zip(x[::9], y[::9])} & squares
    print(f"{sizes[i] * 256 / 1e6:.2f} km2 at {x.mean():.0f},{y.mean():.0f} box {x.min():.0f}..{x.max():.0f} {y.min():.0f}..{y.max():.0f}", "squares", sorted(hit))
off = (fine - base)[np.isfinite(fine) & (base > 200)]; print("survey - Copernicus in the hills: median", np.median(off))
