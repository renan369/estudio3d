"""Aprieta las mallas de motor.json, mejoras.json, carro.json o caja.json para la página: la misma forma en menos bytes.

Uso: python aprieta_6g72.py entrada.json salida.json      # sin argumentos, se comprueba solo
Cada pieza cambia v, f y o por `z`: números de largo variable en base64. Los triángulos van en orden de vecindad y cada punto se guarda como la diferencia
con el anterior; la rejilla pasa a REJA mm, más fina que cualquier medida del modelo. Lo abre `abre` de pagina_6g72.html."""
import base64
import json
import sys
from pathlib import Path

import numpy as np

REJA = .02


def numeros(a):
    """Enteros con signo a bytes: 7 bits por byte, y el octavo dice si sigue."""
    a = np.asarray(a, np.int64).ravel()
    a = np.where(a < 0, -2 * a - 1, 2 * a)
    n = 1 + (a >= 1 << 7) + (a >= 1 << 14) + (a >= 1 << 21)
    assert not len(a) or a.max() < 1 << 28
    p = np.cumsum(n) - n
    b = np.zeros(n.sum(), np.uint8)
    for k in range(4):
        m = n > k
        b[p[m] + k] = a[m] >> 7 * k & 127 | (n[m] > k + 1) << 7
    return b


def aprieta(p):
    lee = lambda k, t: np.frombuffer(base64.b64decode(p.pop(k)), t).astype(np.int64)
    v, f = lee("v", np.uint16).reshape(-1, 3), lee("f", np.uint16 if p["bits"] == 16 else np.uint32).reshape(-1, 3)
    o = lee("o", np.uint8) if p.get("o") else None
    c, k = v[f].mean(1).astype(np.int64) >> 6, np.zeros(len(f), np.int64)      # curva Z: los triángulos vecinos quedan juntos
    for b in range(10):
        for e in range(3):
            k |= (c[:, e] >> b & 1) << 3 * b + e
    q = f[np.argsort(k, kind="stable")].ravel()
    u, i = np.unique(q, return_index=True)
    orden = u[np.argsort(i)]
    nuevo = np.empty(len(v), np.int64)
    nuevo[orden] = np.arange(len(orden))
    q, v = nuevo[q], v[orden]
    reja = np.maximum(1, np.floor(REJA / np.maximum(p["paso"], 1e-9))).clip(max=256).astype(np.int64)
    v = np.minimum(np.round(v / reja), 65535 // reja).astype(np.int64)
    alto = np.r_[0, np.maximum.accumulate(q)[:-1] + 1]                         # casi todos los índices son «uno nuevo» o uno reciente
    partes = [numeros(alto - q), numeros(np.diff(v, axis=0, prepend=np.zeros((1, 3), np.int64)))]
    if o is not None:
        partes.append(numeros(np.diff(o[orden], prepend=0)))
    p.pop("bits")
    p.update(z=base64.b64encode(np.concatenate(partes).tobytes()).decode(), nv=len(v), nf=len(f), reja=reja.tolist(), luz=int(o is not None))
    return p


def abre(p):
    """Lo mismo que hace la página: (puntos en enteros de 16 bits, triángulos, luz)."""
    b, x, k, L = np.frombuffer(base64.b64decode(p["z"]), np.uint8), 0, 0, []
    for y in b.tolist():
        x |= (y & 127) << k
        k += 7
        if y < 128:
            L.append(-(x + 1 >> 1) if x & 1 else x >> 1)
            x = k = 0
    nf, nv = p["nf"], p["nv"]
    f, alto = [], 0
    for d in L[:nf * 3]:
        f.append(alto - d)
        alto = max(alto, alto - d + 1)
    v = np.cumsum(np.array(L[nf * 3:nf * 3 + nv * 3]).reshape(-1, 3), 0) * p["reja"]
    return v, np.array(f).reshape(-1, 3), np.cumsum(L[nf * 3 + nv * 3:])


def prueba():
    r = np.random.default_rng(3)
    v, f = r.integers(0, 65536, (900, 3)), r.integers(0, 900, (2000, 3))
    f = f[(f[:, 0] != f[:, 1]) & (f[:, 1] != f[:, 2]) & (f[:, 0] != f[:, 2])]
    o, b64 = r.integers(0, 256, 900), lambda x, t: base64.b64encode(x.astype(t).tobytes()).decode()
    p = aprieta(dict(v=b64(v, np.uint16), f=b64(f, np.uint16), o=b64(o, np.uint8), bits=16, paso=[.001, .03, .0001]))
    a, g, l = abre(p)
    junto = lambda v, f, o: sorted((*v[t].ravel().tolist(), *o[t].tolist()) for t in f)
    reja = np.array(p["reja"])
    assert reja.tolist() == [20, 1, 200] and a.max() <= 65535
    assert junto(a // reja, g, l) == junto(np.minimum(np.round(v / reja), 65535 // reja).astype(int), f, o)
    print("bien")


if __name__ == "__main__":
    if len(sys.argv) < 3:
        prueba()
    else:
        D = json.load(open(sys.argv[1]))
        texto = lambda x: json.dumps(x, separators=(",", ":"), ensure_ascii=False)
        L = [texto(aprieta(p)) for p in D.pop("piezas")]
        Path(sys.argv[2]).write_text(texto(D)[:-1] + ',"piezas":[\n' + ",\n".join(L) + "\n]}\n")     # una pieza por renglón: la página lo monta según llega
        print(Path(sys.argv[1]).name, *(f"{Path(q).stat().st_size / 1e6:.2f} MB" for q in sys.argv[1:3]))
