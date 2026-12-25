"""table.py NEWDIR: rooms per house before (11:31) and after, matched by key, or by name and place; those that change by more than 10 %."""
import sys, json, numpy as np
from pathlib import Path
new=Path(sys.argv[1])
for c in ('nthu','nycu'):
    a=json.loads(Path(f'idx1131/{c}.json').read_text('utf8')); b=json.loads((new/c/'index.json').read_text('utf8')); K={e['key']:e for e in a}; left=dict(K); rows=[]; fresh=[]
    for e in b:
        o=left.pop(e['key'],None)
        if o is None:
            q=[x for x in left.values() if x['name']==e['name'] and ('at' not in e or np.hypot(*np.subtract(x['at'][:2],e['at'][:2]))<40)]
            if q: o=left.pop(q[0]['key'])
        if o is None: fresh.append(e['name']+' '+e['key'][:4]); continue
        if e['rooms']!=o['rooms']: rows.append((e['name'],e['key'][:4],o['rooms'],e['rooms'],o['storeys'],e['storeys'],o.get('area'),e.get('area')))
    big=[r for r in rows if abs(r[3]-r[2])>max(0.1*r[2],0)]
    print(c,len(a),len(b),'rooms',sum(e['rooms'] for e in a),sum(e['rooms'] for e in b),'storeys',sum(e['storeys'] for e in a),sum(e['storeys'] for e in b),'changed',len(rows),'more than 10 %',len(big)); print('  new',fresh,'gone',[x['name']+' '+k[:4] for k,x in left.items()])
    print('  '+', '.join(f"{n} {k} {x}->{y}"+(f" ({s}->{t} storeys)" if s!=t else '')+(f" [{p}->{q} m2]" if abs(p-q)>0.05*p else '') for n,k,x,y,s,t,p,q in big))
