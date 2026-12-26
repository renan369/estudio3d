"""Escena con acabado de cine."""
import math
import random
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "scripts"))
import bpy
import estudio3d as e

OUT = Path.cwd() / "salida"


def escena_cine():
    e.nueva()
    random.seed(4)
    n = 90
    v = [(x * .6 - 27, y * .6 - 12, .25 * math.sin(x * .33 + y * .1) + .18 * math.sin(y * .5))
         for y in range(n) for x in range(n)]
    e.malla("dunas", v, [(y * n + x, y * n + x + 1, (y + 1) * n + x + 1, (y + 1) * n + x)
                         for y in range(n - 1) for x in range(n - 1)],
            e.material("mate", "#b5774a", .5, 3), suave=True)
    piedra = e.material("mate", "#4b4550", .8, 4)
    for i in range(26):
        lado = 1 if i % 2 else -1
        r = random.uniform(.3, 1.5)
        o = e.esculpir(e.esfera(f"roca{i}", r, piedra, (lado * random.uniform(3.5, 13), random.uniform(-3, 24), .1),
                                (0, 0, random.uniform(0, 360)), 24), r * .9, r * .8, 2)
        o.scale = (1, 1, random.uniform(.8, 2.4))
    bpy.ops.mesh.primitive_torus_add(major_radius=3, minor_radius=.22, major_segments=128)
    e._listo("portal", e.material("metal", "#3a3d46"), (0, 9, 3), (90, 0, 0))
    bpy.ops.mesh.primitive_torus_add(major_radius=2.76, minor_radius=.05, major_segments=128)
    e._listo("nucleo", e.material("luz", "#58c8ff", **{"Emission Strength": 40}), (0, 9, 3), (90, 0, 0))
    traje = e.material("mate", "#20222a")
    e.torno("capa", [(0, 0), (.3, 0), (.24, .5), (.17, .95), (.07, 1.08), (0, 1.1)], traje, (0, 2, .1))
    e.esfera("cabeza", .13, traje, (0, 2, 1.3))
    e.cielo("#16233f", "#e08a55", .5)
    e.sol(9, 155, 3.5, "#ffb070")
    c = e.camara((0, -1, .12), [bpy.data.objects["portal"], bpy.data.objects["capa"]], 35, .72, tam=e.CINE)
    e.cine(.12, .8)
    return c


borrador = "--borrador" in sys.argv
camara = escena_cine()
e.render(OUT / "cine.png", 16 if borrador else 256)
if not borrador:
    fin = camara.location.copy()
    e.animar(camara, "location", {1: fin, 48: fin + e.Vector((0, 1.6, .1))}, "LINEAR")
    e.video(OUT / "cine.mp4", 48, muestras=32)
