from pathlib import Path
import json, sys
import numpy as np
v=Path(__file__).parent
sys.path.insert(0,str(v/'next'))
from worldgen.region import files
directory=v/'next/data/scenes/_rooms/indoors/nthu'
houses=json.loads((directory/'index.json').read_text('utf8'))
keys={e['key']:e for e in houses if e['use']=='dormitory'}
assert len(keys)==22,len(keys)
shots={}
for k in (1,2,3):
    for v1 in (v/'second'/f'w{k}.txt').read_text('utf8').strip().strip(';').split(';'):
        name,house,level,*_=v1.split(',')
        if house not in keys or name.startswith('k') or name.startswith('hall_'): continue
        if name.startswith(keys[house]['name']+'_'):
            shots[name]=v1
for key,e in keys.items():
    if any(s.startswith(e['name']+'_') for s in shots):continue
    d,data=files.read(directory/(key+'.land'))
    added=0
    for lv in d['levels']:
        k=lv['plan']
        for j,(_,label) in enumerate(lv['signs']):
            if '寢' not in label: continue
            x,y,z,a=d['plans'][k]['signs'][j]
            leaves=np.frombuffer(data[f'p{k}.leaves'],'<f4').reshape(-1,6)
            if not len(leaves):continue
            face=np.array([np.cos(a),np.sin(a)])
            mid=leaves[:,:2]+np.c_[np.cos(leaves[:,2]),np.sin(leaves[:,2])]*leaves[:,3:4]/2
            q=mid[np.argmin(np.linalg.norm(mid-(x,y),axis=1))]
            if np.linalg.norm(q-(x,y))>1.8:continue
            p=q-face*0.57
            name=e['name']+'_'+str(lv['floor'])+'寢室'
            shots[name]=f"{name},{key},{lv['floor']},{p[0]:.2f},{p[1]:.2f},1.56,{np.degrees(a)+180:.2f},-8"
            p=q+face*0.85
            shots[name+'hall']=f"{name}hall,{key},{lv['floor']},{p[0]:.2f},{p[1]:.2f},1.56,{np.degrees(a)+100:.2f},-6"
            added+=1
            break
        if added:break
    assert added,e['name']
assert len(set(row.split(',')[1] for row in shots.values()))==22
(v/'dormviews.txt').write_text(';'.join(shots.values()),'utf8')
print('22 dorms,',len(shots),'cameras,',sum(e['rooms'] for e in keys.values()),'rooms,',sum(len(e['lost']) for e in keys.values()),'lost')

