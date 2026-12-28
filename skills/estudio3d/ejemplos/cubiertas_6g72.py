"""Cubiertas del 6G72 DOHC: cárter con colador, tapón y tornillos, y tapas de válvulas.

Uso: python cubiertas_6g72.py [carpeta] [muestras]
Ejes, los del motor (ver tren_6g72.py); las tapas de válvulas se modelan en los de la culata y las monta cu.montar.
Medido en los cortes 11E-6 y 11E-7 del manual: perfil, fondo y ancho del cárter, colador y alto de las tapas. De la lámina 11E-55 y de fotos del usuario: forma de las tapas.
Dato del usuario, de catálogo: tapón M14x1,5, tornillos de tapa M6 y tapón de aceite de 63.
De una foto del cárter desde arriba: boca, nervios y desagües del deflector. Estimado: grosores de chapa, acanaladuras y altura del deflector.
"""
import math
import sys
from pathlib import Path

import manifold3d as mf
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import motor_6g72_fundido as b
import culata_6g72 as cu
from culata_6g72 import ALTO, LEVA_Y, TAPA, a_lo_largo, perno
from frente_6g72 import CARTER_FRENTE, CHUPON, choques, fundida, mecaniza, seccion, tornillo
from motor_6g72_fundido import CILINDROS, F, FALDON, TORNILLOS_CARTER, cil, dcaja, dpoligono, dprisma, dtrazo, hacia_x, rosca, suave
from tren_6g72 import barra, une

CHAPA = 2.2
# perfil de lado (x, z), del corte 11E-6: hondo delante, bajo detrás
PERFIL = [(-208.5, 30), (-208.5, -90), (-222, -101), (-222, -160), (-216, -178), (-200, -191), (-180, -196), (-120, -200), (-52, -194), (-35, -180), (19, -101), (150, -93), (188, -88), (203, -72), (203, 30)]
TAPON, CAMPANA = np.array([-150.0, 88.0, -180.0]), (-104.0, -2.0)
D_TAPON = np.array([0, math.cos(math.pi / 6), -0.5])                     # mira hacia fuera, 30 grados abajo (11E-7)
BAJO_CARTER = [(x, y) for x in TORNILLOS_CARTER for y in (-104, 104)] + CARTER_FRENTE + [(F + 8, -71), (F + 8, 71)]


# ---------- cárter ----------

def carter():
    xc, yc = CAMPANA

    def solido(x, y, z):
        w = 95 - np.where(y > 0, 2.5, 8.5) * np.clip((-104 - z) / 5, 0, 1)      # escalón a media altura, mayor hacia el salpicadero (11E-7)
        for x0 in (-170, -120, -70, -20, 60, 120, 170):                     # acanaladuras de la chapa
            w = w - 2.2 * np.exp(-((x - x0) / 7) ** 2) * np.clip((-22 - z) / 10, 0, 1)
        s = dprisma(dpoligono(x, z, PERFIL), y * 95 / w, -95, 95, 16)
        hunde = lambda d: 2.2 * np.clip(0.5 - d / 5, 0, 1)
        s = s + 0.6 * hunde(np.hypot(x - xc, y - yc) - 33) * (z < -170)            # hundido del fondo, centrado con la campana (foto)
        for xb in (72, 122, 170):                                           # recuadros del piso bajo
            for yb in (-52, 0, 52):
                s = s + hunde(dcaja((x, y, 0 * z), (xb, yb, 0), (19, 21, 9), 5)) * (z < -70)
        for yb in (-60, -30, 0, 30, 60):                                    # nervios de la rampa
            s = s - 2.2 * np.exp(-((y - yb) / 6) ** 2) * np.clip((-108 - z) / 8, 0, 1) * np.clip((z + 176) / 8, 0, 1) * np.clip((x + 60) / 12, 0, 1)
        return s

    def f(x, y, z):
        s = solido(x, y, z)
        s = np.maximum(s, -dcaja((x, y, z), (-207, 61, -30), (16, 22, 34), 6))      # hueco del tapón de la válvula de alivio
        for xb, yb in BAJO_CARTER[-4:]:                                     # rebajes de las cabezas de delante y de detrás
            s = np.maximum(s, -np.maximum(np.hypot(np.maximum(-np.sign(xb) * (x - xb), 0), y - yb) - 9.5, -45 - z))
        d = np.maximum(s, -(s + CHAPA))
        # deflector que frena el aceite
        t = np.clip((xc - x) / 75, 0, 1)                                    # boca en gota: redonda en la campana y estrecha hacia el tubo (foto desde arriba)
        placa = np.maximum(s + 1, 45 - 24 * t - np.hypot(x - xc + 90 * t, y - yc + 24 * t))
        nervio = np.minimum(np.hypot(x + 20, np.maximum(np.abs(y + 5) - 52, 0)), np.hypot(x + 176, np.maximum(np.abs(y - 36) - 12, 0)))
        for xr, yr, g in ((-164, 74, 0.6), (-8, 70, -0.6), (-4, -68, 0.6), (-172, -72, -0.6)):      # desagües de las cuatro esquinas
            placa = np.maximum(placa, 4 - np.hypot(np.maximum(np.abs((x - xr) * math.cos(g) + (y - yr) * math.sin(g)) - 9, 0), (y - yr) * math.cos(g) - (x - xr) * math.sin(g)))
        d = np.minimum(d, np.maximum(np.abs(z + 111 - 3 * np.clip((6 - nervio) / 3, 0, 1)) - 1.0, placa))
        p = (y - TAPON[1]) * D_TAPON[1] + (z - TAPON[2]) * D_TAPON[2]               # refuerzo del tapón de vaciado
        r = np.sqrt((x - TAPON[0]) ** 2 + ((y - TAPON[1]) * D_TAPON[2] - (z - TAPON[2]) * D_TAPON[1]) ** 2)
        return suave(d, dprisma(r - 13, p, -7, 4, 1.5), 3)
    m = fundida(1.1, ((-227, 208), (-104, 104), (-206, 2)), f)
    borde = mf.CrossSection.square((420, 226), True).translate((-7, 0)).offset(-14, mf.JoinType.Miter).offset(14, mf.JoinType.Round, quality=64)
    dentro = mf.CrossSection.square((406, 188), True).translate((-1.5, 0)).offset(-14, mf.JoinType.Miter).offset(14, mf.JoinType.Round, quality=64)
    brida = mf.Manifold.extrude(borde - dentro, CHAPA).translate((0, 0, FALDON - 0.05 - CHAPA))
    brida += mf.Manifold.cube((24, 226, CHAPA)).translate((-217, -113, FALDON - 0.05 - CHAPA)) ^ mf.Manifold.extrude(borde, 60).translate((0, 0, -40))
    brida += mf.Manifold.cube((14, 188, CHAPA)).translate((189, -94, FALDON - 0.05 - CHAPA))
    corte = [mf.Manifold.cube((600, 400, 60)).translate((-300, -200, FALDON - 0.05)), barra(57.3, -240, -189, n=192), barra(60.7, 186, 240, n=192),
             cil(13.5, 40).translate((-207, 58, -40)), a_lo_largo(cil(12, 20, n=64), TAPON + D_TAPON * 4, D_TAPON), a_lo_largo(rosca(14, 1.5, 20), TAPON + D_TAPON * 4, D_TAPON)]
    corte.append(mf.Manifold.cube((20, 38.6, 40)).translate((-208, 42.4, -36.3)))              # ahí cierra la propia caja de la bomba de aceite
    corte += [cil(3.4, 20, n=32).translate((x, y, FALDON - 12)) for x, y in BAJO_CARTER]
    cuerpo = m.trim_by_plane((0, 0, -1), -(FALDON - 0.05)) + brida
    cuerpo, crudo = mecaniza(cuerpo.as_original(), corte)
    tapon = a_lo_largo(cil(11, 1.6, n=64).translate((0, 0, 0.02)) + cil(10.5, 2, n=64).translate((0, 0, 1.6)) + mf.Manifold.extrude(mf.CrossSection.circle(17 / math.sqrt(3), 6), 8).translate((0, 0, 3.5)) + perno(14, 1.5, 20, 0.05, -11), TAPON + D_TAPON * 4, D_TAPON)
    vertical = lambda x, y: tornillo(6, 0, 0, -CHAPA - 0.05, 9 if x < -200 or x > F else 12, 0).rotate((0, -90, 0)).translate((x, y, FALDON))
    return {"carter": (cuerpo, set()), "tapon_carter": (tapon, set())}, [vertical(x, y) for x, y in BAJO_CARTER]


def colador():
    (cx, cy, cz), (xc, yc) = CHUPON, CAMPANA
    eje = [(cx, cy, cz - 3), (cx + 1, cy, cz - 20), (-193, -27, -106), (-178, -24, -115), (-150, -15, -119), (-122, -7, -121), (-100, -3, -130), (-91, yc, -146), (-88, yc, -172)]
    grueso = (0, 0, 1, 2, 2, 2, 2, 2, 2)                                     # el tubo pasa de 19 a 23 al alejarse de la bomba (11E-6 y 11E-7)
    tubo = lambda r, p: une([mf.Manifold.batch_hull([mf.Manifold.sphere(r + g, 40).translate(u), mf.Manifold.sphere(r + h, 40).translate(v)]) for u, v, g, h in zip(p, p[1:], grueso, grueso[1:])])
    brida = mf.CrossSection.batch_hull([mf.CrossSection.circle(12.5, 64)] + [mf.CrossSection.circle(7.5, 40).translate((0, s * 19)) for s in (-1, 1)]) ^ mf.CrossSection.square((13.6, 80), True)
    campana = seccion([(9.5, -160), (11.5, -160), (14, -168), (24, -175), (42, -180), (44, -182), (44, -186), (41.5, -186), (41.5, -182.5), (23, -177.5), (12, -170), (9.5, -164)]).revolve(128)
    ladea = lambda m: m.translate((0, 0, 184)).rotate((0, -4.5, 0)).translate((xc, yc, -186.5))                 # la campana baja hacia delante (11E-6)
    campana = ladea(campana - cil(12.2, 12, n=64).translate((0, 0, -171)) + cil(24, 1.6, n=96).translate((0, 0, -177.5)) + cil(12.2, 1.6, n=64).translate((0, 0, -171.5)))
    m = tubo(9.5, eje).trim_by_plane((0, 0, -1), 70.05) + mf.Manifold.extrude(brida, 4).translate((cx, cy, cz - 4.05)) + campana
    m -= tubo(7.6, [(cx, cy, cz + 20)] + eje[1:-1] + [(-87.5, yc, -182)]) + une([cil(4.3, 20, n=32).translate((cx, cy + s * 19, cz - 12)) for s in (-1, 1)])
    malla = cil(41.6, 0.8, n=96) - une([mf.Manifold.cube((2.6, 2.6, 3), True).translate((4 * i, 4 * j, 0.4)) for i in range(-10, 11) for j in range(-10, 11) if math.hypot(i, j) < 9.6])
    m += ladea(malla.translate((0, 0, -185.6)))
    return {"colador": (m, set())}, [tornillo(8, 0, 0, -4.1, 14, 0).rotate((0, -90, 0)).translate((cx, cy + s * 19, cz)) for s in (-1, 1)]


# ---------- tapas de válvulas (ejes de la culata) ----------

LLENADO = (-95.0, 64.0)                    # x, y de la boca de aceite, solo en la bancada derecha (11E-6)
# salidas de vapores, en ejes de la culata: la oreja del extremo +x mira al valle y lleva la PCV en la tapa derecha y la manguera cruzada en la izquierda (foto);
# en el otro extremo la derecha recibe la cruzada y la izquierda da el respiradero a la manguera de aire
OREJA_TAPA, CRUCE, RESPIRO = (207.0, -63.0, 167.0), (-182.0, -104.0, 158.0), (-64.0, 165.0)
# mitad de cada tapa (lado, alto), de 11E-7 y 11E-6: la delantera es 12 mm más alta; la trasera va achaflanada hacia el valle, bajo el pleno
LOMO_TAPA = {True: [(97, 118), (96.5, 160), (91, 180), (80, 190), (50, 191), (41, 185), (35, 170), (27, 148), (26, 118)],
             False: [(97, 118), (95.5, 160), (89, 175), (83, 179), (40, 179), (34, 172), (28, 148), (27, 118)]}
VALLE_TAPA = [(97, 118), (95.5, 146), (92, 162), (86, 169), (70, 179), (40, 179), (34, 172), (28, 148), (27, 118)]
ALTO_TAPA = 191.0


def letras(texto, alto, ancho=1.0):
    """Rótulo centrado, de `alto` mm, con la letra que trae Pillow; `ancho` la ensancha."""
    from PIL import Image, ImageDraw, ImageFont
    from skimage.measure import find_contours
    im = Image.new("L", (160 * len(texto), 300))
    ImageDraw.Draw(im).text((40, 40), texto, fill=255, font=ImageFont.load_default(160), stroke_width=5)
    c = [k[:-1, ::-1] * (1, -1) for k in find_contours(np.asarray(im, float), 127)]
    todo = np.vstack(c)
    medio, h = (todo.max(0) + todo.min(0)) / 2, np.ptp(todo[:, 1])
    area = lambda k: np.sum(k[:, 0] * np.roll(k[:, 1], -1) - k[:, 1] * np.roll(k[:, 0], -1))
    c = [k if area(c[0]) > 0 else k[::-1] for k in c]                      # el primero, el más alto, es un borde de fuera
    return mf.CrossSection([((k - medio) * alto / h).tolist() for k in c]).scale((ancho, 1)).simplify(0.04)


def tapa_valvulas(llenado):
    base = ALTO + 1.0

    def f(x, y, z):
        s = dprisma(np.where(y > 0, dpoligono(np.abs(y), z, LOMO_TAPA[llenado]), dpoligono(np.abs(y), z, LOMO_TAPA[True] if llenado else VALLE_TAPA)) + 1.5 * np.exp(-((np.abs(x) - 54) / 5) ** 2) * (z > 165), x, -192.3, 192.3, 6)      # los dos lomos
        s = -suave(-s, np.maximum((x if llenado else -x) + 172, 168 - z), 4)                  # hombro de delante, donde se sujeta la tapa de la correa (11E-6)
        s = suave(s, dcaja((x, y, z), (0, 0, 130), (189, 50, 19), 4), 8)                            # canal de las bujías
        for c in CILINDROS:
            s = suave(s, dprisma(np.hypot(x - c, y) - 20.5, z, 118, 157, 2), 6)
            s = suave(s, dcaja((x, y, z), (c + 20, -36, 148), (24, 9.5, 14), 3), 4)                 # escalón junto a la admisión (foto)
            s = suave(s, dprisma(np.hypot(x - c - 31, y - 9) - 8, z, 140, 151, 1), 4)               # apoyo con tornillo al lado de cada bujía (foto)
        if llenado:
            s = suave(s, dprisma(np.hypot(x - LLENADO[0], y - LLENADO[1]) - 25, z, 150, ALTO_TAPA + 7, 2), 6)
        for y0, x0 in TAPA:
            y0 = y0 - np.sign(y0) * 2
            t = np.sign(y0) * (y - y0) if y0 else np.sign(x0) * (x - x0)     # bolsillo abierto hacia fuera
            u = np.hypot(np.maximum(-t, 0), (x - x0) if y0 else y)
            s = np.maximum(s, -np.maximum(u - 7.9, base + 7 - z))
        d = np.maximum(s, -(s + 3.2))
        for y0, x0 in TAPA:
            d = suave(d, dprisma(np.hypot(x - x0, y - y0 + np.sign(y0) * 2) - 7.4, z, 118, base + 7, 0.5), 2)
        for c in CILINDROS:
            d = suave(d, dprisma(np.hypot(x - c, y) - 20.5, z, 118, 157, 1), 2)
            d = suave(d, dprisma(np.hypot(x - c - 31, y - 9) - 7, z, 134, 151, 1), 2)
        return d
    m = fundida(1.1, ((-198, 198), (-102, 102), (116, 203)), f)
    corte = [mf.Manifold.cube((500, 300, 60)).translate((-250, -150, base - 60))]
    corte += [cil(15, 80).translate((c, 0, 100)) for c in CILINDROS] + [cil(3.4, 60, n=32).translate((x, y - np.sign(y) * 2, 110)) for y, x in TAPA]
    for s in (-1, 1):
        for l in (-1, 1):                                                 # arcos sobre las tapas de los extremos, y paso de los lóbulos
            corte.append(hacia_x(cil(24.6, 60), 1).translate((s * 219 - 30, l * LEVA_Y, ALTO)))
            corte.append(barra(24.6, *sorted((s * 171, s * 260)), l * LEVA_Y, ALTO))
            corte.append(mf.Manifold.cube((26, 54.4, 28), True).translate((s * 185, l * LEVA_Y, ALTO)))
            corte.append(mf.Manifold.cube((26, 20.8, 48.4), True).translate((s * 185, l * LEVA_Y, ALTO)))
    corte += [cil(7.9, 60, n=48).translate((x, y - np.sign(y) * 2, base + 7)) for y, x in TAPA]
    corte += [barra(22.4, c + k * 19.5 - 8, c + k * 19.5 + 8, l * LEVA_Y, ALTO) for c in CILINDROS for k in (-1, 1) for l in (-1, 1)]
    corte += [rosca(6, 1, 14).translate((c + 31, 9, 151)) + cil(8.2, 20).translate((c + 31, 9, 151)) for c in CILINDROS]
    if llenado:
        corte.append(cil(18, 60).translate((*LLENADO, 160)))
    m, crudo = mecaniza(m, corte)
    junta = mf.Manifold.extrude(m.slice(base + 0.3), 0.94).translate((0, 0, ALTO + 0.03))
    return m, crudo, junta


def rotulos():
    """Letras pulidas y tres rombos de la tapa derecha; la izquierda va lisa (fotos)."""
    alza = lambda s, x, y: mf.Manifold.extrude(s.rotate(180).translate((x, y)), 4.2).translate((0, 0, ALTO_TAPA - 1.7))
    v6, resto = letras("V6", 19, 1.25), letras("DOHC 24V", 11.5, 1.35)
    a, c = [k.bounds()[2] - k.bounds()[0] for k in (v6, resto)]
    linea = mf.CrossSection.square((a + c + 6, 1.6)).translate((-a / 2, -10.2))
    x0 = 100 - a / 2                                              # la V empieza hacia el volante y el rótulo acaba antes del tapón
    texto = alza(letras("MITSUBISHI", 14, 1.4), -8, -64) + alza(v6 + resto.translate((a / 2 + 5 + c / 2, -3.7)) + linea, x0, 64)
    rombo = mf.CrossSection([[(0, 0), (4.6, 8), (0, 16), (-4.6, 8)]])
    return cu.montar(texto, 1), cu.montar(alza(une2d([rombo.rotate(g) for g in (0, 120, 240)]).translate((0, -4)), 96, -64), 1)


def une2d(v):
    return mf.CrossSection.batch_boolean(v, mf.OpType.Add)


def tapas():
    from exterior_6g72 import torneado
    p, t = {}, []
    for l in (1, -1):
        m, crudo, junta = tapa_valvulas(l > 0)
        xo, yo, zo = OREJA_TAPA
        al_valle = lambda q, x, y, z: q.rotate((90, 0, 0)).translate((x, y, z))
        espiga = lambda: torneado([(0, -3), (5.2, -3), (5.2, 14), (5.8, 15), (5.8, 17), (4.8, 20), (0, 20)], 48)        # para manguera de 10 mm
        m += al_valle(cil(9.5, 18, n=64), *OREJA_TAPA).translate((0, 18, 0)) + barra(8.5, 190, xo, yo + 9, zo, 64)
        m -= barra(3.8, 178, xo, yo + 9, zo, 40)
        if l > 0:
            m -= al_valle(cil(4.4, 14, n=48), xo, yo + 13, zo)                                            # rosca de la PCV
            m += al_valle(cil(8, 14, n=64), CRUCE[0], -90, CRUCE[2]) + al_valle(espiga(), *CRUCE)
            m -= al_valle(cil(3.8, 60, n=40), CRUCE[0], -80, CRUCE[2])
        else:
            m += al_valle(espiga(), *OREJA_TAPA) + barra(9, -196, -190, *RESPIRO, 64) + hacia_x(espiga(), -1).translate((-196, *RESPIRO))
            m -= al_valle(cil(3.8, 60, n=40), xo, yo + 9, zo) + barra(3.8, -230, -180, *RESPIRO, 40)
        n = "" if l > 0 else "_2"
        p[f"tapa_valvulas{n}"] = (cu.montar(m, l), crudo)
        p[f"junta_tapa{n}"] = (cu.montar(junta, l), set())
        t += [cu.montar(tornillo(6, 0, 0, -8.05, 13, 0).rotate((0, 90, 0)).translate((x, y - np.sign(y) * 2, ALTO)), l) for y, x in TAPA]
        t += [cu.montar(tornillo(6, 0, 0, 0, 10, 0).rotate((0, 90, 0)).translate((c + 31, 9, 151.02)), l) for c in CILINDROS]
    p["letras_tapa"], p["emblema_tapa"] = [(m - p["tapa_valvulas"][0], set()) for m in rotulos()]
    tapon = cil(34.5, 9, 33, n=96) - cil(30.5, 5, n=96).translate((0, 0, -1)) + cil(17.6, 16, n=64).translate((0, 0, -10)) + mf.Manifold.cube((50, 9, 9), True).translate((0, 0, 11))
    p["tapon_aceite"] = (cu.montar(tapon.translate((*LLENADO, ALTO_TAPA + 7.1)), 1), set())
    return p, t


def piezas():
    p, t = {}, []
    for f in (carter, colador, tapas):
        d, k = f()
        p.update(d)
        t += k
    p["tornillos_cubiertas"] = (une(t), set())
    for n, (m, _) in p.items():
        assert m.status() == mf.Error.NoError and m.volume() > 0, n
    return p


MATERIAL = {"letras_tapa": ("acero", "#d4d3ce", 0.3), "emblema_tapa": ("mate", "#b3121d", 0.4), "carter": ("mate", "#23211f", 0.45), "tapon_carter": ("acero", "#a9a69f", 0.3), "colador": ("acero", "#8d8a83", 0.35), 
            "junta_tapa": ("goma", "#1a1a1c", 0.6), "junta_tapa_2": ("goma", "#1a1a1c", 0.6), "tapon_aceite": ("mate", "#141414", 0.5), "tornillos_cubiertas": ("acero", "#8d8a83", 0.35)}
for _n in ("tapa_valvulas", "tapa_valvulas_2"):
    MATERIAL.update({_n: ("acero", "#8f8d88", 0.4), _n + "*": ("mate", "#3c3d40", 0.42)})


def main(carpeta="salida/cubiertas_6g72", muestras=64):
    carpeta = Path(carpeta)
    carpeta.mkdir(parents=True, exist_ok=True)
    p = piezas()
    for n, (m, _) in p.items():
        k = m.to_mesh()
        print(n, m.num_tri(), "triángulos", round(m.volume() / 1000, 1), "cm3", len(m.decompose()), flush=True)
        b.guardar_stl(carpeta / f"{n}.stl", k.vert_properties[:, :3], k.tri_verts)
    for c in choques(p):
        print("CHOQUE", *c, flush=True)
    b.VISTAS.update(cubiertas=(-1.0, -0.6, 0.35))
    if int(muestras):
        b.renderizar(b.escena(p, propio=MATERIAL), carpeta, int(muestras), ["cubiertas"])


if __name__ == "__main__":
    main(*sys.argv[1:])
