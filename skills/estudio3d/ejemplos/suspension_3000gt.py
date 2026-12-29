"""Suspensión del Mitsubishi 3000GT SL 1994 (tracción delantera) con coilovers en lugar de los amortiguadores de serie.

Ejes y mm de `chasis_3000gt.py`: x hacia atrás, +y al lado derecho del coche, z desde la línea de referencia.
Del manual de servicio 1992-1996, vol. 1: despiece (32-8, 33A-7 a 33A-12, 34-7 a 34-18), corte de la mangueta (26-9), discos y
pistones (35-2), caída y avance (33A-3). De la carrocería: torres, espárragos y pernos de los bastidores. Coilovers: BC Racing BR
B-14-BR (Z11A, 91-99, tracción delantera), copiados de las fotos del kit en urotuning.com, sin logotipos: colores, placas, bases y
muelles, que llevan escrito 62.180.012 y 62.180.008; hilo y espiras salen de su dureza. No encontré más cotas publicadas: el resto
está medido a ojo en esas fotos. Lo demás (brazos, bujes, pinzas, barras, alturas) es estimado sobre las láminas, que no llevan cotas.

    ~/.venv3d/bin/python suspension_3000gt.py SALIDA [muestras] [vista ...]     # vistas: VISTAS; para 3D Builds, `recorrido_3000gt.py`
"""
import math
import re
import sys
from functools import lru_cache
from pathlib import Path

import bpy  # antes que bmesh y mathutils
import bmesh
import build123d as cad
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

AQUI = Path(__file__).resolve().parent
sys.path[:0] = [str(AQUI.parent / "scripts"), str(AQUI)]
import estudio3d as e
import normalizadas as norma

ATRAS = " (eje trasero)"
PIEZAS = {}      # nombre -> [material, conjunto, [(vértices, caras), ...]]
A = np.array

# ---------- puntos de la suspensión, lado derecho ----------
HUB = A([-322., 826, 180])          # centro de la rueda delantera en la cara de apoyo de la llanta; con el trasero, 2470 mm de batalla (publicada)
TORRE = A([-300., 583.5, 676])      # punto 4 del chasis
PERNO = [A([-326.5, 667, 333]), A([-328.5, 676, 262])]   # mangueta con montante: 159 y 150 mm hacia dentro (corte 26-9)
ROTULA = A([-338., 721, 72])        # centro de la bola; 105 mm hacia dentro
PIV1, PIV2 = A([-330., 398, 92]), A([-10., 436, 66])     # bujes del brazo inferior
TORRETA = (-318, 508)              # soporte del perno medio del larguero en `chasis_3000gt.py`
DIR = A([-205., 703, 106])          # bola de la dirección, a la altura en que la convergencia casi no cambia al subir la rueda (`recorrido_3000gt.py`)
HUBT = A([2148., 836, 180])
TORRET = A([2135., 520, 639])       # punto 9
OJO = A([2120., 638, 200])          # perno inferior del coilover trasero
TIRADO = A([1590., 587, 50])        # buje del brazo tirado, bajo el punto 6
SUP_IN, SUP_EX = A([2140., 325, 258]), A([2150., 724, 262])
INF_IN, INF_EX = A([2212., 235, 116]), A([2208., 705, 110])
ASI_IN, ASI_EX = A([2070., 300, 108]), A([2084., 690, 104])     # con el de dentro a 108 el buje tirado cede 2,5 mm en todo el recorrido; a 126, 16
BIELETA = A([1890., 566, 104])      # bieleta de la estabilizadora trasera en el brazo tirado: 126 mm de palanca, que con 30 no podría seguir a la rueda

# Muelles: k = G d⁴ / (8 D³ n). Carga por rueda supuesta: 1460 kg, 62 % delante, menos la masa no suspendida
G_ACERO = 79000.


def muelle_de(dureza, libre, hilo, dentro, carga):
    """Espiras activas para esa dureza (kg/mm) y largo con el coche en el suelo."""
    k = dureza * 9.81
    return G_ACERO * hilo ** 4 / (8 * (dentro + hilo) ** 3 * k), libre - carga / k


# ---------- mallas ----------
def unir(*mallas):
    V, C, n = [], [], 0
    for v, caras in mallas:
        V.append(v)
        C += [c + n for c in caras]
        n += len(v)
    return np.concatenate(V), C


def girada(perfil, pasos=72):
    """Revoluciona [(radio, z), ...] alrededor de Z; el perfil sube por fuera. Los extremos que no llegan al eje se cierran entre sí."""
    q = np.asarray(perfil, float)
    if q[0, 0] > 1e-6 or q[-1, 0] > 1e-6:
        q = np.r_[q, q[:1]]
    a = np.linspace(0, 2 * np.pi, pasos, endpoint=False)
    V = np.stack([np.outer(np.cos(a), q[:, 0]), np.outer(np.sin(a), q[:, 0]), np.tile(q[:, 1], (pasos, 1))], 2).reshape(-1, 3)
    i, j = np.meshgrid(np.arange(pasos), np.arange(len(q) - 1), indexing="ij")
    k, m = (i + 1) % pasos, len(q)
    return V, [np.stack([i * m + j, k * m + j, k * m + j + 1, i * m + j + 1], 2).reshape(-1, 4)]


def aro(r, R, z0, z1, c=.6, pasos=72):
    """Casquillo o arandela con cantos matados."""
    c = min(c, (z1 - z0) * .3, (R - r) * .3)
    return girada([(r + c, z0), (R - c, z0), (R, z0 + c), (R, z1 - c), (R - c, z1), (r + c, z1), (r, z1 - c), (r, z0 + c)], pasos)


def eje(R, z0, z1, c=.8, pasos=48):
    return girada([(0, z0), (R - c, z0), (R, z0 + c), (R, z1 - c), (R - c, z1), (0, z1)], pasos)


def rosca(d, paso, z0, z1, pasos=60, dentro=0):
    """Vástago (o tubo, con `dentro`) con filete de verdad, a derechas, y puntas achaflanadas."""
    n = max(4, int((z1 - z0) / paso * 10))
    z, a = np.linspace(z0, z1, n), np.linspace(0, 2 * np.pi, pasos, endpoint=False)
    f = (z[None] / paso - a[:, None] / (2 * np.pi)) % 1
    h = .6134 * paso
    r = d / 2 - h * np.clip(1.15 - 2.6 * np.abs(f - .5), 0, 1)
    r = np.minimum(r, d / 2 - h + np.minimum(z - z0, z1 - z)[None] + .05)
    V = np.stack([r * np.cos(a)[:, None], r * np.sin(a)[:, None], np.tile(z, (pasos, 1))], 2).reshape(-1, 3)
    i, j = np.meshgrid(np.arange(pasos), np.arange(n - 1), indexing="ij")
    k = (i + 1) % pasos
    C = [np.stack([i * n + j, k * n + j, k * n + j + 1, i * n + j + 1], 2).reshape(-1, 4)]
    i = np.arange(pasos)
    k = (i + 1) % pasos
    for zt, col, s in ((z0, 0, 1), (z1, n - 1, -1)):
        b = len(V)
        V = np.r_[V, np.c_[dentro * np.cos(a), dentro * np.sin(a), np.full(pasos, zt)]] if dentro else np.r_[V, [[0, 0, zt]]]
        q = np.stack([i * n + col, b + i, b + k, k * n + col], 1) if dentro else np.stack([i * n + col, np.full(pasos, b), k * n + col], 1)
        C.append(q[:, ::s])
    if dentro:
        b = pasos * n
        C.append(np.stack([b + i, b + pasos + i, b + pasos + k, b + k], 1))
    return V, C


def barrido(puntos, r, pasos=16, suave=True, lados=None):
    """Tubo de radio r (número o lista) por una línea; con `suave`, curva de Catmull-Rom por los puntos."""
    P = np.asarray(puntos, float)
    r = np.broadcast_to(np.asarray(r, float), len(P))
    if suave:
        P, r = curva(P, r)
    T = np.gradient(P, axis=0)
    T /= np.linalg.norm(T, axis=1)[:, None]
    u = np.cross(T[0], [0, 0, 1.] if abs(T[0][2]) < .9 else [1., 0, 0])
    N = []
    for t in T:                      # marco sin torsión
        u = u - t * (u @ t)
        u /= np.linalg.norm(u)
        N.append(u)
    N = np.array(N)
    B = np.cross(T, N)
    a = np.linspace(0, 2 * np.pi, pasos, endpoint=False)
    V = (P[:, None] + r[:, None, None] * (np.cos(a)[None, :, None] * N[:, None] + np.sin(a)[None, :, None] * B[:, None])).reshape(-1, 3)
    i, j = np.meshgrid(np.arange(len(P) - 1), np.arange(pasos), indexing="ij")
    k = (j + 1) % pasos
    b, j0 = len(V), np.arange(pasos)
    V = np.r_[V, [P[0]], [P[-1]]]
    u = (len(P) - 1) * pasos
    return V, [np.stack([i * pasos + j, i * pasos + k, (i + 1) * pasos + k, (i + 1) * pasos + j], 2).reshape(-1, 4),
               np.stack([np.full(pasos, b), (j0 + 1) % pasos, j0], 1), np.stack([np.full(pasos, b + 1), u + j0, u + (j0 + 1) % pasos], 1)]


def espiral(dentro, hilo, largo, activas, muertas=.8):
    """(vuelta, puntos) del centro del hilo de `muelle`."""
    vueltas = activas + 2 * muertas
    t = np.linspace(0, vueltas, int(vueltas * 60))
    sube = (largo - hilo * (2 * muertas + .6)) / activas      # avance de las espiras activas
    p = hilo + (sube - hilo) * np.clip(np.minimum(t - muertas + .25, vueltas - muertas + .25 - t) / .5, 0, 1)
    z = np.r_[0, np.cumsum((p[1:] + p[:-1]) / 2 * np.diff(t))]
    z = z / z[-1] * (largo - .6 * hilo) + .3 * hilo
    R = (dentro + hilo) / 2
    return t, np.c_[R * np.cos(2 * np.pi * t), R * np.sin(2 * np.pi * t), z]


def muelle(dentro, hilo, largo, activas, muertas=.8, funda=None):
    """Muelle de compresión de extremos cerrados y rectificados, de z = 0 a `largo`. Con `funda` = (vuelta, vuelta), el tubo de goma
    que lo cubre entre esas dos."""
    t, P = espiral(dentro, hilo, largo, activas, muertas)
    if funda:
        return barrido(P[(t > funda[0]) & (t < funda[1])], hilo / 2 + 2.6, 20, suave=False)
    V, C = barrido(P, hilo / 2, 20, suave=False)
    V[:, 2] = np.clip(V[:, 2], 0, largo)
    return V, C


def de_cad(s, tol=.03):
    v, t = s.tessellate(tol, .12)
    return np.array([(p.X, p.Y, p.Z) for p in v]), [np.array(t)]


@lru_cache(None)
def hexagonal(m, alto=None):
    c, a = norma.METRICA[m][1:3]
    return de_cad(norma._hexagono(c, alto or a))


def mover(malla, o, z=(0, 0, 1), x=None):
    """Pone una malla local con su eje Z según `z` y su origen en `o`."""
    z = np.asarray(z, float) / np.linalg.norm(z)
    x = np.asarray(x if x is not None else ((1, 0, 0) if abs(z[0]) < .9 else (0, 1, 0)), float)
    x = x - z * (x @ z)
    x /= np.linalg.norm(x)
    return malla[0] @ np.array([x, np.cross(z, x), z]) + o, malla[1]


def perno(m, largo, roscado=None, brida=True, allen=False):
    """Tornillo: apoyo de la cabeza en z = 0 y caña hacia -z, con su rosca."""
    d, paso = float(m[1:]), norma.METRICA[m][0]
    roscado = min(roscado or 2.2 * d, largo - 1)
    if allen:
        cabeza = de_cad(norma.tornillo(m, 2 * paso + .1, "allen"))
    else:
        cabeza = mover(hexagonal(m), (0, 0, 1.6 if brida else 0))
    partes = [cabeza, eje(d / 2 - .1, -(largo - roscado) - .5, .5, .1), rosca(d, paso, -largo, -(largo - roscado))]
    if brida:
        partes.append(aro(d * .3, d * .98, 0, 1.8, .5))
    return unir(*partes)


def tuerca(m, brida=True, freno=False):
    d, a = float(m[1:]), norma.METRICA[m][3]
    p = [de_cad(norma.tuerca(m))]
    if brida:
        p.append(aro(d * .52, d * .98, 0, 1.8, .5))
    if freno:
        p.append(girada([(d * .5, a - .5), (d * .72, a - .5), (d * .72, a + 1.6), (d * .64, a + 2.6), (d * .5, a + 2.6)]))
    return unir(*p)


# ---------- piezas fundidas y estampadas: campo de distancias convertido en malla ----------
def largo3(x, y, z):
    return np.sqrt(x * x + y * y + z * z)


def cap(p, a, b, r, r2=None, h=(0, 0, 0)):
    """Barra de punta redonda de a a b; `h` estira la sección a cada lado en x, y, z (una barra de sección rectangular)."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    d = b - a
    t = np.clip(sum((p[i] - a[i]) * d[i] for i in range(3)) / max(d @ d, 1e-9), 0, 1)
    q = [p[i] - a[i] - t * d[i] for i in range(3)]
    q = [v - np.clip(v, -k, k) if k else v for v, k in zip(q, h)]
    return largo3(*q) - (r if r2 is None else r + (r2 - r) * t)


def curva(P, r, cada=5.):
    """Curva de Catmull-Rom por los puntos P, con el radio repartido: (n, 3) y (n,)."""
    P = np.asarray(P, float)
    r = np.broadcast_to(np.asarray(r, float), len(P))
    Q = np.r_[[2 * P[0] - P[1]], P, [2 * P[-1] - P[-2]]]
    L = []
    for i in range(len(P) - 1):
        n = max(3, int(np.linalg.norm(P[i + 1] - P[i]) / cada))
        t = np.linspace(0, 1, n, endpoint=i == len(P) - 2)[:, None]
        a, b, c, d = Q[i:i + 4]
        L.append(np.c_[.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t ** 2 + (3 * b - a - 3 * c + d) * t ** 3), r[i] + (r[i + 1] - r[i]) * t])
    L = np.concatenate(L)
    return L[:, :3], L[:, 3]


def cadena(p, puntos, r, h=(0, 0, 0)):
    """Barra curva y lisa por los puntos. Empalmar tramos con `U(k=)` la abultaría en cada punto."""
    P, r = curva(puntos, r, 32)
    return U(*[cap(p, a, b, r[i], r[i + 1], h) for i, (a, b) in enumerate(zip(P[:-1], P[1:]))])


def larguero(p, puntos, medio_y, medio_z, c):
    """Viga de sección rectangular (medio ancho, medio alto, canto) que avanza en x siguiendo los puntos."""
    P, w = curva(puntos, medio_y, 4)
    yc, zc = np.interp(p[0], P[:, 0], P[:, 1]), np.interp(p[0], P[:, 0], P[:, 2])
    s = np.gradient(P, axis=0)
    ky, kz = (np.interp(p[0], P[:, 0], np.convolve(np.pad(1 / np.hypot(1, s[:, i] / s[:, 0]), 6, "edge"), np.ones(13) / 13, "valid")) for i in (1, 2))
    a, b = np.abs(p[1] - yc) * ky - np.interp(p[0], P[:, 0], w) + c, np.abs(p[2] - zc) * kz - medio_z + c
    d = np.hypot(np.maximum(a, 0), np.maximum(b, 0)) + np.minimum(np.maximum(a, b), 0) - c
    return np.maximum(d, np.maximum(P[0, 0] - p[0], p[0] - P[-1, 0]))


def cil(p, a, b, r, c=1.5):
    """Cilindro de a a b con cantos redondeados c."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    l = np.linalg.norm(b - a)
    n, m = (b - a) / l, (a + b) / 2
    s = sum((p[i] - m[i]) * n[i] for i in range(3))
    q = np.sqrt(np.maximum(sum((p[i] - m[i]) ** 2 for i in range(3)) - s * s, 0)) - r + c
    w = np.abs(s) - l / 2 + c
    return np.hypot(np.maximum(q, 0), np.maximum(w, 0)) + np.minimum(np.maximum(q, w), 0) - c


def caja(p, lo, hi, c=2):
    q = [np.abs(p[i] - (lo[i] + hi[i]) / 2) - (hi[i] - lo[i]) / 2 + c for i in range(3)]
    return largo3(*[np.maximum(v, 0) for v in q]) + np.minimum(np.maximum(np.maximum(q[0], q[1]), q[2]), 0) - c


def U(*d, k=0):
    """Unión; con k, empalme de radio parecido a k, como el de una pieza fundida."""
    r = d[0]
    for b in d[1:]:
        if k:
            h = np.maximum(k - np.abs(r - b), 0) / k
            r = np.minimum(r, b) - h * h * k / 4
        else:
            r = np.minimum(r, b)
    return r


def menos(d, *cortes, k=0):
    return -U(-d, *cortes, k=k) if k else np.maximum(d, -U(*cortes))


def fundido(f, lo, hi, paso=1.5, intentos=10):
    """Malla de la superficie f = 0 (redes de superficie: un vértice por celda cortada, en la media de sus cruces).
    Si la pieza se sale de la caja lo..hi, la agranda por ese lado."""
    ejes = [np.arange(a, b + paso, paso, dtype=np.float32) for a, b in zip(lo, hi)]
    n = [len(q) for q in ejes]
    F = np.broadcast_to(f(np.ix_(*ejes)), n).astype(np.float32)
    S = F < 0
    toca = [[S.take(j, i).any() for i in range(3)] for j in (0, -1)]
    if np.any(toca):
        if not intentos:
            raise ValueError("la pieza no acaba: quedaría abierta")
        return fundido(f, A(lo) - 12. * A(toca[0]), A(hi) + 12. * A(toca[1]), paso, intentos - 1)
    esq = [(i, j, k) for i in (0, 1) for j in (0, 1) for k in (0, 1)]
    corte = lambda M, c: M[c[0]:n[0] - 1 + c[0], c[1]:n[1] - 1 + c[1], c[2]:n[2] - 1 + c[2]]
    cuenta = sum(corte(S, c).astype(np.int8) for c in esq)
    I = np.argwhere((cuenta > 0) & (cuenta < 8))
    val = np.stack([F[I[:, 0] + c[0], I[:, 1] + c[1], I[:, 2] + c[2]] for c in esq], 1)
    suma, veces = np.zeros((len(I), 3)), np.zeros(len(I))
    for a in range(8):
        for eje_ in range(3):
            b = a | (4 >> eje_)
            if b == a:
                continue
            m = (val[:, a] < 0) != (val[:, b] < 0)
            t = val[m, a] / (val[m, a] - val[m, b])
            q = np.tile(np.array(esq[a], float), (m.sum(), 1))
            q[:, eje_] += t
            suma[m] += q
            veces[m] += 1
    V = (I + suma / veces[:, None]) * paso + [q[0] for q in ejes]
    num = np.full([k - 1 for k in n], -1, np.int32)
    num[tuple(I.T)] = np.arange(len(I))
    C = []
    for eje_ in range(3):
        u, v = (eje_ + 1) % 3, (eje_ + 2) % 3
        s0 = S[tuple(slice(0, -1) if i == eje_ else slice(None) for i in range(3))]
        s1 = S[tuple(slice(1, None) if i == eje_ else slice(None) for i in range(3))]
        E_ = np.argwhere(s0 != s1)
        q = []
        for du, dv in ((1, 1), (0, 1), (0, 0), (1, 0)):
            c = E_.copy()
            c[:, u] -= du
            c[:, v] -= dv
            q.append(num[tuple(c.T)])
        q = np.stack(q, 1)
        inv = ~s0[tuple(E_.T)]
        q[inv] = q[inv][:, ::-1]
        C.append(q)
    return V, [np.concatenate(C)]


# ---------- registro ----------
def registra(n, mat, conjunto, mallas):
    """Bujes, rótulas y latiguillos se llaman igual en los dos ejes: los de atrás, que llegan después, van aparte."""
    if n in PIEZAS and PIEZAS[n][1].split()[-1] != conjunto.split()[-1]:
        n += ATRAS
    PIEZAS.setdefault(n, [mat, conjunto, []])[2].extend(mallas)


def pon(nombre, malla, mat, conjunto, o=None, z=(0, 0, 1), x=None, lados=(1, -1)):
    """Añade al modelo. Con `o`, la malla es local y en el lado izquierdo se coloca con el marco reflejado (las roscas siguen a derechas);
    sin `o`, está en su sitio y se refleja la malla."""
    for s in lados:
        n = nombre + ("" if len(lados) == 1 else " der." if s > 0 else " izq.")
        espejo = A([1, s, 1.])
        if o is not None:
            m = mover(malla, A(o) * espejo, A(z) * espejo, None if x is None else A(x) * espejo)
        elif s > 0:
            m = malla
        else:
            m = malla[0] * espejo, [c[:, ::-1] for c in malla[1]]
        registra(n, mat, conjunto, [m])


def buje(nombre, conjunto, o, z, R, r, largo, camisa=True, hueco=0):
    """Buje de goma: camisa de acero, goma abombada con sus labios y casquillo central."""
    h = largo / 2
    if camisa:
        pon("Camisas de los bujes", aro(R - 2.2, R, -h + 2, h - 2, .5), "negro", conjunto, o, z)
    pon("Bujes de goma", girada([(r + 3, -h - 1), (r + 7, -h - 1.5), ((R + r) / 2 + 2, -h + 5), (R - 5, -h + 4), (R - 2.4, -h + .5), (R - 2.3, h - .5), (R - 5, h - 4),
                                 ((R + r) / 2 + 2, h - 5), (r + 7, h + 1.5), (r + 3, h + 1)]), "goma", conjunto, o, z)
    pon("Casquillos de los bujes", aro(r, r + 3.4, -h - 4, h + 4, .6), "zinc", conjunto, o, z)


def guardapolvo(R, r, alto):
    """Fuelle corto de rótula, de z = 0 (boca ancha) a `alto`, con sus dos aros."""
    goma = girada([(R - 4, 0), (R - 1, 0), (R, 1.5), (R, 4), (R - 1.4, 5), (R + 1.2, alto * .38), (R - .5, alto * .55), ((R + r) / 2 + 1.5, alto * .74), (r + 3.2, alto * .86), (r + 2.2, alto * .9), (r + 3.6, alto * .95), (r + 3, alto),
                   (r, alto), (r, alto * .85), (R - 5, alto * .5)])
    return goma, girada([(R - 1.6 + .9 * math.cos(t), 4.6 + .9 * math.sin(t)) for t in np.linspace(0, 2 * np.pi, 9)[:-1]])


def rotula(conjunto, bola, hacia, R, r, alto, m, largo, apoyo, almenas=False):
    """Rótula: bola, espiga cónica con rosca, guardapolvo y tuerca. `apoyo`: dónde asienta la tuerca, a lo largo de `hacia`."""
    g, a = guardapolvo(R, r, alto)
    d = float(m[1:])
    pon("Guardapolvos de rótula", mover(g, (0, 0, 9)), "goma", conjunto, bola, hacia)
    pon("Tornillería de " + conjunto, mover(a, (0, 0, 9)), "acero", conjunto, bola, hacia)
    pon("Espigas de rótula", unir(girada([(0, -11), (5, -10), (9.5, -6), (11, 0), (9.5, 6), (r - .5, 10), (r - .2, alto + 9), (d / 2 + .3, apoyo - 1), (0, apoyo - 1)], 40), rosca(d, norma.METRICA[m][0], apoyo - 1.5, largo)), "acero", conjunto, bola, hacia)
    if almenas:   # tuerca con almenas y pasador de aletas
        t = cad.Pos(0, 0, 3) * norma._hexagono(norma.METRICA[m][1], norma.METRICA[m][3]) + norma._hexagono(norma.METRICA[m][1], 4) + cad.Pos(0, 0, norma.METRICA[m][3] + 4) * cad.Cylinder(d * .72, 6)
        t -= cad.Cylinder(d / 2, 90)
        for q in (0, 60, 120):
            t -= cad.Rot(0, 0, q) * cad.Pos(0, 0, norma.METRICA[m][3] + 6) * cad.Box(60, 3, 6)
        pon("Tornillería de " + conjunto, de_cad(t), "zinc", conjunto, bola + A(hacia) * apoyo, hacia)
        z = apoyo + norma.METRICA[m][3] + 5
        pon("Tornillería de " + conjunto, unir(*[barrido([(-d * .95, .5 * s, z), (0, .5 * s, z), (d * .8, .6 * s, z), (d * 1.0, 3 * s, z + 2 * s), (d * .85, 7 * s, z + 5 * s)], .9, 8) for s in (1, -1)]), "acero", conjunto, bola, hacia)
    else:
        pon("Tornillería de " + conjunto, tuerca(m, freno=True), "zinc", conjunto, bola + A(hacia) * apoyo, hacia)


def atornilla(conjunto, m, cabeza, hacia, largo, tuerca_en=None, **k):
    """Tornillo con la cabeza apoyada en `cabeza`, que entra según `hacia`; con `tuerca_en`, tuerca y arandela a esa distancia."""
    h = A(hacia, float) / np.linalg.norm(hacia)
    pon("Tornillería de " + conjunto, perno(m, largo, **k), "zinc", conjunto, cabeza, -h)
    if tuerca_en:
        g = norma.METRICA[m][6]
        pon("Tornillería de " + conjunto, unir(de_cad(norma.arandela(m)), mover(tuerca(m, False, True), (0, 0, g))), "zinc", conjunto, A(cabeza) + h * tuerca_en, h)


# ---------- coilovers ----------
@lru_cache(None)
def collarin(R, r, alto, muescas=12, ancho=9, hondo=3.5):
    """Tuerca de ajuste: cilindro con muescas para la llave de gancho, cantos matados y prisionero."""
    s = cad.Pos(0, 0, alto / 2) * (cad.Cylinder(R, alto) - cad.Cylinder(r, 2 * alto))
    s = cad.chamfer([a for a in s.edges().filter_by(cad.GeomType.CIRCLE) if abs(a.radius - R) < 1e-3], 1.2)
    for i in range(muescas):
        s -= cad.Rot(0, 0, 360 * i / muescas) * cad.Pos(R, 0, alto / 2) * cad.Box(2 * hondo, ancho, 2 * alto)
    s -= cad.Rot(0, 0, 180 / muescas) * cad.Pos(R, 0, alto / 2) * cad.Rot(0, 90, 0) * cad.Cylinder(1.6, 12)
    return de_cad(s)


def pomo():
    """Mando de la dureza hidráulica: botón con moleteado en rombos y su marca."""
    s = cad.Pos(0, 0, 6.5) * cad.Cylinder(10.5, 13)
    s = cad.chamfer(s.edges().filter_by(cad.GeomType.CIRCLE), .8)
    for i in range(30):
        for g in (28, -28):
            s -= cad.Rot(0, 0, 12 * i) * cad.Pos(10.7, 0, 6.5) * cad.Rot(g, 0, 0) * cad.Rot(0, 0, 45) * cad.Box(.9, .9, 11)
    s -= cad.Pos(0, 4, 12.8) * cad.Box(1.2, 7, 1)
    return de_cad(s)


def coilover(nom, conjunto, alto, u, radial, s_asiento, dureza, libre, hilo, carga, s_cuerpo, s_fin, tapa, s_base, r_base, delante):
    """Lo común a los dos: vástago, rótula central, asientos, muelle, collarines y cuerpo roscado. s crece hacia abajo por el eje `u`."""
    en = lambda s: alto + u * s
    p = lambda n, m, mat, s: pon(f"{nom}: {n}", m, mat, conjunto, en(s), -u, radial)   # local: z hacia arriba, origen en s
    activas, largo = muelle_de(dureza, libre, hilo, 62, carga)
    s_bajo = s_asiento + largo
    # cabeza: rótula esférica, separadores, tuerca y mando
    if delante:
        p("rótula superior", girada([(7, -8.5), (9, -8.5), (11.8, -5), (12.9, 0), (11.8, 5), (9, 8.5), (7, 8.5)]), "cromo", tapa)
    else:       # detrás, buje de goma con su casquillo y arandela
        p("buje superior", girada([(11.1, -14), (16, -14), (18.8, -11), (18.8, 10), (16.5, 12.8), (11.1, 12.8)]), "goma", tapa)
        p("casquillo superior", aro(7, 11, -8, 8), "zinc", tapa)
        p("arandela superior", aro(11.1, 19.5, 13, 14.8, .5), "bicromatado", tapa)
    p("separadores", unir(aro(7, 11, 8, 15), aro(7, 11, -(s_asiento - 19 - tapa), -8)), "aluminio", tapa)
    p("vástago", unir(rosca(14, 1.5, -2, 31 - tapa + 10, dentro=4.5), girada([(4.5, -s_cuerpo - 30), (10.8, -s_cuerpo - 30), (11, -s_cuerpo - 29), (11, -s_asiento - 6), (10.2, -s_asiento - 5), (6.9, -s_asiento - 5), (6.9, -1), (4.5, -1)])), "cromo", 0)
    p("tuerca del vástago", mover(tuerca("M14", False, True), (0, 0, 15)), "zinc", tapa)
    p("mando de dureza", mover(pomo(), (0, 0, 42)), "negro_anodizado", tapa)
    p("casquillo del mando", unir(mover(hexagonal("M8", 8), (0, 0, 33.8)), eje(5, 30, 34, .4)), "champan", tapa)
    # asiento de arriba, con su rodamiento axial y la guía por dentro del muelle
    p("asiento superior", girada([(7.2, 10), (13, 10), (15, 8), (22, 5), (43, 2), (44.5, .8), (44.5, -3.5), (43.8, -4.2), (31, -4.2), (30.6, -4.6), (30.6, -13), (29.4, -14.5), (25, -14.5), (25, -5), (7.2, -5)], 96), "champan", s_asiento - 4.2)
    p("rodamiento axial", unir(aro(12, 24, 9.4, 10.8, .3), aro(12, 24, 12.6, 14, .3), *[mover(girada([(0, -1), (.7, -.7), (1, 0), (.7, .7), (0, 1)], 10), (18 * math.cos(q), 18 * math.sin(q), 11.7)) for q in np.linspace(0, 2 * np.pi, 25)[:-1]]), "acero", s_asiento - 4.2)
    p("muelle", muelle(62, hilo, largo, activas), "muelle", s_bajo)
    if delante:       # las dos fundas de goma que lleva cerca de cada extremo
        v = activas + 1.6
        p("fundas del muelle", unir(*[muelle(62, hilo, largo, activas, funda=q) for q in ((1.15, 1.95), (v - 1.95, v - 1.15))]), "goma", s_bajo)
    # tope elástico y fuelle, por dentro del muelle
    p("tope de goma", girada([(11.2, 0), (15, 0), (16.5, 3), (16.5, 9), (14, 12), (17.5, 15), (17.5, 22), (14.5, 25), (18.5, 28), (18.5, 37), (17, 40), (11.2, 40)]), "uretano", s_asiento + 52)
    n = 9
    z0, z1 = -(s_cuerpo - 1), -(s_asiento + 7)
    ext = [(24.2 + (3.6 if i % 2 else 0), z0 + (z1 - z0) * i / (2 * n)) for i in range(2 * n + 1)]
    p("fuelle", girada(ext + [(r - 1.4, z) for r, z in ext[::-1]]), "goma", 0)
    # cuerpo roscado M50x2 con su tapón
    p("cuerpo roscado", rosca(50, 2, -s_fin, -s_cuerpo, 96, dentro=22), "negro_anodizado", 0)
    p("tapón del cuerpo", unir(girada([(11.2, 4), (15, 4), (17, 2), (22.6, 1.5), (23.4, .5), (23.4, -5), (11.2, -5)]), girada([(11.1, 5.4), (13, 5.2), (14, 3.5), (11.1, 3.5)])), "negro", s_cuerpo)
    # asiento de abajo (plato y tuerca) y contratuerca
    p("asiento inferior", girada([(25.1, 7.5), (30.4, 7.5), (30.6, 7), (30.6, .4), (31, 0), (43.8, 0), (44.5, -.8), (44.5, -5), (43.5, -6), (25.1, -6)], 96), "champan", s_bajo)
    p("collarín de ajuste", collarin(42, 25.1, 13), "champan", s_bajo + 6.2 + 13)
    p("contratuerca", collarin(40, 25.1, 10), "champan", s_bajo + 6.2 + 13 + 1.2 + 10)
    p("contratuerca de la base", collarin(r_base, 25.1, 10), "champan", s_base)
    return largo, activas


def placa_delantera():
    """Placa de caída: base bajo la torre con tres espárragos y carro deslizante con rótula, a través del agujero de 126 mm."""
    c, T = "coilover delantero", TORRE
    a3 = math.atan2(552.5 - 583.5, -385 + 300)      # punto 3 del chasis: uno de los tres espárragos
    esp = [T[:2] + 90.5 * A([math.cos(a3 + k), math.sin(a3 + k)]) for k in np.radians([0, 120, 240])]
    lados = [(A(esp[i]), A(esp[(i + 1) % 3])) for i in range(3)]
    def base(p):        # triángulo de puntas redondas, con el hueco alargado de la caída y dos ranuras por lado
        q = [p[0], p[1], 0 * p[2]]
        borde = U(*[cap(q, (*a, 0), (*b, 0), 0) for a, b in lados])
        dentro = np.maximum.reduce(np.broadcast_arrays(*[((p[0] - a[0]) * (b - a)[1] - (p[1] - a[1]) * (b - a)[0]) for a, b in lados])) < 0
        d = np.maximum(np.where(dentro, -borde, borde) - 15, np.abs(p[2] - 668.4) - 5)
        m = (lados[1][0] + lados[1][1]) / 2 - T[:2]
        muesca = T[:2] + m * (1 + 23 / np.linalg.norm(m))
        x, y = p[0] - T[0], p[1] - T[1]
        ran = [cap((x, y, 0 * p[2]), (i * 36, j * 15 - 8, 0), (i * 36, j * 15 + 8, 0), 4.4) for i in (1, -1) for j in (1, -1)]
        return menos(d, cap(q, (T[0], T[1] - 13, 0), (T[0], T[1] + 13, 0), 25), np.hypot(p[0] - muesca[0], p[1] - muesca[1]) - 12, *ran)
    pon("Coilover delantero: placa base", fundido(base, (T[0] - 112, T[1] - 112, 660), (T[0] + 112, T[1] + 112, 677), 1.), "champan", c)
    def carro(p):       # va por debajo de la placa; su cubo asoma por el hueco
        x, y, z = p[0] - T[0], p[1] - T[1], p[2]
        q2 = [np.abs(x) - 34, np.abs(y) - 20]
        d2 = np.hypot(np.maximum(q2[0], 0), np.maximum(q2[1], 0)) + np.minimum(np.maximum(*q2), 0) - 11
        d = U(np.maximum(d2, np.abs(z - 659.2) - 4), cil(p, (T[0], T[1], 653), (T[0], T[1], 679), 21.5, 1), k=2)
        return menos(d, cil(p, (T[0], T[1], 640), (T[0], T[1], 700), 13, .1))
    pon("Coilover delantero: carro de caída", fundido(carro, (T[0] - 50, T[1] - 36, 650), (T[0] + 50, T[1] + 36, 682), .8), "negro_anodizado", c)
    for i in (1, -1):
        for j in (1, -1):
            pon("Tornillería de " + c, unir(perno("M8", 19, brida=False, allen=True), aro(4.2, 8, -1.6, 0, .3)), "acero", c, (T[0] + i * 36, T[1] + j * 15, 675.1))
    for a, b in esp:   # la chapa de la torre queda entre la base y la tuerca
        pon("Coilover delantero: espárragos", unir(rosca(10, 1.25, -9, 32), girada([(0, -12), (8, -12), (10.5, -10.6), (10.5, -6.7), (0, -6.7)])), "bicromatado", c, (a, b, 670))
        pon("Coilover delantero: espárragos", tuerca("M10"), "bicromatado", c, (a, b, 677.6))
    pon("Coilover delantero: anillo de retención", girada([(12.2, 0), (15.5, 0), (15.5, 1.4), (12.2, 1.4)]), "acero", c, (T[0], T[1], 679))


def eje_delantero():
    m = (PERNO[0] + PERNO[1]) / 2 - (0, 51, 0)      # el tubo queda 51 mm hacia dentro de los pernos
    u = (m - TORRE) / np.linalg.norm(m - TORRE)
    return u


def coilover_delantero():
    c, u = "coilover delantero", eje_delantero()
    x = A([0, 1., 0]) - u * u[1]
    x /= np.linalg.norm(x)              # local x: hacia la rueda
    placa_delantera()
    coilover("Coilover delantero", c, TORRE, u, x, 44, 12, 180, 12, 4020, 150, 380, 8, 304, 34, True)
    # base roscada: tubo abierto por abajo, con hombro arriba, y dos orejas que abrazan la mangueta
    s = [(q - TORRE) @ u for q in PERNO]
    lado = np.cross(u, x)
    pl = [A([(q - TORRE) @ x, 0, -a]) for q, a in zip(PERNO, s)]
    s0, s1 = 304.5, s[1] + 26
    def base(p):
        tubo = U(cil(p, (0, 0, -s1), (0, 0, -s0 - 40), 34, 1.2), cil(p, (0, 0, -s0 - 70), (0, 0, -s0 - 9), 34, 6), cil(p, (0, 0, -s0 - 30), (0, 0, -s0), 30, 1.5), k=8)
        d2 = U(cap((p[0], 0 * p[1], p[2]), pl[0], pl[1], 19), cap((p[0], 0 * p[1], p[2]), (6, 0, pl[0][2] + 6), (6, 0, pl[1][2] - 4), 24), k=40)
        orejas = np.maximum(d2, np.abs(np.abs(p[1]) - 18.6) - 3)
        nervio = np.maximum(np.maximum(np.abs(p[2] - (pl[0][2] + pl[1][2]) / 2) - 3, np.abs(p[1]) - 18), np.abs(p[0] - 20) - 15)
        d = U(tubo, orejas, k=9)
        d = U(d, nervio, k=4)
        lengueta = menos(caja(p, (-56, -14, -s0 - 58), (-31, 14, -s0 - 36), 2), caja(p, (-53, -11, -s0 - 70), (-20, 11, -s0 - 39), 1))    # caja del latiguillo y el cable del ABS
        d = U(d, lengueta, k=3)
        return menos(d, cil(p, (0, 0, -s1 - 20), (0, 0, 0), 25.1, .1), cil(p, (0, 0, -s1 - 20), (0, 0, -384), 30, .1), *[cil(p, q - (0, 60, 0), q + (0, 60, 0), 7.2, .1) for q in pl], cil(p, (-44, 0, -s0 - 60), (-44, 0, -s0), 4.3, .1))
    pon("Coilover delantero: base con orejas", fundido(base, (-56, -36, -s1 - 4), (pl[0][0] + 24, 36, -s0 + 4), 1.1), "negro", c, TORRE, -u, x)
    for i, q in enumerate(PERNO):       # el de arriba es el excéntrico que regula la caída (33A-6)
        atornilla(c, "M14", q - lado * 21.8 * np.sign(lado[0]) , lado * np.sign(lado[0]), 66, 43.6)
        if i == 0:
            pon("Tornillería de " + c, girada([(0, 0), (15, 0), (15.5, .5), (15.5, 3), (15, 3.5), (0, 3.5)]), "zinc", c, q - lado * np.sign(lado[0]) * 25.3 + (0, 2, 0), lado * np.sign(lado[0]))
    return u, x


def coilover_trasero():
    c = "coilover trasero"
    T = TORRET
    u = (OJO - T) / np.linalg.norm(OJO - T)
    x = A([1., 0, 0]) - u * u[0]
    x /= np.linalg.norm(x)
    L = float(np.linalg.norm(OJO - T))
    esp = [T[:2] + 90 * A([math.cos(k), math.sin(k)]) for k in np.radians([45, 225])]
    def placa(p):
        d2 = U(np.hypot(p[0] - T[0], p[1] - T[1]) - 56, *[np.hypot(p[0] - a, p[1] - b) - 14.5 for a, b in esp], k=44)
        d = U(np.maximum(d2, np.abs(p[2] - 632.5) - 5), cil(p, (T[0], T[1], 626), (T[0], T[1], 652), 24, 1.5), k=5)
        return menos(d, cil(p, (T[0], T[1], 600), (T[0], T[1], 660), 19, .1))
    pon("Coilover trasero: placa superior", fundido(placa, (T[0] - 84, T[1] - 84, 622), (T[0] + 84, T[1] + 84, 655), 1.), "champan", c)
    for a, b in esp:
        pon("Coilover trasero: espárragos", unir(rosca(10, 1.25, -9, 36), girada([(0, -12.6), (8, -12.6), (10.5, -11.2), (10.5, -7.6), (0, -7.6)])), "bicromatado", c, (a, b, 635))
        pon("Coilover trasero: espárragos", tuerca("M10"), "bicromatado", c, (a, b, 655))
    coilover("Coilover trasero", c, T, u, x, 46, 8, 180, 11, 2770, 150, L - 62, 0, L - 190.6, 36, False)
    def base(p):
        bola = np.maximum(largo3(p[0], p[1], p[2] + L) - 29, np.abs(p[0]) - 17)
        d = U(cil(p, (0, 0, -L + 50), (0, 0, -L + 190), 34.5, 2.5), cil(p, (0, 0, -L), (0, 0, -L + 56), 17, 1), bola, k=3)
        purga = [cap(p, (0, 0, -L + 166), (40 * math.cos(k), 40 * math.sin(k), -L + 166), 4) for k in np.radians([30, 150, 270])]
        return menos(d, *purga, cil(p, (0, 0, -L + 60), (0, 0, 0), 25.1, .1), cil(p, (-40, 0, -L), (40, 0, -L), 18.2, .1))
    pon("Coilover trasero: base con ojo", fundido(base, (-38, -38, -L - 32), (38, 38, -L + 194), 1.1), "negro", c, T, -u, x)
    buje("", c, OJO, x, 18, 7.2, 36)
    atornilla(c, "M14", OJO - x * 29.6, x, 76, 59.2)


# ---------- frenos ----------
def disco(R, grueso, cubo_r, fondo):
    """Disco ventilado: dos pistas con 40 álabes y campana. Local: z = 0 en el plano medio, la campana sube hasta `fondo`."""
    pista = (grueso - 9) / 2
    s = cad.Pos(0, 0, 4.5 + pista / 2) * cad.Cylinder(R, pista) + cad.Pos(0, 0, -4.5 - pista / 2) * cad.Cylinder(R, pista)
    ri = cubo_r + 14
    s = s - cad.Cylinder(ri, 200)
    s = cad.chamfer([a for a in s.edges().filter_by(cad.GeomType.CIRCLE) if abs(a.radius - R) < 1e-3], .7)
    q = cad.Polyline((cubo_r - 7, -4), (cubo_r - 7, fondo - 7), (33.6, fondo - 7), (33.6, fondo), (cubo_r - 2.5, fondo), (cubo_r, fondo - 2.5), (cubo_r, 4.5 + pista), (ri + .5, 4.5 + pista), (ri + .5, 4.6), (cubo_r, 4.6), (cubo_r, -4), close=True)
    s += cad.revolve(cad.Plane.XZ * cad.make_face(q), cad.Axis.Z)
    for i in range(5):
        s -= cad.Rot(0, 0, 72 * i) * cad.Pos(57.15, 0, fondo) * cad.Cylinder(6.6, 40)
    for i in (36, 252):
        s -= cad.Rot(0, 0, i) * cad.Pos(57.15, 0, fondo) * cad.Cylinder(3.5, 40)   # agujeros roscados para sacarlo
    v, c = de_cad(s, .05)
    alabe = de_cad(cad.Pos((R + ri) / 2, 0, 0) * cad.Box(R - ri - 5, 5, 9.4))
    vs = [mover(alabe, (0, 0, 0), x=(math.cos(k), math.sin(k), 0)) for k in np.linspace(0, 2 * np.pi, 41)[:-1]]
    return unir((v, c), *vs)


def pinza(R, grueso, pistones, r_piston, ancho, um, cubo_r):
    """Pinza flotante en ejes u (radio, x), v (tangente, y), w (hacia fuera, z). Devuelve cuerpo, soporte, pastillas (ferodo y chapa)."""
    g = grueso / 2
    vs = [0] if pistones == 1 else [-ancho * .42, ancho * .42]
    dentro, fuera = -g - 50, g + 27
    def cuerpo(p):
        u, v, w = p
        rad = np.hypot(u, v)
        d = np.maximum(caja(p, (um - 21, -ancho, dentro + 6), (R + 30, ancho, fuera), 7), rad - (R + 17))
        d = U(d, *[cil(p, (um, a, dentro), (um, a, -g - 14), r_piston + 7, 4) for a in vs], k=8)
        d = U(d, *[cap(p, (um + 8, s * ancho * .7, -g - 30), (um + 10, s * (ancho + 20), -g - 30), 9) for s in (1, -1)], k=8)
        d = U(d, *[cil(p, (um + 10, s * (ancho + 20), -g - 41), (um + 10, s * (ancho + 20), -g - 19), 11, 2) for s in (1, -1)], k=5)
        hueco = np.maximum(np.abs(w) - (g + 14.5), np.maximum(rad - (R + 5), np.abs(v) - ancho * 1.3))
        dedos = [caja(p, (um - 60, a - ancho * .15, g + 5), (um + 13, a + ancho * .15, fuera + 20), 5) for a in ((-ancho * .42, ancho * .42) if pistones == 2 else (0,))]
        ventanas = [caja(p, (R + 3, a - ancho * .16, -g - 8), (R + 60, a + ancho * .16, g + 9), 4) for a in (-ancho * .55, 0, ancho * .55)]
        nervios = [caja(p, (R + 13.5, a - 2, dentro), (R + 40, a + 2, fuera + 9), 1.4) for a in (-ancho * .28, ancho * .28)]
        return menos(menos(d, hueco, *dedos, *ventanas, k=3), *nervios, *[cil(p, (um, a, -g - 32), (um, a, 0), r_piston + 1.5, .5) for a in vs],
                     *[cil(p, (um + 10, s * (ancho + 20), -200), (um + 10, s * (ancho + 20), 0), 5, .1) for s in (1, -1)])
    def soporte(p):
        u, v, w = p
        rad = np.hypot(u, v)
        d = U(*[caja(p, (um - 40, s * (ancho + 12) - 11, -g - 26), (R + 14, s * (ancho + 12) + 11, g + 24), 4) for s in (1, -1)])
        d = U(d, caja(p, (um - 41, -ancho - 22, -g - 26), (um - 28.5, ancho + 22, -g - 15), 3), caja(p, (um - 28, -ancho - 20, g + 15), (um - 22, ancho + 20, g + 24), 2), k=7)
        d = np.maximum(d, rad - (R + 15))
        campana = np.maximum(rad - cubo_r - 2, -g - 6 - w)
        orejas = [cil(p, (um - 34, s * (ancho + 14), -99), (um - 34, s * (ancho + 14), 0), 5.9, .1) for s in (1, -1)]
        return menos(d, np.maximum(np.abs(w) - (g + 3), rad - (R + 3.5)), campana, *orejas, k=1)
    lo, hi = (um - 42, -ancho - 36, dentro - 4), (R + 24, ancho + 36, fuera + 4)
    past = lambda w0, w1, r: lambda p: np.maximum(np.maximum(np.abs(np.hypot(p[0], p[1]) - um) - r, np.abs(p[1]) - ancho * .93), np.abs(p[2] - (w0 + w1) / 2) - abs(w1 - w0) / 2)
    ferodo = unir(*[fundido(lambda p, s=s: menos(past(s * (g + .4), s * (g + 9), 21)(p), np.maximum(np.abs(p[1]) - 1.5, np.abs(p[2]) - g - 5)), (um - 50, -ancho - 2, min(s * (g - 1), s * (g + 11))), (um + 24, ancho + 2, max(s * (g - 1), s * (g + 11))), 1.) for s in (1, -1)])
    chapa = unir(*[fundido(past(s * (g + 9), s * (g + 14), 23), (um - 50, -ancho - 2, min(s * (g + 7), s * (g + 16))), (um + 26, ancho + 2, max(s * (g + 7), s * (g + 16))), 1.) for s in (1, -1)])
    piston = unir(*[mover(aro(r_piston * .7, r_piston, -g - 34, -g - 14, 1), (um, a, 0)) for a in vs])
    return fundido(cuerpo, lo, hi, 1.1), fundido(soporte, lo, hi, 1.1), ferodo, chapa, piston, dentro


def freno(nom, cubo, R, grueso, cubo_r, um, plano, hacia, pistones, r_piston, ancho, tubo):
    """Disco, pinza y todo lo que lleva la pinza. `plano`: y del plano medio del disco; `hacia`: lado de la pinza (±1 en x)."""
    c = "freno " + nom
    o = A([cubo[0], plano, cubo[2]])
    pon(f"Disco {nom}", disco(R, grueso, cubo_r, cubo[1] - plano), "disco", c, o, (0, 1, 0), (0, 0, 1))
    cuerpo, soporte, ferodo, chapa, piston, dentro = pinza(R, grueso, pistones, r_piston, ancho, um, cubo_r)
    m = dict(o=o, z=(0, 1, 0), x=(hacia, 0, 0))
    pon(f"Pinza {nom}", cuerpo, "pinza", c, **m)
    pon(f"Soporte de la pinza {nom}", soporte, "hierro", c, **m)
    pon(f"Pastillas {nom}: ferodo", ferodo, "ferodo", c, **m)
    pon(f"Pastillas {nom}: chapa", chapa, "negro", c, **m)
    pon(f"Pistones {nom}", piston, "cromo", c, **m)
    g = grueso / 2
    en = lambda u, v, w: o + A([hacia * u, w, v])
    for s in (1, -1):       # pasadores guía con su fuelle
        q = (um + 10, s * (ancho + 20))
        atornilla(c, "M10", en(*q, -g - 41), (0, 1, 0), 40, brida=True)
        pon("Fuelles de los pasadores", girada([(5.5, 0), (9, 0), (9.4, 2), (7.6, 4), (9.2, 6), (7.4, 8), (9, 10), (7.2, 12), (7, 14), (5.5, 14)]), "goma", c, en(*q, -g - 19), (0, 1, 0))
        pon("Clips de las pastillas", unir(barrido([(um - 18, s * (ancho + .5), g + 14), (um + 6, s * (ancho + .8), g + 14), (R + 1, s * (ancho - 3), g + 12), (R + 6.5, s * (ancho - 8), 0), (R + 1, s * (ancho - 3), -g - 12), (um - 18, s * (ancho + .5), -g - 14)], 1.1, 8)), "acero", c, **m)
    # purgador con capuchón, y racor del latiguillo
    p = en(um + 22, ancho * .55, dentro + 16)
    d = A([hacia * .75, -.55, .4]) / np.linalg.norm([.75, .55, .4])
    pon("Purgadores", unir(mover(hexagonal("M8", 6), (0, 0, 2)), eje(3.4, -4, 16, .5)), "zinc", c, p, d)
    pon("Capuchones de purga", girada([(0, 20), (3.5, 19), (4.6, 16), (4.6, 9), (3.6, 8.5), (3.6, 15), (0, 16)]), "goma", c, p, d)
    r = en(um - 4, 0 if pistones == 2 else r_piston * .8, dentro)
    pon("Latiguillos: racores", unir(aro(5.2, 9.5, -1, 9), mover(hexagonal("M10", 7), (0, 0, 10)), aro(5, 8.5, -2.4, -1, .3), aro(5, 8.5, 9, 10.4, .3), eje(5, -8, 12, .3)), "zinc", c, r, (0, -1, 0))
    ini = r + (0, -5, 0)
    pon("Latiguillos", barrido([ini + (0, 0, 8), ini + (0, -3, 26), *tubo], 5.2, 16), "goma", c)
    pon("Latiguillos: racores", mover(eje(6.2, 0, 16, 1), ini + (0, 0, 8), (0, -.12, 1)), "zinc", c)


def cubo(nom, c, H, tapa, cola=-80):
    """Buje de la rueda con cinco espárragos M12x1.5 a 114,3 mm."""
    s = cad.revolve(cad.Plane.XZ * cad.make_face(cad.Polyline((13, cola), (24, cola), (24, -30), (36, -27), (48, -17), (67, -17), (69, -15), (69, -9), (68, -7.4), (34, -7.2), (33.4, 6), (31.5, 8), (25, 8), (24, 2), (13, 2), close=True)), cad.Axis.Z)
    for i in range(5):
        s -= cad.Rot(0, 0, 72 * i + 36) * cad.Pos(57.15, 0, -10) * cad.Cylinder(9, 60)     # rebajes entre espárragos
    pon(f"Buje de la rueda {nom}", de_cad(s), "acero", c, H, (0, 1, 0), (0, 0, 1))
    for i in range(5):
        a = math.radians(72 * i)
        pon(f"Espárragos de rueda {nom}", mover(unir(rosca(12, 1.5, 0, 33), eje(6.4, -17, 1, .2), eje(9.5, -20, -17, .6)), (57.15 * math.cos(a), 57.15 * math.sin(a), 0)), "zinc", c, H, (0, 1, 0), (0, 0, 1))
    if tapa:
        pon("Tapas del buje trasero", girada([(0, 27), (9, 26.5), (17, 24), (22, 19), (24, 12), (24.6, 4), (27.5, 3), (27.5, 1.5), (23, 1.5), (22, 12), (0, 24)]), "zinc", c, H + (0, 6, 0), (0, 1, 0))
    else:
        pon("Tuercas del palier", unir(aro(12.6, 24, 2.2, 7), mover(hexagonal("M24", 20), (0, 0, 7)), girada([(12, 26), (21, 26), (21, 30), (12, 30)])), "zinc", c, H, (0, 1, 0))
        pon("Puntas del palier", unir(rosca(24, 1.5, 0, 36), eje(12.6, -96, 1, 1)), "acero", c, H, (0, 1, 0))
        pon("Tornillería de " + c, barrido([(-26, 0, 31), (0, 0, 31), (24, 1, 31), (27, 6, 32), (24, 14, 33)], 1.7, 8), "acero", c, H, (0, 1, 0))


def corona_abs(R, r, ancho):
    """Rueda dentada del sensor: 47 dientes (35-2)."""
    a = np.arange(47 * 4) / (47 * 4) * 2 * np.pi
    q = np.where(np.arange(47 * 4) % 4 < 2, R, R - 4)
    n = len(a)
    V = np.concatenate([np.c_[k * np.cos(a), k * np.sin(a), np.full(n, z)] for k, z in ((q, 0), (q, ancho), (r, ancho), (r, 0))])
    i = np.arange(n)
    j = (i + 1) % n
    return V, [np.stack([k * n + i, k * n + j, (k + 1) % 4 * n + j, (k + 1) % 4 * n + i], 1) for k in range(4)]


def sector(perfil, a0, a1, pasos=120):
    """Como `girada`, pero solo entre los ángulos a0 y a1 (grados), con los dos cortes tapados. Perfil cerrado y convexo por tramos."""
    q = np.asarray(perfil, float)
    a, m = np.radians(np.linspace(a0, a1, pasos)), len(q)
    V = np.stack([np.outer(np.cos(a), q[:, 0]), np.outer(np.sin(a), q[:, 0]), np.tile(q[:, 1], (pasos, 1))], 2).reshape(-1, 3)
    i, j = np.meshgrid(np.arange(pasos - 1), np.arange(m), indexing="ij")
    k = (j + 1) % m
    n = np.arange(m // 2 - 1)      # el perfil va por una cara y vuelve por la otra: la tapa une cada punto con su pareja
    tapa = np.stack([n, m - 1 - n, m - 2 - n, n + 1], 1)
    return V, [np.stack([i * m + j, (i + 1) * m + j, (i + 1) * m + k, i * m + k], 2).reshape(-1, 4), tapa, tapa[:, ::-1] + (pasos - 1) * m]


def chapa_protectora(H, y, R, hacia, abre, r0):
    """Guardapolvo del disco: aro interior entero y, fuera de la ventana de la pinza, chapa con escalón, nervio y pestaña."""
    cara = lambda q: q + [(a, b + 1.2) for a, b in q[::-1]]
    dentro = [(r0, -7), (r0 + 9, -7), (r0 + 13, -6.6)]
    fuera = [(r0 + 13, -6.6), (80, -6), (88, -3), (94, -.6), (100, 0), (107, 0), (109, -1.6), (115, -1.6), (117, 0), (R - 4, 0), (R - 1, .8), (R, 3), (R, 9)]
    m = unir(girada(cara(dentro), 120), sector(cara(fuera), abre, 360 - abre))
    return mover(m, A([H[0], y, H[2]]), (0, 1, 0), (hacia, 0, 0))


# ---------- eje delantero ----------
def delante():
    c, H = "eje delantero", HUB
    u, xl = coilover_delantero()
    lado = np.cross(u, xl)
    lado *= np.sign(lado[0])
    lug = [A([H[0] - 79.5, 731.5, H[2] + s * 68]) for s in (1, -1)]
    def mangueta(p):
        barril = cil(p, (H[0], 739, H[2]), (H[0], 790, H[2]), 51, 3)
        b1, b2 = PERNO
        espiga = cap(p, b1, b2, 15.5, h=(12, 0, 0))
        espiga = np.maximum(espiga, np.abs(p[0] - (b1[0] + b2[0]) / 2) - 15.2)
        brazo = U(cap(p, b2 + (0, 4, -4), (H[0], 740, H[2] + 42), 14, 19, h=(9, 0, 0)), cap(p, b1 + (0, 8, -10), (H[0], 742, H[2] + 46), 7, 10), k=14)
        bajo = cadena(p, [(H[0] - 4, 752, H[2] - 40), (ROTULA[0] + 2, 742, H[2] - 66), (ROTULA[0], 727, ROTULA[2] + 40)], (20, 15, 12), h=(8, 0, 0))
        boca = cil(p, ROTULA + (0, 0, 25.5), ROTULA + (0, 0, 49), 20, 2.5)
        guia = cadena(p, [(H[0] + 38, 752, H[2] + 14), (-240, 731, 172), DIR + (0, 0, 40)], (17, 11, 10), h=(0, 0, 5))
        bg = cil(p, DIR + (0, 0, 29), DIR + (0, 0, 50), 15.5, 2)
        orejas = [U(cap(p, (H[0] - 36, 752, H[2] + s * 22), q - (0, 1, 0), 15, 11, h=(0, 0, 4)), cil(p, q - (0, 10, 0), q + (0, 12, 0), 14.5, 2), k=8) for s, q in zip((1, -1), lug)]
        sensor = cil(p, (H[0] + 22, 736, H[2] + 56), (H[0] + 22, 762, H[2] + 56), 11, 2)
        d = U(U(barril, brazo, bajo, guia, *orejas, sensor, k=16), espiga, boca, bg, k=9)
        nervio = np.maximum(cap(p, (H[0], 738, H[2] + 30), b2 + (0, 8, 14), 24), np.abs(p[0] - H[0]) - 3.5)
        d = U(d, nervio, k=7)
        dx = np.abs(p[0] - (PERNO[0][0] + PERNO[1][0]) / 2)
        d = np.maximum(d, dx - 15.2 - 6 * np.maximum(p[1] - 700, 0) - 6 * np.maximum(236 - p[2], 0))      # cabe entre las orejas
        d = np.maximum(d, np.minimum(np.hypot(p[0] - H[0], p[2] - H[2]) - 52.5, p[1] - 754.5))            # deja sitio a la chapa
        d = menos(d, cil(p, ROTULA - (0, 0, 20), ROTULA + (0, 0, 25.4), 24, 1), cil(p, DIR - (0, 0, 20), DIR + (0, 0, 29), 19, 1))
        return menos(d, cil(p, (H[0], 700, H[2]), (H[0], 784, H[2]), 38, .5), cil(p, (H[0], 700, H[2]), (H[0], 830, H[2]), 33, .5), *[cil(p, q - (60, 0, 0), q + (60, 0, 0), 7.1, .1) for q in PERNO],
                     cil(p, ROTULA, ROTULA + (0, 0, 90), 8.6, .1), cil(p, DIR, DIR + (0, 0, 90), 7, .1), *[cil(p, q - (0, 40, 0), q + (0, 40, 0), 6.1, .1) for q in lug])
    pon("Mangueta", fundido(mangueta, (H[0] - 124, 640, 84), (-182, 796, 356), 1.3), "hierro", c)
    pon("Rodamiento delantero", unir(aro(34, 37.8, 742, 782, .6), aro(24.2, 29, 742, 782, .6), aro(29.5, 33.5, 743.5, 746, .3), aro(29.5, 33.5, 778, 780.5, .3)), "acero", c, (H[0], 0, H[2]), (0, 1, 0))
    pon("Retenes", girada([(27, 737), (37.6, 737), (37.8, 742), (30, 742), (27, 740)]), "goma", c, (H[0], 0, H[2]), (0, 1, 0))
    cubo("delantero", c, H, False)
    pon("Coronas del ABS", corona_abs(66, 52, 12), "acero", c, (H[0], 797, H[2]), (0, 1, 0))
    pon("Chapa protectora delantera", chapa_protectora(H, 763, 141, -1, 54, 53), "zinc", c)
    # sensor del ABS y su cable, sujeto al montante
    lengua = TORRE + u * 342.5 - xl * 44
    s = A([H[0] + 22, 736, H[2] + 56])
    pon("Sensores del ABS", unir(eje(8, -22, 0, 1), eje(5, -30, -20, 1), aro(3, 12, -3, 1)), "plastico", c, s, (0, 1, 0))
    pon("Cables del ABS", barrido([s - (0, 28, 0), s + (8, -52, 6), s + (20, -80, 42), lengua + (26, 4, -40), lengua + (18, 0, 0), lengua + (30, -14, 60), lengua + (60, -30, 150)], 3, 10), "goma", c)
    freno("delantero", H, 138, 24, 77, 113.5, 782, -1, 2, 21.4, 54,   # exterior 276: diámetro eficaz 227 del manual más el alto de la pastilla
          [A([-430, 690, 250]), A([-425, 640, 330]), lengua + (-34, 4, 6), lengua + (-8, 0, 24), lengua + (-30, -10, 90), lengua + (-70, -30, 170)])
    pon("Tornillería de coilover delantero", unir(aro(5, 9, -9, 9, 1), perno("M8", 18)), "zinc", c, lengua + (-8, 0, 3), -u)
    for q in lug:
        atornilla(c, "M12", q - (0, 10, 0), (0, 1, 0), 34)

    # brazo inferior: caja estampada con pestaña soldada, dos bujes y la rótula
    nudo = A([-318., 560, 84])
    linea = [ROTULA, (-332, 640, 78), nudo, (-328, 460, 90), PIV1]
    trasera = [nudo + (10, 10, 0), (-232, 540, 80), (-150, 484, 72), (-88, 448, 67), PIV2 - (44, 0, 0)]
    def brazo(p):
        plano = lambda pts, r: cadena((p[0], p[1], 0 * p[2]), [(*a[:2], 0) for a in pts], r)
        d2 = U(plano(linea, (24, 30, 38, 29, 25)), plano(trasera, (36, 32, 26, 20, 16)), k=70)
        zc = np.interp(p[1], [425, 720], [86, 78]) + np.clip((p[0] + 300) / 220, 0, 1) * -14
        z = p[2] - zc
        q, w = d2 + 5, np.abs(z) - 17 + 5
        cuerpo = np.hypot(np.maximum(q, 0), np.maximum(w, 0)) + np.minimum(np.maximum(q, w), 0) - 5
        pest = np.maximum(d2 - 6.5, np.abs(z + 8) - 2.2)
        hund = np.maximum(d2 + 15, 13.5 - z)
        d = menos(U(cuerpo, pest, k=4), hund, k=6)
        d = menos(d, np.maximum(d2 + 13, z + 11), k=4)     # por debajo, embutido
        agujeros = [cil(p, q + (0, 0, -60), q + (0, 0, 60), r, .1) for q, r in ((nudo + (8, 0, 0), 11), (A([-196., 512, 78]), 8), (A([-330., 640, 78]), 6))]
        d = menos(d, *agujeros)
        d = U(d, cil(p, ROTULA - (0, 0, 17), ROTULA + (0, 0, 10), 27, 3), k=5)
        d = np.maximum(d, .93 * (p[2] - 85 - .4 * np.maximum(695 - p[1], 0)))      # punta rebajada: con la rueda arriba llegaba a la mangueta
        d = U(d, cil(p, PIV1 - (25, 0, 0), PIV1 + (25, 0, 0), 27, 1), cap(p, trasera[-2], PIV2 - (52, 0, 0), 15, 13), k=7)
        d = U(d, caja(p, (-274, 574, 88), (-236, 618, 112), 4), k=8)     # peana de la bieleta
        return menos(d, cil(p, PIV1 - (60, 0, 0), PIV1 + (60, 0, 0), 24.5, .1), cil(p, (-300, 602, 101), (-200, 602, 101), 5.2, .1))
    pon("Brazo inferior", fundido(brazo, (-376, 366, 34), (-52, 756, 122), 1.3), "negro", c)
    pon("Tapas de rótula", girada([(0, -19.5), (14, -19), (21, -17.5), (23, -16), (0, -16)]), "zinc", c, ROTULA)
    rotula(c, ROTULA, A([0, 0, 1.]), 21, 8, 16, "M14", 68, 49.5)
    buje("", c, PIV1, (1, 0, 0), 24.4, 6.6, 50)
    atornilla(c, "M12", PIV1 - (35.5, 0, 0), (1, 0, 0), 92, 71)
    # buje trasero con su abrazadera (piezas 9, 11 y 15 de la 33A-10)
    pon("Brazo inferior: espiga trasera", unir(girada([(0, -46), (12, -46), (12, -28), (20, -27), (20, -24.5), (9.2, -24), (9.2, 32), (0, 32)]), rosca(14, 1.5, 31, 50)), "acero", c, PIV2, (1, 0, 0))
    pon("Bujes de goma", girada([(12.4, -24), (24, -24), (25, -22), (25.5, 0), (25, 22), (24, 24), (12.4, 24)]), "goma", c, PIV2, (1, 0, 0))
    pon("Casquillos de los bujes", aro(9.4, 12.3, -24.5, 32), "zinc", c, PIV2, (1, 0, 0))
    pon("Tornillería de " + c, unir(aro(7.2, 20, 32, 35), mover(tuerca("M14", False, True), (0, 0, 35))), "zinc", c, PIV2, (1, 0, 0))
    per = [PIV2 + (d * 0, d, 0) for d in (44, -44)]
    def abraz(p):
        d = cil(p, PIV2 - (20, 0, 0), PIV2 + (20, 0, 0), 29.5, 1.5)
        ala = np.maximum(U(*[cap((p[0], p[1], 0 * p[2]), (PIV2[0], PIV2[1], 0), (q[0], q[1], 0), 22, 15) for q in per], k=8), np.abs(p[2] - PIV2[2] - 27) - 3.5)
        return menos(U(d, ala, k=6), cil(p, PIV2 - (60, 0, 0), PIV2 + (60, 0, 0), 25.6, .1), *[cil(p, q - (0, 0, 60), q + (0, 0, 60), 6.2, .1) for q in per])
    pon("Abrazadera del buje trasero", fundido(abraz, (-42, 360, 32), (14, 490, 102), 1.2), "negro", c)
    for q in per:
        atornilla(c, "M12", q + (0, 0, 23.5), (0, 0, 1), 34)

    bastidor_delantero(c)
    estabilizadora_delantera(c)
    direccion(c)


def bastidor_delantero(c):
    """Travesaño n.º 2 (láminas 32-8 y 33A-10): cubierta estampada, abierta por debajo, con torretas y orejas traseras."""
    ys = [0, 150, 260, 370, 440, 508, 640]
    def plano(p):
        x, y = p[0], np.abs(p[1])
        q = (x, y, 0 * p[2])
        viga = cap(q, (-248, 0, 0), (-250, 380, 0), 62, 58)
        punta = cap(q, (-256, 380, 0), (*TORRETA, 0), 54, 40)
        panza = np.maximum(np.maximum(-190 - x, x + 26), y - 262) 
        oreja = cap(q, (-74, 320, 0), (-12, 440, 0), 44, 38)
        interior = cap(q, (-110, 200, 0), (-25, 235, 0), 46, 25)
        return U(viga, punta, panza, oreja, interior, k=42)
    def f(p):
        x, y = p[0], np.abs(p[1])
        d2 = plano(p)
        t = np.clip((x + 200) / 150, 0, 1)
        t = t * t * (3 - 2 * t)
        alto = np.interp(y, ys, [188, 192, 196, 200, 210, 226, 226]) * (1 - t) + np.interp(y, [0, 235, 320, 400, 450], [166, 163, 132, 110, 110]) * t
        bajo = np.interp(y, ys, [122, 122, 122, 140, 158, 190, 190]) * (1 - t) + np.interp(y, [0, 235, 320, 400, 450], [146, 143, 114, 98, 98]) * t
        for a, b in (((-272, 45, 0), (-272, 90, 0)), ((-272, 140, 0), (-272, 262, 0)), ((-226, 150, 0), (-226, 250, 0))):
            alto = alto + 4.5 * np.clip((13 - cap((x, y, 0 * p[2]), a, b, 0)) / 6, 0, 1)
        def lleno(k):
            a, b = d2 + 10 + k, p[2] - alto + 10 + k
            return np.hypot(np.maximum(a, 0), np.maximum(b, 0)) + np.minimum(np.maximum(a, b), 0) - 10
        arriba = np.maximum(lleno(0), bajo - p[2])
        d = np.maximum(arriba, -np.maximum(lleno(3), bajo - 30 - p[2]))
        labio = np.maximum(np.maximum(d2 - 9, -d2 - 1.5), np.abs(p[2] - bajo - 1.6) - 1.6)
        d = U(d, labio, k=3)
        q = (x, y, p[2])
        d = U(d, cil(q, (*TORRETA, 188), (*TORRETA, 243), 37, 2), k=9)
        # orejas de los pivotes del brazo
        for dx in (-31.4, 31.4):
            chapa_ = U(cap((0 * x, y, p[2]), (0, 398, 92), (0, 398, 150), 24, 34), cap((0 * x, y, p[2]), (0, 398, 150), (0, 360, 158), 34, 26), k=12)
            d = U(d, np.maximum(chapa_, np.abs(x - PIV1[0] - dx) - 2.2), k=4)
        d = U(d, np.maximum(caja(q, (-364, 350, 150), (-296, 440, 190), 5), -caja(q, (-358.5, 340, 100), (-240, 450, 186), 4)), k=4)
        cortes = [caja(q, (-184, 268, 0), (-112, 560, 400), 12), caja(q, (-184, 206, 0), (-112, 320, 156), 8), cil(p, (-112, -160, 100), (-110, -156, 260), 21, .1), cil(q, (*TORRETA, 100), (*TORRETA, 300), 33, .1), cil(q, (-25, 235, 0), (-25, 235, 300), 8, .1), cil(q, (-420, 398, 92), (-240, 398, 92), 6.6, .1),
                  cil(q, (-250, 110, 0), (-250, 110, 300), 15, .1), cil(q, (-255, 300, 0), (-255, 300, 300), 11, .1), cil(q, (-120, 95, 0), (-120, 95, 300), 18, .1),
                  *[cil(q, (PIV2[0], PIV2[1] + k, 0), (PIV2[0], PIV2[1] + k, 200), 6.4, .1) for k in (44, -44)]]
        return menos(d, *cortes)
    pon("Travesaño delantero", fundido(f, (-376, -616, 60), (44, 616, 268), 1.6), "negro", c, lados=(1,))
    # bujes de las torretas y tornillería a la carrocería
    o = A([*TORRETA, 212.])
    pon("Bujes de goma", unir(girada([(14, -34), (30, -34), (32.6, -30), (32.6, 30), (38, 32), (38, 40), (34, 41), (14, 41)])), "goma", c, o)
    pon("Casquillos de los bujes", aro(8, 13.8, -36, 41), "zinc", c, o)
    pon("Tornillería de " + c, unir(aro(8, 32, -40, -36.5, .8), mover(tuerca("M12", True, True), (0, 0, 40), (0, 0, -1)), mover(tuerca("M12", False), (0, 0, 40.2), (0, 0, -1))), "zinc", c, o)
    for q, z in (((-25, 235), 157),):
        pon("Tornillería de " + c, unir(aro(6.6, 15, -2.5, 0), mover(tuerca("M12", True, True), (0, 0, -2.5), (0, 0, -1)), rosca(12, 1.75, -19, 14)), "zinc", c, (*q, z))


def estabilizadora_delantera(c):
    fin = A([-255., 636, 168])
    L = [(-72, 0, 181), (-72, 310, 181), (-76, 372, 184), (-94, 430, 192), (-140, 508, 202), (-192, 580, 204), (-226, 616, 190), fin + (14, -12, 4)]
    L = [(a, -b, z) for a, b, z in L[:0:-1]] + L
    pon("Barra estabilizadora delantera", barrido(L, 11.5, 20), "negro", c, lados=(1,))
    def paleta(p):      # punta aplastada con agujero
        d = U(cap(p, fin + (30, -24, 0), fin + (6, -4, 0), 11.4, 9), cil(p, fin - (5, 0, 0), fin + (5, 0, 0), 15, 2), k=8)
        return menos(d, cil(p, fin - (40, 0, 0), fin + (40, 0, 0), 5.3, .1))
    pon("Barra estabilizadora delantera: puntas", fundido(paleta, fin - (22, 46, 20), fin + (48, 20, 20), .9), "negro", c)
    # bieleta con dos rótulas
    abajo = A([-255., 602, 101])
    sup, inf = fin - (24, 0, 0), abajo - (42, 0, 0)
    bieleta("Bieletas delanteras", c, sup, inf, (1, 0, 0), 5.5 + 18.5, 28)
    abrazadera_barra(c, A([-72., 262, 181]), 11.5, A([0, 0, -1.]), 13)


def bieleta(nom, c, a, b, hacia, apoyo_a, apoyo_b, m="M10"):
    """Bieleta de la estabilizadora: varilla con una rótula en cada punta."""
    h = A(hacia, float)
    pon(nom, barrido([a, a + (b - a) * .15, b - (b - a) * .15, b], 5.5, 16, suave=False), "zinc", c)
    for q, ap in ((a, apoyo_a), (b, apoyo_b)):
        pon(nom, girada([(0, -11), (10, -11), (13.5, -9), (14.5, -5), (14.5, 5), (13, 7), (0, 7)]), "zinc", c, q, h)
        pon("Guardapolvos de rótula", girada([(8, 6.6), (13, 6.6), (14, 8.5), (11.5, 12), (7.5, 14), (7.5, 16), (5, 16), (5, 10)]), "goma", c, q, h)
        pon("Tornillería de " + c, unir(rosca(10, 1.25, 16, ap + 13), eje(5, 6, 17, .2), aro(5, 9.5, 15.6, 18), mover(tuerca(m, True, True), (0, 0, ap))), "zinc", c, q, h)


def abrazadera_barra(c, o, r, arriba, alto):
    """Goma partida y brida en U de la estabilizadora, a lo largo de Y; `arriba` apunta a donde se atornilla, a `alto` + r."""
    fr = np.cross(A([0, 1., 0]), arriba)
    M = np.array([fr, [0, 1., 0], arriba])      # local x, y (eje de la barra), z
    loc = lambda p: [sum((p[i] - o[i]) * M[k][i] for i in range(3)) for k in range(3)]
    h = r + alto
    def goma(q):
        d = U(cil(q, (0, -15, 0), (0, 15, 0), r + 8, 2), caja(q, (-r - 8, -15, 0), (r + 8, 15, h - .5), 2))
        return menos(d, cil(q, (0, -40, 0), (0, 40, 0), r + .1, .1), np.maximum(np.abs(q[0] - r - 5) - .4, np.abs(q[2]) - .4))
    def brida(q):
        d = U(cil(q, (0, -10, 0), (0, 10, 0), r + 11, .8), caja(q, (-r - 11, -10, 0), (r + 11, 10, h), .8))
        d = menos(d, U(cil(q, (0, -40, 0), (0, 40, 0), r + 8.1, .1), caja(q, (-r - 8.1, -40, 0), (r + 8.1, 40, h + 40), .1)))
        d = U(d, caja(q, (-r - 34, -11, h - 3.2), (-r - 8, 11, h), 1), caja(q, (r + 8, -11, h - 3.2), (r + 34, 11, h), 1), k=4)
        return menos(d, *[cil(q, (s * (r + 22), 0, 0), (s * (r + 22), 0, 99), 5.2, .1) for s in (1, -1)])
    caja_ = lambda k: (A([-k, -20, -k]), A([k, 20, k + 14]))
    for nom, f, mat in (("Gomas de la estabilizadora", goma, "goma"), ("Bridas de la estabilizadora", brida, "zinc")):
        lo, hi = caja_(r + 38)
        pon(nom, fundido(f, lo, hi, .9), mat, c, o, arriba, fr)
    for s in (1, -1):
        atornilla(c, "M10", o + fr * s * (r + 22) + arriba * (h - 3.2), arriba, 24)


def direccion(c):
    """Cremallera con sus fuelles, bieletas de dirección y terminales (37A-18). Bajo el travesaño, con dos abrazaderas."""
    o = A([-146., 0, 118])
    pon("Cremallera de dirección", mover(girada([(0, -318), (20, -318), (22, -316), (22, -250), (24, -248), (24, -120), (21, -118), (21, 120), (23, 122), (23, 300), (22, 316), (20, 318), (0, 318)]), o, (0, 1, 0)), "aluminio", c, lados=(1,))
    def pinon(p):      # caja del piñón, del lado del conductor (izquierda)
        d = U(cil(p, o + (0, -210, 0), o + (0, -128, 0), 28, 4), cil(p, o + (30, -168, -30), o + (34, -160, 34), 23, 3), cap(p, o + (28, -168, -8), o + (0, -168, 0), 26), k=12)
        return d
    pon("Caja del piñón", fundido(pinon, o + (-40, -220, -44), o + (70, -120, 44), 1.4), "aluminio", c, lados=(1,))
    pon("Eje del piñón", mover(unir(eje(9.5, 0, 34, 1), eje(14, 0, 8, 1), eje(10.4, 14, 30, .5)), o + (34, -160, 34), (.06, .1, 1)), "acero", c, lados=(1,))
    for y0, y1, x, z in ((-196, -150, -26, 14), (-196, 60, -27, -14)):    # tuberías de la asistencia
        pon("Tuberías de la dirección", barrido([o + (14, y0, 18), o + (x + 8, y0 + 14, z + 14), o + (x, y0 + 40, z), o + (x, y1 + 90, z), o + (x + 10, y1 + 122, z + 4), o + (0, y1 + 130, 14)], 3.6, 12), "zinc", c, lados=(1,))
    a, b = o + (0, 318, 0), DIR - (4, 34, 0)
    n = (b - a) / np.linalg.norm(b - a)
    L = float(np.linalg.norm(b - a))
    k = 15
    f = [(29 - 12 * (i / (2 * k)) ** .8 + (0 if i % 2 else -5.5), 4 + 138 * i / (2 * k)) for i in range(2 * k + 1)]
    f = [(25, -14), (25, 2)] + f + [(10, 146), (10, 154)]
    pon("Fuelles de la cremallera", girada(f + [(r - 2, z) for r, z in f[::-1]]), "goma", c, a, n)
    pon("Tornillería de " + c, unir(aro(25, 26.4, -10, -5, .4), aro(10, 11.6, 148, 152, .4)), "acero", c, a, n)
    pon("Barras de dirección", unir(eje(7.2, 10, L - 60, 1), rosca(14, 1.5, L - 78, L + 6)), "zinc", c, a, n)
    pon("Tornillería de " + c, mover(tuerca("M14", False), (0, 0, L - 46)), "zinc", c, a, n)
    def terminal(p):
        d = U(cap(p, a + n * (L - 30), DIR - n * 14, 11.5, 10), cil(p, DIR - (0, 0, 14), DIR + (0, 0, 10), 18, 3), k=10)
        return menos(d, cil(p, a, a + n * (L - 8), 6.6, .1))
    pon("Terminales de dirección", fundido(terminal, DIR - (28, 74, 24), DIR + (28, 28, 20), 1.), "negro", c)
    rotula(c, DIR, A([0, 0, 1.]), 15.5, 7, 20, "M12", 72, 50.5, almenas=True)
    for y in (-240, 190):
        q = o + (0, y, 0)
        def goma(p):
            return menos(cil(p, q - (0, 17, 0), q + (0, 17, 0), 30.5, 2), cil(p, q - (0, 40, 0), q + (0, 40, 0), 23.6, .1))
        def brida(p):
            r = np.hypot(p[0] - q[0], p[2] - q[2])
            u_ = U(np.maximum(np.abs(r - 32.6) - 1.9, p[2] - q[2]), np.maximum(np.abs(np.abs(p[0] - q[0]) - 32.6) - 1.9, np.abs(p[2] - q[2] - 13) - 13.5))
            alas = np.maximum(np.abs(np.abs(p[0] - q[0]) - 47) - 16, np.abs(p[2] - q[2] - 25) - 1.9)
            d = np.maximum(U(u_, alas, k=5), np.abs(p[1] - q[1]) - 14)
            return menos(d, *[cil(p, q + (s * 49, 0, 0), q + (s * 49, 0, 90), 5.4, .1) for s in (1, -1)])
        pon("Gomas de la cremallera", fundido(goma, q - (34, 22, 34), q + (34, 22, 34), 1.), "goma", c, lados=(1,))
        pon("Abrazaderas de la cremallera", fundido(brida, q - (68, 20, 38), q + (68, 20, 32), 1.), "zinc", c, lados=(1,))
        for s in (1, -1):
            pon("Tornillería de " + c, mover(perno("M10", 34), q + (s * 49, 0, 23), (0, 0, -1)), "zinc", c, lados=(1,))


# ---------- eje trasero ----------
def detras():
    c, H = "eje trasero", HUBT
    coilover_trasero()
    X = A([1., 0, 0])
    lug = [A([H[0] + 80, 748, H[2] + s * 60]) for s in (1, -1)]
    linea = [TIRADO, (1690, 594, 58), (1800, 606, 84), (1900, 626, 116), (1978, 652, 142), (2056, 706, 164), (2110, 734, 176)]
    link = BIELETA
    def tirado(p):
        d = larguero(p, linea, (24, 25, 26, 26, 26, 27, 30), 30, 9)
        costura = larguero(p, linea[:6], (26.5, 27.5, 28.5, 28.5, 28.5, 29.5), 1.8, 1)
        d = U(d, costura, k=2)
        d = U(d, cil(p, TIRADO - (0, 34, 0), TIRADO + (0, 34, 0), 38, 1), k=6)
        plato = np.maximum(U(np.hypot(p[0] - H[0], p[2] - H[2]) - 52, *[cap((p[0], 0 * p[1], p[2]), (H[0], 0, H[2]), (q[0], 0, q[2]), 26, 15) for q in lug], k=20), np.abs(p[1] - 748.7) - 11.7)
        d = U(d, plato, cap(p, (2110, 734, 176), (H[0], 742, H[2]), 34, 40), k=20)
        d = U(d, cadena(p, [(H[0], 740, H[2] + 30), (SUP_EX[0], 732, 214), SUP_EX - (0, 0, 40)], (22, 15, 15), h=(6, 0, 0)), cil(p, SUP_EX - (0, 0, 50), SUP_EX - (0, 0, 24), 19, 2), k=12)
        for q, s in ((ASI_EX, 1), (INF_EX, -1)):        # orejas para las espigas de los dos brazos de abajo
            d = U(d, cadena(p, [(H[0] - s * 14, 736, H[2] - 34), q + X * s * 40], (20, 14), h=(2, 0, 0)), cil(p, q + X * s * 24, q + X * s * 48, 18, 2), k=12)
        horq = U(*[np.maximum(cap((0 * p[0], p[1], p[2]), (0, OJO[1], OJO[2]), (0, 712, 178), 20, 28), np.abs(p[0] - OJO[0] - s * 26) - 3) for s in (1, -1)])
        d = U(d, horq, k=6)
        d = U(d, np.maximum(cap((p[0], p[1], 0 * p[2]), (*link[:2], 0), (link[0], 624, 0), 19, 32), np.abs(p[2] - link[2] + 12) - 2.4), k=5)
        d = menos(np.maximum(d, p[1] - 761), *[cil(p, q - X * s * 25, q + X * s * 23.6, 19, 1) for q, s in ((ASI_EX, 1), (INF_EX, -1))], cil(p, SUP_EX - (0, 0, 23.6), SUP_EX + (0, 0, 20), 21, 1))
        return menos(d, cil(p, TIRADO - (0, 60, 0), TIRADO + (0, 60, 0), 34.6, .1), cil(p, OJO - X * 60, OJO + X * 60, 7.2, .1), cil(p, SUP_EX - (0, 0, 90), SUP_EX, 7.6, .1), cil(p, link - (0, 0, 60), link + (0, 0, 40), 11, .1),
                     *[cil(p, q - X * 20, q + X * s * 80, 7.6, .1) for q, s in ((ASI_EX, 1), (INF_EX, -1))], *[cil(p, q - (0, 40, 0), q + (0, 40, 0), 6.1, .1) for q in lug])
    pon("Brazo tirado", fundido(tirado, (1546, 540, 6), (2268, 768, 246), 1.6), "negro", c)
    pon("Mangueta trasera: eje", unir(girada([(0, 756), (34, 756), (34, 764), (22, 768), (22, 800), (17, 803), (17, 822), (0, 822)]), rosca(24, 1.5, 821, 846)), "acero", c, (H[0], 0, H[2]), (0, 1, 0))
    pon("Tornillería de " + c, unir(aro(12.5, 22, 838, 841), mover(hexagonal("M20", 11), (0, 0, 841))), "zinc", c, (H[0], 0, H[2]), (0, 1, 0))
    buje("", c, TIRADO, (0, 1, 0), 34.4, 7.2, 68)
    atornilla(c, "M14", TIRADO - (0, 45.5, 0), (0, 1, 0), 110, 91)
    def silleta(p):     # del punto 6 de la carrocería al buje; sitio y forma estimados
        T = TIRADO
        d = U(*[np.maximum(U(cap((p[0], 0 * p[1], p[2]), (T[0], 0, T[2]), (T[0], 0, T[2]), 24), np.maximum(np.abs(p[0] - T[0]) - 24 - (p[2] - T[2]) * .55, np.abs(p[2] - T[2] - 23) - 23), k=6), np.abs(p[1] - T[1] - s * 41.5) - 2.2) for s in (1, -1)])
        techo = caja(p, (T[0] - 58, T[1] - 43.5, 91.5), (T[0] + 58, T[1] + 43.5, 97), 1.5)
        return menos(U(d, techo, k=6), cil(p, T - (0, 90, 0), T + (0, 90, 0), 7.2, .1), *[cil(p, T + (s * 40, 0, 0), T + (s * 40, 0, 99), 6.4, .1) for s in (1, -1)])
    pon("Silleta del brazo tirado", fundido(silleta, TIRADO - (64, 50, 30), TIRADO + (64, 50, 52), 1.2), "negro", c)

    # brazo superior forjado, con el anillo por donde pasa el coilover (34-9)
    u = (OJO - TORRET) / np.linalg.norm(OJO - TORRET)
    anillo = TORRET + u * ((266 - TORRET[2]) / u[2])
    def superior(p):
        a = anillo + (0, 0, 2)
        r = np.hypot(p[0] - a[0], p[1] - a[1])
        ani = np.maximum(np.abs(r - 58) - 11, np.abs(p[2] - a[2]) - 13)
        brazo_ = cadena(p, [SUP_IN, (2140, 400, 262), (2136, 480, 268), (2130, a[1] - 62, 268)], (15, 15, 17, 21), h=(3, 0, 4))
        alma = cadena(p, [SUP_IN + (0, 22, 0), (2140, 400, 262), (2136, 480, 268), (2130, a[1] - 74, 268)], (8, 8, 9, 10))
        fondo = np.maximum(alma, 6 - np.abs(p[2] - 265))
        punta = cap(p, (a[0] + 8, a[1] + 58, 268), SUP_EX + (0, 0, 2), 17, 20)
        d = menos(U(ani, brazo_, punta, k=16), fondo, k=4)
        d = U(d, cil(p, SUP_EX - (0, 0, 9), SUP_EX + (0, 0, 17), 22.5, 3), cil(p, SUP_IN - X * 24, SUP_IN + X * 24, 24, 1.5), k=6)
        return menos(d, cil(p, SUP_IN - X * 60, SUP_IN + X * 60, 21, .1), r - 46.5)
    pon("Brazo superior", fundido(superior, (2050, 296, 228), (2212, 754, 292), 1.2), "negro", c)
    pon("Tapas de rótula", girada([(0, 21), (12, 20.5), (18, 19), (19, 17), (0, 17)]), "zinc", c, SUP_EX)
    rotula(c, SUP_EX, A([0, 0, -1.]), 18, 7.4, 14, "M12", 66, 50.5)
    buje("", c, SUP_IN, X, 20.9, 6.6, 48)
    atornilla(c, "M12", SUP_IN - X * 34, X, 88, 68)

    # brazo inferior y bieleta auxiliar: vigas en U estampadas, con excéntricas en el travesaño (34-5)
    for nom, a, b, s, w in (("Brazo inferior trasero", INF_IN, INF_EX, -1, 17), ("Bieleta auxiliar", ASI_IN, ASI_EX, 1, 13)):
        def viga(p):
            d = cap(p, a, b, 5, h=(w - 5, 0, 15))
            n = (b - a) / np.linalg.norm(b - a)
            t = sum((p[i] - a[i]) * n[i] for i in range(3))
            z = p[2] - a[2] - (b[2] - a[2]) * np.clip(t / np.linalg.norm(b - a), 0, 1)
            hueco = np.maximum(np.maximum(np.maximum(np.abs(p[0] - (a[0] + (b[0] - a[0]) * t / np.linalg.norm(b - a))) - w + 4, z - 14), 28 - t), t - np.linalg.norm(b - a) + 28)
            d = menos(d, hueco, k=3)
            d = U(d, cil(p, a - X * 21, a + X * 21, 22, 1.5), cil(p, b - X * 11, b + X * 12, 22, 2.5), k=5)
            d = menos(d, cil(p, a - X * 60, a + X * 60, 19, .1), *[cil(p, a + (b - a) * q - (0, 0, 60), a + (b - a) * q + (0, 0, 60), 7, .1) for q in (.3, .5, .7)])
            return d
        lo, hi = np.minimum(a, b) - (28, 28, 28), np.maximum(a, b) + (28, 28, 28)
        pon(nom, fundido(viga, lo, hi, 1.3), "negro", c)
        buje("", c, a, X, 18.9, 6.6, 42)
        rotula(c, b, X * s, 16.5, 7.2, 14, "M12", 64, 48.5)
        pon("Tapas de rótula", girada([(0, -13.5), (12, -13), (17, -11.5), (18, -10), (0, -10)]), "zinc", c, b, X * s)
        atornilla(c, "M12", a - X * s * -31.5, -X * s, 84, 63)
        ex = girada([(0, 0), (16.5, 0), (17, .5), (17, 3), (16.5, 3.5), (0, 3.5)])
        for k in (31, -34.5):       # arandelas excéntricas de reglaje
            pon("Tornillería de " + c, ex, "zinc", c, a + X * k + (0, 3, 0), X)

    travesano_trasero(c)
    # barra estabilizadora: por delante del travesaño, con bieleta vertical sobre gomas (34-16)
    y0 = 262
    L = [(2016, 0, 176), (2016, y0 + 40, 176), (2006, 356, 176), (1976, 430, 176), (1938, 498, 176), link + (24, -32, 72), link + (13, -17, 72)]
    L = [(a, -b, z) for a, b, z in L[:0:-1]] + L
    pon("Barra estabilizadora trasera", barrido(L, 9, 20), "negro", c, lados=(1,))
    fin = link + (0, 0, 72)
    pon("Barra estabilizadora trasera: puntas", fundido(lambda p: menos(U(cil(p, fin - (0, 0, 5), fin + (0, 0, 5), 14, 2), cap(p, fin + (14, -18, 0), fin, 9, 8), k=6), cil(p, fin - (0, 0, 40), fin + (0, 0, 40), 5.3, .1)), fin - (20, 32, 14), fin + (30, 20, 14), .8), "negro", c)
    pon("Bieletas traseras", unir(girada([(0, 51), (8, 51), (12.5, 54), (13.5, 58), (12.5, 63), (8, 66), (5, 67), (0, 67)]), eje(5, 66, 78, .3), rosca(10, 1.5, 76.5, 92), eje(5, -30, 52, .3), rosca(10, 1.5, -48, -28)), "zinc", c, link)
    pon("Tornillería de " + c, unir(mover(tuerca("M10", True, True), (0, 0, 77.2)), mover(tuerca("M10", True, True), (0, 0, -34.5), (0, 0, -1)), aro(5.2, 16, 12.6, 14.6), aro(5.2, 16, -34.5, -32.5)), "zinc", c, link)
    pon("Bujes de goma", unir(girada([(5.3, -9.4), (15, -9.4), (16.5, -6), (16.5, 8), (13, 12.6), (5.3, 12.6)]), girada([(5.3, -32.5), (13, -32.5), (16.5, -28), (16.5, -17), (15, -14.6), (5.3, -14.6)])), "goma", c, link)
    abrazadera_barra(c, A([2016., y0, 176]), 9, X, 12)

    cubo("trasero", c, H, True, -34)
    pon("Cuerpo del rodamiento trasero", girada([(22.5, 765), (42, 765), (44, 768), (44, 806), (40, 810), (22.5, 810)]), "acero", c, (H[0], 0, H[2]), (0, 1, 0))
    pon("Coronas del ABS", corona_abs(58, 45, 12), "acero", c, (H[0], 776, H[2]), (0, 1, 0))
    pon("Chapa protectora trasera", chapa_protectora(H, 770, 139, 1, 52, 46), "zinc", c)
    # zapatas del freno de mano, dentro de la campana
    def zapata(p, dentro=False):
        x, z, w = p[0] - H[0], p[2] - H[2], p[1]
        r = np.hypot(x, z)
        llanta = np.maximum(np.abs(r - (74.4 if dentro else 71)) - (1.6 if dentro else 1.7), np.abs(w - 806) - 11)
        d = llanta if dentro else U(llanta, np.maximum(np.abs(r - 65) - 7, np.abs(w - 806) - 1.8), k=3)
        return np.maximum(d, 16 - np.abs(x))
    cj = (H[0] - 80, 792, H[2] - 80), (H[0] + 80, 820, H[2] + 80)
    pon("Zapatas del freno de mano", fundido(zapata, *cj, 1.), "zinc", c)
    pon("Forros del freno de mano", fundido(lambda p: zapata(p, True), *cj, 1.), "ferodo", c)
    s = A([H[0] - 34, 742, H[2] + 50])
    pon("Sensores del ABS", unir(eje(8, -20, 12, 1), eje(5, -28, -18, 1), aro(3, 12, -4, 0)), "plastico", c, s, (0, 1, 0))
    enc = lambda x, d=0, z=36: A([x, float(np.interp(x, [q[0] for q in linea], [q[1] for q in linea])) + d, float(np.interp(x, [q[0] for q in linea], [q[2] for q in linea])) + z])
    pon("Cables del ABS", barrido([s - (0, 26, 0), s + (-10, -52, 4), enc(2030, -34, 42), enc(1960, -6, 37), enc(1880, -4), enc(1780, -4), enc(1690, 0), enc(1650, 6, 62), (1620, 640, 170)], 3, 10), "goma", c)
    pon("Cables del freno de mano", barrido([(H[0] - 30, 768, H[2] - 52), (H[0] - 60, 744, H[2] - 78), (2030, 690, 100), enc(1960, 0, -40), enc(1880, 0, -39), enc(1780, 0, -39), enc(1700, -4, -42), (1640, 540, 22), (1560, 470, 60)], 5, 12), "goma", c)
    for x_ in (1880, 1780):
        pon("Grapas de cables", unir(mover(aro(5.4, 7.2, -6, 6, .3), enc(x_, 0, -39), (1, 0, .2)), mover(aro(3.4, 5.2, -6, 6, .3), enc(x_, -4), (1, 0, .2))), "zinc", c)
    freno("trasero", H, 136, 18, 84, 114, 796, 1, 1, 17.5, 46,     # exterior 272: diámetro eficaz 228 del manual más el alto de la pastilla
          [A([2262, 700, 262]), A([2240, 660, 330]), A([2200, 640, 350]), A([2190, 560, 330]), A([2230, 480, 290])])
    for q in lug:
        atornilla(c, "M12", q - (0, 11, 0), (0, 1, 0), 36)


def travesano_trasero(c):
    """Travesaño soldado (34-16): cajón con brazos en C que abrazan el brazo superior y orejas colgantes."""
    PB = [A([2054., 402, 0]), A([2226., 402, 0])]
    def f(p):
        x, y, z = p[0], np.abs(p[1]), p[2]
        q = (x, y, z)
        centro = np.interp(y, [0, 70, 130, 330], [206, 206, 214, 222])
        media = np.interp(y, [0, 70, 130, 230, 330], [38, 38, 48, 44, 26])
        a, b, w = np.abs(x - 2140) - 48 + 9, np.abs(z - centro) - media + 9, y - 318
        cajon = np.maximum(np.hypot(np.maximum(a, 0), np.maximum(b, 0)) + np.minimum(np.maximum(a, b), 0) - 9, w)
        costura = np.maximum(np.maximum(np.abs(x - 2140) - 54, np.abs(z - centro) - 1.6), w)
        cara = [cap((x, y, z), (2140 + s * 53, 60 + i, 206), (2140 + s * 53, 90 + i, 210), 13) for s in (1, -1) for i in (0, 110)]
        d = menos(U(cajon, costura, k=3), *cara, k=4)
        for o in PB:
            s = np.sign(o[0] - 2140)
            d = U(d, cadena(q, [(2140 + s * 40, 270, 240), (2140 + s * 74, 340, 250), (o[0], 402, 254)], (20, 20, 22)), cil(q, (o[0], 402, 226), (o[0], 402, 284), 33, 2), k=12)
        for t, w_, k in ((SUP_IN, 30.6, 250), (INF_IN, 27.6, 180), (ASI_IN, 27.6, 180)):
            for s in (1, -1):
                pl = U(cap((0 * x, y, z), (0, t[1], t[2]), (0, t[1], t[2]), 25), cap((0 * x, y, z), (0, t[1], t[2]), (0, t[1] - 20, k), 25, 34), k=8)
                d = U(d, np.maximum(pl, np.abs(x - t[0] - s * w_) - 2.4), k=5)
        d = U(d, *[caja(q, (min(t[0], 2140) - 25 * (t[0] < 2140), t[1] - 46, 172), (max(t[0], 2140) + 25 * (t[0] > 2140), t[1] + 14, 186), 3) for t in (INF_IN, ASI_IN)], k=6)
        d = U(d, menos(caja(q, (2100, -1, 124), (2180, 44, 180), 3), caja(q, (2104, -40, 100), (2176, 40, 172), 2)), k=4)
        d = U(d, caja(q, (2038, y0_ - 34, 150), (2096, y0_ + 34, 202), 3), k=4)      # peana de la estabilizadora
        paso = [caja(q, (t[0] - w_ + 2.4, t[1] - 28, t[2] - 40), (t[0] + w_ - 2.4, t[1] + 60, t[2] + 28), 2) for t, w_ in ((SUP_IN, 30.6), (INF_IN, 27.6), (ASI_IN, 27.6))]
        return menos(d, *paso, *[cil(q, (o[0], 402, 150), (o[0], 402, 350), 29, .1) for o in PB], *[cil(q, t - (60, 0, 0) if t is not SUP_IN else t - (45, 0, 0), t + (45, 0, 0), 6.6, .1) for t in (SUP_IN, INF_IN, ASI_IN)],
                     cil(q, (2140, 60, 0), (2140, 60, 400), 9, .1), cil(q, (2140, 190, 0), (2140, 190, 400), 7, .1))
    y0_ = 262
    pon("Travesaño trasero", fundido(f, (2028, -444, 84), (2272, 444, 300), 1.6), "negro", c, lados=(1,))
    for o in PB:
        q = o + (0, 0, 256)
        pon("Bujes de goma", girada([(12, -32), (27, -32), (28.8, -28), (28.8, 28), (35, 30), (35, 41), (32, 43), (12, 43)]), "goma", c, q)
        pon("Casquillos de los bujes", aro(6.6, 11.8, -36, 48), "zinc", c, q)
        pon("Tornillería de " + c, unir(aro(6.6, 30, -40, -36.5, .8), mover(tuerca("M12", True, True), (0, 0, -40), (0, 0, -1)), rosca(12, 1.25, -58, -20)), "zinc", c, q)


# ---------- comprobación ----------
# lo que gira o se mueve cerca y no puede tocarse
LIBRES = {
    "Disco delantero": ("Pinza delantero", "Soporte de la pinza delantero", "Chapa protectora delantera", "Mangueta", "Coronas del ABS", "Pastillas delantero: chapa"),
    "Disco trasero": ("Pinza trasero", "Soporte de la pinza trasero", "Chapa protectora trasera", "Brazo tirado", "Zapatas del freno de mano", "Forros del freno de mano", "Pastillas trasero: chapa"),
    "Pinza delantero": ("Mangueta", "Pastillas delantero: chapa"), "Pinza trasero": ("Brazo tirado", "Pastillas trasero: chapa"),
    "Travesaño delantero": ("Coilover delantero: base con orejas", "Cremallera de dirección", "Fuelles de la cremallera", "Eje del piñón", "Barra estabilizadora delantera", "Brazo inferior", "Mangueta"),
    "Barra estabilizadora delantera": ("Eje del piñón", "Barras de dirección", "Fuelles de la cremallera", "Mangueta", "Brazo inferior", "Terminales de dirección", "Coilover delantero: base con orejas"),
    "Barras de dirección": ("Brazo inferior", "Mangueta"), "Terminales de dirección": ("Mangueta", "Brazo inferior"),
    "Brazo superior": ("Coilover trasero: base con ojo", "Coilover trasero: cuerpo roscado", "Coilover trasero: contratuerca de la base", "Travesaño trasero", "Brazo tirado", "Barra estabilizadora trasera"),
    "Barra estabilizadora trasera": ("Travesaño trasero", "Brazo tirado", "Bieleta auxiliar", "Coilover trasero: base con ojo"),
    "Brazo inferior trasero": ("Travesaño trasero", "Brazo tirado", "Bieleta auxiliar"), "Bieleta auxiliar": ("Travesaño trasero", "Brazo tirado"),
    "Coilover delantero: muelle": ("Coilover delantero: fuelle", "Coilover delantero: cuerpo roscado"), "Coilover trasero: muelle": ("Coilover trasero: fuelle", "Coilover trasero: cuerpo roscado"),
    "Latiguillos": ("Disco delantero", "Disco trasero", "Coilover delantero: base con orejas", "Coilover trasero: muelle", "Coilover trasero: base con ojo"),
    "Coilover delantero: placa base": ("Coilover delantero: asiento superior", "Coilover delantero: tuerca del vástago"), "Coilover delantero: carro de caída": ("Coilover delantero: asiento superior", "Coilover delantero: placa base"), "Cables del ABS": ("Disco delantero", "Coilover delantero: base con orejas", "Coilover trasero: base con ojo"),
}


def comprobar():
    """Medidas del manual contra el modelo, y piezas que no pueden tocarse. Devuelve los fallos."""
    caja_de = lambda n: (lambda v: (v.min(0), v.max(0)))(np.concatenate([m[0] for m in PIEZAS[n][2]]))
    mal = []
    def mide(que, sale, espera, tol):
        print(f"  {que}: {sale:.1f} (manual {espera:g})")
        if abs(sale - espera) > tol:
            mal.append(que)
    a, b = caja_de("Disco delantero der.")
    mide("grueso del disco delantero", 2 * (782 - a[1]), 24, .2)
    a, b = caja_de("Disco trasero der.")
    mide("grueso del disco trasero", 2 * (796 - a[1]), 18, .2)
    mide("batalla", HUBT[0] - HUB[0], 2470, .5)
    pr, ar = ROTULA, TORRE
    mide("avance en grados", math.degrees(math.atan2(ar[0] - pr[0], ar[2] - pr[2])), 3 + 55 / 60, .5)
    for nom, args in (("delantero", (12, 180, 12, 62, 4020)), ("trasero", (8, 180, 11, 62, 2770))):
        n, l = muelle_de(*args)
        cerrado = (n + 1.6) * args[2]
        print(f"  muelle {nom}: {n:.2f} espiras activas, {l:.0f} mm con el coche en el suelo, {cerrado:.0f} mm cerrado")
        if l - cerrado < 40:
            mal.append("recorrido del muelle " + nom)
    arbol = {}
    def malla_de(n):
        if n not in arbol:
            V, C = unir(*PIEZAS[n][2], *PIEZAS.get(n + ATRAS, (0, 0, []))[2])
            arbol[n] = BVHTree.FromPolygons(V.tolist(), [t for c in C for t in c.tolist()])
        return arbol[n]
    for a, otras in LIBRES.items():
        for b in otras:
            n = [q if q in PIEZAS else q + " der." for q in (a, b)]
            if malla_de(n[0]).overlap(malla_de(n[1])):
                mal.append(f"{a} choca con {b}")
    return mal


# ---------- escena ----------
def materiales():
    m = e.material
    return {"negro": m("pintura", "#24262a", Roughness=.42, variacion=.4), "hierro": m("metal", "#77746f", relieve=.18, grano=900, Roughness=.55), "acero": m("acero"), "zinc": m("metal", "#c9c4b4", Roughness=.34, variacion=.3),
            "aluminio": m("aluminio", "#d8dadd"), "cromo": m("cromo"), "champan": m("aluminio", "#dccfbb", Roughness=.33), "bicromatado": m("metal", "#cfc391", Roughness=.33), "negro_anodizado": m("metal", "#2f3237", Roughness=.36), "muelle": m("pintura_auto", "#0c0c0e", Metallic=0, Roughness=.22),
            "goma": m("goma"), "uretano": m("mate", "#d8b446"), "disco": m("metal_cepillado", "#b9babd", Roughness=.34), "pinza": m("metal", "#a59a7c", relieve=.1, grano=700, Roughness=.5), "ferodo": m("mate", "#4a4440", relieve=.4, grano=1200),
            "plastico": m("plastico", "#202124")}


def a_blender(nombre, mallas, mat):
    V, C = unir(*mallas)
    d = bpy.data.meshes.new(nombre)
    tam = np.concatenate([np.full(len(c), c.shape[1]) for c in C])
    d.vertices.add(len(V))
    d.vertices.foreach_set("co", (V / 1000).astype(np.float32).ravel())
    d.loops.add(int(tam.sum()))
    d.loops.foreach_set("vertex_index", np.concatenate([c.ravel() for c in C]).astype(np.int32))
    d.polygons.add(len(tam))
    d.polygons.foreach_set("loop_start", np.r_[0, np.cumsum(tam)[:-1]].astype(np.int32))
    d.update(calc_edges=True)
    d.validate()
    d.materials.append(mat)
    d.shade_smooth()
    d.set_sharp_from_angle(angle=math.radians(32))
    o = bpy.data.objects.new(nombre, d)
    bpy.context.collection.objects.link(o)
    return o


def escena(solo=None):
    e.nueva()
    mats = materiales()
    return {n: a_blender(n, ms, mats[m]) for n, (m, conj, ms) in PIEZAS.items() if solo is None or solo(n, conj)}


def todo():
    delante()
    detras()
    return PIEZAS


def vista(sal, muestras, nombre):
    solo, desde, lente, aire, tam, cerca = VISTAS[nombre]
    objs = escena(solo)
    if nombre == "despiece":
        despiece(objs)
    if nombre == "montada":
        import chasis_3000gt as ch
        ch.todo()
        chapa = e.material("pintura", "#c9cdd2", Roughness=.4)
        chapa.node_tree.nodes["Principled BSDF"].inputs["Alpha"].default_value = .16
        for n, (V, F, g) in ch.PIEZAS.items():
            a_blender("chasis " + n, [(V, [F])], chapa)
    e.estudio("#8d949c", tema="metal")
    foco = [o for n, o in objs.items() if cerca and cerca(n)] or None
    e.camara(desde, foco, lente, aire, tam=tam)
    ruta = Path(sal) / f"suspension_{nombre}.png"
    e.render(ruta, muestras)
    print(nombre, e.revisar(ruta) or "sin defectos medidos")


def despiece(objs):
    """Separa las piezas del coilover delantero derecho a lo largo de su eje."""
    u = eje_delantero()
    orden = ("mando de dureza", "casquillo del mando", "tuerca del vástago", "espárragos", "placa base", "anillo de retención", "rótula superior", "carro de caída", "separadores", "rodamiento axial", "asiento superior", "tope de goma", "fuelle", "muelle", "asiento inferior",
             "collarín de ajuste", "contratuerca", "vástago", "tapón del cuerpo", "cuerpo roscado", "contratuerca de la base", "base con orejas")
    s, sitio, tumba = 0., {}, Vector(u).rotation_difference((1, 0, 0)).to_matrix().to_4x4()
    for n in orden:
        o = objs[f"Coilover delantero: {n} der."]
        v = np.empty(len(o.data.vertices) * 3, np.float32)
        o.data.vertices.foreach_get("co", v)
        t = (v.reshape(-1, 3) * 1000 - TORRE) @ u
        sitio[o] = Matrix.Translation(u * (s - t.min()) / 1000)
        s += t.max() - t.min() + 16
    sitio[objs["Coilover delantero: fundas del muelle der."]] = sitio[objs["Coilover delantero: muelle der."]]
    for o in objs.values():       # tumbado, para que quepa a lo ancho
        o.matrix_world = tumba @ sitio.get(o, Matrix())


EJE = lambda cual: lambda n, conj: cual in conj
COIL = lambda cual: lambda n: n.startswith("Coilover " + cual) and n.endswith("izq.")
DESPIECE = lambda n, conj: n.startswith("Coilover delantero") and n.endswith("der.")
# piezas que salen, dirección de la cámara (desde -y: el fondo del estudio está en +y), lente, aire, tamaño, piezas que encuadra
VISTAS = {
    "general": (None, (-.75, -1, .5), 60, .66, (2560, 1300), None),
    "delantera": (EJE("delanter"), (-1, -.75, .3), 70, .72, (2400, 1500), None),
    "trasera": (EJE("traser"), (.8, -.9, .4), 70, .72, (2400, 1500), None),
    "coilover_delantero": (EJE("delanter"), (-1, -.6, .22), 85, 1.02, (1500, 1900), COIL("delantero")),
    "coilover_trasero": (EJE("traser"), (-1, -.6, .2), 85, 1.02, (1500, 1900), COIL("trasero")),
    "despiece": (DESPIECE, (0, -1, .3), 85, .345, (3000, 900), None),
    "montada": (None, (-.8, -1, .4), 60, .66, (2560, 1400), None),
}


ACERO = ("negro", "muelle", "cromo", "disco", "ferodo")     # para 3D Builds, donde la pintura saldría como plástico


def exporta(sal, grupos):
    """Diseño de 3D Builds con esas piezas, {nombre: [material, mallas]}, aligeradas; devuelve {nombre: el que llevan allí}."""
    import builds3d
    e.nueva()
    mats, objs = materiales(), {}
    for n, (mat, mallas) in grupos.items():
        o = objs[n] = a_blender(n, mallas, mats[mat])
        b = bmesh.new()       # allí una costura sin soldar o una cara al revés sale hueca; aquí el render no lo nota
        b.from_mesh(o.data)
        bmesh.ops.remove_doubles(b, verts=b.verts, dist=2e-6)
        bmesh.ops.recalc_face_normals(b, faces=b.faces)
        b.to_mesh(o.data)
        b.free()
        o.data.calc_loop_triangles()
        t = len(o.data.loop_triangles)
        o.modifiers.new("Aligera", "DECIMATE").ratio = min(1, max(1200, 1.1 * t ** .75) / t)
    archivos = builds3d.llevar(Path(sal) / "project", objs, "Suspensión 3000GT SL 1994 con coilovers")
    alli = dict(zip(objs, re.findall(r'part\("(\w+)\.part"\)', (Path(sal) / "project/main.asm.txt").read_text(encoding="utf-8"))))
    for o, a in alli.items():
        if grupos[o][0] in ACERO:
            f = Path(sal) / f"project/{a}.part.txt"
            f.write_text(re.sub(r'material .*', 'material "Steel" (density: 7850 kg/m3)', f.read_text(encoding="utf-8"), count=1), encoding="utf-8")
    assert len(archivos) <= 490, len(archivos)       # allí caben 512
    print("3D Builds:", len(objs), "piezas,", len(archivos), "archivos,", sum(f.stat().st_size for f in archivos) // 1_000_000, "MB")
    return alli


if __name__ == "__main__":
    sal, muestras, vistas = Path(sys.argv[1]), int((sys.argv[2:] or [96])[0]), sys.argv[3:] or list(VISTAS)
    todo()
    fallos = comprobar()
    print("piezas", len(PIEZAS), "· caras", sum(len(c) for p in PIEZAS.values() for m in p[2] for c in m[1]))
    assert not fallos, fallos
    for v in vistas:
        vista(sal, muestras, v)
