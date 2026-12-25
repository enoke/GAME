import sys
sys.path.insert(0, "C:/Users/enoke/AppData/Local/Temp/claude/s/579422097956/scratchpad/onemap/root")
import numpy as np
from scipy import ndimage
from worldgen.region import Region
from worldgen.region.sources import use, wide_grid, _beside
from worldgen.sources import elevation, elevation_taiwan as et
r = Region.load("新竹"); use(r); g = wide_grid()
base = elevation.copernicus(r.frame, g); fine = et.read(r.frame, g)[0]; d = fine - base
x, y = np.meshgrid(g.x(), g.y()); box = (-13952, -1312, -26400, -12960)
for n, m in {"north": (y > box[3]) & (y < box[3] + 1000) & (x > box[0]) & (x < box[1]), "south": (y < box[2]) & (y > box[2] - 1000) & (x > box[0]) & (x < box[1]), "west": (x < box[0]) & (x > box[0] - 1000) & (y > box[2]) & (y < box[3]), "east": (x > box[1]) & (x < box[1] + 1000) & (y > box[2]) & (y < box[3])}.items():
    v = d[m]; print(n, "nan", np.isnan(v).mean().round(3), "5/25/50/75/95 %", np.nanpercentile(v, (5, 25, 50, 75, 95)).round(1), "mean", np.nanmean(v).round(1))
for k in range(0, 12):
    m = (y > box[3] + k * 200) & (y < box[3] + (k + 1) * 200) & (x > box[0]) & (x < box[1]); print(k * 200, np.nanmedian(d[m]).round(1), end="; ")
f = _beside(d); print("\nfill in the gap", [(px, py, round(float(f[tuple(int(round(float(v))) for v in g.index(px, py))]), 1)) for px, py in ((-8000, -13000), (-8164, -14336), (-7000, -16000), (-7000, -20000), (-12000, -20000), (-3000, -20000), (-7000, -25000))])
can = None
