import json,sys,numpy as np
for f in sys.argv[1:]:
    d=json.load(open(f,encoding='utf8')); t=0
    for v in d.values(): p=np.array(v['tour'],float); t+=np.hypot(*np.diff(p[:,:2],axis=0).T).sum()
    print(f,len(d),'houses',round(t),'m one way',sum(len(v.get('rooms') or []) for v in d.values()),'rooms')
