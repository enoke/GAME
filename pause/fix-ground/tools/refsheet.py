import sys, glob, os
from PIL import Image, ImageDraw
S='C:/Users/enoke/AppData/Local/Temp/claude/s/579422097956/scratchpad'
pre=sys.argv[2].split(','); w,h,c=int(sys.argv[3]),int(sys.argv[4]),int(sys.argv[5]); names=[f for p in pre for f in sorted(glob.glob(f'{S}/walls/ref/{p}_*.jpg'))]
if len(sys.argv)>6: a,b=map(int,sys.argv[6].split(':')); names=names[a:b]
W=Image.new('RGB',(c*w,-(-len(names)//c)*h)); d=ImageDraw.Draw(W)
for i,f in enumerate(names):
    im=Image.open(f).convert('RGB'); im.thumbnail((w,h)); at=((i%c)*w,(i//c)*h); W.paste(im,at); d.text((at[0]+3,at[1]+3),os.path.basename(f)[:-4],fill=(255,255,0),stroke_width=2,stroke_fill=(0,0,0))
W.save(sys.argv[1],quality=88); print(W.size,len(names))
