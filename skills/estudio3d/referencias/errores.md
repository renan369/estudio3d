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
