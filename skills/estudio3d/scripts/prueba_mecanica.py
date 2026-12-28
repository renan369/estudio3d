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
    nombres = list(t)
    for i, a in enumerate(nombres):
        for b in nombres[i + 1:]:
            ca, cb = t[a].bounding_box(), t[b].bounding_box()
            if ca.min.X < cb.max.X and cb.min.X < ca.max.X:
                assert choque(t[a], t[b]) < 0.01, (n, angulo, a, b, choque(t[a], t[b]))
arriba, abajo = (m.tren(1, angulo=g)["piston1"].bounding_box().max.Z for g in (0, 180))
assert abs(arriba - abajo - 86) < 1e-3  # recorre justo la carrera
falla(m.engranaje, 8)
falla(m.engranaje, 20, eje=60)
falla(m.resorte, 30, 4, 20, 6)
falla(m.valvula, 20, 12, 100)
falla(m.tren, 7)
falla(m.tren, 4, largo_biela=60)
print("OK")
