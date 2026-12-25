import sys
from pathlib import Path
from PIL import Image, ImageDraw
D = Path(__file__).parent / "ref" / "dorm"
for k in sys.argv[1:]:
    ims = []
    for f in sorted((D / k).iterdir()):
        try:
            i = Image.open(f); i.draft("RGB", (800, 800)); i = i.convert("RGB"); i.thumbnail((380, 285)); ims.append((f.stem[-10:], i))
        except Exception: pass
    cols = 5; s = Image.new("RGB", (cols * 380, -(-len(ims) // cols) * 285))
    for n, (name, i) in enumerate(ims):
        s.paste(i, (n % cols * 380, n // cols * 285)); ImageDraw.Draw(s).text((n % cols * 380 + 4, n // cols * 285 + 2), name, fill="red")
    s.save(D / f"{k}.jpg", quality=85); print(k, len(ims), s.size)
