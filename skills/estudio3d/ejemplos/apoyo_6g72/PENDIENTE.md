# Motor 6G72: por dónde seguir

Modelo del 6G72 DOHC sin turbo (3000GT SL de 1994, caja manual F5M33). Ejecutar con `~/.venv3d/bin/python` desde `ejemplos/`.

## Hecho

- `motor_6g72_fundido.py` (bloque), `culata_6g72.py`, `tren_6g72.py` (cigüeñal, bielas, pistones), `cola_6g72.py` (tapa del retén trasero y volante de 110 dientes).
- Levas a tiempo con el cigüeñal (16/55 y 48/15), alzada 8,89 mm, válvulas asentadas, compresión medida de 10,0:1 (cámara 43,8 cm3, rebajes 3,3 cm3).

- Asientos sin roce con las válvulas; compresión 9,98:1. Sin choques en el ciclo completo, la vuelta del cigüeñal ni la cola (`prueba_ciclo_6g72.py`, `choca.py`, `v4_*.py`).
- 3D Builds al día: motor (con tapa del retén y volante), culatas y tren.
- Página para girar el motor con el dedo: `pagina_6g72.py` exporta `motor.json` y `pagina_6g72.html` es el `index.html`; junto a ellos van `three.min.js` y `OrbitControls.js` de three 0.128.

- `poleas_6g72.py`: cuatro poleas de leva (48 dientes) y la del cigüeñal (24), a tiempo. `recorrido()` da el camino de la correa (257 dientes, 2056 mm) y `tensa()` el sitio del tensor. Los árboles izquierdos llevan la punta 40 mm más larga y los collarines delante.
- Fuente: manual de taller 6G72 en 3sx.com (Service-Manual-Mitsubishi-Engines-6G72.pdf); distribución en 11E-55 a 11E-60, cortes en 11E-6 y 11E-7.

## Pendiente

Vamos por partes. Lo siguiente: la correa sobre `recorrido()`, con tensor, rodillo guía y polea de la bomba de agua. Después: disco del sensor de cigüeñal, lengüeta de la polea de escape izquierda y polea exterior del cigüeñal.
La página de girar el motor aún no lleva las poleas ni los árboles corregidos.

## Estimado, sin dato de fábrica

Espesores del volante y de la tapa del retén, módulo 2,54 de la corona, agua dentro de la culata, taladros de aceite del cigüeñal, contrapesos, curva exacta de leva y profundidad del equilibrado. Perfil del diente de las poleas (HTD 8M). Bulón de 57,15 mm y altura de compresión de 31,5 mm son de pistón JE.
Falta modelar: bomba de aceite y tapa delantera, cárter, bomba de agua, correa y polea exterior, tapas de válvulas, múltiples y embrague.

## Guiones de esta carpeta

Herramientas de trabajo, no parte de la skill. Llevan rutas de una carpeta temporal (`S=`) que hay que cambiar. `lig3`, `ligb` y `trs` generan los STL ligeros de 3D Builds; `choca`, `hc`, `cc` y `v4_*` buscan choques; `recto` endereza fotos; `rd` dibuja la distribución; `cp` mide la compresión.
