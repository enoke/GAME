"""lake1.py V : the lakes of the campus scene as lakes.py finds them, and what lies around 成功湖."""
import json, sys, time, pickle
from pathlib import Path
import numpy as np
sys.path.insert(0, ".")
from worldgen.compose import package, lakes, bare_earth
from worldgen.geo import Grid, LocalFrame
from worldgen import landmarks
from worldgen.sources import elevation, landcover, osm
K = Path(sys.argv[1]) / "lake1.pkl"
s = json.load(open("data/scenes/清華大學與交通大學/scene.json", encoding="utf8"))
frame = LocalFrame(s["lat"], s["lon"]); ng, fg = Grid(package.NEAR_SIZE, package.NEAR_SPACING), Grid(package.FAR_SIZE, package.FAR_SPACING)
if not K.exists():
    t = time.time()
    data = elevation.fetch(frame, print); m = osm.fetch(frame, ng.half)
    for l in landmarks.inside(frame, ng.half):
        if hasattr(l, "amend"): l.amend(m)
    pickle.dump((data, landcover.classes(frame, ng), landcover.classes(frame, fg), m), open(K, "wb")); print("fetched", time.time() - t)
data, cover, far_cover, m = pickle.load(open(K, "rb"))
print(data.source, data.resolution, data.near.shape)
near = bare_earth.bare_ground(data.near, ng, cover, m) if data.resolution >= 30 else data.near
got = lakes.find(near, ng, cover, data.far, fg, far_cover, m)
for l in got:
    if not l["touches"]: continue
    r, c = np.nonzero(l["near"]); print(l["name"], round(l["level"], 2), round(l["area"]), "x", ng.x()[c.min()], ng.x()[c.max()], "y", ng.y()[r.min()], ng.y()[r.max()])
    from scipy import ndimage
    away = ndimage.distance_transform_edt(~l["near"]) * ng.spacing; inn = ndimage.distance_transform_edt(l["near"]) * ng.spacing
    print("   ground by distance from the shore:", {f"{a}..{b}": np.round(np.percentile(near[(away > a) & (away <= b)], (5, 25, 50, 75)), 2).tolist() for a, b in ((0, 4), (4, 8), (8, 14), (14, 24))}, "inside", np.round(np.percentile(near[l["near"]], (5, 25, 50, 75, 95)), 2).tolist(), "deep", np.round(np.percentile(near[inn > 0.6 * inn.max()], (5, 50, 95)), 2).tolist())
def show(mask, x0, x1, y0, y1, step=3):
    c0, c1 = sorted(int(ng.index(x, 0)[1]) for x in (x0, x1)); r0, r1 = sorted(int(ng.index(0, y)[0]) for y in (y0, y1))
    for r in range(r0, r1, step): print("".join("#" if mask[r, c] else "." for c in range(c0, c1, 2)), " ".join(f"{near[r, c]:.1f}" for c in range(c0, c1, 14)))
l = next(l for l in got if l["name"] == "成功湖")
show(l["near"], -60, 280, 150, 560)
print("cover water"); show(cover == 80, -60, 280, 150, 560, 6)
