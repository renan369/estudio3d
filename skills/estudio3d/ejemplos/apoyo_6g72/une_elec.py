import sys,re,json; from pathlib import Path
M=Path(sys.argv[1]); W=Path(__file__).parent; J=json.load(open(W/'elec_ejes.json')); r=J.pop('_r')
s=(M/'main.asm.txt').read_text(); b=(M/'bloque.part.txt'); bt=b.read_text().rstrip()[:-1]
for n,f in J.items():
    p=M/f'{n}.part.txt'; p.write_text(p.read_text().rstrip()[:-1]+f'  frame eje = {f}\n}}\n')
    if n!='aspa_leva': bt+=f'  frame ej_{n} = {f}\n'
b.write_text(bt+'}\n')
def c(n,j):
    global s
    s,k=re.subn(rf'  joint une_{n} = .*',j,s); assert k==1,n
c('rotor_alternador',f'  joint gira_alternador = revolute(bloque.ej_rotor_alternador, rotor_alternador.eje, same_way: true, follows: marcha, ratio: {r:.5f})')
c('aspa_leva','  joint une_aspa_leva = fixed(leva_escape_izq.eje, aspa_leva.eje, same_way: true)')
c('ventilador','  joint gira_ventilador = revolute(bloque.ej_ventilador, ventilador.eje, same_way: true, at: 0 deg)')
c('llave','  joint gira_llave = revolute(bloque.ej_llave, llave.eje, same_way: true, limit: 0 deg .. 90 deg, at: 0 deg)')
c('pinon_arranque','  joint sale_pinon = prismatic(bloque.ej_pinon_arranque, pinon_arranque.eje, same_way: true, limit: 0 mm .. 11 mm, at: 0 mm)')
(M/'main.asm.txt').write_text(s)
