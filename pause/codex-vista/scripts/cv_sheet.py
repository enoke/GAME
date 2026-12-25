from PIL import Image, ImageOps, ImageDraw
from pathlib import Path
import sys
out, n, w, *args=sys.argv[1:]
n,w=int(n),int(w)
h=round(w*0.57)
sheet=Image.new("RGB",(n*w, ((len(args)+n-1)//n)*(h+22)),(27,29,32))
for i,arg in enumerate(args):
    name,_,crop=arg.partition('@')
    with Image.open(name) as pic:
        if crop: pic=pic.crop(tuple(map(int,crop.split(','))))
        pic=ImageOps.contain(pic,(w,h))
        x,y=i%n*w,i//n*(h+22)
        sheet.paste(pic,(x+(w-pic.width)//2,y+(h-pic.height)//2))
        ImageDraw.Draw(sheet).text((x+5,y+h+3),Path(name).parent.name+' / '+Path(name).stem,fill="white")
sheet.save(out,quality=94)
