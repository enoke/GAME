"""spots.py which short,house,floor,kind[,hour] …: places for the task inside: behind the door of the first room of a kind, looking at its middle. corridor looks along it."""
import sys,pickle,warnings; warnings.simplefilter('ignore')
sys.path.insert(0,'C:/Users/enoke/AppData/Local/Temp/claude/s/579422097956/scratchpad/indoors/dev10')
import numpy as np
from shapely.geometry import Point,LineString
from worldgen.indoors.plan import lay_out
which,*asks=sys.argv[1:]; hs=pickle.load(open(f'fin_{which}.pkl','rb')); done={}; out=[]
for a in asks:
    short,name,floor,kind,*hour=a.split(','); h=done.get(name) or next(h for h in hs if name in h.name)
    if name not in done: lay_out(h); done[name]=h; name=h.name
    lv=next(l for l in h.levels if l.floor==int(floor)); n=0; pick=[i for i,r in enumerate(lv.rooms) if r.kind==kind]
    if not pick: print('no',a,sorted({r.kind for r in lv.rooms}),file=sys.stderr); continue
    i=max(pick,key=lambda i:lv.rooms[i].shape.area) if kind in('corridor',) else pick[len(pick)//2]; r=lv.rooms[i]; w=next((w for w in lv.ways if w.rooms[1]==i or (kind=='corridor' and w.rooms[1]==i)),None)
    c=np.array(r.shape.centroid.coords[0])
    if kind=='corridor':
        s=[l.path for l in lv.lines]; l=max(s,key=lambda l:l.length); p=np.asarray(l.coords); k=int(np.argmax(np.hypot(*np.diff(p,axis=0).T))); u=(p[k+1]-p[k])/np.hypot(*(p[k+1]-p[k])); eye=p[k]+u*2.0; look=u
    else:
        k=np.array([-w.along[1],w.along[0]]); k=k if (c-w.place)@k>0 else -k; eye=w.place+k*0.75; look=c-eye
        far=max((np.array(q)-eye for q in np.asarray(r.shape.exterior.coords)[:,:2]),key=lambda d:np.hypot(*d)); look=look/np.hypot(*look)+0.6*far/np.hypot(*far)
    out.append(f"{short},{name},{floor},{eye[0]:.1f},{eye[1]:.1f},1.6,{np.degrees(np.arctan2(look[1],look[0])):.0f},-6"+(f",{hour[0]}" if hour else ''))
print(';'.join(out))
