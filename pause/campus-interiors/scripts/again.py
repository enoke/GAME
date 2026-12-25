"""again.py REACH.json OUT.json key...: walks of houses whose straight way from the road was barred, begun with the way that reach.py found."""
import sys, json, struct, numpy as np
from pathlib import Path
S=Path('C:/Users/enoke/Desktop/Program/GAME/data/scenes/清華大學與交通大學'); R=json.load(open(sys.argv[1],encoding='utf8')); rows={}
for c in ('nthu','nycu'):
    for e in json.loads((S/f'indoors/{c}/index.json').read_text('utf8')):
        if not any(e['key'].startswith(k) for k in sys.argv[3:]): continue
        b=(S/f'indoors/{c}/{e["key"]}.land').read_bytes(); t=json.loads(b[4:4+struct.unpack_from('<I',b)[0]])['tour']; first=np.array(t[0][:2])
        d=min(R[e['key']]['doors'],key=lambda d:np.hypot(*(np.array(d['place'])-first))+9*abs(d['z']-t[0][2])); ax=np.array([[np.cos(e['turn']),np.sin(e['turn'])],[-np.sin(e['turn']),np.cos(e['turn'])]]); at=np.array(e['at'][:2])
        if not d['way']: print('no way',e['name'],e['key'][:4],d['why']); continue
        w=np.array(d['way']); q=(w[:,:2]-at)@ax.T; way=[[round(float(x),2),round(float(y),2),round(float(z-e['z']),2)] for (x,y),z in zip(q,w[:,2])]
        rows[e['key']]=dict(tour=way+t,rooms=[],jumps=[],there=0,name=e['name'],door=[float(v) for v in w[-1,:2]]); rows[e['key']]['from']=[float(v) for v in w[0,:2]]; print(e['name'],e['key'][:4],len(way),round(d['far']),'m')
json.dump(rows,open(sys.argv[2],'w',encoding='utf8'),ensure_ascii=False)
