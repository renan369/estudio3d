"""Recorrido de la suspensión del 3000GT SL (`suspension_3000gt.py`): sube y baja las ruedas y busca piezas que choquen.

Cada pieza va en un grupo rígido (C carrocería, K mangueta, L brazo...). Los puntos de giro son los del modelo; los bujes giran sin
esfuerzo y el del brazo tirado cede, porque ese eje trasero solo se mueve gracias a él. Recorrido: hacia arriba, hasta que el cuerpo toca
el tope de goma (`TOPE`) y 15 mm más con el tope aplastado; hacia abajo, hasta que el muelle queda suelto.
Límites: rueda recta, sin llanta ni neumático (el modelo no los lleva), sin holguras ni flexión de las piezas, y mangueras aproximadas.

    ~/.venv3d/bin/python recorrido_3000gt.py [CARPETA]      # tarda unos minutos; sale con error si algo choca
    Con CARPETA (nueva), deja allí el diseño de 3D Builds con la pestaña que mueve la suspensión.
"""
import re
import sys
from functools import lru_cache

import numpy as np
from scipy.optimize import brentq, least_squares
from scipy.spatial.transform import Rotation

import suspension_3000gt as s         # trae bpy, que va antes que mathutils
from subchasis_3000gt import CREMALLERA
from mathutils.bvhtree import BVHTree
from suspension_3000gt import A, ASI_EX, ASI_IN, ATRAS, DIR, HUB, HUBT, INF_EX, INF_IN, OJO, PIV1, PIV2, ROTULA, SUP_EX, SUP_IN, TIRADO, TORRE, TORRET

TOPE = {"d": 48.6, "t": 46.6}       # mm de vástago hasta el tope: del asiento, el tope y el tapón de `coilover`
MUELLE = {"d": (12, 180, 12, 62, 4020), "t": (8, 180, 11, 62, 2770)}
APLASTA = 15
CREMALLERA = A([CREMALLERA[0], 318., CREMALLERA[1]])      # giro interior de la barra de dirección
TIRA = (DIR - (4, 34, 0) - CREMALLERA) / np.linalg.norm(DIR - (4, 34, 0) - CREMALLERA)      # a lo largo de esa barra
BARRA = {"d": (A([s.XB, 0, 148]), s.BIELETA_D + (0, 0, 62), s.BIELETA_D), "t": (A([2006.2, 0, 181]), s.BIELETA + (0, 0, 72), s.BIELETA)}   # eje, ojo y otra punta de la bieleta
APOYO = {"d": 434, "t": 297}        # y de las gomas de cada barra
I3 = np.eye(3)


# ---------- cinemática (lado derecho). Una pose es {grupo: (giro 3x3, traslación)}: p' = R p + t ----------
def largo(v):
    return float(np.linalg.norm(v))


def gira(R, centro, a=None):
    """Giro R alrededor de `centro`, que acaba en `a`."""
    return R, (centro if a is None else a) - R @ centro


def alinea(a, b, a2, b2):
    """La pieza que iba de a a b va ahora de a2 hacia b2, con el giro más corto."""
    u, v = (b - a) / largo(b - a), (b2 - a2) / largo(b2 - a2)
    w = np.cross(u, v)
    k = largo(w)
    R = Rotation.from_rotvec(w / k * np.arctan2(k, u @ v)).as_matrix() if k > 1e-12 else I3
    return gira(R, a, a2)


def va(pose, p):
    return pose[0] @ p + pose[1]


def barra(eje, punta, base, base2):
    """(ángulo de la estabilizadora, su ojo, mm que le faltan a la bieleta para llegar)."""
    L = largo(punta - base)
    en = lambda f: va(gira(Rotation.from_rotvec([0, f, 0]).as_matrix(), eje), punta)
    f = float(least_squares(lambda f: largo(en(f[0]) - base2) - L, [0.], x_scale=.1, bounds=(-.7, .7), xtol=1e-12, ftol=1e-12).x[0])
    return f, en(f), abs(largo(en(f) - base2) - L)


@lru_cache(None)
def delantero(z):
    """Pose del eje delantero con la rueda `z` mm más arriba."""
    u = s.eje_delantero()
    ej = (PIV1 - PIV2) / largo(PIV1 - PIV2)
    pie = ROTULA + u * 0
    def poses(q):
        L = gira(Rotation.from_rotvec(ej * q[0]).as_matrix(), PIV1)
        return L, gira(Rotation.from_rotvec(q[1:]).as_matrix(), pie, va(L, ROTULA))
    def f(q):
        _, K = poses(q)
        v = TORRE - va(K, TORRE)                 # la torre sigue en el eje del coilover
        w = K[0] @ u
        return [*(v - w * (v @ w)), largo(va(K, DIR) - CREMALLERA) - largo(DIR - CREMALLERA), va(K, HUB)[2] - HUB[2] - z]
    r = least_squares(f, [0, 0, 0, 0], x_scale=[.1, .02, .02, .02], xtol=1e-13, ftol=1e-13)
    assert np.abs(r.fun).max() < 1e-3, ("no llega", z, r.fun)
    L, K = poses(r.x)
    eje, punta, base = BARRA["d"]
    fi, p2, falta = barra(eje, punta, base, va(L, base))
    return {"C": (I3, np.zeros(3)), "L": L, "K": K, "V": alinea(TORRE, TORRE + u, TORRE, TORRE + K[0] @ u), "T": alinea(CREMALLERA, DIR, CREMALLERA, va(K, DIR)),
            "I": alinea(base, punta, va(L, base), p2), "barra": fi, "falta": falta, "vastago": float((TORRE - va(K, TORRE)) @ (K[0] @ u)), "buje": 0.}


@lru_cache(None)
def trasero(z):
    """Pose del eje trasero. Buje tirado más tres brazos no dejan ningún movimiento libre: cede el buje, lo menos posible."""
    pares = ((SUP_IN, SUP_EX), (INF_IN, INF_EX), (ASI_IN, ASI_EX))
    K_ = lambda q: gira(Rotation.from_rotvec(q[3:]).as_matrix(), TIRADO, TIRADO + q[:3])
    def f(q):
        K = K_(q)
        return [*[1e3 * (largo(va(K, b) - a) - largo(b - a)) for a, b in pares], 1e3 * (va(K, HUBT)[2] - HUBT[2] - z), *q[:3]]
    r = least_squares(f, np.zeros(6), x_scale=[1, 1, 1, .02, .02, .02], xtol=1e-13, ftol=1e-13)
    assert np.abs(r.fun[:4]).max() < 5, ("no llega", z, r.fun)
    K = K_(r.x)
    ojo = va(K, OJO)
    baja = alinea(TORRET, OJO, TORRET, ojo)
    eje, punta, base = BARRA["t"]
    fi, p2, falta = barra(eje, punta, base, va(K, base))
    return {"C": (I3, np.zeros(3)), "K": K, "V": baja, "D": (baja[0], ojo - baja[0] @ OJO), "S": alinea(*pares[0], SUP_IN, va(K, SUP_EX)), "N": alinea(*pares[1], INF_IN, va(K, INF_EX)),
            "U": alinea(*pares[2], ASI_IN, va(K, ASI_EX)), "I": alinea(base, punta, va(K, base), p2), "barra": fi, "falta": falta, "vastago": largo(OJO - TORRET) - largo(ojo - TORRET), "buje": largo(r.x[:3])}


EJES = {"d": delantero, "t": trasero}


def rueda(eje, vastago):
    """Altura de la rueda a la que el vástago ha entrado esos mm."""
    return brentq(lambda z: EJES[eje](z)["vastago"] - vastago, -110, 130, xtol=1e-3)


def suelto(eje):
    """mm que puede salir el vástago antes de que el muelle quede suelto."""
    return MUELLE[eje][1] - s.muelle_de(*MUELLE[eje])[1]


def alineacion(eje, z):
    """(caída, convergencia) en grados respecto al reposo; positivas: rueda abierta por arriba y cerrada por delante."""
    n = EJES[eje](z)["K"][0] @ A([0, 1., 0])
    return np.degrees(np.arcsin(-n[2])), np.degrees(np.arctan2(n[0], n[1])) * -1


# ---------- a qué grupo va cada malla ----------
VASTAGO = "vástago|rótula superior|separadores|casquillo superior|tuerca del vástago|mando|asiento superior|rodamiento axial|tope de goma|arandela superior"
CUERPO = "cuerpo roscado|tapón|asiento inferior|collarín|contratuerca|base con"
FIJO = "Travesaño|anillo de ret|placa |carro de|espárragos$|buje superior|Bridas|Gomas de|Abrazadera|Cremallera|Caja del|Eje del|Tuberías|Silleta"


SUBCHASIS = set()                   # sus piezas, sin lado; las pone `mallas`


def grupo(nombre, eje, c):
    """Grupo de una malla por su nombre y, en lo menudo, por el centro `c` de su caja en el lado derecho. En minúscula, las que se deforman."""
    n = nombre.replace(ATRAS, "")
    if n in SUBCHASIS:
        return "C"
    if re.search("Coilover.*(muelle|fuelle)", n):
        return "muelle"
    if re.match("Latiguillos$|Cables del ABS", n):
        return "manguera"
    if re.match("Barra estab", n):
        return "barra"
    if re.match("Fuelles de la crem", n) or n.startswith("Torni") and largo(c - CREMALLERA - 71 * TIRA) < 9:
        return "fuelle"
    if re.search(FIJO, n):
        return "C"
    if n.startswith("Coilover") and re.search(VASTAGO, n):
        return "V"
    if re.search(CUERPO, n):
        return "K" if eje == "d" else "D"
    cerca = lambda q, d=26: largo(c - q) < d
    if n.startswith("Torni"):                    # el aro de cada guardapolvo va con la caja de la rótula
        for g, q, h in (("L", ROTULA, (0, 0, 1)), ("T", DIR, (0, 0, 1))) if eje == "d" else (("S", SUP_EX, (0, 0, -1)), ("N", INF_EX, (-1, 0, 0)), ("U", ASI_EX, (1, 0, 0))):
            if largo(c - q - 13.6 * A(h)) < 2:
                return g
    if eje == "d":
        if re.match("Brazo inf", n) or n.startswith("Tapas de rótula"):
            return "L"
        if re.match("Barras de dir|Terminales", n) or n.startswith("Torni") and largo(c - DIR + (4, 34, 0) + 41 * TIRA) < 6:
            return "T"
        if n.startswith("Bieletas") or n.startswith("Guarda") and c[1] < 650:
            return "I"
        if re.match("Torni|Bujes|Casq|Camisas", n):
            if n.startswith("Camisas") or cerca(s.BIELETA_D - (29, 0, 0)) or not n.startswith("Bujes") and (cerca(PIV2 + (41, 0, 0), 5) or cerca(PIV2 + (4, 0, 0), 5)):
                return "L"
            return "B" if cerca(s.BIELETA_D + (-24, 0, 62)) else "C" if c[2] > 600 or c[1] < 560 else "K"
        return "K"
    if n in ("Brazo superior", "Brazo inferior trasero", "Bieleta auxiliar"):
        return {"Brazo superior": "S", "Brazo inferior trasero": "N", "Bieleta auxiliar": "U"}[n]
    if n.startswith("Bieletas") or n.startswith("Bujes") and cerca(s.BIELETA, 40) or n.startswith("Torni") and cerca(s.BIELETA, 40):
        return "I"
    if n.startswith("Tapas de rótula"):
        return "S" if c[2] > 200 else "N" if c[0] > 2150 else "U"
    if n.startswith("Camisas"):
        return next(g for g, q in (("D", OJO), ("K", TIRADO), ("S", SUP_IN), ("N", INF_IN), ("U", ASI_IN)) if cerca(q))
    if re.match("Torni|Bujes|Casq", n):
        return "C" if c[1] < 420 or abs(c[0] - TIRADO[0]) < 60 else "D" if n.startswith("Bujes") else "K"
    return "K"


def suave(t):
    t = np.clip(t, 0, 1)
    return t * t * (3 - 2 * t)


def mueve(nombre, eje, g, V, pose, otra=None, lado=1):
    """Vértices de una malla en esa pose. `lado` -1: la izquierda, que se resuelve reflejada. `otra`: la pose del otro lado, para la barra."""
    if g == "C":
        return V
    esp = A([1, lado, 1.])
    V = V * esp
    if g in pose and g != "barra":
        V = V @ pose[g][0].T + pose[g][1]
    elif g in ("barra", "B"):                    # los dos brazos giran cada uno lo suyo y el tramo central se retuerce
        o, f1, f2 = BARRA[eje][0], pose["barra"], (otra or pose)["barra"]
        f = f2 + (f1 - f2) * np.clip((V[:, 1] + APOYO[eje]) / (2 * APOYO[eje]), 0, 1)
        q, c, k = V - o, np.cos(f), np.sin(f)
        V = np.c_[c * q[:, 0] + k * q[:, 2], q[:, 1], c * q[:, 2] - k * q[:, 0]] + o
    else:
        if g == "muelle":
            alto, bajo = (TORRE, TORRE + s.eje_delantero()) if eje == "d" else (TORRET, TORRET + (OJO - TORRET) / largo(OJO - TORRET))
            q = (V - alto) @ (bajo - alto)
            abajo, w = pose["K" if eje == "d" else "D"], None
            if "muelle" in nombre:               # se rehace con su largo nuevo: aplastarlo dejaría el hilo ovalado
                k, l0, hilo, d, carga = MUELLE[eje]
                n, l = s.muelle_de(*MUELLE[eje])
                s0 = 44 if eje == "d" else 46
                u = bajo - alto
                xl = A([0, 1., 0]) - u * u[1] if eje == "d" else A([1., 0, 0]) - u * u[0]
                hace = lambda L: s.unir(*[s.muelle(d, hilo, L, n, funda=f) for f in ((1.15, 1.95), (n + 1.6 - 1.95, n + 1.6 - 1.15))]) if "fundas" in nombre else s.muelle(d, hilo, L, n)
                M = s.mover(hace(min(l - pose["vastago"], l0)), alto + u * (s0 + l), -u, xl)[0]
                assert len(M) == len(V), nombre
                V = M @ abajo[0].T + abajo[1]
                return V * esp
            w = np.clip((q - q.min()) / np.ptp(q), 0, 1)
            a, b = pose["V"], abajo
        elif g == "fuelle":
            a, b, w = pose["C"], pose["T"], np.clip(((V - CREMALLERA) @ TIRA - 4) / 138, 0, 1)
        else:                                    # manguera: un extremo con la rueda y el otro con la carrocería
            a, b = pose["C"], pose["K"]
            if eje == "d":
                z0 = 345.
                w = 1 - suave((V[:, 2] - z0) / (V[:, 2].max() - z0))
            else:
                m = 10 if "ABS" in nombre else 16
                i = np.minimum(np.arange(len(V)) // m, (len(V) - 2) // m - 1).astype(float)
                i[-2] = 0
                k = .8 if m == 10 else .55       # el cable del ABS sigue al brazo hasta cerca de su giro
                w = 1 - suave((i / i.max() - k) / (1 - k))
        w = w[:, None]
        V = (V @ a[0].T + a[1]) * (1 - w) + (V @ b[0].T + b[1]) * w
    return V * esp


def mallas(eje, lados=(1,)):
    """[(nombre, material, grupo, lado, vértices, caras)] de un eje; las centrales, con lado 1."""
    r = []
    SUBCHASIS.update(re.sub(" (der|izq)[.]", "", n) for n in s.SUBPIEZAS)
    for n, (mat, conj, ms) in s.PIEZAS.items():
        if ("tras" in conj.split()[-1]) != (eje == "t"):
            continue
        lado = -1 if " izq." in n else 1
        if lado not in lados:
            continue
        limpio = n.replace(" der.", "").replace(" izq.", "")
        for V, C in ms:
            c = (V.min(0) + V.max(0)) / 2 * (1, lado, 1)
            r.append((limpio, mat, grupo(limpio, eje, c), lado, V, C))
    return r


# ---------- choques ----------
BLANDAS = re.compile("goma|fuelle|Fuelle|Guardapolvos|Gomas|Retenes|Capuchones|buje superior")      # se deforman: que toquen no es un choque


def choques(eje, alturas, balanceo=(), lado=1):
    """Pares de piezas de grupos distintos que se tocan en alguna altura y no en reposo, {par: [(altura, punto)]}, y los que ya se tocaban: los encajes."""
    piezas = {}
    for n, _, g, l, V, C in mallas(eje, (1, -1)):
        if BLANDAS.search(n) or l != lado and g not in ("C", "barra"):
            continue
        piezas.setdefault((n, g), []).append((V, C))
    piezas = {k: (s.unir(*v)[0], [t for c in s.unir(*v)[1] for t in c.tolist()]) for k, v in piezas.items()}
    def mira(pose, otra=None):
        X = {k: mueve(k[0], eje, k[1], V, pose, otra, lado) for k, (V, _) in piezas.items()}
        cj, arbol, pares = {k: (v.min(0), v.max(0)) for k, v in X.items()}, {}, {}
        ks = list(piezas)
        def de(k):
            if k not in arbol:
                arbol[k] = quietas.get(k) or BVHTree.FromPolygons(X[k].tolist(), piezas[k][1])
                if k[1] == "C":
                    quietas[k] = arbol[k]
            return arbol[k]
        for i, a in enumerate(ks):
            for b in ks[i + 1:]:
                if a[1] != b[1] and (cj[a][0] < cj[b][1]).all() and (cj[b][0] < cj[a][1]).all():
                    toca = de(a).overlap(de(b))
                    if toca:
                        pares[a, b] = X[a][piezas[a][1][toca[len(toca) // 2][0]][0]].round().astype(int).tolist()
        return pares
    quietas = {}
    pose = EJES[eje]
    base, malos = mira(pose(0.)), {}
    for z in alturas:
        for p, d in mira(pose(z)).items():
            if p not in base:
                malos.setdefault(p, []).append((round(z), d))
    for z, z2 in balanceo:
        for p, d in mira(pose(z), pose(z2)).items():
            if p not in base:
                malos.setdefault(p, []).append(((round(z), round(z2)), d))
    return malos, base


def prueba(eje):
    """Imprime el recorrido y los choques de un eje; devuelve los choques."""
    pose = EJES[eje]
    assert abs(pose(0.)["vastago"]) < 1e-3 and largo(pose(0.)["K"][1]) < 1e-3
    abajo, tope, golpe = (rueda(eje, v) for v in (-suelto(eje), TOPE[eje], TOPE[eje] + APLASTA))
    print(f"{'delantero' if eje == 'd' else 'trasero'}: la rueda baja {-abajo:.0f} mm y sube {tope:.0f} hasta el tope ({golpe:.0f} aplastándolo)")
    for z in (abajo, tope, golpe):
        c, k = alineacion(eje, z)
        print(f"  a {z:+.0f} mm: caída {c:+.2f}°, convergencia {k:+.2f}°, el buje tirado cede {pose(z)['buje']:.1f} mm, estabilizadora {np.degrees(pose(z)['barra']):+.0f}°")
        assert pose(z)["falta"] < .01, f"la bieleta de la estabilizadora no llega: faltan {pose(z)['falta']:.0f} mm"
    pasos = [*np.linspace(abajo, 0, 4)[:-1], *np.linspace(0, tope, 5)[1:], golpe], [(tope, abajo), (abajo, tope)]
    malos, base = choques(eje, *pasos)
    malos.update(choques(eje, *pasos, lado=-1)[0])          # el subchasis no es simétrico
    for (a, b), z in sorted(malos.items(), key=str):
        print(f"  CHOCA {a[0]} [{a[1]}] con {b[0]} [{b[1]}] a {z}")
    return malos, base


# ---------- 3D Builds ----------
CONJUNTO = {"K": ("mangueta", "brazo tirado"), "L": ("brazo inferior",) * 2, "V": ("vástago",) * 2, "D": ("coilover",) * 2, "T": ("dirección",) * 2, "I": ("bieleta",) * 2,
            "S": ("brazo superior",) * 2, "N": ("brazo inferior",) * 2, "U": ("bieleta auxiliar",) * 2, "barra": ("estabilizadora",) * 2, "C": ("carrocería",) * 2}
ALTURAS = np.linspace(-36, 50, 21)
TRAMO = .125                        # vuelta de cada tramo de muelle
CON_ROSCA = "Torni|Espárr|espárr|cuerpo roscado|mando|Bieletas|Barras de dir|vástago"       # reflejada, la rosca saldría a izquierdas


def refleja(pose, lado):
    E = np.diag([1., lado, 1.])
    return E @ pose[0] @ E, E @ pose[1]


def muelle_step(ruta, eje):
    """El muelle como STEP en sus ejes (z = 0 abajo), un sólido por tramo, para que allí se pueda cerrar; devuelve lo que baja cada tramo
    por mm de carrera."""
    import build123d as bd
    n, l = s.muelle_de(*MUELLE[eje])
    _, _, hilo, d, _ = MUELLE[eje]
    t, P = s.espiral(d, hilo, l, n)
    baja = P[:, 2] - s.espiral(d, hilo, l - 1, n)[1][:, 2]
    i = np.linspace(0, len(t) - 1, round(t[-1] / TRAMO) + 1).round().astype(int)
    caja, piezas = bd.Box(200, 200, l, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN)), []
    for k, (a, b) in enumerate(zip(i, i[1:])):
        linea = bd.Spline(*map(tuple, P[np.linspace(a, b, 5).round().astype(int)]))
        x = bd.sweep(bd.Plane(origin=linea @ 0, z_dir=linea % 0) * bd.Circle(hilo / 2), path=linea)
        x = (x & caja if k * TRAMO < .8 or (len(i) - 2 - k) * TRAMO < .8 else x).solids()[0]        # extremos rectificados
        x.label, x.color = f"tramo_{k}", bd.Color(.05, .05, .055)
        piezas.append(x)
    bd.export_step(bd.Compound(label="muelle", children=piezas), str(ruta))
    return (baja[i[1:]] + baja[i[:-1]]) / 2


def exporta(sal):
    """Diseño de 3D Builds con la pestaña «Mover suspensión»; deja las tablas en `sal`/tablas.json, para `tab.packTables`.
    Allí solo se mueven piezas rígidas y caben 40 movimientos: los muelles van en tramos que siguen a la carrera del amortiguador, y
    fuelles y mangueras se ocultan en esa pestaña."""
    import json
    from collections import Counter
    from pathlib import Path
    sal, piezas = Path(sal), {}
    for eje in "dt":
        for n, mat, g, lado, V, C in mallas(eje, (1, -1)):
            if re.search("Coilover.*: muelle$", n):
                continue
            g = {"B": "barra", "fuelle": "T"}.get(g, g)
            if n in SUBCHASIS and sum(len(c) for c in C) < 30_000:     # lo menudo del subchasis, junto: no caben tantos archivos
                n = f"Subchasis {'delantero' if eje == 'd' else 'trasero'}: {mat}"
            piezas.setdefault((eje, g, 0 if g in ("C", "barra") else lado, mat, n), []).append((V, C))
    veces = Counter((n, lado) for _, _, lado, _, n in piezas)
    otro = {(n, mat): g for _, g, _, mat, n in piezas if any(k[1] == g and k[4] == n and k[3] < mat for k in piezas)}     # la misma en dos materiales
    grupos, de, espejos = {}, {}, {}
    for (eje, g, lado, mat, n), ms in piezas.items():
        base = n if veces[n, lado] == 1 else f"{n} ({CONJUNTO[g][eje == 't']})"
        if (n, mat) in otro and otro[n, mat] == g:
            base += f", {mat}"
        rosca = re.search(CON_ROSCA, n)
        r = f"{base} {'der.' if lado > 0 else 'izq.'}" if lado and (rosca or lado < 0 or veces[n, 0]) else base
        assert r not in de, r
        de[r] = eje, g, lado
        if lado < 0 and not rosca:
            espejos[r] = r.replace(" izq.", " der.") if veces[n, 0] else base
        else:
            grupos[r] = [mat, ms]
    alli = s.exporta(sal, grupos)
    P, asm = sal / "project", sal / "project/main.asm.txt"
    t, primera = asm.read_text(encoding="utf-8").rstrip().removesuffix("}"), next(iter(alli.values()))
    for r, otra in espejos.items():             # la izquierda, con los archivos de la derecha
        alli[r] = alli[otra].removesuffix("_der") + "_izq"
        t += f'  use {alli[r]} = part("{alli[otra]}.part", mirror: xz)\n  joint une_{alli[r]} = fixed({primera}.base, {alli[r]}.base, same_way: true)\n'
    moviles = {}                                # {(eje, grupo, lado): (piezas de allí, cajas)}
    for r, (eje, g, lado) in de.items():
        if g not in ("C", "muelle", "manguera"):
            V = np.concatenate([m[0] for m in grupos[espejos.get(r, r)][1]])
            q = moviles.setdefault((eje, g, lado), ([], []))
            q[0].append(alli[r])
            q[1].extend([V.min(0), V.max(0)] if r in grupos else [V.min(0) * (1, -1, 1), V.max(0) * (1, -1, 1)])
    vars_ = {}
    for eje in "dt":
        m = f"muelle_{('delantero', 'trasero')[eje == 't']}"
        baja = muelle_step(P / f"{m}.step.txt", eje)
        n, l = s.muelle_de(*MUELLE[eje])
        alto, u, s0 = (TORRE, s.eje_delantero(), 44) if eje == "d" else (TORRET, (OJO - TORRET) / largo(OJO - TORRET), 46)
        x = A([0, 1., 0]) - u * u[1] if eje == "d" else A([1., 0, 0]) - u * u[0]
        mm = lambda v: "[" + ", ".join(f"{k:.4f} mm" for k in v) + "]"
        for lado in (1, -1):
            E, c = A([1, lado, 1.]), "der" if lado > 0 else "izq"
            t += f"  frame pie_{m}_{c} = place(origin: {mm((alto + u * (s0 + l)) * E)}, z: {(-u * E).round(7).tolist()}, x: {(x * E).round(7).tolist()})\n"
            manda = f"carrera_{m}_{c}"
            for i in range(len(baja) - 1, -1, -1):          # manda el tramo de arriba, que baja casi toda la carrera
                k = f"{m}_{c}_{i}"
                sigue = f"follows: {manda}, ratio: {baja[i] / baja[-1]:.6f}, " if i < len(baja) - 1 else "limit: -75..60 mm, "
                une, sigue = ("prismatic", sigue) if baja[i] / baja[-1] > .002 else ("fixed", "")          # la espira apoyada no baja
                t += f'  use {k} = assembly("{m}.step", only: [tramo_{i}])\n  joint {manda if i == len(baja) - 1 else "une_" + k} = {une}(pie_{m}_{c}, {k}.world, {sigue}same_way: true)\n'
                moviles[eje, "K" if eje == "d" else "D", lado][0].append(k)
            vars_[manda] = f"-{baja[-1]:.6f} * carrera(q, {int(eje == 't')})"
    asm.write_text(t + "}\n", encoding="utf-8")
    baja, giros, moves, aparta = [], [], [], []
    for (eje, g, lado), (partes, pts) in moviles.items():
        pts = A(pts)
        c = (pts.min(0) + pts.max(0)) / 2
        poses = [EJES[eje](z) for z in ALTURAS]
        poses = [gira(Rotation.from_rotvec([0, p["barra"], 0]).as_matrix(), BARRA[eje][0]) if g == "barra" else refleja(p[g], lado) for p in poses]
        w = A([Rotation.from_matrix(R).as_rotvec() for R, _ in poses])
        a, b = np.linalg.svd(w)[2][:2]          # el eje de giro casi no cambia de dirección; donde se nota, un segundo giro
        radio = largo(np.ptp(pts, axis=0)) / 2
        falta = lambda q, R: Rotation.from_matrix(Rotation.from_rotvec(b * q[1]).as_matrix() @ Rotation.from_rotvec(a * q[0]).as_matrix() @ R.T).as_rotvec()
        doble = np.linalg.norm(w - np.outer(w @ a, a), axis=1).max() * radio > .8
        ang = A([least_squares(falta, [k @ a, k @ b], x_scale=.01, args=(R,)).x if doble else (k @ a, 0) for k, (R, _) in zip(w, poses)])
        aparta.append(max(np.linalg.norm(falta(q, R)) * radio for q, (R, _) in zip(ang, poses)))
        peor = max(aparta)
        d = [np.round(k, 4) for k in A([R @ c + d - c for R, d in poses]).T]
        for v, f in list(zip((a, b), np.degrees(ang).T))[:1 + doble]:
            moves.append({"parts": partes, "turn": f"giro(q, {len(giros)})", "axis": v.round(6).tolist(), "about": [f"{k:.3f} mm" for k in c]})
            giros.append(f)
        moves[-1]["by"] = [f"baja(q, {len(baja) + i})" for i in range(3)]
        baja += d
    print(f"movimientos: {len(moves)}, se apartan hasta {peor:.2f} mm; archivos: {len(list(P.iterdir()))}")
    assert len(moves) <= 40 and peor < 1
    dato = A([[*alineacion("d", z), *alineacion("t", z)] for z in ALTURAS]).T
    carrera = A([[EJES[e](z)["vastago"] for e in "dt"] for z in ALTURAS]).T
    tabla = lambda v, u: {"axes": [ALTURAS.tolist(), list(range(len(v)))], "values": np.round(A(v).T, 4).tolist(), "units": ["length (mm)", None, u]}
    (sal / "tablas.json").write_text(json.dumps({"baja": tabla(baja, "length (mm)"), "giro": tabla(giros, "angle (deg)"), "dato": tabla(dato, "angle (deg)"), "carrera": tabla(carrera, "length (mm)")}), encoding="utf-8")
    filas = [("Al tope, " + d, f"{{{TOPE[e]} mm - carrera(q, {i}) as length:0}}", "Lo que le falta al vástago para tocar el tope de goma.") for i, (e, d) in enumerate((("d", "delante"), ("t", "detrás")))]
    filas += [(f"{n}, {d}", f"{{dato(q, {2 * i + j}) as angle:2}}", "Cambio respecto al coche en el suelo. Positiva: la rueda se " + c) for i, d in enumerate(("delante", "detrás"))
              for j, (n, c) in enumerate((("Caída", "abre por arriba."), ("Convergencia", "cierra por delante.")))]
    (P / "mover_suspension.tab.txt").write_text(json.dumps({
        "title": "Mover suspensión", "about": "Subir y bajar las ruedas", "show": "model", "format": "4.162",
        "headline": "Rueda a {q as length:0}", "note": "Movimiento calculado con medidas en parte estimadas. Sin llanta ni neumático.", "look": [-1, -.8, .5],
        "hide": [a for r, a in alli.items() if de[r][1] in ("muelle", "manguera")], "let": vars_,
        "rows": [{"name": "Altura", "slider": "q", "range": [f"{ALTURAS[0]:.0f} mm", f"{ALTURAS[-1]:.0f} mm"], "start": "0 mm", "shownAs": "length", "loop": True},
                 *[{"name": n, "value": v, "note": c} for n, v, c in filas]],
        "moves": moves}, ensure_ascii=False), encoding="utf-8")


if __name__ == "__main__":
    s.todo()
    fallos = [prueba(e)[0] for e in "dt"]
    assert not any(fallos), "hay choques"
    print("sin choques en el recorrido")
    if sys.argv[1:]:
        exporta(sys.argv[1])
