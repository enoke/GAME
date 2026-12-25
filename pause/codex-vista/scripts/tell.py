"""tell.py HOUSE KINDS...: how many of these pieces a house has, storey by storey."""
import sys, pickle
from collections import Counter
from pathlib import Path
sys.path.insert(0, "C:/Users/enoke/Desktop/Program/GAME")
from worldgen.indoors import store
from worldgen.landmarks.nthu import rooms as mod
V = Path("C:/Users/enoke/AppData/Local/Temp/claude/s/579422097956/scratchpad/photo/vista"); made = {}
real = store.furnish
def spy(storey, turn, style):
    items = real(storey, turn, style); made[storey.level.floor] = (storey, items); return items
store.furnish = spy
name, *kinds = sys.argv[1:]
h = max((h for h in pickle.load(open(V / "houses.pkl", "rb"))[0] if h.name == name), key=lambda h: sum(v.shape.area for v in h.volumes))
h.kind, h.spec = mod.USES[name][0], dict(mod.USES[name][1])
print("lost", store.build(h, V / "t.land")["lost"])
for k, (storey, items) in made.items():
    c = Counter(i[0] for i in items); print(k, "ceilings", sorted({round(x, 2) for x in storey.high})[:6], "doors", Counter(l[5] for l in storey.leaves), {n: c[n] for n in kinds})
