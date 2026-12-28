"""python prueba_movimiento.py [camaras] [mecanismos] [efectos] [fluidos] [videos]; sin nombres, todas."""
import math
import subprocess
import sys
import tempfile
from pathlib import Path

import bpy
import estudio3d as e
import mecanica
import movimiento as v
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector


def ir(cuadro):
    bpy.context.scene.frame_set(cuadro)


def donde(o):
    a, b = e.limites([o])
    return (a + b) / 2


def cerca(a, b, tolerancia=1e-4):
    return (Vector(tuple(a)) - Vector(tuple(b))).length < tolerancia


def puntos(o):
    ev = o.evaluated_get(bpy.context.evaluated_depsgraph_get())
    m = ev.to_mesh()
    r = [o.matrix_world @ x.co for x in m.vertices]
    ev.to_mesh_clear()
    return r


def _giros(o):
    b = e.bmesh.new()
    b.from_object(o, bpy.context.evaluated_depsgraph_get())
    g = [a.calc_face_angle(0) for a in b.edges]
    b.free()
    return g


def falla(f, *a, **k):
    try:
        f(*a, **k)
    except ValueError:
        return True
    return False


def pixeles(ruta):
    img = bpy.data.images.load(str(ruta), check_existing=False)
    return e.np.array(img.pixels[:]).reshape(img.size[1], img.size[0], 4)


def camaras(t):
    # nada debe salirse del cuadro, tampoco en vertical (antes se cortaba por los lados)
    for tam in ((1280, 720), e.VERTICAL, e.CUADRADO):
        e.nueva()
        o = e.caja("o", (1, 1, 1), bisel=0)
        c = e.camara(tam=tam)
        bpy.context.view_layer.update()
        for p in puntos(o):
            q = world_to_camera_view(bpy.context.scene, c, p)
            assert 0 < q.x < 1 and 0 < q.y < 1, (tam, q)

    e.nueva()
    o, lejos = e.caja("o", (.2,) * 3, pos=(1, 0, 0)), e.caja("lejos", (.2,) * 3, pos=(1, 3, 0))
    c = e.camara((0, -1, .3), [o], desenfoque=2.8)
    radio = (c.location - donde(o)).length
    v.orbita(c, o, 1, 41)
    vistos = []
    for f in (1, 11, 21, 31, 41):
        ir(f)
        ojo = c.matrix_world
        mira = -ojo.col[2].to_3d()
        assert mira.angle(donde(o) - ojo.translation) < 1e-3
        assert abs((ojo.translation - donde(o)).length - radio) < 1e-3
        vistos.append(ojo.translation.copy())
    assert cerca(vistos[0], vistos[4], 1e-3) and (vistos[0] - vistos[2]).length > 1.8 * math.hypot(*(vistos[0] - donde(o)).xy)

    a = e.camara((0, -1, 0), [o])
    antes = (a.location - donde(o)).length
    v.acercar(a, o, 1, 20, .5)
    ir(20)
    assert abs((a.matrix_world.translation - donde(o)).length - antes / 2) < 1e-3
    v.enfocar(a, {1: o, 20: lejos})
    assert a.data.dof.focus_object is None
    ir(20)
    assert abs(a.data.dof.focus_distance - (antes / 2 + 3)) < .01, a.data.dof.focus_distance

    v.tomas({1: c, 10: a})
    ir(5)
    assert bpy.context.scene.camera == c
    ir(12)
    assert bpy.context.scene.camera == a

    # la etiqueta sigue a la pieza y mira a la cámara
    marco = v.etiqueta(o, "Tapa", a)
    e.animar(o, "location", {1: (1, 0, 0), 12: (2, 0, 0)}, "LINEAR")
    ir(12)
    assert cerca(marco.matrix_world.translation, donde(o), 1e-3)
    assert marco.matrix_world.col[2].to_3d().angle(a.matrix_world.col[2].to_3d()) < 1e-3
    assert o not in bpy.data.objects["Etiqueta_o_texto"].children


def mecanismos(t):
    # despiece: abre, vuelve exactamente al sitio y se suma al movimiento que ya hubiera
    e.nueva()
    pila = [e.caja(f"p{i}", (.1, .1, .02), pos=(0, 0, .02 * i), bisel=0) for i in range(4)]
    v.rotar(pila[3], (0, 0, 1), {1: 0, 200: 360})
    antes = [donde(o) for o in pila]
    fin = v.despiece(pila, .5, 1, 20, 5, 20, eje=(0, 0, 1))
    assert fin == 46
    ir(23)
    abierta = [e.limites([o]) for o in pila]
    assert abs(abierta[0][0].z + .01) < 1e-5  # la primera no se mueve: antes se hundía en el suelo
    assert all(abs(abierta[i + 1][0].z - abierta[i][1].z - .01) < 1e-4 for i in range(3)), abierta
    ir(fin)
    assert all(cerca(donde(o), p) for o, p in zip(pila, antes))
    e.nueva()
    cubos = [e.caja(f"c{i}", (.1,) * 3, pos=(x, 0, 0), bisel=0) for i, x in enumerate((-.1, 0, .1))]
    v.despiece([cubos[0], cubos[1:]], 1, 1, 10, 0, 0)
    ir(11)
    assert donde(cubos[0]).x < -.15 and abs((donde(cubos[2]) - donde(cubos[1])).x - .1) < 1e-5

    # engranajes: giran al revés, en proporción, y la rueda no se sale de su sitio aunque su origen esté en otro
    e.nueva()
    a, b, _ = mecanica.pareja(18, 36, 3, 10)
    a, b = e.pieza("a", a), e.pieza("b", b)
    centro, pa, pb = donde(b), puntos(a)[0], puntos(b)[0]
    ca = donde(a)
    v.engranes([(a, 18), (b, 36)], 40, 1)
    e.girar([a, b], 400)  # la vuelta de presentación no debe deshacer el giro propio
    ir(1)
    assert cerca(puntos(b)[0], pb)
    bpy.data.objects["Eje"].animation_data_clear()
    bpy.data.objects["Eje"].rotation_euler = (0, 0, 0)
    ir(11)
    qa, qb = puntos(a)[0], puntos(b)[0]
    assert abs((pa - ca).xy.angle_signed((qa - ca).xy) + math.pi / 2) < .02  # angle_signed es horario
    assert abs((pb - centro).xy.angle_signed((qb - centro).xy) - math.pi / 4) < .02
    assert cerca(donde(b).xy.to_3d(), centro.xy.to_3d(), 5e-4)

    # motor: en cualquier cuadro debe coincidir con `tren` calculado a ese ángulo
    e.nueva()
    medidas = dict(cilindros=2, diametro=80, carrera=80)
    objetos = {n: e.pieza(n, s, tolerancia=.2) for n, s in mecanica.tren(**medidas, angulo=30).items()}
    v.arrancar(objetos, **medidas, angulo=30, cuadros=36, vueltas=1)
    ir(12)  # 110 grados
    for n, s in mecanica.tren(**medidas, angulo=140).items():
        caja, malla = s.bounding_box(), list(zip(*puntos(objetos[n])))
        assert cerca(map(min, malla), Vector(caja.min) / 1000, 6e-4) and cerca(map(max, malla), Vector(caja.max) / 1000, 6e-4), n
    ir(37)
    assert cerca(donde(objetos["piston1"]), donde(objetos["bulon1"]), .03)
    e.nueva()  # y lo mismo en V
    medidas = dict(cilindros=6, diametro=80, carrera=80, v=60)
    objetos = {n: e.pieza(n, s, tolerancia=.2) for n, s in mecanica.tren(**medidas).items()}
    v.arrancar(objetos, **medidas, cuadros=36, vueltas=1)
    ir(12)
    for n, s in mecanica.tren(**medidas, angulo=110).items():
        caja, malla = s.bounding_box(), list(zip(*puntos(objetos[n])))
        assert cerca(map(min, malla), Vector(caja.min) / 1000, 6e-4) and cerca(map(max, malla), Vector(caja.max) / 1000, 6e-4), n

    # cilindro inclinado de un motor en V: la cabeza de la biela sigue a la muñequilla y el pistón no sale de su camisa
    e.nueva()
    biela = e.caja("biela", (.01, .01, .14), pos=(0, 0, .038 + .07), bisel=0)  # 76 de carrera, 140 de largo, arriba
    piston = e.cilindro("piston", .04, .04, pos=(0, 0, .178), bisel=0)
    par = [biela, piston]
    for o in par:
        o.matrix_world = e.Matrix.Rotation(math.radians(-30), 4, "X") @ o.matrix_basis
    bpy.context.view_layer.update()
    pie, cabeza = Vector((0, 0, -.07)), Vector((0, 0, .07))
    v.mover_cilindro(biela, [piston], 0, 76, 140, bancada=30, cuadros=36, vueltas=1)
    eje = Vector((0, math.sin(math.radians(30)), math.cos(math.radians(30))))
    for f in (1, 8, 19, 30):
        ir(f)
        g = math.radians(30 + 10 * (f - 1))
        assert cerca(biela.matrix_world @ pie, (0, .038 * math.sin(g), .038 * math.cos(g)))
        assert cerca(biela.matrix_world @ cabeza, donde(piston)) and donde(piston).cross(eje).length < 1e-4
    dos = e.unir(e.caja("a", (.1,) * 3, bisel=0), e.caja("b", (.1,) * 3, pos=(1, 0, 0), bisel=0))
    trozos = v.separar(dos)
    assert len(trozos) == 2 and donde(trozos[0]).x < .1 and donde(trozos[1]).x > .9

    e.nueva()
    o = e.pieza("v", mecanica.valvula(30, 6, 90))
    z = donde(o).z
    v.abrir_valvula(o, .009, 360, cuadros=72, vueltas=2)
    alturas = []
    for f in (1, 37, 73):
        ir(f)
        alturas.append(round(z - donde(o).z, 5))
    assert alturas == [0, .009, 0], alturas

    # luces y materiales
    m, luz = e.material("acero"), e.material("luz")
    e.caja("al_rojo", mat=m), e.caja("bombilla", mat=luz)
    v.calentar(m, {1: 20, 30: 1100})
    v.cambiar(m, "Base Color", {1: "#ff0000", 30: "#0000ff"})
    v.encender(luz, {1: 0, 30: 5})
    foco = bpy.data.objects.new("foco", bpy.data.lights.new("foco", "POINT"))
    bpy.context.collection.objects.link(foco)
    v.encender(foco, {1: 0, 30: 100})
    e.cielo_real()
    v.paso_del_dia({1: -5, 30: 40})
    p = m.node_tree.nodes["Principled BSDF"].inputs
    ir(1)
    assert p["Emission Strength"].default_value == 0 and foco.data.energy == 0
    ir(30)
    assert p["Emission Strength"].default_value > .4 and p["Base Color"].default_value[2] > .9
    assert abs(foco.data.energy - 100) < 1e-3
    cielo = next(n for n in bpy.context.scene.world.node_tree.nodes if n.type == "TEX_SKY")
    assert abs(math.degrees(cielo.sun_elevation) - 40) < .01
    assert falla(v.cambiar, e.material("madera"), "Base Color", {1: "#ffffff"})

    # corte: enseña la mitad y no toca la pieza; rayos X
    e.nueva()
    o = e.esfera("o", .5)
    hoja = v.corte([o], (0, -1, 0))
    assert abs(e.limites([o])[0].y) < 1e-4 and abs(min(x.co.y for x in o.data.vertices) + .5) < 1e-4
    assert e.limites()[1].x < .51  # la cuchilla no cuenta al encuadrar
    e.animar(hoja, "location", {1: (0, -1, 0), 20: (0, 0, 0)})
    ir(1)
    assert e.limites([o])[0].y < -.49

    # los rayos X dejan ver lo de dentro aunque haya muchas paredes delante
    e.nueva()
    e.esfera("dentro", .3, e.material("luz", "#ff0000", **{"Emission Strength": 1}))
    v.rayos_x([e.caja(f"c{i}", (1 + i / 20,) * 3, bisel=0) for i in range(20)])
    e.camara((0, -1, 0), tam=(64, 64))
    with tempfile.TemporaryDirectory() as t:
        e.render(f"{t}/x.png", 4)
        r, g, b = pixeles(f"{t}/x.png")[32, 32][:3]
    assert r > 2 * b, (r, g, b)

    # personajes
    e.nueva()
    brazo = e.cilindro("brazo", .1, 2, pos=(0, 0, 1), bisel=0)
    m = brazo.modifiers.new("s", "REMESH")
    m.mode, m.voxel_size = "VOXEL", .04
    bpy.ops.object.modifier_apply(modifier="s")
    huesos = v.esqueleto(brazo, {"alto": ((0, 0, .05), (0, 0, 1), None), "bajo": ((0, 0, 1), (0, 0, 1.95), "alto")})
    v.posar(huesos, "bajo", {1: (0, 0, 0), 10: (90, 0, 0)})
    v.gesto(brazo, "grueso", {1: 0, 10: 1}, lambda p: Vector((p.x * 2, p.y, p.z)))
    ir(1)
    assert abs(e.limites([brazo])[1].z - 2) < .05
    ir(10)
    a, b = e.limites([brazo])
    assert b.z < 1.4 and b.x > .17, (a, b)
    assert falla(v.posar, huesos, "nada", {1: (0, 0, 0)}) and falla(v.gesto, brazo, "nada", {1: 0})


def efectos(t):
    # reparto: cantidad parecida a la pedida, y encima de la superficie
    e.nueva()
    suelo, piedra = v.lienzo("suelo", 4, 4, pos=(0, 0, 1), detalle=4), e.esfera("piedra", .02, detalle=8)
    for alinear in (False, True):
        piedra2 = piedra.copy()
        bpy.context.collection.objects.link(piedra2)
        r = v.repartir(piedra2, suelo, 2000, alinear=alinear)
        copias = [i.matrix_world.translation.copy() for i in bpy.context.evaluated_depsgraph_get().object_instances
                  if i.is_instance and i.parent and i.parent.original == r]
        assert 1700 < len(copias) < 2300 and all(abs(p.z - 1) < 1e-3 and abs(p.x) <= 2 for p in copias), len(copias)
    # mar
    e.nueva()
    m = v.mar(lado=30, detalle=6, espuma=.5)
    z1 = [p.z for p in puntos(m)]
    ir(30)
    z2 = [p.z for p in puntos(m)]
    assert max(z1) > .05 and max(abs(a - b) for a, b in zip(z1, z2)) > .05
    # tela: cae sobre la bola, no la atraviesa y las esquinas clavadas no se mueven
    e.nueva()
    paño = v.tela(v.lienzo("paño", pos=(0, 0, 1), detalle=24), lambda p: p.x < -.49)
    v.ir_a(25)
    p = puntos(paño)
    assert min(q.z for q in p) < .75 and max(q.z for q in p if q.x < -.49) > .99
    e.nueva()
    bola = v.obstaculo(e.esfera("bola", .3))
    paño = v.tela(v.lienzo("paño", pos=(0, 0, .4), detalle=30))
    v.ir_a(30)
    p = puntos(paño)
    largo = [(p[a.vertices[0]] - p[a.vertices[1]]).length * 30 for a in paño.data.edges]
    assert .8 < sum(largo) / len(largo) < 1.15, sum(largo) / len(largo)  # cuelga lisa, no encogida ni arrugada
    giros = _giros(paño)
    assert sum(giros) / len(giros) < .5, sum(giros) / len(giros)
    assert min(q.length for q in p) > .29 and min(q.z for q in p) < .2, min(q.z for q in p)
    # blando: se aplasta, se recupera y no se hunde, con cualquier tamaño y malla (antes solo valía para un caso)
    for alto, detalle, suelo in ((.1, 24, .4), (.3, 48, .05), (1, 12, .1), (.3, 0, .1)):
        e.nueva()
        v.obstaculo(e.caja("suelo", (6, 6, suelo), pos=(0, 0, -suelo / 2), bisel=0))
        g = e.esfera("g", alto / 2, pos=(0, 0, alto), detalle=detalle) if detalle else e.caja("g", (alto,) * 3, pos=(0, 0, alto))
        v.blando(g)
        altos = []
        for c in range(1, 61):
            ir(c)
            a, b = e.limites([g])
            assert a.z > -.05 * alto, (alto, detalle, c, a.z)
            altos.append((b.z - a.z) / alto)
        assert min(altos) < .95 and altos[-1] > .93 and a.z < .15 * alto, (alto, detalle, min(altos), altos[-1], a.z)
    # chispas
    e.nueva()
    o = e.caja("o", (.1,) * 3)
    v.chispas(o, 100, 1, 5)
    v.ir_a(8)
    vivas = o.evaluated_get(bpy.context.evaluated_depsgraph_get()).particle_systems[0].particles
    assert sum(x.alive_state == "ALIVE" for x in vivas) > 50
    assert falla(v.tela, v.lienzo("x"), lambda p: False)


def fluidos(t):
    e.nueva()
    e.camara((0, -1, 0), [e.caja("zona", (1, 1, 2), pos=(0, 0, 1))], tam=(90, 160))
    bpy.data.objects.remove(bpy.data.objects["zona"])
    fuente = e.esfera("fuente", .12, pos=(0, 0, .25), detalle=16)
    v.humo(fuente, (1, 1, 2), (0, 0, 1), t / "humo", 20, fuego=True, resolucion=32)
    fuente.hide_render = True
    ir(1)
    antes = pixeles(e.render(t / "h1.png", 8, transparente=True))[..., 3].sum()
    ir(20)
    despues = pixeles(e.render(t / "h2.png", 8, transparente=True))
    assert despues[..., 3].sum() > antes + 50, (antes, despues[..., 3].sum())
    assert falla(v.humo, fuente, (1, 1, 2), (5, 0, 1), t / "fuera", 5)
    assert falla(v.humo, fuente, (1, 1, 2), (0, 0, 1), t / "humo", 5)  # no pisa un cálculo guardado
    # física del agua: cae a 9,81, no pierde volumen, queda en reposo y no entra en un obstáculo
    import fluidos
    solido = e.np.zeros((24, 24, 24), bool)
    solido[8:16, 8:16, :6] = True
    a, gota, lleno = fluidos.Agua((24, 24, 24), 1 / 24), e.np.zeros((24, 24, 24), bool), e.np.zeros((24, 24, 24), bool)
    gota[8:14, 8:14, 14:20] = lleno[:8, :, 6:] = True
    a.llenar(gota)
    for _ in range(4):
        a.paso(1 / 48)
    assert abs(a.v[:, 2].mean() + 9.81 * 4 / 48) < .05, a.v[:, 2].mean()
    a = fluidos.Agua((24, 24, 24), 1 / 24, solido)
    a.llenar(lleno)
    for _ in range(130):
        a.paso(1 / 48)
    assert not a.solido[tuple(a.p.astype(int).T)].any() and abs(a.v).mean() < .25, abs(a.v).mean()
    ocupa = (a.densidad() > .4).sum() / lleno.sum()
    assert .92 < ocupa < 1.08, ocupa  # sin EMPUJE en los dos sentidos ganaba un 30 %
    # el gas no se crea ni se destruye al moverse: la velocidad no tiene divergencia
    g = fluidos.Gas((16, 16, 32), 1 / 16)
    foco = e.np.zeros((16, 16, 32), bool)
    foco[6:10, 6:10, 2:5] = True
    for _ in range(45):
        g.paso(1 / 48, foco)
    assert abs(fluidos._divergencia(g.vel)).max() < 1e-3 and g.humo[:, :, 12:].sum() > 5
    e.nueva()
    agua = v.liquido(e.caja("a", (.4,) * 3, pos=(0, 0, .7), bisel=0), (1, 1, 1), (0, 0, .5), t / "agua", 16, resolucion=32)
    assert not e.superpuestas()
    ir(2)
    alto = e.limites([agua])
    ir(16)
    bajo = e.limites([agua])
    assert alto[0].z > .3 and bajo[0].z < .1, (alto, bajo)


def videos(t):
    def datos(ruta):
        return subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=codec_type,pix_fmt,nb_frames,width",
                               "-of", "csv", str(ruta)], capture_output=True, text=True, check=True).stdout

    e.nueva()
    o = e.caja("o", (.1,) * 3, e.material("mate", "#ff0000"))
    e.estudio()
    a, b = e.camara(tam=(160, 90)), e.camara((0, 0, 1), tam=(160, 90))
    v.tomas({1: a, 4: b})
    e.animar(o, "location", {1: (0, 0, 0), 6: (.02, 0, 0)})
    subprocess.run(["ffmpeg", "-loglevel", "error", "-f", "lavfi", "-i", "sine=duration=5", str(t / "s.wav")], check=True)
    # corte a medias: ffmpeg falla, los cuadros quedan, y al reanudar solo se rehace el último
    ruta, orden = t / "v.mp4", subprocess.run
    e.subprocess.run = lambda *a, **k: (_ for _ in ()).throw(KeyboardInterrupt)
    try:
        e.video(ruta, 6, muestras=1)
        raise SystemExit("no simuló el corte")
    except KeyboardInterrupt:
        pass
    finally:
        e.subprocess.run = orden
    cuadros = t / "v_cuadros"
    assert len(list(cuadros.glob("*.png"))) == 6
    assert abs(pixeles(cuadros / "0003.png") - pixeles(cuadros / "0004.png")).mean() > .01  # cambió de cámara
    (cuadros / "0005.png").unlink()
    assert falla(e.video, ruta, 6, muestras=2, reanudar=True) and len(list(cuadros.glob("*.png"))) == 5
    marca = (cuadros / "0002.png").stat().st_mtime_ns
    visto = []
    e.subprocess.run = lambda *a, **k: (visto.append((cuadros / "0002.png").stat().st_mtime_ns), orden(*a, **k))[1]
    e.video(ruta, 6, muestras=1, reanudar=True, sonido=t / "s.wav")
    e.subprocess.run = orden
    assert visto == [marca] and not cuadros.exists()
    salida = datos(ruta)
    assert "audio" in salida and ",6" in salida, salida
    dura = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(ruta)],
                                capture_output=True, text=True).stdout)
    assert dura < .35, dura  # el sonido no alarga el video
    # borrador a mitad de tamaño y sin dejar rastro; transparencia
    e.video(t / "b.mp4", 2, borrador=True)
    assert ",80," in datos(t / "b.mp4") and bpy.context.scene.render.resolution_percentage == 100
    e.video(t / "t.mov", 2, muestras=1, transparente=True)
    assert "yuva" in datos(t / "t.mov"), datos(t / "t.mov")
    assert falla(e.video, t / "x.mp4", 2, transparente=True) and falla(e.video, t / "x.mp4", 2, sonido=t / "no.wav")
    alfa = pixeles(e.render(t / "a.png", 4, transparente=True))[..., 3]
    assert alfa.min() < .05 and alfa.max() > .95
    assert pixeles(e.render(t / "a.png", 1))[..., 3].min() == 1


if __name__ == "__main__":
    for nombre in sys.argv[1:] or ["camaras", "mecanismos", "efectos", "fluidos", "videos"]:
        with tempfile.TemporaryDirectory() as t:
            globals()[nombre](Path(t))
    print("OK")
