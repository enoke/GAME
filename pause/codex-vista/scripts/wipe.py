"""wipe.py HOUSE…: rooms from which connect() takes away more than a quarter of the furniture."""
import sys, pickle
from pathlib import Path
sys.path.insert(0, "C:/Users/enoke/Desktop/Program/GAME"); V = Path(__file__).parent
import numpy as np
from worldgen.indoors import store, furnish as F
from worldgen.landmarks.nthu import rooms as mod
real = F.Place.connect
def spy(p):
    a = sum(t[1] is not None for t in p.items); real(p); b = sum(t[1] is not None for t in p.items)
    if a - b > max(2, a / 5): print(f"  {p.room.number} {p.room.kind} {p.shape.area:.0f} m2 {p.wide:.1f} x {p.deep:.1f}: {a} -> {b}; doors", [np.round(d[0], 1).tolist() for d in p.doors], "x", round(p.x0, 1), "y", round(p.y0, 1))
F.Place.connect = spy
for name in sys.argv[1:]:
    h = max((h for h in pickle.load(open(V / "houses.pkl", "rb"))[0] if h.name == name), key=lambda h: sum(v.shape.area for v in h.volumes))
    for key, label in [*mod.LABELS.items(), (name, name)]:
        if label == name and key in mod.USES:
            use = mod.USES[key]; h.kind, h.spec = (use, {}) if isinstance(use, str) else (use[0], dict(use[1])); break
    print(name, flush=True); store.build(h, V / "w.land")
