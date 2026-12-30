import re
s=open('/tmp/claude-0/s/176732380819/scratchpad/lig3.py').read()
i=s.index("_r=f.rosca")
exec(s[:i]); META[0]=110000
_r=f.rosca; f.rosca=lambda d,p,h,n=12:_r(d,p,h,n)
for n,(m,_) in f.piezas(1.5).items():
    x=m
    for t in (0.01,0.02,0.03,0.05):
        if x.num_tri()<230000: break
        x=m.as_original().simplify(t)
    k=x.to_mesh(); f.guardar_stl(Path('/tmp/claude-0/s/176732380819/scratchpad/stl3/'+n+'.stl'),k.vert_properties[:,:3],k.tri_verts)
    print(n,m.num_tri(),x.num_tri(),round(x.volume()/m.volume(),4),len(x.decompose()),flush=True)
