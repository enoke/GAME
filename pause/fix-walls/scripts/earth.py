"""earth.py nthu|nycu NAME: where the ground of the present scene stands above the lowest floor of a house"""
import sys,json; sys.path.insert(0,"C:/Users/enoke/AppData/Local/Temp/claude/s/579422097956/scratchpad/walls/r3"); sys.stdout.reconfigure(encoding="utf-8")
import numpy as np, shapely
from pathlib import Path
from worldgen.geo import LocalFrame, Grid
from worldgen.compose import terrain
from worldgen.landmarks import nycu
from worldgen.landmarks.nthu import kit as K
from worldgen.landmarks.nycu import rooms as nr
S=Path("data/scenes/清華大學與交通大學"); sc=json.loads((S/"scene.json").read_text("utf-8")); fr=LocalFrame(sc["lat"],sc["lon"]); g=Grid(sc["near"]["size"],sc["near"]["spacing"])
near=np.fromfile(S/"near.r32","<f4").reshape(g.size,g.size); f=json.loads((S/"features.json").read_text("utf-8")); at=lambda x,y:terrain.sample(near,g,x,y)
q=next(q for q in f if q["tags"].get("name")==sys.argv[1] and q["kind"]=="building"); m=K.Campus(fr,at); m.learn_ways(f); shape=nycu.whole(m.shape(q))[0]; label,kind,own=nr.use(q["tags"]["name"])
with m.house(label,shape,kind,**own): nycu.MODELS[q["tags"]["name"]](m,shape,m.at)
h=m.houses[0]; low=min(v.base for v in h.volumes)
for v in h.volumes:
    if v.base>low+1: continue
    x0,y0,x1,y1=v.shape.bounds; X,Y=(a.ravel() for a in np.meshgrid(np.arange(x0,x1,0.25),np.arange(y0,y1,0.25))); k=shapely.contains_xy(v.shape,X,Y); X,Y=X[k],Y[k]; z=m.at(X,Y); b=z>v.base-0.02
    print(round(v.base,2),round(v.shape.area),"m2; earth above floor at",int(b.sum()),"places",[(round(float(x),1),round(float(y),1),round(float(c-v.base),2)) for x,y,c in list(zip(X[b],Y[b],z[b]))[:12]], np.round(np.asarray(v.shape.exterior.coords),1).tolist())
print(np.round(np.asarray(shape.exterior.coords),1).tolist())
for y in range(-396,-388): print(y,[round(float(m.at(x,y)),2) for x in range(366,382)])
from worldgen.landmarks.nycu import library as L
F=L.Frame(m,shape); o=np.array(F.ring((0,0))[0]); a=np.array(F.ring((1,0))[0])-o; b=np.array(F.ring((0,1))[0])-o
T=np.linalg.inv(np.c_[a,b]); loc=lambda p:np.round(T@(np.array(p)-o),1).tolist()
print("frame",[(p,loc(p)) for p in ((371.5,-493.7),(377,-494),(371.2,-493.9),(411.8,-495),(415.5,-493))]); print(F.plaza,F.walk,F.lawn,F.garden,F.floor)
near2=terrain.level_sites(near,g,[{**p,"ring":m.scene(np.asarray(p["ring"])).tolist()} for p in L.site(m,shape)[-1:]])
for v in h.volumes:
    if v.base>low+1: continue
    x0,y0,x1,y1=v.shape.bounds; X,Y=(a.ravel() for a in np.meshgrid(np.arange(x0,x1,0.25),np.arange(y0,y1,0.25))); k=shapely.contains_xy(v.shape,X,Y); X,Y=X[k],Y[k]; s=m.scene(np.c_[X,Y]); z=terrain.sample(near2,g,s[:,0],s[:,1]); b=z>v.base-0.02; print("after",int(b.sum()),[(round(float(x),1),round(float(y),1),round(float(c-v.base),2)) for x,y,c in list(zip(X[b],Y[b],z[b]))[:12]])
q=[loc((x,y))+[round(float(c-v.base),2)] for x,y,c in zip(X[b],Y[b],z[b])]; import collections
print(collections.Counter((round(a),round(bb,1)) for a,bb,_ in q)); print(max(c for *_,c in q))
hh=lambda n,a,b:float(terrain.sample(n,g,*[np.array([c]) for c in m.scene(np.array([F.at(a,b)]))[0]])[0])
for b0 in (27.0,26.7,26.4):
    ring=F.ring((5.4,b0),(5.4,95.2),(51.2,95.2),(51.2,b0)); n=terrain.level_sites(near,g,[{"ring":m.scene(ring).tolist(),"height":F.floor-0.35,"fade":0.0}])
    v=h.volumes[1]; x0,y0,x1,y1=v.shape.bounds; X,Y=(a.ravel() for a in np.meshgrid(np.arange(x0,x1,0.25),np.arange(y0,y1,0.25))); k=shapely.contains_xy(v.shape,X,Y); s=m.scene(np.c_[X[k],Y[k]]); z=terrain.sample(n,g,s[:,0],s[:,1])
    print(b0,int((z>v.base-0.02).sum()),[(b,[round(hh(n,a,b)-F.lawn,2) for a in (8,16,24,32,38)]) for b in (24,25.5,26.3,26.7)])
