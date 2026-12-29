"""Piezas atornilladas del Mitsubishi 3000GT SL 1994: aletas delanteras, puertas, capó y portón, montadas sobre `chasis_3000gt`.

Son las piezas 50 a 54 de la lámina 1-4 del «1991 Stealth Body Repair Manual». Mismos ejes y mm que el chasis. Contornos y juntas:
medidos en fotos de perfil, de frente y de atrás con la cámara calibrada (±10 mm). Puerta por dentro: lámina 3-80. Reparto de nervios de capó
y portón: láminas 42-18 y 42-20 del manual de servicio, sin cotas. Estimado: profundidades, anchos de la puerta a media altura y herrajes.

    ~/.venv3d/bin/python carroceria_3000gt.py SALIDA
"""
import sys
from pathlib import Path

import bpy  # noqa: F401  antes que mathutils
import numpy as np
from mathutils.bvhtree import BVHTree

import chasis_3000gt as c
from chasis_3000gt import I, S, ambos, circ, panel, perfil, rr, sim

c.GROSOR |= {"Capó": .8, "Puerta exterior": .8, "Puerta interior": .8, "Puerta, dobladillo": .7, "Portón": .8, "Aleta delantera": .8, "Bisagra": 4}
HK = [0, 12, 30, 55, 85, 120, 160, 210, 260, 330, 430, 575]          # alturas por debajo del canto de arriba
CAE = [71.8, 62.5, 49.1, 33.3, 20.9, 13.1, 5.8, .2, 0, 4, 16, 39]    # lo que se mete la aleta a esa altura (silueta de frente)


def lomo(x):
    """Alto del canto de la aleta delantera, de la foto de perfil."""
    return S(x, [-824, -757, -636, -515, -394, -272, -150, -28, 94, 216, 314], [626, 644, 672, 698, 721, 739, 749, 753, 756, 757, 753])


def junta_capo(x):
    """Media distancia entre las juntas del capó con las aletas, de la foto de frente."""
    return S(x, [-824, -750, -650, -560, -470, -380, 0, 280], [764, 780, 791, 799, 800, 797, 778, 745])


def ancho(x):
    return S(x, [-815, -700, -600, -300, 60, 270], [892, 914, 920, 920, 905, 884])


def suave(t):
    t = np.clip(t, 0, 1)
    return t * t * (3 - 2 * t)


# ---------- aleta delantera ----------
HF = np.linspace(0, 575, 116)
VF = 22 + np.r_[0, np.cumsum(np.hypot(np.diff(HF), np.diff(S(HF, HK, CAE))))]


def aletas_delanteras():
    marco = lambda x: S(x, [-840, -740, -640, -540, -440, -340, -240, -40, 160], [585, 611, 638, 656, 670, 678, 683, 688, 691]) + 3.5

    def f(x, v):
        g, T = junta_capo(x), lomo(x)
        h = np.interp(v, VF, HF)
        y, z = ancho(x) - S(h, HK, CAE), T - h
        t = np.clip(v / 22, 0, 1)               # plano de arriba, desde la junta del capó
        y, z = np.where(v < 22, g + (ancho(x) - CAE[0] - g) * t, y), np.where(v < 22, T - 2.5 * (1 - t) ** 2, z)
        a, b = np.clip(-v / 30, 0, 1), np.clip((-v - 30) / 30, 0, 1)   # pared que baja y pestaña atornillada al marco superior
        zm = marco(x)
        return np.c_[np.asarray(x, float), np.where(v < 0, g - 3 * a - (g - 3 - 737) * b, y), np.where(v < 0, T - 2.5 - (T - 2.5 - zm) * a, z)]
    de = lambda x, z: (x, float(np.interp(lomo(x) - z, HF, VF)))
    arco = [(-640, 414), (-599, 469), (-528, 533), (-444, 588), (-361, 617), (-277, 627), (-180, 622), (-96, 601), (-23, 559), (44, 493), (93, 433), (124, 350), (140, 260), (146, 205)]
    xa = np.linspace(-640, 146, 40)
    arco = [de(x, float(S(x, *zip(*arco)))) for x in xa]
    atras = [de(x, z) for x, z in _curva([(312, 205), (302, 259), (285, 344), (266, 429), (259, 470), (260, 503), (264, 564), (272, 624), (284, 685), (300, 722)])] + [(298, 20), (284, 11)]
    delante = [de(-814, 600), de(-812, 520), de(-811, 416), de(-725, 414)]
    pest = [(120, 0), (120, -60), (-796, -60), (-796, 0)]
    cont = [(272, 0)] + pest + [(-814, 0)] + delante + arco + atras[:]
    tornillos = [circ(x, -48, 5.5) for x in (-740, -520, -300, -90, 80)]
    panel("Aleta delantera", cont, f, espejo=True, grupo="exterior", paso=38, agujeros=tornillos,
          lineas=[[(x, v) for x in np.linspace(-794 if v <= 0 else -808, 118 if v <= 0 else 290, 24)] for v in (-30, 0, 8, 22, 40, 62)])
    # labio del paso de rueda: la chapa vuelve hacia dentro, como en la sección A-A de la 42-24
    labio = []
    for k, (x, v) in enumerate(arco):
        p = f(np.array([x]), np.array([v]))[0]
        a, b = arco[max(k - 1, 0)], arco[min(k + 1, len(arco) - 1)]
        d = f(np.array([b[0]]), np.array([b[1]]))[0] - f(np.array([a[0]]), np.array([a[1]]))[0]
        n = np.array([d[2], 0, -d[0]]) / np.hypot(d[0], d[2])
        n *= np.sign(n @ (np.array([-270, 0, 250]) - p * (1, 0, 1))) or 1
        labio.append([p, p + n * 2 - (0, 5, 0), p + n * 1 - (0, 24, 0), p - n * 7 - (0, 27, 0)])
    perfil("Aleta delantera, labio del paso de rueda", labio, r=3, espejo=True, grupo="exterior", paso=40, agujeros=[circ(d, 20, 3.2) for d in (90, 330, 610, 900, 1080)])
    # soporte del frente de la aleta (pieza 4 de la 42-24) y soportes de abajo y de la junta
    p = lambda x, z: f(np.array([x]), np.array([de(x, z)[1]]))[0]
    q = [p(-790, z) - (0, 3, 0) for z in (590, 520, 450, 424)]
    perfil("Soporte de la aleta, delante", [[a + (18, 0, 0), a, a + (2, -34, 0), a + (22, -38, 0)] for a in q], r=4, espejo=True, grupo="refuerzo", paso=30, agujeros=[circ(d, 36, 4.5) for d in (40, 130)])
    panel("Soporte de la aleta, abajo", rr(224, 226, 90, 44, 10)(), lambda x, z: np.c_[x, [p(a, max(b, 206))[1] - 3 - 26 * float(suave((222 - b) / 14)) for a, b in zip(x, z)], z], espejo=True, grupo="refuerzo", paso=15,
          agujeros=[circ(200, 213, 4.5), circ(248, 213, 4.5)])
    return f


# ---------- puerta ----------
def canto(x):
    return S(x, [259, 339, 461, 707, 954, 1325, 1611, 1640], [755, 758, 761, 761, 767, 777, 787, 789])


def piel_puerta():
    """Superficie exterior de la puerta, como función (x, z): sale de la aleta delantera y acaba en la trasera."""
    fa, *_ = c.FORMAS["Aleta trasera der."]
    v = np.linspace(14, 700, 300)
    Q = fa(0 * v, v)
    Q = Q[: Q[:, 2].argmax() + 1]
    h = np.linspace(0, 600, 61)
    M = np.array([884 - S(h, HK, CAE), S(h, HK, [800, 806, 815, 826, 836, 844, 850, 853, 854, 852, 848, 840]), np.interp(789 - h, Q[:, 2], Q[:, 1])])

    def y(x, z):
        x, d = np.asarray(x, float), np.clip(canto(x) - z, 0, 599.9)
        i = np.minimum((d / 10).astype(int), 59)
        w = d / 10 - i
        t = np.clip((x - 270) / 680, 0, 2)
        a, b = suave(t), suave((x - 950) / 690)
        col = lambda j: np.where(x < 950, M[0, j] * (1 - a) + M[1, j] * a, M[1, j] * (1 - b) + M[2, j] * b)
        s = col(i) * (1 - w) + col(i + 1) * w
        return s - 3 * suave((431 - z) / 5)                    # escalón donde empieza el faldón lateral
    return y


def _curva(p, n=22):
    """Los puntos medidos, unidos por una curva x(z) suave."""
    p = np.array(p, float)
    z = np.linspace(p[0, 1], p[-1, 1], n)
    k = np.argsort(p[:, 1])
    return [(float(S(q, p[k, 1], p[k, 0])), float(q)) for q in z]


BORDE_PUERTA = [(270, 429), (262, 470), (264, 503), (268, 564), (276, 624), (288, 685), (306, 728), (330, 754)], \
               [(1605, 783), (1624, 739), (1633, 678), (1627, 617), (1610, 543), (1590, 470), (1574, 433), (1534, 311), (1526, 280), (1492, 206), (1476, 192), (1462, 186)]
VANO = np.array([(400, 720), (398, 507), (432, 330), (471, 268), (1291, 257), (1400, 330), (1478, 480), (1524, 640), (1535, 830), (398, 830)], float)


def dobladillo(nombre, cont, f, abajo, ancho=11, **k):
    """Borde de la chapa de fuera doblado sobre la de dentro (3-81): dos hojas juntas y el canto redondo. `abajo`: hacia dónde se dobla."""
    p = c._densa(np.r_[cont, cont[:1]], 32)[:-1]
    d = np.roll(p, -1, 0) - np.roll(p, 1, 0)
    n = np.c_[-d[:, 1], d[:, 0]] / np.linalg.norm(d, axis=1)[:, None]
    n *= 1 if c.dentro((p + n)[:1], cont)[0] else -1
    F = lambda q: f(q[:, 0], q[:, 1])
    N = np.cross(F(p + (.5, 0)) - F(p - (.5, 0)), F(p + (0, .5)) - F(p - (0, .5)))
    N /= np.linalg.norm(N, axis=1)[:, None]
    N *= np.sign(N @ np.asarray(abajo, float))[:, None]
    a, b = F(p + n * .4), F(p + n * ancho)
    s = [[u + w * .5, u + w * 1.5 + (u - v) / np.linalg.norm(u - v) * .8, u + w * 3.5, v + w * 3.5] for u, v, w in zip(a, b, N)]
    perfil(nombre, s + s[:1], r=.01, suave=False, paso=60, **k)


def tubo(nombre, a, b, r, **k):
    a, b = np.asarray(a, float), np.asarray(b, float)
    d = (b - a) / np.linalg.norm(b - a)
    u = np.cross(d, (0, 0, 1) if abs(d[2]) < .9 else (1, 0, 0))
    u /= np.linalg.norm(u)
    w = np.cross(d, u)
    t = np.linspace(0, 2 * np.pi, 17)[:-1]
    perfil(nombre, [[p + r * (np.cos(q) * u + np.sin(q) * w) for q in t] for p in (a, b)], r=.01, cerrada=True, suave=False, paso=400, **k)


def puertas():
    y = piel_puerta()
    f = lambda x, z: np.c_[x, y(x, z), z]
    del_, tras = map(_curva, BORDE_PUERTA)
    arriba = [(x, float(canto(x)) - 3) for x in np.linspace(360, 1580, 26)]
    abajo = [(x, float(I(x, [320, 954, 1445], [199, 191, 185]))) for x in np.linspace(1420, 350, 22)]
    cont = np.array(del_ + arriba + tras + abajo + [(326, 206), (311, 259), (292, 344)], float)
    panel("Puerta exterior", cont, f, espejo=True, grupo="exterior", paso=42, agujeros=[rr(1512, 599, 162, 70, 26)],
          lineas=[[(x, z) for x in np.linspace(280, 1566, 32)] for z in (426, 431)] + [[(x, float(canto(x)) - h) for x in np.linspace(330, 1590, 32)] for h in (12, 30, 55, 85)])
    dobladillo("Puerta, dobladillo", cont, f, (0, -1, 0), espejo=True, grupo="exterior")
    # borde embutido del hueco de la manija
    perfil("Puerta, borde del hueco de la manija", [np.c_[q[:, 0], y(q[:, 0], q[:, 1]) - h, q[:, 1]] for k, h in ((-.5, .9), (1, 2.5), (2, 5), (5, 6)) for q in [_encoge(rr(1512, 599, 162, 70, 26)(), k)]],
           r=.01, cerrada=True, suave=False, espejo=True, grupo="exterior", paso=40)
    # chapa interior: pestaña junto al borde, marco por fuera del vano y cajón que entra en él
    vano = np.r_[VANO, VANO[:1]]
    cc = np.r_[cont, cont[:1]]

    def fi(x, z):
        p = np.c_[x, z]
        borde = c._dist(p, cc)
        den = np.where(c.dentro(p, VANO), c._dist(p, vano), 0)
        fuera = y(x, z) - 1.9
        marco = np.maximum(c.y_cara(np.clip(z, 40, 1110)) + 13, fuera - 32)
        marco = np.minimum(marco, fuera - 9)
        s = fuera - (fuera - marco) * suave((borde - 17) / 21)
        return np.c_[x, s - (s - np.minimum(742 - .05 * (z - 260), s)) * suave((den - 12) / 26), z]
    dz = lambda px, pz: (262 + (px - 197) * 2.62, 762 - (pz - 802) * 2.62)     # del dibujo de la 3-80 a la puerta
    L = lambda pts: (lambda k=0: _encoge(np.array([dz(*q) for q in pts], float), k))
    ventanas = [L([(302, 864), (372, 862), (374, 886), (362, 895), (334, 895), (324, 886), (303, 885)]), L([(281, 918), (328, 916), (335, 945), (327, 972), (281, 974), (276, 945)]),
                L([(466, 878), (512, 874), (532, 865), (612, 864), (616, 886), (604, 923), (492, 925), (468, 906)])]
    redondos = [circ(*dz(302, 843), 13), circ(*dz(360, 911), 21), circ(*dz(652, 868), 15), circ(560, 300, 9), circ(900, 292, 9), circ(1240, 290, 9)]
    interior = _encoge(cont, 3)
    panel("Puerta interior", interior, fi, espejo=True, grupo="lateral", paso=30, agujeros=ventanas + redondos,
          nervios=[(rr(896, 412, 44, 146), 7), (rr(748, 372, 60, 60, 16), 6), (rr(1040, 380, 120, 34, 14, -28), 6), (rr(790, 668, 380, 24), -6), (rr(1240, 668, 300, 24), -6), (rr(1230, 322, 260, 20), 5), (rr(740, 322, 260, 20), 5)],
          lineas=[list(map(tuple, _encoge(np.r_[cont], k)[list(range(len(cont))) + [0]])) for k in (17, 27, 38)] + [list(map(tuple, _encoge(VANO, k)[list(range(10)) + [0]])) for k in (12, 25, 38)] + [[(x, z) for x in np.linspace(275, 1568, 30)] for z in (426, 431)])
    # refuerzos de la 4-10 del manual técnico: cintura por fuera y por dentro, espejo, bisagras, cerradura y barra
    perfil("Puerta, refuerzo exterior de la cintura", [[(x, float(y(x, T - a)) - b, T - a) for a, b in ((18, 6), (24, 6), (30, 20), (50, 20), (56, 6), (68, 5))] for x in np.linspace(520, 1500, 11) for T in [float(canto(x))]], r=4, espejo=True, grupo="refuerzo", paso=70,
           agujeros=[circ(90 + 165 * i, 42, 8) for i in range(6)])
    perfil("Puerta, refuerzo interior de la cintura", [[(x, 742 - .05 * (T - b - 260) + a, T - b) for a, b in ((3, 10), (3, 20), (14, 26), (14, 46), (3, 52), (3, 66))] for x in np.linspace(446, 1486, 9) for T in [float(canto(x))]], r=5, espejo=True, grupo="refuerzo", paso=70)
    panel("Puerta, refuerzo del espejo", [(338, 724), (338, 640), (420, 640), (500, 690), (500, 724)], lambda x, z: np.c_[x, y(x, z) - 3.2 - 3 * suave((z - 600) / 60), z], espejo=True, grupo="refuerzo", paso=25, agujeros=[circ(x, z, 5) for x, z in ((380, 700), (440, 704), (380, 665))])
    a, b = [(x, float(y(x, z)) - 40, z) for x, z in ((446, 420), (1462, 556))]
    tubo("Puerta, barra lateral", a, b, 16, espejo=True, grupo="estructura")
    for nom, (x, yy, z), s in (("delantero", a, 1), ("trasero", b, -1)):
        perfil(f"Puerta, soporte {nom} de la barra", [[(x + s * d, yy + q, z + s * d * .134 + w) for q, w in ((-20, -44), (-20, -23), (20, -20), (20, 20), (-20, 23), (-20, 44))] for d in (4, 50, 96)], r=5, espejo=True, grupo="refuerzo", paso=30, agujeros=[circ(d, 11, 4) for d in (14, 76)])
    for nom, x0, z in (("superior", 357, 585), ("inferior", 392, 300)):
        yb = float(c.y_cara(z))
        panel(f"Puerta, refuerzo de la bisagra {nom}", rr(x0, z, 78, 96, 14)(), lambda x, z: fi(x, z) + (0, 3.4, 0), espejo=True, grupo="refuerzo", paso=18, agujeros=[circ(x0 - 8, z + d, 5) for d in (24, -24)])
        # hoja del montante, hoja de la puerta y pasador
        perfil(f"Bisagra {nom}, hoja del montante", [[(238, yb + 4, z + d), (292, yb + 4, z + d)] for d in (-32, 32)], r=.01, suave=False, espejo=True, grupo="estructura", paso=20, agujeros=[circ(d, 26, 5) for d in (16, 48)])
        yi = lambda x, z: float(fi(np.array([x * 1.]), np.array([z * 1.]))[0, 1]) - 4.7
        perfil(f"Bisagra {nom}, hoja de la puerta", [[(303, yb + 13, z + d)] + [(x, yi(x, z + d), z + d) for x in (x0 - 30, x0 - 4, x0 + 22)] for d in (-34, -11, 11, 34)], r=6, suave=False, espejo=True, grupo="estructura", paso=20)
        tubo(f"Bisagra {nom}, pasador", (298, yb + 11, z - 40), (298, yb + 11, z + 40), 5, espejo=True, grupo="estructura")
    panel("Puerta, refuerzo de la cerradura", rr(1532, 566, 48, 108, 14)(), lambda x, z: fi(x, z) + (0, 3.4, 0), espejo=True, grupo="refuerzo", paso=16, agujeros=[circ(1532, 566, 12), circ(1518, 606, 4), circ(1546, 604, 4), circ(1532, 526, 4)])


def _encoge(p, k):
    """Contorno metido k mm hacia dentro, esquina a esquina."""
    if not k:
        return p
    a, b = p - np.roll(p, 1, 0), np.roll(p, -1, 0) - p
    na, nb = (np.c_[-v[:, 1], v[:, 0]] / np.maximum(np.linalg.norm(v, axis=1), 1e-9)[:, None] for v in (a, b))
    s = np.sign((p[:, 0] * np.roll(p[:, 1], -1) - np.roll(p[:, 0], -1) * p[:, 1]).sum())
    m = na + nb
    return p + s * k * m / np.maximum((m * m).sum(1) / 2, .5)[:, None]


# ---------- capó ----------
def z_capo(x, y):
    """Lomo central y dos resaltes con un valle a cada lado; por delante se alisa. De las siluetas de perfil y de frente."""
    g = S(x, [-1210, -1081, -953, -824, -695, -566, -436, -306, -176, -45, 27, 300], [517, 579, 638, 684, 721, 752, 771, 782, 783, 781, 773, 744])
    r = np.abs(y) / junta_capo(x)
    cae = lomo(x) - 2 - g
    e = S(r * 800, [0, 290, 425, 470, 513, 550, 592, 635, 707, 800], [0, -2, -9, -26, -36, -27, -21, -22, -35, -46]) / -46 * cae
    t = suave((np.asarray(x, float) + 750) / 450)
    return g + cae * r ** 2.2 * (1 - t) + e * t


def capo():
    atras = lambda y: 24 + 236 * (np.abs(y) / 745) ** 2.2
    faro = [(-810, 761), (-862, 726), (-910, 692), (-964, 623), (-1016, 555), (-1043, 511), (-1059, 491), (-1082, 470), (-1100, 454), (-1112, 438)]
    lado = [(x, float(junta_capo(x)) - 4) for x in np.linspace(236, -790, 26)]
    media = [(float(atras(y)), y) for y in (0, 100, 200, 300, 400, 500, 600, 680)] + lado + faro + [(-1118, 414), (-1122, 330), (-1121, 220), (-1120, 110), (-1120, 0)]
    cont = np.array(sim(media), float)
    cont = cont[np.linalg.norm(cont - np.roll(cont, 1, 0), axis=1) > .5]
    f = lambda x, y: np.c_[x, y, z_capo(x, y)]
    v = [[(x, s * r / 800 * float(junta_capo(x))) for x in np.linspace(-700, 0, 16)] for r in (425, 470, 513, 550, 592) for s in (1, -1)]
    panel("Capó exterior", cont, f, grupo="exterior", paso=48, lineas=v)
    dobladillo("Capó, dobladillo", cont, f, (0, 0, -1), grupo="exterior")
    cc = np.r_[cont, cont[:1]]
    # interior: marco, dos nervios largos que se abren hacia atrás y travesaños; lo demás, ventanas
    lados = lambda pts: (lambda k=0: _encoge(np.array(pts, float), k))
    medias = [lados([(-960, 330), (-930, 480), (-700, 560), (-640, 540), (-640, 350)]), lados([(-560, 350), (-560, 540), (-420, 580), (-240, 580), (-240, 350)]),
              lados([(-750, 640), (-690, 705), (-440, 715), (-440, 670)]), lados([(-370, 660), (-370, 715), (-60, 705), (-60, 645)]), lados([(-170, 350), (-170, 570), (-60, 570), (-60, 350)])]
    huecos = ambos(medias) + [lados([(-960, -230), (-960, 230), (-640, 250), (-640, -250)]), lados([(-560, -250), (-560, 250), (-240, 260), (-240, -260)]), lados([(-170, -260), (-170, 260), (-70, 260), (-70, -260)])]
    orillas = [q() for q in huecos]

    hondo = lambda x: I(x, [-140, -50], [24, 14])

    def fi(x, y):
        p = np.c_[x, y]
        d = np.min([c._dist(p, np.r_[o, o[:1]]) for o in orillas], axis=0)
        return np.c_[x, y, z_capo(x, y) - 1.8 - hondo(x) * suave((c._dist(p, cc) - 17) / 20) * (.5 + .5 * suave((d - 6) / 18))]
    panel("Capó interior", _encoge(cont, 3), fi, grupo="lateral", paso=34, agujeros=huecos + ambos([circ(-1040, 200, 9), circ(-1040, 390, 9), circ(-600, 640, 8), circ(-405, 640, 8), circ(-20, 560, 8)]),
          lineas=[[tuple(q) for q in np.r_[o, o[:1]]] for h in huecos for o in (_encoge(h(), -6), _encoge(h(), -24))] + [[tuple(q) for q in np.r_[o, o[:1]]] for o in (_encoge(cont, 17), _encoge(cont, 27), _encoge(cont, 37))] + v)
    # gancho del cerrojo, sobre el soporte del chasis
    x0, y0 = c.CERROJO[0][0] + 62, (c.CERROJO[0][1] + c.CERROJO[1][1]) / 2
    zt = float(z_capo(x0, y0)) - 28
    perfil("Capó, placa del gancho", [[(x0 + d, y0 + y, float(z_capo(x0 + d, y0 + y)) - 28.8 - h) for y, h in ((-60, 0), (-34, 0), (-28, 8), (28, 8), (34, 0), (60, 0))] for d in (-26, 26)], r=4, suave=False, grupo="refuerzo", paso=30, agujeros=[circ(26, d, 4) for d in (13, 114)])
    g = [(x0, y0 - 18, zt - 9), (x0, y0 - 18, zt - 34), (x0, y0 + 18, zt - 34), (x0, y0 + 18, zt - 9)]
    for k in range(3):
        tubo(f"Capó, gancho {k + 1}", g[k], g[k + 1], 5, grupo="estructura")
    # bisagras traseras y apoyos de los resortes de gas
    perfil("Bisagra del capó, hoja de arriba", [[(x, y, float(z_capo(x, y)) - float(hondo(x)) - 4.6) for y in (668, 712)] for x in (-80, 40)] , r=.01, suave=False, espejo=True, grupo="estructura", paso=30, agujeros=[circ(25, 22, 5), circ(95, 22, 5)])
    perfil("Bisagra del capó, brazo", [[(x, y, float(z_capo(x, y)) - h) for x, y in ((44, 700), (110, 712), (170, 722))] for h in (22, 42)], r=8, suave=False, espejo=True, grupo="estructura", paso=30)
    panel("Capó, apoyo del resorte de gas", rr(-330, 742, 70, 40, 8)(), lambda x, y: np.c_[x, y, z_capo(x, y) - 28.5], espejo=True, grupo="refuerzo", paso=15, agujeros=[circ(-330, 742, 5)])


# ---------- portón ----------
ORILLA = [1600, 1700, 1850, 2000, 2150, 2270, 2390, 2500, 2650, 2800, 2920, 3010]
Y_ORILLA = [549, 556, 566, 582, 602, 617, 616, 605, 598, 596, 586, 567]
Z_ORILLA = [1102, 1088, 1058, 1014, 957, 899, 846, 843, 837, 828, 803, 768]
Z_MEDIO = [1119, 1105, 1064, 1026, 981, 935, 868, 847, 837, 829, 804, 770]


def z_porton(x, y):
    a, b = S(x, ORILLA, Z_ORILLA), S(x, ORILLA, Z_MEDIO)
    z = b + (a - b) * (np.abs(y) / S(x, ORILLA, Y_ORILLA)) ** 2.4
    # escalones suaves detrás del cristal (lámina 1-4, pieza 51)
    for x0 in (2580, 2625, 2670):
        z = z - 3.5 * suave((np.asarray(x, float) - x0 + 40 * (np.abs(y) / 500) ** 2) / 6)
    return z + 10.5 * suave((np.asarray(x, float) - 2720) / 180)


def porton():
    comba = lambda y: -42 * (np.abs(y) / 700) ** 2
    y_o = lambda x: float(S(x, ORILLA, Y_ORILLA))
    delante = [(float(I(y, [0, 300, 500], [1674, 1668, 1650])), y) for y in (0, 100, 200, 300, 380, 440, 500)]
    media = delante + [(1645, 540)] + [(x, y_o(x) - 1) for x in np.linspace(1664, 2985, 34)] + [(float(3019 + comba(y)), y) for y in (560, 470, 380, 280, 180, 90, 0)]
    cont = np.array(sim(media), float)
    f = lambda x, y: np.c_[x, y, z_porton(x, y)]
    vid = [(1722, 0), (1716, 200), (1702, 380), (1690, 470)] + [(x, y_o(x) - 66) for x in np.linspace(1760, 2380, 14)] + [(2430, 530), (2462, 500), (2492, 400), (2512, 250), (2520, 0)]
    vidrio = np.array(sim(vid), float)
    hueco = lambda k=0: _encoge(vidrio, k)
    # el asiento del cristal queda 5 mm más bajo que la chapa
    vv = np.r_[vidrio, vidrio[:1]]
    fe = lambda x, y: f(x, y) - np.c_[0 * x, 0 * x, 6 * (1 - suave((c._dist(np.c_[x, y], vv) - 26) / 7))]
    escal = [[(x0 - 40 * (y / 500) ** 2 + d, y) for y in np.linspace(-540, 540, 25)] for x0 in (2580, 2625, 2670) for d in (0, 3, 6)]
    marco = lambda k: [tuple(q) for q in np.r_[_encoge(vidrio, k), _encoge(vidrio, k)[:1]]]
    panel("Portón exterior", cont, fe, grupo="exterior", paso=46, agujeros=[hueco], lineas=escal + [marco(-26), marco(-33)])
    dobladillo("Portón, dobladillo", cont, fe, (0, 0, -1), grupo="exterior")
    ys = np.linspace(-560, 560, 15)
    perfil("Portón, faldilla trasera", [[(3020 + comba(y), y, z), (3024 + comba(y), y, z - 5), (3024 + comba(y), y, 727), (3014 + comba(y) + 4, y, 722)] for y in ys for z in [float(z_porton(3019 + comba(y), y)) - 1]], r=3, grupo="exterior", paso=70)
    cc = np.r_[cont, cont[:1]]
    cajas = [rr(2690, 0, 150, 200, 30)] + ambos([rr(2690, 240, 150, 190, 30), rr(2690, 450, 150, 150, 30), rr(2890, 135, 90, 110, 24), rr(2890, 275, 90, 130, 24), rr(2880, 440, 80, 150, 20)])
    orillas = [q() for q in cajas]

    hondo = lambda x: I(x, [1680, 1740, 2380, 2520], [6, 12, 12, 14])

    def fi(x, y):
        p = np.c_[x, y]
        d = np.min([c._dist(p, np.r_[o, o[:1]]) for o in orillas], axis=0)
        borde, h = np.minimum(c._dist(p, cc), c._dist(p, vv) + 6), hondo(x)
        return fe(x, y) - np.c_[0 * x, 0 * x, 1.9 + h * suave((borde - 17) / I(x, [2380, 2520], [14, 60])) * (.5 + .5 * suave((d - 6) / 18))]
    panel("Portón interior", _encoge(cont, 3), fi, grupo="lateral", paso=34, agujeros=[lambda k=0: _encoge(vidrio, -3)] + cajas + ambos([circ(2560, 300, 9), circ(2790, 160, 9), circ(2790, 370, 9), circ(2790, 520, 7)]),
          lineas=[marco(-7), marco(-20), marco(-26), marco(-33)] + [[tuple(q) for q in np.r_[o, o[:1]]] for o in [_encoge(cont, k) for k in (17, 34, 54)] + [_encoge(h(), -k) for h in cajas for k in (6, 24)]])
    # bisagras interiores en el punto 14, apoyos del resorte de gas, topes y gancho
    x, y, z = c.PUNTOS_B[14][:3]
    perfil("Bisagra del portón, hoja", [[(a, b, float(z_porton(a, b)) - 14) for a in (1676, 1716)] for b in (y - 34, y + 34)], r=.01, suave=False, espejo=True, grupo="estructura", paso=20, agujeros=[circ(d, 20, 5) for d in (18, 50)])
    perfil("Bisagra del portón, base", [[(x - 22, b, z + 14), (x + 16, b, z + 11), (x + 34, b, z + 4)] for b in (y - 30, y + 30)], r=5, suave=False, espejo=True, grupo="estructura", paso=20, agujeros=[circ(30, 22, 6)])
    panel("Portón, apoyo del resorte de gas", rr(2450, 570, 60, 26, 8)(), lambda x, y: np.c_[x, y, z_porton(x, y) - 24.5], espejo=True, grupo="refuerzo", paso=15, agujeros=[circ(2450, 570, 5)])
    z0 = float(z_porton(2905, 0)) - 24
    panel("Portón, placa del gancho", rr(2905, 0, 50, 120, 10)(), lambda x, y: np.c_[x, y, z_porton(x, y) - 23.6], grupo="refuerzo", paso=20, agujeros=[circ(2905, 44, 4), circ(2905, -44, 4)])
    g = [(2905, -16, z0 - 1), (2905, -16, z0 - 31), (2905, 16, z0 - 31), (2905, 16, z0 - 1)]
    for k in range(3):
        tubo(f"Portón, gancho {k + 1}", g[k], g[k + 1], 5, grupo="estructura")


def todo():
    """Chasis más piezas atornilladas. Devuelve los nombres de las nuevas."""
    c.todo()
    antes = set(c.PIEZAS)
    aletas_delanteras()
    puertas()
    capo()
    porton()
    return [n for n in c.PIEZAS if n not in antes]


def cruces(nuevas):
    """Triángulos que se atraviesan entre piezas nuevas y el resto, por parejas."""
    T = {n: BVHTree.FromPolygons(V.tolist(), F.tolist()) for n, (V, F, _) in c.PIEZAS.items() if "soldadura" not in n}
    caja = {n: (V.min(0), V.max(0)) for n, (V, _, _) in c.PIEZAS.items()}
    r = {}
    for i, n in enumerate(nuevas):
        for m in T:
            if n.endswith("izq.") or (m in nuevas[:i + 1]) or (caja[n][0] > caja[m][1]).any() or (caja[m][0] > caja[n][1]).any():
                continue
            k = len(T[n].overlap(T[m]))
            if k:
                r[n, m] = k
    return r


def comprobar(nuevas):
    for n in nuevas:
        V, F, _ = c.PIEZAS[n]
        assert np.isfinite(V).all(), n
        a = np.sort(np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]), 1)
        _, k = np.unique(a, axis=0, return_counts=True)
        assert (k == 2).all(), f"malla abierta: {n}"
    V = np.concatenate([c.PIEZAS[n][0] for n in nuevas])
    ancho_total = np.ptp(V[:, 1])
    assert abs(ancho_total - 1840) <= 6, f"ancho {ancho_total:.0f}, el manual da 1840"
    # nada atraviesa el chasis, salvo lo que va soldado o atornillado a él
    malos = {k: v for k, v in cruces(nuevas).items() if k[1] not in nuevas and "Bisagra" not in k[0]}
    assert sum(malos.values()) <= 60, malos
    print(f"Piezas atornilladas {len(nuevas)} · ancho {ancho_total:.0f} mm (manual 1840) · triángulos {sum(len(c.PIEZAS[n][1]) for n in nuevas)}")


# lo que va soldado o engatillado entre sí viaja junto: 3D Builds admite 512 archivos por diseño y cada pieza ocupa dos
JUNTAS = {"Unión de la torre delantera der.": ["Unión de la torre delantera izq."], "Tirante lateral del frente der.": ["Tirante lateral del frente izq."], "Falda de la torre delantera der.": ["Falda de la torre delantera izq."], "Parche de la torre delantera der.": ["Parche de la torre delantera izq."], "Sellador del vano der.": ["Sellador del vano izq."], "Sellador: piso": ["Sellador: "],
          "Repisa del piloto trasero der.": ["Repisa del piloto trasero izq."], "Escuadra del pilar trasero der.": ["Escuadra del pilar trasero izq."], "Ménsula de la repisa trasera der.": ["Ménsula de la repisa trasera izq."], "Refuerzo de la torre trasera der.": ["Refuerzo de la torre trasera izq."],
          "Aleta delantera": ["Aleta delantera, labio del paso de rueda"], "Soporte de la aleta": ["Soporte de la aleta, delante", "Soporte de la aleta, abajo"],
          "Puerta exterior": ["Puerta, dobladillo", "Puerta, borde del hueco de la manija"], "Puerta, refuerzos": ["Puerta, refuerzo", "Puerta, soporte"],
          "Bisagra superior de la puerta": ["Bisagra superior, "], "Bisagra inferior de la puerta": ["Bisagra inferior, "],
          "Capó exterior": ["Capó, dobladillo"], "Capó, refuerzos": ["Capó, placa", "Capó, apoyo"], "Capó, gancho": ["Capó, gancho "], "Bisagra del capó": ["Bisagra del capó, "],
          "Portón exterior": ["Portón, dobladillo", "Portón, faldilla"], "Portón, refuerzos": ["Portón, placa", "Portón, apoyo"], "Portón, gancho": ["Portón, gancho "]}


def agrupa():
    """Une en `c.PIEZAS` las piezas de cada conjunto de JUNTAS; las de la puerta, la aleta y las bisagras, por lados."""
    for jefe, prefijos in JUNTAS.items():
        for lado in (" der.", " izq.") if jefe.startswith(("Aleta", "Soporte", "Puerta", "Bisagra")) else ("",):
            n = [k for k in c.PIEZAS if k == jefe + lado or (k.startswith(tuple(prefijos)) and k.endswith(lado))]
            partes = [c.PIEZAS.pop(k) for k in n]
            salto = np.cumsum([0] + [len(V) for V, _, _ in partes])
            c.PIEZAS[jefe + lado] = np.concatenate([V for V, _, _ in partes]), np.concatenate([F + s for (_, F, _), s in zip(partes, salto)]), partes[0][2]


if __name__ == "__main__":
    comprobar(todo())
    assert c.comprobar() <= 5, "algún agujero de control no está donde dice el manual"
    if len(sys.argv) > 1:
        n = sum(len(F) for _, F, _ in c.PIEZAS.values())
        agrupa()
        assert n == sum(len(F) for _, F, _ in c.PIEZAS.values()), "se perdió alguna pieza al agrupar"
        c.exporta(Path(sys.argv[1]), "carroceria_3000gt")
