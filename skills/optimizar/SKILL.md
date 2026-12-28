---
name: optimizar
description: Busca, mide y aplica optimizaciones de velocidad en estudio3d sin perder calidad. This skill should be used when the user asks to "optimizar", "que vaya más rápido", "menos tiempo", "acelerar el render", "está lento", "tarda mucho", "busca optimizaciones", "no repitas errores", "revisión programada" o "cheque todo". También, siempre, antes de subir a main y, sin que lo pidan, después de añadir o cambiar funciones en los scripts de estudio3d, o cuando un modelado, una lectura o un render tarde más de lo esperable.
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

1. Leer [REGISTRO.md](REGISTRO.md) y [los errores ya cometidos](../estudio3d/referencias/errores.md). No repetir una idea descartada salvo que haya cambiado la versión de Blender, el equipo o la escena, y decirlo.
2. Medir y elegir **un** cuello de botella: el que más segundos quita al trabajo real. En una imagen, casi siempre el render.
3. Cambiar una sola cosa.
4. Comprobar que el resultado es el mismo:
   - Geometría: mismas medidas, volumen, caras y UV. Probar mallas abiertas, invertidas y en espejo.
   - Render: error frente a una referencia de muchas muestras, en opaco, vidrio y niebla, y **mirar las imágenes** lado a lado.
   - Pruebas: `prueba_*.py` de `skills/estudio3d/scripts/`. Nunca quitar ni aflojar una prueba para ganar tiempo.
5. Volver a medir igual que antes. Si no gana al menos un 10 %, o pierde calidad visible, deshacerlo.
6. Anotar una fila en el registro, también si se descartó. Si se queda, fijar la mejora con `--guardar`.
7. Si el cambio rompió algo, o apareció un fallo, anotarlo en `errores.md` con una prueba que falle sin el arreglo.
8. Repetir desde 2 hasta cumplir la meta pedida, o hasta que dos ideas seguidas no ganen nada.

## Antes de subir a main

Revisar y mejorar lo nuevo, siempre, aunque el cambio parezca pequeño:

1. **Pruebas**, todas a la vez. Si una falla, arreglar la causa; no aflojar la prueba.

       cd skills/estudio3d/scripts && for t in prueba_*.py; do (~/.venv3d/bin/python $t >/tmp/$t.log 2>&1; echo "$t $?") & done; wait

2. **Buscar fallos en `git diff origin/main`**: entradas raras, casos parecidos al arreglado, y lo que falla en silencio. Probar el cambio con un caso real, no solo con su prueba, y mirar las imágenes.
3. **Comparar** los mismos casos antes y después (`git show origin/main:RUTA`): que ninguno empeore.
4. **Velocidad**: `tiempos.py`, sin nada más corriendo. `EMPEORÓ` se arregla antes de subir.
5. **Mejorar** lo que salga, repetir desde 1 y anotar los errores en `errores.md` con su prueba.
6. **Guía y versión**: `SKILL.md`, `README.md` y `plugin.json` al día. Sin claves ni datos personales en lo que se sube.
7. Al subir, decir qué se revisó, qué se corrigió y qué no se pudo comprobar.

## Revisión programada

Aplica mejoras sin preguntar, pero solo en la rama `claude/optimizar-auto`: nunca en `main`, sin fusionar ni abrir pull request.

1. **Preparar.** `uv pip install --python ~/.venv3d/bin/python -r skills/estudio3d/scripts/requirements.txt`. `git fetch origin`. Partir de `claude/optimizar-auto` si existe en el remoto, y fusionarle `origin/main`; si no existe, crearla desde la rama que indique el encargo. Si la fusión da conflicto, abortarla, avisar y terminar.
2. **Chequear todo.** Correr todas las `prueba_*.py` de `skills/estudio3d/scripts/`. `prueba_biblioteca.py` usa la red: si la bloquea, decirlo y no contarlo como fallo. Si otra falla, arreglar la causa es el trabajo de esta vuelta, se anota en `errores.md` y no se optimiza nada.
3. **Comparar en la misma máquina.** Los tiempos de otra sesión no sirven, porque el equipo cambia. Medir primero la versión anterior y después la actual, una tras otra:

       git worktree add /tmp/antes COMMIT_ANTERIOR
       ~/.venv3d/bin/python /tmp/antes/skills/optimizar/scripts/tiempos.py --guardar
       ~/.venv3d/bin/python skills/optimizar/scripts/tiempos.py
       git worktree remove /tmp/antes

   `COMMIT_ANTERIOR` es el último que tocó `REGISTRO.md` (`git log -1 --format=%h -- skills/optimizar/REGISTRO.md`). Si desde él no cambió ningún `.py`, medir solo la versión actual.
4. **Optimizar.** Arreglar lo que empeoró. Si no hay nada, intentar **una** idea nueva con el ciclo de arriba: primero las de «Sin medir todavía». Si no queda ninguna con posibilidades reales, terminar: es un buen resultado.
5. **Guardar.** Repetir las pruebas, anotar el intento en el registro, hacer commit y subir la rama. Si no se intentó nada, no crear commit. Si el remoto rechaza la subida porque otra vuelta se adelantó, fusionar lo suyo, repetir las pruebas y subir; nunca forzar.
6. **Informar** en pocas líneas y español sencillo: si las pruebas pasan, qué mejoró, con su antes y después, y qué necesita una decisión. Si no hubo nada, decirlo en una línea; no inventar mejoras para llenar la vuelta.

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
- Fuera de la revisión programada, si nadie pidió optimizar, proponer el cambio con sus números y no aplicarlo sin permiso.
- Al terminar, decir qué ganó, qué no, y lo que no se pudo medir. Dar los tiempos reales aunque no lleguen a la meta.
- Tras añadir una función lenta, darle su tarea en `TAREAS`, dentro de `scripts/tiempos.py`.
