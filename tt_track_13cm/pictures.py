# README とマニュアルの図を作る(build.py の後に実行): out/preview.png, deck.png, chassis.png, explode.png
# 左右の文字は、進む向き(+X)に向かって。+Y が左
import math,os,unicodedata,glob,numpy as np,trimesh,vtk
from vtk.util.numpy_support import numpy_to_vtk
from PIL import Image,ImageDraw,ImageFont
from check import *
from build import hardware,lego_pin
FONT=[f for f in glob.glob("/System/Library/Fonts/*.ttc") if "ヒラギノ角ゴシック W6" in unicodedata.normalize("NFC",f)][0]
GRAY,YEL,ORG,TEA,BLK,STEEL=(.8,.82,.84),(.95,.75,.2),(.95,.45,.1),(.15,.55,.6),(.23,.25,.28),(.5,.53,.57)
def mesh(s):
    v,f=s.val().tessellate(.05,.2) if hasattr(s,"val") else s.tessellate(.05,.2); return trimesh.Trimesh([p.toTuple() for p in v],f)
T=lambda m,t:m.copy().apply_transform(t)
mir=np.diag([1,-1,1,1.])
def actor(m,c,op=1):
    f=np.array(m.triangles).reshape(-1,3); p=vtk.vtkPoints(); p.SetData(numpy_to_vtk(f,deep=1)); ca=vtk.vtkCellArray()
    for i in range(0,len(f),3): ca.InsertNextCell(3,[i,i+1,i+2])
    pd=vtk.vtkPolyData(); pd.SetPoints(p); pd.SetPolys(ca); mp=vtk.vtkPolyDataMapper(); mp.SetInputData(pd); a=vtk.vtkActor(); a.SetMapper(mp)
    q=a.GetProperty(); q.SetColor(*c); q.SetInterpolationToFlat(); q.SetAmbient(.25); q.SetOpacity(op); return a
def shot(items,cam,name,scale,focus=(0,0,0),labels=(),size=(1600,1067),lines=()): # labels: (text, world point, x, y of the text in the picture)
    r=vtk.vtkRenderer(); r.SetBackground(1,1,1)
    for i in items: r.AddActor(actor(*i))
    c=r.GetActiveCamera(); c.SetParallelProjection(1); c.SetFocalPoint(*focus); c.SetPosition(*[focus[i]+3*cam[i] for i in range(3)]); c.SetViewUp(0,0,1); c.SetParallelScale(scale); r.ResetCameraClippingRange()
    w=vtk.vtkRenderWindow(); w.SetOffScreenRendering(1); w.SetMultiSamples(8); w.SetSize(*size); w.AddRenderer(r); w.Render()
    f=vtk.vtkWindowToImageFilter(); f.SetInput(w); f.ReadFrontBufferOff(); o=vtk.vtkPNGWriter(); o.SetFileName(name); o.SetInputConnection(f.GetOutputPort()); o.Write()
    def at(p):
        r.SetWorldPoint(*p,1); r.WorldToDisplay(); x,y,_=r.GetDisplayPoint(); return x,size[1]-y
    im=Image.open(name).convert("RGB"); d=ImageDraw.Draw(im); F=ImageFont.truetype(FONT,26)
    for a,b in lines: d.line([at(a),at(b)],fill=(170,170,170),width=2)
    for t,p,x,y in labels:
        px,py=at(p); b=d.multiline_textbbox((x,y),t,font=F,spacing=6); ex=min(max(px,b[0]),b[2]); ey=b[3]+4 if py>b[3] else b[1]-4 if py<b[1] else (b[1]+b[3])/2
        if b[1]<=py<=b[3]: ex=b[2]+6 if px>b[2] else b[0]-6
        d.line([ex,ey,px,py],fill=(200,40,30),width=3); d.ellipse([px-5,py-5,px+5,py+5],fill=(200,40,30)); d.multiline_text((x,y),t,font=F,fill=(30,30,30),spacing=6)
    im.save(name,optimize=True)
pts=chain(); n=len(pts)
both=lambda l:[(m,c) for m,c in l]+[(T(m,mir),c) for m,c in l]
HW={k:{nm:mesh(s) for nm,s in l} for k,l in hardware().items()}
belt=[(T(M["link"],place(pts[i],pts[(i+1)%n])),BLK) for i in range(n)]
spr=T(M["sprocket"],TM([SX,0,0])@RM(math.radians(18),Y)); idl=T(M["idler"],TM([IX,0,0])); rol=[T(M["roller"],TM([x,0,RZ])) for x in RX]
wh=[(spr,ORG),(idl,TEA)]+[(q,TEA) for q in rol]; mo=[(M["motor"],YEL)]; hw=[(m,STEEL) for g in HW.values() for m in g.values()]
ch=[(M["chassis"],GRAY)]; am=[(M["atom_motion"],YEL)]+[(mesh(lego_pin(y)),BLK) for y in(-8,8)]
pn=[(T(M["pin"],TM([sx*MX,sy*MY,DECK-PIN_IN+.2])),ORG) for sx in(-1,1) for sy in(-1,1)]
unit=both(belt+wh+mo+hw)+ch+am+pn
if __name__=="__main__":
    os.makedirs("out",exist_ok=True)
    assy=body("pochitron2_v7_assy",-41); btm=body("BODY_BTM5_BATT",0); btm.vertices[:,:2]*=1.005
    shot(unit+[(assy,(.62,.68,.78)),(btm,(.35,.4,.5))],(170,-150,90),"out/preview.png",126,(0,0,76),size=(1200,1200))
    shot(unit,(190,-150,95),"out/deck.png",68,(0,0,4),[("位置決めピン ×4(6_pin)",(MX,-MY,DECK+4.5),60,60),("台(pochitron2 を載せる面)",(0,0,DECK),620,40),("前",(65,0,20),1330,820),("AtomS3R の USB を通す穴",(59,0,DECK),1120,130)])
    shot(both(wh+mo+hw)+ch+am,(-60,-75,-190),"out/chassis.png",78,(0,0,0),[("Atom Motion",(AMX,0,0),60,60),("左のモーター → M2",(SX+30,25,0),60,930),("右のモーター → M1",(SX+30,-25,0),1200,930),("前",(65,0,0),1440,560)])
    # one side, pulled apart along the axles; the wall is the part of the chassis around it
    q=man(M["chassis"]).trim_by_plane((0,1,0),30).trim_by_plane((0,0,-1),-26.5).to_mesh(); wall=trimesh.Trimesh(q.vert_properties[:,:3],q.tri_verts)
    mv=lambda m,dy:T(m,TM([0,dy,0])); D,FW,RO=HW["Drive"],HW["Front_Wheel"],HW["Rollers"]
    it=[(wall,GRAY),(mv(M["motor"],-50),YEL),(mv(spr,50),ORG),(mv(D["M2x6_tapping_sprocket"],85),STEEL),(mv(idl,42),TEA),(mv(FW["M3x30_axle"],-45),STEEL),(mv(FW["M3nut_axle"],20),STEEL),(mv(FW["M3x6x0.5_washer_axle1"],-10),STEEL),(mv(FW["M3x6x0.5_washer_axle2"],10),STEEL),(mv(FW["M3locknut_axle"],62),STEEL)]
    it+=[(mv(m,-75),STEEL) for k,m in D.items() if "nut" in k]+[(mv(m,28),STEEL) for k,m in D.items() if "x25" in k]+[(mv(q,34),TEA) for q in rol]+[(mv(m,62),STEEL) for m in RO.values()]
    shot(it,(150,175,120),"out/explode.png",70,(0,38,0),[("TT モーター",(5,-16,8),60,40),("M3 ナット ×2",(SX+20.1,-60,8.75),60,200),("M3x30(前輪の軸)\n車体の内側から通す",(IX,-14,0),40,760),("M3 ナット",(IX,59.5,0),480,980),("ワッシャ M3x6x0.5\n(壁の内側と外側に1枚ずつ)",(IX,47.5,-1),60,880),
      ("車体の壁",(-40,37,17),1050,40),("M3x25 ×2(モーター)",(SX+20.1,68,8.75),1340,150),("スプロケット",(SX,112,10),1640,300),("M2x6 タッピング",(SX,133,0),1640,830),
      ("M3x25 ×2(転輪の軸)",(RX[0],126,RZ),1560,960),("転輪 ×2",(RX[1],95,RZ-6),1180,1080),("前輪",(IX,100,-10),680,1080),("M3 ナイロンナット",(IX,124,0),860,1020)],size=(1900,1150),lines=[((SX,-50,0),(SX,135,0)),((IX,-15,0),(IX,122,0))]+[((x,40,RZ),(x,123,RZ)) for x in RX])
