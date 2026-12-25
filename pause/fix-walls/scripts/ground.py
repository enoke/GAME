"""ground.py: houses, roads and trees of the campus scene around a point, in Godot metres (x east, z south)"""
import json, sys
import numpy as np
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, ".")
S = Path("data/scenes/清華大學與交通大學"); sc = json.loads((S / "scene.json").read_text("utf-8"))
F = [q for q in json.loads((S / "features.json").read_text("utf-8")) if q["shape"] in ("area", "line")]
R = np.dtype([("x", "<u2"), ("z", "<u2"), ("y", "<u2"), ("look", "u1"), ("size", "u1"), ("yaw", "u1"), ("hue", "u1"), ("light", "u1"), ("crowd", "u1")])
def find(o):
    if isinstance(o, dict):
        if "at" in o and "low" in o and "count" in o: return [o]
        return [k for v in o.values() for k in find(v)]
    return [k for v in o for k in find(v)] if isinstance(o, list) else []
raw = (S / "trees.bin").read_bytes(); T = []
for p in find(sc):
    d = np.frombuffer(raw, R, p["count"], p["at"] + 257 * 4); T.append(np.c_[p["x"] + d["x"] / 64, p["z"] + d["z"] / 64, (d["size"] / 255.0) ** 2 * 60, p["low"] + d["y"] / 16])
T = np.concatenate(T)
n = sc["near"]["size"]; near = np.memmap(S / "near.r32", "<f4", "r").reshape(n, n)
def high(x, z): k = sc["near"]["spacing"]; return float(near[int(round(z / k + n / 2)), int(round(x / k + n / 2))])
def plan(x0, z0, x1, z1, k=5.0, marks=()):
    im = Image.new("RGB", (int((x1 - x0) * k), int((z1 - z0) * k)), (236, 240, 228)); d = ImageDraw.Draw(im, "RGBA"); P = lambda p: [((x - x0) * k, (-y - z0) * k) for x, y in np.asarray(p, float)[:, :2]]
    near_ = lambda q: any(x0 - 30 < x < x1 + 30 and z0 - 30 < -y < z1 + 30 for x, y in np.asarray(q["points"], float)[:, :2]); f = ImageFont.truetype("C:/Windows/Fonts/msjh.ttc", 15)
    from worldgen.compose.ground import road_width
    here = [q for q in F if near_(q) and len(q["points"]) > 1]
    for q in here:
        if q["shape"] == "area" and q["kind"] != "building": d.polygon(P(q["points"]), fill={"highway": (215, 205, 190), "water": (150, 190, 230)}.get(q["kind"], (222, 232, 210)))
    for q in here:
        if q["shape"] == "line" and q["kind"] == "highway": d.line(P(q["points"]), fill=(125, 125, 130) if q["type"] not in ("footway", "path", "steps", "cycleway") else (190, 160, 120), width=int(max(2, k * road_width(q) if q["type"] not in ("footway", "path", "steps") else 2 * k)))
    for q in here:
        if q["kind"] == "building": d.polygon(P(q["points"]), fill=(150, 150, 170), outline=(20, 20, 40))
    for q in here:
        if q["kind"] == "building" and q["tags"].get("name"): c = np.mean(P(q["points"]), 0); d.text((c[0] - 40, c[1] - 8), q["tags"]["name"][:14], fill=(120, 0, 0), font=f)
    for x, z, h, _ in T[(T[:, 0] > x0) & (T[:, 0] < x1) & (T[:, 1] > z0) & (T[:, 1] < z1)]: r = 0.22 * h * k; c = ((x - x0) * k, (z - z0) * k); d.ellipse((c[0] - r, c[1] - r, c[0] + r, c[1] + r), fill=(40, 140, 50, 90)); d.ellipse((c[0] - 2, c[1] - 2, c[0] + 2, c[1] + 2), fill=(90, 50, 10))
    for x in range(int(np.ceil(x0 / 20)) * 20, int(x1), 20): d.line(((x - x0) * k, 0, (x - x0) * k, im.height), fill=(0, 0, 255, 90)); d.text(((x - x0) * k + 2, 0), str(x), fill=(0, 0, 200), font=f)
    for z in range(int(np.ceil(z0 / 20)) * 20, int(z1), 20): d.line((0, (z - z0) * k, im.width, (z - z0) * k), fill=(0, 0, 255, 90)); d.text((0, (z - z0) * k), str(z), fill=(0, 0, 200), font=f)
    for x, z, tx, tz in marks: d.line(((x - x0) * k, (z - z0) * k, (tx - x0) * k, (tz - z0) * k), fill=(255, 0, 0), width=3); d.ellipse(((x - x0) * k - 6, (z - z0) * k - 6, (x - x0) * k + 6, (z - z0) * k + 6), fill=(255, 0, 0))
    return im
if __name__ == "__main__":
    out = sys.argv[1]; ims = []
    for w in sys.argv[2:]: x, z, r = map(float, w.split(",")); ims.append(plan(x - r, z - r, x + r, z + r, 900 / (2 * r)))
    s = Image.new("RGB", (1804, 904 * ((len(ims) + 1) // 2)))
    for i, m in enumerate(ims): s.paste(m, (i % 2 * 904, i // 2 * 904))
    s.save(out, quality=88)
