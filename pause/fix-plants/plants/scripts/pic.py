import sys; S="C:/Users/enoke/AppData/Local/Temp/claude/s/579422097956/scratchpad/plants/"; sys.path.insert(0,S+"r3/root")
from PIL import Image
import worldgen.plants.leaves as L
print(L.LAYERS[41:], len(L.LAYERS)); out=Image.new("RGB",(1024,512),(170,185,205))
for i,n in enumerate(("bare","bare+")):
    im=L._make(n)[0].convert("RGBA"); print(n, L.span(n), im.size); im=im.resize((512,512)); out.paste(im,(i*512,0),im)
out.save(S+"bare.jpg",quality=90)
