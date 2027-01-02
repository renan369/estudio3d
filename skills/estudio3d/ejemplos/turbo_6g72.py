"""Juego de dos turbos para el 6G72 sin turbo: piezas en 3D que `mejoras_6g72.py` pone en Tune-up. `python turbo_6g72.py motor.json carpeta_stl...` mide los choques.

De Stealth316 (TD04-09B del 3000GT VR-4): rueda del compresor 34,7 y 49 mm; de la turbina, 39,9 y 47,2. Cuelgan de los colectores de fábrica.
Estimado: cajas de los turbos, recorrido de los tubos e intercambiador."""
import json
import math
import sys
from pathlib import Path

import manifold3d as mf
import numpy as np
import trimesh

import electrico_6g72 as el
import exterior_6g72 as x
from electrico_6g72 import TABLA, barra, caja, cil, hacia_x, manguera, torneado, une

HIERRO, ALUMINIO, INOX, NEGRO = "#6d5b50", "#c4c6c8", "#b8b3a8", "#1d1d20"
LADO = {1: (4.0, 286.0, 31.4), -1: (2.0, -236.0, -6.6)}        # centro de la brida del colector y cara de abajo de la brida del turbo
RT, RC = 47.0, 55.0                                            # del eje al centro de la boca: turbina y compresor
XC = 95.0                                                      # del plano de la turbina al del compresor
EJE = {l: (y + l * (RT + (24 if l < 0 else -6)), z - (62.0 if l > 0 else 82.0)) for l, (_, y, z) in LADO.items()}      # el de atrás, más afuera por el soporte del motor y más abajo por el tubo de la dirección
dirige = x.dirige
_u = {l: np.array([.35, l * .25, .9]) / np.linalg.norm([.35, .25, .9]) for l in LADO}
SONDA = {l: (np.array([LADO[l][0] + (30 if l > 0 else -22), LADO[l][1], -212.0 if l > 0 else -210.0]), _u[l]) for l in LADO}
PUNTAS = {l: tuple(a + u * 72) for l, (a, u) in SONDA.items()}


def caracol(a, l, inicio, dentro, r0, r1, quita=0.0):
    """Caracol alrededor del eje: el tubo pasa del radio r0 al r1 en 330 grados, desde el ángulo `inicio`."""
    y, z = EJE[l]
    def bola(u):
        r = r0 + (r1 - r0) * u / 330
        t = math.radians(inicio + l * u)
        d = np.array([0, math.cos(t), math.sin(t)])
        aro = mf.Manifold.cylinder(.6, r - quita, r - quita, 40, True)
        return dirige(aro, np.array([a, y, z]) + d * (dentro + r), np.array([0, -math.sin(t), math.cos(t)]))
    s = [bola(u) for u in range(0, 331, 10)]
    return une([mf.Manifold.batch_hull([p, q]) for p, q in zip(s, s[1:])])


def giro(perfil, a, l, n=96):
    return hacia_x(torneado(perfil, n), 1).translate((a, *EJE[l]))


def rueda(a, l, r1, r2, largo, aspas, sentido):
    """Rueda de álabes torcidos; r1 en la boca chica y r2 en la grande, con el largo en `sentido`."""
    cubo = [(0, 0), (r2 - .3, 0), (r2 - .3, 1.6)] + [(4.5 + (r2 - 5) * (1 - k) ** 2.2, 1.6 + (largo - 1.6) * k) for k in np.linspace(.1, 1, 10)] + [(0, largo)]
    m = torneado(cubo, 96)
    capas = 9
    for i in range(aspas):
        s = []
        for k in np.linspace(0, 1, capas):
            r, g = (r2 if k < .25 else r2 + (r1 - r2) * min(1, (k - .25) / .45)), 360 / aspas * i + 55 * k ** 1.6
            s.append(mf.Manifold.cube((r - 3, .9, .05)).translate((3, -.45, 1 + (largo - 1.5) * k)).rotate((0, 0, g)))
        m += une([mf.Manifold.batch_hull([p, q]) for p, q in zip(s, s[1:])])
    return hacia_x(m, sentido).translate((a, *EJE[l]))


def turbo(l, grande=False):
    X, Y, Z = LADO[l]
    y, z = EJE[l]
    t0, c0 = (180, 0) if l > 0 else (0, 180)
    # turbina de hierro: caracol, boca hacia abajo desde la brida, y salida hacia x-
    brida = mf.Manifold.extrude(mf.CrossSection.batch_hull([mf.CrossSection.circle(40, 96), *(mf.CrossSection.circle(13, 48).translate((s * 48, 0)) for s in (-1, 1))]), 10).translate((X, Y, Z))
    cuello = lambda k: mf.Manifold.batch_hull([cil(33 - k, 1, n=64).translate((X, Y, Z)), dirige(mf.Manifold.cylinder(.6, 23 - k, 23 - k, 40, True), (X, y - l * RT, z), (0, 0, 1))])
    m = brida + cuello(0) + caracol(X, l, t0, 24, 23, 11) + giro([(0, -31), (31, -31), (31, -22), (27, -18), (30, 0), (38, 14), (46, 17), (46, 27), (0, 27)], X, l) + giro([(0, -34), (44, -34), (44, -26), (0, -26)], X, l)
    m -= cuello(5) + cil(28.5, 6, n=64).translate((X, Y, Z + 5)) + caracol(X, l, t0, 24, 23, 11, 5) + giro([(0, -40), (20.6, -40), (20.6, -4), (24.2, 6), (24.2, 13), (0, 13)], X, l)
    m -= giro([(0, 12.9), (28, 12.9), (28, 40), (0, 40)], X, l) + une([cil(5.4, 40, n=32).translate((X + s * 48, Y, Z - 10)) for s in (-1, 1)])
    # la válvula de descarga: disco en la salida y su palanca
    palanca = giro([(0, -4), (6, -4), (6, 4), (0, 4)], X, l, 32).translate((-20, l * 42, 8))
    # centro: cojinetes, con entrada de aceite arriba y salida abajo
    centro = giro([(0, 13), (27.9, 13), (27.9, 22), (21, 26), (19, 32), (19, 48), (24, 54), (37, 57), (37, 62), (0, 62)], X, l) - giro([(0, 0), (4.6, 0), (4.6, 80), (0, 80)], X, l, 32)
    centro += cil(11, 24, n=48).translate((X + 40, y, z + 6)) + cil(14, 26, n=48).translate((X + 40, y, z - 32)) - giro([(0, 0), (4.6, 0), (4.6, 80), (0, 80)], X, l, 32)
    collar = giro([(46.05, 14), (50, 14), (50, 24), (46.05, 24)], X, l) + caja(X + 13, X + 25, y - 7, y + 7, z - 58, z - 47, 1.5)
    # compresor de aluminio: caracol con salida hacia abajo y boca hacia x+
    a = X + XC
    comp = caracol(a, l, c0, 38, 17, 7) + giro([(0, -32.9), (45, -32.9), (45, -24), (40, -17), (44, -8), (40, 8), (33, 16), (28, 20), (28, 40), (30.5, 41), (30.5, 44), (28, 45), (0, 45)], a, l)
    ys = y + l * RC
    comp += dirige(torneado([(0, 0), (17, 0), (17, 20), (20, 28), (20, 58), (0, 58)], 64), (a, ys, z), (0, 0, -1))
    comp -= caracol(a, l, c0, 38, 17, 7, 3) + dirige(cil(14, 80, n=64), (a, ys, z), (0, 0, -1)) + giro([(0, -40), (37.05, -40), (37.05, -24), (0, -24)], a, l) + giro([(0, -25), (38, -25), (38, -14.4), (25, -14.4), (25, -6), (18, 6), (17.8, 25), (24, 60), (0, 60)], a, l)
    comp -= giro([(24, -14.4), (39.5, -14.4), (39.5, -11), (24, -11)], a, l)
    if grande:      # 15G: la misma caja, torneada por dentro para una rueda más ancha (radios, est.)
        comp -= giro([(0, -14.4), (29, -14.4), (29, -6), (21.7, 4.5), (21.2, 25), (25, 60), (0, 60)], a, l)
    # actuador: cápsula, varilla y soporte
    yc, zc = y - l * 8, z + 78
    act = hacia_x(torneado([(0, 0), (17, 0), (21, 4), (23, 12), (23, 15), (21, 19), (14, 25), (0, 27)], 72), 1).translate((X + 56, y + l * 48, z + 44)) + barra(2.5, X - 20, X + 57, y + l * 48, z + 44, 24)
    act += caja(X - 22, X - 17, y + l * 48 - 5, y + l * 48 + 5, z + 8, z + 50, 1.5)
    act += mf.Manifold.batch_hull([caja(X + 78, X + 84, y + l * 48 - 8, y + l * 48 + 8, z + 30, z + 40, 2), caja(X + 78, X + 84, y + l * 34, y + l * 34 + 6, z + 22, z + 28, 2)])
    act -= comp + m + centro + palanca
    rueda_c, rueda_t = rueda(X + XC - 13.5, l, *((20.6, 28) if grande else (17.3, 24.5)), 24, 14 if grande else 12, 1), rueda(X + 11.5, l, 19.9, 23.6, 20, 11, -1)
    eje = giro([(0, 11), (4, 11), (4, 82), (0, 82)], X, l, 32) + giro([(0, 104), (4.8, 104), (4.8, 109), (0, 109)], X, l, 6)
    comp -= collar
    return dict(turbina=m + palanca - collar, centro=centro - m - collar, collar=collar - centro, compresor=comp - centro - act, actuador=act, rotor=rueda_c + rueda_t + eje)


R_AIRE = 25.0
# tubos: puntos del eje; los de goma van aparte, en los empalmes
def rutas():
    s = {}
    for l in (1, -1):
        X, Y, _ = LADO[l]
        y, z = EJE[l]
        s[l] = (X + XC, y + l * RC, z - 58)
    (a, b, c), (d, e, f) = s[1], s[-1]
    return dict(
        delantero=[(a, b, c + 30), (a, b, c - 6), (a + 14, b + 1, c - 38), (a + 60, b + 3, c - 50), (300, 394, -132), (420, 398, -150), (462, 412, -190), (470, 440, -240), (470, 470, -262)],
        trasero=[(d, e, f + 30), (d, e, f - 20), (d, e + 6, f - 60), (d + 4, e + 24, -238), (d + 14, e + 84, -269.5), (d + 20, -160, -269.5), (124, 0, -270), (150, 180, -276), (175, 310, -291), (215, 372, -292), (320, 378, -288), (420, 392, -278), (460, 430, -270), (470, 470, -262)],
        caliente=[(470, 455, -262), (470, 480, -266), (468, 510, -270), (452, 550, -270), (415, 570, -270), (385, 570, -270), (340, 570, -270)],
        frio=[(340, 570, -92), (385, 570, -92), (415, 570, -92), (458, 545, -88), (474, 495, -70), (474, 430, -10), (466, 370, 110), (446, 300, 235), (415, 190, 322), (385, 60, 372), (365, -80, 396), (348, -190, 402), (318, -243, 399), (285, -250, 397.5), (262, -250, 397.5)])


def tubos():
    t = rutas()
    radio = dict(delantero=20.0, trasero=20.0, caliente=26.0, frio=28.0)
    lleno, hueco = [], []
    for n, p in t.items():
        lleno.append(manguera(p, radio[n], 40, 8)); hueco.append(manguera(p, radio[n] - 2, 40, 8))
    corta = caja(300, 372, 500, 620, -330, 0) + caja(200, 290, -300, -200, 330, 460) + une([cil(24, 60, n=48).translate((LADO[l][0] + XC, EJE[l][0] + l * RC, EJE[l][1] - 58.1)) for l in (1, -1)])      # donde empiezan las bocas
    aire = une(lleno) - une(hueco) - corta
    aire = une([k for k in aire.decompose() if k.volume() > 2e4])
    # empalmes de silicona con dos abrazaderas cada uno
    e, goma, ab = {n: x.curva(p, 40) for n, p in t.items()}, [], []
    for n, fs in dict(delantero=(30, .55), trasero=(30, .3, .75), caliente=(.45, -33), frio=(33, .33, .66)).items():
        q = e[n]; largo = np.r_[0, np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))]
        for f in fs:
            en = lambda s: np.array([np.interp(s, largo, q[:, k]) for k in range(3)])
            c = f * largo[-1] if 0 < f < 1 else f % largo[-1]
            def recta(r, k):
                q_ = [en(np.clip(c + d, 0, largo[-1])) for d in np.linspace(-k, k, 9)]
                v = np.gradient(np.array(q_), axis=0)
                s = [dirige(mf.Manifold.cylinder(.2, r, r, 48, True), a, b / np.linalg.norm(b)) for a, b in zip(q_, v)]
                return une([mf.Manifold.batch_hull([a, b]) for a, b in zip(s, s[1:])])
            goma.append(recta(radio[n] + 4, 22) - recta(radio[n] + .05, 24))
            for d in (-14, 14):
                p, u = en(c + d), en(c + d + 1) - en(c + d - 1)
                u /= np.linalg.norm(u)
                v = np.array([.3, .8 if p[1] > 450 else -.2, .5 if p[1] > 450 else 1]); v -= u * (u @ v); v /= np.linalg.norm(v)      # el tornillo, hacia donde hay sitio
                ab.append(dirige(torneado([(radio[n] + 3.6, -5), (radio[n] + 5.2, -5), (radio[n] + 5.2, 5), (radio[n] + 3.6, 5)], 64), p, u) + dirige(cil(4.5, 9, n=24), p + v * (radio[n] + 7.5) - np.cross(u, v) * 4.5, np.cross(u, v)))
    # el último, más ancho, entra en la boca de la mariposa
    boca = (hacia_x(torneado([(36.75, 238), (40.5, 238), (40.5, 257), (32.5, 276), (32.5, 304), (28.05, 304), (28.05, 274), (36.75, 256.5)], 96), 1).translate((0, -250, 397.5)) - manguera(t["frio"], 28.05, 40, 8))
    aros = []
    for r_, a in ((40.5, 247), (32.5, 292)):
        aros.append(barra(r_ + 1.4, a - 5, a + 5, -250, 397.5, 96) - barra(r_ - .3, a - 6, a + 6, -250, 397.5, 96) + caja(a - 5, a + 5, -256, -244, 397.5 + r_, 397.5 + r_ + 7, 1))
    goma, ab = une(goma), une(ab)
    # válvula de descarga sobre el tubo frío
    q, k = np.array([450.0, 318, 208]), np.array([.9, .1, .42]); k /= np.linalg.norm(k)
    val = dirige(torneado([(0, 20), (15, 20), (15, 44), (22, 45), (22, 78), (19, 82), (0, 82)], 72), q, k) + dirige(torneado([(22, 52), (23.4, 52), (23.4, 55), (22, 55)], 72), q, k)
    val -= manguera(t["frio"], radio["frio"] + .02, 40, 8)
    return dict(tubos_aire=(aire, ALUMINIO, "Tubos de aire del turbo, de aluminio", 14000), empalmes_silicona=(goma - ab, "#20407c", "Empalmes de silicona", 7000), abrazaderas_turbo=(ab, INOX, "Abrazaderas de los empalmes", 6000), valvula_descarga=(val, "#26262a", "Válvula de descarga", 3000),
                empalme_boca=(boca - une(aros), "#20407c", "Empalme de silicona de la mariposa", 3000), abrazaderas_boca=(une(aros), INOX, "Abrazaderas del empalme de la mariposa de fábrica", 2000))


def intercambiador():
    x1, x2, y1, y2 = -230.0, 330.0, 550.0, 590.0
    dep = lambda z1, z2, k: mf.Manifold.batch_hull([caja(x1 + k, x2 - k, y1 + k, y2 - k, z1 + k, z2 - k, 10)])
    m = dep(-292, -248, 0) + dep(-114, -70, 0) - dep(-292, -248, 3) - dep(-114, -70, 3)
    m += une([hacia_x(torneado([(0, 0), (r_, 0), (r_, 45.9), (0, 45.9)], 72), 1).translate((x2 - 4, 570, z)) for z, r_ in ((-270, 26), (-92, 28))])
    m -= une([barra(23, x2 - 10, x2 + 60, 570, z, 72) for z in (-270, -92)])
    # panal: tubos planos de pie y aletas entre ellos
    ancho = x2 - x1 - 12
    pasos = 47
    tubo = une([caja(x1 + 6 + ancho * k / pasos, x1 + 9.2 + ancho * k / pasos, y1 + 3, y2 - 3, -248.5, -113.5, 1) for k in range(pasos + 1)])
    al = une([mf.Manifold.cube((ancho, y2 - y1 - 10, .7)).translate((x1 + 6, y1 + 5, z)) for z in np.arange(-244, -115, 4.0)]) - tubo
    patas = une([caja(a, a + 30, y1 + 6, y2 - 6, TABLA, -291.9, 3) + caja(a - 12, a + 42, y1 - 2, y2, TABLA, TABLA + 4, 4) for a in (-190, 260)])
    return dict(intercambiador=(m + tubo + patas, ALUMINIO, "Intercambiador: enfría el aire que sale de los turbos", 16000), aletas_intercambiador=(al, "#8e9196", "Aletas del intercambiador", 6000))


def bajadas():
    p, son, cod = [], [], []
    for l in (1, -1):
        X, Y, Z = LADO[l]
        y, z = EJE[l]
        r = [(X - 33.9, y, z), *([(X - 46, y, z - 1), (X - 60, y - l * 2, z - 16), (X - 63, y - l * 8, z - 48)] if l > 0 else [(X - 41, y, z - 2), (X - 48, y + 2, z - 22), (X - 49, y + 9, z - 52)]), (X - 58, y - l * 24, z - 90), (X - 34, Y + l * 8, -196), (X - 8, Y, -210), (X + 30, Y, -212), (X + 110, Y, -212), (460, Y, -212)]
        a, u = SONDA[l]
        m = manguera(r, 31, 40, 8) + giro([(0, -44), (44, -44), (44, -34.05), (0, -34.05)], X, l) + dirige(cil(12, 40, n=48), a, u)
        m -= manguera(r, 28.6, 40, 8) + dirige(cil(9.05, 70, n=48), a, u) + mf.Manifold.cube((60, 100, 100), True).translate((480, Y, -212)) + mf.Manifold.cube((40, 100, 100), True).translate((X - 14.05, y, z))
        p.append(max(m.decompose(), key=lambda k: k.volume()))
        son.append(dirige(torneado([(0, 14), (5, 14), (5, 26), (8.9, 27), (8.9, 40.05), (12, 40.05), (12, 47), (9, 48), (9, 69), (6, 73), (0, 73)]), a, u) - m)
        cod += [giro([(0, -47), (5.5, -48), (5.5, -44.1), (0, -44.1)], X, l, 6).translate((0, 38 * math.cos(g), 38 * math.sin(g))) for g in np.radians((45, 135, 225, 315))]
    return dict(bajadas_turbo=(une(p), INOX, "Bajadas de escape de los turbos", 9000), sondas_turbo=(une(son), "#8d8a84", "Sondas de oxígeno, en las bajadas", 1500), tornillos_turbo=(une(cod) - une(p), "#77736c", "Tornillos de las bajadas", 1200))


def filtros():
    f, g = [], []
    for l in (1, -1):
        X = LADO[l][0] + XC + 24
        y, z = EJE[l]
        if l > 0:
            base, u = np.array([X + 26.0, y, z]), np.array([1.0, 0, 0])
        else:
            base, u = np.array([X + 50.0, y - 46, z + 30]), np.array([0, -.75, .66])
            u /= np.linalg.norm(u)
            c = [(X - 1, y, z), (X + 14, y, z), (X + 38, y - 9, z + 6), tuple(base - u * 4), tuple(base + u * 6)]
            g.append(manguera(c, 34, 40, 6) - manguera(c, 30.55, 40, 6) - barra(30.55, X - 40, X + 10, y, z, 72) - barra(60, X - 60, X + .5, y, z, 72))
        n = 36
        estrella = mf.CrossSection([[((44 if k % 2 else 39) * math.cos(math.pi * k / n), (44 if k % 2 else 39) * math.sin(math.pi * k / n)) for k in range(2 * n)]])
        f.append(dirige(mf.Manifold.extrude(estrella, 80, 0, 0, (.74, .74)).translate((0, 0, 12)), base, u) - dirige(cil(28, 78, n=64), base, u))
        aros = torneado([(30.55 if l > 0 else 28, -9), (35, -9), (35, 4), (47, 8), (48, 11), (48, 15), (30.55 if l > 0 else 28, 15)], 96) + torneado([(0, 91), (34, 91), (35, 93), (35, 97), (32, 100), (0, 100)], 96)
        g.append(dirige(aros, base, u) - f[-1])
    return dict(filtros_turbo=(une(f), "#a3201c", "Filtros de aire de los turbos", 9000), gomas_filtro_turbo=(une(g) - une(f), NEGRO, "Bocas de goma de los filtros", 6000))


def aceite():
    """Aceite a presión desde la toma del sensor, por una te, y retorno por gravedad a lo hondo del cárter."""
    fino, grueso = [], []
    for l in (1, -1):
        X = LADO[l][0] + 40
        y, z = EJE[l]
        fino.append(manguera(ALIMENTA[l] + [(X, y, z + 43), (X, y, z + 32)], 4.2, 24, 8))
        grueso.append(manguera([(X, y, z - 41), (X, y, z - 43)] + RETORNO[l], 8, 32, 8))
    racor = une([cil(7, 9, 7, 6).translate((LADO[l][0] + 40, EJE[l][0], EJE[l][1] + 30.05)) + cil(11, 7, 11, 6).translate((LADO[l][0] + 40, EJE[l][0], EJE[l][1] - 39.1)) for l in (1, -1)])
    fino = une(fino) - racor
    return dict(aceite_turbo=(fino, "#a9a69f", "Líneas de aceite a presión de los turbos", 5000), retorno_turbo=(une(grueso) - racor, NEGRO, "Retornos de aceite de los turbos", 4000), racores_turbo=(racor, "#35568f", "Racores del aceite de los turbos", 1000))


# del costado del bloque a cada turbo, y de vuelta a lo hondo del cárter (sitios, estimados)
ALIMENTA = {1: [(108, 106, 14), (106, 130, 16), (92, 180, 15), (64, 250, 8), (48, 300, 6)], -1: [(30, -111, -1), (32, -134, -6), (42, -190, -24), (45, -250, -34), (44, -290, -40)]}
RETORNO = {1: [(43, 314, -86), (30, 280, -98), (25, 240, -99), (24, 160, -101), (20, 110, -103), (17, 90, -104)], -1: [(42, -298, -137), (32, -262, -138), (31, -200, -139), (6, -130, -146), (-14, -86, -150)]}


def piezas():
    t = {l: turbo(l) for l in (1, -1)}
    par = lambda k: une([t[1][k], t[-1][k]])
    P = {f"turbo_{n}": (t[l]["turbina"], HIERRO, f"Turbo {n}: caja de la turbina", 9000) for l, n in ((1, "delantero"), (-1, "trasero"))}
    P.update(compresores_turbo=(par("compresor"), ALUMINIO, "Compresores de los turbos", 14000), centros_turbo=(par("centro"), "#83807b", "Centros de los turbos, con sus cojinetes", 4000),
             collares_turbo=(par("collar"), INOX, "Abrazaderas de las turbinas", 2000), actuadores_turbo=(par("actuador"), "#b08d3c", "Actuadores de la presión", 4000))
    P.update({f"rotor_turbo_{n}": (t[l]["rotor"], "#d3d1cb", f"Eje del turbo {n}, con sus dos ruedas", 6000, dict(tipo="turbo", eje=[0, *EJE[l]])) for l, n in ((1, "delantero"), (-1, "trasero"))})
    # los tres cables que cambian de camino
    el.CON_TURBO, el.SONDAS_TURBO = True, PUNTAS
    c = el.servicios()[0]
    dire = el.lineas()[0]["tubos_direccion"]
    el.CON_TURBO = False
    mazo = c["mazo"] - bajadas()["sondas_turbo"][0] - t[-1]["turbina"]
    P.update(mazo_turbo=(mazo, "#232327", "Mazo de cables, con las sondas nuevas", 5000), cable_positivo_turbo=(c["cable_positivo"], "#a3201c", "Cable positivo de la batería", 4000), cable_negativo_turbo=(c["cable_negativo"], "#1b1b1d", "Cable de masa", 3000))
    P["tubos_direccion_turbo"] = (dire, "#8d8f92", "Tubo de la dirección, desviado del turbo", 3700)
    for q in (bajadas(), tubos(), intercambiador(), filtros(), aceite()):
        P.update(q)
    P["empalmes_silicona"], P["abrazaderas_turbo"] = [(P[n][0] - P["compresores_turbo"][0], *P[n][1:]) for n in ("empalmes_silicona", "abrazaderas_turbo")]      # el rebaje que deja el caracol
    P["gomas_filtro_turbo"] = (P["gomas_filtro_turbo"][0] - P["compresores_turbo"][0], *P["gomas_filtro_turbo"][1:])
    return P


def grandes():
    """Lo que cambia con los TD04-15G: las cajas de los compresores y los ejes con sus ruedas."""
    t = {l: turbo(l, True) for l in (1, -1)}
    P = dict(compresores_15g=(une([t[1]["compresor"], t[-1]["compresor"]]), "#d9dadc", "Compresores TD04-15G, torneados para la rueda grande", 14000))
    P.update({f"rotor_15g_{n}": (t[l]["rotor"], "#c9a85a", f"Eje del turbo {n}, con la rueda 15G", 6000, dict(tipo="turbo", eje=[0, *EJE[l]])) for l, n in ((1, "delantero"), (-1, "trasero"))})
    return P


def main(motor, *carpetas):
    from mejoras_6g72 import QUITA
    P = piezas()
    fuera = set(QUITA.get("turbo", ()))
    hay, puestas = {p.get('n') for p in json.load(open(motor))['piezas']}, {}
    for c in carpetas:
        for f in Path(c).glob("*.stl"):
            if f.stem in hay - fuera and f.stem not in puestas:
                puestas[f.stem] = f
    L = {}
    for n, f in puestas.items():
        g = trimesh.load(f); g.merge_vertices()
        L[n] = mf.Manifold(mf.Mesh(g.vertices.astype(np.float32), g.faces.astype(np.uint32)))
    K = {n: q[0] for n, q in P.items()}
    N = list(K)
    for i, n in enumerate(N):
        print(n, K[n].num_tri(), round(K[n].volume() / 1000), "cm3", [round(v) for v in K[n].bounding_box()], len(K[n].decompose()), "trozos")
        for k, m in [*((k, K[k]) for k in N[i + 1:]), *L.items()]:
            c = K[n] ^ m
            if c.volume() > 8:
                print("   choca", n, k, round(c.volume()), [round(v) for v in c.bounding_box()])


if __name__ == "__main__":
    main(*sys.argv[1:])
