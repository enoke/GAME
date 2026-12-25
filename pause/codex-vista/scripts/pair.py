"""pair.py OUT W ROW...: each row "photo.jpg@x0,y0,x1,y1|game.jpg|game.jpg": a photograph beside what the game shows."""
import sys
from PIL import Image
out, w, *rows = sys.argv[1:]; w = int(w); h = round(w * 9 / 16); done = []
for row in rows:
    cells = []
    for cell in row.split("|"):
        name, _, cut = cell.partition("@"); i = Image.open(name).convert("RGB")
        if cut: i = i.crop(tuple(int(v) for v in cut.split(",")))
        s = max(w / i.width, h / i.height) if not cut else min(w / i.width, h / i.height)
        i = i.resize((round(i.width * s), round(i.height * s)), Image.LANCZOS); c = Image.new("RGB", (w, h), (20, 20, 20)); c.paste(i, ((w - i.width) // 2, (h - i.height) // 2)); cells.append(c)
    done.append(cells)
sheet = Image.new("RGB", (w * max(map(len, done)), h * len(done)))
for r, cells in enumerate(done):
    for c, i in enumerate(cells): sheet.paste(i, (c * w, r * h))
sheet.save(out, quality=88)
