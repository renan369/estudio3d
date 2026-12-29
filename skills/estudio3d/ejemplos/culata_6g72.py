"""Culata DOHC del 6G72 (motor de 1994): fundición, conductos, agua, aceite, roscas y distribución.

Uso: python culata_6g72.py [carpeta] [muestras] [paso_mm] [vistas...]   (la vista `motor`, sola, monta las dos culatas en el bloque)
Ejes de la bancada de motor_6g72: x a lo largo, y a lo ancho (admisión en -y, el valle), z desde la cara de junta.
Del manual: altura 132, apoyos de leva 26, altura de leva 34,91 (desde 1993), guías, asientos y válvulas.
De las fotos, enderezadas con los 8 tornillos: contorno, cámaras, inclinación de válvulas, levas y apoyos.
Del corte y del esquema de engrase del manual (11E-7 y 11E-11): recorrido de las galerías de aceite.
Estimado: camisa de agua, diámetros de aceite, forma interior de los conductos y caras laterales.
"""
import math
import sys
from pathlib import Path

import manifold3d as mf
import numpy as np
from skimage.measure import label

sys.path.insert(0, str(Path(__file__).resolve().parent))
import motor_6g72_fundido as b
from motor_6g72_fundido import (C30, DRENAJE_R, DRENAJE_Y, JUNTA, RANURAS, SUBIDA, ranura,
                                CILINDROS, CULATA, DRENAJES, EXTREMOS, GAPS, TY, Molde, cil, dcaja, dpoligono, dprisma,
                                hacia_x, letras, matriz, perno, rosca, suave)

ALTO, LEVA_Y, ANGULO, VALVULA_X = 132.0, 64.0, math.radians(28), 19.5
SA, CA, TA = math.sin(ANGULO), math.cos(ANGULO), math.tan(ANGULO)
MUELLE = 60.0                              # asiento del muelle, medido desde la cara de la válvula
APOYOS = CILINDROS + (-180.0, 180.0)
# lado (-1 admisión, 1 escape): y de la válvula, radio de cabeza, asiento, conducto, guía, largo de válvula
LADOS = {-1: (16.5, 17.5, 18.0, 13.5, 45.5, 106.28), 1: (17.5, 15.3, 16.5, 12.0, 50.5, 105.4)}
TAQUE = (27.0, 114.0)                      # y, z de la rótula del taqué hidráulico
GALERIA_Z, CRUCE_X = 82.0, -67.3         # las galerías salen por los tapones Allen de los extremos
GALERIA_LEVA = {-1: (86.4, 91.0), 1: (87.0, 90.0)}                # y, z de la galería de los apoyos de leva, por la pared exterior (manual, 11E-11)
CARA = (-91.0, 45.0)                       # y, z del centro de la cara de admisión: mira 30° hacia arriba y queda a 30° de la horizontal en el motor (11E-7)
INYECTOR = (-84.3, 66.4)                   # y, z de la punta, inclinada 45° en la culata
CONICIDAD, CUMBRERA, ASOMA = 0.3, 14.0, 1.3          # paredes inclinadas de la cámara (foto) y radio del techo: dejan 44 cm3 con válvulas y bujía
OREJAS = (-33.0, 33.0)                     # y de las dos ventanas del extremo x=181
# las fotos se midieron con 105 entre cilindros: lo de en medio se estira a 108 y los extremos se quedan
estira = lambda x: x * 108 / 105 if abs(x) < 160 else x
CONTORNO = [(estira(x), y) for y, x in (  # visto por la cara de junta, en sentido de giro
    (-43, 196), (-12, 199), (-7, 178), (16, 178), (20, 197), (64, 194), (71, 160), (68, 125), (66, 70), (74, 52), (74, 33), (67, 26),
    (66, -45), (75, -57), (75, -76), (67, -86), (66, -120), (63, -160), (52, -174), (-5, -175), (-50, -174), (-59, -164), (-61, -145),
    (-66, -115), (-65, -88), (-69, -63), (-60, -50), (-60, -38), (-66, -22), (-66, 22), (-60, 42), (-60, 65), (-66, 90), (-66, 115), (-62, 142), (-57, 162))]
# tornillos de la tapa: y, x; tres en el escape, de dos fotos: salen a 135 y 25, pero los lóbulos piden 145 y 36; el de delante lo tapa la boca de aceite
TAPA = [(-90, estira(x)) for x in (-148, -34, 61, 141)] + [(90, estira(-148)), (90, 36), (90, estira(141)), (0, -178), (0, 178)]
ESPARRAGOS = [(estira(x), 26, 5) for x in (155, 52, -55, -158)] + [(estira(x), 60, 5) for x in (66, -25, -130)]  # 14 de M10 en el motor, según el catálogo

# tornillos de las tapas de leva: M8x40 en los extremos y M6x38 en las centrales (catálogo y pares del manual)
TORNILLO_TAPA = {True: (8, 1.25, 40), False: (6, 1.0, 38)}


def cara(y, z):
    """Distancia por fuera de la cara de admisión y altura a lo largo de ella."""
    return -(y - CARA[0]) * C30 + (z - CARA[1]) * 0.5, (y - CARA[0]) * 0.5 + (z - CARA[1]) * C30


def en_cara(m):
    """Lleva a la cara de admisión una pieza con x a lo largo, y hacia arriba y z hacia fuera."""
    return m.transform(np.array([[1, 0, 0, 0], [0, 0.5, -C30, CARA[0]], [0, C30, 0.5, CARA[1]]]))


def asiento(c, sx, l):
    """Centro de la cara de la válvula, que asoma `ASOMA` mm del techo de la cámara."""
    y = LADOS[l][0]
    return np.array([c + sx * VALVULA_X, l * y, (34 - y) * TA - ASOMA / CA])


# x, z de los machones del costado de escape donde se atornilla el tirante delantero del pleno (foto del motor por el lado de la dirección)
TIRANTE = [(103, 86), (68, 86)]


def machones_tirante():
    """Los dos machones que se suman a la culata y sus roscas."""
    en = lambda m, y0: mf.Manifold.batch_boolean([m.rotate((-90, 0, 0)).translate((x0, y0, z0)) for x0, z0 in TIRANTE], mf.OpType.Add)
    return en(cil(9, 12, n=48), 94), en(rosca(8, 1.25, 11), 106)


def eje(l):
    return np.array([0, l * SA, CA])


VALVULAS = [(c, sx, l) for c in CILINDROS for sx in (-1, 1) for l in (-1, 1)]


# ---------- distancias ----------

def molde(paso, z1=ALTO + 8):
    m = Molde.__new__(Molde)
    m.paso, m.origen = paso, np.array([-206.0, -112, -8])
    m.ejes = [np.arange(a, c, paso, np.float32) for a, c in zip(m.origen, (212, 112, z1))]
    m.campo = np.full([len(e) for e in m.ejes], 60, np.float32)
    return m


def dbarra(p, a, c, r, canto=None):
    """Barra de a hacia c: con `canto`, extremos planos y cantos de ese radio; sin él, redondos."""
    a, c = np.asarray(a, float), np.asarray(c, float)
    d = c - a
    largo = np.linalg.norm(d)
    u = d / largo
    q = [k - o for k, o in zip(p, a)]
    t = sum(k * w for k, w in zip(q, u))
    n = sum(k * k for k in q)
    if canto is None:
        s = np.clip(t, 0, largo)
        return np.sqrt(np.maximum(n - 2 * s * t + s * s, 0)) - r
    return dprisma(np.sqrt(np.maximum(n - t * t, 0)) - r, t, 0, largo, canto)


def camino(c, sx, l):
    """Eje del conducto: garganta de la válvula, codo y salida lateral, donde se junta con el de su pareja."""
    a, d = asiento(c, sx, l), eje(l)
    return [a - d * 4, a + d * 17] + ([(c + sx * 12, -50, 31.5), (c + sx * 10, CARA[0] - 16 * C30, CARA[1] + 8)] if l < 0 else [(c + sx * 12, 47, 31), (c + sx * 10, 104, 29)])


def dconductos(p, extra=0.0, cs=CILINDROS):
    f = None
    for c in cs:
        for l in (-1, 1):
            for sx in (-1, 1):
                k = camino(c, sx, l)
                for a, e in zip(k, k[1:]):
                    d = dbarra(p, a, e, LADOS[l][3] + extra)
                    f = d if f is None else suave(f, d, 6)
    return f


def dcamara(p, c, extra=0.0):
    x, y, z = p
    return np.maximum(np.hypot(x - c, y) - 43 - extra, (np.abs(y) - 34) * SA + z * CA - extra)


# ---------- fundición ----------

def fundir(paso):
    m = molde(paso)
    X, Y, Z = (-200, 200), (-110, 110), (-4, ALTO + 4)
    todo = (X, Y, Z)

    def mas(f, k=5.0, caja=todo):
        m.mas(caja, lambda x, y, z: f((x, y, z)), k)

    def col(x0, y0, r, z0, z1, k=5.0):
        mas(lambda p: dprisma(np.hypot(p[0] - x0, p[1] - y0) - r, p[2], z0, z1, 1.5), k, ((x0 - r - 2, x0 + r + 2), (y0 - r - 2, y0 + r + 2), (z0, z1)))

    mas(lambda p: dprisma(dpoligono(p[0], p[1], CONTORNO) , p[2], -4, 22, 2), 4)
    redondo = lambda pts, r: lambda u, v: dpoligono(u, v, mf.CrossSection([pts]).offset(-r, mf.JoinType.Miter).to_polygons()[0].tolist()) - r
    perfil = [(-62, 4), (-62, 40), (-70, 66), (-80, 90), (-94, 114), (-94, ALTO + 6), (94, ALTO + 6), (94, 76), (62, 40), (62, 4)][::-1]
    bombeo = lambda x, z: 1 + 0.006 * (x / 180) ** 2 + 0.006 * ((z - 100) / 50) ** 2  # las paredes de molde nunca son planas
    pared = redondo(perfil, 9)
    mas(lambda p: dprisma(pared(p[1] * bombeo(p[0], p[2]), p[2]), p[0] * (1 + 4e-4 * (p[1] / 60) ** 2 + 4e-4 * (p[2] / 60) ** 2), -183, 183, 5), 8)
    dentro = [(-88, ALTO + 20), (-88, 115), (-74.5, 92), (-58, 51), (58, 51), (88, 82), (88, ALTO + 20)]
    pozo = redondo(dentro, 7)
    m.menos(todo, lambda x, y, z: dprisma(pozo(y * bombeo(x, z), z), x, -173, 173, 6), 5)
    # espina central con sus rieles de taqués, pozos de bujía y machones de tornillo
    for l in (-1, 1):
        mas(lambda p: dcaja(p, (0, l * 27, 70), (176, 6, 22), 3), 6)
        for c in CILINDROS:
            for sx in (-1, 1):
                x0 = c + sx * VALVULA_X
                col(x0, l * TAQUE[0], 10, 45, 103)
                a, d = asiento(c, sx, l), eje(l)
                mas(lambda p: dbarra(p, a + d * 30, a + d * (MUELLE + 1), 18, 2), 6)
            mas(lambda p: dcaja(p, (c, l * 24, 84), (5, 14, 34), 3), 6)              # brazo del pozo al apoyo
            mas(lambda p: dcaja(p, (c, l * 58, 99), (9.5, 24, 39), 3), 5)            # apoyo de leva
            mas(lambda p: dcaja(p, (c, l * 66, 120), (9.5, 26, 18), 3), 5)
    for c in CILINDROS:
        col(c, 0, 17.5, 30, ALTO + 5, 6)
        for sx in (-1, 1):
            for y0 in (-9, 9):
                col(c + sx * 21, y0, 4.5, 45, 92, 6)
        col(c + 26, 0, 6, 45, ALTO + 5, 4)
        mas(lambda p: dcaja(p, (c + 19, 0, 119), (6, 3, 18), 2), 4)
    mas(lambda p: dcaja(p, (0, 0, 52), (150, 22, 10), 3), 6)
    for x0 in GAPS + EXTREMOS:
        for y0 in (-TY, TY):
            col(x0, y0, 14, 0, 62)
    for x0 in GAPS:
        col(x0, 0, 13, 30, 70)
    for x0 in DRENAJES:
        col(x0, DRENAJE_Y + 2, 12.5, 0, 56)
    for l in (-1, 1):  # nervio de la galería de los apoyos
        mas(lambda p: dbarra(p, (-181, l * GALERIA_LEVA[l][0], GALERIA_LEVA[l][1]), (181, l * GALERIA_LEVA[l][0], GALERIA_LEVA[l][1]), 7 if l > 0 else 5.2, 2), 5)
    # cruce de aceite de lado a lado y subida desde el bloque
    mas(lambda p: dcaja(p, (CRUCE_X, -15, 68), (5.5, 52, 20), 3), 4)
    mas(lambda p: dbarra(p, (*SUBIDA, 0), (CRUCE_X, -60, GALERIA_Z), 6), 5)
    # apoyos de los extremos, por donde salen los árboles
    for sx in (-1, 1):
        for l in (-1, 1):
            mas(lambda p: dbarra(p, (sx * 166, l * LEVA_Y, ALTO), (sx * 210, l * LEVA_Y, ALTO), 24, 2), 6)
            mas(lambda p: dcaja(p, (sx * 179, l * LEVA_Y, 112), (10, 29, 26), 3), 6)
    # pozos de muelle y de tornillo ya vaciados en la fundición, con sus cantos redondos
    for c, sx, l in VALVULAS:
        a, d = asiento(c, sx, l), eje(l)
        m.menos(todo, lambda x, y, z: dbarra((x, y, z), a + d * (MUELLE + 3), a + d * 115, 14.8, 2), 4)
    for x0 in GAPS + EXTREMOS:
        for y0 in (-TY, TY):
            m.menos(todo, lambda x, y, z: dprisma(np.hypot(x - x0, y - y0) - 12.6, z, 61, 150, 2), 4)
    # chimenea rectangular del extremo de las orejas y sus dos subidas
    m.mas(((132, 176), (-28, 20), (56, ALTO + 6)), lambda x, y, z: dcaja((x, y, z), (153.5, -4, 100), (14.5, 20, 38), 4), 4)
    for y0 in OREJAS:
        mas(lambda p: dcaja(p, (181, y0, 30 if y0 < 0 else 12), (13, 15, 34 if y0 < 0 else 15), 5), 6)
    # carcasa de los conductos y sus bridas
    m.mas(todo, lambda x, y, z: np.maximum(dconductos((x, y, z), 5.5), np.maximum(y - 88, cara(y, z)[0])), 6)
    for c in CILINDROS:
        def brida(p):
            u, v = cara(p[1], p[2])
            d = suave(np.hypot(np.maximum(np.abs(p[0] - c) - 11, 0), v) - 21, np.hypot(np.abs(p[0] - c) - 38, v - 4) - 10, 14)
            return dprisma(suave(d, np.hypot(p[0] - c, v - 20.6) - 11, 6), u, -14, 3, 2)
        mas(brida, 5, ((c - 52, c + 52), (-110, -58), (12, 86)))
        mas(lambda p: dprisma(np.hypot(np.maximum(np.abs(p[0] - c) - 11, 0), p[2] - 30) - 19, p[1], 76, 90, 2), 5, ((c - 52, c + 52), (74, 106), (6, 56)))
    for x0, z0, r in ESPARRAGOS:
        mas(lambda p: dbarra(p, (x0, 45, z0 + 4), (x0, 90, z0), r + 5.5, 2), 6)
    for x0 in (137, 51.4, -53.5):  # orejas del lado de admisión
        mas(lambda p: dprisma(suave(np.hypot(p[0] - x0, p[1] + 80) - 9.5, np.maximum(np.abs(p[0] - x0) - 7, np.abs(p[1] + 68) - 12), 4), p[2], 12, 26, 2), 5)
    mas(lambda p: dbarra(p, (22, -50, 30), (22, -76, 14), 13, 2), 5)
    mas(lambda p: dprisma(np.hypot(p[0] - 179, p[1] - 75) - 9.5, p[2], -4, 16, 2), 5)  # orejas con pasador, junto a la junta
    mas(lambda p: dprisma(np.hypot(p[0] + 105, p[1] - 76) - 9.5, p[2], -4, 16, 2), 5)
    for y0, x0 in TAPA:
        s = np.sign(y0) if y0 else 0
        mas(lambda p: dbarra(p, (x0, y0 - s * 2, ALTO - 34), (x0, y0 - s * 2, ALTO + 6), 7.5, 2), 5)
    # caras de los extremos: boca de agua, nervios y machones
    for sx in (-1, 1):
        xf = tuple(sorted((sx * 158, sx * 194)))
        mas(lambda p: dprisma(suave(np.hypot(p[1] - BOCA[sx], p[2] - 49) - 22, np.hypot(p[1] - BOCA[sx], np.abs(p[2] - 49.5) - 29.5) - 9, 12), sx * p[0], 160, 190, 2), 5, (xf, Y, Z))
        for l, (y1, z1) in ((-1, (57, 20)), (1, (68, 12) if sx > 0 else (57, 20))):  # tirantes del apoyo a la cara de junta y tubo de la galería
            mas(lambda p: dbarra(p, (sx * 180, l * 76, 100), (sx * 180, l * y1, z1), 7), 6)
            mas(lambda p: dbarra(p, (sx * 181, l * 27, GALERIA_Z + 4), (sx * 181, l * 78, 96), 7), 6)
        if sx < 0:
            mas(lambda p: dbarra(p, (-160, 8, 71), (-186, 8, 71), 15, 2), 4)  # tapón del agujero de fundición
        for y0, z0 in EXTREMO[sx]:
            if abs(y0) > 90:
                mas(lambda p: dbarra(p, (sx * 179, y0, z0), (sx * 179, y0 * 0.8, z0), 7), 6)
            mas(lambda p: dbarra(p, (sx * 166, y0, z0), (sx * 190, y0, z0), 8.5, 2), 6)
        for y0 in (-30, 30)[:1 if sx > 0 else 2]:  # en el lado +x van las marcas
            mas(lambda p: dcaja(p, (sx * 183, y0, 60), (3, 3, 26), 2), 6)
    # poros cerrados entre redondeos: se rellenan
    hueco = label(m.campo > 0, connectivity=1)
    m.campo[(hueco > 0) & (hueco != hueco[0, 0, 0])] = -1
    return m


EXTREMO = {1: [(-57, 20), (68, 12), (-80, 98), (80, 98), (-27, GALERIA_Z), (27, GALERIA_Z), (-17, 117), (-101, 106), (69, 66)],  # y, z: machones de cada extremo
           -1: [(-57, 20), (57, 20), (-80, 98), (80, 98), (-27, GALERIA_Z), (27, GALERIA_Z), (-29, 105), (-101, 101), (101, 101), (46, 80), (72, 68), (-69, 72), (15, 14)]}
BOCA = {1: 0, -1: -10}  # y de la boca de agua


def marcas():
    """Letras de fundición del extremo: 2, 3-T y G en su círculo."""
    arco = lambda x, y, r, a, c: [(x + r * math.cos(math.radians(t)), y + r * math.sin(math.radians(t))) for t in np.linspace(a, c, 14)]
    trazos = [[(0, 14)] + arco(3, 15, 3, 150, -40) + [(0, 10), (6, 10)],
              arco(-13, 5, 2.4, 150, -90), arco(-13, 0.2, 2.6, 90, -150), [(-7, 2.5), (-3, 2.5)], [(-1, 7.4), (7, 7.4)], [(3, 7.4), (3, -2.4)],
              arco(3, -12, 6.5, 0, 360), arco(3, -12, 3.6, 40, 330) + [(6.2, -12), (3.5, -12)]]
    t = mf.CrossSection.batch_boolean([mf.CrossSection.batch_hull([mf.CrossSection.circle(0.7, 10).translate(q) for q in (a, c)])
                                       for t in trazos for a, c in zip(t, t[1:])], mf.OpType.Add)
    return mf.Manifold.extrude(t, 9).transform(np.array([[0, 0, 1, 175], [1, 0, 0, 44], [0, 1, 0, 58]], float))


def dagua(p):
    """Camisa de agua: llena la culata baja y rodea, con pared, todo lo que no debe tocar."""
    x, y, z = p
    lejos = [-dconductos(p, 5.0), z - 45]
    for c in CILINDROS:
        lejos += [-dcamara(p, c, 7), 16 - np.hypot(x - c, y) - np.maximum(0, 0 * z)]
    for c, sx, l in VALVULAS:
        a, d = asiento(c, sx, l), eje(l)
        lejos += [-dbarra(p, a, a + d * 9, LADOS[l][2] + 3.5, 1), -dbarra(p, a, a + d * 90, 10, 1),
                  -dbarra(p, a + d * (MUELLE - 1), a + d * 110, 20, 1)]
    lejos += [10.5 - np.hypot(x - x0, y - y0) for x0 in GAPS + EXTREMOS for y0 in (-TY, TY)]
    lejos += [r + 4.5 - np.hypot(x - x0, y - DRENAJE_Y) for x0, r in zip(DRENAJES, DRENAJE_R)]
    lejos += [-dbarra(p, (*SUBIDA, 0), (CRUCE_X, -60, GALERIA_Z), 7)]
    lejos += [-dcaja(p, (180, y0, 4), (13, 12, 86 if y0 < 0 else 20), 3) for y0 in OREJAS]
    lejos += [-dbarra(p, (x0, 45, z0 + 4), (x0, 92, z0), r + 4, 1) for x0, z0, r in ESPARRAGOS]
    f = dcaja(p, (0, 0, 28), (163, 58, 18), 4)
    for k in lejos:
        h = np.maximum(4 - np.abs(f - k), 0) / 4
        f = np.maximum(f, k) + h * h
    return f


def malla_de(paso, f, z1=ALTO + 8):
    m = molde(paso, z1)
    x, y, z = np.meshgrid(*m.ejes, indexing="ij", sparse=True)
    m.campo = np.asarray(np.broadcast_to(f((x, y, z)), m.campo.shape), np.float32)
    return m.malla()


# ---------- mecanizado ----------

def a_lo_largo(m, a, d):
    """Lleva una pieza de eje z a que su eje salga de `a` hacia `d` (contenido en el plano yz)."""
    return m.rotate((-math.degrees(math.atan2(d[1], d[2])), 0, 0)).translate(tuple(a))


def tubo(a, c, r):
    a, c = np.asarray(a, float), np.asarray(c, float)
    esfera = mf.Manifold.sphere(r, 20)
    return mf.Manifold.batch_hull([esfera.translate(tuple(a)), esfera.translate(tuple(c))])


def cortes(paso):
    caja = lambda a, c: mf.Manifold.cube(tuple(q - p for p, q in zip(a, c))).translate(a)
    q = {n: [] for n in ("planos", "seco", "gases", "agua", "agua_fundida", "aceite", "retorno")}
    q["planos"] += [caja((-260, -160, -40), (260, 160, 0)), caja((-260, -160, ALTO), (260, 160, 200)),
                    caja((-260, 88, -40), (260, 160, 72)), en_cara(caja((-260, -90, 0), (260, 34, 60)))]
    for sx in (-1, 1):
        q["planos"] += [hacia_x(cil(100, 40), sx).translate((sx * 188, 0, 60)).trim_by_plane((0, 0, 1), 2).trim_by_plane((0, 0, -1), -104)
                        - caja((150, 19, -5), (250, 66, 30)) - caja((150, -45, -5), (250, -8, 30))]  # las orejas sobresalen de la cara fresada
        for l in (-1, 1):
            q["planos"] += [caja((min(sx * 207, sx * 240), l * LEVA_Y - 30, 60), (max(sx * 207, sx * 240), l * LEVA_Y + 30, 180)),
                            hacia_x(cil(21, 30), sx).translate((sx * 193, l * LEVA_Y, ALTO))]
    for l in (-1, 1):
        q["planos"].append(hacia_x(cil(13.03, 400), 1).translate((-200, l * LEVA_Y, ALTO)))
    techo = mf.CrossSection([[(-34 - 60 / TA, -60), (34 + 60 / TA, -60), (0, 34 * TA)]]).offset(-CUMBRERA, mf.JoinType.Miter).offset(CUMBRERA, mf.JoinType.Round, quality=96)
    for c in CILINDROS:
        q["gases"].append(cil(43, 30, 43 - 30 * CONICIDAD, n=144) ^ hacia_x(mf.Manifold.extrude(techo, 100).rotate((0, 0, 90)), 1).translate((c - 50, 0, 0)).translate((-c, 0, 0)))
        q["gases"][-1] = q["gases"][-1].translate((c, 0, 0))
        q["seco"] += [rosca(14, 1.25, 22.6).rotate((180, 0, 0)).translate((c, 0, 13.9)), cil(11, 120).translate((c, 0, 36)), rosca(6, 1, 16).translate((c + 26, 0, ALTO))]
        q["seco"] += [cil(1.6, 14).translate((c + sx * 21, y0, 80)) for sx in (-1, 1) for y0 in (-9, 9)]
    q["gases"].append(malla_de(paso, dconductos, 76).trim_by_plane((0, 0, 1), 0.5))
    q["gases"] += [a_lo_largo(cil(6.5, 33), (c, *INYECTOR), (0, 1, -1)) for c in CILINDROS]      # paso del chorro de cada inyector
    for c, sx, l in VALVULAS:
        a, d = asiento(c, sx, l), eje(l)
        q["gases"].append(a_lo_largo(cil(LADOS[l][2] + 0.02, 7.5), a - d * 1.5, d))
        q["seco"] += [a_lo_largo(cil(6.05, 45), a + d * 20, d), a_lo_largo(cil(14.6, 46), a + d * MUELLE, d)]
        x0 = c + sx * VALVULA_X
        q["aceite"].append(cil(6.05, 40).translate((x0, l * TAQUE[0], 74)))
    for x0 in GAPS + EXTREMOS:
        for y0 in (-TY, TY):
            q["seco"] += [cil(6.6, 70).translate((x0, y0, -4)), cil(11, 17).translate((x0, y0, 59))]
    q["seco"] += [cil(8.5, 8).translate((x0, -TY, -0.5)) for x0 in EXTREMOS]
    for c in CILINDROS:
        q["planos"].append(caja((c - 6, 50, -1), (c + 1, 55, 2)))  # rebajes de la junta
    q["agua_fundida"] += [ranura(g, 15).translate((0, 0, -1)) for g in RANURAS]
    # pasos de agua de las esquinas: ranura junto a las ventanas y triángulo en el otro extremo
    for pts, r in (([(157.5, 18), (161.5, 26)], 2.8), ([(-156, 20), (-159, 28), (-153, 28.5)], 2)):
        q["agua_fundida"].append(mf.Manifold.extrude(mf.CrossSection.batch_hull([mf.CrossSection.circle(r, 24).translate(k) for k in pts]), 17).translate((0, 0, -1)))
    q["seco"].append(cil(3.5, 10).translate((173, -4, -1)))
    # solo la cavidad principal: fuera los rincones aislados bajo los conductos
    q["agua_fundida"].append(max(malla_de(paso, dagua, 60).decompose(), key=lambda t: t.volume()))
    q["agua"] += [cil(8, 30).translate((x0, 0, 41)) for x0 in GAPS] + [rosca(20, 1.5, 12).translate((x0, 0, 70)) for x0 in GAPS]
    q["planos"] += [cil(14, 90).translate((x0, 0, 70)) for x0 in GAPS]
    for sx in (-1, 1):
        q["agua"].append(hacia_x(cil(16, 40), sx).translate((sx * 155, BOCA[sx], 49)))
        q["seco"] += [hacia_x(rosca(8, 1.25, 10), sx).translate((sx * 188, BOCA[sx], z0)) for z0 in (20, 79)]
        q["seco"] += [hacia_x(rosca(8, 1.25, 11), sx).translate((sx * 188, y0, z0)) for y0, z0 in EXTREMO[sx] if z0 != GALERIA_Z]
        q["planos"] += [hacia_x(cil(9.5, 20), sx).translate((sx * 188, y0, z0)) for y0, z0 in EXTREMO[sx] if z0 > 94 or z0 < 24]
        q["aceite"] += [hacia_x(rosca(12, 1.25, 10), sx).translate((sx * 188, l * TAQUE[0], GALERIA_Z)) for l in (-1, 1)]
    # aceite: sube del bloque, cruza la culata, llena las dos galerías de taqués y, por el extremo +x, las dos de los apoyos de leva
    q["aceite"] += [tubo((*SUBIDA, -3), (CRUCE_X, -60, GALERIA_Z), 2), cil(2, 90).rotate((90, 0, 0)).translate((CRUCE_X, 28, GALERIA_Z))]
    for l in (-1, 1):
        q["aceite"].append(hacia_x(cil(3, 366), 1).translate((-183, l * TAQUE[0], GALERIA_Z)))
        yl, zl = l * GALERIA_LEVA[l][0], GALERIA_LEVA[l][1]
        # shortcut: el taladro acaba ciego dentro de la pieza; añadir su tapón si aparece una foto que lo enseñe
        q["aceite"] += [hacia_x(cil(3, 361), 1).translate((-180.5, yl, zl)), tubo((177.5, l * TAQUE[0], GALERIA_Z), (177.5, yl, zl), 2)]
        # sube al apoyo por debajo de la punta del tornillo de la tapa
        q["aceite"] += [tubo((x0, yl, zl), (x0, l * LEVA_Y, 97), 1.7) +
                        cil(1.7, 24).translate((x0, l * LEVA_Y, 96)) for x0 in CILINDROS + (-173.0, 173.0)]
        for x0 in APOYOS:
            d, h, largo = TORNILLO_TAPA[abs(x0) > 150]
            q["seco"] += [rosca(d, h, largo - 9).translate((x0, l * LEVA_Y + dy, ALTO)) for dy in (-20, 20)]
    q["retorno"] += [cil(r, 48).translate((x0, DRENAJE_Y, -4)) + mf.Manifold.batch_hull([cil(r, 1).translate((x0, DRENAJE_Y, 43)), cil(r, 1).translate((x0, 64, 57))]) + cil(r, 9).translate((x0, 64, 57))
                     for x0, r in zip(DRENAJES, DRENAJE_R)]   # arriba se abren hacia fuera para librar la cabeza del tornillo
    # ventana de admisión: sube y entra en la chimenea; la de escape es un conducto ciego corto hacia el último puerto (paso de EGR, según el usuario)
    ventana = lambda y0, h: mf.Manifold.extrude(mf.CrossSection.square((8, 11), True).offset(3.5, mf.JoinType.Round, 2, 24), h + 3).translate((181, y0, -3))
    codo = caja((175, -37, 50), (184, -28, 54))
    q["retorno"] += [mf.Manifold.batch_hull([ventana(-33, 4), codo]), mf.Manifold.batch_hull([codo, caja((154, -18, 69), (163, -8, 73))]),
                     caja((143, -20, 69), (164, 12, 140)), ventana(33, 8),
                     mf.Manifold.batch_hull([ventana(33, 5), caja((172, 33, 24), (179, 43, 30))])]
    corta = rosca(6, 1, 14)
    q["seco"] += [corta.translate((x0, y0 - np.sign(y0) * 2, ALTO)) for y0, x0 in TAPA]
    q["seco"] += [rosca(2 * r, 1.25, 12).rotate((-90, 0, 0)).translate((x0, 88, z0)) for x0, z0, r in ESPARRAGOS]
    q["seco"] += [en_cara(rosca(8, 1.25, 18).translate((c + sx * 38, 4, 0))) for c in CILINDROS for sx in (-1, 1)]
    q["seco"] += [cil(4.2, 40).translate((x0, -80, 5)) for x0 in (137, 51.4, -53.5)] + [cil(5, 12).translate((x0, y0, -1)) for x0, y0 in ((179, 75), (-105, 76))]
    return q


def comprobar_circuitos(q):
    """Agua, aceite y gases sin cruces, y pared entre ellos y con roscas y tornillos."""
    j = {n: mf.Manifold.batch_boolean(v, mf.OpType.Add) for n, v in q.items()}
    j["agua"] += j.pop("agua_fundida")
    grande = [t for t in j["agua"].decompose() if t.volume() > 200]
    assert len(grande) == 1, f"agua en {len(grande)} cavidades: {[(round(t.volume()), [round(v) for v in t.bounding_box()]) for t in grande]}"
    assert len(j["aceite"].decompose()) == 1, "el aceite no está conectado"
    malos = []
    for a, resto in (("agua", ("gases", "aceite", "retorno", "seco")), ("aceite", ("gases", "retorno", "seco")), ("gases", ("retorno",)), ("retorno", ("seco",))):
        for n in resto:
            for k in q[n]:
                g = j[a].min_gap(k, 3)
                if g < 1.5:
                    malos.append((a, n, round(g, 1), [round(v) for v in k.bounding_box()]))
    assert not malos, "paredes finas:\n" + "\n".join(map(str, malos))


def culata(paso):
    cuerpo = (fundir(paso).malla().simplify(0.06) + marcas()).as_original()
    q = cortes(paso)
    comprobar_circuitos(q)
    crudo = mf.Manifold.batch_boolean(q.pop("agua_fundida") + [q["gases"].pop(len(CILINDROS))], mf.OpType.Add).as_original()
    corte = mf.Manifold.batch_boolean(sum(q.values(), []), mf.OpType.Add).as_original()
    # oreja roscada que baja de la cara de junta, por delante del bloque
    oreja = (hacia_x(cil(8.5, 13.4), 1).translate((176.6, 2, 2)) - hacia_x(rosca(8, 1.25, 12), 1).translate((190, 2, 2))).as_original()
    mas, menos = machones_tirante()
    s = sorted((cuerpo - crudo - corte + oreja + mas.as_original() - menos.as_original()).decompose(), key=lambda t: -t.volume())
    suelto = [(round(t.volume()), [round(v) for v in t.bounding_box()]) for t in s[1:] if t.volume() > 1]
    assert not suelto, f"queda material suelto: {suelto[:6]}"
    return s[0], {cuerpo.original_id(), crudo.original_id()}


# ---------- distribución ----------

def muelle(r, hilo, alto, vueltas, n=20):
    pasos = int(vueltas * n)
    t = np.linspace(0, 1, pasos + 1)
    ang, k = t * vueltas * 2 * np.pi, 2 * np.pi * np.arange(8) / 8
    rad = r + hilo * np.cos(k)
    v = np.stack([np.cos(ang)[:, None] * rad, np.sin(ang)[:, None] * rad, hilo + (t * (alto - 2 * hilo))[:, None] + hilo * np.sin(k)], -1).reshape(-1, 3)
    c = []
    for i in range(pasos):
        for j in range(8):
            a, d, e, f = i * 8 + j, i * 8 + (j + 1) % 8, (i + 1) * 8 + j, (i + 1) * 8 + (j + 1) % 8
            c += [(a, e, d), (d, e, f)]
    c += [(0, j, j + 1) for j in range(1, 7)] + [(pasos * 8, pasos * 8 + j + 1, pasos * 8 + j) for j in range(1, 7)]
    m = mf.Manifold(mf.Mesh(v.astype(np.float32), np.array(c, np.uint32)))
    if m.volume() < 0:
        m = mf.Manifold(mf.Mesh(v.astype(np.float32), np.array(c, np.uint32)[:, ::-1]))
    assert m.status() == mf.Error.NoError and m.volume() > 0, m.status()
    return m


# pasador de cada árbol con el cilindro 1 arriba, en grados desde el eje del cilindro hacia +y: con las marcas de las poleas alineadas (11E-60): (salida, lado)
PASADOR = {(-1, 1): -97.49, (-1, -1): 0.01, (1, -1): 99.45, (1, 1): 1.95}
PUNTA = {-1: 212.0, 1: 252.0}              # del centro de la culata a la punta: las bancadas van escalonadas 40 mm y las cuatro poleas en el mismo plano (11E-6 y 11E-89)
MARCA_LEVA = {-1: ("J", "I"), 1: ("K", "E")}   # sin turbo desde 1993: letra del hexágono y letra de las tapas (11E-89)


# reglaje de fábrica sin turbo (manual, 11E-13): grados de cigüeñal desde el PMS de encendido en que abre y cierra cada válvula
REGLAJE = {-1: (360 - 16, 540 + 55), 1: (180 - 48, 360 + 15)}
ALZADA = {-1: 8.94, 1: 8.94}               # alzada de válvula: 0,352" desde 1992 (Stealth316, 2-headinfo); el balancín multiplica la de la leva
ALTO_LEVA, RODILLO = 34.91, 7.95           # altura de leva desde 1993 (manual) y radio del rodillo
GIRO = 40.0                                # posición del cigüeñal, en grados desde el PMS del cilindro 1


def alzada(l, a):
    """Milímetros que abre la válvula del lado `l` a `a` grados de cigüeñal tras el PMS de encendido de su cilindro."""
    abre, cierra = REGLAJE[l]
    t = ((a - abre) % 720) / (cierra - abre)
    # shortcut: polinomio 2-22-26-30 que da 208° a 0,050" (Stealth316); cambiar si aparece la curva grado a grado
    s = abs(2 * t - 1)
    return max(0.0, ALZADA[l] * (1 - 1.2767857 * s ** 2 + 2.4375 * s ** 22 - 3.4375 * s ** 26 + 1.2767857 * s ** 30) if t < 1 else 0.0)


def balancin(l, s, base):
    """(centro del rodillo, giro en radianes) del balancín con la válvula abierta `s` mm y una leva de radio `base`; y, z del lado `l`."""
    v = asiento(0, 1, l) + eje(l) * (LADOS[l][5] + 3.2)
    p, q, c = np.array([l * TAQUE[0], TAQUE[1] - 3]), v[1:], np.array([l * LEVA_Y, ALTO])
    d, r0 = eje(l)[1:], c - (base + RODILLO + 0.02) * eje(l)[1:]
    k = math.atan2(q[1] - p[1], q[0] - p[0]) - math.atan2(d[1], d[0])
    k = (k + math.pi) % (2 * math.pi) - math.pi
    a = math.copysign(math.acos(math.cos(k) - s / np.hypot(*(q - p))), k) - k
    w = r0 - p
    return p + (w[0] * math.cos(a) - w[1] * math.sin(a), w[0] * math.sin(a) + w[1] * math.cos(a)), a


def radio_base(l):
    """Radio del círculo base que, con la alzada de la válvula y el brazo del balancín, da la altura de leva del manual."""
    r = 14.0
    for _ in range(30):
        r += (ALTO_LEVA - r - np.hypot(*(balancin(l, ALZADA[l], r)[0] - (l * LEVA_Y, ALTO))) + RODILLO + 0.02) / 2
    return r


def perfil_leva(l, sentido):
    """Leva conjugada del balancín de rodillo, con la punta en +y. `sentido`: signo del giro del árbol en el plano yz."""
    r, c, (abre, cierra) = radio_base(l), np.array([l * LEVA_Y, ALTO]), REGLAJE[l]
    v = balancin(l, ALZADA[l], r)[0] - c
    alto = r + np.hypot(*v) - RODILLO - 0.02      # el de fábrica es ALTO_LEVA: así sale el radio base
    punta, paso = math.atan2(v[1], v[0]), []
    for t in range(-180, 180):                    # t: grados de árbol desde la alzada máxima
        v = balancin(l, alzada(l, (abre + cierra) / 2 + 2 * t), r)[0] - c
        a = math.atan2(v[1], v[0]) - punta - sentido * math.radians(t)
        paso.append((np.hypot(*v) * math.cos(a), np.hypot(*v) * math.sin(a)))
    leva = mf.CrossSection([paso[::sentido * (-1)]]).offset(-RODILLO - 0.02, mf.JoinType.Round, quality=64)
    y0, _, y1, _ = leva.bounds()
    assert abs(y1 - y0 - alto) < 0.15, f"leva de {y1 - y0:.2f} mm en vez de {alto:.2f}"
    return leva, punta


def cilindro(c, salida):
    """Número de cilindro de la cámara `c` de la culata cuyos árboles salen por `salida`."""
    return 2 * CILINDROS.index(-salida * c) + (1 if salida < 0 else 2)


def alma(l, salida):
    """Tramos en bruto del árbol, medidos en la foto: cinturas y hexágono junto a la primera leva. Los dos collarines van detrás en el árbol derecho y delante en el izquierdo (11E-89)."""
    collar = lambda u, h=1.6: [(r, u + d) for r, d in ((10.8, -h), (16.6, -h), (17, 0.4 - h), (17, h - 0.4), (16.6, h), (10.8, h))]
    onda = lambda u0, u1, r0, r1: [(r0 + (r1 - r0) * (1 - math.cos(math.pi * t)) / 2, u0 + (u1 - u0) * t) for t in np.linspace(0, 1, 9)]
    p = [(0, -195.85), (10.8, -195.85)] + collar(-194.55, 1.3) + collar(-163.8) if salida < 0 else [(0, -186), (10.8, -186)]
    p += onda(-159, -151, 10.8, 9.2) + onda(-149, -142, 9.2, 11)
    for u in (-54, 54):
        p += onda(u - 9, u - 1, 11, 9.2) + onda(u + 1, u + 9, 9.2, 11)
    p += onda(145, 151, 11, 9.3) + (onda(152, 167, 9.3, 12.6) + [(12.6, 186), (0, 186)] if salida < 0 else onda(152, 160, 9.3, 10.8) + collar(163.8) + collar(194.55, 1.3) + [(10.8, 195.85), (0, 195.85)])
    hexa = (mf.Manifold.extrude(mf.CrossSection.circle(12.9, 6), 12) ^ mf.Manifold.batch_hull([cil(12.6, 9), cil(10.9, 12)])).translate((0, 0, 134))
    m = mf.CrossSection([p]).revolve(72) + hexa - letras(MARCA_LEVA[l][0], 6, 2).rotate((90, 0, 0)).rotate((0, 0, 180)).translate((0, 10.77, 140))
    return hacia_x(m.rotate((0, 0, 90 * salida)), salida).as_original()


def distribucion(salida=-1, giro=None):
    """`giro`: posición del cigüeñal, GIRO si falta. `salida`: extremo (-1 o 1) por el que asoman los árboles hacia las poleas; el otro lleva tapas ciegas."""
    p = {n: [] for n in ("retenes", "valvulas", "asientos", "guias", "muelles", "platillos", "taques", "balancines", "arboles", "tapas_leva", "tornillos", "tornillos_culata", "esparragos", "tapones", "pasadores")}
    crudos, giro = set(), GIRO if giro is None else giro
    tras_pms = {c: giro - 120 * (cilindro(c, salida) - 1) for c in CILINDROS}    # enciende 1-2-3-4-5-6
    base = {l: radio_base(l) for l in (-1, 1)}
    for c, sx, l in VALVULAS:
        a, d = asiento(c, sx, l), eje(l)
        baja = alzada(l, tras_pms[c])
        _, rc, rs, rp, lg, lv = LADOS[l]
        pon = lambda m, s: a_lo_largo(m, a + d * s, d)
        margen = 1.0 if l < 0 else 1.5
        rv = 3.28 if l < 0 else 3.27
        hueco = cil(9, 1.6, n=48).translate((0, 0, -1)) if l < 0 else mf.Manifold.sphere(14, 96).translate((0, 0, -10.7))  # admisión: rebaje plano; escape: copa
        p["valvulas"].append(pon(cil(rc, margen, n=96) + cil(rc, 3.2, rc - 3.2, n=96).translate((0, 0, margen)) + cil(rc - 3.2, 9, rv).translate((0, 0, margen + 3.2)) + cil(rv, lv) - hueco, -baja))
        p["asientos"].append(pon(cil(rs, 5) - cil(max(rp, rc - 3.15), 20, n=96).translate((0, 0, -5)) - cil(rc + 1.05, 4.25, rc - 3.2, n=96).translate((0, 0, margen - 2.04)) - cil(rc + 1.05, 6).translate((0, 0, margen - 8.03)), 1))
        p["guias"].append(pon(cil(6.04, lg) - cil(3.31, lg + 2).translate((0, 0, -1)), 71 - lg))
        p["platillos"].append(pon(cil(14.2, 1.6) - cil(6.2, 3).translate((0, 0, -1)), MUELLE + 0.05))
        p["muelles"].append(pon(muelle(12.05, 1.9, 37.9 - baja, 6.5), MUELLE + 1.7))
        p["platillos"].append(pon(cil(9.2, 3.6) + cil(12.5, 1.6, 10.4).translate((0, 0, 3.5)) - cil(3.3, 9).translate((0, 0, -1)), MUELLE + 1.7 + 37.9 - 3.4 - baja))
        # balancín con rodillo: de la rótula del taqué a la punta de la válvula, con la leva encima del rodillo
        x0, punta = a[0], a + d * lv
        rod = balancin(l, 0, base[l])[0]
        ty, tz = l * TAQUE[0], TAQUE[1]
        disco = lambda y, z, r, x1, x2: hacia_x(cil(r, x2 - x1, n=24), 1).translate((x1, y, z))
        cuerpo = None
        for x1, x2 in ((x0 - 8, x0 - 5.4), (x0 + 5.4, x0 + 8)):
            for u, w in (((ty, tz + 2, 5), (rod[0], rod[1], 5)), ((rod[0], rod[1], 4.2), (punta[1] + d[1] * 3.6, punta[2] + d[2] * 3.6, 2.6))):
                k = mf.Manifold.batch_hull([disco(*u, x1, x2), disco(*w, x1, x2)])
                cuerpo = k if cuerpo is None else cuerpo + k
        cuerpo += disco(punta[1] + d[1] * 3.2, punta[2] + d[2] * 3.2, 3, x0 - 8, x0 + 8) + disco(ty, tz + 2, 5, x0 - 8, x0 + 8)
        cuerpo -= mf.Manifold.sphere(5.1, 24).translate((x0, ty, tz - 3))
        vira = lambda m: m.translate((0, -ty, 3 - tz)).rotate((math.degrees(balancin(l, baja, base[l])[1]), 0, 0)).translate((0, ty, tz - 3))
        p["balancines"] += [vira(cuerpo + disco(*rod, 2.6, x0 - 7, x0 + 7)), vira(disco(*rod, RODILLO, x0 - 5, x0 + 5) - disco(*rod, 2.7, x0 - 6, x0 + 6))]
        p["taques"].append((cil(5.95, 33).translate((x0, ty, 75)) + mf.Manifold.sphere(5, 24).translate((x0, ty, tz - 3)) + cil(4, 6).translate((x0, ty, 106))))
    for l in (-1, 1):
        fin = PUNTA[salida]
        arbol = hacia_x(cil(15, fin - 193.5), salida).translate((salida * 193.5, 0, 0)) + hacia_x(cil(12.95, 2), salida).translate((salida * 192, 0, 0)) + hacia_x(cil(12.95, 14), salida).translate((salida * 179, 0, 0))
        for x0 in APOYOS:
            arbol += hacia_x(cil(12.95, 21 if abs(x0) < 150 else 24), 1).translate((x0 - (10.5 if abs(x0) < 150 else 12), 0, 0))
        plana, punta = perfil_leva(l, -salida)     # visto de frente el motor gira a derechas, y el árbol con él, a la mitad
        for c in CILINDROS:
            leva = plana.rotate(math.degrees(punta) - salida * (tras_pms[c] - sum(REGLAJE[l]) / 2) / 2)
            for sx in (-1, 1):
                # el plano xy del perfil pasa a ser el yz del motor
                canto = mf.Manifold.batch_boolean([mf.Manifold.extrude(leva.offset(-k, mf.JoinType.Round).simplify(0.01), 11.8 + 2 * k).translate((0, 0, 0.6 - k)) for k in (0.6, 0.3, 0)], mf.OpType.Add)      # sin envolvente convexa: el flanco es hueco
                arbol += canto.transform(np.array([[0, 0, 1, c + sx * VALVULA_X - 6.5], [1, 0, 0, 0], [0, 1, 0, 0]], float))
        arbol -= hacia_x(rosca(12, 1.25, 24), salida).translate((salida * fin, 0, 0)) + hacia_x(cil(9, 6), salida).translate((salida * (fin - 4), 0, 0))
        arbol += hacia_x(cil(2, 9.8), salida).translate((salida * (fin - 5.8), 0, 11.5)).rotate((-PASADOR[salida, l] - salida * giro / 2, 0, 0))
        bruto = alma(l, salida).rotate((-salida * giro / 2, 0, 0)).as_original()
        crudos.add(bruto.original_id())
        arbol = arbol.as_original() + bruto
        # 30 x 42 x 8, MD152603 (size.name)
        p["retenes"] += [hacia_x(cil(20.95, 8) - cil(15.1, 20).translate((0, 0, -5)), salida).translate((salida * 196, l * LEVA_Y, ALTO)),
                         hacia_x(cil(20.95, 7) - cil(15, 3).translate((0, 0, 5.8)), -salida).translate((-salida * 198, l * LEVA_Y, ALTO))]
        p["arboles"].append(arbol.translate((0, l * LEVA_Y, ALTO)))
        for x0 in APOYOS:
            fin = abs(x0) > 150
            w = 12 if fin else 9.5
            d, h, largo = TORNILLO_TAPA[fin]
            alto = 23.5 if fin else 19.5
            perfil = mf.CrossSection([[(-26.5, -3), (26.5, -3), (26.5, 11), (11.5, 11), (9.5, alto), (-9.5, alto), (-11.5, 11), (-26.5, 11)]])
            redondo = [(1 - math.sin(a), 1 - math.cos(a)) for a in np.linspace(0, math.pi / 2, 5)]     # cantos de fundición
            t = mf.Manifold.batch_boolean([mf.Manifold.extrude(perfil.offset(-d_, mf.JoinType.Miter), 2 * (w - h_)).translate((0, 0, h_)) for h_, d_ in redondo], mf.OpType.Add)
            t = t.transform(np.array([[0, 0, 1, -w], [1, 0, 0, 0], [0, 1, 0, 0]], float))
            if fin:
                t += hacia_x(cil(alto, 17), np.sign(x0)).translate((np.sign(x0) * 10, 0, 0))
            t = t.trim_by_plane((0, 0, 1), 0.05) - hacia_x(cil(13.03, 60), 1).translate((-30, 0, 0))
            if fin:
                t -= hacia_x(cil(21, 20), np.sign(x0)).translate((np.sign(x0) * 13, 0, 0))
            t -= mf.Manifold.batch_boolean([cil(9.6, 30).translate((0, dy, 11)) for dy in (-20, 20)] + [cil(d / 2 + 0.3, 60).translate((0, dy, -20)) for dy in (-20, 20)], mf.OpType.Add)
            numero = 1 + sorted(APOYOS, reverse=salida > 0).index(x0)      # la 1 es la de las poleas; solo la 2, la 3 y la 4 llevan flecha
            t += letras(MARCA_LEVA[l][1] + str(numero), 5, 1.3).rotate((0, 0, -90 * salida)).translate((-np.sign(x0) * 5 if fin else -salida * 4, 0, alto - 0.5))
            if not fin:
                t += cil(3.4, 1.5, 2.8, n=3).rotate((0, 0, 90 - 90 * salida)).translate((salida * 4.5, 0, alto - 0.5))
            p["tapas_leva"].append(t.translate((x0, l * LEVA_Y, ALTO)))
            for dy in (-20, 20):
                k = mf.Manifold.extrude(mf.CrossSection.circle(7 if fin else 5.7, 6), 6).translate((0, 0, 1.6)) + cil(8.8 if fin else 7.2, 1.7) + \
                    cil(d / 2 - 0.1 - 0.54 * h, 15.2).translate((0, 0, -15.1)) + perno(d, h, largo - 9, 11.05 - largo).translate((0, 0, -11.05))
                k -= letras("7", 6.5 if fin else 5.5, 2).rotate((0, 0, 37 * x0 + 50 * dy)).translate((0, 0, 7.1))   # clase 7, legible en las fotos
                p["tornillos"].append(k.translate((x0, l * LEVA_Y + dy, ALTO + 11.05)))
    hexa = mf.Manifold.extrude(mf.CrossSection.circle(5.8, 6), 20)
    for x0 in GAPS + EXTREMOS:
        for y0 in (-TY, TY):
            p["tornillos_culata"].append(((cil(9, 12) - hexa.translate((0, 0, 5))).translate((0, 0, 3)) + cil(10.7, 3) + cil(5.1, 65).translate((0, 0, -64)) + perno(12, 1.25, 55, 59.05 - 98.95).translate((0, 0, -59.05))).translate((x0, y0, 59.05)))
    for x0, z0, r in ESPARRAGOS:
        p["esparragos"].append(cil(r - 0.75, 41).rotate((-90, 0, 0)).translate((x0, 77, z0)) +
                               perno(2 * r + 0.3, 1.25, 26, -22, -1).rotate((90, 0, 0)).translate((x0, 95.5, z0)))
    for x0 in GAPS:
        p["tapones"].append((cil(13, 2.6) + cil(9, 10).translate((0, 0, -9.5)) - hexa.translate((0, 0, -5))).translate((x0, 0, 70.05)))
    for x0, y0 in ((179, 75), (-105, 76)):
        p["pasadores"].append(cil(4.95, 15).translate((x0, y0, -5)))
    return {n: (mf.Manifold.batch_boolean(v, mf.OpType.Add), crudos if n == "arboles" else set()) for n, v in p.items()}


def junta():
    """Junta de culata y sus aros de fuego, con la cara de abajo en z = -JUNTA; contorno y pasos de la foto de la junta."""
    d = lambda x, y, r: mf.CrossSection.circle(r, 48).translate((x, y))
    casco = mf.CrossSection.batch_hull
    borde = [(-168, 60), (-163, 67), (168, 67), (181, 63), (188, 52), (188, 12), (175, 12), (175, -8), (188, -8), (188, -36), (182, -43), (168, -52), (158, -56), (108, -61), (72, -57), (54, -54), (36, -57), (20, -61), (-20, -61),
             (-40, -58), (-52, -62), (-64, -62), (-74, -57), (-108, -61), (-148, -57), (-164, -54), (-169.5, -48), (-169.5, -38), (-167, -30), (-167, 0)]
    hueco = [d(x, 0, 49.0) for x in CILINDROS] + [d(x, y, 8.6 if x in EXTREMOS and y < 0 else 6.8) for x in GAPS + EXTREMOS for y in (-TY, TY)]
    hueco += [d(x, y, 6.0) for x in GAPS for y in (-23, 23)]
    # agua: agujeros más chicos que las ranuras del bloque, que son los que reparten el caudal
    hueco += [d(x, y, r) for x, y, r in ((-86.5, 51.5, 4.4), (-32.5, 46.5, 4.4), (21, 51.5, 4.4), (75, 46.5, 4.4), (-131.5, -51, 3), (-76, -50, 3.6), (-13, -53, 3.6), (15.5, -53, 3.6), (75, -50, 3.6), (131, -51.5, 3))]
    hueco += [casco([d(-140, 45.5, 4), d(-130, 49, 4)]), casco([d(119, 53, 4), d(129, 50.5, 4)]), casco([d(158, 18, 2.5), d(161, 26, 2.5)]), casco([d(-159, 27, 3), d(-155, 27, 3), d(-156, 23, 2.5)])]
    # aceite: retornos en trapecio junto a cada tornillo y la subida, que rodea el suyo
    hueco += [casco([d(x + a, y, 2) for a, y in ((-4, 61), (17, 61), (17, 55.5), (3, 51), (-3.5, 54))]) for x in DRENAJES[:2]] + [casco([d(x, y, 2) for x, y in ((143, 61), (163, 61), (163, 56.5), (148, 53))])]
    hueco += [casco([d(-54, -TY, 8.5), d(*SUBIDA, 4)])]
    hueco += [mf.CrossSection.square((9, 20), True).offset(2).translate((178, 33)), casco([d(173, -25, 3), d(180, -27, 3), d(180, -35, 3), d(171, -36, 3)])]
    cuerpo = mf.Manifold.extrude(mf.CrossSection([borde[::-1]]).offset(-3).offset(3, mf.JoinType.Round) - mf.CrossSection.batch_boolean(hueco, mf.OpType.Add), JUNTA)
    aros = [mf.Manifold.extrude(d(x, 0, 48.98) - d(x, 0, 45.9), JUNTA) for x in CILINDROS]
    assert len(cuerpo.decompose()) == 1, "la junta queda en varios trozos"
    return {"junta": (cuerpo.translate((0, 0, -JUNTA)), set()), "aros_junta": (mf.Manifold.batch_boolean(aros, mf.OpType.Add).translate((0, 0, -JUNTA)), set())}


def comprobar_junta():
    """Todo paso de la cara de junta queda abierto: la junta no tapa agua, aceite, tornillos ni cilindros, ni en el bloque ni en la culata."""
    t = np.vstack([matriz(-1), [0, 0, 0, 1]])
    abajo = {n: [k.transform(np.linalg.inv(t)[:3]).slice(CULATA - 1.5) for k in v] for n, v in b.cortes_bancada(-1).items() if n != "planos"}
    arriba = {n: [k.slice(1.0) for k in v] for n, v in cortes(2.0).items() if n not in ("planos", "gases")}
    j = mf.Manifold.batch_boolean([m for m, _ in junta().values()], mf.OpType.Add).slice(-JUNTA / 2)
    for donde, q in (("bloque", abajo), ("culata", arriba)):
        for n, v in q.items():
            for k in v:
                for trozo in k.decompose() if k.area() > 5 else ():
                    x1, y1, x2, y2 = trozo.bounds()
                    ciego = n == "seco" and x1 > 165 and -10 < y1 < 0        # el taladro ciego de la cara de la culata no pasa a la junta
                    if x1 > -166 and x2 < 187 and -60 < y1 and y2 < 66 and not ciego:
                        assert (trozo - j).area() > min(18, 0.6 * trozo.area()), f"la junta tapa {n} del {donde} en {[round(p) for p in trozo.bounds()]}"


def piezas(paso=1.3, salida=-1):
    comprobar_junta()
    p = {"culata": culata(paso), **distribucion(salida), **junta()}
    malos = [(n, round((p["culata"][0] ^ m).volume())) for n, (m, _) in p.items() if n != "culata" and (p["culata"][0] ^ m).volume() > 30]
    sueltas = list(p)[1:]
    malos += [(a, c, round((p[a][0] ^ p[c][0]).volume())) for i, a in enumerate(sueltas) for c in sueltas[i + 1:] if (p[a][0] ^ p[c][0]).volume() > 30]
    assert not malos, f"piezas que se meten unas en otras (mm3): {malos}"
    return p


VISTAS = {"marcas": (1.0, 0.15, 0.25), "arriba": (-0.62, -0.02, 1.0), "extremo": (-1.0, -0.12, 0.22), "poleas": (-1.0, 0.75, 0.6), "escape": (-0.45, 1.0, 0.3), "admision": (0.5, -1.0, 0.35),
          "abajo": (-0.25, 0.0, 1.0), "circuitos": (-0.7, -0.75, 0.55), "sola": (-0.62, -0.5, 1.0)}
ACERO, NEGRO, OSCURO, LATON = ("acero", "#c4c2bc", 0.28), ("acero", "#3a3632", 0.45), ("acero", "#6d6257", 0.42), ("laton", "#a5946a", 0.45)
MATERIAL = {"junta": ("mate", "#1d1e20", 0.5), "aros_junta": ACERO, "retenes": ("goma", "#17171a", 0.6), "valvulas": ("acero", "#a19c94", 0.35), "asientos": ACERO, "guias": LATON, "muelles": NEGRO, "platillos": NEGRO, "taques": ACERO, "balancines": OSCURO,
            "arboles": ACERO, "arboles*": ("mate", "#2e2b29", 0.5), "tapas_leva": ("acero", "#857d74", 0.55), "tornillos": NEGRO, "tornillos_culata": NEGRO, "esparragos": OSCURO, "tapones": LATON, "pasadores": ACERO}


def main(carpeta="salida/culata_6g72", muestras=128, paso=1.3, *vistas):
    carpeta, muestras = Path(carpeta), int(muestras)
    carpeta.mkdir(parents=True, exist_ok=True)
    partes = piezas(float(paso))
    for n, (m, _) in partes.items():
        print(n, m.num_tri(), "triángulos", round(m.volume() / 1000, 1), "cm3", [round(v) for v in m.bounding_box()])
        m = m.to_mesh()
        b.guardar_stl(carpeta / f"{n}.stl", m.vert_properties[:, :3], m.tri_verts)
    b.VISTAS.update(VISTAS)
    aluminio = dict(tono="#a9a9a6", mancha="#8f8d88", relieve=0.22, propio=MATERIAL)
    pedidas = vistas or tuple(VISTAS)
    for grupo in ([v for v in pedidas if v not in ("abajo", "sola", "circuitos")], *[[v] for v in ("abajo", "sola", "circuitos") if v in pedidas]):
        if muestras and grupo:
            q = b.rayos_x({"culata": partes["culata"]}, cortes(float(paso)), "culata") if grupo == ["circuitos"] else \
                b.escena({"culata": partes["culata"]} if grupo == ["sola"] else partes, **aluminio)
            b.renderizar(q, carpeta, muestras, grupo)


def montar(m, l):
    """De los ejes de la culata a los del motor, sobre la bancada `l`."""
    t = np.array(matriz(l), float)
    t[:, 3] += t[:, 2] * (CULATA + JUNTA)
    return m.transform(t)


def motor(carpeta="salida/culata_6g72", muestras=64, paso=1.3):
    """Las dos culatas sobre el bloque: la misma fundición, con los árboles saliendo hacia la distribución (-x) en ambas."""
    partes = b.piezas(float(paso))
    hierro, propio = partes["bloque"][0], {n: ("mate", "#4a4541", 0.6) for n in ("bloque", "bancada", "soporte_sensor")}
    for l in (-1, 1):
        for n, (m, crudos) in piezas(float(paso), -l).items():
            m = montar(m, l)
            assert (m ^ hierro).volume() < 60, f"{n} choca con el bloque"
            partes[f"{n}_{l}"] = (m, crudos)
            propio.update({f"{n}_{l}{k}": MATERIAL[n + k] for k in ("", "*") if n + k in MATERIAL})
    b.VISTAS.update(motor=(-1.0, -0.8, 0.6))
    b.renderizar(b.escena(partes, tono="#a9a9a6", mancha="#8f8d88", relieve=0.22, propio=propio), carpeta, int(muestras), ["motor"])


if __name__ == "__main__" and "motor" in sys.argv[4:]:
    motor(*sys.argv[1:4])
elif __name__ == "__main__":
    main(*sys.argv[1:])
