"""same.py REGIONS NAME: are the campuses in a region the same as in their own scene? Compares ground, colours, materials, paths, roads and trees.

REGIONS: the folder that holds data/scenes of the region (project or copy). Only squares that are there are looked at."""
import json, struct, sys, zlib
from collections import Counter
from pathlib import Path
import numpy as np
from PIL import Image
from scipy import ndimage
from scipy.spatial import cKDTree
sys.path.insert(0, "C:/Users/enoke/Desktop/Program/GAME")
from worldgen.colour import to_linear
from worldgen.compose.ground import RATIO_LIMIT, shares
from worldgen.compose.planting import NAMES, RECORD, TALLEST
from worldgen.geo import Grid, LocalFrame
from worldgen.region import files
home = Path("C:/Users/enoke/Desktop/Program/GAME/data/scenes/清華大學與交通大學")
base = Path(sys.argv[1]) / sys.argv[2]
load = lambda p: json.loads(p.read_text("utf-8"))
scene = load(home / "scene.json"); about = load(base / "scene.json") if (base / "scene.json").exists() else load(Path("C:/Users/enoke/Desktop/Program/GAME/data/scenes/新竹/scene.json"))
at_home, in_region = LocalFrame(scene["lat"], scene["lon"]), LocalFrame(about["lat"], about["lon"])
size = scene["near"]["size"]; grid = Grid(size, 2.0)
near = np.fromfile(home / "near.r32", "<f4").reshape(size, size); control = np.fromfile(home / "control.u32", "<u4").reshape(size, size)
tint = np.asarray(Image.open(home / scene["ground"]["tint"]).convert("RGBA").resize((size, size), Image.BILINEAR))
keys = [m["key"] for m in scene["ground"]["materials"]]
rgb = lambda d: np.array([m["rgb"] for m in d["ground"]["materials"]], np.float32)
def colour(control, tint, table):
    return np.tensordot(shares(control)[:len(table)], table, (0, 0)) * to_linear(tint[..., :3] / 255.0) * RATIO_LIMIT[1]
own = colour(control, tint, rgb(scene)); kind = control >> 27
area = {"nthu": (0, 330, 700), "nycu": (330, -640, 620), "path": (120, 60, 250)}  # x, y north, reach in the scene
total = {k: [] for k in area}; trees, mine = [], []
def woods(folder_file, listing, shift):
    out = []
    raw = open(folder_file, "rb")
    for t in listing:
        raw.seek(t["at"] + 257 * 4); d = np.frombuffer(raw.read(t["count"] * RECORD.itemsize), RECORD)
        out.append(np.column_stack([t["x"] + d["x"] / 64 + shift[0], -(t["z"] + d["z"] / 64) + shift[1], d["look"] // 2, (d["size"] / 255.0) ** 2 * TALLEST, t["low"] + d["y"] / 16]))
    return np.concatenate(out)
def sheets(sections, tiles, what, shift):
    v, l = [], []
    for t in tiles:
        i = np.frombuffer(sections[f"{what}.{t}.index"], "<i4"); v.append(np.frombuffer(sections[f"{what}.{t}.vertex"], "<f4").reshape(-1, 3)[i].reshape(-1, 3, 3)); l.append(np.frombuffer(sections[f"{what}.{t}.look"], "<f4").reshape(-1, 4)[i].reshape(-1, 3, 4)[:, 0])
    if not v: return np.zeros((0, 3)), np.zeros(0), np.zeros((0, 4))
    v, l = np.concatenate(v).astype(float), np.concatenate(l); a, b = v[:, 1] - v[:, 0], v[:, 2] - v[:, 0]
    return v.mean(1) * [1, 1, -1] + [shift[0], 0, shift[1]], np.abs(a[:, 0] * b[:, 2] - a[:, 2] * b[:, 0]) / 2, l
s_about, s_sec = files.read(home / "streets.land"); surf = {w: sheets(s_sec, s_about[w + "s"], w, (0, 0)) for w in ("walk", "road")}; theirs = {"walk": [], "road": []}
their_trees = []
for path in sorted((base / "squares").glob("*.land")):
    c, r = map(int, path.stem.split("_")); middle = np.array([(c + .5) * 2048, -(r + .5) * 2048])
    x, y = at_home.to_local(*in_region.to_latlon(*middle)); turn = 1.0
    if max(abs(x), abs(y)) > 2048 + 1024 - 200: continue
    info, sec = files.read(path); print("square", c, r, "middle at", round(float(x), 1), round(float(y), 1))
    h = np.frombuffer(sec["height"], "<f4").reshape(1024, 1024); k = np.frombuffer(sec["control"], "<u4").reshape(1024, 1024)
    import io
    t = np.asarray(Image.open(io.BytesIO(sec["tint"])).convert("RGBA").resize((1024, 1024), Image.BILINEAR))
    s = Grid(1024, 2.0); gx, gy = np.meshgrid(s.x() + middle[0], s.y() + middle[1])
    hx, hy = at_home.to_local(*in_region.to_latlon(gx, gy)); row, col = grid.index(hx, hy)
    inside = (np.abs(hx) < 1980) & (np.abs(hy) < 1980)
    there = np.where(inside, ndimage.map_coordinates(near, [row, col], order=1, mode="nearest"), np.nan)
    ir, ic = (np.clip(np.rint(v).astype(int), 0, size - 1) for v in (row, col))
    tone = colour(k, t, rgb(about)); kk = k >> 27
    for name, (ax, ay, reach) in area.items():
        use = inside & (np.hypot(hx - ax, hy - ay) < reach)
        if use.any(): total[name].append(np.column_stack([(h - there)[use], hx[use], hy[use], kk[use], kind[ir, ic][use], tone[use], own[ir, ic][use]]))
    listing = next((e["woods"] for e in about["squares"] if (e["column"], e["row"]) == (c, r)), None)
    entry = Path(sys.argv[1]).parent / "regions" / sys.argv[2] / "squares" / f"{c}_{r}.json"
    if entry.exists(): listing = load(entry)["woods"]
    if listing:
        w = woods(path.with_suffix(".wood"), listing, middle); w[:, 0], w[:, 1] = at_home.to_local(*in_region.to_latlon(w[:, 0], w[:, 1])); their_trees.append(w)
    for w in theirs:
        if info.get(w + "s"):
            p, a, l = sheets(sec, info[w + "s"], w, middle); p[:, 0], p[:, 2] = at_home.to_local(*in_region.to_latlon(p[:, 0], p[:, 2])); theirs[w].append((p, a, l))
own_trees = woods(home / scene["woods"]["file"], scene["woods"]["tiles"], (0, 0)); their_trees = np.concatenate(their_trees) if their_trees else np.zeros((0, 5))
for name, (ax, ay, reach) in area.items():
    if not total[name]: continue
    d = np.concatenate(total[name]); off = np.abs(d[:, 0]); print(f"== {name}: {len(d) * 4 / 1e4:.0f} ha of {np.pi * reach**2 / 1e4:.0f}")
    print(f"  ground: median {np.median(d[:, 0]):+.3f} m, 95 % within {np.percentile(off, 95):.2f}, 99 % {np.percentile(off, 99):.2f}, most {off.max():.2f}; above 5 cm {(off > .05).mean():.1%}, above 25 cm {(off > .25).mean():.1%}")
    far = d[off > 0.25]
    if len(far):
        cell, n = np.unique(np.floor(far[:, 1:3] / 40), axis=0, return_counts=True)
        for i in np.argsort(-n)[:12]: m = (np.floor(far[:, 1:3] / 40) == cell[i]).all(1); print(f"    {n[i] * 4} m2 at {np.round(far[m, 1:3].mean(0)).astype(int).tolist()} by {np.median(far[m, 0]):+.2f}")
    print(f"  same strongest material on {(d[:, 3] == d[:, 4]).mean():.1%}")
    for m in np.argsort(-np.bincount(d[:, 4].astype(int), minlength=len(keys)))[:6]:
        both = (d[:, 3] == m) & (d[:, 4] == m)
        if both.sum() > 200: print(f"    {keys[m]:8s} own {np.round(np.median(d[both, 8:], 0), 3).tolist()} region {np.round(np.median(d[both, 5:8], 0), 3).tolist()} on {both.mean():.0%}")
    close = lambda t: t[np.hypot(t[:, 0] - ax, t[:, 1] - ay) < reach]
    a, b = close(own_trees), close(their_trees)
    if len(a) and len(b):
        away, which = cKDTree(b[:, :2]).query(a[:, :2]); tall = a[:, 3] > 4; same = away < 0.6
        print(f"  trees above 4 m: {tall.sum()} and {(b[:, 3] > 4).sum()}, {same[tall].mean():.0%} at the same place, of these same kind {(a[same & tall, 2] == b[which[same & tall], 2]).mean():.0%}; low plants {(~tall).sum()} and {(b[:, 3] <= 4).sum()}, {same[~tall].mean():.0%}")
        ca, cb = Counter(a[tall, 2].astype(int)), Counter(b[b[:, 3] > 4, 2].astype(int)); print("   ", {NAMES[k]: (ca[k], cb[k]) for k in sorted(ca | cb, key=lambda k: -abs(ca[k] - cb[k]))[:8]})
    for w in ("walk", "road"):
        p, a, l = surf[w]; q, b, m = [np.concatenate(v) for v in zip(*theirs[w])] if theirs[w] else (np.zeros((0, 3)), np.zeros(0), np.zeros((0, 4)))
        i, j = (np.hypot(v[:, 0] - ax, v[:, 2] - ay) < reach for v in (p, q)); col = 0 if w == "walk" else 2
        sa, sb = (np.bincount(np.rint(l_[k_, col]).astype(int).clip(0), weights=a_[k_], minlength=30) for l_, a_, k_ in ((l, a, i), (m, b, j)))
        print(f"  {w}: {sa.sum():.0f} and {sb.sum():.0f} m2; by style", {int(k): (round(sa[k]), round(sb[k])) for k in np.argsort(-np.abs(sa - sb))[:6] if abs(sa[k] - sb[k]) > 20})
