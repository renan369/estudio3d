import sys; sys.path[:0]=['.','/home/user/estudio3d/skills/estudio3d/ejemplos']
import numpy as np
from PIL import Image, ImageDraw
import subprocess
from ray import M
i=Image.open('man/sx-007.png').convert('RGB'); f=i.width/1683        # coordenadas vistas -> 300 ppp
V=np.array([(670,847),(488,955),(1057,845),(1242,948)],float)*f
R=np.array([(116.42,329.65),(227.28,265.65),(-116.42,329.65),(-227.28,265.65)])
# afina cada centro por círculo: máxima negrura en un aro
g=np.asarray(i.convert('L')).astype(float); C=[]
for cx,cy in V:
    best=None
    for dx in range(-22,23):
        for dy in range(-22,23):
            for r in range(26,46):
                t=np.linspace(0,2*np.pi,90,endpoint=False); a=g[(cy+dy+r*np.sin(t)).round().astype(int),(cx+dx+r*np.cos(t)).round().astype(int)]
                s=a.mean()
                if best is None or s<best[0]: best=(s,cx+dx,cy+dy,r)
    C.append(best)
print([[round(k,1) for k in c] for c in C]); P=np.array([c[1:3] for c in C])
# px = s*(-y)*c.. ajuste de semejanza
A=[];B=[]
for (y,z),(u,v) in zip(R,P): A+=[[-y,-z*-1*0+0,1,0]]; 
A=np.array([r for (y,z) in R for r in ([-y,z,1,0],[-z,-y,0,1])]); B=P.ravel()
(a,b,tx,ty),*_=np.linalg.lstsq(A,B,rcond=None); s=np.hypot(a,b); print('mm/px',1/s,'giro',np.degrees(np.arctan2(b,a)),'resto mm',np.round((A@[a,b,tx,ty]-B).reshape(-1,2)/s,2))
def pix(y,z): return a*-y+b*z+tx, -a*z-b*y+ty
def real(u,v):
    m=np.array([[-a,b],[-b,-a]]); return np.linalg.solve(m,[u-tx,v-ty])
np.save('ajuste.npy',[a,b,tx,ty])
k=3; o=i.resize((i.width*k//2,i.height*k//2)); d=ImageDraw.Draw(o); e=k/2
for n,x,c in [('tapa_valvulas_2',0,'red'),('tapa_valvulas',0,'red'),('tapa_valvulas_2',188,'orange'),('pleno',0,'blue'),('pleno',26,'blue'),('mariposa',206.4,'magenta'),('cuerpo_mariposa',206.4,'green'),('caja_ralenti',206.4,'green'),('multiple_inferior',26,'cyan')]:
    m=M(n)
    for q in m.translate((-x,0,0)).rotate((0,90,0)).rotate((0,0,90)).slice(0).to_polygons():
        L=[tuple(np.array(pix(-p[0],p[1]))*e) for p in q]; d.line(L+[L[0]],fill=c,width=3)
x0,y0=pix(-90,470); x1,y1=pix(-350,250); o.crop((int(x0*e),int(y0*e),int(x1*e),int(y1*e))).save('sobre.png')
print(Image.open('sobre.png').size)
