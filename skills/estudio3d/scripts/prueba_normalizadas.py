"""Medidas de norma, roscas bien formadas y que tornillo, arandela, tuerca y rodamiento encajen: python prueba_normalizadas.py"""
import math

import normalizadas as n
from mecanica import comprobar


def falla(f, *a):
    try:
        f(*a)
    except ValueError:
        return
    raise SystemExit(f"{f.__name__}{a} debió fallar")


def caja(s, *medidas):
    assert s.is_valid and s.volume > 0, medidas
    for real, espera in zip(s.bounding_box().size, medidas):
        assert abs(real - espera) < 0.02, (real, espera)
    return s


for m, (paso, caras, cabeza, alto, dentro, fuera, grueso, dk, llave, fondo) in n.METRICA.items():
    d = float(m[1:])
    puntas = 2 * caras / math.sqrt(3)
    assert caras > d and dk > d > llave > 0 and dentro > d and fuera > dentro and fondo < d, m
    t = caja(n.tornillo(m, 40), puntas, caras, 40 + cabeza)
    caja(n.tornillo(m, 40, "allen"), dk, dk, 40 + d)
    u, a = caja(n.tuerca(m), puntas, caras, alto), caja(n.arandela(m), fuera, fuera, grueso)
    junta = {"tornillo": t, "arandela": n.cad.Pos(0, 0, -grueso) * a, "tuerca": n.cad.Pos(0, 0, -grueso - alto) * u}
    assert comprobar(junta) == [], (m, comprobar(junta))
for m in ("M3", "M8", "M12x1.25", "M24"):  # filetes completos y del tamaño justo, también con paso fino
    d = float(m[1:].split("x")[0])
    t, u = n.tornillo(m, 20, rosca=True), n.tuerca(m, rosca=True)
    corte = lambda z: sum(s.volume for s in (t & n.cad.Pos(0, 0, z) * n.cad.Box(99, 99, .01)).solids()) / .01
    paso = float(m.split("x")[1]) if "x" in m else n.METRICA[m][0]
    r, r1 = d / 2, d / 2 - 0.6134 * paso  # cresta de paso/8, fondo de paso/6 y flancos a 60 grados
    justa = math.pi * (r * r / 8 + r1 * r1 / 6 + 17 / 24 * (r * r + r * r1 + r1 * r1) / 3)
    for z in (-5, -9, -14):  # misma sección a lo largo de toda la caña
        assert abs(corte(z) / justa - 1) < 0.03, (m, z, corte(z), justa)
    assert abs(t.bounding_box().min.Z + 20) < 0.02 and u.is_valid
roscadas = {"t": n.tornillo("M8", 20, rosca=True), "u": n.cad.Pos(0, 0, -20 + 4.5 * 1.25) * n.tuerca("M8", rosca=True)}
assert comprobar(roscadas) == []
for ref, (eje, fuera, ancho) in n.RODAMIENTOS.items():
    assert 0 < eje < fuera and ancho < fuera
    if ref.startswith("6") and len(ref) == 4 and int(ref[2:]) > 3:
        assert eje == 5 * int(ref[2:]), ref  # las dos últimas cifras dan el eje
for ref in ("623", "608", "6204", "6310"):
    eje, fuera, ancho = n.RODAMIENTOS[ref]
    r = caja(n.rodamiento(ref), fuera, fuera, ancho)
    partes = {str(i): s for i, s in enumerate(r.solids())}
    assert len(partes) >= 8 and comprobar(partes) == [], (ref, comprobar(partes))
    assert comprobar({"r": r}, {"r": {"diametro_eje": (eje, "ISO 15"), "diametro": (fuera, "ISO 15")}}) == []
caja(n.rodamiento("6204-2RS"), 47, 47, 14)
falla(n.tornillo, "M7", 20)
falla(n.tornillo, "M8", 1)
falla(n.tornillo, "M8x2", 20)
falla(n.tornillo, "M8", 20, "torx")
falla(n.rodamiento, "9999")
print("OK")
