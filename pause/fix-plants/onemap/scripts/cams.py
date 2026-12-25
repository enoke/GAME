"""cams.py: the standpoints of try.sh (campus scene) in metres of the region, for --at"""
import json, re, sys; from pathlib import Path
sys.path.insert(0, "C:/Users/enoke/Desktop/Program/GAME")
from worldgen.geo import LocalFrame
S = Path("C:/Users/enoke/AppData/Local/Temp/claude/s/579422097956/scratchpad"); D = Path("C:/Users/enoke/Desktop/Program/GAME/data/scenes")
load = lambda n: json.loads((D / n / "scene.json").read_text("utf8")); a, b = load("清華大學與交通大學"), load("新竹"); home, land = LocalFrame(a["lat"], a["lon"]), LocalFrame(b["lat"], b["lon"])
v = ["k1,58,1.65,-416,40,2,-330,10,0,4,62", "k2,500,1.7,262,580,1,235,10,0,4,62"] + [l for l in (S / "walls/cams.txt").read_text("utf8").split(";") if re.match("n01|n02_|n02b|n04|n06|n10|c06|c07|c10|c16", l)]
out = []
for l in v:
    f = l.split(","); g = f[:]
    for i in (1, 4):
        x, y = land.to_local(*home.to_latlon(float(f[i]), -float(f[i + 2]))); g[i], g[i + 2] = f"{float(x):.1f}", f"{-float(y):.1f}"
    out.append(",".join(g))
print(";".join(out))
