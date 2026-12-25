"""beamviews.py: standpoints in the hall of the accelerator for the task inside."""
import pickle, sys
from pathlib import Path
import numpy as np
V = Path(__file__).parent; sys.path.insert(0, "C:/Users/enoke/Desktop/Program/GAME")
from worldgen.indoors import store, places_reactor as R
from worldgen.landmarks.nthu import rooms as mod
h = next(h for h in pickle.load(open(V / "houses.pkl", "rb"))[0] if h.name == "加速器館")
h.kind, h.spec = mod.USES["加速器館"][0], dict(mod.USES["加速器館"][1])
got = []
old = R.Hall.__init__
def spy(self, p): old(self, p); got.append(self)
R.Hall.__init__ = spy
print(store.build(h, V / "t.land")["lost"], file=sys.stderr)
g = got[0]; L, W = g.long, g.across; line = min(4.3, W * 0.33); c = min(19.3, L - 6.5)
print("L", L, "W", W, "high", g.p.high, "doors", g.p.doors, file=sys.stderr)
for name, eye, to in (("tank", (14.9, line + 3.4, 1.6), (8.5, line, 1.3)), ("photo", (13.3, line + 1.9, 1.55), (6.0, line - 0.5, 1.1)), ("desk", (10.3, line + 1.9, 1.6), (10.3, W, 1.2)), ("source", (4.8, line + 4.0, 1.6), (2.2, line + 0.6, 1.2)), ("target", (L - 1.2, W - 3.6, 1.6), (c - 0.6, line + 1.5, 1.1)), ("all", (L - 1.0, W - 1.0, 1.7), (6, 1, 1.5)), ("chamber", (c - 2.6, W - 3.4, 1.6), (c, W - 2, 1.0))):
    a, b = g.spot(*eye), g.spot(*to); d = b - a
    print(f"be_{name},{h.key},1,{a[0]:.2f},{a[1]:.2f},{a[2]:.2f},{np.degrees(np.arctan2(d[1], d[0])):.0f},{np.degrees(np.arctan2(d[2], np.hypot(*d[:2]))):.0f}", end=";")
print()
