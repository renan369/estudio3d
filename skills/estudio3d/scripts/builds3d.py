"""Puente con 3D Builds de Claude: trae sus diseños a la escena y prepara piezas propias para abrirlas allí.

Trabaja sobre la carpeta `project/` del diseño; Claude la baja y la sube con sus herramientas de artefactos. A 3D Builds van
piezas quietas: allí no se ven animaciones, agua, humo ni materiales de render; para eso, `video`.
"""
import base64
import json
import re
import tempfile
import unicodedata
from datetime import datetime, timezone
from pathlib import Path

import bpy
import build123d as cad
import estudio3d as e
import numpy as np
from mathutils import Matrix, Vector

NUMERO = r"[-+]?\d*\.?\d+(?:[eE][-+]?\d+)?"
TIPOS = (("rubber|nbr|epdm|goma|silicone", "goma"), ("glass|vidrio", "vidrio"), ("ceramic|alumina|porcelain", "ceramica"),
         ("wood|plywood|oak|pine|madera", "madera"),
         ("steel|alumin|iron|brass|bronze|copper|titan|chrom|zinc|nickel|acero|hierro|babbitt", "metal"))


def _vector(texto, campo, nombre):
    m = re.search(campo + r":\s*\[([^\]]*)\]", texto)
    partes = m[1].split(",") if m else []
    if len(partes) != 3 or any(not re.fullmatch(rf"\s*{NUMERO}(\s*mm)?\s*", p) for p in partes):
        raise ValueError(f"{nombre}: solo se entienden marcos con números en mm; exportarlo a STEP o STL desde Share > Export")
    return Vector([float(re.match(rf"\s*({NUMERO})", p)[1]) for p in partes])


def _marcos(texto, nombre):
    marcos = {}
    for n, cuerpo in re.findall(r"^\s*frame\s+(\w+)\s*=\s*place\((.*)\)\s*$", texto, re.M):
        z, x = _vector(cuerpo, "z", nombre).normalized(), _vector(cuerpo, "x", nombre)
        x = (x - z * x.dot(z)).normalized()
        m = Matrix((x, z.cross(x), z)).transposed().to_4x4()
        m.translation = _vector(cuerpo, "origin", nombre) / 1000
        marcos[n] = m
    return marcos


def _stl(datos):
    """Bytes de un STL binario a partir del texto que guarda 3D Builds: base64, o su formato compacto «indexed-stl», donde
    cada esquina es una nueva (0 y la diferencia con la anterior) o la referencia a una de las cuatro últimas."""
    m = re.match(rb"indexed-stl (\d+)( mm| from \w+)?\r?\n", datos)
    if not m:
        return base64.b64decode(datos)
    if m[2] and m[2] != b" mm":
        raise ValueError(f"STL en otra unidad ({m[2].decode().strip()}): exportarlo desde Share > Export")
    b = np.frombuffer(base64.b64decode(datos[m.end():]), np.uint8)
    # números de 7 en 7 bits; el octavo dice si sigue
    fin = np.flatnonzero(b < 128)
    inicio = np.r_[0, fin[:-1] + 1]
    lugar = np.arange(len(b)) - np.repeat(inicio, fin - inicio + 1)
    n = np.add.reduceat((b & 127).astype(np.int64) << (7 * lugar), inicio)
    signo = ((n >> 1) ^ -(n & 1)).tolist()
    n, i, vertices, orden, antes = n.tolist(), 0, [], [], (0, 0, 0)
    for _ in range(3 * int(m[1])):
        f = n[i] - 1
        i += 1
        if f < 0:
            antes = tuple((antes[k] + signo[i + k] + 2 ** 31) % 2 ** 32 - 2 ** 31 for k in range(3))
            i += 3
            orden.append(len(vertices))
            vertices.append(antes)
        else:
            salto = f // 4
            orden.append(orden[-1 - f % 4] + ((salto >> 1) ^ -(salto & 1)))
            antes = vertices[orden[-1]]
    if i != len(n):
        raise ValueError("STL compacto dañado")
    return _binario(np.array(vertices, np.int32).view(np.float32)[np.array(orden)].reshape(-1, 3, 3))


def _binario(esquinas):
    """STL binario de triángulos (n, 3, 3) en mm."""
    normales = np.cross(esquinas[:, 1] - esquinas[:, 0], esquinas[:, 2] - esquinas[:, 0])
    normales /= np.maximum(np.linalg.norm(normales, axis=1, keepdims=True), 1e-12)
    datos = np.zeros(len(esquinas), np.dtype([("n", "<f4", 3), ("v", "<f4", (3, 3)), ("x", "<u2")]))
    datos["n"], datos["v"] = normales, esquinas
    return b"\0" * 80 + np.uint32(len(esquinas)).tobytes() + datos.tobytes()


def _parte(carpeta, archivo):
    """(malla de Blender en metros, material, marcos) de un .part que solo importa un STL o un STEP."""
    ruta = carpeta / f"{archivo}.txt"
    if not ruta.exists():
        raise ValueError(f"Falta {ruta}")
    texto = re.sub(r"^\s*//.*$", "", ruta.read_text(encoding="utf-8"), flags=re.M)
    cuerpo = re.findall(r'^\s*\w+\s*=\s*import\("([\w.]+)"\)\s*$', texto, re.M)
    otras = [x for x in re.findall(r"^\s*(\w+)", texto, re.M)
             if x in ("sketch", "extrude", "cut", "hole", "revolve", "fillet", "chamfer", "add", "param", "pattern", "mirror")]
    if len(cuerpo) != 1 or otras:
        raise ValueError(f"{archivo} está dibujado en 3D Builds, no importado: bajarlo de Share > Export como STEP o STL "
                         "y abrirlo con estudio3d.importar")
    origen = carpeta / f"{cuerpo[0]}.txt"
    if not origen.exists():
        raise ValueError(f"Falta {origen} (si está partido en trozos «.1.txt», bajar el STL desde Share > Export)")
    with tempfile.TemporaryDirectory() as tmp:
        if cuerpo[0].endswith(".step"):
            suelto = Path(tmp) / "x.step"
            suelto.write_bytes(origen.read_bytes())
            o = e.pieza("x", cad.import_step(str(suelto)))
        else:
            suelto = Path(tmp) / "x.stl"
            suelto.write_bytes(_stl(origen.read_bytes()))
            bpy.ops.wm.stl_import(filepath=str(suelto), global_scale=0.001)
            o = bpy.context.object
            bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
            e._listo("x", None, (0, 0, 0), (0, 0, 0))
    malla = o.data
    bpy.data.objects.remove(o)
    hecho = (re.search(r'^\s*material\s+"([^"]*)"', texto, re.M) or [0, ""])[1].lower()
    tono = (re.search(r'^\s*color\s+"(#[0-9a-fA-F]{6})"', texto, re.M) or [0, None])[1]
    tipo = next((t for patron, t in TIPOS if re.search(patron, hecho)), "plastico")
    malla.materials.clear()
    malla.materials.append(e.material(tipo, tono, **({"Roughness": 0.35} if tipo == "metal" else {})))
    return malla, _marcos(texto, archivo)


def traer(carpeta, solo=None):
    """{nombre: objeto} de un diseño de 3D Builds bajado a `carpeta` (la que tiene main.asm.txt), montado, en metros y con sus
    colores: listo para `despiece`, `rotar`, `corte`, `rayos_x`... `solo`: nombres que interesan; así no hay que bajar el
    resto. shortcut: lee piezas importadas (STL o STEP) y uniones `fixed`; lo demás avisa y pide exportarlo."""
    carpeta = Path(carpeta).resolve()
    asm = carpeta / "main.asm.txt"
    if not asm.exists():
        malla, _ = _parte(carpeta, "main.part")
        o = bpy.data.objects.new("main", malla)
        bpy.context.collection.objects.link(o)
        return {"main": o}
    texto = re.sub(r"^\s*//.*$", "", asm.read_text(encoding="utf-8"), flags=re.M)
    usos = dict(re.findall(r'^\s*use\s+(\w+)\s*=\s*part\("([\w.]+)"\)\s*$', texto, re.M))
    todos, uniones = re.findall(r"^\s*use\s+(\w+)", texto, re.M), re.findall(r"^\s*joint\s+(.*)$", texto, re.M)
    raros = set(todos) - set(usos)
    if raros:
        raise ValueError(f"No se entiende cómo se usa: {', '.join(sorted(raros))}")
    if solo is not None and set(solo) - set(usos):
        raise ValueError(f"No hay: {', '.join(sorted(set(solo) - set(usos)))}; hay: {', '.join(usos)}")
    lazos = []
    for u in uniones:
        m = re.fullmatch(r"\w+\s*=\s*fixed\((\w+)\.(\w+),\s*(\w+)\.(\w+),\s*same_way:\s*true\)\s*", u)
        if not m:
            raise ValueError(f"Solo se entienden uniones fijas; esta no lo es: {u[:80]}")
        lazos.append(m.groups())
    marcos = {n: _marcos((carpeta / f"{a}.txt").read_text(encoding="utf-8"), a) for n, a in usos.items()
              if (carpeta / f"{a}.txt").exists()}
    quiero = list(usos if solo is None else solo)
    sitio = {next(iter(usos)): Matrix()}  # la primera pieza manda y las demás se colocan respecto a ella
    falta = True
    while falta:
        falta = False
        for a, fa, b, fb in lazos:
            for x, fx, y, fy in ((a, fa, b, fb), (b, fb, a, fa)):
                if x in sitio and y not in sitio:
                    if any(n not in marcos or f not in marcos[n] for n, f in ((x, fx), (y, fy))):
                        if y in quiero:
                            raise ValueError(f"Falta el .part.txt de {x} o de {y}, o su marco")
                        continue
                    sitio[y], falta = sitio[x] @ marcos[x][fx] @ marcos[y][fy].inverted(), True
    mallas, salida = {}, {}
    for n in quiero:
        a = usos[n]
        if a not in mallas:
            mallas[a] = _parte(carpeta, a)[0]
        o = salida[n] = bpy.data.objects.new(n, mallas[a])
        bpy.context.collection.objects.link(o)
        o.matrix_world = sitio.get(n, Matrix())
    for o in salida.values():
        if o.data.users > 1:
            o.data = o.data.copy()  # cada copia, independiente: si no, cortar una cortaría las dos
    bpy.context.view_layer.update()
    return salida


def _nombre(texto, usados):
    n = unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode().lower()
    n = re.sub(r"\W+", "_", n).strip("_") or "pieza"
    n = base = n if n[0].isalpha() else f"p_{n}"
    i = 2
    while n in usados or n == "main":
        n, i = f"{base}_{i}", i + 1
    usados.add(n)
    return n


def _hexa(m):
    rgb = m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value[:3] if m and m.node_tree and (
        "Principled BSDF" in m.node_tree.nodes) else (0.6, 0.6, 0.6)
    return "#" + "".join(f"{round(255 * (12.92 * c if c <= 0.0031308 else 1.055 * c ** (1 / 2.4) - 0.055)):02x}"
                         for c in (min(1, max(0, c)) for c in rgb))


FABRICAR = {"metal": "Steel", "acero": "Steel", "aluminio": "Aluminum", "cobre": "Copper", "laton": "Brass", "goma": "Rubber",
            "madera": "Wood", "vidrio": "Glass"}


def llevar(carpeta, piezas, titulo, como="machine"):
    """Escribe en `carpeta` el diseño listo para subir a 3D Builds; devuelve los archivos. `piezas` = {nombre: pieza}, y cada una es:
    un sólido de build123d en mm (va como STEP: exacto y editable), un objeto de la escena (va como malla, donde esté en el cuadro
    actual) o (sólido, material de estudio3d) para darle color. `como`: machine, print, laser... No pisa un diseño: carpeta nueva."""
    carpeta = Path(carpeta).resolve()
    if carpeta.exists() and any(carpeta.iterdir()):
        raise ValueError(f"{carpeta} no está vacía")
    if not piezas:
        raise ValueError("No hay piezas")
    carpeta.mkdir(parents=True, exist_ok=True)
    limpio, usados, usos, dg = (lambda t: re.sub(r'["\\\n]', " ", t)), set(), [], bpy.context.evaluated_depsgraph_get()
    for rotulo, p in piezas.items():
        n = _nombre(rotulo, usados)
        solido, m = p if isinstance(p, tuple) else (p, None)
        if isinstance(solido, bpy.types.Object):
            m = m or solido.active_material
            ev = solido.evaluated_get(dg)
            malla = ev.to_mesh()
            malla.calc_loop_triangles()
            v = np.array([solido.matrix_world @ x.co for x in malla.vertices], np.float32).reshape(-1, 3) * 1000
            t = np.array([x.vertices[:] for x in malla.loop_triangles], int).reshape(-1, 3)
            ev.to_mesh_clear()
            if not len(t):
                raise ValueError(f"{rotulo}: no tiene malla (el humo no se puede llevar; el agua, en un cuadro donde se vea)")
            if solido.matrix_world.determinant() < 0:
                t = t[:, ::-1]
            origen = f"{n}.stl"
            (carpeta / f"{origen}.txt").write_bytes(base64.b64encode(_binario(v[t])))
        else:
            if not solido.is_valid or solido.volume <= 0:
                raise ValueError(f"{rotulo}: sólido inválido, no se podría fabricar")
            origen = f"{n}.step"
            if not cad.export_step(solido, str(carpeta / f"{origen}.txt")):
                raise RuntimeError(f"No se pudo escribir {origen}")
        tipo = re.sub(r"\.\d+$", "", m.name) if m else ""
        material, densidad = (FABRICAR[tipo], e.DENSIDADES[tipo]) if tipo in FABRICAR else ("ABS", e.DENSIDADES["plastico"])
        (carpeta / f"{n}.part.txt").write_text(f'''partdown 3
part "{limpio(rotulo)}" {{
  material "{material}" (density: {densidad} kg/m3)
  color "{_hexa(m)}"
  made by {como}
  // Geometría hecha con estudio3d, en mm y en los ejes del conjunto
  body = import("{origen}")
  frame base = place(origin: [0, 0, 0], z: [0, 0, 1], x: [1, 0, 0])
}}
''', encoding="utf-8")
        usos.append(n)
    lineas = [f'  use {n} = part("{n}.part")' for n in usos]
    lineas += [f"  joint une_{n} = fixed({usos[0]}.base, {n}.base, same_way: true)" for n in usos[1:]]
    (carpeta / "main.asm.txt").write_text("\n".join(["partdown 3", f'assembly "{limpio(titulo)}" {{', *lineas, "}", ""]),
                                          encoding="utf-8")
    (carpeta / "design.json").write_text(json.dumps(
        {"v": 1, "createdOnFiles": {"v": 1, "at": f"{datetime.now(timezone.utc):%Y-%m-%dT%H:%M:%SZ}"}, "title": titulo,
         "units": "engineering", "up": "z", "couldInjure": True, "risks": [], "suggest": []}, ensure_ascii=False), encoding="utf-8")
    return sorted(carpeta.iterdir())
