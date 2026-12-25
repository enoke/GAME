"""runs.py: the walks through all houses in runs of about four minutes: new outlines, then houses whose rooms changed, then the rest."""
import json, numpy as np
from pathlib import Path
S=Path('C:/Users/enoke/Desktop/Program/GAME/data/scenes/清華大學與交通大學/indoors'); a=json.load(open('all_walk.json',encoding='utf8')); old={}; new={}
for c in ('nthu','nycu'):
    old|={e['key']:e for e in json.loads(Path(f'idx1131/{c}.json').read_text('utf8'))}; new|={e['key']:e for e in json.loads((S/c/'index.json').read_text('utf8'))}
first=[k for k,e in new.items() if k not in old or abs(e.get('area',0)-old[k].get('area',0))>0.05*max(old[k].get('area',1),1) or e['storeys']!=old[k]['storeys']]
second=[k for k in new if k not in first and k in old and new[k]['rooms']!=old[k]['rooms']]; third=[k for k in new if k not in first and k not in second]
long=lambda k: 2*(float(np.hypot(*np.diff(np.array(a[k]['tour'],float),axis=0)[:,:2].T).sum())+(a[k].get('far') or 0))
runs=[]
for group,name in ((first,'n'),(second,'c'),(third,'r')):
    group=[k for k in group if k in a]; run=[]; total=0; i=0
    for k in sorted(group,key=long,reverse=True) if name!='r' else group:
        cost=long(k)/16+1.3
        if run and total+cost>205: runs.append((name+str(i),run,total)); i+=1; run=[]; total=0
        run.append(k); total+=cost
    if run: runs.append((name+str(i),run,total))
for n,r,t in runs:
    json.dump({k:a[k] for k in r},open(f'w_{n}.json','w',encoding='utf8'),ensure_ascii=False); print(n,len(r),'houses',round(t),'s',[new[k]['name'] for k in r][:14])
print(sum(map(long,a))/1000,'km', [k[:4] for k in new if k not in a])
