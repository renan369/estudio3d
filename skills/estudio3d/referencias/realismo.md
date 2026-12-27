# Realismo: guía de consulta

Leer la sección que toque; no hace falta entera.

## Antes de modelar

- Objeto real: buscar una foto de lado o de frente sin recortar y abrirla. Quedarse con un solo diseño; no promediar varios.
- Anotar de 5 a 8 proporciones medidas en la foto: posiciones, **grosor** de cada parte y cuánto **sobresale** cada una. El tamaño real sale de datos publicados, nunca de una imagen generada.
- Escala de control: puerta 2,03-2,13 m · ojos de un adulto 1,6-1,7 m · mano 8-10 cm de ancho · ladrillo 6,5 × 21,5 cm · coche 1,4-1,6 m de alto.
- Parece juguete si: las piezas son láminas de grosor constante, los botones y ranuras son más grandes que en la foto, o las partes se tocan sin radio, escalón ni junta.

## Modelado mecánico

1. Volúmenes grandes. 2. Cortes (`restar`, `unir`). 3. `biselar` al final. 4. Detalles repetidos.

| Canto | Ancho |
|---|---|
| Cuerpo principal | 2-5 mm (muebles, máquinas: hasta 20) |
| Pieza pequeña, tornillo | 0,5-1 mm |
| Collarín, junta fina | 0,1-0,3 mm |

- La herramienta de corte debe atravesar de sobra: si acaba justo en una cara, quedan astillas.
- Si el bisel no aparece, alguna pared o ranura mide menos del doble de su ancho.
- Las líneas de panel van donde habría una unión real: tapas, cambios de material, acceso a mantenimiento.
- Dejar zonas lisas. El detalle agrupado se lee; repartido por igual es ruido.

## Materiales

- El metal es 0 o 1, nunca intermedio. La pintura no es metal aunque cubra acero.
- Los colores muy saturados o negro puro no existen: entre `#1e1e1e` y `#f0f0f0` en no metales.
- El microdetalle va en el brillo (`variacion`) antes que en el relieve.
- `desgaste`: 0,2 usado con cuidado · 0,5 herramienta de taller · 0,9 abandonado (desconcha también las caras). `borde` = 2-3 veces el bisel. Solo donde haya roce, contacto o intemperie: no en todas las piezas.
- Vidrio de color: `densidad`, no `tono` a secas. Pared fina 60-100; bloque macizo 15-30.
- Rugosidad: cromo 0,03 · metal pulido 0,1-0,3 · cepillado 0,4-0,6 · plástico 0,3-0,6 · piel 0,4-0,6 (labios 0,4) · madera 0,5-0,7 · goma 0,7-0,9 · hormigón 0,8-0,95.
- Texturas de imagen: el color en sRGB; rugosidad, metal, normales y altura en Non-Color.

## Luz

| Escena | Punto de partida |
|---|---|
| Producto | `estudio(tema=...)` según el material dominante |
| Metal, vidrio | Lo que se ve es el reflejo: paneles grandes, y algo oscuro alrededor que marque el contorno |
| Exterior | `cielo_real` a 8-25° de altura, o `hdri` |
| Lámpara, vela, pantalla | Mundo a 0,1-0,2, sin contraluz, y que mande la luz del objeto |
| Interior | Empezar por ventanas y lámparas; el relleno, al final |

- La principal, a 30-60° de la cámara y por encima. De frente aplana como un flash.
- Luz grande y cerca = sombra suave y forma. Pequeña = textura y dureza.
- El ojo va a la zona de más contraste. Si no es el sujeto, oscurecer lo demás antes que aclarar al sujeto.
- Tonos: vela `#ffcb95` · bombilla `#ffedcb` · atardecer `#ffedd2` · mediodía `#ffffff` · nublado `#f9f9ff` · hora azul `#e7f3ff`. Cálido en la principal y frío en el relleno da profundidad.

## Revisar el borrador

En este orden, y arreglando lo primero que falle antes de seguir:

1. `superpuestas()` sin parejas inesperadas.
2. `render(..., arcilla=True)`: ¿se entiende la forma y hay degradado de luz a sombra? Un fallo de forma no se arregla con materiales.
3. En miniatura: ¿se ve primero el sujeto? ¿Se separa del fondo también en gris?
4. Al 100 %: cantos con brillo, sombras de contacto pegadas al suelo, letras legibles, nada negro que deba reflejar.
5. `revisar(ruta)` sin fallos.

Cambiar una sola cosa por vuelta (material, luz **o** cámara). Si tras cinco vueltas no mejora, el problema es de forma o de referencia.

| Se ve | Causa habitual |
|---|---|
| Manchas negras | Caras en el mismo plano → `superpuestas` |
| Vidrio negro | Toca otra cara, o la malla está abierta |
| Metal negro o plano | No tiene nada que reflejar: luces más grandes o `hdri` |
| Todo parece plástico | Misma rugosidad en todo; falta `variacion` y relieve |
| Plano, sin volumen | Luz frontal o demasiado relleno |
| Puntos blancos | Pocas muestras con vidrio o luces diminutas |

## Fuentes

Resumen propio, sin código copiado, a partir de estas skills (MIT, salvo marso-skills, Apache 2.0): roble3/cc-blender-skill, scenario-labs/skills, el4cteo/blender-skills, arjun988/blender-skills, earthtojake/text-to-cad, calesthio/generative-media-skills, mxr-software/marso-skills.
