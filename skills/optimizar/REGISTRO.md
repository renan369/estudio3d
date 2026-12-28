# Registro de optimizaciones

Leer antes de probar una idea; añadir una fila por intento, también los descartados.
Medido con 4 núcleos y sin GPU. «Error» es el RMSE frente a un render de muchas muestras.

| Fecha | Idea | Antes → después | Veredicto | Por qué |
|---|---|---|---|---|
| 2026-12-28 | Crear primitivas con `bmesh` y no con `bpy.ops` | 400 cajas 5,5 → 0,05 s | dentro | `bpy.ops` recorre toda la escena en cada llamada |
| 2026-12-28 | Copiar una esfera molde | 400 esferas 12,3 → 0,06 s | dentro | `create_uvsphere` tarda 23 ms por esfera |
| 2026-12-28 | Física enlazando a la colección | 400 objetos 11,7 → 0,06 s | dentro | mismo motivo que las primitivas |
| 2026-12-28 | Booleanas con `MANIFOLD` | 60 restas 8,8 → 1,6 s | dentro | corta mal, sin avisar, mallas abiertas o invertidas: `_maciza` las manda a `EXACT` |
| 2026-12-28 | Umbral adaptativo 0,05 y mínimo de 16 muestras (< 256) | cofre 4,7 → 1,8 s, error 0,0024 → 0,0028 | dentro | con niebla el error sube un 27 % |
| 2026-12-28 | Apagar el árbol de luces con pocas luces | cofre 2,6 → 2,1 s, error igual | dentro | con muchas luces o mallas que brillan sí compensa |
| 2026-12-28 | `tubo` con `new_from_object` y no `convert` | 160 tubos 0,70 → 0,02 s | dentro | `convert` recorre toda la escena |
| 2026-12-28 | `torno` con `bmesh` y no modo edición | 160 piezas 0,62 → 0,15 s | dentro | entrar y salir de edición recorre la escena |
| 2026-12-28 | Mínimo adaptativo de 8 | cofre 1,8 → 1,0 s, error 0,0028 → 0,0032 | fuera | en niebla el error sube un 47 % sobre el original |
| 2026-12-28 | 8 rebotes en vez de 24 | 9,1 → 9,0 s | fuera | no ahorra y empeora el vidrio |
| 2026-12-28 | Sin cáusticas | 9,1 → 8,4 s | fuera | triplica el error en vidrio |
| 2026-12-28 | Limpiador de ruido `FAST` | 9,1 → 9,0 s | fuera | no ahorra |
| 2026-12-28 | Niebla con `volume_biased` | 6,1 → 6,1 s | fuera | no ahorra y sube el error |

## Sin medir todavía

- `restar` sale como `NO ESCALA` (2,5): cada corte trabaja sobre una malla mayor. Idea: juntar las herramientas en un solo corte.
- `material` con desgaste: unos 7 ms cada uno; no se ha mirado el perfil.
- GPU: `_dispositivo` la elige si existe, pero no se ha probado en una real.
- Video: con 16 muestras por cuadro gana poco (4,2 → 3,4 s). Falta estudiar el resto del cuadro.
