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
from motor_6g72_fundido import cil, hacia_x
from tren_6g72 import barra, une

NIVEL = -85.7                                          # superficie del aceite: los 4,0 l del cárter; los otros 0,3 van en el filtro (manual)
RESERVA = (-430, -355, 470, 550, -60, 90)              # caja del depósito de reserva


def aceite():
    """El aceite que cabe en el cárter hasta NIVEL."""
    p, colador = cub.carter()[0], cub.colador()[0]["colador"][0]
    carter = p["carter"][0] + p["tapon_carter"][0] + cu.a_lo_largo(cil(7.6, 7).translate((0, 0, -7)), cub.TAPON + cub.D_TAPON * 4, cub.D_TAPON)     # la holgura de la rosca, cerrada
    macizo = carter.hull()

    def hasta(z):
        """Lo que queda dentro de la chapa por debajo de z."""
        s = mf.Manifold.cube((432, 200, 300)).translate((-228, -100, z - 300)) - carter
        dentro = [k for k in s.decompose() if k.bounding_box()[2] > -204 and k.volume() > 1e4]      # el trozo de fuera llega al fondo del corte
        return une(dentro)
    s = hasta(NIVEL) - colador
    assert (s - macizo).volume() < 100, "el aceite se sale del cárter"
    return s.simplify(0.05)


def reserva():
    """Botella con mirilla en el frente, tapa, pata y manguera de rebose desde el tapón del radiador."""
    x1, x2, y1, y2, z1, z2 = RESERVA
    bot = e.caja(x1, x2, y1, y2, z1, z2, 10) - e.caja(x1 + 3, x2 - 3, y1 + 3, y2 - 3, z1 + 3, z2 - 3, 8)
    bot -= e.caja(x1 - 5, x1 + 5, y1 + 30, y1 + 50, z1 + 15, z2 - 20, 1.5)                            # mirilla hacia el frente del motor
    xm, ym = (x1 + x2) / 2, (y1 + y2) / 2
    bot += cil(20, 14, n=64).translate((xm, ym, z2 - 0.05)) + une([mf.Manifold.cube((1.2, 14, 2)).translate((x1 - 1.1, y1 + 51, z)) for z in (z1 + 40, z2 - 40)])
    bot += e.caja(xm - 20, xm + 20, ym - 15, ym + 15, e.TABLA, z1 + 1, 3)
    man = e.manguera([(e.TAPON_R - 20, 510, 173.6), (e.TAPON_R - 44, 510, 174), (-260, 506, 184), (-330, 498, 184), (xm + 14, ym - 28, 150), (xm + 14, ym - 28, z2 - 10)], 4.5, 16, 8)
    man -= e.radiador()[0]["radiador"]
    return bot - man, man, e.caja(x1 + 3.1, x2 - 3.1, y1 + 3.1, y2 - 3.1, z1 + 3.1, z2 - 45, 8)


def presion():
    """El aceite a presión del manual (11E-11): galería principal, bajadas a las bancadas, subida a cada culata, taqués y los cinco apoyos de cada árbol de levas.
    En los apoyos centrales asoma un anillo de aceite a cada lado de la tapa."""
    cabeza = une(cu.cortes(1.3)["aceite"])
    anillo = hacia_x(cil(14.6, 0.8, n=48) - cil(13.0, 3, n=48).translate((0, 0, -1)), 1).trim_by_plane((0, 0, 1), 0.3)
    s = une(b.cortes()["aceite"])
    for l in (1, -1):
        d = cu.distribucion(-l)
        m = cabeza - une([d[n][0] for n in ("taques", "tapones", "arboles", "tornillos", "tornillos_culata")])
        m += une([anillo.translate((x0 + dx, k * cu.LEVA_Y, cu.ALTO)) for x0 in cu.CILINDROS for k in (1, -1) for dx in (-10.4, 9.6)])
        s += cu.montar(m, l)
    s = s - b.guias() - b.tapones_galeria() - b.casquillos() - hacia_x(cil(30.6, 420), 1).translate((-210, 0, 0)) - hacia_x(cil(6, 12), 1).translate((-199.8, 0, b.ENTRADA))      # sin el cigüeñal ni la bomba
    assert max(k.volume() for k in s.decompose()) > 1e5, "el circuito de aceite está cortado"
    return une([k for k in s.decompose() if k.volume() > 20 and (k.volume() > 1e5 or abs(k.bounding_box()[0]) < 184)]).simplify(0.03)     # sin lo que queda delante de los tapones


def recorrido():
    """Líneas por donde corre el aceite, en los ejes del motor. Del colador a la galería principal es aproximado; lo demás sigue los taladros."""
    g = b.GALERIA
    sale = [(-90, -2, -178), (-122, -7, -121), (-193, -27, -106), (-196, -28, -60), (-212, 40, 10), (-230, 140, 20), (-233, 136, -60), (-225, 125, 35), (-195, 40, 60), (-190, 0, b.ENTRADA), (-185, 0, g)]
    lineas = [sale + [(180, 0, g)]] + [[(x0, 0, g), (x0, 0, 30)] for x0 in b.BANCADAS]
    for l in (1, -1):
        t = np.array(b.matriz(l), float)
        t[:, 3] += t[:, 2] * (b.CULATA + b.JUNTA)
        pon = lambda q: [tuple(np.round(t[:, :3] @ np.array(k, float) + t[:, 3], 1).tolist()) for k in q]
        pie = pon([(*cu.SUBIDA, -3)])[0]
        lineas.append([(pie[0], 0, g), pie] + pon([(cu.CRUCE_X, -60, cu.GALERIA_Z)]))
        for k in (1, -1):
            y, z = k * cu.GALERIA_LEVA[k][0], cu.GALERIA_LEVA[k][1]
            lineas.append(pon([(cu.CRUCE_X, -60, cu.GALERIA_Z), (cu.CRUCE_X, k * 27, cu.GALERIA_Z), (177.5, k * 27, cu.GALERIA_Z), (177.5, y, z), (-173, y, z)]))
            lineas.append(pon([(cu.CRUCE_X, k * 27, cu.GALERIA_Z), (-170, k * 27, cu.GALERIA_Z)]))
            for x0 in cu.CILINDROS + (-173.0, 173.0):
                xd = min(cu.DRENAJES, key=lambda q: abs(q - x0))
                abajo = pon([(xd, cu.DRENAJE_Y, -5)])[0]
                # sube al apoyo, moja la leva y cae por el retorno al cárter
                lineas.append(pon([(x0, y, z), (x0, k * cu.LEVA_Y, 97), (x0, k * cu.LEVA_Y, 118), (x0 + 12, k * (cu.LEVA_Y + 13), 132), (x0 + 12, k * (cu.LEVA_Y - 13), 118), (x0 + 12, 45 * k, 82), (xd, cu.DRENAJE_Y, 50)]) +
                              [abajo, tuple(np.round(np.array(abajo) - t[:, 2] * 150, 1).tolist()), (min(abajo[0], 0) - 60, 40 * l, -95)])
    return lineas


def circuito():
    """Líneas por donde corre el anticongelante: radiador, manguera de abajo, termostato, tubo del valle, bomba, bloque, culatas y manguera de arriba. Dentro del bloque y de las culatas, aproximado."""
    _, _, y, z1, z2 = e.RADIADOR
    sube, baja = z2 - 22, z1 + 22
    entra = [(e.BOCA_BAJA, y, baja)] + e.BAJA[::-1] + [(228, 40, 217), (200, 0, 187), (-112, 0, 187), (-160, -11.9, 186.3), (-215, -11.9, 186.3)]
    lineas = [entra, e.ALTA + [(e.BOCA, y, sube)]]
    for l in (1, -1):
        t = np.array(b.matriz(l), float)
        t[:, 3] += t[:, 2] * (b.CULATA + b.JUNTA)
        pon = lambda q: [tuple(np.round(t[:, :3] @ np.array(k, float) + t[:, 3], 1).tolist()) for k in q]
        for lado in (52, -52):
            lineas.append([entra[-1]] + pon([(-170, 0, -45), (-150, lado, -45), (150, lado, -45), (150, lado * 0.5, 30), (185, 0, 40)]) + [e.ALTA[0]])
    for x0 in (260, 120, -40, -200):
        lineas.append([(e.BOCA, y, sube), (x0, y, sube), (x0, y, baja), (e.BOCA_BAJA, y, baja)])
    return [[tuple(float(round(c, 1)) for c in p) for p in li] for li in lineas]


def anticongelante(relleno):
    camisas = une([k for k in b.cortes()["agua_fundida"] if k.volume() > 1e5]) - b.bloque()[0]
    tubo = x.curva([(-184, -11.9, 186.3), (-160, -11.9, 186.3), (-136, -6, 186.6), (-112, 0, 187), (200, 0, 187)], 5)
    valle = e.manguera([tuple(p) for p in tubo], 14.7, 32, 6)
    mangas = une([e.manguera(p, r, 28, 9) for p, r in ((e.ALTA[2:-1], 16.8), (e.BAJA[2:-1], 18.8))])
    r = e.radiador()[0]
    agua = x.piezas("agua")
    mangas -= r["manguera_alta"] + r["manguera_baja"] + r["radiador"] + agua["cuello_agua"][0]
    valle = (valle - agua["tubo_agua"][0]).trim_by_plane((1, 0, 0), -190.5)          # hasta la contratapa: lo demás lo barre el rodete
    limpia = lambda m: une([k for k in m.decompose() if k.volume() > 5e3])
    culatas = max(cu.malla_de(2.2, lambda p: cu.dagua(p) + 0.6, 60).decompose(), key=lambda k: k.volume())      # la camisa de la culata, con 0,6 de holgura
    return cu.montar(culatas, 1), cu.montar(culatas, -1), limpia(camisas), limpia(valle), limpia(mangas), e.agua_radiador(), relleno


def piezas():
    ac = aceite()
    bot, man, relleno = reserva()
    p = {"aceite": ac, "aceite_presion": presion(), "anticongelante": une([m.simplify(0.05) for m in anticongelante(relleno)]), "deposito_reserva": bot, "manguera_reserva": man}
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
