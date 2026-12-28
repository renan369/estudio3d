"""python prueba_builds3d.py [carpeta donde dejar el diseño de ejemplo]"""
import base64
import sys
import tempfile
from pathlib import Path

import bpy
import build123d as cad
import builds3d
import estudio3d as e
import mecanica
import movimiento as v
from mathutils import Vector


def falla(f, *a, **k):
    try:
        f(*a, **k)
    except ValueError:
        return True
    return False


def cerca(a, b, t=2e-4):
    return all((x - Vector(y)).length < t for x, y in zip(a, b))


def compacto(tri):
    """Codifica como 3D Builds, para probar la lectura."""
    zigzag, sale, ids, vistos = lambda n: n * 2 if n >= 0 else -n * 2 - 1, bytearray(), {}, []

    def pon(n):
        while n > 127:
            sale.append(n & 127 | 128)
            n >>= 7
        sale.append(n)

    antes = (0, 0, 0)
    for p in e.np.ascontiguousarray(tri, e.np.float32).view(e.np.int32).reshape(-1, 3).tolist():
        p = tuple(p)
        if p not in ids:
            pon(0)
            for x, y in zip(p, antes):
                pon(zigzag((x - y + 2 ** 31) % 2 ** 32 - 2 ** 31))
            ids[p] = len(ids)
        else:
            pon(1 + min(4 * zigzag(ids[p] - q) + k for k, q in enumerate(reversed(vistos[-4:]))))
        vistos.append(ids[p])
        antes = p
    return f"indexed-stl {len(tri)} mm\n".encode() + base64.b64encode(sale)


with tempfile.TemporaryDirectory() as t:
    t = Path(t)
    # ida y vuelta: sólidos exactos por STEP, objetos movidos y rotados por STL
    e.nueva()
    a, b, _ = mecanica.pareja(18, 36, 3, 10, 12, 16)
    tapa = e.biselar(e.restar(e.caja("tapa", (.1, .06, .01), e.material("goma", "#2060a0"), (0, .1, .03), (0, 30, 0), bisel=0),
                              e.cilindro("h", .01, .1, pos=(0, .1, .03), bisel=0)))
    bpy.context.view_layer.update()
    antes = e.limites([tapa])
    p = Path(sys.argv[1]) if sys.argv[1:] else t / "p"
    archivos = builds3d.llevar(p, {"Piñón": (a, e.material("laton")), "Rueda 36": b, "piñon": b, "Tapa": tapa}, 'Prueba "uno"')
    assert {f.name for f in archivos} >= {"pinon.step.txt", "pinon_2.part.txt", "rueda_36.step.txt", "tapa.stl.txt", "main.asm.txt"}
    assert falla(builds3d.llevar, p, {"x": a}, "x")  # no pisa un diseño
    e.nueva()
    o = builds3d.traer(p)
    assert list(o) == ["pinon", "rueda_36", "pinon_2", "tapa"]
    assert cerca(e.limites([o["tapa"]]), antes)
    for n, s in (("pinon", a), ("rueda_36", b)):
        c = s.bounding_box()
        assert cerca(e.limites([o[n]]), (Vector(tuple(c.min)) / 1000, Vector(tuple(c.max)) / 1000)), n
    tono = o["tapa"].active_material.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value
    assert all(abs(x - y) < .01 for x, y in zip(tono, e.color("#2060a0")))
    # lo traído debe servir para todo lo demás
    v.engranes([(o["pinon"], 18), (o["rueda_36"], 36)], 20)
    v.despiece([o["tapa"], [o["pinon"], o["rueda_36"]]], .5, 1, 10, 0, 0)
    v.corte([o["rueda_36"]])
    v.orbita(e.camara(), list(o.values()), 1, 10)  # un conjunto entero como centro
    bpy.context.scene.frame_set(11)
    assert (e.limites([o["tapa"]])[0] - antes[0]).length > .01
    # y un cuadro del despiece se puede volver a llevar
    assert builds3d.llevar(t / "q", {n: x for n, x in o.items()}, "Abierto")

    # los STL grandes vienen en un formato compacto
    s = builds3d._stl((p / "tapa.stl.txt").read_bytes())
    tri = e.np.frombuffer(s[84:], e.np.dtype([("n", "<f4", 3), ("v", "<f4", (3, 3)), ("x", "<u2")]))["v"]
    assert builds3d._stl(compacto(tri)) == s

    # la segunda bancada es la misma pieza girada, como la culata del 6G72; bajar solo parte
    d = t / "giro"
    builds3d.llevar(d, {"bloque": cad.Box(10, 10, 10), "culata": cad.Pos(20, 5, 30) * cad.Box(4, 2, 6)}, "V6")
    texto = (d / "culata.part.txt").read_text().rstrip().rstrip("}")
    (d / "culata.part.txt").write_text(texto + "  frame giro = place(origin: [-2 mm, 0, 0], z: [0, 0, 1], x: [-1, 0, 0])\n}\n")
    asm = (d / "main.asm.txt").read_text().rstrip().rstrip("}")
    (d / "main.asm.txt").write_text(asm.replace("  joint", '  use culata_2 = part("culata.part")\n  joint', 1)
                                    + "  joint u2 = fixed(bloque.base, culata_2.giro, same_way: true)\n}\n")
    (d / "bloque.step.txt").unlink()
    e.nueva()
    o = builds3d.traer(d, ["culata", "culata_2"])
    centro = lambda x: sum(e.limites([x]), Vector()) / 2 * 1000
    assert (centro(o["culata"]) - Vector((20, 5, 30))).length < .01
    assert (centro(o["culata_2"]) - Vector((-22, -5, 30))).length < .01, centro(o["culata_2"])
    assert falla(builds3d.traer, d) and falla(builds3d.traer, d, ["nada"])
    (d / "culata.part.txt").write_text(texto + "  cut(where: x > 1 mm)\n}\n")
    assert falla(builds3d.traer, d, ["culata"])  # avisa en vez de traer una pieza incompleta
print("OK")
