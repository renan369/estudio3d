"""Computadora programable Haltech Nexus S3 (HT-213000), su caja de relés y la toma de vacío.

Medida sobre el modelo 3D oficial (https://www.haltech.com/product/ht-213000-nexus-s3-ecu-only/): caja 196 x 129,5 x 39,6, 148 con la espiga, cuatro taladros de 6,8
a 174 x 62, dos enchufes AMP de 34 vías (9-8-8-9), la espiga del sensor de presión de 4 bar y el USB-C. Patas: diagrama HT-182200, revisión 1.1, enero de 2026.
Maneja inyectores de baja resistencia (8 A de pico, 2 A de retén) y tiene cuatro medios puentes de 8 A: ya no hacen falta caja de resistencias ni módulo puente.
Estimados: los enchufes del mazo y la caja de relés entera (relés de 28 x 28 y fusibles de cuchilla corrientes).
"""
import manifold3d as mf

import cubiertas_6g72 as cu
from electrico_6g72 import TABLA, barra, caja, cil, manguera, une

X0, Y0, Z0 = -67.0, -512.0, TABLA + 0.05   # centro del canto de atrás; los enchufes miran al motor
ANCHO, FONDO, ALTO, BAJO = 196.0, 129.5, 39.6, 29.0
VIAS = {"A": 37.85, "C": -0.65}            # centro de cada enchufe de 34 vías
MEDIO, ALTURA = 17.4, (10.5, 34.5)         # medio ancho y alto de su marco
ESPIGA = (-33.5, 23.0)                     # x, z del sensor de presión
PLENO = (-120.0, 380.0)                    # x, z de la toma de vacío en la cara del pleno


def pon(m):
    return m.translate((X0, Y0, Z0))


def al_frente(m, x, z, y):
    """De pie en z a tumbado hacia los enchufes."""
    return m.rotate((-90, 0, 0)).translate((x, y, z))


def rotulo(texto, alto, grueso, ancho, y, z0, z1):
    """Letras de `ancho` en total, que se leen mirando desde los enchufes."""
    k = cu.letras(texto, alto, grueso)
    return mf.Manifold.extrude(k.scale((ancho / (k.bounds()[2] - k.bounds()[0]), 1)).rotate(180), z1 - z0).translate((0, y, z0))


def computadora():
    planta = lambda k, z: caja(-ANCHO / 2 + k, ANCHO / 2 - k, k, FONDO - k, z, z + .1, 9 - k)
    m = mf.Manifold.batch_hull([planta(1, 0), planta(0, 1.5), planta(1.2, ALTO - 1.6), planta(2.6, ALTO - .1)])
    # escalón: atrás es más baja y sube en rampa hacia los enchufes
    m -= mf.Manifold.extrude(mf.CrossSection([[(-5, BAJO), (86.5, BAJO), (93.5, ALTO + .01), (93.5, 60), (-5, 60)]]), 220).rotate((90, 0, 90)).translate((-110, 0, 0))
    m -= caja(-120, 120, -20, 160, 7, 7.7, 1) - caja(-ANCHO / 2 + .8, ANCHO / 2 - .8, .8, FONDO - .8, 6, 9, 8.2)       # la junta de las dos mitades
    m -= une([caja(*sorted((s * 54.5, s * 110)), 26, 57, BAJO - 2, 50, 2.5) + caja(*sorted((s * 96.2, s * 110)), 26, 57, 8, 50, .5) for s in (1, -1)])
    m -= caja(-34, 35, 16, 67, BAJO - .4, 50, 2)                                                   # hueco de la etiqueta
    m -= une([cil(1.8, 9, n=32).translate((x, 27.5, BAJO - 5)) for x in (-7.5, -2.5, 2.6, 7.7)])          # las cuatro luces
    m -= une([cil(3.4, 60, n=48).translate((x, y, -5)) + cil(7, 40, n=64).translate((x, y, 21.8)) for x in (-87, 87) for y in (10.5, 72.5)])
    m = m - caja(-59, 59, 100, 121, ALTO - 1, 60, 5) + rotulo("HALTECH", 13, 2.6, 100, 110.5, ALTO - 1.05, ALTO)
    m += caja(-49, 60, FONDO - 1, FONDO + 1.5, 6, 37.5, 1)
    m -= caja(61.2, 78.7, FONDO - .8, FONDO + 5, 20.6, 24.7, .3) + caja(65.7, 74.2, FONDO - 7, FONDO + 5, 21.1, 24.2, .3)     # USB-C
    m += caja(67.6, 72.3, FONDO - 7.1, FONDO - 1.2, 22.2, 23.1, .2)
    z0, z1 = ALTURA
    for c in VIAS.values():
        m += al_frente(mf.Manifold.extrude(mf.CrossSection.square((2 * MEDIO - 6, z1 - z0 - 6), True).offset(3, mf.JoinType.Round, quality=32), 8.5), c, (z0 + z1) / 2, FONDO + .5)
        m -= al_frente(mf.Manifold.extrude(mf.CrossSection.square((2 * MEDIO - 6.4, z1 - z0 - 6.4), True).offset(1.7, mf.JoinType.Round, quality=32), 12), c, (z0 + z1) / 2, FONDO + 1.6)
        m += caja(c - 1.6, c + 1.6, FONDO + 1, FONDO + 6.5, z1 - .2, z1 + 1.8, .3)
        m += une([caja(c + (k - (n - 1) / 2) * 3 - .5, c + (k - (n - 1) / 2) * 3 + .5, FONDO + 1, FONDO + 7.6, z - .5, z + .5, .1) for z, n in ((15.6, 9), (20.2, 8), (24.8, 8), (29.4, 9)) for k in range(n)])
    x, z = ESPIGA
    m += al_frente(cil(9.5, 1.6, n=64), x, z, FONDO + 1.4) + al_frente(cil(7.5, 2.2, 7, 64), x, z, FONDO + 2.9)
    m += al_frente(cil(1.9, 13.5, n=32) + une([cil(2.45, 2.6, 1.9, 32).translate((0, 0, h)) for h in (4.6, 7.6, 10.7)]), x, z, FONDO + 4.9) - al_frente(cil(1.1, 40, n=20), x, z, FONDO + 1)
    return pon(m)


def enchufe(c):
    """Enchufe del mazo, con su goma, y su traba deslizante por debajo."""
    z0, z1 = ALTURA
    c = VIAS[c]
    m = caja(c - MEDIO + 1.7, c + MEDIO - 1.7, FONDO + 7.8, FONDO + 9.6, z0 + 1.7, z1 - 1.7, 1) + caja(c - MEDIO - .9, c + MEDIO + .9, FONDO + 9.05, FONDO + 26, z0 - .8, z1 + .8, 2)
    m += une([caja(c - MEDIO + 3 + k * 6, c - MEDIO + 5 + k * 6, FONDO + 12, FONDO + 25, z0 - 1.3, z1 + 1.3, .4) for k in range(6)]) + caja(c - 4, c + 4, FONDO + 4, FONDO + 20, z1 + 2, z1 + 3.4, .5) + caja(c - 4, c + 4, FONDO + 10, FONDO + 20, z1, z1 + 3.4, .5)
    m += caja(c - 11, c + 11, FONDO + 25.9, FONDO + 34.5, z0 + 3, z1 - 3, 3)
    traba = caja(c - 12, c + 12, FONDO + 9.5, FONDO + 20, z0 - 3.2, z0 - 1.35, .5)
    return pon(m), pon(traba)


def reles():
    """Relé principal, de la bomba y del ventilador, y seis fusibles de cuchilla."""
    x, y, z = -125.0, -568.0, TABLA
    m = caja(x, x + 132, y, y + 50, z, z + 14, 4) + caja(x - 12, x + 144, y + 14, y + 36, z, z + 4, 4)
    m -= une([cil(2.8, 20, n=32).translate((a, y + 25, z - 5)) for a in (x - 6, x + 138)])
    m += une([caja(x + 3 + 31 * i, x + 31 + 31 * i, y + 11, y + 39, z + 13.9, z + 39, 2) + caja(x + 7 + 31 * i, x + 27 + 31 * i, y + 15, y + 35, z + 38.9, z + 39.6, 1) for i in range(3)])
    sitio = [(x + 97 + 17 * (i % 2), y + 6 + 14 * (i // 2)) for i in range(6)]
    m += une([caja(a - 1, a + 15, b - 1.5, b + 8, z + 13.9, z + 18, 1) for a, b in sitio])
    f = une([caja(a, a + 14, b + .8, b + 5.7, z + 18.05, z + 27, .8) - caja(a + 4, a + 10, b, b + 1.3, z + 21, z + 24, .2) for a, b in sitio])
    return m, f


def ecu(cara):
    """`cara`: y de la pared del pleno en PLENO."""
    p = {"computadora": computadora()}
    (p["conector_computadora"], a), (p["conector_ecu_c"], b) = enchufe("A"), enchufe("C")
    p["trabas_ecu"] = a + b
    p["caja_reles"], p["fusibles"] = reles()
    p["rotulo_ecu"] = pon(caja(-32.5, 33.5, 60, 66.4, BAJO - .39, BAJO - .05, 1.6) + rotulo("NEXUS S3", 9, 1.4, 58, 48, BAJO - .39, BAJO - .05))
    px, pz = PLENO
    x, y, z = X0 + ESPIGA[0], Y0 + FONDO, Z0 + ESPIGA[1]
    tubo = manguera([(x, y + 8, z), (x, y + 12, z), (x, y + 17, z), (x - 2, y + 32, z + 1), (-116, -334, -285), (-150, -346, -270), (-285, -390, -240), (-336, -378, -100), (-336, -368, 100), (-290, -366, 300), (-200, -368, pz - 10), (px - 14, -362, pz), (px, cara - 18, pz), (px, cara - 5, pz)], 3.6, 14, 10)
    p["toma_vacio"] = tubo - barra_y(2.5, y - 1, y + 19, x, z) - barra_y(2.5, cara - 14, cara, px, pz) - barra_y(6, cara - 5, cara, px, pz)
    # con su espiga en la misma pieza: 3D Builds admite 512 archivos y son dos por pieza
    p["toma_vacio"] += barra_y(2.4, cara - 13, cara + 3, px, pz) + barra_y(5.5, cara - 4, cara - .05, px, pz, 6)
    return p


def barra_y(r, y1, y2, x, z, n=32):
    return cil(r, y2 - y1, n=n).rotate((-90, 0, 0)).translate((x, y1, z))


if __name__ == "__main__":
    p = ecu(-300.0)
    b = p["computadora"].bounding_box()
    assert abs(b[3] - b[0] - 196) < .1 and abs(b[4] - b[1] - 147.9) < .2 and abs(b[5] - b[2] - 39.6) < .1, b
    for n, m in p.items():
        assert m.status() == mf.Error.NoError and m.volume() > 50, n
    L = list(p.items())
    for i, (a, m) in enumerate(L):
        for c, k in L[i + 1:]:
            assert (m ^ k).volume() < 1, (a, c, round((m ^ k).volume()))
    print("bien:", {n: (len(m.decompose()), [round(q) for q in m.bounding_box()]) for n, m in L})
