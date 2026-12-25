"""draw.py which name [floors...]: plan of a house with furniture and what can be reached."""
import sys,pickle
import numpy as np
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
sys.path.insert(0,'C:/Users/enoke/Desktop/Program/GAME')
from worldgen.indoors import store
from worldgen.indoors.pieces import PIECES
from worldgen.landmarks.nthu import rooms as rn
from worldgen.landmarks.nycu import rooms as ry
import worldgen.indoors.furnish as F
which,name,*floors=sys.argv[1:]
hs=pickle.load(open('C:/Users/enoke/AppData/Local/Temp/claude/s/579422097956/scratchpad/photo/vista/houses.pkl','rb'))[0]; h=max((h for h in hs if name in (h.name,h.key)), key=lambda h: sum(v.shape.area for v in h.volumes))
made={}
real=store.furnish
def spy(storey,turn,style):
    items=real(storey,turn,style); made[storey.level.index]=(storey,items); return items
store.furnish=spy
if '-spec' in floors:  # take the present wishes of the module
    floors.remove('-spec'); mod={'nthu':rn,'nycu':ry}[which]
    for key,label in list(getattr(mod,'LABELS',{}).items())+[(name,name)]:
        if label==name and key in mod.USES:
            kind,own=mod.USES[key] if isinstance(mod.USES[key],tuple) else (mod.USES[key],{}); h.kind=kind; h.spec=dict(own); break
e=store.build(h,Path('C:/Users/enoke/AppData/Local/Temp/claude/s/579422097956/scratchpad/photo/vista/t.land')); print(e['rooms'],'rooms; lost',e['lost'])
font=ImageFont.truetype('C:/Windows/Fonts/msjh.ttc',11)
COL=dict(corridor=(235,232,220),stairs=(250,200,120),lift=(200,200,200),toilet=(170,215,235))
S=26 if len(floors)==1 else 12; ims=[]
for lv in h.levels:
    if floors and str(lv.floor) not in floors: continue
    g=lv.ground
    if lv.index not in made: continue
    storey,items=made[lv.index]
    x0,y0,x1,y1=lv.shape.buffer(1).bounds; W,H=int((x1-x0)*S),int((y1-y0)*S)
    im=Image.new('RGB',(W,H),(90,90,90)); d=ImageDraw.Draw(im); T=lambda p:[((x-x0)*S,(y1-y)*S) for x,y in p]
    for r,inner in zip(lv.rooms,storey.inner):
        for q in getattr(inner,'geoms',[inner]):
            if q.is_empty: continue
            d.polygon(T(np.asarray(q.exterior.coords)[:,:2]),fill=COL.get(r.kind,(250,250,250)))
            for k in q.interiors: d.polygon(T(np.asarray(k.coords)[:,:2]),fill=(90,90,90))
    for w in lv.ways:
        a,b=w.place-w.along*w.width/2,w.place+w.along*w.width/2; d.line(T([a,b]),fill=(220,60,60),width=3)
    for kind,x,y,z,t,sx,sy,*_ in items:
        if z>1.5 or kind.endswith('lamp'): continue
        w,dd=PIECES[kind].size[0]*sx/2,PIECES[kind].size[1]*sy/2; c,s=np.cos(t),np.sin(t)
        q=[(x+c*a-s*b,y+s*a+c*b) for a,b in ((-w,-dd),(w,-dd),(w,dd),(-w,dd))]
        d.polygon(T(q),outline=(60,90,160) if z<0.3 else (200,120,40))
    for r in lv.rooms:
        if r.kind in ('stairs','lift'): continue
        c=r.shape.representative_point(); d.text(T([(c.x,c.y)])[0],f'{r.number}{r.label}',fill=(0,0,0),font=font,anchor='mm')
    d.text((4,4),f'{lv.floor}F {lv.shape.area:.0f}m2',fill=(255,255,0),font=font); ims.append(im)
cols=min(len(ims),3 if len(ims)>2 else 2)
rows=[ims[i:i+cols] for i in range(0,len(ims),cols)]
o=Image.new('RGB',(max(sum(i.width+6 for i in r) for r in rows),sum(max(i.height for i in r)+6 for r in rows)),'black'); y=0
for r in rows:
    x=0
    for i in r: o.paste(i,(x,y)); x+=i.width+6
    y+=max(i.height for i in r)+6
o.thumbnail((1950,1950)); o.save('C:/Users/enoke/AppData/Local/Temp/claude/s/579422097956/scratchpad/photo/vista/draw.png'); print(o.size)
