import sys,json,numpy as np
sys.path.insert(0,".")
from worldgen.geo import Grid, LocalFrame
from worldgen.sources import elevation
s=json.load(open("data/scenes/skogafoss/scene.json",encoding="utf8"))
fr=LocalFrame(s["lat"],s["lon"]); a,b=Grid(2048,2.0),Grid(1025,60.0)
d=elevation.fetch(fr); print(d.source,d.near.shape,d.datum_shift)
np.save(sys.argv[1],d.near)
