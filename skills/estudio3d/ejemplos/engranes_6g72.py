"""Interior de la caja manual F5M33-2-SNQR del 3000GT sin turbo de 1994: ejes, engranajes, sincronizadores, reversa, horquillas y diferencial.

Forma y sitio a lo largo: corte de la lámina 22A-6 y despieces 22A-41, -43, -66, -78, -87 y -95 del manual de cajas de Mitsubishi 1992-1996 (https://www.3sx.com).
Escala: el corte no trae medidas; se le da 0,78 mm por punto para que el rodamiento del diferencial mida 45 x 75 x 20.
Relaciones: tabla de la 22A-12, columna H. Dientes: 34, 33, 23 y 27 de Midwest Transmission; entrada 11-12-18, salida 29-16 y corona 55 del catálogo de cajas KM.
Los de 5a (20/27), 28, 24, 38 y 20 salen de las relaciones. Distancias entre ejes, del corte; cómo se doblan los ejes, módulos, ángulos, radios menores y diferencial por dentro, est.
Ejes, los del motor: x hacia la caja, z arriba, origen en el centro del cigüeñal; medidas en mm.
"""
import math

import manifold3d as mf
import numpy as np

from electrico_6g72 import barra, disco, en_x, une

C1, C2, C3 = 76.2, 79.3, 123.2                       # entrada-intermedio, intermedio-salida, salida-corona
RELACION = {"1": 3.090, "2": 1.833, "3": 1.217, "4": 0.888, "5": 0.741, "r": 3.166}
FINAL = 4.153


def tercero(a, b, ra, rb, lado):
    """Punto a distancias ra de a y rb de b, a un lado u otro de la recta a-b."""
    (ay, az), (by, bz) = a, b; d = math.hypot(by - ay, bz - az); u, v = (by - ay) / d, (bz - az) / d
    s = (ra * ra - rb * rb + d * d) / (2 * d); h = lado * math.sqrt(ra * ra - s * s)
    return ay + s * u - h * v, az + s * v + h * u


M_R = 2.7                                            # módulo de la reversa, de dientes rectos
E, D = (0.0, 0.0), (-186.0, -48.0)                   # entrada y diferencial (est.)
I = (-50.0, -math.sqrt(C1 ** 2 - 50 ** 2))           # intermedio
S = tercero(I, D, C2, C3, 1)                         # salida
L = tercero(E, I, M_R * (12 + 20) / 2, M_R * (38 + 20) / 2, -1)      # engranaje loco de la reversa
BARRAS = {"12": (62.0, -8.0), "34": (58.0, 30.0), "5": (46.0, 54.0)}     # barras de cambio
ALFA = math.radians(20)


def involuta(z, m, alfa, sube, baja, corre=0.0, juego=0.12, n=7):
    """Perfil de un engranaje con un diente en el ángulo 0; corre: desplazamiento del perfil en mm."""
    r, rb = m * z / 2, m * z / 2 * math.cos(alfa); inv = lambda a: math.tan(a) - a
    medio = math.pi / (2 * z) + corre * math.tan(alfa) / r - juego / (2 * r)
    rd, ra = r - baja, r + sube; lado = [(rd, 0)] if rd < rb else []
    for q in np.linspace(max(rd, rb), ra, n):
        lado.append((q, inv(math.acos(min(1, rb / q)))))
    ang = [(q, max(medio + inv(alfa) - a, 0.25 / q)) for q, a in lado]
    if rd < rb:
        ang[0] = (rd, ang[1][1])
    p = []
    for k in range(z):
        g = 2 * math.pi * k / z
        p += [(q * math.cos(g - a), q * math.sin(g - a)) for q, a in ang] + [(q * math.cos(g + a), q * math.sin(g + a)) for q, a in ang[::-1]]
    return mf.CrossSection([p])


def engrane(z, r, x1, x2, sube, beta=0.0, fase=0.0, corre=0.0, mn=None):
    """Engranaje de z dientes y radio primitivo r; beta con signo, grados; fase en radianes, a media cara."""
    m, b = 2 * r / z, math.radians(beta); mn = mn or m * math.cos(b); alfa = math.atan(math.tan(ALFA) / math.cos(b))
    giro = math.degrees((x2 - x1) * math.tan(b) / r); c = involuta(z, m, alfa, sube, 1.2 * mn - corre, corre)
    k = c.rotate(math.degrees(fase) - giro / 2).extrude(x2 - x1, max(1, int(abs(giro) / 3)), giro)
    pico = r + sube; bisel = mf.Manifold.cylinder(x2 - x1, pico - 1.2, pico - 1.2, 96) + mf.Manifold.cylinder(x2 - x1 - 2.4, pico + .1, pico + .1, 96).translate((0, 0, 1.2))
    return (k ^ mf.Manifold.batch_hull([bisel])).rotate((90, 0, 90)).translate((x1, 0, 0))


def encaja(z1, f1, z2, a, b):
    """Fase del segundo engranaje para que sus dientes entren en los huecos del primero."""
    psi = math.atan2(b[1] - a[1], b[0] - a[0]); p1 = (psi - f1) * z1 / (2 * math.pi)
    return psi + math.pi - (0.5 - p1) * 2 * math.pi / z2


def anillo(r1, r2, x1, x2, n=96):
    return barra(r2, x1, x2, 0, 0, n) - barra(r1, x1 - 1, x2 + 1, 0, 0, n)


def gira(*p, n=96):
    """Sólido de revolución: perfil (x, radio) cerrado contra el eje."""
    p = [(r, x) for x, r in p]; area = sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(p, p[1:] + p[:1]))
    return mf.CrossSection([p if area > 0 else p[::-1]]).revolve(n).rotate((90, 0, 90))


def estrias(r1, r2, x1, x2, n, lleno=0.5, fase=0.0):
    """Eje o cubo estriado: n dientes entre los radios r1 y r2."""
    p = []
    for k in range(n):
        g = 2 * math.pi * (k + fase) / n; a, b = math.pi * lleno / n * 1.15, math.pi * lleno / n * 0.85
        p += [(r1 * math.cos(g - a), r1 * math.sin(g - a)), (r2 * math.cos(g - b), r2 * math.sin(g - b)), (r2 * math.cos(g + b), r2 * math.sin(g + b)), (r1 * math.cos(g + a), r1 * math.sin(g + a))]
    return en_x(mf.CrossSection([p]), x1, x2)


def puntas(r1, r2, x1, x2, n, hacia):
    """Dientes de enganche con la punta en ángulo hacia el manguito (45 grados, lámina 22A-62)."""
    w = 0.44 * math.pi * r2 / n; h = (x2 - x1) * 0.45; t = []
    a, c, f = (x1, x2 - h, x2) if hacia > 0 else (x2, x1 + h, x1)
    for k in range(n):
        t.append(mf.Manifold.hull_points([(x, r, y) for r in (r1, r2) for x, y in ((a, -w), (a, w), (c, -w), (c, w), (f, 0))]).rotate((360 * k / n, 0, 0)))
    return une(t)


def agujas(r, x1, x2, n):
    """Rodamiento de agujas: n rodillos de 3 mm en su jaula."""
    j = anillo(r + 0.9, r + 2.1, x1, x2)
    return j + une([barra(1.5, x1 + 1.5, x2 - 1.5, (r + 1.5) * math.cos(2 * math.pi * k / n), (r + 1.5) * math.sin(2 * math.pi * k / n), 10) for k in range(n)])


def conico(r1, r2, x1, x2, hacia, n=16):
    """Rodamiento de rodillos cónicos: (aro interior con rodillos y jaula, pista exterior). hacia: lado del extremo ancho de los rodillos."""
    b, g = x2 - x1, r2 - r1; m = (x1 + x2) / 2; s = hacia
    e = lambda u: m + s * u * b / 2      # u de -1 a 1, hacia el lado ancho
    dentro = gira((e(-1), 0), (e(-1), r1 + g * .22), (e(-.75), r1 + g * .22), (e(.72), r1 + g * .38), (e(.72), r1 + g * .55), (e(1), r1 + g * .55), (e(1), 0))
    fuera = barra(r2, min(e(-.95), e(.8)), max(e(-.95), e(.8)), 0, 0, 128) - gira((e(-1.05), 0), (e(-1.05), r1 + g * .69), (e(.95), r1 + g * .90), (e(.95), 0), n=128)
    ry = lambda u: r1 + g * (.44 + .16 * (u + .75) / 1.45)
    rod = une([mf.Manifold.batch_hull([barra(g * .225, min(e(-.7), e(-.7) + s * .3), max(e(-.7), e(-.7) + s * .3), ry(-.7), 0, 16), barra(g * .245, min(e(.68), e(.68) - s * .3), max(e(.68), e(.68) - s * .3), ry(.68), 0, 16)]).rotate((360 * k / n, 0, 0)) for k in range(n)])
    return (dentro + rod) - barra(r1, x1 - 1, x2 + 1, 0, 0, 96), fuera


def tuerca(r, x1, x2):
    return en_x(disco(0, 0, r, 6), x1, x2) ^ barra(r * .97, x1, x2)


def al(m, c):
    return m.translate((0, *c))


def manguito(xc, medio, r_e, r_f, dientes, canal=(4.2, 5.0, 0.0)):
    """Manguito deslizante: estrías por dentro y canal de la horquilla por fuera."""
    m = barra(r_f, xc - medio, xc + medio, 0, 0, 128) - anillo(r_f - canal[1], r_f + 1, xc + canal[2] - canal[0], xc + canal[2] + canal[0], 128)
    return m - estrias(r_e - 2.2, r_e, xc - medio - 1, xc + medio + 1, dientes, 0.56)


def cubo(xc, r_eje, r_e, dientes, medio=7.0, boca=7.4):
    """Cubo del sincronizador, con tres ranuras para las chavetas."""
    m = estrias(r_e - 2.4, r_e - 0.2, xc - medio, xc + medio, dientes, 0.42) - anillo(r_eje + 5.5, r_e - 7, xc - medio - 1, xc - 2.5) - anillo(r_eje + 5.5, r_e - 7, xc + 2.5, xc + medio + 1) + anillo(r_eje, r_eje + 5.5, xc - boca, xc + boca)
    m -= barra(r_eje + .05, xc - 20, xc + 20, 0, 0) + estrias(r_eje - 1, r_eje + .9, xc - 20, xc + 20, 26, .55)
    ranura = mf.Manifold.cube((60, 9, 9)).translate((xc - 30, -4.5, r_e - 7.2))
    return m - une([ranura.rotate((120 * k, 0, 0)) for k in range(3)])


def chavetas(xc, r_e):
    """Tres chavetas con su lomo y los dos resortes de alambre que las empujan."""
    c = mf.Manifold.cube((12, 8, 4.4)).translate((xc - 6, -4, r_e - 6.9)) + mf.Manifold.batch_hull([mf.Manifold.cube((7, 7, .2)).translate((xc - 3.5, -3.5, r_e - 2.7)), mf.Manifold.cube((2, 7, .2)).translate((xc - 1, -3.5, r_e - 2.45))])
    a = mf.CrossSection([[(r_e - 7.75 + .7 * math.cos(q), .7 * math.sin(q)) for q in np.linspace(0, 2 * math.pi, 9)[:-1]]]).revolve(72, 320).rotate((90, 0, 90))
    aro = une([a.translate((xc + s * 5.2, 0, 0)).rotate((k, 0, 0)) for s, k in ((-1, 20), (1, 200))])
    return une([c.rotate((120 * k, 0, 0)) for k in range(3)]) + aro


def aro_sincro(xc, s, r_e, dientes, cerca, lejos, r_c, fino=2.6):
    """Anillo sincronizador de bronce, al lado s del cubo: cono por dentro con estrías finas y dientes de enganche por fuera."""
    a, b, c = (xc + s * v for v in (7.6, cerca, lejos))
    m = gira((a, 0), (a, r_c + fino), (b, r_c + fino), (b, r_e - 2.4), (c, r_e - 2.4), (c, 0)) - cono(xc, s, 7.0, lejos + 1, r_c, .15)
    m += puntas(r_e - 3, r_e - .3, min(b, c), max(b, c), dientes, -s)
    return m - une([mf.Manifold.cube((5, 9.6, 5)).translate((xc + s * 7.6 - 2.5, -4.8, r_c + fino - 4)).rotate((120 * k, 0, 0)) for k in range(3)])


def cono(xc, s, u1, u2, r_c, mas=0.0):
    """Cono de sincronización: 7 grados, más ancho hacia el engranaje."""
    r = lambda u: r_c - 1.9 + (u - 7.6) * math.tan(math.radians(7)) + mas
    return gira((xc + s * u1, 0), (xc + s * u1, r(u1)), (xc + s * u2, r(u2)), (xc + s * u2, 0))


def libre(z, r, x1, x2, sube, beta, fase, corre, xc, s, r_e, dientes, r_c, agujero, enganche, mn=None):
    """Engranaje que gira suelto en su eje hasta que el manguito lo engancha: dientes helicoidales, dientes de enganche y cono."""
    borde = x2 if s < 0 else x1; e1, e2 = enganche; a, b = sorted((xc + s * e1, xc + s * e2))
    m = engrane(z, r, x1, x2, sube, beta, fase, corre, mn)
    m += barra(r_c - 1, *sorted((borde - s * -.5, xc + s * (e1 - .5))), 0, 0) + puntas(r_e - 4, r_e - .3, a, b, dientes, -s) + barra(r_e - 3, a if s > 0 else a + 1, b if s < 0 else b - 1 + 1, 0, 0) + cono(xc, s, 7.9, e1 + .5, r_c)
    cara = x1 if s < 0 else x2
    if r > 38:
        m -= anillo(agujero + 7, r - 9, *sorted((cara - 1 if s < 0 else cara - 4, cara + 4 if s < 0 else cara + 1)))
    m -= une([barra(1.6, *sorted((borde - 40, borde + 40)), (agujero + r_c) / 2, 0, 12).rotate((120 * k + 30, 0, 0)) for k in range(3)])
    return m - barra(agujero, x1 - 40, x2 + 40, 0, 0)


def horquilla(x, ancho, c, r_f, rail, fondo=5.0, abre=78, barra_x=None):
    """Horquilla de cambio: medio anillo que entra en el canal del manguito y brazo hasta su barra."""
    y, z = rail[0] - c[0], rail[1] - c[1]; g = math.degrees(math.atan2(z, y)); h = ancho / 2
    arco = [(math.cos(math.radians(g + t)), math.sin(math.radians(g + t))) for t in np.linspace(-abre, abre, 40)]
    sector = mf.CrossSection([[(q * (r_f + 6.5), w * (r_f + 6.5)) for q, w in arco] + [(q * (r_f - fondo + .35), w * (r_f - fondo + .35)) for q, w in arco[::-1]]])
    brazo = mf.CrossSection.batch_hull([disco(y, z, 11, 40), *[disco((r_f + 4) * math.cos(math.radians(g + t)), (r_f + 4) * math.sin(math.radians(g + t)), 2.4, 16) for t in (-34, 34)]]) - disco(0, 0, r_f + 1.2, 128)
    return al(en_x(sector, x - h, x + h) + en_x(brazo, x - h, x + h), c) + barra(11, x - 11, x + 11, *rail, 48)


def piezas():
    """{nombre: (sólido, título, color, giro, corre)}; giro: eje o engranaje con el que da vueltas; corre: qué marcha la desliza."""
    P, acero, bronce, eje = {}, "#b9bbbd", "#b08d4a", "#a4a7ab"
    pon = lambda n, m, t, c=acero, giro="", corre="": P.__setitem__(n, (m, t, c, giro, corre))
    beta = 33.0; m45, m51, m53, m47, m71 = 2 * C1 / 45, 2 * C1 / 51, 2 * C2 / 53, 2 * C1 / 47, 2 * C3 / 71
    f = {}      # fases: los tallados en los ejes van a 0 y los sueltos se acomodan a ellos
    f["1"], f["2"] = encaja(11, 0, 34, E, I), encaja(18, 0, 33, E, I)
    f["3"], f["4"], f["5"] = encaja(28, 0, 23, I, E), encaja(24, 0, 27, I, E), encaja(20, 0, 27, I, E)
    f["4"] -= 3.2 * math.tan(math.radians(beta)) / (m51 * 13.5)      # el de 4a del intermedio es más ancho: su mitad cae 3,2 mm más atrás
    f["s"] = encaja(24, 0, 29, I, S); f["d"] = encaja(16, 0, 55, S, D); f["l"] = encaja(12, 0, 20, E, L); f["r"] = encaja(20, f["l"], 38, L, I)

    # --- eje de entrada: estrías del embrague, 1a, reversa y 2a talladas en el eje
    k = estrias(9.4, 10.8, 231, 258, 23, .5) + gira((228, 0), (228, 9), (231, 9.4), (258, 9.4), (260, 12), (268, 13.4), (318, 13.4), (318, 17.5), (342, 17.5), (342, 15), (387, 15), (387, 13.2), (407.8, 13.2), (407.8, 15), (426, 15), (426, 15.5), (505, 15.5), (505, 17), (527, 17), (527, 15.5), (578.5, 15.5), (578.5, 12.5), (590, 12.5), (591, 11.5), (591, 0))
    k += engrane(11, m45 * 5.5, 340.6, 357.4, 3.4, beta, 0, .55) + engrane(12, M_R * 6, 367, 386.6, 3.2, 0, 0, .5) + engrane(18, m51 * 9, 408.6, 425.4, 3.4, beta, 0, .8) + barra(22, 340.1, 340.7, 0, 0)
    k -= barra(3, 300, 600, 0, 0, 32) + une([barra(1.8, 0, 40, 0, 0, 16).rotate((0, 0, 90)).translate((x, 0, 0)) for x in (433, 492, 543)])
    k += estrias(15.4, 16.2, 455.7, 470.5, 26, .42) + estrias(15.4, 16.2, 564.1, 578.4, 26, .42)
    pon("eje_entrada", k, "Eje de entrada con 1ª, reversa y 2ª (11, 12 y 18 dientes)", eje, "e")

    # --- eje intermedio: 3a y 4a talladas en el eje
    k = gira((315, 0), (315, 14), (316, 15), (319, 16), (341, 16), (341, 15.5), (425.6, 15.5), (425.6, 21), (426, 21), (442, 20), (485, 20), (506, 20), (506, 16), (528, 16), (528, 14.5), (556, 14.5), (556, 12.5), (571, 12.5), (572, 11.5), (572, 0)) - barra(4, 300, 420, 0, 0, 32) - barra(10, 300, 322, 0, 0, 48)
    k += engrane(28, m51 * 14, 426.2, 441.6, 2.3, -beta, 0, -.4) + engrane(24, m51 * 12, 485.8, 505.6, 2.3, -beta, 0, -.2)
    k += estrias(15.4, 16.2, 377, 390.4, 26, .42)
    pon("eje_intermedio", al(k, I), "Eje intermedio con 3ª y 4ª (28 y 24 dientes)", eje, "i")
    k = engrane(20, m47 * 10, 533.8, 552.8, 2.4, -beta, 0, -.3) + barra(21, 528.2, 557, 0, 0) - barra(14.55, 520, 560, 0, 0)
    pon("engrane_5_intermedio", al(k, I), "Engranaje fijo de 5ª (20 dientes)", acero, "i")
    pon("tuercas_caja", tuerca(22, 579.3, 588) - barra(12.55, 570, 600, 0, 0), "Tuerca del eje de entrada (150 N·m)", "#8b8d90", "e")
    pon("tuerca_intermedio", al(tuerca(22, 557.2, 567) - barra(12.55, 550, 600, 0, 0), I), "Tuerca del eje intermedio (150 N·m)", "#8b8d90", "i")

    # --- eje de salida
    k = gira((284, 0), (284, 17.4), (307.4, 17.4), (308, 21), (341, 21), (345, 18), (482, 18), (486, 22), (505, 22), (505, 17.4), (528, 17.4), (528, 0)) + engrane(16, m71 * 8, 310, 341, 3.7, -beta * .8, 0, .7) + engrane(29, m53 * 14.5, 486.6, 504.8, 2.0, beta, f["s"], .2, 2 * C1 / 51 * math.cos(math.radians(beta)))
    pon("eje_salida", al(k - barra(9, 280, 540, 0, 0, 48), S), "Eje de salida (29 y 16 dientes)", eje, "s")

    # --- engranajes sueltos y sincronizadores
    gr = lambda z, m: m * z / 2
    s12, s34, s5 = dict(xc=383.5, r_e=39.5, dientes=42, r_c=33.5), dict(xc=463.1, r_e=38.0, dientes=39, r_c=32.0), dict(xc=571.2, r_e=33.5, dientes=36, r_c=27.5)
    N = 18.65
    for n, z, m, x1, x2, sube, b, corre, d, lado, eng, t, giro in (
            ("1", 34, m45, 341.6, 357.6, 2.0, -beta, -.55, s12, -1, (18.5, 21.8), "1ª", I), ("2", 33, m51, 409.0, 425.2, 1.9, -beta, -.8, s12, 1, (18.5, 21.8), "2ª", I),
            ("3", 23, m51, 426.2, 441.4, 3.1, beta, .4, s34, -1, (16.5, 19.6), "3ª", E), ("4", 27, m51, 484.8, 500.2, 2.7, beta, .2, s34, 1, (16.5, 19.6), "4ª", E), ("5", 27, m47, 533.8, 551.8, 2.9, beta, .3, s5, -1, (16.5, 19.4), "5ª", E)):
        k = libre(z, gr(z, m), x1, x2, sube, b, f[n], corre, d["xc"], lado, d["r_e"], d["dientes"], d["r_c"], N, eng)
        pon(f"engrane_{n}", al(k, giro), f"Engranaje de {t} ({z} dientes)", "#c3c1ba", n)
    pon("subengrane_4", anillo(21.5, gr(27, m51) - 4.5, 500.6, 502.8), "Subengranaje de 4ª, contra el ruido", "#9a9c9f", "4")
    pon("agujas_entrada", une([agujas(15.5, a, b, 26) for a, b in ((427, 455), (471.2, 500), (534.4, 563.4))]), "Rodamientos de agujas de 3ª, 4ª y 5ª", "#d2d4d6", "e")
    pon("agujas_intermedio", al(une([agujas(15.5, a, b, 26) for a, b in ((342, 375.4), (391.5, 425))]), I), "Rodamientos de agujas de 1ª y 2ª", "#d2d4d6", "i")

    pon("cubo_12", al(cubo(s12["xc"], 15.5, 39.5, 42), I), "Cubo de 1ª y 2ª", acero, "i")
    k = manguito(383.5, 12.5, 39.5, 47.0, 42, (3.8, 5.0, 5.7)) + engrane(38, M_R * 19, 371, 381.5, 2.7, 0, f["r"], -.5) - barra(38.5, 370, 397, 0, 0)
    k -= estrias(37.3, 39.5, 370, 398, 42, .56)
    pon("manguito_12", al(k, I), "Manguito de 1ª y 2ª, con los 38 dientes de la reversa", "#aeb0b3", "i", "12")
    pon("chavetas_12", al(chavetas(383.5, 39.5), I), "Chavetas y resortes de 1ª y 2ª", "#7f8184", "i")
    k = aro_sincro(383.5, -1, 39.5, 42, 14, 17, 33.5)
    pon("aro_1", al(k, I), "Anillo sincronizador de 1ª", bronce, "i")
    a = aro_sincro(383.5, 1, 39.5, 42, 14, 17, 33.5); fuera_ = cono(383.5, 1, 7.0, 19, 33.5, 2.0); medio_ = cono(383.5, 1, 7.0, 19, 33.5, 1.15)
    pon("aro_2", al(a - cono(383.5, 1, 7.0, 19, 33.5, 2.05), I), "Anillo exterior de 2ª", bronce, "i")
    pon("cono_2", al((fuera_ - medio_) ^ barra(60, 391.3, 400.4, 0, 0), I), "Cono de 2ª, entre los dos anillos", "#8d8f92", "2")
    pon("aro_2_interior", al((cono(383.5, 1, 7.0, 19, 33.5, 1.05) - cono(383.5, 1, 6, 20, 33.5, .12)) ^ barra(60, 391.3, 400.4, 0, 0), I), "Anillo interior de 2ª", bronce, "i")
    pon("cubo_34", cubo(463.1, 15.5, 38, 39), "Cubo de 3ª y 4ª", acero, "e")
    pon("manguito_34", manguito(463.1, 10.6, 38, 46.8, 39), "Manguito de 3ª y 4ª", "#aeb0b3", "e", "34")
    pon("chavetas_34", chavetas(463.1, 38), "Chavetas y resortes de 3ª y 4ª", "#7f8184", "e")
    pon("aros_34", aro_sincro(463.1, -1, 38, 39, 12.2, 15.2, 32) + aro_sincro(463.1, 1, 38, 39, 12.2, 15.2, 32), "Anillos sincronizadores de 3ª y 4ª (39 dientes)", bronce, "e")
    pon("cubo_5", cubo(571.2, 15.5, 33.5, 36), "Cubo de 5ª", acero, "e")
    pon("manguito_5", manguito(571.2, 10.6, 33.5, 41.6, 36), "Manguito de 5ª", "#aeb0b3", "e", "5")
    pon("chavetas_5", chavetas(571.2, 33.5), "Chavetas y resortes de 5ª", "#7f8184", "e")
    pon("aro_5", aro_sincro(571.2, -1, 33.5, 36, 12.2, 15.2, 27.5), "Anillo sincronizador de 5ª (36 dientes)", bronce, "e")
    pon("aro_freno_reversa", aro_sincro(571.2, 1, 33.5, 36, 12.2, 15.2, 27.5), "Anillo que frena el eje para meter reversa", bronce, "e")
    k = cono(571.2, 1, 8.2, 20.4, 27.5) + barra(30.5, 588.6, 591.8, 0, 0) - barra(23, 570, 600, 0, 0)
    pon("cono_freno_reversa", k, "Cono del freno de reversa, fijo a la tapa", "#8d8f92")

    # --- reversa: engranaje loco en su propio eje
    r20 = M_R * 10
    k = engrane(20, r20, 391.3, 407.2, 2.7, 0, f["l"], 0) + anillo(9.2, 15, 407, 409.4) - barra(9.2, 380, 412, 0, 0)
    pon("engrane_reversa", al(k, L), "Engranaje loco de reversa (20 dientes)", "#c3c1ba", "l", "r")
    pon("eje_reversa", al(barra(9, 341.3, 424.5, 0, 0) - barra(3.4, 410, 425, 0, 0, 24), L), "Eje de la reversa", eje)

    # --- rodamientos: lo que gira con cada eje y las pistas de la caja
    pistas = mf.Manifold()
    for n, c, giro, L_ in (("entrada", E, "e", ((17.5, 30, 319, 340, 1), (17, 36.5, 505.5, 526, -1))), ("intermedio", I, "i", ((16, 34, 319, 341, 1), (16, 32, 506.4, 527, -1))), ("salida", S, "s", ((17.4, 36.5, 287, 307.2, 1), (17.4, 36, 505.4, 527, -1))), ("diferencial", D, "d", ((22.5, 37.5, 221.5, 241.5, 1), (22.5, 37.5, 352, 372, -1)))):
        q = [conico(r1, r2, a, b, s) for r1, r2, a, b, s in L_]
        pon(f"rodamientos_{n}", al(q[0][0] + q[1][0], c), f"Rodamientos cónicos del {'diferencial' if n == 'diferencial' else 'eje ' + ('de ' if n != 'intermedio' else '') + n}", "#d2d4d6", giro); pistas += al(q[0][1] + q[1][1], c)
    pon("pistas_caja", pistas, "Pistas de los rodamientos", "#c9cbcd")

    # --- diferencial: corona con ocho tornillos, caja con dos ventanas, dos satélites y dos planetarios
    rc = m71 * 55 / 2
    aro = engrane(55, rc, 310.6, 339.4, 2.6, beta * .8, f["d"], -.7) - barra(84, 300, 325.6, 0, 0, 128) - barra(54.2, 300, 345, 0, 0, 128)
    ocho = [(63.5 * math.cos(math.pi * (2 * k + 1) / 8), 63.5 * math.sin(math.pi * (2 * k + 1) / 8)) for k in range(8)]
    pon("corona", al(aro - une([barra(5.2, 320, 345, *q, 24) for q in ocho]), D), "Corona del diferencial (55 dientes)", "#c3c1ba", "d")
    t = une([barra(5, 313, 339.6, *q, 24) + barra(9.2, 339.45, 341, *q, 32) + en_x(disco(*q, 8.4, 6), 340.9, 347) for q in ocho])
    pon("tornillos_corona", al(t, D), "Tornillos de la corona (135 N·m)", "#6f7174", "d")
    X0 = 296.0
    k = gira((220.5, 0), (220.5, 22.4), (242, 22.4), (242, 30), (247, 33), (262, 40), (280, 50), (286, 54), (306, 54), (312, 72), (325.4, 72), (325.4, 54), (340, 54), (344, 46), (351.6, 32), (351.6, 22.4), (373, 22.4), (373, 0))
    hueco = mf.Manifold.sphere(39.5, 96).translate((X0, 0, 0)) ^ barra(39, X0 - 29.6, X0 + 29.6, 0, 0)
    ventana = mf.Manifold.cube((44, 200, 46), True).translate((X0, 0, 0)) ^ barra(80, X0 - 21, X0 + 9.5, 0, 0)
    k = k - hueco - ventana - barra(19.2, 252, 340, 0, 0) - barra(13.6, 200, 400, 0, 0) - barra(7.6, -70, 70, 0, 0, 48).rotate((0, 90, 0)).translate((X0, 0, 0)) - une([barra(5.05, 311, 330, *q, 24) for q in ocho])
    pon("caja_diferencial", al(k, D), "Caja del diferencial", "#8f8d88", "d")
    zp, zs, mb = 10, 14, 3.7; rp, rs, cara = mb * zp / 2, mb * zs / 2, 9.5
    baja = 1 - cara / rp; cs = involuta(zs, mb, ALFA, .75 * mb, 1.15 * mb, 0, .5); cp = involuta(zp, mb, ALFA, .85 * mb, 1.0 * mb, 0, .5)
    plan = cs.extrude(cara, 0, 0, (baja, baja)).rotate((90, 0, 90))      # ancho en x = 0, se cierra hacia +x
    plan = plan.translate((X0 - rp, 0, 0)) + barra(24.5, X0 - rp - 5, X0 - rp + .1, 0, 0) + barra(18.9, 254, X0 - rp, 0, 0)
    planetas = (plan + plan.mirror((1, 0, 0)).translate((2 * X0, 0, 0))) - barra(13.5, 240, 350, 0, 0) - estrias(13.4, 14.3, 240, 350, 25, .5)
    f2 = 1 - cara / rs; sat = cp.extrude(cara, 0, 0, (f2, f2)).rotate((180, 0, 0)).translate((X0, 0, rs)) + mf.Manifold.cylinder(6, 18, 14, 64).translate((X0, 0, rs - .1))
    sat = (sat - mf.Manifold.cylinder(60, 7.6, 7.6, 48).translate((X0, 0, 0))) ^ mf.Manifold.sphere(38.2, 96).translate((X0, 0, 0))
    planetas = planetas - barra(8.2, -40, 40, 0, 0, 48).rotate((0, 90, 0)).translate((X0, 0, 0))
    pon("planetarios", al(planetas, D), "Planetarios del diferencial", "#c3c1ba", "d")
    pon("satelites", al(sat + sat.rotate((180, 0, 0)), D), "Satélites del diferencial", "#c3c1ba", "d")
    pon("eje_satelites", al(barra(7.5, -53, 53, 0, 0, 48).rotate((0, 90, 0)).translate((X0, 0, 0)), D), "Eje de los satélites", eje, "d")
    semi = barra(13.4, 200, 284, 0, 0) + barra(13.4, 308, 410, 0, 0) + estrias(13.3, 14.1, 262, 284, 25, .42) + estrias(13.3, 14.1, 308, 330, 25, .42)
    pon("semiejes", al(semi, D), "Puntas de los semiejes, cortadas", "#7d8084", "d")

    # --- cambio: tres barras, tres horquillas y las bolas de freno; collarín y horquilla del embrague
    for n, r, x1, x2, t in (("12", BARRAS["12"], 344, 502, "1ª y 2ª"), ("34", BARRAS["34"], 344, 502, "3ª y 4ª"), ("5", BARRAS["5"], 372, 586, "5ª y reversa")):
        b = barra(7, x1, x2, *r, 40) + mf.Manifold.cube((16, 10, 14)).translate((404 if n != "5" else 404, r[0] - 5, r[1] + 1)) - mf.Manifold.cube((8, 20, 9)).translate((408, r[0] - 10, r[1] + 7))
        P_ = {"12": (389.2, 7.2, I, 47.0), "34": (463.1, 8.0, E, 46.8), "5": (571.2, 8.0, E, 41.6)}[n]
        h = horquilla(*P_[:3], P_[3], r, abre={"12": 42, "34": 80, "5": 80}[n])
        if n == "12":
            h -= barra(19.5, 370, 410, 0, 0) + barra(24, 366, 387.2, 0, 0)
        pon(f"horquilla_{n}", h + b if n != "x" else h, f"Horquilla y barra de {t}", "#9b9a96", "", n)
    brazo = mf.Manifold.batch_hull([al(barra(5, 409.6, 413, 0, 17, 24), L), al(barra(5, 409.6, 413, 12, 12, 24), L), barra(8, 409.6, 413, 22, 60, 24)]) - al(barra(10.5, 400, 420, 0, 0), L)
    pon("palanca_reversa", brazo, "Palanca que corre la reversa", "#9b9a96", "", "r")
    tubo = anillo(14.2, 17, 268, 308.5) + (en_x(mf.CrossSection.batch_hull([disco(*q, 9, 32) for q in ((36, 0), (-18, 31), (-18, -31))]) + disco(0, 0, 32, 96), 308, 311.4) - barra(14.2, 300, 320, 0, 0)) + une([en_x(disco(*q, 5.6, 6), 303.5, 308.1) for q in ((36, 0), (-18, 31), (-18, -31))])
    pon("guia_collarin", tubo, "Guía del collarín", "#a9abae")
    aro_ = anillo(17.1, 21, 276, 298) + anillo(20.9, 30, 288, 291)
    bolas = une([mf.Manifold.sphere(3.6, 20).translate((282, 27.6 * math.cos(2 * math.pi * k / 14), 27.6 * math.sin(2 * math.pi * k / 14))) for k in range(14)])
    pon("collarin", aro_ + (anillo(20.9, 26.6, 277, 288.1) + anillo(28.8, 35, 276, 287.4) - une([mf.Manifold.sphere(3.7, 20).translate((282, 27.6 * math.cos(2 * math.pi * k / 14), 27.6 * math.sin(2 * math.pi * k / 14))) for k in range(14)])) + bolas, "Collarín del embrague", "#c9cbcd")
    h = mf.CrossSection.batch_hull([disco(0, 0, 32, 64), disco(-44, -17, 8)]) + mf.CrossSection.batch_hull([disco(34, 6, 12), disco(150, 58, 8)]) - disco(0, 0, 22, 96)
    pon("horquilla_embrague", en_x(h, 291.6, 296.4) + barra(4.5, 296.3, 311.4, -44, -17, 32) + barra(6, 296, 301, 150, 58, 32), "Horquilla del embrague", "#77797c")
    return P


if __name__ == "__main__":
    pares = dict(zip("12345", (34 / 11, 33 / 18, 28 / 23, 24 / 27, 20 / 27)))
    assert all(abs(pares[k] - RELACION[k]) < .002 for k in pares) and abs(38 / 12 - RELACION["r"]) < .002 and abs(29 / 24 * 55 / 16 - FINAL) < .002
    P = piezas(); L_ = [(n, q[0], np.array(q[0].bounding_box())) for n, q in P.items()]
    for n, m, _ in L_:
        assert m.status() == mf.Error.NoError and m.volume() > 100, (n, m.status(), m.volume())
    # cada marcha metida, con el eje de entrada en tres ángulos: los mismos giros que hace la página
    corre = {"12": {"1": -9.5, "2": 9.5}, "34": {"3": -8, "4": 8}, "5": {"5": -8, "r": 8}, "r": {"r": -20.6}}; dientes = {"1": 42, "2": 42, "3": 39, "4": 39, "5": 36, "r": 38}
    centro = dict(e=E, i=I, s=S, d=D, l=L, **dict.fromkeys("12", I), **dict.fromkeys("345", E))
    for m in ("n", *RELACION):
        peor = (0,)
        for a in (0, 7.3, 41.9):
            paso_, k = 360 / dientes.get(m, 1), 0 if m == "n" else 38 / 12 if m == "r" else pares[m]
            cerca = lambda x, y: x + round((y - x) / paso_) * paso_
            fi = 0 if m == "n" else cerca(a / k, 0) if m == "r" else cerca(-a / k, 0) if m in "12" else -cerca(a, 0) / k
            g = dict(e=a, i=fi, s=-fi * 24 / 29, d=fi * 24 / 29 * 16 / 55, l=-a * 12 / 20) | {"1": -a * 11 / 34, "2": -a * 18 / 33, "3": -fi * 28 / 23, "4": -fi * 24 / 27, "5": -fi * 20 / 27}
            q = []
            for n, (k_, _, _, giro, c) in P.items():
                y, z = centro.get(giro, (0, 0)); q.append((n, k_.translate((0, -y, -z)).rotate((g.get(giro, 0), 0, 0)).translate((corre.get(c, {}).get(m, 0), y, z))))
            q = [(n, k_, np.array(k_.bounding_box())) for n, k_ in q]
            for j, (n, k_, c) in enumerate(q):
                for n2, k2, d in q[j + 1:]:
                    if (c[:3] < d[3:]).all() and (d[:3] < c[3:]).all() and (v := (k_ ^ k2).volume()) > peor[0]:
                        peor = (v, n, n2, a)
        print("marcha", m, "peor choque", round(peor[0]), "mm³", *peor[1:])
        assert peor[0] < 60, peor
    malos = []
    for i, (a, m, c) in enumerate(L_):
        for b, k, d in L_[i + 1:]:
            if (c[:3] < d[3:]).all() and (d[:3] < c[3:]).all() and (v := (m ^ k).volume()) > 5:
                malos.append((a, b, round(v), [round(q) for q in (m ^ k).bounding_box()]))
    print(len(P), "piezas", sum(q[0].num_tri() for q in P.values()), "triángulos; intermedio", [round(v) for v in I], "salida", [round(v) for v in S], "reversa", [round(v) for v in L]); print(*malos, sep="\n")
