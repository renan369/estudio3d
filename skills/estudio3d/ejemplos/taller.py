"""Engranajes, tornillería y motores por medidas: python taller.py [engranajes] [tornilleria] [motor] [motor_v]"""
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "scripts"))
import estudio3d as e
import mecanica as m
import normalizadas as n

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


def tornilleria():
    e.nueva()
    acero = e.material("acero")
    piezas = {"tornillo": n.tornillo("M8", 30, rosca=True), "allen": n.tornillo("M8", 30, "allen", rosca=True),
              "tuerca": n.tuerca("M8", rosca=True), "arandela": n.arandela("M8"), "rodamiento_608": n.rodamiento("608"),
              "rodamiento_6204": n.rodamiento("6204")}
    for x, (nombre, s) in zip((0, .02, .04, .06, .083, .123), piezas.items()):
        e.pieza(nombre, s, acero, (x, 0, -s.bounding_box().min.Z / 1000), carpeta=OUT)
    e.estudio("#39424e", tema="metal")
    e.camara((-.2, -1, .7), tam=(1280, 640))
    e.render(OUT / "tornilleria.png", 96)


def motor(imagen="motor", vista=(-.7, -1, .35), piezas=None):
    e.nueva()
    tipos = {"ciguenal": e.material("acero"), "biela": e.material("metal", "#8d9299", Roughness=.4),
             "bulon": e.material("cromo"), "piston": e.material("aluminio")}
    for nombre, solido in (piezas or m.tren(4, 86, 86, 35)).items():
        e.pieza(nombre, solido, tipos[nombre.rstrip("0123456789")], carpeta=OUT)
    e.estudio("#39424e", tema="metal")
    e.camara(vista, tam=(1280, 960))
    e.render(OUT / f"{imagen}.png", 96)


def motor_v():
    """Tren de un V6 con las medidas del Mitsubishi 6G72 (manual de taller); el resto, por proporción."""
    piezas = m.tren(6, 91.1, 76, 35, 141, v=60, paso=108, apoyo=60, muneca=50, bulon=22)
    avisos = m.comprobar(piezas, {"piston1": {"diametro": (91.1, "manual 6G72")}, "biela1": {"entre_ejes": (141, "manual 6G72")}})
    print("\n".join(avisos) or "medidas y choques: bien")
    motor("motor_v", (-.9, -.8, .3), piezas)


for nombre in sys.argv[1:] or ["engranajes", "tornilleria", "motor", "motor_v"]:
    globals()[nombre]()
