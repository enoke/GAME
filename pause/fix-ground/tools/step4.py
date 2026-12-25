"""step1.py OUT: package.build of the campus scene with the rules of my copy, as in walls/whole.py, but without models and plants; ends when near.r32, borders.png and streets.land are written."""
import dataclasses, json, sys, time
from pathlib import Path
sys.stdout.reconfigure(encoding="utf-8")
from worldgen import config; M = Path("C:/Users/enoke/Desktop/Program/GAME/data"); config.MAPS_DIR, config.CACHE_DIR = M / "maps", M / "cache"
from worldgen.analysis import photo_colours
from worldgen.compose import package, planting, skyline, town
from worldgen.sources import photos
from worldgen.sources.geocode import Place
OUT = Path(sys.argv[1]); real = Path("C:/Users/enoke/Desktop/Program/GAME/data/scenes/清華大學與交通大學"); old = json.loads((real / "scene.json").read_text("utf-8"))
photos.search = lambda *a, **k: []
photo_colours.analyse = lambda *a, **k: {**old["photos"], "photos": []}
fields = {f.name for f in dataclasses.fields(Place)}
place = Place(**{k: v for k, v in {"name": old["name"], "label": old["label"], "kind": old["kind"], "lat": old["lat"], "lon": old["lon"], "aliases": [old["name"]]}.items() if k in fields})
class Done(Exception): pass
models, streets = package.write_models, package.write_streets
def only_bridges(folder, frame, near, grid, features, houses, built, wet_level, log, decks=None):
    kept["models"] = models(folder, frame, near, grid, features, [], {k: v for k, v in built.items() if k.__name__.rsplit(".", 1)[-1] in ("nthu", "nycu", "qingjiao_path")}, wet_level, log, decks)
    return kept["models"]
kept = {}
def last(*a, **k):
    streets(*a, **k); raise Done
package.write_models, package.write_streets = only_bridges, last
package.write_water = lambda *a, **k: None
import numpy as np, shapely
from worldgen.compose.terrain import sample
def trees_of_now(height, grid, share, cover, reflect, features, *a, **k):
    """The trees that stand there now, without those on new squares and flights."""
    raw, parts = (real / "trees.bin").read_bytes(), []
    for t in old["woods"]["tiles"]:
        q = np.frombuffer(raw, planting.RECORD, t["count"], t["at"] + 257 * 4)
        parts.append(np.stack([t["x"] + q["x"] / 64, -(t["z"] + q["z"] / 64), q["look"] // 2, (q["size"] / 255.0) ** 2 * planting.TALLEST, q["yaw"] / 256 * 2 * np.pi, q["hue"] / 255, q["light"] / 255, q["crowd"] / 255]))
    v = np.concatenate(parts, 1); new = []
    for f in features:
        if f["tags"].get("worldgen:court") and f["kind"] == "highway":
            p = np.asarray(f["points"], float)[:, :2]; new.append(shapely.Polygon(p).buffer(0.6) if f["shape"] == "area" else shapely.LineString(p).buffer(float(f["tags"].get("width", 2)) / 2 + 0.8))
    tree = shapely.STRtree(new); hit = tree.query(shapely.points(v[0], v[1]), predicate="intersects")[0]; v = np.delete(v, np.unique(hit), 1)
    kept["grid"], kept["trees"] = grid, {"x": v[0], "y": v[1], "z": sample(height, grid, v[0], v[1]), "kind": v[2].astype(int), "height": v[3], "turn": v[4], "hue": v[5], "light": v[6], "crowd": v[7]}
    return kept["trees"]
planting.scatter = trees_of_now
t = time.time()
try: package.build(place, OUT, log=lambda *a: print(round(time.time() - t), *a, flush=True))
except Done:
    folder = OUT / "清華大學與交通大學"; woods = planting.write(folder / "trees.bin", planting.tiles(kept["trees"], kept["grid"].half))
    (folder / "part.json").write_text(json.dumps({"models": kept["models"], "woods": woods}, ensure_ascii=False, default=float), "utf-8"); print("done", round(time.time() - t), "s")
