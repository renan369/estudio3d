"""Los cuatro apoyos del 6G72 en el 3000GT SL 1994, según el capítulo 32 del manual ("Power Plant Mount", 32-3 a 32-7):
soporte del motor (modelo 1994, sobre los tres espárragos del lado de las correas), soporte de la caja, tope de balanceo delantero y trasero.

Medidos: diámetro interior de los bujes de los topes (82,8 y 81,2) y ancho (38 y 44), de los insertos de repuesto de Mad Polly.
Base del tope trasero, orejas y altura, de medir las láminas 32-6 y 32-7 con ese diámetro como regla; el del motor, de la 32-4 con la mesa de los espárragos.
Estimados: grueso de paredes, ventanas de la goma, tope delantero y sitio exacto de los topes a lo largo del motor.
Del banco, no del coche: los postes, que hacen de travesaños y largueros, y el brazo que hace de caja de cambios.
"""
import math

import manifold3d as mf
import numpy as np

from electrico_6g72 import APOYOS_M, CAMPANA, TABLA, barra, caja, cil, disco, en_x, tornillo_lateral, une

MOTOR, CAJA = (-352.0, 159.0, 227.0), (452.0, -112.0, 118.0)      # centros de los dos bujes de eje y
DELANTE, DETRAS = (-34.0, 201.0, -66.0), (124.0, -203.0, -66.0)    # centros de los dos topes, de eje x
ESPARRAGOS = [(-284, 194), (-283, 124), (-261, 148)]
MESA = 195.0                                                      # cara de arriba del soporte de aluminio


def en_y(perfil, y1, y2):
    """Perfil (x, z) extruido entre dos y."""
    return mf.Manifold.extrude(perfil, y2 - y1).rotate((90, 0, 0)).translate((0, y2, 0))


def redondo(x, z, r, n=96):
    return mf.CrossSection.circle(r, n).translate((x, z))


def buje(re, ancho, largo, r_eje=6.2):
    """Goma con dos ventanas en arco, y casquillo de acero del centro. Eje z, centrados."""
    arco = mf.CrossSection([[(0, 0)] + [(60 * math.cos(math.radians(a)), 60 * math.sin(math.radians(a))) for a in range(38, 143, 8)]])
    ventana = (redondo(0, 0, re - 7) - redondo(0, 0, re - 17)) ^ arco
    ventana = ventana.offset(-2.4, mf.JoinType.Round).offset(2.4, mf.JoinType.Round)
    goma = redondo(0, 0, re - 0.05) - redondo(0, 0, 12.05) - ventana - ventana.rotate(180)
    goma = mf.Manifold.extrude(goma, ancho - 3).translate((0, 0, 1.5 - ancho / 2))
    tubo = mf.Manifold.extrude(redondo(0, 0, 12, 64) - redondo(0, 0, r_eje, 48), largo).translate((0, 0, -largo / 2))
    return goma, tubo


def perno(largo, cabeza=1):
    """M12 con arandela de brida, arandelas plana y de muelle y tuerca; eje z, la caña apretada va de 0 a `largo`."""
    hexa = lambda r, h: mf.Manifold.extrude(mf.CrossSection.circle(r, 6), h)
    m = cil(5.95, largo + 20, n=48) + cil(12.5, 2.4, n=64).translate((0, 0, -2.45)) + hexa(10.4, 7.6).translate((0, 0, -10))
    return m + cil(12, 2.3, n=64).translate((0, 0, largo + 0.05)) + cil(10.4, 2.6, n=64).translate((0, 0, largo + 2.3)) + hexa(10.4, 10).translate((0, 0, largo + 4.9))


def tope(flecha=1):
    """Tope de goma: placa de lados rectos y puntas redondas, agujero central y la flecha en relieve que manda el manual. Perfil (x, z), eje y de 0 a 5."""
    p = mf.CrossSection.batch_hull([redondo(0, s * 24, 33) for s in (1, -1)]) - redondo(0, 0, 12.3, 64)
    f = mf.CrossSection([[(18, 5), (18, -5), (24, -5), (24, -10), (31, 0), (24, 10), (24, 5)]]) if flecha > 0 else mf.CrossSection([[(-18, 5), (-24, 5), (-24, 10), (-31, 0), (-24, -10), (-24, -5), (-18, -5)]])
    aro = redondo(0, 0, 17, 64) - redondo(0, 0, 12.3, 64)
    return en_y(p, 0, 4) + en_y(f + aro, 3.95, 4.9)


def soportes():
    p, gomas, brazos, postes, t = {}, [], [], [], []
    al_y = lambda m, c: m.rotate((90, 0, 0)).translate(c)
    al_x = lambda m, c: m.rotate((0, 90, 0)).translate(c)

    # --- soporte del motor: mesa con tres torres para los espárragos, alma en cuña y aro del buje (32-4, 1994 en adelante)
    x, y, z = MOTOR
    cuna = mf.CrossSection.batch_hull([redondo(x, z, 47), mf.CrossSection([[(-300, MESA + 0.05), (-262, MESA + 0.05), (-262, 232), (-300, 252)]])])
    m = en_y(cuna, y - 25, y + 25) + en_y(redondo(x, z, 48.5), y - 25, y + 25)
    # rebaje de las dos caras, con el nervio en trapecio que se ve en la lámina
    m = m.trim_by_plane((0, 0, 1), 178) - caja(-303, -240, 100, 210, 170, MESA + 0.05, 0.5)
    hueco = mf.CrossSection([[(-304, 199), (-264, 199), (-264, 226), (-270, 230), (-296, 234)]]).offset(-4, mf.JoinType.Round).offset(3, mf.JoinType.Round) - redondo(x, z, 52)
    nervio = mf.CrossSection([[(-290, 195), (-276, 195), (-280, 240), (-286, 240)]])
    m -= en_y(hueco - nervio, y - 30, y - 12) + en_y(hueco - nervio, y + 12, y + 30)
    m += caja(-296, -252, 110, 206, MESA + 0.05, 206, 6) + une([cil(12.5, 240 - MESA - 0.05, n=72).translate((a, b, MESA + 0.05)) for a, b in ESPARRAGOS])
    m -= une([cil(6.6, 80, n=48).translate((a, b, 180)) + cil(13.5, 30, n=64).translate((a, b, 240)) for a, b in ESPARRAGOS]) + en_y(redondo(x, z, 43), y - 40, y + 40)
    p["soporte_motor"] = m
    goma, tubo = buje(43, 50, 62)
    gomas.append(al_y(goma, (x, y, z)))
    t.append(al_y(tubo, (x, y, z)))
    gomas += [tope(-1).translate((x, y + 25.05, z)), tope(-1).mirror((0, 1, 0)).translate((x, y - 25.05, z))]      # la flecha mira a la carrocería
    # horquilla de la carrocería, con el perno de placa: entra por delante y su bandera se sujeta con una tuerca aparte
    oreja = mf.CrossSection.batch_hull([redondo(x, z, 22), mf.CrossSection([[(x - 30, 150), (x + 30, 150), (x + 30, 158), (x - 30, 158)]])]) - redondo(x, z, 6.3, 48)
    postes.append(en_y(oreja, y + 31.05, y + 37) + en_y(oreja, y - 37, y - 31.05) + caja(x - 30, x + 30, y - 37, y + 37, 144, 151, 2))
    postes.append(caja(x - 20, x + 20, y - 20, y + 20, TABLA, 145, 5) - caja(x - 17, x + 17, y - 17, y + 17, TABLA - 1, 146, 3) + caja(x - 45, x + 45, y - 45, y + 45, TABLA, TABLA + 6, 8))
    t.append(al_y(perno(74), (x, y + 37.05, z)))
    bandera = mf.CrossSection.batch_hull([redondo(x, z, 15), redondo(x - 1, z - 38, 9)]) - redondo(x, z, 12.7, 64)
    t.append(en_y(bandera, y + 37.05, y + 39.4) + en_y(mf.CrossSection.circle(7.5, 6).translate((x - 1, z - 38)), y + 39.4, y + 45))
    t.append(une([cil(12, 2.3, n=64).translate((a, b, 240.05)) + mf.Manifold.extrude(mf.CrossSection.circle(10.4, 6), 11).translate((a, b, 242.3)) - cil(6, 60, n=48).translate((a, b, 230)) for a, b in ESPARRAGOS]))

    # --- soporte de la caja: placa a la carrocería con cuatro tornillos, aro y dos costillas (32-5)
    x, y, z = CAJA
    placa = caja(x + 50, x + 56, y - 47, y + 47, z - 52, z + 52, 2) + une([barra(11, x + 47.5, x + 56, y + a * 35, z + b * 40, 48) for a in (1, -1) for b in (1, -1)])
    m = en_y(mf.CrossSection.batch_hull([redondo(x, z, 48.5), mf.CrossSection([[(x + 50.5, z - 34), (x + 50.5, z + 48), (x + 40, z + 48), (x + 30, z - 34)]])]), y - 25, y + 25)
    m -= en_y(mf.CrossSection([[(x + 53, z + 12), (x + 53, z - 28), (x + 34, z - 42), (x + 34, z + 12)]]) - redondo(x, z, 52), y - 17, y + 17)
    m = m + placa - en_y(redondo(x, z, 43), y - 40, y + 40) - une([barra(5.3, x + 40, x + 60, y + a * 35, z + b * 40, 40) for a in (1, -1) for b in (1, -1)])
    p["soporte_caja"] = m
    gomas.append(al_y(goma, (x, y, z)))
    t.append(al_y(tubo, (x, y, z)))
    gomas += [tope(-1).translate((x, y + 25.05, z)), tope(-1).mirror((0, 1, 0)).translate((x, y - 25.05, z))]      # aquí la flecha mira al motor
    t += [barra(4.95, x + 45, x + 74, y + a * 35, z + b * 40, 40) + en_x(disco(y + a * 35, z + b * 40, 8.2, 6), x + 40.6, x + 47.45) + barra(10, x + 45.2, x + 47.45, y + a * 35, z + b * 40, 48) for a in (1, -1) for b in (1, -1)]
    t.append(al_y(perno(80), (x, y + 40.05, z)))
    # horquilla de la caja: dos orejas sobre una mesa; el brazo que la une al bloque hace de caja de cambios
    oreja = mf.CrossSection.batch_hull([redondo(x, z, 20), mf.CrossSection([[(x - 34, 52), (x + 28, 52), (x + 28, 60), (x - 34, 60)]])]) - redondo(x, z, 6.3, 48)
    brazos.append(en_y(oreja, y + 31.05, y + 40) + en_y(oreja, y - 40, y - 31.05) + caja(x - 38, x + 30, y - 62, y + 42, 46, 55, 3) - une([cil(5.3, 40, n=40).translate((*q, 30)) for q in ((x - 26, -166), (x + 18, y + 10))]))
    a, b = CAMPANA[0], CAMPANA[1]
    chapa = mf.CrossSection.batch_hull([disco(*a, 16), disco(*b, 16)])
    postes.append(en_x(chapa - disco(*a, 6.2) - disco(*b, 6.2), 190.15, 198) + (caja(195, x - 30, -186, -146, 22, 45.95, 3) - caja(199, x - 33, -183, -149, 25, 43, 2)) + caja(x - 60, x + 24, -176, y + 40, 40, 45.95, 2) - une([cil(5.3, 40, n=40).translate((*q, 30)) for q in ((x - 26, -166), (x + 18, y + 10))]))
    t += [barra(4.95, 172, 200, *q, 40) + en_x(disco(*q, 10, 6), 198.05, 206) for q in (a, b)] + [cil(4.9, 24, n=40).translate((k, -166 if k < x else y + 10, 34)) + mf.Manifold.extrude(mf.CrossSection.circle(8, 6), 7).translate((k, -166 if k < x else y + 10, 55.05)) for k in (x - 26, x + 18)]
    postes.append(caja(x + 56.05, x + 62, y - 47, y + 47, z - 52, z + 52, 2) + caja(x + 60, x + 100, y - 20, y + 20, TABLA, z + 40, 5) - caja(x + 63, x + 97, y - 17, y + 17, TABLA - 1, z + 36, 3) + caja(x + 35, x + 125, y - 45, y + 45, TABLA, TABLA + 6, 8)
                  - une([barra(5.2, x + 50, x + 80, y + a * 35, z + b * 40, 40) for a in (1, -1) for b in (1, -1)]))

    # --- topes de balanceo: el buje va en la carrocería y la horquilla en el motor
    for c, l, re, ancho, nombre, (_, _, agarres) in ((DELANTE, 1, 41.4, 38, "tope_delantero", APOYOS_M[0]), (DETRAS, -1, 40.6, 44, "tope_trasero", APOYOS_M[1])):
        x, y, z = c
        largo = ancho + 26
        goma, tubo = buje(re, ancho, largo)
        gomas.append(al_x(goma, c))
        t.append(al_x(tubo, c))
        aro = en_x(disco(y, z, re + 4.2, 128), x - ancho / 2, x + ancho / 2)
        piso = z - 78                                                                    # 32-6: del centro del buje al travesaño
        if l < 0:      # trasero: cuello de caja sobre una placa de cuatro tornillos de 163 x 102, con el buje 15 mm adelantado (32-7)
            by = y - 15
            m = aro + mf.Manifold.batch_hull([caja(x - 19, x + 19, y - 36, y + 34, z - 30, z - 24, 2), caja(x - 34, x + 34, by - 36, by + 40, piso + 5, piso + 9, 3)])
            m += caja(x - 81.5, x + 81.5, by - 51, by + 51, piso + 0.05, piso + 6, 16) + une([cil(11, 9, n=48).translate((x + a * 60, by + b * 32.5, piso)) for a in (1, -1) for b in (1, -1)]).trim_by_plane((0, 0, 1), piso + 0.05).trim_by_plane((0, 0, -1), -piso - 6) + caja(x - 74, x + 74, by - 44, by + 44, piso + 5.9, piso + 9, 12) - caja(x - 70, x + 70, by - 40, by + 40, piso + 6, piso + 12, 10)
            m += mf.Manifold.batch_hull([caja(x - 19, x + 19, y - 36, y + 34, z - 30, z - 24, 2), caja(x - 34, x + 34, by - 36, by + 40, piso + 5, piso + 9, 3)])
            pies = [(x + a * 60, by + b * 32.5) for a in (1, -1) for b in (1, -1)]
        else:          # delantero: silla de chapa con tres patas
            m = aro + mf.Manifold.batch_hull([caja(x - 17, x + 17, y - 34, y + 34, z - 32, z - 26, 2), caja(x - 26, x + 26, y - 40, y + 40, piso + 5, piso + 9, 3)])
            pies = [(x - 50, y - 26), (x + 50, y - 26), (x, y + 58)]
            m += une([mf.Manifold.batch_hull([cil(13, 6, n=64).translate((a, b, piso + 0.05)), caja(x - 24, x + 24, y - 36, y + 36, piso + 0.05, piso + 6, 3)]) for a, b in pies])
            m += une([mf.Manifold.batch_hull([caja(k - 2.5, k + 2.5, y - 30, y + 26, piso + 5, piso + 7, 1), caja((k + x) / 2 - 2.5, (k + x) / 2 + 2.5, y - 26, y + 20, z - 40, z - 36, 1)]) for k in (x - 30, x + 30)])
        m -= une([cil(10.4, 40, n=48).translate((a, b, piso + 6)) for a, b in pies]) + en_x(disco(y, z, re, 128), x - 40, x + 40) + une([cil(5.3, 60, n=40).translate((a, b, piso - 20)) for a, b in pies])
        p[nombre] = m
        t += [cil(4.95, 34, n=40).translate((a, b, piso - 20)) + cil(9.8, 2.2, n=48).translate((a, b, piso + 6.05)) + mf.Manifold.extrude(mf.CrossSection.circle(8.2, 6), 7).translate((a, b, piso + 8.2)) for a, b in pies]
        # horquilla de fundición: placa al bloque en sus dos agujeros, dos orejas y nervio
        cara = [caja(a - 13, a + 13, *sorted((l * (h - 0.9), l * 134)), b - 13, b + 13, 6) for a, b, h in agarres]
        izq, der = x - largo / 2 - 10, x + largo / 2 + 10
        lados = [a[0] + s * 13 for a in agarres for s in (-1, 1)]
        alto = 20 if l > 0 else -14                                                      # detrás, las orejas pasan por debajo de la brida de la campana
        med = [caja(min(lados), max(lados), *sorted((l * 128, l * 138)), -40, max(a[1] for a in agarres) + 13, 4), caja(izq, der, *sorted((l * 128, l * 138)), -40, alto, 4)]
        orejas = []
        for k in (izq, der - 9.95):
            perfil = mf.CrossSection.batch_hull([disco(y, z, 21), mf.CrossSection([[(l * 129, -38), (l * 137, -38), (l * 137, alto), (l * 129, alto)][::l]])]) - disco(y, z, 6.3)
            orejas.append(en_x(perfil, k, k + 9.95))
        alma = mf.Manifold.batch_hull([caja(izq + 2, der - 2, *sorted((l * 134, l * 137)), alto - 14, alto - 6, 1), caja(izq + 2, der - 2, *sorted((l * 146, l * 149)), alto - 19, alto - 11, 1)])
        h = une(cara + med + orejas) + alma - une([cil(5.3, 60, n=40).rotate((-90 * l, 0, 0)).translate((a, l * 100, b)) for a, b, _ in agarres]) - une([cil(11, 60, n=48).rotate((-90 * l, 0, 0)).translate((a, l * 138.05, b)) for a, b, _ in agarres])
        h -= en_x(disco(y, z, re + 9, 96), x - ancho / 2 - 8, x + ancho / 2 + 8)
        brazos.append(h)
        t += [tornillo_lateral(l, a, b, k - 0.95, 138.05 - k + 0.95) for a, b, k in agarres]
        t.append(al_x(perno(der - izq), (izq - 0.05, y, z)))
        # travesaño del banco: viga de cajón con sus dos patas
        ym = sum(b for _, b in pies) / len(pies)
        ya0, yb0 = (ym - 50, ym + 50) if l > 0 else (ym - 54, ym + 54)
        viga = caja(x - 72, x + 88, ya0, yb0, piso - 24, piso, 8) - caja(x - 68, x + 84, ya0 + 4, yb0 - 4, piso - 25, piso - 4, 6)
        ya, yb = (ym - 40, ym + 40) if l > 0 else (y + 5, y + 38)                        # detrás, las patas dejan pasar el tubo de escape
        patas = une([caja(x + s * 68 - 15, x + s * 68 + 15, ya, yb, TABLA, piso - 3.9, 4) - caja(x + s * 68 - 12, x + s * 68 + 12, ya + 3, yb - 3, TABLA - 1, piso - 4, 3) for s in (1, -1)])
        postes.append(viga + patas - une([cil(5.3, 60, n=40).translate((a, b, piso - 40)) for a, b in pies]))
    return {**p, "soportes_motor": une(brazos), "gomas_motor": une(gomas), "postes_banco": une(postes)}, t


if __name__ == "__main__":
    p, t = soportes()
    for n, m in p.items():
        assert m.status() == mf.Error.NoError and m.volume() > 1e4, n
    L = list(p.items())
    for i, (a, m) in enumerate(L):
        for b, k in L[i + 1:]:
            v = (m ^ k).volume()
            assert v < 1, (a, b, round(v))
    print("bien:", {n: (len(m.decompose()), [round(q) for q in m.bounding_box()]) for n, m in L})
