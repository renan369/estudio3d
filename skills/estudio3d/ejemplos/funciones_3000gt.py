"""El cableado de `cables_3000gt` separado por función: encendido, luces, aire, audio, frenos... en vez de por zona del coche.

La función de cada conector se toma de su nombre en el manual; cuando sirve a varias, la principal. Cada tronco se abre en un cordón de color por función, y por qué troncos pasa cada una
es deducido: el camino más corto del conector principal de esa función a los demás. Los cordones no son cables contados: dentro van varios.
Los enchufes que comparten varias funciones (uniones entre arneses y bloque de conexiones) van aparte, en gris.

    ~/.venv3d/bin/python funciones_3000gt.py SALIDA [muestras] [vista ...]     # vistas: general, atras y f0, f1... (una por función); sin vistas, todas
    ~/.venv3d/bin/python funciones_3000gt.py SALIDA 3d                         # diseño de 3D Builds en SALIDA/project
"""
import re
import sys
from pathlib import Path

import cables_3000gt as m  # carga bpy antes que nada
import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components, dijkstra
from scipy.spatial import cKDTree

# función: (color, conector principal, los demás)
FUNCION = {
    "Arranque y carga": ("#ff2b2b", "+", "− 2 3 B-17 B-18 B-23 B-24 B-30 C-56 C-59 C-64"),
    "Motor, inyección y encendido": ("#19b7ff", "C-52", "A-16 A-17 A-18 A-20 B-02 B-05 B-07 B-08 B-09 B-10 B-14 B-15 B-21 B-22 B-29 B-34 B-35 B-38 B-40 B-41 C-44 C-53 C-54 C-55 E-31 F-16"),
    "Relojes y diagnóstico": ("#ff4fa3", "D-04", "A-14 A-24 A-56 B-01 B-06 B-36 B-37 C-79 D-03 D-05 D-09 D-28"),
    "Luces de fuera": ("#ffd21f", "C-10", "A-39 A-41 A-43 A-58 A-61 A-62 A-76 A-77 B-25 C-61 C-62 D-01 D-08 E-17 E-30 F-04 F-10 F-11 F-17 F-21 F-25 F-30"),
    "Luces de dentro": ("#fff3b0", "C-74", "A-40 A-73 C-35 C-67 D-11 D-14 D-17 D-20 D-40 E-02 E-05 E-07 E-09 E-25 F-08 F-22"),
    "Limpiaparabrisas": ("#2fe0c8", "C-11", "A-15 A-19 D-37 E-18 F-03 F-15"),
    "Aire y ventiladores": ("#7fb2ff", "C-49", "A-35 A-36 A-37 A-45 A-46 A-55 B-20 C-16 C-17 C-21 C-22 C-23 C-27 C-28 C-38 C-39 C-40 C-42 C-43 C-50 C-51 C-73 D-12 F-01"),
    "Radio y audio": ("#6a5cff", "D-47", "ANT DIN D-02 D-13 D-36 E-04 E-29 E-39 F-06 F-31 F-33 F-40 VO1"),
    "Frenos ABS": ("#ff7a1a", "E-12", "ABS A-12 A-29 A-64 A-65 A-68 E-16 E-19 F-09"),
    "Suspensión electrónica": ("#a7e34b", "F-12", "A-13 A-25 C-60 E-28 F-07 F-13 F-32"),
    "Bolsas de aire": ("#f4f4f0", "D-23", "A-38 A-63 C-86 D-24 D-26 VO4"),
    "Vidrios, seguros y alarma": ("#35d05a", "C-65", "A-26 A-27 A-66 C-12 C-58 C-66 C-72 D-39 E-03 E-06 E-08 E-10 E-11 E-15 E-21 E-22 E-23 E-33 E-34 E-35 E-37 E-38 F-23 F-24"),
    "Cinturones y asiento": ("#e8a0d8", "E-27", "AS1 AS2 AS3 AS4 AS5 AS6 AS7 AS8 AS9 C-08 C-09 D-21 D-33 E-14 E-20 E-24 E-26"),
    "Control de crucero": ("#c86bff", "C-37", "A-28 C-63 C-84 D-32 VO2"),
    "Bocina, tomas y luneta": ("#ff9d8a", "C-82", "A-47 A-48 A-49 A-50 D-18 D-19 D-30 D-31 F-02 F-05 VO3"),
    "Masas": ("#8a6a4a", None, "1 4 5 6 7 8 9 10 11"),      # cada una va a la chapa: no tienen conector principal
}
COMUN = "Uniones compartidas"
COMUNES = set("A-67 C-01 C-02 C-14 C-15 C-29 C-30 C-31 C-32 C-33 C-34 C-36 C-57 C-68 C-69 C-70 C-71 C-76 C-77 C-78 C-80 C-81 C-82 C-83 C-89 D-06 D-15 D-16 D-22 "
              "D-41 D-42 D-43 D-44 D-45 E-01 E-32 F-14 F-18 F-19 F-20 F-34 F-35".split())
DE = {c: f for f, (_, _, cs) in FUNCION.items() for c in cs.split()} | {h: f for f, (_, h, _) in FUNCION.items() if h and h not in COMUNES} | dict.fromkeys(COMUNES, COMUN)
UNEN = COMUNES  # los que juntan un arnés con otro
QUITA = set()   # códigos que solo sirven de camino: no se dibujan
GROSOR = 2.2    # radio de cada cordón, en mm


def red(trazos):
    """Puntos de todas las ramas y grafo entre ellos. Devuelve (puntos, rama de cada punto, primer punto de cada rama, grafo)."""
    P = np.vstack([t[2] for t in trazos])
    R = np.concatenate([np.full(len(t[2]), i) for i, t in enumerate(trazos)])
    ini = np.r_[0, np.cumsum([len(t[2]) for t in trazos])]
    e = [(a, a + 1, 1.0) for i in range(len(trazos)) for a in range(ini[i], ini[i + 1] - 1)]
    arnes = np.array([m.RAMAS[t[6]][0] for t in trazos])

    def cerca(a, si):
        q = np.flatnonzero(si[R])
        d = np.linalg.norm(P[q] - P[a], axis=1)
        return a, q[d.argmin()], d.min()

    for i, t in enumerate(trazos):
        for a in (ini[i], ini[i + 1] - 1):      # las ramas nacen en otra del mismo arnés
            otras = (arnes == arnes[i]) & (np.arange(len(trazos)) != i)
            if otras.any():
                a, b, d = cerca(a, otras)
                if d < 25:
                    e.append((a, b, 1.0))
        if (t[3] or "").rstrip("b") in UNEN:       # y los arneses se juntan en las uniones
            a, b, _ = cerca(ini[i + 1] - 1, arnes != arnes[i])
            e.append((a, b, 2.0))

    def grafo():
        i, j, w = map(np.array, zip(*e))
        return coo_matrix((np.linalg.norm(P[i] - P[j], axis=1) * w + .01, (i, j)), shape=(len(P),) * 2).tocsr()

    while True:     # lo que quede suelto, por el hueco más corto
        n, g = connected_components(grafo(), directed=False)
        if n == 1:
            return P, R, ini, grafo()
        suelto = g == np.bincount(g).argmin()
        d, j = cKDTree(P[~suelto]).query(P[suelto])
        e.append((np.flatnonzero(suelto)[d.argmin()], np.flatnonzero(~suelto)[j[d.argmin()]], 3.0))


def cadenas(pasos):
    """Tramos sin bifurcar de un conjunto de pares de puntos vecinos."""
    v = {}
    for a, b in pasos:
        v.setdefault(a, []).append(b)
        v.setdefault(b, []).append(a)
    falta = {frozenset(x) for x in pasos}
    for a in sorted(v, key=lambda x: len(v[x]) == 2):       # primero desde las puntas y los cruces
        for b in v[a]:
            if frozenset((a, b)) not in falta:
                continue
            c = [a, b]
            falta.discard(frozenset((a, b)))
            while len(v[c[-1]]) == 2:
                s = [x for x in v[c[-1]] if frozenset((c[-1], x)) in falta]
                if not s:
                    break
                falta.discard(frozenset((c[-1], s[0])))
                c.append(s[0])
            yield c


def separa(trazos):
    """Las mismas puntas, cada una con el nombre de su función, y los troncos abiertos en un cordón por función."""
    codigo = [(t[3] or "").rstrip("b") for t in trazos]
    assert not {c for c in codigo if c} - set(DE), {c for c in codigo if c} - set(DE)
    P, R, ini, G = red(trazos)
    marco = [m.marcos(t[2])[1:] for t in trazos]
    nuevos, usados = [], set()
    punta = [bool(c and t[4]) or t[5] == "masa" for c, t in zip(codigo, trazos)]
    for n, (f, (_, centro, _)) in enumerate(FUNCION.items()):
        if not centro:
            continue
        propias = [i for i, c in enumerate(codigo) if punta[i] and DE[c] == f]
        fin = ini[1:] - 1
        lejos, ant = dijkstra(G, directed=False, indices=fin[next(i for i, c in enumerate(codigo) if c == centro and punta[i])], return_predecessors=True)
        pasos = set()
        for i in propias:
            # el sensor de rueda ya sigue al enchufe del chasis, y los cables sueltos del radio van de punta a punta
            for b in (ini[i],) if trazos[i][5] not in ("sensor", "din", "antena") else ():
                assert np.isfinite(lejos[b]), codigo[i]
                while ant[b] >= 0:
                    a = ant[b]
                    if not (R[a] == R[b] and R[a] in propias):
                        pasos.add((min(a, b), max(a, b)))
                    b = a
        usados |= {R[a] for x in pasos for a in x}
        g = 2 * np.pi * n / (len(FUNCION) - 1)

        def lado(a):
            i = R[a]
            u, w = marco[i][0][a - ini[i]], marco[i][1][a - ini[i]]
            return P[a] + (u * np.cos(g) + w * np.sin(g)) * (0 if i in propias else max(trazos[i][1] - GROSOR, 2.5))

        for c in cadenas(pasos):
            q = np.array([lado(a) for a in c])
            if len(q) > 4:      # suaviza el salto de un tronco a otro; las puntas no se mueven
                for _ in range(3):
                    q[1:-1] = (q[:-2] + 2 * q[1:-1] + q[2:]) / 4
            if np.linalg.norm(np.diff(q, axis=0), axis=1).sum() > 5:       # más corto no se ve: lo tapa el grosor
                nuevos.append((f, GROSOR, m.suave(q, 9), None, 0, "enchufe", 0))
    salen = []
    for i, t in enumerate(trazos):
        if punta[i] and codigo[i] not in QUITA:
            f = DE[codigo[i]]
            salen.append((f, t[1], *t[2:]))
            m.RAMAS[t[6]] = (f, *m.RAMAS[t[6]][1:])
    return salen + nuevos


def prepara():
    """Cambia los arneses de `cables_3000gt` por las funciones; lo demás (mallas, escena, imágenes y 3D Builds) es lo mismo."""
    antes, rotula, motor, todos = m.comprueba, m.rotula, "Motor, inyección y encendido", []

    def comprueba(sal):
        chasis, mot, trazos, _ = antes(sal)
        t = separa(trazos)
        largo = {f: sum(np.linalg.norm(np.diff(x[2], axis=0), axis=1).sum() for x in t if x[0] == f) / 1000 for f in (*FUNCION, COMUN)}
        assert all(largo.values()), largo
        print("por función, en metros:", {f: round(float(v), 1) for f, v in largo.items()})
        todos[:] = t
        return chasis, mot, t, []

    def titulada(ruta, *a):
        """Los códigos y, arriba, solo la función que se ve."""
        rotula(ruta, *a)
        if not re.search(r"_f\d+$", ruta.stem):
            return
        f, tonos = list(FUNCION)[int(ruta.stem.split("_f")[1])], m.TONO
        m.TONO = {f: tonos[f]}
        m.leyenda(ruta.with_name(ruta.stem + "_codigos.png"), todos)
        m.TONO = tonos

    m.comprueba, m.rotula = comprueba, titulada
    m.TONO = {f: c for f, (c, _, _) in FUNCION.items()} | {COMUN: "#8b9098"}
    m.CABLES_MOTOR = {k: motor for k in m.CABLES_MOTOR}
    g = m.VISTAS["general"]
    m.VISTAS = {k: m.VISTAS[k] for k in ("general", "atras")} | {f"f{i}": (*g[:6], tuple(x for x in m.TONO if x != f) + (tuple(m.CABLES_MOTOR) if f != motor else ()), tuple(c for c, x in DE.items() if x == f)) for i, f in enumerate(FUNCION)}


def agrupa(carpeta):
    """En 3D Builds, un grupo por función (funda, cintas y enchufes), más el chasis, el motor y los aparatos: cada uno se aísla de un toque."""
    from builds3d import _nombre
    asm = carpeta / "main.asm.txt"
    usos = re.findall(r'use (\w+) = (\w+)\("(.+?)"\)', asm.read_text(encoding="utf-8"))
    de_motor = ("cables_de_inyector", "enchufes_de_inyector", "cables_de_bujia")
    grupos = {}
    for t in (*FUNCION, COMUN, "Motor del coche", "Chasis", "Aparatos", "Productos"):
        k = _nombre(t, set())
        es = lambda n: n.endswith("_" + k) or t == "Motor, inyección y encendido" and n in de_motor or t == "Motor del coche" and n.startswith(("motor_", "manguera")) or t == "Chasis" and n.startswith("chasis_") or n == k
        if l := [u for u in usos if es(u[0])]:
            grupos[k] = t, l
    assert sorted(u for _, l in grupos.values() for u in l) == sorted(usos)
    marco = lambda u: f"{u[0]}.{'base' if u[1] == 'part' else 'world'}"

    def escribe(ruta, titulo, piezas):
        """`piezas`: [(nombre, clase, archivo, marco)], todas fijas a la primera."""
        lineas = [f'  use {n} = {q}("{a}")' for n, q, a, _ in piezas] + [f"  joint une_{n} = fixed({piezas[0][3]}, {m_}, same_way: true)" for n, _, _, m_ in piezas[1:]]
        ruta.write_text(f'partdown 3\nassembly "{titulo}" {{\n' + "\n".join(lineas) + "\n}\n", encoding="utf-8")

    todo = []
    for k, (t, l) in grupos.items():
        if len(l) == 1:
            todo.append((*l[0], marco(l[0])))
            continue
        escribe(carpeta / f"grupo_{k}.asm.txt", t, [(*u, marco(u)) for u in l])
        todo.append((k, "assembly", f"grupo_{k}.asm", f"{k}.{marco(l[0])}"))
    escribe(asm, m.TITULO, todo)


def corre():
    prepara()
    if sys.argv[2:3] == ["3d"]:
        m.TONO |= {"Control del motor": m.TONO["Motor, inyección y encendido"], "Bujías": m.TONO["Motor, inyección y encendido"]}
    m.main(*sys.argv[1:])
    if sys.argv[2:3] == ["3d"]:
        agrupa(Path(sys.argv[1]) / "project")


if __name__ == "__main__":
    m.TITULO += " por función"
    corre()
