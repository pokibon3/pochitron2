import json, math

import math
class V(list):
    def __add__(s,o): return V(a+b for a,b in zip(s,o))
    def __radd__(s,o): return V(a+b for a,b in zip(o,s))
    def __sub__(s,o): return V(a-b for a,b in zip(s,o))
    def __rsub__(s,o): return V(b-a for a,b in zip(s,o))
    def __mul__(s,k): return V(a*k for a in s)
    __rmul__=__mul__
    def __truediv__(s,k): return V(a/k for a in s)
    def __neg__(s): return V(-a for a in s)
    def __getitem__(s,i):
        r=list.__getitem__(s,i); return V(r) if isinstance(i,slice) else r
    def round(s,n): return V(round(a,n) for a in s)
    def tolist(s): return list(s)
class _np:
    @staticmethod
    def array(x,dtype=None): return V(float(a) for a in x)
    asarray=array
    class linalg:
        @staticmethod
        def norm(v): return math.sqrt(sum(a*a for a in v))
    @staticmethod
    def cross(a,b): return V([a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]])
    @staticmethod
    def dot(a,b): return sum(x*y for x,y in zip(a,b))
np=_np

ZL, ZU = 21.0, 28.0
TH, W = 1.0, 3.0
RS = 5.0 + TH/2        # smooth idler centerline radius (Pulley 5/6mm, OD12)
RG = 3.565 + TH/2      # GT2 12T, band on tooth tips
Z = np.array([0,0,1.0])
def unit(v): v=np.asarray(v,float); return v/np.linalg.norm(v)
def ang(v): return math.atan2(v[1],v[0])
def tangent(c1,r1,s1,c2,r2,s2):
    D=np.array(c2[:2])-np.array(c1[:2]); L=np.linalg.norm(D); a=ang(D)
    b=a-math.asin((s2*r2-s1*r1)/L); d=np.array([math.cos(b),math.sin(b)]); nL=np.array([-d[1],d[0]])
    p1=np.array(c1[:2])-s1*r1*nL; p2=np.array(c2[:2])-s2*r2*nL
    return p1,p2,d
# planar pulleys (right half)
RE = RS
E=((50,15.5),RE,1,ZU); U=((10,0.5),RS,1,ZU)
I=((26,-12),RS,-1,ZL); M=((36,-36),RG,1,ZL); F=((21,50),RS,1,ZL); C=((10,0.5),RS,-1,ZL)
# tilted Y_END right
a=unit([0.5,0,math.sqrt(3)/2]); O=np.array([7.013322,-48,20.562975-0.0721687836+0.8620795]); P=O+4.5*a
u=unit([math.sqrt(3)/2,0,-0.5]); v=np.array([0,1.0,0])
Qf=lambda t: P+RS*(math.cos(t)*u+math.sin(t)*v)
Tf=lambda t: unit(-math.sin(t)*u+math.cos(t)*v)
t_in=math.pi; q_in=Qf(t_in)
t=2*math.pi-0.35
for _ in range(50):
    q=Qf(t); _,pm,d=tangent((q[0],q[1]),0,1,I[0],I[1],I[2])
    t=math.atan2(-d[0]/(math.sqrt(3)/2), d[1]);  t = t+2*math.pi if t<0 else t
t_out=t; q_out=Qf(t_out); _,pI_in,dYI=tangent((q_out[0],q_out[1]),0,1,I[0],I[1],I[2])
# segments in plane
A=np.array([12.0,15.5+RE])
pE_in=np.array([E[0][0], E[0][1]+RE]); dAE=np.array([1.0,0])
pE_out,pU_in,dEU=tangent(E[0],E[1],-1,U[0],U[1],1)
# U -> Y_END inlet point (r=0)
pU_out,_,dUY=tangent(U[0],U[1],1,(q_in[0],q_in[1]),0,1)
pI_out,pM_in,dIM=tangent(I[0],I[1],I[2],M[0],M[1],M[2])
pM_out,pF_in,dMF=tangent(M[0],M[1],M[2],F[0],F[1],F[2])
pF_out,pC_in,dFC=tangent(F[0],F[1],1,C[0],C[1],-1)
pC_out=np.array([C[0][0],C[0][1]-RS]); dCX=np.array([-1.0,0]); pMid=np.array([0.0,C[0][1]-RS])
P3=lambda p,z: np.array([p[0],p[1],z])
cmds=[{"command":"new_design","params":{"name":"Belt_GT2_3mm"}}]
k=[0]
def sk(p,n,w,T):
    """cross-section sketch at p: x=n (thickness), y=w (width); normal ~ T"""
    k[0]+=1; name=f"S{k[0]}"
    n=unit(n); y=unit(np.cross(T,n))
    cmds.append({"command":"sketch.create","params":{"plane":{"origin":[float(c) for c in p],"x_dir":[float(c) for c in n],"y_dir":[float(c) for c in y]},"name":name}})
    cmds.append({"command":"sketch.rectangle.two_point","params":{"p0":[-TH/2,-W/2],"p1":[TH/2,W/2]}})
    cmds.append({"command":"sketch.finish","params":{}})
    return name
bodies=[]
def seg(name,p1,n1,T1,p2,n2,T2):
    s1=sk(p1,n1,T1,T1); s2=sk(p2,n2,T2,T2)
    cmds.append({"command":"solid.loft","params":{"sections":[{"sketch":s1},{"sketch":s2}],"name":name,"body_name":name}}); bodies.append(name)
def arc(name,c,axis,p,T,angle):
    n=unit(p-c - np.dot(p-c,axis)*axis)
    s=sk(p,n,T,T)
    cmds.append({"command":"solid.revolve","params":{"sketch":s,"axis":{"origin":[float(x) for x in c],"dir":[float(x) for x in axis]},"angle":f"{math.degrees(angle):.10f} deg","name":name,"body_name":name}}); bodies.append(name)
def ccw(d1,d2): x=(ang(d2)-ang(d1))%(2*math.pi); return x
def cw(d1,d2): return (ang(d1)-ang(d2))%(2*math.pi)
T3=lambda d: np.array([d[0],d[1],0.0])
cE=P3(E[0],ZU); cU=P3(U[0],ZU); cM=P3(M[0],ZL); cI=P3(I[0],ZL); cF=P3(F[0],ZL); cC=P3(C[0],ZL)
rad=lambda c,p: P3(p,c[2])-c
# Belt_Clip (on X carriage, rotated 180 deg, ridge at x=0; placed y+0.4 so the
# real belt leaves it parallel to the X rail). Inside the clip the belt is
# modelled with real GT2 size (backing 0.63, tooth 0.75 tall, total 1.38,
# pitch 2 on the pitch line 0.254 inside the backing face), teeth drawn as
# triangles (base 1.0, apex 0.75 out): back on the centre wall (x=2.42) from the
# clip mouth, teeth in the zigzag valleys, then around the clip boss with the
# tooth tips 0.02 off it, toothed until the clip exit (x=9), where the back is
# at y=20.5 like Belt_A_E.
CLIP_Y = 0.4                                   # Belt_Clip shift in +y
CLIP_ARC_C = np.array([9.0, 27.0 + CLIP_Y]); CLIP_R = 5.5 + TH/2
pClip_out = np.array([9.0, 21.0])              # A: Belt_A_E start
GT_BK, GT_TH, GT_HW, GT_PLD = 0.63, 0.75, 0.5, 0.254
def clip_piece():
    cx,cy=CLIP_ARC_C; zb=ZU-W/2; xb=2.42; yt=cy+8.0
    Rb=5.5+0.02+GT_BK+GT_TH; Ri=Rb-GT_BK
    yb=cy-math.sqrt(Rb**2-(cx-xb)**2); yi=cy-math.sqrt(Ri**2-(cx-xb-GT_BK)**2)
    k[0]+=1; name=f"S{k[0]}"
    cmds.append({"command":"sketch.create","params":{"plane":{"origin":[0,0,zb],"x_dir":[1,0,0],"y_dir":[0,1,0]},"name":name}})
    cmds.append({"command":"sketch.line","params":{"points":[[xb+GT_BK,yt],[xb,yt],[xb,yb]]}})
    cmds.append({"command":"sketch.arc.center_point","params":{"center":[cx,cy],"start":[xb,yb],"end":[cx,cy-Rb]}})
    cmds.append({"command":"sketch.line","params":{"points":[[cx,cy-Rb],[cx,cy-Ri]]}})
    cmds.append({"command":"sketch.arc.center_point","params":{"center":[cx,cy],"start":[xb+GT_BK,yi],"end":[cx,cy-Ri]}})
    cmds.append({"command":"sketch.line","params":{"points":[[xb+GT_BK,yi],[xb+GT_BK,yt]]}})
    cmds.append({"command":"sketch.finish","params":{}})
    cmds.append({"command":"solid.extrude","params":{"sketch":name,"distance":W,"operation":"new","name":"Belt_Clip_GT2","body_name":"Belt_Clip_GT2"}})
    k[0]+=1; tn=f"S{k[0]}"
    cmds.append({"command":"sketch.create","params":{"plane":{"origin":[0,0,zb],"x_dir":[1,0,0],"y_dir":[0,1,0]},"name":tn}})
    hw=GT_HW*(1+0.1/GT_TH)                     # base sunk 0.1 into the backing
    tris=[]; xf=xb+GT_BK
    roots=[cy-1+2*j for j in range(5)]         # zigzag valleys
    for y in roots:
        tris.append([[xf-0.1,y-hw],[xf-0.1,y+hw],[xf+GT_TH,y]])
    Rp=Rb-(GT_BK-GT_PLD); a1=math.atan2(yb-cy,xb-cx)%(2*math.pi)
    sarc=2-(roots[0]-yb)
    while a1+sarc/Rp < 1.5*math.pi:
        th=a1+sarc/Rp; er=[math.cos(th),math.sin(th)]; et=[-er[1],er[0]]
        P=lambda r,t: [cx+r*er[0]+t*et[0], cy+r*er[1]+t*et[1]]
        tris.append([P(Ri+0.1,-hw),P(Ri+0.1,hw),P(Ri-GT_TH,0.0)]); sarc+=2
    for t in tris:
        cmds.append({"command":"sketch.line","params":{"points":t,"closed":True}})
    cmds.append({"command":"sketch.finish","params":{}})
    cmds.append({"command":"solid.extrude","params":{"sketch":tn,"distance":W,"operation":"join","targets":["Belt_Clip_GT2"],"name":"Belt_Clip_GT2 teeth"}})
    bodies.append("Belt_Clip_GT2")
    print("yb",round(yb,3),"exit back y",round(cy-Rb,3),"teeth",len(tris))
clip_piece()
# clip -> E
seg("Belt_A_E",P3(pClip_out,ZU),[0,1,0],T3(dAE),P3(pE_in,ZU),rad(cE,pE_in),T3(dAE))
arc("Belt_E_wrap",cE,-Z,P3(pE_in,ZU),T3(dAE),cw(dAE,dEU))
seg("Belt_E_U",P3(pE_out,ZU),rad(cE,pE_out),T3(dEU),P3(pU_in,ZU),rad(cU,pU_in),T3(dEU))
arc("Belt_U_wrap",cU,Z,P3(pU_in,ZU),T3(dEU),ccw(dEU,dUY))
seg("Belt_U_YEND",P3(pU_out,ZU),rad(cU,pU_out),T3(dUY),q_in,q_in-P,Tf(t_in))
arc("Belt_YEND_wrap",P,a,q_in,Tf(t_in),t_out-t_in)
seg("Belt_YEND_I",q_out,q_out-P,Tf(t_out),P3(pI_in,ZL),rad(cI,pI_in),T3(dYI))
arc("Belt_I_wrap",cI,-Z,P3(pI_in,ZL),T3(dYI),cw(dYI,dIM))
seg("Belt_I_M",P3(pI_out,ZL),rad(cI,pI_out),T3(dIM),P3(pM_in,ZL),rad(cM,pM_in),T3(dIM))
arc("Belt_M_wrap",cM,Z,P3(pM_in,ZL),T3(dIM),ccw(dIM,dMF))
# GT2 teeth only where the belt wraps the motor pulley: pulley grooves are
# R0.555 circles on R3.36 at world angles 15+30k deg (both pulleys). Each belt
# tooth is a triangle (base half-width 0.45 at R3.7 inside the band, apex at
# R2.9) that stays inside the groove (>=0.06 clear), joined to the wrap band.
aM0=ang(np.array(pM_in)-np.array(M[0])); aM1=aM0+ccw(dIM,dMF)
for kk in range(-24,24):
    at=math.radians(15+30*kk)
    if aM0+math.radians(10) <= at <= aM1-math.radians(10):
        k[0]+=1; sn=f"S{k[0]}"
        er=[math.cos(at),math.sin(at)]; et=[-er[1],er[0]]
        P=lambda r,t: [M[0][0]+r*er[0]+t*et[0], M[0][1]+r*er[1]+t*et[1]]
        cmds.append({"command":"sketch.create","params":{"plane":{"origin":[0,0,ZL-W/2],"x_dir":[1,0,0],"y_dir":[0,1,0]},"name":sn}})
        cmds.append({"command":"sketch.line","params":{"points":[P(3.7,-0.45),P(3.7,0.45),P(2.9,0.0)],"closed":True}})
        cmds.append({"command":"sketch.finish","params":{}})
        cmds.append({"command":"solid.extrude","params":{"sketch":sn,"distance":W,"operation":"join","targets":["Belt_M_wrap"],"name":f"M tooth {kk}"}})
seg("Belt_M_F",P3(pM_out,ZL),rad(cM,pM_out),T3(dMF),P3(pF_in,ZL),rad(cF,pF_in),T3(dMF))
arc("Belt_F_wrap",cF,Z,P3(pF_in,ZL),T3(dMF),ccw(dMF,dFC))
seg("Belt_F_C",P3(pF_out,ZL),rad(cF,pF_out),T3(dFC),P3(pC_in,ZL),rad(cC,pC_in),T3(dFC))
arc("Belt_C_wrap",cC,-Z,P3(pC_in,ZL),T3(dFC),cw(dFC,dCX))
seg("Belt_C_mid",P3(pC_out,ZL),rad(cC,pC_out),T3(dCX),P3(pMid,ZL),[0,-1,0],T3(dCX))
cmds.append({"command":"solid.mirror","params":{"bodies":bodies,"plane":"YZ","name":"Mirror left half"}})
cmds.append({"command":"measure","params":{"summary":True}})
cmds.append({"command":"save","params":{"path":"/Users/ooe/3dp/pochitron2/v6/parts_sc/Belt_GT2_3mm.sc"}})
json.dump(cmds,open("/Users/ooe/3dp/pochitron2/v6/_tmp_belt.json","w"))
print(dict(I=math.degrees(cw(dYI,dIM)),M=math.degrees(ccw(dIM,dMF)),F=math.degrees(ccw(dMF,dFC)),C=math.degrees(cw(dFC,dCX)),Y=math.degrees(t_out-t_in),E=math.degrees(cw(dAE,dEU)),U=math.degrees(ccw(dEU,dUY))),len(cmds))
0 and print("q_in",[round(x,4) for x in q_in],"pU_out",pU_out,"q_out",[round(x,4) for x in q_out])
