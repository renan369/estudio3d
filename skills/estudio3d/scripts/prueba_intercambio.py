"""Que lo que entra y sale conserve tamaño, piezas, color, esqueleto, animación y materiales: python prueba_intercambio.py"""
import json
import os
import struct
import tempfile
from pathlib import Path

import bpy
import build123d as cad
import estudio3d as e
import movimiento as v
from mathutils import Vector


def tam(objetos):
    a, b = e.limites(objetos)
    return [round(x, 4) for x in b - a]


def falla(clase, f, *a, **k):
    try:
        f(*a, **k)
    except clase as x:
        return str(x)
    raise SystemExit(f"{f.__name__} debió fallar")


def glb(ruta):
    d = Path(ruta).read_bytes()
    return json.loads(d[20:20 + struct.unpack("<I", d[12:16])[0]])


def volver(ruta):
    e.nueva()
    e.importar(ruta)
    return {o.name: o for o in bpy.context.scene.objects}


def ir(cuadro):
    bpy.context.scene.frame_set(cuadro)
    bpy.context.view_layer.update()


with tempfile.TemporaryDirectory() as t:
    t = Path(t)
    # un STL vuelve a su tamaño
    e.nueva()
    e.pieza("p", cad.Box(60, 40, 6), carpeta=t)
    for unidad, largo in (("mm", .06), ("pulgada", 1.524)):
        e.nueva()
        assert abs(tam(e.importar(t / "p.stl", unidad))[0] - largo) < 1e-3
    falla(ValueError, e.importar, t / "p.stl", "km")

    # un conjunto STEP llega pieza a pieza, con nombre, color y sitio
    a, b = cad.Box(10, 10, 10), cad.Pos(30, 0, 0) * cad.Cylinder(3, 20)
    a.label, a.color, b.label = "caja", cad.Color("red"), "eje"
    dentro = cad.Pos(0, 50, 0) * cad.Compound(label="sub", children=[b])
    cad.export_step(cad.Compound(label="conj", children=[a, dentro]), str(t / "c.step"))
    e.nueva()
    o = {x.name: x for x in e.importar(t / "c.step")}
    assert set(o) == {"caja", "eje"}, list(o)
    r, g, _, _ = o["caja"].active_material.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value
    assert r > .9 and g < .1
    centro = sum(e.limites([o["eje"]]), Vector()) / 2
    assert (centro - Vector((.03, .05, 0))).length < 1e-4, centro

    # videojuegos: esqueleto, giro sobre un eje y despiece siguen moviéndose igual, en un solo clip
    e.nueva()
    brazo = e.caja("brazo", (.2, .2, 2), e.material("madera"), (0, 0, 1), bisel=0)
    b = brazo.modifiers.new("s", "REMESH")
    b.mode, b.voxel_size = "VOXEL", .05
    bpy.ops.object.modifier_apply(modifier="s")
    huesos = v.esqueleto(brazo, {"x": ((0, 0, 0), (0, 0, 1), None), "y": ((0, 0, 1), (0, 0, 2), "x")})
    v.posar(huesos, "y", {1: (0, 0, 0), 20: (80, 0, 0)})
    rueda = e.caja("rueda", (1, .2, .2), e.material("pintura", "#2060a0", desgaste=.6), (3, 0, 0))
    v.rotar(rueda, (0, 0, 1), {1: 0, 20: 90}, punto=(2, 0, 0))
    v.despiece([rueda, e.caja("fija", (.5,) * 3, pos=(5, 0, 0))], .5, 1, 19, 0, 0)
    piezas = [brazo, rueda, bpy.data.objects["fija"]]
    espera = {}
    for c in (1, 11, 20):
        ir(c)
        espera[c] = [e.limites([p]) for p in piezas]
    assert e.exportar_juego(t / "m.glb", piezas, 100_000, 256)
    e.exportar_para("unity", t, "m", piezas, texturas=256)
    e.exportar_para("houdini", t, "m", piezas, texturas=256)
    # el original queda intacto
    assert brazo.active_material.name == "madera" and not [m for m in bpy.data.materials if m.name.startswith("madera.")]
    assert not [i for i in bpy.data.images if "horneado" in i.name] and bpy.context.scene.frame_end == 250
    j = glb(t / "m.glb")
    assert len(j["animations"]) == 1 and len(j["skins"]) == 1, j.get("animations")
    for m in j["materials"]:
        if m["name"].startswith(("madera", "pintura")):
            assert "baseColorTexture" in m["pbrMetallicRoughness"] and "metallicRoughnessTexture" in m["pbrMetallicRoughness"], m
    for ext in ("glb", "fbx", "usdc"):
        o = volver(t / f"m.{ext}")
        o = [next(x for n, x in o.items() if n.startswith(k) and x.type == "MESH") for k in ("brazo", "rueda", "fija")]
        for c, cajas in espera.items():
            ir(c + (ext == "fbx"))  # el lector de FBX de Blender corre todo un cuadro
            for p, (lo, hi) in zip(o, cajas):
                lo2, hi2 = e.limites([p])
                assert (lo - lo2).length < .01 and (hi - hi2).length < .01, (ext, c, p.name, lo, lo2, hi, hi2)
        imagenes = [i for i in bpy.data.images if i.size[0] == 256]
        assert imagenes, ext

    # gestos: viajan; y avisa si habría que reducir la malla
    e.nueva()
    cara = e.esfera("cara", .5, e.material("piel"), detalle=16)
    v.gesto(cara, "boca", {1: 0, 10: 1}, lambda p: Vector((p.x * 2, p.y, p.z)))
    e.exportar_juego(t / "g.glb", [cara])
    assert glb(t / "g.glb")["meshes"][0]["primitives"][0]["targets"]
    falla(ValueError, e.exportar_juego, t / "g.glb", [cara], 50)

    # la madera horneada se parece a la de verdad, y sin nada que hornear no crea imágenes
    e.nueva()
    tabla = e.caja("tabla", (.2, .2, 1.2), e.material("madera"))
    otras = [e.caja("otra", (.5, .5, .1), e.material("pintura", "#10c020", relieve=.2), (5, 0, 0)), e.esfera("mas", .3, tabla.active_material, (9, 0, 0))]
    otras[0].hide_render = True
    e.cielo("#ffffff", "#ffffff")
    fotos = []
    for k in range(2):
        if k:
            e.exportar_juego(t / "tabla.glb", [tabla, *otras], texturas=1024)
            assert otras[0].hide_render and tabla.active_material.name == "madera"
            e.nueva()
            e.importar(t / "tabla.glb")
            e.cielo("#ffffff", "#ffffff")
        e.camara((0, -1, 0), [bpy.data.objects["tabla"]], tam=(96, 160))
        img = bpy.data.images.load(str(e.render(t / f"t{k}.png", 16)))
        fotos.append(e.np.array(img.pixels[:]).reshape(160, 96, 4)[40:120, 42:54, :3])
    assert abs(fotos[0] - fotos[1]).mean() < .03, abs(fotos[0] - fotos[1]).mean()
    # y la veta corre a lo largo de la tabla: cambia más a lo ancho que a lo largo
    alto, ancho = (abs(e.np.diff(fotos[0], axis=k)).mean() for k in (0, 1))
    assert ancho > 1.5 * alto, (ancho, alto)
    e.nueva()
    e.exportar_juego(t / "liso.glb", [e.caja("a", mat=e.material("goma"))])
    assert "images" not in glb(t / "liso.glb") and "animations" not in glb(t / "liso.glb")

    # el metal sobre fondo oscuro refleja algo claro, por delante y por los lados
    for desde in ((-.3, -1, .3), (-1, -.3, .3)):
        e.nueva()
        e.caja("a", mat=e.material("acero"))
        e.estudio("#39424e", tema="metal")
        e.camara(desde, tam=(64, 64), lente=200)
        img = bpy.data.images.load(str(e.render(t / "metal.png", 16)))
        cara = e.np.array(img.pixels[:]).reshape(64, 64, 4)[24:36, 30:42, :3].mean()
        assert cara > .35, (desde, cara)

    # sin ffmpeg avisa antes de calcular
    e.camara(tam=(64, 64))
    antes, os.environ["PATH"] = os.environ["PATH"], "/nada"
    assert "ffmpeg" in falla(RuntimeError, e.video, t / "v.mp4", 3, muestras=1)
    os.environ["PATH"] = antes
    assert not (t / "v_cuadros").exists()

    # revisar un video: cuadros quietos, destellos y negros
    import cv2
    import numpy as np
    fondo = np.linspace(40, 220, 160).astype(np.uint8)[None, :, None].repeat(90, 0).repeat(3, 2)
    def escribir(nombre, cuadros):
        s = cv2.VideoWriter(str(t / nombre), cv2.VideoWriter_fourcc(*"mp4v"), 24, (160, 90))
        for c in cuadros:
            s.write(c)
        s.release()
        return e.revisar(t / nombre)
    def bola(i, base=fondo):
        c = base.copy()
        c[30:60, 3 * i % 130:3 * i % 130 + 30] = 128
        return c
    bien = [bola(i) for i in range(48)]
    assert escribir("bien.mp4", bien) == [], escribir("bien.mp4", bien)
    assert (t / "bien_lamina.png").exists()
    assert "parpadeo en 1.0" in escribir("p.mp4", [np.minimum(c, 255 - 60) + 60 if i == 24 else c for i, c in enumerate(bien)])[-1]
    assert "quieto de 1.0" in escribir("q.mp4", bien[:24] + [bien[24]] * 24)[-1]
    assert "negro" in escribir("n.mp4", [np.zeros_like(c) for c in bien])[0]

    # peso
    assert abs(e.masa(cad.Box(100, 100, 100), "acero") - 7.85) < 1e-6
    e.nueva()
    o = e.caja("a", (.1,) * 3, e.material("aluminio"), bisel=0)
    e.material("aluminio")
    assert abs(e.masa([o, o]) - 5.4) < 1e-4 and abs(e.masa(o, 1000) - 1) < 1e-4
    falla(ValueError, e.masa, cad.Box(1, 1, 1))
    falla(ValueError, e.masa, e.malla("abierta", [(0, 0, 0), (1, 0, 0), (0, 1, 0)], [(0, 1, 2)]), "acero")
print("OK")
