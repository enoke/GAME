import pickle, sys
sys.path.insert(0,"."); sys.path.insert(0,"C:/Users/enoke/AppData/Local/Temp/claude/s/579422097956/scratchpad/photo/vista")
from worldgen.landmarks.nthu import rooms as R
hs=pickle.load(open("C:/Users/enoke/AppData/Local/Temp/claude/s/579422097956/scratchpad/photo/vista/houses.pkl","rb"))[0]
by={}
for h in hs: by.setdefault(h.name,[]).append(h)
print(len(hs), vars(hs[0]).keys(), vars(hs[0].volumes[0]).keys())
def storeys(h):
    z=[(round(v.base,1), v.storeys if hasattr(v,'storeys') else None, round(v.shape.area)) for v in h.volumes]
    return z
for n,u in R.USES.items():
    if isinstance(u,str): u=(u,{})
    s=u[1]
    lev=set(s.get("floors",{}))|{q["level"] for q in s.get("rooms",[])}|{q["level"] for q in s.get("zones",[])}|set(s.get("looks",{}) if isinstance(s.get("looks",{}),dict) else ())
    if n not in by: 
        lab=getattr(R,"LABELS",{})
        print("NO HOUSE", n, lab.get(n)); continue
    print(n, sorted(lev, key=str), [storeys(h) for h in by[n]])
