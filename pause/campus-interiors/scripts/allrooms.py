"""allrooms.py CODE OUT.json [--index FOLDER] names...: ways through every room of houses, for the game (--tours=OUT.json), from the nearest road or path."""
import sys, json, pickle, warnings; warnings.simplefilter('ignore'); code, out, *names = sys.argv[1:]; sys.path.insert(0, code)
import numpy as np, shapely
from pathlib import Path
from shapely.geometry import LineString, Point, Polygon
from concurrent.futures import ProcessPoolExecutor
import os; PRE = os.environ.get('PRE', 'real')
SCENE = Path('C:/Users/enoke/Desktop/Program/GAME/data/scenes/清華大學與交通大學')
def near_walk(g, start, limit):
    """Ground.walk, but only so far."""
    from worldgen.indoors import check
    from scipy.sparse.csgraph import dijkstra
    if not hasattr(g, 'graph'):
        keep = check.dijkstra; box = {}
        def spy(graph, **k): box['g'] = graph; return keep(graph, **k)
        check.dijkstra = spy; ok = g.walk(start); check.dijkstra = keep
        if not ok: return False
        g.graph = box['g']; return True
    first = g.nearest(start)
    if first is None: return False
    g.away, g.before = dijkstra(g.graph, directed=False, indices=first, return_predecessors=True, limit=limit); return True
def tour(h):
    from worldgen.indoors import store
    from worldgen.indoors.check import flights
    box = {}
    keep = store._tour; store._tour = lambda house: (box.update(done=keep(house)), box['done'])[1]
    e = store.build(h, Path(f't_all_{h.key}.land')); Path(f't_all_{h.key}.land').unlink(); way, lost = box['done']
    levels = {lv.index: lv for lv in h.levels}; z0 = h.levels[0].z; stairs = [s for s in h.shafts if s.kind == 'stairs' and s.high > s.low]
    steps, marks, jumps, seen = [way[0]], [], [], set(); first = min(k for k, lv in levels.items() if abs(lv.z - z0 - way[0][2]) < 0.1) if any(abs(lv.z - z0 - way[0][2]) < 0.1 for lv in h.levels) else min(levels)
    def go(k, start, end):
        g = levels[k].ground
        for limit in (250.0, np.inf):
            if not near_walk(g, start, limit): return None
            p = g.path(end)
            if p is not None: break
        if p is None: return None
        steps.extend([float(q[0]), float(q[1]), levels[k].z - z0] for q in p); return p[-1]
    def targets(k):
        lv = levels[k]; res = {}
        for i, r in enumerate(lv.rooms):
            if r.group not in ('room', 'hall', 'toilet') or (k, i) in seen: continue
            w = next((w for w in lv.ways if w.rooms[1] == i and w.style not in ('view', 'gallery', 'entrance')), None) or next((w for w in lv.ways if i in w.rooms and w.style not in ('view', 'gallery', 'entrance')), None)
            c = np.array(r.shape.representative_point().coords[0])
            if w is not None:
                n = np.array([-w.along[1], w.along[0]]); n = n if r.shape.buffer(0.02).contains(Point(w.place + n * 0.5)) else -n; c = w.place + n * 0.9
            res[i] = c
        return res
    def round_(k, here):
        todo = targets(k)
        while todo and here is not None:
            i = min(todo, key=lambda j: np.hypot(*(todo[j] - here))); before = len(steps); there = go(k, here, todo.pop(i))
            if there is not None: here = there; seen.add((k, i)); marks.append(len(steps) - 1)
        return here
    start = np.array(way[1][:2]); steps.append(way[1]); here, k = round_(first, start), first
    while k < max(levels):
        up = [s for s in stairs if s.low <= k < s.high and k + 1 in levels]
        done = False
        for s in sorted(up, key=lambda q: -q.high):
            f = flights(levels[k].ground.storey, s); at = len(steps); there = go(k, here, np.array(f[0][:2]))
            if there is None: del steps[at:]; continue
            steps.extend([x, y, levels[k].z - z0 + q] for x, y, q in f); here = np.array(f[-1][:2]); k += 1; done = True; break
        if not done or levels[k].roof: break
        here = round_(k, here)
    for k, lv in levels.items():  # wings that only another stair reaches
        if lv.roof: continue
        for s in stairs:
            if s.low <= k <= s.high and targets(k):
                o, u, v = lv.ground.storey._frame(s); spot = o + u * s.landing / 2 + v * (s.width / 2 - 0.075)
                if lv.ground.nearest(spot) is None: continue
                jumps.append(len(steps)); steps.append([float(spot[0]), float(spot[1]), lv.z - z0]); n = len(marks); round_(k, spot)
                if len(marks) == n: jumps.pop(); del steps[-1]
    there = [(k, i) for k, lv in levels.items() for i, r in enumerate(lv.rooms) if r.group in ('room', 'hall', 'toilet')]
    left = [(levels[k].floor, levels[k].rooms[i].number, levels[k].rooms[i].kind) for k, i in there if (k, i) not in seen]
    turn = h.turn; axes = np.array([[np.cos(turn), np.sin(turn)], [-np.sin(turn), np.cos(turn)]]); door = np.array(h.outside(np.array(steps[0][:2])))
    return h.name, h.key, dict(tour=[[round(float(v), 2) for v in p] for p in steps], rooms=marks, jumps=jumps, there=len(there), left=left, door=[round(float(v), 2) for v in door])
def feet(rows):
    """The foot of the stairs before each door: one more place at the head of the way, straight out from the door, where the earth is higher than all that is built."""
    from outer import triangles
    from worldgen.geo import Grid
    from worldgen.compose import terrain
    s = json.loads((SCENE / 'scene.json').read_text('utf8')); grid = Grid(s['near']['size'], s['near']['spacing']); near = np.fromfile(SCENE / 'near.r32', '<f4').reshape(grid.size, grid.size)
    for c in ('nthu', 'nycu'):
        es = [e for e in json.loads((SCENE / f'indoors/{c}/index.json').read_text('utf8')) if e['key'] in rows]
        if not es: continue
        T, _ = triangles(SCENE / f'models/{c}.glb'); n = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); T = T[n[:, 1] > 0.3 * np.linalg.norm(n, axis=1)]; Q = np.stack([T[..., 0], -T[..., 2]], -1)
        for e in es:
            row = rows[e['key']]; first = np.array(row['tour'][0][:2]); d = min(e['doors'], key=lambda q: np.hypot(*(np.array(q['place']) - first)) + 9 * abs(q['z'] - row['tour'][0][2]))
            ax = np.array([[np.cos(e['turn']), np.sin(e['turn'])], [-np.sin(e['turn']), np.cos(e['turn'])]]); at = np.array(e['at'][:2], float); o = np.array([np.cos(d['face']), np.sin(d['face'])]); home = e['z'] + d['z']
            box = np.array([np.array(d['place']) + o * k for k in (0, 18)]) @ ax + at; m = (Q.min(1) <= box.max(0) + 0.1).all(1) & (Q.max(1) >= box.min(0) - 0.1).all(1) & (T[..., 1].min(1) < home + 0.5) & (T[..., 1].max(1) > home - 6); q3, t3 = Q[m], T[m]
            for far in np.arange(2.4, 16.0, 0.3):
                p = np.array(d['place']) + o * far; w = p @ ax + at; earth = float(np.ravel(terrain.sample(near, grid, *w))[0]); A, B, C = q3[:, 0], q3[:, 1], q3[:, 2]
                det = np.cross(B - A, C - A); det = np.where(np.abs(det) < 1e-9, 1e9, det); v = np.cross(w - A, C - A) / det; u = np.cross(B - A, w - A) / det; ok = (v >= -1e-6) & (u >= -1e-6) & (u + v <= 1 + 1e-6)
                h = t3[ok, 0, 1] + v[ok] * (t3[ok, 1, 1] - t3[ok, 0, 1]) + u[ok] * (t3[ok, 2, 1] - t3[ok, 0, 1]); h = h[h < home + 0.5]
                if not len(h) or h.max() < earth + 0.1: break
            else:  # a terrace before the door: the way begins on it
                p = np.array(d['place']) + o * 11.0; row['foot'] = None; row['tour'].insert(0, [round(float(p[0]), 2), round(float(p[1]), 2), row['tour'][0][2] + 0.1]); row['rooms'] = [k + 1 for k in row['rooms']]; row['jumps'] = [k + 1 for k in row['jumps']]; continue
            p = np.array(d['place']) + o * (far + 0.6); w = p @ ax + at; row['foot'] = round(float(far), 1)
            row['tour'].insert(0, [round(float(p[0]), 2), round(float(p[1]), 2), round(earth - e['z'], 2)]); row['rooms'] = [k + 1 for k in row['rooms']]; row['jumps'] = [k + 1 for k in row['jumps']]; row['door'] = [round(float(v), 2) for v in w]
def approach(rows):
    f = json.loads((SCENE / 'features.json').read_text('utf8'))
    lines = [LineString([p[:2] for p in q['points']]) for q in f if q['kind'] == 'highway' and q['shape'] == 'line' and len(q['points']) > 1 and q['type'] not in ('steps', 'motorway', 'trunk', 'proposed', 'construction') and not any(t.startswith('worldgen') for t in q['tags']) and q['tags'].get('tunnel') is None and q['tags'].get('bridge') is None]
    houses = shapely.STRtree([Polygon([p[:2] for p in q['points']]) for q in f if q['kind'] == 'building' and q['shape'] == 'area' and len(q['points']) > 3 and q['type'] != 'roof'])
    for row in rows.values():
        p = Point(row['door']); best = None
        if row.get('foot') is None: row['from'], row['far'] = None, None; continue
        for l in lines:
            if l.distance(p) > 90: continue
            for q in (l.interpolate(l.project(p)), *(l.interpolate(d) for d in np.arange(0, l.length, 6.0))):
                if q.distance(p) > 90: continue
                w = LineString([q, p]) if q.distance(p) > 0.05 else None
                if w is not None and len(houses.query(w.buffer(0.5), predicate='intersects')): continue
                if best is None or q.distance(p) < best[0]: best = q.distance(p), (round(q.x, 2), round(q.y, 2))
        row['from'], row['far'] = (list(best[1]), round(best[0], 1)) if best else (None, None)
if __name__ == '__main__':
    hs = [h for c in ('nthu', 'nycu') for h in pickle.load(open(f'{PRE}_{c}.pkl', 'rb')) if h.name in names or h.key[:4] in names]; rows = {}
    with ProcessPoolExecutor(2) as pool:
        for name, key, row in pool.map(tour, hs):
            rows[key] = row; long = float(np.linalg.norm(np.diff(np.array(row['tour']), axis=0), axis=1).sum()); print(name, key[:4], 'rooms', len(row['rooms']), 'of', row['there'], 'way', round(long), 'm, jumps', len(row['jumps']), 'left', row['left'][:5], flush=True)
    feet(rows); approach(rows); print({k[:4]: (r['foot'], r['far']) for k, r in rows.items()}); Path(out).write_text(json.dumps(rows), 'utf8')
