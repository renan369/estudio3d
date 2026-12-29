"""Bloque 6G72 con aspecto de fundición real: formas fundidas entre sí, mecanizado exacto y roscas helicoidales.

Uso: python motor_6g72_fundido.py [carpeta] [muestras] [paso_mm]
Requiere además: manifold3d y scikit-image. Medidas y ejes, los de motor_6g72.py (que da la versión STEP).

La fundición es un campo de distancias en una rejilla; el mecanizado son cortes exactos sobre esa malla.
Forma según fotos y el despiece del manual (11E-115). Pasos de rosca supuestos: el manual no los da.
"""
import math
import sys
from pathlib import Path

import manifold3d as mf
import numpy as np
from skimage.measure import marching_cubes

sys.path.insert(0, str(Path(__file__).resolve().parent))
from motor_6g72 import (BANCADAS, CENTRO, CILINDROS, COJINETE, CULATA, DESFASE, DIAMETRO, HUECOS, LARGO, MUNON,
                        TORNILLOS_BANCADA, TY)

F = LARGO / 2                              # plano del frente (-F) y de la trasera (+F)
# medidas tomadas de las fotos del bloque desnudo, con la altura de 210,5 mm como escala
FALDON = -9.5                              # plano del cárter, del corte 11E-7
TORNILLOS_CARTER = (-164, -79, 7, 91, 167)
HUECOS_CARTER = [(-56, -82, 4.5), (52, -82, 4.5), (-56, 81, 4.5), (52, 81, 4.5), (-121, -114, 7), (143, -112, 7), (150, 114, 7)]  # x, y, radio
C30, S30 = math.cos(math.radians(30)), 0.5
DRENAJES, GAPS, EXTREMOS = (-68.0, 41.0, 150.0), HUECOS[1:3], HUECOS[::3]
AXIAL = 42.0                               # radio de las arandelas axiales del apoyo n.º 3 (estimado)
ASIENTO = 51.5                             # semiancho del asiento de cada sombrerete
# resaltes laterales por lado: x, z, radio, hasta |y|, radio del agujero
LATERAL = {1: [(-168, 16, 9, 126, 4.2), (-121, 24, 10, 124, 4.2), (-98, 36, 14, 124, 0), (-82, 18, 10, 125, 4.2),
               (-48, 22, 9, 122, 4.2), (-20, 37, 9, 120, 4.2), (28, 32, 21, 127, 0), (76, 20, 10, 123, 4.2), (112, 38, 9, 122, 4.2)],
           -1: [(-150, 26, 10, 122, 4.2), (-108, 32, 15, 130, 6.5), (-50, 20, 10, 124, 4.2), (-52, 40, 9, 121, 4.2),
                (16, 20, 10, 125, 4.2), (47, 20, 10, 125, 4.2), (80, 20, 10, 125, 4.2), (100, 40, 9, 121, 4.2)]}
# cara de junta, medida en las fotos enderezadas de la junta, del bloque y de la culata (coinciden a unos 2 mm)
DRENAJE_Y, DRENAJE_R, SUBIDA = 57.0, (7.0, 7.0, 5.5), (-61.0, -53.0)      # retornos y subida de aceite
JUNTA = 1.2                                # grosor de la junta de culata (estimado)
# ranura de agua: extremo ancho y estrecho desde el eje del cilindro; las del escape no son simétricas
RANURAS = [(c, *g) for c in CILINDROS for g in (
    ((-33, 44.5, 5), (-19.5, 50, 3.5)), ((22, 50.5, 4.5), (8, 53, 3.5)),
    *((((-24, -51, 5), (-11, -53.3, 3.5)), ((24, -50.5, 5), (11, -53.5, 3.5))) if c == 0 else
      (((-31.5, -48, 5), (-17.5, -52, 3.5)), ((31.5, -48.5, 5), (17.5, -52.3, 3.5)))))]
BOMBA_AGUA = [(96, 104), (60, 81), (27, 98), (0, 108), (-42, 113), (-70, 112)]  # tira que une las dos bocas de agua
GALERIA, ENTRADA = 111, 60  # galería principal de aceite (corte 11E-7) y su entrada en el frente (estimada)
PLACA = [(104, FALDON - 6), (106, 60), (98, 73), (30, 77), (-30, 77), (-90, 70), (-128, 54), (-126, 28), (-106, FALDON - 6)]  # cara de la bomba de aceite
BOMBA_ACEITE = [(82, 59), (-31, 68), (39, 40), (-55, 35), (96, 4), (-92, 2), (-116, 41), (98, 41)]
BOCA_U = 16                                # las bocas de agua quedan hacia el escape de cada bancada
PLACA_AGUA = [(20, 30), (-9, -31)]         # tornillos de cada boca: hacia fuera y hacia arriba, desde su centro
RESALTES = [(27, 98, 13), (-58, 90, 10)]    # y, z, radio: machones con rosca junto a la tira
PATA = [(-122, 90), (-150, 80), (-151, 122), (-133, 136)]
PATA_M10 = [(-150, 80), (-122, 90)]        # soporte del rodillo guía; el segundo, estimado
TIRANTE_FILTRO = [(148.5, 147.5), (123, 104)]  # tirante del soporte del filtro (11E-102); sitio, donde el bloque tiene grueso para la rosca
CAMPANA = [(-173, 9), (-141, 125), (-45, 203), (45, 203), (141, 125), (173, 9)]
ARCO = [(-32, 172), (-16, 158), (16, 158), (32, 172)]
RETEN = [(8, 70), (-50, 42), (50, 42), (-68, 18), (68, 18)]  # tornillos de la tapa del retén trasero
TAPAS_TRAS = [(-73, 128), (73, 128)]       # tapones redondos de la trasera
NERVIOS = [[(0, 113), (-50, 178)], [(0, 113), (50, 182)], [(0, 113), (-84, 62), (-104, -4)], [(0, 113), (84, 60), (102, -4)], [(-84, 62), (-122, 126)],
           [(84, 60), (124, 130)], [(-84, 62), (-158, 18)], [(84, 60), (156, 14)], [(-110, 80), (-148, 80)], [(108, 80), (148, 80)]]

class Molde:
    """Campo de distancias: `mas` funde material con el que ya hay y `menos` lo vacía, con radio de acuerdo `k`."""

    def __init__(s, paso):
        s.paso, s.origen = paso, np.array([-F - 8, -200, FALDON - 8], float)
        n = np.ceil((np.array([F + 8, 200, 226]) - s.origen) / paso).astype(int)
        s.ejes = [(s.origen[i] + np.arange(n[i]) * paso).astype(np.float32) for i in range(3)]
        s.campo = np.full(n, 60, np.float32)

    def _zona(s, caja, k):
        r = [slice(*np.searchsorted(s.ejes[i], (caja[i][0] - k - 3, caja[i][1] + k + 3))) for i in range(3)]
        return tuple(r), np.meshgrid(*(s.ejes[i][r[i]] for i in range(3)), indexing="ij", sparse=True)

    def mas(s, caja, f, k=4.0):
        z, p = s._zona(caja, k)
        a, b = s.campo[z], f(*p)
        h = np.maximum(k - np.abs(a - b), 0) / k
        s.campo[z] = np.minimum(a, b) - h * h * k / 4

    def menos(s, caja, f, k=4.0):
        z, p = s._zona(caja, k)
        a, b = s.campo[z], -f(*p)
        h = np.maximum(k - np.abs(a - b), 0) / k
        s.campo[z] = np.maximum(a, b) + h * h * k / 4

    def malla(s):
        # un nodo justo en la superficie da triángulos degenerados y una malla abierta
        campo = np.where(np.abs(s.campo) < 0.01, 0.01, s.campo)
        v, c, _, _ = marching_cubes(np.pad(campo, 1, constant_values=60), 0)
        v = (v - 1) * s.paso + s.origen
        m = mf.Manifold(mf.Mesh(v.astype(np.float32), c[:, ::-1].astype(np.uint32)))
        if m.status() != mf.Error.NoError or m.is_empty():
            raise RuntimeError(f"fundición abierta: {m.status()}")
        return m if m.volume() > 0 else mf.Manifold(mf.Mesh(v.astype(np.float32), c.astype(np.uint32)))


# ---------- distancias ----------

def dcaja(p, c, m, r=2.0):
    q = [np.abs(a - b) - h + r for a, b, h in zip(p, c, m)]
    return np.sqrt(sum(np.maximum(a, 0) ** 2 for a in q)) + np.minimum(np.maximum(np.maximum(q[0], q[1]), q[2]), 0) - r


def dprisma(plano, eje, a, b, r=2.0):
    """Extruye una distancia 2D entre a y b con cantos de radio r."""
    q, w = plano + r, np.abs(eje - (a + b) / 2) - (b - a) / 2 + r
    return np.sqrt(np.maximum(q, 0) ** 2 + np.maximum(w, 0) ** 2) + np.minimum(np.maximum(q, w), 0) - r


def dtrazo(u, v, puntos, r):
    """Cadena de segmentos de semiancho r."""
    d = None
    for (ax, ay), (bx, by) in zip(puntos, puntos[1:]):
        lx, ly = bx - ax, by - ay
        t = np.clip(((u - ax) * lx + (v - ay) * ly) / (lx * lx + ly * ly), 0, 1)
        e = np.hypot(u - ax - t * lx, v - ay - t * ly)
        d = e if d is None else np.minimum(d, e)
    return d - r


def dpoligono(u, v, pts):
    d, dentro = np.float32(1e9), np.zeros(np.broadcast(u, v).shape, bool)
    for (ax, ay), (bx, by) in zip(pts, pts[1:] + pts[:1]):
        lx, ly = bx - ax, by - ay
        t = np.clip(((u - ax) * lx + (v - ay) * ly) / (lx * lx + ly * ly), 0, 1)
        d = np.minimum(d, np.hypot(u - ax - t * lx, v - ay - t * ly))
        if ay != by:
            dentro ^= ((ay > v) != (by > v)) & (u < lx * (v - ay) / ly + ax)
    return np.where(dentro, -d, d)


def suave(a, b, k):
    h = np.maximum(k - np.abs(a - b), 0) / k
    return np.minimum(a, b) - h * h * k / 4


# ---------- fundición ----------

def a_bancada(l):
    """Coordenadas globales -> marco de la bancada `l` (el mismo que motor_6g72.bancada)."""
    return lambda x, y, z: (l * (x - CENTRO + l * DESFASE), l * y * C30 - z * S30, l * y * S30 + z * C30)


def planta_culata(x, y):
    d = np.maximum(np.abs(x + 2) - 170, np.abs(y) - 61)
    for c in CILINDROS:
        d = suave(d, np.hypot(x - c, y) - 67.5, 10)
    for cx, cy, r in ([(g, 58, 11.5) for g in DRENAJES] + [(*SUBIDA, 10)]):
        d = suave(d, np.hypot(x - cx, y - cy) - r, 8)
    for y0, y1 in ((-50, -14), (18, 58)):  # orejas
        a, b = np.abs(x - 170) - 16, np.abs(y - (y0 + y1) / 2) - (y1 - y0) / 2 + 8
        d = suave(d, np.hypot(np.maximum(a, 0), np.maximum(b, 0)) + np.minimum(np.maximum(a, b), 0) - 8, 5)
    return d


def fundir_bancada(m, l):
    t = a_bancada(l)
    todo = ((-F, F), (0, 186) if l > 0 else (-186, 0), (0, 226))
    todo = (todo[0], (-30, 186) if l > 0 else (-186, 30), todo[2])

    def mas(f, k=5.0):
        m.mas(todo, lambda x, y, z: f(*t(x, y, z)), k)

    def columna(cx, cy, r, z0, z1=202.0, k=6.0):
        mas(lambda x, y, z: dprisma(np.hypot(x - cx, y - cy) - r, z, z0, z1), k)

    mas(lambda x, y, z: dcaja((x, y, z), (0, 0, 118), (166, 46, 82), 8), 8)
    for c in CILINDROS:
        columna(c, 0, 67.5, 42, k=9)
    mas(lambda x, y, z: dprisma(planta_culata(x, y), z, CULATA - 13, CULATA + 6, 2), 6)
    for x in GAPS + EXTREMOS:
        for y in (-TY, TY):
            columna(x, y, 9 if x in EXTREMOS else 11, 66)
    for x in DRENAJES:
        columna(x, DRENAJE_Y, 11, 48)
    columna(*SUBIDA, 8.5, 98)
    for y0, y1 in ((-48, -17), (21, 56)):  # paredes bajo las orejas
        mas(lambda x, y, z: dcaja((x, y, z), (182, (y0 + y1) / 2, 158), (18, (y1 - y0) / 2, 48), 5), 6)
    mas(lambda x, y, z: dcaja((x, y, z), (176, 0, 122), (20, 50, 50), 5), 6)
    mas(lambda x, y, z: dcaja((x, y, z), (-157, 0, 132), (10, 50, 60), 5), 6)
    for x in (-37, 37):  # apoyos del soporte del sensor
        columna(x, -73, 11.5, 158, 197, k=9)
        mas(lambda x_, y, z: dcaja((x_, y, z), (x, -58, 172), (9, 14, 22), 3), 7)
    for x in (-62, 62):  # medias lunas junto a los apoyos
        columna(x, -61, 9.5, 145, 188, k=8)
    for c in CILINDROS:  # rebordes de los tapones de agua
        mas(lambda x, y, z: dprisma(np.hypot(x - c, z - 150) - 23, y, 55, 71, 1.5), 4)
    # nervio inclinado entre cada camisa y el faldón
    for c in (-81, 0, 81):
        mas(lambda x, y, z: dcaja((x, y, z), (c, 58, 92), (3, 20, 46), 2), 5)


def fundir_centro(m):
    todo = ((-F, F), (-200, 200), (FALDON - 4, 226))
    perfil = [(-107, FALDON - 6), (-107, 12), (-101, 60), (-60, 104), (-18, 119), (18, 119), (60, 104), (101, 60), (107, 12), (107, FALDON - 6)]
    m.mas(todo, lambda x, y, z: dprisma(dpoligono(y, z, perfil), x, -F + 7, F - 5, 3), 9)
    for x0, alto in ((-112, 158), (-64, 156), (-25, 154), (36, 154), (80, 158), (139, 164)):  # costillas del valle
        m.mas(((x0 - 5, x0 + 5), (-62, 62), (100, 180)), lambda x, y, z: np.maximum(
            dcaja((x, y, z), (x0, 0, 135), (3, 58, alto - 135), 2), 50 - np.hypot(y, z - alto - 44)), 5)
    # frente del valle: rampa maciza y pestañas fresadas
    m.mas(((-F, -140), (-60, 60), (90, 170)), lambda x, y, z: np.maximum(
        dcaja((x, y, z), (-168, 0, 128), (18, 56, 36), 4), 46 - np.hypot(y, z - 196)), 10)
    for x0, z0, z1 in ((-122, 140, 180), (F - 9, 140, 198)):
        for y0 in ((-36, 36) if x0 < 0 else (-43, 43)):
            m.mas(((x0 - 14, x0 + 14), (y0 - 14, y0 + 14), (z0, z1)),
                  lambda x, y, z: dcaja((x, y, z), (x0, y0, (z0 + z1) / 2), (9, 7.5, (z1 - z0) / 2), 1.5), 5)
    # campana: placa y orejas; los rebajes y nervios se vacían en `trasera`
    borde = [(-168, FALDON - 6)] + CAMPANA[:3] + ARCO + CAMPANA[3:] + [(168, FALDON - 6)]
    zc = ((F - 34, F), (-200, 200), (FALDON - 4, 222))
    m.mas(zc, lambda x, y, z: dprisma(dpoligono(y, z, borde), x, F - 26, F + 4, 2), 6)
    m.mas(zc, lambda x, y, z: dprisma(dtrazo(y, z, borde[1:-1], 7), x, F - 26, F + 4, 2), 5)
    for y0, z0 in CAMPANA:
        m.mas(((F - 34, F), (y0 - 20, y0 + 20), (z0 - 20, z0 + 20)),
              lambda x, y, z: dprisma(np.hypot(y - y0, z - z0) - 13, x, F - 24, F + 4, 2), 6)
    for a, b, r in ((F - 14, F + 4, 48), (F - 46, F - 38, 52)):
        m.mas(((a - 4, b + 4), (-70, 70), (90, 200)), lambda x, y, z: np.maximum(
            dcaja((x, y, z), ((a + b) / 2, 0, 140), ((b - a) / 2, 56, 46), 2), r - 12 - np.hypot(y, z - 176)), 7)
    for y in (-62, 62):  # nervios de la campana al faldón
        s = 1 if y > 0 else -1
        for z0, z1 in ((2, 22), (50, 76)):
            m.mas(((F - 90, F), (s * 135 - 45, s * 135 + 45), (z0 - 10, z1 + 10)), lambda x, y, z: np.maximum(
                dcaja((x, y, z), (F - 40, s * 130, (z0 + z1) / 2), (38, 42, 3.5), 2), ((s * y - 100) - (x - F + 80) * 0.95) * 0.72), 6)
    for y in (-1, 1):  # riel del cárter con resaltes, cordón y nervios
        m.mas(((-F, F), (y * 100 - 14, y * 100 + 14), (FALDON - 4, 20)),
              lambda x, yy, z: dcaja((x, yy, z), (0, y * 103, FALDON + 4), (F - 4, 10, 10), 3), 5)
        for x0 in TORNILLOS_CARTER:
            m.mas(((x0 - 14, x0 + 14), (y * 103 - 14, y * 103 + 14), (FALDON - 4, 30)),
                  lambda x, yy, z: dprisma(np.hypot(x - x0, yy - y * 103) - 9.5, z, FALDON - 6, 18, 2), 6)
        m.mas(((-F, F), (y * 106 - 10, y * 106 + 10), (34, 54)),
              lambda x, yy, z: dcaja((x, yy, z), (0, y * 103, 44), (F - 10, 7, 3), 2), 5)
        for x0 in (-135, -66, 0, 62, 128):
            m.mas(((x0 - 8, x0 + 8), (y * 106 - 14, y * 106 + 14), (0, 74)),
                  lambda x, yy, z: dcaja((x, yy, z), (x0, y * 102, 36), (3, 10, 32), 2), 6)
        for x0, z0, r, hasta, _ in LATERAL[y]:
            m.mas(((x0 - r - 4, x0 + r + 4), tuple(sorted((y * 88, y * hasta))), (z0 - r - 4, z0 + r + 4)),
                  lambda x, yy, z: dprisma(np.hypot(x - x0, z - z0) - r, yy * y, 90, hasta, 1.5), 7)
    for x0, y0, r in HUECOS_CARTER:
        m.mas(((x0 - 20, x0 + 20), (y0 - 20, y0 + 20), (FALDON - 4, 30)), lambda x, y, z: dprisma(np.hypot(x - x0, y - y0) - r - 6, z, FALDON - 6, 16, 2), 6)
    # frente: la bomba de agua y la de aceite apoya en una tira y la de aceite en una cara plana y maciza
    zf = ((-F, -F + 20), (-200, 200), (FALDON - 4, 200))
    m.mas(zf, lambda x, y, z: dprisma(dpoligono(y, z, PLACA) - 1, x, -F - 4, -F + 18, 3), 5)
    for cadena, r in ((BOMBA_AGUA, 7.5),):
        m.mas(zf, lambda x, y, z: dprisma(dtrazo(y, z, cadena, r), x, -F - 4, -F + 14, 2), 4)
        for y0, z0 in cadena:
            m.mas(zf, lambda x, y, z: dprisma(np.hypot(y - y0, z - z0) - 10.5, x, -F - 4, -F + 16, 2), 4)
    m.mas(zf, lambda x, y, z: dprisma(np.hypot(y, z - ENTRADA) - 10, x, -F - 4, -F + 16, 2), 4)
    for y0, z0, r in RESALTES:
        m.mas(zf, lambda x, y, z: dprisma(np.hypot(y - y0, z - z0) - r, x, -F - 4, -F + 16, 2), 4)
    for l in (1, -1):
        t = a_bancada(l)
        def almohadilla(x, y, z):
            _, u, v = t(x, y, z)
            y0, z0 = boca_agua(l)
            d = np.hypot(y - y0, z - z0) - 21
            for a, h in PLACA_AGUA:
                d = suave(d, dtrazo(y, z, [(y0, z0), (y0 + l * a, z0 + h)], 9), 8)
            if l > 0:                         # esta bancada tiene toda la cara plana, con un cajeado hacia el valle
                cara = np.maximum(dpoligono(u, v, [(-52, 128), (-52, 204), (58, 204), (64, 150), (40, 112), (0, 112)]),
                                  -dpoligono(u, v, [(-42, 140), (-42, 184), (-14, 184), (-10, 140)]) + 2)
                d = suave(d, cara, 4)
            else:
                d = suave(d, dtrazo(u, v, [(-40, 189), (58, 189)], 8), 6)
            return dprisma(d, x, -F - 4, -F + 14, 2)
        m.mas(zf, almohadilla, 4)
    # pata delantera: marco con alma fina
    zp = ((-F, -F + 34), (-190, -80), (60, 170))
    m.mas(zp, lambda x, y, z: dprisma(dtrazo(y, z, PATA + PATA[:1], 7), x, -F - 4, -F + 28, 2.5), 6)
    for y0, z0 in PATA[1:3] + PATA_M10[1:]:
        m.mas(zp, lambda x, y, z: dprisma(np.hypot(y - y0, z - z0) - 12, x, -F - 4, -F + 28, 2), 5)


def boca_agua(l):
    """Centro (y, z) de la boca de agua del frente."""
    return l * (BOCA_U * C30 + 155 * S30), -BOCA_U * S30 + 155 * C30


def trasera(m):
    """Rebajes de la cara de la caja de cambios: quedan el marco, los nervios, el tapón central y los dos redondos."""
    borde = [(-160, FALDON - 9)] + [(-164, 10), (-134, 120), (-47, 192)] + [(-34, 158), (-16, 147), (16, 147), (34, 158)] + [(47, 192), (134, 120), (164, 10), (160, FALDON - 9)]

    def reten(y, z):
        d = np.hypot(y, z) - 62
        for y0, z0 in RETEN:
            d = suave(d, np.hypot(y - y0, z - z0) - 9, 8)
        return d

    def macizo(y, z):
        d = np.hypot(y, z - GALERIA) - 15
        for t in NERVIOS:
            d = np.minimum(d, dtrazo(y, z, t, 3))
        for y0, z0 in TAPAS_TRAS:
            d = np.minimum(d, np.hypot(y - y0, z - z0) - 22)
        for y0, z0 in ((-110, 80), (108, 80)):
            d = np.minimum(d, np.hypot(y - y0, z - z0) - 7)
        for y0, z0 in CAMPANA:
            d = np.minimum(d, np.hypot(y - y0, z - z0) - 13)
        return np.minimum(d, reten(y, z))
    zc = ((F - 20, F + 8), (-200, 200), (FALDON - 8, 215))
    hueco = lambda y, z: np.maximum(dpoligono(y, z, borde), -macizo(y, z))
    # del lado -y la camisa de agua llega más atrás: el rebaje es menos hondo donde pasa
    m.menos(zc, lambda x, y, z: dprisma(hueco(y, z), x, F - 5.5, F + 12, 1.5), 3)
    m.menos(zc, lambda x, y, z: dprisma(np.maximum(hueco(y, z), -y - 2), x, F - 13, F + 12, 1.5), 3)
    # los nervios quedan algo más bajos que el marco
    m.menos(zc, lambda x, y, z: dprisma(np.maximum(np.maximum(dpoligono(y, z, borde), 16 - np.hypot(y, z - GALERIA)), 1 - reten(y, z)), x, F - 2.5, F + 12, 1), 2)


def vaciar_carter(m):
    for a, b in zip(BANCADAS, BANCADAS[1:]):
        x0, w = (a + b) / 2, (b - a) / 2
        m.menos(((x0 - w + 8, x0 + w - 8), (-92, 92), (FALDON - 8, 100)), lambda x, y, z: suave(
            dcaja((x, y, z), (x0, 0, -28), (w - 11, 92, 48), 12),
            dprisma(np.hypot(y, z) - 87, x, x0 - w + 11, x0 + w - 11, 14), 8), 6)


def marcas():
    """"22" y "D" en relieve, entre las orejas de cada bancada."""
    dos = [(0, 7), (1, 9), (3, 10), (5, 9), (6, 7), (0, 0), (6, 0)]
    letras = [[(a + dx, b + 8) for a, b in dos] for dx in (0, 9)] + [[(4, -6), (4, 4), (8, 4), (11, 1), (11, -3), (8, -6), (4, -6)]]
    trazo = mf.CrossSection()
    for t in letras:
        for a, b in zip(t, t[1:]):
            trazo += mf.CrossSection.batch_hull([mf.CrossSection.circle(0.9, 12).translate(q) for q in (a, b)])
    m = hacia_x(mf.Manifold.extrude(trazo, 11).rotate((0, 0, 90)), 1).translate((164, -4, 175))
    return mf.Manifold.batch_boolean([m.transform(matriz(l)) for l in (1, -1)], mf.OpType.Add)


# ---------- mecanizado ----------

def cil(r, h, r2=None, n=0):
    return mf.Manifold.cylinder(h, r, r if r2 is None else r2, n or max(20, min(144, int(r * 5))))


def rosca(d, paso, fondo, n=24):
    """Macho de roscar: hélice a derechas de crestas en V, con avellanado y punta de broca. Boca en z=0, hacia -z."""
    r0, r1 = d / 2 - 0.541 * paso, d / 2
    filas = 2 * int((fondo + 2) / paso) + 2
    j, i = np.meshgrid(np.arange(filas + 2), np.arange(n), indexing="ij")
    a, z = 2 * np.pi * i / n, 1.0 - fondo - 2 + (j / 2 + i / n) * paso
    r = np.where(j % 2, r1, r0)
    v = np.stack([r * np.cos(a), r * np.sin(a), z], -1).reshape(-1, 3)
    id_ = lambda f, k: (f + 2 * (k // n)) * n + k % n   # tras una vuelta se está un paso más arriba
    c = []
    for f in range(filas - 1):
        for k in range(n):
            if f + 1 + 2 * ((k + 1) // n) > filas + 1:
                continue
            p, q, s, t = id_(f, k), id_(f, k + 1), id_(f + 1, k + 1), id_(f + 1, k)
            c += [(p, q, s), (p, s, t)]
    base, techo = len(v), len(v) + 1
    v = np.vstack([v, [0, 0, v[:n, 2].min() - d * 0.3], [0, 0, v[(filas - 1) * n:, 2].max() + 1]])
    bajo = [id_(0, k) for k in range(n)] + [id_(2, 0), id_(1, 0)]
    alto = [id_(filas - 1, k) for k in range(n)] + [id_(filas + 1, 0), id_(filas, 0)]
    c += [(base, q, p) for p, q in zip(bajo, bajo[1:] + bajo[:1])] + [(techo, p, q) for p, q in zip(alto, alto[1:] + alto[:1])]
    c = np.array(c)
    usados, inv = np.unique(c, return_inverse=True)
    m = mf.Manifold(mf.Mesh(v[usados].astype(np.float32), inv.reshape(-1, 3).astype(np.uint32)))
    if m.status() != mf.Error.NoError or m.volume() <= 0:
        raise RuntimeError(f"rosca M{d}: {m.status()} {m.volume()}")
    return m + cil(r1 - 1, 2.6, r1 + 1.6, 36).translate((0, 0, -1.6))


def perno(d, paso_, fondo, hasta, desde=-4):
    """Vástago roscado que encaja en `rosca(d, paso_, fondo)`: misma hélice con 0,15 mm de holgura, entre las dos alturas (en cualquier orden)."""
    abajo, arriba = sorted((hasta, desde))
    return rosca(d - 0.3, paso_, fondo).trim_by_plane((0, 0, 1), abajo).trim_by_plane((0, 0, -1), -arriba)


TRAZOS = {"N": [[(0, 0), (0, 10), (6, 0), (6, 10)]], "0": [[(1.5, 0), (0, 2), (0, 8), (1.5, 10), (4.5, 10), (6, 8), (6, 2), (4.5, 0), (1.5, 0)]], "1": [[(1.5, 8), (3, 10), (3, 0)]], "2": [[(0, 8), (1, 10), (5, 10), (6, 8), (6, 6.5), (0, 0), (6, 0)]], "3": [[(0, 10), (6, 10), (2.8, 6), (6, 4), (5.5, 1), (3, 0), (0, 1.5)]],
          "4": [[(4.5, 0), (4.5, 10), (0, 3), (6, 3)]], "5": [[(6, 10), (0.5, 10), (0, 5.5), (4.5, 6), (6, 3), (4.5, 0), (0, 0.5)]], "7": [[(0, 10), (6, 10), (2, 0)]],
          "I": [[(1, 0), (5, 0)], [(3, 0), (3, 10)], [(1, 10), (5, 10)]], "E": [[(6, 0), (0, 0), (0, 10), (6, 10)], [(0, 5), (5, 5)]],
          "J": [[(2, 10), (6, 10)], [(4.5, 10), (4.5, 1.5), (3, 0), (1, 0.3), (0, 2.5)]], "K": [[(0, 0), (0, 10)], [(6, 10), (0, 4.5)], [(2, 6), (6, 0)]]}


def letras(texto, alto, fondo):
    """Marca estampada: el texto centrado en el origen y leído desde +z, con `fondo` de espesor hacia +z."""
    r = [mf.CrossSection.batch_hull([mf.CrossSection.circle(0.75, 8).translate((x + 9 * i, y)) for x, y in par])
         for i, t in enumerate(texto) for linea in TRAZOS[t] for par in zip(linea, linea[1:])]
    t = mf.CrossSection.batch_boolean(r, mf.OpType.Add).translate((-(9 * len(texto) - 3) / 2, -5))
    return mf.Manifold.extrude(t.scale((alto / 10, alto / 10)), fondo)


def matriz(l):
    return np.array([[l, 0, 0, CENTRO - l * DESFASE], [0, l * C30, l * S30, 0], [0, -S30, C30, 0]])


def hacia_x(m, s):
    """Gira una herramienta de eje z para que su boca mire a s·X."""
    return m.rotate((0, 90 * s, 0))


def ranura(g, alto=22):
    """Ranura de agua de RANURAS, con los ejes de la bancada."""
    c, *puntas = g
    return mf.Manifold.extrude(mf.CrossSection.batch_hull([mf.CrossSection.circle(r, 24).translate((c + x, y)) for x, y, r in puntas]), alto)


def cortes_bancada(l):
    """Cortes por circuito: "planos" (caras y muñones), "seco", "agua" (y "agua_fundida"), "aceite" a presión y "retorno"."""
    r, c, fund, agua, planos = DIAMETRO / 2, [], [], [], []
    sube = lambda m, x, y, z=CULATA: m.translate((x, y, z))
    planos.append(mf.Manifold.cube((460, 200, 40), True).translate((0, 0, CULATA + 20)))
    for x in CILINDROS:
        c += [sube(cil(r, 145), x, 0, 68), sube(cil(r, 1.2, r + 1.2), x, 0, CULATA - 1.0)]
        agua.append(cil(17.5, 20).rotate((-90, 0, 0)).translate((x, 56, 150)))
    fund += [ranura(g).translate((0, 0, CULATA - 20)) for g in RANURAS]
    # camisa de agua del corte: 11 mm de ancho, desde 9,5 bajo la junta, más honda hacia el escape que hacia el valle
    anillo = lambda z0: mf.Manifold.batch_boolean([sube(cil(64, 201 - z0), x, 0, z0) for x in CILINDROS] +
                                                  [mf.Manifold.cube((30, 60, 201 - z0), True).translate((x, 0, (201 + z0) / 2)) for x in GAPS], mf.OpType.Add)
    camisas = anillo(107.7) + anillo(90).trim_by_plane((0, 1, 0), 0)
    camisas -= mf.Manifold.batch_boolean([sube(cil(r + 6.8, 130), x, 0, 80) for x in CILINDROS] +
                                         [sube(cil(9.5 if x in GAPS or y > 0 else 10.6, 130), x, y, 80) for x in GAPS + EXTREMOS for y in (-TY, TY)] +
                                         [sube(cil(r + 3.6, 130), x, DRENAJE_Y, 80) for x, r in zip(DRENAJES, DRENAJE_R)], mf.OpType.Add)
    camisas = camisas.trim_by_plane((1, 0, 0), -158.5)   # por ese extremo la pared del cilindro llega casi a la cara del bloque
    camisas -= mf.Manifold.cube((22, 140, 40)).translate((-171, -70, 78))   # pared detrás de la bomba de aceite
    if l > 0:                                         # machones de los tornillos de la boca de agua
        camisas -= mf.Manifold.batch_boolean([hacia_x(cil(7.5, 30), 1).translate((-170, BOCA_U + a * C30 - h * S30, 155 + a * S30 + h * C30)) for a, h in PLACA_AGUA], mf.OpType.Add)
    fund.append(camisas)
    agua += [sube(cil(4.5, 24), x, y, CULATA - 22) for x in GAPS for y in (-24, 24)]
    # entrada de la bomba: del frente a la camisa del primer cilindro, sin llegar a su pared
    fuera, dentro = DESFASE - l * (F + 2 + CENTRO), -l * 157
    agua.append(hacia_x(cil(14, abs(fuera - dentro)), 1).translate((min(fuera, dentro), BOCA_U, 155)))
    culata = rosca(12, 1.25, 55)
    c += [sube(culata, x, y) for x in GAPS + EXTREMOS for y in (-TY, TY)]
    c += [sube(cil(8.5, 12), x, -TY, CULATA - 10) for x in EXTREMOS]
    retorno = [sube(cil(r, 172), x, DRENAJE_Y, 42) for x, r in zip(DRENAJES, DRENAJE_R)]
    bola = mf.Manifold.sphere(2.5, 20)
    aceite = [mf.Manifold.batch_hull([bola.translate((-54, -GALERIA * S30, GALERIA * C30)), bola.translate((*SUBIDA, CULATA - 20))]) +
              cil(2.5, 24).translate((*SUBIDA, CULATA - 20))]  # sube a la culata desde la galería principal
    fund.append(mf.Manifold.extrude(mf.CrossSection([[(159.5, 16.5), (161.5, 17.5), (160.5, 27), (158.5, 27)]]).offset(2), 22).translate((0, 0, CULATA - 20)))
    fund.append(mf.Manifold.extrude(mf.CrossSection([[(-155.5, 24), (-154, 28), (-158, 28)]]).offset(2), 22).translate((0, 0, CULATA - 20)))
    # ventanas del extremo +x: rectángulo y hexágono; se quedan por encima de la entrada de agua
    for y, hueco in ((32, mf.CrossSection.square((9, 13), True).offset(2)), (-32, mf.CrossSection.circle(9, 6))):
        c.append(mf.Manifold.extrude(hueco, 38).translate((177, y, CULATA - 36)))
    c += [sube(cil(5.5, 12), x, -68, 180) for x in (-62, 62)]
    c += [sube(rosca(8, 1.25, 22), x, -73, 196) for x in (-37, 37)] + [sube(cil(12, 20), x, -73, 196) for x in (-37, 37)]
    m = matriz(l)
    return {n: [k.transform(m) for k in q] for n, q in
            dict(planos=planos, seco=c, agua=agua, agua_fundida=fund, aceite=aceite, retorno=retorno).items()}


def cortes_centro():
    c, planos = [], []
    caja = lambda a, b: mf.Manifold.cube(tuple(q - p for p, q in zip(a, b))).translate(a)
    planos += [caja((-F - 30, -250, -100), (-F, 250, 260)), caja((F, -250, -100), (F + 30, 250, 260)), caja((-250, -250, -100), (250, 250, FALDON))]
    planos += [caja((x - 11.5, -ASIENTO, -30), (x + 11.5, ASIENTO, 0)) for x in BANCADAS]  # asiento de cada tapa
    planos += [caja((-F - 1, -ASIENTO, -30), (BANCADAS[0], ASIENTO, 0)), caja((BANCADAS[3], -ASIENTO, -30), (F + 1, ASIENTO, 0))]
    planos.append(hacia_x(cil(COJINETE / 2, LARGO + 40), 1).translate((-F - 20, 0, 0)))
    planos.append(hacia_x(cil(46, 14), 1).translate((F - 12, 0, 0)))
    planos += [hacia_x(cil(AXIAL + 1, 6), 1).translate((BANCADAS[2] + x, 0, 0)) for x in (10, -16)]  # asiento de las arandelas axiales
    # galería principal con sus dos bocas roscadas, bajada a cada bancada y entrada desde la bomba
    boca = rosca(16, 1.5, 14)
    aceite = [hacia_x(cil(7, LARGO + 10), 1).translate((-F - 5, 0, GALERIA))] + \
        [hacia_x(boca, s).translate((s * F, 0, GALERIA)) for s in (1, -1)] + [cil(3.5, GALERIA - 26).translate((x, 0, 26)) for x in BANCADAS] + \
        [hacia_x(cil(5, 33), 1).translate((-F - 2, 0, ENTRADA))]
    # el aceite que cae al valle vuelve al cárter
    retorno = [cil(4.5, 72).translate((CENTRO + s * (GAPS[1] - DESFASE), s * 13.5, 68)) for s in (1, -1)]  # entre dos camisas
    for x in BANCADAS:
        c += [rosca(11, 1.25, 38).rotate((180, 0, 0)).translate((x, y, 0)) for y in TORNILLOS_BANCADA]
    cart, tapa, apoyo, camp = rosca(6, 1, 16).rotate((180, 0, 0)), hacia_x(rosca(8, 1.25, 20), -1), rosca(10, 1.25, 20), hacia_x(rosca(12, 1.25, 10), 1)
    c += [cart.translate((x, y, FALDON)) for x in TORNILLOS_CARTER for y in (-104, 104)]
    c.append(hacia_x(cil(18.6, F + 170), 1).translate((-170, 0, 187)))     # paso del tubo de agua entre los apoyos del sensor
    c.append(cil(5.2, 47).rotate((-math.degrees(math.atan2(53, 52)), 0, 0)).translate((128, 93.6, -5.2)))     # guía de la varilla
    c += [cil(r, 22 if r > 5 else 9).translate((x, y, FALDON - 2)) for x, y, r in HUECOS_CARTER]
    corta = hacia_x(rosca(8, 1.25, 12), -1)
    c += [corta.translate((-F, y, z)) for y, z in BOMBA_AGUA[1:5] + [RESALTES[1][:2]] if y and (y, z) != RESALTES[0][:2]] + [corta.translate((-F, y, z)) for y, z in BOMBA_ACEITE]
    c += [camp.translate((F, y, z)) for y, z in CAMPANA]
    c += [hacia_x(cil(17, 8), 1).translate((F - 7, y, z)) for y, z in TAPAS_TRAS] + [hacia_x(rosca(6, 1, 12), 1).translate((F, y, z)) for y, z in RETEN]
    for l in (1, -1):
        placa = hacia_x(rosca(8, 1.25, 8 if l > 0 else 20), -1)  # en la bancada adelantada el cilindro queda a 16 mm
        y0, z0 = boca_agua(l)
        c += [placa.translate((-F, y0 + l * a, z0 + h)) for a, h in PLACA_AGUA]
        for x, z0, r, hasta, agujero in LATERAL[l]:
            boca = cil(r + 2, 8).rotate((-90 * l, 0, 0)).translate((x, l * (hasta - 1), z0))
            if agujero == 4.2:
                c += [boca, apoyo.rotate((-90 * l, 0, 0)).translate((x, l * (hasta - 1), z0))]
            elif agujero:
                c += [boca, cil(agujero, 52).rotate((-90 * l, 0, 0)).translate((x, l * (hasta - 50), z0))]  # varilla del aceite: llega al cárter
            elif r > 20:
                c.append(cil(16, 16).rotate((-90 * l, 0, 0)).translate((x, l * (hasta - 14), z0)))
    c += [hacia_x(cil(5.2, 40), 1).translate((-F - 5, y, z)) for y, z in PATA[2:3]]
    c += [hacia_x(rosca(10, 1.25, 18), -1).translate((-F, *RESALTES[0][:2]))]                    # eje del brazo del tensor (42 Nm: M10)
    c += [hacia_x(rosca(10, 1.25, 20), -1).translate((-F, y, z)) for y, z in PATA_M10] + [hacia_x(rosca(8, 1.25, 11), -1).translate((-F, y, z)) for y, z in TIRANTE_FILTRO]
    return dict(planos=planos, seco=c, aceite=aceite, retorno=retorno)


def cortes():
    q = {}
    for d in (cortes_centro(), cortes_bancada(1), cortes_bancada(-1)):
        for n, v in d.items():
            q[n] = q.get(n, []) + v
    return q


def comprobar_circuitos(q):
    """Cada circuito es una sola cavidad (el agua, una por bancada) y queda pared entre circuitos, cilindros y roscas."""
    pared = F - max(abs(CENTRO - l * DESFASE + l * x) for l in (1, -1) for x in EXTREMOS) - 8.5
    assert pared > 0.9, f"los casquillos guía de culata quedan a {pared:.1f} mm de la cara"
    j = {n: mf.Manifold.batch_boolean(v, mf.OpType.Add) for n, v in q.items()}
    j["agua"] += j.pop("agua_fundida")
    for n, partes in (("aceite", 1), ("agua", 2)):
        t = j[n].decompose()
        assert len(t) == partes, f"{n}: {len(t)} cavidades {[(round(k.volume()), [round(v) for v in k.bounding_box()]) for k in t]}"
    for a, b in (("agua", "aceite"), ("agua", "retorno"), ("agua", "seco"), ("aceite", "seco"), ("aceite", "retorno"), ("retorno", "seco")):
        pared = j[a].min_gap(j[b], 4)
        assert pared > 1.5, f"{a} y {b} a {pared:.1f} mm: {[round(v) for v in (j[a] ^ j[b]).bounding_box()]}"


def bloque(paso=1.3):
    """Devuelve (manifold, ids de fundición): las caras con otro id son mecanizadas."""
    m = Molde(paso)
    fundir_centro(m)
    for l in (1, -1):
        fundir_bancada(m, l)
    vaciar_carter(m)
    trasera(m)
    cuerpo = (m.malla().simplify(0.06) + marcas()).as_original()
    q = cortes()
    comprobar_circuitos(q)
    camisa = [k for k in q["agua_fundida"] if k.volume() > 1e5]
    for a in camisa:
        fuga = (a - cuerpo).volume()
        assert fuga < 1, f"la camisa de agua se sale {fuga:.0f} mm3 de la fundición"
    for a in q["retorno"]:
        z = a.bounding_box()[2]
        assert (a.trim_by_plane((0, 0, -1), -z - 5) ^ cuerpo).volume() < a.trim_by_plane((0, 0, -1), -z - 5).volume() * 0.9, "un retorno no llega al cárter"
    crudo = mf.Manifold.batch_boolean(q.pop("agua_fundida"), mf.OpType.Add).as_original()
    corte = mf.Manifold.batch_boolean(sum(q.values(), []), mf.OpType.Add).as_original()
    s = cuerpo - crudo - corte
    trozos = sorted(s.decompose(), key=lambda t: -t.volume())
    suelto = sum(t.volume() for t in trozos[1:])
    assert suelto < 0.0001 * trozos[0].volume(), f"queda material suelto: {[(round(t.volume()), [round(v) for v in t.bounding_box()]) for t in trozos[1:5]]}"
    return trozos[0], {cuerpo.original_id(), crudo.original_id()}


def casquillos():
    """Medios cojinetes superiores, con ranura y agujero de aceite, y las dos arandelas axiales del apoyo n.º 3 (manual, 11E-119)."""
    s = []
    for x in BANCADAS:
        c = hacia_x(cil(COJINETE / 2 - 0.02, 19), 1) - hacia_x(cil(MUNON / 2, 40), 1).translate((-10, 0, 0))
        c -= hacia_x(cil(MUNON / 2 + 1, 3.2), 1).translate((7.9, 0, 0))
        c -= mf.Manifold.cube((60, 100, 60), True).translate((0, 0, -30))
        s.append((c - cil(3, 60).translate((9.5, 0, 5))).translate((x - 9.5, 0, 0)))
    for l in (-1, 1):  # las ranuras de aceite miran hacia fuera, al cigüeñal
        a = cil(AXIAL, 1.95) - cil(MUNON / 2 + 2.3, 9).translate((0, 0, -3)) - mf.Manifold.cube((99, 99, 9), True).translate((49.5, 0, 0))
        a -= mf.Manifold.batch_boolean([mf.Manifold.cube((30, 3.5, 2)).translate((MUNON / 2, -1.75, 1.35)).rotate((0, 0, g)) for g in (150, 210)], mf.OpType.Add)
        s.append(hacia_x(a if l > 0 else a.mirror((1, 0, 0)), l).translate((BANCADAS[2] + l * 10.02, 0, 0)))
    return mf.Manifold.batch_boolean(s, mf.OpType.Add)


def soporte_sensor():
    """Soporte del sensor de detonación (manual, n.º 25), atornillado a los cuatro apoyos del valle."""
    m = Molde(1.0)
    m.origen, m.ejes = np.array([-76., -60, 190]), [np.arange(a, b, 1.0, np.float32) for a, b in ((-76, 76), (-60, 60), (190, 232))]
    m.campo = np.full([len(e) for e in m.ejes], 60, np.float32)
    todo = ((-76, 76), (-60, 60), (190, 232))
    esquinas = []
    for l in (1, -1):
        for x in (-37, 37):
            p = matriz(l) @ [x, -73, 203, 1]
            esquinas.append(tuple(p))
            t = a_bancada(l)
            def oreja(X, Y, Z, x=x, t=t):
                a, b, c = t(X, Y, Z)
                return dprisma(np.hypot(a - x, b + 73) - 10.5, c, 196.2, 206, 1.5)
            m.mas(todo, oreja, 3)
    xy = [esquinas[i][:2] for i in (0, 1, 2, 3)]
    orden = sorted(xy, key=lambda p: math.atan2(p[1], p[0]))
    m.mas(todo, lambda x, y, z: dprisma(dpoligono(x, y, orden), z, 209, 214, 1.5), 4)
    m.mas(todo, lambda x, y, z: dprisma(dtrazo(x, y, orden + orden[:1], 3.5), z, 210.5, 219, 1.5), 4)
    for a, b in ((0, 2), (1, 3)):
        m.mas(todo, lambda x, y, z: dprisma(dtrazo(x, y, [orden[a], orden[b]], 2.5), z, 207, 218, 1.5), 4)
    m.mas(todo, lambda x, y, z: dprisma(np.hypot(x, y) - 11, z, 206, 224, 1), 4)
    cuerpo = m.malla().simplify(0.05).as_original()
    corte = [rosca(8, 1.25, 16).translate((0, 0, 222)), cil(14, 10).translate((0, 0, 222))]
    for l in (1, -1):
        corte += [k.translate((x, -73, z)).transform(matriz(l)) for x in (-37, 37) for k, z in ((cil(4.4, 40), 190), (cil(9.5, 30), 205), (cil(12.5, 16), 180.2))]
    corte = mf.Manifold.batch_boolean(corte, mf.OpType.Add).as_original()
    s = max((cuerpo - corte).decompose(), key=lambda t: t.volume())
    return s, {cuerpo.original_id()}


def tornillos_soporte():
    s = []
    for l in (1, -1):
        for x in (-37, 37):
            t = mf.Manifold.extrude(mf.CrossSection.circle(7.5, 6), 6).translate((0, 0, 207)) + cil(8.6, 1.8).translate((0, 0, 205.2)) + \
                cil(3.3, 22).translate((0, 0, 184)) - letras("7", 6.5, 2).translate((0, 0, 212.5))
            s.append(t.translate((x, -73, 0)).transform(matriz(l)))
    return mf.Manifold.batch_boolean(s, mf.OpType.Add)


def guias():
    """Casquillos guía de las culatas y el restrictor de aceite de cada una (hay dos en el catálogo; el paso de 1,8 mm es del usuario)."""
    restrictor = (cil(2.48, 10) - cil(0.9, 14).translate((0, 0, -2))).translate((*SUBIDA, CULATA - 11))
    return mf.Manifold.batch_boolean([restrictor.transform(matriz(l)) for l in (1, -1)] + [(cil(8.4, 17) - cil(6.6, 30).translate((0, 0, -5))).translate((x, -TY, CULATA - 9.8)).transform(matriz(l))
                                      for l in (1, -1) for x in EXTREMOS], mf.OpType.Add)


def tapones_galeria():
    """Tapones Allen de los dos extremos de la galería de aceite (el del frente está señalado en la foto)."""
    t = cil(10.5, 3.5) + perno(16, 1.5, 14, -10, 0.5) - mf.Manifold.extrude(mf.CrossSection.circle(4.6, 6), 8).translate((0, 0, -3))
    return mf.Manifold.batch_boolean([hacia_x(t, s).translate((s * F, 0, GALERIA)) for s in (1, -1)], mf.OpType.Add)


def tapones():
    copa = cil(17.4, 6) - cil(15.5, 6).translate((0, 0, 2))
    return mf.Manifold.batch_boolean([copa.rotate((-90, 0, 0)).translate((c, 64, 150)).transform(matriz(l))
                                      for l in (1, -1) for c in CILINDROS] +
                                     [hacia_x(cil(16.9, 4) - cil(15, 4).translate((0, 0, 1.5)), 1).translate((F - 6.9, y, z)) for y, z in TAPAS_TRAS], mf.OpType.Add)


def _barra(r, x1, x2):
    return hacia_x(cil(r, x2 - x1, n=96), 1).translate((x1, 0, 0))


def bancada_inferior(paso):
    """Cuatro sombreretes unidos por dos largueros en una sola pieza (manual, 11E-115, n.º 14)."""
    todo = ((-F - 6, F + 2), (-84, 84), (-77, 6))
    m = Molde(paso)
    m.origen, m.ejes = np.array([a for a, _ in todo], float), [np.arange(a, c, paso, np.float32) for a, c in todo]
    m.campo = np.full([len(e) for e in m.ejes], 60, np.float32)
    tramos = [(x - 10.5, x + 10.5) for x in BANCADAS]
    tramos[0], tramos[3] = (-F - 4, tramos[0][1]), (tramos[3][0], F - 13)   # los extremos cierran el hueco del bloque
    # perfil del corte 11E-7: sombrerete hasta -63 y alas que bajan hasta los largueros
    ala = [(48, -14), (52, -14), (78, -46), (78, -62), (66, -62), (48, -54)]
    sombrerete = lambda y, z: suave(suave(dprisma(np.abs(y) - ASIENTO + 0.1, z, -56, 6, 2), np.maximum(np.hypot(y, z) - 63, z), 4), dpoligono(np.abs(y), z, ala), 5)
    for x1, x2 in tramos:
        m.mas(todo, lambda x, y, z: dprisma(sombrerete(y, z), x, x1, x2, 2), 4)
    for s in (-1, 1):
        m.mas(todo, lambda x, y, z: dcaja((x, y, z), (-6, s * 72, -59), (F - 8, 6, 13), 2.5), 5)
        for x0 in BANCADAS[1:3]:   # media luna por fuera de cada apoyo central
            m.menos(todo, lambda x, y, z: np.hypot(x - x0, y - s * 83) - 11, 3)
    paso_contrapesos = [_barra(82, a + 10.5, c - 10.5) for a, c in zip(BANCADAS, BANCADAS[1:])]   # los largueros no tocan los contrapesos
    corte = paso_contrapesos + [_barra(COJINETE / 2, -F - 9, F + 9), mf.Manifold.cube((40, 200, 200), True).translate((-F - 19.9, 0, 0)), mf.Manifold.cube((500, 200, 20), True).translate((0, 0, 9.95))]
    corte += [mf.Manifold.cube((500, 40, 60), True).translate((0, s * (ASIENTO + 19.9), 20.3)) for s in (-1, 1)]   # guías laterales, hasta la cara del cárter
    corte += [cil(5.9, 90).translate((x, y, -80)) for x in BANCADAS for y in TORNILLOS_BANCADA]
    corte += [cil(11.5, 20).translate((x, y, -76)) for x in BANCADAS for y in TORNILLOS_BANCADA]
    flecha = mf.CrossSection([[(-9, 0), (-1, -6), (-1, -2.5), (8, -2.5), (8, 2.5), (-1, 2.5), (-1, 6)]])     # marca de "frente" del manual, hacia -x
    cuerpo = (m.malla().simplify(0.05) + mf.Manifold.extrude(flecha, 3.5).translate((BANCADAS[0] - 2, 0, -64.2))).as_original()
    pieza = max((cuerpo - mf.Manifold.batch_boolean(corte, mf.OpType.Add).as_original()).decompose(), key=lambda t: t.volume()), {cuerpo.original_id()}
    # cabeza de las fotos: hexágono de 17 sin arandela, esquinas rebajadas y cara hundida con el 10 marcado
    hexa = mf.Manifold.extrude(mf.CrossSection.circle(9.8, 6), 8) ^ (cil(8.4, 1.4, 9.8) + cil(9.8, 6.61).translate((0, 0, 1.39)))
    hexa -= cil(7.3, 1.8, 6.8).translate((0, 0, -1)) + letras("10", 7, 2).rotate((180, 0, 0)).translate((0, 0, 1.3))
    uno = perno(11, 1.25, 38, -33).rotate((180, 0, 0)) + cil(4.8, 61).translate((0, 0, -56.5)) + hexa.translate((0, 0, -64.05))
    bajo = [_barra(COJINETE / 2 - 0.02, x - 9.5, x + 9.5) - _barra(MUNON / 2, x - 12, x + 12) - mf.Manifold.cube((60, 100, 60), True).translate((x, 0, 29.95)) for x in BANCADAS]
    return {"bancada": pieza, "tornillos_bancada": (mf.Manifold.batch_boolean([uno.translate((x, y, 0)) for x in BANCADAS for y in TORNILLOS_BANCADA], mf.OpType.Add), set()),
            "cojinetes_bajos": (mf.Manifold.batch_boolean(bajo, mf.OpType.Add), set())}


def piezas(paso=1.3):
    """nombre -> (manifold, ids de fundición)."""
    p = {"bloque": bloque(paso), "soporte_sensor": soporte_sensor(), "tornillos_soporte": (tornillos_soporte(), set()),
            "cojinetes": (casquillos(), set()), "casquillos_guia": (guias(), set()), "tapones_agua": (tapones(), set()), "tapones_galeria": (tapones_galeria(), set()), **bancada_inferior(min(paso, 1.3))}
    for n, (m, _) in p.items():
        assert m.status() == mf.Error.NoError and m.volume() > 0, n
    for n in ("cojinetes", "casquillos_guia", "soporte_sensor", "bancada", "tornillos_bancada", "tapones_galeria"):
        choque = (p["bloque"][0] ^ p[n][0]).volume()
        assert choque < 60, f"{n} se mete {choque:.0f} mm3 en el bloque"
    return p


def guardar_stl(ruta, v, c):
    t = np.zeros(len(c), [("n", "<f4", 3), ("v", "<f4", (3, 3)), ("a", "<u2")])
    t["v"] = v[c]
    ruta.write_bytes(b"6G72".ljust(80) + np.uint32(len(c)).tobytes() + t.tobytes())


def triangulos(m, crudos):
    """(vértices mm, caras, True si la cara es de fundición)."""
    k = m.to_mesh()
    n = np.diff(k.run_index) // 3
    return k.vert_properties[:, :3], k.tri_verts, np.repeat([i in crudos for i in k.run_original_id], n)


# ---------- escena ----------

# "foto1" es la vista de la primera foto, sin el soporte del sensor; "roscas", un primer plano de la culata;
# "corte" parte el bloque por una fila de tornillos de culata; "circuitos" enseña el agua y el aceite por dentro
VISTAS = {"circuitos": (-0.7, -0.75, 0.55), "corte": (-0.25, -1.0, 0.25), "foto1": (-0.62, 0.0, 1.0), "roscas": (-0.5, -0.75, 1.0), "valle": (-0.75, 0.0, 1.3), "frente": (-1.0, -0.55, 0.45), "lateral": (-0.35, -1.0, 0.35),
          "atras": (1.0, 0.75, 0.5), "abajo": (-0.25, 0.0, 1.0)}


def escena(partes, tono="#3f3b38", mancha="#64391f", propio=None, relieve=0.55):
    """`propio`: material de cada pieza que no es del bloque, como (tipo, color, rugosidad); con "pieza*", el de sus caras en bruto."""
    import bpy
    import estudio3d as e
    from motor_6g72 import suavizar
    e.nueva()
    fundido = suavizar(e.material("mate", tono, relieve=relieve, grano=420, variacion=0.5, **{"Roughness": 0.6}), 0.0012, mancha)
    fresado = suavizar(e.material("acero", "#a19d95", relieve=0.04, grano=900, variacion=0.5, **{"Roughness": 0.37}), 0.0003)
    acero = e.material("acero", "#c9c8c4", **{"Roughness": 0.25})
    negro = e.material("acero", "#5a5650", variacion=0.4, **{"Roughness": 0.45})
    laton = e.material("laton", "#a5946a", variacion=0.4, **{"Roughness": 0.45})
    propio = {"tornillos_soporte": negro, "tapones_galeria": acero, "tornillos_bancada": negro, "cojinetes_bajos": acero, "cojinetes": acero, "casquillos_guia": acero, "tapones_agua": laton,
              **{n: e.material(t, c, **{"Roughness": r}) for n, (t, c, r) in (propio or {}).items()}}
    objetos = {}
    for n, (m, crudos) in partes.items():
        v, c, es_crudo = triangulos(m, crudos)
        d = bpy.data.meshes.new(n)
        d.from_pydata((v / 1000).tolist(), [], c.tolist())
        o = bpy.data.objects.new(n, d)
        bpy.context.collection.objects.link(o)
        for mat in ([propio[n], propio.get(n + "*", propio[n])] if n in propio else [fresado, fundido]):
            d.materials.append(mat)
        d.polygons.foreach_set("material_index", es_crudo.astype(np.int32))
        d.shade_smooth()
        d.set_sharp_from_angle(angle=math.radians(26))
        objetos[n] = o
    return objetos


def rayos_x(partes, q=None, nombre="bloque"):
    """La pieza `nombre` translúcida con sus huecos macizos: agua azul, aceite a presión ámbar y retornos verdes."""
    import bpy
    import estudio3d as e
    q, m = q or cortes(), partes[nombre][0]
    limite = m.hull().scale((0.9995,) * 3)
    q = {n: mf.Manifold.batch_boolean(sum((q[k] for k in ks), []), mf.OpType.Add) ^ limite
         for n, ks in (("agua", ("agua", "agua_fundida")), ("aceite", ("aceite",)), ("retorno", ("retorno",)))}
    # sin las paredes de los huecos, que coincidirían con las de los circuitos
    objetos = escena({"bloque": (m + q["agua"] + q["aceite"] + q["retorno"], set())})
    velo = e.material("mate", "#b9c0c8", **{"Roughness": 0.5, "Alpha": 0.13})
    objetos["bloque"].data.materials.clear()
    objetos["bloque"].data.materials.append(velo)
    objetos["bloque"].data.polygons.foreach_set("material_index", np.zeros(len(objetos["bloque"].data.polygons), np.int32))
    objetos["bloque"].visible_shadow = False
    bpy.context.scene.cycles.transparent_max_bounces = 64
    for n, tono in (("agua", "#1f6fd6"), ("aceite", "#e08a00"), ("retorno", "#3f9a4a")):
        v, c, _ = triangulos(q[n], set())
        d = bpy.data.meshes.new(n)
        d.from_pydata((v / 1000).tolist(), [], c.tolist())
        d.materials.append(e.material("mate", tono, **{"Roughness": 0.4}))
        o = bpy.data.objects.new(n, d)
        bpy.context.collection.objects.link(o)
        d.shade_smooth()
        d.set_sharp_from_angle(angle=math.radians(26))
        objetos[n] = o
    return objetos


def renderizar(objetos, carpeta, muestras, vistas=VISTAS, tam=(1600, 1200)):
    import bpy
    import estudio3d as e
    from mathutils import Matrix, Vector
    lista = list(objetos.values())
    if "abajo" in vistas and len(vistas) == 1:
        for o in lista:
            o.matrix_world = Matrix.Rotation(math.pi, 4, "X") @ o.matrix_world
        bpy.context.view_layer.update()
    e.estudio(fondo="#8d9096", tema="metal", intensidad=1.5)
    for n in vistas:
        for o in lista:
            o.hide_render = n == "foto1" and "soporte" in o.name
        e.camara(VISTAS[n], lista, lente=75, aire=0.93, tam=tam)
        cerca = {"roscas": ([GAPS[1] - 8, -20, CULATA, 1], (-0.3, -0.12, 0.3)), "corte": ([0, TY, 172, 1], (-0.1, -0.44, -0.02))}
        if n in cerca:
            c = bpy.context.scene.camera
            hacia = Vector(matriz(-1) @ cerca[n][0]) / 1000
            c.location = hacia + Vector(cerca[n][1])
            c.rotation_euler = (hacia - c.location).to_track_quat("-Z", "Y").to_euler()
        print(n, e.revisar(e.render(Path(carpeta) / f"{n}.png", muestras)), flush=True)


def partido(partes):
    """El conjunto sin lo que queda delante de la fila de tornillos de culata, para ver las roscas por dentro."""
    n = matriz(-1)[:, 1]
    d = float(n @ (matriz(-1) @ [0, TY, 0, 1]))
    return {k: (m.trim_by_plane(tuple(-n), -d), c) for k, (m, c) in partes.items() if not m.trim_by_plane(tuple(-n), -d).is_empty()}


def main(carpeta="salida/6g72_fundido", muestras=128, paso=1.3, *vistas):
    """Con `vistas`, solo esas; "abajo" da la vuelta al bloque y va en una llamada aparte."""
    carpeta = Path(carpeta)
    carpeta.mkdir(parents=True, exist_ok=True)
    partes = piezas(float(paso))
    for n, (m, _) in partes.items():
        print(n, m.num_tri(), "triángulos", round(m.volume() / 1000), "cm3")
        m = m.to_mesh()
        guardar_stl(carpeta / f"{n}.stl", m.vert_properties[:, :3], m.tri_verts)
    normales = [v for v in vistas or VISTAS if v not in ("abajo", "corte", "circuitos")]
    if normales:
        objetos = escena(partes)
        if int(muestras):
            renderizar(objetos, carpeta, int(muestras), normales)
        import estudio3d as e
        e.exportar_juego(carpeta / "bloque_6g72.glb", list(objetos.values()), 2_000_000)
    if int(muestras) and ("abajo" in vistas or not vistas):
        renderizar(escena(partes), carpeta, int(muestras), ["abajo"])
    if int(muestras) and ("circuitos" in vistas or not vistas):
        renderizar(rayos_x(partes), carpeta, int(muestras), ["circuitos"])
    if int(muestras) and ("corte" in vistas or not vistas):
        renderizar(escena(partido(partes)), carpeta, int(muestras), ["corte"])


if __name__ == "__main__":
    main(*sys.argv[1:])
