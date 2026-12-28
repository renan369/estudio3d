# Errores ya cometidos

Leer antes de cambiar los scripts o de medir una foto. Al arreglar un error, añadir una fila **y** una prueba que falle sin el arreglo: la fila explica, la prueba impide que vuelva. Si un error de aquí reaparece, la prueba no lo cubría: ampliarla.

| Qué pasó | Causa | Regla |
|---|---|---|
| Un texto restado o unido borraba la pieza sin avisar | Blender crea las letras con las caras sueltas | Soldar mallas convertidas; `_booleana` da error si la pieza se pierde |
| `MANIFOLD` cortaba mal sin avisar | malla abierta, invertida o en espejo | Pasar por `_maciza`; si no, `EXACT` |
| `import bmesh` fallaba | se importó antes que `bpy` | `bpy` siempre primero |
| Las piezas gruesas medían de más en la foto | la cara de arriba está más cerca de la cámara | Dar `--espesor` |
| La sombra se medía como pieza | metal gris sobre hoja blanca | Hoja de color y luz difusa; mirar `_revision.png` |
| Agujeros 1 mm más grandes | su pared refleja la hoja y se corregía dos veces | Un agujero que ya se ve redondo no se corrige |
| Contaba 22 dientes donde había 20 | ruido del borde | Contar por frecuencia y comprobar en la foto |
| El engranaje fallaba con 40 dientes | redondeo de la raíz sobre tramos sueltos | Flanco y tramo radial en una sola curva |
| Se culpó al lector de no ver la hoja | la foto de prueba la tenía cortada | Mirar la imagen antes de tocar el código |
| Un arreglo arreglaba un caso y rompía otro | se probó solo con un ejemplo | Repetir todos los casos tras cada cambio, con otras fuentes, tamaños y colores |
| Un error de `yt-dlp` se escapó | hay varias clases: `DownloadError` no cubre `ExtractorError` | Atrapar la clase base, `YoutubeDLError` |
| YouTube pide «confirmar que no eres un robot» | rechaza conexiones de la nube | No saltárselo; usar la computadora de la persona o pedir el archivo |
| Wikimedia responde 429 | demasiadas descargas seguidas | No insistir; usar otra fuente |
