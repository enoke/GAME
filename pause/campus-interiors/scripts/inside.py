"""inside.py campus key x y z [reach]: outer triangles near a place in a house, in its metres."""
import json, sys
import numpy as np
from outer import triangles, S
c, key, x, y, z, *r = sys.argv[1:]; r = float(r[0]) if r else 0.6; T, M = triangles(S/f"models/{c}.glb"); L = json.loads((S/'indoors'/c/'index.json').read_text('utf8'))
e = next(q for q in L if q["key"].startswith(key)); co, si = np.cos(e["turn"]), np.sin(e["turn"])
dx, dy = T[..., 0] - e["at"][0], -T[..., 2] - e["at"][1]; Q = np.stack([dx * co + dy * si, -dx * si + dy * co, T[..., 1] - e["z"]], -1); p = np.array([float(x), float(y), float(z) + 0.9])
hit = np.nonzero((Q.max(1) > p - (r, r, .9)).all(1) & (Q.min(1) < p + (r, r, .9)).all(1))[0]; print(e["name"], e["storeys"], "storeys, outline", np.round(e["outline"], 1).tolist()[:14], "head", e.get("head"))
for i in hit[:30]: print("  ", M[i], np.round(Q[i], 2).tolist())
