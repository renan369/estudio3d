"""Choques del tren en marcha, sin huecos entre posturas: python choque_continuo.py motor.json carpeta_stl...
Avanza el cigüeñal solo lo que la distancia mínima permite (distancia / velocidad máxima), así que ningún contacto cabe entre dos pasos."""
import json
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import trimesh
from scipy.spatial import cKDTree

D, STL = json.load(open(sys.argv[1])), sys.argv[2:]
R = np.pi / 180
SEPARA = 0.8                                            # mm entre puntos de muestra

LEJOS = 10.0                                            # mm: más allá da igual cuánto


def puntos(n, quita=lambda p: np.zeros(len(p), bool)):
    m = trimesh.load(next(Path(s) / f"{n}.stl" for s in STL if (Path(s) / f"{n}.stl").exists()))
    p, _ = trimesh.sample.sample_surface(m, int(m.area / SEPARA ** 2 * 3), seed=1)
    return p[~quita(p)]


def valvula(l2):
    import base64
    q = next(p for p in D["piezas"] if p["tipo"] == "valvula" and p["v_l"] == l2)
    v = np.frombuffer(base64.b64decode(q["v"]), np.uint16).reshape(-1, 3) * q["paso"] + q["min"]
    f = np.frombuffer(base64.b64decode(q["f"]), np.uint16 if q["bits"] == 16 else np.uint32).reshape(-1, 3)
    m = trimesh.Trimesh(v, f)
    p, _ = trimesh.sample.sample_surface(m, int(m.area / SEPARA ** 2 * 3), seed=1)
    eje = np.array(D["ejes"][str(l2)])
    return p[p @ eje < (p @ eje).min() + 12]            # la cabeza


def rot(a, eje):
    c, s = np.cos(a), np.sin(a)
    return np.array([[1, 0, 0], [0, c, -s], [0, s, c]] if eje == "x" else [[c, -s, 0], [s, c, 0], [0, 0, 1]])


def pone(m, p):
    m = np.array(m)
    return p @ m[:, :3].T + m[:, 3]


def alza(l2, a):
    t, a = D["tabla"][str(l2)], a % 720
    i = int(a)
    return t[i][0] * (1 - a + i) + t[(i + 1) % 720][0] * (a - i)


def cinematica(n, l, g):
    fase = (l * 30 + 120 * (n - 1) - g) * R
    d, r, b = fase - l * 30 * R, D["manivela"], D["biela"]
    return fase, r * np.cos(d) + np.sqrt(b * b - (r * np.sin(d)) ** 2)


def recorre(distancia, veloz):
    """(menor distancia, grado, pasos) en las dos vueltas; veloz: mm por grado que pueden acercarse."""
    g, peor, pasos = 0.0, (1e9, 0), 0
    while g < 720:
        d = distancia(g)
        peor, pasos = min(peor, (d, g)), pasos + 1
        if d <= SEPARA / 2:
            return *peor, pasos
        g += max(d - SEPARA / 2, 0.02) / veloz          # el muestreo puede dar de más media separación
    return *peor, pasos


def caso(que):
    tipo, n, c, l, k = que
    if tipo == "válvula y pistón":
        l2, s = k
        cul, cil = np.array(D["banco"][str(l)]["culata"]), np.array(D["banco"][str(l)]["cilindro"])
        eje, cab, pis = np.array(D["ejes"][str(l2)]), valvula(l2), puntos("piston")
        arbol = cKDTree(pis[pis[:, 2] > pis[:, 2].max() - 12])
        c_l = next(x for x, m in D["banco"][str(l)]["n"] if m == n)

        def dist(g):
            v = pone(cul, cab + [c_l + (s - 1) * D["valvula_x"], 0, 0] - eje * alza(l2, g - 120 * (n - 1)))
            h = cinematica(n, l, g)[1]
            v = (v - cil[:, 3]) @ cil[:, :3] - [l * c, 0, h]
            return arbol.query(v @ rot(0 if l > 0 else np.pi, "z"), distance_upper_bound=LEJOS)[0].min(initial=LEJOS)
        t = np.array(D["tabla"][str(l2)])[:, 0]
        return que, recorre(dist, 0.75 + np.abs(np.diff(t)).max())
    x0 = D["centro"] + c - l * D["desfase"]
    # solo la zona por donde pasa: la muñequera con la cabeza de la biela no llega a 130 del eje; más arriba va dentro del cilindro
    bie, arbol = puntos("biela"), cKDTree(puntos(k, lambda p: (abs(p[:, 0] - x0) > 30) | (np.hypot(p[:, 1], p[:, 2]) > 130)))
    bie = bie[bie[:, 2] < 90][::2]

    def dist(g):
        f, h = cinematica(n, l, g)
        y, z = D["manivela"] * np.sin(f), D["manivela"] * np.cos(f)
        a = -np.arctan2(h * l * 0.5 - y, h * np.cos(30 * R) - z)
        return arbol.query(bie @ rot(a, "x").T + [x0, y, z], distance_upper_bound=LEJOS)[0].min(initial=LEJOS)
    return que, recorre(dist, 1.0)                     # la cabeza va a 0,66 mm por grado y la biela se inclina


if __name__ == "__main__":
    C = D["cilindros"]
    casos = [("válvula y pistón", n, c, l, (l2, s)) for n, c, l in C[:2] for l2 in (-1, 1) for s in (-1, 1)] + [(f"biela y {k}", n, c, l, k) for n, c, l in C for k in ("bloque", "carter")]
    mal = 0
    with ProcessPoolExecutor(3) as ex:
        for (t, n, _, _, k), (d, g, p) in ex.map(caso, casos):
            mal += d <= SEPARA / 2
            print("CHOQUE" if d <= SEPARA / 2 else "libre ", t, "cilindro", n, k if "pistón" in t else "", f"{d:.2f} mm a {g:.0f}° ({p} pasos)")
    sys.exit(bool(mal))
