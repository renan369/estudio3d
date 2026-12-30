# STL ligeros de lo nuevo para 3D Builds: nuevo_stl.py exterior|resto
import sys; sys.path[:0]=['/home/user/estudio3d/skills/estudio3d/ejemplos']
import numpy as np, manifold3d as mf, fast_simplification as fs
from pathlib import Path
import motor_6g72_fundido as b, culata_6g72 as c, frente_6g72 as f, exterior_6g72 as x, remates_6g72 as r
S=Path('/tmp/claude-0/s/708635598212/scratchpad/stl3')
_r=b.rosca
for m in (b,c,f,x): m.rosca=lambda d,p,h,n=12:_r(d,p,h,n)
_m=b.Molde.malla
def malla(z):
    m=_m(z).as_original(); k=m.to_mesh(); n=len(k.tri_verts); obj=max(8000,min(TOPE,n//8))
    for ag in (4,2,1):
        v,t=fs.simplify(k.vert_properties[:,:3].astype(np.float64),k.tri_verts.astype(np.int64),target_count=obj,agg=ag)
        y=mf.Manifold(mf.Mesh(v.astype(np.float32),t.astype(np.uint32)))
        if y.status()==mf.Error.NoError and abs(y.volume()/m.volume()-1)<.004: print('  fundicion',n,y.num_tri()); return y
    print('  sin decimar',n); return m.simplify(.1)
b.Molde.malla=malla; TOPE=70000 if sys.argv[1] in('culata','resto') else 30000
def liga(m,tope):
    m=m.as_original().simplify(.02)
    if m.num_tri()>tope:
        k=m.to_mesh()
        for ag in (3,1):
            v,t=fs.simplify(k.vert_properties[:,:3].astype(float),k.tri_verts.astype(np.int64),target_count=tope,agg=ag)
            y=mf.Manifold(mf.Mesh(v.astype(np.float32),t.astype(np.uint32)))
            if y.status()==mf.Error.NoError and abs(y.volume()/m.volume()-1)<.01: return y
    return m
def sale(n,m,tope=45000):
    y=liga(m,tope); k=y.to_mesh(); b.guardar_stl(S/f'{n}.stl',k.vert_properties[:,:3],k.tri_verts); print(n,m.num_tri(),y.num_tri(),round(y.volume()/m.volume(),4),flush=True)
if sys.argv[1]=='exterior':
    for n,(m,_) in x.piezas(*sys.argv[2:]).items(): sale(n,m)
elif sys.argv[1]=='culata': sale('culata',c.montar(c.culata(1.5)[0],1),40000)
else:
    for n,(m,_) in r.embrague()[0].items(): sale(n,m,20000)
    sale('tornillos_embrague',x.une(r.embrague()[1]))
    P=f.piezas()
    for n in ('soporte_filtro','sonda_aceite','tapa_bomba_agua'): sale(n,P[n][0],14000)
    sale('bloque',b.piezas(1.5)['bloque'][0],42000)
