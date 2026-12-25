"""hallviews.py: standpoints in the hall of the reactor for the task inside."""
import pickle, sys
from pathlib import Path
import numpy as np
V = Path(__file__).parent; sys.path.insert(0, "C:/Users/enoke/Desktop/Program/GAME")
from worldgen.indoors import furnish as F, store, places_reactor as R
from worldgen.landmarks.nthu import rooms as mod
h = next(h for h in pickle.load(open(V / "houses.pkl", "rb"))[0] if h.name == "原子爐")
h.kind, h.spec = mod.USES["原子爐"][0], dict(mod.USES["原子爐"][1])
got = []
old = R.Hall.__init__
def spy(self, p): old(self, p); got.append(self)
R.Hall.__init__ = spy
print(store.build(h, V / "t.land")["lost"], file=sys.stderr)
g = got[0]; L, W = g.long, g.across; S, t = L - 20.5, W / 2 - 0.9
print("L", L, "W", W, "S", S, "t", t, "high", g.p.high, file=sys.stderr)
for name, eye, to in (("floor", (S - 8.5, t + 8.0, 1.6), (S + 6, t, 6.0)), ("photo", (S - 7.5, W - 1.0, 10.6), (S + 9, t - 1, 7.2)), ("pool", (L - 2.6, t - 0.6, 8.9), (S + 7.2, t, 6.6)), ("glow", (S + 10.2, t + 3.3, 8.8), (S + 7.6, t - 0.2, 4.5)),
                      ("bridge", (S + 8.2, t + 1.9, 9.97), (S + 5.0, t - 3, 7.0)), ("deck", (S + 8.3, t - 2.4, 9.97), (S + 12.5, t + 0.6, 6.0)), ("stair", (L - 0.9, t + 7.6, 1.6), (S + 9, t + 5, 5.0)), ("flank", (S - 2.0, t - 8.0, 1.6), (S + 9, t - 6.4, 2.0)),
                      ("lids", (S - 4.8, t - 0.9, 1.6), (S + 3, t + 2.4, 1.8)), ("above", (S + 1.4, t - 0.4, 8.8), (S + 9, t + 0.6, 8.6))):
    a, b = g.spot(*eye), g.spot(*to); d = b - a
    print(f"th_{name},{h.key},1,{a[0]:.2f},{a[1]:.2f},{a[2]:.2f},{np.degrees(np.arctan2(d[1], d[0])):.0f},{np.degrees(np.arctan2(d[2], np.hypot(*d[:2]))):.0f}", end=";")
print()
