"""small.py nthu|nycu: doors of the unnamed houses against the outlines of all houses"""
import sys, json; sys.path.insert(0,"C:/Users/enoke/AppData/Local/Temp/claude/s/579422097956/scratchpad/walls/r3"); sys.stdout.reconfigure(encoding="utf-8")
import numpy as np; from pathlib import Path; from shapely import LineString
from worldgen.geo import LocalFrame, Grid
from worldgen.compose import terrain
from worldgen.landmarks import nthu, nycu
from worldgen.landmarks.nthu import kit as K, buildings
S=Path("C:/Users/enoke/Desktop/Program/GAME/data/scenes/清華大學與交通大學"); sc=json.loads((S/"scene.json").read_text("utf-8")); fr=LocalFrame(sc["lat"],sc["lon"]); g=Grid(sc["near"]["size"],sc["near"]["spacing"])
near=np.fromfile(S/"near.r32","<f4").reshape(g.size,g.size); at=lambda x,y:terrain.sample(near,g,x,y)
mod={"nthu":nthu,"nycu":nycu}[sys.argv[1]]
f=[q for q in json.loads((S/"features.json").read_text("utf-8")) if q["kind"]!="worldgen"]; mod.amend(f)
m=K.Campus(fr,at); m.learn_ways(f)
drawn=dict(drawn=(nycu.blocks.GLASS_STAIR,)) if mod is nycu else {}
buildings.others(m,f,mod.replaces,mod.rooms.plain,mod.FOLDER,**drawn)
bad=0
for h in m.houses:
    d=[d for d in h.doors if not d.roof]
    if not d: print("no door",h.key,h.name); continue
    d=d[0]; p=np.asarray(d.place)[:2]; o=K.outward(d.heading); own=h.volumes[0].shape; ray=LineString([p+o*0.15,p+o*2.5]).buffer(0.6,cap_style="flat")
    hit=[m.built.geometries[i] for i in m.built.query(ray,predicate="intersects")]; print([(round(q.area),round(q.intersection(own).area),round(own.area)) for q in hit]) if h.key.startswith("2450") else None; hit=[q for q in hit if q.intersection(own).area<0.8*min(q.area,own.area)]
    if hit or h.key.startswith(("038f","2450","6d11","c873")): print("WALL" if hit else "free",h.key[:8],h.name,round(own.area),"m2 scene",np.round(m.scene(p),2),"heading",round(d.heading)%360,"storeys",h.volumes[0].storeys,[round(q.area) for q in hit]); bad+=bool(hit)
print(len(m.houses),"houses",bad,"into walls")
