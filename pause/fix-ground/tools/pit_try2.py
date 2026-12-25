"""pit_try.py OUT: the ground below both campuses with the rules of my copy, from nat/before.*"""
import json, pickle, sys, time, copy
from pathlib import Path
import numpy as np
sys.stdout.reconfigure(encoding='utf-8')
W = Path(__file__).parent; sys.path.insert(0, str(W / 'r2'))
from worldgen.compose import terrain
from worldgen.geo import LocalFrame
from worldgen import landmarks
near = np.load(W / 'nat/before.npy'); features, grid = pickle.load(open(W / 'nat/before.pkl', 'rb'))
old = json.load(open('data/scenes/清華大學與交通大學/scene.json', encoding='utf-8')); frame = LocalFrame(old['lat'], old['lon'])
OUT = Path(sys.argv[1]); OUT.mkdir(exist_ok=True); t = time.time()
from worldgen.compose import plots
near = plots.level(near, grid, features); print(round(time.time() - t))
for landmark in landmarks.inside(frame, grid.half):
    if hasattr(landmark, 'site') and landmark.__name__.rsplit('.', 1)[-1] in ('nthu', 'nycu', 'qingjiao_path'):
        before = near
        near = terrain.level_sites(near, grid, landmark.site(frame, lambda x, y: terrain.sample(before, grid, x, y), features)); print(landmark.NAME, round(time.time() - t))
near.astype('<f4').tofile(OUT / 'near.r32'); json.dump(features, open(OUT / 'features.json', 'w', encoding='utf-8'), ensure_ascii=False, default=lambda o: o.tolist() if hasattr(o, 'tolist') else float(o))
