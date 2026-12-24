"""sheet.py OUT.jpg pictures...: puts pictures side by side, two in a row."""
import sys
from PIL import Image
out,*f=sys.argv[1:]; n=(len(f)+1)//2
s=Image.new('RGB',(1920,540*n))
for i,p in enumerate(f): s.paste(Image.open(p).convert('RGB').resize((960,540),Image.LANCZOS),(i%2*960,i//2*540))
s.save(out)
