"""near.py campus key x y r: trees, street things and lines of the map near a place in a house."""
import sys,json,numpy as np; sys.path.insert(0,'dev10')
from pathlib import Path
from worldgen.compose.planting import RECORD,TALLEST,NAMES
S=Path('C:/Users/enoke/Desktop/Program/GAME/data/scenes/清華大學與交通大學'); s=json.loads((S/'scene.json').read_text('utf8')); c,key,x,y,r=sys.argv[1:]; x,y,r=float(x),float(y),float(r)
e=next(q for q in json.loads((S/f'indoors/{c}/index.json').read_text('utf8')) if q['key'].startswith(key)); ax=np.array([[np.cos(e['turn']),np.sin(e['turn'])],[-np.sin(e['turn']),np.cos(e['turn'])]]); at=np.array(e['at'][:2]); w=np.array([x,y])@ax+at; print('campus',np.round(w,1))
raw=(S/'trees.bin').read_bytes()
for t in s['woods']['tiles']:
    d=np.frombuffer(raw,RECORD,t['count'],t['at']+257*4); q=np.column_stack([t['x']+d['x']/64,-(t['z']+d['z']/64)]); l=(q-at)@ax.T
    for i in np.flatnonzero(np.hypot(*(l-(x,y)).T)<r): print('tree',NAMES[d['look'][i]//2],np.round(l[i],2),'height',round((d['size'][i]/255)**2*TALLEST,1),'ground',round(t['low']+d['y'][i]/16-e['z'],2))
print({k:(v if len(str(v))<120 else type(v).__name__) for k,v in s.items() if 'street' in k or 'plants' in k})
