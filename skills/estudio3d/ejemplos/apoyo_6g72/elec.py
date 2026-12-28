import sys,json; sys.path[:0]=['/home/user/estudio3d/skills/estudio3d/ejemplos']
import electrico_6g72 as e, motor_6g72_fundido as b
from pathlib import Path
W=Path('/tmp/claude-0/s/708635598212/scratchpad'); S=W/'stla'
m=json.load(open(W/'mat.json')); m.update(P='"ABS" (density: 1050 kg/m3)',M='"Plywood" (density: 600 kg/m3)',C='"Copper" (density: 8900 kg/m3)'); json.dump(m,open(W/'mat.json','w'))
T='''alternador|Alternador, carcasa|L|#b3b2ad
rotor_alternador|Alternador, rotor y polea|A|#77736c
correa_alternador|Correa del alternador y del aire|R|#1f2022
soporte_alternador|Soporte del alternador y del compresor|A|#3c3f43
compresor_aire|Compresor del aire acondicionado|L|#b3b2ad
polea_compresor|Polea y embrague del compresor|A|#8b8778
manguera_compresor|Manguera gruesa del aire acondicionado|R|#1c1d1f
tubos_compresor|Tubos del aire acondicionado|L|#c3c4c2
mangueras_direccion|Mangueras de la dirección hidráulica|R|#1c1d1f
tubos_direccion|Tubos de presión de la dirección|A|#8d9094
soporte_delantero|Soporte delantero del motor|A|#3c3f43
esparragos_soporte|Espárragos del soporte delantero|A|#b9a878
polea_loca|Rodillo de la correa del alternador|A|#3a3835
polea_tensora|Polea tensora de la correa del alternador|A|#3a3835
soporte_tensora|Soporte de la polea tensora|A|#3c3f43
bomba_direccion|Bomba de la dirección hidráulica|L|#8f9296
polea_direccion|Polea de la dirección hidráulica|A|#3a3835
correa_direccion|Correa de la dirección hidráulica|R|#1f2022
soporte_direccion|Soporte de la bomba de dirección|A|#3c3f43
polea_tensora_direccion|Polea tensora de la dirección|A|#3a3835
arranque|Motor de arranque|A|#3a3c3f
bornes_arranque|Bornes del arranque|C|#b87333
pinon_arranque|Piñón del arranque, 9 dientes|A|#c9c6be
placa_arranque|Placa que sujeta el arranque|A|#5a5e63
sensor_ciguenal|Sensor de posición del cigüeñal|P|#c2571a
sensor_leva|Sensor de posición de la leva|P|#c2571a
aspa_leva|Aspa que lee el sensor de leva|A|#c9c6be
sensor_golpeteo|Sensor de golpeteo|P|#c2571a
transistor|Transistor de encendido|P|#c2571a
pletina_transistor|Pletina del transistor|A|#5a5e63
tubos_escape|Tubos de escape|A|#8b7f73
juntas_tubos_escape|Juntas de los tubos de escape|A|#4a4b4d
sondas_lambda|Sondas de oxígeno|A|#c2571a
manguera_aire|Manguera de aire|R|#26272a
abrazaderas_aire|Abrazaderas de la manguera de aire|A|#c9c6be
medidor_aire|Medidor de flujo de aire|P|#c2571a
caja_filtro|Caja del filtro de aire|P|#2b2d30
filtro_aire|Filtro de aire|P|#e8dcb5
patas_filtro|Patas de la caja del filtro|A|#5a5e63
radiador|Radiador, depósitos y tapa|P|#2b2d30
panal_radiador|Panal del radiador|L|#9a9c9e
manguera_alta|Manguera alta, agua caliente|R|#8c2f24
manguera_baja|Manguera baja, agua fría|R|#2a5b86
marco_ventilador|Marco y motor del ventilador|P|#2b2d30
ventilador|Aspas del ventilador|P|#d9d9d4
deposito|Depósito de gasolina|P|#b9402e
bomba_gasolina|Bomba de gasolina|P|#d9d9d4
bateria|Batería de 12 V|P|#26292d
bornes_bateria|Bornes de la batería|B|#c9a94e
cable_positivo|Cable positivo|C|#b3261e
cable_negativo|Cable negativo, tierra|C|#1c1c1e
computadora|Computadora del motor|L|#8f9296
conector_computadora|Conector de la computadora|P|#26292d
tablero|Tablero de la llave|P|#3a3f45
bombin|Bombín de encendido|A|#c9c6be
llave|Llave de encendido|A|#e0b84a
mazo|Mazo de cables de los sensores|C|#2f7d4f
soportes_motor|Soportes del motor|A|#3c3f43
gomas_motor|Gomas de los soportes|R|#1f2022
postes_banco|Postes del banco|A|#2d5f8a
tablero_banco|Tablero del banco|M|#b98f5e
tornillos_banco|Tornillos del banco y accesorios|A|#c9c6be'''
hecho={'soporte_alternador','soporte_delantero','soporte_tensora','soporte_direccion','placa_arranque','aspa_leva','pletina_transistor','tubos_escape','patas_filtro','soportes_motor','postes_banco','tablero_banco'}
P=e.piezas(); [P.pop(n) for n in (*e.gasolina()[0],*e.ventilacion()[0],*e.mangueras_mariposa()[0])]; L=[]     # la gasolina sale con nue3.py gas
for f in T.split('\n'):
    n,t,mm,c=f.split('|'); k=P.pop(n).as_original().simplify(.03).to_mesh(); b.guardar_stl(S/f'{n}.stl',k.vert_properties[:,:3],k.tri_verts); L.append([n,t,mm,c,'made by machine' if n in hecho else 'bought'])
assert not P,P.keys()
json.dump(['electrico_6g72.py','Lo indispensable para arrancar','posiciones y medidas estimadas','Se añade lo que el motor necesita para arrancar, sobre un banco de aprendizaje, y el mecanismo se mueve.',L],open(W/'elec.json','w'),ensure_ascii=False)
F=lambda o,z=(1,0,0),x=(0,1,0):'place(origin: ['+', '.join(f'{v:.4f} mm' if v else '0' for v in o)+f'], z: {list(z)}, x: {list(x)})'
json.dump(dict(rotor_alternador=F((0,*e.ALT)),polea_compresor=F((0,*e.COMPRESOR[:2])),polea_loca=F((0,*e.LOCA[:2])),polea_tensora=F((0,*e.TENSORA[:2])),polea_direccion=F((0,*e.DIRECCION[:2])),polea_tensora_direccion=F((0,*e.TENSORA_DIR[:2])),pinon_arranque=F((0,*e.ARR)),aspa_leva=F((0,*e.LEVA_S)),ventilador=F(e.VENT,(0,1,0),(1,0,0)),llave=F((200,470,-230),(0,0,1),(1,0,0)),_r=dict(rotor_alternador=e.R_CIG/e.R_ALT,polea_compresor=e.R_CIG/e.COMPRESOR[2],polea_loca=-e.R_CIG/e.LOCA[2],polea_tensora=-e.R_CIG/e.TENSORA[2],polea_direccion=e.R_CIG_DIR/e.DIRECCION[2],polea_tensora_direccion=e.R_CIG_DIR/e.TENSORA_DIR[2])),open(W/'elec_ejes.json','w'))
