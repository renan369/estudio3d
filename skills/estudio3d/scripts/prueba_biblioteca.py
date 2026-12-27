"""Necesita red: python prueba_biblioteca.py"""
import tempfile
from pathlib import Path

import biblioteca as b
import estudio3d as e

b.CACHE = Path(tempfile.mkdtemp())
assert any(i == "wood_table_001" for i, *_ in b.buscar("textura", "wood table", 50))
e.nueva()
m = b.textura("wood_table_001", "1k")
espacios = {n.image.colorspace_settings.name for n in m.node_tree.nodes if n.type == "TEX_IMAGE"}
assert espacios == {"sRGB", "Non-Color"}, espacios
silla = b.modelo("ArmChair_01")
import bpy
bpy.context.view_layer.update()
x, y = e.limites(silla)
assert abs((y - x).z - 1.065) < 0.02, y - x  # tamaño real
b.luz("studio_small_09", "1k")
e.camara(tam=(64, 48))
e.render(b.CACHE / "a.png", 2)
try:
    b.textura("curly_teddy_checkered", "1k")
    raise SystemExit("aceptó una textura no cuadrada")
except ValueError:
    pass
for malo in ("../x", "a/b"):
    try:
        b._archivos(malo)
        raise SystemExit("aceptó " + malo)
    except ValueError:
        pass
try:
    b._bajar("a", {"url": "https://dl.polyhaven.org/x", "md5": ""}, "../../fuera")
    raise SystemExit("escribió fuera")
except ValueError:
    pass
print("OK")
