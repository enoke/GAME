"""Storeys of every named house and how long its list of wishes is."""
import pickle, sys
from pathlib import Path
sys.path.insert(0, "C:/Users/enoke/Desktop/Program/GAME")
from worldgen.landmarks.nthu import rooms as mod
houses = pickle.load(open(Path(__file__).parent / "houses.pkl", "rb"))[0]
from worldgen.indoors import plan as P
for name, use in mod.USES.items():
    if isinstance(use, str): continue
    label = mod.LABELS.get(name, name)
    for h in houses:
        if h.name == label:
            lv = P.storeys(h)
            f = use[1].get("floors") or {}
            print(label, h.key[:4], "storeys", len(lv), [round(l.shape.area) for l in lv], "table", max(f) if f else 0, round(max(v.sh for v in h.volumes), 2))
