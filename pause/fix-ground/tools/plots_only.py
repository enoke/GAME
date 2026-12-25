"""plots_only.py OUT: the levelled lots and courts alone, on the ground before site()"""
import json,pickle,sys,time,numpy as np
from pathlib import Path
W=Path(__file__).parent; sys.path.insert(0,str(W/'r2'))
from worldgen.compose import terrain,plots
h=np.load(W/'nat/before.npy'); F,grid=pickle.load(open(W/'nat/before.pkl','rb')); O=Path(sys.argv[1]); t=time.time()
n=plots.level(h,grid,F); print('done',round(time.time()-t,1),'s; moved cells',(abs(n-h)>.05).sum(),'largest',abs(n-h).max())
n.astype('<f4').tofile(O/'near.r32'); json.dump(F,open(O/'features.json','w',encoding='utf-8'),ensure_ascii=False,default=lambda o:o.tolist() if hasattr(o,'tolist') else float(o))
g=np.hypot(*np.gradient(n,2.0)); g0=np.hypot(*np.gradient(h,2.0)); new=(g>1.0)&(g0<0.7); print('cells newly steeper than 45 deg',new.sum())
r,c=np.nonzero(new); print(sorted({(round((a-1023.5)*2/40)*40,round((1023.5-b)*2/40)*40) for a,b in zip(c,r)})[:40])
