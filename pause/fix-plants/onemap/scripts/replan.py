"""replan.py: the plan of the region with the rules of the copy."""
import sys, time
sys.path.insert(0, "C:/Users/enoke/AppData/Local/Temp/claude/s/579422097956/scratchpad/onemap/root")
if __name__ == "__main__":
    from worldgen import config
    from worldgen.region import Region, plan
    region = Region.load("新竹"); print(region.work, region.folder, flush=True)
    assert "onemap" in str(region.work)
    t = time.time(); p = plan.make(region, lambda s: print(f"{time.time() - t:5.0f} s {s}", flush=True))
    piped = [c for c in p["water"]["courses"] if c.get("pipes")]
    print(f"{time.time() - t:.0f} s; {sum(len(c['pipes']) for c in piped):,} pipes under roads on {len(piped):,} courses, {sum((b - a) * 10 for c in piped for a, b in c['pipes']) / 1000:.0f} km of {sum(len(c['path']) for c in p['water']['courses']) / 100:.0f} km")
