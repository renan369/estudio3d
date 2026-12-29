import sys; sys.path.insert(0,'.')
from pathlib import Path
import tren_6g72 as t, motor_6g72_fundido as f
D=Path('/tmp/claude-0/s/176732380819/scratchpad/stl3')
P=t.piezas(0.9)
Q=dict(P); C=P['ciguenal'][0].as_original().simplify(0.03); z=[]
for i,c in enumerate(t.CILINDROS):
    for n,l in((2*i+1,1),(2*i+2,-1)): x=t.CENTRO+c-l*t.DESFASE; z.append(t.barra(30.4,x-10.8,x+10.8,*t.codo(n,l)))
z+=[t.barra(35.4,x-12.4,x+12.4) for x in t.BANCADAS]+[t.barra(60,-300,t.BANCADAS[0]-12.4),t.barra(60,t.BANCADAS[3]+12.4,300)]
z=t.une(z); Q['ciguenal']=(C^z,0); Q['ciguenal_bruto']=(C-z,0)
for n,(m,_) in Q.items():
    k=m.as_original().simplify(0.035).to_mesh(); f.guardar_stl(D/(n+'.stl'),k.vert_properties[:,:3],k.tri_verts); print(n,m.num_tri(),len(k.tri_verts))
b,_=f.bancada_inferior(1.5)["bancada"]; print('bancada',len(b.decompose()),round((b^P["ciguenal"][0]).volume(),1))
import manifold3d as mf
