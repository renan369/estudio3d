"""Copia el proyecto de 3D Builds del motor y le pone un juego de piezas nuevas: python potente_3d.py proyecto mejoras.json carpeta_nueva carpeta_stl_tablero
Lo nuevo entra con el nombre de lo que sustituye o fundido por colores: el 3D Builds no admite más de 512 archivos."""
import base64
import json
import math
import re
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import manifold3d as mf
import numpy as np
import trimesh
from electrico_6g72 import TABLA, barra, caja, cil, manguera, torneado, une

viejo, mejoras, nuevo = Path(sys.argv[1]), json.load(open(sys.argv[2])), Path(sys.argv[3])
JUEGO = "turbo turbo2 bajos escape inyectores2 bomba bielas juntas volante radiador enfriador".split()
P = {p.get("n"): p for p in mejoras["piezas"] if p["m"] in JUEGO}


def malla(*nombres):
    b = lambda s, t: np.frombuffer(base64.b64decode(s), t)
    L = []
    for n in nombres:
        p = P[n]
        v = b(p["v"], np.uint16).reshape(-1, 3) * np.array(p["paso"]) + p["min"]
        m = trimesh.Trimesh(v, b(p["f"], np.uint16 if p["bits"] == 16 else np.uint32).reshape(-1, 3))
        k = mf.Manifold(mf.Mesh(np.asarray(m.vertices, np.float32), np.asarray(m.faces, np.uint32)))
        L.append(k if k.status() == mf.Error.NoError else m)
    if all(isinstance(k, mf.Manifold) for k in L):
        k = mf.Manifold.batch_boolean(L, mf.OpType.Add).to_mesh()
        return trimesh.Trimesh(k.vert_properties[:, :3], k.tri_verts)
    print("sin fundir:", nombres)
    return trimesh.util.concatenate([k if isinstance(k, trimesh.Trimesh) else trimesh.Trimesh(k.to_mesh().vert_properties[:, :3], k.to_mesh().tri_verts) for k in L])


CAMBIA = dict(piston=["piston_bajo"], biela=["biela_forjada"], casquillos_biela=["tornillos_biela_arp"], volante=["volante_ligero"], junta=["junta_metalica"], aros_junta=["aros_metalicos"], tornillos=["esparragos_arp", "tornillos_tapas"],
              radiador=["radiador_aluminio"], panal_radiador=["panal_aluminio"], filtro_aceite=["filtro_bajado"], inyectores=["inyectores_mil"], enchufes_inyector=["enchufes_inyectores_mil"], bomba_gasolina=["bomba_grande", "colador_bomba"],
              mazo=["mazo_turbo"], cable_positivo=["cable_positivo_turbo"], cable_negativo=["cable_negativo_turbo"], tubos_direccion=["tubos_direccion_turbo"])
JUNTA = dict(turbinas=("Carcasas de turbina, soportes y salidas", ["turbo_delantero", "turbo_trasero"]), aluminio_turbo=("Compresores TD04-15G, intercambiador, tubos y placa de aceite", ["compresores_15g", "intercambiador", "tubos_aire", "placa_enfriador"]),
             rotor_delantero=("Rotor del turbo delantero", ["rotor_15g_delantero"]), rotor_trasero=("Rotor del turbo trasero", ["rotor_15g_trasero"]),
             escape_nuevo=("Bajadas y escape libre de acero inoxidable", ["collares_turbo", "bajadas_turbo", "abrazaderas_turbo", "escape_libre", "flexible_escape", "colas_escape", "sondas_turbo"]), centros=("Centros de los turbos, tornillos y aletas", ["centros_turbo", "tornillos_turbo", "aletas_intercambiador"]),
             gomas_turbo=("Gomas, válvula de descarga y enfriador de aceite", ["gomas_filtro_turbo", "retorno_turbo", "valvula_descarga", "tanques_aceite", "panal_aceite", "cunas_escape"]), empalmes=("Empalmes de silicona y racores", ["empalmes_silicona", "racores_turbo", "racores_aceite"]),
             filtros_turbo=("Filtros de aire de los turbos", ["filtros_turbo"]), aceite_turbo=("Tubos de aceite y actuadores", ["aceite_turbo", "mangueras_aceite", "actuadores_turbo"]))
usadas = {n for L in CAMBIA.values() for n in L} | {n for _, L in JUNTA.values() for n in L} | {"banco_escape"}
fuera = {"compresores_turbo", "rotor_turbo_delantero", "rotor_turbo_trasero"}
assert set(P) - usadas == fuera, set(P) ^ usadas ^ fuera
quita = {x for k in JUEGO for x in mejoras["quita"][k]} - set(CAMBIA) - fuera

shutil.copytree(viejo, nuevo)      # la carpeta no debe existir
for f in ("design.mesh.txt", "preview.mesh.txt"):
    (nuevo / f).unlink()
stl = lambda n, m: (nuevo / f"{n}.stl.txt").write_text(base64.b64encode(m.export(file_type="stl")).decode())
for n in quita:
    (nuevo / f"{n}.part.txt").unlink()
    (nuevo / f"{n}.stl.txt").unlink()
for n, L in CAMBIA.items():
    stl(n, malla(*L))
    t = (nuevo / f"{n}.part.txt").read_text()
    t = re.sub(r'part ".*?" \{', lambda _: f'part "{P[L[0]]["t"]}" {{', t, count=1)
    t = re.sub(r'color ".*?"', f'color "{P[L[0]]["color"]}"', t, count=1)
    if n == "volante":
        t = re.sub(r'material ".*?" \(density: .*?\)', 'material "Aluminum 6061" (density: 2700 kg/m3)', t, count=1)
    (nuevo / f"{n}.part.txt").write_text(t)


def resguardos(calientes, positivo, bajo_x=235):
    """Lo que pidió la revisión de seguridad y no tapa el motor: pantallas de calor, tanque amarrado, fusible principal y patas atornilladas. Medidas estimadas, sin calcular."""
    # bandeja de acero sobre separadores, bajo todo el escape
    huella = mf.CrossSection.batch_boolean([m.project() for m in calientes], mf.OpType.Add).offset(35, mf.JoinType.Round)
    huella ^= mf.CrossSection.square((1500, 900)).translate((bajo_x, -450))
    huella -= mf.CrossSection.square((104, 134)).translate((480, -177)) + mf.CrossSection.square((700, 320)).translate((bajo_x, -626)) + mf.CrossSection.square((38, 148)).translate((966, -74)) + mf.CrossSection.square((38, 148)).translate((1166, -74))      # las cunas del escape, pata trasera y pantalla del tanque
    apoyos = [(bajo_x + 25, 275), (430, 300), (bajo_x + 70, -240), (440, -225), (640, -200), (640, 250), (840, 40), (840, -40), (940, 60), (940, -60), (1240, 125), (1240, -125), (1330, 100), (1330, -100)]
    bandeja = mf.Manifold.extrude(huella, 1.5).translate((0, 0, TABLA + 14)) + une([cil(8, 14.2, n=32).translate((x, y, TABLA)) for x, y in apoyos])
    # entre el tanque y el escape: chapa con doblez arriba y pie abajo
    tanque = caja(368, 672, -311, -309.5, TABLA, -112, .3) + caja(368, 672, -324, -309.5, -113.5, -112, .3) + caja(368, 672, -324, -309.5, TABLA, TABLA + 2, .3)
    # entre la turbina de atrás y la batería
    bateria = caja(36, 200, -387.5, -386, TABLA, -122, .3) - caja(84, 110, -390, -380, -170, -110, .3) - positivo      # con un rebaje para la abrazadera
    # funda metálica del cable donde pasa junto a la bajada delantera
    c = [(262, -412, -109), (262, -363, -110), (242, -349, -200), (222, -330, -290), (124, -290, -303), (124, 0, -303), (110, 170, -303), (96, 236, -270), (92, 238, -170), (56, 230, -120)]      # el camino de servicios() en electrico_6g72.py
    funda = (manguera(c, 11, 32, 8) - manguera(c, 9.5, 32, 8) - positivo) ^ caja(0, 200, 20, 300, TABLA, -128, .3)
    # cincho de acero del tanque, con sus pies
    cincho = caja(452, 474, -513, -327, TABLA, -167, .3) - caja(440, 486, -510.2, -329.8, TABLA - 5, -169.8, .3) + caja(452, 474, -535, -510.2, TABLA, TABLA + 3, .3) - positivo
    pies = une([caja(x - 40, x + 40, y0, y1, TABLA, TABLA + 6, 4) for x, y0, y1 in ((-102, 160, 240), (34, 160, 240), (56, -217, -153), (192, -210, -153))])
    sitios = [(x + i, y + j) for x, y in ((-352, 159), (532, -112)) for i in (-34, 34) for j in (-34, 34)] + [(x + i, y) for x, y in ((-102, 200), (34, 200), (56, -182), (192, -182)) for i in (-28, 28) if (x, i) not in ((34, -28), (56, -28))] + [(11, 230), (56, -207)]
    pernos = une([cil(4, 44, n=24).translate((x, y, TABLA - 30)) + mf.Manifold.cylinder(6, 7.5, 7.5, 6).translate((x, y, TABLA + 6)) + cil(12, 2, n=32).translate((x, y, TABLA - 20)) + mf.Manifold.cylinder(8, 7.5, 7.5, 6).translate((x, y, TABLA - 28)) for x, y in sitios])
    fusible = caja(200, 238, -352, -300, -299.5, -272, 5) - positivo
    # aro de acero alrededor del volante y el embrague, abierto por detrás para poder verlo
    aro = barra(156, 209, 283, 0, 0, 128) - barra(152, 200, 290, 0, 0, 128) + une([caja(190.2, 283, -9, 9, 152, 158, .3).rotate((g, 0, 0)) for g in (28, 68, -28, -68)])
    aro -= mf.Manifold.hull_points([(x, q * math.cos(math.radians(a)), q * math.sin(math.radians(a))) for x in (180, 300) for q in (60, 260) for a in (-46, -10)]) + caja(180, 300, -165, -140, 16, 80, .3)      # huecos del motor de arranque y de la pata trasera
    # rejilla del ventilador, del lado del motor
    hilo = lambda q, k=1.6: torneado([(q - k, -k), (q + k, -k), (q + k, k), (q - k, k)], 96).rotate((90, 0, 0)).translate((50, 397, -60))
    rejilla = une([hilo(q) for q in range(20, 171, 15)] + [caja(-1.6, 1.6, -1.6, 1.6, 20, 172, .3).rotate((0, a, 0)).translate((50, 397, -60)) for a in range(0, 360, 45)])
    rejilla -= caja(74, 127, 385, 410, -118, -62, 4) + caja(61, 83, 385, 410, -3, 31, 4)      # por aquí rozan un tubo y la línea de aceite
    # botón de parada en la esquina de delante, con su cable a la caja de relés
    parada = caja(-432, -372, -560, -500, TABLA, TABLA + 70, 5)
    seta = cil(9, 14, n=32).translate((-402, -530, TABLA + 70)) + cil(21, 12, n=48).translate((-402, -530, TABLA + 82))
    cable = manguera([(-374, -545, TABLA + 8), (-330, -548, TABLA + 5), (-200, -548, TABLA + 5), (-138, -545, TABLA + 8)], 3, 12, 8)
    return dict(aro=aro + rejilla, parada=parada + cable, seta=seta, pantallas=bandeja + tanque + bateria + funda + cincho, pies=pies - pernos, pernos=pernos, fusible=fusible)


solido = lambda m: mf.Manifold(mf.Mesh(np.asarray(m.vertices, np.float32), np.asarray(m.faces, np.uint32)))
suelto = lambda k: trimesh.Trimesh(k.to_mesh().vert_properties[:, :3], k.to_mesh().tri_verts)
lee = lambda n: trimesh.load(trimesh.util.wrap_as_stream(base64.b64decode((nuevo / f"{n}.stl.txt").read_text())), file_type="stl", force="mesh")
R = resguardos([solido(malla(n)) for n in ("bajadas_turbo", "escape_libre", "flexible_escape", "colas_escape")], solido(lee("cable_positivo")) + solido(lee("mazo")))
patas = lee("postes_banco")
P2 = {"pantallas": R["pantallas"], "pies": R["pies"] - une([solido(q) for q in patas.split(only_watertight=False) if q.is_volume])}
stl("postes_banco", trimesh.util.concatenate([suelto(une([solido(q) for q in patas.split(only_watertight=False)]) - R["pernos"]), suelto(P2["pies"])]))
stl("tornillos_banco", trimesh.util.concatenate([lee("tornillos_banco"), suelto(R["pernos"])]))
(nuevo / "deposito.part.txt").write_text(re.sub(r'material ".*?" \(density: .*?\)', 'material "Mild steel" (density: 7850 kg/m3)', (nuevo / "deposito.part.txt").read_text(), count=1))
# el tablero crece por detrás para el escape
b = trimesh.load(Path(sys.argv[4]) / "tablero_banco.stl")
stl("tablero_banco", suelto(solido(trimesh.util.concatenate([b, malla("banco_escape")])) - R["pernos"]))
asm = (nuevo / "main.asm.txt").read_text()
for n in quita:
    asm = re.sub(rf'^  use {n} = .*\n|^  joint une_{n} = .*\n', "", asm, flags=re.M)
usa, une = "", "  // Piezas nuevas: turbos, intercambiador, escape y enfriador de aceite; los rotores giran con el cigüeñal, mucho más despacio que de verdad\n"
marcos = ""
for n, (titulo, L) in JUNTA.items():
    m = malla(*L)
    if n in ("aluminio_turbo", "gomas_turbo"):
        m = trimesh.util.concatenate([m, suelto(R["pantallas"] + R["aro"] if n == "aluminio_turbo" else R["fusible"] + R["parada"])])
    stl(n, m)
    p = P[L[0]]
    gira = "eje" in p
    mat = '"Aluminum A356" (density: 2680 kg/m3)' if n in ("aluminio_turbo",) else '"Rubber" (density: 1200 kg/m3)' if n in ("gomas_turbo", "empalmes", "filtros_turbo") else '"Alloy steel" (density: 7850 kg/m3)'
    base = [*p["eje"]] if gira else [0, 0, 0]
    marco = f"  frame eje = place(origin: [{base[0]} mm, {base[1]} mm, {base[2]} mm], z: [1, 0, 0], x: [0, 1, 0])\n" if gira else "  frame base = place(origin: [0, 0, 0], z: [0, 0, 1], x: [1, 0, 0])\n"
    (nuevo / f"{n}.part.txt").write_text(f'partdown 3\npart "{titulo}" {{\n  material {mat}\n  color "{p["color"]}"\n  bought\n  // Malla en mm de turbo_6g72.py, mejoras_6g72.py y sl_6g72.py, en los ejes del motor; medidas estimadas\n  body = import("{n}.stl")\n{marco}}}\n')
    usa += f'  use {n} = part("{n}.part")\n'
    if gira:
        marcos += f"  frame ej_{n} = place(origin: [{base[0]} mm, {base[1]} mm, {base[2]} mm], z: [1, 0, 0], x: [0, 1, 0])\n"
        une += f"  joint gira_{n} = revolute(bloque.ej_{n}, {n}.eje, same_way: true, follows: marcha, ratio: 6)\n"
    else:
        une += f"  joint une_{n} = fixed(bloque.base, {n}.base, same_way: true)\n"
i = asm.rindex("  use ")
i = asm.index("\n", i) + 1
asm = asm[:i] + usa + asm[i:]
i = asm.rindex("}")
asm = asm[:i] + une + asm[i:]
titulo = "Motor 6G72 con piezas nuevas"
asm = re.sub(r'assembly ".*?"', f'assembly "{titulo}"', asm, count=1)
(nuevo / "main.asm.txt").write_text(asm)
t = (nuevo / "bloque.part.txt").read_text()
i = t.rindex("}")
(nuevo / "bloque.part.txt").write_text(t[:i] + marcos + t[i:])
D = json.loads((nuevo / "design.json").read_text())
D["title"] = titulo
D.pop("createdOnFiles", None)
(nuevo / "design.json").write_text(json.dumps(D, ensure_ascii=False))
(nuevo / "change.json").write_text(json.dumps(dict(title="Motor con piezas nuevas", reason=""), ensure_ascii=False))
T = json.loads((nuevo / "try_it.tab.txt").read_text())
limpia = lambda x: {k: limpia(v) for k, v in x.items() if k not in quita} if isinstance(x, dict) else [limpia(v) for v in x if not isinstance(v, str) or v not in quita] if isinstance(x, list) else x
T = limpia(T)
T["design"]["flexible"] += ["rotor_delantero", "rotor_trasero"]
(nuevo / "try_it.tab.txt").write_text(json.dumps(T, ensure_ascii=False, indent=1))
resto = json.dumps(T, ensure_ascii=False) + asm
print(len(list(nuevo.iterdir())), "archivos; se van", len(quita), "y siguen nombradas:", [n for n in quita if re.search(rf"\b{n}\b", resto)])

stl("deposito", trimesh.util.concatenate([lee("deposito"), suelto(R["seta"])]))
# choques de lo añadido con todo lo que está quieto
for f in sorted(nuevo.glob("*.stl.txt")):
    n = f.name[:-8]
    if f.read_text()[:7] == "indexed":      # las cinco más pesadas van comprimidas: se mide su STL de origen
        hay = [Path(sys.argv[4]) / f"{n}.stl", Path(sys.argv[4]).with_name("stla") / f"{n}.stl", Path(sys.argv[4]).with_name("stl3") / f"{n}.stl"]
        g = next((trimesh.load(h) for h in hay if h.exists()), None)
        if g is None:
            print("   sin revisar", n)
            continue
    else:
        g = lee(n)
    g.merge_vertices()
    k = solido(g)
    if k.status() != mf.Error.NoError:
        print("   sin revisar", n)
    for a, m in R.items():
        if k.status() == mf.Error.NoError and (n, a) not in (("aluminio_turbo", "pantallas"), ("aluminio_turbo", "aro"), ("gomas_turbo", "fusible"), ("gomas_turbo", "parada"), ("deposito", "seta"), ("postes_banco", "pies"), ("tornillos_banco", "pernos")):
            c = k ^ m
            if c.volume() > 8 and a + n not in ("piestornillos_banco", "pernospostes_banco"):
                print("   choca", a, n, round(c.volume()), [[round(v) for v in q.bounding_box()] for q in c.decompose()[:4]])
