"""Parte trasera del 6G72: tapa del retén del cigüeñal y volante de la caja manual F5M33, con sus tornillos.

Uso: python cola_6g72.py [carpeta] [muestras]
Ejes, los del motor: x hacia la caja de cambios; aquí x = 0 es la cara trasera del bloque.
De las fotos: contorno, orejas y retén de la tapa; 110 dientes, pista de fricción, apoyos, agujeros y rebajes del volante.
Escala: los 5 tornillos de la tapa y los 8 del cigüeñal. Estimado: todos los espesores (en x) y el módulo de la corona, 2,54.
"""
import math
import sys
from pathlib import Path

import manifold3d as mf
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import motor_6g72_fundido as b
from motor_6g72_fundido import F, FALDON, RETEN, cil, hacia_x, perno, rosca
from tren_6g72 import barra, une

DIENTES, MODULO = 110, 2.54
APOYO, HOMBRO = 19.0, 40.0                 # x del plano del cigüeñal donde sienta el volante y de la pista de fricción
ROSCADOS, GUIAS = [16 + 60 * i for i in range(6)], (105, -15, -135)      # apoyos del plato de presión, en grados
polar = lambda r, a: (r * math.cos(math.radians(a)), r * math.sin(math.radians(a)))


def placa(perfil, x1, x2):
    """Extruye a lo largo de x un perfil dibujado en (y, z)."""
    return mf.Manifold.extrude(perfil, x2 - x1).transform(np.array([[0, 0, 1, x1], [1, 0, 0, 0], [0, 1, 0, 0]], float))


def tapa_reten():
    """Tapa de aluminio, retén de goma y sus 5 tornillos M6."""
    d = lambda y, z, r: mf.CrossSection.circle(r, 64).translate((y, z))
    casco, z0 = mf.CrossSection.batch_hull, FALDON
    alas = une_2([casco([d(s * 82, z0 + 2.5, 2.5), d(s * 30, z0 + 2.5, 2.5), d(s * 68, 18, 5.5), d(s * 40, 40, 4)]) for s in (-1, 1)])
    alma = une_2([alas, d(0, 0, 60)] + [casco([d(y, z, 6), d(y * 0.78, z * 0.78, 9)]) for y, z in RETEN])
    m = placa(alma, 0.03, 6) + barra(60.3, 0.03, 14, n=180) + une([barra(5.6, 0.03, 10, y, z) for y, z in RETEN])
    m += une([mf.Manifold.cube((13.97, 60, 5)).translate((0.03, min(s * 25, s * 85), z0)) for s in (-1, 1)])        # pestaña donde sella el cárter
    m += une([barra(6, 0.03, 13, s * 71, z0 + 9) for s in (-1, 1)])
    m -= barra(52, -1, 3, n=144) + barra(55.5, 2.9, 20, n=180) + une([barra(3.3, -1, 20, y, z) for y, z in RETEN])
    m -= hacia_x(cil(55.5, 1.2, 56.7, 180), 1).translate((12.85, 0, 0)) + mf.Manifold.cube((40, 300, 80)).translate((-10, -150, z0 - 80)) ^ (mf.Manifold.cube((40, 300, 80)).translate((-10, -150, z0 - 80)) - barra(60.3, -20, 40, n=180))
    m -= une([rosca(6, 1, 10).rotate((180, 0, 0)).translate((8, s * 71, z0)) for s in (-1, 1)])            # dos tornillos del cárter
    # 91 x 111 x 9, MD101915 (size.name)
    goma = barra(55.45, 3, 12, n=180) - barra(45.55, 0, 20, n=180) - (barra(53.4, 10, 20, n=180) - barra(48, 0, 30, n=180))
    goma += une([mf.Manifold.cube((2, 0.9, 3)).translate((9.9, k, 51)).rotate((a, 0, 0)) for a in range(0, 360, 30) for k in (-2, 1.1)])   # topes del molde
    tornillos = une([barra(4.6, 10.05, 14, y, z, 6) + barra(4.9, 10.05, 11.2, y, z) + barra(2.6, 0, 10.1, y, z) +
                     hacia_x(perno(6, 1.0, 12, 0, -10), 1).translate((0, y, z)) for y, z in RETEN])
    return {"tapa_reten": m, "reten_trasero": goma, "tornillos_reten": tornillos}


def une_2(v):
    return mf.CrossSection.batch_boolean(v, mf.OpType.Add)


def corona():
    """Perfil dentado, con dientes de evolvente aproximados por trapecios."""
    rp, puntos = DIENTES * MODULO / 2, []
    for i in range(DIENTES):
        for r, ancho in ((rp - 1.25 * MODULO, -1.35), (rp, -0.78), (rp + MODULO, -0.36), (rp + MODULO, 0.36), (rp, 0.78), (rp - 1.25 * MODULO, 1.35)):
            puntos.append(polar(r, math.degrees(i * 2 * math.pi / DIENTES + ancho * MODULO / r)))
    return mf.CrossSection([puntos])


def volante():
    """Volante macizo de fundición; la corona y las caras mecanizadas van aparte para que se vean pulidas."""
    perfil = [(23.3, APOYO + 3), (23.3, APOYO + 0.03), (60, APOYO + 0.03), (78, 25), (100, 17), (134, 17), (134, 33), (116, 33), (116, HOMBRO - 0.4), (76, HOMBRO - 0.4),
              (73, 31), (54, 29), (7.3, 29), (7.3, APOYO + 3)]
    m = hacia_x(mf.CrossSection([perfil if mf.CrossSection([perfil]).area() > 0 else perfil[::-1]]).revolve(240), 1)
    apoyos = []
    for a in (*ROSCADOS, *GUIAS):              # apoyos trapeciales, más anchos por dentro
        q = mf.CrossSection.batch_hull([mf.CrossSection.circle(2.5, 24).translate(p) for p in ((115, -15), (115, 15), (131, 13), (134.5, 9), (134.5, -9), (131, -13))]).rotate(a)
        apoyos += [placa(q, 30, HOMBRO + 3)]
    m += une(apoyos)
    m -= une([barra(4.9, 0, 60, *polar(37.5, 16 + 45 * i)) for i in range(8)] + [barra(3.2, 0, 60, *polar(69, 33 + 60 * i)) for i in range(6)])
    m -= barra(4.3, 0, APOYO + 6.5, *polar(37.5, -6))                       # aloja el pasador del cigüeñal
    m -= une([hacia_x(rosca(8, 1.25, 18), 1).translate((HOMBRO + 3, *polar(123.5, a))) for a in ROSCADOS])
    m -= une([hacia_x(cil(4.5, 9, 7), 1).translate((25, *polar(127, a))) for a in (0, -30)])                       # taladros de equilibrado
    m = max(m.decompose(), key=lambda k: k.volume())
    pulido = barra(115.8, HOMBRO - 0.5, HOMBRO, n=240) - barra(76, 0, 60, n=240) + (barra(54, 28.9, 29.2, n=180) - barra(7.3, 0, 60) - une([barra(4.9, 0, 60, *polar(37.5, 16 + 45 * i)) for i in range(8)]))
    pulido += une([k.trim_by_plane((1, 0, 0), HOMBRO + 2.9) for k in apoyos]).translate((0.1, 0, 0)) - une([barra(4.2, 0, 60, *polar(123.5, a)) for a in (*ROSCADOS, *GUIAS)])
    pulido -= m
    aro = placa(corona(), 17, 27) - barra(134.02, 0, 60, n=240)
    guias = une([hacia_x(cil(4, 12) + cil(4, 1, 3.2).translate((0, 0, 12)), 1).translate((HOMBRO - 5, *polar(123.5, a))) for a in GUIAS])
    m -= guias
    x = 29.25
    tornillos = une([barra(8, x, x + 7, y, z, 6) + barra(9.5, x, x + 1.5, y, z) + barra(4.4, APOYO, x + 0.1, y, z) + hacia_x(perno(10, 1.25, 16, 0, -10), 1).translate((APOYO, y, z))
                     for y, z in (polar(37.5, 16 + 45 * i) for i in range(8))])
    return {"volante": m, "volante_pulido": pulido, "corona": aro, "guias_volante": guias, "tornillos_volante": tornillos}


def piezas():
    p = {n: m.translate((F, 0, 0)) for n, m in {**tapa_reten(), **volante()}.items()}
    n = list(p)
    for i, a in enumerate(n):
        assert p[a].status() == mf.Error.NoError and p[a].volume() > 0, a
        for c in n[i + 1:]:
            v = (p[a] ^ p[c]).volume()
            assert v < 5, f"{a} se mete en {c}: {v:.0f} mm3"
    assert len(p["tapa_reten"].decompose()) == 1 and len(p["corona"].decompose()) == 1, "pieza en varios trozos"
    return {k: (m, set()) for k, m in p.items()}


ACERO = ("acero", "#c4c2bc", 0.25)
MATERIAL = {"tapa_reten": ("mate", "#a9a9a6", 0.5), "reten_trasero": ("goma", "#2a1d17", 0.6), "tornillos_reten": ("acero", "#6d6257", 0.42), "volante": ("mate", "#55534f", 0.6),
            "volante_pulido": ACERO, "corona": ("acero", "#8a8781", 0.4), "guias_volante": ACERO, "tornillos_volante": ("acero", "#3a3632", 0.45)}


def main(carpeta="salida/cola_6g72", muestras=64):
    carpeta = Path(carpeta)
    carpeta.mkdir(parents=True, exist_ok=True)
    p = piezas()
    for n, (m, _) in p.items():
        k = m.to_mesh()
        print(n, m.num_tri(), "triángulos", round(m.volume() / 1000, 1), "cm3", flush=True)
        b.guardar_stl(carpeta / f"{n}.stl", k.vert_properties[:, :3], k.tri_verts)
    b.VISTAS.update(volante=(1.0, 0.15, 0.12), tapa=(1.0, -0.25, 0.3))
    if int(muestras):
        b.renderizar(b.escena(p, propio=MATERIAL), carpeta, int(muestras), ["volante"])
        b.renderizar(b.escena({k: v for k, v in p.items() if "reten" in k}, propio=MATERIAL), carpeta, int(muestras), ["tapa"])


if __name__ == "__main__":
    main(*sys.argv[1:])
