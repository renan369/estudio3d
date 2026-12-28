"""Engranajes y piezas de motor por medidas: sólidos exactos de build123d, en mm, para `estudio3d.pieza` y `planos.plano`.

El cigüeñal gira sobre X y los pistones suben por Z. Son geometrías correctas de forma y encaje, no cálculos de
resistencia: antes de fabricar para uso real, un ingeniero debe revisar material, tolerancias y tratamiento.
"""
import math

import build123d as cad

FASES = {1: (0,), 2: (0, 180), 3: (0, 120, 240), 4: (0, 180, 180, 0), 5: (0, 144, 216, 72, 288),
         6: (0, 120, 240, 240, 120, 0)}  # motores en línea de 4 tiempos


def _positivos(**medidas):
    for nombre, v in medidas.items():
        if v <= 0:
            raise ValueError(f"{nombre} debe ser positivo")


def _barra(radio, largo, x=0.0, y=0.0, z=0.0):
    """Cilindro a lo largo de X, centrado en (x, y, z)."""
    return cad.Pos(x, y, z) * cad.Rot(0, 90, 0) * cad.Cylinder(radio, largo)


def _placa(perfil, ancho, x=0.0):
    """Extruye a lo largo de X un perfil dibujado en (y, z)."""
    return cad.Pos(x - ancho / 2, 0, 0) * cad.extrude(cad.Plane.YZ * perfil, ancho)


def _union(r1, r2, largo):
    """Contorno que envuelve un círculo r1 en el origen y otro r2 a `largo` por encima."""
    return cad.make_hull((cad.Circle(r1) + cad.Pos(0, largo) * cad.Circle(r2)).edges())


# ---------- engranajes ----------

def engranaje(dientes, modulo=2.0, ancho=10.0, eje=0.0, helice=0.0, presion=20.0, juego=None):
    """Engranaje exterior de evolvente; eje en Z y un diente centrado en +X. Diámetro primitivo = modulo * dientes / cos(helice).

    `eje`: diámetro del agujero. `helice` en grados (negativa = a izquierdas); `modulo` es el normal, el de la fresa.
    `juego`: holgura entre flancos de la pareja, por defecto 0,04 * modulo. shortcut: raíz con radio 0,25 * modulo y sin
    destalonado, por eso exige 12 dientes; con menos hace falta corrección de perfil.
    """
    _positivos(modulo=modulo, ancho=ancho)
    if dientes != int(dientes) or dientes < 12:
        raise ValueError("dientes debe ser un entero de 12 o más")
    if not 14 <= presion <= 30 or abs(helice) > 45:
        raise ValueError("presion va de 14 a 30 grados y helice de -45 a 45")
    beta = math.radians(helice)
    alfa = math.atan(math.tan(math.radians(presion)) / math.cos(beta))
    rp = modulo * dientes / math.cos(beta) / 2
    base, punta, raiz = rp * math.cos(alfa), rp + modulo, rp - 1.25 * modulo
    if not 0 <= eje < 2 * (raiz - modulo):
        raise ValueError(f"eje debe ser menor de {2 * (raiz - modulo):.1f} mm")
    juego = 0.04 * modulo if juego is None else juego
    medio = math.pi / 2 / dientes + math.tan(alfa) - alfa - juego / (4 * rp)

    def flanco(r):  # ángulo del flanco respecto al centro del diente
        a = math.acos(min(1, base / r))
        return medio - (math.tan(a) - a)

    if flanco(punta) <= 0:
        raise ValueError("los dientes acaban en filo: usar más dientes o menos ángulo de presión")
    polar, inicio = lambda r, a: (r * math.cos(a), r * math.sin(a)), max(base, raiz)
    radios = [inicio + (punta - inicio) * (i / 8) ** 2 for i in range(9)]  # más puntos donde más curva
    if base > raiz:  # bajo el círculo base no hay evolvente: baja radial
        n = math.ceil((base - raiz) / (0.2 * modulo))
        radios = [raiz + (base - raiz) * i / n for i in range(n)] + radios
    lados, borde = [], flanco(raiz)
    for k in range(int(dientes)):
        c = math.tau * k / dientes
        sube = [polar(r, c - flanco(r)) for r in radios]
        baja = [polar(r, c + flanco(r)) for r in reversed(radios)]
        sigue = c + math.tau / dientes
        lados += [cad.Spline(*sube), cad.ThreePointArc(sube[-1], polar(punta, c), baja[0]), cad.Spline(*baja),
                  cad.ThreePointArc(baja[-1], polar(raiz, (c + sigue) / 2), polar(raiz, sigue - borde))]
    cara = cad.make_face(cad.Wire(lados))
    raices = [v for v in cara.vertices() if v.center().length < raiz + 1e-4]
    cara = cad.fillet(raices, 0.25 * modulo)  # como lo deja la fresa: sin esto el diente rompe por la base
    if helice:
        s = cad.Solid.extrude_linear_with_rotation(cara.face(), (0, 0, 0), (0, 0, ancho),
                                                   math.degrees(ancho * math.tan(beta) / rp))
    else:
        s = cad.extrude(cara, ancho)
    return s - cad.Cylinder(eje / 2, 3 * ancho) if eje else s


def pareja(z1, z2, modulo=2.0, ancho=10.0, eje1=0.0, eje2=0.0, helice=0.0, presion=20.0):
    """(piñón, rueda, distancia entre ejes) ya engranados; la rueda queda en +X. Al animar: giro2 = -giro1 * z1 / z2."""
    distancia = modulo * (z1 + z2) / 2 / math.cos(math.radians(helice))
    rueda = engranaje(z2, modulo, ancho, eje2, -helice, presion)
    giro = 180 / z2 if z2 % 2 == 0 else 0  # un hueco debe mirar al diente del piñón
    return engranaje(z1, modulo, ancho, eje1, helice, presion), cad.Pos(distancia, 0, 0) * cad.Rot(0, 0, giro) * rueda, distancia


# ---------- motor ----------

def piston(diametro, bulon=None, compresion=None, falda=None):
    """Pistón con tres ranuras; el centro del bulón queda en el origen, a lo largo de X.
    `compresion`: del bulón a la cabeza; `falda`: del bulón al borde inferior. Lo omitido sale por proporción."""
    d = diametro
    bulon, compresion, falda = bulon or 0.24 * d, compresion or 0.42 * d, falda or 0.3 * d
    _positivos(diametro=d, bulon=bulon, compresion=compresion, falda=falda)
    if compresion < bulon / 2 + 0.27 * d or falda < bulon / 2:
        raise ValueError("no caben las ranuras o el bulón: aumentar compresion o falda, o reducir bulon")
    alto, fuera = compresion + falda, cad.Pos(0, 0, (compresion - falda) / 2) * cad.Cylinder(d / 2, compresion + falda)
    fuera = cad.chamfer(fuera.edges().group_by(cad.Axis.Z)[-1], 0.008 * d)
    hueco = cad.Pos(0, 0, -falda + (alto - 0.09 * d) / 2) * cad.Cylinder(0.42 * d, alto - 0.09 * d)
    munones = cad.Box(d, 1.6 * bulon, 2 * compresion) - cad.Box(0.32 * d, d, 3 * d)  # deja sitio a la biela
    munones -= cad.Pos(0, 0, -compresion - 0.8 * bulon) * cad.Box(2 * d, d, 2 * compresion)
    s = fuera - (hueco - munones) - _barra(bulon / 2, 2 * d)
    for baja, ancho in ((0.06, 0.015), (0.115, 0.015), (0.17, 0.03)):
        z = compresion - (baja + ancho / 2) * d
        s -= cad.Pos(0, 0, z) * (cad.Cylinder(d, ancho * d) - cad.Cylinder(0.455 * d, ancho * d))
    return s


def biela(largo, cabeza, pie, ancho):
    """Biela en doble T. `largo` entre centros; `cabeza` y `pie`: diámetros de los agujeros (muñequilla y bulón).
    La cabeza queda en el origen y el pie en +Z. shortcut: de una pieza; para montarla de verdad hay que partir la tapa."""
    _positivos(largo=largo, cabeza=cabeza, pie=pie, ancho=ancho)
    r1, r2 = 0.68 * cabeza, 0.75 * pie
    if largo < 1.3 * (r1 + r2):
        raise ValueError("largo insuficiente para esos agujeros")
    s = _placa(_union(0.62 * r1, 0.72 * r2, largo), 0.75 * ancho) + _barra(r1, ancho) + _barra(r2, ancho, z=largo)
    z1, z2 = r1 + 0.05 * largo, largo - r2 - 0.05 * largo
    a1, a2 = (0.62 * r1 + (0.72 * r2 - 0.62 * r1) * z / largo - 0.13 * cabeza for z in (z1, z2))
    if min(a1, a2) > 0:  # vaciado a ambos lados del alma
        rebaje = cad.make_face(cad.Polyline((-a1, z1), (a1, z1), (a2, z2), (-a2, z2), close=True))
        for x in (-1, 1):
            s -= _placa(rebaje, ancho, x * 0.62 * ancho)
    for lado in (-1, 1):  # asientos y tornillos de la tapa
        s += cad.Pos(0, lado * 0.62 * cabeza, 0) * cad.Box(0.75 * ancho, 0.24 * cabeza, 0.7 * cabeza)
        s += cad.Pos(0, lado * 0.64 * cabeza, -0.4 * cabeza) * cad.extrude(cad.RegularPolygon(0.09 * cabeza, 6), 0.1 * cabeza)
    return s - _barra(cabeza / 2, 2 * ancho) - _barra(pie / 2, 2 * ancho, z=largo)


def ciguenal(carrera, paso, apoyo, muneca, largo_muneca, fases=(0, 180, 180, 0), contrapeso=None):
    """Cigüeñal macizo sobre X, una muñequilla cada `paso` mm. `apoyo` y `muneca`: diámetros; `fases` en grados
    (0 = arriba; ver FASES). `contrapeso`: radio exterior. Sin taladros de aceite ni equilibrado calculado."""
    _positivos(carrera=carrera, paso=paso, apoyo=apoyo, muneca=muneca, largo_muneca=largo_muneca)
    r, grueso = carrera / 2, (paso - largo_muneca) / 4
    if grueso <= 0:
        raise ValueError("paso debe ser mayor que largo_muneca")
    contrapeso = contrapeso or r + 0.5 * muneca
    n, partes = len(fases), []
    perfil = _union(0.62 * apoyo, 0.62 * muneca, r)
    if contrapeso > 0.62 * apoyo:
        perfil += cad.Circle(contrapeso) & cad.Pos(0, -contrapeso) * cad.Rectangle(1.6 * contrapeso, 2 * contrapeso)
    for i in range(n + 1):
        partes.append(_barra(apoyo / 2, 2 * grueso + 2, (i - 0.5) * paso))
    for i, f in enumerate(fases):
        tramo = _barra(muneca / 2, largo_muneca + 2, z=r)
        for lado in (-1, 1):
            tramo += _placa(perfil, grueso, lado * (largo_muneca + grueso) / 2)
        partes.append(cad.Pos(i * paso, 0, 0) * cad.Rot(-f, 0, 0) * tramo)
    partes.append(_barra(0.4 * apoyo, apoyo, -0.5 * paso - grueso - apoyo / 2))  # espiga de la polea
    partes.append(_barra(0.8 * apoyo, 0.2 * apoyo, (n - 0.5) * paso + grueso + 0.1 * apoyo))  # brida del volante
    return partes[0].fuse(*partes[1:])


def valvula(cabeza, vastago, largo):
    """Válvula de asiento a 45°, eje en Z y plato abajo, en z = 0."""
    _positivos(cabeza=cabeza, vastago=vastago, largo=largo)
    r, v = cabeza / 2, vastago / 2
    if v > 0.4 * r or largo < 2 * cabeza:
        raise ValueError("vastago demasiado grueso o largo demasiado corto para esa cabeza")
    margen, asiento, sube = 0.03 * cabeza, 0.06 * cabeza, 0.5 * cabeza
    a, b = (r, margen), (r - asiento, margen + asiento)
    cuello = cad.Spline(b, (v, sube), tangents=((-1, 0.25), (0, 1)))
    lineas = [cad.Line((0, 0), (r, 0)), cad.Line((r, 0), a), cad.Line(a, b), cuello,
              cad.Polyline((v, sube), (v, largo - 2 * v), (0.8 * v, largo - 1.8 * v), (0.8 * v, largo - 1.4 * v),
                           (v, largo - 1.2 * v), (v, largo), (0, largo), (0, 0))]
    return cad.revolve(cad.Plane.XZ * cad.make_face(cad.Wire([x for l in lineas for x in l.edges()])), cad.Axis.Z)


def resorte(diametro, hilo, alto, vueltas):
    """Muelle de compresión; `diametro` exterior y `alto` total. Extremos sin aplanar."""
    _positivos(diametro=diametro, hilo=hilo, alto=alto, vueltas=vueltas)
    radio, avance = (diametro - hilo) / 2, (alto - hilo) / vueltas
    if radio <= hilo / 2 or avance <= hilo:
        raise ValueError("las espiras se tocan: menos vueltas, menos hilo o más alto")
    h = cad.Helix(avance, alto - hilo, radio)
    s = cad.sweep(cad.Plane(h @ 0, z_dir=h % 0) * cad.Circle(hilo / 2), path=h, is_frenet=True)
    return cad.Pos(0, 0, hilo / 2) * s


def arbol_levas(largo, eje, base, alzada, levas):
    """Árbol sobre X desde x = 0. `base`: diámetro del círculo base; `levas`: [(x, ancho, grados), ...], 0 = nariz arriba.
    shortcut: leva de flancos rectos, vale para ver y mover; un motor real necesita la curva de alzada del fabricante."""
    _positivos(largo=largo, eje=eje, base=base, alzada=alzada)
    if eje >= base or not levas:
        raise ValueError("base debe superar a eje, y hace falta al menos una leva")
    nariz = 0.45 * base / 2
    perfil = _union(base / 2, nariz, base / 2 + alzada - nariz)
    return _barra(eje / 2, largo, largo / 2).fuse(*(cad.Pos(x, 0, 0) * cad.Rot(-g, 0, 0) * _placa(perfil, a) for x, a, g in levas))


def posicion(fase, carrera, largo_biela):
    """(y, z de la muñequilla, inclinación de la biela en radianes, z del bulón) con la muñequilla a `fase` grados."""
    a = math.radians(fase)
    y, z = carrera / 2 * math.sin(a), carrera / 2 * math.cos(a)
    inclina = math.asin(y / largo_biela)
    return y, z, inclina, z + largo_biela * math.cos(inclina)


def largo_biela_habitual(diametro, carrera):
    return 1.2 * carrera + 0.55 * diametro


def tren(cilindros=4, diametro=86.0, carrera=86.0, angulo=0.0, largo_biela=None):
    """{nombre: sólido} del cigüeñal, bielas, bulones y pistones de un motor en línea, montados con el cigüeñal a
    `angulo` grados. Proporciones habituales, no las de un motor concreto; para eso, llamar a cada pieza con sus medidas."""
    if cilindros not in FASES:
        raise ValueError(f"cilindros debe ser uno de {list(FASES)}; para otros, usar ciguenal(fases=...)")
    _positivos(diametro=diametro, carrera=carrera)
    d, r, l = diametro, carrera / 2, largo_biela or largo_biela_habitual(diametro, carrera)
    paso, muneca, bulon, ancho, luz = 1.2 * d, 0.52 * d, 0.24 * d, 0.26 * d, 0.05
    contrapeso = r + 0.3 * d
    if l - r - 0.3 * d < contrapeso + 1:
        raise ValueError(f"los pistones tocarían el contrapeso: largo_biela mínimo {r + 0.3 * d + contrapeso + 1:.0f}")
    salida = {"ciguenal": ciguenal(carrera, paso, 0.6 * d, muneca, ancho + 0.02 * d, FASES[cilindros], contrapeso)}
    salida["ciguenal"] = cad.Rot(-angulo, 0, 0) * salida["ciguenal"]
    b, p, e = biela(l, muneca + luz, bulon + luz, ancho), piston(d, bulon + luz), _barra(bulon / 2, 0.8 * d)
    for i, f in enumerate(FASES[cilindros]):
        x, (y, z, inclina, alto) = i * paso, posicion(f + angulo, carrera, l)
        arriba = cad.Pos(x, 0, alto)
        salida[f"biela{i + 1}"] = cad.Pos(x, y, z) * cad.Rot(math.degrees(inclina), 0, 0) * b
        salida[f"bulon{i + 1}"], salida[f"piston{i + 1}"] = arriba * e, arriba * p
    return salida
