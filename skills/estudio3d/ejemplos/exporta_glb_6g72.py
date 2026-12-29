"""Pasa el motor.json de enciende_6g72.py a un .glb con una malla por pieza y su nombre, para visor_6g72.html.

Uso: python exporta_glb_6g72.py motor.json poses.json motor.glb
poses.json: {nombre o tipo: ...} sacado de la página: lista de [n, [matriz 4x4 por columnas, ...]], en el orden de `piezas`."""
import base64
import json
import sys

import numpy as np
import trimesh

VALVULAS = {"valvula": "Válvula", "muelle": "Muelle de válvula", "balancin": "Balancín", "taque": "Taqué hidráulico"}

# lo que es del banco de pruebas y no del motor
FUERA = {"resonador", "manguera_respiradero", "tubos_escape", "juntas_tubos_escape", "sondas_lambda", "manguera_aire", "abrazaderas_aire", "medidor_aire", "lineas_gasolina", "retorno_gasolina", "tuberias_gasolina", "abrazaderas_gasolina", "cable_positivo", "cable_negativo", "mazo",
         "soportes_motor", "soporte_motor", "soporte_caja", "tope_delantero", "tope_trasero", "gomas_motor", "tornillos_banco", "transistor", "pletina_transistor", "anticongelante",
         "campana_caja", "caja_cambios", "tapa_caja_cambios", "herrajes_caja", "tornillos_caja"}


def main(motor, poses, salida):
    piezas, poses = json.load(open(motor))["piezas"], json.load(open(poses))
    assert len(piezas) == len(poses)
    escena, cuenta = trimesh.Scene(), {}
    gira = np.array([[1, 0, 0, 0], [0, 0, 1, 0], [0, -1, 0, 0], [0, 0, 0, 1]], float) * [[.001], [.001], [.001], [1]]      # z arriba en mm a y arriba en metros
    for p, ms in zip(piezas, poses):
        if p.get("capa") == "banco" or p["tipo"] == "caja" or p.get("n") in FUERA:
            continue
        v = np.frombuffer(base64.b64decode(p["v"]), np.uint16).reshape(-1, 3) * p["paso"] + p["min"]
        f = np.frombuffer(base64.b64decode(p["f"]), np.uint16 if p["bits"] == 16 else np.uint32).reshape(-1, 3)
        titulo = p.get("t") or VALVULAS[p["tipo"]]
        m = trimesh.Trimesh(v, f, process=False)
        m.visual = trimesh.visual.TextureVisuals(material=trimesh.visual.material.PBRMaterial(baseColorFactor=[*bytes.fromhex(p["color"][1:]), 255], metallicFactor=.4, roughnessFactor=.5))
        geo = f"g{len(escena.geometry)}"
        escena.geometry[geo] = m
        for k in ms:
            cuenta[titulo] = i = cuenta.get(titulo, 0) + 1
            escena.graph.update(frame_to=titulo if i == 1 else f"{titulo} {i}", matrix=gira @ np.array(k).reshape(4, 4).T, geometry=geo)
    assert (np.abs(escena.extents - (0.75, 0.7, 0.7)) < 0.12).all(), f"el motor no mide lo que debe: {escena.extents}"
    for n in escena.graph.nodes_geometry:
        assert abs(np.linalg.det(escena.graph[n][0][:3, :3]) * 1e9 - 1) < 0.35, f"{n}: deformada"      # los muelles sí se comprimen
    datos = escena.export(file_type="glb", include_normals=False)
    open(salida, "wb").write(datos)
    print(len(escena.graph.nodes_geometry), "piezas", len(datos) / 1e6, "MB")


if __name__ == "__main__":
    main(*sys.argv[1:])
