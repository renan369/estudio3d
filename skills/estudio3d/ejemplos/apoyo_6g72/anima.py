"""Piezas móviles del 6G72 para 3D Builds: STL sueltos y las articulaciones que los mueven. Uso: anima.py proyecto carpeta_stl"""
import sys, re, json, math; sys.path[:0]=['/home/user/estudio3d/skills/estudio3d/ejemplos']
import numpy as np, manifold3d as mf
from pathlib import Path
import motor_6g72_fundido as b, culata_6g72 as c, tren_6g72 as t, poleas_6g72 as q, frente_6g72 as f
M,S=Path(sys.argv[1]),Path(sys.argv[2]); S.mkdir(exist_ok=True)
_r=b.rosca
for m in (b,c): m.rosca=lambda d,p,h,n=12:_r(d,p,h,n)
_mu=c.muelle; c.muelle=lambda a,b_,h,v:_mu(a,b_,h,v,12)
une=t.une; G=c.GIRO; PARTES={}; USA=[]; JUNTAS=[]; MARCOS={}
MAT=json.load(open(S.parent/'mat.json'))
def num(v): return '['+', '.join(f'{x:.4f} mm' if abs(x)>5e-5 else '0' for x in v)+']'
def dire(v): return '['+', '.join(f'{x:.6f}' if abs(x)>1e-7 else '0' for x in v)+']'
def marco(o,z,x): return f'place(origin: {num(o)}, z: {dire(z)}, x: {dire(x)})'
def pieza(n,m,titulo,mat,color,como,marcos,extra=''):
    m=m.as_original().simplify(.03); k=m.to_mesh(); b.guardar_stl(S/f'{n}.stl',k.vert_properties[:,:3],k.tri_verts); print(n,m.num_tri(),flush=True)
    PARTES[n]=1
    (M/f'{n}.part.txt').write_text(f'partdown 3\npart "{titulo}" {{\n  material {MAT[mat]}\n  color "{color}"\n  {como}\n  body = import("{n}.stl")\n'+''.join(f'  frame {a} = {v}\n' for a,v in marcos.items())+extra+'}\n')
X,Y=(1,0,0),(0,1,0)
MECA,COMPRA='made by machine','bought'
BASE=marco((0,0,0),(0,0,1),X)
def usa(n,archivo=None): USA.append(f'  use {n} = part("{archivo or n}.part")')
def junta(s): JUNTAS.append('  joint '+s)
# --- tren
MARCOS['eje']=marco((0,0,0),X,Y)
P=t.piezas.__globals__; pis=t.piston(); bi=t.biela(1.1)
pieza('piston',pis['pistones'][0],'Pistón','L','#b9b9b6',MECA,dict(eje=marco((0,0,0),(0,0,1),X),bulon=marco((0,0,0),X,Y)))
pieza('segmentos_piston',pis['segmentos'][0]+pis['bulones'][0],'Segmentos y bulón','A','#6d6a65',COMPRA,dict(eje=marco((0,0,0),(0,0,1),X)))
pieza('biela',bi['bielas'][0],'Biela','A','#8d867c',MECA,dict(cabeza=marco((0,0,0),X,Y),pie=marco((0,0,t.BIELA),X,Y)))
pieza('casquillos_biela',bi['cojinetes_biela'][0]+bi['tornillos_biela'][0],'Casquillos y tornillos de biela','A','#55524e',COMPRA,dict(cabeza=marco((0,0,0),X,Y)))
CIG={}
for n,x,l in t.CILINDRO:
    h=t.altura(n,l); T=np.array(b.matriz(l),float); R=T[:,:3]@np.diag([l,l,1]); o=T[:,:3]@np.array([l*x,0,h])+T[:,3]     # pistón a l*c, girado media vuelta en la otra bancada
    y,z=t.codo(n,l); CIG[f'mu{n}']=marco((o[0],y,z),X,Y)
    MARCOS[f'cil{n}']=marco(o,R[:,2],R[:,0])
    ang=-math.degrees(math.atan2(o[1]-y,o[2]-z))
    for a in ('piston','segmentos_piston','biela','casquillos_biela'): usa(f'{a}_{n}',a)
    junta(f'sube_{n} = prismatic(bloque.cil{n}, piston_{n}.eje, same_way: true, free: true, at: 0 mm)')
    junta(f'une_segmentos_{n} = fixed(piston_{n}.eje, segmentos_piston_{n}.eje, same_way: true)')
    junta(f'muneca_{n} = revolute(ciguenal.mu{n}, biela_{n}.cabeza, same_way: true, free: true, at: {ang:.5f} deg)')
    junta(f'une_casquillos_{n} = fixed(biela_{n}.cabeza, casquillos_biela_{n}.cabeza, same_way: true)')
    JUNTAS.append(f'  close bulon_{n} = revolute(biela_{n}.pie, piston_{n}.bulon, same_way: true)')
# --- poleas de leva y árboles
pol=q.piezas(); suelta=lambda m,y,z:min(m.decompose(),key=lambda k:math.hypot((k.bounding_box()[1]+k.bounding_box()[4])/2-y,(k.bounding_box()[2]+k.bounding_box()[5])/2-z))
torn=pol['tornillos_polea'][0]
NOM={(1,1):'escape_der',(1,-1):'admision_der',(-1,-1):'admision_izq',(-1,1):'escape_izq'}; LARGO={'escape_der':'escape derecho','admision_der':'admisión derecho','admision_izq':'admisión izquierdo','escape_izq':'escape izquierdo'}
dis={l:c.distribucion(-l) for l in (1,-1)}; base={l:c.radio_base(l) for l in (-1,1)}
R0,RR=24.0,4.0
for l,l2,yc,zc in q.arboles():
    n=NOM[l,l2]; ar=[k for k in dis[l]['arboles'][0].decompose() if np.sign((k.bounding_box()[1]+k.bounding_box()[4])/2)==l2]
    assert len(ar)==1
    ar=ar[0]; s=-l
    caja=lambda u,v:mf.Manifold.cube((v-u,400,400)).translate((u,-200,-50))
    zona=une([caja(x-6.5,x+6.5) for x in [k+u*19.5 for k in c.CILINDROS for u in(-1,1)]]+[caja(x-(10.5 if abs(x)<150 else 12),x+(10.5 if abs(x)<150 else 12)) for x in c.APOYOS]+[caja(*sorted((s*179,s*260)))])
    lleva=lambda m:c.montar(m,l).translate((0,-yc,-zc))
    ejey={'eje':marco((0,0,0),X,Y)}
    # contorno virtual: su palpador radial repite la alzada real de la válvula
    Tm=np.array(b.matriz(l),float)[:,:3]; u=Tm@(-c.eje(l2)); fi=math.atan2(u[2],u[1]); extra=''
    for x in c.CILINDROS:
        nc=c.cilindro(x,-l); pts=[]
        for g in range(0,720,6):
            r=R0+c.alzada(l2,g-120*(nc-1)); a=fi-math.radians((g-G)/2); pts.append((r*math.cos(a),r*math.sin(a)))
        cs=mf.CrossSection([pts[::-1]]).offset(-RR,mf.JoinType.Round,quality=64).simplify(.004); pp=cs.to_polygons()[0]
        assert cs.area()>0
        extra+=f'  // Contorno de mando del cilindro {nc}: da la alzada real de sus válvulas\n  sketch mando{nc} on yz {{ curva = polygon(['+', '.join(f'[{p[0]:.3f} mm, {p[1]:.3f} mm]' for p in pp)+f']) }}\n  frame pista{nc} = track(mando{nc})\n'
    pieza('leva_'+n,lleva(ar^zona)+suelta(torn,yc,zc).translate((0,-yc,-zc)),'Árbol de '+LARGO[n]+', levas y apoyos','A','#cfccc5',COMPRA,ejey,extra)
    pieza('levab_'+n,lleva(ar-zona),'Árbol de '+LARGO[n]+', parte fundida','A','#4a4642',COMPRA,ejey)
    pieza('polea_'+n,suelta(pol['poleas_leva'][0],yc,zc).translate((0,-yc,-zc)),'Polea del árbol de '+LARGO[n]+', 48 dientes','A','#8f8d88',MECA,ejey)
    for a in('leva_','levab_','polea_'): usa(a+n)
    MARCOS['ej_'+n]=marco((0,yc,zc),X,Y)
    junta(f'gira_{n} = revolute(bloque.ej_{n}, leva_{n}.eje, same_way: true, follows: marcha, ratio: 0.5)')
    junta(f'une_levab_{n} = fixed(leva_{n}.eje, levab_{n}.eje, same_way: true)'); junta(f'une_polea_{n} = fixed(leva_{n}.eje, polea_{n}.eje, same_way: true)')
# --- válvulas y balancines, en parejas
todas=c.VALVULAS
for l2,ti in ((-1,'admisión'),(1,'escape')):
    nn='adm' if l2<0 else 'esc'; c.VALVULAS=[(0,sx,l2) for sx in(-1,1)]
    g=next(g for g in range(0,720,10) if c.alzada(l2,g-120*(c.cilindro(0,-1)-1))==0)
    d=c.distribucion(-1,g); a0=c.asiento(0,0,l2) if False else np.array([0,*c.asiento(0,1,l2)[1:]]); dd=c.eje(l2)
    plat=d['platillos'][0].decompose(); alto=[np.dot(np.array([(k.bounding_box()[i]+k.bounding_box()[i+3])/2 for i in range(3)])-a0,dd) for k in plat]
    arriba=[k for k,h in zip(plat,alto) if h>75]; abajo=[k for k,h in zip(plat,alto) if h<=75]; assert len(arriba)==2 and len(abajo)==2,alto
    o=-a0
    A=np.array([0,l2*c.LEVA_Y,c.ALTO])-dd*R0
    pieza('valvulas_'+nn,(d['valvulas'][0]+une(arriba)).translate(tuple(o)),f'Pareja de válvulas de {ti} con sus platillos','A','#a19c94',COMPRA,dict(eje=marco((0,0,0),-dd,X),palpador=marco(A-a0,X,Y)))
    piv=np.array([0,l2*c.TAQUE[0],c.TAQUE[1]-3]); ab=c.ALZADA[l2]; k=math.degrees(c.balancin(l2,ab,base[l2])[1])/ab
    pieza('balancines_'+nn,d['balancines'][0].translate(tuple(-piv)),f'Pareja de balancines de {ti}','A','#6d6257',COMPRA,dict(eje=marco((0,0,0),X,Y)))
    fijo=d['muelles'][0]+une(abajo)
    PARTES.setdefault('fijos',[]) if False else None
    globals().setdefault('FIJO',{})[l2]=(fijo,d['taques'][0])
    for l in (1,-1):
        T=np.array(b.matriz(l),float); T[:,3]+=T[:,2]*(b.CULATA+b.JUNTA); R=T[:,:3]
        for x in c.CILINDROS:
            nc=c.cilindro(x,-l); al=c.alzada(l2,G-120*(nc-1)); v=f'{nn}{nc}'
            oo=R@(a0+(x,0,0))+T[:,3]; MARCOS['va_'+v]=marco(oo,R@-dd,R@np.array(X)); MARCOS['ba_'+v]=marco(R@(piv+(x,0,0))+T[:,3],R@np.array(X),R@np.array(Y))
            usa('valvulas_'+v,'valvulas_'+nn); usa('balancines_'+v,'balancines_'+nn)
            junta(f'abre_{v} = prismatic(bloque.va_{v}, valvulas_{v}.eje, same_way: true, free: true, at: {al:.4f} mm)')
            JUNTAS.append(f'  close manda_{v} = rides(valvulas_{v}.palpador, leva_{NOM[l,l2]}.pista{nc}, radius: {RR:g} mm)')
            junta(f'bascula_{v} = revolute(bloque.ba_{v}, balancines_{v}.eje, same_way: true, follows: abre_{v}, ratio: {k:.6f} deg/mm, at: {k*al:.5f} deg)')
c.VALVULAS=todas
pieza('muelles',c.montar(une([m.translate((x,0,0)) for x in c.CILINDROS for m in (FIJO[-1][0],FIJO[1][0])]),1),'Muelles de válvula','A','#3a3632',COMPRA,dict(base=BASE,giro=marco((-2,0,0),(0,0,1),(-1,0,0))))
pieza('taques',c.montar(une([m.translate((x,0,0)) for x in c.CILINDROS for m in (FIJO[-1][1],FIJO[1][1])]),1),'Taqués hidráulicos','A','#c4c2bc',COMPRA,dict(base=BASE,giro=marco((-2,0,0),(0,0,1),(-1,0,0))))
json.dump(dict(marcos=MARCOS,cig=CIG,usa=USA,juntas=JUNTAS,partes=list(PARTES)),open(S.parent/'anima.json','w'),ensure_ascii=False,indent=0)
