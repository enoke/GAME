import pickle,glob,numpy as np
from collections import defaultdict
rows=[r for f in glob.glob("bare_*.pkl") for r in pickle.load(open(f,"rb"))]
by=defaultdict(list)
for r in rows: by[r[0]].append(r)
print(len(rows),"rooms", len({r[1] for r in rows}),"houses")
print(f"{'kind':12} {'n':>4} {'m2':>5} {'cover':>6} {'low10':>6} {'free r':>6} {'max r':>6} kinds")
for k,v in sorted(by.items(), key=lambda t:np.median([r[6] for r in t[1]])):
    c=np.array([r[6] for r in v]); d=np.array([r[7] for r in v])
    print(f"{k:12} {len(v):4} {np.median([r[5] for r in v]):5.0f} {np.median(c):6.2f} {np.quantile(c,.1):6.2f} {np.median(d):6.2f} {d.max():6.2f} {np.median([r[8] for r in v]):4.0f}")
print()
for r in sorted((r for r in rows if r[0] not in("toilet","corridor","shower","gym","pool")), key=lambda r:-r[7])[:45]:
    print(r[1],r[2],r[3],r[0],r[4],f"{r[5]:.0f} m2 cover {r[6]:.2f} free {r[7]:.1f} kinds {r[8]}")
