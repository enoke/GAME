"""empty.py CODE PRE [keys/names...]: floor that belongs to no room, per storey."""
import sys, pickle; sys.path.insert(0, sys.argv[1])
from shapely import union_all
from worldgen.indoors import plan
want = sys.argv[3:]; total = gone = 0
for c in ('nthu', 'nycu'):
    for h in pickle.load(open(f'{sys.argv[2]}_{c}.pkl', 'rb')):
        if want and not any(w in h.name or h.key.startswith(w) for w in want): continue
        try: plan.lay_out(h)
        except Exception as e: print(h.name, h.key, repr(e)[:80]); continue
        rows = []
        tall = [(l.index, r) for l in h.levels for r in l.rooms if r.tall > 1]
        for l in h.levels:
            if l.roof: continue
            u = union_all([r.shape.buffer(0.02) for r in l.rooms if not r.shape.is_empty] + [r.shape.buffer(0.3) for k, r in tall if k < l.index < k + r.tall] + [s.shape.buffer(0.02) for s in h.shafts if s.low <= l.index <= s.high])
            rest = l.shape.difference(u); parts = [p for p in getattr(rest, 'geoms', [rest]) if p.geom_type == 'Polygon' and p.area > 4 and not p.buffer(-0.5).is_empty]
            total += l.shape.area; a = sum(p.area for p in parts); gone += a
            if a > 12: rows.append((l.floor, round(a)))
        if rows: print(h.name, h.key[:8], round(sum(x for _, x in rows)), rows[:9], flush=True)
print('all', round(total), 'empty', round(gone), round(100 * gone / total, 3), '%')
