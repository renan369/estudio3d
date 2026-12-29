"""Copia el proyecto de 3D Builds del motor y le pone un juego de piezas nuevas: python potente_3d.py proyecto mejoras.json carpeta_nueva carpeta_stl_tablero
Lo nuevo entra con el nombre de lo que sustituye o fundido por colores: el 3D Builds no admite más de 512 archivos."""
import base64
import json
import re
import shutil
import sys
from pathlib import Path

import manifold3d as mf
import numpy as np
import trimesh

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
# el tablero crece por detrás para el escape
b = trimesh.load(Path(sys.argv[4]) / "tablero_banco.stl")
stl("tablero_banco", trimesh.util.concatenate([b, malla("banco_escape")]))
asm = (nuevo / "main.asm.txt").read_text()
for n in quita:
    asm = re.sub(rf'^  use {n} = .*\n|^  joint une_{n} = .*\n', "", asm, flags=re.M)
usa, une = "", "  // Piezas nuevas: turbos, intercambiador, escape y enfriador de aceite; los rotores giran con el cigüeñal, mucho más despacio que de verdad\n"
marcos = ""
for n, (titulo, L) in JUNTA.items():
    stl(n, malla(*L))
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
