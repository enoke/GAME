import json, numpy as np
from worldgen.region import files
s=json.load(open("data/scenes/skogafoss/scene.json",encoding="utf-8"))
n=s["near"]["size"]; sp=s["near"]["spacing"]
h=np.fromfile("data/scenes/skogafoss/near.r32","<f4").reshape(n,n)
about,sec=files.read(__import__("pathlib").Path("data/scenes/skogafoss/water.land"))
v=np.frombuffer(sec["water.vertex"],"<f4").reshape(-1,3); foam=np.frombuffer(sec["water.foam"],"<f4").reshape(-1,2)[:,0]
f=s["water"]["falls"][0]; print(f)
from scipy.spatial import cKDTree
t=cKDTree(v[:,[0,2]])
for d in range(-10,140,5):
    x=f["x"]+f["ahead"][0]*d; y=f["y"]+f["ahead"][1]*d; z=-y
    c=int(round(x/sp+n/2)); r=int(round(z/sp+n/2))
    k=t.query([x,z])[1]
    print(d, round(x,1),round(z,1),"ground %.2f"%h[r,c],"water %.2f"%v[k,1],"foam %.2f"%foam[k], "away %.1f"%np.hypot(*(v[k,[0,2]]-[x,z])))
