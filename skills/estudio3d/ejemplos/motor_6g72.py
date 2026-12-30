"""Bloque del Mitsubishi 6G72 DOHC 3.0 V6 a 60° (3000GT SL, con bancada de 2 tornillos en una pieza).

Uso: python motor_6g72.py [carpeta] [muestras]

Ejes en mm: X = cigüeñal (frente en -X), Y = ancho, Z = arriba; origen en el centro del cigüeñal.
Solo son datos publicados las constantes de PUBLICADO. Culata, valle y parte baja están proporcionados con
fotos de bloques reales; bancada, brida y pata delantera, con los dibujos del manual. Lo demás está estimado.
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import bpy
import build123d as cad
import estudio3d as e

# PUBLICADO (manual de taller)
DIAMETRO, CARRERA, CULATA, MUNON = 91.1, 76.0, 210.5, 60.0
# MEDIDO en los cortes a escala del manual (11E-6 y 11E-7), con el diámetro de 91,1 como regla, y en las fotos
PASO, DESFASE, CENTRO = 108.0, 20.0, -1.0  # entre cilindros; adelanto de cada bancada; centro de los apoyos respecto al del bloque
TY = 43.0                            # tornillos de culata a ±TY del eje de los cilindros (fotos)
COJINETE = MUNON + 4                 # alojamiento = muñón + casquillos
LARGO, FALDON = 376.0, -58.0         # total; plano del cárter
BANCADAS = tuple(CENTRO + x for x in (-171.5, -54, 54, 171.5))  # apoyos del cigüeñal: los extremos van más separados
HUECOS = (-157.5, -PASO / 2, PASO / 2, 157.5)                   # columnas de tornillos de culata, en el marco de la bancada (fotos y dibujo de la junta)
CILINDROS = (-PASO, 0.0, PASO)
DRENAJES = (-68.0, 40.0)             # retorno de aceite, en los lóbulos exteriores
LOBULOS = [(x, 63, 11) for x in DRENAJES] + [(-54, -61, 9), (54, -56, 12), (162, -52, 14), (-162, -52, 12)]
TORNILLOS_BANCADA = (-41.0, 41.0)
TORNILLOS_CARTER = (-173, -95, -17, 61, 139)
APOYOS = ((-150, -25), (-110, 10), (-75, -28), (-75, 8), (-20, -30), (-20, 8), (35, -25), (95, -28), (95, 8))


def eje_x(radio, largo, x=0.0, y=0.0, z=0.0):
    return cad.Pos(x, y, z) * cad.Rot(0, 90, 0) * cad.Cylinder(radio, largo)


def prisma(puntos, largo, x=0.0, radio=0.0, entre=(0, 0)):
    """Extruye a lo largo de X un perfil [(y, z), ...] centrado en `x`; redondea los vértices con z en `entre`."""
    cara = cad.make_face(cad.Polyline(*puntos, close=True))
    if radio:
        cara = cad.fillet([v for v in cara.vertices() if entre[0] < v.Y < entre[1]], radio)
    cara = cad.Plane.YZ * cara
    return cad.Pos(x, 0, 0) * cad.extrude(cara, largo / 2, both=True)


def bancada(lado):
    """Marco de una bancada: +y hacia fuera del motor, z por el eje de los cilindros, +x hacia sus orejas.

    Las dos bancadas son la misma pieza girada 180°: la de y < 0 lleva las orejas al frente; la otra, atrás.
    """
    return cad.Pos(CENTRO - lado * DESFASE, 0, 0) * cad.Rot(-30 * lado, 0, 0) * cad.Rot(0, 0, 0 if lado > 0 else 180)


def cuerpo_bancada():
    """Fundición de una bancada: camisas abombadas, columnas de tornillos y placa de culata con lóbulos."""
    def columna(x, y, r, z0, z1=200):
        return cad.Pos(x, y, (z0 + z1) / 2) * cad.Cylinder(r, z1 - z0)

    planta = cad.Pos(14, 0) * cad.RectangleRounded(376, 128, 9)
    planta += [cad.Pos(x, y) * cad.Circle(q) for x, y, q in LOBULOS]
    s = cad.Pos(0, 0, CULATA - 14) * cad.extrude(planta, 14)
    s += cad.Pos(0, 0, 120) * cad.Box(330, 100, 160)
    s += [columna(c, 0, 65, 40) for c in CILINDROS]
    s += [columna(x, y, 12, 60) for x in HUECOS for y in (-TY, TY)]
    s += [columna(x, 63, 10, 45) for x in DRENAJES] + [columna(-54, -60, 9, 110)]
    s += cad.Pos(-162, 0, 130) * cad.Box(24, 112, 140)   # testero corto
    s += cad.Pos(181, 0, 130) * cad.Box(42, 112, 140)    # testero con orejas
    s += [columna(x, -71, 11, 145, 197) for x in (-37, 37)]  # apoyos roscados del valle
    s += [cad.Pos(c, 64, 150) * cad.Rot(90, 0, 0) * cad.Cylinder(23, 8) for c in CILINDROS]  # tapones de agua
    return s


def cuerpo():
    s = prisma([(-108, FALDON), (-108, 12), (-95, 37), (-60, 100), (-16, 126), (16, 126), (60, 100), (95, 37),
                (108, 12), (108, FALDON)], LARGO, 0, 10, (0, 200))
    s += [bancada(l) * cuerpo_bancada() for l in (1, -1)]
    # costillas del valle, con el borde superior en arco
    for x in (-112, -64, -25, 36, 80, 139):
        s += cad.Pos(x, 0, 142) * cad.Box(6, 90, 56) - eje_x(48, 20, x, 0, 200)
    s += cad.Pos(-LARGO / 2 + 6, 0, 135) * cad.Box(12, 90, 60)  # frente del valle
    # brida de la campana de la caja, con su arco en U entre dos tacos
    brida = eje_x(185, 14, LARGO / 2 - 7) & cad.Pos(LARGO / 2, 0, 51) * cad.Box(40, 400, 218)
    brida += cad.Pos(LARGO / 2 - 7, 0, 150) * cad.Box(14, 110, 80)
    s += brida - eje_x(36, 40, LARGO / 2, 0, 184)
    s += [cad.Pos(LARGO / 2 - 8, y, 183) * cad.Box(16, 14, 18) for y in (-44, 44)]
    s += [cad.Pos(-128, y, 172) * cad.Box(16, 16, 22) for y in (-44, 44)]
    for a in (8, 38, 142, 172):
        s += eje_x(14, 24, LARGO / 2 - 12, 174 * math.cos(math.radians(a)), 174 * math.sin(math.radians(a)))
    # pata delantera para accesorios
    s += prisma([(-60, 82), (-90, 82), (-183, 60), (-183, 34), (-108, 8), (-60, 8)], 22, -LARGO / 2 + 11)
    s += [cad.Pos(x, y * 110, z) * cad.Rot(90, 0, 0) * cad.Cylinder(10, 26) for y in (1, -1) for x, z in APOYOS]
    return s


def cortes_bancada(lado):
    """Todo lo mecanizado y hueco de una bancada, en su propio marco."""
    r = DIAMETRO / 2

    def taladro(x, y, radio, fondo):
        return cad.Pos(x, y, CULATA + 2 - fondo / 2) * cad.Cylinder(radio, fondo)

    agua = [cad.Pos(c, 0, 150) * cad.Cylinder(59, 100) for c in CILINDROS]
    agua += [cad.Pos(x, 0, 150) * cad.Box(30, 60, 100) for x in (-54, 54)]
    c = agua[0] + agua[1:] - [cad.Pos(x, 0, 150) * cad.Cylinder(r + 6.5, 110) for x in CILINDROS]
    ranura = cad.extrude(cad.SlotOverall(22, 7), 20)
    for x in CILINDROS:
        c += cad.Pos(x, 0, 142) * cad.Cylinder(r, 140)
        c += cad.Pos(x, 0, CULATA - 0.5) * cad.Cone(r, r + 1, 1.01)
        for a in (65, 115, 245, 295):  # ranuras de agua a la culata
            t = math.radians(a)
            c += cad.Pos(x + 55.5 * math.cos(t), 55.5 * math.sin(t), 194) * cad.Rot(0, 0, (a - (90 if a < 180 else 270)) * 0.6) * ranura
        c += cad.Pos(x, 66, 150) * cad.Rot(90, 0, 0) * cad.Cylinder(17.5, 22)
    c += [taladro(x, y, 4.5, 22) for x in (-54, 54) for y in (-24, 24)]
    c += [taladro(x, y, 5.4, 80) for x in HUECOS for y in (-TY, TY)]  # 8 tornillos de culata M12, sin roscar
    c += [taladro(x, -TY, 8.5, 12) for x in HUECOS[::3]]  # alojamiento de los casquillos guía
    c += [taladro(x, 63, 5.5, 158) for x in DRENAJES] + [taladro(-54, -61, 2.5, 70)]
    c += cad.Pos(160, 22, 194) * cad.extrude(cad.Triangle(a=9, b=9, c=9), 20)
    c += cad.Pos(198, 4, 214) * cad.Box(36, 38, 50)  # muesca entre las orejas
    if lado > 0:  # en una bancada los huecos de las orejas son cuadrados; en la otra, redondos
        c += [cad.Pos(186, y, 175) * cad.extrude(cad.RectangleRounded(14, 17, 3), 50) for y in (-42, 46)]
    else:
        c += [taladro(186, y, 7, 45) for y in (-42, 46)]
    c += [cad.Pos(x, -71, 185) * cad.Cylinder(4.2, 40) for x in (-37, 37)]
    c += cad.Pos(-lado * 180, 0, 150) * cad.Rot(0, 90, 0) * cad.Cylinder(15, 50)  # entrada de agua, siempre al frente
    return c


def bloque():
    s = cuerpo()
    for lado in (1, -1):
        s -= bancada(lado) * cortes_bancada(lado)
    for a, b in zip(BANCADAS, BANCADAS[1:]):  # cámaras del cigüeñal
        x, w = (a + b) / 2, b - a - 22
        s -= eje_x(88, w, x) & cad.Pos(x, 0, 60) * cad.Box(w, 200, 120)
        s -= cad.Pos(x, 0, -20) * cad.Box(w, 180, 70)
    s -= cad.Pos(0, 0, -50) * cad.Box(LARGO + 10, 180, 100)
    s -= [cad.Pos(0, y, 0) * cad.Box(LARGO + 10, 39, 16) for y in (-70.5, 70.5)]  # solo se fresa el asiento del sombrerete
    s -= eje_x(COJINETE / 2, LARGO + 10)
    s -= eje_x(46, 24, LARGO / 2)  # retén trasero
    s -= eje_x(7, LARGO + 10, 0, 0, 111)  # galería de aceite
    for x in BANCADAS:
        s -= cad.Pos(x, 0, 75) * cad.Cylinder(3.5, 100)
        s -= [cad.Pos(x, y, 0) * cad.Cylinder(4.5, 90) for y in TORNILLOS_BANCADA]
    for y in (-99, 99):
        s -= [cad.Pos(x, y, FALDON) * cad.Cylinder(2.6, 36) for x in TORNILLOS_CARTER]
    s -= eje_x(6, 40, -LARGO / 2 + 11, -168, 48)
    for y in (1, -1):
        s -= [cad.Pos(x, y * 121, z) * cad.Rot(90, 0, 0) * cad.Cylinder(4.3, 34) for x, z in APOYOS]
        for p in ((48, 52), (70, 20), (22, 95), (99, -30)):  # tapa de la bomba de aceite, al frente
            s -= eje_x(3.4, 40, -LARGO / 2, y * p[0], p[1])
    for a in (8, 38, 142, 172):
        s -= eje_x(5.2, 70, LARGO / 2, 174 * math.cos(math.radians(a)), 174 * math.sin(math.radians(a)))
    return s


def puente():
    """Bancada de una pieza: cuatro sombreretes unidos por dos largueros (manual, pág. 11E-115, n.º 14)."""
    medio = [(51, -0.05), (51, -20), (75, -40), (75, -50), (60, -50), (51, -34), (28, -34), (20, -50)]
    perfil = medio + [(-y, z) for y, z in reversed(medio)]
    s = prisma(perfil, 22, BANCADAS[0]) + [prisma(perfil, 22, x) for x in BANCADAS[1:]]
    s += [cad.Pos(0, y, -46) * cad.Box(346, 12, 8) for y in (-69, 69)]
    s -= eje_x(COJINETE / 2, LARGO)
    return s - [cad.Pos(x, y, -30) * cad.Cylinder(5.2, 80) for x in BANCADAS for y in TORNILLOS_BANCADA]


def tornillo(x, y):
    s = cad.Pos(x, y, -45) * cad.extrude(cad.RegularPolygon(9.8, 6), 9)
    s += cad.Pos(x, y, -35.1) * cad.Cylinder(10.8, 2)
    return s + cad.Pos(x, y, -8) * cad.Cylinder(4.4, 56)


def comprobar(b, p):
    for s in (b, p):
        assert s.is_valid and len(s.solids()) == 1, "tiene que ser un único sólido válido"
    paredes = [f for f in b.faces().filter_by(cad.GeomType.CYLINDER) if abs(f.radius - DIAMETRO / 2) < 1e-3]
    centros = {(round(f.axis_of_rotation.position.X), f.axis_of_rotation.direction.Y > 0) for f in paredes}
    assert len({c[0] for c in centros}) == 6, f"faltan cilindros: {centros}"
    choque = b & p
    assert not choque or choque.volume < 1, "la bancada choca con el bloque"
    cilindrada = 6 * math.pi / 4 * DIAMETRO ** 2 * CARRERA / 1000
    assert abs(cilindrada - 2972) < 1, cilindrada


def suavizar(mat, radio, oxido=None):
    """Canto redondeado de fundición y manchas de óxido, solo en el render."""
    n, l = mat.node_tree.nodes, mat.node_tree.links
    canto = n.new("ShaderNodeBevel")
    canto.inputs["Radius"].default_value, canto.samples = radio, 6
    destino = next((x for x in n if x.type == "BUMP"), n["Principled BSDF"])
    l.new(canto.outputs[0], destino.inputs["Normal"])
    if oxido:
        ruido, rampa = n.new("ShaderNodeTexNoise"), n.new("ShaderNodeValToRGB")
        ruido.inputs["Scale"].default_value, ruido.inputs["Detail"].default_value = 14, 10
        rampa.color_ramp.elements[0].position, rampa.color_ramp.elements[1].position = 0.45, 0.72
        rampa.color_ramp.elements[0].color = n["Principled BSDF"].inputs["Base Color"].default_value
        rampa.color_ramp.elements[1].color = e.color(oxido)
        coord = n.new("ShaderNodeTexCoord")
        l.new(coord.outputs["Object"], ruido.inputs["Vector"])
        l.new(ruido.outputs[0], rampa.inputs[0])
        l.new(rampa.outputs[0], n["Principled BSDF"].inputs["Base Color"])
    return mat


def mecanizar(o, mat):
    """Pone metal vivo en las caras que en la realidad pasan por la fresa, la mandrinadora o el bruñido."""
    o.data.materials.append(mat)
    u = [(l * 0.5, math.sqrt(0.75), l) for l in (1, -1)]
    for c in o.data.polygons:
        x, y, z = (v * 1000 for v in c.center)
        n = c.normal
        plano = abs(abs(n.x) - 1) < 1e-3 and abs(abs(x) - LARGO / 2) < 0.1 or n.z < -0.999 and z < 0.1
        munon = abs(n.x) < 0.01 and math.hypot(y, z) < COJINETE / 2 + 0.1
        cilindro = False
        for uy, uz, l in u:
            d, s = y * uy + z * uz, y * uz - z * uy
            plano |= abs(d - CULATA) < 0.6 and n.y * uy + n.z * uz > 0.6
            cilindro |= d > 60 and any(math.hypot(s, x - CENTRO + l * DESFASE - k) < DIAMETRO / 2 + 1.1 for k in CILINDROS)
        if plano or munon or cilindro:
            c.material_index = 1


def main(carpeta="salida/6g72", muestras=256):
    carpeta, muestras = Path(carpeta), int(muestras)
    b, p = bloque(), puente()
    comprobar(b, p)
    e.nueva()
    hierro = suavizar(e.material("mate", "#4d4a47", relieve=0.5, grano=450, variacion=0.3, **{"Roughness": 0.62}), 0.0025, "#59382a")
    vivo = suavizar(e.material("acero", "#b9b7b2", variacion=0.4, **{"Roughness": 0.3}), 0.0005)
    negro = e.material("acero", "#55565a", **{"Roughness": 0.4})
    piezas = [e.pieza("bloque_6g72", b, hierro, carpeta=carpeta, tolerancia=0.05),
              e.pieza("puente_bancada", p, hierro, carpeta=carpeta, tolerancia=0.05)]
    for o in piezas:
        mecanizar(o, vivo)
    tornillos = cad.Compound([tornillo(x, y) for x in BANCADAS for y in TORNILLOS_BANCADA])
    piezas.append(e.pieza("tornillos_bancada", tornillos, negro))
    laton = e.material("laton", "#b8a878", **{"Roughness": 0.4})
    for lado in (1, -1):
        copas = [bancada(lado) * cad.Pos(c, 63, 150) * cad.Rot(-90, 0, 0) *
                 (cad.Cylinder(17.4, 6) - cad.Pos(0, 0, 2) * cad.Cylinder(15.5, 6)) for c in CILINDROS]
        piezas.append(e.pieza(f"tapones_agua_{lado}", cad.Compound(copas), laton))
        guias = [bancada(lado) * cad.Pos(x, -TY, CULATA - 1) * (cad.Cylinder(8.4, 17) - cad.Cylinder(6.4, 30)) for x in HUECOS[::3]]
        piezas.append(e.pieza(f"casquillos_guia_{lado}", cad.Compound(guias), vivo))
    print("superpuestas:", e.superpuestas())
    e.exportar_juego(carpeta / "bloque_6g72.glb", piezas, 150_000)
    cad.export_step(cad.Compound([b, p]), str(carpeta / "conjunto_6g72.step"))

    e.estudio(fondo="#8d9096", tema="metal", intensidad=1.4)
    vistas = {"frente": (-1.0, -0.75, 0.75), "valle": (-0.9, 0.0, 1.3), "atras": (1.0, 0.8, 0.5)}
    for nombre, desde in vistas.items():
        e.camara(desde, piezas, lente=80, aire=0.95, tam=(1600, 1200))
        print(nombre, e.revisar(e.render(carpeta / f"{nombre}.png", muestras)))
    # volcado sobre la culata para ver la bancada
    for o in piezas:
        o.rotation_euler.x += math.radians(180)
    bpy.context.view_layer.update()
    bajo = e.limites(piezas)[0].z - e.limites([bpy.data.objects["Fondo"]])[0].z
    for o in piezas:
        o.location.z -= bajo - 0.0005
    bpy.context.view_layer.update()
    e.camara((-0.8, -0.7, 0.9), piezas, lente=80, aire=0.95, tam=(1600, 1200))
    print("abajo", e.revisar(e.render(carpeta / "abajo.png", muestras)))
    print("tamaño mm", b.bounding_box().size, "| peso bloque kg", round(b.volume * 7.2e-6, 1))


if __name__ == "__main__":
    main(*sys.argv[1:])
