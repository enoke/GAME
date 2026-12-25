"""Use on our staged copy with the existing test houses."""
import sys, runpy
from pathlib import Path
import numpy as np
v=Path(__file__).parent
root=Path.cwd()
sys.path.insert(0,str(root))
t=runpy.run_path('tests/test_indoors.py')
from worldgen.indoors import store,places_nthu as nt,groups,pieces
from worldgen.landmarks.nthu import rooms
from shapely.geometry import Point
signs=[]
old=nt._inscription
def test_text(sheet,frame,words,x,y,z,size,colour):
    if words==h.spec['directory']:
        signs.append((frame,words))
    old(sheet,frame,words,x,y,z,size,colour)
nt._inscription=test_text
for key in ('工程一館','教育館'):
    title,kind,opts=rooms.use(key,{})
    assert opts['directory']==title
    results=[]
    for n in range(2):
        signs.clear()
        h=t['house'](t['BLOCK'],kind=kind,name=title,**opts)
        p=root/(key+str(n)+'.land')
        a=store.build(h,p)
        assert not a['lost'],a['lost']
        assert signs,key
        o,u,normal=signs[0][0]
        for l in h.levels:
            for w in l.ways:
                if w.style=='entrance':
                    assert np.linalg.norm(w.place-o)>w.width/2+0.3
                if w.style in ('leaf','double','entrance'):
                    d=np.array([-w.along[1],w.along[0]])
                    assert any(l.ground.nearest(w.place+d*s,0.5) is not None for s in (-0.6,0.6)), (l.floor,w.style)
        assert set(x for x,y in nt._destinations(h))=={1,2,3}
        results.append(p.read_bytes())
    assert results[0]==results[1], key
    print(key, 'readable floors, clear entrances, no lost rooms and repeatable file', flush=True)
for recipes in groups.PUBLIC.values():
    for name in recipes:
        assert all(k in pieces.PIECES for k,*_ in groups.groups()[name]),name
assert all(rooms.use(n,{})[1]=='dormitory' for n in rooms.DORMITORIES)
print('All department groups registered, 22 dormitory uses',flush=True)

