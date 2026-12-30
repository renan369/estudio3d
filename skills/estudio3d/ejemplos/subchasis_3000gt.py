"""Subchasis delantero y trasero del Mitsubishi 3000GT SL 1994, tracción delantera, con casquillos, tornillos y soldaduras.

Mismos ejes que `chasis_3000gt.py` (mm, x hacia atrás, +y al lado derecho, z desde la línea de referencia) y atornillado a sus anclajes.
Fuentes: manual de servicio Stealth 1994 vol. 1, páginas 2A-10 a 2A-12 (delantero) y 17-7 a 17-15 (trasero FWD), y manual técnico 3000GT 1993,
página 1-6 (planta de los dos travesaños delanteros) y 3-4. Todo en 3sx.com. Esos dibujos no llevan cotas: el tamaño sale de escalarlos a los
anclajes del chasis (±20 mm en planta, ±30 mm en altura). Son estimados: espesores, radios, nervios, métrica de los tornillos y soldaduras.

    ~/.venv3d/bin/python subchasis_3000gt.py                       # solo comprueba anclajes y choques con el chasis
    ~/.venv3d/bin/python subchasis_3000gt.py SALIDA                # .blend, .glb, carpeta para 3D Builds y todas las imágenes
    ~/.venv3d/bin/python subchasis_3000gt.py SALIDA 24 trasero     # solo esas vistas, con esas muestras; con `exporta`, solo los archivos
"""
import sys
from pathlib import Path

import bpy  # antes que mathutils
import numpy as np
from mathutils.bvhtree import BVHTree

sys.path[:0] = [str(Path(__file__).resolve().parent), str(Path(__file__).resolve().parents[1] / "scripts")]
import chasis_3000gt as c
import normalizadas
from chasis_3000gt import PIEZAS, S, circ, panel, perfil, redondea, rr, ranura, une

# Anclajes: x, |y|, z donde asienta el casquillo. Los delanteros son los tres pernos por lado del larguero; los traseros, los dos del suyo
c.CUERDA = .12   # más fino que el chasis: aquí se mira de cerca
DEL_1, DEL_B, DEL_A = (-900, 537.5, 107.1), *((x, float(c.larguero(x, "der")[0]), z) for x, z in ((-318, 252.1), (-90, 134.1)))
TRAS = [(x, y, z) for (_, x, y, _), z in zip(c.PERNOS_TRAS, (306.5, 308))]
CONJUNTO = {}   # nombre de pieza -> (conjunto, orden de despiece)
paso_suave = lambda t: (lambda q: q * q * (3 - 2 * q))(np.clip(t, 0, 1))


# ---------- herramientas ----------
def suaviza(p, paso=9):
    """Curva cerrada (Catmull-Rom) por los puntos dados, con puntos repartidos por igual."""
    p = np.asarray(p, float)
    a, b, d, e = np.roll(p, 1, 0), p, np.roll(p, -1, 0), np.roll(p, -2, 0)
    t = np.linspace(0, 1, 16, endpoint=False)[:, None, None]
    q = .5 * (2 * b + (d - a) * t + (2 * a - 5 * b + 4 * d - e) * t**2 + (3 * b - a - 3 * d + e) * t**3)
    q = q.transpose(1, 0, 2).reshape(-1, 2)
    q = np.r_[q, q[:1]]
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))]
    u = np.linspace(0, s[-1], int(s[-1] / paso) + 1)[:-1]
    return np.c_[np.interp(u, s, q[:, 0]), np.interp(u, s, q[:, 1])]


def normales(p):
    """Hacia fuera, en un contorno cerrado."""
    t = np.roll(p, -1, 0) - np.roll(p, 1, 0)
    n = np.c_[t[:, 1], -t[:, 0]] / np.linalg.norm(t, axis=1)[:, None]
    q = np.roll(p, -1, 0)
    return n * np.sign((p[:, 0] * q[:, 1] - q[:, 0] * p[:, 1]).sum())


def embutida(nombre, contorno, zt, zb, abre=6, labio=13, r=9, agujeros=(), nervios=(), huecos_abajo=(), huecos_labio=(), fondo=True, g=2.6, paso=26, puntos=34):
    """Caja de chapa: tapa z = zt(x, y), falda hasta zb(x, y) abierta `abre` mm, labio hacia fuera, fondo soldado y sus puntos de soldadura."""
    p = suaviza(contorno)
    n = normales(p)
    lleno = lambda f: f if callable(f) else (lambda x, y: np.full(np.shape(x), float(f)))
    zt, zb, abre, labio = lleno(zt), lleno(zb), lleno(abre), lleno(labio)
    dentro, e = p - n * (r + 3), abre(*p.T)[:, None]
    labio = labio(*p.T)[:, None]
    abajo = p + n * e
    borde = abajo + n * labio
    secciones = [np.r_[np.c_[a, h], np.c_[b, i], np.c_[d, j], np.c_[f, j]] for a, h, b, i, d, f, j in zip(
        dentro[:, None], zt(*dentro.T)[:, None], p[:, None], zt(*p.T)[:, None], abajo[:, None], borde[:, None], zb(*abajo.T)[:, None])]
    perfil("falda", secciones + secciones[:1], r=r, suave=False, paso=paso, g=g, agujeros=[(x, y, float(zb(np.array([x]), np.array([y]))[0]), k) for x, y, k in huecos_labio])
    panel("tapa", dentro, lambda x, y: np.c_[x, y, zt(x, y)], agujeros, nervios, paso=paso, g=g)
    partes = ["falda", "tapa"]
    if fondo:
        panel("fondo", borde, lambda x, y: np.c_[x, y, zb(x, y) - g], huecos_abajo, paso=paso, g=g)
        partes.append("fondo")
    une(nombre, *partes)
    if puntos:
        # solo donde el labio va casi plano y es ancho
        m = np.c_[abajo + n * labio * .5, zb(*borde.T)[:, None] + g / 2]
        llano = (np.abs(np.roll(m[:, 2], -2) - np.roll(m[:, 2], 2)) < 6) & (labio[:, 0] > 5)
        puntea("Puntos de " + nombre.lower(), [q for q, v in zip(m[::round(puntos / 9)], llano[::round(puntos / 9)]) if v and all(np.hypot(q[0] - x, q[1] - y) > k + 5 for x, y, k in huecos_labio)])
    return borde


def abraza(nombre, x, y, r=35, hasta=48):
    """Amolda la chapa a un collar vertical en (x, y): lo que cae dentro de `hasta` mm del eje se corre hacia fuera hasta librar `r`."""
    V, F, g = PIEZAS[nombre]
    d = V[:, :2] - (x, y)
    q = np.linalg.norm(d, axis=1)
    k = q < hasta
    V = V.copy()
    V[k, :2] = (x, y) + d[k] / q[k, None] * (r + q[k, None] * (hasta - r) / hasta)
    PIEZAS[nombre] = V, F, g


def remata(nombre, x, y, punta, r=34.8, largo=42):
    """La punta recta de la chapa (en |y| = `punta`) copia la curva del collar en (x, y), sin hueco en las esquinas."""
    V, F, g = PIEZAS[nombre]
    V, s = V.copy(), np.sign(y)
    curva = abs(y) - np.sqrt(np.maximum(r ** 2 - (V[:, 0] - x) ** 2, 0)) - punta
    V[:, 1] += s * curva * np.clip((V[:, 1] * s - punta + largo) / largo, 0, 1)
    d = V[:, :2] - (x, y)
    V[:, :2] += d * np.maximum(r / np.linalg.norm(d, axis=1) - 1, 0)[:, None]      # nada pasa de la cara del collar
    PIEZAS[nombre] = V, F, g


def malla_de(nombre, V, F, grupo):
    PIEZAS[nombre] = np.asarray(V, float), np.asarray(F), grupo


def gira(nombre, centro, rz, grupo, eje="z", n=40):
    """Sólido de revolución: rz es el contorno cerrado (radio, alto)."""
    rz, m = np.asarray(rz, float), len(rz)
    a = np.linspace(0, 2 * np.pi, n, endpoint=False)
    V = np.stack([rz[:, 0] * np.cos(a)[:, None], rz[:, 0] * np.sin(a)[:, None], np.broadcast_to(rz[:, 1], (n, m))], -1).reshape(-1, 3)
    V = {"z": V, "x": V[:, [2, 0, 1]], "y": V[:, [1, 2, 0]]}[eje] + centro
    i, j = np.meshgrid(np.arange(n), np.arange(m), indexing="ij")
    q = lambda a, b: ((a % n) * m + b % m).ravel()
    F = np.r_[np.c_[q(i, j), q(i + 1, j), q(i + 1, j + 1)], np.c_[q(i, j), q(i + 1, j + 1), q(i, j + 1)]]
    k = np.roll(rz, -1, 0)
    malla_de(nombre, V, F if (rz[:, 0] * k[:, 1] - k[:, 0] * rz[:, 1]).sum() > 0 else F[:, ::-1], grupo)


def anillo(r0, r1, z0, z1, b=.8):
    """Contorno de un aro con los cantos matados."""
    return [(r0, z0 + b), (r0 + b, z0), (r1 - b, z0), (r1, z0 + b), (r1, z1 - b), (r1 - b, z1), (r0 + b, z1), (r0, z1 - b)]


def tubo(nombre, camino, r, grupo, onda=0, n=12):
    """Varilla o cordón de soldadura por un camino 3D; `onda` marca las escamas del cordón."""
    q = c._densa(np.asarray(camino, float), 1.6 if onda else 6)
    q = q[np.r_[True, np.linalg.norm(np.diff(q, axis=0), axis=1) > 1e-6]]
    t = np.gradient(q, axis=0)
    t /= np.linalg.norm(t, axis=1)[:, None]
    ref = np.eye(3)[np.abs(t).mean(0).argmin()]
    u = np.cross(t, ref)
    u /= np.linalg.norm(u, axis=1)[:, None]
    v = np.cross(t, u)
    R = r * (1 + onda * np.abs(np.sin(np.arange(len(q)) * np.pi / 4)))
    R[[0, -1]] *= .3
    a = np.linspace(0, 2 * np.pi, n, endpoint=False)
    V = (q[:, None] + R[:, None, None] * (np.cos(a)[:, None] * u[:, None] + np.sin(a)[:, None] * v[:, None])).reshape(-1, 3)
    i, j = np.meshgrid(np.arange(len(q) - 1), np.arange(n), indexing="ij")
    k = lambda a, b: (a * n + b % n).ravel()
    F = np.r_[np.c_[k(i, j), k(i, j + 1), k(i + 1, j + 1)], np.c_[k(i, j), k(i + 1, j + 1), k(i + 1, j)]]
    m = (len(q) - 1) * n
    malla_de(nombre, V, np.r_[F, [(0, b + 1, b) for b in range(1, n - 1)], [(m, m + b, m + b + 1) for b in range(1, n - 1)]], grupo)


def aro_soldado(nombre, x, y, z, r, desde=0, hasta=360):
    a = np.radians(np.linspace(desde, hasta, 60))
    tubo(nombre, np.c_[x + r * np.cos(a), y + r * np.sin(a), np.full(60, z)], 2.6, "soldadura", .22)


def puntea(nombre, sitios):
    """Marcas de soldadura por puntos: hoyuelos con reborde."""
    partes = []
    for i, s in enumerate(sitios):
        gira(f"_p{i}", s, [(0.01, -.8), (3.2, -.8), (3.2, .1), (2.7, .45), (1.8, .2), (0.01, .15)], "chapa", n=14)
        partes.append(f"_p{i}")
    une(nombre, *partes)


def solido(nombre, s, centro, grupo, eje=(0, 0, 1)):
    """Pieza de norma (build123d) puesta con su eje z hacia `eje`."""
    v, f = s.tessellate(.05, .3)
    V, z = np.array([tuple(p) for p in v]), np.asarray(eje, float)
    x = np.cross((0, 1, 0) if abs(z[1]) < .9 else (1, 0, 0), z)
    malla_de(nombre, V @ np.array([x, np.cross(z, x), z]) + centro, np.array(f), grupo)


def tornillo(nombre, x, y, z, largo, eje=(0, 0, 1), medida="M12"):
    """Tornillo con arandela forjada; (x, y, z) es el asiento de la cabeza y `eje` apunta hacia la punta."""
    s = normalizadas.tornillo(medida, largo)
    b = s.bounding_box()
    e = np.array(eje, float)
    # la caña de `normalizadas` baja o sube desde z = 0 según la versión: se mira en qué lado queda la parte larga
    solido("_t", s, (x, y, z), "tornillo", e if b.max.Z > -b.min.Z else -e)
    k = "xyz"[int(np.abs(e).argmax())]
    gira("_a", (x, y, z), anillo(6.2, 13.5, -2.6, -.1) if e.sum() > 0 else anillo(6.2, 13.5, .1, 2.6), "tornillo", k)
    une(nombre, "_t", "_a")


def tuerca(nombre, x, y, z, eje="z", hacia=-1, medida="M12"):
    """Tuerca autoblocante con su aro; asienta en z y crece hacia `hacia`."""
    h = 10.8
    e = np.eye(3)["xyz".index(eje)] * hacia
    solido("_t", normalizadas.tuerca(medida), np.array((x, y, z)) + e * 2.4, "tornillo", e)
    b = lambda q, w: (q, w) if hacia > 0 else (-w, -q)
    gira("_a", (x, y, z), anillo(6.2, 13.5, *b(.1, 2.5)), "tornillo", eje)
    gira("_c", (x, y, z), anillo(5.9, 8.3, *b(h + 2, h + 5)), "tornillo", eje)
    une(nombre, "_t", "_a", "_c")


def casquillo(nombre, x, y, z, asoma, R=31, alto=42, collar=True, tope=True):
    """Casquillo de goma prensado: `z` es la punta del tubo interior, que asoma `asoma` mm (página 2A-12 o 17-8). Con su tope, plato y tuerca."""
    t = z - asoma
    if collar:
        gira(f"Collar {nombre}", (x, y, t), anillo(R + .1, R + 3.4, -alto + 2, -1.5, 1), "chapa")
    gira("_f", (x, y, t), [(R - 2, -alto), (R + 6, -alto), (R + 6, -alto + 2), (R + .05, -alto + 2), (R + .05, 0), (R - 2, 0)], "acero")
    gira("_g", (x, y, t), [(12.1, -alto - 5), (R - 7, -alto - 5), (R + 4, -alto - 1), (R - 2.1, -alto + 1), (R - 2.1, -4), (R - 6, -1), (R - 11, -9), (17, -9), (14, 1), (12.1, 2)], "goma")
    gira("_i", (x, y, t), anillo(6.6, 12, -alto - 5, asoma), "acero")
    PIEZAS[f"Casquillo {nombre}, tubo"] = PIEZAS.pop("_i")
    PIEZAS[f"Casquillo {nombre}, camisa"] = PIEZAS.pop("_f")
    PIEZAS[f"Casquillo {nombre}, goma"] = PIEZAS.pop("_g")
    if tope:   # tope de goma, con sus tres ranuras
        rib = [(R - 11.5, .5)] + [q for i in range(3) for q in ((R + 1, .5 + 2.6 * i), (R + 1, 2.4 + 2.6 * i), (R - .5, 2.7 + 2.6 * i))] + [(R - 11.5, 8)]
        gira(f"Tope {nombre}", (x, y, t), [(a, min(b, asoma - .6)) for a, b in rib], "goma")
    gira(f"Plato {nombre}", (x, y, t - alto - 5), [(6.8, -4), (R - 4, -4), (R + 5, -1.5), (R + 6, .2), (R + 4, 1), (R - 5, -.4), (6.8, -.4)], "acero")
    tuerca(f"Tuerca {nombre}", x, y, t - alto - 9)


def lado(s):
    return "der." if s > 0 else "izq."


def marca(conjunto, orden, antes):
    for n in PIEZAS:
        if n not in antes:
            CONJUNTO[n] = conjunto, orden


# ---------- subchasis delantero ----------
def travesano_1():
    """Travesaño n.º 1, el de delante: contorno de la planta 01F0017."""
    planta = [(-537, -932, -870), (-490, -935, -867), (-330, -950, -861), (-262, -959, -865), (-140, -975, -853), (-86, -987, -855), (8, -997, -872), (90, -997, -890), (210, -985, -890), (360, -971, -859), (455, -950, -867), (537, -932, -870)]
    y = np.array([-q[0] for q in planta], float)
    y[[0, -1]] = 512, -512      # acaba contra el collar
    cont = [(q[1], b) for q, b in zip(planta, y)] + [(q[2], b) for q, b in zip(planta[::-1], y[::-1])]
    T = lambda y: S(np.abs(y), [0, 140, 195, 300, 400, 470, 560], [105, 105, 86, 70, 71, 76, 84])
    B = lambda x, y: S(np.abs(y), [0, 220, 330, 430, 485, 500], [32, 30, 30, 38, 54, 58])
    eje = lambda y: S(np.abs(y), [0, 150, 300, 560], [-925, -925, -908, -901])

    def zt(x, y):
        surco = np.exp(-((x - eje(y)) / 17) ** 2) * paso_suave((np.abs(y) - 165) / 50) * paso_suave((520 - np.abs(y)) / 60)
        return T(y) - 11 * surco
    fin = lambda y: paso_suave((500 - np.abs(y)) / 14)
    stop = [(-938 + a, 36 + b) for a in (0, 44) for b in (-38, 38)]
    embutida("Travesaño n.º 1", cont, zt, B, abre=lambda x, y: 5 * fin(y), labio=lambda x, y: .5 + 10.5 * fin(y), r=9, g=2.3,
             agujeros=[circ(x, y, 6.3) for x, y in stop] + [rr(-930, s * 135, 17, 44, None, 12 * s) for s in (1, -1)] + [circ(x, s * y, 7) for s in (1, -1) for x, y in ((-905, 405), (-908, 310))],
             nervios=[(rr(-932, 36, 58, 108, 12), 3)],
             huecos_abajo=[circ(-908, s * 310, 7) for s in (1, -1)] + [rr(-925, y, 26, 60) for y in (-180, 0, 180)])
    for i, (x, y) in enumerate(stop):
        tuerca(f"Tuerca soldada del tope delantero {i + 1}", x, y, 105)
    # orejas de atrás, para el soporte del tope de rodadura
    for i, y in enumerate((74, -2)):
        perfil(f"Oreja del tope delantero {i + 1}", [[(-862, y + d, 58), (-862, y + d, 92), (-862 + 9, y + d, 101), (-822, y + d, 101), (-815, y + d, 90)] for d in (-21, -15, 15, 21)], r=6, suave=False, g=3, grupo="chapa", paso=14,
               agujeros=[(-838, y, 101, 6.5)])
        tubo(f"Cordón de la oreja {i + 1}", [(-863, y - 21, 62), (-863, y - 21, 90)], 2.2, "soldadura", .22)
    for s in (1, -1):
        remata("Travesaño n.º 1", DEL_1[0], s * DEL_1[1], 512)
        casquillo(f"delantero {lado(s)}", DEL_1[0], s * DEL_1[1], DEL_1[2], 18, alto=40)
        aro_soldado(f"Cordón del collar delantero {lado(s)}", -900, s * 537.5, 78, 36.5, *((24, 156) if s < 0 else (204, 336)))
        # refuerzo del tornillo de los largueros: caja con dos cartelas
        gira(f"Buje del travesaño n.º 1 {lado(s)}", (-908, s * 310, 0), anillo(6.8, 13, 31, 75), "chapa")
        for i, d in enumerate((-19, 19)):
            panel(f"Cartela del buje {i + 1} {lado(s)}", [(-936, 72), (-946, 52), (-936, 34), (-896, 72), (-896, 90), (-906, 92)], lambda x, z, y=s * 310 + d: np.c_[x, np.full(len(x), y), z], g=2.3, paso=16)


def arco(y):
    """Alto del borde de abajo del travesaño n.º 2: el paso del escape, corrido hacia la izquierda."""
    return S(y, [-560, -292, -235, -165, -70, 0, 62, 122, 560], [0, 0, 26, 68, 113, 120, 98, 0, 0])


CREMALLERA = -229, 148      # eje de la cremallera de dirección, en x y z


def travesano_2():
    """Travesaño n.º 2, el de la suspensión: contorno de la planta 01F0017 y formas de las figuras 01F0049 y 12F0082."""
    medio = [(0, -292), (120, -292), (170, -300), (235, -318), (300, -338), (370, -350), (430, -352), (470, -342), (488, -318), (490, -280), (488, -230), (496, -180), (503, -125), (503, -82), (490, -46), (455, -26), (410, -30), (355, -54), (300, -82), (252, -106), (205, -124), (120, -130), (0, -130)]
    cont = [(x, y) for y, x in medio] + [(x, -y) for y, x in medio[-2:0:-1]]

    def zt(x, y):
        a = np.abs(y)
        T = S(a, [0, 200, 300, 380, 440, 520], [246, 246, 240, 232, 227, 224])
        k = paso_suave((x + 225) / 78) * paso_suave((a - 232) / 75)
        # hundido triangular de la cara delantera, entre la torre del casquillo y el cajón central
        h = paso_suave((-250 - x) / 85) * np.clip(1 - np.abs(a - 372) / np.where(a > 372, 78, 135), 0, 1)
        z = T * (1 - k) + (124 - 38 * paso_suave((x + 64) / 42)) * k - 70 * h * (1 - k)
        return z + 4 * paso_suave((58 - np.hypot(x + 90, a - 454.5)) / 10) * paso_suave((-60 - x) / 20)

    def fondo(x, y):
        a = np.abs(y)
        ala = paso_suave((x + 190) / 55) * paso_suave((a - 335) / 45)
        z = 45 + arco(y) + 15 * paso_suave((x + 190) / 35) * (1 - ala) + (34 - 28 * paso_suave((x + 64) / 42)) * ala
        brazo = paso_suave((a - 442) / 32) * paso_suave((x + 352) / 26) * paso_suave((-128 - x) / 50)     # hueco por donde entra el brazo inferior
        z = np.maximum(z + (206 - z) * brazo, z + (104 - z) * muesca(x, y))
        return z + (212 - z) * junto(x, y)
    # muesca de delante: el soporte del brazo inferior cuelga del canto de la chapa y el buje cabe dentro
    muesca = lambda x, y: paso_suave((np.abs(y) - 366) / 26) * paso_suave((496 - np.abs(y)) / 22) * paso_suave((-286 - x) / 32)
    # asiento plano para la cabeza de los pernos de la brida
    llano = lambda x, y: sum(paso_suave((28 - np.hypot(x - a, np.abs(y) - b)) / 9) * (fondo(np.array([a]), np.array([b])) - fondo(x, y)) for a, b in bridas)
    zb = lambda x, y: fondo(x, y) + llano(x, y)
    # zapata: repisa plana delante de la chapa, donde se atornillan los largueros
    pie = lambda y: np.maximum(paso_suave((y - 118) / 22) * paso_suave((378 - y) / 16), paso_suave((-y - 246) / 22) * paso_suave((378 + y) / 16))
    junto = lambda x, y: paso_suave((62 - np.hypot(x - DEL_B[0], np.abs(y) - DEL_B[1])) / 18)    # la falda acaba en el collar central, sin labio
    abre = lambda x, y: np.where(x < -250, 12 - 8 * pie(y), 5) * (1 - junto(x, y)) * (1 - muesca(x, y))
    labio = lambda x, y: .5 + (13.5 + np.where(x < -285, np.clip(x + 366, 0, None) * pie(y), 0)) * (1 - junto(x, y)) * (1 - muesca(x, y))
    tope = [(-238 + a, 26 + b) for a in (-26, 26) for b in (-58, 58)]
    bridas = (-46, 412), (-142, 440)
    bajos = [(-370, 270), (-345, 165), (-143, 150), (-371, 350), (-363, -292), (-258, -298), (-118, -314), (-265, 405), (-155, 330)]
    embutida("Travesaño n.º 2", cont, zt, zb, abre=abre, labio=labio, r=12, g=2.6, paso=13,
             agujeros=[circ(x, y, 6) for x, y in tope] + [circ(-90, s * 454.5, 34) for s in (1, -1)] + [rr(-212, -205, 60, 104, 15)]
             + [circ(x, s * y, 6) for s in (1, -1) for x, y in ((-262, 292), (-262, 345))] + [circ(-190, 175, 11), circ(-190, -95, 11)],
             nervios=[(rr(-238, 26, 74, 140, 12), 4), (rr(-212, -205, 84, 128, 24), 6, 5)] + [(ranura([(-252, s * 380), (-252, s * 452)], 20), 4) for s in (1, -1)],
             huecos_labio=[(*bajos[i], 8.5) for i in (0, 1, 3, 4)],
             huecos_abajo=[circ(x, s * y, 6.5) for s in (1, -1) for x, y in bridas] + [circ(-90, s * 454.5, 40) for s in (1, -1)] + [circ(*q, 8.5) for q in bajos] + [rr(-223, 0, 146, 544, 18), rr(-205, -385, 40, 50, 12), rr(-205, 385, 34, 34)]
             + [rr(-225, s * 455, 60, 60, 14) for s in (1, -1)])      # abierto por debajo: la cremallera va dentro (13R0077)
    for i, (x, y) in enumerate(tope):
        tuerca(f"Tuerca soldada del tope trasero {i + 1}", x, y, 246)
    for i, (x, y) in enumerate(bajos):
        z = float(zb(np.array([x]), np.array([y]))[0])
        gira(f"Tuerca soldada del travesaño n.º 2, {i + 1}", (x, y, z), anillo(6.3, 12, .5, 15), "acero", n=6)
    # las dos silletas donde la cremallera se atornilla desde abajo, con el hueco de la goma
    x0, z0 = CREMALLERA
    for i, (y, a, b) in enumerate(((-120, -289, -133), (190, -304, -128))):
        arco_ = [(x0 + 33.5 * np.cos(k), z0 + 33.5 * np.sin(k)) for k in np.radians(np.linspace(121, 59, 11))]
        perfil(f"Silleta de la cremallera {i + 1}", [[(x, y + d, z) for x, z in [(a, z0 + 52), (a, z0 + 28.9), *arco_, (b, z0 + 28.9), (b, z0 + 52)]] for d in (-20, -7, 7, 20)],
               r=4, suave=False, g=3.2, grupo="chapa", paso=12, agujeros=[(x0 + k, y, z0 + 28.9, 5.6) for k in (-49, 49)])
        for k in (-49, 49):
            tuerca(f"Tuerca soldada de la silleta {i + 1}, {'delantera' if k < 0 else 'trasera'}", x0 + k, y, z0 + 30.7, hacia=1, medida="M10")
    for s in (1, -1):
        L = lado(s)
        abraza("Travesaño n.º 2", DEL_B[0], s * DEL_B[1])
        casquillo(f"central {L}", DEL_B[0], s * DEL_B[1], DEL_B[2], 8, alto=46)
        aro_soldado(f"Cordón del collar central {L}", -318, s * 508, 221, 35.6, *((20, 160) if s < 0 else (200, 340)))
        # la torre abraza el collar por debajo
        perfil(f"Abrazadera del collar central {L}", [[(-318 + 36.5 * np.cos(k), s * 508 + 36.5 * np.sin(k), z) for z in (230, 200)] + [(-318 + 47 * np.cos(k), s * 508 + 47 * np.sin(k), 194)]
               for k in np.radians(np.linspace(0, 180, 25) * s)], r=5, suave=False, g=2.6, grupo="chapa", paso=12)
        casquillo(f"trasero {L}", DEL_A[0], s * DEL_A[1], DEL_A[2], 8.5, alto=44)
        aro_soldado(f"Cordón del collar trasero {L}", -90, s * 454.5, 128, 35.8)
        # soporte del brazo inferior: dos orejas y un puente, con el tornillo a lo largo del auto
        U = lambda y, h: [(-404, y, h), (-404, y, 98), (-338, y, 98), (-338, y, h)]
        perfil(f"Soporte del brazo inferior {L}", [U(s * q, h) for q, h in ((384, 48), (396, 42), (430, 36), (446, 42), (454, 58))], r=8, suave=False, g=4, grupo="chapa", paso=14,
               agujeros=[(-404, s * 430, 67, 6.8), (-338, s * 430, 67, 6.8)])
        for i, x in enumerate((-407, -335)):
            gira(f"Refuerzo de la oreja {i + 1} {L}", (x, s * 430, 67), anillo(6.8, 17, -1.6, 1.6), "chapa", "x")
        gira(f"Tuerca del soporte {L}", (-371, s * 408, 99), anillo(6.4, 13, .5, 17), "acero")
        aro_soldado(f"Cordón de la tuerca del soporte {L}", -371, s * 408, 101, 13.5)
        tubo(f"Cordón del soporte {L}", [(-402, s * 383, 60), (-402, s * 383, 96), (-390, s * 383, 100), (-352, s * 383, 100), (-340, s * 383, 96), (-340, s * 383, 60)], 2.6, "soldadura", .22)
        # pernos de la brida trasera del brazo inferior
        for i, (x, y) in enumerate(bridas):
            tornillo(f"Perno de la brida {i + 1} {L}", x, s * y, float(zb(np.array([x]), np.array([y]))[0]) - 1.2, 26, (0, 0, -1), "M10")
    # soporte de la cremallera: solo se ve en el lado izquierdo
    perfil("Soporte de la cremallera", [[(-196, y, 170), (-196, y, h), (-206, y, h + 6), (-226, y, h + 6)] for y, h in ((-388, 250), (-382, 262), (-352, 262), (-346, 250))], r=5, suave=False, g=3, grupo="chapa", paso=12,
           agujeros=[(-196, -367, 244, 6)])
    tubo("Cordón del soporte de la cremallera", [(-198, -389, 190), (-198, -389, 222)], 2.4, "soldadura", .22)


def larguerillo(nombre, linea, z, falda, agujeros, nervios=()):
    """Larguero en caja: linea = (x, y, ancho); los agujeros atraviesan tapa y fondo."""
    q = np.array(linea, float)
    t = np.gradient(q[:, :2], axis=0)
    n = np.c_[-t[:, 1], t[:, 0]] / np.linalg.norm(t, axis=1)[:, None]
    a, b = q[:, :2] + n * q[:, 2:] / 2, q[:, :2] - n * q[:, 2:] / 2
    X, Z = zip(*z)
    zt = lambda x, y: S(x, X, Z)
    borde = embutida(nombre, np.r_[a, b[::-1]], zt, lambda x, y: zt(x, y) - S(x, *falda), abre=4, labio=9, r=7, g=2.3,
                     agujeros=[circ(*p, 7) for p in agujeros], nervios=nervios, huecos_abajo=[circ(*p, 13) for p in agujeros], paso=22)
    x, y = q[0, :2]
    # lengüeta guía de la punta
    perfil("_lengua", [[(x - d, y + w, float(Z[0]) - 30 + h) for d, h in ((-12, 0), (8, 0), (24, 5), (31, 15))] for w in (-17, -12, 12, 17)], r=8, suave=False, g=3, grupo="chapa", paso=10)
    une(nombre, nombre, "_lengua")
    return zt, borde


def largueros_de_union():
    z = [(-945, 25), (-840, 25), (-650, 35), (-410, 39.6), (-197, 39.6), (-180, 41), (-172, 46), (-163, 51), (-153, 53.6), (-80, 53.6)]
    for nombre, linea, pernos, extra in (
            ("Larguero izquierdo", [(-940, -310, 44), (-905, -310, 62), (-780, -312, 70), (-640, -308, 90), (-480, -300, 98), (-363, -294, 104), (-258, -302, 92), (-195, -312, 70), (-130, -318, 66), (-92, -319, 52)],
             [(-908, -310), (-363, -292), (-258, -298), (-118, -314)], [(-780, -312), (-600, -306)]),
            ("Larguero derecho", [(-940, 310, 44), (-905, 310, 62), (-780, 300, 72), (-620, 268, 88), (-480, 215, 98), (-360, 172, 100), (-240, 154, 84), (-160, 150, 66), (-92, 150, 54)],
             [(-908, 310), (-345, 165), (-143, 150)], [(-780, 300), (-600, 262)])):
        q = np.array(linea)
        eje = lambda x: np.c_[x, S(x, q[:, 0], q[:, 1])]
        larguerillo(nombre, linea, z, ([-945, -800, -500, -300, -90], [30, 34, 42, 38, 26]), pernos + extra,
                    [(ranura(eje(np.linspace(-735, -640, 5)), 30), 4), (ranura(eje(np.linspace(-540, -430, 5)), 34), -5)])
        zt = lambda x: float(S(x, *zip(*z)))
        for i, (x, y) in enumerate(pernos):
            h = float(S(x, [-945, -800, -500, -300, -90], [30, 34, 42, 38, 26]))
            gira(f"Buje {i + 1} del {nombre.lower()}", (x, y, zt(x)), anillo(6.6, 11.5, -h - 2, -1), "acero")
            tornillo(f"Tornillo {i + 1} del {nombre.lower()}", x, y, zt(x) - h - 5, 60 if i else 90)
    # brazo en Y del larguero derecho, hasta el soporte del brazo inferior
    cont = [(-430, 215), (-418, 300), (-402, 345), (-385, 378), (-345, 390), (-300, 420), (-265, 434), (-232, 412), (-205, 372), (-140, 356), (-132, 318), (-172, 285), (-235, 232), (-300, 196), (-370, 196)]
    zy = lambda x, y: 39 + 11 * paso_suave((x + 187) / 24)
    pernos = [(-370, 270), (-371, 350), (-265, 405), (-155, 330)]
    embutida("Brazo en Y del larguero derecho", cont, zy, lambda x, y: zy(x, y) - 20, abre=4, labio=8, r=6, g=2.3, agujeros=[circ(*p, 7) for p in pernos], huecos_abajo=[circ(*p, 13) for p in pernos],
             nervios=[(ranura([(-330 + 38 * i, 238 + 14 * i), (-318 + 46 * i, 372 - 16 * i)], 20), -6) for i in range(3)], paso=20)
    for i, (x, y) in enumerate(pernos):
        gira(f"Buje {i + 1} del brazo en Y", (x, y, float(zy(np.array(x), 0))), anillo(6.6, 11.5, -22, -1), "acero")
        tornillo(f"Tornillo {i + 1} del brazo en Y", x, y, float(zy(np.array(x), 0)) - 25, 45)
    tubo("Cordón del brazo en Y", [(x, y, float(zy(np.array(x), 0)) - 1) for x, y in ((-425, 222), (-370, 200), (-300, 199), (-236, 232))], 2.6, "soldadura", .22)


# ---------- subchasis trasero ----------
def trasero():
    """Travesaño trasero de tracción delantera: figura 12F0100. Los pares de puntos simétricos del dibujo dan x, y y z."""
    ys = np.array([0, 40, 62, 78, 100, 137, 180, 225, 262, 300, 330, 350.])
    col = dict(
        bx=[2140, 2140, 2139, 2120, 2112, 2108, 2106, 2102, 2098, 2092, 2092, 2094], bz=[158, 158, 157, 147, 139, 134, 134, 134, 138, 152, 186, 214],
        fx=[2142, 2142, 2141, 2131, 2129, 2128, 2127, 2125, 2118, 2106, 2100, 2100], fz=[262, 262, 262, 265, 267, 267, 268, 268, 267, 265, 262, 260],
        tx=[2200, 2200, 2201, 2203, 2205, 2206, 2207, 2207, 2208, 2212, 2216, 2218], tz=[253, 253, 254, 260, 266, 270, 274, 275, 272, 266, 262, 260],
        rx=[2210, 2210, 2211, 2213, 2215, 2216, 2217, 2217, 2218, 2221, 2222, 2222], rz=[162, 162, 161, 152, 143, 138, 138, 138, 142, 157, 214, 222])      # el extremo posterior sube antes: debajo va el buje del brazo superior
    v = {k: np.r_[a[:0:-1], a].astype(float) for k, a in col.items()}
    y = np.r_[-ys[:0:-1], ys]
    fila = lambda i: {k: a[i] for k, a in v.items()}
    sec = [[(q["bx"] - 15, b, q["bz"]), (q["bx"], b, q["bz"]), (q["fx"], b, q["fz"]), (q["tx"], b, q["tz"]), (q["rx"], b, q["rz"]), (q["rx"] + 13, b, q["rz"])] for b, q in zip(y, map(fila, range(len(y))))]
    f = lambda k, b: float(np.interp(b, y, v[k]))
    cara = lambda b, z: f("bx", b) + (f("fx", b) - f("bx", b)) * (z - f("bz", b)) / (f("fz", b) - f("bz", b))
    tapa = lambda b, t=.4: (f("fx", b) + t * (f("tx", b) - f("fx", b)), b, f("fz", b) + t * (f("tz", b) - f("fz", b)))
    perfil("_viga", sec, r=11, g=2.6, grupo="chapa", paso=26,
           agujeros=[(cara(s * 212, 232), s * 212, 232, 9) for s in (1, -1)] + [(*tapa(s * 120), 6) for s in (1, -1)] + [(cara(0, 210), 0, 210, 6)])
    perfil("_fondo", [[(q["bx"] - 15, b, q["bz"] - 2.8), (q["bx"] + 25, b, q["bz"] - 2.8), (q["rx"] - 25, b, q["rz"] - 2.8), (q["rx"] + 13, b, q["rz"] - 2.8)] for b, q in zip(y, map(fila, range(len(y))))], r=3, g=2.6, grupo="chapa", paso=26,
           agujeros=[(2165, s * 170, 133, 14) for s in (1, -1)])
    une("Travesaño trasero", "_viga", "_fondo")
    puntea("Puntos del travesaño trasero", [(f("bx", b) - 9, b, f("bz", b) + 1.3) for b in np.arange(-300, 301, 33)] + [(f("rx", b) + 8, b, f("rz", b) + 1.3) for b in np.arange(-300, 301, 33)])
    # refuerzos de la tapa y embuticiones ovaladas de la cara delantera
    for s in (1, -1):
        L = lado(s)
        x = cara(s * 212, 232)
        gira(f"Aro de la cara {L}", (x - 1.5, s * 212, 232), anillo(9, 21, -1.6, 1.4), "chapa", "x")
        for i, (a, b) in enumerate(((84, 158), (178, 238))):
            m = [s * q for q in (a, a + 6, b - 6, b)]
            perfil(f"Refuerzo de la tapa {i + 1} {L}", [[(tapa(q, t)[0], q, tapa(q, t)[2] + 1.6 + e * (0 if j in (0, 3) else 1)) for t, e in ((.16, 0), (.26, 2.4), (.74, 2.4), (.84, 0))] for j, q in enumerate(m)], r=3, suave=False, g=2, grupo="chapa", paso=14,
                   agujeros=[(*tapa(s * 120)[:2], tapa(s * 120)[2] + 4, 6)] if not i else [])
        # brazo: placa embutida con los dos casquillos
        cont = [(2002, 402), (2017, 437), (2054, 449), (2087, 435), (2110, 408), (2140, 397), (2170, 408), (2193, 435), (2226, 449), (2260, 436), (2273, 402), (2266, 362), (2244, 322), (2222, 288), (2205, 262), (2172, 250), (2140, 250), (2118, 268), (2088, 300), (2040, 345)]
        # la punta del brazo sigue a los pernos: 56 mm hacia fuera el de delante y 29 el de atrás
        corre = lambda x, b: (x, b + np.interp(x, [2110, 2190], [TRAS[0][1] - 402, TRAS[1][1] - 402]) * np.clip((b - 240) / 75, 0, 1))
        cont = [corre(*q) for q in cont]
        embutida(f"Brazo trasero {L}", [(x, s * b) for x, b in cont], lambda x, y: 268 + 2.5 * paso_suave((np.abs(y) - 300) / 60), lambda x, y: 236 - 0 * x, abre=2, labio=6, r=9, g=2.8, paso=20, puntos=30,
                 agujeros=[circ(x, s * b, 33) for x, b, _ in TRAS] + [circ(2140, s * 390, 8)], nervios=[(ranura([(a, s * b) for a, b in (corre(*q) for q in r)], 18), 4) for r in (((2146, 280), (2136, 305)), ((2166, 290), (2180, 345)))],
                 huecos_abajo=[circ(x, s * b, 39.5) for x, b, _ in TRAS])
        for (x, b, z), nom in zip(TRAS, ("delantero", "posterior")):
            casquillo(f"del travesaño trasero, {nom} {L}", x, s * b, z, 11, alto=52)
            aro_soldado(f"Cordón del casquillo {nom} {L}", x, s * b, 271, 35.8)
        tubo(f"Costura del brazo {L}", [(x, s * b, 271.5) for x, b in (corre(*q) for q in ((2094, 296), (2118, 270), (2140, 252), (2172, 252), (2203, 264), (2220, 288)))], 2.6, "soldadura", .22)
        # torreta de la barra estabilizadora: frente con escalón, dos costados en punta y su tuerca
        w = 23
        P = lambda b: [(2030, b, 142), (2030, b, 176), (2038, b, 184), (2038, b, 236)]
        perfil("_frente", [P(s * 297 + d) for d in (-w, -w + 5, w - 5, w)], r=4, suave=False, g=3, grupo="chapa", paso=12, agujeros=[(2038, s * 297, 212, 5.6)])
        for i, d in enumerate((-w, w)):
            panel(f"_costado{i}", [(2031, 142), (2094, 142), (2098, 214), (2088, 254), (2078, 262), (2040, 237), (2039, 184), (2031, 176)], lambda x, z, b=s * 297 + d: np.c_[x, np.full(len(x), b), z], g=3, paso=16)
        une(f"Torreta de la barra estabilizadora {L}", "_frente", "_costado0", "_costado1")
        gira(f"Tuerca de la torreta {L}", (2041, s * 297, 212), anillo(5.6, 11, 0, 10), "acero", "x", 6)
        for i, d in enumerate((-w, w)):
            tubo(f"Cordón de la torreta {i + 1} {L}", [(2093, s * 297 + d * 1.09, 146), (2097, s * 297 + d * 1.09, 212)], 2.4, "soldadura", .22)
        # soportes de abajo: delante la barra de convergencia, detrás el brazo inferior; agujero alargado para la excéntrica
        for nom, xs, corr in (("trasero de la barra de convergencia", (2108, 2152), True), ("trasero del brazo inferior", (2186, 2230), False)):
            partes = []
            for i, x in enumerate(xs):
                o = [(s * b, z) for b, z in ((222, 142), (226, 98), (240, 60), (256, 36), (276, 26), (298, 32), (314, 52), (318, 82), (312, 142))]
                n = f"_o{i}"
                panel(n, suaviza(o, 7), lambda b, z, x=x: np.c_[np.full(len(b), float(x)), b, z], g=4, paso=16, agujeros=[rr(s * 278, 58, 23 if corr else 13.4, 13.4)], nervios=[(ranura([(s * 250, 122), (s * 292, 122)], 16), 3 if i else -3)])
                partes.append(n)
            perfil("_p", [[(x, s * 224, z) for x in (xs[0], (xs[0] + xs[1]) / 2, xs[1])] for z in (134, 108, 84)], r=2, suave=False, g=4, grupo="chapa", paso=14)
            une(f"Soporte {nom} {L}", *partes, "_p")
            for i, x in enumerate(xs):
                tubo(f"Cordón del soporte {nom} {i + 1} {L}", [(x + (-4 if i == 0 else 4), s * b, 134.5) for b in (228, 306)], 2.6, "soldadura", .22)
            e = np.array((xs[0] - 2.4, s * 278, 58.))
            gira("_exc", e, anillo(6.4, 19, -4, -.4), "tornillo", "x")
            tornillo("_t2", e[0] - 4, e[1], e[2], 65, (1, 0, 0))
            une(f"Tornillo {nom} {L}", "_t2", "_exc")
            tuerca(f"Tuerca {nom} {L}", xs[1] + 2.4, s * 278, 58, "x", 1)
        # soporte del brazo superior, colgado detrás del casquillo posterior
        U = lambda b, h: [(2196, b, h + 14), (2196, b, 232), (2252, b, 232), (2252, b, h)]
        perfil(f"Soporte del brazo superior {L}", [U(s * b, h) for b, h in ((322, 188), (334, 162), (350, 148), (366, 150), (378, 166))], r=8, suave=False, g=3.4, grupo="chapa", paso=14, agujeros=[(2196, s * 352, 180, 8.5), (2252, s * 352, 180, 8.5)])
        for x, d in ((2196, -3.4), (2252, 3.4)):
            gira(f"Arandela del brazo superior {'delantera' if d < 0 else 'posterior'} {L}", (x + d, s * 352, 180), anillo(6.8, 15, -1.6, 1.6), "chapa", "x")
    # caja abierta de debajo, en el centro
    muro = [(2214, 4), (2152, 4), (2152, 98), (2214, 98)]
    perfil("_caja", [[(x, b, z) for x, b in muro] for z in (155, 60)], r=7, suave=False, g=3, grupo="chapa", paso=18, agujeros=[rr(48, 108, 40, 50, 10)])
    panel("_base", rr(2183, 51, 60, 92, 8)(), lambda x, y: np.c_[x, y, np.full(len(x), 60.)], g=3, paso=18, agujeros=[rr(2186, 51, 26, 52, 9)])
    une("Caja central del travesaño trasero", "_caja", "_base")
    tubo("Cordón de la caja central", [(2150, 6, 154), (2150, 96, 154)], 2.6, "soldadura", .22)
    # varilla que guía el tubo de freno, solo a la izquierda; sube por detrás del travesaño de la carrocería (recorrido estimado)
    k = np.linspace(0, 1, 40)[:, None]
    P = np.array([(2206, -296, 266), (2236, -296, 284), (2272, -298, 304), (2280, -304, 328), (2278, -314, 340.)])
    tubo("Guía del tubo de freno", np.c_[tuple(S(k[:, 0], np.linspace(0, 1, 5), P[:, i]) for i in range(3))], 3.2, "acero")


# ---------- conjunto ----------
def todo():
    for h, conj, orden in ((travesano_1, "delantero", 1), (travesano_2, "delantero", 2), (largueros_de_union, "delantero", 0), (trasero, "trasero", 0)):
        antes = set(PIEZAS)
        h()
        marca(conj, orden, antes)
    return PIEZAS


def comprobar():
    """Los casquillos caen en los pernos del chasis y ninguna chapa atraviesa la carrocería. Devuelve cuántos fallos hay."""
    sub = dict(PIEZAS)
    PIEZAS.clear()
    c.CUERDA = .5
    for h in (c.piso, c.piso_trasero, c.largueros_traseros, c.pasos_de_rueda, c.largueros_delanteros, c.salpicadero):
        h()
    casa = dict(PIEZAS)
    PIEZAS.clear()
    PIEZAS.update(sub)
    fallos = 0
    # cada tubo interior, centrado con la punta del perno o del casquillo soldado que lo recibe
    puntas = [V[V[:, 2] < V[:, 2].min() + 5].mean(0) for n, (V, *_) in casa.items() if n.startswith(("Soporte del perno", "Perno ")) and "bastidor" not in n]
    for n, (V, *_) in sub.items():
        if n.endswith(", tubo"):
            d = min(np.hypot(*(p - (V.min(0) + V.max(0)) / 2)[:2]) for p in puntas)
            if d > 5:
                print(f"  aviso: {n} queda a {d:.0f} mm de su perno")
                fallos += 1
    arbol = {n: BVHTree.FromPolygons(V.tolist(), F.tolist()) for n, (V, F, _) in casa.items()}
    # y en altura: de la boca del tubo a la primera chapa de arriba, casi nada
    for n, (V, *_) in sub.items():
        if n.endswith(", tubo"):
            (x, y, _), z = (V.min(0) + V.max(0)) / 2, V[:, 2].max()
            hueco = min(h[3] for b in arbol.values() for k in np.radians(np.arange(0, 360, 30)) if (h := b.ray_cast((x + 11.8 * np.cos(k), y + 11.8 * np.sin(k), z - .5), (0, 0, 1)))[0]) - .5
            if hueco > 1:
                print(f"  aviso: {n} queda a {hueco:.1f} mm de la chapa donde asienta")
                fallos += 1
    for n, (V, F, _) in sub.items():
        a = BVHTree.FromPolygons(V.tolist(), F.tolist())
        toca = [k for k, b in arbol.items() if a.overlap(b) and not (n.startswith("Tuerca") and "erno" in k)]   # la tuerca rosca en su perno
        if toca:
            print("  choque:", n, "con", ", ".join(toca[:4]))
            fallos += 1
    # dentro del propio subchasis nada invade un casquillo; lo que sí se tocan son sus partes entre sí
    propio = {n: BVHTree.FromPolygons(V.tolist(), F.tolist()) for n, (V, F, _) in sub.items()}
    apellido = lambda n: n.split(",")[0] if n.startswith("Casq") and n.count(",") == 1 else n.rsplit(",", 1)[0] if n.startswith("Casq") else n
    for n in (n for n in sub if n.endswith((", goma", ", camisa")) or n.startswith("Plato")):
        suyo = apellido(n).split(" ", 1)[1]
        toca = [k for k, b in propio.items() if not apellido(k).endswith(suyo) and propio[n].overlap(b)]
        if toca:
            print("  invade:", ", ".join(toca), "en", n)
            fallos += 1
    # los tornillos pasan por agujeros y no se cruzan
    for n in (n for n in sub if n.startswith(("Tornillo", "Perno de la brida"))):
        toca = [k for k, b in propio.items() if k != n and not (k.startswith("Tuerca soldada") or k == n.replace("Tornillo", "Tuerca")) and propio[n].overlap(b)]
        if toca:
            print("  se cruza:", n, "con", ", ".join(toca))
            fallos += 1
    print(len(sub), "piezas;", fallos, "fallos")
    return fallos


def escena(pinta=None):
    import estudio3d as e
    e.nueva()
    m = {"chapa": e.material("pintura", "#2f3337", relieve=.05, grano=900, variacion=.35, Roughness=.36),
         "soldadura": e.material("pintura", "#373b40", variacion=.3, Roughness=.42), "goma": e.material("goma", relieve=.08, grano=500),
         "acero": e.material("acero", "#b9bcc0", variacion=.4, Roughness=.34), "tornillo": e.material("acero", "#cdbb8c", variacion=.4, Roughness=.3)}
    m["casa"] = e.material("pintura", "#c9cdd0", Roughness=.5)
    if pinta:
        m["chapa"] = e.material("pintura", pinta, Roughness=.36)
    m["piso"] = m["chapa"]      # grupo que ponen `panel` y `perfil` si no se les dice otro
    objs = {}
    for n, (V, F, g) in PIEZAS.items():
        o = objs[n] = e.malla(n, (V / 1000).tolist(), F.tolist(), m[g])
        o.data.shade_smooth()
        o.data.set_sharp_from_angle(angle=np.radians(32))
    return e, objs


VISTAS = {   # nombre: (conjunto, dirección de la cámara, lente)
    "delantero": ("delantero", (-1, .75, .62), 70), "delantero_atras": ("delantero", (1, -.8, .7), 70), "delantero_abajo": ("delantero", (-.7, .6, -.8), 70),
    "delantero_despiece": ("delantero", (-1, .75, .5), 70), "montado": (None, (-.75, .8, -.75), 60),
    "trasero": ("trasero", (-1, -.62, .6), 80), "trasero_atras": ("trasero", (1, .7, .55), 80), "trasero_abajo": ("trasero", (-.8, -.5, -.6), 80)}


def imagen(sal, vista, muestras, arcilla=False):
    conj, desde, lente = VISTAS[vista]
    tam = (1920, 1080) if muestras > 32 else (960, 540)
    if conj is None:
        sub = set(PIEZAS)
        c.CUERDA = .5
        c.todo()
        for n in set(PIEZAS) - sub:
            V, F, _ = PIEZAS[n]
            PIEZAS[n] = V, F, "casa"
            CONJUNTO[n] = None, 0
    e, objs = escena(None if conj else "#b5441e")
    ver = []
    for n, o in objs.items():
        if conj in (None, CONJUNTO[n][0]):
            ver.append(o)
            if vista.endswith("despiece"):
                sube = {"Torn": -.10, "Tope": .06, "Casq": .03, "Plat": -.045, "Tuer": -.075 if "soldada" not in n and "soporte" not in n else 0}
                o.location.z += .17 * CONJUNTO[n][1] * (1.35 if CONJUNTO[n][1] == 2 else 1) + sube.get(n[:4], 0)
        else:
            bpy.data.objects.remove(o)
    bpy.context.view_layer.update()
    if desde[2] < 0:      # visto por debajo: se da la vuelta a la pieza, no a la cámara, para conservar suelo y luz
        for o in ver:
            o.rotation_euler = (np.pi, 0, 0)
        desde = (desde[0], -desde[1], -desde[2])
    e.estudio(fondo="#c9ccd0", tema="producto")
    e.camara(desde=desde, objetos=ver, lente=lente, tam=tam, aire={"delantero_despiece": .8, "delantero_abajo": .7}.get(vista, .62))
    e.render(sal / f"{vista}.png", muestras=muestras, arcilla=arcilla)
    print(vista, e.revisar(sal / f"{vista}.png"))


def montaje():
    """Las mismas piezas como salen del auto: {nombre: [piezas]}. Lo soldado va junto; casquillos y tornillería, aparte."""
    grupos = {}
    for n, (V, _, g) in PIEZAS.items():
        if n.startswith("Casquillo") or n.startswith("Tope ") and "tope" not in n:
            suyo = n.split(" ", 1)[1].rsplit(",", 1)[0] if n.startswith("Casq") else n.split(" ", 1)[1]
            k = f"Casquillo {suyo}, " + ("goma" if g == "goma" else "acero")
        elif g == "tornillo" and "soldada" not in n or n.startswith("Plato"):
            k = n
        elif CONJUNTO[n][0] == "trasero":
            k = "Travesaño trasero"
        elif CONJUNTO[n][1]:
            k = f"Travesaño n.º {CONJUNTO[n][1]}"
        else:
            k = next(m for t, m in (("brazo en", "Brazo en Y del larguero derecho"), ("izquierdo", "Larguero izquierdo"), ("derecho", "Larguero derecho")) if t in n.lower())
        grupos.setdefault(k, []).append(n)
    assert sum(map(len, grupos.values())) == len(PIEZAS)
    return grupos


def exporta(sal):
    """Diseño para 3D Builds (`project/`), .glb y .blend con todas las piezas."""
    import builds3d
    e, objs = escena()
    e.exportar_juego(sal / "subchasis_3000gt.glb", list(objs.values()), max_triangulos=200_000, texturas=0)
    e.guardar(sal / "subchasis_3000gt.blend")
    for k, partes in montaje().items():
        g = "chapa" if len(partes) > 4 else PIEZAS[partes[0]][2]      # lo soldado, todo pintado
        une(k, *partes)
        PIEZAS[k] = *PIEZAS[k][:2], g
    e, objs = escena()
    builds3d.llevar(sal / "project", objs, "Subchasis 3000GT SL 1994", "stamp")
    acero = builds3d.FABRICAR["acero"], e.DENSIDADES["acero"]
    for p in (sal / "project").glob("*.part.txt"):   # la chapa pintada llega como plástico
        p.write_text(p.read_text(encoding="utf-8").replace(f'"ABS" (density: {e.DENSIDADES["plastico"]} ', '"%s" (density: %s ' % acero), encoding="utf-8")


if __name__ == "__main__":
    todo()
    if len(sys.argv) < 2:
        sys.exit(comprobar() > 0)
    sal = Path(sys.argv[1])
    sal.mkdir(parents=True, exist_ok=True)
    if sys.argv[2:] in ([], ["exporta"]):
        exporta(sal)
        if sys.argv[2:]:
            sys.exit()
    muestras = int(sys.argv[2]) if len(sys.argv) > 2 else 256
    for v in (sys.argv[3].split(",") if len(sys.argv) > 3 else VISTAS):
        imagen(sal, v, muestras, arcilla="--arcilla" in sys.argv)
