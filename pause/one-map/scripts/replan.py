"""replan.py ROUTE...: the routes of onemap/routes planned again (ends and some places between them kept) with ways that do not lead through houses."""
import re, subprocess, sys
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import numpy as np
sys.path.insert(0, "."); from worldgen.region import Region
f = Region.load("新竹").frame
def plan(name):
    t = [tuple(map(float, p.split(","))) for p in re.search(r"--trail=(\S+)", open(f"../onemap/routes/{name}.txt").read()).group(1).split(";")]
    far = np.r_[0, np.cumsum(np.hypot(*np.diff(np.array(t), axis=0).T))]; keep = [int(np.argmin(np.abs(far - far[-1] * k))) for k in np.linspace(0, 1, 5)]
    spots = ["%.6f,%.6f" % f.to_latlon(t[i][0], -t[i][1]) for i in keep]
    o = subprocess.run([sys.executable, "-X", "utf8", "tools/walkroute.py", "新竹", *spots], capture_output=True, text=True, encoding="utf8")
    if o.stdout.strip(): Path(f"logs/{name}.txt").write_text(o.stdout.strip())
    return f"{name}: was {far[-1]:.0f} m, now {o.stderr.strip()[-200:]}"
with ThreadPoolExecutor(1) as pool:
    for line in pool.map(plan, sys.argv[1:]): print(line, flush=True)
