"""Tapas de la correa y embrague del 6G72 DOHC sin turbo.

Uso: python remates_6g72.py   (comprueba las piezas y sus choques entre sí)
Forma de las tapas, de la lámina 11E-55 (modelos desde 1993): dos superiores abombadas con cinco rejillas y una inferior con la boca del cigüeñal cerrada.
Su contorno sale de la propia correa. Embrague: disco de 225 y 20 estrías, dato del usuario; prensa y muelles, estimados.
"""
import math
import sys
from pathlib import Path

import manifold3d as mf
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import frente_6g72 as fr
import poleas_6g72 as q
from cola_6g72 import GUIAS, HOMBRO, ROSCADOS
from cubiertas_6g72 import tapas
from exterior_6g72 import dcuadro, fragua, tor, torneado, une2
from frente_6g72 import choques, contorno
from motor_6g72_fundido import F, cil, dpoligono, dprisma, hacia_x, suave
from tren_6g72 import barra, une

PARTE = 212.0                               # z donde las tapas de arriba se apoyan en la de abajo
FRENTE = {"arriba": -262.0, "abajo": -257.2}    # cara de fuera de cada tapa
FONDO = -206.0
LEVAS = {1: [(227.3, 265.7), (116.4, 329.7)], -1: [(-116.4, 329.7), (-227.3, 265.7)]}


def poligono(s):
    return [tuple(p) for p in max(s.to_polygons(), key=len)]


def contornos():
    c = fr.correa().transform(np.array([[0, 1, 0, 0], [0, 0, 1, 0], [1, 0, 0, 0]], float)).project()
    arriba = {}
    for l in (1, -1):
        lado = c ^ mf.CrossSection.square((400, 400)).translate((0 if l > 0 else -400, PARTE - 14))
        discos = [mf.CrossSection.circle(64, 96).translate(p) for p in LEVAS[l]]
        arriba[l] = une2([lado] + discos).hull().offset(8, mf.JoinType.Round, quality=48).simplify(0.4)
    baja = c ^ mf.CrossSection.square((800, 400)).translate((-400, PARTE + 4 - 400))
    baja = une2([baja, mf.CrossSection.circle(45, 64), mf.CrossSection.square((560, 6)).translate((-280, PARTE - 6))]).hull().offset(8, mf.JoinType.Round, quality=48).simplify(0.4)
    return arriba, baja


def tapas_correa():
    arriba, baja = contornos()
    p, t, sellos = {}, [], []
    e = 2.6
    for l in (1, -1):
        pol = poligono(arriba[l])
        (y1, z1), (y2, z2) = LEVAS[l]
        u = np.array([y2 - y1, z2 - z1]) / math.hypot(y2 - y1, z2 - z1)
        cy, cz = (y1 + y2) / 2, (z1 + z2) / 2
        a, _, c, d = arriba[l].bounds()
        ys = (a - 14, c + 14)
        x1 = FRENTE["arriba"]

        def cuerpo(x, y, z, m=0.0, pol=pol):
            return dprisma(dpoligono(y, z, pol) + m, x, x1 + m, 40, 16 - m)

        def rejas(x, y, z, u=u, cy=cy, cz=cz):
            s, n = (y - cy) * u[0] + (z - cz) * u[1], -(y - cy) * u[1] + (z - cz) * u[0]
            return np.maximum(np.min([dcuadro(s, n - k, 56, 4.2, 4.2) for k in (-30, -15, 0, 15, 30)], axis=0), np.abs(x - x1) - 1.5)
        m = fragua(1.2, ((x1 - 2, FONDO + 4), ys, (PARTE - 4, d + 14)), [(lambda x, y, z: cuerpo(x, y, z), 0.5)],
                   [(lambda x, y, z: cuerpo(x, y, z, e), 0.5), (rejas, 1.2)])
        n = "" if l > 0 else "_2"
        orejas = [(l * 171.9 + l * 37.5, 297.7 + 65), (l * 279, 226)]
        ore = une([barra(9, FONDO - 4, FONDO, y, z, 48) for y, z in orejas])
        quita = [mf.Manifold.cube((200, 800, 200)).translate((-300, -400, PARTE - 200)), mf.Manifold.cube((60, 800, 600)).translate((FONDO, -400, 0)), mf.Manifold.cube((30, 100, 100)).translate((-219, -50, PARTE - 86))]
        m = m + (ore - mf.Manifold.extrude(arriba[l].offset(-1.5), 60).transform(np.array([[0, 0, 1, -250], [1, 0, 0, 0], [0, 1, 0, 0]], float)))
        m -= une(quita + [barra(3.4, -300, 0, y, z, 32) for y, z in orejas] + [barra(6.7, -300, FONDO - 4, y, z, 48) for y, z in orejas])
        p[f"tapa_correa{n}"] = (max(m.decompose(), key=lambda k: k.volume()), set())
        t += [hacia_x(tor(6, 4, 0), -1).translate((FONDO, y, z)) for y, z in orejas]
        borde = mf.Manifold.extrude(arriba[l].offset(0.8) - arriba[l].offset(-3.4), 3).transform(np.array([[0, 0, 1, FONDO + 0.05], [1, 0, 0, 0], [0, 1, 0, 0]], float))
        sellos.append(borde.trim_by_plane((0, 0, 1), PARTE + 1))
    # inferior: placa con el bulto de la bomba, ventana rebajada, boca con labio y ala de arriba
    pol = poligono(baja)
    x1 = FRENTE["abajo"]
    yb, zb, _ = q.BOMBA
    b = baja.bounds()

    def abajo(x, y, z, m=0.0):
        d = dprisma(dpoligono(y, z, pol) + m, x, x1 + m, 40, 9 - m)
        return suave(d, dprisma(np.hypot(y - yb, z - zb + 14) - 38 + m, x, x1 - 4 + m, 40, 6 - m), 5)
    mas = [(abajo, 0.5), (lambda x, y, z: dprisma(np.hypot(y, z) - 47, x, x1 - 1.6, x1 + 6, 0.8), 2),
           (lambda x, y, z: dprisma(np.abs(np.maximum(np.abs(y) - (b[2] - 4), np.abs(z - PARTE + 4) - 3)), x, x1 - 7, FONDO, 1), 1)]
    menos = [(lambda x, y, z: abajo(x, y, z, e), 0.5), (lambda x, y, z: np.maximum(dcuadro(y + 95, z - 128, 30, 26, 6), np.abs(x - x1) - 1.4), 1),
             (lambda x, y, z: np.maximum(np.abs(np.hypot(y - yb, z - zb + 14) - 26) - 2.2, np.abs(x - x1 + 4) - 1.3), 1),
             (lambda x, y, z: np.maximum(dcuadro((y - 84 + z - 120) * 0.707, (z - 120 - y + 84) * 0.707, 13, 13, 3), np.abs(x - x1) - 1.4), 1)]
    m = fragua(1.2, ((x1 - 9, FONDO + 4), (b[0] - 12, b[2] + 12), (b[1] - 12, PARTE + 3)), mas, menos)
    ore = [(l * 233, 150) for l in (1, -1)]
    orejas = une([barra(9, FONDO - 4, FONDO, y, z, 48) for y, z in ore]) - mf.Manifold.extrude(baja.offset(-1.5), 60).transform(np.array([[0, 0, 1, -250], [1, 0, 0, 0], [0, 1, 0, 0]], float))
    m = m + orejas - une([barra(41, -300, -249, n=128), barra(43.5, -252.6, -200, n=128), mf.Manifold.cube((200, 800, 60)).translate((-300, -400, PARTE - 0.1)), mf.Manifold.cube((60, 800, 600)).translate((FONDO, -400, -100)), mf.Manifold.cube((60, 800, 275)).translate((-221, -400, -200)), mf.Manifold.cube((100, 200, 172)).translate((-246, -284, -100)),
                         mf.Manifold.cube((30, 100, 40)).translate((-219, -50, PARTE - 14))] + [barra(9, -222, -200, -154, 78)] + [barra(3.4, -300, 0, y, z, 32) for y, z in ore] + [barra(6.7, -300, FONDO - 4, y, z, 48) for y, z in ore])
    p["tapa_correa_baja"] = (max(m.decompose(), key=lambda k: k.volume()), set())
    t += [hacia_x(tor(6, 4, 0), -1).translate((FONDO, y, z)) for y, z in ore]
    s = mf.Manifold.extrude(baja.offset(0.8) - baja.offset(-3.4), 3).transform(np.array([[0, 0, 1, FONDO + 0.05], [1, 0, 0, 0], [0, 1, 0, 0]], float))
    sellos.append(s.trim_by_plane((0, 0, -1), -PARTE + 1).trim_by_plane((0, 0, 1), 87))
    p["sello_correa"] = (une(sellos) - mf.Manifold.cube((30, 100, 46)).translate((-219, -50, PARTE - 20)), set())
    # chapas traseras, entre las poleas y las culatas
    chapa = une2([arriba[1], arriba[-1]]).offset(-4) - une2([mf.CrossSection.circle(33, 64).translate(c) for l in LEVAS for c in LEVAS[l]])
    chapa -= mf.CrossSection.square((800, 300)).translate((-400, PARTE - 280))
    lobulos = [m.translate((k, 0, 0)) for n, (m, _) in tapas()[0].items() if n.startswith("tapa_valvulas") for k in (-1, 0)]
    p["chapa_correa"] = (mf.Manifold.extrude(chapa, 1.4).transform(np.array([[0, 0, 1, -213.4], [1, 0, 0, 0], [0, 1, 0, 0]], float)) - une(lobulos), set())
    return p, t


# ---------- embrague ----------

def embrague():
    """Disco, prensa, diafragma de 18 dedos y campana de chapa con sus seis tornillos."""
    x0 = F + HOMBRO
    pon = lambda m: hacia_x(m, 1).translate((x0, 0, 0))                    # z de la pieza = x desde la cara de fricción
    forro = lambda z: torneado([(75, z), (112.5, z), (112.5, z + 3.2), (75, z + 3.2)], 160)
    surcos = une([mf.Manifold.cube((60, 1.6, 3)).translate((66, -0.8, -1.8)).rotate((0, 0, 15 * i)) for i in range(24)])
    forros = forro(0.05) + forro(5.0) - surcos - surcos.translate((0, 0, 9.4)) - une([cil(2.6, 20, n=20).translate((r * math.cos(a), r * math.sin(a), -5)) for r in (83, 104) for a in np.radians(np.arange(7.5, 360, 30))])
    disco = torneado([(24, 3.3), (108, 3.3), (108, 4.95), (24, 4.95)], 160) + torneado([(24, 2.0), (66, 2.0), (66, 3.3), (24, 3.3)], 120) + torneado([(24, 4.95), (66, 4.95), (66, 11), (24, 11)], 120)
    cubo = torneado([(11.3, 3), (24, 3), (24, 12), (19, 14), (19, 24), (11.3, 24)], 96) - une([mf.Manifold.cube((13, 1.9, 40), True).translate((6.5, 0, 10)).rotate((0, 0, 18 * i)) for i in range(20)])
    nichos = [mf.Manifold.cube((15, 30, 30), True).translate((46, 0, 6)).rotate((0, 0, 60 * i)) for i in range(6)]
    disco = disco - une(nichos) + cubo
    espiras = []
    for i in range(6):
        s = une([mf.CrossSection.circle(1.5, 14).translate((5.2, 0)).revolve(32).translate((0, 0, -12.5 + 4.1 * k)) for k in range(7)]) + cil(2.2, 28, n=20).translate((0, 0, -14))
        espiras.append(s.rotate((90, 0, 0)).translate((46, 0, 6.6)).rotate((0, 0, 60 * i)))
    prensa = torneado([(72, 8.3), (112.5, 8.3), (112.5, 20), (108, 21), (103, 25), (99, 25), (96, 20), (72, 20)], 160)
    dedos = torneado([(20, 36), (22, 35), (70, 27.8), (106, 25.2), (106, 27.6), (70, 30.2), (22, 37.6), (20, 38.4)], 180)
    dedos -= une([mf.Manifold.cube((56, 2.2, 40)).translate((15, -1.1, 15)).rotate((0, 0, 20 * i)) + cil(5.2, 40, n=32).translate((71, 0, 15)).rotate((0, 0, 20 * i)) for i in range(18)])
    tapa = torneado([(110, 3.25), (135, 3.25), (135, 6.25), (121, 6.25), (118, 9.05), (117.5, 30), (113, 34), (82, 36.5), (79, 34), (79, 32), (82, 33.6), (111, 31), (115, 28), (115, 8.05), (116, 3.25)], 192)
    ventanas = [mf.Manifold.cube((60, 34, 16), True).translate((118, 0, 19)).rotate((0, 0, 60 * i + ROSCADOS[0] + 30)) for i in range(6)]
    huecos = [cil(4.2, 40, n=32).translate((*p, -5)) for p in SUJETA] + [cil(8.6, 30, n=48).translate((*p, 6.25)) for p in SUJETA] + [cil(4.3, 40, n=32).translate((*p, -5)) for p in CENTRA]
    corte = une([mf.Manifold.cube((30, 62, 12), True).translate((143, 0, 4)).rotate((0, 0, 60 * i + ROSCADOS[0] + 30)) for i in range(6)])
    tapa -= une(ventanas + huecos + [corte])
    remaches = une([cil(4.5, 2.4, 3.6, 32).translate((88, 0, 36.2)).rotate((0, 0, 20 * i)) for i in range(18)])
    alto = lambda m: m.warp(lambda v: (v[0], v[1], v[2] if v[2] < 9.05 else 9.05 + 1.3 * (v[2] - 9.05)))      # 47 de alto, de catálogo (45 a 50)
    tapa, prensa, dedos = alto(tapa + remaches - dedos), alto(prensa), alto(dedos)
    t = [pon(tor(8, 3.3, 12).translate((*p, 3.0))) for p in SUJETA]
    return {"disco_embrague": (pon(disco), set()), "forros_embrague": (pon(forros - disco), set()), "muelles_embrague": (pon(une(espiras) - disco), set()), "prensa_embrague": (pon(prensa), set()),
            "diafragma": (pon(dedos), set()), "tapa_embrague": (pon(tapa), set())}, t


# hacia_x lleva (x, y, z) a (z, y, -x): el ángulo de la pieza se elige para caer en los agujeros del volante
SUJETA, CENTRA = ([(-123.5 * math.sin(a), 123.5 * math.cos(a)) for a in np.radians(g)] for g in (ROSCADOS, GUIAS))


def piezas():
    p = {}
    for f, n in ((tapas_correa, "tornillos_tapas_correa"), (embrague, "tornillos_embrague")):
        d, t = f()
        p.update(d)
        p[n] = (une(t), set())
    for n, (m, _) in p.items():
        assert m.status() == mf.Error.NoError and m.volume() > 0, n
    return p


PLASTICO = ("mate", "#1c1d1f", 0.5)
MATERIAL = {"tapa_correa": PLASTICO, "tapa_correa_2": PLASTICO, "tapa_correa_baja": PLASTICO, "sello_correa": ("goma", "#0f0f10", 0.75), "chapa_correa": ("acero", "#4a4846", 0.5), "disco_embrague": ("acero", "#8d8a83", 0.35),
            "forros_embrague": ("mate", "#5d4a35", 0.8), "muelles_embrague": ("acero", "#3f5a78", 0.35), "prensa_embrague": ("acero", "#6f6c68", 0.4), "diafragma": ("acero", "#55524e", 0.35), "tapa_embrague": ("acero", "#7a766f", 0.4),
            "tornillos_tapas_correa": ("acero", "#a9a69f", 0.35), "tornillos_embrague": ("acero", "#a9a69f", 0.35)}


if __name__ == "__main__":
    _p = piezas()
    for _n, (_m, _) in _p.items():
        print(_n, _m.num_tri(), "triángulos", round(_m.volume() / 1000, 1), "cm3", len(_m.decompose()), [round(v) for v in _m.bounding_box()], flush=True)
    for _c in choques(_p):
        print("CHOQUE", *_c, flush=True)
