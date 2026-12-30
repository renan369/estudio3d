# Estudio 3D

Plugin de Claude Code para diseñar en 3D realista por código (Blender y CAD) y calcular física, química y biología de la Tierra.

## Instalar

    claude plugin marketplace add renan369/estudio3d
    claude plugin install estudio3d@estudio3d

Blender y el CAD ocupan unos 1,5 GB y necesitan Python 3.13:

    uv venv --python 3.13 ~/.venv3d
    uv pip install --python ~/.venv3d/bin/python bpy==5.3.1 build123d==0.15.0 opencv-python-headless==5.1.0.95 "yt-dlp[default]==2026.12.12"

## Texturas y modelos reales

Se descargan de [Poly Haven](https://polyhaven.com) (CC0). Hace falta red hacia `api.polyhaven.com` y `dl.polyhaven.org`.

## Usar

Pídele a Claude algo como «diseña una lámpara de vidrio», «hazme un engranaje de 24 dientes» o «pasa esta foto a 3D» (pieza sobre una hoja A4 de color), o dale un enlace de YouTube. También hace videos: «despieza este motor», «ponlo a girar con rayos X», «un V6 completo con levas y correa en marcha», «una taza con humo», «agua cayendo en un vaso», en horizontal o vertical. Y se entiende con 3D Builds de Claude: «trae mi motor de 3D Builds y anímalo». Los detalles están en `skills/estudio3d/SKILL.md`.

## Ejemplos grandes

En `skills/estudio3d/ejemplos/` hay un Mitsubishi 3000GT SL 1994 hecho con su manual de taller: motor (`completo_6g72.py`), caja (`caja_6g72.py`), chasis y carrocería (`carroceria_3000gt.py`) y todo el cableado, con el color y el grosor de cada cable (`cables_3000gt.py`), también separado por función (`funciones_3000gt.py`). Lo que es estimado está dicho al comienzo de cada archivo. Necesitan todo lo de `skills/estudio3d/scripts/requirements.txt`.

La skill `optimizar` mide qué es lo más lento y lo acelera sin perder calidad: «busca optimizaciones».

Los errores ya resueltos se guardan en `skills/estudio3d/referencias/errores.md` para no repetirlos.
