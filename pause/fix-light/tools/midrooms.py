"""midrooms.py FILES: the middle of all that is not white, as meter.gd reads it, and tones"""
import sys,numpy as np
from PIL import Image,ImageOps
out=[]
for p in sys.argv[1:]:
    im=ImageOps.exif_transpose(Image.open(p)).convert('RGB'); a=np.asarray(im.resize((640,400),Image.BOX)).astype(float); k=a@[.2126,.7152,.0722]
    s=np.asarray(im.resize((32,18),Image.BOX)).astype(float)@[.2126,.7152,.0722]
    row=[np.median(s[s<225]) if (s<225).sum()>115 else 0,*np.percentile(k,(5,25,50,75,95)),k.mean(),k[:200].mean(),k[200:].mean(),100*((a.max(-1)-a.min(-1))/np.maximum(a.max(-1),1)).mean()]
    out.append(row); print(p.replace('\\','/').split('/')[-1][:26].ljust(27),' '.join('%4d'%v for v in row))
print('mean'.ljust(27),' '.join('%4d'%v for v in np.mean(out,0)))
