"""Engranajes y piezas de motor por medidas: sólidos exactos de build123d, en mm, para `estudio3d.pieza` y `planos.plano`.

El cigüeñal gira sobre X y los pistones suben por Z. Son geometrías correctas de forma y encaje, no cálculos de
resistencia: antes de fabricar para uso real, un ingeniero debe revisar material, tolerancias y tratamiento.
"""
import math

import build123d as cad

FASES = {1: (0,), 2: (0, 180), 3: (0, 120, 240), 4: (0, 180, 180, 0), 5: (0, 144, 216, 72, 288),
         6: (0, 120, 240, 240, 120, 0)}  # motores en línea de 4 tiempos
FASES_V = {6: (0, 120, 240), 8: (0, 90, 270, 180), 10: FASES[5], 12: FASES[6]}  # una por pareja de cilindros enfrentados


def alzada_leva(grados, base, alzada):
    """mm que levanta una leva de `arbol_levas` un taqué plano, con la nariz a `grados` de él (0 = apuntándole)."""
    nariz = 0.45 * base / 2
    return max(0.0, (base / 2 + alzada - nariz) * math.cos(math.radians(grados)) + nariz - base / 2)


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

def _perfil(dientes, modulo, alfa, rp, juego=None, cabeza=1.0, pie=1.25, virtuales=None, lleva=lambda r: r):
    """Cara plana de un engranaje de evolvente con un diente centrado en +X. `cabeza` y `pie`, en módulos. `virtuales` y
    `lleva` sirven a los cónicos: dientes del engranaje recto equivalente, y dónde cae cada radio suyo en el plano real."""
    z = virtuales or dientes
    base, punta, raiz = rp * math.cos(alfa), rp + cabeza * modulo, rp - pie * modulo
    juego = 0.04 * modulo if juego is None else juego
    medio = math.pi / 2 / z + math.tan(alfa) - alfa - juego / (4 * rp)

    def flanco(r):  # ángulo del flanco respecto al centro del diente
        a = math.acos(min(1, base / r))
        return (medio - (math.tan(a) - a)) * z / dientes

    if flanco(punta) <= 0:
        raise ValueError("los dientes acaban en filo: usar más dientes o menos ángulo de presión")
    polar, inicio = lambda r, a: (lleva(r) * math.cos(a), lleva(r) * math.sin(a)), max(base, raiz)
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
    return cad.make_face(cad.Wire(lados)), lleva(raiz)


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
    if not 0 <= eje < 2 * (rp - 2.25 * modulo):
        raise ValueError(f"eje debe ser menor de {2 * (rp - 2.25 * modulo):.1f} mm")
    cara, raiz = _perfil(dientes, modulo, alfa, rp, juego)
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


def ciguenal(carrera, paso, apoyo, muneca, largo_muneca, fases=(0, 180, 180, 0), contrapeso=None, entre=0.0):
    """Cigüeñal macizo sobre X, un codo cada `paso` mm. `apoyo` y `muneca`: diámetros; `fases` en grados
    (0 = arriba; ver FASES). `contrapeso`: radio exterior. Sin taladros de aceite ni equilibrado calculado.
    En V, cada fase es una pareja (g1, g2): dos muñequillas de `largo_muneca` separadas `entre` mm."""
    _positivos(carrera=carrera, paso=paso, apoyo=apoyo, muneca=muneca, largo_muneca=largo_muneca)
    fases = [f if isinstance(f, (tuple, list)) else (f,) for f in fases]
    if any(len(f) == 2 for f in fases) and entre <= 0:
        raise ValueError("las parejas de muñequillas necesitan entre > 0")
    ocupa = max(len(f) for f in fases) * (largo_muneca + entre) - entre
    r, grueso = carrera / 2, (paso - ocupa) / 4
    if grueso <= 0:
        raise ValueError(f"paso debe ser mayor que {ocupa:.1f}, lo que ocupan las muñequillas")
    contrapeso = contrapeso or r + 0.5 * muneca
    n, partes = len(fases), []
    perfil = _union(0.62 * apoyo, 0.62 * muneca, r)
    if contrapeso > 0.62 * apoyo:
        perfil += cad.Circle(contrapeso) & cad.Pos(0, -contrapeso) * cad.Rectangle(1.6 * contrapeso, 2 * contrapeso)
    for i in range(n + 1):
        partes.append(_barra(apoyo / 2, 2 * grueso + 2, (i - 0.5) * paso))
    for i, f in enumerate(fases):
        for lado, g in zip((-1, 1), (f[0], f[-1])):
            x = lado * (len(f) - 1) * (largo_muneca + entre) / 2
            tramo = _barra(muneca / 2, largo_muneca + 2, x, z=r) + _placa(perfil, grueso, lado * (ocupa + grueso) / 2)
            partes.append(cad.Pos(i * paso, 0, 0) * cad.Rot(-g, 0, 0) * tramo)
        if len(f) == 2:  # brazo que une las dos muñequillas de la pareja; si van alineadas, basta la barra
            codos = [cad.Rot(0, 0, -g) * cad.Pos(0, r) * cad.Circle(muneca / 2 * (1 if abs((f[0] - f[1] + 180) % 360 - 180) < 1e-6 else 1.24)) for g in f]
            partes.append(_placa(cad.make_hull((codos[0] + codos[1]).edges()), entre, i * paso))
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
    nariz = 0.45 * base / 2  # la misma que en `alzada_leva`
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


def codos(cilindros, v=None):
    """[(grados de la muñequilla, inclinación de la bancada)] de cada cilindro de `tren`, en orden."""
    if v:  # la segunda muñequilla enciende 720/n grados después que la primera; así vale para cualquier v
        return [par for f in FASES_V[cilindros] for par in ((f - v / 2, -v / 2), (f + v / 2 - 720 / cilindros, v / 2))]
    return [(f, 0) for f in FASES[cilindros]]


def tren(cilindros=4, diametro=86.0, carrera=86.0, angulo=0.0, largo_biela=None, v=None, paso=None, apoyo=None,
         muneca=None, bulon=None):
    """{nombre: sólido} del cigüeñal, bielas, bulones y pistones de un motor, montados con el cigüeñal a `angulo` grados.
    `v`: grados entre bancadas (6, 8, 10 o 12 cilindros); sin `v`, en línea. En V, los impares van hacia -Y y los pares
    hacia +Y, y el cigüeñal reparte las explosiones por igual. `paso`: entre cilindros de una bancada.
    Lo omitido sale por proporciones habituales, no las de un motor concreto: dar las medidas que se conozcan."""
    tabla = FASES_V if v else FASES
    if cilindros not in tabla:
        raise ValueError(f"cilindros debe ser uno de {list(tabla)}{' en V' if v else ''}; para otros, usar ciguenal(fases=...)")
    if v and not 45 <= v <= 120:
        raise ValueError("v va de 45 a 120 grados")
    _positivos(diametro=diametro, carrera=carrera)
    d, r, l = diametro, carrera / 2, largo_biela or largo_biela_habitual(diametro, carrera)
    paso, muneca, bulon, luz = paso or 1.2 * d, muneca or 0.52 * d, bulon or 0.24 * d, 0.05
    ancho, entre = 0.26 * d, 0.08 * d if v else 0.0
    largo_muneca, contrapeso = ancho + 0.02 * d, r + 0.3 * d
    if l - r - 0.3 * d < contrapeso + 1:
        raise ValueError(f"los pistones tocarían el contrapeso: largo_biela mínimo {r + 0.3 * d + contrapeso + 1:.0f}")
    if paso <= d:
        raise ValueError("paso debe ser mayor que diametro: los cilindros se pisan")
    grados = codos(cilindros, v)
    if v:
        fases = [(a, b) for (a, _), (b, _) in zip(grados[::2], grados[1::2])]
        equis = [i * paso + lado * (largo_muneca + entre) / 2 for i in range(len(fases)) for lado in (-1, 1)]
    else:
        fases, equis = [f for f, _ in grados], [i * paso for i in range(cilindros)]
    salida = {"ciguenal": cad.Rot(-angulo, 0, 0) * ciguenal(
        carrera, paso, apoyo or 0.6 * d, muneca, largo_muneca, fases, contrapeso, entre)}
    b, p, e = biela(l, muneca + luz, bulon + luz, ancho), piston(d, bulon + luz), _barra(bulon / 2, 0.8 * d)
    for i, (x, (f, bancada)) in enumerate(zip(equis, grados)):
        y, z, inclina, alto = posicion(f + angulo - bancada, carrera, l)  # en los ejes de su bancada, el cilindro es vertical
        giro = cad.Rot(-bancada, 0, 0)
        arriba = giro * cad.Pos(x, 0, alto)
        salida[f"biela{i + 1}"] = giro * cad.Pos(x, y, z) * cad.Rot(math.degrees(inclina), 0, 0) * b
        salida[f"bulon{i + 1}"], salida[f"piston{i + 1}"] = arriba * e, arriba * p
    return salida


# ---------- comprobación ----------

def _cotas(solido):
    """(diámetros, distancias entre ejes paralelos) de las caras cilíndricas, sin importar cómo esté girada la pieza."""
    caras = [(c.radius, c.axis_of_rotation) for c in solido.faces().filter_by(cad.GeomType.CYLINDER)]
    ejes = []
    for _, e in caras:
        if not any(e.is_coaxial(o, 0.01, 1e-3) or e.is_coaxial(o.reverse(), 0.01, 1e-3) for o in ejes):
            ejes.append(e)
    entre = [(a.position - b.position).cross(b.direction).length for i, a in enumerate(ejes) for b in ejes[i + 1:]
             if a.is_parallel(b, 0.01)]
    return [2 * r for r, _ in caras], entre


def comprobar(piezas, medidas=None, tolerancia=0.05, minimo=0.01):
    """Avisos de {nombre: sólido} ([] = nada que objetar): piezas que se atraviesan más de `minimo` mm3 y medidas que no son
    las reales. `medidas`: {pieza: {cota: (mm, "fuente")}}; sin fuente, avisa de que es estimada. Cotas: `x`, `y`, `z`
    (caja que ocupa), las que empiezan por `diametro` y las que empiezan por `entre_ejes`: se comparan con la más parecida
    de la pieza, así que conviene dar todas las conocidas."""
    avisos = []
    for nombre, cotas in (medidas or {}).items():
        if nombre not in piezas:
            raise ValueError(f"{nombre} no está entre las piezas: {', '.join(piezas)}")
        diametros, entre = _cotas(piezas[nombre])
        caja = piezas[nombre].bounding_box().size
        for cota, dato in cotas.items():
            real, fuente = dato if isinstance(dato, (tuple, list)) else (dato, "")
            hay = (diametros if cota.startswith("diametro") else entre if cota.startswith("entre_ejes") else
                   [getattr(caja, cota.upper())] if cota in ("x", "y", "z") else None)
            if hay is None:
                raise ValueError(f"cota desconocida: {cota}; usar x, y, z, diametro... o entre_ejes...")
            mide = min(hay, key=lambda m: abs(m - real), default=None)
            if mide is None or abs(mide - real) > tolerancia:
                avisos.append(f"{nombre}: {cota} " + ("no se encuentra" if mide is None else f"mide {mide:.2f}") + f", real {real:g}")
            if not fuente:
                avisos.append(f"{nombre}: {cota} {real:g} es estimada, sin fuente")
    cajas = {n: s.bounding_box() for n, s in piezas.items()}
    nombres = list(piezas)
    for i, a in enumerate(nombres):
        for b in nombres[i + 1:]:
            ca, cb = cajas[a], cajas[b]
            if any(getattr(ca.min, k) >= getattr(cb.max, k) or getattr(cb.min, k) >= getattr(ca.max, k) for k in "XYZ"):
                continue
            comun = piezas[a] & piezas[b]
            volumen = sum(x.volume for x in comun.solids()) if comun else 0
            if volumen > minimo:
                avisos.append(f"{a} y {b} se atraviesan: {volumen:.2f} mm3")
    return avisos
