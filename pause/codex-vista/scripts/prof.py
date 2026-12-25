import sys,json,numpy as np
sys.path.insert(0,"."); from pathlib import Path
from worldgen.geo import Grid; from worldgen.compose import water,terrain
from worldgen.compose.falls import _number
f=json.load(open("data/scenes/skogafoss/features.json",encoding="utf8")); g=Grid(2048,2.0); H=np.load(sys.argv[1])
h=lambda x,y: terrain.sample(H,g,x,y)
w=water.plan(f,h,fall=True)
for q in w["falls"]: print({k:(round(v,1) if isinstance(v,float) else v) for k,v in q.items()})
q=next(q for q in w["falls"] if q["name"]==sys.argv[2]); c=w["courses"][q["course"]]; p=terrain._along(c["path"],5.0); r=np.hypot(p[:,0]-q["x"],p[:,1]-q["y"]).argmin()
for i in range(r-30,r+50,2): print((i-r)*5, "ground",round(float(h(p[i:i+1,0],p[i:i+1,1])[0]),1),"level",round(float(np.interp(i/len(p),np.arange(len(c["level"]))/len(c["level"]),c["level"])),1))
