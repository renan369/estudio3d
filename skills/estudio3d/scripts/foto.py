"""De una foto a medidas y a un sólido: contorno, agujeros, engranajes y color.

    python foto.py pieza.jpg --a4 --espesor 10 --salida salida     # pieza sobre una hoja A4 (corrige la perspectiva)
    python foto.py pieza.jpg --ancho 44 --espesor 10               # se conoce el ancho real de la pieza

Mide siluetas planas: el espesor, los huecos ciegos y lo que no se ve hay que pedirlo o tomarlo de otra foto.
Las cotas escritas en un plano o catálogo las lee Claude mirando la imagen; mandan sobre lo medido en píxeles.
"""
import argparse
import json
import math
from pathlib import Path

import build123d as cad
import cv2
import numpy as np

import mecanica

A4 = (210, 297)
MODULOS = (.3, .4, .5, .6, .7, .8, 1, 1.25, 1.5, 1.75, 2, 2.25, 2.5, 2.75, 3, 3.5, 4, 4.5, 5, 5.5, 6, 7, 8, 9, 10, 12, 16, 20)


def _abrir(ruta, lado=2400):
    img = cv2.imdecode(np.fromfile(ruta, np.uint8), cv2.IMREAD_COLOR)  # respeta el giro EXIF y las rutas con tildes
    if img is None:
        raise ValueError(f"No es una imagen legible: {ruta}")
    k = lado / max(img.shape[:2])
    return cv2.resize(img, None, fx=k, fy=k, interpolation=cv2.INTER_AREA) if k < 1 else img


def _guardar(ruta, img):
    ruta = Path(ruta)
    ruta.parent.mkdir(parents=True, exist_ok=True)
    cv2.imencode(ruta.suffix, img)[1].tofile(ruta)
    return ruta


def cuadricula(ruta, salida, paso=100):
    """Copia con regla de píxeles, para que Claude lea coordenadas (`referencia`, `esquinas`) mirando la imagen."""
    img = _abrir(ruta)
    alto, ancho = img.shape[:2]
    for v in range(0, max(alto, ancho), paso):
        for a, b, t in (((v, 0), (v, alto), (v + 3, 14)), ((0, v), (ancho, v), (3, v + 14))):
            cv2.line(img, a, b, (0, 0, 255), 1)
            cv2.putText(img, str(v), t, cv2.FONT_HERSHEY_SIMPLEX, .45, (0, 0, 255), 1, cv2.LINE_AA)
    return _guardar(salida, img)


def _esquinas_hoja(img):
    gris = cv2.GaussianBlur(cv2.cvtColor(img, cv2.COLOR_BGR2GRAY), (7, 7), 0)
    _, claro = cv2.threshold(gris, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    contornos, _ = cv2.findContours(claro, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    hoja = cv2.convexHull(max(contornos, key=cv2.contourArea))
    q = cv2.approxPolyDP(hoja, 0.02 * cv2.arcLength(hoja, True), True).reshape(-1, 2)
    if len(q) != 4 or cv2.contourArea(q) < 0.1 * gris.size:
        raise ValueError("No encuentro la hoja entera: fondo oscuro, las 4 esquinas visibles, o pasar `esquinas`")
    if (q <= 2).any() or (q >= np.array(gris.shape[::-1]) - 3).any():
        raise ValueError("La hoja toca el borde de la foto: deben verse sus 4 esquinas")
    return q


def enderezar(ruta, hoja=A4, esquinas=None):
    """(imagen vista desde arriba, mm por píxel) a partir de una hoja o rectángulo de medidas `hoja` en mm.
    `esquinas`: sus 4 puntos en píxeles (los de `cuadricula`); sin ellas, busca la hoja clara más grande."""
    img = _abrir(ruta)
    q = np.float32(_esquinas_hoja(img) if esquinas is None else esquinas)
    c = q - q.mean(0)
    q = q[np.argsort(np.arctan2(c[:, 1], c[:, 0]))]  # en orden de giro
    lados = np.linalg.norm(q - np.roll(q, -1, 0), axis=1)
    if (lados[0] + lados[2] > lados[1] + lados[3]) != (hoja[0] > hoja[1]):
        q = np.roll(q, -1, 0)  # que el lado largo de la foto sea el largo de la hoja
    mm_px = max(hoja) / 2400
    w, h = hoja[0] / mm_px, hoja[1] / mm_px
    m = cv2.getPerspectiveTransform(q, np.float32([(0, 0), (w, 0), (w, h), (0, h)]))
    plana = cv2.warpPerspective(img, m, (round(w), round(h)), flags=cv2.INTER_CUBIC)
    borde = round(3 / mm_px)  # fuera el canto de la hoja
    return plana[borde:-borde, borde:-borde], mm_px


def _silueta(img):
    """Máscara de la pieza: lo que se aparta del color del borde de la imagen, con sus huecos."""
    lab = cv2.cvtColor(cv2.GaussianBlur(img, (5, 5), 0), cv2.COLOR_BGR2LAB).astype(np.float32)
    n = max(4, min(img.shape[:2]) // 50)
    marco = np.concatenate([x.reshape(-1, 3) for x in (lab[:n], lab[-n:], lab[:, :n], lab[:, -n:])])
    dif = np.linalg.norm((lab - np.median(marco, 0)) * (0.7, 1.3, 1.3), axis=2)  # pesa menos la luz: resta sombras
    dif = np.clip(dif, 0, 255).astype(np.uint8)
    umbral, m = cv2.threshold(dif, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    if umbral < 6:
        raise ValueError("La pieza no se distingue del fondo: usar un fondo liso de otro color")
    m = cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
    _, zonas, datos, _ = cv2.connectedComponentsWithStats(m)
    if len(datos) < 2:
        raise ValueError("No encuentro ninguna pieza")
    return np.uint8(zonas == 1 + np.argmax(datos[1:, cv2.CC_STAT_AREA])) * 255


def _circulo(c):
    """(centro, diámetro) en píxeles si el contorno es redondo; None si no."""
    m = cv2.moments(c)
    centro = np.array([m["m10"], m["m01"]]) / m["m00"]
    r = np.linalg.norm(c.reshape(-1, 2) - centro, axis=1)
    return (centro, 2 * math.sqrt(m["m00"] / math.pi)) if np.ptp(np.percentile(r, (2, 98))) < 0.06 * r.mean() + 1.5 else None


def _dientes(c, mm_px, avisos):
    """Lee un engranaje en el contorno: dientes, diámetros y módulo. None si no lo parece."""
    m = cv2.moments(c)
    p = c.reshape(-1, 2) - np.array([m["m10"], m["m01"]]) / m["m00"]
    ang, r = np.arctan2(p[:, 1], p[:, 0]), np.linalg.norm(p, axis=1)
    orden = np.argsort(ang)
    r = np.interp(np.linspace(-math.pi, math.pi, 8192, False), ang[orden], r[orden], period=math.tau)
    punta, raiz = np.percentile(r, 97), np.percentile(r, 3)
    espectro = np.fft.rfft(r - r.mean())
    onda = np.abs(espectro)
    z = int(np.argmax(onda[:400]))
    espectro[4 * z + 1:] = 0  # sin el ruido del borde, que añadiría cruces falsos
    arriba = np.fft.irfft(espectro) > 0
    if z < 6 or not 0.02 < (punta - raiz) / punta < 0.4 or np.sum(arriba & ~np.roll(arriba, 1)) != z:
        return None
    if onda[2] > 0.15 * onda[z]:
        avisos.append("El engranaje sale ovalado: foto inclinada; usar hoja A4 o tomarla desde arriba")
    exterior, fondo = 2 * punta * mm_px, 2 * raiz * mm_px
    exacto = exterior / (z + 2)
    modulo = min(MODULOS, key=lambda x: abs(math.log(x / exacto)))
    if abs(modulo / exacto - 1) > 0.04:
        avisos.append(f"Módulo medido {exacto:.2f}, no normalizado: revisar la escala, o es helicoidal o en pulgadas")
        modulo = round(exacto, 3)
    if abs((exterior - fondo) / 2 / (2.25 * exacto) - 1) > 0.2:
        avisos.append("La altura del diente no es la normal (2,25 módulos): quizá es una rueda de cadena o de correa")
    return {"dientes": z, "modulo": modulo, "modulo_medido": round(exacto, 3), "exterior": round(exterior, 2),
            "fondo": round(fondo, 2)}


def _material(img, mascara):
    """Suposición por el color. Una foto no distingue aleaciones ni, con seguridad, acero de aluminio."""
    dentro = cv2.erode(mascara, np.ones((9, 9), np.uint8))
    b, g, r = np.median(img[(dentro if dentro.any() else mascara) > 0], axis=0)
    h, s, v = cv2.cvtColor(np.uint8([[[b, g, r]]]), cv2.COLOR_BGR2HSV)[0, 0] * (2, 1 / 255, 1 / 255)
    if s < 0.18:
        tipos = ["goma", "plastico"] if v < 0.25 else ["acero", "aluminio"]
    elif 38 <= h <= 65 and s < 0.75:
        tipos = ["laton", "oro"]
    elif 8 <= h < 38 and s < 0.7:
        tipos = ["cobre", "madera"]
    else:
        tipos = ["plastico", "pintura"]
    return {"tono": f"#{int(r):02x}{int(g):02x}{int(b):02x}", "candidatos": tipos}


def medir(imagen, mm_px=None, ancho=None, referencia=None, revision=None):
    """Medidas en mm de la pieza de una foto (ruta, o la imagen de `enderezar`).

    Escala, una de: `mm_px`; `ancho` real total de la pieza; `referencia` = ((x1, y1), (x2, y2), mm) en píxeles.
    Devuelve ancho, alto, contorno, agujeros [{diametro, x, y}], ventanas (huecos no redondos), engranaje, material y
    avisos; origen en el centro de la pieza, Y arriba. `revision`: ruta de una copia con lo detectado dibujado: mirarla.
    """
    img = imagen if isinstance(imagen, np.ndarray) else _abrir(imagen)
    if sum(x is not None for x in (mm_px, ancho, referencia)) != 1:
        raise ValueError("Dar una escala, y solo una: mm_px, ancho o referencia")
    mascara, avisos, zoom = _silueta(img), [], 3
    grande = cv2.resize(mascara, None, fx=zoom, fy=zoom, interpolation=cv2.INTER_CUBIC)  # borde por debajo del píxel
    contornos, orden = cv2.findContours(np.uint8(grande > 127), cv2.RETR_CCOMP, cv2.CHAIN_APPROX_NONE)
    i = max((k for k in range(len(contornos)) if orden[0][k][3] < 0), key=lambda k: cv2.contourArea(contornos[k]))
    fuera, area = contornos[i], cv2.contourArea(contornos[i])
    x, y, w, h = cv2.boundingRect(fuera)
    if x <= zoom or y <= zoom or x + w >= grande.shape[1] - zoom or y + h >= grande.shape[0] - zoom:
        avisos.append("La pieza toca el borde de la foto: medidas incompletas")
    if referencia is not None:
        mm_px = referencia[2] / math.dist(*referencia[:2])
    mm = (ancho / w) if ancho is not None else mm_px / zoom
    if not mm > 0:
        raise ValueError("La escala debe ser positiva")
    redondo = _circulo(fuera)
    engranaje = _dientes(fuera, mm, avisos)
    m = cv2.moments(fuera)
    centro = np.array([m["m10"], m["m01"]]) / m["m00"] if redondo or engranaje else np.array([x + w / 2, y + h / 2])
    a_mm = lambda c: (np.asarray(c, float).reshape(-1, 2) - centro) * (mm, -mm)
    agujeros, ventanas = [], []
    for k, c in enumerate(contornos):
        if orden[0][k][3] != i or cv2.contourArea(c) < max(2e-4 * area, 30 * zoom):  # motas y reflejos
            continue
        if q := _circulo(c):
            p = a_mm(q[0])[0]
            agujeros.append({"diametro": round(q[1] * mm, 2), "x": round(float(p[0]), 2), "y": round(float(p[1]), 2)})
        else:
            ventanas.append(a_mm(c))
    if min(w, h) / zoom < 300:
        avisos.append("La pieza ocupa pocos píxeles: acercar la cámara")
    if revision:
        dibujo = img.copy()
        for k, c in enumerate(contornos):
            if k == i or orden[0][k][3] == i:
                cv2.polylines(dibujo, [np.int32(c / zoom)], True, (0, 0, 255) if k == i else (255, 80, 0), 2, cv2.LINE_AA)
        for g in agujeros:
            p = (centro + np.array((g["x"], -g["y"])) / mm) / zoom
            cv2.putText(dibujo, f"D{g['diametro']}", np.int32(p).tolist(), cv2.FONT_HERSHEY_SIMPLEX, .8, (0, 140, 0), 2, cv2.LINE_AA)
        _guardar(revision, dibujo)
    return {"ancho": round(w * mm, 2), "alto": round(h * mm, 2), "diametro": round(redondo[1] * mm, 2) if redondo else None,
            "error_px_mm": round(mm * zoom, 3), "agujeros": sorted(agujeros, key=lambda g: -g["diametro"]), "engranaje": engranaje,
            "material": _material(img, mascara), "avisos": avisos, "contorno": a_mm(fuera), "ventanas": ventanas}


def _cara(puntos, tolerancia):
    p = cv2.approxPolyDP(np.float32(puntos).reshape(-1, 1, 2), tolerancia, True).reshape(-1, 2)
    return cad.make_face(cad.Polyline(*[tuple(map(float, q)) for q in p], close=True))


def solido(datos, espesor, tolerancia=0.15):
    """Sólido de `espesor` mm con lo medido. Los engranajes salen con diente de evolvente exacto, no calcado.
    shortcut: los contornos libres son tramos rectos (desvío máximo `tolerancia` mm); si hay arcos importantes, modelarlos."""
    if espesor <= 0:
        raise ValueError("espesor debe ser positivo")
    g = datos["engranaje"]
    if g:
        s = mecanica.engranaje(g["dientes"], g["modulo"], espesor)
        s = cad.Pos(0, 0, -espesor / 2) * s
    elif datos["diametro"]:
        s = cad.Cylinder(datos["diametro"] / 2, espesor)
    else:
        s = cad.Pos(0, 0, -espesor / 2) * cad.extrude(_cara(datos["contorno"], tolerancia), espesor)
    for a in datos["agujeros"]:
        s -= cad.Pos(a["x"], a["y"], 0) * cad.Cylinder(a["diametro"] / 2, 2 * espesor)
    for v in datos["ventanas"]:
        s -= cad.Pos(0, 0, -espesor) * cad.extrude(_cara(v, tolerancia), 2 * espesor)
    return s


def revolucion(datos, tolerancia=0.15):
    """Pieza de torno (válvula, eje, polea, botella) desde su foto de lado, con el eje vertical. Sale maciza."""
    c = datos["contorno"]
    alturas = np.linspace(c[:, 1].min(), c[:, 1].max(), 600)
    franja = np.clip(np.digitize(c[:, 1], alturas) - 1, 0, len(alturas) - 2)
    izq, der = np.full(599, np.nan), np.full(599, np.nan)
    for k in np.unique(franja):
        izq[k], der[k] = c[franja == k, 0].min(), c[franja == k, 0].max()
    ok = ~np.isnan(izq)
    izq, der, z = izq[ok], der[ok], (alturas[:-1][ok] + alturas[1:][ok]) / 2
    if np.ptp(np.percentile((izq + der) / 2, (5, 95))) > 0.05 * datos["ancho"]:
        raise ValueError("No es simétrica respecto a un eje vertical: girar la foto o no es una pieza de torno")
    z[0], z[-1] = alturas[0], alturas[-1]
    puntos = np.float32(np.column_stack([(der - izq) / 2, z - z[0]]))
    p = cv2.approxPolyDP(puntos.reshape(-1, 1, 2), tolerancia, False).reshape(-1, 2)
    borde = [(0, 0), *[(max(float(r), 0.01), float(h)) for r, h in p], (0, float(p[-1][1]))]
    return cad.revolve(cad.Plane.XZ * cad.make_face(cad.Polyline(*borde, close=True)), cad.Axis.Z)


def main():
    a = argparse.ArgumentParser(description="Mide una pieza en una foto y, con --espesor o --torno, la modela")
    a.add_argument("foto")
    a.add_argument("--a4", action="store_true", help="pieza sobre una hoja A4 entera a la vista")
    a.add_argument("--ancho", type=float, help="ancho real de la pieza, mm")
    a.add_argument("--espesor", type=float, help="mm; escribe STEP y STL")
    a.add_argument("--torno", action="store_true", help="foto de lado de una pieza de revolución")
    a.add_argument("--salida", default="salida")
    a = a.parse_args()
    if a.a4 == (a.ancho is not None):
        raise SystemExit("Indicar la escala: --a4 o --ancho MM")
    destino, nombre = Path(a.salida), Path(a.foto).stem
    img, mm_px = enderezar(a.foto) if a.a4 else (a.foto, None)
    d = medir(img, mm_px=mm_px, ancho=a.ancho, revision=destino / f"{nombre}_revision.png")
    if a.torno or a.espesor:
        s = revolucion(d) if a.torno else solido(d, a.espesor)
        if not s.is_valid or s.volume <= 0:
            raise SystemExit("El contorno no da un sólido válido: revisar la foto")
        cad.export_step(s, str(destino / f"{nombre}.step"))
        cad.export_stl(s, str(destino / f"{nombre}.stl"), tolerance=0.02, angular_tolerance=0.1)
    print(json.dumps({k: v for k, v in d.items() if k not in ("contorno", "ventanas")} | {"ventanas": len(d["ventanas"])},
                     ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
