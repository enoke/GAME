"""rivers.py WHAT... : on paper, does a river stand above its banks or lie dry? The rules of today beside those of the last commit. WHAT is a scene, or REGION:column,row."""
import sys, json, importlib.util, time
from pathlib import Path
import numpy as np
from scipy import ndimage as nd
sys.path.insert(0, "."); sys.stdout.reconfigure(encoding="utf-8")
from worldgen.compose import package, water, falls
from worldgen.geo import Grid
HERE = Path(__file__).parent
def load(name):
    s = importlib.util.spec_from_file_location(f"worldgen.compose.old_{name}", HERE / "oldmod" / f"{name}.py"); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m
old = load("water"); old.waterfalls = load("falls")

class Enough(Exception): pass
def scene(name):
    """Everything that run_water gets when this scene is built, from the cache."""
    s = json.loads(Path("data/scenes", name, "scene.json").read_text("utf-8")); got = {}
    from worldgen.sources import elevation, landcover, osm
    from worldgen.sources.geocode import Place
    def gather(place, frame, near_grid, far_grid, log):
        return {"elevation": elevation.fetch(frame, log), "cover": landcover.classes(frame, near_grid), "far_cover": landcover.classes(frame, far_grid),
                "satellite": landcover.reflectance(frame, near_grid), "far_satellite": landcover.reflectance(frame, far_grid), "map": osm.fetch(frame, near_grid.half)}, {}
    def stop(*a): got["a"] = a; raise Enough
    package.gather, keep = gather, package.run_water; package.run_water = stop
    fields = {k: s[k] for k in ("name", "label", "kind", "lat", "lon") if k in s}
    import dataclasses
    p = Place(**{f.name: fields.get(f.name, f.default if f.default is not dataclasses.MISSING else () if f.default_factory is dataclasses.MISSING else f.default_factory()) for f in dataclasses.fields(Place)})
    try: package.build(p, HERE / "nowhere", lambda t: None)
    except Enough: pass
    package.run_water = keep
    return got["a"]

def look(name, near, level, wet, land, grid, lines, skip):
    """near: ground with beds. skip: sea and lakes. land: before the beds."""
    if tag == "now":
        import pickle
        np.savez_compressed(HERE / "paper" / (name.replace(":", "_") + ".npz"), h=near, level=level, wet=wet, skip=skip, land=land)
        pickle.dump((grid, [{k: v for k, v in l.items() if not callable(v)} for l in lines]), open(HERE / "paper" / (name.replace(":", "_") + ".pkl"), "wb"))
    river = wet & ~skip & (level > -1e4)
    if not river.any(): print("   no river"); return
    away, (r, c) = nd.distance_transform_edt(~river, return_indices=True)
    rim = (away > 0) & (away < 2.5) & ~wet
    over = (level[r, c] - near)[rim]
    depth = (level - near)[river]
    dry = tot = 0; spots = []
    for line in lines:
        from worldgen.compose.terrain import _along
        path = _along(line["path"], 4.0); run = np.linspace(0, len(line["path"]) - 1, len(path))
        lost = np.interp(run, np.arange(len(line["path"])), np.asarray(line.get("lost", np.zeros(len(line["path"]))), float)) > 0.01
        inside = (np.abs(path) < grid.half - 60).all(1) & ~lost
        for f in line.get("falls", ()): inside &= np.abs(run - f["run"]) > 3
        rr, cc = (np.rint(v).astype(int) for v in grid.index(path[inside, 0], path[inside, 1]))
        no = ~(wet[rr, cc]); tot += len(rr); dry += no.sum(); spots += path[inside][no].tolist()
    print(f"   {river.sum() * grid.spacing**2 / 1e4:7.1f} ha  depth 5/50/95 % {np.round(np.percentile(depth, (5, 50, 95)), 2)}  most {depth.max():.1f}  | bank below the water: {(over > 0.02).mean():.2%} of {rim.sum()} cells, worst {over.max():.2f} m"
          f"  | course without water {dry}/{tot} points" + (f" near {np.round(spots[0])}" if spots else ""))
    if (over > 0.02).any():
        yy, xx = np.nonzero(rim); k = np.argsort(-over)[:3]; print("     worst banks at", [(round(float(grid.x()[xx[i]])), round(float(grid.y()[yy[i]])), round(float(over[i]), 2)) for i in k])

for what in sys.argv[1:]:
    t = time.time(); print("==", what, flush=True)
    if ":" in what:
        import pickle
        from worldgen.region import Region, square, build
        name, at = what.split(":"); column, row = map(int, at.split(","))
        about = json.loads(Path("data/regions", name, "region.json").read_text("utf-8")); region = Region(name, about["lat"], about["lon"])
        b = square.Builder(region); frame, grid = region.square(column, row)
        raw, sea = square.heights(frame, grid)
        label, count = nd.label(sea); large = np.bincount(label.ravel()) * 4.0 > 20000; large[0] = False; sea = large[label]
        near = square.terrain.roughen(raw, grid, square.RESOLUTION, square.ground.bareness(square.landcover.reflectance(frame, grid)))
        for tag, m in (("now", water),):
            local = m.Local(b.plan["water"], grid); h, level, wet = m.apply(local, near.copy(), grid, sea)
            lakes = m._mask(m.shapely.union_all([p["shape"] for p in local.still]), grid) if local.still else np.zeros(wet.shape, bool)
            print("  ", tag); look(what, h, level, wet, near, grid, local.lines, sea | nd.binary_dilation(lakes, iterations=3))
    else:
        features, near, grid, far, far_grid, still, resolution, log = scene(what)
        for tag, m in (("now", water),):
            package.water, package.falls = m, m.waterfalls
            h, run = package.run_water(features, near.copy(), grid, far, far_grid, still, resolution, lambda t: None)
            print("  ", tag, "resolution", resolution); look(what, h, run["level"], run["wet"] | still, near, grid, run["local"].lines, nd.binary_dilation(still, iterations=3))
    print(f"   {time.time() - t:.0f} s", flush=True)
