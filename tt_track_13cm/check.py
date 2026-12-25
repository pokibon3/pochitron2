import os,pickle,numpy as np,trimesh,math
from build import *
from trimesh.transformations import rotation_matrix as RM, translation_matrix as TM
import manifold3d as mf
M,_=pickle.load(open("m.pkl","rb"))
def man(m,T=np.eye(4)):
    m=m.copy();m.apply_transform(T);return mf.Manifold(mf.Mesh(np.array(m.vertices,np.float32),np.array(m.faces,np.uint32)))
def vol(a,b): return (a^b).volume()
Y=[0,1,0]
BODY=os.path.join(os.path.dirname(os.path.abspath(__file__)),"..","penplotter","stl","")
def body(name,z0): # body STL -> vehicle frame, z0 = height of the plate underside in the STL
    m=trimesh.load(BODY+name+".stl"); m.apply_transform(TM([0,0,DECK-z0])@RM(-math.pi/2,[0,0,1])); return m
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
    parts["atom"]=man(M["atom_motion"]); parts["btm"]=man(body("BODY_BTM5_BATT",0)); parts["mid"]=man(body("BODY_MID5",-13))
    mir=np.diag([1,-1,1,1.]); both=lambda m:m.copy().apply_transform(mir)
    parts["motorL"]=man(both(M["motor"]))
    parts["battery"]=man(trimesh.creation.box([99.4,63.5,15],transform=TM([-2.8,0,DECK+7.5])))
    hd=lambda r,z0,z1,x,y:man(trimesh.creation.cylinder(r,z1-z0,transform=TM([x,y,(z0+z1)/2])))
    P4=[(sx*MX,sy*MY) for sx in(-1,1) for sy in(-1,1)]
    parts["pins"]=sum([man(M["pin"],TM([x,y,DECK-PIN_IN+.2])) for x,y in P4],mf.Manifold())
    parts["body_screw_heads"]=sum([hd(2.75,DECK+5,DECK+8,sx*a,sy*c) for a,c in((60,25),(25,60)) for sx in(-1,1) for sy in(-1,1)],mf.Manifold())
    v,f=octa(-30,60).val().tessellate(.03,.15); oc=man(trimesh.Trimesh([p.toTuple() for p in v],f))
    print("outside the octagon mm3: chassis",round((parts["chassis"]-oc).volume(),3),"body plate",round((parts["btm"]-oc).volume(),3))
    # way in from below: 0.5 mm steps downwards, then the motor sideways onto the wall
    c=parts["chassis"]; dn=lambda m,dy:max(round(vol(c,man(m,TM([0,dy,-d]))),2) for d in np.arange(0,45,.5))
    print("insert from below: atom",dn(M["atom_motion"],0),"motor pulled in 9.3:",dn(M["motor"],-9.3),"motor sideways",max(round(vol(c,man(M["motor"],TM([0,-d,0]))),2) for d in np.arange(0,9.4,.1)))
    print("second motor vs seated one",max(round(vol(parts["motorL"],man(M["motor"],TM([0,-9.3,-d]))),2) for d in np.arange(0,45,.5)))
    parts["lego_pins"]=sum([hd(2.4,DECK-16,DECK,AMX+20,y) for y in(-8,8)],mf.Manifold())
    parts["dupont"]=sum([man(trimesh.creation.box([26,14,8],transform=TM([AMX+52,s*19,AMZ-6]))) for s in(-1,1)],mf.Manifold())
    parts["s3_usb_plug"]=man(trimesh.creation.box([7,12,29],transform=TM([59,0,14.5])))
    cv=M["chassis"].vertices; cv=cv[cv[:,2]<=12]; ex=np.hypot(cv[:,0]-np.clip(cv[:,0],SX,IX),np.minimum(cv[:,2],0)); wr=max(np.hypot(max(l.bounding_box()[3]-IX,0),0) for l in links)
    for nm,q in(("front",cv[:,0]>IX),("rear",cv[:,0]<SX)): print("chassis inside the track outline,",nm,"min mm",round(wr-ex[q].max(),2))
    parts["idler_screw"]=sum([man(trimesh.creation.cylinder(2.75,3,transform=TM([40.9,s*32.4,0])@RM(math.pi/2,[1,0,0]))) for s in(-1,1)],mf.Manifold())
    print("track top z",round(max(l.bounding_box()[5] for l in links),2),"deck underside z",DECK-DECK_T,"body underside z",DECK)
    k=list(parts)
    for i in range(len(k)):
        for j in range(i):
            if k[i][:5]==k[j][:5]=="idler":continue
            v=vol(parts[k[i]],parts[k[j]])
            if v>.01: print("HIT",k[i],k[j],round(v,2))
        v=[round(vol(parts[k[i]],l),2) for l in links]
        if max(v)>.01: print("HIT links",k[i],v)
    print("chassis bbox",np.round(M["chassis"].bounds,1).tolist()); allm=sum(links,mf.Manifold())+sum([parts[q] for q in("chassis","sprocket","idler","roller0","roller1")],mf.Manifold()); print("bbox half",np.round(allm.bounding_box(),1))
