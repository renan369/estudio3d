"""Fotos sintéticas de piezas con medidas conocidas (perspectiva, luz desigual y ruido): python prueba_foto.py"""
import functools
import http.server
import tempfile
import threading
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

    # la cara de arriba de una pieza gruesa, vista por una cámara conocida, se mide sin agrandar ni sumar los costados
    f, alto_c, e, k = 2000.0, 450.0, 20.0, np.array([[2000.0, 0, 950], [0, 2000.0, 1100], [0, 0, 1]])
    a = np.radians(12)
    giro = np.array([[1, 0, 0], [0, np.cos(a), -np.sin(a)], [0, np.sin(a), np.cos(a)]])
    ver = lambda x, y, z: (lambda p: p[:2] / p[2])(k @ (giro @ np.array([x, y, -z]) + (0, 0, alto_c)))
    img = np.full((2200, 1900, 3), (45, 50, 60), np.uint8)
    pinta = lambda pts, color: cv2.fillPoly(img, [np.int32(np.array(pts) * 16)], color, cv2.LINE_AA, 4)
    pinta([ver(x, y, 0) for x, y in ((-105, -148.5), (105, -148.5), (105, 148.5), (-105, 148.5))], (235, 235, 235))
    for z in np.linspace(0, e, 80):
        pinta([ver(x, y, z) for x, y in ((-40, -30), (40, -30), (40, 30), (-40, 30))], (40, 60, 190))
    aro = [(18 + 10 * np.cos(g), 9 + 10 * np.sin(g)) for g in np.linspace(0, 2 * np.pi, 90)]
    pinta([ver(x, y, e) for x, y in aro], (235, 235, 235))  # agujero cuya pared refleja la hoja: no debe agrandarse
    cv2.imwrite(str(t / "gruesa.png"), img)
    d = foto.medir(*foto.enderezar(t / "gruesa.png", espesor=e))
    cerca(d["ancho"], 80, .8), cerca(d["alto"], 60, .8), cerca(d["agujeros"][0]["diametro"], 20, .4)
    assert foto.medir(*foto.enderezar(t / "gruesa.png"))["ancho"] > 82  # sin el espesor sale agrandada

    # metal gris en hoja blanca: ni la sombra suma, ni tapa los agujeros; con bisel no se inventa el borde
    def gris(bisel):
        luz = np.full((900, 1300), 210, np.float32)
        sombra = np.zeros_like(luz)
        cv2.rectangle(sombra, (220, 212), (1022, 688), 1, -1)
        luz -= 26 * cv2.GaussianBlur(sombra, (0, 0), 5)
        cv2.rectangle(luz, (200, 200), (1000, 680), 177, -1)
        if bisel:
            cv2.rectangle(luz, (206, 206), (994, 674), 160, 12)
        cv2.circle(luz, (400, 400), 60, 210, -1)
        media = np.zeros_like(luz)
        cv2.circle(media, (400, 400), 60, 1, -1)
        cv2.circle(media, (425, 400), 60, 0, -1)  # media luna de sombra dentro del agujero
        luz -= 26 * cv2.GaussianBlur(media, (0, 0), 3) * (luz > 200)
        cv2.circle(luz, (750, 450), 50, 150, -1)  # hueco ciego: se avisa, no se cuenta
        luz = cv2.GaussianBlur(luz, (3, 3), 0) + np.random.default_rng(2).normal(0, 1, luz.shape)
        return cv2.cvtColor(np.clip(luz, 0, 255).astype(np.uint8), cv2.COLOR_GRAY2BGR)
    d = foto.medir(gris(False), mm_px=.1)
    cerca(d["ancho"], 80, .5), cerca(d["alto"], 48, .5)
    assert len(d["agujeros"]) == 1 and any("Hueco redondo" in a for a in d["avisos"]), d
    cerca(d["agujeros"][0]["diametro"], 12, .5)
    limpia = np.full((900, 1300, 3), 210, np.uint8)
    cv2.rectangle(limpia, (200, 200), (1000, 680), (40, 40, 40), -1)
    cv2.circle(limpia, (400, 400), 60, (210, 210, 210), -1, cv2.LINE_AA)
    cerca(foto.medir(limpia, mm_px=.1)["agujeros"][0]["diametro"], 12.1, .15)  # 121 px dibujados; sin sombra no se toca
    d = foto.medir(gris(True), mm_px=.1)
    assert d["ancho"] > 79.5 and any("borde dudoso" in a for a in d["avisos"]), d

    # video: un cuadro por tramo, el nítido y no el borroso
    v = cv2.VideoWriter(str(t / "v.avi"), cv2.VideoWriter_fourcc(*"MJPG"), 10, (320, 240))
    for i in range(40):
        c = np.zeros((240, 320, 3), np.uint8)
        cv2.rectangle(c, (20 + 5 * i, 80), (80 + 5 * i, 160), (0, 0, 255) if i < 20 else (0, 255, 0), -1)
        v.write(cv2.GaussianBlur(c, (31, 31), 0) if i % 5 else c)
    v.release()
    hechos, lamina = foto.cuadros(t / "v.avi", t / "cuadros", 4)
    assert [round(s * 10) % 5 for s, _ in hechos] == [0] * 4 and lamina.exists(), hechos
    rojo, verde = (cv2.imread(str(hechos[k][1])).reshape(-1, 3).max(0) for k in (0, 3))
    assert rojo[2] > 200 > rojo[1] and verde[1] > 200 > verde[2]

    # enlaces: trae el archivo tal cual y rechaza páginas y rutas locales
    (t / "p.html").write_text("<html></html>")
    s = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(type(
        "Callado", (http.server.SimpleHTTPRequestHandler,), {"log_message": lambda *a: None}), directory=str(t)))
    threading.Thread(target=s.serve_forever, daemon=True).start()
    web = f"http://127.0.0.1:{s.server_port}/"
    assert foto.bajar(web + "gruesa.png?x=1", t / "web").read_bytes() == (t / "gruesa.png").read_bytes()
    for malo in (web + "p.html", (t / "gruesa.png").as_uri()):
        try:
            foto.bajar(malo, t / "web")
        except ValueError:
            continue
        raise SystemExit(f"aceptó {malo}")
    s.shutdown()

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
