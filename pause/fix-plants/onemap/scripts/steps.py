"""steps.py: the campus ground as a build makes it, from the raw heights on, with lay_paths of before and of now; steps along ways and before doors measured in both."""
import importlib.util, json, sys, time
from pathlib import Path
import numpy as np
from shapely import STRtree
from shapely.geometry import LineString, Point, Polygon
G = "C:/Users/enoke/Desktop/Program/GAME"; sys.path.insert(0, G)
from worldgen.geo import Grid, LocalFrame
from worldgen.compose import ground, package, terrain
from worldgen.compose.roads import is_road
from worldgen.sources import elevation, landcover, osm
from worldgen import landmarks
from worldgen.landmarks import nthu, nycu
from worldgen.landmarks.nthu import kit as K
t0 = time.time(); say = lambda *a: print(round(time.time() - t0), "s", *a, flush=True)
spec = importlib.util.spec_from_file_location("worldgen.compose.terrain_before", "C:/Users/enoke/AppData/Local/Temp/claude/s/579422097956/scratchpad/onemap/before_unify/terrain.py"); before = importlib.util.module_from_spec(spec); spec.loader.exec_module(before)
about = json.loads(Path(G, "data/scenes/清華大學與交通大學/scene.json").read_text("utf-8")); frame, g = LocalFrame(about["lat"], about["lon"]), Grid(2048, 2.0)
data = elevation.fetch(frame, lambda t: None); say(data.source, data.resolution, data.near.shape)
base = terrain.roughen(data.near, g, data.resolution, ground.bareness(landcover.reflectance(frame, g)))
far = data.far; say("raw")
result = {}
for name, lay in (("before", before.lay_paths), ("now", terrain.lay_paths)):
    F = osm.fetch(frame, g.half); famous = landmarks.inside(frame, g.half)
    for m in famous:
        if hasattr(m, "amend"): m.amend(F)
    near, running = package.run_water(F, base.copy(), g, far, Grid(1025, 60.0), np.zeros(base.shape, bool), data.resolution, lambda t: None)
    wet = running["wet"] if running else np.zeros(base.shape, bool); s = time.time()
    h = lay(near, g, F, wet); took = time.time() - s; bare = h.copy()
    for m in famous:
        if hasattr(m, "site"):
            try: h = terrain.level_sites(h, g, m.site(frame, lambda x, y, h=h: terrain.sample(h, g, x, y), F))
            except LookupError: pass
    say(name, "lay_paths took", round(took, 1), "s"); at = lambda p: terrain.sample(h.astype(np.float32), g, p[:, 0], p[:, 1])
    courts = STRtree([Polygon(np.asarray(x["points"])[:, :2]).buffer(0) for x in F if K.COURT in x["tags"] and x["shape"] == "area" and x["kind"] == "highway"])
    rows = {k: [] for k in ("paths near doors", "roads near doors", "all paths", "all roads")}; marks = []
    for x in F:
        if x["kind"] != "highway" or x["shape"] != "line" or len(x["points"]) < 2 or x["tags"].get("tunnel", "no") != "no" or x["tags"].get("bridge", "no") != "no" or x["type"] == "steps": continue
        l = LineString(np.asarray(x["points"], float)[:, :2]); s = np.arange(0, l.length, 0.5)
        if len(s) < 3: continue
        p = np.array([l.interpolate(v).coords[0][:2] for v in s]); inside = np.abs(p).max(1) < 1800
        d = np.abs(np.diff(at(p))); close = np.array([courts.query(Point(q), predicate="dwithin", distance=8).size > 0 for q in p[::4]]).repeat(4)[:len(p)]
        kind = "roads" if is_road(x) else "paths"
        rows["all " + kind].append(d[inside[1:]]); rows[kind + " near doors"].append(d[(inside & close)[1:]])
        marks.append(np.column_stack([p[1:], d])[inside[1:]])
    for k, v in rows.items():
        v = np.concatenate(v); print(f"   {k:18s} {len(v):7d} half metres, 50/95/99 % {np.percentile(v, 50):.3f} {np.percentile(v, 95):.3f} {np.percentile(v, 99):.3f}, largest {v.max():.2f}, above 15 cm {np.mean(v > .15):.2%} ({(v > .15).sum()})")
    models, doors = [], []
    for m in (nthu, nycu):
        c = K.Campus(frame, lambda x, y: terrain.sample(h, g, x, y), far=True); m._houses(c, F)
        for q in c.houses:
            for d in q.doors:
                if not d.roof:
                    a = np.radians(d.heading); p, r = c.scene(np.array([d.place, d.place + np.array([np.sin(a), np.cos(a)])])); doors.append([*p, *(r - p), d.width, d.z, d.main])
    doors = np.array(doors, float); main = doors[doors[:, 6] > 0]; r = lambda k: main[:, 5] - at(main[:, :2] + main[:, 2:4] * k)
    print(f"   main doors {len(main)}: ground above the floor 1 m out {(r(1) < -.02).sum()}, 5 m out {(r(5) < -.05).sum()}; floor above ground 2 m out 5/50/95 % {np.percentile(r(2), [5, 50, 95]).round(2).tolist()}, 6 m out {np.percentile(r(6), [5, 50, 95]).round(2).tolist()}", flush=True)
    result[name] = h, bare, np.concatenate(marks), main, r(2)
a, b = result["before"], result["now"]; d = np.abs(a[0] - b[0]); say("ground changed: above 1 cm %.2f %%, above 5 cm %.3f %%, largest %.2f m" % ((d > .01).mean() * 100, (d > .05).mean() * 100, d.max()))
worse = (b[2][:, 2] > .15) & (a[2][:, 2] <= .15); better = (a[2][:, 2] > .15) & (b[2][:, 2] <= .15); print("   half metres that are a step now and were none", worse.sum(), "the other way round", better.sum()); i = np.nonzero(worse)[0][np.argsort(-b[2][worse, 2] + a[2][worse, 2])][:12]; print("  ", [(round(b[2][k, 0]), round(b[2][k, 1]), round(float(a[2][k, 2]), 2), round(float(b[2][k, 2]), 2)) for k in i])
print("   doors: change of the floor above the ground, largest", np.abs(a[4] - b[4]).max().round(2))
same = np.hypot(*(a[3][:, :2] - b[3][:, :2]).T); print("   doors that moved more than 0.3 m", (same > .3).sum())
for k in np.nonzero((same > .3) | (np.abs(a[3][:, 5] - b[3][:, 5]) > .15) | (np.abs(a[4] - b[4]) > .15))[0]: print("   door", a[3][k, :2].round(1), "->", b[3][k, :2].round(1), "floor", a[3][k, 5].round(2), "->", b[3][k, 5].round(2), "above ground", a[4][k].round(2), "->", b[4][k].round(2))
