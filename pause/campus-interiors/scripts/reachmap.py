"""reachmap.py OUT.png key...: what can be reached on foot from the front door (green), other free ground (grey by height), barred (black), roads (yellow)."""
import sys; out,*keys=sys.argv[1:]; sys.argv=['reach.py','x']
from reach import *
from PIL import Image, ImageDraw
ims=[]
for c,e in houses:
    if not any(e['key'].startswith(k) for k in keys): continue
    d,p,o,z=next(iter(doors(e))); size=float(os.environ.get('SIZE', 70)); corner=np.floor((p-size/2)/STEP)*STEP; m,cell,h,solid,base=tile(corner,size); a,b,w=links(m,cell,h); n_=len(cell); g=coo_matrix((w,(a,b)),(n_,n_)).tocsr(); at=corner+(np.column_stack([cell//m,cell%m])+0.5)*STEP
    first=None
    for s_ in np.arange(0.5,3.0,0.25):
        r=np.hypot(*(at-p-o*s_).T)+2*np.abs(h-z)*(np.abs(h-z)>0.35); i=int(np.argmin(r))
        if r[i]<0.5: first=i; break
    im=np.zeros((m,m,3),np.uint8); v=np.clip((h-z+6)/12,0,1)*150+60; im[cell//m,cell%m]=np.stack([v,v,v],1)
    if first is not None:
        r=np.isfinite(dijkstra(g,directed=False,indices=first)); im[cell[r]//m,cell[r]%m]=np.stack([v[r]*0.3,v[r]*1.1,v[r]*0.3],1)
    img=Image.fromarray(im.transpose(1,0,2)[::-1]).resize((m*3,m*3),0); D=ImageDraw.Draw(img); T_=lambda q:[((x-corner[0])/STEP*3,(m-(y-corner[1])/STEP)*3) for x,y in q]
    for q in roads.query(shapely.box(*corner,*(corner+size))): D.line(T_(lines[q].coords),fill=(255,220,0) if wide[q] else (255,140,0),width=2)
    ax=np.array([[np.cos(e['turn']),np.sin(e['turn'])],[-np.sin(e['turn']),np.cos(e['turn'])]]); ring=np.array(e['outline'])@ax+np.array(e['at'][:2]); D.line(T_(ring),fill=(80,160,255),width=2); D.ellipse([T_([p])[0][0]-5,T_([p])[0][1]-5,T_([p])[0][0]+5,T_([p])[0][1]+5],fill=(255,0,0)); D.text((5,5),e['key'][:4],fill=(255,255,255)); ims.append(img)
W=ims[0].width; k=min(3,len(ims)); sheet=Image.new('RGB',(W*k,W*((len(ims)+k-1)//k)))
for i,im in enumerate(ims): sheet.paste(im,((i%k)*W,(i//k)*W))
sheet.thumbnail((1950,1950)); sheet.save(out)
