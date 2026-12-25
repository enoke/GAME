import sys
from views import find
for n in sys.argv[1:]:
    h = find(n)
    print(n, h.kind, len(h.levels), "levels", [round(l.high,2) for l in h.levels])
    for l in h.levels:
        for r in l.rooms:
            if r.group == "hall":
                b = r.shape.minimum_rotated_rectangle.exterior.coords
                import numpy as np
                b = np.array(b); e = np.hypot(*(b[1:3]-b[:2]).T)
                print("   ", l.index, r.kind, "tall", r.tall, "area", round(r.shape.area), "sides", e.round(1), "bounds", np.round(r.shape.bounds,1))
        from collections import Counter
        print("   ", l.index, dict(Counter(r.kind for r in l.rooms)))
