"""plan_map.py X Y R OUT: a map of the laid sheets, roads and the paint of the ground around a place."""
import json, sys, numpy as np, struct
from pathlib import Path
from PIL import Image, ImageDraw
x, y, r, out = float(sys.argv[1]), float(sys.argv[2]), float(sys.argv[3]), sys.argv[4]
d = Path(sys.argv[5] if len(sys.argv) > 5 else 'data/scenes/清華大學與交通大學'); near = np.fromfile(d / 'near.r32', '<f4').reshape(2048, 2048); c = np.fromfile(d / 'control.u32', '<u4').reshape(2048, 2048)
F = json.loads((d / 'features.json').read_text('utf-8')); k = 1000 / (2 * r); at = lambda p: [((a - x + r) * k, (y + r - b) * k) for a, b in np.asarray(p, float)[:, :2]]
names = 'rock grass moss scree gravel sand path soil snow forest asphalt paving sett lawn paddy'.split(); col = np.array([(120,120,120),(90,140,50),(60,110,60),(150,140,130),(170,160,140),(220,200,150),(160,130,100),(120,90,60),(250,250,250),(40,80,40),(70,70,75),(200,190,170),(150,140,130),(120,190,80),(140,160,60)] + [(255,0,255)] * 17, np.uint8)
n = int(2 * r); X, Y = np.meshgrid(np.linspace(x - r, x + r, 1000), np.linspace(y + r, y - r, 1000)); row, cc = np.rint(1023.5 - Y / 2).astype(int), np.rint(X / 2 + 1023.5).astype(int)
v = c[row, cc]; mix = (v >> 14 & 255)[..., None] / 255; im = Image.fromarray((col[v >> 27 & 31] * (1 - mix) + col[v >> 22 & 31] * mix).astype(np.uint8)); pen = ImageDraw.Draw(im)
for f in F:
    if len(f['points']) < 2: continue
    q = at(f['points']); t = (f['kind'], f['type'])
    if f['shape'] == 'area': pen.line(q, fill=(255, 0, 0) if f['kind'] == 'building' else (255, 255, 0) if t[1] == 'parking' else (0, 255, 255) if f['kind'] == 'highway' else (255, 128, 255), width=3)
    elif f['kind'] == 'highway': pen.line(q, fill=(0, 0, 255), width=3)
z = near[row[::50, 0]][:, cc[0, ::50]]
for i in range(20):
    for j in range(20): pen.text((j * 50, i * 50), f'{z[i, j]:.1f}', fill=(0, 0, 0))
im.save(out)
