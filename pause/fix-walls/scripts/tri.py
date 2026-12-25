"""tri.py ROOT NAME...: triangles of single houses of nycu, without rooms"""
import sys, json; sys.path.insert(0,sys.argv[1]); sys.stdout.reconfigure(encoding="utf-8"); sys.dont_write_bytecode=True
import numpy as np
from pathlib import Path
from worldgen.geo import LocalFrame, Grid
from worldgen.compose import terrain
from worldgen.landmarks import nycu
from worldgen.landmarks.nthu import kit as K
from worldgen.landmarks.nycu import rooms as nr
S=Path("C:/Users/enoke/Desktop/Program/GAME/data/scenes/清華大學與交通大學"); sc=json.loads((S/"scene.json").read_text("utf-8")); fr=LocalFrame(sc["lat"],sc["lon"]); g=Grid(sc["near"]["size"],sc["near"]["spacing"])
near=np.fromfile(S/"near.r32","<f4").reshape(g.size,g.size); f=[q for q in json.loads((S/"features.json").read_text("utf-8")) if q["kind"]!="worldgen"]; nycu.amend(f); total=0
for want in sys.argv[2:]:
    m=K.Campus(fr,lambda x,y:terrain.sample(near,g,x,y)); m.learn_ways(f); q=next(q for q in f if q["kind"]=="building" and nycu.replaces(q) and q["tags"].get("name")==want and q["shape"]=="area"); shape=nycu.whole(m.shape(q))[0]; label,kind,own=nr.use(want)
    with m.house(label,shape,kind,**own): nycu.MODELS[want](m,shape,m.at)
    print(want,m.triangles); total+=m.triangles
print("sum",total)
