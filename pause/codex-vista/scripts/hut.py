import sys, traceback
sys.path[:0] = ["C:/Users/enoke/Desktop/Program/GAME", "C:/Users/enoke/Desktop/Program/GAME/tests"]
from pathlib import Path
import test_indoors as T
from worldgen.indoors import furnish as F, store
old = F.fit; F.fit = lambda p, kind: (print("  ", kind, round(p.wide, 2), round(p.deep, 2), "windows", len(p.windows)), old(p, kind))[1]
for ring, storeys, kind in (([(0, 0), (6, 0), (6, 4.4), (0, 4.4)], 2, "shed"), ([(0, 0), (15, 0), (7, 8.5), (0, 8.5)], 5, "clubs"), ([(0, 0), (9.3, 0), (9.3, 8), (0, 8)], 2, "clubs")):
    try:
        e = store.build(T.house(ring, storeys, kind, door=((3.0, 0.0), 180)), Path(V := __file__).parent / "t.land"); print(kind, e["rooms"], "lost", e["lost"])
    except Exception: traceback.print_exc()
