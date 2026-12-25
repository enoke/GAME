import sys,numpy as np
sys.path.insert(0,"."); from worldgen.region import files; from pathlib import Path
a,s=files.read(Path(sys.argv[1])); v=np.frombuffer(s["water.vertex"],"<f4").reshape(-1,3); f=np.frombuffer(s["water.index"],"<i4").reshape(-1,3)
x0,z0,lo,hi=map(float,sys.argv[2:6]); t=v[f]; c=t.mean(1); m=(np.hypot(c[:,0]-x0,c[:,2]-z0)<90)
t,c=t[m],c[m]; n=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]); area=np.linalg.norm(n,axis=1)/2; up=np.abs(n[:,1])/np.maximum(2*area,1e-9)
mid=(c[:,1]>lo)&(c[:,1]<hi)
print(len(t),"triangles; between",lo,hi,":",mid.sum(),"steep",((up<0.8)&(area>.05)).sum())
for q in np.nonzero(mid|((up<0.8)&(area>.05)))[0][:14]: print(np.round(t[q],1).tolist(), round(float(up[q]),2))
h=np.round(c[:,1]).astype(int); print({int(k):int((h==k).sum()) for k in np.unique(h)})
