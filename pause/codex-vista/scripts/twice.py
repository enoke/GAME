"""twice.py NAMES: prints that hang twice in one room."""
import pickle, sys
from collections import Counter, defaultdict
from pathlib import Path
sys.path.insert(0, "C:/Users/enoke/Desktop/Program/GAME")
from worldgen.indoors import furnish as F, store, fabric, prints
from worldgen.indoors.store import lay_out, _seed
from worldgen.landmarks.nthu import rooms as mod
V = Path(__file__).parent
houses = pickle.load(open(V / "houses.pkl", "rb"))[0]
made, old = [], F.Place.__init__
def init(self, *a, **k):
    old(self, *a, **k); made.append(self)
F.Place.__init__ = init
total, bad = 0, Counter()
for name in sys.argv[1:]:
    h = max((h for h in houses if h.name == name), key=lambda h: sum(v.shape.area for v in h.volumes))
    for key, label in [*mod.LABELS.items(), (name, name)]:
        if label == name and key in mod.USES:
            use = mod.USES[key]; h.kind, h.spec = (use, {}) if isinstance(use, str) else (use[0], dict(use[1])); break
    lay_out(h)
    windows, style = fabric.Windows(h), {**F.style_of(h, _seed(h.key, "style")), **h.spec.get("style", {})}
    for level in h.levels:
        made.clear()
        F.furnish(fabric.Storey(h, level, windows, style), _seed(h.key, store._signature(h, level, windows).hex()), style)
        by = defaultdict(Counter)
        for p in made:
            for item, *_ in p.items:
                if item and item[10] == prints.MARK and F.PIECES[item[0]].shows in ("poster", "art", "tall", "chart", "words"):
                    by[p.room.number or id(p.room)][item[0], F.PIECES[item[0]].shows, item[8:10]] += 1
        for number, c in by.items():
            total += sum(c.values())
            for (piece, shows, _), n in c.items():
                if n > 1: bad[name, level.floor, number, piece] += n - 1
print(total, "prints,", sum(bad.values()), "repeated in one room"); print(bad.most_common(25))
