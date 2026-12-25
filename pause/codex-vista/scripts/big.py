"""big.py: rooms far too large for their kind, and rooms that are reached only through another private room."""
import collections, pickle, sys, time, warnings
warnings.filterwarnings("ignore")
sys.path.insert(0, ".")
from worldgen.indoors.plan import lay_out
from worldgen.landmarks.nthu import rooms
houses, a, o = pickle.load(open(sys.argv[1], "rb"))
LIMIT = dict(dorm=45, office=50, storage=60, graduate=110, meeting=110, seminar=110, classroom=170, lab=220, wetlab=240, laundry=60, shower=60, toilet=70, lounge=160, music=80, club=120, study=200, admin=200)
t = time.time()
for h in houses:
    use = next((u for name, u in rooms.USES.items() if rooms.LABELS.get(name, name) == h.name and not isinstance(u, str)), None)
    if use is None: continue
    h.kind = use[0]; h.spec = {**h.spec, **use[1]}
    try: lay_out(h)
    except Exception as e: print("failed", h.name, repr(e)); continue
    big, inner, total = [], collections.Counter(), collections.Counter()
    for lv in h.levels:
        for i, r in enumerate(lv.rooms):
            total[r.kind] += 1
            if r.shape.area > LIMIT.get(r.kind, 1e9): big.append(f"{lv.floor}F {r.kind} {r.shape.area:.0f}")
            others = {lv.rooms[j].group if lv.rooms[j].kind in ("corridor",) else lv.rooms[j].kind for w in lv.ways if i in w.rooms for j in w.rooms if j not in (i, -1)}
            if r.kind in ("dorm", "office", "classroom") and others and "corridor" not in others: inner[r.kind] += 1
    if big or inner: print(h.name, "| too large:", ", ".join(big[:9]), f"(+{len(big)-9})" if len(big) > 9 else "", "| behind others:", {k: f"{v} of {total[k]}" for k, v in inner.items()}, flush=True)
    if time.time() - t > 170: print("stopped at", h.name); break
