"""cross.py HOUSE STOREY: what stands in the corridor of a storey, biggest first."""
import sys, pickle
from pathlib import Path
sys.path.insert(0, "C:/Users/enoke/Desktop/Program/GAME"); V = Path(__file__).parent
from worldgen.indoors import store, pieces
from worldgen.landmarks.nthu import rooms as mod
name, floor = sys.argv[1], sys.argv[2]
h = max((h for h in pickle.load(open(V / "houses.pkl", "rb"))[0] if h.name == name), key=lambda h: sum(v.shape.area for v in h.volumes))
for key, label in [*mod.LABELS.items(), (name, name)]:
    if label == name and key in mod.USES:
        use = mod.USES[key]; h.kind, h.spec = (use, {}) if isinstance(use, str) else (use[0], dict(use[1])); break
real = store.furnish
def spy(storey, turn, style):
    items = real(storey, turn, style)
    if str(storey.level.floor) == floor:
        c = [r.shape for r in storey.level.rooms if r.group == "corridor"]
        from shapely.geometry import Point
        for it in items:
            if any(s.contains(Point(it[1], it[2])) for s in c): print(it)
    return items
store.furnish = spy
print(store.build(h, V / "x.land")["lost"])
