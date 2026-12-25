"""addcams.py OUT HOUSE=CAMERA ...: adds the place of the photograph (cams.py) to the views of a house built by view.py"""
import json, sys; sys.path.insert(0, str(__import__("pathlib").Path(__file__).parent))
from pathlib import Path
import numpy as np
from cams import C
d = Path(sys.argv[1]); jobs = json.loads((d / "jobs.json").read_text("utf-8")); cams = {c[0]: c for c in C}
for ask in sys.argv[2:]:
    house, cam = ask.split("="); _, _, _, x, z, h, b, rise, *_, fov = next(v for k, v in cams.items() if k.startswith(cam))
    j = next(j for j in jobs if j["name"].startswith(house)); g = np.fromfile(d / j["ground"], "<f4"); n = int(len(g) ** .5)
    e = float(g[int(np.clip((-z - j["y"]) / 2, 0, n - 1)) * n + int(np.clip((x - j["x"]) / 2, 0, n - 1))]) + h; r = np.radians(b)
    j["views"].append(["p" + str(sum(v[0][0] == "p" for v in j["views"])), x, e, z, x + 40 * np.sin(r), e + 40 * np.tan(np.radians(rise)), z - 40 * np.cos(r), fov])
(d / "jobs.json").write_text(json.dumps(jobs, ensure_ascii=False), "utf-8")
