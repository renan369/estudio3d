"""Sonido de arranque y de marcha para la página del 6G72, inventado con ruido y tonos (no es una grabación).

Uso: python sonido_6g72.py salida     -> arranque.wav (2 s) y marcha.wav (6 s, en bucle sin corte)
La fuerza está entre 150 y 1500 Hz porque la bocina de un teléfono casi no da graves."""
import sys
import wave
from pathlib import Path

import numpy as np

SR = 22050


def banda(n, a, c, azar):
    """Ruido periódico entre a y c Hz."""
    f = np.fft.rfftfreq(n, 1 / SR)
    x = np.fft.irfft(np.fft.rfft(azar.normal(size=n)) * ((f > a) & (f < c)), n)
    return x / x.std()


def marcha(seg=6, rpm=900):
    n, azar = int(seg * SR), np.random.default_rng(6)
    y, ruido = np.zeros(n), banda(n, 180, 1500, azar)
    golpes = round(seg * rpm / 20)               # tres explosiones por vuelta
    fuerza = [1, .82, .93, .78, .97, .86]        # cada cilindro suena un poco distinto
    m = int(.075 * SR)
    q = np.arange(m) / SR
    for k in range(golpes):
        i = (round(k * n / golpes) + np.arange(m)) % n
        y[i] += fuerza[k % 6] * (np.exp(-q * 45) * (np.sin(2 * np.pi * 150 * q) + .8 * np.sin(2 * np.pi * 300 * q) + .5 * np.sin(2 * np.pi * 610 * q)) + .55 * ruido[i] * np.exp(-q * 60))
    y += .07 * banda(n, 900, 4000, azar)         # válvulas y correa
    return np.tanh(1.8 * y / abs(y).max()) * .85


def arranque(seg=2):
    t, azar = np.arange(int(seg * SR)) / SR, np.random.default_rng(7)
    empuje = .55 + .45 * np.sin(2 * np.pi * 5.5 * t)             # se frena en cada compresión
    fase = 2 * np.pi * np.cumsum(330 + 90 * empuje) / SR
    y = (np.sin(fase) + .6 * np.sin(2 * fase) + .4 * np.sin(3 * fase) + .5 * banda(len(t), 300, 2500, azar)) * (.35 + .65 * empuje)
    return np.tanh(1.5 * y / abs(y).max()) * .75 * np.minimum(1, np.minimum(t, seg - t) * 40)


def guarda(ruta, y):
    with wave.open(str(ruta), "wb") as w:
        w.setparams((1, 2, SR, 0, "NONE", ""))
        w.writeframes((y * 32767).astype("<i2").tobytes())


if __name__ == "__main__":
    salida = Path(sys.argv[1])
    for n, y in (("arranque", arranque()), ("marcha", marcha())):
        e = abs(np.fft.rfft(y)) ** 2
        f = np.fft.rfftfreq(len(y), 1 / SR)
        oye = e[f > 200].sum() / e.sum()
        assert oye > .5, f"{n}: solo el {oye:.0%} suena en un teléfono"
        guarda(salida / f"{n}.wav", y)
        print(n, f"{oye:.0%} por encima de 200 Hz")
