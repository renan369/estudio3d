"""python prueba_planos.py"""
import tempfile
from pathlib import Path

import build123d as cad
import ezdxf
import planos
from build123d import Box, Cylinder, Pos, Rot

s = Box(120, 80, 12) + Pos(0, 0, 21) * Cylinder(20, 30)
s -= Pos(0, 0, 10) * Cylinder(10, 80)
for x in (-48, 48):
    for y in (-28, 28):
        s -= Pos(x, y, 0) * Cylinder(4.1, 12)
s -= Pos(0, -40, 0) * Rot(90, 0, 0) * Cylinder(2.5, 20)
c, parciales = planos._cilindros(s)
assert parciales == []
assert sorted((round(2 * q[2], 2), round(q[3], 2), q[4], q[5]) for q in c) == [
    (5, 10, True, False), *[(8.2, 12, True, True)] * 4, (20, 42, True, True), (40, 30, False, False)], c
with tempfile.TemporaryDirectory() as t:
    assert planos.plano(Path(t) / "p", s, "Brida (prueba)", "Aluminio 6061") == []
    assert (Path(t) / "p.pdf").read_bytes().startswith(b"%PDF")
    d = ezdxf.readfile(Path(t) / "p.dxf")
    textos = {q.dxf.text for q in d.modelspace().query("TEXT")}
    assert {"120", "80", "42", "4× Ø8.2 PASANTE", "Ø20 PASANTE", "Ø40", "Ø5 PROF. 10", "12", "108", "68"} <= textos, textos
    # la geometría del DXF está en mm reales: el contorno inferior del frente mide 120
    largos = [abs(p[1][0] - p[0][0]) for p in (list(q.get_points()) for q in d.modelspace().query('LWPOLYLINE[layer=="VISIBLE"]')) if len(p) == 2]
    assert any(abs(l - 120) < 1e-3 for l in largos), largos
    # agujero escalonado para tornillo: solo el estrecho atraviesa
    tornillo = Box(40, 40, 20) - Cylinder(3, 20) - Pos(0, 0, 7) * Cylinder(6, 6)
    planos.plano(Path(t) / "t", tornillo, "Tornillo")
    textos = {q.dxf.text for q in ezdxf.readfile(Path(t) / "t.dxf").modelspace().query("TEXT")}
    assert {"Ø6 PASANTE", "Ø12 PROF. 6"} <= textos, textos
    # escalones acotados, y aviso de lo que no se sabe medir
    escalon = Box(60, 40, 20) - Pos(20, 0, 10) * Box(30, 40, 14)
    assert planos.plano(Path(t) / "e", escalon, "Escalón") == []
    textos = {q.dxf.text for q in ezdxf.readfile(Path(t) / "e.dxf").modelspace().query("TEXT")}
    assert {"35", "13"} <= textos, textos
    raro = cad.fillet(Box(60, 40, 20).edges().filter_by(cad.Axis.Z), 8) - Pos(0, 0, 10) * cad.Sphere(5)
    assert planos.plano(Path(t) / "r", raro, "Raro") == ["Redondeos sin acotar: R8", "1 caras inclinadas o curvas sin acotar"]
    muchos = Box(300, 40, 5)
    for i in range(9):
        muchos -= Pos(-130 + i * 30, 0, 0) * Cylinder(3, 5)
    assert planos.plano(Path(t) / "m", muchos, "Regleta") == ["ARRIBA: 3 posiciones en X sin acotar"]
    try:
        planos.plano(Path(t) / "v", Box(1, 1, 1) - Box(2, 2, 2), "vacío")
        raise SystemExit("aceptó un sólido vacío")
    except ValueError:
        pass
print("OK")
