"""steps_out.py key: what one can stand on before the doors of a house, in the outer model and as earth."""
import sys, json, numpy as np
from pathlib import Path
sys.path.insert(0,'.')
from outer import triangles, S
R = S/'indoors'
import shapely
for c in ('nthu','nycu'):
    T = M = None
    for e in json.loads((R/c/'index.json').read_text('utf8')):
        if not any(e['key'].startswith(k) for k in sys.argv[1:]): continue
        if T is None: T, M = triangles(S/f'models/{c}.glb')
        ax = np.array([[np.cos(e['turn']), np.sin(e['turn'])], [-np.sin(e['turn']), np.cos(e['turn'])]]); at = np.array(e['at'][:2], float)
        n = np.cross(T[:,1]-T[:,0], T[:,2]-T[:,0]); L = np.linalg.norm(n, axis=1); up = n[:,1]/np.maximum(L,1e-9)
        P = (np.stack([T[...,0], -T[...,2]], -1) - at) @ ax.T; h = T[...,1] - e['z']
        for d in e['doors']:
            o = np.array([np.cos(d['face']), np.sin(d['face'])]); p = np.array(d['place']); zz = d['z']
            print(e['name'], e['key'][:4], 'door', d['place'], 'z', zz, 'face', round(np.degrees(d['face'])), 'width', d['width'])
            rows = []
            for s in np.arange(0.3, 24, 1.2):
                q = p + o*s; m = (up > 0.3) & (P.min(1) <= q).all(1) & (P.max(1) >= q).all(1) & (h.min(1) < zz + 1.0) & (h.max(1) > zz - 4)
                got = []
                for i in np.flatnonzero(m):
                    A,B,C = P[i]; v = np.linalg.solve(np.array([B-A, C-A]).T, q-A) if abs(np.cross(B-A, C-A)) > 1e-9 else (-1,-1)
                    if v[0] >= -1e-6 and v[1] >= -1e-6 and v[0]+v[1] <= 1+1e-6: got.append((round(float(h[i,0] + v[0]*(h[i,1]-h[i,0]) + v[1]*(h[i,2]-h[i,0]) - zz), 2), round(float(up[i]), 2)))
                rows.append((round(s,1), sorted(got, reverse=True)[:3]))
            print('   ', rows)
