"""museumviews.py HOUSE...: from every hall some places from where much of it is seen."""
import pickle, sys
from pathlib import Path
import numpy as np
from shapely.geometry import Point, LineString, box
V = Path(__file__).parent; sys.path.insert(0, "C:/Users/enoke/Desktop/Program/GAME")
from worldgen.indoors import store, furnish as F
from worldgen.landmarks.nthu import rooms as mod
made = {}
real = store.furnish
def spy(storey, turn, style):
    items = real(storey, turn, style); made[storey.level.index] = (storey, items); return items
store.furnish = spy
for name in sys.argv[1:]:
    h = max((h for h in pickle.load(open(V / "houses.pkl", "rb"))[0] if h.name == name), key=lambda h: sum(v.shape.area for v in h.volumes))
    h.kind, h.spec = mod.USES[name][0], dict(mod.USES[name][1])
    made.clear(); store.build(h, V / "t.land")
    for k, (storey, items) in made.items():
        level = h.levels[k] if h.levels[0].index == 0 else next(l for l in h.levels if l.index == k)
        for i, room in enumerate(level.rooms):
            if room.kind != "exhibition": continue
            shape = storey.inner[i]; stands = [(it[1], it[2]) for it in items if it[0] in F.PIECES and F.PIECES[it[0]].tall > 1.4 and it[3] < 0.5]
            solid = [Point(q).buffer(0.9) for q in stands]
            x0, y0, x1, y1 = shape.bounds; spots = []
            for x in np.arange(x0 + 1, x1, 1.6):
                for y in np.arange(y0 + 1, y1, 1.6):
                    q = Point(x, y)
                    if not shape.buffer(-0.9).contains(q) or any(s.contains(q) for s in solid): continue
                    for a in range(0, 360, 30):
                        d = np.array([np.cos(np.radians(a)), np.sin(np.radians(a))])
                        see = [it for it in items if it[3] < 1 and 1.6 < (np.array(it[1:3]) - (x, y)) @ d < 9 and abs(np.cross(d, np.array(it[1:3]) - (x, y))) < 0.7 * ((np.array(it[1:3]) - (x, y)) @ d)]
                        far = shape.intersection(LineString([(x, y), tuple(np.array([x, y]) + d * 30)])).length
                        spots.append((len({it[0] for it in see}) + 0.25 * len(see) + min(far, 12) * 0.4, x, y, a))
            spots.sort(reverse=True); taken = []
            for s, x, y, a in spots:
                if all(np.hypot(x - q[0], y - q[1]) > 6 for q in taken):
                    taken.append((x, y))
                    print(f"{h.key[:4]}_{level.floor}hall{len(taken)},{h.key},{level.floor},{x:.2f},{y:.2f},1.6,{a},-3", end=";")
                if len(taken) == (5 if len(made) == 1 else 3): break
