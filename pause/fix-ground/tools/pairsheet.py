# pairsheet.py OUT COLS W H file file ... : pictures side by side, name in the corner
import sys, os
from PIL import Image, ImageDraw
c, w, h = map(int, sys.argv[2:5]); names = sys.argv[5:]
W = Image.new('RGB', (c * w, -(-len(names) // c) * h)); d = ImageDraw.Draw(W)
for i, f in enumerate(names):
    im = Image.open(f).convert('RGB'); im.thumbnail((w, h)); at = ((i % c) * w, (i // c) * h); W.paste(im, at)
    d.text((at[0] + 4, at[1] + 4), os.path.basename(os.path.dirname(f)) + '/' + os.path.basename(f)[:-4], fill=(255, 255, 0), stroke_width=2, stroke_fill=(0, 0, 0))
W.save(sys.argv[1], quality=88); print(W.size)
