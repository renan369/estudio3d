"""Los cuatro apoyos del 6G72 en el 3000GT SL 1994, según el capítulo 32 del manual ("Power Plant Mount", 32-3 a 32-7):
soporte del motor (modelo 1994, sobre los tres espárragos del lado de las correas), soporte de la caja, tope de balanceo delantero y trasero.

Medidos: diámetro interior de los bujes de los topes (82,8 y 81,2) y ancho (38 y 44), de los insertos de repuesto de Mad Polly.
Forma de las cuatro carcasas: dos fotos de 3S Warehouse, "Engine Mount Housings 94+ Style" (https://3swarehouse.com/product/engine-mount-housings-94-style/).
Base del tope trasero, orejas y altura, de medir las láminas 32-6 y 32-7 con ese diámetro como regla; el del motor, de la 32-4 con la mesa de los espárragos.
Estimados: grueso de paredes, ventanas de la goma, placa de la caja (a ojo sobre la foto), largo de las patas del tope delantero y sitio exacto de los topes a lo largo del motor.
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


def bandeja(p, g, alto):
    """Placa de chapa embutida: fondo de grueso `g` y reborde levantado hasta `alto`. Desde z = 0."""
    return mf.Manifold.extrude(p, alto) - mf.Manifold.extrude(p.offset(-3.5, mf.JoinType.Round), alto).translate((0, 0, g))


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

    # --- soporte del motor, aluminio fundido: aro acanalado cuyas dos pestañas se abren hasta la mesa de los espárragos (32-4 y fotos)
    x, y, z = MOTOR
    pie = mf.CrossSection([[(-296, MESA + 0.05), (-250, MESA + 0.05), (-250, 207), (-262, 212), (-296, 226)]])
    perfil = mf.CrossSection.batch_hull([redondo(x, z, 49.5), pie])
    planta = lambda a, b: mf.Manifold.extrude(mf.CrossSection([[(x - 60, y - a), (x + 40, y - a), (-296, y - b), (-250, y - b), (-250, y + b), (-296, y + b), (x + 40, y + a), (x - 60, y + a)]]), 200).translate((0, 0, 120))
    m = en_y(perfil, y - 60, y + 60) ^ planta(25, 47)
    m -= (en_y(perfil, y - 60, y + 60) - en_y(perfil.offset(-3.5, mf.JoinType.Round), y - 61, y + 61)) ^ planta(18, 40)
    m = m.trim_by_plane((0, 0, 1), 178) - caja(-303, -240, 100, 220, 170, MESA + 0.05, 0.5)
    m += caja(-297, -249, y - 48, y + 48, MESA + 0.05, 203, 5) + une([cil(12.5, 240 - MESA - 0.05, n=72).translate((a, b, MESA + 0.05)) for a, b in ESPARRAGOS])
    m += en_y(mf.CrossSection.batch_hull([redondo(x, z, 49.5), redondo(-290, 231, 4)]) ^ mf.CrossSection([[(x + 20, z), (-280, z - 10), (-280, 290), (x + 20, 290)]]), y - 25, y - 19)      # la pestaña que acaba en punta junto a las torres
    sello = lambda a, b, h: cil(a, h, n=48).translate((x + 6, y + b, z + 44))
    m += sello(6.5, 0, 4) - sello(5.3, 0, 9).translate((0, 0, 3)) + caja(x + 1, x + 11, y - 0.8, y + 0.8, z + 45, z + 48, 0.2) + sello(3, 13, 3) + sello(3, -13, 3)      # medallón con ranura y marcas del molde
    m -= une([cil(6.6, 80, n=48).translate((a, b, 180)) + cil(13.5, 40, n=64).translate((a, b, 240)) for a, b in ESPARRAGOS]) + en_y(redondo(x, z, 43), y - 40, y + 40)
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

    # --- soporte de la caja: placa embutida con reborde y cuatro tuercas soldadas, y el aro unido con dos cajas de chapa y su cordón (32-5 y fotos)
    x, y, z = CAJA
    cuatro = [(y + a * 42, z + b * 28) for a in (1, -1) for b in (1, -1)]
    p_placa = mf.CrossSection.batch_hull([disco(y + a * 44, z + b * 30, 12) for a in (1, -1) for b in (1, -1)] + [disco(y, z - 42, 5)])
    placa = en_x(p_placa, x + 45, x + 56) - en_x(p_placa.offset(-3.5, mf.JoinType.Round), x + 40, x + 52)
    m = en_y(redondo(x, z, 48.5), y - 25, y + 25) + placa + une([en_x(disco(*q, 9, 6), x + 43.5, x + 52.5) for q in cuatro])
    for l in (1, -1):
        m += caja(x + 24, x + 53, y - 19, y + 19, *sorted((z + l * 27, z + l * 40)), 2) + en_y(redondo(x + 27.5, z + l * 40.3, 2.2, 24) + redondo(x + 51.5, z + l * 40.5, 2.4, 24), y - 18, y + 18)
    m -= en_y(redondo(x, z, 43), y - 40, y + 40) + une([barra(5, x + 40, x + 60, *q, 40) for q in cuatro])
    p["soporte_caja"] = m
    gomas.append(al_y(goma, (x, y, z)))
    t.append(al_y(tubo, (x, y, z)))
    gomas += [tope(-1).translate((x, y + 25.05, z)), tope(-1).mirror((0, 1, 0)).translate((x, y - 25.05, z))]      # aquí la flecha mira al motor
    t += [barra(4.95, x + 42, x + 66, *q, 40) + barra(10, x + 62.05, x + 64.3, *q, 48) + en_x(disco(*q, 8.2, 6), x + 64.2, x + 70.8) for q in cuatro]
    t.append(al_y(perno(80), (x, y + 40.05, z)))
    # horquilla de la caja: dos orejas sobre una mesa; el brazo que la une al bloque hace de caja de cambios
    oreja = mf.CrossSection.batch_hull([redondo(x, z, 20), mf.CrossSection([[(x - 34, 52), (x + 28, 52), (x + 28, 60), (x - 34, 60)]])]) - redondo(x, z, 6.3, 48)
    brazos.append(en_y(oreja, y + 31.05, y + 40) + en_y(oreja, y - 40, y - 31.05) + caja(x - 38, x + 30, y - 62, y + 42, 46, 55, 3) - une([cil(5.3, 40, n=40).translate((*q, 30)) for q in ((x - 26, -166), (x + 18, y + 10))]))
    a, b = CAMPANA[0], CAMPANA[1]
    chapa = mf.CrossSection.batch_hull([disco(*a, 16), disco(*b, 16)])
    postes.append(en_x(chapa - disco(*a, 6.2) - disco(*b, 6.2), 190.15, 198) + (caja(195, x - 30, -186, -146, 22, 45.95, 3) - caja(199, x - 33, -183, -149, 25, 43, 2)) + caja(x - 60, x + 24, -176, y + 40, 40, 45.95, 2) - une([cil(5.3, 40, n=40).translate((*q, 30)) for q in ((x - 26, -166), (x + 18, y + 10))]))
    t += [barra(4.95, 172, 200, *q, 40) + en_x(disco(*q, 10, 6), 198.05, 206) for q in (a, b)] + [cil(4.9, 24, n=40).translate((k, -166 if k < x else y + 10, 34)) + mf.Manifold.extrude(mf.CrossSection.circle(8, 6), 7).translate((k, -166 if k < x else y + 10, 55.05)) for k in (x - 26, x + 18)]
    postes.append(caja(x + 56.05, x + 62, y - 58, y + 58, z - 50, z + 50, 2) + caja(x + 60, x + 100, y - 20, y + 20, TABLA, z + 40, 5) - caja(x + 63, x + 97, y - 17, y + 17, TABLA - 1, z + 36, 3) + caja(x + 35, x + 125, y - 45, y + 45, TABLA, TABLA + 6, 8)
                  - une([barra(5.2, x + 50, x + 80, *q, 40) for q in cuatro]))

    # --- topes de balanceo: el buje va en la carrocería y la horquilla en el motor
    for c, l, re, ancho, nombre, (_, _, agarres) in ((DELANTE, 1, 41.4, 38, "tope_delantero", APOYOS_M[0]), (DETRAS, -1, 40.6, 44, "tope_trasero", APOYOS_M[1])):
        x, y, z = c
        largo = ancho + 26
        goma, tubo = buje(re, ancho, largo)
        gomas.append(al_x(goma, c))
        t.append(al_x(tubo, c))
        aro = en_x(disco(y, z, re + 4.2, 128), x - ancho / 2, x + ancho / 2)
        piso = z - 78                                                                    # 32-6: del centro del buje al travesaño
        g = 4                                                                            # grueso de la chapa
        if l < 0:      # trasero: silla de chapa curvada sobre una bandeja de cuatro tornillos de 163 x 102, con muescas en los cantos cortos y el buje 15 mm adelantado (32-7 y fotos)
            by = y - 15
            borde = mf.CrossSection.batch_hull([redondo(x + a * 65.5, by + b * 35, 16) for a in (1, -1) for b in (1, -1)]) - redondo(x - 90, by, 16) - redondo(x + 90, by, 16)
            borde = borde.offset(-4, mf.JoinType.Round).offset(4, mf.JoinType.Round)
            alto = z - 30 - piso
            falda = [(22 + 25 * (1 - k / 12) ** 2.6, piso + 1 + (alto - 1) * k / 12) for k in range(13)]
            silla = mf.CrossSection([[(x + w, h) for w, h in falda] + [(x - w, h) for w, h in falda[::-1]]])
            lado = mf.CrossSection([[(by - 41, piso - 2), (by + 41, piso - 2), (y + 36, z - 38), (y + 34, z - 28), (y - 34, z - 28), (y - 36, z - 38)]])
            curva = lambda d, h: (en_y(silla.offset(-d, mf.JoinType.Round), y - 80, y + 60) ^ en_x(lado.offset(-d, mf.JoinType.Round), x - 80, x + 80)).translate((0, 0, h))
            m = aro + bandeja(borde, g, 9).translate((0, 0, piso + 0.05)) + curva(0, 0) - (curva(3, -3) + curva(3, -6) - en_x(disco(y, z, re + 4.2, 128), x - 40, x + 40))
            pies = [(x + a * 60, by + b * 32.5) for a in (1, -1) for b in (1, -1)]
        else:          # delantero: tres patas de chapa en canal, dos a los lados con cartela y una hacia el radiador
            pies = [(x - 50, y - 26), (x + 50, y - 26), (x, y + 49)]
            m = aro + caja(x - 17, x + 17, y - 38, y + 61, piso + 0.05, piso + g, 3) + caja(x - 64, x + 64, y - 41, y - 13, piso + 0.05, piso + g, 3)
            ala = mf.CrossSection([[(y - 38, piso + 1), (y + 61, piso + 1), (y + 61, piso + 7), (y + 44, piso + 16), (y + 34, z - 27), (y - 34, z - 27)]])
            m += en_x(ala, x - 17, x - 14) + en_x(ala, x + 14, x + 17)
            m += en_y(mf.CrossSection([[(x - 64, piso + 1), (x + 64, piso + 1), (x + 64, piso + 14), (x + 24, z - 20), (x - 24, z - 20), (x - 64, piso + 14)]]), y - 41, y - 38)
        m -= une([cil(10.2, 12, n=48).translate((a, b, piso + g)) for a, b in pies]) + en_x(disco(y, z, re, 128), x - 40, x + 40) + une([cil(5.3, 60, n=40).translate((a, b, piso - 20)) for a, b in pies])
        p[nombre] = m
        t += [cil(4.95, 34, n=40).translate((a, b, piso - 20)) + cil(9.8, 2.2, n=48).translate((a, b, piso + g + 0.05)) + mf.Manifold.extrude(mf.CrossSection.circle(8.2, 6), 7).translate((a, b, piso + g + 2.2)) for a, b in pies]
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
        ya0, yb0 = (y - 45, y + 56) if l > 0 else (ym - 54, ym + 54)
        viga = caja(x - 67.5, x + 88, ya0, yb0, piso - 24, piso, 8) - caja(x - 63.5, x + 84, ya0 + 4, yb0 - 4, piso - 25, piso - 4, 6)
        ya, yb = (ym - 40, ym + 40) if l > 0 else (y + 5, y + 38)                        # detrás, las patas dejan pasar el tubo de escape
        patas = une([caja(x + s * 68 - 15, x + s * 68 + 15, ya, yb, TABLA, piso - 3.9, 4) - caja(x + s * 68 - 12, x + s * 68 + 12, ya + 3, yb - 3, TABLA - 1, piso - 4, 3) for s in (1, -1)])
        if l > 0:
            viga -= caja(x + 26, x + 66, y + 52, y + 60, piso - 30, piso + 5)                 # muesca para el tubo de escape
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
