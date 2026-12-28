import json,sys,os
W='/tmp/claude-0/s/708635598212/scratchpad/'; M=sys.argv[1]
s=open(M+'/main.asm.txt').read(); import re
U=dict(re.findall(r'  use (\w+) = part\("(\w+)\.part"\)',s))
CIL=json.load(open(W+'anima.json'))['marcos']
VER='''bloque culata culata_2 tapa_valvulas tapa_valvulas_2 bancada carter tapas_de_leva tapas_de_leva_2 multiple_inferior pleno tapa_pleno protector protector_2 escape escape_2 radiador panal_radiador marco_ventilador ventilador rotulo_pleno tornillos_exterior tornillos_cubiertas tirante_pleno tapones_agua esparragos esparragos_2 manguera_alta manguera_baja letras_tapa emblema_tapa'''.split()
VER=[v for v in VER if v in U]
# todo lo que se mueve: si alguna pieza queda sin eximir, roza con sus vecinas, pesa 4 veces más y puede trabarse
par={c:(q,t) for t,q,c in re.findall(r'joint \w+ = (\w+)\((\w+)\.\w+, (\w+)\.',s)}
def mueve(n):
    while n in par:
        if par[n][1]!='fixed': return True
        n=par[n][0]
FUERA=[n for n in par if mueve(n)]
assert 60<len(FUERA)<=100,len(FUERA)
fase=lambda n:f'mod(giro + {(40-120*(n-1))%720}, 720)'
XC={n:x for n,x,l in ((1,-129,1),(2,-89,-1),(3,-21,1),(4,19,-1),(5,87,1),(6,127,-1))}
import math
props={}
for n,x in XC.items():
    l=1 if n%2 else -1; y,z=l*(.5*205),.866*205
    props[f'fuego_{n}']={"on":"bloque","at":[f"{x} mm",f"{y:.1f} mm",f"{z:.1f} mm"],"ghost":True,"opacity":0,"shapes":[{"ball":"34 mm","finish":"glow","color":"#ff8a2a"}]}
loop={"giro":"vuelta / 1 deg","arrancando":"lit * (held(lit) < 2 s)","marchando":"lit * (held(lit) > 2 s)","ritmo":"smooth(if(arrancando, 18, marchando * lento), 0.3 s)"}
for n in XC: loop[f'f{n}']=fase(n)
sal=[{"motor":"marcha","speed":"ritmo * 6 deg/s","most":"200 N·m"},
 {"motor":"gira_llave","to":"90 deg * lit","speed":"200 deg/s","most":"1 N·m"},
 {"motor":"sale_pinon","to":"11 mm * arrancando","speed":"60 mm/s","most":"100 N"},
 {"motor":"gira_ventilador","speed":"300 deg/s * marchando","most":"5 N·m"},
 {"noise":"engine","spinSpeed":"if(arrancando, 220 rpm, rpm * marchando)","count":6,"level":"0.7 * lit"}]
COL=(('#ff6a2a','0','180'),('#8a8f96','180','360'),('#3f8fe0','360','540'),('#f0c23a','540','720'))
for n in XC:
    for c,a,b in COL: sal.append({"change":f"piston_{n}","when":f"lit * (f{n} >= {a}) * (f{n} < {b})","color":c})
    sal.append({"change":f"fuego_{n}","opacity":f"0.9 * marchando * (f{n} < 70)"})
marca=lambda t,p,txt,w:{"mark":t,"at":p,"text":txt,"when":w}
sal+=[marca("Motor de arranque",["arranque","60 mm","-139 mm","-62 mm"],"su piñón empuja el volante","arrancando"),
 marca("Motor",["tapa_valvulas","-20 mm","180 mm","330 mm"],"ENCENDIDO","marchando"),
 marca("Pistón 1",["piston_1",0,0,"30 mm"],"rojo: explosión · gris: escape · azul: admisión · amarillo: compresión","marchando")]
abre=lambda o,t,b:[{"t":t,"for":"0.5 s","change":v,"opacity":o if v in('bloque','culata','culata_2') else o*.3 if o<1 else 1,**({"button":b} if i==0 else {})} for i,v in enumerate(VER)]
base={"title":"Try it","show":"world","format":"4.160","physics":8,"result":"illustrated","dark":True,
 "about":"Mecanismo real en cámara lenta. Sonido, fuego y colores son ilustración; no se calcula la combustión.",
 "design":{"fixed":True,"captive":["all"],"flexible":FUERA,"standIns":{v:[] for v in U}},
 "camera":{"from":["-40 deg","22 deg"],"at":["20 mm",0,"60 mm"],"span":"1250 mm"}}
base["scenes"]=[{"title":"Enciende el motor","duration":"10 s","expect":["design stays upright"],"inputs":[],"props":props,
 "sliders":[{"name":"Cámara lenta","id":"lento","range":[5,55],"value":30,"step":1,"unit":"vueltas/min"},{"name":"Revoluciones reales","id":"rpm","range":["700 rpm","6500 rpm"],"value":"900 rpm","step":"100 rpm","shownAs":"spin (rpm)"}],
 "electronics":{"sensors":{"vuelta":{"joint":"marcha"}},"loop":loop,"outputs":sal},
 "steps":[{k:v for k,v in e.items() if k!='button'} for e in abre(.08,0,"")]+[{"t":"1 s","for":"0.1 s","set":"lit","to":1,"button":"Enciende el motor"}]+abre(1,"7 s","Cerrar el motor")+abre(.08,"8 s","Ver por dentro")+[{"t":"9 s","for":"0.1 s","set":"lit","to":0,"button":"Apaga"}]}]
import struct,glob,numpy as np
# lo que se aclara para ver cada líquido; los demás botones lo cierran
CLARO={"Anticongelante":["bloque","culata","culata_2","manguera_alta","manguera_baja","radiador","protector","protector_2","escape","escape_2"],"Aceite":["carter","bloque","culata","culata_2","tapa_valvulas","tapa_valvulas_2"]}
def claro(t,T):
    todo=sorted(set(sum(CLARO.values(),[]))) if t in("Computadora","Anticongelante","Aceite","Carga") else []
    return [{"t":T,"for":"0.5 s","change":v,"opacity":.12 if v in CLARO.get(t,[]) else 1} for v in todo]
def centro(n):
    a=U[n]; f=W+'stla/'+a+'.stl'; 
    f=next(p for p in (W+'stl4/'+a+'.stl',f,W+'stl3/'+a+'.stl') if os.path.exists(p)); b=open(f,'rb').read()
    k=np.frombuffer(b[84:],np.dtype([('n','<f4',3),('v','<f4',(3,3)),('a','<u2')]))['v'].reshape(-1,3); return [f'{v:.0f} mm' for v in ((k.min(0)+k.max(0))/2)[:2]]+[f'{k[:,2].max():.0f} mm']
SIS=[("Arranque",[("bateria","Batería","da la corriente"),("llave","Llave","manda la señal"),("arranque","Motor de arranque","gira el volante")]),
("Aire",[("caja_filtro","Filtro de aire","limpia el aire"),("medidor_aire","Medidor de aire","dice cuánto aire entra"),("cuerpo_mariposa","Mariposa","el acelerador la abre"),("pleno","Pleno","reparte el aire a los 6")]),
("Gasolina",[("bomba_gasolina","Bomba","manda gasolina a presión"),("filtro_gasolina","Filtro","la limpia"),("rieles","Rieles e inyectores","la rocían en la admisión"),("regulador","Regulador","cuida la presión")]),
("Chispa",[("transistor","Transistor","corta la corriente"),("bobina","Bobina","la vuelve alto voltaje"),("cables_bujia","Cables y bujías","encienden la mezcla")]),
("Computadora",[("computadora","Computadora","decide chispa y gasolina"),("sensor_ciguenal","Sensor del cigüeñal","dice la posición y vueltas"),("sensor_leva","Sensor de leva","dice qué cilindro toca"),("sondas_lambda","Sondas de oxígeno","revisan la mezcla")]),
("Anticongelante",[("bloque","Camisas del bloque","verde: rodea los cilindros"),("rodete_bomba","Bomba de agua","la mueve la correa"),("termostato","Termostato","abre con el calor"),("radiador","Radiador","lo enfría"),("deposito_reserva","Reserva","aquí se revisa el nivel")]),
("Aceite",[("carter","Cárter","guarda el aceite, en ámbar"),("aceite_presion","Levas","aceite en cada apoyo"),("caja_bomba_aceite","Bomba de aceite","gira con el cigüeñal"),("filtro_aceite","Filtro de aceite","lo limpia")]),
("Carga",[("alternador","Alternador","carga la batería")]),
("Tiempo",[("correa","Correa dentada","une cigüeñal y levas"),("tapa_valvulas","Levas y válvulas","debajo de las tapas")])]
for titulo,G,cam in (("Aire, gasolina y chispa",SIS[:4],("138 deg","26 deg")),("Sensores y fluidos",SIS[4:],("-40 deg","26 deg"))):
    marcas=[marca(a,[n,*centro(n)],b,f"is(sis, {k})") for k,(t,L) in enumerate(G,1) for n,a,b in L]
    base["scenes"].append({"title":titulo,"duration":f"{2*len(G)+1} s","expect":["design stays upright"],"inputs":[],"camera":{"from":list(cam),"at":["80 mm",0,"60 mm"],"span":"1850 mm"},"electronics":{"loop":{"listo":"sis"},"outputs":marcas},
     "steps":[{"t":f"{.5+2*k} s","for":"0.1 s","set":"sis","to":k+1,"button":t} if q is None else q for k,(t,_) in enumerate(G) for q in [None,*claro(t,f"{.5+2*k} s")]]})
json.dump(base,open(M+'/try_it.tab.txt','w'),ensure_ascii=False,indent=1)
