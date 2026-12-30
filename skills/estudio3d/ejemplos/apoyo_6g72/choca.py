import sys; sys.path[:0]=['ejemplos','scripts']
import culata_6g72 as c, motor_6g72_fundido as b, numpy as np
B=b.piezas(2.2)["bloque"][0]
for l in (-1,1):
    
    for n,(m,_) in c.piezas(2.2).items():
        i=c.montar(m,l)^B
        if i.volume()>5: print(l,n,round(i.volume()),[round(v) for v in i.bounding_box()])
print("fin")
