"""Prueba rápida de cada área: python prueba_3d.py"""
import tempfile
import time
from pathlib import Path

import bpy
import bmesh  # solo existe después de importar bpy
import build123d as cad
import estudio3d as e

with tempfile.TemporaryDirectory() as t:
    t = Path(t)
    e.nueva()
    # industrial: medidas exactas, ida y vuelta por STEP
    s = cad.Box(60, 40, 10) - cad.Cylinder(4.1, 10)
    p = e.pieza("placa", s, e.material("metal"), carpeta=t)
    assert [round(x * 1000, 3) for x in p.dimensions] == [60, 40, 10]
    assert abs(cad.import_step(str(t / "placa.step")).volume - s.volume) < 0.01
    o = e.pieza("chaflan", cad.chamfer(cad.Cylinder(20, 10).edges().group_by(cad.Axis.Z)[-1], 2, 3.5))  # canto de 30 grados
    assert any(x.use_edge_sharp and all(o.data.vertices[i].co.z > .0049 for i in x.vertices) for x in o.data.edges)
    try:
        e.pieza("vacia", cad.Box(1, 1, 1) - cad.Box(2, 2, 2))
        raise SystemExit("aceptó un sólido vacío")
    except ValueError:
        pass

    # modelado: la resta quita material
    e.nueva()
    for letras in ("B", "8", "MOTOR", "Año"):  # las letras deben ser macizas: si no, el corte borra la pieza
        for operacion, signo in ((e.restar, -1), (e.unir, 1)):
            c = operacion(e.caja("placa", (2, .2, 1), bisel=0), e.texto("letra", letras, .4, .08, pos=(0, -.1, -.15)))
            m = bmesh.new()
            m.from_mesh(c.data)
            cambio = (m.calc_volume() - .4) * signo
            m.free()
            assert 0 < cambio < .02, (letras, cambio)
            bpy.data.objects.remove(c)
    roto = e.texto("roto", "B", .4, .08, pos=(0, -.1, -.15))  # como venía de Blender: cada cara suelta
    m = bmesh.new()
    m.from_mesh(roto.data)
    bmesh.ops.split_edges(m, edges=[a for a in m.edges if a.calc_face_angle(0) > .5])
    m.to_mesh(roto.data)
    m.free()
    try:
        c = e.restar(e.caja("placa", (2, .2, 1), bisel=0), roto)
        raise SystemExit("borró la pieza sin avisar")
    except ValueError:
        e.nueva()
    c = e.restar(e.caja("c", bisel=0), e.cilindro("h", 0.2, 2, bisel=0))
    assert len(c.data.polygons) > 6
    # MANIFOLD corta mal, sin avisar, mallas abiertas o del revés: esas deben ir por EXACT
    assert e._maciza(e.caja("m")) and not e._maciza(e.caja("espejo", (-1, 1, 1)))
    assert not e._maciza(e.malla("abierta", [(0, 0, 0), (1, 0, 0), (0, 1, 0)], [(0, 1, 2)]))
    # rendimiento: crear piezas no debe encarecerse con las que ya hay (antes, 400 cajas tardaban ~5 s)
    inicio = time.perf_counter()
    for i in range(400):
        e.caja(f"n{i}")
    assert time.perf_counter() - inicio < 2.5
    e.nueva()
    tubo = e.tubo('tubo', [(0, 5, 0, .1), (0, 5, 1, .1)])
    assert abs(tubo.dimensions.x - .2) < 1e-3
    # juegos: respeta el presupuesto y no altera el original
    roca = e.esculpir(e.esfera("roca", pos=(2, 0, 0.5), mat=e.material("mate")), 0.2)
    antes = e.triangulos([roca])
    assert antes > 2000 >= e.exportar_juego(t / "roca.glb", [roca], 2000) > 0
    assert e.triangulos([roca]) == antes
    bpy.ops.import_scene.gltf(filepath=str(t / "roca.glb"))

    # intercambio: cada programa recibe un archivo que se puede volver a abrir
    e.nueva()
    cubo = e.caja("cubo", (1, 2, 3), e.material("plastico"), bisel=0)
    for programa, ext in e.PROGRAMAS.items():
        f = e.exportar_para(programa, t / programa, "x", [cubo], s)
        assert f.stat().st_size, programa
        if ext != "blend":
            vuelta = [o for o in e.importar(f) if o.type == "MESH"]
            assert vuelta, programa
            bpy.context.view_layer.update()
            a, b = e.limites(vuelta)
            esperado = [.06, .04, .01] if ext == "step" else [1, 2, 3]
            assert all(abs(x - y) < 1e-3 for x, y in zip(b - a, esperado)), (programa, b - a)

    # realismo: materiales con desgaste, caras superpuestas y medición del render
    e.nueva()
    for k, tipo in enumerate(e.MATERIALES):
        e.caja(tipo, (.1,) * 3, e.material(tipo, desgaste=.5, variacion=.3), (k * .2, 0, 0), bisel=.002)
    e.esfera("copa", .05, e.material("vidrio", "#1e7a3a", densidad=60), (-.2, 0, 0))
    assert not e.superpuestas()
    e.caja("encima", (.05,) * 3, pos=(0, 0, .025), bisel=0)  # su tapa queda en el plano de la primera
    assert e.superpuestas() == [("encima", "plastico")]
    corte = e.biselar(e.restar(e.caja("corte", (.1,) * 3, pos=(0, .5, 0), bisel=0), e.cilindro("h", .02, 1, pos=(0, .5, 0), bisel=0)))
    assert e.triangulos([corte]) > 500
    e.cielo_real()
    e.camara(tam=(320, 40))
    e.render(t / "m.png", 4)
    e.render(t / "g.png", 2, arcilla=True)
    assert (t / "m.png").read_bytes() != (t / "g.png").read_bytes()
    assert bpy.context.view_layer.material_override is None
    # el árbol de luces solo se enciende si hay mallas que brillan o muchas luces
    e.nueva()
    e.esfera("o", mat=e.material("mate"))
    e.estudio()
    assert not e._muchas_luces()
    e.esfera("foco", .1, e.material("luz"))
    assert e._muchas_luces()
    # el cielo físico y sol() deben alumbrar desde el mismo lado
    lados = []
    for luz in (lambda: e.cielo_real(20, 90), lambda: e.sol(20, 90)):
        e.nueva()
        e.esfera("o", mat=e.material("mate"))
        e.camara((0, -1, 0), tam=(64, 64))
        luz()
        img = bpy.data.images.load(str(e.render(t / f"s{len(lados)}.png", 8)))
        px = e.np.array(img.pixels[:]).reshape(64, 64, 4)[24:40, :, 0]
        lados.append(px[:, 34:52].mean() > 1.2 * px[:, 12:30].mean())
    assert lados == [True, True], lados
    negro = bpy.data.images.new("negro", 8, 8)
    negro.filepath_raw, negro.file_format = str(t / "n.png"), "PNG"
    negro.save()
    assert len(e.revisar(t / "n.png")) == 2

    # LINEAR debe ser velocidad constante (antes se ignoraba y `girar` frenaba en cada vuelta)
    e.nueva()
    o = e.caja("o")
    for curva, bien in (("LINEAR", True), ("BEZIER", False)):
        e.animar(o, "location", {1: (0, 0, 0), 11: (10, 0, 0)}, curva)
        bpy.context.scene.frame_set(3)
        assert (abs(o.location.x - 2) < 1e-4) is bien, o.location.x

    # física, animación, render y video
    e.nueva()
    suelo = e.caja("suelo", (4, 4, 0.2), pos=(0, 0, -0.1))
    bola = e.esfera("bola", 0.3, pos=(0, 0, 2))
    e.fisica(suelo, activo=False)
    e.fisica(bola)
    e.estudio()
    e.camara(tam=(160, 90))
    e.render(t / "a.png", 4)
    e.video(t / "a.mp4", 30, muestras=1)
    assert (t / "a.png").stat().st_size and (t / "a.mp4").stat().st_size
    for cuadro in range(1, 31):  # el render deja la escena en el cuadro inicial
        bpy.context.scene.frame_set(cuadro)
    z = bola.evaluated_get(bpy.context.evaluated_depsgraph_get()).matrix_world.translation.z
    assert 0.2 < z < 1.5, z  # cayó y no atravesó el suelo

    # cine
    e.nueva()
    e.esfera("o")
    e.cielo()
    e.sol()
    e.camara(tam=(160, 68))
    e.cine()
    e.render(t / "c.png", 4)
print("OK")
