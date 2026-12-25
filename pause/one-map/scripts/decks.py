"""decks.py: the bridges of the one map planned anew, everything else of the plan kept; then the squares in which something changed."""
import sys,pickle,json,time; sys.path.insert(0,"."); sys.stdout.reconfigure(encoding="utf-8")
import numpy as np
from worldgen.region import Region, SIDE, plan as P
from worldgen.region.sources import use, wide_grid
from worldgen.compose import bridges as B
from worldgen.compose.terrain import sample
if __name__=="__main__":
    t=time.time(); r=Region.load("新竹"); use(r); p=P.load(r); old={ (tuple(w.ends[0]),tuple(w.ends[1])):z for w,z in p["bridges"]}
    f=P.amend(r,P.lines(r),print); g=wide_grid(); raw=np.asarray(p["raw"],np.float64) if False else p["raw"]; h=lambda x,y: sample(raw,g,x,y)
    new=B.plan(f,h,16384*2.0 if False else P.WIDE_HALF); print(len(old),"->",len(new),round(time.time()-t),"s")
    touched=set(); n=0; low=[]
    for w,z in new:
        q=old.get((tuple(w.ends[0]),tuple(w.ends[1])))
        if q is None or len(q)!=len(z) or np.abs(q-z).max()>0.02:
            n+=1; x,y=w.line[:,0],w.line[:,1]
            for d in ((0,0),(40,40),(-40,-40),(40,-40),(-40,40)): touched|=set(zip(np.floor((x+d[0])/SIDE).astype(int).tolist(),np.floor(-(y+d[1])/SIDE).astype(int).tolist()))
        for a,b,half in w.item.get(B.OVER) or []:
            i=np.hypot(*(w.line-(a,b)).T)<half; low.append((float((z-h(w.line[:,0],w.line[:,1]))[i].min()) if i.any() else 9,w.item["tags"].get("name"),[round(a),round(b)],round(w.length)))
    area={s for a in r.areas for s in r.squares(a)}; touched=sorted(touched&area); print(n,"decks differ, squares of the area:",len(touched))
    low.sort(key=lambda v:v[0]); print(len(low),"crossings; room above the road: below 3 m",sum(v[0]<3 for v in low),"below 4 m",sum(v[0]<4 for v in low)); [print(v) for v in low[:14]]
    json.dump(touched,open("logs/touched.json","w"))
    if "store" in sys.argv:
        q={k:v for k,v in p.items() if k not in P.FIELDS}|{"bridges":new}; pickle.dump(q,open(r.work/"plan.pkl","wb"),protocol=5); print("stored")
