"""Profile of a course through a fall, as surveyed, for some scene."""
import sys, json, pathlib, numpy as np
from worldgen.compose import package, falls as F, terrain
orig=F.find
def spy(features, courses, height, step, least=4.0):
    r=orig(features,courses,height,step,least)
    for f in r:
        c=courses[f["course"]]; fine=terrain._along(c["path"],1.0); g=height(fine[:,0],fine[:,1])
        k=int(np.hypot(*(fine-[f["x"],f["y"]]).T).argmin())
        print(f["name"],"top %.1f foot %.1f radius %.0f"%(f["top"],f["foot"],f["radius"]), "map height",[i["tags"].get("height") for i in features if i["tags"].get("name")==f["name"] and i["type"]=="waterfall"][:2])
        print("   ", " ".join(f"{d}:{g[k+d]:.0f}" for d in list(range(-200,260,10)) if 0<=k+d<len(g)))
    raise KeyboardInterrupt
F.find=spy
from worldgen.sources import geocode
name=sys.argv[1]
s=json.load(open(f"data/scenes/{name}/scene.json",encoding="utf-8"))
try: package.build(geocode.named(name,f"{s['lat']},{s['lon']}") if len(sys.argv)>2 else geocode.find(name), scenes_dir=pathlib.Path("C:/Users/enoke/AppData/Local/Temp/claude/s/579422097956/scratchpad/photo/vista/tmp"))
except KeyboardInterrupt: pass
