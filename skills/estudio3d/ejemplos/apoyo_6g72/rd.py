import sys; sys.path[:0]=['.','../scripts']
import motor_6g72_fundido as b, culata_6g72 as c, tren_6g72 as t
q={};pr=dict(t.MATERIAL)
for n,(m,k) in t.piezas(1.0).items(): q[n]=(m,k)
for l in(1,-1):
    d=c.distribucion(-l)
    for n in('arboles','valvulas','muelles','platillos','balancines','taques'): 
        q[f'{n}_{l}']=(c.montar(d[n][0],l),d[n][1]); pr.update({f'{n}_{l}{z}':c.MATERIAL[n+z] for z in('','*') if n+z in c.MATERIAL})
b.VISTAS['pd']=(-0.8,-1.0,0.55)
b.renderizar(b.escena(q,propio=pr),'/tmp/claude-0/s/176732380819/scratchpad',32,['pd'])
