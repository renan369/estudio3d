"""Estudio 3D por código. Blender (bpy) para imagen, animación y juegos; build123d para piezas.

Unidades: metros en la escena, milímetros en el CAD (`pieza` convierte). Z es arriba.
"""
import json
import math
import re
import shutil
import subprocess
import tempfile
from contextlib import contextmanager
from pathlib import Path

import bpy
import bmesh  # solo existe después de importar bpy
import build123d as cad
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree
from mathutils.geometry import normal

MATERIALES = {  # valores del nodo Principled BSDF
    "plastico": {"Roughness": 0.35},
    "mate": {"Roughness": 0.85},
    "goma": {"Roughness": 0.7, "Specular IOR Level": 0.25},
    "metal": {"Metallic": 1.0, "Roughness": 0.22},
    "metal_cepillado": {"Metallic": 1.0, "Roughness": 0.38, "Anisotropic": 0.7},
    "pintura_auto": {"Metallic": 0.4, "Roughness": 0.35, "Coat Weight": 1.0, "Coat Roughness": 0.03},
    "vidrio": {"Transmission Weight": 1.0, "Roughness": 0.02, "IOR": 1.45},
    "piel": {"Roughness": 0.45, "Subsurface Weight": 0.3, "Subsurface Scale": 0.02},
    "luz": {"Emission Strength": 6.0},
    "acero": {"Metallic": 1.0, "Roughness": 0.25},
    "aluminio": {"Metallic": 1.0, "Roughness": 0.3},
    "cromo": {"Metallic": 1.0, "Roughness": 0.03},
    "oro": {"Metallic": 1.0, "Roughness": 0.12},
    "cobre": {"Metallic": 1.0, "Roughness": 0.18},
    "laton": {"Metallic": 1.0, "Roughness": 0.22},
    "pintura": {"Roughness": 0.4, "Coat Weight": 0.3, "Coat Roughness": 0.15},
    "madera": {"Roughness": 0.55},
    "hormigon": {"Roughness": 0.9},
    "ceramica": {"Roughness": 0.25, "Coat Weight": 0.6, "Coat Roughness": 0.05},
    "tela": {"Roughness": 0.85, "Sheen Weight": 0.3, "Sheen Roughness": 0.5},
    "terciopelo": {"Roughness": 0.9, "Sheen Weight": 0.8, "Sheen Roughness": 0.35},
}
TONOS = {  # color propio si no se da `tono`; en metales es la reflectancia medida
    "goma": "#17181a",
    "acero": "#c5c6c8", "aluminio": "#f4f5f5", "cromo": "#c4c5c4", "oro": "#ffe29d", "cobre": "#fad1c0",
    "laton": "#f4e4ad", "madera": "#9a6a3f", "hormigon": "#8f8d88", "ceramica": "#f0ede6",
}
DENSIDADES = {  # kg/m3, valores típicos: la aleación o la especie concreta cambian un poco
    "acero": 7850, "metal": 7850, "metal_cepillado": 7850, "cromo": 7190, "aluminio": 2700, "fundicion": 7200, "oro": 19300,
    "cobre": 8960, "laton": 8500, "titanio": 4430, "plastico": 1050, "goma": 1100, "madera": 700, "hormigon": 2400,
    "vidrio": 2500, "ceramica": 2400, "agua": 1000, "hielo": 917,
}


# ---------- escena y materiales ----------

def nueva():
    """Escena vacía. Llamar siempre primero."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.world = bpy.data.worlds.new("Mundo")


def color(hexa):
    """'#ff8800' (sRGB) -> RGBA lineal, que es lo que espera Blender."""
    c = [int(hexa.lstrip("#")[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return (*[x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c], 1.0)


def material(tipo="plastico", tono=None, relieve=0.0, grano=40.0, textura=None, desgaste=0.0, borde=0.004,
             variacion=0.0, densidad=0.0, **ajustes):
    """Material PBR. `relieve` (0-1) añade textura procedural; `textura` es una imagen (requiere UV).

    `desgaste` (0-1): cantos gastados y suciedad en los rincones; `borde` es el ancho del canto en metros y debe
    superar al bisel. En "pintura" y "pintura_auto" asoma el metal. `variacion` (0-1): brillo desigual, como huellas.
    `densidad` (solo "vidrio"): tiñe por espesor, 15 pálido, 80 botella; exige malla cerrada.
    `ajustes` pisa cualquier entrada del Principled: material("metal", **{"Roughness": 0.5}).
    La veta de la madera sigue el lado más largo de cada pieza. `densidad` solo se ve en render; lo demás se exporta como imágenes.
    """
    if densidad and tipo != "vidrio":
        raise ValueError("densidad solo vale para vidrio")
    m = bpy.data.materials.new(tipo)
    nodos, enlaces = m.node_tree.nodes, m.node_tree.links
    p = nodos["Principled BSDF"]
    rgba = color(tono or TONOS.get(tipo, "#cccccc"))
    p.inputs["Base Color"].default_value = rgba
    if tipo == "luz":
        p.inputs["Emission Color"].default_value = rgba
    for k, v in {**MATERIALES[tipo], **ajustes}.items():
        p.inputs[k].default_value = v
    if densidad:  # el color sale del volumen; teñir también la superficie lo duplicaría
        p.inputs["Base Color"].default_value = (1, 1, 1, 1)
        v = nodos.new("ShaderNodeVolumeAbsorption")
        v.inputs["Color"].default_value, v.inputs["Density"].default_value = rgba, densidad
        enlaces.new(v.outputs[0], nodos["Material Output"].inputs["Volume"])
    if textura:
        img = nodos.new("ShaderNodeTexImage")
        img.image = bpy.data.images.load(str(Path(textura).resolve()))
        enlaces.new(img.outputs["Color"], p.inputs["Base Color"])
    elif tipo == "madera":
        _veta(m, p, rgba)
    if relieve:
        ruido, bump = nodos.new("ShaderNodeTexNoise"), nodos.new("ShaderNodeBump")
        ruido.inputs["Scale"].default_value = grano
        bump.inputs["Strength"].default_value = relieve
        enlaces.new(ruido.outputs[0], bump.inputs["Height"])
        enlaces.new(bump.outputs["Normal"], p.inputs["Normal"])
    if variacion:
        base = p.inputs["Roughness"].default_value
        _enlazar(m, _rango(m, _ruido(m, 4, "Generated"), 0.3, 0.7, base * (1 - variacion / 2),
                           min(1, base * (1 + variacion) + variacion * 0.05)), p, "Roughness")
    if desgaste:
        _desgastar(m, p, tipo, desgaste, borde)
    return m


def _ruido(m, escala, coordenadas="Object"):
    n, c = m.node_tree.nodes.new("ShaderNodeTexNoise"), m.node_tree.nodes.new("ShaderNodeTexCoord")
    n.inputs["Scale"].default_value, n.inputs["Detail"].default_value = escala, 5
    m.node_tree.links.new(c.outputs[coordenadas], n.inputs["Vector"])
    return n.outputs[0]


def _rango(m, entrada, a, b, c=0.0, d=1.0):
    """Lleva `entrada` de [a, b] a [c, d], recortando."""
    n = m.node_tree.nodes.new("ShaderNodeMapRange")
    for k, v in enumerate((a, b, c, d), 1):
        n.inputs[k].default_value = v
    m.node_tree.links.new(entrada, n.inputs[0])
    return n.outputs[0]


def _cuenta(m, operacion, a, b):
    n = m.node_tree.nodes.new("ShaderNodeMath")
    n.operation = operacion
    for k, v in enumerate((a, b)):
        if isinstance(v, (int, float)):
            n.inputs[k].default_value = v
        else:
            m.node_tree.links.new(v, n.inputs[k])
    return n.outputs[0]


def _enlazar(m, salida, p, entrada):
    m.node_tree.links.new(salida, p.inputs[entrada])


def _mezclar(m, p, entrada, mascara, valor):
    """Superpone `valor` sobre lo que ya alimenta `entrada`, según `mascara` (0-1)."""
    destino, es_color = p.inputs[entrada], entrada == "Base Color"
    n = m.node_tree.nodes.new("ShaderNodeMix")
    n.data_type = "RGBA" if es_color else "FLOAT"
    a, b, sale = (6, 7, 2) if es_color else (2, 3, 0)
    if destino.links:
        m.node_tree.links.new(destino.links[0].from_socket, n.inputs[a])
    else:
        n.inputs[a].default_value = destino.default_value
    n.inputs[b].default_value = valor
    m.node_tree.links.new(mascara, n.inputs[0])
    m.node_tree.links.new(n.outputs[sale], destino)


def _veta(m, p, rgba):
    nodos, enlaces = m.node_tree.nodes, m.node_tree.links
    coord, largo, orientar, estirar, ruido, onda, rampa = (nodos.new(f"ShaderNode{n}") for n in (
        "TexCoord", "Attribute", "Mapping", "Mapping", "TexNoise", "TexWave", "ValToRGB"))
    largo.attribute_type, largo.attribute_name = "OBJECT", "veta"  # la pone `_vetas`: como en un tablón, a lo largo
    enlaces.new(largo.outputs["Vector"], orientar.inputs["Rotation"])
    enlaces.new(coord.outputs["Object"], orientar.inputs["Vector"])
    estirar.inputs["Scale"].default_value = (4, 45, 45)  # veta de unos 8 mm
    ruido.inputs["Scale"].default_value, ruido.inputs["Detail"].default_value = 3, 5
    onda.bands_direction = "Y"
    for k, v in (("Scale", 0.8), ("Distortion", 7), ("Detail", 4), ("Detail Scale", 1.5)):
        onda.inputs[k].default_value = v
    enlaces.new(orientar.outputs[0], estirar.inputs["Vector"])
    for n in (ruido, onda):
        enlaces.new(estirar.outputs[0], n.inputs["Vector"])
    mezcla = _cuenta(m, "ADD", _cuenta(m, "MULTIPLY", onda.outputs["Factor"], 0.45),
                     _cuenta(m, "MULTIPLY", ruido.outputs[0], 0.55))
    enlaces.new(mezcla, rampa.inputs[0])
    for e, pos, k in zip(rampa.color_ramp.elements, (0.2, 0.75), (0.45, 1.25)):
        e.position, e.color = pos, (*[min(1, c * k) for c in rgba[:3]], 1)
    enlaces.new(rampa.outputs[0], p.inputs["Base Color"])


def _vetas():
    """Orienta la madera de cada objeto por su lado más largo. Para otra dirección, dar antes o["veta"] = giro en radianes."""
    for o in bpy.context.scene.objects:
        if o.type == "MESH" and "veta" not in o and any(
                n.type == "ATTRIBUTE" and n.attribute_name == "veta" for m in o.data.materials if m for n in m.node_tree.nodes):
            x, y, z = o.dimensions
            c = math.pi / 2
            o["veta"] = (0.0, 0.0, 0.0) if x >= 0.99 * max(y, z) else (0.0, 0.0, -c) if y >= z else (0.0, c, 0.0)


def _desgastar(m, p, tipo, nivel, borde):
    """Canto = donde la normal redondeada se aparta de la real en zona abierta; rincón = donde no llega la luz."""
    nodos, enlaces = m.node_tree.nodes, m.node_tree.links
    geo, bisel, punto, ao = (nodos.new(f"ShaderNode{n}") for n in (
        "NewGeometry", "Bevel", "VectorMath", "AmbientOcclusion"))
    bisel.samples, bisel.inputs["Radius"].default_value = 8, borde
    punto.operation = "DOT_PRODUCT"
    enlaces.new(geo.outputs["Normal"], punto.inputs[0])
    enlaces.new(bisel.outputs[0], punto.inputs[1])
    ao.samples, ao.only_local, ao.inputs["Distance"].default_value = 8, True, borde * 4
    ruido = _ruido(m, 0.25 / borde)
    canto = _cuenta(m, "MULTIPLY", _rango(m, punto.outputs["Value"], 0.998, 0.96), _rango(m, ao.outputs["AO"], 0.75, 0.95))
    roto = _cuenta(m, "ADD", canto, _rango(m, ruido, 0.3, 0.7, -0.45, 0.45))
    canto = _rango(m, roto, 1.05 - 0.75 * nivel, 1.15 - 0.75 * nivel)
    sucio = _cuenta(m, "MULTIPLY", _rango(m, ao.outputs["AO"], 0.85, 0.35), _rango(m, ruido, 0.3, 0.6, 0.3, nivel))
    _mezclar(m, p, "Base Color", sucio, (0.035, 0.028, 0.02, 1))
    _mezclar(m, p, "Roughness", sucio, 0.9)
    if tipo.startswith("pintura"):  # la pintura salta y asoma el metal
        _mezclar(m, p, "Base Color", canto, color(TONOS["acero"]))
        _mezclar(m, p, "Metallic", canto, 1.0)
        _mezclar(m, p, "Roughness", canto, 0.35)
        _mezclar(m, p, "Coat Weight", canto, 0.0)
    elif p.inputs["Metallic"].default_value == 1:  # el roce pule el metal
        _mezclar(m, p, "Roughness", canto, p.inputs["Roughness"].default_value * 0.5)
    else:
        _mezclar(m, p, "Base Color", canto, (*[min(1, c * 1.6 + 0.04) for c in p.inputs["Base Color"].default_value[:3]], 1))
        _mezclar(m, p, "Roughness", canto, 0.7)


# ---------- modelado ----------

def _listo(nombre, mat, pos, rot, bisel=0.0, suave=True):
    o = bpy.context.object
    o.name, o.location, o.rotation_euler = nombre, pos, [math.radians(a) for a in rot]
    if mat:
        o.data.materials.clear()
        o.data.materials.append(mat)
    if bisel:
        b = o.modifiers.new("bisel", "BEVEL")
        b.width, b.segments = bisel, 4
    if suave and o.type == "MESH":
        o.data.shade_smooth()
        o.data.set_sharp_from_angle(angle=math.radians(40))
    return o


def _primitiva(nombre, crear, **medidas):
    """Malla nueva sin `bpy.ops.mesh.primitive_*`, que recorre toda la escena en cada llamada."""
    b, d = bmesh.new(), bpy.data.meshes.new(nombre)
    b.loops.layers.uv.new("UVMap")
    crear(b, calc_uvs=True, **medidas)
    b.to_mesh(d)
    b.free()
    for partes in (d.vertices, d.edges, d.polygons):  # seleccionada, como la dejan los operadores
        partes.foreach_set("select", np.ones(len(partes), bool))
    return d


def _poner(nombre, d):
    o = bpy.data.objects.new(nombre, d)
    bpy.context.collection.objects.link(o)
    _activar(o)


def caja(nombre, medidas=(1, 1, 1), mat=None, pos=(0, 0, 0), rot=(0, 0, 0), bisel=0.02):
    _poner(nombre, _primitiva(nombre, bmesh.ops.create_cube, size=1, matrix=Matrix.Diagonal((*medidas, 1))))
    return _listo(nombre, mat, pos, rot, bisel)


def esfera(nombre, radio=0.5, mat=None, pos=(0, 0, 0), rot=(0, 0, 0), detalle=64):
    molde = f".esfera{detalle}"  # crearla tarda ~23 ms y copiarla nada; sin usuarios, no se guarda en el .blend
    d = (bpy.data.meshes.get(molde) or _primitiva(
        molde, bmesh.ops.create_uvsphere, u_segments=detalle, v_segments=detalle // 2, radius=1)).copy()
    d.name = nombre
    d.transform(Matrix.Scale(radio, 4))
    _poner(nombre, d)
    return _listo(nombre, mat, pos, rot)


def cilindro(nombre, radio=0.5, alto=1, mat=None, pos=(0, 0, 0), rot=(0, 0, 0), bisel=0.02,
             lados=64, radio_sup=None):
    """`lados` bajo = prisma; `radio_sup` distinto = cono."""
    _poner(nombre, _primitiva(nombre, bmesh.ops.create_cone, segments=lados, radius1=radio, depth=alto, cap_ends=True,
                              radius2=radio if radio_sup is None else radio_sup))
    return _listo(nombre, mat, pos, rot, bisel)


def malla(nombre, vertices, caras, mat=None, pos=(0, 0, 0), rot=(0, 0, 0), suave=False):
    """Malla libre a partir de vértices y caras."""
    d = bpy.data.meshes.new(nombre)
    d.from_pydata(vertices, [], caras)
    if d.validate():
        raise ValueError(f"{nombre}: la malla tiene caras o índices inválidos")
    o = bpy.data.objects.new(nombre, d)
    bpy.context.collection.objects.link(o)
    _activar(o)
    return _listo(nombre, mat, pos, rot, suave=suave)


def torno(nombre, perfil, mat=None, pos=(0, 0, 0), rot=(0, 0, 0), pasos=96):
    """Revoluciona [(radio, z), ...] alrededor de Z: botellas, copas, ruedas."""
    n = len(perfil)
    verts = [(r * math.cos(a), r * math.sin(a), z) for i in range(pasos)
             for a in [2 * math.pi * i / pasos] for r, z in perfil]
    caras = [(i * n + j, (i + 1) % pasos * n + j, (i + 1) % pasos * n + j + 1, i * n + j + 1)
             for i in range(pasos) for j in range(n - 1)]
    o = malla(nombre, verts, caras, mat, pos, rot, suave=True)
    b = bmesh.new()
    b.from_mesh(o.data)
    bmesh.ops.remove_doubles(b, verts=b.verts, dist=1e-6)  # une los puntos con radio 0
    bmesh.ops.recalc_face_normals(b, faces=b.faces)
    b.to_mesh(o.data)
    b.free()
    return o


def tubo(nombre, puntos, mat=None):
    """Tubo suave por [(x, y, z, radio), ...]: mechones, colas, cables, ramas. Radio 0 = punta."""
    d = bpy.data.curves.new(nombre, "CURVE")
    d.dimensions, d.bevel_depth, d.bevel_resolution, d.use_fill_caps = "3D", 1, 6, True
    linea = d.splines.new("BEZIER")
    linea.resolution_u = 16
    linea.bezier_points.add(len(puntos) - 1)
    for b, (x, y, z, radio) in zip(linea.bezier_points, puntos):
        b.co, b.radius, b.handle_left_type, b.handle_right_type = (x, y, z), radio, "AUTO", "AUTO"
    curva = bpy.data.objects.new(nombre, d)
    _poner(nombre, bpy.data.meshes.new_from_object(curva))  # `convert` recorre toda la escena
    bpy.data.objects.remove(curva)
    bpy.data.curves.remove(d)
    return _listo(nombre, mat, (0, 0, 0), (0, 0, 0))


def texto(nombre, contenido, alto=0.5, fondo=0.08, mat=None, pos=(0, 0, 0), rot=(90, 0, 0), fuente=None):
    """Texto 3D convertido a malla. `fuente`: ruta a un .ttf/.otf."""
    bpy.ops.object.text_add()
    d = bpy.context.object.data
    d.body, d.size, d.extrude, d.bevel_depth = contenido, alto, fondo / 2, fondo * 0.12
    d.align_x = "CENTER"
    if fuente:
        d.font = bpy.data.fonts.load(str(Path(fuente).resolve()))
    bpy.ops.object.convert(target="MESH")
    # Blender deja las caras de las letras sin unir; así, `restar` y `unir` podían borrar la pieza entera sin avisar
    b, malla = bmesh.new(), bpy.context.object.data
    b.from_mesh(malla)
    bmesh.ops.remove_doubles(b, verts=b.verts, dist=alto * 1e-6)
    b.to_mesh(malla)
    b.free()
    malla["texto"] = True
    return _listo(nombre, mat, pos, rot)


def _activar(o):
    for x in bpy.context.selected_objects:
        x.select_set(False)
    o.select_set(True)
    bpy.context.view_layer.objects.active = o


def _leer(partes, campo, tipo=np.float32, ancho=1):
    v = np.empty(len(partes) * ancho, tipo)
    partes.foreach_get(campo, v)
    return v.reshape(-1, ancho) if ancho > 1 else v


def _maciza(o):
    """Malla cerrada y con las caras hacia fuera. Sin eso MANIFOLD corta mal, y no avisa."""
    d = o.evaluated_get(bpy.context.evaluated_depsgraph_get()).data
    if not d.polygons or o.matrix_world.determinant() <= 0:
        return False
    arista = _leer(d.loops, "edge_index", np.int32)
    ida = _leer(d.loops, "vertex_index", np.int32) == _leer(d.edges, "vertices", np.int32, 2)[arista, 0]
    if any((np.bincount(arista[lado], minlength=len(d.edges)) != 1).any() for lado in (ida, ~ida)):
        return False
    caras = d.polygons
    alturas = (_leer(caras, "center", ancho=3) * _leer(caras, "normal", ancho=3)).sum(1)
    return alturas @ _leer(caras, "area") > 0  # volumen con signo


def _volumen(o):
    b = bmesh.new()
    b.from_mesh(o.evaluated_get(bpy.context.evaluated_depsgraph_get()).data)
    v, abierta = abs(b.calc_volume() * o.matrix_world.determinant()), any(a.is_boundary for a in b.edges)
    b.free()
    return v, abierta


def _booleana(o, otro, operacion):
    m = o.modifiers.new(operacion, "BOOLEAN")
    m.operation, m.object = operacion, otro
    m.show_viewport = False  # para que `_maciza` vea la pieza sin cortar
    maciza = _maciza(o)
    m.solver = "MANIFOLD" if maciza and _maciza(otro) else "EXACT"  # EXACT admite mallas abiertas, pero es lento
    antes, tope = np.ptp(np.array(o.bound_box), 0), None
    if m.solver == "EXACT" and maciza and operacion == "DIFFERENCE" and (otro.data.get("texto") or not _volumen(otro)[1]):
        # una lámina abierta sí puede cortar la pieza en dos; un texto, no
        caja_otro = np.ptp(np.array(otro.bound_box), 0).prod() * abs(otro.matrix_world.determinant())
        tope = _volumen(o)[0] * 0.999 - caja_otro  # lo mínimo que puede quedar
    m.show_viewport = True
    _activar(o)
    for nombre in [x.name for x in o.modifiers]:  # en orden, para respetar biseles previos
        bpy.ops.object.modifier_apply(modifier=nombre)
    # EXACT borra la pieza, sin avisar, si alguna malla está rota
    encogio = operacion == "UNION" and (np.ptp(np.array(o.bound_box), 0) < antes * 0.99 - 1e-6).any()
    if not o.data.polygons or encogio or (tope is not None and _volumen(o)[0] < tope):
        raise ValueError(f"{operacion}: «{o.name}» se perdió al combinarla con «{otro.name}»: malla rota o, al restar, "
                         "herramienta que la cubre entera. Si es un texto, probar otra fuente")
    bpy.data.objects.remove(otro)
    return o


def restar(o, herramienta):
    """Perfora `o` con `herramienta` (que desaparece)."""
    return _booleana(o, herramienta, "DIFFERENCE")


def unir(o, otro):
    return _booleana(o, otro, "UNION")


def biselar(o, ancho=0.002, segmentos=3):
    """Redondea los cantos DESPUÉS de cortar: `restar` y `unir` dejan filos vivos, que en la realidad no existen.
    Toda pared o ranura debe medir más del doble de `ancho`; si no, el bisel se encoge en toda la pieza."""
    b = o.modifiers.new("cantos", "BEVEL")
    b.width, b.segments, b.limit_method, b.angle_limit = ancho, segmentos, "ANGLE", math.radians(30)
    b.harden_normals, b.miter_outer = True, "MITER_ARC"
    o.modifiers.new("normales", "WEIGHTED_NORMAL").keep_sharp = True
    return o


def esculpir(o, fuerza=0.1, tamano=0.5, niveles=4):
    """Deforma con ruido: rocas, terreno, formas orgánicas. shortcut: no es escultura a mano,
    para personajes detallados partir de una malla hecha en ZBrush/Blender e importarla."""
    s = o.modifiers.new("detalle", "SUBSURF")
    s.levels = s.render_levels = niveles
    t = bpy.data.textures.new("ruido", "CLOUDS")
    t.noise_scale = tamano
    d = o.modifiers.new("ruido", "DISPLACE")
    d.texture, d.strength = t, fuerza
    return o


def pieza(nombre, solido, mat=None, pos=(0, 0, 0), rot=(0, 0, 0), carpeta=None, tolerancia=0.02):
    """Lleva un sólido de build123d (mm) a la escena; con `carpeta` guarda además STEP y STL en mm."""
    if not solido.is_valid or solido.volume <= 0:
        raise ValueError(f"{nombre}: sólido inválido, no se podría fabricar")
    with tempfile.TemporaryDirectory() as tmp:
        destino = Path(carpeta or tmp)
        destino.mkdir(parents=True, exist_ok=True)
        stl = destino / f"{nombre}.stl"
        if not cad.export_stl(solido, str(stl), tolerance=tolerancia, angular_tolerance=0.1):
            raise RuntimeError(f"No se pudo escribir {stl}")
        if carpeta and not cad.export_step(solido, str(destino / f"{nombre}.step")):
            raise RuntimeError(f"No se pudo escribir {nombre}.step")
        bpy.ops.wm.stl_import(filepath=str(stl), global_scale=0.001)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    o = _listo(nombre, mat, pos, rot)
    o.data.set_sharp_from_angle(angle=math.radians(20))  # las curvas van a pasos de 6°: un quiebro mayor es una arista
    return o


# ---------- luz y cámara ----------

def limites(objetos=None):
    """(mínimo, máximo) en el mundo, con modificadores aplicados."""
    dg = bpy.context.evaluated_depsgraph_get()
    objetos = objetos or [o for o in bpy.context.scene.objects if o.type == "MESH" and not o.hide_render
                           and o.name not in ("Fondo", "Niebla")]
    if not objetos:
        raise ValueError("No hay objetos en la escena")
    puntos = [o.matrix_world @ Vector(c) for o in (x.evaluated_get(dg) for x in objetos) for c in o.bound_box]
    return (Vector(map(min, zip(*puntos))), Vector(map(max, zip(*puntos))))


def _mirar(o, objetivo):
    o.rotation_euler = (Vector(objetivo) - o.location).to_track_quat("-Z", "Y").to_euler()


TEMAS = {  # vatios de principal, relleno y contraluz; tamaño de las luces; tono de la principal
    "producto": (170, 50, 150, 1.0, "#fff4e6"),
    "metal": (150, 30, 170, 1.8, "#fff8ef"),   # paneles grandes: el metal solo enseña lo que refleja
    "vidrio": (150, 60, 70, 1.8, "#ffffff"),   # contraluz fuerte lava el color del vidrio
    "madera": (190, 45, 80, 1.0, "#ffe6c4"),
    "tela": (150, 55, 40, 1.3, "#fff6ea"),
    "piel": (180, 45, 60, 1.6, "#ffeeda"),
}


def estudio(fondo="#d9d9dc", intensidad=1.0, ambiente=0.35, contraluz="#ffffff", tema="producto"):
    """Fondo infinito + luz principal, relleno y contraluz, a la escala de lo que haya en escena.
    `tema` ajusta las luces al material dominante: ver TEMAS."""
    v1, v2, v3, grande, calido = TEMAS[tema]
    a, b = limites()
    centro, r = (a + b) / 2, (b - a).length / 2
    # suelo que sube en curva por detrás (+Y)
    perfil = [(-40 * r, 0), (8 * r, 0)]
    perfil += [(8 * r + 4 * r * math.sin(t), 4 * r * (1 - math.cos(t)))
               for t in (math.pi / 2 * i / 16 for i in range(1, 17))] + [(12 * r, 40 * r)]
    suelo = a.z - r * 5e-4  # apoyado justo encima: si coincidieran, el vidrio saldría negro
    v = [(centro.x + x * 60 * r, centro.y + y, suelo + z) for y, z in perfil for x in (-1, 1)]
    malla("Fondo", v, [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(len(perfil) - 1)],
          material("mate", fondo, **({"Specular IOR Level": 0.0} if tema == "metal" else {})), suave=True)  # sin brillo no refleja los paneles
    for nombre, pos, tam, watts, tono in (
            ("Principal", (-2.5, -2.5, 3.5), 2.0 * grande, v1, calido),
            ("Relleno", (3.5, -2.0, 1.5), 3.0, v2, "#e6f0ff"),
            ("Contraluz", (1.5, 3.0, 3.5), 1.5 * grande, v3, contraluz)):
        d = bpy.data.lights.new(nombre, "AREA")
        d.size, d.color = tam * r, color(tono)[:3]
        d.energy = watts * intensidad * r * r  # la luz cae con el cuadrado de la distancia
        o = bpy.data.objects.new(nombre, d)
        bpy.context.collection.objects.link(o)
        o.location = centro + Vector(pos) * r
        _mirar(o, centro)
    if tema == "metal":  # paneles que solo se ven reflejados: sin algo claro que reflejar, el metal sale negro
        for nombre, pos, ancho, alto, brillo in (
                ("Panel frente", (0.6, -2.8, 0.5), 5, 3.4, 0.45), ("Panel techo", (0, 0.5, 6), 7, 3.5, 1.1),
                ("Panel izquierdo", (-3, 0.3, 0.5), 5, 3.4, 0.6), ("Panel derecho", (3, 0.3, 0.5), 5, 3.4, 0.3)):
            d = bpy.data.lights.new(nombre, "AREA")
            d.shape, d.size, d.size_y = "RECTANGLE", ancho * r, alto * r
            d.energy = brillo * intensidad * math.pi * ancho * alto * r * r
            o = bpy.data.objects.new(nombre, d)
            bpy.context.collection.objects.link(o)
            o.location = centro + Vector(pos) * r
            o.visible_diffuse = o.visible_camera = o.visible_transmission = o.visible_volume_scatter = False
            _mirar(o, centro)
    fondo_mundo = bpy.context.scene.world.node_tree.nodes["Background"]
    fondo_mundo.inputs["Color"].default_value = (1, 1, 1, 1)
    fondo_mundo.inputs["Strength"].default_value = ambiente


def camara(desde=(-0.6, -1.0, 0.45), objetos=None, lente=70, aire=1.1, desenfoque=None, tam=(1280, 720)):
    """Encuadra sola lo que haya en escena. `desde` es la dirección; `desenfoque` un f-stop (p. ej. 2.8)."""
    esc = bpy.context.scene
    esc.render.resolution_x, esc.render.resolution_y = tam
    a, b = limites(objetos)
    centro, r = (a + b) / 2, (b - a).length / 2
    d = bpy.data.cameras.new("Camara")
    d.lens = lente
    ang = 2 * math.atan(d.sensor_width / 2 / lente * min(tam) / max(tam))  # el sensor cubre siempre el lado largo
    dist = r * aire / math.sin(ang / 2)
    d.clip_start, d.clip_end = dist / 100, dist * 100
    if desenfoque:
        d.dof.use_dof, d.dof.focus_distance, d.dof.aperture_fstop = True, dist, desenfoque
    o = bpy.data.objects.new("Camara", d)
    bpy.context.collection.objects.link(o)
    o.location = centro + Vector(desde).normalized() * dist
    _mirar(o, centro)
    esc.camera = o
    return o


# ---------- exterior y acabado de cine ----------

CINE = (1536, 642)  # formato 2.39:1, para camara(tam=CINE)
VERTICAL, CUADRADO = (1080, 1920), (1080, 1080)  # historias y reels; publicaciones


def cielo(cenit="#2b6cb0", horizonte="#f6d7b0", fuerza=1.0):
    """Cielo en degradado del horizonte al cenit."""
    arbol = bpy.context.scene.world.node_tree
    coord, sep, rampa = (arbol.nodes.new(f"ShaderNode{n}") for n in ("TexCoord", "SeparateXYZ", "ValToRGB"))
    arbol.links.new(coord.outputs["Generated"], sep.inputs[0])
    arbol.links.new(sep.outputs["Z"], rampa.inputs[0])
    rampa.color_ramp.elements[0].color, rampa.color_ramp.elements[1].color = color(horizonte), color(cenit)
    rampa.color_ramp.elements[1].position = 0.5
    arbol.links.new(rampa.outputs[0], arbol.nodes["Background"].inputs["Color"])
    arbol.nodes["Background"].inputs["Strength"].default_value = fuerza


def cielo_real(altura=20, giro=-40, fuerza=0.12, polvo=1.0):
    """Cielo físico con su sol incluido: no añadir `sol()`. Mismos ángulos que `sol`; `polvo` alto = calima."""
    arbol = bpy.context.scene.world.node_tree
    n = arbol.nodes.new("ShaderNodeTexSky")
    n.sky_type, n.aerosol_density = "MULTIPLE_SCATTERING", polvo
    n.sun_elevation, n.sun_rotation = math.radians(altura), math.radians(180 - giro)
    arbol.links.new(n.outputs[0], arbol.nodes["Background"].inputs["Color"])
    arbol.nodes["Background"].inputs["Strength"].default_value = fuerza


def hdri(ruta, giro=0, fuerza=1.0):
    """Ilumina con una foto de 360° (.hdr/.exr): la forma más rápida de tener reflejos creíbles."""
    arbol = bpy.context.scene.world.node_tree
    coord, mapa, img = (arbol.nodes.new(f"ShaderNode{n}") for n in ("TexCoord", "Mapping", "TexEnvironment"))
    img.image = bpy.data.images.load(str(Path(ruta).resolve()))
    mapa.inputs["Rotation"].default_value = (0, 0, math.radians(giro))
    arbol.links.new(coord.outputs["Generated"], mapa.inputs["Vector"])
    arbol.links.new(mapa.outputs[0], img.inputs["Vector"])
    arbol.links.new(img.outputs[0], arbol.nodes["Background"].inputs["Color"])
    arbol.nodes["Background"].inputs["Strength"].default_value = fuerza


def sol(altura=35, giro=-40, fuerza=3.0, tono="#fff1dc", suavidad=1.0):
    """Luz solar. `giro` 0 = desde la cámara por defecto (-Y); `suavidad` es el ángulo del disco: mayor = sombra más suave."""
    d = bpy.data.lights.new("Sol", "SUN")
    d.energy, d.color, d.angle = fuerza, color(tono)[:3], math.radians(suavidad)
    o = bpy.data.objects.new("Sol", d)
    bpy.context.collection.objects.link(o)
    o.rotation_euler = (math.radians(90 - altura), 0, math.radians(giro))
    return o


def cine(niebla=0.05, brillo=0.6):
    """Acabado de cine: niebla que deja ver la luz, resplandor y desenfoque de movimiento. Llamar tras camara()."""
    esc = bpy.context.scene
    esc.render.use_motion_blur = True
    esc.render.compositor_device = "CPU"  # sin GPU, el valor por defecto tumba el proceso
    if niebla:
        a, b = limites()
        r = max((esc.camera.location - (a + b) / 2).length, (b - a).length)
        caja("Niebla", (4 * r,) * 3, pos=(a + b) / 2, bisel=0)
        m = bpy.data.materials.new("niebla")
        m.node_tree.nodes.remove(m.node_tree.nodes["Principled BSDF"])
        v = m.node_tree.nodes.new("ShaderNodeVolumeScatter")
        v.inputs["Density"].default_value, v.inputs["Anisotropy"].default_value = niebla / r, 0.4
        m.node_tree.links.new(v.outputs[0], m.node_tree.nodes["Material Output"].inputs["Volume"])
        bpy.data.objects["Niebla"].data.materials.append(m)
    g = esc.compositing_node_group = bpy.data.node_groups.new("Cine", "CompositorNodeTree")
    g.interface.new_socket("Image", in_out="OUTPUT", socket_type="NodeSocketColor")
    capa, halo, fin = (g.nodes.new(n) for n in ("CompositorNodeRLayers", "CompositorNodeGlare", "NodeGroupOutput"))
    halo.inputs["Type"].default_value, halo.inputs["Strength"].default_value = "Bloom", brillo
    g.links.new(capa.outputs["Image"], halo.inputs["Image"])
    g.links.new(halo.outputs["Image"], fin.inputs[0])


# ---------- animación ----------

def animar(o, propiedad, claves, curva="BEZIER"):
    """animar(o, "location", {1: (0,0,0), 48: (2,0,0)}). Rotación en grados. curva: BEZIER, LINEAR o CONSTANT."""
    for cuadro, valor in claves.items():
        if propiedad == "rotation_euler":
            valor = [math.radians(x) for x in valor]
        setattr(o, propiedad, valor)
        o.keyframe_insert(propiedad, frame=cuadro)
    # la preferencia de Blender solo rige en su interfaz: desde código las claves salen siempre BEZIER
    dato = o.id_data
    ruta = o.path_from_id(propiedad) if o != dato else propiedad
    for capa in dato.animation_data.action.layers:
        for tira in capa.strips:
            for f in (f for bolsa in tira.channelbags for f in bolsa.fcurves if f.data_path == ruta):
                for k in f.keyframe_points:
                    if k.co.x in claves:
                        k.interpolation = curva


def movil(o):
    """El objeto que hay que mover para llevarse `o` entero: su eje, si `movimiento.rotar` le puso uno."""
    while o.parent and o.parent.get("giro"):
        o = o.parent
    return o


def girar(objetos, cuadros=96):
    """Vuelta completa en bucle (presentación de producto) alrededor del centro del conjunto."""
    a, b = limites(objetos)
    eje = bpy.data.objects.new("Eje", None)
    bpy.context.collection.objects.link(eje)
    eje.location = (a + b) / 2
    bpy.context.view_layer.update()
    for o in dict.fromkeys(movil(o) for o in objetos):
        o.parent = eje
        o.matrix_parent_inverse = eje.matrix_world.inverted()
    animar(eje, "rotation_euler", {1: (0, 0, 0), cuadros + 1: (0, 0, 360)}, "LINEAR")
    return eje


def fisica(o, activo=True, masa=1.0, rebote=0.3):
    """Cuerpo rígido: cae y choca. Usar activo=False en suelos y obstáculos."""
    _activar(o)
    mundo = bpy.context.scene.rigidbody_world
    if not mundo or not mundo.collection:
        bpy.ops.rigidbody.object_add()
    elif not o.rigid_body:  # el operador recorre toda la escena; enlazar a la colección hace lo mismo
        mundo.collection.objects.link(o)
    o.rigid_body.type = "ACTIVE" if activo else "PASSIVE"
    o.rigid_body.mass, o.rigid_body.restitution = masa, rebote
    o.rigid_body.collision_shape = "CONVEX_HULL" if activo else "MESH"


# ---------- salida ----------

def _dispositivo():
    """"GPU" si Cycles encuentra una tarjeta compatible; si no, "CPU"."""
    ajustes = bpy.context.preferences.addons["cycles"].preferences
    for tipo in ("OPTIX", "CUDA", "HIP", "METAL", "ONEAPI"):
        try:
            ajustes.compute_device_type = tipo
        except TypeError:  # no existe en este sistema operativo
            continue
        ajustes.refresh_devices()
        tarjetas = [d for d in ajustes.devices if d.type == tipo]
        for d in tarjetas:
            d.use = True
        if tarjetas:
            return "GPU"
    ajustes.compute_device_type = "NONE"
    return "CPU"


def _muchas_luces():
    """El árbol de luces de Cycles frena un 25 % y solo compensa con muchas luces o mallas que brillan."""
    nodos = [n for m in bpy.data.materials if m.users and m.node_tree for n in m.node_tree.nodes]
    return sum(o.type == "LIGHT" for o in bpy.context.scene.objects) > 4 or any(
        n.type == "EMISSION" or n.type == "BSDF_PRINCIPLED" and (
            n.inputs["Emission Strength"].default_value > 0 or n.inputs["Emission Strength"].links) for n in nodos)


def _motor(muestras):
    esc = bpy.context.scene
    _vetas()
    esc.render.engine = "CYCLES"
    esc.cycles.device, esc.cycles.samples, esc.cycles.use_denoising = _dispositivo(), muestras, True
    # por debajo de 256 muestras, dejar antes las zonas ya limpias: 2-3 veces más rápido y casi el mismo error
    esc.cycles.adaptive_threshold, esc.cycles.adaptive_min_samples = (0.05, 16) if muestras < 256 else (0.01, 0)
    esc.cycles.use_light_tree = _muchas_luces()
    esc.cycles.max_bounces = esc.cycles.transmission_bounces = 24  # con menos, el vidrio grueso sale negro
    esc.render.use_persistent_data = True
    esc.render.image_settings.file_format = "PNG"
    esc.view_settings.view_transform = "AgX"
    esc.view_settings.look = "AgX - Medium High Contrast"


@contextmanager
def _sin_fondo(activo):
    """Fondo transparente; el suelo de `estudio` desaparece pero deja su sombra."""
    esc, suelo = bpy.context.scene, bpy.data.objects.get("Fondo")
    esc.render.film_transparent = activo
    esc.render.image_settings.color_mode = "RGBA" if activo else "RGB"
    if suelo:
        suelo.is_shadow_catcher = activo
    try:
        yield
    finally:
        esc.render.film_transparent = False
        if suelo:
            suelo.is_shadow_catcher = False


def render(ruta, muestras=96, arcilla=False, transparente=False):
    """PNG con trazado de rayos. 24 muestras para borrador, 96 normal, 512 final.
    `arcilla`: todo en gris mate, para juzgar forma y luz antes de gastar tiempo en materiales.
    `transparente`: sin fondo, con la sombra del suelo."""
    ruta = Path(ruta).resolve()
    ruta.parent.mkdir(parents=True, exist_ok=True)
    _motor(muestras)
    bpy.context.scene.render.filepath = str(ruta)
    capa = bpy.context.view_layer
    capa.material_override = material("mate", "#b0b0b0") if arcilla else None
    try:
        with _sin_fondo(transparente):
            bpy.ops.render.render(write_still=True)
    finally:
        capa.material_override = None
    return ruta


def _defectos(luz):
    quemado, negro = 100 * np.mean(luz > 0.985), 100 * np.mean(luz < 0.015)
    rango = float(np.subtract(*np.percentile(luz, (98, 2))))
    fallos = []
    if quemado > 0.5:
        fallos.append(f"quemado {quemado:.1f} %: bajar intensidad")
    if negro > 25:
        fallos.append(f"negro puro {negro:.0f} %: subir relleno o ambiente")
    if rango < 0.3:
        fallos.append(f"plano, contraste {rango:.2f}: bajar relleno o ambiente, o cambiar el fondo")
    return fallos


def revisar(ruta):
    """Mide un render o un video y devuelve los defectos que encuentra ([] = nada que objetar). No sustituye a mirarlo:
    de un video deja además `<nombre>_lamina.png`, con 12 cuadros repartidos."""
    ruta = Path(ruta).resolve()
    if ruta.suffix.lower() in (".mp4", ".mov", ".webm"):
        return _revisar_video(ruta)
    img = bpy.data.images.load(str(ruta))
    px = np.empty(len(img.pixels), np.float32)
    img.pixels.foreach_get(px)
    luz = px.reshape(-1, img.channels)[:, :3] @ np.float32([0.2126, 0.7152, 0.0722])
    bpy.data.images.remove(img)
    return _defectos(luz)


def _revisar_video(ruta):
    import cv2  # solo hace falta aquí
    import foto
    with tempfile.TemporaryDirectory() as tmp:
        _, lamina = foto.cuadros(ruta, tmp, 12)
        shutil.copy(lamina, ruta.with_name(f"{ruta.stem}_lamina.png"))
    v, luces, saltos, antes, defectos = cv2.VideoCapture(str(ruta)), [], [0.0], None, {}
    fps = v.get(cv2.CAP_PROP_FPS)
    while (leido := v.read())[0]:
        img = cv2.resize(leido[1], (160, 90), interpolation=cv2.INTER_AREA).astype(np.float32) / 255
        luz = img @ np.float32([0.0722, 0.7152, 0.2126])
        for d in _defectos(luz):
            defectos.setdefault(d.split(",")[0].split(" ")[0], []).append((len(luces) / fps, d))
        if antes is not None:
            saltos.append(float(np.abs(luz - antes).max()))
        antes = luz
        luces.append(float(luz.mean()))
    v.release()
    fallos = [f"desde {d[0][0]:.1f} s, en {100 * len(d) / len(luces):.0f} % del video: {d[0][1]}" for d in defectos.values()]
    corridas, inicio = [], None  # tramos en los que no se mueve nada
    for i, s in enumerate([*saltos[1:], 1.0], 1):
        if s < 0.02:  # menos es ruido de la compresión
            inicio = i if inicio is None else inicio
        elif inicio is not None:
            corridas.append((inicio - 1, i - 1))
            inicio = None
    fallos += [f"quieto de {a / fps:.1f} a {b / fps:.1f} s" for a, b in corridas if b - a >= fps / 2]
    for i in range(1, len(luces) - 1):  # un corte de toma cambia y se queda; un destello vuelve
        if abs(luces[i] - luces[i - 1]) > 0.03 and abs(luces[i + 1] - luces[i - 1]) < 0.01:
            fallos.append(f"parpadeo en {i / fps:.1f} s")
    return fallos


def superpuestas(objetos=None, margen=1e-4):
    """Parejas de objetos con caras en el mismo plano y mirando igual: son las que dan manchas negras."""
    dg = bpy.context.evaluated_depsgraph_get()
    objetos = objetos or [o for o in bpy.context.scene.objects if o.type == "MESH" and not o.hide_render
                           and o.name not in ("Fondo", "Niebla")]
    datos = []
    for o in objetos:
        ev = o.evaluated_get(dg)
        d = ev.to_mesh()
        v = [o.matrix_world @ x.co for x in d.vertices]
        caras = [tuple(c.vertices) for c in d.polygons if c.area > 1e-10]
        ev.to_mesh_clear()
        if caras:
            datos.append((o.name, BVHTree.FromPolygons(v, caras), [sum((v[i] for i in c), Vector()) / len(c) for c in caras],
                          [normal([v[i] for i in c]) for c in caras], Vector(map(min, zip(*v))), Vector(map(max, zip(*v)))))
    malas = set()
    for a, _, centros, normales, a1, a2 in datos:
        for b, arbol, _, _, b1, b2 in datos:
            if a == b or tuple(sorted((a, b))) in malas or any(
                    a1[k] > b2[k] + margen or b1[k] > a2[k] + margen for k in range(3)):
                continue
            for c, n in zip(centros, normales):
                _, n2, _, _ = arbol.find_nearest(c, margen)
                if n2 and n.dot(n2) > 0.999:
                    malas.add(tuple(sorted((a, b))))
                    break
    return sorted(malas)


def _simular(cuadros):
    """Recorre los cuadros en orden: al reanudar se saltan los ya hechos y la física, sin esto, empezaría a medias."""
    esc, hay = bpy.context.scene, False
    if esc.rigidbody_world:
        esc.rigidbody_world.point_cache.frame_end, hay = cuadros, True
    for o in esc.objects:
        for m in o.modifiers:
            if m.type in ("CLOTH", "SOFT_BODY"):
                m.point_cache.frame_end, hay = cuadros, True
        hay = hay or bool(o.particle_systems)
    if hay:
        for c in range(1, cuadros + 1):
            esc.frame_set(c)
        esc.frame_set(1)


CODECS = {  # con fondo transparente, MP4 no sirve
    (".mp4", False): ["-c:v", "libx264", "-crf", "18", "-pix_fmt", "yuv420p"],
    (".mov", False): ["-c:v", "libx264", "-crf", "18", "-pix_fmt", "yuv420p"],
    (".mov", True): ["-c:v", "prores_ks", "-profile:v", "4444", "-pix_fmt", "yuva444p10le"],
    (".webm", True): ["-c:v", "libvpx-vp9", "-crf", "24", "-b:v", "0", "-pix_fmt", "yuva420p"],
}


def video(ruta, cuadros=96, fps=24, muestras=24, borrador=False, reanudar=False, sonido=None, transparente=False):
    """Video con ffmpeg: .mp4, o .mov/.webm si es `transparente`. `sonido`: archivo de audio; se corta al acabar la imagen.
    `borrador`: mitad de tamaño, 4 muestras y sin desenfoque de movimiento, para juzgar el ritmo.
    Los cuadros se guardan en `<nombre>_cuadros` hasta terminar: si se corta, repetir con `reanudar=True` y la misma
    escena (si se cambió algo, empezar de cero, o se mezclarán cuadros viejos y nuevos)."""
    ruta, esc = Path(ruta).resolve(), bpy.context.scene
    codec = CODECS.get((ruta.suffix.lower(), transparente))
    if not codec:
        raise ValueError("usar .mp4 o .mov; con fondo transparente, .mov o .webm")
    if not shutil.which("ffmpeg"):  # antes de calcular nada, no al final
        raise RuntimeError("Falta el programa ffmpeg: instalarlo (apt, brew o winget install ffmpeg) y repetir")
    if sonido and not Path(sonido).is_file():
        raise ValueError(f"No existe el sonido {sonido}")
    ruta.parent.mkdir(parents=True, exist_ok=True)
    carpeta, r = ruta.with_name(f"{ruta.stem}_cuadros"), esc.render
    carpeta.mkdir(exist_ok=True)
    datos = json.dumps([r.resolution_x, r.resolution_y, fps, muestras, borrador, transparente])
    ficha, hechos = carpeta / "ajustes.json", sorted(carpeta.glob("[0-9]*.png"))
    if reanudar and hechos:
        if not ficha.exists() or ficha.read_text() != datos:
            raise ValueError("Los cuadros guardados son de otro tamaño, fps o calidad: repetir sin reanudar")
        hechos = [max(hechos, key=lambda f: f.stat().st_mtime)]  # el último pudo quedar a medio escribir
    for f in hechos:
        f.unlink()
    ficha.write_text(datos)
    _motor(4 if borrador else muestras)
    antes = r.resolution_percentage, r.use_motion_blur, r.use_overwrite
    esc.frame_start, esc.frame_end, r.fps = 1, cuadros, fps
    r.filepath, r.use_overwrite = f"{carpeta}/", False
    if borrador:
        r.resolution_percentage, r.use_motion_blur = 50, False
    _simular(cuadros)
    try:
        with _sin_fondo(transparente):
            bpy.ops.render.render(animation=True)
    finally:
        r.resolution_percentage, r.use_motion_blur, r.use_overwrite = antes
    audio = ["-i", str(Path(sonido).resolve())] if sonido else []
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(fps), "-start_number", "1",
                    "-i", f"{carpeta}/%04d.png", *audio, "-frames:v", str(cuadros), "-t", str(cuadros / fps),
                    "-vf", "crop=trunc(iw/2)*2:trunc(ih/2)*2", *codec, str(ruta)], check=True)
    for f in [*carpeta.glob("[0-9]*.png"), ficha]:
        f.unlink()
    if not any(carpeta.iterdir()):
        carpeta.rmdir()
    return ruta


def masa(piezas, tipo=None):
    """Peso en kg de un sólido de build123d, de un objeto cerrado de la escena o de una lista. `tipo`: uno de DENSIDADES, o la
    densidad en kg/m3; en los objetos, si falta, el de su material. Supone la pieza maciza, tal como está modelada."""
    if isinstance(piezas, (list, tuple)):
        return sum(masa(p, tipo) for p in piezas)
    if isinstance(piezas, bpy.types.Object):
        volumen, abierta = _volumen(piezas)
        if abierta:
            raise ValueError(f"{piezas.name}: malla abierta, no tiene volumen")
        m = piezas.active_material
        tipo = tipo or (m.name.split(".")[0] if m else None)
    else:
        volumen = piezas.volume * 1e-9
    if not isinstance(tipo, (int, float)) and tipo not in DENSIDADES:
        raise ValueError(f"Falta el material ({tipo}): dar tipo= uno de {', '.join(DENSIDADES)}, o la densidad en kg/m3")
    return volumen * DENSIDADES.get(tipo, tipo)


def triangulos(objetos):
    dg = bpy.context.evaluated_depsgraph_get()
    total = 0
    for o in objetos:
        m = o.evaluated_get(dg).to_mesh()
        m.calc_loop_triangles()
        total += len(m.loop_triangles)
    return total


def _procedural(m):
    """Los programas de fuera solo entienden colores lisos e imágenes con UV: lo demás hay que hornearlo."""
    return bool(m and m.node_tree and "Principled BSDF" in m.node_tree.nodes and any(
        n.type in ("TEX_NOISE", "TEX_COORD", "NEW_GEOMETRY", "BUMP", "ATTRIBUTE") for n in m.node_tree.nodes))


@contextmanager
def _horneados(objetos, lado, carpeta, unidos):
    """Mientras dura, los materiales procedurales de `objetos` son imágenes con sus UV, en un atlas común de `lado` píxeles.
    `unidos`: brillo y metal en una sola imagen, como los quiere glTF. Al salir, todo vuelve a ser como era."""
    objetos = [o for o in objetos if o.type == "MESH" and any(_procedural(m) for m in o.data.materials)]
    if not objetos or not lado:
        yield
        return
    esc, capa = bpy.context.scene, bpy.context.view_layer
    antes = [(o, o.data) for o in objetos]
    motor = esc.render.engine, esc.cycles.samples, esc.cycles.device
    nuevos, imagenes, escondidos = {}, {}, [o for o in objetos if o.hide_render]
    _vetas()
    try:
        for o, d in antes:
            o.hide_render = False  # Blender se niega a hornear lo que no se ve
            o.data = d.copy()
            uv = o.data.uv_layers.new(name="Horneado")
            if uv is None:
                raise ValueError(f"{o.name}: tiene demasiadas capas UV")
            o.data.uv_layers.active = uv  # la de dibujar sigue siendo la suya: la usan las texturas que ya traía
            if not o.data.materials or None in o.data.materials[:]:
                for i in [i for i, m in enumerate(o.data.materials) if m is None]:
                    o.data.materials[i] = material()
            for i, m in enumerate(o.data.materials):
                if m not in nuevos:
                    nuevos[m], nombre = m.copy(), m.name
                    m.name += ".original"  # fuera debe llegar con su nombre
                    nuevos[m].name = nombre
                o.data.materials[i] = nuevos[m]
        bpy.ops.object.select_all(action="DESELECT")
        for o in objetos:
            o.select_set(True)
        capa.objects.active = objetos[0]
        bpy.ops.object.mode_set(mode="EDIT")
        bpy.ops.mesh.reveal()
        bpy.ops.mesh.select_all(action="SELECT")
        bpy.ops.uv.smart_project()  # reparte cada objeto por su cuenta, unos encima de otros
        bpy.ops.uv.select_all(action="SELECT")
        bpy.ops.uv.average_islands_scale()
        bpy.ops.uv.pack_islands(margin_method="FRACTION", margin=10 / lado, shape_method="AABB")
        bpy.ops.object.mode_set(mode="OBJECT")
        esc.render.engine, esc.cycles.samples, esc.cycles.device = "CYCLES", 1, _dispositivo()
        promedian = [o for o in objetos if any(n.type in ("AMBIENT_OCCLUSION", "BEVEL") for m in o.data.materials for n in m.node_tree.nodes)]
        grupos = [(g, n) for g, n in ((promedian, 16), ([o for o in objetos if o not in promedian], 1)) if g]
        cambia = {e.name for m in nuevos.values() if (p := m.node_tree.nodes.get("Principled BSDF")) for e in p.inputs if e.links}
        if unidos and cambia & {"Roughness", "Metallic"}:
            cambia |= {"Roughness", "Metallic"}
        salidas = {}
        for m in nuevos.values():
            a = m.node_tree
            destino, luz = a.nodes.new("ShaderNodeTexImage"), a.nodes.new("ShaderNodeEmission")
            a.nodes.active = destino
            fin = next(n for n in a.nodes if n.type == "OUTPUT_MATERIAL" and n.is_active_output)
            salidas[m] = destino, luz, fin.inputs["Surface"], fin.inputs["Surface"].links[0].from_socket
        for canal in ("Base Color", "Roughness", "Metallic", "Normal"):
            if canal not in cambia and canal != "Base Color":
                continue
            img = imagenes[canal] = bpy.data.images.new(f"horneado_{canal.split(' ')[0].lower()}", lado, lado)
            if canal != "Base Color":
                img.colorspace_settings.name = "Non-Color"
            for m, (destino, luz, superficie, original) in salidas.items():
                a, p = m.node_tree, m.node_tree.nodes.get("Principled BSDF")
                destino.image = img
                if canal == "Normal" or not p:
                    a.links.new(original, superficie)
                    continue
                e = p.inputs[canal]
                if e.links:
                    a.links.new(e.links[0].from_socket, luz.inputs["Color"])
                else:
                    for x in luz.inputs["Color"].links:
                        a.links.remove(x)
                    v = e.default_value
                    luz.inputs["Color"].default_value = (v, v, v, 1) if isinstance(v, float) else v
                a.links.new(luz.outputs[0], superficie)
            for grupo, esc.cycles.samples in grupos:
                bpy.ops.object.select_all(action="DESELECT")
                for o in grupo:
                    o.select_set(True)
                capa.objects.active = grupo[0]
                bpy.ops.object.bake(type="NORMAL" if canal == "Normal" else "EMIT", margin=4, use_clear=False)
        if unidos and "Metallic" in imagenes:
            px = {}
            for canal in ("Roughness", "Metallic"):
                px[canal] = np.empty(4 * lado * lado, np.float32)
                imagenes[canal].pixels.foreach_get(px[canal])
            junta = np.ones(4 * lado * lado, np.float32)
            junta[1::4], junta[2::4] = px["Roughness"][::4], px["Metallic"][::4]
            imagenes["Roughness"].pixels.foreach_set(junta)
        for canal, img in imagenes.items():
            img.filepath_raw, img.file_format = str(Path(carpeta) / f"{img.name}.png"), "PNG"
            img.save()
        for m, (destino, luz, superficie, original) in salidas.items():
            a, p = m.node_tree, m.node_tree.nodes.get("Principled BSDF")
            if not p:
                continue
            for e in p.inputs:
                if e.links and (e.name in imagenes or e.name == "Coat Weight"):
                    a.links.remove(e.links[0])
            for n in [n for n in a.nodes if n not in (p, superficie.node) and n.type != "VOLUME_ABSORPTION"]:
                a.nodes.remove(n)
            a.links.new(p.outputs[0], superficie)
            fotos = {}
            for canal, img in imagenes.items():
                if unidos and canal == "Metallic":
                    continue
                fotos[canal] = a.nodes.new("ShaderNodeTexImage")
                fotos[canal].image = img
            a.links.new(fotos["Base Color"].outputs[0], p.inputs["Base Color"])
            if unidos and "Metallic" in imagenes:
                partes = a.nodes.new("ShaderNodeSeparateColor")
                a.links.new(fotos["Roughness"].outputs[0], partes.inputs[0])
                a.links.new(partes.outputs[1], p.inputs["Roughness"])
                a.links.new(partes.outputs[2], p.inputs["Metallic"])
            else:
                for canal in {"Roughness", "Metallic"} & set(fotos):
                    a.links.new(fotos[canal].outputs[0], p.inputs[canal])
            if "Normal" in fotos:
                n = a.nodes.new("ShaderNodeNormalMap")
                a.links.new(fotos["Normal"].outputs[0], n.inputs["Color"])
                a.links.new(n.outputs[0], p.inputs["Normal"])
        for o in objetos:
            for nombre in [u.name for u in o.data.uv_layers if u.name != "Horneado"]:
                o.data.uv_layers.remove(o.data.uv_layers[nombre])
            o.data.update_tag()  # quitar una capa no avisa a Blender: seguiría exportando la vieja
        capa.update()
        yield
    finally:
        if bpy.context.object and bpy.context.object.mode != "OBJECT":
            bpy.ops.object.mode_set(mode="OBJECT")
        esc.render.engine, esc.cycles.samples, esc.cycles.device = motor
        for o, d in antes:
            copia, o.data = o.data, d
            if copia != d:
                bpy.data.meshes.remove(copia)
        for m, copia in nuevos.items():
            nombre = copia.name
            bpy.data.materials.remove(copia)
            m.name = nombre
        for o in escondidos:
            o.hide_render = True
        for img in imagenes.values():
            bpy.data.images.remove(img)


def _con_ejes(objetos):
    """`objetos` y lo que los mueve: ejes de giro, esqueletos y padres. Sin eso, fuera llegan quietos."""
    todos, faltan = {}, list(objetos)
    while faltan:
        o = faltan.pop()
        if o not in todos:
            todos[o] = True
            faltan += [x for x in (o.parent, *(m.object for m in o.modifiers if m.type == "ARMATURE")) if x]
    return list(todos)


@contextmanager
def _seleccion(objetos):
    """Selecciona `objetos` con lo que los mueve y ajusta la duración de la escena a su animación; da True si la hay."""
    esc, todos = bpy.context.scene, _con_ejes(objetos)
    antes = esc.frame_start, esc.frame_end
    bpy.ops.object.select_all(action="DESELECT")
    for o in todos:
        o.select_set(True)
    datos = [*todos, *(o.data.shape_keys for o in todos if o.type == "MESH" and o.data.shape_keys)]
    tramos = [d.animation_data.action.frame_range for d in datos if d.animation_data and d.animation_data.action]
    if tramos:
        esc.frame_start, esc.frame_end = int(min(a for a, _ in tramos)), math.ceil(max(b for _, b in tramos))
    try:
        yield bool(tramos)
    finally:
        esc.frame_start, esc.frame_end = antes


def exportar_juego(ruta, objetos, max_triangulos=10_000, texturas=1024):
    """GLB para Unity/Unreal/Godot/web, reducido al presupuesto. Devuelve los triángulos finales. Lleva la animación, los
    esqueletos y los gestos en un solo clip. Veta, desgaste y relieve viajan como imágenes de `texturas` píxeles de lado,
    compartidas por todos los objetos; 0 = solo colores lisos. Una pieza con gestos no se puede reducir ni conserva su bisel."""
    ruta = Path(ruta).resolve()
    ruta.parent.mkdir(parents=True, exist_ok=True)
    antes, reductores = triangulos(objetos), []
    gestos = any(o.type == "MESH" and o.data.shape_keys for o in objetos)
    if gestos and antes > max_triangulos:
        raise ValueError(f"{antes} triángulos y tiene gestos: reducir la malla antes de crearlos, o subir max_triangulos")
    try:
        if antes > max_triangulos:
            for o in objetos:
                d = o.modifiers.new("lod", "DECIMATE")
                d.ratio = max_triangulos / antes
                reductores.append((o, d))
            bpy.context.view_layer.update()
        final = triangulos(objetos)
        with tempfile.TemporaryDirectory() as tmp, _horneados(objetos, texturas, tmp, True), _seleccion(objetos) as animada:
            bpy.ops.export_scene.gltf(filepath=str(ruta), export_format="GLB", use_selection=True, export_apply=not gestos,
                                      export_animations=animada, export_animation_mode="SCENE", export_anim_scene_split_object=False)
    finally:
        for o, d in reductores:
            o.modifiers.remove(d)
    return final


# Formato que abre cada programa. Arnold y RenderMan son motores: entran por USD (Maya, Houdini).
PROGRAMAS = {
    "blender": "blend", "maya": "fbx", "3ds max": "fbx", "cinema 4d": "fbx", "unity": "fbx", "unreal": "fbx",
    "substance painter": "fbx", "zbrush": "obj", "houdini": "usdc", "arnold": "usdc", "renderman": "usdc",
    "solidworks": "step", "fusion 360": "step", "rhino": "step",
}


def exportar_para(programa, carpeta, nombre, objetos=None, solido=None, texturas=2048):
    """Archivo listo para abrir en `programa`. Los de CAD necesitan `solido` (build123d); el resto, `objetos`.
    `texturas`: como en `exportar_juego`. ZBrush (OBJ) recibe la forma y el color, sin animación."""
    ext = PROGRAMAS[programa.lower()]
    ruta = Path(carpeta).resolve() / f"{nombre}.{ext}"
    ruta.parent.mkdir(parents=True, exist_ok=True)
    if ext == "step":
        if solido is None:
            raise ValueError(f"{programa} necesita un sólido CAD exacto, no una malla: pasar solido=")
        if not cad.export_step(solido, str(ruta)):
            raise RuntimeError(f"No se pudo escribir {ruta}")
        return ruta
    if ext == "blend":
        guardar(ruta)
        return ruta
    if not objetos:
        raise ValueError(f"{programa} necesita objetos=")
    with tempfile.TemporaryDirectory() as tmp, _horneados(objetos, texturas, tmp, ext == "usdc"), _seleccion(objetos) as animada:
        if ext == "fbx":
            bpy.ops.export_scene.fbx(filepath=str(ruta), use_selection=True, path_mode="COPY", embed_textures=True,
                                     bake_anim=animada, bake_anim_use_all_actions=False, bake_anim_use_nla_strips=False)
        elif ext == "obj":
            bpy.ops.wm.obj_export(filepath=str(ruta), export_selected_objects=True, path_mode="COPY")
        else:
            bpy.ops.wm.usd_export(filepath=str(ruta), selected_objects_only=True, export_animation=animada)
    return ruta


UNIDADES = {"mm": 0.001, "cm": 0.01, "m": 1.0, "pulgada": 0.0254}


def _hojas(forma, sitio=None, tono=None):
    """[(pieza en su sitio, nombre, color)]: en un STEP, cada una guarda su posición respecto a su subconjunto."""
    tono = forma.color or tono
    if not forma.children:
        return [(sitio * forma if sitio else forma, forma.label, tono)]
    sitio = sitio * forma.location if sitio else forma.location
    return [h for hija in forma.children for h in _hojas(hija, sitio, tono)]


def importar(ruta, unidad="mm"):
    """Trae a la escena un modelo de otro programa. Devuelve los objetos nuevos; un STEP con varias piezas, una a una y con
    su nombre y color. `unidad` de los STL, que no la guardan: mm (lo habitual), cm, m o pulgada."""
    ruta, antes = Path(ruta).resolve(), set(bpy.data.objects)
    ext = ruta.suffix.lower()
    if unidad not in UNIDADES:
        raise ValueError(f"unidad debe ser una de {', '.join(UNIDADES)}")
    if ext in (".step", ".stp"):
        nuevos = []
        for h, nombre, tono in _hojas(cad.import_step(str(ruta))):
            if h.volume <= 0:  # ejes y croquis sueltos
                continue
            m = material("plastico" if tono else "metal")
            if tono:
                m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (*tuple(tono)[:3], 1)
            nuevos.append(pieza(re.sub(r"[/\\]", "_", nombre) or ruta.stem, h, m))
        if not nuevos:
            raise ValueError(f"{ruta.name} no tiene ningún sólido")
        return nuevos
    leer = {".fbx": bpy.ops.import_scene.fbx, ".glb": bpy.ops.import_scene.gltf, ".gltf": bpy.ops.import_scene.gltf,
            ".obj": bpy.ops.wm.obj_import, ".stl": bpy.ops.wm.stl_import, ".ply": bpy.ops.wm.ply_import,
            ".abc": bpy.ops.wm.alembic_import, ".usd": bpy.ops.wm.usd_import, ".usdc": bpy.ops.wm.usd_import,
            ".usda": bpy.ops.wm.usd_import, ".usdz": bpy.ops.wm.usd_import}
    if ext not in leer:
        raise ValueError(f"Formato no soportado: {ext}")
    leer[ext](filepath=str(ruta), **({"global_scale": UNIDADES[unidad]} if ext == ".stl" else {}))
    return [o for o in bpy.data.objects if o not in antes]


def guardar(ruta):
    """Guarda .blend para seguir editando a mano en Blender."""
    _vetas()
    bpy.ops.wm.save_as_mainfile(filepath=str(Path(ruta).resolve()))
