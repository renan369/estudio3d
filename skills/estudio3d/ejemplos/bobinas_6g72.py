"""Una bobina por cilindro y caja de corriente electrónica: las dos piezas que más simplifican los cables del 6G72.

Uso: python bobinas_6g72.py motor.json carpeta_stl... [aspirado|turbo] (comprueba choques)
Bobinas: juego de Outsider Garage (https://outsidergarage.com/products/mitsubishi-6g72-r35-gtr-ignition-coil-conversion-kit): placa delantera de aluminio,
separadores atrás, seis vástagos y seis bobinas del Nissan R35 (22448-JF00B, Hitachi IGC0079). Formas, de sus fotos: la separación entre cilindros, 108 mm,
da la escala; las medidas de la bobina son estimadas. Los 8 tornillos de la placa son los de la tapa central de fábrica, pero su sitio exacto es estimado.
Patas y carga: hoja HT-020106 de Haltech (1 señal, 2 masa, 3 12 V; 2,87 ms a 15 V).
Caja: Haltech PD16, 160 x 42 x 93,5 y 110 con enchufes, según su guía rápida HT-198000. Va de pie, porque echada no cabe tras la computadora."""
import math

import manifold3d as mf
import numpy as np

import cubiertas_6g72 as cu_
import culata_6g72 as cu
from electrico_6g72 import TABLA, caja, cil, hacia_x, manguera, torneado, une
from exterior_6g72 import CILINDROS, en_motor

GIRO = {1: 12, -1: -12}                    # delante el enchufe mira a la caja de cambios; atrás, a las correas, porque del otro lado estorba el pleno
BASE = {1: 166.0, -1: 161.0}               # z de la panza de la bobina: atrás va más baja, bajo el pleno
ALTO, OREJA, LADO = 23.0, -36.0, 28.0      # alto del cuerpo, tornillo desde el eje de la bujía, y del mazo en el canal
TORNILLOS = [(-168, -20), (-66, -20), (42, -20), (158, -20), (-144, 20), (-36, 20), (72, 20), (180, 4)]
PD = (-85.0, -567.0, TABLA + 3)            # centro, cara y pie de la caja


def losa(x0, x1, y, r, z0, z1):
    return mf.Manifold.extrude(mf.CrossSection.square((x1 - x0 - 2 * r, 2 * y - 2 * r), True).offset(r, mf.JoinType.Round, quality=32), z1 - z0).translate(((x0 + x1) / 2, 0, z0))


def bobina():
    """Bobina de pie sobre z = 0, con la bujía en el origen y el enchufe hacia +x."""
    m = mf.Manifold.batch_hull([losa(-20, 21, 13, 6, 0, .1), losa(-24, 24, 17, 6, 7, 7.1), losa(-24, 24, 17, 6, ALTO - 1, ALTO - .9), losa(-23, 23, 16, 5, ALTO - .1, ALTO)])
    m -= losa(-21, 21, 14, 4, ALTO - .8, ALTO + 1)
    oreja = cil(8.5, 10, n=48).translate((OREJA, 0, 2))
    m += mf.Manifold.batch_hull([oreja, losa(-24, -20, 13, 1.5, 2, 12)]) + une([caja(-34, -22, y - 1, y + 1, 11, 18, .5) for y in (-8, 8)])      # orejas con sus dos nervios
    m += mf.Manifold.extrude(mf.CrossSection.square((14, 18), True).offset(2, mf.JoinType.Round, quality=16), 19).rotate((0, 90, 0)).translate((23, 0, 13))
    m -= mf.Manifold.extrude(mf.CrossSection.square((11, 15), True).offset(1.5, mf.JoinType.Round, quality=16), 14).rotate((0, 90, 0)).translate((28.5, 0, 13))
    m += une([caja(28, 38, y - .6, y + .6, 12.6, 13.4, .1) for y in (-5.5, 0, 5.5)]) + une([caja(30, 41, y - 1, y + 1, 21.5, 23, .3) for y in (-6, 6)])
    return m - cil(3.3, 30, n=32).translate((OREJA, 0, 0))


def enchufe():
    """El del mazo, con su lengüeta."""
    m = mf.Manifold.extrude(mf.CrossSection.square((10, 14), True).offset(1.2, mf.JoinType.Round, quality=16), 14).rotate((0, 90, 0)).translate((28.6, 0, 13))
    m += mf.Manifold.extrude(mf.CrossSection.square((13, 16), True).offset(2, mf.JoinType.Round, quality=16), 17).rotate((0, 90, 0)).translate((42.05, 0, 13))
    return m + caja(44, 56, -4, 4, 21, 23, .8) - une([caja(28, 39, y - 1, y + 1, 12, 14, .1) for y in (-5.5, 0, 5.5)])


def vastago(l):
    z = BASE[l] - .05
    r = 16.6 if l > 0 else 20
    perfil = [(5.4, 60), (9.0, 60), (9.6, 62), (9.6, 92), (8.2, 96), (8.2, 118)] + [(q, a) for i in range(4) for q, a in ((9.4, 120 + 8 * i), (9.4, 122 + 8 * i), (8.2, 124 + 8 * i))]
    return torneado([*perfil, (12.5, 151), (12.5, 157.6), (r, 157.6), (r, 159.2), (13, z - .8), (13, z), (0, z), (0, 85), (5.4, 85)], 64)


def placa(tapa):
    """Placa de aluminio de la bancada del radiador, recortada contra la tapa."""
    borde = [(-186, -25), (-150, -25), (-145, -29), (-88, -29), (-80, -26), (-50, -26), (-40, -29), (20, -29), (28, -26), (60, -26), (68, -29), (130, -29), (138, -26), (186, -26), (186, 24), (168, 24), (160, 31),
             (96, 31), (88, 26), (54, 26), (46, 31), (-12, 31), (-20, 26), (-54, 26), (-62, 31), (-120, 31), (-128, 26), (-186, 26)]
    s = mf.CrossSection([borde]).offset(-2).offset(2, mf.JoinType.Round, quality=24)
    m = mf.Manifold.extrude(s, 4).translate((0, 0, 157.65)) + mf.Manifold.extrude(s - s.offset(-2.5), 6).translate((0, 0, 157.65))
    m += une([cil(7, 13, n=48).translate((x, y, 149.05)) for x, y in TORNILLOS])
    m += une([cil(21, 5.4, n=96).translate((c, 0, 157.65)) for c in CILINDROS])
    g = math.radians(GIRO[1])
    m += une([cil(7, BASE[1] + 1.95 - 157.65, n=48).translate((c + OREJA * math.cos(g), OREJA * math.sin(g), 157.65)) for c in CILINDROS])
    m -= une([cil(17, 20, n=96).translate((c, 0, 150)) + cil(19, 5, n=96).translate((c, 0, 161.6)) for c in CILINDROS])
    ranura = mf.Manifold.extrude(mf.CrossSection.square((20, .01), True).offset(1.3, mf.JoinType.Round, quality=16), 20)
    m -= une([ranura.rotate((0, 0, 28)).translate((x + 2 * i, y + 5.5 * i, 150)) for x in (-151, -54, 54, 160) for y in (0,) for i in (-1, 0, 1)])
    m -= une([cil(3.2, 40, n=32).translate((x, y, 140)) for x, y in TORNILLOS]) - une([cil(5.3, 9, n=48).translate((x, y, 162.05)) for x, y in TORNILLOS])
    m = m - une([cil(3.05, 26, n=32).translate((c + OREJA * math.cos(g), OREJA * math.sin(g), 154)) for c in CILINDROS])
    return cu.montar(m, 1) - tapa


def tornillo(largo, r=3.0):
    """Allen de cabeza cilíndrica, con la cabeza sobre z = 0."""
    return torneado([(0, -largo), (r - .4, -largo), (r, -largo + .8), (r, 0), (5, 0), (5, 5.6), (4.5, 6), (0, 6)], 40) - cil(2.9, 4, n=6).translate((0, 0, 3))


def juego(tapa, mazo):
    bob, enc, vas, tor, sep, haz = [], [], [], [], [], []
    for l in (1, -1):
        g, z = math.radians(GIRO[l]), BASE[l]
        pon = lambda m, c: cu.montar(m.rotate((0, 0, GIRO[l])).translate((c, 0, z)), l)
        alza = 5.0 if l > 0 else 0          # el mazo pasa por encima de los tornillos de la placa
        for c in CILINDROS:
            bob.append(pon(bobina(), c))
            enc.append(pon(enchufe(), c))
            vas.append(cu.montar(vastago(l).translate((c, 0, 0)), l))
            tor.append(pon(tornillo(20 if l > 0 else 23.5).translate((OREJA, 0, 12.02)), c))
            if l < 0:
                sep.append(cu.montar((cil(7, z + 1.95 - 149.3, n=48) - cil(3.1, 30, n=32).translate((0, 0, -5))).translate((c + OREJA * math.cos(g), OREJA * math.sin(g), 149.3)), l))
            f = lambda x, y=0, a=13: (c + x * math.cos(g) - y * math.sin(g), x * math.sin(g) + y * math.cos(g), z + a)
            haz.append(manguera([tuple(en_motor(l, *q)) for q in (f(57), f(63), *([(c + 73, LADO - 7, z + 12), (c + 84, LADO - .5, z + 11 + alza / 2), (c + 94, LADO, z + 10 + alza)] if l > 0 else [(c + 71, -17, z + 13), (c + 73, -23, z + 12), (c + 66, -LADO, z + 10), (c + 52, -LADO, z + 10)]))], 2.6, 14, 6))
        fin = [tuple(en_motor(l, l * x, l * LADO, z + 10 + alza)) for x in range(-20 if l > 0 else -160, 200, 20)]
        haz.append(manguera(fin + ([(214, 226, 306), (226, 250, 268), (224, 266, 230), (223, 269, 199)] if l > 0 else
                                   [(214, -164, 328), (236, -150, 326), (248, -120, 322), (256, -60, 336), (260, 20, 377), (252, 120, 372), (240, 205, 322), (232, 246, 268), (228, 268, 230), (223, 269, 199)]), 3.2, 14, 8))
    tor += [cu.montar(tornillo(12.5).translate((x, y, 162.07)), 1) for x, y in TORNILLOS]
    union = caja(213, 233, 261, 277, 158, 200, 2.5) + caja(211.5, 234.5, 259.5, 278.5, 176, 182, 1)
    enc = une(enc)
    return {"placa": placa(tapa), "bobinas": une(bob), "enchufes": enc, "vastagos": une(vas), "tornillos": une(tor), "separadores": une(sep), "mazo": une(haz) - enc - union, "union": union - mazo}


def pd16(mazo, rojo):
    """Echada: ancho en x, alto en y (enchufes en -y) y grueso en z; luego se pone de pie."""
    A, B, C = 160.0, 93.5, 42.0
    capa = lambda k, z, y0=0.0: mf.Manifold.extrude(mf.CrossSection.square((A - 2 * k - 16, B - y0 - k - 16), True).offset(8, mf.JoinType.Round, quality=32), .1).translate((0, (B + y0 - k) / 2, z))
    m = mf.Manifold.batch_hull([capa(0, 0), capa(0, 8), capa(1, 27), capa(2, 29.9)]) + mf.Manifold.batch_hull([capa(1, 28, 31), capa(2, C - 1.5, 33), capa(3, C - .1, 34)])      # escalón del lado de los enchufes
    m -= caja(-A, A, -5, B + 5, 8, 8.7, 0.01) - caja(-A / 2 + .7, A / 2 - .7, .7, B - .7, 7, 10, 7)
    m -= une([caja(*sorted((s * 54, s * 85)), 49, 69, C - 2, C + 5, 2) for s in (1, -1)]) + une([cil(3.2, 60, n=32).translate((s * 71, 84.5, -5)) + cil(5.4, 30, n=48).translate((s * 71, 84.5, 26)) for s in (1, -1)])
    m -= caja(-40, 40, 44, 83, C - .5, C + 3, 2)
    m += mf.Manifold.extrude(cu_.letras("HALTECH", 12, 1.1), 1.2).translate((0, 15, 29.9))
    x34, x4 = -17, 36                        # enchufes de 34 patas y Deutsch de 4, según el dibujo de la guía
    en = lambda s, l, x, z=20: mf.Manifold.extrude(s, l).rotate((90, 0, 0)).translate((x, .5, z))
    marco = lambda a, b, r: mf.CrossSection.square((a - 2 * r, b - 2 * r), True).offset(r, mf.JoinType.Round, quality=24)
    m += en(marco(35, 24, 3), 8, x34) - en(marco(32, 21, 2), 8, x34).translate((0, -1, 0)) + une([en(marco(1, 1, .1), 7, x34 - 13.5 + 3 * i, 13 + 4.6 * j) for i in range(10) for j in range(4)])
    m += en(marco(27, 27, 6), 17, x4) - en(marco(23.4, 23.4, 4.5), 16, x4).translate((0, -2, 0)) + une([en(mf.CrossSection.circle(1.6, 24), 15, x4 + a, 20 + b) for a in (-5, 5) for b in (-5, 5)])
    rotulo = caja(-39.6, 39.6, 44.4, 82.6, C - .48, C - .1, 1.8)
    luces = une([cil(.9, .6, n=20).translate((-36 + 4 * i, 50, C - .12)) for i in range(19)])
    rotulo += mf.Manifold.extrude(cu_.letras("PD16", 11, .9), .5).translate((24, 70, C - .3))
    rotulo = rotulo - cil(10.2, 9, n=64).translate((0, 72, C - 4))
    borne = torneado([(0, C - .4), (9.8, C - .4), (9.8, C + 2), (8, C + 3), (8, C + 5), (4.6, C + 5), (4.6, C + 1), (4, C + 1), (4, C + 7), (0, C + 7)], 48)
    # clavijas del mazo y codo rojo de la batería
    clav = en(marco(31, 20, 1.6), 22, x34).translate((0, -2.4, 0)) - m
    clav += en(marco(34, 23, 3), 14, x34).translate((0, -9.2, 0)) + (en(marco(22.6, 22.6, 4), 28, x4).translate((0, -3.5, 0)) - m)
    codo = cil(10.5, 14, 9.5, 48).translate((0, 72, C + 5.1)) + cil(9.2, 34, 8, 48).rotate((0, 90, 0)).translate((0, 72, C + 14)) - cil(4.1, 9, n=32).translate((0, 72, C))
    # de pie: los enchufes hacia arriba y la etiqueta hacia -y
    de_pie = lambda q: q.rotate((0, 0, 180)).rotate((90, 0, 0)).translate((PD[0], PD[1] + C, PD[2] + B))
    pie = caja(PD[0] - 84, PD[0] + 84, PD[1] + C + .05, PD[1] + C + 3, TABLA + .05, TABLA + 100, 1) + caja(PD[0] - 84, PD[0] + 84, PD[1] + 4, PD[1] + C + 3, TABLA + .05, TABLA + 2.9, 1)
    pie -= une([cil(3.2, 20, n=32).rotate((90, 0, 0)).translate((PD[0] + s * 71, PD[1] + C + 12, PD[2] + 9)) for s in (1, -1)])
    P = {k: de_pie(q) for k, q in dict(caja=m, rotulo=rotulo - luces, luces=luces, borne=borne, clavijas=clav, codo=codo).items()} | {"pie": pie}
    alto, y = PD[2] + B, PD[1] + C - 20
    # del mazo de siempre a los dos enchufes, y de la batería al borne
    haz = manguera([(3, -543, TABLA + 8), (8, -543, TABLA + 16), (10, -545, TABLA + 50), (8, y, alto + 20), (0, y, alto + 42), (PD[0] - x34 - 26, y, alto + 46), (PD[0] - x34, y, alto + 38), (PD[0] - x34, y, alto + 21)], 5, 16, 8)
    haz += manguera([(8, y, alto + 20), (-6, y, alto + 40), (PD[0] - x4 + 30, y, alto + 47), (PD[0] - x4, y, alto + 42), (PD[0] - x4, y, alto + 29)], 4, 16, 8)
    P["haz"] = haz - P["clavijas"] - mazo
    zb, yb = PD[2] + B - 72, PD[1] - 14
    P["rojo"] = manguera([(4, -558, TABLA + 8.5), (2, -566, TABLA + 9), (-6, -578, TABLA + 12), (-22, yb, zb - 3), (-40, yb, zb), (PD[0] + 32, yb, zb)], 4.6, 16, 8) - P["codo"] - rojo
    return P


def piezas(tapa, mazo, rojo):
    """`tapa`, `mazo` y `rojo`: tapa de válvulas del radiador, mazo y cable positivo de fábrica; donde se tocan son iguales en todas las variantes."""
    J, C = juego(tapa, mazo), pd16(mazo, rojo)
    return {
        "bobinas": {
            "placa_bobinas": (J["placa"], "#b8902f", "Placa de aluminio de las bobinas delanteras", 14000),
            "bobinas_r35": (J["bobinas"], "#1d1e20", "Seis bobinas de Nissan R35, una por cilindro", 16000),
            "vastagos_bobinas": (J["vastagos"], "#26272a", "Vástagos de goma de las bobinas", 9000),
            "separadores_bobinas": (J["separadores"], "#c4c6c8", "Separadores de las bobinas traseras", 2500),
            "tornillos_bobinas": (J["tornillos"], "#c9cbcc", "Tornillos de las bobinas y de la placa", 9000),
            "enchufes_bobinas": (J["enchufes"], "#6d7073", "Enchufes de tres patas de las bobinas", 6000),
            "mazo_bobinas": (J["mazo"], "#1b1b1d", "Mazo de las seis bobinas", 12000),
            "union_bobinas": (J["union"], "#33363a", "Enchufe que une el mazo de bobinas con el del motor", 1500)},
        "pd16": {
            "caja_pd16": (C["caja"], "#232527", "Caja de corriente Haltech PD16", 14000),
            "rotulo_pd16": (C["rotulo"], "#e0b526", "Etiqueta de la PD16", 1500),
            "luces_pd16": (C["luces"], "#d8432f", "Luces de las salidas de la PD16", 2000),
            "borne_pd16": (C["borne"], "#b7272b", "Borne de batería de la PD16", 2000),
            "pie_pd16": (C["pie"], "#9a9da0", "Escuadra de la PD16", 1000),
            "clavijas_pd16": (C["clavijas"], "#3a3d41", "Enchufes de 34 y de 4 patas de la PD16", 3000),
            "mazo_pd16": (C["haz"], "#1b1b1d", "Mazo de la PD16", 5000),
            "codo_pd16": (C["codo"] + C["rojo"], "#a3262a", "Cable de batería de la PD16", 5000)}}


QUITA = {"bobinas": "capuchones cables_bujia bobina soporte_bobina transistor pletina_transistor".split(), "pd16": ["caja_reles", "fusibles"]}


def main(motor, *carpetas):
    """Choques en mm3 con lo que se queda, con y sin turbo y acelerador electrónico."""
    import json
    from pathlib import Path

    import trimesh

    import dbw_6g72 as dbw
    import mejoras_6g72 as me
    solido = lambda m: m if isinstance(m, mf.Manifold) else mf.Manifold(mf.Mesh(np.asarray(m.vertices, np.float32), np.asarray(m.faces, np.uint32)))
    modos = [k for k in carpetas if k in ("aspirado", "turbo")] or ["aspirado", "turbo"]
    fijas = {}
    for p in json.load(open(motor))["piezas"]:
        f = next((Path(c) / f"{p['n']}.stl" for c in carpetas if p.get("n") and (Path(c) / f"{p['n']}.stl").exists()), None)
        if f and p["tipo"] in ("fija", "gira", "ventilador", "llave", "culata", "tapas") and p["n"] not in ("aceite", "anticongelante"):
            fijas[p["n"]] = solido(trimesh.load(f, process=True))
    P = {n: q[0] for G in piezas(*(fijas[n] for n in ("tapa_valvulas", "mazo", "cable_positivo"))).values() for n, q in G.items()}
    D = {n: q for n, q in dbw.piezas().items()}
    T = {n: solido(q[0]) for n, q in me.turbo_6g72.piezas().items()} if "turbo" in modos else {}
    corta = lambda a, b: all(p < q for p, q in zip(a.bounding_box()[:3], b.bounding_box()[3:])) and all(p < q for p, q in zip(b.bounding_box()[:3], a.bounding_box()[3:])) and (a ^ b).volume() or 0
    L, fuera = list(P), {n for v in QUITA.values() for n in v}
    for modo in modos:
        base = fijas if modo == "aspirado" else {n: m for n, m in (fijas | T).items() if n not in me.QUITA["turbo"]}
        otro = {n: solido(q[0]) for n, q in D.items() if (q[4] if len(q) > 4 else {}).get("si", modo) == modo}
        todo = {n: m for n, m in (base | otro).items() if n not in fuera}
        for i, n in enumerate(L):
            for k, m in [*todo.items(), *((k, P[k]) for k in L[i + 1:])]:
                v = corta(P[n], m)
                if v > 1:
                    print(modo, n, "con", k, round(v, 1), [round(t) for t in (P[n] ^ m).bounding_box()])
    print({n: (round(m.volume() / 1e3, 1), len(m.decompose())) for n, m in P.items()})


if __name__ == "__main__":
    import sys
    main(*sys.argv[1:])
