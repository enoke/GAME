"""budget.py ROOT nthu|nycu...: triangles and size of a whole campus, near and far, and doors that open into another house"""
import sys, json, time, os
from pathlib import Path
ROOT=sys.argv[1]; sys.path.insert(0,ROOT); sys.stdout.reconfigure(encoding="utf-8")
import numpy as np
from shapely import Point
from worldgen.geo import LocalFrame, Grid
from worldgen.compose import terrain
from worldgen.landmarks import nthu, nycu
from worldgen.landmarks.nthu import kit as K
W=Path("C:/Users/enoke/AppData/Local/Temp/claude/s/579422097956/scratchpad/walls")
S=Path("C:/Users/enoke/Desktop/Program/GAME/data/scenes/清華大學與交通大學"); sc=json.loads((S/"scene.json").read_text("utf-8")); fr=LocalFrame(sc["lat"],sc["lon"]); g=Grid(sc["near"]["size"],sc["near"]["spacing"])
near=np.fromfile(S/"near.r32","<f4").reshape(g.size,g.size)
import collections
from worldgen import mesh
C=collections.Counter(); old=mesh.Mesh.add
def add(self,v,faces,surface,*a,**k):
    fr_=sys._getframe(1); n=[]
    while fr_ and len(n)<7:
        if "landmarks" in fr_.f_code.co_filename: n.append(fr_.f_code.co_name)
        fr_=fr_.f_back
    C[(surface,"<".join(n))]+=len(faces); return old(self,v,faces,surface,*a,**k)
mesh.Mesh.add=add
side, before = K._side_stairs, K._room_before
def turned(m, p, *a): r = side(m, p, *a); print("  steps to the side", m.open.name, m.open.key[:4], p.round(1), "free", r); return r
def seen(m, p, out, *a):
    r = before(m, p, out, *a)
    if r < 7 and not m.far and sys._getframe(1).f_code.co_name == "entrance": print("  near", m.open.name, m.open.key[:4], p.round(1), "free", round(r, 1))
    return r
K._side_stairs, K._room_before = turned, seen
def main():
    global near,at
    for name in sys.argv[2:]:
        mod={"nthu":nthu,"nycu":nycu}[name]; t=time.time()
        f=[q for q in json.loads((S/"features.json").read_text("utf-8")) if q["kind"]!="worldgen"]; mod.amend(f)  # doors and floors of the last build are found anew
        if hasattr(mod,"site"):
            near=terrain.level_sites(near.copy(),g,mod.site(fr,lambda x,y,n=near:terrain.sample(n,g,x,y),f))
        at=lambda x,y:terrain.sample(near,g,x,y)
        for far in (False,True):
            C.clear()
            m=(mod.build_far if far else mod.build)(fr,at,f); out=W/"s"/f"_{name}.glb"
            if not far: middle=np.mean(m.bounds(),0)
            m.write(out,ground=at,middle=middle,**({"coarse":True} if far else {})); size=out.stat().st_size/1e6; out.unlink()
            print(name,"far" if far else "near",m.triangles,"triangles",round(size or 0,1),"MB",round(time.time()-t),"s",len(m.houses),"houses",flush=True)
            if far: continue
            print('   parts:',C.most_common(60)); by=collections.Counter()
            for (q,w),x in C.items(): by[w.split('<')[-1] if w.count('<')<6 else w.split('<')[-2]]+=x
            print('   callers:',by.most_common(30)); C.clear()
            big=sorted(((h.triangles if hasattr(h,"triangles") else 0),h.name) for h in m.houses)[-8:]; print("  ",big)
            for h in m.houses:
                for d in h.doors:
                    if getattr(d,"roof",False): continue
                    p=np.asarray(d.place)[:2]; o=K.outward(d.heading); hit=[q.name for q in m.houses if q is not h for v in q.volumes if v.base<d.z+1.5 and v.base+v.storeys*v.sh>d.z+0.5 and v.shape.intersects(Point(*(p+o*1.2)).buffer(0.5))]
                    own=[1 for v in h.volumes if v.base<d.z+1.5 and v.base+v.storeys*v.sh>d.z+0.5 and v.shape.contains(Point(*(p+o*1.2)))]
                    if hit or own: print("   door into a wall:",h.name,np.round(p,1),round(d.heading),hit,"own" if own else "")
                    for q,(x,y) in (("倉庫 038f",(126.55,-478.42)),("實驗附樓 6d11",(725.27,-417.87))):
                        s=m.scene(np.array([[p[0],p[1]]]))[0] if name=="nthu" else m.scene(np.array([[p[0],p[1]]]))[0]
                        c=m.scene(np.array([h.volumes[0].shape.centroid.coords[0]]))[0]
                        if min(np.hypot(s[0]-x,s[1]-y),np.hypot(s[0]-x,s[1]+y))<25: print("   near",q,":",h.name,"scene",np.round(s,2),"heading",round(d.heading),"area",round(h.volumes[0].shape.area))
if __name__=="__main__": main()
