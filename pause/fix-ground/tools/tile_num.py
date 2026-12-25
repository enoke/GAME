import numpy as np, sys
from PIL import Image
S='C:/Users/enoke/AppData/Local/Temp/claude/s/579422097956/scratchpad/walls/ref_lib/'; P='C:/Users/enoke/Desktop/Program/GAME/shots/photo/fix-ground/'
def lin(p, box):
    a=np.asarray(Image.open(p).convert('RGB').crop(box),float)/255; a=np.where(a<.04045,a/12.92,((a+.055)/1.055)**2.4); m=a.reshape(-1,3).mean(0); return m
def show(n,m,ref=None): print(f'{n:28s} L {m@[.2126,.7152,.0722]:.3f} R/G {m[0]/m[1]:.2f} B/G {m[2]/m[1]:.2f}', '' if ref is None else f'to lawn {m[1]/ref[1]:.2f}')
h=S+'h13.jpg'; g=lin(h,(330,660,520,780)); show('h13 lawn',g); show('h13 pink+joints near',lin(h,(700,850,1200,955)),g); show('h13 pink mid',lin(h,(760,700,1000,730)),g); show('h13 left',lin(h,(290,850,600,950)),g)
show('h6 near left',lin(S+'h6.jpg',(20,850,330,950))); show('h6 right',lin(S+'h6.jpg',(560,850,900,950)))
show('h3 walk',lin(S+'h3.jpg',(300,720,800,840))); show('h10 sun',lin(S+'h10.jpg',(300,880,420,930)))
b=S+'h5.jpg'; g5=lin(b,(200,780,900,900)); show('h5 lawn',g5)
q=P+'r2a/hoan.jpg'; g2=lin(q,(780,550,880,575)); show('game lawn',g2); show('game tiles',lin(q,(880,860,1150,950)),g2); show('game tiles far',lin(q,(950,660,1080,690)),g2)
print()
q=P+'r3a/h13_haoran.jpg'; g3=lin(q,(1500,960,1580,980)); show('game h13 lawn',g3); show('game h13 tiles',lin(q,(560,900,800,1060)),g3); show('  mid',lin(q,(700,830,1100,880)),g3); show('  wall',lin(q,(480,560,620,680))); show('photo wall',lin(h,(60,700,90,760)) if 0 else lin(h,(640,420,700,470)))
q=P+'r3a/hoan.jpg'; show('game sun tiles',lin(q,(60,900,560,1000)))
