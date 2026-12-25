import sys,json,numpy as np
sys.path.insert(0,"C:/Users/enoke/AppData/Local/Temp/claude/s/579422097956/scratchpad/walls/r3"); sys.stdout.reconfigure(encoding="utf-8")
from pathlib import Path
from shapely.geometry import Polygon,Point,LineString
from worldgen.geo import LocalFrame, Grid
from worldgen.compose import terrain
from worldgen.landmarks import nycu
from worldgen.landmarks.nycu import parts as P, humanities
from worldgen.landmarks.nthu import kit as K
S=Path("data/scenes/清華大學與交通大學"); sc=json.loads((S/"scene.json").read_text("utf-8"))
fr,g=LocalFrame(sc["lat"],sc["lon"]),Grid(2048,2.0); near=np.fromfile(S/"near.r32","<f4").reshape(2048,2048); at=lambda x,y: terrain.sample(near,g,x,y)
f=json.loads((S/"features.json").read_text("utf-8")); m=K.Campus(fr,at); m.learn_ways(f)
q=next(q for q in f if q["tags"].get("name")=="固態電子系統大樓" and q["kind"]=="building"); s=nycu.whole(m.shape(q))[0]
face=P.Face(*K.front(s,295)); print("face",face.a,face.at(face.length),face.length,"base",K.level(m,s))
print("out   "," ".join(f"{o:5.0f}" for o in range(0,26,2)))
for a in range(-8,40,4): print(f"{a:4d}  "," ".join(f"{float(m.at(*face.at(a,o))):5.1f}" for o in range(0,26,2)))
box=Polygon(face.ring(-12,40,0,26))
for q in f:
    if q["kind"] in("highway","amenity","barrier","landuse","leisure") and q["shape"]!="point":
        p=np.asarray(q["points"],float)[:,:2]; geo=LineString(p) if q["shape"]=="line" else Polygon(p).buffer(0)
        if geo.intersects(box):
            uv=[((np.array(c)-face.a)@face.u,(np.array(c)-face.a)@face.n) for c in np.asarray((geo.intersection(box) if q["shape"]=="line" else geo.boundary.intersection(box)).coords)] if (geo.intersection(box) if q["shape"]=="line" else geo.boundary.intersection(box)).geom_type=="LineString" else "multi"
            print(q["kind"],q["type"],q["shape"],np.round(uv,1).tolist() if uv!="multi" else uv,q["tags"])
