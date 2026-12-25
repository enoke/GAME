"""sheet.py OUT WIDTH COLUMNS file… : pictures side by side with their names"""
import sys; from pathlib import Path; from PIL import Image, ImageDraw
out, w, n = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]); fs = [Path(f) for f in sys.argv[4:]]; h = w * 9 // 16
s = Image.new("RGB", (n * w, -(-len(fs) // n) * h)); d = ImageDraw.Draw(s)
for i, f in enumerate(fs):
    s.paste(Image.open(f).convert("RGB").resize((w, h), Image.LANCZOS), (i % n * w, i // n * h)); d.text((i % n * w + 6, i // n * h + 4), f"{f.parent.name}/{f.stem}", fill="white", stroke_width=2, stroke_fill="black")
s.save(out, quality=88)
