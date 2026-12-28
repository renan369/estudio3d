"""Nivel que alcanzan 4,0 l según el fondo (z) y el ancho extra de la olla; se compara con lo más bajo que barre la biela."""
import sys; sys.path[:0]=['.','/home/user/estudio3d/skills/estudio3d/ejemplos']
import numpy as np, manifold3d as mf
from ray import M
import cubiertas_6g72 as cub
c=(M('carter')+M('tapon_carter')); col=M('colador')
import fluidos_6g72 as fl
hueco=lambda c:mf.Manifold.cube((440,240,185)).translate((-230,-120,-201))-c
# área libre por alturas: se cierra el contorno exterior y se resta la chapa
Z=np.arange(-199.75,-60,.5); A=[]
for z in Z:
    s=c.slice(z); f=max((mf.CrossSection([p]) for p in s.to_polygons()),key=lambda k:k.area())
    A.append(f.area()-s.area() - (col.slice(z)).area())
A=np.array(A); V=np.cumsum(A)*.5/1e6
print('4,3 l en',Z[np.searchsorted(V,4.3)],' control con aceite.stl: 4,286 l en -81,5 ->',round(float(np.interp(-81.5,Z,V)),3))
b=M('biela').to_mesh().vert_properties
import motor_6g72 as mo
low=b[b[:,2]<30]; R=38+np.hypot(low[:,1],low[:,2]).max(); print('radio que barre la biela (muñequilla 38 + pie):',round(float(R),1),b.min(0),b.max(0))
for fondo in (-193,-196.5,-200,-203,-207):
  for ancho in (0,9):
    # por debajo de la bandeja (-110) la olla se estira o encoge en alto; el ancho añade área en proporción (olla de 175)
    dz=np.where(Z<-110,.5*(fondo+110)/-90,.5); a=A*np.where(True,1+ancho/175,1); v=np.cumsum(a*dz)/1e6
    z=np.where(Z<-110,-110+(Z+110)*(fondo+110)/-90,Z)
    print('fondo',fondo,'ancho +%d'%ancho,'nivel con 4,0 l:',round(float(np.interp(4.0,v,z)),1),' con 3,7 (0,3 repartido por el motor):',round(float(np.interp(3.7,v,z)),1))
