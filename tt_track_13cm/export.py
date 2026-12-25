import pickle,math,os,trimesh,numpy as np
from check import *
def drop(m): m=m.copy(); m.apply_translation([-m.bounds.mean(0)[0],-m.bounds.mean(0)[1],-m.bounds[0][2]]); return m
def rot(m): m=m.copy(); m.apply_transform(RM(-math.pi/2,[1,0,0])); return m  # +y -> -z
def flip(m): m=m.copy(); m.apply_transform(RM(math.pi,[1,0,0])); return m
L=drop(M["link"])
def plate(m,nx,ny,px,py): return drop(trimesh.util.concatenate([m.copy().apply_translation([i*px,j*py,0]) for i in range(nx) for j in range(ny)]))
sp,idl,ro=[drop(rot(M[k])) for k in("sprocket","idler","roller")]
O={"0_test_gauge_x1":drop(M["gauge"]),"0_test_links_x3":plate(L,3,1,20,0),"1_track_links_24_PRINT_x2":plate(L,6,4,20,29),"2_sprocket_PRINT_x2":sp,"3_idler_PRINT_x2":idl,"4_roller_PRINT_x4":ro,"5_chassis_PRINT_x1":drop(flip(M["chassis"])),"6_pin_PRINT_x4":drop(M["pin"])}
os.makedirs("out/stl",exist_ok=True); os.makedirs("out/step",exist_ok=True)
[os.replace(f,"out/step/"+os.path.basename(f)) for f in __import__("glob").glob("out/*.step")]
for k,m in O.items(): m.export(f"out/stl/{k}.stl"); print(k,m.is_watertight,m.extents.round(1),round(m.volume/1000,1),"zmin",m.bounds[0][2])
pickle.dump((O,),open("o.pkl","wb"))
import vtk
from vtk.util.numpy_support import numpy_to_vtk
def actor(m,c,op=1):
    f=np.array(m.triangles).reshape(-1,3); p=vtk.vtkPoints(); p.SetData(numpy_to_vtk(f,deep=1))
    ca=vtk.vtkCellArray()
    ids=np.arange(len(f)).reshape(-1,3)
    for t in ids: ca.InsertNextCell(3,t.tolist())
    pd=vtk.vtkPolyData(); pd.SetPoints(p); pd.SetPolys(ca)
    mp=vtk.vtkPolyDataMapper(); mp.SetInputData(pd); a=vtk.vtkActor(); a.SetMapper(mp); a.GetProperty().SetColor(*c); a.GetProperty().SetInterpolationToFlat(); a.GetProperty().SetAmbient(.25); a.GetProperty().SetOpacity(op); return a
def shot(items,cam,name,scale,focus=None):
    r=vtk.vtkRenderer(); r.SetBackground(.96,.96,.95)
    for i in items: r.AddActor(actor(*i))
    c=r.GetActiveCamera(); c.SetParallelProjection(1); c.SetFocalPoint(0,0,0); c.SetPosition(*cam); c.SetViewUp(0,0,1); r.ResetCamera(); c.SetParallelScale(scale)
    if focus: c.SetFocalPoint(*focus); c.SetPosition(*[focus[i]+3*cam[i] for i in range(3)]); r.ResetCameraClippingRange()
    w=vtk.vtkRenderWindow(); w.SetOffScreenRendering(1); w.SetMultiSamples(8); w.SetSize(1200,800); w.AddRenderer(r); w.Render()
    f=vtk.vtkWindowToImageFilter(); f.SetInput(w); f.ReadFrontBufferOff(); o=vtk.vtkPNGWriter(); o.SetFileName(name); o.SetInputConnection(f.GetOutputPort()); o.Write()
pts=chain(); T=lambda m,t:m.copy().apply_transform(t)
mir=np.diag([1,-1,1,1.])
one=[];gray=(.23,.25,.28);org=(.95,.45,.1);tea=(.15,.55,.6)
tr=[(T(L0,place(pts[i],pts[(i+1)%23])),gray) for L0 in [M["link"]] for i in range(23)]
wh=[(T(M["sprocket"],TM([SX,0,0])@RM(math.radians(18),Y)),org),(T(M["idler"],TM([IX,0,0])),tea)]+[(T(M["roller"],TM([x,0,RZ])),tea) for x in RX]
mo=[(M["motor"],(.95,.8,.1))]
def both(l):
    out=list(l)
    for m,c in l:
        q=T(m,mir); out.append((q,c))
    return out
ch=[(M["chassis"],(.8,.82,.84))]
shot(both(tr+wh+mo)+ch,(120,-190,130),"a.png",72)
shot(both(wh+mo)+tr+ch,(-60,-230,110),"b.png",72)
shot([(O["1_track_links_24_PRINT_x2"],gray)],(60,-120,140),"c.png",62)
shot([(T(sp,TM([-40,0,0])),org),(idl,tea),(T(ro,TM([35,0,0])),tea),(T(O["0_test_gauge_x1"],TM([0,-45,0])),gray)],(30,-120,120),"d.png",50)
am=[(M["atom_motion"],(.95,.75,.2))]
assy=body("pochitron2_v7_assy",-41); btm=body("BODY_BTM5_BATT",0); btm.vertices[:,:2]*=1.005  # the drawing has the 5 mm plate; 13 mm here
shot(both(tr+wh+mo)+ch+am+[(assy,(.62,.68,.78)),(btm,(.35,.4,.5))],(170,-150,90),"assembly.png",122,(0,0,82))
shot(both(wh+mo)+ch+am,(-150,-110,-170),"chassis.png",75)
pn=[(T(M["pin"],TM([sx*MX,sy*MY,DECK-PIN_IN+.2])),org) for sx in(-1,1) for sy in(-1,1)]
shot(both(tr+wh+mo)+ch+am+pn,(150,-130,170),"deck.png",82)
from PIL import Image
im=Image.new("RGB",(2400,1600))
for i,k in enumerate("abcd"): im.paste(Image.open(k+".png"),((i%2)*1200,(i//2)*800))
im.save("sheet.png")
