"""bare2.py CAMPUS SECONDS : how much of each room is furnished in all houses of a campus, with the wishes of today."""
import pickle, sys, time, traceback
from collections import defaultdict
from pathlib import Path
sys.path.insert(0, "C:/Users/enoke/Desktop/Program/GAME")
import importlib
import numpy as np
from shapely import contains_xy
from scipy.ndimage import distance_transform_edt
from worldgen.indoors import furnish as F, store, fabric
from worldgen.indoors.furnish import furnish, style_of
from worldgen.indoors.store import lay_out, _seed
V = Path(__file__).parent; campus = sys.argv[1]
mod = importlib.import_module(f"worldgen.landmarks.{campus}.rooms")
houses = pickle.load(open(V.parent.parent / f"indoors/houses_{campus}.pkl", "rb"))
rows, t0, made, old = [], time.time(), [], F.Place.__init__
def init(self, *a, **k):
    old(self, *a, **k); made.append(self)
F.Place.__init__ = init
houses.sort(key=lambda h: h.key[::-1])
for n, h in enumerate(houses):
    if h.name in mod.DORMITORIES: continue
    if time.time() - t0 > float(sys.argv[2]): print("stopped at", n, "of", len(houses)); break
    for key, label in [*mod.LABELS.items(), (h.name, h.name)]:
        if label == h.name and key in mod.USES:
            use = mod.USES[key]; h.kind, h.spec = (use, {}) if isinstance(use, str) else (use[0], dict(use[1])); break
    try:
        lay_out(h)
        windows, style = fabric.Windows(h), {**style_of(h, _seed(h.key, "style")), **h.spec.get("style", {})}
        seen = set()
        for level in h.levels:
            mark = store._signature(h, level, windows)
            if mark in seen: continue
            seen.add(mark); made.clear()
            furnish(fabric.Storey(h, level, windows, style), _seed(h.key, mark.hex()), style)
            by = defaultdict(list)
            for p in made: by[id(p.room)].append(p)
            for room in level.rooms:
                if room.group not in ("room", "hall", "toilet"): continue
                ps = by.get(id(room), [])
                x0, y0, x1, y1 = room.shape.bounds; s = 0.15
                gx, gy = np.meshgrid(np.arange(x0, x1, s), np.arange(y0, y1, s), indexing="ij")
                free = contains_xy(room.shape, gx, gy); area = free.sum(); kinds = set()
                if area < 60: continue
                for p in ps:
                    for item, b, tall in p.items:
                        if b is None or not item: continue
                        i, j, k, m = (max(0, int(v / s)) for v in (b[0] - x0, b[1] - y0, b[2] - x0, b[3] - y0)); free[i:k + 1, j:m + 1] = False; kinds.add(item[0][0])
                d = distance_transform_edt(np.pad(free, 1)) * s
                box = room.shape.minimum_rotated_rectangle.exterior.coords; a, b = (np.hypot(box[q][0] - box[q + 1][0], box[q][1] - box[q + 1][1]) for q in (0, 1))
                rows.append((room.kind, h.name, level.floor, room.number, room.label, area * s * s, 1 - free.sum() / area, float(d.max()), len(kinds), room.group, min(a, b), max(a, b), h.key))
    except Exception:
        print(h.name, "ERROR", traceback.format_exc()[-400:])
pickle.dump(rows, open(V / f"bare2_{campus}.pkl", "wb")); print(len(rows), "rooms", f"{time.time() - t0:.0f} s")
