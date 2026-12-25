import cadquery as cq, math, numpy as np, trimesh
from shapely.geometry import Polygon
from shapely.ops import unary_union
from shapely import affinity
# ---- parameters (mm)
N=10; PE=12.6; PC=12.4; R=PE/(2*math.sin(math.pi/N)); AP=R*math.cos(math.pi/N)
T=5.0; W=26; PIN=2.0; LUGH=4.0; SEAT=AP-T/2
C=PE*6.5; SX=-41.0; IX=SX+C
YI=37.0; YT=52.0
def cylY(r,y0,y1,x=0,z=0): return cq.Workplane("XZ",origin=(x,y0,z)).circle(r).extrude(-(y1-y0))
def box(x0,x1,y0,y1,z0,z1): return cq.Workplane("XY").box(x1-x0,y1-y0,z1-z0,centered=False).translate((x0,y0,z0))
# ---- link: pins at x=0 and x=PC, z=0 ; lug toward +z
def link():
    A=[(-13,-9.2),(-4.2,4.2),(9.2,13)]; B=[(-8.8,-4.6),(4.6,8.8)]
    r=T/2; b=box(0,PC,-13,13,-r,r)
    for a,c in B: b=b.cut(cylY(r+.4,a-.4,c+.4)).cut(box(-1,0.01,a-.4,c+.4,-r,r))
    for a,c in A: b=b.cut(cylY(r+.4,a-.4,c+.4,PC)).cut(box(PC-.01,PC+1,a-.4,c+.4,-r,r))
    for a,c in A: b=b.union(cylY(r,a,c))
    for a,c in B: b=b.union(cylY(r,a,c,PC))
    m=PC/2
    lug=(cq.Workplane("XY",origin=(m,0,r-.01)).rect(6.4,7).workplane(offset=LUGH+.01).rect(2.4,3.6).loft())
    b=b.union(lug)
    b=b.cut(box(m-1.5,m+1.5,-14,14,-r-1,-r+1))
    b=b.cut(cylY(PIN/2,-14,14)).cut(cylY(PIN/2,-14,14,PC))
    return b
# ---- sprocket pocket = swept lug envelope
lug2=Polygon([(-3.2,SEAT+.6),(-3.2,SEAT),(-1.2,SEAT-LUGH),(1.2,SEAT-LUGH),(3.2,SEAT),(3.2,SEAT+.6)])
sw=[]
for f in np.linspace(0,36,37):
    sw+= [affinity.rotate(lug2,f,origin=(-PE/2,AP)),affinity.rotate(lug2,-f,origin=(PE/2,AP))]
env=unary_union([unary_union([a,b]) for a,b in zip(sw,sw)]).buffer(.3).simplify(.03)
env=Polygon(env.exterior)
rv=(SEAT-.1)/math.cos(math.pi/N)
def body(): return cq.Workplane("XZ",origin=(0,42,0)).polygon(N,2*rv).extrude(-20)
def sprocket(fit=(5.6,3.85)):
    b=body().union(cylY(6.5,37.6,42.1))
    for k in range(N):
        p=affinity.rotate(env,k*36,origin=(0,0))
        b=b.cut(cq.Workplane("XZ",origin=(0,YT-4,0)).polyline(list(p.exterior.coords)[:-1]).close().extrude(-8))
    dd=cylY(fit[0]/2,37,46).intersect(box(-5,5,37,46,-fit[1]/2,fit[1]/2))
    return b.cut(dd).cut(cylY(1.3,45,63)).cut(cylY(3.5,48,63))
def wheel(rad,hub0,nut_floor,nr):
    b=cylY(rad,42,62).union(cylY(4.6,hub0,42.1))
    d=LUGH+.6
    g=(cq.Workplane("XY").polyline([(rad+1,YT-2.3-d-1),(rad-d,YT-2.3),(rad-d,YT+2.3),(rad+1,YT+2.3+d+1)]).close().revolve(360,(0,0,0),(0,1,0)))
    return b.cut(g).cut(cylY(1.7,hub0-1,nut_floor-.3 if nut_floor<60 else 63)).cut(cylY(nr,nut_floor,63))
RR=9.0; RZ=-SEAT+RR; RX=(-10,10)
# ---- pochitron2 mount: vehicle x = body +Y (AtomS3 face = front), vehicle y = body -X
DECK=29.0; DECK_T=3.0     # octagon deck top = underside of BODY_BTM5_BATT; the body just sits on it
OCT=65+65-38.076          # octagon |x|+|y| limit (130 square, C38.076)
FLOOR=-15.0               # lower edge of the walls; open below, motors and Atom Motion go in from there
MX,MY=60.0,25.0           # body screw counterbores (+-25,+-60), 6.5 x 8, screw head fills the inner 3
PIN_D,PIN_H,PIN_IN=6.0,4.5,10.0   # locating pins: diameter, height above the deck, depth in the deck
# ---- M5 Atomic Motion Base (24 x 72 case, switch end at the rear)
AMX=-16.0; AMH=4.2; AMZ=22.0   # rear end of the case, peg height, case bottom (hangs upside down, Atom facing the ground)
def cylZ(r,z0,z1,x=0,y=0): return cq.Workplane("XY",origin=(x,y,z0)).circle(r).extrude(z1-z0)
def octa(z0,z1,inset=0): # the pochitron2 outline
    h=65-inset; k=OCT-inset*math.sqrt(2)-h
    return cq.Workplane("XY",origin=(0,0,z0)).polyline([(h,-k),(h,k),(k,h),(-k,h),(-h,k),(-h,-k),(-k,-h),(k,-h)]).close().extrude(z1-z0)
def chassis(): # printed upside down: the deck lies on the bed
    U=DECK-DECK_T
    b=octa(U,DECK)
    for x,c,l in [(0,46.95,24.1),(7,46.95,24.1),(14,46.95,24.1),(21,43.95,18.1),(28,43.95,18.1),(35,41.5,13.2)]:  # vents of BODY_BTM5_BATT
        for sx in ((1,-1) if x else (1,)):
            for sy in(-1,1): b=b.cut(cq.Workplane("XY",origin=(sx*x,sy*c,U-1)).slot2D(l,4,90).extrude(DECK_T+2))
    for s in(-1,1):
        w=box(-65,65,34,37,FLOOR,U+.01)
        w=w.cut(box(-57.8,2,33,35.5,-11.6,15))
        w=w.cut(cylY(4,33,38,SX)).cut(cylY(2.5,33,38,SX+11.2))
        for z in(-8.75,8.75): w=w.cut(cylY(1.6,33,38,SX+20.1,z))
        w=w.cut(box(37,43.5,33,38,-1.65,1.65)).cut(cylY(1.65,33,38,37)).cut(cylY(1.65,33,38,43.5))
        for x in RX:
            w=w.union(cylY(4.2,36.9,41,x,RZ))
            w=w.union(cq.Workplane("YZ",origin=(x-4.2,0,0)).polyline([(36.9,RZ),(41,RZ),(41,RZ+4.2),(36.9,RZ+8.3)]).close().extrude(8.4))  # 45 deg, no support
        for x in RX: w=w.cut(cylY(1.3,35.6 if x<2 else 34,42,x,RZ))
        if s<0: w=w.mirror("XZ")
        b=b.union(w)
    b=b.union(octa(FLOOR,U+.01).cut(octa(FLOOR-1,U+1,2.5)).cut(box(-54,54,-70,70,-20,U+1)).cut(box(-70,70,-26,26,-20,U+1)))  # corners
    for sx in(-1,1):
        X=sorted((sx*62.5,sx*65))
        b=b.union(box(*X,-35,35,FLOOR,FLOOR+4))               # cross bar
        for sy in(-1,1):
            b=b.union(box(*X,*sorted((sy*11,sy*30)),FLOOR,U+.01))
            b=b.union(box(*sorted((sx*55,sx*65)),sy*MY-5,sy*MY+5,DECK-PIN_IN-2,U+.01))
            b=b.cut(cylZ(PIN_D/2+.05,DECK-PIN_IN,DECK+1,sx*MX,sy*MY))
    b=b.cut(box(54,66,-8,8,U-1,DECK+1))                       # AtomS3 USB-C from below
    b=b.union(box(AMX+14,AMX+26,-12,12,AMZ,U+.01))            # Atom Motion seats
    for y in(-8,8): b=b.union(cylZ(2.3,AMZ-AMH,AMZ+.01,AMX+20,y))
    b=b.union(box(45,55,-12,12,AMZ,U+.01)).cut(box(48,52,-13,13,AMZ+1.8,U))  # cable tie tunnel
    return b.intersect(octa(-20,60))
def pin(): return cylZ(PIN_D/2,0,PIN_IN+PIN_H-.2).faces("<Z or >Z").chamfer(.8)
def gauge():
    b=cq.Workplane("XY").box(39,14,6,centered=(True,True,False))
    for i,(d,f) in enumerate([(5.5,3.75),(5.6,3.85),(5.75,4.0)]):
        x=(i-1)*13
        h=cq.Workplane("XY",origin=(x,0,-1)).circle(d/2).extrude(8).intersect(cq.Workplane("XY",origin=(x,0,-1)).rect(8,f).extrude(8))
        b=b.cut(h)
        for k in range(i+1): b=b.cut(cq.Workplane("XY",origin=(x-2.4+k*2.4,5.2,5)).circle(.7).extrude(2))
    return b
def motor():
    f=35.5; m=box(-11,26,f-18.7,f,-11.22,11.22).union(box(26,37.2,f-17.85,f-.85,-11,11))
    m=m.union(cylY(10,0,20).rotate((0,0,0),(0,0,1),-90).translate((34,f-9.35,0)).intersect(box(37,54,f-16.9,f-1.8,-10,10)))
    m=m.union(cylY(2.7,f-26.4,f+7.7).intersect(box(-3,3,0,60,-1.85,1.85))).union(cylY(2,f,f+1.92,11.2)).union(box(-16,-11,f-11.85,f-6.85,-1,1))
    return m.translate((SX,0,0))
def atom_motion(): # envelope: case, battery holder, Atom on top, switch
    z=0; x=AMX
    m=box(x,x+72,-12,12,z,z+10.4)
    for y in(-8,8): m=m.cut(cylZ(4.85/2,z-1,z+20,x+20,y))
    m=m.union(box(x+24.5,x+68,-9.2,9.2,z+10.3,z+20.7)).union(box(x,x+24,-12,12,z+10.3,z+24)).union(box(x-3.4,x+.1,-2,2,z+2.5,z+6.8))
    return m.rotate((0,0,0),(1,0,0),180).translate((0,0,AMZ))
if __name__=="__main__":
    P=dict(link=link(),sprocket=sprocket(),idler=wheel(SEAT-.1,40.2,58,5.2),roller=wheel(RR,41.4,61,3.6),chassis=chassis(),pin=pin(),gauge=gauge(),motor=motor(),atom_motion=atom_motion())
    def mesh(s):
        v,f=s.val().tessellate(.03,.15); return trimesh.Trimesh([p.toTuple() for p in v],f)
    import pickle,os; os.makedirs("out",exist_ok=True)
    M={k:mesh(s) for k,s in P.items()}
    for k,m in M.items(): print(k,"solids",P[k].solids().size(),"tight",m.is_watertight,m.extents.round(1),"cm3",round(m.volume/1000,1))
    pickle.dump((M,list(env.exterior.coords)),open("m.pkl","wb"))
    for k in P:
        if k not in("motor","atom_motion"): cq.exporters.export(P[k],f"out/{k}.step")
