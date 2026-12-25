"""around.py nthu|nycu x y r: outlines as the builder sees them, survey houses too, and the ground around a place."""
import sys, json; sys.path.insert(0,"C:/Users/enoke/AppData/Local/Temp/claude/s/579422097956/scratchpad/walls/r3"); sys.stdout.reconfigure(encoding="utf-8")
import numpy as np
from pathlib import Path
from shapely.geometry import Polygon, Point
from worldgen.geo import LocalFrame, Grid
from worldgen.compose import terrain
from worldgen.landmarks import nthu, nycu
from worldgen.landmarks.nthu import kit as K, buildings as B
S=Path("data/scenes/清華大學與交通大學"); sc=json.loads((S/"scene.json").read_text("utf-8")); fr=LocalFrame(sc["lat"],sc["lon"]); g=Grid(sc["near"]["size"],sc["near"]["spacing"])
near=np.fromfile(S/"near.r32","<f4").reshape(g.size,g.size); at=lambda x,y:terrain.sample(near,g,x,y)
mod={"nthu":nthu,"nycu":nycu}[sys.argv[1]]; f=json.loads((S/"features.json").read_text("utf-8")); mod.amend(f); m=K.Campus(fr,at); m.learn_ways(f)
x,y,r=map(float,sys.argv[2:5]); p=Point(x,y)
for q in f:
    if q["kind"]=="building" and q["shape"]=="area" and len(q["points"])>3:
        s=m.shape(q)
        if s.distance(p)<r: print("map",q["tags"].get("name","-"),q["type"],round(s.distance(p),2),[(round(a,1),round(b,1)) for a,b in s.exterior.coords[:-1]][:14])
for e in B.surveyed(Path(mod.__file__).parent)["houses"]:
    s=Polygon(e["ring"])
    if s.distance(p)<r: print("survey",e["height"],round(s.distance(p),2),[(round(a,1),round(b,1)) for a,b in s.exterior.coords[:-1]][:10])
for k,v in m.chosen.items():
    if np.hypot(*(v-[x,y]))<r: print("door",k,v.round(1))
X=np.arange(x-r,x+r+1,4.0); print("ground; columns x",X.round().astype(int).tolist())
for yy in np.arange(y+r,y-r-1,-4.0): print(int(yy),np.round(m.at(X,np.full(len(X),yy)),1).tolist())
