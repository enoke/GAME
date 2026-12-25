"""check1.py nthu|nycu NAME...: doors at floors, and rooms nobody can reach, for single houses."""
import sys, json, time; sys.path.insert(0,"C:/Users/enoke/AppData/Local/Temp/claude/s/579422097956/scratchpad/walls/r3"); sys.stdout.reconfigure(encoding="utf-8")
import numpy as np
from pathlib import Path
from worldgen.geo import LocalFrame, Grid
from worldgen.compose import terrain
from worldgen.landmarks import nthu, nycu
from worldgen.landmarks.nthu import kit as K, north, south, buildings, rooms
from worldgen.landmarks.nycu import rooms as nr
from worldgen.indoors import store
from worldgen.indoors.plan import storeys
W=Path("C:/Users/enoke/AppData/Local/Temp/claude/s/579422097956/scratchpad/walls")
S=Path("data/scenes/清華大學與交通大學"); sc=json.loads((S/"scene.json").read_text("utf-8")); fr=LocalFrame(sc["lat"],sc["lon"]); g=Grid(sc["near"]["size"],sc["near"]["spacing"])
near=np.fromfile(S/"near.r32","<f4").reshape(g.size,g.size); at=lambda x,y:terrain.sample(near,g,x,y)
f=json.loads((S/"features.json").read_text("utf-8")); mod={"nthu":nthu,"nycu":nycu}[sys.argv[1]]; mod.amend(f); f[:]=[q for q in f if not (q["kind"]=="worldgen" and q["type"] in ("base","door"))]
for want in sys.argv[2:]:
    m=K.Campus(fr,at); m.learn_ways(f); t=time.time()
    if want=="文學館":
        n=want
        with m.house("王默人周安儀文學館",south.LITERATURE,"arts",floors=south.LITERATURE_FLOORS): south.literature(m)
    else:
        q=next(q for q in f if q["kind"]=="building" and mod.replaces(q) and q["tags"].get("name","").startswith(want) and q["shape"]=="area"); n=q["tags"]["name"]; shape=m.shape(q)
        if mod is nthu:
            label,kind,own=rooms.use(n,q["tags"]); sp={**north.LOOKS,**south.LOOKS}.get(n)
            with m.house(label,shape,kind,**own): sp(m,shape) if sp else buildings.raise_block(m,shape,buildings.TABLE[n],n)
        else:
            shape=nycu.whole(shape)[0]; label,kind,own=nr.use(n)
            with m.house(label,shape,kind,**own): nycu.MODELS[n](m,shape,m.at)
    h=m.houses[0]; h.settle(); L=storeys(h)
    print(n,[(l.index,round(l.z,2)) for l in L]); 
    for d in h.doors: print("   door",np.round(d.place,1),round(d.heading),round(min((l.z-d.z for l in L),key=abs),2),"roof" if d.roof else "")
    e=store.build(h,W/"t.land"); print("   ",e["storeys"],"storeys",e["rooms"],"rooms, lost",len(e["lost"]),e["lost"][:6],round(time.time()-t,1),"s"); print("    by storey:",[(l.index,round(l.z,1),sum(r.group in("room","hall") for r in l.rooms),"roof" if l.roof else "") for l in h.levels]); print("    stairs:",[(s.kind,s.low,s.high) for s in h.shafts]); print("    triangles",m.triangles)
