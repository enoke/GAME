"""kinds.py: how often each kind of room comes in the named houses of 清大, and how large they are."""
import collections, pickle, sys, time
sys.path.insert(0, "."); 
from worldgen.indoors.plan import lay_out
from worldgen.landmarks.nthu import rooms
houses, a, o = pickle.load(open(sys.argv[1], "rb"))
n, area = collections.Counter(), collections.Counter()
t = time.time()
for h in houses:
    use = next((u for name, u in rooms.USES.items() if rooms.LABELS.get(name, name) == h.name and not isinstance(u, str)), None)
    if use is None: continue
    h.kind = use[0]; h.spec = {**h.spec, **use[1]}
    try: lay_out(h)
    except Exception as e: print("failed", h.name, repr(e)); continue
    for lv in h.levels:
        for r in lv.rooms: n[r.kind] += 1; area[r.kind] += r.shape.area
    if time.time() - t > 80: print("stopped at", h.name); break
print("  ".join(f"{k} {c}x{area[k]/c:.0f}" for k, c in n.most_common()))
