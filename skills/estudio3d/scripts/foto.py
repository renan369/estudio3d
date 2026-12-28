"""De una foto a medidas y a un sólido: contorno, agujeros, engranajes y color.

    python foto.py pieza.jpg --a4 --espesor 10 --salida salida     # pieza sobre una hoja A4 (corrige la perspectiva)
    python foto.py pieza.jpg --ancho 44 --espesor 10               # se conoce el ancho real de la pieza
    python foto.py https://sitio/foto.jpg                          # sin escala: solo la trae, para mirarla
    python foto.py video.mp4 --cuadros 12                          # lámina con los cuadros más nítidos del video

Mide siluetas planas: el espesor, los huecos ciegos y lo que no se ve hay que pedirlo o tomarlo de otra foto.
Las cotas escritas en un plano o catálogo las lee Claude mirando la imagen; mandan sobre lo medido en píxeles.
"""
import argparse
import json
import math
import urllib.request
from pathlib import Path
from urllib.parse import unquote, urlsplit

import build123d as cad
import cv2
import numpy as np
from PIL import Image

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


def bajar(url, carpeta, tope_mb=200):
    """Trae una imagen o un video de un enlace directo (http o https) y devuelve su ruta."""
    if urlsplit(url).scheme not in ("http", "https"):
        raise ValueError(f"Enlace no admitido: {url}")
    carpeta = Path(carpeta)
    carpeta.mkdir(parents=True, exist_ok=True)
    pedido = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (compatible; estudio3d)"})
    with urllib.request.urlopen(pedido, timeout=30) as r:
        tipo = r.headers.get_content_type()
        if tipo.startswith("text/"):
            raise ValueError("El enlace es una página, no un archivo: dar el enlace directo a la imagen o al video (los de YouTube, con youtube.py)")
        datos = r.read(tope_mb * 2**20 + 1)
    if len(datos) > tope_mb * 2**20:
        raise ValueError(f"El archivo pasa de {tope_mb} MB")
    ruta = carpeta / (Path(unquote(urlsplit(url).path)).name or "descarga")
    ruta.write_bytes(datos)
    return ruta


def cuadros(ruta, carpeta, cuantos=12):
    """Parte el video en `cuantos` tramos y guarda el cuadro más nítido de cada uno. Devuelve [(segundo, ruta)] y la
    ruta de una lámina con todos. No oye el sonido, y lo que pasa entre dos cuadros no se ve: subir `cuantos`."""
    ruta, carpeta = Path(ruta), Path(carpeta)
    v = cv2.VideoCapture(str(ruta))
    total, fps = int(v.get(cv2.CAP_PROP_FRAME_COUNT)), v.get(cv2.CAP_PROP_FPS)
    if not v.isOpened() or total < 1 or fps <= 0:
        raise ValueError(f"No es una imagen ni un video legible: {ruta}")
    cuantos, hechos, elegidos = min(cuantos, total), [], []
    for i in range(cuantos):
        a, b, mejor = i * total // cuantos, (i + 1) * total // cuantos, None
        for n in range(a, b, max(1, (b - a) // 4)):
            v.set(cv2.CAP_PROP_POS_FRAMES, n)
            ok, img = v.read()
            if ok:
                nitidez = cv2.Laplacian(cv2.cvtColor(img, cv2.COLOR_BGR2GRAY), cv2.CV_64F).var()
                if mejor is None or nitidez > mejor[0]:
                    mejor = nitidez, n / fps, img
        if mejor is None:
            continue
        _, s, img = mejor
        hechos.append((round(s, 2), _guardar(carpeta / f"{ruta.stem}_{len(hechos) + 1:02}.png", img)))
        elegidos.append((s, img))
    v.release()
    if not hechos:
        raise ValueError(f"No se pudo leer ningún cuadro: {ruta}")
    return hechos, lamina(elegidos, carpeta / f"{ruta.stem}_lamina.png")


def lamina(imagenes, ruta):
    """Junta [(segundo, imagen)], todas del mismo tamaño, en una sola imagen de cuatro columnas."""
    minis = []
    for k, (s, img) in enumerate(imagenes, 1):
        mini = cv2.resize(img, (480, round(480 * img.shape[0] / img.shape[1])), interpolation=cv2.INTER_AREA)
        for color, grueso in (((0, 0, 0), 5), ((255, 255, 255), 2)):
            cv2.putText(mini, f"{k}: {s:.1f} s", (10, 30), cv2.FONT_HERSHEY_SIMPLEX, .8, color, grueso, cv2.LINE_AA)
        minis.append(mini)
    minis += [np.zeros_like(minis[0])] * (-len(minis) % 4)
    return _guardar(ruta, np.vstack([np.hstack(minis[k:k + 4]) for k in range(0, len(minis), 4)]))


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


def _focal(ruta, h, ancho, alto):
    """Distancia focal en píxeles: la de los datos de la foto; si no, la que explica la perspectiva; si no, la de un móvil."""
    with Image.open(ruta) as f:
        exif = f.getexif().get_ifd(0x8769).get(0xA405)  # focal equivalente en 35 mm
    lado = max(ancho, alto)
    if exif:
        return exif / 36 * lado
    a = np.array([h[0, 0] * h[0, 1] + h[1, 0] * h[1, 1], (h[0, 0]**2 + h[1, 0]**2 - h[0, 1]**2 - h[1, 1]**2) / 2])
    b = np.array([h[2, 0] * h[2, 1], (h[2, 0]**2 - h[2, 1]**2) / 2])
    inversa = -(a @ b) / (a @ a)  # 1 / f²
    f = inversa ** -0.5 if inversa > 0 else 0
    return f if 0.5 * lado < f < 3 * lado else 26 / 36 * lado


def enderezar(ruta, hoja=A4, esquinas=None, espesor=0.0):
    """(imagen vista desde arriba, mm por píxel, paralaje) a partir de una hoja o rectángulo de medidas `hoja` en mm.

    `espesor` de la pieza en mm: su cara de arriba está más cerca de la cámara y, sin este dato, sale agrandada (un 2 %
    con 8 mm a 40 cm). `esquinas`: los 4 puntos de la hoja en píxeles (los de `cuadricula`); sin ellas, los busca.
    """
    img = _abrir(ruta)
    q = np.float32(_esquinas_hoja(img) if esquinas is None else esquinas)
    if esquinas is None:
        q = cv2.cornerSubPix(cv2.cvtColor(img, cv2.COLOR_BGR2GRAY), q.reshape(-1, 1, 2).copy(), (7, 7), (-1, -1),
                             (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_COUNT, 40, .01)).reshape(-1, 2)
    c = q - q.mean(0)
    q = q[np.argsort(np.arctan2(c[:, 1], c[:, 0]))]  # en orden de giro
    lados = np.linalg.norm(q - np.roll(q, -1, 0), axis=1)
    if (lados[0] + lados[2] > lados[1] + lados[3]) != (hoja[0] > hoja[1]):
        q = np.roll(q, -1, 0)  # que el lado largo de la foto sea el largo de la hoja
    mm_px, (w, h) = max(hoja) / 2400, hoja
    alto, ancho = img.shape[:2]
    centrar = np.array([[1, 0, -ancho / 2], [0, 1, -alto / 2], [0, 0, 1.0]])
    m = centrar @ cv2.getPerspectiveTransform(np.float32([(0, 0), (w, 0), (w, h), (0, h)]), q)  # mm de la hoja -> foto
    borde, paralaje = 3.0, None
    if espesor:
        k = np.diag([_focal(ruta, m, ancho, alto)] * 2 + [1.0])
        r = np.linalg.inv(k) @ m  # columnas: ejes de la hoja y su origen, vistos desde la cámara
        r /= np.sqrt(np.linalg.norm(r[:, 0]) * np.linalg.norm(r[:, 1])) * np.sign(r[2, 2])
        ejes = np.column_stack([r[:, 0], r[:, 1], np.cross(r[:, 0], r[:, 1])])
        camara = -np.linalg.solve(ejes, r[:, 2])  # Z hacia la mesa: la altura es -Z
        altura = -camara[2]
        if altura < 3 * espesor:
            raise ValueError("La cámara sale demasiado cerca para ese espesor: revisar las medidas")
        m = k @ np.column_stack([r[:, 0], r[:, 1], r[:, 2] - espesor * ejes[:, 2]])  # plano de la cara de arriba
        borde += espesor / altura * max(math.dist(camara[:2], e) for e in ((0, 0), (w, 0), (w, h), (0, h)))
        paralaje = ((camara[:2] - borde) / mm_px, 1 - espesor / altura)
    m = np.diag([1 / mm_px, 1 / mm_px, 1]) @ np.linalg.inv(m) @ centrar
    plana = cv2.warpPerspective(img, m, (round(w / mm_px), round(h / mm_px)), flags=cv2.INTER_CUBIC)
    borde = round(borde / mm_px)  # fuera el canto de la hoja
    return plana[borde:-borde, borde:-borde], mm_px, paralaje


def _sin_costados(mascara, paralaje):
    """Los costados son la cara de arriba arrastrada hacia el pie de la cámara: queda lo que sigue dentro al arrastrarlo."""
    (x, y), menor = paralaje
    cara = mascara
    for k in np.linspace(menor, 1, 12, endpoint=False):
        m = np.float32([[k, 0, x * (1 - k)], [0, k, y * (1 - k)]])
        cara = cv2.min(cara, cv2.warpAffine(mascara, m, mascara.shape[::-1], flags=cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP))
    # un agujero que ya se ve redondo entero no tiene costado que quitar (se tomó por hoja): arrastrarlo lo agrandaría
    contornos, orden = cv2.findContours(mascara, cv2.RETR_CCOMP, cv2.CHAIN_APPROX_NONE)
    for h, (*_, madre) in zip(contornos, orden[0]):
        q, r = cv2.minEnclosingCircle(h)
        if madre >= 0 and r > 10 and cv2.contourArea(h) > 0.95 * math.pi * r * r:
            zona = cv2.circle(np.zeros_like(mascara), np.int32(q).tolist(),
                              math.ceil(r + 3 + (1 - menor) * math.dist(q, (x, y))), 255, -1) > 0
            cara[zona] = mascara[zona]
    return cara


def _sombra(lab, papel, dif, mascara):
    """Parte de la máscara que es papel en sombra: más oscuro, sin el color de la pieza o mucho menos distinto que ella.
    shortcut: una pieza gris con sombra dura del mismo gris no se puede separar; hace falta luz difusa."""
    dentro, tinte = mascara > 0, np.linalg.norm(lab[:, :, 1:] - papel[1:], axis=2)
    propio = np.median(tinte[dentro])
    if propio >= 7:
        gris = tinte < 0.65 * propio
    else:
        corte, _ = cv2.threshold(dif[dentro], 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
        flojo = dif[dentro] <= corte
        if flojo.all() or dif[dentro][~flojo].mean() < 1.5 * dif[dentro][flojo].mean():
            return np.zeros_like(mascara)
        gris = (dif <= corte) & (tinte < 5)
    n = max(3, min(mascara.shape) // 300)
    return cv2.morphologyEx(np.uint8(dentro & gris & (lab[:, :, 0] < papel[0])) * 255, cv2.MORPH_OPEN,
                            np.ones((n, n), np.uint8))  # sin el filo del borde


def _sombra_gris(lab, papel, mascara):
    """(sombra o None, agujeros, huecos dudosos) de una pieza sin color propio. Sombra: se aparta del tono de la cara, que es
    parejo, y se funde con la hoja; un canto o bisel corta en seco y se queda. Los agujeros, en la cara de arriba, son
    todo lo que no es cara, con su sombra y su pared. None si la cara no es pareja (reflejos, óxido)."""
    nucleo = cv2.erode(mascara, np.ones((25, 25), np.uint8), borderValue=0) > 0
    if np.count_nonzero(nucleo) < 1000:
        return None
    alto, ancho = mascara.shape
    y, x = np.mgrid[0:alto, 0:ancho].astype(np.float32) / max(alto, ancho)
    base = np.stack([np.ones_like(x), x, y, x * x, x * y, y * y], -1)  # la luz varía suave sobre la cara
    luz = lab[:, :, 0]
    puntos, valores = base[nucleo], luz[nucleo]
    for _ in range(3):  # sin los puntos que se salen: agujeros con sombra, marcas
        coef = np.linalg.lstsq(puntos, valores, rcond=None)[0]
        resto = valores - puntos @ coef
        ruido = 1.4826 * np.median(np.abs(resto - np.median(resto)))
        bien = np.abs(resto) < max(3, 4 * ruido)
        puntos, valores = puntos[bien], valores[bien]
    contraste = abs(papel[0] - np.median(valores))
    if ruido > 1.5 or len(valores) < 0.8 * np.count_nonzero(nucleo) or contraste < 10:
        return None
    lejos = (mascara > 0) & (np.abs(luz - base @ coef) > max(3, 5 * ruido))
    salto = np.hypot(cv2.Sobel(luz, cv2.CV_32F, 1, 0, scale=1 / 8), cv2.Sobel(luz, cv2.CV_32F, 0, 1, scale=1 / 8)) / contraste
    salto = cv2.dilate(salto, np.ones((7, 7), np.uint8))
    _, zonas = cv2.distanceTransformWithLabels(mascara, cv2.DIST_L2, 5, labelType=cv2.DIST_LABEL_PIXEL)
    fuera = mascara == 0
    por_zona = np.zeros(zonas.max() + 1, np.float32)
    por_zona[zonas[fuera]] = salto[fuera]  # lo brusco que es el paso a la hoja en el punto más cercano
    voto = cv2.boxFilter(np.float32(lejos & (por_zona[zonas] < 0.1)), -1, (161, 161), normalize=False)
    blanda = lejos & (voto > 0.5 * cv2.boxFilter(np.float32(lejos), -1, (161, 161), normalize=False))
    # lo que queda suelto entre sombra y sombra también es sombra
    cara = _mayor(cv2.morphologyEx(mascara & ~(np.uint8(blanda) * 255), cv2.MORPH_OPEN, np.ones((5, 5), np.uint8)))
    sombra = mascara & ~cv2.dilate(cara, np.ones((3, 3), np.uint8))
    otro = cv2.morphologyEx(np.uint8(lejos | fuera) * 255, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
    # del lado del papel: la hoja o su sombra, no un fondo de metal
    papel_visto = fuera | (lejos & ((luz - base @ coef) * (papel[0] - np.median(valores)) > 0))
    agujeros, dudosos, vistos = [], [], np.zeros(mascara.shape, bool)
    for n in (41, 25, 9):  # la sombra puede partir un agujero en anillos: primero, juntarlos
        junto = cv2.morphologyEx(otro, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (n, n)))
        contornos, orden = cv2.findContours(junto, cv2.RETR_CCOMP, cv2.CHAIN_APPROX_NONE)
        for h, (*_, madre) in zip(contornos, orden[0]):
            h = h if n == 9 else cv2.convexHull(h)
            _, _, w, z = cv2.boundingRect(h)
            if madre >= 0 or min(w, z) < 20 or w > ancho / 2:
                continue
            area, r = cv2.contourArea(h), cv2.minEnclosingCircle(h)[1]
            dentro = cv2.drawContours(np.zeros_like(mascara), [h], -1, 255, -1) > 0
            if area < (0.86 if n == 9 else 0.93) * math.pi * r * r or (dentro & vistos).any():
                continue
            vistos |= dentro
            limpio = np.count_nonzero(dentro & fuera)
            if limpio > 0.85 * area and (v := cv2.findContours(np.uint8(dentro & fuera), cv2.RETR_EXTERNAL,
                                                               cv2.CHAIN_APPROX_NONE)[0]):
                v = max(v, key=cv2.contourArea)
                if cv2.contourArea(v) > 0.93 * math.pi * cv2.minEnclosingCircle(v)[1] ** 2:
                    continue  # ya se ve entero: su borde en la máscara es más exacto
            # si no se ve la hoja en el fondo, puede ser una marca o un hueco ciego
            (agujeros if np.count_nonzero(dentro & papel_visto) > 0.2 * area else dudosos).append(h)
    cv2.drawContours(sombra, dudosos, -1, 0, -1)  # siguen siendo pieza
    # si junto al borde hay franjas que se van y franjas que se quedan, hay bisel: recortar dejaría escalones
    entera = cv2.drawContours(np.zeros_like(mascara), cv2.findContours(
        mascara, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)[0], -1, 255, -1)
    orilla = entera & ~cv2.erode(entera, np.ones((61, 61), np.uint8))
    franja = cv2.morphologyEx(np.uint8(lejos) * 255 & orilla, cv2.MORPH_OPEN, np.ones((7, 7), np.uint8)) > 0
    clara = np.count_nonzero(franja & (sombra == 0)) <= 0.15 * np.count_nonzero(franja)
    return sombra if clara else None, agujeros, dudosos


def _recortar(img, zona):
    """Máscara de la pieza que hay en el recuadro `zona`, para fondos con más cosas."""
    m = np.zeros(img.shape[:2], np.uint8)
    cv2.setRNGSeed(1)
    cv2.grabCut(img, m, tuple(map(int, zona)), np.zeros((1, 65)), np.zeros((1, 65)), 6, cv2.GC_INIT_WITH_RECT)
    return np.uint8((m == cv2.GC_FGD) | (m == cv2.GC_PR_FGD)) * 255


def _mayor(m):
    m = cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
    _, zonas, datos, _ = cv2.connectedComponentsWithStats(m)
    if len(datos) < 2:
        raise ValueError("No encuentro ninguna pieza")
    return np.uint8(zonas == 1 + np.argmax(datos[1:, cv2.CC_STAT_AREA])) * 255


def _silueta(img):
    """(máscara con sombra, la sombra o None, si la hoja y la pieza tienen distinto color, agujeros y huecos dudosos de
    `_sombra_gris` o None): lo que se aparta del borde."""
    lab = cv2.cvtColor(cv2.GaussianBlur(img, (5, 5), 0), cv2.COLOR_BGR2LAB).astype(np.float32)
    n = max(4, min(img.shape[:2]) // 50)
    marco = np.concatenate([x.reshape(-1, 3) for x in (lab[:n], lab[-n:], lab[:, :n], lab[:, -n:])])
    papel = np.median(marco, 0)
    dif = np.linalg.norm((lab - papel) * (0.7, 1.3, 1.3), axis=2)  # pesa menos la luz: resta sombras
    dif = np.clip(dif, 0, 255).astype(np.uint8)
    umbral, m = cv2.threshold(dif, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    if umbral < 6:
        raise ValueError("La pieza no se distingue del fondo: usar un fondo liso de otro color")
    m = _mayor(m)
    distinto = np.median(np.linalg.norm(lab[:, :, 1:] - papel[1:], axis=2)[m > 0]) >= 7
    if not distinto and (gris := _sombra_gris(lab, papel, m)):
        return m, gris[0], False, gris[1:]
    sombra = _sombra(lab, papel, dif, m)
    parte = np.count_nonzero(sombra) / np.count_nonzero(m)
    return m, sombra if 0.003 < parte < 0.4 else None, distinto, None  # si es casi todo, es la pieza


def _circulo(c):
    """(centro, diámetro) en píxeles si el contorno es redondo; None si no."""
    m = cv2.moments(c)
    centro = np.array([m["m10"], m["m01"]]) / m["m00"]
    r = np.linalg.norm(c.reshape(-1, 2) - centro, axis=1)
    return (centro, 2 * math.sqrt(m["m00"] / math.pi)) if np.ptp(np.percentile(r, (2, 98))) < 0.1 * r.mean() + 1.5 else None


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
    cruces = int(np.sum(arriba & ~np.roll(arriba, 1)))
    otras = np.delete(onda[5:400], [k - 5 for k in range(z, 400, z) if k >= 5]) if z else onda  # sin sus armónicos
    if z < 6 or not 0.02 < (punta - raiz) / punta < 0.4 or (
            cruces != z and (abs(cruces - z) > 2 or onda[z] < 3 * otras.max())):
        return None
    if cruces != z:
        avisos.append(f"Dientes dudosos: {z} por su ritmo, {cruces} contados; contarlos en la foto")
    if onda[2] > 0.15 * onda[z]:
        avisos.append("El engranaje sale ovalado: foto inclinada; usar hoja A4 o tomarla desde arriba")
    exterior, fondo = float(2 * punta * mm_px), float(2 * raiz * mm_px)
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


def medir(imagen, mm_px=None, paralaje=None, ancho=None, referencia=None, zona=None, revision=None):
    """Medidas en mm de la pieza de una foto (ruta, o `*enderezar(...)`).

    Escala, una de: `mm_px`; `ancho` real total de la pieza; `referencia` = ((x1, y1), (x2, y2), mm) en píxeles.
    Devuelve ancho, alto, contorno, agujeros [{diametro, x, y}], ventanas (huecos no redondos), engranaje, material y
    avisos. `zona` = (x, y, ancho, alto) en píxeles, si el fondo no es liso; origen en el centro de la pieza, Y arriba. `revision`: ruta de una copia con lo detectado dibujado: mirarla.
    """
    img = imagen if isinstance(imagen, np.ndarray) else _abrir(imagen)
    if sum(x is not None for x in (mm_px, ancho, referencia)) != 1:
        raise ValueError("Dar una escala, y solo una: mm_px, ancho o referencia")
    avisos, dudosos, zoom = [], [], 3
    mascara, sombra, distinto, redondos = (_mayor(_recortar(img, zona)), None, True, None) if zona else _silueta(img)
    limpia = mascara if sombra is None else _mayor(mascara & ~sombra)
    if redondos is not None:
        avisos.append("Hoja y pieza sin color: " + (
            "sombra separada por el tono, puede medir 1-2 % de más" if sombra is not None else
            "borde dudoso (bisel o sombra), puede medir 2-5 % de más") + "; mejor una hoja de color. Los agujeros se miden "
            "en la cara de arriba, con su bisel si lo tienen")
        mascara = _sin_costados(mascara, paralaje) if paralaje else mascara
        mascara = mascara if sombra is None else _mayor(mascara & ~sombra)
        redondos, dudosos = redondos
        cv2.drawContours(mascara, redondos, -1, 255, 25)  # borra el hueco mal visto y pone el entero
        cv2.drawContours(mascara, redondos, -1, 0, -1)
        cv2.drawContours(mascara, redondos, -1, 255, 1)  # el tono cambia un píxel antes del canto
    else:
        if not distinto and "acero" in _material(img, limpia)["candidatos"]:
            avisos.append("Pieza gris en hoja sin color: puede colarse sombra y medir 2-5 % de más; repetir sobre una hoja de color")
        if sombra is not None:
            avisos.append("Se descontó una sombra: mirar la revisión; con luz difusa se mide mejor")
        mascara = _sin_costados(limpia, paralaje) if paralaje else limpia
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
    for hueco in dudosos:
        d = 2 * math.sqrt(cv2.contourArea(hueco) / math.pi) * mm * zoom
        avisos.append(f"Hueco redondo de unos {d:.1f} mm sin contar: no se ve si pasa de lado a lado; preguntarlo")
    redondo = _circulo(fuera)
    engranaje = _dientes(fuera, mm, avisos)
    m = cv2.moments(fuera)
    centro = np.array([m["m10"], m["m01"]]) / m["m00"] if redondo or engranaje else np.array([x + w / 2, y + h / 2])
    a_mm = lambda c: (np.asarray(c, float).reshape(-1, 2) - centro) * (mm, -mm)
    agujeros, ventanas = [], []
    for k, c in enumerate(contornos):
        if orden[0][k][3] != i or cv2.contourArea(c) < max(2e-4 * area, 30 * zoom):  # motas y reflejos
            continue
        q, r = cv2.minEnclosingCircle(c)  # la sombra dentro de un agujero solo quita: el círculo que lo envuelve la salva
        lleno = cv2.contourArea(c) / (math.pi * r * r)
        if lleno > 0.86:  # un hexágono llena 0,83
            p = a_mm(q)[0]
            if lleno < 0.95:
                avisos.append(f"Agujero de {2 * r * mm:.1f} mm con sombra dentro: confirmarlo con calibre")
            else:
                r *= math.sqrt(lleno)  # entero: el área es más exacta que el círculo que lo envuelve
            agujeros.append({"diametro": round(2 * r * mm, 2), "x": round(float(p[0]), 2), "y": round(float(p[1]), 2)})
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
    a.add_argument("foto", help="ruta o enlace directo a una imagen; un video, solo para sacar cuadros")
    a.add_argument("--a4", action="store_true", help="pieza sobre una hoja A4 entera a la vista")
    a.add_argument("--ancho", type=float, help="ancho real de la pieza, mm")
    a.add_argument("--espesor", type=float, help="mm; escribe STEP y STL, y corrige la perspectiva de --a4")
    a.add_argument("--torno", action="store_true", help="foto de lado de una pieza de revolución")
    a.add_argument("--cuadros", type=int, default=12, help="cuántos sacar de un video")
    a.add_argument("--salida", default="salida")
    a = a.parse_args()
    escala = a.a4 + (a.ancho is not None)
    if escala == 2 or (not escala and (a.espesor or a.torno)):
        raise SystemExit("Indicar una escala: --a4 o --ancho MM")
    if a.cuadros < 1:
        raise SystemExit("--cuadros debe ser 1 o más")
    destino = Path(a.salida)
    if "://" in a.foto:
        try:
            a.foto = bajar(a.foto, destino)
        except (OSError, ValueError) as x:  # URLError es un OSError
            raise SystemExit(f"No se pudo traer {a.foto}: {x}")
    if not escala:
        try:
            alto, ancho = _abrir(a.foto).shape[:2]
            print(json.dumps({"imagen": str(a.foto), "ancho_px": ancho, "alto_px": alto}, ensure_ascii=False))
        except ValueError:
            hechos, lamina = cuadros(a.foto, destino, a.cuadros)
            print(json.dumps({"lamina": str(lamina), "cuadros": [(s, str(r)) for s, r in hechos]}, ensure_ascii=False, indent=1))
        return
    nombre = Path(a.foto).stem
    vista = enderezar(a.foto, espesor=0 if a.torno else a.espesor or 0) if a.a4 else (a.foto,)
    d = medir(*vista, ancho=a.ancho, revision=destino / f"{nombre}_revision.png")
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
