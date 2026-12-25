"""fresh.py start | COLUMN,ROW ... | AREA,...: the region 新竹 with the rules of this copy. "start" throws away what older rules made (plan, colours, places of landmarks) in the copy."""
import pickle, shutil, sys, time
from pathlib import Path
ROOT = Path(__file__).resolve().parent; sys.path.insert(0, str(ROOT)); sys.stdout.reconfigure(encoding="utf-8", line_buffering=True)
WORK = ROOT / "data/regions/新竹"
if __name__ == "__main__":
    from worldgen.analysis import photo_colours
    from worldgen.region import Region, build
    from worldgen.sources import photos
    assert "round4" in str(Region.load("新竹").work) and "round4" in str(Region.load("新竹").folder)
    kept = ROOT / "logs/photos.pkl"
    if not kept.exists():
        kept.parent.mkdir(exist_ok=True); kept.write_bytes(pickle.dumps(pickle.loads((WORK / "colours.pkl").read_bytes())["photos"]))
    if sys.argv[1] == "start":  # then a build without force makes everything, and one that was interrupted goes on where it stopped
        for name in (*(["plan.pkl", "colours.pkl"] if "plan" in sys.argv else []), "landmarks.json", "wide.npz"): (WORK / name).unlink(missing_ok=True)
        for file in [*(WORK / "ground").iterdir(), *(WORK / "squares").glob("*.json")]: file.unlink()
        print("cleared"); sys.exit()
    photos.search = lambda *a, **k: []
    photo_colours.analyse = lambda *a, **k: pickle.loads(kept.read_bytes())
    build.WORKERS = int(__import__("os").environ.get("WORKERS", build.WORKERS))
    what, t = sys.argv[1:], time.time()
    chosen = [tuple(int(v) for v in w.split(",")) for w in what] if what[0][-1].isdigit() else None
    build.build("新竹", ["新竹市", "新竹縣"], only=None if chosen else what, squares=chosen, log=lambda text: print(text, flush=True))
    print("took", round(time.time() - t), "s")
