import re,sys; from pathlib import Path
import numpy as np,trimesh,manifold3d as mf
W=Path('/tmp/claude-0/s/708635598212/scratchpad'); asm=(W/'pa/main.asm.txt').read_text()
U=dict(re.findall(r'  use (\w+) = part\("(\w+)\.part"\)',asm)); giro=set(re.findall(r'fixed\(\w+\.\w+, (\w+)\.giro',asm)); base=set(re.findall(r'fixed\(\w+\.\w+, (\w+)\.base',asm))|set(re.findall(r'fixed\(bloque\.base, (\w+)\.eje',asm))
def lee(p):
    m=trimesh.load(p); m.merge_vertices(); return mf.Manifold(mf.Mesh(m.vertices.astype(np.float32),m.faces.astype(np.uint32)))
nuevas={p.stem:lee(p) for p in (W/'stl4').glob('*.stl')}
otras={}
for n,a in U.items():
    if a in nuevas: continue
    f=next((q for q in (W/'stla'/f'{a}.stl',W/'stl3'/f'{a}.stl') if q.exists()),None)
    if f is None: print('sin malla',a); continue
    m=lee(f)
    if n in giro: m=m.rotate((0,0,180)).translate((-2,0,0))
    elif n not in base and n not in('bloque','ciguenal','rodete_bomba'): continue
    if m.status()!=mf.Error.NoError: print('mala',n); continue
    otras[n]=m
print(len(nuevas),len(otras),[n for n,m in nuevas.items() if m.status()!=mf.Error.NoError])
L=list(nuevas)
for i,n in enumerate(L):
    for k,m in [*[(k,nuevas[k]) for k in L[i+1:]],*otras.items()]:
        v=(nuevas[n]^m).volume()
        if v>5: print(n,k,round(v),[round(q) for q in (nuevas[n]^m).bounding_box()])
