"""Tren alternativo del 6G72 DOHC: cigüeñal, bielas, pistones, segmentos y bulones, montados en el bloque.

Uso: python tren_6g72.py [carpeta] [muestras] [paso_mm] [vistas...]   vistas: tren, abajo, abierto (motor sin una culata)
Ejes, los del motor: x hacia la caja de cambios, z arriba, origen en el centro del cigüeñal.
Del manual: carrera 76, biela de 141, bulón de 22, apoyos de 60, muñequillas de 50 y casquillos axiales en el apoyo n.º 3.
Medido en los cortes 11E-6 y 11E-7: brazos, contrapesos (radio y grosor), falda del pistón, tornillos de biela y largo de la punta.
De las fotos: brida trasera, planos de la bomba de aceite, taladros de equilibrado, forma y bisel de los brazos y radios de los apoyos. Cabeza del pistón: foto de uno sin turbo. Largo del bulón, 64: repuestos NPR (64,0) y Wiseco (63,5), según el usuario. Estimado: taladros de aceite.
"""
import math
import sys
from pathlib import Path

import manifold3d as mf
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import motor_6g72_fundido as b
import culata_6g72 as cu
from culata_6g72 import LADOS, SA, VALVULA_X, a_lo_largo, eje, perno
from motor_6g72_fundido import (BANCADAS, CENTRO, CILINDROS, DESFASE, DIAMETRO, F, MUNON, Molde,
                                cil, dcaja, dpoligono, dprisma, dtrazo, hacia_x, letras, matriz, rosca, suave)

MANIVELA, BIELA, BULON, MUNEQUILLA = 38.0, 141.0, 11.0, 25.0
CORONA = 31.5                              # del bulón a la cabeza (catálogo JE): deja el pistón a ras del plano de junta
MEDIA = 10.2                               # semiancho de la biela
PERNOS = (-32.4, 32.4)                     # tornillos de biela a cada lado (11E-7)
REBAJE, REBAJE_RECTO = 17.4, 23.5         # radio de los rebajes de válvula e y de su borde recto (foto)
PESO = 80.0                                # radio de los contrapesos (11E-6)
# cilindro n: los impares en la bancada +1, los pares en la -1; enciende 1-2-3-4-5-6 cada 120 grados
CILINDRO = [(n, CILINDROS[(n - 1) // 2], 1 if n % 2 else -1) for n in range(1, 7)]


def fase(n, l):
    """Ángulo de la muñequilla del cilindro n, desde la vertical hacia +y."""
    return math.radians(l * 30 + 120 * (n - 1) - cu.GIRO)


def codo(n, l):
    return MANIVELA * math.sin(fase(n, l)), MANIVELA * math.cos(fase(n, l))


def altura(n, l):
    """Distancia del cigüeñal al bulón a lo largo del cilindro."""
    d = fase(n, l) - math.radians(l * 30)
    return MANIVELA * math.cos(d) + math.sqrt(BIELA ** 2 - (MANIVELA * math.sin(d)) ** 2)


def molde(paso, *limites):
    m = Molde.__new__(Molde)
    m.paso, m.origen = paso, np.array([a for a, _ in limites], float)
    m.ejes = [np.arange(a, c, paso, np.float32) for a, c in limites]
    m.campo = np.full([len(e) for e in m.ejes], 60, np.float32)
    return m


def une(v):
    return mf.Manifold.batch_boolean(v, mf.OpType.Add)


def barra(r, x1, x2, y=0.0, z=0.0, n=96):
    return hacia_x(cil(r, x2 - x1, n=n), 1).translate((x1, y, z))


def en_chaveta(m):
    """Lleva `m`, centrada en su eje y con z hacia fuera, al asiento de la chaveta de media luna: a 90 grados de la muñequilla 1 (11E-60)."""
    return m.translate((-F - 51.7, 0, 19)).rotate((cu.GIRO - 120, 0, 0))


def ciguenal(paso):
    todo = ((-F - 4, F + 4), (-86, 86), (-86, 86))
    m = molde(paso, *todo)

    def disco(plano, x1, x2, k=3.0, canto=1.4, bisel=None):
        """`bisel`: (dirección, tope, x de partida, sentido) del corte a 45 grados que aligera la punta del brazo."""
        def f(x, y, z):
            d = dprisma(plano(y, z), x, x1, x2, canto)
            if bisel is None:
                return d
            (uy, uz), tope, x0, s = bisel
            return np.maximum(d, (y * uy + z * uz + (x - x0) * s - tope) * 0.7071)
        m.mas(((x1, x2), *todo[1:]), f, k)

    def brazo(pies, r, contrapeso):
        """Alma del apoyo a cada muñequilla de `pies`; el contrapeso va enfrente de ellas."""
        uy, uz = np.sum(pies, 0) / np.hypot(*np.sum(pies, 0))

        def f(y, z):
            d = None
            for p in pies:
                e = dtrazo(y, z, [(0, 0), p], r)
                d = e if d is None else suave(d, e, 6)
            if contrapeso:
                t, s = y * uy + z * uz, -y * uz + z * uy
                d = suave(d, np.maximum(np.maximum(np.hypot(y, z) - PESO, t + 10), np.abs(s) - 66 + np.maximum(t + 34, 0) * 1.1), 10)
            return d
        return f
    for x in BANCADAS:
        disco(lambda y, z: np.hypot(y, z) - MUNON / 2 - 1.5, max(x - 14, -F + 4), min(x + 14, F - 4), canto=0.5)
    corte, e, bruto = [], mf.Manifold.sphere(2.5, 20), []

    def apoyo_en(x, r, h, y=0.0, z=0.0):
        """Rectifica un apoyo de semiancho `h`: radio en los dos cantos y resalte pulido en las caras de los brazos."""
        a, cara, h = np.linspace(0, math.pi / 2, 7), h, h + 0.25
        radio = [(r + 1.3 - 1.3 * math.sin(t), h - 1.3 + 1.3 * math.cos(t)) for t in a]           # de la cara al apoyo
        perfil = [(0, -h - 1)] + [(p, -q) for p, q in [(r + 1.3, h + 1)] + radio] + [(p, q) for p, q in radio[::-1] + [(r + 1.3, h + 1)]] + [(0, h + 1)]
        queda = hacia_x(mf.CrossSection([perfil]).revolve(128), 1).translate((x, y, z))
        bruto.append(barra(130, x - cara, x + cara, y, z).as_original())
        corte.extend([bruto[-1] - queda, barra(r + 5.5, x - h, x + h, y, z, 128) - queda])

    def boca(p, q, centro, r):
        """Avellanado donde el taladro p-q sale por el apoyo de radio r."""
        p, q, c = np.array(p, float), np.array(q, float), np.array((0, *centro), float)
        t = np.linspace(0, 1, 2000)[:, None]
        v = p + (q - p) * t
        d = np.hypot(*(v - c)[:, 1:].T)
        corte.append(mf.Manifold.sphere(4.2, 28).translate(tuple(v[np.argmin(np.abs(d - r) + 100 * (np.arange(2000) > 1000 if r > 28 else np.arange(2000) < 1000))] * (1, 1, 1))))
    for i, c in enumerate(CILINDROS):
        medio, p, q = CENTRO + c, codo(2 * i + 1, 1), codo(2 * i + 2, -1)
        disco(brazo([p, q], 30, False), medio - 10, medio + 10)
        disco(brazo([p, q], 30, True), medio - 6.9, medio + 10)      # contrapeso de 16,6, rebajado por delante (11E-6)
        for l, u in ((1, p), (-1, q)):        # la bancada +1 va adelantada: su muñequilla queda hacia -x
            x0, extremo = medio - l * DESFASE, i == (0 if l > 0 else 2)
            a, z_ = medio - l * 30, medio - l * (50.9 if extremo else 42.2)
            disco(brazo([u], 33, extremo), *sorted((a, z_)), bisel=((u[0] / MANIVELA, u[1] / MANIVELA), 73, a, -l))
            disco(lambda y, z: np.hypot(y - u[0], z - u[1]) - MUNEQUILLA - 1.5, x0 - 12, x0 + 12, canto=0.5)
            apoyo_en(x0, MUNEQUILLA, 10.3, *u)
            # el aceite pasa del apoyo a la muñequilla por un taladro inclinado
            apoyo, uy, uz = BANCADAS[i + (l < 0)], u[0] / MANIVELA, u[1] / MANIVELA
            p1, p2 = (apoyo, -uy * 34, -uz * 34), (x0, u[0] + uy * 28, u[1] + uz * 28)
            corte.append(mf.Manifold.batch_hull([e.translate(p1), e.translate(p2)]))
            boca(p1, p2, (0, 0), 31.5)
            boca(p1, p2, u, 26.5)
    # taladros de equilibrado de las fotos: tres en el canto del contrapeso trasero y uno en el del brazo anterior
    medio, p, q = CENTRO + CILINDROS[2], codo(5, 1), codo(6, -1)
    for x, (uy, uz), giros in ((medio + 40.5, q, (-17, 0, 17)), (medio + 1.5, np.add(p, q), (38,))):
        a = -math.degrees(math.atan2(-uy, -uz))
        corte += [cil(6.0, 20).translate((0, 0, PESO - 13)).rotate((a + g, 0, 0)).translate((x, 0, 0)) for g in giros]
    for x in BANCADAS:
        apoyo_en(x, MUNON / 2 - 0.03, 12.05)
    crudo = m.malla().simplify(0.04).as_original()
    s = crudo - une(corte)
    # punta: tramo con dos planos para la bomba de aceite, y espiga con chaveta y rosca del tornillo de la polea
    punta = barra(29.9, BANCADAS[0] - 13, BANCADAS[0] - 9) + barra(21, -F - 15.6, BANCADAS[0] - 9) + barra(18.5, -F - 26, -F) + barra(16, -F - 66.3, -F) + hacia_x(cil(14.8, 1.2, 16), 1).translate((-F - 67.5, 0, 0))
    punta -= une([mf.Manifold.cube((l, 60, 10), True).translate((c, 0, k * 22.5)) for k in (-1, 1) for c, l in ((-F - 9.85, 11.5), (-F - 25.3, 1.8))]).rotate((cu.GIRO, 0, 0))
    punta -= en_chaveta(cil(10.6, 5).translate((0, 0, -2.5)).rotate((90, 0, 0))) + hacia_x(rosca(14, 1.5, 34), -1).translate((-F - 67.5, 0, 0))
    # cola: brida del volante con 8 tornillos, su pasador y el resalte de centrado
    cola = barra(29.9, BANCADAS[3] + 9, F - 7) + barra(45.5, F - 7.4, F + 19) + barra(23, F + 18, F + 21) - barra(18, F + 9, F + 30)
    cola -= une([hacia_x(rosca(10, 1.25, 16), 1).translate((F + 19, 37.5 * math.cos(a), 37.5 * math.sin(a))) for a in np.radians(np.arange(8) * 45 + 16)])
    cola += hacia_x(cil(4, 9), 1).translate((F + 15, 37.5 * math.cos(math.radians(-6)), 37.5 * math.sin(math.radians(-6))))
    t = sorted((s + (punta + cola).as_original()).decompose(), key=lambda k: -k.volume())
    assert sum(k.volume() for k in t[1:]) < 5, f"material suelto en el cigüeñal: {[round(k.volume()) for k in t[1:]]}"
    return t[0], {crudo.original_id(), *(k.original_id() for k in bruto)}


def marca72():
    """El "72" fundido en el alma de la biela."""
    r = lambda pts: [mf.CrossSection.batch_hull([mf.CrossSection.circle(0.6, 10).translate(q) for q in par]) for par in zip(pts, pts[1:])]
    t = mf.CrossSection.batch_boolean(r([(-3, 88), (3, 88), (-0.5, 78)]) + r([(-3, 71), (-1.5, 73), (1.5, 73), (3, 70.5), (-3, 63), (3, 63)]), mf.OpType.Add)
    return hacia_x(mf.Manifold.extrude(t, 1.4).rotate((0, 0, 90)), 1).translate((2, 0, 0))


def biela(paso):
    """Biela y sombrerete por separado, con el centro de la cabeza en el origen y el pie en +z."""
    todo = ((-14, 14), (-50, 50), (-46, BIELA + 24))
    m = molde(paso, *todo)
    mas = lambda f, k: m.mas(todo, f, k)
    mas(lambda x, y, z: dprisma(np.hypot(y, z) - 32, x, -11, 11, 1.5), 4)
    mas(lambda x, y, z: dprisma(np.hypot(y, z - BIELA) - 16, x, -11, 11, 1.5), 4)
    mas(lambda x, y, z: dcaja((x, y, z), (0, 0, 0.5), (8.5, 40, 19.5), 3), 5)
    fuste = [(-14, 22), (14, 22), (10, BIELA - 8), (-10, BIELA - 8)]
    mas(lambda x, y, z: dprisma(dpoligono(y, z, fuste), x, -8, 8, 1.5), 9)
    hondo = [(-8, 46), (8, 46), (5.5, BIELA - 25), (-5.5, BIELA - 25)]
    for s in (-1, 1):                         # perfil en doble T
        m.menos(todo, lambda x, y, z: dprisma(dpoligono(y, z, hondo) - 2, x, *sorted((s * 2.2, s * 14)), 1.5), 3)
    corte = [barra(26.5, -20, 20), barra(BULON - 0.01, -20, 20, 0, BIELA)]   # el bulón entra a presión en el pie
    corte += [mf.Manifold.cube((10, 120, 260), True).translate((s * (MEDIA + 5), 0, 60)) for s in (-1, 1)]
    corte += [cil(4.6, 70).translate((0, y, -35)) for y in PERNOS] + [cil(8.4, 30).translate((0, y, z)) for y in PERNOS for z in (17, -46)]
    corte += [mf.Manifold.cube((40, 120, 0.12), True)]
    crudo = (m.malla().simplify(0.04) + marca72()).as_original()
    s = sorted((crudo - une(corte).as_original()).decompose(), key=lambda t: -t.volume())
    assert len(s) >= 2 and sum(t.volume() for t in s[2:]) < 5, "la biela no queda en cuerpo y sombrerete"
    concha = barra(26.45, -8.5, 8.5) - barra(MUNEQUILLA + 0.03, -20, 20) - mf.Manifold.cube((40, 120, 0.12), True)
    # tornillo con la cabeza en la biela y tuerca bajo el sombrerete
    tuerca = mf.Manifold.extrude(mf.CrossSection.circle(7.6, 6), 8) + cil(4.4, 8)
    uno = cil(4.4, 45).translate((0, 0, -24)) + cil(7.9, 4).translate((0, 0, 17.05)) + tuerca.translate((0, 0, -24.05)) + perno(9, 1.0, 14, -12, -1).translate((0, 0, -15.9)) - letras("11", 3.6, 2).rotate((180, 0, 0)).translate((0, 0, -27.5))   # clase, dato del usuario
    return {"bielas": (s[0] + s[1], {crudo.original_id()}), "cojinetes_biela": (concha, set()),
            "tornillos_biela": (une([uno.translate((0, y, 0)) for y in PERNOS]), set())}


def piston(domo=0.0):
    """`domo`: alto del domo de los pistones de más compresión, que copia el techo de la cámara. Pistón, segmentos y bulón, con el bulón en el origen y la cabeza en +z; la admisión mira a -y y la flecha a -x."""
    r = DIAMETRO / 2 - 0.05
    corto = CORONA < 30                        # con más carrera, el bulón va más cerca de la cabeza y los segmentos, más juntos
    ranuras = ((4.5, 1.0), (7.8, 1.2), (11.2, 2.0)) if corto else ((7.0, 1.2), (12.2, 1.5), (17.6, 3.0))
    caja = lambda a, c: mf.Manifold.cube(tuple(q - p for p, q in zip(a, c))).translate(a)
    s = cil(r - 0.6, 0.6, r - 1.2, 144).translate((0, 0, CORONA - 0.6)) + cil(r - 0.3, 23, n=144).translate((0, 0, CORONA - 23.6))
    s += cil(r, 48, n=144).translate((0, 0, -32)) ^ caja((-34, -60, -40), (34, 60, 30))    # falda: solo a los lados de empuje y junto al bulón
    arco = mf.CrossSection([[(-60, -60), (60, -60), (60, -38), (45, -29.5), (30, -18.5), (24, -17.4), (-24, -17.4), (-30, -18.5), (-45, -29.5), (-60, -38)]])
    s -= hacia_x(mf.Manifold.extrude(arco, 100).rotate((0, 0, 90)), 1).translate((-50, 0, 0))   # borde inferior en arco (11E-7)
    dentro = cil(r - 4.5, 80, n=96).translate((0, 0, -56)) ^ caja((-28, -60, -60), (28, 60, CORONA - 7.1))
    s -= dentro - une([barra(15.5, *sorted((sx * 11, sx * 30))) + caja((min(sx * 11, sx * 30), -11, 0), (max(sx * 11, sx * 30), 11, CORONA - 5.5)) for sx in (-1, 1)])
    s += une([barra(11 + 3.4, *sorted((sx * 30, sx * 35.5))) for sx in (-1, 1)])             # cerco del bulón
    s -= barra(BULON + 0.01, -60, 60)
    s -= une([(cil(60, h, n=144) - cil(r - 4, h + 2, n=144).translate((0, 0, -1))).translate((0, 0, CORONA - z - h)) for z, h in ranuras])
    s -= une([barra(.8 if corto else 1.0, 30, 60, 0, CORONA - (12.2 if corto else 19)).rotate((0, 0, a)) for g in (90, 270) for a in range(g - 24, g + 25, 8)])   # desagües del segmento de aceite
    if domo:                                  # deja libre el anillo que se acerca a la culata; 2,3 mm por debajo del techo
        techo = lambda k: 32 - k / math.tan(cu.ANGULO)
        s += cil(41, domo, 41 - domo, 144).translate((0, 0, CORONA)) ^ hacia_x(mf.Manifold.extrude(mf.CrossSection([[(-32, -1), (32, -1), (32, 0), (techo(domo), domo), (-techo(domo), domo), (-32, 0)]]), 100), 1).translate((-50, 0, CORONA))
    for l in (-1, 1):                         # rebajes de las cuatro válvulas
        for sx in (-1, 1):                    # iguales en los dos lados, casi tocándose y con el borde interior recto (foto del pistón sin turbo)
            s -= a_lo_largo(cil(REBAJE, 40, n=72), (sx * VALVULA_X, l * 18, CORONA + (REBAJE_RECTO - 18) * math.tan(cu.ANGULO)), eje(l))
    s += mf.Manifold.extrude(mf.CrossSection([[(-26, 0), (-16, -3.2), (-16, 3.2)]]), 0.75).translate((0, 0, CORONA - 0.5))     # triángulo hacia la distribución
    s -= letras("72N", 6, 2).translate((3, -12, CORONA - 0.3))
    seg = []
    for i, (z, h) in enumerate(ranuras):
        aro = (cil(DIAMETRO / 2 - 0.02, h - 0.1, n=144) - cil(r - 3.6, h + 2, n=144).translate((0, 0, -1))).translate((0, 0, CORONA - z - h + 0.05))
        seg.append((aro - mf.Manifold.cube((12, 0.4, 6), True).translate((45, 0, CORONA - z))).rotate((0, 0, 40 + 120 * i)))
    s = sorted(s.decompose(), key=lambda k: -k.volume())
    assert sum(k.volume() for k in s[1:]) < 1, "el pistón no es una sola pieza"
    return {"pistones": (s[0], set()), "segmentos": (une(seg), set()), "bulones": (barra(BULON - 0.02, -32, 32) - barra(6.5, -40, 40), set())}


def compresion():
    """(relación de compresión, cm3 de la cámara de la culata, cm3 de los rebajes del pistón), medidas sobre los sólidos con las válvulas cerradas."""
    c, y0 = CILINDROS[0], DIAMETRO / 2
    v = cu.distribucion(-1, 0)                # con el cilindro 1 en su PMS de encendido las cuatro válvulas están cerradas
    gas = une(cu.cortes(1.5)["gases"]) ^ cil(y0, 40).translate((c, 0, 0))
    gas = (gas - une([v["asientos"][0], *(v["valvulas"][0].translate(tuple(0.03 * k for k in eje(l))) for l in (-1, 1))])).decompose()
    camara = min((k for k in gas if k.bounding_box()[2] < 0.01), key=lambda k: k.bounding_box()[5]).volume() / 1000
    alto = CORONA + BIELA + MANIVELA - b.CULATA
    rebajes = (cil(y0 - 0.05, 9, n=144).translate((0, 0, CORONA - 9)) - une([piston()[n][0] for n in ("pistones", "segmentos")])).trim_by_plane((0, 0, 1), CORONA - 6.9).volume() / 1000
    area = math.pi * DIAMETRO ** 2 / 400
    muerto = camara + rebajes + math.pi * 91.8 ** 2 / 400 * cu.JUNTA / 10 - area * alto / 10
    return 1 + area * 2 * MANIVELA / 10 / muerto, camara, rebajes


def piezas(paso=1.0):
    p = {"ciguenal": ciguenal(paso)}
    vb, vp = biela(paso * 0.8), piston()
    for grupo in (vb, vp):
        for nombre, (m, crudos) in grupo.items():
            copias = []
            for n, c, l in CILINDRO:
                h = altura(n, l)
                if grupo is vp:
                    copias.append(m.rotate((0, 0, 0 if l > 0 else 180)).translate((l * c, 0, h)).transform(matriz(l)))   # la flecha siempre mira al frente
                else:
                    y, z = codo(n, l)
                    by, bz = h * l * 0.5, h * math.cos(math.radians(30))
                    copias.append(m.rotate((-math.degrees(math.atan2(by - y, bz - z)), 0, 0)).translate((CENTRO + c - l * DESFASE, y, z)))
            p[nombre] = (une(copias), crudos)
    malos, n = [], list(p)
    for i, a in enumerate(n):
        assert p[a][0].status() == mf.Error.NoError and p[a][0].volume() > 0, a
        malos += [(a, c, round((p[a][0] ^ p[c][0]).volume())) for c in n[i + 1:] if (p[a][0] ^ p[c][0]).volume() > 30]
    assert not malos, f"piezas que se meten unas en otras (mm3): {malos}"
    return p


def comprobar(p, fijas):
    """El tren no toca las piezas `fijas` (bloque, culatas...)."""
    malos = [(a, c, round((m ^ q).volume()), [round(v) for v in (m ^ q).bounding_box()]) for a, (m, _) in p.items() for c, (q, _) in fijas.items() if (m ^ q).volume() > 40]
    assert not malos, f"choques: {malos}"


ACERO, NEGRO = ("acero", "#c4c2bc", 0.25), ("acero", "#3a3632", 0.45)
MATERIAL = {"ciguenal": ACERO, "ciguenal*": ("mate", "#3b3835", 0.55), "pistones": ("acero", "#b9b9b6", 0.38), "segmentos": ("acero", "#55524e", 0.35), "bulones": ACERO, "cojinetes_biela": ACERO, "tornillos_biela": NEGRO}


def main(carpeta="salida/tren_6g72", muestras=64, paso=1.0, *vistas):
    carpeta = Path(carpeta)
    carpeta.mkdir(parents=True, exist_ok=True)
    partes = piezas(float(paso))
    for n, (m, _) in partes.items():
        print(n, m.num_tri(), "triángulos", round(m.volume() / 1000, 1), "cm3", flush=True)
        k = m.to_mesh()
        b.guardar_stl(carpeta / f"{n}.stl", k.vert_properties[:, :3], k.tri_verts)
    b.VISTAS.update(tren=(-0.9, -0.8, 0.45), abierto=(-0.75, -1.0, 0.75))
    for v in (vistas or ("tren", "abajo", "abierto")) if int(muestras) else ():
        todas, propio = dict(partes), dict(MATERIAL)
        if v != "tren":
            fijas = b.piezas(1.3)
            comprobar(partes, fijas)
            todas.update(fijas)
            propio.update({k: ("mate", "#4a4541", 0.6) for k in ("bloque", "bancada", "soporte_sensor")})
        if v == "abierto":
            import culata_6g72 as c
            for n, (m, crudos) in c.piezas(1.4, -1).items():
                todas[n] = (c.montar(m, 1), crudos)
            propio.update(c.MATERIAL)
        b.renderizar(b.escena(todas, tono="#8f8f8d", mancha="#7a7874", relieve=0.2, propio=propio), carpeta, int(muestras), [v])


if __name__ == "__main__":
    main(*sys.argv[1:])
