"""Medidas, solidez y que nada se atraviese: python prueba_mecanica.py"""
import math

import mecanica as m


def falla(f, *a, **k):
    try:
        f(*a, **k)
    except ValueError:
        return
    raise SystemExit(f"{f.__name__}{a}{k} debió fallar")


def sano(s, *medidas):
    assert s.is_valid and s.volume > 0 and len(s.solids()) == 1, (s.is_valid, len(s.solids()))
    for real, espera in zip(s.bounding_box().size, medidas):
        assert espera is None or abs(real - espera) < 0.02 * espera, (real, espera)
    return s


def choque(a, b):
    c = a & b
    return sum(x.volume for x in c.solids()) if c else 0


sano(m.engranaje(20, 2, 10, 8), 44, None, 10)
for z in (12, 16, 26, 41, 42, 43, 80):  # la raíz queda por debajo, junto y por encima del círculo base
    g = sano(m.engranaje(z, 2, 3))
    teorico = math.pi * z * z * 3  # el diente compensa el hueco: volumen cercano al del cilindro primitivo
    assert 0.8 < g.volume / teorico < 1, (z, g.volume / teorico)
sano(m.engranaje(60, 1), 62, 62, 10)
sano(m.engranaje(24, 2, 15, helice=20), None, None, 15)
for z1, z2, h in ((20, 40, 0), (17, 33, 0), (18, 30, 20)):
    a, b, d = m.pareja(z1, z2, 2, 8, helice=h)
    assert abs(d - (z1 + z2) / math.cos(math.radians(h))) < 1e-9
    assert choque(a, b) < 0.01, (z1, z2, h, choque(a, b))
    # y engranan de verdad: con un cuarto de diente de desfase sí se atraviesan
    assert choque(m.cad.Rot(0, 0, 90 / z1) * a, b) > 1
    for giro in (3, 7):  # siguen sin tocarse al girar con su relación
        a2 = m.cad.Rot(0, 0, giro) * a
        b2 = m.cad.Pos(d, 0, 0) * m.cad.Rot(0, 0, -giro * z1 / z2) * m.cad.Pos(-d, 0, 0) * b
        assert choque(a2, b2) < 0.01, (z1, z2, h, giro, choque(a2, b2))
sano(m.piston(86), 86, 86, 0.72 * 86)
sano(m.biela(150, 48, 22, 24), 24)
sano(m.valvula(34, 6, 110), 34, 34, 110)
sano(m.resorte(30, 4, 50, 6), 30, 30, 50)
sano(m.arbol_levas(300, 26, 34, 9, [(40, 16, 0), (90, 16, 120)]), 300)
for n, angulo in ((4, 0), (4, 50), (3, 95), (1, 180)):
    t = m.tren(n, angulo=angulo)
    for s in t.values():
        sano(s)
    assert m.comprobar(t) == [], (n, angulo)
arriba, abajo = (m.tren(1, angulo=g)["piston1"].bounding_box().max.Z for g in (0, 180))
assert abs(arriba - abajo - 86) < 1e-3  # recorre justo la carrera
# motores en V: explosiones a intervalos iguales, sin choques, y las medidas pedidas (las del 6G72, de su manual de taller)
for n, v in ((6, 60), (6, 90), (8, 90), (8, 60), (10, 72), (12, 60)):
    turnos = sorted(round(-x) % 360 for f in m.FASES_V[n] for x in (f, f - 720 / n))  # grado en que cada pistón está arriba
    assert turnos == sorted(int(720 / n * i) % 360 for i in range(n)), (n, turnos)
real = dict(diametro=91.1, carrera=76, largo_biela=141, v=60, paso=108, apoyo=60, muneca=50, bulon=22)
for angulo in (0, 100, 215):
    t = m.tren(6, angulo=angulo, **real)
    for s in t.values():
        sano(s)
    assert m.comprobar(t, {
        "ciguenal": {"diametro_apoyo": (60, "manual"), "diametro_muneca": (50, "manual"), "entre_ejes": (38, "manual")},
        "piston1": {"diametro": (91.1, "manual")}, "biela4": {"entre_ejes": (141, "manual")},
        "bulon6": {"diametro": (22, "manual")}}) == [], angulo
    for k, g in ((1, 0), (2, 120), (3, 240), (4, 0), (5, 120), (6, 240)):  # enciende 1-2-3-4-5-6
        giro = m.cad.Rot(30 if k % 2 == 0 else -30, 0, 0)  # endereza la bancada
        alto = (giro * t[f"piston{k}"]).bounding_box()
        assert abs(alto.center().Y) < 1e-3, (k, alto.center())
        assert (abs(alto.max.Z - 38 - 141 - 0.42 * 91.1) < 1e-3) == (angulo == g), (k, angulo)
sano(m.tren(8, v=90)["ciguenal"])
# y comprobar avisa de lo que está mal
avisos = m.comprobar({"a": m.cad.Box(10, 10, 10), "b": m.cad.Pos(9, 0, 0) * m.cad.Box(10, 10, 10), "c": m.cad.Pos(14, 0, 9.9) * m.cad.Cylinder(4, 10)},
                     {"a": {"x": (12, "catálogo"), "y": 10}, "b": {"diametro": (3, "foto")}, "c": {"diametro": (8, "foto")}})
assert avisos == ["a: x mide 10.00, real 12", "a: y 10 es estimada, sin fuente", "b: diametro no se encuentra, real 3",
                  "a y b se atraviesan: 100.00 mm3", *avisos[4:]] and len(avisos) == 5 and "b y c" in avisos[4], avisos
falla(m.comprobar, {"a": m.cad.Box(1, 1, 1)}, {"b": {"x": 1}})
falla(m.comprobar, {"a": m.cad.Box(1, 1, 1)}, {"a": {"ancho": 1}})
falla(m.tren, 4, v=60)
falla(m.tren, 6, v=30)
falla(m.tren, 4, paso=80)
falla(m.ciguenal, 80, 55, 50, 45, 25, [(0, 60)], entre=8)
falla(m.engranaje, 8)
falla(m.engranaje, 20, eje=60)
falla(m.resorte, 30, 4, 20, 6)
falla(m.valvula, 20, 12, 100)
falla(m.tren, 7)
falla(m.tren, 4, largo_biela=60)
print("OK")
