"""Texturas, luces (HDRI) y modelos reales de Poly Haven (CC0: uso libre, también comercial).

Necesita red hacia api.polyhaven.com y dl.polyhaven.org. Guarda lo bajado en ~/.cache/estudio3d.
"""
import hashlib
import json
import math
import re
import urllib.request
from pathlib import Path

import bpy
import estudio3d as e

CACHE = Path.home() / ".cache" / "estudio3d"
TIPOS = {"textura": "textures", "luz": "hdris", "modelo": "models"}


def _pedir(url):
    if not url.startswith(("https://api.polyhaven.com/", "https://dl.polyhaven.org/")):
        raise ValueError(f"Dirección inesperada: {url}")
    with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "blender-python-client"}), timeout=60) as r:
        return r.read()


def _catalogo(tipo):
    return json.loads(_pedir(f"https://api.polyhaven.com/assets?type={TIPOS[tipo]}"))


def _archivos(ident):
    if not re.fullmatch(r"[A-Za-z0-9_-]+", ident):
        raise ValueError(f"Identificador inválido: {ident}")
    return json.loads(_pedir(f"https://api.polyhaven.com/files/{ident}"))


def _bajar(ident, info, nombre=None):
    """Descarga comprobando la suma; `nombre` conserva subcarpetas (los modelos las necesitan)."""
    base = (CACHE / ident).resolve()
    ruta = (base / (nombre or info["url"].rsplit("/", 1)[1])).resolve()
    if not ruta.is_relative_to(base):
        raise ValueError(f"Ruta fuera de la carpeta: {nombre}")
    if not (ruta.exists() and hashlib.md5(ruta.read_bytes()).hexdigest() == info["md5"]):
        datos = _pedir(info["url"])
        if hashlib.md5(datos).hexdigest() != info["md5"]:
            raise RuntimeError(f"Descarga dañada: {ruta.name}")
        ruta.parent.mkdir(parents=True, exist_ok=True)
        ruta.write_bytes(datos)
    return ruta


def buscar(tipo, palabras, cuantos=8):
    """[(id, nombre, medidas en m)] de más a menos popular. `tipo`: textura, luz o modelo. `palabras` en inglés."""
    hallados = []
    for ident, a in _catalogo(tipo).items():
        texto = " ".join([ident, a["name"], a.get("description", ""), *a["tags"], *a["categories"]]).lower()
        if all(p in texto for p in palabras.lower().split()):
            hallados.append((a.get("download_count", 0), ident, a["name"], [round(x / 1000, 2) for x in a.get("dimensions", [])]))
    return [x[1:] for x in sorted(hallados, reverse=True)[:cuantos]]


def textura(ident, resolucion="2k", tamano=None, relieve=0.5, giro=0, **ajustes):
    """Material fotográfico, a escala real y sin necesidad de UV. `tamano`: metros que cubre la imagen (por
    defecto, los medidos). `giro` en grados sobre Z, para orientar la veta. `ajustes`: entradas del Principled."""
    archivos = _archivos(ident)
    if "Diffuse" not in archivos:
        raise ValueError(f"{ident} no es una textura")
    ancho, alto = _catalogo("textura")[ident]["dimensions"]
    if abs(ancho / alto - 1) > 0.03:
        raise ValueError(f"{ident} no es cuadrada y saldría deformada: elegir otra")
    lado = tamano or ancho / 1000
    m = e.material("mate", **ajustes)
    nodos, enlaces = m.node_tree.nodes, m.node_tree.links
    p = nodos["Principled BSDF"]
    coord, mapa = nodos.new("ShaderNodeTexCoord"), nodos.new("ShaderNodeMapping")
    mapa.inputs["Scale"].default_value = (1 / lado,) * 3
    mapa.inputs["Rotation"].default_value = (0, 0, math.radians(giro))
    enlaces.new(coord.outputs["Object"], mapa.inputs["Vector"])
    # altura y no mapa de normales: este último solo es válido con UV
    for mapa_ph, entrada in (("Diffuse", "Base Color"), ("Rough", "Roughness"), ("Metal", "Metallic"), ("Displacement", None)):
        if mapa_ph not in archivos or entrada in ajustes:
            continue
        opciones = archivos[mapa_ph][resolucion]
        n = nodos.new("ShaderNodeTexImage")
        n.image = bpy.data.images.load(str(_bajar(ident, opciones.get("jpg") or opciones["png"])), check_existing=True)
        n.projection, n.projection_blend = "BOX", 0.2
        if mapa_ph != "Diffuse":
            n.image.colorspace_settings.name = "Non-Color"
        enlaces.new(mapa.outputs[0], n.inputs["Vector"])
        if entrada:
            enlaces.new(n.outputs["Color"], p.inputs[entrada])
        elif relieve:
            b = nodos.new("ShaderNodeBump")
            b.inputs["Strength"].default_value, b.inputs["Distance"].default_value = relieve, lado * 0.01
            enlaces.new(n.outputs["Color"], b.inputs["Height"])
            enlaces.new(b.outputs["Normal"], p.inputs["Normal"])
    m.name = ident
    return m


def luz(ident, resolucion="2k", giro=0, fuerza=1.0):
    """Ilumina con una foto de 360°. Con `estudio()`, llamarla después."""
    e.hdri(_bajar(ident, _archivos(ident)["hdri"][resolucion]["hdr"]), giro, fuerza)


def modelo(ident, resolucion="1k"):
    """Trae un modelo escaneado o modelado, con sus texturas y a tamaño real. Devuelve sus mallas."""
    g = _archivos(ident)["gltf"][resolucion]["gltf"]
    for nombre, info in g["include"].items():
        _bajar(ident, info, nombre)
    return [o for o in e.importar(_bajar(ident, g)) if o.type == "MESH"]
