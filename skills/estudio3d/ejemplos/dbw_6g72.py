"""Acelerador electrónico del 6G72: mariposa Bosch de 68, su adaptador, el pedal y los cables que van a la Nexus S3.

Uso como comprobación de choques: python dbw_6g72.py motor.json carpeta_stl... [aspirado|turbo]
Forma y proporciones: dibujo de la ficha de Bosch Motorsport (la de 82, con 75 x 75 entre tornillos y 90 de brida; https://www.bosch-motorsport.com) llevado a 68,
y fotos del juego de Outsider Garage para el 3000GT (https://outsidergarage.com/products/mitsubishi-3000gt-complete-dbw-conversion-kits), que gira la mariposa respecto a la brida.
Estimados: 65,5 entre tornillos, largo 75, engranajes y motor de dentro, todas las medidas del pedal y el camino de los cables."""
import math

import manifold3d as mf
import numpy as np

import electrico_6g72 as el
import exterior_6g72 as x
from electrico_6g72 import TABLA, aprieta, barra, caja, cil, en, flexible, hacia_x, manguera, torneado, une
from exterior_6g72 import dcuadro, dprisma, dtubo, fragua

YT, ZT = x.MARIPOSA
CARA, PLANO, FIN = 183.6, 206.0, 281.0     # x de la cara del pleno, de la unión del adaptador con la Bosch y de la boca de entrada
XE = PLANO + 34.0                          # x del eje
LADEO = -16.0                              # grados que gira la mariposa sobre el eje del aire; Bosch admite 20
TORN = [(a, c) for a in (-32.75, 32.75) for c in (-32.75, 32.75)]
Y1, Y2 = 57.0, 82.0                        # tapa de los engranajes, desde el centro
ZI, ZM = -32.0, -60.0                      # ejes del engranaje intermedio y del motor
PIVOTE = (-362.0, -510.0, -122.0)          # del pedal
ALUMINIO, NEGRO, ACERO = "#c4c6c8", "#1d1d20", "#b9b7b1"

# se dibuja con la tapa hacia +y y se da la vuelta: con el motor abajo, en el dibujo de Bosch la tapa mira al salpicadero
gira = lambda m: m.mirror((0, 1, 0)).rotate((LADEO, 0, 0)).translate((0, YT, ZT))
en_y = lambda r, y1, y2, a, c, n=48: cil(r, y2 - y1, n=n).rotate((-90, 0, 0)).translate((a, y1, c))
canto = lambda s, y1, y2: mf.Manifold.extrude(s, y2 - y1).transform(np.array([[1, 0, 0, 0], [0, 0, 1, y1], [0, 1, 0, 0]], float))      # dibujo (x, z)


def rueda(n, y1, y2, z, fase=0.0, agujero=3.0):
    """Engranaje de módulo 1 con el eje en y; `fase` en dientes."""
    p = [(r * math.cos(t), r * math.sin(t)) for k in range(n) for r, d in ((n / 2 - 1.15, -.36), (n / 2 + .85, -.13), (n / 2 + .85, .13), (n / 2 - 1.15, .36)) for t in ((k + fase + d) * 2 * math.pi / n,)]
    return canto(mf.CrossSection([p]).translate((XE, z)), y1, y2) - en_y(agujero, y1 - 1, y2 + 1, XE, z)


def mariposa():
    r = lambda a, b: np.hypot(a, b)
    ovalo = lambda a, z, k: np.hypot(a - XE, np.maximum(np.abs(z + 26) - 32, 0)) - k      # largo de la tapa: del eje de la mariposa al del motor
    mas = [(lambda a, y, z: dprisma(r(y, z) - 42.5, a, PLANO, PLANO + 8, 1), 3), (lambda a, y, z: dprisma(r(y, z) - 39.5, a, PLANO, 250, 2), 4), (lambda a, y, z: dprisma(r(y, z) - 38.2, a, 245, FIN, 1), 1.5),
           *[(lambda a, y, z, q=q: dprisma(r(y - q[0], z - q[1]) - 7, a, PLANO, PLANO + 40, 1.2), 5) for q in TORN],
           (lambda a, y, z: dprisma(r(a - XE, z) - 11, y, -56, -30, 1.5), 5), (lambda a, y, z: dprisma(r(a - XE, z - ZM) - 22, y, -34, Y1, 6), 5),
           (lambda a, y, z: dprisma(ovalo(a, z, 32), y, 46, Y1 + 9, 1.5), 4), (lambda a, y, z: dprisma(dcuadro(a - XE, z + 36, 14, 14, 3), y, -28, 50, 2), 5)]
    d = fragua(1.0, ((200, 288), (-62, 72), (-98, 48)), mas)
    hueco = [barra(34, 200, 290, 0, 0, 160), mf.Manifold.cube((20, 200, 200)).translate((PLANO - 20, -100, -120)), en_y(4.05, -60, 70, XE, 0), en_y(7, -57, -46, XE, 0), en_y(18.2, -30, 70, XE, ZM, 72)]
    hueco += [canto(mf.CrossSection.batch_hull([mf.CrossSection.circle(28, 72).translate((XE, c)) for c in (-58, 6)]), Y1, Y1 + 20)] + [barra(3.3, 200, 260, *q, 32) + barra(6.2, PLANO + 40, 262, *q, 40) for q in TORN]
    hueco += [barra(41, a, a + 1.6, 0, 0, 128) - barra(37.4, a - 1, a + 3, 0, 0, 128) for a in (268, 273)]                     # canales de la boca
    cuerpo, _ = x.corta(d, hueco)
    # tapa negra con sus nervios, y el enchufe de seis patas mirando a la entrada del aire
    forma = lambda k: mf.CrossSection.batch_hull([mf.CrossSection.circle(k, 72).translate((XE, c)) for c in (-58, 6)])
    tapa = canto(forma(32.5), Y1 + 9.05, Y1 + 14) + canto(forma(30), Y1 + 13, Y2) - canto(forma(28), Y1 + 8, Y2 - 2.5)
    tapa += une([mf.Manifold.cube((1.6, 1.8, 26)).translate((XE - 21 + 6 * k, Y2 - .1, -14 + 1.2 * abs(k - 3.5))) for k in range(8)]) + en_y(6, Y2 - 1, Y2 + 2, XE, 0) + en_y(4.5, Y2 - 1, Y2 + 1, XE - 12, -48)
    tapa += caja(XE + 24, FIN - 5, 58, 80, -74, -46, 3) - caja(XE + 32, FIN, 60.5, 77.5, -71.5, -48.5, 2)
    tapa += une([barra(.7, XE + 28, FIN - 7, y, z, 12) for y in (65, 73) for z in (-67, -60, -53)])
    tapa -= cuerpo
    grapas = une([caja(XE + a - 6, XE + a + 6, Y1 + 3, Y1 + 15.2, *sorted((s * 1 + c, s * 3.4 + c)), .8) + caja(XE + a - 6, XE + a + 6, Y1 + 14.05, Y1 + 15.2, *sorted((c - s * 5, c + s * 3.4)), .8) for a, c, s in ((-10, 38.6, 1), (10, 38.6, 1), (-10, -90.6, -1), (10, -90.6, -1))])
    lados = une([caja(XE + s * 34 - 1.2, XE + s * 34 + 1.2, Y1 + 3, Y1 + 15.2, z - 6, z + 6, .8) + caja(*sorted((XE + s * 28, XE + s * 35.2)), Y1 + 14.05, Y1 + 15.2, z - 6, z + 6, .8) for s, z in ((-1, -8), (-1, -44), (1, -10))])
    grapas = grapas + lados - cuerpo - tapa
    # lo que gira con el eje, y los otros dos ejes del reductor
    vis = une([hacia_x(cil(1.5, 6, n=20).translate((0, 0, -2)) + cil(2.9, 1.4, n=32).translate((0, 0, 3.7)), 1).translate((0, k, 0)) for k in (-16, 16)]).rotate((0, 7, 0)).translate((XE, 0, 0))
    disco = cil(33.6, 1.8, n=160).translate((0, 0, -.9)).rotate((0, 97, 0)).translate((XE, 0, 0))
    eje = en_y(4, -55, Y1 + 9, XE, 0) + en_y(6.8, -56, -47, XE, 0) + disco + vis + rueda(44, Y1 + 2, Y1 + 8, 0)
    medio = rueda(20, Y1 + 2, Y1 + 8.6, ZI, .5, 2.7) + rueda(44, Y1 + 8.5, Y1 + 14, ZI, 0, 2.7)
    pinon = rueda(12, Y1 + 9, Y1 + 14, ZM, .5, 1.7)
    motor = en_y(17.8, -28, Y1 + 1, XE, ZM, 72) + en_y(6, Y1 + .9, Y1 + 5, XE, ZM) + en_y(1.6, Y1, Y1 + 15, XE, ZM) + en_y(2.5, Y1 - 1, Y1 + 15.5, XE, ZI)
    motor -= cuerpo
    # adaptador: una boca que baja de 68 a 60 y ocho agujeros
    a16 = [np.array([c * math.cos(math.radians(LADEO)) - d * math.sin(math.radians(LADEO)), c * math.sin(math.radians(LADEO)) + d * math.cos(math.radians(LADEO))]) for c, d in TORN]
    ocho = [np.array(q) for q in ((-32, -32), (-32, 32), (32, -32), (32, 32))]
    s = mf.CrossSection.circle(43.5, 160) + mf.CrossSection.square((74, 74), True).offset(4, mf.JoinType.Round, quality=48)
    for q, k in [(q, 10.5) for q in ocho] + [(q, 7.5) for q in a16]:
        s += mf.CrossSection.circle(k, 64).translate(tuple(q))
    s = s.offset(1.5, mf.JoinType.Round, quality=48).offset(-3, mf.JoinType.Round, quality=48).offset(1.5, mf.JoinType.Round, quality=48)
    ad = el.en_x(s, CARA, PLANO - .05) - hacia_x(torneado([(0, CARA - 1), (30, CARA - 1), (30, CARA + 1), (34, PLANO - 2), (34, PLANO + 1), (0, PLANO + 1)], 160), 1)
    ad -= une([barra(4.4, 180, 210, *q, 32) + barra(9.0, 195, 210, *q, 48) for q in ocho] + [barra(2.55, PLANO - 14, 210, *q, 24) for q in a16])
    canal = lambda a, c, R, e=2: barra(R + e, a, c, 0, 0, 160) - barra(R, a - 1, c + 1, 0, 0, 160)
    ad -= canal(PLANO - 1.8, PLANO + 1, 36.2) + canal(CARA - 1, CARA + 1.8, 32)
    sellos = [canal(PLANO - 1.75, PLANO - .02, 36.25, 1.9), canal(CARA + .02, CARA + 1.75, 32.05, 1.9)]
    plano = lambda m: m.translate((0, YT, ZT))
    largos = une([barra(2.5, PLANO - 12, PLANO + 41, *q, 24) + barra(5.5, PLANO + 40.05, PLANO + 41.4, *q, 40) + barra(5, PLANO + 41.4, PLANO + 47.4, *q, 40) - hacia_x(mf.Manifold.extrude(mf.CrossSection.circle(2.9, 6), 4), 1).translate((PLANO + 44, *q)) for q in TORN]) - barra(38.22, 200, 300, 0, 0, 160)
    suelta = dict(tipo="mariposa", ladeo=LADEO, capa="dentro")
    pon = lambda z, k: dict(suelta, eje=[XE, YT - z * math.sin(math.radians(LADEO)), ZT + z * math.cos(math.radians(LADEO))], k=k)
    return {"mariposa_bosch": (gira(cuerpo), ALUMINIO, "Mariposa electrónica Bosch de 68 mm, cuerpo", 15000), "tapa_bosch": (gira(tapa), NEGRO, "Tapa de la mariposa electrónica, con su enchufe", 14000),
            "grapas_bosch": (gira(grapas), INOX_, "Grapas de la tapa de la mariposa", 1500), "disco_bosch": (gira(eje), "#c2a45a", "Disco y eje de la mariposa electrónica", 6000, pon(0, 1)),
            "engranaje_bosch": (gira(medio), "#e4e0d2", "Engranaje intermedio de la mariposa", 5000, pon(ZI, -2.2)), "pinon_bosch": (gira(pinon), "#c9a24a", "Piñón del motor de la mariposa", 1500, pon(ZM, 8.07)),
            "motor_bosch": (gira(motor), ACERO, "Motor eléctrico de la mariposa", 2500, dict(capa="dentro")), "tornillos_bosch": (gira(largos), "#b99a4e", "Tornillos largos de la mariposa electrónica", 4000),
            "adaptador_dbw": (plano(ad), "#d5d8da", "Adaptador de aluminio, del pleno a la mariposa electrónica", 9000), "sellos_dbw": (plano(sellos[0] + sellos[1]), "#141416", "Sellos de goma del adaptador", 3000)}


INOX_ = "#cfd0d0"


def aire():
    """La manguera que llega a la boca nueva, más ancha: la del motor sin turbo y la del turbo."""
    import turbo_6g72 as tu
    y, z = YT, ZT
    vuelta = lambda p: hacia_x(torneado(p, 128), 1).translate((0, y, z))
    perfil = lambda r, r1: [(r1, 260), (r1, 283), (r, 288)] + [q for k in (289, 299, 309, 319) for q in ((r, k), (r + 5, k + 3.5), (r + 5, k + 5), (r, k + 8.5))] + [(r, 352)]
    # tomas del respiradero, a un lado, y de la caja resonadora, debajo: las mismas de la de fábrica
    lado = lambda r, a, c: cil(r, c - a, n=48).rotate((-90, 0, 0)).translate((el.TOMA_AIRE, y + a, z))
    lleno, vacio = [vuelta([(0, 260)] + perfil(r, r1) + [(0, 352)]) for r, r1 in ((39, 41.4), (36.7, 38.3))]
    man = lleno + lado(5.2, 37.5, 60) + lado(5.8, 54, 57) + cil(21, 24, n=64).translate((el.CUELLO_CAJA, y, z - 60)) - vacio - barra(38.3, 250, 283, y, z, 128) - barra(36.7, 340, 360, y, z, 128) - lado(3.6, 30, 62) - cil(18.5, 40, n=64).translate((el.CUELLO_CAJA, y, z - 62))
    aro = lambda r, a: barra(r + 2, a, a + 10, y, z, 96) - barra(r + .02, a - 1, a + 11, y, z, 128) + caja(a + 1, a + 9, y - 8, y + 8, z + r + 1, z + r + 11, 2)
    goma = vuelta([(38.3, 260), (42, 260), (42, 283), (32.5, 294), (32.5, 306), (28.05, 306), (28.05, 292), (38.3, 282)])
    return {"manguera_aire_ancha": (man, NEGRO, "Manguera de aire, con boca para la mariposa de 68 mm", 9000, dict(si="aspirado", capa="dentro")), "abrazaderas_aire_ancha": (aro(41.4, 266) + aro(39, 339), INOX_, "Abrazaderas de la manguera de aire ancha", 3000, dict(si="aspirado", capa="dentro")),
            "empalme_bosch_turbo": (goma - manguera(tu.rutas()["frio"], 28.05, 40, 8), "#20407c", "Empalme de silicona, para la mariposa de 68 mm", 4000, dict(si="turbo", capa="dentro")),
            "abrazaderas_bosch_turbo": (une([barra(r + 1.4, a - 4, a + 4, y, z, 96) - barra(r + .02, a - 5, a + 5, y, z, 128) + caja(a - 4, a + 4, y - 6, y + 6, z + r, z + r + 7, 1) - goma for r, a in ((42, 272), (32.5, 300))]), INOX_, "Abrazaderas del empalme de la mariposa", 3000, dict(si="turbo", capa="dentro"))}


def cierres():
    """Sin la caja de ralentí, el agua vuelve directa por una sola manguera, y la toma de vacío que sobra en el pleno se tapa."""
    (a0, a1), (c0, c1) = [[np.array(q, float) for q in p] for p in x.AGUA_TERMOSTATO]
    u, v = (a1 - a0) / np.linalg.norm(a1 - a0), (c1 - c0) / np.linalg.norm(c1 - c0)
    m = flexible([tuple(q) for q in (a1 - u * 15, a1 - u * 6, a1 + u * 8, (212, -66, 284), (226, -92, 287), (240, -117, 283), c1 + v * 6, c1 - v * 6, c1 - v * 15)], 8, 4)
    m -= x.dirige(cil(5.7, 15.5), a1 - u * 15.5, u) + x.dirige(cil(5.7, 15.5), c1 - v * 15.5, v)
    t0, t1 = x.TOMA_CUERPO
    w = (t1 - t0) / np.linalg.norm(t1 - t0)
    tapon = x.dirige(torneado([(0, 0), (5, 0), (5, 15), (4, 17), (0, 17)], 40), t1 - w * 12, w) - x.dirige(cil(3.8, 13), t1 - w * 13, w)
    return {"puente_agua": (m, NEGRO, "Manguera que une las dos tomas de agua que quedan libres", 4000, dict(capa="dentro")), "abrazaderas_puente": (x.dirige(aprieta(8), a1 - u * 10, u) + x.dirige(aprieta(8), c1 - v * 10, v), INOX_, "Abrazaderas de la manguera de agua corta", 1500, dict(capa="dentro")),
            "tapon_vacio": (tapon, NEGRO, "Tapón de la toma de vacío que sobra", 600, dict(capa="dentro"))}


def pedal():
    """El pedal de aluminio de la foto, con su placa y su sensor doble, en un pie sobre el banco."""
    xp, yp, zp = PIVOTE
    pie = caja(xp - 60, xp + 41, yp - 48, yp + 48, TABLA + .05, TABLA + 6, 6) + caja(xp + 27, xp + 35, yp - 44, yp + 44, TABLA + 5, zp + 34, 1) + une([canto(mf.CrossSection.hull_points([(xp + 28, TABLA + 5), (xp - 10, TABLA + 5), (xp + 28, TABLA + 60)]), yp + s * 41 - 2, yp + s * 41 + 2) for s in (-1, 1)])
    placa = lambda y1, y2, z1, z2, a=xp + 19, c=xp + 26.95: mf.Manifold.extrude(mf.CrossSection.square((y2 - y1 - 8, z2 - z1 - 8)).translate((y1 + 4, z1 + 4)).offset(4, mf.JoinType.Round, quality=32), c - a).transform(np.array([[0, 0, 1, a], [1, 0, 0, 0], [0, 1, 0, 0]], float))
    base = placa(yp - 38, yp + 38, zp - 62, zp + 28) - placa(yp - 20, yp + 24, zp - 50, zp - 18, xp + 10, xp + 40)
    ps = [(yp + a, zp + c) for a in (-31, 31) for c in (-54, 20)]
    tor = une([barra(6.5, xp + 13, xp + 18.95, *q, 40) - hacia_x(mf.Manifold.extrude(mf.CrossSection.circle(3.4, 6), 5), 1).translate((xp + 10, *q)) + barra(2.9, xp + 18, xp + 39, *q, 24) + hacia_x(mf.Manifold.extrude(mf.CrossSection.circle(6.5, 6), 5), 1).translate((xp + 35.05, *q)) for q in ps])
    base -= une([barra(3.1, xp + 10, xp + 50, *q, 24) for q in ps])
    pie -= une([barra(3.1, xp + 10, xp + 50, *q, 24) for q in ps])
    # horquilla de chapa con el sensor a un lado
    oreja = canto(mf.CrossSection.batch_hull([mf.CrossSection.circle(11, 48).translate((xp, zp)), mf.CrossSection.square((2, 34), True).translate((xp + 18, zp))]), -1.5, 1.5)
    horq = une([oreja.translate((0, yp + s * 20, 0)) for s in (-1, 1)]) + caja(xp + 16, xp + 18.95, yp - 21.5, yp + 21.5, zp - 17, zp + 17, 1) - en_y(4.1, yp - 60, yp + 60, xp, zp)
    sensor = en_y(17, yp + 21.6, yp + 38, xp, zp, 72) + en_y(13, yp + 37, yp + 41, xp, zp, 64) + caja(xp - 9, xp + 9, yp + 23, yp + 37, zp + 12, zp + 34, 2) - caja(xp - 7, xp + 7, yp + 25, yp + 35, zp + 22, zp + 40, 1.5) - en_y(4.2, yp + 15, yp + 36, xp, zp)
    sensor += une([cil(.7, 10, n=12).translate((xp + a, yp + c, zp + 21)) for a in (-4, 0, 4) for c in (28, 32)])
    # lo que se mueve: eje, brazo de chapa, muelle y la placa del pie, con sus hoyuelos y su tope
    u, w = np.array([-.5, 0, -.866]), np.array([-.866, 0, .5])      # a lo largo de la placa, hacia abajo, y hacia quien pisa
    c = np.array([xp - 40, yp, zp - 112])
    T = np.array([[*q, 0] for q in np.array([u, [0, 1, 0], w]).T], float)
    T[:, 3] = c
    s = mf.CrossSection([[(-62, -24), (56, -24), (56, 34), (2, 34), (-20, 24), (-62, 24)]]).offset(-6, mf.JoinType.Round, quality=48).offset(6, mf.JoinType.Round, quality=48)
    pad = mf.Manifold.extrude(s, 8) - une([cil(3.4, 3, n=32).translate((-50 + 13 * i, -15 + 13 * j + (6.5 if i % 2 else 0), 6.5)) for i in range(7) for j in range(3 if i < 3 else 4) if -15 + 13 * j + (6.5 if i % 2 else 0) < (20 if i < 4 else 30)])
    pad += cil(9, 9, n=40).translate((44, -10, -9)) + cil(3, 14, n=24).translate((44, -10, -14))      # tope ajustable
    pad = pad.transform(T)
    brazo = [(xp, zp), (xp, zp - 38), (xp - 10, zp - 72), tuple((c - w * 3)[[0, 2]])]
    tira = une([mf.Manifold.batch_hull([en_y(5, yp - 9, yp + 9, *a, 24), en_y(5, yp - 9, yp + 9, *b, 24)]) for a, b in zip(brazo, brazo[1:])]) + en_y(10, yp - 9, yp + 9, xp, zp)
    ejes = en_y(4, yp - 25, yp + 35.5, xp, zp) + en_y(7, yp - 29, yp - 22, xp, zp, 6)
    muelle = manguera([(xp + 8.6 * math.cos(t), yp - 18 + .32 * t, zp + 8.6 * math.sin(t)) for t in np.linspace(0, 2 * math.pi * 3.5, 80)], .9, 8, 1) - tira
    fuera = dict(capa="banco")
    mueve = dict(tipo="mariposa", eje=list(PIVOTE), k=-15 / 74, pedal=1, capa="banco")
    return {"pie_pedal": (pie, "#6d7176", "Pie del pedal en el banco", 1500, fuera), "placa_pedal": (base, "#232327", "Placa del pedal para el 3000GT", 3000, fuera), "horquilla_pedal": (horq + tor - sensor, ACERO, "Horquilla y tornillos del pedal", 5000, fuera),
            "sensor_pedal": (sensor, NEGRO, "Sensor doble del pedal", 3000, fuera), "brazo_pedal": (tira + ejes - pad, ACERO, "Brazo y eje del pedal", 3000, mueve), "placa_pie": (pad, "#26272b", "Pedal del acelerador electrónico", 9000, mueve), "muelle_pedal": (muelle, "#3a3b40", "Resorte del pedal", 3500, fuera)}


def enchufes():
    """Los dos del mazo: seis patas en la mariposa y seis en el pedal."""
    xp, yp, zp = PIVOTE
    a = gira(caja(XE + 33, FIN + 10, 60.8, 77.2, -71.2, -48.8, 1.8) - une([barra(1, XE + 20, FIN - 6.9, y, z, 12) for y in (65, 73) for z in (-67, -60, -53)]) + caja(FIN - 4.9, FIN + 3, 59, 79, -73, -47, 2))
    b = caja(xp - 6.8, xp + 6.8, yp + 25.2, yp + 34.8, zp + 23, zp + 46, 1.4) - une([cil(1, 12, n=12).translate((xp + k, yp + c, zp + 20)) for k in (-4, 0, 4) for c in (28, 32)])
    return {"enchufes_dbw": (a + b, "#2b2c31", "Enchufes de la mariposa y del pedal electrónicos", 2500, dict(capa="dentro"))}


def piezas(sondas=None, turbina=None):
    """`sondas` y `turbina`: lo que el mazo del turbo tiene que esquivar."""
    import turbo_6g72 as tu
    P = mariposa() | aire() | cierres() | pedal() | enchufes()
    el.DBW = True
    for n, turbo in (("aspirado", False), ("turbo", True)):
        el.CON_TURBO, el.SONDAS_TURBO = turbo, tu.PUNTAS if turbo else el.SONDAS_TURBO
        m = el.servicios()[0]["mazo"] - une([P[k][0] for k in ("enchufes_dbw", "tapa_bosch", "sensor_pedal")])
        if turbo:
            m -= tu.bajadas()["sondas_turbo"][0] + tu.turbo(-1)["turbina"]
        P[f"mazo_dbw_{n}"] = (max(m.decompose(), key=lambda k: k.volume()), "#232327", "Mazo de cables, con acelerador electrónico", 5000, dict(si=n, capa="dentro"))
    el.DBW = el.CON_TURBO = False
    return P


def main(motor, *carpetas):
    """Choques de lo nuevo con lo que se queda, sin turbo y con él, y de lo que se mueve en todo su recorrido, en mm3."""
    import json
    from pathlib import Path

    import trimesh

    import mejoras_6g72 as me
    D = json.load(open(motor))
    solido = lambda m: m if isinstance(m, mf.Manifold) else mf.Manifold(mf.Mesh(np.asarray(m.vertices, np.float32), np.asarray(m.faces, np.uint32)))
    fijas, solo = {}, [k for k in carpetas if k in ("aspirado", "turbo")]
    for p in D["piezas"]:
        f = next((Path(c) / f"{p['n']}.stl" for c in carpetas if p.get("n") and (Path(c) / f"{p['n']}.stl").exists()), None)
        if f and p["tipo"] in ("fija", "gira", "ventilador", "llave", "culata", "tapas") and p["n"] not in ("aceite", "anticongelante"):
            fijas[p["n"]] = solido(trimesh.load(f, process=True))
    P = piezas()
    T = {n: solido(q[0]) for n, q in me.turbo_6g72.piezas().items()}
    corta = lambda a, b: all(p < q for p, q in zip(a.bounding_box()[:3], b.bounding_box()[3:])) and all(p < q for p, q in zip(b.bounding_box()[:3], a.bounding_box()[3:])) and (a ^ b).volume() or 0
    for modo, resto, sin in (("aspirado", fijas, ()), ("turbo", fijas | T, me.QUITA["turbo"])):
        hay = {n: (q[0], q[4] if len(q) > 4 else {}) for n, q in P.items() if (q[4] if len(q) > 4 else {}).get("si", modo) == modo}
        if solo and modo not in solo:
            continue
        resto = {n: m for n, m in resto.items() if n not in me.QUITA["acelerador"] and n not in sin}
        L = list(hay)
        for i, n in enumerate(L):
            m, o = hay[n]
            for a in (range(0, 75, 15) if o.get("tipo") else (0,)):
                q = m
                if a:
                    l, e = o.get("ladeo", 0), np.array(o["eje"])
                    q = m.translate(tuple(-e)).rotate((-l, 0, 0)).rotate((0, a * o["k"], 0)).rotate((l, 0, 0)).translate(tuple(e))
                for k, f in [*resto.items(), *((k, hay[k][0]) for k in L[i + 1:] if not hay[k][1].get("tipo") or not a)]:
                    v = corta(q, f)
                    if v > 1:
                        print(modo, n, f"a {a}°" if o.get("tipo") else "", "con", k, round(v, 1), [round(t) for t in (q ^ f).bounding_box()])
    print({n: (round(q[0].volume() / 1e3, 1), len(q[0].decompose())) for n, q in P.items()})


if __name__ == "__main__":
    import sys
    main(*sys.argv[1:])
