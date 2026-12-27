# 組立済みの STEP を作る(build.py の後に実行): out/track_assembly.step
# 階層: track_unit > Body / Atom_Motion / Track_R, Track_L > Drive, Front_Wheel, Rollers, Belt
import os
from check import *
def loc(p,q):
    m=place(p,q); return cq.Location(cq.Plane(origin=tuple(m[:3,3]),xDir=tuple(m[:3,0]),normal=tuple(m[:3,2])))
GRAY,YEL,ORG,TEA,BLK=[cq.Color(*c) for c in((.8,.82,.84),(.95,.75,.2),(.95,.45,.1),(.15,.55,.6),(.23,.25,.28))]
top=cq.Assembly(name="track_unit")
b=cq.Assembly(name="Body"); b.add(chassis(),name="chassis",color=GRAY)
for i,(sx,sy) in enumerate([(-1,-1),(-1,1),(1,-1),(1,1)]): b.add(pin(),name=f"pin{i+1}",loc=cq.Location(cq.Vector(sx*MX,sy*MY,DECK-PIN_IN+.2)),color=ORG)
top.add(b)
m=cq.Assembly(name="Atom_Motion"); m.add(atom_motion(),name="motion_base",color=YEL)
for i,y in enumerate((-8,8)): m.add(lego_pin(y),name=f"lego_pin{i+1}",color=BLK)
top.add(m)
pts=chain(); n=len(pts); L=link()
at=lambda x,z:cq.Location(cq.Vector(x,0,z))
groups={"Drive":[("sprocket",sprocket(),cq.Location(cq.Vector(SX,0,0),cq.Vector(0,1,0),18),ORG),("motor",motor(),at(0,0),YEL)],
 "Front_Wheel":[("idler",wheel(SEAT-.1,40.2,NUTF,5.2,"idler"),at(IX,0),TEA)],
 "Rollers":[(f"roller{i+1}",wheel(RR,41.4,61,3.6),at(x,RZ),TEA) for i,x in enumerate(RX)],
 "Belt":[(f"link{i+1:02d}",L,loc(pts[i],pts[(i+1)%n]),BLK) for i in range(n)]}
STEEL=cq.Color(.62,.64,.67)
for g,l in hardware().items(): groups[g]+=[(nm,s,at(0,0),STEEL) for nm,s in l]
for side in "RL":
    t=cq.Assembly(name="Track_"+side)
    for g,items in groups.items():
        a=cq.Assembly(name=f"{g}_{side}")
        for nm,s,l,c in items:
            v=s.val().moved(l); a.add(v if side=="R" else v.mirror("XZ"),name=f"{nm}_{side}",color=c)
        t.add(a)
    top.add(t)
os.makedirs("out",exist_ok=True); top.export("out/track_assembly.step")
r=cq.importers.importStep("out/track_assembly.step"); bb=cq.Compound.makeCompound(r.vals()).BoundingBox()
print("solids",r.solids().size(),"bbox",[round(x,1) for x in(bb.xmin,bb.xmax,bb.ymin,bb.ymax,bb.zmin,bb.zmax)])
