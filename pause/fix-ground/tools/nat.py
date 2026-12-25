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
    return models(folder, frame, near, grid, features, [], {}, wet_level, log, decks)
def last(*a, **k):
    streets(*a, **k); raise Done
package.write_models, package.write_streets = only_bridges, last
package.write_water = lambda *a, **k: None
none = {k: v[:0] for k, v in dict.fromkeys(("x", "y"), __import__("numpy").zeros(0)).items()}
planting.scatter = lambda *a, **k: none
from worldgen.compose import ground
ground.under_crowns = lambda *a, **k: None
import pickle, numpy as np
from worldgen.compose import terrain
paths = terrain.lay_paths
def keep(near, grid, features, wet):
    result = paths(near, grid, features, wet)
    np.save(OUT / "before.npy", result); pickle.dump((features, grid), open(OUT / "before.pkl", "wb")); raise Done
terrain.lay_paths = keep
t = time.time()
try: package.build(place, OUT, log=lambda *a: print(round(time.time() - t), *a, flush=True))
except Done: print("done", round(time.time() - t), "s")
