"""Caja de cambios manual F5M33 del 3000GT sin turbo, por fuera: campana, cuerpo, tapa trasera, palancas y tornillos. Por dentro, engranes_6g72.py.

Forma: láminas 22-9 (caja entera) y 21-20 (campana, horquilla y ventana del embrague) del manual, y el corte 22A-6 del manual de cajas, de donde salen los largos.
Del modelo: contorno de la campana y sus siete tornillos (foto de la placa trasera), hueco del embrague y del arranque, y asiento del soporte de la caja (32-5).
Estimados: sitio de los ejes alrededor del motor, espesores, nervios, palancas y tapones.
Ejes, los del motor: x hacia la caja, z arriba, origen en el centro del cigüeñal.
"""
import math

import manifold3d as mf

import engranes_6g72 as eg
from electrico_6g72 import ARR, CAMPANA, OREJAS, PLACA, barra, caja, cil, disco, en_x, une

CARA, JUNTA, TAPA, FIN = 194.05, 342.0, 553.0, 600.0      # caras: placa trasera, campana con cuerpo, cuerpo con tapa y final
E, I, S, D, L = eg.E, eg.I, eg.S, eg.D, eg.L              # ejes (y, z): entrada, intermedio, salida, diferencial y reversa
MESA = 45.95                                              # cara de abajo de la horquilla del soporte
R, J = mf.JoinType.Round, mf.CrossSection.batch_hull


def cuerpo(*discos):
    return J([disco(*c, r, 128) for c, r in discos])


def tronco(a, xa, b, xb):
    """Sólido liso entre dos perfiles convexos."""
    return mf.Manifold.batch_hull([en_x(a, xa, xa + 0.5), en_x(b, xb - 0.5, xb)])


def borde(perfil, n):
    """n puntos repartidos por el contorno."""
    p = max(perfil.to_polygons(), key=len); L = [math.dist(p[i], p[i - 1]) for i in range(len(p))]; paso, s, q = sum(L) / n, 0, []
    for i in range(len(p)):
        while len(q) < n and s + L[i] >= (len(q) + 0.5) * paso:
            u = ((len(q) + 0.5) * paso - s) / L[i]; q.append(tuple(p[i - 1][k] + u * (p[i][k] - p[i - 1][k]) for k in (0, 1)))
        s += L[i]
    return q


def perno(x, y, z, r=5.0, hondo=16):
    """Tornillo de brida que entra hacia el motor; x, cara donde apoya."""
    return barra(r - 0.05, x - hondo, x + 0.1, y, z, 32) + barra(r * 1.95, x + 0.05, x + 2.2, y, z, 40) + en_x(disco(y, z, r * 1.65, 6), x + 2.1, x + r * 1.5)


def piezas():
    Q = eg.piezas(); t = []
    barras = [(q, 14) for q in eg.BARRAS.values()]
    ejes = cuerpo((E, 58), (I, 63), (S, 50), (L, 34), *barras)      # hueco alrededor de los engranajes
    ancho = J([ejes, disco(*D, 103, 128)])
    quinta = cuerpo((E, 50), (I, 40), (eg.BARRAS["5"], 13), (eg.BARRAS["34"], 6))
    G = 6.0                                                         # espesor de la pared

    # campana: brida con el contorno de la placa, copa alrededor del embrague, morro del diferencial y cartelas de cada oreja a la copa
    brida = mf.CrossSection([PLACA]) + disco(0, 0, 153, 192)
    campana = en_x(brida, CARA, CARA + 12) + barra(153, CARA, 264, 0, 0, 192) + tronco(disco(0, 0, 153, 192), 263.5, disco(0, 0, 118, 128), 312)
    campana += tronco(disco(*D, 78), 268, ancho.offset(G, R), 305) + en_x(ancho.offset(G, R), 304.5, JUNTA) + en_x(ancho.offset(14, R), JUNTA - 9, JUNTA)
    campana += barra(46, 208, 250, *D, 96) + tronco(disco(*D, 46), 249.5, disco(*D, 78), 268.5) + tronco(disco(0, 0, 118, 128), 300, ejes.offset(G, R), 325)
    campana += barra(43, CARA, 256, *ARR, 96) + tronco(disco(*ARR, 43), 255.5, disco(70, -40, 20), 300)
    alto = [12 if z > 195 or y < -170 else 26 for y, z in CAMPANA]      # orejas bajas donde están la caja del termostato y la masa de la batería
    for (y, z), h in zip(CAMPANA, alto):
        g = math.hypot(y, z)
        campana += mf.Manifold.batch_hull([barra(12.5, CARA, CARA + h, y, z, 48), barra(5, 300, 310, y * 95 / g, z * 95 / g, 24)]) + barra(13.5, CARA, CARA + h, y, z, 48)
    hueco = barra(146, CARA - 1, 262, 0, 0, 192) + tronco(disco(0, 0, 146, 192), 261.5, disco(0, 0, 122, 192), 272) + tronco(disco(0, 0, 122, 192), 271.5, disco(0, 0, 84, 96), 298) + tronco(disco(0, 0, 84, 96), 297.5, disco(0, 0, 48, 96), 311.5) + barra(39, CARA - 1, 250, *ARR, 96)
    # hueco del diferencial, de la corona y del piñón de salida
    hueco += tronco(disco(*D, 37.4), 241, disco(*D, 57), 270) + barra(60, 269, 309, *D, 96) + barra(103, 308, JUNTA + 1, *D, 160) + barra(36, 308, JUNTA + 1, *S, 96) + en_x(cuerpo((S, 33), (D, 33)), 309, JUNTA + 1) + en_x(cuerpo((E, 24), (L, 12)), 340, JUNTA + 1)
    # ventana de la horquilla, con su marco, del lado del radiador
    marco = lambda a, x1, x2, z1, z2: caja(x1, x2, a, a + 40, z1, z2, 6)
    campana += marco(112, 268, 322, 12, 84)
    hueco += marco(70, 280, 310, 14, 76) + marco(108, 276, 314, 20, 76)
    campana -= hueco + une([barra(5.3, CARA - 1, CARA + 40, *q, 40) + barra(11.5, CARA + h - 2, 330, *q, 48) for q, h in zip(CAMPANA, alto)]) + une([barra(10.5, CARA - 1, CARA + 7.5, *q, 48) for q in OREJAS])
    t += [perno(CARA + h - 2, *q, hondo=h + 14) for q, h in zip(CAMPANA, alto)]

    # cuerpo: parte ancha con la corona, parte larga con los ejes, costillas y asiento del soporte
    corto = ejes.offset(G, R); fondo = J([corto, quinta.offset(12, R)])
    m = en_x(ancho.offset(14, R), JUNTA + 0.05, JUNTA + 9) + en_x(ancho.offset(G, R), JUNTA + 0.05, 358) + tronco(ancho.offset(G, R), 357.5, J([corto, disco(*D, 46)]), 386) + tronco(corto, 340.1 + 2, corto.offset(-3, R), 512) + tronco(corto.offset(-3, R), 511, quinta.offset(G, R), TAPA - 6) + en_x(quinta.offset(13, R), TAPA - 11, TAPA)
    m += une([en_x(corto.offset(4 - (x - JUNTA) / 60, R), x - 2, x + 2) for x in (402, 430, 458, 486)])
    contorno = ancho.offset(G - 2, R)
    for y, z in borde(contorno, 18):      # costillas a lo largo de la parte ancha
        m += tronco(disco(y, z, 5, 20), JUNTA + 4, disco(D[0] + (y - D[0]) * .8 if y < -90 else y * .97, D[1] + (z - D[1]) * .8 if y < -90 else z * .97, 3, 20), 380)
    m += barra(46, 350, 386, *D, 128) + barra(41, 385.5, 391, *D, 128)
    x0 = 452.0
    m += mf.Manifold.batch_hull([caja(x0 - 40, 500, -178, -68, 30, MESA, 6), en_x(corto.offset(-20, R), 400, 500) ^ caja(300, 600, -170, -50, -90, 30)])
    dentro = en_x(ancho, JUNTA - 1, 354) + en_x(ejes, JUNTA - 1, 503.5) + en_x(quinta, 530, TAPA + 1) + tronco(disco(*D, 70), 353.5, disco(*D, 46), 351.5 + 9)
    m = m - dentro - mf.Manifold.cube((200, 130, 90)).translate((408.5, -185, MESA)) - mf.Manifold.cube((60, 130, 14)).translate((372, -185, 60)) - mf.Manifold.cube((60, 40, 40)).translate((444, -181, 20))      # hueco para la pata del filtro
   
    esp = borde(ancho.offset(8, R), 17); m -= une([barra(8.6, JUNTA + 9, JUNTA + 60, *q, 32) for q in esp]); t += [perno(JUNTA + 9, *q, 4, 18) for q in esp]
    agujeros = une([barra(4.0, JUNTA - 14, JUNTA + 12, *q, 32) for q in esp]); m -= agujeros; campana -= agujeros

    # tapa de la quinta marcha: dos lomos redondos y canto suave
    tapa = en_x(quinta.offset(13, R), TAPA + 0.05, TAPA + 9) + tronco(quinta.offset(G, R), TAPA + 8, quinta.offset(G - 3, R), 590) + tronco(quinta.offset(G - 3, R), 589.5, quinta.offset(-6, R), FIN)
    tapa += une([barra(r, 585, FIN + 3, *q, 96) - barra(r - 7, FIN + 0.5, FIN + 5, *q, 96) for q, r in ((E, 34), (I, 28))])
    tapa += une([tronco(disco(*q, 4, 20), TAPA + 5, disco(q[0] * .85, q[1] * .85, 3, 20), 592) for q in borde(quinta.offset(3, R), 9)])
    tapa -= en_x(quinta, TAPA - 1, 578) + tronco(quinta, 577.5, quinta.offset(-6, R), 592)
    esp2 = borde(quinta.offset(8, R), 11)
    tapa -= une([barra(8.6, TAPA + 9, 640, *q, 32) + barra(4, TAPA - 1, TAPA + 12, *q, 32) for q in esp2]); m -= une([barra(4, TAPA - 16, TAPA + 1, *q, 32) for q in esp2]); t += [perno(TAPA + 9, *q, 4, 16) for q in esp2]
    m -= une([cil(4.92, 60, n=40).translate(p) for p in ((426, -166, 25), (470, -102, 25))])      # espárragos del soporte de la caja

    # retenes, palancas de cambio con su torre, cilindro del embrague, tapones, respiradero y sensor de velocidad
    f = barra(33.9, 210, 219.5, *D, 96) - barra(14.4, 200, 230, *D, 48) + barra(33.9, 374, 386, *D, 96) - barra(14.4, 370, 400, *D, 48) + barra(21, 312, 317.9, 0, 0, 64) - barra(13.6, 300, 330, 0, 0, 64)
    m += cil(21, 60, n=64).translate((409, 44, 62)) + cil(26, 6, n=64).translate((409, 44, 108)) + caja(372, 446, 16, 76, 60, 92, 8)
    eje = cil(7, 72, n=40).translate((409, 44, 74)) + caja(409.5, 414.5, 30, 58, 72, 80, 2)
    palanca = mf.Manifold.batch_hull([cil(12, 6, n=40).translate((409, 44, 142)), cil(8, 6, n=32).translate((409, 106, 142))]) + cil(5, 22, n=32).translate((409, 106, 146)) + cil(10, 5, n=6).translate((409, 44, 148))
    codo = mf.Manifold.batch_hull([cil(9, 6, n=32).translate((387, 44, 128)), cil(9, 6, n=32).translate((409, 44, 128))]) + mf.Manifold.batch_hull([cil(9, 6, n=32).translate((387, 44, 128)), cil(7, 6, n=32).translate((363, 4, 128))]) + cil(5, 20, n=32).translate((363, 4, 132))
    m -= cil(7.05, 60, n=40).translate((409, 44, 60)); f += eje + palanca + codo
    cy, cz = 150, 58
    f += barra(17, 318, 378, cy, cz, 64) + barra(11, 378, 388, cy, cz, 40) + barra(5, 301.05, 319, cy, cz, 32) + caja(334, 360, 96, cy, cz - 7, cz + 5, 4) + cil(5, 16, n=6).translate((370, cy, cz + 14))
    m += caja(342.2, 362, 60, 116, cz - 24, cz - 7.05, 5) - cil(4, 60, n=24).translate((347, 108, 20)) - en_x(ancho.offset(3, R), 300, 400)
    f += cil(3.95, 24, n=24).translate((347, 108, cz - 20)) + cil(7, 6, n=6).translate((347, 108, cz + 4.9))
    f += cil(10, 26, n=48).translate((326, D[0], 52)) + caja(316, 336, D[0] - 12, D[0] + 12, 76, 90, 3)                                        # sensor de velocidad
    f += cil(4, 16, n=32).translate((460, 20, 62)) + cil(7, 8, n=32).translate((460, 20, 76))                                               # respiradero
    m += barra(17, 340, 370, D[0], D[1] - 84, 48)
    f += barra(9, 356, 370.1, D[0], D[1] - 84, 40) + en_x(disco(D[0], D[1] - 84, 12, 6), 370.05, 378)                                       # vaciado
    f += cil(9, 10, n=40).rotate((-90, 0, 0)).translate((480, 74, 12)) + cil(12, 8, n=6).rotate((-90, 0, 0)).translate((480, 83.9, 12))        # llenado
    ima = barra(9, 343, 349, D[0], D[1] - 94, 40); f += ima                                                                                 # imán que recoge limaduras
    placa = en_x(cuerpo(((30, 26), 12), ((44, -4), 10), ((26, -34), 12)) - disco(0, 0, 30.4, 96), 342.4, 346.4); f += placa + une([barra(2.9, 330, 346.5, *q, 24) + en_x(disco(*q, 5.6, 6), 346.4, 350.5) for q in ((33, 28), (29, -36))])      # retenedor
    f = f - barra(14.4, 300, 330, *D, 48)

    # huecos de cada pieza de dentro que atraviesa una pared
    fundido = une([q[0] for n, q in Q.items() if not n.startswith(("horquilla", "engrane", "manguito", "aro", "cubo", "corona", "satel", "planet", "cono", "sub", "tuerca", "tornillos", "chavetas"))])
    paso = une([barra(7.05, 325, 560, *q, 48) for q in eg.BARRAS.values()]) + barra(9.05, 330, 425, *L, 48)
    # alojamientos: agujero liso a la medida de la pista y del eje
    for c, L_ in ((E, ((30, 318.5, 345), (36.5, 500, 526.1), (24, 526, 540), (21.1, 311, 318.1), (15, 308, 320))), (I, ((34, 318.5, 345), (32, 500, 527.1), (24, 527, 540), (18, 314, 320))), (S, ((36.5, 286.8, 312), (36, 500, 527.1), (19, 283.5, 288))), (D, ((37.5, 221.2, 243), (37.5, 348, 372.1), (23.4, 371, 392), (23.4, 205, 222), (34, 205, 219.6), (34, 373.9, 392)))):
        paso += une([barra(r, a, b, *c, 128) for r, a, b in L_])
    m += une([barra(12, a, b, *L, 40) for a, b in ((409.8, 424),)]) + mf.Manifold.batch_hull([barra(12, 412, 424, *L, 40), barra(12, 412, 424, L[0] - 4, L[1] + 40, 40)]) - une([barra(36, 400, 430, 0, 0), barra(55, 400, 430, *I)])
    paso += une([horq for n, horq in ((n, q[0]) for n, q in Q.items()) if n in ("horquilla_5", "palanca_reversa")]).scale((1, 1, 1))
    campana -= une([Q["horquilla_embrague"][0].translate((d, 0, 0)) for d in (-6, -3, 0, .2)])
    m -= paso + fundido + f; campana -= paso + fundido + f + en_x(ejes, 341.2, 343); m -= une(t); tapa -= f + Q["cono_freno_reversa"][0] + Q["horquilla_5"][0] + barra(7.05, 540, 588, *eg.BARRAS["5"], 48)
    p = {"campana_caja": campana, "caja_cambios": m, "tapa_caja_cambios": tapa, "herrajes_caja": f, "tornillos_caja": une(t) - f}
    p = {n: max(k.decompose(), key=lambda q: q.volume()) if n in ("campana_caja", "caja_cambios", "tapa_caja_cambios") else k for n, k in p.items()}
    return {**p, **{n: q[0] for n, q in Q.items()}}


if __name__ == "__main__":
    P = piezas(); propias = ("campana_caja", "caja_cambios", "tapa_caja_cambios", "herrajes_caja", "tornillos_caja")
    for i, n in enumerate(propias):
        for o in [*propias[i + 1:], *[o for o in P if o not in propias]]:
            if (v := (P[n] ^ P[o]).volume()) > 20:
                print("toca", n, o, round(v), [round(q) for q in (P[n] ^ P[o]).bounding_box()])
        k = P[n]
        assert k.status() == mf.Error.NoError and k.volume() > 1e3, n
        print(n, k.num_tri(), round(k.volume() / 1e3), "cm³", [round(v) for v in k.bounding_box()], len(k.decompose()))
