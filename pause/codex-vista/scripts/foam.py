import sys,numpy as np
sys.path.insert(0,"."); from worldgen.region import files; from pathlib import Path
a,s=files.read(Path(sys.argv[1])); g=lambda k,t,n: np.frombuffer(s[k],t).reshape(-1,n)
v=g("water.vertex","<f4",3); f=g("water.foam","<f4",2)[:,0]; w=g("water.flow","<f4",2)
x,h,z=v.T; y=-z; r=np.hypot(x+11,y+12); 
for lo in range(0,400,20):
    m=(r>=lo)&(r<lo+20)&(y<0+5)&(h<60)
    if m.any(): print(lo, m.sum(),"foam",np.round(np.percentile(f[m],(10,50,90)),2),"height",np.round(np.percentile(h[m],(0,50,100)),2),"speed",np.round(np.median(np.hypot(*w[m].T)),2))
