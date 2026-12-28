"""Cronómetro de estudio3d: qué es lo más lento, qué no escala y qué empeoró.

    python tiempos.py                  # mide todo y compara con la referencia de esta computadora
    python tiempos.py --solo caja      # solo las tareas cuyo nombre contiene ese texto
    python tiempos.py --guardar        # además, deja lo medido como nueva referencia
    python tiempos.py --perfil restar  # en qué funciones se va el tiempo de una tarea

Sale con código 1 si alguna tarea tarda más de 1,3 veces su referencia.
"""
import argparse
import contextlib
import cProfile
import json
import os
import pstats
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "estudio3d" / "scripts"))
import bpy  # noqa: F401  (debe cargarse antes que estudio3d)
import build123d as cad
import estudio3d as e

REFERENCIA = Path.home() / ".cache" / "estudio3d" / "tiempos.json"  # fuera del repositorio: depende de la máquina
LIMITE, MINIMO = 1.3, 0.02  # veces la referencia; segundos por debajo de los cuales solo hay ruido


def _cajas(n):
    return [e.caja(f"c{i}", (.5,) * 3, pos=(i % 30, i // 30, 0)) for i in range(n)]


def _fisica(n):
    cajas = _cajas(n)
    return lambda: [e.fisica(o) for o in cajas]


def _restar(n):
    c = e.caja("placa", (10, 10, .2), bisel=0)
    return lambda: [e.restar(c, e.cilindro("h", .2, 1, pos=(i % 10 - 4.5, i // 10 - 3, 0), bisel=0)) for i in range(n)]


def _pieza(n):
    s = cad.Box(60, 40, 10) - cad.GridLocations(9, 9, 6, 4) * cad.Cylinder(1.5, 20)
    return lambda: [e.pieza(f"p{i}", s) for i in range(n)]


def _superpuestas(n):
    for i in range(n):
        e.esfera(f"s{i}", .4, pos=(i * .9, 0, 0))
    return e.superpuestas


def _render(muestras):
    e.esfera("vidrio", .5, e.material("vidrio"), (0, 0, .5))
    e.caja("metal", mat=e.material("metal"), pos=(1.2, 0, .5))
    e.estudio()
    e.camara(tam=(480, 360))
    destino = tempfile.mkdtemp()
    return lambda: e.render(f"{destino}/r.png", muestras)


# nombre: (tamaño, preparar(n) -> función a cronometrar). Tras cada función nueva y lenta, añadir aquí su tarea.
TAREAS = {
    "caja": (150, lambda n: lambda: _cajas(n)),
    "cilindro": (150, lambda n: lambda: [e.cilindro(f"k{i}", pos=(i, 0, 0)) for i in range(n)]),
    "esfera": (150, lambda n: lambda: [e.esfera(f"s{i}", pos=(i, 0, 0)) for i in range(n)]),
    "torno": (40, lambda n: lambda: [e.torno(f"t{i}", [(0, 0), (.4, 0), (.5, .5), (0, 1)]) for i in range(n)]),
    "tubo": (40, lambda n: lambda: [e.tubo(f"u{i}", [(i, 0, 0, .1), (i, 0, 1, .1)]) for i in range(n)]),
    "material": (40, lambda n: lambda: [e.material("pintura", desgaste=.5, variacion=.3) for _ in range(n)]),
    "fisica": (150, _fisica),
    "restar": (12, _restar),
    "pieza": (5, _pieza),
    "superpuestas": (15, _superpuestas),
    "render": (16, _render),
}


@contextlib.contextmanager
def _callado():
    """Blender escribe por su cuenta en la salida del proceso y taparía la tabla."""
    sys.stdout.flush()
    copia, nada = os.dup(1), os.open(os.devnull, os.O_WRONLY)
    os.dup2(nada, 1)
    try:
        yield
    finally:
        os.dup2(copia, 1)
        os.close(copia)
        os.close(nada)


def medir(preparar, n, veces=3):
    """El menor de varios intentos: lo demás es ruido de la máquina."""
    mejor = float("inf")
    for _ in range(veces):
        e.nueva()
        f = preparar(n)
        inicio = time.perf_counter()
        f()
        mejor = min(mejor, time.perf_counter() - inicio)
    return mejor


def comparar(ahora, antes):
    """{tarea: veces la referencia} de las que empeoraron."""
    return {k: ahora[k] / antes[k] for k in ahora if k in antes and ahora[k] > max(MINIMO, LIMITE * antes[k])}


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("--solo", default="")
    a.add_argument("--guardar", action="store_true")
    a.add_argument("--perfil", choices=TAREAS)
    a = a.parse_args()
    if a.perfil:
        n, preparar = TAREAS[a.perfil]
        e.nueva()
        f, p = preparar(4 * n), cProfile.Profile()
        with _callado():
            p.runcall(f)
        pstats.Stats(p).sort_stats("tottime").print_stats(12)
        return 0
    tareas = {k: v for k, v in TAREAS.items() if a.solo in k}
    if not tareas:
        raise SystemExit(f"Ninguna tarea contiene {a.solo!r}: {', '.join(TAREAS)}")
    antes = json.loads(REFERENCIA.read_text()) if REFERENCIA.exists() else {}
    ahora, crece = {}, {}
    with _callado():
        medir(TAREAS["render"][1], 1, 1)  # calienta Cycles
        for k, (n, preparar) in tareas.items():
            chico, ahora[k] = medir(preparar, n), medir(preparar, 4 * n)
            crece[k] = ahora[k] / chico / 4
    peores = comparar(ahora, antes)
    print(f"\n{'TAREA':14}{'SEGUNDOS':>10}{'REFERENCIA':>12}{'ESCALA':>8}")
    for k in sorted(ahora, key=ahora.get, reverse=True):
        nota = f"  EMPEORÓ x{peores[k]:.1f}" if k in peores else ""
        nota += "  NO ESCALA" if crece[k] > 1.6 and ahora[k] > MINIMO else ""
        print(f"{k:14}{ahora[k]:10.3f}{antes.get(k, float('nan')):12.3f}{crece[k]:8.1f}{nota}")
    print("ESCALA: 1 = el doble de piezas tarda el doble; hacia 4 = el costo se dispara con la escena.")
    if a.guardar or not antes:
        REFERENCIA.parent.mkdir(parents=True, exist_ok=True)
        REFERENCIA.write_text(json.dumps({**antes, **ahora}, indent=1))
        print(f"Referencia guardada en {REFERENCIA}")
    return 1 if peores else 0


if __name__ == "__main__":
    # shortcut: la comprobación de la lógica va aquí mismo; pasarla a un archivo de pruebas si crece
    assert comparar({"a": 2, "b": 1, "c": .01, "d": 9}, {"a": 1, "b": 1, "c": .001}) == {"a": 2}
    sys.exit(main())
