import sys, json, time, numpy as np
from pathlib import Path
sys.path.insert(0,"C:/Users/enoke/Desktop/Program/GAME")
from worldgen.compose import skyline
from worldgen.geo import Grid, LocalFrame
t=time.time()
for name in sys.argv[1:] if __name__=="__main__" else ():
    f=Path("data/scenes")/name; s=json.loads((f/"scene.json").read_text("utf-8"))
    g=Grid(s["far"]["size"],s["far"]["spacing"]); h=np.fromfile(f/"far.r32","<f4").reshape(g.size,g.size)
    r=skyline.write(f, LocalFrame(s["lat"],s["lon"]), s["near"]["size"]*s["near"]["spacing"]/2, h, g, print)
    if r: s=json.loads((f/"scene.json").read_text("utf-8")); s["skyline"]=r; (f/"scene.json").write_text(json.dumps(s,ensure_ascii=False,indent=2),"utf-8")
    print(name, r, (f/"skyline.land").stat().st_size/1e6, "MB", time.time()-t)
