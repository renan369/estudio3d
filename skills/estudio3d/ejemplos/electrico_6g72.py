"""Lo que le falta al 6G72 para poder arrancar, montado en un banco para aprender: arranque, carga, sensores, aire, agua, gasolina, corriente y apoyos.

Todo es orientativo: las posiciones y medidas de estas piezas son estimadas, no del manual."""
import math

import manifold3d as mf
import numpy as np

import frente_6g72 as frente
import poleas_6g72 as q
from culata_6g72 import a_lo_largo, cil
from exterior_6g72 import MARIPOSA, eje_escape, manguera, tor, torneado, tuerca, une
from motor_6g72_fundido import hacia_x
from tren_6g72 import barra

TABLA = -318.0                                       # cara de arriba del tablero
ALT, R_ALT, R_CIG = (342.0, 129.0), 29.5, 75.2       # eje del alternador y radios donde corre la correa
# y, z, radio: de la foto del motor de frente, a escala con una polea de 153,4; el alternador y el rodillo, de la lámina de tensado del DOHC con aire
COMPRESOR, TENSORA, LOCA = (235.0, -5.0, 57.0), (131.0, -55.0, 30.0), (120.0, 112.0, 35.0)
DIRECCION = (-265.0, 102.0, 51.0)
TENSORA_DIR, R_CIG_DIR = (-167.0, -12.0, 26.0), 56.0
G_ARR = 246.0                                        # el arranque va abajo a la izquierda, a esta vuelta desde arriba
ARR = (151.6 * math.sin(math.radians(G_ARR)), 151.6 * math.cos(math.radians(G_ARR)))
OREJAS = [(ARR[0] + k * 40.7, ARR[1] - k * 40.7) for k in (-1, 1)]   # tornillos de la brida, a 115 uno de otro (catálogo) y girados para librar el bloque
FASE_PINON = 17.6                                    # el diente entra en el hueco de la corona, medido contra su malla
VIAJE_PINON = 11.0
APOYOS_M = [(1, -34, [(-48, 22, 122), (-20, 37, 120)]), (1, 94, [(76, 20, 123), (112, 38, 122)]), (-1, -17, [(-50, 20, 124), (16, 20, 125)])]
VENT = (50.0, -392.0, -60.0)                         # centro del ventilador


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
    return barra(r, x1, x2, y, z) - barra(r - 4, x1 - 1, x1 + 7, y, z) - barra(r - 4, x2 - 7, x2 + 1, y, z) + barra(14, x1 + 2, x2 - 2, y, z, 64) - barra(5.05, x1 - 5, x2 + 5, y, z, 40)


def cinta(ruedas, x1, x2, g=3.6):
    """Correa cerrada por [(y, z, radio, sentido)]; sentido -1, la que toca por el lomo."""
    ruedas = [(y, z, r + (g + 0.1) / 2, s) for y, z, r, s in ruedas]
    giros = []
    for (y0, z0, r0, s0), (y1, z1, r1, s1) in zip(ruedas, ruedas[1:] + ruedas[:1]):
        # normal hacia fuera del tramo recto que toca las dos ruedas
        giros.append(math.atan2(z1 - z0, y1 - y0) - math.pi / 2 + math.asin((s0 * r0 - s1 * r1) / math.hypot(y1 - y0, z1 - z0)))
    p = []
    for k, (y, z, r, s) in enumerate(ruedas):
        a, d = giros[k - 1], giros[k] - giros[k - 1]
        d = d % (2 * math.pi) if s > 0 else -(-d % (2 * math.pi))
        p += [(y + s * r * math.cos(a + d * t), z + s * r * math.sin(a + d * t)) for t in np.linspace(0, 1, 40)]
    c = mf.CrossSection([p])
    assert c.area() > 0
    return en_x(c.offset(g / 2, mf.JoinType.Round, quality=64) - c.offset(-g / 2, mf.JoinType.Round, quality=64), x1, x2)


def largo_perno(x, z, y1, y2, s=1):
    """Tornillo M8 a lo largo de y, con la cabeza en y2."""
    return cil(3.95, y2 - y1, n=32).rotate((-90 * s, 0, 0)).translate((x, s * y1, z)) + mf.Manifold.extrude(mf.CrossSection.circle(7.4, 6), 7).rotate((-90 * s, 0, 0)).translate((x, s * y2, z))


def alternador():
    """Alternador, compresor del aire, tensor y rodillo con su correa, como en 11E-29 y en la foto del motor de frente. Formas y soportes, estimados."""
    y, z = ALT
    c = barra(61, -250, -110, y, z) + barra(65, -232, -135, y, z) - barra(52, -246, -114, y, z)      # 130 x 140, de catálogo
    rejas = [mf.Manifold.cube((9, 6, 40), True).translate((x, 0, 60)).rotate((a, 0, 0)).translate((0, y, z)) for x in (-241, -122) for a in range(0, 360, 24)]
    rejas += [mf.Manifold.cube((12, 7, 26), True).translate((x, 0, 36)).rotate((a, 0, 0)).translate((0, y, z)) for x in (-248, -112) for a in range(0, 360, 36)]
    c = c - une(rejas) - barra(9, -260, -100, y, z)
    abajo, arriba = (y - 30, z - 80), (y - 12, z + 83)                          # 164 entre orejas; el catálogo da 165
    for o in (abajo, arriba):
        c += en_x(mf.CrossSection.batch_hull([disco(*o, 12), disco(y + (o[0] - y) * 0.72, z + (o[1] - z) * 0.72, 20)]), -228, -214.05) - barra(54, -300, 0, y, z)
        c -= barra(5.2, -300, -100, *o, 40)
    c += caja(-120, -104, y + 18, y + 48, z - 14, z + 14)                      # regulador y conector, detrás
    c += barra(4, -104, -92, y + 33, z, 32)                                  # borne B+
    # rotor con la polea acanalada y el ventilador
    rot = acanalada(R_ALT, y, z, -293.5, -271.5, 6, 5) + barra(8.5, -303, -109, y, z, 48) + barra(14, -269.6, -251, y, z, 48) + en_x(disco(y, z, 13, 6), -308, -297)
    rot += barra(42, -215, -180, y, z) + barra(47, -241, -238, y, z) + une([mf.Manifold.cube((8, 3, 22), True).translate((-234.5, 0, 34)).rotate((a, 0, 0)).translate((0, y, z)) for a in range(0, 360, 36)])
    correa = cinta([(0, 0, R_CIG, 1), (*TENSORA, -1), (*COMPRESOR, 1), (*ALT, R_ALT, 1), (*LOCA, -1)], -293.2, -271.8)
    # compresor: cuerpo con costillas, cabeza, cuatro patas y sus dos tomas de gas
    yc, zc, rc = COMPRESOR
    comp = barra(55, -236, -120, yc, zc) + barra(57.5, -120, -96, yc, zc) + barra(57.5, -246, -236, yc, zc) + barra(24, -268, -246, yc, zc) + une([barra(57, x, x + 3, yc, zc) for x in range(-226, -124, 14)])
    patas = [(x, zp) for x in (-176, -122) for zp in (45, -55)]
    comp += une([mf.Manifold.batch_hull([cil(10, 40, n=48).rotate((-90, 0, 0)).translate((x, 143.05, zp)), caja(x - 10, x + 10, 190, 215, *sorted((zp - math.copysign(8, zp), zp - math.copysign(30, zp))), 2)]) for x, zp in patas])
    comp += caja(-126, -98, yc - 26, yc + 32, zc + 40, zc + 61, 4)            # las dos tomas de gas, juntas detrás, con un tornillo en medio
    comp -= une([cil(rt, 30, n=40).translate((-112, yc + d, zc + 48)) for d, rt in ((-13, 7), (19, 9))])
    comp += cil(4, 10, n=32).translate((-112, yc + 3, zc + 60)) + mf.Manifold.extrude(mf.CrossSection.circle(6.5, 6), 4).translate((-112, yc + 3, zc + 61))
    comp -= barra(8.6, -300, -230, yc, zc, 48) + une([cil(4.3, 60, n=32).rotate((-90, 0, 0)).translate((x, 140, zp)) + cil(9, 40, n=40).rotate((-90, 0, 0)).translate((x, 183.05, zp)) for x, zp in patas])
    pc = acanalada(rc, yc, zc, -293.5, -271.5, 6, 25) + barra(rc - 6, -299.5, -296, yc, zc) + barra(14, -303, -299.45, yc, zc, 64) + barra(8.5, -300, -232, yc, zc, 48)      # polea y plato del embrague magnético
    pc += barra(rc - 8, -296.05, -293, yc, zc) - barra(40, -297, -290, yc, zc) + une([barra(3.5, -301, -299.45, yc + 34 * math.cos(a), zc + 34 * math.sin(a), 24) for a in np.radians((90, 210, 330))])
    # soporte: placa a los dos machones del costado, brazo al frente y hoja con el rodillo y las dos orejas del alternador
    P1, P2 = (-168, 16, 125.1), (-121, 24, 123.1)
    sop = [caja(x - 11, x + 11, cara, 137, z0 - 11, z0 + 11, 6) for x, z0, cara in (P1, P2)] + [caja(-187, -108, 131, 137, -66, 56, 6)] + [cil(10, 12, n=48).rotate((-90, 0, 0)).translate((x, 131, zp)) for x, zp in patas]
    sop.append(en_x(mf.CrossSection.batch_hull([disco(142, 47, 8), disco(142, 38, 8)]) + mf.CrossSection.batch_hull([disco(142, 47, 8), disco(190, 86, 10)]), -187, -175))
    sop.append(barra(10, -214, -175, 190, 86))
    hoja = [((*LOCA[:2], 13), (190, 86, 10)), ((190, 86, 10), (*abajo, 13)), ((*abajo, 13), (262, 105, 9)), ((262, 105, 9), (264, 170, 9)), ((264, 170, 9), (*arriba, 13))]
    sop += [en_x(mf.CrossSection.batch_hull([disco(*a), disco(*k)]), -214, -206.5) for a, k in hoja] + [barra(12, -270.5, -206.5, *LOCA[:2])]
    sop = une(sop) - barra(65.6, -260, -100, y, z) - barra(5.2, -300, -100, *abajo, 40) - barra(5.2, -300, -100, *arriba, 40) - barra(5, -300, -200, *LOCA[:2], 40)
    sop -= une([caja(x - 11, x + 11, 143.02, 200, zp - 14, zp + 14, 1) for x, zp in patas])
    sop -= une([cil(5.2, 60, n=40).rotate((-90, 0, 0)).translate((x, 100, z0)) + cil(11, 25, n=48).rotate((-90, 0, 0)).translate((x, 136.99, z0)) for x, z0, _ in (P1, P2)] + [cil(4, 40, n=32).rotate((-90, 0, 0)).translate((x, 120, zp)) for x, zp in patas])
    # soporte de la tensora: placa sobre el soporte del filtro, con su ranura de ajuste
    yt, zt, _ = TENSORA
    st = en_x(mf.CrossSection.batch_hull([disco(yt, zt - 8, 14), disco(yt, zt + 10, 14)]) + mf.CrossSection.batch_hull([disco(yt, zt + 10, 14), disco(126, 40, 10), disco(156, 40, 10)]), -271.5, -267.5)
    st += barra(9, -267.55, -243.5, 126, 40, 48) + barra(9, -267.55, -243.5, 156, 40, 48)
    st -= en_x(mf.CrossSection.batch_hull([disco(yt, zt - 6, 5.1), disco(yt, zt + 6, 5.1)]), -280, -260) + barra(4.1, -280, -230, 126, 40, 32) + barra(4.1, -280, -230, 156, 40, 32)
    st -= frente.filtro()[0]["soporte_filtro"][0]
    t = [tornillo_lateral(1, x, z0, cara, 137 - cara) for x, z0, cara in (P1, P2)] + [largo_perno(x, zp, 131, 183.1) for x, zp in patas]
    t += [barra(4.9, -302, -240 if q_ is LOCA else -267.6, *q_[:2], 40) + en_x(disco(*q_[:2], 9.8, 6), -302, -294) for q_ in (LOCA, TENSORA)]
    t += [barra(3.9, -275, -246.3, a, 40, 32) + en_x(disco(a, 40, 7.4, 6), -277, -271.55) for a in (126, 156)]
    t += [barra(5, -240, -198, *o, 40) + en_x(disco(*o, 9.8, 6), -236, -228.1) + en_x(disco(*o, 9.8, 6) - disco(*o, 5.05), -206.4, -198.5) for o in (abajo, arriba)]
    return {"alternador": c, "rotor_alternador": rot, "correa_alternador": correa, "soporte_alternador": sop, "compresor_aire": comp, "polea_compresor": pc,
            "polea_loca": lisa(LOCA[2], *LOCA[:2], -293.5, -271.5), "polea_tensora": lisa(TENSORA[2], *TENSORA[:2], -293.5, -271.55), "soporte_tensora": st}, t


def direccion():
    """Bomba de la dirección hidráulica con su propia correa de cuatro canales. Sitio y polea, de la foto; lo demás, estimado."""
    y, z, r = DIRECCION
    yt, zt, rt = TENSORA_DIR
    x1, x2 = -266.1, -253.9
    bomba = barra(36, -236, -182, y, z) + barra(28, -182, -170, y, z) + barra(20, -246, -236, y, z)
    bomba += cil(13, 34, n=64).translate((-200, y, z + 22)) - cil(9, 20, n=48).translate((-200, y, z + 40)) + barra(9, -200, -200 + 46, y - 20, z - 8, 48) - barra(5.5, -170, -150, y - 20, z - 8, 40)      # entrada y salida
    bomba -= barra(7.6, -260, -200, y, z, 48)
    polea = acanalada(r, y, z, x1, x2, 4, 5) - une([barra(9, -280, -240, y + 31 * math.cos(a), z + 31 * math.sin(a), 48) for a in np.radians(range(0, 360, 60))]) + barra(7.5, -272, -206, y, z, 48) + en_x(disco(y, z, 11, 6), -279, -271)
    correa = cinta([(0, 0, R_CIG_DIR, 1), (*DIRECCION, 1), (yt, zt, rt, 1)], x1 + 0.2, x2 - 0.2)
    P1, P2 = (-150, 26, 122.1), (-108, 32, 130.1)
    sop = [caja(x - 11, x + 11, -141, -cara, z0 - 11, z0 + 11, 5) for x, z0, cara in (P1, P2)] + [caja(-186, -96, -141, -135, 10, 46, 5)]
    sop.append(en_x(mf.CrossSection.batch_hull([disco(-143, 40, 8), disco(-143, 20, 8), disco(y + 30, z - 30, 14)]), -186, -176))
    sop.append(en_x(mf.CrossSection.batch_hull([disco(-143, 34, 8), disco(-143, 18, 8), disco(yt, zt, 13)]), -186, -176) + barra(10, -251.2, -176, yt, zt, 64))
    sop.append(en_x(mf.CrossSection.batch_hull([disco(y, z, 53)]), -186, -176))
    sop = une(sop) - barra(36.1, -240, -160, y, z) - barra(5, -270, -200, yt, zt, 40)
    patas = [(y + 45 * math.cos(a), z + 45 * math.sin(a)) for a in np.radians((60, 180, 300))]
    bomba += une([en_x(mf.CrossSection.batch_hull([disco(*p, 7), disco(y + (p[0] - y) * 0.7, z + (p[1] - z) * 0.7, 9)]), -194, -186.05) for p in patas]) - barra(30, -230, -180, y, z)
    sop += une([barra(7, -186, -176, *p, 32) for p in patas])
    ag = une([barra(4.1, -200, -170, *p, 32) for p in patas])
    sop -= ag + une([cil(5.2, 60, n=40).rotate((90, 0, 0)).translate((x, -100, z0)) + cil(11, 25, n=48).rotate((90, 0, 0)).translate((x, -140.99, z0)) for x, z0, _ in (P1, P2)])
    t = [tornillo_lateral(-1, x, z0, cara, 141 - cara) for x, z0, cara in (P1, P2)] + [barra(3.9, -198, -177, *p, 32) + en_x(disco(*p, 6.6, 6), -200, -194.05) for p in patas]
    t.append(barra(4.9, -274, -205, yt, zt, 40) + en_x(disco(yt, zt, 9.8, 6), -277, -270))
    rueda = acanalada(rt, yt, zt, -266.6, -253.3, 4, 5.05)            # 17,3 de ancho, de catálogo
    return {"bomba_direccion": bomba - ag, "polea_direccion": polea, "correa_direccion": correa, "soporte_direccion": sop, "polea_tensora_direccion": rueda}, t


# ---------- arranque ----------

def pinon(fase=None):
    """9 dientes de módulo 2,54, en reposo delante de la corona."""
    rp, m, p = 9 * 2.54 / 2, 2.54, []
    for i in range(9):
        for r, a in ((rp - 1.2 * m, -1.75), (rp, -0.72), (rp + 0.95 * m, -0.3), (rp + 0.95 * m, 0.3), (rp, 0.72), (rp - 1.2 * m, 1.75)):
            g = 2 * math.pi * i / 9 + a * m / r * 0.93 + math.radians(FASE_PINON if fase is None else fase)
            p.append((r * math.cos(g), r * math.sin(g)))
    return en_x(mf.CrossSection([p]), 190, 203) - barra(6.1, 180, 210, n=48)


def arranque():
    y, z = ARR
    c = barra(40, 36, 146, y, z) + barra(37, 30, 36, y, z) + barra(30, 146, 172, y, z) + barra(23, 172, 197, y, z) - barra(17, 184, 200, y, z)
    c += barra(41.5, 50, 54, y, z) + barra(41.5, 138, 142, y, z)
    sol = (y - 46, z - 34)                                                    # solenoide, por fuera y abajo
    c += barra(22, 74, 150, *sol) + en_x(mf.CrossSection.batch_hull([disco(*sol, 22), disco(y, z, 30)]), 146, 172)
    c += en_x(mf.CrossSection.batch_hull([disco(*a, 10) for a in OREJAS] + [disco(y, z, 32)]), 181, 187.9) - barra(17, 170, 200, y, z) - une([barra(5.2, 170, 200, *a, 40) for a in OREJAS])
    c += barra(6, 172, 216, y, z, 48)
    bornes = barra(4, 60, 74, sol[0] - 9, sol[1], 32) + barra(4, 60, 74, sol[0] + 9, sol[1] - 4, 32) + en_x(disco(sol[0] - 9, sol[1], 7, 6), 64, 69)
    placa = en_x(mf.CrossSection.batch_hull([disco(-173, 9, 14), disco(-141, 125, 14)]) + mf.CrossSection.batch_hull([disco(-173, 9, 14), disco(y, z, 36)] + [disco(*a, 12) for a in OREJAS]), 188.1, 194)
    placa -= barra(23.4, 180, 200, y, z) + une([barra(6.2, 180, 200, *a, 40) for a in ((-173, 9), (-141, 125))]) + une([barra(5.2, 180, 200, *a, 40) for a in OREJAS])
    t = [hacia_x(tor(10, 6, 12), 1).translate((188.05, *a)) for a in ((-173, 9), (-141, 125))]
    t += [barra(4.9, 176, 202, *a, 40) + en_x(disco(*a, 8.1, 6), 174, 180.9) + en_x(disco(*a, 8.1, 6), 194.1, 201) for a in OREJAS]
    return {"arranque": c - bornes, "bornes_arranque": bornes, "pinon_arranque": pinon().translate((0, y, z)), "placa_arranque": placa}, t


# ---------- sensores ----------

G_CIG = 255.0
LEVA_S = (-227.3, 265.7)


def sensores():
    gira = lambda m: m.rotate((G_CIG, 0, 0)).translate((-213.2, 0, 0))
    cub = lambda x, y, z, a, b, c: mf.Manifold.cube((x, y, z), True).translate((a, b, c))
    cig = gira(cub(7.2, 24, 15, -0.4, 49, 0) + cub(7.2, 16, 30, -0.4, 69, 0) + cub(12, 12, 12, -4, 83, 0) - cub(3.4, 16, 20, 0, 39, 0))
    t = [gira(hacia_x(cil(4.6, 5, n=6) + cil(6, 1.4, n=40), -1).translate((-4.15, 69, s * 10.5))) for s in (-1, 1)]
    y, z = LEVA_S
    aspa = barra(24, -206, -204, y, z) + en_x(mf.CrossSection([[(0, 0)] + [(36 * math.cos(a), 36 * math.sin(a)) for a in np.radians(np.arange(-40, 41, 5))]]).translate((y, z)), -206, -204) - barra(17, -220, -190, y, z)
    lev = (cub(11, 26, 16, -205, 44, 0) + cub(11, 14, 28, -205, 60, 0) - cub(4, 18, 20, -205, 34, 0)).rotate((160, 0, 0)).translate((0, y, z))
    golpe = torneado([(0, 222.05), (13.5, 222.05), (13.5, 232), (11, 234), (11, 243), (7, 245), (0, 245)]) + mf.Manifold.cube((22, 12, 11)).translate((8, -6, 233))
    yt, zt = MARIPOSA
    # transistor de potencia sobre una pletina colgada del soporte de la bobina
    modulo = caja(196, 240, 122, 154, 340, 360) + une([mf.Manifold.cube((40, 2, 7)).translate((198, 126 + 6 * i, 359.9)) for i in range(5)])
    pletina = caja(192, 244, 100, 158, 336.8, 339.9)
    return {"sensor_ciguenal": cig, "sensor_leva": lev, "aspa_leva": aspa, "sensor_golpeteo": golpe, "transistor": modulo, "pletina_transistor": pletina}, t


# ---------- escape ----------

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
    hoja = lambda r: une([barra(r, 247, 352, y, z)] + [hacia_x(torneado([(r - 1, 0), (r + 5, 5), (r + 5, 7), (r - 1, 12)]), 1).translate((k, y, z)) for k in range(272, 330, 14)])
    man = hoja(39) - hoja(36.7) - barra(36.7, 240, 356, y, z)
    abr = une([barra(41, a, a + 10, y, z) - barra(39.02, a - 1, a + 11, y, z) + caja(a + 1, a + 9, y - 8, y + 8, z + 40, z + 50, 2) for a in (250, 339)])
    maf = barra(36.4, 340, 372, y, z) + caja(362, 452, y - 48, y + 48, z - 44, z + 44, 8) - barra(33, 330, 460, y, z)
    panal = barra(32.95, 368, 382, y, z) - une([barra(3.2, 360, 390, y + a, z + b + (k % 2) * 4, 6) for k, a in enumerate(range(-28, 29, 8)) for b in range(-28, 29, 8)])
    maf += caja(385, 435, y - 26, y + 26, z + 44, z + 62, 4) + panal
    f1, f2, f3 = caja(452.05, 600, y - 90, y + 90, z - 90, z + 6, 12), caja(452.05, 600, y - 90, y + 90, z + 30, z + 84, 12), caja(458, 594, y - 84, y + 84, z + 8, z + 28, 8)
    f1 = f1 - caja(456, 596, y - 86, y + 86, z - 86, z + 20, 9) - barra(36, 440, 470, y, z) + (barra(38, 452.05, 470, y, z) - barra(34, 440, 480, y, z)) ^ caja(452.05, 600, y - 90, y + 90, z - 90, z + 5.9, 12)
    f2 = f2 - caja(456, 596, y - 86, y + 86, z + 20, z + 80, 9) + barra(38, 600 - 6, 640, y, z + 54) - barra(35, 590, 660, y, z + 54) - barra(40, 440, 470, y, z)
    papel = f3 - une([mf.Manifold.cube((3, 160, 14)).translate((k, y - 80, z + 14.5)) for k in range(464, 590, 7)]) - barra(41, 440, 470, y, z)
    marco = caja(452.05, 600, y - 90, y + 90, z + 6.05, z + 29.95, 12) - caja(457.5, 594.5, y - 84.5, y + 84.5, z, z + 40, 8.5) - barra(41, 440, 470, y, z)
    patas = une([caja(a, a + 25, y + s * 60 - 12.5, y + s * 60 + 12.5, TABLA, z - 90.05, 3) for a in (470, 560) for s in (-1, 1)])
    return {"manguera_aire": man, "abrazaderas_aire": abr, "medidor_aire": maf, "caja_filtro": une([f1, f2, marco]), "filtro_aire": papel, "patas_filtro": patas}, []


# ---------- agua ----------

RADIADOR = (-309, 409, -460, -295, 170)                 # x1, x2, y, z1, z2: panal de 718 x 375 x 25,4, de catálogo (Spectra CU1298)
BOCA = 280                                              # x de las dos bocas
# recorrido de las dos mangueras, del motor al radiador
ALTA = [(235.4, 64, 314.6), (236, 86, 318), (242, 108, 311), (264, 134, 298), (296, 128, 290), (318, 90, 290), (326, 0, 290), (328, -120, 270), (322, -260, 200), (300, -350, 165), (280, -390, 148), (280, -430, 148)]
BAJA = [(277, 66, 217.7), (277, 94, 213), (278, 112, 209), (294, 146, 192), (330, 146, 170), (346, 100, 150), (346, 0, 130), (340, -110, 110), (318, -200, 70), (300, -250, 0), (290, -290, -150), (286, -340, -260), (280, -390, -273), (280, -430, -273)]


def agua_radiador(holgura=0.1):
    """Hueco de los dos depósitos y de sus bocas."""
    x1, x2, y, z1, z2 = RADIADOR
    h = 3 + holgura
    m = une([caja(x1 - 10 + h, x2 + 10 - h, y - 26 + h, y + 26 - h, a + h, c - h, 7) for a, c in ((z1, z1 + 45), (z2 - 45, z2))])
    return m + une([cil(14 - holgura, 60 - holgura, n=48).rotate((-90, 0, 0)).translate((BOCA, y, z)) for z in (z1 + 22, z2 - 22)])


def radiador():
    x1, x2, y, z1, z2 = RADIADOR
    tan = lambda a, b: caja(x1 - 10, x2 + 10, y - 26, y + 26, a, b, 10)
    dep = tan(z1, z1 + 45) + tan(z2 - 45, z2) + caja(x1 - 12, x1 - 0.05, y - 20, y + 20, z1 + 10, z2 - 10, 3) + caja(x2 + 0.05, x2 + 12, y - 20, y + 20, z1 + 10, z2 - 10, 3)
    tubos = une([caja(x, x + 3, y - 12.7, y + 12.7, z1 + 45.05, z2 - 45.05, 1.4) for x in range(x1 + 8, x2, 40)])
    aletas = une([mf.Manifold.cube((x2 - x1 - 1, 24.4, 1)).translate((x1 + 0.5, y - 12.2, z)) for z in np.arange(z1 + 50, z2 - 47, 16)])
    boca = lambda z: cil(17.5, 40, n=64).rotate((-90, 0, 0)).translate((BOCA, y + 20, z))
    dep += boca(z2 - 22) + boca(z1 + 22) + cil(24, 14, n=48).translate((0, y, z2)) + caja(x1 + 20, x1 + 60, y - 20, y + 20, TABLA, z1 + 1, 4) + caja(x2 - 60, x2 - 20, y - 20, y + 20, TABLA, z1 + 1, 4)
    dep -= agua_radiador(0)
    alta, baja = ALTA, BAJA
    mangas = {}
    for n, p, ri in (("alta", alta, 17.6), ("baja", baja, 19.6)):
        r = ri + 3.6
        mangas[n] = manguera(p, r, 28, 9) - manguera(p, ri, 28, 9)
    mangas["alta"] -= manguera([(232, 0, 302), (236, 90, 319.8)], 18.5, 32) + dep + agua_radiador(0)
    mangas["baja"] -= manguera([(277, 52, 220), (277, 94, 213)], 20.1, 32) + manguera([(277, 85.5, 214.5), (277, 89.5, 213.8)], 21.4, 32) + dep + agua_radiador(0)
    xv, zv = VENT[0], VENT[2]
    fr = lambda m: m.rotate((-90, 0, 0)).translate((xv, y, zv))
    marco = caja(x1, x2, y + 27, y + 31, z1 + 2, z2 - 2, 6) + fr((cil(178, 45, n=128) - cil(172, 60, n=128).translate((0, 0, -1))).translate((0, 0, 30))) - fr(cil(172, 80, n=128))
    marco += une([fr(mf.Manifold.cube((355, 12, 5), True).rotate((0, 0, a)).translate((0, 0, 73))) for a in (30, 150, 270)]) + fr(cil(38, 30, n=64).translate((0, 0, 70.5)))
    aspas = [mf.Manifold.extrude(mf.CrossSection.batch_hull([mf.CrossSection.circle(16, 32).translate((44, 0)), mf.CrossSection.circle(34, 48).translate((130, 0))]), 2.4).rotate((24, 0, 0)) for _ in range(1)][0]
    vent = cil(42, 24, n=64).translate((0, 0, -12)) + une([aspas.rotate((0, 0, a)) for a in range(0, 360, 60)])
    vent = fr((vent ^ cil(167, 60, n=96).translate((0, 0, -30))).translate((0, 0, 53)))
    return {"radiador": dep, "panal_radiador": tubos + aletas, "manguera_alta": mangas["alta"], "manguera_baja": mangas["baja"], "marco_ventilador": marco - dep - une([manguera(q_, r_, 28, 9) for q_, r_ in ((alta, 22), (baja, 24))]), "ventilador": vent}, []


# ---------- gasolina, corriente y mando ----------

def servicios():
    p = {}
    x, y = 380, 330                                                            # depósito
    t = caja(x, x + 220, y, y + 180, TABLA, -170, 18)
    p["deposito"] = t - caja(x + 4, x + 216, y + 4, y + 176, TABLA + 4, -174, 14) - cil(40, 40, n=64).translate((x + 150, y + 90, -190)) + cil(22, 14, n=48).translate((x + 45, y + 45, -170))
    p["bomba_gasolina"] = cil(46, 6, n=72).translate((x + 150, y + 90, -169.95)) + cil(19, 118, n=48).translate((x + 150, y + 90, -288)) + cil(30, 14, n=48).translate((x + 150, y + 90, -302)) + cil(5, 22, n=32).translate((x + 132, y + 90, -164)) + cil(5, 22, n=32).translate((x + 168, y + 90, -164))
    fil = cil(27, 76, n=64).translate((330, 380, -150)) + cil(5, 100, n=32).translate((330, 380, -162))
    p["filtro_gasolina"] = fil + caja(318, 342, 398, 412, TABLA, -100, 3)
    p["lineas_gasolina"] = une([manguera([(x + 132, y + 90, -150), (x + 128, y + 90, -110), (x + 60, y + 80, -100), (350, 390, -190), (330, 380, -200), (330, 380, -166)], 6, 16, 8),
                                manguera([(330, 380, -66), (330, 380, -20), (345, 340, 150), (345, 160, 280), (300, 60, 350), (262, 48, 366), (240, 46, 376), (200, 46, 370), (184, 58, 353), (172, 60.5, 354)], 6, 16, 8),
                                manguera([(166, -44.6, 335), (166, -44.6, 324), (180, -48, 312), (212, -58, 303), (250, -54, 304), (290, -50, 316), (345, 20, 350), (360, 200, 300), (372, 380, 100), (x + 168, y + 90, -90), (x + 168, y + 90, -150)], 6, 16, 8)])
    p["lineas_gasolina"] -= p["bomba_gasolina"] + p["filtro_gasolina"] + cil(5.1, 26, n=40).translate((166, -44.6, 329)) + manguera([(152, 50, 364), (168, 58, 356)], 5.1, 24)
    bx, by, bz = -420, 385, -118                                              # batería
    p["bateria"] = caja(bx, bx + 230, by, by + 165, TABLA, bz - 12, 6) + caja(bx + 3, bx + 227, by + 3, by + 162, bz - 12.02, bz, 6) + une([cil(9, 3, n=32).translate((bx + 25 + 36 * i, by + 82, bz)) for i in range(6)])
    mas, menos = (bx + 28, by + 28, bz), (bx + 202, by + 28, bz)
    p["bornes_bateria"] = une([cil(9, 16, 8, 40).translate(a) + cil(14, 11, n=40).translate((a[0], a[1], a[2] + 3)) for a in (mas, menos)])
    sol = (ARR[0] - 55, ARR[1] - 34)
    rojo = manguera([(mas[0], mas[1] - 6, bz + 9), (mas[0], by - 30, bz + 8), (mas[0] + 10, by - 45, -200), (-370, 300, -300), (-250, 60, -300), (-110, -60, -300), (30, -110, -290), (50, -170, -190), (54, sol[0], sol[1] - 24), (70, sol[0], sol[1])], 7, 20, 8)
    rojo += manguera([(mas[0] - 8, mas[1] - 6, bz + 9), (-400, 375, 20), (-300, 425, 90), (-160, 425, 120), (-76, ALT[0] + 50, ALT[1]), (-94, ALT[0] + 33, ALT[1])], 4.5, 16, 8)
    p["cable_positivo"] = rojo - p["bornes_bateria"] - arranque()[0]["bornes_arranque"] - barra(22.2, 73.9, 90, *sol) - barra(4.02, -110, -90, ALT[0] + 33, ALT[1], 32)
    p["cable_negativo"] = manguera([(menos[0], menos[1] - 6, bz + 9), (menos[0] + 4, by - 28, bz + 8), (-190, 320, -200), (-110, 270, -130), (-74, 212, -60), (-68, 184, 4), (-48, 153, 22)], 7, 20, 8) - p["bornes_bateria"]
    # computadora y tablero con la llave
    e = caja(-90, 90, 400, 540, TABLA + 8, TABLA + 46, 6) + une([mf.Manifold.cube((150, 3, 6)).translate((-75, 420 + 14 * i, TABLA + 45.9)) for i in range(7)]) + caja(-100, 100, 410, 440, TABLA, TABLA + 8.05, 3) + caja(-100, 100, 500, 530, TABLA, TABLA + 8.05, 3)
    p["computadora"] = e
    p["conector_computadora"] = caja(-60, 60, 382, 399.95, TABLA + 14, TABLA + 40, 3)
    p["tablero"] = caja(130, 270, 420, 520, TABLA, -230, 6) - cil(14.2, 40, n=64).translate((200, 470, -250))
    p["bombin"] = cil(14, 20, n=64).translate((200, 470, -249)) - cil(5, 30, n=32).translate((200, 470, -240))
    p["llave"] = cil(4.8, 14, n=32).translate((0, 0, -9)) + mf.Manifold.cube((22, 3, 20), True).translate((0, 0, 14)) + cil(17, 3, n=48).rotate((90, 0, 0)).translate((0, 1.5, 34)) - cil(5, 9, n=32).rotate((90, 0, 0)).translate((0, 4, 42))
    p["llave"] = p["llave"].translate((200, 470, 0 - 230))
    # mazo de cables: de la computadora a cada sensor
    ramal = lambda *a: manguera(a, 3.2, 10, 9)
    com = [(0, 384, TABLA + 28), (0, 360, TABLA + 30)]
    cig = np.array([-217, 86 * math.cos(math.radians(G_CIG)), 86 * math.sin(math.radians(G_CIG))])
    lev = np.array([-212, LEVA_S[0] + 66 * math.cos(math.radians(160)), LEVA_S[1] + 66 * math.sin(math.radians(160))])
    p["mazo"] = une([
        ramal(*com, (-60, 330, -300), (-230, 160, -296), (-260, 0, -230), (-240, -20, -130), tuple(cig - (6, 0, 0))),
        ramal(*com, (-60, 320, -298), (-330, 60, -298), (-330, -200, -280), (-310, -330, 0), (-260, -340, 260), tuple(lev - (3, 0, 0))),
        ramal(*com, (60, 350, -250), (180, 370, -120), (250, 330, 150), (262, 200, 330), (250, 165, 352), (238, 150, 352)),
        ramal(*com, (40, 356, -200), (4, 380, -80), (4, 372, 0), (4, 354, -2)),
        ramal(*com, (30, 300, -298), (30, 0, -298), (40, -260, -290), (2, -340, -120), (2, -320, -35), (2, -304, -35)),
        ramal(*com, (110, 360, -290), (290, 300, -298), (350, 120, -294), (372, 0, -286), (396, -90, -270), (420, -170, 100), (420, -180, 420), (410, -224, 440)),
        ramal(*com, (70, 356, -250), (200, 372, -100), (262, 345, 160), (250, 190, 258), (206, 128, 285), (198, 92, 290), (194, 44, 248), (170, 28, 234), (60, 28, 234), (26, 0, 238))])
    otros = une([m for a in (sensores()[0], tubos_escape()[0], aire()[0]) for n, m in a.items() if n in ("sensor_ciguenal", "sensor_leva", "sensor_golpeteo", "transistor", "sondas_lambda", "medidor_aire")])
    p["mazo"] -= otros + p["conector_computadora"] + p["cable_positivo"]
    return p, []


# ---------- banco ----------

def banco():
    t, gomas, brazos, postes = [], [], [], []
    for l, xc, tornillos in APOYOS_M:
        yc = l * 172
        cara = [caja(x - 13, x + 13, *sorted((l * (h - 0.9), l * 134)), z - 13, z + 13, 6) for x, z, h in tornillos]
        xs = [a[0] for a in tornillos]
        placa = caja(min(xs) - 13, max(xs) + 13, *sorted((l * 127.1, l * 134)), -34, 50 if l > 0 else 33, 4)
        mensula = mf.Manifold.batch_hull([caja(xc - 24, xc + 24, *sorted((l * 128, l * 134)), -34, -26, 3), cil(28, 8, n=72).translate((xc, yc, -42))])
        nervio = mf.Manifold.batch_hull([caja(xc - 4, xc + 4, *sorted((l * 130, l * 134)), -30, 12, 1), caja(xc - 4, xc + 4, *sorted((l * 134, l * 158)), -36, -33, 1)])
        ag = une([cil(5.3, 60, n=40).rotate((-90 * l, 0, 0)).translate((x, l * 100, z)) for x, z, _ in tornillos]) + cil(6.3, 80, n=40).translate((xc, yc, -80)) + cil(13, 30, n=48).translate((xc, yc, -33.95))
        brazos.append((une(cara) + placa + mensula + nervio - ag) - caja(121.5, 140, 100, 160, -40, 60, 1))  # deja pasar la guía de la varilla
        gomas.append(torneado([(6.2, -84), (26, -84), (30, -78), (30, -72), (24, -63), (30, -54), (30, -48), (26, -42.05), (6.2, -42.05)]).translate((xc, yc, 0)))
        poste = caja(xc - 22, xc + 22, yc - 22, yc + 22, TABLA, -90, 5) - caja(xc - 19, xc + 19, yc - 19, yc + 19, TABLA - 1, -89, 3)
        poste += caja(xc - 34, xc + 34, yc - 30, yc + 30, -90, -84.05, 6) + caja(xc - 45, xc + 45, yc - 45, yc + 45, TABLA, TABLA + 6, 8)
        postes.append(poste - cil(6.3, 40, n=40).translate((xc, yc, -110)) - caja(xc - 17, xc + 17, *sorted((yc + l * 12, yc + l * 60)), -160, -108, 3))
        t += [tornillo_lateral(l, x, z, h - 0.95, 134.05 - h + 0.95) for x, z, h in tornillos]
        perno = cil(6, 76, n=40).translate((xc, yc, -106)) + mf.Manifold.extrude(mf.CrossSection.circle(10.9, 6), 8).translate((xc, yc, -98.1)) + mf.Manifold.extrude(mf.CrossSection.circle(10.9, 6), 9).translate((xc, yc, -33.9))
        t.append(perno)
    return {"soportes_motor": une(brazos), "gomas_motor": une(gomas), "postes_banco": une(postes), "tablero_banco": caja(-450, 660, -510, 570, TABLA - 18, TABLA, 20)}, t


GRUPOS = {"alternador": alternador, "direccion": direccion, "arranque": arranque, "sensores": sensores, "tubos_escape": tubos_escape, "aire": aire, "radiador": radiador, "servicios": servicios, "banco": banco}


def piezas(*solo):
    p, t = {}, []
    for n in solo or GRUPOS:
        a, b = GRUPOS[n]()
        p.update(a)
        t += b
    if t:
        p["tornillos_banco"] = une(t)
    for n, m in p.items():
        assert m.status() == mf.Error.NoError and m.volume() > 0, n
    return p


if __name__ == "__main__":
    for n, m in piezas().items():
        print(n, m.num_tri(), len(m.decompose()), "cuerpos")
