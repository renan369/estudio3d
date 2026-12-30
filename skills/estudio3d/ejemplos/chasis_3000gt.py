"""Chasis desnudo (carrocería monocasco en chapa) del Mitsubishi 3000GT SL 1994, tracción delantera.

Medidas en mm. x hacia atrás desde el agujero del travesaño de suspensión (punto 5 del manual), +y al lado derecho del coche,
z desde la línea de referencia. Cotas y contornos: «1991 Stealth Body Repair Manual» (3sx.com), láminas 2-32 a 2-38 (2WD) y
piezas 1-4 a 1-21, y puntos de soldadura 3-45 a 3-85; el Stealth comparte plataforma. Lo que el manual no acota se leyó de los dibujos (±15 mm) o es estimado:
curvatura de los paneles, profundidad del hueco de la rueda, nervios, y espesor de chapa (1,2 en todo).
El piso delantero sigue las secciones 1-9 y 1-19 y la planta 4-94 (sin cotas: la escala sale de los puntos de control y del alto del estribo).
El frente (barra y cubos de faro fijo, 1994 en adelante) sigue fotos de cortes reales, sin cota: su contorno es el del manual de 1991.

    ~/.venv3d/bin/python chasis_3000gt.py SALIDA            # .blend, .glb y carpeta para 3D Builds; siempre comprueba las cotas
"""
import sys
from pathlib import Path

import bpy  # antes que mathutils
import numpy as np
from mathutils.bvhtree import BVHTree
from mathutils import Vector
from mathutils.geometry import delaunay_2d_cdt

G = 1.2
# Espesores en mm por comienzo del nombre. Los pilares centrales salen del ejemplo de la 9-129; el resto son valores típicos, no medidos. Lo que no está aquí lleva G
GROSOR = {"Piso": .8, "Panel del salpicadero": 1.6, "Estribo exterior": 1, "Estribo interior": 1.2, "Refuerzo del estribo": 1.6, "Larguero delantero": 1.8, "Larguero trasero": 1.8, "Larguero bajo el piso": 1.8,
          "Torre delantera": 2, "Torre trasera": 2, "Asiento de la torre": 2, "Falda de la torre": 1.6, "Parche de la torre": 2, "Pilar central exterior": 1.4, "Pilar central interior": 1.5}
CUERDA = .5   # mm que puede separarse la malla de la superficie exacta
PIEZAS = {}   # nombre -> (vértices, triángulos, grupo)
FORMAS = {}   # nombre -> (f, contorno, agujeros, lados), para poner después las soldaduras

# Puntos de control de la lámina 2-32 (2WD): x, |y|, z, diámetro del agujero. 11 es la torre trasera vista por el amortiguador
PUNTOS = {1: (-1053, 502.5, 108, 7), 2: (-709, 512.5, 285, 25), 3: (-385, 552.5, 676, 11), 4: (-300, 583.5, 683, 0),
          5: (0, 432.5, 100, 15), 6: (1572, 577.5, 99, 25), 7: (2162, 420, 309, 24), 8: (2707, 512, 280, 35),
          9: (2135, 520, 640, 0)}

# Puntos de las láminas 2-36 a 2-38 (distancias reales en 3D): x, |y|, z, diámetro. El dibujo da el sitio aproximado y las cotas lo afinan.
# 17, 18, 19, 21 y 22 son muescas en el borde de la puerta; el 24 solo existe a la derecha y el 25 a la izquierda.
PUNTOS_B = {12: (112, 741, 690, 6.6), 13: (854, 552, 1075, 0), 15: (2272, 600, 812, 0), 23: (-1081, 410, 500, 0), 14: (1617, 368, 1089, 12), 16: (2912, 561, 765, 8.5), 17: (641, 648, 900, 8), 18: (1455, 556, 1054, 8), 19: (394, 745, 507, 8),
            20: (467, 722, 265, 0), 21: (1291, 736, 253, 8), 22: (1535, 721, 773, 8), 24: (-642, 575, 466, 7), 25: (-699, 575, 427, 9), 26: (-835, 735, 583, 6.6), 28: (5, 0, 734, 5),
            29: (-1097.5, 517.5, 137, 7), 32: (1491, 791, 505, 14), 33: (1600, 665, 818, 8), 34: (-1181, 0, 496, 6.6), 35: (500, 0, 220, 6.6), 36: (1900, 0, 338, 7)}   # el 36 no lleva cota en el manual: x de la planta 4-94, altura de tres fotos de los bajos
CERROJO = [(-1140, 44.4, 475, 3.3), (-1140, -59.6, 475, 3.3)]   # punto 30: 658 y 671 no son iguales, así que va corrido a la izquierda


# ---------- chapa ----------
def I(x, xs, ys):
    return np.interp(x, xs, ys)


def S(x, xs, ys):
    """Interpolación suave (Hermite sin rebotes) por los puntos dados."""
    xs, ys = np.asarray(xs, float), np.asarray(ys, float)
    d = np.diff(ys) / np.diff(xs)
    m = np.r_[d[0], [0 if a * b <= 0 else 2 * a * b / (a + b) for a, b in zip(d[:-1], d[1:])], d[-1]]
    x = np.clip(np.asarray(x, float), xs[0], xs[-1])
    i = np.clip(np.searchsorted(xs, x, "right") - 1, 0, len(xs) - 2)
    h = xs[i + 1] - xs[i]
    t = (x - xs[i]) / h
    return ((2 * t**3 - 3 * t**2 + 1) * ys[i] + (t**3 - 2 * t**2 + t) * h * m[i] + (3 * t**2 - 2 * t**3) * ys[i + 1]
            + (t**3 - t**2) * h * m[i + 1])


def rr(u, v, a, b, r=None, giro=0, n=4):
    """Contorno de rectángulo redondeado; con r=None es una ranura (o un círculo si a == b). Recibe cuánto encogerse."""
    def forma(k=0):
        w, h = a / 2 - k, b / 2 - k
        q = min(w, h) if r is None else max(min(r - k, w, h), 1)
        m = max(n, int(q / 12) + 3)
        ang = np.concatenate([np.linspace(s, s + np.pi / 2, m) for s in np.arange(4) * np.pi / 2])
        cx = np.repeat([w - q, q - w, q - w, w - q], m)
        cy = np.repeat([h - q, h - q, q - h, q - h], m)
        p = np.c_[cx + q * np.cos(ang), cy + q * np.sin(ang)]
        p = p[np.linalg.norm(p - np.roll(p, 1, 0), axis=1) > .3]
        c, s = np.cos(np.radians(giro)), np.sin(np.radians(giro))
        return p @ np.array([[c, s], [-s, c]]) + (u, v)
    return forma


def circ(u, v, r):
    return rr(u, v, 2 * r, 2 * r)


def dentro(p, poli):
    x, y = p[:, 0, None], p[:, 1, None]
    a, b = np.asarray(poli), np.roll(poli, -1, 0)
    with np.errstate(divide="ignore", invalid="ignore"):
        cruza = ((a[:, 1] > y) != (b[:, 1] > y)) & (x < (b[:, 0] - a[:, 0]) * (y - a[:, 1]) / (b[:, 1] - a[:, 1]) + a[:, 0])
    return cruza.sum(1) % 2 == 1


def _dist(p, linea):
    a, b = linea[:-1], linea[1:]
    d = b - a
    t = np.clip(((p[:, None] - a) * d).sum(2) / np.maximum((d * d).sum(1), 1e-9), 0, 1)
    return np.linalg.norm(p[:, None] - a - t[..., None] * d, axis=2).min(1)


def _densa(p, paso):
    s = [p[:1]]
    for a, b in zip(p[:-1], p[1:]):
        k = max(1, int(np.ceil(np.linalg.norm(b - a) / paso)))
        s.append(a + (b - a) * np.arange(1, k + 1)[:, None] / k)
        s[-1][-1] = b      # exacto: si el principio y el fin de una vuelta difieren en 1e-14, la malla se abre ahí
    return np.concatenate(s)


def _ancho(p):
    """Ancho medio de un nervio. Al embutirlo la chapa se estira (8/3)(alto/ancho)²: con más de 0,27 de alto por ancho pasa del 20 % y se rompe."""
    q = np.roll(p, -1, 0)
    area, vuelta = abs((p[:, 0] * q[:, 1] - q[:, 0] * p[:, 1]).sum()) / 2, np.linalg.norm(q - p, axis=1).sum()
    return (vuelta - np.sqrt(max(vuelta ** 2 - 16 * area, 0))) / 4


def ranura(puntos, ancho):
    """Contorno de una nervadura que sigue una línea, con los extremos redondos. Recibe cuánto encogerse."""
    def forma(k=0):
        q, r = _densa(np.array(puntos, float), 25), ancho / 2 - k
        t = np.gradient(q, axis=0)
        a = np.arctan2(t[:, 1], t[:, 0])
        lado = lambda s: q + r * np.c_[np.cos(a + s), np.sin(a + s)]
        punta = lambda c, g: c + r * np.c_[np.cos(g), np.sin(g)]
        giro = np.linspace(np.pi / 2, -np.pi / 2, 8)[1:-1]
        return np.r_[lado(np.pi / 2), punta(q[-1], a[-1] + giro), lado(-np.pi / 2)[::-1], punta(q[0], a[0] + np.pi + giro)]
    return forma


def panel(nombre, contorno, f, agujeros=(), nervios=(), lineas=(), paso=60, g=G, grupo="piso", espejo=False, lado=None):
    """Chapa recortada y embutida. f(u, v) -> puntos (n, 3). Nervio: (forma, altura[, ancho del borde inclinado])."""
    contorno = np.asarray(contorno, float)
    cerrado = _densa(np.r_[contorno, contorno[:1]], paso)
    curvas, huecos, filas = [cerrado], [], []
    for a in agujeros:
        p = a()
        if not dentro(p, contorno).all():
            print("  aviso: agujero fuera de", nombre, p.mean(0).round())
            continue
        huecos.append(p)
        curvas.append(np.r_[p, p[:1]])
    for forma, alto, *borde in nervios:
        k = borde[0] if borde else min(abs(alto) * .9, 10)
        fuera, cima = forma(), forma(k)
        if not dentro(fuera, contorno).all() or any(dentro(fuera, h).any() or dentro(h, fuera).any() and not dentro(h, cima).all() for h in huecos):
            print("  aviso: nervio fuera de", nombre, fuera.mean(0).round())
            continue
        filas.append((fuera, cima, float(np.clip(alto, -.27 * _ancho(fuera), .27 * _ancho(fuera)))))
        curvas += [_densa(np.r_[fuera, fuera[:1]], paso), _densa(np.r_[cima, cima[:1]], paso)]
    curvas += [_densa(np.asarray(l, float), paso) for l in lineas]
    lo, hi = contorno.min(0), contorno.max(0)
    ejes = [np.linspace(a, b, max(2, int(round((b - a) / paso)) + 1)) for a, b in zip(lo, hi)]
    malla = np.stack(np.meshgrid(*ejes), -1).reshape(-1, 2)
    malla = malla[dentro(malla, contorno)]
    for c in curvas:
        if len(malla):
            malla = malla[_dist(malla, c) > paso * .33]
    pts, aristas = [], []
    for c in curvas:
        n = sum(map(len, pts))
        pts.append(c)
        aristas += [(n + i, n + i + 1) for i in range(len(c) - 1)]
    pts = np.concatenate(pts + [malla])
    # la malla se refina hasta separarse de la superficie exacta menos de CUERDA, y deja aristas de 4 mm en los quiebres
    for vuelta in range(8):
        v2, _, caras, *_ = delaunay_2d_cdt([Vector(p) for p in pts], aristas, [], 0, 1e-3)
        uv = np.array([tuple(p) for p in v2])
        T = np.array([c for c in caras if len(c) == 3])
        c = uv[T].mean(1)
        # solo lo de dentro del contorno y fuera de los agujeros
        a, b = uv[T[:, 1]] - uv[T[:, 0]], uv[T[:, 2]] - uv[T[:, 0]]
        ok = dentro(c, contorno) & (np.abs(a[:, 0] * b[:, 1] - a[:, 1] * b[:, 0]) > 1e-6)
        for h in huecos:
            ok &= ~dentro(c, h)
        T = T[ok]
        A = np.unique(np.sort(np.r_[T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]], 1), axis=0)
        Q, medio = np.asarray(f(*uv.T), float), uv[A].mean(1)
        lejos = np.linalg.norm(np.asarray(f(*medio.T), float) - Q[A].mean(1), axis=1) > CUERDA
        lejos &= np.linalg.norm(Q[A[:, 0]] - Q[A[:, 1]], axis=1) > 4
        if vuelta == 7 or not lejos.any():
            break
        for p in medio[lejos]:   # nunca pegado a otro punto: saldrían triángulos sin altura
            if np.abs(pts - p).max(1).min() > .5:
                pts = np.r_[pts, [p]]
    usados, T = np.unique(T, return_inverse=True)
    uv, T = uv[usados], T.reshape(-1, 3)
    P = np.asarray(f(uv[:, 0], uv[:, 1]), float)
    if filas:
        e = .5
        N = np.cross(f(uv[:, 0] + e, uv[:, 1]) - f(uv[:, 0] - e, uv[:, 1]), f(uv[:, 0], uv[:, 1] + e) - f(uv[:, 0], uv[:, 1] - e))
        N /= np.maximum(np.linalg.norm(N, axis=1), 1e-9)[:, None]
        for fuera, cima, alto in filas:
            en = dentro(uv, cima) | (_dist(uv, np.r_[cima, cima[:1]]) < .05)
            P[en] += N[en] * alto
    FORMAS[nombre] = f, contorno, huecos, (1, -1) if espejo else (-1,) if lado == "izq" else (1,)
    guarda(nombre, P, T, g, grupo, espejo, lado)


def guarda(nombre, P, T, g, grupo, espejo=False, lado=None):
    """Da espesor a la chapa y la apunta; con espejo hace las dos manos."""
    g = next((e for k, e in GROSOR.items() if nombre.startswith(k)), g)
    N = np.zeros_like(P)
    n = np.cross(P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]])
    vale = np.linalg.norm(n, axis=1) > 1e-6
    T, n = T[vale], n[vale]
    for k in range(3):
        np.add.at(N, T[:, k], n)
    N /= np.maximum(np.linalg.norm(N, axis=1), 1e-9)[:, None]
    m = len(P)
    todas = np.concatenate([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]])
    clave = todas[:, 0].astype(np.int64) * m + todas[:, 1]
    borde = todas[~np.isin(todas[:, 1].astype(np.int64) * m + todas[:, 0], clave)]
    a, b = borde.T
    V = np.r_[P + N * g / 2, P - N * g / 2]
    F = np.r_[T, T[:, ::-1] + m, np.c_[a, a + m, b], np.c_[b, a + m, b + m]]
    if espejo:
        PIEZAS[nombre + " der."] = (V, F, grupo)
        PIEZAS[nombre + " izq."] = (V * (1, -1, 1), F[:, ::-1], grupo)
    elif lado == "izq":
        PIEZAS[nombre] = (V * (1, -1, 1), F[:, ::-1], grupo)
    else:
        PIEZAS[nombre] = (V, F, grupo)


def redondea(p, r, n=3, cerrada=False):
    """Redondea las esquinas de una sección de k puntos: siempre salen los mismos, para poder unir secciones."""
    p = np.asarray(p, float)
    if r < .5:
        return np.r_[p, p[:1]] if cerrada else p
    k = len(p)
    s = [] if cerrada else [p[:1]]
    for i in range(0 if cerrada else 1, k if cerrada else k - 1):
        o, a, b = p[i], p[i - 1], p[(i + 1) % k]
        da, db = np.linalg.norm(a - o), np.linalg.norm(b - o)
        q = min(r, da * .45, db * .45)
        A, B = o + (a - o) * q / max(da, 1e-9), o + (b - o) * q / max(db, 1e-9)
        t = np.linspace(0, 1, n)[:, None]
        s.append((1 - t)**2 * A + 2 * t * (1 - t) * o + t**2 * B)
    if not cerrada:
        s.append(p[-1:])
    s = np.concatenate(s)
    return np.r_[s, s[:1]] if cerrada else s


def perfil(nombre, secciones, agujeros=(), nervios=(), r=8, cerrada=False, suave=True, paso=60, muescas=(), **k):
    """Chapa que pasa por varias secciones (listas de puntos xyz con el mismo número de esquinas).

    Un agujero puede ser (x, y, z, radio) en el coche. Si no, agujeros y nervios van en (avance, desarrollo) en mm: avance desde la primera sección y desarrollo desde el primer punto.
    Muesca: (x, y, z, radio), media luna mordida en el primer borde."""
    M = np.array([redondea(s, r, cerrada=cerrada) for s in secciones])
    av = np.r_[0, np.cumsum(np.linalg.norm(np.diff(M, axis=0), axis=2).mean(1))]
    de = np.r_[0, np.cumsum(np.maximum(np.linalg.norm(np.diff(M, axis=1), axis=2).mean(0), .05))]

    def f(u, v):
        u, v = np.clip(u, 0, av[-1]), np.clip(v, 0, de[-1])
        j = np.clip(np.searchsorted(de, v, "right") - 1, 0, len(de) - 2)
        t = ((v - de[j]) / (de[j + 1] - de[j]))[:, None]
        if suave and len(av) > 2:
            Q = np.empty((len(u), 2, 3))
            for c in range(len(de)):
                for e in range(3):
                    q = S(u, av, M[:, c, e])
                    for lado in (0, 1):
                        si = j + lado == c
                        Q[si, lado, e] = q[si]
        else:
            i = np.clip(np.searchsorted(av, u, "right") - 1, 0, len(av) - 2)
            w = ((u - av[i]) / (av[i + 1] - av[i]))[:, None]
            Q = np.stack([M[i, j + q] * (1 - w) + M[i + 1, j + q] * w for q in (0, 1)], 1)
        return Q[:, 0] * (1 - t) + Q[:, 1] * t
    L, D = av[-1], de[-1]
    if any(isinstance(a, tuple) for a in agujeros):
        q = np.stack(np.meshgrid(np.linspace(0, L, int(L / 4)), np.linspace(0, D, int(D / 2))), -1).reshape(-1, 2)
        Q = f(q[:, 0], q[:, 1])
        fino = np.stack(np.meshgrid(*[np.arange(-4, 4.1, .5)] * 2), -1).reshape(-1, 2)

        def busca(a):
            c = q[np.linalg.norm(Q - a[:3], axis=1).argmin()] + fino
            o = c[np.linalg.norm(f(c[:, 0], c[:, 1]) - a[:3], axis=1).argmin()]
            # redondo en la chapa ya formada, no en el desarrollo: se deshace lo que estira cada dirección
            d = np.array([[1, 0], [0, 1]]) * 1.
            J = ((f(*(o + d).T) - f(*(o - d).T)) / 2).T
            w, U = np.linalg.eigh(J.T @ J)
            return lambda k=0: circ(0, 0, a[3])(k) @ (U / np.sqrt(np.maximum(w, .04))) @ U.T + o
        agujeros = [busca(a) if isinstance(a, tuple) else a for a in agujeros]
    lineas = [[(0, d), (L, d)] for d in de[1:-1]]
    if not suave:
        lineas += [[(a, 0), (a, D)] for a in av[1:-1]]
    borde = [(0, 0)]
    q = np.linspace(0, L, int(L))
    Q = f(q, 0 * q)
    for u, r in sorted((q[np.linalg.norm(Q - m[:3], axis=1).argmin()], m[3]) for m in muescas):
        borde += [(u - r * np.cos(a), r * np.sin(a)) for a in np.linspace(0, np.pi, 9)]
    panel(nombre, borde + [(L, 0), (L, D), (0, D)], f, agujeros, nervios, lineas, paso, **k)


def punto(k, s=1):
    """Agujero de control k del manual, para `perfil`."""
    x, y, z, d = (PUNTOS | PUNTOS_B)[k]
    return x, s * y, z, d / 2


def sim(media):
    """Contorno completo a partir de la mitad derecha (y >= 0), como (x, y)."""
    m = [tuple(p) for p in media]
    return m + [(x, -y) for x, y in m[::-1] if y > 1e-6]


def ambos(formas):
    return formas + [lambda k=0, f=f: f(k) * (1, -1) for f in formas]


# ---------- piso ----------
def z_piso(x):
    return I(x, [80, 400, 1220, 1400], [48, 38, 26, 40])


# ancho de la base y de la cima del túnel, medidos en la planta de la lámina 4-94 y la sección 1
TUNEL_X, TUNEL_BASE, TUNEL_CIMA = [60, 200, 400, 810, 950, 1400], [250, 215, 235, 240, 212, 205], [120, 105, 128, 130, 97, 110]

# bolsillos de los costados traseros del túnel (x, y, largo, ancho), medidos en la foto de un coche sin alfombra (unos 20 mm); hondura estimada
BOLSILLOS = (916, 142, 36, 30), (984, 137, 36, 30), (1053, 139, 36, 34), (1093, 156, 26, 26), (1139, 164, 40, 26), (872, 198, 28, 22), (1204, 158, 14, 24), (1252, 140, 18, 56)
# lado derecho, medido en otra foto del mismo coche: los cuatro de delante son espejo y los de atrás no
BOLSILLOS_DER = BOLSILLOS[:2] + ((1046, 139, 36, 34), (1088, 165, 36, 20), (1141, 135, 28, 17), (1174, 160, 42, 18), (872, 198, 28, 22), (1223, 156, 22, 14), (1257, 137, 28, 52))
COSTILLAS = 330, 420, 510, 600   # nervios de los costados del refuerzo del túnel
# Medido con seis fotos de los bajos de un coche de tracción delantera, orientadas entre sí (unos 10-15 mm de error); alturas estimadas.
# Solo se ve la mitad derecha, porque el escape tapa la otra: la izquierda es espejo
HUECO = [850, 875, 972, 1018], [0, 21, 21, 0]
COSTURA = [(142, 0), (142, 88), (165, 125), (193, 160), (196, 178), (182, 212), (190, 262), (207, 310), (212, 430), (310, 590), (310, 711)]   # donde el piso monta sobre el faldón del salpicadero
HOYOS = (189, 32), (210, 52), (289, 50), (382, 65), (499, 49), (568, 82), (706, 88), (905, 28), (1268, 33)
HOYOS_CENTRO = 382, 569, 670, 708, 992
# nervios que cruzan el túnel: x a cada distancia del centro; el cuarto tiene un quiebro
CRUCES = [[(250, 0), (250, 100), (239, 182)], [(340, 0), (340, 90), (298, 182)], [(428, 0), (428, 90), (369, 182)], [(535, 0), (535, 68), (508, 112), (489, 182)], [(631, 0), (631, 90), (596, 182)]]


def banda(eje, ancho):
    """Nervio que sigue un eje (x, y) de y creciente, simétrico al eje del coche."""
    e = np.array([(x, -y) for x, y in eje[:0:-1]] + eje, float)

    def forma(k=0):
        y = np.linspace(e[0, 1] + k, e[-1, 1] - k, 41)
        x, w = np.interp(y, e[:, 1], e[:, 0]), ancho / 2 - k
        return np.r_[np.c_[x - w, y], np.c_[x + w, y][::-1]]
    return forma


def tunel(x, y):
    x, y = np.asarray(x, float), np.abs(y)
    alto = S(x, [60, 250, 1000, 1400], [215, 190, 165, 175])
    base, cima = S(x, TUNEL_X, TUNEL_BASE), S(x, TUNEL_X, TUNEL_CIMA)
    t = np.clip((base - y) / (base - cima), 0, 1)
    return alto * t * t * (3 - 2 * t)


def fondo(x, y):
    """Piso delantero sin embutir: canal para los tubos junto al túnel y subida hacia el estribo (láminas 1-19 y 4-94)."""
    canal = I(np.abs(y), [305, 320, 385, 405, 645, 665], [0, 21, 21, 0, 18, 33])
    # solo a la izquierda, hueco de la goma del escape entre el túnel y el canal: sitio y altura medidos en las fotos de los bajos
    canal = np.maximum(canal, I(x, *HUECO) * I(y, [-320, -190, -140], [1, 1, 0]) * (np.asarray(y) > -320))
    return z_piso(x) + tunel(x, y) + canal * I(x, [84, 170, 1330, 1385], [0, 1, 1, 0])


def piso():
    f = lambda x, y: np.c_[x, y, fondo(x, y)]
    xs = np.linspace(215, 1383, 22)
    orilla = lambda e: [[(x, s * float(S(x, TUNEL_X, e))) for x in xs] for s in (1, -1)]
    mezcla = lambda k: [a * k + b * (1 - k) for a, b in zip(TUNEL_BASE, TUNEL_CIMA)]
    lin = sum([orilla(mezcla(k)) for k in (1, .75, .5, .25, 0)], []) + [[(max(215, a), s * y), (1383, s * y)] for y, a in ((305, 0), (320, 0), (385, 0), (405, 0), (645, 316), (665, 316)) for s in (1, -1)] + [[(x, -320), (x, -140)] for x in HUECO[0]] + [[(850, -y), (1018, -y)] for y in (140, 190)]
    # tapones delanteros y hueco del freno de mano: planta de la lámina 4-94; los traseros, de las fotos de los bajos; los relieves llanos, del despiece 1-19 (sitio estimado)
    panel("Piso delantero", sim(COSTURA + [(1385, 711), (1385, 0)]), f,
          agujeros=ambos([circ(554, 545, 20), circ(1250, 455, 18), circ(1250, 252, 18)]) + [rr(1133, 0, 88, 114, 12), circ(933, -236, 5)],
          nervios=[(s, 3.5, 5) for s in ambos([circ(x, y, 13) for x, y in HOYOS]) + [circ(x, 0, 13) for x in HOYOS_CENTRO]] + [(banda(e, 36), -5, 7) for e in CRUCES]
          + [(s, 6) for s in ambos([circ(355, 590, 20), rr(1000, 545, 150, 24), rr(1060, 610, 150, 24)])] + [(s, -3, 5) for s in ambos([circ(1250, 455, 30), circ(1250, 252, 30)])]
          + [(rr(x, s * y, a + 4, b + 4, 6), -5) for s, q in ((-1, BOLSILLOS), (1, BOLSILLOS_DER)) for x, y, a, b in q],   # se ven desde abajo en la foto de un coche real
          lineas=lin, paso=70)
    # la chapa del salpicadero sigue bajo el piso y asoma por delante de su costura
    panel("Faldón del salpicadero", sim([(-46, 0), (-46, 118), (-27, 150), (34, 185), (74, 220), (84, 250), (84, 560), (86, 711)] + [(x + 14, y) for x, y in COSTURA[::-1]]),
          lambda x, y: np.c_[x, y, fondo(x, y) - 2.2 * np.clip((x - 90) / 38, 0, 1)], agujeros=ambos([circ(123, 646, 8), circ(126, 588, 8), circ(132, 509, 8)]), nervios=[(s, 2, 3) for s in ambos([circ(160, 256, 9)])],
          lineas=[[(95, s * y), (a, s * y)] for y, a in ((305, 210), (320, 215), (385, 215), (405, 215), (645, 316), (665, 316)) for s in (1, -1)] + [[(95, s * (b * k + c * (1 - k))), (150, s * (b * k + c * (1 - k)))] for b, c in [(235, 112)] for k in (0, .25, .5, .75, 1) for s in (1, -1)], paso=50)
    tapa = lambda x, y: np.c_[x, y, fondo(x, y) + 5 - 3.8 * np.clip((np.abs(y) - S(x, TUNEL_X, TUNEL_BASE) + 12) / 14, 0, 1)]
    ancho = lambda x: float(S(x, TUNEL_X, TUNEL_BASE)) + 18
    # refuerzo del túnel: lo cubre entero y muere sobre el piso; dos barras a lo ancho y hoyos redondos donde toca al piso
    panel("Refuerzo del túnel", sim([(130, 0)] + [(x, ancho(x)) for x in np.linspace(130, 1335, 20)] + [(1335, 0)]), tapa,
          agujeros=[circ(500, 0, 3.3), rr(955, 0, 26, 46, 10)],
          nervios=[(rr(x, 0, 28, 200), 7, 7) for x in (530, 685)] + [(circ(x, y, 13), -3.5, 5) for x in (170, 255, 340, 425, 608, 750) for y in (-62, 62)]
          + [(circ(1290, y, 13), -3.5, 5) for y in (-52, 52)] + [(rr(395, 0, 70, 54, 12), 5)]
          + [(s, 5) for s in ambos([rr(x, 212, 22, 34) for x in COSTILLAS])] + [(rr(x, s * y, a, b, 5), -3) for s, q in ((-1, BOLSILLOS), (1, BOLSILLOS_DER)) for x, y, a, b in q],
          lineas=[l for k in (1, .75, .5, .25, 0) for l in [[(x, s * float(S(x, TUNEL_X, mezcla(k)))) for x in np.linspace(130, 1335, 20)] for s in (1, -1)]] + [[(x, -190), (x, -140)] for x in HUECO[0]])
    # soporte del freno de mano, sobre el refuerzo (tamaño estimado)
    zc = float(tapa(np.array([1085.]), np.array([0.]))[0, 2]) + 1.4
    perfil("Soporte del freno de mano", [[(x, y, zc + z) for y, z in ((-66, 0), (-46, 0), (-38, 38), (38, 38), (46, 0), (66, 0))] for x in (1045, 1125)], r=5, grupo="refuerzo", paso=30,
           agujeros=[(1067, 0, zc + 38, 6), (1103, 0, zc + 38, 6)])
    # doble piso: baja sobre el túnel, escalón, llano y unión con el piso contra el estribo (secciones de las láminas 1-19 y 4-94)
    cont = [(189, 160), (189, 600), (309, 700), (374, 711), (690, 711), (690, 160)]
    alto = lambda y: I(y, [206, 262, 645, 684, 711], [97, 75, 75, 34.4, 34.4])
    sobre = lambda x, y: np.c_[x, y, np.maximum(z_piso(x) + alto(y), tapa(x, y)[:, 2] + 1.4)]
    fila = np.linspace(262, 656, 7)
    panel("Piso superior", cont, sobre, agujeros=[circ(540, 560, 24)], espejo=True, paso=75, lineas=[[(192, y), (688, y)] for y in (206, 262)] + [[(330, y), (688, y)] for y in (645, 684)],
          nervios=[(circ(x, 458, 17), -7, 7) for x in fila] + [(circ(x, 290, 15), -6, 6) for x in (235, 320, 405, 490, 575)]
          + [(rr(x, 358, 22, 110), 6) for x in (278, 363, 448, 533, 618)] + [(rr(x, 560, 22, 110, None, .6), 6) for x in (340, 420, 630)])
    omega = lambda x, y, z, a, h: [(x + d, y, float(fondo(x + d, y)) + z) for d in (-a / 2 - 18, -a / 2)] + [(x - a / 2 + 10, y, h), (x + a / 2 - 10, y, h)] + [
        (x + d, y, float(fondo(x + d, y)) + z) for d in (a / 2, a / 2 + 18)]
    QUIEBRES = 305, 320, 385, 405, 645, 665   # donde el piso cambia de pendiente
    base = lambda y: 8 if y < 270 else 2
    alma = lambda x, y, h: float(z_piso(x) + tunel(x, y)) + h
    # sitio de los dos travesaños: planta de la lámina 4-94
    perfil("Travesaño del asiento delantero", [omega(750, y, base(y), 74, alma(750, y, float(I(y, [135, 175, 215, 262, 420, 645, 709], [46, 60, 74, 81, 81, 88, 110])))) for y in
           (135, 175, 215, 262, *QUIEBRES, 709)], suave=False, espejo=True,
           agujeros=[circ(330, 74, 9), circ(480, 74, 9)], paso=70)
    # el trasero termina al pie del túnel: su lengüeta sube por debajo del refuerzo y no se ve (lámina 1-19 y foto); no está modelada
    TRAS = (1151, 190, 59), (1151, 215, 66), (1151, 280, 73), (1109, 352, 75), (1109, 645, 78), (1109, 709, 103)
    tx, ty, th = zip(*TRAS)
    tope = lambda x, y: alma(x, y, float(I(y, ty, th)))
    perfil("Travesaño del asiento trasero", [omega(I(y, ty, tx), y, base(y), 74, tope(I(y, ty, tx), y)) for y in sorted({*ty, *QUIEBRES})], suave=False,
           espejo=True, agujeros=[(1151, 262, tope(1151, 262), 6), (1109, 560, tope(1109, 560), 6)], paso=70)
    for nom, x, y in (("interior", 1151, 262), ("exterior", 1109, 560)):
        panel(f"Placa de tuerca del asiento {nom}", rr(x, y, 50, 34 if y < 300 else 64, 8)(), lambda u, v, z=tope(x, y) - 2.6: np.c_[u, v, 0 * u + z], agujeros=[circ(x, y, 6)], espejo=True, grupo="refuerzo", paso=30)
    # arco soldado bajo el túnel, a la altura del travesaño del asiento (sitio y ancho medidos en las fotos de los bajos), y refuerzo de la palanca, entre el piso y el refuerzo del túnel (lámina 1-19)
    arco = lambda y, x, h: (x, y, float(z_piso(x) + tunel(x, y)) - h)
    perfil("Travesaño del túnel", [[arco(y, *q) for q in ((718, 3), (735, 3), (742, 23), (800, 23), (807, 3), (824, 3))] for y in np.linspace(-250, 250, 41)], r=5, grupo="estructura", paso=50, agujeros=[(771, s * 156, float(arco(156, 771, 23)[2]), 7) for s in (1, -1)])
    X = [(-95, -80), (-60, -80), (-40, -45), (40, -45), (60, -80), (95, -80), (95, -50), (70, -25), (70, 25), (95, 50), (95, 80), (60, 80), (40, 45), (-40, 45), (-60, 80), (-95, 80), (-95, 50), (-70, 25), (-70, -25), (-95, -50)]
    panel("Refuerzo de la palanca", [(608 + a, b) for a, b in X], lambda x, y: tapa(x, y) - (0, 0, 2.5), agujeros=[circ(608, 0, 12)] + [circ(608 + a, b, 5) for a in (-80, 80) for b in (-66, 66)],
          grupo="refuerzo", paso=35)
    larg = lambda x: [(x, y, z_piso(x) + 73) for y in (396, 418)] + [(x, y, float(fondo(x, y)) + 1.6) for y in (428, 488)] + [(x, y, z_piso(x) + 73) for y in (498, 520)]
    perfil("Larguero bajo el piso", [larg(x) for x in (110, 170, 400, 686)], espejo=True, grupo="estructura", agujeros=[(x, 458, float(fondo(x, 458)) + 1.6, 18) for x in fila])


# ---------- piso trasero ----------
YF = ([1385, 1700, 1752, 1800, 1900, 2050, 2110, 2230, 2320, 2540, 2645, 2660, 2790, 2950], [715, 715, 675, 643, 580, 510, 480, 470, 480, 555, 589, 733, 690, 690])
YF_DER = ([2320, 2540, 2680, 2760, 2815, 2845, 2950], [480, 555, 578, 582, 612, 690, 690])   # el paso de rueda derecho llega más atrás (lámina 3-84)
ZT = ([1385, 1560, 1640, 1800, 1860, 1900, 1950, 1985, 2020, 2110], [246, 250, 268, 312, 331, 351, 392, 428, 434, 434])   # hombros, sobre los largueros
# a los lados del túnel: dos huecos hondos para sentarse, rampa de 45° y llano. Medido comparando parches de tres fotos de los bajos de un coche
# de tracción delantera (unos 10 mm de error entre x = 1530 y 2000); delante de 1530 es estimado
ZC = ([1385, 1410, 1445, 1480, 1530, 1590, 1650, 1710, 1740, 1800, 1830, 1860, 1890, 1920, 1950, 1980, 2000, 2020, 2110], [246, 246, 205, 160, 137, 146, 170, 196, 209, 247, 265, 293, 324, 355, 387, 420, 431, 434, 434])


def z_trasero(x):
    return I(x, [2285, 2375, 2460, 2660, 2715, 2950], [436, 402, 380, 374, 386, 388])


def piso_trasero():
    # la joroba sigue al túnel y muere en la nervadura central (dibujo 32F0023 de la lámina 2-38); sube por detrás
    # del borde delantero, que en la foto de un coche 4x4 sin alfombra es recto. Altura estimada
    joroba = lambda x, y: np.clip(I(x, [1387, 1435, 1560, 1680, 1742, 1830], [246, 301, 258, 247, 256, 268]) - I(x, *ZC), 0, None) * np.clip((I(x, [1387, 1560], [200, 155]) - np.abs(y)) / I(x, [1387, 1560], [90, 70]), 0, 1)
    orilla = ([1385, 1560, 1700, 1820, 1900, 1980, 2110], [505, 515, 518, 512, 478, 440, 400])   # borde de dentro del larguero trasero
    hombro = lambda x, y: np.clip((np.abs(y) - I(x, *orilla) + 60) / 60, 0, 1)
    f = lambda x, y: np.c_[x, y, I(x, *ZC) * (1 - hombro(x, y)) + S(x, *ZT) * hombro(x, y) + joroba(x, y) + I(x, [2056, 2064], [0, 6])]
    huella = redondea([(1624, 543), (1808, 543), (1808, 604), (1742, 652), (1624, 652)], 20, cerrada=True)[:-1]   # sobre el larguero: planta 2-32
    borde = [(max(x, 1390), y - 2) for x, y in zip(*YF) if x < 2100] + [(2100, float(I(2100, *YF)) - 2)]
    panel("Piso del asiento trasero", sim([(1382, 0), (1382, 700)] + borde + [(2100, 0)]), f,
          # siete nervaduras de largos distintos, el asiento cuadrado de la central y los dos tapones: lámina 1-20 y fotos por arriba y por abajo.
          # El escalón de x = 2060 es donde empieza a montar sobre el piso del maletero
          nervios=[(rr((a + 2052) / 2, y, 2052 - a, 42), 8, 9) for a, y in ((1955, 0), (1830, 103), (1830, -103), (1757, 222), (1757, -222), (1855, 342), (1855, -342))]
          + [(rr(1905, 0, 80, 70, 10), 5, 6), (rr(1815, 0, 76, 34, 12), 5, 5)] + [(rr(2035, s * 159, 32, 46, 9), -3, 4) for s in (1, -1)] + [(s, 9, 9) for s in ambos([lambda k=0: huella * (1 - k / 54) + np.array([1712, 597]) * k / 54])],
          lineas=[[(1387, s * a), (1560, s * b), (1840, s * b)] for s in (1, -1) for a, b in ((110, 85), (200, 155))] + [[(x, s * (y - d)) for x, y in zip(*orilla) if x < 2110] + [(2098, s * (396 - d))] for s in (1, -1) for d in (0, 60)]
          + [[(x, -485), (x, 485)] for x in (*ZC[0][1:-6], 1560)] + [[(x, -400), (x, 400)] for x in (1980, 2000, 2020, 2056, 2064)],
          paso=75, agujeros=[circ(1900, 0, 3.5), circ(1827, 0, 3.3)] + ambos([circ(2035, 159, 9)]))
    bajo = lambda x, y: f(x, y) - (0, 0, 3)   # los refuerzos van por debajo: en las fotos no asoma ninguno por arriba
    panel("Refuerzo delantero del asiento", [(1398, -205), (1446, -205), (1462, -120), (1462, 120), (1446, 205), (1398, 205)], lambda x, y: bajo(x, y) - (0, 0, 2.5), grupo="refuerzo", paso=40,
          nervios=[(rr(1428, 0, 24, 170), -5)] + [(rr(1424, s * 155, 20, 60), -5) for s in (1, -1)])
    panel("Refuerzo del cinturón trasero", rr(1740, 0, 90, 280, 8)(), bajo, grupo="refuerzo", paso=35, agujeros=[circ(1741, s * 93, 6) for s in (1, -1)], nervios=[(circ(1741, s * 93, 21), -7) for s in (1, -1)] + [(rr(1740, 0, 80, 24), -5)])   # sitio, tamaño y tuercas: dos fotos de los bajos
    # canal con tres nervios, del refuerzo del cinturón al punto 36: las mismas fotos
    panel("Soporte del asiento partido", rr(1850, 0, 124, 92, 8)(), bajo, grupo="refuerzo", paso=30, agujeros=[circ(1900, 0, 4)], nervios=[(rr(1838, y, 90, 15), -4) for y in (-28, 0, 28)])
    frente = lambda y, z: np.c_[np.full(len(y), 1387.), y, z]
    b = [(-726, 42)] + [(y, float(fondo(1385, y)) + 1.6) for y in np.linspace(-212, 212, 41)] + [(726, 42), (726, 243), (-726, 243)]
    panel("Travesaño del piso trasero", b, frente, agujeros=[circ(280, 150, 14), circ(-640, 150, 16), circ(640, 150, 16)])
    # fondo del travesaño: monta bajo el piso, sigue al túnel y sube por detrás hasta el piso del asiento. Contorno medido en dos fotos de los bajos
    # (unos 10-15 mm de error); la pared de atrás no se ve y es estimada
    def seccion(y):
        a, b = I(abs(y), [110, 138, 190], [1379, 1371, 1349]), I(abs(y), [60, 139, 190], [1486, 1463, 1452])
        llano = float(fondo(1385, y))
        z = llano + float(I(abs(y), [110, 190], [-12, 13]))
        # la pestaña va bajo el piso; a los lados pasa por debajo del larguero trasero
        alto = lambda x: float(f(np.array([x]), np.array([y]))[0, 2]) - (5) if abs(y) < 540 else 94
        return [(a, y, float(fondo(a, y)) - 3), (1390, y, llano - 3), (b, y, z), (b + 3, y, alto(b + 3)), (b + 18, y, alto(b + 18))]
    ys = [0, 30, 60, 85, 110, 124, 138, 151, 164, 177, 190, 215, 250, 305, 320, 385, 405, 425, 485, 533, 547, 645, 665, 698]
    perfil("Fondo del travesaño del piso trasero", [seccion(y) for y in [-y for y in ys[:0:-1]] + ys], suave=False, r=6, grupo="estructura", paso=60,
           agujeros=[(x, s * y, seccion(y)[1][2] + (x - 1390) / (seccion(y)[2][0] - 1390) * (seccion(y)[2][2] - seccion(y)[1][2]), q) for x, y, q in ((1415, 282, 5.5), (1407, 109, 11), (1436, 611, 7)) for s in (1, -1)])
    # la pared delantera del piso del asiento monta sobre el travesaño. Nervaduras: lámina 1-20 y foto de un coche sin alfombra (unos 20 mm de error;
    # el relieve, hacia la cabina y de 8 mm, es estimado); el agujero solo está a la derecha
    yb = np.linspace(-212, 212, 41)
    panel("Pared delantera del piso del asiento", [(-700, 95)] + [(y, max(95, float(fondo(1385, y)) + 14)) for y in yb] + [(700, 95), (700, 244), (-700, 244)], lambda y, z: frente(y, z) - (4, 0, 0),
          agujeros=[circ(280, 150, 12)], nervios=[(rr(y, 157, 42, 92, 10), -8) for y in (-602, -497, -377, -242, 189, 360, 508)])
    panel("Refuerzo del amarre", rr(642, 150, 78, 62, 10)(), lambda y, z: frente(y, z) + (2.6, 0, 0), agujeros=[circ(640, 150, 10)], nervios=[(rr(642, 173, 50, 9), 3)], espejo=True, grupo="refuerzo", paso=25)
    # maletero con el hueco de la rueda de repuesto (T125/90D16), corrido al lado derecho: cúpula al centro y canal ovalado alrededor, que por delante llega al travesaño.
    # Sale de la sección D y la planta de la lámina 3-71 y de la cámara de una foto del maletero vacío: las dos medidas coinciden a unos 15 mm. El centro, la ventana y el desagüe, corregidos con las plantas 2-32 y 4-94
    cx, cy = 2618, 65
    CUPULA = [68, 89, 118, 154, 197, 240, 265], [478, 475, 457, 421, 393, 368, 365]
    largo = lambda x: np.where(x < cx, 330, 332)

    def f2(x, y):
        r, re = np.hypot(x - cx, y - cy), np.hypot((x - cx) / largo(x), (y - cy) / 320)
        fuera = z_trasero(x)
        fuera = fuera + np.clip(438 - fuera, 0, None) * np.clip((380 - np.abs(y)) / 180, 0, 1) * I(x, [2300, 2470], [1, 0])
        canal = I(r, *CUPULA) + 14 * np.clip((cx - x) / 300, 0, 1) * np.clip((r - 200) / 80, 0, 1)
        k = I(re, [.875, 1], [0, 1])
        return np.c_[x, y, fuera * k + (1 - k) * canal]
    a = np.linspace(0, 2 * np.pi, 72, endpoint=False)
    ovalo = lambda e: (lambda q: q[q[:, 0] < 2935])(np.c_[cx + e * largo(cx + np.cos(a)) * np.cos(a), cy + e * 320 * np.sin(a)])
    aros = [np.r_[q, q[:1]] for q in [circ(cx, cy, r)() for r in (*CUPULA[0][::-1], 45)]] + [ovalo(e) for e in (1, .97, .9, .875)]
    # empieza bajo el piso del asiento (láminas 1-20 y 2-32 y fotos de los bajos)
    DEL = [(2060, 503), (2110, 478), (2195, 470)]
    borde = [(2195, 470)] + [(x, y - 2) for x, y in zip(*YF) if x > 2250]
    vx, vy = 2585, 325   # ventana de la bomba, girada: solo a la derecha
    panel("Piso del maletero", [(x, -y) for x, y in DEL] + [(x, -y) for x, y in borde[1:]] + [(2950, 0)] + [(x, y - 2) for x, y in zip(*YF_DER) if x > 2250][::-1] + DEL[::-1], f2,
          agujeros=[circ(cx, cy, 9), circ(2722, -153, 21), rr(vx, vy, 165, 140, 26, 11), circ(2428, 75, 5), circ(2678, cy, 5), circ(2894, 79, 8), circ(2925, 662, 14)]
          + [circ(vx + a, vy + b, 3.5) for a, b in ((-137, 65), (80, 85), (127, -57), (-85, -80))],
          nervios=[(s, 8, 8) for s in [rr(x, (a + b) / 2, 44, a - b, 12) for x, a, b in ((2757, -268, -450), (2667, -271, -428), (2588, -263, -404), (2500, -245, -374), (2416, -206, -301), (2336, -195, -317))]
                   + [ranura([(2464, -428), (2588, -480), (2691, -511), (2771, -519)], 32), ranura([(2418, 429), (2555, 477), (2670, 505), (2780, 522)], 32), ranura([(2706, 386), (2800, 330)], 44),
                      rr(2333, 300, 42, 74, 12), rr(2792, 425, 42, 66, 12), rr(2872, 640, 30, 70, 10)]
                   + [rr(2715 + 52 * i, -632, 86, 24, None, 62) for i in range(4)] + [rr(2872, s * 520, 34, 70) for s in (1, -1)]] + [(rr(2606, -185, 110, 62, 14), 4), (rr(2122, 0, 14, 800), 4)],
          lineas=aros, paso=70)
    c = np.radians(np.arange(0, 360, 20))
    perfil("Soporte de la rueda de repuesto", [[(cx + r * np.cos(a), cy + r * np.sin(a), z) for a in c] for r, z in ((44, 479.5), (23, 480), (20, 509), (10, 510))], r=.01, cerrada=True, suave=False, grupo="refuerzo", paso=30)
    # su centro cae en x = 2223, 60 mm detrás del punto 7: planta de la lámina 2-32, escalada con sus propias cotas
    caja = lambda y, z0, z1, w: [(2170 - w, y, z1), (2180, y, z1), (2186, y, z0), (2260, y, z0), (2266, y, z1), (2274 + w, y, z1)]
    placa = lambda y, a, b, z=309: [(a, y, z), (a + 8, y, z), (a + 16, y, z), (b - 16, y, z), (b - 8, y, z), (b, y, z)]
    # la placa del extremo acaba en el canto de fuera del larguero (planta 2-32); la atraviesa el perno trasero
    M = [placa(471, 2140, 2303), placa(455, 2136, 2310), placa(430, 2132, 2316), placa(366, 2130, 2322)] + [caja(y, 309, 429, 10) for y in (322, 200)]
    perfil("Travesaño trasero inferior", [[(x, -y, z) for x, y, z in q] for q in M] + M[::-1], suave=False, grupo="estructura", r=5, paso=50,
           agujeros=[punto(7, s) for s in (1, -1)] + [(2222, 0, 309, 7), (2190, -447, 309, 7), (2190, 447, 309, 7)] + [(2226, s * 431, 309, 9) for s in (1, -1)], nervios=[])
    pega = lambda x, y, d=4: (x, y, f2(np.array([x]), np.array([y]))[0, 2] - d)   # sigue por debajo la forma del piso
    # lo sujetan dos estribos de chapa, abiertos por el centro (piezas 9 de la lámina 1-20 y 3 de la 3-73)
    for l, y0, x1, w in (("izq.", -206, 2415, 60), ("der.", 164, 2375, 72)):
        U = redondea([(2289, y0 - w), (2345, y0 - w), (x1, y0 - 24), (x1, y0 + 24), (2345, y0 + w), (2289, y0 + w)], 26, n=5)
        n = desplaza(U, 1) - U
        perfil(f"Soporte delantero del tanque {l}", [[(x + 16 * a, y + 16 * b, 313), (x, y, 313), pega(x, y, 6), pega(x - 13 * a, y - 13 * b, 3)] for (x, y), (a, b) in zip(U, n)], r=5, grupo="refuerzo", paso=30)
    perfil("Travesaño trasero superior", [caja(y, 520, 441, 10) for y in (-366, -300, 0, 300, 366)], suave=False, grupo="estructura",
           agujeros=[circ(366 + s * y, 136, r) for s in (1, -1) for y, r in ((154, 7.5), (182, 2.8), (108, 2.8))] + [circ(366 - y, 111, 3.5) for y in (20, 112)],
           nervios=[(rr(366 + y, 62, 46, 50, 8), 5) for y in (-150, -50, 50, 150)])
    perfil("Extensión del travesaño superior", [[(x + s * d, y, z + h) for x, s, z in ((2160, -1, 444), (2180, -1, 444), (2186, -1, 523), (2260, 1, 523), (2266, 1, 444), (2284, 1, 444))] for y, d, h in ((318, 2, 0), (350, 4, 1), (369, 16, 10))],
           suave=False, espejo=True, grupo="refuerzo", paso=35)
    perfil("Travesaño de cola", [[pega(2820, y), pega(2834, y), (2842, y, 322), (2898, y, 322), pega(2906, y), pega(2925, y)]
           for y in np.linspace(-440, 440, 45)], suave=False, grupo="estructura", paso=40)


PERNOS_TRAS = ("delantero", 2054, 458, 34), ("trasero", 2226, 431, 28)   # los del subchasis: x, |y| y media longitud de su apoyo


def pared_rueda(x):
    """|y| de la pared de dentro del paso de rueda trasero."""
    return S(x, ARCO_IN[:, 0], I(ARCO_IN[:, 0], *YF))


def largueros_traseros():
    # planta de la lámina 2-32, corregida con los puntos 6, 7 y 8 y con la media de los dos lados (unos 10 mm de error); los cortes, de la 1-21
    dentro = lambda x: S(x, [1420, 1510, 1560, 1680, 1780, 1850, 1900, 1950, 2000, 2050, 2100, 2140, 2280, 2400, 2500, 2600, 2700, 2970],
                         [575, 570, 552, 548, 547, 531, 505, 481, 455, 430, 401, 391, 391, 422, 446, 470, 480, 480])
    fuera = lambda x: np.where((np.asarray(x) > 1820) & (np.asarray(x) < 2350), pared_rueda(x) + 3, S(x, [1420, 1510, 1560, 1700, 1780, 1860, 2290, 2420, 2500, 2600, 2700, 2970], [668, 664, 649, 649, 645, 608, 480, 506, 520, 540, 548, 548]))
    xs = [1425, 1510, 1572, 1680, 1780, 1860, 1960, 1985, 2012, 2125, 2290, 2420, 2480, 2550, 2640, 2700, 2745, 2965]
    # desde x = 2420 la pestaña va pegada por debajo al piso del maletero
    alto = np.r_[S(xs[:11], [1420, 1560, 1640, 1800, 1860, 1900, 1950, 1985, 2020, 2285, 2375], [243, 246, 262, 306, 325, 344, 385, 421, 428, 430, 396]), 387, 377.8, 375.8, 372.8, 380.8, 384.8, 385.8]
    fondo_l = lambda x: I(x, [1420, 1510, 1660, 1790, 1900, 2012, 2120, 2290, 2330, 2470, 2970], [118, 132, 195, 225, 255, 306, 311, 311, 306, 280, 280])
    # junto a la rueda no hay pestaña por fuera: la pared sube recta y se suelda al paso de rueda (cortes B, C y D)
    ala = lambda x, b, t: (x, b + 1, t + 16) if 1820 < x < 2350 else (x, b + 22, t)
    U = [[(x, a - 22, t), (x, a - 5, t), (x, a, z), (x, b, z), (x, b + (1 if 1820 < x < 2350 else 5), t), ala(x, b, t)] for x, a, b, t, z in zip(xs, dentro(xs), fuera(xs), alto, fondo_l(xs))]
    M = np.array([redondea(s, 8) for s in U])
    av = np.r_[0, np.cumsum(np.linalg.norm(np.diff(M, axis=0), axis=2).mean(1))]
    de = np.r_[0, np.cumsum(np.linalg.norm(np.diff(M, axis=1), axis=2).mean(0))][-1]
    perfil("Larguero trasero", U, espejo=True, grupo="estructura", paso=65,
           agujeros=[punto(8)] + [(x, y, float(fondo_l(x)), 8) for _, x, y, _ in PERNOS_TRAS] + [circ(av[11], de / 2, 10), circ(av[9] - 15, de / 2, 14), circ(av[5] + 45, de / 2, 9)])
    # refuerzo, tabiques y pernos de dentro (lámina 1-21, versión 2WD)
    R = [[(x, a - 2.5, z + 48), (x, a + 2.5, z + 2.6), (x, b - 2.5, z + 2.6), (x, b - 2, z + 48)] for x, a, b, z in ((x, float(dentro(x)), float(fuera(x)), float(fondo_l(x))) for x in (*xs[1:-1], 2760))]
    perfil("Refuerzo del larguero trasero", R, espejo=True, grupo="refuerzo", paso=60, r=7, agujeros=[(*PUNTOS[8][:3], 21)] + [(x, y, float(fondo_l(x)) + 2.6, 9) for _, x, y, _ in PERNOS_TRAS])
    for nom, x in (("delantero", 1985), ("trasero", 2792)):
        t, b, w = float(S(x, xs, alto)), float(fondo_l(x)), float(fuera(x) - dentro(x)) / 2
        panel(f"Tabique {nom} del larguero trasero", [(5 - w, 6), (w - 5, 6), (w - 4, (t - b) * .75), (4 - w, (t - b) * .75)], lambda u, v, x=x, b=b: (lambda q: np.c_[q, (dentro(q) + fuera(q)) / 2 + u, b + v])(x + .35 * v * (x < 2100)),
              agujeros=[circ(0, 40, 9)], espejo=True, grupo="refuerzo", paso=30)
    # cada perno atraviesa una caja soldada dentro del larguero y lo retiene una tapa por encima: cortes C y D
    c = np.radians(np.arange(0, 360, 30))
    for nom, x, y, m in PERNOS_TRAS:
        b = float(fondo_l(x))
        perfil("caja", [[(x + d, dentro(x + d) + 7, b + 12), (x + d, dentro(x + d) + 5, b + 62), (x + d, fuera(x + d) - 6, b + 62), (x + d, fuera(x + d) - 6, b + 12)] for d in (-m, 0, m)], r=7, espejo=True, grupo="refuerzo", paso=35, agujeros=[(x, y, b + 62, 9)])
        perfil("tapa", [[(x + d, y - 20, b + 64), (x + d, y - 19, b + 77), (x + d, y + 19, b + 77), (x + d, y + 20, b + 64)] for d in (-20, 20)], r=4, espejo=True, grupo="refuerzo", paso=25)
        perfil("vástago", [[(x + 5.4 * np.cos(k), y + 5.4 * np.sin(k), z) for k in c] for z in (b + 72, 214)], r=.01, cerrada=True, espejo=True, grupo="refuerzo", paso=60)
        for l in ("der.", "izq."):
            une(f"Perno {nom} de la suspensión trasera {l}", "caja " + l, "tapa " + l, "vástago " + l)
    # soporte del brazo tirado, con el punto 6
    perfil("Soporte del brazo tirado", [[(x, 545, 196 + z), (x, 545, 112), (x, 555, 99), (x, 641, 99), (x, 652, 112), (x, 652, 196 + z)]
           for x, z in ((1470, -55), (1572, -12), (1690, 12))], r=6, espejo=True, grupo="estructura",
           agujeros=[punto(6), circ(60, 40, 8), circ(150, 40, 8)])
    perfil("Punta del larguero trasero", [[(x, 458, t), (x, 462, b), (x, 562, b), (x, 566, t)] for x, t, b in
           ((2780, 380, 276), (2836, 380, 228), (2870, 380, 204), (2905, 380, 212), (2932, 380, 238))], espejo=True, grupo="estructura",
           agujeros=[rr(100, 210, 40, 22)])


# ---------- pasos de rueda y torres ----------
ARCO_IN = np.array([(1640, 262), (1646, 330), (1665, 400), (1690, 455), (1725, 510), (1780, 565), (1860, 622), (1960, 672), (2125, 682),
                    (2290, 672), (2380, 648), (2470, 600), (2550, 530), (2605, 460), (2636, 405), (2642, 380)])
ARCO_IN_DER = np.r_[ARCO_IN[:9], [(2290, 676), (2480, 674), (2640, 664), (2760, 622), (2810, 545), (2826, 455), (2829, 392)]]   # el derecho, más largo y de fondo recto
ARCO_EX = np.array([(1742, 120), (1744, 230), (1752, 300), (1775, 365), (1815, 435), (1870, 490), (1945, 535), (2030, 564), (2150, 576),
                    (2270, 565), (2370, 530), (2440, 490), (2500, 455), (2535, 436), (2562, 430), (2590, 430)])


def y_aleta(x, zb):
    """Ancho de la aleta trasera en su borde bajo."""
    return S(x, [1600, 1750, 2050, 2400, 2650, 2800], [840, 872, 900, 904, 903, 889]) - 50 * np.clip((500 - zb) / 330, 0, 1) * I(x, [1750, 2050, 2400, 2550], [.3, 1, 1, .2]) - 6


def pasos_de_rueda():
    for lado, arco, yf in (("der", ARCO_IN_DER, tuple(np.r_[a[:9], b] for a, b in zip(YF, YF_DER))), ("izq", ARCO_IN, YF)):
        s = []
        for x, z in arco:
            yi, zf = float(I(x, *yf)), float(S(x, *ZT) if x < 2085 else z_trasero(x))
            z = max(z, zf + 6)
            k = min(1, (z - zf) / 260)
            s.append([(x, 805, z), (x, yi + 150 * k, z), (x, yi + 70 * k, z - 27 * k), (x, yi + 18 * k, z - 80 * k), (x, yi, z - 150 * k), (x, yi, zf)])
        # ventana por donde asoma la torre (láminas 1-18 y 2-32)
        M = np.array([redondea(q, 30) for q in s])
        av, de = (np.r_[0, np.cumsum(np.linalg.norm(np.diff(M, axis=e), axis=2).mean(1 - e))] for e in (0, 1))

        def en(x, z=None, y=None):   # (avance, desarrollo) de un punto de la pared
            m = M[np.abs(arco[:, 0] - x).argmin()]
            return float(np.interp(x, arco[:, 0], av)), float(np.interp(-z, -m[:, 2], de) if z else np.interp(-y, -m[:, 1], de))
        v0, v1 = en(2125, y=618)[1], en(2125, z=470)[1]
        clip = [en(x, z=z) for x, z in ((1770, 430), (1895, 520))]   # apoyos embutidos con ranura (láminas 1-18 y 3-85)
        perfil(f"Paso de rueda trasero interior {lado}.", s, lado=lado, r=30, paso=45, grupo="lateral",
               agujeros=[rr(en(2147, z=470)[0], (v0 + v1) / 2, 216, v1 - v0, 70)] + [rr(a, b + d, 16, 7, 2) for a, b in clip for d in (-20, 20)],
               nervios=[(rr(a, b, 34, 22, 5), 5) for a, b in clip])
        ex = np.array([[(a[0], y_aleta(*a) - 16, a[1] + 2), (a[0], y_aleta(*a) - 32, a[1] + 14), (b[0], 803 - 30 * (b[1] < 300), b[1] + 1)] for a, b in zip(ARCO_EX, arco)])
        perfil(f"Paso de rueda trasero exterior {lado}.", ex, lado=lado, r=6, paso=55, grupo="lateral")
    # torre del amortiguador (láminas 1-18, 3-85 y 4-7): una tira estampada que baja del arco al larguero, con el asiento embutido en medio
    x0, y0, _ = PUNTOS[9][:3]
    pared = lambda x, y=999: pared_rueda(x) - 476   # la misma curva que sigue el paso de rueda
    cinta("Torre trasera", x0, [(66, (772, 677), (772, 677)), (78, (705, 677), (705, 677)), (104, (650, 676), (645, 668)), (124, (600, 668), (622, 642)), (128, (560, 655), (570, 637.4)), (130, (528, 625), (470, 637.4)),
                               (130, (501, 590), (418, 634)), (128, (486, 545), (402, 608)), (125, (483, 505), (398, 556)), (120, (481, 468), (432, 484)), (106, (484, 440), (484, 440)), (98, (484, 402), (484, 402)), (93, (483, 318), (483, 318))],
          .15, lambda v: [lambda k=0: (lambda c: np.c_[c[:, 0], v(c[:, 1])])(circ(x0, y0, 92)())],
          lambda v: [(rr(x0 + d, float(v(705)), 24, 88, 9), 6) for d in (-36, 0, 36)] + [(rr(x0 + d, float(v(-1e9)) - 42, 52, 50, 7), 6) for d in (-34, 34)],
          pared=pared, paso=30, espejo=True, grupo="estructura")
    t = [(x0 + 90 * np.cos(a), y0 + 90 * np.sin(a)) for a in np.radians([45, 225])]
    panel("Asiento de la torre trasera", circ(x0, y0, 102)(), lambda x, y: np.c_[x, y, np.full(len(x), 640.)],
          agujeros=[circ(x0, y0, 38)] + [circ(a, b, 5.5) for a, b in t], espejo=True, paso=35, grupo="estructura")
    # aro de refuerzo con sus dos orejas
    ang = np.radians(np.arange(0, 360, 6))
    d = np.abs((ang - np.radians(45) + np.pi / 2) % np.pi - np.pi / 2)
    q = np.maximum(76, np.where(d < .165, 90 * np.cos(d) + np.sqrt(np.maximum(15 ** 2 - (90 * np.sin(d)) ** 2, 0)), 0))
    panel("Refuerzo de la torre trasera", np.c_[x0 + q * np.cos(ang), y0 + q * np.sin(ang)], lambda x, y: np.c_[x, y, I(np.hypot(x - x0, y - y0), [0, 40, 48, 60, 66], [653, 653, 648, 648, 643])],
          agujeros=[circ(x0, y0, 38)] + [circ(a, b, 5.5) for a, b in t], lineas=[np.r_[c, c[:1]] for c in (circ(x0, y0, r)() for r in (48, 60, 66))], espejo=True, paso=25, grupo="refuerzo")
    # escuadra de la repisa: baja del costado al piso y al travesaño por dentro, rodea el asiento y deja una ventana alta encima
    cinta("Escuadra de la repisa trasera", x0, [(70, (733, 750), (733, 750)), (74, (716, 734), (712, 732)), (100, (688, 712), (672, 694)), (140, (650, 700), (628, 658)), (160, (586, 692), (570, 653)), (168, (528, 672), (470, 653)),
                                              (170, (482, 624), (410, 648)), (172, (463, 552), (384, 612)), (174, (462, 490), (369, 550)), (178, (456, 450), (355, 492)), (182, (430, 441), (336, 442))],
          .36, lambda v: [rr(x0, float(v(674)), 86, 84, 36), lambda k=0: (lambda c: np.c_[c[:, 0], v(c[:, 1])])(np.array([(x0 + 106 * np.cos(a), y0 - 4 + 98 * np.sin(a)) for a in np.radians(np.arange(0, 360, 8))]))],
          pared=pared, corte=lambda s: [(x0 + 52, s), (x0 + 52, s - 78), (x0 - 52, s - 78), (x0 - 52, s)], paso=22, espejo=True, grupo="estructura")
    # ménsula de la repisa, delante de la torre: tapa de arriba y cara con dos nervios que cae sobre el paso de rueda
    P = [(750, 770), (748, 750), (614, 748), (604, 738), (600, 610), (0, 530), (0, 470)]
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(np.array(P[:5] + [(585, 530), (585, 470)], float), axis=0), axis=1))]

    def mensula(u, v):
        x = np.minimum(u, 1960)
        y = np.stack([np.minimum(p[0], I(x, *YF) + 6) if p[0] == 600 else np.full(len(x), p[0]) if p[0] else I(x, *YF) - 4 for p in P], 1)
        i = np.clip(np.searchsorted(s, v, "right") - 1, 0, len(s) - 2)
        k = (v - s[i]) / (s[i + 1] - s[i])
        z = np.array([p[1] for p in P], float)
        q = np.arange(len(x))
        return np.c_[x, y[q, i] * (1 - k) + y[q, i + 1] * k + (u - x), z[i] * (1 - k) + z[i + 1] * k]
    panel("Ménsula de la repisa trasera", [(1815, 0), (1960, 0), (1960, s[3]), (1997, s[3] + 6), (1990, s[3] + 66), (1962, s[4] - 14), (1959, s[6]), (1870, s[6]), (1845, s[5]), (1811, s[4]), (1809, s[3])], mensula,
          nervios=[(rr(1853, (s[3] + s[4]) / 2 + 12, 26, 104, 9), -9), (rr(1915, (s[3] + s[5]) / 2 + 4, 28, 176, 9), -9)] + [(rr(1890, s[1] + 70, 100, 26, 9), -5)], agujeros=[circ(1979, s[3] + d, 5) for d in (24, 58)],
          lineas=[[(1810, a), (1960, a)] for a in s[1:4]] + [[(1960, s[3] + 1), (1960, s[6] - 4)]], espejo=True, paso=30, grupo="refuerzo")


# ---------- frente ----------
def une(nombre, *otras):
    """Junta varias chapas soldadas en una sola pieza."""
    V, F, n = [], [], 0
    for o in otras:
        v, f, g = PIEZAS.pop(o)
        V.append(v)
        F.append(f + n)
        n += len(v)
    PIEZAS[nombre] = (np.concatenate(V), np.concatenate(F), g)


def agujeros_de_perno(lado, sube=0):
    """Paso de los pernos medio y trasero del bastidor por el fondo del larguero; el trasero lleva el casquillo hasta abajo."""
    return [(x, float(larguero(x, lado)[0]), float(larguero(x, lado)[3]) + sube, r) for x, r in ((-318, 8), (-90, 13.5))]


def refuerzos_del_larguero(lado):
    """Chapas de dentro del larguero, en su sitio según las secciones A a F de las láminas 1-13 y 1-14."""
    def tira(nombre, x0, x1, forma, n=9, **k):
        perfil(f"{nombre} {lado}.", [forma(x, *map(float, larguero(x, lado))) for x in np.linspace(x0, x1, n)], lado=lado, r=5, grupo="refuerzo", paso=50, **k)
    if lado == "izq":
        tira("Refuerzo exterior del larguero", -683, -365, lambda x, y, w, t, b: [(x, y + w / 2 - 2, t - 14), (x, y + w / 2 - 3, t - 32), (x, y + w / 2 - 11, t - 42),
             (x, y + w / 2 - 13, b + 38), (x, y + w / 2 - 6, b + 28), (x, y + w / 2 - 6, b + 12)])
        tira("Refuerzo delantero del larguero", -610, -395, lambda x, y, w, t, b: [(x, y + 8, t - 2), (x, y - w / 2 + 2, t - 2), (x, y - w / 2 + 6, b + 2), (x, y + 8, b + 2)])
    else:
        tira("Refuerzo delantero del larguero", -714, -389, lambda x, y, w, t, b: [(x, y + .3 * w, t - 2), (x, y, t - 2), (x, y, t - 52), (x, y - w / 2 + 3, t - 58), (x, y - w / 2 + 5, b + 30),
             (x, y - w / 2 + 26, b + 26), (x, y - w / 2 + 30, b + 2), (x, y + .3 * w, b + 2)], 13)
    sube = lambda t, b: b + min(100, .6 * (t - b))
    tira("Refuerzo trasero del larguero", -460 if lado == "izq" else -380, 66, lambda x, y, w, t, b: [(x, y + w / 2 - 5, sube(t, b)), (x, y + w / 2 - 8, b + 4), (x, y - w / 2 + 8, b + 4), (x, y - w / 2 + 5, sube(t, b))], 15, agujeros=agujeros_de_perno(lado, 4))
    # tabique inclinado (E) y soporte del absorbedor (A)
    y, w, _, b = map(float, larguero(-205, lado))
    h = w / 2 - 11
    panel(f"Tabique del larguero {lado}.", [(-h, 0), (h, 0), (h, 92), (-h, 92)], lambda u, v: np.c_[-222 + .8 * v, y + u, b + 7 + v], agujeros=[circ(0, 46, 11)], lado=lado, grupo="refuerzo", paso=30)
    y, w, t, b = map(float, larguero(-890, lado))
    h, k = w / 2 - 8, (t + b) / 2
    panel(f"Soporte del absorbedor {lado}.", rr(0, 0, 2 * h, t - b - 12, 8)(), lambda u, v: np.c_[-888 + 8 * np.clip((np.abs(u) - 20) / 14, 0, 1), y + u, k + v],
          agujeros=[rr(0, 0, 28, 24, 5)], lado=lado, grupo="refuerzo", paso=25)
    # los tres pernos del bastidor: brida, casquillo hasta el fondo y vástago (cortes D y F de la lámina 1-13; largo medido allí, unos 10 mm de error)
    for nom, x, z, fondo in (("delantero", -900, 172, 109), ("medio", -318, 328, 257.8), ("trasero", -90, 232, 134.4)):
        y, w, _, b = map(float, larguero(x, lado))
        a = (100 if nom == "delantero" else w - 22) / 2
        y = 537.5 if nom == "delantero" else y
        perfil("brida", [[(x + d, y - a, z + 16), (x + d, y - a, z), (x + d, y + a, z), (x + d, y + a, z + 16)] for d in (-26, 26)], r=4, lado=lado, grupo="refuerzo", paso=40, agujeros=[(x, y, z, 8)])
        c = np.radians(np.arange(0, 360, 30))
        perfil("casquillo", [[(x + 12 * np.cos(k), y + 12 * np.sin(k), q) for k in c] for q in (z - 1, fondo)], r=.01, cerrada=True, lado=lado, grupo="refuerzo", paso=40)
        perfil("vástago", [[(x + 5.4 * np.cos(k), y + 5.4 * np.sin(k), q) for k in c] for q in (z + 4, fondo - 83)], r=.01, cerrada=True, lado=lado, grupo="refuerzo", paso=60)
        une(f"Soporte del perno {nom} {lado}.", "brida", "casquillo", "vástago")


# Larguero delantero: x, y, ancho; y por lado x, alto y bajo. El derecho hace un arco sobre el palier (láminas 1-13 y 1-14)
LARG_X = [-1035, -900, -709, -560, -360, -210, -110, -45, 0, 60, 130]
LARG_Y = [540, 535, 525, 520, 512, 490, 462, 442, 433, 434, 436]
LARG_W = [88, 90, 100, 106, 110, 112, 116, 116, 116, 112, 104]
# desde x = -84 el larguero baja pegado por delante del salpicadero: en la cabina de un SL de 1994 no asoma nada
BAJA_X, BAJA_T, BAJA_B = [-110, -84, -74, -60, -45, 0, 40, 72], [410, 372, 318, 280, 248, 190, 130, 80], [172, 152, 145, 137, 128, 100, 72, 56]
LARG_Z = {"izq": (LARG_X[:6] + BAJA_X, [382, 384, 414, 416, 416, 416] + BAJA_T, [285, 278, 285, 272, 254, 252] + BAJA_B),
          "der": ([-1035, -900, -715, -670, -615, -560, -490, -425, -360, -325, -210] + BAJA_X,
                  [382, 384, 412, 440, 474, 479, 480, 478, 465, 457, 431] + BAJA_T,
                  [285, 278, 285, 294, 318, 338, 330, 292, 258, 254, 252] + BAJA_B)}


def cinta(nombre, x0, nudos, zona, agujeros=lambda v: [], nervios=lambda v: [], pared=None, corte=None, **k):
    """Chapa que sigue un recorrido en (y, z) y lleva una caja embutida al centro. Nudo: (medio ancho, orilla yz, centro yz).
    zona: parte del medio ancho que ocupa el canto de la caja. pared(x, y): cuánto se corre en y la orilla donde ya es pared. `agujeros` y `nervios` reciben v(y), el recorrido a cada y."""
    b, o, c = (np.array([q[i] for q in nudos], float) for i in range(3))
    s = np.r_[0, np.cumsum(np.maximum(np.linalg.norm(np.diff(c, axis=0), axis=1), 4))]

    def f(x, v):
        w = np.clip((1 - np.abs(x - x0) / S(v, s, b)) / zona, 0, 1)
        w = w * w * (3 - 2 * w)
        yo = S(v, s, o[:, 0])
        baja = 0 if pared is None else (1 - w * np.clip(np.hypot(yo - S(v, s, c[:, 0]), S(v, s, o[:, 1]) - S(v, s, c[:, 1])) / 20, 0, 1)) * pared(x, yo) * np.clip((640 - yo) / 110, 0, 1)
        return np.c_[x, (1 - w) * S(v, s, o[:, 0]) + w * S(v, s, c[:, 0]) + baja, (1 - w) * S(v, s, o[:, 1]) + w * S(v, s, c[:, 1])]
    q = np.linspace(0, s[-1], 24)
    lado = lambda m, v=q: [(x0 + m * float(S(a, s, b)), a) for a in v]
    fino = np.linspace(0, s[-1], 2000)
    y = np.minimum.accumulate(S(fino, s, c[:, 0]))
    v = lambda yy: np.interp(-np.asarray(yy, float), -y, fino)
    panel(nombre, lado(1) + (corte(s[-1]) if corte else []) + lado(-1)[::-1], f, agujeros(v), nervios(v), [lado(m, q[1:-1]) for e in (1 - zona, 1 - zona / 2) for m in (e, -e)], **k)


def larguero(x, lado):
    """Centro, ancho, alto y bajo del larguero delantero en x."""
    xs, t, b = LARG_Z[lado]
    return S(x, LARG_X, LARG_Y), S(x, LARG_X, LARG_W), S(x, xs, t), S(x, xs, b)


def largueros_delanteros():
    for lado in ("der", "izq"):
        xs = LARG_Z[lado][0]
        sec = [[(x, y + w / 2, t + I(x, [-110, -80], [22, 5])), (x, y + w / 2, t), (x, y + w / 2 - 4, b), (x, y - w / 2 + 4, b), (x, y - w / 2, t), (x, y + w / 2 - 6, t + I(x, [-110, -80], [6, 3]))]
               for x, y, w, t, b in ((x, *larguero(x, lado)) for x in xs)]
        cara = lambda x, z, r: (x, float(larguero(x, lado)[0] - larguero(x, lado)[1] / 2 + 2), z, r)   # cara de adentro; sitios por tres fotos
        perfil(f"Larguero delantero {lado}.", sec, lado=lado, r=9, grupo="estructura", paso=60,
               agujeros=agujeros_de_perno(lado) + [punto(2), punto(5), punto(24 if lado == "der" else 25)] + [(x, float(larguero(x, lado)[0] + larguero(x, lado)[1] / 2 - 2), z, 5) for x, z in ((-470, 372), (-430, 388), (-430, 356), (-505, 362), (-470, 340))] + [cara(x, z, r) for x, z, r in ((-315, 336, 13), (-645, 344, 4), (-714, 365, 4), (-900, 337, 5)) + (((-503, 438, 4), (-409, 430, 4)) if lado == "der" else ())])
        refuerzos_del_larguero(lado)
    for nom, y in (("exterior", 588), ("interior", 487)):
        s = 1 if nom == "exterior" else -1
        # contorno de la vista de lado de la lámina 1-13, a escala por el perno (x = -900) y el alto del larguero: el fondo es plano bajo el perno
        panel("Placa del extremo " + nom, [(-1035, 56), (-1010, 48), (-978, 48), (-962, 57), (-946, 77), (-930, 97), (-912, 101.5), (-873, 101.5), (-853, 110), (-844, 130), (-844, 306), (-852, 315), (-917, 315), (-917, 378), (-1035, 378)],
              lambda x, z, y=y, s=s: np.c_[x, y + 0 * x, z], agujeros=[rr(-1010, 74, 24, 24), rr(-972, 88, 34, 14, None, 50), rr(-931, 329, 20, 34), circ(-928, 175, 4), circ(-900, 162, 4)],
              nervios=[(rr(-925, 255, 18, 95), -5)] + ([(rr(-1004, z, 36, 62 - 8 * i, 12), 6) for i, z in enumerate((270, 178))] if s > 0 else []), espejo=True, grupo="frente", paso=55)
    perfil("Placa del extremo, cierre", [[(x, y, z) for x, z in ((-962, 68), (-937, 102), (-912, 108.5), (-862, 108.5), (-851, 128), (-851, 270))] for y in (490.5, 503, 572, 584.5)], r=8, agujeros=[(-900, 537.5, 108.5, 8)], espejo=True, grupo="frente", paso=45)
    # caja que lleva el larguero hasta el estribo por delante del salpicadero (pieza 8/11 de las láminas)
    ys = np.array([494, 560, 640, 712.])
    xd = lambda z: x_dash(ys, np.full(4, float(z)))
    perfil("Cajón trasero del larguero", [[(a - 12, y, 264), (b - 13, y, 250), (c, y, 246), (78, y, 49), (98, y, 43)] for y, a, b, c in zip(ys, xd(264), xd(250), xd(250) - 34)],
           r=5, espejo=True, grupo="estructura", paso=45, nervios=[(rr(110, 135, 90, 60, 14), 6)])
    # tirante entre el travesaño de abajo y la caja del faro
    perfil("Tirante del frente", [[(-1112, y, 421), (-1052, y, 421), (-1042, y, 400), (-1038, y, 226), (-1031, y, 222)] for y in (478, 505, 570, 597)], r=6, suave=False, espejo=True, grupo="frente", paso=45,
           agujeros=[rr(60, 112, 52, 46, 8)], nervios=[(rr(60, 190, 56, 80, 14), 7)])
    perfil("Gancho del travesaño delantero", [[(x, 512, 211), (x, 478, 208), (x, 432, 214), (x, 422, 290)] for x in (-1090, -1064)], r=12, lado="izq", grupo="frente", paso=30)
    # travesaño inferior delantero, en cajón y hundido en el centro
    # dos chapas, como en la sección de la lámina 1-9: exterior en C y interior metida dentro
    # la punta queda unos 14 mm más atrás que el centro y el escalón es corto (lámina 3-46 y tres fotos desde abajo)
    Y = [(s * y, d, a, b) for s, q in ((-1, ((585, 14, 104, 215), (456, 13, 102, 203), (424, 10, 64, 146), (406, 0, 48, 128))), (1, ((0, -8, 46, 124), (406, 0, 48, 128), (424, 10, 64, 146), (456, 13, 102, 203), (585, 14, 104, 215)))) for y, d, a, b in q]
    fuera = lambda y, d, a, b: [(x + d, y, z) for x, z in ((-1026, b + 8), (-1036, b), (-1067, b + 2), (-1110, b - 23), (-1112, (a + b) / 2 - 5), (-1112, a + 14), (-1100, a + 11), (-1036, a), (-1034, a - 10))]
    dentro_ = lambda y, d, a, b: [(x + d, y, z) for x, z in ((-1022, b + 5), (-1034, b - 3), (-1054, b - 4), (-1066, b - 24), (-1066, a + 26), (-1054, a + 9), (-1032, a + 3), (-1030, a - 9))]
    medio = lambda s: np.linalg.norm(np.diff([redondea(s(*q), 6) for q in Y], axis=0), axis=2).mean(1).sum() / 2   # avance del centro
    mf, md = medio(fuera), medio(dentro_)
    perfil("Travesaño delantero inferior", [fuera(*q) for q in Y], suave=False, grupo="frente", r=6,
           agujeros=[punto(k, s) for k in (1, 29) for s in (1, -1)] + [rr(mf + s * 200, 155, 60, 20) for s in (1, -1)]
           + [(-1106, y, 119, 4) for y in (276, 47, -78, -276)]
           # agujero grande de la punta, medido en la lámina 3-46; los demás, con la cámara de dos fotos (unos 15 mm de error a lo ancho y 10 a lo alto)
           + [(x, s * y, z, r) for s in (1, -1) for x, y, z, r in ((-1098, 475, 143, 15), (-1112, 361, 83, 9), (-1112, 278, 92, 10), (-1112, 265, 58, 3), (-1088, 325, 47, 6), (-1088, 352, 47, 4), (-1072, 541, 105, 3.5))],
           nervios=[(rr(mf, 62, 40, 78, 10), 4)] + [(rr(mf + q * 361, 114, 46, 40, 14), 3) for q in (1, -1)])   # el relieve rodea al agujero cuadrado
    perfil("Travesaño delantero inferior, cierre", [dentro_(*q) for q in Y], suave=False, grupo="frente", r=5,
           agujeros=[(*punto(1, s)[:3], 7) for s in (1, -1)] + [rr(md + q, 72, 70, 24, 8) for q in (-260, -90, 90, 260)])
    for s, l in ((1, "der."), (-1, "izq.")):
        # herradura de apoyo del radiador, detrás del travesaño
        w = np.radians(np.linspace(-90, 90, 13))
        arco = lambda r: [(-1012 + r * np.cos(k), s * 194 + r * np.sin(k)) for k in w]
        panel(f"Soporte del radiador {l}", [(-1034, s * 194 - 52), (-1022, s * 194 - 52), (-1012, s * 194 - 42)] + arco(42)[1:-1] + [(-1012, s * 194 + 42), (-1022, s * 194 + 52), (-1034, s * 194 + 52), (-1034, s * 194 + 25)] + arco(25)[::-1] + [(-1034, s * 194 - 25)],
              lambda x, y: np.c_[x, y, np.full(len(x), 138.)], grupo="frente", paso=22, g=7)
    # tirantes laterales (MB945097 y MB637528): de la esquina de la bandeja del faro a la punta del larguero. El anclaje de abajo es estimado, en la foto está suelto
    s = []
    for x, y, z in ((-822, 786, 520), (-836, 764, 494), (-858, 690, 430), (-884, 622, 352), (-892, 596, 322), (-892, 592, 288)):
        s.append([(x - 15, y + 9, z + 5), (x - 15, y, z), (x + 15, y, z), (x + 15, y + 9, z + 5)])
    perfil("Tirante lateral del frente", s, r=4, espejo=True, grupo="frente", paso=25, agujeros=[circ(14, 24, 5), circ(296, 24, 5)])
    # tirante vertical entre la barra del cerrojo y el travesaño (MB640920), visto en la foto de un frente desnudo; ancho estimado
    perfil("Tirante central del frente", [[(x - 15, 13, z), (x, 13, z), (x, -13, z), (x - 15, -13, z)] for x, z in ((-1132, 465), (-1130, 350), (-1128, 260), (-1126, 170), (-1123, 64))], r=4, suave=False, grupo="frente", paso=30,
           agujeros=[circ(d, 28, 4) for d in (12, 110, 220, 384)])


def orla(x):
    """Altura del borde alto de la caja del faro: sigue la barra por delante y sube hasta el marco (lámina 2-32)."""
    return I(x, [-1190, -1170, -1134, -1124, -1092, -1062, -1016, -950, -935, -862, -795], [478, 496, 496, 475, 475, 530, 535, 538, 568, 572, 598])


def desplaza(l, d):
    """Polilínea paralela a l, a distancia d por su izquierda."""
    l = np.asarray(l, float)
    t = np.diff(l, axis=0)
    n = np.c_[-t[:, 1], t[:, 0]] / np.linalg.norm(t, axis=1)[:, None]
    m = np.r_[n[:1], n[:-1] + n[1:], n[-1:]]
    m /= np.linalg.norm(m, axis=1)[:, None]
    return l + m * (d / np.maximum((m * np.r_[n[:1], n]).sum(1), .5))[:, None]


def faros_y_barra():
    # frente de 1994 en adelante, por fotos de cortes reales: barra con el borde alto atrás y cubo fijo de fondo plano y paredes altas
    ys = np.linspace(-401, 401, 9)
    xf = lambda y: -1216 + 34 * (y / 425) ** 2
    perfil("Barra superior delantera", [[(a, y, 458), (a + 6, y, 478), (a + 18, y, 496), (a + 52, y, 496), (a + 62, y, 475), (-1092, y, 475), (-1062, y, 530), (-1016, y, 535), (-1013, y, 508)]
           for y, a in zip(ys, xf(ys))], r=5, grupo="frente", paso=50,
           agujeros=[rr(401, 132, 288, 38, 12)] + [circ(401 + s * 250, 138, 8) for s in (1, -1)] + CERROJO + [punto(34)] + [circ(401 + s * 300, 244, 6) for s in (1, -1)])
    perfil("Soporte del cerrojo del capó", [[(a + 2, y, 455), (a + 16, y, 424), (a + 52, y, 422), (a + 64, y, 472), (-1094, y, 472), (-1065, y, 524)] for y, a in zip(ys, xf(ys))], r=5, grupo="frente", paso=50,
           agujeros=[rr(401, 156, 272, 32, 10)] + [(x, y, 472, 5) for x, y, *_ in CERROJO])
    cont = [(-1186, 402), (-1180, 500), (-1150, 612), (-1095, 715), (-1020, 785), (-930, 818), (-795, 812), (-795, 540), (-806, 497), (-868, 406), (-1010, 404), (-1035, 402)]
    pared = [(-1200, 440), (-1060, 440), (-960, 450), (-895, 455), (-858, 510), (-842, 560), (-838, 760), (-836, 840)]
    suelo = np.array(pared + [(-1300, 840), (-1300, 440)])
    # detalles medidos sobre la foto de la pieza original suelta (MB907979/980, 1994-99) en 3sx.com; profundidades estimadas
    fondo = lambda x, y: 424 + 10 * np.clip((y - 600) / 200, 0, 1) + 24 * np.clip((x + 935) / 70, 0, 1) - 7 * np.clip(np.minimum(29 - np.abs(x + 974), 39 - np.abs(y - 628)) / 6, 0, 1)

    def cubo(x, y):
        q = np.c_[x, y]
        t = np.where(dentro(q, suelo), np.clip(1 - _dist(q, np.array(pared, float)) / 42, 0, 1), 1)
        return np.c_[x, y, fondo(x, y) + (orla(x) - fondo(x, y)) * t * t * (3 - 2 * t)]
    ventana = lambda: np.array([(-854, 595), (-854, 680), (-866, 695), (-866, 567)], float)
    placa = lambda k=0: np.array([(-1140 + k, 600 - k), (-1020 - k, 600 - k), (-1020 - k, 558 + k), (-1082 - k, 558 + k), (-1082 - k, 522 - k), (-1020 - k, 522 - k), (-1020 - k, 500 + k), (-1140 + k, 500 + k)], float)
    for lado in ("der", "izq"):
        panel(f"Caja del faro {lado}.", cont, cubo, lado=lado, grupo="frente", paso=40,
              agujeros=[ventana, rr(-971, 526, 54, 46, 9), circ(-974, 628, 12), circ(-818, 775, 12), circ(-1087, 666, 5), circ(-1006, 724, 5), circ(-968, 716 if lado == "der" else 690, 4), circ(-1041, 716, 4),
                        circ(-820, 640, 4), circ(-960, 425, 8), circ(-1040, 420, 6), circ(-835, 735, 3.3)] + ([circ(-955, 735, 15)] if lado == "izq" else []),
              nervios=[(placa, 6, 5)],
              lineas=[desplaza(pared, d) for d in (0, 10, 21, 32, 42)] + [[(x, 395), (x, 436)] for x in (-1170, -1134, -1124, -1092, -1062, -1016, -950, -935, -862)] + [[(-935, 500), (-935, 800)]] + [[(-974 + a * q, 628 + b * r) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1), (-1, -1))] for q, r in ((29, 39), (23, 33))])
    orilla = [(-1033, 401), (-1010, 402.5), (-950, 402.5), (-935, 402.5), (-867, 404), (-804, 496), (-793, 540)]
    perfil("Extensión de la caja del faro", [[(x + a, y + b, float(orla(x)) + 1), (x, y, float(orla(x)) - 2), (x, y, float(orla(x)) - 44), (x + a, y + b, float(orla(x)) - 48)]
           for (x, y), (a, b) in zip(orilla, desplaza(orilla, 14) - orilla)], r=4, suave=False, espejo=True, grupo="frente", paso=45)
    # labio delantero y costado del faro, y su orilla
    lab = [(-1186, 402), (-1184, 500), (-1156, 616), (-1100, 721), (-1023, 792), (-930, 826), (-797, 820)]
    # orilla baja por delante, que sube hacia el marco, con el canto doblado hacia abajo: por la foto de un frente desnudo
    alt = [490, 450, 442, 448, 474, 516, 566]
    pie = [458, 429, 430, 433, 438, 441, 452]
    C = np.array([-960, 600])
    s = []
    for (x, y), h, z in zip(lab, alt, pie):
        n = np.array([x, y]) - C
        n = n / np.linalg.norm(n)
        s.append([(x - 26 * n[0], y - 26 * n[1], z), (x - 8 * n[0], y - 8 * n[1], z + 2 + (h - z) * .35), (x, y, h), (x + 8 * n[0], y + 8 * n[1], h), (x + 10 * n[0], y + 10 * n[1], h - 18)])
    perfil("Labio del faro", s, espejo=True, grupo="frente", r=5, paso=55)


def y_carril(x):
    return S(x, [-870, -700, -500, -300, -80, 90], [806, 808, 816, 818, 800, 790]), S(x, [-870, -700, -480, -300, -80, 90], [722, 704, 712, 722, 712, 706])


NUDOS = (0, .03, .07, .18, .46, .54, 1)   # dobleces de la chapa interior: pie, piso, pared


def alero():
    xs = np.array([-798, -750, -700, -600, -480, -390, -300, -210, -110, 0, 185])
    z1 = S(xs, [-870, -790, -700, -540, -400, -250, -110, 120], [563, 590, 610, 634, 648, 658, 671, 690])
    z0 = S(xs, [-870, -700, -540, -400, -330, -220, -110, 120], [503, 545, 573, 600, 612, 572, 556, 560])
    ye, yi = y_carril(xs)
    perfil("Marco superior delantero", [[(x, a, t), (x, a - 2, b + 8), (x, a - 24, b), (x, i + 18, b), (x, i, t - 14), (x, i - 12, t + 2), (x, i + 14, t + 2), (x, a - 8, t + 4)]
           for x, a, i, t, b in zip(xs, ye, yi, z1, z0)], cerrada=True, r=6, espejo=True, grupo="estructura", paso=60,
           agujeros=[punto(12), circ(130, 40, 3.3), circ(560, 40, 3.3), rr(330, 45, 60, 22), rr(700, 45, 60, 22), circ(60, 300, 9), circ(420, 316, 5), circ(700, 300, 7)],
           nervios=[(rr(u, 300, 20, 48, 10), -5) for u in (80, 222, 500, 590)])
    x4, y4, z4, _ = PUNTOS[4]
    # chapa interior: une el larguero con el marco y rodea la torre por dentro
    def arriba(x):
        return y_carril(x)[1] - 6, S(x, [-870, -700, -540, -400, -110], [545, 602, 630, 645, 658])
    for lado in ("der", "izq"):
        pie = lambda x, lado=lado: np.maximum(416, larguero(x, lado)[2] + 2)

        # piso, escalón, rampa hasta la torre y pared, medidos en seis fotos (unos 10 mm); el lado izquierdo lleva una pared en lugar del escalón
        piso_x = ([-868, -765, -748, -700, -640, -418], [368, 370, 386, 398, 503, 580]) if lado == "der" else ([-868, -674, -660, -418], [368, 368, 508, 580])

        def g(x, v):
            v = np.clip(v / 220, 0, 1)
            x = np.asarray(x, float)
            ya, za = arriba(x)
            yb, zb = larguero(x, lado)[0] + larguero(x, lado)[1] / 2 + 1.3, pie(x)
            c = v + .10 * np.sin(np.pi * v)
            vieja = np.c_[x, yb + (ya - yb) * c ** 1.25, zb + (za - zb) * v]
            zf = I(x, *piso_x)
            bajo = np.minimum(zf, zb + 16)   # junto al larguero el piso arranca casi a su altura y sube en curva
            ny, nz = [yb, yb + 2, yb + 6, yb + 6 + .28 * (ya - yb - 50), ya - 44, ya - 38, ya], [zb, bajo + (zb - bajo) * .15, bajo, zf + (bajo - zf) * .12, zf, zf + 12, za]
            y, z = 0 * v, 0 * v
            for i, (a, b) in enumerate(zip(NUDOS, NUDOS[1:])):
                q = np.clip((v - a) / (b - a), 0, 1)
                en = (v >= a) & (v <= b)
                y, z = np.where(en, ny[i] + (ny[i + 1] - ny[i]) * q, y), np.where(en, nz[i] + (nz[i + 1] - nz[i]) * q, z)
            return np.where((x < -300)[..., None], np.c_[x, y, z], vieja)

        def en_piso(x, y):   # v de un punto del piso
            a, b = larguero(x, lado)[0] + larguero(x, lado)[1] / 2 + 7.3, arriba(x)[0] - 44
            return 220 * (NUDOS[2] + (NUDOS[4] - NUDOS[2]) * (y - a) / (b - a))

        def en_pared(x, z):   # v de un punto de la pared
            a = I(x, *piso_x) + 12
            return 220 * (NUDOS[5] + (1 - NUDOS[5]) * (z - a) / (arriba(x)[1] - a))
        w = np.radians(np.arange(0, 360, 12))
        faro = np.c_[-784 + 37 * np.cos(w), en_pared(-784 + 37 * np.cos(w), 463 + 37 * np.sin(w))]
        en = lambda l: np.c_[np.array(l, float)[:, 0], en_piso(*np.array(l, float).T)]
        corte = en(redondea([(-688, 582), (-688, 660), (-712, 676), (-748, 676), (-784, 662), (-808, 645), (-823, 622), (-826, 588)], 8, cerrada=True)[:-1])
        ag = [lambda: faro, circ(-582, 24, 5)] + [circ(x, float(en_piso(x, y)), 3.5) for x, y in ((-856, 600), (-856, 632), (-856, 664))]
        if lado == "izq":
            ag += [circ(x, float(en_piso(x, y)), 5.5) for x, y in ((-438, 574), (-436, 612))]   # planta de la lámina 4-94
            ag += [lambda: corte] + [circ(x, float(en_piso(x, y)), 5) for x, y in ((-487, 588), (-462, 604))]
        else:
            ag += [circ(x, float(en_piso(x, y)), 5.5) for x, y in ((-575, 612), (-459, 612))] + [rr(-452, float(en_piso(-452, 580)), 38, 15)]
        panel(f"Chapa interior delantera {lado}.", [(-866, 0), (-418, 0), (-418, 220), (-798, 220), (-834, 170), (-838, 134), (-866, 130)], g, lado=lado, grupo="frente", paso=32, agujeros=ag,
              nervios=[(surco(en(l), 9), 5) for l in ([(-540, 586), (-505, 628)], [(-520, 582), (-478, 626)])] if lado == "izq" else [],
              lineas=[[(x, 220 * k) for x in np.linspace(-864, -420, 24)] for k in (*NUDOS[1:6], .125)] + [[(x, 1), (x, 219)] for x in piso_x[0][1:-1]])
        if lado == "izq":
            # ménsula sobre el larguero, delante de la torre: borde por dos fotos
            perfil("Soporte de la chapa interior izq.", [[(-716, y, 418), (-693, y, z), (-612, y, z + 6), (-598, y, z - 8), (-596, y, z - 24)] for y, z in ((467, 478), (471, 505), (482, 528), (500, 538), (560, 543), (606, 547))], r=6, lado=lado, grupo="refuerzo", paso=28,
                   agujeros=[(-650, 492, 537, 6)])
        panel(f"Chapa interior posterior {lado}.", [(-186, 0), (-72, 0), (-72, 220), (-186, 220)], g, lado=lado, grupo="frente", paso=45,
              agujeros=[circ(-128, 160, 14)], nervios=[(rr(-128, 70, 40, 90), 6)])
        # torre delantera: cono abierto hacia la rueda, que baja hasta el larguero
        ang = np.radians(np.linspace(-205, 25, 15))
        niv = []
        # cono liso que se abre hacia abajo, sin estampados: por fotos de un vano del motor desnudo
        baja = lambda x, z: 676 - (676 - np.maximum(pie(x), 416.)) * (676 - z) / 260
        boca = lambda a, z, m=0.: (x4 + I(z, [416, 560], [4, 0]) + (I(z, *RADIO) + m) * np.cos(a), y4 - I(z, [416, 660], [4, 0]) + (I(z, *RADIO) + m) * np.sin(a) * I(z, [416, 480, 580], [.8, .9, 1]))
        for z in (664, 656, 640, 610, 570, 520, 470, 416):
            niv.append([(x, y, float(baja(x, z))) for a in ang for x, y in [boca(a, z)]])
        perfil(f"Torre delantera {lado}.", niv, r=.01, suave=False, lado=lado, grupo="estructura", paso=45)
        # la chapa interior se funde en curva con la torre, por delante y por detrás
        for nom, xb, a in (("delante", -419, 155), ("detrás", -185, 25)):
            s = []
            for v in np.linspace(12, 219, 9):
                p = g(np.array([float(xb)]), np.array([v]))[0]
                if nom == "delante":   # el piso de la rampa llega a la torre a su misma altura
                    a = 180 - float(np.degrees(np.arcsin(np.clip((p[1] - y4) / 122, 0, .42))))
                zn = 676 - (676 - p[2]) * 260 / (676 - max(float(pie(xb)), 416.))
                q = np.array([*boca(np.radians(a), zn, .5), p[2]])
                m = (p + q) / 2 + (0, .12 * np.linalg.norm(p - q), 0)
                s.append([p, (p + m) / 2 + (0, 2, 0), m, (q + m) / 2 + (0, 2, 0), q])
            perfil(f"Unión de la torre {lado}, {nom}", s, r=3, suave=False, lado=lado, grupo="frente", paso=30)
        une(f"Unión de la torre delantera {lado}.", f"Unión de la torre {lado}, delante", f"Unión de la torre {lado}, detrás")
        # parche de refuerzo en U, soldado por fuera, que cuelga del plato por delante
        def parche(u, z):
            q = [boca(np.radians(184) + a / 114, b, 2.6) for a, b in zip(u, z)]
            return np.array([(x, y, float(baja(x, b))) for (x, y), b in zip(q, z)])
        k = np.radians(np.linspace(0, 180, 13))
        panel(f"Parche de la torre delantera {lado}.", [(-37, 662), (37, 662)] + [(37 * np.cos(q), 598 - 34 * np.sin(q)) for q in k], parche, lado=lado, grupo="refuerzo", paso=14)
        # cordón de sellador en la unión de la chapa interior y la torre con el larguero
        cord = [g(np.array([x]), np.array([5.]))[0] - (0, 2.5, 0) for x in np.linspace(-822, -432, 14)]
        cord += [np.array([x4 + 4 + 131 * np.cos(k), y4 - 4 + 131 * .8 * np.sin(k), float(pie(x4 + 4 + 131 * np.cos(k))) + 5]) for k in np.radians(np.linspace(-165, -15, 13))]
        cord += [g(np.array([x]), np.array([5.]))[0] - (0, 2.5, 0) for x in np.linspace(-160, -78, 4)]
        cord = np.array(cord)
        d = np.gradient(cord, axis=0)
        n = np.cross(d, (0, 0, 1.))
        n /= np.linalg.norm(n, axis=1)[:, None]
        perfil(f"Sellador del vano {lado}.", [[p + q * 4 * np.cos(k) + (0, 0, 4 * np.sin(k)) for k in np.radians(range(0, 360, 60))] for p, q in zip(cord, n)], r=.01, cerrada=True, suave=False, lado=lado, grupo="sellador", paso=30)
    x3, y3 = PUNTOS[3][0] - x4, PUNTOS[3][1] - y4
    a3, r3 = np.arctan2(y3, x3), np.hypot(x3, y3)
    tuercas = [circ(x4 + r3 * np.cos(a3 + k), y4 + r3 * np.sin(a3 + k), 5.5) for k in np.radians([0, 120, 240])]
    plato = lambda x, y: np.c_[x, y, I(np.hypot(x - x4, y - y4), [0, 63, 65, 68, 94, 101, 107, 111, 113], [680, 680, 679, 676, 676, 675, 672, 668, 662])]
    aros = [np.r_[c, c[:1]] for c in (circ(x4, y4, r)() for r in (65, 68, 80, 94, 101, 107, 111))]
    panel("Asiento de la torre delantera", circ(x4, y4, 113)(), plato, agujeros=[circ(x4, y4, 63)] + tuercas, lineas=aros, espejo=True,
          grupo="estructura", paso=30)
    # falda cóncava entre el plato y el marco, por el lado de la rueda
    s = []
    for a in np.radians(np.linspace(22, 158, 27)):
        c, d = np.cos(a), np.sin(a)
        k = float(np.clip((68 - abs(np.degrees(a) - 90)) / 40, 0, 1))
        k = k * k * (3 - 2 * k)
        q = 115 + (124 / d - 115) * k   # en las puntas se junta con el cono
        x = x4 + q * c
        fin = 652 + (float(S(x, xs, z1)) + 4.5 - 652) * k
        s.append([(x4 + 111.5 * c, y4 + 111.5 * d, 666), (x4 + 114 * c, y4 + 114 * d, 660), (x4 + (114 + (q - 114) * .35) * c, y4 + (114 + (q - 114) * .35) * d, fin + 1.5), (x, y4 + q * d, fin)])
    perfil("Falda de la torre delantera", s, r=2, suave=False, espejo=True, grupo="estructura", paso=30)


RADIO = ([416, 470, 520, 570, 610, 640, 656, 664], [132, 130, 126, 121, 117, 114, 112.5, 111.5])   # radio de la torre delantera a cada altura


def x_dash(y, z):
    y, z = np.abs(y), np.asarray(z, float)
    centro = S(z, [48, 110, 190, 270, 330, 600], [92, 62, 10, -48, -68, -72])
    rueda = S(z, [48, 150, 250, 380, 430, 490, 520, 600], [96, 78, 66, 30, 4, -34, -66, -72])
    t = np.clip((y - 540) / 90, 0, 1)
    return centro + (rueda - centro) * t * t * (3 - 2 * t)


def surco(linea, ancho):
    """Nervio largo que sigue una línea; como rr, recibe cuánto encogerse."""
    def forma(k=0):
        l, a = np.array(linea, float), ancho / 2 - k
        for i, j in ((0, 1), (-1, -2)):
            l[i] += (l[j] - l[i]) / np.linalg.norm(l[j] - l[i]) * k
        return np.r_[desplaza(l, -a), desplaza(l, a)[::-1]]
    return forma


# Salpicadero medido por triangulación en seis fotos de dos autos (cámaras ajustadas a la vez, unos 5 mm de error): (y, z, radio)
AGUJEROS_S = ((136, 531, 13), (98, 532, 13), (-182, 587, 8), (-167, 584, 3), (-202, 584, 3), (-412, 544, 31), (-370, 578, 5), (-448, 578, 5), (-371, 515, 5), (-449, 515, 5), (-282, 487, 7), (264, 312, 13), (-138, 414, 10), (-130, 345, 11),
              (-86, 358, 5), (-205, 475, 10), (-415, 277, 12), (-353, 407, 5), (491, 496, 4), (-93, 473, 10), (360, 361, 4), (234, 538, 4), (211, 552, 4), (-165, 326, 4), (-187, 313, 4), (94, 358, 9), (391, 428, 4), (196, 427, 4), (102, 411, 4),
              (155, 474, 4), (-107, 583, 3), (-182, 429, 4), (-257, 330, 4))
# relieves con agujeros dentro: (y, z, medio ancho, medio alto, radio de esquina, alto)
RELIEVES_S = ((-182, 586, 27, 26, 26, 5), (370, 518, 34, 43, 34, 5), (-413, 539, 50, 46, 12, 4), (-255, 411, 63, 69, 62, 6), (-282, 487, 22, 22, 22, 5), (-86, 358, 22, 22, 22, 5), (94, 358, 33, 33, 33, 6), (355, 334, 23, 40, 8, 4),
              (218, 540, 25, 30, 8, 4), (-177, 312, 22, 28, 8, 4))


def junta_torpedo(y):
    """Altura de la pestaña que une el salpicadero con el torpedo: comba medida en las fotos."""
    return 614 - 46 * np.clip(np.abs(y) / 560, 0, 1) ** 2


def salpicadero():
    def caja(y, z, a, b, p, q, r):   # distancia al borde de un rectángulo redondeado
        u, v = np.abs(y - a) - p + r, np.abs(z - b) - q + r
        return np.hypot(np.maximum(u, 0), np.maximum(v, 0)) + np.minimum(np.maximum(u, v), 0) - r
    f = lambda y, z: np.c_[x_dash(y, z) - sum(h * np.clip(-caja(y, z, a, b, p, q, r) / 6, 0, 1) for a, b, p, q, r, h in RELIEVES_S), y, z]
    c = [(-724, 50), (-250, 50), (-220, 72), (-185, 155), (-150, 234), (-118, 263), (118, 263), (150, 234), (185, 155), (220, 72), (250, 50), (724, 50)] + [(y, float(junta_torpedo(y))) for y in np.linspace(720, -720, 25)]
    # lado izquierdo (y < 0): conductor
    k = np.radians(np.arange(0, 360, 12))
    columna = np.array([(-250, 397)] * len(k)) + np.c_[56 * np.cos(k), 40 * np.sin(k)] @ [[.87, -.5], [.5, .87]]   # paso de la columna de dirección
    ag = [*[circ(s * y, 128, 5) for s in (1, -1) for y in (556, 632, 667, 702)], circ(-600, 160, 14), circ(600, 160, 14), circ(575, 507, 25), circ(-575, 507, 25), rr(370, 518, 44, 64, 22), rr(387, 453, 34, 24, 12), lambda: columna]
    ag += [circ(*q) for q in AGUJEROS_S]
    ne = [(surco([(37, 580), (42, 448), (47, 398)], 16), -6), (surco([(-120, 578), (-145, 557), (-216, 546), (-300, 535)], 12), -5), (surco([(-44, 585), (-44, 518), (-19, 472), (-14, 402)], 14), 5), (rr(-15, 362, 28, 62, 14), 5),
          (surco([(-306, 588), (-317, 525), (-336, 465), (-346, 425)], 14), 5), (surco([(-364, 385), (-367, 318)], 14), 5), (surco([(282, 575), (298, 515), (337, 445), (356, 392)], 14), 5), (surco([(431, 562), (450, 471)], 14), 5),
          (surco([(-163, 448), (-163, 356)], 12), 5), (rr(430, 150, 240, 34), 8), (rr(-430, 150, 240, 34), 8), (rr(430, 205, 240, 24), 7), (rr(-430, 205, 240, 24), 7)] + [(rr(s * y, 88, 13, 46), 5) for s in (1, -1) for y in (585, 615, 650, 685)]
    panel("Panel del salpicadero", c, f, ag, ne, lineas=[[(s * y, 52), (s * y, 566)] for s in (1, -1) for y in (540, 570, 600, 630)] + [np.r_[q, q[:1]] for a, b, p, w, r, _ in RELIEVES_S for q in (rr(a, b, 2 * p, 2 * w, r)(), rr(a, b, 2 * p - 12, 2 * w - 12, max(r - 6, 2))())], paso=50, grupo="frente")
    lim = lambda x, y, z: x if abs(y) < 160 else min(x, float(x_dash(y, z)) - 4)
    U = lambda y, x, z: [(lim(q, y, z + h), y, z + h) for q, h in ((float(x_dash(y, z + 94)) - 3, 94), (float(x_dash(y, z + 74)) - 3, 74), (x - 40, 0), (x + 34, -22), (x + 62, -40))]   # caja cerrada contra el panel (sección 31F0024 de la lámina 1-9)
    perfil("Travesaño del salpicadero", [U(y, x, z) for y, x, z in ((-380, 40, 88), (-300, 0, 142), (-235, -22, 175), (-150, -48, 214), (150, -48, 214), (235, -22, 175), (300, 0, 142), (380, 40, 88))], suave=False,
           grupo="estructura", agujeros=[circ(380, 122, 14)], nervios=[(rr(400, 60, 230, 34, 10), -5)] + [(rr(400 + s * 235, 60, 60, 30, 8), 5) for s in (1, -1)])
    k = np.radians(np.arange(0, 360, 30))
    x, y, z = -25, 235, 170   # láminas 4-4 y 4-8; sitio y largo estimados. Los otros pernos que se ven allí son los del larguero
    perfil("Pernos del bastidor delantero", [[(x + r * np.cos(a), y + r * np.sin(a), z + h) for a in k] for r, h in ((13, 0), (13, -5), (6, -5.5), (6, -58), (4.5, -61))], r=.01, cerrada=True, suave=False, espejo=True, grupo="refuerzo", paso=30)
    perfil("Refuerzo del soporte del escape", [[(6, y, 188), (24, y, 188), (76, y, 186), (94, y, 250), (116, y, 252)] for y in (-105, -40, 40, 105)], r=6, grupo="refuerzo", paso=40, agujeros=[circ(105 + s * 60, 45, 6) for s in (1, -1)])
    panel("Soporte del reposapiés", rr(-655, 235, 74, 170, 10)(), lambda y, z: np.c_[x_dash(y, z) + 3 + 20 * np.clip((30 - np.abs(y + 655)) / 10, 0, 1), y, z], grupo="refuerzo", paso=25, agujeros=[circ(-655, 235 + s * 55, 7) for s in (1, -1)],
          lineas=[[(y, 151), (y, 319)] for y in (-685, -675, -635, -625)])
    # torpedo: chapa de arriba, cubeta de abajo
    fin = lambda y: S(np.abs(y), [0, 300, 500, 620, 700, 768], [42, 62, 95, 140, 215, 304])
    # canto delantero medido en seis fotos: x -78, z 720 en el centro; hacia el riel baja y se adelanta
    lado_t = lambda y: np.clip((np.abs(y) - 560) / 140, 0, 1) ** 2 * (3 - 2 * np.clip((np.abs(y) - 560) / 140, 0, 1))
    xl = lambda y: -78 - 54 * lado_t(y)
    zl = lambda y: 720 - 16 * (np.abs(y) / 700) ** 2 - 36 * lado_t(y)
    z1 = lambda x, y: zl(y) + (746 - 16 * (np.abs(y) / 700) ** 2 - zl(y)) * np.clip((x - xl(y)) / (fin(y) - xl(y)), 0, 1) ** (1.67 - .87 * lado_t(y)) + I(np.abs(y), [700, 768], [0, 24])
    # canal a lo ancho detrás del canto delantero (sección 31F0021 de la lámina 1-9); en las puntas se pierde
    curva = z1
    def z1(x, y):
        t, k = np.clip((x - xl(y)) / (fin(y) - xl(y)), 0, 1), lado_t(y)
        return curva(x, y) * k + (1 - k) * (zl(y) + I(t, [0, .2, .33, .69, 1], [0, 0, -9, 14, 26]) + I(np.abs(y), [700, 768], [0, 24]))
    ys = np.linspace(-700, 700, 25)
    cont = [(float(xl(y)), y) for y in np.linspace(-716, 716, 31)] + [(90, 716), (190, 724), (250, 750), (290, 772), (303, 768), (258, 735)] + [(float(fin(y)), y) for y in ys[::-1]] + [(258, -735), (303, -768), (290, -772), (250, -750), (190, -724), (90, -716)]
    ranuras = [rr(x, y, 17, l, 8) for x, y, l in ((-36, 278, 330), (-27, -238, 290), (-12, -508, 118))]
    panel("Torpedo superior", cont, lambda x, y: np.c_[x, y, z1(x, y)], ranuras + [circ(5, 0, 2.5)], [(rr(-50, s * 640, 60, 60, 20), 6) for s in (1, -1)], paso=50, grupo="frente",
          lineas=[[(float(xl(y) + t * (fin(y) - xl(y))), y) for y in np.linspace(-700, 700, 31)] for t in (.2, .33, .69)])
    frente = [(534, 650, 18), (486, 680, 4), (572, 606, 4), (503, 607, 4), (156, 686, 4), (84, 688, 4), (153, 639, 4), (-76, 682, 4), (-92, 687, 5), (-190, 690, 5), (-363, 673, 4), (-437, 676, 4), (-495, 670, 4), (-510, 651, 4)]   # (y, z, radio)
    perfil("Torpedo inferior", [[(float(xl(y)) + 1, y, float(zl(y)) - 4), (float(xl(y)) + 2, y, q + 10), (float(xl(y)) - 16, y, q), (float(xl(y)) - 18, y, q - 12), (-20 + .3 * float(fin(y)), y, 598), (float(fin(y)) - 26, y, 650), (float(fin(y)) - 8, y, 740 - 16 * (y / 700) ** 2)] for y in ys[1:-1] for q in [float(junta_torpedo(y)) + 16]],
           r=6, grupo="frente", paso=60, agujeros=[circ(1120, 190, 34), circ(560, 160, 10), circ(720, 160, 10)] + [circ(642 + y, float(zl(y)) - 4 - z, r) for y, z, r in frente])
    perfil("Travesaño del tablero", [redondea([(x - 26, y, z - 24), (x + 26, y, z - 24), (x + 26, y, z + 24), (x - 26, y, z + 24)], 8, cerrada=True)[:-1] for y, x, z in
           ((-742, 265, 640), (-640, 235, 640), (-200, 220, 636), (200, 220, 636), (640, 235, 640), (742, 265, 640))], r=.01, cerrada=True, suave=False, grupo="estructura",
           agujeros=[rr(300, 26, 60, 16), rr(1180, 26, 60, 16)], paso=80)
    x = lambda y: float(I(y, [640, 742], [235, 265]))
    for nom, s in (("superior", 1), ("inferior", -1)):
        perfil(f"Abrazadera {nom} del tablero", [[(x(y) + a, y, 640 + s * h) for a, h in ((-46, 3), (-30, 3), (-28, 27), (28, 27), (30, 3), (46, 3))] for y in (672, 714)], r=5, suave=False, espejo=True, grupo="refuerzo", paso=30,
               agujeros=[circ(21, 8, 4)])
    panel("Escuadra del travesaño del tablero", [(585, 0), (668, 0), (664, 60), (600, 60)], lambda y, v, k=1 / 60: (lambda v: np.c_[(fin(y) + 3) * (1 - v) + 262 * v, y, (726 - 16 * (y / 700) ** 2) * (1 - v) + 668 * v + 10 * np.sin(np.pi * v)])(v * k), espejo=True,
          grupo="refuerzo", paso=34)
    c = np.radians(np.arange(0, 360, 20))
    perfil("Toma de aire", [[(-38 + r * np.cos(a), 478 + r * np.sin(a), z) for a in c] for r, z in ((40, 606), (33, 607), (32, 652))], r=.01, cerrada=True, suave=False, grupo="refuerzo", paso=35)


# ---------- lateral ----------
def y_cara(z):
    """Cara exterior del costado a cada altura."""
    return S(z, [40, 200, 450, 650, 760, 900, 1060, 1110], [772, 800, 816, 814, 776, 690, 586, 556])


def y_pest(z):
    return S(z, [40, 258, 500, 760, 900, 1060, 1110], [728, 728, 752, 722, 648, 552, 530])


def aro(nombre, tramos, grupo="lateral", por_dentro=(), abre=0, **k):
    """Montante con cara exterior y cierre interior. Tramo: (borde de la puerta xz, canto opuesto xz[, relieve de 0 a 1])."""
    ex, inn = [], []
    for e, o, *k0 in tramos:
        e, o = np.array(e, float), np.array(o, float)
        d = o - e
        L = np.linalg.norm(d)
        p = lambda t, y: (e[0] + d[0] * t, y, e[1] + d[1] * t)
        q = k0[0] if k0 else 1
        ye, yo = (float(y_pest(z)) + abre * np.clip((400 - z) / 110, 0, 1) for z in (e[1], o[1]))
        c = lambda t: (1 - q) * (ye + (yo - ye) * t) + q * float(y_cara(e[1] + d[1] * t))
        a, b = 14 / L, min(.4, 34 / L)
        ex.append([p(0, ye), p(a, ye), p(b * .75, c(b) - 22 * q), p(b, c(b) - 6), p(min(1 - b, .95), c(1 - b)), p(1 - a / 2, c(1) - 12 * q), p(1, yo + 3)])
        inn.append([p(0, ye - 3), p(a, ye - 3), p(b, ye - 34 * q), p(1 - b, yo - 34 * q), p(1 - a, yo - 2), p(1, yo - 2)])
    perfil(nombre + " exterior", ex, r=7, espejo=True, grupo=grupo, **k)
    perfil(nombre + " interior", inn, r=7, espejo=True, grupo="estructura", paso=k.get("paso", 60), muescas=k.get("muescas", ()), agujeros=por_dentro)


def costados():
    S0 = [(728, 254), (729, 238), (742, 226), (780, 212), (785, 184), (808, 168), (803, 134), (786, 98), (762, 76), (743, 68), (740, 59), (731, 53), (730, 30), (720, 30)]   # escalones y doblez de abajo de las láminas 1-9, 1-19 y 4-94
    fuera = lambda x: I(x, [130, 400, 1400, 1745], [-16, 0, 18, 22])
    xs = [135, 300, 500, 900, 1300, 1500, 1670, 1740]
    baja = lambda x: float(I(x, [135, 300, 440, 1330, 1500, 1740], [-50, -30, 0, 0, -30, -50]))
    abre = lambda x, z: float(I(x, [470, 1280], [-4.5, 7])) if z > 220 else 0   # 1444 entre pestañas delante y 1472 detrás (lámina 2-38)
    sube = lambda x, z: float(I(x, [1670, 1740], [0, 36])) * float(np.clip((150 - z) / 90, 0, 1))   # la punta de atrás se recoge hacia el paso de rueda (láminas 4-6 y 4-7)
    perfil("Estribo exterior", [[(x, y + (fuera(x) if y > 740 else abre(x, z)), z + sube(x, z) + baja(x) * float(np.clip((z - 100) / 90, 0, 1))) for y, z in S0] for x in xs], r=8, espejo=True, grupo="lateral", paso=80,
           agujeros=[circ(a, 205, 4) for a in (330, 820, 1280)])
    perfil("Estribo interior", [[(x, 725 + abre(x, 252), 252 + baja(x)), (x, 724 + abre(x, 236), 236 + baja(x)), (x, 712, 224 + baja(x)), (x, 712, 66 + sube(x, 66)), (x, 725, 52 + sube(x, 52)), (x, 726, 34 + sube(x, 34))] for x in xs], r=8, espejo=True,
           grupo="estructura", paso=80, agujeros=[circ(a, 113, 13) for a in (345, 963, 1172)], nervios=[(rr(650, 113, 460, 104, 18), -5), (rr(1400, 113, 300, 104, 18), -5)])
    perfil("Refuerzo del estribo", [[(x, 726.4 + abre(x, 250), 250 + baja(x)), (x, 726.4 + abre(x, 238), 238 + baja(x)), (x, 755, 209 + baja(x)), (x, 735, 76 + sube(x, 76)), (x, 728.3, 61 + sube(x, 61))] for x in [148] + xs[1:-1] + [1728]], r=8, espejo=True, grupo="estructura",
           paso=90, agujeros=[rr(a - 148, 112, b, 62, 14) for a, b in ((198, 60), (377, 150), (644, 84), (792, 84), (937, 84), (1083, 84), (1277, 76), (1400, 100), (1530, 100), (1660, 84))])
    tapa = [(712, 52), (733, 58), (762, 72), (782, 100), (790, 140), (786, 172), (764, 188), (730, 192), (712, 190)]
    for nom, x in (("delantero", 138), ("trasero", 1737)):
        panel(f"Cierre {nom} del estribo", [(y, z + sube(x, z) - 46 * float(np.clip((z - 90) / 80, 0, 1))) for y, z in tapa], lambda y, z, x=x: np.c_[x + 0 * y, y, z], espejo=True, grupo="lateral", paso=40, agujeros=[circ(752, 100 if x < 1000 else 116, 10)])
    borde = [(float(x_dash(724, z)), z) for z in (52, 110, 190, 280, 380, 430, 470, 500, 560, 598)]
    def costado(x, z):   # el borde de atrás sale hasta la pestaña del montante
        t = np.clip((x - I(z, [52, 130, 230, 400, 560, 690], [330, 215, 174, 150, 168, 223]) + 26) / 24, 0, 1)
        return np.c_[x, 721 + t * np.maximum(y_pest(z) - 7 - 721, 0), z]
    panel("Costado de los pies", borde + [(-70, 676), (232, 690), (177, 560), (159, 400), (183, 230), (215, 130), (330, 52)], costado, espejo=True,
          grupo="lateral", paso=45, agujeros=[rr(100, 330, 60, 110, 24), rr(60, 590, 90, 60, 20), circ(150, 150, 14)], nervios=[(rr(150, 95, 120, 30), 6)])
    bis = [circ(330, 105, 6), circ(355, 90, 6), circ(330, 75, 6), circ(40, 105, 6)]
    aro("Pilar delantero inferior", [((467, 265), (456, 200), .3), ((415, 276), (352, 184), .8), ((374, 314), (200, 162)), ((368, 356), (152, 262)), ((366, 400), (140, 400)), ((394, 507), (147, 530)), ((397, 610), (165, 600)), ((402, 690), (215, 690)),
        ((413, 766), (300, 752))], paso=50, abre=-4.5, muescas=[punto(19)], agujeros=[(274, 795, 244, 6), (281, 798, 273, 6), (304, 795, 259, 6), (264, 808, 530, 6), (284, 807, 550, 6), (301, 807, 527, 6)],
        nervios=[(surco([(251, 184), (221, 192)], 24), -5, 5), (rr(146, 119, 72, 14, 6, -48), -4), (rr(520, 150, 26, 60, 12), 4)])
    # pilar del parabrisas: sección 31F0017 (lámina 1-9) con el corte 33F0070 (lámina 3-59), en píxeles (hacia fuera, hacia arriba) desde la punta de
    # la pestaña de la puerta. Pared hundida entre dos pestañas y caja bajo el cristal. L llega hasta la moldura, que no se modela: 493 px
    PARED = [(0, 0), (-80, 90), (-75, 140), (-69, 205), (-62, 270), (-55, 328), (105, 373), (100, 405)]
    CAJA = [(-16, -12), (-92, 78), (-240, -15), (-390, 75), (-340, 235), (-250, 380), (-80, 345), (76, 383)]
    ex, inn = [], []
    for e, o, w, hondo in (((413, 766), (300, 752), 0, 1), ((475, 803), (395, 805), 1, 1), ((560, 856), (490, 860), 1, 1), ((645, 902), (585, 915), 1, .95), ((740, 951), (690, 975), 1, .85),
                           ((850, 1000), (815, 1054), 1, .7), ((940, 1036), (925, 1078), 0, .7)):
        e, o = np.array(e, float), np.array(o, float)
        d = o - e
        L, ye, yo = np.linalg.norm(d), float(y_pest(e[1])), float(y_pest(o[1]))
        p = lambda t, y: np.array([e[0] + d[0] * t, y, e[1] + d[1] * t])
        c = lambda t: float(y_cara(e[1] + d[1] * t))
        q = lambda u, v: p(v / 493, ye + (u if u > -92 else -92 + (u + 92) * hondo) * L / 493)
        a, b = 14 / L, min(.4, 34 / L)
        fuera_ = [p(0, ye), p(a, ye), p(b * .75, c(b) - 22), p(b, c(b) - 6), p(min(1 - b, .95), c(1 - b)), p(1 - a / 2, c(1) - 12), p(1, yo + 3), p(1 + 2 / L, yo + 3)]   # sección de los tramos vecinos, para empalmar
        dentro = [p(0, ye - 3), p(a, ye - 3), p(b, ye - 34), p(.5 + (b - .5) / 3, (2 * ye + yo) / 3 - 34), p(.5 - (b - .5) / 3, (ye + 2 * yo) / 3 - 34), p(1 - b, yo - 34), p(1 - a, yo + 1), p(1, yo + 1)]
        ex.append([(1 - w) * m + w * q(*n) for m, n in zip(fuera_, PARED)])
        inn.append([(1 - w) * m + w * q(*n) for m, n in zip(dentro, CAJA)])
    perfil("Pilar delantero superior exterior", ex, r=3, espejo=True, grupo="lateral", paso=55, muescas=[punto(17)])
    perfil("Pilar delantero superior interior", inn, r=5, espejo=True, grupo="estructura", paso=55, muescas=[punto(17)])
    aro("Larguero del techo", [((940, 1036), (925, 1078)), ((1010, 1047), (1005, 1090)), ((1100, 1055), (1100, 1098)), ((1250, 1061), (1250, 1101)), ((1400, 1061), (1405, 1098)), ((1482, 1056), (1510, 1094))], paso=60, agujeros=[rr(a, 9, 7, 7, 1) for a in (70, 200, 330, 460)])
    aro("Pilar central", [((1455, 1054), (1530, 1094)), ((1482, 1052), (1610, 1088)), ((1503, 1020), (1672, 1040)), ((1518, 930), (1705, 945)), ((1530, 830), (1738, 835)), ((1535, 765), (1712, 780)), ((1526, 690), (1640, 690)),
        ((1472, 520), (1592, 520)), ((1420, 380), (1535, 380)), ((1372, 292), (1484, 182), .85), ((1286, 256), (1300, 196), .3)], paso=50, muescas=[punto(k) for k in (18, 21, 22)],
        abre=7, por_dentro=[punto(33)], agujeros=[punto(32), rr(500, 62, 44, 14, 4), circ(620, 95, 6), circ(655, 95, 6), rr(932, 137, 17, 17, 3), circ(88, 74, 4)] + [rr(a, 9, 7, 7, 1) for a in (60, 175, 300, 425)],
        nervios=[(rr(150, 86, 92, 26), -4, 4), (rr(265, 104, 112, 28), -4, 4), (circ(372, 82, 15), 5), (circ(372, 128, 15), 5), (surco([(690, 82), (780, 106)], 26), -5)])
    # parte del pilar que queda tapada por la aleta. En la lámina sigue hasta el arco; aquí se corta donde empieza el paso de rueda
    def tapada(x, z):
        return np.c_[x, np.maximum(y_cara(z) - 1.9, I(x, [1500, 1650, 1960], [721, 765, 805]) * (z < 690)), z]
    panel("Pilar central exterior, parte de atrás", [(1506, 240), (1630, 240), (1634, 262), (1658, 400), (1683, 455), (1716, 510), (1716, 700), (1722, 800), (1702, 780), (1618, 690), (1562, 520), (1535, 450), (1520, 380), (1502, 262)], tapada,
          agujeros=[rr(1652, 554, 48, 48, 7), lambda: np.array([(1570, 402), (1604, 402), (1604, 420), (1590, 434), (1570, 434)], float), lambda: np.array([(1618, 402), (1650, 402), (1650, 434), (1632, 434), (1618, 420)], float), circ(1580, 290, 14), circ(1611, 442, 4), circ(1611, 408, 3)],
          espejo=True, grupo="lateral", paso=40)
    # refuerzos por dentro de la cara de los montantes (piezas 9 y 10 de la lámina 1-16, 15 y 16 de la 1-17)
    for nom, x, z, a, b, giro, d, ag in (("de la bisagra inferior", 262, 300, 120, 96, 22, 8, 6), ("de la bisagra superior", 262, 585, 120, 96, 0, 8, 6),
                                         ("de la cerradura", 1532, 500, 70, 110, 0, 8, 7), ("del cinturón", 1612, 935, 74, 90, 0, 14, 11)):
        panel(f"Refuerzo {nom}", rr(x, z, a, b, 14, giro)(), lambda x, z, d=d: np.c_[x, y_cara(z) - d, z], espejo=True, grupo="refuerzo", paso=25,
              agujeros=[circ(x, z, ag)] if d == 14 else [circ(x, z + 22, ag), circ(x, z - 22, ag)], nervios=[(rr(x + s * a * .33, z, 12, b * .6), 4) for s in (1, -1)])




YQ = ([1600, 1750, 1900, 2100, 2250, 2400, 2800], [786, 772, 746, 694, 646, 620, 606])
ZQ = ([1600, 1700, 2350, 2530, 2620, 2800], [800, 806, 826, 834, 820, 814])


def aletas():
    bajo_x = np.r_[1640, 1700, 1760, ARCO_EX[4:, 0], 2660, 2800]
    bajo_z = np.r_[435, 435, 435, ARCO_EX[4:, 1], 400, 442]
    # el final del arco sube hasta la línea baja del costado trasero
    bajo_z = np.where((bajo_x > 2500), np.maximum(bajo_z, I(bajo_x, [2500, 2560, 2660, 2800], [455, 425, 432, 442])), bajo_z)
    s = []
    for x, zb in zip(bajo_x, bajo_z):
        yt, zt, zc = float(S(x, *YQ)), float(S(x, *ZQ)), float(I(x, [1600, 2800], [650, 690]))
        w = float(S(x, [1600, 1750, 2050, 2400, 2650, 2800], [840, 872, 900, 904, 903, 889]))
        yb = float(y_aleta(x, zb))
        m = (zb + zc) / 2
        plano = np.array([(yb, zb), ((yb + w) / 2 + 5, m), (w, zc), (w - 10, zc + 26), (w * .72 + yt * .28, zc + (zt - zc) * .62), (w * .35 + yt * .65, zc + (zt - zc) * .9), (yt, zt)])
        # hombro redondo de la parte de atrás, medido en una foto trasera con teleobjetivo; hacia la puerta pasa a la sección plana
        k = float(I(x, [1600, 1950], [0, 1]))
        z = zt - np.array([215, 190, 165, 142, 117, 91, 65, 30, 0])
        z = np.r_[(zb + z[0]) / 2, z]
        y = np.interp(z, plano[:, 1], plano[:, 0]) * (1 - k) + k * np.r_[(yb + 3 * w) / 4 + 2, w - np.array([0, 8, 17, 29, 47, 72, 110, 50 + .55 * (w - yt), w - yt])]
        s.append([(x, yb - 16, zb + 1), (x, yb, zb)] + [(x, a, b) for a, b in zip(y, z)])
    for l, ag in (("izq.", []), ("der.", [rr(1049, 181, 160, 140, 20)])):   # la boca de combustible va a la derecha (3-66 y manual de servicio, 42-23); sitio y tamaño medidos en una foto lateral con teleobjetivo
        perfil(f"Aleta trasera {l}", s, ag, r=12, grupo="exterior", paso=50, lado=None if ag else "izq")
    # caja de la boca de combustible, desde el borde real de su hueco (pieza 11 de la lámina 1-17)
    *_, boca = bordes_de_agujero("Aleta trasera der.", (2643, 890, 585), 125)
    c = boca.mean(0)
    boca = _densa(np.r_[boca, boca[:1]], 10)[:-1]
    a = np.arctan2(boca[:, 2] - c[2], boca[:, 0] - c[0])
    cuello = [np.c_[c[0] + 12 + r * np.cos(a), np.full(len(a), c[1] - 44), c[2] + r * np.sin(a)] for r in (38, 30)]   # redondo y algo atrasado, como en la 3-66
    perfil("Caja de la boca de combustible", [c + (boca - c) * (k, 1, k) - (0, h, 0) for k, h in ((1.09, 3), (.98, 5), (.9, 40))] + cuello, r=.01, cerrada=True, suave=False, grupo="refuerzo", paso=40)
    PIEZAS["perfil"] = s[0], s[-1]
    q0 = np.array(s[0][1:])
    # la chapa de delante va pegada al pilar y sube de golpe en la junta de la puerta, medida en la foto lateral
    junta = lambda z: S(z, [100, 183, 200, 280, 311, 433, 470, 543, 617, 678, 739, 800], [1440, 1469, 1493, 1530, 1538, 1578, 1594, 1614, 1631, 1637, 1628, 1609])
    def delante(x, z):
        t = np.clip((x - junta(z)) / 9, 0, 1)
        pega = y_cara(z) + 3
        lisa = np.where(z < 434, y_aleta(x, z), np.interp(z, q0[:, 2], q0[:, 1]))
        return np.c_[x, pega + (lisa - pega) * t * t * (3 - 2 * t), z]
    zj = np.linspace(116, 796, 24)
    # abajo, la extensión llega hasta el arco: costura, hueco alargado con su agujero, escalón y seis clips (láminas 3-85 y 4-6)
    boca = [(1604, 382), (1752, 382), (1752, 399), (1740, 407), (1711, 407), (1697, 396), (1661, 396), (1647, 407), (1616, 407), (1604, 399)]
    panel("Aleta trasera, parte delantera", [(1452, 112), (1738, 112), (1744, 230), (1752, 300), (1775, 365), (1813, 433), (1640, 433), (1640, 798), (1580, 798), (1578, 650), (1553, 480), (1512, 306), (1504, 242), (1462, 224), (1448, 180)],
          delante, espejo=True, grupo="exterior", paso=40, agujeros=[lambda k=0: np.array(boca, float), circ(1771, 396, 9), circ(1679, 411, 4)] + [circ(x, z, 4.5) for x, z in ((1609, 338), (1679, 335), (1750, 333), (1572, 198), (1649, 195), (1727, 192))],
          nervios=[(rr(1680, 366, 172, 9), -3, 3)], lineas=[[(min(junta(z) + d, 1639.5), z) for z in zj] for d in (0, 3, 6, 9)])
    # esquina entre el pilar central y el trasero: redondea la punta de la ventanilla (láminas 4-5 y 4-6)
    k = np.radians(np.linspace(100, 215, 9))
    panel("Escuadra del pilar trasero", [(1566, 1086), (1604, 1090), (1700, 1062), (1800, 1012), (1800, 994)] + [(1735 + 42 * np.cos(a), 962 + 42 * np.sin(a)) for a in k] + [(1692, 948), (1655, 1040)],
          lambda x, z: np.c_[x, y_cara(z) + I(x, [1600, 1700, 1800], [-1.7, -4, -9]), z], espejo=True, grupo="lateral", paso=30, nervios=[(rr(1686, 1034, 70, 13, 5, -24), 3, 3)])
    # extensión inferior (pieza 28 de la lámina 1-4): cierra por debajo, detrás de la rueda
    perfil("Extensión inferior de la aleta", [[(x, y_aleta(x, zb) + 1, zb + 14), (x, y_aleta(x, zb) - 2, zb - 2), (x, 800, zb - 14), (x, I(x, [2590, 2795], [762, 712]), 398), (x, I(x, [2590, 2795], [760, 710]), 414)]
           for x in (2590, 2660, 2730, 2796) for zb in [float(I(x, [2500, 2560, 2660, 2800], [455, 425, 432, 442]))]], r=6, espejo=True, grupo="lateral", paso=40, agujeros=[circ(d, 60, 9) for d in (45, 160)], nervios=[(rr(103, 62, 60, 24), 4)])
    # pilar trasero, a los lados del portón
    est = [(1600, 1092, 1052, 540), (1700, 1072, 1024, 546), (1850, 1044, 984, 556), (2000, 1000, 934, 572), (2150, 942, 880, 592), (2270, 884, 842, 612), (2390, 828, 812, 622)]
    perfil("Pilar trasero", [[(x, y - 44, t - 20), (x, y - 26, t - 18), (x, y - 14, t), (x, y + 8, t - 4), (x, y + 26 + (t - b) * .35, b), (x, y - 18, b - 6)] for x, t, b, y in est], cerrada=True, r=8,
           espejo=True, grupo="lateral", paso=60, agujeros=[rr(70, 52, 34, 18), circ(128, 46, 4), circ(128, 58, 4)])
    xs = [2270, 2400, 2550, 2700, 2800, 2880, 2955]
    perfil("Canal del portón", [[(x, float(S(x, *YQ)) - 1, z - 1), (x, float(I(x, [2270, 2400, 2800], [603, 603, 590])), z - 4), (x, float(I(x, [2270, 2430, 2700, 2955], [595, 591, 584, 580])), z - 26), (x, 550, z - 24), (x, 544, z - 10)] for x in xs for z in [float(S(x, *ZQ)) - .22 * max(x - 2800, 0)]],
           r=6, espejo=True, grupo="lateral", paso=60, agujeros=[(*punto(16)[:3], 4.7)])
    # refuerzo interior con sus ventanas
    def f(x, z):
        base = I(x, [1500, 1650, 1960, 2300, 2640, 2790], [716, 760, 800, 800, 740, 692])
        cima = S(x, *YQ) - 14
        t = np.clip((z - 690) / 100, 0, 1)
        return np.c_[x, base + (np.minimum(cima, base) - base) * t, z]
    comun = [rr(1604, 400, 50, 110, 20, 8), rr(1680, 640, 110, 90, 24), rr(1840, 712, 110, 60, 20)]
    for lado, arco, fin, ag in (("izq", ARCO_IN, [(2660, 392), (2790, 392)], [rr(2660, 620, 130, 130, 30), rr(2470, 712, 120, 60, 20), circ(2740, 480, 18)]),
                                ("der", ARCO_IN_DER[:-3], [(2790, 585)], [rr(2470, 722, 120, 48, 18), rr(2722, 712, 104, 84, 12), circ(2782, 690, 6)])):
        c = [(1500, 250), (1636, 250)] + [(x, z + 4) for x, z in arco[1:-1 if lado == "izq" else None]] + fin + [(2790, 780), (2500, 786), (1620, 780), (1590, 660), (1555, 480)]
        panel(f"Costado interior trasero {lado}.", c, f, lado=lado, grupo="lateral", paso=50, agujeros=comun + ag, nervios=[(rr(2100, 735, 260, 46, 18), 6)])
    # refuerzo de la línea de cintura, por fuera del costado interior (lámina 1-10), y del cinturón
    yi = lambda x, z: float(f(np.array([x]), np.array([z]))[0, 1])
    perfil("Refuerzo de la cintura", [[(x, yi(x, 640.) + 3, 640), (x, yi(x, 668.) + 3, 668), (x, yi(x, 690.) + 26, 694), (x, yi(x, 762.) + 30, 752), (x, yi(x, 772.) + 4, 772)] for x in np.linspace(1660, 2730, 10)], r=6, espejo=True, grupo="refuerzo", paso=65,
           agujeros=[circ(200 + 220 * i, 85, 12) for i in range(4)])
    panel("Refuerzo del cinturón inferior", rr(1650, 560, 84, 84, 12)(), lambda x, z: f(x, z) + (0, 3, 0), espejo=True, grupo="refuerzo", paso=25, agujeros=[circ(1650, 560, 7)], nervios=[(rr(1650, 588, 50, 12), 4)])


def techo():
    # centro del techo medido sobre la silueta de un auto real (foto lateral con teleobjetivo); las orillas siguen los puntos 13 y 14 del manual
    X = [690, 800, 900, 1050, 1250, 1500, 1660]
    zc = lambda x: S(x, X, [1030, 1072, 1101, 1118, 1127, 1125, 1113])
    orla = lambda x: S(x, X, [1026, 1060, 1081, 1100, 1105, 1102, 1091])
    ye = lambda x: S(x, [690, 840, 1100, 1300, 1500, 1660], [600, 556, 534, 534, 545, 552])
    z = lambda x, y: zc(x) - (zc(x) - orla(x)) * np.abs(y / ye(x)) ** 2.4
    # frente curvo según la planta (730 en el centro, 838 en las puntas)
    fx = lambda y: 730 + 108 * (np.abs(y) / 552) ** 2
    ys = np.linspace(0, 552, 9)
    # la orilla dobla y baja pegada al larguero y a los pilares hasta el canal de goteo: en el auto real el techo no termina en un escalón
    XM = [838, 925, 1005, 1100, 1250, 1405, 1530, 1610]
    ym = lambda x: I(x, XM, [554, 545, 539, 535, 534, 535, 538, 544])      # borde alto del marco
    zm = lambda x: I(x, XM, [1062, 1079, 1091, 1099, 1102, 1099, 1095, 1089])
    fin_y = lambda x: ym(x) + I(x, [838, 925, 1610], [22, 26, 26])
    def f(x, y):
        a = z(x, np.minimum(np.abs(y), ye(x) + 30))
        b = zm(x) + 7 - (np.abs(y) - ym(x)) * .52
        h = np.clip(12 - np.abs(a - b), 0, None)
        return np.c_[x, y, np.minimum(a, b) - h * h / 48]
    m = [(float(fx(y)), y) for y in ys] + [(842, float(fin_y(842)))] + [(x, float(fin_y(x))) for x in (870, 925, 1000, 1100, 1200, 1300, 1400, 1500, 1600)] + [(1608, 556), (1604, 500), (1625, 380), (1640, 0)]
    filas = [[(x, s * float(ym(x) + d)) for x in np.linspace(850, 1598, 26)] for s in (1, -1) for d in (-26, -14, -5, 4, 13)]
    panel("Techo", sim(m), f, paso=75, grupo="exterior", g=1, lineas=filas)
    # canal de goteo: nace bajo la orilla del techo, sobre el larguero, y abre hacia fuera (sección 31F0018 de la lámina 1-9)
    s = []
    for x, h in ((960, 1062), (1100, 1080), (1250, 1086), (1400, 1084), (1490, 1078)):
        y, q = float(y_cara(h)) + .5, float(fin_y(x))
        borde = float(f(np.array([float(x)]), np.array([q]))[0, 2])
        s.append([(x, q - 8, borde + 1.6), (x, q - 1, borde - 2), (x, y - 2, min(borde - 4, h + 11)), (x, y + 1, h - 3), (x, y + 10, h - 7), (x, y + 13, h)])
    perfil("Canal de goteo", s, r=3, espejo=True, grupo="lateral", paso=70)
    ys = np.linspace(-545, 545, 13)
    # larguillos como en la lámina 1-23: dos chapas de fuera delante, la de dentro con ventanas, y sin arco central
    for l, m, e in (("der.", ys[ys > -46], 5.2), ("izq.", ys[ys < 46], 3.7)):
        perfil(f"Travesaño delantero del techo, exterior {l}", [[(q + d, y, float(z(q + d, y)) - h - e) for d, h in ((3, 0), (24, 0), (34, 2), (88, 2), (96, 5), (108, 5))] for y in m for q in [float(fx(y))]], r=4, grupo="estructura", paso=60)
    perfil("Travesaño delantero del techo, interior", [[(q + d, y, float(z(q + d, y)) - h) for d, h in ((3, 8), (22, 8), (36, 36), (72, 42), (94, 13), (108, 13))] for y in ys for q in [float(fx(y))]], r=7, grupo="estructura", paso=60,
           agujeros=[rr(560 + s * q, 71, a, 24, 5) for s in (1, -1) for q, a in ((470, 40), (400, 40), (310, 70))] + [circ(560 + s * 180, 71, 8) for s in (1, -1)])
    # canal del portón, soldado al borde trasero del techo, con las bisagras (punto 14)
    fin = lambda y: float(I(abs(y), [0, 380, 500], [1640, 1625, 1600]))
    def zt(x, y, h):   # el fondo del canal se queda en el alto del punto 14 aunque el techo tenga menos comba
        q = min(x, fin(y))
        sobra = (orla(q) + 46 - zc(q)) * (1 - np.abs(y / ye(q)) ** 2.4)
        return float(z(q, y)) - h + sobra * h / 38.5
    tira = lambda nombre, sec, ys, **k: perfil(nombre, [[(fin(y) + d, y, zt(fin(y) + d, y, h)) for d, h in sec] for y in ys], grupo="estructura", paso=60, **k)
    ys = np.linspace(-488, 488, 13)
    tira("Canal trasero del techo", ((0, 5), (-6, 12), (-20, 26), (-16, 34), (34, 42), (40, 32)), ys, r=4, agujeros=[punto(14, s) for s in (1, -1)])
    tira("Travesaño trasero del techo, exterior", ((-150, 12), (-136, 12), (-122, 15), (-54, 13), (-30, 37), (24, 45)), ys, r=5, agujeros=[(1617, s * 368, 1085, 9) for s in (1, -1)], nervios=[(rr(488 + q, 62, 70, 20), -4) for q in (-400, -270, -135, 0, 135, 270, 400)])
    tira("Travesaño trasero del techo, interior", ((-150, 14.6), (-136, 14.6), (-116, 52), (-42, 68), (6, 48), (24, 48)), ys, r=7, agujeros=[circ(488 + q, 95, 13) for q in (-420, -300, -180, -60, 60, 180, 300, 420)])
    panel("Refuerzo de la bisagra del portón", rr(1612, 368, 34, 120, 6)(), lambda x, y: np.c_[x, y, [zt(fin(b), b, 38.5) - (a - fin(b) + 25) * .148 - 1.5 for a, b in zip(x, y)]], agujeros=[circ(1617, 368, 7), circ(1613, 402, 4), circ(1613, 334, 4)], espejo=True,
          grupo="refuerzo", paso=25)


def soporte_del_gato():
    """Pieza del lado izquierdo del maletero, contra el panel de cola (lámina 1-18): su sitio y tamaño son estimados."""
    perfil("Soporte del gato", [[(q, y, 530), (q, y, 505), (q - 2, y, 434), (q - 68 + d, y, 430), (q - 76 + d, y, 452)] for y, d, q in ((-474, 12, 2941), (-462, 0, 2942), (-408, 0, 2946), (-396, 12, 2947))], r=8, suave=False, grupo="refuerzo", paso=25,
           agujeros=[circ(39, 130, 9), circ(39, 45, 6)], nervios=[(rr(d, 70, 8, 80), 4) for d in (16, 62)])


PILOTO = ((790, 636, 22), (729, 660, 25), (656, 752, 21))   # relieves redondos de la caja del piloto: (y, z, radio)


def cola():
    comba = lambda y: -42 * (np.abs(y) / 700) ** 2
    canto = lambda y, z, a, b, c, d: np.clip(np.minimum(np.minimum(y - a, b - y), np.minimum(z - c, d - z)) / 7, 0, 1)
    # recesos de dos niveles a cada lado (láminas 1-18 y 4-8)
    hueco = lambda y, z: 9 * canto(np.abs(y), z, 344, 552, 588, 728) + 5 * canto(np.abs(y), z, 236, 351, 588, 728) - 6 * canto(y, z, -44, 44, 612, 692)
    # asientos de cuatro tuercas soldadas; como los agujeros pequeños, medidos con las cámaras de tres fotos (unos 5 mm de error)
    tuercas = [(s * 97, z) for s in (1, -1) for z in (686, 617)]
    asiento = lambda y, z: 4 * sum(np.clip((14 - np.hypot(y - a, z - b)) / 4, 0, 1) for a, b in tuercas)
    f = lambda y, z: np.c_[I(z, [262, 404, 414, 551, 584, 748], [2962, 2963, 2969, 2970, 3012, 3014]) + comba(y) - hueco(y, z) + asiento(y, z), y, z]
    c = [(-612, 378), (-600, 350), (-562, 264), (-520, 258), (-504, 276), (-440, 284), (-424, 262), (424, 262), (440, 284), (504, 276), (520, 258), (562, 264), (600, 350), (612, 378), (604, 520), (584, 700), (560, 744), (-560, 744), (-584, 700), (-604, 520)]
    panel("Panel de cola exterior", c, f, grupo="exterior", paso=60, agujeros=[circ(s * 512, 340, 28) for s in (1, -1)] + [circ(s * y, 338, 6) for s in (1, -1) for y in (466, 556)] + [circ(219, 496, 15)] + [circ(s * 302, 648, 24) for s in (1, -1)] + [circ(s * y, z, r) for s in (1, -1) for y, z, r in ((329, 671, 4), (274, 619, 4), (493, 630, 6), (372, 655, 5), (97, 686, 4), (97, 617, 4))] + [rr(0, 650, 46, 40, 8)],
          nervios=[(rr(y, 309 + 11 * (i in (0, 1, 6, 7)), 27, 84 + 22 * (i in (0, 1, 6, 7)), 8), 8, 5) for i, y in enumerate((-349, -245, -145, -41, 57, 155, 254, 351))]
          + [(rr(y, 494, 33, 62), 6) for y in (-502, -190, 369, 447)] + [(rr(y, 510, 84, 30), 6) for y in (-106, 150)] + [(rr(73, 380, 215, 30, 8), -6)] + [(circ(s * 191, 660, 19), 5) for s in (1, -1)],
          lineas=[np.r_[q, q[:1]] for a, b in tuercas for q in (circ(a, b, 14)(), circ(a, b, 10)())] + [[(-a, z), (a, z)] for a, z in ((609, 404), (608, 414), (601, 551), (595, 584))] + [np.array([(s * a, b) for a, b in q]) for s in (1, -1) for e in (0, 7)
                                                                    for q in ([(e - 44, 612 + e), (44 - e, 612 + e), (44 - e, 692 - e), (e - 44, 692 - e), (e - 44, 612 + e)], [(344 + e, 588 + e), (552 - e, 588 + e), (552 - e, 728 - e), (344 + e, 728 - e), (344 + e, 588 + e)], [(344, 588 + e), (236 + e, 588 + e), (236 + e, 728 - e), (344, 728 - e)])])
    ys = np.linspace(-575, 575, 11)
    perfil("Panel de cola interior", [[(3010 + q, y, 747), (2990 + q, y, 750), (2925 + q, y, 742), (2915 + q, y, 700), (2935 + q, y, 575), (2962 + q, y, 545), (2963 + q, y, 525)] for y in ys for q in [float(comba(y))]],
           r=8, grupo="estructura", paso=70, agujeros=[rr(575 + s * 330, 190, 170, 80, 20) for s in (1, -1)] + [rr(575, 190, 90, 60, 14)])
    q = [float(comba(y)) for y in ys]
    perfil("Soporte de la cerradura del portón", [[(2954, y, 526), (2953, y, 540), (2925, y, 574), (2904, y, 640), (2903, y, 712)] for y in (-62, -40, 40, 62)], r=6, grupo="refuerzo", paso=30, agujeros=[rr(62, 135, 46, 60, 10), circ(20, 160, 5), circ(104, 160, 5)])
    perfil("Soporte superior de la fascia", [[(3016 + c, y, 576), (3016 + c, y, 592), (3038 + c, y, 590), (3040 + c, y, 581)] for y, c in zip(ys * 1.025, q)], r=3, grupo="refuerzo", paso=60, agujeros=[circ(589 + s * y, 28, 4) for s in (1, -1) for y in (88, 260, 413, 573)] + [rr(589 + s * y, 28, 42, 11) for s in (1, -1) for y in (34, 141, 233, 323, 379)])
    # caja del piloto: cierra la aleta contra el panel de cola
    orilla = np.array(PIEZAS.pop("perfil")[1][1:])[:, 1:]
    # piel de abajo, cuenco y repisa: profundidad calculada con la cámara de una foto de la caja sin piloto (la pared queda unos 80 mm más adentro que la piel); error de unos 20 mm.
    # la altura de la repisa y del soporte de la fascia sale de tres fotos de la cola sin pilotos (unos 10 mm de error)
    piel = lambda y: S(y, [560, 600, 640, 671, 725, 772, 812, 839, 862, 886], [2940, 2938, 2950, 2956, 2951, 2932, 2901, 2862, 2822, 2801])

    def g(y, z):
        pared = np.minimum(S(y, [560, 600, 615, 640, 680, 711, 747, 796, 860, 890], [2990, 2976, 2930, 2888, 2868, 2860, 2830, 2812, 2803, 2801]), f(y, z)[:, 0] - 2)
        q = np.clip((614 - z) / 36, 0, .999)
        pared = pared + 34 * (1 - np.sqrt(1 - q * q)) * np.clip((870 - y) / 60, 0, 1)
        d = np.clip(_dist(np.c_[y, z], orilla) / I(y, [620, 700], [75, 28]), 0, 1)
        arriba = 2801 + (pared - 2801) * np.sqrt(d * (2 - d))
        aro = sum(np.clip((e - np.hypot(y - a, z - b)) / 5, 0, 1) for a, b, e in PILOTO)
        return np.c_[arriba + 5 * aro + (piel(y) - arriba) * np.clip((578 - z) / I(y, [605, 640], [27, 6]), 0, 1), y, z]
    # filas de puntos paralelas a la orilla: sin ellas el canto redondo sale con facetas
    borde = [(608, 380), (680, 376), (770, 376), (825, 388), (862, 414)] + orilla.tolist() + [(584, 752), (580, 700), (600, 518)]
    q = _densa(orilla, 24)
    n = np.gradient(q, axis=0)[:, ::-1] * (1, -1)
    n /= np.linalg.norm(n, axis=1)[:, None]
    n *= 1 if dentro((q + n * 9)[len(q) // 2:][:1], borde)[0] else -1
    filas = [r[dentro(r, borde) & (_dist(r, orilla) > k * .93) & ((k < 11) | (np.abs(r[:, 1] - 582) > 28))] for k in (4, 11, 21, 34, 50) for r in [q + n * k]]
    vueltas = [np.r_[q, q[:1]] for a, b, e in PILOTO for q in (circ(a, b, e)(), circ(a, b, e - 5)())]
    panel("Caja del piloto trasero", borde, g, espejo=True, grupo="exterior", paso=17, lineas=filas + vueltas + [[(597, z), (884, z)] for z in (571, 578, 586, 598, 614)] + [[(y, 602), (y, 742)] for y in (612, 622, 634, 647)],
          agujeros=[rr(*PILOTO[0][:2], 17, 17, 2), circ(*PILOTO[1][:2], 12), rr(*PILOTO[2][:2], 17, 17, 2)] + [circ(866, z, 4) for z in (584, 514)], nervios=[(rr(657, 404, 76, 16, 7), 5)])
    # repisa curva bajo el piloto, con sus dientes
    # canto de fuera medido con la cámara de dos fotos de coches sin parachoques (unos 15 mm de error)
    ys = np.linspace(604, 826, 27)
    xg = lambda y: float(piel(y))
    canto_x = lambda y: float(I(y, [604, 648, 698, 726, 748, 772, 790, 806, 818, 826], [3009, 3000, 2987, 2975, 2962, 2948, 2933, 2915, 2896, 2880]))
    canto_z = lambda y: float(I(y, [604, 700, 760, 792, 826], [584, 589, 589, 581, 566]))
    perfil("Repisa del piloto trasero", [[(e - 14, y, min(580, z)), (e + 4, y, min(580, z)), (x - h, y, z), (x - h + 1, y, z - 11)] for i, y in enumerate(ys) for h in [4 * (i % 7 in (3, 4))] for x, z in [(canto_x(y), canto_z(y))] for e in [min(xg(y), x - 20)]],
           r=3, espejo=True, grupo="refuerzo", paso=22, suave=False, agujeros=[(2968, 704, 588, 4), (2892, 811, 573, 4)])
    panel("Costado del maletero, cierre", [(2795, 390), (2919, 390), (2919, 440), (2795, 440)], lambda x, z: np.c_[x, 690 + 0 * x, z], espejo=True, grupo="lateral")


SUELDAS = []   # (zona, pieza, sitio, puntos), para contarlas


def suelda(zona, pieza, n, v, eje=None, a=None, b=None, lados=None):
    """Pone n puntos de soldadura sobre una chapa, a partes iguales. Con eje (0 x, 1 y, 2 z), v es el desarrollo del perfil en mm (negativo: desde el otro borde)
    y a, b el tramo en el coche; si no, v es una línea en las coordenadas de la chapa (negativas, desde el final)."""
    f, cont, huecos, manos = FORMAS[pieza]
    L, D = cont.max(0)
    if eje is None:
        q = _densa(np.array([(x, y) if a == "tal cual" else (x % L if x < 0 else x, y % D if y < 0 else y) for x, y in v], float), 1)
    else:
        u = np.linspace(0, L, int(L))
        q = np.c_[u, 0 * u + (D + v if v < 0 else v)]
        p = f(q[:, 0], q[:, 1])[:, eje]
        i, j = sorted((np.abs(p - a).argmin(), np.abs(p - b).argmin()))
        q = q[i:j + 1]
    largo = np.r_[0, np.cumsum(np.linalg.norm(np.diff(f(*q.T), axis=0), axis=1))]
    q = q[np.searchsorted(largo, np.linspace(0, largo[-1], n) if n > 1 else [largo[-1] / 2]).clip(0, len(q) - 1)]
    assert dentro(q, cont).all() and not any(dentro(q, h).any() for h in huecos), ("soldadura fuera de la chapa", zona, pieza, q[~dentro(q, cont)])
    P, e = f(*q.T), .5
    U, W = f(q[:, 0] + e, q[:, 1]) - f(q[:, 0] - e, q[:, 1]), f(q[:, 0], q[:, 1] + e) - f(q[:, 0], q[:, 1] - e)
    N = np.cross(U, W)
    N /= np.linalg.norm(N, axis=1)[:, None]
    U /= np.linalg.norm(U, axis=1)[:, None]
    W = np.cross(N, U)
    k = np.radians(np.arange(0, 360, 45))
    for s in lados or manos:
        SUELDAS.append((zona, pieza, s, n))
        for o, u, w, m in zip(P, U, W, N):
            aro = 3.2 * (np.cos(k)[:, None] * u + np.sin(k)[:, None] * w)
            V = np.r_[o + aro + m * 1.3, o + aro - m * 1.3]
            F = np.array([(0, i, i + 1) for i in range(1, 7)] + [(8, i + 9, i + 8) for i in range(1, 7)] + [t for i in range(8) for t in ((i, i + 8, (i + 1) % 8), ((i + 1) % 8, i + 8, (i + 1) % 8 + 8))])
            BOTONES.setdefault(zona, []).append((V * (1, s, 1), F if s > 0 else F[:, ::-1]))


BOTONES = {}


def soldaduras():
    """Puntos de soldadura del manual (láminas 3-45 a 3-85): el número es el suyo; el sitio, repartido por la pestaña que dibuja."""
    BOTONES.clear()
    SUELDAS.clear()
    # frente: barra con caja del faro (3-45), tirante (3-46), chapa interior con larguero (3-52)
    for u in (10, -10):
        suelda("frente", "Barra superior delantera", 7, [(u, 14), (u, -14)])
    suelda("frente", "Tirante del frente", 5, [(8, 70), (8, -50)])
    suelda("frente", "Tirante del frente", 5, [(-8, 70), (-8, -50)])
    for l, a, b in (("izq.", 9, 2), ("der.", 11, 2)):
        suelda("frente", f"Chapa interior delantera {l}", a, [(-822, 7), (-424, 7)], a="tal cual")
        suelda("frente", f"Chapa interior posterior {l}", b, [(-178, 7), (-100, 7)], a="tal cual")
        suelda("frente", f"Torre delantera {l}", 3, [(-8, 60), (-8, -60)])
    # cartelas (3-54), caja del faro (3-53), extensión del marco (3-53) y zona trasera del larguero (3-55)
    for pieza, delante in (("Placa del extremo exterior", 5), ("Placa del extremo interior", 6)):
        suelda("frente", pieza, delante, [(-1030, 330), (-1030, 112)], a="tal cual")
        suelda("frente", pieza, 8, [(-1022, 352), (-945, 352), (-926, 366)], a="tal cual")
    suelda("frente", "Placa del extremo exterior", 3, [(-1022, 372), (-960, 372)], a="tal cual")
    suelda("frente", "Placa del extremo exterior", 4, [(-853, 290), (-853, 136)], a="tal cual")
    suelda("frente", "Placa del extremo exterior", 7, [(-880, 109), (-912, 109), (-950, 84), (-985, 56), (-1027, 66), (-1027, 100)], a="tal cual")
    for l in ("der.", "izq."):
        suelda("frente", f"Caja del faro {l}", 8, [(-829, 556), (-829, 790)], a="tal cual")
        suelda("frente", f"Caja del faro {l}", 5, [(-1010, 415), (-880, 415)], a="tal cual")
    suelda("frente", "Marco superior delantero", 10, 24, 0, -110, 175)
    for l in ("der.", "izq."):
        suelda("frente", f"Chapa interior posterior {l}", 9, [(-77, 12), (-77, 208)], a="tal cual")
    for n, v in ((10, [(8, 6), (-8, 6)]), (10, [(8, -6), (-8, -6)]), (8, [(7, 20), (7, -20)]), (7, [(-7, 20), (-7, -20)])):
        suelda("frente", "Cajón trasero del larguero", n, v)
    suelda("pilares", "Pilar central exterior, parte de atrás", 10, [(1514, 247), (1624, 247)], a="tal cual")
    suelda("salpicadero", "Panel del salpicadero", 20, [(y, float(junta_torpedo(y)) - 6) for y in np.linspace(-690, 690, 40)], a="tal cual")
    # estribo y su refuerzo (3-62 y 3-63); pilares (3-59 y 3-65)
    suelda("estribo", "Estribo exterior", 16, 8, 0, 480, 1330)
    suelda("estribo", "Estribo exterior", 27, -21, 0, 330, 1720)
    suelda("estribo", "Refuerzo del estribo", 6, 6, 0, 165, 480)
    suelda("estribo", "Refuerzo del estribo", 7, 6, 0, 1320, 1715)
    suelda("estribo", "Refuerzo del estribo", 20, -6, 0, 320, 1715)
    suelda("pilares", "Pilar delantero inferior exterior", 7, [(8, 12), (8, -12)])
    suelda("pilares", "Pilar delantero inferior exterior", 10, -7, 2, 130, 590)
    suelda("pilares", "Pilar delantero inferior exterior", 5, 7, 2, 272, 470)
    suelda("pilares", "Pilar central exterior", 21, 7, 2, 1040, 262)
    suelda("pilares", "Pilar central exterior", 19, -7, 2, 1080, 280)
    suelda("pilares", "Pilar trasero", 25, 9, 0, 1610, 2380)
    # aleta (3-66 y 3-67)
    suelda("aletas", "Aleta trasera, parte delantera", 9, [(1462, 122), (1728, 122), (1728, 182)], a="tal cual")
    for l in ("der.", "izq."):
        suelda("aletas", f"Aleta trasera {l}", 15, 8, 0, 1748, 2590)
        suelda("aletas", f"Aleta trasera {l}", 15, -6, 0, 1650, 2380)
        suelda("aletas", f"Aleta trasera {l}", 11, [(-7, 40), (-7, -12)])
    # paso de rueda trasero (3-84): el derecho lleva más
    for l, a, b, x1, x2 in (("izq.", 24, 13, 2600, 2560), ("der.", 28, 15, 2822, 2500)):
        suelda("pasos de rueda", f"Paso de rueda trasero interior {l}", a, 8, 0, 1642, x1)
        suelda("pasos de rueda", f"Paso de rueda trasero interior {l}", b, -7, 0, 1720, x2)
    # techo (3-78 y 3-79)
    borde = [(730 + 108 * (y / 552) ** 2 + 9, y) for y in np.linspace(-535, 535, 60)]
    suelda("techo", "Techo", 19, borde, a="tal cual")
    for s in (1, -1):
        suelda("techo", "Techo", 16, [(x, s * float(S(x, [690, 840, 1100, 1300, 1500, 1660], [600, 556, 534, 534, 545, 552]) - 9)) for x in np.linspace(870, 1570, 40)], a="tal cual")
    suelda("techo", "Canal trasero del techo", 6, 52, 1, -340, 340)
    suelda("techo", "Canal trasero del techo", 14, 82, 1, -470, 470)
    # panel de cola (3-69)
    suelda("cola", "Panel de cola exterior", 24, [(-585, 402), (585, 402)], a="tal cual")
    suelda("cola", "Panel de cola exterior", 16, [(-424, 269), (424, 269)], a="tal cual")
    for s in (1, -1):
        suelda("cola", "Panel de cola exterior", 8, [(s * 553, 735), (s * 576, 700), (s * 594, 522), (s * 601, 415)], a="tal cual")
        suelda("cola", "Panel de cola exterior", 4, [(s * 598, 372), (s * 558, 308)], a="tal cual")
        suelda("cola", "Panel de cola exterior", 3, [(s * 545, 291), (s * 505, 291)], a="tal cual")
        suelda("cola", "Panel de cola exterior", 2, [(s * 474, 291), (s * 446, 291)], a="tal cual")
    # piso trasero (3-71) y su travesaño inferior (3-73): a la izquierda, uno más por fuera del larguero
    piso = "Piso del maletero"
    for s, n in ((1, 5), (-1, 7)):
        suelda("piso trasero", piso, n, [(2510, s * 537), (2580, s * 549), (2640, s * 559), (2700, s * 563), (2830, s * 563)], a="tal cual")
        suelda("piso trasero", piso, 6, [(2440, s * 419), (2520, s * 435), (2580, s * 451), (2640, s * 459), (2700, s * 467), (2830, s * 467)], a="tal cual")
        suelda("piso trasero", piso, 4, [(2935, s * 470), (2935, s * 556)], a="tal cual")
    suelda("piso trasero", "Piso del asiento trasero", 18, [(2082, -455), (2082, 455)], a="tal cual")
    suelda("piso trasero", piso, 12, [(2938, -420), (2938, 420)], a="tal cual")
    suelda("piso trasero", "Travesaño trasero inferior", 8, 6, 1, -285, 285)
    suelda("piso trasero", "Travesaño trasero inferior", 6, -6, 1, -285, 285)
    for a, b in ((-464, -428), (428, 464)):
        for v in (10, -10):
            suelda("piso trasero", "Travesaño trasero inferior", 4, v, 1, a, b)
    for l in ("der.", "izq."):
        suelda("piso trasero", f"Soporte delantero del tanque {l}", 5, [(20, -6), (-20, -6)])
    suelda("aletas", "Caja de la boca de combustible", 4, [(-16, 40), (-16, -40)])
    for zona, q in BOTONES.items():
        n = 0
        F = []
        for V, T in q:
            F.append(T + n)
            n += len(V)
        PIEZAS[f"Puntos de soldadura: {zona}"] = np.concatenate([V for V, _ in q]), np.concatenate(F), "soldadura"


def sella(zona, pieza, linea, hacia, lados=None):
    """Cordón de sellador aplastado (9 x 3 mm) sobre una chapa, por la cara que mira `hacia`. Línea en las coordenadas de la chapa."""
    f, cont, huecos, manos = FORMAS[pieza]
    q = _densa(np.array(linea, float), 14)
    q = q[dentro(q, cont)]
    P, e = f(*q.T), .5
    P, i = P[np.r_[True, np.linalg.norm(np.diff(P, axis=0), axis=1) > 2]], np.r_[True, np.linalg.norm(np.diff(P, axis=0), axis=1) > 2]
    q = q[i]
    N = np.cross(f(q[:, 0] + e, q[:, 1]) - f(q[:, 0] - e, q[:, 1]), f(q[:, 0], q[:, 1] + e) - f(q[:, 0], q[:, 1] - e))
    N /= np.linalg.norm(N, axis=1)[:, None]
    N *= np.where(N @ np.array(hacia, float) < 0, -1, 1)[:, None]
    T = np.gradient(P, axis=0)
    W = np.cross(T, N)
    W /= np.linalg.norm(W, axis=1)[:, None]
    sec = ((-4.5, -.4), (-3, 2.2), (0, 3), (3, 2.2), (4.5, -.4))
    k, n = len(sec), len(P)
    V = np.stack([P + W * a + N * (b + .6) for a, b in sec], 1).reshape(-1, 3)
    F = [t for i in range(n - 1) for j in range(k) for a, b in [(i * k + j, i * k + (j + 1) % k)] for t in ((a, a + k, b), (b, a + k, b + k))]
    F = np.array(F + [(0, j, j + 1) for j in range(1, k - 1)] + [((n - 1) * k, (n - 1) * k + j + 1, (n - 1) * k + j) for j in range(1, k - 1)])
    vol = np.einsum("ij,ij->", V[F[:, 0]], np.cross(V[F[:, 1]], V[F[:, 2]]))
    F = F if vol > 0 else F[:, ::-1]
    for s in lados or manos:
        CORDONES.setdefault(zona, []).append((V * (1, s, 1), F if s > 0 else F[:, ::-1]))


CORDONES = {}


def selladores():
    """Costuras selladas de la sección 4 del manual (figuras 6 a 28); van sobre la chapa que el dibujo señala."""
    CORDONES.clear()
    dos = (1, -1)
    contorno = lambda pieza, k: (lambda c: c.mean(0) + (c - c.mean(0)) * k)(np.array(FORMAS[pieza][1], float))
    sella("salpicadero", "Panel del salpicadero", [(y, float(junta_torpedo(y)) - 8) for y in np.linspace(-700, 700, 40)], (-1, 0, 0))
    media = [(x + 6, min(y, 705)) for x, y in COSTURA[1:]]
    sella("piso", "Piso delantero", [(x, -y) for x, y in media[::-1]] + media, (0, 0, 1))
    media = [(-39, 112), (-20, 146), (40, 180), (80, 214), (91, 250), (91, 705)]
    sella("piso", "Faldón del salpicadero", [(x, -y) for x, y in media[::-1]] + media, (0, 0, -1))
    media = [(x + 14, min(y, 705)) for x, y in COSTURA[1:]]
    sella("piso", "Piso delantero", [(x, -y) for x, y in media[::-1]] + media, (0, 0, -1))   # el cordón doble que se ve desde abajo
    sella("piso", "Piso delantero", [(1376, -705), (1376, 705)], (0, 0, 1))
    for s in dos:
        sella("piso", "Piso del asiento trasero", [(x, s * (y - 9)) for x, y in zip(*YF) if x <= 2085] + [(2098, s * 474)], (0, 0, 1))
        sella("piso", "Piso del maletero", [(x, s * (y - 9)) for x, y in zip(*(YF_DER if s > 0 else YF)) if x > 2300], (0, 0, 1))
    sella("piso", "Piso del asiento trasero", [(2097, -474), (2097, 474)], (0, 0, 1))   # costura con el piso del asiento
    c = FORMAS["Torre trasera"][1]
    sella("pasos de rueda", "Torre trasera", [(PUNTOS[9][0] + (x - PUNTOS[9][0]) * .955, np.clip(v, 7, c[:, 1].max() - 7)) for x, v in np.r_[c, c[:1]]], (0, .5, -1))
    sella("pasos de rueda", "Escuadra de la repisa trasera", [(PUNTOS[9][0] + (x - PUNTOS[9][0]) * .97, v) for x, v in FORMAS["Escuadra de la repisa trasera"][1] if abs(x - PUNTOS[9][0]) > 60 and v > 20 and x > PUNTOS[9][0]], (0, -.5, 1))
    sella("costados", "Aleta trasera, parte delantera", [(1562, 427), (1803, 427)], (0, 1, 0))
    for pieza, u in (("Pilar delantero inferior exterior", 7), ("Pilar central exterior", FORMAS["Pilar central exterior"][1][:, 0].max() - 7)):
        d = FORMAS[pieza][1][:, 1].max()
        sella("costados", pieza, [(u, 16), (u, d - 30)], (0, 1, 0))
    q = contorno("Caja del piloto trasero", .965)
    sella("cola", "Caja del piloto trasero", [p for p in q if p[1] > 450 and (p[0] > 640 or p[1] > 745)], (1, .3, 0))
    sella("cola", "Panel de cola exterior", [(-577, 736), (-590, 700), (-598, 520), (-605, 385)], (1, 0, 0), dos)
    x4, y4, *_ = PUNTOS[4]
    sella("vano", "Asiento de la torre delantera", [(x4 + 105 * np.cos(a), y4 + 105 * np.sin(a)) for a in np.radians(np.arange(0, 361, 8))], (0, 0, 1))
    for l, s in (("der.", 1), ("izq.", -1)):
        sella("vano", f"Chapa interior delantera {l}", [(-792, 213), (-424, 213)], (0, -1, 0))
    for zona, q in CORDONES.items():
        n = np.cumsum([0] + [len(V) for V, _ in q])
        PIEZAS[f"Sellador: {zona}"] = np.concatenate([V for V, _ in q]), np.concatenate([F + a for (_, F), a in zip(q, n)]), "sellador"


def separa(tope=2, R=5, vueltas=6):
    """Aparta las chapas soldadas que se atraviesan: corre los vértices de una por la normal de la otra hasta dejar libre el grueso de las dos.

    Prueba las dos chapas y los dos lados, y solo guarda el cambio si quedan menos cruces en total. Ningún vértice se mueve más de `tope` mm, y nada junto a un punto de control."""
    media = lambda V: (V[:len(V) // 2] + V[len(V) // 2:]) / 2
    arbol = lambda V, F: BVHTree.FromPolygons(V.tolist(), F.tolist())
    grueso = {n: float(np.median(np.linalg.norm(V[:len(V) // 2] - V[len(V) // 2:], axis=1))) for n, (V, F, _) in PIEZAS.items()}
    ENT = {n: arbol(V, F) for n, (V, F, _) in PIEZAS.items()}
    caja = {n: (V.min(0) - tope, V.max(0) + tope) for n, (V, _, _) in PIEZAS.items()}
    cerca = {n: [k for k in PIEZAS if k != n and (caja[k][0] < caja[n][1]).all() and (caja[n][0] < caja[k][1]).all()] for n in PIEZAS}
    inicio = {n: V for n, (V, _, _) in PIEZAS.items()}
    cruces = lambda T, n: sum(len(T.overlap(ENT[k])) for k in cerca[n])

    fijos = np.array([(x, s * y, z) for x, y, z, _ in (PUNTOS | PUNTOS_B).values() for s in (1, -1)])

    def aparta(x, y, lado):
        V, F, _ = PIEZAS[x]
        W, G, _ = PIEZAS[y]
        m, F, G = len(V) // 2, F[(F < len(V) // 2).all(1)], G[(G < len(W) // 2).all(1)]
        P, Q, hueco = media(V), media(W), (grueso[x] + grueso[y]) / 2 + .15
        O, B = media(inicio[x]), arbol(Q, G)
        en = np.flatnonzero(((P > Q.min(0) - R) & (P < Q.max(0) + R)).all(1))
        libre = (np.linalg.norm(O[:, None] - fijos, axis=2).min(1) > 45)[:, None]
        for _ in range(vueltas):
            mueve = np.zeros_like(P)
            for i in en:
                c, n, _, d = B.find_nearest(P[i], R)
                if c is not None:
                    n = np.array(n) * lado
                    h = float((P[i] - np.array(c)) @ n)
                    if d < .05 or abs(h) > .9 * d:   # justo encima de la chapa, no más allá de su borde
                        mueve[i] = n * max(hueco - h, 0)
            A = arbol(P, F)
            for q in Q[((Q > P[en].min(0) - R) & (Q < P[en].max(0) + R)).all(1)] if len(en) else ():
                c, n, t, d = A.find_nearest(q, hueco)   # la otra asoma por el medio de un triángulo grande
                if c is not None and (d < .05 or abs((q - np.array(c)) @ np.array(n)) > .9 * d):
                    v = F[t]
                    if not mueve[v].any():
                        z = np.array(B.find_nearest(q)[1]) * lado
                        mueve[v] = z * max(hueco - (np.array(c) - q) @ z, 0) / 2
            P1 = P + mueve * libre
            e = P1 - O
            P1 = O + e * np.minimum(1, tope / np.maximum(np.linalg.norm(e, axis=1), 1e-9))[:, None]
            if np.abs(P1 - P).max() < .05:
                break
            P = P1
        return V + np.tile(P - media(V), (2, 1))

    # las que son espejo de la derecha se calculan una vez y se reflejan al final
    der = lambda n: n[:-4] + "der."
    espejo = {n for n in PIEZAS if n.endswith("izq.") and der(n) in PIEZAS and inicio[n].shape == inicio[der(n)].shape and np.allclose(inicio[n], inicio[der(n)] * (1, -1, 1))}
    pares = sorted(((len(ENT[a].overlap(ENT[b])), a, b) for a in PIEZAS for b in cerca[a] if a < b), reverse=True)
    for n0, a, b in pares:
        if not n0:
            break
        mejor = None
        for x, y in ((a, b), (b, a)):
            if PIEZAS[x][2] == "exterior" or x in espejo or x[-4:] not in ("der.", "izq.") and y[-4:] in ("der.", "izq."):
                continue   # lo que se ve por fuera no se toca, y las piezas centrales no se mueven por una lateral: perderían la simetría
            antes = cruces(ENT[x], x)
            for lado in (1, -1):
                V = aparta(x, y, lado)
                T = arbol(V, PIEZAS[x][1])
                gana = antes - cruces(T, x)
                if gana > 0 and (mejor is None or gana > mejor[0]):
                    mejor = gana, x, V, T
        if mejor:
            _, x, V, T = mejor
            PIEZAS[x], ENT[x] = (V, *PIEZAS[x][1:]), T
            y = x[:-4] + "izq."
            if y in espejo:
                PIEZAS[y] = (V * (1, -1, 1), *PIEZAS[y][1:])
                ENT[y] = arbol(*PIEZAS[y][:2])


def todo():
    for h in (piso, piso_trasero, largueros_traseros, pasos_de_rueda, largueros_delanteros, faros_y_barra, alero, salpicadero, costados, aletas, techo, cola, soporte_del_gato, separa, soldaduras, selladores):
        h()
    return PIEZAS


# Distancias entre puntos del manual (2-32, proyectadas en planta): (a, b, mismo lado, mm)
COTAS = [(1, 1, 0, 1005), (2, 2, 0, 1025), (5, 5, 0, 865), (6, 6, 0, 1155), (7, 7, 0, 840), (8, 8, 0, 1024), (9, 9, 0, 1040), (1, 5, 0, 1409), (2, 5, 0, 1181), (5, 6, 0, 1868), (6, 7, 0, 1159),
         (6, 8, 0, 1573), (7, 8, 0, 1080), (3, 3, 0, 1104)]
DONDE = {1: "Travesaño delantero inferior", 2: "Larguero delantero der.", 3: "Asiento de la torre delantera der.", 5: "Larguero delantero der.", 6: "Soporte del brazo tirado der.",
         7: "Travesaño trasero inferior",
         12: "Marco superior delantero der.", 14: "Canal trasero del techo", 16: "Canal del portón der.", 24: "Larguero delantero der.", 25: "Larguero delantero izq.", 26: "Caja del faro der.", 28: "Torpedo superior",
         29: "Travesaño delantero inferior", 30: "Barra superior delantera", 30.5: "Barra superior delantera", 32: "Pilar central exterior der.", 33: "Pilar central interior der.", 34: "Barra superior delantera",
         35: "Refuerzo del túnel", 36: "Piso del asiento trasero", 8: "Larguero trasero der.", 9: "Asiento de la torre trasera der."}

BORDES = {13: "Techo", 15: "Canal del portón der.", 17: "Pilar delantero superior exterior der.", 18: "Pilar central exterior der.", 19: "Pilar delantero inferior exterior der.",
          20: "Pilar delantero inferior exterior der.", 21: "Pilar central exterior der.", 22: "Pilar central exterior der.", 23: "Caja del faro der."}
# Distancias reales en 3D (2-36 a 2-38): (a, b, mismo lado, mm). El 27 de la 2-37 es el 12, y el 31 de la 2-38 es el 21
COTAS_B = [(12, 12, 0, 1482), (12, 13, 0, 1541), (13, 13, 0, 1104), (14, 14, 0, 736), (14, 16, 0, 1624), (15, 15, 0, 1200), (15, 16, 0, 1326), (16, 16, 0, 1122), (17, 18, 1, 830), (18, 21, 1, 840),
           (18, 20, 1, 1276), (17, 22, 1, 910), (19, 22, 1, 1173), (12, 3, 1, 532), (12, 26, 1, 953), (12, 26, 0, 1757), (26, 26, 0, 1470), (23, 23, 0, 820), (28, 23, 1, 1185), (28, 24, 1, 902),
           (28, 25, 1, 957), (29, 29, 0, 1035), (29, 30, 0, 658), (29, 30.5, 1, 671), (33, 33, 0, 1330), (32, 32, 0, 1582), (21, 21, 0, 1472), (20, 20, 0, 1444)]


def bordes_de_agujero(nombre, cerca, radio):
    """Centro real, medido en la malla, del agujero más próximo a un punto."""
    V, F, _ = PIEZAS[nombre]
    m = len(V) // 2
    T = F[(F < m).all(1)]
    E = np.concatenate([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]])
    hay = set(map(tuple, E.tolist()))
    sig = {a: b for a, b in hay if (b, a) not in hay}
    mejor = None
    while sig:
        a, b = sig.popitem()
        lazo = [a]
        while b in sig:
            lazo.append(b)
            b = sig.pop(b)
        c = V[lazo]
        c = (c.min(0) + c.max(0)) / 2
        d = np.linalg.norm(V[lazo] - c, axis=1).max()
        if radio is None or .5 * radio < d < 1.8 * radio:
            q = np.linalg.norm(c - cerca)
            if mejor is None or q < mejor[0]:
                mejor = (q, c, d, V[lazo])
    return mejor


def comprobar():
    assert abs(_ancho(rr(0, 0, 100, 20, 1)()) - 20) < .3
    P = {k: np.array(v[:3], float) for k, v in PUNTOS.items()}
    for a, b, mismo, mm in COTAS:
        d = np.hypot(P[a][0] - P[b][0], P[a][1] - P[b][1] if mismo else P[a][1] + P[b][1])
        assert abs(d - mm) <= 2, (a, b, d, mm)
    print("Puntos del manual coherentes:", len(COTAS), "cotas a 2 mm o menos")
    # lo medido en la malla: el centro del agujero o, si el punto es un borde, la chapa más próxima
    peor, M = 0, {}
    P |= {k: np.array(v[:3], float) for k, v in PUNTOS_B.items()} | {30: np.array(CERROJO[0][:3]), 30.5: np.array(CERROJO[1][:3])}
    for k, nombre in DONDE.items():
        q = P[k] * (1, -1, 1) if nombre.endswith("izq.") else P[k]
        m = bordes_de_agujero(nombre, q, ((PUNTOS | PUNTOS_B)[k][3] if k < 30 or k > 31 else 6.6) / 2 or 38)
        if m is None:
            print(f"  punto {k}: sin agujero en {nombre}")
            return 999
        M[k] = m[1] * (1, 1 if P[k][1] < 0 else np.sign(m[1][1]) or 1, 1)
        peor = max(peor, m[0])
        print(f"  punto {k}: agujero a {m[0]:.1f} mm de su sitio en {nombre}; {(m[1] - q).round(1)}")
    for k, nombre in BORDES.items():
        t = PIEZAS[nombre][0][PIEZAS[nombre][1]]
        t = t[((P[k] > t.min(1) - 40) & (P[k] < t.max(1) + 40)).all(1)]
        V = (np.random.default_rng(0).dirichlet([1, 1, 1], 400) @ t).reshape(-1, 3)
        M[k] = V[np.linalg.norm(V - P[k], axis=1).argmin()]
    for a, b, mismo, mm in COTAS_B:
        d = np.linalg.norm(M[a] - M[b] * (1, 1 if mismo else -1, 1)) - mm
        print(f"  {a}-{b}: manual {mm}, modelo {mm + d:.1f} ({d:+.1f})" + ("  <<<" if abs(d) > 4 else ""))
        assert abs(d) <= 5, (a, b)
    for n, (V, F, _) in PIEZAS.items():
        a = np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]])
        assert (np.unique(np.sort(a, 1), axis=0, return_counts=True)[1] == 2).all(), f"malla abierta: {n}"
        assert len(np.unique(a, axis=0)) == len(a), f"caras al revés: {n}"
    for n, (V, F, _) in PIEZAS.items():   # nada del vano del motor asoma en la cabina
        if n.startswith(("Larguero delantero", "Travesaño del salp", "Cajón", "Refuerzo delantero", "Refuerzo trasero", "Torre del", "Chapa interior")):
            x, y, z = np.r_[V, V[F].mean(1)].T
            m = (np.abs(y) < 715) & (z > z_piso(x) + tunel(x, y) + 6) & (z < 590) & (x < 140)
            assert not m.any() or (x - x_dash(y, z))[m].max() <= 0, f"{n} atraviesa el salpicadero"
    print("Puntos de soldadura", sum(q[3] for q in SUELDAS))
    V = np.concatenate([p[0] for p in PIEZAS.values()])
    print("Piezas", len(PIEZAS), "· triángulos", sum(len(p[1]) for p in PIEZAS.values()), "· caja", V.min(0).round(), V.max(0).round())
    return peor


# un solo color de pintura, como sale de fábrica; las soldaduras algo más oscuras para que se vean
TONOS = dict.fromkeys(("exterior", "lateral", "frente", "piso", "estructura", "refuerzo"), "#d9dcdc") | {"soldadura": "#a9adad", "sellador": "#c9bd9c"}


def escena():
    """Lleva las piezas a Blender, en metros. Devuelve {nombre: objeto}. La estructura que carga va en azul."""
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
    import estudio3d as e
    e.nueva()
    mats = {g: e.material("acero", tono, Metallic=0, Roughness=.42) for g, tono in TONOS.items()}
    objs = {}
    for n, (V, F, g) in PIEZAS.items():
        o = objs[n] = e.malla(n, (V / 1000).tolist(), F.tolist(), mats[g])
        o.data.shade_smooth()
        o.data.set_sharp_from_angle(angle=np.radians(28))
    return e, objs


def exporta(sal, nombre):
    """Diseño de 3D Builds (`project/`), .glb y .blend con todas las piezas."""
    sal.mkdir(parents=True, exist_ok=True)
    e, objs = escena()
    import builds3d
    builds3d.llevar(sal / "project", objs, "Chasis 3000GT SL 1994", "stamp")
    e.exportar_juego(sal / f"{nombre}.glb", list(objs.values()), max_triangulos=200_000, texturas=0)
    e.guardar(sal / f"{nombre}.blend")


if __name__ == "__main__":
    todo()
    assert comprobar() <= 5, "algún agujero de control no está donde dice el manual"
    if len(sys.argv) > 1:
        exporta(Path(sys.argv[1]), "chasis_3000gt")
