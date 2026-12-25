"""thindraw.py CODE key:floor...: single storeys with the real facades, long narrow rooms in red."""
import sys, pickle, warnings; warnings.simplefilter('ignore'); code, *want = sys.argv[1:]; sys.path.insert(0, code)
import numpy as np; from PIL import Image, ImageDraw, ImageFont
from worldgen.indoors import plan
font = ImageFont.truetype('C:/Windows/Fonts/msjh.ttc', 11); C = dict(corridor=(240,225,160), stairs=(250,150,90), toilet=(120,190,230), lift=(200,160,230)); ims = []
hs = {h.key[:4]: h for c in ('nthu', 'nycu') for h in pickle.load(open(f'fin_{c}.pkl', 'rb'))}; done = set()
for w in want:
    k, fl = w.split(':'); h = hs[k]
    if k not in done: plan.lay_out(h); done.add(k)
    lv = next(l for l in h.levels if l.floor == int(fl)); x0, y0, x1, y1 = lv.shape.bounds; S = min(770 / (x1 - x0), 420 / (y1 - y0)); im = Image.new('RGB', (790, 460), 'white'); d = ImageDraw.Draw(im)
    to = lambda r: [(10 + (x - x0) * S, 450 - (y - y0) * S) for x, y in np.asarray(r)[:, :2]]
    d.text((4, 2), f'{h.name} {w} {S:.1f} px/m', 'black', font); d.polygon(to(lv.shape.exterior.coords), (255, 200, 200))
    for r in lv.rooms:
        q = np.asarray(r.shape.minimum_rotated_rectangle.exterior.coords); a, b = sorted(np.hypot(*(q[1:3] - q[:2]).T)); thin = r.group == 'room' and b > 9 and r.shape.area / b < 3.3
        d.polygon(to(r.shape.exterior.coords), (235, 90, 90) if thin else C.get(r.group, (226, 240, 216)), 'black')
    for r in lv.rooms:
        c = r.shape.representative_point(); d.text((10 + (c.x - x0) * S - 14, 450 - (c.y - y0) * S - 6), r.kind[:7], 'black', font)
    for v in lv.ways:
        p, u = np.array(v.place), np.array(v.along if hasattr(v, 'along') else v.u); d.line(to([p - u * v.width / 2, p + u * v.width / 2]), 'red', 3)
    ims.append(im)
o = Image.new('RGB', (1580, 460 * ((len(ims) + 1) // 2)), 'white'); [o.paste(im, (790 * (i % 2), 460 * (i // 2))) for i, im in enumerate(ims)]; o.save('thin.png')
