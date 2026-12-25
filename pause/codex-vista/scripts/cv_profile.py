import sys,pickle
from pathlib import Path
base=Path(__file__).parent
sys.path.insert(0,str(base/'next'))
from worldgen.indoors import store
from worldgen.landmarks.nthu import rooms
names='旺宏館　總圖書館|大禮堂|風雲樓|水木生活中心|體育館|人文社會館|教育館|工程一館|台達館|資電館'.split('|')
houses,a,b=pickle.load(open(base/'houses.pkl','rb'))
for h in houses:
    if h.name not in names: continue
    name=next(n for n in rooms.USES if rooms.LABELS.get(n,n)==h.name)
    h.name,h.kind,spec=rooms.use(name,{})
    h.spec={**h.spec, **spec}
    store.lay_out(h)
    print(h.key,h.name,h.kind,'levels',len(h.levels),[(l.floor,[(l.rooms[w.rooms[1]].kind,w.place.round(1).tolist()) for w in l.ways if w.style=='entrance'][:4]) for l in h.levels if any(w.style=='entrance' for w in l.ways)], flush=True)
    print(', '.join(str(l.floor)+' '+ '/'.join(dict.fromkeys(r.label for r in l.rooms if r.label and r.kind not in ('stairs','lift','corridor','toilet')))[:18] for l in h.levels if not l.roof))

