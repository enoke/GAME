"""panes.py HOUSE...: tall pieces that stand before a window, with the rule of now and with the narrow one of before."""
import sys, pickle
from collections import Counter
from pathlib import Path
sys.path.insert(0, "C:/Users/enoke/Desktop/Program/GAME")
from worldgen.indoors import furnish as F, store
from worldgen.landmarks.nthu import rooms as mod
V = Path(__file__).parent
found = []; old = F.fit
F.fit = lambda p, kind: (found.append((p, kind)), old(p, kind))[1]
real = F.Place.__init__
for name in sys.argv[1:]:
    for narrow in (True, False):
        def init(self, *a, **k):
            real(self, *a, **k)
            if narrow: self.windows = [(min(a[0], b[0]) - .02, min(a[1], b[1]) - .02, max(a[0], b[0]) + .02, max(a[1], b[1]) + .02) for a, b in self.lit]
        F.Place.__init__ = init
        h = max((h for h in pickle.load(open(V / "houses.pkl", "rb"))[0] if h.name == name), key=lambda h: sum(v.shape.area for v in h.volumes))
        for key, label in [*mod.LABELS.items(), (name, name)]:
            if label == name and key in mod.USES:
                use = mod.USES[key]; h.kind, h.spec = (use, {}) if isinstance(use, str) else (use[0], dict(use[1])); break
        found.clear(); lost = store.build(h, V / "t.land")["lost"]
        bad, every = Counter(), 0
        for p, kind in found:
            for item, ring, tall in p.items:
                every += 1
                if ring is None or tall <= 1.25 or item[0].startswith(("loft", "cubicle", "shower")): continue
                for a, b in p.lit:
                    dx, dy = (0, .24) if abs(b[0] - a[0]) > abs(b[1] - a[1]) else (.24, 0)
                    if ring[0] < max(a[0], b[0]) + dx and ring[2] > min(a[0], b[0]) - dx and ring[1] < max(a[1], b[1]) + dy and ring[3] > min(a[1], b[1]) - dy: bad[item[0]] += 1; break
        print(name, "before" if narrow else "now", "lost", lost, "pieces", every, "before windows", sum(bad.values()), bad.most_common(6), flush=True)
