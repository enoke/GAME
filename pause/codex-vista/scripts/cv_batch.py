from pathlib import Path
import numpy as np, sys, json, pickle, time
from shapely.geometry import Point, LineString, Polygon
v=Path(__file__).parent
sys.path.insert(0,str(v/'next'))
from worldgen.indoors import store, places_nthu as nt, furnish as F
from worldgen.landmarks.nthu import rooms
save=v/sys.argv[1]
save.mkdir(exist_ok=True)
houses,A,B=pickle.load(open(v/'houses.pkl','rb'))
names='旺宏館　總圖書館|大禮堂|風雲樓|水木生活中心|體育館|人文社會館|教育館|工程一館|台達館|資電館'.split('|')
if len(sys.argv)>2:names=sys.argv[2:]
views,entries,trace,signs=[],[],[],[]
orig,directory,atrium=store.furnish,nt._inscription,F.ALIAS['atrium']
def sign(sheet,frame,words,*args):
    if words==h.spec.get('directory'): signs.append(frame)
    return directory(sheet,frame,words,*args)
def logatrium(p):
    if not trace and p.high>8:
        print('atrium',p.high,'holes',len(p.room.holes),[(nt._faces(p,w)[0], round(w[3])) for w in p.walls() if w[3]>4],flush=True)
        trace.append(p.inner)
    return atrium(p)
def furnish(st,turn,style):
    signs.clear()
    trace.clear()
    items=orig(st,turn,style)
    level=st.level
    gates=[w for w in level.ways if w.style=='entrance']
    if not gates:return items
    bounds=[Polygon([c+u*x+n*y for x,y in ((-w,-d),(w,-d),(w,d),(-w,d))]) for c,u,n,w,d,high in st.stand if high>0.28]
    def openat(q,shape):
        return shape.contains(Point(q).buffer(0.26)) and not any(b.distance(Point(q))<0.30 for b in bounds)
    def shot(tag,q,target,pitch=-5):
        d=target-q
        views.append(f"{names.index(h.name):02d}_{tag},{h.key},{level.floor},{q[0]:.2f},{q[1]:.2f},1.58,{np.degrees(np.arctan2(d[1],d[0])):.1f},{pitch}")
    for o,u,n in signs:
        shape=next((r for r in st.inner if r.contains(Point(o+n*0.22))),None)
        if shape is None: continue
        for d,b in [(3.5,1.5),(3.3,-0.8),(2.4,0),(1.9,0.7),(1.55,0),(1.25,0),(1.0,0)]:
            q=o+n*d+u*b
            if openat(q,shape) and shape.covers(LineString([q,o+n*0.1])):
                shot('sign',q,o,-3);break
    for w in gates:
        shape=st.inner[w.rooms[1]]
        d=np.array([-w.along[1],w.along[0]])
        if not shape.contains(Point(w.place+d*0.9)): d=-d
        q=w.place+d*1.03
        if openat(q,shape):
            shot('gate',q,q+d);break
    for r in trace:
        x0,y0,x1,y1=r.bounds
        centre=np.array(r.representative_point().coords[0])
        for k,(u0,v0) in enumerate(((0.2,0.4),(0.8,0.3),(0.4,0.85),(0.75,0.6))):
            for t in (0,0.25,0.5,0.72):
                q=np.array([x0+u0*(x1-x0),y0+v0*(y1-y0)])*(1-t)+centre*t
                if openat(q,r):
                    shot('hall'+str(k),q,centre,9);break
    print('  floor',level.floor, 'board',len(signs),'cases',sum(k[0]=='trophy_case' for k in items), 'posts',sum(k[0]=='belt_posts' for k in items),'gates', [level.rooms[w.rooms[1]].kind for w in gates][:4],flush=True)
    return items
store.furnish=furnish
nt._inscription=sign
F.ALIAS['atrium']=logatrium
start=time.time()
for h in sorted((h for h in houses if h.name in names),key=lambda h:names.index(h.name)):
    key=next(n for n in rooms.USES if rooms.LABELS.get(n,n)==h.name)
    h.name,h.kind,spec=rooms.use(key,{})
    h.spec={**h.spec,**spec}
    print(h.name, h.key, flush=True)
    e=store.build(h,save/(h.key+'.land'))
    at=h.origin@A+B
    d=h.axes[0]@A
    entries.append(e|dict(at=at.round(3).tolist(),turn=round(float(np.arctan2(d[1],d[0])),5)))
    print('  ',e['rooms'],'rooms, lost',len(e['lost']), 'time',round(time.time()-start),flush=True)
    (save/'index.json').write_text(json.dumps(entries,ensure_ascii=False),'utf8')
    (save/'spots.txt').write_text(';'.join(views),'utf8')

