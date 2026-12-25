"""views.py HOUSE [KIND[:N]...]: standpoints for the task inside, one from the door of N rooms of every kind (all kinds without a list)."""
import pickle, sys
import numpy as np
from houses import HERE, ROOT
from worldgen.indoors.plan import lay_out
from worldgen.landmarks.nthu import rooms

def find(name):
    houses, _, _ = pickle.load(open(HERE / "houses.pkl", "rb"))
    house = max((h for h in houses if name in (h.name, h.key)), key=lambda h: sum(v.shape.area for v in h.volumes))
    for n, use in rooms.USES.items():
        if rooms.LABELS.get(n, n) == house.name and not isinstance(use, str):
            house.kind = use[0]; house.spec = {**house.spec, **use[1]}
    lay_out(house)
    return house

def spots(house, wanted):
    seen, result = {}, []
    for level in house.levels:
        for i, room in enumerate(level.rooms):
            if room.group not in ("room", "hall", "toilet", "corridor"):
                continue
            n = seen.get(room.kind, 0)
            if n >= wanted.get(room.kind, 0 if wanted else 1):
                continue
            ways = [w for w in level.ways if i in w.rooms]
            c = np.array(room.shape.representative_point().coords[0])
            if ways:
                w = ways[0]
                across = np.array([-w.along[1], w.along[0]])
                across = across if (c - w.place) @ across > 0 else -across
                eye = w.place + across * 0.75
                b = np.asarray(room.shape.exterior.coords)[:, :2]
                far = b[np.argmax(np.hypot(*(b - eye).T) * ((b - eye) @ across > 0.5))]
                look = far - eye
                u = look / np.hypot(*look) * 0.6 + across * 0.4
            else:
                eye, u = c, np.array([1.0, 0.0])
            seen[room.kind] = n + 1
            result.append(f"{house.key[:4]}_{room.kind}{n},{house.key},{level.floor},{eye[0]:.2f},{eye[1]:.2f},1.6,{np.degrees(np.arctan2(u[1], u[0])):.0f},-8")
    return result

if __name__ == "__main__":
    wanted = {}
    for a in sys.argv[2:]:
        k, _, n = a.partition(":")
        wanted[k] = int(n or 1)
    print(";".join(spots(find(sys.argv[1]), wanted)))
