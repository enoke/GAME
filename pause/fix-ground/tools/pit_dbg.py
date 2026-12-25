import sys; from pathlib import Path
W=Path(__file__).parent; sys.path.insert(0,str(W/'r2'))
from worldgen.landmarks.nthu import courts
real=courts.approach; bad=[]
def show(ground,start,floor,deep,stop):
    r=real(ground,start,floor,deep,stop); n=sys._getframe(1).f_locals['house'].name
    if r is None: bad.append(n); print('NONE',n,'start %.1f floor %.1f deep %.1f stop %.1f'%(start,floor,deep,stop),[round(ground(t)-floor,1) for t in range(0,24,2)])
    elif len(r)>1: print('STEPS',n,'climb %.1f'%(r[-1][4]-r[0][4]),[(k[0],round(k[1],1),round(k[3],1)) for k in r],'stop %.1f'%stop)
    return r
courts.approach=show
sys.argv=['x',str(W/'pit')]; exec(open(W/'pit_try.py',encoding='utf-8').read().replace('Path(__file__)','W0').replace('W = W0.parent','W = W'))
print(len(bad))
