import sys, json; sys.path.insert(0,"C:/Users/enoke/AppData/Local/Temp/claude/s/579422097956/scratchpad/walls/r3"); import numpy as np
from pathlib import Path
from worldgen.mesh import Mesh
from worldgen.landmarks.nycu import garden
W=Path("C:/Users/enoke/AppData/Local/Temp/claude/s/579422097956/scratchpad/walls/v76"); W.mkdir(exist_ok=True)
m=Mesh(); g=lambda x,y: np.zeros(np.shape(x)) if np.ndim(x) else 0.0; print(garden.nine_thoughts(m,0,0,g), m.triangles); m.write(W/"0.glb", ground=g)
np.zeros(121*121,"<f4").tofile(W/"0.r32"); (W/"jobs.json").write_text(json.dumps([dict(name="p",file="0.glb",ground="0.r32",x=-120.0,y=-120.0,views=[["a",-9,1.6,11,0,2.2,0,50],["b",1,1.6,13,0,2.2,0,50],["c",12,7,9,0,2.2,0,45]])]))
