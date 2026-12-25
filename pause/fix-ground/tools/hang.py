"""hang.py: doors that hang above the ground without steps, or lie in it, with the ground of pit/."""
import json, sys, numpy as np; from pathlib import Path
sys.stdout.reconfigure(encoding='utf-8')
W=Path(__file__).parent; sys.path.insert(0,str(W/'r2'))
from worldgen.compose import terrain; from worldgen.geo import Grid
from worldgen.geo import LocalFrame
from worldgen.landmarks.nthu import kit as K
import worldgen.landmarks.nthu as A, worldgen.landmarks.nycu as B
old=json.load(open('data/scenes/清華大學與交通大學/scene.json',encoding='utf-8')); frame=LocalFrame(old['lat'],old['lon']); grid=Grid(2048,2.0)
D=Path(sys.argv[1]) if len(sys.argv)>1 else W/'pit'
near=np.fromfile(D/'near.r32','<f4').reshape(2048,2048); F=json.load(open(D/'features.json',encoding='utf-8'))
steps=[]; real=K.stairs
def rec(m,x,y,heading,width,top,*a,**k): steps.append((x,y,top)); return real(m,x,y,heading,width,top,*a,**k)
K.stairs=rec
for name,L in (('nthu',A),('nycu',B)):
    steps.clear(); m=K.Campus(frame,lambda x,y: terrain.sample(near,grid,x,y),far=True); L._houses(m,F); st=np.array(steps); n=0; low=0
    for h in m.houses:
        for d in h.doors:
            if d.roof: continue
            p=d.place+K.outward(d.heading)*1.3; gap=d.z-float(m.at(*p)); has=(np.hypot(*(st[:,:2]-d.place).T)<1.6).any()
            if gap>0.55 and not has: n+=1; print(name,'hangs',h.name,'main' if d.main else '',np.round(d.place,1).tolist(),'%.2f'%gap)
            if gap<-0.1: low+=1; print(name,'buried',h.name,np.round(d.place,1).tolist(),'%.2f'%gap)
    print(name,'houses',len(m.houses),'doors',sum(len(h.doors) for h in m.houses),'hang',n,'buried',low)
