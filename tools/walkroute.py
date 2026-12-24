"""python -X utf8 tools/walkroute.py REGION lat,lon lat,lon ...: the shortest way on foot past these places, as a --trail argument for tools/game.sh."""
import heapq
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from worldgen.region import Region
from worldgen.region.sources import use
from worldgen.region.square import _elements
from worldgen.sources import osm

region = Region.load(sys.argv[1])
use(region)
stops = np.array([region.frame.to_local(*map(float, spot.split(","))) for spot in sys.argv[2:]])
middle, reach = stops.mean(0), float(np.abs(stops - stops.mean(0)).max()) + 300
frame = region.frame.moved(*middle)
ways, places = {}, {}
for item in osm.read(frame, _elements(frame.bounds(reach))):
    if item["kind"] == "highway" and item["shape"] == "line" and item["type"] not in ("motorway", "trunk", "motorway_link", "trunk_link", "construction", "proposed"):
        slow = 1.0 if item["type"] in ("footway", "path", "pedestrian", "steps") else 1.15
        points = [tuple(np.round(p, 1)) for p in item["points"]]
        for a, b in zip(points, points[1:]):
            run = float(np.hypot(b[0] - a[0], b[1] - a[1])) * slow
            ways.setdefault(a, []).append((b, run)), ways.setdefault(b, []).append((a, run))
nodes = list(ways)
closest = lambda p: nodes[int(np.hypot(*(np.array(nodes) - p).T).argmin())]
trail = []
for start, goal in zip(stops - middle, stops[1:] - middle):
    start, goal = closest(start), closest(goal)
    best, back, queue = {start: 0.0}, {}, [(0.0, start)]
    while queue:
        far, here = heapq.heappop(queue)
        if here == goal:
            break
        for there, run in ways[here]:
            if far + run < best.get(there, np.inf):
                best[there], back[there] = far + run, here
                heapq.heappush(queue, (far + run, there))
    leg = [goal]
    while leg[-1] != start:
        leg.append(back[leg[-1]])
    trail += leg[::-1]
trail = np.array(trail) + middle
print(f"{np.hypot(*np.diff(trail, axis=0).T).sum():.0f} m", file=sys.stderr)
print("--trail=" + ";".join(f"{x:.1f},{-y:.1f}" for x, y in trail))
