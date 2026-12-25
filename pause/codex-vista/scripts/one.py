"""one.py NAME: build one house in this process, to see where it breaks and how long the parts take."""
import cProfile, pstats, sys, time
from pathlib import Path
from views import find
from worldgen.indoors import store
import views
house = None
def load(name):
    import pickle
    from houses import HERE
    from worldgen.landmarks.nthu import rooms
    houses, _, _ = pickle.load(open(HERE / "houses.pkl", "rb"))
    h = max((h for h in houses if name in (h.name, h.key)), key=lambda h: sum(v.shape.area for v in h.volumes))
    for n, use in rooms.USES.items():
        if rooms.LABELS.get(n, n) == h.name and not isinstance(use, str):
            h.kind = use[0]; h.spec = {**(h.spec or {}), **use[1]}
    return h
h = load(sys.argv[1])
t = time.time()
pr = cProfile.Profile()
if len(sys.argv) > 2: pr.enable()
e = store.build(h, Path(__file__).parent / "one.land")
pr.disable()
print(e["name"], e["storeys"], e["rooms"], e["bytes"] // 1000, "kB", "lost", e["lost"], f"{time.time() - t:.1f} s")
if len(sys.argv) > 2: pstats.Stats(pr).sort_stats("cumtime").print_stats(45)
