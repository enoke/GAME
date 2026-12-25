import sys; sys.argv=["x"]; exec(open("C:/Users/enoke/AppData/Local/Temp/claude/s/579422097956/scratchpad/photo/vista/shard.py",encoding="utf8").read().split('if __name__')[0])
E,L,F=(-93,1.7,190),(-40,8,60),50
e,_=ray(E,L,F,960,540); t=np.array([L[0],ground(np.array(L[0]),np.array(L[2]))+L[1],L[2]],float); f=t-e; f/=np.linalg.norm(f); R=np.cross(f,[0,1,0]); R/=np.linalg.norm(R); U=np.cross(R,f); k=np.tan(np.radians(F/2))
def proj(v):
    d=v-e; z=d@f; return np.column_stack([960+d@R/z/k*540, 540-d@U/z/k*540, z])
fv=np.frombuffer(s["fall.vertex"],"<f4").reshape(-1,3).astype(float); p=proj(fv); print("fall px",p[:,0].min(),p[:,0].max(),p[:,1].min(),p[:,1].max(), "world",fv.min(0),fv.max(0))
wv=np.frombuffer(s["water.vertex"],"<f4").reshape(-1,3).astype(float); q=proj(wv); m=(q[:,2]>0)&(q[:,0]>740)&(q[:,0]<860)&(q[:,1]>555)&(q[:,1]<604)&(q[:,2]<400)
fo=np.frombuffer(s["water.foam"],"<f4").reshape(-1,2)
o=np.argsort(q[m][:,1]); print(m.sum()); 
for a,b,c in list(zip(wv[m][o],q[m][o],fo[m][o]))[:25]: print(a.round(2),b.round(1),"ground",round(float(ground(a[0],a[2])),2),"foam",c[0].round(2))
print("heights at the foot, metres; x -60..-30, z 6..26"); 
for z in range(4,30,2): print(z,[round(float(ground(np.array(float(x)),np.array(float(z)))),1) for x in range(-60,-26,2)])
