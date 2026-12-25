"""play_put.py: what the short run of my copy wrote goes into the scene of my copy of the game; the paint of the ground only on the lawns of 浩然廣場."""
import json, shutil, numpy as np
from pathlib import Path
from PIL import Image, ImageDraw
S = Path(__file__).parent; new, scene, old = S / 'out3/清華大學與交通大學', S / 'play/data/scenes/清華大學與交通大學', Path('C:/Users/enoke/Desktop/Program/GAME/data/scenes/清華大學與交通大學')
for name in ('near.r32', 'far.r32', 'borders.png', 'streets.land', 'walled.png', 'models/bridges.glb'): shutil.copyfile(new / name, scene / name); print(name, (scene / name).stat().st_size)
im = Image.new('L', (2048, 2048)); pen = ImageDraw.Draw(im)
import sys; F = json.loads((new / 'features.json').read_text('utf-8')) if (new / 'features.json').exists() else json.loads(sys.stdin.read())
for f in F:
    if 'worldgen:lawn' in f['tags']: pen.polygon([(x / 2 + 1023.5, 1023.5 - y / 2) for x, y, *_ in f['points']], fill=1)
m = np.asarray(im, bool); a, b = (np.fromfile(d / 'control.u32', '<u4').reshape(2048, 2048) for d in (old, new)); print('cells of lawn', m.sum(), 'base before', np.bincount((a[m] >> 27) & 31), 'after', np.bincount((b[m] >> 27) & 31)); np.where(m, b, a).astype('<u4').tofile(scene / 'control.u32')
