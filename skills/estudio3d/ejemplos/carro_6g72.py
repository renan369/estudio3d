"""Monta el 6G72 en el chasis del 3000GT: carro.json, lo que la página carga al elegir «En el carro».

Uso: python carro_6g72.py EJEMPLOS_DEL_CHASIS motor.json salida [cache]
EJEMPLOS_DEL_CHASIS: esta misma carpeta en la rama claude/admiring-gauss-943f46, que tiene chasis, carrocería, subchasis, suspensión y cables (git worktree).
Las mallas de allí tardan un par de minutos y se guardan en `cache`. Aquí se pasan a los ejes del motor y se aligeran: una sola cara por chapa,
un solo lado cuando el otro es su espejo, y solo los triángulos que hacen falta para no separarse más de TOL del original."""
import json
import pickle
import subprocess
import sys
from multiprocessing import Pool
from pathlib import Path

import bpy  # noqa: F401  antes que mathutils
import fast_simplification as fs
import numpy as np
import trimesh
from mathutils.bvhtree import BVHTree

from exterior_6g72 import manguera
from realce_6g72 import guarda, lee, parte, realza

GIRO = lambda v: np.c_[v[:, 1] + 100, -460 - v[:, 0], v[:, 2] - 275]     # del coche al motor; al revés, `m` de cables_3000gt.py
MEDIO = 100.                # el centro del coche, en x del motor
TOL = dict(chapa=.35, fondo=.8, resto=.6, cable=.7)      # mm
TECHO = {.35: 7000, .8: 5000, .6: 2000, .7: 5000}                              # triángulos por pieza, aunque no llegue a TOL: solo les pasa a las roscas y a los arneses largos

SACA = '''
import sys, pickle; sys.path[:0] = [sys.argv[1], sys.argv[1] + "/../scripts"]
import numpy as np
from pathlib import Path
que, sal = sys.argv[2], Path(sys.argv[3]); R = {}
if que == "chapa":
    import chasis_3000gt as c, carroceria_3000gt as b
    b.todo(); R = c.PIEZAS
elif que == "sub":
    import subchasis_3000gt as b
    R = b.todo()
elif que == "sus":
    import suspension_3000gt as s
    s.delante(); s.detras()
    for n, (mat, conj, ms) in s.PIEZAS.items():
        v, f, k = [], [], 0
        for V, F in ms:
            for q in map(np.asarray, F):
                f.append((q if q.shape[1] == 3 else np.r_[q[:, :3], q[:, [0, 2, 3]]]) + k)
            v.append(np.asarray(V, float)); k += len(V)
        R[n] = np.concatenate(v), np.concatenate(f), mat, conj
elif que == "cables":
    import cables_3000gt as c
    _, _, t, x = c.comprueba(sal)
    for (a, k), (v, f) in c.mallas(t, x).items():
        f = [np.asarray(q) for q in f]
        R[a, k] = np.asarray(v, float), np.array([(q[0], q[i], q[i + 1]) for q in f for i in range(1, len(q) - 1)])
    R["tono"] = c.TONO
else:
    sys.exit(que)
(sal / (que + ".pkl")).write_bytes(pickle.dumps({k: v if k == "tono" else (np.asarray(v[0], float), np.asarray(v[1]), *v[2:]) for k, v in R.items()}))
'''


def fuentes(ejemplos, cache, motor):
    cache.mkdir(parents=True, exist_ok=True)
    saca = lambda q: None if (cache / f"{q}.pkl").exists() else subprocess.Popen([sys.executable, "-c", SACA, str(ejemplos), q, str(cache)], cwd=ejemplos)
    for tanda in (("chapa", "sub", "sus"), ("cables",)):
        if tanda[0] == "cables" and not (cache / "cables.pkl").exists():     # los cables se apoyan en el chasis y en el motor de verdad
            (cache / "chasis.pkl").write_bytes((cache / "chapa.pkl").read_bytes())
            sys.path.append(str(ejemplos))
            (cache / "motor.pkl").write_bytes(pickle.dumps({p["n"]: (*lee(p), None) for p in motor["piezas"] if p.get("n") and p["tipo"] == "fija"}))
        for h in [h for h in map(saca, tanda) if h]:
            assert h.wait() == 0
    return {q: pickle.loads((cache / f"{q}.pkl").read_bytes()) for q in ("chapa", "sub", "sus", "cables")}


def aligera(x):
    """(vértices, triángulos) con los menos triángulos que no se separan más de `tol` mm de la malla dada."""
    v, f, tol = x
    m = trimesh.Trimesh(v, f)
    m.merge_vertices()
    techo = TECHO[tol]
    muestra = np.r_[trimesh.sample.sample_surface(m, 900, seed=1)[0], m.vertices[np.random.default_rng(0).permutation(len(m.vertices))[:900]]].tolist()
    n = max(24, len(m.faces) // 250)
    while n < .9 * len(m.faces) and n < techo:        # de menos a más, hasta que la forma encaje
        a, b = fs.simplify(m.vertices.astype(np.float32), m.faces.astype(np.int32), target_count=n, agg=6)
        if len(b):
            t = BVHTree.FromPolygons(a.tolist(), b.tolist())
            d = [t.find_nearest(s)[3] for s in muestra]
            if np.quantile(d, .985) <= tol and max(d) <= 8 * tol:
                return a.astype(float), b.astype(int)
        n = int(n * 1.45)
    if len(m.faces) <= techo:
        return m.vertices.view(np.ndarray), m.faces.view(np.ndarray)
    a, b = fs.simplify(m.vertices.astype(np.float32), m.faces.astype(np.int32), target_count=techo, agg=6)
    return a.astype(float), b.astype(int)


def grupos(F):
    """[(clave, título, color, vidrio, [(v, f)], [(v, f) que además van reflejadas])], en ejes del coche."""
    G = {}

    def pon(clave, titulo, color, tol, v, f, espejo=False, vidrio=None):
        G.setdefault(clave, [titulo, color, vidrio, tol, [], []])[4 + espejo].append((v, f))

    def lados(P):
        """Nombre, pieza y si vale para los dos lados: si la izquierda es la derecha reflejada, sobra."""
        from scipy.spatial import cKDTree
        for n, p in P.items():
            otra = n.replace(" izq.", " der.") if " izq." in n else n.replace(" der.", " izq.") if " der." in n else None
            igual = False
            if otra in P:
                a, b = P[n][0] * (1, -1, 1), P[otra][0]
                # roscas y muelles no son reflejo exacto; de las roscas no se nota, del muelle sí
                igual = cKDTree(b).query(a[::max(1, len(a) // 2000)])[0].max() < 1.3 or "ornillería" in n
            if igual and " izq." in n:
                continue
            yield n, p, igual

    fuera = ("Puerta exterior", "Puerta, dobladillo", "Puerta, borde", "Capó exterior", "Capó, dobladillo", "Portón exterior", "Portón, dobladillo", "Portón, faldilla", "Aleta", "Techo", "Panel de cola", "Estribo exterior",
             "Pilar trasero", "Extensión inferior", "Pilar delantero superior exterior", "Larguero del techo exterior")
    for n, (v, f, g), e in lados(F["chapa"]):
        if g == "soldadura":       # 1077 puntos de 6 mm: están en el 3D Builds del chasis y aquí pesarían más que las puertas
            continue
        if g != "sellador":
            f = f[(f < len(v) // 2).all(1)]            # la otra cara de la chapa está a 1 o 2 mm: no se distingue
        if n.startswith(fuera):
            pon("carroceria", "Carrocería", "#8e1620", "chapa", v, f, e, "piel")
        elif g == "sellador":
            pon("sellador", "Sellador del chasis", "#c9ccd0", "fondo", v, f, e, "chapa")
        else:
            zona = "frente" if v[:, 0].mean() < 60 else "piso" if v[:, 2].max() < 460 else "fondo"
            pon("chasis_" + zona, dict(frente="Chasis: largueros, torres y salpicadero", piso="Chasis: piso y travesaños", fondo="Chasis: pilares, puertas y maletero")[zona], "#aeb6bf", "chapa" if zona == "frente" else "fondo", v, f, e, "chapa")
    for n, (v, f, g), e in lados(F["sub"]):
        eje = "delantero" if v[:, 0].mean() < 1000 else "trasero"
        c = "goma" if g == "goma" else "tornillos" if g in ("acero", "tornillo") else "chapa"
        pon(f"sub_{eje}_{c}", f"{dict(goma='Bujes de goma', tornillos='Tornillos', chapa='Soporte')[c]} del subchasis {eje}", dict(goma="#1d1e20", tornillos="#b9b4a5", chapa="#26282c")[c], "resto", v, f, e)
    TINTE = dict(negro=("Soporte", "#24262a"), hierro=("Soporte fundido", "#77746f"), acero=("Tornillos y ejes", "#a9aaab"), zinc=("Tornillos cincados", "#c0bbab"), aluminio=("Eje de aluminio", "#c9cbce"), cromo=("Eje cromado", "#d9dadc"),
                 champan=("Eje champán", "#cdbf9f"), bicromatado=("Tornillos dorados", "#c5b57f"), negro_anodizado=("Tubo anodizado", "#2f3237"), muelle=("Muelle", "#101012"), goma=("Goma", "#1a1b1d"), uretano=("Goma tope", "#d8b446"),
                 disco=("Rueda del disco de freno", "#a9aaad"), pinza=("Soporte y pinza de freno", "#9a8f73"), ferodo=("Goma de las pastillas", "#4a4440"), plastico=("Goma de los sensores ABS", "#202124"))
    for n, (v, f, mat, conj), e in lados(F["sus"]):
        t, c = TINTE[mat]
        pon("sus_" + mat, f"{t} de la suspensión y los frenos", c, "resto", v, f, e)
    tono = F["cables"].pop("tono")
    for (a, k), (v, f) in F["cables"].items():
        if k == "funda":
            pon("cableado_" + a, f"Cable de fábrica: {a.lower()}", tono[a], "cable", v, f)
        elif k in ("enchufe", "traba", "metal", "goma"):
            pon("cableado_" + k, "Conector del cableado de fábrica", dict(enchufe="#d8d5cb", traba="#2a2c30", metal="#c9c8c4", goma="#1a1b1d")[k], "cable", v, f)
    return G


# ---------- lo que en el banco estaba sobre la mesa, en su sitio del coche ----------
RADIADOR = np.array([50., -5., 130.])            # sobre el travesaño delantero, centrado en el coche, detrás de la barra y bajo el capó
CAJA = np.array([-14., 330., -46.])              # filtro y medidor de aire: el sitio es el de la lámina 44 del manual y la altura, la que deja el capó
MUEVE = {**dict.fromkeys("radiador panal_radiador marco_ventilador ventilador".split(), (*RADIADOR, 0)), **dict.fromkeys("caja_filtro filtro_aire medidor_aire".split(), (*CAJA, 0)),
         **dict.fromkeys("computadora rotulo_ecu conector_ecu_c conector_computadora trabas_ecu".split(), (167, -352, 361, 0)),
         **dict.fromkeys("caja_reles fusibles".split(), (664, 811, 585, 0)), **dict.fromkeys("bateria bornes_bateria".split(), (0, 0, 0, 90))}
ESCONDE = """tablero_banco postes_banco tornillos_banco deposito bomba_gasolina filtro_gasolina soporte_filtro_gasolina tuberias_gasolina lineas_gasolina retorno_gasolina abrazaderas_gasolina patas_filtro tablero bombin llave
toma_vacio mazo cable_positivo cable_negativo manguera_aire abrazaderas_aire deposito_reserva manguera_reserva manguera_alta manguera_baja anticongelante banco_escape cunas_escape tubos_escape sondas_lambda juntas_tubos_escape""".split()


def matriz(x, y, z, giro, centro=(175., -472., -216.), va=(482., -215., 340.)):
    if not giro:
        return trimesh.transformations.translation_matrix((x, y, z))
    return trimesh.transformations.translation_matrix(va) @ trimesh.transformations.rotation_matrix(np.radians(giro), (0, 0, 1)) @ trimesh.transformations.translation_matrix(-np.array(centro))


def mangueras(viejas):
    """Las del agua, estiradas hasta el radiador en su sitio, y la del aire, del medidor a la mariposa."""
    o = {}
    for n in ("manguera_alta", "manguera_baja"):
        v, f = lee(viejas[n])
        y0, y1 = 120., 440.                      # hasta y0 no se mueven: van al motor; desde y1 van con el radiador
        t = np.clip((v[:, 1] - y0) / (y1 - y0), 0, 1)[:, None]
        o[n] = v + RADIADOR * t * t * (3 - 2 * t), f, viejas[n]["color"], viejas[n]["t"] + ", en el carro"
    from pagina_6g72 import malla
    m = manguera([(330, 80, 361), (317, 72, 362), (310, 46, 367), (312, -30, 390), (312, -130, 401), (306, -205, 402), (282, -249, 401), (252, -250, 400)], 36)
    o["manguera_aire"] = *malla(m, 4000), viejas["manguera_aire"]["color"], "Manguera de aire, en el carro"
    return o


def main(ejemplos, motor, salida, cache=None):
    D = json.load(open(motor))
    viejas = {p["n"]: p for p in D["piezas"] if p.get("n")}
    cache = Path(cache or Path(salida) / "cache_carro")
    G = grupos(fuentes(Path(ejemplos).resolve(), cache.resolve(), D))
    tareas = [(v, f, TOL[g[3]]) for g in G.values() for lista in g[4:] for v, f in lista]
    with Pool(4) as p:
        hechas = p.map(aligera, tareas, chunksize=1)
    piezas, i, antes = [], 0, 0

    def pon(n, titulo, color, v, f, canto=33, **mas):
        v, f = parte(v, f, canto)
        p = dict(tipo="fija", n=n, t=titulo, capa="dentro", color=color, carro=1, min=v.min(0).round(4).tolist(), paso=(np.ptp(v, 0) / 65535).tolist(), **mas)
        guarda(p, v, f)
        piezas.append(p)

    for clave, (titulo, color, vidrio, clase, *listas) in G.items():
        for espejo, lista in enumerate(listas):
            if not lista:
                continue
            m = [hechas[i + k] for k in range(len(lista))]
            i, antes = i + len(lista), antes + sum(len(f) for _, f in lista) * (1 + espejo)
            salto = np.cumsum([0] + [len(v) for v, _ in m])
            pon(clave + "_par" * espejo, titulo, color, GIRO(np.concatenate([v for v, _ in m])), np.concatenate([f + s for (_, f), s in zip(m, salto)]), canto=dict(resto=50, cable=70).get(clase, 38), **({"espejo": MEDIO} if espejo else {}), **({"vidrio": vidrio} if vidrio else {}))
    for n, (v, f, color, titulo) in mangueras(viejas).items():
        pon(n + "_carro", titulo, color, v, f)
    # sombra de unas piezas sobre otras; las que se reflejan reciben la de su lado
    realza(piezas, np.eye(4), solo=len(piezas))
    datos = dict(mueve={n: matriz(*q).T.ravel().round(4).tolist() for n, q in MUEVE.items()}, esconde=ESCONDE, piezas=piezas)
    texto = lambda x: json.dumps(x, separators=(",", ":"), ensure_ascii=False)
    Path(salida, "carro.json").write_text(texto(datos))
    quedan = sum(len(lee(p)[1]) * (1 + ("espejo" in p)) for p in piezas)
    print(len(piezas), "piezas;", antes, "->", quedan, "triángulos a la vista;", round(Path(salida, "carro.json").stat().st_size / 1e6, 2), "MB")
    for p in sorted(piezas, key=lambda p: -len(p["f"])):
        print(p["n"], len(lee(p)[1]))


if __name__ == "__main__":
    main(*sys.argv[1:])
