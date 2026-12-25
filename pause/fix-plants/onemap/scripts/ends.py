"""ends.py [ROOT]: why does a strip of road at a border have no other side? Reads borders.json."""
import json, pickle, sys
from collections import Counter
ROOT = sys.argv[1] if len(sys.argv) > 1 else "C:/Users/enoke/Desktop/Program/GAME"
sys.path.insert(0, ROOT); sys.path.insert(1, "C:/Users/enoke/Desktop/Program/GAME/tools")
import numpy as np, shapely
from worldgen.compose import roads
from worldgen.compose.bridges import is_bridge
from worldgen.region import Region, SIDE
import roadnet
region = Region.load("新竹"); plan = pickle.load(open(region.work / "plan.pkl", "rb"))
ways = roadnet.ways(region); lines = [shapely.LineString(np.asarray(w["points"], float)[:, :2]) for w in ways]; tree = shapely.STRtree(lines)
water = [shapely.LineString(c["path"]) for c in plan["water"]["courses"]]; wide = plan["water"]["wide"] + [s["shape"] for s in plan["water"]["still"]]; wet = shapely.STRtree(water + wide)
found = Counter(); odd = []
for e in json.load(open(region.work / "borders.json", encoding="utf-8")):
    if e["kind"] != "road ends": continue
    x, y = e["at"]; spot = shapely.Point(x, y); flat = abs(y / SIDE - round(y / SIDE)) < abs(x / SIDE - round(x / SIDE))
    border = shapely.LineString([(x - 40, round(y / SIDE) * SIDE), (x + 40, round(y / SIDE) * SIDE)]) if flat else shapely.LineString([(round(x / SIDE) * SIDE, y - 40), (round(x / SIDE) * SIDE, y + 40)])
    near = [k for k in tree.query(spot.buffer(9)) if lines[k].distance(spot) < 9]; road = [k for k in near if roads.is_road(ways[k])]
    crossing = [k for k in road if lines[k].intersects(border) and lines[k].intersection(border).distance(spot) < 9]
    if any(is_bridge(ways[k]) for k in near): why = "a bridge begins"
    elif any(ways[k]["tags"].get("tunnel", "no") != "no" for k in near): why = "a tunnel begins"
    elif len(wet.query(spot.buffer(9), predicate="intersects")): why = "water"
    elif not road: why = "no road here" if not near else "path or track"
    elif not crossing: why = "road ends or runs beside the border"
    elif min(shapely.get_num_points(lines[k]) and min(shapely.Point(lines[k].coords[0]).distance(spot), shapely.Point(lines[k].coords[-1]).distance(spot)) for k in crossing) < 12 and len(crossing) == 1: why = "road ends within 12 m"
    else: why = "?"; odd.append((e["at"], e["squares"], [ways[k]["type"] for k in crossing]))
    found[why] += 1
print(dict(found)); print(len(odd), "not explained", odd[:30])
