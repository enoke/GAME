import sys; sys.path.insert(0,"."); sys.stdout.reconfigure(encoding="utf-8")
from worldgen.region import Region
from worldgen.region.sources import use
from worldgen.region.square import _elements
from worldgen.sources import osm
from shapely.geometry import LineString,Polygon,Point
r=Region.load("新竹"); use(r)
for s in sys.argv[1:]:
    x,y=map(float,s.split(",")); f=r.frame.moved(x,y); print("==",s,"%.6f,%.6f"%r.frame.to_latlon(x,y)); rows=[]
    for q in osm.read(f,_elements(f.bounds(120))):
        p=[t[:2] for t in q["points"]]
        try: g=Point(p[0]) if len(p)<2 else Polygon(p) if q["shape"]=="area" and len(p)>3 else LineString(p)
        except Exception: continue
        d=g.distance(Point(0,0))
        if d<45: rows.append((round(d,1),q["kind"],q["type"],q["shape"],round(g.area),{k:v for k,v in q["tags"].items() if k in("name","layer","bridge","tunnel","surface","lanes","ford","intermittent")}))
    for t in sorted(rows,key=lambda t:t[0])[:9]: print("  ",t)
