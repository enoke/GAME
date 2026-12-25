"""pieces.py X Y [R]: the sheets of walks.py that lie around a place of the campus, from features.json of the scene."""
import json, sys, numpy as np
from pathlib import Path
from shapely.geometry import Point, box
from worldgen.compose import walks
from worldgen.geo import Grid
x, y, r = float(sys.argv[1]), float(sys.argv[2]), float(sys.argv[3]) if len(sys.argv) > 3 else 15
d = Path('data/scenes/清華大學與交通大學'); g = Grid(2048, 2.0); near = np.fromfile(d / 'near.r32', '<f4').reshape(2048, 2048)
F = [f for f in json.loads((d / 'features.json').read_text('utf-8')) if (p := np.asarray(f['points'], float)[:, :2]).size and (p.min(0) < (x + 200, y + 200)).all() and (p.max(0) > (x - 200, y - 200)).all()]
plan = walks.plan(F, near, g, np.zeros((2048, 2048), bool), np.ones((2048, 2048)), limit=1960, cobbles=False)
names = 'SLABS PAVERS WAVES PEBBLES GRANITE TURFSTONE POURED TAR SETT TILED CARS SCOOTERS RUNNING COURT SOFT'.split()
W = Point(x, y).buffer(r)
for p in plan.pieces:
    if p.shape.intersects(W): print(names[int(p.style)], round(p.style, 2), 'area', round(p.shape.area), 'seed', round(p.seed, 2), 'lift', p.lift, 'distance', round(p.shape.distance(Point(x, y)), 1), 'bounds', [round(v, 1) for v in p.shape.bounds], 'strip' if p.line is not None else '')
for f in F:
    p = np.asarray(f['points'], float)[:, :2]
    if f['shape'] == 'area' and len(p) > 3 and walks.Polygon(p).buffer(0).intersects(W): print(f['kind'], f['type'], f['tags'], 'area', round(walks.Polygon(p).area))
if 'over' in sys.argv:
    from worldgen.compose import terrain
    plan.pieces = [p for p in plan.pieces if p.shape.intersects(W)]
    t, _ = walks.build(plan, near, g, np.zeros((2048, 2048), bool)); G = walks._Ground(near, g, near)
    V = np.concatenate([v['vertex'][v['index']].reshape(-1, 3, 3) for v in t.values()]).astype(float); V = np.stack([V[..., 0], -V[..., 2], V[..., 1]], -1); bad = []
    a, b, c = V[:, 0], V[:, 1], V[:, 2]; n = np.cross(b - a, c - a); keep = np.abs(n[:, 2]) > .3 * np.linalg.norm(n, axis=1); V = V[keep]
    for i in range(9):
        for j in range(9 - i):
            p = (V * (np.array([i, j, 8 - i - j]) / 8)[:, None]).sum(1); e = p[:, 2] - G.top(p[:, 0], p[:, 1]); bad.append(np.column_stack([p[:, :2], e]))
    q = np.concatenate(bad); q = q[np.hypot(*(q[:, :2] - (x, y)).T) < r]; print('sheet above ground: percentiles 0 1 5 50 95 99 100', np.percentile(q[:, 2], [0, 1, 5, 50, 95, 99, 100]).round(3), 'below', (q[:, 2] < 0).mean()); print(q[np.argsort(q[:, 2])[:8]].round(2)); print(q[np.argsort(-q[:, 2])[:8]].round(2))
