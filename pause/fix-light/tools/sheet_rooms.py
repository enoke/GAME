from PIL import Image, ImageDraw, ImageOps
import glob
S='C:/Users/enoke/AppData/Local/Temp/claude/s/579422097956/scratchpad/light/'
P=sorted(glob.glob(S+'dl_rooms/*.jpg')); W=Image.new("RGB",(6*300,((len(P)+5)//6)*210)); d=ImageDraw.Draw(W)
for i,p in enumerate(P):
    W.paste(ImageOps.fit(Image.open(p).convert("RGB"),(298,208)),(i%6*300,i//6*210)); d.text((i%6*300+3,i//6*210+3),str(i),fill="red")
W.save(S+'tmp_a.jpg')
