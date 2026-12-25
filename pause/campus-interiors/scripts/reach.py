"""reach.py OUT.json: can one walk to the front door of every house from the roads, on foot and without a jump? The whole ground of both campuses, in squares of a quarter metre."""
import sys, json, time, warnings; warnings.simplefilter('ignore'); sys.path.insert(0, '.'); sys.path.insert(0, 'dev10')
import numpy as np, shapely
from pathlib import Path
from shapely.geometry import LineString
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components, dijkstra
from scipy.ndimage import binary_dilation, map_coordinates
from outer import triangles, S
from worldgen.geo import Grid
from worldgen.compose import terrain
import os; STEP, SIZE, UP, LEDGE, K = float(os.environ.get('STEP', 0.25)), float(os.environ.get('SIZE', 110)), 0.616, float(os.environ.get('LEDGE', 0.16)), 5  # LEDGE=0.3: with a step, 1.3: with jumps
s = json.loads((S/'scene.json').read_text('utf8')); grid = Grid(s['near']['size'], s['near']['spacing']); near = np.fromfile(S/'near.r32', '<f4').reshape(grid.size, grid.size)
T = np.concatenate([triangles(S/f'models/{m}.glb')[0] for m in ('nthu', 'nycu', 'bridges', 'qingjiao_path')]); T = np.stack([T[..., 0], -T[..., 2], T[..., 1]], -1).astype('f4')
n = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); long = np.linalg.norm(n, axis=1); T, n = T[long > 1e-7], n[long > 1e-7] / long[long > 1e-7, None]; low, high = T[..., :2].min(1), T[..., :2].max(1); flat = n[:, 2] > UP; steep = np.abs(n[:, 2]) <= UP
f = json.loads((S/'features.json').read_text('utf8'))
WIDE = ('residential', 'service', 'tertiary', 'secondary', 'primary', 'unclassified', 'living_street', 'pedestrian', 'cycleway')
pairs = [(q['type'] in WIDE, LineString([p[:2] for p in q['points']])) for q in f if q['kind'] == 'highway' and q['shape'] == 'line' and len(q['points']) > 1 and q['type'] not in ('steps', 'motorway', 'trunk', 'proposed', 'construction') and q['tags'].get('tunnel') is None and q['tags'].get('bridge') is None]
roads = shapely.STRtree(lines := [l for _, l in pairs]); wide = [w for w, _ in pairs]
def surfaces(t, o, m):
    """Cells (ix, iy) and heights of upward faces over a square of m x m cells whose corner is o."""
    out = []
    if not len(t): return np.zeros((0, 2), int), np.zeros(0)
    a = np.clip(np.ceil((t[..., :2].min(1) - o) / STEP - 0.5), 0, m).astype(int); b = np.clip(np.floor((t[..., :2].max(1) - o) / STEP - 0.5), -1, m - 1).astype(int); w = np.maximum(b - a + 1, 0); c = w[:, 0] * w[:, 1]
    for part in np.array_split(np.flatnonzero(c), max(1, int(c.sum() // 2e6))):
        i = np.repeat(part, c[part]); k = np.arange(len(i)) - np.repeat(np.cumsum(c[part]) - c[part], c[part]); ix, iy = a[i, 0] + k % w[i, 0], a[i, 1] + k // w[i, 0]
        p = o + (np.stack([ix, iy], 1) + 0.5) * STEP; A, B, C = t[i, 0], t[i, 1], t[i, 2]; ab, ac, ap = B[:, :2] - A[:, :2], C[:, :2] - A[:, :2], p - A[:, :2]
        det = ab[:, 0] * ac[:, 1] - ab[:, 1] * ac[:, 0]; det = np.where(np.abs(det) < 1e-9, 1e9, det); v = (ap[:, 0] * ac[:, 1] - ap[:, 1] * ac[:, 0]) / det; u = (ab[:, 0] * ap[:, 1] - ab[:, 1] * ap[:, 0]) / det
        ok = (v >= -1e-4) & (u >= -1e-4) & (u + v <= 1.0001); out.append(np.column_stack([ix[ok], iy[ok], (A[:, 2] + v * (B[:, 2] - A[:, 2]) + u * (C[:, 2] - A[:, 2]))[ok]]))
    r = np.concatenate(out); return r[:, :2].astype(int), r[:, 2]
def specks(t):
    """Points on steep faces, not more than 0.2 m apart."""
    e = np.linalg.norm(t - np.roll(t, 1, 1), axis=2).max(1); k = np.maximum(1, np.ceil(e / 0.2)).astype(int); out = []
    for q in np.unique(k):
        i, j = np.meshgrid(np.arange(q + 1), np.arange(q + 1)); ok = i + j <= q; b = np.stack([1 - (i + j)[ok] / q, i[ok] / q, j[ok] / q], 1); out.append(np.einsum('kc,ncd->nkd', b, t[k == q]).reshape(-1, 3))
    return np.concatenate(out) if out else np.zeros((0, 3))
def tile(o, size):
    """Free places to stand on in a square: cell, height; and pairs of places one step apart."""
    m = int(round(size / STEP)); mask = (high > o - 0.5).all(1) & (low < o + size + 0.5).all(1); c = o + (np.arange(m) + 0.5)[:, None] * STEP
    gx, gy = np.meshgrid(c[:, 0], c[:, 1], indexing='ij'); g = np.asarray(terrain.sample(near, grid, gx.ravel(), gy.ravel())).reshape(m, m); base = g.min() - 1; gx_, gy_ = np.gradient(g, STEP); bank = np.hypot(gx_, gy_).ravel() > 1.3  # too steep to stand on, whatever the direction
    ij, h = surfaces(T[mask & flat], o, m); gi = g[ij[:, 0], ij[:, 1]]; ok = (h > gi - 0.05) & (h < gi + 30); ij, h = ij[ok], h[ok]
    cell = np.concatenate([np.arange(m * m), ij[:, 0] * m + ij[:, 1]]); soil = np.concatenate([bank, np.zeros(len(ij), bool)]); h = np.concatenate([g.ravel(), h]); order = np.lexsort((h, cell)); cell, h, soil = cell[order], h[order], soil[order]
    last = np.r_[(cell[1:] != cell[:-1]) | (h[1:] - h[:-1] > 0.1), True]; cell, h, soil = cell[last], h[last], soil[last]  # of faces close together the upper one
    p = specks(T[mask & steep]); top = float(h.max()) + 2.5; pad = 2; layers = int((top - base) / 0.12) + 1; solid = np.zeros((m + 2 * pad, m + 2 * pad, layers), bool)
    q = np.floor((p[:, :2] - o) / STEP).astype(int) + pad; z = ((p[:, 2] - base) / 0.12).astype(int); ok = (q >= 0).all(1) & (q < m + 2 * pad).all(1) & (z >= 0) & (z < layers); solid[q[ok, 0], q[ok, 1], z[ok]] = True
    k_ = np.arange(-2, 3) * STEP; disc = (np.hypot(*np.meshgrid(k_, k_)) < 0.36)[:, :, None]; solid = binary_dilation(solid, disc)[pad:-pad, pad:-pad]; count = np.concatenate([np.zeros((m, m, 1), np.int32), np.cumsum(solid, 2, dtype=np.int32)], 2)
    # a face above the feet (a slab over a low place) bars the way as well
    x, y = cell // m, cell % m; a = np.clip(np.ceil((h + LEDGE - base) / 0.12), 0, layers).astype(int); b = np.clip(((h + 1.75 - base) / 0.12), 0, layers).astype(int); free = count[x, y, b] == count[x, y, a]
    same = np.r_[(cell[1:] == cell[:-1]) & (h[1:] - h[:-1] < 1.75), False]; free &= ~same & ~soil; cell, h = cell[free], h[free]
    return m, cell, h, solid, base
def links(m, cell, h):
    start = np.searchsorted(cell, np.arange(m * m)); end = np.searchsorted(cell, np.arange(m * m), 'right'); A, B, D = [], [], []; x, y = cell // m, cell % m; index = np.arange(len(cell))
    for dx, dy in ((1, 0), (0, 1), (1, 1), (1, -1)):
        ok = (x + dx < m) & (y + dy < m) & (y + dy >= 0); i = index[ok]; c = (x[ok] + dx) * m + y[ok] + dy; far = np.hypot(dx, dy) * STEP
        for k in range(K):
            j = start[c] + k; good = j < end[c]; ii, jj = i[good], j[good]; near_ = np.abs(h[ii] - h[jj]) <= max(1.28 * far, LEDGE * (LEDGE > 0.2)); A.append(ii[near_]); B.append(jj[near_]); D.append(np.full(near_.sum(), far))
    return np.concatenate(A), np.concatenate(B), np.concatenate(D)
houses = [(c, e) for c in ('nthu', 'nycu') for e in json.loads((S/f'indoors/{c}/index.json').read_text('utf8'))]
def doors(e):
    ax = np.array([[np.cos(e['turn']), np.sin(e['turn'])], [-np.sin(e['turn']), np.cos(e['turn'])]]); at = np.array(e['at'][:2], float)
    for d in e['doors']:
        if not d.get('roof'): yield d, np.array(d['place']) @ ax + at, np.array([np.cos(d['face']), np.sin(d['face'])]) @ ax, e['z'] + d['z']
def way(e, p, o, z, size=SIZE):
    """The way from the nearest road to a door, in campus metres, or nothing."""
    corner = np.floor((p - size / 2) / STEP) * STEP; m, cell, h, *_ = tile(corner, size); a, b, d = links(m, cell, h); n_ = len(cell); g = coo_matrix((d, (a, b)), (n_, n_)).tocsr(); at = corner + (np.column_stack([cell // m, cell % m]) + 0.5) * STEP
    first = None
    for s_ in np.arange(0.5, 3.0, 0.25):
        r = np.hypot(*(at - p - o * s_).T) + 2 * np.abs(h - z) * (np.abs(h - z) > 0.35); i = int(np.argmin(r))
        if r[i] < 0.5: first = i; break
    if first is None: return 'no place before the door', None
    away, before = dijkstra(g, directed=False, indices=first, return_predecessors=True); on, big = np.zeros(n_, bool), np.zeros(n_, bool)
    for q in roads.query(shapely.box(*corner, *(corner + size))):
        box = np.array(lines[q].bounds); some = np.flatnonzero((at > box[:2] - 0.5).all(1) & (at < box[2:] + 0.5).all(1)); some = some[shapely.distance(lines[q], shapely.points(at[some])) < 0.4]; on[some] = True; big[some] |= wide[q]
    low_ = np.abs(h - np.asarray(terrain.sample(near, grid, at[:, 0], at[:, 1])).ravel()) < 0.35; on &= low_; big &= low_; reached = np.isfinite(away); edge = reached & ((at < corner + 1).any(1) | (at > corner + size - 1).any(1))
    if not edge.any(): return f'shut in: {int(reached.sum() / 16)} m2 to walk on', None
    away = np.where(big if (reached & big).any() else on, away, np.inf); i = int(np.argmin(away))
    if not np.isfinite(away[i]): return f'no road on foot; {int(reached.sum() / 16)} m2', None
    path = [i]
    while path[-1] != first: path.append(before[path[-1]])
    q = np.column_stack([at[path], h[path]]); keep = [0]; k = 0  # only the corners of the way
    while k < len(q) - 1:
        j = min(k + 24, len(q) - 1); u = (q[j] - q[k])
        while j > k + 1:
            line = q[k] + np.linspace(0, 1, j - k + 1)[:, None] * (q[j] - q[k])
            if np.abs(line - q[k:j + 1]).max() < 0.13: break
            j -= 1
        keep.append(j); k = j
    return float(away[i]), [[round(float(v), 2) for v in r] for r in q[keep]]
if __name__ == '__main__':
    out, only = sys.argv[1], sys.argv[2:]; rows, t0 = {}, time.time()
    for c, e in houses:
        if only and not any(e['key'].startswith(k) or e['name'] == k for k in only): continue
        got = [(d, *way(e, p, o, z)) for d, p, o, z in doors(e)]; good = [g for g in got if g[2]]
        rows[e['key']] = dict(name=e['name'], campus=c, doors=[dict(place=d['place'], z=d['z'], far=w if r else None, why=None if r else w, way=r) for d, w, r in got])
        print(e['name'], e['key'][:4], '; '.join(f'{w:.0f} m' if r else w for d, w, r in got), flush=True) if len(good) < len(got) or only else None
    json.dump(rows, open(out, 'w', encoding='utf8'), ensure_ascii=False); print(len(rows), 'houses', round(time.time() - t0), 's; no door reached:', [r['name'] + ' ' + k[:4] for k, r in rows.items() if not any(d['way'] for d in r['doors'])])
