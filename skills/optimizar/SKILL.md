---
name: optimizar
description: Busca, mide y aplica optimizaciones de velocidad en estudio3d sin perder calidad. This skill should be used when the user asks to "optimizar", "que vaya más rápido", "menos tiempo", "acelerar el render", "está lento", "tarda mucho" o "busca optimizaciones", y también, sin que lo pidan, después de añadir o cambiar funciones en los scripts de estudio3d, o cuando un modelado, una lectura o un render tarde más de lo esperable.
---

# Optimizar estudio3d

Regla única: **ningún cambio sin medir antes y después**. Lo que no mejora fuera del ruido se deshace.

## Medir

    ~/.venv3d/bin/python skills/optimizar/scripts/tiempos.py

Ordena las tareas de más a menos lenta y las compara con la referencia de esta computadora (la primera vez la crea). Tarda alrededor de un minuto; no correr otra cosa pesada a la vez.

- `EMPEORÓ`: un cambio reciente la frenó. Buscarlo con `git log` y arreglarlo antes de seguir.
- `NO ESCALA`: el costo crece más que el número de piezas. Suele ser lo más rentable de arreglar.
- `--perfil TAREA`: en qué funciones se va el tiempo.

Para un encargo lento concreto, cronometrar ese guion y no el banco general.

## Ciclo

1. Leer [REGISTRO.md](REGISTRO.md). No repetir una idea descartada salvo que haya cambiado la versión de Blender, el equipo o la escena, y decirlo.
2. Medir y elegir **un** cuello de botella: el que más segundos quita al trabajo real. En una imagen, casi siempre el render.
3. Cambiar una sola cosa.
4. Comprobar que el resultado es el mismo:
   - Geometría: mismas medidas, volumen, caras y UV. Probar mallas abiertas, invertidas y en espejo.
   - Render: error frente a una referencia de muchas muestras, en opaco, vidrio y niebla, y **mirar las imágenes** lado a lado.
   - Pruebas: `prueba_*.py` de `skills/estudio3d/scripts/`. Nunca quitar ni aflojar una prueba para ganar tiempo.
5. Volver a medir igual que antes. Si no gana al menos un 10 %, o pierde calidad visible, deshacerlo.
6. Anotar una fila en el registro, también si se descartó. Si se queda, fijar la mejora con `--guardar`.
7. Repetir desde 2 hasta cumplir la meta pedida, o hasta que dos ideas seguidas no ganen nada.

## Dónde buscar

| Síntoma | Probar |
|---|---|
| Crear muchos objetos | `bpy.data` o `bmesh` en vez de `bpy.ops` |
| La misma forma muchas veces | crearla una vez y copiar la malla |
| Bucles de Python sobre vértices o píxeles | `foreach_get`/`foreach_set` con numpy |
| Cortes | juntar herramientas; `MANIFOLD` solo en mallas macizas |
| Sólidos CAD | dibujar en 2D y extruir una vez, en lugar de muchas booleanas 3D |
| Render | muestras, umbral adaptativo, luces; después, GPU |
| Todo tarda en arrancar | importar lo pesado solo donde se usa |

## Límites

- No bajar en silencio la resolución ni las muestras que se pidieron: eso no es optimizar.
- Si se corre en segundo plano o sin que lo pidan, proponer el cambio con sus números y no aplicarlo sin permiso.
- Al terminar, decir qué ganó, qué no, y lo que no se pudo medir. Dar los tiempos reales aunque no lleguen a la meta.
- Tras añadir una función lenta, darle su tarea en `TAREAS`, dentro de `scripts/tiempos.py`.
