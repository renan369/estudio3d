# Errores ya cometidos

Leer antes de cambiar los scripts o de medir una foto. Al arreglar un error, añadir una fila **y** una prueba que falle sin el arreglo: la fila explica, la prueba impide que vuelva. Si un error de aquí reaparece, la prueba no lo cubría: ampliarla.

| Qué pasó | Causa | Regla |
|---|---|---|
| Un texto restado o unido borraba la pieza sin avisar | Blender crea las letras con las caras sueltas | Soldar mallas convertidas; `_booleana` da error si la pieza se pierde |
| `MANIFOLD` cortaba mal sin avisar | malla abierta, invertida o en espejo | Pasar por `_maciza`; si no, `EXACT` |
| `import bmesh` fallaba | se importó antes que `bpy` | `bpy` siempre primero |
| Las piezas gruesas medían de más en la foto | la cara de arriba está más cerca de la cámara | Dar `--espesor` |
| La sombra se medía como pieza | metal gris sobre hoja blanca | `_sombra_gris` la separa si la cara es pareja; mejor hoja de color. Mirar `_revision.png` |
| Al quitar la sombra se mordía el bisel | bisel y sombra tienen tonos parecidos | Si el borde es ambiguo, no recortar y avisar |
| Agujeros 1 mm más grandes | su pared refleja la hoja y se corregía dos veces | Un agujero que ya se ve redondo no se corrige |
| Contaba 22 dientes donde había 20 | ruido del borde | Contar por frecuencia y comprobar en la foto |
| El engranaje fallaba con 40 dientes | redondeo de la raíz sobre tramos sueltos | Flanco y tramo radial en una sola curva |
| Se culpó al lector de no ver la hoja | la foto de prueba la tenía cortada | Mirar la imagen antes de tocar el código |
| Un arreglo arreglaba un caso y rompía otro | se probó solo con un ejemplo | Repetir todos los casos tras cada cambio, con otras fuentes, tamaños y colores |
| Un error de `yt-dlp` se escapó | hay varias clases: `DownloadError` no cubre `ExtractorError` | Atrapar la clase base, `YoutubeDLError` |
| YouTube pide «confirmar que no eres un robot» | rechaza conexiones de la nube | No saltárselo; usar la computadora de la persona o pedir el archivo |
| Medir con sombra mejoró, pero los agujeros limpios empeoraron (12,0 → 12,4) | el método nuevo se aplicaba también donde no hacía falta | Comparar antes y después también los casos que ya iban bien |
| La rosca no se tallaba, sin avisar, en muchas medidas | OpenCascade falla al restar hélices | Sumar el filete como cuerpo aparte y comprobar su volumen |
| La rosca salía 0,2 mm corrida | `Pos * Plane * cara` no quedó donde el camino del `sweep` | Barrer en el origen y mover el resultado; mirar un corte |
| Las cabezas de tornillo parecían abombadas | el suavizado de 40° se comía el chaflán de 30° | `pieza` marca arista desde 20° |
| Una imagen se guardó con el nombre de una pieza | variable reutilizada en un bucle | No repetir nombres de argumentos en los `for` |
| Una librería útil bajaba de versión el CAD | pide un build123d más viejo | `uv pip install --dry-run` antes de instalar |
| Wikimedia responde 429 | demasiadas descargas seguidas | No insistir; usar otra fuente |
| `animar(..., "LINEAR")` aceleraba y frenaba igual | Blender ignora la preferencia al crear las claves por código | Poner la interpolación en cada clave |
| En vertical la pieza se salía por los lados | `camara` solo miraba el lado ancho | Usar el ángulo del lado corto |
| El agua y el humo de Blender cerraban el programa | Mantaflow viene roto en `bpy` 5.2 y 5.3 (`setConst`) | Usar `fluidos.py`; al subir de versión, volver a probarlo |
| El agua crecía un 30 % | las partículas se apiñaban y solo se corregía la falta | Corregir la densidad en los dos sentidos |
| El humo se comprimía junto a los bordes abiertos | media presión en la cara del borde | Probar que la divergencia queda casi en 0 |
| La tela se arrugaba como coral | la distancia consigo misma era mayor que sus cuadros | Atarla al tamaño del cuadro |
| Un cuerpo blando quedaba aplastado en suelos finos | Blender supone 20 cm de grosor por dentro | `thickness_inner` de 2 cm en `obstaculo` |
| Un blando firme se hundía si su malla era fina | los muelles son por arista | Mover una jaula de 64 puntos, no la malla |
| Los rayos X tapaban lo de dentro en un bloque de motor real | se sumaban decenas de paredes | Solo cuentan las dos primeras |
| El bloque de 3D Builds no se podía leer | los STL grandes van en `indexed-stl`, no en base64 simple | `_stl` lee los dos; probar con archivos reales, no solo propios |
| Un STL de 60 mm entraba midiendo 60 m | el STL no guarda la unidad y Blender supone metros | `importar` supone mm y admite `unidad` |
| Un conjunto STEP entraba como una sola pieza gris; al separarlo, las de un subconjunto caían fuera de sitio | cada pieza guarda su posición respecto a su subconjunto | `_hojas` acumula las posiciones |
| El personaje llegaba a Unity sin esqueleto y las ruedas quietas | solo se exportaba la malla, no lo que la mueve | `_con_ejes` añade ejes, padres y esqueletos |
| La madera llegaba blanca a los videojuegos | fuera de Blender no existen los materiales procedurales | `_horneados` los convierte en imágenes mientras se exporta |
| La veta cruzaba las patas de la mesa | iba siempre a lo largo de X | `_vetas` la pone a lo largo de cada pieza |
| Faltaba ffmpeg y se sabía al final, con todo calculado | se llamaba al terminar | Comprobar los programas de fuera antes de empezar |
| El metal salía casi negro en fondo oscuro | refleja lo que tiene delante, y delante había suelo oscuro | Paneles que solo se ven reflejados, cerca y hasta el suelo |
| La correa saltaba hacia atrás una vez por diente | se mezclaba el final del paso con el comienzo, no con el siguiente | La última posición es un paso entero; lo encontró `choques` |
| Una correa tardaba 35 s en hacerse | restar dos contornos de cientos de puntos, y `extrude` buscando caras que unir | Cara con el hueco puesto y `Solid.extrude` |
| En la silla exportada, unas piezas llevaban la imagen de otras, aunque las medidas daban bien | al borrar una capa UV, Blender sigue usando la vieja | `update_tag()` después; probar con varias piezas y **mirar** el archivo ya importado |
| En `chasis_3000gt.py`, una chapa cerrada salía abierta en un solo punto | el fin de la vuelta era `a + (b - a)`, a 1e-14 del principio, y el triangulador hacía dos vértices | Copiar el extremo exacto en `_densa`; lo encontró la comprobación de malla abierta de `carroceria_3000gt.py` |
| Se pisó una línea de código al cambiar otra con `sed` por número | el archivo se había corrido con un cambio anterior | Reemplazar por texto exacto y exigir que aparezca una sola vez |
| Un nervio con agujeros dentro se descartaba con un aviso | `panel` no admitía agujeros dentro de un nervio | Ya los admite si caben enteros en la parte alta (`Travesaño delantero inferior`). Si no caben, hacer el relieve en `f`, con `lineas` en sus bordes (ver `discos` en `salpicadero`) |
| El borde de un panel nuevo asomaba por otro que se curva (torre trasera sobre el paso de rueda) | el desfase se calculó para la mitad de la altura y con otra curva | Calcular la orilla con la misma función que la pieza sobre la que se apoya (`sobre` y `ARCO_IN` en `pasos_de_rueda`) |
| Comparar con una lámina por distancia entre líneas daba casi lo mismo en el modelo viejo y en el nuevo | con tantas líneas siempre hay una cerca | Comparar el mismo detalle (agujero, nervio) en la lámina y en el modelo, resolviendo la cámara |
| Detalles colocados con una sola foto quedaron 35-55 mm bajos | una cámara sola cambia profundidad por altura, y el vano de esa foto tenía agujeros soldados | Ajustar a la vez las cámaras de varias fotos y autos, triangular cada detalle y mirar el modelo encima de la foto |
| Un punto mal emparejado repartía su error por toda la lámina | la cámara se resuelve con todos los puntos | Resolver quitando un punto cada vez: si el error de los demás baja mucho, ese es el malo (el agujero del pilar central: de 20 a 9 mm). Mirar el resultado: el emparejado también puede estar mal |
| Nervios más hondos de lo que una chapa aguanta | profundidad puesta a ojo | `panel` limita el alto a 0,27 del ancho (`_ancho`) |
| La malla del chasis se separaba hasta 20 mm de la superficie calculada | rejilla de 60 mm en curvas y nervios que pedían más | `panel` parte las aristas que se separan más de `CUERDA` (0,5 mm). El punto nuevo no puede caer pegado a otro: salían triángulos sin altura y la malla se abría |
| Cuatro chapas quedaron abiertas y el script terminó bien | `comprobar` solo lo imprimía | Ahora es un `assert`, y también revisa caras al revés |
| El doble piso tenía 44 mm de hueco en vez de 75 y un travesaño flotaba a 50 mm del salpicadero | solo se comparaban vistas en perspectiva, que no enseñan huecos | Cortar el modelo por el mismo plano que las secciones del manual (láminas 1-9, 1-19 y 4-94) y ponerlos lado a lado |
| Unas 170 uniones entre chapas se cruzaban y el aviso de la herramienta CAD solo enseñaba 60 | la lista viene cortada en las peores | Contar todos los cruces con `BVHTree.overlap`. `separa` los aparta 2 mm como mucho: con 6 mm las chapas a la vista se ondulan |
| Agujeros simétricos de un `perfil` quedaban corridos hacia un lado | el avance cuenta los escalones de la pieza, así que el centro no está en el semiancho | Medir desde la mitad del avance (`medio` en `largueros_delanteros`) o dar el agujero como (x, y, z, radio) |
| El piso del asiento trasero estaba hasta 50 mm bajo y sin su rampa | el perfil se dedujo del larguero | Seguir en la foto los bordes rectos de los nervios: cada uno está en un plano y = constante, así que cortar el rayo de la cámara con ese plano da el perfil (`ZC` en `piso_trasero`) |
| Al mover un agujero medido en foto falló `comprobar` en el punto 36 | el punto estaba en `PUNTOS_B` como si fuera cota del manual, y era una estimación | Mirar la lámina antes de tocar el punto o el `assert`; anotar junto al punto cuándo no lleva cota |
| El subchasis «encajaba» en planta pero sus casquillos quedaban de 2 a 21 mm sin apoyar | `comprobar` solo medía x e y, y dejaba fuera la placa del extremo porque chocaba | Medir también el hueco en altura con un rayo desde la boca del tubo, y arreglar la pieza que choca en vez de excluirla (`comprobar` en `subchasis_3000gt.py`) |
| Las chapas del subchasis se metían en sus propios casquillos | solo se buscaban choques contra el chasis | Comprobar también las piezas del conjunto entre sí; `abraza` amolda la chapa al collar |
| Dos pernos del bastidor estaban repetidos y 60-90 mm fuera de sitio | se colocaron por una vista en perspectiva sin ver que eran los de la lámina 1-13 | Antes de añadir un detalle, buscarlo en las piezas que ya existen |
| Un nervio parecía roto en la comparación con la foto y se le cambió el signo por error | `foto.pinta` ordena los triángulos por distancia media y mezcla chapas casi pegadas | Decidir con `cruces` o midiendo la malla, no con esa imagen; en un panel `f(y, z)` el alto negativo va hacia la cabina |
| Los tornillos traseros del subchasis se cruzaban 12 mm y otros atravesaban chapa sin agujero | la tornillería quedaba fuera de la comprobación | `comprobar` mira cada tornillo contra el resto del conjunto; solo se libra su propia tuerca |
| El despiece salía armado | `matrix_world` no se entera de un `location` recién puesto hasta que se actualiza la escena, y al girarlo se perdía | Guardar la traslación y componer la matriz entera de una vez (`despiece` en `suspension_3000gt.py`) |
| Al mostrar solo el eje delantero salían bujes sueltos del trasero | piezas de los dos ejes con el mismo nombre se juntaban en una | `registra` da nombre aparte a las de atrás; `comprobar` mira las dos |
| Mancha blanca en una esquina con cámara baja y muy de lado | se veía el mundo por el borde del fondo de `estudio`, no una luz | Cámara con más parte en -Y: la dirección (-1, -.6) no llega al borde, (-1, -.35) sí |
| En 3D Builds decenas de piezas salían «con huecos» o «al revés» y en el render no | las mallas de revolución y las de CAD repiten los vértices de la costura, y el espejo o el perfil invertían caras | `exporta` en `suspension_3000gt.py` suelda y orienta antes de aligerar; comprobarlo con `model.build` del diseño antes de subirlo |
| El travesaño delantero salía con dientes de sierra en un canto | el fondo de `embutida` subía 60 mm en 8 mm con triángulos de 26 mm | Subida más larga y `paso=13`; mirar de cerca por debajo (`suspension_3000gt.py ... abajo`) |
| La suspensión y el subchasis no casaban al juntarlos: cada uno llevaba sus travesaños | dos sesiones modelaron la misma pieza | `suspension_3000gt.py` toma los de `subchasis_3000gt.py` y su `comprobar` falla si algo los atraviesa |
| Un tubo hecho con `fundido` salía «roto» en 3D Builds (aristas de cuatro caras) | el redondeo del borde era mayor que la pared: el hueco dejaba un filo de grosor cero | Redondeo menor que la pared en el extremo abierto (`base` en `coilover_delantero`); prueba: ninguna arista con más de dos caras |
| El asiento trasero, su rampa y el travesaño quedaron unos 100 mm adelantados aunque tres fotos «coincidían» | todas las cámaras se ajustaron con el mismo travesaño, y su sitio (centro en x = 2140) era una lectura mala | Antes de usar una pieza como ancla, situarla en una planta acotada (2-32), escalada con sus propias cotas, y comprobar con fotos que no usen esa ancla (las de los bajos) |
| Una línea oscura de la foto dio una altura 100 mm baja | era una sombra: se mueve con la luz y no con la chapa | Triangular agujeros, tuercas y cantos, o comparar parches de chapa entre fotos (barrido de alturas); descartar líneas que cambian de vecino entre una foto y otra |
| El larguero trasero quedó 20-30 mm hacia dentro y sus pernos asomaban por el costado | la calibración de la planta 2-32 se enganchaba a las líneas gruesas de cota y no a los puntos | Buscar el centro del punto (erosionar hasta que la línea desaparezca), corregir con cada punto acotado y promediar los dos lados; luego ver el modelo sobre la foto |
| Unas tuercas de la foto parecían los pernos del subchasis, pero 60 mm fuera de sitio | eran las articulaciones de los brazos, a z = 100 y no a 240 | Triangular con dos fotos y mirar la altura antes de decidir qué pieza es |
| Quieta, la suspensión pasaba `comprobar`; al subir la rueda la estabilizadora trasera no llegaba y varias piezas chocaban | puntos de giro estimados que solo se miraron en reposo: palanca de 30 mm, dirección 60 mm alta (4° de convergencia) y brazo auxiliar 18 mm alto | `recorrido_3000gt.py`: mover todo el recorrido y buscar choques antes de dar por buena una suspensión; sale con error si algo choca |
| La pestaña de 3D Builds dejaba de mover piezas sin dar error | solo admite 40 `moves`; lo dice como aviso, no como error | Un `move` por conjunto rígido, y lo que se deforma, en tramos con uniones `follows`; prueba: `model.build` sin «leaves out» |
| Al cambiar los travesaños supuestos por los reales volvieron los choques al mover | los puntos de giro se habían ajustado a la pieza supuesta, y la prueba solo miraba el lado derecho | Repetir `recorrido_3000gt.py` cada vez que cambie una pieza vecina; ahora prueba los dos lados, porque el subchasis no es simétrico |
| El coilover y sus cables atravesaban el larguero y ninguna prueba lo decía | `comprobar` no carga el chasis | Tras mover algo cerca de la chapa, cruzar la suspensión con `chasis_3000gt.PIEZAS`; la vista «montada» lo enseña |
| Los puntos de soldadura del maletero caían en el hueco del larguero y sus pestañas quedaban 5-10 mm bajo el piso | nadie medía la distancia entre chapas «soldadas»: las pruebas de choque solo ven las que se cruzan | Tras mover un larguero, lanzar rayos arriba y abajo cada 8 mm y comparar piso y pestaña; los puntos, en el centro de la pestaña |
| En `conectores_3000gt.txt`, unos 45 pines llevaban el color del cable de al lado | en los diagramas la etiqueta va a la izquierda de su cable, y se leyó la de la derecha; además se mezclaban versiones (con y sin alarma, California, otros años) | Leer cada conector en todas las láminas donde sale y comparar: si dos no coinciden, ampliar. Mirar el título de la lámina (versión y año) antes de copiar un pin |
| Los cables de audio acababan en el aire | el manual no les da código, y `terminal` solo ponía punta a los que tienen | Clase `din` y `antena`: clavija en las dos puntas. `define` exige que cada código del manual esté en el modelo o en `NO_LLEVA` |
| Al reexportar un diseño de 3D Builds, todos los STL salían distintos aunque nada había cambiado | 3D Builds guarda las normales a cero y pasa a `indexed-stl` los de más de 4 MB; los `.step.txt` cambian fecha y números de orden | Poner las normales a cero y compactar igual antes de comparar los sha256: así solo se envía lo que cambió |
