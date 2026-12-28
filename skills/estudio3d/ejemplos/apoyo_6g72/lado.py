"""Pone piezas del modelo encima del corte de lado 11E-6. Eje: u = x del motor (delante a la derecha), v = alto; las de la bancada se enderezan 30 grados."""
import sys; sys.path[:0]=['.','/home/user/estudio3d/skills/estudio3d/ejemplos']
import numpy as np
from PIL import Image, ImageDraw
import manifold3d as mf
from ray import M
i=Image.open('man/sx-006.png').convert('RGB'); K=.397; X0,Z0=1518-129/K*1,1868.0      # px de x=0 y z=0
import json,os
if os.path.exists('lado.json'): K,X0,Z0=json.load(open('lado.json'))
pix=lambda x,z:(X0-x/K,Z0-z/K)
def plano(n,l,corte=None):
    """Silueta (corte None) o sección por el plano de los cilindros: polígonos (x, alto)."""
    m=M(n) if isinstance(n,str) else n
    if l: m=m.rotate((30*l,0,0))
    m=m.rotate((-90,0,0))                      # (x, y, z) -> (x, z, -y)
    s=m.project() if corte is None else m.slice(-corte)
    return [np.array(p)*(1,1) for p in s.to_polygons()]
def capa(L,out,x1,z1,x0,z0,S=2.5,rej=10):
    u0,v0=pix(x1,z1);u1,v1=pix(x0,z0); k=S*K
    c=i.crop((int(u0),int(v0),int(u1),int(v1))); c=c.resize((int(c.width*k),int(c.height*k)),Image.LANCZOS); d=ImageDraw.Draw(c)
    q=lambda x,z:tuple((np.array(pix(x,z))-(int(u0),int(v0)))*k)
    for x in range(int(x0)//rej*rej,int(x1)+1,rej): d.line([q(x,z1),q(x,z0)],fill='#f3b0b0' if x%50 else '#ff5050'); d.text((q(x,z1)[0]+2,2),str(x),fill='red')
    for z in range(int(z0)//rej*rej,int(z1)+1,rej): d.line([q(x1,z),q(x0,z)],fill='#b0b0f3' if z%50 else '#5050ff'); d.text((2,q(x1,z)[1]),str(z),fill='blue')
    for n,l,corte,col in L:
        try: P=plano(n,l,corte)
        except Exception as e: print('no',n,repr(e)[:80]); continue
        for p in P: P2=[q(*t) for t in p]; d.line(P2+[P2[0]],fill=col,width=2)
    c.save(out); print(out,c.size)
if __name__=='__main__':
    for l in (1,-1):
        capa([('bloque',l,0,'green'),('culata',l,0,'magenta'),('ciguenal',0,None,'red'),('carter',0,None,'blue'),('valvulas_adm',l,None,'orange'),('leva_admision_der' if l>0 else 'leva_admision_izq',l,None,'cyan')],f'l{l}.png',240,360,-330,-220,1.75,50)
