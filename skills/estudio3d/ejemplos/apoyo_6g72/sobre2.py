import sys; sys.path[:0]=['.','/home/user/estudio3d/skills/estudio3d/ejemplos']
import numpy as np
from PIL import Image, ImageDraw
from ray import M
a,b,tx,ty=np.load('ajuste.npy'); pix=lambda y,z:(a*-y+b*z+tx,-a*z-b*y+ty)
i=Image.open('man/sx-007.png').convert('RGB')
def capa(L,out,y0,z1,y1,z0,S=3.2,rej=50):
    """L: (pieza, x del corte o None para la silueta entera, color)"""
    u0,v0=pix(y0,z1);u1,v1=pix(y1,z0); k=S*.39686
    c=i.crop((int(u0),int(v0),int(u1),int(v1))); c=c.resize((int(c.width*k),int(c.height*k)),Image.LANCZOS); d=ImageDraw.Draw(c)
    q=lambda y,z:tuple((np.array(pix(y,z))-(int(u0),int(v0)))*k)
    for y in range(int(min(y0,y1))//rej*rej,int(max(y0,y1))+1,rej): d.line([q(y,z1+40),q(y,z0-40)],fill='#f3b0b0'); d.text((q(y,z1)[0]+2,2),str(y),fill='red')
    for z in range(int(z0)//rej*rej,int(z1)+1,rej): d.line([q(y0+40,z),q(y1-40,z)],fill='#b0b0f3'); d.text((2,q(y0,z)[1]),str(z),fill='blue')
    for n,x,col in L:
        try: m=M(n)
        except Exception as e: print('no',n,e); continue
        m=m.translate((-(x or 0),0,0)).rotate((0,90,0)).rotate((0,0,90))
        s=m.project() if x is None else m.slice(0)
        for p in s.to_polygons():
            P=[q(-t[0],t[1]) for t in p]; d.line(P+[P[0]],fill=col,width=2)
    c.save(out); print(out,c.size)
if __name__=='__main__':
    capa([('multiple_escape',None,'red'),('multiple_escape_2',None,'red'),('carter',100,'blue'),('carter',-100,'cyan'),('bloque',None,'green'),('culata',54,'magenta'),('culata_2',54,'magenta'),('riel',None,'orange'),('riel_2',None,'orange'),('protector',None,'brown'),('protector_2',None,'brown'),('varilla',None,'purple'),('guia_varilla',None,'purple'),('colador',None,'teal')],'s2.png',330,470,-340,-240)
