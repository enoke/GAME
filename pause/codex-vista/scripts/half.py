"""half.py HOUSE...: private rooms of which the furnished rectangle is less than half."""
import sys, pickle
from pathlib import Path
sys.path.insert(0, "C:/Users/enoke/Desktop/Program/GAME"); V = Path(__file__).parent
from worldgen.indoors import store, furnish as F
from worldgen.landmarks.nthu import rooms as mod
real = F.fit; n = [0]
def spy(p, kind):
    n[0] += 1
    if p.room.group == "room" and not p.part:
        q = p.spaces[0]; a = (q[2]-q[0])*(q[3]-q[1])
        if a < 0.55 * p.shape.area and p.shape.area > 12: print(f"  {p.room.number} {p.room.kind} {p.shape.area:.0f} m2, rectangle {q[2]-q[0]:.1f} x {q[3]-q[1]:.1f}, pieces {sum(t[1] is not None for t in p.items)}")
    return real(p, kind)
F.fit = spy
for name in sys.argv[1:]:
    h = max((h for h in pickle.load(open(V / "houses.pkl", "rb"))[0] if h.name == name), key=lambda h: sum(v.shape.area for v in h.volumes))
    for key, label in [*mod.LABELS.items(), (name, name)]:
        if label == name and key in mod.USES:
            use = mod.USES[key]; h.kind, h.spec = (use, {}) if isinstance(use, str) else (use[0], dict(use[1])); break
    print(name, flush=True); print("lost", store.build(h, V / "h.land")["lost"])
