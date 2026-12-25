"""earth.py: earth above the lowest floor inside each house, with the ground of the scene as it is and with the cuts of today's code."""
import sys, json, importlib, warnings; warnings.simplefilter("ignore")
import numpy as np, shapely
from pathlib import Path
sys.path.insert(0, 'C:/Users/enoke/AppData/Local/Temp/claude/s/579422097956/scratchpad/indoors/dev10')
from worldgen.geo import Grid, LocalFrame
from worldgen.compose import terrain
from worldgen.landmarks.nthu import kit as K
from worldgen.indoors.plan import storeys
folder = Path('C:/Users/enoke/Desktop/Program/GAME/data/scenes/清華大學與交通大學'); s = json.loads((folder/'scene.json').read_text('utf8')); grid = Grid(s['near']['size'], s['near']['spacing']); near = np.fromfile(folder/'near.r32', '<f4').reshape(grid.size, grid.size).copy()
for which in ('nthu', 'nycu'):
    f = json.loads((folder/'features.json').read_text('utf8')); mod = importlib.import_module('worldgen.landmarks.' + which); mod.amend(f)
    at = lambda x, y: terrain.sample(near, grid, x, y)
    sites = mod.site(LocalFrame(s['lat'], s['lon']), at, f)
    cut = terrain.level_sites(near.copy(), grid, sites) if hasattr(terrain, 'level_sites') else None
    cut = near if cut is None else cut[0] if isinstance(cut, tuple) else cut
    m = K.Campus(LocalFrame(s['lat'], s['lon']), at, far=True); mod._houses(m, f); rows = []
    for h in m.houses:
        h.settle(); lv = storeys(h)
        if not lv: continue
        shape = shapely.Polygon(m.scene(h.outside(np.asarray(lv[0].shape.exterior.coords)))); x0, y0, x1, y1 = shape.bounds; gx, gy = np.meshgrid(np.arange(x0, x1, 0.7), np.arange(y0, y1, 0.7)); ok = shapely.contains_xy(shape, gx, gy); gx, gy = gx[ok], gy[ok]
        if len(gx): rows.append((h.name, h.key[:4], round(float((terrain.sample(near, grid, gx, gy) - lv[0].z).max()), 2), round(float((terrain.sample(cut, grid, gx, gy) - lv[0].z).max()), 2)))
    print(which, len(rows), 'houses; earth above the floor now', sum(r[2] > 0.0 for r in rows), 'with new cuts', sum(r[3] > 0.0 for r in rows)); print([r for r in sorted(rows, key=lambda r: -r[2]) if r[2] > 0.0][:40]); print('still:', [r for r in rows if r[3] > 0])
