"""regiontours.py: a walk through every house of both campuses in the one map, from the road to the top. The way inside is the one stored with the house of this map
(its rooms are not quite those of the campus scene); the place on the road and the foot of the stairs come from the walks of the campus scene, seen from the house."""
import json, struct, sys
import numpy as np
from pathlib import Path
sys.stdout.reconfigure(encoding="utf-8"); R = Path(__file__).resolve().parents[1]; A = R.parent / "round3"
own = A / "data/scenes/清華大學與交通大學"; reg = R / "data/scenes/新竹"; marks = {m["key"]: m for m in json.loads((reg / "scene.json").read_text("utf8"))["landmarks"]}
axes = lambda a: np.array([[np.cos(a), np.sin(a)], [-np.sin(a), np.cos(a)]])
a, b, stored = {}, {}, {}
for c in ("nthu", "nycu"):
    mine = {e["key"]: e for e in json.loads((own / f"indoors/{c}/index.json").read_text("utf8"))}; folder = reg / marks[c]["indoors"]; here = {e["key"]: e for e in json.loads((folder / "index.json").read_text("utf8"))}
    total = lambda es, k: sum(len(e[k]) if isinstance(e[k], list) else e[k] for e in es.values())
    print(c, len(mine), "houses in the campus scene,", len(here), "in the region,", len(set(mine) & set(here)), "with the same key; rooms", total(mine, "rooms"), total(here, "rooms"), "storeys", total(mine, "storeys"), total(here, "storeys"))
    print("   only campus", [(k, mine[k]["name"]) for k in set(mine) - set(here)][:12]); print("   only region", [(k, here[k]["name"]) for k in set(here) - set(mine)][:12])
    for k in set(mine) & set(here):
        blob = (folder / f"{k}.land").read_bytes(); stored[k] = json.loads(blob[4:4 + struct.unpack_from("<I", blob)[0]])["tour"]
        a[k], b[k] = mine[k], here[k] | {"at": [here[k]["at"][i] + (marks[c]["x"], marks[c]["y"])[i] for i in (0, 1)]}
rows, other = {}, []
for i in range(15):
    out = {}
    for k, w in json.loads((A / f"logs/tour{i}.json").read_text("utf8")).items():
        if k not in b: continue
        way = stored[k]
        if len(way) < 2: other.append((k[:4], w["name"], "no way")); continue
        if np.hypot(*(np.array(way[0][:2]) - w["tour"][1][:2])) > 0.6: other.append((k[:4], w["name"], "another door")); w["from"] = None; tour = way
        else: tour = [w["tour"][0], *way]
        if w.get("from"): w["from"] = [round(float(v), 2) for v in axes(a[k]["turn"]) @ (np.array(w["from"][:2]) - a[k]["at"][:2]) @ axes(b[k]["turn"]) + b[k]["at"]]
        out[k] = w | {"tour": tour, "rooms": [], "jumps": []}
    (R / f"logs/tour{i}.json").write_text(json.dumps(out, ensure_ascii=False), "utf-8"); rows |= out
shift = np.array([np.array(b[k]["at"]) - a[k]["at"][:2] for k in b]); print("houses moved by", shift.min(0).round(1), "to", shift.max(0).round(1)); print(len(rows), "walks;", other)
