"""softpair.py OUT DIR:HOUSE:CAMERA...: photograph beside the flat picture from the same place"""
import sys, json, subprocess; from pathlib import Path; sys.path.insert(0, str(Path(__file__).parent))
from PIL import Image, ImageOps; from cams import C
W = Path(__file__).parent; rows = []
for a in sys.argv[2:]:
    d, i, cam = a.split(":"); c = next(c for c in C if c[0].startswith(cam)); ref = next(p for p in (W/"ref"/f"{c[1]}.jpg", W/"ref_lib"/f"{c[1]}.jpg", W/"ref"/f"{c[1]}.png") if p.exists())
    subprocess.run([sys.executable, str(W/"soft.py"), str(W/d), i, str(W/"s"/f"_{cam}.jpg"), f"{c[3]},{c[4]},{c[5]},{c[6]},{c[7]},{c[-1]}"], check=True)
    r = ImageOps.exif_transpose(Image.open(ref)).convert("RGB"); rows.append((ImageOps.contain(r, (900, 600)), Image.open(W/"s"/f"_{cam}.jpg").resize((900, 600))))
S = Image.new("RGB", (1800, 600*len(rows)))
for k, (a, b) in enumerate(rows): S.paste(a, (0, 600*k)); S.paste(b, (900, 600*k))
S.save(sys.argv[1], quality=85)
