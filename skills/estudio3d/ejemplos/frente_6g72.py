"""Frente del 6G72 DOHC: correa, tensor, rodillo guía, bomba de agua, bomba de aceite, disco del sensor y polea exterior.

Uso: python frente_6g72.py [carpeta] [muestras]
Ejes, los del motor (ver tren_6g72.py); la correa y las ruedas siguen a cu.GIRO.
Dato: correa de 257 dientes, paso 8 y 32 de ancho.
Medido en el corte 11E-6 y en las láminas 11E-55, 11E-60, 11E-69 y 11E-102: sitio y radio de las ruedas, excéntrica del tensor, brazo,
largo de la polea exterior y contorno de las piezas. Sin contrastar (compendio del usuario): tornillo M14 de la polea.
Retén delantero de 37x50x6: ficha del 6G72 y corte 11E-6, donde sale de 36,5 por dentro y 51 por fuera, directo sobre el cigüeñal.
De fotos del usuario, llevadas a escala con las ruedas y el retén: contorno y nervios de la bomba de agua y de la caja de la bomba de aceite.
Estimado: grosores, rotores, soporte y sitio exacto del filtro, y forma interior de las bombas.
"""
import math
import sys
from pathlib import Path

import manifold3d as mf
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import motor_6g72_fundido as b
import culata_6g72 as cu
import poleas_6g72 as q
from culata_6g72 import muelle, perno
from motor_6g72_fundido import (BOMBA_ACEITE, BOMBA_AGUA, F, FALDON, GALERIA, PATA_M10, PLACA, PLACA_AGUA, TIRANTE_FILTRO, boca_agua, cil, dcaja,
                                dpoligono, dprisma, dtrazo, hacia_x, rosca, suave)
from poleas_6g72 import BOMBA, EJE_TENSOR, GUIA, HUNDIDO, LARGO, LOMO, PASO, PLANO, TENSOR, extruye
from tren_6g72 import barra, molde, une

X = -F                                     # cara delantera del bloque
RUEDA = (PLANO - 16.8, PLANO + 16.8)       # ancho de las ruedas lisas
ORUGA = (92.0, 72.0)                       # tornillo de arriba del tensor hidráulico, en la caja de la bomba (11E-60)
CARTER_FRENTE = [(-210.5, 83.0), (-210.5, -72.0)]   # x, y de los dos tornillos del cárter que van en la caja
FILTRO = (-230.0, 136.0)                   # x, y del eje del filtro: del lado del compresor, como en 11E-102 y las fotos del motor de frente
PIE = 143.0                                # y del tornillo que une el tirante al soporte del filtro
CARA_FILTRO, TRES = -214.0, [(109, 53), (151, 61), (157, 4)]   # cara donde apoya su soporte y sus tornillos (foto)
PLACA_FILTRO = [(104, 58), (142, 71), (159, 69), (168, 3), (158, -7), (106, 7)]
SENSOR_CIG = [(63.0, -1.2), (55.6, 29.7)]    # tornillos del sensor del cigüeñal, medidos en la lámina D de 13A-61
USA_CAJA = [p for i, p in enumerate(BOMBA_ACEITE) if i != 2]   # el 2 es del tensor
CHUPON = (-195.9, -28.0, -70.0)             # boca de la aspiración: x, y, z de su cara


# ---------- correa ----------

def correa():
    ruedas, sale, arco, recta, largo = q.recorrido(q.tensa())
    assert abs(largo - LARGO) < 1e-3
    tramos, s = [], 0.0                    # (s inicial, largo, punto(t), normal(t))
    n = len(ruedas)
    for i in range(1, n + 1):
        (y0, z0, r0, s0), (y1, z1, r1, s1) = ruedas[i - 1], ruedas[i % n]
        a = sale[i - 1]
        u = np.array([math.cos(a), math.sin(a)])
        p0, p1 = np.array([y0, z0]) + s0 * r0 * u, np.array([y1, z1]) + s1 * r1 * u
        tramos.append((s, recta[i - 1], lambda t, p0=p0, p1=p1, L=recta[i - 1], u=u: (p0 + (p1 - p0) * t / L, u)))
        s += recta[i - 1]
        giro = arco[i % n] * r1

        def curva(t, c=np.array([y1, z1]), r=r1, g=s1, a=a):
            v = a + g * t / r
            w = np.array([math.cos(v), math.sin(v)])
            return c + g * r * w, w
        tramos.append((s, giro, curva))
        s += giro

    def en(t):
        t %= LARGO
        for s0, L, f in tramos:
            if t <= s0 + L + 1e-6:
                return f(t - s0)
        return tramos[-1][2](tramos[-1][1])
    v = [en(t) for t in np.arange(0, LARGO, 1.0)]
    cinta = mf.CrossSection([[tuple(p + w * LOMO) for p, w in v]]) - mf.CrossSection([[tuple(p - w * (HUNDIDO - 0.04)) for p, w in v]])
    fase = (q.hueco_en()["ciguenal"] - sale[0] + math.radians(cu.GIRO)) * ruedas[0][2]
    dientes = []
    for k in range(257):
        p, w = en(fase + PASO * k)
        o = p - w * (HUNDIDO + 0.86)
        t = np.array([-w[1], w[0]])
        dientes += [mf.CrossSection.circle(2.42, 20).translate(tuple(o)), mf.CrossSection.batch_hull([mf.CrossSection.circle(0.1, 6).translate(tuple(o + t * j + w * h)) for j in (-2.3, 2.3) for h in (0, 1.4)])]
    return extruye(cinta + mf.CrossSection.batch_boolean(dientes, mf.OpType.Add), PLANO - 16, PLANO + 16)


# ---------- ayudas ----------

def hexagono(ancho, x1, x2, y, z):
    return hacia_x(mf.Manifold.extrude(mf.CrossSection.circle(ancho / math.sqrt(3), 6), x2 - x1), 1).translate((x1, y, z))


def tornillo(d, y, z, cabeza, fondo, boca=X):
    """Tornillo con arandela, de la cara de apoyo x=`cabeza` a la rosca de `boca`, de profundidad `fondo`."""
    h = {6: 10, 8: 12, 10: 14, 14: 22}[d]
    paso = {6: 1.0, 8: 1.25, 10: 1.25, 14: 1.5}[d]
    m = hacia_x(perno(d, paso, fondo, 0.05, -(fondo - 2.5)), -1).translate((boca, y, z))
    if boca - cabeza > 0.1:
        m += barra(d / 2 - 0.2, cabeza - 0.05, boca + 0.1, y, z, 32)
    return m + barra(h * 0.72, cabeza - 1.6, cabeza, y, z, 48) + hexagono(h, cabeza - 1.6 - d * 0.7, cabeza - 1.5, y, z)


def fundida(paso, limites, f, sigue=()):
    """Pieza de molde: distancia `f(x, y, z)`; devuelve (malla, ids en bruto)."""
    m = molde(paso, *limites)
    x, y, z = np.meshgrid(*m.ejes, indexing="ij", sparse=True)
    m.campo = np.asarray(np.broadcast_to(f(x, y, z), m.campo.shape), np.float32)
    return m.malla().simplify(0.05).as_original()


def mecaniza(m, corte):
    s = m - une(corte).as_original()
    t = sorted(s.decompose(), key=lambda k: -k.volume())
    assert sum(k.volume() for k in t[1:]) < 0.002 * t[0].volume(), [round(k.volume()) for k in t]
    return t[0], {m.original_id()}


# ---------- tensor y rodillo ----------

def rueda_lisa(r, y, z, eje):
    """Rueda de chapa con su rodamiento; `eje` es el radio del cubo interior."""
    x1, x2 = RUEDA
    aro = barra(r, x1, x2, y, z, 160) - barra(r - 4, x1 - 1, x2 + 1, y, z, 128)
    bola = barra(r - 3.9, PLANO - 9, PLANO + 9, y, z, 128) - barra(eje, x1, x2, y, z, 96)
    ranuras = [barra(eje + (r - 4 - eje) * 0.68, *c, y, z, 96) - barra(eje + (r - 4 - eje) * 0.32, x1, x2, y, z, 96) for c in ((PLANO - 10, PLANO - 8), (PLANO + 8, PLANO + 10))]
    return aro + bola - une(ranuras)


def tensor():
    """Rueda, excéntrica, brazo y tensor hidráulico. El brazo queda donde lo deja la correa."""
    g = q.tensa()
    y, z, _, _ = q.recorrido(g)[0][1]
    ye, ze = EJE_TENSOR
    ty, tz = y, z - 6.4                    # tornillo de la excéntrica
    centro = barra(13.95, PLANO - 13, PLANO + 18.2, y, z) - barra(5.1, -300, 0, ty, tz, 40) - une([barra(2.1, PLANO - 14, PLANO - 4, y + s * 6.5, z + 8.7, 24) for s in (-1, 1)])
    empuje = (ye + 1.0, ze - 30.0)

    def f(x, yy, zz):
        d = dprisma(dtrazo(yy, zz, [(ye, ze), (ty, tz)], 11), x, -214.6, -207.2, 1.5)
        d = suave(d, dprisma(np.hypot(yy - ye, zz - ze) - 13.5, x, -241, X - 0.9, 1.5), 4)
        d = suave(d, dprisma(np.hypot(yy - ty, zz - tz) - 12, x, -214.6, -203.2, 1), 3)
        return suave(d, dprisma(dtrazo(yy, zz, [(ye, ze), empuje], 7.5), x, -231, -207.2, 2), 5)
    x0 = -223.0
    brazo = mecaniza(fundida(1.0, ((-245, X + 2), (-32, 48), (48, 118)), f),
                     [barra(8.2, -300, 0, ye, ze, 48), barra(14.6, -260, -214.75, y, z), barra(9, -260, -214.6, ty, tz), hacia_x(rosca(10, 1.25, 20), -1).translate((-214.6, ty, tz)),
                      mf.Manifold.cube((60, 30, 13)).translate((-250, ye + 7.0, empuje[1] - 7.5))])
    buje = barra(8.15, -242.4, X - 0.05, ye, ze, 48) + barra(14, -244, -241.05, ye, ze) - barra(5.1, -300, 0, ye, ze, 40)
    zt, y1, y2 = empuje[1] - 1.0, ye + 13.0, ye + 47.0

    def h(x, yy, zz):
        d = dprisma(np.hypot(x - x0, zz - zt) - 14.5, yy, y1, y2, 2)
        d = suave(d, dprisma(dtrazo(yy, zz, [(y2 - 12, zt + 1), ORUGA], 11), x, -222, -200.6, 2), 6)
        d = suave(d, dprisma(dtrazo(yy, zz, [(y1 + 9, zt - 6), BOMBA_ACEITE[2]], 9.5), x, -220, -200.6, 2), 5)
        return suave(d, dcaja((x, yy, zz), (x0, y2 + 9, zt), (10, 14, 8), 3), 6)
    al = [(*ORUGA,), BOMBA_ACEITE[2]]
    cuerpo = mecaniza(fundida(1.0, ((-243, -196), (24, 112), (22, 92)), h),
                      [barra(4.3, -300, 0, *p, 32) for p in al] + [barra(9.5, -260, -218.6 if i else -220.6, *p, 48) for i, p in enumerate(al)] +
                      [mf.Manifold.cube((20, 200, 200)).translate((-201.75, 0, 0)), barra(60, -207.35, -190), barra(10.5, -210, -190, *BOMBA_ACEITE[0])] +
                      [cil(6.35, 40, n=64).rotate((-90, 0, 0)).translate((x0, y1 - 11, zt)), cil(1, 40, n=16).translate((x0, y1 + 5, zt))])
    vastago = cil(6, 24 + y1 - ye - 7.05, n=64).rotate((-90, 0, 0)).translate((x0, ye + 7.05, zt))
    tornillos = [tornillo(10, ye, ze, -244.0, 18), tornillo(10, ty, tz, PLANO - 13, 20, -214.6), tornillo(8, *ORUGA, -220.6, 12, -201.7), tornillo(8, *BOMBA_ACEITE[2], -218.6, 12)]
    return {"rueda_tensor": (rueda_lisa(TENSOR[2], y, z, 14), set()), "excentrica": (centro + buje, set()), "brazo_tensor": brazo, "tensor_hidraulico": cuerpo, "vastago_tensor": (vastago, set())}, tornillos


def rodillo():
    y, z, r = GUIA

    def f(x, yy, zz):
        d = dprisma(np.hypot(yy - y, zz - z) - 15, x, -215.6, X, 1.5)
        for p in PATA_M10:
            d = suave(d, dprisma(dtrazo(yy, zz, [(y, z), p], 10), x, -199, X, 2), 7)
            d = suave(d, dprisma(np.hypot(yy - p[0], zz - p[1]) - 12, x, -203, X, 2), 4)
        return d
    # en la cara de apoyo, un plano exacto
    m = fundida(1.0, ((-220, X + 6), (-172, -104), (62, 150)), lambda x, yy, zz: f(x - 3 * (x > X - 2), yy, zz))
    soporte = mecaniza(m, [mf.Manifold.cube((30, 200, 200)).translate((X - 0.03, -240, 0)), hacia_x(rosca(10, 1.25, 22), -1).translate((-215.6, y, z))] + [barra(5.2, -300, 0, *p, 40) for p in PATA_M10])
    centro = barra(13.95, PLANO - 10, -215.65, y, z) - barra(5.1, -300, 0, y, z, 40)
    tornillos = [tornillo(10, *p, -203, 20) for p in PATA_M10] + [tornillo(10, y, z, PLANO - 10, 22, -215.6)]
    return {"rueda_guia": (rueda_lisa(r, y, z, 14) + centro, set()), "soporte_guia": soporte}, tornillos


# ---------- bomba de agua ----------

# contorno de la placa en la foto de frente (píxeles; la rueda, en 229,186) y su escala
_foto = lambda u, v: (BOMBA[0] + (229 - u) * 0.585, BOMBA[1] - (v - 186) * 0.585)
SILUETA = [_foto(*k) for k in ((186, 84), (235, 78), (262, 88), (300, 135), (318, 150), (385, 205), (397, 222), (397, 290), (390, 318), (370, 320), (300, 303), (275, 312), (256, 298), (240, 272),
                               (205, 278), (165, 268), (130, 300), (95, 340), (75, 335), (35, 290), (28, 255), (45, 240), (105, 218), (124, 168), (160, 112))]
MONTAJE = [(y0 + l * a, z0 + h) for l in (1, -1) for y0, z0 in (boca_agua(l),) for a, h in PLACA_AGUA] + [BOMBA_AGUA[4]]   # los cinco tornillos al bloque
CIERRE = [_foto(*k) for k in ((192, 99), (305, 143), (311, 218), (135, 224), (327, 247))]     # tornillos de la propia bomba


def dbomba(y, z):
    """Contorno de la bomba de agua: la silueta de la foto más las bocas y orejas donde las tiene el bloque."""
    d = dpoligono(y, z, SILUETA)
    for l in (1, -1):
        d = suave(d, np.hypot(y - boca_agua(l)[0], z - boca_agua(l)[1]) - 21, 6)
    for p in MONTAJE:
        d = suave(d, np.hypot(y - p[0], z - p[1]) - 10, 8)
    return d


def bomba_agua():
    yb, zb, r = BOMBA
    bocas = [boca_agua(l) for l in (1, -1)]
    codos = [[bocas[0], _foto(108, 262), _foto(150, 205), _foto(178, 150)], [bocas[1], _foto(300, 262)]]    # conductos en relieve
    nervios = [((250, 130), (270, 100)), ((275, 150), (305, 143)), ((205, 125), (192, 99)), ((293, 200), (318, 150)), ((296, 205), (385, 210)), ((311, 218), (311, 240)), ((190, 250), (165, 268)),
               ((240, 250), (277, 297)), ((265, 240), (300, 262)), ((225, 125), (232, 82)), ((215, 250), (205, 278))]

    def f(x, y, z):
        s = dbomba(y, z)
        d = dprisma(s, x, X - 7, X + 8, 1.5)
        d = suave(d, dprisma(np.maximum(s, -s - 5), x, X - 14, X + 8, 1.5), 3)                 # canto levantado
        d = suave(d, dprisma(np.hypot(y - yb, z - zb) - 45, x, X - 19, X + 8, 4), 6)
        d = suave(d, dprisma(np.hypot(y - yb, z - zb) - 19, x, X - 27.5, X - 10, 2), 6)
        for c, ancho in zip(codos, (17, 19)):
            d = suave(d, np.maximum(dprisma(dtrazo(y, z, c, ancho), x, X - 21, X + 8, 8), s), 5)
        for a, c in nervios:
            d = suave(d, dprisma(np.maximum(dtrazo(y, z, [_foto(*a), _foto(*c)], 1.8), s), x, X - 15, X, 1), 4)
        for y0, z0 in MONTAJE:
            d = suave(d, dprisma(np.hypot(y - y0, z - z0) - 9.5, x, X - 13, X + 8, 1.5), 4)
        for y0, z0 in CIERRE:
            d = suave(d, dprisma(np.hypot(y - y0, z - z0) - 7, x, X - (15 if z0 > 175 else 22), X + 8, 1.5), 4)
        a, c = _foto(200, 268), _foto(181, 298)                               # desagüe de abajo y toma de arriba
        for u, v, x0, rr in ((a, c, X - 13, 7), (_foto(218, 112), _foto(218, 78), X - 13, 8)):
            t = np.clip(((y - u[0]) * (v[0] - u[0]) + (z - u[1]) * (v[1] - u[1])) / ((v[0] - u[0]) ** 2 + (v[1] - u[1]) ** 2), 0, 1)
            d = suave(d, np.sqrt((y - u[0] - t * (v[0] - u[0])) ** 2 + (z - u[1] - t * (v[1] - u[1])) ** 2 + (x - x0) ** 2) - rr, 3)
        return d
    m = fundida(1.1, ((X - 32, X + 12), (-135, 135), (62, 262)), f)
    # canales abiertos por detrás, como en las fotos de la pieza suelta: los cierra la contratapa
    e = mf.Manifold.sphere(11.5, 48).scale((0.5, 1, 1))
    canales = []
    for (y0, z0), c in zip(bocas, codos):
        dentro = c[:3] + [(yb + 27, zb + 8)] if len(c) > 2 else c + [(yb - 24, zb - 20)]
        for u, v in zip(dentro, dentro[1:]):
            canales.append(mf.Manifold.batch_hull([e.translate((x, *p)) for x in (X - 10.5, X + 6) for p in (u, v)]))
        canales.append(barra(16, X - 10, X + 5, y0, z0))
    hueco = [barra(37, X - 15, X + 20, yb, zb), barra(12, X - 4.2, X, 0, GALERIA), barra(8, -300, 0, yb, zb)] + canales
    plano = mf.Manifold.cube((40, 400, 400)).translate((X - 1.0, -200, 0))
    ty, tz = EJE_TENSOR
    cuerpo = mecaniza(m, hueco + [plano, barra(14.5, -260, 0, ty, tz)] + [barra(4.4, -300, 0, *p, 32) for p in MONTAJE] + [barra(9.4, -260, X - 13, *p, 48) for p in MONTAJE] + [barra(2.6, -300, X - 18, *p, 24) for p in CIERRE])
    plana = contorno(lambda y, z: dbomba(y, z) + 1.5, (-135, 135), (62, 262))
    vacio = une([barra(37.5, X - 2, X + 2, yb, zb)] + canales) ^ mf.Manifold.cube((1, 400, 400)).translate((X - 1, -200, 0))
    junta = extruye(plana, X - 0.97, X - 0.03) - vacio - une([barra(4.6, -200, 0, *p, 32) for p in MONTAJE]) - barra(12, -200, 0, 0, GALERIA) - barra(14.5, -200, 0, ty, tz)
    # contratapa con la toma del tubo del valle; donde está el bloque, cierra el bloque
    pared = b.bloque()[0]
    pared = mf.CrossSection.batch_boolean([pared.transform(np.array([[0, 1, 0, 0], [0, 0, 1, 0], [1, 0, 0, 0]], float)).slice(X + h) for h in (0.3, 2, 4, 5.8)], mf.OpType.Add).offset(0.6, mf.JoinType.Round, quality=32)
    placa = max((plana - pared).decompose(), key=lambda k: k.area())
    tapa = extruye(placa, X, X + 5.8) + barra(22, X, X + 16, yb, zb) - barra(16.5, X - 10, X + 40, yb, zb)
    tapa -= barra(17.35, X + 3.5, X + 30, yb, zb)            # aquí entra el tubo de agua del valle
    junta = max(junta.decompose(), key=lambda k: k.volume())
    x1, x2 = RUEDA
    g = math.degrees(-math.radians(cu.GIRO) * q.radio(24) / (r + LOMO))
    # rodete de chapa: disco delante y seis aletas a la vista por detrás, curvadas hacia atrás del giro (fotos)
    t = np.linspace(0, 1, 9)
    rr, an = 14 + 19 * t, 0.62 * t ** 1.3
    linea = np.c_[rr * np.cos(an), rr * np.sin(an)]
    ala = mf.CrossSection.batch_boolean([mf.CrossSection.batch_hull([mf.CrossSection.circle(0.9, 16).translate(p) for p in par]) for par in zip(linea, linea[1:])], mf.OpType.Add)
    # el borde de atrás cae hacia el cubo
    bisel = hacia_x(mf.Manifold.revolve(mf.CrossSection([[(0, 0), (34, 0), (34, 10.4), (22, 10.4), (13, 6)]]), 96), 1).translate((X - 14, 0, 0))
    alabes = [extruye(ala, X - 13, X - 3.6).rotate((60 * i, 0, 0)) ^ bisel for i in range(6)]
    rodete = barra(34, X - 14, X - 12.4) - barra(12, X - 15, X) + une(alabes) + barra(14, X - 14, X - 7) + barra(10, X - 8, X - 5) + barra(7.9, x1 + 6, X - 4) - barra(4, X - 6, X)
    rodete += barra(r, x1, x2, n=160) - barra(r - 4, x1 + 4, x2 + 1, n=128) + barra(11, x1 + 3, x2 - 14)
    # cara en cono suave con el cubo a la vista (fotos)
    rodete -= hacia_x(mf.Manifold.revolve(mf.CrossSection([[(12.5, -1), (32, -1), (32, 0.2), (12.5, 2.4)]]), 128), 1).translate((x1, 0, 0)) + barra(5, x1 - 1, x1 + 1.2, n=6)
    rodete = rodete.rotate((g, 0, 0)).translate((0, yb, zb))
    return {"bomba_agua": cuerpo, "tapa_bomba_agua": (tapa, set()), "junta_bomba_agua": (junta, set()), "rodete_bomba": (rodete, set())}, \
        [tornillo(8, *p, X - 13, 8 if p[0] > 80 else 12) for p in MONTAJE]


def contorno(f, ry, rz, paso=0.6):
    """Sección yz donde la distancia plana `f(y, z)` es negativa."""
    from skimage.measure import find_contours
    y, z = np.arange(*ry, paso), np.arange(*rz, paso)
    d = f(y[:, None], z[None, :])
    c = [np.c_[ry[0] + k[:, 0] * paso, rz[0] + k[:, 1] * paso] for k in find_contours(d, 0)]
    return max((seccion(k[:-1]) for k in c), key=lambda k: k.area()).simplify(0.03)


def seccion(pts):
    """Contorno cerrado, recorrido en cualquiera de los dos sentidos."""
    p = np.asarray(pts, float)
    a = np.sum(p[:, 0] * np.roll(p[:, 1], -1) - p[:, 1] * np.roll(p[:, 0], -1))
    return mf.CrossSection([(p if a > 0 else p[::-1]).tolist()])


# ---------- bomba de aceite ----------

def rotores():
    """Trocoide de 8 y 9 lóbulos (contados y medidos en una foto): el interior lo mueven los dos planos del cigüeñal."""
    n, exc, rr, R = 8, 3.3, 8.5, 39.8      # lóbulos del interior, excentricidad, radio de los del exterior y su círculo
    t = np.linspace(0, 2 * math.pi, 1440, endpoint=False)
    k = (n + 1) * exc
    fi = np.arctan2(np.sin(n * t), R / k + np.cos(n * t))                 # envolvente epitrocoidal
    y = R * np.cos(t) - (rr + 0.08) * np.cos(t + fi) + exc * np.cos((n + 1) * t)
    z = R * np.sin(t) - (rr + 0.08) * np.sin(t + fi) + exc * np.sin((n + 1) * t)
    # medidos en su propio giro: el interior va n+1 huecos por n lóbulos
    dentro = seccion(np.c_[y, z])
    hueco = mf.CrossSection.circle(R - rr + 2 * exc + 0.15, 200) - mf.CrossSection.batch_boolean(
        [mf.CrossSection.circle(rr, 96).translate((R * math.cos(a), R * math.sin(a))) for a in np.arange(n + 1) * 2 * math.pi / (n + 1)], mf.OpType.Add)
    fuera = mf.CrossSection.circle(43.8, 200) - hueco.offset(-2.5, mf.JoinType.Round, quality=64).offset(2.5, mf.JoinType.Round, quality=64)      # rincones redondos
    return dentro, fuera, exc


def planos_eje(holgura):
    """Sección del cigüeñal bajo el rotor: círculo de 21 con dos planos a 17,5."""
    return mf.CrossSection.circle(21 + holgura, 128) ^ mf.CrossSection.square((60, 2 * (17.5 + holgura)), True)


def bomba_aceite():
    """Caja, tapa, rotores, retén y disco del sensor."""
    g = cu.GIRO
    placa = [(y * 0.985, max(z, FALDON)) for y, z in PLACA]
    seg = lambda y, z: np.maximum(dpoligono(y, z, placa), np.maximum(11.5 + 5 - np.hypot(y - EJE_TENSOR[0], z - EJE_TENSOR[1]), -dbomba(y, z) + 3))
    cx, cy, cz = CHUPON

    def f(x, y, z):
        d = dprisma(seg(y, z), x, -193.5, X + 8, 1.5)
        borde = np.maximum(seg(y, z), -seg(y, z) - 6)
        d = suave(d, dprisma(borde, x, -200, X + 8, 1.5), 3)
        d = suave(d, dprisma(np.hypot(y, z) - 56, x, -207.6, X + 8, 2), 5)
        d = suave(d, dprisma(np.hypot(y, z) - 37, x, -211.4, -200, 1.5), 4)
        for p in BOMBA_ACEITE:
            d = suave(d, dprisma(np.hypot(y - p[0], z - p[1]) - 10, x, -200.4, X + 8, 1.5), 4)
        for p in SENSOR_CIG:
            d = suave(d, dprisma(np.hypot(y - p[0], z - p[1]) - 7.5, x, -208.4, X + 8, 1), 3)
        d = suave(d, dprisma(np.hypot(y - 54, z + 18) - 6.5, x, -222, -200, 1), 2)     # casquillo de la tapa (13A-61, lámina D)
        d = suave(d, dprisma(np.hypot(y - ORUGA[0], z - ORUGA[1]) - 9.5, x, -201.7, X + 8, 1.5), 4)
        for p in ((-90, 60), (-100, 2), (72, 58), (92, 38)):                  # nervios
            d = suave(d, dprisma(dtrazo(y, z, [(0, 0), p], 2), x, -199, X, 1), 4)
        d = suave(d, dcaja((x, y, z), (-196, 0, FALDON + 6), (7.5, 88, 6), 2), 4)   # labio del cárter
        for _, y0 in CARTER_FRENTE:
            d = suave(d, dcaja((x, y, z), (-203, y0, FALDON + 4), (14, 10, 6), 2), 4)
        d = suave(d, dcaja((x, y, z), (cx, cy, cz + 22), (6.4, 27, 22), 3), 5)      # aspiración
        d = suave(d, dprisma(dpoligono(y, z, PLACA_FILTRO), x, CARA_FILTRO, -192, 2), 5)     # cara del filtro
        return suave(d, dprisma(np.hypot(x + 207, y - 58) - 12, z, -34, 0, 2), 5)              # válvula de alivio
    m = fundida(1.1, ((-222, X + 12), (-134, 174), (-78, 86)), f)
    corte = [mf.Manifold.cube((40, 400, 400)).translate((X - 0.03, -200, -200)), mf.Manifold.cube((60, 300, 40)).translate((-240, -150, cz - 40))]
    corte += [mf.Manifold.cube((60, 100, 60)).translate((-240, -156, FALDON - 60)), mf.Manifold.cube((60, 100, 60)).translate((-240, 80, FALDON - 60)) + mf.Manifold.cube((60, 4, 60)).translate((-240, 76, FALDON - 60))] + [mf.Manifold.cube((40, 240, 60)).translate((-247.3, -120, FALDON - 60)) - barra(56.6, -250, -190)]
    corte += [mf.Manifold.cube((14, 400, 400)).translate((-218, -200, -200)) - barra(80, -230, -190) - mf.Manifold.cube((30, 80, 100)).translate((-225, 103.5, -15))]
    dentro, fuera, exc = rotores()
    corte += [barra(44, -203.7, X + 1, exc, 0, 160), barra(50.05, X - 5.3, X + 1), barra(22, -230, X), barra(25.02, -230, -206.2, n=128)]
    corte += [barra(4.4, -300, 0, *p, 32) for p in BOMBA_ACEITE] + [barra(15, -230, -201.68, *ORUGA), hacia_x(rosca(8, 1.25, 12), -1).translate((-201.7, *ORUGA))]
    # aspiración (abajo) y descarga hacia la entrada de la galería del bloque y hacia el filtro
    corte += [cil(8, 36, n=48).translate((cx, cy, cz - 1)), une([rosca(8, 1.25, 14).rotate((180, 0, 0)).translate((cx, cy + s * 19, cz)) for s in (-1, 1)])]
    corte += [mf.Manifold.cube((30, 400, 400)).translate((-237.3, -200, -200)) - barra(40, -240, -200) - mf.Manifold.cube((40, 200, 12)).translate((-240, -100, FALDON - 2)) - mf.Manifold.cube((40, 90, 110)).translate((-240, 90, -15))]
    corte += [barra(9.6, -230, -200.4, *p, 48) for p in USA_CAJA]
    corte += [barra(9, -230, -208.18, *p, 48) + hacia_x(rosca(6, 1, 13), -1).translate((-208.2, *p)) for p in SENSOR_CIG] + [barra(3.3, -230, -209, 54, -18, 32)]
    corte += [hacia_x(rosca(8, 1.25, 14), -1).translate((CARA_FILTRO, *p)) for p in TRES]
    corte += [hacia_x(cil(rr, 14), 1).translate((CARA_FILTRO - 1, *p)) for *p, rr in ((133, 27, 7), (132, 52, 7))]
    corte += [hacia_x(cil(7, 14), 1).translate((CARA_FILTRO - 1, 141, 27)), rosca(18, 1.5, 24).rotate((180, 0, 0)).translate((-207, 58, -34))]
    corte.append(cil(13.6, 30, n=64).translate((-207, 58, -64)))         # asiento del tapón de alivio
    # tapa con cinco orejas y tornillos M5 embutidos (11E-102 enseña el contorno con orejas; cuántas y dónde, estimado)
    orejas = [(50.5 * math.cos(math.radians(a)), 50.5 * math.sin(math.radians(a))) for a in (10, 85, 165, 262, 325)]
    corte += [barra(6.3, X - 5.3, X + 1, *p, 40) + barra(2.55, X - 15, X, *p, 24) for p in orejas]
    tapa = une([extruye(mf.CrossSection.circle(50, 160), X - 5.25, X - 0.05)] + [barra(6.2, X - 5.25, X - 0.05, *p, 40) for p in orejas]) - barra(24, -230, 0)
    tapa -= une([barra(2.7, X - 9, X + 1, *p, 24) + barra(4.6, X - 3, X + 1, *p, 32) for p in orejas]) + barra(33, X - 1.05, X + 1) - barra(28, X - 2, X + 2)
    corte += [rosca(6, 1, 9).rotate((180, 0, 0)).translate((x, y, FALDON)) for x, y in CARTER_FRENTE]
    caja = mecaniza(m, corte)
    # el interior va con el cigüeñal; el exterior, a 8/9 de su giro
    ri = extruye(dentro.rotate(0) - planos_eje(0.03).rotate(0), -203.5, X - 5.35)
    ri = ri.rotate((g, 0, 0))
    re = max((extruye(fuera.rotate(a), -203.5, X - 5.35).translate((0, exc, 0)) for a in np.arange(0, 40, 0.5)), key=lambda k: -(k ^ ri).volume())
    disco = mf.CrossSection.circle(34.5, 128)              # el plato asoma tras la polea dentada (foto de la pieza)
    for i in range(3):                      # tres aletas, a 120 grados
        disco += q.ventana(24, 43, 28, 24, 2).rotate(120 * i + 114)            # 24 grados tras la chaveta (dibujo en MaxxECU): cada aspa pasa por el sensor de 5 antes a 45 después de cada PMS (Stealth316)
    disco = extruye(disco - planos_eje(0.03), -213.95, -212.45).rotate((g, 0, 0))
    perfil = [(18.55, -209.6), (19.6, -211.2), (20.4, -212.2), (24.98, -212.2), (24.98, -206.3), (23.6, -206.3), (23.6, -210.8), (21.2, -210.8), (21.2, -207), (19.8, -207)]
    reten = hacia_x(seccion([(r, x + 212.4) for r, x in perfil]).revolve(160), 1).translate((-212.4, 0, 0))
    tornillos = [tornillo(8, *p, -200.4, 12) for p in USA_CAJA] + [barra(2.5, X - 14, X - 2.9, *p, 24) + barra(4.5, X - 2.95, X - 0.3, *p, 32) - mf.Manifold.extrude(mf.CrossSection.square((5, 1), True) + mf.CrossSection.square((1, 5), True), 2).rotate((0, 90, 0)).translate((X - 1.8, *p)) for p in orejas]
    return {"caja_bomba_aceite": caja, "tapa_bomba_aceite": (tapa, set()), "rotor_interior": (ri, set()), "rotor_exterior": (re, set()),
            "reten_delantero": (reten, set()), "disco_sensor": (disco, set()),
            "tapon_alivio": (cil(13, 2.4, n=64).translate((-207, 58, -36.5)) + mf.Manifold.extrude(mf.CrossSection.circle(22 / math.sqrt(3), 6), 11).translate((-207, 58, -47.4)) + perno(18, 1.5, 24, 0.05, -9).rotate((180, 0, 0)).translate((-207, 58, -34.05)) - cil(5.7, 20, n=48).translate((-207, 58, -40)) , set()),
            # émbolo y resorte de la válvula de alivio, dentro del tapón (16 y 17 de 11E-102); medidas, estimadas
            "valvula_alivio": ((cil(7.2, 11.5, n=64) - cil(5.7, 8.5, n=48).translate((0, 0, -1)) + (muelle(4.5, .7, 14.6, 6)).translate((0, 0, -15.8))).translate((-207, 58, -23.6)), set())}, tornillos


BASE = -30.0                               # z del plato donde enrosca el filtro


def filtro():
    from exterior_6g72 import dtubo
    xf, yf = FILTRO
    x0 = CARA_FILTRO

    def f(x, y, z):
        d = dprisma(dpoligono(y, z, PLACA_FILTRO), x, x0 - 12, x0 + 6, 2)
        d = suave(d, dprisma(np.hypot(x - x0 + 6, y - PIE) - 7, z, 50, 75, 1), 3)      # oreja del tirante
        d = suave(d, dcaja((x, y, z), (x0 - 16, 144, 26), (14, 22, 22), 8), 8)
        d = suave(d, dprisma(np.hypot(x - xf, y - yf) - 37, z, BASE, BASE + 12, 2), 8)
        d = suave(d, dprisma(np.hypot(x - xf, y - yf) - 17, z, BASE, BASE + 24, 5), 8)
        d = suave(d, dtubo((x, y, z), np.array([(x0 - 17, 146, 36, 14), (xf, yf, BASE + 20, 15)])), 8)               # brazo macizo hasta el plato (fotos)
        for t in (0, 60, 120):
            d = suave(d, np.maximum(np.maximum(np.abs((x - xf) * math.sin(math.radians(t)) - (y - yf) * math.cos(math.radians(t))) - 1.8, np.hypot(x - xf, y - yf) - 30), np.maximum(z - BASE - 19, BASE - z)), 4)
        return d
    m = fundida(1.1, ((-275, x0 + 8), (92, 190), (BASE - 6, 90)), f)
    corte = [mf.Manifold.cube((40, 200, 200)).translate((x0 - 0.05, 40, -60)), mf.Manifold.cube((120, 130, 20)).translate((-300, 80, BASE - 20))]
    corte += [mf.Manifold.cube((60, 60, 20)).translate((x0 - 30, PIE - 30, 72)), rosca(6, 1, 12).translate((x0 - 6, PIE, 72))]
    corte += [barra(4.4, -300, 0, *p, 32) for p in TRES] + [barra(9.8, -300, x0 - 12, *p, 48) for p in TRES] + [rosca(20, 1.5, 16).rotate((180, 0, 0)).translate((xf, yf, BASE))]
    soporte = mecaniza(m, corte)
    # cartucho MD136466: 82 en el reborde y 80 de largo (las tiendas dan de 82 a 86 y de 65 a 82); caras de la llave en el fondo (foto con su soporte)
    perfil = [(0, -78), (26, -78), (34, -77), (38, -74), (40, -69), (40, -3), (41, -2.5), (41, 1.2), (39.5, 1.9), (35, 1.9), (35, -0.5), (0, -0.5)]
    lata = seccion(perfil).revolve(144)
    lata -= une([mf.Manifold.cube((4, 12, 24), True).translate((40.9, 0, -67)).rotate((0, 0, 360 / 14 * i)) for i in range(14)])
    lata += seccion([(28.5, 1.8), (32.5, 1.8), (32.5, 2.0), (28.5, 2.0)]).revolve(96) + seccion([(28.5, -0.6), (32.5, -0.6), (32.5, 1.9), (28.5, 1.9)]).revolve(96)
    lata -= une([cil(2.6, 4, n=20).translate((18, 0, -2.4)).rotate((0, 0, 45 * i)) for i in range(8)])
    lata = (lata + cil(9, 1.2, n=48).translate((0, 0, -0.6)) + perno(20, 1.5, 16, 1.6, -11).rotate((180, 0, 0)).translate((0, 0, 2))).translate((xf, yf, BASE - 2))
    # interruptor de presión de aceite, encima del brazo
    sonda = (cil(12, 9, n=6) + cil(11, 9, n=48).translate((0, 0, 9)) + cil(6, 10, n=32).translate((0, 0, 18)) + cil(1.6, 9, n=16).translate((0, 0, 28)) + cil(4.8, 8.1, n=32).translate((0, 0, -8))).translate((x0 - 17, 128, 48.1))
    soporte = (soporte[0] - sonda, soporte[1])
    # tirante (7 de 11E-102, solo DOHC): forma del dibujo y sitio donde el bloque da apoyo; medidas, estimadas
    hoja = mf.CrossSection([[(132, 72), (155, 72), (152, 92), (151, 112), (155, 132), (157.5, 146), (155, 153), (148.5, 156.5), (142, 153), (138.5, 146), (134, 128), (126, 115), (116, 109), (114, 102), (119, 95.5), (128, 95), (132, 87)]])
    canto = hoja - hoja.offset(-2.6, mf.JoinType.Miter) ^ mf.CrossSection.square((20, 62)).translate((146, 72))
    ala = (mf.Manifold.cube((X - x0 + 14, 18, 2.6)).translate((x0 - 14, PIE - 8, 72)) + mf.Manifold.cube((10, 22, 2.6)).translate((X - 10, 132, 72))) - cil(3.3, 9, n=32).translate((x0 - 6, PIE, 69))
    tirante = extruye(hoja, X - 2.6, X - 0.05) + extruye(canto, X - 9, X - 2.5) + ala - une([barra(4.5, X - 20, X + 1, *p, 40) for p in TIRANTE_FILTRO])
    tornillos = [tornillo(8, *p, x0 - 12, 14, x0) for p in TRES] + [tornillo(8, *p, X - 2.6, 11) for p in TIRANTE_FILTRO]
    tornillos.append(tornillo(6, 0, 0, -2.6, 12, 0).rotate((0, 90, 0)).translate((x0 - 6, PIE, 72)))
    return {"soporte_filtro": soporte, "sonda_aceite": (sonda, set()), "filtro_aceite": (lata, set()), "tirante_filtro": (tirante, set())}, tornillos


# ---------- polea exterior ----------

PLANO_AC = -286.9                              # x del centro de la correa del alternador y el compresor (11E-6)


def polea_exterior():
    """Polea con dos anillos de goma: el de la llanta y el de un segundo amortiguador por dentro (11E-6, DOHC sin turbo; el hueco de 25 se ve en la foto).
    La garganta de la dirección, acanalada como desde 1992; el corte dibuja la de correa en V de 1991."""
    v = [(61.5, -274.3), (78.2, -274.3), (78.2, -275.6), (75, -275.7)]      # 156,4 en las pestañas y 150 en la pista
    for i in range(6):
        c = PLANO_AC + 8.9 - 3.56 * i
        v += [(75, c + 1.4), (71.6, c), (75, c - 1.4)]
    v += [(75, -298.1), (78.2, -298.2), (78.2, -299.5), (61.5, -299.5)]
    w = [(44, -268.95), (50.2, -268.95)] + [k for i in range(4) for c in (-266.0 + 3.56 * i,) for k in ((50, c - 1.4), (47, c), (50, c + 1.4))] + [(50.2, -253.6), (44, -253.6)]
    gira = lambda p: hacia_x(seccion([(r, x + 300) for r, x in p]).revolve(192), 1).translate((-300, 0, 0))
    cubo = gira([(7.4, -257.03), (45, -257.03), (45, -262), (38, -263), (34.5, -265.5), (34.5, -268), (38, -269.5), (44, -272), (50, -274.6), (57.5, -275), (57.5, -299.4), (51.5, -299.4), (51.5, -282),
                 (48, -280.5), (42, -278), (35, -275), (30, -272.5), (28, -271.5), (25.5, -269), (25.5, -266.5), (7.4, -266.5)]) + gira(w)
    acero = cubo + gira(v) + gira([(25, -282.5), (45.5, -282.5), (45.5, -299.4), (25, -299.4)])
    goma = gira([(57.55, -275.2), (61.45, -275.2), (61.45, -299), (57.55, -299)]) + gira([(45.55, -283), (51.45, -283), (51.45, -299), (45.55, -299)])
    tornillo_ = tornillo(14, 0, 0, -279.5, 34, -F - 67.5) + barra(20, -275, -266.55, n=64) + barra(13.5, -279.8, -274.8, n=64) + hexagono(22, -297, -289, 0, 0)      # con su arandela gruesa
    giro = lambda m: m.rotate((cu.GIRO, 0, 0))
    return {"polea_exterior": (giro(acero), set()), "goma_polea": (giro(goma), set()), "tornillo_ciguenal": (giro(tornillo_), set())}


def piezas():
    p, t = {"correa": (correa(), set())}, []
    for f in (tensor, rodillo, bomba_agua, bomba_aceite, filtro):
        d, k = f()
        p.update(d)
        t += k
    p.update(polea_exterior())
    ruedas = [q.recorrido(q.tensa())[0][1][:2] + (TENSOR[2],), GUIA]              # sellos rojos de los dos rodamientos (fotos)
    p["sellos_rodillo"] = (une([barra(14 + 0.66 * (r - 18), PLANO - 8.95, PLANO - 8.03, y, z, 96) - barra(14 + 0.34 * (r - 18), PLANO - 12, PLANO, y, z, 96) for y, z, r in ruedas]), set())
    p["tornillos_frente"] = (une(t), set())
    for n, (m, _) in p.items():
        assert m.status() == mf.Error.NoError and m.volume() > 0, n
    return p


def choques(p, otras=None, tope=2.0):
    """[(pieza, pieza, mm3, caja)] de las que se meten una en otra; con `otras`, solo contra ellas."""
    n, r = list(p), []
    pares = [(a, c, p[a][0], otras[c]) for a in n for c in otras] if otras else [(a, c, p[a][0], p[c][0]) for i, a in enumerate(n) for c in n[i + 1:]]
    for a, c, u, v in pares:
        x = u ^ v
        if x.volume() > tope:
            r.append((a, c, round(x.volume(), 1), [round(k, 1) for k in x.bounding_box()]))
    return r


ALUMINIO, FUNDIDO = ("acero", "#b4b2ad", 0.4), ("mate", "#a3a29e", 0.5)
MATERIAL = {"sellos_rodillo": ("goma", "#a8321f", 0.5), "sonda_aceite": ("acero", "#a5946a", 0.4), "correa": ("goma", "#1b1a19", 0.7), "rueda_tensor": ("acero", "#9b9993", 0.3), "excentrica": ("acero", "#6d6a65", 0.35), "rueda_guia": ("acero", "#9b9993", 0.3), "vastago_tensor": ("acero", "#d0cfca", 0.2),
            "rodete_bomba": ("acero", "#8b8983", 0.35), "junta_bomba_agua": ("mate", "#3f4a45", 0.7), "tapa_bomba_agua": ALUMINIO, "tapa_bomba_aceite": ALUMINIO, "rotor_interior": ("acero", "#7a7670", 0.35),
            "rotor_exterior": ("acero", "#6a6761", 0.35), "reten_delantero": ("goma", "#2a1d17", 0.6), "tirante_filtro": ("acero", "#4a4540", 0.5), "disco_sensor": ("acero", "#a9a69f", 0.35),
            "filtro_aceite": ("mate", "#25282d", 0.35), "polea_exterior": ("acero", "#3a3835", 0.45), "tapon_alivio": ("acero", "#a08a52", 0.4), "valvula_alivio": ("acero", "#b9b7b0", 0.25), "goma_polea": ("goma", "#151413", 0.75), "tornillo_ciguenal": ("acero", "#77746e", 0.35), "tornillos_frente": ("acero", "#8d8a83", 0.35)}
for _n in ("brazo_tensor", "tensor_hidraulico", "soporte_guia", "bomba_agua", "caja_bomba_aceite", "soporte_filtro"):
    MATERIAL.update({_n: ALUMINIO, _n + "*": FUNDIDO})


def main(carpeta="salida/frente_6g72", muestras=64):
    carpeta = Path(carpeta)
    carpeta.mkdir(parents=True, exist_ok=True)
    p = piezas()
    for n, (m, _) in p.items():
        k = m.to_mesh()
        print(n, m.num_tri(), "triángulos", round(m.volume() / 1000, 1), "cm3", len(m.decompose()), flush=True)
        b.guardar_stl(carpeta / f"{n}.stl", k.vert_properties[:, :3], k.tri_verts)
    for c in choques(p):
        print("CHOQUE", *c, flush=True)
    b.VISTAS.update(frente_=(-1.0, -0.45, 0.25))
    if int(muestras):
        b.renderizar(b.escena(p, propio=MATERIAL), carpeta, int(muestras), ["frente_"])


if __name__ == "__main__":
    main(*sys.argv[1:])
