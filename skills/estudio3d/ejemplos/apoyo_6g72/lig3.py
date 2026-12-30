import sys;sys.path[:0]=['/home/user/estudio3d/skills/estudio3d/ejemplos']
import motor_6g72_fundido as f, culata_6g72 as c, manifold3d as mf
from pathlib import Path
import numpy as np, fast_simplification as fs
_m=f.Molde.malla; META=[70000]
def malla(z):
    m=_m(z); k=m.to_mesh(); n=len(k.tri_verts)
    obj=min(META[0],n) if n>400000 else max(8000,n//12)
    for ag in (4,2,1):
        v,t=fs.simplify(k.vert_properties[:,:3].astype(np.float64),k.tri_verts.astype(np.int64),target_count=obj,agg=ag)
        x=mf.Manifold(mf.Mesh(v.astype(np.float32),t.astype(np.uint32)))
        if x.status()==mf.Error.NoError and abs(x.volume()/m.volume()-1)<.003: print('  fundición',n,len(t),round(x.volume()/m.volume(),5)); return x
    print('  sin decimar',n); return m.simplify(.1)
f.Molde.malla=malla
_r=f.rosca; f.rosca=c.rosca=lambda d,p,h,n=12:_r(d,p,h,n)
_mu=c.muelle; c.muelle=lambda a,b_,h,v:_mu(a,b_,h,v,12)
S=Path('/tmp/claude-0/s/176732380819/scratchpad/stl3'); c.fundir.__defaults__; p=c.piezas(1.5); d2=c.distribucion(1); p['arb2'],p['ret2'],p['tap2']=[(d2[k][0],0) for k in('arboles','retenes','tapas_leva')]
for k in('valvulas','muelles','platillos','balancines','taques'): p[k+'2']=(d2[k][0],0)
def dos(k,s):
    m=p[k][0]; caja=lambda a,b:mf.Manifold.cube((b-a,300,400)).translate((a,-150,-100))
    z=[caja(x-6.5,x+6.5) for x in [q+t*19.5 for q in c.CILINDROS for t in(-1,1)]]+[caja(x-(10.5 if abs(x)<150 else 12),x+(10.5 if abs(x)<150 else 12)) for x in c.APOYOS]+[caja(*sorted((s*179,s*260)))]
    z=mf.Manifold.batch_boolean(z,mf.OpType.Add); p[k]=(m^z,0); p[k+'b']=(m-z,0)
dos('arboles',-1); dos('arb2',1)
G=dict(culata=["culata"],arboles_de_levas=["arboles"],arboles_bruto=["arbolesb"],arboles_bruto_2=["arb2b"],tapas_de_leva=["tapas_leva"],balancines_y_taques=["balancines","taques"],valvulas=["valvulas"],asientos=["asientos"],guias_y_tapones=["guias","tapones"],
 muelles=["muelles","platillos"],tornillos=["tornillos","tornillos_culata"],esparragos=["esparragos","pasadores"],retenes=["retenes"],junta=["junta"],aros_junta=["aros_junta"],arboles_de_levas_2=["arb2"],valvulas_2=['valvulas2'],muelles_2=['muelles2','platillos2'],balancines_y_taques_2=['balancines2','taques2'],retenes_2=["ret2"],tapas_de_leva_2=["tap2"])
bl=f.piezas(1.5)["bloque"][0] if "bloque" in sys.argv else None
for n,g in G.items():
    m=mf.Manifold.batch_boolean([p[k][0] for k in g],mf.OpType.Add); s=m
    for t in (0.01,0.02,0.03):
        if s.num_tri()<150000: break
        s=m.as_original().simplify(t)
    k=c.montar(s,1).to_mesh(); f.guardar_stl(S/f"{n}.stl",k.vert_properties[:,:3],k.tri_verts)
    print(n,m.num_tri(),s.num_tri(),round(s.volume()/m.volume(),5),len(s.decompose()),flush=True)
