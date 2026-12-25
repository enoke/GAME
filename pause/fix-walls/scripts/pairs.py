"""pairs.py OUT SHOTS [NAME...]: photograph left, ours right, three pairs in a row"""
import sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageOps
W = Path("C:/Users/enoke/AppData/Local/Temp/claude/s/579422097956/scratchpad")
sys.path.insert(0, str(W / "walls"))
from cams import C
PAIRS = [(W / "nycu/photos/aerial1.jpg" if p == "aerial1" else p, n, l) for n, p, l, *_ in C]
out, shots, names = sys.argv[1], Path(sys.argv[2]), sys.argv[3:]
w, h, rows = 640, 400, []
font = ImageFont.truetype("C:/Windows/Fonts/msjh.ttc", 18)
for photo, shot, label in PAIRS:
    if names and not any(shot.startswith(n) for n in names): continue
    ours = sorted(shots.glob(shot + "*"))
    src = photo if isinstance(photo, Path) else next((p for d in ("ref", "ref_lib") for p in (W / "walls" / d).rglob(photo + ".*")), None)
    if not ours or not src: print("missing", label, photo, shot); continue
    pair = Image.new("RGB", (2 * w + 4, h), "black")
    left, right = (ImageOps.exif_transpose(Image.open(p)).convert("RGB") for p in (src, ours[0]))
    right = ImageOps.fit(right, (min(right.width, round(right.height * left.width / left.height)), right.height))  # both show the same height, so both get the same shape
    for i, p in enumerate((left, right)): pair.paste(ImageOps.fit(p, (w, h)), (i * (w + 4), 0))
    d = ImageDraw.Draw(pair); d.rectangle((0, 0, 20 + 18 * len(label), 26), fill="black"); d.text((6, 1), label, fill="white", font=font)
    rows.append(pair)
cols = 2
sheet = Image.new("RGB", (cols * (2 * w + 16), -(-len(rows) // cols) * (h + 8)), "white")
for i, p in enumerate(rows): sheet.paste(p, (i % cols * (2 * w + 16), i // cols * (h + 8)))
sheet.save(out, quality=88); print(len(rows), sheet.size)
