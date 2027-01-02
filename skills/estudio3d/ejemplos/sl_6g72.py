"""El resto de las mejoras que se venden para el 6G72 del 3000GT SL: motor de 3,3 litros, bielas forjadas, junta metálica y espárragos, volante ligero,
radiador de aluminio, enfriador de aceite y óxido nitroso. Las monta mejoras_6g72.py. Comprueba los choques: python sl_6g72.py motor.json carpeta_stl...
Datos: carrera de 84 mm y bielas de 141 (Brian Crower BC0149), volante de 3,8 kg (Fidanza 161001). Lo demás, estimado."""
import math

import manifold3d as mf
import numpy as np
import trimesh

import cola_6g72 as cola
import culata_6g72 as cu
import electrico_6g72 as el
import tren_6g72 as t
from electrico_6g72 import TABLA, barra, caja, cil, en_x, hacia_x, manguera, torneado, une

LARGA, ALUMINIO, ACERO = 42.0, "#c9cbcc", "#b9b6ae"
GIRA = dict(tipo="gira", eje=[0, 0, 0], razon=1.0)


def parte(c):
    """Lo mecanizado (apoyos, punta y brida) y los brazos en bruto."""
    z = [t.barra(30.4, x - 10.8, x + 10.8, *t.codo(n, l)) for i, a in enumerate(t.CILINDROS) for n, l in ((2 * i + 1, 1), (2 * i + 2, -1)) for x in (t.CENTRO + a - l * t.DESFASE,)]
    z += [t.barra(35.4, x - 12.4, x + 12.4) for x in t.BANCADAS] + [t.barra(60, -300, t.BANCADAS[0] - 12.4), t.barra(60, t.BANCADAS[3] + 12.4, 300)]
    c, z = c.as_original().simplify(.03), t.une(z)
    return c ^ z, c - z


def motor34(bajos):
    """Cigüeñal de 84 mm de carrera y pistones 4 mm más bajos. `bajos`: la función que hace el plato de compresión 8. Hay un pistón para cada juego que se monte."""
    antes = t.MANIVELA, t.CORONA
    t.MANIVELA, t.CORONA = LARGA, antes[1] - (LARGA - antes[0])
    fino, bruto = parte(t.ciguenal(1.0)[0])
    p = t.piston()
    plano, plato = p["pistones"][0], next(iter(bajos().values()))[0]
    otros = p["segmentos"][0] + p["bulones"][0]
    t.MANIVELA, t.CORONA = antes
    # el juego trae pistones a la medida: los de compresión 11 quedan como los de 10 con la cabeza llena
    lleno = plano + cil(40, 2.2, 36).translate((0, 0, 27.4)) - cil(9.5, 20).translate((0, 0, 26.9))
    lleno -= une([t.a_lo_largo(cil(t.REBAJE, 40, n=72), (sx * t.VALVULA_X, l * 18, 27.5 + (t.REBAJE_RECTO - 18) * math.tan(cu.ANGULO)), t.eje(l)) for l in (-1, 1) for sx in (-1, 1)])
    lleno = max(lleno.decompose(), key=lambda k: k.volume())
    pieza = lambda m, que, si: (m, "#cfcfcb", f"Pistón del motor de 3,3 litros{que}", 7000, dict(tipo="piston", si=si))
    return {"ciguenal_largo": (fino, "#d6d3ca", "Cigüeñal de acero de 84 mm de carrera", 14000, GIRA), "ciguenal_largo_bruto": (bruto, "#6b6964", "Cigüeñal de 84 mm: brazos y contrapesos", 12000, GIRA),
            "piston_34": pieza(plano, "", "serie"), "piston_34_alto": pieza(lleno, ", de compresión 11", "pistones"), "piston_34_bajo": pieza(plato, ", de compresión 8", "bajos"),
            "segmentos_34": (otros, "#55524e", "Segmentos y bulón del motor de 3,3 litros", 4000, dict(tipo="piston"))}


def bielas():
    """Biela en H con dos tornillos ARP: los canales van a los lados, al revés que en la de fábrica."""
    L, cabeza = t.BIELA, une([barra(32.5, -10.2, 10.2), caja(-10.2, 10.2, -41, 41, -17, 19.5, 5) ^ caja(-10.2, 10.2, -41, 41, -40, 40, .2)])
    alma = mf.Manifold.batch_hull([caja(-10.2, 10.2, -17, 17, 24, 25, 3), caja(-10.2, 10.2, -12.5, 12.5, L - 12, L - 11, 3)])
    canal = [mf.Manifold.batch_hull([caja(-6.2, 6.2, *sorted((s * a, s * 40)), z, z + 1, 2) for a, z in ((5.2, 47), (3.8, L - 24))]) for s in (-1, 1)]
    m = cabeza + (alma - une(canal)) + barra(16.5, -10.2, 10.2, 0, L)
    m -= barra(26.5, -20, 20) + barra(t.BULON - .01, -20, 20, 0, L) + une([cil(4.8, 70).translate((0, y, -36)) + cil(8, 30).translate((0, y, -45)) for y in t.PERNOS]) + mf.Manifold.cube((40, 120, .12), True)
    m = une([k for k in m.decompose() if k.volume() > 50])
    # tornillo con la cabeza de doce puntas bajo el sombrerete
    doce = lambda r, h: une([mf.Manifold.extrude(mf.CrossSection.circle(r, 3), h).rotate((0, 0, a)) for a in range(0, 120, 30)])
    uno = (cil(4.5, 34).translate((0, 0, -16)) + cil(7.6, 1.6).translate((0, 0, -16.6)) + doce(7.2, 8).translate((0, 0, -24.6))) - cil(1.5, 2).translate((0, 0, -25))
    concha = barra(26.45, -8.5, 8.5) - barra(t.MUNEQUILLA + .03, -20, 20) - mf.Manifold.cube((40, 120, .12), True)
    return {"biela_forjada": (m, "#a7a49c", "Biela forjada en H", 7000, dict(tipo="biela")), "tornillos_biela_arp": (une([uno.translate((0, y, 0)) for y in t.PERNOS]) + concha, "#3f3d3a", "Tornillos ARP y casquillos de biela", 5000, dict(tipo="biela"))}


def juntas(tornillos):
    """Junta metálica de varias láminas y ocho espárragos ARP por culata, con tuerca de doce puntas; los tornillos de las tapas se quedan."""
    k = tornillos.split(only_watertight=False)
    culata = [q for q in k if np.ptp(q.bounds, 0)[2] > 90 or np.ptp(q.bounds, 0)[1] > 60]
    assert len(culata) == 8, len(culata)
    doce = lambda r, h: une([mf.Manifold.extrude(mf.CrossSection.circle(r, 3), h).rotate((0, 0, a)) for a in range(0, 120, 30)])
    uno = cil(5.1, 80).translate((0, 0, -64)) + cu.perno(12, 1.25, 55, 59.05 - 98.95).translate((0, 0, -59.05)) + cil(10.7, 3) + cil(10.7, 2).translate((0, 0, 3)) + doce(10.6, 14).translate((0, 0, 5)) + cil(8.4, 14).translate((0, 0, 5)) + cil(5.9, 6, 5).translate((0, 0, 15.9))
    uno -= mf.Manifold.extrude(mf.CrossSection.circle(3, 6), 10).translate((0, 0, 17))
    es = []
    for x0 in cu.GAPS + cu.EXTREMOS:
        for y0 in (-cu.TY, cu.TY):
            es.append(cu.montar(uno.translate((x0, y0, 59.05)), 1))
    j = cu.junta()
    a = {n: cu.montar(m[0], 1) for n, m in j.items()}
    dos = dict(dos=True)
    return {"junta_metalica": (a["junta"], "#9aa0a4", "Junta de culata metálica, de varias láminas", 10000, dos), "aros_metalicos": (a["aros_junta"], "#d2d4d4", "Labios de la junta metálica", 4000, dos),
            "esparragos_arp": (une(es), "#33312f", "Espárragos ARP de la culata", 12000, dos), "tornillos_tapas": (trimesh.util.concatenate([q for q in k if not any(q is c for c in culata)]), "#35322f", "Tornillos de las tapas de leva", 8000, dos)}


def volante():
    """El mismo volante en aluminio, vaciado entre los apoyos y con la pista del embrague de acero, que es la de fábrica."""
    m = cola.volante()["volante"]
    ranura = torneado([(82, 0), (111, 0), (111, 11.5), (82, 11.5)], 192)
    radios = une([mf.Manifold.cube((9, 260, 40), True).rotate((0, 0, a)) for a in range(0, 180, 20)])
    m = max((m - hacia_x(ranura - radios, 1).translate((14, 0, 0))).decompose(), key=lambda k: k.volume())
    print(f"volante: {m.volume() / 1e6 * 2.75:.1f} kg de aluminio en vez de {cola.volante()['volante'].volume() / 1e6 * 7.2:.1f} de fundición")
    return {"volante_ligero": (m.translate((t.F, 0, 0)), ALUMINIO, "Volante ligero de aluminio", 14000, GIRA)}


def embrague(lee):
    """Exedy 05800: mismo tamaño que el de fábrica (225 mm y 20 estrías) y un 40 % más de fuerza en el plato; el diafragma más grueso y los colores, est."""
    d, tapa = lee("diafragma"), lee("tapa_embrague")
    solido = lambda m: mf.Manifold(mf.Mesh(np.asarray(m.vertices, np.float32), np.asarray(m.faces, np.uint32)))
    d = solido(d)
    return {"diafragma_reforzado": (d + d.translate((.5, 0, 0)) - solido(tapa), "#b9bcc0", "Diafragma reforzado del embrague", 6000, GIRA), "tapa_embrague_reforzada": (tapa, "#a8322b", "Tapa del embrague reforzado", 10000, GIRA),
            "forros_reforzados": (lee("forros_embrague"), "#8a6a3c", "Forros orgánicos del embrague reforzado", 7400, GIRA)}


def embrague_fuerte(lee):
    """South Bend K05048-SS-TZ, 460 lb·pie, para el 3000GT sin turbo: las medidas del de fábrica; colores y diafragma, est."""
    d, tapa, forros = (q[0] for q in embrague(lee).values())
    return {"diafragma_fuerte": (d, "#d9d2b8", "Diafragma del embrague de 460 lb·pie", 6000, GIRA), "tapa_embrague_fuerte": (tapa, "#23272e", "Tapa del embrague de 460 lb·pie", 10000, GIRA),
            "forros_fuertes": (forros, "#b08a3a", "Forros del embrague de 460 lb·pie", 7400, GIRA)}


def bancada_arp(tornillos):
    """ARP 207-5801: espárragos en los ocho sitios de los tornillos de bancada, con arandela y tuerca de doce puntas. Alto de la tuerca, est."""
    solido = mf.Manifold(mf.Mesh(np.asarray(tornillos.vertices, np.float32), np.asarray(tornillos.faces, np.uint32)))
    asiento, espigas, tuercas = -56.05, [], []
    for k in solido.decompose():
        x1, y1, _, x2, y2, _ = k.bounding_box()
        x, y = (x1 + x2) / 2, (y1 + y2) / 2
        espigas.append(k.trim_by_plane((0, 0, 1), asiento) + cil(4.77, 18, n=48).translate((x, y, asiento - 17.9)))
        doce = cil(8.6, 11, n=6) + cil(8.6, 11, n=6).rotate((0, 0, 30))
        tuercas.append((cil(9.6, 2.4, n=64).translate((x, y, asiento - 2.4)) + doce.translate((x, y, asiento - 13.3))) - cil(4.78, 40, n=48).translate((x, y, asiento - 20)))
    return {"esparragos_bancada": (une(espigas), "#2b2c30", "Espárragos ARP de bancada", 15000), "tuercas_bancada": (une(tuercas), "#8f949b", "Tuercas de doce puntas de la bancada", 9000)}


def proteccion(sonda):
    """Sensor de presión de aceite de lectura continua para la ECU, en la rosca y con el enchufe del de fábrica. Forma, est."""
    solido = mf.Manifold(mf.Mesh(np.asarray(sonda.vertices, np.float32), np.asarray(sonda.faces, np.uint32)))
    x, y = -231.0, 128.0
    return {"sensor_aceite_ecu": (solido.trim_by_plane((0, 0, -1), -57.9) + torneado([(0, 57.5), (9.6, 57.5), (9.6, 61), (8.8, 61.6), (8.8, 63), (9.6, 63.6), (9.6, 66), (0, 66)], 96).translate((x, y, 0)) + solido.trim_by_plane((0, 0, 1), 65.9), "#c9ccd0", "Sensor de presión de aceite de lectura continua", 2500)}


def radiador():
    p = el.radiador(42.0)[0]
    x1, x2, y, z1, z2 = el.RADIADOR
    cordon = une([barra(1.8, x1 - 9, x2 + 9, y + s * 25.2, z, 16) for s in (-1, 1) for z in (z1 + 45, z2 - 45)])
    return {"radiador_aluminio": (p["radiador"] + cordon, "#d3d6d8", "Radiador de aluminio, soldado", 14000), "panal_aluminio": (p["panal_radiador"], "#b3b7ba", "Panal de aluminio de 42 mm", 31000)}


FILTRO, BAJA = (-230.0, 136.0), 25.0       # eje del filtro de aceite y lo que baja para dejar sitio a la placa


def enfriador(filtro):
    """Placa entre el soporte y el filtro, dos mangueras trenzadas y un panal de trece filas delante del radiador."""
    fx, fy = FILTRO
    cara = -30.1                                 # donde sella el filtro contra su soporte
    filtro = filtro.copy()
    filtro.apply_translation((0, 0, -BAJA))
    solido = lambda m: mf.Manifold(mf.Mesh(np.asarray(m.vertices, np.float32), np.asarray(m.faces, np.uint32)))
    rosca_ = solido(filtro).translate((0, 0, BAJA)).trim_by_plane((0, 0, 1), cara)
    placa = cil(38, BAJA - .1, n=96).translate((fx, fy, cara - BAJA + .1)) + caja(fx + 18, fx + 88, fy - 22, fy - 6, cara - BAJA + 3, cara - 3, 6) - solido(filtro) + rosca_.translate((0, 0, -.05))
    zb = cara - BAJA + 3
    x1, x2, y, z1, z2 = -170.0, 150.0, 562.0, -20.0, 128.0
    filas = une([caja(x1, x2, y - 16, y + 16, z, z + 4, 1.9) for z in np.arange(z1 + 4, z2 - 6, 11.2)])
    aletas = une([mf.Manifold.cube((1.0, 30, z2 - z1 - 4)).translate((x, y - 15, z1 + 2)) for x in np.arange(x1 + 6, x2 - 4, 7)])
    tanques = une([caja(a, a + 24, y - 18, y + 18, z1, z2, 7) for a in (x1 - 23, x2 - 1)])
    patas = une([caja(a, a + 6, 536.5, y - 17, z, z + 18, 2) + caja(a - 8, a + 14, 536.1, 540, z, z + 18, 2) for a in (x1 - 14, x2 + 8) for z in (z1 + 14, z2 - 34)])
    boca = [(x1 - 22, y, z) for z in (z1 + 26, z2 - 26)]
    fuera = [(fx + a, fy - 14, zb + 1) for a in (54, 78)]
    rutas = [[fuera[0], (fx + 54, fy - 14, -92), (fx + 48, 180, -128), (-230, 280, -128), (-318, 370, -110), (-340, 450, -60), (-334, 552, boca[0][2] - 14), (-290, y + 1, boca[0][2]), (boca[0][0] - 4, y, boca[0][2])],
             [fuera[1], (fx + 78, fy - 14, -106), (fx + 68, 176, -148), (-226, 286, -152), (-322, 390, -134), (-342, 470, -60), (-336, 552, boca[1][2] - 30), (-290, y + 1, boca[1][2]), (boca[1][0] - 4, y, boca[1][2])]]
    goma = une([manguera(q, 7.4, 24, 7) for q in rutas])
    tuerca = lambda p, d: el.dirige(cil(8.4, 13, n=6) + cil(8.1, 26, n=40), p, d)
    racores = une([tuerca(p, (0, 0, -1)) for p in fuera] + [tuerca(p, (-1, 0, 0)) for p in boca])
    goma -= racores + placa + tanques
    return {"filtro_bajado": (filtro, "#25282d", "Filtro de aceite, bajo la placa del enfriador", 5400), "placa_enfriador": (placa, ALUMINIO, "Placa de aceite bajo el soporte del filtro", 4000),
            "panal_aceite": (filas + aletas, "#2c2e31", "Panal del enfriador de aceite", 12000), "tanques_aceite": (tanques + patas, "#3a3c40", "Laterales y patas del enfriador de aceite", 4000),
            "mangueras_aceite": (goma, "#6d7074", "Mangueras trenzadas del enfriador", 7000), "racores_aceite": (racores, "#1f4f9c", "Racores del enfriador de aceite", 3000)}


BOTELLA = (-690.0, -222.0)                  # y, z del eje de la botella
BOQUILLA = (146.0, -250.0, 444.5)          # donde entra en el pleno, detrás de la mariposa


def nitro():
    """Botella de 10 libras (178 mm de diámetro) en una prolongación del banco, dos electroválvulas y una boquilla que mezcla gas y gasolina."""
    y, z = BOTELLA
    r = 89.0
    botella = hacia_x(torneado([(0, 0), (60, 0), (80, 6), (r, 24), (r, 420), (84, 448), (64, 474), (36, 492), (20, 500), (17, 516), (0, 516)], 144), -1).translate((620, y, z))
    llave = barra(15, 74, 106, y, z, 48) + caja(80, 104, y - 11, y + 11, z - 12, z + 40, 3) + cil(16, 12, n=12).translate((92, y, z + 40)) + barra(8, 60, 75, y, z, 6)
    cinchos = une([(barra(r + 3, a, a + 26, y, z, 144) - barra(r + .1, a - 1, a + 27, y, z, 144)) + caja(a, a + 26, y - 74, y + 74, TABLA, z - 48, 3) - barra(r + .1, a - 1, a + 27, y, z, 144) for a in (190, 500)])
    banco = caja(60, 658, -800, -575.1, TABLA - 18, TABLA, 20) + caja(60, 658, -640, -575.1, TABLA - 18, TABLA, 1)
    px, py = 114.0, -605.0
    poste = caja(px - 14, px + 14, py - 14, py + 14, TABLA, 322, 2) + caja(px - 40, px + 40, py - 38, py + 38, TABLA, TABLA + 6, 5) + caja(px - 52, px + 52, py + 14, py + 19, 226, 320, 4)
    valv, color = [], []
    for s in (-1, 1):
        c = (px + s * 26, py + 19)
        cuerpo = caja(c[0] - 17, c[0] + 17, c[1], c[1] + 32, 236, 262, 3) + cil(16.5, 40, n=64).translate((c[0], c[1] + 17, 262)) + cil(6, 5, n=6).translate((c[0], c[1] + 17, 302))
        valv.append(cuerpo + cil(7, 12, n=6).translate((c[0], c[1] + 17, 224.5)) + el.dirige(cil(7, 13, n=6), (c[0], c[1] + 31, 249), (0, 1, 0)))
    bx, by, bz = BOQUILLA
    boq = cil(6.9, 34, n=48).translate((bx, by, bz - 20)) + cil(10, 15, n=6).translate((bx, by, bz + 8)) + el.dirige(cil(6.5, 16, n=6), (bx, by - 8, bz + 16), (0, -1, 0)) + el.dirige(cil(6.5, 16, n=6), (bx - 7, by, bz + 16), (-1, 0, 0))
    a, c = (px - 26, py + 63, 249), (px + 26, py + 63, 249)
    gas = [(59, y, z), (36, y, z + 4), (26, y + 24, z + 40), (34, -650, 60), (60, -618, 170), (px - 26, py + 36, 205), (px - 26, py + 36, 226)]
    sube1 = [a, (px - 26, -500, 262), (px - 6, -420, 360), (120, -350, 460), (bx, -318, 480), (bx, -290, 466), (bx, by - 23, bz + 16)]
    sube2 = [c, (px + 20, -496, 268), (96, -420, 372), (84, -340, 470), (92, -276, 486), (106, by - 3, 468), (bx - 23, by, bz + 16)]
    # la gasolina sale de una toma propia en la tapa del depósito
    tx, ty = 412.0, -478.0
    baja = [(px + 26, py + 36, 226), (px + 28, py + 34, 204), (200, -606, 120), (340, -590, -20), (tx - 10, -520, -90), (tx, ty, -112), (tx, ty, -140)]
    toma = cil(9, 14, n=6).translate((tx, ty, -156.5)) + cil(6, 24, n=32).translate((tx, ty, -156.5))
    trenza = une([manguera(q, 5.2, 20, 7) for q in (gas, sube1, sube2, baja)]) - une(valv) - boq - toma - llave
    return {"botella_nitro": (botella, "#1d4fa3", "Botella de óxido nitroso de 10 libras", 7000), "llave_nitro": (llave, "#c8c5bd", "Llave de la botella", 3000), "cinchos_nitro": (cinchos, "#26272a", "Cinchos y cunas de la botella", 5000),
            "banco_nitro": (banco, None, "Prolongación del banco para la botella", 600), "poste_nitro": (poste, "#26272a", "Poste de las electroválvulas", 1000), "valvula_gas_nitro": (valv[0], "#2456b0", "Electroválvula del gas", 3000),
            "valvula_gasolina_nitro": (valv[1], "#b32520", "Electroválvula de la gasolina", 3000), "boquilla_nitro": (boq + toma, "#c9a24a", "Boquilla de mezcla y toma de gasolina", 3000), "mangueras_nitro": (trenza, "#8a8d90", "Mangueras trenzadas del óxido nitroso", 9000)}


def piezas(busca, bajos):
    lee = lambda n: trimesh.load(busca(n), process=True)
    return {"motor34": motor34(bajos), "bielas": bielas(), "juntas": juntas(lee("tornillos")), "volante": volante(), "embrague": embrague(lee), "embrague2": embrague_fuerte(lee), "bancada_arp": bancada_arp(lee("tornillos_bancada")), "correa_fuerte": {"correa_reforzada": (lee("correa"), "#2456a6", "Correa de distribución reforzada", 16000)}, "proteccion": proteccion(lee("sonda_aceite")), "radiador": radiador(), "enfriador": enfriador(lee("filtro_aceite")), "nitro": nitro()}


def main(motor, *carpetas):
    """Choques de lo nuevo con lo de fábrica que se queda, en mm3, y del motor de 3,3 litros girando de 10 en 10 grados."""
    import json
    from pathlib import Path

    import mejoras_6g72 as me
    D = json.load(open(motor))
    busca = lambda n: next(Path(c) / f"{n}.stl" for c in carpetas if (Path(c) / f"{n}.stl").exists())
    solido = lambda m: m if isinstance(m, mf.Manifold) else mf.Manifold(mf.Mesh(np.asarray(m.vertices, np.float32), np.asarray(m.faces, np.uint32)))
    lee = lambda n: solido(trimesh.load(busca(n), process=True))
    P = piezas(busca, me.pistones_bajos)
    solo = [k for k in carpetas if k in P]      # por ejemplo: ... stl3 enfriador
    P = {k: v for k, v in P.items() if not solo or k in solo}
    turbo = {n: solido(q[0]) for n, q in me.turbo_6g72.piezas().items()}
    fijas = {p["n"]: lee(p["n"]) for p in D["piezas"] if p.get("n") and p["tipo"] in ("fija", "gira", "ventilador", "llave") and not p.get("local") and p["n"] not in ("aceite", "anticongelante") and any((Path(c) / f"{p['n']}.stl").exists() for c in carpetas)}
    choca = lambda a, b: all(p < q for p, q in zip(a.bounding_box()[:3], b.bounding_box()[3:])) and all(p < q for p, q in zip(b.bounding_box()[:3], a.bounding_box()[3:])) and (a ^ b).volume()
    for k, G in P.items():
        for n, (m, *_, ) in G.items():
            m = solido(m)
            if n.startswith(("piston_34", "segmentos_34", "biela", "tornillos_biela")):
                continue
            for q, f in {**fijas, **turbo}.items():
                if q not in me.QUITA[k] and q not in me.QUITA["motor34"][:2] and (v := choca(m, f)) and v > 3:
                    print(k, n, "con", q, round(v), "mm3", [round(a) for a in (m ^ f).bounding_box()])
    if solo:
        return
    # en marcha: el 3,3 con las bielas forjadas
    largo = {n: solido(P["motor34"][n][0]) for n in ("ciguenal_largo", "ciguenal_largo_bruto", "piston_34_alto", "piston_34_bajo")}
    cig, biela = largo["ciguenal_largo"] + largo["ciguenal_largo_bruto"], une([solido(q[0]) for q in P["bielas"].values()])
    quietas = {n: fijas[n] for n in ("bloque", "bancada", "carter", "colador") if n in fijas}
    peor = {}
    for g in range(0, 360, 10):
        c = cig.rotate((-g, 0, 0))
        pares = [("cigüeñal", c, n, f) for n, f in quietas.items()]
        for i, a in enumerate(t.CILINDROS):
            for n, l in ((2 * i + 1, 1), (2 * i + 2, -1)):
                w = t.fase(n, l) - math.radians(g)
                y, z = LARGA * math.sin(w), LARGA * math.cos(w)
                d = w - math.radians(30 * l)
                h = LARGA * math.cos(d) + math.sqrt(t.BIELA ** 2 - (LARGA * math.sin(d)) ** 2)
                by, bz = h * math.sin(math.radians(30 * l)), h * math.cos(math.radians(30 * l))
                b = biela.rotate((-math.degrees(math.atan2(by - y, bz - z)), 0, 0)).translate((t.CENTRO + a - l * t.DESFASE, y, z))
                p = largo["piston_34_bajo"].rotate((0, 0, 0 if l > 0 else 180)).rotate((-30 * l, 0, 0)).translate((t.CENTRO + a - l * t.DESFASE, by, bz))
                pares += [("biela", b, "bloque", quietas["bloque"]), ("biela", b, "pistón", p), ("pistón", p, "cigüeñal", c), ("biela", b, "cárter", quietas["carter"]), ("pistón", p, "bloque", quietas["bloque"])]
        for na, a, nb, b in pares:
            v = choca(a, b) or 0
            peor[na, nb] = max(peor.get((na, nb), (0, 0)), (v, g))
    for k, (v, g) in peor.items():
        print("en marcha:", *k, round(v), "mm3 a", g, "grados")


if __name__ == "__main__":
    import sys
    main(*sys.argv[1:])
