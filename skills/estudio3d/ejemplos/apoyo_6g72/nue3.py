import sys; modo=sys.argv[1]; sys.argv_real=sys.argv[-1]; sys.argv=['x','exterior','nada']
W='/tmp/claude-0/s/708635598212/scratchpad'
src=open(W+'/nuevo_stl.py').read(); exec(src[:src.index("if sys.argv[1]=='exterior'")]); S=S.parent/'stl4'
import math; from pathlib import Path
import trimesh, electrico_6g72 as el, fluidos_6g72 as fl
if modo=='inferior': P=x.multiple_inferior()[0]; sale('multiple_inferior',P['multiple_inferior'][0],80000)
if modo=='pleno':
    P=x.pleno()[0]; [sale(n,P[n][0],30000) for n in('pleno','tirante_pleno')]
elif modo=='bobina':
    P=x.encendido()[0]; [sale(n,P[n][0],24000) for n in('bobina','soporte_bobina','capuchones','cables_bujia')]
elif modo=='escapes':
    P=x.escapes()[0]; [sale(n,P[n][0],20000 if 'prot' in n else 60000) for n in P]; P=el.tubos_escape()[0]; [sale(n,P[n],16000) for n in P]
elif modo=='carter':
    import cubiertas_6g72 as cb; P={**cb.carter()[0],**cb.colador()[0]}; [sale(n,P[n][0],24000) for n in P]
elif modo=='cabeza':
    b.Molde.malla.__globals__['TOPE']=70000
    k=c.montar(c.culata(1.3)[0],1).as_original(); print('trozos',[round(q.volume()) for q in k.decompose()]); sale('culata',k,230000)
elif modo=='tapas':
    import cubiertas_6g72 as cb; P=cb.piezas(); [sale(n,P[n][0],33000) for n in('tapa_valvulas','tapa_valvulas_2','junta_tapa','junta_tapa_2','letras_tapa','emblema_tapa','tapon_aceite')]; sale('tornillos_cubiertas',P['tornillos_cubiertas'][0],16000)
elif modo=='levas':      # añade a cada leva ya hecha la rosca de su tornillo
    import poleas_6g72 as q; T=q.piezas()['tornillos_polea'][0].decompose()
    for l,l2,yc,zc in q.arboles():
        n='leva_'+{(1,1):'escape_der',(1,-1):'admision_der',(-1,-1):'admision_izq',(-1,1):'escape_izq'}[l,l2]
        o=next(p for d in ('stla','stl4','stl3') for p in [Path(W)/d/f'{n}.stl'] if p.exists()); g=trimesh.load(o); g.merge_vertices(); g=mf.Manifold(mf.Mesh(g.vertices.astype(np.float32),g.faces.astype(np.uint32)))
        t=min(T,key=lambda k:math.hypot((k.bounding_box()[1]+k.bounding_box()[4])/2-yc,(k.bounding_box()[2]+k.bounding_box()[5])/2-zc)).translate((0,-yc,-zc))
        print(o,g.status(),round(g.volume()),round(t.volume()),[round(v,1) for v in t.bounding_box()]); r=g+t; print('gana',round(r.volume()-g.volume()),len(g.decompose()),len(r.decompose())); sale(n,r,60000)
elif modo=='roscas':
    q=sys.argv_real; import importlib
    M=importlib.import_module({'fr':'frente_6g72','cb':'cubiertas_6g72','co':'cola_6g72','x':'exterior_6g72'}[q]); P=M.piezas()
    for n,t in {'fr':[('tapon_alivio',2500),('filtro_aceite',4500),('tornillo_ciguenal',4000),('tornillos_frente',24000)],'cb':[('tapon_carter',2000),('tornillos_cubiertas',36000)],'co':[('tornillos_reten',8000),('tornillos_volante',12000)],'x':[('tornillos_mariposa',4000),('tapon_agua',2000),('tornillos_exterior',60000)]+[(k,None) for k in P if k.startswith('sonda')]}[q]: sale(n,P[n][0] if isinstance(P[n],tuple) else P[n],t or 9000)
elif modo=='polea':
    import frente_6g72 as fr; P=fr.polea_exterior(); [sale(n,P[n][0],24000) for n in P]
elif modo=='bombas':
    P=f.bomba_agua()[0]; P={n:(v[0] if isinstance(v,tuple) else v) for n,v in P.items()}; [sale(n,P[n],24000) for n in P]
    Q=f.piezas(); sale('caja_bomba_aceite',Q['caja_bomba_aceite'][0],24000); [sale(n,Q[n][0],14000) for n in('rotor_interior','rotor_exterior','disco_sensor')]
elif modo=='torn':
    P=x.piezas(); sale('tornillos_exterior',P['tornillos_exterior'][0])
elif modo=='fluid':
    P=fl.piezas(); [sale(n,P[n],22000) for n in P]
elif modo=='frente':
    g=trimesh.load(W+'/stl3/culata.stl'); g.merge_vertices(); g=mf.Manifold(mf.Mesh(g.vertices.astype(np.float32),g.faces.astype(np.uint32))); print(g.status())
    print(g.num_tri()); mas,menos=[c.montar(q,1) for q in c.machones_tirante()]; k=(g+mas-menos).as_original(); print('trozos',[round(q.volume()) for q in k.decompose()]); k=k.to_mesh(); b.guardar_stl(S/'culata.stl',k.vert_properties[:,:3],k.tri_verts); print('culata',g.num_tri(),len(k.tri_verts))
elif modo=='tubo':
    P=x.agua()[0]; sale('tubo_agua',P['tubo_agua'][0],16000)
elif modo=='serv':
    P=el.servicios()[0]; [sale(n,P[n],16000) for n in ('mazo','cable_positivo')]
elif modo=='banco':
    P=el.piezas(); [sale(n,P[n],16000) for n in ('tornillos_banco',)]; P=x.varilla()[0]; [sale(n,P[n][0],20000) for n in P]
elif modo=='alt':
    P=el.alternador()[0]; sale('rotor_alternador',P['rotor_alternador'],16000)
elif modo=='r24':
    P=el.piezas(); [sale(n_,P[n_],22000) for n_ in('arranque','caja_arranque','bornes_arranque','pinon_arranque','placa_arranque','alternador','cobre_alternador','soporte_alternador','cable_positivo','soportes_motor','gomas_motor','postes_banco','tornillos_banco')]
elif modo=='r24f':
    Q=f.piezas(); sale('caja_bomba_aceite',Q['caja_bomba_aceite'][0],24000); [sale(n_,Q[n_][0],24000) for n_ in('tapa_bomba_aceite','filtro_aceite','soporte_filtro','sonda_aceite','tornillos_frente')]
elif modo=='termo':
    P=x.agua()[0]; [sale(n_,P[n_][0],t_) for n_,t_ in(('caja_termostato',45000),('termostato',16000),('tapa_termostato',16000))]
elif modo=='golpe':
    sale('sensor_golpeteo',el.sensores()[0]['sensor_golpeteo'],8000)
elif modo=='sellos':
    import cola_6g72 as co; P={**co.tapa_reten(),**co.volante()}; [sale(n_,P[n_].translate((b.F,0,0)),t_) for n_,t_ in(('tapa_reten',20000),('reten_trasero',6000),('volante',30000),('volante_pulido',9000),('guias_volante',3000))]
    P,T=r.embrague(); [sale(n_,P[n_][0],16000) for n_ in('prensa_embrague','tapa_embrague')]; sale('tornillos_embrague',x.une(T),12000)
elif modo=='arr':
    P=el.piezas('arranque','sensores','servicios'); [sale(n,P[n],16000) for n in('arranque','caja_arranque','bornes_arranque','pinon_arranque','placa_arranque','sensor_leva','sensor_golpeteo','cable_positivo')]; P=el.piezas(); sale('tornillos_banco',P['tornillos_banco'],16000); P=x.agua()[0]; sale('termostato',P['termostato'][0],12000)
elif modo=='elec':
    P=el.piezas(); [sale(n,P[n],16000) for n in P if n!='panal_radiador']

elif modo=='gas':
    P=x.inyeccion()[0]; [sale(n,P[n][0],40000) for n in P]; P=el.gasolina()[0]; [sale(n,P[n],16000) for n in P]
elif modo=='vent':
    P={**el.ventilacion()[0],**el.aire()[0]}; [sale(n,P[n],16000) for n in P if n in el.ventilacion.__globals__['GRUPOS']['ventilacion']()[0] or n=='manguera_aire']; P=el.gasolina()[0]; sale('manguera_vacio',P['manguera_vacio'],16000)
elif modo=='mari':
    P=x.mariposa()[0]; [sale(n,P[n][0],34000 if n in('cuerpo_mariposa','caja_ralenti') else 9000) for n in P]
    P=x.agua()[0]; sale('caja_termostato',P['caja_termostato'][0],45000)
    P={**el.mangueras_mariposa()[0],**el.ventilacion()[0]}; [sale(n,P[n],16000) for n in('mangueras_mariposa','abrazaderas_mariposa','resonador','abrazaderas_respiradero','manguera_respiradero')]
    P=el.aire()[0]; [sale(n,P[n],16000) for n in P]; P=el.servicios()[0]; sale('mazo',P['mazo'],16000)
elif modo=='r27':
    T=__import__('concurrent.futures').futures
    P=x.pleno()[0]; [sale(n_,P[n_][0],30000 if n_=='pleno' else 20000) for n_ in('pleno','tapa_pleno','motor_admision')]
elif modo=='r27b':
    P=el.piezas('aire','ventilacion'); sale('abrazaderas_aire',P['abrazaderas_aire'],16000); sale('mazo',el.servicios()[0]['mazo'],24000)
elif modo=='r27c':
    sale('disco_sensor',f.piezas()['disco_sensor'][0],14000)
elif modo=='r27d':
    sale('aspa_leva',el.sensores()[0]['aspa_leva'],14000); print('toca',el.sensores()[0]['aspa_leva']^el.sensores()[0]['sensor_leva'],(el.sensores()[0]['aspa_leva']^el.sensores()[0]['sensor_leva']).volume())

if modo=='r28':
    P=f.piezas(); [sale(n_,P[n_][0],t_) for n_,t_ in(('tapon_alivio',9000),('valvula_alivio',6000))]; import ecu_6g72 as ec6; sale('caja_reles',ec6.reles()[0],9000)
elif modo=='r28b':
    P=el.piezas('aire','ventilacion','mangueras_mariposa'); sale('abrazaderas_aire',P['abrazaderas_aire'],16000); sale('mazo',el.servicios()[0]['mazo'],24000)
if modo=='r29':      # tirante del filtro, retén de 37x50x6, y los mismos cortes en las mallas ya hechas de bloque y cigüeñal
    from tren_6g72 import barra; import culata_6g72 as cu
    def lee(p): g=trimesh.load(p); g.merge_vertices(); return mf.Manifold(mf.Mesh(g.vertices.astype(np.float32),g.faces.astype(np.uint32)))
    g=lee(W+'/stl3/bloque.stl'); r=g-x.une([b.hacia_x(b.rosca(8,1.25,11),-1).translate((-b.F,*p)) for p in b.TIRANTE_FILTRO]); print('bloque',round(g.volume()-r.volume()),len(r.decompose())); sale('bloque',r,210000)
    fino=barra(18.5,-212.4,-203.6)
    for n in('ciguenal','ciguenal_bruto'):
        g=lee(f'{W}/stl4/{n}.stl'); r=g-(barra(23,-214.1,-203.6)-barra(18.5,-215,-203)); r=r+fino if n=='ciguenal' else r-fino; print(n,round(g.volume()),round(r.volume()),len(g.decompose()),len(r.decompose())); sale(n,r,70000)
    P,T=f.bomba_aceite(); Q,T2=f.filtro(); P={**P,**Q}; P['tornillos_frente']=(f.piezas()['tornillos_frente'][0],0); [sale(n,P[n][0],24000) for n in('caja_bomba_aceite','reten_delantero','disco_sensor','tirante_filtro','soporte_filtro','tornillos_frente')]
if modo=='r32':      # Nexus S3: la computadora, sus enchufes, la caja de relés sin módulo puente y el mazo
    P=el.servicios()[0]; [sale(n_,P[n_],t_) for n_,t_ in(('computadora',30000),('conector_computadora',9000),('conector_ecu_c',9000),('trabas_ecu',3000),('rotulo_ecu',6000),('caja_reles',9000),('toma_vacio',9000),('cable_positivo',16000),('mazo',24000))]
