"""Cónicos, planetario, correas, cadenas, motor completo y choques en movimiento: python prueba_transmision.py [solidos] [movimiento] [linea] [uve]"""
import math
import sys
import time

import bpy
import build123d as cad
import estudio3d as e
import mecanica as m
import movimiento as v
import numpy as np
import transmision as t


def falla(f, *a, **k):
    try:
        f(*a, **k)
    except ValueError:
        return
    raise SystemExit(f"{f.__name__}{a} debió fallar")


def pisa(a, b):
    c = a & b
    return sum(x.volume for x in c.solids()) if c else 0


def montar(poleas, giros, hacer):
    return {f"p{i}": cad.Pos(0, *p[:2]) * cad.Rot(g, 0, 0) * hacer(i) for i, (p, g) in enumerate(zip(poleas, giros))}


def en_escena(piezas):
    e.nueva()
    return {n: e.pieza(n, s) for n, s in piezas.items()}


def solidos():
    for z1, z2 in ((20, 40), (17, 31), (24, 24)):
        a, b = t.pareja_conica(z1, z2, 2, 8, 6, 6)
        assert a.is_valid and b.is_valid
        for g in (0, 4):  # engranan paradas y girando
            assert pisa(cad.Rot(0, 0, g) * a, cad.Rot(-g * z1 / z2, 0, 0) * b) < .01, (z1, z2, g)
        assert pisa(cad.Rot(0, 0, 90 / z1) * a, b) > 1  # y fuera de su sitio no
    falla(t.conico, 20, 40, 2, 30)
    for dientes in ((18, 18, 3), (20, 16, 4)):
        assert m.comprobar(t.planetario(*dientes, 2, 6)) == []
    falla(t.planetario, 18, 17, 3)
    falla(t.planetario, 12, 30, 6)

    largo, en, donde = t.trazado([(0, 0, 20), (100, 0, 20)])
    assert abs(largo - 200 - 20 * math.pi) < 1e-9
    tensor = [(0, 0, 50), (150, 0, 50), (75, 20, 20, -1)]
    largo, en, donde = t.trazado(tensor)
    s = np.linspace(0, largo, 200, endpoint=False)
    vuelta, fuera = donde(en(s, 1.5))
    assert abs(vuelta - s).max() < 1e-6 and abs(fuera - 1.5).max() < 1e-6
    assert abs(np.hypot(*np.diff(en(s), axis=0).T) - largo / 200).max() < .02 * largo / 200  # sin saltos
    falla(t.trazado, [(0, 0, 50), (10, 0, 50)][:1])
    falla(t.trazado, [(0, 0, 90), (10, 0, 20)])
    falla(t.correa, [(0, 0, 51), (150, 60, 102)])

    d = lambda z: z * 8 / math.pi
    poleas = t.ajustar([(0, 0, d(20)), (150, 60, d(40)), (40, 60, 40, -1)], 8, 2)
    c, giros = t.correa(poleas)
    piezas = montar(poleas[:2], giros, lambda i: t.polea((20, 40)[i], 8, 20, 20))
    assert c.is_valid and m.comprobar({"correa": c, "tensor": cad.Pos(0, *poleas[2][:2]) * cad.Rot(0, 90, 0) * cad.Cylinder(20 - .19 * 8, 20), **piezas}) == []
    poleas = t.ajustar([(0, 0, t.diametro_pinon(15, 12.7)), (150, 20, t.diametro_pinon(30, 12.7))], 12.7, de_cadena=True)
    c, giros = t.cadena(poleas)
    assert m.comprobar({"cadena": c, **montar(poleas, giros, lambda i: t.pinon((15, 30)[i], eje=20))}) == []


def movimiento():
    # correa y cadena: a media vuelta, cada diente está en un hueco; con la correa quieta, no
    for de_cadena in (False, True):
        paso = 12.7 if de_cadena else 8
        d = (lambda z: t.diametro_pinon(z, paso)) if de_cadena else lambda z: z * paso / math.pi
        poleas = t.ajustar([(0, 0, d(18)), (130, 30, d(27))], paso, de_cadena=de_cadena)
        c, giros = (t.cadena if de_cadena else t.correa)(poleas, paso)
        o = en_escena({"c": c, **montar(poleas, giros, lambda i: t.pinon((18, 27)[i]) if de_cadena else t.polea((18, 27)[i], paso))})
        for i, z in enumerate((18, 27)):
            v.rotar(o[f"p{i}"], (1, 0, 0), {1: 0, 41: 360 * 18 / z / 2}, punto=(0, poleas[i][0] / 1000, poleas[i][1] / 1000))
        mira = (1, 8, 15, 28)
        assert any("c" in x[:2] for x in v.choques(cuadros=mira, margen=5e-4)), "sin moverla debería chocar"
        v.mover_correa(o["c"], poleas, 9 * paso, paso, 40, de_cadena=de_cadena)
        assert v.choques(cuadros=mira, margen=5e-4) == [], v.choques(cuadros=mira, margen=5e-4)
    falla(v.mover_correa, e.caja("lejos", pos=(0, 5, 5)), poleas, 10)

    o = en_escena(t.planetario(18, 18, 3, 2, 6))
    v.planetario(o, 18, 18, 24)
    assert v.choques(cuadros=(1, 5, 12, 20)) == []
    antes = v._centro(o["planeta1"])
    v.ir_a(25)  # una vuelta del sol: el portasatélites da 1/4
    assert abs(math.degrees(antes.xy.angle_signed(v._centro(o["planeta1"]).xy)) + 90) < .5

    # choques: cruce solo a mitad de camino, pieza metida dentro de otra y objeto que se deforma
    e.nueva()
    a, b = e.caja("a", bisel=0), e.caja("b", pos=(3, 0, 0), bisel=0)
    e.animar(b, "location", {1: (3, 0, 0), 11: (0, 0, 0), 21: (3, 0, 0)}, "LINEAR")
    e.caja("apoyada", pos=(0, 0, 1), bisel=0)
    e.caja("dentro", (.1,) * 3, pos=(0, 0, 1), bisel=0)
    assert sorted(v.choques(cuadros=(1, 11, 21))) == [("a", "b", [11]), ("apoyada", "dentro", [1, 11, 21])]
    v.gesto(a, "crece", {1: 0, 5: 1}, lambda p: e.Vector((p.x * 9, p.y, p.z)))
    assert ("a", "b", [6]) in v.choques([a, b], (1, 6))


def motor(**medidas):
    inicio = time.time()
    piezas, marcha = t.motor(**medidas)
    assert time.time() - inicio < 25, time.time() - inicio
    n, enciende = len(marcha["cilindros"]), t._turnos(m.codos(medidas["cilindros"], medidas.get("v")))
    assert sorted(enciende) == [720 / n * i for i in range(n)], enciende
    assert all(s.is_valid for s in piezas.values()) and m.comprobar(piezas) == []
    o = {k: e.pieza(k, s, tolerancia=.05) for k, s in piezas.items()}
    v.arrancar(o, marcha=marcha, cuadros=144)
    quietas = {k: v._centro(x) for k, x in o.items()}
    mal = v.choques(cuadros=(1, 14, 38, 59, 83, 111, 130), margen=4e-4)
    assert mal == [], mal
    for i, t0 in enumerate(enciende, 1):  # al encender, pistón arriba y las dos válvulas cerradas
        sube = {c: v._centro(o[f"piston{i}"]).length for c in (1 + round(t0 / 5), 1 + round(t0 / 5) + 9) if v.ir_a(c) is None}
        assert max(sube, key=sube.get) == 1 + round(t0 / 5)
    v.ir_a(145)  # dos vueltas: todo vuelve a su sitio
    assert all((v._centro(x) - quietas[k]).length < 2e-4 for k, x in o.items() if k != "correa")
    v.ir_a(1 + 94)  # la válvula de admisión del cilindro 1, casi a tope a los 470 grados
    assert .9 * marcha["valvulas"][0][4] < 1000 * (v._centro(o["admision1"]) - quietas["admision1"]).length < marcha["valvulas"][0][4] + .01


def linea():
    e.nueva()
    motor(cilindros=4)


def uve():
    e.nueva()
    motor(cilindros=6, diametro=91.1, carrera=76, v=60, largo_biela=141, paso=108)


for nombre in (sys.argv[1:] or ["solidos", "movimiento", "linea", "uve"]) if __name__ == "__main__" else ():
    globals()[nombre]()
print("OK")
