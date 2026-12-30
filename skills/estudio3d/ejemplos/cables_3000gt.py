"""Cables del Mitsubishi 3000GT SL 1994 (hatchback, sin turbo, caja manual, versión federal), sobre el chasis y el motor de esta carpeta.

Recorridos y conectores: «Service Manual 3000GT 1992-1996, volumen 2» (www.3sg.org), láminas 36 y 42 a 58 (recorrido de los arneses), 4 y 5
(masas) y 6 a 17 (sitio de relés, sensores y módulos). Las láminas no llevan cotas: en el vano motor y el tablero, y e x (o z) salen de medir la
lámina con la torre y los faros, o el travesaño del tablero, como escala (`vd`, `vi`, `t1`, `t2`); en el resto, el sitio es de vista. Son estimados
la altura, los diámetros de los arneses, el tamaño de los enchufes y las cajas. El color de la funda es para distinguir los arneses: los de verdad son negros.
Huecos de cada conector y color, raya y grosor de cada cable: `conectores_3000gt.txt`, leído en los diagramas eléctricos del mismo manual.
Fuera, por no llevarlo este coche: lo marcado Turbo, A/T, California, Convertible u otros años (también el techo corredizo, que el manual trae desde 1995).
Dentro del asiento eléctrico y del volante, los cables y los enchufes son los de los diagramas, y el sitio de cada pieza y el recorrido, estimados.

Mismos ejes y mm que `chasis_3000gt`: x hacia atrás, +y a la derecha del coche, z arriba.

    ~/.venv3d/bin/python cables_3000gt.py SALIDA [muestras] [vista ...]     # sin vistas, todas; con 0 muestras, solo comprueba
    ~/.venv3d/bin/python cables_3000gt.py SALIDA 3d                         # diseño de 3D Builds en SALIDA/project
"""
import math
import pickle
import re
import sys
from pathlib import Path

import bpy  # antes que mathutils
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

AQUI = Path(__file__).resolve().parent
sys.path[:0] = [str(AQUI), str(AQUI.parent / "scripts")]


# ---------- de cada lámina a los ejes del coche ----------
def m(x, y, z):
    """Del motor: su x va hacia la caja (derecha del coche) y su y hacia el radiador. El diferencial de la caja cae en el eje delantero."""
    return (-460 - y, x - 100, z + 275)


def vd(px, py, z):
    """Lámina 44, mitad derecha del vano (recorte a 260 ppp)."""
    return (-300 - (py - 265) / .687, (1020 - px) / .957, z)


def vi(px, py, z):
    """Lámina 43, mitad izquierda del vano (recorte a 260 ppp)."""
    return (-300 - (py - 310) / .667, -(px + 86) / .957, z)


def t1(px, py, x):
    """Láminas 50 y 52, tablero, mitad izquierda (a 130 ppp)."""
    return (x, -269 - (918 - px) / .7, 640 - (py - 410) / .7)


def t2(px, py, x):
    """Lámina 51, tablero, mitad derecha."""
    return (x, (px - 280) / .7, 640 - (py - 432) / .7)


def t3(px, py, x):
    """Lámina 53, tablero, mitad derecha, con lo propio de 1994."""
    return (x, (px - 267) / .7, 640 - (py - 375) / .7)


def pu(px, py, y=790):
    """Lámina 56, puerta izquierda vista de lado."""
    return (265 + (px - 307) * 2.77, -y, 780 - (py - 600) * 3.26)


def sobre(x, y, h, desde=600):
    """Punto a h mm por encima de la chapa que haya debajo."""
    c = SOLIDOS.arbol.ray_cast((x, y, desde), (0, 0, -1))[0]
    return (x, y, c[2] + h)


def der(p):
    return (p[0], -p[1], p[2])


# ---------- arneses ----------
TONO = {"Delantero": "#ff7a1a", "Control del motor": "#19b7ff", "Batería": "#ff2b2b", "Bujías": "#c86bff", "Carrocería izquierdo": "#35d05a", "Carrocería derecho": "#ffd21f",
        "Tablero": "#ff4fa3", "Consola": "#a7e34b", "Bolsas de aire": "#fff27a", "Puertas": "#2fe0c8", "Techo": "#c9b6ff", "Portón": "#ff9d8a", "Audio": "#7c8cff", "Portón, antena": "#7c8cff", "Asiento": "#e8a0d8", "Volante": "#f4f4f0", "Capó": "#ff7a1a", "Tanque y matrícula": "#d9b38c"}
COLOR = {"B": ("negro", "#1c1c1e"), "BR": ("marron", "#7a4a28"), "G": ("verde", "#2f8f45"), "GR": ("gris", "#8d8f94"), "L": ("azul", "#2d5fb5"), "LG": ("verde claro", "#8fd45a"), "O": ("naranja", "#e0701c"),
         "P": ("rosa", "#e58ab0"), "R": ("rojo", "#c22a22"), "SB": ("celeste", "#6fc3e8"), "V": ("violeta", "#7d4fa8"), "W": ("blanco", "#e9e6dc"), "Y": ("amarillo", "#e8c21f")}
FORRO = {.3: 1.8, .5: 2, .75: 2.1, .85: 2.2, 1.25: 2.5, 2: 2.9, 3: 3.5, 5: 4.4}   # mm² -> diámetro con aislante, en mm (cable de coche corriente)


def conectores(texto):
    """{código: ([(columna, fila) de cada hueco], columnas, filas, {hueco: (pin, mm², color, raya)})}, con la columna 0 a la izquierda mirando la cara."""
    t = {}
    for l in texto.splitlines():
        if not l or l.startswith("#"):
            continue
        c, cara, *pines = l.split()
        assert c not in t, c
        cara, _, ini = cara.partition("@")
        filas = [[int(n or 0) for n in f.split("_")] for f in cara.split("/")]
        ancho = max(sum(f) for f in filas)
        if len(filas) == 1 and len(filas[0]) == 2 and filas[0][0]:
            ancho += 1      # una sola fila partida por la llave
        huecos = []
        for y, f in enumerate(filas):
            x0 = 0 if len(f) == 2 else (ancho - f[0]) / 2
            huecos += [(x0 + i, y) for i in range(f[0])] + [(ancho - f[1] + i, y) for i in range(f[1] if len(f) == 2 else 0)]
        hilos = {}
        for x in pines:
            n, cable = x.split(":")
            mm, base, raya = re.fullmatch(r"([\d.]*)([A-Z]+)-?([A-Z]*)", cable).groups()
            i = int(n) - int(ini or 1)
            assert 0 <= i < len(huecos) and i not in hilos and base in COLOR and (not raya or raya in COLOR), (c, x)
            hilos[i] = (int(n), float(mm or .5), base, raya)
            assert hilos[i][1] in FORRO, (c, x)
        t[c] = huecos, ancho, len(filas), hilos
    return t


CONECTORES = conectores((AQUI / "conectores_3000gt.txt").read_text(encoding="utf-8"))
RAMAS = []      # (arnés, radio, puntos, código, nombre, patillas, clase)
SOLIDOS = None  # chasis y motor, para apoyar cables en ellos
APARATOS = {}   # nombre -> (centro, medidas): cajas donde acaban los cables
PRODUCTOS = {}  # nombre -> [(parte, color, sólido de build123d ya en su sitio)]: aparatos con más detalle que una caja
TITULO, SUBTITULO = "Cableado 3000GT SL 1994", "Arneses eléctricos"


def rama(arnes, r, *pts, c=None, n="", pat=4, clase="enchufe"):
    RAMAS.append((arnes, r, [tuple(map(float, p)) for p in pts], c, n, pat, clase))


def aparato(n, centro, medidas):
    APARATOS[n] = (centro, medidas)


def delantero():
    A = "Delantero"
    aparato("Caja de relés del vano", (-728, 505, 582), (150, 190, 70))
    aparato("Relés del aire acondicionado", (-625, -640, 580), (90, 50, 60))
    # derecha: del pie del montante sale por dentro de la aleta y vuelve al vano junto al faro
    PD = [t2(775, 495, 215), (175, 700, 600), (150, 768, 620), (60, 806, 575), (-150, 836, 560), vd(258, 375, 560), (-620, 846, 545), (-720, 836, 540), (-770, 790, 545)]
    BD = (-775, 640, 545)
    rama(A, 11, *PD, (-778, 710, 548), BD, (-770, 560, 535), c="C-31", n="Arnés de carrocería izquierdo", pat=0)
    rama(A, 6, (175, 700, 600), (195, 700, 588), t2(768, 483, 235), c="C-31", n="Unión con carrocería izquierdo", pat=13)
    rama(A, 6, (175, 700, 600), (200, 698, 575), (232, 700, 560), c="C-32", n="Unión con carrocería derecho", pat=11)
    rama(A, 6, (175, 700, 600), (195, 698, 565), (232, 702, 540), c="C-33", n="Unión con carrocería derecho", pat=13)
    rama(A, 4, vd(258, 375, 560), (-480, 825, 535), (-497, 812, 518), c="A-68", n="Diodo del ABS", pat=2)
    rama(A, 3, (-620, 846, 545), (-640, 830, 510), (-628, 812, 480), c="1", n="Masa 1", clase="masa")
    rama(A, 4, (-260, 846, 560), (-300, 822, 530), (-360, 800, 505), c="A-12", n="Sensor de velocidad ABS del. der.", pat=2)
    rama(A, 2.5, (-372, 797, 495), (-420, 770, 440), (-380, 740, 330), (-320, 715, 230), (-300, 690, 200), c="ABS", n="Sensor en la rueda", clase="sensor")
    RD = (-880, 852, 515)
    rama(A, 6, (-720, 836, 540), (-800, 850, 526), RD, (-990, 854, 495), (-1040, 850, 480), c="A-62", n="Luz delantera der.", pat=3)
    rama(A, 3.5, RD, (-930, 850, 450), (-960, 845, 405), c="A-63", n="Sensor de choque der.", pat=2)
    rama(A, 4.5, RD, (-890, 842, 440), (-905, 830, 390), c="A-64", n="Grupo hidráulico ABS", pat=10)
    rama(A, 4.5, RD, (-865, 838, 440), (-868, 826, 390), c="A-65", n="Grupo hidráulico ABS", pat=2)
    rama(A, 4, BD, (-800, 655, 590), (-770, 668, 618), c="A-67", n="Unión con el arnés de control", pat=12)
    rama(A, 3.5, BD, (-800, 670, 600), (-782, 690, 628), c="A-66", n="Interruptor del capó", pat=2)
    # frente: baja por dentro de cada faro y cruza tras el refuerzo del paragolpes
    FD, FI = (-1172, 420, 372), (-1172, -420, 372)
    rama(A, 11, (-770, 560, 535), (-800, 430, 525), (-880, 382, 505), (-985, 382, 490), (-1025, 380, 430), (-1110, 395, 395), FD)
    rama(A, 10, FD, (-1190, 340, 350), (-1190, 150, 338), (-1192, 0, 334), (-1190, -150, 338), (-1190, -340, 350), FI)
    rama(A, 5, FD, (-1195, 470, 330), (-1230, 505, 270), (-1285, 535, 238), c="A-58", n="Faro antiniebla der.", pat=2)
    rama(A, 5, FI, (-1195, -470, 330), (-1230, -505, 270), (-1285, -535, 238), c="A-43", n="Faro antiniebla izq.", pat=2)
    HB = (-1180, 40, 405)
    rama(A, 5, (-1110, 395, 395), (-1150, 300, 395), (-1175, 150, 400), HB)
    for k, (y, dx) in enumerate(((62, 0), (34, 0), (-30, 0), (-58, 0))):
        rama(A, 2.5, HB, (-1186, (y + 40) / 2, 396), (-1190, y, 382), (-1190, y, 370), c=f"A-{47 + k}", n="Bocina", pat=1)
    for s, lo, hi in ((1, "A-61", "A-77"), (-1, "A-41", "A-76")):
        L = (-905, s * 505, 520)
        rama(A, 5, (-880, s * 382, 505), (-890, s * 430, 515), L)
        rama(A, 3.5, L, (-900, s * 610, 545), (-925, s * 668, 530), (-960, s * 674, 512), c=lo, n="Faro, luz baja", pat=2)
        rama(A, 3.5, L, (-900, s * 545, 545), (-925, s * 562, 530), (-960, s * 564, 512), c=hi, n="Faro, luz alta", pat=2)
    rama(A, 4.5, (-800, 430, 525), (-850, 350, 510), (-868, 300, 478), (-862, 262, 440), c="A-55", n="Motor del ventilador del radiador", pat=4)
    rama(A, 3, (-880, 382, 505), (-930, 350, 485), (-960, 345, 470), c="A-56", n="Nivel de refrigerante", pat=2)
    for k, n in enumerate(("Relé de los faros", "Relé del ABS", "Relé de antinieblas", "Relé del ventilador (LO)", "Relé de luces de posición", "Relé de la bocina", "Relé del ventilador (HI)", None, "Relé de arranque", "Relé del alternador", "Conector IOD"), 1):
        if n:
            i = k - 1 - (k > 8)
            aparato(f"A-{k:02d}X {n}", (-775 + 47 * (i % 3) if i < 9 else -728, 440 + 43 * (i // 3) if i < 9 else 585, 628), (34, 32, 26) if i < 9 else (60, 16, 16))
    rama(A, 9, BD, (-745, 610, 540), (-735, 575, 550), pat=0)
    # izquierda
    PI = [t1(612, 440, 200), (175, -700, 600), (150, -768, 600), (60, -806, 575), (-150, -836, 560), (-330, -846, 560), (-480, -850, 555), (-640, -848, 545), (-740, -832, 540), (-785, -775, 545)]
    BI = (-790, -560, 535)
    rama(A, 11, *PI, (-790, -700, 548), BI, (-800, -430, 525), (-880, -382, 505), (-985, -382, 490), (-1025, -380, 430), (-1110, -395, 395), FI)
    for k, (x, z) in enumerate(((235, 600), (235, 584)), 1):
        rama(A, 5, (175, -700, 600), (195, -700, z), (x - 10, -704, z), c=f"C-0{k}", n="Unión con carrocería izquierdo", pat=(8, 19)[k - 1])
    rama(A, 6, (175, -700, 600), (180, -690, 560), (205, -688, 545), c="C-68", n="Bloque de conexiones", pat=1)
    rama(A, 5, (180, -690, 560), (195, -705, 530), (205, -715, 525), c="C-69", n="Bloque de conexiones", pat=8)
    rama(A, 5, (180, -690, 560), (190, -690, 520), (205, -688, 508), c="C-70", n="Bloque de conexiones", pat=4)
    TI = (-385, -640, 600)
    rama(A, 6, (-480, -850, 555), (-420, -838, 520), (-385, -760, 490), (-380, -712, 520), (-382, -668, 560), TI)
    rama(A, 4, TI, (-395, -560, 640), (-395, -500, 655), (-385, -465, 660), c="A-24", n="Nivel de líquido de frenos", pat=2)
    rama(A, 4, TI, (-430, -600, 660), (-420, -560, 700), (-330, -560, 712), c="A-25", n="Amortiguador electrónico del. izq.", pat=6)
    rama(A, 3, TI, (-440, -585, 620), (-455, -550, 622), c="A-26", n="Bocina de alarma", pat=1)
    rama(A, 3, TI, (-445, -610, 610), (-460, -585, 622), c="A-27", n="Bocina de alarma", pat=1)
    rama(A, 4, (-385, -760, 490), (-430, -770, 470), (-455, -760, 440), c="A-29", n="Sensor de velocidad ABS del. izq.", pat=2)
    rama(A, 2.5, (-462, -758, 428), (-440, -760, 380), (-380, -740, 310), (-320, -715, 230), (-300, -690, 200), c="ABS", n="Sensor en la rueda", clase="sensor")
    rama(A, 3, (-640, -848, 545), (-660, -830, 510), (-645, -812, 480), c="4", n="Masa 4", clase="masa")
    RI = (-880, -852, 515)
    rama(A, 6, (-740, -832, 540), (-800, -850, 526), RI, (-990, -854, 495), (-1040, -850, 480), c="A-39", n="Luz delantera izq.", pat=3)
    rama(A, 3.5, RI, (-930, -850, 450), (-960, -845, 405), c="A-38", n="Sensor de choque izq.", pat=2)
    CI = (-740, -600, 550)
    rama(A, 6, BI, (-775, -590, 545), CI, (-690, -640, 550), (-660, -640, 553))
    rama(A, 4, CI, (-600, -575, 560), (-520, -560, 585), (-502, -545, 600), c="A-28", n="Bomba de vacío del control de crucero", pat=4)
    rama(A, 3.5, CI, (-740, -655, 590), (-730, -676, 612), c="A-35", n="Presostato doble", pat=2)
    rama(A, 3.5, CI, (-705, -640, 575), (-674, -652, 585), c="A-36", n="Caja de relés del aire", pat=10)
    rama(A, 3.5, CI, (-705, -615, 575), (-674, -626, 585), c="A-37", n="Caja de relés del aire", pat=4)
    rama(A, 3, BI, (-800, -610, 580), (-778, -628, 618), c="A-40", n="Interruptor de la luz de inspección", pat=1)
    for k, n in enumerate(("A-31X Relé del ventilador del condensador (HI)", "A-33X Relé del compresor", "A-34X Relé del ventilador del condensador (LO)")):
        aparato(n, (-652 + 28 * k, -640, 622), (24, 34, 26))
    for k, c in enumerate(("A-45", "A-46")):
        rama(A, 4, (-985, -382, 490), (-1010, -340 + 30 * k, 445), (-1008, -300 + 40 * k, 400), (-1008, -292 + 40 * k, 372), c=c, n="Motor del ventilador del condensador", pat=2)
    # alternador y compresor, que cuelgan del lado de la distribución
    AL = (-800, -375, 480)
    rama(A, 6, (-800, -430, 525), (-805, -395, 505), AL)
    rama(A, 4, AL, m(-190, 385, 235), m(-105, 372, 215), m(-96, 355, 175), m(-120, 348, 159), c="B-17", n="Alternador", clase="masa")
    rama(A, 4, AL, m(-190, 392, 205), m(-100, 385, 180), m(-92, 350, 140), m(-108, 331, 130), c="B-18", n="Alternador", pat=2)
    rama(A, 3, AL, (-815, -385, 400), (-800, -372, 320), m(-241, 303, 0), c="B-20", n="Embrague del compresor", pat=6)


def control():
    A = "Control del motor"
    aparato("Computadora del motor", (330, 0, 352), (150, 60, 130))
    aparato("Módulo del aire automático", (420, -10, 470), (120, 150, 30))
    G = (-60, 470, 545)      # pasamuros detrás de la guantera, lámina 51
    J1, J2 = (-440, 440, 545), (-470, 330, 560)
    N = [(-150, 452, 600), (-290, 452, 655), (-385, 448, 625), J1]
    rama(A, 13, (35, 520, 505), (-5, 500, 535), G, *N)
    rama(A, 9, J1, (-560, 415, 540), (-650, 415, 545), (-700, 440, 552), (-745, 520, 540), (-765, 620, 565), (-770, 668, 606))
    # dentro: rodea el piso hasta la consola, lámina 51
    F = (110, 590, 330)
    rama(A, 13, (35, 520, 505), (90, 585, 440), F, (140, 540, 288), (165, 300, 284), (190, 0, 284), (215, -90, 292))
    E0 = (250, -95, 330)
    rama(A, 10, (215, -90, 292), E0, (290, -85, 360))
    for k, (c, z, pat) in enumerate((("C-52", 392, 26), ("C-53", 356, 22), ("C-54", 320, 16))):
        rama(A, 7, E0, (270, -100, (z + 330) / 2), (305, -72, z), (322, -44, z), c=c, n="Computadora del motor", pat=pat)
    rama(A, 5, (215, -90, 292), (235, -170, 360), (260, -184, 440), t2(152, 550, 275), c="C-14", n="Unión con el tablero", pat=14)
    rama(A, 5, (90, 585, 440), (140, 625, 440), (190, 640, 455), c="C-29", n="Unión con carrocería izquierdo", pat=19)
    rama(A, 5, (90, 585, 440), (140, 628, 430), (190, 640, 432), c="C-30", n="Unión con carrocería izquierdo", pat=6)
    rama(A, 5, F, (140, 628, 380), (190, 640, 408), c="C-36", n="Unión con carrocería derecho", pat=7)
    rama(A, 4, (190, 0, 284), (230, 90, 300), (255, 125, 350), t2(370, 610, 275), c="C-44", n="Relé MFI", pat=8)
    rama(A, 3, (190, 0, 284), (225, 80, 270), (240, 100, 245), c="6", n="Masa 6", clase="masa")
    # vano, lado del salpicadero
    S = (-215, 456, 650)
    rama(A, 4, S, (-230, 500, 700), (-260, 545, 712), c="A-13", n="Amortiguador electrónico del. der.", pat=6)
    rama(A, 3, S, (-160, 490, 668), (-130, 520, 660), c="A-14", n="Nivel del limpiaparabrisas", pat=2)
    rama(A, 4, S, (-150, 440, 668), (-112, 425, 660), c="A-15", n="Motor del limpiaparabrisas", pat=4)
    for k, n in enumerate(("Conector de revoluciones", "Prueba de la bomba de gasolina", "Ajuste del encendido")):
        rama(A, 2.5, (-330, 451, 645), (-335 - 14 * k, 440, 668), (-338 - 14 * k, 410 - 22 * k, 676), c=f"A-{16 + k}", n=n, pat=1)
    rama(A, 3, (-385, 448, 625), (-420, 425, 625), (-432, 400, 622), c="A-19", n="Motor del lavaparabrisas", pat=2)
    rama(A, 4, (-150, 452, 600), (-110, 380, 560), (-105, 270, 560), (-108, 190, 600), (-118, 165, 645), c="A-20", n="Solenoide de purga del cánister", pat=2)
    rama(A, 5, J1, (-450, 380, 560), J2)
    rama(A, 4.5, J2, (-480, 330, 610), (-545, 365, 690), c="B-29", n="Medidor de aire", pat=8)
    # motor: entra por el lado de la caja, láminas 46 y 47
    T0, T1 = m(330, 40, 215), m(305, 40, 330)
    rama(A, 11, J2, (-490, 280, 520), T0, m(318, 20, 280), T1)
    rama(A, 4.5, T0, m(370, 20, 180), m(398, 0, 150), c="B-25", n="Luz de marcha atrás", pat=2)
    rama(A, 4, T0, m(350, -90, 190), m(390, -165, 90), m(396, -168, 60), c="B-34", n="Sensor de velocidad", pat=3)
    rama(A, 3.5, T0, m(300, 105, 250), m(262, 102, 292), m(245, 95, 290), c="B-02", n="Temperatura del refrigerante (computadora)", pat=2)
    rama(A, 3, T1, m(290, -50, 330), m(258, -72, 305), m(240, -72, 290), c="B-01", n="Temperatura del refrigerante (reloj)", pat=1)
    B = m(280, 180, 215)
    rama(A, 7, T0, m(320, 110, 212), B, m(268, 215, 205))
    rama(A, 3.5, m(268, 215, 205), m(255, 255, 175), m(232, 270, 163), c="B-14", n="Bobina de encendido", pat=4)
    rama(A, 3, m(268, 215, 205), m(262, 250, 235), m(240, 262, 246), c="B-15", n="Condensador", pat=1)
    rama(A, 3.5, m(268, 215, 205), m(262, 272, 210), m(244, 276, 212), c="B-21", n="Transistor de potencia", pat=6)
    rama(A, 3.5, m(268, 215, 205), m(260, 262, 195), m(244, 262, 196), c="B-22", n="Transistor de potencia", pat=3)
    P = m(292, -90, 402)
    rama(A, 7, T1, m(312, -20, 385), P)
    rama(A, 4, P, m(288, -160, 420), m(262, -196, 408), m(244, -200, 398), c="B-05", n="Sensor de la mariposa", pat=4)
    rama(A, 4, P, m(300, -174, 360), m(300, -205, 285), m(288, -250, 272), m(279, -264, 288), c="B-35", n="Motor de ralentí", pat=6)
    rama(A, 4, P, m(280, -45, 395), m(268, -20, 392), c="B-06", n="Unión con el arnés de presión de aceite", pat=3)
    rama(A, 4, T1, m(300, 70, 350), m(280, 90, 356), m(262, 88, 355), c="B-07", n="Unión con el arnés de inyectores", pat=4)
    rama(A, 3, T0, m(255, 70, 285), m(204, 48, 285), m(194, 44, 250), m(150, 26, 240), m(60, 14, 238), m(42, 4, 238), c="B-08", n="Sensor de golpeteo", pat=2)
    # por el valle al lado de la distribución: levas, cigüeñal, aceite; y por detrás del pleno, admisión variable y dirección
    V = m(-256, 20, 262)
    rama(A, 4.5, m(150, 26, 240), m(60, 30, 238), m(-60, 30, 240), m(-140, 26, 254), m(-205, 12, 258), V)
    rama(A, 3, V, m(-272, 40, 220), m(-264, 63, 180), c="B-41", n="Sensor del cigüeñal", pat=3)
    rama(A, 3, V, m(-274, 70, 196), m(-268, 100, 160), m(-250, 122, 122), m(-233, 128, 96), c="B-36", n="Presión de aceite (reloj)", pat=1)
    rama(A, 3, m(-268, 100, 160), m(-256, 140, 125), m(-240, 146, 104), c="B-37", n="Interruptor de presión de aceite", pat=1)
    D = m(-150, -345, 432)
    rama(A, 5, P, m(270, -210, 470), m(170, -335, 440), m(60, -350, 425), m(-60, -348, 428), D)
    rama(A, 3.5, D, m(-190, -366, 415), m(-206, -368, 390), c="B-09", n="Motor de admisión variable", pat=4)
    rama(A, 3.5, D, m(-218, -352, 420), m(-240, -345, 392), c="B-10", n="Sensor de admisión variable", pat=2)
    H = m(-272, -335, 370)
    rama(A, 4, D, m(-205, -345, 432), m(-255, -345, 412), H)
    rama(A, 3, H, m(-268, -326, 310), m(-226, -312, 292), c="B-40", n="Sensor de levas", pat=3)
    rama(A, 3, H, m(-276, -350, 260), m(-262, -346, 170), m(-215, -330, 150), c="B-38", n="Interruptor de presión de la dirección", pat=1)
    # la única sonda del SL federal sube del tubo de escape a la cabina
    rama(A, 3, m(2, -308, -22), (-100, -96, 262), (-40, -90, 255), (30, -70, 275), (115, -55, 280), (170, -60, 262), (225, -100, 275), t3(187, 650, 268), c="C-55", n="Sonda de oxígeno", pat=4)
    # luz del capó
    rama("Capó", 2.5, (-150, 452, 600), (-120, 540, 690), (-60, 590, 715), (-20, 560, 722), (-60, 420, 738), (-330, 250, 744), (-560, 200, 716), (-700, 190, 682), (-930, 170, 608), c="A-73", n="Luz de inspección del capó", pat=2)


def bateria():
    A = "Batería"
    aparato("Batería", (-205, 372, 545), (225, 145, 190))
    aparato("Fusibles de enlace", (-355, 372, 625), (56, 90, 34))
    aparato("Filtro de aire", (-540, 500, 625), (170, 125, 125))
    aparato("Medidor de aire", (-545, 385, 640), (95, 90, 80))
    mas, menos = (-292, 335, 660), (-118, 335, 660)
    rama(A, 8, mas, (-320, 340, 668), (-342, 350, 650), clase="masa", c="+", n="Borne positivo")
    rama(A, 7, (-360, 372, 610), (-385, 375, 560), (-450, 400, 560), (-600, 425, 552), (-690, 470, 556), c="B-30", n="Unión con el arnés de control", pat=2)
    rama(A, 9, (-342, 350, 610), (-370, 300, 540), (-430, 268, 500), m(330, 130, 110), m(300, 210, 0), m(262, 236, -45), m(200, 240, -50), m(110, 240, -52), m(80, 214, -52), c="B-23", n="Motor de arranque", clase="masa")
    rama(A, 4, m(262, 236, -45), m(190, 250, -30), m(100, 246, -28), m(66, 232, -52), c="B-24", n="Motor de arranque, solenoide", pat=1)
    rama(A, 9, menos, (-108, 320, 668), (-104, 290, 640), (-108, 262, 560), (-150, 240, 480), (-210, 180, 360), m(228, -190, 40), m(212, -186, 14), c="−", n="Masa de la caja", clase="masa")
    rama(A, 6, menos, (-100, 350, 684), (-88, 380, 676), c="2", n="Masa 2", clase="masa")
    rama(A, 5, m(330, -30, 215), m(305, -90, 215), m(255, -120, 225), m(222, -128, 205), c="3", n="Masa 3 del motor", clase="masa")


def izquierdo():
    A = "Carrocería izquierdo"
    aparato("Bloque de conexiones", (232, -700, 505), (50, 60, 150))
    aparato("Relés del tablero", (270, -640, 560), (45, 70, 60))
    aparato("ETACS", (300, -575, 520), (30, 90, 90))
    X = 318
    K = (225, -650, 592)
    L = [K, (300, -600, 592), (X + 4, -520, 640), (X, -270, 650), (X, 0, 650), (X, 300, 650), (X + 2, 520, 638), (300, 610, 592), (240, 660, 560)]
    rama(A, 14, *L)
    rama(A, 5, (240, 660, 560), (235, 675, 520), t2(765, 535, 245), c="C-34", n="Unión con carrocería derecho", pat=14)
    rama(A, 5, (300, 610, 592), (240, 640, 540), (222, 646, 470), c="C-29b", n="", pat=0)
    rama(A, 4, (240, 660, 560), (236, 684, 480), (230, 690, 436), c="C-35", n="Luz de pies der.", pat=2)
    rama(A, 5, (240, 660, 560), (235, 675, 440), (215, 688, 360), c="C-37", n="Módulo del control de crucero", pat=26)
    for c, px, py, x, n, p in (("C-08", 718, 420, 330, "Diodo del cinturón", 3), ("C-09", 738, 420, 330, "Diodo del cinturón", 2), ("C-12", 855, 416, 330, "Diodo de la alarma", 2)):
        q = t1(px, py, x)
        rama(A, 3, (X, q[1] - 30, 650), (X + 18, q[1] - 14, 646), (X + 30, q[1], 630), c=c, n=n, pat=p)
    # columna, pedales y módulos: (código, lámina 50/52, profundidad)
    for c, px, py, x, n, p, r in (("C-10", 812, 462, 455, "Mandos de la columna", 16, 5), ("C-11", 840, 466, 460, "Mandos de la columna", 11, 5), ("C-60", 893, 466, 450, "Sensor de giro del volante", 4, 3),
                                  ("C-58", 806, 486, 420, "Llave puesta", 6, 3), ("C-59", 790, 488, 400, "Llave de contacto", 6, 5), ("C-61", 755, 517, 215, "Luz de freno", 4, 3), ("C-62", 748, 505, 215, "Luz de freno", 2, 3),
                                  ("C-63", 718, 500, 205, "Pedal del embrague, crucero", 2, 3), ("C-64", 703, 500, 205, "Pedal del embrague, alarma", 2, 3)):
        q = t1(px, py, x)
        rama(A, r, (X, q[1] + 50, 650), (X + (12 if x > X else -18), q[1] + 26, 628), ((x + X) / 2, q[1] + 6, q[2] + 30), q, c=c, n=n, pat=p)
    rama(A, 6, (300, -600, 592), (325, -560, 580), (330, -556, 540), (322, -560, 535), c="C-65", n="ETACS", pat=20)
    rama(A, 5, (325, -560, 600), (338, -590, 540), (322, -592, 505), c="C-66", n="ETACS", pat=16)
    rama(A, 3, (300, -600, 592), (312, -606, 660), (285, -602, 674), c="5", n="Masa 5", clase="masa")
    rama(A, 3, K, (180, -690, 520), (150, -695, 440), (130, -700, 410), c="C-67", n="Luz de pies izq.", pat=2)
    for k, (c, z, y, n) in enumerate((("C-71", 556, -702, "Bloque de conexiones, arnés adaptador"), ("C-72", 520, -702, "Relé de la bocina de alarma"), ("C-73", 470, -702, "Relé del soplador"),
                                      ("C-74", 545, -684, "Bloque de conexiones, arnés del techo"), ("C-76", 572, -700, "Bloque de conexiones"))):
        rama(A, 3.5, K, (268, -676, 588), (285, y, z + 12), (262, y, z), c=c, n=n, pat=(16, 4, 4, 4, 4)[k])
    for k, (c, z, y) in enumerate((("C-77", 505, -684), ("C-78", 490, -704), ("C-80", 455, -684), ("C-81", 450, -704), ("C-82", 530, -690), ("C-83", 480, -690))):
        rama(A, 3.5, K, (200, -660, 580), (186, y + 6, z + 10), (204, y, z), c=c, n="Bloque de conexiones", pat=(16, 14, 6, 10, 8, 12)[k])
    for k, n in enumerate(("C-04X Relé de cierre de puertas", "C-05X Relé de la luneta", "C-07X Relé de elevalunas")):
        aparato(n, (302, -664 + 24 * k, 560), (24, 20, 40))
    # aire, radio y consola
    for c, px, py, x, n, p, r in (("C-16", 232, 482, 470, "Panel del aire", 16, 4), ("C-17", 256, 482, 470, "Panel del aire", 12, 4), ("C-23", 413, 462, 260, "Transistor del soplador", 4, 3), ("C-27", 657, 476, 250, "Sensor de entrada de aire", 2, 2.5)):
        q = t2(px, py, x)
        rama(A, r, (X, q[1] - 30, 650), (X + (16 if x > X else -12), q[1] - 14, 630), ((x + X) / 2, q[1], q[2] + 26), q, c=c, n=n, pat=p)
    W = (285, 145, 560)
    rama(A, 6, (X, 170, 650), (292, 160, 620), W, (272, 150, 480))
    for c, q, n, p in (("C-21", (330, 10, 520), "Compuerta de mezcla", 6), ("C-22", (330, 25, 500), "Compuerta de modo", 6)):
        rama(A, 3, W, (290, 90, 530), q, c=c, n=n, pat=p)
    for k, c in enumerate(("C-49", "C-50", "C-51")):
        rama(A, 4, W, (330, 120 - 20 * k, 505), (350, 30 - 30 * k, 498), (378, 25 - 35 * k, 482), c=c, n="Módulo del aire automático", pat=(20, 20, 16)[k])
    for c, px, n in (("C-43", 432, "Temperatura del refrigerante (aire)"), ("C-42", 455, "Termosensor del aire")):
        rama(A, 3, (272, 150, 480), (240, 180, 470), t2(px, 534, 215), c=c, n=n, pat=2)
    for c, px, py, n, p in (("C-28", 703, 540, "Compuerta de toma de aire", 2), ("C-38", 670, 547, "Motor del soplador", 2), ("C-39", 648, 547, "Relé del soplador (HI)", 4), ("C-40", 513, 574, "Control de bloqueo del compresor", 16)):
        q = t2(px, py, 200)
        rama(A, 3.5, (300, 610, 592) if px > 600 else (X, 280, 650), (245, q[1] + (15 if px > 600 else -20), 580), (215, q[1], q[2] + 28), q, c=c, n=n, pat=p)
    rama(A, 6, (X, -190, 650), (300, -170, 600), t2(165, 540, 285), c="C-15", n="Unión con el tablero", pat=13)
    rama(A, 4, (300, -170, 600), (318, -168, 500), (312, -160, 440), t3(160, 545, 300), c="C-56", n="Relé de arranque de la alarma", pat=4)
    rama(A, 3.5, (300, -170, 600), (272, -150, 520), (268, -150, 470), t3(160, 523, 270), c="C-84", n="Relé del control de crucero", pat=4)
    rama(A, 4, (300, -170, 600), (340, -205, 540), (352, -212, 480), t3(118, 517, 350), c="C-79", n="Conector de diagnóstico", pat=16)
    rama(A, 5, (240, 660, 560), (262, 668, 535), t3(737, 478, 262), c="C-89", n="Unión con carrocería derecho", pat=14)
    # tablero -> piso -> cola
    B0 = (115, -688, 300)
    rama(A, 13, K, (170, -690, 560), (125, -692, 440), B0, (150, -682, 170), *estribo(-1))
    rama(A, 4, B0, (150, -690, 330), (165, -690, 345), c="E-30", n="Destellador", pat=14)
    rama(A, 3, B0, (112, -675, 250), (128, -668, 232), c="E-31", n="Diodo del MFI", pat=4)
    rama(A, 5, (125, -692, 440), (160, -704, 480), (195, -718, 505), (225, -744, 508), c="E-32", n="Unión con la puerta izq.", pat=21)
    asientos(A, -1)
    rama(A, 4, sobre(830, -672, 17), *[sobre(850, y, 8) for y in (-620, -560, -500)], sobre(900, -470, 20), c="E-27", n="Asiento eléctrico", pat=6)
    rama(A, 4, sobre(830, -672, 17), *[sobre(835, y, 8) for y in (-610, -540, -470)], sobre(850, -400, 15), c="E-28", n="Sensor G de la suspensión", pat=3)
    Q = [(1400, -664, 318), (1480, -650, 345), (1580, -560, 362), (1700, -455, 420), (1850, -450, 560), (2020, -388, 690), (2150, -375, 712), (2300, -400, 700), (2450, -470, 640), (2650, -550, 580), (2820, -560, 545)]
    costado(A, Q, -1)
    rama(A, 4, Q[2], (1600, -590, 380), (1640, -600, 430), c="E-17", n="Apagado automático de luces", pat=8)
    rama(A, 4, Q[2], (1625, -575, 380), (1690, -560, 470), c="E-18", n="Relé del limpialuneta", pat=6)
    rama(A, 4, Q[2], (1610, -600, 400), (1650, -625, 500), c="E-37", n="Módulo del mando a distancia", pat=20)
    rama(A, 4, Q[2], (1630, -585, 400), (1700, -590, 520), c="E-38", n="Relé 2 de cierre de puertas", pat=8)
    U = (1960, -470, 700)
    rama(A, 6, Q[4], (1900, -470, 640), U, (1880, -560, 740), (1850, -590, 800), c="F-34", n="Unión con el portón", pat=11)
    rama(A, 5, U, (1905, -565, 730), (1885, -596, 790), c="F-35", n="Unión con el portón", pat=2)
    rama(A, 4, Q[8], (2480, -560, 620), (2540, -640, 600), c="F-31", n="Módulo de la antena", pat=6)
    rama(A, 4, Q[8], (2500, -500, 600), (2560, -560, 520), c="F-40", n="Cambiador de CD", pat=2)
    C0 = (2850, -420, 545)
    rama(A, 10, Q[-1], (2840, -500, 545), C0, (2868, -250, 548), (2866, -110, 555), (2850, -80, 590), c="F-19", n="Unión con carrocería derecho", pat=9)
    rama(A, 6, (2866, -110, 555), (2850, -90, 560), (2842, -70, 565), c="F-20", n="Unión con carrocería derecho", pat=15)
    rama(A, 5, Q[-1], (2850, -610, 600), (2885, -690, 640), c="F-30", n="Luz trasera izq.", pat=5)
    rama(A, 4, C0, (2880, -330, 590), (2888, -300, 625), c="F-25", n="Luz de marcha atrás izq.", pat=2)
    rama(A, 3, (2868, -250, 548), (2875, -190, 600), (2880, -110, 640), c="F-24", n="Interruptor del portón", pat=2)
    rama(A, 3, (2868, -250, 548), (2872, -175, 590), (2875, -85, 625), c="F-23", n="Cerradura del portón", pat=2)
    rama(A, 3, (2866, -110, 555), (2860, -40, 640), (2870, 0, 672), c="F-22", n="Luz del maletero, interruptor", pat=1)
    rama(A, 3, (2866, -110, 555), (2872, -50, 530), (2878, 12, 520), c="10", n="Masa 10", clase="masa")


def estribo(s):
    """Por la esquina del piso con el estribo y por encima del travesaño del asiento trasero."""
    return [(x, s * 672, max(sobre(x + d, s * 672, 17)[2] for d in (-40, -20, 0, 20, 40))) for x in range(230, 1300, 40)] + [(1345, s * 672, 150), (1366, s * 670, 260), (1400, s * 664, 318)]


def asientos(A, s):
    """Lo que se repite a cada lado del piso: masa, cinturones, interruptor de puerta y rueda trasera."""
    L, i = ("izq.", 0) if s < 0 else ("der.", 1)
    rama(A, 3, sobre(650, s * 672, 17), sobre(690, s * 640, 25), sobre(752, s * 610, 5), c=("9", "7")[i], n=f"Masa {(9, 7)[i]}", clase="masa")
    rama(A, 3.5, sobre(970, s * 672, 17), *[sobre(975, s * y, 13) for y in (600, 520, 440, 360)], sobre(970, s * 280, 45), c=("E-26", "E-24")[i], n=f"Interruptor del cinturón {L}", pat=(4, 2)[i])
    rama(A, 3.5, (1400, s * 664, 318), (1440, s * 675, 350), (1490, s * 685, 380), c=("E-20", "E-14")[i], n=f"Solenoide del cinturón {L}", pat=2)
    rama(A, 3.5, (1400, s * 664, 318), (1430, s * 680, 380), (1500, s * 695, 450), (1560, s * 706, 470), c=("E-21", "E-15")[i], n=f"Interruptor de puerta {L}", pat=2)


def costado(A, Q, s):
    """Paso de rueda y maletero, igual a cada lado."""
    L, i = ("izq.", 0) if s < 0 else ("der.", 1)
    rama(A, 12, *Q)
    rama(A, 4, Q[1], (1560, s * 600, 260), (1640, s * 560, 230), c=("E-19", "E-16")[i], n=f"Sensor de velocidad ABS tras. {L}", pat=2)
    rama(A, 2.5, (1652, s * 556, 226), (1750, s * 600, 210), (1950, s * 640, 220), (2120, s * 660, 225), (2165, s * 690, 220), c="ABS", n="Sensor en la rueda", clase="sensor")
    rama(A, 4, Q[5], (1990, s * 450, 735), (1960, s * 540, 760), c=("F-33", "F-06")[i], n=f"Altavoz trasero {L}", pat=2)
    rama(A, 4, Q[6], (2150, s * 420, 730), (2138, s * 500, 722), c=("F-32", "F-07")[i], n=f"Amortiguador electrónico tras. {L}", pat=6)


def derecho():
    A = "Carrocería derecho"
    aparato("Módulo ABS", (1690, 590, 480), (40, 60, 150))
    aparato("Módulo de la suspensión", (2630, 500, 655), (130, 35, 110))
    K = (170, 690, 470)
    rama(A, 6, (222, 690, 470), (205, 695, 480), K)
    rama(A, 5, K, (185, 690, 440), (200, 662, 425), c="C-36b", n="", pat=0)
    rama(A, 12, K, (125, 692, 400), (115, 688, 300), (150, 682, 170), *estribo(1))
    rama(A, 5, K, (165, 704, 490), (195, 718, 505), (225, 744, 508), c="E-01", n="Unión con la puerta der.", pat=21)
    asientos(A, 1)
    rama(A, 4, sobre(830, 672, 17), sobre(840, 600, 8), sobre(850, 530, 8), sobre(870, 470, 18), c="E-39", n="Amplificador", pat=18)
    Q = [(1400, 664, 318), (1480, 650, 345), (1580, 560, 362), (1700, 455, 420), (1850, 450, 560), (2020, 388, 690), (2150, 375, 712), (2300, 400, 700), (2450, 470, 640), (2650, 550, 580), (2820, 560, 545)]
    costado(A, Q, 1)
    rama(A, 6, Q[2], (1620, 590, 430), (1650, 585, 545), (1676, 588, 562), c="E-12", n="Módulo ABS", pat=35)
    rama(A, 3, Q[2], (1600, 600, 340), (1610, 630, 360), c="8", n="Masa 8", clase="masa")
    rama(A, 3, Q[7], (2330, 470, 730), (2360, 560, 745), c="F-08", n="Luz del maletero", pat=2)
    rama(A, 3.5, Q[7], (2380, 480, 700), (2430, 570, 690), c="F-09", n="Resistencia del ABS", pat=2)
    rama(A, 5, Q[9], (2640, 520, 560), (2655, 500, 580), c="F-12", n="Módulo de la suspensión", pat=16)
    rama(A, 5, Q[9], (2620, 520, 565), (2605, 500, 580), c="F-13", n="Módulo de la suspensión", pat=12)
    rama(A, 5, Q[-1], (2850, 610, 600), (2885, 690, 640), c="F-10", n="Luz trasera der.", pat=5)
    C0 = (2850, 420, 545)
    rama(A, 10, Q[-1], (2840, 500, 545), C0, (2868, 200, 548), (2866, 20, 560), (2850, -40, 590))
    rama(A, 4, C0, (2880, 330, 590), (2888, 300, 625), c="F-11", n="Luz de marcha atrás der.", pat=2)
    rama(A, 3, Q[-1], (2790, 550, 515), (2750, 560, 505), c="F-15", n="Bomba del lavaluneta", pat=2)
    rama(A, 4, Q[8], (2480, 420, 560), (2510, 380, 525), c="F-14", n="Unión con el arnés del tanque", pat=6)
    T = "Tanque y matrícula"
    rama(T, 4, (2513, 374, 512), (2525, 350, 470), (2520, 330, 440), (2470, 260, 425), c="F-16", n="Tanque de gasolina", pat=6)
    rama(A, 4, C0, (2860, 400, 510), (2866, 380, 488), c="F-18", n="Unión con el arnés de la matrícula", pat=3)
    M = (3040, 330, 470)
    rama(T, 4, (2870, 376, 476), (2900, 370, 455), (2990, 350, 452), M, (3050, 260, 485))
    rama(T, 2.5, (3050, 260, 485), (3052, 180, 500), (3052, 130, 505), c="F-17", n="Luz de matrícula der.", pat=2)
    rama(T, 2.5, (3050, 260, 485), (3056, 100, 482), (3056, -60, 482), (3052, -130, 505), c="F-21", n="Luz de matrícula izq.", pat=2)


def tablero():
    A = "Tablero"
    a = (300, -690, 520)
    T = [a, (345, -700, 640), (385, -672, 735), (420, -590, 770), (440, -470, 788), (445, -330, 790), (440, -190, 785), (425, 0, 780), (415, 200, 778), (410, 400, 775), (400, 580, 765), (370, 680, 715), (330, 690, 620), (300, 680, 560)]
    rama(A, 11, *T)
    for k, (c, n, p) in enumerate((("D-41", "Unión con carrocería izquierdo", 4), ("D-42", "Unión con carrocería izquierdo", 22), ("D-43", "Unión con carrocería izquierdo", 10), ("D-44", "Unión con el arnés adaptador", 16), ("D-45", "Unión con el arnés delantero", 15))):
        rama(A, 4, a, (290, -680, 470), (272, -640 - 4 * k, 450 - 24 * k), (258, -620, 440 - 26 * k), c=c, n=n, pat=p)
    for c, i, q, n, p, r in (("D-01", 3, (470, -560, 690), "Interruptor de antinieblas", 10, 3), ("D-02", 2, (395, -640, 772), "Altavoz delantero izq.", 3, 3), ("D-03", 4, (452, -455, 730), "Tablero de instrumentos", 17, 4),
                             ("D-04", 5, (452, -370, 745), "Tablero de instrumentos", 17, 4), ("D-05", 5, (452, -285, 735), "Tablero de instrumentos", 17, 4), ("D-06", 6, (485, -185, 680), "Luneta térmica y suspensión", 12, 3.5),
                             ("D-08", 6, (500, -75, 645), "Luces de emergencia", 10, 3.5), ("D-09", 7, (445, 0, 735), "Relojes centrales", 8, 4), ("D-11", 8, (440, 300, 650), "Luz de la guantera", 2, 2.5),
                             ("D-12", 9, (380, 430, 786), "Sensor de luz", 2, 2.5), ("D-13", 10, (395, 640, 772), "Altavoz delantero der.", 3, 3), ("D-14", 11, (445, 500, 640), "Interruptor de la guantera", 1, 2.5),
                             ("D-15", 12, (285, 652, 600), "Unión con el arnés de control", 10, 4), ("D-16", 12, (285, 652, 575), "Unión con carrocería derecho", 9, 4),
                             ("D-37", 6, (495, -205, 610), "Limpialuneta", 8, 3.5), ("D-39", 3, (490, -545, 640), "Espejos", 9, 3), ("D-40", 3, (490, -590, 640), "Reóstato", 4, 3)):
        p0 = T[i]
        k = tuple(.6 * p0[j] + .4 * q[j] + (12, 0, -6)[j] for j in range(3))
        rama(A, r, p0, k, q, c=c, n=n, pat=p)


def consola():
    A = "Consola"
    aparato("Radio", (470, 0, 395), (130, 178, 50))
    C = [(250, -150, 470), (290, -138, 330), (350, -128, 250), *[sobre(x, y, 11, 400) for x, y in ((480, -95), (565, -90), (650, -88), (740, -82), (830, -76), (915, -76), (1000, -78), (1080, -84))]]
    rama(A, 7, *C)
    rama("Carrocería izquierdo", 6, (300, -170, 600), (270, -165, 540), (250, -150, 470), (290, -140, 420), c="D-47", n="Unión con el arnés del radio", pat=14)
    for c, i, q, n, p in (("D-36", 1, (398, 55, 402), "Radio", 6), ("D-32", 3, (520, 60, 330), "Control de crucero", 6), ("D-33", 2, (400, 70, 260), "Zumbador del cinturón", 2),
                          ("D-30", 3, (570, 40, 280), "Toma de accesorios", 1), ("D-31", 3, (575, 62, 285), "Toma de accesorios", 1), ("D-17", 5, (700, 0, 270), "Luz del cenicero", 2), ("D-18", 6, (740, 40, 268), "Encendedor", 1),
                          ("D-19", 6, (745, 58, 272), "Encendedor", 1), ("D-20", 6, (735, 75, 280), "Luz del encendedor", 2), ("D-21", 7, (850, 45, 290), "Interruptor del asiento", 9), ("D-22", 8, (915, 40, 262), "Unión con carrocería izquierdo", 7),
                          ("D-28", 7, (800, -95, 235), "Freno de mano", 1)):
        p0 = C[i]
        rama(A, 3, p0, tuple((p0[j] + q[j]) / 2 + (0, 0, 14)[j] for j in range(3)), q, c=c, n=n, pat=p)
    # cables ya hechos del radio, sin conector numerado: DIN al amplificador y al cambiador de CD, y antena. Salidas y llegadas, del manual; el recorrido es de vista.
    D = "Audio"
    rama(D, 2.8, (398, 40, 395), (352, 70, 330), (355, 95, 230), *[sobre(x, y, 9, 400) for x, y in ((480, 118), (600, 122), (740, 150), (800, 260), (830, 380))], sobre(850, 440, 20), c="DIN", n="Cable del radio al amplificador", clase="din")
    izq = [(x, y + 20, z + 6) for x, y, z in estribo(-1) if x > 880]
    cola = [(1480, -628, 352), (1580, -540, 370), (1700, -435, 428), (1850, -428, 566), (2020, -366, 696), (2150, -353, 718), (2300, -378, 706), (2450, -448, 646)]
    for k, (r, y, n, fin) in enumerate(((2.8, -20, "Cable del radio al cambiador de CD", (2535, -545, 545)), (2.2, -45, "Cable del radio a la antena", (2520, -630, 625)))):
        rama(D, r, (398, y, 395), (352, -70 - 12 * k, 330), (350, -100 - 8 * k, 230), *[sobre(x, yy - 9 * k, 9, 400) for x, yy in ((470, -130), (600, -140), (720, -160), (800, -300), (850, -480), (880, -610))], *[(a, b + 8 * k, c + 2) for a, b, c in izq + cola], fin, c=("DIN", "ANT")[k], n=n, clase=("din", "antena")[k])
    aparato("Amplificador del radio", (*sobre(930, 465, 0)[:2], sobre(930, 465, 24)[2]), (90, 170, 38))
    aparato("Cambiador de CD", (2570, -545, 585), (150, 60, 90))
    volante()
    B = "Bolsas de aire"
    aparato("Módulo de las bolsas de aire", (1235, 0, 228), (170, 130, 45))
    S = [(470, -372, 620), (420, -345, 560), (330, -270, 440), (300, -205, 320), (330, -165, 215), *[sobre(x, y, 9, 400) for x, y in ((440, -122), (560, -118), (700, -114), (830, -110), (960, -108), (1060, -104))], (1125, -60, 222)]
    rama(B, 5, *S, c="D-23", n="Módulo de las bolsas de aire", pat=14)
    rama(B, 4, S[2], (290, -200, 455), (238, -120, 432), (232, 0, 424), (238, 110, 455), (275, 170, 520), t3(423, 432, 300), c="C-86", n="Bolsa de aire del pasajero", pat=2)
    rama(B, 4, S[0], (485, -365, 640), (500, -360, 662), c="C-57", n="Muelle del volante", pat=4)
    rama(B, 3.5, S[-2], (1105, -80, 232), (1138, -25, 224), c="D-24", n="Módulo de las bolsas de aire", pat=2)
    rama(B, 3.5, S[-2], (1095, -80, 245), (1138, 15, 238), c="D-26", n="Módulo de las bolsas de aire", pat=2)


def volante():
    """Del muelle, en el buje, a los mandos del radio y del crucero, la bocina y la bolsa del conductor."""
    A, C = "Volante", (628, -360, 712)
    aparato("Muelle del volante", (600, -360, 700), (18, 76, 40))
    for c, q, n, p in (("VO1", (640, -442, 722), "Mandos del radio", 6), ("VO2", (640, -278, 722), "Mando de crucero", 2), ("VO3", (636, -330, 660), "Bocina", 1), ("VO4", (646, -385, 742), "Bolsa de aire del conductor", 2)):
        k = tuple((C[j] + q[j]) / 2 for j in range(3))
        rama(A, 2, (612, -360, 702), C, k, q, c=c, n=n, pat=p)


def asiento():
    """Cableado propio del asiento eléctrico del conductor, del conector del piso (E-27) a los motores."""
    A = "Asiento"
    P = lambda x, y, h: sobre(x, y, h, 400)
    z = P(1000, -470, 95)[2]
    M = {"AS5": ("Motor de deslizamiento", (800, -330, z), 2), "AS6": ("Motor de altura delantera", (800, -560, z), 2), "AS7": ("Motor de altura trasera", (1170, -560, z), 2),
         "AS2": ("Motor del apoyo lateral", (1290, -440, z + 230), 2), "AS3": ("Motor del apoyo lumbar", (1280, -360, z + 160), 2), "AS8": ("Final de carrera del deslizamiento", (900, -300, z), 3), "AS9": ("Finales de carrera de la altura", (1010, -300, z), 6)}
    for c, (n, (x, y, h), p) in M.items():
        aparato(n, (x - 48 if x < 850 else x + 45, y, h), (56, 44, 44) if n.startswith("Motor") else (50, 34, 22))
    aparato("Mando del asiento", (960, -634, z + 45), (120, 22, 45))
    N = (960, -470, z - 5)
    rama(A, 5, P(925, -470, 22), (945, -470, z - 40), N, (960, -540, z + 5), (960, -596, z + 40), c="AS4", n="Mando del asiento", pat=14)
    rama(A, 4, N, (880, -465, z), (850, -450, z))
    for c, i in (("AS5", (850, -450, z)), ("AS6", (850, -450, z)), ("AS8", N), ("AS9", N)):
        n, q, p = M[c]
        d = 1 if q[0] < 850 else -1
        rama(A, 2.5, i, ((i[0] + q[0]) / 2 + 10 * d, (i[1] + q[1]) / 2, z + 6), (q[0] + 30 * d, q[1], z), q, c=c, n=n, pat=p)
    rama(A, 4, N, (1040, -475, z), (1090, -480, z))
    rama(A, 2.5, (1090, -480, z), (1125, -530, z + 4), M["AS7"][1], c="AS7", n=M["AS7"][0], pat=2)
    rama(A, 3, (1090, -480, z), (1130, -440, z), (1170, -405, z + 5), c="AS1", n="Unión con el respaldo", pat=4)
    R = (1240, -400, z + 60)
    rama(A, 3, (1196, -405, z + 5), (1222, -402, z + 20), R)
    for c, q in (("AS2", (1252, -425, z + 170)), ("AS3", (1250, -378, z + 115))):
        rama(A, 2.5, R, q, M[c][1], c=c, n=M[c][0], pat=2)


def puertas():
    A = "Puertas"
    for s in (-1, 1):
        f, L = (der, "der.") if s > 0 else ((lambda p: p), "izq.")
        cod = dict(zip("espejo altavoz motor mando luz llave pestillo".split(), ("E-33 E-29 E-35 E-34 E-25 E-23 E-22" if s < 0 else "E-03 E-04 E-08 E-06 E-09 E-10 E-11").split()))
        q = lambda *a: f(pu(*a))
        H = q(345, 690, 808)
        rama(A, 8, f((238, -746, 508)), f((255, -785, 508)), q(325, 683, 808), H)
        rama(A, 4, H, q(345, 655, 808), q(385, 655, 800), q(391, 622, 782), c=cod["espejo"], n=f"Espejo {L}", pat=5)
        rama(A, 4, H, q(342, 730, 808), q(375, 743, 800), q(412, 742, 776), q(418, 718, 776), c=cod["altavoz"], n=f"Altavoz de la puerta {L}", pat=2)
        rama(A, 7, H, q(360, 662, 808), q(420, 685, 795), q(500, 681, 782), q(590, 690, 782))
        rama(A, 4, q(390, 670, 782), q(420, 652, 776), q(441, 647, 776), c=cod["mando"], n=f"Mando del elevalunas {L}", pat=9)
        rama(A, 4, q(590, 690, 782), q(585, 700, 780), q(565, 705, 776), c=cod["motor"], n=f"Motor del elevalunas {L}", pat=2)
        rama(A, 5, q(590, 690, 782), q(650, 694, 782), q(740, 698, 782), q(752, 690, 815))
        rama(A, 3, q(650, 694, 782), q(652, 745, 780), q(672, 748, 776), q(675, 732, 776), c=cod["luz"], n=f"Luz de la puerta {L}", pat=2)
        rama(A, 3, q(752, 690, 815), q(757, 676, 822), q(764, 668, 826), c=cod["llave"], n=f"Interruptor de la llave {L}", pat=3)
        rama(A, 3.5, q(752, 690, 815), q(745, 742, 815), q(758, 742, 818), q(763, 716, 818), c=cod["pestillo"], n=f"Seguro eléctrico {L}", pat=4)


def techo():
    A = "Techo"
    R = [(272, -690, 600), (300, -700, 700), (345, -690, 755), (470, -634, 826), (640, -578, 918), (800, -528, 1000), (870, -500, 1035), (890, -380, 1048), (880, -150, 1056), (878, 0, 1058), (880, 180, 1056), (888, 330, 1050)]
    rama(A, 5, *R, (884, 380, 1036), c="E-07", n="Luz del espejo de cortesía der.", pat=1)
    rama(A, 3, R[7], (885, -350, 1040), (872, -330, 1030), c="E-02", n="Luz del espejo de cortesía izq.", pat=1)
    rama(A, 3, R[9], (900, 15, 1048), (922, 20, 1040), c="E-05", n="Luz de techo", pat=2)


def porton():
    import carroceria_3000gt as k
    A = "Portón"
    z = lambda x, y, d=26: (x, y, float(np.ravel(k.z_porton(np.array([float(x)]), np.array([float(y)])))[0]) - d)
    U = [(1845, -596, 812), (1800, -590, 880), (1730, -560, 965), (1660, -500, 1030), (1625, -425, 1055), (1640, -360, 1072), (1700, -370, 1070)]
    rama(A, 6, *U, z(1760, -455), z(1900, -492), z(2150, -522), z(2400, -528), z(2600, -520), z(2740, -480), z(2800, -250), z(2790, -60))
    rama(A, 5, (1880, -601, 802), (1840, -596, 860), (1790, -582, 920), U[2])
    rama(A, 3, U[4], (1610, -350, 1040), (1600, -250, 1038), c="F-01", n="Temperatura interior", pat=2)
    rama(A, 4, z(1900, -492), z(1960, -470, 34), z(1990, -440, 22), c="F-02", n="Luneta térmica (+)", pat=1)
    rama(A, 4, z(2790, -60), z(2780, 0, 45), z(2760, 30, 55), c="F-03", n="Motor del limpialuneta", pat=3)
    rama(A, 3, z(2800, -250), z(2830, -200, 26), z(2850, -170, 20), c="11", n="Masa 11", clase="masa")
    rama(A, 3.5, z(2790, -60), z(2850, 40), z(2880, 200), z(2890, 260, 24), c="F-04", n="Tercera luz de freno", pat=2)
    D = "Portón, antena"       # aparte del audio, para que se oculte con el portón. De la antena impresa en la luneta al amplificador del radio: el manual da las dos puntas; el camino por la bisagra derecha es estimado
    rama(D, 2.2, z(1960, 440, 22), z(1900, 475, 30), z(1760, 455), (1700, 370, 1070), (1640, 360, 1072), (1625, 425, 1055), (1660, 500, 1030), (1730, 560, 965), (1800, 590, 880), (1845, 596, 812), (1880, 560, 745), (1930, 470, 700),
         (1850, 428, 566), (1700, 435, 428), (1580, 540, 370), (1480, 628, 352), *[(x, y - 20, h + 6) for x, y, h in reversed(estribo(1)) if x > 860], sobre(850, 600, 10), sobre(846, 540, 10), sobre(852, 505, 20), c="ANT", n="Cable de la antena de la luneta al amplificador", clase="antena")
    rama(A, 3.5, z(2790, -60), z(2790, 150), z(2760, 400), z(2700, 500), z(2600, 545), z(2500, 530, 22), c="F-05", n="Luneta térmica (−)", pat=1)


# códigos de las láminas 42 a 58 que este coche no lleva, o que ya trae el motor
NO_LLEVA = {
    "turbo, tracción total o dirección a las cuatro ruedas": "A-23 A-30 A-51 A-69 A-70 A-71 A-72 A-78 B-28 C-87 C-88 D-10 D-27 E-13",
    "suspensión, alerón o escape activos del VR-4": "A-57 C-03 D-29 D-38 F-26 F-27 F-28 F-29",
    "caja automática": "A-52 A-53 A-54 C-45 C-46 C-47 C-48",
    "California": "A-21 A-22 B-16 B-19 B-44 B-45 C-90",
    "convertible": "A-79 C-91 D-48 D-49 D-50 E-40 E-41 E-42 E-43 E-44 E-50 E-51",
    "otros años": "A-44 B-03 B-04 B-46 C-06 C-13 C-85 C-92 C-93 C-94 C-95 D-25 D-34 D-35 D-51 D-52 D-53 F-36 F-37 F-38 F-39",
    "aire acondicionado manual": "C-18 C-19 C-20 C-24 C-25 C-26 C-41",
    "techo corredizo, desde 1995": "E-45 E-46 E-47 E-48 E-49",
    "arnés del teléfono, opcional": "D-46",
    "inyectores: los trae el motor": "B-11 B-12 B-13 B-31 B-32 B-33",
    "sin conector o sin nombre en la lista": "A-08 A-32 A-42 A-59 A-60 A-74 A-75 B-26 B-27 B-39 B-42 B-43 C-75 D-07 E-36",
}


def define():
    RAMAS.clear(), APARATOS.clear()
    for h in (delantero, control, bateria, izquierdo, derecho, tablero, consola, asiento, puertas, techo, porton):
        h()
    vistos = [c for _, _, _, c, _, p, _ in RAMAS if c and p and c not in ("ABS", "DIN", "ANT")]
    assert len(vistos) == len(set(vistos)), {c for c in vistos if vistos.count(c) > 1}
    for _, _, _, c, _, p, clase in RAMAS:
        if c and p and clase == "enchufe":
            assert p == len(CONECTORES[c.rstrip("b")][0]), (c, p, "huecos en el manual:", len(CONECTORES[c.rstrip("b")][0]))
    hay = {c.rstrip("b") for c in vistos if "-" in c} | {n[:4] for n in APARATOS if n[4:5] == "X"}
    fuera = {c for t in NO_LLEVA.values() for c in t.split()}
    todos = {f"{l}-{i:02d}" for l, n in dict(A=79, B=46, C=95, D=53, E=51, F=40).items() for i in range(1, n + 1)}
    assert {c[:4] for c in CONECTORES} <= hay | set(vistos), {c[:4] for c in CONECTORES} - hay - set(vistos)
    assert not hay & fuera and hay | fuera == todos, (hay & fuera, todos ^ (hay | fuera))


# ---------- piezas de alrededor ----------
# del motor: lo de dentro no se ve, y lo del banco de aprendizaje (batería, tanque, computadora, filtro...) aquí va en su sitio del coche
FUERA = ("casquillos", "tapones_", "bancada", "tornillos_banc", "cojinetes", "valvulas_b", "asientos", "guias", "muelles", "platillos", "taques", "balancines", "arboles", "tapas_leva", "tornillos_b-", "tornillos_b1", "tornillos_culata",
         "pasadores", "junta_b", "aros_junta", "ciguenal", "bielas", "tornillos_biela", "pistones", "segmentos", "bulones", "tapa_reten", "reten", "tornillos_reten", "volante", "corona", "chaveta", "colador", "rotor", "nucleo", "bobinas_iny",
         "disco_emb", "forros", "prensa", "diafragma", "tapa_embrague", "tornillos_embrague", "tornillos_volante", "deposito", "bomba_gasolina", "bateria", "bornes_bateria", "cable_positivo", "cable_negativo", "computadora", "conector_c", "conector_e",
         "trabas", "caja_reles", "fusibles", "rotulo_ecu", "toma_vacio", "tablero", "bombin", "llave", "mazo", "filtro_gasolina", "soporte_filtro_gas", "tuberias_gas", "lineas_gas", "retorno_gas", "abrazaderas", "manguera_aire", "medidor_aire",
         "caja_filtro", "filtro_aire", "patas_filtro", "resonador", "manguera_respiradero", "manguera_vacio", "tornillos_banco", "cobre", "rodete", "excentrica", "aspa", "vastago", "valvula_alivio", "cera", "aguja", "termostato", "lineas_", "piñon", "pinon",
         "tubos_compresor", "manguera_compresor")
MANGUERA = [(-545, 338, 640), (-520, 312, 648), (-440, 285, 668), (-330, 268, 685), (-250, 225, 682), (-214, 185, 677), (-210, 160, 675)]   # del medidor de aire a la mariposa
CABLES_MOTOR = {"cables_inyector": "Control del motor", "conectores_inyector": None, "enchufes_inyector": None, "cables_bujia": "Bujías", "capuchones": "Bujías"}


def bases(sal):
    """Mallas del chasis con sus piezas atornilladas y del motor con la caja, en mm del coche. Tardan unos 5 minutos: se guardan en SALIDA."""
    f = sal / "chasis.pkl"
    if not f.exists():
        import carroceria_3000gt
        carroceria_3000gt.todo()
        f.write_bytes(pickle.dumps(carroceria_3000gt.c.PIEZAS))
    chasis = pickle.loads(f.read_bytes())
    f = sal / "motor.pkl"
    if not f.exists():
        import caja_6g72, completo_6g72, electrico_6g72
        from motor_6g72_fundido import triangulos
        p, propio = completo_6g72.piezas(2.0)
        o = {n: (*triangulos(a, b)[:2], propio.get(n)) for n, (a, b) in p.items()}
        o |= {n: (*triangulos(a, ())[:2], None) for n, a in electrico_6g72.piezas(*[g for g in electrico_6g72.GRUPOS if g != "banco"]).items()}
        o |= {n: (*triangulos(a[0] if isinstance(a, tuple) else a, ())[:2], None) for n, a in caja_6g72.piezas().items()}
        f.write_bytes(pickle.dumps(o))
    motor = {n: (np.c_[-460 - v[:, 1], v[:, 0] - 100, v[:, 2] + 275], t, mat) for n, (v, t, mat) in pickle.loads(f.read_bytes()).items() if not n.startswith(FUERA)}
    return chasis, motor


# ---------- trazado ----------
def suave(p, paso):
    """Curva de Catmull-Rom centrípeta por los puntos, con muestras cada `paso` mm."""
    p = np.asarray(p, float)
    p = p[np.r_[True, np.linalg.norm(np.diff(p, axis=0), axis=1) > 1]]
    q = np.vstack([2 * p[0] - p[1], p, 2 * p[-1] - p[-2]])
    t = np.r_[0, np.cumsum(np.sqrt(np.linalg.norm(np.diff(q, axis=0), axis=1)))]
    s = []
    for i in range(1, len(q) - 2):
        u = np.linspace(t[i], t[i + 1], max(int(np.linalg.norm(q[i + 1] - q[i]) / 4), 3), endpoint=False)[:, None]
        a = [((t[j + 1] - u) * q[j] + (u - t[j]) * q[j + 1]) / (t[j + 1] - t[j]) for j in (i - 1, i, i + 1)]
        b = [((t[j + 2] - u) * a[k] + (u - t[j]) * a[k + 1]) / (t[j + 2] - t[j]) for k, j in enumerate((i - 1, i))]
        s.append(((t[i + 1] - u) * b[0] + (u - t[i]) * b[1]) / (t[i + 1] - t[i]))
    return reparte(np.vstack([*s, p[-1]]), paso)


def reparte(p, paso):
    d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]
    x = np.linspace(0, d[-1], max(int(d[-1] / paso), 3) + 1)
    return np.c_[[np.interp(x, d, p[:, j]) for j in range(3)]].T


class Solidos:
    """Lo que un cable no puede atravesar."""
    def __init__(self, piezas):
        self.piezas = piezas
        v, t, self.de, n = [], [], [], 0
        for k, (V, F) in piezas.items():
            v.append(V), t.append(np.asarray(F) + n), self.de.extend([k] * len(F))
            n += len(V)
        self.arbol = BVHTree.FromPolygons(np.vstack(v).tolist(), np.vstack(t).tolist(), all_triangles=True)

    def aparta(self, p, r, vueltas=14):
        """Separa el cable de las chapas que toca; las puntas no se mueven."""
        p = p.copy()
        for _ in range(vueltas):
            mueve, n = np.zeros_like(p), 0
            for i in range(2, len(p) - 2):
                c, _, _, d = self.arbol.find_nearest(p[i], r + 2)
                if c is not None and d > 1e-3:
                    mueve[i] = (p[i] - np.array(c)) / d * (r + 2 - d)
                    n += 1
            if not n:
                break
            p += mueve
            p[2:-2] = .5 * p[2:-2] + .25 * (p[1:-3] + p[3:-1])
        return p

    def cruces(self, p):
        """[(punto, dirección, pieza)] donde el eje del cable pasa de un lado a otro de una chapa."""
        s = []
        for a, b in zip(p[:-1], p[1:]):
            d = b - a
            l = np.linalg.norm(d)
            c, _, i, _ = self.arbol.ray_cast(a, d / l, l)
            if c is not None:
                s.append((np.array(c), d / l, self.de[i]))
        return s


def marcos(p):
    """Tangente y dos perpendiculares que no giran a lo largo de la línea."""
    t = np.gradient(p, axis=0)
    t /= np.linalg.norm(t, axis=1)[:, None]
    u = np.cross(t[0], (0, 0, 1) if abs(t[0][2]) < .9 else (1, 0, 0))
    U = []
    for k in t:
        u = u - k * (u @ k)
        u /= np.linalg.norm(u)
        U.append(u)
    U = np.array(U)
    return t, U, np.cross(t, U)


def tubo(p, r, n=12, tapa=True):
    """Malla de un tubo; r, un número o uno por punto."""
    t, u, w = marcos(p)
    a = np.linspace(0, 2 * np.pi, n, endpoint=False)
    r = np.broadcast_to(r, len(p))
    v = (p[:, None] + r[:, None, None] * (np.cos(a)[None, :, None] * u[:, None] + np.sin(a)[None, :, None] * w[:, None])).reshape(-1, 3)
    i, j = np.meshgrid(np.arange(len(p) - 1), np.arange(n), indexing="ij")
    c = np.stack([i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j], -1).reshape(-1, 4).tolist()
    if tapa:
        c += [list(range(n))[::-1], list(range(len(v) - n, len(v)))]
    return v, c


def bloque(o, ejes, medidas, bisel=1.0):
    """Caja con cantos matados: `medidas` a lo largo de cada eje."""
    ejes, h = np.asarray(ejes), np.asarray(medidas) / 2
    b = min(bisel, h.min() * .6)
    pts = np.array([[s[k] * (h[k] - (b if k != e else 0)) for k in range(3)] for s in np.ndindex(2, 2, 2) for s in [np.array(s) * 2 - 1] for e in range(3)])
    from scipy.spatial import ConvexHull
    q = ConvexHull(pts)
    c = [f[::-1].tolist() if np.dot(np.cross(pts[f[1]] - pts[f[0]], pts[f[2]] - pts[f[0]]), e[:3]) < 0 else f.tolist() for f, e in zip(q.simplices, q.equations)]
    return pts @ ejes + o, c


class Montones(dict):
    """Junta mallas por (objeto, material)."""
    def pon(self, clave, forma, *medidas):
        v, c = forma(*medidas)
        V, C = self.setdefault(clave[:2], ([], []))
        n = sum(len(x) for x in V)
        V.append(v)
        C.extend([[i + n for i in f] for f in c])

    def alveolos(self, *_):
        """En las imágenes no se ven: solo los lleva la versión exacta."""


class Exactos:
    """Lo mismo que `Montones`, en sólidos exactos: {rama: [(material, sólido, nombre del cable)]}."""
    def __init__(self):
        self.s = {}

    def pon(self, clave, forma, *a):
        import build123d as cad
        if forma is bloque:
            o, (t, u, w), medidas, *b = a
            b = min(b[0] if b else 1, min(medidas) * .3)
            x = cad.Box(*map(float, medidas))
            x = cad.Plane(tuple(map(float, o)), tuple(map(float, t)), tuple(map(float, w))) * cad.chamfer(x.edges().filter_by(cad.Axis.X), b)
        else:
            p, r, *n = a
            p = [tuple(map(float, q)) for q in p]
            if len(p) == 2:
                eje = cad.Line(*p)
            else:       # arcos tangentes y no una curva libre: el archivo pesa una décima parte
                tramos, t = [], np.subtract(p[1], p[0])
                for i, j in zip(p[:-2:2], p[2::2]):
                    d = np.subtract(j, i)
                    recto = np.linalg.norm(np.cross(t, d)) < 1e-4 * np.linalg.norm(t) * np.linalg.norm(d)
                    tramos.append((cad.Line(i, j) if recto else cad.TangentArc(i, j, tangent=tuple(t))).edge())
                    t = np.array(tuple(tramos[-1] % 1))
                eje = cad.Wire(tramos)
            x = cad.sweep(cad.Plane(p[0], z_dir=eje % 0) * (cad.RegularPolygon(float(r), 6) if n == [6] and len(p) == 2 else cad.Circle(float(r))), path=eje)
        self.s.setdefault(self.k, []).append((clave[1], x, *clave[2:]))

    def alveolos(self, centros, ejes, lado):
        """Funde las dos cajas del enchufe y le abre los huecos del manual en la boca."""
        import build123d as cad
        a, b, *resto = self.s[self.k]
        x = a[1] + b[1]
        for o in centros:
            x -= cad.Plane(tuple(map(float, o)), tuple(map(float, ejes[0])), tuple(map(float, ejes[2]))) * cad.Box(14, lado, lado)
        self.s[self.k] = [("enchufe", x), *resto]


def terminal(M, arnes, p, r, c, pat, clase, k):
    """Punta de una rama: hilos sueltos y enchufe, terminal de masa o sensor. Devuelve cuántos puntos se comen los hilos."""
    t = p[-1] - p[-3]
    t /= np.linalg.norm(t)
    u = np.cross(t, (0, 0, 1) if abs(t[2]) < .85 else (0, 1, 0))
    u /= np.linalg.norm(u)
    w = np.cross(t, u)
    if clase == "sensor":
        M.pon((arnes, "enchufe"), tubo, np.array([p[-1] - t * 8, p[-1] + t * 22]), 7, 20)
        M.pon((arnes, "metal"), tubo, np.array([p[-1] + t * 21, p[-1] + t * 27]), 5, 20)
        return 0
    if clase in ("din", "antena"):      # clavija redonda en cada punta del cable; el manual no la dibuja: forma estimada
        R, L = (6.6, 10) if clase == "din" else (4.4, 14)
        for o, d in ((p[-1], t), (p[0], (p[0] - p[2]) / np.linalg.norm(p[0] - p[2]))):
            M.pon((arnes, "enchufe"), tubo, np.array([o - d * 16, o + d * 6]), R + 1, 20)
            M.pon((arnes, "metal"), tubo, np.array([o + d * 5, o + d * (6 + L)]), R, 20)
            if clase == "antena":
                M.pon((arnes, "metal"), tubo, np.array([o + d * (5 + L), o + d * (16 + L)]), 1.6, 12)
        return 0
    if clase == "masa":      # ojal: casquillo, pala y tornillo
        R = max(r * 1.7, 6)
        M.pon((arnes, "metal"), tubo, np.array([p[-1] - t * R * 2.6, p[-1] - t * R * .8]), r * 1.12, 16)
        M.pon((arnes, "metal"), tubo, np.array([p[-1] - w * 1.2, p[-1] + w * 1.2]), R, 28)
        M.pon((arnes, "metal"), tubo, np.array([p[-1] + w * 1.1, p[-1] + w * (R * .55 + 1)]), R * .62, 6)
        return 0
    u, w = -u, -w       # la traba y la raya de cada hilo, hacia arriba
    huecos, col, filas, hilos = CONECTORES[c.rstrip("b")]
    paso = 3.4 if pat > 8 else 4.4
    A, H, L = col * paso + 5, filas * paso * 1.25 + 5, 24
    o = p[-1]
    M.pon((arnes, "enchufe"), bloque, o + t * L * .32, (t, u, w), (L * .64, A, H), 1.2)
    M.pon((arnes, "enchufe"), bloque, o + t * L * .78, (t, u, w), (L * .5, A + 3, H + 3), 1.4)
    M.pon((arnes, "traba"), bloque, o + t * L * .5 + w * (H / 2 + 1.4), (t, u, w), (L * .62, min(A * .45, 9), 2.4), .6)
    M.alveolos([o + t * L * 1.03 + u * (x - (col - 1) / 2) * paso + w * ((filas - 1) / 2 - y) * paso * 1.25 for x, y in huecos], (t, u, w), paso * .62)
    # hilos: del final de la funda a cada patilla que lleva cable en los diagramas
    n = max(3, round(45 / np.linalg.norm(p[-1] - p[-2])))
    n = min(n, len(p) // 2)
    a = p[-n - 1]
    ta = p[-n] - p[-n - 2]
    ta /= np.linalg.norm(ta)
    d = np.linalg.norm(o - a)
    for j, (i, (pin, mm, base, raya)) in enumerate(sorted(hilos.items())):
        x, y = huecos[i]
        fin = o + u * (x - (col - 1) / 2) * paso + w * ((filas - 1) / 2 - y) * paso * 1.25
        g = 2.4 * j
        ini = a + (u * math.cos(g) + w * math.sin(g)) * r * .55 * math.sqrt((j + .5) / len(hilos))
        s = np.linspace(0, 1, 9)[:, None]
        q = (1 - s) ** 3 * ini + 3 * s * (1 - s) ** 2 * (ini + ta * d * .4) + 3 * s ** 2 * (1 - s) * (fin - t * d * .4) + s ** 3 * fin
        R = FORRO[mm] / 2
        nombre = f"pin {pin}, {mm:g} mm2 {COLOR[base][0]}" + (f" con raya {COLOR[raya][0]}" if raya else "")
        M.pon((arnes, COLOR[base][1], nombre), tubo, q, R, 8)
        if raya:
            M.pon((arnes, COLOR[raya][1], nombre + ", raya"), tubo, q + w * R * .72, R * .42, 6)
    return n


def traza(solidos):
    """[(arnés, radio, línea, código, patillas, clase, índice)] y los cruces de chapa de cada rama."""
    s, cruces = [], []
    for k, (a, r, pts, c, n, pat, clase) in enumerate(RAMAS):
        p = solidos.aparta(suave(pts, 9), r)
        cruces += [(k, *x) for x in solidos.cruces(p)]
        s.append((a, r, p, c, pat, clase, k))
    return s, cruces


def mallas(trazos, cruces, puntas=None, paso=1.25):
    """{(arnés, material): malla}. `puntas`: un `Exactos` que se queda con enchufes, hilos y terminales; `paso`: el del corrugado, 1.25 o 2.5
    (este con el anillo más suave: 3D Builds pinta de negro cada canto vivo)."""
    M = Montones()
    for a, r, p, c, pat, clase, k in trazos:
        if puntas:
            puntas.k = k
        corta = terminal(puntas or M, a, p, r, c, pat, clase, k) if c and pat else 0
        q = p[:len(p) - corta] if corta else p
        if len(q) < 3:
            continue
        if r >= 5 and a not in ("Batería", "Bujías"):      # funda corrugada: un anillo cada 5 mm
            q = reparte(suave(q, 5), paso)
            i = np.arange(len(q)) * round(paso / 1.25) % 4
            M.pon((a, "funda"), tubo, q, r * np.where((i == 0) | (i == 3), .93, 1.04) if paso < 2 else r - np.where(i == 0, min(.11 * r, .55), 0), 14)
        else:
            M.pon((a, "funda"), tubo, suave(q, 4 if paso < 2 else 8), r, 12)
        if r >= 5:                                          # abrazaderas de plástico y cinta en las puntas
            q = reparte(q, 9)
            t = marcos(q)[0]
            for i in range(14, len(q) - 8, 26):
                M.pon((a, "traba"), tubo, np.array([q[i] - t[i] * 3.2, q[i] + t[i] * 3.2]), r * 1.18, 20)
            for i in (1, len(q) - 2):
                M.pon((a, "cinta"), tubo, np.array([q[i] - t[i] * 9, q[i] + t[i] * 9]), r * 1.1, 18)
    puestos = []
    for k, c, t, _ in cruces:                               # una goma por agujero, no una por chapa
        r = RAMAS[k][1]
        if r >= 3 and RAMAS[k][0] != "Techo" and all(np.linalg.norm(c - x) > 45 for x in puestos):
            puestos.append(c)
            M.pon((RAMAS[k][0], "goma"), tubo, np.array([c - t * 9, c - t * 4, c - t * 3.9, c + t * 3.9, c + t * 4, c + t * 9]), np.array([1.25, 1.3, 1.9, 1.9, 1.3, 1.25]) * (r + 1), 28)
    return {k: (np.vstack(v), c) for k, (v, c) in M.items()}


def comprueba(sal):
    """Traza todo y dice largo, conectores y chapas que se cruzan."""
    global SOLIDOS
    chasis, motor = bases(sal)
    todas = {n: (V, F) for n, (V, F, _) in chasis.items() if not n.startswith(("Puntos de s", "Sellador"))}
    todas |= {n: (V, F) for n, (V, F, _) in motor.items() if n not in CABLES_MOTOR and len(F) < 170_000}
    SOLIDOS = Solidos(todas)
    define()
    trazos, cruces = traza(SOLIDOS)
    cruces = [c for c in cruces if c[3] in chasis]
    largo = {}
    for a, r, p, *_ in trazos:
        largo[a] = largo.get(a, 0) + np.linalg.norm(np.diff(p, axis=0), axis=1).sum() / 1000
        assert np.isfinite(p).all()
    con = [r for r in RAMAS if r[3] and r[5] and r[6] == "enchufe" and not r[3].endswith("b")]
    print(f"{len(con)} conectores, {len({r[3] for r in RAMAS if r[6] == 'masa'})} terminales de ojal, {sum(largo.values()):.1f} m:", {k: round(v, 1) for k, v in largo.items()})
    return chasis, motor, trazos, cruces


# ---------- escena ----------
def objeto(e, n, v, c, mat, angulo=35):
    o = e.malla(n, (np.asarray(v) / 1000).tolist(), c if isinstance(c, list) else np.asarray(c).tolist(), mat)
    o.data.shade_smooth()
    o.data.set_sharp_from_angle(angle=math.radians(angulo))
    return o


def rotula(ruta, cam, puntos, visible):
    """Copia de la imagen con el código de cada conector que se ve, sin que se pisen. Al lado del enchufe, con una raya fina."""
    from bpy_extras.object_utils import world_to_camera_view as ve
    from PIL import Image, ImageDraw, ImageFont
    im = Image.open(ruta).convert("RGB")
    W, H = im.size
    d, f = ImageDraw.Draw(im), ImageFont.truetype("DejaVuSans-Bold.ttf", round(W / 145))
    puestos, sitios = [], []
    for c, p, tono in puntos:
        x, y, z = ve(bpy.context.scene, cam, Vector(p) / 1000)
        if z > 0 and .01 < x < .99 and .01 < y < .99 and visible(p):
            sitios.append((x * W, (1 - y) * H, c, tono))
    u = W / 145
    for x, y, c, _ in sitios:
        puestos.append((x - u * .5, y - u * .5, x + u * .5, y + u * .5))
    n = 0
    for x, y, c, tono in sorted(sitios, key=lambda k: k[1]):
        w, h = d.textlength(c, f) + u * .8, u * 1.35
        for r in np.arange(1.6, 14, .8) * u:
            for g in np.radians((0, 180, -35, 215, 35, 145, -90, 90, -65, 245, 65, 115)):
                a, b = x + r * math.cos(g) + (0 if math.cos(g) > .1 else -w if math.cos(g) < -.1 else -w / 2), y + r * math.sin(g) - h / 2
                q = (a, b, a + w, b + h)
                if a > 4 and b > 4 and q[2] < W - 4 and q[3] < H - 4 and not any(q[0] < k[2] and k[0] < q[2] and q[1] < k[3] and k[1] < q[3] for k in puestos):
                    break
            else:
                continue
            break
        else:
            continue
        puestos.append(q)
        n += 1
        d.line([(x, y), (min(max(x, a), a + w), min(max(y, b), b + h))], fill="#f4f4f2", width=max(1, round(u / 9)))
        d.rounded_rectangle(q, u * .3, fill="#14161a", outline=tono, width=max(1, round(u / 9)))
        d.text((a + u * .4, b + h / 2), c, "#ffffff", f, "lm")
    im.save(ruta.with_name(ruta.stem + "_codigos.png"))
    print(f"  {n} códigos rotulados de {len(sitios)} a la vista")


def leyenda(ruta, trazos):
    """Copia de la imagen con el nombre, los metros y los conectores de cada arnés."""
    from PIL import Image, ImageDraw, ImageFont
    im = Image.open(ruta).convert("RGB")
    u = im.size[0] / 130
    if len(TONO) > 20:      # con tantos renglones la lista pisa el coche: más lienzo a la izquierda
        im = Image.fromarray(np.pad(np.asarray(im), ((0, 0), (round(u * 22), 0), (0, 0)), "edge"))
    d = ImageDraw.Draw(im)
    f, g, h = (ImageFont.truetype(f"DejaVuSans{b}.ttf", round(u * k)) for b, k in (("-Bold", 1.9), ("", 1.15), ("", .95)))
    d.text((u * 3, u * 2.6), "Mitsubishi 3000GT SL 1994", "#ffffff", f)
    d.text((u * 3, u * 5.2), SUBTITULO, "#b9c0c9", g)
    nombre = {"Batería": "Batería y arranque", "Bujías": "Cables de bujía", "Carrocería izquierdo": "Carrocería, lado izquierdo", "Carrocería derecho": "Carrocería, lado derecho", "Tablero": "Tablero de instrumentos", "Delantero": "Delantero y capó"}
    y = u * 8.4
    for a, tono in TONO.items():
        if a == "Capó":
            continue
        t = [k for k in trazos if k[0] == a or (a == "Delantero" and k[0] == "Capó")]
        l, c = sum(np.linalg.norm(np.diff(k[2], axis=0), axis=1).sum() for k in t) / 1000, sum(k[5] == "enchufe" and bool(k[3]) and bool(k[4]) and not k[3].endswith("b") for k in t)
        d.rounded_rectangle((u * 3, y + u * .15, u * 5.4, y + u * 1.05), u * .4, fill=tono)
        d.text((u * 6.4, y + u * .6), nombre.get(a, a), "#f1f2f4", g, "lm")
        if t:
            d.text((u * 25.5, y + u * .6), f"{l:.1f} m".replace(".", ",") + (f" · {c} conectores" if c else ""), "#9aa2ad", h, "lm")
        y += u * 1.95
    im.save(ruta.with_name(ruta.stem + "_leyenda.png"))


def escena(chasis, motor, trazos, cruces):
    """Cables, cajas, chasis y motor en Blender, en metros. Devuelve los objetos por grupo."""
    import estudio3d as e
    e.nueva()
    fijo = {"enchufe": ("plastico", "#d8d5cb", .42), "traba": ("plastico", "#2a2c30", .45), "cinta": ("mate", "#141517", .6), "goma": ("goma", "#1a1b1d", .65), "metal": ("acero", "#c9c8c4", .28)}
    mats, G = {}, {k: {} for k in ("cables", "aparatos", "chasis", "motor")}
    for (a, k), (v, c) in mallas(trazos, cruces).items():
        if (a if k == "funda" else k) not in mats:
            mats[a if k == "funda" else k] = e.material("plastico", TONO[a], Roughness=.38) if k == "funda" else e.material(fijo[k][0], fijo[k][1], Roughness=fijo[k][2]) if k in fijo else e.material("plastico", k, Roughness=.4)
        G["cables"][f"{a} {k}"] = objeto(e, f"{a} {k}", v, c, mats[a if k == "funda" else k], 50)
    caja, tapa, rele = e.material("plastico", "#3a3d43", Roughness=.5), e.material("plastico", "#24262a", Roughness=.42), e.material("plastico", "#15171a", Roughness=.35)
    for n, (o, (a, b, h)) in APARATOS.items():
        es_rele = min(a, b, h) <= 26 and "X" in n[:6]
        G["aparatos"][n] = objeto(e, n, *bloque(np.array(o, float), np.eye(3), (a, b, h), 3), rele if es_rele else caja, 20)
        if not es_rele and h > 40:      # borde de la tapa
            G["aparatos"][n + " tapa"] = objeto(e, n + " tapa", *bloque(np.array(o, float) + (0, 0, h * .28), np.eye(3), (a + 5, b + 5, 6), 2), tapa, 20)
    for n, partes in PRODUCTOS.items():
        for i, (parte, tono, x) in enumerate(partes):
            v, t = x.tessellate(.15)
            G["aparatos"][f"{n} {i}"] = objeto(e, f"{n}, {parte}", [tuple(q) for q in v], [list(k) for k in t], e.material("plastico", tono, Roughness=.4), 30)
    q = reparte(suave(MANGUERA, 5), 3)
    onda = 33 + 2.2 * np.sin(np.arange(len(q)) * 1.05) * (np.abs(np.linspace(-1, 1, len(q))) < .8)
    G["motor"]["manguera de aire"] = objeto(e, "Manguera de aire", *tubo(q, onda, 40), e.material("goma", "#1c1d20", Roughness=.6), 60)
    for y, tono in ((335, "#c22a22"), (335, "#2b2d31")):
        x = -292 if tono == "#c22a22" else -118
        G["aparatos"][f"borne {x}"] = objeto(e, f"Borne {x}", *tubo(np.array([(x, y, 636), (x, y, 645), (x, y, 645.1), (x, y, 663)], float), np.array([14, 14, 9, 8]), 28), e.material("plastico", tono), 30)
    pintura = e.material("acero", "#b9bdc1", Metallic=0, Roughness=.5)
    for n, (V, F, _) in chasis.items():
        if not n.startswith(("Puntos de s", "Sellador")):
            G["chasis"][n] = objeto(e, n, V, F, pintura, 28)
    metal = {}
    for n, (V, F, m_) in motor.items():
        if n in CABLES_MOTOR and CABLES_MOTOR[n]:
            mt = mats[CABLES_MOTOR[n]] if CABLES_MOTOR[n] in mats else mats.setdefault(CABLES_MOTOR[n], e.material("goma", TONO[CABLES_MOTOR[n]], Roughness=.4))
            G["cables"][n] = objeto(e, n, V, F, mt, 40)
            continue
        m_ = m_ or ("mate", "#4b4e53", .5)
        if m_ not in metal:
            metal[m_] = e.material(m_[0], m_[1], Roughness=m_[2])
        G["motor"][n] = objeto(e, n, V, F, metal[m_], 26)
    return e, G


PIEL = ("Capó", "Portón", "Techo", "Aleta", "Puerta exterior", "Puerta, dob", "Panel de cola exterior", "Pilar delantero superior ext", "Pilar trasero", "Estribo exterior", "Caja del piloto", "Larguero del techo ext", "Pilar central exterior", "Barra superior", "Labio del faro", "Travesaño delantero inferior")
# vista: (dirección, caja que encuadra en mm, lente, aire, qué hacer con el chasis, qué hacer con el motor, piezas ocultas, conectores con rótulo)
VISTAS = {
    "general": ((-1.0, -1.05, .72), ((-1300, -900, 0), (3050, 900, 1100)), 70, .62, "fantasma", "fantasma", (), ()),
    "atras": ((1.05, .95, .72), ((-1300, -900, 0), (3050, 900, 1100)), 70, .62, "fantasma", "fantasma", (), ()),
    "arriba": ((0.001, -.02, 1.0), ((-1300, -900, 0), (3050, 900, 1100)), 80, .6, "fantasma", "fantasma", (), ()),
    "vano": ((-.95, -.22, 1.05), ((-1200, -880, 250), (-60, 880, 700)), 60, .62, "macizo", "macizo", ("Capó", "Bisagra del capó", "Aleta delantera", "Soporte de la aleta"), ("A-", "B-", "1", "2", "3", "4")),
    "tablero": ((1.0, .12, .42), ((60, -780, 110), (520, 780, 820)), 45, .6, "macizo", "oculto", ("Techo", "Travesaño del techo", "Travesaño delantero del techo", "Travesaño tr", "Canal", "Portón", "Capó", "Puerta", "Bisagra", "Pilar", "Larguero del techo", "Costado", "Aleta", "Refuerzo de la", "Refuerzo del c", "Escuadra", "Paso", "Panel de cola", "Piso del asiento", "Piso del maletero", "Torre tras", "Ménsula", "Asiento de la torre tras", "Caja de la", "Extensión", "Abrazadera"), ("C-", "D-", "5", "6")),
    "maletero": ((-.75, -.45, 1.0), ((1650, -760, 380), (3050, 760, 800)), 55, .72, "macizo", "oculto", ("Techo", "Travesaño delantero del", "Travesaño trasero del t", "Canal", "Portón", "Puerta", "Pilar", "Bisagra", "Larguero del techo", "Refuerzo de", "Aleta"), ("F-", "10")),
}


# ---------- 3D Builds ----------
# grupo: (color, comienzo del nombre de sus piezas); lo que no está en ninguno no se lleva
CHASIS = {
    "Piso y túnel": ("#b4b8bc", "Piso delantero", "Refuerzo del túnel", "Piso superior", "Travesaño del asiento", "Travesaño del túnel", "Refuerzo de la palanca", "Larguero bajo", "Soporte del freno", "Placa de tuerca"),
    "Piso trasero y maletero": ("#b4b8bc", "Piso del", "Refuerzo delantero del asiento", "Refuerzo del cint", "Soporte del asiento", "Travesaño del piso", "Refuerzo del amarre", "Soporte de la rueda", "Soporte delantero del tanque"),
    "Largueros y travesaños": ("#a9adb2", "Larguero trasero", "Refuerzo del larguero", "Tabique", "Travesaño trasero inf", "Travesaño trasero sup", "Travesaño de cola", "Extensión del trav", "Perno", "Soporte del brazo", "Punta", "Larguero delantero", "Refuerzo delantero del lar", "Refuerzo trasero del lar", "Soporte del perno", "Soporte del abs", "Placa del ext", "Cajón"),
    "Frente": ("#b9bdc1", "Tirante", "Gancho", "Travesaño delantero inf", "Soporte del rad", "Barra superior", "Soporte del cerrojo", "Caja del faro", "Extensión de la caja", "Labio", "Marco superior"),
    "Torres y vano delantero": ("#b9bdc1", "Chapa interior", "Torre delantera", "Unión", "Parche", "Soporte de la chapa", "Asiento de la torre del", "Falda"),
    "Salpicadero y torpedo": ("#b9bdc1", "Panel del salp", "Travesaño del salp", "Torpedo", "Toma de aire", "Refuerzo del soporte del escape", "Soporte del reposapiés"),
    "Travesaño del tablero": ("#9ea3a9", "Travesaño del tablero", "Abrazadera", "Escuadra del trav"),
    "Estribos y pilares": ("#b4b8bc", "Estribo", "Refuerzo del est", "Cierre", "Costado de los pies", "Pilar", "Larguero del techo", "Refuerzo de la", "Refuerzo del cintur"),
    "Pasos de rueda, repisa y cola": ("#b4b8bc", "Paso de rueda", "Torre trasera", "Asiento de la torre tras", "Escuadra de la rep", "Ménsula", "Costado", "Panel de cola", "Soporte de la cerr", "Soporte sup", "Caja del piloto", "Repisa"),
}
MOTOR = {
    "Bloque": ("#8f8b84", "bloque", "soporte_sensor", "brazo_", "tensor_", "soporte_", "tirante", "bomba_a", "tapa_bomba", "caja_bomba", "protector", "sensor", "sonda", "arranque", "caja_arr", "placa_arr", "bornes_arr", "pletina", "transistor"),
    "Culatas": ("#b4b2ad", "culata"), "Múltiple inferior y termostato": ("#b4b2ad", "multiple_inf", "caja_term", "tapa_term", "cuello"), "Caja de cambios": ("#a5a49f", "campana", "caja_cambios", "tapa_caja", "herrajes"),
    "Tapas de válvulas": ("#8f8d88", "tapa_valv", "letras", "emblema"), "Pleno de admisión": ("#1f2023", "pleno", "bobina", "motor_", "cable_ace"), "Cuerpo de mariposa y rótulo": ("#c0bfba", "rotulo", "tapa_pleno", "cuerpo_mar", "caja_ral", "mariposa", "disco_mar", "resorte"),
    "Inyección": ("#b9b7b1", "rieles", "inyectores", "regulador", "tubos_gas"), "Escape": ("#7a6a5c", "escape", "junta_escape", "tubos_esc", "juntas_tubos"), "Bujías": ("#eceae4", "bujias", "loza"),
    "Cubiertas de la correa y cárter": ("#26272a", "tapa_correa", "carter", "filtro_aceite", "tapon_aceite", "chapa_correa"), "Correas, poleas y gomas": ("#1b1b1c", "correa", "polea", "goma", "junta", "manguera", "marco_v", "ventilador", "radiador"),
    "Alternador, compresor y dirección": ("#a9a8a3", "alternador", "compresor", "bomba_dir", "tubos_dir", "tubo_agua", "panal"), "Tornillería": ("#8d8a83", "tornillo", "esparrago", "tapon", "valvula_pcv"),
}


def exporta(sal):
    """Diseño de 3D Builds en SALIDA/project, sin la piel del coche para que se vean los cables. Cada enchufe, terminal y aparato va como sólido
    exacto con su código (en el nombre de cada pieza suelta: 3D Builds no enseña el del grupo); fundas, chasis y motor, como malla (motor y chasis, aligerados)."""
    import build123d as cad
    import builds3d
    import estudio3d as e
    chasis, motor, trazos, cruces = comprueba(sal)
    e.nueva()
    X, piezas, mats = Exactos(), {}, {}

    def pieza(n, mallas_, tono, tipo="plastico", deja=1.0, minimo=3000):
        v, t, k = [], [], 0
        for V, F in mallas_:
            o = e.malla("x", np.asarray(V).tolist(), F if isinstance(F, list) else np.asarray(F).tolist(), None)
            if deja < 1 and len(F) > minimo:
                d = o.modifiers.new("d", "DECIMATE")
                d.ratio = max(deja, minimo / len(F))
            r = o.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh()
            v += [q.co[:] for q in r.vertices]
            t += [[i + k for i in q.vertices] for q in r.polygons]
            k = len(v)
            bpy.data.objects.remove(o)
        if (tipo, tono) not in mats:
            mats[tipo, tono] = e.material(tipo, tono)
        piezas[n] = e.malla(n, (np.array(v) / 1000).tolist(), t, mats[tipo, tono])

    negro = {}
    for (a, k), (v, c) in mallas(trazos, cruces, X, 2.5).items():
        if k == "funda":
            pieza(f"Funda: {a}", [(v, c)], TONO[a])
        else:
            negro.setdefault(a, []).append((v, c))
    for a, l in negro.items():
        pieza(f"Cintas, abrazaderas y gomas: {a}", l, "#1c1d20")
    pieza("Cables de inyector", [motor["cables_inyector"][:2]], TONO["Control del motor"], deja=.5)
    pieza("Enchufes de inyector", [motor[n][:2] for n in ("conectores_inyector", "enchufes_inyector")], "#3a4046")
    if "cables_bujia" in motor:
        pieza("Cables de bujía", [motor[n][:2] for n in ("cables_bujia", "capuchones")], TONO["Bujías"], "goma", .5)
    q = reparte(suave(MANGUERA, 5), 3)
    pieza("Manguera de aire", [tubo(q, 33 + 2.2 * np.sin(np.arange(len(q)) * 1.05), 32)], "#1c1d20", "goma")
    for grupos, de, prefijo, tipo, deja in ((CHASIS, chasis, "Chasis", "acero", .5), (MOTOR, {n: m_ for n, m_ in motor.items() if n not in CABLES_MOTOR}, "Motor", "aluminio", .1)):
        puestas = set()
        for g, (tono, *ini) in grupos.items():
            esas = [n for n in de if n.startswith(tuple(ini)) and n not in puestas]
            puestas |= set(esas)
            pieza(f"{prefijo}: {g}", [de[n][:2] for n in esas], tono, tipo, deja)
        print(prefijo, "sin llevar:", sorted(set(de) - puestas))
    builds3d.llevar(sal / "project", piezas, TITULO)

    fijo = {"enchufe": "#d8d5cb", "traba": "#2a2c30", "metal": "#c9c8c4"}
    que = {"traba": "traba", "metal": "terminal"}
    limpio = lambda t: builds3d.unicodedata.normalize("NFKD", t).encode("ascii", "ignore").decode()

    def hoja(x, nombre, tono):
        x = x.solid() if len(x.solids()) == 1 else x
        assert x.is_valid and x.volume > 0, nombre
        x.label, x.color = limpio(nombre), cad.Color(tono)
        return x

    pasos = {}
    for k, l in X.s.items():
        a, _, _, c, n, *_ = RAMAS[k]
        pasos.setdefault("enchufes " + a, []).append(cad.Compound(label=limpio(f"{c} {n}".strip()), children=[hoja(x, f"{c} {n}" if m_ == "enchufe" or m_ == "metal" and i == 0 else f"{c} {cable[0] if cable else que[m_]}", fijo.get(m_, m_)) for i, (m_, x, *cable) in enumerate(l)]))
    for n, (o, (a, b, h)) in APARATOS.items():
        X.k = n
        X.pon(("", "caja"), bloque, o, np.eye(3), (a, b, h), 3)
        if h > 40 and not (min(a, b, h) <= 26 and "X" in n[:6]):
            X.pon(("", "tapa"), bloque, np.array(o) + (0, 0, h * .28), np.eye(3), (a + 5, b + 5, 6), 2)
        pasos.setdefault("aparatos", []).append(cad.Compound(label=limpio(n), children=[hoja(x, n if m_ == "caja" else f"{n}, tapa", "#3a3d43" if m_ == "caja" else "#24262a") for m_, x in X.s[n]]))
    for n, partes in PRODUCTOS.items():
        pasos.setdefault("productos", []).append(cad.Compound(label=limpio(n), children=[hoja(x, n if i == 0 else f"{n}, {parte}", tono) for i, (parte, tono, x) in enumerate(partes)]))
    lineas = []
    for n, l in pasos.items():
        f = builds3d._nombre(n, set())
        assert cad.export_step(cad.Compound(label=limpio(n), children=l), str(sal / "project" / f"{f}.step.txt"), write_pcurves=False)
        lineas += [f'  use {f} = assembly("{f}.step")', f"  joint une_{f} = fixed({builds3d._nombre(next(iter(piezas)), set())}.base, {f}.world, same_way: true)"]
    asm = sal / "project" / "main.asm.txt"
    asm.write_text(asm.read_text(encoding="utf-8").rstrip().removesuffix("}") + "\n".join(lineas) + "\n}\n", encoding="utf-8")
    print(len(piezas), "mallas,", sum(len(o.data.loop_triangles) or sum(len(p.vertices) - 2 for p in o.data.polygons) for o in piezas.values()), "triángulos;", sum(map(len, pasos.values())), "piezas con código,", sum(len(x.leaves) for l in pasos.values() for x in l), "sólidos")


def main(sal, muestras=160, *vistas):
    sal = Path(sal)
    sal.mkdir(parents=True, exist_ok=True)
    if muestras == "3d":
        return exporta(sal)
    chasis, motor, trazos, cruces = comprueba(sal)
    if not int(muestras):
        return
    import movimiento as mv

    def vidrio(tono, brillo):
        """Rayos X con el centro de cada chapa casi invisible: así no se lava el color de los cables."""
        x = mv.rayos_x([], tono, .012, brillo)
        x.node_tree.nodes["Map Range"].inputs[1].default_value = .22
        return x

    e, G = escena(chasis, motor, trazos, cruces)
    macizo = {o: list(o.data.materials) for g in ("chasis", "motor", "aparatos") for o in G[g].values()}
    e.estudio(fondo="#23272e", intensidad=1.5, ambiente=.45)
    fantasma = {"chasis": vidrio("#8db8e0", .9), "motor": vidrio("#9aa7b5", .4)}
    grande = int(muestras) > 40
    for n in vistas or VISTAS:
        hacia, marco, lente, aire, ch, mo, fuera, rot = VISTAS[n]
        for k, o in G["cables"].items():
            o.hide_render = bool(fuera) and k.startswith(fuera)
        for g, modo in (("chasis", ch), ("motor", mo)):
            for k, o in G[g].items():
                o.hide_render = modo == "oculto" or k.startswith(fuera) if fuera else modo == "oculto"
                o.visible_shadow = modo == "macizo"
                if g == "chasis" and modo == "fantasma" and not k.startswith(PIEL):
                    o.hide_render = True
                o.data.materials.clear()
                for x in macizo[o] if modo != "fantasma" else [fantasma[g]]:
                    o.data.materials.append(x)
        marca = e.caja("Marco", tuple((np.subtract(marco[1], marco[0]) / 1000).tolist()), None, tuple((np.add(*marco) / 2000).tolist()))
        marca.hide_render = True
        cam = e.camara(hacia, [marca], lente=lente, aire=aire, tam=(2880, 1620) if grande else (1280, 720))
        ruta = sal / f"cables_{n}.png"
        print(n, e.revisar(e.render(ruta, int(muestras))), flush=True)
        if not rot and n != "arriba":       # desde arriba, el coche llena la imagen
            leyenda(ruta, trazos)
        if rot:
            ojo = np.array(cam.location) * 1000
            tapan = Solidos({k: (np.array([v.co for v in o.data.vertices]) * 1000, np.array([p.vertices[:3] for p in o.data.polygons])) for g in ("chasis", "motor") for k, o in G[g].items() if not o.hide_render and len(o.data.polygons) < 170_000})

            def visible(p):
                if ch == "fantasma":
                    return True
                h = ojo - p
                h /= np.linalg.norm(h)
                return tapan.arbol.ray_cast(p + h * 22, h, 1e5)[0] is None
            rotula(ruta, cam, [(c, p[-1], TONO[a]) for a, r, p, c, pat, clase, k in trazos if c and pat and c not in ("ABS", "DIN", "ANT") and not c.endswith("b") and c.startswith(rot) and not a.startswith(fuera or ("·",))], visible)
        bpy.data.objects.remove(marca)


if __name__ == "__main__":
    main(*sys.argv[1:])
