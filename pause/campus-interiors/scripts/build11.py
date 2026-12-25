import sys,pickle,json,collections; sys.path.insert(0,'dev11')
from pathlib import Path
from worldgen.indoors import store
for h in pickle.load(open('tower.pkl','rb')):
    e=store.build(h,Path('t11.land')); big=[(l.floor,r.kind,round(r.shape.area)) for l in h.levels for r in l.rooms if r.kind in('bedroom','living','kitchen','dining','bath') and r.shape.area>34]
    print(h.key[:4],h.name,'storeys',e['storeys'],'rooms',e['rooms'],'lost',e.get('lost'),'area',e['area'],'bytes',e['bytes'],collections.Counter(r.kind for l in h.levels for r in l.rooms).most_common(9),'big',len(big),big[:8])
