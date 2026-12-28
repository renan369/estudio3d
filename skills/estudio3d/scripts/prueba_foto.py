"""Fotos sintéticas de piezas con medidas conocidas (perspectiva, luz desigual y ruido): python prueba_foto.py"""
import tempfile
from pathlib import Path

import build123d as cad
import cv2
import numpy as np

import foto
import mecanica


def puntos(cara, k, centro):
    n = lambda a: 2 if a.geom_type == cad.GeomType.LINE else 40
    hilos = [cara.outer_wire(), *cara.inner_wires()]
    return [np.int32([[(centro[0] + q.X * k) * 16, (centro[1] - q.Y * k) * 16] for a in h.order_edges()
                      for q in (a.position_at(t) for t in np.linspace(0, 1, n(a)))]) for h in hilos]


def fotografiar(ruta, solido, color, inclinada=True, k=8):
    """La sección de la pieza sobre una A4, en una mesa oscura, vista de lado."""
    cara = max((solido & cad.Rectangle(500, 500)).faces(), key=lambda f: f.area)
    hoja = np.full((297 * k, 210 * k, 3), 235, np.uint8)
    cv2.fillPoly(hoja, puntos(cara, k, (105 * k, 148 * k)), color, cv2.LINE_AA, 4)
    q = np.float32([(420, 260), (1500, 330), (1690, 1900), (250, 1800)] if inclinada else [(300, 200), (1500, 200), (1500, 1897), (300, 1897)])
    m = cv2.getPerspectiveTransform(np.float32([(0, 0), (210 * k, 0), (210 * k, 297 * k), (0, 297 * k)]), q)
    f = cv2.warpPerspective(hoja, m, (1900, 2200), borderValue=(45, 50, 60), flags=cv2.INTER_AREA).astype(float)
    f *= np.linspace(.82, 1, 1900)[None, :, None]  # luz de un lado
    f += np.random.default_rng(1).normal(0, 4, f.shape)
    cv2.imwrite(str(ruta), np.clip(f, 0, 255).astype(np.uint8))
    return ruta


def cerca(a, b, tol):
    assert abs(a - b) <= tol, (a, b)


with tempfile.TemporaryDirectory() as t:
    t = Path(t)
    for z, mod, eje in ((20, 3, 12), (45, 2, 20), (13, 5, 15)):
        real = mecanica.engranaje(z, mod, 10, eje)
        f = fotografiar(t / "g.png", cad.Pos(0, 0, -5) * real, (70, 150, 190))
        d = foto.medir(*foto.enderezar(f), revision=t / "r.png")
        g = d["engranaje"]
        assert (g["dientes"], g["modulo"]) == (z, mod), g
        cerca(g["exterior"], mod * (z + 2), .5)
        cerca(d["agujeros"][0]["diametro"], eje, .3)
        assert "laton" in d["material"]["candidatos"] and not d["avisos"], d
        cerca(foto.solido(d, 10).volume / real.volume, 1, .02)
        assert (t / "r.png").stat().st_size

    placa = cad.Box(100, 60, 5) - cad.Pos(-35, 15, 0) * cad.Cylinder(5, 9) - cad.Pos(30, -10, 0) * cad.Cylinder(8, 9)
    placa -= cad.Pos(0, 10, 0) * cad.Box(20, 12, 9)
    f = fotografiar(t / "p.png", placa, (130, 128, 125))
    d = foto.medir(*foto.enderezar(f))
    cerca(d["ancho"], 100, .5), cerca(d["alto"], 60, .5)
    assert d["engranaje"] is None and d["diametro"] is None and len(d["ventanas"]) == 1 and len(d["agujeros"]) == 2
    for a, (dm, x, y) in zip(d["agujeros"], ((16, 30, -10), (10, -35, 15))):
        cerca(a["diametro"], dm, .3), cerca(a["x"], x, .4), cerca(a["y"], y, .4)
    s = foto.solido(d, 5)
    assert s.is_valid
    cerca(s.volume / placa.volume, 1, .02)

    # disco, con la escala dada por el ancho y no por la hoja
    img = np.full((900, 900, 3), 240, np.uint8)
    cv2.circle(img, (450, 450), 300, (40, 40, 200), -1, cv2.LINE_AA)
    cerca(foto.medir(img, ancho=50)["diametro"], 50, .2)
    cerca(foto.medir(img, referencia=((150, 450), (750, 450), 50))["ancho"], 50, .3)

    # torno: la válvula de lado recupera su volumen
    v = mecanica.valvula(34, 6, 110)
    lado = cad.Pos(0, -55, 0) * cad.Rot(-90, 0, 0) * v
    d = foto.medir(*foto.enderezar(fotografiar(t / "v.png", lado, (120, 120, 120), False)))
    cerca(foto.revolucion(d).volume / v.volume, 1, .04)

    for f in (lambda: foto.medir(np.full((400, 400, 3), 200, np.uint8), ancho=1), lambda: foto.medir(img),
              lambda: foto._abrir(__file__)):
        try:
            f()
        except ValueError:
            continue
        raise SystemExit("aceptó una foto inservible")
print("OK")
