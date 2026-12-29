# STL ligeros de lo corregido en la comparación con las fotos, en stl4: cambia.py a|b|c
import sys
modo=sys.argv[1]; sys.argv=['x','exterior','nada']
src=open('/tmp/claude-0/s/708635598212/scratchpad/nuevo_stl.py').read()
exec(src[:src.index("if sys.argv[1]=='exterior'")])
S=S.parent/'stl4'
import cubiertas_6g72 as cu_, electrico_6g72 as el, fluidos_6g72 as fl, remates_6g72
cu_.rosca=lambda d,p,h,n=12:_r(d,p,h,n)
if modo=='a':
    P=x.piezas(); [sale(n,P[n][0]) for n in ('escape','escape_2','junta_escape','junta_escape_2','protector','protector_2','caja_termostato','tapa_termostato','rotulo_pleno','tornillos_exterior','sensores_agua','enchufes_agua')]
elif modo=='b':
    P=cu_.piezas(); [sale(n,P[n][0]) for n in ('tapa_valvulas','tapa_valvulas_2','letras_tapa','emblema_tapa','tornillos_cubiertas')]
    P=f.piezas(); [sale(n,P[n][0],14000) for n in ('soporte_filtro','sonda_aceite','filtro_aceite','rodete_bomba','sellos_rodillo','tornillos_frente')]
else:
    P={**el.radiador()[0]} if isinstance(el.radiador(),tuple) else el.radiador()
    P={**P,**fl.piezas()}; [sale(n,P[n],16000) for n in ('radiador','manguera_alta','manguera_baja','marco_ventilador','aceite','anticongelante','deposito_reserva','manguera_reserva')]; sale('aceite_presion',P['aceite_presion'],22000)
