# ヒンジ蓋のケース(pochitron2_case_snap.sc)の STL で、開閉・固定爪・本体との干渉と、開けたときの倒れやすさを調べる
import trimesh,numpy as np,manifold3d as mf
from pathlib import Path
R=Path(__file__).resolve().parent; L=lambda n:trimesh.load(R/f"out_snap/{n}.stl")
man=lambda m:mf.Manifold(mf.Mesh(np.array(m.vertices,np.float32),np.array(m.faces,np.uint32)))
P={n:man(L(n)) for n in("box","lid")}
print({n:(str(p.status()).split('.')[-1],round(p.volume()/1000,1),len(p.decompose())) for n,p in P.items()})
HY,HZ=-67.4,93.427
rot=lambda p,y,z,d:p.translate((0,-y,-z)).rotate((d,0,0)).translate((0,y,z))
V=lambda a,b:round((a^b).volume(),2)
print("closed: box-lid",V(P["box"],P["lid"]))
def where(d):   # 前の爪と、それ以外の当たりを分ける
    f=o=0; at=[]
    for c in (rot(P["lid"],HY,HZ,d)^P["box"]).decompose():
        b=c.bounding_box()
        if b[1]>60: f+=c.volume()
        else:
            o+=c.volume()
            if c.volume()>.05: at.append(np.array(b).round(1).tolist())
    return d,round(f,2),round(o,2),at[:2]
print("opening: deg, claw overlap, other overlap")
for d in(.1,.2,.3,.5,.7,1,1.3,1.6,2,3,5,8,12,20,30,45,60,75,90,95,97,99,102): print("  ",*where(d))
# 爪が外れるまでに、蓋の前壁が外へたわむ量: 蓋だけ外へずらして当たりがなくなる量
for d in(.3,.5,.7,1,1.3): 
    l=rot(P["lid"],HY,HZ,d); k=next((x for x in np.arange(0,2.2,.05) if (l.translate((0,x,0)).trim_by_plane((0,1,0),60)^P["box"]).volume()<.02),None); print("  at",d,"deg front wall must bend out",None if k is None else round(k,2),"mm")
m=trimesh.load(R.parent/"penplotter/stl/pochitron2_v7_assy.stl")
p,_=trimesh.sample.sample_surface(m,600000,seed=1); p=np.vstack([p,m.vertices])
hold=(p[:,2]>42.9)&(p[:,2]<58)&(np.abs(p[:,0]+6)<49.6)&(np.abs(p[:,1]-15)<31.1); rail=(p[:,2]>26)&(p[:,2]<43)&(np.abs(p[:,1]-15.5)<20)
q=p.copy(); q[hold]+=(6,-15,0); q[rail]+=(0,-15,0)
import vtk
from vtk.util.numpy_support import numpy_to_vtk,numpy_to_vtkIdTypeArray,vtk_to_numpy
def dist(mesh,pts):
    pd=vtk.vtkPolyData(); a=vtk.vtkPoints(); a.SetData(numpy_to_vtk(np.asarray(mesh.vertices,float),deep=1)); pd.SetPoints(a)
    F=np.hstack([np.full((len(mesh.faces),1),3),mesh.faces]).astype(np.int64).ravel(); c=vtk.vtkCellArray(); c.ImportLegacyFormat(numpy_to_vtkIdTypeArray(F,deep=1)); pd.SetPolys(c)
    f=vtk.vtkImplicitPolyDataDistance(); f.SetInput(pd); o=vtk.vtkDoubleArray(); f.FunctionValue(numpy_to_vtk(pts,deep=1),o); return vtk_to_numpy(o)
s=q[np.random.default_rng(0).choice(len(q),12000,replace=False)]
for n in("box","lid"):
    d=dist(L(n),s); k=d.argmin(); print("plotter to",n,"min",round(d.min(),2),"at",s[k].round(1))
    u=s[s[:,2]>10]; d=dist(L(n),u); k=d.argmin(); print("   above z10: min",round(d.min(),2),"at",u[k].round(1))
b_=L("box"); sm=q[np.random.default_rng(1).choice(len(q),6000,replace=False)]
print("lifting straight up, min gap to box:",[(h,round(dist(b_,sm+(0,0,h)).min(),2)) for h in(0,5,10,20,40,60,80,100,120,140)])
r=.00127; cg=lambda t:(t.volume*r,t.center_mass)
gb,cb=cg(L("box")); T=L("lid"); gl,cl=cg(T); a=np.radians(97); v=cl[1:]-(HY,HZ); yl=HY+v[0]*np.cos(a)-v[1]*np.sin(a)
e=-66.; print("open 97deg: lid cg y",round(yl,1),"| empty: hold",round(gb*(cb[1]-e)),"tip",round(gl*(e-yl)),"g mm")
for w in(500,1000): print("  with plotter",w,"g: hold",round(gb*(cb[1]-e)+w*(0-e)),"tip",round(gl*(e-yl)))
for n,z in(("box",1),("lid",-1)):    # 印刷したとき支えのない下向きの面(45度より寝ている)
    t=L(n); k=(t.face_normals[:,2]*z<-.75); z0=t.vertices[:,2].min() if z>0 else t.vertices[:,2].max(); c=t.triangles_center; k&=np.abs(c[:,2]-z0)>.1
    for y0,y1,nm in((-90,-60,"back"),(-60,60,"middle"),(60,90,"front")): j=k&(c[:,1]>y0)&(c[:,1]<=y1); print(n,nm,"flat overhang mm2",round(t.area_faces[j].sum(),1))
