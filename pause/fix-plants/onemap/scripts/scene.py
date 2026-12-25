"""scene.py OUT: the campus as a scene of its own with the rules of the copy, in the frame of the region and on its cells, so that same.py can compare it to the squares cell by cell."""
import dataclasses, json, sys, time
from pathlib import Path
sys.stdout.reconfigure(encoding="utf-8"); sys.path.insert(0, "C:/Users/enoke/AppData/Local/Temp/claude/s/579422097956/scratchpad/onemap/root")
if __name__ == "__main__":
    from worldgen.analysis import photo_colours
    from worldgen.compose import package, skyline
    from worldgen.geo import Grid
    from worldgen.region import Region
    from worldgen.sources import photos
    from worldgen.sources.geocode import Place
    old = json.loads(Path("C:/Users/enoke/Desktop/Program/GAME/data/scenes/清華大學與交通大學/scene.json").read_text("utf-8"))
    region = Region.load("新竹"); at = tuple(round(float(v) / 2) * 2 for v in region.frame.to_local(old["lat"], old["lon"])); print("centre in the region", at)
    package.LocalFrame = lambda lat, lon: region.frame.moved(*at)
    package.Grid = lambda size, spacing: Grid(size, spacing, at)
    photos.search = lambda *a, **k: []; photo_colours.analyse = lambda *a, **k: {**old["photos"], "photos": []}
    package.indoors.write = lambda *a, **k: None; skyline.write = lambda *a, **k: None
    fields = {f.name for f in dataclasses.fields(Place)}
    place = Place(**{k: v for k, v in {"name": old["name"], "label": old["label"], "kind": old["kind"], "lat": old["lat"], "lon": old["lon"], "aliases": [old["name"]]}.items() if k in fields})
    t = time.time(); folder = package.build(place, Path(sys.argv[1]), lambda s: print(f"{time.time() - t:5.0f} s {s}", flush=True)); print("built", folder, round(time.time() - t), "s")
    s = json.loads((folder / "scene.json").read_text("utf-8")); s["at"] = at; (folder / "scene.json").write_text(json.dumps(s, ensure_ascii=False, indent=1), "utf-8")
