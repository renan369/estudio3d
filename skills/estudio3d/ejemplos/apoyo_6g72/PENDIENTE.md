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
- `frente_6g72.py`: correa a tiempo, tensor hidráulico, rodillo guía, bomba de agua, bomba de aceite con rotores y retén, disco del sensor, filtro y polea exterior. Contorno de las dos bombas, de fotos del usuario (de frente). Ya está en el 3D Builds del motor.

## Pendiente

Hecho: `cubiertas_6g72.py` (cárter, colador, tapas de válvulas), `exterior_6g72.py` (admisión, inyección, escapes, agua, encendido, varilla), `remates_6g72.py` (tapas de la correa, embrague) y `completo_6g72.py`, que junta todo y saca los renders. El usuario pidió verlo sin las tapas de plástico: van ocultas (`TAPAS`).
La cara de admisión de la culata va inclinada 30° (11E-7), y el tubo de agua va a z 187, no a 240.
Falta: caja de cambios. Las culatas, al día desde la tanda 21.
`electrico_6g72.py`: arranque, alternador, sensores, escape con sondas, aire, radiador, gasolina, batería, computadora y banco, todo estimado y solo para aprender. En el 3D Builds del motor ya giran cigüeñal, bielas, pistones, levas, válvulas y balancines (`apoyo_6g72/anima.py`, `une_asm.py`, `elec.py`, `une_elec.py`; orden en `hazlo.sh`, y `escena.py` para la pestaña Try it; las rutas son las del borrador de aquella sesión). Las correas, los muelles y los taqués se quedan quietos.
Estimado, sin dato: recorrido de los cables, protectores del escape, prensa y diafragma del embrague.
Fotos del usuario del 28-12-2026: múltiple inferior visto recto desde arriba (6 bocas en fila, 3 y 2 tornillos alternos, un espárrago en cada punta, 4 brazos), escapes de fundición sin turbo (brida de 2 espárragos), caja del termostato y tubo.
Datos del usuario, de catálogo y sin medir: tornillos de culata M12x1,25 (ya era así en el modelo), polea del cigüeñal 153,4 (puesto), polea lisa de la bomba 70 (puesto; la lámina 11E-60 da 73), pleno con M8, mariposa de 60 con 4 M8, escape con 2 M10, tubo de agua de unos 34 a 35.
Comparado con las fotos (28-12-2026) y corregido: salida de agua hacia el otro lado, orejas de la brida de escape, letras y rombos solo en la tapa derecha, rótulo del pleno, soporte del filtro, polea de la bomba, sellos rojos de los rodillos. Cárter de una pieza, como ya está en el modelo: el usuario cree que el suyo es así (28-12-2026), sin confirmar.
`fluidos_6g72.py`: aceite (4,1 l en el cárter y 0,2 en los conductos) y anticongelante (6,9 l: camisas, tubo, mangueras y radiador; falta el de las culatas) y depósito de reserva. Nivel y reserva estimados.
`enciende_6g72.py` + `pagina_6g72.html`: página ligera (9 MB) que enciende el motor completo con un botón. El 3D Builds pesa mucho más y el usuario dijo que ahí no enciende; causa sin confirmar.
`fluidos_6g72.py` también llena los conductos a presión (11E-11) hasta los cinco apoyos de cada árbol de levas; `sonido_6g72.py` hace el arranque y la marcha.
`visor_6g72.html`: visor suelto de .glb/.gltf (acabados, despiece, rayos X, nombre al tocar). `exporta_glb_6g72.py` hace el .glb con `motor.json` y las poses de `apoyo_6g72/poses.js`.
`apoyo_6g72/cambia.py` saca los STL ligeros de lo corregido y `choca4.py` los cruza con todo el motor.

## Estimado, sin dato de fábrica

Espesores del volante y de la tapa del retén, módulo 2,54 de la corona, agua dentro de la culata, taladros de aceite del cigüeñal, contrapesos, curva exacta de leva y profundidad del equilibrado. Perfil del diente de las poleas (HTD 8M). Bulón de 57,15 mm y altura de compresión de 31,5 mm son de pistón JE.

## Catálogo que pasó el usuario (28-12-2026), segunda tanda, sin fuente citada

- Puesto: radiador de 718 x 380 x 16 (718 x 375 confirmado en tiendas de repuestos; el grueso no, dan de 25 a 42), alternador 130 x 140 con orejas a 165, arranque de 80 con tornillos a 115, embrague de 47 de alto, 4,3 l de aceite entre cárter y conductos, sonido de marcha a 750 vueltas/min.
- Ya coincidía: biela 141, muñón 50, bulón 22, disco 225, bocas de unos 35. La altura de compresión sigue en 31,5: 38 + 141 + 31,5 = 210,5, la altura del bloque de 11E-117.
- No se usa: volante de 120 dientes y 295 a 305 (la foto y LuK LFW227 dan 110 dientes; LuK, corona de 282; el modelo, 284,5) y cárter de 270 de ancho y 145 de fondo (los tornillos del corte 11E-7 dan 226; el fondo sale de la foto).
- Falta: agua de las culatas (hay 6,9 l de los 8,0).

## Accesorios y filtro (28-12-2026)

- El filtro, su soporte, la válvula de alivio y el chupón estaban en el lado contrario: van en +y, el del compresor (11E-102 y tres fotos del usuario). Filtro vertical de 68 x 85.
- Dos correas (`electrico_6g72.py`): seis canales para tensora, compresor, alternador y rodillo loco; cuatro canales para la dirección. Recorrido de Stealth316 (https://ww.stealth316.com/2-alt-drivebelt.htm).
- Medidos en la foto de frente, a escala con la polea de 153,4: compresor, tensora, bomba de dirección y su tensora. De la lámina de la correa: alternador y rodillo loco. Movidos unos milímetros para no chocar.
- Estimado: cuerpos del compresor y de la bomba, los soportes, el fondo de cada pieza y el diámetro de la garganta de la dirección (100, de la lámina de Stealth316). Sin mangueras de aire acondicionado ni de dirección.
- La recopilación que pasó el usuario ponía una sola correa y los accesorios en otros sitios; no se usa porque contradice su foto.

## Tercera tanda de datos del usuario (28-12-2026)

- Puesto: polea del cigüeñal de 156,4 en las pestañas y 150 en la pista (según el usuario, medida en 3SI.org; el hilo no se encontró) en vez de 153,4; panal del radiador de 718 x 375 x 25,4 (Spectra CU1298, confirmado en una tienda) en vez de 16; tensora de la dirección de 17,3 de ancho; las dos tomas del compresor juntas detrás.
- Polea del alternador de 65: de una ficha de tienda de un alternador de 110 A del 3000GT, no del usuario.
- Ya coincidía: polea del compresor de 120; cárter de una pieza.
- No se usa: 76 de fondo de la polea del cigüeñal (es de un repuesto; el modelo, unos 40, del corte 11E-6).
- Compresor: MSC105CVS, AKC201A402A, Denso 471-1388, según el usuario; sin confirmar. Falta el largo, el cuerpo y los tornillos.

## Compendio que pasó el usuario (28-12-2026), sin fuente citada: comprobar cada cota antes de usarla

- Sirve para lo que falta, sin contrastar: tornillo de la polea exterior M14x1,5 de 49 mm; retén delantero 45x62x8; filtro M20x1,5; bomba de aceite trocoidal movida por los planos del cigüeñal; tapón de cárter M14x1,5; tensor hidráulico con 2 M8; colector de escape con 6 espárragos M8 por bancada; mariposa de 60; disco de embrague de 225.
- Contradice al manual de taller y no se usa: válvulas de 112,3 y 114,1 (11E-15: 106,28 y 105,40), muelle instalado a 37,1 (11E-16: 37,9), 4 apoyos por árbol (11E-87: 5 tapas), rodillo guía junto a la admisión (11E-60: escape izquierdo). El plano de culata a 218,5 daría una compresión de unos 5,6:1.
- Por aclarar: tornillos de culata M11 según el compendio, M12 en el modelo. Placas guía de la polea del cigüeñal: no se ven en el corte 11E-6.

## Guiones de esta carpeta

Herramientas de trabajo, no parte de la skill. Llevan rutas de una carpeta temporal (`S=`) que hay que cambiar. `lig3`, `ligb`, `trs` y `extstl` generan los STL ligeros de 3D Builds; `choca`, `hc`, `cc` y `v4_*` buscan choques; `recto` endereza fotos; `rd` dibuja la distribución; `cp` mide la compresión.

## Cuarta tanda: 14 fotos de motores completos y números de pieza

- Sitio de cada polea sacado cruzando dos fotos del motor (error de unos 4 píxeles): alternador (302, 140), rodillo loco (154, 99) de 94, tensora (131, -56) de 90, bomba de dirección (-267, 98). Esto reemplaza lo medido antes.
- Tensor de la dirección: arriba y hacia dentro, (-157, 154), en un brazo con dos tornillos (https://www.stealth316.com/2-ps-drivebelt.htm). Antes estaba abajo.
- Rehechos por las fotos: alternador con rejas y brazo, bomba de dirección, bobinas en fila tras la culata derecha y tirante delantero del pleno con dos machones en la culata. La culata es la misma pieza en los dos lados, así que la derecha también los lleva.
- El cárter de una pieza ya coincidía con las fotos.
- Estimado: fondo y grosores, perfil de los soportes, roscas M8 del tirante.
- Del usuario, sin confirmar: junta de culata MD199239 (92 mm, 1,30 mm), juego de juntas MD997641, junta de tapa de válvulas MD186786, polea tensora de distribución MD169592, polea guía MD156604, tapón de vaciado MD050316, soporte del alternador MD169048, alternador MD197470, compresor MB946629, soporte de dirección MB636738, radiador MB605455 o MB924242, cárter MD166157 (del turbo).
- Los balancines entran hasta 1,5 mm en el dibujo del aceite a presión; ya pasaba antes y no afecta a las piezas.

## Quinta tanda: detalles pequeños

- Pieza nueva: soporte delantero del motor (`soporte_delantero`, `esparragos_soporte`). Placa a z = 195 y tres espárragos hasta z = 257, de cruzar dos fotos (error de 14 a 25 mm); las patas hasta el bloque son estimadas.
- Polea del compresor en copa con el embrague al fondo, rodillos de cara escalonada, polea del alternador más honda, interruptor de presión en la bomba de dirección, enchufes y cable de las bobinas.
- La página y el visor llevan más triángulos en lo que se ve por fuera (12 y 15 MB).
- Falta de las fotos: protector de calor en codo con su chapa pequeña (el enchufe gris del sensor del cigüeñal, hecho en la tanda 21).

## Sexta tanda: datos de dentro (28-12-2026)

- Levas: alzada 8,94 (0,352") y curva ajustada para 208° a 0,050" en admisión, de https://www.stealth316.com/2-headinfo.htm. Da 207,8. Se toma como medido en la válvula; la página no lo dice. En escape sale 201 porque el reglaje sin turbo es más corto.
- El reglaje de escape 50/17 que pasó el usuario es el del turbo. El manual (11E-13) da 48/15 sin turbo, que es lo que lleva el modelo. Ese mismo cuadro de Stealth316 es solo del DOHC turbo; la alzada y la altura de leva (34,91) coinciden con el manual.
- Bulón de 64 de largo (NPR 64,0 y Wiseco 63,5, según el usuario; sin abrir) en vez de 57,15, que es de JE.
- Tornillos de culata: M12 confirmado (Stealth316, MD065959, 12x102). El modelo ya medía 101,95 bajo la cabeza.
- Junta de culata: sin dato de fábrica; hay repuestos de 1,02 y 1,30. Se queda en 1,2 porque da 9,98:1 (manual, 10,0).
- Sin dato publicado, según el usuario: arandelas axiales, conductos de aceite, rotores, rodete de la bomba de agua, grosor del volante. El usuario habla de volante de 7 tornillos; el modelo lleva 8, sin aclarar.

## Séptima tanda: «matriz completa» (28-12-2026), sin cambios en el modelo

- Coinciden con el manual y con el modelo: V de 60, cilindro 91,1, carrera 76, bloque 210,5, biela 141, muñones 60 y 50, muñón de leva 26, leva 34,91.
- No son de este motor (manual 11E-14 a 16, DOHC): culata 120 (son 132), válvulas 112,30/114,11 (son 106,28/105,40), vástago 6,0 (6,6), muelle 51,0/44,2 (46,4/37,9).
- Correa de 187 dientes: no. Continental TB195 y Gates T195 son de 257, 32 mm y 2056 mm.
- Volante de 7 tornillos: no. La foto del cigüeñal con la chapa del automático enseña 8.
- Arandelas axiales, rotores, rodete, galerías, volante y plato vienen marcados como «calculado»: no se cambia una estimación por otra. ACL 2T1149 y King TW247AM son las arandelas; ninguna ficha encontrada da medidas.
- Medidas de foro (TurboDodge, versión del motor sin aclarar, página no accesible): ancho 584 y alto 610 entre tapas de válvulas; el modelo da unos 544 y 579. Si son del DOHC, a las tapas les faltan unos 3,5 cm de alto. Falta medir una real.

## Octava tanda: fotos del motor en el coche (28-12-2026)

- Protectores del escape: bajan cerrados hasta la brida. El delantero acaba a x -94 y lleva dos tornillos; el poste de x -120 queda libre. De dos fotos del protector puesto y una del múltiple suelto.
- Varilla del aceite: la boca cruza por delante del protector, a x -40 (antes estaba a 134). Tubo oscuro y asa clara. El tramo entre el bloque y el múltiple es estimado.
- Piezas nuevas en `electrico_6g72.lineas`: manguera gruesa y tubos del aire acondicionado, mangueras y tubos de la dirección. De las fotos salen la goma por delante del protector y el codo de aluminio del compresor; la dirección es estimada. Acaban en el aire, donde seguiría el coche.
- El anticongelante llena también las camisas de las dos culatas, con la forma ya estimada de `culata_6g72.dagua`.
- Tapa de válvulas: el texto del usuario da 37 de alto, sacado del ancho de 584 del foro y de una culata de 235 de ancho. La foto de la culata da unos 192 (108 entre bujías como escala); el modelo lleva 194 y 48 de alto. No se cambia.
- Protector en codo con chapa pequeña: sigue fuera. El texto lo pone en el tubo de bajada delantero, pero la foto enseña ese tubo desnudo.
- La tapa real parece llevar tres huecos de tornillo a la vista en el lado del escape, no cuatro. Sin comprobar.
- Hecho en la tanda 21: el pie atornillado del tubo de agua del valle (lámina, 10034 y 10198).

## Novena tanda: deflector del cárter (28-12-2026)

- Boca en gota, nervios y desagües del deflector, y hundido del fondo centrado con la campana. De tres fotos desde arriba, dos de ellas de cárteres del turbo o de tienda (3SX). La altura de la placa (z -114) sigue estimada.
- En esas fotos el piso bajo lleva la rejilla solo en un lado y un bloque levantado en el otro. No se pasa: son del turbo y no se sabe si el de sin turbo lo lleva.
- Pie del tubo de agua (10034): hecho en la tanda 21. La foto da unos 90 mm de largo, pero ni la foto ni la lámina enseñan a qué se atornilla.
- Texto del usuario: ancho 584 y alto 610 con tapa de 55 no cuadran. Con 55 (7 más que el modelo) saldrían unos 551 y 585. Repite además culata de 120 (manual 11E-14: 132).

## Décima tanda: texto con cinco referencias, sin fotos (28-12-2026)

- Solo llegó el texto; las fotos que describe no. Las páginas citadas no se alcanzan desde aquí.
- Rotores de 9 y 10 lóbulos con dos planos: el modelo ya los lleva así.
- Rodete: el texto dice 8 aspas y dos versiones; en la web unas fichas de la AW7129 dan 6 y otras 8. Sin cambiar.
- Tubo del valle: el texto pone la pestaña en la zona media, con tornillo M8x16 (10190, MQ300646). La foto del usuario la enseña en un extremo y la lámina la marca con 10198. Hecho en la tanda 21, en el extremo.
- Tapa: 54-56 de alto, calculado de un ancho de 215, sin medir. Tercer valor distinto (37, 52-58, 54-56).

## Undécima tanda: bombas por dentro y tapas (28-12-2026)

- Bomba de agua, de dos fotos por detrás: canales abiertos, rodete de disco con seis aletas curvas y contratapa con la toma del tubo. Las fotos son del mismo diseño, pero con algún agujero en otro sitio: el contorno sigue siendo el de la foto delantera. Contratapa, medidas y alto de las aletas, estimados.
- Rotores de la bomba de aceite: 8 y 9 lóbulos, contados en la foto (el texto decía 9 y 10). Proporciones de la foto; diámetro de fuera y excentricidad, estimados. El collarín del rotor interior y su agujero, más ancho que el del modelo, no se pasan. La foto no dice de qué motor es.
- Tapas de válvulas: tres tornillos en el lado del escape. Dos fotos dan 135 y 25 desde el centro; van a 145 y 36 porque ahí los lóbulos de la leva dejan sitio. El tercero, estimado.
- Sin usar: láminas de mangueras del turbo (intercooler), radiador con ventilador de aspas (motor longitudinal), bomba oxidada de otro diseño, bomba con brida abajo.
- La lámina con MD132760 (10701) enseña un tubo de calefacción con pie y tornillo 10198; no es el tubo del valle (10034).

## Duodécima tanda: líneas de gasolina e inyectores (28-12-2026)

- Pedido: solo líneas e inyectores. El depósito y la bomba del banco siguen como estaban; no se hacen ni el depósito real de 75 l ni los vapores.
- Del manual de servicio 1992-1996: bridas de dos orejas, juntas tóricas, pinzas, aisladores, tubo de unión, regulador derecho y cables (13A-286 y 13A-287), filtro con tornillos huecos (13F-8) y vacío del regulador (17-42).
- Estimado: todas las medidas, el interior del inyector (aguja, resorte y bobina) y los recorridos. Las orejas van a 62° para librar el pleno.
- El vacío entra por una toma en la cara trasera del pleno; en la lámina sale junto a la mariposa.
- `mazo` lleva un ramal nuevo al enchufe de los inyectores. Página: vista «Ver la gasolina» con gotas rojas (`flujo_gasolina`).

## Decimotercera tanda: ventilación del cárter (28-12-2026)

- Del manual 1992-1996: PCV roscada a la tapa y con émbolo (17-56), respiradero, manguera de la PCV (11-21), y respiradero y caja resonadora en la manguera de aire (15-9).
- De stealth316.com/2-krankvents.htm (motor turbo, texto y fotos): hexágono de 14 mm, émbolo cónico con dos resortes, mangueras de 8 y 10 mm por dentro, sitio de la válvula y bajada junto al último tornillo del riel. El conducto fundido del múltiple reparte a los seis cilindros.
- De 3sx.com (valve-cover-pcv-valve-vacuum-hoses-3000gtstealth): forma y funda de la manguera cruzada entre tapas, por el lado de la distribución.
- Estimado: orejas de las tapas, punto y ángulo de la toma del múltiple, largo de la válvula y su rosca (M8,7 dibujada de la foto), recorridos, y toda la caja resonadora.
- La toma del múltiple pasó del extremo de la distribución al de la caja; antes no tenía fuente. Los seis ramales son nuevos.
- El vacío del regulador sale ahora junto a la mariposa, como en 17-42. Corrige la tanda anterior.
- No se encontró un video que enseñe estas piezas.

## Decimocuarta tanda: cuerpo de mariposa (28-12-2026)

- Corrige un error: el eje estaba vertical. Va a lo ancho, con la leva hacia el salpicadero y el sensor hacia el radiador.
- Del manual 1992-1996: perfil a escala de la lámina Z03L0122 (17-32), a 0,199 mm por píxel con la boca de 72; soporte del cable con dos ojales (17-31; sus tornillos a 56 mm caen en dos valles del pleno); mangueras de agua y de vacío, y junta con saliente arriba (13A-288).
- De stealth316.com/2-3s-tb.htm (motor turbo, fotos): reparto a lo ancho, muelle, caja de ralentí aparte, codo de agua y brida de tres tornillos.
- El fondo de la caja de ralentí queda 11 mm más alto que en la lámina hasta x 213, porque choca con la tapa de válvulas (decimosexta tanda).
- Estimado: interior de la caja (pasos, cápsula de cera), motor de ralentí por dentro, recorridos, sitio de las dos espigas en la caja del termostato y final del cable, que queda cortado.
- La caja resonadora se corrió 47 mm hacia el filtro para dejar sitio al motor de ralentí. Su sitio sigue estimado.
- Sin hacer: el tubo de vacío metálico que sujetan dos tornillos del cuerpo (13A-288, pieza 7), porque no se ve su recorrido.

## Decimoquinta tanda: la mariposa se mueve (28-12-2026)

- En la página de encender, la mariposa abre con el mando de velocidad: cerrada a 20 y a 74° a 200. La leva y el disco giran, el muelle se retuerce y el alma del cable se desenrolla y entra en su funda. Ángulos y relación, ilustrativos.
- El disco cerraba inclinado al revés: al abrir pasaba por la vertical. Corregido.
- `mariposa`, `disco_mariposa`, `resorte_mariposa` y `alma_acelerador` son los tipos nuevos de `enciende_6g72.py`. Giro de 0 a 72° probado contra las 22 piezas vecinas, sin choques. En 3D Builds y en el visor siguen quietas.

## Decimosexta tanda: alto de la tapa y sitio de la mariposa (28-12-2026)

- Nadie publica el alto de la tapa de válvulas. Medido en el corte 11E-7 (DOHC sin turbo) con los cuatro ejes de levas como escala (0,397 mm por píxel a 300 ppp, resto menor de 1 mm): 47 mm del eje de levas a la cara de arriba. El modelo tiene 48 y se queda. Descartados 37, 52-58 y 54-56. `sobre.py` pone el modelo encima de la lámina.
- El mismo corte da el eje de la mariposa a z 397,5; estaba a 386. Subió 11,5 con la caja de ralentí, el cable, la toma y la caja de aire, el resonador y sus mangueras. La tuerca del eje y el bloque de arriba caen sobre el dibujo.
- La y de la mariposa (-250) sigue estimada: el corte no la acota, aunque el bloque de arriba coincide en ancho.
- Roces de 1 a 3 mm³: caja de ralentí con tirante trasero y soporte del cable con el pleno.

## Decimoséptima tanda: escapes, cárter y colador contra el corte 11E-7 (28-12-2026)

- Coinciden y no se tocan: rieles, inyectores (menos de 3 mm), caras del bloque, brida delantera del escape.
- Protectores del escape: sobresalían de 14 a 20 mm; ahora la cara de fuera sigue el dibujo (`PROTECTOR`). Los colectores, de 34 a 31 de radio y boca de 52 (sin medir) para dejar sitio. Brida trasera 5 mm más abajo. Dos conductos delanteros, más bajos y hacia dentro.
- En el dibujo el protector trasero son dos chapas, y la de fuera baja hasta tapar la brida; aquí es una y acaba encima.
- Cárter: la parte honda se corre hacia el lado del radiador (2,5 y 8,5 mm de escalón). Tapón a 30 grados. En el dibujo todo el cárter está unos 6 mm hacia ese lado y el fondo 5 a 9 mm más arriba; no se cambia, porque el borde del bloque es simétrico en el modelo y el corte 11E-6 da el fondo actual.
- Colador: campana de 88 (antes 72) y tubo de 23. Varilla: el tubo se acerca unos 10 mm.
- `sobre2.py` pone cualquier pieza encima de la lámina.

## Decimoctava tanda: corte de lado 11E-6

Encima del dibujo con `lado.py` (0,397 mm por píxel; el corte pasa por la bancada derecha).

Ya coincidían: cilindros, cigüeñal, válvulas, muelles, bujías, levas, junta de culata y bomba de agua.

Corregido:
- Tapa de válvulas derecha: 59 mm sobre el eje de levas (11E-6 y 11E-7 coinciden) y hombro bajo delante. La izquierda sigue en 47, achaflanada hacia el valle. Antes eran iguales.
- Tapón de aceite: 69 mm de ancho y 5 mm más adelante.
- Cárter: la olla sale hasta x = -222 por delante, desde z = -90, justo debajo del sensor del cigüeñal. Bandeja 3 mm más alta.
- Colador: tubo según el dibujo; la campana, 14 mm más adelante y ladeada 4,5 grados.
- Tornillo del cigüeñal: arandela gruesa.
- `perno()`: recibía los límites al revés en varios archivos y la rosca salía vacía. Ahora acepta cualquier orden y los tornillos llevan rosca.
- La culata no cambia. La copia de `stl3/` que usa el modo `frente` estaba vieja; ya es la buena.

Queda:
- El cárter del dibujo ya sale desde el labio; el modelo sale más abajo para librar el sensor (sitio del sensor, estimado).

## Decimonovena tanda: polea del cigüeñal y fondo del cárter

- Polea exterior rehecha con 11E-6 (lámina del DOHC sin turbo): 25 mm de ancho, centro de la correa en x = -286,9 (`PLANO_AC`, 4,4 más adelante) y un segundo anillo con goma por dentro, con hueco de 25 de radio, que también se ve en la foto del motor. Correa, rodillos, tensora y poleas del alternador y del compresor, al mismo plano.
- La garganta de la dirección no se mueve. El corte dibuja la de correa en V de 1991; desde 1992 es acanalada (3SX).
- Tornillos de las poleas de leva, con rosca (`nue3.py levas`).
- Fondo del cárter: no hay cota publicada. Del borde al fondo por fuera: 190 en 11E-6 y 183 en 11E-7. Se queda 190 (z = -200): con los 4,0 l del manual el aceite queda en z = -83 a -87, y el pie de biela barre hasta -82; con 183 lo tocaría. Error de unos 5 mm. Cuenta en `nivel_aceite.py`.
- Nivel del aceite: de 4,3 a 4,0 l, porque los otros 0,3 van en el filtro.

## Vigésima tanda: física, memoria y averías en la página de encender

Pedido del usuario: auditar y optimizar la página, simular el tren con el par de las explosiones y el calor, con avería que bloquee el motor.

- `fisica_6g72.js` (prueba: `node prueba_fisica_6g72.js`). Presión de cada cilindro grado a grado (Wiebe), par por los seis, inercia de pistones y bielas que cambia con el giro, aire por la mariposa, rozamiento, agua, aceite, metal y cojinetes. Las uniones son rígidas y con fórmula exacta (una sola variable, el giro del cigüeñal); no hace falta un motor de física general, que daría juego en las uniones.
- Ajustado a 278 N·m a 4500 y 165 kW a 6000 (Edmunds, carspecs). Del manual: 700 al ralentí, termostato, tapón, luz del pistón y planitud límite de la culata (0,2 mm). Estimado: reparto del calor, masas térmicas, rigidez de la falda, presión de alivio del aceite, motor de arranque, freno de carga e inercia de la prensa.
- Averías: sin agua o con el radiador tapado hierve, se comba la culata (pasa de 0,2 mm y se quema la junta) y se agarran los pistones; sin aceite se funden los cojinetes (232 °C). Queda bloqueado hasta «Repara el motor».
- El motor se ve 25 veces más lento de lo que gira y el calor corre 15 veces más rápido.
- Memoria (`apoyo_6g72/audita.js`, antes y después): JS 52 a 35-41 MB, tarjeta 26,4 a 16,0 MB. Las piezas se montan según llegan, primero las que se mueven; lo oculto se descarga al momento y lo que queda fuera de cámara, a los 2 s. Entra como mucho 1,5 MB por cuadro. Falta medir los cuadros por segundo en un teléfono real; aquí solo hay dibujo por programa.
- Agua: recorrido nuevo (`fluidos_6g72.circuito`), con color por temperatura. Dentro del bloque y de las culatas, aproximado.
- `choque_continuo.py`: válvula y pistón, 3,3 mm de mínimo; biela y bloque, 5,3; biela y cárter, más de 10.

## Datos encontrados para lo estimado, sin pasar al modelo todavía

- Alternador (ficha de repuesto, 6G72 DOHC, 110 A): polea de 65 con 6 canales, 55 entre orejas de un lado, 24 de la polea al cuerpo. El modelo: polea de 59 en la pista y 165 entre orejas. Por contrastar.
- Compresor (Four Seasons): 69,09 entre tornillos y montaje tangente; poleas de 99 a 108 según el repuesto; 6 canales en el DOHC. El modelo: polea de 114 y tornillos a 54 x 100.
- Tornillos medidos con calibre en un foro (https://www.3sgto.org/threads/14784-Nuts-amp-Bolts-reference-thread), coche con turbo, llave y largo: tapa de campana 71,6, 66 y cuatro de 48,6 (17); arranque 64,2 (14); volante 8 de 32,2 (14); poleas de leva 41,3 (17); cárter 16 de 18,2; mariposa 60 (10); pleno 2 de 90 y 3 de 50 (12); tubo de agua 24 y 19,4 (12); codo de agua 31 (12); caja del agua 35,8 (12); compresor 101 (12); bomba de dirección 33 (12); rodillo 41,7 (14); tapa baja de la correa 1 de 40,8 y 7 de 25,6 (10).
- Sin dato publicado: largo del alternador y del compresor, inyector, válvula PCV, bomba de dirección.

## Vigésima primera tanda: lo que quedaba del motor (29-12-2026)

- Sensor del cigüeñal: sitio de 13A-61 (figura D, desde 1993), forma de las fotos de 3SX y 3S Warehouse. Dos tornillos M6, cable y enchufe gris. El disco asoma tras la polea dentada. El bulto delantero del cárter baja a z = -72 / -80 (11E-6).
- Compresor: polea de 101,6 de diámetro mayor (Four Seasons 67485) en (237, -5). La correa de seis canales mide por fuera 1153,6; el catálogo da 45,5 pulgadas (1156).
- Correa de la dirección: iba cruzada, con las ruedas en mal orden. Arreglado, y `cinta()` ya no deja hacer una correa cruzada. Mide 946 por fuera y el repuesto 927 (Continental): el 2 % es error de las fotos.
- Protectores del escape: tornillos donde los ponen 15-26 y las fotos (dos delante, tres detrás).
- Pie del tubo de agua del valle, al machón trasero de la culata derecha. La curva del tubo sigue cerca del frente: 14-11 y las fotos la ponen más atrás, pero ahí choca con el valle de este modelo.
- Caja del filtro de aire como en 15-9: cuba baja con toma ovalada, panel plano, tapa inclinada y cuatro ganchos. Medidas, estimadas.
- 3D Builds: la mariposa ya se abre (junta `abre_mariposa`, de 0 a 74 grados); culatas con la última pieza corregida.
- `poses.js` espera a que la página cargue todas las piezas; antes sacaba solo las primeras.
- Sigue estimado: cuerpo y patas del compresor, fondo del alternador, válvula PCV, inyector por dentro, bomba de dirección, bobinas, recorrido de cables y mangueras.

## Vigésima segunda tanda: página más realista, pieza a pieza y combustión

- `realce_6g72.py`: parte los cantos vivos y guarda en cada punto la luz ambiente que le llega (embree). Lo llama `enciende_6g72.py`.
- `pagina_6g72.html`: tres modos (Motor, Combustión, Piezas), acabados con grano por tipo de material, sombras y colores de la pieza real; en «Ver el agua» siguen los colores de enseñar.
- Combustión: cilindro 1 cortado por el eje de sus válvulas. La presión sale de `fisica_6g72.js` a pedal a fondo; el movimiento del pistón y las válvulas es el del modelo. El gas, la llama y las motas son ilustrativos.
- Comprobación: `node prueba_pagina_6g72.js carpeta`.
- Sin probar en un teléfono de verdad. El visor aparte no cambia.
- «Transparente» y «Solo lo móvil»: los cuatro tiempos en los seis cilindros a la vez, con su número y color. Sólido solo el tren de pistones, levas, válvulas y bujías; ahí el motor se ve 60 veces más lento (25 en las otras vistas). El gas también se dibuja con el motor apagado, para aprender girando el volante.

## Vigésima tercera tanda: revisión pieza a pieza, arranque y sincronización

- Fotos de las 238 piezas sueltas; se rehicieron las más pobres.
- Arranque de reducción como la foto de https://www.stealth316.com/2-starter.htm (de un turbo, misma familia): tapa y caja de aluminio (`caja_arranque`, pieza nueva), cuerpo, nariz con ventana, solenoide al costado, dos bornes, patilla y cable. Piñón de 8 dientes y 28,2 de diámetro (Lester 17131, 1,2 kW, varias tiendas), antes 9. Largos, por la foto. Un anuncio da 98 entre tornillos y 72,9 de centrador; se deja 115 y el centrador va a 72,8.
- Sin fuente con medidas: termostato (plato, puente, cápsula, resorte y purga), sensor de leva y sensor de golpeteo. Forma corriente, estimada.
- Sincronización comprobada en `prueba_pagina_6g72.js`: 1-2-3-4-5-6 cada 120 grados, impares en la bancada de la pared y pares en la del radiador, admisión 16 APMS a 55 DPMI, escape 48 APMI a 15 DPMS (manual 11E-13 y https://www.stealth316.com/2-timing.htm), cigüeñal horario visto desde las correas. La chispa se dibuja unos 15 grados antes de arriba.

## Vigésima cuarta tanda: contraste con el corte del manual y fotos nuevas

- El corte 11E-7 puesto encima del modelo (escala por los cuatro centros de leva, error menor de 1 mm): tapas, admisión, bloque, cárter, escapes y varilla calcan. El dibujo da 542 de ancho y 573 de alto; los 584 x 610 del foro no encajan. Cerrada la duda del alto de las tapas: no se tocan.
- El arranque estaba en el lado contrario. Va en +y, el del radiador (11E-7, foto de la placa trasera del usuario y dueños en 3SI). Tornillos a 95,6, no a 115. Tapa, solenoide y bornes, medidos en el corte.
- Placa trasera completa (`placa_arranque`), calcada de la foto y llevada a mm con los agujeros del bloque (error de 1 a 7 mm). Grueso de 2, estimado. Sus dos tornillos no llevan rosca en el bloque.
- La tercera pata del banco pasa a -y, a dos roscas que ya tenía el bloque.
- Alternador rehecho con fotos de https://3swarehouse.com/product/dohc-alternator-mitsubishi-3000gt-and-dodge-stealth/ y https://www.stealth316.com/2-alternator.htm: ventanas, orejas a 125 grados, tapa trasera, enchufe, borne; bobinado aparte (`cobre_alternador`). Tamaño, el de catálogo de antes; el resto, a ojo sobre las fotos.
- Filtro MD136466: 82 x 80 (antes 68 x 85). Las tiendas dan de 82 a 86 de ancho y de 65 a 82 de largo.
- Tapa de la bomba de aceite con cinco orejas (11E-102 enseña el contorno); número y sitio, estimados.
- Medidas de https://size.name/en/cars/mitsubishi/3000gt/1954 (ficha de la carrocería Z15A, 6G72 de 24 válvulas): termostato 56 x 43 x 43 con platillo de derivación de 28; retén de levas 30 x 42 x 8; retén trasero 91 x 111 x 9 (la brida del cigüeñal pasa a 91); prensa del embrague 225 x 144 y tornillos a 247; válvula de admisión de 35. Los largos de válvula (106,2 y 105,3) ya coincidían.
- Esa ficha da el retén delantero de 37 x 50 x 6; el modelo lleva 45 x 62 x 8, de los datos del usuario. Sin resolver: falta la medida de la pieza real.
- Sensor de golpeteo con tuerca de 27 (dueños en 3SI; otro dice 22).
- Del 11E-102 faltan: tirantes de la caja de cambios (1 y 2), tirante del soporte del filtro (7), émbolo y muelle de alivio (16 y 17).

## Vigésima quinta tanda: radiador al frente, soportes del motor, ciclo real y sonido en vivo

- El radiador estaba del lado del salpicadero. Va en +y, delante del alternador y del múltiple delantero (foto del vano motor del usuario): boca de arriba en el extremo de la caja de cambios, boca de abajo, tapón y reserva en el de las poleas (lámina de mangueras). Batería, computadora, llave, depósito y filtro de gasolina pasan a -y; la masa va al tornillo de la campana.
- `soportes_6g72.py`: los cuatro apoyos del capítulo 32 del manual (32-3 a 32-7): soporte del motor de 1994 sobre los tres espárragos, soporte de la caja, topes de balanceo delantero y trasero, con su goma, casquillo, pernos, arandelas y topes con flecha. Bujes de los topes de 82,8 x 38 y 81,2 x 44 (https://madpolly.com, insertos de repuesto, visto en el buscador). Placa trasera de 163 x 102 y altura, medidas en las láminas con esa regla.
- Forma de las cuatro carcasas rehecha con las dos fotos de https://3swarehouse.com/product/engine-mount-housings-94-style/ (estilo 94+): la del motor, de aluminio, con pestañas y medallón; la de la caja, con reborde y tuercas soldadas; la trasera, silla de chapa con muescas; la delantera, tres patas en canal.
- Estimados: gruesos, ventanas de la goma, medidas de la placa de la caja, largo de las patas delanteras y sitio de los topes a lo largo del motor. La caja de cambios no está modelada: su horquilla cuelga de un brazo del banco (azul), como los postes.
- `fisica_6g72.js`: ciclo completo de 720 grados por cilindro (primer principio, Wiebe, gas por las válvulas como orificio, reglaje 11E-13), en una rejilla de vueltas y presión del colector que se interpola. Los seis cilindros se calculan por separado y cada explosión varía un poco. Avance: 5 de arranque y 15 al ralentí (manual 11-9); el resto del mapa, la duración de la quema y la variación, estimados. Sigue ajustado a 278 N·m a 4500 y 165 kW a 6000.
- `sonido_vivo_6g72.js`: el sonido se calcula en el teléfono (AudioWorklet) con los kg/s de escape y admisión de ese ciclo y tubos con rebotes. En «Motor» va a las vueltas reales; en «Combustión», cada suceso suena cuando el cigüeñal lento pasa por él. Tubos, silenciador y mezcla, estimados: falta comparar con una grabación de un 3000GT sin turbo. Las grabaciones viejas quedan de respaldo.
- Comprobación: `node prueba_fisica_6g72.js`, `node prueba_sonido_6g72.js`, `node prueba_audio_6g72.js carpeta` (y con `viejo`). Sin probar en un teléfono de verdad.

## Vigésima sexta tanda: computadora programable (ECU) y sus mapas

- `ecu_6g72.py`: ECUMaster EMU Black USB-C en lugar de la computadora de fábrica. Forma y medidas del plano y del CAD oficiales (https://www.ecumaster.com/products/emu-black/): 154 x 76,1 x 34,26. El CAD solo sirvió para medir; no va en el repositorio.
- Lleva enchufes de 39 y 24 vías, relés (principal, bomba, ventilador), seis fusibles y manguera de vacío: el sensor de presión del colector va dentro de la ECU. Estimados: fondo de los enchufes, caja de relés, sitio de la toma en el pleno y recorrido de los cables.
- El mazo sigue siendo un dibujo por ramales; no cable a cable. Pines en https://www.ecumaster.com/wp/wp-content/uploads/2020/05/EMU_Black_pinout.pdf. Sin sonda de banda ancha: la ECU admite también la de banda estrecha que ya lleva el motor.
- `fisica_6g72.js`: mapas de chispa y mezcla (6 x 4), corte, ralentí y octanos. El golpeteo sale de la integral de Livengood-Wu con la presión del ciclo; la ECU atrasa la chispa si pica. Inyector de 210 cc/min.
- Estimados: mapas de fábrica, temperatura del umbral de golpeteo (`T0`, ajustada para que con 91 octanos no pique de fábrica) y la fuerza según la mezcla. Es un simulador: los números no son un mapa para un coche de verdad.
- Los ajustes se pierden al cerrar la página.
- Sonido: ahora se abre solo dentro del toque; suenan las grabaciones hasta que el sonido en vivo avisa de que sale, y si nunca avisa siguen ellas. Prueba nueva: `node prueba_audio_6g72.js carpeta mudo`.

### Cables OEM: lo encontrado (1994 DOHC sin turbo, Federal)

- Computadora de fábrica: conector de 3 bloques y 2 filas (26 + 16 + 22 terminales). Lista completa en el manual, 14A-165 a 14A-169: https://www.stealth316.com/2-ecu-terminals.htm (imágenes `ecu_94-95_1` a `_5`).
  Inyectores 1-6: 1, 14, 2, 15, 3, 16. Transistor de encendido A, B, C: 10, 23, 11. Motor de ralentí A1, A2, B1, B2: 4, 17, 5, 18. Leva 68, cigüeñal 69, caudalímetro 70 (rearme 19), aire 52, barómetro 65, agua 63, mariposa 64, mariposa cerrada 67, velocidad 66, oxígeno 56, válvula de admisión variable 103, 109, 110, 111, ventilador 6 y 53, relé MFI 8 y 108, 5 V 61, corriente 12, 25, 60 y 62; el manual mide contra la masa del 26.
- Juego de cables de bujía: MD193980 (vendedores; sin catálogo oficial a la vista). Largo, grueso y color, sin fuente.
- Enchufes: leva/cigüeñal de 4 vías en fila, azul; mariposa de 4 vías, gris; transistor de 6 vías, negro; agua de 2 vías, ovalado (dueño de un 93 en el foro de HP Academy).
- Sin encontrar: número del mazo del motor. eBay, Nengun y PartsGeek no dejan leer sus páginas.
- Cables de bujía corregidos: torres desde la pared 1, 4, 2, 5, 3, 6 (bobinas 1-4, 2-5, 3-6), según las fotos de un 1995 sin turbo: https://supercar-engineering.com/rubberducky/3S/Maint/All/Plugs/index.html. Ya no atraviesan los capuchones ni se cruzan. Color gris oscuro, del cable original que sale en esas fotos; diámetro de 7, estimado. Bujía MS851336 (NGK) y junta del pleno MD143791, de la misma guía.
- Las tiendas de recambio oficial (parts.mitsubishicars.com, mitsubishipartswarehouse.com) no dejan leer sus páginas; en el buscador, MD193980 sale para 1993-1997.

## Vigésima séptima tanda: electromecánica

- Mapa de cables en la pestaña ECU: 21 piezas con su pata en la EMU Black, la de fábrica, valores del manual 1992-1996 (13A) y señal en vivo; cigüeñal, leva, bobinas e inyectores con su onda.
- Mazo: ramales nuevos a bobina, admisión variable (motor y sensor), solenoide del arranque, alternador, ventilador, bomba de gasolina y llave. Largos y recorridos, estimados.
- Admisión variable: caja y motor con sus dos enchufes, por la foto VICMotorConnections de Stealth316 (`tapa_pleno`, `motor_admision`); medidas estimadas. Las abrazaderas del respiradero van ahora dentro de `abrazaderas_aire`, por el tope de 512 archivos de 3D Builds.
- Plato del cigüeñal girado 24° respecto de la chaveta: cada aspa pasa de 5° antes a 45° después del PMS (stealth316.com/2-timing.htm; el dibujo de MaxxECU da 23,7°).
- Plato de leva: cuatro aspas (30, 30, 30 y 60°), por el dibujo y el osciloscopio de maxxecu.com/webhelp/trigger_system-mitsubitshi_6g72.html. Cuál de las dos vueltas es la del cilindro 1 sale de su nota «697° antes del PMS 1».
- Sin fuente: resistencia de las bobinas, momento exacto de inyección (Stealth316 tampoco lo sabe), carga de 3 ms, pata del sensor de golpeteo en la ECU de fábrica.
- Falta: el módulo puente de la admisión variable (a la EMU no le quedan salidas de dos sentidos), el embrague del compresor de aire y el presostato de aceite.
- La señal de 5000 vueltas para abrir la admisión es la de la prueba del manual (13A-133); la física del motor no cambia al abrirla.

## Vigésima octava tanda: tune-up y comparación con el manual

- Pestaña Tune-up: siete piezas de mantenimiento con sus kilómetros (`ecu.uso`, `TOCA` en `fisica_6g72.js`), cambio una a una o completo, siete pruebas de taller contra el rango del manual y curva de fuerza frente al motor nuevo. El desgaste cambia chispa, aire, mezcla, roce, calor y sonido. Kilómetros del manual (00-43), salvo filtro de gasolina y anticongelante, estimados. Cuánta fuerza quita cada pieza, estimado.
- La chispa base de 1993 en adelante no se ajusta (11-9): solo se comprueba, 5° ± 3.
- Contra el manual, en `prueba_fisica_6g72.js`: compresión, ralentí a -20, 0, 20, 40 y 80 °C, vacío, chispa e inyector al ralentí, ventilador.
- Corregido: ralentí en frío (13A, dato 22), ventilador por temperatura (13A, patas 6 y 53: lento a 95 °C, rápido a más de 105, apagado bajo 90), calor al agua a pocas vueltas, admisión variable con efecto en fuerza y sonido (cuánto, estimado).
- Piezas: émbolo y resorte de la válvula de alivio (11E-102, 16 y 17), módulo puente junto a los relés, cables del embrague del compresor y del interruptor de presión de aceite, que ya estaba (`sonda_aceite`). Medidas, estimadas. `abrazaderas_mariposa` va dentro de `abrazaderas_aire`, por el tope de 512 archivos.
- Falta: tirante del soporte del filtro (7 de 11E-102), tirantes de la caja de cambios (sin caja no tienen dónde ir), protector de calor en codo (solo sale en una foto, sin medidas) y comparar el sonido con una grabación real.

## Vigésima novena tanda: retén delantero y tirante del filtro

- Retén delantero: 37 x 50 x 6, no 45 x 62 x 8. Lo dicen la ficha de size.name y un listado de PartsGeek (37 x 50,2 x 6), y el corte 11E-6 medido a 600 ppp da 36,5 y 51. Va directo sobre un tramo redondo de 37 del cigüeñal; `casquillo_ciguenal` no existe en el corte y se quitó. El 44 x 60 x 7 de las tiendas (MD343563) es de cuatro cilindros.
- Pieza nueva `tirante_filtro` (7 de 11E-102, solo DOHC): forma del dibujo; dos M8 al bloque y un M6 al soporte. Medidas y sitio, estimados: los agujeros van donde el bloque tiene grueso para la rosca (14 y 20 mm).
- Protector de calor en codo: descartado. La lista del motor sin turbo (15-26 y 15-27) solo trae los dos protectores que ya están; los demás (D, E y F) son del turbo (15-23).
- Pruebas: física, sonido, audio, página, ciclo de válvulas, choques en marcha, roces y las del módulo, bien.
- Falta: tirantes de la caja de cambios (sin caja no tienen dónde ir) y comparar el sonido con una grabación real.

## Trigésima tanda: mapa real de la ECU y piezas de potencia

- Mapas de chispa y de mezcla de fábrica: solo aparecen los del 3000GT VR4 de 1995, con turbo (stealth316.com, 2-ignitionsystem y 2-fuelinjection). Del motor sin turbo no hay ninguno publicado. La fila de poca carga de ese mapa (31° a 2000) cumple el manual del sin turbo (30 a 50°, 13A-159) y es la que usa `SUELTO`. A fondo, la chispa y la mezcla siguen estimadas.
- El manual mide a 2000 vueltas sin carga; el modelo lleva siempre la de carretera. Sin ella da 30,9° y 3,2 ms (manual: 2,0 a 3,2).
- Dinamómetro: no hay gráfica de uno de serie. Los dueños cuentan de 150 a 190 hp en las ruedas; el modelo, 222 menos el 15 %, da 189.
- Tune-up tiene dos caras: Potencia (ocho piezas, `PARTES`) y Mantenimiento. Medidas por la tienda: colectores y escape (3SX). Por dueños: filtro. Calculadas: pistones y polea. Estimadas: levas y culatas.
- Falta: el dibujo 3D no cambia al poner una pieza de potencia, ni la apertura de las válvulas en Combustión con las levas 266/272. Turbo: sin hacer, pide presión por encima de la del aire en `CARGAS`.
- Piezas reales que se venden (`TIENDA` en la página; precios de diciembre de 2026). Los pistones Wiseco de catálogo para el 6G72 son de compresión 7,8 a 8,3: no sirven para subir fuerza sin turbo. Sin confirmar: un juego de 91,1 mm y compresión 10,5 u 11.

## Trigésima segunda tanda: piezas de potencia en 3D, Haltech Nexus S3, laptop y tablet

- `mejoras_6g72.py`: 29 piezas de las ocho mejoras, a `mejoras.json` (después de `enciende_6g72.py`). La página las carga al abrir Potencia o Piezas y saca las de fábrica (`quita`). Con las levas cambia la apertura de las válvulas; con la polea, la velocidad de los accesorios; con el escape, de dónde sale el humo. No están en 3D Builds: tope de 512 archivos.
- Comprobado: sin choques con lo de fábrica ni entre ellas; levas nuevas sin tocar la culata a 12 giros; válvula y pistón, 1,89 mm con levas y pistón de serie y 2,0 con los pistones de 11 (rebajes hechos con la carrera de las levas); bujía y domo, 3,7 mm.
- Estimado: diámetro y recorrido de colectores y escape, tamaño del filtro y de la polea, forma del domo.
- ECU: Haltech Nexus S3 (HT-213000), medida en el modelo 3D oficial; patas del plano HT-182200. Reparto de salidas y cuál enchufe es A o C, nuestro. Sin módulo puente ni caja de resistencias. NSP en laptop Windows; Haltech Connect en tablet o teléfono.
- Página: panel al lado en pantallas acostadas de 700 px o más; abajo en las demás. `prueba_pagina_6g72.js` lo mide a 1366x768, 1180x820 y 820x1180, y que cada mejora entre y salga.
- Corregido: retenes y tapas de leva de la culata izquierda salían encima de los de la derecha en la página y el visor (`enciende_6g72.py`, unión `giro`).
- Falta: probar en una tablet y una laptop de verdad; la curva de Combustión sigue siendo la de fábrica aunque haya piezas puestas.

## Trigésima tercera tanda: sonido comparado con un auto real y Combustión con tus piezas

- Grabación encontrada: Stealth R/T sin turbo (mismo motor), escape de serie, micrófono a 1 m de la cola, 2001 (https://suthnr.com/garage/mods/exhaust/index.html). No se guarda en el repositorio. Se compara con `apoyo_6g72/compara_sonido.py`, que saca las vueltas del audio y hace girar igual al modelo.
- Diferencia media por tercios de octava (63 a 4000 Hz), escape de serie: de 9,2 / 8,7 / 6,3 dB a 5,0 / 5,3 / 5,2 (ralentí / 1100-1900 / 2000 o más). Con escape libre, contra la del mismo auto con el del VR-4: de 6,7 / 6,6 / 5,9 a 6,5 / 6,6 / 6,1, casi igual. La grabación es de 8 bits, llega a 2900 vueltas y el escape VR-4 no es el de 3SX.
- Cambios: menos agudos y más graves, una bancada suena más que la otra y las explosiones al ralentí son menos parejas.
- Combustión: la curva es la del ciclo con tus piezas, mapas y octanos; en rayas, la de fábrica.
- Corregido: «Lista de piezas» no respondía (identificador repetido con «Poner todas»).
- `prueba_pagina_6g72.js` va en dos mitades: sin nada y con `pantallas`.
- Falta: sonido por encima de 2900 vueltas sin contrastar; tirantes de la caja (sin caja no tienen dónde ir); probar en una tablet y una laptop de verdad.

## Trigésima cuarta tanda: presentación, ECU para buscar potencia y caja de cambios por fuera

- Página: relojes de aguja, vistas rápidas, nombres sobre el motor, despiece animado, ficha del motor en pantallas grandes y banco de colores sobrios.
- ECU, hoja «Potencia»: chispa y mezcla a fondo con deslizador, E85 y búsqueda del mejor ajuste (`Motor.afina`). De fábrica, solo ajustando: 222 a 224 hp. Con todas las piezas: 276 con 91 octanos y 285 con E85 (efectos del E85, est.).
- `caja_6g72.py`: caja F5M33 por fuera; `engranes_6g72.py`: por dentro. 52 piezas: tres ejes, engranajes helicoidales, sincronizadores (39 y 36 dientes, 2ª de tres piezas), reversa, horquillas, rodamientos, diferencial y collarín.
- Fuente nueva: manual de cajas de Mitsubishi 1992-1996 en 3sx.com (22A-6, -12, -41, -43, -66, -78, -87, -95). Es la F5M33-2-SNQR, columna H: 3,090 · 1,833 · 1,217 · 0,888 · 0,741 · reversa 3,166 · final 4,153. Dientes, de Midwest Transmission y el catálogo KM.
- Escala del corte: 0,78 mm por punto, por el rodamiento del diferencial de 45 x 75 x 20. La caja mide 406 mm de largo, no 304.
- Estimados: cómo se doblan los ejes vistos de frente, módulos, 33° de hélice, radios menores, diferencial por dentro, dientes del manguito de 1ª y 2ª (42).
- Página: pestaña «Caja», con palanca, tres maneras de verla y tabla de relaciones; el panel de mandos se desliza a la derecha.
- La caja no está en el 3D Builds (tope de 512 archivos) ni en el visor.

Trigésima sexta tanda, turbo:
- `turbo_6g72.py`: dos TD04-09B, intercambiador, tubos, bajadas, aceite, filtros y los cables que cambian de camino. Lo monta `mejoras_6g72.py`; `python turbo_6g72.py motor.json stl...` mide los choques (queda en 0 salvo empalmes y tomas).
- Física: presión con retraso, tope de caudal 0,28 kg/s, calor del compresor, contrapresión, golpeteo y dos filas más de mapa. Con pistones de 8, inyectores de 360 y 69 kPa da 322 hp y 419 N·m; el VR-4 anunciaba 320 y 427. Las constantes del turbo son estimadas: se tocó el avance con carga, y se corrigió un fallo de chispa que contaba de más.
- Estimados: cajas de los turbos, recorrido de tubos e intercambiador, retraso, silbido y enfriamiento del aceite.
- Sin hacer: compresor mecánico y óxido nitroso; turbo único moderno; fuerza que aguantan la caja y el embrague.

Trigésima séptima tanda, piezas nuevas:
- La caja sale a su propia página (`enciende_6g72.py` escribe `caja.json`; la misma página la muestra sola con `solo: "caja"`). El motor queda con 260 piezas.
- Pestaña «Piezas nuevas»: 20 mejoras con Instalar, tabla de antes y ahora, botón para ver el motor como estaba y 14 juegos probados.
- `sl_6g72.py`: cigüeñal de 84 mm (3,3 litros), bielas forjadas, junta metálica y espárragos, volante ligero, radiador, enfriador de aceite y óxido nitroso de 75 hp. `turbo_6g72.py` y `mejoras_6g72.py`: turbos 15G, inyectores de 1000 y bomba grande.
- `prueba_juegos_6g72.js`: 9728 combinaciones (con `solo`, únicamente los juegos). De 245 hp con lo que se atornilla a 571 con 15G, E85 y óxido nitroso. Todo calculado, sin dinamómetro.
- `apoyo_6g72/potente_3d.py`: arma el 3D Builds con el juego de los 15G (511 archivos de 512, sin óxido nitroso ni cigüeñal largo).
- Estimados: caudal de los 15G (dato del vendedor), óxido nitroso, efecto del radiador, del enfriador y de la junta, y formas de las piezas de tienda.
- Sin hacer: compresor mecánico, embrague reforzado, diferencial autoblocante y bobinas (sin datos fiables); fuerza que aguantan bielas, caja y embrague; la caja en 3D Builds.

## Ronda 38: revisiones y pruebas

- Página: pestañas en dos filas en pantallas estrechas y panel con desplazamiento en teléfonos bajos. `prueba_tamanos_6g72.js` mide desbordes, tapados y textos cortados.
- Choques con el motor girando: solo los conocidos (roscas, dientes de correa, resortes y cable que no se deforman, tomas roscadas del aceite del turbo).
- 3D Builds: `apoyo_6g72/potente_3d.py` añade resguardos tras la revisión de seguridad (medidas estimadas, sin calcular): pantallas de calor, cincho del tanque, fusible, patas atornilladas, aro del embrague, rejilla del ventilador y botón de parada.
- Sigue faltando para un motor que se encienda de verdad: guardas de correas, escape al exterior, tanque a más de 1 m, desconectador de batería, base de acero, botella y válvulas del nitro, resistencia de bielas, embrague y caja. La página no lleva los resguardos.

## Ronda 39: cuánto aguanta

- `Fisica.resiste(curva)` y tabla «¿Aguanta?» en Piezas nuevas. Biela: fuerza máxima del ciclo entre el cuello medido en la malla (158 y 302 mm²); límites de 550 y 1080 MPa, estimados; sin fatiga ni golpeteo. Embrague: de fábrica patina cerca de 380 N·m (calculado).
- Pieza 21: embrague Exedy 05800 (2136 libras, 40 % más que el original, 264 lb·pie, 225 mm: https://www.beefcakeracing.com/exedy-05800/). Se supone que las 2136 son libras; la página no dice la unidad. Colores y diafragma, estimados. Con los 15G a más de 530 N·m patina también.
- Caja F5M33: no hay límite publicado; la tabla solo dice cuántas veces la fuerza de fábrica recibe. www.dsmtuners.com y www.realstreetperformance.com responden 403: no insistir.
- Corregido: instalar piezas antes de terminar la carga sacaba «No se pudo cargar el motor».
- La ronda 38 decía que al nitro le faltaban botella y válvulas: en la página ya están; en 3D Builds no hay nitro. Falta su válvula de alivio con salida al exterior.
- Falta: tirantes de la caja de cambios (1 y 2 de 11E-102), que ya tienen dónde ir en la página de la caja.

## Ronda 40: fiabilidad y potencia

- Cuatro piezas más (25): embrague South Bend K05048-SS-TZ (460 lb·pie en frsport.com, 450 en otra tienda; se usa 450), espárragos ARP 207-5801, correa Gates T195RB y protección por niveles de la ECU.
- `Motor.vigila`: aceite, agua, metal y mezcla; primero quita el turbo y limita a 3500, y apaga sin aceite o con el agua hirviendo. Umbrales estimados. Bancada y correa no cambian ningún cálculo.
- Juegos: 17. Antes, en siete patinaba el embrague y no se decía; ahora cada uno enseña su punto débil y lo que recibe la caja. La polea de aluminio sale de todos (sin goma contra vibraciones).
- Fiables: sin golpeteo, bielas y embrague con margen y metal bajo 118 °C. 274 hp sin turbo; 362 hp con 15G a 8 libras y 91 octanos; 351 con 3,3 litros. No hay cálculo de fatiga, culata, bloque ni caja.
- Probada y descartada: menos presión a medias vueltas; el par máximo cae a 6000, junto a la potencia, y no baja.
- Sin datos para el 6G72: amortiguador Fluidampr o ATI y bobinas por cilindro. www.mvpmotorsports.com responde 403.
- 3D Builds no lleva estas piezas.

## Ronda 41: acelerador electrónico

- Pieza 26, `dbw_6g72.py`: mariposa Bosch de 68 mm con su motor y engranajes, adaptador, pedal en un pie de banco, tapones, puente de agua y mazo propio; una versión para el motor sin turbo y otra con turbo. Choques: `python dbw_6g72.py motor.json stl4 stla stl3 aspirado|turbo`.
- El juego existe para el 3000GT: https://outsidergarage.com/products/mitsubishi-3000gt-complete-dbw-conversion-kits. El adaptador solo se anuncia para el VR-4 (https://outsidergarage.com/products/mitsubishi-6g72-vr4-dbw-adapter): preguntar si calza en el SL.
- La Nexus S3 mueve la mariposa sin caja aparte, 5 A máximo: https://support.haltech.com/portal/en/kb/articles/nexus-s3-and-s2-ecu. Patas: ronda 42.
- Boomslang BF25076-2500 es para la Elite 2500 y el VR-4 1994-95; con la Nexus S3 hay que cambiar patas.
- No suma caballos. En `fisica_6g72.js` la ECU cierra la mariposa cerca del corte en vez de cortar la gasolina; oscila unas 370 vueltas y no se logró menos con anticipo ni con integral (mide `rpm` con el retraso del múltiple).
- Estimado: diámetro de boca 65,5, engranajes, pedal, reposo a 7° y aire de ralentí. Bosch no publica la de 68 en la hoja usada.
- Bobinas por cilindro: sí hay juego para el 6G72, con bobinas del R35, https://outsidergarage.com/products/mitsubishi-6g72-r35-gtr-ignition-coil-conversion-kit (la ronda 40 decía que no). Sin modelar.
- 3D Builds no lleva esta pieza.

## Ronda 42: datos reales del acelerador electrónico y del corte

- Mariposa rehecha con el plano acotado de la Bosch 0 280 750 156 (https://www.nukeperformance.com/product.html/bosch-throttle-body-68mm). Largo 63,4 y boca 76,8: medidos a escala, sin cota. El enchufe mira de lado, sobre el motor.
- Reducción 20,68, contada por R. N. K. Loh (https://file.scirp.org/pdf/ENG_2013071509461423.pdf); reposo a unos 7,5° y respuesta en 100 ms, del mismo artículo. El reparto 47/10 y 44/10 es calculado.
- Error corregido: el motor de la mariposa iba en las patas del motor de ralentí, que solo conectan a masa. Va en A21 y A22 (puente H). Señales: C10, C15, C16, C17; plano HT-182200 (https://merchandising.demon-tweeks.com/DT/product-images/custom-forms/hal_ht-182200_quick_start_guide.pdf).
- Hay dos versiones de la mariposa, con las patas 2 y 3 al revés. El conector del pedal, del esquema de Outsider Garage (es el del Nissan 350Z).
- Corte de gasolina a 7300, no 7200 (https://www.stealth316.com/2-rpmfuelcut.htm): medido en el DOHC con turbo; del SL no hay medida.
- Corte con la mariposa: vaivén de unas 50 vueltas, antes 370. `tope()` calcula la presión que hace falta para la aceleración que se quiere.
- Siguen estimados: medidas del pedal, caudal de la bomba de serie (140 l/h; nadie lo publica), resistencia de la biela de serie, reparto del calor, ganancia de las culatas, carga de la bobina y motor de arranque (1,2 o 1,4 kW según la tienda).

## Ronda 43: la transmisión sale del motor

- El usuario notó la página pesada y pidió quitar la caja, que ya tiene su página. `enciende_6g72.py` deja fuera de `motor.json` las paredes de la caja, sus tornillos y palancas, su soporte, su brazo, su goma y su poste. El brazo pasa a `caja.json`. El embrague y el volante se quedan: van atornillados al cigüeñal.
- La masa de la batería iba a la campana; ahora va al agujero de al lado, en el ala del bloque (`electrico_6g72.py`). En el coche va a la caja.
- Baja de 18,6 a 17,8 MB y de 260 a 254 piezas: poco. Lo que más pesa es el panal del radiador, el bloque y las culatas.
- Bobinas por cilindro y caja de corriente PD16: `bobinas_6g72.py`, a medias y sin conectar a la página. Falta comprobar choques tras girar las bobinas traseras, sus filas de cables y la lista de opciones para simplificar el cableado.

## Ronda 44: el motor dentro del carro de vidrio, y páginas más ligeras

- Vista «En el carro» en `pagina_6g72.html`, con `carro.json`, que solo se baja al elegirla. La hace `carro_6g72.py <ejemplos de claude/admiring-gauss-943f46> motor.json salida cache`: necesita las fuentes de chasis, subchasis, suspensión y cables de esa rama (`git worktree add`). 11,1 M de triángulos pasan a 0,78 M a la vista; los 1077 puntos de soldadura quedan fuera.
- Ejes: carro = (−460 − y, x − 100, z + 275). El lado izquierdo del chasis se dibuja como espejo del derecho cuando son iguales.
- Se mudan solo en esta vista (`MUEVE`): radiador +50, −5, +130; caja del filtro −14, +330, −46; batería, relés y ECU. Alturas y sitios finos estimados. Los tubos de escape del banco se esconden: cruzan el travesaño n.º 2 y el larguero.
- `aprieta_6g72.py` aprieta los JSON sin quitar triángulos (rejilla de 0,02 mm): motor 17,8 a 12,4 MB, piezas nuevas 12,4 a 8,7, caja 4,3 a 2,9, carro 10,5 a 7,4. Los programas de Python leen los JSON sin apretar; a la página van los apretados.
- three reutilizaba el programa del motor para el vidrio: hace falta `customProgramCacheKey`.
- Cruces que siguen, motor contra carro: `tope_trasero` con el travesaño n.º 2, la cremallera y sus tuberías; `soportes_motor`, `gomas_motor` y `tornillos_exterior` con el travesaño n.º 2; `soporte_motor` con la chapa interior izquierda; `carter` y `aceite` con la barra estabilizadora; `tubos_direccion` con el travesaño n.º 2; `tubos_compresor` con la caja del faro izquierdo; `cable_acelerador` con el capó interior; batería con la torre derecha y el resonador; manguera de aire con la del respiradero; radiador con sus soportes.
- Falta: ruedas y llantas, vidrios, faros y calaveras, defensas, alerón, interior, escape hasta atrás, tanque y líneas en su sitio, bandeja de batería (MB640900), depósito de anticongelante en su sitio, caja de cambios puesta.
- La página no bajaba la nitidez si un cuadro tardaba más de 1 s; ahora cuenta hasta 4 s.
