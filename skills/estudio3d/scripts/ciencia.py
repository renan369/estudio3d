"""Física, química y biología de la Tierra. Solo biblioteca estándar.

Unidades SI salvo que se diga otra cosa. Cada función indica su modelo y hasta dónde vale;
fuera de ese rango lanza ValueError en vez de inventar.
"""
import math
import re
from datetime import timezone
from fractions import Fraction

R, SIGMA, G = 8.314462618, 5.670374419e-8, 6.67430e-11
TIERRA = {"masa_kg": 5.9722e24, "radio_medio_m": 6.371e6, "inclinacion_grados": 23.44, "albedo": 0.30,
          "irradiancia_solar_w_m2": 1361.0, "dia_sideral_s": 86164.1}


def _rango(nombre, valor, minimo, maximo):
    if not minimo <= valor <= maximo:
        raise ValueError(f"{nombre}={valor} fuera del rango del modelo [{minimo}, {maximo}]")


# ---------- física ----------

def gravedad(latitud, altitud=0.0):
    """m/s². Fórmula de Somigliana (WGS84) con corrección de aire libre; hasta 100 km."""
    _rango("latitud", latitud, -90, 90)
    _rango("altitud", altitud, 0, 100_000)
    s2 = math.sin(math.radians(latitud)) ** 2
    g0 = 9.7803253359 * (1 + 0.00193185265241 * s2) / math.sqrt(1 - 0.00669437999013 * s2)
    return g0 * (1 + altitud / TIERRA["radio_medio_m"]) ** -2


def atmosfera(altitud):
    """Atmósfera estándar ISA, 0-20 km: temperatura (K), presión (Pa), densidad (kg/m³), sonido (m/s)."""
    _rango("altitud", altitud, 0, 20_000)
    h = min(altitud, 11_000)
    t = 288.15 - 0.0065 * h
    p = 101325 * (t / 288.15) ** 5.25588
    if altitud > 11_000:
        p *= math.exp(-9.80665 * 0.0289644 * (altitud - 11_000) / (R * t))
    return {"temperatura": t, "presion": p, "densidad": p * 0.0289644 / (R * t),
            "sonido": math.sqrt(1.4 * R * t / 0.0289644)}


def sol_real(latitud, longitud, momento):
    """Posición del sol (NOAA, ~0,1-0,5°, sin refracción). `momento`: datetime con zona horaria.

    `altura` y `giro` van directo a estudio3d.sol(altura, giro), con +Y = norte y +X = este.
    """
    _rango("latitud", latitud, -90, 90)
    _rango("longitud", longitud, -180, 180)
    if momento.tzinfo is None:
        raise ValueError("momento necesita zona horaria")
    u = momento.astimezone(timezone.utc)
    horas = u.hour + u.minute / 60 + u.second / 3600
    dias = 366 if u.year % 4 == 0 and (u.year % 100 or u.year % 400 == 0) else 365
    g = 2 * math.pi / dias * (u.timetuple().tm_yday - 1 + (horas - 12) / 24)
    ecuacion = 229.18 * (0.000075 + 0.001868 * math.cos(g) - 0.032077 * math.sin(g)
                         - 0.014615 * math.cos(2 * g) - 0.040849 * math.sin(2 * g))
    dec = (0.006918 - 0.399912 * math.cos(g) + 0.070257 * math.sin(g) - 0.006758 * math.cos(2 * g)
           + 0.000907 * math.sin(2 * g) - 0.002697 * math.cos(3 * g) + 0.00148 * math.sin(3 * g))
    h = math.radians((horas * 60 + ecuacion + 4 * longitud) / 4 - 180)
    lat = math.radians(latitud)
    alto = math.asin(max(-1, min(1, math.sin(lat) * math.sin(dec) + math.cos(lat) * math.cos(dec) * math.cos(h))))
    az = math.degrees(math.atan2(math.sin(h), math.cos(h) * math.sin(lat) - math.tan(dec) * math.cos(lat))) + 180
    return {"altura": math.degrees(alto), "azimut": az % 360, "giro": 180 - az % 360}


def temperatura_equilibrio(irradiancia=1361.0, albedo=0.30):
    """K, planeta sin atmósfera. La Tierra da ~255 K; el resto hasta ~288 K es efecto invernadero."""
    _rango("albedo", albedo, 0, 1)
    return (irradiancia * (1 - albedo) / (4 * SIGMA)) ** 0.25


def calentamiento_co2(ppm, sensibilidad=3.0):
    """°C de equilibrio sobre 280 ppm. IPCC AR6: 3 °C por duplicación, rango probable 2,5-4."""
    _rango("ppm", ppm, 140, 2240)
    return sensibilidad * math.log2(ppm / 280)


def ola(longitud, profundidad=4000.0):
    """Oleaje lineal: velocidad (m/s) y periodo (s). Olas pequeñas frente a su longitud."""
    if longitud <= 0 or profundidad <= 0:
        raise ValueError("longitud y profundidad deben ser positivas")
    k = 2 * math.pi / longitud
    c = math.sqrt(9.80665 / k * math.tanh(k * profundidad))
    return {"velocidad": c, "periodo": longitud / c}


def velocidad_terminal(masa, area, coef=0.47, densidad=1.225):
    """m/s, arrastre cuadrático. coef: esfera 0,47; paracaidista ~1,0. No vale para polvo o niebla."""
    if min(masa, area, coef, densidad) <= 0:
        raise ValueError("todos los valores deben ser positivos")
    return math.sqrt(2 * masa * 9.80665 / (densidad * area * coef))


def energia_sismo(magnitud):
    """Julios radiados (Gutenberg-Richter, Mw). Cada grado son ~32 veces más energía."""
    _rango("magnitud", magnitud, 0, 10)
    return 10 ** (1.5 * magnitud + 4.8)


# ---------- química ----------

MASAS = dict(zip(
    "H He Li Be B C N O F Ne Na Mg Al Si P S Cl Ar K Ca Sc Ti V Cr Mn Fe Co Ni Cu Zn Ga Ge As Se Br Kr "
    "Ag Cd Sn Sb I Xe Cs Ba W Pt Au Hg Pb Bi Th U".split(),
    (1.008, 4.0026, 6.94, 9.0122, 10.81, 12.011, 14.007, 15.999, 18.998, 20.180, 22.990, 24.305, 26.982, 28.085,
     30.974, 32.06, 35.45, 39.95, 39.098, 40.078, 44.956, 47.867, 50.942, 51.996, 54.938, 55.845, 58.933, 58.693,
     63.546, 65.38, 69.723, 72.630, 74.922, 78.971, 79.904, 83.798, 107.87, 112.41, 118.71, 121.76, 126.90, 131.29,
     132.91, 137.33, 183.84, 195.08, 196.97, 200.59, 207.2, 208.98, 232.04, 238.03), strict=True))


def composicion(formula):
    """'Ca(OH)2' -> {'Ca': 1, 'O': 2, 'H': 2}. Sin cargas ni hidratos con punto."""
    pila, fin = [{}], 0
    for m in re.finditer(r"([A-Z][a-z]?)(\d*)|(\()|\)(\d*)", formula):
        if m.start() != fin:
            break
        fin = m.end()
        if m[1]:
            if m[1] not in MASAS:
                raise ValueError(f"Elemento desconocido o no incluido: {m[1]}")
            grupo, n = {m[1]: 1}, int(m[2] or 1)
        elif m[3]:
            pila.append({})
            continue
        else:
            if len(pila) == 1:
                raise ValueError(f"Paréntesis sin abrir: {formula}")
            grupo, n = pila.pop(), int(m[4] or 1)
        for e, c in grupo.items():
            pila[-1][e] = pila[-1].get(e, 0) + c * n
    if fin != len(formula) or len(pila) != 1 or not pila[0]:
        raise ValueError(f"Fórmula inválida: {formula!r}")
    return pila[0]


def masa_molar(formula):
    """g/mol."""
    return sum(MASAS[e] * n for e, n in composicion(formula).items())


def balancear(reaccion):
    """'CO2 + H2O -> C6H12O6 + O2' -> '6 CO2 + 6 H2O -> C6H12O6 + 6 O2'. Exacto, por conservación de átomos."""
    lados = [[x.strip() for x in lado.split("+")] for lado in reaccion.split("->")]
    if len(lados) != 2:
        raise ValueError("Usar el formato 'A + B -> C + D'")
    comp = [composicion(x) for lado in lados for x in lado]
    signo = [1] * len(lados[0]) + [-1] * len(lados[1])
    m = [[Fraction(s * c.get(e, 0)) for s, c in zip(signo, comp)] for e in sorted({e for c in comp for e in c})]
    pivotes = []
    for col in range(len(comp)):  # Gauss-Jordan
        f = len(pivotes)
        fila = next((i for i in range(f, len(m)) if m[i][col]), None)
        if fila is None:
            continue
        m[f], m[fila] = m[fila], m[f]
        m[f] = [x / m[f][col] for x in m[f]]
        for i in range(len(m)):
            if i != f:
                m[i] = [a - m[i][col] * b for a, b in zip(m[i], m[f])]
        pivotes.append(col)
    libres = [c for c in range(len(comp)) if c not in pivotes]
    if len(libres) != 1:
        raise ValueError("La reacción no se puede balancear" if not libres else "Tiene más de una solución independiente")
    x = [Fraction(1)] * len(comp)
    for fila, col in zip(m, pivotes):
        x[col] = -fila[libres[0]]
    if min(x) <= 0:
        raise ValueError("La reacción no se puede balancear con esos reactivos y productos")
    k = math.lcm(*(v.denominator for v in x))
    n = [int(v * k) for v in x]
    n = [v // math.gcd(*n) for v in n]
    t = [(f"{c} " if c > 1 else "") + f for c, f in zip(n, lados[0] + lados[1])]
    return " + ".join(t[:len(lados[0])]) + " -> " + " + ".join(t[len(lados[0]):])


def ph_lluvia(co2_ppm=425):
    """pH del agua pura en equilibrio con el CO2 del aire a 25 °C. No sirve para el mar (está tamponado)."""
    _rango("co2_ppm", co2_ppm, 100, 10_000)
    return -math.log10(math.sqrt(4.45e-7 * 0.034 * co2_ppm * 1e-6 + 1e-14))


def velocidad_reaccion(energia_activacion, t1, t2):
    """Cuántas veces más rápida es una reacción a t2 que a t1 (Arrhenius; J/mol y K)."""
    if min(t1, t2) <= 0:
        raise ValueError("Las temperaturas van en kelvin")
    return math.exp(energia_activacion / R * (1 / t1 - 1 / t2))


# ---------- biología ----------

def bioma(temperatura, lluvia):
    """Bioma por °C medios y mm/año. shortcut: Whittaker con fronteras rectas, orientativo cerca de los
    límites; usar datos Köppen-Geiger si importa un lugar concreto."""
    _rango("temperatura", temperatura, -40, 40)
    _rango("lluvia", lluvia, 0, 12_000)
    if temperatura < -5:
        return "tundra o hielo"
    if temperatura < 3:
        return "taiga" if lluvia >= 300 else "tundra o hielo"
    if temperatura < 20:
        return ("desierto frío" if lluvia < 250 else "pradera o matorral" if lluvia < 600
                else "bosque templado" if lluvia < 2000 else "selva templada")
    return "desierto cálido" if lluvia < 250 else "sabana" if lluvia < 1300 else (
        "bosque tropical seco" if lluvia < 2000 else "selva tropical")


def productividad(temperatura, lluvia):
    """Materia seca vegetal, g/m²/año (modelo Miami, Lieth 1975). Tierra firme, sin contar suelo ni riego."""
    _rango("temperatura", temperatura, -40, 40)
    _rango("lluvia", lluvia, 0, 12_000)
    return min(3000 / (1 + math.exp(1.315 - 0.119 * temperatura)), 3000 * (1 - math.exp(-0.000664 * lluvia)))


def metabolismo(masa):
    """kcal/día en reposo de un mamífero de `masa` kg (ley de Kleiber). No es consejo dietético."""
    if masa <= 0:
        raise ValueError("masa debe ser positiva")
    return 70 * masa ** 0.75


def poblacion(inicial, tasa, capacidad, tiempo):
    """Crecimiento logístico: individuos tras `tiempo` (mismas unidades que 1/tasa)."""
    if inicial <= 0 or capacidad <= 0:
        raise ValueError("inicial y capacidad deben ser positivas")
    return capacidad / (1 + (capacidad / inicial - 1) * math.exp(-tasa * tiempo))


_CODONES = dict(zip((a + b + c for a in "TCAG" for b in "TCAG" for c in "TCAG"),
                    "FFLLSSSSYY**CC*WLLLLPPPPHHQQRRRRIIIMTTTTNNKKSSRRVVVVAAAADDEEGGGG", strict=True))


def traducir(adn):
    """ADN o ARN codificante -> proteína, desde el primer ATG hasta el alto (código genético estándar)."""
    s = adn.upper().replace("U", "T")
    if set(s) - set("ACGT"):
        raise ValueError("Solo se admiten A, C, G, T/U")
    i, proteina = s.find("ATG"), ""
    if i < 0:
        return ""
    for j in range(i, len(s) - 2, 3):
        if (a := _CODONES[s[j:j + 3]]) == "*":
            break
        proteina += a
    return proteina
