"""room.py HOUSE KIND N : the shape of a room, its rectangle and what stands in it, as text."""
import sys, numpy as np
from views import find
from worldgen.indoors import fabric, furnish
h = find(sys.argv[1]); kind, n = sys.argv[2], int(sys.argv[3])
seen = 0
for level in h.levels:
    for i, r in enumerate(level.rooms):
        if r.kind == kind:
            if seen == n:
                print(level.floor, r.label, r.theme, "area", round(r.shape.area, 1), "outline", np.round(np.array(r.shape.exterior.coords), 1).tolist())
                st = fabric.Storey(h, level)
                p = furnish.Place(st, i, np.random.default_rng(1), furnish.style_of(h, np.random.default_rng(1)))
                print("wide", round(p.wide, 1), "deep", round(p.deep, 1), "spaces", np.round(p.spaces, 1).tolist(), "doors", [np.round(d[0], 1).tolist() for d in p.doors], "own outline", np.round(np.array(p.shape.exterior.coords), 1).tolist())
                getattr(furnish, kind)(p); a = [x[0][0] for x in p.items]; p.connect(); b = [x[0][0] for x in p.items if x[0]]
                print(len(a), len(b), {k: b.count(k) for k in set(b)})
            seen += 1
