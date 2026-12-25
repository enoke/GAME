"""bare.py SECONDS START : how much of each room is furnished, and how large the largest bare place is."""
import pickle, sys, time
from collections import defaultdict, Counter
from pathlib import Path
sys.path.insert(0, __import__("os").environ.get("AT", "C:/Users/enoke/Desktop/Program/GAME"))
import numpy as np
from shapely import contains_xy
from shapely.ops import unary_union
from scipy.ndimage import distance_transform_edt
from worldgen.indoors import furnish as F, store, fabric
from worldgen.indoors.furnish import furnish, style_of
from worldgen.indoors.store import lay_out, _seed
from worldgen.landmarks.nthu import rooms as mod
V = Path(__file__).parent
houses = [h for h in pickle.load(open(V/"houses.pkl","rb"))[0] if h.name and h.kind not in ("shed","house","booth","guard","parking")]
names = sorted({h.name for h in houses} - {"辦公室","研究室"})
names = sys.argv[4].split() if len(sys.argv) > 4 else names[int(sys.argv[2])::int(sys.argv[3])]
rows, t0 = [], time.time()
class Seen(F.Place):
    pass
made = []
old = F.Place.__init__
def init(self, *a, **k):
    old(self, *a, **k); made.append(self)
F.Place.__init__ = init
for name in names:
    if not any(h.name == name for h in houses): print("no house", name); continue
    if time.time() - t0 > float(sys.argv[1]): print("stopped before", name); break
    h = max((h for h in houses if h.name == name), key=lambda h: sum(v.shape.area for v in h.volumes))
    for key, label in [*mod.LABELS.items(), (name, name)]:
        if label == name and key in mod.USES:
            use = mod.USES[key]; h.kind, h.spec = (use, {}) if isinstance(use, str) else (use[0], dict(use[1])); break
    try:
        lay_out(h)
        windows, style = fabric.Windows(h), {**style_of(h, _seed(h.key, "style")), **h.spec.get("style", {})}
        seen = set()
        for level in h.levels[:3]:
            mark = store._signature(h, level, windows)
            if mark in seen: continue
            seen.add(mark); made.clear()
            st = fabric.Storey(h, level, windows, style)
            furnish(st, _seed(h.key, mark.hex()), style)
            by = defaultdict(list)
            for p in made: by[p.room.number or id(p.room)].append(p)
            for ps in by.values():
                room = ps[0].room
                for p in ps:
                    x0,y0,x1,y1 = p.shape.bounds; s = 0.15
                    gx,gy = np.meshgrid(np.arange(x0,x1,s),np.arange(y0,y1,s),indexing="ij")
                    free = contains_xy(p.shape,gx,gy); area = free.sum()
                    if area < 20: continue
                    for item, b, tall in p.items:
                        if b is None or not item: continue
                        i,j,k,m = (max(0,int((v)/s)) for v in (b[0]-x0,b[1]-y0,b[2]-x0,b[3]-y0)); free[i:k+1,j:m+1]=False
                    d = distance_transform_edt(np.pad(free,1))*s
                    rows.append((room.kind, name, level.floor, room.number, room.label, area*s*s, 1-free.sum()/area, d.max(), len({i[0][0] for i in p.items if i[0]}), room.group))
    except Exception as e:
        import traceback; print(name, "ERROR", traceback.format_exc()[-500:])
pickle.dump(rows, open(V/f"{sys.argv[5] if len(sys.argv) > 5 else chr(98)+chr(97)+chr(114)+chr(101)}_{sys.argv[2]}.pkl","wb"))
