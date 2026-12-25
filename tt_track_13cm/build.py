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
DECK=26.0                 # underside of BODY_BTM5_BATT
MX,MY=60.0,25.0           # body M3 holes (+-25,+-60)
HEAD=5.0                  # post thickness under the shoulder: M3x25 = 5 + 8 (counterbore) + 5 (plate) + 7 (BODY_MID5 thread)
SPIG_D,SPIG_H=6.1,7.8     # spigot into the 6.5 x 8 counterbore
# ---- M5 Atomic Motion Base (24 x 72 case, switch end at the rear)
AMX=-16.0; AMH=4.2        # rear end of the case, peg height
def cylZ(r,z0,z1,x=0,y=0): return cq.Workplane("XY",origin=(x,y,z0)).circle(r).extrude(z1-z0)
def chassis():
    b=box(-65,65,-YI,YI,-15,-12)
    for s in(-1,1):
        w=box(-65,65,34,37,-12.01,14)
        w=w.cut(box(-57.8,2,33,35.5,-11.6,15))
        w=w.cut(cylY(4,33,38,SX)).cut(cylY(2.5,33,38,SX+11.2))
        for z in(-8.75,8.75): w=w.cut(cylY(1.6,33,38,SX+20.1,z))
        w=w.cut(box(37,43.5,33,38,-1.65,1.65)).cut(cylY(1.65,33,38,37)).cut(cylY(1.65,33,38,43.5))
        for x in RX:
            w=w.union(cylY(4.2,36.9,41,x,RZ)).union(box(x-4.2,x+4.2,36.9,41,-15,RZ))
        for x in RX: w=w.cut(cylY(1.3,35.6 if x<2 else 34,42,x,RZ))
        if s<0: w=w.mirror("XZ")
        b=b.union(w)
    for sx in(-1,1):
        b=b.union(box(*sorted((sx*62.5,sx*65)),-35,35,-13,-2))
        for sy in(-1,1):
            x,y=sx*MX,sy*MY
            b=b.union(box(*sorted((sx*55.5,sx*65)),y-4.75,y+4.75,-13,DECK))
            b=b.union(box(*sorted((sx*62.5,sx*65)),*sorted((sy*28,sy*37)),-13,DECK))
            b=b.union(cylZ(SPIG_D/2,DECK-.01,DECK+SPIG_H,x,y))
            b=b.cut(cylZ(3.25,-16,DECK-HEAD,x,y)).cut(cylZ(1.7,DECK-HEAD+.3,DECK+20,x,y))  # 0.3 skin for printing
    b=b.cut(box(-57.6,-50,-31,31,-2,2))                       # motor end tab
    for y in(-8,8): b=b.union(cylZ(2.3,-12.01,-12+AMH,AMX+20,y))  # pegs in the 4.85 holes
    b=b.cut(box(AMX-10,AMX+.5,-7,7,-16,-11))                  # power switch window
    for y in(-14.5,14.5): b=b.cut(box(48.4,51.6,y-1.5,y+1.5,-16,-11))  # cable tie
    return b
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
    z=-12; x=AMX
    m=box(x,x+72,-12,12,z,z+10.4)
    for y in(-8,8): m=m.cut(cylZ(4.85/2,z-1,z+20,x+20,y))
    return m.union(box(x+24.5,x+68,-9.2,9.2,z+10.3,z+20.7)).union(box(x,x+24,-12,12,z+10.3,z+24)).union(box(x-3.4,x+.1,-2,2,z+2.5,z+6.8))
if __name__=="__main__":
    P=dict(link=link(),sprocket=sprocket(),idler=wheel(SEAT-.1,40.2,58,5.2),roller=wheel(RR,41.4,61,3.6),chassis=chassis(),gauge=gauge(),motor=motor(),atom_motion=atom_motion())
    def mesh(s):
        v,f=s.val().tessellate(.03,.15); return trimesh.Trimesh([p.toTuple() for p in v],f)
    import pickle,os; os.makedirs("out",exist_ok=True)
    M={k:mesh(s) for k,s in P.items()}
    for k,m in M.items(): print(k,"solids",P[k].solids().size(),"tight",m.is_watertight,m.extents.round(1),"cm3",round(m.volume/1000,1))
    pickle.dump((M,list(env.exterior.coords)),open("m.pkl","wb"))
    for k in P:
        if k not in("motor","atom_motion"): cq.exporters.export(P[k],f"out/{k}.step")
