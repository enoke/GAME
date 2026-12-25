"""all.py : build the insides of every named house on paper: rooms per storey, and what nobody can reach."""
import pickle, sys, time
from pathlib import Path
from multiprocessing import Pool
sys.path.insert(0, "C:/Users/enoke/Desktop/Program/GAME")
V = Path(__file__).parent
def one(name):
    from worldgen.indoors import store
    from worldgen.landmarks.nthu import rooms as mod
    h = max((h for h in pickle.load(open(V / "houses.pkl", "rb"))[0] if h.name == name), key=lambda h: sum(v.shape.area for v in h.volumes))
    for key, label in [*mod.LABELS.items(), (name, name)]:
        if label == name and key in mod.USES:
            use = mod.USES[key]; h.kind, h.spec = (use, {}) if isinstance(use, str) else (use[0], dict(use[1])); break
    try:
        t = time.time(); r = store.build(h, V / f"t_{h.key}.land"); (V / f"t_{h.key}.land").unlink()
        from collections import Counter
        return f"{name} lost {r['lost']} {time.time()-t:.0f}s " + " / ".join(" ".join(f"{k}{n if n > 1 else ''}" for k, n in Counter(q.kind for q in lv.rooms if q.kind not in ("toilet", "stairs", "lift", "corridor")).items()) for lv in h.levels)
    except Exception as e:
        import traceback; return f"{name} ERROR {traceback.format_exc()[-600:]}"
if __name__ == "__main__":
    names = sys.argv[1:] or sorted({h.name for h in pickle.load(open(V / "houses.pkl", "rb"))[0] if h.name and h.kind not in ("shed", "house", "flats", "booth", "guard", "parking")} - {"辦公室", "研究室"})
    with Pool(4) as pool:
        for line in pool.imap_unordered(one, names): print(line, flush=True)
