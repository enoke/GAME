"""split.py: the ways through every room of the 26 sample houses, cut into runs of about four minutes; a long way is cut where it enters a room."""
import json, numpy as np
a={}
for n in 'abc': a|=json.load(open(f'fin_{n}.json',encoding='utf8'))
names={}
from pathlib import Path
for c in ('nthu','nycu'):
    for e in json.loads(Path(f'C:/Users/enoke/Desktop/Program/GAME/data/scenes/清華大學與交通大學/indoors/{c}/index.json').read_text('utf8')): names[e['key']]=e['name']
LIMIT=3300.0; parts=[]
for k,r in a.items():
    t=np.array(r['tour'],float); s=np.r_[0,np.cumsum(np.linalg.norm(np.diff(t,axis=0),axis=1))]; n=int(np.ceil(s[-1]/LIMIT)); marks=r['rooms']; at=[0]
    for i in range(1,n): at.append(min(marks,key=lambda m:abs(s[m]-s[-1]*i/n)))
    at.append(len(t)-1)
    for i in range(n):
        u,v=at[i],at[i+1]; rooms=[m-u for m in marks if (u<m if i else 0<=m) and m<=v]; jumps=[j-u for j in r['jumps'] if u<j<=v]
        tour=r['tour'][u:v+1]
        if i: head=r['tour'][:3]; tour=head+tour; rooms=[m+3 for m in rooms]; jumps=[3]+[j+3 for j in jumps]  # in by the door, then at once to where the part begins
        parts.append((k,dict(tour=tour,rooms=rooms,jumps=jumps,there=len(rooms),**({'from':r.get('from')} if r.get('from') else {})),s[v]-s[u]))
runs=[]; run={}; total=0
for k,p,l in sorted(parts,key=lambda q:-q[2]):
    for q in runs:
        if k not in q[0] and q[1]+l<=LIMIT: q[0][k]=p; q[1]+=l; break
    else: runs.append([{k:p},l])
for i,(r,l) in enumerate(runs): json.dump(r,open(f'w_s{i}.json','w',encoding='utf8'),ensure_ascii=False); print(f's{i}',round(l),'m',[(names[k],len(p['rooms'])) for k,p in r.items()])
print(sum(len(p['rooms']) for _,p,_ in parts), sum(r['there'] for r in a.values()))
