"""Pasa main.asm a la versión móvil: une_asm.py proyecto"""
import sys,re,json,math; sys.path[:0]=['/home/user/estudio3d/skills/estudio3d/ejemplos']
from pathlib import Path
import poleas_6g72 as q, frente_6g72 as f
M=Path(sys.argv[1]); W=Path(__file__).parent; D=json.load(open(W/'anima.json'))
s=(M/'main.asm.txt').read_text()
FUERA='arboles_bruto arboles_de_levas balancines_y_taques valvulas muelles_2 arboles_bruto_2 arboles_de_levas_2 balancines_y_taques_2 valvulas_2 poleas_leva tornillos_polea bielas cojinetes_biela tornillos_biela pistones segmentos bulones'.split()
GIRAN='ciguenal_bruto volante volante_pulido corona guias_volante tornillos_volante polea_ciguenal chaveta rotor_interior casquillo_ciguenal disco_sensor polea_exterior goma_polea tornillo_ciguenal disco_embrague forros_embrague muelles_embrague prensa_embrague diafragma tapa_embrague tornillos_embrague'.split()
for n in FUERA:
    s=re.sub(rf'  use {n} = .*\n','',s); s=re.sub(rf'  joint une_{n} = .*\n','',s)
for n in GIRAN:
    s,k=re.subn(rf'joint une_{n} = fixed\(bloque\.base',f'joint une_{n} = fixed(ciguenal.base',s); assert k==1,n
s,k=re.subn(r'joint une_ciguenal = .*','joint marcha = revolute(bloque.eje, ciguenal.eje, same_way: true, at: 0 deg)',s); assert k==1
y,z,_,_=q.recorrido(q.tensa())[0][1]; rc=q.radio(24)
exc=f.rotores()[2]
for n,(yy,zz),k in (('rueda_tensor',(y,z),-rc/(q.TENSOR[2]+q.LOMO)),('rueda_guia',q.GUIA[:2],-rc/(q.GUIA[2]+q.LOMO)),('rodete_bomba',q.BOMBA[:2],-rc/(q.BOMBA[2]+q.LOMO)),('rotor_exterior',(exc,0),.9)):
    m=f'place(origin: [0, {yy:.4f} mm, {zz:.4f} mm], z: [1, 0, 0], x: [0, 1, 0])'; D['marcos']['ej_'+n]=m
    p=M/f'{n}.part.txt'; t=p.read_text()
    if 'frame eje' not in t: p.write_text(t.rstrip()[:-1]+f'  frame eje = {m}\n}}\n')
    s,c=re.subn(rf'joint une_{n} = .*',f'joint gira_{n} = revolute(bloque.ej_{n}, {n}.eje, same_way: true, follows: marcha, ratio: {k:.6f})',s); assert c==1,n
i=s.index('  // Todas las piezas'); s=s[:i]+'\n'.join(D['usa'])+'\n  use muelles_2 = part("muelles.part")\n  use taques = part("taques.part")\n  use taques_2 = part("taques.part")\n'+s[i:]
s=s.rstrip()[:-1]+'  // Movimiento: el cigüeñal lleva bielas y pistones; las levas giran a la mitad y abren las válvulas\n  joint une_taques = fixed(bloque.base, taques.base, same_way: true)\n  joint une_taques_2 = fixed(bloque.base, taques_2.giro, same_way: true)\n  joint une_muelles_2 = fixed(bloque.base, muelles_2.giro, same_way: true)\n'+'\n'.join(D['juntas'])+'\n}\n'
(M/'main.asm.txt').write_text(s)
def pon(n,fr):
    p=M/f'{n}.part.txt'; t=p.read_text(); t=re.sub(r'  frame (eje|cil\d|mu\d|ej_\w+|va_\w+|ba_\w+) = .*\n','',t)
    p.write_text(t.rstrip()[:-1]+''.join(f'  frame {a} = {v}\n' for a,v in fr.items())+'}\n')
pon('bloque',D['marcos']); pon('ciguenal',{'eje':D['marcos']['eje'],**D['cig']})
for n in FUERA:
    for e in ('part','stl'):
        x=M/f'{n}.{e}.txt'
        if x.exists() and n not in D['partes']: x.unlink()
