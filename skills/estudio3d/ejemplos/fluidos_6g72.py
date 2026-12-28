"""Aceite y anticongelante del 6G72, como sólidos que llenan sus huecos, y el depósito de reserva del radiador.

Uso: python fluidos_6g72.py     (imprime litros y choques)
Los huecos salen de las propias piezas: cárter, camisas de agua del bloque, tubo del valle, mangueras y depósitos del radiador.
Estimado: nivel del aceite, colores, y sitio y forma del depósito de reserva. El agua de dentro de las culatas no se dibuja.
"""
import sys
from pathlib import Path

import manifold3d as mf
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import cubiertas_6g72 as cub
import culata_6g72 as cu
import electrico_6g72 as e
import exterior_6g72 as x
import motor_6g72_fundido as b
from motor_6g72_fundido import cil
from tren_6g72 import barra, une

NIVEL = -88.0                                          # superficie del aceite, justo debajo de los contrapesos
D45 = np.array([0, 1, -1]) / 2 ** 0.5                   # hacia donde mira el tapón de vaciado
RESERVA = (-300, -225, -485, -405, -60, 90)            # caja del depósito de reserva


def aceite():
    """El aceite que cabe en el cárter hasta NIVEL."""
    p, colador = cub.carter()[0], cub.colador()[0]["colador"][0]
    carter = p["carter"][0] + p["tapon_carter"][0] + cu.a_lo_largo(cil(7.6, 7).translate((0, 0, -7)), cub.TAPON + D45 * 4, D45)     # la holgura de la rosca, cerrada
    macizo = carter.hull()

    def hasta(z):
        """Lo que queda dentro de la chapa por debajo de z."""
        s = mf.Manifold.cube((416, 200, 300)).translate((-212, -100, z - 300)) - carter
        dentro = [k for k in s.decompose() if k.bounding_box()[2] > -204 and k.volume() > 1e4]      # el trozo de fuera llega al fondo del corte
        return une(dentro)
    s = hasta(NIVEL) - colador
    assert (s - macizo).volume() < 100, "el aceite se sale del cárter"
    return s.simplify(0.05)


def reserva():
    """Botella con mirilla en el frente, tapa, pata y manguera de rebose desde el tapón del radiador."""
    x1, x2, y1, y2, z1, z2 = RESERVA
    bot = e.caja(x1, x2, y1, y2, z1, z2, 10) - e.caja(x1 + 3, x2 - 3, y1 + 3, y2 - 3, z1 + 3, z2 - 3, 8)
    bot -= e.caja(x1 - 5, x1 + 5, -455, -435, z1 + 15, z2 - 20, 1.5)                            # mirilla hacia el frente del motor
    xm, ym = (x1 + x2) / 2, (y1 + y2) / 2
    bot += cil(20, 14, n=64).translate((xm, ym, z2 - 0.05)) + une([mf.Manifold.cube((1.2, 14, 2)).translate((x1 - 1.1, -434, z)) for z in (z1 + 40, z2 - 40)])
    bot += e.caja(xm - 20, xm + 20, ym - 15, ym + 15, e.TABLA, z1 + 1, 3)
    man = e.manguera([(24, -460, 179.5), (34, -470, 196), (-60, -478, 210), (-200, -470, 180), (xm + 14, ym - 28, 130), (xm + 14, ym - 28, z2 - 10)], 4.5, 16, 8)
    man -= e.radiador()[0]["radiador"]
    return bot - man, man, e.caja(x1 + 3.1, x2 - 3.1, y1 + 3.1, y2 - 3.1, z1 + 3.1, z2 - 45, 8)


def anticongelante(relleno):
    camisas = une([k for k in b.cortes()["agua_fundida"] if k.volume() > 1e5]) - b.bloque()[0]
    tubo = x.curva([(-180, -11.9, 186.3), (-160, -11.9, 186.3), (-136, -6, 186.6), (-112, 0, 187), (200, 0, 187)], 5)
    valle = e.manguera([tuple(p) for p in tubo], 14.7, 32, 6)
    mangas = une([e.manguera(p, r, 28, 9) for p, r in ((e.ALTA[2:-1], 16.8), (e.BAJA[2:-1], 18.8))])
    r = e.radiador()[0]
    mangas -= r["manguera_alta"] + r["manguera_baja"] + r["radiador"]
    valle -= x.piezas("agua")["tubo_agua"][0]
    limpia = lambda m: une([k for k in m.decompose() if k.volume() > 5e3])
    return limpia(camisas), limpia(valle), limpia(mangas), e.agua_radiador(), relleno


def piezas():
    ac = aceite()
    bot, man, relleno = reserva()
    p = {"aceite": ac, "anticongelante": une([m.simplify(0.05) for m in anticongelante(relleno)]), "deposito_reserva": bot, "manguera_reserva": man}
    for n, m in p.items():
        assert m.status() == mf.Error.NoError and m.volume() > 0, n
    return p


if __name__ == "__main__":
    from frente_6g72 import choques
    p = piezas()
    print({n: (round(m.volume() / 1e6, 2), m.num_tri(), len(m.decompose())) for n, m in p.items()})
    r = e.piezas("radiador")
    otras = {**r, "carter": cub.carter()[0]["carter"][0], "tubo": x.piezas("agua")["tubo_agua"][0]}
    for c in choques({n: (m, 0) for n, m in p.items()}) + choques({n: (m, 0) for n, m in p.items()}, otras):
        print("CHOQUE", *c)
