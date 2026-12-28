"""Humo, fuego y agua con numpy y scipy. Lo usa `movimiento`; el simulador de Blender (Mantaflow) no arranca en `bpy`.

Trabaja en celdas: `h` es su lado en metros y las velocidades van en m/s sobre las caras (malla MAC). shortcut: sin
viscosidad, tensión superficial ni burbujas; vale para verse bien, no para calcular caudales o incendios reales.
"""
import numpy as np
from scipy import ndimage, sparse
from scipy.fft import dstn, idstn
from scipy.sparse.linalg import LinearOperator, cg

G = 9.81
CARAS = np.eye(3, dtype=int)
EMPUJE = 0.15  # más alto conserva mejor el volumen, pero agita el agua en reposo


def _tomar(campo, puntos):
    return ndimage.map_coordinates(campo, puntos, order=1, mode="nearest", prefilter=False)


def _tapar(vel, solido):
    """Nada atraviesa las celdas sólidas."""
    for k, v in enumerate(vel):
        for lado in (0, 1):
            cara = [slice(None)] * 3
            cara[k] = slice(lado, v.shape[k] - 1 + lado)
            v[tuple(cara)][solido] = 0


def _divergencia(vel):
    return sum(np.diff(v, axis=k) for k, v in enumerate(vel))


class Gas:
    """Aire con humo y calor, abierto por todos los lados."""

    def __init__(self, forma, h, flotacion=6.0, remolinos=0.4, disipa=0.25, vida_llama=0.45, viento=0.6):
        self.h, self.flotacion, self.remolinos, self.disipa, self.vida = h, flotacion, remolinos, disipa, vida_llama
        self.viento = viento
        self.vel = [np.zeros(np.array(forma) + c, np.float32) for c in CARAS]
        self.humo, self.calor, self.llama = (np.zeros(forma, np.float32) for _ in range(3))
        self.solido = np.zeros(forma, bool)
        self.azar = np.random.default_rng(0)
        ejes = [2 - 2 * np.cos(np.pi * np.arange(1, n + 1) / n) for n in forma]
        self.modos = (ejes[0][:, None, None] + ejes[1][None, :, None] + ejes[2]).astype(np.float32)
        self.rejillas = [np.indices(np.array(forma) + c, dtype=np.float32) for c in CARAS]
        self.centros = np.indices(forma, dtype=np.float32)

    def _velocidad(self, puntos, cara):
        """Velocidad en los puntos (índices de la malla de `cara`; None = centros de celda)."""
        salida = []
        for k, v in enumerate(self.vel):
            if k == cara:
                salida.append(_tomar(v, puntos))
                continue
            p = puntos.copy()
            p[k] += 0.5
            if cara is not None:
                p[cara] -= 0.5
            salida.append(_tomar(v, p))
        return np.stack(salida)

    def _origen(self, rejilla, cara, paso):
        """De dónde viene lo que llega a cada punto (retroceso de segundo orden)."""
        medio = rejilla - 0.5 * paso * self._velocidad(rejilla, cara)
        return rejilla - paso * self._velocidad(medio, cara)

    def _proyectar(self):
        for _ in range(3 if self.solido.any() else 1):
            _tapar(self.vel, self.solido)
            p = -idstn(dstn(_divergencia(self.vel), type=2, workers=-1) / self.modos, type=2, workers=-1)
            for k, v in enumerate(self.vel):
                # presión cero en la pared misma: la celda de fuera vale lo contrario que la de dentro
                v -= np.diff(p, axis=k, prepend=-p.take([0], k), append=-p.take([-1], k))
        _tapar(self.vel, self.solido)

    def _remolinar(self, dt):
        """Devuelve los remolinos pequeños que la malla borra."""
        c = [(v[tuple(slice(1, None) if j == k else slice(None) for j in range(3))]
              + v[tuple(slice(None, -1) if j == k else slice(None) for j in range(3))]) / 2 for k, v in enumerate(self.vel)]
        d = [np.gradient(x) for x in c]
        w = np.stack([d[2][1] - d[1][2], d[0][2] - d[2][0], d[1][0] - d[0][1]])
        n = np.stack(np.gradient(np.sqrt((w ** 2).sum(0))))
        n /= np.sqrt((n ** 2).sum(0)) + 1e-5
        f = self.remolinos * dt * 10 * np.cross(n, w, axis=0)
        for k, v in enumerate(self.vel):
            dentro = tuple(slice(1, -1) if j == k else slice(None) for j in range(3))
            a, b = (tuple(s if j == k else slice(None) for j in range(3)) for s in (slice(1, None), slice(None, -1)))
            v[dentro] += (f[k][a] + f[k][b]) / 2

    def paso(self, dt, fuente, solido=None, llama=False):
        if solido is not None:
            self.solido = solido
        if fuente.any():
            ruido = 0.7 + 0.6 * self.azar.random(int(fuente.sum()), dtype=np.float32)  # sin esto sube como una columna lisa
            self.humo[fuente] = np.maximum(self.humo[fuente], (0.35 if llama else 1.0) * ruido)
            self.calor[fuente] = ruido
            if llama:
                self.llama[fuente] = ruido
        empuje = dt * self.flotacion * self.calor
        self.vel[2][:, :, 1:-1] += (empuje[:, :, 1:] + empuje[:, :, :-1]) / 2
        if self.remolinos:
            self._remolinar(dt)
            for k in (0, 1):  # aire inquieto: sin esto la llama y el humo suben rectos
                soplo = ndimage.gaussian_filter(self.azar.standard_normal(self.calor.shape, np.float32), 2) * 11  # ~1 de media
                soplo *= dt * self.viento * self.flotacion * self.calor
                corte = tuple(slice(1, None) if j == k else slice(None) for j in range(3))
                self.vel[k][corte] += soplo
        self._proyectar()
        s = dt / self.h
        origen = self._origen(self.centros, None, s)
        campos = [_tomar(c, origen) for c in (self.humo, self.calor, self.llama)]
        self.vel = [_tomar(v, self._origen(r, k, s)) for k, (v, r) in enumerate(zip(self.vel, self.rejillas))]
        self._proyectar()
        self.humo, self.calor = campos[0] * np.exp(-self.disipa * dt), campos[1] * np.exp(-0.9 * dt)
        self.llama = np.maximum(0, campos[2] - dt / self.vida * (0.4 + campos[2]))
        for c in (self.humo, self.calor, self.llama):
            c[self.solido] = 0


class Agua:
    """Partículas que llevan la velocidad y una malla que impide que el agua se comprima (FLIP), en una caja cerrada."""

    def __init__(self, forma, h, solido=None, flip=0.95):
        self.forma, self.h, self.flip = tuple(forma), h, flip
        self.solido = np.zeros(forma, bool) if solido is None else solido
        self.p, self.v = np.zeros((0, 3), np.float32), np.zeros((0, 3), np.float32)  # posición en celdas
        self.azar = np.random.default_rng(0)

    def llenar(self, celdas, velocidad=(0, 0, 0)):
        """Pone agua en las celdas indicadas que estén vacías: 8 partículas en cada una."""
        c = np.argwhere(celdas & ~self.solido & (self._cuenta() < 4))
        esquinas = np.indices((2, 2, 2)).reshape(3, -1).T / 2
        p = (c[:, None] + esquinas + 0.5 * self.azar.random((len(c), 8, 3))).reshape(-1, 3)
        self.p = np.vstack([self.p, p]).astype(np.float32)
        self.v = np.vstack([self.v, np.tile(np.float32(velocidad), (len(p), 1))])

    def _cuenta(self):
        i = np.clip(self.p.astype(int), 0, np.array(self.forma) - 1)
        return np.bincount(np.ravel_multi_index(i.T, self.forma), minlength=np.prod(self.forma)).reshape(self.forma)

    @staticmethod
    def _pesos(q, forma):
        """Índices y pesos de los 8 nudos que rodean cada punto."""
        q = np.clip(q, 0, np.array(forma) - 1.001)
        i = q.astype(int)
        f = q - i
        for e in np.indices((2, 2, 2)).reshape(3, -1).T:
            yield np.ravel_multi_index((i + e).T, forma), np.where(e, f, 1 - f).prod(1)

    def densidad(self):
        """Agua por celda, 1 = llena, suavizada para sacar la superficie."""
        d = np.zeros(np.prod(self.forma))
        for i, w in self._pesos(self.p - 0.5, self.forma):
            d += np.bincount(i, w, len(d))
        return ndimage.gaussian_filter(np.minimum(d.reshape(self.forma) / 8, 1.5), 0.7, mode="nearest").astype(np.float32)

    def paso(self, dt):
        if not len(self.p):
            return
        self.v[:, 2] -= G * dt
        vel, antes = [], []
        for k in range(3):  # de las partículas a la malla
            forma = tuple(np.array(self.forma) + CARAS[k])
            suma, peso = np.zeros(np.prod(forma)), np.zeros(np.prod(forma))
            for i, w in self._pesos(self.p - 0.5 * (1 - CARAS[k]), forma):
                peso += np.bincount(i, w, len(peso))
                suma += np.bincount(i, w * self.v[:, k], len(suma))
            vel.append((suma / np.maximum(peso, 1e-9)).reshape(forma))
            antes.append(vel[k].copy())
        self._sin_compresion(vel)
        s = dt / self.h
        malla, viejo = self._leer(vel, self.p), self._leer(antes, self.p)
        self.v = (self.flip * (self.v + malla - viejo) + (1 - self.flip) * malla).astype(np.float32)
        self.p += (s * self._leer(vel, self.p + 0.5 * s * malla)).astype(np.float32)
        self._encerrar()

    def _leer(self, vel, p):
        salida = np.empty((len(p), 3))
        for k, v in enumerate(vel):
            salida[:, k] = _tomar(v, (p - 0.5 * (1 - CARAS[k])).T)
        return salida

    def _sin_compresion(self, vel):
        for k, v in enumerate(vel):
            borde = [slice(None)] * 3
            for borde[k] in (0, -1):
                v[tuple(borde)] = 0
        _tapar(vel, self.solido)
        cuenta = self._cuenta()
        agua = (cuenta > 0) & ~self.solido
        n = int(agua.sum())
        numero = np.full(self.forma, -1)
        numero[agua] = np.arange(n)
        # separa lo amontonado y, lejos de la superficie, junta lo que se afloja; sin esto cambia el volumen de agua
        dentro = ndimage.binary_erosion(agua | self.solido, border_value=1)
        exceso = np.clip(cuenta / 8 - 1, np.where(dentro, -0.5, 0), 2)
        b = (-_divergencia(vel) + EMPUJE * exceso * (self.h * 24))[agua]
        diagonal, filas, columnas = np.zeros(self.forma), [], []
        for k in range(3):
            a, c = (tuple(s if j == k else slice(None) for j in range(3)) for s in (slice(None, -1), slice(1, None)))
            diagonal[a] += ~self.solido[c]
            diagonal[c] += ~self.solido[a]
            i, j = numero[a], numero[c]
            los_dos = (i >= 0) & (j >= 0)
            filas += [i[los_dos], j[los_dos]]
            columnas += [j[los_dos], i[los_dos]]
        filas, columnas, d = np.concatenate(filas), np.concatenate(columnas), np.maximum(diagonal[agua], 1)
        matriz = sparse.coo_matrix((np.full(len(filas), -1.0), (filas, columnas)), (n, n)).tocsr() + sparse.diags(d)
        x, _ = cg(matriz, b, rtol=1e-3, maxiter=300, M=LinearOperator((n, n), matvec=lambda y: y.ravel() / d))
        p = np.zeros(self.forma)
        p[agua] = x
        for k, v in enumerate(vel):
            dentro = tuple(slice(1, -1) if j == k else slice(None) for j in range(3))
            v[dentro] -= np.diff(p, axis=k)
        _tapar(vel, self.solido)

    def _encerrar(self):
        # la malla no puede separar partículas que están en el mismo punto
        junta = self._cuenta()[tuple(np.clip(self.p.astype(int), 0, np.array(self.forma) - 1).T)] > 14
        self.p[junta] += self.azar.uniform(-0.25, 0.25, (int(junta.sum()), 3)).astype(np.float32)
        tope = np.array(self.forma) - 0.01
        fuera = (self.p < 0.01) | (self.p > tope)
        self.v[fuera] = 0
        np.clip(self.p, 0.01, tope, out=self.p)
        if self.solido.any():
            i = self.p.astype(int)
            mal = self.solido[tuple(i.T)]
            if mal.any():
                cerca = ndimage.distance_transform_edt(self.solido, return_distances=False, return_indices=True)
                self.p[mal] = cerca[(slice(None), *i[mal].T)].T + 0.5
                self.v[mal] = 0
