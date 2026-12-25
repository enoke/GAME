import sys, time
sys.path.insert(0, "C:/Users/enoke/Desktop/Program/GAME")
import worldgen.indoors.furnish
from worldgen.indoors.pieces import PIECES
from worldgen.indoors import layers
t = time.time(); most = {}
for name, p in PIECES.items():
    a = len(list(layers.covered(layers.leaves(p.parts), 0.0029)))
    parts = layers.apart(p.parts)
    left = list(layers.covered(layers.leaves(parts), 0.0029))
    import numpy as np
    way = max((np.abs(np.asarray(q[0]) - np.asarray(o[0]).reshape(-1, 3)).max() for q, o in zip(parts, p.parts)), default=0)
    if a or left: print(name, a, "->", len(left), f"{way * 1000:.1f} mm", [(tuple(np.round(l["way"], 2)), round((f["out"] - l["out"]) * 1000, 2)) for l, f in left[:3]])
print(f"{time.time() - t:.0f} s")
