"""Lámina de despiece del 6G72 3.0 V6 DOHC 24V. Uso: motor_6g72.py CARPETA [ancho_px] [muestras] [abierto|armado|todo]

Ejes: Y = cigüeñal (distribución en -Y), Z arriba. Medidas en mm. Cada pieza se modela en su sitio de montaje;
la vista abierta solo la traslada por su eje (vertical, de bancada a 30° o del cigüeñal).
Diámetro 91,1 y carrera 76 son datos publicados; el resto de cotas son aproximadas.
"""
import json
import math
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "skills/estudio3d/scripts"))
import bpy
import build123d as cad
import estudio3d as E
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Matrix, Vector

B, S = 91.1, 76.0
Y = {-1: (-128, -20, 88), 1: (-88, 20, 128)}      # cilindros 1-3-5 y 2-4-6
CUBIERTA, LEVA_U, LEVA_V = 210, 332, 66
BIELA = 141
Pos, Rot, Box, Cyl = cad.Pos, cad.Rot, cad.Box, cad.Cylinder
piezas = []  # (objeto, matriz de montaje, desplazamiento, solo_armado / solo_abierto / None)
anclas = {}
MAT = {}


# ---------- materiales ----------
def mat(nombre, tipo, tono, rug, grano=0.0, escala=700, canto=1.0, **k):
    m = E.material(tipo, tono, **{"Roughness": rug, **k})
    m.name = nombre
    n, l = m.node_tree.nodes, m.node_tree.links
    p = n["Principled BSDF"]
    b = n.new("ShaderNodeBevel")                  # canto redondeado sin engordar la malla
    b.samples, b.inputs["Radius"].default_value = 4, canto / 1000
    sale = b.outputs[0]
    c = n.new("ShaderNodeTexCoord")
    if grano:
        r, h = n.new("ShaderNodeTexNoise"), n.new("ShaderNodeBump")
        r.inputs["Scale"].default_value, r.inputs["Detail"].default_value = escala, 4
        h.inputs["Strength"].default_value, h.inputs["Distance"].default_value = grano, 0.0008
        l.new(c.outputs["Object"], r.inputs["Vector"])
        l.new(r.outputs[0], h.inputs["Height"])
        l.new(sale, h.inputs["Normal"])
        sale = h.outputs[0]
    l.new(sale, p.inputs["Normal"])
    v, g = n.new("ShaderNodeTexNoise"), n.new("ShaderNodeMapRange")   # brillo desigual
    v.inputs["Scale"].default_value = 25
    l.new(c.outputs["Object"], v.inputs["Vector"])
    for i, x in enumerate((0.3, 0.7, rug * 0.8, min(1, rug * 1.25)), 1):
        g.inputs[i].default_value = x
    l.new(v.outputs[0], g.inputs[0])
    l.new(g.outputs[0], p.inputs["Roughness"])
    if tipo != "luz":                             # rincones algo más oscuros, como en una pieza real
        a, x = n.new("ShaderNodeAmbientOcclusion"), n.new("ShaderNodeMix")
        a.samples, a.inputs["Distance"].default_value = 4, 0.02
        x.data_type = "RGBA"
        x.inputs[7].default_value = p.inputs["Base Color"].default_value
        x.inputs[6].default_value = [q * 0.3 for q in x.inputs[7].default_value[:3]] + [1]
        l.new(a.outputs["AO"], x.inputs[0])
        l.new(x.outputs[2], p.inputs["Base Color"])
    MAT[nombre] = m


def materiales():
    mat("fundido", "aluminio", "#b9bbbd", 0.42, 0.45, 650, 1.5)
    mat("tapa", "aluminio", "#85888c", 0.4, 0.4, 800, 2)
    mat("maquinado", "aluminio", "#d9dadb", 0.24, 0.04, 90, 0.6)
    mat("hierro", "metal", "#85878b", 0.5, 0.6, 500, 1.8)
    mat("acero", "acero", "#c5c6c8", 0.2, canto=0.6)
    mat("forjado", "metal", "#808286", 0.42, 0.3, 400, 1.5)
    mat("resorte", "acero", "#8c9096", 0.28, canto=0.2)
    mat("piston", "aluminio", "#cfd0d1", 0.33, 0.05, 300, 0.5)
    mat("junta", "metal", "#4a4d52", 0.5, canto=0.2)
    mat("goma", "goma", "#1f1f20", 0.6, 0.12, 900, 0.5)
    mat("negro", "pintura", "#232426", 0.38, 0.06, 300, 1.5)
    mat("plastico", "plastico", "#29292b", 0.42, canto=1)
    mat("laton", "laton", "#d9b96a", 0.3, canto=0.4)
    mat("cable", "plastico", "#2b3a63", 0.4)
    mat("oro", "metal", "#b79a55", 0.35, canto=0.5)
    mat("linea", "luz", "#7b8794", 1.0, canto=0.1, **{"Emission Strength": 0.75, "Base Color": (0, 0, 0, 1)})


# ---------- colocación ----------
def bancada(s):
    return Matrix.Rotation(math.radians(30 * s), 4, "Y")


def eje(s):
    return Vector((0.5 * s, 0, math.sqrt(3) / 2))


def meter(o, m=Matrix(), d=(0, 0, 0), solo=None):
    m = m.copy()
    m.translation = m.translation / 1000
    piezas.append((o, m @ o.matrix_basis, Vector(d) / 1000, solo))
    return o


def sol(nombre, solido, material, m=Matrix(), d=(0, 0, 0), solo=None, maq=None, tol=0.05):
    o = E.pieza(nombre, solido, MAT[material], tolerancia=tol)
    if maq:                                       # caras mecanizadas: maq(centro_mm, normal)
        o.data.materials.append(MAT["maquinado"])
        for c in o.data.polygons:
            if maq(c.center * 1000, c.normal):
                c.material_index = 1
    return meter(o, m, d, solo)


def tubo(nombre, puntos, r, material, m=Matrix(), d=(0, 0, 0), solo=None):
    return meter(E.tubo(nombre, [(x / 1000, y / 1000, z / 1000, r / 1000) for x, y, z in puntos], MAT[material]), m, d, solo)


def torno(nombre, perfil, material, m=Matrix(), d=(0, 0, 0), solo=None, pasos=72):
    return meter(E.torno(nombre, [(r / 1000, z / 1000) for r, z in perfil], MAT[material], pasos=pasos), m, d, solo)


def T(x, y, z):
    return Matrix.Translation((x, y, z))


RX = lambda a: Matrix.Rotation(math.radians(a), 4, "X")
RY = lambda a: Matrix.Rotation(math.radians(a), 4, "Y")
AY = RX(90)                                       # eje local Z -> -Y


def prisma(pts, largo, y=0):
    """Perfil en (x, z) extruido a lo largo de Y, centrado en y."""
    return Pos(0, y, 0) * cad.extrude(cad.Plane.XZ * cad.Polygon(*pts, align=None), amount=largo / 2, both=True)


def cily(r, largo, x=0, y=0, z=0):
    return Pos(x, y, z) * Rot(90, 0, 0) * Cyl(r, largo)


def canto(s, sel, r):
    for k in (r, r * 0.6, r * 0.3):
        try:
            f = cad.fillet(sel, k)
            if f.is_valid:
                return f
        except Exception:
            pass
    return s


def tornillo(n, m, d=(0, 0, 0), solo=None, r=5, largo=14, material="acero"):
    """Cabeza hexagonal con arandela; asienta en z=0 y la caña baja."""
    s = cad.extrude(cad.RegularPolygon(r * 1.1, 6), r * 1.1) + Pos(0, 0, 0.6) * Cyl(r * 1.45, 1.4)
    s += Pos(0, 0, -largo / 2) * Cyl(r * 0.6, largo)
    sol(n, s, material, m, d, solo, tol=0.1)


# ---------- conjuntos ----------
def bloque():
    c, s = math.cos(math.radians(30)), 0.5
    esq = lambda u, v: (u * s + v * c, u * c - v * s)
    de, di = esq(CUBIERTA, 71), esq(CUBIERTA, -71)
    ce, ci = esq(CUBIERTA - 22, 71), esq(CUBIERTA - 22, -71)
    cuello = esq(CUBIERTA - 30, 62)
    der = [(128, -65), (128, -48), (118, -42), (118, 22), esq(95, 62), cuello, ce, de, di, ci]
    pts = der + [(0, 128)] + [(-x, z) for x, z in reversed(der)]
    b = prisma(pts, 384)
    for k in (-1, 1):
        for y in Y[k]:
            b -= Rot(0, 30 * k, 0) * Pos(0, y, 150) * Cyl(B / 2, 220)
        for y in Y[k]:                            # camisas de agua y paso de tornillos
            for a in range(0, 360, 45):
                if a % 90:
                    b -= Rot(0, 30 * k, 0) * Pos(56 * math.cos(math.radians(a)), y + 50.5 * math.sin(math.radians(a)), 205) * Cyl(3.6, 40)
        for y in (-162 + 20 * k, -54 + 20 * k, 54 + 20 * k, 162 + 20 * k):
            for v in (-59, 59):
                b -= Rot(0, 30 * k, 0) * Pos(v, max(-181, min(181, y)), 200) * Cyl(5.5, 60)
    for y in (-108, 0, 108):                      # cámara del cigüeñal entre apoyos
        b -= cily(88, 82, y=y) + Pos(0, y, -60) * Box(176, 82, 120)
    b -= cily(33, 400) + Pos(0, 0, -50) * Box(100, 400, 60)
    for k in (-1, 1):                             # nervios, tapones de agua y bocas de soporte
        for y in (-150, -75, 0, 75, 150):
            b += prisma([(k * 116, -44), (k * 127, -44), (k * 127, 6), (k * 119, 24), (k * 116, 24)], 7, y)
        for y in (-108, 0, 108):
            b += Rot(0, 30 * k, 0) * Pos(k * 63, y, 140) * Rot(0, 90, 0) * Cyl(24, 8)
        for y, z in ((-40, -18), (40, -18), (-110, 5), (110, 5)):
            j = Pos(k * 122, y, z) * Rot(0, 90, 0)
            b = b + j * Cyl(12, 22) - j * Cyl(5, 40)
    for x, z in ((-100, -30), (100, -30), (-70, 60), (70, 60), (-130, 110), (130, 110), (0, 95), (-50, -45), (50, -45)):
        j = Pos(x, -190, z) * Rot(90, 0, 0)
        b = b + j * Cyl(11, 14) - j * Cyl(4.5, 40)

    def maq(p, n):
        k = 1 if p.x > 0 else -1
        return n.dot(eje(k)) > 0.99 and p.dot(eje(k)) > 205 or n.y < -0.99 and p.y < -196 or n.z < -0.99 and p.z < -64 \
            or abs(p.dot(Vector((k * c, 0, -s)))) < 46.5 and p.dot(eje(k)) > 95 and abs(n.dot(eje(k))) < 0.05 and abs(n.y) < 0.999 and p.z > 90
    sol("bloque", b, "hierro", maq=maq)
    for k in (-1, 1):
        for y in (-108, 0, 108):
            torno("tapon", [(0, 0), (15, 0), (16, 4), (18, 4), (18, -2)], "laton",
                  bancada(k) @ T(k * 67, y, 140) @ RY(90 * k), pasos=40)
    anclas["1"] = Vector((112, -60, 60))


PIN = {(-1, 0): -30, (-1, 1): 90, (-1, 2): 210, (1, 0): -90, (1, 1): 30, (1, 2): 150}  # encendido 1-2-3-4-5-6
D_CIG, D_TAPAS, D_CARTER = -235, -365, -455


def ciguenal():
    d = (0, 0, D_CIG)
    p = lambda a: (38 * math.sin(math.radians(a)), 38 * math.cos(math.radians(a)))

    def brazo(y, ancho, angs, peso):
        s = cily(37, ancho, y=y)
        for a in angs:
            x, z = p(a)
            s += cily(33, ancho, x, y, z)
            n = (math.cos(math.radians(a)), -math.sin(math.radians(a)))
            s += prisma([(n[0] * 36, n[1] * 36), (x + n[0] * 32, z + n[1] * 32), (x - n[0] * 32, z - n[1] * 32), (-n[0] * 36, -n[1] * 36)], ancho, y)
        if peso is not None:                      # contrapeso opuesto a la muñequilla
            arco = [(76 * math.sin(math.radians(peso + 180 + t)), 76 * math.cos(math.radians(peso + 180 + t))) for t in range(-62, 63, 4)]
            s += prisma([(0, 0)] + arco, ancho, y)
        return s
    w = brazo(-144.5, 11, [PIN[-1, 0]], PIN[-1, 0])
    for i, y in enumerate((-108, 0, 108)):
        a, b = PIN[-1, i], PIN[1, i]
        if i:
            w += brazo(y - 36.5, 11, [a], a)
        w += brazo(y, 18, [a, b], None)
        w += brazo(y + 36.5, 11, [b], b)
    sol("ciguenal", w, "forjado", d=d, maq=lambda c, n: abs(n.y) > 0.99)
    j = cily(30, 26, y=-162) + cily(30, 26, y=-54) + cily(30, 26, y=54) + cily(30, 26, y=162)
    for (k, i), a in PIN.items():
        x, z = p(a)
        j += cily(25, 24, x, Y[k][i], z)
    j += cily(24, 30, y=-185) + cily(16, 62, y=-215) + cily(42, 12, y=181)
    for a in range(0, 360, 60):
        j -= cily(5, 30, 30 * math.cos(math.radians(a)), 185, 30 * math.sin(math.radians(a)))
    sol("munones", j, "acero", d=d, tol=0.02)
    anclas["2"] = Vector((60, -40, D_CIG - 30))
    for y in (-162, -54, 54, 162):                # tapas de bancada y medios cojinetes
        c = prisma([(-62, 0), (62, 0), (62, -26), (40, -52), (-40, -52), (-62, -26)], 24, y) - cily(33, 40, y=y)
        sol("tapa_bancada", c, "hierro", d=(0, 0, D_TAPAS), maq=lambda c, n: n.z > 0.99)
        for z, dz in ((-1, D_TAPAS + 12), (1, -62)):
            m = cily(32.8, 21, y=y) - cily(30.2, 30, y=y)
            m &= Pos(0, y, 40 * z) * Box(100, 40, 80)
            sol("cojinete", m, "oro", d=(0, 0, dz), solo="abierto")
        for x in (-49, 49):
            tornillo("t_bancada", T(x, y, -27) @ RX(180), (0, 0, D_TAPAS - 24), r=7, largo=50)


def carter():
    d = (0, 0, D_CARTER)
    f = Pos(0, 0, -67.5) * Box(272, 392, 4) - Pos(0, 0, -67.5) * Box(222, 346, 10)
    f = canto(f, f.edges().filter_by(cad.Axis.Z), 12)
    sol("carter_brida", f, "negro", d=d)
    ext = cad.loft([Pos(0, 0, -66) * cad.RectangleRounded(230, 354, 24), Pos(0, 0, -112) * cad.RectangleRounded(214, 340, 24)])
    ext += cad.loft([Pos(0, 45, -111) * cad.RectangleRounded(212, 246, 24), Pos(0, 45, -192) * cad.RectangleRounded(188, 220, 24)])
    ext = canto(ext, ext.edges().filter_by(lambda e: e.center().Z < -108), 11)
    hueco = cad.loft([Pos(0, 0, -60) * cad.RectangleRounded(224, 348, 21), Pos(0, 0, -108) * cad.RectangleRounded(208, 334, 21)])
    hueco += cad.loft([Pos(0, 45, -107) * cad.RectangleRounded(204, 238, 21), Pos(0, 45, -186) * cad.RectangleRounded(182, 214, 21)])
    for x in (-60, 0, 60):                        # nervios estampados
        ext += Pos(x, 45, -191.5) * Box(12, 150, 6)
    sol("carter", ext - hueco, "negro", d=d)
    g = Pos(0, 0, -65.4) * Box(272, 392, 1.6) - Pos(0, 0, -65) * Box(226, 350, 10)
    sol("junta_carter", canto(g, g.edges().filter_by(cad.Axis.Z), 12), "junta", d=(0, 0, D_CARTER + 32))
    for x in (-124, 124):
        for y in range(-175, 176, 50):
            tornillo("t_carter", T(x, y, -70) @ RX(180), d, r=4)
    tornillo("drenaje", T(95, 90, -170) @ RY(98), d, r=9, material="laton")
    anclas["4"] = Vector((112, 60, D_CARTER - 100))


# desplazamientos por el eje de bancada
D_PISTON, D_JUNTA, D_VALV, D_CULATA, D_RES, D_LEVAS, D_TAPA = 285, 392, 462, 612, 652, 738, 806


def pistones(k):
    m, e = bancada(k), eje(k)
    for i, y in enumerate(Y[k]):
        d = e * D_PISTON
        alto_pin = 172
        r = 45.2
        q = lambda z: z
        perfil = [(0, 32), (r - 1, 32), (r, 31)]
        for z in (26, 20.5, 14):                  # tres ranuras
            a = 1.6 if z > 15 else 3
            perfil += [(r, z), (r - 4, z), (r - 4, z - a), (r, z - a)]
        perfil += [(r, -28), (r - 3, -28), (r - 5, 6), (0, 6)]
        cuerpo = cad.revolve(cad.Plane.XZ * cad.Polygon(*perfil, align=None), cad.Axis.Z)
        for t in (-1, 1):                         # faldón rebajado junto a los apoyos del bulón
            cuerpo -= Pos(0, t * 48, -14) * Box(66, 26, 36)
            cuerpo += Pos(0, t * 26, -2) * Rot(90, 0, 0) * Cyl(15, 18)
        cuerpo -= Rot(90, 0, 0) * Cyl(11, 120)
        for x in (-20, 20):
            for t in (-17, 17):
                cuerpo -= Pos(x, t, 33) * Rot(0, x * 0.5, 0) * Cyl(15, 4)
        pm = m @ T(0, y, alto_pin)
        sol("piston", cuerpo, "piston", pm, d, "abierto", tol=0.02)
        bulon = Rot(90, 0, 0) * (Cyl(10.8, 66) - Cyl(6.5, 80))
        sol("bulon", bulon, "acero", pm, d, "abierto")
        for z, g, tono in ((26, 1.5, "acero"), (20.5, 1.5, "junta"), (14, 2.8, "acero")):
            an = Cyl(45.6, g) - Cyl(41.8, g * 3) - Pos(44, 0, 0) * Box(12, 1.6, 9)
            sol("anillo", an, tono, pm @ T(0, 0, z) @ Matrix.Rotation(math.radians(-70 + z * 5), 4, "Z"),
                e * (D_PISTON + 22 + (26 - z) * -0.0 + (z - 14) * 0.55), "abierto", tol=0.02)
        # biela de perfil en I, partida por el centro de la cabeza
        L = -BIELA
        b = cily(16, 22) + cily(35, 21, z=L)
        b += prisma([(-9, -8), (9, -8), (15, L + 26), (-15, L + 26)], 16)
        for x in (-29, 29):
            b += Pos(x, 0, L) * Box(17, 20, 34)
        for t in (-1, 1):
            b -= prisma([(-5, -24), (5, -24), (9, L + 42), (-9, L + 42)], 8, t * 9)
        b -= cily(11, 40) + cily(26.5, 40, z=L)
        for x in (-31, 31):
            b -= Pos(x, 0, L) * Cyl(4.2, 60)
        arriba = b & Pos(0, 0, L + 100) * Box(200, 60, 200)
        abajo = b & Pos(0, 0, L - 50) * Box(200, 60, 100)
        sol("biela", arriba, "forjado", pm, d, "abierto", maq=lambda c, n: abs(n.y) > 0.99 and (c.z > -17 or c.z < -112))
        sol("tapa_biela", abajo, "forjado", pm, d - e * 13, "abierto", maq=lambda c, n: abs(n.y) > 0.99)
        co = cily(26.3, 19, z=L) - cily(24.6, 40, z=L)
        sol("cojinete_biela", co & Pos(0, 0, L + 50) * Box(99, 60, 100), "oro", pm, d - e * 2, "abierto")
        for x in (-31, 31):
            tornillo("t_biela", pm @ T(x, 0, L - 17) @ RX(180), d - e * 17, "abierto", r=4.4, largo=30)
    if k == -1:
        anclas["3"] = m @ Vector((40, Y[-1][2] + 10, 178)) + e * D_PISTON


VALV = [(-1, -36, 21, 17.5), (1, 38, 19, 15.5)]   # lado, v en el plato, separación/2, radio del plato


def culata(k):
    m, e = bancada(k), eje(k)
    dy = 20 * k
    yc = Y[k]
    # junta
    j = Pos(0, dy * 0, 0) * Box(140, 376, 1.6)
    for y in yc:
        j -= Pos(0, y, 0) * Cyl(46.5, 9)
        for a in range(0, 360, 45):
            if a % 90:
                j -= Pos(56 * math.cos(math.radians(a)), y + 50.5 * math.sin(math.radians(a)), 0) * Cyl(3.6, 9)
    for y in (-162, -54, 54, 162):
        for v in (-59, 59):
            j -= Pos(v, max(-181, min(181, y + dy)), 0) * Cyl(6, 9)
    j = canto(j, [x for x in j.edges().filter_by(cad.Axis.Z) if abs(x.center().X) > 69], 10)
    sol("junta_culata", j, "junta", m @ T(0, 0, CUBIERTA + 0.8), e * D_JUNTA)
    for y in yc:
        sol("anillo_junta", Cyl(48.8, 2.6) - Cyl(46.4, 9), "acero", m @ T(0, y, CUBIERTA + 0.8), e * D_JUNTA)
    # culata: base estrecha, bandeja de levas ancha
    z0, z1 = CUBIERTA + 2, 338
    h = prisma([(-72, z0), (72, z0), (78, z0 + 40), (100, z0 + 66), (100, z1), (-100, z1), (-100, z0 + 66), (-78, z0 + 40)], 380)
    h -= Pos(0, 0, z1) * Box(182, 362, 62)
    for v in (-LEVA_V, LEVA_V):                   # apoyos de los árboles de levas
        for y in (-178, -74, 34, 140):
            h += Pos(v, y + (20 if k == 1 and abs(y) < 170 else 0), 318) * Box(48, 16, 32)
        h -= cily(14.5, 400, x=v, z=LEVA_U)
    for y in yc:
        h += Pos(0, y, 322) * Cyl(20, 42)
        h -= Pos(0, y, 300) * Cyl(13, 120)
        h -= Pos(0, y, z0) * cad.Sphere(43)
        for lado, v, sep, r in VALV:
            for t in (-sep, sep):
                h -= Pos(v * 1.45, y + t, 310) * Rot(0, lado * 16, 0) * Cyl(15, 24)
        for lado in (-1, 1):                      # lumbreras ovaladas; admisión hacia el valle
            for t in (-14, 14):
                h -= Pos(lado * 80, y + t, z0 + 44) * Rot(0, 90 + lado * 38, 0) * Cyl(13, 70)
        a = Pos(k * 77, y, z0 + 27) * Box(14, 86, 42)   # brida de escape
        for t in (-14, 14):
            a -= Pos(k * 77, y + t, z0 + 29) * Rot(0, 90, 0) * Cyl(12, 90)
        a -= Pos(k * 77, y, z0 + 29) * Box(60, 24, 16)
        for t in (-36, 36):
            a -= Pos(k * 77, y + t, z0 + 27) * Rot(0, 90, 0) * Cyl(4, 60)
        h += a
    for y in range(-165, 166, 55):
        for v in (-95, 95):
            h = h + Pos(v * 1.03, y, z1 - 15) * Cyl(8, 30) - Pos(v * 1.03, y, z1) * Cyl(3, 40)
    sol("culata", h, "fundido", m, e * D_CULATA, tol=0.06,
        maq=lambda c, n: n.z > 0.99 and c.z > 333 or n.z < -0.99 and c.z < z0 + 1 or abs(n.y) > 0.99 and abs(c.y) > 189 or abs(n.x) > 0.99 and abs(c.x) > 83.5 and c.z < 270)
    # válvulas y resortes
    for y in yc:
        for lado, v, sep, r in VALV:
            for t in (-sep, sep):
                vm = m @ T(v * 0.8, y + t, z0 + 6) @ RY(lado * 16)
                per = [(0, -2), (r - 1, -2), (r, -1), (r, 1), (r - 3, 3.5), (8, 9), (4, 17), (2.9, 26), (2.9, 97), (2.3, 98), (2.3, 100), (2.9, 101), (2.9, 105), (0, 105.6)]
                torno("valvula", per, "acero" if lado * k < 0 else "forjado", vm, e * D_VALV, "abierto", 40)
                rm = m @ T(v * 1.45, y + t, 305) @ RY(lado * 16)
                he = [(11 * math.cos(a), 11 * math.sin(a), 2 + 38 * a / (2 * math.pi * 6)) for a in (i * math.pi / 6 for i in range(73))]
                tubo("resorte", he, 1.9, "resorte", rm, e * D_RES, "abierto")
                torno("platillo", [(3, 0), (12.8, 0), (13.4, 2), (13, 3.5), (8, 4), (7, 7), (3, 7)], "acero", rm @ T(0, 0, 42), e * D_RES, "abierto", 40)
    if k == 1:
        anclas["5"] = m @ Vector((70, 150, 211)) + e * D_JUNTA
        anclas["6"] = m @ Vector((100, 150, 300)) + e * D_CULATA
    else:
        anclas["7"] = m @ Vector((-10, yc[0] - 40, z0 + 45)) + e * D_VALV
        anclas["8"] = m @ Vector((LEVA_V, -150, LEVA_U)) + e * D_LEVAS
    # árboles de levas
    for v in (-LEVA_V, LEVA_V):
        base = m @ T(v, 0, LEVA_U)
        s = cily(11.5, 384) + cily(15, 9, y=-196)
        for y in (-178, -74, 34, 140):
            s += cily(14.2, 20, y=y + (20 if k == 1 and abs(y) < 170 else 0))
        lob = None
        for i, y in enumerate(yc):
            ang = 120 * i + (40 if v > 0 else -60) + (60 if k == 1 else 0)
            for t in (-20, 20):
                a = math.radians(ang)
                q = lambda r, b: (r * math.sin(a + b), r * math.cos(a + b))
                c1 = cily(17, 13, y=y + t) + cily(8, 13, 17 * math.sin(a), y + t, 17 * math.cos(a))
                g = math.acos((17 - 8) / 17)
                p1, p2 = q(17, g), q(17, -g)
                o = (17 * math.sin(a), 17 * math.cos(a))
                e1, e2 = q(8, g), q(8, -g)
                c1 += prisma([p1, (o[0] + e1[0], o[1] + e1[1]), (o[0] + e2[0], o[1] + e2[1]), p2], 13, y + t)
                lob = c1 if lob is None else lob + c1
        sol("arbol_levas", s, "forjado", base, e * D_LEVAS, tol=0.03)
        sol("levas", lob, "acero", base, e * D_LEVAS, tol=0.02)
    # tapa de válvulas
    c = Pos(0, 0, 341.5) * Box(204, 384, 7)
    c = canto(c, c.edges().filter_by(cad.Axis.Z), 14)
    domo = None
    for v in (-54, 54):
        x = Pos(v, 0, 362) * Box(88, 372, 40)
        x = canto(x, x.edges().filter_by(cad.Axis.Y).group_by(cad.Axis.Z)[-1], 24)
        x = canto(x, x.edges().filter_by(lambda q: q.center().Z > 345), 7)
        domo = x if domo is None else domo + x
    c += domo + Pos(0, 0, 350) * Box(40, 366, 18)
    for y in yc:
        c -= Pos(0, y, 350) * Cyl(14, 60)
    for v in (-54, 54):
        for y in range(-150, 151, 30):
            c += Pos(v, y, 382.4) * Box(50, 4, 3)
    sol("tapa_valvulas", c, "tapa", m, e * D_TAPA, maq=lambda c, n: n.z > 0.99 and 383.5 < c.z < 385 and abs(c.y) < 160)
    g = Pos(0, 0, 0) * Box(202, 382, 2.4) - Box(188, 368, 9)
    sol("junta_tapa", canto(g, [x for x in g.edges().filter_by(cad.Axis.Z) if abs(x.center().X) > 100], 13), "goma", m @ T(0, 0, 337), e * (D_TAPA - 14))
    for y in range(-165, 166, 66):
        for v in (-99, 99):
            tornillo("t_tapa", m @ T(v * 0.99, y, 345), e * D_TAPA, r=3.6, largo=8)
    if k == 1:
        torno("tapon_aceite", [(0, 20), (17, 20), (20, 17), (20, 5), (16, 4), (16, 0)], "plastico", m @ T(54, 120, 382), e * D_TAPA, pasos=14)
        anclas["9"] = m @ Vector((98, 100, 365)) + e * D_TAPA


D_DIST = -640


def correa_puntos():
    """Línea media de la correa: arcos y tangentes comunes. Radio negativo = polea por fuera (dorso)."""
    c, s = math.cos(math.radians(30)), 0.5
    cen = lambda k, v: (k * (LEVA_U * s + v * c), LEVA_U * c - v * s)
    P = [((0, 0), 31), ((-72, 66), -27), (cen(-1, LEVA_V), 61), (cen(-1, -LEVA_V), 61), ((0, 205), -40),
         (cen(1, -LEVA_V), 61), (cen(1, LEVA_V), 61), ((74, 70), -27)]
    n = len(P)
    sal = []
    for i in range(n):
        (a, ra), (b, rb) = P[i], P[(i + 1) % n]
        D = (b[0] - a[0], b[1] - a[1])
        sal.append(math.atan2(D[1], D[0]) + math.acos((ra - rb) / math.hypot(*D)))
    pts = []
    for i in range(n):
        (cx, cz), r = P[i]
        a0, a1 = sal[i - 1], sal[i]
        giro = -((a0 - a1) % (2 * math.pi)) if r > 0 else (a1 - a0) % (2 * math.pi)
        pasos = max(2, int(abs(giro * r)))
        for j in range(pasos + 1):
            a = a0 + giro * j / pasos
            pts.append((cx + r * math.cos(a), cz + r * math.sin(a), math.cos(a), math.sin(a)))
        (nx, nz), rb = P[(i + 1) % n]
        x1, z1 = pts[-1][:2]
        x2, z2 = nx + rb * math.cos(a1), nz + rb * math.sin(a1)
        t = int(math.hypot(x2 - x1, z2 - z1))
        pts += [(x1 + (x2 - x1) * j / t, z1 + (z2 - z1) * j / t, math.cos(a1), math.sin(a1)) for j in range(1, t)]
    assert abs(math.hypot(pts[0][0] - pts[-1][0], pts[0][1] - pts[-1][1])) < 3, "la correa no cierra"
    return P, pts


def polea_dentada(r, dientes, agujeros=True):
    pts = []
    for i in range(dientes):
        for f, rr in ((0, r - 1.6), (0.46, r - 1.6), (0.56, r - 4.6), (0.9, r - 4.6)):
            a = 2 * math.pi * (i + f) / dientes
            pts.append((rr * math.cos(a), rr * math.sin(a)))
    s = cad.extrude(cad.Polygon(*pts, align=None), 15, both=True)
    if agujeros:
        s -= Pos(0, 0, 14) * (Cyl(r - 10, 14) - Cyl(19, 30))
        for a in range(0, 360, 60):
            s -= Rot(0, 0, a) * Pos(34, 0, 0) * Cyl(9, 60)
    return s


def distribucion():
    d = Vector((0, D_DIST, 0))
    y0 = -222
    P, pts = correa_puntos()
    largo = [0]
    for a, b in zip(pts, pts[1:] + pts[:1]):
        largo.append(largo[-1] + math.hypot(b[0] - a[0], b[1] - a[1]))
    paso = largo[-1] / round(largo[-1] / 8)
    v, caras, n = [], [], len(pts)
    for (x, z, nx, nz), l in zip(pts, largo):
        den = -4.2 if (l % paso) / paso < 0.45 else -1.4
        for o, y in ((1.4, -14), (1.4, 14), (den, 14), (den, -14)):
            v.append(((x + nx * o) / 1000, y / 1000, (z + nz * o) / 1000))
    for i in range(n):
        for j in range(4):
            q = (i + 1) % n
            caras.append((i * 4 + j, i * 4 + (j + 1) % 4, q * 4 + (j + 1) % 4, q * 4 + j))
    o = E.malla("correa", v, caras, MAT["goma"], suave=True)
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.mesh.normals_make_consistent(inside=False)
    bpy.ops.object.mode_set(mode="OBJECT")
    meter(o, T(0, y0, 0), d * 1.0)
    ant = d * 0.82                                # poleas detrás de la correa
    for i, ((x, z), r) in enumerate(P):
        base = T(x, y0, z) @ AY
        if r == 61:
            s = polea_dentada(61, 48) - Cyl(6, 60)
            sol("polea_leva", s, "forjado", base, ant, maq=lambda c, n: abs(n.z) > 0.99 and c.z > 6)
            tornillo("t_polea", base @ T(0, 0, 15), ant, r=8.5, largo=26)
        elif r == 31:
            s = polea_dentada(31, 24, False) + Pos(0, 0, -16) * Cyl(37, 2) - Cyl(16, 90)
            sol("polea_ciguenal", s, "acero", base, ant)
        else:
            w = 40 if i == 4 else 27
            torno("polea_lisa", [(8, 12), (w - 7, 12), (w - 5, 15), (w - 1.5, 15), (w - 1.5, -15), (w - 5, -15), (w - 7, -12), (8, -12)], "acero", base, ant)
            tornillo("t_polea", base @ T(0, 0, 12), ant, r=7, largo=20)
    # bomba de agua con su cuerpo, soporte y tensor hidráulico
    dm = d * 0.5
    b = cily(48, 20, 0, -204, 205 - 45) + cily(30, 26, 0, -206, 205) + prisma([(-52, 150), (52, 150), (34, 215), (-34, 215)], 12, -202)
    for x, z in ((-48, 128), (48, 128), (-46, 186), (46, 186)):
        b = b + cily(10, 14, x, -203, z) - cily(4, 40, x, -203, z)
    sol("bomba_agua", b, "fundido", d=dm, maq=lambda c, n: abs(n.y) > 0.99)
    sol("eje_bomba", cily(9, 36, 0, -222, 205), "acero", d=dm)
    ten = Pos(112, -212, 2) * (Cyl(14, 62) + Pos(0, 0, -26) * Box(48, 22, 14))
    sol("tensor", ten, "fundido", d=ant)
    sol("vastago", Pos(112, -212, 42) * Cyl(5, 30), "acero", d=ant)
    br = prisma([(66, 56), (84, 56), (122, 54), (122, 64), (84, 86), (66, 84)], 9, -203)
    sol("brazo_tensor", br, "acero", d=ant)
    anclas["10"] = Vector((-150, y0 - 14 + D_DIST, 118))
    return P, y0


D_MULT, D_PLENO = 345, 580


def admision():
    d = (0, 0, D_MULT)
    c, s = math.cos(math.radians(30)), 0.5
    for k in (-1, 1):                             # bridas inclinadas contra cada culata
        f = Pos(0, 0, 0) * Box(8, 350, 46)
        for y in Y[k]:
            for t in (-14, 14):
                f -= Pos(0, y + t, 0) * Rot(0, 90, 0) * Cyl(12, 30)
        f = canto(f, f.edges().filter_by(cad.Axis.X), 10)
        fm = bancada(k) @ T(-k * 106, 0, 300)
        sol("brida_adm", f, "fundido", fm, d, maq=lambda c, n: abs(n.x) > 0.99)
        g = Box(1.6, 350, 46)
        for y in Y[k]:
            g -= Pos(0, y, 0) * Box(20, 54, 24)
        sol("junta_adm", g, "junta", bancada(k) @ T(-k * 101, 0, 300), Vector(d) + Vector((k * c, 0, -s)) * 34)
        for y in Y[k]:
            for t in (-14, 14):
                a = bancada(k) @ Vector((-k * 106, y + t, 300))
                tubo("conducto", [a, (a.x - k * 12, y + t, a.z + 22), (k * 40, y + t, 398)], 14.5, "fundido", d=d)
            q = Vector((k * 62, y, 384))
            im = T(*q) @ RY(k * 24)
            torno("inyector", [(0, -22), (4, -22), (4, -10), (7.5, -9), (7.5, 8), (6, 9), (6, 20), (7, 20), (7, 24), (0, 24)], "plastico", im, d, pasos=32)
            sol("conector_iny", Pos(k * 9, 0, 3) * Box(14, 11, 12), "cable", im, d)
        qx, qz = k * (62 + 28 * math.sin(math.radians(24))), 384 + 30 * math.cos(math.radians(24))
        rail = cily(9, 330, qx, 0, qz) - cily(6, 340, qx, 0, qz)
        for y in Y[k]:
            rail += Pos(qx, y, qz) * Box(20, 20, 18)
        sol("riel", rail, "maquinado", d=d)
    tubo("cruce_riel", [(74, 165, 411), (60, 190, 416), (-60, 190, 416), (-74, 165, 411)], 5, "acero", d=d)
    b = Pos(0, 0, 402) * Box(112, 360, 12) + Pos(0, 0, 366) * Box(44, 340, 66)
    b = canto(b, [e for e in b.edges().filter_by(cad.Axis.Z) if e.center().Z > 396], 12)
    for k in (-1, 1):
        for y in Y[k]:
            b -= Pos(k * 27, y, 400) * Box(30, 50, 40)
    sol("multiple_inferior", b, "fundido", d=d, maq=lambda c, n: n.z > 0.99 and c.z > 406)
    g = Pos(0, 0, 409) * Box(112, 360, 1.8)
    for k in (-1, 1):
        for y in Y[k]:
            g -= Pos(k * 27, y, 409) * Box(32, 52, 9)
    sol("junta_pleno", g, "junta", d=(0, 0, (D_MULT + D_PLENO) / 2 - 8))
    anclas["11"] = Vector((78, 128, 411 + D_MULT))
    # pleno
    d = (0, 0, D_PLENO)
    b = Pos(0, 0, 416) * Box(114, 362, 12)
    b = canto(b, b.edges().filter_by(cad.Axis.Z), 12)
    sol("brida_pleno", b, "fundido", d=d, maq=lambda c, n: abs(n.x) > 0.99 or n.z < -0.99)
    for k in (-1, 1):
        for y in Y[k]:
            for t in (-13, 13):
                tubo("ducto_pleno", [(k * 27, y + t, 418), (k * 40, y + t, 438), (k * 74, y + t, 452), (k * 92, y + t, 478)], 16, "fundido", d=d)
    b = Pos(0, 0, 490) * Box(236, 350, 66)
    b = canto(b, b.edges().filter_by(cad.Axis.Z), 26)
    b = canto(b, b.edges().group_by(cad.Axis.Z)[-1], 13)
    b = canto(b, b.edges().group_by(cad.Axis.Z)[0], 13)
    for x in (-98, -88, -78, 78, 88, 98):         # nervios a los lados del rótulo
        b += Pos(x, 0, 523.5) * Box(4, 270, 5)
    b += Pos(0, 0, 523.2) * Box(134, 296, 3)
    b += Pos(0, 176, 490) * Rot(90, 0, 0) * Cyl(40, 26)
    sol("pleno", b, "fundido", d=d, maq=lambda c, n: n.z > 0.99 and c.z > 525.5)
    for txt, alto, x in (("3000", 74, 6), ("DOHC 24 VALVE", 29, 44)):
        o = E.texto("rotulo", txt, alto / 1000, 0.006, MAT["maquinado"], (0, 0, 0), (0, 0, 0))
        o.scale.x = 1.12
        meter(o, T(x, 0, 526.5) @ Matrix.Rotation(math.radians(90), 4, "Z"), d)
    tb = cily(44, 46, 0, 212, 490) - cily(31, 80, 0, 212, 490) + Pos(0, 192, 490) * Box(96, 10, 96) - cily(31, 80, 0, 212, 490)
    tb += Pos(52, 214, 490) * Box(20, 34, 44)
    sol("cuerpo_mariposa", tb, "fundido", d=d, maq=lambda c, n: abs(n.y) > 0.99)
    sol("mariposa", Pos(0, 214, 490) * Rot(78, 0, 0) * Cyl(30.8, 2), "laton", d=d)
    sol("sensor_mariposa", Pos(70, 214, 490) * Box(16, 30, 36), "plastico", d=d)
    for x in (-50, 50):
        for y in (-170, -54, 54, 170):
            tornillo("t_pleno", T(x, y, 422), d, r=4.5, largo=20)
    for y in (-120, -60):
        torno("boquilla", [(0, 26), (5, 26), (5.8, 23), (4.6, 20), (4.6, 0), (9, 0)], "laton", T(116, y, 486) @ RY(90), d, pasos=24)
    anclas["12"] = Vector((118, 60, 490 + D_PLENO))


def vestido():
    """Solo en el motor armado: escape atmosférico, bobinas, cables, mangueras y soportes."""
    A = dict(solo="armado")
    for k in (-1, 1):                             # múltiple de escape de fundición, sin turbo
        m = bancada(k)
        for y in Y[k]:
            tubo("escape", [(k * 84, y, 241), (k * 112, y, 236), (k * 128, y * 0.86 + 12, 208)], 19, "hierro", m, **A)
            sol("brida_esc", canto(q := Pos(k * 89, y, 239) * Box(9, 84, 40), q.edges().filter_by(cad.Axis.X), 12), "hierro", m, **A)
            for t in (-36, 36):
                tornillo("t_esc", m @ T(k * 93, y + t, 239) @ RY(90 * k), r=5, **A)
        tubo("colector", [(k * 128, -118, 208), (k * 132, 0, 204), (k * 130, 110, 196), (k * 122, 158, 150)], 24, "hierro", m, **A)
        torno("brida_colector", [(24, 0), (40, 0), (40, 10), (24, 10)], "acero", m @ T(k * 121, 162, 140), **A)
    b = Pos(0, -128, 448) * Box(10, 10, 10)
    bx = 158
    for i in range(3):                            # paquete de tres bobinas junto a la culata
        c = Pos(0, -10 + i * 44, 0) * Box(56, 40, 48)
        bm = bancada(1) @ T(60, -20, 418)
        sol("bobina", canto(c, c.edges(), 4), "plastico", bm, **A)
        for x in (-14, 14):
            torno("torre", [(0, 20), (7, 20), (8, 0), (0, 0)], "plastico", bm @ T(x, -10 + i * 44, 24), pasos=28, **A)
    sol("base_bobina", Pos(0, 34, -26) * Box(66, 140, 5), "acero", bm, **A)
    n = 0
    for k in (-1, 1):                             # cables de bujía
        for y in Y[k]:
            t = bm @ Vector((-14 if k < 0 else 14, -10 + (n % 3) * 44, 44))
            p = bancada(k) @ Vector((0, y, 356))
            q = bancada(k) @ Vector((0, y, 405))
            if k < 0:
                via = [(110, -196 - n * 11, 452), (-60, -204 - n * 11, 452)]
                tubo("cable", [t, t + Vector((-8, -14, 26)), *via, q + Vector((0, -20, 12)), q, p], 4, "cable", **A)
            else:
                tubo("cable", [t, t + Vector((14, 0, 24)), q + Vector((62, 0, 34)), q + Vector((4, 0, 8)), p], 4, "cable", **A)
            torno("capuchon", [(0, 26), (7, 26), (9, 20), (12, 6), (15, 4), (15, 0)], "goma", bancada(k) @ T(0, y, 362), pasos=28, **A)
            n += 1
    tubo("vacio", [(140, -120, 486), (160, -122, 492), (166, -90, 500), (160, -62, 492), (140, -60, 486)], 5, "goma", **A)
    tubo("vacio", [(119, 40, 500), (150, 60, 505), (150, 160, 500), (84, 214, 478)], 5.5, "goma", **A)
    tubo("vacio", [(-119, 60, 500), (-150, 100, 505), (-130, 200, 505), (-46, 220, 510)], 5.5, "goma", **A)
    tubo("agua", [(0, -170, 330), (0, -200, 372), (60, -212, 390), (120, -206, 402)], 15, "goma", **A)
    tubo("mazo", [(-60, 200, 430), (40, 205, 440), (118, 150, 440), (124, 0, 438), (120, -110, 436)], 7, "plastico", **A)
    s = Pos(150, 0, -20) * Box(12, 120, 74) + Pos(176, 0, -20) * Rot(90, 0, 0) * Cyl(28, 60)
    s -= Pos(176, 0, -20) * Rot(90, 0, 0) * Cyl(21, 90)
    sol("soporte", s, "negro", **A)
    sol("buje", Pos(176, 0, -20) * Rot(90, 0, 0) * (Cyl(20.6, 56) - Cyl(7, 90)), "goma", **A)
    for y in (-40, 40):
        tornillo("t_soporte", T(156, y, 4) @ RY(90), r=7, **A)
    sol("filtro_aceite", canto(q := Pos(152, -120, -30) * Rot(0, 90, 0) * Cyl(34, 70), q.edges(), 6), "maquinado", **A)


def guias(P, y0):
    def linea(a, b):
        a, b = Vector(a), Vector(b)
        o = E.cilindro("guia", 0.0009, (b - a).length / 1000, MAT["linea"], bisel=0, lados=8)
        m = (b - a).to_track_quat("Z", "Y").to_matrix().to_4x4()
        m.translation = (a + b) / 2
        meter(o, m, solo="abierto")
    for k in (-1, 1):
        e = eje(k)
        for y in Y[k]:
            o = Vector((0, y, 0))
            linea(o + e * 212, o + e * (CUBIERTA + D_CULATA + 2))
            linea(o + e * 950, o + e * 1140)
        for v in (-LEVA_V, LEVA_V):               # quiebro: del árbol a su polea
            a = bancada(k) @ Vector((v, -200, LEVA_U))
            linea(a + e * D_LEVAS, a)
            linea(a, a + Vector((0, D_DIST * 0.82 - 5, 0)))
    linea((0, -200, 0), (0, y0 + D_DIST * 0.82, 0))
    linea((0, 0, 135), (0, 0, 366 + D_MULT - 30))
    for x in (-52, 52):
        for y in (-170, 170):
            linea((x, y, 408 + D_MULT), (x, y, 410 + D_PLENO))
    for x, y in ((-124, -175), (124, -175), (124, 175), (-124, 175)):
        linea((x, y, -65), (x, y, -65 + D_CARTER))


# ---------- escena ----------
def luces():
    esc = bpy.context.scene
    esc.render.film_transparent = True
    w = esc.world.node_tree
    n, l = w.nodes, w.links
    c, s, r = n.new("ShaderNodeTexCoord"), n.new("ShaderNodeSeparateXYZ"), n.new("ShaderNodeValToRGB")
    m = n.new("ShaderNodeMapRange")
    m.inputs[1].default_value, m.inputs[2].default_value = -1, 1
    l.new(c.outputs["Generated"], s.inputs[0])
    l.new(s.outputs["Z"], m.inputs[0])
    l.new(m.outputs[0], r.inputs[0])
    e = r.color_ramp.elements                     # horizonte oscuro: da contorno al metal
    e[0].position, e[0].color = 0.0, (0.75, 0.76, 0.78, 1)
    e[1].position, e[1].color = 1.0, (1, 1, 1, 1)
    for pos, v in ((0.40, 0.4), (0.48, 0.06), (0.56, 0.16), (0.7, 0.8)):
        e.new(pos).color = (v, v, v * 1.03, 1)
    l.new(r.outputs[0], n["Background"].inputs["Color"])
    n["Background"].inputs["Strength"].default_value = 0.75


def foco(nombre, pos, mira, tam, w, tono="#ffffff"):
    d = bpy.data.lights.new(nombre, "AREA")
    d.shape, d.size, d.size_y, d.energy, d.color = "RECTANGLE", tam[0], tam[1], w, E.color(tono)[:3]
    o = bpy.data.objects.new(nombre, d)
    bpy.context.collection.objects.link(o)
    o.location = pos
    E._mirar(o, mira)


def main():
    carpeta = Path(sys.argv[1]).resolve()
    ancho = int(sys.argv[2]) if len(sys.argv) > 2 else 900
    muestras = int(sys.argv[3]) if len(sys.argv) > 3 else 16
    modo = sys.argv[4] if len(sys.argv) > 4 else "todo"
    carpeta.mkdir(parents=True, exist_ok=True)
    E.nueva()
    materiales()
    bloque(); ciguenal(); carter()
    for k in (-1, 1):
        pistones(k); culata(k)
    P, y0 = distribucion()
    admision(); vestido(); guias(P, y0)
    cuenta = lambda n: sum(1 for o, *_ in piezas if o.name.split(".")[0] == n)
    assert (cuenta("piston"), cuenta("biela"), cuenta("anillo"), cuenta("valvula"), cuenta("resorte"), cuenta("arbol_levas"),
            cuenta("polea_leva"), cuenta("inyector"), cuenta("culata")) == (6, 6, 18, 24, 24, 4, 4, 6, 2)
    luces()
    foco("cenital", (0.3, -0.5, 2.6), (0, 0, 0.2), (2.6, 2.6), 70)
    foco("izquierda", (-2.4, -1.8, 0.9), (0, 0, 0.2), (1.2, 2.6), 38, "#f2f6ff")
    foco("derecha", (2.6, -0.4, 0.7), (0, 0, 0.2), (1.0, 2.6), 38, "#fff8ee")
    foco("contra", (-0.8, 2.6, 1.6), (0, 0, 0.3), (2.4, 1.0), 40)
    datos = {}
    for estado in ("abierto", "armado"):
        if modo not in (estado, "todo"):
            continue
        vis = []
        for o, m, d, solo in piezas:
            o.matrix_world = Matrix.Translation(d if estado == "abierto" else (0, 0, 0)) @ m
            o.hide_render = solo is not None and solo != estado
            if not o.hide_render:
                vis.append(o)
        bpy.context.view_layer.update()
        tam = (ancho, round(ancho * 1.08)) if estado == "abierto" else (round(ancho * 0.5), round(ancho * 0.5))
        cam = E.camara((0.60, -0.80, 0.50), [o for o in vis if o.name.split(".")[0] != "guia"], 100, 1.0, tam=tam)
        esc = bpy.context.scene
        # encuadre exacto con lo que de verdad se ve
        for _ in range(3):
            bpy.context.view_layer.update()
            q = [world_to_camera_view(esc, cam, o.matrix_world @ Vector(c)) for o in vis for c in o.bound_box]
            x0, x1, z0, z1 = min(p.x for p in q), max(p.x for p in q), min(p.y for p in q), max(p.y for p in q)
            lado = max(tam) / tam[0], max(tam) / tam[1]
            cam.data.shift_x += ((x0 + x1) / 2 - 0.5) / lado[0]
            cam.data.shift_y += ((z0 + z1) / 2 - 0.5) / lado[1]
            cam.data.lens *= 0.97 / max(x1 - x0, z1 - z0)
        bpy.context.view_layer.update()
        E.render(carpeta / f"{estado}.png", muestras)
        if estado == "abierto":
            (carpeta / "anclas.json").write_text(json.dumps(
                {n: list(world_to_camera_view(esc, cam, a / 1000))[:2] for n, a in anclas.items()}))
        bpy.data.objects.remove(cam)
    if modo == "todo":
        E.guardar(carpeta / "motor.blend")


main()
