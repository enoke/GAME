"""crowns.py x,z,bearing...: trees of the present scene around standpoints: whose crown one stands in, and what stands before the lens within 25 m."""
import sys; sys.path.insert(0, "C:/Users/enoke/AppData/Local/Temp/claude/s/579422097956/scratchpad/walls"); sys.stdout.reconfigure(encoding="utf-8")
import numpy as np, ground as G
for ask in sys.argv[1:]:
    x, z, b = map(float, ask.split(",")); r = np.radians(b); d = np.array([np.sin(r), -np.cos(r)]); rel = G.T[:, :2] - (x, z); along, side = rel @ d, rel @ [-d[1], d[0]]; crown = 0.22 * G.T[:, 2]
    front = (along > 0) & (along < 25) & (np.abs(side) < crown + along * 0.35)
    print(ask, "crowns over it", int((np.hypot(*rel.T) < crown + 1.5).sum()), "before it", sorted((round(float(a)), round(float(s)), round(float(q))) for a, s, q in zip(along[front], side[front], G.T[front, 2]))[:8])
