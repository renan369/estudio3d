"""Compara cada modelo con un valor conocido: python prueba_ciencia.py"""
from datetime import datetime, timezone
from math import isclose

import ciencia as c


def cerca(a, b, tol):
    assert isclose(a, b, abs_tol=tol), (a, b)


def falla(f, *a):
    try:
        f(*a)
    except ValueError:
        return
    raise AssertionError(f"{f.__name__}{a} debió fallar")


utc = timezone.utc
cerca(c.gravedad(0), 9.7803, 1e-3)
cerca(c.gravedad(90), 9.8322, 1e-3)
cerca(c.atmosfera(0)["densidad"], 1.225, 1e-3)
cerca(c.atmosfera(11000)["presion"], 22632, 10)
cerca(c.atmosfera(20000)["presion"], 5475, 10)
cerca(c.sol_real(51.5, 0, datetime(2026, 6, 21, 12, 2, tzinfo=utc))["altura"], 61.9, 0.5)
cerca(c.sol_real(0, 0, datetime(2026, 3, 20, 12, 7, tzinfo=utc))["altura"], 90, 1)
manana = c.sol_real(0, 0, datetime(2026, 3, 20, 7, 0, tzinfo=utc))
cerca(manana["azimut"], 90, 1)  # sale por el este
cerca(manana["giro"], 90, 1)
cerca(c.temperatura_equilibrio(), 254.6, 0.5)
cerca(c.calentamiento_co2(560), 3, 1e-9)
cerca(c.ola(200000, 4000)["velocidad"], 198, 2)  # tsunami ~ sqrt(g h)
cerca(c.velocidad_terminal(80, 0.7, 1.0), 43, 1)
cerca(c.energia_sismo(7) / c.energia_sismo(6), 31.6, 0.1)

cerca(c.masa_molar("H2O"), 18.015, 0.01)
cerca(c.masa_molar("C6H12O6"), 180.16, 0.01)
assert c.composicion("Ca3(PO4)2") == {"Ca": 3, "P": 2, "O": 8}
assert c.balancear("CO2 + H2O -> C6H12O6 + O2") == "6 CO2 + 6 H2O -> C6H12O6 + 6 O2"
assert c.balancear("Fe + O2 -> Fe2O3") == "4 Fe + 3 O2 -> 2 Fe2O3"
cerca(c.ph_lluvia(), 5.6, 0.05)
cerca(c.velocidad_reaccion(50000, 298, 308), 1.93, 0.02)

assert c.bioma(26, 2500) == "selva tropical" and c.bioma(-10, 200) == "tundra o hielo"
assert c.bioma(28, 50) == "desierto cálido" and c.bioma(10, 900) == "bosque templado"
cerca(c.productividad(26, 2500), 2430, 60)
cerca(c.metabolismo(70), 1694, 5)
cerca(c.poblacion(10, 0.5, 1000, 100), 1000, 1e-3)
assert c.traducir("ccATGGCCUUUUAAGGG") == "MAF"

for caso in ((c.atmosfera, 50000), (c.composicion, "H2O)"), (c.composicion, "Xx2"), (c.composicion, "(OH"),
             (c.balancear, "H2 -> O2"), (c.balancear, "H2O"), (c.traducir, "ATGX"),
             (c.sol_real, 0, 0, datetime(2026, 1, 1)), (c.bioma, 90, 100)):
    falla(*caso)
print("OK")
