"""Estudio 3D por código. Blender (bpy) para imagen, animación y juegos; build123d para piezas.

Unidades: metros en la escena, milímetros en el CAD (`pieza` convierte). Z es arriba.
"""
import math
import subprocess
import tempfile
from pathlib import Path

import bpy
import build123d as cad
from mathutils import Vector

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


def material(tipo="plastico", tono="#cccccc", relieve=0.0, grano=40.0, textura=None, **ajustes):
    """Material PBR. `relieve` (0-1) añade textura procedural; `textura` es una imagen (requiere UV).

    `ajustes` pisa cualquier entrada del Principled: material("metal", **{"Roughness": 0.5}).
    El relieve procedural solo se ve en render; no viaja al exportar GLB.
    """
    m = bpy.data.materials.new(tipo)
    nodos, enlaces = m.node_tree.nodes, m.node_tree.links
    p = nodos["Principled BSDF"]
    p.inputs["Base Color"].default_value = color(tono)
    if tipo == "luz":
        p.inputs["Emission Color"].default_value = color(tono)
    for k, v in {**MATERIALES[tipo], **ajustes}.items():
        p.inputs[k].default_value = v
    if textura:
        img = nodos.new("ShaderNodeTexImage")
        img.image = bpy.data.images.load(str(Path(textura).resolve()))
        enlaces.new(img.outputs["Color"], p.inputs["Base Color"])
    if relieve:
        ruido, bump = nodos.new("ShaderNodeTexNoise"), nodos.new("ShaderNodeBump")
        ruido.inputs["Scale"].default_value = grano
        bump.inputs["Strength"].default_value = relieve
        enlaces.new(ruido.outputs[0], bump.inputs["Height"])
        enlaces.new(bump.outputs["Normal"], p.inputs["Normal"])
    return m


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
        bpy.ops.object.shade_smooth_by_angle(angle=math.radians(40))
    return o


def caja(nombre, medidas=(1, 1, 1), mat=None, pos=(0, 0, 0), rot=(0, 0, 0), bisel=0.02):
    bpy.ops.mesh.primitive_cube_add(size=1)
    bpy.context.object.scale = medidas
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    return _listo(nombre, mat, pos, rot, bisel)


def esfera(nombre, radio=0.5, mat=None, pos=(0, 0, 0), rot=(0, 0, 0), detalle=64):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=radio, segments=detalle, ring_count=detalle // 2)
    return _listo(nombre, mat, pos, rot)


def cilindro(nombre, radio=0.5, alto=1, mat=None, pos=(0, 0, 0), rot=(0, 0, 0), bisel=0.02,
             lados=64, radio_sup=None):
    """`lados` bajo = prisma; `radio_sup` distinto = cono."""
    bpy.ops.mesh.primitive_cone_add(vertices=lados, radius1=radio, depth=alto,
                                    radius2=radio if radio_sup is None else radio_sup)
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
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.mesh.remove_doubles(threshold=1e-6)  # une los puntos con radio 0
    bpy.ops.mesh.normals_make_consistent(inside=False)
    bpy.ops.object.mode_set(mode="OBJECT")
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
    o = bpy.data.objects.new(nombre, d)
    bpy.context.collection.objects.link(o)
    _activar(o)
    bpy.ops.object.convert(target="MESH")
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
    return _listo(nombre, mat, pos, rot)


def _activar(o):
    bpy.ops.object.select_all(action="DESELECT")
    o.select_set(True)
    bpy.context.view_layer.objects.active = o


def _booleana(o, otro, operacion):
    m = o.modifiers.new(operacion, "BOOLEAN")
    m.operation, m.solver, m.object = operacion, "EXACT", otro
    _activar(o)
    for nombre in [x.name for x in o.modifiers]:  # en orden, para respetar biseles previos
        bpy.ops.object.modifier_apply(modifier=nombre)
    bpy.data.objects.remove(otro)
    return o


def restar(o, herramienta):
    """Perfora `o` con `herramienta` (que desaparece)."""
    return _booleana(o, herramienta, "DIFFERENCE")


def unir(o, otro):
    return _booleana(o, otro, "UNION")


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
    return _listo(nombre, mat, pos, rot)


# ---------- luz y cámara ----------

def limites(objetos=None):
    """(mínimo, máximo) en el mundo, con modificadores aplicados."""
    dg = bpy.context.evaluated_depsgraph_get()
    objetos = objetos or [o for o in bpy.context.scene.objects if o.type == "MESH" and o.name not in ("Fondo", "Niebla")]
    if not objetos:
        raise ValueError("No hay objetos en la escena")
    puntos = [o.matrix_world @ Vector(c) for o in (x.evaluated_get(dg) for x in objetos) for c in o.bound_box]
    return (Vector(map(min, zip(*puntos))), Vector(map(max, zip(*puntos))))


def _mirar(o, objetivo):
    o.rotation_euler = (Vector(objetivo) - o.location).to_track_quat("-Z", "Y").to_euler()


def estudio(fondo="#d9d9dc", intensidad=1.0, ambiente=0.35, contraluz="#ffffff"):
    """Fondo infinito + luz principal, relleno y contraluz, a la escala de lo que haya en escena."""
    a, b = limites()
    centro, r = (a + b) / 2, (b - a).length / 2
    # suelo que sube en curva por detrás (+Y)
    perfil = [(-40 * r, 0), (8 * r, 0)]
    perfil += [(8 * r + 4 * r * math.sin(t), 4 * r * (1 - math.cos(t)))
               for t in (math.pi / 2 * i / 16 for i in range(1, 17))] + [(12 * r, 40 * r)]
    v = [(centro.x + x * 60 * r, centro.y + y, a.z + z) for y, z in perfil for x in (-1, 1)]
    malla("Fondo", v, [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(len(perfil) - 1)],
          material("mate", fondo), suave=True)
    for nombre, pos, tam, watts, tono in (
            ("Principal", (-2.5, -2.5, 3.5), 2.0, 170, "#fff4e6"),
            ("Relleno", (3.5, -2.0, 1.5), 3.0, 50, "#e6f0ff"),
            ("Contraluz", (1.5, 3.0, 3.5), 1.5, 150, contraluz)):
        d = bpy.data.lights.new(nombre, "AREA")
        d.size, d.color = tam * r, color(tono)[:3]
        d.energy = watts * intensidad * r * r  # la luz cae con el cuadrado de la distancia
        o = bpy.data.objects.new(nombre, d)
        bpy.context.collection.objects.link(o)
        o.location = centro + Vector(pos) * r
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
    ang = 2 * math.atan(d.sensor_width / 2 / lente * min(1, min(tam) / tam[0]))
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
    """animar(o, "location", {1: (0,0,0), 48: (2,0,0)}). Rotación en grados. curva: BEZIER o LINEAR."""
    bpy.context.preferences.edit.keyframe_new_interpolation_type = curva
    for cuadro, valor in claves.items():
        if propiedad == "rotation_euler":
            valor = [math.radians(x) for x in valor]
        setattr(o, propiedad, valor)
        o.keyframe_insert(propiedad, frame=cuadro)


def girar(objetos, cuadros=96):
    """Vuelta completa en bucle (presentación de producto) alrededor del centro del conjunto."""
    a, b = limites(objetos)
    eje = bpy.data.objects.new("Eje", None)
    bpy.context.collection.objects.link(eje)
    eje.location = (a + b) / 2
    bpy.context.view_layer.update()
    for o in objetos:
        o.parent = eje
        o.matrix_parent_inverse = eje.matrix_world.inverted()
    animar(eje, "rotation_euler", {1: (0, 0, 0), cuadros + 1: (0, 0, 360)}, "LINEAR")
    return eje


def fisica(o, activo=True, masa=1.0, rebote=0.3):
    """Cuerpo rígido: cae y choca. Usar activo=False en suelos y obstáculos."""
    _activar(o)
    bpy.ops.rigidbody.object_add(type="ACTIVE" if activo else "PASSIVE")
    o.rigid_body.mass, o.rigid_body.restitution = masa, rebote
    o.rigid_body.collision_shape = "CONVEX_HULL" if activo else "MESH"


# ---------- salida ----------

def _motor(muestras):
    esc = bpy.context.scene
    esc.render.engine = "CYCLES"
    esc.cycles.device, esc.cycles.samples, esc.cycles.use_denoising = "CPU", muestras, True
    esc.render.use_persistent_data = True
    esc.render.image_settings.file_format = "PNG"
    esc.view_settings.view_transform = "AgX"
    esc.view_settings.look = "AgX - Medium High Contrast"


def render(ruta, muestras=96):
    """PNG con trazado de rayos. 24 muestras para borrador, 96 normal, 512 final."""
    ruta = Path(ruta).resolve()
    ruta.parent.mkdir(parents=True, exist_ok=True)
    _motor(muestras)
    bpy.context.scene.render.filepath = str(ruta)
    bpy.ops.render.render(write_still=True)
    return ruta


def video(ruta, cuadros=96, fps=24, muestras=24):
    """MP4 (requiere ffmpeg)."""
    ruta, esc = Path(ruta).resolve(), bpy.context.scene
    ruta.parent.mkdir(parents=True, exist_ok=True)
    _motor(muestras)
    esc.frame_start, esc.frame_end, esc.render.fps = 1, cuadros, fps
    if esc.rigidbody_world:
        esc.rigidbody_world.point_cache.frame_end = cuadros
    with tempfile.TemporaryDirectory() as tmp:
        esc.render.filepath = f"{tmp}/"
        bpy.ops.render.render(animation=True)
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(fps), "-i", f"{tmp}/%04d.png",
                        "-c:v", "libx264", "-crf", "18", "-pix_fmt", "yuv420p", str(ruta)], check=True)
    return ruta


def triangulos(objetos):
    dg = bpy.context.evaluated_depsgraph_get()
    total = 0
    for o in objetos:
        m = o.evaluated_get(dg).to_mesh()
        m.calc_loop_triangles()
        total += len(m.loop_triangles)
    return total


def exportar_juego(ruta, objetos, max_triangulos=10_000):
    """GLB para Unity/Unreal/Godot/web, reducido al presupuesto. Devuelve los triángulos finales."""
    ruta = Path(ruta).resolve()
    ruta.parent.mkdir(parents=True, exist_ok=True)
    antes, reductores = triangulos(objetos), []
    try:
        if antes > max_triangulos:
            for o in objetos:
                d = o.modifiers.new("lod", "DECIMATE")
                d.ratio = max_triangulos / antes
                reductores.append((o, d))
            bpy.context.view_layer.update()
        final = triangulos(objetos)
        bpy.ops.object.select_all(action="DESELECT")
        for o in objetos:
            o.select_set(True)
        bpy.ops.export_scene.gltf(filepath=str(ruta), export_format="GLB", use_selection=True, export_apply=True)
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


def exportar_para(programa, carpeta, nombre, objetos=None, solido=None):
    """Archivo listo para abrir en `programa`. Los de CAD necesitan `solido` (build123d); el resto, `objetos`."""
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
    bpy.ops.object.select_all(action="DESELECT")
    for o in objetos:
        o.select_set(True)
    if ext == "fbx":
        bpy.ops.export_scene.fbx(filepath=str(ruta), use_selection=True, path_mode="COPY", embed_textures=True)
    elif ext == "obj":
        bpy.ops.wm.obj_export(filepath=str(ruta), export_selected_objects=True)
    else:
        bpy.ops.wm.usd_export(filepath=str(ruta), selected_objects_only=True, export_animation=True)
    return ruta


def importar(ruta):
    """Trae a la escena un modelo de otro programa. Devuelve los objetos nuevos."""
    ruta, antes = Path(ruta).resolve(), set(bpy.data.objects)
    ext = ruta.suffix.lower()
    if ext in (".step", ".stp"):
        return [pieza(ruta.stem, cad.import_step(str(ruta)))]
    leer = {".fbx": bpy.ops.import_scene.fbx, ".glb": bpy.ops.import_scene.gltf, ".gltf": bpy.ops.import_scene.gltf,
            ".obj": bpy.ops.wm.obj_import, ".stl": bpy.ops.wm.stl_import, ".ply": bpy.ops.wm.ply_import,
            ".abc": bpy.ops.wm.alembic_import, ".usd": bpy.ops.wm.usd_import, ".usdc": bpy.ops.wm.usd_import,
            ".usda": bpy.ops.wm.usd_import, ".usdz": bpy.ops.wm.usd_import}
    if ext not in leer:
        raise ValueError(f"Formato no soportado: {ext}")
    leer[ext](filepath=str(ruta))
    return [o for o in bpy.data.objects if o not in antes]


def guardar(ruta):
    """Guarda .blend para seguir editando a mano en Blender."""
    bpy.ops.wm.save_as_mainfile(filepath=str(Path(ruta).resolve()))
