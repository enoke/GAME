import sys, json
sys.path.insert(0, "C:/Users/enoke/Desktop/Program/GAME/tools")
import numpy as np, roadnet
from worldgen.region import Region, SIDE
r = Region.load("新竹")
ways = roadnet.ways(r)
for sq in ((2, 2), (-5, 6), (-3, 10)):
    print("==", sq, "x", sq[0] * SIDE, (sq[0] + 1) * SIDE, "y", -(sq[1] + 1) * SIDE, -sq[1] * SIDE)
    for w in ways:
        if w["type"] in roadnet.FOOT: continue
        p = np.asarray(w["points"], float)[:, :2]; m = (p[1:] + p[:-1]) / 2
        k = (np.floor(m[:, 0] / SIDE) == sq[0]) & (np.floor(-m[:, 1] / SIDE) == sq[1])
        if k.any(): print(w["type"], w["tags"], "segments", int(k.sum()), "of", len(m), "m", round(float(np.hypot(*(p[1:] - p[:-1])[k].T).sum())), "ends", np.round(p[0]).tolist(), np.round(p[-1]).tolist(), "in it", np.round(m[k][0]).tolist(), [round(float(v), 5) for v in r.frame.to_latlon(*m[k][0])])
