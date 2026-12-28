"""Tornillería y rodamientos con las medidas de su norma: sólidos de build123d, en mm, para `estudio3d.pieza`.

Eje en Z. Tornillo: apoyo de la cabeza en z = 0 y caña hacia abajo; tuerca, arandela y rodamiento: de z = 0 hacia arriba.
Medidas nominales de ISO 261 (paso), 4017, 4032, 4762, 7089 e ISO 15. Sin tolerancias de fabricación.
Puestas de memoria y contrastadas con las tablas de `bd_warehouse`; sin contrastar: rodamientos 6002 a 6008, 6206 a 6210 y 6306 a 6310.
"""
import math

import build123d as cad

# paso; hexagonal: entre caras, alto de cabeza, alto de tuerca; arandela: interior, exterior, grueso; allen: cabeza, llave, fondo
METRICA = {
    "M3": (0.5, 5.5, 2, 2.4, 3.2, 7, 0.5, 5.5, 2.5, 1.3), "M4": (0.7, 7, 2.8, 3.2, 4.3, 9, 0.8, 7, 3, 2),
    "M5": (0.8, 8, 3.5, 4.7, 5.3, 10, 1, 8.5, 4, 2.5), "M6": (1, 10, 4, 5.2, 6.4, 12, 1.6, 10, 5, 3),
    "M8": (1.25, 13, 5.3, 6.8, 8.4, 16, 1.6, 13, 6, 4), "M10": (1.5, 16, 6.4, 8.4, 10.5, 20, 2, 16, 8, 5),
    "M12": (1.75, 18, 7.5, 10.8, 13, 24, 2.5, 18, 10, 6), "M14": (2, 21, 8.8, 12.8, 15, 28, 2.5, 21, 12, 7),
    "M16": (2, 24, 10, 14.8, 17, 30, 3, 24, 14, 8), "M20": (2.5, 30, 12.5, 18, 21, 37, 3, 30, 17, 10),
    "M24": (3, 36, 15, 21.5, 25, 44, 4, 36, 19, 12)}
# eje, exterior, ancho
RODAMIENTOS = {
    "623": (3, 10, 4), "624": (4, 13, 5), "625": (5, 16, 5), "626": (6, 19, 6), "608": (8, 22, 7), "609": (9, 24, 7),
    "6000": (10, 26, 8), "6001": (12, 28, 8), "6002": (15, 32, 9), "6003": (17, 35, 10), "6004": (20, 42, 12),
    "6005": (25, 47, 12), "6006": (30, 55, 13), "6007": (35, 62, 14), "6008": (40, 68, 15),
    "6200": (10, 30, 9), "6201": (12, 32, 10), "6202": (15, 35, 11), "6203": (17, 40, 12), "6204": (20, 47, 14),
    "6205": (25, 52, 15), "6206": (30, 62, 16), "6207": (35, 72, 17), "6208": (40, 80, 18), "6210": (50, 90, 20),
    "6300": (10, 35, 11), "6301": (12, 37, 12), "6302": (15, 42, 13), "6303": (17, 47, 14), "6304": (20, 52, 15),
    "6305": (25, 62, 17), "6306": (30, 72, 19), "6307": (35, 80, 21), "6308": (40, 90, 23), "6310": (50, 110, 27)}


def _busca(tabla, medida):
    if medida not in tabla:
        raise ValueError(f"{medida} no está en la tabla: {', '.join(tabla)}")
    return tabla[medida]


def _paso(medida):
    """'M12' o, con paso fino, 'M12x1.25' -> (medida base, diámetro, paso)."""
    base, _, fino = str(medida).upper().replace(",", ".").partition("X")
    normal = _busca(METRICA, base)[0]
    paso = float(fino) if fino else normal
    if not 0.2 <= paso <= normal:
        raise ValueError(f"paso de {base} entre 0.2 y {normal} mm")
    return base, float(base[1:]), paso


def _filete(d, paso, largo, dentro=False):
    """Filete de 60° de z = 0 a `largo`, para apoyarlo en un cilindro liso (el núcleo del tornillo o el agujero de la tuerca).
    Se suma como cuerpo aparte: tallarlo con una resta falla sin avisar en muchas medidas."""
    h, mete = (0.5413 if dentro else 0.6134) * paso, 0.03 * paso
    base, s = (d / 2, -1) if dentro else (d / 2 - h, 1)  # s: hacia dónde sobresale
    punta = 0.125 * paso if dentro else 0.0625 * paso
    pie = punta + (h + mete) * math.tan(math.radians(30))
    perfil = cad.make_face(cad.Polyline((base - s * mete, -pie), (base + s * h, -punta), (base + s * h, punta), (base - s * mete, pie), close=True))
    hilo = cad.sweep(cad.Plane.XZ * perfil, path=cad.Helix(paso, largo + 2 * paso, base), frame=cad.SweepFrame.FRENET)
    r = d / 2 + paso
    marco = cad.Pos(0, 0, largo / 2) * cad.Cylinder(r, largo)
    if not dentro:  # la punta del tornillo, achaflanada
        marco = cad.chamfer(marco.edges().group_by(cad.Axis.Z)[0], paso + h)
    hilo = cad.Pos(0, 0, -paso) * hilo & marco
    # comprobar siempre: OpenCascade puede devolver algo a medias sin dar error
    espera = h * (punta + (h * math.tan(math.radians(30)) + punta)) * 2 * math.pi * (base + s * 0.4 * h) * largo / paso
    if not hilo.is_valid or not 0.75 < hilo.volume / espera < 1.25:
        raise RuntimeError(f"la rosca de {d:g}x{paso:g} no salió bien ({hilo.volume / espera:.2f}); usar rosca=False")
    return hilo.solids()


def _hexagono(caras, alto):
    """Prisma hexagonal con las puntas achaflanadas a 30° por arriba."""
    r = caras / math.sqrt(3)
    cono = cad.Pos(0, 0, alto / 2) * cad.Cylinder(r, alto)
    cono = cad.chamfer(cono.edges().group_by(cad.Axis.Z)[-1], (r - 0.475 * caras) * math.tan(math.radians(30)), r - 0.475 * caras)
    return cad.extrude(cad.RegularPolygon(r, 6), alto) & cono


def tornillo(medida, largo, cabeza="hex", rosca=False):
    """'M8' o 'M12x1.25'; `cabeza`: 'hex' (ISO 4017) o 'allen' (ISO 4762). Roscado entero; `rosca=True` talla los filetes:
    es lento y pesado, solo para primeros planos."""
    base, d, paso = _paso(medida)
    _, caras, alto, _, _, _, _, dk, llave, fondo = METRICA[base]
    if largo < 2 * paso:
        raise ValueError(f"largo mínimo {2 * paso} mm")
    if cabeza not in ("hex", "allen"):
        raise ValueError("cabeza debe ser 'hex' o 'allen'")
    nucleo = 0.6134 * paso if rosca else 0
    s = cad.Pos(0, 0, -largo / 2) * cad.Cylinder(d / 2 - nucleo, largo)
    if not rosca:
        s = cad.chamfer(s.edges().group_by(cad.Axis.Z)[0], 0.6134 * paso)
    if cabeza == "hex":
        s += _hexagono(caras, alto)
    else:
        tope = cad.Pos(0, 0, d / 2) * cad.Cylinder(dk / 2, d)
        s += cad.chamfer(tope.edges().group_by(cad.Axis.Z)[-1], 0.06 * d)
        s -= cad.Pos(0, 0, d - fondo) * cad.extrude(cad.RegularPolygon(llave / math.sqrt(3), 6), fondo)
    return cad.Compound([*s.solids(), *(cad.Pos(0, 0, -largo) * f for f in _filete(d, paso, largo))]) if rosca else s


def tuerca(medida, rosca=False):
    """Tuerca hexagonal ISO 4032. Sin `rosca`, el agujero es el diámetro nominal: entra en el tornillo liso.
    Con `rosca`, sobre un tornillo roscado, su base va a (k + 1/2) pasos de la punta para que los filetes encajen."""
    base, d, paso = _paso(medida)
    caras, alto = METRICA[base][1], METRICA[base][3]
    s = _hexagono(caras, alto)
    s = s & cad.Pos(0, 0, alto) * cad.Rot(180, 0, 0) * s
    s -= cad.Pos(0, 0, alto / 2) * cad.Cylinder(d / 2, 2 * alto)
    return cad.Compound([*s.solids(), *_filete(d, paso, alto, True)]) if rosca else s


def arandela(medida):
    """Arandela plana ISO 7089."""
    base, _, _ = _paso(medida)
    dentro, fuera, grueso = METRICA[base][4:7]
    return cad.Pos(0, 0, grueso / 2) * (cad.Cylinder(fuera / 2, grueso) - cad.Cylinder(dentro / 2, 2 * grueso))


def rodamiento(referencia):
    """Rodamiento rígido de bolas: '608', '6204'... Eje, exterior y ancho son de catálogo; bolas y pistas, estimadas."""
    eje, fuera, ancho = _busca(RODAMIENTOS, str(referencia).upper().removesuffix("ZZ").removesuffix("-2RS").removesuffix("2RS"))
    medio, bola = (eje + fuera) / 4, 0.3 * (fuera - eje) / 2
    n = int(math.pi / math.asin(bola / medio) * 0.75)
    pista = cad.Torus(medio, bola * 1.03)
    aros = []
    for a, b in ((eje / 2, medio - 0.55 * bola), (medio + 0.55 * bola, fuera / 2)):
        aro = cad.Cylinder(b, ancho) - cad.Cylinder(a, 2 * ancho)
        canto = [e for e in aro.edges().filter_by(cad.GeomType.CIRCLE) if abs(e.radius - (a if a == eje / 2 else b)) < 1e-6]
        aros.append(cad.fillet(canto, 0.04 * ancho) - pista)
    bolas = [cad.Rot(0, 0, 360 * i / n) * cad.Pos(medio, 0, 0) * cad.Sphere(bola) for i in range(n)]
    return cad.Pos(0, 0, ancho / 2) * cad.Compound([*aros[0].solids(), *aros[1].solids(), *(b.solids()[0] for b in bolas)])
