# Motor 6G72: por dónde seguir

Modelo del 6G72 DOHC sin turbo (3000GT SL de 1994, caja manual F5M33). Ejecutar con `~/.venv3d/bin/python` desde `ejemplos/`.

## Hecho

- `motor_6g72_fundido.py` (bloque), `culata_6g72.py`, `tren_6g72.py` (cigüeñal, bielas, pistones), `cola_6g72.py` (tapa del retén trasero y volante de 110 dientes).
- Levas a tiempo con el cigüeñal (16/55 y 48/15), alzada 8,89 mm, válvulas asentadas, compresión medida de 10,0:1 (cámara 43,8 cm3, rebajes 3,3 cm3).

## Pendiente, en este orden

1. `culata_6g72.py`, asientos en `distribucion`: cambiar `cil(rs, 5) - cil(rp, 20).translate` por `cil(rs, 5) - cil(max(rp, rc - 3.15), 20, n=96).translate`. Hoy la garganta roza las válvulas (51 mm3 en total) y por eso fallan `piezas()` y `prueba_ciclo_6g72.py`.
2. Añadir a `prueba_ciclo_6g72.py`, para el argumento 0, que `t.compresion()[0]` quede a menos de 0,1 de 10.
3. Pruebas: `prueba_ciclo_6g72.py` con 0, 180, 360 y 540 en paralelo; `choca.py`; `v4_*.py`; y que las piezas de `cola_6g72` no choquen con el bloque ni el cigüeñal (sin comprobar).
4. Subir a 3D Builds los tres diseños (motor, culatas y tren) con las piezas cambiadas y añadir las de la cola al motor. Allí sigue la versión anterior a la compresión 10:1.
5. Página interactiva pedida por el usuario: girar el cigüeñal con el dedo y ver moverse pistones, bielas, levas, balancines y válvulas. El movimiento exacto está en `tren.altura/codo/fase` y `culata.alzada/balancin`.

## Estimado, sin dato de fábrica

Espesores del volante y de la tapa del retén, módulo 2,54 de la corona, agua dentro de la culata, taladros de aceite del cigüeñal, contrapesos, curva exacta de leva y profundidad del equilibrado. Bulón de 57,15 mm y altura de compresión de 31,5 mm son de pistón JE.
Falta modelar: bomba de aceite y tapa delantera, cárter, bomba de agua, poleas y correa, tapas de válvulas, múltiples y embrague.

## Guiones de esta carpeta

Herramientas de trabajo, no parte de la skill. Llevan rutas de una carpeta temporal (`S=`) que hay que cambiar. `lig3`, `ligb` y `trs` generan los STL ligeros de 3D Builds; `choca`, `hc`, `cc` y `v4_*` buscan choques; `recto` endereza fotos; `rd` dibuja la distribución; `cp` mide la compresión.
