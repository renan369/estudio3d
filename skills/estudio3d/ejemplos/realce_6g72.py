"""Deja las mallas de motor.json listas para verse reales: parte los cantos vivos y guarda la luz ambiente que llega a cada punto."""
import base64

import numpy as np
import trimesh
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components

RAYOS, LEJOS = 40, 130.0                   # rayos por punto y mm a partir de los que ya nada hace sombra


def lee(p):
    v = np.frombuffer(base64.b64decode(p["v"]), np.uint16).reshape(-1, 3) * p["paso"] + p["min"]
    return v, np.frombuffer(base64.b64decode(p["f"]), np.uint16 if p["bits"] == 16 else np.uint32).reshape(-1, 3).astype(np.int64)


def parte(v, f, angulo=33):
    """Repite los puntos de los cantos de más de `angulo` grados, para que cada cara tenga su propia normal."""
    m = trimesh.Trimesh(v, f, process=False)
    pares, canto = m.face_adjacency[m.face_adjacency_angles < np.radians(angulo)], m.face_adjacency_edges[m.face_adjacency_angles < np.radians(angulo)]
    esquina = lambda cara, punto: cara * 3 + np.argmax(f[cara] == punto[:, None], 1)
    a = np.concatenate([esquina(pares[:, 0], canto[:, k]) for k in (0, 1)])
    b = np.concatenate([esquina(pares[:, 1], canto[:, k]) for k in (0, 1)])
    n, grupo = connected_components(coo_matrix((np.ones(len(a), bool), (a, b)), (f.size, f.size)), False)
    nuevo = np.empty((n, 3))
    nuevo[grupo] = v[f.ravel()]
    return nuevo, grupo.reshape(-1, 3)


def guarda(p, v, f, luz=None):
    ancho = np.uint16 if len(v) < 65536 else np.uint32
    b64 = lambda x: base64.b64encode(x.tobytes()).decode()
    p.update(bits=ancho().itemsize * 8, v=b64(np.round((v - p["min"]) / p["paso"]).astype(np.uint16)), f=b64(f.astype(ancho)))
    if luz is not None:
        p["o"] = b64(np.round(luz * 255).astype(np.uint8))


def realza(piezas, media, blandas=("torsion", "cable"), claras=("aceite", "aceite_presion", "anticongelante"), solo=None):
    """solo: cuántas del principio se guardan; las demás solo dan sombra. media: matriz de la media vuelta que pone la segunda culata."""
    from embreex import rtcore_scene as rtcs
    from embreex.mesh_construction import TriangleMesh
    mallas = [parte(*lee(p)) for p in piezas]
    # solo hacen sombra, y la reciben, las que ya están en su sitio en el archivo
    puesta = [p["tipo"] not in blandas and p.get("n") not in claras and p["tipo"] in ("fija", "gira", "mariposa", "ventilador", "llave") and not p.get("local") for p in piezas]
    trozos = [v[f] for (v, f), s in zip(mallas, puesta) if s]
    trozos += [trimesh.transform_points(v[f].reshape(-1, 3), media).reshape(-1, 3, 3) for (v, f), s, p in zip(mallas, puesta, piezas) if s and p.get("dos")]
    escena = rtcs.EmbreeScene()
    TriangleMesh(escena, np.concatenate(trozos).astype(np.float32))
    k = np.arange(RAYOS) + .5
    alto, giro = np.sqrt(1 - k / RAYOS), k * np.pi * (3 - 5 ** .5)
    base = np.stack([np.sqrt(k / RAYOS) * np.cos(giro), np.sqrt(k / RAYOS) * np.sin(giro), alto], 1)      # reparto por coseno
    for p, (v, f), s in list(zip(piezas, mallas, puesta))[:solo]:
        luz = None
        if s:
            n = trimesh.Trimesh(v, f, process=False).vertex_normals
            t = np.cross(n, np.where(np.abs(n[:, :1]) > .8, (0, 1, 0), (1, 0, 0)))
            t /= np.linalg.norm(t, axis=1, keepdims=True) + 1e-12
            u, luz = np.cross(n, t), np.zeros(len(v))
            for x, y, z in base:
                d = t * x + u * y + n * z
                luz += escena.run((v + n * .5).astype(np.float32), d.astype(np.float32), dists=np.full(len(v), LEJOS, np.float32), query="OCCLUDED") < 0
            luz /= RAYOS
        guarda(p, v, f, luz)


if __name__ == "__main__":      # un cubo: 24 puntos, y una losa encima le tapa la cara de arriba
    q = lambda s, z: trimesh.creation.box(s).apply_translation((0, 0, z))
    v, f = parte(q((10, 10, 10), 0).vertices, q((10, 10, 10), 0).faces)
    assert len(v) == 24
    ps = []
    for n, m in (("cubo", q((10, 10, 10), 0)), ("losa", q((400, 400, 4), 9))):
        a, e = m.vertices.min(0), np.ptp(m.vertices, 0) / 65535
        guarda(p := dict(tipo="fija", n=n, min=a, paso=e), m.vertices, m.faces)
        ps.append(p)
    realza(ps, np.eye(4))
    v, _ = lee(ps[0])
    luz = np.frombuffer(base64.b64decode(ps[0]["o"]), np.uint8)
    tapada, suelta = luz[(v[:, 2] > 4.9)].min(), luz[v[:, 2] < -4.9].max()
    assert tapada < 30 and suelta == 255, (tapada, suelta)
    print("bien")
