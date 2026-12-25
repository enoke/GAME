"""allhouses.py: every house of both campuses in the frame of the one map, inside built once, nothing kept. Which fail, which have rooms without a way?"""
import sys; sys.path.insert(0,"."); sys.stdout.reconfigure(encoding="utf-8",line_buffering=True)
import importlib, pickle, time, traceback, warnings, os
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
os.environ.setdefault("OPENBLAS_NUM_THREADS","1"); O=Path("logs/houses"); 
def model(c):
    warnings.simplefilter("ignore")
    import numpy as np
    from worldgen import landmarks
    from worldgen.region import Region, SPACING
    from worldgen.region.square import Builder, REACH
    from worldgen.region.build import Mosaic
    N=importlib.import_module(f"worldgen.landmarks.{c}"); b=Builder(Region.load("新竹")); x,y=(round(v/SPACING)*SPACING for v in b.region.frame.to_local(*N.POSITION)); frame=b.region.frame.moved(x,y); reach=getattr(N,"REACH",REACH)
    f=b.features(frame,reach+500,[m for m in landmarks.everything() if max(abs(v) for v in frame.to_local(*m.POSITION))<reach+getattr(m,"REACH",REACH)],lambda s:None); mosaic=Mosaic(b)
    m=N.build(frame,lambda px,py: mosaic(np.asarray(px)+x,np.asarray(py)+y),f)
    for h in m.houses: (O/f"{c}_{h.key}.pkl").write_bytes(pickle.dumps(h))
    return c,len(m.houses)
def one(p):
    warnings.simplefilter("ignore"); from worldgen.indoors import store
    h=pickle.loads(Path(p).read_bytes()); q=Path(p).with_suffix(".land")
    try: e=store.build(h,q); return h.name,h.key,e["rooms"],e["storeys"],e["lost"],None
    except Exception: return h.name,h.key,0,0,[],traceback.format_exc()[-700:]
    finally: q.unlink(missing_ok=True)
if __name__=="__main__":
    O.mkdir(exist_ok=True); t=time.time(); n=int(os.environ.get("WORKERS",5))
    with ProcessPoolExecutor(n) as pool:
        if not list(O.glob("*.pkl")): print(list(pool.map(model,("nthu","nycu"))), round(time.time()-t),"s")
        files=sorted(O.glob("*.pkl"),key=lambda p:-p.stat().st_size); rooms=lost=bad=0
        for name,key,r,s,l,e in pool.map(one,map(str,files)):
            rooms+=r; lost+=len(l); bad+=e is not None
            if e: print("FAILED",name,key,e)
            if l: print("lost",name,key[:4],l[:4])
    print(len(files),"houses,",rooms,"rooms,",lost,"without a way,",bad,"failed,",round(time.time()-t),"s")
