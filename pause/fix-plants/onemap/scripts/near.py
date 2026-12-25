"""What lies around the pieces of road that nothing leads to in the squares (2, 2), (-3, 10) and (-5, 6)."""
import sys
sys.path.insert(0, "C:/Users/enoke/Desktop/Program/GAME/tools")
import numpy as np, roadnet
from shapely import LineString
from worldgen.region import Region, SIDE
r = Region.load("新竹")
ways = [w for w in roadnet.ways(r) if len(w["points"]) > 1]
lines = [LineString(np.asarray(w["points"], float)[:, :2]) for w in ways]
there = {s for area in r.areas for s in r.squares(area)}; print("squares", [k in there for k in ((-5, 5), (-5, 6), (-6, 5), (-6, 6))])
for lat, lon in ((24.64953, 121.20554), (24.49966, 121.08779), (24.57569, 121.04503)):
    x, y = (float(v) for v in r.frame.to_local(lat, lon))
    here = LineString([(x, y), (x + .1, y)])
    near = sorted(((l.distance(here), k) for k, l in enumerate(lines) if l.distance(here) < 600))[:14]
    print("==", lat, lon, round(x), round(y))
    for d, k in near:
        print(round(d, 1), ways[k]["type"], {a: b for a, b in ways[k]["tags"].items() if a != "highway"}, round(lines[k].length), "m, ends", [[round(float(v), 5) for v in r.frame.to_latlon(*lines[k].coords[e])] for e in (0, -1)])
