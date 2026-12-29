"""Caja de cambios manual F5M33 del 3000GT sin turbo, por fuera: campana, cuerpo, tapa trasera, palancas y tornillos.

Forma: láminas 22-9 (caja entera) y 21-20 (campana, horquilla y ventana del embrague) del manual, "Manual Transaxle <FWD>".
Del modelo: contorno de la campana y sus siete tornillos (foto de la placa trasera), hueco del embrague y del arranque, y asiento del soporte de la caja (32-5).
Estimados: largos, diámetros, sitio del diferencial, nervios, palancas y tapones; ninguna fuente da medidas. Los engranajes no están: por dentro es maciza.
Ejes, los del motor: x hacia la caja, z arriba, origen en el centro del cigüeñal.
"""
import math

import manifold3d as mf

from electrico_6g72 import ARR, CAMPANA, OREJAS, PLACA, barra, caja, cil, disco, en_x, une

CARA, JUNTA, TAPA, FIN = 194.05, 296.0, 440.0, 498.0      # caras: placa trasera, campana con cuerpo, cuerpo con tapa y final
PRIMARIO, SECUNDARIO, DIFERENCIAL = (0.0, -4.0), (-86.0, -38.0), (-160.0, -72.0)      # ejes (y, z)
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
    ancho = cuerpo((PRIMARIO, 78), (SECUNDARIO, 78), (DIFERENCIAL, 98))
    corto = cuerpo((PRIMARIO, 70), (SECUNDARIO, 74))
    t = []

    # campana: brida con el contorno de la placa, copa alrededor del embrague y cartelas de cada oreja a la copa
    brida = mf.CrossSection([PLACA]) + disco(0, 0, 153, 192)
    campana = en_x(brida, CARA, CARA + 12) + barra(153, CARA, 268, 0, 0, 192) + tronco(disco(0, 0, 153, 192), 267.5, ancho.offset(8, R) + disco(0, 0, 128, 128), JUNTA - 4)
    campana += en_x(ancho.offset(9, R), JUNTA - 11, JUNTA) + barra(43, CARA, 256, *ARR, 96) + tronco(disco(*ARR, 43), 255.5, disco(60, -40, 20), JUNTA - 8)
    alto = [12 if z > 195 or y < -170 else 26 for y, z in CAMPANA]      # orejas bajas donde están la caja del termostato y la masa de la batería
    for (y, z), h in zip(CAMPANA, alto):
        g = math.hypot(y, z)
        campana += mf.Manifold.batch_hull([barra(12.5, CARA, CARA + h, y, z, 48), barra(5, JUNTA - 30, JUNTA - 20, y * 105 / g, z * 105 / g, 24)]) + barra(13.5, CARA, CARA + h, y, z, 48)
    hueco = barra(146, CARA - 1, 266, 0, 0, 192) + tronco(disco(0, 0, 146, 192), 265.5, disco(0, 0, 137.5, 192), 277) + tronco(disco(0, 0, 112, 96), 276.5, disco(0, 0, 60, 96), 288) + barra(39, CARA - 1, 250, *ARR, 96)
    # ventana de la horquilla, con su marco, del lado del radiador
    marco = lambda a, x1, x2, z1, z2: caja(x1, x2, a, a + 34, z1, z2, 6)
    campana += marco(128, 226, 274, 22, 74)
    hueco += marco(100, 232, 268, 28, 68) + marco(130, 232, 268, 28, 68)
    campana -= hueco + une([barra(5.3, CARA - 1, CARA + 40, *q, 40) + barra(11.5, CARA + h - 2, 330, *q, 48) for q, h in zip(CAMPANA, alto)]) + une([barra(10.5, CARA - 1, CARA + 7.5, *q, 48) for q in OREJAS])
    t += [perno(CARA + h - 2, *q, hondo=h + 14) for q, h in zip(CAMPANA, alto)]

    # cuerpo: parte ancha con el diferencial, parte larga con los ejes, costillas y asiento del soporte
    m = en_x(ancho.offset(9, R), JUNTA + 0.05, JUNTA + 10) + tronco(ancho, JUNTA, ancho.offset(-7, R), 384) + tronco(ancho.offset(-7, R), 383.5, corto.offset(-2, R), 404) + tronco(corto.offset(3, R), 380, corto, TAPA - 5)
    m += en_x(corto.offset(8, R), TAPA - 10, TAPA)
    m += une([en_x(ancho.offset(3.5 - (x - JUNTA) / 14, R), x - 2, x + 2) for x in (322, 344, 366)]) + une([en_x(corto.offset(5, R), x - 2, x + 2) for x in (406, 422)])
    for k in range(14):      # costillas a lo largo
        y, z = borde(ancho, 14)[k]; m += tronco(disco(y, z, 5, 20), JUNTA + 5, disco(y * 0.91 + SECUNDARIO[0] * .09, z * 0.91 + SECUNDARIO[1] * .09, 3, 20), 384)
    m += barra(56, 384, 408, *DIFERENCIAL, 128) + barra(50, 407.5, 414, *DIFERENCIAL, 128)
    x0, y0 = 452.0, -112.0
    m += mf.Manifold.batch_hull([caja(x0 - 40, TAPA - 10.5, -178, -68, 34, MESA, 6), en_x(corto.offset(-20, R), 385, 429) ^ caja(300, 500, -170, -70, -60, 20)])
    m = m - barra(151, 200, JUNTA + 0.04, 0, 0) - barra(38, 400, 420, *DIFERENCIAL, 96) - mf.Manifold.cube((200, 130, 90)).translate((390, -185, MESA)) - mf.Manifold.cube((60, 30, 120)).translate((TAPA, -300, -100))
    esp = borde(ancho.offset(3, R), 15); m -= une([barra(8.6, JUNTA + 10, JUNTA + 40, *q, 32) for q in esp]); t += [perno(JUNTA + 10, *q, 4, 18) for q in esp]
    agujeros = une([barra(4.0, JUNTA - 14, JUNTA + 12, *q, 32) for q in esp]); m -= agujeros; campana -= agujeros

    # tapa de la quinta marcha: dos lomos redondos y canto suave
    tapa = en_x(corto.offset(8, R), TAPA + 0.05, TAPA + 9) + tronco(corto.offset(1, R), TAPA + 8, corto.offset(-5, R), 484) + tronco(corto.offset(-5, R), 483.5, corto.offset(-17, R), FIN)
    tapa += une([barra(30, 480, FIN + 3, *q, 96) - barra(22, FIN + 0.5, FIN + 5, *q, 96) for q in (PRIMARIO, SECUNDARIO)])
    tapa += une([tronco(disco(*q, 4, 20), TAPA + 5, disco(q[0] * .8 + SECUNDARIO[0] * .1, q[1] * .8 + SECUNDARIO[1] * .1, 3, 20), 488) for q in borde(corto, 9)])
    tapa = tapa - mf.Manifold.cube((90, 130, 90)).translate((TAPA - 5, -185, MESA)) + caja(TAPA + 0.05, 484, -118, -86, 10, MESA, 5) - cil(4.92, 60, n=40).translate((470, -102, 25))
    m -= cil(4.92, 60, n=40).translate((426, -166, 25))
    esp2 = [q for q in borde(corto.offset(3, R), 12) if q[1] < MESA - 10 or q[0] > -60]
    tapa -= une([barra(8.6, TAPA + 9, 520, *q, 32) + barra(4, TAPA - 1, TAPA + 12, *q, 32) for q in esp2]); m -= une([barra(4, TAPA - 16, TAPA + 1, *q, 32) for q in esp2]); t += [perno(TAPA + 9, *q, 4, 16) for q in esp2]

    # retén y muñón del semieje, palancas de cambio con su torre, cilindro del embrague, tapones, respiradero y sensor de velocidad
    f = barra(37.9, 404, 411, *DIFERENCIAL, 96) - barra(17, 400, 420, *DIFERENCIAL, 48) + barra(16.9, 400, 432, *DIFERENCIAL, 48)
    torre = cil(19, 62, n=64).translate((352, -18, 60)) + cil(24, 6, n=64).translate((352, -18, 100)) + caja(318, 386, -44, 8, 60, 84, 8)
    m += torre
    eje = cil(7, 40, n=40).translate((352, -18, 121.9))
    palanca = mf.Manifold.batch_hull([cil(12, 6, n=40).translate((352, -18, 136)), cil(8, 6, n=32).translate((352, 44, 136))]) + cil(5, 22, n=32).translate((352, 44, 140)) + cil(10, 5, n=6).translate((352, -18, 142))
    codo = mf.Manifold.batch_hull([cil(9, 6, n=32).translate((330, -18, 124)), cil(9, 6, n=32).translate((352, -18, 124))]) + mf.Manifold.batch_hull([cil(9, 6, n=32).translate((330, -18, 124)), cil(7, 6, n=32).translate((306, -58, 124))]) + cil(5, 20, n=32).translate((306, -58, 128))
    f += eje + palanca + codo
    cy, cz = 118, 84
    f += barra(17, 284, 344, cy, cz, 64) + barra(11, 344, 354, cy, cz, 40) + barra(5, 262, 285, cy, cz, 32) + caja(300, 326, 70, cy, cz - 7, cz + 5, 4) + cil(5, 16, n=6).translate((336, cy, cz + 14))
    m += caja(298, 328, 40, 84, cz - 24, cz - 7.05, 5) - cil(4, 60, n=24).translate((313, 78, 40))
    f += cil(3.95, 24, n=24).translate((313, 78, cz - 20)) + cil(7, 6, n=6).translate((313, 78, cz + 4.9))
    f += cil(10, 26, n=48).translate((330, -140, 20)) + caja(320, 340, -152, -128, 44, 58, 3)                                             # sensor de velocidad
    f += cil(4, 20, n=32).translate((372, -70, 34)) + cil(7, 8, n=32).translate((372, -70, 52))                                             # respiradero
    f += une([cil(12, 9, n=6).rotate((90, 0, 0)).translate((x, y, z)) for x, y, z in ((372, 77, -2),)]) + cil(12, 10, n=6).translate((340, -120, -176))      # llenado y vaciado
    m -= f; campana -= f
    p = {"campana_caja": campana, "caja_cambios": m, "tapa_caja_cambios": tapa, "herrajes_caja": f - m, "tornillos_caja": une(t)}
    return {n: max(k.decompose(), key=lambda q: q.volume()) if n in ("campana_caja", "caja_cambios", "tapa_caja_cambios") else k for n, k in p.items()}


if __name__ == "__main__":
    for n, k in piezas().items():
        assert k.status() == mf.Error.NoError and k.volume() > 1e3, n
        print(n, k.num_tri(), round(k.volume() / 1e3), "cm³", [round(v) for v in k.bounding_box()], len(k.decompose()))
