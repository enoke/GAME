import sys, numpy as np
sys.path.insert(0,"C:/Users/enoke/Desktop/Program/GAME")
from PIL import Image
from scipy import ndimage
N=1024; WIDE=16.0; LONG=2.0
OUT="C:/Users/enoke/AppData/Local/Temp/claude/s/579422097956/scratchpad/photo/vista/"
dice=np.random.default_rng(3)
nn=np.fft.fftfreq(N,1/N); KX,KY=np.meshgrid(nn,nn)
def noise(wide,long,steep=3.0):
    """features of so many metres and seconds"""
    k=np.hypot(KX/(WIDE/wide),KY/(LONG/long))
    f=np.fft.ifft2(np.fft.fft2(dice.standard_normal((N,N)))*np.sqrt(k**0.0/(1+k**2)**(steep))).real
    return (f-f.mean())/f.std()
S=(np.arange(N)+.5)[:,None]/N*LONG  # seconds since the ledge, grows downwards
def ridge(f): return 1-np.sqrt(f**2+0.004)
def fronts(L,wide,reach,k,warp=0,hang=.6):
    phi=ridge(noise(wide,L*1.6,2.2))*reach+ridge(noise(wide*.4,L*.8,2.0))*reach*.35+warp
    v=((phi-S)/L)%1.0
    return v
def make():
    base=noise(3.0,.5,2.5)*.08
    v1=fronts(LONG/4,2.8,.30,3,base); v2=fronts(LONG/7,1.25,.17,3,base); v3=fronts(LONG/15,.55,.075,3,base); v4=fronts(LONG/34,.24,.032,3,base)
    big=np.clip(.5+.36*noise(1.9,.5,2.6),0,1); mid=np.clip(.5+.42*noise(.8,.2,2.4),0,1); small=np.clip(.5+.4*noise(.35,.09,2.2),0,1)
    soft=noise(.6,.10,2.6); grain=noise(.10,.012,1.8)
    e=lambda v,k,h=.07:np.exp(-v*k)*np.clip(v/h,0,1)
    dens=1.2*e(v1,2.8)*(.4+1.2*big)+1.0*e(v2,2.6)*(.25+1.4*mid)+.45*e(v3,2.2)*(.2+1.5*small)+.14*e(v4,1.5)
    dens=dens*(1+.28*soft+.07*grain)
    light=np.clip(.26+.44*e(v1,1.9)+.42*e(v2,1.9)*(.5+mid)+.22*e(v3,1.8)*(.4+1.2*small)+.06*e(v4,1.2)+.09*soft+.025*grain,0,1.6)
    return dens,light
d,l=make()
print(np.percentile(d,(1,10,50,90,99)),np.percentile(l,(1,10,50,90,99)))
Image.fromarray((np.clip(np.hstack([d/1.8,l/1.3]),0,1)*255).astype(np.uint8)).save(OUT+"f.png")
np.savez(OUT+"f.npz",d=d.astype(np.float32),l=l.astype(np.float32))
