"""sheet.py OUT COLUMNS WIDTH FILE...: pictures side by side with their names."""
import sys
from pathlib import Path
from PIL import Image, ImageDraw
out, cols, w = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
ims = [(Path(f).stem, Image.open(f).convert("RGB")) for f in sys.argv[4:]]
h = max(round(i.height * w / i.width) for _, i in ims)
sheet = Image.new("RGB", (cols * w, -(-len(ims) // cols) * h))
pen = ImageDraw.Draw(sheet)
for k, (n, i) in enumerate(ims):
    x, y = k % cols * w, k // cols * h
    sheet.paste(i.resize((w, round(i.height * w / i.width)), Image.LANCZOS), (x, y))
    pen.rectangle((x, y, x + 8 + 7 * len(n), y + 14), fill="black"); pen.text((x + 4, y + 2), n, fill="white")
sheet.save(out, quality=88)
