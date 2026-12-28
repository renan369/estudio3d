"""Poleas dentadas de la distribución del 6G72 DOHC: las cuatro de los árboles y la del cigüeñal, con su chaveta y sus tornillos.

Uso: python poleas_6g72.py [carpeta] [muestras]
Ejes, los del motor (ver tren_6g72.py). Las piezas siguen a cu.GIRO, como el cigüeñal y los árboles.
Dato: correa de 257 dientes, paso 8 y 32 de ancho (Gates T195). 48 y 24 dientes: con las posiciones de la lámina 11E-60 dan ese largo.
Medido en el corte 11E-6 y en las láminas 11E-55 y 11E-60: plano, llanta, alma, cubo, radios, chaveta, marcas y sitio de los rodillos.
Estimado: perfil del diente (HTD 8M), ventanas de la polea de escape izquierda y roscas a la vista. Falta su lengüeta para el sensor de árbol.
"""
import math
import sys
from pathlib import Path

import manifold3d as mf
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import motor_6g72_fundido as b
import culata_6g72 as cu
from culata_6g72 import LEVA_Y, PASADOR, PUNTA, perno
from motor_6g72_fundido import F, cil, hacia_x
from tren_6g72 import barra, en_chaveta, une

PASO, LARGO, ANCHO = 8.0, 257 * 8.0, 32.0
LEVAS, CIGUENAL = 48, 24                   # dientes
PLANO = -233.0                             # punta de los árboles; la correa va centrada aquí
HUNDIDO, LOMO = 0.686, 1.93                # de la línea de paso a la cresta de la polea y al lomo de la correa
MARCA = -40.0                              # diente marcado del cigüeñal, en grados desde la vertical hacia +y (11E-60)
# rodillos y bomba de agua: (y, z, radio), de la lámina 11E-60; la polea de la bomba, de 70 mm según el usuario (AUTODOC), en la lámina da 73; su centro baja 2,2 para que las marcas sigan en su diente
BOMBA, GUIA, TENSOR = (-11.9, 186.3, 35.0), (-145.6, 129.2, 33.2), (-14.2, 83.6, 29.4)
EJE_TENSOR = (27.0, 98.0)                  # tornillo del brazo: el agujero del bloque medido en las fotos (la lámina da 31, 105)


def radio(dientes):
    return dientes * PASO / 2 / math.pi


def arboles():
    """[(l, lado, y, z)] en el orden en que los recorre la correa."""
    r = []
    for l, lado in ((1, 1), (1, -1), (-1, -1), (-1, 1)):
        m = np.array(cu.matriz(l), float)
        m[:, 3] += m[:, 2] * (cu.CULATA + cu.JUNTA)
        x, y, z = m @ (-l * PUNTA[-l], lado * LEVA_Y, cu.ALTO, 1)
        assert abs(x - PLANO) < 0.01, f"el árbol {l},{lado} acaba en x={x:.2f}"
        r.append((l, lado, y, z))
    return r


def recorrido(giro_tensor=0.0):
    """Ruedas (y, z, radio de paso, sentido), tangentes y largo de la correa; ángulos en el plano yz, de +y a +z."""
    c, s = math.cos(giro_tensor), math.sin(giro_tensor)
    dy, dz = TENSOR[0] - EJE_TENSOR[0], TENSOR[1] - EJE_TENSOR[1]
    tensor = (EJE_TENSOR[0] + c * dy - s * dz, EJE_TENSOR[1] + s * dy + c * dz, TENSOR[2])
    a = [(y, z, radio(LEVAS), 1) for _, _, y, z in arboles()]
    lisa = lambda r: (r[0], r[1], r[2] + LOMO, -1)
    ruedas = [(0.0, 0.0, radio(CIGUENAL), 1), lisa(tensor), a[0], a[1], lisa(BOMBA), a[2], a[3], lisa(GUIA)]
    n, sale, recta = len(ruedas), [], []
    for i in range(n):
        (y0, z0, r0, s0), (y1, z1, r1, s1) = ruedas[i], ruedas[(i + 1) % n]
        d, k = math.hypot(y1 - y0, z1 - z0), r0 * s0 - r1 * s1
        sale.append(math.atan2(z1 - z0, y1 - y0) - math.acos(k / d))       # normal de la recta: apunta fuera del lazo
        recta.append(math.sqrt(d * d - k * k))
    arco = [(sale[i] - sale[i - 1]) * ruedas[i][3] % (2 * math.pi) for i in range(n)]
    return ruedas, sale, arco, recta, sum(recta) + sum(q * r[2] for q, r in zip(arco, ruedas))


def tensa():
    """Giro del brazo del tensor que deja la correa en su largo real."""
    a, c = -0.35, 0.35
    f = lambda g: recorrido(g)[4] - LARGO
    assert f(a) * f(c) < 0, f"el tensor no alcanza: {f(a):.1f} a {f(c):.1f} mm"
    for _ in range(50):
        m = (a + c) / 2
        a, c = (m, c) if f(a) * f(m) > 0 else (a, m)
    return a


def hueco_en():
    """Ángulo (rad) de un hueco de cada polea dentada con el cigüeñal en 0: los cinco encajan en la misma correa."""
    ruedas, sale, arco, recta, _ = recorrido(tensa())
    # s: distancia por la línea de paso desde que la correa sale del cigüeñal
    ref = math.radians(90 - MARCA) + math.pi / CIGUENAL                    # la marca está en un diente
    s, r = 0.0, {0: ref}
    fuera = (ref - sale[0]) * ruedas[0][2]
    for i in range(1, len(ruedas)):
        s += recta[i - 1]
        if ruedas[i][3] > 0:
            r[i] = sale[i - 1] + (fuera - s) / ruedas[i][2]
        s += arco[i] * ruedas[i][2]
    return {"ciguenal": r[0], **{(l, lado): r[i] for (l, lado, _, _), i in zip(arboles(), (2, 3, 5, 6))}}


def dentado(dientes, hueco):
    """Perfil yz de la polea, con un hueco en el ángulo `hueco`."""
    ext = radio(dientes) - HUNDIDO
    c = mf.CrossSection.circle(2.62, 28).translate((ext - 0.86, 0)) + mf.CrossSection([[(ext - 0.86, -2.62), (ext - 0.3, -2.62), (ext + 0.3, -3.2), (ext + 0.3, 3.2), (ext - 0.3, 2.62), (ext - 0.86, 2.62)]])
    giro = math.degrees(hueco)
    return mf.CrossSection.circle(ext, 288) - mf.CrossSection.batch_boolean([c.rotate(giro + 360 / dientes * i) for i in range(dientes)], mf.OpType.Add)


def extruye(seccion, x1, x2):
    """Sección yz entre x1 y x2."""
    return mf.Manifold.extrude(seccion, x2 - x1).transform(np.array([[0, 0, 1, x1], [1, 0, 0, 0], [0, 1, 0, 0]], float))


def ventana(r0, r1, a0, a1, canto):
    """Hueco entre radios, en grados hacia los dos lados del ángulo 0: a0 dentro y a1 fuera."""
    t = np.linspace(-1, 1, 15)
    p = [(r1 * math.cos(math.radians(a1 * k)), r1 * math.sin(math.radians(a1 * k))) for k in t] + [(r0 * math.cos(math.radians(a0 * k)), r0 * math.sin(math.radians(a0 * k))) for k in t[::-1]]
    return mf.CrossSection([p]).offset(-canto, mf.JoinType.Round).offset(canto, mf.JoinType.Round, quality=32)


def polea_leva(hueco, pasador, sensor):
    """Polea en el eje x, con la punta del árbol en x = 0 y el motor hacia +x; `pasador` en grados del plano yz."""
    aro = lambda r, x1, x2: barra(r, x1, x2, n=192)
    m = extruye(dentado(LEVAS, hueco), -17.6, 17.6) - aro(54.6, -30, 30)
    m += aro(55, -5.6, -1.1) + aro(20, -5.6, 3.4)
    if sensor:                                # escape izquierdo desde 1993: alma llena con cuatro ventanas en arco y cuatro taladros
        huecos = [ventana(40, 48, 25, 25, 3.8).rotate(90 * i + 45) for i in range(4)] + [mf.CrossSection.circle(2.5, 24).translate((30, 0)).rotate(90 * i) for i in range(4)]
    else:
        huecos = [ventana(26.5, 51.5, 17, 26, 6).rotate(36 + 72 * i) for i in range(5)]
    m -= extruye(mf.CrossSection.batch_boolean(huecos, mf.OpType.Add).rotate(pasador), -20, 20)
    a = math.radians(pasador)
    m -= barra(15.02, 0, 10) + barra(6.5, -20, 10) + barra(2.05, -20, 10, 11.5 * math.cos(a), 11.5 * math.sin(a), 24)
    # marca: punto en la llanta, a 50 grados del pasador (11E-60)
    k = round((a + math.radians(-50) - hueco) / (2 * math.pi / LEVAS) - 0.5) + 0.5
    q = hueco + k * 2 * math.pi / LEVAS
    return m - hacia_x(cil(1.1, 1, 0.2, 20), 1).translate((-17.6, 57 * math.cos(q), 57 * math.sin(q))), math.degrees(q)


def tornillo_leva():
    hexa = mf.Manifold.extrude(mf.CrossSection.circle(17 / math.sqrt(3), 6), 8.8)
    return hacia_x(cil(12.5, 2.2) + (hexa ^ cil(9.8, 8.8, 9.0)).translate((0, 0, 2.2)) + cil(5.9, 6).translate((0, 0, -5.9)), -1).translate((-5.62, 0, 0)) + hacia_x(perno(12, 1.25, 24, 0, -19), -1)


def polea_ciguenal(hueco):
    """Polea ya en el eje del cigüeñal, para el giro 0."""
    x0 = -F - 26
    m = extruye(dentado(CIGUENAL, hueco), x0 - 34.7, x0 - 0.05) + barra(26, x0 - 43, x0 - 0.05, n=144)
    a = math.radians(90 - MARCA)
    return m - barra(16.02, x0 - 60, x0 + 5, n=144) - hacia_x(cil(1.6, 1.2, 0.3, 20), 1).translate((x0 - 43, 21.5 * math.cos(a), 21.5 * math.sin(a)))


def piezas():
    g, hueco = cu.GIRO, hueco_en()
    chaveta = en_chaveta((cil(10.58, 4.96, n=96).translate((0, 0, -2.48)).rotate((90, 0, 0))).trim_by_plane((0, 0, -1), 0.8))
    ranura = en_chaveta(mf.Manifold.cube((60, 5.04, 8), True).translate((0, 0, -4 + 1.0)))
    p = {"polea_ciguenal": polea_ciguenal(hueco["ciguenal"]).rotate((g, 0, 0)) - ranura, "chaveta": chaveta}
    ruedas, tornillos = [], []
    for l, lado, y, z in arboles():
        pasador = 90 - l * (PASADOR[-l, lado] + 30)                        # de los ejes de la culata a los del motor
        m, marca = polea_leva(hueco[l, lado], pasador, (l, lado) == (-1, 1))
        assert abs(marca - pasador + 50) < 0.05, f"polea {l},{lado}: la marca queda a {marca - pasador:.2f} grados del pasador, y las cuatro son iguales"
        ruedas.append(m.rotate((g / 2, 0, 0)).translate((PLANO, y, z)))
        tornillos.append(tornillo_leva().rotate((g / 2, 0, 0)).translate((PLANO, y, z)))
    p.update(poleas_leva=une(ruedas), tornillos_polea=une(tornillos))
    n = list(p)
    for i, a in enumerate(n):
        assert p[a].status() == mf.Error.NoError and p[a].volume() > 0, a
        for c in n[i + 1:]:
            v = (p[a] ^ p[c]).volume()
            assert v < 1, f"{a} se mete en {c}: {v:.1f} mm3"
    assert len(p["polea_ciguenal"].decompose()) == 1 and len(p["poleas_leva"].decompose()) == 4, "polea en varios trozos"
    return {k: (m, set()) for k, m in p.items()}


MATERIAL = {"poleas_leva": ("acero", "#8f8d88", 0.4), "polea_ciguenal": ("acero", "#77746e", 0.38), "chaveta": ("acero", "#c4c2bc", 0.25), "tornillos_polea": ("acero", "#b5b2aa", 0.35)}


def main(carpeta="salida/poleas_6g72", muestras=64):
    carpeta = Path(carpeta)
    carpeta.mkdir(parents=True, exist_ok=True)
    g = tensa()
    print(f"correa: {recorrido()[4]:.1f} mm con los rodillos donde los dibuja el manual, real {LARGO:.0f}; el tensor gira {math.degrees(g):.2f} grados", flush=True)
    p = piezas()
    for n, (m, _) in p.items():
        k = m.to_mesh()
        print(n, m.num_tri(), "triángulos", round(m.volume() / 1000, 1), "cm3", flush=True)
        b.guardar_stl(carpeta / f"{n}.stl", k.vert_properties[:, :3], k.tri_verts)
    b.VISTAS.update(poleas=(-1.0, -0.35, 0.25))
    if int(muestras):
        b.renderizar(b.escena(p, propio=MATERIAL), carpeta, int(muestras), ["poleas"])


if __name__ == "__main__":
    main(*sys.argv[1:])
