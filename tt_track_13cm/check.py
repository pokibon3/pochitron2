import pickle,numpy as np,trimesh,math
from build import *
from trimesh.transformations import rotation_matrix as RM, translation_matrix as TM
import manifold3d as mf
M,_=pickle.load(open("m.pkl","rb"))
def man(m,T=np.eye(4)):
    m=m.copy();m.apply_transform(T);return mf.Manifold(mf.Mesh(np.array(m.vertices,np.float32),np.array(m.faces,np.uint32)))
def vol(a,b): return (a^b).volume()
Y=[0,1,0]
def place(p,q): # link pins p->q (x,z), lug side = left normal choice: lug toward inside(right of travel)
    d=np.array(q)-p; a=math.atan2(d[1],d[0]); mid=(np.array(p)+q)/2
    T=np.eye(4); c,s=math.cos(a),math.sin(a)
    T[:3,:3]=[[c,0,-s],[0,1,0],[s,0,c]]
    T[:3,3]=[mid[0]-PC/2*c,YT,mid[1]-PC/2*s]; return T
def chain():
    sp=[(SX+R*math.cos(math.radians(a)),R*math.sin(math.radians(a))) for a in (90,126,162,198,234,270)]
    ip=[(IX+R*math.cos(math.radians(a)),R*math.sin(math.radians(a))) for a in (-108,-72,-36,0,36,72,108)]
    pts=[]
    def line(a,b,n): return [tuple(np.array(a)+(np.array(b)-a)*i/n) for i in range(1,n)]
    pts=sp+line(sp[-1],ip[0],6)+ip+line(ip[-1],sp[0],6)
    return pts
if __name__=="__main__":
    L=M["link"]
    a=man(L)
    print("hinge fold(+ = around wheel):",{f:round(vol(a,man(L,TM([PC+.0,0,0])@RM(math.radians(-s),Y))),2) for f,s in [(f,-f) for f in(-20,0,20,36,45,60)]})
    S=M["sprocket"]; sp=man(S)
    seat=lambda T0:T0@TM([-PC/2,YT,AP])
    print("seated link vs sprocket vol",round(vol(sp,man(L,seat(np.eye(4)))),3))
    out=[]
    for f in range(0,40,4):
        for sg in(-1,1):
            piv=[-sg*PE/2,0,AP]
            out.append(round(vol(sp,man(L,seat(RM(math.radians(-sg*f),Y,piv)))),2))
    print("engage sweep",out)
    print("backlash deg:vol",{d:round(vol(sp,man(L,seat(RM(math.radians(d),Y)))),2) for d in(.5,1,2,3,4,6,10,18)})
    pts=chain(); n=len(pts); print("links",n,"gap err",[round(math.dist(pts[i],pts[(i+1)%n]),2) for i in range(n)])
    links=[man(L,place(pts[i],pts[(i+1)%n])) for i in range(n)]
    parts={"chassis":man(M["chassis"]),"motor":man(M["motor"]),"sprocket":man(S,TM([SX,0,0])@RM(math.radians(18),Y)),"idler":man(M["idler"],TM([IX,0,0]))}
    for i,x in enumerate(RX): parts[f"roller{i}"]=man(M["roller"],TM([x,0,RZ]))
    parts["idler_max"]=man(M["idler"],TM([43.5,0,0])); parts["idler_min"]=man(M["idler"],TM([37,0,0]))
    # screws
    parts["mscrew"]=sum([man(trimesh.creation.cylinder(1.45,25,transform=TM([SX+20.1,24.5,z])@RM(math.pi/2,[1,0,0]))) + man(trimesh.creation.cylinder(2.75,3,transform=TM([SX+20.1,38.5,z])@RM(math.pi/2,[1,0,0]))) for z in(-8.75,8.75)],mf.Manifold())
    parts["rscrew"]=sum([man(trimesh.creation.cylinder(1.25,25,transform=TM([x,48.5,RZ])@RM(math.pi/2,[1,0,0]))) for x in RX],mf.Manifold())
    k=list(parts)
    for i in range(len(k)):
        for j in range(i):
            if k[i][:5]==k[j][:5]=="idler":continue
            v=vol(parts[k[i]],parts[k[j]])
            if v>.01: print("HIT",k[i],k[j],round(v,2))
        v=[round(vol(parts[k[i]],l),2) for l in links]
        if max(v)>.01: print("HIT links",k[i],v)
    allm=sum(links,mf.Manifold())+sum(parts.values(),mf.Manifold()); print("bbox half",np.round(allm.bounding_box(),1))
