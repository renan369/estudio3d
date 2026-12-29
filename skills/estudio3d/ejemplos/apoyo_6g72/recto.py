import sys; sys.path[:0]=['.','../scripts']
import numpy as np
from PIL import Image,ImageDraw
import motor_6g72_fundido as b, culata_6g72 as cu
from motor_6g72 import TY,CULATA
S='/tmp/claude-0/s/176732380819/scratchpad/'; E=4; W,Hh=400*E,176*E
m=lambda x,y:((x+200)*E,(88-y)*E); X=157.5
def H(p,q):
    A=[]
    for (x,y),(u,v) in zip(p,q): A+= [[x,y,1,0,0,0,-u*x,-u*y,-u],[0,0,0,x,y,1,-v*x,-v*y,-v]]
    return np.linalg.svd(np.array(A,float))[2][-1].reshape(3,3)
def recto(f,px,mm):
    h=H([m(*t) for t in mm],px); e=[]
    for t,q in zip(mm,px):
        r=h@np.array([*m(*t),1]); e.append(np.hypot(*(r[:2]/r[2]-q)))
    print(f,'error px',np.round(e))
    return Image.open(S+f).convert('RGB').transform((W,Hh),Image.PERSPECTIVE,tuple((h/h[2,2]).ravel()[:8]),3,fillcolor='white')
A=recto('dk.png',[(105,750),(600,758),(1117,762),(620,362),(1092,365),(368,555),(858,560),(1350,565)],[(X,TY),(54,TY),(-54,TY),(54,-TY),(-54,-TY),(108,0),(0,0),(-108,0)])
B=recto('ch.png',[(187,620),(465,627),(820,635),(1258,650),(190,328),(467,304),(819,280),(1245,245)],[(X,-TY),(54,-TY),(-54,-TY),(-X,-TY),(X,TY),(54,TY),(-54,TY),(-X,TY)])
inv=np.linalg.inv(np.vstack([b.matriz(-1),[0,0,0,1]]))[:3]
col=dict(agua='#00a0ff',agua_fundida='#00a0ff',retorno='#20e040',aceite='#ff9000',seco='#ff40ff',gases='#ff4040')
def pinta(im,q,z,t=None):
    d=ImageDraw.Draw(im)
    for n,v in q.items():
        if n=='planos': continue
        for s in v:
            for p in (s.transform(t) if t is not None else s).slice(z).to_polygons():
                P=[m(*k) for k in p]; d.line(P+P[:1],fill=col[n],width=2)
    for x in range(-200,201,20): d.line([m(x,86),m(x,88 if x%100 else 82)],fill='red',width=2)
    for y in range(-80,81,20): d.line([m(-200,y),m(-196,y)],fill='red',width=2)
pinta(A,b.cortes_bancada(-1),CULATA-1.5,inv); pinta(B,cu.cortes(1.3),1.0)
o=Image.new('RGB',(W,2*Hh+8)); o.paste(A,(0,0)); o.paste(B,(0,Hh+8)); o.save(S+'recto.png')
