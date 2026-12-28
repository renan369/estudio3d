"""Movimiento y efectos para `estudio3d`: cámaras, tomas, despieces, mecanismos, luces, agua, humo, tela y personajes.

Metros, grados y cuadros (24 = 1 segundo). Las claves son siempre {cuadro: valor}. Orden: modelar → mecanismos →
`despiece` → `girar` → cámaras → efectos con `carpeta` (se calculan al llamarlos) → `video(borrador=True)` → `video`.
"""
import itertools
import math
from pathlib import Path

import bpy
import fluidos
import mecanica
import numpy as np
import transmision
from estudio3d import (_activar, _listo, _maciza, animar, caja, color, esfera, limites, material,
                       movil, texto, tubo)
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree


def _vacio(nombre, pos=(0, 0, 0)):
    o = bpy.data.objects.new(nombre, None)
    bpy.context.collection.objects.link(o)
    o.location = pos
    return o


def _hijo(o, padre):
    """Cuelga `o` de `padre` sin moverlo."""
    bpy.context.view_layer.update()
    o.parent, o.matrix_parent_inverse = padre, padre.matrix_world.inverted()


def _centro(o):
    """Centro de un objeto, de una lista de objetos (un motor son muchas piezas) o el propio punto."""
    if isinstance(o, (list, tuple)) and o and isinstance(o[0], bpy.types.Object):
        bpy.context.view_layer.update()
        return sum(limites(o), Vector()) / 2
    if isinstance(o, bpy.types.Object):
        bpy.context.view_layer.update()
        if o.type == "EMPTY":
            return o.matrix_world.translation.copy()
        a, b = limites([o])
        return (a + b) / 2
    return Vector(o)


def _ancla(o):
    """Punto que va pegado al centro de `o`; las piezas de CAD tienen el origen en otro sitio."""
    a = _vacio("Ancla", _centro(o))
    if isinstance(o, bpy.types.Object):
        _hijo(a, o)
    return a


def _regla(o, tipo, objetivo, **ajustes):
    r = o.constraints.new(tipo)
    r.target = objetivo
    for k, v in ajustes.items():
        setattr(r, k, v)
    return r


def ir_a(cuadro):
    """Coloca la escena en `cuadro` pasando por todos los anteriores, que es lo que necesitan tela, chispas y física. Usarla
    antes de `render` y para encuadrar un despiece abierto. `video` ya lo hace solo."""
    for c in range(1, cuadro + 1):
        bpy.context.scene.frame_set(c)


# ---------- cámara ----------

def seguir(camara, objetivo):
    """La cámara mira siempre a `objetivo` (objeto, lista de objetos quieta o punto), y si tiene `desenfoque`, lo mantiene enfocado."""
    for r in [r for r in camara.constraints if r.type == "TRACK_TO"]:
        camara.constraints.remove(r)
    ancla = _ancla(objetivo)
    _regla(camara, "TRACK_TO", ancla, track_axis="TRACK_NEGATIVE_Z", up_axis="UP_Y")
    camara.data.dof.focus_object = ancla
    return ancla


def recorrido(camara, claves, mirar, curva="BEZIER"):
    """Pasa por {cuadro: (x, y, z)} mirando a `mirar`."""
    animar(camara, "location", claves, curva)
    return seguir(camara, mirar)


def orbita(camara, alrededor, inicio=1, fin=96, grados=360, sube=0.0):
    """Rodea a `alrededor` a la distancia actual; `sube` en metros a lo largo de la vuelta."""
    centro = _centro(alrededor)
    radio, n = camara.location - centro, fin - inicio
    if n < 1:
        raise ValueError("fin debe ser mayor que inicio")
    return recorrido(camara, {inicio + i: centro + Matrix.Rotation(math.radians(grados * i / n), 3, "Z") @ radio
                              + Vector((0, 0, sube * i / n)) for i in range(n + 1)}, alrededor, "LINEAR")


def acercar(camara, objetivo, inicio=1, fin=48, factor=0.5):
    """Travelling hacia `objetivo`; `factor` 0,5 = acaba a la mitad de distancia, 2 = se aleja al doble."""
    c, desde = _centro(objetivo), camara.location.copy()
    return recorrido(camara, {inicio: desde, fin: c + (desde - c) * factor}, objetivo)


def enfocar(camara, claves, apertura=2.8):
    """Cambia el foco de un objeto a otro: {1: vaso, 40: botella}. Llamar después de mover la cámara."""
    d, esc, distancias = camara.data, bpy.context.scene, {}
    d.dof.use_dof, d.dof.aperture_fstop, d.dof.focus_object = True, apertura, None
    antes = esc.frame_current
    for cuadro, o in claves.items():
        esc.frame_set(cuadro)
        distancias[cuadro] = -(camara.matrix_world.inverted() @ _centro(o)).z
        if distancias[cuadro] <= 0:
            raise ValueError(f"cuadro {cuadro}: el objeto queda detrás de la cámara")
    esc.frame_set(antes)
    animar(d.dof, "focus_distance", distancias)


def tomas(cortes):
    """Montaje por cortes: {1: camara_a, 49: camara_b}. Crear cada cámara con `estudio3d.camara`."""
    esc = bpy.context.scene
    esc.timeline_markers.clear()
    for cuadro, c in cortes.items():
        esc.timeline_markers.new(f"Toma {cuadro}", frame=cuadro).camera = c
    esc.camera = cortes[min(cortes)]


# ---------- despiece y mecanismos ----------

def despiece(piezas, distancia=0.6, inicio=1, abrir=36, pausa=24, cerrar=36, eje=None):
    """Abre el conjunto y lo vuelve a armar; devuelve el último cuadro. Una lista dentro de `piezas` se mueve junta.
    Sin `eje`, cada pieza se aleja del centro (`distancia` 1 = al doble). Con `eje`, p. ej. (0, 0, 1), se ponen en fila en su
    orden actual, separadas `distancia` veces el tamaño medio, y la primera no se mueve. Crear `estudio` y `camara` con
    el conjunto abierto (`ir_a(inicio + abrir)`) para que quepa y no atraviese el suelo. `cerrar=0` lo deja abierto. Suma al movimiento que ya haya."""
    grupos = [list(p) if isinstance(p, (list, tuple)) else [p] for p in piezas]
    bpy.context.view_layer.update()
    cajas = [limites(g) for g in grupos]
    centros = [(a + b) / 2 for a, b in cajas]
    if eje:
        eje = Vector(eje).normalized()
        largos = [sum(abs(eje[k]) * (b - a)[k] for k in range(3)) for a, b in cajas]
        hueco, orden = distancia * sum(largos) / len(largos), sorted(range(len(grupos)), key=lambda i: centros[i].dot(eje))
        destino, borde = {}, 0.0
        for i in orden:
            destino[i] = borde + largos[i] / 2
            borde += largos[i] + hueco
        quieta = destino[orden[0]] - centros[orden[0]].dot(eje)
        saltos = [eje * (destino[i] - quieta - centros[i].dot(eje)) for i in range(len(grupos))]
    else:
        a, b = Vector(map(min, zip(*(c[0] for c in cajas)))), Vector(map(max, zip(*(c[1] for c in cajas))))
        saltos = [(c - (a + b) / 2) * distancia for c in centros]
    lejos = max((s.length for s in saltos), default=0) or 1
    for g, salto in zip(grupos, saltos):
        espera = round(0.4 * abrir * (1 - salto.length / lejos))  # primero salen las de fuera, que son las que estorban
        for o in dict.fromkeys(movil(x) for x in g):
            local = (o.parent.matrix_world @ o.matrix_parent_inverse).to_3x3().inverted() @ salto if o.parent else salto
            claves = {inicio + espera: (0, 0, 0), inicio + abrir: local}
            if cerrar:
                claves |= {inicio + abrir + pausa: local, inicio + abrir + pausa + cerrar - espera: (0, 0, 0)}
            animar(o, "delta_location", claves)
    return inicio + abrir + (pausa + cerrar if cerrar else 0)


def rotar(objetos, eje, claves, punto=None, curva="LINEAR"):
    """Gira alrededor de un `eje` que pasa por `punto` (si falta, el centro): rotar(rueda, (0, 1, 0), {1: 0, 97: 720})."""
    objetos = objetos if isinstance(objetos, (list, tuple)) else [objetos]
    if punto is None:
        bpy.context.view_layer.update()
        a, b = limites(objetos)
        punto = (a + b) / 2
    pivote = _vacio("Giro", punto)
    pivote["giro"], pivote.rotation_mode = True, "AXIS_ANGLE"
    eje = Vector(eje).normalized()
    for o in dict.fromkeys(movil(o) for o in objetos):
        _hijo(o, pivote)
    animar(pivote, "rotation_axis_angle", {c: (math.radians(g), *eje) for c, g in claves.items()}, curva)
    return pivote


def engranes(cadena, cuadros=96, vueltas=1.0, eje=(0, 0, 1), inicio=1):
    """Hace girar engranajes que se tocan en fila: [(pinon, 18), (rueda, 36), ...]; `vueltas` son las del primero."""
    z1 = cadena[0][1]
    for i, (o, dientes) in enumerate(cadena):
        rotar(o, eje, {inicio: 0, inicio + cuadros: (-1) ** i * 360 * vueltas * z1 / dientes})


def planetario(piezas, sol=18, planeta=18, cuadros=96, vueltas=1.0, inicio=1):
    """Mueve un tren de `transmision.planetario` ({nombre: objeto}, sin mover de su sitio) con la corona fija; `vueltas`, las
    del sol; los demás números, sus dientes. Eje en Z."""
    centro, porta = _centro(piezas["sol"]), vueltas * sol / (2 * (sol + planeta))
    giro = lambda v: {inicio: 0, inicio + cuadros: 360 * v}
    rotar(piezas["sol"], (0, 0, 1), giro(vueltas))
    satelites = [o for n, o in piezas.items() if n.startswith("planeta")]
    for o in satelites:  # sobre su eje, y todos juntos alrededor del sol
        rotar(o, (0, 0, 1), giro(-(vueltas - porta) * sol / planeta))
    rotar([*satelites, piezas["portasatelites"]], (0, 0, 1), giro(porta), punto=centro)


def mover_correa(o, poleas, avance, paso=8.0, cuadros=96, inicio=1, de_cadena=False):
    """Hace circular una correa o una cadena por `poleas` ((y, z, diámetro) en mm; ver `transmision.trazado`), también si viene de otro
    programa y está en su sitio. `avance`: mm en total; con signo menos, en el sentido del reloj (Y a la derecha, Z arriba). Avanza un
    diente y vuelve a empezar, que se ve igual, así que vale para cualquier duración."""
    _, en, donde = transmision.trazado(poleas, paso if de_cadena else 0.0)
    if de_cadena:
        paso *= 2  # los eslabones se repiten de dos en dos
    m, n = o.matrix_world.copy(), len(o.data.vertices)
    m = np.array(m)
    local = np.empty(3 * n, np.float32)
    o.data.vertices.foreach_get("co", local)
    mundo = local.reshape(-1, 3) @ m[:3, :3].T + m[:3, 3]
    s, fuera = donde(1000 * mundo[:, 1:])
    if abs(fuera).max() > 3 * paso:
        raise ValueError(f"{o.name} no va por esas poleas: hay puntos a {abs(fuera).max():.0f} mm del recorrido")
    if not o.data.shape_keys:
        o.shape_key_add(name="Base")
    # shortcut: 8 posiciones por paso y en línea recta entre ellas; en poleas de menos de 10 dientes se notaría
    partes = 8
    for k in range(1, partes + 1):
        nuevo = mundo.copy()
        nuevo[:, 1:] = en(s + paso * k / partes, fuera) / 1000
        clave = o.shape_key_add(name=f"Avance{k}", from_mix=False)
        clave.data.foreach_set("co", ((nuevo - m[:3, 3]) @ np.linalg.inv(m[:3, :3]).T).astype(np.float32).ravel())
        ahora = lambda c: (avance * c / cuadros / paso) % 1 * partes
        animar(clave, "value", {inicio + c: max(0.0, 1 - abs(ahora(c) - k))
                                for c in range(cuadros + 1)}, "CONSTANT")  # sin mezclar el final de un paso con el comienzo


def arrancar(piezas, cilindros=4, diametro=86.0, carrera=86.0, angulo=0.0, largo_biela=None, cuadros=96, vueltas=2.0,
             inicio=1, v=None, marcha=None):
    """Pone en marcha un motor de `mecanica.tren` o de `transmision.motor`. `piezas` = {nombre: objeto} con sus nombres y sin
    mover de su sitio; las medidas (mm), `angulo` y `v`, los mismos que se le dieron. Con `marcha`, la que devuelve
    `transmision.motor`, no hace falta ninguna medida y se mueven también levas, válvulas y correa; dos vueltas son un ciclo.
    Más de media vuelta cada 8 cuadros se ve a saltos, y la correa necesita bastante menos."""
    if marcha is None:
        marcha = {"carrera": carrera, "largo_biela": largo_biela or mecanica.largo_biela_habitual(diametro, carrera),
                  "cilindros": [(i, f + angulo - b, b) for i, (f, b) in enumerate(mecanica.codos(cilindros, v), 1)]}
    giro = lambda parte: {inicio: 0, inicio + cuadros: -360 * vueltas * parte}
    rotar([piezas[n] for n in ("ciguenal", "polea_ciguenal") if n in piezas], (1, 0, 0), giro(1), punto=(0, 0, 0))
    for i, fase, bancada in marcha["cilindros"]:
        mover_cilindro(piezas[f"biela{i}"], [piezas[f"piston{i}"], piezas[f"bulon{i}"]], fase, marcha["carrera"],
                       marcha["largo_biela"], bancada, cuadros, vueltas, inicio)
    for nombre, y, z in marcha.get("arboles", ()):
        rotar(piezas[nombre], (1, 0, 0), giro(1 / 2), punto=(0, y / 1000, z / 1000))
    for nombre, centro, fuera, base, alzada in marcha.get("valvulas", ()):
        o, a = piezas[nombre], math.radians(fuera)
        p, eje = o.location.copy(), Vector((0, -math.sin(a), -math.cos(a)))
        abre = lambda grados: mecanica.alzada_leva((grados - centro) / 2, base, alzada) / 1000
        animar(o, "location", {inicio + c: p + eje * (abre(360 * vueltas * c / cuadros) - abre(0)) for c in range(cuadros + 1)},
               "LINEAR")
    if "correa" in marcha:
        c = marcha["correa"]
        mover_correa(piezas["correa"], c["poleas"], -vueltas * c["dientes"] * c["paso"], c["paso"], cuadros, inicio)


def mover_cilindro(biela, suben, fase, carrera, largo_biela, bancada=0.0, cuadros=96, vueltas=2.0, inicio=1):
    """Mueve una biela y lo que sube con ella (`suben`: pistón, bulón, segmentos) de un motor cualquiera, en V o en línea, con
    el cigüeñal sobre X en el origen. `fase`: grados que le faltan o sobran a la muñequilla, tal como están puestas las piezas,
    respecto al punto más alto de su cilindro. `bancada`: inclinación del cilindro (+ hacia +Y). Medidas en mm.
    El cigüeñal se gira aparte: rotar(ciguenal, (1, 0, 0), {1: 0, cuadros + 1: -360 * vueltas}, punto=(0, 0, 0))."""
    lado = Matrix.Rotation(math.radians(-bancada), 4, "X")

    def marco(grados):
        y, z, inclina, alto = mecanica.posicion(grados, carrera, largo_biela)
        return lado @ Matrix.Translation((0, y / 1000, z / 1000)) @ Matrix.Rotation(inclina, 4, "X"), alto / 1000

    base, alto0 = marco(fase)
    base, reposo = base.inverted(), biela.matrix_basis.copy()
    sitios, giros, alturas = {}, {}, {}
    for c in range(cuadros + 1):
        m, alto = marco(fase + 360 * vueltas * c / cuadros)
        m = m @ base @ reposo
        sitios[inicio + c], alturas[inicio + c] = m.translation.copy(), alto - alto0
        giros[inicio + c] = [math.degrees(x) for x in m.to_euler("XYZ")]
    animar(biela, "location", sitios, "LINEAR")
    animar(biela, "rotation_euler", giros, "LINEAR")
    for o in suben:
        p = o.location.copy()
        animar(o, "location", {c: p + lado.to_3x3() @ Vector((0, 0, z)) for c, z in alturas.items()}, "LINEAR")


def separar(o):
    """Parte un objeto en sus trozos sueltos, p. ej. los seis pistones que vienen en una sola malla. De menor a mayor X."""
    _activar(o)
    bpy.ops.mesh.separate(type="LOOSE")
    return sorted(bpy.context.selected_objects, key=lambda x: _centro(x).x)


def choques(objetos=None, cuadros=None, margen=2e-4):
    """Piezas que se atraviesan mientras se mueven: [(a, b, [cuadros])], y [] si ninguna. `cuadros`: cuáles mirar; por defecto, 24
    repartidos por la animación. `margen` en metros: lo que se tolera, porque las que van ajustadas se rozan al hacerse malla.
    No ve un choque que ocurra solo entre dos de los cuadros mirados."""
    esc = bpy.context.scene
    objetos = objetos or [o for o in esc.objects if o.type == "MESH" and not o.hide_render and o.name not in ("Fondo", "Niebla")]
    if cuadros is None:
        cuadros = sorted({round(c) for c in np.linspace(esc.frame_start, esc.frame_end, 24)})
    antes, choca, vistos, locales = esc.frame_current, {}, {}, {}
    try:
        for c in cuadros:
            ir_a(c)
            dg, datos = bpy.context.evaluated_depsgraph_get(), []
            for o in objetos:
                deforma = o.data.shape_keys or any(m.type in ("ARMATURE", "CLOTH", "SOFT_BODY") for m in o.modifiers)
                if deforma or o not in locales:
                    ev = o.evaluated_get(dg)
                    d = ev.to_mesh()
                    d.calc_loop_triangles()
                    co, no, tri = np.empty(3 * len(d.vertices)), np.empty(3 * len(d.vertices)), np.empty(3 * len(d.loop_triangles), int)
                    d.vertices.foreach_get("co", co)
                    d.vertices.foreach_get("normal", no)
                    d.loop_triangles.foreach_get("vertices", tri)
                    ev.to_mesh_clear()
                    locales[o] = co.reshape(-1, 3), no.reshape(-1, 3), tri.reshape(-1, 3)
                co, no, tri = locales[o]
                m = np.array(o.matrix_world)
                no = no @ np.linalg.inv(m[:3, :3])
                no /= np.maximum(np.linalg.norm(no, axis=1), 1e-12)[:, None]
                puntos = co @ m[:3, :3].T + m[:3, 3] - no * margen / 2  # cada una se encoge la mitad del margen
                datos.append((o, puntos, tri, puntos.min(0), puntos.max(0), None if deforma else m))
            arboles = {}

            def arbol(o, puntos, tri):
                if o not in arboles:
                    arboles[o] = BVHTree.FromPolygons(puntos.tolist(), tri.tolist())
                return arboles[o]

            for (a, pa, ta, a1, a2, ma), (b, pb, tb, b1, b2, mb) in itertools.combinations(datos, 2):
                if (a1 > b2).any() or (b1 > a2).any():
                    continue
                junto = None if ma is None or mb is None else np.linalg.inv(ma) @ mb
                previo = vistos.get((a, b))
                if junto is not None and previo and np.abs(previo[0] - junto).max() < 1e-6:
                    toca = previo[1]  # van juntas: no hace falta volver a mirar
                else:
                    x, y = arbol(a, pa, ta), arbol(b, pb, tb)
                    toca = bool(x.overlap(y)) or _dentro_de(pa[0], y) or _dentro_de(pb[0], x)
                    vistos[a, b] = None if junto is None else (junto, toca)
                if toca:
                    choca.setdefault((a.name, b.name), []).append(c)
    finally:
        ir_a(antes)
    return [(a, b, c) for (a, b), c in choca.items()]


def _dentro_de(punto, arbol):
    """Una pieza entera dentro de otra no cruza ninguna cara: se cuenta cuántas atraviesa un rayo."""
    rayo, desde, veces = Vector((0.5377, 0.8339, 0.1236)).normalized(), Vector(punto), 0
    while (dado := arbol.ray_cast(desde, rayo))[0] is not None:
        desde, veces = dado[0] + rayo * 1e-6, veces + 1
    return veces % 2 == 1


def abrir_valvula(o, alzada, centro, duracion=240.0, cuadros=96, vueltas=2.0, eje=(0, 0, -1), inicio=1):
    """Abre y cierra una válvula al compás de `arrancar`. `centro`: grados de cigüeñal (0-720) de máxima apertura;
    `duracion`: grados que está abierta; `alzada` en metros. Curva suave, no la de una leva concreta."""
    p, eje, claves = o.location.copy(), Vector(eje).normalized(), {}
    for c in range(cuadros + 1):
        lejos = (360 * vueltas * c / cuadros - centro + 360) % 720 - 360
        sube = math.cos(math.pi * lejos / duracion) ** 2 if abs(lejos) < duracion / 2 else 0
        claves[inicio + c] = p + eje * alzada * sube
    animar(o, "location", claves, "LINEAR")


# ---------- luces y materiales que cambian ----------

def cambiar(m, entrada, claves):
    """Anima una entrada del material: cambiar(m, "Base Color", {1: "#ff0000", 48: "#00ff00"}) o "Roughness", etc."""
    e = m.node_tree.nodes["Principled BSDF"].inputs[entrada]
    if e.links:
        raise ValueError(f"«{entrada}» ya la gobierna una textura, la veta o el desgaste")
    animar(e, "default_value", {c: color(v) if isinstance(v, str) else v for c, v in claves.items()})


def encender(luz, claves):
    """Enciende o apaga una luz (vatios) o un material "luz" (fuerza): {1: 0, 24: 6}."""
    if isinstance(luz, bpy.types.Material):
        cambiar(luz, "Emission Strength", claves)
    else:
        animar(luz.data, "energy", claves)


def calentar(m, claves):
    """Metal al rojo: {1: 20, 60: 1100} en °C. El color es el de un cuerpo negro; el brillo es aproximado y empieza a 525 °C."""
    arbol = m.node_tree
    p, n = arbol.nodes["Principled BSDF"], arbol.nodes.new("ShaderNodeBlackbody")
    arbol.links.new(n.outputs[0], p.inputs["Emission Color"])
    a, b, grados, brillo = min(claves), max(claves), {}, {}
    pasos = sorted(claves)
    for c in range(a, b + 1):
        i = max(k for k, x in enumerate(pasos) if x <= c)
        j = min(i + 1, len(pasos) - 1)
        t = (c - pasos[i]) / (pasos[j] - pasos[i]) if j > i else 0
        g = claves[pasos[i]] * (1 - t) + claves[pasos[j]] * t
        grados[c], brillo[c] = max(800, g + 273.15), 0.5 * max(0, (g - 525) / 575) ** 2
    animar(n.inputs[0], "default_value", grados, "LINEAR")
    cambiar(m, "Emission Strength", brillo)


def paso_del_dia(claves, giro=None):
    """Mueve el sol de `cielo_real` (llamarla antes): {1: -4, 96: 40} son grados sobre el horizonte. `giro`, igual."""
    n = next((n for n in bpy.context.scene.world.node_tree.nodes if n.type == "TEX_SKY"), None)
    if not n:
        raise ValueError("Llamar antes a cielo_real()")
    animar(n, "sun_elevation", {c: math.radians(a) for c, a in claves.items()})
    if giro:
        animar(n, "sun_rotation", {c: math.radians(180 - a) for c, a in giro.items()})


# ---------- efectos ----------

def mar(nombre="Mar", lado=50, viento=8.0, oleaje=1.0, espuma=0.0, cuadros=96, fps=24, detalle=12, mat=None, semilla=0):
    """Superficie de mar animada, centrada en z = 0. `viento` en m/s; `oleaje` multiplica la altura de ola; `espuma` 0-1."""
    o = bpy.data.objects.new(nombre, bpy.data.meshes.new(nombre))
    bpy.context.collection.objects.link(o)
    m = mat or material("vidrio", "#0b3a46", Roughness=0.06, IOR=1.33, **{"Transmission Weight": 0.0})
    o.data.materials.append(m)
    d = o.modifiers.new("oceano", "OCEAN")
    d.spatial_size, d.wind_velocity, d.wave_scale, d.random_seed = int(lado), viento, oleaje, semilla
    d.resolution = d.viewport_resolution = detalle
    if espuma:
        d.use_foam, d.foam_layer_name, d.foam_coverage = True, "espuma", espuma - 0.5
        if not mat:
            n, mezcla = m.node_tree.nodes.new("ShaderNodeAttribute"), m.node_tree.nodes.new("ShaderNodeMix")
            n.attribute_name, mezcla.data_type = "espuma", "RGBA"
            mezcla.inputs[6].default_value, mezcla.inputs[7].default_value = color("#0b3a46"), color("#e8f0f0")
            m.node_tree.links.new(n.outputs["Fac"], mezcla.inputs[0])
            m.node_tree.links.new(mezcla.outputs[2], m.node_tree.nodes["Principled BSDF"].inputs["Base Color"])
    animar(d, "time", {1: 0, cuadros + 1: cuadros / fps}, "LINEAR")
    return o


def obstaculo(o, roce=5.0, grosor=0.005):
    """Hace que tela, objetos blandos y chispas choquen con `o`. `grosor`: a cuántos metros empieza el choque."""
    if not any(m.type == "COLLISION" for m in o.modifiers):
        o.modifiers.new("choque", "COLLISION")
    c = o.collision
    # por dentro, Blender supone 20 cm: si la pieza es más delgada, aplasta lo que le cae encima
    c.thickness_outer, c.thickness_inner, c.cloth_friction = grosor, 0.02, roce
    return o


def _grupo(o, fijos):
    g = o.vertex_groups.new(name="fijos")
    g.add([v.index for v in o.data.vertices if fijos(o.matrix_world @ v.co)], 1, "REPLACE")
    if not any(v.groups for v in o.data.vertices):
        raise ValueError("Ningún vértice cumple `fijos`")
    return g.name


def tela(o, fijos=None, peso=0.3, rigidez=15.0, viento=None):
    """Tela que cae y se pliega. `o` debe tener muchos vértices (ver `lienzo`). `fijos`: función del punto que lo deja
    clavado, p. ej. lambda p: p.z > 1.99. `viento`: (dirección, fuerza)."""
    bpy.context.view_layer.update()
    grupo = _grupo(o, fijos) if fijos else ""
    m = o.modifiers.new("tela", "CLOTH")
    s = m.settings
    s.mass, s.tension_stiffness, s.compression_stiffness, s.vertex_group_mass = peso, rigidez, rigidez, grupo
    s.quality, s.bending_stiffness = 8, 0.3
    d = o.data
    lado = sum((d.vertices[a.vertices[0]].co - d.vertices[a.vertices[1]].co).length for a in d.edges) / len(d.edges)
    choque = m.collision_settings
    # si los vértices vecinos ya nacen «chocando», la tela se arruga entera
    choque.use_self_collision, choque.self_distance_min, choque.distance_min = True, min(0.015, 0.4 * lado), 0.005
    if viento:
        _viento(*viento)
    return o


def _viento(direccion, fuerza):
    v = _vacio("Viento")
    v.rotation_euler = Vector(direccion).to_track_quat("Z", "Y").to_euler()
    _activar(v)
    bpy.ops.object.forcefield_toggle()
    v.field.type, v.field.strength, v.field.noise = "WIND", fuerza, 1.0
    return v


def lienzo(nombre, ancho=1.0, alto=1.0, mat=None, pos=(0, 0, 0), rot=(0, 0, 0), detalle=50):
    """Plano con `detalle` cuadros por lado, listo para `tela` o para repartir cosas encima."""
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=detalle, y_subdivisions=detalle, size=1)
    bpy.context.object.data.transform(Matrix.Diagonal((ancho, alto, 1, 1)))
    return _listo(nombre, mat, pos, rot)


def blando(o, firmeza=0.3):
    """Gelatina, goma o cojín: cae, se aplasta y recupera. `firmeza` 0-1; con 0 se queda medio aplastado. El suelo necesita
    `obstaculo`. Se simula una jaula de 64 puntos que deforma a `o`: así da igual su tamaño y su malla."""
    bpy.context.view_layer.update()
    a, b = limites([o])
    n, puntos = 4, list(itertools.product(range(4), repeat=3))
    vertices = [a + Vector([(b - a)[k] * p[k] / (n - 1) for k in range(3)]) for p in puntos]
    muelles = [(i, j) for (i, p), (j, q) in itertools.combinations(enumerate(puntos), 2)
               if max(abs(x - y) for x, y in zip(p, q)) == 1]
    caras = []
    for k, lado, i, j in itertools.product(range(3), (0, n - 1), range(n - 1), range(n - 1)):
        c = []
        for x, y in ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)):
            p = [x, y]
            p.insert(k, lado)
            c.append(puntos.index(tuple(p)))
        caras.append(c if (lado > 0) == (k != 1) else c[::-1])
    d = bpy.data.meshes.new("Jaula")
    d.from_pydata(vertices, muelles, caras)
    jaula = bpy.data.objects.new("Jaula", d)
    bpy.context.collection.objects.link(jaula)
    jaula.hide_render, jaula.display_type = True, "WIRE"
    m = o.modifiers.new("blando", "SURFACE_DEFORM")
    m.target = jaula
    _activar(o)
    bpy.ops.object.surfacedeform_bind(modifier=m.name)
    if not m.is_bound:
        raise RuntimeError(f"Blender no pudo unir «{o.name}» a su jaula")
    s = jaula.modifiers.new("blando", "SOFT_BODY").settings
    s.use_goal, s.use_edges, s.bend, s.mass, s.damping = False, True, 0, 1, 5
    s.pull = s.push = 0.15 + 0.75 * firmeza
    return jaula


def chispas(o, cantidad=400, inicio=1, fin=48, velocidad=3.0, vida=20, tamano=0.004, tono="#ffb45a", fuerza=40, semilla=0):
    """Chispas que saltan de la superficie de `o` y caen. Sirve también para polvo o gotas cambiando tono y fuerza."""
    grano = esfera(f"{o.name}_chispa", 1, material("luz", tono, **{"Emission Strength": fuerza}), detalle=8)
    grano.hide_render = grano.hide_viewport = True
    s = o.modifiers.new("chispas", "PARTICLE_SYSTEM").particle_system
    s.seed, p = semilla, s.settings
    p.count, p.frame_start, p.frame_end, p.lifetime, p.lifetime_random = cantidad, inicio, fin, vida, 0.5
    p.normal_factor, p.factor_random, p.particle_size, p.size_random = velocidad, velocidad / 2, tamano, 0.6
    p.render_type, p.instance_object = "OBJECT", grano
    return p


def _dentro(o, origen, h, forma):
    """Celdas cuyo centro cae dentro de `o`, que debe ser una malla cerrada."""
    ev = o.evaluated_get(bpy.context.evaluated_depsgraph_get())
    m = ev.to_mesh()
    puntos = [(o.matrix_world @ x.co - origen) / h for x in m.vertices]
    arbol = BVHTree.FromPolygons(puntos, [tuple(c.vertices) for c in m.polygons])
    ev.to_mesh_clear()
    celdas = np.zeros(forma, bool)
    a, b = (np.array([f(c) for c in zip(*puntos)]) for f in (min, max))
    (x0, y0, _), (x1, y1, _) = np.clip(np.floor(a - 0.5).astype(int), 0, forma), np.clip(np.ceil(b + 0.5).astype(int), 0, forma)
    for x in range(x0, x1):
        for y in range(y0, y1):
            z, cortes = a[2] - 1, []
            while True:  # el desvío evita dar justo en una arista
                golpe = arbol.ray_cast((x + 0.50013, y + 0.50029, z), (0, 0, 1))[0]
                if golpe is None:
                    break
                cortes.append(golpe.z)
                z = golpe.z + 1e-4
            for entra, sale in zip(cortes[::2], cortes[1::2]):
                celdas[x, y, max(0, math.ceil(entra - 0.5)):max(0, math.ceil(sale - 0.5))] = True
    return celdas


def _simulacion(tam, pos, carpeta, cuadros, resolucion, objetos, avanzar):
    """Llama a `avanzar(cuadro, celdas de cada objeto)`, que devuelve {nombre: malla}, y guarda un .vdb por cuadro."""
    carpeta = Path(carpeta).resolve()
    if carpeta.exists() and any(carpeta.iterdir()):
        raise ValueError(f"{carpeta} no está vacía: usar otra carpeta para no mezclar cálculos")
    carpeta.mkdir(parents=True, exist_ok=True)
    bpy.utils.expose_bundled_modules()
    import openvdb
    h = max(tam) / resolucion
    forma, origen, esc = tuple(max(4, round(x / h)) for x in tam), Vector(pos) - Vector(tam) / 2, bpy.context.scene
    antes, vistos, celdas = esc.frame_current, {}, {}
    for c in range(1, cuadros + 1):
        esc.frame_set(c)
        for o in objetos:
            ahora = (o.matrix_world.copy(), len(o.modifiers))
            if o not in vistos or o.modifiers or vistos[o] != ahora:  # solo se recalcula lo que se mueve
                vistos[o], celdas[o] = ahora, _dentro(o, origen, h, forma)
        mallas = []
        for nombre, datos in avanzar(c, [celdas[o] for o in objetos], h, forma).items():
            g = openvdb.FloatGrid()
            g.copyFromArray(datos, tolerance=1e-3)
            g.name, g.gridClass = nombre, openvdb.GridClass.FOG_VOLUME
            g.transform = openvdb.createLinearTransform(voxelSize=h)
            mallas.append(g)
        openvdb.write(str(carpeta / f"c_{c:04d}.vdb"), grids=mallas)
    esc.frame_set(antes)
    d = bpy.data.volumes.new(carpeta.name)
    d.filepath, d.is_sequence, d.frame_start, d.frame_duration = str(carpeta / "c_0001.vdb"), True, 1, cuadros
    d.sequence_mode = "EXTEND"
    o = bpy.data.objects.new(carpeta.name, d)
    bpy.context.collection.objects.link(o)
    o.location = origen + Vector((h / 2,) * 3)  # el .vdb cuenta desde el centro de la primera celda
    return o


def humo(fuente, tam, pos, carpeta, cuadros=96, fuego=False, resolucion=64, densidad=8.0, tono="#808080", fuerza=1.0,
         obstaculos=(), fps=24):
    """Humo (o `fuego`) que sube desde `fuente` dentro de una caja `tam` centrada en `pos`. Se calcula al llamarla y queda en
    `carpeta`, que hay que conservar para renderizar. `resolucion`: celdas en el lado mayor, 64 borrador y 128 bueno
    (unas 10 veces más lento). `fuerza`: empuje hacia arriba. Fuente y obstáculos pueden moverse; deben ser mallas cerradas."""
    gas = None

    def avanzar(cuadro, celdas, h, forma):
        nonlocal gas
        gas = gas or fluidos.Gas(forma, h, flotacion=6 * fuerza, viento=2.5 if fuego else 0.6)
        solido = np.logical_or.reduce(celdas[1:]) if obstaculos else None
        if cuadro == 1 and not celdas[0].any():
            raise ValueError("La fuente queda fuera de la caja o es menor que una celda: subir resolucion")
        for _ in range(2):
            gas.paso(1 / fps / 2, celdas[0], solido, fuego)
        return {"density": gas.humo, **({"flame": gas.llama} if fuego else {})}

    o = _simulacion(tam, pos, carpeta, cuadros, resolucion, [fuente, *obstaculos], avanzar)
    m = bpy.data.materials.new("humo")
    a = m.node_tree
    a.nodes.remove(a.nodes["Principled BSDF"])
    v = a.nodes.new("ShaderNodeVolumePrincipled")
    v.inputs["Color"].default_value, v.inputs["Density"].default_value = color(tono), densidad
    a.links.new(v.outputs[0], a.nodes["Material Output"].inputs["Volume"])
    if fuego:
        llama, rampa, por = (a.nodes.new(f"ShaderNode{n}") for n in ("Attribute", "ValToRGB", "Math"))
        llama.attribute_name, por.operation, por.inputs[1].default_value = "flame", "MULTIPLY", 18 / max(tam)
        r = rampa.color_ramp
        r.elements[0].color, r.elements[1].color = color("#c81e00"), color("#ffb54a")
        a.links.new(llama.outputs["Fac"], rampa.inputs[0])
        a.links.new(llama.outputs["Fac"], por.inputs[0])
        a.links.new(rampa.outputs[0], v.inputs["Emission Color"])
        a.links.new(por.outputs[0], v.inputs["Emission Strength"])
    o.data.materials.append(m)
    return o


def liquido(fuente, tam, pos, carpeta, cuadros=96, chorro=False, resolucion=64, velocidad=(0, 0, 0), mat=None,
            obstaculos=(), fps=24):
    """Agua que cae y salpica dentro de una caja cerrada `tam` centrada en `pos`. `fuente` es el volumen inicial, o un
    `chorro` continuo con `velocidad` en m/s; desaparece del render. `carpeta` y `resolucion`, como en `humo`. Los
    `obstaculos` (vasos, piedras) no se mueven y sus paredes deben medir más de una celda, o el agua las atraviesa."""
    agua = None

    def avanzar(cuadro, celdas, h, forma):
        nonlocal agua
        if agua is None:
            agua = fluidos.Agua(forma, h, np.logical_or.reduce(celdas[1:]) if obstaculos else None)
        if cuadro == 1 or chorro:
            agua.llenar(celdas[0], velocidad)
        if not len(agua.p):
            raise ValueError("La fuente queda fuera de la caja, dentro de un obstáculo o es menor que una celda")
        if cuadro > 1:
            rapido = float(np.abs(agua.v).max()) + fluidos.G / fps
            pasos = min(6, max(1, math.ceil(rapido / fps / h / 3)))  # como mucho, 3 celdas por paso
            for _ in range(pasos):
                agua.paso(1 / fps / pasos)
        return {"density": agua.densidad()}

    v = _simulacion(tam, pos, carpeta, cuadros, resolucion, [fuente, *obstaculos], avanzar)
    v.hide_render = fuente.hide_render = True
    o = bpy.data.objects.new("Agua", bpy.data.meshes.new("Agua"))
    bpy.context.collection.objects.link(o)
    o.location = v.location
    m = o.modifiers.new("superficie", "VOLUME_TO_MESH")
    m.object, m.grid_name, m.threshold, m.resolution_mode, m.use_smooth_shade = v, "density", 0.4, "GRID", True
    s = o.modifiers.new("suavizar", "SMOOTH")
    s.factor, s.iterations = 0.5, 4
    o.data.materials.append(mat or material("vidrio", "#eaf6fb", IOR=1.33))
    # la malla nace en el modificador y no hereda el material si no se le pone
    g = bpy.data.node_groups.new("Pintar", "GeometryNodeTree")
    for lado in ("INPUT", "OUTPUT"):
        g.interface.new_socket("Geometry", in_out=lado, socket_type="NodeSocketGeometry")
    entra, pone, sale = (g.nodes.new(n) for n in ("NodeGroupInput", "GeometryNodeSetMaterial", "NodeGroupOutput"))
    pone.inputs["Material"].default_value = o.data.materials[0]
    g.links.new(entra.outputs[0], pone.inputs[0])
    g.links.new(pone.outputs[0], sale.inputs[0])
    o.modifiers.new("material", "NODES").node_group = g
    return o


def repartir(modelos, superficie, cantidad=1000, escala=(0.7, 1.3), semilla=0, alinear=False):
    """Miles de copias al azar sobre `superficie` sin gastar memoria: hierba, piedras, tornillos. La base de cada modelo
    debe estar en su origen. `alinear`: perpendiculares a la superficie, no verticales. El número es aproximado."""
    modelos = modelos if isinstance(modelos, (list, tuple)) else [modelos]
    dg = bpy.context.evaluated_depsgraph_get()
    ev = superficie.evaluated_get(dg)
    copia = ev.to_mesh()
    copia.transform(superficie.matrix_world)
    area = sum(c.area for c in copia.polygons)
    ev.to_mesh_clear()
    coleccion = bpy.data.collections.new("Modelos")  # fuera de la escena: solo se ven las copias
    for o in modelos:
        for c in list(o.users_collection):
            c.objects.unlink(o)
        coleccion.objects.link(o)
        o.location = (0, 0, 0)
    g = bpy.data.node_groups.new("Reparto", "GeometryNodeTree")
    g.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    base, puntos, col, poner, tam, giro, fin = (g.nodes.new(n) for n in (
        "GeometryNodeObjectInfo", "GeometryNodeDistributePointsOnFaces", "GeometryNodeCollectionInfo",
        "GeometryNodeInstanceOnPoints", "FunctionNodeRandomValue", "FunctionNodeRandomValue", "NodeGroupOutput"))
    base.transform_space, base.inputs["Object"].default_value = "RELATIVE", superficie
    puntos.inputs["Density"].default_value, puntos.inputs["Seed"].default_value = cantidad / area, semilla
    col.inputs["Collection"].default_value = coleccion
    col.inputs["Separate Children"].default_value = col.inputs["Reset Children"].default_value = True
    poner.inputs["Pick Instance"].default_value = True
    giro.data_type = "FLOAT_VECTOR"
    vector = [s for s in giro.inputs if s.type == "VECTOR"]
    vector[0].default_value, vector[1].default_value = (0, 0, 0), (0, 0, math.tau)
    numero = [s for s in tam.inputs if s.type == "VALUE" and s.name in ("Min", "Max")]
    numero[0].default_value, numero[1].default_value = escala
    for k, n in enumerate((tam, giro)):
        n.inputs["Seed"].default_value = semilla + k + 1
    unir = g.links.new
    unir(base.outputs["Geometry"], puntos.inputs["Mesh"])
    unir(puntos.outputs["Points"], poner.inputs["Points"])
    unir(col.outputs[0], poner.inputs["Instance"])
    unir(next(s for s in tam.outputs if s.type == "VALUE" and s.enabled), poner.inputs["Scale"])
    al_azar = next(s for s in giro.outputs if s.type == "VECTOR" and s.enabled)
    if alinear:
        rota = g.nodes.new("FunctionNodeRotateRotation")
        rota.rotation_space = "LOCAL"
        unir(puntos.outputs["Rotation"], rota.inputs[0])
        unir(al_azar, rota.inputs[1])
        al_azar = rota.outputs[0]
    unir(al_azar, poner.inputs["Rotation"])
    unir(poner.outputs[0], fin.inputs[0])
    o = bpy.data.objects.new("Reparto", bpy.data.meshes.new("Reparto"))
    bpy.context.collection.objects.link(o)
    o.modifiers.new("reparto", "NODES").node_group = g
    return o


# ---------- ver por dentro ----------

def corte(objetos, normal=(0, -1, 0), punto=None, mat=None):
    """Quita lo que quede del lado de `normal` y enseña el interior, sin tocar las piezas. Devuelve la cuchilla: animando
    su "location" el corte avanza, y borrándola vuelve la pieza. `mat` pinta la cara cortada."""
    bpy.context.view_layer.update()
    a, b = limites(objetos)
    n, lado = Vector(normal).normalized(), 4 * (b - a).length
    punto = Vector(punto) if punto is not None else (a + b) / 2
    # medio micrómetro de desvío: un corte justo por el plano medio coincide con aristas de la malla y puede fallar
    cuchilla = caja("Cuchilla", (lado,) * 3, mat, bisel=0)
    cuchilla.data.transform(Matrix.Translation((0, 0, lado / 2 + 5e-7)))
    cuchilla.location, cuchilla.rotation_euler = punto, n.to_track_quat("Z", "Y").to_euler()
    cuchilla.hide_render, cuchilla.display_type = True, "WIRE"
    bpy.context.view_layer.update()
    for o in objetos:
        cerrada = _maciza(o)
        m = o.modifiers.new("corte", "BOOLEAN")
        m.operation, m.object = "DIFFERENCE", cuchilla
        m.solver = "MANIFOLD" if cerrada else "EXACT"
        if mat:  # TRANSFER solo existe en EXACT
            m.solver, m.material_mode = "EXACT", "TRANSFER"
    return cuchilla


def rayos_x(objetos, tono="#6fc8ff", opacidad=0.06, brillo=1.0):
    """Vuelve translúcidas unas piezas para ver las de dentro: solo se dibujan sus bordes."""
    m = bpy.data.materials.new("rayos_x")
    a = m.node_tree
    a.nodes.remove(a.nodes["Principled BSDF"])
    borde, claro, luz, mezcla, rango, rayo, cerca, solo = (a.nodes.new(f"ShaderNode{n}") for n in (
        "LayerWeight", "BsdfTransparent", "Emission", "MixShader", "MapRange", "LightPath", "Math", "Math"))
    # solo se ven las dos primeras paredes: un bloque de motor tiene decenas y juntas lo taparían todo
    cerca.operation, solo.operation, cerca.inputs[1].default_value = "LESS_THAN", "MULTIPLY", 2
    bpy.context.scene.cycles.transparent_max_bounces = 128
    borde.inputs[0].default_value, rango.inputs[3].default_value = 0.15, opacidad
    luz.inputs[0].default_value, luz.inputs[1].default_value = color(tono), brillo
    for de, a_ in ((borde.outputs["Facing"], rango.inputs[0]), (rango.outputs[0], solo.inputs[0]),
                   (rayo.outputs["Transparent Depth"], cerca.inputs[0]), (cerca.outputs[0], solo.inputs[1]),
                   (solo.outputs[0], mezcla.inputs[0]),
                   (claro.outputs[0], mezcla.inputs[1]), (luz.outputs[0], mezcla.inputs[2]),
                   (mezcla.outputs[0], a.nodes["Material Output"].inputs["Surface"])):
        a.links.new(de, a_)
    for o in objetos:
        o.data.materials.clear()
        o.data.materials.append(m)
    return m


def etiqueta(o, contenido, camara, lado=(1.0, 0.6), alto=None, tono="#ffffff", fuente=None):
    """Rótulo con línea que sigue a `o` y mira siempre a `camara`. `lado`: a la derecha y arriba, en tamaños del objeto."""
    a, b = limites([o])
    r = (b - a).length / 2
    alto = alto or 0.25 * r
    marco = _vacio(f"Etiqueta_{o.name}")
    _regla(marco, "COPY_LOCATION", _ancla(o))
    _regla(marco, "COPY_ROTATION", camara)
    m = material("luz", tono, **{"Emission Strength": 1.0})
    x, y = lado[0] * r, lado[1] * r
    d = math.copysign(alto, x)
    linea = tubo(f"{marco.name}_linea", [(0, 0, r, alto / 25), (x, y, r, alto / 25)], m)
    punta = esfera(f"{marco.name}_punta", alto / 8, m, (0, 0, r), detalle=16)
    t = texto(f"{marco.name}_texto", contenido, alto, alto * 0.02, m, rot=(0, 0, 0), fuente=fuente)
    t.location = (x + math.copysign(t.dimensions.x / 2, d) + d / 4, y - alto / 3, r)
    for p in (linea, punta, t):
        p.parent, p.visible_shadow = marco, False
    return marco


# ---------- personajes ----------

def esqueleto(o, huesos, nombre="Esqueleto"):
    """Huesos dentro de una malla cerrada: {"brazo": ((x, y, z), (x, y, z), None), "mano": (inicio, fin, "brazo")}. El
    peso de cada hueso se calcula solo. Para gente realista, `importar` un personaje ya hecho y usar `posar` y `gesto`."""
    d = bpy.data.armatures.new(nombre)
    e = bpy.data.objects.new(nombre, d)
    bpy.context.collection.objects.link(e)
    _activar(e)
    bpy.ops.object.mode_set(mode="EDIT")
    for n, (a, b, _) in huesos.items():
        h = d.edit_bones.new(n)
        h.head, h.tail = a, b
    for n, (_, _, padre) in huesos.items():
        if padre:
            d.edit_bones[n].parent = d.edit_bones[padre]
    bpy.ops.object.mode_set(mode="OBJECT")
    _activar(o)
    e.select_set(True)
    bpy.context.view_layer.objects.active = e
    bpy.ops.object.parent_set(type="ARMATURE_AUTO")
    if not any(v.groups for v in o.data.vertices):
        raise ValueError("Blender no pudo repartir los pesos: la malla debe estar cerrada y rodear a los huesos")
    return e


def posar(e, hueso, claves):
    """Gira un hueso: posar(e, "brazo", {1: (0, 0, 0), 24: (60, 0, 0)}), grados en los ejes propios del hueso."""
    if hueso not in e.pose.bones:
        raise ValueError(f"No hay hueso «{hueso}»; hay: {', '.join(b.name for b in e.pose.bones)}")
    h = e.pose.bones[hueso]
    h.rotation_mode = "XYZ"
    animar(h, "rotation_euler", claves)


def gesto(o, nombre, claves, mover=None):
    """Expresión o deformación, 0-1: gesto(cara, "sonrisa", {1: 0, 20: 1}). Usa la que traiga el modelo; para crearla,
    `mover` es una función que recibe cada punto (Vector local) y devuelve el nuevo."""
    llaves = o.data.shape_keys.key_blocks if o.data.shape_keys else {}
    if nombre not in llaves:
        if not mover:
            raise ValueError(f"No hay gesto «{nombre}»; hay: {', '.join(k.name for k in llaves) or 'ninguno'}")
        if not llaves:
            o.shape_key_add(name="Reposo")
        k = o.shape_key_add(name=nombre, from_mix=False)
        for v, punto in zip(o.data.vertices, k.data):
            punto.co = mover(v.co.copy())
    animar(o.data.shape_keys.key_blocks[nombre], "value", claves)
