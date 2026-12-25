"""stand.py WHICH HOUSE [KIND[:N]...]: standpoints for the task inside, from the corner of a furnished room from which one sees most of it."""
import pickle, sys
from pathlib import Path
import numpy as np
from shapely.geometry import LineString, Point, box
from shapely.ops import unary_union
V = Path(__file__).parent
sys.path.insert(0, "C:/Users/enoke/Desktop/Program/GAME")
from worldgen.indoors import furnish as F, store
which, name, *kinds = sys.argv[1:]
wanted = {k.partition(":")[0]: int(k.partition(":")[2] or 1) for k in kinds}
mod = __import__(f"worldgen.landmarks.{which}.rooms", fromlist=["USES"])
file = V / ("houses.pkl" if which == "nthu" else "houses_nycu.pkl")
h = max((h for h in pickle.load(open(file, "rb"))[0] if name in (h.name, h.key)), key=lambda h: sum(v.shape.area for v in h.volumes))
for key, label in [*getattr(mod, "LABELS", {}).items(), (name, name)]:
    if label == name and key in mod.USES:
        use = mod.USES[key]
        h.kind, h.spec = (use, {}) if isinstance(use, str) else (use[0], dict(use[1]))
        break
found = []
old = F.fit
F.fit = lambda p, kind: (found.append((p, kind)), old(p, kind))[1]
print(store.build(h, V / "t.land")["lost"], file=sys.stderr)
seen = {}
for p, kind in found:
    if kind in ("stairs", "lift") or (wanted and seen.get(kind, 0) >= wanted.get(kind, 0)) or (not wanted and seen.get(kind, 0) >= 1):
        continue
    solid = [box(*r) for _, r, tall in p.items if r is not None and tall > 0.3]
    high = unary_union([box(*r) for _, r, tall in p.items if r is not None and tall > 1.5]) if solid else Point(9e9, 9e9)
    solid = unary_union(solid) if solid else Point(9e9, 9e9)
    best = None
    x0, y0, x1, y1 = p.shape.bounds
    n = 60
    for _ in range(400):
        q = np.array([np.random.uniform(x0, x1), np.random.uniform(y0, y1)])
        c = Point(q)
        if not p.shape.buffer(-0.45).contains(c) or solid.distance(c) < 0.45:
            continue
        for a in np.arange(0, 360, 30):
            t = np.radians(a)
            if (high.distance(Point(q + 1.6 * np.array([np.cos(t), np.sin(t)]))) < 0.5) or not p.shape.contains(Point(q + 1.6 * np.array([np.cos(t), np.sin(t)]))):
                continue
            mid = np.array([[(r[0] + r[2]) / 2, (r[1] + r[3]) / 2] for _, r, tall in p.items if r is not None]).reshape(-1, 2) - q
            d, turn = np.hypot(*mid.T), np.abs((np.degrees(np.arctan2(mid[:, 1], mid[:, 0])) - a + 180) % 360 - 180)
            total = float(np.sum((turn < 36) * (d > 1.3) * np.exp(-d / 9))) + np.random.uniform(0, 0.3)
            if best is None or total > best[0]:
                best = (total, q, a)
    if best is None:
        continue
    seen[kind] = seen.get(kind, 0) + 1
    w = p.o + p.u * best[1][0] + p.n * best[1][1]
    t = np.radians(best[2])
    d = p.u * np.cos(t) + p.n * np.sin(t)
    level = p.storey.level
    print(f"{h.key[:4]}_{level.floor}{kind}{seen[kind] - 1},{h.key},{level.floor},{w[0]:.2f},{w[1]:.2f},1.6,{np.degrees(np.arctan2(d[1], d[0])):.0f},-8", end=";")
print()
