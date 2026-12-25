"""hall.py NAME FLOOR KIND x0 x1 y0 y1 : one storey of a house of 交大 with a zone added, drawn; and whether everything can be reached."""
import sys, pickle, os
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, "C:/Users/enoke/Desktop/Program/GAME")
from worldgen.indoors import store, fabric, furnish as F
from worldgen.indoors.check import Ground
from worldgen.indoors.pieces import PIECES
from worldgen.landmarks.nycu import rooms as mod
name, floor, kind, *q = sys.argv[1:]; floor = int(floor); q = [float(v) for v in q]
h = next(h for h in pickle.load(open("C:/Users/enoke/AppData/Local/Temp/claude/s/579422097956/scratchpad/indoors/houses_nycu.pkl", "rb")) if name in h.name)
print(h.name, h.kind); use = mod.USES.get(h.name) or mod._library(); h.spec = dict(use[1] if isinstance(use, tuple) else use)
mine = dict(level=floor, kind=kind, share=tuple(q)); cut = lambda z: z["level"] == floor and "share" in z and z["share"][0] < q[1] and z["share"][1] > q[0] and z["share"][2] < q[3] and z["share"][3] > q[2]
h.spec["zones"] = [mine] + [z for z in h.spec["zones"] if not cut(z)]
store.lay_out(h); windows, style = fabric.Windows(h), {**F.style_of(h, store._seed(h.key, "style")), **h.spec.get("style", {})}
lv = next(lv for lv in h.levels if lv.floor == floor); st = fabric.Storey(h, lv, windows, style)
items = F.furnish(st, store._seed(h.key, store._signature(h, lv, windows).hex()), style); lamps = len(st.lamps); st.finish()
g = Ground(st); print("lamps", lamps, "high", sorted({round(v, 2) for v in st.high}))
from collections import Counter
print({k: v for k, v in Counter(i[0] for i in items).items() if k in ("ring_ceiling", "granite_post", "couplet_left", "couplet_right", "stone_curb", "curved_desk", "red_form", "felt_screen")})
S = 22; x0, y0, x1, y1 = lv.shape.buffer(1).bounds; im = Image.new("RGB", (int((x1 - x0) * S), int((y1 - y0) * S)), (90, 90, 90)); d = ImageDraw.Draw(im); T = lambda p: [((x - x0) * S, (y1 - y) * S) for x, y in p]
font = ImageFont.truetype("C:/Windows/Fonts/msjh.ttc", 12)
for r, inner in zip(lv.rooms, st.inner):
    for a in getattr(inner, "geoms", [inner]):
        if not a.is_empty: d.polygon(T(np.asarray(a.exterior.coords)[:, :2]), fill=(250, 250, 250))
for ring, colour in st.marks: d.polygon(T([p[:2] for p in ring]), fill=tuple(int(255 * v ** 0.45) for v in colour))
for k, x, y, z, t, sx, sy, *_ in items:
    if z > 1.5: continue
    w, e = PIECES[k].size[0] * sx / 2, PIECES[k].size[1] * sy / 2; c, s = np.cos(t), np.sin(t); d.polygon(T([(x + c * a - s * b, y + s * a + c * b) for a, b in ((-w, -e), (w, -e), (w, e), (-w, e))]), outline=(200, 120, 40))
for c, u, v, w, e, tall in st.stand: d.polygon(T([c - u * w - v * e, c + u * w - v * e, c + u * w + v * e, c - u * w + v * e]), outline=(60, 90, 160))
for w in lv.ways: d.line(T([w.place - w.along * w.width / 2, w.place + w.along * w.width / 2]), fill=(220, 60, 60), width=4)
for x, y, z, k, _ in st.lamps: X, Y = T([(x, y)])[0]; d.ellipse((X - 2, Y - 2, X + 2, Y + 2), fill=(240, 200, 0))
for r in lv.rooms:
    c = r.shape.representative_point(); d.text(T([(c.x, c.y)])[0], f"{r.number}{r.label}", fill=(0, 0, 0), font=font, anchor="mm")
im.thumbnail((1900, 1900)); im.save("C:/Users/enoke/AppData/Local/Temp/claude/s/579422097956/scratchpad/photo/vista/draw.png"); print(im.size)
