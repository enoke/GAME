"""houses_now.py CODE campus...: all houses as the present modules raise them, with their facades, into real_CAMPUS.pkl."""
import sys, json, importlib, warnings, pickle, time; warnings.simplefilter("ignore")
import numpy as np
from pathlib import Path
code, PRE, *campus = sys.argv[1:]; sys.path.insert(0, code)
from worldgen.geo import Grid, LocalFrame
from worldgen.compose import terrain
K = importlib.import_module('worldgen.landmarks.nthu.kit'); folder = Path('C:/Users/enoke/Desktop/Program/GAME/data/scenes/清華大學與交通大學')
s = json.loads((folder/'scene.json').read_text('utf8')); grid = Grid(s['near']['size'], s['near']['spacing']); near = np.fromfile(folder/'near.r32', '<f4').reshape(grid.size, grid.size)
if __name__ == "__main__":
  for which in campus or ('nthu', 'nycu'):
    t = time.time(); f = json.loads((folder/'features.json').read_text('utf8')); mod = importlib.import_module('worldgen.landmarks.' + which); mod.amend(f)
    m = K.Campus(LocalFrame(s['lat'], s['lon']), lambda x, y: terrain.sample(near, grid, x, y), far=False); mod._houses(m, f); pickle.dump(m.houses, open(f'{PRE}_{which}.pkl', 'wb')); print(which, len(m.houses), round(time.time() - t))
