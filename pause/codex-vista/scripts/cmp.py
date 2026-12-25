import pickle,sys,numpy as np
from collections import defaultdict
def load(n): return pickle.load(open(f"C:/Users/enoke/AppData/Local/Temp/claude/s/579422097956/scratchpad/photo/vista/{n}.pkl","rb"))
o,n=load(sys.argv[1]),load(sys.argv[2])
def t(rows):
    by=defaultdict(list)
    for r in rows: by[r[0]].append(r)
    return by
a,b=t(o),t(n)
for k in sorted(b): 
    f=lambda v:(len(v),round(float(np.median([r[5] for r in v]))),round(float(np.mean([r[6] for r in v])),2),round(float(np.mean([r[7] for r in v])),2),round(max(r[7] for r in v),1)) if v else None
    print(k,f(a.get(k)),"->",f(b[k]))
