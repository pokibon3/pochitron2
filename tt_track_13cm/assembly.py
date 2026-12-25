# 組立済みの STEP を作る(build.py の後に実行): out/track_assembly.step
import os
from check import *
def loc(p,q):
    m=place(p,q); return cq.Location(cq.Plane(origin=tuple(m[:3,3]),xDir=tuple(m[:3,0]),normal=tuple(m[:3,2])))
C=lambda r,g,b:cq.Color(r,g,b)
a=cq.Assembly(name="tt_track_13cm")
a.add(chassis(),name="chassis",color=C(.8,.82,.84)); [a.add(pin(),name=f"pin{i}",loc=cq.Location(cq.Vector(sx*MX,sy*MY,DECK-PIN_IN+.2)),color=C(.95,.45,.1)) for i,(sx,sy) in enumerate([(-1,-1),(-1,1),(1,-1),(1,1)])]
a.add(atom_motion(),name="atom_motion",color=C(.95,.75,.2))
pts=chain(); n=len(pts)
rx=lambda x,z:cq.Location(cq.Vector(x,0,z))
turn=cq.Location(cq.Vector(SX,0,0),cq.Vector(0,1,0),18)
one=[("sprocket",sprocket(),turn,C(.95,.45,.1)),("idler",wheel(SEAT-.1,40.2,58,5.2,"idler"),rx(IX,0),C(.15,.55,.6)),("motor",motor(),rx(0,0),C(.95,.8,.1))]
one+=[(f"roller{i}",wheel(RR,41.4,61,3.6),rx(x,RZ),C(.15,.55,.6)) for i,x in enumerate(RX)]
L=link(); one+=[(f"link{i:02d}",L,loc(pts[i],pts[(i+1)%n]),C(.23,.25,.28)) for i in range(n)]
for nm,s,l,c in one:
    v=s.val().moved(l); a.add(v,name=nm+"_R",color=c); a.add(v.mirror("XZ"),name=nm+"_L",color=c)
os.makedirs("out",exist_ok=True); a.export("out/track_assembly.step")
r=cq.importers.importStep("out/track_assembly.step"); b=cq.Compound.makeCompound(r.vals()).BoundingBox()
print("solids",r.solids().size(),"bbox",[round(x,1) for x in(b.xmin,b.xmax,b.ymin,b.ymax,b.zmin,b.zmax)])
