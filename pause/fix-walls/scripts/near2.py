"""near2.py x y r: features of the map near a place of the campus scene (y north)"""
import sys, json; import numpy as np; from shapely.geometry import Point, Polygon, LineString
sys.stdout.reconfigure(encoding="utf-8")
x,y,r=map(float,sys.argv[1:4]); f=json.load(open("data/scenes/清華大學與交通大學/features.json",encoding="utf-8")); p=Point(x,y)
for q in f:
    pts=np.array(q["points"],float); 
    if not len(pts): continue
    pts=pts[:,:2]
    g=Polygon(pts) if q["shape"]=="area" and len(pts)>3 else LineString(pts) if len(pts)>1 else Point(pts[0])
    if not g.is_valid: g=g.buffer(0)
    d=g.distance(p)
    if d<r: print(round(d,1),q["kind"],q["type"],q["shape"],{k:v for k,v in q["tags"].items() if not k.startswith("addr")},[round(float(v),1) for v in g.centroid.coords[0]],round(g.area), len(pts))
