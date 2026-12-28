"""Transmisiones y motor completo: sólidos de build123d en mm, como los de `mecanica`. Formas correctas, no cálculos de resistencia.

Correas y cadenas van en el plano YZ y sus ejes sobre X, como los motores. El movimiento está en `movimiento`:
`engranes`, `planetario`, `mover_correa` y `arrancar`.
"""
import math

import build123d as cad
import mecanica
import numpy as np
from mecanica import _barra, _perfil, _placa, _positivos, engranaje


# ---------- engranajes ----------

def corona(dientes, modulo=2.0, ancho=10.0, borde=None, presion=20.0):
    """Engranaje interior, con un hueco centrado en +X; `borde`: grosor del aro fuera de los dientes."""
    _positivos(modulo=modulo, ancho=ancho)
    if dientes != int(dientes) or dientes < 30:
        raise ValueError("la corona necesita un entero de 30 dientes o más")
    rp = modulo * dientes / 2
    hueco, _ = _perfil(dientes, modulo, math.radians(presion), rp, -0.04 * modulo, 1.25, 1.0)
    fuera = rp + 1.25 * modulo + (2 * modulo if borde is None else borde)
    return cad.extrude(cad.Circle(fuera) - hueco, ancho)


def planetario(sol=18, planeta=18, satelites=3, modulo=2.0, ancho=10.0, eje=8.0):
    """{nombre: sólido} de un tren planetario engranado y centrado en Z: sol, planeta1..., corona y portasatelites (detrás).
    La corona sale con sol + 2 * planeta dientes. Con ella fija, el portasatélites da sol / (sol + corona) vueltas por cada
    una del sol. Se mueve con `movimiento.planetario`."""
    fuera = sol + 2 * planeta
    if satelites < 2 or (sol + fuera) % satelites:
        raise ValueError(f"{satelites} satélites no quedan repartidos: sol + corona ({sol + fuera}) debe ser múltiplo")
    entre = modulo * (sol + planeta) / 2
    if 2 * entre * math.sin(math.pi / satelites) <= modulo * (planeta + 2):
        raise ValueError("los satélites se tocan: usar menos, o un sol más grande")
    salida = {"sol": engranaje(sol, modulo, ancho, eje)}
    rueda, grueso = engranaje(planeta, modulo, ancho, eje), 0.4 * ancho
    porta = cad.Pos(0, 0, -0.1 * ancho - grueso / 2) * cad.Cylinder(entre + eje, grueso)
    porta -= cad.Cylinder(0.75 * eje, 4 * ancho)
    for i in range(satelites):
        a = 360 / satelites * i
        giro = a + 180 + a * sol / planeta - 180 / planeta  # un hueco mira al diente del sol
        salida[f"planeta{i + 1}"] = cad.Rot(0, 0, a) * cad.Pos(entre, 0, 0) * cad.Rot(0, 0, giro - a) * rueda
        porta += cad.Rot(0, 0, a) * cad.Pos(entre, 0, 0.45 * ancho) * cad.Cylinder(0.48 * eje, 1.1 * ancho)
    salida["corona"] = cad.Rot(0, 0, 180 * (planeta - 1) / fuera) * corona(fuera, modulo, ancho)
    salida["portasatelites"] = porta
    return salida


def conico(dientes, pareja, modulo=2.0, ancho=10.0, eje=0.0, presion=20.0):
    """Engranaje cónico recto para ejes a 90° con otro de `pareja` dientes. Eje en Z, vértice del cono en el origen y dientes
    hacia abajo desde él: la cara grande queda en z = modulo * pareja / 2. `ancho`: el del diente, a lo largo del cono."""
    _positivos(modulo=modulo, ancho=ancho)
    if min(dientes, pareja) < 12 or dientes != int(dientes):
        raise ValueError("dientes debe ser un entero de 12 o más")
    r, alto = modulo * dientes / 2, modulo * pareja / 2
    delta, largo = math.atan2(r, alto), math.hypot(r, alto)
    if ancho > largo / 3 + 1e-9:
        raise ValueError(f"ancho máximo {largo / 3:.1f} mm, un tercio del cono: más adentro el diente es demasiado fino")
    recto = r / math.cos(delta)  # Tredgold: en el cono trasero, el diente es el de un engranaje recto mayor

    def lleva(q):  # del cono trasero al plano de la cara grande, mirando desde el vértice
        h = q - recto
        return (r + h * math.cos(delta)) * alto / (alto - h * math.sin(delta))

    cara, _ = _perfil(dientes, modulo, math.radians(presion), recto, virtuales=dientes / math.cos(delta), lleva=lleva)
    fondo, k = lleva(recto - 1.25 * modulo), 1 - ancho / largo
    if not 0 <= eje < 2 * (fondo * k - modulo):
        raise ValueError(f"eje debe ser menor de {2 * (fondo * k - modulo):.1f} mm")
    s = cad.loft([cad.Pos(0, 0, alto * k) * cad.scale(cara, k), cad.Pos(0, 0, alto) * cara], ruled=True)
    return s - cad.Pos(0, 0, alto) * cad.Cylinder(eje / 2, 4 * alto) if eje else s


def pareja_conica(z1, z2, modulo=2.0, ancho=10.0, eje1=0.0, eje2=0.0, presion=20.0):
    """(piñón sobre Z, rueda sobre X), ya engranados y con los ejes cruzándose en el origen. Al animar:
    giro2 = -giro1 * z1 / z2."""
    giro = 180 / z2 if z2 % 2 == 0 else 0  # un hueco debe mirar al diente del piñón
    return (conico(z1, z2, modulo, ancho, eje1, presion),
            cad.Rot(0, 90, 0) * cad.Rot(0, 0, giro) * conico(z2, z1, modulo, ancho, eje2, presion))


# ---------- correas y cadenas ----------

def trazado(poleas, cuerda=0.0):
    """(largo total, en, donde) de una correa cerrada. `poleas`: [(y, z, diámetro)] en el orden en que las recorre, en sentido contrario al
    reloj; con un cuarto valor -1, la toca con el lomo (tensores). `en(s, fuera)` da los puntos (y, z) a `s` mm del
    comienzo, separados `fuera` mm hacia el exterior; `donde(puntos)` es lo contrario: (s, fuera). `cuerda`: en las cadenas, su
    paso, porque sobre el piñón los eslabones van rectos."""
    n, tramos = len(poleas), []
    if n < 2:
        raise ValueError("hacen falta al menos dos poleas")
    datos = [(np.array(p[:2], float), p[2] / 2, p[3] if len(p) > 3 else 1) for p in poleas]
    rumbos = []
    for (c1, r1, l1), (c2, r2, l2) in zip(datos, datos[1:] + datos[:1]):
        d = c2 - c1
        lejos = np.hypot(*d)
        if lejos <= abs(l1 * r1 - l2 * r2) + 1e-9 or (l1 != l2 and lejos <= r1 + r2):
            raise ValueError("dos poleas seguidas se pisan")
        rumbos.append(math.atan2(d[1], d[0]) + math.asin((l1 * r1 - l2 * r2) / lejos))
    # mm de correa por mm de arco
    cunde = lambda r: cuerda / (2 * r * math.asin(cuerda / 2 / r)) if cuerda else 1.0
    borde = lambda c, r, lado, a: c + lado * r * np.array((math.sin(a), -math.cos(a)))
    for i, (c, r, lado) in enumerate(datos):
        entra, sale = rumbos[i - 1], rumbos[i]
        abraza = (lado * (sale - entra)) % math.tau
        if abraza > math.radians(350):
            raise ValueError(f"la correa no llega a tocar la polea {i + 1}, o las poleas no van en orden")
        tramos.append((r * abraza * cunde(r), c, r, lado, entra))
        a, b = borde(c, r, lado, sale), borde(*datos[(i + 1) % n], sale)
        tramos.append((np.hypot(*(b - a)), a, 0, 0, sale))
    inicios = np.cumsum([0] + [t[0] for t in tramos])

    def en(s, fuera=0.0):
        s = np.atleast_1d(np.asarray(s, float)) % inicios[-1]
        fuera, salida = np.broadcast_to(fuera, s.shape), np.empty((len(s), 2))
        cual = np.clip(np.searchsorted(inicios, s, "right") - 1, 0, len(tramos) - 1)
        for k in np.unique(cual):
            de = cual == k
            _, p, r, lado, a = tramos[k]
            x = s[de] - inicios[k]
            rumbo = a + lado * x / (r * cunde(r)) if r else np.full(x.shape, a)
            normal = np.stack((np.sin(rumbo), -np.cos(rumbo)), 1)  # hacia fuera
            avanza = 0 if r else x[:, None] * np.array((math.cos(a), math.sin(a)))
            salida[de] = p + avanza + (lado * r + fuera[de])[:, None] * normal
        return salida

    def donde(puntos):
        puntos = np.asarray(puntos, float)
        mejor, s, fuera = np.full(len(puntos), np.inf), np.zeros(len(puntos)), np.zeros(len(puntos))
        for k, (largo, p, r, lado, a) in enumerate(tramos):
            d = puntos - p
            if r:
                rumbo = np.arctan2(lado * d[:, 0], -lado * d[:, 1])  # el de avance, no el del radio
                x = ((lado * (rumbo - a) + math.pi / 8) % math.tau - math.pi / 8) * r * cunde(r)
                lejos = lado * (np.hypot(*d.T) - r)
            else:
                x, lejos = d @ (math.cos(a), math.sin(a)), d @ (math.sin(a), -math.cos(a))
            sobra = np.maximum(0, np.maximum(-x, x - largo))
            error = np.hypot(lejos, sobra) + sobra
            gana = error < mejor
            mejor[gana], s[gana], fuera[gana] = error[gana], (inicios[k] + x)[gana], lejos[gana]
        return s % inicios[-1], fuera

    return inicios[-1], en, donde


def _tensar(montaje, paso, cuerda=0.0):
    """El menor t >= 0 con el que en `montaje(t)` caben pasos enteros."""
    largo = lambda t: trazado(montaje(t), cuerda)[0]
    meta, a, b = math.ceil(largo(0) / paso - 1e-9) * paso, 0.0, 4 * paso
    if largo(b) < meta:
        raise ValueError("no se puede tensar moviendo esa polea")
    for _ in range(50):
        a, b = (a, (a + b) / 2) if largo((a + b) / 2) >= meta else ((a + b) / 2, b)
    return b


def ajustar(poleas, paso=8.0, cual=-1, de_cadena=False):
    """`poleas` con la `cual` separada de las demás lo justo para que quepan pasos enteros, como al tensar una moto. El resultado es
    lo que se da a `correa` o, con `de_cadena`, a `cadena`; los ejes van donde diga."""
    poleas = [tuple(p) for p in poleas]
    yo, resto = poleas[cual], [p for i, p in enumerate(poleas) if i != cual % len(poleas)]
    rumbo = np.array(yo[:2]) - np.mean([p[:2] for p in resto], 0)
    rumbo *= (yo[3] if len(yo) > 3 else 1) / np.hypot(*rumbo)  # un tensor aprieta hacia dentro

    def montaje(t):
        nuevas = list(poleas)
        nuevas[cual] = (*map(float, rumbo * t + yo[:2]), *yo[2:])
        return nuevas

    return montaje(_tensar(montaje, 2 * paso if de_cadena else paso, paso if de_cadena else 0.0))


def polea(dientes, paso=8.0, ancho=20.0, eje=0.0, pestana=True):
    """Polea dentada sobre X con un hueco centrado en +Z. Diámetro primitivo = dientes * paso / pi, el que pide `correa`."""
    if dientes != int(dientes) or dientes < 10:
        raise ValueError("dientes debe ser un entero de 10 o más")
    r = dientes * paso / math.tau
    if not 0 <= eje < 2 * (r - 0.6 * paso):
        raise ValueError(f"eje debe ser menor de {2 * (r - 0.6 * paso):.1f} mm")
    fuera = r - 0.08 * paso  # la correa apoya aquí; el diámetro primitivo pasa por su cuerda
    ranura = cad.Pos(0, fuera) * cad.Polygon((-0.34 * paso, 0.1 * paso), (0.34 * paso, 0.1 * paso), (0.24 * paso, -0.42 * paso),
                                             (-0.24 * paso, -0.42 * paso), align=None)
    cara = cad.Circle(fuera) - [cad.Rot(0, 0, 360 * k / dientes) * ranura for k in range(int(dientes))]
    s = _placa(cara, ancho)
    if pestana:
        s = s.fuse(*(_barra(r + 0.35 * paso, 0.08 * ancho, x * 0.54 * ancho) for x in (-1, 1)))
    return s - _barra(eje / 2, 3 * ancho) if eje else s


def _dientes_en(poleas, largo, en, cuantos):
    """Grados que hay que girar cada polea (sobre X) para que un hueco reciba a cada diente de la correa."""
    pasos, giros = en(np.arange(cuantos) * largo / cuantos), []
    for p in poleas:
        d = pasos - np.array(p[:2])
        i = np.argmin(abs(np.hypot(*d.T) - p[2] / 2))
        cerca = np.flatnonzero(abs(np.hypot(*d.T) - p[2] / 2) < 1e-3 * p[2])
        i = cerca[len(cerca) // 2] if len(cerca) else i  # el del centro del abrazo: el error se reparte a los lados
        giros.append(math.degrees(math.atan2(-d[i][0], d[i][1])))
    return giros


def correa(poleas, paso=8.0, ancho=18.0):
    """(sólido, giros) de una correa dentada por `poleas` ((y, z, diámetro primitivo); ver `trazado`). `giros`: grados
    sobre X que hay que girar cada `polea` para que encaje. Deben caber dientes enteros: ver `ajustar`."""
    _positivos(paso=paso, ancho=ancho)
    largo, en, _ = trazado(poleas)
    n = round(largo / paso)
    real = largo / n
    if abs(largo - n * paso) > 0.05 * paso:
        raise ValueError(f"no caben dientes enteros (largo {largo:.1f} mm, paso {paso:g}): usar `ajustar`")
    lomo = en(np.linspace(0, largo, 8 * n, endpoint=False), 0.17 * paso)
    dentro = np.concatenate([(k + np.array((-0.5, -0.4, -0.26, -0.17, 0, 0.17, 0.26, 0.4))) * real for k in range(n)])
    hondo = np.tile(np.array((-0.05, -0.05, -0.05, -0.40, -0.40, -0.40, -0.05, -0.05)) * paso, n)
    linea = lambda pts: cad.Wire(cad.Polyline(*map(tuple, pts), close=True).edges())
    cara = cad.Face(linea(lomo), [linea(en(dentro, hondo))])  # con el hueco ya puesto: restarlo tarda medio minuto
    # extrude normal busca caras que unir, y con cientos de dientes no acaba
    s = cad.Solid.extrude(cad.Plane.YZ * cara, cad.Vector(ancho, 0, 0))
    return cad.Pos(-ancho / 2, 0, 0) * s, _dientes_en(poleas, largo, en, n)


def diametro_pinon(dientes, paso):
    """Diámetro primitivo de un piñón de cadena, el que piden `trazado` y `cadena`."""
    return paso / math.sin(math.pi / dientes)


def pinon(dientes, paso=12.7, rodillo=8.51, ancho=7.0, eje=0.0):
    """Piñón de cadena sobre X, con un hueco en +Z. Medidas por defecto: cadena 08B, de moto pequeña."""
    if dientes != int(dientes) or dientes < 9:
        raise ValueError("dientes debe ser un entero de 9 o más")
    r = diametro_pinon(dientes, paso) / 2
    if not 0 <= eje < 2 * (r - rodillo):
        raise ValueError(f"eje debe ser menor de {2 * (r - rodillo):.1f} mm")
    hueco = cad.Circle(0.53 * rodillo) + cad.Polygon((-0.53 * rodillo, 0), (0.53 * rodillo, 0), (1.05 * rodillo, rodillo),
                                                     (-1.05 * rodillo, rodillo), align=None)
    cara = cad.Circle(r + 0.35 * rodillo) - [cad.Rot(0, 0, 360 * k / dientes) * cad.Pos(0, r) * hueco for k in range(int(dientes))]
    s = _placa(cara, ancho)
    return s - _barra(eje / 2, 3 * ancho) if eje else s


def cadena(poleas, paso=12.7, rodillo=8.51, ancho=7.75):
    """(conjunto de sólidos, giros), como `correa`, con eslabones de rodillos. `ancho`: el interior."""
    _positivos(paso=paso, rodillo=rodillo, ancho=ancho)
    largo, en, _ = trazado(poleas, paso)
    n = 2 * round(largo / paso / 2)
    real = largo / n
    if abs(largo - n * paso) > 0.05 * paso:
        raise ValueError(f"no caben eslabones pares (largo {largo:.1f} mm, paso {paso:g}): usar `ajustar` con de_cadena=True")
    p, partes, chapa = en(np.arange(n) * real), [], 0.12 * paso
    for i in range(n):
        a, b = p[i], p[(i + 1) % n]
        d = b - a
        cara = cad.make_hull((cad.Circle(0.36 * paso) + cad.Pos(0, np.hypot(*d)) * cad.Circle(0.36 * paso)).edges())
        sitio = cad.Pos(0, *a) * cad.Rot(math.degrees(math.atan2(-d[0], d[1])), 0, 0)
        x = ancho / 2 + chapa * (0.55 if i % 2 else 1.65)
        partes += [sitio * _placa(cara, chapa, lado * x) for lado in (-1, 1)]
        partes.append(cad.Pos(0, *a) * _barra(rodillo / 2, 0.98 * ancho))
        partes += [cad.Pos(0, *a) * _barra(0.18 * paso, chapa, lado * (ancho / 2 + 2.7 * chapa)) for lado in (-1, 1)]
    return cad.Compound([s for x in partes for s in x.solids()]), _dientes_en(poleas, largo, en, n)


# ---------- motor completo ----------

def motor(cilindros=4, diametro=86.0, carrera=86.0, v=None, **medidas):
    """({nombre: sólido}, marcha) de un motor de 4 tiempos completo por dentro: `mecanica.tren` más dos árboles de levas por
    bancada, válvulas con su taqué, poleas y correa, todo a punto con el cilindro 1 encendiendo. `movimiento.arrancar(objetos,
    marcha=marcha)` lo pone en movimiento sin que nada se toque. `medidas`: las demás de `tren` (largo_biela, paso...).
    Proporciones habituales y una válvula de admisión y otra de escape por cilindro; sin bloque ni culata."""
    d = diametro
    piezas = mecanica.tren(cilindros, d, carrera, 0, v=v, **medidas)
    l = medidas.get("largo_biela") or mecanica.largo_biela_habitual(d, carrera)
    grados = mecanica.codos(cilindros, v)
    base, alza, largo, taque, tumba = 0.36 * d, 0.1 * d, 1.1 * d, 0.08 * d, math.radians(18)
    sube = largo + taque + base / 2 + 0.1  # del asiento al centro del árbol, a lo largo de la válvula; 0,1 mm de luz
    paso = 0.56 * d * math.pi / 20  # 20 dientes en el cigüeñal y 40 en los árboles: la mitad de vueltas
    arboles = [(b, lado, tipo) for b in sorted({b for _, b in grados})
               for tipo, lado in (("admision", -1 if b > 0 else 1), ("escape", 1 if b > 0 else -1))]  # en V, admisión dentro

    def ejes(plato):
        salida = [("polea_ciguenal", 0.0, 0.0, 20 * paso / math.pi)]
        for b, lado, tipo in arboles:
            y, z, a = lado * (0.22 * d + sube * math.sin(tumba)), plato + sube * math.cos(tumba), math.radians(b)
            salida.append((f"arbol_{tipo}" + ("" if not v else "_izquierdo" if b < 0 else "_derecho"),
                           y * math.cos(a) + z * math.sin(a), z * math.cos(a) - y * math.sin(a), 40 * paso / math.pi))
        return salida[:1] + sorted(salida[1:], key=lambda e: math.atan2(e[2] - 0.5 * plato, e[1]))

    plato = carrera / 2 + l + 0.59 * d  # altura de los asientos: deja sitio al pistón y a la válvula abierta
    plato += _tensar(lambda t: [e[1:] for e in ejes(plato + t)], paso)
    puestos = ejes(plato)
    molde = mecanica.valvula(0.36 * d, 0.07 * d, largo) + cad.Pos(0, 0, largo + taque / 2) * cad.Cylinder(0.17 * d, taque)
    frente = piezas["ciguenal"].bounding_box().min.X
    correa_x, espiga = frente + 0.15 * d, 0.3 * d
    piezas["ciguenal"] -= _placa(cad.Circle(d) - cad.Circle(espiga / 2), 0.3 * d, correa_x)
    marcha = {"carrera": carrera, "largo_biela": l, "cilindros": [], "valvulas": [], "arboles": [(n, y, z) for n, y, z, _ in puestos[1:]]}
    levas = {}
    for i, ((f, bancada), turno) in enumerate(zip(grados, _turnos(grados)), 1):
        marcha["cilindros"].append((i, f - bancada, bancada))
        x = piezas[f"piston{i}"].bounding_box().center().X
        for b, lado, tipo in arboles:
            if b != bancada:
                continue
            nombre, centro = f"{tipo}{i}", (turno + (470 if tipo == "admision" else 250)) % 720
            fuera = bancada + lado * math.degrees(tumba)
            baja = mecanica.alzada_leva(centro / 2, base, alza)
            piezas[nombre] = (cad.Rot(-bancada, 0, 0) * cad.Pos(x, lado * 0.22 * d, plato)
                              * cad.Rot(-lado * math.degrees(tumba), 0, 0) * cad.Pos(0, 0, -baja) * molde)
            marcha["valvulas"].append((nombre, centro, fuera, base, alza))
            # la nariz apunta a su válvula en `centro`; el árbol gira a la mitad que el cigüeñal
            levas.setdefault((b, tipo), []).append((x, 0.3 * d, 180 + fuera - centro / 2))
    piezas["correa"], giros = correa([e[1:] for e in puestos], paso, 0.17 * d)
    piezas["correa"] = cad.Pos(correa_x, 0, 0) * piezas["correa"]
    for (n, y, z, diam), giro in zip(puestos, giros):
        sitio, inicio = cad.Pos(correa_x, y, z) * cad.Rot(giro, 0, 0), correa_x - 0.15 * d
        if n == "polea_ciguenal":
            piezas[n] = sitio * polea(20, paso, 0.2 * d, espiga)
            continue
        suyas = levas[next((b, tipo) for b, _, tipo in arboles if tipo in n and (not v or (b < 0) == ("izquierdo" in n)))]
        eje = mecanica.arbol_levas(max(x for x, _, _ in suyas) + 0.3 * d - inicio, 0.24 * d, base, alza,
                                   [(x - inicio, a, g) for x, a, g in suyas])
        piezas[n] = (cad.Pos(inicio, y, z) * eje).fuse(sitio * polea(40, paso, 0.2 * d, 0.2 * d))
    marcha["correa"] = {"poleas": [e[1:] for e in puestos], "paso": paso, "dientes": 20}
    return piezas, marcha


def _turnos(grados):
    """Grados de cigüeñal (0-720) en que enciende cada cilindro: uno de sus dos puntos muertos altos, repartidos por igual."""
    n, turnos = len(grados), []
    for f, bancada in grados:
        t = round(bancada - f, 6) % 360
        if t % (720 / n) or t in turnos:
            t += 360
        turnos.append(t)
    return turnos
