"""Thin layers in the walls and floors of whole storeys, after their places were rounded to 1/512 m."""
import pickle, sys
from pathlib import Path
import numpy as np
sys.path.insert(0, "C:/Users/enoke/Desktop/Program/GAME")
from worldgen.indoors import store, layers
from worldgen.landmarks.nthu import rooms as mod
V = Path(__file__).parent
hs = pickle.load(open(V / "houses.pkl", "rb"))[0]
from collections import Counter
for name in sys.argv[1:]:
    h = max((h for h in hs if name in (h.name, h.key)), key=lambda h: sum(v.shape.area for v in h.volumes))
    for key, label in [*mod.LABELS.items(), (name, name)]:
        if label == name and key in mod.USES:
            use = mod.USES[key]; h.kind, h.spec = (use, {}) if isinstance(use, str) else (use[0], dict(use[1])); break
    real, found = store.furnish, []
    def spy(storey, turn, style):
        r = real(storey, turn, style); found.append(storey); return r
    store.furnish = spy; store.build(h, V / "t.land"); store.furnish = real
    for s in found:
        parts = [(np.round(np.asarray(p[0]) * 512) / 512, *p[1:]) for p in s.sheet.parts]
        c = Counter()
        for low, f in layers.covered(layers.leaves(parts), 0.0035):
            c[(int(low["look"][3] * 32) if len(low["look"]) > 2 else "?", int(f["look"][3] * 32) if len(f["look"]) > 2 else "?", tuple(np.round(f["way"], 1)), round((f["out"] - low["out"]) * 1000, 1))] += f["flat"].area
        print(name, s.level.floor, [(k, round(v, 2)) for k, v in c.most_common(6)])
        for low, f in list(layers.covered(layers.leaves(parts), 0.0035))[:14]:
            common = low["flat"].intersection(f["flat"]); vl, vf = parts[low["part"]][0].reshape(-1, 3), parts[f["part"]][0].reshape(-1, 3)
            print("   ", int(low["look"][3] * 32), "->", int(f["look"][3] * 32), "common", [round(v, 3) for v in common.bounds], "low", vl.min(0).round(3), vl.max(0).round(3), "up", vf.min(0).round(3), vf.max(0).round(3))
