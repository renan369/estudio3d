"""Gira el 6G72 medio ciclo desde los grados dados (0, 180, 360 o 540) y comprueba que la distribución y los pistones no se tocan."""
import sys; sys.path.insert(0, __file__.rsplit('/', 1)[0] if '/' in __file__ else '.')
import culata_6g72 as c, tren_6g72 as t, manifold3d as mf
P=t.piston()['pistones'][0]; K=c.culata(2.2)[0]; a0=int(sys.argv[1]); mal=0; peor=9
for g in range(a0,a0+180,15):
    c.GIRO=g
    for sal in (-1,1):
        d=c.distribucion(sal,g); l=-sal
        ps=[P.rotate((0,0,0 if l>0 else 180)).translate((l*x,0,t.altura(n,k)-c.CULATA-c.JUNTA)) for n,x,k in t.CILINDRO if k==l]
        v=d['valvulas'][0]; q=min(p.min_gap(v,9) for p in ps); peor=min(peor,q)
        m={n:d[n][0] for n in('valvulas','asientos','guias','muelles','platillos','taques','balancines','arboles','tapas_leva','tornillos_culata')}
        L=list(m)
        for i,A in enumerate(L):
            w=(m[A]^K).volume()
            if w>30: mal+=1; print(g,sal,A,'culata',round(w))
            for B in L[i+1:]:
                w=(m[A]^m[B]).volume()
                if w>(1 if "balancines" in (A,B) or "valvulas" in (A,B) else 30): mal+=1; print(g,sal,A,B,round(w),[round(z) for z in (m[A]^m[B]).bounding_box()])
print('ciclo',a0,'problemas',mal,'holgura valvula-piston',round(peor,2))
assert not mal and peor > 1
if a0 == 0:
    r=t.compresion()[0]; print('compresion',round(r,2)); assert abs(r-10) < 0.1
