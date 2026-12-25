"""tone24.py SHOTS VARIANT...: brightness of the 27 photographs and of our pictures of the same places"""
import sys, numpy as np
from pathlib import Path
from PIL import Image, ImageOps
W=Path("C:/Users/enoke/AppData/Local/Temp/claude/s/579422097956/scratchpad"); sys.path.insert(0,str(W/"walls"))
import ast
src=(W/"walls/cams.py").read_text("utf-8"); C=ast.literal_eval(src[src.index("C = [")+4:src.index("]\nif __name__")+1])
def tones(p):
    a=np.asarray(ImageOps.fit(ImageOps.exif_transpose(Image.open(p)).convert("RGB"),(640,400))).astype(float); k=a@[.2126,.7152,.0722]
    s=(a.max(-1)-a.min(-1))/np.maximum(a.max(-1),1)
    return [*np.percentile(k,(5,25,35,50,75,95)),np.median(k[200:]),100*s.mean()]
sums={}
for n,photo,label,*rest in C:
    f=W/"nycu/photos/aerial1.jpg" if photo=="aerial1" else next((p for d in ("ref","ref_lib") for p in (W/"walls"/d).rglob(photo+".*")),None)
    row=[("photo",tones(f))]+[(v,tones(Path(sys.argv[1])/f"{n}_{v}.jpg")) for v in sys.argv[2:]]
    w="sun" if rest[5+0] not in (3,) else "grey"
    print(n.ljust(11),w.ljust(4),'  |  '.join(v[:6]+' '+' '.join('%3d'%x for x in t) for v,t in row))
    for v,t in row: sums.setdefault((w,v),[]).append(t)
for k,t in sums.items(): print(k,np.round(np.mean(t,0)).astype(int))
