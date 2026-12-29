import sys;sys.path.insert(0,'/home/user/estudio3d/skills/estudio3d/ejemplos')
import motor_6g72_fundido as f, itertools
q=f.cortes(); q["agua"]+=q.pop("agua_fundida")
for a,b in (("agua","aceite"),("agua","retorno"),("agua","seco"),("aceite","seco"),("aceite","retorno"),("retorno","seco")):
    for x in q[a]:
        for y in q[b]:
            g=x.min_gap(y,3)
            if g<1.55: print(a,b,round(g,2),[round(v) for v in x.bounding_box()],[round(v) for v in y.bounding_box()])
