import sys; sys.path.insert(0,'.')
import tren_6g72 as t, trimesh, numpy as np, manifold3d as mf
D='/tmp/claude-0/s/176732380819/scratchpad/stl3/'
F={}
for f in ('bloque','cojinetes','cojinetes_bajos','bancada','culata','tornillos_bancada'):
    x=trimesh.load(D+f+'.stl'); F[f]=mf.Manifold(mf.Mesh(x.vertices.astype(np.float32),x.faces.astype(np.uint32)))
mal=0; a0=int(sys.argv[1])
for g in range(a0,a0+90,15):
    t.cu.GIRO=float(g)
    for n,(m,_) in t.piezas(1.5).items():
        for f,b in F.items():
            v=(m^b)
            if v.volume()>3: mal+=1; print(g,n,f,round(v.volume()),[round(k) for k in v.bounding_box()])
print('vuelta desde',a0,'choques',mal)
