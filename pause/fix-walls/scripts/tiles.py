"""tiles.py OUT COLUMNS WIDTH pics: contact sheet with names"""
import sys
from pathlib import Path
from PIL import Image, ImageDraw
out, cols, w = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
pics = [Path(p) for p in sys.argv[4:]]
h = w * 9 // 16
s = Image.new("RGB", (cols * w, -(-len(pics) // cols) * h))
d = ImageDraw.Draw(s)
for i, p in enumerate(pics):
    im = Image.open(p).convert("RGB"); im.thumbnail((w, h))
    x, y = i % cols * w, i // cols * h
    s.paste(im, (x, y)); d.rectangle((x, y, x + 8 * len(p.stem) + 8, y + 16), fill="black"); d.text((x + 4, y + 2), p.stem, fill="white")
s.save(out, quality=90)
