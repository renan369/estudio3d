"""Admisión, inyección, escapes, agua y encendido del 6G72 DOHC sin turbo.

Uso: python exterior_6g72.py   (comprueba las piezas y sus choques entre sí)
Ejes, los del motor (ver tren_6g72.py). Desde el frente, la derecha de la imagen es -y.
Medido en el corte 11E-7, a escala con los árboles de levas: perfil del pleno, boca a z 350, rieles, inyectores, bridas de escape y varilla.
De las fotos del usuario y de las láminas 11E-34, 64, 66 y 69: bocas, tornillos, brazos, recorrido de los escapes y caja del termostato.
Dato del usuario, de catálogo: mariposa de 60 con 4 M8, escape con 2 M10 y tubo de agua de unos 34.
Estimado: grosores, posiciones a lo largo del motor que el corte no enseña, bobina y recorrido de los cables.
"""
import math
import sys
from pathlib import Path

import manifold3d as mf
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import culata_6g72 as cu
from culata_6g72 import ESPARRAGOS, a_lo_largo, perno
from cubiertas_6g72 import letras
from frente_6g72 import choques, seccion
from motor_6g72_fundido import CILINDROS, cil, dcaja, dpoligono, dprisma, hacia_x, rosca, suave
from tren_6g72 import barra, molde, une

Z_BOCA = 350.0                              # cara entre múltiple inferior y pleno
BOCAS = [-1 + 55 * k for k in (-2.5, -1.5, -0.5, 0.5, 1.5, 2.5)]          # de delante a atrás; derecha e izquierda se alternan
Y_BOCA = -2.0
TORNILLOS_BOCA = [(-111, 24), (-1, 24), (109, 24), (-56, -24.5), (54, -24.5)]
PUNTAS = [(-181, -2), (179, -2)]
VIC_TORNILLOS = np.radians((0, 120, 240))        # tornillos de la caja de admisión variable (est.)
MARIPOSA = (-250.0, 397.5)                 # el alto, medido en el corte 11E-7 con los cuatro ejes de levas como escala
EJE_MARIPOSA, RALENTI = 206.4, (-14.0, -74.0)             # x del eje; eje del motor de ralentí, desde el centro de la boca
AGUA_MARIPOSA = [((219, -222, 323.5), (218, -189, 302.5)), ((221, -224, 322.5), (244, -199, 300.5))]         # base y punta de las dos espigas de agua
AGUA_TERMOSTATO = [((233, -44, 231), (211, -49, 267)), ((231, -92, 234), (242, -122, 268))]           # y las de la caja del termostato, de donde salen
TOMA_CUERPO = np.array([(136.5, -300.0, 405.0), (136.5, -328.0, 405.0)])
SOPORTE_CABLE = [(109, 401.0), (54, 416.0)]                    # machones del soporte del cable del acelerador (x, z)
RIEL, PUNTA_INY = (44.6, 363.0), (65.6, 284.8)                            # y, z en la bancada derecha
PASO = {6: 1.0, 8: 1.25, 10: 1.25}


# ---------- ayudas ----------

def curva(pts, n=6):
    """Curva suave (Catmull-Rom) por los puntos; interpola todas las columnas."""
    p = np.asarray(pts, float)
    q = np.vstack([2 * p[0] - p[1], p, 2 * p[-1] - p[-2]])
    s = []
    for a, b, c, d in zip(q, q[1:], q[2:], q[3:]):
        for t in np.arange(n) / n:
            s.append(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    return np.array(s + [p[-1]])


def dtubo(p, eje):
    """Distancia a un tubo de radio variable; filas de `eje`: x, y, z, r."""
    d = np.float32(1e9)
    for a, b in zip(eje, eje[1:]):
        v = b[:3] - a[:3]
        t = np.clip(sum((q - c) * w for q, c, w in zip(p, a, v)) / (v @ v), 0, 1)
        d = np.minimum(d, np.sqrt(sum((q - c - t * w) ** 2 for q, c, w in zip(p, a, v))) - a[3] - t * (b[3] - a[3]))
    return d


def dcuadro(u, v, a, b, r):
    """Rectángulo de semiejes a, b con esquinas de radio r."""
    q, w = np.abs(u) - a + r, np.abs(v) - b + r
    return np.hypot(np.maximum(q, 0), np.maximum(w, 0)) + np.minimum(np.maximum(q, w), 0) - r


def dconducto(p, eje, mas=0.0):
    """Conducto cuyo eje avanza en el plano yz; filas de `eje`: x, y, z, semiancho en x, semialto, radio de esquina."""
    x, y, z = p
    mejor, datos = np.float32(1e9), None
    for a, b in zip(eje, eje[1:]):
        v = b[1:3] - a[1:3]
        t = np.clip(((y - a[1]) * v[0] + (z - a[2]) * v[1]) / (v @ v), 0, 1)
        d = np.hypot(y - a[1] - t * v[0], z - a[2] - t * v[1])
        nuevo = [a[k] + t * (b[k] - a[k]) for k in (0, 3, 4, 5)]
        datos = nuevo if datos is None else [np.where(d < mejor, n, o) for n, o in zip(nuevo, datos)]
        mejor = np.minimum(mejor, d)
    x0, ha, hb, r = datos
    return dcuadro(x - x0, mejor, ha + mas, hb + mas, r + mas)


def a_culata(l):
    """Coordenadas del motor -> ejes de la culata `l`."""
    m = np.array(cu.matriz(l), float)
    m[:, 3] += m[:, 2] * (cu.CULATA + cu.JUNTA)
    return lambda x, y, z: tuple(sum(m[i, j] * (q - m[i, 3]) for i, q in enumerate((x, y, z)) if m[i, j]) for j in range(3))


def en_motor(l, *p):
    m = np.array(cu.matriz(l), float)
    return m[:, :3] @ np.array(p, float) + m[:, 3] + m[:, 2] * (cu.CULATA + cu.JUNTA)


def fragua(paso, limites, mas, menos=()):
    """Molde a partir de listas de (función de distancia, radio de acuerdo[, ventana en x])."""
    m = molde(paso, *limites)
    for lista, pon in ((mas, m.mas), (menos, m.menos)):
        for f, k, *v in lista:
            pon((v[0] if v else limites[0], *limites[1:]), f, k)
    return m.malla().simplify(0.04).as_original()


def corta(m, herramientas):
    s = m - une(herramientas).as_original()
    t = sorted(s.decompose(), key=lambda k: -k.volume())
    assert sum(k.volume() for k in t[1:]) < 0.012 * t[0].volume(), [(round(k.volume()), [round(v) for v in k.bounding_box()]) for k in t]
    return t[0], {m.original_id()}


def tor(d, agarre, fondo, arandela=True):
    """Tornillo en z: la boca de la rosca en 0 y la cara de apoyo en z=`agarre`."""
    e = {6: 10, 8: 12, 10: 14}[d]
    m = cil(d / 2 - 0.2, agarre + 0.2, n=32).translate((0, 0, -0.1)) + mf.Manifold.extrude(mf.CrossSection.circle(e / math.sqrt(3), 6), d * 0.7).translate((0, 0, agarre + 1.4))
    m += cil(e * 0.68, 1.5, n=48).translate((0, 0, agarre))
    return m + perno(d, PASO[d], fondo, 0.05, -(fondo - 2.5)) if fondo else m


def tuerca(d, r=None):
    e = {8: 12, 10: 14}[d]
    return mf.Manifold.extrude(mf.CrossSection.circle(e / math.sqrt(3), 6), d * 0.8).translate((0, 0, 1.6)) + cil(e * 0.7, 1.6, n=48) - cil(r or d / 2 + 0.05, 30, n=40).translate((0, 0, -5))


def manguera(pts, r, n=24, paso=6):
    e = curva(pts, paso)
    s = mf.Manifold.sphere(r, n)
    return une([mf.Manifold.batch_hull([s.translate(tuple(a)), s.translate(tuple(c))]) for a, c in zip(e, e[1:])])


def caja_xyz(x1, x2, y1, y2, z1, z2, r):
    return mf.Manifold.extrude(mf.CrossSection.square((x2 - x1, y2 - y1)).translate((x1, y1)).offset(-r, mf.JoinType.Miter).offset(r, mf.JoinType.Round, quality=32), z2 - z1).translate((0, 0, z1))


def une_plano(s):
    return mf.CrossSection.batch_boolean(s, mf.OpType.Add)


def torneado(perfil, n=64):
    """Perfil (radio, z) girado alrededor de z."""
    return seccion(perfil).revolve(n)


# ---------- admisión ----------

def dbrida_boca(x, y, borde):
    d = np.float32(1e9)
    for xk in BOCAS:
        d = suave(d, dcuadro(x - xk, y - Y_BOCA, 22 + borde, 22 + borde, 14 + borde), 6)
    for xk, yk in TORNILLOS_BOCA:
        d = suave(d, np.hypot(x - xk, y - yk) - 9, 8)
    for xk, yk in PUNTAS:
        d = suave(d, np.hypot(x - xk, y - yk) - 9, 30)
    return d


def dpuerto(X, v, borde):
    """Las tres bocas de la cara de admisión, cada una con el paso de su inyector."""
    return np.min([np.minimum(np.hypot(np.maximum(np.abs(X - c) - 11, 0), v) - 13.5, np.hypot(X - c, v - 20.6) - 6.5) - borde for c in CILINDROS], axis=0)


TUERCAS = {1: (-167, -59, 49, 125), -1: (-127, -51, 57, 165)}             # las cuatro de cada lado, del orden de apriete de 11E-66
AGUJEROS = [c + s * 38 for c in CILINDROS for s in (-1, 1)]
BRAZOS = [(-98, 1), (112, 1), (-117, -1), (103, -1)]


def multiple_inferior():
    lim = ((-200, 200), (-112, 112), (244, Z_BOCA + 2))
    mas, menos = [], []
    ejes = []
    for k, xk in enumerate(BOCAS):
        l = 1 if k % 2 == 0 else -1
        c = en_motor(l, l * CILINDROS[k // 2], *cu.CARA)[0]
        ejes.append((curva([(c, l * 52.5, 262.6, 24.5, 13.5, 13), (c, l * 49.5, 267.8, 24.5, 13.5, 13), (c + (xk - c) * 0.1, l * 41, 283, 24, 16, 13), (c + (xk - c) * 0.4, l * 26, 301, 23, 20, 13.5), (c + (xk - c) * 0.8, l * 7 - 1, 322, 22, 22, 14),
                            (xk, Y_BOCA, 342, 22, 22, 14), (xk, Y_BOCA, 356, 22, 22, 14)]), l, c, xk))
    for e, l, c, xk in ejes:
        v = (min(c, xk) - 36, max(c, xk) + 36)
        mas.append((lambda x, y, z, e=e: dconducto((x, y, z), e, 4.6), 7, v))
        menos.append((lambda x, y, z, e=e: dconducto((x, y, z), e), 0.5, v))
    for l in (1, -1):
        loc = a_culata(l)

        def brida(x, y, z, loc=loc):
            X, Y, Z = loc(x, y, z)
            u, v = cu.cara(Y, Z)
            d = np.maximum(dpuerto(X, v, 8.5), v - 30)
            for a in AGUJEROS:
                d = suave(d, np.hypot(X - a, v - 4) - 10, 8)
            return dprisma(suave(d, dcuadro(X, v - 3, 146, 7, 5), 8), u, -2, 13, 2)
        mas.insert(0, (brida, 5))
        # apoyo de cada inyector, inclinado como en el corte
        for e, lado, c, _ in ejes:
            if lado == l:
                a, u = eje_inyector(l, c)
                mas.append((lambda x, y, z, a=a, u=u: dtubo((x, y, z), np.array([(*(a - u * 12), 13.5), (*(a + u * 13), 12.5)])), 6, (c - 30, c + 30)))
    mas.append((lambda x, y, z: dprisma(dbrida_boca(x, y, 6.5), z, 338, Z_BOCA + 6, 1.5), 5))
    for xb, l in BRAZOS:                                                  # brazos de los rieles
        mas.append((lambda x, y, z, xb=xb, l=l: dtubo((x, y, z), np.array([(xb, l * 22, 330, 8), (xb, l * 64, 327, 7)])), 7, (xb - 30, xb + 30)))
        mas.append((lambda x, y, z, xb=xb, l=l: dprisma(np.hypot(x - xb, y - l * 64) - 9.5, z, 314, 336, 2), 4, (xb - 30, xb + 30)))
    mas.append((lambda x, y, z: dtubo((x, y, z), np.array([(-172, 0, 278, 8), (168, 0, 278, 8)])), 5))     # paso fundido a lo largo, reparte los vapores de la PCV
    ramales = [(c + (xk - c) * 0.4, l * 26, 301) for _, l, c, xk in ejes]                                 # del paso a cada conducto
    for xr, yr, zr in ramales:
        mas.append((lambda x, y, z, p=(xr, yr, zr): dtubo((x, y, z), np.array([(p[0], 0, 278, 5), (*p, 5)])), 3, (xr - 20, xr + 20)))
    m = fragua(1.15, lim, mas, menos)
    corte = [mf.Manifold.cube((600, 400, 60)).translate((-300, -200, Z_BOCA - 0.5)), barra(4, -166, 164, 0, 278)]
    corte += [a_lo_largo(cil(2, math.hypot(yr, zr - 278), n=32), np.array((xr, 0, 278.0)), np.array((0, yr, zr - 278.0)) / math.hypot(yr, zr - 278)) for xr, yr, zr in ramales]
    for l in (1, -1):
        corte.append(cu.montar(cu.en_cara(mf.Manifold.cube((500, 200, 61)).translate((-250, -90, -60))) + cu.en_cara(mf.Manifold.cube((500, 60, 90)).translate((-250, 30.5, -1))), l))
        corte += [cu.montar(cu.a_lo_largo(cil(6.5, 40), (k, *cu.INYECTOR), (0, 1, -1)), l) for k in CILINDROS]
        corte += [cu.montar(cu.en_cara((cil(4.4, 60, n=32) + cil(9.3, 40, n=48).translate((0, 0, 12.6))).translate((a, 4, 0.4))), l) for a in AGUJEROS]
    for _, l, c, _ in ejes:
        a, u = eje_inyector(l, c)
        corte.append(a_lo_largo(cil(5.4, 60, n=48).translate((0, 0, -26)) + cil(11.3, 60, n=64).translate((0, 0, 5)), a, u))
    corte += [rosca(8, 1.25, 16).translate((*p, Z_BOCA - 0.5)) for p in TORNILLOS_BOCA + PUNTAS] + [rosca(8, 1.25, 15).translate((xb, l * 64, 336)) for xb, l in BRAZOS] + [cil(11, 14).translate((xb, l * 64, 336)) for xb, l in BRAZOS]
    xt, zt, ang = TOMA_PCV
    toma = lambda q: q.rotate((ang - 90, 0, 0)).translate((xt, 0, zt))
    boquilla = toma(cil(8.5, 12, n=64) + torneado([(0, 10), (4.1, 10), (4.1, 26), (4.7, 27), (4.7, 29), (3.6, 32), (0, 32)], 48)) - toma(cil(2.8, 40, n=40)) - barra(4, 100, 164, 0, zt)
    corte.append(toma(cil(2.8, 40, n=40)))
    cuerpo, crudo = corta(m, corte)
    juntas = []
    X, Z = np.arange(-160, 160, 0.6), np.arange(0, 72, 0.6)
    from frente_6g72 import contorno
    for l in (1, -1):
        def forma(X, Z):
            d = dpuerto(X, Z, 5)
            for a in AGUJEROS:
                d = suave(d, np.hypot(X - a, Z - 4) - 8, 5)
            return suave(d, dcuadro(X, Z - 4, 146, 3.5, 3), 5)
        s = contorno(forma, (-165, 165), (-34, 38)) - une2([contorno(lambda X, v: np.where(np.abs(X - c) < 38, dpuerto(X, v, 0.6), 9), (c - 40, c + 40), (-34, 38)) for c in CILINDROS] +
                                                          [mf.CrossSection.circle(4.4, 32).translate((a, 4)) for a in AGUJEROS])
        juntas.append(cu.montar(cu.en_cara(mf.Manifold.extrude(s, 0.9).translate((0, 0, 0.05))), l))
    boca = contorno(lambda x, y: dbrida_boca(x, y, 4.5), (-200, 200), (-50, 50)) - une2([contorno(lambda x, y, k=k: dcuadro(x - k, y - Y_BOCA, 22.3, 22.3, 14.3), (k - 30, k + 30), (-30, 28)) for k in BOCAS] +
                                                                                    [mf.CrossSection.circle(4.5, 32).translate(p) for p in TORNILLOS_BOCA + PUNTAS])
    juntas.append(mf.Manifold.extrude(boca, 0.9).translate((0, 0, Z_BOCA - 0.45)))
    t = [cu.montar(cu.en_cara(tor(8, 13.0, 18).translate((l * (a - en_motor(l, 0, 0, 0)[0]), 4, 0))), l) for l in (1, -1) for a in TUERCAS[l]]
    return {"multiple_inferior": (cuerpo + boquilla, crudo), "juntas_admision": (une(juntas), set())}, t


def une2(v):
    return mf.CrossSection.batch_boolean(v, mf.OpType.Add)


def eje_inyector(l, x):
    a, b = np.array([x, l * PUNTA_INY[0], PUNTA_INY[1]]), np.array([x, l * RIEL[0], RIEL[1]])
    return a, (b - a) / np.linalg.norm(b - a)


# contorno (y, z) de un tubo del pleno con su cámara, del corte 11E-7
PERFIL = [(20, 340), (20, 352), (17, 372), (9, 392), (-5, 410), (-22, 425), (-45, 435), (-75, 439), (-153, 442), (-236, 444), (-262, 441), (-283, 431), (-298, 415), (-306, 394), (-305, 372), (-296, 354),
          (-280, 339), (-258, 330), (-238, 329), (-205, 345), (-175, 363), (-150, 375), (-128, 385), (-60, 386), (-44, 383), (-32, 375), (-25, 362), (-24, 352), (-24, 340)]
TIRANTE_ARRIBA = (-56, -1)                  # x de los dos tornillos de arriba del tirante delantero, de la foto por el lado de la dirección
SELLO = -153.0                              # y de la junta que parte el pleno en dos
UNION = [(x, z) for x in (-166, -111, -56, -1, 54, 109, 164) for z in ((449,) if abs(x) < 160 else (430,))] + [(x, 382) for x in (-111, -1, 109)]


def pleno():
    lim = ((-200, 200), (-330, 34), (322, 456))
    y2, z2 = [np.arange(a, c, 1.3, np.float32) for a, c in lim[1:]]
    c = np.c_[np.zeros(len(PERFIL)), PERFIL]
    plano = dpoligono(y2[:, None], z2[None, :], [tuple(p) for p in curva(c, 5)[:, 1:]])[None]             # mismo perfil para los seis tubos
    m = molde(1.3, *lim)
    assert m.campo.shape[1:] == plano.shape[1:]
    x, y, z = np.meshgrid(*m.ejes, indexing="ij", sparse=True)
    d = np.float32(1e9)
    for xk in BOCAS:
        d = suave(d, dprisma(plano - 1.5, x, xk - 27.4, xk + 27.4, 20), 5)
    d = suave(d, dprisma(np.maximum(plano + 6, y + 170), x, -166, 166, 6), 8)                                 # cámara común
    d = suave(d, dprisma(np.maximum(plano - 2, np.abs(y - SELLO) - 5), x, -167, 167, 2), 3)                   # brida de la junta central
    for xk, zk in UNION:
        d = suave(d, dprisma(np.hypot(x - xk, z - zk) - 7.5, y, SELLO - 11, SELLO + 11, 1), 4)
    d = suave(d, dprisma(dbrida_boca(x, y, 6.5), z, Z_BOCA - 8, Z_BOCA + 10, 1.5), 4)
    for xk, yk in TORNILLOS_BOCA:                                         # los dos de atrás se aprietan desde arriba, entre tubos
        d = suave(d, dprisma(np.hypot(x - xk, y - yk) - 8.5, z, Z_BOCA - 8, 366 if yk > 0 else 432, 1.5), 4)
    placa = lambda y, z, e: dprisma(dcuadro(x, y + 209, 154, 28, 6), z, 436, 449.5 + e, 1.5)
    d = suave(d, placa(y, z, 0), 5)                                       # peana del rótulo
    yt, zt = MARIPOSA
    r = np.hypot(y - yt, z - zt)
    d = suave(d, dprisma(r - 37, x, 150, 184, 1), 10)
    d = suave(d, dprisma(dcuadro(y - yt, z - zt, 41, 41, 12), x, 174, 184, 1.5), 4)
    d = suave(d, dprisma(np.hypot(y - yt, z - 386.0) - 30, x, -180, -150, 1), 8)                    # tapa del extremo delantero
    for yk, zk in ((-207, 338), (-180, 352)):                             # apoyo del tirante trasero
        d = suave(d, dprisma(np.hypot(y - yk, z - zk) - 9, x, 150, 180, 1.5), 6)
    for xk in (-83.5, 26.5, 136.5):                                       # nervios bajos y tomas de vacío
        d = suave(d, dtubo((x, y, z), np.array([(xk, -300, 402, 7), (xk, -311, 406, 5.5)])), 4)
    for a, c, k in ((*TOMA_CUERPO, 2.9), (TOMA_CUERPO[1] + np.array([0, 6, 0]), TOMA_CUERPO[1] + np.array([0, 5, 0]), 3.6)):      # espiga para la manguera corta de la mariposa
        d = suave(d, dtubo((x, y, z), np.array([(*a, k), (*(np.array(c) + (0, k if k < 3 else 0, 0)), k)])), 1)
    for xk in TIRANTE_ARRIBA:                                             # machones del tirante delantero, en los valles entre tubos
        d = suave(d, dtubo((x, y, z), np.array([(xk, -296, 367, 9.5), (xk, -303, 367, 9.5)])), 5)
    for xk, zk in SOPORTE_CABLE:                                          # machones del soporte del cable del acelerador
        d = suave(d, dprisma(np.hypot(x - xk, z - zk) - 8, y, -312, -296, 1), 4)
    dentro = np.float32(1e9)
    for xk in BOCAS:
        dentro = np.minimum(dentro, dprisma(plano + 3.2, x, xk - 22.3, xk + 22.3, 14.5))
    dentro = np.minimum(dentro, dprisma(np.maximum(plano + 10, y + 186), x, -161, 161, 6))
    dentro = np.minimum(dentro, np.maximum(r - 30, np.abs(x - 175) - 25))
    m.campo = np.asarray(np.maximum(d, -dentro), np.float32)
    m = m.malla().simplify(0.05).as_original()
    corte = [mf.Manifold.cube((600, 200, 60)).translate((-300, -100, Z_BOCA - 59.5)), mf.Manifold.cube((60, 300, 200)).translate((183.5, -350, 300)), mf.Manifold.cube((40, 300, 200)).translate((-219.5, -350, 300))]
    corte += [mf.Manifold.extrude(mf.CrossSection.square((44.6, 44.6), True).offset(-14, mf.JoinType.Miter).offset(14, mf.JoinType.Round, quality=48), 12).translate((k, Y_BOCA, Z_BOCA - 2)) for k in BOCAS]
    corte += [cil(4.4, 200, n=32).translate((*p, 300)) for p in TORNILLOS_BOCA + PUNTAS] + [cil(8.6, 80, n=48).translate((x, y, 366 if y > 0 else 432)) for x, y in TORNILLOS_BOCA] + [cil(8.8, 60, n=48).translate((*p, 360.4)) for p in PUNTAS]
    corte.append(barra(12.6, -200, 200, -RIEL[0], RIEL[1]))                # hueco del riel
    corte += [hacia_x(rosca(8, 1.25, 14), 1).translate((183.5, yt + a, zt + c)) for a in (-32, 32) for c in (-32, 32)]
    zt = 386.0                                                            # la tapa delantera queda en el centro del pleno
    corte += [hacia_x(rosca(6, 1, 10), -1).translate((-179.5, yt + 23 * math.cos(a), zt + 23 * math.sin(a))) for a in VIC_TORNILLOS]
    corte += [hacia_x(rosca(8, 1.25, 14), 1).translate((180, yk, zk)) for yk, zk in ((-207, 338), (-180, 352))] + [mf.Manifold.cube((20, 50, 27)).translate((180, -223, 318))]
    corte += [(rosca(8, 1.25, 11) + cil(14, 20, n=48)).rotate((90, 0, 0)).translate((xk, -309, 367)) for xk in TIRANTE_ARRIBA]
    corte.append(cil(1.7, 40, n=24).rotate((90, 0, 0)).translate((136.5, -290, 405)))
    corte += [(rosca(6, 1, 11) + cil(12, 20, n=48)).rotate((90, 0, 0)).translate((xk, -311.4, zk)) for xk, zk in SOPORTE_CABLE]
    corte += [mf.Manifold.cube((14.6, 12.2, 14.6), True).translate((x, SELLO + k * 17.02, z)) for x, z in UNION for k in (-1, 1)]
    cuerpo, crudo = corta(m, corte)
    cuerpo += barra(3, 162, 180, *TOMA_VACIO, 32)
    cuerpo -= barra(1.8, 150, 190, *TOMA_VACIO, 24)
    # rótulo: marco en relieve, «ECI MULTI» en su recuadro y 3000, para leerlo desde la bancada derecha
    alto = lambda s: mf.Manifold.extrude(s, 2.2).translate((0, 0, 449.55))
    marco = lambda a, c, g: mf.CrossSection.square((a, c), True).offset(-3).offset(3, mf.JoinType.Round, quality=24) - mf.CrossSection.square((a - 2 * g, c - 2 * g), True).offset(-2).offset(2, mf.JoinType.Round, quality=24)
    losa = lambda x, y, a, c: mf.CrossSection.square((a, c), True).translate((x, y))                    # en el sentido de lectura (fotos)
    dibujo = marco(300, 50, 4.2) + losa(-87, 0, 114, 28) - losa(-87, 0, 109, 23) + letras("ECI", 13, 1.15).translate((-121, 0)) + losa(-68, 0, 65, 17.5) - letras("MULTI", 11.5, 1.15).translate((-68, 0))
    dibujo += losa(-26, 0, 3, 43) + losa(60, 16.5, 170, 3) + losa(60, -16.5, 170, 3) + letras("3000", 22, 2.15).translate((60, 0))
    rotulo = alto(dibujo.rotate(180).translate((0, -209)))
    # tornillos: cinco con sus arandelas y dos tuercas en los espárragos de las puntas
    t = [tor(8, (366 if y > 0 else 432) - Z_BOCA + 0.5, 16).translate((x, y, Z_BOCA - 0.5)) for x, y in TORNILLOS_BOCA]
    t += [(perno(8, 1.25, 16, 0.05, -13.5) + cil(3.9, 24, n=32).translate((0, 0, -0.1))).translate((*p, Z_BOCA - 0.5)) + tuerca(8, 3.95).translate((*p, 360.45)) for p in PUNTAS]
    a90 = lambda m, s: m.rotate((90 * s, 0, 0))
    t += [a90(tor(6, 0, 0), -1).translate((x, SELLO + 11.05, z)) + a90(tuerca(8, 2.6).scale((0.8, 0.8, 0.8)), 1).translate((x, SELLO - 11.05, z)) for x, z in UNION]
    # caja de la válvula de admisión variable y su motor con el sensor dentro; forma, por la foto de Stealth316 (VICMotorConnections); medidas, estimadas
    p23 = [(yt + 23 * math.cos(a), zt + 23 * math.sin(a)) for a in VIC_TORNILLOS]
    yo = lambda r, y1, y2, x, z, n=64: cil(r, y1 - y2, n=n).rotate((90, 0, 0)).translate((x, y1, z))        # cilindro hacia el salpicadero
    tapa = barra(29.5, -184, -179.55, yt, zt, 96) + barra(24, -210, -183.9, yt, zt, 96) + barra(21, -213, -209.9, yt, zt, 96) + yo(14, yt, yt - 42, -199, zt) + yo(15.5, yt - 30, yt - 33, -199, zt)
    tapa -= barra(17.5, -214, -211.5, yt, zt, 96) - barra(6, -214, -211, yt, zt, 48) + barra(2, -214, -209, yt, zt, 24)
    brida = lambda y1, y2, r: caja_xyz(-219, -179, -20, 20, 0, y1 - y2, r).translate((199, 0, 0)).rotate((90, 0, 0)).translate((-199, y1, zt))
    tapa += brida(yt - 41, yt - 46, 5)
    tapa -= une([barra(3.4, -230, 0, *q, 24) for q in p23]) + une([barra(7, -230, -184.05, *q, 48) for q in p23])
    en_yt = lambda x, z, y1, y2, dx, dz, r=1.5: caja_xyz(-dx / 2, dx / 2, -dz / 2, dz / 2, 0, y1 - y2, r).rotate((90, 0, 0)).translate((x, y1, z))
    motor = brida(yt - 46.05, yt - 50, 5) + yo(16.5, yt - 49.9, yt - 84, -199, zt) + yo(12, yt - 83.9, yt - 87, -199, zt) + une([yo(1.6, yt - 50, yt - 82, -199 + 16.3 * math.cos(q), zt + 16.3 * math.sin(q), 16) for q in np.radians(range(0, 360, 30))])
    motor += en_yt(-199, zt, yt - 86.9, yt - 98, 17, 13) + en_yt(-199, zt + 7.5, yt - 88, yt - 96, 7, 3, 0.8)                     # enchufe de dos patas: abre y cierra
    motor += en_yt(-218, zt - 9, yt - 53, yt - 72, 12, 24) + en_yt(-224, zt - 9, yt - 68, yt - 84, 14, 26) + en_yt(-231.5, zt - 9, yt - 72, yt - 81, 3, 9, 0.8)      # enchufe de cuatro patas: sensor de posición
    esq = [(-199 + a, zt + c) for a in (15, -15) for c in (15, -15)]                                                           # cuatro tornillos de cruz M4
    hondo = une([yo(2.1, yt - 40, yt - 51, *q, 24) for q in esq])
    tapa, motor = tapa - hondo, motor - hondo
    t += [yo(2, yt - 42, yt - 50.05, *q, 24) + yo(3.8, yt - 50.02, yt - 52.6, *q, 32) - une([en_yt(*q, yt - 51.6, yt - 53, a, c, 0.3) for a, c in ((4.4, 0.9), (0.9, 4.4))]) for q in esq]
    t += [hacia_x(tor(6, 4.5, 10), -1).translate((-179.5, yt + 23 * math.cos(a), zt + 23 * math.sin(a))) for a in VIC_TORNILLOS]
    # tirante trasero, del pleno al machón de la culata izquierda
    q = en_motor(-1, -188, -80, 98)
    tira = mf.Manifold.batch_hull([barra(10, 229.3, 232.3, q[1], q[2]), barra(9, 229.3, 232.3, -180, 352)]) + mf.Manifold.batch_hull([barra(9, 229.3, 232.3, -180, 352), barra(9, 229.3, 232.3, -207, 338)])
    separa = une([barra(8, q[0] + 0.05, 229.4, q[1], q[2])] + [barra(8, 180.05, 229.4, yk, zk) for yk, zk in ((-207, 338), (-180, 352))])
    tira = tira + separa - une([barra(4.4, 150, 260, *p, 32) for p in ((-207, 338), (-180, 352), (q[1], q[2]))])
    t += [hacia_x(tor(8, 232.35 - q[0], 10), 1).translate(tuple(q))] + [hacia_x(tor(8, 52.35, 14), 1).translate((180, yk, zk)) for yk, zk in ((-207, 338), (-180, 352))]
    # tirante delantero: chapa estampada en U, del costado de la culata izquierda al pleno
    abajo = [en_motor(-1, x0, 106.05, z0) for x0, z0 in cu.TIRANTE]
    y0, z0 = abajo[0][1:]
    fuera = (0, -math.cos(math.radians(30)), -0.5)
    lomo = curva([(0, y0 + 5.4, z0 - 9.4), (0, y0, z0), (0, y0 - 5.4, z0 + 9.4), (0, y0 - 9, z0 + 15.6), (0, -285, 262), (0, -309, 318), (0, -311.1, 350), (0, -311.1, 379)], 8)[:, 1:]
    c1, c2 = (abajo[0][0] - 13, abajo[1][0] + 13), (TIRANTE_ARRIBA[0] - 13, TIRANTE_ARRIBA[1] + 13)

    def franja(a, c, g0, g1, z1=0, z2=999):
        # banda del lomo entre las fracciones a y c del ancho, que se abre hacia arriba
        n = np.gradient(lomo, axis=0)
        n = np.c_[-n[:, 1], n[:, 0]] / np.linalg.norm(n, axis=1)[:, None]
        s = mf.CrossSection([np.r_[lomo + n * g0, (lomo + n * g1)[::-1]]]) ^ mf.CrossSection.square((400, z2 - z1)).translate((-500, z1))
        m = mf.Manifold.extrude(s, 1).transform(np.array([[0, 0, 1, 0], [1, 0, 0, 0], [0, 1, 0, 0]])).refine_to_length(12)

        def abre(v):
            k = np.clip((v[:, 2] - z0 - 14) / (350 - z0 - 14), 0, 1)
            u = a + (c - a) * v[:, 0]
            v[:, 0] = (c1[0] + (c1[1] - c1[0]) * u) * (1 - k) + (c2[0] + (c2[1] - c2[0]) * u) * k
            return v
        return m.warp_batch(abre)
    delantero = franja(0, 1, 0, 3) - franja(0.34, 0.66, -9, 9, z0 + 26) + franja(0, 0.05, 0, 10, z0 + 20, 345) + franja(0.95, 1, 0, 10, z0 + 20, 345)
    delantero += franja(0.3, 0.34, 0, 7, z0 + 26, 345) + franja(0.66, 0.7, 0, 7, z0 + 26, 345)
    delantero -= une([a_lo_largo(cil(4.4, 60, n=32).translate((0, 0, -30)), q0, fuera) for q0 in abajo] + [cil(4.4, 60, n=32).rotate((90, 0, 0)).translate((xk, -290, 367)) for xk in TIRANTE_ARRIBA])
    delantero -= une([a_lo_largo(cil(10, 30, n=48).translate((0, 0, 3.03)), q0, fuera) for q0 in abajo] + [cil(10, 30, n=48).rotate((90, 0, 0)).translate((xk, -314.2, 367)) for xk in TIRANTE_ARRIBA])
    t += [a_lo_largo(tor(8, 3.1, 11), q0, fuera) for q0 in abajo] + [tor(8, 5.3, 11).rotate((90, 0, 0)).translate((xk, -309, 367)) for xk in TIRANTE_ARRIBA]
    tira += delantero
    return {"pleno": (cuerpo, crudo), "rotulo_pleno": (rotulo, set()), "tapa_pleno": (tapa, set()), "motor_admision": (motor, set()), "tirante_pleno": (tira, set())}, t


def dirige(m, p, d):
    """Lleva una pieza de eje z a que su eje salga de `p` hacia `d`, en cualquier dirección."""
    d = np.asarray(d, float) / np.linalg.norm(d)
    return m.rotate((0, math.degrees(math.acos(np.clip(d[2], -1, 1))), math.degrees(math.atan2(d[1], d[0])))).translate(tuple(map(float, p)))


def espiga_manguera(a, c, r=4.6, m=8.0):
    """Machón y espiga de manguera de a hacia c, para una fragua; el reborde va a 5 mm de la punta."""
    a, c = np.array(a, float), np.array(c, float)
    u = (c - a) / np.linalg.norm(c - a)
    tubo = lambda *f: np.array([(*q, k) for q, k in f])
    return [(tubo((a, m), (a + u * 5, m)), 5), (tubo((a, r), (c - u * r * 0.9, r)), 1.5), (tubo((c - u * 6, r + 0.7), (c - u * 5, r + 0.7)), 0.6)]


def mariposa():
    """Cuerpo de mariposa de 60: eje en y, leva del cable hacia el salpicadero, sensor hacia el radiador y caja de ralentí con agua debajo.

    Perfil sacado a escala (0,199 mm por píxel, boca de 72) de la lámina Z03L0122 del manual, 17-32; el reparto en y, de fotos de stealth316.com/2-3s-tb.htm.
    """
    yt, zt = MARIPOSA
    xe = EJE_MARIPOSA
    p = lambda m: m.translate((0, yt, zt))
    y_ = lambda r, y1, y2, x, z, n=48: cil(r, y2 - y1, n=n).rotate((-90, 0, 0)).translate((x, y1, z))
    perfil = lambda s, y1, y2: mf.Manifold.extrude(s, y2 - y1).transform(np.array([[1, 0, 0, 0], [0, 0, 1, y1], [0, 1, 0, 0]], float))      # dibujo (x, z)
    cuadro = lambda a, b, r: mf.CrossSection.square((2 * a, 2 * b), True).offset(-r, mf.JoinType.Miter).offset(r, mf.JoinType.Round, quality=48)
    placa = lambda x1, x2: mf.Manifold.extrude(cuadro(41, 41, 12), x2 - x1).transform(np.array([[0, 0, 1, x1], [1, 0, 0, 0], [0, 1, 0, 0]], float))
    CUATRO = [(a, c) for a in (-32, 32) for c in (-32, 32)]
    junta = placa(183.55, 184.45) + mf.Manifold.cube((0.9, 14, 8)).translate((183.55, -7, 38)) - barra(30.4, 150, 300) - une([barra(4.4, 150, 300, *q, 32) for q in CUATRO])
    # cuerpo
    r = lambda y, z: np.hypot(y, z)
    mas = [(lambda x, y, z: dprisma(dcuadro(y, z, 41, 41, 12), x, 184.5, 195, 1.5), 3), (lambda x, y, z: dprisma(r(y, z) - 37.5, x, 184.5, 231, 2), 4),
           (lambda x, y, z: dprisma(r(y, z) - 35.6, x, 225, 254.5, 1), 1.5), (lambda x, y, z: dtubo((x, y, z), np.array([(249, 0, 0, 20), (252, 0, 0, 20)])), 1),
           (lambda x, y, z: dprisma(r(y, z) - 36.5, x, 250.8, 254.5, 1.7), 1),
           (lambda x, y, z: dprisma(r(x - xe, z) - 9.5, y, -54, -30, 1.5), 5), (lambda x, y, z: dprisma(r(x - xe, z) - 18, y, 30, 43, 1.5), 5),
           (lambda x, y, z: dprisma(dcuadro(x - 199.5, y + 4, 15, 19, 4), z, 30, 55.5, 1.5), 4), (lambda x, y, z: dprisma(dcuadro(x - 205.5, y + 4, 9, 15, 3), z, 50, 57.8, 1), 1.5),
           (lambda x, y, z: dprisma(dcuadro(x - 219, y + 4, 4, 23, 3), z, 30, 44, 1.5), 3), (lambda x, y, z: dprisma(dcuadro(x - 207.7, y + 4, 23.2, 18, 5), z, -46.5, -28, 1.5), 4),
           (lambda x, y, z: dprisma(dcuadro(x - 208, z - 15, 5, 5.5, 2), y, -44, -28, 1), 3)]
    tomas = [((192, -12, 49.7), (174.5, -12, 49.7), 2.9, 5.5), ((192, 6, 49.7), (174.5, 6, 49.7), 2.9, 5.5), ((190.8, -34, 24.7), (190.8, -61, 24.7), 2.9, 6)]
    for a, c, k, m in tomas:
        mas += [(lambda x, y, z, e=e: dtubo((x, y, z), e), q) for e, q in espiga_manguera(a, c, k, m)]
    d = fragua(1.0, ((168, 258), (-66, 48), (-50, 62)), mas)
    hueco = [mf.Manifold.cube((20, 120, 20)).translate((164.5, -70, 45)) - une([barra(3.7, 160, 190, y, 49.7, 32) for y in (-12, 6)]), barra(30, 150, 300, n=160), mf.Manifold.cube((20, 120, 106.2)).translate((164.5, -70, -60)), mf.Manifold.cube((60, 20, 60)).translate((180, 43, -30)), mf.Manifold.cube((60, 90, 10)).translate((180, -50, -56.45)), y_(4.1, -70, 60, xe, 0)]
    hueco += [barra(4.4, 150, 300, *q, 32) for q in CUATRO] + [barra(9.6, 195, 226, *q, 48) for q in CUATRO]
    hueco += [cil(k, 24, n=32).translate((x, y, -50)) for x, y, k in ((192, -8, 4), (224.6, 0, 3.2))]                      # paso de ralentí: entra por delante de la mariposa y vuelve detrás
    hueco += [dirige(cil(1.7, 40, n=24), np.array(c, float), np.array(a, float) - c) for a, c, *_ in tomas] + [cil(1.7, 40, n=24).translate((200, y, 12)) for y in (-12, 6)] + [barra(1.7, 185, 200, y, 49.7, 24) for y in (-12, 6)]
    SUJETA = [(188.5, -17.5), (188.5, 9.5), (212, -17.5), (212, 9.5)]                                                      # cuatro tornillos de la caja de abajo
    hueco += [cil(2.05, 13, n=24).translate((x, y, -47)) for x, y in SUJETA] + [y_(1.7, 32, 45, xe + 13.5 * math.cos(a), 13.5 * math.sin(a), 24) for a in np.radians((50, 230))]
    hueco += [barra(2.05, 215, 233, -30, -29, 24), barra(2.05, 190, 236, -37, 15, 24)]
    cuerpo, crudo = corta(d, hueco)
    # eje, leva y muelle; la leva se abre hacia el lado del filtro, así el cable gana brazo
    borde = curva([(39 * math.cos(math.radians(232)), 39 * math.sin(math.radians(232)), 0)] + [(k * math.cos(math.radians(a)), k * math.sin(math.radians(a)), 0) for a, k in ((245, 40.5), (262, 40.6), (280, 39), (300, 36), (320, 33), (338, 31.5), (350, 31))], 5)[:, :2]
    arco = mf.CrossSection([[(0.0, 0.0), *map(tuple, borde.tolist()), (24, 4)]])
    dedo = mf.CrossSection.batch_hull([mf.CrossSection.circle(3, 24).translate((4, 12)), mf.CrossSection.circle(2, 24).translate((5.5, 23))])
    tope = mf.CrossSection.batch_hull([mf.CrossSection.circle(3, 24).translate((-8, -12)), mf.CrossSection.circle(2.4, 24).translate((-20, -18))])
    chapa = (arco + mf.CrossSection.circle(16, 96) + dedo + tope).translate((xe, 0))
    canal = (arco - arco.offset(-7.4, mf.JoinType.Round, quality=48)) ^ mf.CrossSection.circle(60, 96) - mf.CrossSection.circle(26, 96)
    cazo = (23.5, -8.5)
    leva = perfil(chapa, -72.8 - 4, -72.8 + 5) - perfil(canal.translate((xe, 0)), -73.6, -70.4) - y_(4.35, -80, -69, xe + cazo[0], cazo[1]) + y_(7, -80, -66.9, xe, 0) + mf.Manifold.extrude(mf.CrossSection.circle(6.4, 6), 3.5).rotate((90, 0, 0)).translate((xe, -80, 0))
    palo = perfil(mf.CrossSection.batch_hull([mf.CrossSection.circle(2.2, 24).translate((xe + 5, 12)), mf.CrossSection.circle(2.2, 24).translate((222, 15))]), -68, -65) + perfil(mf.CrossSection.square((3, 8), True).translate((221.5, 15)), -68, -39)
    eje = y_(4, -80, 46.8, xe, 0) - mf.Manifold.cube((9, 60, 1.75), True).rotate((0, 98, 0)).translate((xe + 0.05, 0, 0)) - mf.Manifold.cube((3, 10, 9), True).translate((xe - 4, 48, 0)) - mf.Manifold.cube((3, 10, 9), True).translate((xe + 4, 48, 0))
    vis = une([hacia_x(cil(1.5, 5.5, n=20).translate((0, 0, -1.9)) + cil(2.9, 1.4, n=32).translate((0, 0, 3.6)), 1).translate((0, k, 0)) for k in (-15, 15)]).rotate((0, 8, 0)).translate((xe, 0, 0))
    disco = cil(29.55, 1.7, n=160).translate((0, 0, -0.85)).rotate((0, 98, 0)).translate((xe + 0.05, 0, 0)) - vis
    giro = eje + leva + palo + vis
    muelle = manguera([(xe + 12.6 * math.cos(t), -65.2 + 0.18 * t, 12.6 * math.sin(t)) for t in np.linspace(math.pi / 2, math.pi / 2 + 2 * math.pi * 8.6, 190)], 0.68, 8, 1) - cuerpo - giro
    # sensor de posición, con su enchufe
    tps = y_(16.5, 43.05, 55, xe, 0, 72) + perfil(mf.CrossSection.batch_hull([mf.CrossSection.circle(4.6, 32).translate((xe + s * 13.5 * math.cos(math.radians(50)) * 1.5, s * 13.5 * math.sin(math.radians(50)) * 1.5)) for s in (-1, 1)] + [mf.CrossSection.circle(12, 48).translate((xe, 0))]), 43.05, 47)
    tps += y_(13, 54, 58, xe, 0, 64) + caja_xyz(xe + 6, xe + 32, 45, 56, -8, 8, 2) - caja_xyz(xe + 22, xe + 34, 47, 54, -6, 6, 1) + une([barra(0.6, xe + 20, xe + 30, 50.5, k, 12) for k in (-4.2, -1.4, 1.4, 4.2)])
    t_tps = [(xe + 13.5 * math.cos(a), 13.5 * math.sin(a)) for a in np.radians((50, 230))]
    tps -= y_(4.4, 40, 49.5, xe, 0) - mf.Manifold.cube((4.6, 12, 20), True).translate((xe, 48, 0)) + une([y_(2.3, 40, 60, *q, 24) + y_(4.1, 47, 60, *q, 32) for q in t_tps])
    # caja de ralentí: la tapa de válvulas deja 30 mm hasta x 213; en la lámina baja 11 más
    yi, zi = RALENTI
    ELLOS = [(yi + 23.5 * math.cos(a), zi + 23.5 * math.sin(a)) for a in np.radians((90, 210, 330))]
    mas = [(lambda x, y, z: dprisma(dcuadro(x - 207.7, y + 6, 23.2, 26, 5), z, -77, -47.55, 1.5), 4), (lambda x, y, z: dprisma(r(y - yi, z - zi) - 22, x, 214.5, 233, 2), 4),
           (lambda x, y, z: dprisma(suave(r(y - yi, z - zi) - 22, np.min([r(y - a, z - c) - 5.5 for a, c in ELLOS], axis=0), 6), x, 225.5, 233, 1), 2),
           (lambda x, y, z: dtubo((x, y, z), np.array([(212, 12, -57.5, 8), (219, 28, -68, 9.5)])), 4)]
    for a, c in AGUA_MARIPOSA:
        mas += [(lambda x, y, z, e=e: dtubo((x, y, z), e), q) for e, q in espiga_manguera(np.subtract(a, (0, yt, zt)), np.subtract(c, (0, yt, zt)))]
    d = fragua(1.0, ((182, 246), (-44, 66), (-104, -44)), mas)
    hueco = [mf.Manifold.cube((60, 120, 30)).translate((180, -60, -47.55)), mf.Manifold.cube((30, 64, 90)).translate((233, -50, -110)), barra(16.2, 224.5, 240, yi, zi, 72), barra(7, 221, 230, yi, zi, 48), barra(8.5, 217, 222, yi, zi, 48),
             cil(3.6, 21, n=32).translate((219.5, -8, -72)), barra(3.6, 192, 219.5, -8, -54, 32), cil(4, 9, n=32).translate((192, -8, -54)), cil(3.2, 24, n=32).translate((224.6, 0, -69)), barra(3.2, 224.6, 230, 0, -67, 32),
             barra(4.4, 180, 209, -25, -57, 48), mf.Manifold.cube((5, 12, 5)).translate((204, -24, -57.5)),                       # cápsula de cera y su paso
             caja_xyz(190, 212, 1, 15, -73.5, -52, 2), dirige(cil(4.2, 24, n=32), np.array((210, 10, -57.0)), np.array((9, 18, -11.0)))]
    for a, c in AGUA_MARIPOSA:
        a, c = np.subtract(a, (0, yt, zt)), np.subtract(c, (0, yt, zt))
        hueco.append(dirige(cil(3.1, 60, n=32), c + (c - a) * 0.05, a - c) ^ caja_xyz(180, 260, 25, 90, -120, -50, 1))
    hueco += [cil(2.6, 60, n=24).translate((*q, -100)) for q in SUJETA] + [cil(4.6, 30, n=32).translate((*q, -99)) ^ mf.Manifold.cube((80, 90, 26)).translate((180, -50, -98)) for q in SUJETA] + [barra(2.05, 220.5, 240, a, c, 24) for a, c in ELLOS]
    baja, crudo2 = corta(d, hueco)
    sello = mf.Manifold.extrude(cuadro(23, 17.4, 5).translate((207.7, -4)), 0.98).translate((0, 0, -47.5)) - une([cil(2.6, 9, n=24).translate((*q, -51)) for q in SUJETA] + [cil(4.2, 9, n=32).translate((192, -8, -51)), cil(3.4, 9, n=32).translate((224.6, 0, -51))])
    cera = barra(4.3, 184.6, 200, -25, -57, 48) + barra(2.2, 200, 206, -25, -57, 24) + barra(3.8, 206, 208, -25, -57, 32)
    # servo de pasos: carcasa con enchufe hacia abajo; dentro, imán, tornillo, aguja y muelle
    motor = barra(24, 233.05, 237, yi, zi, 96) + une([barra(5.5, 233.05, 237, *q, 32) for q in ELLOS]) + hacia_x(torneado([(0, 236.9), (17, 236.9), (24, 246), (24, 258), (26, 258), (26, 265.5), (23, 265.5), (23, 270), (0, 270)], 96), 1).translate((0, yi, zi))
    motor += caja_xyz(264, 284, yi - 14, yi + 14, zi + 2, zi + 27, 3) + caja_xyz(269, 289, yi - 10, yi + 10, zi - 28, zi + 5, 4) - caja_xyz(271.5, 286.5, yi - 7.5, yi + 7.5, zi - 30, zi - 15, 2.5) + une([cil(0.6, 11, n=12).translate((x, yi + k, zi - 26)) for x in (276.5, 281.5) for k in (-4, 0, 4)])
    motor -= barra(13, 238.5, 257, yi, zi, 64) + barra(9.6, 230, 239, yi, zi, 48) + une([barra(2.4, 230, 260, a, c, 24) + barra(4.4, 237, 246, a, c, 32) for a, c in ELLOS])
    aguja = hacia_x(torneado([(0, 219.5), (2.6, 219.5), (6.6, 224), (7.8, 226.5), (7.8, 229), (2.9, 230), (2.9, 256), (0, 256)], 48), 1).translate((0, yi, zi)) + (barra(11.8, 241, 255, yi, zi, 64) - barra(9.6, 240.9, 244, yi, zi, 64))
    aguja += manguera([(229.2 + 12.6 * k / 96, yi + 6.4 * math.cos(k * 2 * math.pi * 5 / 96), zi + 6.4 * math.sin(k * 2 * math.pi * 5 / 96)) for k in range(97)], 0.6, 8, 1)
    # tornillería menuda: caja, servo, sensor, ajuste de ralentí y tope
    cruz = lambda d, l, c: (cil(d / 2 - 0.05, l, n=24).translate((0, 0, -l)) + cil(c, 2.6, n=32)) - mf.Manifold.cube((c * 1.2, 1, 2), True).translate((0, 0, 2.6)) - mf.Manifold.cube((1, c * 1.2, 2), True).translate((0, 0, 2.6))
    menuda = [cruz(4, 38, 3.9).rotate((180, 0, 0)).translate((*q, -72.02)) for q in SUJETA] + [hacia_x(cruz(4, 14, 3.9), 1).translate((237.02, a, c)) for a, c in ELLOS]
    menuda += [cruz(3.4, 13, 3.6).rotate((-90, 0, 0)).translate((x, 47.02, z)) for x, z in t_tps]
    menuda += [hacia_x(cruz(4, 14, 4.2), 1).translate((231.5, -30, -29)), barra(1.95, 193, 219.95, -37, 15, 24) + hacia_x(mf.Manifold.extrude(mf.CrossSection.circle(4.4, 6), 3), 1).translate((199.5, -37, 15))]
    menuda = une(menuda) - cuerpo - baja - palo
    # cable del acelerador: de la leva al soporte que va en dos machones del pleno, con ojales para tensarlo
    yc, a = yt - 72.0, math.radians(15.5)
    u = np.array([-math.cos(a), 0, math.sin(a)])
    T = np.array([xe + 34.4 * math.cos(math.radians(254)), yc, zt + 34.4 * math.sin(math.radians(254))])
    riel = [(xe + (k - 5.6) * math.cos(math.radians(g)), yc, zt + (k - 5.6) * math.sin(math.radians(g))) for g, k in ((338, 31.3), (320, 33), (300, 36), (280, 39), (266, 40.4))]
    alma = manguera([(xe + cazo[0], yc, zt + cazo[1]), *riel, tuple(T), tuple(T + u * 12), tuple(T + u * 60)], 0.8, 10, 3)
    alma += cil(4.2, 7.4, n=40).rotate((-90, 0, 0)).translate((xe + cazo[0], yc - 4.6, zt + cazo[1]))
    fin, ini = T + u * 158, T + u * 52
    funda = manguera([tuple(ini + u * 9), tuple(ini + u * 50), tuple(fin), (-34, yc - 1, zt + 34), (-66, yc - 6, zt + 56), (-78, yc - 22, zt + 82), (-52, yc - 44, zt + 98), (0, yc - 68, zt + 102)], 3.6, 20, 7)
    funda += dirige(cil(4.8, 14, n=40), ini - u * 4, u)
    funda -= dirige(cil(1.0, 60, n=20), ini - u * 6, u)
    sop = mf.CrossSection.square((94, 25)).offset(-4, mf.JoinType.Miter).offset(4, mf.JoinType.Round, quality=32)
    lado = lambda s, y1, y2: mf.Manifold.extrude(s, y2 - y1).transform(np.array([[u[0], -u[2] * -1, 0, ini[0] + u[0] * 10], [0, 0, 1, y1], [u[2], -u[0], 0, ini[2] + u[2] * 10]], float))
    ojal = lambda q: mf.CrossSection.batch_hull([mf.CrossSection.circle(3.3, 24).translate((q[0] + s * 5, q[1])) for s in (-1, 1)])
    local = [np.array([(np.array([x - ini[0], z - ini[2]]) @ (u[0], u[2])) - 10, np.array([x - ini[0], z - ini[2]]) @ (u[2], -u[0])]) for x, z in SOPORTE_CABLE]
    yp = -311.4                                                           # cara de los machones
    soporte = lado(sop.translate((0, -6)) - une_plano([ojal(q) for q in local]), yp - 2.5, yp) + lado(mf.CrossSection.square((94, 9.6)).translate((0, -4.8)), yc - 5.5, yp - 2.4)
    soporte -= funda + dirige(cil(1.2, 200, n=20), ini - u * 20, u)
    t = [hacia_x(tor(8, 11.5, 14), 1).translate((183.5, yt + a, zt + c)) for a, c in CUATRO] + [tor(6, 2.5, 9).rotate((90, 0, 0)).translate((x, yp, z)) for x, z in SOPORTE_CABLE]
    return {"cuerpo_mariposa": (p(cuerpo), crudo), "mariposa": (p(giro), set()), "disco_mariposa": (p(disco - eje), set()), "resorte_mariposa": (p(muelle), set()), "sensor_mariposa": (p(tps - eje), set()), "junta_mariposa": (p(junta), set()),
            "caja_ralenti": (p(baja), crudo2), "junta_ralenti": (p(sello), set()), "cera_ralenti": (p(cera), set()), "motor_ralenti": (p(motor), set()), "aguja_ralenti": (p(aguja), set()), "tornillos_mariposa": (p(menuda), set()),
            "cable_acelerador": (funda, set()), "alma_acelerador": (alma - funda, set()), "soporte_acelerador": (soporte, set())}, t


# bridas de dos orejas de los rieles: una hacia el valle y abajo, otra hacia fuera y arriba, que es por donde libran el pleno
OREJA = (15.5 * math.cos(math.radians(62)), 15.5 * math.sin(math.radians(62)))
REGULADOR = (190.0, -RIEL[0])                                                    # x, y de su eje, derecho como en la lámina 13A-286
TOMA_VACIO = (-198.0, 370.0)                                                     # y, z de la toma de vacío del pleno, junto a la mariposa (17-42)
TOMA_PCV = (160.0, 278.0, 53.0)                                                  # x, z y grados sobre la horizontal de la toma del múltiple; el sitio sale de una foto
ENTRADA = [(129.0, RIEL[0], RIEL[1]), (146, 44.6, 363), (158, 48, 364), (172, 55, 366), (188, 57, 371)]    # tubo de entrada, con su brida


def brida_riel(l, x1, x2, r=13.0):
    """Brida de dos orejas con sus dos agujeros, entre x1 y x2."""
    y, z = l * RIEL[0], RIEL[1]
    p = mf.CrossSection.batch_hull([mf.CrossSection.circle(r, 64).translate((y, z))] + [mf.CrossSection.circle(5.8, 40).translate((y + k * l * OREJA[0], z + k * OREJA[1])) for k in (1, -1)])
    p -= mf.CrossSection.batch_boolean([mf.CrossSection.circle(3.05, 32).translate((y + k * l * OREJA[0], z + k * OREJA[1])) for k in (1, -1)], mf.OpType.Add)
    return mf.Manifold.extrude(p, x2 - x1).transform(np.array([[0, 0, 1, x1], [1, 0, 0, 0], [0, 1, 0, 0]], float))


def puntas_riel(l):
    """Los dos extremos de cada riel, pasados los brazos de sujeción."""
    return (-163.0, 129.0) if l > 0 else (-138.0, 161.0)


def espiga(l, x, s):
    """Lo que entra en la punta del riel con su junta tórica, y la placa que se atornilla: x es la cara del riel y s hacia dónde sale."""
    y, z = l * RIEL[0], RIEL[1]
    a = lambda p, q: sorted((x + s * p, x + s * q))
    m = brida_riel(l, *a(0.05, 4)) + barra(8.85, *a(-9, 0.1), y, z, 64) - (barra(10, *a(-6.3, -3.7), y, z, 64) - barra(6.6, *a(-6.3, -3.7), y, z, 64))
    aro = hacia_x(mf.CrossSection.circle(1.2, 20).translate((7.85, 0)).revolve(64), 1).translate((x - s * 5, y, z))
    pernos = [hacia_x(cil(5.75, 1.4, n=40) + mf.Manifold.extrude(mf.CrossSection.circle(10 / math.sqrt(3), 6), 4).translate((0, 0, 1.3)), s).translate((x + s * 4.05, y + k * l * OREJA[0], z + k * OREJA[1])) + barra(2.8, *a(-7.5, 4.1), y + k * l * OREJA[0], z + k * OREJA[1], 32) for k in (1, -1)]
    return m, aro, pernos


def inyector(boca=0.5):
    """`boca`: radio del agujero de salida. Cuerpo hueco, aguja con su núcleo y resorte, bobina y gomas, en z desde el asiento (13A-286). Lo de dentro es estimado."""
    largo = np.linalg.norm(np.subtract(RIEL, PUNTA_INY))
    t = largo - 10
    fuera = torneado([(0, -24), (3.0, -24), (3.6, -23), (3.6, -2), (5, 0), (5, 6), (8.2, 7), (8.2, 13), (10.2, 14), (10.8, 15), (10.8, 33), (9, 36), (6.2, 37), (6.2, 54), (6.2, t - 8.5), (6.9, t - 8), (6.9, t - 6.6),
                      (5.2, t - 6.5), (5.2, t - 3), (6.9, t - 2.9), (6.9, t - 1), (6, t), (0, t)], 72)
    hueco = torneado([(0, -25), (boca, -25), (boca, -22.6), (2.1, -20.5), (2.1, 8), (4.2, 9), (4.2, 26), (2.4, 27), (2.4, t - 9), (3.6, t - 8), (3.6, t + 1), (0, t + 1)], 40)
    camara = torneado([(5.4, 16), (9.4, 16), (9.4, 32), (5.4, 32)], 64)          # donde va la bobina
    aguja = torneado([(0, -22.3), (0.4, -22.2), (1.7, -20.2), (1.7, -17), (1.1, -16), (1.1, 9.5), (4.0, 10), (4.0, 19), (0, 19)], 40)
    resorte = manguera([(1.75 * math.cos(a), 1.75 * math.sin(a), 19.3 + 1.5 * a / (2 * math.pi)) for a in np.linspace(0, 10 * math.pi, 61)], 0.4, 8, 1.0)
    bobina = torneado([(5.5, 16.1), (9.3, 16.1), (9.3, 31.9), (5.5, 31.9)], 64) - une([torneado([(8.9, 17 + 2 * k), (9.6, 16.4 + 2 * k), (9.6, 17.6 + 2 * k)], 64) for k in range(8)])
    toma = mf.CrossSection.circle(1.4, 20).translate((6.75, t - 4.75)).revolve(56)     # junta tórica (12)
    fuelle = torneado([(6.25, 55.2), (10.6, 55.2), (11, 56), (11, 57), (8.6, 57.6), (8.6, 58.6), (11, 59.2), (11, 60.6), (10.6, 61.3), (6.25, 61.3)], 64)   # goma acanalada (13)
    asiento = torneado([(5.05, 5.1), (10.9, 5.1), (10.9, 6.9), (10.9, 12), (8.25, 12), (8.25, 7), (5.05, 6)], 64)                                          # aislador de abajo (11)
    # enchufe inclinado y, dentro, los dos contactos; el conector del cable entra en él
    gira = lambda m: m.translate((0, 0, -42.8)).rotate((20, 0, 0)).translate((0, 0, 42.8))
    boca = mf.Manifold.cube((13, 20, 11), True).translate((0, 17, 42.8)) - mf.Manifold.cube((10, 14, 8), True).translate((0, 22, 42.8))
    enchufe = gira(boca) + cil(10, 12.8, n=48).translate((0, 0, 37.1)) - cil(6.25, 60, n=64).translate((0, 0, 20)) + une([gira(mf.Manifold.cube((0.8, 9, 2.4), True).translate((k, 18, 42.8))) for k in (-2.5, 2.5)])
    conector = gira(mf.Manifold.cube((9.6, 11, 7.6), True).translate((0, 22, 42.8)) - une([mf.Manifold.cube((1.1, 14, 2.8), True).translate((k, 20, 42.8)) for k in (-2.5, 2.5)])
                    + mf.Manifold.cube((13, 8, 11), True).translate((0, 31.1, 42.8)) + mf.Manifold.cube((4, 9, 1.2), True).translate((0, 29, 49)))
    # pinza de chapa (9): horquilla en el cuello y dos patas que agarran el reborde de la copa del riel
    pata = lambda k: mf.Manifold.cube((7, 1.2, 11.6)).translate((-3.5, 14.0, 53.6)) + mf.Manifold.cube((7, 2.4, 1.2)).translate((-3.5, 12.8, 64.0))
    pinza = cil(9.5, 1.2, n=48).translate((0, 0, 53.6)) + mf.Manifold.cube((7, 30.4, 1.2)).translate((-3.5, -15.2, 53.6)) - cil(6.35, 9, n=48).translate((0, 0, 50)) - mf.Manifold.cube((14, 9.4, 9)).translate((0, -4.7, 50))
    pinza += pata(1) + pata(1).rotate((0, 0, 180))
    return fuera - hueco - camara, aguja + resorte, bobina, toma + fuelle + asiento, enchufe, conector, pinza


def inyeccion(boca=0.5):
    """Seis inyectores, dos rieles, el tubo que los une, la entrada, el regulador de presión y los cables, según las láminas 13A-286 y 13A-287."""
    p = {n: [] for n in ("inyectores", "nucleo_inyector", "bobinas_inyector", "gomas_inyector", "enchufes_inyector", "conectores_inyector", "sujetadores_inyector", "rieles", "cables_inyector", "tubos_gasolina")}
    t = []
    largo = np.linalg.norm(np.subtract(RIEL, PUNTA_INY))
    y0, z = RIEL
    piezas = inyector(boca)
    for l in (1, -1):
        xs = [en_motor(l, l * c, 0, 0)[0] for c in CILINDROS]
        y = l * y0
        x1, x2 = puntas_riel(l)
        riel = barra(10.5, x1, x2, y, z, 72)
        for a, c in ((x1, x1 + 8), (x2 - 8, x2)):
            riel += brida_riel(l, a, c) + barra(13, min(a, x2 - 16), max(c, x1 + 16), y, z, 72)
        for x in xs:
            a, u = eje_inyector(l, x)
            giro = 70 if l > 0 else -110
            for n, m, g in zip(("inyectores", "nucleo_inyector", "bobinas_inyector", "gomas_inyector", "enchufes_inyector", "conectores_inyector", "sujetadores_inyector"), piezas, (0, 0, 0, 0, giro, giro, 0)):
                p[n].append(a_lo_largo(m.rotate((0, 0, g)), a, u))
            riel += a_lo_largo(cil(12.2, 20, n=64).translate((0, 0, largo - 19.5)) + cil(12.75, 2, n=64).translate((0, 0, 61.6)), a, u)
        for xb, k in BRAZOS:
            if k == l:
                brazo = mf.Manifold.batch_hull([cil(9.5, 30, n=64).translate((xb, l * 64, 341)), cil(7, 18, n=48).translate((xb, y, 354))])
                hueco = cil(4.4, 80, n=32).translate((xb, l * 64, 320))
                riel = riel + brazo - hueco - cil(9, 20, n=48).translate((xb, l * 64, 371))
                p["gomas_inyector"].append(torneado([(4.45, 336.05), (9, 336.05), (9, 337.4), (7.6, 338), (7.6, 339), (9, 339.6), (9, 340.95), (4.45, 340.95)], 64).translate((xb, l * 64, 0)))     # aisladores (8)
                t.append(tor(8, 35, 15).translate((xb, l * 64, 336)))
        for x in xs:
            a, u = eje_inyector(l, x)
            riel -= a_lo_largo(cil(8.2, 12, n=64).translate((0, 0, largo - 19.6)) + cil(5.5, 12, n=48).translate((0, 0, largo - 9)), a, u)
        orejas = [barra(3.05, a, a + 10, y + k * l * OREJA[0], z + k * OREJA[1], 32) for k in (1, -1) for a in (x1 - 1, x2 - 9)]
        limpio = barra(6, x1 - 1, x2 + 1, y, z) + barra(9, x1 - 1, x1 + 10, y, z, 64) + barra(9, x2 - 10, x2 + 1, y, z, 64) + une(orejas)
        p["rieles"].append(riel - limpio)
    pegado = lambda l, x, s: [q.append(v) for q, v in ((p["tubos_gasolina"], espiga(l, x, s)[0]), (p["gomas_inyector"], espiga(l, x, s)[1]))] and t.extend(espiga(l, x, s)[2])
    # tubo que pasa la gasolina de un riel al otro (6)
    f1, f2 = puntas_riel(1)[0], puntas_riel(-1)[0]
    pegado(1, f1, -1)
    pegado(-1, f2, -1)
    cruce = [(f1 - 2, y0, z), (f1 - 13, y0, z), (-188, 38, 361), (-196, 24, 352), (-197, 8, 350), (-197, -8, 356), (-192, -26, 361), (-180, -40, 363), (-166, -y0, z), (f2 - 2, -y0, z)]
    pegado(1, puntas_riel(1)[1], 1)
    entrada = [(ENTRADA[0][0] + 2, *ENTRADA[0][1:])] + ENTRADA[1:]
    sigue = lambda q, d: [tuple(np.array(q[0], float) + (np.array(q[0], float) - np.array(q[1], float)) * d / np.linalg.norm(np.subtract(q[0], q[1])))] + q
    tubos = une(p["tubos_gasolina"]) + manguera(cruce, 5) + manguera(entrada, 5)
    tubos -= manguera(sigue(sigue(cruce, 16)[::-1], 16), 3.6, 20) + manguera(sigue(sigue(entrada, 16)[::-1], 8), 3.6, 20)
    p["tubos_gasolina"] = [tubos]
    # regulador (4): derecho, con la espiga a un lado, la cápsula arriba y el retorno abajo
    espi, aro, pernos = espiga(-1, puntas_riel(-1)[1], 1)
    p["gomas_inyector"].append(aro)
    t += pernos
    xr, yr = REGULADOR
    reg = espi + barra(8, 164.9, xr, yr, z, 64) + torneado([(0, 331), (7, 331), (8, 332), (8, 344), (13, 346), (13, 371), (18.5, 371.5), (18.5, 376.5), (16, 377), (14, 379), (14, 396), (12, 399), (2.6, 399), (2.6, 412), (3.1, 412.5), (2.4, 415), (0, 415)], 72).translate((xr, yr, 0))
    u = np.array([0.5, -math.sqrt(0.75), 0])
    pico = np.array([xr, yr, 338.0])
    reg += manguera([tuple(pico), tuple(pico + 26 * u)], 4, 24) + mf.Manifold.sphere(4.6, 24).translate(tuple(pico + 23 * u))
    reg -= barra(6, 150, xr, yr, z) + manguera([tuple(pico), tuple(pico + 40 * u)], 2.8, 20) + cil(4, 25, n=32).translate((xr, yr, 338)) + cil(1.4, 20, n=20).translate((xr, yr, 397))
    # cables de los inyectores (5): un ramal por riel y un enchufe detrás
    for l in (1, -1):
        yt, zt = l * 81, 352.0
        xs = [en_motor(l, l * c, 0, 0)[0] for c in CILINDROS]
        for x in xs:
            a, _ = eje_inyector(l, x)
            g, k = math.radians(70 if l > 0 else -110), math.radians(20)
            q = lambda r: np.array([-math.sin(g) * r * math.cos(k), math.cos(g) * r * math.cos(k), 42.8 + r * math.sin(k)])
            b = math.atan2(eje_inyector(l, x)[1][1], eje_inyector(l, x)[1][2])
            pon = lambda v: (a[0] + v[0], a[1] + v[1] * math.cos(b) + v[2] * math.sin(b), a[2] - v[1] * math.sin(b) + v[2] * math.cos(b))
            for d in (-1.6, 1.6):
                e = np.array([math.cos(g) * d, math.sin(g) * d, 0])
                fin = pon(q(44) + e)
                p["cables_inyector"].append(manguera([pon(q(33) + e), fin, (fin[0] - l * 6, l * 78, 350), (fin[0] - l * 16 + d, yt, zt)], 1.1, 8, 4))
        ini = min(xs) - 60 if l > 0 else min(xs) + 40
        cola = [(178, 81, 353), (196, 84, 353), (212, 84, 352.5)] if l > 0 else [(170, -81, 353), (184, -80, 362), (202, -72, 366), (213, -54, 364), (214, -30, 364), (213, 10, 364), (210, 55, 360), (207, 74, 354), (213, 81, 352.5)]
        p["cables_inyector"].append(manguera([(ini, yt, zt), (0, yt, zt), (150, yt, zt)] + cola, 3.6 if l > 0 else 3.4, 16))
    p["conectores_inyector"].append(mf.Manifold.cube((20, 18, 14), True).translate((222, 84, 352.5)) + mf.Manifold.cube((18, 21, 17), True).translate((240, 84, 352.5)) + mf.Manifold.cube((14, 6, 2), True).translate((230, 84, 361.7)))
    r = {n: une(v) for n, v in p.items()}
    r["cables_inyector"] -= r["conectores_inyector"]
    r["regulador"] = reg
    return {n: (m, set()) for n, m in r.items()}, t


# ---------- escape ----------

def eje_escape(l):
    """Ejes de los tres conductos y el colector: x, y, z, radio exterior."""
    s = 1 if l > 0 else -1
    if l > 0:
        xo, yo, zo, xs = 4, 286, 48, (87, -21, -129)
    else:
        xo, yo, zo, xs = 2, 236, 10, (-89, 19, 127)
    zc = zo + (52 if l > 0 else 67)
    d = lambda k: s * k
    y = lambda k: s * k
    r1 = [(xs[0], y(190), 169, 22), (xs[0], y(208), 158, 22), (xs[0] - d(5), y(yo - 48 if l > 0 else 222), 146, 23), (xo + (xs[0] - xo) * 0.45, y(yo - 17 if l > 0 else 232), zc + 25, 27), (xo + d(6), y(yo), zc - 6, 31)]
    r2 = [(xs[1], y(190), 169, 22), (xs[1], y(208), 158, 22), (xo + (xs[1] - xo) * 0.8, y(yo - 34 if l > 0 else 226), 141, 24), (xo + (xs[1] - xo) * 0.3, y(yo - 12 if l > 0 else 234), zc + 16, 29 if l > 0 else 30), (xo, y(yo), zc - 10, 31)]
    r3 = [(xs[2], y(190), 169, 22), (xs[2], y(210), 159, 22), (xs[2] + d(14), y(232), 153, 23), (xo - d(78), y(yo - 30 if l > 0 else 242), 143 if l > 0 else 146, 23 if l > 0 else 25), (xo - d(38), y(yo - 14 if l > 0 else 241), zc + (22 if l > 0 else 27), 26 if l > 0 else 28), (xo - d(8), y(yo), zc, 31)]
    bajo = [(xo, y(yo), zc + 8, 31), (xo, y(yo), zo + 24, 31), (xo, y(yo), zo - 6, 31)]
    return [curva(r, 4) for r in (r1, r2, r3)] + [np.array(bajo, float)], (xo, y(yo), zo)


# por dónde pasa la cara de fuera de cada protector (y, z), del corte 11E-7
PROTECTOR = {1: [(150, 250), (229, 204), (270, 180), (300, 143), (319, 129), (324, 108), (324, 0), (150, 0)], -1: [(-150, 252), (-223, 211), (-255, 195), (-273, 184), (-282, 165), (-282, -40), (-150, -40)]}


def dbrida_escape(X, Z, borde):
    d = np.float32(1e9)
    for c in CILINDROS:
        d = suave(d, np.hypot(np.maximum(np.abs(X - c) - 11, 0), Z - 30) - 15 - borde, 4)
    for a, z0, _ in ESPARRAGOS:                                           # orejas en triángulo macizo hasta la franja de las bocas (fotos)
        d = suave(d, dtubo((X, 0 * X, Z), np.array([(a, 0, z0, 4 + borde), (a, 0, 30, 14 + borde)])), 6)
    return suave(d, dcuadro(X, Z - 28, 150, 4 + borde, 4), 6)


def escapes():
    p, t, protec, postes = {}, [], [], []
    from frente_6g72 import contorno
    for l in (1, -1):
        ejes, (xo, yo, zo) = eje_escape(l)
        loc = a_culata(l)
        Yl = tuple(sorted((l * 180, l * 326)))
        lim = ((-205, 205), Yl, (zo - 8, 226))

        def brida(x, y, z):
            X, Y, Z = loc(x, y, z)
            return dprisma(dbrida_escape(X, Z, 7), Y, 85, 101, 1.5)
        cuerpo = lambda x, y, z, e: dtubo((x, y, z), e)
        mas = [(brida, 6)] + [(lambda x, y, z, e=e: cuerpo(x, y, z, e), 12) for e in ejes]
        mas.append((lambda x, y, z: dprisma(suave(np.hypot(x - xo, y - yo) - 40, np.hypot(np.abs(x - xo) - 48, y - yo) - 13, 26), z, zo - 5, zo + 11, 1.5), 5))
        def funda(p):                                                     # cara de fuera del protector
            d = dtubo(p, ejes[0])
            for e in ejes[1:]:                                            # el último es la salida: la chapa llega hasta la brida (fotos)
                d = suave(d, dtubo(p, e), 30)
            return -suave(14 - d, -dpoligono(p[1], p[2], PROTECTOR[l]), 6)        # a 14 del múltiple, sin pasar del dibujo
        patas = []                                                        # postes roscados que llegan al protector
        # delantero, dos: arriba y abajo a la derecha (foto); trasero, tres: arriba, en la punta y abajo junto a la brida (15-26 y foto)
        donde = [(ejes[0][12][:3], (0, 0.5, 0.866)), (ejes[2][18][:3], (-0.1, 0.9, 0.45))] if l > 0 else [(ejes[0][12][:3], (0, -0.7, 0.7)), (ejes[2][6][:3], (0, -0.5, 0.866)), ((xo, yo, 48), (0.75, -0.66, 0.02))]
        for a, u in donde:
            a, u = np.array(a, float), np.array(u) / np.linalg.norm(u)
            alto = next(k for k in np.arange(20, 90, 0.25) if funda([np.array([[v]]) for v in a + u * k]).item() >= -2.2)
            patas.append((a + u * alto, u))
            mas.append((lambda x, y, z, a=a, u=u, alto=alto: dtubo((x, y, z), np.array([(*(a + u * 15), 8), (*(a + u * (alto - 2)), 7)])), 5))
        menos = [(lambda x, y, z, e=e: dtubo((x, y, z), e - np.array([0, 0, 0, 5.0])), 3) for e in ejes]
        m = fragua(1.35, lim, mas, menos)
        corte = [cu.montar(mf.Manifold.cube((500, 60, 300)).translate((-250, 29, -150)), l), mf.Manifold.cube((600, 400, 40)).translate((-300, l * 260 - 200, zo - 40)), cil(26, 40, n=128).translate((xo, yo, zo - 10))]
        corte += [cu.montar((cil(5.6, 60, n=32) + cil(10.6, 24, n=48).translate((0, 0, 12.6))).rotate((-90, 0, 0)).translate((a, 88.4, z0)), l) for a, z0, _ in ESPARRAGOS]
        corte += [cil(5.3, 40, n=32).translate((xo + s * 48, yo, zo - 10)) for s in (-1, 1)] + [cil(12, 40, n=48).translate((xo + s * 48, yo, zo + 11)) for s in (-1, 1)]
        corte += [a_lo_largo(rosca(6, 1, 12), a, u) + a_lo_largo(cil(12, 14, n=48), a, u) for a, u in patas]
        n = "" if l > 0 else "_2"
        pieza, crudo = corta(m, corte)
        p[f"escape{n}"] = (pieza, crudo)
        s = contorno(lambda X, Z: dbrida_escape(X, Z, 5.5), (-185, 185), (0, 80)) - une2([contorno(lambda X, Z, c=c: np.hypot(np.maximum(np.abs(X - c) - 11, 0), Z - 30) - 13.5, (c - 40, c + 40), (0, 60)) for c in CILINDROS] +
                                                                                      [mf.CrossSection.circle(5.6, 32).translate((a, z0)) for a, z0, _ in ESPARRAGOS])
        p[f"junta_escape{n}"] = (cu.montar(mf.Manifold.extrude(s, 0.9).rotate((90, 0, 0)).translate((0, 88.95, 0)), l), set())
        t += [cu.montar(tuerca(10, 5.1).rotate((-90, 0, 0)).translate((a, 101.05, z0)), l) for a, z0, _ in ESPARRAGOS]
        for s in (-1, 1):                                                 # espárragos de la brida de salida, hacia abajo
            t.append(cil(5, 46, n=40).translate((xo + s * 48, yo, zo - 34)) + (mf.Manifold.extrude(mf.CrossSection.circle(17 / math.sqrt(3), 6), 6) + cil(10.5, 1.5, n=48)).translate((xo + s * 48, yo, zo + 11.05)))
        # protector de calor: chapa de 2,2 que baja cerrada por fuera hasta la brida; el delantero acaba antes del alternador (fotos)
        fin = -94 if l > 0 else -150
        n2 = fragua(1.5, ((fin, 150), tuple(sorted((l * 180, l * (yo * l + 72)))), (zo + 14, 212)), [(lambda x, y, z: np.maximum(np.abs(funda((x, y, z)) + 1.1) - 1.1, np.maximum(np.minimum(114 - loc(x, y, z)[1], l * (yo - y) - 4), zo + 14 - z)), 0.5)])
        n2 -= une([cil(13, 40, n=48).translate((xo + s * 48, yo, zo)) for s in (-1, 1)])
        patas = [k for k in patas if k[0][0] > fin]
        n2 = n2 - une([a_lo_largo(cil(3.4, 40, n=24).translate((0, 0, -20)), a, u) for a, u in patas]) - pieza - une([cu.montar(cil(11, 42, n=40).rotate((-90, 0, 0)).translate((a, 88, z0)), l) for a, z0, _ in ESPARRAGOS])
        n2 = max(n2.decompose(), key=lambda k: k.volume())
        protec.append(n2)
        t += [a_lo_largo(tor(6, 2.45, 12), a, u) for a, u in patas]
        orejas = une([a_lo_largo((cil(11, 2.3, n=48) - cil(3.3, 9, n=24).translate((0, 0, -3))).translate((0, 0, 0.1)), a, u) for a, u in patas])
        protec[-1] = protec[-1] + orejas - pieza - une([a_lo_largo(cil(9, 20, n=48).translate((0, 0, 2.42)), a, u) for a, u in patas])
        p[f"protector{n}"] = (protec[-1], set())
    return p, t


# ---------- agua ----------

BOCA_TUBO = (0.0, 187.0)


def agua():
    """Tubo de entrada con su curva, caja del termostato entre las dos culatas, tapa con la toma del radiador y cuello del tapón."""
    e = curva([(-184, -11.9, 186.3), (-176, -11.9, 186.3), (-168, -11.9, 186.3), (-160, -11.9, 186.3), (-136, -6, 186.6), (-112, 0, 187), (-60, 0, 187), (60, 0, 187), (202, 0, 187)], 5)      # 14-11 y dos fotos ponen la curva más atrás; con este valle el tubo no cabe a y -11.9
    tubo = lambda r: une([mf.Manifold.batch_hull([hacia_x(cil(r, 0.02, n=72), 1).translate(tuple(a)), hacia_x(cil(r, 0.02, n=72), 1).translate(tuple(c))]) for a, c in zip(e, e[1:])])
    t1 = tubo(17.2) - tubo(14.9)
    aros = []
    for x, (y, z) in ((-177, (-11.9, 186.3)), (195, (0, 187))):
        t1 -= barra(20, x - 1.7, x + 1.7, y, z) - barra(15.75, x - 3, x + 3, y, z)
        aros.append(hacia_x(mf.CrossSection.circle(0.78, 20).translate((16.54, 0)).revolve(128).scale((1, 1, 1.7)), 1).translate((x, y, z)))
    # pie: sale de encima del tubo, salta la pared del bloque y baja al machón de la cara trasera de la culata derecha (14-11; 97 mm en la foto)
    pie, ojo = [], (108.6, 184.05)
    losa_ = lambda x1, x2, y1, y2, z1, a=3: mf.Manifold.cube((x2 - x1, y2 - y1, a)).translate((x1, y1, z1))
    lomo, codo, hoja = losa_(163, 183, 27, 29, 219), losa_(179.5, 188, 50, 52, 219), lambda y, z, alto: losa_(179.5, 182.5, y, y + 2, z, alto)
    pie = [mf.Manifold.batch_hull(k) for k in ([losa_(142, 171, 7, 11, 200), lomo], [lomo, codo], [codo, losa_(179.5, 188, 90, 92, 219)], [hoja(78, 200, 22), hoja(94, 200, 22)], [hoja(82, 200, 4), hoja(94, 200, 4), barra(8.5, 179.5, 182.5, *ojo)])]
    pie.append(barra(8.5, 169.05, 181, *ojo))                             # separador: el tornillo de 24 del foro da esta altura
    pie.append((barra(19.6, 142, 171, 0, 187) - barra(17, 130, 180, 0, 187)) ^ mf.Manifold.cube((60, 30, 40)).translate((130, -18, 196)))
    oreja_r = en_motor(1, 188, 0, 20)
    t1 += une(pie) - barra(4.4, 160, 190, *ojo) - barra(10.5, 160, 190, oreja_r[1], oreja_r[2]) - barra(14.9, 130, 190, 0, 187)
    pr, pl = en_motor(1, 188, 0, 49), en_motor(-1, -188, -10, 49)
    ca, ra = np.array([232.0, 0, 228.0]), 33
    der = curva([(pr[0] - 4, pr[1], pr[2], 20), (pr[0] + 22, pr[1] - 4, pr[2], 20), (214, 88, 232, 20), (228, 48, 231, 22), (232, 8, 228, 26)], 5)
    izq = curva([(pl[0] - 4, pl[1], pl[2], 20), (pl[0] + 15, pl[1] + 4, pl[2], 20), (232, -84, 233, 20), (234, -46, 231, 22), (232, -8, 228, 26)], 5)
    bajo = curva([(196, 0, 187, 23), (212, 0, 187, 23), (226, 0, 190, 24), (234, 0, 206, 26), (234, 0, 224, 28)], 4)
    lim = ((160, 262), (-166, 172), (158, 296))
    un = np.array([0, 0.5, 0.866])

    def oreja(l, c):
        loc = a_culata(l)

        def f(x, y, z):
            X, Y, Z = loc(x, y, z)
            y0 = cu.BOCA[l]
            return dprisma(suave(np.hypot(Y - y0, Z - 49) - 21, np.hypot(Y - y0, np.abs(Z - 49.5) - 29.5) - 9.5, 14), x, c - 3, c + 11, 1.5)
        return f
    mas = [(lambda x, y, z: dtubo((x, y, z), der), 8), (lambda x, y, z: dtubo((x, y, z), izq), 8), (lambda x, y, z: dtubo((x, y, z), bajo), 8), (oreja(1, pr[0]), 5), (oreja(-1, pl[0]), 5),
           (lambda x, y, z: dprisma(np.hypot(y, z - ca[2]) - ra - 4, x, 211.5, 253, 3), 8), (lambda x, y, z: dprisma(dcuadro(x - 232, y, 20, 32, 10), z, 246, 268, 2), 8)]
    TRES = [(39 * math.cos(a), ca[2] + 39 * math.sin(a)) for a in np.radians((180, 55, 305))]
    mas += [(lambda x, y, z, k=k: dprisma(np.hypot(y - k[0], z - k[1]) - 8.5, x, 232, 253, 2), 5) for k in TRES]
    sondas = [((222, 62, 246), (0.0, 0.2, 0.98)), ((226, 88, 246), (0.0, 0.1, 0.99)), ((234, -64, 248), (0.1, -0.1, 0.99))]
    mas += [(lambda x, y, z, a=a, u=u: dtubo((x, y, z), np.array([(*(np.array(a) - np.array(u) * 6), 10.5), (*(np.array(a) + np.array(u) * 10), 10)])), 5) for a, u in sondas]
    mas += [(lambda x, y, z, e=e: dtubo((x, y, z), e), k) for a, c in AGUA_TERMOSTATO for e, k in espiga_manguera(np.add(a, np.subtract(c, a) * 0.3), c)]
    menos = [(lambda x, y, z, e=e: dtubo((x, y, z), e - np.array([0, 0, 0, 5.0])), 2) for e in (der, izq, bajo[6:])]
    menos.append((lambda x, y, z: dprisma(np.hypot(y, z - ca[2]) - 25.5, x, 215.5, 270, 2), 2))
    m = fragua(1.2, lim, mas, menos)
    corte = [mf.Manifold.cube((60, 120, 200)).translate((pr[0] - 59.1, 70, 130)), mf.Manifold.cube((60, 120, 200)).translate((pl[0] - 59.1, -190, 130)), mf.Manifold.cube((5, 16, 24)).translate((166.3, 102, 196)), mf.Manifold.cube((60, 140, 200)).translate((252, -70, 130))]
    corte += [barra(17.35, 150, 208, 0, 187, 96), barra(13, 206, 226, 0, 187, 64), cil(15, 60, n=72).translate((232, 0, 232)), mf.Manifold.cube((60, 90, 60)).translate((202, -45, 267))]
    corte += [hacia_x(rosca(8, 1.25, 16), 1).translate((252, *k)) for k in TRES] + [rosca(8, 1.25, 16).translate((232, s * 24, 267)) for s in (-1, 1)]
    corte += [a_lo_largo(cil(15, 30, n=48), np.array(a) + np.array(u) * 9, np.array(u)) for a, u in sondas]
    fija = [hacia_x(tor(8, 13.5, 11), 1).translate((169, *ojo))]
    for l, q in ((1, pr), (-1, pl)):
        for z0 in (20, 79):
            a = en_motor(l, l * 188, cu.BOCA[l], z0)
            corte += [barra(4.4, a[0] - 20, a[0] + 30, a[1], a[2], 32), barra(9.6, a[0] + 11, a[0] + 60, a[1], a[2], 48)]
            fija.append(cu.montar(hacia_x(tor(8, 11, 10), l).translate((l * 188, cu.BOCA[l], z0)), l))
        corte.append(barra(15, q[0] - 10, q[0] + 14, q[1], q[2], 72))
    corte += [a_lo_largo(rosca(12, 1.25, 18), np.array(a) + np.array(u) * 9, np.array(u)) for a, u in sondas]
    corte += [dirige(cil(3.1, 50, n=32), np.add(c, np.subtract(c, a) * 0.05), np.subtract(a, c).astype(float)) for a, c in AGUA_TERMOSTATO]
    caja = corta(m, corte)
    # termostato y su tapa, con la boca de manguera de lado
    # termostato de cera: plato con asiento, válvula cerrada, puente de arriba con la aguja, cápsula, resorte y puente de abajo; la purga, arriba. TAMA WV56MC (MD164541/D25017, size.name): plato 56, cuerpo 43, alto 43, platillo de derivación 28; el resto, estimado
    pieza = lambda perfil, n=72: hacia_x(torneado(perfil, n), 1).translate((0, 0, 228))
    termo = pieza([(18.4, 247), (21.5, 247), (21.5, 252.1), (28, 252.1), (28, 254), (17, 254), (17, 249.5), (18.4, 249.4)], 96) + pieza([(0, 247.6), (18.5, 247.6), (18.5, 249.6), (9, 251), (0, 251)])
    termo += pieza([(0, 228), (5, 228), (6.5, 229.5), (6.5, 239), (8, 240), (8, 247.7), (0, 247.7)], 48) + barra(1.9, 250, 261, 0, 228, 24)
    for s in (-1, 1):
        termo += mf.Manifold.batch_hull([mf.Manifold.cube((1.6, 1.6, 7), True).translate(k) for k in ((253.2, s * 18.6, 228), (260.2, s * 7, 228))])
        termo += mf.Manifold.batch_hull([mf.Manifold.cube((1.6, 1.6, 6), True).translate(k) for k in ((250.4, s * 18.4, 228), (234, s * 16.5, 228))]) + mf.Manifold.cube((1.6, 12, 6), True).translate((234, s * 11.8, 228))
    termo += mf.Manifold.cube((1.6, 17, 7), True).translate((260.4, 0, 228)) + barra(8.4, 233.2, 234.8, 0, 228, 48) - barra(1.5, 251, 256, 0, 252.2, 24) + barra(1.2, 249.5, 255.4, 0, 252.2, 24) + barra(2.2, 254.05, 255.4, 0, 252.2, 24)
    termo += pieza([(0, 218.2), (14, 218.2), (14, 219.8), (0, 219.8)]) + barra(2.5, 219, 229, 0, 228, 24)      # platillo que cierra la derivación al abrir
    paso_, vueltas = [], 4.5
    for g in np.arange(0, 360 * vueltas + 1, 15):
        r, a = 14.2 - 3.4 * g / (360 * vueltas), math.radians(g)
        paso_.append((246.5 - 11.2 * g / (360 * vueltas), r * math.cos(a), 228 + r * math.sin(a)))
    termo += manguera(paso_, 1.1, 10, 2)
    termo += manguera([(220.4 + 12.2 * g / 1080, (11.5 - 4.5 * g / 1080) * math.cos(math.radians(g)), 228 + (11.5 - 4.5 * g / 1080) * math.sin(math.radians(g))) for g in range(0, 1081, 15)], 0.8, 10, 2)
    toma = curva([(260, 0, 228, 30), (270, 5, 227, 28), (276, 26, 224, 22), (277, 52, 220, 19.5), (277, 94, 213, 19.5)], 5)      # sale hacia la bancada derecha y cae un poco (fotos)
    tapa = fragua(1.2, ((248, 306), (-60, 106), (172, 286)), [(lambda x, y, z: dtubo((x, y, z), toma), 8), (lambda x, y, z: dprisma(suave(np.hypot(y, z - 228) - 35, np.min([np.hypot(y - k[0], z - k[1]) - 9 for k in TRES], axis=0), 14), x, 250, 263, 2), 6),
                                                                                    (lambda x, y, z: dtubo((x, y, z), np.array([(277, 86, 214.4, 21), (277, 89, 213.9, 21)])), 1)],
                  [(lambda x, y, z: dtubo((x, y, z), toma - np.array([0, 0, 0, 4.0])), 2)])
    tapa, crudo2 = corta(tapa, [mf.Manifold.cube((40, 200, 200)).translate((212.1, -110, 130)), barra(28.3, 240, 254.4, 0, 228, 96), a_lo_largo(cil(30, 40), np.array([277, 98.0, 212.3]), np.array([0, 0.986, -0.167]))] +
                         [barra(4.4, 240, 320, *k, 32) for k in TRES] + [barra(8.6, 263, 330, *k, 48) for k in TRES])
    fija += [hacia_x(tor(8, 11, 16), 1).translate((252, *k)) for k in TRES]
    # cuello de salida al radiador, con su tapón de presión
    cuello = fragua(1.2, ((204, 262), (-40, 92), (264, 356)), [(lambda x, y, z: dtubo((x, y, z), np.array([(232, 0, 270, 21), (232, 0, 338, 17)])), 4), (lambda x, y, z: dprisma(np.hypot(x - 232, y) - 25, z, 334, 345, 2), 3),
                                                               (lambda x, y, z: dprisma(suave(np.hypot(x - 232, y) - 22, np.hypot(x - 232, np.abs(y) - 24) - 10, 12), z, 265, 277, 1.5), 4),
                                                               (lambda x, y, z: dtubo((x, y, z), np.array([(232, 0, 302, 18), (236, 76, 317, 17.5)])), 6), (lambda x, y, z: dtubo((x, y, z), np.array([(232, 0, 330, 5), (232, -34, 336, 4)])), 3)],
                    [(lambda x, y, z: dtubo((x, y, z), np.array([(232, 0, 262, 15), (232, 0, 360, 14)])), 2), (lambda x, y, z: dtubo((x, y, z), np.array([(232, 0, 302, 14), (236, 90, 319.8, 14)])), 2)])
    cuello = corta(cuello, [cil(40, 30).translate((232, 0, 345)), mf.Manifold.cube((90, 160, 40)).translate((190, -60, 228.0)), a_lo_largo(cil(40, 40), np.array([236, 80.0, 317.8]), np.array([0, 0.981, 0.194]))] + [cil(4.4, 40, n=32).translate((232, s * 24, 260)) for s in (-1, 1)] +
                   [cil(9.6, 11.5, n=48).translate((232, s * 24, 277)) for s in (-1, 1)])
    fija += [tor(8, 10, 16).translate((232, s * 24, 267)) for s in (-1, 1)]
    tapon = torneado([(0, 345.1), (27, 345.1), (28, 346), (28, 352), (25, 354), (12, 355.5), (0, 355.5)], 96) + mf.Manifold.extrude(mf.CrossSection.batch_hull([mf.CrossSection.circle(8, 32).translate((s * 27, 0)) for s in (-1, 1)]), 5).translate((0, 0, 346))
    sens, ench = [], []
    for k, (a, u) in enumerate(sondas):
        a, u = np.array(a), np.array(u)
        sens.append(a_lo_largo(perno(12, 1.25, 18, 0.05, -15) + mf.Manifold.extrude(mf.CrossSection.circle(19 / math.sqrt(3), 6), 8), a + u * 9, u))
        ench.append(a_lo_largo(cil(7, 13, n=48).translate((0, 0, 8.05)) + mf.Manifold.cube((14, 10, 12), True).translate((0, 0, 24)) if k else cil(2.5, 14, n=24).translate((0, 0, 8.05)), a + u * 9, u))
    return {"tubo_agua": (t1, set()), "juntas_tubo": (une(aros), set()), "caja_termostato": caja, "termostato": (termo, set()), "tapa_termostato": (tapa, crudo2), "cuello_agua": cuello, "tapon_agua": (tapon.translate((232, 0, 0)), set()),
            "sensores_agua": (une(sens), set()), "enchufes_agua": (une(ench), set())}, fija


# ---------- encendido ----------

def encendido():
    """Bujías, capuchones, cables por el canal de cada tapa y las tres bobinas en fila tras la culata derecha."""
    metal, loza, goma, cables = [], [], [], []
    TORRES = [(232, -42 + 56 * j + 28 * i) for i in range(2) for j in range(3)]      # x, y en la culata derecha; dos por bobina
    # torres desde la pared: 1, 4, 2, 5, 3, 6, porque cada bobina da chispa a dos cilindros a la vez (1-4, 2-5, 3-6)
    # https://supercar-engineering.com/rubberducky/3S/Maint/All/Plugs/index.html (1995 sin turbo)
    ORDEN = (1, 4, 2, 5, 3, 6)
    CARRIL = {1: -17, 5: 0, 3: 17, 4: -17, 2: 17, 6: 0}                    # por dónde pasa el cable en el canal de la tapa, a un lado de los otros capuchones
    for l in (1, -1):
        for c in CILINDROS:
            n = 2 * sorted(CILINDROS, reverse=en_motor(l, 1, 0, 0)[0] < en_motor(l, 0, 0, 0)[0]).index(c) + (1 if l > 0 else 2)
            k = ORDEN.index(n)
            k = k % 2 * 3 + k // 2
            i = (4, 6, 2).index(n) if l < 0 else (1, 5, 3).index(n)
            b1 = cil(6.0, 21, n=48).translate((0, 0, 15.2))
            b1 += torneado([(0, 36.05), (10.4, 36.05), (10.4, 38), (9, 39), (9, 40), (0, 40)]) + mf.Manifold.extrude(mf.CrossSection.circle(16 / math.sqrt(3), 6), 10).translate((0, 0, 40)) + torneado([(0, 50), (8, 50), (6.5, 55), (0, 55)])
            b1 += cil(1.3, 3).translate((0, 0, 12.3)) + mf.Manifold.cube((1.6, 7, 1.6), True).translate((0, 2.5, 9.9)) + mf.Manifold.cube((1.6, 1.6, 6), True).translate((0, 5.4, 12.6))
            loza.append(cu.montar(torneado([(0, 55.05), (5.2, 55.05), (5.2, 61), (4.6, 62), (4.6, 63.5), (5.2, 64.5), (4.6, 66), (4.2, 78), (0, 78)]).translate((c, 0, 0)), l))
            metal.append(cu.montar((b1 + torneado([(0, 78.05), (3, 78.05), (3.2, 80), (3.2, 84), (0, 84)], 32)).translate((c, 0, 0)), l))
            capucha = torneado([(5.4, 60), (9.5, 60), (9.5, 118), (10.3, 122), (10.3, 150), (13, 153), (13, 157.6), (20, 157.6), (20.5, 159), (20.5, 162), (15, 164), (12, 172), (9, 176), (0, 176), (0, 85), (5.4, 85)], 72) + \
                cil(7, 24, n=40).rotate((0, 90 * l, 0)).translate((0, 0, 168))
            goma.append(cu.montar(capucha.translate((c, 0, 0)), l))
            # el cable sale del capuchón hacia atrás por el canal de la tapa y sube a la bobina
            y = CARRIL[n]
            q = [(c + l * 23, 0, 168), (c + l * 34, y * 0.6, 168 + 2)]
            q += [(c + l * 50, y, 170)] + [(x * l, y, 170) for x in range(int(l * c + 80), 190, 45)] + [(l * 196, y, 172)]
            v = [tuple(en_motor(l, *a)) for a in q]
            xt, yt = TORRES[k]
            if l > 0:
                v += [tuple(en_motor(1, *a)) for a in ((206, y * 0.7 + yt * 0.3, 190), (216, yt - 4, 214 + 3 * i), (xt, yt, 206), (xt, yt, 190))]
            else:
                v += [(240 + 8 * i, -174, 326 - 8 * i), (246 + 8 * i, -125, 316), (252 + 8 * i, -60, 336), (256 + 8 * i, 20, 377)] + [tuple(en_motor(1, *a)) for a in ((xt + 14 + 5 * i, yt - 26, 214 + 4 * i), (xt + 2, yt - 6, 218), (xt, yt, 206), (xt, yt, 190))]
            cables.append(manguera(v, 3.5, 16, 4))
    # cada bobina asoma por su ventana del soporte y lleva dos torres; debajo, el enchufe
    tres = [-28 + 56 * j for j in range(3)]
    en = lambda m: cu.montar(m, 1)
    bobina = une([mf.Manifold.cube((10, 44, 44), True).translate((212.5, y0, 106)) + mf.Manifold.cube((12, 50, 60), True).translate((222.2, y0, 112)) for y0 in tres])
    bobina += une([cil(7, 8, n=48).translate((x + 3, y0 + 14, 81)) + cil(8.6, 14.1, n=48).translate((x + 3, y0 + 14, 67)) + mf.Manifold.cube((6, 22, 10), True).translate((x - 5, y0 + 4, 88)) for x, _ in TORRES[:1] for y0 in tres])      # enchufe redondo bajo la torre
    bobina += une([barra(4.2, 228, 231, y0, z0, 32) for y0 in tres for z0 in (88.5, 136)])      # tornillos de cada bobina
    bobina += une([cil(9, 92, 8.4, 48).translate((x, y0, 88)) + mf.Manifold.sphere(9, 48).translate((x, y0, 88)) for x, y0 in TORRES])
    funda = torneado([(8.75, 158), (11, 158), (11, 184), (9.5, 192), (6, 200), (0, 200), (0, 180.2), (8.75, 180.2)], 48)
    funda = une([funda.translate((x, y0, 0)) for x, y0 in TORRES])
    # soporte: chapa negra con tres ventanas y reborde, en dos machones del extremo de la culata
    apoyo = [(-80, 98), (80, 98)]
    borde = mf.CrossSection([[(-88, 78), (-88, 118), (-66, 146), (112, 146), (136, 122), (136, 84), (122, 72), (-74, 72)]]).offset(-5).offset(5, mf.JoinType.Round, quality=32)
    lado = lambda s, e, x0: mf.Manifold.extrude(s, e).transform(np.array([[0, 0, 1, x0], [1, 0, 0, 0], [0, 1, 0, 0]]))
    placa = lado(borde, 2.5, 213.4) + lado(borde - borde.offset(-2.5), 11, 205) - une([mf.Manifold.cube((40, 45, 45), True).translate((213, y0, 106)) for y0 in tres])
    placa += une([barra(9, 188.05, 215.9, *p) for p in apoyo]) - une([barra(4.4, 180, 240, *p, 32) for p in apoyo])
    t = [en(hacia_x(tor(8, 27.9, 11), 1).translate((188, *p))) for p in apoyo]
    bobina -= une([barra(11, 215.9, 260, *p) + barra(9.05, 180, 215.95, *p) for p in apoyo]) + placa
    # cables de los tres enchufes hasta el conector cuadrado que cuelga a un lado
    xc = TORRES[0][0]
    for k, y0 in enumerate(tres):
        cables.append(en(manguera([(xc + 5, y0 + 14, 69), (xc + 6, y0 + 16, 61), (xc + 13, y0 + 26, 57 - 4 * k), (xc + 14, y0 + 44, 57 - 5 * k), (xc + 12, 112, 60 - 5 * k), (xc + 8, 126, 60 - 5 * k)], 2.2, 12, 6)))
    bobina += mf.Manifold.cube((16, 26, 20), True).translate((xc + 8, 136, 55)) + mf.Manifold.cube((20, 5, 24), True).translate((xc + 8, 128, 55)) - mf.Manifold.cube((12, 16, 16), True).translate((xc + 8, 145, 55))
    bobina, funda, placa = en(bobina), en(funda - bobina), en(placa)
    goma = une(goma)
    return {"bujias": (une(metal), set()), "loza_bujias": (une(loza), set()), "capuchones": (goma + funda, set()), "cables_bujia": (une(cables) - goma - funda - bobina, set()), "bobina": (bobina, set()), "soporte_bobina": (placa, set())}, t


def varilla():
    """Varilla del aceite con su guía, al lado derecho (11E-7)."""
    q = [(128, 100, 1), (128, 113.25, 14), (128, 126.5, 27), (128, 139.75, 40), (124, 153, 53), (90, 172, 62), (40, 190, 70), (-20, 208, 72), (-66, 252, 80), (-74, 308, 106), (-56, 319, 150), (-44, 317, 200), (-40, 309, 252)]
    x = -46.0                                                             # la boca cruza por delante del protector, a x -40 (dos fotos)
    guia = manguera(q, 5, 24, 5) + a_lo_largo(cil(7, 10, n=40), np.array([x + 6, 309, 246.0]), np.array([0, -0.12, 0.99]))
    asa = manguera([(x + 6, 307, 256), (x + 6, 304, 284), (x + 6, 303, 300), (x + 6, 312, 312), (x + 6, 303, 322), (x + 6, 294, 312), (x + 6, 302, 300)], 2.4, 16, 6) + a_lo_largo(cil(6, 7, n=40), np.array([x + 6, 307, 256.2]), np.array([0, -0.12, 0.99]))
    return {"guia_varilla": (guia, set()), "varilla": (asa - guia, set())}, []


GRUPOS = {"inferior": multiple_inferior, "pleno": pleno, "mariposa": mariposa, "inyeccion": inyeccion, "escapes": escapes, "agua": agua, "encendido": encendido, "varilla": varilla}


def piezas(*grupos):
    p, t = {}, []
    for g in grupos or GRUPOS:
        d, k = GRUPOS[g]()
        p.update(d)
        t += k
    if t:
        p["tornillos_exterior"] = (une(t), set())
    for n, (m, _) in p.items():
        assert m.status() == mf.Error.NoError and m.volume() > 0, n
    return p


NEGRO = ("mate", "#17181a", 0.55)
MATERIAL = {"multiple_inferior": ("acero", "#b4b2ad", 0.4), "multiple_inferior*": ("mate", "#a3a29e", 0.5), "juntas_admision": ("mate", "#2b2c2e", 0.5), "pleno": NEGRO, "pleno*": ("mate", "#1d1e20", 0.6), "rotulo_pleno": ("acero", "#c9c8c4", 0.3),
            "tapa_pleno": ("mate", "#a9a8a3", 0.42), "motor_admision": ("mate", "#1d1e20", 0.5), "tirante_pleno": ("acero", "#6f6c66", 0.45), "cuerpo_mariposa": ("mate", "#a9a8a3", 0.42), "caja_ralenti": ("mate", "#a9a8a3", 0.42), "mariposa": ("acero", "#b9a878", 0.35), "disco_mariposa": ("laton", "#a08a52", 0.35), "cera_ralenti": ("laton", "#a08a52", 0.35), "resorte_mariposa": ("acero", "#6f6c66", 0.4), "sensor_mariposa": NEGRO,
            "motor_ralenti": NEGRO, "junta_ralenti": NEGRO, "cable_acelerador": NEGRO, "aguja_ralenti": ("acero", "#a9a69f", 0.3), "alma_acelerador": ("acero", "#a9a69f", 0.3), "tornillos_mariposa": ("acero", "#b9a878", 0.35), "soporte_acelerador": ("acero", "#6f6c66", 0.45),
            "junta_mariposa": NEGRO, "inyectores": ("acero", "#a9a69f", 0.3), "enchufes_inyector": ("mate", "#3a4046", 0.5), "gomas_inyector": ("goma", "#151413", 0.7), "rieles": ("acero", "#b9b7b1", 0.35), "regulador": ("acero", "#b09a5c", 0.35),
            "tubos_gasolina": ("acero", "#8d8a83", 0.35), "sensores_agua": ("laton", "#a5946a", 0.4), "enchufes_agua": ("mate", "#3a4046", 0.5), "tubo_agua": ("acero", "#a5a39d", 0.35), "juntas_tubo": ("goma", "#1a1a1c", 0.6),
            "termostato": ("laton", "#a5946a", 0.4), "tapon_agua": ("acero", "#9b9993", 0.3), "bujias": ("acero", "#b9b7b1", 0.3), "loza_bujias": ("mate", "#eceae4", 0.25), "capuchones": ("goma", "#151413", 0.65), "cables_bujia": ("goma", "#34373a", 0.5),
            "bobina": NEGRO, "soporte_bobina": NEGRO, "guia_varilla": ("acero", "#6f6b62", 0.5), "varilla": ("mate", "#e4dcc8", 0.4), "tornillos_exterior": ("acero", "#8d8a83", 0.35)}
for _n in ("caja_termostato", "tapa_termostato", "cuello_agua"):
    MATERIAL.update({_n: ("acero", "#b4b2ad", 0.4), _n + "*": ("mate", "#a3a29e", 0.5)})
for _n in ("", "_2"):
    MATERIAL.update({"escape" + _n: ("acero", "#7a6a5c", 0.5), f"escape{_n}*": ("mate", "#5c4538", 0.75), "junta_escape" + _n: ("acero", "#8d8a83", 0.45), "protector" + _n: ("acero", "#a9a7a1", 0.4)})


if __name__ == "__main__":
    for _g in sys.argv[1:] or GRUPOS:
        _p = piezas(_g)
        for _n, (_m, _) in _p.items():
            print(_g, _n, _m.num_tri(), "triángulos", round(_m.volume() / 1000, 1), "cm3", len(_m.decompose()), [round(v) for v in _m.bounding_box()], flush=True)
        for _c in choques(_p):
            print("CHOQUE", *_c, flush=True)
