"""lib.py : 浩然圖書館 with the round hall in its present lowest storey, built into the scene _rooms of the trial copy. Prints standpoints for the task inside."""
import sys, pickle, json
from pathlib import Path
import numpy as np
ROOT = Path("C:/Users/enoke/AppData/Local/Temp/claude/s/579422097956/scratchpad/photo/vista/next"); sys.path.insert(0, str(ROOT)); sys.stdout.reconfigure(encoding="utf-8")
from worldgen.indoors import store, furnish as F
from worldgen.landmarks.nycu import rooms as mod
HERE = Path("C:/Users/enoke/AppData/Local/Temp/claude/s/579422097956/scratchpad/photo/vista"); REAL = Path("C:/Users/enoke/Desktop") / "Program/GAME/data/scenes/清華大學與交通大學/indoors/nycu/index.json"
class Stub:
    def __init__(self, houses): self.houses = houses
    def scene(self, p): return np.asarray(p, float)
h = next(h for h in pickle.load(open(HERE.parent.parent / "indoors/houses_nycu.pkl", "rb")) if "浩然" in h.name)
use = mod.USES[h.name]; h.kind, h.spec = use[0], dict(use[1]); q = (.50, .82, .40, .95)
cut = lambda z: z["level"] == 1 and "share" in z and z["share"][0] < q[1] and z["share"][1] > q[0] and z["share"][2] < q[3] and z["share"][3] > q[2]
h.spec["zones"] = [dict(level=1, kind="rotunda", share=q)] + [z for z in h.spec["zones"] if not cut(z)]
h.spec["looks"] = {**h.spec["looks"], 1: dict(floor="terrazzo", ceiling="paint")}
if __name__ == "__main__":
    out = ROOT / "data/scenes/_rooms/indoors/nycu"
    for e in store.write(out, Stub([h]), workers=1): print(e["key"], e["name"], e["rooms"], "rooms, lost", len(e["lost"]))
    real = next(e for e in json.loads(REAL.read_text("utf8")) if "浩然" in e["name"]); index = json.loads((out / "index.json").read_text("utf8"))
    print({k: real[k] for k in ("key", "at", "z", "turn")}, "mine", {k: index[0][k] for k in ("key", "at", "z", "turn")})
    for k in ("at", "z", "turn"): index[0][k] = real[k]
    (out / "index.json").write_text(json.dumps(index, ensure_ascii=False), "utf8")
    from worldgen.indoors import fabric
    store.lay_out(h); windows, style = fabric.Windows(h), {**F.style_of(h, store._seed(h.key, "style")), **h.spec.get("style", {})}
    lv = next(lv for lv in h.levels if lv.floor == 1); st = fabric.Storey(h, lv, windows, style)
    print([i[:5] for i in F.furnish(st, store._seed(h.key, store._signature(h, lv, windows).hex()), style) if i[0] in ("ring_ceiling", "curved_desk", "granite_post", "red_form", "couplet_left")])
    print("ways", [(w.place.round(1).tolist(), w.along.round(2).tolist(), round(w.width, 1), getattr(w, "style", "")) for w in lv.ways if getattr(w, "style", "") == "entrance"])
