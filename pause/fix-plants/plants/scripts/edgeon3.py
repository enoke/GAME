"""edgeon.py: what share of the leaves of a plant is thrown away because its cards are seen from their edge, for a person looking level and from 30 degrees above."""
import sys; sys.path.insert(0, "C:/Users/enoke/AppData/Local/Temp/claude/s/579422097956/scratchpad/plants/r3/root")
import numpy as np
from worldgen.plants import growth
rng = np.random.default_rng(1)
for name in sys.argv[1:]:
    row = []
    for level in (1, 2):
        p, n, uv, c = growth.grow(name, 0, level).arrays()
        t = p.reshape(-1, 3, 3)[c[::3, 3] > .5]; f = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]); area = np.linalg.norm(f, axis=1); f = f / np.maximum(area, 1e-9)[:, None]
        for up in (0, 30):
            lost = shown = whole = 0
            for a in np.arange(8) * np.pi / 4:
                v = np.array([np.cos(a) * np.cos(np.radians(up)), np.sin(np.radians(up)), np.sin(a) * np.cos(np.radians(up))]); d = np.abs(f @ v)
                gone = d < .20 + .34 * rng.uniform(0, 1, len(d)); lost += (area * d)[gone].sum(); whole += (area * d).sum(); shown += (area * d)[~gone].sum()
            row.append(f"{'level' if not up else '30 up'} {lost / whole:.0%}")
    print(f"{name:15s}", "| ".join(row), " mean |n.y|", round(float(np.average(np.abs(f[:, 1]), weights=area)), 2))
