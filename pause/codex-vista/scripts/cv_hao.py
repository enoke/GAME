"""Register campus-interiors' generated r2 shell in the trial using its builder's campus coordinates."""
from pathlib import Path
import json, sys, pickle, shutil
import numpy as np
v=Path(__file__).parent
sys.path.insert(0,str(v/'next'))
dest=v/'next/data/scenes/_rooms/indoors/nycu'
source=v.parent.parent/'indoors/r2hao'
h,axes,b=pickle.load(open(v/'houses.pkl','rb'))
entry=json.loads((source/'index.json').read_text('utf8'))[0]
assert entry['key']=='c9ee24dd'
# As in store.write, express both origin and direction in scene coordinates.
origin=np.array([394.65,-446.19])
entry['at']=list(np.round(origin@axes+b,3))
axis=np.array([np.cos(entry['turn']),np.sin(entry['turn'])])@axes
entry['turn']=round(float(np.arctan2(axis[1],axis[0])),5)
print(entry['at'],entry['turn'])
if len(sys.argv)==2 and sys.argv[1]=='register':
    assert 'RESULT OK' in (v/'libcv3.log').read_text('utf8','replace')
    shutil.copyfile(source/'c9ee24dd.land',dest/'c9ee24dd.land')
    (dest/'index.json').write_text(json.dumps([entry],ensure_ascii=False),'utf8')

