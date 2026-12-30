"""Exporta el 6G72 aligerado para la página que lo gira con el dedo (pagina_6g72.html).

Uso: python pagina_6g72.py carpeta_stl salida     (carpeta_stl: los STL de apoyo_6g72/lig3, ligb, trs y los de cola_6g72)
Escribe salida/motor.json: mallas con vértices cuantizados y las tablas de alzada y balancín, una fila por grado de cigüeñal.
Necesita también fast-simplification y trimesh.
"""
import base64
import json
import math
import sys
from pathlib import Path

import fast_simplification as fs
import manifold3d as mf
import numpy as np
import trimesh

sys.path.insert(0, str(Path(__file__).resolve().parent))
import culata_6g72 as c
import tren_6g72 as t
from culata_6g72 import ANGULO, CILINDROS, LEVA_Y, MUELLE, TAQUE, VALVULA_X, asiento, balancin, eje, radio_base

ORIGEN = 40.0                              # giro con el que están hechos los STL del tren
HIERRO, ALUMINIO, ACERO, NEGRO, OSCURO, LATON = "#5d5049", "#b4b4b0", "#d2d0ca", "#3a3633", "#75695e", "#b59a4c"


def malla(m, meta):
    """(vértices, caras) de un sólido o de una malla, reducida a `meta` triángulos y con los vértices partidos en los cantos vivos."""
    if isinstance(m, mf.Manifold):
        k = m.as_original().simplify(0.03).to_mesh()      # respeta la forma; el resto solo si aún sobran triángulos
        m = trimesh.Trimesh(k.vert_properties[:, :3], k.tri_verts)
    m.merge_vertices()
    if len(m.faces) > meta:
        m = trimesh.Trimesh(*fs.simplify(m.vertices.astype(np.float32), m.faces.astype(np.int32), target_count=meta, agg=7))
    m = trimesh.graph.smooth_shade(m, angle=math.radians(38), facet_minarea=None)
    return np.asarray(m.vertices), np.asarray(m.faces)


def main(stl, salida):
    stl, salida, piezas = Path(stl), Path(salida), []

    def pon(tipo, capa, color, m, meta, **mas):
        v, f = malla(m, meta)
        a, e = v.min(0), np.ptp(v, 0) / 65535
        ancho = np.uint16 if len(v) < 65536 else np.uint32
        b64 = lambda x: base64.b64encode(x.tobytes()).decode()
        piezas.append(dict(tipo=tipo, capa=capa, color=color, min=a.round(4).tolist(), paso=e.tolist(), bits=ancho().itemsize * 8,
                           v=b64(np.round((v - a) / e).astype(np.uint16)), f=b64(f.astype(ancho)), **mas))
        print(tipo, capa, len(f), flush=True)

    lee = lambda *n: trimesh.util.concatenate([trimesh.load(stl / f"{k}.stl") for k in n])
    # fijas del bloque, y las de la culata +1, que se repiten giradas media vuelta en la otra
    pon("fija", "carcasa", HIERRO, lee("bloque"), 45000)
    pon("fija", "carcasa", HIERRO, lee("bancada", "soporte_sensor"), 9000)
    pon("fija", "carcasa", ALUMINIO, lee("tapa_reten"), 4000)
    pon("fija", "carcasa", LATON, lee("tapones_agua", "tapones_galeria"), 3000)
    pon("culata", "carcasa", ALUMINIO, lee("culata"), 42000)
    pon("culata", "carcasa", LATON, lee("guias_y_tapones"), 2500)
    pon("culata", "carcasa", NEGRO, lee("tornillos", "esparragos", "junta"), 14000)
    for l, n in ((1, ""), (-1, "_2")):
        pon("tapas", "carcasa", "#8f877e", lee(f"tapas_de_leva{n}"), 6000, l=l)
    # lo que gira con el cigüeñal
    pon("giro", "tren", ACERO, lee("ciguenal"), 20000)
    pon("giro", "tren", "#4b4642", lee("ciguenal_bruto"), 18000)
    pon("giro", "volante", "#5c5a56", lee("volante"), 11000)
    pon("giro", "volante", ACERO, lee("volante_pulido", "guias_volante"), 6000)
    pon("giro", "volante", "#96938c", lee("corona"), 3600)
    pon("giro", "volante", NEGRO, lee("tornillos_volante"), 3000)
    b, p = t.biela(0.9), t.piston()
    pon("biela", "tren", OSCURO, b["bielas"][0], 7000)
    pon("biela", "tren", NEGRO, b["tornillos_biela"][0], 900)
    pon("piston", "tren", "#c6c6c2", p["pistones"][0], 7000)
    pon("piston", "tren", "#5a5753", p["segmentos"][0], 1500)
    pon("piston", "tren", ACERO, p["bulones"][0], 500)
    # distribución: una pieza de cada clase, con la válvula cerrada, y la página las repite
    tabla = {l: [(c.alzada(l, g), balancin(l, c.alzada(l, g), radio_base(l))[1]) for g in range(720)] for l in (-1, 1)}
    d, x1 = {s: c.distribucion(s, 0) for s in (-1, 1)}, CILINDROS[0]       # a 0 grados el cilindro 1 tiene las cuatro cerradas
    assert c.cilindro(x1, -1) == 1 and all(tabla[l][0] == (0.0, tabla[l][0][1]) for l in tabla)
    suelto = lambda n, l: [k.translate((-x1, 0, 0)) for k in d[-1][n][0].decompose()
                           if abs(sum(k.bounding_box()[::3]) / 2 - x1 - VALVULA_X) < 1 and (k.bounding_box()[1] + k.bounding_box()[4]) * l > 0]
    for l in (-1, 1):
        a, e = asiento(0, 1, l), eje(l)
        pon("valvula", "distribucion", "#b0aaa1", t.une(suelto("valvulas", l)), 2200, v_l=l)
        altos = sorted(suelto("platillos", l), key=lambda k: np.dot(k.bounding_box()[3:], (0, *e[1:])))
        pon("valvula", "distribucion", NEGRO, altos[-1], 900, v_l=l)
        base = a + e * (MUELLE + 1.7)
        muelle = t.une(suelto("muelles", l)).translate(tuple(-base)).rotate((math.degrees(ANGULO) * l, 0, 0))
        z0, z1 = muelle.bounding_box()[2], muelle.bounding_box()[5]
        assert abs(z0) < 2.5 and 36 < z1 < 41, f"el muelle no queda de pie: {z0:.1f} a {z1:.1f}"
        pon("muelle", "distribucion", "#47433f", muelle, 4500, v_l=l, base=base.tolist(), eje=math.degrees(ANGULO) * l)
        pivote = (0, -l * TAQUE[0], 3 - TAQUE[1])
        pon("balancin", "distribucion", "#8b7d6e", t.une(suelto("balancines", l)).translate(pivote), 2400, v_l=l, pivote=[-q for q in pivote])
        pon("taque", "distribucion", ACERO, t.une(suelto("taques", l)), 900, v_l=l)
    for s in (-1, 1):
        for l in (-1, 1):
            una = t.une([k for k in d[s]["arboles"][0].decompose() if k.bounding_box()[1] * l > 0]).translate((0, -l * LEVA_Y, -c.ALTO))
            pon("arbol", "distribucion", ACERO, una, 40000, l=-s, eje=[0, l * LEVA_Y, c.ALTO])
    banco = {}
    for l in (-1, 1):
        m = np.array(c.matriz(l), float)
        cil = m.copy()
        m[:, 3] += m[:, 2] * (c.CULATA + c.JUNTA)
        banco[l] = dict(cilindro=cil.tolist(), culata=m.tolist(), n=[[x, c.cilindro(x, -l)] for x in CILINDROS])
    # comprobación: la tabla y el tren dicen lo mismo que el modelo en las posiciones de prueba
    assert all(max(v[0] for v in tabla[l]) > 8.85 and tabla[l][0][0] == 0 for l in tabla)
    datos = dict(origen=ORIGEN, manivela=t.MANIVELA, biela=t.BIELA, centro=t.CENTRO, desfase=t.DESFASE, valvula_x=VALVULA_X, muelle=37.9,
                 cilindros=t.CILINDRO, banco=banco, ejes={l: eje(l).tolist() for l in (-1, 1)},
                 tabla={l: np.round(tabla[l], 5).tolist() for l in tabla}, piezas=piezas)
    salida.mkdir(parents=True, exist_ok=True)
    (salida / "motor.json").write_text(json.dumps(datos, separators=(",", ":")))
    print("motor.json", round((salida / "motor.json").stat().st_size / 1e6, 2), "MB")


if __name__ == "__main__":
    main(*sys.argv[1:])
