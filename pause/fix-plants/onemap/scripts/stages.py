"""stages.py C,R|C,R: at which step does the ground of two neighbours part?"""
import sys
sys.path.insert(0, "C:/Users/enoke/AppData/Local/Temp/claude/s/579422097956/scratchpad/onemap/root")
import numpy as np
from worldgen.compose import ground, terrain, water
from worldgen.region import CELLS, MARGIN, SIDE, SPACING, Region, square as S
from worldgen.region.sources import heights
from worldgen.sources import landcover
b = S.Builder(Region.load("新竹"))
one, two = (tuple(map(int, s.split(","))) for s in sys.argv[1].split("|"))
def steps(c, r):
    frame, grid = b.region.square(c, r); out = {}
    raw, sea = heights(frame, grid); out["raw"] = raw
    near = terrain.roughen(raw, grid, S.RESOLUTION, ground.bareness(landcover.reflectance(frame, grid))); out["rough"] = near
    local = water.Local(b.plan["water"], grid)
    near, level, wet = water.apply(local, near, grid, sea); out["water"] = near; out["level"] = np.where(wet, level, 0)
    near = b._heads(near, grid); out["heads"] = near
    out["paths"] = terrain.lay_paths(near, grid, b.features(frame, grid.half, b.famous(c, r), lambda t: None), wet)
    return out
p, q = steps(*one), steps(*two); a, e = MARGIN, MARGIN + CELLS
for k in p:
    if two[0] == one[0] + 1: l, m = p[k][a:e, e - 180:e + 180], q[k][a:e, a - 180:a + 180]
    else: l, m = p[k][e - 180:e + 180, a:e].T, q[k][a - 180:a + 180, a:e].T
    off = np.abs(l.astype(float) - m); line = off[:, 178:182].max(1); w = np.argwhere(off > 0.05)
    print(k, "at the border", round(line.max(), 3), "cells", int((line > .05).sum()), "| in the whole strip", len(w), "cells, along", (w[:, 0].min(), w[:, 0].max()) if len(w) else "", "across", (w[:, 1].min() - 180, w[:, 1].max() - 180) if len(w) else "", "bias", round(float((l - m)[off > .05].mean()), 2) if len(w) else "")
