"""Computadora programable ECUMaster EMU Black (versión USB-C), su caja de relés y la toma de vacío.

Medidas del plano oficial (https://www.ecumaster.com/products/emu-black/, "EMU Black USB C", 10.01.2023): caja 154 x 76,1 x 34,26, canto 20,37,
93,1 con los conectores, taladro de 6,5 a 7,45 del canto, espiga de 4,9; sitio y largo de las aletas, medidos sobre ese plano. Enchufes de 39 y 24 vías.
Estimados: fondo de los enchufes con su traba, y la caja de relés entera (relés de 28 x 28 y fusibles de cuchilla corrientes).
En esta computadora el sensor de presión del colector va dentro: por eso lleva manguera al pleno.
"""
import manifold3d as mf

import cubiertas_6g72 as cu
from electrico_6g72 import TABLA, barra, caja, cil, manguera, une

X0, Y0, Z0 = -60.0, -500.0, TABLA + 3      # canto de atrás; los enchufes miran al motor
FONDO, ANCHO, ALTO = 76.1, 154.0, 34.26
VIAS = {39: (-35.1, 66.4, 13), 24: (45.2, 46.2, 8)}                       # centro, ancho y columnas de cada conector
PLENO = (-120.0, 380.0)                                                  # x, z de la toma de vacío en la cara del pleno


def pon(m):
    """De los ejes del plano (x a la derecha, y hacia los enchufes) al banco."""
    return m.mirror((1, 0, 0)).translate((X0, Y0, Z0))


def aleta(*p):
    r = 1.7
    return une([mf.Manifold.batch_hull([cil(r, 12, n=20).translate((*q, 19.5)) for q in par]) for par in zip(p, p[1:])])


def computadora():
    lado = mf.CrossSection([[(0, 0), (FONDO, 0), (FONDO, ALTO), (50.5, ALTO), (45, 32), (41.5, 26), (40, 20.37), (0, 20.37)]])
    m = mf.Manifold.extrude(lado, ANCHO).rotate((90, 0, 90)).translate((-ANCHO / 2, 0, 0))
    m ^= mf.Manifold.batch_hull([cil(5, ALTO + 2, n=40).translate((a * (ANCHO / 2 - 5), b, -1)) for a in (1, -1) for b in (5, FONDO - 5)])
    rectas = [(67.7, 28), (60.2, 24), (53.2, 19), (46, 14)]
    dobladas = [(38.7, 15, 62.8, 35.6), (31.8, 18, 44.8, 35.6), (24.8, 22, 30.8, 35.6), (18, 27, 20.4, 35)]
    A = [aleta((s * x, 2), (s * x, y)) for s in (1, -1) for x, y in rectas] + [aleta((s * x, 2), (s * x, y), (s * x2, y2)) for s in (1, -1) for x, y, x2, y2 in dobladas]
    A += [aleta((s * 10.5, 2), (s * 10.5, 47)) for s in (1, -1)] + [aleta((s * 3.6, 17), (s * 3.6, 47)) for s in (1, -1)]
    m += une(A).trim_by_plane((0, 1, -1), -20.37 / 2 ** .5)                # el canto de las aletas cae a 45 grados
    m = m + cil(6.5, 21.4, n=48).translate((0, 7.45, 0)) - cil(3.25, 60, n=40).translate((0, 7.45, -5))
    # hueco de la etiqueta y su rótulo
    m -= caja(-72.7, 1, 52.5, 72.4, ALTO - .6, ALTO + 5, 2)
    for c, a, n in VIAS.values():
        m += caja(c - a / 2 + 4, c + a / 2 - 4, FONDO - 1, 93.1, 9.5, 30.5, 2) - caja(c - a / 2 + 6, c + a / 2 - 6, FONDO + 1, 100, 11.5, 28.5, 1.5)
        paso = (a - 20) / (n - 1)
        m += une([caja(c + (k - (n - 1) / 2) * paso - .7, c + (k - (n - 1) / 2) * paso + .7, FONDO, 90, z - .4, z + .4, .1) for k in range(n) for z in (15, 20, 25)])
    en_y = lambda q, x, z: q.rotate((-90, 0, 0)).translate((x, FONDO - .5, z))
    m += en_y(cil(5.5, 3.5, 5.5, 6) + cil(1.9, 14, n=32) + une([cil(2.45, 2.6, 1.9, 32).translate((0, 0, h)) for h in (5, 8.4, 11.6)]), 10.2, 25.5) - en_y(cil(1.1, 30, n=20), 10.2, 25.5)
    m += caja(3.6, 16.8, FONDO - .5, FONDO + 3.4, 5, 16, 1.5) - caja(5.7, 14.7, FONDO + .5, FONDO + 9, 9, 12.2, 1.4) + caja(6.9, 13.5, FONDO + .5, FONDO + 3, 10.2, 11, .3)
    return pon(m)


def enchufe(vias):
    """Enchufe del mazo y su traba, que se cierra por un lado."""
    c, a, _ = VIAS[vias]
    m = caja(c - a / 2, c + a / 2, 83, 113, 5.2, 34, 3) - caja(c - a / 2 + 3.9, c + a / 2 - 3.9, 80, 93.3, 9.4, 30.6, 2)
    m += une([caja(c - a / 2 + 6 + k * 7, c - a / 2 + 9 + k * 7, 95, 111, 5, 34.6, .5) for k in range(int((a - 9) // 7))])
    m += caja(c - 13, c + 13, 111, 118, 10, 29, 4)
    s = 1 if c > 0 else -1
    x = c + s * a / 2
    traba = caja(*sorted((x + s * .1, x + s * 4)), 86, 116, 8, 31, 1.5) + une([caja(*sorted((x + s * 3.5, x + s * 5.4)), 92 + 4 * k, 94 + 4 * k, 10, 29, .5) for k in range(5)])
    return pon(m), pon(traba)


def reles():
    """Relé principal, de la bomba y del ventilador, seis fusibles de cuchilla y, al lado, el módulo puente que da vuelta al motor de admisión variable (medidas, estimadas)."""
    x, y, z = -125.0, -568.0, TABLA
    m = caja(x, x + 132, y, y + 50, z, z + 14, 4) + caja(x - 12, x + 144, y + 14, y + 36, z, z + 4, 4)
    m -= une([cil(2.8, 20, n=32).translate((a, y + 25, z - 5)) for a in (x - 6, x + 138)])
    m += une([caja(x + 3 + 31 * i, x + 31 + 31 * i, y + 11, y + 39, z + 13.9, z + 39, 2) + caja(x + 7 + 31 * i, x + 27 + 31 * i, y + 15, y + 35, z + 38.9, z + 39.6, 1) for i in range(3)])
    sitio = [(x + 97 + 17 * (i % 2), y + 6 + 14 * (i // 2)) for i in range(6)]
    m += une([caja(a - 1, a + 15, b - 1.5, b + 8, z + 13.9, z + 18, 1) for a, b in sitio])
    f = une([caja(a, a + 14, b + .8, b + 5.7, z + 18.05, z + 27, .8) - caja(a + 4, a + 10, b, b + 1.3, z + 21, z + 24, .2) for a, b in sitio])
    m += caja(-206, -150, y + 4, y + 46, z, z + 22, 3) + une([caja(-202 + 7 * i, -199 + 7 * i, y + 6, y + 44, z + 21, z + 28, .8) for i in range(8)]) + caja(-212, -144, y + 18, y + 32, z, z + 4, 3) - une([cil(2.6, 20, n=32).translate((a, y + 25, z - 5)) for a in (-209, -147)])
    m += caja(-173, -151, y + 45, y + 54, z + 4, z + 18, 2)                 # su enchufe
    return m, f


def ecu(cara):
    """`cara`: y de la pared del pleno en PLENO."""
    p = {"computadora": computadora()}
    (p["conector_computadora"], a), (p["conector_ecu_24"], b) = enchufe(39), enchufe(24)
    p["trabas_ecu"] = a + b
    p["caja_reles"], p["fusibles"] = reles()
    p["rotulo_ecu"] = mf.Manifold.extrude(cu.letras("EMU BLACK", 9, 1.15).rotate(180), .5).translate((X0 + 36, Y0 + 62.5, Z0 + ALTO - .58))
    px, pz = PLENO
    x, y, z = X0 - 10.2, Y0 + FONDO, Z0 + 25.5
    tubo = manguera([(x, y + 7, z), (x, y + 11, z), (x, y + 16, z), (x, y + 30, z), (x, y + 45, z + 5), (-90, -366, -270), (-150, -376, -264), (-285, -398, -240), (-336, -378, -100), (-336, -368, 100), (-290, -366, 300), (-200, -368, pz - 10), (px - 14, -362, pz), (px, cara - 18, pz), (px, cara - 5, pz)], 3.6, 14, 10)
    p["toma_vacio"] = tubo - barra_y(2.5, y - 1, y + 14, x, z) - barra_y(2.5, cara - 14, cara, px, pz) - barra_y(6, cara - 5, cara, px, pz)
    # con su espiga en la misma pieza: 3D Builds admite 512 archivos y son dos por pieza
    p["toma_vacio"] += barra_y(2.4, cara - 13, cara + 3, px, pz) + barra_y(5.5, cara - 4, cara - .05, px, pz, 6)
    return p


def barra_y(r, y1, y2, x, z, n=32):
    return cil(r, y2 - y1, n=n).rotate((-90, 0, 0)).translate((x, y1, z))


if __name__ == "__main__":
    p = ecu(-300.0)
    b = p["computadora"].bounding_box()
    assert abs(b[3] - b[0] - 154) < .1 and abs(b[4] - b[1] - 93.1) < .1 and abs(b[5] - b[2] - 34.26) < .1, b
    for n, m in p.items():
        assert m.status() == mf.Error.NoError and m.volume() > 50, n
    L = list(p.items())
    for i, (a, m) in enumerate(L):
        for c, k in L[i + 1:]:
            assert (m ^ k).volume() < 1, (a, c, round((m ^ k).volume()))
    print("bien:", {n: (len(m.decompose()), [round(q) for q in m.bounding_box()]) for n, m in L})
