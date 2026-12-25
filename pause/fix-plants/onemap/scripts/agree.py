"""agree.py C,R C,R ...: the ground of squares after every step of shape(), compared in the overlap of neighbours"""
import sys, time, os; sys.path.insert(0, os.environ.get("ROOT_COPY", "C:/Users/enoke/Desktop/Program/GAME"))
import numpy as np
from scipy import ndimage
from worldgen.region import Region, SIDE, SPACING, CELLS, MARGIN, sources
from worldgen.region.square import Builder, RESOLUTION
from worldgen.region.sources import heights
from worldgen.compose import terrain, ground, water
from worldgen.sources import landcover
b = Builder(Region.load("新竹")); keys = [tuple(map(int, a.split(","))) for a in sys.argv[1:]]; S = {}
for key in keys:
    t = time.time(); stages = {}
    import worldgen.region.square as Q
    keep = lambda name, f: (lambda *a, **k: (lambda r: (stages.__setitem__(name, np.array(r[0] if isinstance(r, tuple) else r)), r)[1])(f(*a, **k)))
    old = (Q.heights, terrain.roughen, water.apply, b._heads, terrain.lay_paths, terrain.level_sites, ground.bareness)
    Q.heights = keep("0 raw", old[0]); terrain.roughen = keep("1 rough", old[1]); water.apply = keep("2 water", old[2]); b._heads = keep("3 heads", old[3]); terrain.lay_paths = keep("4 paths", old[4]); terrain.level_sites = keep("5 sites", old[5]); ground.bareness = keep("0b bare", old[6])
    land = b.shape(*key, log=lambda m: None)
    Q.heights, terrain.roughen, water.apply, b._heads, terrain.lay_paths, terrain.level_sites, ground.bareness = old
    del b._heads
    stages["6 near"] = land["near"]; stages["7 wet"] = land["wet"].astype(np.float32); stages["7 level"] = np.where(land["wet"], land["level"], 0); S[key] = {k: np.asarray(v, np.float32) for k, v in stages.items()}; print(key, f"{time.time()-t:.0f} s", list(stages), flush=True)
N = CELLS + 2 * MARGIN
for a in keys:
    for d, axis in (((1, 0), 1), ((0, 1), 0)):
        c = (a[0] + d[0], a[1] + d[1])
        if c not in S: continue
        print(a, "|", c)
        for name in sorted(set(S[a]) & set(S[c])):
            x, y = S[a][name], S[c][name]; w = 2 * MARGIN
            u = x[:, -w:] if axis == 1 else x[-w:, :]; v = y[:, :w] if axis == 1 else y[:w, :]
            m = np.abs(u - v)  # overlap, its middle is the border
            mid = m[MARGIN:-MARGIN, MARGIN-2:MARGIN+2] if axis == 1 else m[MARGIN-2:MARGIN+2, MARGIN:-MARGIN]
            i = np.unravel_index(int(mid.argmax()), mid.shape)
            along = i[0] if axis == 1 else i[1]
            place = (c[0] * SIDE, -(a[1] * SIDE + along * SPACING)) if axis == 1 else (a[0] * SIDE + along * SPACING, -(c[1] * SIDE))
            prof = [float((m.mean(0) if axis == 1 else m.mean(1))[k:k + 32].mean()) for k in range(0, w, 32)]
            print(f"  {name:9s} at border: mean {mid.mean():.4f} above 5 cm {np.mean(mid > .05):.2%} max {mid.max():.3f} at {place}   across the overlap", " ".join(f"{p:.3f}" for p in prof))
