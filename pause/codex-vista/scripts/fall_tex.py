import sys, numpy as np
sys.path.insert(0,"C:/Users/enoke/Desktop/Program/GAME")
from PIL import Image
from scipy import ndimage
from worldgen import waves
N=1024; WIDE=14.0; LONG=2.0  # metres, seconds
def noise(power,dice,ax=1.0,ay=1.0):
    n=np.fft.fftfreq(N,1/N); kx,ky=np.meshgrid(n,n)
    f=np.fft.ifft2(np.fft.fft2(dice.standard_normal((N,N)))*np.sqrt(1/(1+(np.hypot(kx*ax,ky*ay)/power[0])**power[1]))).real
    return (f-f.mean())/f.std()
def fingers(dice):
    """Water that has broken up: fingers with a sharp tip below and a torn tail, large ones made of small ones."""
    cover=np.zeros((N,N)); shade=np.zeros((N,N))
    wx=noise((9,3.2),dice)*0.10; ws=noise((9,3.2),dice)*0.012
    rough=noise((40,2.6),dice,1,0.5); fine=noise((160,2.2),dice,1,0.6)
    kinds=[(420,1.1,0.30,.55),(1800,.5,.17,.7),(6500,.22,.09,.8),(15000,.10,.05,.8)]
    jobs=[]
    for k,(count,w,d,a) in enumerate(kinds):
        for i in range(count): jobs.append((dice.random()+0.15*k, k, dice.random()*N, dice.random()*N, w*np.exp(dice.normal(0,.35)), d*np.exp(dice.normal(0,.4)), a*dice.uniform(.5,1)))
    jobs.sort()
    px=N/WIDE; ps=N/LONG
    for _,k,x,s,w,d,a in jobs:
        hw=int(w*px*1.0)+2; up=int(d*ps*2.2)+2; dn=2+int(0.02*ps)
        r=np.arange(-up,dn+1); c=np.arange(-hw,hw+1)
        rr=(int(s)+r)%N; cc=(int(x)+c)%N
        g=np.ix_(rr,cc)
        X=(c[None]/px+wx[g]*min(w/.5,1)); S=(-r[:,None]/ps+ws[g]*min(d/.15,1))
        v=S/d; u=np.abs(X)/(w*0.5)
        grow=np.sqrt(np.clip(v*2.6,0,1))*(1-0.25*np.clip(v-.6,0,1))
        body=np.clip((grow-u)*2.2+rough[g]*.32+fine[g]*.16,0,1)*np.clip(v*14,0,1)*np.exp(-np.clip(v,0,9)*1.25)
        body=np.clip(body*a*1.5,0,1)
        light=0.62+0.38*np.exp(-np.clip(v,0,9)*1.6)-0.10*u+0.10*rough[g]
        shade[g]=shade[g]*(1-body)+light*body
        cover[g]=cover[g]+(1-cover[g])*body*0.8-0.10*np.exp(-((v+.05)/.12)**2)*np.clip(1.2-u,0,1)*a*cover[g]
    return np.clip(cover,0,1),np.clip(shade/np.maximum(1e-3,1),0,1)
if __name__=="__main__":
    dice=np.random.default_rng(3)
    c,s=fingers(dice)
    print(c.mean(),s.mean(),np.percentile(c,(1,10,50,90,99)))
    np.savez("C:/Users/enoke/AppData/Local/Temp/claude/s/579422097956/scratchpad/photo/vista/f.npz",c=c,s=s)
    Image.fromarray((np.hstack([c,s])*255).astype(np.uint8)).save("C:/Users/enoke/AppData/Local/Temp/claude/s/579422097956/scratchpad/photo/vista/f.png")
