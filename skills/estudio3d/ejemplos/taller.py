"""Engranajes y motor por medidas: python taller.py [engranajes] [motor]"""
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "scripts"))
import estudio3d as e
import mecanica as m

OUT = Path.cwd() / "salida"


def engranajes():
    e.nueva()
    a, b, _ = m.pareja(18, 36, 3, 18, 14, 20, helice=20)
    e.pieza("pinon", a, e.material("laton"), carpeta=OUT)
    e.pieza("rueda", b, e.material("acero"), carpeta=OUT)
    e.pieza("resorte", m.resorte(24, 3.5, 45, 6), e.material("acero"), (-.055, -.02, 0), carpeta=OUT)
    e.pieza("valvula", m.valvula(34, 6, 100), e.material("cromo"), (-.03, .06, 0), carpeta=OUT)
    e.estudio("#39424e", tema="metal")
    e.camara((-.3, -1, .8), tam=(1280, 960))
    e.render(OUT / "engranajes.png", 96)


def motor():
    e.nueva()
    tipos = {"ciguenal": e.material("acero"), "biela": e.material("metal", "#8d9299", Roughness=.4),
             "bulon": e.material("cromo"), "piston": e.material("aluminio")}
    for nombre, solido in m.tren(4, 86, 86, 35).items():
        e.pieza(nombre, solido, tipos[nombre.rstrip("0123456789")], carpeta=OUT)
    e.estudio("#39424e", tema="metal")
    e.camara((-.7, -1, .35), tam=(1280, 960))
    e.render(OUT / "motor.png", 96)


for nombre in sys.argv[1:] or ["engranajes", "motor"]:
    globals()[nombre]()
