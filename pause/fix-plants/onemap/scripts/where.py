"""which square has the path that ends at the border"""
import sys; sys.path.insert(0,"C:/Users/enoke/AppData/Local/Temp/claude/s/579422097956/scratchpad/onemap/root")
import numpy as np, borders as B
from pathlib import Path
M=Path("C:/Users/enoke/AppData/Local/Temp/claude/s/579422097956/scratchpad/onemap/made/scenes/新竹/squares"); np.set_printoptions(suppress=True,linewidth=200)
for k,s in (((-7,-6),"east"),((-6,-6),"west")):
    g=B.gather(M,k,False); print(k,g["paths"])
    for n,e in g["sides"][s]["sheets"]:
        if n=="path": print(np.round(e.reshape(-1,6),2))
