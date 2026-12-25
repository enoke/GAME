"""whole.py SCENE build|swap: a whole build beside the scene in use, and later its files in place of the old ones."""
import dataclasses, json, shutil, sys, time; sys.path.insert(0, "."); sys.stdout.reconfigure(encoding="utf-8")
from pathlib import Path
name, what = sys.argv[1:3]
real, beside = Path("data/scenes") / name, Path("C:/Users/enoke/AppData/Local/Temp/claude/s/579422097956/scratchpad/walls/scenes")
if __name__ == "__main__" and what == "build":
    from worldgen.analysis import photo_colours
    from worldgen.compose import package
    from worldgen.sources import photos
    from worldgen.sources.geocode import Place
    old = json.loads((real / "scene.json").read_text("utf-8"))
    photos.search = lambda *a, **k: []
    photo_colours.analyse = lambda *a, **k: {**old["photos"], "photos": []}
    fields = {f.name for f in dataclasses.fields(Place)}
    place = Place(**{k: v for k, v in {"name": old["name"], "label": old["label"], "kind": old["kind"], "lat": old["lat"], "lon": old["lon"], "aliases": [old["name"]]}.items() if k in fields})
    t = time.time(); folder = package.build(place, beside); print("built", folder, round(time.time() - t), "s")
if __name__ == "__main__" and what == "swap":
    fresh, old = beside / name, json.loads((real / "scene.json").read_text("utf-8"))
    new = json.loads((fresh / "scene.json").read_text("utf-8")); new["photos"] = old["photos"]
    for f in fresh.rglob("*"):
        if f.is_file() and f.name not in ("scene.json", "credits.csv", "report.html"):
            to = real / f.relative_to(fresh); to.parent.mkdir(parents=True, exist_ok=True); shutil.copy2(f, to.with_suffix(".new")); to.with_suffix(".new").replace(to)
    for f in real.rglob("*"):
        if f.is_file() and not (fresh / f.relative_to(real)).exists(): print("left over", f)
    (real / "scene.json").write_text(json.dumps(new, ensure_ascii=False, indent=2), "utf-8"); print("swapped")
