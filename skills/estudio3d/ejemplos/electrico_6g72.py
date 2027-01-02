"""Lo que le falta al 6G72 para poder arrancar, montado en un banco para aprender: arranque, carga, sensores, aire, agua, gasolina, corriente y apoyos.

Todo es orientativo: las posiciones y medidas de estas piezas son estimadas, no del manual."""
import math

import manifold3d as mf
import numpy as np

import culata_6g72 as cu
import frente_6g72 as frente
import poleas_6g72 as q
from culata_6g72 import CILINDROS, a_lo_largo, cil
from cubiertas_6g72 import CRUCE, OREJA_TAPA, RESPIRO
from exterior_6g72 import pleno, AGUA_MARIPOSA, AGUA_TERMOSTATO, ENTRADA, MARIPOSA, REGULADOR, RIEL, TOMA_CUERPO, TOMA_PCV, TOMA_VACIO, curva, eje_escape, eje_inyector, dirige, en_motor, manguera, mariposa, tor, torneado, tuerca, une
from motor_6g72_fundido import hacia_x
from tren_6g72 import barra

DBW = False                                              # con el acelerador electrónico: cambian dos ramales del mazo
TOMA_AIRE, CUELLO_CAJA = 322.0, 314.0                 # x del respiradero y del cuello del resonador en la manguera de aire
TABLA = -318.0                                       # cara de arriba del tablero
ALT, R_ALT, R_CIG = (302.0, 140.0), 29.5, 75.2       # eje del alternador y radios donde corre la correa
# y, z, radio: de cruzar dos fotos del motor completo (error de unos 4 píxeles); coinciden con la foto de frente. El tensor de la dirección, de la lámina de Stealth316
COMPRESOR, TENSORA, LOCA = (237.0, -5.0, 47.8), (131.0, -56.0, 45.0), (154.0, 99.0, 47.0)
DIRECCION = (-267.0, 98.0, 51.0)
TENSORA_DIR, R_CIG_DIR = (-157.0, 154.0, 31.0), 50.2
G_ARR = 117.9                                        # el arranque va abajo, del lado del radiador, a esta vuelta desde arriba: 11E-7 y foto de la placa trasera
ARR = (151.6 * math.sin(math.radians(G_ARR)), 151.6 * math.cos(math.radians(G_ARR)))
OREJAS = [(ARR[0] + 37.6, ARR[1] + 32.7), (ARR[0] - 19.8, ARR[1] - 43.8)]   # tornillos de la brida, medidos en 11E-7: a 95,6 uno de otro
# placa trasera, calcada de la foto y llevada a mm con los agujeros del bloque: contorno y agujeros de la campana (y, z)
PLACA = [(-183.2, 7.2), (-180.1, 22.2), (-168.2, 33.7), (-163.6, 48.8), (-153.8, 106.8), (-156.4, 122.5), (-147.3, 132.2), (-129.4, 138.3), (-100.5, 164.4), (-69.8, 184.8), (-55.3, 196.4), (-52.1, 209.7), (-42.8, 214.9), (-32.7, 211.5), (-29.2, 201.8), (-23.7, 185.0), (-16.9, 169.8), (-5.0, 159.4), (9.2, 156.5), (20.9, 166.3), (29.3, 183.0), (28.0, 198.7), (35.5, 209.5), (49.7, 205.1), (71.5, 191.5), (98.5, 165.4), (128.2, 139.6), (147.7, 135.8), (157.0, 123.9), (155.3, 110.7), (161.3, 71.1), (170.0, 33.0), (181.5, 27.0), (184.2, 11.5), (181.1, -10.3), (181.4, -31.2), (177.6, -55.8), (173.9, -80.4), (163.0, -102.7), (142.9, -114.9), (125.1, -120.3), (109.0, -130.4), (96.1, -148.2), (85.2, -152.8), (77.5, -144.1), (80.6, -108.0), (84.2, -42.8), (88.2, -2.1), (90.4, 27.5), (85.2, 57.3), (66.9, 77.1), (42.8, 83.3), (-17.0, 81.5), (-61.1, 72.6), (-78.4, 60.6), (-89.1, 34.7), (-88.5, -28.1), (-87.6, -76.4), (-113.6, -70.4), (-136.0, -55.2), (-142.0, -30.9), (-153.5, -10.2), (-164.1, -2.5), (-178.3, -2.5)]
CAMPANA = [(-173.3, 8.1), (-141.3, 124.1), (-45.2, 202.1), (44.8, 202), (140.8, 124), (172.8, 8), (86.1, -125.8)]
FASE_PINON = 15.75                                  # el diente entra en el hueco de la corona, medido contra su malla
VIAJE_PINON = 11.0
APOYOS_M = [(1, -34, [(-48, 22, 122), (-20, 37, 120)]), (-1, 92, [(80, 20, 125), (100, 40, 121.2)])]
VENT = (50.0, 442.0, -60.0)                          # centro del ventilador


def caja(x1, x2, y1, y2, z1, z2, r=4.0):
    r = min(r, (x2 - x1) / 2 - 0.1, (y2 - y1) / 2 - 0.1)
    p = mf.CrossSection.square((x2 - x1 - 2 * r, y2 - y1 - 2 * r)).translate((x1 + r, y1 + r)).offset(r, mf.JoinType.Round, quality=24)
    return mf.Manifold.extrude(p, z2 - z1).translate((0, 0, z1))


def en_x(perfil, x1, x2):
    """Extruye en x un perfil dibujado en (y, z)."""
    return mf.Manifold.extrude(perfil, x2 - x1).transform(np.array([[0, 0, 1, x1], [1, 0, 0, 0], [0, 1, 0, 0]], float))


def disco(y, z, r, n=64):
    return mf.CrossSection.circle(r, n).translate((y, z))


def tornillo_lateral(l, x, z, cara, agarre):
    return tor(10, agarre, 14).rotate((-90 * l, 0, 0)).translate((x, l * cara, z))


# ---------- carga ----------

def acanalada(r, y, z, x1, x2, n, eje=8.5):
    """Polea con n acanaladuras centradas entre x1 y x2, con pestañas."""
    c = (x1 + x2) / 2
    surcos = une([hacia_x(torneado([(r - 2.6, 0), (r + 0.5, -1.4), (r + 0.5, 1.4)], 72), 1).translate((c + 3.56 * (i - (n - 1) / 2), y, z)) for i in range(n)])
    return barra(r - 0.1, x1, x2, y, z) - surcos + barra(r + 3, x1 - 2, x1 + 0.02, y, z) + barra(r + 3, x2 - 0.02, x2 + 2, y, z) - barra(eje, x1 - 10, x2 + 10, y, z, 48)


def lisa(r, y, z, x1, x2):
    """Rueda lisa que empuja el lomo de la correa, con su rodamiento."""
    h = x2 - x1
    perfil = [(5.05, h - 2), (5.05, 1), (15, 1), (15.5, 3), (18.5, 3), (19, 1.5), (23, 1.5), (25.5, 4), (26, 8), (r - 10, 8), (r - 5, 1.2), (r - 4, 0), (r - 0.8, 0), (r, 0.8), (r, h - 0.8), (r - 0.8, h), (r - 4, h), (r - 9, h - 8), (24, h - 8), (22, h - 2)]
    return hacia_x(torneado(perfil, 128), 1).translate((x1, y, z))


def cinta(ruedas, x1, x2, g=3.6):
    """Correa cerrada por [(y, z, radio, sentido)]; sentido -1, la que toca por el lomo."""
    ruedas = [(y, z, r + (g + 0.1) / 2, s) for y, z, r, s in ruedas]
    giros = []
    for (y0, z0, r0, s0), (y1, z1, r1, s1) in zip(ruedas, ruedas[1:] + ruedas[:1]):
        # normal hacia fuera del tramo recto que toca las dos ruedas
        giros.append(math.atan2(z1 - z0, y1 - y0) - math.pi / 2 + math.asin((s0 * r0 - s1 * r1) / math.hypot(y1 - y0, z1 - z0)))
    p, vuelta = [], 0
    for k, (y, z, r, s) in enumerate(ruedas):
        a, d = giros[k - 1], giros[k] - giros[k - 1]
        d = d % (2 * math.pi) if s > 0 else -(-d % (2 * math.pi))
        vuelta += d
        p += [(y + s * r * math.cos(a + d * t), z + s * r * math.sin(a + d * t)) for t in np.linspace(0, 1, 40)]
    c = mf.CrossSection([p])
    assert abs(vuelta - 2 * math.pi) < 1e-6, "la correa se cruza: revisa el orden de las ruedas"
    return en_x(c.offset(g / 2, mf.JoinType.Round, quality=64) - c.offset(-g / 2, mf.JoinType.Round, quality=64), x1, x2)


def largo_perno(x, z, y1, y2, s=1):
    """Tornillo M8 a lo largo de y, con la cabeza en y2."""
    return cil(3.95, y2 - y1, n=32).rotate((-90 * s, 0, 0)).translate((x, s * y1, z)) + mf.Manifold.extrude(mf.CrossSection.circle(7.4, 6), 7).rotate((-90 * s, 0, 0)).translate((x, s * y2, z))


def alternador():
    """Alternador, compresor del aire, tensor y rodillo con su correa, como en 11E-29 y en la foto del motor de frente. Formas y soportes, estimados."""
    y, z = ALT
    # como en las dos fotos de 3S Warehouse y la de Stealth316: ventanas altas que doblan el canto, orejas a 125 grados y tapa trasera con disipador, enchufe y borne
    gx = lambda p: hacia_x(torneado(p, 96), 1).translate((0, y, z))
    vuelta = lambda m, n: une([m.rotate((360 / n * i, 0, 0)) for i in range(n)]).translate((0, y, z))
    c = gx([(0, -262), (22, -262), (44, -259.5), (57, -255), (63.5, -247), (65, -240), (65, -222), (60, -221.9)] + [q for k in range(8) for q in ((60, -221 + 3 * k), (59.3, -220.5 + 3 * k), (59.3, -219.5 + 3 * k), (60, -219 + 3 * k))] + [(60, -198.1), (64, -198), (64, -176), (60, -164), (50, -158), (0, -158)])
    c -= gx([(0, -256), (38, -255), (52, -251), (58, -243), (58, -176), (54, -168), (0, -163)])
    c += gx([(51, -230), (58.2, -230), (58.2, -190), (51, -190)])                  # estator
    c -= vuelta(mf.Manifold.batch_hull([mf.Manifold.cube((10, 9, 1), True).translate((-259, 0, 55)), mf.Manifold.cube((30, 9, 1), True).translate((-244, 0, 57)), mf.Manifold.cube((22, 9, 1), True).translate((-239, 0, 68))]), 24)
    c -= vuelta(mf.Manifold.batch_hull([mf.Manifold.cube((14, 3, 1), True).translate((-259, 0, 25)), mf.Manifold.cube((14, 7.4, 1), True).translate((-257, 0, 44))]), 24)
    c -= vuelta(mf.Manifold.cube((16, 9, 22), True).translate((-178, 0, 60)), 24) + barra(9, -270, -150, y, z)
    abajo, arriba = (y - 66, z - 49.5), (y - 3, z + 82.4)                         # a 82,5 del eje y 125 grados entre ellas, de la foto
    for o in (abajo, arriba):
        for x1, x2 in ((-256.95, -240), (-190, -178)):
            c += en_x(mf.CrossSection.batch_hull([disco(*o, 11), disco(y + (o[0] - y) * 0.72, z + (o[1] - z) * 0.72, 20)]), x1, x2) - barra(58.5, -300, 0, y, z)
        c -= barra(5.2, -300, -100, *o, 40)
    for a in (-37, -129, 144, 42):                                               # cuatro tornillos largos por fuera de las chapas
        q = (y + 66 * math.cos(math.radians(a)), z + 66 * math.sin(math.radians(a)))
        c += en_x(disco(*q, 5.5), -240, -224) + en_x(disco(*q, 5.5), -197, -182) + barra(2.5, -245, -183, *q, 24) + en_x(disco(*q, 4.6, 6), -244, -239.9)
    # tapa trasera, en ejes de la foto (vista por detrás) y girada a su sitio
    pz = lambda p, x1, x2: en_x(mf.CrossSection([p]), x1, x2)
    marca = lambda yy, zz, a, b, x1, x2, g=0: en_x(mf.CrossSection.square((a, b), True).rotate(g).translate((yy, zz)), x1, x2)
    atras = pz([(-58, 0), (-54, -30), (-30, -38), (8, -53), (20, -53), (50, -28), (52, 2), (45, 30), (24, 53), (-5, 56), (-46, 36)], -159, -150)
    atras -= marca(-27, 20, 62, 32, -153, -149, 60) + une([marca(-27 + 15.5 * k * 0.5, 20 + 15.5 * k * 0.866, 11, 28, -160, -152.9, 60) for k in (-1.5, -0.5, 0.5, 1.5)])
    atras += une([marca(-27 + 2.6 * k * 0.5, 20 + 2.6 * k * 0.866, 1, 32.4, -158.5, -151.5, 60) for k in range(-11, 12)]) + marca(-24, 21.7, 62.4, 3, -153.1, -150, 60)
    atras -= une([marca(a, b, 17, 4, -160, -149, -30) for a, b in ((32, -11), (28.5, -17), (24, -25), (20.5, -31))]) + une([en_x(disco(a, b, 2.6, 24), -160, -149) for a, b in ((-16, -20), (-6, -28), (41, -25), (30, -38))])
    atras += en_x(disco(0, 0, 18), -159, -147) + une([marca(a, b, 5, 5, -147.1, -146.6, 45) for a, b in ((0, 4), (-3.6, -2.4), (3.6, -2.4))]) + en_x(disco(-42, -28.6, 8), -151, -149.4)
    atras += en_x(mf.CrossSection.square((22, 18), True).offset(2, mf.JoinType.Round, quality=16).translate((26, 17)), -152, -141) - marca(26, 17, 21, 17, -148, -140) + marca(21, 17, 0.9, 9, -149, -142.5) + marca(31, 17, 0.9, 9, -149, -142.5)
    atras += en_x(disco(12.8, 48, 9.5), -151, -145) + en_x(disco(12.8, 48, 5.5, 6), -145.1, -141.5) + en_x(disco(12.8, 48, 3, 32), -142, -128)
    c += atras.rotate((-53, 0, 0)).translate((0, y, z)) - barra(9, -270, -157, y, z)
    # bobinado de cobre, dos coronas de vueltas que asoman por las ventanas
    cobre = une([gx([(49.5, x - 4.5), (55.5, x - 4.5), (55.5, x + 4.5), (49.5, x + 4.5)]) - vuelta(mf.Manifold.cube((12, 1.7, 5), True).rotate((0, 0, 14)).translate((x, 0, 54.6)), 72) for x in (-235, -185)])
    # rotor con la polea en forma de copa y la tuerca dentro
    rot = acanalada(R_ALT, y, z, -297.9, -275.9, 6, 5) - barra(24.5, -305, -281.4, y, z) + barra(8.5, -294.4, -158, y, z, 48) + barra(14, -276, -262.1, y, z, 48) + en_x(disco(y, z, 13, 6), -292.4, -281.3) + barra(16, -283.4, -281.3, y, z, 64)
    rot += barra(48, -232, -190, y, z) + barra(46, -241, -239, y, z) + une([mf.Manifold.cube((6, 3, 18), True).translate((-243.5, 0, 36)).rotate((a, 0, 0)).translate((0, y, z)) for a in range(0, 360, 36)])
    # largo por fuera, como lo da el catálogo: 1156 (45,5 pulgadas, 6 canales)
    correa = cinta([(0, 0, R_CIG, 1), (*TENSORA, -1), (*COMPRESOR, 1), (*ALT, R_ALT, 1), (*LOCA, -1)], -297.6, -276.2)
    # compresor: cuerpo con costillas, cabeza, cuatro patas y sus dos tomas de gas
    yc, zc, rc = COMPRESOR
    comp = barra(55, -236, -120, yc, zc) + barra(57.5, -120, -96, yc, zc) + barra(57.5, -246, -236, yc, zc) + barra(24, -268, -246, yc, zc) + une([barra(57, x, x + 3, yc, zc) for x in range(-226, -124, 14)])
    patas = [(x, zp) for x in (-176, -122) for zp in (45, -55)]
    comp += une([mf.Manifold.batch_hull([cil(10, 40, n=48).rotate((-90, 0, 0)).translate((x, 143.05, zp)), caja(x - 10, x + 10, 190, 215, *sorted((zp - math.copysign(8, zp), zp - math.copysign(30, zp))), 2)]) for x, zp in patas])
    comp += caja(-126, -98, yc - 26, yc + 32, zc + 40, zc + 61, 4)            # las dos tomas de gas, juntas detrás, con un tornillo en medio
    comp -= une([cil(rt, 30, n=40).translate((-112, yc + d, zc + 48)) for d, rt in ((-13, 7), (19, 9))])
    comp += cil(4, 10, n=32).translate((-112, yc + 3, zc + 60)) + mf.Manifold.extrude(mf.CrossSection.circle(6.5, 6), 4).translate((-112, yc + 3, zc + 61))
    comp += barra(53.5, -268, -244, yc, zc) - barra(50, -269, -247, yc, zc) - une([cil(3.5, 12, n=24).translate((-256, 0, 46)).rotate((a, 0, 0)).translate((0, yc, zc)) for a in range(0, 360, 30)]) + barra(24, -268, -246, yc, zc)      # campana del embrague magnético
    comp -= barra(8.6, -300, -230, yc, zc, 48) + une([cil(4.3, 60, n=32).rotate((-90, 0, 0)).translate((x, 140, zp)) + cil(9, 40, n=40).rotate((-90, 0, 0)).translate((x, 183.05, zp)) for x, zp in patas])
    # polea de 101,6 con pestañas (catálogo de MSC105CVS; la foto de frente da 100): copa honda, con el plato del embrague magnético al fondo, tres remaches y la tuerca
    pc = acanalada(rc, yc, zc, -293.5, -271.5, 6, 5) - barra(rc - 6.5, -300, -276.5, yc, zc) + barra(8.5, -285, -227.6, yc, zc, 48)
    pc += barra(41.5, -281.5, -278, yc, zc) - barra(35, -282, -279.5, yc, zc) + barra(16, -284, -276, yc, zc, 64) + en_x(disco(yc, zc, 9.8, 6), -289, -283.9)
    pc += une([en_x(mf.CrossSection.batch_hull([disco(yc + 12 * math.cos(a), zc + 12 * math.sin(a), 7), disco(yc + 30 * math.cos(a), zc + 30 * math.sin(a), 6)]), -282, -279) + barra(4, -284, -276, yc + 30 * math.cos(a), zc + 30 * math.sin(a), 24) for a in np.radians((90, 210, 330))])
    pc = pc.translate((-4.4, 0, 0))                                            # al plano de la correa
    # soporte: placa a los dos machones del costado, brazo al frente y hoja con el rodillo y las dos orejas del alternador
    P1, P2 = (-168, 16, 125.1), (-121, 24, 123.1)
    sop = [caja(x - 11, x + 11, cara, 137, z0 - 11, z0 + 11, 6) for x, z0, cara in (P1, P2)] + [caja(-187, -108, 131, 137, -66, 56, 6)] + [cil(10, 12, n=48).rotate((-90, 0, 0)).translate((x, 131, zp)) for x, zp in patas]
    sop.append(en_x(mf.CrossSection.batch_hull([disco(142, 47, 8), disco(142, 38, 8)]) + mf.CrossSection.batch_hull([disco(142, 47, 8), disco(190, 86, 10), disco(186, 60, 9)]), -187, -175))
    sop.append(barra(10, -187, -175, 190, 86))
    # hoja de delante: brazo por encima del alternador hasta su oreja de arriba, rodillo y oreja de abajo
    hoja = [(arriba, (278, 212)), ((278, 212), (232, 172)), ((232, 172), (171, 162)), ((171, 162), (158, 121)), ((158, 121), LOCA[:2]), (LOCA[:2], (190, 86)), ((190, 86), (225, 72)), ((225, 72), abajo)]
    sop += [en_x(mf.CrossSection.batch_hull([disco(*a, 12), disco(*k, 12)]), -269, -257.05) for a, k in hoja] + [barra(12, -274.9, -257.05, *LOCA[:2]), barra(10, -257.1, -186.9, 190, 86)]
    sop = une(sop) - barra(5.2, -300, -230, *abajo, 40) - barra(5.2, -300, -230, *arriba, 40) - barra(5, -300, -240, *LOCA[:2], 40) - barra(5.05, -300, -240, 171, 162, 40) - barra(5.05, -300, -240, 158, 121, 40)
    sop -= une([caja(x - 11, x + 11, 143.02, 200, zp - 14, zp + 14, 1) for x, zp in patas])
    sop -= une([cil(5.2, 60, n=40).rotate((-90, 0, 0)).translate((x, 100, z0)) + cil(11, 25, n=48).rotate((-90, 0, 0)).translate((x, 136.99, z0)) for x, z0, _ in (P1, P2)] + [cil(4, 40, n=32).rotate((-90, 0, 0)).translate((x, 120, zp)) for x, zp in patas])
    # soporte de la tensora: placa sobre el soporte del filtro, con su ranura de ajuste
    yt, zt, _ = TENSORA
    st = en_x(mf.CrossSection.batch_hull([disco(yt, zt - 8, 14), disco(yt, zt + 10, 14)]) + mf.CrossSection.batch_hull([disco(yt, zt + 10, 14), disco(126, 40, 10), disco(156, 40, 10)]), -275.9, -271.9)
    st += barra(9, -271.95, -243.5, 126, 40, 48) + barra(9, -271.95, -243.5, 156, 40, 48)
    st -= en_x(mf.CrossSection.batch_hull([disco(yt, zt - 6, 5.1), disco(yt, zt + 6, 5.1)]), -285, -260) + barra(4.1, -285, -230, 126, 40, 32) + barra(4.1, -285, -230, 156, 40, 32)
    st -= frente.filtro()[0]["soporte_filtro"][0]
    t = [tornillo_lateral(1, x, z0, cara, 137 - cara) for x, z0, cara in (P1, P2)] + [largo_perno(x, zp, 131, 183.1) for x, zp in patas]
    t += [barra(4.9, -306.4, -245 if q_ is LOCA else -272, *q_[:2], 40) + en_x(disco(*q_[:2], 9.8, 6), -305.9, -298.9) + barra(12, -298.9, -296.95, *q_[:2]) for q_ in (LOCA, TENSORA)]
    t += [barra(3.9, -279.4, -246.3, a, 40, 32) + en_x(disco(a, 40, 7.4, 6), -281.4, -275.95) for a in (126, 156)]
    t += [barra(5, -277, -230, *o, 40) + en_x(disco(*o, 9.8, 6), -277, -269.05) + en_x(disco(*o, 9.8, 6) - disco(*o, 5.05), -239.9, -232) for o in (abajo,)]
    t.append(barra(5, -277, -168, *arriba, 40) + en_x(disco(*arriba, 9.8, 6), -277, -269.05) + en_x(disco(*arriba, 9.8, 6) - disco(*arriba, 5.05), -177.9, -170))       # pasador largo por las dos orejas
    return {"alternador": c, "cobre_alternador": cobre - c, "rotor_alternador": rot, "correa_alternador": correa, "soporte_alternador": sop, "compresor_aire": comp, "polea_compresor": pc,
            "polea_loca": lisa(LOCA[2], *LOCA[:2], -297.9, -275.9), "polea_tensora": lisa(TENSORA[2], *TENSORA[:2], -297.9, -275.95), "soporte_tensora": st}, t


def soporte_delantero():
    """Soporte delantero del motor: placa horizontal con tres espárragos, delante de la correa. Placa y espárragos, de cruzar dos fotos; cómo llega al bloque, estimado."""
    pies = [(-284, 194), (-283, 124), (-261, 148)]
    placa = caja(-296, -250.5, 108, 206, 187, 195, 5)
    cara = en_x(mf.CrossSection.batch_hull([disco(118, 184, 8), disco(196, 184, 8), disco(171, 162, 12), disco(158, 121, 12)]) + mf.CrossSection.batch_hull([disco(118, 184, 8), disco(150, 92, 13), disco(158, 121, 12), disco(171, 162, 12)])
                + mf.CrossSection.batch_hull([disco(150, 92, 13), disco(190, 86, 10)]) + mf.CrossSection.batch_hull([disco(190, 86, 10), disco(186, 60, 9)]), -257, -250.5)
    nervio = mf.Manifold.extrude(mf.CrossSection([[(-292, 187.5), (-256, 187.5), (-256, 150), (-262, 150)]]), 7).rotate((90, 0, 0)).translate((0, 125, 0))
    m = placa + cara + nervio + barra(9, -250.6, -187.05, 186, 60)
    m -= une([barra(r, -320, -180, *p, 40) for p, r in (((171, 162), 5.05), ((158, 121), 5.05), (LOCA[:2], 5.05), ((190, 86), 10.05))]) + une([cil(6, 40, n=48).translate((x, y, 170)) + cil(10.8, 10, n=48).translate((x, y, 176.98)) for x, y in pies])
    esparragos = une([cil(5.95, 70, n=48).translate((x, y, 187)) + mf.Manifold.extrude(mf.CrossSection.circle(10.4, 6), 9).translate((x, y, 177.9)) for x, y in pies])
    t = [barra(4.95, -c, -250.6, *p, 40) + en_x(disco(*p, 9.8, 6), -c, -269.05) for p, c in (((171, 162), 277), ((158, 121), 271.2))]      # el de abajo, de cabeza baja: queda detrás del rodillo
    return {"soporte_delantero": m, "esparragos_soporte": esparragos}, t


def direccion():
    """Bomba de la dirección hidráulica con su correa de cuatro canales y su tensor de brazo. Sitio, de las fotos; el fondo de cada pieza, estimado."""
    y, z, r = DIRECCION
    yt, zt, rt = TENSORA_DIR
    x1, x2 = -266.1, -253.9
    A, B = (-203.0, 102.0), (-205.0, 145.0)                                 # los dos tornillos del brazo del tensor
    # bomba: barril con nervios, tapa trasera, válvula con el tornillo hueco de la presión y toma de retorno
    bomba = barra(33, -236, -196, y, z) + barra(38, -196, -166, y, z) + barra(20, -246, -236, y, z) + une([barra(36, x, x + 3, y, z) for x in (-230, -220, -210)])
    bomba += barra(15, -214, -160, y - 14, z + 36) + barra(17, -182, -160, y - 14, z + 36) + en_x(disco(y - 14, z + 36, 13, 6), -160.05, -150)
    bomba += cil(11, 26, n=48).translate((-216, y + 12, z + 26)) + cil(8, 40, n=48).translate((-216, y + 12, z + 26)) - cil(5.5, 40, n=40).translate((-216, y + 12, z + 40))
    bomba += mf.Manifold.extrude(mf.CrossSection.circle(8.5, 6), 9).translate((-172, y - 14, z + 51)) + cil(6, 14, n=48).translate((-172, y - 14, z + 59)) + caja(-181, -163, y - 21, y - 7, z + 67, z + 84, 3)      # interruptor de presión con su enchufe
    bomba -= barra(7.6, -260, -200, y, z, 48)
    # polea de copa: el plato va al fondo, con sus agujeros y la tuerca dentro
    polea = barra(r - 6, -252, -249, y, z) + acanalada(r, y, z, x1, x2, 4, r - 6.05) + barra(r + 2.9, -252, -249, y, z)
    polea = polea - une([barra(8, -280, -240, y + 30 * math.cos(a), z + 30 * math.sin(a), 48) for a in np.radians((30, 150, 270))]) + barra(7.5, -258, -206, y, z, 48) + en_x(disco(y, z, 11, 6), -260, -251.9)
    correa = cinta([(0, 0, R_CIG_DIR, 1), (yt, zt, rt, 1), (*DIRECCION, 1)], x1 + 0.2, x2 - 1.2)      # por fuera mide 946; el repuesto, 927 (Continental): el 2 % es error de las fotos
    P1, P2 = (-150, 26, 122.1), (-108, 32, 130.1)
    sop = [caja(x - 11, x + 11, -141, -cara, z0 - 11, z0 + 11, 5) for x, z0, cara in (P1, P2)] + [caja(-186, -96, -141, -135, 10, 46, 5)]
    sop.append(en_x(mf.CrossSection.batch_hull([disco(-143, 40, 8), disco(-143, 20, 8), disco(y + 30, z - 30, 14)]), -186, -176))
    sop.append(en_x(mf.CrossSection.batch_hull([disco(y, z, 53)]) + mf.CrossSection.batch_hull([disco(*A, 11), disco(*B, 11), disco(y + 34, z, 18)]), -186, -176))
    sop += [barra(9, -273, -176, *p, 48) for p in (A, B)]
    sop = une(sop) - barra(38.1, -240, -160, y, z)
    patas = [(y + 45 * math.cos(a), z + 45 * math.sin(a)) for a in np.radians((60, 200, 310))]
    bomba += une([en_x(mf.CrossSection.batch_hull([disco(*p, 7), disco(y + (p[0] - y) * 0.7, z + (p[1] - z) * 0.7, 9)]), -194.5, -186.05) for p in patas]) - barra(32, -230, -180, y, z)
    sop += une([barra(7, -186, -176, *p, 32) for p in patas]) - barra(38.1, -240, -160, y, z)
    ag = une([barra(4.1, -200, -170, *p, 32) for p in patas])
    sop -= ag + bomba + une([barra(5.05, -280, -240, *p, 40) for p in (A, B)]) + une([cil(5.2, 60, n=40).rotate((90, 0, 0)).translate((x, -100, z0)) + cil(11, 25, n=48).rotate((90, 0, 0)).translate((x, -140.99, z0)) for x, z0, _ in (P1, P2)])
    # brazo del tensor: gira en B y se aprieta en A; lleva el cuadro de media pulgada para la palanca
    brazo = en_x(mf.CrossSection.batch_hull([disco(*B, 12), disco(*A, 12)]) + mf.CrossSection.batch_hull([disco(*B, 12), disco(yt, zt, 13)]) + mf.CrossSection.batch_hull([disco(yt, zt, 13), disco(yt + 8, zt + 24, 10)]) - mf.CrossSection.square((13, 13), True).translate((yt + 8, zt + 24)), -279, -273.05)
    brazo -= en_x(mf.CrossSection.batch_hull([disco(A[0] - 5, A[1] - 0.5, 5.3), disco(A[0] + 5, A[1] + 0.5, 5.3)]), -300, -250) + barra(5.2, -300, -250, *B, 40) + barra(5.1, -300, -250, yt, zt, 40)
    brazo += barra(9, -273.1, -269.3, yt, zt, 48) - barra(5.1, -300, -250, yt, zt, 40)
    t = [tornillo_lateral(-1, x, z0, cara, 141 - cara) for x, z0, cara in (P1, P2)] + [barra(3.9, -199, -177, *p, 32) + en_x(disco(*p, 6.6, 6), -201, -194.55) for p in patas]
    t += [barra(4.9, -287, -242, *p, 40) + en_x(disco(*p, 9.8, 6), -287, -279.05) for p in (A, B)] + [barra(4.9, -287, -252, yt, zt, 40) + en_x(disco(yt, zt, 9.8, 6), -287, -279.05)]
    rueda = acanalada(rt, yt, zt, -267.2, -253.9, 4, 5.05)            # 17,3 de ancho, de catálogo
    return {"bomba_direccion": bomba - ag, "polea_direccion": polea, "correa_direccion": correa, "soporte_direccion": sop + brazo, "polea_tensora_direccion": rueda}, t


# ---------- arranque ----------

def pinon(fase=None):
    """8 dientes de módulo 2,54 corregidos hasta 28,2 de diámetro (Lester 17131), en reposo delante de la corona, con el tubo de su embrague."""
    m, inv = 2.54, lambda a: math.tan(a) - a
    rp, x = 4 * m, 0.55
    rb, mitad = rp * math.cos(math.radians(20)), (math.pi / 2 + 2 * x * math.tan(math.radians(20))) / 8 + inv(math.radians(20))
    flanco = [(r, max(mitad - inv(math.acos(min(1, rb / r))), 0.35 / r) * 0.93) for r in np.linspace(rb, 14.1, 8)]
    p = []
    for i in range(8):
        g = 2 * math.pi * i / 8 + math.radians(FASE_PINON if fase is None else fase)
        for r, a in [(8.3, -flanco[0][1])] + [(r, -a) for r, a in flanco] + [(r, a) for r, a in flanco[::-1]] + [(8.3, flanco[0][1])]:
            p.append((r * math.cos(g + a), r * math.sin(g + a)))
    return en_x(mf.CrossSection([p]), 190, 203) + barra(12.5, 178, 190.01) - barra(6.1, 170, 210, n=48)


def arranque():
    """De reducción, como la foto de Stealth316: tapa y caja de aluminio, cuerpo negro, nariz con ventana y solenoide al costado. Vista de atrás, medida en 11E-7; largos, por la foto."""
    y, z = ARR
    gira = lambda perfil, n=96: hacia_x(torneado(perfil, n), 1).translate((0, y, z))
    pasadores = [(y + 31 * math.cos(a), z + 31 * math.sin(a)) for a in (math.radians(92), math.radians(271))]
    sol, borne_b, borne_m = (y + 63.5, z + 12.5), (y + 60.5, z + 24.7), (y + 65.7, z - 0.7)
    # tapa trasera con su resalte escalonado, cuerpo y caja de la reducción
    tapa = gira([(0, 27), (9, 27), (10, 28), (10, 30), (21, 31), (22, 33.5), (35, 34), (37, 36.5), (38, 40), (38, 64), (0, 64)]) - gira([(0, 20), (5.5, 20), (5.5, 28.5), (0, 28.5)], 48)
    tapa += une([en_x(disco(*p, 5.6, 6), 30.5, 35) + barra(7, 34.5, 36.5, *p, 32) for p in pasadores]) + une([barra(3.4, 32, 34.5, y + 27 * math.cos(a), z + 27 * math.sin(a), 24) for a in (math.radians(66.7), math.radians(246))])
    caja_ = gira([(0, 118), (37.8, 118), (38.2, 119), (38.2, 160), (38, 166), (38, 181), (0, 181)])
    caja_ += en_x(mf.CrossSection.batch_hull([disco(*sol, 27.5), disco(y, z, 34)]), 150, 176) + gira([(0, 114), (38.4, 114), (38.4, 118.01), (0, 118.01)])
    caja_ += en_x(mf.CrossSection.batch_hull([disco(*a, 11) for a in OREJAS] + [disco(y, z, 38)]), 176, 187.9)
    ang = math.atan2(sol[1] - z, sol[0] - y)
    vista = [(sol[0] + 20 * math.cos(ang + k), sol[1] + 20 * math.sin(ang + k)) for k in (0.9, -0.9)]           # tornillos que sujetan el solenoide
    caja_ += une([en_x(disco(*q, 5, 6), 175.9, 179) for q in vista])
    hueco = barra(17, 177, 200, y, z) + une([barra(5.2, 150, 200, *a, 40) + barra(9.6, 150, 175.95, *a, 48) for a in OREJAS])
    # nariz: cono hueco con cojinete; la corona y el volante le abren la ventana
    nariz = gira([(0, 187.85), (36.4, 187.85), (36.4, 193), (13, 234), (13, 245), (0, 245)]) - gira([(0, 187), (31, 187), (31, 192), (18, 216), (8, 230), (0, 230)]) - barra(145.4, 180, 217, 0, 0, 256) - barra(138.5, 216.9, 260, 0, 0, 256)
    cuerpo = barra(37.5, 63.9, 114.05, y, z, 96) + gira([(37.5, 71), (38.1, 71.5), (38.1, 73.5), (37.5, 74)]) - gira([(36.8, 90), (39, 90), (39, 91), (36.8, 91)])
    cuerpo += hacia_x(torneado([(0, 88), (22, 88), (26, 89), (26, 150.05), (0, 150.05)], 96), 1).translate((0, *sol)) + hacia_x(torneado([(0, 74), (19, 74), (21, 76), (22, 88.05), (0, 88.05)], 64), 1).translate((0, *sol))
    cuerpo += en_x(mf.CrossSection.batch_hull([disco(sol[0] + 16.4, sol[1] + 2.6 + k, 4.5, 24) for k in (-2, 2)]), 60, 74.05) - en_x(mf.CrossSection.batch_hull([disco(sol[0] + 16.4, sol[1] + 2.6 + k, 3.2, 24) for k in (-2, 2)]), 59, 70)
    # cable del solenoide a las escobillas, por dentro de la tapa
    cuerpo += manguera([(66, *borne_m), (63, borne_m[0] - 8, borne_m[1] - 16), (64, y + 40, z - 22), (74, y + 33, z - 14)], 3.6, 16, 5)
    bornes = barra(4, 58, 76, *borne_b, 32) + barra(4, 58, 76, *borne_m, 32) + une([en_x(disco(*q, 7, 6), 64, 69) for q in (borne_b, borne_m)]) + mf.Manifold.cube((9, 0.8, 6.3)).translate((62, sol[0] + 16, sol[1] - 0.5))
    eje_ = barra(6, 170, 244, y, z, 48)
    caja_ = caja_ + tapa - hueco - bornes
    cuerpo = cuerpo + nariz + eje_ - caja_ - bornes
    # chapa trasera: ventana del arranque, agujeros de la campana y sus dos tornillos; el grueso, estimado
    placa = en_x(mf.CrossSection([PLACA[::-1]]).offset(1.5, mf.JoinType.Round, quality=16).offset(-1.5, mf.JoinType.Round, quality=16), 188.1, 190.1)
    placa -= barra(36.7, 180, 200, y, z) + une([barra(5.8, 180, 200, *a, 40) for a in CAMPANA]) + une([barra(5.2, 180, 200, *a, 40) for a in OREJAS]) + barra(15.3, 180, 200, 0.5, 110.6)
    placa -= caja(180, 200, -96.8, 96.8, -140, -9) + caja(180, 200, -114.5, 114.5, -20, -8, 1) + caja(180, 200, -86.5, 86.5, -62, 77.5)
    placa += une([en_x(disco(*a, 6.5, 6), 190.05, 194) for a in ((-110.5, 74.8), (112, 84.7))])       # shortcut: cabezas sin rosca en el bloque; ponerla si se dibuja la fundición por detrás
    t = []
    t += [barra(4.9, 168, 202, *a, 40) + en_x(disco(*a, 8.1, 6), 168, 175.9) + en_x(disco(*a, 8.1, 6), 194.1, 201) for a in OREJAS]
    return {"arranque": cuerpo, "caja_arranque": caja_, "bornes_arranque": bornes, "pinon_arranque": pinon().translate((0, y, z)), "placa_arranque": placa}, t


# ---------- sensores ----------

G_CIG = 13.5                                 # el sensor mira al cigüeñal desde el lado del radiador (13A-61, lámina D, desde 1993)
CABLE_CIG = [(-211, 74, 17.8), (-212, 86, 22), (-224, 93, 32), (-246, 84, 62), (-262, 73, 94), (-262, 64, 131)]
LEVA_S = (-227.3, 265.7)
ASPAS_LEVA = ((52, 15), (232, 15), (412, 15), (620, 30))      # grado del cigüeñal en que pasa el centro de cada aspa y su medio ancho en grados de leva


def sensores():
    gira = lambda m: m.rotate((G_CIG, 0, 0)).translate((-213.2, 0, 0))
    cub = lambda x, y, z, a, b, c: mf.Manifold.cube((x, y, z), True).translate((a, b, c))
    # cuerpo de la foto: dos orejas, dos dedos con la ranura por donde pasan las aspas, y el remate del que salen los hilos
    orejas = mf.Manifold.batch_hull([hacia_x(cil(7.6, 4.5, n=64), -1).translate((5, 61, s * 15.9)) for s in (-1, 1)])
    cig = orejas + cub(4.5, 24, 21, 2.76, 61, 0) + cub(5.6, 6.5, 33, 2.4, 75.5, 0) + cub(11.2, 20, 21, -1.2, 47.5, 0) - cub(3.6, 18, 30, 0, 37.5, 0)
    cig = gira(cig - une([hacia_x(cil(3.5, 20, n=32), -1).translate((10, 61, s * 15.9)) for s in (-1, 1)]))
    cig += manguera(CABLE_CIG, 3.6, 10, 12) - gira(cub(5.4, 6.3, 32.8, 2.4, 75.5, 0)) + caja(-272, -252, 54, 74, 130.5, 162, 3)      # cable y enchufe
    t = [frente.tornillo(6, *p, -212.75, 12, -208.2) for p in frente.SENSOR_CIG]
    y, z = LEVA_S
    # plato de la leva, de 1993 a 1999 (dibujo y osciloscopio de MaxxECU): tres aspas de 30 grados y una de 60; el sensor está a 160 y el modelo se dibuja con el cigüeñal en 40
    perfil = disco(0, 0, 28.6, 128) + mf.CrossSection.batch_boolean([mf.CrossSection([[(r * math.cos(a), r * math.sin(a)) for r, k in ((36, 1), (20, -1)) for a in np.radians(np.linspace(c - k * w, c + k * w, 13))]]) for c, w in ((160 - (g - 40) / 2, w) for g, w in ASPAS_LEVA)], mf.OpType.Add)
    aspa = en_x(perfil.translate((y, z)), -206, -204) - barra(17, -220, -190, y, z) - une([barra(2, -220, -190, y + 21.5 * math.cos(a), z + 21.5 * math.sin(a), 24) for a in np.radians((55, 145, 235, 325))])
    # sensor de leva: dedos a los lados del aspa, lomo, orejas y enchufe con sus tres patillas (forma, por el del cigüeñal; estimado)
    canto = lambda a, b, h, r: mf.Manifold.extrude(mf.CrossSection.square((a - 2 * r, b - 2 * r), True).offset(r, mf.JoinType.Round, quality=24), h)
    lev = canto(11, 16, 26, 2).rotate((-90, 0, 0)).translate((-205, 31, 0)) + mf.Manifold.batch_hull([hacia_x(cil(5.5, 7, n=48), 1).translate((-207, 57, s * 9.5)) for s in (-1, 1)]) - cub(4, 18, 20, -205, 34, 0)
    lev += canto(11, 15, 12, 2.5).rotate((-90, 0, 0)).translate((-205, 55.5, 0)) - canto(7.6, 11.6, 9, 1.5).rotate((-90, 0, 0)).translate((-205, 59.5, 0)) + une([cub(0.8, 7, 1.8, -205, 62, 3.4 * k) for k in (-1, 0, 1)])
    lev = (lev - une([hacia_x(cil(2.7, 20, n=32), 1).translate((-215, 57, s * 9.5)) for s in (-1, 1)]) + mf.Manifold()).rotate((160, 0, 0)).translate((0, y, z))
    # sensor de golpeteo: tuerca de 27 (dueños en 3SI; otro dice 22), cuerpo con reborde y enchufe hueco de una patilla (estimado)
    golpe = cil(27 / math.sqrt(3), 8, 27 / math.sqrt(3), 6).translate((0, 0, 222.05)) ^ torneado([(0, 222.05), (13.7, 222.05), (15.7, 224), (15.7, 228), (13.7, 230.05), (0, 230.05)])
    golpe += torneado([(0, 230), (11.5, 230), (11.5, 232), (10.6, 232.6), (10.6, 242), (8.5, 244.5), (0, 245)])
    golpe += canto(13, 11, 24, 3).rotate((0, 90, 0)).translate((6, 0, 237.5)) - canto(9.6, 7.6, 14, 2).rotate((0, 90, 0)).translate((17, 0, 237.5)) + cub(12, 2.4, 0.8, 21, 0, 237.5) + cub(5, 4, 1.5, 24, 0, 244.6)
    yt, zt = MARIPOSA
    # transistor de potencia en la oreja del soporte de las bobinas
    modulo = cu.montar(caja(218.2, 236, 117, 134, 86, 122) + une([mf.Manifold.cube((5, 14, 2)).translate((235.9, 118.5, 89 + 6 * i)) for i in range(5)]), 1)
    pletina = cu.montar(caja(215.95, 218.15, 114, 137, 82, 126), 1)
    return {"sensor_ciguenal": cig, "sensor_leva": lev, "aspa_leva": aspa, "sensor_golpeteo": golpe, "transistor": modulo, "pletina_transistor": pletina}, t


# ---------- escape ----------

# con los dos turbos cambian de sitio las sondas y algunos cables; lo enciende mejoras_6g72
CON_TURBO, SONDAS_TURBO = False, {}


def tubos_escape():
    tubo, sondas, juntas, t = [], [], [], []
    for l in (1, -1):
        _, (x, y, z) = eje_escape(l)
        z0 = z - 5
        ramal = lambda r: manguera([(x, y, z0 - 8), (x, y, z0 - 60), (x, y, -130), (x + 30, y, -190), (x + 110, y, -210), (x + 200, y, -212), (460, y, -212)], r, 40, 8)
        fl = mf.Manifold.extrude(mf.CrossSection.batch_hull([mf.CrossSection.circle(40, 96), *(mf.CrossSection.circle(13, 48).translate((s * 48, 0)) for s in (-1, 1))]), 10)
        agujeros = une([cil(5.4, 60, n=40).translate((x + s * 48, y, z0 - 40)) for s in (-1, 1)] + [cil(28.5, 60, n=96).translate((x, y, z0 - 30))])
        u = np.array([0, l, 0.0])
        a = np.array([x, y, z0 - 45.0])
        m = fl.translate((x, y, z0 - 11.6)) + ramal(31) + a_lo_largo(cil(12, 37, n=48), a, u) - ramal(28.6) - agujeros - a_lo_largo(cil(9.05, 60, n=48), a, u)
        m -= mf.Manifold.cube((80, 120, 120), True).translate((490, y, -212)) + mf.Manifold.cube((120, 120, 40)).translate((x - 60, y - 60, z0 - 1.6))
        tubo.append(max(m.decompose(), key=lambda k: k.volume()))
        juntas.append(fl.scale((1, 1, 0.14)).translate((x, y, z0 - 1.5)) - agujeros)
        sondas.append(a_lo_largo(torneado([(0, 12), (5, 12), (5, 24), (8.9, 25), (8.9, 37.05), (12, 37.05), (12, 44), (9, 45), (9, 66), (6, 70), (0, 70)]), a, u))
        t += [tuerca(10, 5.1).rotate((180, 0, 0)).translate((x + s * 48, y, z0 - 11.65)) for s in (-1, 1)]
    return {"tubos_escape": une(tubo), "juntas_tubos_escape": une(juntas), "sondas_lambda": une(sondas)}, t


# ---------- aire ----------

def aire():
    y, z = MARIPOSA
    hoja = lambda r: une([barra(r, 240, 352, y, z)] + [hacia_x(torneado([(r - 1, 0), (r + 5, 5), (r + 5, 7), (r - 1, 12)]), 1).translate((k, y, z)) for k in range(272, 330, 14)])
    # tomas del respiradero, a un lado, y de la caja resonadora, debajo (15-9)
    lado = lambda r, a, c: cil(r, c - a, n=48).rotate((-90, 0, 0)).translate((TOMA_AIRE, y + a, z))
    man = hoja(39) + lado(5.2, 37.5, 60) + lado(5.8, 54, 57) + cil(21, 24, n=64).translate((CUELLO_CAJA, y, z - 60)) - hoja(36.7) - barra(36.7, 230, 356, y, z) - lado(3.6, 30, 62) - cil(18.5, 40, n=64).translate((CUELLO_CAJA, y, z - 62))
    abr = une([barra(41, a, a + 10, y, z) - barra(39.02, a - 1, a + 11, y, z) + caja(a + 1, a + 9, y - 8, y + 8, z + 40, z + 50, 2) for a in (243, 339)])
    maf = barra(36.4, 340, 372, y, z) + caja(362, 452, y - 48, y + 48, z - 44, z + 44, 8) - barra(33, 330, 460, y, z)
    panal = barra(32.95, 368, 382, y, z) - une([barra(3.2, 360, 390, y + a, z + b + (k % 2) * 4, 6) for k, a in enumerate(range(-28, 29, 8)) for b in range(-28, 29, 8)])
    maf += caja(385, 435, y - 26, y + 26, z + 44, z + 62, 4) + panal
    # caja del filtro (15-9): cuba baja con la toma ovalada, panel plano y tapa que cae desde el medidor. Medidas, estimadas
    def tapa(e):
        techo = lambda x1, x2, z2: caja(x1, x2, y - 66 + e, y + 66 - e, z - 34, z2 - e, 3)
        pie = caja(452.05 + e, 636 - e, y - 88 + e, y + 88 - e, z - 34, z - 28, 2)
        return mf.Manifold.batch_hull([pie, techo(452.05 + e, 500, z + 54), techo(590, 612 - e, z - 4)])
    labio = lambda z1, z2: caja(452.05, 642, y - 94, y + 94, z1, z2, 1) - caja(456, 632, y - 84, y + 84, z1 - 5, z2 + 5, 1)
    alta = tapa(0) - tapa(3) - caja(456, 632, y - 84, y + 84, z - 40, z - 30, 1) + labio(z - 34, z - 30) - barra(37, 440, 470, y, z)
    alta += une([caja(520, 612, y + d - 2, y + d + 2, z - 30, z + 60, 1) for d in (-44, -22, 0, 22, 44)]) ^ (tapa(-3) - tapa(1))      # nervios de la tapa
    toma = lambda a, k: hacia_x(mf.Manifold.extrude(mf.CrossSection.batch_hull([mf.CrossSection.circle(24 - a, 64).translate((0, d)) for d in (-26, 26)]), 54 + k, 0, 0, (1.18, 1.12)), 1).translate((636 - k / 2 - 4, y, z - 92))
    baja = caja(456, 638, y - 88, y + 88, z - 126, z - 60, 6) - caja(459, 635, y - 85, y + 85, z - 123, z - 50, 4) + labio(z - 64, z - 60)
    baja += une([caja(xn - 2, xn + 2, y + d - 2, y + d + 2, z - 124, z - 63, 1) for xn in range(480, 630, 30) for d in (-88, 88)])
    baja = baja + toma(0, 0) - toma(3, 20)
    cierre = une([caja(xn - 7, xn + 7, *sorted((y + d * 93.9, y + d * 96.5)), z - 70, z - 26, 1) for xn in (500, 590) for d in (-1, 1)])       # los cuatro ganchos
    papel = caja(460, 634, y - 82, y + 82, z - 58, z - 38, 4) - une([mf.Manifold.cube((3, 156, 14)).translate((k, y - 78, z - 51.5)) for k in range(466, 628, 7)]) + caja(452.1, 641.9, y - 93.8, y + 93.8, z - 59.95, z - 57, 1) - caja(466, 628, y - 78, y + 78, z - 70, z - 57.5, 1)
    papel += caja(452.1, 641.9, y - 93.8, y + 93.8, z - 57.1, z - 34.05, 1) - caja(459.9, 634.1, y - 82.1, y + 82.1, z - 70, z - 20, 1)      # su marco de goma
    patas = une([caja(a, a + 25, y + s * 60 - 12.5, y + s * 60 + 12.5, TABLA, z - 126.05, 3) for a in (470, 590) for s in (-1, 1)])
    return {"manguera_aire": man, "abrazaderas_aire": abr, "medidor_aire": maf, "caja_filtro": une([alta, baja, cierre]), "filtro_aire": papel, "patas_filtro": patas}, []


# ---------- agua ----------

# Va delante, del lado del alternador y del múltiple de escape delantero (foto del vano motor); la boca de arriba, en el extremo de la caja de cambios,
# y la de abajo, el tapón y la reserva, en el de las poleas (lámina de mangueras del despiece)
RADIADOR = (-309, 409, 510, -295, 170)                  # x1, x2, y, z1, z2: panal de 718 x 375 x 25,4, de catálogo (Spectra CU1298)
BOCA, BOCA_BAJA, TAPON_R = 280, -250, -170              # x de las dos bocas y del cuello del tapón
# recorrido de las dos mangueras, del motor al radiador
ALTA = [(235.4, 64, 314.6), (236, 86, 318), (241, 108, 318), (258, 140, 309), (284, 190, 284), (302, 260, 246), (304, 330, 205), (292, 400, 162), (281, 440, 149), (280, 482, 148)]
BAJA = [(277, 66, 217.7), (277, 94, 213), (278, 116, 208), (288, 150, 190), (314, 200, 130), (324, 250, 40), (318, 306, -60), (290, 352, -150), (230, 372, -215), (120, 375, -243), (-60, 376, -256), (-190, 378, -264), (-238, 396, -271), (-250, 432, -273), (-250, 482, -273)]


def agua_radiador(holgura=0.1):
    """Hueco de los dos depósitos y de sus bocas."""
    x1, x2, y, z1, z2 = RADIADOR
    h = 3 + holgura
    m = une([caja(x1 - 10 + h, x2 + 10 - h, y - 26 + h, y + 26 - h, a + h, c - h, 7) for a, c in ((z1, z1 + 45), (z2 - 45, z2))])
    return m + une([cil(14 - holgura, 60 - holgura, n=48).rotate((90, 0, 0)).translate((xb, y, z)) for xb, z in ((BOCA_BAJA, z1 + 22), (BOCA, z2 - 22))])


def radiador(nucleo=25.4):
    x1, x2, y, z1, z2 = RADIADOR
    tan = lambda a, b: caja(x1 - 10, x2 + 10, y - 26, y + 26, a, b, 10)
    dep = tan(z1, z1 + 45) + tan(z2 - 45, z2) + caja(x1 - 12, x1 - 0.05, y - 20, y + 20, z1 + 10, z2 - 10, 3) + caja(x2 + 0.05, x2 + 12, y - 20, y + 20, z1 + 10, z2 - 10, 3)
    tubos = une([caja(x, x + 3, y - nucleo / 2, y + nucleo / 2, z1 + 45.05, z2 - 45.05, 1.4) for x in range(x1 + 8, x2, 40)])
    aletas = une([mf.Manifold.cube((x2 - x1 - 1, nucleo - 1, 1)).translate((x1 + 0.5, y - nucleo / 2 + .5, z)) for z in np.arange(z1 + 50, z2 - 47, 16)])
    boca = lambda x, z: cil(17.5, 40, n=64).rotate((90, 0, 0)).translate((x, y - 20, z))
    dep += boca(BOCA, z2 - 22) + boca(BOCA_BAJA, z1 + 22) + caja(x1 + 20, x1 + 60, y - 20, y + 20, TABLA, z1 + 1, 4) + caja(x2 - 60, x2 - 20, y - 20, y + 20, TABLA, z1 + 1, 4)
    # cuello y tapón de presión con sus dos orejas, y la espiga del rebose
    dep += cil(20, 9, n=64).translate((TAPON_R, y, z2 - 1)) + cil(24, 7, n=72).translate((TAPON_R, y, z2 + 7.9)) + une([cil(8, 6, n=32).translate((TAPON_R + s * 23, y, z2 + 8.4)) for s in (-1, 1)]) + barra(3.2, TAPON_R - 32, TAPON_R - 15, y, z2 + 3.6, 24)
    dep -= agua_radiador(0)
    mangas = {}
    for n, p, ri in (("alta", ALTA, 17.6), ("baja", BAJA, 19.6)):
        r = ri + 3.6
        mangas[n] = manguera(p, r, 28, 9) - manguera(p, ri, 28, 9)
    mangas["alta"] -= manguera([(232, 0, 302), (236, 90, 319.8)], 18.5, 32) + dep + agua_radiador(0)
    mangas["baja"] -= manguera([(277, 52, 220), (277, 94, 213)], 20.1, 32) + manguera([(277, 85.5, 214.5), (277, 89.5, 213.8)], 21.4, 32) + dep + agua_radiador(0)
    xv, zv = VENT[0], VENT[2]
    fr = lambda m: m.rotate((90, 0, 0)).translate((xv, y, zv))              # el eje z de la pieza mira al motor
    marco = caja(x1, x2, y - 31, y - 27, z1 + 2, z2 - 2, 6) + fr((cil(178, 45, n=128) - cil(172, 60, n=128).translate((0, 0, -1))).translate((0, 0, 30))) - fr(cil(172, 80, n=128))
    marco += une([fr(mf.Manifold.cube((355, 12, 5), True).rotate((0, 0, a)).translate((0, 0, 73))) for a in (30, 150, 270)]) + fr(cil(38, 30, n=64).translate((0, 0, 70.5)))
    aspas = mf.Manifold.extrude(mf.CrossSection.batch_hull([mf.CrossSection.circle(16, 32).translate((44, 0)), mf.CrossSection.circle(34, 48).translate((130, 0))]), 2.4).rotate((24, 0, 0))      # chupa por el panal y sopla hacia el motor
    vent = cil(42, 24, n=64).translate((0, 0, -12)) + une([aspas.rotate((0, 0, a)) for a in range(0, 360, 60)])
    vent = fr((vent ^ cil(167, 60, n=96).translate((0, 0, -30))).translate((0, 0, 53)))
    return {"radiador": dep, "panal_radiador": tubos + aletas, "manguera_alta": mangas["alta"], "manguera_baja": mangas["baja"], "marco_ventilador": marco - dep - une([manguera(q_, r_, 28, 9) for q_, r_ in ((ALTA, 22), (BAJA, 24))]), "ventilador": vent}, []


# ---------- gasolina, corriente y mando ----------

LLAVE = (-245, -470)                                    # eje de la llave en su tablero


SOL = (ARR[0] + 79.5, ARR[1] + 14.7)                     # paleta del solenoide (y, z)
ENCHUFE_ALT = (ALT[0] + 29.2, ALT[1] - 10.5)              # enchufe de dos patas de la tapa trasera (y, z)


def servicios():
    p = {}
    import ecu_6g72 as nueva                                             # aquí dentro: ella usa las formas de este módulo
    # lo del coche que no es del motor queda detrás, del lado del salpicadero: la batería, junto a la caja de cambios (foto del vano motor)
    x, y = 380, -510                                                           # depósito
    t = caja(x, x + 220, y, y + 180, TABLA, -170, 18)
    p["deposito"] = t - caja(x + 4, x + 216, y + 4, y + 176, TABLA + 4, -174, 14) - cil(40, 40, n=64).translate((x + 150, y + 90, -190)) + cil(22, 14, n=48).translate((x + 45, y + 135, -170))
    p["bomba_gasolina"] = cil(46, 6, n=72).translate((x + 150, y + 90, -169.95)) + cil(19, 118, n=48).translate((x + 150, y + 90, -288)) + cil(30, 14, n=48).translate((x + 150, y + 90, -302)) + cil(5, 22, n=32).translate((x + 132, y + 90, -164)) + cil(5, 22, n=32).translate((x + 168, y + 90, -164))
    bx, by, bz = 60, -555, -118                                              # batería
    p["bateria"] = caja(bx, bx + 230, by, by + 165, TABLA, bz - 12, 6) + caja(bx + 3, bx + 227, by + 3, by + 162, bz - 12.02, bz, 6) + une([cil(9, 3, n=32).translate((bx + 25 + 36 * i, by + 82, bz)) for i in range(6)])
    mas, menos = (bx + 202, by + 137, bz), (bx + 28, by + 137, bz)
    p["bornes_bateria"] = une([cil(9, 16, 8, 40).translate(a) + cil(14, 11, n=40).translate((a[0], a[1], a[2] + 3)) for a in (mas, menos)])
    sol = (ARR[0] + 60.5, ARR[1] + 24.7)
    rojo = manguera([(mas[0], mas[1] + 6, bz + 9), (mas[0], by + 192, bz + 8), (mas[0] - 20, by + 206, -200), (222, -330, -290), (124, -290, -303), (124, 0, -303), (110, 170, -303), (96, 236, -270), (92, 238, -170), (56, 230, -120), (42, sol[0] + 14, sol[1] - 12), (54, sol[0], sol[1]), (70, sol[0], sol[1])], 7, 20, 8)
    rojo += manguera([(124, 140, -303), (104, 250, -303), (30, 322, -302), (-60, 332, -298), (-122 if CON_TURBO else -106, 344, -200), (-130 if CON_TURBO else -116, 352, 0), (-121, ALT[0] + 62, 110), (-121, ALT[0] + 66, ALT[1] + 8), (-121, ALT[0] + 46, ALT[1] + 18.7), (-139, ALT[0] + 46, ALT[1] + 18.7)], 4.5, 16, 8)
    rojo += manguera([(mas[0] + 6, mas[1], bz + 9), (mas[0] + 40, mas[1], bz + 6), (bx + 238, by + 120, bz - 40), (bx + 238, by + 8, -250), (bx + 226, by - 7, TABLA + 12), (bx + 40, by - 7, TABLA + 10), (24, by - 6, TABLA + 9), (0, by - 1, TABLA + 8)], 3, 14, 8)      # alimenta los relés de la computadora
    p["cable_positivo"] = rojo - p["bornes_bateria"] - nueva.reles()[0] - une([m for n, m in arranque()[0].items() if n in ("arranque", "caja_arranque", "bornes_arranque")]) - barra(3.05, -160, -127, ALT[0] + 46, ALT[1] + 18.7, 32) - barra(9.6, -160, -141.4, ALT[0] + 46, ALT[1] + 18.7)
    medio = [(112, -402, -102), (150, -385, -108), (205, -350, -104), (230, -322, -60), (232, -312, -20), (226, -260, 7)] if CON_TURBO else [(menos[0], by + 192, bz + 8), (menos[0], by + 206, -180), (110, -318, -120), (180, -300, -40), (214, -250, -5)]
    p["cable_negativo"] = manguera([(menos[0], menos[1] + 6, bz + 9), *medio, (222, -204, 6), (212, -192, 8.5)], 7, 20, 8) - p["bornes_bateria"]
    # masa: en el coche va a la caja; aquí la caja está en su página y el terminal va al agujero de al lado, en el ala del bloque
    p["cable_negativo"] += manguera([(213, -193, 8.5), (206, -188, 9), (196.2, -180, 9.2)], 4.6, 12, 4) + barra(10, 194.05, 197, -173, 9.2) + hacia_x(cil(8.2, 7, 8.2, 6), 1).translate((196.95, -173, 9.2)) + barra(5, 181, 197, -173, 9.2)
    # computadora y tablero con la llave
    p |= nueva.ecu(-308.0)
    p["tablero"] = caja(LLAVE[0] - 70, LLAVE[0] + 70, LLAVE[1] - 50, LLAVE[1] + 50, TABLA, -230, 6) - cil(14.2, 40, n=64).translate((*LLAVE, -250))
    p["bombin"] = cil(14, 20, n=64).translate((*LLAVE, -249)) - cil(5, 30, n=32).translate((*LLAVE, -240))
    p["llave"] = cil(4.8, 14, n=32).translate((0, 0, -9)) + mf.Manifold.cube((22, 3, 20), True).translate((0, 0, 14)) + cil(17, 3, n=48).rotate((90, 0, 0)).translate((0, 1.5, 34)) - cil(5, 9, n=32).rotate((90, 0, 0)).translate((0, 4, 42))
    p["llave"] = p["llave"].translate((*LLAVE, -230))
    # mazo de cables: de la computadora a cada sensor
    ramal = lambda *a: manguera(a, 3.2, 10, 9)
    ze = nueva.Z0 + 22.5
    com = [(-29, -350, ze), (-29, -341, ze), (-22, -328, TABLA + 26)]
    tronco = [*com, (120, -340, -298), (290, -322, -298), (338, -318, -220), (362, -316, -110), (363, -312, -40), (363, -310, 25), (340, -262, 118), (326, -240, 150), (320, -140, 205), (318, 20, 226), (328, 130, 212), (318, 214, 208), (290, 226, 214)]      # sube por el lado de la caja de cambios
    lev = np.array([-212, LEVA_S[0] + 66 * math.cos(math.radians(160)), LEVA_S[1] + 66 * math.sin(math.radians(160))])
    p["mazo"] = une([
        manguera([*com, (-10, -318, TABLA + 24)], 7, 14, 10),
        manguera([(-67.6, -350, ze), (-67.6, -340, ze), (-54, -328, TABLA + 26), (-22, -328, TABLA + 26)], 5.5, 14, 10),
        ramal((0, -543, TABLA + 8), (16, -543, TABLA + 8), (30, -530, TABLA + 8), (36, -500, TABLA + 8), (36, -390, TABLA + 8), (30, -350, TABLA + 14), (-10, -318, TABLA + 24)),      # de los relés al mazo
        ramal((60, 28, 234), (-60, 28, 236), (-140, 24, 250), (-195, 8, 254), (-256, 8, 250), (-268, 32, 228), (-264, 60, 196), (-262, 64, 160)),      # sensor del cigüeñal, por el valle
        ramal(*com, (-60, -322, -300), (-120, -340, -304), (-180, -384, -290), (-270, -384, -262), (-312, -374, -160), (-310, -350, 0), (-260, -340, 260), tuple(lev - (3, 0, 0))),
        ramal(*tronco, (264, 262, 206), (250, 286, 198), (227, 276, 194), (227, 268, 196)),
        ramal(*com, (10, -300, -287), (30, -200, -304), (0, 0, -304), (0, 250, -304), (10, 330, -280), *([(40, 334, -240), (58, 334, -180), (66, 324, -138), SONDAS_TURBO[1]] if CON_TURBO else [(8, 338, -200), (4, 366, -80), (4, 370, 0), (4, 354, -2)])),
        ramal(*com, *([(0, -312, -270), (12, -300, -200), (22, -282, -138), SONDAS_TURBO[-1]] if CON_TURBO else [(-6, -328, -230), (2, -332, -120), (2, -320, -35), (2, -304, -35)])),
        ramal(*tronco[:5], *([(350, -319, -200), (340, -318, -222)] if CON_TURBO else [(390, -322, -290), (424, -308, -220), (426, -300, -100), (424, -200, 100), (420, -180, 431), (410, -224, 451.5)])),      # medidor de aire; con turbo no va: la ECU mide la presión
        ramal(*tronco, (262, 215, 215), (250, 150, 235), (244, 100, 262), (228, 70, 285), (204, 48, 285), (194, 44, 250), (170, 28, 234), (60, 28, 234), (26, 0, 238)),
        ramal((252.4, 84, 352.5), (272, 90, 352), (292, 116, 346), (300, 152, 300), (284, 192, 238), (262, 215, 215)),      # enchufe de los inyectores
        *([ramal((271.4, -283, 347.5), (271.4, -268, 343), (276, -253, 332), (281, -256, 312), (283, -276, 270), (302, -312, 236), (322, -338, 190), (346, -340, 80), (362, -318, -20), (363, -312, -40)),      # mariposa electrónica
           ramal((-180, -384, -290), (-262, -392, -304), (-322, -408, -300), (-344, -430, -230), (-352, -450, -110), (-358, -470, -62), (-362, -480, -64), (-362, -480, -77))] if DBW else [      # y su pedal
        ramal((237, -199.5, 397.5), (248, -196, 400), (262, -160, 406), (276, -90, 402), (286, 20, 386), (292, 90, 360), (292, 116, 346)),      # sensor de la mariposa
        ramal((279, -264, 300.5), (279, -264, 285), (281, -246, 275), (283, -214, 270), (284, -182, 300), (284, -174, 360), (278, -140, 398), (276, -90, 402))]),      # motor de ralentí
        ramal((-199, -347, 386), (-204, -354, 384), (-222, -352, 366), (-243, -335, 330), (-256, -329, 296), (-260, -338, 258)),      # motor de admisión variable
        ramal((-224, -333, 377), (-228, -340, 372), (-240, -340, 348), (-243, -335, 330)),                                         # y su sensor de posición
        ramal((219, 270.4, 163), (224, 275, 162), (238, 282, 168), (250, 286, 185), (250, 286, 198)),                                  # enchufe de la bobina
        ramal((0, 0, -304), (50, 60, -304), (84, 150, -302), (84, 232, -262), (84, 250, -160), (72, SOL[0] + 36, SOL[1] - 34), (65, SOL[0] + 26, SOL[1]), (64.5, SOL[0] + 4.1, SOL[1])),      # solenoide del arranque
        ramal((10, 330, -280), (-50, 322, -298), (-126 if CON_TURBO else -92, 330, -200), (-136 if CON_TURBO else -104, 334, 0), (-124, 332, 100), (-134, *ENCHUFE_ALT), (-144, *ENCHUFE_ALT)),      # alternador: luz de carga y sensado
        ramal((0, 250, -304), (2, 290, -302), (2, 318, -292), (0, 345, -291), (0, 396, -291), (0, 405, -276), (0, 405, -220), (8, 404, -130), (40, 402, -72), (50, 411, -62)),      # motor del ventilador
        ramal((290, -322, -298), (360, -326, -299), (520, -326, -299), (533, -326, -280), (533, -326, -190), (533, -332, -152), (533, -350, -146), (533, -420, -146), (534, -446, -150), (535, -448, -160)),      # bomba de gasolina
        ramal((-241, 295, -5), (-240, 303, -4), (-222, 316, 2), (-170, 328, 14), (-124, 335, 30), (-111, 334, 44)),      # embrague del compresor
        ramal((-231, 128, 84), (-231, 128, 98), (-244, 122, 122), (-256, 110, 156), (-264, 82, 186), (-264, 60, 196)),      # interruptor de presión de aceite
        ramal((-67.6, -340, ze), (-120, -340, -304), (-180, -384, -290), (-230, -396, -300), (-245, -415, -302), (-245, -430, -302))])                    # llave
    otros = alternador()[0]["compresor_aire"] + frente.filtro()[0]["sonda_aceite"][0] + une([m for n, (m, _) in mariposa()[0].items() if n in ("sensor_mariposa", "motor_ralenti")] + [m for a in (sensores()[0], tubos_escape()[0], aire()[0]) for n, m in a.items() if n in ("sensor_ciguenal", "sensor_leva", "sensor_golpeteo", "transistor", "sondas_lambda", "medidor_aire")])
    p["mazo"] -= pleno()[0]["motor_admision"][0] + arranque()[0]["arranque"] + arranque()[0]["bornes_arranque"] + radiador()[0]["marco_ventilador"] + une([p[n] for n in ("tablero", "bomba_gasolina")]) + otros + une([p[n] for n in ("conector_computadora", "conector_ecu_c", "caja_reles", "toma_vacio", "bateria", "cable_positivo")])
    p["mazo"] = max(p["mazo"].decompose(), key=lambda m: m.volume())        # sin las virutas de los recortes
    return p, []


# ---------- líneas de gasolina ----------

FILTRO = (330.0, -380.0)


def recorridos_gasolina():
    """Línea central de cada tramo, del depósito al riel y del regulador al depósito. Las piezas son las de 13F-8; el recorrido es del banco."""
    x, y = FILTRO
    xr, yr = REGULADOR
    c = {"bomba": [(512, -420, -157), (512, -420, -118), (500, -418, -92), (474, -414, -86), (452, -411, -86)],
         "ida": [(462, -412, -86), (420, -405, -86), (392, -398, -100), (376, -392, -140), (364, -386, -168), (x + 11, y, -171.45)],
         "salida": [(x, y + 11, -62.65), (x, y + 34, -62.65), (x + 4, -334, -48), (x + 8, -326, -20)],
         "alta": [(x + 6, -329, -32), (x + 12, -324, 20), (358, -300, 120), (356, -160, 212), (338, 0, 280), (316, 72, 352), (285, 58, 390), (258, 54, 399), (230, 55, 392), (206, 57, 378), (182, 56.4, 369.5)],
         "vuelta": [(xr + 6.5, yr - 11.3, 338), (xr + 13, yr - 22.5, 338), (214, -78, 342), (238, -84, 352), (270, -80, 356), (326, -50, 340), (366, -80, 270), (382, -210, 190), (376, -326, 90), (372, -340, 20), (372, -343, -6)],
         "retorno": [(372, -342, 6), (372, -346, -40), (384, -362, -78), (420, -378, -86), (462, -388, -86)],
         "al_deposito": [(452, -386, -86), (500, -396, -80), (530, -410, -84), (546, -418, -104), (548, -420, -157)]}
    c["vacio"] = [(xr, yr, 401), (xr, yr, 412), (190, -52, 427), (190, -90, 428), (190, -130, 416), (190, -165, 392), (190, -190, 373), (180, -198, 370), (166, -198, 370)]
    return c


def gasolina():
    """Filtro parado con sus tornillos huecos, mangueras con sus casquillos y abrazaderas, y tubos de metal."""
    x, y = FILTRO
    c = recorridos_gasolina()
    f = torneado([(0, -152), (24, -152), (31, -145), (31, -132), (32.5, -130), (32.5, -125), (31, -123), (31, -96), (27, -86), (14, -82), (0, -82)], 96)
    hexa = lambda r, h: mf.Manifold.extrude(mf.CrossSection.circle(r, 6), h)
    f += hexa(13, 11).translate((0, 0, -163)) + hexa(13, 11).translate((0, 0, -82.1))
    # tornillos huecos arriba y abajo, cada uno con dos juntas de cobre alrededor del ojal
    for a, cab, juntas in ((-73, -54, (-71.1, -55.4)), (-181, -186, (-164.4, -179.9))):
        f += cil(6, 20, n=40).translate((0, 0, a)) + hexa(10.5, 7).translate((0, 0, cab)) + une([cil(9, 1.4, n=48).translate((0, 0, k)) for k in juntas])
    f = f.translate((x, y, 0))
    ojal = une([cil(12, 14, n=48).translate((x, y, z)) - cil(6.05, 30, n=40).translate((x, y, z - 8)) for z in (-69.65, -178.45)])
    cincha = cil(33.6, 16, n=96).translate((0, 0, -121)) - cil(31.05, 40, n=96).translate((0, 0, -140)) + caja(-12, 12, 33, 37, TABLA, -101, 1.5) + caja(-22, 22, 33, 62, TABLA, TABLA + 4, 4)
    cincha = cincha.mirror((0, 1, 0))
    cincha -= cil(4.2, 20, n=32).translate((0, -50, TABLA - 5))
    # tubos rígidos: ojales, tuercas abocardadas y el reborde que sujeta cada manguera
    rigido = ojal + manguera(c["ida"], 4, 20) + manguera(c["salida"], 4, 20) + manguera(c["retorno"], 4, 20)
    def en(n, i, k, m):
        """Pone una pieza de eje z en el tramo i del recorrido n, a la fracción k y mirando al punto siguiente."""
        a, b = np.array(c[n][i], float), np.array(c[n][i + 1], float)
        d = (b - a) / np.linalg.norm(b - a)
        ang = (0, math.degrees(math.acos(max(-1, min(1, d[2])))), math.degrees(math.atan2(d[1], d[0])))
        return m.rotate(ang).translate(tuple(a + (b - a) * k))
    rigido += en("ida", 1, 0.1, hexa(8, 16)) + en("ida", 1, 0.1, hexa(9.5, 9).translate((0, 0, 16)))
    # manguera de alta con sus dos casquillos prensados; las otras tres van con abrazaderas
    casquillo = lambda: torneado([(6.02, 0), (8.4, 0), (8.4, 6), (7.8, 7), (8.4, 8), (8.4, 14), (7.8, 15), (8.4, 16), (8.4, 22), (6.02, 22)], 48)
    aprieta = lambda r: torneado([(r + 0.02, -4), (r + 1, -4), (r + 1, 4), (r + 0.02, 4)], 48) + mf.Manifold.cube((7, 5, 6), True).translate((r + 3.4, 0, 0)) + cil(1.8, 14, n=24).rotate((90, 0, 0)).translate((r + 4, 7, 0)) - cil(r + 0.02, 20, n=48).translate((0, 0, -10))
    alta, bomba, vuelta, fin = manguera(c["alta"], 6, 24), manguera(c["bomba"], 6.5, 24), manguera(c["vuelta"][1:], 6.5, 24), manguera(c["al_deposito"], 6.5, 24)
    # las puntas son rectas para que casquillos y abrazaderas asienten
    abraza = en("alta", 0, 0.12, casquillo()) + en("alta", 7, 0.2, casquillo())
    abraza += en("bomba", 0, 0.45, aprieta(6.5)) + en("bomba", 3, 0.5, aprieta(6.5)) + en("vuelta", 1, 0.45, aprieta(6.5).rotate((0, 0, 180))) + en("vuelta", 8, 0.4, aprieta(6.5)) + en("al_deposito", 0, 0.18, aprieta(6.5)) + en("al_deposito", 3, 0.6, aprieta(6.5))
    tubo_riel = manguera([(ENTRADA[0][0] + 2, *ENTRADA[0][1:])] + ENTRADA[1:], 5.05, 24)
    boquillas = cil(5.05, 40, n=40).translate((512, -420, -180)) + cil(5.05, 40, n=40).translate((548, -420, -180))
    xr, yr = REGULADOR
    pico = manguera([(xr, yr, 338), (xr + 13, yr - 22.6, 338)], 4.05, 24) + mf.Manifold.sphere(4.65, 24).translate((xr + 11.5, yr - 19.9, 338))
    vacio = manguera(c["vacio"][1:-1], 4.4, 20) - cil(3.15, 17, n=32).translate((xr, yr, 399)) - barra(3.05, 150, 180, *TOMA_VACIO, 32)
    p = {"filtro_gasolina": f, "soporte_filtro_gasolina": cincha.translate((x, y, 0)), "tuberias_gasolina": rigido - f, "lineas_gasolina": alta + bomba - rigido - tubo_riel - boquillas,
         "retorno_gasolina": vuelta + fin - rigido - boquillas - pico, "abrazaderas_gasolina": abraza, "manguera_vacio": vacio}
    p["abrazaderas_gasolina"] -= p["lineas_gasolina"] + p["retorno_gasolina"] + p["tuberias_gasolina"]
    return p, []


def flujo_gasolina():
    """Camino de la gasolina para la animación: del depósito al riel, por los inyectores, y lo que sobra de vuelta."""
    c = {n: [tuple(p) for p in curva(q, 6)] for n, q in recorridos_gasolina().items()}
    x, y = FILTRO
    y0, z = RIEL
    xs = {l: [en_motor(l, l * k, 0, 0)[0] for k in CILINDROS] for l in (1, -1)}
    ida = [(530, -420, -290)] + c["bomba"] + c["ida"][6:] + [(x, y, -171), (x, y, -63)] + c["salida"] + c["alta"][3:-1] + ENTRADA[::-1]
    ida += [(-163, y0, z), (-188, 38, 361), (-197, 8, 350), (-192, -26, 361), (-166, -y0, z), (REGULADOR[0], REGULADOR[1], z), (*REGULADOR, 338)] + c["vuelta"] + c["retorno"][3:] + c["al_deposito"][4:] + [(548, -420, -290)]
    lineas = [ida]
    for l in (1, -1):
        for k in xs[l]:
            a, u = eje_inyector(l, k)
            lineas.append([(k, l * y0, z), tuple(a), tuple(a - 45 * u)])
    return [[[round(float(t), 1) for t in q] for q in m] for m in lineas]


# ---------- banco ----------

def banco():
    from soportes_6g72 import soportes      # aquí dentro: ese archivo usa las piezas básicas de este
    p, t = soportes()
    return {**p, "tablero_banco": caja(-450, 660, -575, 590, TABLA - 18, TABLA, 20)}, t


def lineas():
    """Aire acondicionado y dirección hasta donde el coche los recoge. Aspiración gruesa y tubo de descarga en codo, de dos fotos; el resto del recorrido, estimado."""
    y, z, _ = COMPRESOR
    y2, z2, _ = DIRECCION
    def casquillo(a, c, r):
        a, c = np.array(a, float), np.array(c, float)
        u = (c - a) / np.linalg.norm(c - a)
        v = np.cross(u, (0.0, 0.0, 1.0) if abs(u[2]) < 0.9 else (1.0, 0.0, 0.0))
        v /= np.linalg.norm(v)
        largo = np.linalg.norm(c - a)
        return (cil(r, largo, n=48) + une([cil(r + 0.9, 3, n=48).translate((0, 0, h * largo)) for h in (0.25, 0.6)])).transform(np.c_[v, np.cross(u, v), u, a])
    tuerca_tubo = lambda a, u, r=11: a_lo_largo(mf.Manifold.extrude(mf.CrossSection.circle(r, 6), 14) + cil(r * 0.72, 22, n=48).translate((0, 0, 14)), np.array(a, float), np.array(u, float))
    # descarga: codo de aluminio pegado al compresor y tuerca hacia el condensador
    descarga = [(-112, y - 13, z + 50), (-112, y - 13, z + 70), (-104, y - 13, z + 80), (-88, y - 11, z + 82), (-74, y - 5, z + 72), (-70, y + 6, z + 44), (-70, y + 26, z + 16), (-70, y + 60, z + 6), (-70, y + 100, z + 6)]
    # aspiración: tramo de metal, goma por delante del alternador y metal otra vez hacia el habitáculo
    baja = [(-112, y + 19, z + 50), (-112, y + 19, z + 70), (-108, y + 26, z + 88), (-98, y + 48, z + 104), (-94, y + 72, z + 116)]
    goma = [(-94, y + 66, z + 113), (-92, y + 100, z + 134), (-98, y + 134, z + 170), (-118, y + 148, z + 212), (-160, y + 152, z + 246), (-226, y + 150, z + 268), (-300, y + 142, z + 284), (-344, y + 130, z + 298)]
    fuera = [(-336, y + 132, z + 295), (-372, y + 120, z + 306), (-404, y + 92, z + 312), (-420, y + 50, z + 314)]
    casquillos = casquillo(goma[0], (-92.6, y + 90, z + 127), 13.4) + casquillo((-314, y + 139, z + 288), goma[-1], 13.4)
    aire = manguera(baja, 8.4, 32, 4) + manguera(fuera, 8.4, 32, 5) + manguera(descarga, 6.4, 32, 4) + tuerca_tubo((-70, y + 86, z + 6), (0, 1, 0)) + casquillos
    aire += une([cil(12.5, 5, n=48).translate((-112, y + d, z + 61.1)) for d in (-13, 19)])
    # toma de carga con su tapón, en el tubo de fuera
    aire += cil(5, 24, n=40).translate((-404, y + 92, z + 312)) + cil(7.5, 12, n=48).translate((-404, y + 92, z + 336))
    manga = manguera(goma, 11.5, 36, 6) - aire
    # dirección: retorno de goma desde la toma de arriba, y presión con goma entre dos tubos de metal
    retorno = manguera([(-216, y2 + 12, z2 + 49), (-216, y2 + 10, z2 + 62), (-215, y2 - 6, z2 + 80), (-216, y2 - 34, z2 + 104), (-222, y2 - 66, z2 + 134), (-238, y2 - 84, z2 + 172), (-250, y2 - 86, z2 + 206)], 10.8, 36, 5) - cil(8.05, 60, n=48).translate((-216, y2 + 12, z2 + 10))
    sube = [(-150, y2 - 14, z2 + 36), (-139, y2 - 15, z2 + 35), (-132, y2 - 22, z2 + 28), (-130, y2 - 34, z2 + 8), (-130, y2 - 44, z2 - 18)]
    flexible = [sube[-1], (-130, y2 - 50, z2 - 60), (-124, y2 - 48, z2 - 104), (-112, y2 - 40, z2 - 134)]
    cola = [flexible[-1], (-100, y2 - 32, z2 - 152), (-80, y2 - 24, z2 - 160), (-52, y2 - 22, z2 - 162)]
    if CON_TURBO:      # el turbo de atrás ocupa ese sitio: baja recto
        cola = [flexible[-1], (-110, y2 - 38, z2 - 152), (-112, y2 - 37, z2 - 175), (-112, y2 - 37, z2 - 200)]
    remate = cil(9, 16, 9, 6).translate((-112, y2 - 37, z2 - 200)) if CON_TURBO else en_x(disco(y2 - 22, z2 - 162, 9, 6), -56, -40)
    metal = manguera(sube, 5, 32, 3) + manguera(cola, 5, 32, 3) + en_x(disco(y2 - 14, z2 + 36, 9.5, 6), -149.95, -141) + remate
    metal += casquillo(sube[-1], (-130, y2 - 47, z2 - 40), 9.6) + casquillo((-118, y2 - 44, z2 - 120), flexible[-1], 9.6)
    presion = manguera(flexible, 8, 32, 5) - metal
    # la bomba y el compresor se quedan con su sitio: los tubos entran en sus tomas sin pisarlos
    a, _ = alternador()
    d, _ = direccion()
    return {"manguera_compresor": manga, "tubos_compresor": aire - a["compresor_aire"], "mangueras_direccion": retorno + presion - d["bomba_direccion"], "tubos_direccion": metal - d["bomba_direccion"]}, []


def en(p, q, m):
    """Pone una pieza de eje z en p, mirando a q."""
    return dirige(m, p, np.subtract(q, p))


def aprieta(r):
    return torneado([(r + 0.02, -4), (r + 1, -4), (r + 1, 4), (r + 0.02, 4)], 48) + mf.Manifold.cube((6, 5, 6), True).translate((r + 3, 0, 0))


def flexible(pts, r, hueco, funda=()):
    """Manguera de puntas planas con su funda contra el roce, que también es goma."""
    m = manguera(pts, r, 32) + (manguera(funda, r + 2.2, 32) if funda else mf.Manifold()) - manguera(pts, hueco, 32)
    return m - une([en(a, 2 * np.array(a) - b, cil(r + 3, r + 2)) for a, b in ((pts[0], pts[1]), (pts[-1], pts[-2]))])


def mangueras_mariposa():
    """Las dos de agua entre la caja de ralentí y la del termostato, con abrazaderas de resorte, y las dos cortas de vacío (13A-288)."""
    yt, zt = MARIPOSA

    def entre(a, c, medio, r, dentro, borde, mete=15, recto=6):
        """De la espiga `a` a la `c`, dadas por base y punta; cada punta de goma entra `mete`."""
        (a0, a1), (c0, c1) = [(np.array(p, float), np.array(q, float)) for p, q in (a, c)]
        u, v = [(q - p) / np.linalg.norm(q - p) for p, q in ((a0, a1), (c0, c1))]
        pts = [tuple(q) for q in (a1 - u * mete, a1 - u * 6, a1 + u * recto, *medio, c1 + v * recto, c1 - v * 6, c1 - v * mete)]
        m = flexible(pts, r, dentro) - dirige(cil(borde, mete + 1), a1 - u * (mete + 0.5), u) - dirige(cil(borde, mete + 1), c1 - v * (mete + 0.5), v)
        return m, [dirige(aprieta(r), a1 - u * 10, u), dirige(aprieta(r), c1 - v * 10, v)]
    m1, a1 = entre(AGUA_MARIPOSA[0], AGUA_TERMOSTATO[0], [(221, -168, 290), (222, -140, 285), (219, -105, 284), (216, -78, 282)], 8, 4, 5.7)
    m2, a2 = entre(AGUA_MARIPOSA[1], AGUA_TERMOSTATO[1], [(251, -176, 288), (251, -146, 284)], 8, 4, 5.7)
    q = [((192, yt - 12 + k, zt + 49.7), (174.5, yt - 12 + k, zt + 49.7)) for k in (0, 18)]
    m3, _ = entre(*q, [(167, yt - 10, zt + 58), (166, yt - 3, zt + 65), (167, yt + 4, zt + 58)], 5, 2.4, 3.8, 9, 1)
    m4, _ = entre(((190.8, yt - 36, zt + 24.7), (190.8, yt - 61, zt + 24.7)), TOMA_CUERPO, [(184, -334, 422), (164, -338, 417), (143, -335, 408)], 5, 2.4, 3.8, 11)
    return {"mangueras_mariposa": m1 + m2 + m3 + m4, "abrazaderas_mariposa": une(a1 + a2)}, []


def ventilacion():
    """Válvula PCV y su manguera al múltiple, manguera cruzada entre tapas, respiradero a la manguera de aire y caja resonadora.

    Forma: manual 11-21, 15-9 y 17-56, y fotos. Hexágono de 14 mm y mangueras de 8 y 10 mm por dentro: stealth316.com/2-krankvents.htm. El resto sale de proporciones de las fotos.
    """
    def punto(l, x, y, z):
        t = np.array(cu.matriz(l), float)
        return t[:, :3] @ (x, y, z + cu.CULATA + cu.JUNTA) + t[:, 3]

    xo, yo, zo = OREJA_TAPA
    cx, cy, cz = CRUCE
    # válvula: rosca, hexágono de 14, cuello y espiga; dentro, el émbolo cónico con sus dos resortes
    v = torneado([(0, -9)] + [q for k in range(7) for q in ((4.35, -8.8 + 1.25 * k), (3.75, -8.2 + 1.25 * k))] + [(4.35, 0), (7.6, 0.05), (7.6, 1), (0, 1)], 48)
    v += mf.Manifold.extrude(mf.CrossSection.circle(14 / math.sqrt(3), 6), 24).translate((0, 0, 0.9)) ^ torneado([(0, 0), (7.4, 0), (8.2, 2), (8.2, 22), (6, 26), (0, 26)], 64)
    v += torneado([(0, 24), (3.9, 24), (3.9, 36), (4.6, 37), (4.6, 39), (3.4, 41.5), (0, 41.5)], 48)
    v -= torneado([(0, -10), (2.6, -10), (2.6, 2), (5, 3), (5, 21.5), (2.6, 23), (2.6, 43), (0, 43)], 40)
    muelle = lambda r, a, c, n, h: manguera([(r * math.cos(t), r * math.sin(t), a + (c - a) * t / (2 * math.pi * n)) for t in np.linspace(0, 2 * math.pi * n, 12 * n + 1)], h, 8, 1)
    emb = torneado([(0, 3.3), (4.4, 3.3), (4.4, 5), (2.4, 5.2), (2.4, 14), (1.3, 24), (0, 24.6)], 32) + muelle(3.7, 5.3, 21, 5, 0.4) + muelle(2.05, 22.5, 31, 4, 0.35)
    base = punto(1, xo, yo, zo)
    pcv = [punto(1, xo, yo - a, zo) for a in (27, 40, 50)]
    xt, zt, ang = TOMA_PCV
    sale = lambda k: (xt, k * math.cos(math.radians(ang)), zt + k * math.sin(math.radians(ang)))
    pcv += [(172, 81, 385), (155, 69, 386), (142, 65, 372), (138, 64, 354), (140, 58, 336), (149, 43, 324), (157, 31, 315), sale(30), sale(13)]
    ca, cc = [punto(1, cx, cy - a, cz) for a in (3, 18, 30)], [punto(-1, xo, yo - a, zo) for a in (30, 18, 3)]
    cruz = ca + [(-206, 40, 376), (-203, 0, 379), (-196, -38, 379)] + cc
    yt, zm = MARIPOSA
    res = [punto(-1, -196 - a, *RESPIRO) for a in (3, 24)]
    xi, yi, zi = res[0]
    res += [(250, yi - 2, zi + 4), (282, yi - 14, 376), (308, yi - 34, 390), (TOMA_AIRE, yt + 74, zm), (TOMA_AIRE, yt + 64, zm), (TOMA_AIRE, yt + 54, zm)]
    m1 = flexible(pcv, 7, 4, pcv[6:10]) - en(base, pcv[0], torneado([(0, 20), (4.65, 20), (4.65, 42), (0, 42)], 48)) - en(sale(0), sale(9), cil(4.75, 32.5, n=48))
    m3 = flexible(cruz, 8, 5, cruz[2:7])
    m2 = flexible(res, 8, 5)
    grueso = cil(5.85, 20.5, n=48)                                         # hueco que abre la espiga en la manguera
    m3 -= en(punto(1, *CRUCE), ca[1], grueso) + en(punto(-1, *OREJA_TAPA), cc[1], grueso)
    lado = lambda m, dy: m.rotate((-90, 0, 0)).translate((TOMA_AIRE, yt + dy, zm))
    m2 -= en(punto(-1, -196, *RESPIRO), res[1], grueso) + lado(cil(5.85, 40, n=48), 20.05)
    abraza = en(pcv[0], pcv[1], aprieta(7).translate((0, 0, 4))) + en(sale(21), sale(30), aprieta(7)) + en(ca[0], ca[1], aprieta(8).translate((0, 0, 6))) + en(cc[2], cc[1], aprieta(8).rotate((0, 0, 180)).translate((0, 0, 6)))
    abraza += en(res[0], res[1], aprieta(8).rotate((0, 0, 180)).translate((0, 0, 6))) + lado(aprieta(8), 60)
    # las lengüetas de esas dos van hacia arriba: abajo están las tapas de leva
    # caja resonadora: dos mitades con nervios, cuello y abrazadera
    x1, x2, y1, y2, z1, z2 = 297, 397, yt - 62, yt + 58, 281.5, 337.5
    caj = caja(x1, x2, y1, y2, z1, z2, 14) + caja(x1 - 3, x2 + 3, y1 - 3, y2 + 3, 307.5, 311.5, 16) + une([caja(x1 + a, x1 + a + 6, y1 - 2, y2 + 2, z1 - 2, z2 + 2, 2.9) for a in (18, 38, 58, 76)])
    caj -= caja(x1 + 2.5, x2 - 2.5, y1 + 2.5, y2 - 2.5, z1 + 2.5, z2 - 2.5, 11.5)
    cuello = lambda r, a, c: cil(r, c - a, n=64).translate((CUELLO_CAJA, yt, z2 + a))
    caj += cuello(23.6, -1, 15) - cuello(21.05, -0.5, 40)
    caj -= cuello(18.5, -10, 10) + cuello(21.05, -0.5, 40)
    abraza += aprieta(23.6).rotate((0, 0, 90)).translate((CUELLO_CAJA, yt, z2 + 9))
    abraza -= m1 + m2 + m3 + caj
    return {"valvula_pcv": en(base, pcv[0], v), "embolo_pcv": en(base, pcv[0], emb), "manguera_pcv": m1, "manguera_cruzada": m3, "manguera_respiradero": m2, "resonador": caj, "abrazaderas_respiradero": abraza}, []


GRUPOS = {"lineas": lineas, "alternador": alternador, "soporte_delantero": soporte_delantero, "direccion": direccion, "arranque": arranque, "sensores": sensores, "tubos_escape": tubos_escape, "aire": aire, "radiador": radiador, "servicios": servicios, "gasolina": gasolina, "ventilacion": ventilacion, "mangueras_mariposa": mangueras_mariposa, "banco": banco}


def piezas(*solo):
    p, t = {}, []
    for n in solo or GRUPOS:
        a, b = GRUPOS[n]()
        p.update(a)
        t += b
    if "abrazaderas_aire" in p and "abrazaderas_respiradero" in p:            # una sola pieza: 3D Builds admite 512 archivos
        p["abrazaderas_aire"] += p.pop("abrazaderas_respiradero")
    if "abrazaderas_aire" in p and "abrazaderas_mariposa" in p:
        p["abrazaderas_aire"] += p.pop("abrazaderas_mariposa")
    if t:
        p["tornillos_banco"] = une(t)
    for n, m in p.items():
        assert m.status() == mf.Error.NoError and m.volume() > 0, n
    return p


if __name__ == "__main__":
    for n, m in piezas().items():
        print(n, m.num_tri(), len(m.decompose()), "cuerpos")
