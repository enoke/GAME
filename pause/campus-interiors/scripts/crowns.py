"""crowns.py: trees whose crowns reach through the walls of houses one can walk into."""
import sys, json, numpy as np, shapely, collections; sys.path.insert(0,'dev10'); sys.path.insert(0,'.')
from pathlib import Path
from worldgen.compose.planting import RECORD, TALLEST, NAMES, KINDS
S=Path('C:/Users/enoke/Desktop/Program/GAME/data/scenes/清華大學與交通大學'); s=json.loads((S/'scene.json').read_text('utf8')); raw=(S/'trees.bin').read_bytes(); X=[]
for t in s['woods']['tiles']:
    d=np.frombuffer(raw,RECORD,t['count'],t['at']+257*4); X.append(np.column_stack([t['x']+d['x']/64,-(t['z']+d['z']/64),t['low']+d['y']/16,d['look']//2,(d['size']/255)**2*TALLEST]))
X=np.concatenate(X); wide=np.array([KINDS[n].width for n in NAMES])[X[:,3].astype(int)]*X[:,4]; clear=np.array([KINDS[n].clear for n in NAMES])[X[:,3].astype(int)]*X[:,4]; pts=shapely.points(X[:,:2])
tree=shapely.STRtree(pts); rows=[]
for c in ('nthu','nycu'):
    for e in json.loads((S/f'indoors/{c}/index.json').read_text('utf8')):
        ax=np.array([[np.cos(e['turn']),np.sin(e['turn'])],[-np.sin(e['turn']),np.cos(e['turn'])]]); ring=shapely.Polygon(np.array(e['outline'])@ax+np.array(e['at'][:2])).buffer(0); i=tree.query(ring.buffer(9)); d=shapely.distance(ring,pts[i]); top=e['z']+e['storeys']*3.6
        deep=wide[i]/2-d; ok=(deep>0.4)&(X[i,2]+clear[i]<top)
        for j,q in zip(i[ok],deep[ok]): rows.append((q,wide[j]/2,NAMES[int(X[j,3])],X[j,4],e['name'],e['key'][:4],round(X[j,0],1),round(X[j,1],1)))
print(len(rows),'crowns reach more than 0.4 m into',len({r[5] for r in rows}),'houses; deeper than 1 m',sum(r[0]>1 for r in rows),', 2 m',sum(r[0]>2 for r in rows)); print(collections.Counter(r[2] for r in rows).most_common(12)); rows.sort(reverse=True)
for r in rows[:12]: print([round(v,1) if isinstance(v,float) else v for v in r])
print([[round(v,1) if isinstance(v,float) else v for v in r] for r in rows if r[4]=='中正堂'][:12])
