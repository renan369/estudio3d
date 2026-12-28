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
- `frente_6g72.py`: correa a tiempo, tensor hidráulico, rodillo guía, bomba de agua, bomba de aceite con rotores y retén, disco del sensor, filtro y polea exterior. Contorno de las dos bombas, de fotos del usuario (de frente). Ya está en el 3D Builds del motor; el del tren aún lleva los planos de la punta sin girar con el cigüeñal.

## Pendiente

Vamos por partes. Lo siguiente, en este orden: cárter con colador (la caja de la bomba ya tiene su aspiración en `CHUPON` y sus dos tornillos en `CARTER_FRENTE`), tapas de válvulas, múltiple de admisión con mariposa, múltiples de escape, y termostato con su tubo trasero. Después, lengüeta de la polea de escape izquierda, tapas de la correa y embrague.
Sin resolver: polea lisa de la bomba de agua, 70 mm según el usuario y 73 en el modelo (medida en 11E-60, donde da entre 73 y 75). Sitio del filtro y su soporte, estimados. El agujero (-116, 41) del bloque queda sin tornillo.
La página de girar el motor aún no lleva las poleas ni los árboles corregidos.

## Estimado, sin dato de fábrica

Espesores del volante y de la tapa del retén, módulo 2,54 de la corona, agua dentro de la culata, taladros de aceite del cigüeñal, contrapesos, curva exacta de leva y profundidad del equilibrado. Perfil del diente de las poleas (HTD 8M). Bulón de 57,15 mm y altura de compresión de 31,5 mm son de pistón JE.
Falta modelar: cárter, tapas de válvulas, múltiples y embrague.

## Compendio que pasó el usuario (28-12-2026), sin fuente citada: comprobar cada cota antes de usarla

- Sirve para lo que falta, sin contrastar: tornillo de la polea exterior M14x1,5 de 49 mm; retén delantero 45x62x8; filtro M20x1,5; bomba de aceite trocoidal movida por los planos del cigüeñal; tapón de cárter M14x1,5; tensor hidráulico con 2 M8; colector de escape con 6 espárragos M8 por bancada; mariposa de 60; disco de embrague de 225.
- Contradice al manual de taller y no se usa: válvulas de 112,3 y 114,1 (11E-15: 106,28 y 105,40), muelle instalado a 37,1 (11E-16: 37,9), 4 apoyos por árbol (11E-87: 5 tapas), rodillo guía junto a la admisión (11E-60: escape izquierdo). El plano de culata a 218,5 daría una compresión de unos 5,6:1.
- Por aclarar: tornillos de culata M11 según el compendio, M12 en el modelo. Placas guía de la polea del cigüeñal: no se ven en el corte 11E-6.

## Guiones de esta carpeta

Herramientas de trabajo, no parte de la skill. Llevan rutas de una carpeta temporal (`S=`) que hay que cambiar. `lig3`, `ligb` y `trs` generan los STL ligeros de 3D Builds; `choca`, `hc`, `cc` y `v4_*` buscan choques; `recto` endereza fotos; `rd` dibuja la distribución; `cp` mide la compresión.
