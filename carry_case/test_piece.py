# 爪の試し刷り: 蓋と箱の STL から、前の角と爪1か所だけを切り出し、印刷の向き(箱は上向き、蓋は天井側を下)にして出す
import trimesh,numpy as np,manifold3d as mf
from pathlib import Path
O=Path(__file__).resolve().parent/"out_snap"
def load(n): m=trimesh.load(O/f"{n}.stl"); return mf.Manifold(mf.Mesh(np.array(m.vertices,np.float32),np.array(m.faces,np.uint32)))
cube=lambda x0,x1,y0,y1,z0,z1:mf.Manifold.cube((x1-x0,y1-y0,z1-z0)).translate((x0,y0,z0))
X0,Y0,ZB,ZT=10,34,-24,58                       # 残す範囲: x>10, y>34、箱は z>-24、蓋は z<58
def square(a,r,z0,z1): return mf.CrossSection.square((2*a-2*r,2*a-2*r),True).offset(r,mf.JoinType.Round,2,96).extrude(z1-z0).translate((0,0,z0))
foot=lambda z0,z1:(square(68.6,19.4,z0,z1)-square(61,11.8,z0-1,z1+1))^cube(X0,90,Y0,90,-99,199)   # 倒れ止めの足(幅約7mm、厚さ1.2mm)
box=(load("box")^cube(X0,90,Y0,90,ZB,199))+foot(ZB,ZB+1.2)
lid=(load("lid")^cube(X0,90,Y0,90,-99,ZT))+foot(ZT-1.2,ZT)
print("closed overlap",round((box^lid).volume(),3))
def save(m,n):
    b=m.bounding_box(); m=m.translate((-b[0],-b[1],-b[2])); g=m.to_mesh64() if hasattr(m,"to_mesh64") else m.to_mesh()
    t=trimesh.Trimesh(np.asarray(g.vert_properties)[:,:3],np.asarray(g.tri_verts)); t.export(O/f"{n}.stl")
    print(n,"parts",len(m.decompose()),"watertight",t.is_watertight,"size",t.extents.round(1),"g",round(m.volume()*.00127,1))
save(box,"test_box"); save(lid.rotate((180,0,0)),"test_lid")
