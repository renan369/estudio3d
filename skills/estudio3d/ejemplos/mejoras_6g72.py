"""Piezas de potencia del 6G72 en 3D: la página las pone en lugar de las de fábrica cuando se montan en Tune-up.

Uso: python mejoras_6g72.py motor.json salida carpeta_stl...
Formas: fotos de 3SX de los colectores largos, la polea de aluminio y el escape de cuatro salidas (https://www.3sx.com). Levas: Brian Crower BC0141,
266 y 272 grados con 10,19 y 9,68 mm de alzada. Lo demás, estimado; el escape va acortado para caber en el banco."""
import json
import math
import sys
from pathlib import Path

import manifold3d as mf
import numpy as np
import trimesh

import culata_6g72 as cu
import dbw_6g72
import electrico_6g72 as el
import exterior_6g72 as x
import motor_6g72_fundido as b
import poleas_6g72 as po
import tren_6g72 as t
import sl_6g72
import turbo_6g72
from electrico_6g72 import TABLA, barra, caja, cil, en_x, hacia_x, manguera, torneado, une
from pagina_6g72 import malla
from realce_6g72 import guarda, lee, realza

a_lo_largo = x.dirige                      # la de culata_6g72 solo vale en el plano yz
INOX, ALUMINIO = "#b8b3a8", "#c4c6c8"
R_TUBO, PARED = 20.6, 1.65                 # primarios de 41,3 (1 5/8 pulgadas), est.
# lo de fábrica que se quita con cada pieza
QUITA = {
    "colectores": "escape escape_2 protector protector_2 tubos_escape juntas_tubos_escape sondas_lambda tornillos_exterior tornillos_banco".split(),
    "filtro": "caja_filtro filtro_aire patas_filtro".split(),
    "polea": "polea_exterior goma_polea correa_alternador correa_direccion".split(),
    "pistones": ["piston"], "culatas": ["culata"], "inyectores": ["inyectores", "enchufes_inyector"], "escape": [],
    "turbo": "tubos_escape sondas_lambda manguera_aire abrazaderas_aire resonador manguera_respiradero medidor_aire caja_filtro filtro_aire patas_filtro mazo cable_positivo cable_negativo tubos_direccion".split(), "bajos": ["piston"],
    "levas": ["muelle"] + [f"leva{k}_{n}_{s}" for k in ("", "b") for n in ("admision", "escape") for s in ("der", "izq")]}
QUITA["turbo2"] = QUITA["turbo"] + ["compresores_turbo", "rotor_turbo_delantero", "rotor_turbo_trasero"]      # usa el resto del juego de los TD04-09B
QUITA["inyectores2"], QUITA["bomba"] = QUITA["inyectores"], ["bomba_gasolina"]
QUITA |= {"motor34": "ciguenal ciguenal_bruto piston segmentos_piston piston_alto piston_bajo".split(), "bielas": ["biela", "casquillos_biela"], "juntas": "junta aros_junta tornillos".split(), "volante": ["volante"], "embrague": ["tapa_embrague", "diafragma", "forros_embrague"],
          "radiador": ["radiador", "panal_radiador"], "enfriador": ["filtro_aceite"], "nitro": []}
QUITA |= {"embrague2": QUITA["embrague"], "bancada_arp": ["tornillos_bancada"], "correa_fuerte": ["correa"], "proteccion": ["sonda_aceite"]}
QUITA["acelerador"] = "cuerpo_mariposa mariposa disco_mariposa resorte_mariposa sensor_mariposa junta_mariposa tornillos_mariposa caja_ralenti junta_ralenti cera_ralenti aguja_ralenti motor_ralenti alma_acelerador cable_acelerador mangueras_mariposa manguera_aire abrazaderas_aire mazo mazo_turbo empalme_boca abrazaderas_boca".split()      # el soporte del cable se queda atornillado al pleno
BUJIA = 9.0                                # alto de la punta de la bujía sobre la culata, medido en el modelo
CHICA = 62.0 / 75.0                        # radio de la polea chica entre el de fábrica, est.


def colectores():
    """Tres tubos largos por lado, unión de tres a uno y bajada; terminan donde acaban los tubos de fábrica."""
    from frente_6g72 import contorno
    p, sondas = [], []
    for l in (1, -1):
        s = lambda *q: [(a, l * c, d) for a, c, d in q]
        if l > 0:
            X, Y, alto, z1, zs = 4.0, 286.0, 40.0, -62.0, -146.0
            uno = lambda k: s((87, 196, 166), (87, 208, 159), (80, 238, 142), (57, 273, 118), (32, 294, 84), (X + k, Y + 12, alto), (X + k, Y + 12, z1))
            tres = lambda k: s((-129, 196, 166), (-129, 208, 159), (-116, 234, 146), (-84, 263, 128), (-42, 286, 100), (X - k, Y + 12, alto + 8), (X - k, Y + 12, z1))
            dos = s((-21, 196, 166), (-21, 208, 159), (-15, 234, 143), (-2, 256, 108), (X, Y - 23.8, 60), (X, Y - 23.8, z1))
        else:
            X, Y, alto, z1, zs = -2.0, 236.0, 60.0, 12.0, -82.0
            uno = lambda k: s((127, 196, 166), (127, 208, 159), (117, 231, 146), (82, 251, 131), (43, 256, 103), (X + k, Y + 12, alto - 4), (X + k, Y + 12, z1))
            tres = lambda k: s((-89, 196, 166), (-89, 208, 159), (-78, 232, 146), (-52, 251, 130), (-34, 255, 100), (X - k, Y + 12, alto - 4), (X - k, Y + 12, z1))
            dos = s((19, 196, 166), (19, 208, 159), (14, 227, 144), (4, 223, 108), (X, Y - 23.8, 66), (X, Y - 23.8, z1))
        rutas = [uno(20.6), dos, tres(20.6)]
        cono = lambda k: mf.Manifold.batch_hull([cil(R_TUBO - k, 1, n=64).translate((q[-1][0], q[-1][1], z1)) for q in rutas] + [cil(31 - k, 1, n=64).translate((X, l * Y, z1 - 62))])
        baja = lambda r: manguera(s((X, Y, z1 - 58), (X, Y, z1 - 72), (X, Y, min(z1 - 90, -130)), (X + 30, Y, -190), (X + 110, Y, -210), (X + 200, Y, -212), (460, Y, -212)), r, 40, 8)
        X_, u = np.array([X, l * Y, zs]), np.array([-.8, l * .6, 0.0])
        m = une([manguera(q, R_TUBO, 40, 8) for q in rutas]) + cono(0) + baja(31) + a_lo_largo(cil(12, 37, n=48), X_, u)
        # cordones de soldadura
        aro = lambda r, z, a, c: torneado([(r - 1, -2), (r + .9, -1.2), (r + 1.3, 0), (r + .9, 1.2), (r - 1, 2)], 64).translate((a, c, z))
        m += une([aro(R_TUBO, z1, q[-1][0], q[-1][1]) for q in rutas]) + aro(31, z1 - 62, X, l * Y)
        hueco = une([manguera(q, R_TUBO - PARED, 40, 8) for q in rutas]) + cono(PARED) + baja(31 - PARED) + a_lo_largo(cil(9.05, 60, n=48), X_, u)
        # brida de 11 mm, una por culata, con las bocas ovaladas de la foto
        agujeros = une([cu.montar(cil(5.6, 60, n=32).rotate((-90, 0, 0)).translate((a, 60, z0)), l) for a, z0, _ in x.ESPARRAGOS])
        chapa = contorno(lambda Xx, Z: x.dbrida_escape(Xx, Z, 5.5), (-185, 185), (0, 80))
        m += cu.montar(mf.Manifold.extrude(chapa, 11.1).rotate((90, 0, 0)).translate((0, 101, 0)), l)
        m -= hueco + agujeros + une([cu.montar(cil(10.8, 60, n=48).rotate((-90, 0, 0)).translate((a, 101.02, z0)), l) for a, z0, _ in x.ESPARRAGOS])
        m -= cu.montar(caja(-250, 250, 0, 89.9, -100, 150), l) + caja(449.9, 520, l * Y - 60, l * Y + 60, -300, -100)
        p.append(max(m.decompose(), key=lambda k: k.volume()))
        sondas.append(a_lo_largo(torneado([(0, 12), (5, 12), (5, 24), (8.9, 25), (8.9, 37.05), (12, 37.05), (12, 44), (9, 45), (9, 66), (6, 70), (0, 70)]), X_, u))
    return {"colectores_largos": (une(p), INOX, "Colectores largos de escape, de acero inoxidable", 16000), "sondas_colectores": (une(sondas), "#8d8a84", "Sondas de oxígeno, en los colectores", 1500)}


SALIDAS = [(1385.0, y, -205.0) for y in (-88.0, -30.0, 30.0, 88.0)]


def escape():
    """Unión en Y, tramo flexible, catalizador deportivo, silenciador recto y cuatro salidas. Diámetros, estimados: 63 y 76 mm."""
    z = -212.0
    ruta = {1: [(450.1, 286, z), (500, 286, z), (590, 283, z), (655, 240, z), (700, 150, z), (738, 62, z), (775, 30, z)], -1: [(450.1, -236, z), (485, -244, z), (545, -250, z), (610, -247, z), (662, -212, z), (703, -135, z), (740, -60, z), (775, -30, z)]}
    tubo = lambda k: une([manguera(q, 31.8 - k, 40, 8) for q in ruta.values()]) + mf.Manifold.batch_hull([barra(31.8 - k, 768, 776, s * 30, z, 64) for s in (1, -1)] + [barra(38 - k, 835, 836, 0, z, 64)]) + barra(38 - k, 830, 1075, 0, z, 96)
    collar = lambda r, a: hacia_x(torneado([(r - 1, -2), (r + 1, -1.2), (r + 1.4, 0), (r + 1, 1.2), (r - 1, 2)], 96), 1).translate((a, 0, z))
    cuerpo = lambda r1, a, c, r2, k=30: hacia_x(torneado([(0, a), (r1, a), (r2, a + k), (r2, c - k), (r1, c), (0, c)], 128), 1).translate((0, 0, z))
    m = tubo(0) - caja(400, 450.1, -400, 400, -300, -100) + cuerpo(38, 925, 1045, 56) + une([collar(56, a) for a in (958, 1012)] + [collar(38, a) for a in (836, 925, 1045)])
    m += une([barra(35.6, a, a + 14, s * y, z, 64) for a, y, s in ((451, 286, 1), (451, 236, -1))])          # manguitos sobre los tubos que llegan
    # silenciador ovalado, con las tapas engargoladas
    ovalo = lambda dy, dz: mf.CrossSection.batch_hull([mf.CrossSection.circle(dz, 96).translate((s * (dy - dz), z)) for s in (1, -1)])
    m += en_x(ovalo(115, 66), 1062, 1300) + une([en_x(ovalo(118, 69), a, a + 7) for a in (1062, 1293)]) + une([en_x(ovalo(116, 67), a, a + 4) for a in (1110, 1248)])
    # cuatro salidas de doble pared con el labio enrollado
    m += une([barra(24.9, 1299, 1318, y, z, 64) for _, y, _ in SALIDAS])
    m -= tubo(1.6) - caja(1062, 1400, -200, 200, -300, -100) - cuerpo(37, 930, 1040, 54)
    colas = [hacia_x(torneado([(25, 0), (27.2, 0), (28, 20), (28, 82), (28.8, 84), (28.8, 87), (27.5, 88), (25, 86)], 72), 1).rotate((0, -5, 0)).translate((1309, y, z)) for _, y, _ in SALIDAS]
    # tramo flexible: malla trenzada sobre el tubo
    malla_ = hacia_x(torneado([(38.05, 0), (43, 3), (44.5, 12)] + [(44.5 + .9 * (i % 2), 12 + 2.4 * i) for i in range(20)] + [(44.5, 60), (43, 69), (38.05, 72)], 96), 1).translate((845, 0, z))
    malla_ -= une([barra(1, -1, 80, 45.6, 0, 6).rotate((g, 0, 0)).translate((845, 0, z)) for g in range(0, 360, 6)])
    # cunas con goma y el trozo de banco que lo aguanta: solo son del banco
    cunas = une([caja(a, a + 30, -70, 70, TABLA, z - 20, 6) for a in (970, 1170)]) - barra(58, 900, 1050, 0, z, 96) - en_x(ovalo(117.5, 68.5), 1100, 1250)
    banco = caja(660.1, 1430, -330, 330, TABLA - 18, TABLA, 20) + caja(660.1, 720, -330, 330, TABLA - 18, TABLA, 1)
    return {"escape_libre": (une([m]), INOX, "Escape libre: unión, catalizador deportivo y silenciador recto", 12000), "colas_escape": (une(colas) - m, "#dcdcda", "Cuatro salidas de escape, pulidas", 5000),
            "flexible_escape": (malla_, "#8f8c86", "Tramo flexible del escape", 6000), "cunas_escape": (cunas, "#26272a", "Cunas del escape en el banco", 1500), "banco_escape": (banco, None, "Prolongación del tablero del banco", 600)}


def filtro():
    """Filtro cónico de algodón rojo atornillado al medidor de aire, con su pie. Medidas, estimadas."""
    y, z = x.MARIPOSA
    n = 44
    estrella = mf.CrossSection([[((58 if k % 2 else 52) * math.cos(math.pi * k / n), (58 if k % 2 else 52) * math.sin(math.pi * k / n)) for k in range(2 * n)]])
    f = hacia_x(mf.Manifold.extrude(estrella, 118, 0, 0, (.76, .76)), 1).translate((512, y, z))
    goma = hacia_x(torneado([(38.1, 0), (42, 0), (42, 22), (62, 28), (64, 32), (64, 40), (61, 43), (50, 44), (38.1, 44)], 96), 1).translate((474, y, z)) + hacia_x(torneado([(0, 0), (47, 0), (48, 3), (48, 12), (44, 17), (20, 18), (18, 16), (0, 16)], 96), 1).translate((628, y, z))
    goma -= f
    f -= barra(38, 500, 625, y, z)
    placa = caja(452.05, 458, y - 47, y + 47, z - 43, z + 43, 6) + barra(38, 457, 510, y, z, 96) - barra(33, 440, 520, y, z, 96) + une([hacia_x(mf.Manifold.extrude(mf.CrossSection.circle(5.5, 6), 4), 1).translate((458, y + a, z + c)) for a in (-39, 39) for c in (-35, 35)])
    abraza = barra(44.5, 478, 490, y, z, 96) - barra(42.05, 470, 500, y, z, 96) + caja(480, 488, y - 9, y + 9, z + 43, z + 52, 1.5)
    pie = cil(7, z - 46 - TABLA, n=40).translate((466, y - 56, TABLA)) + cil(22, 6, n=64).translate((466, y - 56, TABLA)) + caja(459, 473, y - 63, y + 14, z - 48, z - 37.5, 2) - barra(38.05, 440, 520, y, z, 96)
    return {"filtro_conico": (f, "#a3201c", "Filtro de aire cónico, de algodón", 9000), "goma_filtro_conico": (goma, "#1b1b1d", "Base y tapa de goma del filtro cónico", 4000),
            "adaptador_filtro": (placa + abraza + pie, ALUMINIO, "Adaptador y pie del filtro cónico", 5000)}


def polea():
    """Polea de aluminio de una pieza, sin anillos de goma, y las dos correas más cortas que pide."""
    r, w = 62.0, 42.0
    v = [(r - .5, -274.3), (r + 3.2, -274.3), (r + 3.2, -275.6), (r, -275.7)]
    for i in range(6):
        c = el.frente.PLANO_AC + 8.9 - 3.56 * i
        v += [(r, c + 1.4), (r - 3.4, c), (r, c - 1.4)]
    v += [(r, -298.1), (r + 3.2, -298.2), (r + 3.2, -299.5), (52, -299.5), (50, -297.5), (50, -281), (47, -279), (29, -277), (25.5, -274), (25.5, -266.5), (7.4, -266.5), (7.4, -257.03), (38, -257.03), (38, -253.6), (w + .2, -253.6)]
    v += [k for i in reversed(range(4)) for c in (-266.0 + 3.56 * i,) for k in ((w, c + 1.4), (w - 3, c), (w, c - 1.4))] + [(w + .2, -268.95), (w + 6, -269.2), (w + 6, -271.5), (r - .5, -272.5)]
    m = hacia_x(el.frente.seccion([(a, q + 300) for a, q in v]).revolve(192), 1).translate((-300, 0, 0))
    m -= une([barra(6.5, -300, -240, 38 * math.cos(g), 38 * math.sin(g), 48) for g in np.radians(range(0, 360, 60))]) ^ barra(60, -300, -269.5)
    m = m.rotate((cu.GIRO, 0, 0))
    antes = el.R_CIG, el.R_CIG_DIR
    el.R_CIG, el.R_CIG_DIR = antes[0] * CHICA, antes[1] * w / 50
    c1, c2 = el.alternador()[0]["correa_alternador"], el.direccion()[0]["correa_direccion"]
    el.R_CIG, el.R_CIG_DIR = antes
    gira = dict(tipo="gira", eje=[0, 0, 0], razon=1.0)
    return {"polea_chica": (m, ALUMINIO, "Polea chica del cigüeñal, de aluminio", 12000, gira), "correa_alternador_corta": (c1, "#1c1c1e", "Correa corta del alternador", 5000), "correa_direccion_corta": (c2, "#1c1c1e", "Correa corta de la dirección", 4000)}


def pistones_bajos():
    """Compresión 8: un plato redondo en la corona, del volumen que falta."""
    cc = math.pi * t.DIAMETRO ** 2 / 400 * 2 * t.MANIVELA / 10
    p = t.piston()["pistones"][0]
    techo, falta, r = p.bounding_box()[5], cc / 7 - cc / 9, 37.0
    plato = lambda k: torneado([(0, techo - k), (r - 3, techo - k), (r, techo - k + 3), (r, techo + 5), (0, techo + 5)], 128)
    a, c = 1.0, 9.0
    for _ in range(14):
        k = (a + c) / 2
        a, c = (k, c) if (p.volume() - (p - plato(k)).volume()) / 1000 < falta else (a, k)
    assert c < 8.9, "no cabe el plato"
    m = p - plato(k)
    print(f"plato de {k:.2f} mm, {falta:.2f} cm3: compresión de 10 a 8; quedan {len(m.decompose())} trozo")
    return {"piston_bajo": (m, "#c9c9c6", "Pistón de compresión 8, con plato", 7000, dict(tipo="piston"))}


def pistones():
    """Domo que deja la compresión en 11, con rebajes que dejan 2 mm a las válvulas aun con las levas 266/272, y otro para la bujía."""
    c, cortes = cu.CILINDROS[0], []
    antes = cu.REGLAJE, cu.ALZADA
    cu.REGLAJE, cu.ALZADA = {l: LEVAS[l][0] for l in LEVAS}, {l: LEVAS[l][1] for l in LEVAS}
    pms = t.MANIVELA + t.BIELA - b.CULATA - cu.JUNTA
    for g in range(-44, 45, 4):
        h = t.MANIVELA * math.cos(math.radians(g)) + math.sqrt(t.BIELA ** 2 - (t.MANIVELA * math.sin(math.radians(g))) ** 2) - b.CULATA - cu.JUNTA
        for l in (-1, 1):
            for s in (-1, 1):
                a = cu.asiento(0, s, l) - cu.eje(l) * (cu.alzada(l, 360 + g) + 2)
                cortes.append(cu.a_lo_largo(cil(cu.LADOS[l][1] + 2, 40, n=72), a - np.array([0, 0, h]), cu.eje(l)))
    cu.REGLAJE, cu.ALZADA = antes
    cortes = une(cortes + [mf.Manifold.sphere(9.5, 64).translate((0, 0, BUJIA - pms))])
    lleno = lambda k: t.piston(k)["pistones"][0] - cortes
    cc = math.pi * t.DIAMETRO ** 2 / 400 * 2 * t.MANIVELA / 10
    antes = t.compresion()[0]
    falta, v0 = cc / (antes - 1) - cc / 10, t.piston()["pistones"][0].volume() / 1000
    a, c = 1.0, 15.0
    for _ in range(9):
        k = (a + c) / 2
        a, c = (k, c) if lleno(k).volume() / 1000 - v0 < falta else (a, k)
    assert c < 14.9, "el domo no cabe"
    print(f"domo de {k:.2f} mm, {falta:.2f} cm3: compresión de {antes:.2f} a {1 + cc / (cc / (antes - 1) - (lleno(k).volume() / 1000 - v0)):.2f}")
    # el domo no toca el techo de la cámara
    for y in np.linspace(0, 32, 33):
        z = min(k, (32 - y) * math.tan(cu.ANGULO))
        assert cu.JUNTA + max(0, 34 - y) * math.tan(cu.ANGULO) - z > 2.2, y
    return {"piston_alto": (lleno(k), "#c9c9c6", "Pistón de compresión 11, con domo", 7000, dict(tipo="piston"))}


LEVAS = {-1: ((336.5, 602.5), 10.19), 1: ((117.5, 389.5), 9.68)}      # las mismas de fisica_6g72.js


def levas(viejas):
    """Los cuatro árboles con el perfil nuevo sobre el mismo círculo base, y la tabla de alzadas que mueve válvulas y balancines."""
    base = {l: cu.radio_base(l) for l in (-1, 1)}
    antes = cu.REGLAJE, cu.ALZADA, cu.radio_base
    cu.REGLAJE, cu.ALZADA, cu.radio_base = {l: LEVAS[l][0] for l in LEVAS}, {l: LEVAS[l][1] for l in LEVAS}, base.get
    dis = {l: cu.distribucion(-l)["arboles"][0].decompose() for l in (1, -1)}
    tabla = {str(l): [[round(k, 5) for k in (cu.alzada(l, g), float(cu.balancin(l, cu.alzada(l, g), base[l])[1]))] for g in range(720)] for l in (-1, 1)}
    cu.REGLAJE, cu.ALZADA, cu.radio_base = antes
    p, tornillos = {}, po.piezas()["tornillos_polea"][0].decompose()
    trozo = lambda u, v: caja(*sorted((u, v)), -200, 200, -50, 350, .1)
    for l, l2, yc, zc in po.arboles():
        n = {(1, 1): "escape_der", (1, -1): "admision_der", (-1, -1): "admision_izq", (-1, 1): "escape_izq"}[l, l2]
        ar = next(k for k in dis[l] if np.sign(k.bounding_box()[1] + k.bounding_box()[4]) == l2)
        zona = une([trozo(c + s * 19.5 - 6.5, c + s * 19.5 + 6.5) for c in cu.CILINDROS for s in (-1, 1)] + [trozo(c - (10.5 if abs(c) < 150 else 12), c + (10.5 if abs(c) < 150 else 12)) for c in cu.APOYOS] + [trozo(-l * 179, -l * 260)])
        lleva = lambda m: cu.montar(m, l).translate((0, -yc, -zc))
        medio = lambda k: ((k.bounding_box()[1] + k.bounding_box()[4]) / 2, (k.bounding_box()[2] + k.bounding_box()[5]) / 2)
        tornillo = min(tornillos, key=lambda k: math.dist(medio(k), (yc, zc))).translate((0, -yc, -zc))
        gira = dict(tipo="gira", eje=[0.0, yc, zc], razon=.5, local=True)
        for k, m, color, que in (("", lleva(ar ^ zona) + tornillo, "#d8d5cd", "levas y apoyos"), ("b", lleva(ar - zona), "#3b4654", "parte fundida")):
            v = viejas[f"leva{k}_{n}"]
            assert abs(m.bounding_box()[0] - v["min"][0]) < 1.5 and np.allclose(v["eje"], gira["eje"], atol=.01), n
            p[f"leva{k}_{n}_brava"] = (m, color, f"Árbol de {n.replace('_der', ' derecho').replace('_izq', ' izquierdo').replace('admision', 'admisión')} {'272' if 'escape' in n else '266'}, {que}", 6000, gira)
    return p, tabla


def culatas(ruta):
    """La culata de fábrica con los conductos 1,5 mm más anchos por lado."""
    g = trimesh.load(ruta)
    g.merge_vertices()
    m = mf.Manifold(mf.Mesh(g.vertices.astype(np.float32), g.faces.astype(np.uint32)))
    cortes = []
    for c in cu.CILINDROS:
        for l in (-1, 1):
            for sx in (-1, 1):
                k, s = cu.camino(c, sx, l), mf.Manifold.sphere(cu.LADOS[l][3] + 1.5, 48)
                cortes += [mf.Manifold.batch_hull([s.translate(tuple(np.asarray(q, float))) for q in par]) for par in zip(k, k[1:])]
    r = m - cu.montar(une(cortes), 1)
    r = max(r.decompose(), key=lambda k: k.volume())
    print(f"culata: {(m.volume() - r.volume()) / 1000:.0f} cm3 menos, agujeros {m.genus()} -> {r.genus()}")
    return {"culata_trabajada": (r, "#c1c0bb", "Culata trabajada", 24000, dict(dos=True))}


def bomba():
    """Walbro F90000267 (39 mm de diámetro) colgada de la tapa de fábrica, con su bolsa de filtro. Largo y soporte, est."""
    x0, y0 = 530, -420
    m = cil(46, 6, n=72).translate((x0, y0, -169.95)) + une([cil(5, 22, n=32).translate((x0 + d, y0, -164)) for d in (-18, 18)])
    m += cil(5, 46, n=32).translate((x0 - 18, y0, -215)) + caja(x0 + 20.5, x0 + 23, y0 - 8, y0 + 8, -290, -169.9, .8) + une([cil(22, 5, n=72).translate((x0, y0, z)) for z in (-232, -276)])
    m += cil(19.5, 65, n=72).translate((x0, y0, -284)) + cil(12, 6, n=48).translate((x0, y0, -219.5)) + manguera([(x0, y0, -216), (x0 - 3, y0, -206), (x0 - 14, y0, -204), (x0 - 18, y0, -196)], 4.5, 20, 6)
    return {"bomba_grande": (m, "#8f949b", "Bomba de gasolina Walbro de 450 litros por hora", 6000), "colador_bomba": (caja(x0 - 20, x0 + 46, y0 - 22, y0 + 22, -300, -284.05, 6), "#e9e6dc", "Colador de la bomba", 1500)}


def inyectores_mil():
    p = x.inyeccion(.5 * (1000 / 210) ** .5)[0]
    return {"inyectores_mil": (p["inyectores"][0], "#3a63b8", "Seis inyectores de 1000 cm³", 9000), "enchufes_inyectores_mil": (p["enchufes_inyector"][0], "#1f2126", "Enchufes de los inyectores de 1000 cm³", 5000)}


def inyectores():
    p = x.inyeccion(.5 * (360 / 210) ** .5)[0]
    return {"inyectores_grandes": (p["inyectores"][0], "#a9a69f", "Seis inyectores de 360 cm³", 9000), "enchufes_inyectores_grandes": (p["enchufes_inyector"][0], "#2d6f8f", "Enchufes de los inyectores de 360 cm³", 5000)}


def todas(viejas, carpetas):
    busca = lambda n: next(Path(c) / f"{n}.stl" for c in carpetas if (Path(c) / f"{n}.stl").exists())
    p = {"colectores": colectores(), "escape": escape(), "filtro": filtro(), "polea": polea(), "pistones": pistones(), "culatas": culatas(busca("culata")), "inyectores": inyectores(), "bajos": pistones_bajos(), "turbo": turbo_6g72.piezas(), "turbo2": turbo_6g72.grandes(), "inyectores2": inyectores_mil(), "bomba": bomba(), "acelerador": dbw_6g72.piezas()} | sl_6g72.piezas(busca, pistones_bajos)
    p["levas"], tabla = levas(viejas)
    # sin las tuercas de las bajadas ni los tornillos de los protectores, que se van con ellos
    for n, sobra in (("tornillos_exterior", lambda c: abs(c[1]) > 235 and c[2] < 190), ("tornillos_banco", lambda c: 230 < abs(c[1]) < 290 and abs(c[0]) < 60 and -20 < c[2] < 45 or c[0] > 400 and c[1] > -200)):
        k = trimesh.load(busca(n)).split(only_watertight=False)
        queda = [q for q in k if not sobra(q.bounds.mean(0))]
        print(n, len(k), "->", len(queda))
        p["colectores"][f"{n}_colectores"] = (trimesh.util.concatenate(queda), viejas[n]["color"], viejas[n]["t"], 16000)
    return p, tabla


def main(motor, salida, *carpetas):
    D = json.load(open(motor))
    viejas = {p["n"]: p for p in D["piezas"] if p.get("n")}
    P, tabla = todas(viejas, carpetas)
    nuevas = []
    for k, G in P.items():
        for n, (m, color, titulo, tope, *mas) in G.items():
            assert n not in viejas, n
            v, f = malla(m, tope)
            q = dict(tipo="fija", n=n, t=titulo, m=k, capa="banco" if n in ("cunas_escape", "banco_escape") or k == "nitro" else viejas[QUITA[k][0]]["capa"] if QUITA[k] and QUITA[k][0] in viejas else "dentro", color=color or viejas["tablero_banco"]["color"], min=v.min(0).round(4).tolist(), paso=(np.ptp(v, 0) / 65535).tolist())
            q.update(mas[0] if mas else {})
            guarda(q, v, f)
            nuevas.append(q)
    # los resortes de válvula que piden las levas: los de fábrica con otro color
    nuevas += [{**p, "n": f"resortes_{'admision' if p['v_l'] < 0 else 'escape'}", "t": "Resortes de válvula reforzados", "m": "levas", "capa": "dentro", "color": "#2f5fa8"} for p in D["piezas"] if p["tipo"] == "muelle"]
    c, fuera = D["centro"], {n for L in QUITA.values() for n in L}
    realza(nuevas + [p for p in D["piezas"] if p.get("n") not in fuera], [[-1, 0, 0, 2 * c], [0, -1, 0, 0], [0, 0, 1, 0], [0, 0, 0, 1]], solo=len(nuevas))
    datos = dict(quita=QUITA, chica=CHICA, tabla=tabla, salidas=SALIDAS, piezas=nuevas)
    Path(salida, "mejoras.json").write_text(json.dumps(datos, separators=(",", ":"), ensure_ascii=False))
    print(len(nuevas), "piezas de potencia,", round(Path(salida, "mejoras.json").stat().st_size / 1e6, 2), "MB")


if __name__ == "__main__":
    main(*sys.argv[1:])
