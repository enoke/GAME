import sys, time, numpy as np
sys.path.insert(0, ".")
from worldgen.indoors import prints, paintings
from PIL import Image
W,H=320,256
s=Image.new("RGB",(4*(W*1+8)+0,4*(H+8)))
num=list(prints.KINDS).index("art")
t=time.time()
for k in range(13):
    im=paintings.draw(k,W,H,np.random.default_rng([num,k])); assert im.size==(W,H)
    s.paste(im,((k%4)*(W+8),(k//4)*(H+8)))
print(time.time()-t)
s.save("C:/Users/enoke/AppData/Local/Temp/claude/s/579422097956/scratchpad/photo/vista/art.png")
