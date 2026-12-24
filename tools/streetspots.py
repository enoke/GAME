"""python -X utf8 tools/streetspots.py REGION name,lat,lon ...: views along the nearest street, as an --at argument for tools/game.sh."""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from worldgen.region import Region
from worldgen.region.square import _elements
from worldgen.region.sources import use
from worldgen.sources import osm

region = Region.load(sys.argv[1])
use(region)
views = []
for spot in sys.argv[2:]:
    name, lat, lon, *hour = spot.split(",")
    x, y = region.frame.to_local(float(lat), float(lon))
    frame = region.frame.moved(x, y)
    best = None
    for item in osm.read(frame, _elements(frame.bounds(250))):
        if item["kind"] == "highway" and item["shape"] == "line" and item["type"] in ("primary", "secondary", "tertiary", "residential", "unclassified") and item["tags"].get("tunnel", "no") == "no":
            line = np.asarray(item["points"], float)
            for a, b in zip(line, line[1:]):
                run = np.hypot(*(b - a))
                if run < 12:
                    continue
                t = np.clip(np.dot(-a, b - a) / run**2, 0.1, 0.9)
                p = a + t * (b - a)
                if best is None or np.hypot(*p) < best[0]:
                    best = np.hypot(*p), p, (b - a) / run, item["tags"].get("name", "")
    if best:
        _, p, way, street = best
        q = p + way * 40
        print(name, street, file=sys.stderr)
        views.append(f"{name},{p[0] + x:.1f},1.7,{-(p[1] + y):.1f},{q[0] + x:.1f},3,{-(q[1] + y):.1f}" + (f",{hour[0]}" if hour else ""))
print("--at=" + ";".join(views))
